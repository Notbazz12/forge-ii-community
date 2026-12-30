# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
# -*- coding: utf-8 -*-
"""Constructor de AssetSpec paramétrico puro Python (compatible con builders Carbon V1.1 y Ref-Fit V2)."""
from __future__ import annotations
from typing import Any
import math


def profile_curve(top_w: float, mid_w: float, bot_w: float, bulge_z: float = 0.5, bulge_amp: float = 0.0) -> list[float]:
    out = []
    for k in range(20):
        t = k / 19.0
        w = top_w + (mid_w - top_w) * (t / 0.5) if t < 0.5 else mid_w + (bot_w - mid_w) * ((t - 0.5) / 0.5)
        if bulge_amp:
            w += bulge_amp * math.exp(-((t - bulge_z) / 0.16) ** 2)
        out.append(round(max(0.32, min(1.08, w)), 4))
    return out


FAMILIES = {
    "civil_backpack": ("backpack", 0.72, 0.48, "lower_front_pocket"),
    "utility_pouch": ("pouch_bag", 1.28, 0.46, "top_zip"),
    "field_jacket": ("upper_garment", 1.34, 0.32, "dual_chest_pockets"),
    "hoodie_jacket": ("upper_garment", 1.36, 0.34, "kangaroo_pocket"),
    "cargo_pants": ("lower_garment", 0.62, 0.28, "side_cargo_pockets"),
    "track_pants": ("lower_garment", 0.50, 0.24, "none"),
}


def make_spec(family: str, params: dict[str, Any] | None = None, palette: str = "oliva") -> dict[str, Any]:
    params = dict(params or {})
    if family not in FAMILIES:
        raise ValueError(f"Familia no soportada: {family}. Soportadas: {sorted(FAMILIES)}")
    grp, def_asp, def_dr, def_pl = FAMILIES[family]
    asp = float(params.get("aspect_wh", def_asp))
    dr = float(params.get("depth_to_width_ratio", def_dr))
    crown = str(params.get("crown_style", "hood_peak" if family == "hoodie_jacket" else ("waist_flat" if grp == "lower_garment" else ("rounded_dome"))))
    bottom = str(params.get("bottom_style", "tapered" if family == "track_pants" else ("flat_wide" if family in ("cargo_pants") else "rounded_curved")))
    cr = float(params.get("corner_roundness", 0.62))
    wt = float(params.get("waist_taper", 1.0))
    pl = str(params.get("pocket_layout", def_pl))
    drape = float(params.get("drape_fold_intensity", 1.0))
    prof = params.get("silhouette_profile_20") or profile_curve(0.80, 0.98, 0.90, 0.5, 0.04)

    if grp == "backpack":
        acc = {"top_handle": True, "shoulder_straps": True,
               "front_pocket": pl in ("lower_front_pocket", "full_front_panel"),
               "side_pockets": False,
               "upper_flap": False and crown == "flat_boxy",
               "horizontal_retention_straps": False,
               "side_compression_straps": False, "zipper_visible": True, "velcro_panel": False}
    elif grp == "pouch_bag":
        acc = {"upper_flap": pl == "upper_flap_lid", "webbing_loops": True, "velcro_panel": bool(params.get("velcro", False)), "zipper_visible": True}
    elif grp == "upper_garment":
        is_h = family == "hoodie_jacket"
        acc = {"collar_or_hood": True, "zipper_visible": bool(params.get("zipper", not is_h)),
               "chest_pockets": bool(params.get("chest_pockets", not is_h)) and not is_h,
               "velcro_panel": False, "front_pocket": is_h}
    else:
        has_cargo = family == "cargo_pants"
        acc = {"cargo_pockets": has_cargo, "knee_patches": bool(params.get("knee_patches", False))}
    acc.update(params.get("accessories") or {})

    p = {
        "aspect_wh": asp, "depth_to_width_ratio": dr, "crown_style": crown, "bottom_style": bottom,
        "corner_roundness": cr, "waist_taper": wt, "pocket_layout": pl, "drape_fold_intensity": drape,
        "silhouette_profile_20": prof, "accessories": acc,
    }
    spec_acc = {k: {"present": bool(v), "status": "PARAMETRIC_INPUT", "confidence": 1.0} for k, v in acc.items()}
    return {
        "schema_version": "NBZ_CARBON_ASSET_SPEC_1_1",
        "spec_id": f"{family}_parametric_rev0",
        "job_id": f"param_{family}",
        "spec_rev": 0,
        "source_nature": "nbz_parametric_spec_cli",
        "family_classification": {"coarse_group": grp, "family": family, "confidence": 1.0, "status": "PARAMETRIC_INPUT", "alternatives": [], "disambiguation_evidence": {"rule_fired": "explicit_family_cli"}},
        "object_selection": {"candidate_count": 1, "candidates": [], "selected_object_id": "obj_0", "requires_user_selection": False},
        "quality_gates": {"is_clipped": False, "clipped_edges": [], "low_contrast_warning": False, "shadow_contamination_risk": False, "horizon_detected": False, "tilt_deg": 0.0, "action_required": "PROCEED", "gate_reason": "Parametric spec"},
        "proportions": {"aspect_wh": {"value": asp, "status": "PARAMETRIC_INPUT"}, "width_mm": {"value": None, "status": "UNKNOWN"}, "height_mm": {"value": None, "status": "UNKNOWN"}, "depth_mm": {"value": None, "status": "UNKNOWN"}, "depth_to_width_ratio": {"value": dr, "status": "PARAMETRIC_INPUT"}, "silhouette_profile_20": prof},
        "shape_signature": {
            "crown_style": crown, "bottom_style": bottom, "corner_roundness_est": cr, "pocket_layout_detected": pl,
            "silhouette_cues": {"sleeve_drop_angle_est_deg": (28.0 + 18.0 * (asp - 1.0)) if grp == "upper_garment" else None,
                                "has_upper_flap_cue": bool(acc.get("upper_flap", False)),
                                "has_horizontal_straps_cue": bool(acc.get("horizontal_retention_straps", False)),
                                "has_side_pockets_cue": bool(acc.get("side_pockets", False))},
        },
        "shape_controls": {"crown_style": crown, "corner_roundness": cr, "waist_taper": wt, "pocket_layout": pl, "drape_fold_intensity": drape},
        "apparent_materials_and_palette": {"primary_palette": palette, "secondary_palette": "carbon" if palette != "carbon" else "pizarra", "primary_srgb": [80, 84, 72], "material_roles_detected": ["fabric_primary"], "status": "PARAMETRIC_INPUT"},
        "visible_decorative_accessories": spec_acc,
        "params": p,
    }

