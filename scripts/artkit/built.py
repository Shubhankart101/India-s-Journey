"""Built world for the painted scenes: towns, cities, industry, ports, transport, energy and sport.

Repeated subjects (houses, towers, containers, trees, people) use domain repetition inside one model,
with per-cell hashes for variety, so a whole town costs about as much to march as a single building.
"""

from __future__ import annotations

import math

import numpy as np

from .core import F32, hexrgb, lerp, smoothstep
from .props import _N, BARK, lazy, leaf_color, leafy, model
from .sdf import (Mat, U, box, capsule, cone, cyl, cyl_x, cyl_z, ellipsoid, facade_uv, gable, length2, rep,
                  rep_angle, rep_lim, rotx, roty, rotz, smin, sphere, stone, stripes, sub, torus, windows)

PI = math.pi
BIG = F32(1e9)


def cells(p, s, n):
    """Repeat ``p`` with period ``s`` over ``n`` cells centred on 0: local coordinate and cell index."""
    k = np.clip(np.round(p / s + (n - 1) / 2), 0, n - 1)
    return p - (k - (n - 1) / 2) * s, k.astype(np.int64)


def guard(d, cx, cz, hx, hz, inset, empty=None, bound=None):
    """Cap a repeated cell's distance so rays cannot skip past a neighbouring cell's object.

    Inside a cell the step is limited to the cell border (plus ``inset``, the clear margin every object keeps from
    its border); outside the grid it is limited to the distance back to the edge cell. Empty cells are stepped
    through rather than drawn. ``bound`` (a lower bound on the distance to the whole grid) lifts the cap far from
    a row of cells that is unbounded across its width.
    """
    border = np.minimum(hx - np.abs(cx), hz - np.abs(cz))
    if empty is not None:
        d = np.where(empty, BIG, d)
    cap = np.abs(border) + inset
    if bound is not None:
        cap = np.maximum(cap, bound)
    return np.minimum(d, cap)


def grid_bound(px, py, pz, hx, top, hz):
    """Distance to the box holding a whole grid (ground to ``top``): a lower bound for any cell's contents."""
    return box(px, py - top / 2, pz, hx, top / 2, hz)


def h01(ix, iz, which=0, salt=0):
    return _N.cell_rand(np.asarray(ix, np.int64) * 7 + salt * 131 + 3, np.asarray(iz, np.int64) * 13 + salt * 17 + 5,
                        which % 3)


def pick(colors, h):
    cols = np.stack([hexrgb(c) for c in colors])
    return cols[np.clip((np.asarray(h) * len(cols)).astype(int), 0, len(cols) - 1)]


def grain(ctx, scale=0.6, amt=0.08):
    return (1 + _N.perlin(ctx.px * scale + ctx.py * 0.37, ctx.pz * scale - ctx.py * 0.21) * amt)[:, None]


CONCRETE = Mat(stone("#bdb7ab", 0.08, 2.0), spec=0.06)
CONCRETE_DARK = Mat(stone("#8f8a82", 0.1, 2.0), spec=0.05)
STEEL = Mat(stone("#a0a8ae", 0.05, 3.0), spec=0.55, shine=40, gloss=0.18)
DARK_STEEL = Mat("#4b5159", spec=0.4, shine=30)
TIN = Mat(stripes("#9ca3a8", "#858c92", 0.5), spec=0.35, shine=30)
ASPHALT = Mat("#3e4043", spec=0.05)
RUBBER = Mat("#1c1e21", spec=0.1)
PAINT_WHITE = Mat("#eeeeea", spec=0.3, shine=40)
CHROME = Mat("#c9ced3", spec=0.9, shine=70, gloss=0.4)
GLASS = Mat("#52687e", spec=0.8, shine=80, gloss=0.55)
LAMP = Mat("#fff2c8", emit="#ffe2a0")

# --------------------------------------------------------------------------------------------
# Trees in groves (one model per grove)
# --------------------------------------------------------------------------------------------

MAPLE = Mat(leaf_color("#9c2f1a", "#e58a2c", 0.6), spec=0.03, wrap=0.45, sss=0.55)
CONIFER = Mat(leaf_color("#1f3d29", "#4d6f43", 0.9), spec=0.02, wrap=0.35, sss=0.25)
BROAD = Mat(leaf_color("#36622a", "#8aa64a", 0.5), spec=0.03, wrap=0.45, sss=0.5)
TEA = Mat(leaf_color("#2f5f2a", "#7fa848", 1.6), spec=0.05, wrap=0.5, sss=0.4)


def cells2(p, s, n):
    """The two cells bracketing ``p`` (period ``s``, ``n`` cells centred on 0): [(local, index), (local, index)]."""
    k = p / s + (n - 1) / 2
    k0 = np.clip(np.floor(k), 0, n - 1)
    k1 = np.clip(k0 + 1, 0, n - 1)
    return [(p - (kk - (n - 1) / 2) * s, kk.astype(np.int64)) for kk in (k0, k1)]


def grove(x, y, z, nx=6, nz=3, spacing=9.0, h=12.0, kind="broad", seed=0, density=0.85, jitter=0.35, mat=None,
          rot=0.0):
    """A stand of trees: ``kind`` is broad, conifer or poplar. Crowns may overlap their neighbours."""

    def tree(cx, cz, ix, iz, py):
        r0, r1, r2 = h01(ix, iz, 0, seed), h01(ix, iz, 1, seed), h01(ix, iz, 2, seed)
        f = 0.75 + 0.5 * r2
        lx = cx - (r0 - 0.5) * spacing * jitter
        lz = cz - (r1 - 0.5) * spacing * jitter
        hh = h * f
        if kind == "conifer":
            crown = cone(lx, py - hh * 0.58, lz, hh * 0.2, hh * 0.015, hh * 0.42)
            crown = leafy(crown, lx, py, lz, amp=hh * 0.01, freq=12.0 / hh)
            trunk = cyl(lx, py - hh * 0.1, lz, hh * 0.025, hh * 0.1)
        elif kind == "poplar":
            crown = ellipsoid(lx, py - hh * 0.55, lz, hh * 0.13, hh * 0.42, hh * 0.13)
            crown = leafy(crown, lx, py, lz, amp=hh * 0.01, freq=10.0 / hh)
            trunk = cyl(lx, py - hh * 0.1, lz, hh * 0.02, hh * 0.1)
        else:
            rr = hh * 0.33
            crown = ellipsoid(lx, py - hh * 0.62, lz, rr, rr * 0.82, rr)
            crown = smin(crown, sphere(lx - rr * 0.45 * (r1 - 0.5), py - hh * 0.74, lz, rr * 0.7), rr * 0.3)
            sa = r0 * 6.283
            crown = smin(crown, sphere(lx - rr * 0.62 * np.cos(sa), py - hh * (0.52 + 0.12 * r2), lz - rr * 0.62 * np.sin(sa),
                                       rr * 0.55), rr * 0.35)
            crown = leafy(crown, lx, py, lz, amp=rr * 0.06, freq=2.3 / rr)
            trunk = cone(lx, py - hh * 0.25, lz, hh * 0.035, hh * 0.022, hh * 0.25)
        empty = h01(ix, iz, 0, seed + 5) > density
        return U((np.where(empty, BIG, crown), 0), (np.where(empty, BIG, trunk), 1))

    def local(px, py, pz):
        d = np.full(px.shape, BIG, F32)
        m = np.zeros(px.shape, np.int16)
        for cx, ix in cells2(px, spacing, nx):
            for cz, iz in cells2(pz, spacing, nz):
                di, mi = tree(cx, cz, ix, iz, py)
                sel = di < d
                d = np.where(sel, di, d)
                m = np.where(sel, mi, m)
        return d, m

    leaf = mat or {"conifer": CONIFER, "poplar": BROAD}.get(kind, BROAD)
    span = math.hypot(nx * spacing / 2, nz * spacing / 2)
    return model(local, x, y, z, 1.0, rot, (0, h * 0.6, 0), math.hypot(span, h * 0.8) + spacing, [leaf, BARK],
                 step=0.7)


# --------------------------------------------------------------------------------------------
# Villages, towns and cities
# --------------------------------------------------------------------------------------------

HOUSE_WALLS = ("#efe7d6", "#e3c9a0", "#d9a77a", "#c9d6d8", "#e8d2c8", "#f0e2b0", "#b7c9a8", "#e2b8a0")


def _house_color(cell, nx, nz, seed, walls):
    def color(ctx):
        cx, ix = cells(ctx.px, cell, nx)
        cz, iz = cells(ctx.pz, cell, nz)
        base = pick(walls, h01(ix, iz, 2, seed + 3)) * grain(ctx, 0.9, 0.07)
        u, v = facade_uv(ctx)
        fu = np.mod(u, 2.3) / 2.3
        fl = np.mod(v, 3.0)
        win = (np.abs(fu - 0.5) < 0.17) & (fl > 1.0) & (fl < 2.1) & (np.abs(ctx.ny) < 0.4)
        door = (np.abs(fu - 0.5) < 0.2) & (v < 2.1) & (np.abs(ctx.nz) > 0.7) & (h01(np.floor(u / 2.3), 0, 2, 5) < 0.3)
        out = np.where(win[:, None], hexrgb("#3d3a38") * (0.8 + 0.4 * h01(np.floor(u / 2.3), np.floor(v / 3), 1))[:, None],
                       base)
        out = np.where(door[:, None], hexrgb("#5c3b26"), out)
        lit = win & (h01(np.floor(u / 2.3), np.floor(v / 3), 0, 7) < 0.55)
        ctx.emit_mask = np.where(lit, 0.9, 0.0).astype(F32)
        ctx.emit_color = hexrgb("#ffc978")
        return out

    return color


def _roof_color(cell, nx, nz, seed):
    tiles = ("#a8553b", "#94472f", "#b8663f", "#7d7f80", "#8a8f93", "#9b4a3a")

    def color(ctx):
        cx, ix = cells(ctx.px, cell, nx)
        cz, iz = cells(ctx.pz, cell, nz)
        base = pick(tiles, h01(ix, iz, 1, seed + 11))
        rib = 0.9 + 0.1 * (np.mod(ctx.px * 3.0, 1.0) > 0.5)
        return base * rib[:, None] * grain(ctx, 1.2, 0.1)

    return color


def village(x, y, z, nx=6, nz=4, cell=12.0, seed=0, rot=0.0, density=0.8, storeys=(1, 2), walls=HOUSE_WALLS,
            flat=0.35):
    """Houses on a jittered grid: whitewash and ochre walls, tiled or tin gable roofs, some flat terraces."""
    half = cell / 2

    def local(px, py, pz):
        cx, ix = cells(px, cell, nx)
        cz, iz = cells(pz, cell, nz)
        r0, r1, r2 = h01(ix, iz, 0, seed), h01(ix, iz, 1, seed), h01(ix, iz, 2, seed)
        w = cell * (0.17 + 0.12 * r0)
        dd = cell * (0.15 + 0.1 * r1)
        floors = storeys[0] + np.floor(r2 * (storeys[1] - storeys[0] + 0.999))
        hh = floors * 3.0
        lx = cx - (r1 - 0.5) * (half - w - 0.5)
        lz = cz - (r0 - 0.5) * (half - dd - 0.5)
        body = box(lx, py - hh / 2, lz, w, hh / 2, dd)
        is_flat = h01(ix, iz, 1, seed + 2) < flat
        pitched = gable(lx, py - hh, lz, dd + 0.45, 1.3 + 0.9 * r1, w + 0.45)
        parapet = sub(box(lx, py - hh - 0.35, lz, w, 0.35, dd), box(lx, py - hh - 0.6, lz, w - 0.25, 0.6, dd - 0.25))
        roof = np.where(is_flat, parapet, pitched)
        empty = h01(ix, iz, 0, seed + 9) > density
        d, m = U((body, 0), (roof, np.where(is_flat, 0, 1)))
        return guard(d, cx, cz, half, half, 0.4, empty, grid_bound(px, py, pz, nx * half, storeys[1] * 3.0 + 3.0, nz * half)), m

    mats = [Mat(_house_color(cell, nx, nz, seed, walls), spec=0.04), Mat(_roof_color(cell, nx, nz, seed), spec=0.12)]
    span = math.hypot(nx * cell / 2, nz * cell / 2)
    return model(local, x, y, z, 1.0, rot, (0, 4, 0), span + cell, mats, step=0.8)


