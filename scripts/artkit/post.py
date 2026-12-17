"""Finishing: painterly filter, bloom, colour grade, grain, and the SVG wrapper."""

from __future__ import annotations

import base64
import io
from xml.sax.saxutils import quoteattr

import numpy as np
from PIL import Image, ImageDraw

from .core import F32, H, W, XX, YY, blur, box_blur, hexrgb, lerp, shift, smoothstep


def kuwahara(img: np.ndarray, r: int) -> np.ndarray:
    """Kuwahara filter: each pixel takes the mean of its calmest quadrant, which reads as brushwork."""
    lum = img @ np.array([0.3, 0.59, 0.11], F32)
    k = max(1, r // 2)

    def box(a):
        return box_blur(box_blur(a, k, 0), k, 1)

    m = box(lum)
    v = box(lum * lum) - m * m
    mc = box(img)
    off = k
    best = np.full(lum.shape, np.inf, F32)
    out = img.copy()
    for dy in (-off, off):
        for dx in (-off, off):
            vs = shift(v, dy, dx)
            ms = shift(mc, dy, dx)
            better = vs < best
            best = np.where(better, vs, best)
            out = np.where(better[..., None], ms, out)
    return out


def grass_strokes(sc, top, count=7000, mask=None, palette=None, length=(3, 26), alpha=0.85, dry=0.0):
    """Brushed grass blades over the near ground, coloured from the rendered image beneath."""
    rng = sc.rng
    img = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    base = np.clip(sc.rgb, 0, 1)
    for _ in range(count):
        y = top + (H - top) * rng.random() ** 0.75
        x = rng.random() * W
        yi, xi = int(min(y, H - 1)), int(min(x, W - 1))
        if mask is not None and not mask[yi, xi]:
            continue
        t = (y - top) / max(H - top, 1)
        ln = (length[0] + (length[1] - length[0]) * t) * (0.6 + 0.8 * rng.random())
        lean = (rng.random() - 0.5) * ln * 0.7
        c = base[yi, xi] * (0.75 + 0.55 * rng.random())
        if palette is not None:
            c = lerp(c, hexrgb(palette[int(rng.integers(0, len(palette)))]), 0.3)
        c = tuple(int(v * 255) for v in np.clip(c, 0, 1)) + (int(255 * alpha * (0.5 + 0.5 * t)),)
        wdt = max(1, int((1 + 2.6 * t) * 2))
        d.line([(x * 2, y * 2), ((x + lean) * 2, (y - ln) * 2)], fill=c, width=wdt)
    layer = np.asarray(img.resize((W, H), Image.LANCZOS), F32) / 255
    sc.over(layer[..., :3], layer[..., 3])


def flowers(sc, top, count=400, colors=("#fff8ea", "#ffd75e", "#f39cb0", "#c4b2ff", "#ff9a5a"), mask=None):
    rng = sc.rng
    img = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(count):
        y = top + (H - top) * rng.random() ** 0.8
        x = rng.random() * W
        if mask is not None and not mask[int(min(y, H - 1)), int(min(x, W - 1))]:
            continue
        t = (y - top) / max(H - top, 1)
        r = (0.7 + 3.0 * t) * 2
        c = hexrgb(colors[int(rng.integers(0, len(colors)))]) * (0.75 + 0.35 * sc.sun_i)
        c = tuple(int(v * 255) for v in np.clip(c, 0, 1))
        d.ellipse([x * 2 - r, y * 2 - r * 0.8, x * 2 + r, y * 2 + r * 0.8], fill=c + (235,))
    layer = np.asarray(img.resize((W, H), Image.LANCZOS), F32) / 255
    sc.over(layer[..., :3], layer[..., 3])


def finish(sc, painterly=4, bloom=0.4, grain=0.016, vignette=0.2, saturation=1.08, contrast=0.16,
           exposure=1.0) -> Image.Image:
    img = np.clip(sc.rgb * exposure, 0, 2.0)
    if painterly:
        img = lerp(img, kuwahara(np.clip(img, 0, 1.5), painterly), 0.8)
    lum = img @ np.array([0.3, 0.59, 0.11], F32)
    bright = np.clip(lum - 0.82, 0, 2) + np.clip(sc.glow, 0, 3) * 0.5
    halo = blur(bright, 10) * 0.55 + blur(bright, 34) * 0.45 + blur(bright, 90) * 0.25
    img = img + halo[..., None] * lerp(sc.pal["sun"], np.ones(3, F32), 0.3) * bloom
    # Filmic shoulder so highlights roll off instead of clipping.
    img = img / (1 + np.maximum(img - 0.8, 0) * 0.9)
    lum = img @ np.array([0.3, 0.59, 0.11], F32)
    img = lum[..., None] + (img - lum[..., None]) * saturation
    img = np.clip(img, 0, 1)
    img = img + (img - img * img) * contrast * (img - 0.4) * 2
    img = img * np.array(sc.grade, F32)
    if vignette:
        d = np.hypot((XX - W / 2) / (W * 0.62), (YY - H * 0.5) / (H * 0.78))
        img *= (1 - vignette * smoothstep(0.6, 1.3, d))[..., None]
    rng = sc.rng
    paper = (rng.random((H, W)).astype(F32) - 0.5) * grain + (sc.noise.screen(7, 3) - 0.5) * grain
    img = img + paper[..., None]
    out = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(out, "RGB")


ANIM_CSS = (
    "@keyframes ij-drift{from{transform:scale(1.02) translate(0,0)}to{transform:scale(1.06) translate(-1.2%,-0.6%)}}"
    ".ij-paint{transform-box:fill-box;transform-origin:50% 50%;animation:ij-drift 48s ease-in-out infinite alternate}"
    "@media (prefers-reduced-motion: reduce){.ij-paint{animation:none}}"
)


def svg_document(image: Image.Image, title: str, data_art: str | None = None, quality=76, size=(W, H)) -> str:
    """Wrap a painted raster as a self-contained SVG (WebP inside) so file names and markup stay the same."""
    if image.size != size:
        image = image.resize(size, Image.LANCZOS)
    buf = io.BytesIO()
    image.save(buf, "WEBP", quality=quality, method=6)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    attr = f" data-art={quoteattr(data_art)}" if data_art else ""
    w, h = size
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'preserveAspectRatio="xMidYMid slice" role="img" aria-label={quoteattr(title)}{attr}>'
        f"<style>{ANIM_CSS}</style>"
        f'<image class="ij-paint" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
        f'href="data:image/webp;base64,{b64}"/></svg>\n'
    )
