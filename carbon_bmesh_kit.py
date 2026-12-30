# SPDX-License-Identifier: GPL-3.0-or-later
# NBZ Community adaptation, 2026-12-29
"""Agente BUILDERS — Kit geométrico modular Obsidiana Carbon (100% propio, bmesh puro).

Reimplementa de forma limpia y parametrizada las técnicas propias recuperadas
por el Agente Arqueólogo:
- LoftedGridModel (evolución limpia de ForgeII_Coyote_C/generar.py::Model + uvpt)
- swept_woven_strap (sección redondeada de 12 puntos de Shadow_01/bag21.py + Catmull-Rom)
- soft_pouch_volume (capas orgánicas con pliegues armónicos, ribete y cremallera)
- superellipse_loft (cuerpo suave superelíptico guiado por silhouette_profile_20 de AssetSpec)
- surface_warp_field (deformación suave parametrizada de forma05.py::warp)

Reglas duras:
- Cero copia de mallas .p3d donantes, cero Smart UV destructivo sobre bandas.
- Cada módulo se exporta como un bpy.types.Object independiente, cerrado manifold
  (non_manifold_edges == 0, degenerate_faces == 0) con matrix_world identidad.
- Exclusivamente assets visuales decorativos (sin armas ni munición).
"""
from __future__ import annotations

import math
from typing import Callable, Iterable, Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector

from pathlib import Path
import sys

from carbon_materials_blender import CARBON_UV_BANDS  # noqa: E402

BAND_PAD_V = 0.006


def uv_band(band: str, u: float, v: float) -> tuple[float, float]:
    """Mapea (u, v) al interior seguro de la banda en el trim-sheet Carbon."""
    v0, v1 = CARBON_UV_BANDS[band]
    pad = min(BAND_PAD_V, (v1 - v0) * 0.12)
    # Clamp u para evitar desbordes extremos sin perder tiling
    u_c = float(u)
    v_c = max(0.0, min(1.0, float(v)))
    u_safe = 0.006 + 0.988 * (u_c - math.floor(u_c) if (u_c < 0.0 or u_c > 1.0) else u_c)
    v_safe = (v0 + pad) + (v1 - v0 - 2.0 * pad) * v_c
    return (u_safe, v_safe)


def catmull_rom(points: Sequence[Sequence[float]], samples_per_seg: int = 8) -> list[Vector]:
    pts = [Vector(p) for p in points]
    if len(pts) < 2:
        return pts
    padded = [pts[0]] + pts + [pts[-1]]
    out: list[Vector] = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1], padded[i], padded[i + 1], padded[i + 2]
        for s in range(samples_per_seg):
            t = s / float(samples_per_seg)
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(pt)
    out.append(pts[-1])
    return out


def travel_params(ring: Sequence[Vector]) -> list[float]:
    d = [0.0]
    for a, b in zip(ring, list(ring[1:]) + [ring[0]]):
        d.append(d[-1] + (Vector(a) - Vector(b)).length)
    total = max(d[-1], 1e-8)
    return [x / total for x in d]


