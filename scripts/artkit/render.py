"""Compose terrain, objects and water into the scene canvas."""

from __future__ import annotations

import numpy as np

from .core import F32, H, W, hexrgb, lerp, smoothstep
from . import terrain as tr


def render(sc, T=None, models=(), water_color="#2f5f7a", calm=1.0, glitter=1.0, shore_foam=0.0):
    """Render the landscape ``T`` and SDF ``models`` over the sky already painted on ``sc.rgb``."""
    from . import sdf

    background = sc.rgb.copy()
    rows = np.arange(H)
    img = background.copy()
    depth = np.full((H, W), np.inf, F32)
    info = None
    if T is not None:
        vis = tr.visibility(sc, T, sc.cam, rows)
        sc.vis_table = vis[1]
        col, info = tr.shade(sc, T, vis, sc.cam, rows)
        img[info.ri, info.ci] = col
        depth = vis[0].copy()
        if info.emit is not None:
            sc.glow[info.ri, info.ci] += np.clip(info.emit.mean(axis=1) * 2.5, 0, 1.5)
    if models:
        sdf.render(sc, models, sc.cam, rows, img, depth, T)
    if T is not None and T.water_level is not None and info is not None and info.water.any():
        wl = T.water_level
        mcam = sc.cam.copy()
        mcam[1] = 2 * wl - sc.cam[1]
        r0 = int(max(0, np.floor(2 * sc.hz - H) - 24))
        r1 = int(min(H, np.ceil(sc.hz) + 24))
        mrows = np.arange(r0, r1)
        start = _water_start(info)
        mvis = tr.visibility(sc, T, mcam, mrows, mirror_start=start * 0.98)
        mcol, minfo = tr.shade(sc, T, mvis, mcam, mrows, reflection=True)
        mz = mvis[0]
        mimg = background[r0:r1].copy()
        mimg[minfo.ri, minfo.ci] = mcol
        mdepth = mz.copy()
        if models:
            sdf.render(sc, models, mcam, mrows, mimg, mdepth, T, mirror=True)
        _water(sc, info, img, mimg, mdepth, r0, hexrgb(water_color), calm, glitter, shore_foam, T, background)
    sc.rgb[:] = img
    sc.depth = depth
    return info


def _water_start(info):
    """Per column, the distance where the main water body begins (ignoring small near puddles)."""
    ci = info.ci[info.water]
    dist = info.dist[info.water]
    start = np.full(W, np.inf, F32)
    if len(ci) == 0:
        return start
    order = np.lexsort((dist, ci))
    ci, dist = ci[order], dist[order]
    first = np.searchsorted(ci, np.arange(W), side="left")
    last = np.searchsorted(ci, np.arange(W), side="right")
    count = last - first
    has = count > 0
    pick = first + (count * 0.15).astype(int)
    start[has] = dist[np.clip(pick[has], 0, len(dist) - 1)]
    return start


def _water(sc, info, img, mimg, mdepth, r0, wcol, calm, glitter, foam, T, background):
    m = info.water
    ri, ci = info.ri[m], info.ci[m]
    x, z, dist = info.x[m], info.z[m], info.dist[m]
    e = np.maximum(dist / sc.f, 0.02)
    n = sc.noise
    # Wave slopes: long swell plus wind ripples, stretched across the view.
    amp = 0.028 / calm
    wx = (n.fbm(x / 9.0, z / 3.2, 5, e=e / 3.2) * 0.7 + n.fbm(x / 40, z / 14, 3) * 0.5) * amp
    wz = (n.fbm(x / 9.0 + 13.1, z / 3.2 - 4.2, 5, e=e / 3.2) * 0.7 + n.fbm(x / 40 + 7, z / 14, 3) * 0.5) * amp
    ry = (2 * sc.hz - ri) - wz * sc.f * 1.1 - r0
    rx = ci + wx * sc.f * 0.6
    # Steep views reflect sky above the top of the frame; the mirror buffer does not cover it.
    above = ry < 0
    ry = np.clip(np.round(ry).astype(int), 0, mimg.shape[0] - 1)
    rx = np.clip(np.round(rx).astype(int), 0, W - 1)
    refl = mimg[ry, rx]
    # A reflection can only come from beyond the water point; otherwise fall back to the sky.
    bad = (mdepth[ry, rx] < dist * 0.9) | above
    if bad.any():
        refl[bad] = background[np.clip(ry[bad] + r0, 0, H - 1), rx[bad]]
    dy = info.dy[m]
    dx = info.dx[m]
    nrm = np.sqrt(dx * dx + dy * dy + 1)
    cos_t = np.clip(-dy / nrm + wz * 0.6, 0.02, 1)
    fres = 0.03 + 0.97 * (1 - cos_t) ** 5
    fres = np.clip(fres * 1.15 + 0.12, 0, 1)
    body = wcol * (sc.pal["amb"] * sc.amb_i * 0.9 + sc.pal["sun"] * sc.sun_i * 0.25)
    ground = T.height(x, z, e)
    wd = T.water_level - ground
    shallow = smoothstep(2.5, 0.0, wd)
    body = lerp(body, body * 1.35 + 0.05, shallow[:, None] * 0.7)
    col = lerp(body, refl, fres[:, None])
    if foam:
        f = smoothstep(0.9, 0.0, wd) * (n.fbm(x / 3, z / 1.5, 3) * 0.5 + 0.6)
        col = lerp(col, np.array([0.95, 0.97, 0.97], F32) * sc.pal["sun"], (np.clip(f, 0, 1) * foam)[:, None])
    if glitter and sc.sun_dir[1] > 0:
        S = sc.sun_dir
        vx, vy, vz = dx / nrm, dy / nrm, 1 / nrm
        nx, ny, nz = -wx * 4, np.ones_like(wx), -wz * 4
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / nn, ny / nn, nz / nn
        dot = vx * nx + vy * ny + vz * nz
        rx_, ry_, rz_ = vx - 2 * dot * nx, vy - 2 * dot * ny, vz - 2 * dot * nz
        spec = np.clip(rx_ * S[0] + ry_ * S[1] + rz_ * S[2], 0, 1) ** 900
        sheen = np.clip(rx_ * S[0] + ry_ * S[1] + rz_ * S[2], 0, 1) ** 40
        g = (spec * 6 + sheen * 0.25) * glitter * sc.sun_i
        col = col + g[:, None] * sc.pal["sun"]
        sc.glow[ri, ci] += np.clip(spec * 3, 0, 2) * glitter
    col = sc.apply_fog(col, dist, dx, dy, height=np.full_like(dist, T.water_level))
    img[ri, ci] = col
