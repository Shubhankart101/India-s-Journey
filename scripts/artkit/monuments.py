"""Monuments and landmark buildings as SDF models (1 unit = 1 metre, base centre at the given point)."""

from __future__ import annotations

import math

import numpy as np

from .core import F32, hexrgb, lerp, smoothstep
from .props import fold4, lazy, model
from .sdf import (Mat, U, box, cone, cyl, cyl_x, cyl_z, ellipsoid, gable, length2, pyramid, rep, rep_angle, rep_lim,
                  roty, smin, sphere, stone, sub, torus, windows)

PI = math.pi

MARBLE = Mat(stone("#f2ece2", var=0.05, scale=4.0), spec=0.25, shine=30)
MARBLE_SHADE = Mat(stone("#e2d8c8", var=0.07, scale=2.0), spec=0.12)
BRASS = Mat("#c9a24a", spec=0.9, shine=60, gloss=0.2)
GOLD = Mat("#e0b04a", spec=1.1, shine=80, gloss=0.35)
RED_STONE = Mat(stone("#b0523a", var=0.1, scale=2.5), spec=0.05)
RED_DARK = Mat(stone("#8e3f2e", var=0.1, scale=2.5), spec=0.04)
BUFF = Mat(stone("#d3b48a", var=0.1, scale=2.5), spec=0.05)
GRANITE = Mat(stone("#a3968a", var=0.16, scale=1.2), spec=0.04)
KHONDALITE = Mat(stone("#8d7a66", var=0.18, scale=1.0), spec=0.03)
BRICK = Mat(stone("#b0704c", var=0.14, scale=0.8), spec=0.03)
MUD = Mat(stone("#c49a6c", var=0.12, scale=1.5), spec=0.02)
WHITE = Mat(stone("#f1efe9", var=0.03, scale=3.0), spec=0.15)
CREAM = Mat(stone("#ead9b8", var=0.05, scale=3.0), spec=0.08)
COPPER_GREEN = Mat(stone("#6fa58e", var=0.08, scale=2.0), spec=0.2)
SLATE = Mat("#57606b", spec=0.15)
WOOD = Mat(stone("#7a5634", var=0.15, scale=0.6), spec=0.04)
CLOTH = Mat("#d8c8a8", spec=0.02, wrap=0.3)


def extrude(d2, n, depth):
    return np.maximum(d2, np.abs(n) - depth)


def pointed_arch(u, v, w, spring, sill=0.0):
    """2D distance to a pointed (Mughal) arch opening of half-width w springing at height ``spring``."""
    rect = np.maximum(np.abs(u) - w, np.maximum(sill - v, v - spring))
    c1 = length2(u - 0.4 * w, v - spring) - 1.4 * w
    c2 = length2(u + 0.4 * w, v - spring) - 1.4 * w
    top = np.maximum(np.maximum(c1, c2), spring - v)
    return np.minimum(rect, top)


def round_arch(u, v, w, spring, sill=0.0):
    rect = np.maximum(np.abs(u) - w, np.maximum(sill - v, v - spring))
    top = np.maximum(length2(u, v - spring) - w, spring - v)
    return np.minimum(rect, top)


def onion(px, py, pz, r, h):
    """Onion dome sitting on y=0: bulb of radius r, overall height h to the tip."""
    bulb = ellipsoid(px, py - r * 0.8, pz, r, r * 0.95, r)
    th = (h - r * 0.8) / 2
    tip = cone(px, py - r * 0.8 - th - r * 0.35, pz, r * 0.62, 0.04 * r, th)
    return smin(bulb, tip, r * 0.28)


def chhatri(px, py, pz, r, h):
    """Domed kiosk on four posts: posts up to h, dome above."""
    ax, az = np.abs(px) - r * 0.75, np.abs(pz) - r * 0.75
    posts = box(ax, py - h / 2, az, r * 0.12, h / 2, r * 0.12)
    slab = box(px, py - h, pz, r * 1.05, r * 0.08, r * 1.05)
    dome = onion(px, py - h, pz, r * 0.85, r * 1.7)
    return np.minimum(np.minimum(posts, slab), dome)


def columns_ring(px, py, pz, R, n, r, h):
    cx, cz = rep_angle(px, pz, n)
    return cyl(cx - R, py - h / 2, cz, r, h / 2)


def columns_row(px, py, pz, spacing, n, r, h):
    """Row of n columns along x centred on x=0."""
    half = (n - 1) / 2
    cx = px - spacing * np.clip(np.round(px / spacing + (0.5 if n % 2 == 0 else 0)) - (0.5 if n % 2 == 0 else 0),
                                -half, half)
    shaft = cyl(cx, py - h / 2, pz, r, h / 2)
    cap = box(cx, py - h + r * 0.3, pz, r * 1.35, r * 0.3, r * 1.35)
    base = box(cx, py - r * 0.25, pz, r * 1.3, r * 0.25, r * 1.3)
    return np.minimum(shaft, np.minimum(cap, base))


def fluted(cx, cz, r, n=16, depth=0.06):
    a = np.arctan2(cz, cx)
    return length2(cx, cz) - r + depth * r * (np.cos(a * n) * 0.5 + 0.5)


# --------------------------------------------------------------------------------------------
# Mughal and Indo-Islamic
# --------------------------------------------------------------------------------------------


def _taj_body(px, py, pz):
    u, w = fold4(px, pz)
    rx, rz = roty(px, pz, PI / 4)
    main = np.maximum(box(px, py - 24, pz, 28.5, 17, 28.5), box(rx, py - 24, rz, 36.5, 17, 36.5))
    n = u - 28.5
    iwan = extrude(pointed_arch(w, py, 7.2, 27, 7.5), n, 3.0)
    side_lo = extrude(pointed_arch(w - 16.5, py, 3.0, 15, 8.5), n, 1.5)
    side_hi = extrude(pointed_arch(w - 16.5, py, 3.0, 30, 23.5), n, 1.5)
    cu, cw = fold4(rx, rz)
    cn = cu - 36.5
    ch_lo = extrude(pointed_arch(cw, py, 3.0, 15, 8.5), cn, 1.5)
    ch_hi = extrude(pointed_arch(cw, py, 3.0, 30, 23.5), cn, 1.5)
    main = sub(main, np.minimum(np.minimum(iwan, np.minimum(side_lo, side_hi)), np.minimum(ch_lo, ch_hi)))
    pishtaq = box(n + 0.5, py - 38.5, w, 1.0, 2.5, 10.5)
    return np.minimum(main, pishtaq)


