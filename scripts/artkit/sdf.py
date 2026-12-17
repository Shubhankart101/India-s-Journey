"""Signed-distance raymarcher for buildings, vehicles and other man-made subjects.

A ``Model`` wraps a distance function ``fn(px, py, pz) -> (d, material_index)`` with a bounding sphere and
a list of ``Mat`` materials. ``render`` marches camera rays through all models, shades hits with sun,
soft shadows, sky ambient occlusion and fog, and composites them against the terrain depth.
"""

from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from .core import F32, H, W, hexrgb, lerp

# --------------------------------------------------------------------------------------------
# Primitives (all centred at the origin) and operators
# --------------------------------------------------------------------------------------------


def length2(a, b):
    return np.sqrt(a * a + b * b)


def length3(a, b, c):
    return np.sqrt(a * a + b * b + c * c)


def box(px, py, pz, bx, by, bz, r=0.0):
    qx = np.abs(px) - bx + r
    qy = np.abs(py) - by + r
    qz = np.abs(pz) - bz + r
    out = length3(np.maximum(qx, 0), np.maximum(qy, 0), np.maximum(qz, 0))
    return out + np.minimum(np.maximum(qx, np.maximum(qy, qz)), 0) - r


def sphere(px, py, pz, r):
    return length3(px, py, pz) - r


def ellipsoid(px, py, pz, rx, ry, rz):
    k0 = length3(px / rx, py / ry, pz / rz)
    k1 = length3(px / (rx * rx), py / (ry * ry), pz / (rz * rz))
    return k0 * (k0 - 1) / (k1 + 1e-9)


def cyl(px, py, pz, r, h):
    """Vertical capped cylinder spanning y in [-h, h]."""
    dx = length2(px, pz) - r
    dy = np.abs(py) - h
    return np.minimum(np.maximum(dx, dy), 0) + length2(np.maximum(dx, 0), np.maximum(dy, 0))


def cyl_x(px, py, pz, r, h):
    return cyl(py, px, pz, r, h)


def cyl_z(px, py, pz, r, h):
    return cyl(px, pz, py, r, h)


def cone(px, py, pz, r1, r2, h):
    """Capped cone: radius r1 at y=-h, r2 at y=+h (Inigo Quilez's formulation)."""
    qx = length2(px, pz)
    qy = py
    k1x, k1y = r2, h
    k2x, k2y = r2 - r1, 2 * h
    cax = qx - np.minimum(qx, np.where(qy < 0, r1, r2))
    cay = np.abs(qy) - h
    k2d = k2x * k2x + k2y * k2y
    t = np.clip(((k1x - qx) * k2x + (k1y - qy) * k2y) / k2d, 0, 1)
    cbx = qx - k1x + k2x * t
    cby = qy - k1y + k2y * t
    s = np.where((cbx < 0) & (cay < 0), -1.0, 1.0)
    return s * np.sqrt(np.minimum(cax * cax + cay * cay, cbx * cbx + cby * cby))


def torus(px, py, pz, R, r):
    return length2(length2(px, pz) - R, py) - r


def capsule(px, py, pz, a, b, r):
    ax, ay, az = a
    bx, by, bz = b
    pax, pay, paz = px - ax, py - ay, pz - az
    bax, bay, baz = bx - ax, by - ay, bz - az
    h = np.clip((pax * bax + pay * bay + paz * baz) / (bax * bax + bay * bay + baz * baz + 1e-9), 0, 1)
    return length3(pax - bax * h, pay - bay * h, paz - baz * h) - r


def gable(px, py, pz, w, h, d):
    """Gable roof prism: ridge along x at height h above y=0, half-width w (in z), half-length d (in x)."""
    q = np.maximum((np.abs(pz) * h / w + py - h) * (w / np.hypot(w, h)), -py)
    return np.maximum(q, np.abs(px) - d)


def pyramid(px, py, pz, b, h):
    """Square pyramid with half-base b, apex at y=h, base at y=0."""
    q = np.maximum(np.abs(px), np.abs(pz))
    side = (q * h / b + py - h) * (b / np.hypot(b, h))
    return np.maximum(side, -py)


def roty(px, pz, a):
    c, s = np.cos(a), np.sin(a)
    return c * px + s * pz, -s * px + c * pz


