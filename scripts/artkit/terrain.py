"""Heightfield terrain: column-marched visibility, then exact per-pixel shading.

A ``Terrain`` supplies ``height(x, z, e)`` (ground height in world units at footprint ``e``), an optional
``canopy(x, z, e)`` returning (extra height, forest weight, tree id), a ``material(ctx)`` returning albedo,
and an optional ``water_level``. World axes: x right, y up, z forward from the camera.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from .core import F32, H, W, hexrgb, lerp, smoothstep


class Terrain:
    def __init__(self, height, material, canopy=None, water_level=None, z_far=14000.0, z_near=1.5, samples=900,
                 shadow_soft=0.06):
        self.height = height
        self.material = material
        self.canopy = canopy
        self.water_level = water_level
        self.z_far = z_far
        self.z_near = z_near
        self.samples = samples
        self.shadow_soft = shadow_soft

    def surface(self, x, z, e, ground=None):
        g = self.height(x, z, e) if ground is None else ground
        s = g
        if self.canopy is not None:
            extra = self.canopy(x, z, e, g)[0]
            s = g + extra
        if self.water_level is not None:
            s = np.maximum(s, self.water_level)
        return s


class Table(SimpleNamespace):
    """Surface heights sampled along every screen column at geometric depths (used for shadows)."""

    def lookup(self, qx, qz):
        zrel = qz - self.cam[2]
        ok = zrel > self.zs[0]
        zr = np.maximum(zrel, self.zs[0])
        k = np.log(zr / self.zs[0]) * self.kscale
        c = (qx - self.cam[0]) / zr * self.f + W / 2 - 0.5
        inside = (c >= 0) & (c <= W - 1) & (k <= self.D - 1)
        k = np.clip(k, 0, self.D - 1.001)
        c = np.clip(c, 0, W - 1.001)
        k0 = k.astype(int)
        c0 = c.astype(int)
        fk = k - k0
        fc = c - c0
        Hs = self.Hs
        top = Hs[k0, c0] * (1 - fc) + Hs[k0, c0 + 1] * fc
        bot = Hs[k0 + 1, c0] * (1 - fc) + Hs[k0 + 1, c0 + 1] * fc
        h = top * (1 - fk) + bot * fk
        return np.where(ok & inside, h, -1e9)


def visibility(sc, T: Terrain, cam, rows, mirror_start=None):
    """For each pixel in ``rows`` find the forward distance to the terrain (inf where the ray misses).

    For the mirrored reflection camera, ``mirror_start`` gives per column the distance of the nearest
    water; terrain nearer than that, or under the water, cannot appear in the reflection.
    """
    D = T.samples
    zs = (T.z_near * (T.z_far / T.z_near) ** (np.arange(D, dtype=F32) / (D - 1))).astype(F32)
    cols = ((np.arange(W, dtype=F32) + 0.5) - W / 2) / sc.f
    Hs = np.empty((D, W), F32)
    for c0 in range(0, D, 50):
        zc = zs[c0:c0 + 50]
        X = cols[None, :] * zc[:, None] + cam[0]
        Z = np.broadcast_to(zc[:, None] + cam[2], X.shape).copy()
        e = float(zc[0] / sc.f) * 1.5
        hs = T.surface(X, Z, e)
        if mirror_start is not None:
            hs = np.where((hs <= T.water_level + 1e-3) | (zc[:, None] < mirror_start[None, :]), -1e5, hs)
        Hs[c0:c0 + 50] = hs
    Y = sc.hz - (Hs - cam[1]) / zs[:, None] * sc.f
    Ymin = np.minimum.accumulate(Y, axis=0)
    targets = np.asarray(rows, F32) + 0.5
    out = np.full((len(rows), W), np.inf, F32)
    for c in range(W):
        col = -Ymin[:, c]
        k = np.searchsorted(col, -targets, side="left")
        hit = k < D
        if not hit.any():
            continue
        kk = np.clip(k, 1, D - 1)
        yp = Ymin[kk - 1, c]
        yk = Ymin[kk, c]
        t = np.clip((yp - targets) / np.maximum(yp - yk, 1e-4), 0, 1)
        zh = zs[kk - 1] + t * (zs[kk] - zs[kk - 1])
        zh = np.where(k == 0, zs[0], zh)
        out[:, c] = np.where(hit, zh, np.inf)
    table = Table(zs=zs, Hs=Hs, D=D, cam=np.asarray(cam, F32), f=sc.f, kscale=(D - 1) / np.log(T.z_far / T.z_near))
    return out, table


def shade(sc, T: Terrain, vis, cam, rows, reflection=False, chunks=10):
    """Shade visible terrain. Pixels are processed nearest first in chunks so far ones use fewer octaves."""
    zmap, table = vis
    rows = np.asarray(rows)
    hit = np.isfinite(zmap)
    ri, ci = np.nonzero(hit)
    order = np.argsort(zmap[ri, ci], kind="stable")
    ri, ci = ri[order], ci[order]
    N = len(ri)
    col = np.zeros((N, 3), F32)
    fields = {k: np.zeros(N, F32) for k in ("x", "z", "h", "dist", "dx", "dy", "nx", "ny", "nz", "shadow")}
    water = np.zeros(N, bool)
    emit_all = None
    bounds = np.linspace(0, N, chunks + 1).astype(int)
    for a, b in zip(bounds[:-1], bounds[1:]):
        if b <= a:
            continue
        r_, c_ = ri[a:b], ci[a:b]
        res = _shade_chunk(sc, T, table, zmap[r_, c_], r_, c_, rows, cam, reflection)
        col[a:b] = res["col"]
        for k in fields:
            fields[k][a:b] = res[k]
        water[a:b] = res["water"]
        if res["emit"] is not None:
            if emit_all is None:
                emit_all = np.zeros((N, 3), F32)
            emit_all[a:b] = res["emit"]
    info = SimpleNamespace(ri=ri, ci=ci, water=water, emit=emit_all, **fields)
    return col, info


def _shade_chunk(sc, T, table, zf, ri, ci, rows, cam, reflection):
    dx = ((ci + 0.5) - W / 2) / sc.f
    dy = (sc.hz - (rows[ri] + 0.5)) / sc.f
    x = (dx * zf + cam[0]).astype(F32)
    z = (zf + cam[2]).astype(F32)
    e = np.maximum(zf / sc.f, 0.02).astype(F32)
    g = T.height(x, z, e)
    extra = np.zeros_like(g)
    forest = np.zeros_like(g)
    tree_id = np.zeros_like(g)
    if T.canopy is not None:
        extra, forest, tree_id = T.canopy(x, z, e, g)
    water = np.zeros(g.shape, bool)
    hs = g + extra
    if T.water_level is not None:
        water = hs < T.water_level
        hs = np.where(water, T.water_level, hs)
    d = np.maximum(e * 1.25, 0.04)
    hx = T.surface(x + d, z, e)
    hz = T.surface(x, z + d, e)
    nx = -(hx - hs) / d
    nz = -(hz - hs) / d
    nn = np.sqrt(nx * nx + nz * nz + 1)
    nx, ny, nz = nx / nn, 1 / nn, nz / nn
    ctx = SimpleNamespace(x=x, z=z, g=g, h=hs, extra=extra, forest=forest, tree=tree_id, nx=nx, ny=ny, nz=nz,
                          e=e, dist=zf, water=water, sc=sc, noise=sc.noise, reflection=reflection, T=T)
    res = T.material(ctx)
    albedo, emit = (res if isinstance(res, tuple) else (res, None))
    S = sc.sun_dir
    lam = np.clip(nx * S[0] + ny * S[1] + nz * S[2], 0, 1)
    if S[1] > 0.01:
        shadow = sun_shadow(table, x, hs, z, S, T.shadow_soft)
    else:
        shadow = np.zeros_like(lam)
    ao = np.ones_like(lam)
    if T.canopy is not None:
        # Gaps between crowns see less sky.
        ao = 1 - forest * 0.5 * (1 - np.clip(extra / 16.0, 0, 1))
    sky_amb = sc.pal["amb"] * sc.amb_i
    bounce = lerp(sc.pal["haze"], albedo, 0.5) * 0.18 * sc.amb_i
    amb = sky_amb * (0.55 + 0.45 * ny)[:, None] + bounce * (1 - ny)[:, None]
    light = sc.pal["sun"] * (sc.sun_i * lam * shadow)[:, None] + amb * ao[:, None]
    col = albedo * light
    if emit is not None:
        col = col + emit
    col = sc.apply_fog(col, zf, dx, dy, height=hs)
    return dict(col=col.astype(F32), x=x, z=z, h=hs, dist=zf, dx=dx, dy=dy, nx=nx, ny=ny, nz=nz, shadow=shadow,
                water=water, emit=emit)


def sun_shadow(table, x, y, z, S, soft, steps=14):
    """Soft shadows, marched towards the sun through the column height table."""
    res = np.ones(x.shape, F32)
    t = 1.0
    for _ in range(steps):
        t *= 1.6
        hq = table.lookup(x + S[0] * t, z + S[2] * t)
        occ = (y + S[1] * t - hq) / (t * soft + 0.5)
        res = np.minimum(res, np.clip(occ, 0, 1))
    return res ** 1.3


# --------------------------------------------------------------------------------------------
# Height building blocks
# --------------------------------------------------------------------------------------------


def band(z, z0, z1, soft):
    return smoothstep(z0 - soft, z0 + soft, z) * smoothstep(z1 + soft, z1 - soft, z)


def _masked(weight, fn, x, z, e):
    x, z = np.broadcast_arrays(np.asarray(x, F32), np.asarray(z, F32))
    out = np.zeros(x.shape, F32)
    idx = weight > 1e-4
    if not idx.any():
        return out
    ee = e[idx] if np.ndim(e) else e
    out[idx] = fn(x[idx], z[idx], ee) * weight[idx]
    return out


def mountains(n, x, z, e, amp, scale, z0=3000, z1=1e9, soft=1500, sharp=1.6, octaves=8, warp=0.35, massif=0.45):
    s = scale
    w = band(np.broadcast_to(z, np.broadcast(x, z).shape), z0, z1, soft)

    def fn(x, z, e):
        wx = n.fbm(x / (s * 2.1) + 5.3, z / (s * 2.1), 3) * warp
        wz = n.fbm(x / (s * 2.1) - 2.1, z / (s * 2.1) + 7.7, 3) * warp
        r = n.ridged(x / s + wx, z / s + wz, octaves, gain=0.47, e=e / s, sharp=sharp)
        big = np.clip(n.fbm(x / (s * 1.6) + 1.7, z / (s * 1.6) - 3.3, 3) * 0.6 + 0.55, 0, 1) ** 1.5
        return (r * (1 - massif) + big * massif) * (0.45 + 0.75 * big) * amp

    return _masked(w, fn, x, z, e)


def hills(n, x, z, e, amp, scale, octaves=6, weight=None):
    if weight is None:
        return (n.fbm(x / scale, z / scale, octaves, e=e / scale) * 0.5 + 0.5) * amp
    return _masked(weight, lambda x, z, e: (n.fbm(x / scale, z / scale, octaves, e=e / scale) * 0.5 + 0.5) * amp,
                   x, z, e)


def meander(n, z, x0=0.0, amp=200.0, scale=1800.0):
    return x0 + n.fbm(z / scale, np.full_like(z, 3.7), 3) * amp


def channel(x, center, width, depth, bank=1.6):
    d = np.abs(x - center) / width
    return -depth * smoothstep(bank, 0.6, d)


def terraces(h, step, sharp=0.75):
    k = h / step
    f = k - np.floor(k)
    return (np.floor(k) + smoothstep(sharp, 1.0, f)) * step


# --------------------------------------------------------------------------------------------
# Forest canopy and materials
# --------------------------------------------------------------------------------------------


def forest_canopy(n, x, z, e, mask, crown=7.0, tree_h=14.0, jitter=0.9):
    """Rounded crowns from cellular noise. Fades to an average canopy where crowns are sub-pixel."""
    x, z = np.broadcast_arrays(np.asarray(x, F32), np.asarray(z, F32))
    mask = np.broadcast_to(np.asarray(mask, F32), x.shape)
    height = np.zeros(x.shape, F32)
    ident = np.zeros(x.shape, F32)
    idx = mask > 1e-3
    if idx.any():
        ee = e[idx] if np.ndim(e) else e
        d, iden = n.worley(x[idx] / crown, z[idx] / crown, jitter)
        size = 0.42 + 0.22 * iden
        shape = np.sqrt(np.clip(1 - (d / size) ** 2, 0, 1))
        lod = smoothstep(crown * 0.9, crown * 0.25, ee)
        form = lerp(F32(0.62), shape, lod)
        height[idx] = mask[idx] * tree_h * (0.55 + 0.45 * form) * (0.8 + 0.4 * iden)
        ident[idx] = iden
    return height, mask.astype(F32), ident


def palette_mix(ctx, cols, t):
    """Interpolate a list of colours by t in [0, 1]."""
    cols = [hexrgb(c) for c in cols]
    t = np.clip(t, 0, 1) * (len(cols) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(cols) - 2)
    f = (t - i)[:, None]
    arr = np.stack(cols)
    return arr[i] * (1 - f) + arr[i + 1] * f


NATURE = dict(grass=["#4f6e2c", "#6a8636", "#8f9f52"], dry=["#8f8c50", "#ab9c62", "#c2ae7a"],
              forest=["#1f4420", "#2f5f28", "#4f7f33", "#6d8f38"], rock=["#6d6a66", "#8a847b", "#a59d90"],
              snow="#f4f6f8", sand="#d8c69a", soil="#8a6a48", wet="#4a5a3a")


def nature_material(snow_line=None, tree_line=None, palette=None, dryness=0.0, rock_slope=0.5, sand_band=1.2,
                    overlay=None):
    pal = dict(NATURE)
    if palette:
        pal.update(palette)

    def material(ctx):
        n = ctx.noise
        x, z, h = ctx.x, ctx.z, ctx.g
        slope = 1 - ctx.ny
        v1 = n.fbm(x / 160, z / 160, 4, e=ctx.e / 160) * 0.5 + 0.5
        v2 = n.fbm(x / 23, z / 23, 3, e=ctx.e / 23) * 0.5 + 0.5
        grass = palette_mix(ctx, pal["grass"], v1 * 0.8 + v2 * 0.3)
        if dryness:
            grass = lerp(grass, palette_mix(ctx, pal["dry"], v2), np.clip(dryness + (v1 - 0.5) * 0.6, 0, 1)[:, None])
        rock = palette_mix(ctx, pal["rock"], v2 * 0.7 + v1 * 0.3)
        strata = np.sin(h / 9 + n.fbm(x / 60, z / 60, 2) * 2) * 0.5 + 0.5
        rock = rock * (0.85 + 0.2 * strata)[:, None]
        rk = smoothstep(rock_slope - 0.12, rock_slope + 0.1, slope + (v2 - 0.5) * 0.25)
        col = lerp(grass, rock, rk[:, None])
        if ctx.forest is not None and np.any(ctx.forest):
            fo = palette_mix(ctx, pal["forest"], ctx.tree * 0.75 + v2 * 0.25)
            top = np.clip(ctx.extra / 18.0, 0, 1)
            fo = fo * (0.8 + 0.35 * top)[:, None]
            col = lerp(col, fo, ctx.forest[:, None])
        if snow_line is not None:
            line = snow_line + n.fbm(x / 400, z / 400, 4) * snow_line * 0.12
            sn = smoothstep(line - 40, line + 60, h) * smoothstep(0.92, 0.6, slope + (v2 - 0.5) * 0.35)
            col = lerp(col, hexrgb(pal["snow"]), sn[:, None])
        if sand_band is not None:
            wl = ctx.T.water_level
            if wl is not None:
                sd = smoothstep(wl + sand_band, wl + sand_band * 0.3, h) * (1 - ctx.forest)
                col = lerp(col, hexrgb(pal["sand"]) * (0.9 + 0.2 * v2)[:, None], sd[:, None])
        if overlay is not None:
            ctx.v1, ctx.v2 = v1, v2
            res = overlay(ctx, col)
            if isinstance(res, tuple):
                col, emit = res
                return col.astype(F32), (None if emit is None else emit.astype(F32))
            col = res
        return col.astype(F32)

    return material