def _taj_minaret(mx, py, mz):
    shaft = cone(mx, py - 27, mz, 3.1, 2.4, 20)
    balc = np.minimum(np.minimum(torus(mx, py - 19, mz, 3.0, 0.6), torus(mx, py - 32, mz, 2.8, 0.6)),
                      torus(mx, py - 45, mz, 2.6, 0.6))
    return np.minimum(np.minimum(shaft, balc), chhatri(mx, py - 47, mz, 2.6, 2.8))


def _taj_dome(px, py, pz):
    return np.minimum(cyl(px, py - 45, pz, 13.2, 4.2), onion(px, py - 49, pz, 15.5, 31))


def _taj_color():
    base = stone("#f2ece2", var=0.05, scale=4.0)
    recess_tint = hexrgb("#c9b9a6") / hexrgb("#f2ece2")

    def color(ctx):
        col = base(ctx)
        u, _ = fold4(ctx.px, ctx.pz)
        rx, rz = roty(ctx.px, ctx.pz, PI / 4)
        cu, _ = fold4(rx, rz)
        body = (ctx.py > 7.3) & (ctx.py < 40.6)
        recess = body & (((u < 28.25) & (u > 24)) | ((cu < 36.25) & (cu > 32)))
        return np.where(recess[:, None], col * recess_tint, col)

    return color


def taj_mahal(x, y, z, s=1.0, rot=0.0):
    def local(px, py, pz):
        plinth = box(px, py - 3.5, pz, 47, 3.5, 47)
        main = lazy(box(px, py - 24, pz, 37, 18, 37), _taj_body, px, py, pz)
        dome = lazy(cyl(px, py - 64, pz, 15.8, 20), _taj_dome, px, py, pz)
        finial = cone(px, py - 83, pz, 0.7, 0.12, 3.5)
        kx, kz = np.abs(px) - 17.5, np.abs(pz) - 17.5
        kiosk = lazy(cyl(kx, py - 47, kz, 4.6, 7), lambda a, b, c: chhatri(a, b - 41, c, 4.2, 5.5), kx, py, kz)
        mx, mz = np.abs(px) - 43, np.abs(pz) - 43
        minaret = lazy(cyl(mx, py - 27, mz, 3.8, 25), _taj_minaret, mx, py, mz)
        marble = np.minimum(np.minimum(plinth, main), np.minimum(dome, np.minimum(kiosk, minaret)))
        return U((marble, 0), (finial, 1))

    return model(local, x, y, z, s, rot, (0, 40, 0), 76, [Mat(_taj_color(), spec=0.25, shine=30), BRASS], step=0.8)


def red_fort(x, y, z, s=1.0, rot=0.0, length=420.0):
    L = length / 2

    def local(px, py, pz):
        wall = box(px, py - 9, pz, L, 9, 5)
        merl = box(rep(px, 2.6), py - 18.7, pz + 3.8, 0.8, 0.7, 1.0)
        wall = np.minimum(wall, np.maximum(merl, np.abs(px) - L))
        bx = rep_lim(px, 70.0, -round(L / 70), round(L / 70))
        bastion = cyl(bx, py - 10, pz + 4, 7.0, 10)
        bcap = chhatri(bx, py - 20, pz + 4, 2.6, 3.2)
        # Lahori Gate: a tall block with a pointed arch, a row of chhatris and flanking octagonal towers.
        gate = box(px, py - 16, pz + 2, 22, 16, 9)
        opening = extrude(pointed_arch(px, py, 6.5, 15, -1), pz + 7, 4)
        gate = sub(gate, opening)
        kx = rep_lim(px, 6.0, -2, 2)
        kiosks = chhatri(kx, py - 32, pz + 4, 2.2, 2.5)
        tx = np.abs(px) - 25
        towers = cyl(tx, py - 18, pz + 4, 5.5, 18)
        tcap = chhatri(tx, py - 36, pz + 4, 3.6, 4.0)
        red = np.minimum(np.minimum(wall, bastion), np.minimum(gate, towers))
        white = np.minimum(np.minimum(bcap, kiosks), tcap)
        # Dark recess inside the arch so the gateway reads in silhouette.
        recess = box(px, py - 9, pz + 3.2, 6.4, 9, 0.5)
        return U((red, 0), (white, 1), (recess, 2))

    return model(local, x, y, z, s, rot, (0, 18, 0), L + 30, [RED_STONE, MARBLE_SHADE, Mat("#3d241c")], step=0.85)


def qutub_minar(x, y, z, s=1.0):
    H = 72.5

    def local(px, py, pz):
        t = np.clip(py / H, 0, 1)
        r = 7.2 * (1 - t) + 1.6 * t
        a = np.arctan2(pz, px)
        storey = np.clip(np.floor(py / (H / 5)), 0, 4)
        flute = np.where(storey % 2 == 0, np.abs(np.cos(a * 12)), np.cos(a * 12) * 0.5 + 0.5)
        d = length2(px, pz) - r - 0.35 * flute
        d = np.maximum(d * 0.8, np.maximum(-py, py - H))
        balc = 1e9
        for k in range(1, 5):
            yk = H / 5 * k
            rk = 7.2 * (1 - yk / H) + 1.6 * yk / H
            balc = np.minimum(balc, cyl(px, py - yk, pz, rk + 1.1, 0.45))
        top = cyl(px, py - H - 1.5, pz, 1.3, 1.5)
        return U((np.minimum(d, top), 0), (balc, 1))

    mats = [Mat(lambda c: lerp(hexrgb("#b4603f"), hexrgb("#d8b27e"), (np.floor(c.py / 14.5) % 2 == 1)[:, None] * 0.8)),
            BUFF]
    return model(local, x, y, z, s, 0.0, (0, H / 2, 0), H / 2 + 8, mats, step=0.75)


def india_gate(x, y, z, s=1.0, rot=0.0):
    def local(px, py, pz):
        body = box(px, py - 21, pz, 11.5, 21, 6)
        arch = extrude(round_arch(px, py, 4.6, 22, -1), pz, 7)
        side = extrude(round_arch(pz, py, 2.2, 9, -1), np.abs(px) - 8.0, 5)
        body = sub(body, np.minimum(arch, side))
        cornice = box(px, py - 32, pz, 12.2, 0.8, 6.6)
        attic = box(px, py - 37, pz, 9.5, 4.5, 4.8)
        stepped = box(px, py - 42.5, pz, 6.5, 1.2, 3.6)
        bowl = ellipsoid(px, py - 45.5, pz, 3.4, 1.8, 2.8)
        return U((np.minimum(np.minimum(body, cornice), np.minimum(attic, stepped)), 0), (bowl, 1))

    return model(local, x, y, z, s, rot, (0, 24, 0), 30, [BUFF, Mat("#9a8670")], step=0.85)