def rotx(py, pz, a):
    c, s = np.cos(a), np.sin(a)
    return c * py - s * pz, s * py + c * pz


def rotz(px, py, a):
    c, s = np.cos(a), np.sin(a)
    return c * px - s * py, s * px + c * py


def rep(p, s):
    return p - s * np.round(p / s)


def rep_lim(p, s, n0, n1):
    return p - s * np.clip(np.round(p / s), n0, n1)


def rep_angle(px, pz, n):
    """Fold space around the y axis into ``n`` identical sectors (sector centred on +x)."""
    a = np.arctan2(pz, px)
    sector = math.tau / n
    a = (a + sector / 2) % sector - sector / 2
    r = length2(px, pz)
    return r * np.cos(a), r * np.sin(a)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def U(*items):
    """Union of (distance, material) pairs."""
    d, m = items[0]
    d = np.asarray(d, F32)
    m = np.broadcast_to(np.asarray(m, np.int16), d.shape).copy()
    for di, mi in items[1:]:
        sel = di < d
        d = np.where(sel, di, d)
        m = np.where(sel, mi, m)
    return d, m


def sub(a, b):
    return np.maximum(a, -b)


# --------------------------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------------------------


class Mat:
    def __init__(self, color, spec=0.08, shine=24.0, emit=None, gloss=0.0, wrap=0.0, sss=0.0):
        self.color = color if callable(color) else hexrgb(color)
        self.spec = spec
        self.shine = shine
        self.emit = emit
        self.gloss = gloss
        self.wrap = wrap
        self.sss = sss

    def albedo(self, ctx):
        if callable(self.color):
            return self.color(ctx)
        return np.broadcast_to(self.color, (len(ctx.px), 3)).copy()


def facade_uv(ctx):
    """2D facade coordinates from the dominant horizontal normal axis."""
    along_x = np.abs(ctx.nz) > np.abs(ctx.nx)
    u = np.where(along_x, ctx.px, ctx.pz)
    return u, ctx.py


def windows(base, glass="#4d5d70", sx=3.0, sy=3.4, wx=0.55, wy=0.55, lit="#ffd58a", lit_frac=0.5, y0=0.0,
            day_lit=0.0, noise_amt=0.06, top=None, frame=None, mullion=True, pane_var=0.34):
    """Facade with a grid of framed, recessed windows that reflect the sky and glow at night. ``pane_var`` is how
    much the reflection brightness varies from pane to pane (keep it low for continuous curtain walls)."""
    base = hexrgb(base)
    glass = hexrgb(glass)
    litc = hexrgb(lit)
    framec = base * 0.8 if frame is None else hexrgb(frame)

    def color(ctx):
        u, v = facade_uv(ctx)
        cu = np.floor(u / sx)
        cv = np.floor((v - y0) / sy)
        fu = u / sx - cu
        fv = (v - y0) / sy - cv
        au, av = np.abs(fu - 0.5), np.abs(fv - 0.5)
        win = (au < wx / 2) & (av < wy / 2) & (np.abs(ctx.ny) < 0.5) & (v > y0 + sy * 0.3)
        if top is not None:
            win &= v < top
        fr = 0.028
        pane = win & (au < wx / 2 - fr) & (av < wy / 2 - fr * sx / sy)
        if mullion:
            pane &= np.abs(fu - 0.5) > 0.012
        h = ctx.noise.cell_rand(cu.astype(np.int64) + 911, cv.astype(np.int64) * 7 + 13)
        grain = 1 + ctx.noise.perlin(ctx.px * 0.31, ctx.pz * 0.31 + ctx.py * 0.5) * noise_amt
        out = np.broadcast_to(base, (len(u), 3)) * grain[:, None]
        out = np.where(win[:, None], framec * grain[:, None], out)
        # Glass: brighter sky reflection near the top, a recess shadow under the lintel.
        wv = np.clip((fv - 0.5) / max(wy, 1e-3) + 0.5, 0, 1)
        g = glass * (1.0 - pane_var * 0.65 + pane_var * h)[:, None] * (0.82 + 0.36 * wv)[:, None]
        g = g * np.where(wv > 0.8, 0.62, 1.0)[:, None]
        out = np.where(pane[:, None], g, out)
        on = pane & (h < lit_frac)
        ctx.emit_mask = np.where(on, 0.6 + 0.6 * h, 0.0).astype(F32)
        ctx.emit_color = litc
        ctx.day_lit = day_lit
        ctx.gloss_add = np.where(pane, 0.35, 0.0).astype(F32)
        return out

    return color


