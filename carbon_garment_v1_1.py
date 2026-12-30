# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
"""Constructor textil orgánico de Prendas Carbon V1.1 (chaquetas, hoodies y pantalones).

Mejora de calidad visual frente a v1.0 (evita aspecto de tubos, bloques o plástico):
- Torso de 14 secciones guiado por silhouette_profile_20 y pliegues gravitacionales coherentes.
- Mangas integradas con copa de hombro suave, pliegues oblicuos en codo y ángulo gobernado por AssetSpec.
- Capucha abierta con cavidad frontal real (no un huevo macizo) y costuras laterales visibles (piping_seam).
- Pantalones con transición orgánica cintura-cadera-piernas, costuras exteriores, bragueta cosida,
  pliegues de rodilla/tobillo y rodilleras asentadas limpiamente sin clipping.
"""
from __future__ import annotations

import math
from typing import Any

from mathutils import Vector

from carbon_bmesh_kit_v1_1 import (
    LoftedGridModel,
    build_beveled_part,
    build_soft_pouch_volume,
    build_superellipse_body,
    build_swept_woven_strap,
    build_tube_loop,
    build_zipper_track,
)


def _acc(spec: dict, key: str, default: bool = False) -> bool:
    e = (spec.get("visible_decorative_accessories") or {}).get(key)
    if not e or e.get("present") is None:
        return default
    return bool(e.get("present"))


def _build_organic_sleeve_or_leg(
    name: str, sections: list[tuple[Vector, float, float]], mat, coll,
    *, band: str, piece_group: str, asset_family: str,
    fold_amp: float = 0.024, crease_zone: tuple[float, float] = (0.38, 0.65),
    seed: float = 0.0,
):
    nseg = 32
    rows: list[list[Vector]] = []
    n = len(sections)
    for idx, (ctr, rx, ry) in enumerate(sections):
        tz = idx / float(max(n - 1, 1))
        tan = (sections[min(n - 1, idx + 1)][0] - sections[max(0, idx - 1)][0]).normalized()
        right = tan.cross(Vector((0.0, 1.0, 0.0)))
        right = Vector((1.0, 0.0, 0.0)) if right.length < 1e-4 else right.normalized()
        fwd = right.cross(tan).normalized()
        # Pliegues horizontales suaves tipo codo/rodilla y apilamiento hacia el puño/tobillo
        in_crease = math.exp(-((tz - 0.5 * (crease_zone[0] + crease_zone[1])) / 0.14) ** 2)
        stack = math.exp(-((tz - 0.88) / 0.09) ** 2)
        ring = []
        for i in range(nseg):
            a = 2.0 * math.pi * i / nseg
            drape = 1.0 + fold_amp * (
                0.55 * math.sin(3.0 * a + 11.0 * tz + seed) * math.sin(math.pi * tz)
                + 0.45 * math.sin(16.0 * tz + 1.2 * math.cos(a)) * in_crease
                + 0.38 * math.sin(24.0 * tz) * stack
            )
            ring.append(ctr + right * (math.cos(a) * rx * drape) + fwd * (math.sin(a) * ry * drape))
        rows.append(ring)
    m = LoftedGridModel(band=band)
    m.add_grid(rows, band=band, cycle=True, u_scale=1.3, cap_ends=True)
    return m.to_object(name, mat, coll, material_role=band, piece_group=piece_group, asset_family=asset_family)