class LoftedGridModel:
    """Constructor de malla cerrada manifold con UV explícitas por banda."""

    def __init__(self, band: str = "fabric_primary"):
        self.band = band
        self.verts: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.face_uvs: list[list[tuple[float, float]]] = []

    def add_v(self, pt: Sequence[float] | Vector) -> int:
        self.verts.append((float(pt[0]), float(pt[1]), float(pt[2])))
        return len(self.verts) - 1

    def add_face(self, ids: Sequence[int], uvs: Sequence[tuple[float, float]]) -> None:
        self.faces.append(tuple(int(i) for i in ids))
        self.face_uvs.append([(float(u), float(v)) for (u, v) in uvs])

    def add_grid(
        self,
        rows: Sequence[Sequence[Vector | Sequence[float]]],
        *,
        band: str | None = None,
        cycle: bool = False,
        us: Sequence[float] | None = None,
        vs: Sequence[float] | None = None,
        u_scale: float = 1.0,
        cap_ends: bool = False,
    ) -> list[list[int]]:
        use_band = band or self.band
        idx = [[self.add_v(q) for q in row] for row in rows]
        n_rows = len(rows)
        w = len(rows[0])
        m = w if cycle else (w - 1)
        if us is None:
            us = [(i / float(m)) * u_scale for i in range(m + 1)]
        if vs is None:
            vs = [j / float(max(n_rows - 1, 1)) for j in range(n_rows)]

        for j in range(n_rows - 1):
            for i in range(m):
                k = (i + 1) % w
                a, b, c, d = idx[j][i], idx[j][k], idx[j + 1][k], idx[j + 1][i]
                uv_quad = [
                    uv_band(use_band, us[i], vs[j]),
                    uv_band(use_band, us[i + 1], vs[j]),
                    uv_band(use_band, us[i + 1], vs[j + 1]),
                    uv_band(use_band, us[i], vs[j + 1]),
                ]
                self.add_face((a, b, c, d), uv_quad)

        if cap_ends and cycle:
            self.cap_ring(idx[0], rows[0], reverse=True, band=use_band)
            self.cap_ring(idx[-1], rows[-1], reverse=False, band=use_band)
        return idx

    def cap_ring(self, ring_ids: Sequence[int], ring_pts: Sequence[Vector | Sequence[float]],
                 *, reverse: bool = False, band: str | None = None) -> None:
        use_band = band or self.band
        pts = [Vector(p) for p in ring_pts]
        center = sum(pts, Vector((0.0, 0.0, 0.0))) / float(len(pts))
        ci = self.add_v(center)
        n = len(ring_ids)
        # Radios para UV radial dentro de la banda (evita estiramientos)
        uv_c = uv_band(use_band, 0.5, 0.5)
        for i in range(n):
            j = (i + 1) % n
            ang0 = 2.0 * math.pi * i / n
            ang1 = 2.0 * math.pi * j / n
            uv0 = uv_band(use_band, 0.5 + 0.36 * math.cos(ang0), 0.5 + 0.36 * math.sin(ang0))
            uv1 = uv_band(use_band, 0.5 + 0.36 * math.cos(ang1), 0.5 + 0.36 * math.sin(ang1))
            if reverse:
                self.add_face((ci, ring_ids[j], ring_ids[i]), (uv_c, uv1, uv0))
            else:
                self.add_face((ci, ring_ids[i], ring_ids[j]), (uv_c, uv0, uv1))

    def to_object(
        self,
        name: str,
        mat,
        coll,
        *,
        material_role: str | None = None,
        piece_group: str = "body",
        asset_family: str = "generic",
        optional_module: bool = False,
        smooth: bool = True,
    ):
        role = material_role or self.band
        me = bpy.data.meshes.new(f"{name}_Mesh")
        me.from_pydata(self.verts, [], self.faces)
        uv_layer = me.uv_layers.new(name="UVMap")
        flat_uvs = []
        for f_uv in self.face_uvs:
            for u, v in f_uv:
                flat_uvs.extend([u, v])
        uv_layer.data.foreach_set("uv", flat_uvs)

        bm = bmesh.new()
        bm.from_mesh(me)
        # Recalcular normales hacia afuera y soldar solo costuras microscópicas del MISMO objeto
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=list(bm.edges))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="SHORT_EDGE")
        for f in bm.faces:
            f.smooth = smooth
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()

        me.materials.append(mat)
        obj = bpy.data.objects.new(name, me)
        obj["asset_family"] = asset_family
        obj["piece_group"] = piece_group
        obj["material_role"] = role
        obj["carbon_band"] = role
        obj["optional_module"] = bool(optional_module)
        obj["editable_transform"] = True
        coll.objects.link(obj)
        return obj


def _rounded_rect_2d(w: float, h: float, r: float, corner_segs: int = 4) -> list[tuple[float, float]]:
    r = max(1e-4, min(r, w * 0.48, h * 0.48))
    ax = w * 0.5 - r
    ay = h * 0.5 - r
    pts = []
    corners = ((ax, ay), (-ax, ay), (-ax, -ay), (ax, -ay))
    for j, (cx, cz) in enumerate(corners):
        for k in range(corner_segs + 1):
            ang = math.pi * 0.5 * (j + k / float(corner_segs))
            pts.append((cx + r * math.cos(ang), cz + r * math.sin(ang)))
    return pts


