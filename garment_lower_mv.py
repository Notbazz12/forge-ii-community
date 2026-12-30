# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
"""Constructor paramétrico mejorado de prendas inferiores para NBZ Data Factory (aislado de V1.1).

Conecta realmente aspect_wh, depth_to_width_ratio, waist_taper y bottom_style a la geometría:
- waist_hw, hip_hw y leg_splay escalados por aspect_wh y waist_taper (0.78x–1.28x).
- waist_d escalado por depth_to_width_ratio.
- radios de muslo/rodilla/tobillo gobernados por bottom_style (tapered vs flat_wide) y waist_taper.
- corte utilitario corto/ancho cuando aspect_wh >= 0.68 (z_end = -0.24 en lugar de -0.46).
"""
from __future__ import annotations

import math
from typing import Any

from mathutils import Vector

from carbon_bmesh_kit_v1_1 import (
    build_beveled_part,
    build_soft_pouch_volume,
    build_superellipse_body,
    build_swept_woven_strap,
    build_tube_loop,
)
from carbon_garment_v1_1 import _acc, _build_organic_sleeve_or_leg


def build_lower_garment_mv(spec: dict, mats: dict, coll, variant: str = "cargo_pants") -> dict[str, Any]:
    is_cargo = (variant == "cargo_pants")
    props = spec.get("proportions") or {}
    ctrl = spec.get("shape_controls") or {}
    sig = spec.get("shape_signature") or {}

    asp = max(0.38, min(0.76, float((props.get("aspect_wh") or {}).get("value") or 0.52)))
    dr = max(0.16, min(0.45, float((props.get("depth_to_width_ratio") or {}).get("value") or 0.26)))
    wt = max(0.78, min(1.28, float(ctrl.get("waist_taper", 1.0))))
    bottom_style = str(sig.get("bottom_style") or "flat_wide")
    fold_mul = float(ctrl.get("drape_fold_intensity", 1.0))

    # Escala real de ancho, profundidad y largo
    width_scale = (0.78 + (asp - 0.42) * 1.45) * (0.85 + 0.15 * wt)
    width_scale = max(0.78, min(1.32, width_scale))
    is_short = (asp >= 0.68)
    z_end = -0.24 if is_short else -0.46
    z_span = 0.33 - z_end

    waist_hw = (0.195 if is_cargo else 0.184) * width_scale
    waist_d = max(0.088, min(0.175, waist_hw * dr * 1.95))
    hip_hw = waist_hw * (1.10 + 0.08 * (wt - 1.0))
    leg_splay = max(0.055, min(0.210, waist_hw * (0.34 + (asp - 0.42) * 0.95)))
    taper = 0.56 if bottom_style == "tapered" else (1.08 if bottom_style == "flat_wide" else 0.84)
    thigh_rx = 0.118 * (0.86 + 0.26 * (width_scale - 0.78) / 0.54)
    thigh_ry = max(0.085, min(0.165, waist_d * 0.98))

    objs = []
    objs.append(build_superellipse_body(
        "Pants_Waistband",
        [(0.43, waist_hw * 0.98, waist_d * 0.98, 2.8),
         (0.449, waist_hw, waist_d, 2.8), (0.49, waist_hw, waist_d, 2.8),
         (0.51, waist_hw * 0.98, waist_d * 0.96, 2.8)],
        mats["fabric_secondary"], coll, band="fabric_secondary", nseg=44,
        fold_amp=0.008 * fold_mul, piece_group="waistband", asset_family=variant, u_scale=2.2,
    ))
    if is_cargo:
        for i, ang_d in enumerate((-62, -26, 26, 62, 145, -145), 1):
            a = math.radians(ang_d)
            lx, ly = math.sin(a) * waist_hw * 1.01, -math.cos(a) * waist_d * 1.02
            objs.append(build_swept_woven_strap(
                f"Pants_BeltLoop_{i}",
                [(lx, ly, 0.495), (lx * 1.02, ly * 1.03, 0.470), (lx, ly, 0.445)],
                width=0.015, thickness=0.005, mat=mats["webbing_stitched"], coll=coll,
                width_axis_fn=lambda t, _a=a: (math.cos(_a), math.sin(_a), 0.0),
                piece_group="waistband", asset_family=variant,
            ))
    else:
        for side, sname in ((-1, "L"), (1, "R")):
            objs.append(build_swept_woven_strap(
                f"Pants_Drawcord_{sname}",
                [(side * 0.018, -waist_d - 0.004, 0.468),
                 (side * 0.024, -waist_d - 0.015, 0.415),
                 (side * 0.020, -waist_d - 0.016, 0.355)],
                width=0.008, thickness=0.005, mat=mats["webbing_stitched"], coll=coll,
                piece_group="waistband", asset_family=variant,
            ))

    legs=[]
    objs.append(build_tube_loop(
        "Pants_FlySeam",
        [(0.0, -waist_d * 1.02, 0.44), (0.0, -waist_d * 1.07, 0.33), (0.0, -waist_d * 0.98, 0.22)],
        radius=0.0036, mat=mats["piping_seam"], coll=coll, band="piping_seam",
        piece_group="seam", asset_family=variant,
    ))

    for side, sname in ((-1, "L"), (1, "R")):
        fracs = (0.0, 0.13, 0.32, 0.42, 0.47, 0.52, 0.57, 0.62, 0.69, 0.77, 0.93, 0.985, 1.0)
        leg_secs = []
        for idx, fr in enumerate(fracs):
            z = 0.33 - fr * z_span
            cx = side * (hip_hw * (0.44 + 0.12 * fr) + leg_splay * (0.95 * (fr ** 1.1)))
            cy = 0.004 * math.sin(fr * math.pi * 2.0)
            rx = thigh_rx * (1.0 - (1.0 - taper) * (fr ** 1.05) * 0.72)
            ry = thigh_ry * (1.0 - (1.0 - taper) * (fr ** 1.05) * 0.62)
            leg_secs.append((Vector((cx, cy, z)), max(0.052, rx), max(0.052, ry)))

        legs.append((side,leg_secs))
        out_pts = [(sec[0].x + side * sec[1] * .985, sec[0].y-.017*math.exp(-((sec[0].z+.074)/.092)**2),sec[0].z) for sec in leg_secs[2:]]
        objs.append(build_tube_loop(
            f"Pants_Outseam_{sname}", out_pts, radius=0.0032, mat=mats["piping_seam"],
            coll=coll, band="piping_seam", piece_group="seam", asset_family=variant,
        ))
        bp = leg_secs[-1][0]
        objs.append(_build_organic_sleeve_or_leg(
            f"Pants_Cuff_{sname}",
            [(bp + Vector((0.0,0.0,.014)), leg_secs[-1][1] * 1.02, leg_secs[-1][2] * 1.02),
             (bp + Vector((0.0, 0.0, -0.036)), leg_secs[-1][1] * 0.92, leg_secs[-1][2] * 0.92)],
            mats["fabric_secondary"], coll, band="fabric_secondary", piece_group="cuffs",
            asset_family=variant, fold_amp=0.010,
        ))
        if _acc(spec, "cargo_pockets", is_cargo):
            # Work in the local pocket plane. Fit its y-depth to the actual leg after smoothing.
            cp=leg_secs[2][0]
            h=.145 if is_short else .175
            w=min(.146,thigh_ry*1.24)
            for flap in (False,True):
                part=build_soft_pouch_volume(
                    ("Pants_Flap_" if flap else "Pants_CargoPocket_")+sname,
                    width=w*(1.035 if flap else 1),height=.036 if flap else h,
                    depth=.005 if flap else .017,center=(0,0,cp.z+(.5*h-.013 if flap else -.010)),
                    mat=mats["webbing_stitched" if flap else "fabric_secondary"],coll=coll,
                    corner_r=.008 if flap else .013,bulge=.001 if flap else .003,
                    fold_amp=.0008,band="webbing_stitched" if flap else "fabric_secondary",
                    piece_group="cargo_pockets",asset_family=variant,optional_module=True)
                for v in part.data.vertices:
                    x,y,z=v.co
                    v.co=Vector((-side*y,side*x-.008,z))
                part.data.update()
                objs.append(part)
        if _acc(spec, "knee_patches", is_cargo) and not is_short:
            kp = leg_secs[5][0] + Vector((0.0, -(leg_secs[3][2] + 0.008), 0.0))
            objs.append(build_beveled_part(
                f"Pants_KneePatch_{sname}", kp, (0.112 * width_scale ** 0.5, 0.022, 0.128), 0.006,
                mats["polymer_hardware"], coll, band="polymer_hardware",
                piece_group="knee_patches", asset_family=variant, optional_module=True,
            ))

    from panels import trousers
    objs.append(trousers(legs,hip_hw,waist_hw,waist_d,mats["fabric_primary"],coll,variant))
    return {
        "family": variant,
        "objects": objs,
        "params_used": {
            "aspect_wh_target": round(asp, 4),
            "depth_to_width_ratio": round(dr, 4),
            "waist_taper": round(wt, 3),
            "bottom_style": bottom_style,
            "is_short_utility": is_short,
            "z_end": z_end,
            "width_scale": round(width_scale, 3),
            "leg_splay": round(leg_splay, 4),
            "taper": round(taper, 4),
            "drape_fold_intensity": fold_mul,
            "cargo_pockets": _acc(spec, "cargo_pockets", is_cargo),
            "knee_patches": _acc(spec, "knee_patches", is_cargo) and not is_short,
        },
    }