TOWER_STYLES = {
    "glass": dict(base="#6e8397", glass="#3f5873", sx=1.6, sy=3.6, wx=0.86, wy=0.82, gloss=0.45, spec=0.6),
    "office": dict(base="#a9a092", glass="#2f3b49", sx=3.2, sy=3.6, wx=0.62, wy=0.55, gloss=0.1, spec=0.15),
    "flats": dict(base="#cdbfa8", glass="#3a4450", sx=4.2, sy=3.0, wx=0.38, wy=0.46, gloss=0.0, spec=0.05),
    "teal": dict(base="#5f8b8f", glass="#2f4f5c", sx=1.8, sy=3.6, wx=0.85, wy=0.8, gloss=0.4, spec=0.5),
    "warm": dict(base="#d8b48a", glass="#4c4a4a", sx=3.0, sy=3.4, wx=0.5, wy=0.5, gloss=0.0, spec=0.06),
    "old": dict(base="#e9d8b8", glass="#4a3f38", sx=3.2, sy=3.6, wx=0.36, wy=0.5, gloss=0.0, spec=0.04),
}


def city(x, y, z, nx=10, nz=5, cell=42.0, hmin=18.0, hmax=170.0, seed=0, rot=0.0, styles=("glass", "office", "flats"),
         hpow=2.2, peak=0.55, fill=0.92, lit=0.0, spires=0.12, setbacks=0.4):
    """A skyline of towers on a street grid; taller towards the middle when ``peak`` > 0."""
    half = cell / 2
    mats = []
    for name in styles:
        st = TOWER_STYLES[name]
        mats.append(Mat(windows(st["base"], glass=st["glass"], sx=st["sx"], sy=st["sy"], wx=st["wx"], wy=st["wy"],
                                lit_frac=0.55, day_lit=lit, noise_amt=0.04), spec=st["spec"], shine=50,
                        gloss=st["gloss"]))
    mats.append(Mat("#8f9399", spec=0.3))
    ns = len(styles)

    def local(px, py, pz):
        cx, ix = cells(px, cell, nx)
        cz, iz = cells(pz, cell, nz)
        r0, r1, r2 = h01(ix, iz, 0, seed), h01(ix, iz, 1, seed), h01(ix, iz, 2, seed)
        mid = 1 - np.clip(np.abs(ix - (nx - 1) / 2) / max(nx / 2, 1), 0, 1) * peak
        hh = hmin + (hmax - hmin) * (r0 ** hpow) * mid
        w = cell * (0.26 + 0.15 * r1)
        dz = cell * (0.26 + 0.15 * r2)
        body = box(cx, py - hh / 2, cz, w, hh / 2, dz)
        sb = h01(ix, iz, 1, seed + 4) < setbacks
        top_h = hh * 0.12
        top = box(cx, py - hh - top_h, cz, w * 0.68, top_h, dz * 0.68)
        top = np.where(sb, top, BIG)
        sp = h01(ix, iz, 2, seed + 8) < spires
        spire = np.where(sp, cone(cx, py - hh - top_h * 2 - 9, cz, 1.2, 0.15, 9), BIG)
        crown_h = np.where(sb, hh + top_h * 2, hh)
        plant = box(cx - w * 0.3, py - crown_h - 1.4, cz + dz * 0.2, w * 0.22, 1.4, dz * 0.25)
        sm = np.clip((h01(ix, iz, 0, seed + 6) * ns).astype(int), 0, ns - 1)
        empty = h01(ix, iz, 1, seed + 9) > fill
        d, m = U((body, sm), (top, sm), (spire, ns), (plant, ns))
        return guard(d, cx, cz, half, half, cell * 0.1, empty, grid_bound(px, py, pz, nx * half, hmax * 1.3 + 20, nz * half)), m

    span = math.hypot(nx * cell / 2, nz * cell / 2)
    top = hmax * 1.25
    return model(local, x, y, z, 1.0, rot, (0, top / 2, 0), math.hypot(span + cell, top / 2), mats, step=0.85)


def old_town(x, y, z, nx=12, nz=4, cell=10.0, seed=0, rot=0.0, hmin=6.0, hmax=18.0, domes=0.25, lit=0.0,
             walls=("#e9d8b8", "#e2c49a", "#d9b28a", "#efe5d0", "#d8c0a8", "#c9a27a", "#e6cdb0")):
    """Dense old riverside or bazaar town: tall narrow houses, flat roofs, balconies and little domed kiosks."""
    half = cell / 2

    def local(px, py, pz):
        cx, ix = cells(px, cell, nx)
        cz, iz = cells(pz, cell, nz)
        r0, r1, r2 = h01(ix, iz, 0, seed), h01(ix, iz, 1, seed), h01(ix, iz, 2, seed)
        hh = hmin + (hmax - hmin) * r0
        w = half * (0.82 + 0.16 * r1)
        dd = half * (0.8 + 0.15 * r2)
        body = box(cx, py - hh / 2, cz, w, hh / 2, dd)
        balc = box(cx, py - hh * 0.62, cz + dd + 0.5, w * 0.7, 0.15, 0.6)
        para = sub(box(cx, py - hh - 0.5, cz, w, 0.5, dd), box(cx, py - hh - 0.9, cz, w - 0.3, 0.9, dd - 0.3))
        dm = h01(ix, iz, 2, seed + 5) < domes
        kiosk = np.minimum(np.maximum(sphere(cx, py - hh - 1.6, cz, 1.6), -(py - hh - 1.6)),
                           box(cx, py - hh - 0.8, cz, 1.4, 0.8, 1.4))
        kiosk = np.where(dm, kiosk, BIG)
        d, m = U((body, 0), (balc, 1), (para, 0), (kiosk, 2))
        return guard(d, cx, cz, half, half, 0.2, None, grid_bound(px, py, pz, nx * half + 1, hmax + 3.5, nz * half + 1)), m

    def wall(ctx):
        cx, ix = cells(ctx.px, cell, nx)
        cz, iz = cells(ctx.pz, cell, nz)
        base = pick(walls, h01(ix, iz, 1, seed + 2)) * grain(ctx, 0.8, 0.1)
        weather = np.clip(1 - np.maximum(0, 2.5 - ctx.py) * 0.06, 0.8, 1)
        u, v = facade_uv(ctx)
        fu, fv = np.mod(u, 2.0) / 2.0, np.mod(v, 3.2) / 3.2
        win = (np.abs(fu - 0.5) < 0.16) & (fv > 0.3) & (fv < 0.78) & (np.abs(ctx.ny) < 0.4) & (v > 1.0)
        arch = win & (fv > 0.68)
        out = base * weather[:, None]
        g = hexrgb("#3e352f") * (0.75 + 0.4 * h01(np.floor(u / 2), np.floor(v / 3.2), 1))[:, None]
        out = np.where(win[:, None], g, out)
        out = np.where(arch[:, None], out * 0.7, out)
        on = win & (h01(np.floor(u / 2), np.floor(v / 3.2), 0, 3) < 0.5)
        ctx.emit_mask = np.where(on, 0.85, 0.0).astype(F32)
        ctx.emit_color = hexrgb("#ffc070")
        ctx.day_lit = lit
        return out

    mats = [Mat(wall, spec=0.04), Mat("#6b4a32"), Mat(stone("#f0e6d4", 0.05, 1.0), spec=0.15)]
    span = math.hypot(nx * cell / 2, nz * cell / 2)
    return model(local, x, y, z, 1.0, rot, (0, hmax / 2, 0), math.hypot(span + cell, hmax), mats, step=0.8)


# --------------------------------------------------------------------------------------------
# Industry and energy
# --------------------------------------------------------------------------------------------


def _banded(a, b, period, y0=0.0):
    a, b = hexrgb(a), hexrgb(b)

    def color(ctx):
        t = np.mod((ctx.py - y0) / period, 1.0) < 0.5
        return np.where(t[:, None], a, b) * grain(ctx, 0.5, 0.05)

    return color


