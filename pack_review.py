# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import hashlib

def options(parser):
    parser.add_argument('--pack-state',choices=['open','closed','unknown'])
    parser.add_argument('--compartment',choices=['main','pocket','unknown'])
    parser.add_argument('--panels',type=Path)
    parser.add_argument('--features',nargs='+',choices=['handle','pair','drop','tab'])
    parser.add_argument('--front',type=float,nargs=4)
    parser.add_argument('--pocket',type=float,nargs=4)
    parser.add_argument('--lining',nargs=2,type=float)

def evidence(args,photo=True):
    if args.front and (not args.pocket or not (0<=args.front[0]<args.front[2]<=1 and 0<=args.front[1]<args.front[3]<=1)):raise ValueError('Review front bounds')
    if args.pocket and args.pack_state!='closed':raise ValueError('Closed front pocket only')
    if args.pack_state=='closed' and args.family=='civil_backpack' and photo and args.pocket and not (args.compartment or args.lining or args.panels):
        l,t,r,b=args.pocket
        if not(0<=l<r<=1 and 0<=t<b<=1 and r-l>.2 and b-t>.1):raise ValueError('Review pocket bounds')
        return dict(front=args.front or [0,0,1,1],state='closed',pocket=args.pocket,features=args.features or [],assumed='depth, back and straps')
    extra=args.compartment or args.panels or args.lining
    if args.family!='civil_backpack' or not photo:
        if extra or args.pack_state:raise ValueError('Use backpack photo mode')
        return
    if args.pack_state=='closed' and not extra:return dict(state='closed')
    if args.pack_state!='open' or args.compartment!='main' or not args.panels or not args.lining:
        raise ValueError('Review main compartment. Pocket or unknown is insufficient. Confirm closed alone or open with --compartment main --panels PNG --lining X Y')
    if not all(0<=v<1 for v in args.lining):raise ValueError('Normalized lining point required')
    return dict(state='open',features=args.features or [],source='reviewed-main',lining=args.lining,panels_sha256=hashlib.sha256(args.panels.read_bytes()).hexdigest(),assumed='depth, tilt, rear, folds and occluded spans')

def measure(pack,path,mask,a):
    import bpy,numpy as np
    h,w=mask.shape
    im=bpy.data.images.load(str(path.resolve()))
    if tuple(im.size)!=(w,h):raise ValueError('Panel mask must match cutout')
    raw=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(raw)
    bpy.data.images.remove(im)
    data=raw.reshape(h,w,4)[::-1]
    red,green,blue=[(c>.8)&(data[:,:,3]>.5) for c in data[:,:,:3].transpose(2,0,1)]
    if ((red&green)|(red&blue)|(green&blue)).any():raise ValueError('Use pure RGB on black')
    if min(red.sum(),green.sum())<mask.sum()*.055 or any((m&mask).sum()<.7*m.sum() for m in (red,green,blue)):
        raise ValueError('Check main opening, lid and foreground alignment')
    x,y=[int(f*n) for f,n in zip(pack['lining'],(w,h))]
    if not (red&mask)[y,x]:raise ValueError('Select lining inside red region')
    pack['lining_rgb']=np.median(a[max(0,y-4):y+5,max(0,x-4):x+5,:3].reshape(-1,3),0).tolist()
    pack['shell_rgb']=np.median(a[(blue if blue.sum()>100 else green)&mask,:3],0).tolist()
    pack['lid_rgb']=np.median(a[green&mask,:3],0).tolist()
    t=np.arange(64)*np.pi/32
    rays=np.stack([np.cos(t),np.sin(t)],1)
    for key,m in [('body',red),('lid',green)]:
        yy,xx=np.where(m)
        center=np.array([xx.mean(),yy.mean()])
        pos=center+rays[:,None,:]*np.arange(int(np.hypot(w,h)))[None,:,None]
        i,j=pos.astype(int).transpose(2,0,1)
        valid=(i>=0)&(j>=0)&(i<w)&(j<h)
        def extent(field):
            inside=valid & field[j.clip(0,h-1),i.clip(0,w-1)]
            r=(inside*np.arange(i.shape[1])).max(1)
            if r.min()<5:raise ValueError('Mark one continuous visible panel per color')
            return (np.roll(r,1)+2*r+np.roll(r,-1))/4
        r=extent(m)
        outer=np.maximum(r*1.065,extent(red|blue)) if key=='body' else r*1.045
        pack[key]=dict(center=((center-[w/2,h/2])/h).tolist(),inner=(r/h).tolist(),outer=(outer/h).tolist())

    def span(m):
        y,x=np.where(m)
        return [float(np.ptp(x)/h),float(np.ptp(y)/h)]
    pack['opening']=span(red)
    pack['cover']=span(green)
    pack['extent']=span(red|blue)
