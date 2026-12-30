# SPDX-License-Identifier: GPL-3.0-or-later
"""Continuous saddle and surface-relative attachment for Carbon panels."""
from math import pi,sin,cos,exp,copysign
from mathutils import Vector as V
from carbon_bmesh_kit import LoftedGridModel

def signed(x):
    return copysign(abs(x)**.78,x)

def trousers(legs,hip,waist,depth,material,coll,family):
    m=LoftedGridModel(band='fabric_primary')
    tops=[]
    for side,sections in legs:
        def arc(z,w,d):
            return [V((side*w*signed(sin(pi*i/24)), -d*signed(cos(pi*i/24)),z)) for i in range(25)]
        root=arc(.194,hip*.95,depth*.95)
        for p in root:p.z+=.024*(abs(p.x)/hip)**2
        # Both legs share this edge chain. No inner wall above the saddle.
        saddle=root+[V((0,depth*.95*(1-i/4),.194-.044*sin(pi*i/8))) for i in range(1,8)]
        upper=[root,arc(.265,hip*1.01,depth*1.055),arc(.343,hip*1.015,depth*1.06),arc(.407,waist*1.01,depth),arc(.453,waist*.96,depth*.955)]
        m.add_grid(upper,cycle=False)
        tops.append(upper[-1])
        rows=[saddle]
        for ctr,rx,ry in sections[2:]:
            row=[]
            for i in range(32):
                a=2*pi*(i-4)/32
                z=ctr.z
                knee=exp(-((z+.074)/.092)**2)
                q=z+.027*sin(a)*side+.016*cos(a)
                fold=.007*sin(q*72)*knee+.003*sin(q*105)*exp(-((z+.355)/.069)**2)
                x=ctr.x+side*(rx+fold)*sin(a)
                y=ctr.y-(ry+fold)*cos(a)-.017*knee
                row.append(V((x,y,z+.006*sin(a)*knee)))
            rows.append(row)
        # Add a transition ring to distribute the crotch curvature.
        rows.insert(1,[a.lerp(b,.49) for a,b in zip(rows[0],rows[1])])
        ids=m.add_grid(rows,cycle=True)
        m.cap_ring(ids[-1],rows[-1])
    top=tops[0]+tops[1][-2:0:-1]
    m.cap_ring([m.add_v(p) for p in top],top)
    return m.to_object('Pants_Shell',material,coll,piece_group='pelvis_legs',asset_family=family)

def fit(objects):
    from tailoring import tree
    lookup={o.name:o for o in objects}
    cache={}
    for o in objects:
        n=o.name
        target=None
        if n=='Pack_BaseBoot':
            shell=tree(lookup['Pack_Body'].data)
            for v in o.data.vertices:
                x,y,z=v.co
                axis=V((x,y+.006,0))
                if axis.length<.015:continue
                axis.normalize()
                hit=shell.ray_cast(V((0,-.006,z)),axis)[0]
                if hit is not None:v.co=hit+axis*.004
            o.data.update()
        if n.startswith('Jacket_ChestPocket'):target='Jacket_Torso'
        if n.startswith('Pouch_WebRow'):target='Pouch_Body'
        if n=='Pants_FlySeam':target='Pants_Shell'
        if n=='Pack_LowerFrontPocket':target='Pack_Body'
        if n=='Pack_PocketZip':target='Pack_LowerFrontPocket'
        if target not in lookup:continue
        if target not in cache:cache[target]=tree(lookup[target].data)
        b=cache[target]
        vs=o.data.vertices
        back=max(v.co.y for v in vs)
        if n.startswith('Pouch_WebRow'):
            # Fit complete cross sections, preserving the original strap thickness.
            for i in range(0,len(vs)-2,12):
                ring=list(vs)[i:i+12]
                center=sum((v.co for v in ring),V())/len(ring)
                hit=b.ray_cast(V((center.x,-2,center.z)),V((0,1,0)))[0]
                if hit is None:continue
                shift=hit.y-.0021-center.y
                for v in ring:v.co.y+=shift
                if i==0:vs[-2].co.y+=shift
                if i+12==len(vs)-2:vs[-1].co.y+=shift
            o.data.update()
            continue
        for v in vs:
            x,y,z=v.co
            hit=b.ray_cast(V((x,-2,z)),V((0,1,0)))[0]
            if hit is None:continue
            if n=='Pants_FlySeam':
                v.co.y=hit.y-.001+(y-back)*.33
            elif n=='Pack_PocketZip':
                v.co.y=hit.y+.001+(y-back)*.68
            else:
                v.co.y=hit.y+.002+(y-back)*.82
        o.data.update()

