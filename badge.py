# SPDX-License-Identifier: GPL-3.0-or-later
"""One fixed, nonfunctional plaque. Exchange geometry only."""
import subprocess, tempfile, hashlib
from pathlib import Path

SHAPE='box(32,14,2) | bevel(vertical, 4, segs=4) | bevel(top_rim, 0.5, segs=2)'
def geometry(exe):
    def cli(args,script=None):
        return subprocess.run([str(exe),*args],input=script,timeout=10,
                              capture_output=True,text=True,check=True).stdout.strip()
    if cli(['--version'])!='sculta 0.6.0':
        raise ValueError('Expected Sculta 0.6.0')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'badge.obj'
        cli(['eval','--no-fs','-o',str(path),'-'],SHAPE)
        lines=path.read_text().splitlines()
        vertices=[tuple(float(v)*.001 for v in s.split()[1:]) for s in lines if s.startswith('v ')]
        faces=[tuple(int(v.split('/')[0])-1 for v in s.split()[1:]) for s in lines if s.startswith('f ')]
        if not 20<=len(vertices)<=256 or not 20<=len(faces)<=512:
            raise ValueError('Unexpected mesh size')
        if any(not 3<=len(f)<=32 or min(f)<0 or max(f)>=len(vertices) for f in faces):
            raise ValueError('Unexpected OBJ indices')
        return vertices,faces,hashlib.sha256(path.read_bytes()).hexdigest()

def add_badge(exe,body,h,coll,material):
    import bpy,bmesh
    verts,faces,checksum=geometry(exe)
    # Rotate Z up to face -Y and seat the plaque on the pouch surface.
    bpy.context.view_layer.update()
    points=[]
    for x,z,t in verts:
        hit,loc,_,_=body.ray_cast((x,-1,h*.22+z),(0,1,0))
        if not hit:
            raise ValueError('No seating surface')
        points.append((loc.x,loc.y-t-.0008,loc.z))
    mesh=bpy.data.meshes.new('Badge')
    try:
        mesh.from_pydata(points,[],faces)
        mesh.update()
        bm=bmesh.new()
        bm.from_mesh(mesh)
        valid=all(e.is_manifold for e in bm.edges) and all(f.calc_area()>1e-10 for f in bm.faces)
        bm.free()
        if not valid:
            raise ValueError('Invalid plaque')
        uv=mesh.uv_layers.new()
        for f in mesh.polygons:
            axis=max(range(3),key=lambda i:abs(f.normal[i]))
            for li in f.loop_indices:
                x,y,z=points[mesh.loops[li].vertex_index]
                u,v=((y,z),(x,z),(x,y))[axis]
                uv.data[li].uv=(.5+u*5,.935+v*.15)
        mesh.materials.append(material)
        obj=bpy.data.objects.new('Community_Badge',mesh)
        coll.objects.link(obj)
        return obj,checksum
    except Exception:
        if not mesh.users:bpy.data.meshes.remove(mesh)
        raise

