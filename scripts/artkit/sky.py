"""Sky dome, sun and moon, stars, and volumetric-looking clouds painted in screen space."""

from __future__ import annotations

import math

import numpy as np

from .core import F32, H, W, XX, YY, blur, hexrgb, lerp, shift, smoothstep


def paint_sky(sc):
    """Gradient sky by view elevation, Rayleigh-ish darkening overhead and a Mie glow around the sun."""
    stops = sc.pal["sky"]
    hz = sc.hz
    t = np.clip((hz - YY[:, :1]) / max(hz, 1.0), 0, 1) ** 0.85
    pos = [0.0, 0.16, 0.5, 1.0]
    base = np.stack([np.interp(t[:, 0], pos, [s[c] for s in stops[::-1]]) for c in range(3)], -1).astype(F32)
    sky = np.broadcast_to(base[:, None, :], (H, W, 3)).copy()
    dx, dy = sc.ray_dirs(YY, XX)
    n = np.sqrt(dx * dx + dy * dy + 1)
    cosang = (dx * sc.sun_dir[0] + dy * sc.sun_dir[1] + sc.sun_dir[2]) / n
    ang = np.arccos(np.clip(cosang, -1, 1))
    glow = np.exp(-ang / 0.07) * 0.6 + np.exp(-ang / 0.38) * 0.32 + np.exp(-ang / 1.2) * 0.12
    if sc.night:
        glow *= 0.3
    low = smoothstep(0.55, 0.0, t)  # glow is strongest near the horizon
    sky = lerp(sky, sc.pal["sun"], (np.clip(glow * (0.55 + 0.45 * low), 0, 1) * 0.9)[..., None])
    # Slight brightening right at the horizon (thick air).
    sky = lerp(sky, sc.pal["haze"], (np.exp(-np.maximum(hz - YY, 0) / 18.0) * 0.35)[..., None])
    sc.rgb[:] = sky
    if sc.night:
        paint_stars(sc)
    if sc.disc and sc.sun_px is not None:
        sx, sy = sc.sun_px
        r = 30 if sc.night else 24
        d = np.hypot(XX - sx, YY - sy)
        disc = smoothstep(r + 1.8, r - 1.2, d)
        if sc.night:
            core = sc.pal["sun"] * 1.08
            craters = sc.noise.fbm((XX - sx) / 9, (YY - sy) / 9, 3) * 0.5 + 0.5
            core_img = core * (0.86 + 0.16 * craters)[..., None]
            sc.rgb[:] = lerp(sc.rgb, core_img, disc[..., None])
        else:
            sc.over(np.clip(sc.pal["sun"] * 1.15, 0, 1.2), disc)
        sc.glow += disc * 1.2 + np.exp(-d / (r * 1.5)) * 0.25
    sc.sky_img = sc.rgb.copy()


def paint_stars(sc, n=1400):
    rng = sc.rng
    xs = rng.integers(0, W, n)
    ys = (rng.random(n) ** 1.4 * sc.hz * 0.98).astype(int)
    br = rng.random(n) ** 4 * 1.2
    layer = np.zeros((H, W), F32)
    layer[ys, xs] = br
    layer = np.maximum(layer, blur(layer, 1.0) * 4)
    tint = np.array([0.92, 0.95, 1.0], F32)
    sc.rgb += layer[..., None] * tint
    band = np.exp(-((YY - (0.05 * H + XX * 0.22)) / (H * 0.1)) ** 2)
    milky = (sc.noise.fbm(XX / 140, YY / 140, 5) * 0.5 + 0.5) * band
    sc.rgb += (milky ** 2 * 0.12)[..., None] * np.array([0.75, 0.78, 1.0], F32)
    sc.glow += layer * 0.4


def _blobs_cumulus(rng, cx, base_y, width, height):
    blobs = []
    n = int(6 + width / 45)
    for i in range(n):
        u = (i + 0.5 + (rng.random() - 0.5) * 0.7) / n * 2 - 1
        prof = (1 - u * u) ** 0.8
        top = height * prof * (0.7 + 0.35 * rng.random())
        r = width * (0.07 + 0.1 * prof) * (0.8 + 0.4 * rng.random())
        y = max(base_y - top + r * 0.8, base_y - r * 0.55)
        blobs.append((cx + u * width * 0.5, y, r))
    # Secondary billows over the upper outline (the cauliflower look).
    for x, y, r in list(blobs):
        for _ in range(3):
            a = rng.uniform(-math.pi * 0.92, -math.pi * 0.08)
            rr = r * (0.3 + 0.3 * rng.random())
            px, py = x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.85
            if py + rr * 0.5 < base_y:
                blobs.append((px, py, rr))
    return blobs


