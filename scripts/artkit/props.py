"""Library of SDF subjects: monuments, buildings, machines, vehicles, sport and everyday props.

Every builder takes a world position (x, y, z) for the base centre, a scale ``s`` (1 unit = 1 metre)
and a rotation ``rot`` (radians about y), and returns a ``Model``.
"""

from __future__ import annotations

import math

import numpy as np

from .core import F32, Noise, hexrgb, lerp
from .sdf import (Mat, Model, U, box, bricks, capsule, cone, cyl, cyl_x, cyl_z, ellipsoid, gable, hashed, length2,
                  pyramid, rep, rep_angle, rep_lim, rotx, roty, rotz, smin, sphere, stone, stripes, sub, torus,
                  windows)

PI = math.pi


def model(local, x, y, z, s, rot, center, radius, mats, shadow=True, step=0.9):
    """Wrap a local-space distance function with a world transform."""
    def fn(px, py, pz):
        lx, ly, lz = (px - x) / s, (py - y) / s, (pz - z) / s
        if rot:
            lx, lz = roty(lx, lz, rot)
        d, m = local(lx, ly, lz)
        return d * s, m

    cx, cy, cz = center
    if rot:
        c, sn = math.cos(-rot), math.sin(-rot)
        cx, cz = c * cx + sn * cz, -sn * cx + c * cz
    mdl = Model(fn, (x + cx * s, y + cy * s, z + cz * s), radius * s, mats, shadow=shadow, step=step)
    mdl.xf = (x, y, z, s, rot)
    return mdl


def lazy(bound, fn, px, py, pz, margin=1.0):
    """Evaluate the sub-part ``fn`` only where its bound distance is small; elsewhere the bound stands in."""
    bound = np.asarray(bound, F32)
    near = bound < margin
    if not near.any():
        return bound
    out = bound.copy()
    out[near] = fn(px[near], py[near], pz[near])
    return out


def sphere_bound(px, py, pz, c, r):
    return np.sqrt((px - c[0]) ** 2 + (py - c[1]) ** 2 + (pz - c[2]) ** 2) - r


def fold4(px, pz):
    """Fold the plane so all four faces of a square plan map onto the +x face."""
    ax, az = np.abs(px), np.abs(pz)
    return np.maximum(ax, az), np.minimum(ax, az)


def arch_cut(u, py, w, h0, h, depth_from, depth):
    """Pointed/round arch opening on a face at u (lateral), from y=h0 up to h (spring) with a round top."""
    rect = box(u, py - (h0 + h) / 2, depth_from, w, (h - h0) / 2, depth)
    top = cyl_z(u, py - h, depth_from, w, depth)
    return np.minimum(rect, top)


# --------------------------------------------------------------------------------------------
# Trees and plants (for near subjects; distant forest is terrain canopy)
# --------------------------------------------------------------------------------------------

_N = Noise(4242)


def _clumps(px, py, pz, size):
    """Distance to a field of jittered spheres on a 3D lattice (the 8 nearest cells, smoothly merged)."""
    qx, qy, qz = px / size - 0.5, py / size - 0.5, pz / size - 0.5
    bx, by, bz = np.floor(qx), np.floor(qy), np.floor(qz)
    d = np.full(px.shape, 1e9, F32)
    for ox in (0, 1):
        for oy in (0, 1):
            for oz in (0, 1):
                ix, iy, iz = (bx + ox).astype(np.int64), (by + oy).astype(np.int64), (bz + oz).astype(np.int64)
                a = ix * 7 + iy * 131
                b = iz * 13 - iy * 29
                cx = ix + 0.5 + (_N.cell_rand(a, b, 0) - 0.5) * 0.7
                cy = iy + 0.5 + (_N.cell_rand(a, b, 1) - 0.5) * 0.7
                cz = iz + 0.5 + (_N.cell_rand(a, b, 2) - 0.5) * 0.7
                r = 0.52 + 0.22 * _N.cell_rand(a + 5, b + 3, 0)
                di = (np.sqrt((qx + 0.5 - cx) ** 2 + (qy + 0.5 - cy) ** 2 + (qz + 0.5 - cz) ** 2) - r) * size
                d = smin(d, di, size * 0.22)
    return d


def leafy(d, px, py, pz, amp=0.6, freq=0.9):
    """Wrap a crown in clumps of foliage: jittered rounded masses over a slightly shrunken core, plus a fine
    leaf-scale ruffle. ``freq`` sets the clump size (about 1/freq) and ``amp`` the fine ruffle."""
    amp = np.broadcast_to(np.asarray(amp, F32), d.shape)
    freq = np.broadcast_to(np.asarray(freq, F32), d.shape)
    size = 0.6 / freq
    bulge = size * 0.32
    near = d < bulge + size * 0.35
    out = (d - bulge).astype(F32)
    if not np.any(near):
        return out
    dn, sz, bg = d[near], size[near], bulge[near]
    x, y, z = px[near], py[near], pz[near]
    cl = _clumps(x, y, z, sz)
    foliage = smin(dn + sz * 0.06, np.maximum(cl, dn - bg), sz * 0.3)
    f = 2.6 / sz
    ruff = _N.perlin(x * f + y * 0.7 * f, z * f - y * 0.3 * f) + _N.perlin(y * f + 4.1, z * f + x * 0.5 * f)
    out[near] = foliage + ruff * amp[near] * 0.35
    return out