def build_superellipse_body(
    name: str,
    sections: Sequence[tuple[float, float, float, float]],
    mat,
    coll,
    *,
    band: str = "fabric_primary",
    nseg: int = 48,
    fold_amp: float = 0.008,
    warp_fn: Callable[[Vector], Vector] | None = None,
    piece_group: str = "main_body",
    asset_family: str = "backpack",
    u_scale: float = 1.0,
    seed: float = 0.0,
):
    """Cuerpo superelíptico orgánico cerrado manifold con UV explícitas por banda."""
    model = LoftedGridModel(band=band)
    zmin, zmax = sections[0][0], sections[-1][0]
    zspan = max(zmax - zmin, 1e-6)
    rows: list[list[Vector]] = []
    for (z, rx, ry, p) in sections:
        tz = (z - zmin) / zspan
        ring = []
        for i in range(nseg):
            a = 2.0 * math.pi * i / nseg
            ca, sa = math.cos(a), math.sin(a)
            x = rx * math.copysign(abs(ca) ** (2.0 / p), ca)
            y = ry * math.copysign(abs(sa) ** (2.0 / p), sa)
            fold = 1.0 + fold_amp * (
                math.sin(3.0 * a + 8.5 * tz + seed) * math.sin(math.pi * tz)
                + 0.45 * math.sin(5.0 * a - 14.0 * tz + 1.3 * seed) * math.sin(math.pi * tz)
            )
            pt = Vector((x * fold, y * fold, z))
            if warp_fn is not None:
                pt = warp_fn(pt)
            ring.append(pt)
        rows.append(ring)

    us = [(i / float(nseg)) * u_scale for i in range(nseg + 1)]
    vs = [(s[0] - zmin) / zspan for s in sections]
    model.add_grid(rows, band=band, cycle=True, us=us, vs=vs, cap_ends=True)
    return model.to_object(name, mat, coll, material_role=band, piece_group=piece_group, asset_family=asset_family)


def build_swept_woven_strap(
    name: str,
    ctrl_points: Sequence[Sequence[float]],
    width: float,
    thickness: float,
    mat,
    coll,
    *,
    width_axis_fn: Callable[[float], Sequence[float]] | None = None,
    width_fn: Callable[[float], float] | None = None,
    band: str = "webbing_stitched",
    samples_per_seg: int = 7,
    piece_group: str = "straps",
    asset_family: str = "backpack",
    optional_module: bool = False,
):
    """Correa tejida curva con sección transversal redondeada de 12 puntos (técnica bag21.py)."""
    path = catmull_rom(ctrl_points, samples_per_seg=samples_per_seg)
    n = len(path)
    # Perfil de 12 puntos (normalizado w∈[-0.5,0.5], h∈[-0.5,0.5]) con cantos suaves
    prof_12 = [
        (0.50, 0.00), (0.47, 0.30), (0.40, 0.46), (0.28, 0.50), (0.00, 0.54),
        (-0.28, 0.50), (-0.40, 0.46), (-0.47, 0.30), (-0.50, 0.00),
        (-0.44, -0.40), (0.00, -0.46), (0.44, -0.40),
    ]
    rows: list[list[Vector]] = []
    # Calcular longitud acumulada para UV sin estiramiento
    arc = [0.0]
    for i in range(1, n):
        arc.append(arc[-1] + (path[i] - path[i - 1]).length)
    total_len = max(arc[-1], 1e-6)

    for i, c in enumerate(path):
        t_u = arc[i] / total_len
        t_norm = i / float(max(n - 1, 1))
        tan = (path[min(n - 1, i + 1)] - path[max(0, i - 1)]).normalized()
        wa_raw = Vector(width_axis_fn(t_norm)) if width_axis_fn else Vector((1.0, 0.0, 0.0))
        wa = wa_raw - tan * wa_raw.dot(tan)
        if wa.length < 1e-5:
            wa = Vector((0.0, 1.0, 0.0))
            wa = wa - tan * wa.dot(tan)
        wa.normalize()
        nrm = wa.cross(tan).normalized()
        w_cur = width_fn(t_norm) if width_fn else width
        ring = [c + wa * (pw * w_cur) + nrm * (ph * thickness) for (pw, ph) in prof_12]
        rows.append(ring)

    # Mapear longitud de la cinta a U y sección transversal a V para que los pespuntes corran por los bordes!
    model = LoftedGridModel(band=band)
    idx = [[model.add_v(q) for q in row] for row in rows]
    m_ring = len(prof_12)
    u_scale = max(1.0, total_len / max(width * 2.2, 0.03))
    for j in range(n - 1):
        u0 = (arc[j] / total_len) * u_scale
        u1 = (arc[j + 1] / total_len) * u_scale
        for i in range(m_ring):
            k = (i + 1) % m_ring
            # Cara exterior (0..8) recorre v=[0,1]; cara interior repite suave
            v0 = min(1.0, i / 8.0) if i <= 8 else max(0.0, 1.0 - (i - 8) / 4.0)
            v1 = min(1.0, (i + 1) / 8.0) if i < 8 else max(0.0, 1.0 - ((i + 1) - 8) / 4.0)
            model.add_face(
                (idx[j][i], idx[j][k], idx[j + 1][k], idx[j + 1][i]),
                [uv_band(band, u0, v0), uv_band(band, u0, v1), uv_band(band, u1, v1), uv_band(band, u1, v0)],
            )
    model.cap_ring(idx[0], rows[0], reverse=True, band=band)
    model.cap_ring(idx[-1], rows[-1], reverse=False, band=band)
    return model.to_object(
        name, mat, coll, material_role=band, piece_group=piece_group,
        asset_family=asset_family, optional_module=optional_module
    )