def cloud(sc, cx, base_y, width, height, haze=0.0, density=1.0, softness=0.08, billow=1.0, flat=1.0,
          blobs=None, alpha=1.0, glow=0.0, layer="sky"):
    """Paint one cloud from metaballs. Light is marched through the density towards the sun."""
    rng = sc.rng
    blobs = blobs if blobs is not None else _blobs_cumulus(rng, cx, base_y, width, height)
    arr = np.array(blobs, F32)
    pad = int(arr[:, 2].max() * 0.6 + 8)
    x0 = int(max(0, (arr[:, 0] - arr[:, 2]).min() - pad))
    x1 = int(min(W, (arr[:, 0] + arr[:, 2]).max() + pad))
    y0 = int(max(0, (arr[:, 1] - arr[:, 2]).min() - pad))
    y1 = int(min(H, (arr[:, 1] + arr[:, 2] * 0.6).max() + pad))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(F32)
    r_med = float(np.median(arr[:, 2]))
    # Domain warp gives the boiling, lumpy outline.
    sc_n = sc.noise
    wscale = max(r_med * 0.7, 3.0)
    wx = sc_n.fbm(xs / wscale + 3.1, ys / wscale, 4) * r_med * 0.2 * billow
    wy = sc_n.fbm(xs / wscale - 7.7, ys / wscale + 1.3, 4) * r_med * 0.2 * billow
    px, py = xs + wx, ys + wy
    dens = np.zeros(xs.shape, F32)
    for bx, by, br in arr:
        lx0, lx1 = int(max(x0, bx - br * 2.2)), int(min(x1, bx + br * 2.2))
        ly0, ly1 = int(max(y0, by - br * 2.2)), int(min(y1, by + br * 2.2))
        if lx1 <= lx0 or ly1 <= ly0:
            continue
        sl = (slice(ly0 - y0, ly1 - y0), slice(lx0 - x0, lx1 - x0))
        d2 = ((px[sl] - bx) ** 2 + (py[sl] - by) ** 2) / (br * br)
        dens[sl] += np.exp(-d2 * 1.6)
    fine = sc_n.fbm(xs / max(r_med * 0.18, 1.5), ys / max(r_med * 0.18, 1.5), 4)
    dens = dens * (1 + fine * 0.1 * billow)
    if flat:
        dens *= smoothstep(base_y + r_med * 0.18, base_y - r_med * 0.25, ys) ** flat
    dens *= density
    edge = smoothstep(0.42 - softness, 0.42 + softness, dens)
    if edge.max() <= 0.01:
        return
    # March towards the light through the density to find how much sunlight reaches each point.
    L = sc.light2d
    lxy = np.array([L[0], L[1]], F32)
    nrm = float(np.hypot(*lxy))
    tau = np.zeros_like(dens)
    if nrm > 0.05:
        step = r_med * 0.22
        ux, uy = lxy / nrm
        for k in range(1, 9):
            tau += shift(dens, -int(round(uy * step * k)), -int(round(ux * step * k)))
        tau *= nrm
    thick = blur(dens, r_med * 0.5)
    trans = np.exp(-(tau * 0.2 + thick * 0.25))
    gy, gx = np.gradient(blur(dens, max(1.0, r_med * 0.12)))
    k = r_med * 0.9
    nx, ny = -gx * k, -gy * k
    nn = np.sqrt(nx * nx + ny * ny + 1)
    lam = (nx * L[0] + ny * L[1] + L[2]) / nn
    top = np.clip(-ny / nn, 0, 1)
    shade = np.clip(0.12 + trans * 0.55 + np.clip(lam, 0, 1) * 0.3 + top * 0.25, 0, 1.15)
    # Underside is lit by the ground and sky: blue-grey rather than black.
    base_shadow = smoothstep(base_y - r_med * 1.6, base_y, ys)
    shade *= 1 - base_shadow * 0.25
    pal = sc.pal
    sky_amb = lerp(pal["cloud_dark"], pal["sky"][1], 0.2)
    s = shade[..., None]
    col = np.where(s < 0.55, lerp(sky_amb, pal["cloud_shade"], s / 0.55), lerp(pal["cloud_shade"], pal["cloud_lit"], np.clip((s - 0.55) / 0.5, 0, 1.2)))
    # Silver lining: thin edges glow when the sun is behind or beside the cloud.
    if sc.sun_px is not None:
        sx, sy = sc.sun_px
        near = np.exp(-np.hypot(xs - sx, ys - sy) / (W * 0.35))
        rim = smoothstep(0.9, 0.35, dens) * edge * near * 0.9
        col = lerp(col, pal["sun"] * 1.1, np.clip(rim, 0, 1)[..., None])
        sc.glow[y0:y1, x0:x1] += rim * 0.4
    if haze:
        col = lerp(col, lerp(pal["haze"], pal["sky"][3], 0.4), haze)
    if glow:
        sc.glow[y0:y1, x0:x1] += edge * glow
    sc.over(col, edge * alpha, region=(y0, y1, x0, x1))


