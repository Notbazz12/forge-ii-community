# SPDX-License-Identifier: GPL-3.0-or-later
"""Original tileable knit and garment finishing for Community."""
import bpy, numpy as np
from math import sin,cos,tau,exp,pi
from mathutils import Vector

def textile(mats,photo=False):
    n=512
    y,x=np.indices((n,n),dtype=np.float32)*tau/n
    rng=np.random.default_rng(72)
    fibers=rng.normal(0,.055,x.shape)
    grain=np.sin(112*x+1.4*np.cos(80*y))*.095+np.cos(80*y)*.055+fibers
    for f in (5,12,23,45):
        for _ in range(6):
            grain+=.018*np.cos(rng.integers(1,f)*x+rng.integers(-f,f)*y+rng.random()*tau)
    grain*=.54
    def tile(name,rgb,raw=False):
        im=bpy.data.images.new(name,width=n,height=n,alpha=False)
        if raw:im.colorspace_settings.name='Non-Color'
        pixels=np.ones((n,n,4),np.float32)
        pixels[:,:,:3]=np.clip(rgb,0,1)
        im.pixels.foreach_set(pixels.ravel())
        im.update()
        im.pack()
        return im
    norm=tile('Knit normal',np.stack([.5-.32*np.gradient(grain,axis=1),.5+.32*np.gradient(grain,axis=0),np.ones_like(x)],2),True)
    group=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    group.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    fabrics=tile('Cloth ORM',np.stack([.97+.09*grain,.84-.16*grain,0*x],2),True)
    for i,m in enumerate(mats.values()):

        nt=m.node_tree
        coords=nt.nodes.new("ShaderNodeUVMap")
        coords.uv_map="Cloth"
        coords.location=(-1150,0)
        p=nt.nodes.get('Principled BSDF')
        orm=nt.nodes.new('ShaderNodeTexImage')
        orm.location=(-850,-310)
        orm.image=fabrics if i<6 else tile(m.name+' ORM',np.stack([.99+.02*grain,(.43 if i==7 else .66)+.04*grain,0*x+float(i==7)],2),True)
        sep=nt.nodes.new('ShaderNodeSeparateColor')
        sep.location=(-500,-310)
        nt.links.new(orm.outputs[0],sep.inputs[0])
        nt.links.new(sep.outputs[1],p.inputs['Roughness'])
        nt.links.new(sep.outputs[2],p.inputs['Metallic'])
        ao=nt.nodes.new('ShaderNodeGroup')
        ao.node_tree=group
        ao.location=(-260,-440)
        nt.links.new(sep.outputs[0],ao.inputs[0])
        p.inputs['Specular IOR Level'].default_value=.19 if i<6 else .45
        p.inputs['Sheen Weight'].default_value=(.095 if photo else .16) if i<6 else 0
        p.inputs['Sheen Tint'].default_value=tuple(.025+.095*c for c in m.diffuse_color[:3])+(1.0,)
        rgb=np.array(m.diffuse_color[:3])
        a=nt.nodes.new('ShaderNodeTexImage')
        a.image=tile(m.name+' yarn',(1+grain[:,:,None]*(1 if i<6 else .12))*rgb)
        a.location=(-680,360)
        nt.links.new(a.outputs[0],p.inputs[0])
        b=nt.nodes.new('ShaderNodeTexImage')
        b.image=norm
        b.location=(-850,0)
        normal=nt.nodes.new('ShaderNodeNormalMap')
        normal.inputs[0].default_value=.82 if i<6 else .15
        normal.uv_map='Cloth'
        for tex in (a,b,orm):nt.links.new(coords.outputs[0],tex.inputs[0])
        normal.location=(-450,0)
        nt.links.new(b.outputs[0],normal.inputs[1])
        nt.links.new(normal.outputs[0],p.inputs['Normal'])

def smooth(o,levels):
    mod=o.modifiers.new('Fabric','SUBSURF')
    mod.levels=mod.render_levels=levels
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in o.data.polygons:p.use_smooth=True

