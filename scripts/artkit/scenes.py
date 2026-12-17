"""Scene archetypes for the painted backdrops.

Each archetype composes a full scene (sky, terrain, models, atmosphere) and returns the finished image. The
mapping from art file names to archetypes and options lives in ``scripts/paint_art.py``.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from . import built as B
from . import monuments as M
from . import post as P
from . import props as PR
from . import render as R
from . import sky as S
from . import terrain as tr
from .core import F32, H, W, Scene, hexrgb, lerp, smoothstep
from .props import model
from .sdf import Mat, U, box, cone, cyl, gable, rep, rep_lim, stone, windows

PI = math.pi
EL = {"golden": 12, "dusk": 5, "dawn": 6, "night": 32, "morning": 22, "winter": 22, "monsoon": 40}


def flat(items):
    out = []
    for m in items if isinstance(items, (list, tuple)) else [items]:
        if isinstance(m, (list, tuple)):
            out += flat(m)
        elif m is not None and hasattr(m, "fn"):
            out.append(m)
    return out


def at(hf, x, z):
    """Ground height of height function ``hf`` at one point."""
    def a(v):
        return np.array([v], F32)
    return float(hf(a(x), a(z), a(0.05))[0])


def lit_for(time):
    return 1.0 if time in ("dusk", "night") else 0.0


# --------------------------------------------------------------------------------------------
# Stage: one painting in progress
# --------------------------------------------------------------------------------------------


class Stage:
    def __init__(self, seed, time="summer", horizon=0.6, cam_h=2.0, fov=50.0, sun_az=None, sun_el=None, fog=None,
                 haze=None, cam_x=0.0):
        self.sc = Scene(seed, time, horizon=horizon, cam_h=cam_h, fov=fov, sun_az=sun_az, sun_el=sun_el, fog=fog,
                        haze=haze)
        self.sc.cam[0] = cam_x
        self.cam_h = cam_h
        self.n = self.sc.noise
        self.rng = np.random.default_rng(seed + 991)
        self.models = []
        self.plumes = []
        self.T = None
        self.info = None

    @property
    def night(self):
        return self.sc.night

    def sky(self, kind="fair", count=None, bottom=None, rays=0.0, scale=1.0):
        sc = self.sc
        S.paint_sky(sc)
        if sc.night:
            S.paint_stars(sc)
        hzf = sc.hz / H
        b = bottom if bottom is not None else hzf - 0.05
        if kind == "fair":
            S.cloudscape(sc, count=count or 5, bottom=b, scale=scale)
        elif kind == "towering":
            S.cloudscape(sc, count=count or 5, bottom=b, towering=0.8, scale=scale)
        elif kind == "broken":
            S.cloudscape(sc, count=count or 9, bottom=b, scale=scale)
        elif kind == "cirrus":
            S.cirrus(sc, 0.45, bottom=hzf * 0.7)
            S.cloudscape(sc, count=count or 2, bottom=b, scale=0.7 * scale)
        elif kind == "overcast":
            S.stratus(sc, 0, sc.hz + 30, amount=0.95, dark=0.35)
            S.cloud_bank(sc, sc.hz - 20, 50, 0.6)
        elif kind == "storm":
            yy = np.broadcast_to(np.arange(H, dtype=F32)[:, None], (H, W))
            sc.over(lerp(sc.pal["cloud_shade"], sc.pal["cloud_dark"], 0.75), 0.85 * smoothstep(sc.hz + 40, sc.hz - 10, yy))
            S.stratus(sc, 0, sc.hz + 30, amount=1.0, dark=1.0)
            S.cloud_bank(sc, sc.hz - 40, 80, 0.85)
        elif kind == "clear":
            S.cirrus(sc, 0.2, bottom=hzf * 0.6)
        elif kind == "night":
            S.cirrus(sc, 0.12, bottom=hzf * 0.6)
        if rays:
            S.light_rays(sc, rays)

    def add(self, *items):
        self.models += flat(list(items))

    def plume(self, pts, height=70.0, width=7.0, lean=0.35, color=None, dark=0.3, alpha=0.8):
        for p in pts:
            self.plumes.append((p, height, width, lean, color, dark, alpha))

    def ground(self, height, overlay=None, water=None, canopy=None, z_far=14000.0, samples=700, clear=35.0, lift=True,
               **mat):
        """Set the landscape. The camera is raised to ``cam_h`` above the ground (or water) beneath it, and
        canopy is kept out of the water and out of a ``clear`` radius around the camera."""
        sc = self.sc
        cx = float(sc.cam[0])
        if canopy is not None:
            raw = canopy

            def canopy(x, z, e, g):
                extra, forest, ident = raw(x, z, e, g)
                w = smoothstep(clear * 0.5, clear, np.hypot(x - cx, z))
                if water is not None:
                    w = w * smoothstep(water + 0.2, water + 0.9, g)
                return extra * w, forest * w, ident

        if lift:
            base = max(at(height, cx, z) for z in (0.0, 2.0, 5.0))
            if water is not None:
                base = max(base, water)
            sc.cam[1] = base + self.cam_h
        self.T = tr.Terrain(height, tr.nature_material(overlay=overlay, **mat), canopy=canopy, water_level=water,
                            z_far=z_far, samples=samples)
        self.hf = height

    def render(self, water_color="#2f5f7a", calm=1.0, glitter=1.0, foam=0.0):
        sc = self.sc
        self.info = R.render(sc, self.T, self.models, water_color, calm, glitter, foam)
        for p, hgt, wd, lean, color, dark, alpha in self.plumes:
            dz = p[2] - sc.cam[2]
            if dz < 1:
                continue
            k = sc.f / dz
            px, py = sc.project(np.float32(p[0]), np.float32(p[1]), np.float32(p[2]))
            S.smoke_plume(sc, float(px), float(py), hgt * k, wd * k, lean, color, dark, alpha)

    def water_mask(self):
        m = np.zeros((H, W), bool)
        if self.info is not None and self.info.water.any():
            m[self.info.ri[self.info.water], self.info.ci[self.info.water]] = True
        return m

    def green_mask(self, max_dist=None):
        sc = self.sc
        m = np.isfinite(sc.depth) & ~sc.objmask & ~self.water_mask()
        c = sc.rgb
        m &= (c[..., 1] > c[..., 0] * 0.9) & (c[..., 1] > c[..., 2] * 1.05)
        if max_dist:
            m &= sc.depth < max_dist
        return m

    def mist(self, amount=0.4, near=200.0, far=3000.0, color=None, patchy=0.6):
        sc = self.sc
        fin = np.isfinite(sc.depth)
        d = np.where(fin, sc.depth, far * 1.5)
        t = smoothstep(near, far, d) * amount
        if patchy:
            t = t * (1 - patchy + patchy * 1.6 * sc.noise.screen(160, 3, stretch=3.5))
        c = hexrgb(color) if color else lerp(sc.pal["haze"], sc.pal["sky"][3], 0.5)
        sc.over(c, np.clip(t, 0, 1) * fin)

    def confetti(self, count=500, colors=("#e8b33a", "#d8452f", "#2f7fd0", "#f3f0e8", "#3aa860")):
        rng = self.rng
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for _ in range(count):
            x, y = rng.random() * W, rng.random() * H * 0.8
            s = 3 + rng.random() * 7
            a = rng.random() * PI
            c = hexrgb(colors[int(rng.integers(0, len(colors)))])
            dx, dy = math.cos(a) * s, math.sin(a) * s * 0.5
            pts = [(x - dx, y - dy), (x + dx * 0.2, y - dy * 0.2 - s * 0.4), (x + dx, y + dy),
                   (x - dx * 0.2, y + s * 0.4)]
            d.polygon(pts, fill=tuple(int(v * 255) for v in c) + (int(150 + rng.random() * 90),))
        layer = np.asarray(img, F32) / 255
        self.sc.over(layer[..., :3], layer[..., 3])

    def finish(self, grass=0, flowers=0, rain=0.0, slant=0.25, grass_len=(3, 24), grass_dist=None, **kw):
        sc = self.sc
        if grass or flowers:
            mask = self.green_mask(grass_dist)
            top = sc.hz + (H - sc.hz) * 0.12
            if grass:
                P.grass_strokes(sc, top, count=grass, mask=mask, length=grass_len)
            if flowers:
                P.flowers(sc, top, count=flowers, mask=mask)
        if rain:
            S.rain(sc, rain, slant)
        return P.finish(sc, **kw)


# --------------------------------------------------------------------------------------------
# Ground patterns (terrain overlays)
# --------------------------------------------------------------------------------------------


def frame(x, z, x0, z0, rot=0.0):
    dx, dz = x - x0, z - z0
    if not rot:
        return dx, dz
    c, s = math.cos(rot), math.sin(rot)
    return c * dx + s * dz, -s * dx + c * dz


def cover(d, e):
    """Anti-aliased coverage of the region d < 0 for footprint e."""
    return np.clip(0.5 - d / np.maximum(e, 1e-3), 0, 1)


def grazing(ctx):
    """Footprint along the view direction (ground is foreshortened at low angles)."""
    rel = np.maximum(ctx.sc.cam[1] - ctx.h, 0.3)
    return ctx.e * np.clip(ctx.dist / rel, 1, 80)


def mix(col, other, t):
    t = np.clip(np.asarray(t, F32), 0, 1)
    return lerp(col, other, t[:, None] if t.ndim else t)


def lawn(ctx, base="#5f8f3a", stripe=5.0, rot=0.0):
    lx, _ = frame(ctx.x, ctx.z, 0, 0, rot)
    s = (np.floor(lx / stripe) % 2) * 0.08 * smoothstep(stripe, stripe * 0.3, ctx.e)
    return hexrgb(base) * (0.88 + s + (ctx.v2 - 0.5) * 0.16 + (ctx.v1 - 0.5) * 0.12)[:, None]


def paving(ctx, base="#d6c8ae", tile=1.4, joint="#a39782"):
    ix = np.floor(ctx.x / tile)
    off = 0.5 * (ix % 2)
    iz = np.floor(ctx.z / tile + off)
    v = ctx.noise.cell_rand(ix, iz, 0)
    col = hexrgb(base) * (0.9 + 0.13 * v + (ctx.v2 - 0.5) * 0.1)[:, None]
    jx = (0.5 - np.abs(np.mod(ctx.x / tile, 1) - 0.5)) * tile
    jz = (0.5 - np.abs(np.mod(ctx.z / tile + off, 1) - 0.5)) * tile
    g = grazing(ctx)
    j = np.maximum(cover(jx - 0.03, ctx.e), cover(jz - 0.03, g)) * smoothstep(tile * 0.5, tile * 0.1, g)
    return mix(col, hexrgb(joint), j * 0.8)


def asphalt(ctx, base="#4a4c4f"):
    return hexrgb(base) * (0.9 + 0.12 * ctx.v2 + 0.06 * ctx.v1)[:, None]


FIELDS = {
    "mixed": ("#6f8f34", "#8ea040", "#a8a24c", "#c8b25a", "#7a6a44", "#5d7f2f", "#b9a659", "#93a24a"),
    "wheat": ("#c9a94e", "#d8b85a", "#b8983f", "#a88f45", "#c2a85a", "#8f9a45", "#d1b265"),
    "mustard": ("#d9c23a", "#e4cf45", "#c9b034", "#7f9a3a", "#6c8a34", "#d2bb3c"),
    "green": ("#5f8a2e", "#6f9a36", "#7fa640", "#567f2a", "#8aa84a", "#68902f"),
    "prairie": ("#d6b45a", "#c9a24a", "#b99a52", "#a5a055", "#d9be6c", "#8c8f4a", "#e0c070"),
    "dry": ("#a89462", "#b8a06a", "#9a8758", "#8a7a52", "#c2ad78", "#7c7a4a"),
}


def fields(ctx, palette="mixed", scale=60.0, rot=0.35, furrow=1.4, hedge="#4e5e2c", hedge_w=0.9, warp=0.5):
    n = ctx.noise
    cols = FIELDS.get(palette, palette)
    wx = n.fbm(ctx.x / 500, ctx.z / 500, 2) * scale * warp
    lx, lz = frame(ctx.x + wx, ctx.z, 0, 0, rot)
    sx, sz = scale, scale * 0.62
    ix, iz = np.floor(lx / sx), np.floor(lz / sz)
    h = n.cell_rand(ix, iz, 1)
    col = B.pick(cols, h) * (0.88 + 0.16 * ctx.v2 + 0.08 * (ctx.v1 - 0.5))[:, None]
    g = grazing(ctx)
    along = n.cell_rand(ix, iz, 2) > 0.5
    u = np.where(along, lx, lz)
    fe = np.where(along, ctx.e, g)
    fr = np.sin(u / furrow * 2 * PI) * smoothstep(furrow * 0.9, furrow * 0.25, fe)
    col = col * (1 + 0.09 * fr)[:, None]
    bx = (0.5 - np.abs(np.mod(lx / sx, 1) - 0.5)) * sx
    bz = (0.5 - np.abs(np.mod(lz / sz, 1) - 0.5)) * sz
    edge = np.maximum(cover(bx - hedge_w, ctx.e), cover(bz - hedge_w, g))
    if hedge:
        col = mix(col, hexrgb(hedge) * (0.85 + 0.3 * ctx.v2)[:, None], edge * 0.85)
    return col


def strip(ctx, x0, z0, rot, half_w):
    """Coordinates along/across a straight strip, its coverage and the footprint used."""
    lx, lz = frame(ctx.x, ctx.z, x0, z0, rot)
    foot = np.sqrt(ctx.e * grazing(ctx))
    return lx, lz, cover(np.abs(lz) - half_w, foot), foot


def road(ctx, col, x0, z0, rot, half_w=7.0, lanes=2, dash=True, shoulder="#9a8f78"):
    lx, lz, c, foot = strip(ctx, x0, z0, rot, half_w)
    sh = cover(np.abs(lz) - half_w - 1.6, foot) * (1 - c)
    col = mix(col, hexrgb(shoulder) * (0.9 + 0.15 * ctx.v2)[:, None], sh)
    col = mix(col, asphalt(ctx), c)
    edge = cover(np.abs(np.abs(lz) - half_w + 0.5) - 0.1, foot)
    col = mix(col, hexrgb("#e8e6dc"), edge * c * 0.9)
    if dash and lanes > 1:
        w = half_w * 2 / lanes
        for k in range(1, lanes):
            off = -half_w + k * w
            ln = cover(np.abs(lz - off) - 0.08, foot) * (np.mod(lx, 12.0) < 6.0) * smoothstep(3.0, 0.5, foot)
            col = mix(col, hexrgb("#f0eee6"), ln * 0.9)
    return col


def ballast_bed(ctx, col, x0, z0, rot, half_w=3.2):
    _, _, c, _ = strip(ctx, x0, z0, rot, half_w)
    return mix(col, hexrgb("#8a8174") * (0.85 + 0.25 * ctx.v2)[:, None], c)


def ellipse_r(ctx, x0, z0, a, b):
    return np.sqrt(((ctx.x - x0) / a) ** 2 + ((ctx.z - z0) / b) ** 2)


# --------------------------------------------------------------------------------------------
# Small builders used only by scenes
# --------------------------------------------------------------------------------------------


def block(x, y, z, width=80.0, depth=24.0, height=24.0, rot=0.0, wall="#e8e2d6", glass="#3a4a5a", sx=3.4, sy=3.6,
          wx=0.55, wy=0.5, lit=0.0, accent="#b8b2a6", portico=True, s=1.0):
    """A modern civic block: punched windows, roof plant, an entrance canopy on slender posts."""
    W2, D2 = width / 2, depth / 2

    def local(px, py, pz):
        body = box(px, py - height / 2, pz, W2, height / 2, D2)
        cap = box(px, py - height - 0.4, pz, W2 + 0.4, 0.4, D2 + 0.4)
        plant = box(px - W2 * 0.3, py - height - 2.2, pz, min(6.0, W2 * 0.2), 1.8, min(4.0, D2 * 0.4))
        parts = [(np.minimum(body, cap), 0), (plant, 1)]
        if portico:
            slab = box(px, py - 4.6, pz - D2 - 4, min(12.0, W2 * 0.4), 0.35, 4)
            posts = box(np.abs(px) - min(11.0, W2 * 0.37), py - 2.2, pz - D2 - 7.4, 0.3, 2.2, 0.3)
            steps = box(px, py - 0.25, pz - D2 - 1.5, min(14.0, W2 * 0.45), 0.25, 1.5)
            parts += [(slab, 1), (np.minimum(posts, steps), 1)]
        return U(*parts)

    mats = [Mat(windows(wall, glass=glass, sx=sx, sy=sy, wx=wx, wy=wy, lit_frac=0.55, day_lit=lit), spec=0.1),
            Mat(stone(accent, 0.05, 2.0), spec=0.08)]
    return model(local, x, y, z, s, rot, (0, height / 2, -2), math.hypot(W2 + 4, height / 2 + 3) + 8, mats, step=0.85)


def grain_elevator(x, y, z, s=1.0, rot=0.0, n=3, color="#c94a3a"):
    """Prairie grain elevator: a tall gabled timber bin with a head house, beside a row of steel bins."""

    def local(px, py, pz):
        bin_ = box(px, py - 13, pz, 5.0, 13, 5.0)
        head = box(px, py - 29, pz, 2.4, 3, 3.5)
        roof = gable(px, py - 26, pz, 5.4, 2.6, 5.4)
        hroof = gable(px, py - 32, pz, 2.7, 1.4, 3.8)
        annex = box(px - 8.5, py - 5, pz, 3.5, 5, 4.0)
        ar = gable(px - 8.5, py - 10, pz, 3.8, 1.6, 4.2)
        bx = rep_lim(px - 18, 7.5, -(n - 1), 0)
        bins = np.minimum(cyl(bx, py - 6, pz, 3.2, 6), cone(bx, py - 13.2, pz, 3.3, 0.3, 1.2))
        wood = np.minimum(np.minimum(bin_, head), annex)
        return U((wood, 0), (np.minimum(np.minimum(roof, hroof), ar), 1), (bins, 2))

    mats = [Mat(stone(color, 0.08, 0.6), spec=0.05), Mat("#6d6f72", spec=0.2), B.TIN]
    return model(local, x, y, z, s, rot, (-8, 14, 0), 36, mats, step=0.8)


def fence(x, y, z, length=600.0, h=3.2, rot=0.0, lights=True):
    """Border fence: angle-iron posts, wire strands and floodlight poles."""

    def local(px, py, pz):
        inside = np.abs(px) - length / 2
        post = np.maximum(box(rep(px, 3.0), py - h / 2, pz, 0.06, h / 2, 0.06), inside)
        wires = np.maximum(box(px, rep_lim(py - h * 0.5, h / 6, -2, 2), pz, length / 2, 0.012, 0.012), inside)
        top = np.maximum(box(px, py - h - 0.25, rep(pz + 0.3, 0.6), length / 2, 0.25, 0.012), inside)
        top = np.maximum(top, np.abs(pz + 0.3) - 0.62)
        parts = [(post, 0), (np.minimum(wires, top), 0)]
        if lights:
            lp = rep(px - 15, 60.0)
            pole = np.maximum(cyl(lp, py - 4.5, pz - 2.0, 0.1, 4.5), inside)
            lamp = np.maximum(box(lp, py - 9.1, pz - 1.7, 0.35, 0.18, 0.3), inside)
            parts += [(pole, 0), (lamp, 1)]
        return U(*parts)

    mats = [Mat("#55595e", spec=0.3), Mat("#fff6d8", emit="#ffe9b0")]
    return model(local, x, y, z, 1.0, rot, (0, h, 0), length / 2 + 4, mats, step=0.7)


def watchtower(x, y, z, h=10.0):
    def local(px, py, pz):
        legs = box(np.abs(px) - 1.6, py - h / 2, np.abs(pz) - 1.6, 0.12, h / 2, 0.12)
        cabin = box(px, py - h - 1.2, pz, 2.2, 1.2, 2.2)
        win = box(px, py - h - 1.3, pz, 2.3, 0.45, 1.6)
        roof = gable(px, py - h - 2.4, pz, 2.6, 1.0, 2.6)
        return U((legs, 0), (np.maximum(cabin, -win), 1), (roof, 2))

    return model(local, x, y, z, 1.0, 0.0, (0, h * 0.6, 0), h * 0.7 + 3,
                 [Mat("#5a5e62"), Mat(stone("#b5a88a", 0.06, 1.0)), Mat("#6a5a48")], step=0.8)


def plinth(x, y, z, w=0.28, h=0.35):
    def local(px, py, pz):
        return box(px, py - h / 2, pz, w, h / 2, w), np.zeros(px.shape, np.int16)

    return model(local, x, y, z, 1.0, 0.3, (0, h / 2, 0), w * 2 + h,
                 [Mat(stone("#2b2724", 0.04, 8.0), spec=0.5, shine=60, gloss=0.3)])


def table(x, y, z, w=0.9, d=0.9, h=0.75):
    def local(px, py, pz):
        top = box(px, py - h + 0.03, pz, w / 2, 0.03, d / 2)
        legs = box(np.abs(px) - w / 2 + 0.06, py - (h - 0.06) / 2, np.abs(pz) - d / 2 + 0.06, 0.03, (h - 0.06) / 2, 0.03)
        return np.minimum(top, legs), np.zeros(px.shape, np.int16)

    return model(local, x, y, z, 1.0, 0.0, (0, h / 2, 0), max(w, d) + h,
                 [Mat(stone("#6a4a30", 0.08, 3.0), spec=0.3, shine=40, gloss=0.1)])


def stupa_small(x, y, z, s=0.22):
    return M.stupa(x, y, z, s=s, toranas=False, mat=Mat(stone("#f1ede4", 0.04, 1.0), spec=0.1))


# --------------------------------------------------------------------------------------------
# Shared landscape pieces
# --------------------------------------------------------------------------------------------


def backdrop(n, x, z, e, kind="hills", z0=2200.0, amp=None):
    if kind == "hills":
        return tr.hills(n, x, z, e, amp or 90, 1100, 5, weight=tr.band(z, z0, 1e9, 700))
    if kind == "low":
        return tr.hills(n, x, z, e, amp or 35, 900, 4, weight=tr.band(z, z0, 1e9, 600))
    if kind == "mountains":
        return tr.mountains(n, x, z, e, amp or 1600, 2600, z0=z0 + 2000, soft=1800)
    if kind == "himalaya":
        return tr.mountains(n, x, z, e, amp or 4200, 3600, z0=z0 + 4000, soft=2500, sharp=1.9)
    return np.zeros(np.broadcast(x, z).shape, F32)


def treeline(n, z0, z1, density=0.55, crown=7.0, tree_h=14.0, scale=260.0, xmask=None):
    def canopy(x, z, e, g):
        m = tr.band(z, z0, z1, 40) * smoothstep(density - 0.15, density + 0.05,
                                                n.fbm(x / scale, z / scale, 3) * 0.5 + 0.5)
        if xmask is not None:
            m = m * xmask(x, z)
        return tr.forest_canopy(n, x, z, e, m, crown, tree_h)
    return canopy


def bump_rocks(n, x, z, scale=14.0, amt=5.0, thresh=0.32):
    """Rounded boulders (domes) scattered on cellular noise."""
    d, ident = n.worley(x / scale, z / scale, 0.9)
    return np.sqrt(np.clip(1 - (d / thresh) ** 2, 0, 1)) * amt * (0.5 + ident) * (ident > 0.45)


def light(time, front=False):
    """Sun azimuth and elevation. By default the sun is behind the viewer so subjects are lit; ``front`` puts it
    in the frame for backlit, silhouetted scenes."""
    el = EL.get(time, 34)
    if front:
        return -25.0, el
    return (150.0 if time in ("golden", "dusk", "dawn") else 200.0), el


def along(x0, z0, rot, d):
    """Point ``d`` metres along a line through (x0, z0) heading ``rot`` (local +x of a rotated model)."""
    return x0 + math.cos(rot) * d, z0 + math.sin(rot) * d


# --------------------------------------------------------------------------------------------
# Monuments and civic buildings
# --------------------------------------------------------------------------------------------


def monument(seed, build, time="summer", setting="lawn", clouds="fair", dist_k=2.1, cam_k=0.5, sun_az=205.0,
             sun_el=None, trees="broad", fov=50.0, back="hills", rays=0.0, horizon=0.6, x_off=0.0, dry=0.0,
             flowers=0, grass=3000, extra=None, city=False, mist=0.0, water_color="#3a6a78", fog=None, haze=None,
             cam_min=2.5, cam_h=None):
    probe = build(0, 0, 0)
    r, c = probe.r, probe.c
    cam_h = cam_h or max(cam_min, float(c[1]) * cam_k)
    # Step back until the top (about twice the probe centre height) sits inside the sky band with some margin.
    top = 2.0 * float(c[1])
    f = (W / 2) / math.tan(math.radians(fov) / 2)
    fit = (top - cam_h) / (0.82 * horizon * H / f) if top > cam_h else 0.0
    dist = max(r * dist_k + 10, fit)
    st = Stage(seed, time, horizon=horizon, cam_h=cam_h, fov=fov, sun_az=sun_az, sun_el=sun_el or EL.get(time, 34),
               fog=fog, haze=haze)
    st.sky(clouds, rays=rays)
    n = st.n
    zc = dist - float(c[2])
    xo = x_off
    gy = 0.0
    water = None
    near_edge = max(zc - r * 0.9, 20)

    def micro(x, z, e):
        return tr.hills(n, x, z, e, 0.35, 45, 2)

    if setting == "garden_pool":
        gy = 0.5
        pool_end = zc - r * 0.62
        water = 0.0

        def height(x, z, e):
            ch = smoothstep(7.8, 7.1, np.abs(x - xo)) * smoothstep(10, 12, z) * smoothstep(pool_end + 2, pool_end, z)
            return gy + micro(x, z, e) * 0.2 - ch * 1.1 + backdrop(n, x, z, e, back, zc + r + 1500)

        def overlay(ctx, col):
            ax = np.abs(ctx.x - xo)
            garden = (ctx.z > 0) & (ctx.z < zc + r) & (ax < r * 2.2)
            col = mix(col, lawn(ctx, stripe=4.0), garden * 0.8)
            path = (((ax > 7.6) & (ax < 12.5)) | ((ax < 3) & (ctx.z > pool_end - 2))) & (ctx.z > 5) & (ctx.z < zc + 20)
            cross = (np.abs(ctx.z - pool_end * 0.5) < 4.5) & (ax < r * 1.6) & (ax > 7.6)
            return mix(col, paving(ctx, "#d9cbb3", 1.1), path | cross)

        rows = int(max(4, (pool_end - 30) / 16))
        for sx in (-1, 1):
            st.add(B.grove(xo + sx * 17, gy, 30 + rows * 8, nx=1, nz=rows, spacing=16, h=9, kind="poplar",
                           seed=seed + sx, density=1.0, jitter=0.05))
            st.add(B.grove(xo + sx * (r * 1.2 + 30), gy, zc - r * 0.4, nx=3, nz=5, spacing=13, h=15, kind="broad",
                           seed=seed + 3 + sx))
    elif setting == "sarovar":
        gy = 1.2
        water = 1.0
        pool_x, pool_z1 = r * 2.2, zc + r * 1.3

        def height(x, z, e):
            inside = (smoothstep(pool_x + 1, pool_x - 1, np.abs(x - xo)) * smoothstep(6, 8, z)
                      * smoothstep(pool_z1 + 1, pool_z1 - 1, z))
            return gy + 0.2 - inside * 3.2 + backdrop(n, x, z, e, "low", zc + r + 900)

        def overlay(ctx, col):
            return mix(col, paving(ctx, "#ece6da", 1.2, "#c9c0b0"), ctx.z < pool_z1 + 25)

        walls = ("#f2ece0", "#efe6d6", "#e9dfcc", "#f5efe4")
        st.add(B.old_town(xo, gy, pool_z1 + 26, nx=int(pool_x * 2.4 / 11), nz=2, cell=11, hmin=8, hmax=15, domes=0.45,
                          seed=seed, walls=walls))
        for sx in (-1, 1):
            st.add(B.old_town(xo + sx * (pool_x + 14), gy, (pool_z1 + 10) / 2, nx=2, nz=max(2, int(pool_z1 / 11)),
                              cell=11, hmin=8, hmax=14, domes=0.4, seed=seed + 7 * sx, walls=walls))
        grass = 0
    elif setting == "waterfront":
        gy = 2.0
        water = 0.0
        quay = zc - r * 0.55

        def height(x, z, e):
            land = smoothstep(quay - 2, quay, z)
            return -5 + land * (gy + 5) + backdrop(n, x, z, e, "low", zc + 1500)

        def overlay(ctx, col):
            return mix(col, paving(ctx, "#cfc3ad", 1.6), ctx.z < zc + r * 3)

        st.add(B.old_town(xo - r * 1.4 - 60, gy, zc + r * 0.8, nx=6, nz=3, cell=16, hmin=12, hmax=30, domes=0.2,
                          seed=seed))
        st.add(M.classical(xo + r * 1.4 + 50, gy, zc + r * 0.9, width=70, depth=24, height=26, cols=6, dome=12,
                           mat=Mat(windows("#d9c3a2", glass="#3e3a38", sx=3.2, sy=4.0, wx=0.4, wy=0.55)),
                           dome_mat=Mat(stone("#b04a35", 0.06, 1.0), spec=0.2)))
        kinds = ("fishing", "ferry", "fishing", "country")
        cols = ("#2f6fa8", "#c8452f", "#2f8a5f", "#e0b23a")
        for i in range(5):
            bx = xo + (st.rng.random() - 0.5) * r * 3.5
            bz = 18 + st.rng.random() * max(quay - 40, 10)
            st.add(B.boat(bx, 0, bz, rot=st.rng.random() * PI, kind=kinds[i % 4], L=10 + st.rng.random() * 8,
                          color=cols[i % 4], seed=i))
        grass = 0
    elif setting in ("plaza", "urban"):
        pw = r * (0.9 if setting == "plaza" else 0.6)

        def height(x, z, e):
            return micro(x, z, e) * 0.3 + backdrop(n, x, z, e, back, zc + r + 1600)

        def overlay(ctx, col):
            ax = np.abs(ctx.x - xo)
            plaza = (ax < pw) & (ctx.z > near_edge - 40) & (ctx.z < zc + r)
            avenue = (ax < max(6.0, r * 0.08)) & (ctx.z < zc)
            lawns = (ax < r * 3) & (ctx.z < zc + r * 1.4)
            col = mix(col, lawn(ctx, stripe=6.0), lawns * 0.85)
            col = mix(col, paving(ctx, "#d4c7b0", 1.8), plaza | avenue)
            if setting == "urban":
                col = road(ctx, col, 0, near_edge - 55, 0.0, half_w=8, lanes=2)
            return col

        for sx in (-1, 1):
            st.add(B.grove(xo + sx * (pw + 18), 0, (near_edge + 10) / 2 + 20, nx=1, nz=max(3, int(near_edge / 22)),
                           spacing=22, h=13, kind=trees if trees in ("broad", "conifer", "poplar") else "broad",
                           seed=seed + sx, density=0.95))
        if city or setting == "urban":
            st.add(B.city(xo, 0, zc + r + 420, nx=14, nz=3, cell=46, hmin=16, hmax=90, seed=seed, peak=0.3,
                          styles=("office", "flats", "glass"), lit=lit_for(time)))
    elif setting == "river":
        gy = 4.0
        water = 0.0
        bank = zc - r * 0.8

        def height(x, z, e):
            steps = tr.terraces(np.clip((z - (bank - 24)) / 24, 0, 1) * gy, 0.45, 0.6)
            land = smoothstep(bank - 26, bank - 24, z)
            return -3 + land * (steps + 3) + micro(x, z, e) * land + backdrop(n, x, z, e, back, zc + r + 1500)

        def overlay(ctx, col):
            ghat = (ctx.z > bank - 26) & (ctx.z < bank + 2)
            return mix(col, paving(ctx, "#c9b393", 0.9), ghat)

        for i in range(4):
            st.add(B.boat(xo + (st.rng.random() - 0.5) * r * 2.5, 0, 25 + st.rng.random() * max(bank - 60, 10),
                          rot=st.rng.random() * PI, kind="country", L=9 + st.rng.random() * 4, seed=i))
        st.add(B.grove(xo - r * 1.6 - 20, gy, bank + 30, nx=3, nz=3, spacing=12, h=14, seed=seed))
        st.add(B.grove(xo + r * 1.6 + 20, gy, bank + 40, nx=3, nz=3, spacing=12, h=15, seed=seed + 1))
        grass = 0
    else:  # lawn, hills, desert, mountain
        rocks = setting == "hills"

        def boulders(x, z):
            # Clear of the monument and of the camera's foreground, where a single boulder would fill the frame.
            w = smoothstep(r * 0.9, r * 1.5, np.hypot(x - xo, z - zc)) * smoothstep(near_edge * 0.45, near_edge * 0.85, z)
            return (bump_rocks(n, x, z, 24, 5.5) + 0.55 * bump_rocks(n, x + 311, z - 173, 9, 2.6)) * w

        def height(x, z, e):
            h = micro(x, z, e)
            if setting in ("hills", "mountain", "desert"):
                rough = smoothstep(r * 1.2, r * 2.0, np.abs(x - xo)) + smoothstep(zc + r, zc + r * 2.5, z)
                h = h + tr.hills(n, x, z, e, 30, 260, 4) * np.clip(rough, 0, 1)
            if rocks:
                h = h + boulders(x, z)
            k = "mountains" if setting == "mountain" else back
            return h + backdrop(n, x, z, e, k, zc + r + 1200)

        def overlay(ctx, col):
            if setting == "lawn":
                ax = np.abs(ctx.x - xo)
                col = mix(col, lawn(ctx, stripe=5.0), ((ax < r * 2.5) & (ctx.z < zc + r * 1.5)) * 0.8)
                path = (ax < max(3.0, r * 0.06)) & (ctx.z < zc)
                apron = np.hypot(ctx.x - xo, (ctx.z - zc) * 0.8) < r * 0.75
                col = mix(col, paving(ctx, "#d6c8ae", 1.3), path | apron)
            if rocks:
                granite = B.pick(("#a8836a", "#8f7d70", "#b8946e", "#9a8a7c"), ctx.v2) * (0.85 + 0.25 * ctx.v2)[:, None]
                col = mix(col, granite, smoothstep(0.2, 0.9, boulders(ctx.x, ctx.z)))
            return col

        if trees in ("broad", "mixed", "palm"):
            for sx in (-1, 1):
                st.add(B.grove(xo + sx * (r * 1.3 + 22), 0, zc - r * 0.3, nx=3, nz=4, spacing=13, h=14,
                               kind="broad", seed=seed + 5 + sx, density=0.75))
        if trees == "palm":
            for k, (px_, pz_) in enumerate(((-r * 0.9 - 14, near_edge * 0.45), (r * 0.8 + 16, near_edge * 0.6))):
                st.add(PR.palm(xo + px_, 0, pz_, h=13, seed=k))
        if trees == "conifer":
            for sx in (-1, 1):
                st.add(B.grove(xo + sx * (r * 1.3 + 22), 0, zc - r * 0.2, nx=3, nz=4, spacing=10, h=16,
                               kind="conifer", seed=seed + 2 + sx))
        if setting == "desert":
            dry = max(dry, 0.85)
            grass = 0

    canopy = None
    if setting not in ("waterfront", "sarovar"):
        canopy = treeline(n, zc + r * 1.6 + 60, zc + r * 1.6 + 900, 0.5)
    snow = 1500 if back in ("mountains", "himalaya") or setting == "mountain" else None
    st.ground(height, overlay=overlay, water=water, canopy=canopy, dryness=dry, sand_band=None, snow_line=snow)
    st.add(build(xo, gy, zc))
    if extra:
        st.add(extra(st, xo, gy, zc, r))
    st.render(water_color=water_color, calm=2.0 if setting in ("garden_pool", "sarovar") else 1.0)
    if mist:
        st.mist(mist, near=zc + r, far=zc + 4000)
    return st.finish(grass=grass, flowers=flowers)


# --------------------------------------------------------------------------------------------
# Landscapes
# --------------------------------------------------------------------------------------------


def himalaya(seed, time="morning", chorten=True, village=True, clouds="fair", terraced=True, mist=0.25, backlit=False):
    az, el = light(time, backlit)
    st = Stage(seed, time, horizon=0.56, cam_h=26.0, fov=54, sun_az=az if backlit else 130.0, sun_el=el)
    st.sky(clouds, bottom=0.3)
    n = st.n

    def river_x(z):
        return -170 + tr.meander(n, z, 0, 260, 2200)

    def height(x, z, e):
        rx = river_x(z)
        side = np.abs(x - rx)
        # Valley walls level off so the ridgelines stay well below the top of the frame and the peaks show.
        h = 240 * np.tanh((side / 620) ** 1.7 * 170 / 240) + tr.hills(n, x, z, e, 40, 300, 4) * smoothstep(40, 300, side)
        h = h + tr.channel(x, rx, 22, 3.5)
        if terraced:
            near = smoothstep(500, 300, z) * smoothstep(30, 90, side)
            h = lerp(h, tr.terraces(h, 2.2, 0.7), near)
        h = h + tr.hills(n, x, z, e, 380, 1600, 5, weight=tr.band(z, 1800, 1e9, 900))
        return h + backdrop(n, x, z, e, "himalaya", 2500, amp=1500)

    def overlay(ctx, col):
        near = (ctx.z < 520) & (ctx.ny > 0.82) & (ctx.g < 120)
        return mix(col, fields(ctx, "green", scale=22, rot=0.8, hedge="#7a6a48", hedge_w=0.5), near * 0.7)

    def canopy(x, z, e, g):
        m = tr.band(g, 120, 1400, 120) * smoothstep(0.45, 0.62, n.fbm(x / 500, z / 500, 3) * 0.5 + 0.5)
        return tr.forest_canopy(n, x, z, e, m, 6.0, 16)

    st.ground(height, overlay=overlay, water=1.0, canopy=canopy, snow_line=2300,
              palette=dict(forest=["#1d3a26", "#2a4a2e", "#3c5c34", "#4e6c3c"]))
    if village:
        vx, vz = -40, 360
        st.add(B.village(vx, at(height, vx, vz) - 0.5, vz, nx=6, nz=3, cell=13, seed=seed, flat=0.7,
                         walls=("#efe9dc", "#e8dcc4", "#d9c7a6", "#f2eee6")))
    if chorten:
        cx, cz = 34, 95
        st.add(stupa_small(cx, at(height, cx, cz), cz, 0.2))
    st.add(B.grove(70, at(height, 70, 150), 150, nx=3, nz=2, spacing=9, h=15, kind="conifer", seed=seed))
    st.render(water_color="#5f8f9a")
    if mist:
        st.mist(mist, near=1500, far=9000)
    return st.finish(grass=2500, grass_dist=300)


def lake_valley(seed, time="morning", region="kashmir", clouds="fair"):
    canada = region == "canada"
    st = Stage(seed, time, horizon=0.6, cam_h=5.0, fov=52, sun_az=-35, sun_el=EL.get(time, 30))
    st.sky(clouds, bottom=0.36)
    n = st.n

    def shore(x):
        return 900 + n.fbm(x / 600, np.full_like(x, 2.2), 3) * 350

    def height(x, z, e):
        far = shore(x)
        lake = smoothstep(18, 30, z) * smoothstep(far + 30, far - 30, z)
        bank = smoothstep(260, 420, np.abs(x)) * smoothstep(far * 0.4, far * 0.1, z)
        h = 1.2 + tr.hills(n, x, z, e, 2.0, 80, 3) - lake * (1 - bank) * 4.5
        h = h + tr.hills(n, x, z, e, 260, 900, 5, weight=tr.band(z, 1500, 1e9, 400))
        return h + backdrop(n, x, z, e, "mountains", 1500 if canada else 2200, amp=2300 if canada else 2600)

    def canopy(x, z, e, g):
        m = tr.band(g, 3, 1300 if canada else 900, 80) * smoothstep(0.35, 0.5, n.fbm(x / 400, z / 400, 3) * 0.5 + 0.5)
        return tr.forest_canopy(n, x, z, e, m, 5.0 if canada else 7.0, 18 if canada else 14)

    pal = dict(forest=["#173524", "#1f4330", "#2c5838", "#3d6a42"]) if canada else None
    st.ground(height, water=0.0, canopy=canopy, snow_line=1700 if canada else 1900, palette=pal)
    if canada:
        st.add(B.grove(-70, 1.2, 45, nx=3, nz=3, spacing=8, h=20, kind="conifer", seed=seed))
        st.add(B.grove(85, 1.2, 70, nx=3, nz=4, spacing=8, h=22, kind="conifer", seed=seed + 1))
        st.add(B.boat(-12, 0, 70, rot=0.5, kind="country", L=5.5, B=1.0, seed=2, color="#c8452f"))
        wc = "#3f8f98"
    else:
        st.add(B.grove(-55, 1.2, 40, nx=2, nz=2, spacing=14, h=17, kind="broad", mat=B.MAPLE, seed=seed))
        st.add(B.grove(60, 1.2, 60, nx=2, nz=4, spacing=7, h=18, kind="poplar", seed=seed + 1))
        for i, (bx, bz) in enumerate(((-90, 210), (-58, 230), (-26, 245))):
            st.add(B.boat(bx, 0, bz, rot=0.15, kind="houseboat", L=26, B=5.5, seed=i))
        st.add(B.boat(14, 0, 60, rot=0.9, kind="country", L=7.0, B=1.4, seed=5))
        wc = "#4a6f7a"
    st.render(water_color=wc, calm=2.5, glitter=0.6)
    return st.finish(grass=2500, flowers=0 if canada else 200, grass_dist=120)


def misty_hills(seed, time="morning", tea=False, train=False, village=True, mist=0.55, clouds="fair"):
    st = Stage(seed, time, horizon=0.58, cam_h=45.0 if tea else 40.0, fov=52, sun_az=150.0, sun_el=EL.get(time, 26))
    st.sky(clouds, bottom=0.36)
    n = st.n
    zt, hb = 120.0, 6.0

    def base(x, z, e):
        # Tea estates are seen across a gentler valley so the far ridges sit under the sky, not over it.
        h = (tr.hills(n, x, z, e, 60 if tea else 90, 260, 5)
             + tr.hills(n, x, z, e, 200 if tea else 380, 900, 5, weight=tr.band(z, 500, 1e9, 300)))
        return h + backdrop(n, x, z, e, "mountains", 2500, amp=1200)

    def height(x, z, e):
        h = base(x, z, e)
        if tea:
            h = h + (0.5 + 0.5 * np.cos(h / 1.05 * 2 * PI)) ** 2 * 0.55 * smoothstep(700, 400, z)
        if train:
            h = lerp(h, np.full_like(h, hb), smoothstep(14, 5, np.abs(z - zt)))
        return h

    def overlay(ctx, col):
        if tea:
            phase = 0.5 + 0.5 * np.cos(ctx.g / 1.05 * 2 * PI)
            bush = B.pick(("#2f5f2a", "#3f6f30", "#4f7f36"), ctx.v2) * (0.75 + 0.45 * phase)[:, None]
            col = mix(col, bush, smoothstep(700, 400, ctx.z) * smoothstep(0.995, 0.97, ctx.ny))
        if train:
            col = ballast_bed(ctx, col, 0, zt, 0.0, 3.4)
        return col

    def canopy(x, z, e, g):
        near = 0.35 if tea else 0.0
        m = smoothstep(0.42 + near, 0.55 + near, n.fbm(x / 300, z / 300, 3) * 0.5 + 0.5) * smoothstep(60, 200, z)
        return tr.forest_canopy(n, x, z, e, m, 6.0, 15)

    st.ground(height, overlay=overlay, canopy=canopy)
    if train:
        st.add(B.track(0, hb, zt, length=900, gauge=0.61))
        st.add(B.train(-20, hb, zt, s=0.55, cars=4, livery="icf", seed=seed))
    if village:
        vx, vz = 160, 420
        st.add(B.village(vx, at(height, vx, vz) - 0.5, vz, nx=5, nz=3, cell=12, seed=seed, flat=0.1))
    if tea:
        st.add(B.grove(-90, at(height, -90, 160), 160, nx=4, nz=3, spacing=22, h=18, kind="poplar", seed=seed,
                       density=0.5))
    st.render()
    st.mist(mist, near=250, far=4000)
    return st.finish(grass=1500, grass_dist=150)


def paddies(seed, time="monsoon", rain=0.35, palms=True, village=True, clouds=None):
    st = Stage(seed, time, horizon=0.6, cam_h=2.4, fov=52, sun_az=-30, sun_el=EL.get(time, 40))
    st.sky(clouds or ("overcast" if time == "monsoon" else "fair"), bottom=0.42)
    n = st.n
    cw, cd = 22.0, 14.0

    def height(x, z, e):
        wx = n.fbm(x / 200, z / 200, 2) * 8
        u, v = (x + wx) / cw, z / cd
        bx = (0.5 - np.abs(np.mod(u, 1) - 0.5)) * cw
        bz = (0.5 - np.abs(np.mod(v, 1) - 0.5)) * cd
        bund = smoothstep(0.7, 0.2, np.minimum(bx, bz)) * 0.32
        flooded = n.cell_rand(np.floor(u), np.floor(v), 0) < 0.6
        floor = np.where(flooded, -0.06, 0.05)
        h = floor + bund + tr.hills(n, x, z, e, 0.04, 6, 2)
        h = h * smoothstep(3000, 2500, z) + tr.hills(n, x, z, e, 3, 200, 3) * smoothstep(2500, 3000, z)
        return h + backdrop(n, x, z, e, "hills", 3200, amp=160)

    def overlay(ctx, col):
        rice = B.pick(("#6f9a3a", "#7fab42", "#8fb84a", "#5f8a32"), ctx.v2) * (0.9 + 0.15 * ctx.v1)[:, None]
        g = grazing(ctx)
        rows = np.sin(ctx.x * 2 * PI / 0.35) * smoothstep(0.3, 0.1, ctx.e)
        rice = rice * (1 + 0.1 * rows)[:, None]
        col = mix(col, rice, ctx.g < 0.12)
        bundc = hexrgb("#7a6a4a") * (0.85 + 0.3 * ctx.v2)[:, None]
        return mix(col, mix(bundc, rice, 0.35), (ctx.g > 0.15) * smoothstep(2.0, 0.6, g) * (ctx.z < 2500))

    st.ground(height, overlay=overlay, water=0.0, canopy=treeline(n, 700, 2600, 0.45, crown=5.0, tree_h=16),
              sand_band=None)
    if palms:
        for k, (px_, pz_) in enumerate(((-22, 34), (28, 58), (-46, 95), (60, 140), (-12, 180))):
            st.add(PR.palm(px_, 0.3, pz_, h=11 + (k % 3) * 2, lean=0.12 + 0.05 * (k % 2), seed=k))
    if village:
        st.add(B.village(140, 0.2, 520, nx=6, nz=3, cell=13, seed=seed, flat=0.2))
    st.render(water_color="#6f8a8e", calm=1.6, glitter=0.5)
    return st.finish(grass=1500, rain=rain, grass_dist=60)


def farmland(seed, time="summer", crop="mixed", village=True, silos=False, train=False, border=False, canal=False,
             clouds="fair", cam_h=7.0, trees=True, pylons=False, backlit=False):
    az, el = light(time, backlit)
    st = Stage(seed, time, horizon=0.6, cam_h=cam_h, fov=52, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.44)
    n = st.n
    zt, trot = 120.0, -0.16
    fz = 45.0

    def tdist(x, z):
        return np.abs(frame(x, z, 0, zt, trot)[1])

    def height(x, z, e):
        h = tr.hills(n, x, z, e, 6 if not border else 1.5, 320, 4)
        if canal:
            h = h + tr.channel(x, -25 + tr.meander(n, z, 0, 30, 900), 5, 2.4)
        if train:
            h = lerp(h, np.full_like(h, 0.8), smoothstep(12, 4, tdist(x, z)))
        return h + backdrop(n, x, z, e, "low", 3000)

    def overlay(ctx, col):
        col = mix(col, fields(ctx, crop, scale=70 if crop != "prairie" else 130, rot=0.2), smoothstep(3500, 2500, ctx.z))
        if train:
            col = ballast_bed(ctx, col, 0, zt, trot, 3.5)
        if village:
            col = road(ctx, col, -150, 240, 1.15, half_w=2.6, lanes=1, shoulder="#a8946a")
        if border:
            col = mix(col, hexrgb("#8a7a5a") * (0.9 + 0.2 * ctx.v2)[:, None], np.abs(ctx.z - fz) < 8)
        return col

    canopy = treeline(n, 300, 3000, 0.62, crown=8, tree_h=13) if trees else None
    st.ground(height, overlay=overlay, water=-1.2 if canal else None, canopy=canopy, sand_band=None)
    if village:
        vx, vz = -130, 300
        st.add(B.village(vx, at(height, vx, vz), vz, nx=6, nz=3, cell=13, seed=seed))
    if trees:
        spots = ((90, 85, 2), (-70, 160, 1), (40, 230, 1), (150, 330, 3), (-260, 420, 2), (230, 520, 2))
        for k, (tx, tz, nn) in enumerate(spots):
            if train and tdist(np.float32(tx), np.float32(tz)) < 18:
                continue
            st.add(B.grove(tx, at(height, tx, tz), tz, nx=nn, nz=1 + (nn > 1), spacing=11, h=13 + (k % 3) * 2,
                           kind="broad", seed=seed + k, density=0.9))
    if silos:
        gx, gz = 70, 260
        st.add(grain_elevator(gx, at(height, gx, gz), gz, s=1.2, color=("#c94a3a", "#d9c8a0", "#7a8c9a")[seed % 3]))
    if train:
        st.add(B.track(0, 0.8, zt, length=1600, rot=trot))
        tx_, tz_ = along(0, zt, trot, 10 * 23.2 / 2 - 60)
        st.add(B.train(tx_, 0.8, tz_, cars=9, livery="freight", seed=seed, loco="loco", rot=trot + PI))
    if border:
        st.add(fence(0, 0, fz, length=900))
        st.add(watchtower(14, 0, fz + 9, 11))
    if pylons:
        for k in range(4):
            px_, pz_ = -120 + k * 140, 260 + k * 160
            st.add(B.pylon(px_, at(height, px_, pz_), pz_, rot=0.6))
    st.render()
    return st.finish(grass=3500 if crop in ("mixed", "green") else 2000, flowers=200 if crop == "mustard" else 0,
                     grass_dist=60)


def backwaters(seed, time="golden", clouds="fair"):
    st = Stage(seed, time, horizon=0.6, cam_h=2.2, fov=54, sun_az=-20, sun_el=EL.get(time, 20))
    st.sky(clouds, bottom=0.44)
    n = st.n

    def cx(z):
        return tr.meander(n, z, 0, 80, 900)

    def height(x, z, e):
        d = np.abs(x - cx(z))
        return -2.5 + smoothstep(30, 36, d) * 3.3 + tr.hills(n, x, z, e, 0.4, 20, 2) + backdrop(n, x, z, e, "low", 4000)

    def canopy(x, z, e, g):
        d = np.abs(x - cx(z))
        m = smoothstep(36, 42, d) * smoothstep(0.3, 0.42, n.fbm(x / 120, z / 120, 3) * 0.5 + 0.5)
        return tr.forest_canopy(n, x, z, e, m, 4.5, 15)

    st.ground(height, water=0.0, canopy=canopy, sand_band=0.5,
              palette=dict(forest=["#1f4a22", "#2c5f2a", "#3f7333", "#5a8a3a"]))

    def cxp(z):
        return float(cx(np.array([z], F32))[0])

    for k, z in enumerate((22, 40, 66, 95, 130, 175, 230)):
        for sx in (-1, 1):
            if (k + (sx > 0)) % 2 == 0 or z < 80:
                xx = cxp(z) + sx * (36 + st.rng.random() * 8)
                st.add(PR.palm(xx, 0.8, z, h=12 + st.rng.random() * 6, lean=-sx * (0.1 + 0.15 * st.rng.random()),
                               seed=k * 2 + (sx > 0)))
    hx = cxp(120.0)
    st.add(B.boat(hx - 8, 0, 120, rot=PI / 2 + 0.15, kind="houseboat", L=24, B=5.0, seed=seed))
    st.add(B.boat(cxp(60.0) + 10, 0, 60, rot=PI / 2 - 0.3, kind="country", L=8, B=1.4, seed=seed + 1))
    st.render(water_color="#3f5f4a", calm=3.0, glitter=0.7)
    return st.finish(grass=800, grass_dist=60)


def forest(seed, time="morning", stream=True, mist=0.4, clouds="fair", kind="broad", exposure=1.0):
    st = Stage(seed, time, horizon=0.62, cam_h=2.5, fov=56, sun_az=-30, sun_el=EL.get(time, 30))
    st.sky(clouds, bottom=0.4)
    n = st.n

    def sx(z):
        return tr.meander(n, z, 6, 30, 260)

    def height(x, z, e):
        h = tr.hills(n, x, z, e, 10, 160, 4) * smoothstep(8, 60, np.abs(x - sx(z)))
        if stream:
            h = h + tr.channel(x, sx(z), 5, 1.6) + bump_rocks(n, x, z, 3.0, 0.9) * smoothstep(7, 3, np.abs(x - sx(z)))
        return h + tr.hills(n, x, z, e, 140, 700, 5, weight=tr.band(z, 600, 1e9, 300))

    def canopy(x, z, e, g):
        m = smoothstep(12, 26, np.abs(x - sx(z))) * smoothstep(0.3, 0.42, n.fbm(x / 160, z / 160, 3) * 0.5 + 0.5)
        m = np.maximum(m * smoothstep(30, 90, z), tr.band(z, 300, 1e9, 160) * 0.9)
        return tr.forest_canopy(n, x, z, e, m, 6.5, 16)

    st.ground(height, water=-0.6 if stream else None, canopy=canopy, sand_band=0.4,
              palette=dict(forest=["#1a3a1c", "#264a22", "#3a6a2c", "#557f36"]))
    st.add(B.grove(-62, at(height, -62, 115), 115, nx=3, nz=3, spacing=11, h=20, kind=kind, seed=seed))
    st.add(B.grove(58, at(height, 58, 140), 140, nx=3, nz=3, spacing=11, h=21, kind=kind, seed=seed + 1))
    st.render(water_color="#3a5a50", calm=0.8, glitter=0.6)
    st.mist(mist, near=60, far=900, color="#c9d6cf" if time != "night" else None)
    S.light_rays(st.sc, 0.12)
    return st.finish(grass=3000, flowers=150, grass_dist=40, exposure=exposure)


def coast(seed, time="summer", lighthouse=True, boats=True, storm=False, palms=True, clouds=None):
    az, el = light(time)
    st = Stage(seed, time, horizon=0.6, cam_h=1.8, fov=54, sun_az=-10 if storm else az, sun_el=el)
    st.sky(clouds or ("storm" if storm else "fair"), bottom=0.44)
    n = st.n
    hx, hz = -260.0, 900.0

    def xs(z):
        return -8 - z * 0.12 + tr.meander(n, z, 0, 30, 400) * smoothstep(20, 160, z)

    def height(x, z, e):
        d = x - xs(z)
        h = np.clip(d * 0.05, -6, 1.6) + np.maximum(d - 60, 0) * 0.02
        h = h + tr.hills(n, x, z, e, 0.6, 30, 2) * smoothstep(20, 50, d)
        blob = np.exp(-(((x - hx) / 170) ** 2 + ((z - hz) / 300) ** 2))
        head = 70 * blob + tr.hills(n, x, z, e, 25, 80, 4) * blob
        return h + head + backdrop(n, x, z, e, "hills", 2500, amp=140) * smoothstep(-200, 200, x)

    sand = hexrgb("#e2d2aa")

    def overlay(ctx, col):
        d = ctx.x - xs(ctx.z)
        ripple = 0.94 + 0.06 * np.sin(ctx.z * 1.7 + ctx.v1 * 3) * smoothstep(0.5, 0.1, ctx.e)
        wet = smoothstep(4, 0.5, d)
        beach = sand * (ripple + (ctx.v2 - 0.5) * 0.12)[:, None] * (1 - 0.28 * wet)[:, None]
        return mix(col, beach, smoothstep(55, 38, d) * smoothstep(9, 4, ctx.g))

    def canopy(x, z, e, g):
        d = x - xs(z)
        m = smoothstep(55, 75, d) * smoothstep(0.35, 0.5, n.fbm(x / 120, z / 120, 3) * 0.5 + 0.5)
        return tr.forest_canopy(n, x, z, e, m, 4.5, 14)

    def xsp(z):
        return float(xs(np.array([z], F32))[0])

    st.ground(height, overlay=overlay, water=0.0, canopy=canopy, sand_band=1.6, palette=dict(sand="#e2d2aa"))
    if lighthouse:
        lx_, lz = hx + 40, hz - 60
        st.add(B.lighthouse(lx_, at(height, lx_, lz), lz, h=30))
    if palms:
        for k, (px_, pz_) in enumerate(((48, 40), (60, 75), (52, 120), (80, 170))):
            st.add(PR.palm(xsp(pz_) + px_, at(height, xsp(pz_) + px_, pz_), pz_, h=11 + k * 1.5, lean=-0.25, seed=k))
    if boats:
        for k in range(3):
            bz = 34 + k * 26
            bx = xsp(bz) + 8 + k * 3
            st.add(B.boat(bx, at(height, bx, bz) + 0.3, bz, rot=0.4 + k, kind="country", L=8, B=1.8, seed=k,
                          color=("#2f6fa8", "#c8452f", "#e0b23a")[k]))
        st.add(B.boat(-160, 0, 380, rot=1.0, kind="fishing", L=13, seed=4))
    st.render(water_color="#3a4a52" if storm else "#2f6a80", calm=0.3 if storm else 1.0, foam=1.0 if storm else 0.8,
              glitter=0.2 if storm else 1.0)
    if storm:
        st.mist(0.35, near=100, far=1500)
    return st.finish(grass=600, rain=0.7 if storm else 0.0, slant=0.6, grass_dist=80)


def ghats(seed, time="dawn", temple=True, lamps=None, town=True, clouds="fair"):
    st = Stage(seed, time, horizon=0.6, cam_h=1.8, fov=54, sun_az=150 if time in ("dawn", "dusk") else 200,
               sun_el=EL.get(time, 20))
    st.sky(clouds, bottom=0.45)
    bank = 230.0
    top = 11.0
    lit = lit_for(time)
    lamps = lit if lamps is None else lamps

    def height(x, z, e):
        t = np.clip((z - bank) / 34, 0, 1)
        steps = tr.terraces(t * top, 0.42, 0.55)
        land = smoothstep(bank - 2, bank, z)
        return -3 + land * (steps + 3)

    def overlay(ctx, col):
        ghat = (ctx.z > bank - 2) & (ctx.z < bank + 36)
        col = mix(col, paving(ctx, "#c4a985", 0.8, "#8f7a60"), ghat)
        emit = None
        if lamps:
            on = (ctx.noise.cell_rand(np.floor(ctx.x / 1.3), np.floor(ctx.g / 0.42), 1) < 0.25) & ghat & (ctx.g < 4)
            dot = on & (np.abs(np.mod(ctx.x, 1.3) - 0.65) < 0.15)
            emit = np.where(dot[:, None], hexrgb("#ffb050") * 2.2 * lamps, 0.0)
        return col, emit

    st.ground(height, overlay=overlay, water=0.0, sand_band=None)
    if town:
        st.add(B.old_town(0, top, bank + 36 + 25, nx=34, nz=4, cell=12, hmin=9, hmax=26, domes=0.35, seed=seed, lit=lit))
    if temple:
        st.add(M.nagara_temple(-40, top, bank + 50, s=0.8, height=34))
    for k in range(5):
        st.add(B.boat(-80 + k * 42 + st.rng.random() * 10, 0, 40 + st.rng.random() * 150,
                      rot=st.rng.random() * 0.6 - 0.3, kind="country", L=8 + st.rng.random() * 4, B=1.8, seed=k))
    st.render(water_color="#5a6a6a", calm=2.0, glitter=1.0)
    return st.finish(grass=0, exposure=1.45 if time in ("dusk", "night") else 1.1)


# --------------------------------------------------------------------------------------------
# Cities
# --------------------------------------------------------------------------------------------


def skyline(seed, time="golden", water=True, styles=("glass", "office", "flats"), hmax=190.0, bridge=False,
            cam_h=4.0, clouds="fair", smog=0.0, palms=True, nx=16):
    lit = lit_for(time)
    st = Stage(seed, time, horizon=0.6, cam_h=cam_h, fov=52, sun_az=-25 if time in ("golden", "dusk") else 200,
               sun_el=EL.get(time, 34), fog=2500 if smog else None, haze="#b9a68c" if smog else None)
    st.sky(clouds, bottom=0.42)
    n = st.n
    zc = 1250.0

    def height(x, z, e):
        if water:
            land = smoothstep(12, 10, z) + smoothstep(zc - 260, zc - 240, z)
            return -3 + np.clip(land, 0, 1) * 4.5 + backdrop(n, x, z, e, "hills", 4000, amp=200)
        return tr.hills(n, x, z, e, 1.0, 120, 3) + backdrop(n, x, z, e, "hills", 4000, amp=200)

    def overlay(ctx, col):
        if water:
            col = mix(col, paving(ctx, "#cfc6b4", 1.2), ctx.z < 12)
            col = mix(col, asphalt(ctx), (ctx.z > zc - 250) & (ctx.z < zc - 230))
        else:
            col = mix(col, lawn(ctx, "#668f3c", 6.0), (ctx.z < 300) * 0.8)
            col = road(ctx, col, 0, 330, 0.0, half_w=9, lanes=4)
        return col

    st.ground(height, overlay=overlay, water=0.0 if water else None, sand_band=None)
    gy = 1.5 if water else 0.0
    st.add(B.city(0, gy, zc, nx=nx, nz=4, cell=48, hmin=24, hmax=hmax, seed=seed, styles=styles, lit=lit))
    st.add(B.city(260, gy, zc + 700, nx=12, nz=3, cell=60, hmin=30, hmax=hmax * 0.8, seed=seed + 1, styles=styles,
                  lit=lit, peak=0.2))
    if bridge:
        st.add(B.cable_bridge(-200, 0, 700, rot=0.25, length=1400, deck_h=20, pylon_h=110))
    if palms and water:
        for k, px_ in enumerate((-30, 34)):
            st.add(PR.palm(px_, 1.5, 9 + k * 3, h=12, lean=0.1, seed=k))
    if not water:
        st.add(B.grove(-60, 0, 120, nx=4, nz=3, spacing=12, h=14, seed=seed))
        st.add(B.grove(80, 0, 160, nx=4, nz=3, spacing=12, h=14, seed=seed + 1))
        st.add(B.traffic(0, 0, 330, length=500, lanes=4, rot=0.0, seed=seed, density=0.5))
    st.render(water_color="#2e4f66", calm=1.4, glitter=0.8)
    if smog:
        st.mist(smog, near=200, far=1800, color="#b5a283", patchy=0.3)
    return st.finish(grass=0 if water else 1500, grass_dist=80)


def bazaar(seed, time="golden", lit=None, clouds="fair"):
    lit = lit_for(time) if lit is None else lit
    az, el = light(time)
    st = Stage(seed, time, horizon=0.58, cam_h=24.0, fov=54, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.42)
    n = st.n

    def height(x, z, e):
        return tr.hills(n, x, z, e, 0.4, 60, 2) + backdrop(n, x, z, e, "hills", 2500, amp=120)

    st.ground(height, sand_band=None, dryness=0.5)
    st.add(B.old_town(0, 0, 150, nx=30, nz=14, cell=11, hmin=7, hmax=20, domes=0.3, seed=seed, lit=lit))
    st.add(M.nagara_temple(60, 0, 260, s=0.9, height=36))
    st.add(B.city(-300, 0, 1300, nx=12, nz=2, cell=50, hmin=20, hmax=80, seed=seed, styles=("flats", "warm"), lit=lit))
    st.render()
    return st.finish()


# --------------------------------------------------------------------------------------------
# Industry, energy, mining
# --------------------------------------------------------------------------------------------


def industrial(seed, time="golden", kind="steel", clouds="fair"):
    az, el = light(time)
    st = Stage(seed, time, horizon=0.6, cam_h=8.0, fov=54, sun_az=az, sun_el=el,
               haze="#cbb9a0" if kind == "steel" else None)
    st.sky(clouds, bottom=0.42)
    n = st.n

    def height(x, z, e):
        return tr.hills(n, x, z, e, 0.6, 80, 3) + backdrop(n, x, z, e, "hills", 2500, amp=120)

    def overlay(ctx, col):
        yard = (np.abs(ctx.x) < 520) & (ctx.z > 120) & (ctx.z < 1100)
        col = mix(col, hexrgb("#9a9286") * (0.85 + 0.25 * ctx.v2)[:, None], yard * 0.85)
        return road(ctx, col, 0, 90, 0.0, half_w=6, lanes=2)

    st.ground(height, overlay=overlay, dryness=0.4, sand_band=None)
    if kind == "steel":
        st.add(B.cooling_tower(-220, 0, 820, r=36, h=120), B.cooling_tower(-110, 0, 880, r=36, h=120))
        st.plume([(-220, 120, 820), (-110, 120, 880)], height=150, width=30, lean=0.5, color="#f4f1ec", dark=0.25)
        st.add(B.factory(140, 0, 420, length=200, width=60, height=18, teeth=10, chimneys=3, chimney_h=70))
        st.plume(B.chimney_tops(140, 0, 420, length=200, width=60, chimneys=3, chimney_h=70), height=120, width=16,
                 lean=0.8, color="#8f8a84", dark=0.4, alpha=0.7)
        st.add(B.tank_farm(-30, 0, 520, nx=3, nz=1, r=12, h=22, seed=seed))
    elif kind == "factory":
        st.add(B.factory(0, 0, 260, length=220, width=70, height=14, teeth=12, chimneys=2, chimney_h=50))
        st.plume(B.chimney_tops(0, 0, 260, length=220, width=70, chimneys=2, chimney_h=50), height=90, width=13,
                 lean=0.7, color="#e6e2dc", dark=0.25, alpha=0.7)
        st.add(B.pylon(-170, 0, 220), B.pylon(-210, 0, 480))
    elif kind == "chem":
        st.add(B.tank_farm(-120, 0, 360, nx=4, nz=2, r=13, h=17, seed=seed))
        st.add(B.refinery(120, 0, 420, n=5, flare=False))
        st.add(B.factory(20, 0, 700, length=160, width=50, height=12, teeth=8, chimneys=1, chimney_h=45, wall="#e8e6e0"))
    elif kind == "food":
        st.add(B.tank_farm(-90, 0, 320, nx=5, nz=1, r=6, h=28, spacing=14, seed=seed, color="#ecebe6"))
        st.add(B.factory(90, 0, 340, length=160, width=60, height=12, teeth=8, chimneys=1, chimney_h=40, wall="#efe8da"))
        st.add(B.traffic(0, 0, 90, length=400, lanes=2, rot=0.0, seed=seed, trucks=0.8, density=0.4))
    elif kind == "refinery":
        st.add(B.refinery(0, 0, 330, n=7, flare=True))
        st.add(B.tank_farm(-260, 0, 480, nx=4, nz=2, r=16, h=18, seed=seed))
        st.add(B.tank_farm(250, 0, 560, nx=3, nz=2, r=14, h=16, seed=seed + 1))
        st.plume([(30, 60, 330)], height=80, width=12, lean=0.9, color="#77706a", dark=0.4, alpha=0.6)
    st.add(B.grove(-60, 0, 110, nx=5, nz=1, spacing=14, h=12, seed=seed, density=0.7))
    st.render()
    return st.finish(grass=1500, grass_dist=80)


ORE = {
    "coal": dict(rock=["#3a3836", "#4a4744", "#5a5650"], soil="#4a4440", dry=["#5a554c", "#6a6458", "#7a7262"]),
    "iron": dict(rock=["#7a3f2a", "#8f4f34", "#a5643e"], soil="#8a4a30", dry=["#9a5a3a", "#a86a44", "#b87a50"]),
    "lime": dict(rock=["#c9c4b8", "#d8d3c6", "#e6e1d4"], soil="#bdb5a2", dry=["#c4bba4", "#d0c8b0", "#dcd4bc"]),
    "copper": dict(rock=["#7a7468", "#8f8270", "#a08f78"], soil="#8a7a60", dry=["#9a8a6a", "#a89a78", "#b8a888"]),
}


def mine(seed, time="summer", ore="coal", clouds="fair"):
    az, el = light(time)
    st = Stage(seed, time, horizon=0.5, cam_h=45.0, fov=56, sun_az=az, sun_el=el, haze="#cfc2ad")
    st.sky(clouds, bottom=0.34)
    n = st.n
    cz, R0, depth = 330.0, 230.0, 60.0
    pal = ORE[ore]

    def height(x, z, e):
        d = np.hypot((x - 30) / 1.25, z - cz) + n.fbm(x / 200, z / 200, 3) * 40
        pit = tr.terraces(-depth * smoothstep(R0, R0 * 0.15, d), 9.0, 0.72)
        rim = 8 * np.exp(-((d - R0 - 40) / 50) ** 2)
        heap = 45 * np.exp(-(((x + 380) / 120) ** 2 + ((z - 700) / 160) ** 2))
        return pit + rim + heap + tr.hills(n, x, z, e, 2, 60, 3) + backdrop(n, x, z, e, "hills", 2200, amp=150)

    def overlay(ctx, col):
        d = np.hypot((ctx.x - 30) / 1.25, ctx.z - cz)
        dug = smoothstep(R0 + 80, R0 - 20, d) + np.clip((ctx.g - 6) / 30, 0, 1) * (ctx.x < -200)
        rock = B.pick(pal["rock"], ctx.v2) * (0.85 + 0.3 * ctx.v1)[:, None]
        bench = smoothstep(0.92, 0.98, ctx.ny)
        rock = mix(rock, hexrgb(pal["soil"]) * (0.9 + 0.2 * ctx.v2)[:, None], bench * 0.6)
        return mix(col, rock, np.clip(dug, 0, 1))

    st.ground(height, overlay=overlay, dryness=0.6, rock_slope=0.9, sand_band=None, palette=dict(dry=pal["dry"]))
    spots = [(-40, 250, "haul"), (70, 330, "excavator"), (0, 380, "haul"), (120, 270, "haul"), (-110, 330, "excavator")]
    for k, (x_, z_, kind) in enumerate(spots):
        st.add(B.open_pit_machines(x_, at(height, x_, z_), z_, s=1.6, rot=0.6 + k, kind=kind))
    st.add(B.conveyor(-220, at(height, -220, 260), 260, rot=0.4, length=200, rise=30))
    st.render()
    st.mist(0.2, near=200, far=2500, color="#d6c8b0")
    return st.finish(grass=400)


def energy(seed, time="summer", solar=True, wind=True, pylons=True, clouds="fair"):
    st = Stage(seed, time, horizon=0.6, cam_h=9.0 if solar else 3.0, fov=54, sun_az=200, sun_el=EL.get(time, 40))
    st.sky(clouds, bottom=0.4)
    n = st.n

    def height(x, z, e):
        ridge = tr.hills(n, x, z, e, 120, 500, 4, weight=tr.band(z, 700, 1e9, 200))
        return tr.hills(n, x, z, e, 1.0, 100, 3) * smoothstep(40, 160, z) + ridge + backdrop(n, x, z, e, "hills", 3000)

    st.ground(height, dryness=0.35 if solar else 0.1, sand_band=None)
    if solar:
        st.add(B.solar_farm(0, 0, 60, rows=14, length=220, pitch=7.5))
    if wind:
        for k, (x_, z_) in enumerate(((-260, 900), (-60, 1000), (150, 940), (360, 1080), (560, 1200))):
            st.add(B.wind_turbine(x_, at(height, x_, z_), z_, h=90, blade=44, phase=0.4 + k * 0.9, yaw=0.3))
    if pylons:
        for k in range(3):
            x_, z_ = 220 - k * 30, 200 + k * 220
            st.add(B.pylon(x_, at(height, x_, z_), z_, rot=1.3))
    st.render()
    return st.finish(grass=2500, flowers=150, grass_dist=60)


# --------------------------------------------------------------------------------------------
# Ports, ships, harbours
# --------------------------------------------------------------------------------------------


def port(seed, time="morning", cranes=3, clouds="fair"):
    lit = lit_for(time)
    st = Stage(seed, time, horizon=0.6, cam_h=7.0, fov=54, sun_az=-30 if time in ("golden", "dusk") else 200,
               sun_el=EL.get(time, 30))
    st.sky(clouds, bottom=0.42)
    n = st.n
    qz = 380.0

    def height(x, z, e):
        return -6 + smoothstep(qz - 2, qz, z) * 9 + backdrop(n, x, z, e, "hills", 2500, amp=180)

    def overlay(ctx, col):
        return mix(col, hexrgb("#a9a49a") * (0.9 + 0.15 * ctx.v2)[:, None], ctx.z > qz - 2)

    st.ground(height, overlay=overlay, water=0.0, sand_band=None)
    st.add(B.container_yard(-40, 3, qz + 120, nx=10, nz=12, layers=4, seed=seed))
    for k in range(cranes):
        st.add(B.sts_crane(-200 + k * 110, 3, qz + 12, rot=0.0, color=("#cf3f2c", "#2f6fb0", "#d9a830")[seed % 3],
                           load=k == 1))
    st.add(B.container_ship(-80, 0, qz - 24, rot=0.0, L=260, B=34, seed=seed))
    st.add(B.boat(120, 0, 150, rot=2.6, kind="fishing", L=16, color="#c8452f", seed=1))
    st.add(B.city(200, 3, qz + 900, nx=10, nz=2, cell=50, hmin=20, hmax=70, seed=seed, styles=("flats", "office"), lit=lit))
    st.render(water_color="#2c5466", calm=1.2)
    return st.finish()


def warship(seed, time="golden", clouds="fair", jets=False):
    az, el = light(time)
    st = Stage(seed, time, horizon=0.6, cam_h=6.0, fov=52, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.42)
    n = st.n

    def height(x, z, e):
        return -30 + tr.hills(n, x, z, e, 160, 900, 4, weight=tr.band(z, 4000, 1e9, 800))

    st.ground(height, water=0.0, sand_band=None)
    st.add(B.container_ship(0, 0, 320, rot=2.8, L=150, B=18, seed=seed, kind="navy"))
    st.add(B.container_ship(-320, 0, 900, rot=2.9, L=130, B=16, seed=seed + 1, kind="navy"))
    if jets:
        st.add(B.aircraft(60, 90, 400, kind="fighter", rot=3.0, L=16, livery="#8b9399", tail="#6f777f", bank=0.3))
    st.render(water_color="#244a60", calm=0.9)
    return st.finish()


def harbour(seed, time="morning", clouds="fair"):
    st = Stage(seed, time, horizon=0.6, cam_h=3.0, fov=54, sun_az=-30, sun_el=EL.get(time, 20))
    st.sky(clouds, bottom=0.42)
    n = st.n

    def height(x, z, e):
        land = smoothstep(260, 300, z) + smoothstep(-40, -90, x)
        return -4 + np.clip(land, 0, 1) * 6 + backdrop(n, x, z, e, "hills", 1500, amp=150)

    st.ground(height, water=0.0, sand_band=1.0, canopy=treeline(n, 320, 1500, 0.4, crown=5, tree_h=15))
    cols = ("#2f6fa8", "#c8452f", "#2f8a5f", "#e0b23a", "#f0ece2", "#3a5fa0")
    for k in range(9):
        st.add(B.boat(-30 + (k % 3) * 34 + st.rng.random() * 8, 0, 50 + (k // 3) * 45 + st.rng.random() * 10,
                      rot=PI / 2 + (st.rng.random() - 0.5) * 0.5, kind="fishing", L=13 + st.rng.random() * 5,
                      color=cols[k % len(cols)], seed=k))
    st.add(B.jetty(-60, 0, 120, rot=PI / 2 - 0.2, length=120))
    st.add(B.village(60, 2, 330, nx=8, nz=2, cell=12, seed=seed))
    st.add(PR.palm(-70, 2, 60, h=13, lean=0.2, seed=1))
    st.render(water_color="#2f6070", calm=1.6)
    return st.finish(grass=400)


def inland_water(seed, time="golden", clouds="fair", ferry=True):
    st = Stage(seed, time, horizon=0.6, cam_h=3.0, fov=54, sun_az=-25, sun_el=EL.get(time, 18))
    st.sky(clouds, bottom=0.44)
    n = st.n

    def height(x, z, e):
        off = x - tr.meander(n, z, 0, 40, 600)
        land = np.clip(smoothstep(-160, -200, off) + smoothstep(160, 200, off) + smoothstep(1800, 2000, z), 0, 1)
        return -3 + land * 4.5 + tr.hills(n, x, z, e, 1, 60, 2) * land + backdrop(n, x, z, e, "low", 2500)

    st.ground(height, water=0.0, canopy=treeline(n, 0, 3000, 0.4, crown=6, tree_h=14), sand_band=0.8)
    if ferry:
        st.add(B.boat(-20, 0, 130, rot=0.2, kind="ferry", L=34, B=8, color="#e8e2d4", trim="#2f6fa8", seed=seed))
    st.add(B.boat(50, 0, 70, rot=2.5, kind="country", L=9, B=1.8, seed=seed + 1))
    st.add(B.boat(-70, 0, 260, rot=0.4, kind="houseboat", L=20, B=4.5, seed=seed + 2))
    st.render(water_color="#4f6a60", calm=1.8)
    return st.finish(grass=1000)


# --------------------------------------------------------------------------------------------
# Railways, roads, bridges
# --------------------------------------------------------------------------------------------


def railway(seed, time="summer", livery="vande", loco="", catenary=True, setting="farm", cars=8, tracks=2,
            clouds="fair", rot=1.32):
    az, el = light(time)
    st = Stage(seed, time, horizon=0.6, cam_h=4.0, fov=54, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.44)
    n = st.n
    x0, z0 = 16.0, 30.0
    hb = 1.2

    def height(x, z, e):
        _, lz = frame(x, z, x0, z0, rot)
        h = tr.hills(n, x, z, e, 10 if setting == "desert" else 5, 300, 4)
        h = lerp(h, np.full_like(h, hb), smoothstep(14, 5, np.abs(lz)))
        k = {"farm": "low", "hills": "mountains", "desert": "hills"}.get(setting, "low")
        return h + backdrop(n, x, z, e, k, 2500)

    def overlay(ctx, col):
        if setting == "farm":
            col = mix(col, fields(ctx, "mixed", 70, 0.3), smoothstep(14, 30, np.abs(frame(ctx.x, ctx.z, x0, z0, rot)[1])))
        return ballast_bed(ctx, col, x0, z0, rot, 3.2 + (tracks - 1) * 2.5)

    st.ground(height, overlay=overlay, canopy=treeline(n, 300, 3000, 0.6), dryness=0.8 if setting == "desert" else 0.1,
              sand_band=None)
    st.add(B.track(x0, hb, z0, length=1400, rot=rot, tracks=tracks))
    lead = loco or (None if livery in ("vande", "metro") else "loco")
    # The train runs on the nearer track with its front ~30 m up the line, coming towards the viewer.
    off = (tracks - 1) * 2.5
    tx, tz = along(x0, z0, rot, (cars + 1) * 23.2 / 2 + 30)
    tx, tz = tx - math.sin(rot) * off, tz + math.cos(rot) * off
    st.add(B.train(tx, hb, tz, rot=rot + PI, cars=cars, livery=livery, loco=lead, seed=seed))
    if catenary:
        st.add(B.catenary(x0, hb, z0, length=1400, rot=rot, tracks=tracks))
    st.add(B.grove(-60, at(height, -60, 110), 110, nx=3, nz=2, spacing=12, h=14, seed=seed))
    st.render()
    return st.finish(grass=2500, grass_dist=50)


def station(seed, time="morning", clouds="fair", livery="lhb", cars=10):
    """Standing on a platform under its canopy, a train drawn up alongside and the station hall beyond."""
    st = Stage(seed, time, horizon=0.6, cam_h=2.7, fov=60, sun_az=210, sun_el=EL.get(time, 30), cam_x=-9.4)
    st.sky(clouds, bottom=0.44)
    n = st.n
    rot = PI / 2

    def height(x, z, e):
        return tr.hills(n, x, z, e, 0.1, 50, 2) * smoothstep(200, 400, z) + backdrop(n, x, z, e, "low", 3000)

    def overlay(ctx, col):
        col = paving(ctx, "#b9b2a4", 1.0)
        col = ballast_bed(ctx, col, 0, 0, rot, 1.9)
        return ballast_bed(ctx, col, 5.5, 0, rot, 1.9)

    st.ground(height, overlay=overlay, sand_band=None, lift=False)
    st.sc.cam[1] = 2.7
    st.add(B.track(0, 0, 200, rot=rot, length=600), B.track(5.5, 0, 200, rot=rot, length=600))
    st.add(B.platform_canopy(-6.6, 0, 100, rot=rot, length=230))
    st.add(B.platform_canopy(12.1, 0, 100, rot=rot, length=230))
    lead = None if livery in ("vande", "metro") else "loco"
    span = (cars + 1) * 23.2 / 2
    st.add(B.train(0, 0, 24 + span, rot=-rot, livery=livery, loco=lead, cars=cars, seed=seed))
    st.add(M.indo_saracenic(-30, 0, 420, s=1.0, rot=-0.15, width=150, height=22))
    st.render()
    return st.finish()


def metro(seed, time="golden", clouds="fair"):
    lit = lit_for(time)
    az, el = light(time)
    st = Stage(seed, time, horizon=0.6, cam_h=4.0, fov=54, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.42)
    n = st.n
    rot = 1.2

    def height(x, z, e):
        return tr.hills(n, x, z, e, 0.3, 60, 2) + backdrop(n, x, z, e, "low", 3500)

    def overlay(ctx, col):
        return road(ctx, asphalt(ctx, "#6a6c6e"), 0, 120, rot, half_w=11, lanes=4)

    st.ground(height, overlay=overlay, sand_band=None)
    st.add(B.viaduct(0, 0, 120, rot=rot, length=900, h=14))
    tx, tz = along(0, 120, rot, -40)
    st.add(B.train(tx, 14.0, tz, rot=rot, livery="metro", cars=6, loco=None, seed=seed))
    st.add(B.city(-220, 0, 700, nx=10, nz=4, cell=46, hmin=18, hmax=110, seed=seed, lit=lit))
    st.add(B.city(300, 0, 900, nx=8, nz=3, cell=46, hmin=18, hmax=90, seed=seed + 1, lit=lit, styles=("flats", "warm")))
    st.add(B.traffic(0, 0, 120, length=500, lanes=4, rot=rot, seed=seed, density=0.5))
    st.render()
    return st.finish()


def highway(seed, time="golden", setting="hills", clouds="fair", density=0.7):
    az, el = light(time)
    st = Stage(seed, time, horizon=0.6, cam_h=6.0, fov=54, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.42)
    n = st.n
    rot = 1.4
    x0, z0 = 0.0, 40.0

    def height(x, z, e):
        _, lz = frame(x, z, x0, z0, rot)
        h = tr.hills(n, x, z, e, 18 if setting == "hills" else 3, 260, 4)
        h = lerp(h, np.full_like(h, 0.2), smoothstep(26, 12, np.abs(lz)))
        return h + backdrop(n, x, z, e, "mountains" if setting == "hills" else "low", 2200)

    def overlay(ctx, col):
        if setting == "farm":
            col = mix(col, fields(ctx, "mixed", 70, 0.3), smoothstep(16, 30, np.abs(frame(ctx.x, ctx.z, x0, z0, rot)[1])))
        return road(ctx, col, x0, z0, rot, half_w=7.5, lanes=2)

    st.ground(height, overlay=overlay, canopy=treeline(n, 200, 3000, 0.55), sand_band=None)
    tx, tz = along(x0, z0, rot, 600 + 40)
    st.add(B.traffic(tx, 0.2, tz, length=1200, lanes=2, lane_w=3.6, rot=rot, seed=seed, density=density))
    for k in range(4):
        x_, z_ = 60 + k * 40, 160 + k * 260
        st.add(B.pylon(x_, at(height, x_, z_), z_, rot=0.4))
    st.render()
    return st.finish(grass=2500, grass_dist=60)


def sea_link(seed, time="golden", clouds="fair"):
    lit = lit_for(time)
    st = Stage(seed, time, horizon=0.6, cam_h=3.0, fov=54, sun_az=-20, sun_el=EL.get(time, 14))
    st.sky(clouds, bottom=0.44)
    n = st.n

    def height(x, z, e):
        land = np.clip(smoothstep(14, 10, z) + smoothstep(2200, 2300, z), 0, 1)
        return -4 + land * 5.5 + backdrop(n, x, z, e, "low", 3500)

    def overlay(ctx, col):
        return mix(col, hexrgb("#6a6458") * (0.85 + 0.3 * ctx.v2)[:, None], ctx.z < 14)

    st.ground(height, overlay=overlay, water=0.0, sand_band=None)
    st.add(B.cable_bridge(0, 0, 700, rot=1.25, length=1600, deck_h=22, pylon_h=125))
    st.add(B.city(-200, 1.5, 2500, nx=18, nz=3, cell=55, hmin=30, hmax=180, seed=seed, lit=lit))
    st.render(water_color="#2e4f66", calm=1.3)
    return st.finish()


# --------------------------------------------------------------------------------------------
# Aviation and space
# --------------------------------------------------------------------------------------------


def airport(seed, time="morning", mode="ground", clouds="fair"):
    lit = lit_for(time)
    az, el = light(time)
    st = Stage(seed, time, horizon=0.6, cam_h=6.0 if mode == "takeoff" else 14.0, fov=54, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.44)
    n = st.n
    rz, rot = 110.0, 0.06

    def height(x, z, e):
        return tr.hills(n, x, z, e, 0.25, 60, 2) + backdrop(n, x, z, e, "hills", 3000, amp=140)

    def overlay(ctx, col):
        lx, lz, c, foot = strip(ctx, 0, rz, rot, 30)
        col = mix(col, asphalt(ctx, "#55575a"), c)
        cl = cover(np.abs(lz) - 0.45, foot) * (np.mod(lx, 60) < 30) * c
        col = mix(col, hexrgb("#f2f0ea"), cl * 0.9)
        edge = cover(np.abs(np.abs(lz) - 28.5) - 0.5, foot) * c
        col = mix(col, hexrgb("#f2f0ea"), edge * 0.8)
        apron = (ctx.z > 180) & (ctx.z < 420) & (np.abs(ctx.x) < 500)
        col = mix(col, asphalt(ctx, "#8d8f90"), apron)
        emit = None
        if lit:
            lights = cover(np.abs(np.abs(lz) - 30) - 0.6, foot) * (np.mod(lx, 30) < 2.0)
            emit = (lights[:, None] * hexrgb("#ffd890") * 3.0).astype(F32)
        return col, emit

    st.ground(height, overlay=overlay, sand_band=None)
    st.add(B.terminal(0, 0, 470, length=420, depth=60, h=22))
    st.add(B.control_tower(260, 0, 420, h=55))
    if mode == "ground":
        st.add(B.aircraft(-20, B.gear_height(44), rz + 2, rot=PI + rot, L=44, gear=True))
        st.add(B.aircraft(110, B.gear_height(40), 250, rot=2.6, L=40, gear=True, tail="#2f5fa8"))
        st.add(B.aircraft(-150, B.gear_height(38), 280, rot=2.4, L=38, gear=True, tail="#2f8a5f"))
    elif mode == "takeoff":
        st.add(B.aircraft(10, 26, 130, rot=PI - 0.15, L=46, pitch=0.18, gear=True))
    elif mode == "cargo":
        st.add(B.aircraft(-40, B.gear_height(56), 230, rot=2.5, L=56, gear=True, livery="#eceae4", tail="#6a3fa0"))
        st.add(B.container_yard(130, 0, 270, nx=3, nz=4, layers=2, seed=seed))
    st.render()
    return st.finish(grass=1500, grass_dist=40)


def above_clouds(seed, time="golden", jets=False):
    st = Stage(seed, time, horizon=0.55, cam_h=3000.0, fov=54, sun_az=-20, sun_el=EL.get(time, 12))
    sc = st.sc
    S.paint_sky(sc)
    if sc.night:
        S.paint_stars(sc)
    S.cirrus(sc, 0.35, bottom=0.4)
    S.cloud_bank(sc, sc.hz + 10, 70, 0.9)
    S.stratus(sc, sc.hz - 5, H + 40, amount=1.0, dark=0.15)
    S.cloudscape(sc, count=5, top=0.5, bottom=0.9, scale=1.4)
    if jets:
        for dx, dy, dz in ((0, 0, 110), (-30, -8, 150), (34, -6, 170)):
            st.add(B.aircraft(dx, 3000 + dy, dz, rot=0.15 + PI, L=16, kind="fighter", livery="#8b9399",
                              tail="#6f777f", bank=0.25))
    else:
        st.add(B.aircraft(0, 2996, 120, rot=PI - 0.35, L=46, bank=0.12))
    st.render()
    return st.finish(painterly=3)


def launch(seed, time="morning", flame=False, clouds="fair"):
    # Across the lagoon to the pads, Sriharikota style: open water in front so nothing hides the vehicle.
    st = Stage(seed, time, horizon=0.62, cam_h=3.0, fov=44, sun_az=200, sun_el=EL.get(time, 26))
    st.sky(clouds, bottom=0.46)
    n = st.n
    shore = 230.0

    def height(x, z, e):
        land = smoothstep(shore - 20, shore + 15, z + tr.hills(n, x, z, e, 18, 260, 2))
        return lerp(-2.5, 1.0 + tr.hills(n, x, z, e, 0.6, 40, 2), land) - smoothstep(1500, 1700, z) * 6

    st.ground(height, water=0.0, canopy=treeline(n, 520, 1400, 0.45, crown=5, tree_h=9), sand_band=1.0, dryness=0.3)
    if flame:
        st.add(B.rocket(0, 1, 400, flame=True, tower=False, kind="gslv"))
        st.add(B.rocket(-170, 1, 700, tower=True, kind="pslv"))
        st.plume([(0, 2, 400)], height=16, width=11, lean=3.2, color="#efe9de", dark=0.28, alpha=0.88)
        st.plume([(0, 2, 400)], height=14, width=10, lean=-3.0, color="#ece6da", dark=0.3, alpha=0.85)
    else:
        st.add(B.rocket(0, 1, 330, tower=True, kind="pslv"))
        st.add(B.rocket(180, 1, 650, tower=True, kind="gslv"))
    st.add(PR.palm(-150, 1, shore + 30, h=13, lean=0.2, seed=1), PR.palm(170, 1, shore + 40, h=14, lean=-0.15, seed=2))
    st.add(B.grove(-260, 1, shore + 60, nx=4, nz=2, spacing=12, h=11, kind="broad", seed=seed, density=0.8))
    st.add(B.grove(280, 1, shore + 70, nx=4, nz=2, spacing=12, h=11, kind="broad", seed=seed + 1, density=0.8))
    st.render(water_color="#2f6a80", calm=1.6)
    return st.finish()


# --------------------------------------------------------------------------------------------
# Security
# --------------------------------------------------------------------------------------------


def fighters(seed, time="golden", clouds="towering"):
    az, el = light(time)
    st = Stage(seed, time, horizon=0.66, cam_h=1800.0, fov=52, sun_az=az, sun_el=el)
    st.sky(clouds, bottom=0.6)
    n = st.n

    def height(x, z, e):
        return tr.mountains(n, x, z, e, 3200, 3000, z0=2000, soft=1500, sharp=1.8) + 600

    st.ground(height, snow_line=2600, z_far=40000)
    cy = float(st.sc.cam[1])
    for dx, dy, dz in ((0, 0, 0), (-26, -6, 30), (30, -9, 40)):
        st.add(B.aircraft(dx, cy + dy, 110 + dz, rot=PI - 0.3, L=16, kind="fighter", livery="#8b9399",
                          tail="#6f777f", bank=0.35))
    st.render()
    st.mist(0.25, near=3000, far=30000)
    return st.finish(painterly=3)


def border(seed, time="golden", clouds="fair"):
    return farmland(seed, time, crop="wheat", village=False, border=True, clouds=clouds, cam_h=2.4, trees=True)


# --------------------------------------------------------------------------------------------
# Sport
# --------------------------------------------------------------------------------------------


def stadium_scene(seed, sport="cricket", time="summer", aerial=False, clouds="fair", crowd=0.9):
    night = time == "night"
    a, b = (95.0, 80.0) if sport == "cricket" else (78.0, 58.0)
    # From the upper tier of the near stand (26 m up the rake), looking across the field to the far stands.
    # Aerial: 100 m up, with the bowl placed so its centre lands about 40% of the way down the lower frame.
    rr_cam = 26.0
    f = (W / 2) / math.tan(math.radians(50) / 2)
    zs = 100.0 * f / 320.0 if aerial else b + rr_cam
    st = Stage(seed, time, horizon=0.3 if aerial else 0.42, cam_h=100.0 if aerial else rr_cam * 30 / 42 + 3.5,
               fov=50 if aerial else 62, sun_az=205, sun_el=EL.get(time, 40))
    st.sky(clouds, bottom=0.2 if aerial else 0.42)
    n = st.n

    def height(x, z, e):
        out = smoothstep(0.9, 1.4, np.sqrt((x / a) ** 2 + ((z - zs) / b) ** 2))
        return tr.hills(n, x, z, e, 0.3, 60, 2) * out + backdrop(n, x, z, e, "hills", 3000)

    def overlay(ctx, col):
        r = ellipse_r(ctx, 0, zs, a, b)
        inside = r < 1.0
        g = np.sqrt(ctx.e * grazing(ctx))
        mow = (np.floor(ctx.x / 6.0) % 2) * 0.08
        turf = hexrgb("#4f8f3a") * (0.92 + mow + 0.06 * ctx.v2)[:, None]
        lx, lz = ctx.x, ctx.z - zs
        if sport == "cricket":
            field = turf
            pitch = (np.abs(lx) < 1.6) & (np.abs(lz) < 10.0)
            field = mix(field, hexrgb("#cdb88a") * (0.95 + 0.1 * ctx.v2)[:, None], pitch)
            field = mix(field, hexrgb("#f0ede4"), cover(np.abs(r - 0.93) * min(a, b) - 0.25, g))
            field = mix(field, hexrgb("#f0ede4"), cover(np.abs(np.hypot(lx, lz) - 27.4) - 0.08, g) * 0.7)
        elif sport in ("football", "hockey"):
            L2, W2 = (52.5, 34.0) if sport == "football" else (45.7, 27.4)
            if sport == "football":
                base, field = turf, turf
            else:
                base = hexrgb("#2f5fa8") * (0.95 + 0.05 * ctx.v2)[:, None]
                field = hexrgb("#3f8a4a") * (0.95 + 0.05 * ctx.v2)[:, None]
            field = mix(field, base, (np.abs(lx) < L2 + 3) & (np.abs(lz) < W2 + 3))
            outer = np.maximum(np.abs(lx) - L2, np.abs(lz) - W2)
            lines = cover(np.abs(outer) - 0.06, g)
            lines = np.maximum(lines, cover(np.abs(lx) - 0.06, g) * (np.abs(lz) < W2))
            lines = np.maximum(lines, cover(np.abs(np.hypot(lx, lz) - 9.15) - 0.06, g))
            pen = np.maximum(np.abs(np.abs(lx) - L2 + 8.25) - 8.25, np.abs(lz) - 20.16)
            lines = np.maximum(lines, cover(np.abs(pen) - 0.06, g) * (np.abs(lx) > L2 - 16.6) * (np.abs(lx) < L2))
            field = mix(field, hexrgb("#f4f2ec"), lines)
        else:
            field = turf
            tr_r = np.hypot(np.maximum(np.abs(lx) - 42.2, 0), lz)
            track = (tr_r > 36.5) & (tr_r < 46.5)
            field = mix(field, hexrgb("#b0503a") * (0.92 + 0.1 * ctx.v2)[:, None], track)
            lanes = cover(np.abs(np.mod(tr_r - 36.5, 1.22) - 0.61) - 0.56, g) * track
            field = mix(field, hexrgb("#f0e6dc"), lanes * 0.8)
        col = mix(col, field, inside)
        emit = (col * inside[:, None] * 0.75).astype(F32) if night else None
        return col, emit

    st.ground(height, overlay=overlay, sand_band=None, lift=aerial)
    st.add(B.stadium(0, 0, zs, a=a, b=b, depth=42, height=30, crowd=crowd, seed=seed, roof=True,
                     seat=("#2a62b8", "#c23b2f", "#2f8a4f", "#d9a62f")[seed % 4]))
    if sport in ("football", "hockey"):
        st.add(B.goalposts(0, 0, zs, kind=sport, spacing=105.0 if sport == "football" else 91.4))
    st.add(B.city(0, 0, zs + 900, nx=14, nz=2, cell=50, hmin=16, hmax=70, seed=seed, styles=("flats", "office"),
                  lit=1.0 if night else 0.0))
    st.render()
    return st.finish(grass=0)


def court_scene(seed, time="summer", surface="hard", clouds="fair"):
    # Umpire's-chair view from behind the baseline: the whole court sits in the lower half of the frame.
    st = Stage(seed, time, horizon=0.45, cam_h=5.0, fov=50, sun_az=205, sun_el=EL.get(time, 40))
    st.sky(clouds, bottom=0.3)
    n = st.n
    zc = 36.0

    def height(x, z, e):
        return backdrop(n, x, z, e, "hills", 2000)

    surf = {"hard": ("#2f5f9a", "#4f8a5a"), "clay": ("#c0623a", "#b05a36"), "grass": ("#5f9a3a", "#4f8a34")}[surface]

    def overlay(ctx, col):
        lx, lz = ctx.x, ctx.z - zc
        g = np.sqrt(ctx.e * grazing(ctx))
        col = mix(col, hexrgb(surf[1]) * (0.95 + 0.06 * ctx.v2)[:, None], (np.abs(lx) < 11) & (np.abs(lz) < 18))
        col = mix(col, hexrgb(surf[0]) * (0.95 + 0.06 * ctx.v2)[:, None], (np.abs(lx) < 5.49) & (np.abs(lz) < 11.89))
        dl = np.zeros_like(lx)
        for xl in (5.485, 4.115):
            dl = np.maximum(dl, cover(np.abs(np.abs(lx) - xl) - 0.025, g) * (np.abs(lz) < 11.9))
        for zl, w in ((11.865, 5.49), (6.4, 4.115)):
            dl = np.maximum(dl, cover(np.abs(np.abs(lz) - zl) - 0.025, g) * (np.abs(lx) < w))
        dl = np.maximum(dl, cover(np.abs(lx) - 0.025, g) * (np.abs(lz) < 6.4))
        return mix(col, hexrgb("#f4f2ec"), dl)

    st.ground(height, overlay=overlay, canopy=treeline(n, 60, 2000, 0.4), sand_band=None)
    st.add(B.net_court(0, 0, zc, rot=PI / 2))
    st.add(B.ball(1.2, 0.9, 12.0, r=0.033, kind="tennis"))
    st.add(B.grove(-24, 0, 40, nx=3, nz=2, spacing=9, h=13, seed=seed),
           B.grove(26, 0, 46, nx=3, nz=2, spacing=9, h=12, seed=seed + 1))
    st.render()
    return st.finish(grass=800)


def closeup(seed, subject="chess", time="golden", clouds="fair"):
    if subject == "trophy":
        st = Stage(seed, time, horizon=0.62, cam_h=0.75, fov=40, sun_az=200, sun_el=EL.get(time, 25))
    elif subject == "chess":
        st = Stage(seed, time, horizon=0.3, cam_h=0.86, fov=40, sun_az=210, sun_el=EL.get(time, 30))
    else:
        st = Stage(seed, time, horizon=0.6, cam_h=1.5, fov=48, sun_az=205, sun_el=EL.get(time, 34))
    st.sky(clouds, bottom=0.44)
    n = st.n

    def height(x, z, e):
        return tr.hills(n, x, z, e, 0.05, 10, 2) + backdrop(n, x, z, e, "low", 600, amp=30)

    def overlay(ctx, col):
        return mix(col, lawn(ctx, "#5f8f3a", 3.0), (ctx.z < 200) * 0.8)

    st.ground(height, overlay=overlay, canopy=treeline(n, 110, 1500, 0.4, crown=6, tree_h=14), sand_band=None,
              lift=False)
    if subject == "chess":
        st.add(table(0, 0, 1.0, 1.0, 1.0, 0.75), B.chess_set(0, 0.75, 1.0, s=0.057, rot=0.35))
    elif subject == "trophy":
        st.add(plinth(0, 0, 3.4, 0.28, 0.35), B.trophy(0, 0.35, 3.4))
    else:
        st.add(B.archery_targets(0, 0, 22, n=5))
    st.add(B.grove(-40, 0, 130, nx=2, nz=2, spacing=9, h=13, seed=seed),
           B.grove(48, 0, 150, nx=2, nz=2, spacing=9, h=14, seed=seed + 1))
    st.render()
    if subject == "trophy":
        st.confetti(450)
    return st.finish(grass=1500)


# --------------------------------------------------------------------------------------------
# Aerial views (the "on the map" backdrops)
# --------------------------------------------------------------------------------------------


def aerial(seed, motif="river", time="summer", clouds="fair", subject=None):
    night = time == "night" or motif == "dots"
    time = "night" if night else time
    st = Stage(seed, time, horizon=0.16, cam_h=900.0, fov=60, sun_az=30 if night else -40,
               sun_el=EL.get(time, 40), fog=16000)
    st.sky("night" if night else clouds, bottom=0.12, scale=0.5)
    n = st.n

    def rx(z):
        return tr.meander(n, z, 0, 900, 2600)

    def height(x, z, e):
        h = tr.hills(n, x, z, e, 18, 700, 4)
        if motif == "river":
            trib = rx(z) + 900 + tr.meander(n, z * 1.3, 0, 400, 1200)
            h = h + tr.channel(x, rx(z), 60, 8) + tr.channel(x, trib, 25, 6) * smoothstep(1800, 2600, z)
        elif motif == "contour":
            m = tr.mountains(n, x, z, e, 1400, 1800, z0=0, soft=1, sharp=1.5) - 200
            h = tr.terraces(np.maximum(m, 0), 45, 0.8) + h * 0.3
        elif motif == "coast":
            d = x - (-300 + tr.meander(n, z, 0, 700, 1500))
            h = np.clip(d * 0.02, -15, 4) + np.maximum(d - 200, 0) * 0.04 + h * smoothstep(0, 400, d)
        elif motif == "compass":
            h = h * 0.15
        return h + tr.mountains(n, x, z, e, 1400, 3000, z0=7000, soft=2500)

    def overlay(ctx, col):
        emit = None
        if motif in ("river", "rail", "compass", "dots", "coast"):
            fm = smoothstep(0.9, 0.97, ctx.ny)
            col = mix(col, fields(ctx, "mixed", 90, 0.5, hedge_w=1.5), fm * 0.85)
        if motif == "rail":
            for x0, rot in ((-300.0, 1.35), (250.0, 1.1), (0.0, 0.25)):
                lx, lz, c, foot = strip(ctx, x0, 1800, rot, 7.0)
                _, _, c2, _ = strip(ctx, x0, 1800, rot, 11.0)
                col = mix(col, hexrgb("#b9ad94"), c2 * 0.9)
                col = mix(col, hexrgb("#4a4038"), c)
                col = mix(col, hexrgb("#d8d6d0"), cover(np.abs(np.abs(lz) - 2.6) - 0.6, foot) * c * 0.9)
        if motif == "compass":
            cz = 2600.0
            ang = np.arctan2(ctx.x, ctx.z - cz)
            rr = np.hypot(ctx.x, ctx.z - cz)
            spokes = np.abs(np.mod(ang + PI / 8, PI / 4) - PI / 8) * rr
            g = np.sqrt(ctx.e * grazing(ctx))
            roadm = np.maximum(cover(spokes - 9, g) * (rr > 160), cover(np.abs(rr - 160) - 10, g))
            roadm = np.maximum(roadm, cover(np.abs(rr - 620) - 9, g))
            col = mix(col, asphalt(ctx, "#5a5c5e"), roadm * smoothstep(1800, 1500, rr))
            col = mix(col, lawn(ctx, "#5f8f3a", 20), rr < 150)
            col = mix(col, paving(ctx, "#d9cdb5", 3.0), cover(np.abs(rr - 70) - 12, g))
            urban = (rr > 170) & (rr < 1500) & (roadm < 0.5)
            blocks = B.pick(("#b8aa94", "#c9b9a0", "#a8a090", "#d0c4ae"),
                            ctx.noise.cell_rand(np.floor(ctx.x / 30), np.floor(ctx.z / 30), 0))
            col = mix(col, blocks, urban * 0.85)
        if motif == "dots":
            core = ctx.noise.fbm(ctx.x / 2500, ctx.z / 2500, 3) * 0.5 + 0.5
            urb = smoothstep(0.55, 0.68, core)
            dense = smoothstep(0.62, 0.75, core)
            g = np.sqrt(ctx.e * grazing(ctx))
            wx = ctx.x + 30 * ctx.noise.fbm(ctx.x / 400, ctx.z / 400 + 5, 2)
            wz = ctx.z + 30 * ctx.noise.fbm(ctx.x / 400 + 9, ctx.z / 400, 2)
            gx = np.abs(np.mod(wx, 110) - 55)
            gz = np.abs(np.mod(wz, 110) - 55)
            streets = np.maximum(cover(54 - gx, ctx.e * 1.5), cover(54 - gz, g)) * urb
            sparkle = (ctx.noise.cell_rand(np.floor(ctx.x / 14), np.floor(ctx.z / 14), 2) < 0.03 + 0.12 * dense) * urb
            vi, vj = np.floor(ctx.x / 600), np.floor(ctx.z / 600)
            village = ctx.noise.cell_rand(vi + 7919, vj, 0)
            vx = (np.mod(ctx.x, 600) - 300) - (village - 0.5) * 300
            vz = (np.mod(ctx.z, 600) - 300) - (ctx.noise.cell_rand(vi, vj + 7919, 1) - 0.5) * 300
            hamlet = cover(np.hypot(vx, vz) - 22, ctx.e * 3) * (village < 0.35) * (1 - urb)
            lights = np.clip(streets * (0.45 + 0.4 * dense) + sparkle * 0.55 + hamlet * 0.35, 0, 1)
            col = mix(col, hexrgb("#2e2c30"), urb * 0.55)
            warm = mix(np.broadcast_to(hexrgb("#ff9a3c"), col.shape), hexrgb("#ffd59a"), dense * 0.5)
            emit = (lights[:, None] * warm * 0.95).astype(F32)
        return col, emit

    water = 0.0 if motif in ("river", "coast") else None
    xmask = None
    if motif == "compass":
        def xmask(x, z):
            return smoothstep(1450, 1750, np.hypot(x, z - 2600.0))
    canopy = treeline(n, 0, 1e9, 0.62, crown=9, tree_h=14, scale=700, xmask=xmask)
    st.ground(height, overlay=overlay, water=water, canopy=canopy, snow_line=1500 if motif == "contour" else 2200,
              sand_band=6.0, z_far=40000, samples=900)
    if subject == "stadium":
        st.add(B.stadium(0, 0, 1500, crowd=0.9, seed=seed))
    st.render(water_color="#2f5f7a", calm=1.5)
    st.mist(0.3, near=6000, far=30000, patchy=0.2)
    return st.finish(painterly=3)
