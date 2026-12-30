# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
# -*- coding: utf-8 -*-
"""Ejecuta en Blender bundled un constructor Carbon V1.1 paramétrico y exporta BLEND + GLB LOD0/1/2 con QA real."""
import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import json, sys, time, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector as V

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True

from parametric_spec import make_spec
from community import materials
from carbon_backpack_v1_1 import build_adaptive_backpack_v1_1
from carbon_garment_v1_1 import build_upper_garment_v1_1
from carbon_pouch_v1_1 import build_adaptive_pouch_v1_1
from garment_lower_mv import build_lower_garment_mv


def topo_stats(objs):
    tot_t = nm = deg = 0
    uv_ok = 0
    mats = set()
    for o in objs:
        if o is None or o.type != "MESH":
            continue
        me = o.data
        me.calc_loop_triangles()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
        deg += sum(1 for f in bm.faces if f.calc_area() < 1e-12)
        nm += sum(1 for e in bm.edges if not e.is_manifold)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        tot_t += len(bm.faces); bm.free()
        if me.uv_layers:
            uv_ok += 1
        for m in me.materials:
            if m: mats.add(m.name)
    return {"tris": tot_t, "nm_welded": nm, "deg": deg, "objects_with_uv": uv_ok, "objects": len([o for o in objs if o is not None and o.type == 'MESH']), "materials": sorted(mats)}


def main():
    t0 = time.perf_counter()
    cfg = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
    fam = cfg["family"]
    out = Path(cfg["out_dir"]); out.mkdir(parents=True, exist_ok=True)
    palette = "reference"
    spec = make_spec(fam, cfg.get("params") or {}, palette=palette)
    (out / "asset_spec.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    coll = bpy.data.collections.new("NBZ_Parametric_Asset"); sc.collection.children.link(coll)
    if 'photo_span' in cfg['params']:
        spec['proportions']['photo_span']=cfg['params']['photo_span']
        cfg['trace']['fit']='bounded-sleeve-profile'
    mats = materials(cfg["rgb"])

    if fam in ("civil_backpack",):
        spec['reviewed_pack']=cfg.get('pack')
        bres = build_adaptive_backpack_v1_1(spec, mats, coll)
    elif fam == "utility_pouch":
        bres = build_adaptive_pouch_v1_1(spec, mats, coll)
    elif fam in ("field_jacket", "hoodie_jacket"):
        bres = build_upper_garment_v1_1(spec, mats, coll, variant=fam)
    elif fam in ("cargo_pants", "track_pants"):
        bres = build_lower_garment_mv(spec, mats, coll, variant=fam)
    else:
        raise ValueError("Familia no soportada")
    objs = bres["objects"]
    cfg['trace']['component']='carbon-only'
    if 'assumed' in cfg.get('pack',{}):
        cfg['trace']['component']='carbon-volume-rc7'
        cfg['trace']['geometry']=bres['params_used']
    if fam=='utility_pouch' and cfg.get('sculta'):
        import subprocess
        from badge import add_badge
        try:
            badge,checksum=add_badge(cfg['sculta'],next(o for o in objs if o.name=='Pouch_Body'),
                                      bres['params_used']['height_m'],coll,mats['polymer_hardware'])
            objs.append(badge)
            cfg['trace'].update(component='sculta-0.6.0-obj+blender-pbr',obj_sha256=checksum)
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
            cfg['trace'].update(component='carbon-fallback',reason=type(exc).__name__)
            print('Sculta skipped, using standard pouch:',type(exc).__name__)
    from cloth import textile, finish
    textile(mats,photo="photo_span" in cfg["params"])
    finish(objs)
    from tailoring import seams
    seams(objs,mats,coll)
    reduction={o.name:[o["p95_mm"],o["max_mm"]] for o in objs if "max_mm" in o}
    bpy.context.view_layer.update()

    # Centrar X/Y en 0 y base Z en 0 sin deformar proporciones
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    mn = V((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = V((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = V(((mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5, mn.z))
    height_scale=1.
    if 'photo_span' in cfg['params']:
        target=max(.65,cfg['params']['aspect_wh'])
        height_scale=max(.96,min(1.13,(mx.x-mn.x)/max(.001,mx.z-mn.z)/target))
        cfg['trace']['height_scale']=height_scale
    for o in objs:
        mw = o.matrix_world.copy()
        o.matrix_world.identity()
        for v in o.data.vertices:
            v.co = (mw @ v.co) - ctr
            v.co.z *= height_scale
        o.data.update()
    bpy.context.view_layer.update()
    sz = mx - mn
    sz.z *= height_scale
    bbox = {"size_m": [round(float(sz.x), 4), round(float(sz.y), 4), round(float(sz.z), 4)], "aspect_wh": round(float(sz.x) / max(float(sz.z), 1e-6), 4)}

    # Empaquetar texturas y guardar BLEND
    bpy.ops.file.pack_all()
    blend_p = out / f"{fam}_{palette}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_p))

    lods = {}
    for key, ratio in (("LOD0", 1.0), ("LOD1", 0.54), ("LOD2", 0.29)):
        mods = []
        if ratio < 0.999:
            for o in objs:
                if o.type == "MESH" and o.name!="Topstitch" and len(o.data.polygons) >= 80:
                    m = o.modifiers.new(f"Dec_{key}", "DECIMATE")
                    m.ratio = max((.36 if key == "LOD2" and o.name == "Jacket_Torso" else ratio), min(1.0, 60.0 / len(o.data.polygons)))
                    m.use_collapse_triangulate = True
                    mods.append((o, m))
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs: o.select_set(True)
        gp = out / f"{fam}_{palette}_{key.lower()}.glb"
        bpy.ops.export_scene.gltf(filepath=str(gp), use_selection=True, export_format="GLB", export_apply=True, export_yup=True)
        for o, m in mods:
            o.modifiers.remove(m)
        bpy.context.view_layer.update()
        # Evaluar stats con modificador aplicado temporalmente en bmesh via depsgraph
        dg = bpy.context.evaluated_depsgraph_get()
        tmp_objs = []
        from bpy import data as bdata
        for o in objs:
            ev = o.evaluated_get(dg)
            me = bdata.meshes.new_from_object(ev)
            tmp = bdata.objects.new(o.name, me)
            sc.collection.objects.link(tmp)
            tmp_objs.append(tmp)
        st = topo_stats(tmp_objs)
        for t in tmp_objs:
            me = t.data
            bdata.objects.remove(t, do_unlink=True)
            bdata.meshes.remove(me)
        lods[key] = {"glb": str(gp), "bytes": gp.stat().st_size, "tris": st["tris"], "qa_pre_export": st}

    # Reimportar realmente cada LOD exportado (LOD0/1/2) y comprobar UV, materiales y tris
    reimport_lods = {}
    for lkey in ("LOD0", "LOD1", "LOD2"):
        gpath = lods[lkey]["glb"]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=gpath)
        imp_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        st_r = topo_stats(imp_objs)
        ok_r = bool(st_r["objects"] > 0 and st_r["tris"] > 0 and st_r["objects_with_uv"] == st_r["objects"])
        reimport_lods[lkey] = {"file": Path(gpath).name, "ok": ok_r, **{k: st_r[k] for k in ("objects", "tris", "nm_welded", "deg", "objects_with_uv", "materials")}}
    st_imp = reimport_lods["LOD0"]
    reimport_ok = bool(all(v["ok"] for v in reimport_lods.values()))
    bpy.ops.wm.open_mainfile(filepath=str(blend_p), load_ui=False)
    original = topo_stats(list(bpy.context.scene.objects))
    res = {
        "reverse_face_center_mm":{o.name:o["reverse_mm"] for o in bpy.context.scene.objects if "reverse_mm" in o}, "surface_p95_max_mm": reduction, "blend_check": original, "trace": cfg["trace"],
        "ok": reimport_ok,
        "family": fam, "palette": palette, "builder_engine": "NBZ Carbon V1.1 Community",
        "blend": str(blend_p), "glb_lod0": lods["LOD0"]["glb"], "lods": lods,
        "bbox": bbox, "reimport_lod0": {k: st_imp[k] for k in ("objects", "tris", "nm_welded", "deg", "objects_with_uv", "materials")},
        "reimport_all_lods": reimport_lods,
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "pre_generated_reused": False,
        "params_used": cfg.get("params") or {},
    }
    (out / "result.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("PARAMETRIC_RESULT", json.dumps({"ok": res["ok"], "tris": st_imp["tris"], "aspect": bbox["aspect_wh"]}))


if __name__ == "__main__":
    main()


