"""Paint every backdrop under frontend/public/art and docs/art.

Each file is a procedurally rendered, painterly scene (see scripts/artkit) wrapped as a WebP image inside an
SVG, so file names, markup and the data-art motifs checked by tests/test_india_maps.py stay the same.

    python scripts/paint_art.py                    # every file (about 2 hours on 4 cores)
    python scripts/paint_art.py taj red-fort       # only names containing one of these substrings
    python scripts/paint_art.py --list             # print the file -> scene mapping
    python scripts/paint_art.py maps- --sheet s.png  # also write a contact sheet of what was painted

Requires numpy and Pillow (scripts/requirements-art.txt). Output is deterministic: each file's seed is the
CRC32 of its name.
"""

from __future__ import annotations

import argparse
import html
import io
import os
import re
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART_DIRS = [ROOT / "frontend" / "public" / "art", ROOT / "docs" / "art"]
sys.path.insert(0, str(Path(__file__).resolve().parent))


def S(arch, **kw):
    return arch, kw


def mon(build, setting="lawn", bk=None, **kw):
    return "monument", dict(build=build, setting=setting, bk=bk or {}, **kw)


def stadium(sport, time="summer", **kw):
    return "stadium_scene", dict(sport=sport, time=time, **kw)


def maps(motif, time="summer", **kw):
    return "aerial", dict(motif=motif, time=time, **kw)


TAJ = dict(dist_k=3.4, cam_k=0.3)
GATE = dict(dist_k=3.2, cam_k=0.35)
HARAPPA = dict(cam_h=30, horizon=0.5)
GOLDEN_TEMPLE = dict(rot=1.2)
DOME = dict(dome=1.0)

