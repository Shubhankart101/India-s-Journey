"""Shared maths: colour helpers, blur, noise, palettes and the scene camera."""

from __future__ import annotations

import math

import numpy as np

W, H = 1600, 800
F32 = np.float32


def hexrgb(value) -> np.ndarray:
    if isinstance(value, np.ndarray):
        return value.astype(F32)
    if isinstance(value, (tuple, list)):
        return np.array(value, F32)
    v = value.lstrip("#")
    return np.array([int(v[i:i + 2], 16) / 255 for i in (0, 2, 4)], F32)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)


def norm3(x, y, z):
    n = np.sqrt(x * x + y * y + z * z) + 1e-9
    return x / n, y / n, z / n


def box_blur(a: np.ndarray, r: int, axis: int) -> np.ndarray:
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(F32)


def blur(a: np.ndarray, r: float) -> np.ndarray:
    """Approximate gaussian blur (three box passes) over the first two axes."""
    if r < 0.5:
        return a
    k = max(1, int(round(r * 0.6)))
    out = a.astype(F32)
    for _ in range(3):
        out = box_blur(box_blur(out, k, 0), k, 1)
    return out


def blur1d(a: np.ndarray, r: int) -> np.ndarray:
    out = a.astype(F32)
    for _ in range(3):
        out = box_blur(out, max(1, r), 0)
    return out


