# SPDX-License-Identifier: GPL-3.0-or-later
"""RC5 continuous armholes and surface-following sewn panels."""
import bpy
from math import pi,cos,sin,exp
from mathutils import Vector as V
from carbon_bmesh_kit import LoftedGridModel

def armholes(objects):
    by={o.name:o for o in objects}
    if 'Jacket_Torso' not in by:return
    torso=by['Jacket_Torso']
    base=[v.co.copy() for v in torso.data.vertices]
    rings=[base[j*48:j*48+48] for j in range(14)]
    model=LoftedGridModel(band='fabric_primary')
    grid=model.add_grid(rings,cycle=True,cap_ends=True,u_scale=1.9)
    # Open two windows of 12 by 4 quads. Match each 32-edge boundary to the sleeve.
    skip={48*j+(k+i)%48 for k in (0,24) for j in range(8,12) for i in range(-6,6)}
    for i in sorted(skip,reverse=True):
        model.faces.pop(i)
        model.face_uvs.pop(i)
    for side,key in ((1,'R'),(-1,'L')):
        sleeve=by['Jacket_Sleeve_'+key]
        coords=[v.co.copy() for v in sleeve.data.vertices]
        first=0 if side==1 else 24
        path=([(12,i) for i in range(6)]+[(j,6) for j in range(12,8,-1)]
             +[(8,i) for i in range(6,-6,-1)]+[(j,-6) for j in range(8,12)]+[(12,i) for i in range(-6,0)])
        opening=[rings[j][(first+side*i)%48] for j,i in path]
        arm=[[coords[32*j+((0 if side==1 else 16)+side*i)%32] for i in range(32)] for j in range(4,11)]
        rows=[opening]
        for j in range(1,5):
            t=j/5
            row=[]
            for i,(p,q) in enumerate(zip(opening,arm[0])):
                a=i*pi/16
                lift=max(0,cos(a))
                offset=V((side*(.018*lift-.013*max(0,-cos(a))),.008*sin(a),.036*lift+.009))
                row.append(p.lerp(q,t)+offset*sin(pi*t))
            rows.append(row)
        rows.extend(arm)
        ids=model.add_grid(rows,cycle=True)
        model.cap_ring(ids[-1],rows[-1])
        objects.remove(sleeve)
        bpy.data.objects.remove(sleeve,do_unlink=True)
    shell=model.to_object('Continuous',torso.active_material,torso.users_collection[0],piece_group='torso_sleeves',asset_family=torso.get('asset_family','upper'))
    torso.data=shell.data
    bpy.data.objects.remove(shell,do_unlink=True)
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(torso.data)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    assert all(e.is_manifold for e in bm.edges)
    zone=[v for v in bm.verts if .14<abs(v.co.x)<.32 and .05<v.co.z<.306]
    for _ in range(4):
        bmesh.ops.smooth_vert(bm,verts=zone,factor=.47,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.to_mesh(torso.data)
    bm.free()
    torso.data.update()

def conform(objects):
    from tailoring import tree
    by={o.name:o for o in objects}
    for name in ('Jacket_Hem','Pants_Waistband','Pants_Cuff_L','Pants_Cuff_R'):
        if name not in by:continue
        o=by[name]
        for v in o.data.vertices:
            x,y,z=v.co
            if name=='Pants_Waistband':
                t=(z-.43)/.08
                v.co.x*=1.014-.048*t
                v.co.y*=1.021-.091*t
                v.co.z+=.003*sin(8*x)+.005*cos(21*x)-.005*exp(-(x/.117)**2)*max(0,-y/.12)
            elif name=='Jacket_Hem':
                v.co.z+=.005*sin(21*x)+.003*cos(26*y)
                v.co.y*=1+.012*cos(89*x)
        o.data.update()
    if 'Jacket_Torso' in by:
        b=tree(by['Jacket_Torso'].data)
        for obj in objects:
            if not obj.name.startswith(('Jacket_Kangaroo','Pocket_Welt')):continue
            vs=obj.data.vertices
            back=max(v.co.y for v in vs)
            for v in vs:
                x,y,z=v.co
                h=b.ray_cast(V((x,-2,z)),V((0,1,0)))[0]
                if h is not None:
                    if 'Welt' in obj.name:
                        v.co.y=h.y-.009+(y-back)*.24
                    else:
                        v.co.y=h.y+.0015+(y-back)*.4
            obj.data.update()
    if 'Pants_Waistband' in by:
        belt=tree(by['Pants_Waistband'].data)
        for obj in objects:
            if not obj.name.startswith('Pants_BeltLoop'):continue
            vs=obj.data.vertices
            axis=sum((v.co for v in vs),V())/len(vs)
            axis.z=0
            axis.normalize()
            for v in vs:
                pos=v.co.copy()
                hit=belt.ray_cast(pos+axis*.25,-axis)[0]
                if hit is not None:
                    v.co+=axis*((hit-pos).dot(axis)*.6+.0035+.0015*cos((pos.z-.47)*111))
            obj.data.update()
    if 'Pants_Shell' in by:
        shell=tree(by['Pants_Shell'].data)
        for obj in objects:
            if not obj.name.startswith(('Pants_CargoPocket','Pants_Flap')):continue
            side=1 if obj.name.endswith('R') else -1
            flap='Flap' in obj.name
            for v in obj.data.vertices:
                x,y,z=v.co
                hit=shell.ray_cast(V((side,y,z)),V((-side,0,0)))[0]
                if hit is None:raise ValueError('Pocket extends beyond leg surface')
                height=.019 if flap else .007
                if flap:height-=.012*max(0,(z-max(q.co.z for q in obj.data.vertices)+.013)/.013)
                v.co.x=hit.x+x+side*height
            obj.data.update()

    # Keep the full thread cross-section riding the shaped side, including the knee.
    for name,target in [('Jacket_SideSeam','Jacket_Torso'),('Pants_Outseam','Pants_Shell')]:
        if target not in by:continue
        b=tree(by[target].data)
        for obj in objects:
            if not obj.name.startswith(name):continue
            side=1 if obj.name.endswith('R') else -1
            vs=obj.data.vertices
            for i in range(0,len(vs)-2,8):
                ring=list(vs)[i:i+8]
                center=sum((v.co for v in ring),V())/8
                hit=b.ray_cast(V((side*.12,center.y,center.z)),V((side,0,0)))[0] if name=='Jacket_SideSeam' else b.ray_cast(V((side,center.y,center.z)),V((-side,0,0)))[0]
                if hit is None:continue
                new=hit+V((side*.00022,0,0))
                for v in ring:v.co=new+.48*(v.co-center)
                if i==0:vs[-2].co=new
                if i+8==len(vs)-2:vs[-1].co=new
            obj.data.update()