def bricks(base="#a5583b", mortar="#cdb79a", bw=0.6, bh=0.22, jitter=0.15):
    base = hexrgb(base)
    mortar = hexrgb(mortar)

    def color(ctx):
        u, v = facade_uv(ctx)
        row = np.floor(v / bh)
        uu = u / bw + (row % 2) * 0.5
        col = np.floor(uu)
        fu, fv = uu - col, v / bh - row
        h = ctx.noise.cell_rand(col.astype(np.int64), row.astype(np.int64))
        b = base * (1 - jitter + 2 * jitter * h)[:, None]
        m = ((fu < 0.06) | (fv < 0.12)) & (ctx.ny < 0.5)
        return np.where(m[:, None], mortar, b)

    return color


def stone(base="#d9cbb5", var=0.12, scale=1.5, veins=0.0):
    base = hexrgb(base)

    def color(ctx):
        n = ctx.noise.fbm(ctx.px / scale + ctx.py * 0.3, ctx.pz / scale - ctx.py * 0.2, 4)
        out = base * (1 + n * var)[:, None]
        if veins:
            v = np.abs(ctx.noise.perlin(ctx.px * 0.4 + ctx.py * 0.6, ctx.pz * 0.4)) < 0.04
            out = np.where(v[:, None], out * (1 - veins), out)
        return out

    return color


def stripes(a, b, period=0.4, axis="u", duty=0.5):
    a, b = hexrgb(a), hexrgb(b)

    def color(ctx):
        u, v = facade_uv(ctx)
        q = u if axis == "u" else v
        t = (q / period) % 1.0 < duty
        return np.where(t[:, None], a, b)

    return color


def hashed(colors, cell=(6.0, 2.6, 2.4), var=0.08, ribs=True):
    """Per-cell colour (containers, cars, crowds): picks from ``colors`` by the cell of the hit point."""
    cols = np.stack([hexrgb(c) for c in colors])

    def color(ctx):
        ix = np.floor(ctx.px / cell[0]).astype(np.int64)
        iy = np.floor(ctx.py / cell[1]).astype(np.int64)
        iz = np.floor(ctx.pz / cell[2]).astype(np.int64)
        h = ctx.noise.cell_rand(ix * 31 + iy * 7, iz)
        idx = np.clip((h * len(cols)).astype(int), 0, len(cols) - 1)
        out = cols[idx] * (1 - var + 2 * var * ctx.noise.cell_rand(ix, iz * 3 + iy, 1))[:, None]
        if ribs:
            out = out * (0.92 + 0.08 * (np.sin((ctx.px + ctx.pz) * 9.0) > 0))[:, None]
        return out

    return color


# --------------------------------------------------------------------------------------------
# Models and the renderer
# --------------------------------------------------------------------------------------------


class Model:
    def __init__(self, fn, center, radius, mats, shadow=True, step=0.9):
        self.fn = fn
        self.c = np.asarray(center, F32)
        self.r = float(radius)
        self.mats = mats
        self.shadow = shadow
        self.step = step

    def bound(self, px, py, pz):
        return length3(px - self.c[0], py - self.c[1], pz - self.c[2]) - self.r


def scene_eval(models, px, py, pz, want_mat=False, shadows_only=False):
    d = np.full(px.shape, 1e9, F32)
    mid = np.full(px.shape, -1, np.int32)
    for k, mdl in enumerate(models):
        if shadows_only and not mdl.shadow:
            continue
        bd = mdl.bound(px, py, pz)
        near = bd < 1.0
        dk = bd.astype(F32)
        mk = None
        if near.any():
            res = mdl.fn(px[near], py[near], pz[near])
            dk[near] = res[0] * mdl.step
            if want_mat:
                mk = np.full(px.shape, 0, np.int32)
                mk[near] = np.broadcast_to(res[1], res[0].shape)
        sel = dk < d
        d = np.where(sel, dk, d)
        if want_mat and mk is not None:
            mid = np.where(sel & near, k * 64 + mk, mid)
    return (d, mid) if want_mat else d


