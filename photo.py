# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline cutout review. Nothing is generated until a specific preview is approved."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps, ImageFilter
from parametric_spec import FAMILIES

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def single(mask):
    # Measure connected regions on a bounded grid. Reject clutter instead of silently selecting it.
    small=mask.copy()
    small.thumbnail((384,384),Image.Resampling.NEAREST)
    grid=np.pad(np.asarray(small)>127,1)
    areas=[]
    for y,x in zip(*np.where(grid)):
        if not grid[y,x]:
            continue
        stack=[(int(y),int(x))]
        grid[y,x]=False
        pixels=[]
        while stack:
            j,i=stack.pop()
            pixels.append((i-1,j-1))
            for a,b in ((j-1,i),(j+1,i),(j,i-1),(j,i+1)):
                if grid[a,b]:
                    stack.append((a,b))
                    grid[a,b]=False
        areas.append(pixels)
    if not areas:
        raise ValueError('Empty mask')
    areas.sort(key=len,reverse=True)
    area=len(areas[0])
    if len(areas)>1 and sum(map(len,areas[1:]))>area*.025:
        raise ValueError('Multiple objects or clutter. Isolate one item with --crop or --mask.')
    if not .035 < area/grid.size < .84:
        raise ValueError('Ambiguous coverage. Use --mask.')
    if any(x in (0,small.width-1) or y in (0,small.height-1) for x,y in areas[0]):
        raise ValueError('Subject touches frame. Use a complete view or --mask.')
    if len(areas)>1:
        keep=Image.new('L',small.size)
        for xy in areas[0]:
            keep.putpixel(xy,255)
        keep=keep.filter(ImageFilter.MaxFilter(5)).resize(mask.size,Image.Resampling.NEAREST)
        mask=Image.fromarray(np.minimum(np.asarray(mask),np.asarray(keep)))
    return mask

def prepare(a):
    with Image.open(a.image) as src:
        if src.format not in ('JPEG','PNG') or src.width*src.height>20000000:
            raise ValueError('Use JPEG or PNG up to 20 MP')
        im=ImageOps.exif_transpose(src).convert('RGB')
    box=a.crop or (0,0,*im.size)
    x,y,r,b=box
    if not (0<=x<r<=im.width and 0<=y<b<=im.height):
        raise ValueError('Invalid crop')
    size=im.size
    im=im.crop(box)
    im.thumbnail((1024,1024))
    if min(im.size)<64:
        raise ValueError('Too small')
    if a.mask:
        with Image.open(a.mask) as m:
            if m.size!=size or m.format!='PNG':
                raise ValueError('Mask must match upright original dimensions')
            mask=m.convert('L').crop(box).resize(im.size).point(lambda v:255 if v>=128 else 0)
    else:
        rgb=np.asarray(im,dtype=np.float32)
        edge=np.concatenate((rgb[:4].reshape(-1,3),rgb[-4:].reshape(-1,3),
                             rgb[:,:4].reshape(-1,3),rgb[:,-4:].reshape(-1,3)))
        bg=np.median(edge,axis=0)
        dist=lambda p:np.max(abs(p-bg),axis=-1)
        spread=np.percentile(dist(edge),95)
        a.grabcut = a.grabcut and spread>10
        if a.grabcut:
            from isolate import isolate
            mask=isolate(im)
        elif spread>45:
            raise ValueError('Complex border. Use --crop or supply --mask.')
        else:
            mask=Image.fromarray((dist(rgb)>max(24,spread+12)).astype('uint8')*255)
            mask=mask.filter(ImageFilter.MedianFilter(5))
    mask=single(mask)
    cut=Image.composite(im,Image.new('RGB',im.size,'white'),mask)
    if np.mean(np.asarray(cut).min(axis=2)[np.asarray(mask)>0]<224)<.90:
        raise ValueError('Too much near-white fabric for the Carbon silhouette reader')
    cut=ImageOps.expand(cut.crop(mask.getbbox()),16,'white')
    preview=Image.new('RGB',(im.width*3,im.height),'#373737')
    for i,pic in enumerate([im,mask,ImageOps.contain(cut,im.size)]):
        preview.paste(pic,(im.width*i+(im.width-pic.width)//2,(im.height-pic.height)//2))
    a.review.mkdir(parents=True)
    for key,pic in [('preview',preview),('mask',mask),('cutout',cut)]:
        pic.save(a.review/(key+'.png'))
    meta=dict(original=digest(a.image),crop=box,method='manual' if a.mask else ('grabcut' if a.grabcut else 'border'),
              files={p.name:digest(p) for p in a.review.glob('*.png')})
    record=a.review/'review.json'
    record.write_text(json.dumps(meta,indent=2))
    print('Inspect',a.review/'preview.png','then use --confirm',digest(record)[:16])

def generate(a):
    record=a.review/'review.json'
    if a.confirm!=digest(record)[:16]:
        raise ValueError('Review code mismatch')
    data=json.loads(record.read_text())
    for name in ('mask.png','cutout.png','preview.png'):
        if digest(a.review/name)!=data['files'][name]:
            raise ValueError('Review changed. Prepare again.')
    from pack_review import evidence
    state=evidence(a)
    cmd=[a.blender,'-t','3','-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
         '-P',str(Path(__file__).with_name('community.py').resolve()),'--',a.family,
         str((a.review/'cutout.png').resolve()),str(a.output.resolve())]
    cmd+=['--fit-photo']
    if state:
        cmd+=['--pack-state',state['state']]
        if a.features:cmd+=['--features',*a.features]
        if a.front:cmd+=['--front',*map(str,a.front)]
        if a.pocket:cmd+=['--pocket',*map(str,a.pocket)]
        if state['state']=='open':
            cmd+=['--compartment','main','--panels',str(a.panels.resolve()),'--lining',*map(str,a.lining)]
    if a.sculta:
        cmd+=['--sculta',str(a.sculta.resolve())]
    subprocess.run(cmd,check=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(required=True)
    p=sub.add_parser('prepare')
    p.add_argument('image',type=Path)
    p.add_argument('review',type=Path)
    methods=p.add_mutually_exclusive_group()
    methods.add_argument('--mask',type=Path)
    methods.add_argument('--grabcut',action='store_true')
    p.add_argument('--crop',type=int,nargs=4)
    p.set_defaults(action=prepare)
    from opening_hint import inspect_pack
    p=sub.add_parser('inspect-pack')
    p.add_argument('review',type=Path)
    p.set_defaults(action=inspect_pack)
    p=sub.add_parser('generate')
    p.add_argument('review',type=Path)
    p.add_argument('family',choices=sorted(FAMILIES))
    p.add_argument('output',type=Path)
    p.add_argument('--confirm',required=True)
    p.add_argument('--blender',default='blender')
    p.add_argument('--sculta',type=Path)
    from pack_review import options
    options(p)
    p.set_defaults(action=generate)
    args=cli.parse_args()
    try:
        args.action(args)
    except (ValueError,OSError) as e:
        sys.exit(str(e))
