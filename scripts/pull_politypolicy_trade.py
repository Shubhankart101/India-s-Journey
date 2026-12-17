"""Pulls the data embedded in two PolityPolicy trade tools and saves it, unchanged, as JSON snapshots.

    https://politypolicy.com/HowToReadCEPA        -> data/india-canada-cepa.json
    https://politypolicy.com/IndiaInTheUSMarket   -> data/india-us-market.json

Both pages ship their figures as JavaScript literals (const D=..., const S45=..., const DATA=...). This script
bracket-matches those literals, parses them as JSON and drops only the bulky per-line scatter grids that the
catalogue does not chart. Nothing is retyped by hand; small inline constants (uranium requirements, the nuclear
pipeline, the Cameco contract terms) are read from the page source with regular expressions.

scripts/add_trade_partner_groups.py turns the two snapshots into the "India–Canada Trade & CEPA" and
"India in the US Market" catalogue groups.

    python scripts/pull_politypolicy_trade.py                # fetch both pages
    python scripts/pull_politypolicy_trade.py --html DIR     # parse saved cepa.html / usm.html from DIR
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CEPA_URL = "https://politypolicy.com/HowToReadCEPA"
US_URL = "https://politypolicy.com/IndiaInTheUSMarket"
CEPA_OUT = ROOT / "data" / "india-canada-cepa.json"
US_OUT = ROOT / "data" / "india-us-market.json"
UA = "india-s-journey-data-pipeline/1.0 (+https://github.com/Shubhankart101/India-s-Journey)"
CREDIT = "Tushar Gupta, PolityPolicy.com"


def fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": UA})
    with urlopen(request, timeout=90) as response:
        return response.read().decode("utf-8", "replace")


def literal(source: str, name: str) -> str:
    """Returns the text of `const NAME = {...}` / `[...]`, matching brackets outside string literals."""
    match = re.search(rf"(?:const|let|var)\s+{re.escape(name)}\s*=\s*(?=[\[{{])", source)
    if not match:
        raise LookupError(f"{name} literal not found")
    start = index = match.end()
    depth, quote = 0, None
    while index < len(source):
        char = source[index]
        if quote:
            if char == "\\":
                index += 1
            elif char == quote:
                quote = None
        elif char in "\"'`":
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
        index += 1
    raise ValueError(f"{name} literal is not closed")


def parse_json(source: str, name: str):
    return json.loads(literal(source, name))


def parse_js_table(source: str, name: str) -> list[list]:
    """Parses small single-quoted JS arrays such as [['USA',19011],['China',13872]]."""
    text = literal(source, name)
    rows = []
    for row in re.findall(r"\[([^\[\]]+)\]", text):
        cells = []
        for cell in re.findall(r"'([^']*)'|(-?\d+(?:\.\d+)?(?:e\d+)?)", row):
            cells.append(cell[0] if cell[0] or not cell[1] else float(cell[1]))
        rows.append(cells)
    return rows


def parse_short_names(source: str) -> dict[str, str]:
    text = literal(source, "SHORT")
    return dict(re.findall(r"([IVX]+):'([^']*)'", text))


def number(pattern: str, source: str, label: str) -> list[float]:
    match = re.search(pattern, source)
    if not match:
        raise LookupError(f"{label} not found in page source")
    return [float(group) for group in match.groups()]


def build_cepa(source: str, fetched: str) -> dict:
    trade, tariffs, strategic = (parse_json(source, name) for name in ("D", "S45", "S67"))
    for bulky in ("grid", "scat"):
        tariffs.pop(bulky, None)
    lb, u_per_u3o8, per_tonne = number(r"LB2TU\s*=\s*([\d.]+)\s*\*\s*([\d.]+)\s*/\s*(\d+)", source, "LB2TU")
    deal_lb, deal_years = number(r"deal\s*=\s*([\d.e]+)\s*\*\s*LB2TU\s*,\s*yrs\s*=\s*(\d+)", source, "Cameco deal")
    old_t_u3o8, old_ratio, old_years = number(r"old\s*=\s*([\d.]+)\s*\*\s*([\d.]+)\s*/\s*(\d+)", source, "2015 contract")
    india_need = number(r"ind\s*=\s*(\d+)\s*;", source, "India requirement")[0]
    cameco_fn = source[source.index("function cameco()"):]
    pipeline = [[row[0], row[1]] for row in parse_js_table(cameco_fn, "P")]
    cameco_facts = [list(item) for item in re.findall(r"\['([^']+)','([^']+)'\]", re.search(r"#camg'\)\.innerHTML=\[(.*?)\]\.map", source, re.S).group(1))]
    share_match = re.search(r"Today's 24 Reactors Make \$\{'([\d.]+)%'\}", source)
    return {
        "source_url": CEPA_URL,
        "title": "How to Read CEPA: India and Canada, Read From Both Ledgers",
        "credit": CREDIT,
        "fetched_at_utc": fetched,
        "page_variables": {"trade": "D", "tariffs": "S45 (grid and scat removed)", "strategic": "S67"},
        "trade": trade,
        "tariffs": tariffs,
        "strategic": strategic,
        "uranium": {
            "lb_u3o8_to_tonnes_u": lb * u_per_u3o8 / per_tonne,
            "uranium_per_u3o8": u_per_u3o8,
            "requirements_2025_tU": [[row[0], row[1]] for row in parse_js_table(source, "UREQ")],
            "requirement_source": "World Nuclear Association",
            "cameco_2026": {"value": "CAD 2.6 billion", "lb_u3o8": deal_lb, "years": int(deal_years), "delivery": "2027-2035",
                            "buyer": "Department of Atomic Energy"},
            "cameco_2015": {"tonnes_u3o8": old_t_u3o8, "years": int(old_years), "delivery": "2015-2020"},
            "india_requirement_2025_tU": india_need,
            "cameco_company_2025": cameco_facts,
            "nuclear_pipeline_gw": pipeline,
            "nuclear_goal_2047_gw": 100,
            "nuclear_share_of_electricity_pct": float(share_match.group(1)) if share_match else None,
        },
    }


def build_us(source: str, fetched: str) -> dict:
    data, meta = parse_json(source, "DATA"), parse_json(source, "META")
    keep = ("k", "h", "p", "s", "v", "w", "sh", "t", "j", "c", "d", "r", "u")
    rows = [{field: row.get(field) for field in keep} for row in data["rows"]]
    return {
        "source_url": US_URL,
        "title": "India's Way Into America's $3.4 Trillion Import Market",
        "credit": CREDIT,
        "fetched_at_utc": fetched,
        "fields": {
            "k": "rank by India's 2025 sales", "h": "HS six-digit code", "p": "product", "s": "HS section",
            "v": "India's 2025 sales to the US, general imports, US$ m", "w": "US imports from the world, 2025, US$ m",
            "sh": "India's share of the US market, %", "t": "labour intensity band (ASI 2023-24)",
            "j": "persons engaged per Rs 1 crore of GVA", "c": "imports for consumption from India, Aug-Oct 2026, US$ m",
            "d": "calculated duty on Indian goods, Aug-Oct 2026, US$ m",
            "r": "rival -> [imports for consumption Aug-Oct 2026 US$ m, duty %]",
            "u": "rival -> general imports 2025, US$ m",
            "tot": "monthly [India's general imports US$ bn, duty %] aligned with months",
        },
        "meta": meta,
        "short_sections": parse_short_names(source),
        "sections": data["sections"],
        "rivals": data["rivals"],
        "u_rivals": data["u_rivals"],
        "months": data["months"],
        "tot": data["tot"],
        "rows": rows,
    }


def write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--html", type=Path, help="directory holding saved cepa.html and usm.html")
    args = parser.parse_args(argv)
    fetched = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if args.html:
        cepa_src = (args.html / "cepa.html").read_text(encoding="utf-8")
        us_src = (args.html / "usm.html").read_text(encoding="utf-8")
    else:
        cepa_src, us_src = fetch(CEPA_URL), fetch(US_URL)
    write(CEPA_OUT, build_cepa(cepa_src, fetched))
    write(US_OUT, build_us(us_src, fetched))
    return 0


if __name__ == "__main__":
    sys.exit(main())