def _screen_bbox(sc, models, cam, rows):
    xs0, xs1, ys0, ys1 = W, 0, H, 0
    for m in models:
        z = m.c[2] - cam[2]
        if z + m.r < 0.5:
            continue
        if z - m.r <= 1.0:
            return 0, W, int(rows[0]), int(rows[-1]) + 1
        u, v = sc.project(m.c[0], m.c[1], m.c[2], cam)
        rad = m.r / (z - m.r) * sc.f * 1.05 + 3
        xs0, xs1 = min(xs0, u - rad), max(xs1, u + rad)
        ys0, ys1 = min(ys0, v - rad), max(ys1, v + rad)
    x0, x1 = int(max(0, xs0)), int(min(W, xs1 + 1))
    y0, y1 = int(max(rows[0], ys0)), int(min(rows[-1] + 1, ys1 + 1))
    return x0, x1, y0, y1


def _march(models, ox, oy, oz, dx, dy, dz, t0, tmax, pix, steps=200):
    n = len(dx)
    t = t0.copy()
    hit = np.zeros(n, bool)
    closest = np.full(n, 1e9, F32)
    idx = np.arange(n)
    for _ in range(steps):
        if len(idx) == 0:
            break
        tt = t[idx]
        d = scene_eval(models, ox + dx[idx] * tt, oy + dy[idx] * tt, oz + dz[idx] * tt)
        eps = pix * tt
        closest[idx] = np.minimum(closest[idx], d / np.maximum(eps, 1e-4))
        h = d < eps * 0.5
        hit[idx[h]] = True
        t[idx] = np.where(h, tt, tt + np.maximum(d, eps * 0.25))
        gone = h | (t[idx] > tmax[idx])
        idx = idx[~gone]
    hi = np.nonzero(hit)[0]
    for _ in range(2):
        if len(hi) == 0:
            break
        tt = t[hi]
        d = scene_eval(models, ox + dx[hi] * tt, oy + dy[hi] * tt, oz + dz[hi] * tt)
        t[hi] = tt + np.clip(d, -pix * tt * 2, pix * tt * 2)
    return t, hit, closest


def soft_shadow(models, px, py, pz, S, k=10.0, steps=36, tmax=900.0, wmax=0.7):
    """Penumbra estimate along the sun ray (Quilez's improved technique, which avoids banding).

    The penumbra width grows with distance but is capped at ``wmax``, which stays below the 1 m
    margin where bounding volumes stand in for the real geometry. Without the cap, rays grazing a
    bound far from the surface pick up its under-estimated distance and paint swirly dark bands.
    """
    res = np.ones(px.shape, F32)
    t = np.full(px.shape, 0.05, F32)
    ph = np.full(px.shape, 1e9, F32)
    idx = np.arange(len(px))
    for _ in range(steps):
        if len(idx) == 0:
            break
        tt = t[idx]
        d = scene_eval(models, px[idx] + S[0] * tt, py[idx] + S[1] * tt, pz[idx] + S[2] * tt, shadows_only=True)
        p = ph[idx]
        y = np.where((p < 1e8) & (d < 1.9 * p), d * d / (2 * p), 0.0)
        dd = np.sqrt(np.maximum(d * d - y * y, 0))
        width = np.clip((tt - y) / k, 1e-3, wmax)
        res[idx] = np.minimum(res[idx], np.clip(dd / width, 0, 1))
        ph[idx] = d
        t[idx] = tt + np.clip(d, 0.05, 25.0)
        keep = (res[idx] > 0.02) & (t[idx] < tmax)
        idx = idx[keep]
    return res * res * (3 - 2 * res)


