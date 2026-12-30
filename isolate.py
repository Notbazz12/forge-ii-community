# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional CPU cutout for a centered, complete foreground item."""
import numpy as np
from PIL import Image

def isolate(image):
    try:
        import cv2 as cv
    except ImportError:
        raise ValueError('Install opencv-python-headless or use --mask') from None
    cv.setNumThreads(1)
    cv.setRNGSeed(11)
    small=image.copy()
    small.thumbnail((640,640))
    rgb=np.asarray(small)
    h,w=rgb.shape[:2]
    y,x=np.mgrid[:h,:w]
    u,v=(x+.5)/w,(y+.5)/h
    lab=cv.cvtColor(rgb,cv.COLOR_RGB2LAB).astype('float32')
    center=(abs(u-.5)<.15)&(abs(v-.5)<.19)
    rim=(u<.035)|(u>.965)|(v<.028)|(v>.972)
    mid=np.median(lab[center],axis=0)
    bg=np.median(lab[rim],axis=0)
    distance=lambda ref:np.linalg.norm((lab-ref)*[.60,1.5,1.5],axis=2)
    fgdist=distance(mid)
    bgdist=distance(bg)
    if np.median(bgdist[center])<12:
        raise ValueError('Weak center contrast. Use --crop or --mask.')
    prior=(fgdist<bgdist)&(u>.06)&(u<.94)&(v>.055)&(v<.945)
    seeds=np.where(prior,cv.GC_PR_FGD,cv.GC_PR_BGD).astype('uint8')
    seeds[rim]=cv.GC_BGD
    seeds[center&(fgdist<=np.percentile(fgdist[center],30))]=cv.GC_FGD
    try:
        cv.grabCut(rgb,seeds,None,None,None,4,cv.GC_INIT_WITH_MASK)
    except cv.error:
        raise ValueError('Uncertain segmentation. Supply --mask.') from None
    raw=seeds&1
    # Sever narrow hangers before testing the number of substantial islands.
    r=max(2,round(min(w,h)*.012))
    disk=cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,2*r+1))
    opened=cv.morphologyEx(raw,cv.MORPH_OPEN,disk)
    count,labels,stats,_=cv.connectedComponentsWithStats(opened)
    if count<2:
        raise ValueError('Empty cutout')
    areas=stats[1:,cv.CC_STAT_AREA]
    i=1+int(areas.argmax())
    if np.sum(areas)-areas.max()>.07*areas.max():
        raise ValueError('Multiple regions. Use --crop or --mask.')
    main=(labels==i).astype('uint8')
    if np.mean(main[center])<.62:
        raise ValueError('Unclear subject. Supply --mask.')
    if np.sum(main&cv.dilate(rim.astype('uint8'),np.ones((3,3),np.uint8)))>.12*min(w,h):
        raise ValueError('Potentially clipped subject. Supply --mask.')
    main=cv.morphologyEx(main,cv.MORPH_CLOSE,np.ones((3,3),np.uint8))
    return Image.fromarray(main*255).resize(image.size,Image.Resampling.NEAREST)