def build_upper_garment_v1_1(spec: dict, mats: dict, coll, variant: str = "field_jacket") -> dict[str, Any]:
    is_hoodie = (variant == "hoodie_jacket")
    props = spec.get("proportions") or {}
    ctrl = spec.get("shape_controls") or {}
    cues = (spec.get("shape_signature") or {}).get("silhouette_cues") or {}
    asp = max(0.92, min(1.90, float((props.get("aspect_wh") or {}).get("value") or (1.42 if is_hoodie else 1.24))))
    fold_mul = float(ctrl.get("drape_fold_intensity", 1.0))

    # Abrigo más largo si el aspecto vertical lo sugiere
    is_long_coat = (not is_hoodie and asp < 1.18)
    torso_h = 0.720 if is_long_coat else 0.630
    half_h = torso_h * 0.5
    shoulder_hw = 0.240 if not is_hoodie else 0.248
    chest_d = 0.132 if not is_hoodie else 0.142
    hem_hw = 0.252 if is_long_coat else (0.212 if is_hoodie else 0.228)
    drop_deg = float(cues.get("sleeve_drop_angle_est_deg") or (38.0 if is_hoodie else 32.0))
    spread = max(0.16, min(0.54, (drop_deg - 16.0) / 72.0))

    # Torso orgánico de 14 secciones (caída natural de pecho, cintura y bajo)
    if props.get('photo_span'):
        reach=sorted(props['photo_span'][9:16])[3]
        hem_hw*=max(.97,min(1.035,.92+.115*reach))
    n_t = 14
    sections = []
    for k in range(n_t):
        tz = k / float(n_t - 1)
        z = -half_h + tz * torso_h
        waist_c = 1.0 - 0.08 * math.exp(-((tz - 0.36) / 0.18) ** 2)
        if tz > 0.86:
            t_sh = (tz - 0.86) / 0.14
            rx = shoulder_hw * (1.0 - 0.52 * (t_sh ** 1.3))
            ry = chest_d * (0.94 - 0.36 * (t_sh ** 1.3))
        elif tz > 0.52:
            t_ch = (tz - 0.52) / 0.34
            rx = (hem_hw * 0.96) + (shoulder_hw * 1.02 - hem_hw * 0.96) * math.sin(t_ch * math.pi * 0.5)
            ry = chest_d * (0.92 + 0.09 * math.sin(t_ch * math.pi))
        else:
            t_lo = tz / 0.52
            rx = hem_hw * (1.0 - 0.05 * t_lo) * waist_c
            ry = chest_d * (0.86 + 0.08 * t_lo) * waist_c
        sections.append((z, rx, ry, 2.75))

    objs = []
    objs.append(build_superellipse_body(
        "Jacket_Torso", sections, mats["fabric_primary"], coll,
        band="fabric_primary", nseg=48, fold_amp=0.018 * fold_mul,
        piece_group="torso", asset_family=variant, u_scale=1.9, seed=asp * 2.1,
    ))
    objs.append(build_superellipse_body(
        "Jacket_Hem",
        [(-half_h+dz,hem_hw*wx,chest_d*wy,2.9) for dz,wx,wy in [(-.012,.92,.79),(-.006,.95,.815),(.018,.967,.845),(.034,.975,.86),(.039,.944,.82)]],
        mats["fabric_secondary"], coll, band="fabric_secondary", nseg=48,
        fold_amp=0.008 * fold_mul, piece_group="hem", asset_family=variant, u_scale=2.2,
    ))

    # Costuras laterales visibles (identidad textil real)
    for side, sname in ((-1, "L"), (1, "R")):
        seam_pts = [(side * sections[k][1] * 1.005, 0.0, sections[k][0]) for k in range(1, 8, 2)]
        objs.append(build_tube_loop(f"Jacket_SideSeam_{sname}", seam_pts, radius=0.0032, mat=mats["piping_seam"], coll=coll, band="piping_seam", piece_group="seam", asset_family=variant))

        # Mangas orgánicas con copa de hombro integrada + pliegues de codo
        z_sh = sections[-3][0] - 0.02
        s_secs = [
            (Vector((side * (shoulder_hw * 0.62), 0.0, z_sh - 0.01)), 0.098, 0.102),
            (Vector((side * (shoulder_hw * 0.90), -0.002, z_sh - 0.015)), 0.094, 0.098),
            (Vector((side * (shoulder_hw + 0.068 + spread * 0.14), -0.010, z_sh - 0.115)), 0.084, 0.088),
            (Vector((side * (shoulder_hw + 0.112 + spread * 0.32), -0.026, z_sh - 0.255)), 0.074, 0.077),
            (Vector((side * (shoulder_hw + 0.148 + spread * 0.46), -0.032, z_sh - 0.395)), 0.061, 0.063),
            (Vector((side * (shoulder_hw + 0.168 + spread * 0.54), -0.028, z_sh - 0.485)), 0.049, 0.051),
        ]
        span=props.get('photo_span')
        if span:
            # Keep the cap and clearance around the torso, then place elbow and cuff
            # using the measured silhouette at the corresponding image heights.
            length=.81 if is_hoodie else .75
            for j,band,clearance in [(2,7,.315),(3,11,.302),(4,15,.300),(5,18,.302)]:
                center,rx,ry=s_secs[j]
                reach=sorted(span[band-1:band+2])[1]*length*.5-rx
                desired=max(clearance,min(abs(center.x),reach))
                close=min(1.,max(0.,(1.32-span[band])/.45))
                center.x=side*desired
                center.z-=close*(.002,.006,.011,.007)[j-2]
            # Limit abrupt direction changes around the bent elbow.
            for j in (3,4):
                point=s_secs[j][0]
                point.x=.5*point.x+.25*(s_secs[j-1][0].x+s_secs[j+1][0].x)
        # Ease the sleeve cap into the shoulder and pre-bend the elbow.
        def between(i,t,dx,dy,dz,pad):
            p,a,b=s_secs[i]
            q,c,d=s_secs[i+1]
            return (p.lerp(q,t)+Vector((side*dx,dy,dz)),a+(c-a)*t+pad,b+(d-b)*t+pad)
        s_secs=[s_secs[0],between(0,.6,.002,0,.008,.005),s_secs[1],
                between(1,.5,.012,0,.009,.003),s_secs[2],
                between(2,.72,.004,.009,0,.003),s_secs[3],
                between(3,.27,.002,.001,0,.002),between(3,.65,.001,-.006,0,0),
                s_secs[4],s_secs[5]]
        objs.append(_build_organic_sleeve_or_leg(
            f"Jacket_Sleeve_{sname}", s_secs, mats["fabric_primary"], coll,
            band="fabric_primary", piece_group="sleeves", asset_family=variant,
            fold_amp=0.032 * fold_mul, crease_zone=(0.40, 0.66), seed=(1.1 if side < 0 else 2.6),
        ))
        cp = s_secs[-1][0]
        tilt=.22 if span and span[18]<1.0 else 1.
        objs.append(_build_organic_sleeve_or_leg(
            f"Jacket_Cuff_{sname}", [
                (cp + Vector((-side*.007*tilt,0,.021)),.051,.053),
                (cp + Vector((-side*.003*tilt,0,.009)),.052,.052),
                (cp + Vector((side*.010*tilt,0,-.041)),.048,.049),
                (cp + Vector((side*.014*tilt,0,-.050)),.046,.047)],
            mats["fabric_secondary"], coll, band="fabric_secondary", piece_group="cuffs", asset_family=variant, fold_amp=0.012,
        ))
        if _acc(spec, "velcro_panel", not is_hoodie):
            objs.append(build_beveled_part(
                f"Jacket_ArmVelcro_{sname}", s_secs[4][0] + Vector((side * 0.080, 0.0, 0.0)),
                (0.010, 0.068, 0.088), 0.002, mats["velcro_loop"], coll,
                band="velcro_loop", piece_group="velcro", asset_family=variant, optional_module=True,
            ))

    # Capucha con reborde doblado frontal (silueta orgánica hueca visual, no huevo macizo!) vs cuello estructurado
    if is_hoodie:
        from cloth import hood
        objs.append(hood(coll,mats,half_h))
        lip=[]
        for k in range(48):
            a=math.tau*k/48
            lip.append((.099*math.cos(a)*(1-.12*math.sin(a)),-.127-.014*math.sin(a)+.004*math.sin(5*a),half_h+.117+.118*math.sin(a)))
        objs.append(build_tube_loop("Hood_Binding",lip,radius=.004,mat=mats["fabric_secondary"],coll=coll,closed=True))
        for side, sname in ((-1, "L"), (1, "R")):
            objs.append(build_swept_woven_strap(
                f"Jacket_HoodCord_{sname}",
                [(side * 0.045, -0.124, half_h + 0.028), (side * 0.050, -0.156, half_h - 0.065), (side * 0.044, -0.161, half_h - 0.155)],
                width=0.009, thickness=0.006, mat=mats["webbing_stitched"], coll=coll,
                piece_group="collar_or_hood", asset_family=variant,
            ))
        if props.get("photo_span"):
            # Low, folded hoods have a short narrow run above the shoulder line.
            envelope=props["photo_span"]
            narrow=next((i for i,w in enumerate(envelope[:8]) if w>.58*max(envelope)),7)
            rise=max(.58,min(1.,narrow/5.5))
            for ob in objs:
                if ob.name in ("Jacket_Hood","Hood_Binding") or ob.name.startswith("Jacket_HoodCord"):
                    for vertex in ob.data.vertices:
                        pt=vertex.co
                        pt.x*=1.+.18*(1.-rise)
                        if pt.z>half_h:pt.z=half_h+(pt.z-half_h)*rise
                    ob.data.update()
        if _acc(spec, "front_pocket", True):
            objs.append(build_soft_pouch_volume(
                "Jacket_KangarooPocket", width=0.316, height=0.172, depth=0.025,
                center=(0.0, -chest_d * 0.90 - 0.012, -half_h + 0.165),
                mat=mats["fabric_secondary"], coll=coll, corner_r=0.032,
                taper_top=0.57, bulge=0.006, fold_amp=0.0025, band="fabric_secondary",
                piece_group="front_pocket", asset_family=variant, optional_module=True,
            ))
            for side in (-1,1):
                points=[]
                for k in range(13):
                    t=k/12
                    x=side*(.123-.044*t)
                    points.append((x,-.141+.011*(x/.15)**2,-half_h+.11+.11*t))
                objs.append(build_tube_loop("Pocket_Welt",points,.0023,mats["piping_seam"],coll))
    else:
        objs.append(build_superellipse_body(
            "Jacket_Collar",
            [(half_h - 0.02, 0.118, 0.094, 2.6), (half_h + 0.048, 0.112, 0.090, 2.6), (half_h + 0.082, 0.105, 0.085, 2.6)],
            mats["fabric_secondary"], coll, band="fabric_secondary", nseg=40,
            fold_amp=0.010, piece_group="collar_or_hood", asset_family=variant,
        ))
        # Tapeta frontal + cremallera central
        objs.append(build_beveled_part(
            "Jacket_Placket", (0.0, -chest_d * 0.96, 0.0), (0.040, 0.010, torso_h * 0.94),
            0.003, mats["fabric_secondary"], coll, band="fabric_secondary",
            piece_group="zipper", asset_family=variant,
        ))
        objs.append(build_zipper_track(
            "Jacket_CenterZip",
            [(0.0, -chest_d * 0.90 - 0.006, -half_h + 0.02), (0.0, -chest_d * 1.02 - 0.006, 0.02), (0.0, -chest_d * 0.92 - 0.006, half_h - 0.01)],
            width=0.020, thickness=0.007, mat=mats["zipper_coil"], coll=coll,
            piece_group="zipper", asset_family=variant,
        ))
        if _acc(spec, "chest_pockets", True):
            for side, sname in ((-1, "L"), (1, "R")):
                objs.append(build_soft_pouch_volume(
                    f"Jacket_ChestPocket_{sname}", width=0.115, height=0.128, depth=0.026,
                    center=(side * 0.110, -chest_d * 0.96 - 0.008, half_h * 0.30),
                    mat=mats["fabric_secondary"], coll=coll, corner_r=0.016,
                    bulge=0.008, fold_amp=0.002, band="fabric_secondary",
                    piece_group="chest_pockets", asset_family=variant, optional_module=True,
                ))

    return {
        "family": variant,
        "objects": objs,
        "params_used": {
            "aspect_wh_target": round(asp, 4), "is_long_coat": is_long_coat,
            "sleeve_drop_deg": drop_deg, "drape_fold_intensity": fold_mul,
        },
    }




