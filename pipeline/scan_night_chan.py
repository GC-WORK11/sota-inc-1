#!/usr/bin/env python3
"""Scan one UTC night of fixed-center DECam cutouts with slow-channel shift-stack.
Honest prototype: integer-free bilinear torch CPU scan, artifact candidates are expected;
cross-night linkage is the selectivity layer."""
import os,sys,json,csv,math
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.time import Time
from scipy.ndimage import shift as ndi_shift, maximum_filter, map_coordinates, uniform_filter, gaussian_filter
from gpu_robust import scan_gpu_robust
from scan_channels import scan_channels_gpu

POSRA=269.2708959259259
POSDEC=-27.873703456790125
PIXSCALE=0.27/3600.0  # degrees per pixel; scanner rates are arcsec/hr

def robust_sigma(a):
    a=np.asarray(a);a=a[np.isfinite(a)]
    med=np.median(a)
    return 1.4826*np.median(np.abs(a-med))

def load_frame(path):
    h=fits.open(path,memmap=False)
    ihdu=0 if h[0].data is not None else 1
    dat=np.asarray(h[ihdu].data,dtype=np.float32).copy()
    hdr=h[ihdu].header.copy()
    if ihdu!=0:
        structural={'SIMPLE','BITPIX','NAXIS','NAXIS1','NAXIS2','PCOUNT','GCOUNT','XTENSION','EXTEND','CHECKSUM','DATASUM'}
        for card in h[0].header.cards:
            if card.keyword not in structural and card.keyword not in hdr:
                hdr.append(card)
    h.close()
    exp=float(hdr.get('EXPTIME') or 1.0)
    cps=dat/exp
    # normalize photometric throughput to first frame later; here just cps
    sky=np.nanmedian(cps)
    cps=cps-sky
    return cps,hdr,WCS(hdr)

def zpt_cps(hdr):
    exp=float(hdr.get('EXPTIME') or 1.0)
    if hdr.get('MAGZPT') is not None:
        return float(hdr.get('MAGZPT'))
    # DECam instcal MAGZERO applies to total exposure counts; subtract the exposure-time term for counts/sec.
    return float(hdr.get('MAGZERO') or 30.0)-2.5*math.log10(max(exp,1e-9))

def gaussian_patch(sig=1.25,rad=5):
    y,x=np.mgrid[-rad:rad+1,-rad:rad+1]
    g=np.exp(-(x*x+y*y)/(2*sig*sig))
    return (x,y,g/g.sum())

def add_mover(dat,x,y,flux):
    xx,yy,g=gaussian_patch()
    H,W=dat.shape
    xi=int(round(x));yi=int(round(y))
    for dx,dy,gg in zip(xx.ravel(),yy.ravel(),g.ravel()):
        xp=xi+int(dx);yp=yi+int(dy)
        if 0<=xp<W and 0<=yp<H:dat[yp,xp]+=flux*gg

def pix_to_sky_jacobian(wcs,x,y):
    # returns d(ra*cosdec,dec) deg per d(x,y), using finite differences
    ra0,de0=wcs.all_pix2world(x,y,0)
    rax,dex=wcs.all_pix2world(x+1,y,0)
    ray,dey=wcs.all_pix2world(x,y+1,0)
    cd=np.cos(np.deg2rad(de0))
    return np.array([[(rax-ra0)*cd,(ray-ra0)*cd],[dex-de0,dey-de0]],float)

