import glob,numpy as np
from astropy.io import fits
from scipy import ndimage
files=sorted(glob.glob('prom2007sr/f*.fits'))
done=0
for f in files:
    h=fits.open(f)
    if h[0].header.get('HPASS'): continue
    a=h[0].data.astype(np.float32)
    hp=a-ndimage.gaussian_filter(a,8)
    h[0].data=hp.astype('>f4')
    h[0].header['HPASS']=8.0
    h.writeto(f,overwrite=True)
    done+=1
print('hp applied to',done,'sr frames')
