"""Robust GPU shift-stack: mean + median stacks. Real movers score high in both;
cosmic-ray/artifact hits inflate only the mean. ratio = discrimination."""
import numpy as np
import torch
import os

def scan_gpu_robust(resn, epochs, rates, angles, pixscale, ref_jd, noise, device='cuda', weights=None):
    torch.cuda.empty_cache() if device == 'cuda' else None
    n = len(resn)
    H, W = resn[0].shape
    arrs = torch.tensor(np.stack(resn), dtype=torch.float32, device=device)  # [n,H,W]
    dt = torch.tensor([(e - ref_jd)*24.0 for e in epochs], dtype=torch.float32, device=device)  # hours
    ys, xs = torch.meshgrid(torch.arange(H, device=device), torch.arange(W, device=device), indexing='ij')
    xs = xs.float(); ys = ys.float()
    mean_best = torch.full((H, W), -1e9, device=device)
    med_best = torch.full((H, W), -1e9, device=device)
    mean_at_medbest = torch.zeros((H, W), device=device)
    bestp = torch.zeros((H, W, 2), device=device)
    sqrtn = float(np.sqrt(n))
    if weights is not None:
        ww = torch.tensor(np.asarray(weights, dtype=np.float32), dtype=torch.float32, device=device)
        ww = ww/ww.mean()
        wnorm = float(torch.sum(ww*ww).cpu().numpy())**0.5
    else:
        ww = None
        wnorm = sqrtn
    # pixel coords normalized for grid_sample: [-1,1]
    for rate in rates:
        for ang in angles:
            a = np.radians(float(ang))
            ca, sa = np.cos(a), np.sin(a)
            shifted = []
            for i in range(n):
                shift_as = float(rate)*float(dt[i])
                dx = torch.tensor((shift_as*ca)/(pixscale*3600.0), dtype=torch.float32, device=device)
                dy = torch.tensor((shift_as*sa)/(pixscale*3600.0), dtype=torch.float32, device=device)
                # sample frame i at position shifted BACK by (dx,dy): grid_sample expects normalized coords
                gx = (2.0*(xs + dx)/max(W-1,1)) - 1.0
                gy = (2.0*(ys + dy)/max(H-1,1)) - 1.0
                grid = torch.stack([gx, gy], dim=-1)[None]  # [1,H,W,2]
                img = arrs[i][None, None]
                s = torch.nn.functional.grid_sample(img, grid, mode='bilinear', padding_mode='zeros', align_corners=True)
                shifted.append(s[0,0])
            stk = torch.stack(shifted, dim=0)  # [n,H,W]
            mean_acc = stk.sum(dim=0)/(noise*sqrtn)
            trimk = int(os.environ.get('SCAN_TRIMK', '0'))
            if ww is not None and os.environ.get('SCAN_WEIGHTED', '1') == '1':
                clip = float(os.environ.get('SCAN_CLIP', '10'))
                sc = torch.clamp(stk, -clip, clip)
                base_acc = (sc*ww[:,None,None]).sum(dim=0)/(noise*wnorm)
                chipen = float(os.environ.get('SCAN_CHI_PENALTY', '0.5'))
                if chipen > 0:
                    wsq = float(torch.sum(ww*ww).cpu().numpy())
                    flux = (stk*ww[:,None,None]).sum(dim=0)/wsq
                    resid = stk - flux[None,:,:]*ww[:,None,None]
                    chi2red = (resid*resid).sum(dim=0)/max(1,n)
                    free = float(os.environ.get('SCAN_CHI2_FREE', '3.0'))
                    med_acc = base_acc - chipen*torch.clamp(chi2red-free, min=0.0)
                else:
                    med_acc = base_acc
            elif trimk > 0 and n - 2*trimk >= 3:
                ss = torch.sort(stk, dim=0).values
                core = ss[trimk:n-trimk]
                m = float(n - 2*trimk)
                med_acc = core.sum(dim=0)/(noise*float(np.sqrt(m)))
            else:
                med_acc = stk.median(dim=0).values*n/(noise*sqrtn)  # scale median like sum for comparability
            # Track the median maximum independently. Artifact peaks often have huge mean
            # at a wrong trial vector; tying median/params to the mean maximum hides real movers.
            mm = med_acc > med_best
            med_best = torch.where(mm, med_acc, med_best)
            mean_at_medbest = torch.where(mm, mean_acc, mean_at_medbest)
            ma = mean_acc > mean_best
            mean_best = torch.where(ma, mean_acc, mean_best)
            for pi, val in enumerate([float(rate), float(ang)]):
                bestp[:,:,pi] = torch.where(mm, torch.tensor(val, device=device), bestp[:,:,pi])
    return mean_at_medbest.cpu().numpy(), med_best.cpu().numpy(), bestp.cpu().numpy()