def build_soft_pouch_volume(
    name: str,
    width: float,
    height: float,
    depth: float,
    center: Sequence[float],
    mat,
    coll,
    *,
    corner_r: float | None = None,
    taper_top: float = 1.0,
    fold_amp: float = 0.0022,
    bulge: float = 0.012,
    band: str = "fabric_primary",
    mount_y_fn: Callable[[float, float], float] | None = None,
    piece_group: str = "pouch",
    asset_family: str = "utility_pouch",
    optional_module: bool = False,
    seed: float = 1.0,
):
    """Bolsa/bolsillo textil suave con fuelle y abombamiento (técnica generar.py::pouch)."""
    cx, cy, cz = float(center[0]), float(center[1]), float(center[2])
    r = corner_r if corner_r is not None else min(width, height) * 0.14
    # Capas desde espalda (t=0) hasta frente (t=1) en eje -Y (frente apunta a -Y en Blender)
    layers = [
        (0.88, 0.00),
        (0.97, 0.08),
        (1.00, 0.24),
        (1.02, 0.50),
        (1.00, 0.78),
        (0.95, 0.92),
        (0.86, 1.00),
    ]
    rows: list[list[Vector]] = []
    base_pts = _rounded_rect_2d(width, height, r, corner_segs=4)
    for (sc, t) in layers:
        ring = []
        for (px, pz) in base_pts:
            # Ahusamiento trapezoidal superior si taper_top != 1.0
            tz = max(0.0, min(1.0, (pz / max(height, 1e-6)) + 0.5))
            tx_sc = 1.0 + (taper_top - 1.0) * tz
            x_loc = px * sc * tx_sc
            z_loc = pz * sc
            fold = fold_amp * math.sin(z_loc * 55.0 + seed + x_loc * 28.0) * math.sin(math.pi * t)
            # Cara frontal abombada en -Y
            front_bulge = -bulge * math.cos(max(-1.0, min(1.0, x_loc / max(width * 0.5, 1e-5))) * math.pi * 0.5) * math.cos(max(-1.0, min(1.0, z_loc / max(height * 0.5, 1e-5))) * math.pi * 0.5)
            y_back = mount_y_fn(cx + x_loc, cz + z_loc) if mount_y_fn else (cy + depth * 0.5)
            y_front = (cy - depth * 0.5) + front_bulge
            y_loc = y_back * (1.0 - t) + y_front * t
            ring.append(Vector((cx + x_loc, y_loc, cz + z_loc + fold)))
        rows.append(ring)

    model = LoftedGridModel(band=band)
    us = travel_params(rows[3])
    vs = [t for (_, t) in layers]
    model.add_grid(rows, band=band, cycle=True, us=us, vs=vs, cap_ends=True)
    return model.to_object(
        name, mat, coll, material_role=band, piece_group=piece_group,
        asset_family=asset_family, optional_module=optional_module
    )


