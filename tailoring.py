# SPDX-License-Identifier: GPL-3.0-or-later
"""Community RC4. Surface fitting, measured simplification and topstitching."""
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi,exp

def tree(me):
    return BVHTree.FromPolygons([v.co[:] for v in me.vertices],[f.vertices[:] for f in me.polygons])

def simplify(o):
    me=o.data
    before=[v.co.copy() for v in me.vertices]
    if len(before)<85 or (len(before)<700 and not o.name.startswith(('Pants_','Pack_','Pouch_'))):
        return
    dg=bpy.context.evaluated_depsgraph_get()
    accessory=o.name.startswith(('Pants_','Pack_','Pouch_'))
    for ratio in ((.24,.35,.5,.65,.8,.9) if accessory else (.22,.26,.32,.42,.5,.72)):
        m=o.modifiers.new('Adaptive reduction','DECIMATE')
        m.ratio=ratio
        dg.update()
        ev=o.evaluated_get(dg)
        mesh=bpy.data.meshes.new_from_object(ev)
        o.modifiers.remove(m)
        bvh=tree(mesh)
        errors=sorted(bvh.find_nearest(p)[3]*1000 for p in before)
        if accessory and errors[-1]<1.2:
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(mesh)
            good=all(e.is_manifold for e in bm.edges) and all(f.calc_area()>1e-10 for f in bm.faces)
            bm.free()
            if not good:
                bpy.data.meshes.remove(mesh)
                continue
            source=tree(me)
            reverse=max(source.find_nearest(f.center)[3] for f in mesh.polygons)*1000
            if reverse>1.2:
                bpy.data.meshes.remove(mesh)
                continue
        if errors[-1]<1.2 and errors[int(.95*len(errors))]<.38:
            if accessory:o['reverse_mm']=reverse
            o.data=mesh
            o['max_mm']=errors[-1]
            o['p95_mm']=errors[int(.95*len(errors))]
            return
        bpy.data.meshes.remove(mesh)

def drape(o):
    # Gravity, side tension and compression at the waistband.
    for v in o.data.vertices:
        x,y,z=v.co
        a=abs(x)
        if o.name=='Jacket_Torso' and a<.252:
            q=z+.25*x+.033*sin(13*x)
            front=min(1,abs(y)/.11)
            fold=.008*sin(54*q)*exp(-((q+.06)/.135)**2)*exp(-((x+.115)/.077)**2)
            fold+=.009*sin(66*(z-.39*a+.018*sin(22*x)))*exp(-((z+.115)/.112)**2)*(a/.23)**2
            fold+=.005*sin(82*x+6*z)*exp(-((z-.115)/.13)**2)
            blend=min(1,(.252-a)/.045)
            v.co.y+=front*fold*blend
            # Ease the torso into the ribbed hem without covering the topstitch.
            t=max(0,min(1,(-z-.237)/.039))
            tuck=blend*t*t*(3-2*t)
            v.co.y*=1-.125*tuck
            v.co.x*=1-.055*tuck
            v.co.z-=.014*exp(-((z+.19)/.114)**2)*(1-min(1,a/.22))
        elif o.name=='Jacket_Torso' and a>.27:
            t=max(0,min(1,(.21-z)/.465))
            v.co.y-=.027*sin(pi*t)**2*min(1,(a-.27)/.07)
            v.co.z-=.012*sin(pi*t)*min(1,(a-.27)/.07)
        elif o.name in ('Pack_LowerFrontPocket','Pouch_Body','Pack_Body'):
            v.co.y+=.0022*sin(45*x+11*z)*sin(33*z)
    o.data.update()

def seams(objects,mats,coll):
    # Fit closed six-vertex thread segments to the final surface.
    verts=[]; faces=[]
    for o in objects:
        name=o.name
        if not name.startswith(('Pants_CargoPocket','Pants_Flap','Jacket_Torso','Jacket_Kangaroo','Jacket_ChestPocket','Jacket_Hem','Pants_Waistband','Pants_Cuff','Pack_LowerFrontPocket','Pouch_Body','Pouch_WebRow','Pack_BaseBoot')):
            continue
        b=tree(o.data)
        x0,x1,z0,z1=[fn(getattr(v.co,axis) for v in o.data.vertices) for axis in ('x','z') for fn in (min,max)]
        lateral=name.startswith(('Pants_CargoPocket','Pants_Flap'))
        direction=1 if name.endswith('R') else -1
        if lateral:
            x0,x1=[op(v.co.y for v in o.data.vertices) for op in (min,max)]
        def row(u,v,r,s):
            length=V(((r-u)*(x1-x0),(s-v)*(z1-z0))).length
            count=max(2,int(length/.005))
            def at(t):
                if lateral:
                    return b.ray_cast(V((direction,x0+(x1-x0)*(u+t*(r-u)),z0+(z1-z0)*(v+t*(s-v)))),V((-direction,0,0)))[0]
                return b.ray_cast(V((x0+(x1-x0)*(u+t*(r-u)),-2,z0+(z1-z0)*(v+t*(s-v)))),V((0,1,0)))[0]
            for j in range(count):
                a,c=at((j+.11)/count),at((j+.89)/count)
                if a is None or c is None or (a-c).length>.007:continue
                d=V((direction*.00051,0,0)) if lateral else V((0,-.00051,0))
                mid=(a+c)*.5+d
                w=(c-a).cross(d).normalized()*.00068
                k=len(verts)
                verts.extend([a+d,c+d,mid+w,mid+d,mid-w,mid-d])
                for i in range(4):
                    f,g=k+2+i,k+2+(i+1)%4
                    faces.extend([(k,f,g),(k+1,g,f)])
        if name=='Jacket_Torso':
            x0,x1=-.247,.247
            for s in (-1,1):
                for v in (.815,.825):row(.5,v,.5+s*.34,v-.046)
                row(.5+s*.225,.955,.5+s*.34,.78)
                row(.5+s*.34,.78,.5+s*.415,.665)
        elif 'Pocket' in name or name=='Pouch_Body':
            row(.13,.09,.87,.09)
            row(.13,.91,.87,.91)
            for side in (0,1):
                u=.09 if not side else .91
                r=(.27 if not side else .73) if 'Kangaroo' in name else u
                row(u,.15,r,.85)
        else:
            for v in (.29,.72):row(.09,v,.91,v)
    if not faces:return
    mesh=bpy.data.meshes.new('Topstitch')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mat=mats['fabric_secondary'].copy()
    mat.name='Thread'
    node=mat.node_tree.nodes.get('Principled BSDF')
    tex=node.inputs[0].links[0].from_node
    im=tex.image.copy()
    import numpy as np
    pixels=np.empty(len(im.pixels),np.float32)
    tex.image.pixels.foreach_get(pixels)
    pixels.reshape(-1,4)[:,:3]=np.minimum(1,pixels.reshape(-1,4)[:,:3]*1.84+.105)
    im.pixels.foreach_set(pixels)
    im.update()
    im.pack()
    tex.image=im
    mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name='Cloth')
    for i,l in enumerate(uv.data):l.uv=((0,0),(.01,0),(.005,.005))[i%3]
    obj=bpy.data.objects.new('Topstitch',mesh)
    coll.objects.link(obj)
    objects.append(obj)

