# SPDX-License-Identifier: GPL-3.0-or-later
import sys, json, hashlib, argparse
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from carbon_materials_blender import CARBON_UV_BANDS
from parametric_spec import FAMILIES

def materials(rgb):
    result={}
    for i,role in enumerate(CARBON_UV_BANDS):
        m=bpy.data.materials.new(role)
        m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        m.diffuse_color=(*(float(v)*[1,.63,.38,.29,.18,.48,.12,.8][i] for v in rgb),1)
        p.inputs['Base Color'].default_value=m.diffuse_color
        p.inputs['Metallic'].default_value=float(i==7)
        p.inputs['Roughness'].default_value=.37 if i==7 else .81
        if i<4:p.inputs['Sheen Weight'].default_value=.14
        result[role]=m
    return result

def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('family',choices=sorted(FAMILIES))
    parser.add_argument('image',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--depth',type=float)
    parser.add_argument('--sculta',type=Path,help='Local Sculta CLI for optional pouch badge')
    parser.add_argument('--fit-photo',action='store_true')
    from pack_review import options,evidence
    options(parser)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    pack=evidence(args,args.fit_photo)
    im=bpy.data.images.load(str(args.image.resolve()))
    w,h=im.size
    a=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(a)
    a=a.reshape(h,w,4)[::-1]
    mask=(a[:,:,3]>.5)&(a[:,:,:3].min(axis=2)<.88)
    y,x=np.where(mask)
    if len(x)<100 or np.ptp(y) < 20:raise ValueError('Use a larger silhouette on white')
    widths=np.array([np.any(row,axis=0).sum() for row in np.array_split(mask[y.min():y.max()+1],20)])
    params=dict(aspect_wh=float((x.max()-x.min()+1)/(y.max()-y.min()+1)),silhouette_profile_20=(widths/widths.max()).tolist())
    if args.fit_photo and args.family in ('hoodie_jacket','field_jacket'):
        # Measure actual outer reach, not the total occupied pixels in disjoint rows.
        span=[]
        for rows in np.array_split(mask[y.min():y.max()+1],20):
            bounds=[np.ptp(np.flatnonzero(row))+1 for row in rows if row.any()]
            span.append(float(np.median(bounds)/(y.max()-y.min()+1)) if bounds else 0.)
        params['photo_span']=span
    if args.depth is not None:
        if not .1<=args.depth<=1:raise ValueError('depth must be 0.1 to 1')
        params['depth_to_width_ratio']=args.depth
    if pack and pack['state']=='open':
        from pack_review import measure
        measure(pack,args.panels,mask,a)
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    trace=dict(tool_id='carbon_parametric',tool_version='1.1 Community 0.1.0-rc6-polish',route=args.family,reference_sha256=hashlib.sha256(args.image.read_bytes()).hexdigest())
    cfg=dict(family=args.family,out_dir=str(out),params=params,rgb=np.median(a[mask,:3],axis=0).tolist(),trace=trace)
    if args.fit_photo and args.family in ('hoodie_jacket','field_jacket'):
        # Exclude extreme highlights and dark trim on the upper body.
        zone=mask.copy()
        zone[:y.min()+int(.28*np.ptp(y))]=False
        zone[y.min()+int(.77*np.ptp(y)):]=False
        samples=a[zone,:3]
        if len(samples)>100:
            cfg['rgb']=(.7*np.median(a[mask,:3],axis=0)+.3*np.median(samples,axis=0)).tolist()
    if pack:
        if 'pocket' in pack:
            pack['shell_rgb']=cfg['rgb']
            pack['aspect']=w/h
            trace['tool_version']='1.1 Community RC7 Volume'
        cfg['pack']=pack
        trace['pack']=pack
        if pack['state']=='open':
            cfg['rgb']=[v*.48 for v in pack['shell_rgb']]
            trace['tool_version']='1.1 Community RC7 Volume'
    if args.sculta:
        if args.family!='utility_pouch':
            parser.error('Sculta only supports utility_pouch')
        cfg['sculta']=str(args.sculta.resolve())
    path=out/'input.json'
    path.write_text(json.dumps(cfg,indent=2),encoding='utf8')
    sys.argv=['community','--',str(path)]
    import parametric_runner
    parametric_runner.main()

if __name__=='__main__':run()