def render(sc, models, cam, rows, img, depth, T=None, mirror=False):
    """March all models for the pixel band ``rows`` and composite into ``img`` (indexed from rows[0])."""
    models = [m for m in models if m is not None]
    if not models:
        return
    r_off = int(rows[0])
    x0, x1, y0, y1 = _screen_bbox(sc, models, cam, rows)
    if x1 <= x0 or y1 <= y0:
        return
    ys, xs = np.mgrid[y0:y1, x0:x1]
    ys = ys.ravel()
    xs = xs.ravel()
    dx = ((xs + 0.5) - W / 2) / sc.f
    dy = (sc.hz - (ys + 0.5)) / sc.f
    nrm = np.sqrt(dx * dx + dy * dy + 1)
    ux, uy, uz = (dx / nrm).astype(F32), (dy / nrm).astype(F32), (1 / nrm).astype(F32)
    ox, oy, oz = (float(v) for v in cam)
    t0 = np.full(len(xs), np.inf, F32)
    t1 = np.zeros(len(xs), F32)
    for m in models:
        lx, ly, lz = m.c[0] - ox, m.c[1] - oy, m.c[2] - oz
        b = lx * ux + ly * uy + lz * uz
        c = lx * lx + ly * ly + lz * lz - m.r * m.r
        disc = b * b - c
        ok = disc > 0
        sq = np.sqrt(np.maximum(disc, 0))
        ta = np.maximum(b - sq, 0.05)
        tb = b + sq
        ok &= tb > 0
        t0 = np.where(ok, np.minimum(t0, ta), t0)
        t1 = np.where(ok, np.maximum(t1, tb), t1)
    cand = np.isfinite(t0)
    dterr = depth[ys - r_off, xs]
    tmax = np.minimum(t1, dterr / uz)
    cand &= t0 < tmax
    if not cand.any():
        return
    xs, ys = xs[cand], ys[cand]
    ux, uy, uz, t0, tmax = ux[cand], uy[cand], uz[cand], t0[cand], tmax[cand]
    pix = 1.0 / sc.f
    t, hit, closest = _march(models, ox, oy, oz, ux, uy, uz, t0, tmax, pix)
    hi = np.nonzero(hit)[0]
    if len(hi) == 0:
        return
    th = t[hi]
    px = ox + ux[hi] * th
    py = oy + uy[hi] * th
    pz = oz + uz[hi] * th
    e = np.maximum(th * pix * 0.6, 0.004).astype(F32)
    nx = scene_eval(models, px + e, py, pz) - scene_eval(models, px - e, py, pz)
    ny = scene_eval(models, px, py + e, pz) - scene_eval(models, px, py - e, pz)
    nz = scene_eval(models, px, py, pz + e) - scene_eval(models, px, py, pz - e)
    nn = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9
    nx, ny, nz = nx / nn, ny / nn, nz / nn
    _, mid = scene_eval(models, px, py, pz, want_mat=True)
    albedo = np.full((len(hi), 3), 0.5, F32)
    spec = np.zeros(len(hi), F32)
    shine = np.full(len(hi), 24.0, F32)
    gloss = np.zeros(len(hi), F32)
    wrap = np.zeros(len(hi), F32)
    sss = np.zeros(len(hi), F32)
    emit = np.zeros((len(hi), 3), F32)
    for k, mdl in enumerate(models):
        for j, mat in enumerate(mdl.mats):
            sel = mid == k * 64 + j
            if not sel.any():
                continue
            qx, qy, qz, mx_, my_, mz_ = px[sel], py[sel], pz[sel], nx[sel], ny[sel], nz[sel]
            xf = getattr(mdl, "xf", None)
            if xf is not None:
                ox_, oy_, oz_, ss_, rr_ = xf
                qx, qy, qz = (qx - ox_) / ss_, (qy - oy_) / ss_, (qz - oz_) / ss_
                if rr_:
                    qx, qz = roty(qx, qz, rr_)
                    mx_, mz_ = roty(mx_, mz_, rr_)
            ctx = SimpleNamespace(px=qx, py=qy, pz=qz, nx=mx_, ny=my_, nz=mz_, wy=py[sel],
                                  noise=sc.noise, night=sc.night, emit_mask=None, day_lit=0.0, gloss_add=None)
            albedo[sel] = mat.albedo(ctx)
            spec[sel] = mat.spec
            shine[sel] = mat.shine
            gloss[sel] = mat.gloss + (getattr(ctx, 'gloss_add', None) if getattr(ctx, 'gloss_add', None) is not None else 0.0)
            wrap[sel] = mat.wrap
            sss[sel] = mat.sss
            if ctx.emit_mask is not None and (sc.night or ctx.day_lit):
                strength = 1.0 if sc.night else ctx.day_lit
                emit[sel] = ctx.emit_mask[:, None] * ctx.emit_color * strength
            if mat.emit is not None:
                emit[sel] += hexrgb(mat.emit) * (1.0 if sc.night else 0.3)
    S = sc.sun_dir
    ndl = nx * S[0] + ny * S[1] + nz * S[2]
    lam = np.clip((ndl + wrap) / (1 + wrap), 0, 1)
    sh = np.zeros_like(lam)
    lit = (lam > 0) & (S[1] > 0)
    if lit.any():
        b = 0.02 + e[lit] * 2
        sh[lit] = soft_shadow(models, px[lit] + nx[lit] * b, py[lit] + ny[lit] * b, pz[lit] + nz[lit] * b, S)
        if T is not None:
            sh[lit] *= _terrain_shadow(sc, px[lit], py[lit], pz[lit], S)
    ao = np.zeros_like(lam)
    for i, hstep in enumerate((0.15, 0.4, 0.9, 1.8, 3.5)):
        dd = scene_eval(models, px + nx * hstep, py + ny * hstep, pz + nz * hstep)
        ao += (hstep - np.minimum(dd, hstep)) / hstep * (0.5 ** i)
    ao = np.clip(1 - ao * 0.55, 0.15, 1)
    # Foliage lets light through: keep its hollows green rather than black.
    ao = np.where(sss > 0, 0.4 + 0.6 * ao, ao)
    if T is not None:
        # Contact darkening where models meet the ground.
        gh = T.height(px, pz, e)
        ao *= np.clip(0.55 + (py - gh) * 0.35, 0.55, 1)
    sky_amb = sc.pal["amb"] * sc.amb_i
    ground = lerp(sc.pal["haze"], np.array([0.42, 0.4, 0.3], F32), 0.5) * 0.35 * sc.amb_i
    amb = (sky_amb * (0.55 + 0.45 * ny)[:, None] + ground * np.clip(-ny * 0.5 + 0.5, 0, 1)[:, None]) * ao[:, None]
    sun = sc.pal["sun"] * (sc.sun_i * lam * sh)[:, None]
    col = albedo * (sun + amb)
    if sss.any():
        # Light scattered through leaves when the sun is behind them.
        back = np.clip(ux[hi] * S[0] + uy[hi] * S[1] + uz[hi] * S[2], 0, 1) ** 3
        col += albedo * sc.pal["sun"] * (sss * back * sc.sun_i * (0.35 + 0.65 * sh))[:, None] * np.array([0.9, 1.1, 0.5], F32)
    vx, vy, vz = -ux[hi], -uy[hi], -uz[hi]
    hx, hy, hz = vx + S[0], vy + S[1], vz + S[2]
    hn = np.sqrt(hx * hx + hy * hy + hz * hz) + 1e-9
    ndh = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1)
    col += sc.pal["sun"] * (spec * ndh ** shine * sh * sc.sun_i)[:, None]
    if gloss.any():
        ndv = np.clip(nx * vx + ny * vy + nz * vz, 0, 1)
        fres = gloss * (0.04 + 0.96 * (1 - ndv) ** 5)
        ry = 2 * ndv * ny - vy
        skyc = lerp(sc.pal["sky"][3], sc.pal["sky"][0], np.clip(ry, 0, 1)[:, None])
        col = lerp(col, skyc * (0.6 + 0.4 * sc.sun_i), np.clip(fres + gloss * 0.25, 0, 1)[:, None])
    col += emit
    zf = th * uz[hi]
    col = sc.apply_fog(col, zf, ux[hi] / uz[hi], uy[hi] / uz[hi], height=py)
    yy, xx = ys[hi] - r_off, xs[hi]
    img[yy, xx] = col
    depth[yy, xx] = zf
    if not mirror:
        if getattr(sc, "objmask", None) is not None:
            sc.objmask[ys[hi], xs[hi]] = True
        g = emit.mean(axis=1)
        sc.glow[ys[hi], xs[hi]] += np.clip(g * 2.0, 0, 2)
        _soften_edges(img, ys - r_off, xs, hit, closest)
        if T is not None and S[1] > 0.02:
            own = np.zeros(img.shape[:2], bool)
            own[yy, xx] = True
            _cast_on_terrain(sc, models, cam, img, depth, r_off, rows, S, own)