# file name -> (scene archetype, keyword arguments). Every file in ART_DIRS must appear here.
SCENES = {
    # Agriculture, environment and landscapes
    "agriculture.svg": S("farmland", crop="wheat", time="golden"),
    "crop-production.svg": S("farmland", crop="mixed", canal=True),
    "farm-inputs.svg": S("farmland", crop="green", time="morning", pylons=True),
    "nutrition.svg": S("farmland", crop="mustard", time="morning"),
    "monsoon-fields.svg": S("paddies"),
    "captain-machchhar.svg": S("paddies", rain=0.5),
    "rural-banks.svg": S("paddies", time="golden", rain=0.0),
    "welfare.svg": S("paddies", time="morning", rain=0.0),
    "state-welfare.svg": S("paddies", time="dusk", rain=0.0, palms=False),
    "health.svg": S("paddies", time="golden", rain=0.0, palms=False),
    "backwaters.svg": S("backwaters"),
    "lifespan.svg": S("backwaters", time="morning"),
    "pensions.svg": S("backwaters", time="dusk"),
    "environment.svg": S("forest"),
    "forests-land.svg": S("forest", time="summer", mist=0.2),
    "climate-weather.svg": S("forest", time="monsoon", mist=0.6, clouds="overcast"),
    "epic-routes.svg": S("forest", time="golden", mist=0.3),
    "red-corridor.svg": S("forest", time="summer", mist=0.5, stream=False, exposure=1.35),
    "himalaya.svg": S("himalaya"),
    "vedic-journeys.svg": S("himalaya", time="dawn", village=False, chorten=False, mist=0.4),
    "kashmir-valley.svg": S("lake_valley"),
    "northeast-hills.svg": S("misty_hills"),
    "toy-train-hills.svg": S("misty_hills", train=True, mist=0.35),
    "state-health.svg": S("misty_hills", time="golden", tea=True, mist=0.3),
    "epidemiology.svg": S("misty_hills", time="summer", mist=0.3),
    "disasters.svg": S("coast", storm=True, time="monsoon"),
    "water-coastal.svg": S("coast"),
    "water-global.svg": S("coast", time="golden", lighthouse=False),
    # Heritage and monuments
    "taj-mahal.svg": mon("taj_mahal", "garden_pool", **TAJ),
    "red-fort.svg": mon("red_fort", "lawn", time="golden"),
    "heritage-sites.svg": mon("qutub_minar", "lawn", time="golden"),
    "visitor-trends.svg": mon("qutub_minar", "lawn", time="morning", trees="mixed"),
    "delhi-police.svg": mon("india_gate", "plaza", time="dusk", **GATE),
    "tourism.svg": mon("gateway_of_india", "waterfront", time="morning", dist_k=5.5),
    "lotus-temple.svg": mon("lotus_temple", "lawn", time="morning"),
    "konark-sun-temple.svg": mon("konark", "lawn", time="morning", trees="palm"),
    "hampi.svg": mon("dravida_vimana", "hills", time="golden", dist_k=3.0),
    "southern-dynasties.svg": mon("gopuram", "lawn", time="golden", trees="palm", bk=dict(painted=True)),
    "sikh-journeys.svg": mon("golden_temple", "sarovar", time="dawn", bk=GOLDEN_TEMPLE),
    "varanasi-ghats.svg": S("ghats", time="dusk"),
    "epics-faiths.svg": S("ghats", time="dawn"),
    "buddhist-journeys.svg": mon("stupa", "lawn", time="dawn", mist=0.3),
    "ancient-empires.svg": mon("stupa", "lawn", time="morning", dist_k=2.6),
    "kushan-empire.svg": mon("stupa", "mountain", time="winter", back="mountains"),
    "maurya-empire.svg": mon("ashoka_pillar", "lawn", time="golden", dist_k=3.0),
    "magadha-nanda.svg": mon("city_gate_palisade", "river", time="morning"),
    "mahajanapadas.svg": mon("city_gate_palisade", "lawn", time="dawn"),
    "gupta-empire.svg": mon("nagara_temple", "hills", time="golden"),
    "harsha-empire.svg": mon("nagara_temple", "river", time="dawn"),
    "jain-journeys.svg": mon("nagara_temple", "mountain", time="morning", back="mountains"),
    "satavahana-empire.svg": mon("cave_facade", "hills", time="morning", dist_k=1.45),
    "indo-greek.svg": mon("greek_ruins", "hills", time="golden"),
    "alexander-campaign.svg": mon("tents", "river", time="golden"),
    "folk-stories.svg": S("bazaar", time="dusk"),
    "states.svg": mon("hawa_facade", "urban", time="golden"),
    # Indus Valley
    "indus-valley.svg": mon("harappan_city", "desert", time="golden", **HARAPPA),
    "indus-script.svg": mon("harappan_city", "desert", time="winter", **HARAPPA),
    "harappan-seals.svg": mon("harappan_city", "desert", time="morning", dist_k=1.6, cam_h=20, horizon=0.5),
    "ivc-architecture.svg": mon("harappan_city", "desert", time="summer", cam_h=24, horizon=0.5),
    "ivc-artifacts.svg": mon("harappan_city", "desert", time="dusk", **HARAPPA),
    "ivc-excavations.svg": mon("harappan_city", "desert", time="golden", cam_h=42, horizon=0.45, dry=0.5),
    "indus-trade.svg": S("harbour", time="dawn"),
    # Civic, courts, elections and finance
    "parliament.svg": mon("parliament_round", "plaza", time="golden"),
    "elections.svg": mon("parliament_round", "plaza", time="morning"),
    "election-compare.svg": mon("parliament_round", "lawn", time="summer"),
    "lok-sabha.svg": mon("parliament_round", "lawn", time="golden"),
    "vote-map.svg": mon("parliament_round", "plaza", time="dusk"),
    "ballot-box.svg": mon("indo_saracenic", "lawn", time="morning"),
    "assembly-results.svg": mon("indo_saracenic", "plaza", time="golden"),
    "eci-building.svg": mon("secretariat", "plaza", time="summer"),
    "union-budget.svg": mon("secretariat", "plaza", time="golden"),
    "union-receipts.svg": mon("secretariat", "plaza", time="morning"),
    "state-fiscal-welfare.svg": mon("secretariat", "lawn", time="dusk"),
    "modi-midterms.svg": mon("secretariat", "plaza", time="dawn"),
    "judiciary.svg": mon("classical", "plaza", time="golden", bk=DOME),
    "supreme-court.svg": mon("classical", "lawn", time="golden", bk=DOME),
    "supreme-civil.svg": mon("classical", "plaza", time="morning", bk=DOME),
    "supreme-criminal.svg": mon("classical", "lawn", time="dusk", bk=DOME),
    "high-court.svg": mon("indo_saracenic", "lawn", time="morning", trees="mixed"),
    "district-court.svg": mon("indo_saracenic", "lawn", time="golden"),
    "law-justice.svg": mon("classical", "lawn", time="dusk"),
    "central-bank.svg": mon("classical", "urban", time="morning"),
    "state-banking.svg": mon("classical", "urban", time="golden"),
    "education.svg": mon("classical", "lawn", time="morning", trees="mixed", bk=DOME),
    "higher-education.svg": mon("indo_saracenic", "lawn", time="golden", trees="mixed"),
    "hospital.svg": mon("classical", "lawn", time="morning"),
    "health-infra.svg": mon("classical", "lawn", time="summer"),
    "state-hospitals.svg": mon("classical", "lawn", time="golden"),
    # United States and Canada
    "us-capitol.svg": mon("us_capitol", "urban", time="summer"),
    "campaign-finance.svg": mon("us_capitol", "urban", time="dusk"),
    "congress-finance.svg": mon("us_capitol", "plaza", time="golden"),
    "india-us-duty.svg": mon("us_capitol", "plaza", time="morning"),
    "white-house.svg": mon("white_house", "lawn", time="summer"),
    "us-elections.svg": mon("white_house", "lawn", time="golden"),
    "funding-mix.svg": mon("white_house", "lawn", time="morning"),
    "india-us-market.svg": S("skyline", time="golden", bridge=True, hmax=240.0),
    "india-us-categories.svg": S("port", time="golden", cranes=4),
    "india-us-products.svg": S("port", time="summer"),
    "india-us-labour.svg": S("industrial", kind="factory", time="summer"),
    "india-us-monthly.svg": S("airport", mode="cargo", time="morning"),
    "india-canada-cepa.svg": mon("peace_tower", "plaza", time="golden"),
    "india-canada-ledgers.svg": S("lake_valley", region="canada"),
    "india-canada-partners.svg": S("skyline", time="dusk", styles=("glass", "teal", "office"), hmax=220.0),
    "india-canada-goods.svg": S("farmland", crop="prairie", silos=True, train=True, time="golden", backlit=True),
    "india-canada-strategic.svg": S("industrial", kind="refinery", time="golden"),
    "india-canada-minerals.svg": S("mine", ore="copper"),
    "india-canada-duty.svg": S("port", time="morning", cranes=2),
    # Economy, markets and society
    "economy.svg": S("skyline", time="golden"),
    "macro-skyline.svg": S("skyline", time="dusk", bridge=True),
    "income-wealth.svg": S("skyline", time="summer", styles=("glass", "teal", "office"), hmax=230.0),
    "borrowing-debt.svg": S("skyline", time="morning", water=False),
    "savings-investment.svg": S("skyline", time="golden", water=False, styles=("office", "warm", "flats")),
    "stock-market.svg": S("skyline", time="dusk", styles=("glass", "teal")),
    "state-economy.svg": S("skyline", time="golden", water=False, styles=("flats", "warm", "office"), hmax=120.0),
    "state-gsdp.svg": S("skyline", time="summer", water=False, styles=("office", "flats"), hmax=140.0),
    "media-press.svg": S("skyline", time="dusk", water=False, styles=("old", "office", "warm"), hmax=110.0),
    "startup-hub.svg": S("skyline", time="dusk", styles=("glass", "teal")),
    "research-lab.svg": S("skyline", time="morning", water=False, styles=("glass", "teal"), hmax=150.0),
    "demographics.svg": S("skyline", time="summer", water=False, styles=("flats", "warm"), hmax=90.0, smog=0.15),
    "pollution-waste.svg": S("skyline", time="summer", water=False, smog=0.55),
    "digital-index.svg": S("skyline", time="night", styles=("glass", "teal")),
    "innovation.svg": S("skyline", time="night", styles=("glass", "office"), bridge=True),
    "patents-ip.svg": S("skyline", time="night", water=False, styles=("teal", "glass")),
    "upi-payments.svg": S("skyline", time="night", water=False),
    "card-spends.svg": S("bazaar", time="night"),
    "payments.svg": S("bazaar", time="dusk", lit=True),
    "commodities.svg": S("bazaar", time="golden"),
    "social.svg": S("bazaar", time="morning"),
    "gender-population.svg": S("bazaar", time="summer"),
    "state-demography.svg": S("bazaar", time="golden"),
    "opinion.svg": S("bazaar", time="morning"),
    "public-opinion.svg": S("bazaar", time="golden"),
    "employment.svg": S("industrial", kind="factory", time="morning"),
    # Industry, energy and mining
    "industry.svg": S("industrial", kind="steel", time="golden"),
    "steel-plant.svg": S("industrial", kind="steel", time="dusk"),
    "iip-monitor.svg": S("industrial", kind="steel", time="morning"),
    "factory-floor.svg": S("industrial", kind="factory", time="golden"),
    "state-industry.svg": S("industrial", kind="factory", time="dusk"),
    "chem-pharma.svg": S("industrial", kind="chem"),
    "food-processing.svg": S("industrial", kind="food", time="morning"),
    "energy-fuel.svg": S("industrial", kind="refinery", time="dusk"),
    "energy-transition.svg": S("energy"),
    "renewables.svg": S("energy", time="morning"),
    "mining.svg": S("mine", ore="coal", time="golden"),
    "mining-output.svg": S("mine", ore="coal"),
    "metal-ores.svg": S("mine", ore="iron"),
    "minerals.svg": S("mine", ore="iron", time="golden"),
    "mineral-prices.svg": S("mine", ore="copper", time="golden"),
    "industrial-minerals.svg": S("mine", ore="lime"),
    "mineral-exports.svg": S("port", time="golden", cranes=2),
    # Defence and security
    "defence.svg": S("warship", time="morning", jets=True),
    "defence-budget.svg": S("warship"),
    "strategic-assets.svg": S("warship", time="dusk"),
    "combat-strength.svg": S("fighters"),
    "defence-exports.svg": S("fighters", time="morning"),
    "counter-terror.svg": S("border", time="dusk"),
    "punjab-border.svg": S("border"),
    "security.svg": S("border", time="morning"),
    "isro-launch.svg": S("launch", flame=True),
    # Transport
    "air-airports.svg": S("airport"),
    "air-airports-top.svg": S("airport", time="summer"),
    "air-finance.svg": S("airport", time="dusk"),
    "air-traffic.svg": S("airport", time="golden"),
    "air-cargo.svg": S("airport", mode="cargo", time="golden"),
    "logistics-air.svg": S("airport", mode="cargo", time="dusk"),
    "air-group.svg": S("airport", mode="takeoff", time="golden"),
    "air-growth.svg": S("airport", mode="takeoff"),
    "air-global.svg": S("above_clouds"),
    "air-routes.svg": S("above_clouds", time="dawn"),
    "global-tourism.svg": S("above_clouds", time="morning"),
    "rail-group.svg": S("railway", livery="lhb", time="golden"),
    "rail-network.svg": S("railway", livery="icf", time="morning"),
    "rail-electrification.svg": S("railway", livery="vande"),
    "rail-global.svg": S("railway", livery="vande", time="morning"),
    "rail-safety.svg": S("railway", livery="lhb", time="monsoon", clouds="overcast"),
    "rail-zones.svg": S("railway", livery="icf", time="golden", setting="desert", catenary=False),
    "rail-freight.svg": S("railway", livery="freight", time="golden"),
    "logistics-rail.svg": S("railway", livery="freight"),
    "rail-station.svg": S("station", time="dusk"),
    "rail-finance.svg": S("station"),
    "rail-fleet.svg": S("station", livery="icf", time="golden"),
    "rail-passenger.svg": S("station", livery="vande", cars=8),
    "metro-atlas.svg": S("metro"),
    "metro-transit.svg": S("metro", time="morning"),
    "auto-highway.svg": S("highway"),
    "logistics-road.svg": S("highway", time="morning"),
    "logistics-modal.svg": S("highway", setting="farm", density=0.9),
    "state-infra.svg": S("highway", setting="farm", time="summer"),
    "infrastructure.svg": S("sea_link"),
    "sea-link.svg": S("sea_link", time="dusk"),
    "logistics-group.svg": S("port", time="golden"),
    "logistics-sea.svg": S("port", time="summer", cranes=4),
    "logistics-revenue.svg": S("port", time="dusk"),
    "port-trade.svg": S("port", time="golden", cranes=3),
    "water-ports.svg": S("port", time="morning"),
    "water-container.svg": S("port", time="morning", cranes=4),
    "water-group.svg": S("harbour", time="golden"),
    "livestock-fisheries.svg": S("harbour"),
    "water-inland.svg": S("inland_water"),
    "water-passenger.svg": S("inland_water", time="morning"),
    # Sport
    "sports.svg": stadium("cricket", time="golden"),
    "cricket.svg": stadium("cricket", time="night"),
    "cricket-batting.svg": stadium("cricket"),
    "cricket-bowling.svg": stadium("cricket", time="golden"),
    "cricket-women.svg": stadium("cricket", time="morning"),
    "football-india.svg": stadium("football", time="golden"),
    "football.svg": stadium("football", time="dusk"),
    "football-players.svg": stadium("football"),
    "football-rankings.svg": stadium("football", time="night"),
    "football-women.svg": stadium("football", time="morning"),
    "hockey-india.svg": stadium("hockey", time="golden"),
    "hockey.svg": stadium("hockey", time="night"),
    "hockey-football.svg": stadium("hockey"),
    "hockey-players.svg": stadium("hockey", time="morning"),
    "hockey-women.svg": stadium("hockey", time="dusk"),
    "athletics.svg": stadium("athletics"),
    "multi-sport-games.svg": stadium("athletics", time="golden"),
    "sports-medals.svg": stadium("athletics", time="morning"),
    "racket-sports.svg": S("court_scene"),
    "chess-kabaddi.svg": S("closeup", subject="chess"),
    "trophy.svg": S("closeup", subject="trophy"),
    "rankings.svg": S("closeup", subject="trophy", time="dusk"),
    "shooting-archery.svg": S("closeup", subject="archery", time="morning"),
    # Maps (aerial views; data-art motifs are fixed by tests/test_india_maps.py)
    "india-maps.svg": maps("contour", time="golden"),
    "maps-india-in-maps.svg": maps("contour"),
    "maps-culture-heritage-sport.svg": maps("contour", time="golden"),
    "maps-industry-energy-technology.svg": maps("contour", time="morning"),
    "maps-mining-natural-resources.svg": maps("contour", time="winter"),
    "maps-pew-research.svg": maps("contour", time="dusk"),
    "maps-state-performance-regional-health.svg": maps("contour", time="summer", clouds="broken"),
    "maps-agriculture-food.svg": maps("river", time="golden"),
    "maps-environment-climate.svg": maps("river", time="monsoon", clouds="broken"),
    "maps-infrastructure-mobility.svg": maps("river"),
    "maps-public-health-epidemiology.svg": maps("river", time="morning"),
    "maps-lower-courts.svg": maps("river", time="winter"),
    "maps-crime-security.svg": maps("rail", time="dusk"),
    "maps-elections-democracy.svg": maps("rail", time="golden"),
    "maps-indian-railways.svg": maps("rail"),
    "maps-logistics-freight.svg": maps("rail", time="morning"),
    "maps-public-finance-states.svg": maps("rail", time="winter"),
    "maps-air-travel-civil-aviation.svg": maps("compass", time="morning"),
    "maps-defence-strategic.svg": maps("compass", time="golden"),
    "maps-economy-markets.svg": maps("compass"),
    "maps-elections.svg": maps("compass", time="dusk"),
    "maps-security-justice-defence.svg": maps("compass", time="winter"),
    "maps-u-s-elections.svg": maps("compass", time="golden", clouds="broken"),
    "maps-judiciary-pending-cases.svg": maps("compass", time="morning", clouds="broken"),
    "maps-environment-agriculture-food.svg": maps("coast", time="golden"),
    "maps-tourism-heritage.svg": maps("coast"),
    "maps-water-transport-shipping.svg": maps("coast", time="morning"),
    "maps-economic.svg": maps("dots"),
    "maps-industry-trends-performance.svg": maps("dots"),
    "maps-innovation-technology.svg": maps("dots"),
    "maps-people-health-society.svg": maps("dots"),
    "maps-union-budget.svg": maps("dots"),
    "maps-payments-digital-banking.svg": maps("dots"),
    "maps-social.svg": maps("dots"),
    "maps-cricket.svg": stadium("cricket", aerial=True),
    "maps-football.svg": stadium("football", time="golden", aerial=True),
    "maps-hockey.svg": stadium("hockey", time="morning", aerial=True),
    "maps-sports.svg": stadium("athletics", aerial=True),
}

