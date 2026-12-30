# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
from carbon_bmesh_kit import (  # noqa: E402,F401
    LoftedGridModel,
    build_beveled_part,
    build_cylinder_part,
    build_soft_pouch_volume,
    build_superellipse_body,
    build_swept_woven_strap,
    build_tube_loop,
    build_zipper_track,
    catmull_rom,
    travel_params,
    uv_band,
)


def sample_profile_20(profile: list[float] | None, z01: float) -> float:
    """Evalúa el perfil vertical de 20 bandas (z01=0 base, z01=1 cima)."""
    if not profile or len(profile) != 20 or max(profile) < 0.05:
        return 1.0
    idx_f = (1.0 - max(0.0, min(1.0, z01))) * 19.0
    i0 = int(idx_f)
    i1 = min(19, i0 + 1)
    t = idx_f - i0
    val = profile[i0] * (1.0 - t) + profile[i1] * t
    mx = max(profile[2:18]) or 1.0
    return max(0.32, min(1.18, val / mx))