def leafy_fine(d, px, py, pz, amp=0.6, freq=0.9):
    """Plain noise displacement for thin foliage (palm fronds) that clumping would bloat."""
    amp = np.broadcast_to(np.asarray(amp, F32), d.shape)
    freq = np.broadcast_to(np.asarray(freq, F32), d.shape)
    near = d < amp * 2.5
    if not np.any(near):
        return d
    out = d.copy()
    f = freq[near]
    x, y, z = px[near] * f, py[near] * f, pz[near] * f
    n = _N.perlin(x + y * 0.63, z - y * 0.41) + 0.5 * _N.perlin(y * 2.3 + 7.7, z * 2.3 + x * 0.9)
    out[near] = d[near] + n * amp[near]
    return out


def leaf_color(base, tip, freq=0.5):
    base, tip = hexrgb(base), hexrgb(tip)

    def color(ctx):
        v = _N.perlin(ctx.px * freq + ctx.py * 0.5, ctx.pz * freq) * 0.5 + 0.5
        up = np.clip(ctx.ny * 0.5 + 0.5, 0, 1)
        return lerp(base, tip, np.clip(v * 0.6 + up * 0.5, 0, 1)[:, None])

    return color


LEAF = Mat(leaf_color("#3c6a2a", "#86a548"), spec=0.03, wrap=0.45, sss=0.5)
LEAF_DARK = Mat(leaf_color("#2c5427", "#5f8a3c"), spec=0.03, wrap=0.45, sss=0.4)
LEAF_PALM = Mat(leaf_color("#4a7a2e", "#9dbb52", 1.2), spec=0.05, wrap=0.5, sss=0.6)
BARK = Mat("#5e4a36", spec=0.02)


def cypress(x, y, z, h=10.0, r=1.4):
    def local(px, py, pz):
        body = ellipsoid(px, py - h * 0.52, pz, r, h * 0.5, r)
        body = leafy(body, px, py, pz, amp=r * 0.16, freq=2.2 / r)
        trunk = cyl(px, py - 0.4, pz, r * 0.15, 0.5)
        return U((body, 0), (trunk, 1))

    return model(local, x, y, z, 1.0, 0, (0, h * 0.5, 0), h * 0.55 + r, [LEAF_DARK, BARK], step=0.7)


def broadleaf(x, y, z, h=9.0, r=4.0, seed=0.0, mat=None):
    k = [((math.sin(seed * 7.1 + i * 2.3) * 0.5) * r, (0.62 + 0.18 * math.cos(seed * 3.3 + i)) * h,
          (math.cos(seed * 5.7 + i * 1.7) * 0.5) * r, r * (0.5 + 0.16 * math.sin(i + seed))) for i in range(6)]

    def local(px, py, pz):
        trunk = cone(px, py - h * 0.3, pz, r * 0.12, r * 0.07, h * 0.3)
        crown = sphere(px - k[0][0], py - k[0][1], pz - k[0][2], k[0][3])
        for cx, cy, cz, rr in k[1:]:
            crown = smin(crown, sphere(px - cx, py - cy, pz - cz, rr), r * 0.3)
        crown = leafy(crown, px, py, pz, amp=r * 0.13, freq=2.4 / r)
        return U((trunk, 1), (crown, 0))

    return model(local, x, y, z, 1.0, 0, (0, h * 0.6, 0), max(h * 0.6, r * 1.4) + r * 0.6, [mat or LEAF, BARK],
                 step=0.65)


def palm(x, y, z, h=12.0, lean=0.15, seed=0.0):
    def local(px, py, pz):
        t = np.clip(py / h, 0, 1)
        bend = lean * t * t * h
        trunk = cone(px - bend, py - h * 0.5, pz, 0.34, 0.22, h * 0.5)
        top_x = lean * h
        fronds = np.full(px.shape, 1e9, F32)
        for i in range(9):
            a = i / 9 * math.tau + seed
            dx, dz = math.cos(a), math.sin(a)
            mid = (top_x + dx * 2.4, h + 0.5, dz * 2.4)
            tip = (top_x + dx * 4.6, h - 1.8 - (i % 3) * 0.4, dz * 4.6)
            fronds = np.minimum(fronds, np.minimum(capsule(px, py, pz, (top_x, h, 0), mid, 0.3),
                                                   capsule(px, py, pz, mid, tip, 0.22)))
        fronds = leafy_fine(fronds, px, py, pz, amp=0.12, freq=3.0)
        return U((trunk, 1), (fronds, 0))

    return model(local, x, y, z, 1.0, 0, (lean * h * 0.5, h * 0.6, 0), h * 0.65 + 5, [LEAF_PALM, BARK], step=0.6)