def gateway_of_india(x, y, z, s=1.0, rot=0.0):
    def local(px, py, pz):
        body = box(px, py - 13, pz, 15, 13, 7)
        arch = extrude(pointed_arch(px, py, 5.5, 13, -1), pz, 8)
        sides = extrude(pointed_arch(np.abs(px) - 11, py, 2.0, 8, -1), pz, 8)
        body = sub(body, np.minimum(arch, sides))
        tx, tz = np.abs(px) - 13.5, np.abs(pz) - 5.5
        turrets = cyl(tx, py - 16, tz, 2.0, 16)
        tdomes = onion(tx, py - 32, tz, 2.2, 4.5)
        attic = box(px, py - 27, pz, 12, 1.5, 6)
        dome = onion(px, py - 28.5, pz, 6.5, 9)
        jali = box(px, py - 22, pz, 14.5, 3.5, 6.6)
        stone_d = np.minimum(np.minimum(body, turrets), np.minimum(attic, jali))
        return U((stone_d, 0), (np.minimum(tdomes, dome), 1))

    return model(local, x, y, z, s, rot, (0, 18, 0), 24, [BUFF, Mat(stone("#c7a679", 0.08, 2.0))], step=0.85)


def golden_temple(x, y, z, s=1.0, rot=0.0, causeway=60.0):
    def local(px, py, pz):
        base = box(px, py - 3, pz, 13, 3, 13)
        storey = box(px, py - 10, pz, 11, 4.5, 11)
        top = box(px, py - 16, pz, 8.5, 2, 8.5)
        dome = onion(px, py - 18, pz, 6.0, 13)
        kx, kz = np.abs(px) - 10, np.abs(pz) - 10
        kiosks = chhatri(kx, py - 14.5, kz, 1.6, 2.4)
        fu, fw = fold4(px, pz)
        win = extrude(pointed_arch(rep_lim(fw, 3.0, -3, 3), py, 0.9, 11, 7.5), fu - 11, 0.4)
        gold = sub(np.minimum(np.minimum(storey, top), np.minimum(dome, kiosks)), win)
        walk = box(px, py - 1.2, pz + causeway / 2 + 12, 3.6, 1.2, causeway / 2)
        rail = box(np.abs(px) - 3.5, py - 2.6, pz + causeway / 2 + 12, 0.15, 0.5, causeway / 2)
        deori = box(px, py - 8, pz + causeway + 16, 9, 8, 5)
        deori = sub(deori, extrude(pointed_arch(px, py, 2.4, 5, -1), pz + causeway + 16, 6))
        deori_dome = onion(np.abs(px) - 5.5, py - 16, pz + causeway + 16, 2.0, 4.5)
        marble = np.minimum(np.minimum(base, walk), np.minimum(deori, rail))
        return U((marble, 0), (gold, 1), (deori_dome, 1))

    return model(local, x, y, z, s, rot, (0, 10, -(causeway / 2 + 8)), causeway / 2 + 30, [MARBLE, GOLD], step=0.8)


# --------------------------------------------------------------------------------------------
# Temples, stupas and ancient sites
# --------------------------------------------------------------------------------------------


def shikhara_tower(px, py, pz, b, h, ribs=14):
    """Curvilinear Nagara tower of half-base b and height h on y=0, with an amalaka cap."""
    t = np.clip(py / h, 0, 1)
    r = b * (1 - t ** 1.5) ** 0.7 + 0.08 * b
    u, w = fold4(px, pz)
    # Projecting offsets (rathas) on every face.
    ratha = np.where(w < r * 0.32, 0.12 * b, np.where(w < r * 0.62, 0.05 * b, 0.0))
    d = u - r - ratha
    groove = np.abs(((py / h) * ribs) % 1.0 - 0.5) * 2
    d = d + 0.04 * b * groove
    d = np.maximum(d * 0.75, np.maximum(-py, py - h))
    amalaka = ellipsoid(px, py - h - 0.12 * b, pz, 0.32 * b, 0.14 * b, 0.32 * b)
    kalasha = cone(px, py - h - 0.4 * b, pz, 0.12 * b, 0.02 * b, 0.16 * b)
    return np.minimum(d, np.minimum(amalaka, kalasha))


def nagara_temple(x, y, z, s=1.0, rot=0.0, mat=None, height=30.0):
    def local(px, py, pz):
        plinth = box(px, py - 1.5, pz + 6, 12, 1.5, 22)
        sanctum = box(px, py - 6, pz, 7.5, 3.5, 7.5)
        tower = shikhara_tower(px, py - 9, pz, 7.2, height - 9)
        floor = box(px, py - 3.4, pz + 15, 8.5, 0.4, 7)
        pillars = box(rep_lim(px, 3.4, -2, 2), py - 6.0, rep_lim(pz + 15, 3.4, -2, 2), 0.45, 2.6, 0.45)
        slab = box(px, py - 9.0, pz + 15, 9.2, 0.5, 7.6)
        roof = pyramid(px, py - 9.5, pz + 15, 9.0, 8.0)
        roof = roof + 0.25 * np.abs(((py - 9.5) / 1.4) % 1.0 - 0.5)
        porch = box(px, py - 4.5, pz + 24.5, 3.5, 3.0, 2.5)
        stone_d = np.minimum(np.minimum(plinth, sanctum), np.minimum(np.minimum(tower, porch), np.minimum(floor, slab)))
        return U((stone_d, 0), (np.minimum(roof, pillars), 0))

    return model(local, x, y, z, s, rot, (0, height / 2, -6), height / 2 + 24, [mat or BUFF], step=0.75)


def gopuram(x, y, z, s=1.0, rot=0.0, tiers=9, w0=26.0, d0=14.0, tier_h=5.2, mat=None, painted=False):
    H = tiers * tier_h

    def local(px, py, pz):
        k = np.clip(np.floor(py / tier_h), 0, tiers - 1)
        f = py / tier_h - k
        shrink = 1.0 - k / (tiers * 1.35)
        wk = w0 / 2 * shrink - 0.6 * f
        dk = d0 / 2 * shrink - 0.3 * f
        tier = np.maximum(np.maximum(np.abs(px) - wk, np.abs(pz) - dk), np.maximum(-py, py - H))
        # Niches and sculpted bays on each tier.
        niche = box(rep(px, 2.6), (f - 0.55) * tier_h, np.abs(pz) - dk, 0.7, 1.4, 0.35)
        tier = sub(tier, np.where(py > tier_h, niche, 1e9))
        door = extrude(round_arch(px, py, 2.6, 6.5, -1), pz, d0)
        base = sub(box(px, py - tier_h / 2, pz, w0 / 2 + 0.8, tier_h / 2, d0 / 2 + 0.8), door)
        top_w = w0 / 2 * (1 - (tiers - 1) / (tiers * 1.35))
        vault = np.maximum(cyl_x(px, py - H - 1.0, pz, d0 / 2 * 0.42, top_w), -(py - H))
        kal = cone(rep_lim(px, 2.4, -2, 2), py - H - 4.6, pz, 0.45, 0.08, 1.1)
        return U((np.minimum(tier, base), 0), (np.minimum(vault, kal), 1))

    if painted:
        def paint(ctx):
            ix = np.floor(ctx.px / 2.6).astype(np.int64)
            iy = np.floor(ctx.py / 2.2).astype(np.int64)
            cols = np.stack([hexrgb(c) for c in ("#e6d3a8", "#7fb0c4", "#d98e6c", "#a9c88a", "#e7b65c", "#c8a2c9")])
            h = ctx.noise.cell_rand(ix, iy * 13 + 5)
            return cols[(h * len(cols)).astype(int) % len(cols)]
        mats = [Mat(paint), GOLD]
    else:
        mats = [mat or GRANITE, mat or GRANITE]
    return model(local, x, y, z, s, rot, (0, H / 2, 0), H / 2 + w0 / 2 + 4, mats, step=0.7)


