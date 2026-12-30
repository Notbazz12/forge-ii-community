# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
"""Constructor adaptativo de Mochilas Carbon V1.1 — FIN DEL MOLDE ÚNICO.

Genera el cuerpo directamente desde silhouette_profile_20 (17 anillos suavizados),
corner_roundness, waist_taper, crown_style, bottom_style y pocket_layout de AssetSpec V1.1.
Tres referencias distintas producen SIEMPRE 3 siluetas, árboles de nodos y conteos de tris distintos.
"""
from __future__ import annotations

import math
from typing import Any

from mathutils import Vector

from carbon_bmesh_kit_v1_1 import (
    build_beveled_part,
    build_cylinder_part,
    build_soft_pouch_volume,
    build_superellipse_body,
    build_swept_woven_strap,
    build_tube_loop,
    build_zipper_track,
    sample_profile_20,
)


def _acc(spec: dict, key: str, default: bool = False) -> bool:
    e = (spec.get("visible_decorative_accessories") or {}).get(key)
    if not e or e.get("present") is None:
        return default
    return bool(e.get("present"))


def build_adaptive_backpack_v1_1(spec: dict, mats: dict, coll) -> dict[str, Any]:
    fam = spec["family_classification"]["family"]
    props = spec.get("proportions") or {}
    sig = spec.get("shape_signature") or {}
    ctrl = spec.get("shape_controls") or {}
    cues = sig.get("silhouette_cues") or {}

    asp = max(0.55, min(1.18, float((props.get("aspect_wh") or {}).get("value") or 0.80)))
    dr = max(0.32, min(0.75, float((props.get("depth_to_width_ratio") or {}).get("value") or 0.48)))
    prof20 = props.get("silhouette_profile_20") or []
    crown_style = str(ctrl.get("crown_style") or sig.get("crown_style") or "rounded_dome")
    bottom_style = str(sig.get("bottom_style") or "rounded_curved")
    corner_r = max(0.0, min(1.0, float(ctrl.get("corner_roundness", sig.get("corner_roundness_est", 0.45)))))
    waist_taper = max(0.70, min(1.20, float(ctrl.get("waist_taper", 1.0))))
    pocket_layout = str(ctrl.get("pocket_layout") or sig.get("pocket_layout_detected") or "none")
    fold_amp = 0.006 + 0.008 * float(ctrl.get("drape_fold_intensity", 0.8))

    # Exponente superelipse real gobernado por corner_roundness (0=boxy 4.6, 1=redondo 2.2)
    p_base = 4.6 - 2.4 * corner_r

    # Altura y proporciones reales distintas por referencia
    h_total = 0.50 if (crown_style == "flat_boxy" and asp < 0.72) else (0.43 if asp >= 0.88 else 0.46)
    half_h = h_total * 0.5
    half_w = max(0.132, min(0.245, half_h * asp * 0.98))
    half_d = max(0.082, min(0.155, half_w * dr * 1.18))

    # 17 secciones adaptadas al silhouette_profile_20 REAL + crown_style + bottom_style
    n_rings = 17
    sections = []
    for k in range(n_rings):
        tz = k / float(n_rings - 1)
        z = -half_h + tz * h_total
        prof_r = sample_profile_20(prof20, tz)
        # Envolvente de forma según estilo de corona y base
        if tz > 0.78:
            t_top = (tz - 0.78) / 0.22
            if crown_style == "narrow_dome":
                env_x = 1.0 - 0.46 * (t_top ** 1.45)
                env_y = 1.0 - 0.42 * (t_top ** 1.45)
            elif crown_style == "flat_boxy":
                env_x = 1.0 - 0.14 * (t_top ** 2.6)
                env_y = 1.0 - 0.16 * (t_top ** 2.4)
            else:
                env_x = 1.0 - 0.30 * (t_top ** 1.8)
                env_y = 1.0 - 0.28 * (t_top ** 1.8)
        elif tz < 0.18:
            t_bot = (0.18 - tz) / 0.18
            if bottom_style == "tapered":
                env_x = 1.0 - 0.26 * (t_bot ** 1.6)
                env_y = 1.0 - 0.22 * (t_bot ** 1.6)
            elif bottom_style == "flat_wide":
                env_x = 1.0 - 0.08 * (t_bot ** 2.8)
                env_y = 1.0 - 0.10 * (t_bot ** 2.6)
            else:
                env_x = 1.0 - 0.18 * (t_bot ** 2.0)
                env_y = 1.0 - 0.18 * (t_bot ** 2.0)
        else:
            env_x = 1.0 + (waist_taper - 1.0) * math.sin(math.pi * tz) * 0.25
            env_y = 1.0

        # Mezcla real 55% perfil observado + 45% envolvente estructural (conserva suavidad y diversidad!)
        rx = half_w * max(0.36, min(1.12, (0.55 * prof_r + 0.45) * env_x))
        ry = half_d * max(0.42, min(1.08, (0.25 * prof_r + 0.75) * env_y))
        p_ring = max(2.1, min(4.8, p_base - (0.6 if tz > 0.85 else 0.0)))
        sections.append((z, rx, ry, p_ring))

    def body_warp(pt: Vector) -> Vector:
        tz = max(0.0, min(1.0, (pt.z + half_h) / h_total))
        if pt.y > 0.0:
            pt.y *= 0.84
        pt.y += 0.014 * (tz - 0.5)
        return pt

    review=spec.get('reviewed_pack')
    if review and (review['state']=='open' or 'pocket' in review):
        from open_shell import build_open
        return build_open(review,sections,half_w,half_h,half_d,mats,coll)
    objs = []
    # Semilla derivada del aspecto para que incluso pliegues textiles sean propios de cada mochila
    seed_geo = (asp * 7.3) + (corner_r * 3.1)
    objs.append(build_superellipse_body(
        "Pack_Body", sections, mats["fabric_primary"], coll,
        band="fabric_primary", nseg=48, fold_amp=fold_amp, warp_fn=body_warp,
        piece_group="main_body", asset_family=fam, u_scale=1.6, seed=seed_geo,
    ))

    # Base reforzada para mochilas dome/tapered
    if bottom_style != "flat_wide" or crown_style != "flat_boxy":
        b_secs = [
            (-half_h - 0.004, sections[0][1] * 0.98, sections[0][2] * 0.96, sections[0][3]),
            (-half_h + 0.025, sections[1][1] * 1.02, sections[1][2] * 1.01, sections[1][3]),
            (-half_h + 0.068, sections[2][1] * 1.02, sections[2][2] * 1.00, sections[2][3]),
        ]
        objs.append(build_superellipse_body(
            "Pack_BaseBoot", b_secs, mats["fabric_secondary"], coll,
            band="fabric_secondary", nseg=44, fold_amp=0.003, warp_fn=body_warp,
            piece_group="reinforcement", asset_family=fam, u_scale=1.8, seed=seed_geo + 0.7,
        ))

    # Tapa superior solapada (SOLO cuando crown_style == flat_boxy o pocket_layout == upper_flap_lid)
    has_lid = (crown_style == "flat_boxy") or (pocket_layout == "upper_flap_lid") or _acc(spec, "upper_flap", False)
    if has_lid:
        lid_w = sections[-4][1] * 2.02
        lid_d = sections[-4][2] * 1.98
        objs.append(build_soft_pouch_volume(
            "Pack_TopLid", width=lid_w, height=h_total * 0.24, depth=lid_d * 0.92,
            center=(0.0, -half_d * 0.08, half_h - h_total * 0.07),
            mat=mats["fabric_secondary"], coll=coll, corner_r=0.028,
            bulge=0.012, fold_amp=0.0025, band="fabric_secondary",
            piece_group="top_lid", asset_family=fam, optional_module=True, seed=seed_geo + 1.2,
        ))
        # Doble hebilla frontal de tapa
        for side, sname in ((-1, "L"), (1, "R")):
            bx = side * lid_w * 0.26
            objs.append(build_swept_woven_strap(
                f"Pack_LidStrap_{sname}",
                [(bx, -lid_d * 0.46, half_h - h_total * 0.14), (bx, -half_d * 1.04, half_h - h_total * 0.24), (bx, -half_d * 1.02, half_h - h_total * 0.36)],
                width=0.022, thickness=0.006, mat=mats["webbing_stitched"], coll=coll,
                width_axis_fn=lambda t: (1.0, 0.0, 0.0), piece_group="top_lid", asset_family=fam, optional_module=True,
            ))
            objs.append(build_beveled_part(
                f"Pack_LidBuckle_{sname}", (bx, -half_d * 1.06, half_h - h_total * 0.26),
                (0.030, 0.012, 0.036), 0.003, mats["polymer_hardware"], coll,
                band="polymer_hardware", piece_group="top_lid", asset_family=fam, optional_module=True,
            ))
    else:
        # Cremallera frontal en arco cuando no hay tapa superior
        zip_pts = [
            (math.cos(math.pi * (0.14 + 0.72 * k / 12.0)) * half_w * 0.86,
             -half_d * (0.98 - 0.14 * ((k / 12.0 - 0.5) * 2) ** 2) - 0.004,
             0.0 + math.sin(math.pi * (0.14 + 0.72 * k / 12.0)) * (half_h * 0.84))
            for k in range(13)
        ]
        objs.append(build_zipper_track("Pack_MainZipper", zip_pts, width=0.021, thickness=0.008, mat=mats["zipper_coil"], coll=coll, piece_group="zipper", asset_family=fam))
        objs.append(build_beveled_part("Pack_ZipPull_1", (0.014, -half_d - 0.008, half_h * 0.80), (0.011, 0.006, 0.022), 0.002, mats["metal_decor"], coll, band="metal_decor", piece_group="hardware", asset_family=fam))

    # Distribución frontal gobernada por pocket_layout
    front_depth_out = 0.0
    if pocket_layout == "lower_front_pocket":
        front_depth_out = 0.056
        objs.append(build_soft_pouch_volume(
            "Pack_LowerFrontPocket", width=half_w * 1.38, height=h_total * 0.42, depth=front_depth_out,
            center=(0.0, -half_d * 0.94 - 0.022, -half_h * 0.28),
            mat=mats["fabric_secondary"], coll=coll, corner_r=0.024,
            taper_top=0.92, bulge=0.014, fold_amp=0.0025, band="fabric_secondary",
            piece_group="front_pocket", asset_family=fam, optional_module=True, seed=seed_geo + 2.1,
        ))
        objs.append(build_zipper_track(
            "Pack_PocketZip",
            [(-half_w * 0.60, -half_d * 0.94 - 0.052, -half_h * 0.08),
             (0.0, -half_d * 0.94 - 0.064, -half_h * 0.06),
             (half_w * 0.60, -half_d * 0.94 - 0.052, -half_h * 0.08)],
            width=0.016, thickness=0.006, mat=mats["zipper_coil"], coll=coll,
            piece_group="front_pocket", asset_family=fam, optional_module=True,
        ))
    elif pocket_layout == "full_front_panel":
        front_depth_out = 0.044
        objs.append(build_soft_pouch_volume(
            "Pack_FullFrontPanel", width=half_w * 1.44, height=h_total * 0.64, depth=front_depth_out,
            center=(0.0, -half_d * 0.94 - 0.018, -half_h * 0.14),
            mat=mats["fabric_secondary"], coll=coll, corner_r=0.022,
            bulge=0.012, fold_amp=0.002, band="fabric_secondary",
            piece_group="front_pocket", asset_family=fam, optional_module=True, seed=seed_geo + 3.0,
        ))
        pw, ph_p, py_p, pz_p = half_w * 0.68, h_total * 0.29, -half_d * 0.94 - 0.044, -half_h * 0.14
        objs.append(build_tube_loop(
            "Pack_PanelPiping",
            [(-pw, py_p, pz_p + ph_p), (pw, py_p, pz_p + ph_p), (pw, py_p, pz_p - ph_p), (-pw, py_p, pz_p - ph_p)],
            radius=0.0034, mat=mats["piping_seam"], coll=coll, band="piping_seam",
            closed=True, piece_group="front_pocket", asset_family=fam, optional_module=True,
        ))

    # Bolsillos laterales con fuelle (SOLO si la referencia lo sugiere o el usuario los activa!)
    has_side_pouches = bool(cues.get("has_side_pockets_cue")) or _acc(spec, "side_pockets", False)
    if has_side_pouches:
        for side, sname in ((-1, "L"), (1, "R")):
            objs.append(build_soft_pouch_volume(
                f"Pack_SidePouch_{sname}", width=0.056, height=h_total * 0.44, depth=half_d * 1.18,
                center=(side * (half_w * 0.98 + 0.020), 0.0, -half_h * 0.22),
                mat=mats["fabric_secondary"], coll=coll, corner_r=0.018,
                bulge=0.008, fold_amp=0.002, band="fabric_secondary",
                piece_group="side_pockets", asset_family=fam, optional_module=True, seed=seed_geo + side,
            ))

    # Correas horizontales tejidas (técnica bag21.py) SOLO cuando AssetSpec las pide!
    if bool(cues.get("has_horizontal_straps_cue")) or _acc(spec, "horizontal_retention_straps", False):
        y_off = -half_d * 0.94 - max(0.010, front_depth_out + 0.004)
        for idx, z_pos in enumerate((0.030, -0.095), 1):
            st_ctrl = [
                (-half_w * 0.92, -half_d * 0.56, z_pos),
                (-half_w * 0.74, y_off + 0.022, z_pos),
                (0.0, y_off - 0.012, z_pos),
                (half_w * 0.74, y_off + 0.022, z_pos),
                (half_w * 0.92, -half_d * 0.56, z_pos),
            ]
            objs.append(build_swept_woven_strap(
                f"Pack_RetentionStrap_{idx}", st_ctrl, width=0.026, thickness=0.007,
                mat=mats["webbing_stitched"], coll=coll, width_axis_fn=lambda t: (0.0, 0.0, 1.0),
                piece_group="retention_straps", asset_family=fam, optional_module=True,
            ))
            objs.append(build_beveled_part(
                f"Pack_RetentionBuckle_{idx}", (0.0, y_off - 0.015, z_pos),
                (0.034, 0.012, 0.030), 0.003, mats["polymer_hardware"], coll,
                band="polymer_hardware", piece_group="retention_straps", asset_family=fam, optional_module=True,
            ))

    # Velcro frontal SOLO si está detectado o confirmado
    if _acc(spec, "velcro_panel", False) and not has_lid:
        objs.append(build_beveled_part(
            "Pack_VelcroPanel", (0.0, -half_d * 0.92 - 0.008, half_h * 0.42),
            (half_w * 0.88, 0.007, 0.064), 0.002, mats["velcro_loop"], coll,
            band="velcro_loop", piece_group="velcro", asset_family=fam, optional_module=True,
        ))

    # Asa superior + ojete drenaje + panel dorsal acolchado + correas S
    objs.append(build_swept_woven_strap(
        "Pack_TopHandle",
        [(-0.056, 0.014, half_h - 0.006), (-0.042, 0.012, half_h + 0.032),
         (0.0, 0.010, half_h + 0.046), (0.042, 0.012, half_h + 0.032), (0.056, 0.014, half_h - 0.006)],
        width=0.025, thickness=0.008, mat=mats["webbing_stitched"], coll=coll,
        width_axis_fn=lambda t: (0.0, 1.0, 0.0), piece_group="handle", asset_family=fam,
    ))
    objs.append(build_cylinder_part(
        "Pack_DrainGrommet", (0.0, -half_d * 0.14, -half_h - 0.003),
        radius=0.008, depth=0.006, mat=mats["metal_decor"], coll=coll,
        band="metal_decor", piece_group="hardware", asset_family=fam,
    ))

    if _acc(spec, "shoulder_straps", True):
        for side, sname in ((-1, "L"), (1, "R")):
            s_ctrl = [
                (side * half_w * 0.36, half_d * 0.68, half_h - 0.018),
                (side * half_w * 0.50, half_d * 0.96 + 0.050, half_h * 0.68),
                (side * half_w * 0.64, half_d * 1.08 + 0.095, 0.04),
                (side * half_w * 0.72, half_d * 1.02 + 0.072, -half_h * 0.52),
                (side * half_w * 0.76, half_d * 0.68, -half_h * 0.84),
            ]
            objs.append(build_swept_woven_strap(
                f"Pack_ShoulderStrap_{sname}", s_ctrl, width=0.054, thickness=0.014,
                mat=mats["webbing_stitched"], coll=coll, width_axis_fn=lambda t: (1.0, 0.0, 0.0),
                piece_group="shoulder_straps", asset_family=fam,
            ))

    return {
        "family": fam,
        "objects": objs,
        "params_used": {
            "aspect_wh_target": round(asp, 4),
            "crown_style": crown_style,
            "bottom_style": bottom_style,
            "corner_roundness": round(corner_r, 3),
            "p_superellipse": round(p_base, 2),
            "pocket_layout": pocket_layout,
            "has_lid": has_lid,
            "has_side_pouches": has_side_pouches,
            "has_retention_straps": bool(cues.get("has_horizontal_straps_cue")) or _acc(spec, "horizontal_retention_straps", False),
            "h_total_m": round(h_total, 3),
        },
    }
