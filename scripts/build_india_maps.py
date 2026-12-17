"""Builds the India State/UT outline used by the "India in Maps" choropleths.

Boundaries come from DataMeet's open States layer (CC BY 2.5 IN, https://github.com/datameet/maps), which
follows the Survey of India outline including Ladakh and the merged Dadra & Nagar Haveli and Daman & Diu.
The shapefile is downloaded, projected, simplified and written as compact SVG path strings to
frontend/public/maps/ (shared by both apps). The group's painted backdrops (india-maps.svg, maps-*.svg) come
from scripts/paint_art.py; GROUPS below names the maps-<slug>.svg files it must cover.

    python scripts/build_india_maps.py [path/to/Admin2]
"""
from __future__ import annotations

import json
import math
import re
import struct
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

try:
    from scripts.rbi_state_layer import canonical_state
except ImportError:  # executed directly as scripts/build_india_maps.py
    from rbi_state_layer import canonical_state

ROOT = Path(__file__).resolve().parent.parent
SOURCE_URL = "https://raw.githubusercontent.com/datameet/maps/master/States/Admin2.{ext}"
SOURCE_PAGE = "https://github.com/datameet/maps"
MAP_DIRS = [ROOT / "frontend" / "public" / "maps"]
WIDTH = 1000
TOLERANCE = 0.9  # output pixels
MIN_RING_AREA = 6.0  # square output pixels; smaller islands are dropped unless they are a State/UT's only land
GROUPS = [
    "Economic", "Industry Trends & Performance", "Mining & Natural Resources", "Payments & Digital Banking",
    "State Performance & Regional Health", "Public Health & Epidemiology", "Social", "Environment & Climate",
    "Agriculture & Food", "Defence & Strategic", "Crime & Security", "Judiciary & Pending Cases", "Pew Research",
    "Elections", "U.S. Elections", "Tourism & Heritage", "Air Travel & Civil Aviation", "Indian Railways",
    "Water Transport & Shipping", "Logistics & Freight", "Innovation & Technology", "Sports", "Cricket", "Hockey",
    "Football", "Lower Courts", "Union Budget",
]


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def read_dbf_names(data: bytes) -> list[str]:
    count = struct.unpack("<I", data[4:8])[0]
    header, record = struct.unpack("<HH", data[8:12])
    fields, offset = [], 32
    while data[offset] != 0x0D:
        fields.append((data[offset:offset + 11].split(b"\0")[0].decode(), data[offset + 16]))
        offset += 32
    names = []
    for index in range(count):
        row = data[header + index * record + 1:header + (index + 1) * record]
        position = 0
        for name, length in fields:
            if name == "ST_NM":
                names.append(row[position:position + length].decode("latin1").strip())
            position += length
    return names


def read_shp_polygons(data: bytes) -> list[list[list[tuple[float, float]]]]:
    shapes, offset = [], 100
    while offset < len(data):
        length = struct.unpack(">i", data[offset + 4:offset + 8])[0] * 2
        body = data[offset + 8:offset + 8 + length]
        offset += 8 + length
        if struct.unpack("<i", body[:4])[0] != 5:
            shapes.append([])
            continue
        parts_count, points_count = struct.unpack("<2i", body[36:44])
        parts = list(struct.unpack(f"<{parts_count}i", body[44:44 + 4 * parts_count])) + [points_count]
        base = 44 + 4 * parts_count
        points = [struct.unpack("<2d", body[base + 16 * i:base + 16 * i + 16]) for i in range(points_count)]
        shapes.append([points[parts[i]:parts[i + 1]] for i in range(parts_count)])
    return shapes


def simplify(points: list[tuple[float, float]], tolerance: float) -> list[tuple[float, float]]:
    """Iterative Douglas-Peucker."""
    if len(points) < 4:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        start, end = stack.pop()
        (x1, y1), (x2, y2) = points[start], points[end]
        dx, dy = x2 - x1, y2 - y1
        norm = math.hypot(dx, dy) or 1e-12
        best, index = -1.0, -1
        for i in range(start + 1, end):
            x, y = points[i]
            distance = abs(dy * (x - x1) - dx * (y - y1)) / norm if (dx or dy) else math.hypot(x - x1, y - y1)
            if distance > best:
                best, index = distance, i
        if best > tolerance:
            keep[index] = True
            stack += [(start, index), (index, end)]
    return [point for point, kept in zip(points, keep) if kept]


def ring_area(points: list[tuple[float, float]]) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]))) / 2


def project_factory(bbox: tuple[float, float, float, float]):
    min_lon, min_lat, max_lon, max_lat = bbox
    cos_mid = math.cos(math.radians((min_lat + max_lat) / 2))
    scale = WIDTH / ((max_lon - min_lon) * cos_mid)
    height = (max_lat - min_lat) * scale

    def project(lon: float, lat: float) -> tuple[float, float]:
        return (lon - min_lon) * cos_mid * scale, (max_lat - lat) * scale

    return project, math.ceil(height)


def ring_path(points: list[tuple[float, float]]) -> str:
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in points) + "Z"


def build_states(shp: bytes, dbf: bytes, tolerance: float = TOLERANCE, min_area: float = MIN_RING_AREA) -> dict:
    names = read_dbf_names(dbf)
    shapes = read_shp_polygons(shp)
    if len(names) != len(shapes):
        raise ValueError(f"Shapefile has {len(shapes)} shapes but {len(names)} names")
    bbox = struct.unpack("<4d", shp[36:68])
    project, height = project_factory(bbox)
    states = {}
    for raw_name, rings in zip(names, shapes):
        name = canonical_state(raw_name)
        if not name:
            raise ValueError(f"Unrecognised State/UT name in boundary file: {raw_name}")
        projected = [simplify([project(lon, lat) for lon, lat in ring], tolerance) for ring in rings]
        projected = [ring for ring in projected if len(ring) >= 3]
        largest = max(projected, key=ring_area)
        kept = [ring for ring in projected if ring is largest or ring_area(ring) >= min_area]
        states[name] = "".join(ring_path(ring) for ring in kept)
    return {
        "viewBox": f"0 0 {WIDTH} {height}",
        "source": "DataMeet Community Maps, States layer (Survey of India outline)",
        "sourceUrl": SOURCE_PAGE,
        "license": "CC BY 2.5 IN",
        "states": dict(sorted(states.items())),
    }


def download(folder: Path) -> Path:
    for ext in ("shp", "dbf"):
        with urlopen(SOURCE_URL.format(ext=ext), timeout=120) as response:
            (folder / f"Admin2.{ext}").write_bytes(response.read())
    return folder / "Admin2"


def main(argv: list[str]) -> None:
    with tempfile.TemporaryDirectory() as temp:
        base = Path(argv[1]) if len(argv) > 1 else download(Path(temp))
        shp, dbf = base.with_suffix(".shp").read_bytes(), base.with_suffix(".dbf").read_bytes()
        geometry = build_states(shp, dbf)
    payload = json.dumps(geometry, separators=(",", ":"))
    for folder in MAP_DIRS:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "india-states.json").write_text(payload, encoding="utf-8")
    print(f"{len(geometry['states'])} States/UTs, {len(payload) / 1024:.0f} KB")


if __name__ == "__main__":
    main(sys.argv)