def build_beveled_part(
    name: str,
    center: Sequence[float],
    size: Sequence[float],
    bevel_width: float,
    mat,
    coll,
    *,
    band: str = "polymer_hardware",
    bevel_segments: int = 2,
    rotation_euler: Sequence[float] = (0.0, 0.0, 0.0),
    piece_group: str = "hardware",
    asset_family: str = "generic",
    optional_module: bool = False,
):
    """Pieza rígida biselada (hebilla, cursor, parche, dial) con UV proyectadas dentro de su banda."""
    bm = bmesh.new()
    m = Matrix.Translation(center) @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    # Aplicar rotación local alrededor del centro
    if any(abs(a) > 1e-6 for a in rotation_euler):
        from mathutils import Euler
        rmat = Matrix.Translation(center) @ Euler(rotation_euler, "XYZ").to_matrix().to_4x4() @ Matrix.Translation(-Vector(center))
        bmesh.ops.transform(bm, matrix=rmat, verts=bm.verts)
    bmesh.ops.bevel(
        bm, geom=list(bm.edges), offset=min(bevel_width, min(size) * 0.35),
        segments=bevel_segments, affect="EDGES", clamp_overlap=True,
    )
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="SHORT_EDGE")

    uv_layer = bm.loops.layers.uv.verify()
    sx, sy, sz = max(size[0], 1e-5), max(size[1], 1e-5), max(size[2], 1e-5)
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            p = loop.vert.co - Vector(center)
            if az >= ax and az >= ay:
                u, v = (p.x / sx) + 0.5, (p.y / sy) + 0.5
            elif ax >= ay and ax >= az:
                u, v = (p.y / sy) + 0.5, (p.z / sz) + 0.5
            else:
                u, v = (p.x / sx) + 0.5, (p.z / sz) + 0.5
            loop[uv_layer].uv = uv_band(band, max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))
        f.smooth = (band in ("polymer_hardware", "metal_decor", "piping_seam"))

    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    obj["asset_family"] = asset_family
    obj["piece_group"] = piece_group
    obj["material_role"] = band
    obj["carbon_band"] = band
    obj["optional_module"] = bool(optional_module)
    obj["editable_transform"] = True
    coll.objects.link(obj)
    return obj


def build_zipper_track(
    name: str,
    ctrl_points: Sequence[Sequence[float]],
    width: float,
    thickness: float,
    mat,
    coll,
    *,
    normal_axis_fn: Callable[[float], Sequence[float]] | None = None,
    piece_group: str = "zipper",
    asset_family: str = "generic",
    optional_module: bool = False,
):
    """Tira continua mapeada a la banda zipper_coil con orientación transversal a los dientes."""
    path = catmull_rom(ctrl_points, samples_per_seg=6)
    n = len(path)
    arc = [0.0]
    for i in range(1, n):
        arc.append(arc[-1] + (path[i] - path[i - 1]).length)
    total_len = max(arc[-1], 1e-6)
    u_scale = max(1.0, total_len / max(width * 2.5, 0.025))

    rows: list[list[Vector]] = []
    # Sección plana con lomo central redondeado
    prof = [(0.5, -0.45), (0.5, 0.35), (0.20, 0.50), (0.0, 0.58), (-0.20, 0.50), (-0.5, 0.35), (-0.5, -0.45), (0.0, -0.50)]
    for i, c in enumerate(path):
        t = i / float(max(n - 1, 1))
        tan = (path[min(n - 1, i + 1)] - path[max(0, i - 1)]).normalized()
        nrm = Vector(normal_axis_fn(t)) if normal_axis_fn else Vector((0.0, -1.0, 0.0))
        nrm = nrm - tan * nrm.dot(tan)
        if nrm.length < 1e-5:
            nrm = Vector((0.0, 0.0, 1.0))
            nrm = nrm - tan * nrm.dot(tan)
        nrm.normalize()
        wa = tan.cross(nrm).normalized()
        rows.append([c + wa * (pw * width) + nrm * (ph * thickness) for (pw, ph) in prof])

    model = LoftedGridModel(band="zipper_coil")
    idx = [[model.add_v(q) for q in row] for row in rows]
    m_ring = len(prof)
    for j in range(n - 1):
        u0 = (arc[j] / total_len) * u_scale
        u1 = (arc[j + 1] / total_len) * u_scale
        for i in range(m_ring):
            k = (i + 1) % m_ring
            v0 = max(0.0, min(1.0, i / 6.0)) if i <= 6 else 0.05
            v1 = max(0.0, min(1.0, (i + 1) / 6.0)) if i < 6 else 0.05
            model.add_face(
                (idx[j][i], idx[j][k], idx[j + 1][k], idx[j + 1][i]),
                [uv_band("zipper_coil", u0, v0), uv_band("zipper_coil", u0, v1), uv_band("zipper_coil", u1, v1), uv_band("zipper_coil", u1, v0)],
            )
    model.cap_ring(idx[0], rows[0], reverse=True, band="zipper_coil")
    model.cap_ring(idx[-1], rows[-1], reverse=False, band="zipper_coil")
    return model.to_object(
        name, mat, coll, material_role="zipper_coil", piece_group=piece_group,
        asset_family=asset_family, optional_module=optional_module
    )