def factory(x, y, z, s=1.0, rot=0.0, length=120.0, width=50.0, height=12.0, teeth=8, chimneys=2,
            wall="#c9c2b2", roof="#8f979c", chimney_h=55.0):
    """Sawtooth-roofed works with ribbon windows and banded chimneys at the back."""
    L2, W2 = length / 2, width / 2
    p = length / teeth
    th = height * 0.45
    stacks = [(L2 * (0.55 - 0.4 * i), -W2 * 0.5) for i in range(chimneys)]

    def local(px, py, pz):
        body = box(px, py - height / 2, pz, L2, height / 2, W2)
        u = rep_lim(px + p / 2, p, -teeth // 2, teeth // 2 - 1) if teeth % 2 == 0 else rep_lim(px, p, -(teeth // 2), teeth // 2)
        slope = (py - height - th * (u / p + 0.5)) * (p / math.hypot(p, th))
        teeth_d = np.maximum(box(px, py - height - th / 2, pz, L2, th / 2, W2), slope)
        stack_d = BIG
        cap = BIG
        for sx, sz in stacks:
            stack_d = np.minimum(stack_d, cone(px - sx, py - chimney_h / 2, pz - sz, 2.6, 1.7, chimney_h / 2))
            cap = np.minimum(cap, cyl(px - sx, py - chimney_h, pz - sz, 2.0, 0.6))
        return U((body, 0), (teeth_d, 1), (stack_d, 2), (cap, 3))

    roofc = hexrgb(roof)

    def roof_col(ctx):
        glass = ctx.nx < -0.6
        rib = 0.9 + 0.1 * (np.mod(ctx.pz * 2.0, 1.0) > 0.5)
        return np.where(glass[:, None], hexrgb("#4f6476"), roofc * rib[:, None])

    mats = [Mat(windows(wall, glass="#46576a", sx=4.0, sy=height, wx=0.8, wy=0.18, y0=height * 0.35 - height * 0.5,
                        lit_frac=0.7), spec=0.05),
            Mat(roof_col, spec=0.35, shine=40, gloss=0.1),
            Mat(_banded("#c8463a", "#ecebe6", 7.0)), Mat("#3a3a3a")]
    return model(local, x, y, z, s, rot, (0, chimney_h / 2, 0), math.hypot(L2 + 4, chimney_h / 2 + 4) + 6, mats,
                 step=0.8)


def chimney_tops(x, y, z, s=1.0, rot=0.0, length=120.0, width=50.0, chimneys=2, chimney_h=55.0):
    """World positions of a factory's chimney mouths (for painting smoke)."""
    L2, W2 = length / 2, width / 2
    out = []
    for i in range(chimneys):
        lx, lz = L2 * (0.55 - 0.4 * i), -W2 * 0.5
        if rot:
            c, sn = math.cos(-rot), math.sin(-rot)
            lx, lz = c * lx + sn * lz, -sn * lx + c * lz
        out.append((x + lx * s, y + chimney_h * s, z + lz * s))
    return out


def cooling_tower(x, y, z, s=1.0, r=34.0, h=120.0):
    y0, a = 0.76 * h, 0.4 * h
    rt = r / math.sqrt(1 + (y0 / a) ** 2)

    def local(px, py, pz):
        rad = rt * np.sqrt(1 + ((py - y0) / a) ** 2)
        shell = np.abs(length2(px, pz) - rad) - 0.9
        d = np.maximum(shell * 0.8, np.maximum(-py, py - h))
        lip = np.maximum(np.abs(length2(px, pz) - rad) - 1.4, np.abs(py - h + 1.0) - 1.0)
        return U((d, 0), (lip, 1))

    def col(ctx):
        stain = np.clip(1 - np.maximum(0, 8 - ctx.py) * 0.02, 0.82, 1) * (1 + _N.perlin(ctx.px * 0.15, ctx.py * 0.06) * 0.05)
        return hexrgb("#c6c2b8") * stain[:, None]

    return model(local, x, y, z, s, 0, (0, h / 2, 0), math.hypot(r * 1.1, h / 2) + 4,
                 [Mat(col, spec=0.04), CONCRETE_DARK], step=0.75)


def tank_farm(x, y, z, nx=4, nz=2, r=14.0, h=16.0, spacing=38.0, seed=0, rot=0.0, color="#e6e4dc"):
    half = spacing / 2

    def local(px, py, pz):
        cx, ix = cells(px, spacing, nx)
        cz, iz = cells(pz, spacing, nz)
        f = 0.75 + 0.35 * h01(ix, iz, 0, seed)
        rr, hh = r * f, h * (0.8 + 0.4 * h01(ix, iz, 1, seed))
        body = cyl(cx, py - hh / 2, cz, rr, hh / 2)
        roof = np.maximum(ellipsoid(cx, py - hh, cz, rr, rr * 0.18, rr), -(py - hh))
        rail = np.maximum(np.abs(length2(cx, cz) - rr + 0.3) - 0.12, np.abs(py - hh - 0.6) - 0.08)
        bund = sub(box(cx, py - 0.6, cz, half * 0.92, 0.6, half * 0.92), box(cx, py - 0.8, cz, half * 0.9, 0.9, half * 0.9))
        d, m = U((body, 0), (roof, 0), (rail, 1), (bund, 2))
        return guard(d, cx, cz, half, half, 1.0, None, grid_bound(px, py, pz, nx * half, h * 1.2 + r * 0.4 + 1.5, nz * half)), m

    def tank_col(ctx):
        band = (np.abs(ctx.py - 2.0) < 0.5)
        return np.where(band[:, None], hexrgb("#3b6fae"), hexrgb(color) * grain(ctx, 0.2, 0.04))

    mats = [Mat(tank_col, spec=0.35, shine=40, gloss=0.08), DARK_STEEL, CONCRETE]
    span = math.hypot(nx * spacing / 2, nz * spacing / 2)
    return model(local, x, y, z, 1.0, rot, (0, h / 2, 0), span + spacing, mats, step=0.85)


def refinery(x, y, z, s=1.0, rot=0.0, n=6, flare=True):
    """Distillation columns, pipe racks and a flare stack."""
    cols = [(-30 + i * 11.0, 0.0, 3.0 + (i % 3) * 0.8, 38 + (i * 13) % 22) for i in range(n)]

    def local(px, py, pz):
        d = BIG
        for cx, cz, r, hh in cols:
            d = np.minimum(d, cyl(px - cx, py - hh / 2, pz - cz, r, hh / 2))
            ring = np.maximum(np.abs(length2(px - cx, pz - cz) - r - 0.4) - 0.12, np.abs(rep(py - 4, 7.0)) - 0.12)
            d = np.minimum(d, np.maximum(ring, np.maximum(-py, py - hh + 2)))
        rack = box(px, py - 9, pz + 12, 46, 0.4, 2.5)
        legs = box(rep_lim(px, 8, -5, 5), py - 4.5, pz + 12, 0.3, 4.5, 2.4)
        pipes = cyl_x(px, py - 9.8, rep_lim(pz + 12, 1.0, -2, 2), 0.35, 46)
        d2 = np.minimum(rack, np.minimum(legs, pipes))
        fl = cyl(px - 52, py - 40, pz + 4, 0.9, 40) if flare else BIG
        flame = ellipsoid(px - 52, py - 84, pz + 4, 2.2, 5.0, 2.2) if flare else BIG
        return U((d, 0), (d2, 1), (fl, 2), (flame, 3))

    mats = [STEEL, Mat("#7c7f84", spec=0.3), Mat(_banded("#c8463a", "#ecebe6", 6.0)),
            Mat("#ffd27a", emit="#ffb347")]
    return model(local, x, y, z, s, rot, (5, 40, 4), 75, mats, step=0.8)


def solar_farm(x, y, z, rows=10, length=160.0, pitch=7.5, tilt=0.42, rot=0.0):
    """Rows of tilted photovoltaic tables facing the camera."""

    def local(px, py, pz):
        cz, iz = cells(pz, pitch, rows)
        ty, tz = rotx(py - 1.6, cz, -tilt)
        panel = box(px, ty, tz, length / 2, 0.05, 1.9)
        legs = cyl(rep_lim(px, 4.0, -int(length / 8), int(length / 8)), py - 0.8, cz + 0.6, 0.06, 0.8)
        d, m = U((panel, 0), (legs, 1))
        bb = box(px, py - 1.8, pz, length / 2 + 0.2, 1.9, rows * pitch / 2)
        return guard(d, BIG * 0, cz, BIG, pitch / 2, 0.6, bound=bb), m

    def pv(ctx):
        u = np.mod(ctx.px / 1.0, 1.0)
        v = np.mod(ctx.pz * 1.15 + ctx.py * 0.6, 1.0)
        line = (u < 0.05) | (v < 0.06)
        base = hexrgb("#1d3150") * (0.9 + 0.2 * h01(np.floor(ctx.px), np.floor(ctx.pz * 1.15), 0))[:, None]
        back = ctx.ny < 0
        out = np.where(line[:, None], hexrgb("#8392a6"), base)
        return np.where(back[:, None], hexrgb("#b5b8ba"), out)

    span = math.hypot(length / 2, rows * pitch / 2)
    return model(local, x, y, z, 1.0, rot, (0, 1.5, 0), span + 4, [Mat(pv, spec=0.9, shine=90, gloss=0.5), STEEL],
                 step=0.8)


def wind_turbine(x, y, z, s=1.0, h=90.0, blade=44.0, phase=0.3, yaw=0.0):
    def local(px, py, pz):
        tower = cone(px, py - h / 2, pz, 2.3, 1.4, h / 2)
        nac = box(px, py - h, pz - 2.0, 1.8, 1.8, 5.0, r=0.9)
        hub = ellipsoid(px, py - h, pz + 3.6, 1.6, 1.6, 2.4)
        bl = BIG
        for k in range(3):
            a = phase + k * math.tau / 3
            u, v = rotz(px, py - h, -a)
            taper = np.clip(1.0 - np.clip(v, 0, blade) / blade * 0.7, 0.25, 1.0)
            bl = np.minimum(bl, ellipsoid(u + 0.4 * (v / blade), v - blade / 2, pz + 3.8, 1.5 * taper + 0.3, blade / 2, 0.35) * 0.8)
        return U((tower, 0), (nac, 0), (hub, 0), (bl, 0))

    return model(local, x, y, z, s, yaw, (0, h * 0.8, 0), h * 0.5 + blade + 4, [Mat("#f1f2f0", spec=0.35, shine=40)],
                 step=0.75)


def pylon(x, y, z, s=1.0, rot=0.0, h=42.0):
    """Lattice transmission tower (legs and cross-arms read as a silhouette)."""

    def local(px, py, pz):
        t = np.clip(py / h, 0, 1)
        half = 4.2 * (1 - t) + 0.8 * t
        ax, az = np.abs(px) - half, np.abs(pz) - half
        legs = length2(ax, az) - 0.28
        legs = np.maximum(legs, np.maximum(-py, py - h))
        lat = np.minimum(np.abs(ax), np.abs(az)) - 0.1
        brace = np.maximum(np.maximum(lat, np.maximum(np.abs(px), np.abs(pz)) - half - 0.1),
                           np.abs(np.mod(py + np.maximum(np.abs(px), np.abs(pz)) * 1.6, 6.0) - 3.0) - 0.12)
        brace = np.maximum(brace, np.maximum(-py, py - h))
        arms = np.minimum(box(px, py - h * 0.78, pz, 9.0, 0.35, 0.5), box(px, py - h * 0.6, pz, 11.0, 0.35, 0.5))
        ins = np.minimum(box(np.abs(px) - 8.5, py - h * 0.78 + 1.4, pz, 0.15, 1.2, 0.15),
                         box(np.abs(px) - 10.5, py - h * 0.6 + 1.4, pz, 0.15, 1.2, 0.15))
        return U((np.minimum(np.minimum(legs, brace), arms), 0), (ins, 1))

    return model(local, x, y, z, s, rot, (0, h / 2, 0), math.hypot(12, h / 2) + 2,
                 [Mat("#8a9097", spec=0.4), Mat("#c9d3d8", spec=0.6)], step=0.6)


def open_pit_machines(x, y, z, s=1.0, rot=0.0, kind="haul"):
    """Mining haul truck or hydraulic excavator in yellow paint."""

    def truck(px, py, pz):
        chassis = box(px, py - 2.4, pz, 6.0, 0.8, 3.0)
        bed = np.maximum(box(px + 0.8, py - 4.4, pz, 5.4, 1.6, 3.3, r=0.2), (py - 4.4) - (px + 0.8) * 0.18 - 1.6)
        cab = box(px - 5.0, py - 4.0, pz + 1.6, 1.0, 0.9, 1.2)
        wheels = cyl_z(np.abs(px - 0.4) - 4.0, py - 1.75, np.abs(pz) - 2.4, 1.75, 0.75)
        return U((np.minimum(chassis, bed), 0), (cab, 1), (wheels, 2))

    def excavator(px, py, pz):
        tracks = box(px, py - 0.9, np.abs(pz) - 1.9, 3.6, 0.9, 0.7, r=0.4)
        body = box(px + 0.5, py - 2.8, pz, 2.8, 1.1, 2.2, r=0.2)
        cab = box(px - 1.0, py - 4.4, pz + 1.2, 0.9, 0.9, 0.9)
        boom = capsule(px, py, pz, (1.5, 3.0, 0), (6.5, 7.0, 0), 0.55)
        arm = capsule(px, py, pz, (6.5, 7.0, 0), (9.0, 2.8, 0), 0.4)
        bucket = box(px - 9.2, py - 1.9, pz, 0.9, 0.9, 1.1, r=0.2)
        return U((np.minimum(body, np.minimum(boom, arm)), 0), (cab, 1), (np.minimum(tracks, bucket), 2))

    fn = truck if kind == "haul" else excavator
    mats = [Mat(stone("#e0a92a", 0.08, 1.5), spec=0.3, shine=30), Mat("#3a4148", spec=0.6, gloss=0.3),
            Mat("#222426", spec=0.05)]
    return model(fn, x, y, z, s, rot, (1, 3, 0), 11, mats, step=0.8)


def conveyor(x, y, z, s=1.0, rot=0.0, length=120.0, rise=24.0):
    ang = math.atan2(rise, length)

    def local(px, py, pz):
        u, v = rotz(px, py - rise / 2, -ang)
        belt = box(u, v, pz, math.hypot(length, rise) / 2, 0.9, 1.6)
        legs = box(rep_lim(px, 16.0, -int(length / 32), int(length / 32)), py - (rise / 2 + px * rise / length) / 2, pz,
                   0.3, np.maximum((rise / 2 + px * rise / length) / 2, 0.1), 1.2)
        return U((belt, 0), (legs, 1))

    return model(local, x, y, z, s, rot, (0, rise / 2, 0), length / 2 + 10, [Mat("#8b8f95", spec=0.3), DARK_STEEL],
                 step=0.7)


# --------------------------------------------------------------------------------------------
# Ports, ships and boats
# --------------------------------------------------------------------------------------------

BOX_COLORS = ("#3c7fb1", "#b23a2e", "#d8782f", "#3f7d4a", "#8d8f91", "#e2e2dc", "#d9b23a", "#2f7f86", "#7c2b34",
              "#1f4f8a", "#c25a3c")
CL, CW, CH = 12.6, 2.75, 2.6


def _box_color(seed, nx, nz, ox=0.0, oz=0.0):
    def color(ctx):
        cx, ix = cells(ctx.px - ox, CL, nx)
        cz, iz = cells(ctx.pz - oz, CW, nz)
        iy = np.floor(ctx.py / CH).astype(np.int64)
        base = pick(BOX_COLORS, h01(ix * 5 + iy, iz, 0, seed))
        side = np.abs(ctx.ny) < 0.5
        rib = np.where(side & (np.abs(ctx.nz) > 0.5), 0.9 + 0.12 * (np.mod(ctx.px * 3.2, 1.0) > 0.5), 1.0)
        seam = np.abs(np.mod(ctx.py, CH) - CH / 2) > CH / 2 - 0.08
        out = base * rib[:, None] * (0.92 + 0.12 * h01(ix, iz * 3 + iy, 1, seed))[:, None]
        return np.where(seam[:, None], out * 0.55, out)

    return color


def container_yard(x, y, z, nx=6, nz=10, layers=4, rot=0.0, seed=0, density=0.9):
    def local(px, py, pz):
        cx, ix = cells(px, CL, nx)
        cz, iz = cells(pz, CW, nz)
        lv = 1 + np.floor(h01(ix, iz // 2, 0, seed) * layers)
        lv = np.where(h01(ix, iz, 1, seed + 3) > density, 0, lv)
        d = box(cx, py - lv * CH / 2, cz, CL / 2 - 0.25, np.maximum(lv * CH / 2, 0.01), CW / 2 - 0.08)
        return (guard(d, cx, cz, CL / 2, CW / 2, 0.1, lv == 0, grid_bound(px, py, pz, nx * CL / 2, layers * CH, nz * CW / 2)),
                np.zeros(px.shape, np.int16))

    span = math.hypot(nx * CL / 2, nz * CW / 2)
    return model(local, x, y, z, 1.0, rot, (0, layers * CH / 2, 0), span + 6,
                 [Mat(_box_color(seed, nx, nz), spec=0.12, shine=30)], step=0.85)


def sts_crane(x, y, z, s=1.0, rot=0.0, color="#cf3f2c", h=46.0, out=55.0, back=24.0, gauge=18.0, load=True):
    """Ship-to-shore gantry crane; the boom reaches towards +z (the water)."""

    def local(px, py, pz):
        ax, az = np.abs(px) - 8.0, np.abs(pz - 0) - gauge / 2
        legs = box(ax, py - h / 2, az, 0.8, h / 2, 0.8)
        sill = box(px, py - 1.0, np.abs(pz) - gauge / 2, 9.0, 0.6, 1.1)
        portal = box(ax, py - h * 0.62, pz, 0.6, 0.6, gauge / 2)
        top = box(px, py - h, np.abs(pz) - gauge / 2, 9.0, 1.0, 1.0)
        boom = box(np.abs(px) - 4.5, py - h - 2.5, pz - (out - back) / 2, 0.7, 1.3, (out + back) / 2)
        apex = (0.0, h + 22.0, 2.0)
        stays = BIG
        for sx in (-4.5, 4.5):
            stays = np.minimum(stays, capsule(px, py, pz, (sx, h + 3, out * 0.55), (sx * 0.6, apex[1], apex[2]), 0.25))
            stays = np.minimum(stays, capsule(px, py, pz, (sx, h + 3, -back * 0.9), (sx * 0.6, apex[1], apex[2]), 0.25))
            stays = np.minimum(stays, capsule(px, py, pz, (sx, h, gauge / 2), (sx * 0.6, apex[1], apex[2]), 0.5))
        house = box(px, py - h - 6.0, pz + back - 7, 5.5, 3.0, 5.0)
        trolley = box(px, py - h + 0.5, pz - out * 0.6, 4.0, 1.0, 2.0)
        cab = box(px - 2.5, py - h + 2.0, pz - out * 0.6, 1.2, 1.2, 1.4)
        ropes = box(np.abs(px) - 1.5, py - h + 10, pz - out * 0.6, 0.06, 10, 0.06) if load else BIG
        spreader = box(px, py - h + 20.5, pz - out * 0.6, 6.0, 0.4, 1.3) if load else BIG
        crate = box(px, py - h + 22.2, pz - out * 0.6, 6.0, 1.3, 1.3) if load else BIG
        steel = np.minimum(np.minimum(legs, portal), np.minimum(top, boom))
        return U((steel, 0), (sill, 0), (stays, 1), (house, 2), (trolley, 2), (cab, 3), (ropes, 1), (spreader, 1),
                 (crate, 4))

    mats = [Mat(stone(color, 0.06, 2.0), spec=0.3, shine=30), DARK_STEEL, PAINT_WHITE,
            Mat(windows("#dcdcd8", glass="#3c4a58", sx=1.2, sy=2.4, wx=0.8, wy=0.6)), Mat("#3c7fb1", spec=0.2)]
    return model(local, x, y, z, s, rot, (0, h * 0.6, (out - back) / 2), math.hypot((out + back) / 2 + 4, h * 0.7) + 6,
                 mats, step=0.7)


def _hull_plan(px, pz, L, B, bow=1.3, stern=0.25):
    """Plan-view distance for a ship hull along x with a pointed bow at +x."""
    hb = B / 2
    t = np.clip((px - (L / 2 - B * bow)) / (B * bow), 0, 1)
    width = hb * np.sqrt(np.clip(1 - t * t, 0, 1))
    ts = np.clip((-(px) - (L / 2 - B * stern)) / (B * stern), 0, 1)
    width = width * (1 - 0.15 * ts)
    return np.maximum(np.abs(pz) - width, np.abs(px) - L / 2) * 0.75


def container_ship(x, y, z, s=1.0, rot=0.0, L=230.0, B=32.0, hull="#24395a", boot="#8c2e2a", seed=0, tiers=5,
                   kind="container"):
    """Container ship (or a grey warship with ``kind='navy'``) floating with its waterline at y."""
    free = 9.0
    bays = int((L * 0.62) // CL)
    rows = int((B - 4) // CW)
    ox = L * 0.08

    def local(px, py, pz):
        if kind == "navy":
            deck = free + 2.8 * smoothstep(L * 0.05, L * 0.5, px)
            flare = 0.86 + 0.14 * np.clip(py / free, 0, 1)
            hull_d = np.maximum(_hull_plan(px, pz, L, B * flare, bow=1.6), np.maximum(py - deck, -(py + 6)))
            h = py - free

            def taper(cx, hl, hw, top, slope=0.12, bottom=-0.5):
                return np.maximum(np.maximum(np.abs(px - cx) - hl, np.abs(pz) - (hw - np.clip(h, 0, None) * slope)),
                                  np.maximum(h - top, bottom - h)) * 0.9

            main = taper(-L * 0.02, L * 0.14, B * 0.42, 7.0)
            bridge = taper(L * 0.08, L * 0.05, B * 0.34, 11.5)
            hangar = taper(-L * 0.21, L * 0.07, B * 0.4, 6.0, slope=0.05)
            mx = L * 0.05
            mast = np.maximum(np.maximum(np.abs(px - mx), np.abs(pz)) - (3.0 - (h - 11) * 0.16),
                              np.abs(h - 18.5) - 7.5) * 0.85
            funnel = taper(-L * 0.1, 4.5, 3.4, 13.5, slope=0.18)
            vls = box(px - L * 0.2, h - 0.6, pz, 4.5, 0.6, B * 0.22)
            turret = box(px - L * 0.31, h - 1.6 - 2.8 * smoothstep(L * 0.05, L * 0.5, px), pz, 2.6, 1.3, 2.2, r=0.9)
            barrel = cyl_x(px - L * 0.31 - 6.0, h - 3.5, pz, 0.24, 4.2)
            dome = sphere(px - mx, h - 27.6, pz, 1.4)
            yard = box(px - mx, h - 22.5, pz, 0.3, 0.25, 4.2)
            grey = np.minimum(np.minimum(np.minimum(main, bridge), np.minimum(hangar, mast)),
                              np.minimum(np.minimum(funnel, vls), turret))
            dark = np.minimum(np.minimum(barrel, dome), yard)
            return U((hull_d, 0), (grey, 2), (dark, 3))
        plan = _hull_plan(px, pz, L, B)
        hull_d = np.maximum(plan, np.maximum(py - free - np.clip(px - L * 0.35, 0, None) * 0.03, -(py + 8)))
        sup = box(px + L / 2 - 26, py - free - 13, pz, 7.0, 13, B / 2 - 2.5)
        bridge = box(px + L / 2 - 24, py - free - 25.5, pz, 4.5, 1.2, B / 2 + 0.5)
        funnel = box(px + L / 2 - 36, py - free - 15, pz, 3.5, 8, 3.5, r=0.8)

        def stacks(qx, qy, qz):
            cx, ix = cells(qx - ox, CL, bays)
            cz, iz = cells(qz, CW, rows)
            lv = np.floor(2 + h01(ix, iz // 3, 0, seed) * (tiers - 1))
            return box(cx, qy - free - lv * CH / 2, cz, CL / 2 - 0.3, lv * CH / 2, CW / 2 - 0.05)

        bnd = box(px - ox, py - free - tiers * CH / 2, pz, bays * CL / 2, tiers * CH / 2 + 0.5, rows * CW / 2)
        boxes = lazy(bnd, stacks, px, py, pz)
        return U((hull_d, 0), (sup, 2), (bridge, 2), (funnel, 3), (boxes, 1))

    hullc, bootc = hexrgb(hull if kind != "navy" else "#6f7781"), hexrgb(boot)

    def hull_col(ctx):
        under = ctx.py < 1.2
        stripe = (np.abs(ctx.py - (free - 0.6)) < 0.35) & (kind != "navy")
        out = np.where(under[:, None], bootc, hullc) * grain(ctx, 0.1, 0.06)
        streak = 1 - 0.08 * np.clip(_N.perlin(ctx.px * 0.4, ctx.py * 0.1) , 0, 1)
        out = out * streak[:, None]
        return np.where(stripe[:, None], hexrgb("#e8e6e0"), out)

    def navy_sup(ctx):
        out = hexrgb("#8b939c") * grain(ctx, 0.15, 0.04)
        win = (ctx.py > free + 9.6) & (ctx.py < free + 10.7) & (ctx.px > L * 0.035)
        return np.where(win[:, None], hexrgb("#262e36"), out)

    if kind == "navy":
        sup_mat = Mat(navy_sup, spec=0.2, shine=30)
    else:
        sup_mat = Mat(windows("#efefea", glass="#33404c", sx=1.6, sy=2.8, wx=0.6, wy=0.5, lit_frac=0.6), spec=0.2)
    mats = [Mat(hull_col, spec=0.2, shine=30), Mat(_box_color(seed, bays, rows, ox=ox), spec=0.12), sup_mat,
            Mat("#d24a32" if kind != "navy" else "#4a525a", spec=0.2)]
    return model(local, x, y, z, s, rot, (0, 8, 0), L / 2 + 16, mats, step=0.8)


def boat(x, y, z, s=1.0, rot=0.0, kind="fishing", L=11.0, B=3.2, color="#2f6fa8", trim="#e9e4d6", seed=0):
    """Small craft along x: fishing boat, Kerala houseboat (kettuvallam), river ferry or country boat."""

    def local(px, py, pz):
        rise = (px / (L / 2)) ** 2 * (1.4 if kind == "houseboat" else 0.9)
        hull = np.maximum(ellipsoid(px, py - 0.3, pz, L / 2, 1.6, B / 2), py - 0.9 - rise)
        hull = np.maximum(hull, -(py + 1.2))
        if kind == "houseboat":
            roof = np.maximum(np.abs(ellipsoid(px, py - 1.0, pz, L * 0.36, 2.1, B * 0.5)) - 0.12, -(py - 1.0))
            deck = box(px, py - 1.0, pz, L * 0.36, 0.1, B * 0.45)
            posts = box(rep_lim(px, 1.6, -2, 2), py - 1.8, np.abs(pz) - B * 0.44, 0.08, 0.8, 0.08)
            return U((hull, 0), (roof, 2), (deck, 1), (posts, 1))
        if kind == "ferry":
            deck1 = box(px, py - 2.2, pz, L * 0.38, 1.1, B * 0.48, r=0.2)
            deck2 = box(px + L * 0.06, py - 3.9, pz, L * 0.24, 0.7, B * 0.42, r=0.2)
            funnel = cyl(px + L * 0.06, py - 5.0, pz, 0.35, 0.6)
            return U((hull, 0), (deck1, 3), (deck2, 3), (funnel, 1))
        if kind == "country":
            awn = np.maximum(np.abs(ellipsoid(px + L * 0.1, py - 0.6, pz, L * 0.16, 1.2, B * 0.5)) - 0.08, -(py - 0.6))
            pole = capsule(px, py, pz, (-L * 0.44, 0.6, 0), (-L * 0.25, 3.2, 0.4), 0.05)
            return U((hull, 0), (awn, 2), (pole, 1))
        cabin = box(px + L * 0.12, py - 1.7, pz, L * 0.12, 0.8, B * 0.32, r=0.1)
        mast = cyl(px - L * 0.18, py - 3.0, pz, 0.07, 2.2)
        boom = capsule(px, py, pz, (-L * 0.18, 4.8, 0), (-L * 0.42, 1.8, 0), 0.04)
        return U((hull, 0), (cabin, 3), (mast, 1), (boom, 1))

    base, trimc = hexrgb(color), hexrgb(trim)

    def hull_col(ctx):
        band = ctx.py > 0.45
        top = np.where(band[:, None], trimc, base)
        if kind in ("houseboat", "country"):
            top = np.where(band[:, None], hexrgb("#5a3a22"), hexrgb("#3e2a1c"))
            top = top * (0.85 + 0.25 * (np.mod(ctx.py * 5.0, 1.0) > 0.5))[:, None]
        return top * grain(ctx, 1.2, 0.08)

    def thatch(ctx):
        weave = 0.85 + 0.2 * (np.mod(ctx.px * 4.0 + np.round(ctx.py * 6.0) * 0.5, 1.0) > 0.5)
        return hexrgb("#b88d4f") * weave[:, None] * grain(ctx, 2.0, 0.1)

    mats = [Mat(hull_col, spec=0.15), Mat("#5a4a3a"), Mat(thatch, spec=0.03, wrap=0.2),
            Mat(windows("#f0ece2", glass="#3a4752", sx=1.0, sy=1.6, wx=0.6, wy=0.5, lit_frac=0.6), spec=0.15)]
    return model(local, x, y, z, s, rot, (0, 1.2, 0), L / 2 + 2.5, mats, step=0.7)


def lighthouse(x, y, z, s=1.0, h=32.0, r0=3.6, r1=2.2, bands=("#f2f0ea", "#c8392c")):
    def local(px, py, pz):
        tower = cone(px, py - h / 2, pz, r0, r1, h / 2)
        gallery = cyl(px, py - h - 0.3, pz, r1 + 1.1, 0.3)
        rail = np.maximum(np.abs(length2(px, pz) - r1 - 1.0) - 0.05, np.abs(py - h - 1.0) - 0.5)
        lantern = cyl(px, py - h - 2.0, pz, r1 * 0.75, 1.4)
        cap = np.maximum(sphere(px, py - h - 3.4, pz, r1 * 0.85), -(py - h - 3.4))
        house = box(px - r0 - 3, py - 2, pz + 1, 3.0, 2.0, 2.6)
        roof = gable(px - r0 - 3, py - 4, pz + 1, 3.0, 1.2, 3.2)
        return U((tower, 0), (gallery, 1), (rail, 1), (lantern, 2), (cap, 3), (house, 4), (roof, 3))

    mats = [Mat(_banded(bands[0], bands[1], h / 3.5)), DARK_STEEL, Mat("#fff6d6", emit="#ffe9a8", gloss=0.5),
            Mat("#3a3f45", spec=0.3), Mat(stone("#efebe2", 0.05, 1.0))]
    return model(local, x, y, z, s, 0, (0, h / 2 + 2, 0), h / 2 + 8, mats, step=0.8)


def jetty(x, y, z, s=1.0, rot=0.0, length=60.0, width=4.0, piles=3.0):
    def local(px, py, pz):
        deck = box(px, py - 1.2, pz, length / 2, 0.25, width / 2)
        pile = cyl(rep_lim(px, piles, -int(length / piles / 2), int(length / piles / 2)), py + 1.0, np.abs(pz) - width / 2 + 0.2,
                   0.18, 2.2)
        return U((deck, 0), (pile, 1))

    return model(local, x, y, z, s, rot, (0, 0, 0), length / 2 + 2, [Mat(stone("#7e6a52", 0.15, 0.4)), Mat("#4a3c2e")],
                 step=0.8)


def quay(x, y, z, length=600.0, depth=60.0, height=3.0, rot=0.0):
    """Concrete wharf apron (top at y + height) with a dark fender line on the water face (+z)."""

    def local(px, py, pz):
        d = box(px, py - height / 2 + 3, pz, length / 2, height / 2 + 3, depth / 2)
        bollard = cyl(rep(px, 24.0), py - height - 0.4, pz - depth / 2 + 1.2, 0.35, 0.4)
        return U((d, 0), (bollard, 1))

    def col(ctx):
        face = ctx.nz > 0.6
        out = hexrgb("#b1aca1") * grain(ctx, 0.08, 0.08)
        lane = (np.abs(np.mod(ctx.px, 24.0) - 12) < 0.15) & (ctx.ny > 0.6)
        out = np.where(lane[:, None], hexrgb("#d8c25a"), out)
        return np.where(face[:, None], hexrgb("#3a3a38") * (1 + 0.3 * (np.mod(ctx.px, 6) < 1.2))[:, None], out)

    return model(local, x, y, z, 1.0, rot, (0, 0, 0), math.hypot(length / 2, depth / 2) + 4, [Mat(col, spec=0.05),
                                                                                             Mat("#c9b23a")], step=0.9)


# --------------------------------------------------------------------------------------------
# Railways and metro
# --------------------------------------------------------------------------------------------

LIVERIES = {
    "icf": dict(body="#2d5b9f", band="#e9dcb4", roof="#8f959a", glass="#2a3440"),
    "lhb": dict(body="#a8392f", band="#cfcfc9", roof="#9aa0a4", glass="#2a3440"),
    "vande": dict(body="#f1f1ee", band="#1e4f9c", roof="#d8dadc", glass="#1f2933"),
    "metro": dict(body="#c9ced3", band="#d0453a", roof="#aeb4b9", glass="#24303c"),
    "freight": dict(body="#6e3b2a", band="#6e3b2a", roof="#6e3b2a", glass="#2a2a2a"),
    "loco": dict(body="#c7472e", band="#f0e6cc", roof="#7d8489", glass="#22303a"),
}


def track(x, y, z, length=600.0, rot=0.0, gauge=1.68, tracks=1, spacing=5.0):
    def local(px, py, pz):
        cz = rep_lim(pz, spacing, -(tracks - 1) / 2, (tracks - 1) / 2) if tracks > 1 else pz
        bed = np.maximum(box(px, py + 0.2, cz, length / 2, 0.5, 2.6), (py - 0.25) + (np.abs(cz) - 1.7) * 0.55)
        rail = box(px, py - 0.4, np.abs(cz) - gauge / 2, length / 2, 0.08, 0.05)
        return U((bed, 0), (rail, 1))

    def ballast(ctx):
        sleeper = (np.abs(np.mod(ctx.px, 0.65) - 0.32) < 0.13) & (np.abs(rep(ctx.pz, spacing) if tracks > 1 else ctx.pz) < 1.35)
        base = hexrgb("#8a8378") * (0.8 + 0.4 * _N.cell_rand(np.floor(ctx.px * 9).astype(np.int64), np.floor(ctx.pz * 9).astype(np.int64)))[:, None]
        return np.where((sleeper & (ctx.ny > 0.7))[:, None], hexrgb("#9d968a"), base)

    return model(local, x, y, z, 1.0, rot, (0, 0, 0), math.hypot(length / 2, tracks * spacing / 2 + 3),
                 [Mat(ballast, spec=0.02), Mat("#b8bcc0", spec=0.9, shine=80, gloss=0.3)], step=0.9)


def train(x, y, z, s=1.0, rot=0.0, cars=8, livery="icf", loco="loco", freight_load="coal", seed=0):
    """A train running along +x; the locomotive or driving car leads at the +x end."""
    car_l, gap = 22.0, 1.2
    pitch = car_l + gap
    n = cars + 1
    lv = LIVERIES[livery]
    lead = LIVERIES[loco] if loco else lv
    is_freight = livery == "freight"
    nose = livery in ("vande", "metro") and not loco

    def local(px, py, pz):
        cx, ix = cells(px, pitch, n)
        front = ix == n - 1
        hh = np.where(is_freight & ~front, 1.6, 2.05)
        body = box(cx, py - 1.25 - hh, pz, car_l / 2, hh, 1.55, r=0.25)
        if nose:
            slope = (cx - car_l / 2 + 4.5) * 0.55 + (py - 4.8) * 0.85
            body = np.where(front, np.maximum(body, slope), body)
        elif loco:
            cab = (cx - car_l / 2 + 2.2) * 0.8 + (py - 5.0) * 0.6
            body = np.where(front, np.maximum(body, cab), body)
        roof_top = np.where(is_freight & ~front, BIG, cyl_x(cx, py - 5.05, pz, 0.9, car_l / 2 - 0.8))
        if is_freight:
            load = box(cx, py - 4.45, pz, car_l / 2 - 0.6, 0.35, 1.35)
            load = np.where(front, BIG, np.maximum(load, -(box(cx, py - 4.6, pz, car_l / 2 - 0.2, 0.6, 1.45))))
        else:
            load = BIG + 0 * px
        bogie = box(np.abs(cx) - car_l * 0.36, py - 0.85, pz, 1.4, 0.4, 1.25)
        wheel = cyl_z(np.abs(np.abs(cx) - car_l * 0.36) - 0.85, py - 0.5, np.abs(pz) - 0.8, 0.48, 0.08)
        d, m = U((body, np.where(front, 1, 0)), (roof_top, 2), (load, 4), (bogie, 3), (wheel, 3))
        bb = box(px, py - 3.0, pz, n * pitch / 2, 3.2, 1.8)
        return guard(d, cx, 0 * cx, pitch / 2, BIG, gap / 2, bound=bb), m

    def livery_col(spec_):
        body, band, glass = hexrgb(spec_["body"]), hexrgb(spec_["band"]), hexrgb(spec_["glass"])

        def color(ctx):
            v = ctx.py
            side = np.abs(ctx.nz) > 0.5
            win_band = (v > 2.9) & (v < 3.9) & side
            cx, ix = cells(ctx.px, pitch, n)
            fu = np.mod(cx + car_l / 2, 2.2) / 2.2
            win = win_band & (np.abs(fu - 0.5) < 0.32) & (np.abs(cx) < car_l / 2 - 2.0)
            door = side & (np.abs(np.abs(cx) - car_l / 2 + 1.2) < 0.55) & (v > 1.4) & (v < 4.1)
            stripe = side & (((v > 2.55) & (v < 2.8)) | ((v > 4.05) & (v < 4.25)))
            out = body * grain(ctx, 0.3, 0.04)
            if is_freight:
                rib = (np.mod(cx, 1.6) < 0.14) & side
                return np.where(rib[:, None], out * 0.75, out)
            out = np.where(stripe[:, None], band, out)
            out = np.where(door[:, None], out * 0.82, out)
            out = np.where(win[:, None], glass * (1 + 0.25 * np.clip(v - 3.4, 0, 1))[:, None], out)
            front_win = (ctx.nx > 0.3) & (v > 3.2) & (v < 4.4)
            out = np.where(front_win[:, None], glass, out)
            ctx.emit_mask = np.where(win, 0.8, 0.0).astype(F32)
            ctx.emit_color = hexrgb("#ffe7b0")
            ctx.gloss_add = np.where(win | front_win, 0.4, 0.0).astype(F32)
            return out

        return color

    loads = {"coal": "#262422", "ore": "#7a4a32", "stone": "#9a958c", "grain": "#c9a860"}
    mats = [Mat(livery_col(lv), spec=0.3, shine=40), Mat(livery_col(lead), spec=0.3, shine=40),
            Mat(lv["roof"], spec=0.4), Mat("#2b2d30", spec=0.2), Mat(stone(loads.get(freight_load, "#262422"), 0.2, 0.3))]
    span = n * pitch / 2
    return model(local, x, y, z, s, rot, (0, 2.5, 0), span + 3, mats, step=0.8)


def catenary(x, y, z, length=600.0, spacing=55.0, rot=0.0, tracks=1, track_spacing=5.0, side=-1):
    """Overhead line equipment: masts with cantilevers and the contact wire."""
    k = int(length / spacing / 2)
    off = side * (tracks * track_spacing / 2 + 1.0)

    def local(px, py, pz):
        mx = rep_lim(px, spacing, -k, k)
        mast = box(mx, py - 3.6, pz - off, 0.18, 3.6, 0.18)
        arm = box(mx, py - 6.6, pz - off * 0.45, 0.06, 0.06, abs(off) * 0.6)
        wires = BIG
        for t in range(tracks):
            tz = (t - (tracks - 1) / 2) * track_spacing
            sag = 0.25 * (1 - (mx / (spacing / 2)) ** 2)
            wires = np.minimum(wires, box(px, py - 6.5, pz - tz, length / 2, 0.014, 0.014))
            wires = np.minimum(wires, box(px, py - 7.3 + sag, pz - tz, length / 2, 0.012, 0.012))
        return U((np.minimum(mast, arm), 0), (wires, 1))

    return model(local, x, y, z, 1.0, rot, (0, 4, 0), length / 2 + 4, [Mat("#8a9096", spec=0.4), Mat("#3c3f43")],
                 step=0.6, shadow=True)


def viaduct(x, y, z, length=500.0, h=14.0, span=30.0, rot=0.0, width=9.5):
    k = int(length / span / 2)

    def local(px, py, pz):
        deck = box(px, py - h - 1.0, pz, length / 2, 1.0, width / 2)
        para = box(px, py - h - 2.3, np.abs(pz) - width / 2 + 0.2, length / 2, 0.45, 0.15)
        mx = rep_lim(px, span, -k, k)
        pier = box(mx, py - h / 2, pz, 1.1, h / 2, 1.4, r=0.5)
        cap = np.maximum(box(mx, py - h + 0.6, pz, 1.6, 0.8, width * 0.42), (py - h + 0.6) * -1.0 + (np.abs(pz) - 1.4) * 0.3 - 0.6)
        return U((deck, 0), (para, 0), (pier, 1), (cap, 1))

    def col(ctx):
        under = ctx.ny < -0.5
        return hexrgb("#c7c2b8") * grain(ctx, 0.15, 0.08) * np.where(under, 0.8, 1.0)[:, None]

    return model(local, x, y, z, 1.0, rot, (0, h / 2, 0), math.hypot(length / 2, h) + 4,
                 [Mat(col, spec=0.05), Mat(stone("#bdb7ac", 0.08, 1.5))], step=0.85)


def platform_canopy(x, y, z, length=180.0, rot=0.0, width=9.0, h=6.5, bays=12.0):
    k = int(length / bays / 2)

    def local(px, py, pz):
        plat = box(px, py - 0.5, pz, length / 2, 0.5, width / 2)
        col = cyl(rep_lim(px, bays, -k, k), py - h / 2, pz, 0.22, h / 2)
        u = rep_lim(px, bays, -k, k)
        roof = np.maximum(box(px, py - h - 0.4, pz, length / 2, 0.7, width / 2 + 1.0),
                          np.abs(py - h - 0.2 - np.abs(pz) * 0.12) - 0.12)
        truss = box(u, py - h + 0.1, pz, 0.12, 0.25, width / 2 + 0.8)
        return U((plat, 0), (col, 1), (roof, 2), (truss, 1))

    def plat_col(ctx):
        edge = (np.abs(ctx.pz) > width / 2 - 0.6) & (ctx.ny > 0.6)
        return np.where(edge[:, None], hexrgb("#d9c44a"), hexrgb("#b9b2a6") * grain(ctx, 0.3, 0.06))

    mats = [Mat(plat_col), Mat("#5f7c8a", spec=0.4), Mat(stripes("#c9cdd0", "#b2b7bb", 1.2), spec=0.4, shine=40)]
    return model(local, x, y, z, 1.0, rot, (0, h / 2, 0), math.hypot(length / 2, width) + 4, mats, step=0.8)


# --------------------------------------------------------------------------------------------
# Aviation
# --------------------------------------------------------------------------------------------


def gear_height(L, kind="airliner"):
    """Height of an ``aircraft`` origin (the fuselage axis) above the ground when it stands on its wheels."""
    return L * (0.048 if kind == "airliner" else 0.045) + 2.4


def aircraft(x, y, z, s=1.0, rot=0.0, L=44.0, livery="#f4f4f2", tail="#d0472f", belly="#c9cdd2", gear=False,
             kind="airliner", bank=0.0, pitch=0.0):
    """Airliner (twin-engine) or ``kind='fighter'`` delta; nose towards +x. ``y`` is the fuselage axis, so a
    parked aircraft goes at ``gear_height(L)``."""
    R = L * (0.048 if kind == "airliner" else 0.045)
    span = L * (0.95 if kind == "airliner" else 0.62)

    def local(px, py, pz):
        if bank:
            py, pz = rotx(py, pz, bank)
        if pitch:
            px, py = rotz(px, py, pitch)
        taper = np.clip((px + L * 0.5) / (L * 0.32), 0.18, 1.0)
        rad = R * np.sqrt(taper)
        fus = np.maximum(length2(py - (1 - taper) * R * 0.7, pz) - rad, np.abs(px) - L * 0.5) * 0.85
        nose = ellipsoid(px - L * 0.42, py, pz, L * 0.1, R * 0.98, R * 0.98)
        fus = smin(fus, nose, R * 0.3)
        az = np.abs(pz)
        if kind == "airliner":
            sweep = az * 0.55
            chord = L * 0.2 * (1 - az / (span / 2) * 0.65)
            wing = np.maximum(np.maximum(np.abs(px + L * 0.02 + sweep - chord * 0.5) - chord * 0.5, az - span / 2),
                              np.abs(py + R * 0.45 - az * 0.07) - 0.28) * 0.8
            hs_sweep = az * 0.6
            hs = np.maximum(np.maximum(np.abs(px + L * 0.43 + hs_sweep) - L * 0.05, az - L * 0.2),
                            np.abs(py - R * 0.4) - 0.16) * 0.8
            fin_x = px + L * 0.42 + (py - R) * 0.7
            fin = np.maximum(np.maximum(np.abs(fin_x) - L * 0.06 * (1 - np.clip((py - R) / (L * 0.2), 0, 0.6)),
                                        np.abs(pz) - 0.25), np.maximum(-(py - R * 0.5), py - R - L * 0.19)) * 0.8
            eng = cyl_x(px - L * 0.08 + az * 0.0, py + R * 1.15, az - span * 0.17, R * 0.5, L * 0.07)
            pylon_ = box(px - L * 0.06, py + R * 0.75, az - span * 0.17, L * 0.05, R * 0.3, 0.2)
            wings = np.minimum(np.minimum(wing, hs), pylon_)
            gear_d = BIG
            if gear:
                gear_d = np.minimum(cyl_z(px - L * 0.02, py + R + 1.7, az - 2.5, 0.7, 0.4),
                                    cyl_z(px - L * 0.38, py + R + 1.7, pz, 0.45, 0.3))
                gear_d = np.minimum(gear_d, box(px - L * 0.02, py + R + 0.9, az - 2.5, 0.15, 0.9, 0.15))
            return U((fus, 0), (wings, 1), (fin, 2), (eng, 3), (gear_d, 4))
        delta = np.maximum(np.maximum(az - (L * 0.18 - px) * 0.75, px - L * 0.18), -(px + L * 0.4))
        wing = np.maximum(np.maximum(delta, az - span / 2), np.abs(py) - 0.18) * 0.75
        fin_x = px + L * 0.33 + (py - R) * 0.9
        fin = np.maximum(np.maximum(np.abs(fin_x) - L * 0.07, np.abs(pz) - 0.18),
                         np.maximum(-(py - R * 0.3), py - R - L * 0.13)) * 0.8
        canopy = ellipsoid(px - L * 0.25, py - R * 0.75, pz, L * 0.08, R * 0.6, R * 0.55)
        return U((fus, 0), (wing, 1), (fin, 2), (canopy, 3), (BIG + 0 * px, 4))

    def skin(base_hex):
        base = hexrgb(base_hex)
        bel = hexrgb(belly)

        def color(ctx):
            win = (np.abs(ctx.py - R * 0.25) < R * 0.09) & (np.mod(ctx.px, 0.9) < 0.38) & (np.abs(ctx.px) < L * 0.36) \
                & (np.abs(ctx.nz) > 0.4) & (kind == "airliner")
            out = np.where((ctx.py < -R * 0.35)[:, None], bel, base)
            cock = (ctx.px > L * 0.4) & (ctx.py > R * 0.15) & (ctx.py < R * 0.6) & (np.abs(ctx.nz) > 0.2) & (kind == "airliner")
            out = np.where((win | cock)[:, None], hexrgb("#2d3640"), out)
            return out

        return color

    if kind == "fighter":
        mats = [Mat(skin(livery), spec=0.35, shine=40), Mat(livery, spec=0.3), Mat(tail, spec=0.3),
                Mat("#3d4a55", spec=0.9, shine=90, gloss=0.6), Mat("#222222")]
    else:
        mats = [Mat(skin(livery), spec=0.45, shine=50, gloss=0.08), Mat(belly, spec=0.4, shine=40), Mat(tail, spec=0.3),
                Mat("#b5bac0", spec=0.6, shine=50), Mat("#2a2c2e")]
    return model(local, x, y, z, s, rot, (0, 0, 0), max(L, span) * 0.6 + 2, mats, step=0.7)


def control_tower(x, y, z, s=1.0, h=52.0):
    def local(px, py, pz):
        shaft = cone(px, py - h / 2, pz, 3.6, 2.6, h / 2)
        flare = cone(px, py - h - 0.8, pz, 3.0, 6.2, 0.8)
        cab = cone(px, py - h - 3.4, pz, 5.6, 6.4, 1.8)
        roof = cyl(px, py - h - 5.6, pz, 6.6, 0.4)
        mast = cyl(px, py - h - 9.0, pz, 0.15, 3.0)
        base = box(px, py - 3.5, pz + 6, 12.0, 3.5, 8.0)
        return U((shaft, 0), (flare, 0), (cab, 1), (roof, 0), (mast, 2), (base, 3))

    mats = [Mat(stone("#e6e2da", 0.04, 2.0), spec=0.1), Mat("#3c5266", spec=0.9, shine=90, gloss=0.6, emit="#6a8aa0"),
            Mat("#c03a2a"), Mat(windows("#d9d5cc", glass="#4c6175", sx=3.0, sy=3.5, wx=0.8, wy=0.5))]
    return model(local, x, y, z, s, 0, (0, h / 2 + 3, 3), h / 2 + 14, mats, step=0.8)


def terminal(x, y, z, length=360.0, depth=60.0, h=22.0, rot=0.0):
    """Airport terminal: glass curtain wall under a long, gently waving roof."""

    def local(px, py, pz):
        body = box(px, py - h * 0.42, pz, length / 2, h * 0.42, depth / 2)
        wave = np.sin(px / length * PI * 3) * 1.6
        roof = np.maximum(box(px, py - h - wave * 0, pz, length / 2 + 6, 3.0, depth / 2 + 10),
                          np.abs(py - h + 2.0 - wave - (pz / depth) * 3.0) - 0.7)
        jet = box(rep_lim(px, 60.0, -int(length / 120), int(length / 120)), py - 5.5, pz + depth / 2 + 14, 1.6, 1.4, 14)
        return U((body, 0), (roof, 1), (jet, 2))

    mats = [Mat(windows("#cfd4d8", glass="#577290", sx=3.0, sy=h * 0.84, wx=0.94, wy=0.9, y0=-h * 0.42 * 0.0,
                        lit_frac=0.9, pane_var=0.06), spec=0.6, shine=60, gloss=0.35),
            Mat(stripes("#e8e9ea", "#d2d5d8", 4.0), spec=0.4), Mat("#c9cdd1", spec=0.3)]
    return model(local, x, y, z, 1.0, rot, (0, h / 2, 10), math.hypot(length / 2 + 8, depth / 2 + 30) + 4, mats,
                 step=0.85)



# --------------------------------------------------------------------------------------------
# Roads, bridges and space
# --------------------------------------------------------------------------------------------

CAR_COLORS = ("#f2f2ef", "#c9ccd0", "#2f3135", "#9b2b2a", "#2f4f86", "#d7d1c4", "#6b6f74", "#b8862f")
TRUCK_COLORS = ("#d9802f", "#e0b13a", "#2f6aa8", "#b8382e", "#3f7d4a", "#e6e2d6")


def traffic(x, y, z, length=300.0, lanes=2, lane_w=3.6, spacing=16.0, rot=0.0, seed=0, trucks=0.35, density=0.75,
            buses=0.1):
    n = int(length / spacing)

    def local(px, py, pz):
        cx, ix = cells(px, spacing, n)
        cz, iz = cells(pz, lane_w, lanes)
        r0, r1 = h01(ix, iz, 0, seed), h01(ix, iz, 1, seed)
        kind = np.where(r0 < trucks, 2, np.where(r0 < trucks + buses, 1, 0))
        lx = cx - (r1 - 0.5) * (spacing - 12.5) * 0.8
        car = np.minimum(box(lx, py - 0.72, cz, 2.25, 0.42, 0.9, r=0.25), box(lx + 0.25, py - 1.3, cz, 1.25, 0.34, 0.8, r=0.25))
        bus = box(lx, py - 1.75, cz, 5.6, 1.35, 1.25, r=0.3)
        cab = box(lx + 4.6, py - 1.6, cz, 1.2, 1.2, 1.2, r=0.15)
        cargo = box(lx - 1.2, py - 2.1, cz, 4.4, 1.6, 1.25, r=0.05)
        truck = np.minimum(cab, cargo)
        body = np.where(kind == 2, truck, np.where(kind == 1, bus, car))
        wl = np.where(kind == 0, 1.45, 4.0)
        wheel = cyl_z(np.abs(lx) - wl, py - 0.4, np.abs(cz) - 0.85, 0.4, 0.15)
        empty = h01(ix, iz, 2, seed + 1) > density
        d, m = U((body, np.where(kind == 2, np.where(np.abs(lx - 4.6) < 1.3, 1, 2), np.where(kind == 1, 3, 0))), (wheel, 4))
        return guard(d, cx, cz, spacing / 2, lane_w / 2, 0.3, empty, grid_bound(px, py, pz, n * spacing / 2, 4.0, lanes * lane_w / 2)), m

    def car_col(ctx):
        cx, ix = cells(ctx.px, spacing, n)
        cz, iz = cells(ctx.pz, lane_w, lanes)
        base = pick(CAR_COLORS, h01(ix, iz, 2, seed + 7))
        glass = (ctx.py > 1.05) & (np.abs(ctx.ny) < 0.6)
        lamp = (np.abs(ctx.nx) > 0.7) & (ctx.py < 0.95) & (ctx.py > 0.6) & (np.abs(cz) > 0.45)
        ctx.emit_mask = np.where(lamp, 1.6, 0.0).astype(F32)
        ctx.emit_color = np.where((ctx.nx > 0)[:, None], hexrgb("#fff1c8"), hexrgb("#ff3a2a"))
        ctx.gloss_add = np.where(glass, 0.3, 0.15).astype(F32)
        return np.where(glass[:, None], hexrgb("#2b333c"), base)

    def truck_col(ctx):
        cx, ix = cells(ctx.px, spacing, n)
        cz, iz = cells(ctx.pz, lane_w, lanes)
        base = pick(TRUCK_COLORS, h01(ix, iz, 0, seed + 3))
        return base * grain(ctx, 0.8, 0.08)

    def cab_col(ctx):
        glass = (ctx.py > 1.9) & (ctx.nx > 0.5)
        return np.where(glass[:, None], hexrgb("#27303a"), hexrgb("#e9e4d8"))

    def bus_col(ctx):
        win = (ctx.py > 1.6) & (ctx.py < 2.6) & (np.abs(ctx.ny) < 0.5)
        ctx.emit_mask = np.where(win, 0.7, 0.0).astype(F32)
        ctx.emit_color = hexrgb("#ffe3a8")
        return np.where(win[:, None], hexrgb("#2b333c"), hexrgb("#c9413a"))

    mats = [Mat(car_col, spec=0.6, shine=60, gloss=0.15), Mat(cab_col, spec=0.3), Mat(truck_col, spec=0.15),
            Mat(bus_col, spec=0.4), RUBBER]
    return model(local, x, y, z, 1.0, rot, (0, 1.5, 0), math.hypot(length / 2, lanes * lane_w) + 4, mats, step=0.8)


def cable_bridge(x, y, z, rot=0.0, length=900.0, deck_h=22.0, pylon_h=120.0, pylons=(-180.0, 180.0), cables=11,
                 width=22.0):
    """Cable-stayed bridge (inverted-Y pylons, a central fan of stays each side of every pylon)."""

    def local(px, py, pz):
        deck = box(px, py - deck_h, pz, length / 2, 1.3, width / 2)
        rail = box(px, py - deck_h - 1.8, np.abs(pz) - width / 2 + 0.3, length / 2, 0.5, 0.15)
        piers = box(rep_lim(px, 60.0, -int(length / 120), int(length / 120)), py - deck_h / 2, pz, 1.5, deck_h / 2, 4.0, r=0.6)
        py_d = BIG
        cab = BIG
        for x0 in pylons:
            legs = capsule(px, py, np.abs(pz), (x0, 0.0, width / 2 + 3), (x0, pylon_h * 0.55, 0.0), 1.6)
            top = box(px - x0, py - pylon_h * 0.78, pz, 2.0, pylon_h * 0.22, 1.6)
            py_d = np.minimum(py_d, np.minimum(legs, top))

            def stays(qx, qy, qz, x0=x0):
                d = np.full(qx.shape, BIG, F32)
                for k in range(1, cables + 1):
                    a_y = pylon_h * (0.64 + 0.32 * k / cables)
                    for sgn in (-1, 1):
                        d = np.minimum(d, capsule(qx, qy, qz, (x0, a_y, 0.0), (x0 + sgn * k * 14.0, deck_h + 1.3, 0.0), 0.22))
                return d

            bnd = box(px - x0, py - (pylon_h + deck_h) / 2, pz, cables * 14.0 + 2, (pylon_h - deck_h) / 2 + 2, 1.5)
            cab = np.minimum(cab, lazy(bnd, stays, px, py, pz))
        return U((deck, 0), (rail, 2), (piers, 0), (py_d, 1), (cab, 2))

    def deck_col(ctx):
        lamp = (ctx.ny > 0.6) & (np.abs(np.mod(ctx.px, 30.0) - 15) < 0.3) & (np.abs(np.abs(ctx.pz) - width / 2 + 1.5) < 0.3)
        ctx.emit_mask = np.where(lamp, 2.0, 0.0).astype(F32)
        ctx.emit_color = hexrgb("#ffd890")
        return hexrgb("#bdb6aa") * grain(ctx, 0.1, 0.06) * np.where(ctx.ny < -0.5, 0.75, 1.0)[:, None]

    mats = [Mat(deck_col, spec=0.05), Mat(stone("#d9d4ca", 0.05, 3.0), spec=0.1), Mat("#e8e8e4", spec=0.5, shine=50)]
    return model(local, x, y, z, 1.0, rot, (0, pylon_h / 2, 0), math.hypot(length / 2, pylon_h / 2) + 6, mats,
                 step=0.75)


def rocket(x, y, z, s=1.0, tower=True, flame=False, kind="pslv"):
    """Launch vehicle on its pad with an umbilical tower; ``flame`` adds the exhaust plume core."""
    core_r, core_h = (1.4, 44.0) if kind == "pslv" else (1.7, 49.0)
    fair_r = 1.7 if kind == "pslv" else 2.1

    def local(px, py, pz):
        core = cyl(px, py - core_h / 2, pz, core_r, core_h / 2)
        fair = cyl(px, py - core_h - 4.5, pz, fair_r, 4.5)
        nose = cone(px, py - core_h - 11.5, pz, fair_r, 0.25, 2.5)
        neck = cone(px, py - core_h + 0.6, pz, core_r, fair_r, 0.6)
        bx, bz = rep_angle(px, pz, 6)
        boost = np.minimum(cyl(bx - core_r - 0.55, py - 7.5, bz, 0.5, 7.5), cone(bx - core_r - 0.55, py - 15.8, bz, 0.5, 0.1, 0.8))
        if kind != "pslv":
            bx, bz = rep_angle(px, pz, 4)
            boost = np.minimum(cyl(bx - core_r - 1.0, py - 10, bz, 1.0, 10), cone(bx - core_r - 1.0, py - 21.5, bz, 1.0, 0.2, 1.5))
        pad = box(px, py + 1.5, pz, 9, 1.5, 9)
        d, m = U((np.minimum(core, neck), 0), (np.minimum(fair, nose), 1), (boost, 2), (pad, 3))
        if tower:
            tx = px + 11.0
            frame = box(tx, py - 32, pz, 4.5, 32, 4.5)
            hollow = np.maximum(box(tx, py - 32, pz, 4.0, 33, 4.0),
                                -np.minimum(np.abs(rep(py, 6.0)) - 0.35, np.minimum(np.abs(tx) - 3.6, np.abs(pz) - 3.6)))
            lattice = np.maximum(frame, -hollow)
            win = np.minimum(np.abs(rep(tx + py * 0.0, 9.0)) - 0.25, np.abs(rep(py + np.abs(pz), 6.0)) - 0.25)
            lattice = np.maximum(lattice, -(np.maximum(-win, box(tx, py - 32, pz, 4.2, 31.5, 4.6))))
            arms = box(px + 5.5, py - rep_lim(py, 12.0, 1, 4) * 0 - 30, pz, 4.5, 0.6, 1.2)
            arms = np.minimum(arms, box(px + 5.5, py - 42, pz, 4.5, 0.6, 1.2))
            d, m = U((d, m), (lattice, 4), (arms, 4))
        if flame:
            fl = ellipsoid(px, py + 5, pz, core_r * 2.0, 8.0, core_r * 2.0)
            d, m = U((d, m), (fl, 5))
        return d, m

    def body(ctx):
        band = np.mod(ctx.py, 11.0) < 0.6
        out = hexrgb("#f2efe8") * grain(ctx, 0.2, 0.03)
        flag = (ctx.py > 30) & (ctx.py < 33) & (ctx.nz < -0.5)
        out = np.where(band[:, None], hexrgb("#3a3a3a"), out)
        return np.where(flag[:, None], hexrgb("#e07a2a"), out)

    mats = [Mat(body, spec=0.3, shine=40), Mat("#f6f4ee", spec=0.35), Mat(_banded("#d8cba8", "#efe8d8", 5.0), spec=0.2),
            CONCRETE_DARK, Mat("#c8462d", spec=0.2), Mat("#fff1c0", emit="#ffc060")]
    return model(local, x, y, z, s, 0, (4, 30, 0), 45, mats, step=0.7)


# --------------------------------------------------------------------------------------------
# Sport
# --------------------------------------------------------------------------------------------

CROWD = ("#1f5fbf", "#2a6fd6", "#f08a24", "#f2f2ee", "#e3c13a", "#d23c3c", "#2f8f4e", "#1a1a1a", "#9a5ad0",
         "#1f5fbf", "#1f5fbf")


def stadium(x, y, z, a=95.0, b=80.0, depth=42.0, height=30.0, roof=True, lights=4, crowd=0.9, seed=0, rot=0.0,
            seat="#2a62b8", gap=0.0, light_h=58.0):
    """Elliptical bowl of raked stands with a crowd, a roof ring and floodlight masts."""
    k = height / depth

    def local(px, py, pz):
        r = length2(px / a, pz / b)
        rr = (r - 1) * min(a, b)
        stand = np.maximum(np.maximum((py - rr * k) / math.hypot(1, k), -py), np.maximum(-rr, rr - depth))
        if gap:
            stand = np.maximum(stand, -(np.abs(px) * 0 + gap - np.abs(np.arctan2(pz / b, px / a) + PI / 2) * min(a, b)))
        back = np.maximum(np.abs(rr - depth - 0.6) - 0.6, np.maximum(-py, py - height - 2))
        d, m = U((stand, 0), (back, 1))
        if roof:
            ring = np.maximum(np.abs(py - height - 7.5 + (rr - depth) * 0.08) - 0.6, np.maximum(rr - depth - 1.5, -(rr - depth * 0.42)))
            cx_, cz_ = rep_angle(px / a, pz / b, 28)
            posts = np.maximum(np.abs(rr - depth - 0.8) - 0.5, np.maximum(np.abs(cz_) * min(a, b) - 0.5, py - height - 8))
            d, m = U((d, m), (ring, 2), (posts, 1))
        if lights:
            lx, lz = np.abs(px) - (a + depth * 0.6) * 0.78, np.abs(pz) - (b + depth * 0.6) * 0.78
            mast = cyl(lx, py - light_h / 2, lz, 0.9, light_h / 2)
            head = box(lx + 1.2, py - light_h - 2.5, lz + 1.2, 3.6, 2.5, 0.6)
            d, m = U((d, m), (mast, 1), (head, 3))
        return d, m

    seatc = hexrgb(seat)

    def stands(ctx):
        r = length2(ctx.px / a, ctx.pz / b)
        rr = (r - 1) * min(a, b)
        ang = np.arctan2(ctx.pz / b, ctx.px / a) * min(a, b)
        row = np.floor(rr / 0.85).astype(np.int64)
        col = np.floor(ang / 0.55).astype(np.int64)
        full = _N.cell_rand(col + 77, row + seed * 13) < crowd
        person = pick(CROWD, _N.cell_rand(col * 3 + 5, row + 11, 1)) * (0.75 + 0.4 * _N.cell_rand(col, row, 2))[:, None]
        step = np.mod(rr, 0.85) < 0.12
        out = np.where(full[:, None], person, seatc * (0.9 + 0.1 * _N.cell_rand(col, row, 2))[:, None])
        out = np.where(step[:, None], hexrgb("#9c9a94"), out)
        aisle = np.abs(np.mod(ang, 22.0) - 11.0) < 0.6
        return np.where(aisle[:, None], hexrgb("#b5b0a6"), out)

    mats = [Mat(stands, spec=0.05), CONCRETE, Mat("#f0f0ec", spec=0.3, shine=40, wrap=0.2),
            Mat("#fffbe8", emit="#fff4cc")]
    R = math.hypot(a, b) / 1.414 + depth + 10
    return model(local, x, y, z, 1.0, rot, (0, height / 2, 0), math.hypot(max(a, b) + depth + 12, light_h / 2 + 6), mats,
                 step=0.7)


def goalposts(x, y, z, rot=0.0, kind="football", spacing=100.0):
    """A pair of goals at x = +-spacing/2 (football or hockey); nets read as a pale frame."""
    w, hgt = (3.66, 2.44) if kind == "football" else (1.83, 2.14)
    if kind == "hockey":
        w, hgt = 1.83, 2.14

    def local(px, py, pz):
        gx = np.abs(px) - spacing / 2
        posts = cyl(gx, py - hgt / 2, np.abs(pz) - w, 0.07, hgt / 2)
        bar = cyl_z(gx, py - hgt, pz, 0.07, w)
        net = np.maximum(np.abs(gx - 1.0) - 0.02, np.maximum(np.abs(pz) - w, np.abs(py - hgt / 2) - hgt / 2))
        return U((np.minimum(posts, bar), 0), (net, 1))

    def netc(ctx):
        m = (np.mod(ctx.py * 6, 1) < 0.25) | (np.mod(ctx.pz * 6, 1) < 0.25)
        return np.where(m[:, None], hexrgb("#e8e8e4"), hexrgb("#7a8a6a"))

    return model(local, x, y, z, 1.0, rot, (0, 1.2, 0), spacing / 2 + 5, [PAINT_WHITE, Mat(netc, wrap=0.3)], step=0.8)


def ball(x, y, z, r=0.11, kind="football"):
    def local(px, py, pz):
        return sphere(px, py - r, pz, r), np.zeros(px.shape, np.int16)

    def col(ctx):
        if kind == "cricket":
            seam = np.abs(ctx.px) < r * 0.08
            return np.where(seam[:, None], hexrgb("#f1e9d8"), hexrgb("#a3221e"))
        if kind == "hockey":
            return np.broadcast_to(hexrgb("#f4f2ea"), (len(ctx.px), 3)).copy()
        d, iden = _N.worley(ctx.px / (r * 0.7) + ctx.py / (r * 1.3), ctx.pz / (r * 0.7) - ctx.py / (r * 1.7), 0.5)
        return np.where((iden < 0.28)[:, None], hexrgb("#1d1d1f"), hexrgb("#f5f5f2"))

    return model(local, x, y, z, 1.0, 0, (0, r, 0), r * 1.3, [Mat(col, spec=0.5, shine=50)], step=0.9)


def trophy(x, y, z, s=1.0, cup="#e0b04a", base="#2b2420"):
    """A two-handled cup on a plinth (local units are metres at s=1; scale up for a hero shot)."""

    def local(px, py, pz):
        plinth = box(px, py - 0.09, pz, 0.21, 0.09, 0.21, r=0.015)
        foot = cone(px, py - 0.22, pz, 0.15, 0.1, 0.04)
        stem = cone(px, py - 0.39, pz, 0.06, 0.035, 0.13)
        knot = torus(px, py - 0.42, pz, 0.045, 0.02)
        bowl = np.maximum(np.abs(ellipsoid(px, py - 0.72, pz, 0.22, 0.25, 0.22)) - 0.012, py - 0.86)
        lip = torus(px, py - 0.86, pz, 0.172, 0.014)
        hx = np.abs(px) - 0.23
        handle = length2(length2(hx, py - 0.75) - 0.085, pz) - 0.017
        handle = np.maximum(handle, -hx + 0.0)
        lid = np.minimum(np.maximum(ellipsoid(px, py - 0.87, pz, 0.15, 0.06, 0.15), -(py - 0.87)),
                         sphere(px, py - 0.96, pz, 0.03))
        gold = np.minimum(np.minimum(np.minimum(foot, stem), np.minimum(knot, bowl)), np.minimum(np.minimum(lip, handle), lid))
        return U((plinth, 1), (gold, 0))

    mats = [Mat(stone(cup, 0.03, 0.2), spec=1.3, shine=90, gloss=0.55), Mat(base, spec=0.5, shine=60, gloss=0.2)]
    return model(local, x, y, z, s, 0, (0, 0.5, 0), 0.6, mats, step=0.7)


def _lathe(px, py, pz, prof):
    """Revolve a piecewise-conical profile [(y, r), ...] about the y axis."""
    r = length2(px, pz)
    d = BIG
    for (y0, r0), (y1, r1) in zip(prof[:-1], prof[1:]):
        hh = (y1 - y0) / 2
        d = np.minimum(d, cone(px, py - (y0 + hh), pz, r0, r1, hh))
    return d


def chess_set(x, y, z, s=1.0, rot=0.0, board=True):
    """Board with a mid-game position. Squares are 1 unit; scale ``s`` sets their size in metres."""
    pieces = [("K", 4, 0, 0), ("Q", 3, 2, 0), ("R", 0, 0, 0), ("R", 5, 0, 0), ("B", 2, 3, 0), ("N", 5, 2, 0),
              ("P", 0, 1, 0), ("P", 1, 1, 0), ("P", 3, 3, 0), ("P", 4, 3, 0), ("P", 6, 1, 0), ("P", 7, 2, 0),
              ("K", 6, 7, 1), ("Q", 2, 5, 1), ("R", 0, 7, 1), ("R", 4, 7, 1), ("B", 5, 5, 1), ("N", 2, 6, 1),
              ("P", 0, 6, 1), ("P", 1, 5, 1), ("P", 4, 4, 1), ("P", 5, 6, 1), ("P", 6, 6, 1), ("P", 7, 5, 1)]
    prof = {
        "P": [(0, 0.3), (0.12, 0.3), (0.16, 0.2), (0.5, 0.11), (0.56, 0.17)],
        "R": [(0, 0.34), (0.14, 0.34), (0.2, 0.24), (0.7, 0.22), (0.78, 0.29), (0.95, 0.29)],
        "B": [(0, 0.32), (0.14, 0.32), (0.2, 0.2), (0.75, 0.1), (0.8, 0.17), (0.84, 0.1)],
        "N": [(0, 0.33), (0.14, 0.33), (0.2, 0.24), (0.45, 0.2)],
        "Q": [(0, 0.35), (0.14, 0.35), (0.2, 0.24), (0.95, 0.12), (1.02, 0.22), (1.1, 0.16)],
        "K": [(0, 0.36), (0.14, 0.36), (0.2, 0.25), (1.05, 0.13), (1.12, 0.22), (1.2, 0.18)],
    }

    def piece(kind, qx, qy, qz):
        d = _lathe(qx, qy, qz, prof[kind])
        if kind == "P":
            d = np.minimum(d, sphere(qx, qy - 0.68, qz, 0.15))
        elif kind == "R":
            cx, cz = rep_angle(qx, qz, 6)
            d = np.maximum(d, -box(cx - 0.29, qy - 0.95, cz, 0.12, 0.1, 0.06))
        elif kind == "B":
            d = np.minimum(d, ellipsoid(qx, qy - 0.95, qz, 0.13, 0.19, 0.13))
            d = np.minimum(d, sphere(qx, qy - 1.17, qz, 0.045))
        elif kind == "N":
            head = capsule(qx, qy, qz, (0.0, 0.45, 0.0), (-0.12, 0.92, 0.0), 0.15)
            snout = capsule(qx, qy, qz, (-0.12, 0.9, 0.0), (-0.38, 0.72, 0.0), 0.1)
            d = np.minimum(d, smin(head, snout, 0.06))
        elif kind == "Q":
            d = np.minimum(d, sphere(qx, qy - 1.2, qz, 0.07))
        elif kind == "K":
            d = np.minimum(d, np.minimum(box(qx, qy - 1.35, qz, 0.035, 0.13, 0.035), box(qx, qy - 1.38, qz, 0.1, 0.035, 0.035)))
        return d

    def local(px, py, pz):
        d_b = box(px, py + 0.06, pz, 4.3, 0.06, 4.3) if board else BIG + 0 * px
        dw = BIG + 0 * px
        dk = BIG + 0 * px
        for kind, fx, fz, side in pieces:
            cx, cz = fx - 3.5, fz - 3.5
            bnd = box(px - cx, py - 0.75, pz - cz, 0.45, 0.8, 0.45)
            dd = lazy(bnd, lambda a, b, c, kind=kind, cx=cx, cz=cz: piece(kind, a - cx, b, c - cz), px, py, pz)
            if side:
                dk = np.minimum(dk, dd)
            else:
                dw = np.minimum(dw, dd)
        return U((d_b, 0), (dw, 1), (dk, 2))

    def board_col(ctx):
        sq = (np.floor(ctx.px + 4) + np.floor(ctx.pz + 4)) % 2 == 0
        border = (np.abs(ctx.px) > 4.0) | (np.abs(ctx.pz) > 4.0)
        out = np.where(sq[:, None], hexrgb("#5b3d2a"), hexrgb("#e8dcc2")) * grain(ctx, 3.0, 0.05)
        return np.where(border[:, None], hexrgb("#3e2a1d"), out)

    mats = [Mat(board_col, spec=0.35, shine=40, gloss=0.08), Mat(stone("#efe6d2", 0.04, 0.5), spec=0.5, shine=60),
            Mat(stone("#2b2522", 0.06, 0.5), spec=0.7, shine=70, gloss=0.15)]
    return model(local, x, y, z, s, rot, (0, 0.6, 0), 6.3, mats, step=0.75)


def archery_targets(x, y, z, n=5, spacing=4.0, rot=0.0, r=0.62):
    k = n // 2

    def local(px, py, pz):
        cx = rep_lim(px, spacing, -k, n - 1 - k)
        fy, fz = rotx(py - 1.3, pz, 0.22)
        face = cyl_z(cx, fy, fz, r, 0.12)
        legs = np.minimum(capsule(cx, py, pz, (-0.5, 0, -0.3), (0, 2.0, 0.2), 0.04),
                          capsule(cx, py, pz, (0.5, 0, -0.3), (0, 2.0, 0.2), 0.04))
        legs = np.minimum(legs, capsule(cx, py, pz, (0, 0, 0.9), (0, 1.9, 0.25), 0.04))
        return U((face, 0), (legs, 1))

    def rings(ctx):
        cx = rep_lim(ctx.px, spacing, -k, n - 1 - k)
        fy, fz = rotx(ctx.py - 1.3, ctx.pz, 0.22)
        rr = length2(cx, fy) / r
        cols = np.stack([hexrgb(c) for c in ("#f2d23a", "#f2d23a", "#d8372c", "#d8372c", "#2f78c8", "#2f78c8",
                                              "#1d1d1f", "#1d1d1f", "#f2f0ea", "#f2f0ea")])
        idx = np.clip((rr * 10).astype(int), 0, 9)
        out = cols[idx]
        edge = (np.abs(ctx.nz) < 0.6)
        return np.where(edge[:, None], hexrgb("#c9b48a"), out)

    return model(local, x, y, z, 1.0, rot, (0, 1.2, 0), n * spacing / 2 + 2, [Mat(rings, spec=0.05), Mat("#6b4f33")],
                 step=0.8)


def net_court(x, y, z, rot=0.0, width=10.97, h=1.07):
    def local(px, py, pz):
        net = box(px, py - h / 2, pz, 0.02, h / 2, width / 2 + 0.9)
        posts = cyl(px, py - h / 2 - 0.03, np.abs(pz) - width / 2 - 0.9, 0.05, h / 2 + 0.03)
        tape = box(px, py - h, pz, 0.04, 0.04, width / 2 + 0.9)
        return U((net, 0), (posts, 1), (tape, 1))

    def mesh(ctx):
        m = (np.mod(ctx.py * 12, 1) < 0.2) | (np.mod(ctx.pz * 12, 1) < 0.2)
        return np.where(m[:, None], hexrgb("#e4e4de"), hexrgb("#2a2c2e"))

    return model(local, x, y, z, 1.0, rot, (0, 0.6, 0), width / 2 + 2, [Mat(mesh), PAINT_WHITE], step=0.8)