def dravida_vimana(x, y, z, s=1.0, rot=0.0, height=60.0, mat=None):
    """Pyramidal temple tower (Brihadeeswarar style): stepped tiers with cornices, niches and parapet pavilions,
    a domed shikhara and a pillared mandapa in front."""
    tiers = 11
    th = height * 0.8 / tiers
    w0 = 15.0
    inset = w0 * 0.68 / tiers

    def local(px, py, pz):
        ax, az = np.abs(px), np.abs(pz)
        base = box(px, py - 8, pz, 16, 8, 16)
        moulding = box(px, py - 1.0, pz, 16.8, 1.0, 16.8)
        u_base = np.where(ax > az, pz, px)
        pil = np.maximum(np.maximum(ax, az) - 16.35, np.maximum(np.abs(rep(u_base, 3.2)) - 0.5, np.abs(py - 9) - 6))
        q = py - 16
        k = np.clip(np.floor(q / th), 0, tiers - 1)
        f = q / th - k
        wk = w0 - k * inset
        ring = np.maximum(ax, az)
        wall = np.where(f > 0.8, wk, wk - 0.55)
        tower = np.maximum(ring - wall, np.maximum(-q, q - tiers * th))
        u = np.where(ax > az, pz, px)
        niche = np.maximum(np.maximum(np.abs(rep(u, 2.6)) - 0.55, np.abs((f - 0.4) * th) - th * 0.24),
                           np.abs(ring - (wk - 0.55)) - 0.3)
        tower = np.maximum(tower, -niche)
        # Parapet of small pavilions (kutas and salas) along the ledge of each tier.
        kk = np.clip(np.round(q / th) - 1, 0, tiers - 1)
        y_top = (kk + 1) * th
        wkk = w0 - kk * inset
        para = np.maximum(np.maximum(np.abs(ring - (wkk - 0.7)) - 0.45, np.abs(rep(u, 2.2)) - 0.75),
                          np.abs(q - y_top - 0.55) - 0.55)
        para = np.where((q > th * 0.5) & (q < (tiers + 0.5) * th), para, 1e9)
        cap_y = 16 + tiers * th
        dome = ellipsoid(px, py - cap_y - 2.6, pz, 4.4, 3.3, 4.4)
        neck = cyl(px, py - cap_y, pz, 3.4, 1.2)
        kal = cone(px, py - cap_y - 7.2, pz, 0.6, 0.1, 1.6)
        # Mandapa (pillared hall) on the approach side.
        mz = pz + 27
        hall_roof = box(px, py - 9.4, mz, 10.5, 0.6, 11)
        hall_plinth = box(px, py - 1.2, mz, 10.5, 1.2, 11)
        cols = box(rep_lim(px, 3.4, -3, 3), py - 5.4, rep_lim(mz, 3.6, -3, 3), 0.45, 3.6, 0.45)
        stone_d = np.minimum(np.minimum(np.minimum(base, moulding), np.minimum(tower, para)),
                             np.minimum(np.minimum(dome, neck), np.minimum(hall_roof, hall_plinth)))
        return U((np.minimum(stone_d, np.minimum(pil, cols)), 0), (kal, 1))

    return model(local, x, y, z, s, rot, (0, height / 2 + 6, -8), height / 2 + 30, [mat or GRANITE, GOLD], step=0.7)


def stupa(x, y, z, s=1.0, rot=0.0, r=18.0, toranas=True, mat=None):
    def local(px, py, pz):
        drum = cyl(px, py - 2.2, pz, r + 1.6, 2.2)
        dome = np.maximum(sphere(px, py - 3.0, pz, r), -(py - 3.0))
        harmika = box(px, py - r - 4.2, pz, 2.6, 1.4, 2.6)
        pole = cyl(px, py - r - 7, pz, 0.25, 3.0)
        umb = np.minimum(np.minimum(cyl(px, py - r - 6.3, pz, 2.6, 0.18), cyl(px, py - r - 7.7, pz, 2.0, 0.16)),
                         cyl(px, py - r - 9.0, pz, 1.3, 0.14))
        cx, cz = rep_angle(px, pz, 90)
        posts = box(cx - (r + 5), py - 1.5, cz, 0.22, 1.5, 0.22)
        rails = np.minimum(torus(px, py - 1.0, pz, r + 5, 0.16), torus(px, py - 2.0, pz, r + 5, 0.16))
        fence = np.minimum(posts, rails)
        stuff = np.minimum(np.minimum(drum, dome), np.minimum(harmika, np.minimum(pole, umb)))
        if toranas:
            tz = pz + r + 5
            pillars = box(np.abs(px) - 2.4, py - 4.5, tz, 0.4, 4.5, 0.4)
            beams = 1e9
            for k, yy in enumerate((7.0, 8.4, 9.8)):
                sag = 0.12 * (px / 3.6) ** 2
                beams = np.minimum(beams, box(px, py - yy + sag, tz, 3.6 + 0.2 * k, 0.28, 0.32))
            fence = np.minimum(fence, np.minimum(pillars, beams))
        return U((stuff, 0), (fence, 1))

    return model(local, x, y, z, s, rot, (0, r * 0.55, 0), r + 8, [mat or Mat(stone("#d7c6a8", 0.12, 1.6)),
                                                                     Mat(stone("#c4ac8a", 0.12, 1.0))], step=0.8)