def cloudscape(sc, count=7, top=0.03, bottom=None, scale=1.0, towering=0.0, cover=1.0):
    """Perspective field of cumulus: small and hazy near the horizon, large and crisp overhead."""
    bottom = bottom if bottom is not None else sc.hz / H - 0.02
    rng = sc.rng
    items = []
    for i in range(count):
        near = rng.random() ** 0.9
        y = H * lerp(bottom, top + 0.22, near)
        w = W * (0.06 + 0.3 * near ** 1.4) * scale * (0.75 + 0.5 * rng.random())
        h = w * (0.32 + 0.25 * rng.random()) * (1 + towering * 1.4)
        x = W * ((i + 0.2 + rng.random() * 0.6) / count) + (rng.random() - 0.5) * 60
        items.append((near, x, y, w, h))
    for near, x, y, w, h in sorted(items):
        cloud(sc, x, y, w, h, haze=0.55 * (1 - near) ** 2, density=cover, softness=0.05 + 0.08 * (1 - near))


def cloud_bank(sc, y, height, amount=0.8, dark=0.0):
    """A low continuous bank of cloud along the horizon (behind mountains or over the sea)."""
    rng = sc.rng
    x = -80.0
    while x < W + 80:
        w = 120 + rng.random() * 220
        cloud(sc, x, y, w * 1.4, height * (0.6 + 0.8 * rng.random()), haze=0.45, softness=0.1, density=amount)
        x += w * 0.7


def stratus(sc, y0, y1, amount=0.6, dark=0.3):
    """Overcast layer of soft stratiform cloud (monsoon skies)."""
    n = sc.noise.fbm(XX / 260, YY / 70, 5) * 0.5 + 0.5
    n2 = sc.noise.fbm(XX / 90 + 4, YY / 30, 4) * 0.5 + 0.5
    band = smoothstep(y0 - 30, y0 + 40, YY) * smoothstep(y1 + 30, y1 - 50, YY)
    dens = np.clip((n * 0.7 + n2 * 0.4 - 0.35) * 1.8, 0, 1) * band * amount
    under = smoothstep(0.2, 0.9, dens)
    col = lerp(sc.pal["cloud_shade"], sc.pal["cloud_dark"], (under * dark)[..., None])
    lit = np.clip(-np.gradient(blur(dens, 6), axis=0) * 30, 0, 1)
    col = lerp(col, sc.pal["cloud_lit"], (lit * 0.6)[..., None])
    sc.over(col, np.clip(dens * 1.2, 0, 1))


def cirrus(sc, amount=0.35, top=0.0, bottom=0.35):
    n = sc.noise.fbm(XX / 520, YY / 26, 5) * 0.5 + 0.5
    streak = sc.noise.fbm(XX / 90, YY / 6, 3) * 0.5 + 0.5
    band = smoothstep(H * top, H * (top + 0.1), YY) * smoothstep(H * bottom, H * (bottom - 0.1), YY)
    a = np.clip((n - 0.5) * 2.5, 0, 1) * (0.5 + streak * 0.6) * band * amount
    sc.over(lerp(sc.pal["cloud_lit"], sc.pal["sun"], 0.3), np.clip(a, 0, 0.8))


def light_rays(sc, strength=0.15):
    if sc.sun_px is None:
        return
    sx, sy = sc.sun_px
    ang = np.arctan2(YY - sy, XX - sx)
    rays = sc.noise.fbm(ang * 9.0, np.zeros_like(ang), 4) * 0.5 + 0.5
    d = np.hypot(XX - sx, YY - sy)
    a = np.clip(rays - 0.45, 0, 1) * np.exp(-d / (W * 0.55)) * strength * smoothstep(0, 60, d)
    sc.rgb += a[..., None] * sc.pal["sun"]


def rain(sc, amount=0.5, slant=0.25, region=None):
    rng = sc.rng
    layer = np.zeros((H, W), F32)
    n = int(9000 * amount)
    xs = rng.random(n) * W
    ys = rng.random(n) * H
    ln = 8 + rng.random(n) * 18
    for k in range(6):
        t = k / 5
        xi = np.clip((xs + slant * ln * t).astype(int), 0, W - 1)
        yi = np.clip((ys + ln * t).astype(int), 0, H - 1)
        layer[yi, xi] = np.maximum(layer[yi, xi], 0.5 + 0.5 * rng.random(n))
    layer = blur(layer, 0.6) * 1.6
    sc.over(lerp(sc.pal["cloud_lit"], sc.pal["haze"], 0.5), np.clip(layer * 0.35, 0, 1))


def smoke_plume(sc, x, y, height, width, lean=0.3, color=None, dark=0.3, alpha=0.85):
    """A billowing column of smoke or steam rising from (x, y)."""
    rng = sc.rng
    blobs = []
    n = 14
    for i in range(n):
        t = i / (n - 1)
        r = width * (0.25 + 1.2 * t) * (0.8 + 0.4 * rng.random())
        blobs.append((x + lean * height * t ** 1.4 + (rng.random() - 0.5) * r * 0.5, y - height * t, r))
    pal = dict(sc.pal)
    if color is not None:
        sc.pal = dict(sc.pal)
        c = hexrgb(color)
        sc.pal["cloud_lit"] = c
        sc.pal["cloud_shade"] = c * (1 - dark)
        sc.pal["cloud_dark"] = c * (1 - dark * 1.6)
    cloud(sc, x, y + width, width, height, blobs=blobs, flat=0, softness=0.12, alpha=alpha)
    sc.pal = pal
