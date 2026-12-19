"""Build registered FITS series for the inertial Sky census sequence.
Registers by FFT xcorr on the star field (inertial tracking: stars fixed).
Writes prom2007sr/fNNNN.fits + manifest.json, plus per-segment manifests (~80min, 50% overlap).
"""
import sys, glob, re, json, os
sys.path.insert(0, '.')
from vicar_iss import read_iss_frame
import numpy as np
from scipy.ndimage import shift as ndshift
from astropy.io import fits
from astropy.time import Time

def xcorr2(a, b):
    A = np.fft.rfft2(a - a.mean())
    B = np.fft.rfft2(b - b.mean())
    cc = np.fft.irfft2(A * np.conj(B), s=a.shape)
    cc = np.fft.fftshift(cc)
    iy, ix = np.unravel_index(np.argmax(cc), cc.shape)
    return ix - cc.shape[1]//2, iy - cc.shape[0]//2

os.makedirs('prom2007sr', exist_ok=True)
files = sorted(glob.glob('prom2007/*.IMG'), key=lambda f: int(re.search(r'[NW](\d{10})', f).group(1)))
print(len(files), 'frames')
# load all frames + measure xcorr vs frame0
imgs = []
for fn in files:
    img, kv = read_iss_frame(fn)
    imgs.append((fn, img, kv))
def prep(x):
    y = x[256:768, 256:768].astype(np.float32).copy()
    med = np.median(y)
    # mask bright compact objects (moon/stars) so xcorr locks on the extended star field pattern, not one bright mover
    hot = y > med + 30.0
    if hot.any():
        from scipy import ndimage as _ndi
        lab, n = _ndi.label(hot)
        for k in range(1, n+1):
            ys, xs = np.where(lab == k)
            if len(ys) < 4000:  # compact blobs only, not extended rings
                y0, y1 = max(ys.min()-6,0), min(ys.max()+7, y.shape[0])
                x0, x1 = max(xs.min()-6,0), min(xs.max()+7, y.shape[1])
                y[y0:y1, x0:x1] = med
    return np.clip((y - np.median(y)) / (y.std() + 1e-9), -2, 5)
ref = prep(imgs[0][1])
t0 = int(re.search(r'[NW](\d{10})', imgs[0][0]).group(1))
jd0 = 2454226.0  # approx 2007-05-06; only differences matter
rows = []
for i, (fn, img, kv) in enumerate(imgs):
    dx, dy = xcorr2(ref, prep(img))
    shifted = ndshift(img.astype(np.float32), [dy, dx], order=1, mode='constant', cval=0)
    ts = int(re.search(r'[NW](\d{10})', fn).group(1))
    jd = jd0 + (ts - t0)/86400.0
    isot = Time(jd, format='jd').isot
    out = f'prom2007sr/f{i:04d}.fits'
    h = fits.PrimaryHDU(shifted.astype('>f4'))
    hd = h.header
    hd['DATE-OBS'] = isot
    hd['EXPTIME'] = float(kv.get('EXPOSURE_DURATION', 120))/1000.0
    hd['MAGZERO'] = 25.0
    hd['MAGZPT'] = 25.0
    hd['CRPIX1'] = 256.0; hd['CRPIX2'] = 256.0
    hd['CRVAL1'] = 0.0; hd['CRVAL2'] = 0.0
    hd['CD1_1'] = 1.0/3600.0; hd['CD1_2'] = 0.0; hd['CD2_1'] = 0.0; hd['CD2_2'] = 1.0/3600.0
    hd['CTYPE1'] = 'RA---TAN'; hd['CTYPE2'] = 'DEC--TAN'
    h.writeto(out, overwrite=True)
    rows.append({'ok': True, 'date_obs': isot, 'path': os.path.abspath(out).replace(chr(92),'/'), 'url': 'http://x/?POS=0.0,0.0', 'filename': os.path.basename(fn), 'seglabel': 'prom07', 'ts': ts})
    if i % 100 == 0: print(i, 'dx %.1f dy %.1f' % (dx, dy), flush=True)
json.dump(rows, open('prom2007sr/manifest.json','w'))
print('wrote', len(rows), 'registered frames')
# segmentation: 80min windows, 50% overlap, by timestamp
tss = np.array([r['ts'] for r in rows])
span = (tss[-1]-tss[0])/3600.0
print('sequence span %.2f h' % span)
seglen = int(80*60/np.median(np.diff(tss)))  # frames per 80min
step = seglen//2
print('median cadence %.0fs -> seglen %d frames step %d' % (np.median(np.diff(tss)), seglen, step))
n = len(rows)
si = 0
a = 0
while a < n - seglen//2:
    b = min(a + seglen, n)
    json.dump(rows[a:b], open(f'prom2007sr/manifest_seg{si}.json','w'))
    si += 1
    a += step
print('wrote', si, 'segment manifests')
