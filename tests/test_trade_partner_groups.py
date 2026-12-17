import json
from pathlib import Path

import pytest

from scripts.add_trade_partner_groups import build_cepa, build_us
from scripts.pull_politypolicy_trade import literal, parse_js_table, parse_short_names
from scripts.update_all_data import DATASET_REGISTRY, select_steps

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "india-canada-trade-cepa": ("india-canada-cepa.json", build_cepa, "https://politypolicy.com/HowToReadCEPA", 6),
    "india-in-the-us-market": ("india-us-market.json", build_us, "https://politypolicy.com/IndiaInTheUSMarket", 5),
}


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def catalog():
    return load(ROOT / "data" / "catalog.json")


def test_pull_script_reads_page_literals_without_retyping():
    page = (
        "<script>const D = {\"note\":\"closing ]} inside a string\",\"rows\":[[1,2],[3,4]]};"
        "let UREQ=[['USA',19011],['China',13872.5]];"
        "const SHORT={I:'Animals',XI:'Textiles',XVII:'Vehicles & Aircraft'};</script>"
    )
    assert json.loads(literal(page, "D")) == {"note": "closing ]} inside a string", "rows": [[1, 2], [3, 4]]}
    assert parse_js_table(page, "UREQ") == [["USA", 19011.0], ["China", 13872.5]]
    assert parse_short_names(page) == {"I": "Animals", "XI": "Textiles", "XVII": "Vehicles & Aircraft"}
    with pytest.raises(LookupError):
        literal(page, "MISSING")


def test_snapshots_are_registered_and_rebuild_the_catalogue():
    for file_name, *_ in GROUPS.values():
        assert DATASET_REGISTRY[file_name]["step"] == "pull-politypolicy-trade"
    names = {step.name for step in select_steps(["india-us-market.json"])}
    assert {"pull-politypolicy-trade", "export-catalog", "build-explainers"} <= names


@pytest.mark.parametrize("slug", GROUPS)
def test_catalogue_matches_a_fresh_build_of_the_snapshot(catalog, slug):
    file_name, build, _, _ = GROUPS[slug]
    group = build(load(ROOT / "data" / file_name))
    published = next(item for item in catalog["categories"] if item["slug"] == slug)
    assert published == group.category
    in_catalog = {item["key"]: item for item in catalog["indicators"] if item["category"] == published["name"]}
    assert in_catalog == {item["key"]: item for item in group.indicators}


@pytest.mark.parametrize("slug", GROUPS)
def test_trade_group_charts_are_complete_and_credited(catalog, slug):
    _, _, page_url, subgroup_count = GROUPS[slug]
    group = next(item for item in catalog["categories"] if item["slug"] == slug)
    assert len(group["subgroups"]) == subgroup_count
    for art in [group["art"]] + [sub["art"] for sub in group["subgroups"]]:
        for folder in ("frontend/public/art", "docs/art"):
            assert (ROOT / folder / art).is_file(), f"{folder}/{art}"
    subgroups = {sub["name"] for sub in group["subgroups"]}
    indicators = [item for item in catalog["indicators"] if item["category"] == group["name"]]
    assert subgroups == {item["subgroup"] for item in indicators}
    for item in indicators:
        labels = item["series"]["labels"]
        assert labels, item["key"]
        assert all(len(dataset["values"]) == len(labels) for dataset in item["series"]["datasets"]), item["key"]
        assert item["source_url"] == page_url
        assert "Tushar Gupta, PolityPolicy.com" in item["series"]["source"], item["key"]
        parts = item["details"].split("\n\n")
        assert [part.split(" — ")[0] for part in parts] == ["What it shows", "How to read it", "Why it matters"], item["key"]


def test_us_duty_rate_uses_the_census_formula(catalog):
    rows = load(ROOT / "data" / "india-us-market.json")["rows"]
    india_rate = sum(row["d"] for row in rows) / sum(row["c"] for row in rows) * 100
    chart = next(item for item in catalog["indicators"] if item["key"] == "usmkt_rival_rates")
    values = chart["series"]["datasets"][0]["values"]
    assert values == sorted(values)
    assert values[chart["series"]["labels"].index("India")] == pytest.approx(india_rate, abs=0.05)


def test_trade_explainer_sections_name_the_full_chart_titles(catalog):
    titles = {item["key"]: item["title"] for item in catalog["indicators"]}
    explainers = load(ROOT / "frontend" / "src" / "data" / "group-explainers.json")
    names = {item["name"] for item in catalog["categories"] if item["slug"] in GROUPS}
    articles = [entry["article"] for entry in explainers["groups"] if entry["name"] in names]
    assert len(articles) == 2
    for article in articles:
        for subgroup in article["subgroups"]:
            assert subgroup["sections"], subgroup["name"]
            for section in subgroup["sections"]:
                for key in section["keys"]:
                    title = titles[key]
                    assert title in section["text"] or title[0].lower() + title[1:] in section["text"], (key, section["title"])