_RB=None
def rb_predict(vals):
    global _RB
    if _RB is None:
        try:
            import pickle
            _RB=pickle.load(open(os.path.join(os.path.dirname(__file__),'rb_model_local.pkl'),'rb'))
        except Exception:
            _RB=False
    v=np.array(vals,float)
    if len(v)==0:return 0.0,{}
    n=len(v)
    posc1=float(np.mean(v>1.0));posc05=float(np.mean(v>0.5));mono=float(np.mean(v>0.0))
    sv=np.sort(v);k=int(np.floor(0.2*n));core=sv[k:n-k] if n-2*k>0 else sv
    trim_mean=float(np.mean(core));med=float(np.median(v));mx=float(np.max(v))
    maxmed=float(mx/(med+1e-9)) if med>0 else (999.0 if mx>0 else 0.0)
    best=cur=0
    for z in v:
        cur=cur+1 if z>0 else 0;best=max(best,cur)
    best_run_frac=float(best/n)
    sd=float(np.std(core))+1e-9
    trim_snr=float(trim_mean/sd*np.sqrt(n))
    npos_gt3=float(np.mean(v>3.0))
    d={'posc1':posc1,'posc05':posc05,'trim_mean':trim_mean,'med':med,'maxmed':maxmed,'best_run_frac':best_run_frac,'trim_snr':trim_snr,'npos_gt3':npos_gt3,'mono_pos_frac':mono}
    if _RB is False:return 0.0,d
    feats=_RB['feats'];X=np.array([[d[f] for f in feats]])
    return float(_RB['clf'].predict_proba(X)[0,1]),d