# The India in Maps backdrops name their aerial motif in data-art (tests/test_india_maps.py wants all six used).
DATA_ART = {
    name: kw["motif"] for name, (arch, kw) in SCENES.items()
    if arch == "aerial" and (name == "india-maps.svg" or name.startswith("maps-"))
}


def seed_for(name: str) -> int:
    return zlib.crc32(name.encode("utf-8")) & 0xFFFF


def label_for(name: str) -> str:
    """Keep an existing aria-label (e.g. "Economic on the map"); otherwise derive one from the file name."""
    path = ART_DIRS[0] / name
    if path.exists():
        with open(path, encoding="utf-8") as fh:
            head = fh.read(1200)
        m = re.search(r'aria-label="([^"]*)"', head)
        if m and m.group(1).strip():
            return html.unescape(m.group(1))
    words = Path(name).stem.replace("-", " ").split()
    keep = {"us", "upi", "isro", "ivc", "iip", "eci", "ip"}
    return " ".join(w.upper() if w in keep else w for w in words).capitalize() if words else name


def paint(name: str):
    from artkit import monuments, scenes

    arch, kw = SCENES[name]
    kw = dict(kw)
    seed = seed_for(name)
    if arch == "monument":
        build = getattr(monuments, kw.pop("build"))
        bk = kw.pop("bk")
        fn = (lambda x, y, z: build(x, y, z, **bk)) if bk else build
        return scenes.monument(seed, fn, **kw)
    return getattr(scenes, arch)(seed, **kw)