def finish(objects):
    from joins import armholes,conform
    armholes(objects)
    for o in objects:
        if o.name.startswith(('Jacket_Sleeve','Jacket_Torso','Jacket_Kangaroo','Jacket_Cuff','Pants_Shell')):
            smooth(o,1 if "Pants" in o.name or o.name=="Jacket_Torso" else 2)
            normals=[v.normal.copy() for v in o.data.vertices]
            for v,normal in zip(o.data.vertices,normals):
                x,y,z=v.co
                if 'Torso' in o.name and abs(x)>.295:
                    q=z-.018*sin(37*x)-.31*y
                    w=.0035*sin(77*q)*exp(-((q+.025)/.066)**2)+.003*sin(98*q)*exp(-((q+.19)/.059)**2)
                    v.co+=normal*w*min(1,(abs(x)-.295)/.056)
                if 'Torso' in o.name and abs(x)<.248:
                    q=z+.19*sin(7*x)*x+.014*sin(32*x)
                    w=.007*sin(88*q)*exp(-((q+.221)/.064)**2)
                    w+=.005*sin(77*(z-.52*abs(x)))*exp(-((z-.14)/.085)**2)*(abs(x)/.25)**2
                    v.co+=normal*w*min(1,(.248-abs(x))/.045)
                if 'Kangaroo' in o.name:
                    v.co.y+=.012+.011*(x/.15)**2
            o.data.update()
        from tailoring import drape, simplify
        drape(o)
    from panels import fit
    fit(objects)
    conform(objects)
    for o in objects:
        simplify(o)
        # Project tileable yarn at a consistent physical scale. Keep Carbon UVs for editing.
        me=o.data
        me.uv_layers.active.name='Carbon'
        layer=me.uv_layers.new(name='Cloth')
        layer.active_render=True
        me.uv_layers.active=layer
        for face in me.polygons:
            axis=max(range(3),key=lambda i:abs(face.normal[i]))
            for li in face.loop_indices:
                x,y,z=me.vertices[me.loops[li].vertex_index].co
                a,b=((y,z),(x,z),(x,y))[axis]
                layer.data[li].uv=(a*2.7,b*2.7)

def hood(coll,mats,h):
    # Hollow shell with a rolled edge and separate inner cloth.
    n=64
    rings=[]
    for depth,w,r,dz in [(-.117,.096,.114,.117),(-.128,.099,.118,.117),(-.123,.105,.124,.117),(-.10,.111,.13,.12),(-.054,.133,.147,.126),(.018,.145,.155,.13),(.092,.13,.145,.129),(.148,.093,.114,.118),(.171,.045,.061,.117),(.176,.012,.016,.117)]:
        ring=[]
        for k in range(n):
            a=tau*k/n
            ring.append((w*cos(a)*(1-.12*sin(a)),depth-.014*sin(a)+.004*sin(5*a),h+dz+r*sin(a)))
        rings.append(ring)
    mesh=bpy.data.meshes.new('Hood shell')
    faces=[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(len(rings)-1) for i in range(n)]
    faces.append(tuple(reversed(range(len(faces),len(faces)+n))))
    mesh.from_pydata(sum(rings,[]),[],faces)
    ob=bpy.data.objects.new('Jacket_Hood',mesh)
    coll.objects.link(ob)
    for key in ('fabric_primary','webbing_stitched'):mesh.materials.append(mats[key])
    uv=mesh.uv_layers.new()
    for p in mesh.polygons:
        j,i=divmod(p.index,n)
        for l in p.loop_indices:
            k,t=divmod(mesh.loops[l].vertex_index,n)
            x,y,z=mesh.vertices[mesh.loops[l].vertex_index].co
            uv.data[l].uv=((x,z) if len(p.vertices)>4 else ((i+int(t!=i))/n,k*.048))
    smooth(ob,1)
    mod=ob.modifiers.new('Lining','SOLIDIFY')
    mod.thickness=.003
    mod.offset=-1
    mod.material_offset=1
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob

