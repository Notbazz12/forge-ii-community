# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
"""Constructor adaptativo de Bolsas de Utilidad Carbon V1.1 (solapa vs cremallera, fuelle y perfil real)."""
from __future__ import annotations

from typing import Any

from carbon_bmesh_kit_v1_1 import (
    build_beveled_part,
    build_cylinder_part,
    build_soft_pouch_volume,
    build_swept_woven_strap,
    build_tube_loop,
    build_zipper_track,
)


def _acc(spec: dict, key: str, default: bool = False) -> bool:
    e = (spec.get("visible_decorative_accessories") or {}).get(key)
    if not e or e.get("present") is None:
        return default
    return bool(e.get("present"))


def build_adaptive_pouch_v1_1(spec: dict, mats: dict, coll) -> dict[str, Any]:
    fam = "utility_pouch"
    props = spec.get("proportions") or {}
    sig = spec.get("shape_signature") or {}
    ctrl = spec.get("shape_controls") or {}
    cues = sig.get("silhouette_cues") or {}

    asp = max(0.55, min(1.88, float((props.get("aspect_wh") or {}).get("value") or 0.96)))
    dr = max(0.22, min(0.62, float((props.get("depth_to_width_ratio") or {}).get("value") or 0.38)))
    corner_r_f = max(0.0, min(1.0, float(ctrl.get("corner_roundness", sig.get("corner_roundness_est", 0.45)))))
    taper_top = max(0.80, min(1.14, float(sig.get("top_to_bottom_taper", 0.96))))
    has_flap = (str(ctrl.get("pocket_layout") or sig.get("pocket_layout_detected")) == "upper_flap_lid") or bool(cues.get("has_upper_flap_cue")) or _acc(spec, "upper_flap", False)

    if asp >= 1.0:
        w = 0.215
        h = max(0.112, min(0.210, w / asp))
    else:
        h = 0.200
        w = max(0.112, min(0.198, h * asp))
    d = max(0.052, min(0.110, min(w, h) * dr * 1.18))
    cr = min(w, h) * (0.06 + 0.16 * corner_r_f)

    objs = []
    objs.append(build_soft_pouch_volume(
        "Pouch_Body", width=w, height=h, depth=d, center=(0.0, 0.0, 0.0),
        mat=mats["fabric_primary"], coll=coll, corner_r=cr, taper_top=taper_top,
        fold_amp=0.0028, bulge=d * 0.20, band="fabric_primary",
        piece_group="main_body", asset_family=fam, seed=asp * 3.1,
    ))

    hw, hh = w * 0.45, h * 0.45
    # Follow the penultimate loft ring, including its tapered rounded corners.
    from mathutils import Vector
    from carbon_bmesh_kit import LoftedGridModel
    from math import tau,cos,sin
    perimeter=[v.co.copy() for v in objs[0].data.vertices][100:120]
    assert len(perimeter)==20
    rim=LoftedGridModel(band='piping_seam')
    rows=[]
    for j,pt in enumerate(perimeter):
        tangent=((pt-perimeter[j-1]).normalized()+(perimeter[(j+1)%20]-pt).normalized()).normalized()
        out=Vector((0,-1,0))
        across=tangent.cross(out).normalized()
        rows.append([pt+.001*out+.0025*(cos(tau*k/8)*out+sin(tau*k/8)*across) for k in range(8)])
    rim.add_grid(rows+[rows[0]],cycle=True)
    objs.append(rim.to_object('Pouch_FrontPiping',mats['piping_seam'],coll,piece_group='seam',asset_family=fam))
    if has_flap:
        objs.append(build_soft_pouch_volume(
            "Pouch_TopFlap", width=w * 1.02 * taper_top, height=h * 0.48, depth=d * 0.36,
            center=(0.0, -d * 0.48, h * 0.28), mat=mats["fabric_secondary"], coll=coll,
            corner_r=cr * 0.85, bulge=0.008, fold_amp=0.002, band="fabric_secondary",
            piece_group="top_flap", asset_family=fam, optional_module=True, seed=asp * 5.2,
        ))
        objs.append(build_beveled_part(
            "Pouch_FlapBuckle", (0.0, -d * 0.68, h * 0.08),
            (0.032, 0.012, 0.034), 0.003, mats["polymer_hardware"], coll,
            band="polymer_hardware", piece_group="top_flap", asset_family=fam, optional_module=True,
        ))
        objs.append(build_swept_woven_strap(
            "Pouch_FlapStrap",
            [(0.0, -d * 0.56, h * 0.48), (0.0, -d * 0.68, h * 0.24), (0.0, -d * 0.67, h * 0.02)],
            width=0.024, thickness=0.006, mat=mats["webbing_stitched"], coll=coll,
            width_axis_fn=lambda t: (1.0, 0.0, 0.0), piece_group="top_flap", asset_family=fam, optional_module=True,
        ))
    else:
        zip_pts = [
            (-w * 0.46, -d * 0.08, h * 0.20), (-w * 0.43 * taper_top, -d * 0.14, h * 0.45),
            (0.0, -d * 0.16, h * 0.51), (w * 0.43 * taper_top, -d * 0.14, h * 0.45), (w * 0.46, -d * 0.08, h * 0.20),
        ]
        objs.append(build_zipper_track("Pouch_ZipperTrack", zip_pts, width=0.019, thickness=0.007, mat=mats["zipper_coil"], coll=coll, normal_axis_fn=lambda t: (0.0, 0.0, 1.0), piece_group="zipper", asset_family=fam))
        for idx, x_off in enumerate((-0.018, 0.018), 1):
            objs.append(build_beveled_part(f"Pouch_ZipPull_{idx}", (x_off, -d * 0.24, h * 0.525), (0.010, 0.006, 0.020), 0.002, mats["metal_decor"], coll, band="metal_decor", piece_group="hardware", asset_family=fam))

    if _acc(spec, "webbing_loops", True):
        zs = (-h * 0.28,) if has_flap else (-h * 0.24, -h * 0.02)
        for ridx, rz in enumerate(zs, 1):
            objs.append(build_swept_woven_strap(
                f"Pouch_WebRow_{ridx}",
                [(-w * 0.43, -d * 0.46, rz), (-w * 0.20, -d * 0.56, rz), (0.0, -d * 0.58, rz), (w * 0.20, -d * 0.56, rz), (w * 0.43, -d * 0.46, rz)],
                width=0.022, thickness=0.0055, mat=mats["webbing_stitched"], coll=coll,
                width_axis_fn=lambda t: (0.0, 0.0, 1.0), piece_group="webbing_loops", asset_family=fam, optional_module=True,
            ))

    if _acc(spec, "velcro_panel", False) and not has_flap:
        objs.append(build_beveled_part("Pouch_VelcroPatch", (0.0, -d * 0.60, h * 0.24), (w * 0.62, 0.006, h * 0.24), 0.002, mats["velcro_loop"], coll, band="velcro_loop", piece_group="velcro", asset_family=fam, optional_module=True))

    for side, sname in ((-1, "L"), (1, "R")):
        objs.append(build_swept_woven_strap(
            f"Pouch_BackStrap_{sname}",
            [(side * w * 0.26, d * 0.48, h * 0.34), (side * w * 0.26, d * 0.56, 0.0), (side * w * 0.26, d * 0.48, -h * 0.34)],
            width=0.024, thickness=0.006, mat=mats["webbing_stitched"], coll=coll,
            width_axis_fn=lambda t: (1.0, 0.0, 0.0), piece_group="back_mount", asset_family=fam,
        ))
    objs.append(build_cylinder_part("Pouch_DrainEyelet", (0.0, 0.0, -h * 0.505), radius=0.007, depth=0.005, mat=mats["metal_decor"], coll=coll, band="metal_decor", piece_group="hardware", asset_family=fam))

    return {
        "family": fam,
        "objects": objs,
        "params_used": {
            "width_m": round(w, 4), "height_m": round(h, 4), "depth_m": round(d, 4),
            "has_flap": has_flap, "taper_top": round(taper_top, 3), "corner_roundness": round(corner_r_f, 3),
        },
    }