def job(args):
    name, quality, thumb = args
    from artkit.post import svg_document

    t0 = time.time()
    try:
        img = paint(name)
        doc = svg_document(img, label_for(name), DATA_ART.get(name), quality=quality)
        for d in ART_DIRS:
            with open(d / name, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(doc)
        small = None
        if thumb:
            buf = io.BytesIO()
            img.resize((480, 240)).save(buf, "PNG")
            small = buf.getvalue()
        return name, time.time() - t0, len(doc), small, None
    except Exception as exc:  # report and keep painting the rest
        import traceback

        return name, time.time() - t0, 0, None, f"{exc}\n{traceback.format_exc()[-1500:]}"


def contact_sheet(thumbs, path):
    from PIL import Image

    cols = 4
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 480, rows * 240))
    for i, (_, data) in enumerate(thumbs):
        sheet.paste(Image.open(io.BytesIO(data)), ((i % cols) * 480, (i // cols) * 240))
    sheet.save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="substrings of file names to paint (default: all)")
    ap.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 2) - 1)))
    ap.add_argument("--quality", type=int, default=76, help="WebP quality")
    ap.add_argument("--sheet", help="write a contact sheet PNG of the painted files")
    ap.add_argument("--list", action="store_true", help="print the mapping and exit")
    args = ap.parse_args()

    on_disk = {p.name for p in ART_DIRS[0].glob("*.svg")}
    missing = sorted(on_disk - SCENES.keys())
    if missing:
        sys.exit(f"No scene mapped for: {', '.join(missing)}")
    names = sorted(n for n in SCENES if not args.names or any(s in n for s in args.names))
    if args.list:
        for n in names:
            arch, kw = SCENES[n]
            print(f"{n:45s} {arch:14s} {kw}")
        return
    for d in ART_DIRS:
        d.mkdir(parents=True, exist_ok=True)
    thumbs, failed, total = [], [], 0
    t0 = time.time()
    with ProcessPoolExecutor(args.jobs) as ex:
        work = [(n, args.quality, bool(args.sheet)) for n in names]
        for i, (name, secs, size, small, err) in enumerate(ex.map(job, work), 1):
            if err:
                failed.append(name)
                print(f"[{i}/{len(names)}] FAILED {name}: {err}", flush=True)
                continue
            total += size
            print(f"[{i}/{len(names)}] {name} {secs:.0f}s {size / 1024:.0f} KB", flush=True)
            if small:
                thumbs.append((name, small))
    if args.sheet and thumbs:
        contact_sheet(thumbs, args.sheet)
    print(f"Painted {len(names) - len(failed)} files ({total / 1048576:.1f} MB each folder) in {time.time() - t0:.0f}s")
    if failed:
        sys.exit(f"Failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
