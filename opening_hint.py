# SPDX-License-Identifier: GPL-3.0-or-later
"""Suggest a mouth only for a bright partial rim around a dark recess."""
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
import hashlib,json

def suggest(review):
    record=json.loads((review/'review.json').read_text())
    path=review/'cutout.png'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=record['files']['cutout.png']:
        raise ValueError('Cutout changed. Prepare again.')
    try:
        import cv2 as cv
    except ImportError:
        return None
    cv.setNumThreads(1)
    im=cv.resize(np.array(Image.open(path).convert('RGB')),(240,240))
    gray=cv.cvtColor(im,cv.COLOR_RGB2GRAY)
    mask=im.min(2)<224
    if mask.sum()<2400:return None
    bright=(gray>max(135,np.median(gray[mask])+55))&mask
    regions=cv.morphologyEx(bright.astype('uint8'),cv.MORPH_CLOSE,np.ones((5,5),np.uint8))
    count,labels,stats,_=cv.connectedComponentsWithStats(regions)
    candidates=[]
    for i in range(1,count):
        x,y,w,h,area=map(int,stats[i])
        if min(w,h)<40 or max(w,h)>220 or not .14<area/(w*h)<.48:continue
        if mask[y:y+h,x:x+w].mean()<.72:continue
        core=gray[y+h//4:y+3*h//4,x+w//4:x+3*w//4]
        if np.median(core)>86 or np.mean(core>135)>.30:continue
        region=(labels==i)&bright
        yy,xx=np.nonzero(region)
        # Require a continuous return along three sides. A bright isolated patch is insufficient.
        sides=[xx<x+w*.25,xx>x+w*.75,yy<y+h*.25,yy>y+h*.75]
        if sum(s.mean()>.09 for s in sides)<3:continue
        distance=cv.distanceTransform(region.astype('uint8'),cv.DIST_L2,3)
        sy,sx=np.unravel_index(distance.argmax(),distance.shape)
        if distance[sy,sx]<2.5:continue
        candidates.append(([v/240 for v in (x,y,x+w,y+h)],[(sx+.5)/240,(sy+.5)/240]))
    if len(candidates)!=1:return None
    return tuple([round(float(v),4) for v in values] for values in candidates[0])

def inspect_pack(args):
    match=suggest(args.review)
    if not match:
        print('unknown | Inspect the original. Confirm closed only for a continuous visible shell. For a visible opening mark --mouth and --lining manually.')
        return
    box,sample=match
    im=Image.open(args.review/'cutout.png').convert('RGB')
    draw=ImageDraw.Draw(im)
    draw.rectangle(tuple(round(v*im.size[i%2]) for i,v in enumerate(box)),outline='#16e5cc',width=3)
    x,y=[round(v*n) for v,n in zip(sample,im.size)]
    draw.ellipse((x-6,y-6,x+6,y+6),outline='#fe3377',width=3)
    dest=args.review/'opening-preview.png'
    if dest.exists():
        if Image.open(dest).convert('RGB').tobytes()!=im.tobytes():
            raise ValueError('Existing preview differs. Prepare a fresh folder.')
    else:
        with dest.open('xb') as out:im.save(out,format='PNG')
    print('Unclassified region only. Inspect the main compartment and supply a reviewed panel mask for open packs.')