def _petal_ring(px, py, pz, n, R, tilt, length, width, thick=0.7, bend=2.0, phase=0.0):
    if phase:
        px, pz = roty(px, pz, phase)
    cx, cz = rep_angle(px, pz, n)
    lx = cx - R
    c, sn = math.cos(tilt), math.sin(tilt)
    ux = c * lx - sn * py
    uy = sn * lx + c * py
    t = np.clip(uy / length, 0, 1)
    half = width * np.sin(np.pi * np.clip(t * 0.92 + 0.04, 0, 1)) ** 0.8 * (1 - 0.35 * t)
    curve = -bend * (np.abs(cz) / width) ** 2 + bend * 0.6 * (t - 0.5) ** 2
    d = np.maximum(np.abs(cz) - half, np.abs(ux - curve) - thick)
    return np.maximum(d * 0.55, np.maximum(-uy, uy - length))


def lotus_temple(x, y, z, s=1.0, rot=0.0):
    def local(px, py, pz):
        podium = cyl(px, py - 2, pz, 48, 2)
        steps = cyl(px, py - 0.7, pz, 52, 0.7)
        inner = _petal_ring(px, py - 4, pz, 9, 6.0, -0.16, 31, 7.6, bend=1.6)
        middle = _petal_ring(px, py - 4, pz, 9, 13.5, 0.2, 24, 9.0, bend=2.2, phase=PI / 9)
        outer = _petal_ring(px, py - 4, pz, 9, 22, 0.95, 15, 8.0, bend=1.8)
        core = cyl(px, py - 9, pz, 12, 5)
        return U((np.minimum(np.minimum(inner, middle), outer), 0), (np.minimum(podium, steps), 1), (core, 1))

    return model(local, x, y, z, s, rot, (0, 15, 0), 54, [WHITE, Mat(stone("#ded8cf", 0.05, 3))], step=0.7)


def konark(x, y, z, s=1.0, rot=0.0):
    def wheel(px, py, pz, r):
        rim = length2(length2(py, pz) - r, px) - 0.35
        a = np.arctan2(pz, py)
        sector = math.tau / 8
        aa = (a + sector / 2) % sector - sector / 2
        rr = length2(py, pz)
        spokes = np.maximum(box(rr * np.cos(aa) - r / 2, rr * np.sin(aa), px, r / 2, 0.16, 0.25), rr - r)
        hub = cyl_x(px, py, pz, 0.6, 0.45)
        return np.minimum(np.minimum(rim, spokes), hub)

    def local(px, py, pz):
        plinth = box(px, py - 3.5, pz, 30, 3.5, 22)
        wz = rep_lim(pz, 7.0, -2, 2)
        wheels = wheel(np.abs(px) - 30.4, py - 3.0, wz, 2.9)
        hall = box(px, py - 13, pz, 20, 6, 20)
        tiers = 1e9
        for k in range(3):
            yb = 19 + k * 9
            tiers = np.minimum(tiers, np.maximum(pyramid(px, py - yb, pz, 20 - k * 5.2, 12 - k), -(py - yb)))
        ribs = 0.35 * (np.abs(((py - 19) / 1.5) % 1.0 - 0.5))
        roof = np.maximum(tiers + ribs, py - 44)
        crown = ellipsoid(px, py - 45, pz, 4.5, 2.2, 4.5)
        kal = cone(px, py - 48.5, pz, 0.8, 0.2, 1.4)
        stone_d = np.minimum(np.minimum(plinth, hall), np.minimum(roof, np.minimum(crown, kal)))
        return U((stone_d, 0), (wheels, 1))

    return model(local, x, y, z, s, rot, (0, 22, 0), 46, [KHONDALITE, Mat(stone("#7a6858", 0.2, 0.6))], step=0.75)