def scan_night(manifest,date,outdir,inject_mag=None,inject_rate=2.5,inject_angle=180.0,snrthr=6.0):
    global POSRA,POSDEC
    rows=[r for r in json.load(open(manifest)) if r.get('ok') and (os.environ.get('SCAN_ALL_ROWS')=='1' or r['date_obs'][:10]==date)]
    import re
    m=re.search(r'[?&]POS=([^&]+)',rows[0].get('url',''))
    if m:
        POSRA,POSDEC=map(float,m.group(1).split(','))
    rows.sort(key=lambda r:r['date_obs'])
    if len(rows)<3:raise SystemExit('too few rows '+str(len(rows)))
    os.makedirs(outdir,exist_ok=True)
    frames=[];hdrs=[];wcss=[];epochs=[]
    for r in rows:
        d,h,w=load_frame(r['path']);frames.append(d);hdrs.append(h);wcss.append(w)
        epochs.append(Time(h['DATE-OBS'],format='isot',scale='utc').jd)
    # normalize to the first frame's counts/sec photometric zero point. MAGZERO is total-counts;
    # MAGZPT (or MAGZERO minus the exposure-time term) is the correct counts/sec zero point.
    zpt0=zpt_cps(hdrs[0])
    for i,h in enumerate(hdrs):
        frames[i]*=10**(-0.4*(zpt_cps(h)-zpt0))
    # inject before alignment, at fixed sky path defined in first-frame pixels near center
    truth=None
    if inject_mag:
        refjd=float(os.environ.get('INJ_REFJD',str(epochs[0]))); w0=wcss[0]; H,W=frames[0].shape
        # inject at the fixed cutout POS so the synthetic object lies in the all-frame overlap
        import os as _os
        _ie=float(_os.environ.get('INJ_EAST_AS','0'));_in=float(_os.environ.get('INJ_NORTH_AS','0'))
        _inj_ra=POSRA+_ie/np.cos(np.deg2rad(POSDEC))/3600.0;_inj_dec=POSDEC+_in/3600.0
        xstart,y0tmp=map(float,w0.all_world2pix(_inj_ra,_inj_dec,0));ystart=y0tmp
        ra0,de0=map(float,w0.all_pix2world(xstart,ystart,0))
        th=math.radians(inject_angle)
        # scan angle is pixel-frame motion: x positive, y positive. Convert through Jacobian approximately.
        J=pix_to_sky_jacobian(w0,xstart,ystart)
        vx_pix=inject_rate*math.cos(th)/3600.0/PIXSCALE
        vy_pix=inject_rate*math.sin(th)/3600.0/PIXSCALE
        skyv=J@np.array([vx_pix,vy_pix]) # deg/hr east, north
        flux=10**(-0.4*(inject_mag-zpt0)) # integrated counts/sec in first-frame photometric units
        truth={'ra0':ra0,'de0':de0,'xstart0':xstart,'ystart0':ystart,'rate':inject_rate,'angle':inject_angle,'mag':inject_mag,'positions':[]}
        for i,(jd,w) in enumerate(zip(epochs,wcss)):
            dt=(jd-refjd)*24.0
            dra=skyv[0,0]*dt if False else None
        # use simpler tangent propagation: east/north degree offsets
        for i,(jd,w,h) in enumerate(zip(epochs,wcss,hdrs)):
            dt=(jd-refjd)*24.0
            east=skyv[0]*dt;north=skyv[1]*dt
            dec=de0+north
            ra=ra0+east/np.cos(np.deg2rad(dec))
            xx,yy=map(float,w.all_world2pix(ra,dec,0))
            # exposure-specific zero point scaling already applied; use first-frame-equivalent flux
            add_mover(frames[i],xx,yy,flux)
            truth['positions'].append({'frame':i,'x_native':xx,'y_native':yy,'ra':ra,'dec':dec})
    # align to first frame by moving fixed cutout POS to same pixel coordinate
    x0,y0=map(float,wcss[0].all_world2pix(POSRA,POSDEC,0))
    # pad to common array shape first (padding at right/bottom preserves WCS pixel coordinates)
    maxH=max(d.shape[0] for d in frames);maxW=max(d.shape[1] for d in frames)
    padded=[];masks=[]
    for d in frames:
        pad=np.zeros((maxH,maxW),dtype=np.float32);pad[:d.shape[0],:d.shape[1]]=d
        m=np.zeros((maxH,maxW),dtype=np.float32);m[:d.shape[0],:d.shape[1]]=1
        padded.append(pad);masks.append(m)
    frames=padded
    aligned=[];amasks=[];shifts=[]
    for i,(d,w,m) in enumerate(zip(frames,wcss,masks)):
        x,y=map(float,w.all_world2pix(POSRA,POSDEC,0))
        shifty=y0-y;shiftx=x0-x
        shifts.append((shiftx,shifty))
        aligned.append(ndi_shift(d,shift=(shifty,shiftx),order=1,mode='constant',cval=0.0,prefilter=False))
        amasks.append(ndi_shift(m,shift=(shifty,shiftx),order=0,mode='constant',cval=0.0,prefilter=False)>0.5)
    # update truth coords into aligned frame coordinates
    if truth:
        for i,p in enumerate(truth['positions']):
            sx,sy=shifts[i]
            p['x_aligned']=p['x_native']+sx;p['y_aligned']=p['y_native']+sy
    arr=np.stack(aligned).astype(np.float32)
    del aligned,frames
    H,W=arr.shape[1:]
    # mask outer edges generously (alignment + subtraction edge artifacts)
    edge=28
    valid=np.zeros((H,W),bool);valid[edge:-edge,edge:-edge]=True
    # restrict to pixels covered by every padded/aligned exposure; essential when the fixed sky position crosses CCD boundaries
    cover=np.ones((H,W),bool)
    for m in amasks: cover &= m
    valid &= cover
    # median template subtraction
    templ=np.median(arr,axis=0)
    res=[]
    noises=[]
    for i in range(arr.shape[0]):
        rr=arr[i]-templ
        # normalize independent noise level; robust sigma away from edges
        ns=robust_sigma(rr[edge:-edge,edge:-edge])
        if not np.isfinite(ns) or ns<=0:ns=1.0
        rr=rr/ns
        rr[~valid]=0
        rr[~np.isfinite(rr)]=0
        if os.environ.get('SCAN_LOCALNOISE','0')=='1':
            lw=int(os.environ.get('SCAN_LOCALNOISE_WIN','41'))
            m1=uniform_filter(rr,size=lw,mode='constant')
            m2=uniform_filter(rr*rr,size=lw,mode='constant')
            loc=np.sqrt(np.maximum(m2-m1*m1,1e-6))
            loc=np.maximum(loc,float(os.environ.get('SCAN_LOCALNOISE_MIN','0.5')))
            rr=(rr/loc).astype(np.float32)
        aper=int(os.environ.get("SCAN_APER","1"))
        msig=float(os.environ.get('SCAN_MATCHED_SIG','0'))
        if msig>0:
            # Gaussian matched filter. gaussian_filter applies a unit-sum kernel; dividing by
            # sqrt(sum(w^2)) preserves unit white-noise variance while concentrating PSF flux.
            rad=max(2,int(math.ceil(3*msig)))
            yyk,xxk=np.mgrid[-rad:rad+1,-rad:rad+1]
            kern=np.exp(-(xxk*xxk+yyk*yyk)/(2*msig*msig));kern=kern/kern.sum()
            renorm=float(np.sqrt(np.sum(kern*kern)))
            rr=(gaussian_filter(rr,sigma=msig,mode='constant')/max(renorm,1e-9)).astype(np.float32)
        elif aper>1:
            # small-aperture filtering: uniform_filter returns the mean over
            # aper^2 pixels; multiplying by aper gives sum/sqrt(npix), preserving
            # white-noise sigma while recovering flux spread across a multi-pixel PSF.
            rr=(uniform_filter(rr,size=aper,mode="constant")*aper).astype(np.float32)
        res.append(rr.astype(np.float32));noises.append(float(ns))
    maskth=float(os.environ.get('SCAN_MASK_TH','0'))
    maskfrac=0.0
    if maskth>0 and res:
        from scipy.ndimage import binary_dilation
        rrstack=np.stack(res)
        if os.environ.get('SCAN_MASK_MODE','max')=='count':
            # Persistent-artifact mask: a pixel must be hot in several frames.
            # Max-masking union-masks the entire trail of bright movers in deep data.
            minhit=int(os.environ.get('SCAN_MASK_MINHIT',str(max(2,int(np.ceil(0.5*len(res)))))))
            hot=(np.sum(np.abs(rrstack)>maskth,axis=0)>=minhit)
        else:
            hot=np.max(np.abs(rrstack),axis=0)>maskth
        hot=binary_dilation(hot,iterations=int(os.environ.get('SCAN_MASK_DIL','3')))
        if os.environ.get('SCAN_STAR_MASK','0')=='1':
            # Bright-source mask: PSF-variability residuals at bright stars are pixel-coherent
            # across frames and dominate extraction. Detect template peaks and mask adaptively-
            # sized disks: contiguous area above sky+NSIG2*sigma around each peak, plus margin.
            from scipy.ndimage import maximum_filter as _maxf, label as _label
            tsig=robust_sigma(templ[np.isfinite(templ)])
            tmed=float(np.median(templ[np.isfinite(templ)]))
            fstar=float(os.environ.get('SCAN_STAR_MASK_NSIG','15'))
            tmin=max(float(os.environ.get('SCAN_STAR_MASK_MIN','0')),tmed+fstar*tsig)
            mf=_maxf(templ,size=15)
            starpk=(templ==mf)&(templ>tmin)
            wingk=float(os.environ.get('SCAN_STAR_MASK_WINGNSIG','5'))
            margin=int(os.environ.get('SCAN_STAR_MASK_MARGIN','15'))
            maxr=int(os.environ.get('SCAN_STAR_MASK_MAXR','90'))
            wingmask = templ > (tmed+wingk*tsig)
            wlab,_nl = _label(wingmask)
            yyg,xxg=np.mgrid[0:templ.shape[0],0:templ.shape[1]]
            nwmask=0
            for sy,sx in zip(*np.nonzero(starpk)):
                reg = wlab[sy,sx]
                if reg>0:
                    ys2,xs2=np.nonzero(wlab==reg)
                    r=int(max(np.abs(ys2-sy).max(),np.abs(xs2-sx).max()))+margin
                else:
                    r=int(os.environ.get('SCAN_STAR_MASK_RAD','18'))
                r=min(r,maxr)
                hot |= ((yyg-sy)**2+(xxg-sx)**2 <= r*r)
                nwmask+=1
            print('star mask peaks', nwmask, flush=True)
        maskfrac=float(np.mean(hot))
        for i in range(len(res)):res[i][hot]=0.0
        del rrstack
    del arr,templ
    refjd=epochs[0]
    rates=np.array([float(z) for z in os.environ.get('SCAN_RATES','1.0,1.5,2.0,2.5,3.0,3.5,4.0,4.75,5.5').split(',')])
    retro_center=None
    if os.environ.get('SCAN_ANGLE_MODE')=='retrograde':
        from astropy.coordinates import get_sun
        from astropy import units as u
        # Reflex parallax direction from first principles: project the apparent solar
        # angular velocity onto the plane perpendicular to the target line of sight.
        # At opposition this is the retrograde decreasing-ecliptic-longitude direction;
        # away from exact opposition it follows the actual Sun/Earth geometry.
        tmid=Time(epochs[len(epochs)//2],format='jd')
        def unit_sun(tt):
            q=get_sun(tt).icrs.cartesian.xyz.value
            return q/np.linalg.norm(q)
        ds=unit_sun(tmid+0.5*u.day)-unit_sun(tmid-0.5*u.day)
        rar=math.radians(POSRA);decr=math.radians(POSDEC)
        nvec=np.array([math.cos(decr)*math.cos(rar),math.cos(decr)*math.sin(rar),math.sin(decr)])
        v=ds-nvec*np.dot(ds,nvec)
        eastvec=np.array([-math.sin(rar),math.cos(rar),0.0])
        northvec=np.array([-math.cos(rar)*math.sin(decr),-math.sin(rar)*math.sin(decr),math.cos(decr)])
        east=float(np.dot(v,eastvec));north=float(np.dot(v,northvec))
        xx0,yy0=map(float,wcss[0].all_world2pix(POSRA,POSDEC,0))
        J=pix_to_sky_jacobian(wcss[0],xx0,yy0)
        pix=np.linalg.solve(J,np.array([east,north]))
        retro_center=float(math.degrees(math.atan2(pix[1],pix[0]))%360)
        width=float(os.environ.get('SCAN_RETRO_WIDTH','40'));step=float(os.environ.get('SCAN_ANGLE_STEP','5'))
        angles=np.array([(retro_center+z)%360 for z in np.arange(-width,width+0.5*step,step)])
    else:
        angles=np.array([float(z) for z in os.environ.get('SCAN_ANGLES',','.join(str(x) for x in np.arange(0,360,30.0))).split(',')])
    # PER-CHANNEL extraction: each (rate,angle) channel is peak-extracted independently.
    # A real mover appears in its correct channel with the correct vector; noise peaks carry
    # random vectors. Cross-night velocity-consistent linkage then discriminates without the
    # best-over-vector noise inflation that caps single-night extraction.
    chsnr=float(os.environ.get('SCAN_CHSNR',str(snrthr)))
    dev=('cuda' if (os.environ.get('SCAN_DEVICE','auto')!='cpu' and __import__('torch').cuda.is_available()) else 'cpu');print('scan device:',dev,flush=True);chan=scan_channels_gpu(res,epochs,rates,angles,PIXSCALE,refjd,1.0,device=dev,snrthr=chsnr,sep=int(os.environ.get('SCAN_CHSEP','9')),max_per_channel=int(os.environ.get('SCAN_CHMAX','400')))
    peaks=[]
    # for injection diagnostics, also compute the full best-over-vector map cheaply only if saving arrays
    best=np.zeros((H,W),dtype=np.float32)
    if len(chan):
        order=np.argsort(chan[:,2])[::-1]
    else:
        order=[]
    grid={}
    for k in order:
        x=float(chan[k,0]);y=float(chan[k,1]);snr=float(chan[k,2]);rate=float(chan[k,3]);ang=float(chan[k,4])
        if not (0<=int(round(y))<H and 0<=int(round(x))<W):continue
        if not valid[int(round(y)),int(round(x))]:continue
        # dedupe only when BOTH nearby in position and similar in vector: same physical blob in adjacent channels
        cx=int(x//8);cy=int(y//8);dup=False
        for gx in (cx-1,cx,cx+1):
            for gy in (cy-1,cy,cy+1):
                for pi in grid.get((gx,gy),()):
                    p=peaks[pi]
                    if (x-p['x'])**2+(y-p['y'])**2<6**2 and abs(rate-p['rate'])<0.25 and min(abs(ang-p['angle']),360-abs(ang-p['angle']))<8:
                        dup=True;break
                if dup:break
            if dup:break
        if dup:continue
        ra,dec=map(float,wcss[0].all_pix2world(x,y,0))
        th=math.radians(ang)
        vx=rate*math.cos(th)/3600.0/PIXSCALE;vy=rate*math.sin(th)/3600.0/PIXSCALE
        J=pix_to_sky_jacobian(wcss[0],x,y);sv=J@np.array([vx,vy])
        # along-track per-frame residuals at the candidate trajectory; key artifact diagnostic
        trackvals=[]
        for ii,jd in enumerate(epochs):
            dt=(jd-refjd)*24.0
            shift_as=rate*dt
            dx=(shift_as*math.cos(th))/(PIXSCALE*3600.0)
            dy=(shift_as*math.sin(th))/(PIXSCALE*3600.0)
            xx0=x+dx;yy0=y+dy
            if 2<=xx0<W-2 and 2<=yy0<H-2:
                trackvals.append(float(map_coordinates(res[ii],[[yy0],[xx0]],order=1,mode='constant',cval=0.0)[0]))
        arrv=np.array(trackvals,float) if trackvals else np.array([0.0])
        posfrac=float(np.mean(arrv>0));medv=float(np.median(arrv));meanv=float(np.mean(arrv))
        mmratio=0.0
        rbprob,rbf=rb_predict(arrv)
        peaks.append({'x':x,'y':y,'snr':snr,'rate':rate,'angle':ang,'ra':ra,'dec':dec,'east_as_hr':float(sv[0]*3600),'north_as_hr':float(sv[1]*3600),'mean_med_ratio':0.0,'track_posfrac':posfrac,'track_mean':meanv,'track_med':medv,'track_n':int(len(trackvals)),'rb_prob':rbprob,'posc1':rbf.get('posc1',0),'posc05':rbf.get('posc05',0),'best_run_frac':rbf.get('best_run_frac',0),'npos_gt3':rbf.get('npos_gt3',0)})
        grid.setdefault((cx,cy),[]).append(len(peaks)-1)
        if len(peaks)>=int(os.environ.get("MAX_PEAKS","8000")):break
    # injection recovery metrics
    inj=None
    if truth:
        # compare best SNR in +-3 px of aligned reference-epoch truth position
        p0=truth['positions'][0]; xt=p0['x_aligned'];yt=p0['y_aligned']
        xlo=max(0,int(xt)-4);xhi=min(W,int(xt)+5);ylo=max(0,int(yt)-4);yhi=min(H,int(yt)+5)
        rx=xt;ry=yt
        # nearest extracted channel peak to truth
        if peaks:
            dd=[(math.hypot(p['x']-xt,p['y']-yt),p) for p in peaks]
            dd.sort(key=lambda z:z[0])
            rx=dd[0][1]['x'];ry=dd[0][1]['y']
        # decisive diagnostic: SNR when scanning exactly the injected rate/angle, regardless of artifact peaks at other trial vectors
        single_mean,single_med,sp=scan_gpu_robust(res,epochs,[inject_rate],[inject_angle],PIXSCALE,refjd,1.0,device=dev)
        single=single_med
        correct=float(single[int(round(yt)),int(round(xt))])
        vals=single[valid]
        pct=float(100.0*np.mean(vals<correct))
        tvals=[]
        for ii,p in enumerate(truth['positions']):
            xx=p['x_aligned'];yy=p['y_aligned']
            if 2<=xx<W-2 and 2<=yy<H-2:
                tvals.append(float(map_coordinates(res[ii],[[yy],[xx]],order=1,mode='constant',cval=0.0)[0]))
        # rank of nearest-to-truth peak among all channel peaks, and its vector error
        nearinfo={}
        if peaks:
            dd=[(math.hypot(p['x']-xt,p['y']-yt),pi,p) for pi,p in enumerate(peaks)]
            dd.sort(key=lambda z:z[0])
            ne=dd[0]
            nearinfo={'nearest_dist_px':float(ne[0]),'nearest_rank':int(ne[1]),'nearest_snr':float(ne[2]['snr']),'nearest_rate':float(ne[2]['rate']),'nearest_angle':float(ne[2]['angle']),'nearest_east':float(ne[2]['east_as_hr']),'nearest_north':float(ne[2]['north_as_hr'])}
        inj={'truth_x':xt,'truth_y':yt,'rec_x':float(rx),'rec_y':float(ry),'rec_snr':float(nearinfo.get('nearest_snr',0)),'rec_rate':float(nearinfo.get('nearest_rate',0)),'rec_angle':float(nearinfo.get('nearest_angle',0)),'dx':float(rx-xt),'dy':float(ry-yt),'correct_vector_snr':correct,'correct_vector_percentile':pct,'truth_series':tvals,'truth_series_mean':float(np.mean(tvals)) if tvals else 0.0,'truth_series_med':float(np.median(tvals)) if tvals else 0.0,'positions':truth['positions'],**nearinfo}
    maxsnr=float(max([p['snr'] for p in peaks],default=0.0))
    summary={'date':date,'refjd':refjd,'exposure_ids':[r['filename'] for r in rows],'nframes':len(rows),'first':rows[0]['date_obs'],'last':rows[-1]['date_obs'],'arc_hours':(epochs[-1]-epochs[0])*24.0,'shape':[H,W],'shifts':shifts,'noise_norms':noises,'maskfrac':maskfrac,'maskth':maskth,'retro_center':retro_center,'npeaks':len(peaks),'maxsnr':maxsnr,'injection':inj,'channel_scan':True}
    with open(os.path.join(outdir,f'{date}_peaks.csv'),'w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=['x','y','snr','rate','angle','ra','dec','east_as_hr','north_as_hr','mean_med_ratio','track_posfrac','track_mean','track_med','track_n','rb_prob','posc1','posc05','best_run_frac','npos_gt3']);wr.writeheader();wr.writerows(peaks)
    with open(os.path.join(outdir,f'{date}_summary.json'),'w') as f:json.dump(summary,f,indent=2)
    print(json.dumps({k:summary[k] for k in ['date','nframes','arc_hours','npeaks','maxsnr']},indent=2))
    if inj:print('injection',json.dumps({k:inj[k] for k in ['rec_snr','rec_rate','rec_angle','dx','dy','correct_vector_snr','correct_vector_percentile','nearest_dist_px','nearest_rank'] if k in inj},indent=2))

if __name__=='__main__':
    manifest=sys.argv[1];date=sys.argv[2];outdir=sys.argv[3]
    injmag=float(sys.argv[4]) if len(sys.argv)>4 and sys.argv[4]!='none' else None
    injrate=float(sys.argv[5]) if len(sys.argv)>5 else 2.5
    injangle=float(sys.argv[6]) if len(sys.argv)>6 else 180.0
    scan_night(manifest,date,outdir,inject_mag=injmag,inject_rate=injrate,inject_angle=injangle,snrthr=float(os.environ.get('SCAN_SNRTHR','6.0')))