def build_cylinder_part(
    name: str,
    center: Sequence[float],
    radius: float,
    depth: float,
    mat,
    coll,
    *,
    band: str = "metal_decor",
    vertices: int = 20,
    rotation_euler: Sequence[float] = (0.0, 0.0, 0.0),
    piece_group: str = "hardware",
    asset_family: str = "generic",
    optional_module: bool = False,
):
    bm = bmesh.new()
    from mathutils import Euler
    mat_t = Matrix.Translation(center) @ Euler(rotation_euler, "XYZ").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=vertices, radius1=radius, radius2=radius, depth=depth, matrix=mat_t)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="SHORT_EDGE")
    uv_layer = bm.loops.layers.uv.verify()
    inv_m = mat_t.inverted()
    for f in bm.faces:
        f.smooth = True
        for loop in f.loops:
            lp = inv_m @ loop.vert.co
            ang = (math.atan2(lp.y, lp.x) + math.pi) / (2.0 * math.pi)
            v_z = max(0.0, min(1.0, (lp.z / max(depth, 1e-5)) + 0.5))
            loop[uv_layer].uv = uv_band(band, ang, v_z)
    me = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    obj["asset_family"] = asset_family
    obj["piece_group"] = piece_group
    obj["material_role"] = band
    obj["carbon_band"] = band
    obj["optional_module"] = bool(optional_module)
    obj["editable_transform"] = True
    coll.objects.link(obj)
    return obj


def build_tube_loop(
    name: str,
    ctrl_points: Sequence[Sequence[float]],
    radius: float,
    mat,
    coll,
    *,
    band: str = "piping_seam",
    sides: int = 8,
    closed: bool = False,
    piece_group: str = "seam",
    asset_family: str = "generic",
    optional_module: bool = False,
):
    """Tubo/cordón/ribete cerrado manifold a lo largo de una curva Catmull-Rom."""
    path = catmull_rom(ctrl_points, samples_per_seg=5)
    n = len(path)
    rows: list[list[Vector]] = []
    side = Vector((0.0, 1.0, 0.0))
    for i, p in enumerate(path):
        nxt = path[(i + 1) % n] if closed else path[min(n - 1, i + 1)]
        prv = path[(i - 1) % n] if closed else path[max(0, i - 1)]
        tan = (nxt - prv).normalized()
        if abs(side.dot(tan)) > 0.96:
            side = Vector((0.0, 0.0, 1.0))
        side = (side - tan * side.dot(tan)).normalized()
        b = tan.cross(side).normalized()
        rows.append([p + radius * (side * math.cos(2.0 * math.pi * k / sides) + b * math.sin(2.0 * math.pi * k / sides)) for k in range(sides)])
    if closed:
        rows.append(rows[0])
    model = LoftedGridModel(band=band)
    model.add_grid(rows, band=band, cycle=True, cap_ends=(not closed))
    return model.to_object(
        name, mat, coll, material_role=band, piece_group=piece_group,
        asset_family=asset_family, optional_module=optional_module
    )