def harappan_city(x, y, z, s=1.0, rot=0.0, n=6, cell=14.0):
    half = cell * n / 2

    def local(px, py, pz):
        cx = rep_lim(px, cell, -n // 2, n // 2)
        cz = rep_lim(pz, cell, -n // 2, n // 2)
        ix = np.round(px / cell)
        iz = np.round(pz / cell)
        h = 3.0 + 3.0 * ((np.sin(ix * 12.9898 + iz * 78.233) * 43758.5453) % 1.0)
        w = 4.6 + 1.2 * ((np.sin(ix * 3.1 + iz * 5.7) * 9871.3) % 1.0)
        house = box(cx, py - h / 2, cz, w, h / 2, w * 0.9)
        court = box(cx, py - h / 2 - 1, cz, w * 0.45, h / 2, w * 0.4)
        house = sub(house, court)
        wall = box(px, py - 4, pz, half + 6, 4, half + 6)
        wall = sub(wall, box(px, py - 4, pz, half + 4, 6, half + 4))
        gate = box(px, py - 3, pz + half + 5, 3, 3.5, 3)
        wall = sub(wall, gate)
        bastion = box(np.abs(px) - half - 6, py - 5, np.abs(pz) - half - 6, 3.2, 5, 3.2)
        citadel = box(px, py - 5, pz - half - 30, 26, 5, 16)
        bath = sub(box(px, py - 6.5, pz - half - 30, 9, 1.6, 6), box(px, py - 7.2, pz - half - 30, 6, 1.6, 3.5))
        stupa_d = np.maximum(sphere(px, py - 10, pz - half - 38, 6), -(py - 10))
        return U((np.minimum(np.minimum(house, wall), bastion), 0), (np.minimum(np.minimum(citadel, bath), stupa_d), 1))

    return model(local, x, y, z, s, rot, (0, 5, -12), half + 45, [BRICK, MUD], step=0.75)


def ashoka_pillar(x, y, z, s=1.0, rot=0.0, height=13.0):
    def local(px, py, pz):
        shaft = cone(px, py - height / 2, pz, 0.55, 0.42, height / 2)
        bell = np.maximum(sphere(px, py - height - 0.2, pz, 0.85), -(py - height + 0.3))
        bell = np.maximum(bell, py - height - 0.9)
        abacus = cyl(px, py - height - 1.15, pz, 0.85, 0.28)
        u, w = fold4(px, pz)
        lions = ellipsoid(u - 0.42, py - height - 2.0, w, 0.42, 0.62, 0.3)
        heads = sphere(u - 0.62, py - height - 2.55, w, 0.3)
        wheel = cyl_x(u - 0.9, py - height - 1.15, w, 0.22, 0.05)
        top = np.minimum(np.minimum(lions, heads), wheel)
        return U((np.minimum(shaft, np.minimum(bell, abacus)), 0), (top, 0))

    return model(local, x, y, z, s, rot, (0, (height + 3) / 2, 0), (height + 3) / 2 + 1,
                 [Mat(stone("#d6c09a", 0.06, 1.0), spec=0.45, shine=40, gloss=0.08)], step=0.8)


def greek_ruins(x, y, z, s=1.0, rot=0.0, cols=8, broken=True):
    span = 3.2 * (cols - 1)

    def local(px, py, pz):
        steps = np.minimum(box(px, py - 0.4, pz, span / 2 + 3, 0.4, 10), box(px, py - 1.1, pz, span / 2 + 2.2, 0.3, 9.2))
        cx = px - 3.2 * np.clip(np.round((px + span / 2) / 3.2), 0, cols - 1) + span / 2
        cz = np.abs(pz) - 7.0
        ix = np.clip(np.round((px + span / 2) / 3.2), 0, cols - 1)
        hh = np.where(broken & ((ix % 3) == 2) & (pz > 0), 3.5 + ix * 0.3, 9.0)
        shaft = np.maximum(fluted(cx, cz, 0.75, 20, 0.08), np.maximum(1.4 - py, py - 1.4 - hh))
        cap = box(cx, py - 1.4 - hh - 0.3, cz, 1.0, 0.3, 1.0)
        cap = np.where(hh > 8.5, cap, 1e9)
        arch = box(px, py - 11.4, pz + 3.5 if broken else pz, span / 2 + 1, 0.7, 4.0 if broken else 8.0)
        ped = gable(px, py - 12.1, pz, 8.0, 2.6, span / 2 + 1) if not broken else 1e9
        drum = cyl_x(px - span / 2 - 4, py - 0.75, pz + 3, 0.75, 0.9)
        return U((np.minimum(np.minimum(steps, shaft), np.minimum(np.minimum(cap, arch), np.minimum(ped, drum))), 0))

    return model(local, x, y, z, s, rot, (0, 6, 0), span / 2 + 12, [Mat(stone("#e4dccb", 0.08, 1.2), spec=0.12)],
                 step=0.8)


def cave_facade(x, y, z, s=1.0, rot=0.0, width=80.0, height=36.0, caves=5):
    """A basalt scarp with rock-cut cave entrances: a chaitya horseshoe arch in the centre, pillared viharas beside.
    The rock rises in an uneven, scrub-topped ridge that tapers into the ground at both ends."""
    W2 = width / 2

    def local(px, py, pz):
        ridge = (height + 3.5 * np.sin(px * 0.07 + 1.3) + 2.0 * np.sin(px * 0.19 + 0.4) + pz * 0.25
                 - np.maximum(np.abs(px) - W2, 0) * 0.75)
        face = -pz + 0.6 * np.sin(px * 0.41 + py * 0.13) * np.sin(py * 0.33 - px * 0.17)
        cliff = np.maximum(np.maximum(face, (py - ridge) * 0.75), np.maximum(pz - 45, -py))
        cliff = np.maximum(cliff, np.abs(px) - W2 - 48)
        n = pz
        k = np.clip(np.round(px / (width / caves)), -(caves // 2), caves // 2)
        cx = px - k * (width / caves)
        chaitya = extrude(round_arch(cx, py, 4.2, 9.5, 0.5), n, 4.0)
        vihara = extrude(np.maximum(np.abs(cx) - 5.5, np.maximum(0.5 - py, py - 6.5)), n, 4.0)
        opening = np.where(k == 0, chaitya, vihara)
        cliff = sub(cliff, opening)
        pil = box(rep_lim(cx, 2.2, -2, 2), py - 3.5, n - 1.0, 0.38, 3.0, 0.38)
        pil = np.where((k != 0) & (py < 6.5), pil, 1e9)
        dark = box(cx, py - 4.5, n - 4.2, 6, 6, 0.4)
        return U((cliff, 0), (pil, 0), (dark, 1))

    basalt = stone("#7f6c5a", 0.22, 1.2)
    scrub = hexrgb("#5b6a36")

    def rock(ctx):
        col = basalt(ctx)
        top = smoothstep(0.45, 0.7, ctx.ny)
        return col * (1 - top)[:, None] + scrub * (col / hexrgb("#7f6c5a")) * top[:, None]

    return model(local, x, y, z, s, rot, (0, height / 2, 12), W2 + 52, [Mat(rock), Mat("#2a2018")], step=0.75)


def city_gate_palisade(x, y, z, s=1.0, rot=0.0, length=220.0):
    """Ancient timber-palisade city with a wooden gate tower (Pataliputra, Rajagriha)."""
    L = length / 2

    def local(px, py, pz):
        logs = np.maximum(cyl(rep(px, 0.7), py - 4.5, pz, 0.34, 4.5), np.abs(px) - L)
        tips = np.maximum(cone(rep(px, 0.7), py - 9.4, pz, 0.34, 0.02, 0.45), np.abs(px) - L)
        tx = rep_lim(px, 40.0, -round(L / 40), round(L / 40))
        tower = box(tx, py - 7, pz, 3.2, 7, 3.2)
        troof = gable(tx, py - 14, pz, 4.2, 2.6, 4.2)
        gate = box(px, py - 8, pz, 9, 8, 4)
        gate = sub(gate, box(px, py - 3.5, pz, 3.2, 3.6, 5))
        groof = gable(px, py - 16, pz, 5.5, 3.5, 10.5)
        return U((np.minimum(np.minimum(logs, tips), np.minimum(tower, gate)), 0), (np.minimum(troof, groof), 1))

    return model(local, x, y, z, s, rot, (0, 8, 0), L + 12, [WOOD, Mat("#8a6b3c")], step=0.75)


def tents(x, y, z, s=1.0, rot=0.0, n=5, m=3, spacing=11.0, colors=("#e8dcc0", "#c9b48a", "#b65a3a", "#d6c5a0")):
    def local(px, py, pz):
        cx = rep_lim(px, spacing, -(n // 2), n // 2)
        cz = rep_lim(pz, spacing, -(m // 2), m // 2)
        tent = cone(cx, py - 2.2, cz, 3.2, 0.1, 2.2)
        pole = cyl(cx, py - 5.2, cz, 0.06, 1.0)
        flag = box(cx + 0.5, py - 5.8, cz, 0.45, 0.3, 0.03)
        return U((tent, 0), (pole, 1), (flag, 2))

    def cloth(ctx):
        ix = np.round(ctx.px / spacing).astype(np.int64)
        iz = np.round(ctx.pz / spacing).astype(np.int64)
        cols = np.stack([hexrgb(c) for c in colors])
        h = ctx.noise.cell_rand(ix + 40, iz + 9)
        return cols[(h * len(cols)).astype(int) % len(cols)]

    return model(local, x, y, z, s, rot, (0, 3, 0), spacing * max(n, m) / 2 + 6,
                 [Mat(cloth, wrap=0.3), WOOD, Mat("#c0392b", wrap=0.4)], step=0.8)


# --------------------------------------------------------------------------------------------
# Civic, colonial and capital buildings
# --------------------------------------------------------------------------------------------


def classical(x, y, z, s=1.0, rot=0.0, width=90.0, depth=30.0, height=16.0, cols=8, dome=0.0, wings=True,
              mat=None, dome_mat=None, pediment=True, drum_cols=False, lit=0.0):
    """Neo-classical public building: wings with windows, a central portico and an optional dome."""
    W2, D2 = width / 2, depth / 2
    spacing = 3.4

    def local(px, py, pz):
        body = box(px, py - height / 2, pz, W2, height / 2, D2)
        cornice = box(px, py - height - 0.5, pz, W2 + 0.6, 0.5, D2 + 0.6)
        port_w = spacing * (cols - 1) / 2 + 2.0
        stylobate = box(px, py - 0.9, pz + D2 + 4.5, port_w + 2, 0.9, 5.0)
        colr = columns_row(px, py - 1.8, pz + D2 + 7.2, spacing, cols, 0.7, height - 1.0)
        entab = box(px, py - height - 1.2, pz + D2 + 4.2, port_w + 0.5, 1.2, 4.6)
        ped = gable(pz + D2 + 4.2, py - height - 2.4, px, port_w + 0.5, 4.5, 4.6) if pediment else 1e9
        d = np.minimum(np.minimum(body, cornice), np.minimum(stylobate, np.minimum(entab, ped)))
        if wings:
            wing = box(np.abs(px) - W2 + 8, py - (height + 3) / 2, pz + 1.5, 8, (height + 3) / 2, D2 + 1.5)
            d = np.minimum(d, wing)
        dm = 1e9
        cl = 1e9
        if dome:
            drum = cyl(px, py - height - dome * 0.35, pz, dome * 0.62, dome * 0.35)
            if drum_cols:
                cl = columns_ring(px, py - height, pz, dome * 0.7, 24, 0.55, dome * 0.62)
                drum = np.minimum(drum, cyl(px, py - height - dome * 0.66, pz, dome * 0.75, 0.4))
            cap = np.maximum(ellipsoid(px, py - height - dome * 0.7, pz, dome * 0.6, dome * 0.62, dome * 0.6),
                             -(py - height - dome * 0.7))
            lantern = cyl(px, py - height - dome * 1.42, pz, dome * 0.1, dome * 0.11)
            dm = np.minimum(cap, lantern)
            d = np.minimum(d, drum)
        return U((d, 0), (colr, 1), (cl, 1), (dm, 2))

    wall = mat or Mat(windows("#efe6d4", glass="#3c4250", sx=3.4, sy=4.2, wx=0.42, wy=0.5, lit_frac=lit or 0.45,
                              day_lit=lit))
    mats = [wall, Mat(stone("#f3ede2", 0.04, 2.0), spec=0.15), dome_mat or Mat(stone("#eee6d6", 0.05, 2.0), spec=0.2)]
    top = height + (dome * 1.6 if dome else 6)
    return model(local, x, y, z, s, rot, (0, top / 2, 3), math.hypot(W2 + 2, top / 2 + 2) + 6, mats, step=0.8)


def us_capitol(x, y, z, s=1.0, rot=0.0):
    return classical(x, y, z, s, rot, width=220, depth=40, height=22, cols=10, dome=30, drum_cols=True, wings=True,
                     mat=Mat(windows("#f2eee6", glass="#4a505c", sx=3.6, sy=5.5, wx=0.4, wy=0.5, lit_frac=0.5)))


def white_house(x, y, z, s=1.0, rot=0.0):
    def local(px, py, pz):
        body = box(px, py - 7.5, pz, 26, 7.5, 13)
        roof = box(px, py - 15.6, pz, 26.4, 0.6, 13.4)
        balus = box(px, py - 16.8, pz, 26, 0.6, 13)
        bow = np.maximum(cyl(px, py - 7.5, pz + 13, 7.0, 7.5), pz + 13)
        portico_roof = np.maximum(cyl(px, py - 15.4, pz + 13, 10.2, 0.8), pz + 13)
        cx, cz = rep_angle(px, pz + 13, 26)
        cols = np.maximum(cyl(cx - 9.0, py - 7.5, cz, 0.55, 7.5), pz + 13.5)
        chimneys = box(np.abs(px) - 12, py - 18, pz, 0.8, 2.0, 0.8)
        d = np.minimum(np.minimum(body, roof), np.minimum(np.minimum(balus, chimneys), bow))
        return U((d, 0), (np.minimum(portico_roof, cols), 1))

    mats = [Mat(windows("#f5f3ee", glass="#3e4552", sx=4.2, sy=6.0, wx=0.38, wy=0.5, lit_frac=0.5)),
            Mat(stone("#f7f5f0", 0.03, 2.0), spec=0.15)]
    return model(local, x, y, z, s, rot, (0, 9, -4), 34, mats, step=0.8)


def parliament_round(x, y, z, s=1.0, rot=0.0):
    """Circular colonnaded parliament house (Sansad Bhavan)."""
    R = 85.0

    def local(px, py, pz):
        rr = length2(px, pz)
        plinth = cyl(px, py - 1.2, pz, R + 4, 1.2)
        ring = np.maximum(np.abs(rr - R + 9) - 5.5, np.abs(py - 9) - 7)
        cols = columns_ring(px, py - 2.4, pz, R, 144, 0.75, 13.0)
        entab = np.maximum(np.abs(rr - R) - 1.4, np.abs(py - 16.8) - 1.0)
        upper = np.maximum(np.abs(rr - R + 10) - 6, np.abs(py - 19.5) - 2.5)
        inner = cyl(px, py - 14, pz, 32, 12)
        dome = np.maximum(ellipsoid(px, py - 26, pz, 30, 9, 30), -(py - 26))
        flag = cyl(px, py - 40, pz, 0.15, 5)
        d = np.minimum(np.minimum(plinth, ring), np.minimum(entab, np.minimum(upper, inner)))
        return U((d, 0), (cols, 1), (dome, 2), (flag, 3))

    mats = [Mat(stone("#d9b98f", 0.08, 2.0)), Mat(stone("#e6cfa8", 0.06, 1.6), spec=0.12),
            Mat(stone("#cfae84", 0.06, 2.0)), Mat("#cfcfcf", spec=0.5)]
    return model(local, x, y, z, s, rot, (0, 14, 0), R + 8, mats, step=0.8)


def indo_saracenic(x, y, z, s=1.0, rot=0.0, width=120.0, depth=36.0, height=18.0, mat=None):
    """Red-brick Indo-Saracenic court or office: deep arcaded verandas with cream string courses, corner towers,
    onion domes and a clock tower."""
    W2, D2 = width / 2, depth / 2
    veranda = 4.5

    def local(px, py, pz):
        body = box(px, py - height / 2, pz, W2, height / 2, D2)
        bay = rep(px, 6.0)
        arcade = extrude(pointed_arch(bay, py, 2.2, 5.5, 0.8), pz + D2, veranda)
        arcade2 = extrude(pointed_arch(bay, py - 9, 2.2, 5.0, 0.8), pz + D2, veranda)
        body = sub(body, np.minimum(arcade, arcade2))
        tx = np.abs(px) - W2
        towers = box(tx, py - (height + 6) / 2, pz + D2 - 4, 4.5, (height + 6) / 2, 4.5)
        tdome = onion(tx, py - height - 6, pz + D2 - 4, 4.2, 9)
        clock = box(px, py - (height + 22) / 2, pz + D2 - 5, 5.5, (height + 22) / 2, 5.5)
        cdome = onion(px, py - height - 22, pz + D2 - 5, 5.0, 11)
        face = cyl_z(px, py - height - 15, pz + D2 + 0.6, 2.6, 0.2)
        kx = rep_lim(px, 12.0, -int(W2 / 12) + 1, int(W2 / 12) - 1)
        kiosks = chhatri(kx, py - height, pz + D2 - 1.5, 1.6, 2.2)
        course = box(px, py - 8.4, pz + D2 + 0.1, W2, 0.35, 0.4)
        cornice = box(px, py - height - 0.35, pz, W2 + 0.5, 0.35, D2 + 0.5)
        red = np.minimum(np.minimum(body, towers), clock)
        white = np.minimum(np.minimum(np.minimum(tdome, cdome), kiosks), np.minimum(course, cornice))
        return U((red, 0), (white, 1), (face, 2))

    brick = stone("#a4533b", 0.1, 1.8)

    def red_color(ctx):
        # Veranda walls and soffits fall into shade the deeper they sit behind the arches.
        col = brick(ctx)
        inside = (np.abs(ctx.px) < W2 - 4.6) & (np.abs(ctx.px) > 5.6) & (ctx.py < height - 0.6)
        t = smoothstep(-D2 + 0.3, -D2 + veranda, ctx.pz) * inside
        return col * (1 - 0.55 * t)[:, None]

    mats = [mat or Mat(red_color), Mat(stone("#efe4d2", 0.04, 2.0), spec=0.15), Mat("#f4ecd8", emit="#ffe9b0")]
    top = height + 33
    return model(local, x, y, z, s, rot, (0, top / 2, 0), math.hypot(W2 + 6, top / 2) + 4, mats, step=0.8)


def peace_tower(x, y, z, s=1.0, rot=0.0):
    """Gothic revival parliament block with a central clock tower and copper roofs (Ottawa)."""
    def local(px, py, pz):
        block = box(px, py - 10, pz, 70, 10, 16)
        roof = gable(px, py - 20, pz, 16.5, 7, 70.5)
        tower = box(px, py - 38, pz + 17, 6.5, 38, 6.5)
        belfry = sub(box(px, py - 71, pz + 17, 6.8, 5, 6.8),
                     np.minimum(extrude(pointed_arch(px, py - 68, 1.6, 4.5), pz + 17, 8),
                                extrude(pointed_arch(pz + 17, py - 68, 1.6, 4.5), px, 8)))
        spire = pyramid(px, py - 76, pz + 17, 6.4, 18)
        clock = np.minimum(cyl_z(px, py - 62, pz + 23.6, 2.6, 0.2), cyl_x(np.abs(px) - 6.6, py - 62, pz + 17, 2.6, 0.2))
        turrets = cone(np.abs(px) - 70, py - 26, pz, 2.2, 0.2, 6)
        stone_d = np.minimum(np.minimum(block, tower), belfry)
        return U((stone_d, 0), (np.minimum(np.minimum(roof, spire), turrets), 1), (clock, 2))

    mats = [Mat(stone("#b8a888", 0.14, 1.0)), COPPER_GREEN, Mat("#f0ead6", emit="#ffe6a8")]
    return model(local, x, y, z, s, rot, (0, 45, -6), 82, mats, step=0.8)


def secretariat(x, y, z, s=1.0, rot=0.0, width=180.0):
    """Red and cream sandstone secretariat with a central dome and chhatris (North/South Block)."""
    W2 = width / 2

    def local(px, py, pz):
        base = box(px, py - 5, pz, W2, 5, 18)
        upper = box(px, py - 14, pz, W2 - 1, 4, 17)
        cols = columns_row(px, py - 10, pz + 17.4, 3.0, int(width / 3) - 2, 0.5, 8.0)
        chh = chhatri(rep_lim(px, 30.0, -int(W2 / 30), int(W2 / 30)), py - 18, pz + 12, 3.0, 3.6)
        drum = cyl(px, py - 22, pz, 10, 4)
        dome = np.maximum(sphere(px, py - 26, pz, 10), -(py - 26))
        return U((base, 0), (np.minimum(upper, drum), 1), (cols, 1), (np.minimum(chh, dome), 1))

    return model(local, x, y, z, s, rot, (0, 16, 0), W2 + 10, [RED_STONE, CREAM], step=0.8)


def hawa_facade(x, y, z, s=1.0, rot=0.0):
    """Pink sandstone honeycomb facade with tiers of latticed bay windows (Hawa Mahal)."""
    def local(px, py, pz):
        k = np.clip(np.floor(py / 5.0), 0, 6)
        half = 30 - k * 3.6
        tier = np.maximum(np.abs(px) - half, np.maximum(-py, py - 35))
        tier = np.maximum(tier, np.abs(pz) - 5)
        bay = length2(rep(px, 3.0), np.abs(pz) - 5) - 1.3
        bay = np.maximum(bay, np.maximum(np.abs(px) - half, np.maximum(-py, py - 35)))
        # Domed caps crown each tier; stop above the top tier so they don't repeat into the sky.
        caps = np.maximum(sphere(rep(px, 3.0), ((py % 5.0) - 4.6), pz + 5.2, 1.2), np.abs(px) - half)
        caps = np.maximum(caps, py - 36.0)
        return U((np.minimum(tier, bay), 0), (caps, 1))

    sandstone = stone("#d98a74", 0.07, 1.5)
    lattice, band = hexrgb("#5a2e26"), hexrgb("#f0d0bc")

    def color(ctx):
        col = sandstone(ctx)
        f = np.mod(ctx.py, 5.0)
        u = np.abs(rep(ctx.px, 3.0))
        win = (f > 1.3) & (f < 3.6) & (u < 0.7) & (ctx.nz < -0.3)
        col = np.where(((f > 4.2) | (f < 0.3))[:, None], band * (col / hexrgb("#d98a74")), col)
        return np.where(win[:, None], lattice, col)

    return model(local, x, y, z, s, rot, (0, 18, 0), 36, [Mat(color), Mat(stone("#efc9b4", 0.05, 1.5))], step=0.75)