def shift(a: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """Translate an image, repeating the edge instead of wrapping."""
    h, w = a.shape[:2]
    pad = [(max(dy, 0), max(-dy, 0)), (max(dx, 0), max(-dx, 0))] + [(0, 0)] * (a.ndim - 2)
    p = np.pad(a, pad, mode="edge")
    y0, x0 = max(-dy, 0), max(-dx, 0)
    return p[y0:y0 + h, x0:x0 + w]


# --------------------------------------------------------------------------------------------
# Continuous gradient noise, evaluated at arbitrary points (used for terrain and materials)
# --------------------------------------------------------------------------------------------

M = 4095


class Noise:
    def __init__(self, seed: int):
        rng = np.random.default_rng(seed)
        self.perm = np.concatenate([rng.permutation(M + 1)] * 2).astype(np.int32)
        ang = rng.random(M + 1) * math.tau
        self.gx = np.cos(ang).astype(F32)
        self.gy = np.sin(ang).astype(F32)
        self.vals = rng.random(M + 1).astype(F32)
        self.vals2 = rng.random(M + 1).astype(F32)
        self.vals3 = rng.random(M + 1).astype(F32)
        self.rng = rng

    def hash(self, ix, iy):
        return self.perm[self.perm[ix & M] + (iy & M)]

    def perlin(self, x, y):
        """Gradient noise in roughly [-1, 1]."""
        x = np.asarray(x, F32)
        y = np.asarray(y, F32)
        xf0 = np.floor(x)
        yf0 = np.floor(y)
        xf = x - xf0
        yf = y - yf0
        xi = xf0.astype(np.int64)
        yi = yf0.astype(np.int64)
        u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
        v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
        gx, gy = self.gx, self.gy
        h00 = self.hash(xi, yi)
        h10 = self.hash(xi + 1, yi)
        h01 = self.hash(xi, yi + 1)
        h11 = self.hash(xi + 1, yi + 1)
        n00 = gx[h00] * xf + gy[h00] * yf
        n10 = gx[h10] * (xf - 1) + gy[h10] * yf
        n01 = gx[h01] * xf + gy[h01] * (yf - 1)
        n11 = gx[h11] * (xf - 1) + gy[h11] * (yf - 1)
        a = n00 + (n10 - n00) * u
        b = n01 + (n11 - n01) * u
        return (a + (b - a) * v) * 1.4

    def fbm(self, x, y, octaves=5, lac=2.03, gain=0.5, e=None):
        """Fractal noise in roughly [-1, 1]. ``e`` is the sample footprint: octaves finer than it fade out."""
        total = np.zeros(np.broadcast(x, y).shape, F32)
        amp, freq, norm = 1.0, 1.0, 0.0
        c, s = 0.8, 0.6
        emin = None if e is None else float(np.min(e))
        for i in range(octaves):
            if emin is not None and emin * freq > 1.0:
                norm += amp * (1 - gain ** (octaves - i)) / (1 - gain)
                break
            n = self.perlin(x * freq + i * 17.3, y * freq - i * 9.1)
            if e is not None:
                n = n * smoothstep(1.0, 0.25, e * freq)
            total += n * amp
            norm += amp
            x, y = x * c - y * s, x * s + y * c
            amp *= gain
            freq *= lac
        return total / norm

    def ridged(self, x, y, octaves=6, lac=2.0, gain=0.5, e=None, sharp=2.0):
        """Ridged multifractal in [0, 1]: sharp crests like eroded mountain ridges."""
        total = np.zeros(np.broadcast(x, y).shape, F32)
        amp, freq, norm, weight = 1.0, 1.0, 0.0, 1.0
        c, s = 0.8, 0.6
        emin = None if e is None else float(np.min(e))
        for i in range(octaves):
            if emin is not None and emin * freq > 1.0:
                rest = amp * (1 - gain ** (octaves - i)) / (1 - gain)
                total += 0.45 * rest * weight
                norm += rest
                break
            n = 1 - np.abs(self.perlin(x * freq + i * 31.7, y * freq + i * 11.3))
            n = n ** sharp
            if e is not None:
                n = lerp(F32(0.45), n, smoothstep(1.0, 0.25, e * freq))
            n = n * weight
            weight = np.clip(n * 1.6, 0, 1)
            total += n * amp
            norm += amp
            x, y = x * c - y * s, x * s + y * c
            amp *= gain
            freq *= lac
        return total / norm

    def worley(self, x, y, jitter=0.85):
        """Distance to the nearest feature point (cell units) and that point's random id in [0, 1)."""
        x = np.asarray(x, F32)
        y = np.asarray(y, F32)
        xi = np.floor(x).astype(np.int64)
        yi = np.floor(y).astype(np.int64)
        best = np.full(x.shape, 9.0, F32)
        ident = np.zeros(x.shape, F32)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                cx, cy = xi + dx, yi + dy
                h = self.hash(cx, cy)
                px = cx + 0.5 + (self.vals[h] - 0.5) * jitter
                py = cy + 0.5 + (self.vals2[h] - 0.5) * jitter
                d = (x - px) ** 2 + (y - py) ** 2
                upd = d < best
                best = np.where(upd, d, best)
                ident = np.where(upd, self.vals3[h], ident)
        return np.sqrt(best), ident

    def cell_rand(self, ix, iy, which=0):
        h = self.hash(np.asarray(ix, np.int64), np.asarray(iy, np.int64))
        return (self.vals, self.vals2, self.vals3)[which][h]

    # Screen-space fractal noise, handy for 2D painting.
    def screen(self, cell, octaves=4, gain=0.5, stretch=1.0, w=W, h=H):
        ys, xs = np.mgrid[0:h, 0:w].astype(F32)
        return self.fbm(xs / (cell * stretch), ys / cell, octaves, gain=gain) * 0.5 + 0.5


YY, XX = np.mgrid[0:H, 0:W].astype(F32)


# --------------------------------------------------------------------------------------------
# Times of day. Sun azimuth is degrees right of the view direction; elevation is above the horizon.
# --------------------------------------------------------------------------------------------

TIMES = {
    "summer": dict(sky=["#2b67c6", "#4f8fdc", "#9cc7ef", "#dcecf3"], sun_az=28, sun_el=52, sun="#fff3dc", sun_i=1.25,
                   amb="#86a9d6", amb_i=0.62, haze="#c4dbeb", fog=11000, cloud_lit="#fffdf7", cloud_shade="#a9bfdc",
                   cloud_dark="#7d93ba", disc=False, grade=(1.02, 1.0, 0.98), night=False),
    "morning": dict(sky=["#3c70c2", "#6f9fd9", "#bcd5ea", "#f1e6d5"], sun_az=-38, sun_el=22, sun="#fff0d2", sun_i=1.2,
                    amb="#8ea6cc", amb_i=0.6, haze="#d7dfe5", fog=8500, cloud_lit="#fff6e8", cloud_shade="#aab4cf",
                    cloud_dark="#7e88ad", disc=True, grade=(1.03, 1.0, 0.97), night=False),
    "golden": dict(sky=["#3a5c9e", "#7f86b4", "#e6ad86", "#f9d29b"], sun_az=-24, sun_el=9, sun="#ffcf8a", sun_i=1.25,
                   amb="#8a7fa8", amb_i=0.5, haze="#eec39a", fog=7000, cloud_lit="#ffdcae", cloud_shade="#a88ba2",
                   cloud_dark="#6c5a7f", disc=True, grade=(1.06, 0.99, 0.92), night=False),
    "dusk": dict(sky=["#1c2854", "#4b4880", "#c2758c", "#f5a978"], sun_az=6, sun_el=2.5, sun="#ffb57a", sun_i=0.95,
                 amb="#5f5a8e", amb_i=0.5, haze="#c98a8e", fog=5500, cloud_lit="#ffb48a", cloud_shade="#745a7c",
                 cloud_dark="#3f375c", disc=True, grade=(1.04, 0.96, 0.98), night=False),
    "night": dict(sky=["#050a1d", "#0d183a", "#1b2a56", "#2f4176"], sun_az=30, sun_el=24, sun="#b8c6ee", sun_i=0.32,
                  amb="#24345f", amb_i=0.42, haze="#22305a", fog=6000, cloud_lit="#8696c0", cloud_shade="#2b365e",
                  cloud_dark="#182042", disc=True, grade=(0.96, 1.0, 1.08), night=True),
    "dawn": dict(sky=["#30457c", "#7473a3", "#e3a49e", "#f7d4ae"], sun_az=16, sun_el=4, sun="#ffdcb4", sun_i=1.0,
                 amb="#7c78a6", amb_i=0.55, haze="#e6bfb3", fog=6000, cloud_lit="#ffd6c2", cloud_shade="#9086a8",
                 cloud_dark="#5d5a80", disc=True, grade=(1.03, 0.98, 0.99), night=False),
    "monsoon": dict(sky=["#4a5c70", "#7a8a97", "#b2bcc0", "#d3d5ca"], sun_az=-30, sun_el=40, sun="#f4efdf", sun_i=0.75,
                    amb="#8d9aa6", amb_i=0.8, haze="#bcc5c4", fog=4200, cloud_lit="#eef0ea", cloud_shade="#86929c",
                    cloud_dark="#4f5b69", disc=False, grade=(0.99, 1.02, 1.0), night=False),
    "winter": dict(sky=["#4573b4", "#7fa6d4", "#c2d8ea", "#ecf1f2"], sun_az=-35, sun_el=24, sun="#fff6e8", sun_i=1.15,
                   amb="#9ab1d1", amb_i=0.65, haze="#d6e2ec", fog=9000, cloud_lit="#ffffff", cloud_shade="#b6c4da",
                   cloud_dark="#8e9fbc", disc=True, grade=(1.0, 1.0, 1.03), night=False),
}


class Scene:
    """Painting state: camera, light, palette and the canvas layers."""

    def __init__(self, seed: int, time="summer", horizon=0.6, cam_h=40.0, fov=58.0, sun_az=None, sun_el=None,
                 fog=None, haze=None):
        self.seed = seed
        self.rng = np.random.default_rng(seed)
        self.noise = Noise(seed)
        spec = TIMES[time]
        self.time = time
        self.night = spec["night"]
        self.pal = {k: hexrgb(v) for k, v in spec.items() if isinstance(v, str)}
        self.pal["sky"] = [hexrgb(c) for c in spec["sky"]]
        if haze is not None:
            self.pal["haze"] = hexrgb(haze)
        self.sun_i = spec["sun_i"]
        self.amb_i = spec["amb_i"]
        self.disc = spec["disc"]
        self.grade = spec["grade"]
        self.fog = fog if fog is not None else spec["fog"]
        self.hz = H * horizon
        self.f = (W / 2) / math.tan(math.radians(fov) / 2)
        self.cam = np.array([0.0, cam_h, 0.0], F32)
        az = math.radians(spec["sun_az"] if sun_az is None else sun_az)
        el = math.radians(spec["sun_el"] if sun_el is None else sun_el)
        self.sun_dir = np.array([math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)], F32)
        if self.sun_dir[2] > 0.05:
            self.sun_px = (W / 2 + self.f * self.sun_dir[0] / self.sun_dir[2],
                           self.hz - self.f * self.sun_dir[1] / self.sun_dir[2])
        else:
            self.sun_px = None
        # Screen-space light direction for 2D painting (clouds): x right, y down, z to the viewer.
        lx = self.sun_dir[0]
        ly = -self.sun_dir[1]
        lz = -self.sun_dir[2]
        n = math.sqrt(lx * lx + ly * ly + lz * lz)
        self.light2d = np.array([lx / n, ly / n, max(0.15, lz / n + 0.35)], F32)
        self.light2d /= np.linalg.norm(self.light2d)
        self.rgb = np.zeros((H, W, 3), F32)
        self.depth = np.full((H, W), np.inf, F32)
        self.glow = np.zeros((H, W), F32)
        self.objmask = np.zeros((H, W), bool)
        self.sky_img = None

    # Camera rays (y up, z forward) for pixel centres.
    def ray_dirs(self, ys, xs):
        dx = (xs + 0.5 - W / 2) / self.f
        dy = (self.hz - (ys + 0.5)) / self.f
        return dx.astype(F32), dy.astype(F32)

    def project(self, x, y, z, cam=None):
        cam = self.cam if cam is None else cam
        z = np.maximum(z - cam[2], 1e-3)
        return W / 2 + (x - cam[0]) / z * self.f, self.hz - (y - cam[1]) / z * self.f

    def over(self, color, alpha, region=None):
        a = np.asarray(alpha, F32)[..., None]
        if region is None:
            self.rgb[:] = self.rgb * (1 - a) + np.asarray(color, F32) * a
        else:
            y0, y1, x0, x1 = region
            self.rgb[y0:y1, x0:x1] = self.rgb[y0:y1, x0:x1] * (1 - a) + np.asarray(color, F32) * a

    def fog_color(self, dx, dy, dz=1.0):
        """Colour of the atmosphere along a view direction: haze, warmer towards the sun."""
        n = np.sqrt(dx * dx + dy * dy + dz * dz)
        cosang = (dx * self.sun_dir[0] + dy * self.sun_dir[1] + dz * self.sun_dir[2]) / n
        forward = np.clip(cosang, 0, 1) ** 6
        base = lerp(self.pal["haze"], self.pal["sky"][2], 0.35)
        col = lerp(base, lerp(self.pal["haze"], self.pal["sun"], 0.75), forward[..., None])
        return col

    def apply_fog(self, col, dist, dx, dy, height=None, strength=1.0):
        amt = 1 - np.exp(-((dist / self.fog) ** 1.25) * strength)
        if height is not None:
            amt = amt * np.clip(np.exp(-np.maximum(height, 0) / 3500.0) * 1.1, 0.6, 1)
        return lerp(col, self.fog_color(dx, dy), amt[..., None])