def _soften_edges(img, ys, xs, hit, closest):
    near = (~hit) & (closest < 1.0)
    if not near.any():
        return
    y, x = ys[near], xs[near]
    acc = np.zeros((len(y), 3), F32)
    cnt = np.zeros(len(y), F32)
    mask = np.zeros(img.shape[:2], bool)
    mask[ys[hit], xs[hit]] = True
    for oy, ox in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        yy = np.clip(y + oy, 0, img.shape[0] - 1)
        xx = np.clip(x + ox, 0, img.shape[1] - 1)
        m = mask[yy, xx]
        acc[m] += img[yy[m], xx[m]]
        cnt[m] += 1
    ok = cnt > 0
    a = np.clip(1.0 - closest[near], 0, 1) * 0.6
    img[y[ok], x[ok]] = lerp(img[y[ok], x[ok]], acc[ok] / cnt[ok][:, None], a[ok][:, None])


def _terrain_shadow(sc, px, py, pz, S, steps=14):
    table = getattr(sc, "vis_table", None)
    if table is None:
        return np.ones(px.shape, F32)
    res = np.ones(px.shape, F32)
    t = 3.0
    for _ in range(steps):
        t *= 1.55
        h = table.lookup(px + S[0] * t, pz + S[2] * t)
        res = np.minimum(res, np.clip((py + S[1] * t - h) / (t * 0.04 + 0.5), 0, 1))
    return res


