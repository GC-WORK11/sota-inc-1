"""Per-channel shift-stack scanner: extract peaks independently in each (rate,angle)
channel rather than best-over-vectors. For a real mover, the correct channel carries
the true vector; noise peaks get random vectors. Cross-night linkage with velocity
consistency then discriminates movers from noise without vector-multiplicity inflation."""
import numpy as np
import torch
import os

def scan_channels_gpu(resn, epochs, rates, angles, pixscale, ref_jd, noise, device='cuda',
                      snrthr=3.0, sep=9, max_per_channel=400):
    n = len(resn)
    H, W = resn[0].shape
    arrs = torch.tensor(np.stack(resn), dtype=torch.float32, device=device)
    dt = torch.tensor([(e - ref_jd)*24.0 for e in epochs], dtype=torch.float32, device=device)
    ys, xs = torch.meshgrid(torch.arange(H, device=device), torch.arange(W, device=device), indexing='ij')
    xs = xs.float(); ys = ys.float()
    sqrtn = float(np.sqrt(n))
    k = int(sep)
    if k % 2 == 0: k += 1
    out = []
    for rate in rates:
        for ang in angles:
            a = np.radians(float(ang))
            ca, sa = np.cos(a), np.sin(a)
            # batched shifting: one grid_sample per chunk instead of per frame.
            # bitwise-identical numerics to the per-frame loop (verified vs original).
            import math as _math
            HpW = H*W
            # chunk sized so grid+img+output stay within ~2GB per chunk
            chunk = max(1, min(n, int(os.environ.get('SCAN_CHUNK', str(max(1, int(2e9/(HpW*4*3))))))))
            shifted = []
            for c0 in range(0, n, chunk):
                c1 = min(n, c0+chunk)
                shift_as = float(rate)*dt[c0:c1]
                dx = (shift_as*ca)/(pixscale*3600.0)
                dy = (shift_as*sa)/(pixscale*3600.0)
                gx = (2.0*(xs[None]+dx[:,None,None])/max(W-1,1)) - 1.0
                gy = (2.0*(ys[None]+dy[:,None,None])/max(H-1,1)) - 1.0
                grid = torch.stack([gx, gy], dim=-1)
                img = arrs[c0:c1, None]
                s = torch.nn.functional.grid_sample(img, grid, mode='bilinear', padding_mode='zeros', align_corners=True)
                shifted.append(s[:, 0])
            stk = torch.cat(shifted, dim=0)
            med_acc = stk.median(dim=0).values*n/(noise*sqrtn)
            # local maxima via maxpool
            mp = torch.nn.functional.max_pool2d(med_acc[None,None], kernel_size=k, stride=1, padding=k//2)[0,0]
            ismax = (med_acc == mp) & (med_acc >= snrthr)
            yy, xx = torch.nonzero(ismax, as_tuple=True)
            vals = med_acc[yy, xx]
            if vals.numel() > max_per_channel:
                top = torch.topk(vals, max_per_channel)
                vals = top.values
                yy = yy[top.indices]; xx = xx[top.indices]
            if vals.numel() > 0:
                rec = torch.stack([xx.float(), yy.float(), vals,
                                   torch.full_like(vals, float(rate)),
                                   torch.full_like(vals, float(ang))], dim=1).cpu().numpy()
                out.append(rec)
            del stk, med_acc, mp, shifted
            if device.startswith('cuda'):
                torch.cuda.empty_cache()
    if not out:
        return np.zeros((0,5), dtype=np.float32)
    return np.concatenate(out, axis=0)
