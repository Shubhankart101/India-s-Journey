import json
import re
from pathlib import Path

from scripts.build_explainers import PATTERNS, build_articles

ROOT = Path(__file__).resolve().parents[1]


def test_group_explainer_outputs_cover_catalog_and_are_identical():
    catalog = json.loads((ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))
    expected = build_articles(catalog)
    docs = json.loads((ROOT / "frontend" / "src" / "data" / "group-explainers.json").read_text(encoding="utf-8"))
    frontend = json.loads((ROOT / "frontend" / "src" / "data" / "group-explainers.json").read_text(encoding="utf-8"))

    assert docs == frontend == expected
    assert len(docs["groups"]) == len(catalog["categories"])
    for group_index, entry in enumerate(docs["groups"]):
        article = entry["article"]
        assert article["pattern"] == PATTERNS[group_index % len(PATTERNS)]
        assert article["indicatorCount"] == sum(item["category"] == entry["name"] for item in catalog["indicators"])
        assert len(article["subgroups"]) == len(next(item for item in catalog["categories"] if item["name"] == entry["name"])["subgroups"])
        assert all(subgroup["pattern"] != article["pattern"] for subgroup in article["subgroups"])


def test_every_group_has_a_distinct_devanagari_verse():
    docs = json.loads((ROOT / "frontend" / "src" / "data" / "group-explainers.json").read_text(encoding="utf-8"))
    verses = [entry["article"]["verse"]["text"] for entry in docs["groups"]]
    assert len(set(verses)) == len(verses)
    assert all(any("\u0900" <= ch <= "\u097f" for ch in verse) for verse in verses)


def test_explainer_markup_has_no_mojibake():
    for path in ("frontend/src/components/ExplainerArticle.jsx", "frontend/src/themes.css"):
        text = (ROOT / path).read_text(encoding="utf-8")
        assert "\ufffd" not in text, path
        assert "'??" not in text and ">??" not in text, path
    component = (ROOT / "frontend" / "src" / "components" / "ExplainerArticle.jsx").read_text(encoding="utf-8")
    assert "Topic introduction" in component


def test_explainer_sources_are_linked_publishers_with_series_counts():
    docs = json.loads((ROOT / "frontend" / "src" / "data" / "group-explainers.json").read_text(encoding="utf-8"))
    links = {}
    for entry in docs["groups"]:
        scopes = [entry["article"]] + entry["article"]["subgroups"]
        for scope in scopes:
            sources = scope["sources"]
            names = [source["name"] for source in sources]
            assert len(names) == len({name.lower() for name in names}), entry["name"]
            assert len(sources) <= 30 and scope["sourceCount"] >= len(sources), entry["name"]
            assert [source["series"] for source in sources] == sorted((source["series"] for source in sources), reverse=True)
            for source in sources:
                name = source["name"]
                assert "http" not in name and "=" not in name and "Table " not in name and "data/" not in name, name
                assert len(name) <= 140 and not name[0].islower(), name
                assert source["series"] >= 1 and source["series"] <= scope["indicatorCount"], name
                assert source["url"] == "" or re.match(r"https?://[^/\s]+", source["url"]), name
                assert links.setdefault(name, source["url"]) == source["url"], f"{name} links to two places"
    assert links["World Bank"].startswith("https://") and "github.com" not in links["World Bank"]


def test_publisher_spellings_merge_into_one_entry():
    from scripts.build_explainers import publication_sources

    def indicator(source, url):
        return {"source_url": url, "series": {"source": source}}

    rows = [
        indicator("World Bank API SP.POP.TOTL", "https://data.worldbank.org/indicator/SP.POP.TOTL"),
        indicator("Derived from World Bank WDI; RBI Handbook", "https://data.worldbank.org/indicator/NY.GDP.MKTP.CD"),
        indicator("Pew Research Center, Spring 2023 survey", "https://www.pewresearch.org/x"),
        indicator("Pew Research Center (2021)", "https://www.pewresearch.org/y"),
        indicator("https://github.com/thecont1/india-votes-data/tree/abc", "https://github.com/thecont1/india-votes-data"),
    ]
    sources, count = publication_sources(rows, {"world bank": "https://data.worldbank.org/"})
    by_name = {source["name"]: source for source in sources}
    assert count == len(sources) == len(by_name) == 4
    assert by_name["World Bank"]["series"] == 2 and by_name["World Bank"]["url"] == "https://data.worldbank.org/"
    assert by_name["Pew Research Center"]["series"] == 2
    assert "India Votes Data (thecont1 on GitHub)" in by_name


def test_publisher_links_only_point_at_hosts_that_belong_to_the_publisher():
    from scripts.build_explainers import publisher_links

    def indicator(source, url):
        return {"source_url": url, "series": {"source": source}}

    links = publisher_links([
        indicator("Schwartzberg Historical Atlas of South Asia", "https://asi.nic.in/"),
        indicator("Airports Authority of India", "https://www.aai.aero/traffic-news"),
        indicator("Tushar Gupta, PolityPolicy.com", "https://politypolicy.com/HowToReadCEPA"),
    ])
    assert links["schwartzberg historical atlas of south asia"] == ""
    assert links["airports authority of india"] == "https://www.aai.aero/"
    assert links["politypolicy.com (tushar gupta)"] == "https://politypolicy.com/"


def test_notes_state_coverage_cadence_and_repeated_caveats():
    from scripts.build_explainers import build_notes

    def indicator(labels, frequency, note):
        return {"frequency": frequency, "series": {"labels": labels, "note": note}}

    rows = [
        indicator(["2019", "2020", "2021"], "Annual", "Source: Demo. The latest year is provisional. Rounded."),
        indicator(["2018", "2019"], "Annual", "The latest year is provisional. Official source: Demo (2026-01-01)."),
        indicator(["Kerala", "Goa"], "Snapshot", "Not published for: Goa and Sikkim."),
    ]
    assert build_notes(rows) == [
        "Labelled reporting periods run from 2018 to 2021 across 2 of 3 series; the other 1 compare categories, places or one-off snapshots.",
        "Update cadence: 2 annual and 1 snapshot or event-based series.",
        "The latest year is provisional. (noted on 2 series)",
    ]
    assert build_notes([]) == []


def test_every_scope_with_series_has_notes():
    docs = json.loads((ROOT / "frontend" / "src" / "data" / "group-explainers.json").read_text(encoding="utf-8"))
    for entry in docs["groups"]:
        for scope in [entry["article"]] + entry["article"]["subgroups"]:
            assert isinstance(scope["notes"], list)
            assert all(isinstance(note, str) and 20 < len(note) <= 260 and note.endswith((".", ")")) for note in scope["notes"]), entry["name"]
            if scope["indicatorCount"]:
                assert scope["notes"], f"{entry['name']} has series but no notes"


def test_subgroup_articles_include_ordered_sections_and_key_numbers():
    catalog = json.loads((ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))
    articles = build_articles(catalog)
    for group in articles["groups"]:
        for subgroup in group["article"]["subgroups"]:
            keys = [key for section in subgroup["sections"] for key in section["keys"]]
            assert len(keys) == len(set(keys)), subgroup["name"]
            assert min(3, len(keys)) <= len(subgroup["sections"]) <= 6, subgroup["name"]
            assert subgroup["sections"][0]["title"] and subgroup["sections"][0]["text"]
            assert all(section["keys"] for section in subgroup["sections"])
            assert {item["label"] for item in subgroup["keyNumbers"]} == {"Indicator series", "Named publishers"}