def _cast_on_terrain(sc, models, cam, img, depth, r_off, rows, S, own):
    caster = [m for m in models if m.shadow]
    if not caster:
        return
    xs0, xs1, ys0, ys1 = W, 0, H, 0
    full = False
    for m in caster:
        for t in (0.0, 0.6, 1.3, 2.2, 3.5):
            c = m.c - S * m.r * t * 2.0
            c[1] = min(c[1], m.c[1])
            z = c[2] - cam[2]
            if z <= m.r + 1:
                full = True
                break
            u, v = sc.project(c[0], c[1], c[2], cam)
            rad = m.r / (z - m.r) * sc.f * 1.3
            xs0, xs1 = min(xs0, u - rad), max(xs1, u + rad)
            ys0, ys1 = min(ys0, v - rad), max(ys1, v + rad)
    if full:
        x0, x1, y0, y1 = 0, W, int(rows[0]), int(rows[-1]) + 1
    else:
        x0, x1 = int(max(0, xs0)), int(min(W, xs1))
        y0, y1 = int(max(rows[0], ys0)), int(min(rows[-1] + 1, ys1))
    if x1 <= x0 or y1 <= y0:
        return
    ys, xs = np.mgrid[y0:y1, x0:x1]
    ys, xs = ys.ravel(), xs.ravel()
    zf = depth[ys - r_off, xs]
    ok = np.isfinite(zf) & ~own[ys - r_off, xs]
    ys, xs, zf = ys[ok], xs[ok], zf[ok]
    if len(zf) == 0:
        return
    px = cam[0] + ((xs + 0.5) - W / 2) / sc.f * zf
    py = cam[1] + (sc.hz - (ys + 0.5)) / sc.f * zf
    pz = cam[2] + zf
    anyhit = np.zeros(len(px), bool)
    for m in caster:
        lx, ly, lz = m.c[0] - px, m.c[1] - py, m.c[2] - pz
        b = lx * S[0] + ly * S[1] + lz * S[2]
        c = lx * lx + ly * ly + lz * lz - m.r * m.r
        anyhit |= (b * b - c > 0) & (b > -m.r)
    if not anyhit.any():
        return
    sel = np.nonzero(anyhit)[0]
    b = 0.08 + zf[sel] / sc.f
    sh = soft_shadow(caster, px[sel], py[sel] + b, pz[sel], S, k=8.0, steps=36)
    dark = 1 - (1 - sh) * 0.55
    img[ys[sel] - r_off, xs[sel]] *= dark[:, None]
