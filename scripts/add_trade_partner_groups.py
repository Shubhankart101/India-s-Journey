#!/usr/bin/env python3
"""Adds the "India–Canada Trade & CEPA" and "India in the US Market" groups to data/catalog.json.

Inputs are the snapshots written by scripts/pull_politypolicy_trade.py:

    data/india-canada-cepa.json   PolityPolicy, "How to Read CEPA" (DGCI&S, Statistics Canada, CBSA, USGS, WNA)
    data/india-us-market.json     PolityPolicy, "India in the US Market" (US Census Bureau trade API, MoSPI ASI)

Every chart is computed from those files with the formulas the source pages use (duty = calculated duty divided
by imports for consumption; a rival counts on a product once it ships US$250,000 in the quarter). Run by
scripts/export_catalog.mjs after the other group injectors; safe to re-run (indicators are upserted by key).
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "catalog.json"
CEPA_PATH = ROOT / "data" / "india-canada-cepa.json"
US_PATH = ROOT / "data" / "india-us-market.json"

INDIA = "#ff9933"
CANADA = "#d52b1e"
USA = "#3b82f6"
GREY = "#8b949e"
CHINA = "#f85149"
TEAL = "#2ea6a6"
GOLD = "#d29922"
PURPLE = "#bc8cff"
GREEN = "#3fb950"

CEPA_GROUP = "India–Canada Trade & CEPA"
US_GROUP = "India in the US Market"
CREDIT = "Tushar Gupta, PolityPolicy.com"


def explain(what: str, how: str, why: str) -> str:
    return f"What it shows — {what}\n\nHow to read it — {how}\n\nWhy it matters — {why}"


def rnd(value, digits=2):
    return None if value is None else round(float(value), digits)


def bn(value_m):
    return rnd(value_m / 1000, 2)


def share(part, whole, digits=2):
    return rnd(part / whole * 100, digits) if whole else None


def money(value_bn: float) -> str:
    return f"US${value_bn:,.2f} billion"


def money_m(value_m: float) -> str:
    return f"US${value_m:,.0f} million" if value_m >= 10 else f"US${value_m:,.1f} million"


def ordinal(number: int) -> str:
    suffix = "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def join_and(items) -> str:
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"]


def month_name(label: str) -> str:
    """'2025-03' -> 'March 2025' for prose; chart labels keep the catalogue's YYYY-MM form."""
    year, month = label.split("-")
    return f"{MONTH_NAMES[int(month) - 1]} {year}"


def highlight(labels, target, on, off=GREY):
    return [on if label == target else off for label in labels]


class Group:
    def __init__(self, name, slug, order, title, description, badges, color, icon, art, source_url):
        self.category = {
            "name": name, "slug": slug, "order": order, "title": title, "description": description,
            "badges": badges, "color": color, "icon": icon, "art": art, "subgroups": [],
        }
        self.source_url = source_url
        self.indicators: list[dict] = []
        self.current: dict | None = None

    def subgroup(self, name, slug, title, description, art):
        self.current = {"name": name, "slug": slug, "order": len(self.category["subgroups"]),
                        "title": title, "description": description, "art": art}
        self.category["subgroups"].append(self.current)

    def add(self, key, title, subtitle, *, labels, datasets, suffix, unit, frequency, details, note, source,
            chart_type="bar", index_axis="x", scope="category", scope_label="", color=None):
        assert self.current, "call subgroup() first"
        labels = [str(label) for label in labels]
        for dataset in datasets:
            assert len(dataset["values"]) == len(labels), (key, dataset["label"])
        self.indicators.append({
            "key": key, "title": title, "subtitle": subtitle, "frequency": frequency,
            "color": color or datasets[0].get("color") or self.category["color"], "suffix": suffix,
            "source_url": self.source_url, "details": details, "category": self.category["name"],
            "subgroup": self.current["name"], "subgroup_slug": self.current["slug"], "position": len(self.indicators),
            "series": {
                "labels": labels, "datasets": datasets, "chart_type": chart_type, "index_axis": index_axis,
                "scope": scope, "scope_label": scope_label, "note": note, "source": source, "unit": unit,
            },
        })


# ---------------------------------------------------------------- India–Canada

def build_cepa(data: dict) -> Group:
    T, S45, S67, U = data["trade"], data["tariffs"], data["strategic"], data["uranium"]
    fy, years = T["fy"], T["years"]
    countries = T["countries"]
    name_of = {c["iso"]: c["name"] for c in countries}
    x_can, m_can = T["X"]["CAN"], T["M"]["CAN"]
    carec = dict(zip(T["CAREC"]["years"], zip(T["CAREC"]["X"], T["CAREC"]["M"])))
    ca_x = [carec[y][0] for y in years]  # Canada's exports to India
    ca_m = [carec[y][1] for y in years]  # Canada's imports from India
    last = len(fy) - 1
    latest_fy, latest_cy = fy[last], years[last]
    two_way_latest = (x_can[last] + m_can[last]) / 1000

    g = Group(
        CEPA_GROUP, "india-canada-trade-cepa", 13, f"🍁 {CEPA_GROUP}",
        "India and Canada read from both customs ledgers: goods trade since 2009-10, Canada's place among India's "
        "partners, what crosses the border each way, the duty Indian goods pay in Canada that the CEPA would remove, "
        "and the pulses, potash, uranium and critical minerals behind the partnership.",
        ["Two ledgers", "CEPA & tariffs", "Pulses, potash & uranium", "Critical minerals"],
        CANADA, "🍁", "india-canada-cepa.svg", data["source_url"],
    )
    rbi_dft = ("RBI Handbook of Statistics on Indian Economy, Direction of Foreign Trade - US Dollar "
               "(Table 134 in the 2016-17 edition; earlier years from earlier editions)")
    india_src = f"DGCI&S TRADESTAT; {rbi_dft}; {CREDIT}"
    both_src = f"DGCI&S TRADESTAT; {rbi_dft}; Statistics Canada via UN Comtrade; {CREDIT}"

    # 1. Two ledgers ---------------------------------------------------------
    g.subgroup("Two Ledgers: What Each Side Records", "two-ledgers-what-each-side-records",
               "Two Ledgers: India's and Canada's Records of the Same Trade",
               "The same goods counted twice: India's DGCI&S records by financial year against Statistics Canada's "
               "records by calendar year, and why the two never agree.", "india-canada-ledgers.svg")
    ledger_note = ("India's records: DGCI&S, financial year April–March, exports FOB, imports CIF, imports credited to the "
                   "country of consignment. Canada's records: Statistics Canada customs basis via UN Comtrade, calendar "
                   "year, imports FOB credited to the country of origin. Each financial year is plotted with the calendar "
                   "year it starts in.")
    sells_gap = [c - i for c, i in zip(ca_m, x_can)]
    buys_gap = [i - c for i, c in zip(m_can, ca_x)]
    g.add("cepa_ledger_india_sells", "India's Exports to Canada: Two Ledgers",
          f"India's record of exports to Canada against Canada's record of imports from India, US$ billion, {fy[0]} to {latest_fy}",
          labels=fy, suffix=" USD bn", unit="US$ billion", frequency="Annual", scope="national", scope_label="Financial year (calendar year it starts)",
          chart_type="line", source=both_src, note=ledger_note,
          datasets=[{"label": "India's record: exports to Canada (FY)", "color": INDIA, "values": [bn(v) for v in x_can]},
                    {"label": "Canada's record: imports from India (calendar year)", "color": CANADA, "values": [bn(v) for v in ca_m]}],
          details=explain(
              f"India's goods sales to Canada as India counts them (DGCI&S, financial years) and as Canada counts them (Statistics Canada, calendar years), {fy[0]} to {latest_fy}.",
              f"The two lines measure one flow. In {latest_fy} India recorded {money(x_can[last] / 1000)}; Canada recorded {money(ca_m[last] / 1000)} for {latest_cy}. Canada's line sits above India's in every year since 2009.",
              "Canada credits India with Indian-made goods that reach it through the US or Europe, while India counts those goods against the country it shipped them to. Any CEPA target is a number on one of these ledgers, so it matters which."))
    g.add("cepa_ledger_india_buys", "India's Imports from Canada: Two Ledgers",
          f"India's record of imports from Canada against Canada's record of exports to India, US$ billion, {fy[0]} to {latest_fy}",
          labels=fy, suffix=" USD bn", unit="US$ billion", frequency="Annual", scope="national", scope_label="Financial year (calendar year it starts)",
          chart_type="line", source=both_src, note=ledger_note,
          datasets=[{"label": "India's record: imports from Canada (FY)", "color": INDIA, "values": [bn(v) for v in m_can]},
                    {"label": "Canada's record: exports to India (calendar year)", "color": CANADA, "values": [bn(v) for v in ca_x]}],
          details=explain(
              f"Canadian goods bought by India as India records them (CIF, by country of consignment) and as Canada records its exports to India (FOB at the port of exit).",
              f"India's import line is above Canada's export line in {sum(1 for v in buys_gap if v > 0)} of {len(fy)} years. In {latest_fy} India recorded {money(m_can[last] / 1000)} against Canada's {money(ca_x[last] / 1000)} for {latest_cy}.",
              "India's import value includes freight and insurance to Indian ports; Canada's export value stops at its own border. The gap is a measurement effect, not missing trade."))
    g.add("cepa_ledger_gap", "The Ledger Gap",
          "How far the two countries' records differ each year, US$ billion (positive = the importer records more than the exporter)",
          labels=fy, suffix=" USD bn", unit="US$ billion", frequency="Annual", scope="national", scope_label="Financial year (calendar year it starts)",
          source=both_src, note=ledger_note,
          datasets=[{"label": "Indian goods: Canada's imports minus India's exports", "color": CANADA, "values": [bn(v) for v in sells_gap]},
                    {"label": "Canadian goods: India's imports minus Canada's exports", "color": INDIA, "values": [bn(v) for v in buys_gap]}],
          details=explain(
              "The difference between the two ledgers for each direction of trade, year by year.",
              f"Red bars are positive in all {len(fy)} years: Canada always finds more Indian goods than India reports sending. In {latest_cy} the gap was {money(sells_gap[last] / 1000)}. Saffron bars are positive in {sum(1 for v in buys_gap if v > 0)} of {len(fy)} years.",
              "Three things drive the gap: CIF against FOB valuation, country of origin against country of consignment, and financial against calendar years. Read any bilateral total with its ledger named."))
    latest_labels = [f"India's exports to Canada ({latest_fy}, India)", f"Canada's imports from India ({latest_cy}, Canada)",
                     f"India's imports from Canada ({latest_fy}, India)", f"Canada's exports to India ({latest_cy}, Canada)"]
    g.add("cepa_ledger_latest", "The Latest Year on Both Ledgers",
          f"Each direction of trade as recorded by each country, US$ billion, {latest_fy} / {latest_cy}",
          labels=latest_labels, suffix=" USD bn", unit="US$ billion", frequency=f"Annual ({latest_fy} / {latest_cy})", index_axis="y", scope_label="Flow and ledger",
          source=both_src, note=ledger_note,
          datasets=[{"label": "US$ billion", "colors": [INDIA, CANADA, INDIA, CANADA],
                     "values": [bn(x_can[last]), bn(ca_m[last]), bn(m_can[last]), bn(ca_x[last])]}],
          details=explain(
              "The four numbers behind the latest year: each direction of trade, once from India's ledger and once from Canada's.",
              f"By India's records two-way trade was {money(two_way_latest)} in {latest_fy} with a surplus of {money((x_can[last] - m_can[last]) / 1000)}. By Canada's records it was {money((ca_x[last] + ca_m[last]) / 1000)} in {latest_cy}, and India's surplus was {money((ca_m[last] - ca_x[last]) / 1000)}.",
              "The same relationship looks balanced from Delhi and lopsided from Ottawa. Both are correct on their own definitions."))

    # 2. Canada among the 25 largest economies --------------------------------
    g.subgroup("Canada Among the 25 Largest Economies", "canada-among-the-25-largest-economies",
               "Where Canada Ranks in India's Trade",
               "India's goods trade with each of the world's 25 largest economies, Canada's rank and share year by year, "
               "and how much India trades for each dollar of partner GDP.", "india-canada-partners.svg")
    totals = {iso: [x + m for x, m in zip(T["X"][iso], T["M"][iso])] for iso in T["X"]}
    ranked = sorted(totals, key=lambda iso: totals[iso][last], reverse=True)
    rank_can = [sorted(totals, key=lambda iso: totals[iso][i], reverse=True).index("CAN") + 1 for i in range(len(fy))]
    gdp_rank = sorted(countries, key=lambda c: c["gdp"], reverse=True)
    can_gdp_rank = [c["iso"] for c in gdp_rank].index("CAN") + 1
    partner_labels = [name_of[iso] for iso in ranked]
    g.add("cepa_partner_trade", f"India's Trade with the 25 Largest Economies, {latest_fy}",
          f"Two-way goods trade, India's records, US$ billion, {latest_fy}. Canada in red",
          labels=partner_labels, suffix=" USD bn", unit="US$ billion", frequency=f"Annual ({latest_fy})", index_axis="y", scope_label="Economy",
          source=f"DGCI&S TRADESTAT; IMF World Economic Outlook (October 2026); {CREDIT}",
          note="The 25 largest economies by 2025 GDP in current US dollars (IMF WEO, October 2026), India excluded. Two-way trade = exports + imports, India's records.",
          datasets=[{"label": f"Two-way trade, {latest_fy}", "colors": highlight(partner_labels, "Canada", CANADA),
                     "values": [bn(totals[iso][last]) for iso in ranked]}],
          details=explain(
              f"India's exports plus imports with each of the 25 largest economies in {latest_fy}, ranked.",
              f"Canada is {ordinal(rank_can[last])} of 25 at {money(two_way_latest)}, although it is the {ordinal(can_gdp_rank)} largest of the 25 by GDP (the world's 10th including India). {partner_labels[0]} leads at {money(totals[ranked[0]][last] / 1000)}.",
              "The gap between Canada's economic size and its place in India's trade is the room a trade agreement is meant to fill."))
    g.add("cepa_partner_rank", "Canada's Rank in India's Trade",
          f"Canada's position among the 25 largest economies by two-way goods trade with India (1 = largest), {fy[0]} to {latest_fy}",
          labels=fy, suffix="", unit="rank (1 = largest)", frequency="Annual", scope="national", scope_label="Financial year",
          chart_type="line", source=india_src, note="Rank among the 25 largest economies (IMF WEO, October 2026, India excluded) by exports + imports in each year, India's records.",
          datasets=[{"label": "Canada's rank of 25", "color": CANADA, "values": rank_can}],
          details=explain(
              "Where Canada has stood among India's 25 largest-economy partners each year.",
              f"Lower is better. Canada ranked {ordinal(rank_can[0])} in {fy[0]}, {ordinal(min(rank_can))} at best and {ordinal(rank_can[last])} in {latest_fy}.",
              "Rank strips out the growth of India's trade overall and shows whether Canada is gaining ground on India's other partners."))
    intensity = {iso: totals[iso][last] / 1000 / (c["gdp"] / 1000) for iso, c in ((c["iso"], c) for c in countries)}
    by_intensity = sorted(intensity, key=intensity.get, reverse=True)
    intensity_labels = [name_of[iso] for iso in by_intensity]
    g.add("cepa_trade_intensity", "India's Trade per Trillion Dollars of Partner GDP",
          f"Two-way goods trade with India in {latest_fy} for every US$1 trillion of the partner's 2025 GDP, US$ billion",
          labels=intensity_labels, suffix=" USD bn", unit="US$ billion per US$ trillion of GDP", frequency=f"Annual ({latest_fy})", index_axis="y", scope_label="Economy",
          source=f"DGCI&S TRADESTAT; IMF World Economic Outlook (October 2026); {CREDIT}",
          note="Derived: India's two-way goods trade with the partner (US$ billion) divided by the partner's 2025 GDP (US$ trillion, IMF WEO October 2026).",
          datasets=[{"label": "Trade per US$1 trillion of GDP", "colors": highlight(intensity_labels, "Canada", CANADA),
                     "values": [rnd(intensity[iso], 2) for iso in by_intensity]}],
          details=explain(
              "India's goods trade with each partner scaled by that partner's GDP, a rough measure of how closely the two economies are tied.",
              f"Canada trades {money(intensity['CAN'])} with India per trillion dollars of its GDP, {ordinal(by_intensity.index('CAN') + 1)} of 25. {intensity_labels[0]} is first at {money(intensity[by_intensity[0]])}.",
              "Scaled by size, Canada is one of India's least-used large partners; that is the case the CEPA's C$70 billion target rests on."))
    share_x = [share(x, t) for x, t in zip(x_can, T["TOTX"])]
    share_m = [share(m, t) for m, t in zip(m_can, T["TOTM"])]
    g.add("cepa_canada_share", "Canada's Share of India's Trade",
          f"Canada's share of India's total goods exports and imports, per cent, {fy[0]} to {latest_fy}",
          labels=fy, suffix="%", unit="% of India's total", frequency="Annual", scope="national", scope_label="Financial year",
          chart_type="line", source=india_src, note="India's records (DGCI&S): trade with Canada divided by India's trade with all countries.",
          datasets=[{"label": "Of India's exports", "color": INDIA, "values": share_x},
                    {"label": "Of India's imports", "color": CANADA, "values": share_m}],
          details=explain(
              "How much of India's worldwide goods trade is with Canada, for exports and imports separately.",
              f"Canada took {share_x[last]:.2f}% of India's exports and supplied {share_m[last]:.2f}% of its imports in {latest_fy}, against {share_x[0]:.2f}% and {share_m[0]:.2f}% in {fy[0]}.",
              ("Both shares are under one per cent" if max(share_x[last], share_m[last]) < 1 else
               f"Neither share reaches {int(max(share_x[last], share_m[last])) + 1} per cent")
              + "; even a doubling of trade would leave Canada a small partner, which frames what the CEPA can and cannot change."))
    g.add("cepa_two_way", "India–Canada Goods Trade and Balance",
          f"India's exports to and imports from Canada and the balance, India's records, US$ billion, {fy[0]} to {latest_fy}",
          labels=fy, suffix=" USD bn", unit="US$ billion", frequency="Annual", scope="national", scope_label="Financial year",
          chart_type="line", source=india_src, note="India's records (DGCI&S): exports FOB, imports CIF. Balance = exports − imports.",
          datasets=[{"label": "Exports to Canada", "color": INDIA, "values": [bn(v) for v in x_can]},
                    {"label": "Imports from Canada", "color": CANADA, "values": [bn(v) for v in m_can]},
                    {"label": "Balance", "color": TEAL, "values": [bn(x - m) for x, m in zip(x_can, m_can)]}],
          details=explain(
              "India's goods trade with Canada in both directions, with the balance between them.",
              f"Exports grew from {money(x_can[0] / 1000)} to {money(x_can[last] / 1000)}; imports peaked at {money(max(m_can) / 1000)} in {fy[m_can.index(max(m_can))]}. On India's own records it ran a surplus only in {join_and([fy[i] for i in range(len(fy)) if x_can[i] > m_can[i]])}, the largest {money(max(x - m for x, m in zip(x_can, m_can)) / 1000)} in {fy[max(range(len(fy)), key=lambda i: x_can[i] - m_can[i])]}.",
              f"Two-way trade was {money(two_way_latest)} in {latest_fy}, the starting point for the target of C$70 billion by 2030 named by both governments."))

    # 3. What India and Canada trade -----------------------------------------
    g.subgroup("What India and Canada Trade", "what-india-and-canada-trade",
               "Medicines, Jewellery and Machinery One Way; Pulses, Aircraft, Coal and Potash the Other",
               "India's exports to and imports from Canada by HS chapter and four-digit heading, 2024-25 against 2025-26, "
               "India's records.", "india-canada-goods.svg")
    goods_src = f"DGCI&S TRADESTAT (country-wise, all commodities); {CREDIT}"
    goods_note = "India's records (DGCI&S TRADESTAT), US$ million. Chapters are two-digit HS; products are four-digit HS headings. Exports FOB, imports CIF."

    def goods(key, title, subtitle, rows, color, what, why, top=12):
        rows = sorted(rows, key=lambda r: r[3], reverse=True)[:top]
        labels = [f"{r[0]} {r[1]}" for r in rows]
        lead = rows[0]
        g.add(key, title, subtitle, labels=labels, suffix=" USD million", unit="US$ million",
              frequency="Annual (2024-25 and 2025-26)", index_axis="y", scope_label="HS code", source=goods_src, note=goods_note,
              datasets=[{"label": "2025-26", "color": color, "values": [rnd(r[3]) for r in rows]},
                        {"label": "2024-25", "color": GREY, "values": [rnd(r[2]) for r in rows]}],
              details=explain(what, f"{lead[1]} (HS {lead[0]}) leads at {money_m(lead[3])} in 2025-26, against {money_m(lead[2])} in 2024-25.", why))
        return rows

    xs = goods("cepa_export_chapters", "India's Exports to Canada by HS Chapter",
               "Top 12 HS chapters, US$ million, 2025-26 against 2024-25", T["CH"]["x"], INDIA,
               "The product groups (HS chapters) India sells Canada, largest first.",
               "Medicines, jewellery and machinery are the core of India's sales; CEPA tariff cuts matter most where Canada still charges duty, such as clothing and footwear.")
    goods("cepa_import_chapters", "India's Imports from Canada by HS Chapter",
          "Top 12 HS chapters, US$ million, 2025-26 against 2024-25", T["CH"]["m"], CANADA,
          "The product groups India buys from Canada, largest first.",
          "Pulses, fuels, aircraft and fertilisers make India's purchases a commodity basket that swings with Indian harvests and import duties.")
    goods("cepa_export_products", "India's Top Exports to Canada by Product",
          "Top 12 four-digit HS headings, US$ million, 2025-26 against 2024-25", T["PR"]["x"], INDIA,
          "The individual products (four-digit headings) India sells Canada.",
          "Generic medicines dominate; a long tail of jewellery, shrimp, garments and engineering goods follows.")
    m_total = sum(r[3] for r in T["CH"]["m"])
    m_top4 = sorted(T["PR"]["m"], key=lambda r: r[3], reverse=True)[:4]
    goods("cepa_import_products", "India's Top Imports from Canada by Product",
          "Top 12 four-digit HS headings, US$ million, 2025-26 against 2024-25", T["PR"]["m"], CANADA,
          "The individual products India buys from Canada.",
          f"The four largest headings — {join_and(r[1].split(' (')[0].lower() for r in m_top4)} — make up "
          f"{sum(r[3] for r in m_top4) / m_total * 100:.0f}% of what India buys, so single orders and harvests move the total.")
    x_total = sum(r[3] for r in T["CH"]["x"])
    top5 = xs[:5]
    g.add("cepa_export_concentration", "How Concentrated India's Exports to Canada Are",
          "Share of India's 2025-26 exports to Canada by HS chapter: the top five against the rest, US$ million",
          labels=[r[1] for r in top5] + ["All other chapters"], suffix=" USD million", unit="US$ million",
          frequency="Annual (2025-26)", chart_type="doughnut", scope_label="HS chapter", source=goods_src, note=goods_note,
          datasets=[{"label": "2025-26", "colors": [INDIA, GOLD, TEAL, PURPLE, GREEN, GREY],
                     "values": [rnd(r[3]) for r in top5] + [rnd(x_total - sum(r[3] for r in top5))]}],
          details=explain(
              "How much of India's exports to Canada the five largest product groups account for.",
              f"The top five chapters carry {share(sum(r[3] for r in top5), x_total, 1)}% of the {money(x_total / 1000)} total.",
              "A broader spread of exports would make the relationship less exposed to a single sector, which is one test of whether the CEPA works."))

    # 4. The duty gap --------------------------------------------------------
    g.subgroup("The Duty Gap CEPA Would Close", "the-duty-gap-cepa-would-close",
               "What Indian Goods Pay at Canada's Border",
               "Canada's 2025 imports from India by the duty they face, the six sectors where the CEPA brings duty to zero, "
               "and the products Canada buys and India sells that rarely meet.", "india-canada-duty.svg")
    duty_src = f"Statistics Canada via UN Comtrade; CBSA Customs Tariff T2026-3; {CREDIT}"
    duty_note = ("Canada's imports in 2025 by country of origin (Statistics Canada via UN Comtrade). Duty: the average of Canada's "
                 "Customs Tariff rates on the eight-digit lines under each six-digit product, at rates in force in December 2026 "
                 "(CBSA T2026-3); India pays the MFN rate.")
    bands = S45["bands"]
    band_total = sum(b[2] for b in bands)
    dutiable = sum(b[2] for b in bands if b[0] in ("lt5", "5to15", "15p"))
    g.add("cepa_duty_bands", "Canada's Imports from India by Duty Band, 2025",
          "What Indian goods paid at Canada's border, US$ million, calendar 2025",
          labels=[b[1] for b in bands], suffix=" USD million", unit="US$ million", frequency="Annual (2025)", chart_type="doughnut",
          scope_label="Duty band", source=duty_src, note=duty_note + " Steel under quota: duty free within quarterly quotas, 50% surtax above them.",
          datasets=[{"label": "Canada's imports from India, 2025", "colors": [GREEN, TEAL, GOLD, CANADA, PURPLE, GREY],
                     "values": [rnd(b[2]) for b in bands]}],
          details=explain(
              f"Canada's {money(band_total / 1000)} of imports from India in 2025, split by the duty each product faces.",
              f"{share(bands[0][2], band_total, 0):.0f}% already enters duty free. {money(dutiable / 1000)} pays a duty, of which {money_m(next(b[2] for b in bands if b[0] == '15p'))} pays 15% or more.",
              "Tariff cuts only help the dutiable slice; the duty-free majority shows that the CEPA's gains depend on new products, not cheaper old ones."))
    six = S45["six"]
    sector_keys = [s[0] for s in S45["sectors"]]
    six_labels = [six[k]["name"] for k in sector_keys]
    g.add("cepa_six_sectors_market", "The Six CEPA Sectors: Canada's Market and India's Sales",
          "Canada's imports in 2025 from the world and from India, US$ billion, the six sectors where the CEPA brings duty to zero",
          labels=six_labels, suffix=" USD bn", unit="US$ billion", frequency="Annual (2025)", index_axis="y", scope_label="Sector",
          source=duty_src, note=duty_note + " Sectors as named by India's Commerce Ministry.",
          datasets=[{"label": "Canada's imports from the world", "color": GREY, "values": [bn(six[k]["canada"]) for k in sector_keys]},
                    {"label": "From India", "color": INDIA, "values": [bn(six[k]["india"]) for k in sector_keys]}],
          details=explain(
              "How big Canada's market is in each of the six sectors the CEPA opens, and how much of it India supplies.",
              f"Canada bought {money(six['transport']['canada'] / 1000)} of auto parts and transport goods in 2025; India sold it {money_m(six['transport']['india'])}. Across the six sectors India's sales total {money(sum(six[k]['india'] for k in sector_keys) / 1000)}.",
              "These are the markets where removing duty could move the most money; India is a marginal supplier in almost all of them."))
    g.add("cepa_six_sectors_share", "India's Share of Canada's Imports in the Six CEPA Sectors",
          "India's share of Canada's 2025 imports, per cent",
          labels=six_labels, suffix="%", unit="% of Canada's imports", frequency="Annual (2025)", index_axis="y", scope_label="Sector",
          source=duty_src, note=duty_note,
          datasets=[{"label": "India's share", "color": INDIA, "values": [rnd(six[k]["share"]) for k in sector_keys]}],
          details=explain(
              "India's slice of Canada's imports in each of the six sectors.",
              f"India's best share is in textiles and clothing at {six['textiles']['share']:.2f}%; in auto parts it is {six['transport']['share']:.2f}%.",
              "Small shares in large markets are where a tariff cut has the most room to work."))
    g.add("cepa_six_sectors_duty", "Duty India Pays in the Six CEPA Sectors",
          "Average and highest Canadian duty on Indian goods, per cent, December 2026 rates",
          labels=six_labels, suffix="%", unit="% duty", frequency="Rates in force December 2026", index_axis="y", scope_label="Sector",
          source=duty_src, note=duty_note,
          datasets=[{"label": "Average duty", "color": CANADA, "values": [rnd(six[k]["avg"]) for k in sector_keys]},
                    {"label": "Highest duty", "color": GREY, "values": [rnd(six[k]["max"]) for k in sector_keys]}],
          details=explain(
              "The duty Indian exporters face today in each of the six sectors, as an average across products and at its highest.",
              f"Textiles and clothing carry the heaviest average duty at {six['textiles']['avg']:.2f}%, with lines up to {six['textiles']['max']:.0f}%; leather and footwear average {six['leather']['avg']:.2f}%.",
              "Rivals with Canadian trade agreements — Vietnam, Mexico, the EU — already pay zero on many of these lines; the CEPA levels that field."))
    miss = sorted(S45["miss"], key=lambda e: e["cg"], reverse=True)[:15]
    g.add("cepa_missed_connections", "Missed Connections: Big Markets, Big Indian Exports, Small Sales",
          "Top 15 products by overlap (the smaller of Canada's imports and India's world exports) against India's sales to Canada, US$ million, 2025",
          labels=[e["p"] for e in miss], suffix=" USD million", unit="US$ million", frequency="Annual (2025)", index_axis="y", scope_label="Product (HS six-digit)",
          source=f"Statistics Canada via UN Comtrade; UN Comtrade; CBSA Customs Tariff T2026-3; {CREDIT}",
          note="Overlap = the smaller of Canada's 2025 imports of the product from the world and India's 2025 exports of it to the world. Product names are short plain-English labels for six-digit HS lines.",
          datasets=[{"label": "Overlap: what India could sell", "color": GREY, "values": [rnd(e["cg"]) for e in miss]},
                    {"label": "India's sales to Canada", "color": INDIA, "values": [rnd(e["i"]) for e in miss]}],
          details=explain(
              "Products Canada imports in bulk and India exports in bulk, but which rarely travel between them.",
              f"{miss[0]['p']} leads: Canada imported {money_m(miss[0]['w'])}, India exported {money_m(miss[0]['x'])} worldwide, and India sold Canada {money_m(miss[0]['i'])}. {sum(1 for e in miss if not e['d'])} of these {len(miss)} lines already enter Canada duty free.",
              "Where duty is already zero, the barrier is distance, standards or buyer links, not tariffs; the CEPA's services, investment and standards chapters matter more here than its tariff schedule."))

    # 5. Strategic goods ------------------------------------------------------
    g.subgroup("Strategic Goods: Pulses, Potash, Crude and Uranium", "strategic-goods-pulses-potash-crude-and-uranium",
               "India's Dal Bowl Leans on Canada; Its Fuel Tank Barely Does",
               "Sixteen goods both governments call strategic, crude oil counted three ways, and the Cameco uranium "
               "contract against what India's reactors need.", "india-canada-strategic.svg")
    strat_src = f"UN Comtrade; DGCI&S TRADESTAT; {CREDIT}"
    strat_note = "Calendar 2025, by value. India's imports by country of origin (India to UN Comtrade); Canada's exports by destination (Canada to UN Comtrade)."
    strat = [s for s in S67["strat"] if s["dep"] is not None]
    strat.sort(key=lambda s: s["dep"], reverse=True)
    no_dep = [s["name"] for s in S67["strat"] if s["dep"] is None]
    g.add("cepa_strategic_dependence", "How Much of India's Strategic Imports Come from Canada",
          "Canada's share of India's imports of each strategic good, per cent, calendar 2025",
          labels=[s["name"] for s in strat], suffix="%", unit="% of India's imports", frequency="Annual (2025)", index_axis="y", scope_label="Good",
          source=strat_src, note=strat_note + (f" Not shown, as the data has no India import share for it: {join_and(no_dep)}." if no_dep else ""),
          datasets=[{"label": "Canada's share of India's imports", "color": CANADA, "values": [rnd(s["dep"]) for s in strat]}],
          details=explain(
              "For each of the goods both governments call strategic, the share of India's purchases that come from Canada.",
              f"Canada supplies {strat[0]['dep']:.0f}% of India's imported peas, {next(s['dep'] for s in strat if s['k'] == 'lentils'):.0f}% of its lentils and {next(s['dep'] for s in strat if s['k'] == 'potash'):.0f}% of its potash, but {next(s['dep'] for s in strat if s['k'] == 'crude'):.1f}% of its crude oil and nothing of its LPG or LNG.",
              "India depends on Canada for food and fertiliser, not fuel; the energy partnership is about creating supply that does not yet exist."))
    head = [s for s in S67["strat"] if s["head"] is not None]
    head.sort(key=lambda s: s["head"], reverse=True)
    no_head = [s["name"] for s in S67["strat"] if s["head"] is None]
    g.add("cepa_strategic_reliance", "How Much of Canada's Strategic Exports Go to India",
          "India's share of Canada's exports of each strategic good, per cent, calendar 2025",
          labels=[s["name"] for s in head], suffix="%", unit="% of Canada's exports", frequency="Annual (2025)", index_axis="y", scope_label="Good",
          source=strat_src, note=strat_note + (f" Not shown, as the data has no Canadian export share for it: {join_and(no_head)}." if no_head else ""),
          datasets=[{"label": "India's share of Canada's exports", "color": INDIA, "values": [rnd(s["head"]) for s in head]}],
          details=explain(
              "The mirror view: for each good, the share of Canada's worldwide sales that go to India.",
              f"India takes {head[0]['head']:.0f}% of Canada's pea exports and {next(s['head'] for s in head if s['k'] == 'lentils'):.0f}% of its lentils; for most other goods it takes under 5%.",
              "Pulses are the one place the dependence runs both ways: India buys a fifth or more of Canada's peas and lentils, and Canada supplies more than half of India's imports of each."))
    crude = next(s for s in S67["strat"] if s["k"] == "crude")
    cons = S67["ts_cons"]["2709"]
    crude_labels = ["India's imports, by country of origin (UN Comtrade)", "India's imports, by country of consignment (DGCI&S)", "Canada's exports to India (Statistics Canada)"]
    g.add("cepa_crude_three_ways", "One Barrel, Three Answers: Canadian Crude in India",
          "Crude oil from Canada to India, 2025, recorded three ways, US$ million",
          labels=crude_labels, suffix=" USD million", unit="US$ million", frequency="Annual (2025)", index_axis="y", scope_label="Record",
          source=strat_src, note="HS 2709, calendar 2025. Origin credits the country where the oil was produced; consignment credits the country it was shipped from; Canada records exports by the destination known when they leave.",
          datasets=[{"label": "Crude oil, US$ million", "colors": [CANADA, INDIA, GREY],
                     "values": [rnd(crude["in_ca"] / 1e6), rnd(cons[0]), rnd(crude["ca_in"] / 1e6)]}],
          details=explain(
              "The same Canadian crude oil reaching India, counted by origin, by consignment and by Canada's export record.",
              f"By origin India bought {money_m(crude['in_ca'] / 1e6)} of Canadian crude in 2025; by consignment only {money_m(cons[0])}; Canada recorded none going to India.",
              "Canadian crude reaches India by way of other countries, so each ledger credits a different country; which record is used decides whether Canada is an oil supplier to India at all."))
    ureq = U["requirements_2025_tU"]
    ureq_labels = [row[0] for row in ureq]
    g.add("cepa_uranium_requirements", "Uranium Needed by the Ten Largest Users, 2025",
          "Uranium required by each country's reactors in 2025, tonnes of uranium (tU)",
          labels=ureq_labels, suffix=" tU", unit="tonnes of uranium", frequency="Annual (2025)", index_axis="y", scope_label="Country",
          source=f"World Nuclear Association; {CREDIT}", note="World Nuclear Association, World Nuclear Power Reactors and Uranium Requirements (10 December 2026).",
          datasets=[{"label": "Uranium required, 2025", "colors": highlight(ureq_labels, "India", INDIA), "values": [rnd(row[1], 0) for row in ureq]}],
          details=explain(
              "How much uranium each of the ten largest nuclear power users needed for its reactors in 2025.",
              f"India needed {U['india_requirement_2025_tU']:,.0f} tonnes, {ordinal(ureq_labels.index('India') + 1)} in the world; the United States needed {ureq[0][1]:,.0f}.",
              f"India's needs grow with every reactor it builds, and Canada mines about {S67['uran']['prod_share']}% of the world's uranium, which makes it one of the few suppliers able to fill that need."))
    lb_t = U["lb_u3o8_to_tonnes_u"]
    deal_t = U["cameco_2026"]["lb_u3o8"] * lb_t
    deal_avg = deal_t / U["cameco_2026"]["years"]
    old_avg = U["cameco_2015"]["tonnes_u3o8"] * U["uranium_per_u3o8"] / U["cameco_2015"]["years"]
    need = U["india_requirement_2025_tU"]
    g.add("cepa_cameco_coverage", "How Far the Cameco Deal Goes",
          "Tonnes of uranium a year: India's 2025 requirement against the average annual delivery of the 2026 and 2015 Cameco contracts",
          labels=["India's reactors needed, 2025", "Cameco deal, 2027–35 average", "Cameco deal of 2015, average"],
          suffix=" tU", unit="tonnes of uranium a year", frequency="Contract averages", index_axis="y", scope_label="Measure",
          source=f"Prime Minister of Canada; Cameco; World Nuclear Association; {CREDIT}",
          note=f"Delivery schedules are not public; each contract is divided evenly over its years: about 22 million lb U3O8 over 2027–2035 (nine years) and 3,200 tonnes U3O8 over 2015–2020 (five). Converted at {U['uranium_per_u3o8']} kg of uranium per kg U3O8.",
          datasets=[{"label": "Tonnes of uranium a year", "colors": [INDIA, GOLD, GREY], "values": [rnd(need, 0), rnd(deal_avg, 0), rnd(old_avg, 0)]}],
          details=explain(
              f"The {U['cameco_2026']['value']} contract signed in March 2026 between Cameco and India's Department of Atomic Energy, set against what India's reactors burn.",
              f"About {deal_t:,.0f} tonnes of uranium over nine years is roughly {deal_avg:,.0f} tonnes a year, {deal_avg / need * 100:.0f}% of India's 2025 requirement and {deal_avg / old_avg:.1f} times the 2015 contract's yearly average.",
              "One Saskatchewan miner could cover half of India's current reactor fuel, which is why uranium is the most concrete strategic item in the partnership."))
    pipe = U["nuclear_pipeline_gw"]
    pipe_total = sum(p[1] for p in pipe)
    gap = U["nuclear_goal_2047_gw"] - pipe_total
    g.add("cepa_nuclear_pipeline", "India's Nuclear Pipeline Against the 100 GW Goal",
          "India's nuclear capacity by stage, gigawatts, and the gap to the 2047 goal",
          labels=[p[0] for p in pipe] + ["Gap to 100 GW by 2047"], suffix=" GW", unit="gigawatts", frequency="As of 10 December 2026",
          chart_type="doughnut", scope_label="Stage", source=f"World Nuclear Association; {CREDIT}",
          note="World Nuclear Association reactor table of 10 December 2026: operable capacity net, others gross. Planned: approved, funded or committed; proposed: specific programmes or sites.",
          datasets=[{"label": "Gigawatts", "colors": [INDIA, GOLD, TEAL, PURPLE, GREY], "values": [rnd(p[1], 3) for p in pipe] + [rnd(gap, 2)]}],
          details=explain(
              "Every Indian reactor that runs, is being built, is planned or is proposed, against the government's goal of 100 GW of nuclear capacity by 2047.",
              f"Operable capacity is {pipe[0][1]:.1f} GW; everything in the pipeline adds up to {pipe_total:.1f} GW, leaving {gap:.0f} GW with no project behind it. India's reactors make {U['nuclear_share_of_electricity_pct']}% of its electricity.",
              "Each gigawatt built will need fuel for decades; the size of the gap is the size of India's future uranium bill."))

    # 6. Critical minerals ----------------------------------------------------
    g.subgroup("Critical Minerals: Reserves and Imports", "critical-minerals-reserves-and-imports",
               "Canada Has the Rocks; India Barely Buys Them",
               "Canada's share of the world's reserves and mine output for its critical minerals, and what India imports "
               "of them — and how much from Canada.", "india-canada-minerals.svg")
    usgs_src = f"USGS Mineral Commodity Summaries 2026; Government of Canada Critical Minerals List; {CREDIT}"
    res = sorted(S67["res"], key=lambda r: r["share"], reverse=True)
    uran = S67["uran"]
    res_labels = [r["label"] for r in res] + ["Uranium (resources)"]
    g.add("cepa_minerals_reserves", "Canada's Share of World Reserves",
          "Canada's share of world reserves of each critical mineral with a published figure, per cent",
          labels=res_labels, suffix="%", unit="% of world reserves", frequency="USGS MCS 2026", index_axis="y", scope_label="Mineral",
          source=f"USGS Mineral Commodity Summaries 2026; World Nuclear Association; {CREDIT}",
          note="USGS Mineral Commodity Summaries 2026 (version 1.3), reserves on the basis USGS states for each mineral (for example K2O for potash, contained metal for nickel). Uranium: known recoverable resources (World Nuclear Association).",
          datasets=[{"label": "Share of world reserves", "color": PURPLE, "values": [rnd(r["share"]) for r in res] + [rnd(uran["share"])]}],
          details=explain(
              "Canada's slice of the world's known reserves for each critical mineral where Canada's reserves are published.",
              f"Potash stands out at {res[0]['share']:.1f}% (rank {res[0]['rank']}), followed by titanium at {res[1]['share']:.1f}%; Canada holds {uran['share']}% of the world's known uranium resources, {ordinal(uran['rank'])} in the world; {uran['top']} leads with {uran['top_share']}%.",
              "Reserves are what can be mined at today's prices with today's technology; they mark where long-term supply deals are possible."))
    g.add("cepa_minerals_rank", "Canada's World Rank by Reserves",
          "Canada's rank among countries with a published reserve figure, for each critical mineral (1 = largest)",
          labels=res_labels, suffix="", unit="rank", frequency="USGS MCS 2026", index_axis="y", scope_label="Mineral",
          source=usgs_src, note="Rank among countries with a published reserve figure in USGS Mineral Commodity Summaries 2026; uranium by known recoverable resources (World Nuclear Association).",
          datasets=[{"label": "Canada's rank (1 = largest)", "color": CANADA, "values": [r["rank"] for r in res] + [uran["rank"]]}],
          details=explain(
              "Where Canada places in the world for the reserves of each mineral.",
              f"Shorter bars are better. Canada is 2nd for potash and 3rd for titanium, niobium and uranium; its weakest showing is copper at {ordinal(next(r['rank'] for r in res if r['label'] == 'Copper'))}.",
              "A top-three position means few alternative suppliers, which is when a partner's reserves become a strategic asset."))
    prod = sorted([r for r in res if r["prod_share"] is not None] + [{"label": "Uranium (resources)", "prod_share": uran["prod_share"]}],
                  key=lambda r: r["prod_share"], reverse=True)
    g.add("cepa_minerals_production", "Canada's Share of World Mine Production",
          "Canada's share of world mine output of each critical mineral, per cent, 2025 (uranium: 2024)",
          labels=[r["label"].replace(" (resources)", "") for r in prod], suffix="%", unit="% of world mine production", frequency="Annual (2025)", index_axis="y", scope_label="Mineral",
          source=f"USGS Mineral Commodity Summaries 2026; World Nuclear Association; {CREDIT}",
          note="USGS Mineral Commodity Summaries 2026, estimated 2025 mine production; uranium share of 2024 mined output (World Nuclear Association).",
          datasets=[{"label": "Share of world mine production", "color": GOLD, "values": [rnd(r["prod_share"], 1) for r in prod]}],
          details=explain(
              "How much of each mineral Canada actually digs up, as a share of world output.",
              f"Canada mined {uran['prod_share']}% of the world's uranium and {next(r['prod_share'] for r in res if r['label'] == 'Potash'):.0f}% of its potash, but well under 5% of most metals on the list.",
              "Production, not reserves, is what can be shipped this decade; the minerals where Canada mines a large share are the ones a supply deal can deliver soon."))
    small = list(S67["small_in"])
    g.add("cepa_minerals_battery_imports", "India's Imports of Battery and Magnet Minerals",
          "India's imports from the world and from Canada, US$ million, calendar 2025",
          labels=[k.replace(" And ", " and ") for k in small], suffix=" USD million", unit="US$ million", frequency="Annual (2025)", index_axis="y", scope_label="Mineral",
          source=f"DGCI&S TRADESTAT; {CREDIT}", note="India's imports by country of consignment (DGCI&S TRADESTAT), calendar 2025.",
          datasets=[{"label": "From the world", "color": GREY, "values": [rnd(S67["small_in"][k] / 1e6) for k in small]},
                    {"label": "From Canada", "color": CANADA, "values": [rnd(S67["small_ca"][k] / 1e6) for k in small]}],
          details=explain(
              "What India spends on graphite, lithium and rare earths, and how much of it comes from Canada.",
              f"India bought {money_m(S67['small_in']['Natural Graphite'] / 1e6)} of natural graphite, {share(S67['small_ca']['Natural Graphite'], S67['small_in']['Natural Graphite'], 0):.0f}% of it from Canada; lithium imports from Canada were close to zero.",
              "These are the inputs for batteries and permanent magnets, and India's purchases of them are still small; the March 2026 minerals MoU names no minerals or projects yet."))
    metals = [s for s in S67["strat"] if s["k"] in ("nickel", "cuore", "cobalt", "potash", "alu", "zinc", "cu", "iron")]
    metals.sort(key=lambda s: s["in_w"], reverse=True)
    g.add("cepa_minerals_metal_imports", "India's Imports of Metals and Fertiliser Minerals",
          "India's imports from the world and from Canada, US$ million, calendar 2025",
          labels=[s["name"] for s in metals], suffix=" USD million", unit="US$ million", frequency="Annual (2025)", index_axis="y", scope_label="Good",
          source=f"UN Comtrade; {CREDIT}", note="India's imports by country of origin (India to UN Comtrade), calendar 2025.",
          datasets=[{"label": "From the world", "color": GREY, "values": [rnd(s["in_w"] / 1e6) for s in metals]},
                    {"label": "From Canada", "color": CANADA, "values": [rnd(s["in_ca"] / 1e6) for s in metals]}],
          details=explain(
              "India's purchases of copper, aluminium, nickel, cobalt, zinc, iron ore and potash, set against the part bought from Canada.",
              f"India imported {money(next(s['in_w'] for s in metals if s['k'] == 'cuore') / 1e9)} of copper ore, {money_m(next(s['in_ca'] for s in metals if s['k'] == 'cuore') / 1e6)} of it Canadian; in refined copper, aluminium, zinc and iron ore Canada's share is close to nil.",
              "Canada exports these metals in volume to other buyers; India's small take is a gap the minerals partnership could close."))
    listed = len(S67["list"])
    with_fig = listed - len(S67["nofig"])
    g.add("cepa_minerals_list_coverage", "Canada's 34 Critical Minerals: Where a Reserve Figure Exists",
          f"Minerals on the Government of Canada's critical minerals list (June 2024), by whether USGS publishes a Canadian reserve figure",
          labels=["With a published reserve figure", "No reserve figure published"], suffix=" minerals", unit="minerals", frequency="As listed June 2024",
          chart_type="doughnut", scope_label="Status", source=usgs_src,
          note="No reserve figure: " + ", ".join(S67["nofig"]) + ".",
          datasets=[{"label": "Minerals", "colors": [PURPLE, GREY], "values": [with_fig, len(S67["nofig"])]}],
          details=explain(
              f"How many of the {listed} minerals on Canada's critical minerals list have a published Canadian reserve figure.",
              f"{with_fig} of the {listed} have a published reserve figure; {len(S67['nofig'])} — including aluminium, gallium, germanium, tungsten and zinc — have none in USGS's 2026 summaries.",
              "Without a reserve figure, any claim about Canada's share of a mineral rests on production or exploration data, so treat it with care."))
    return g


# ---------------------------------------------------------------- India in the US market

def build_us(data: dict) -> Group:
    rows, meta = data["rows"], data["meta"]
    short = data["short_sections"]
    rival_name = dict(data["rivals"])
    months = data["months"]
    tot = data["tot"]
    covered = sum(r["v"] for r in rows)

    g = Group(
        US_GROUP, "india-in-the-us-market", 14, f"🗽 {US_GROUP}",
        "India's goods sales in America's US$3.4 trillion import market, read from US customs records: month-by-month "
        "value and duty since January 2025, all 21 tariff-schedule categories, the duty India pays against 22 rival "
        "exporters, the 540 products that make up 90% of sales, and how labour-intensive they are.",
        ["US customs records", "Duty vs rivals", "540 products", "Labour intensity"],
        USA, "🗽", "india-us-market.svg", data["source_url"],
    )
    census = f"US Census Bureau International Trade API; {CREDIT}"
    census_asi = f"US Census Bureau International Trade API; MoSPI Annual Survey of Industries 2023-24; {CREDIT}"
    duty_note = ("Duty = calculated duty (CAL_DUT_MO) divided by imports for consumption (CON_VAL_MO), August–October 2026, the "
                 "same formula for India and every rival. A rival is counted on a product only if it shipped at least US$250,000 of it in the quarter.")

    # Per-product duty and per-section aggregates, as on the source page.
    for row in rows:
        row["now"] = row["d"] / row["c"] * 100 if row["c"] else None
        row["lanes"] = {iso: (val, rate) for iso, (val, rate) in (row["r"] or {}).items() if rate is not None and val is not None and val >= 0.25}
    sections = []
    for roman, full in data["sections"]:
        items = [r for r in rows if r["s"] == roman]
        if not items:
            continue
        agg = defaultdict(lambda: [0.0, 0.0])
        for r in items:
            for iso, (val, rate) in r["lanes"].items():
                agg[iso][0] += val
                agg[iso][1] += val * rate / 100
        v, w, c, d = (sum(r[f] for r in items) for f in ("v", "w", "c", "d"))
        rv, rd = sum(a[0] for a in agg.values()), sum(a[1] for a in agg.values())
        ir = d / c * 100 if c else None
        lanes = [ir] + [a[1] / a[0] * 100 for iso, a in agg.items() if a[0] >= 0.25]
        rank = sorted(lanes).index(ir) + 1 if ir is not None else None
        beat = sum(1 for r in items if r["now"] is not None and r["lanes"] and r["now"] <= min(rate for _, rate in r["lanes"].values()))
        sections.append({
            "roman": roman, "name": short.get(roman, full), "full": full, "n": len(items), "v": v, "w": w, "c": c, "d": d,
            "ir": ir, "rr": rd / rv * 100 if rv else None,
            "ch": agg["CHN"][1] / agg["CHN"][0] * 100 if agg.get("CHN") and agg["CHN"][0] else None,
            "rank": rank, "suppliers": len(lanes), "beat": beat,
            "with_rivals": sum(1 for r in items if r["lanes"] and r["now"] is not None),
        })
    sections.sort(key=lambda s: s["v"], reverse=True)
    T = {f: sum(r[f] for r in rows) for f in ("v", "w", "c", "d")}
    quarter_rate = T["d"] / T["c"] * 100

    # 1. Month by month -------------------------------------------------------
    g.subgroup("Month by Month: Sales and Duty", "month-by-month-sales-and-duty",
               "India's Sales to the US and the Duty Rate, Month by Month",
               "The value of Indian goods arriving in the US each month since January 2025, the duty paid on them, and how "
               "much of the total the 540 products on these pages cover.", "india-us-monthly.svg")
    month_note = ("General imports from India (GEN_VAL_MO), all goods arriving including those entering bonded warehouses; "
                  "duty is calculated duty divided by that value. Customs value, excluding freight and insurance.")
    values = [row[0] for row in tot]
    rates = [row[1] for row in tot]
    peak = max(range(len(rates)), key=rates.__getitem__)
    g.add("usmkt_monthly_value", "India's Monthly Sales to the US",
          f"Value of Indian goods arriving in the US each month, US$ billion, {months[0]} to {months[-1]}",
          labels=months, suffix=" USD bn", unit="US$ billion", frequency="Monthly", scope="national", scope_label="Month",
          source=census, note=month_note,
          datasets=[{"label": "General imports from India", "color": INDIA, "values": [rnd(v) for v in values]}],
          details=explain(
              "Indian goods arriving at US ports each month, read from US customs records.",
              f"Sales peaked at {money(max(values))} in {month_name(months[values.index(max(values))])} and fell to {money(min(values))} in {month_name(months[values.index(min(values))])}; {month_name(months[-1])} came in at {money(values[-1])}.",
              "The dip through late 2025 lines up with the jump in US duties on Indian goods; the 2026 recovery shows how much of that trade came back."))
    g.add("usmkt_monthly_duty", "Duty Paid on Indian Goods, Month by Month",
          f"Calculated US duty as a share of the value of Indian goods arriving, per cent, {months[0]} to {months[-1]}",
          labels=months, suffix="%", unit="% of value", frequency="Monthly", scope="national", scope_label="Month",
          chart_type="line", source=census, note=month_note,
          datasets=[{"label": "Duty rate", "color": CHINA, "values": [rnd(v, 1) for v in rates]}],
          details=explain(
              "The duty US Customs calculated on Indian goods each month, as a share of their value.",
              f"The rate was {rates[0]:.1f}% in {month_name(months[0])}, peaked at {rates[peak]:.1f}% in {month_name(months[peak])} and was {rates[-1]:.1f}% in {month_name(months[-1])}.",
              "A duty rate several times its early-2025 level is a direct cost for Indian exporters against rivals that pay less."))
    ytd = len(months) - 12
    prev = sum(values[:ytd])
    curr = sum(values[12:])
    prev_rate = sum(v * r for v, r in zip(values[:ytd], rates[:ytd])) / prev
    curr_rate = sum(v * r for v, r in zip(values[12:], rates[12:])) / curr
    period = f"Jan–{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][ytd - 1]}"
    g.add("usmkt_year_to_date", f"India's Sales to the US, {period} 2025 and 2026",
          f"Value of Indian goods arriving in the US, {period} of each year, US$ billion",
          labels=[f"{period} 2025", f"{period} 2026"], suffix=" USD bn", unit="US$ billion", frequency="Year to date", scope_label="Period",
          source=census, note=month_note,
          datasets=[{"label": "General imports from India", "colors": [GREY, INDIA], "values": [rnd(prev), rnd(curr)]}],
          details=explain(
              f"The first {ytd} months of 2026 against the same months of 2025.",
              f"India sold {money(curr)} against {money(prev)}, {'up' if curr >= prev else 'down'} {abs(curr / prev - 1) * 100:.1f}%; the value-weighted duty rate went from {prev_rate:.1f}% to {curr_rate:.1f}%.",
              "Comparing the same months removes seasonality and shows the net effect of a year of higher US duties."))
    other = meta["india"] - covered - meta["special"]
    g.add("usmkt_coverage", "What the 540 Products Cover",
          "India's 2025 sales to the US split into the 540 products analysed here, the other product lines and special codes, US$ billion",
          labels=["540 largest products", "Other 3,533 product lines", "Special codes (HS chapters 98–99)"], suffix=" USD bn", unit="US$ billion",
          frequency="Annual (2025)", chart_type="doughnut", scope_label="Product set", source=census,
          note="The 540 products are India's largest exports to the US in 2025, ranked by value until they add up to 90% of India's sales.",
          datasets=[{"label": "2025 sales", "colors": [INDIA, GREY, PURPLE], "values": [bn(covered), bn(other), bn(meta["special"])]}],
          details=explain(
              f"India's {money(meta['india'] / 1000)} of goods sales to the US in 2025, divided into the products studied on these pages and the rest.",
              f"The 540 products carry {money(covered / 1000)}, {share(covered, meta['india'], 0):.0f}% of the total; India's sales are {share(meta['india'], meta['us'], 1)}% of America's US${meta['us'] / 1e6:.2f} trillion import bill.",
              "Every other chart in this group is built on these 540 products, so their coverage is what the conclusions rest on."))

    # 2. Categories -----------------------------------------------------------
    g.subgroup("21 Categories of the US Tariff Schedule", "21-categories-of-the-us-tariff-schedule",
               "India's 21 Export Categories to the US",
               "The 540 products grouped into the 21 sections of the Harmonized System: India's 2025 sales, its share of each "
               "US market, and the room left to grow.", "india-us-categories.svg")
    sec_labels = [s["name"] for s in sections]
    sec_note = "The 540 products grouped by HS section; short names are written for the source page. 2025 general imports, customs value."
    g.add("usmkt_section_sales", "India's US Sales by Category, 2025",
          "India's 2025 sales to the US of the 540 products, by HS section, US$ billion",
          labels=sec_labels, suffix=" USD bn", unit="US$ billion", frequency="Annual (2025)", index_axis="y", scope_label="HS section",
          source=census, note=sec_note,
          datasets=[{"label": "India's 2025 sales", "color": INDIA, "values": [bn(s["v"]) for s in sections]}],
          details=explain(
              "Where India's sales to America come from, by the 21 categories of the US tariff schedule.",
              f"{sections[0]['name']} lead at {money(sections[0]['v'] / 1000)}, followed by {sections[1]['name']} at {money(sections[1]['v'] / 1000)} and {sections[2]['name']} at {money(sections[2]['v'] / 1000)}.",
              "Electronics, medicines and gems behave very differently under US tariffs; the mix decides how exposed India's sales are."))
    g.add("usmkt_section_products", "Number of Products in Each Category",
          "How many of the 540 products fall in each HS section",
          labels=sec_labels, suffix=" products", unit="products", frequency="Annual (2025)", index_axis="y", scope_label="HS section",
          source=census, note=sec_note,
          datasets=[{"label": "Products", "color": TEAL, "values": [s["n"] for s in sections]}],
          details=explain(
              "The number of six-digit products from each category among India's 540 largest exports to the US.",
              f"{max(sections, key=lambda s: s['n'])['name']} has the most products ({max(s['n'] for s in sections)}); categories ranked high by value but low by count depend on a few big lines.",
              "A category with many products is harder to hit with a single tariff action; one built on a handful of lines is fragile."))
    by_share = sorted(sections, key=lambda s: s["v"] / s["w"], reverse=True)
    g.add("usmkt_section_share", "India's Share of Each US Market",
          "India's 2025 sales as a share of US imports of the same products from the world, per cent, by HS section",
          labels=[s["name"] for s in by_share], suffix="%", unit="% of US imports", frequency="Annual (2025)", index_axis="y", scope_label="HS section",
          source=census, note=sec_note + " Share = India's sales divided by US imports of the same 540 products from all countries.",
          datasets=[{"label": "India's share", "color": INDIA, "values": [share(s["v"], s["w"], 1) for s in by_share]}],
          details=explain(
              "How much of America's imports of these products India supplies, category by category.",
              f"India's share is highest in {by_share[0]['name']} at {share(by_share[0]['v'], by_share[0]['w'], 1)}% and lowest in {by_share[-1]['name']} at {share(by_share[-1]['v'], by_share[-1]['w'], 1)}%. Across all 540 products it is {share(T['v'], T['w'], 1)}%.",
              "A large share means India is already a main supplier; a small one in a big market is where the growth is."))
    by_room = sorted(sections, key=lambda s: s["w"] - s["v"], reverse=True)
    g.add("usmkt_section_untapped", "The Untapped US Market by Category",
          "US imports of the 540 products from countries other than India, 2025, US$ billion, by HS section",
          labels=[s["name"] for s in by_room], suffix=" USD bn", unit="US$ billion", frequency="Annual (2025)", index_axis="y", scope_label="HS section",
          source=census, note=sec_note + " Untapped = US imports of the product from the world minus India's sales.",
          datasets=[{"label": "Untapped market", "color": GREY, "values": [bn(s["w"] - s["v"]) for s in by_room]},
                    {"label": "India's sales", "color": INDIA, "values": [bn(s["v"]) for s in by_room]}],
          details=explain(
              "The part of each US market, in the products India already sells, that other countries supply.",
              f"In {by_room[0]['name']} America bought {money((by_room[0]['w'] - by_room[0]['v']) / 1000)} from others in 2025. Across the 540 products the untapped market is {money((T['w'] - T['v']) / 1000)}.",
              "These are markets where India already has a foothold, so gaining share is a matter of price, scale and duty, not starting from scratch."))

    # 3. Duty vs rivals -------------------------------------------------------
    g.subgroup("Duty Paid Against Rivals", "duty-paid-against-rivals",
               "What India Pays at the US Border Against 22 Rival Exporters",
               "The duty India pays on its 540 largest exports to the US, category by category, against rivals combined, "
               "against China and against each of 22 rival exporters, August to October 2026.", "india-us-duty.svg")
    duty_secs = [s for s in sections if s["ir"] is not None]
    china_wins = sum(1 for s in duty_secs if s["ch"] is not None and s["ir"] < s["ch"])
    g.add("usmkt_section_duty_vs_rivals", "Duty Rate by Category: India, Rivals and China",
          "Calculated duty as a share of imports for consumption, per cent, August–October 2026, by HS section",
          labels=[s["name"] for s in duty_secs], suffix="%", unit="% duty", frequency="Quarterly (Aug–Oct 2026)", index_axis="y", scope_label="HS section",
          source=census, note=duty_note + " Rivals combined pools all 22 rivals' shipments of the same products.",
          datasets=[{"label": "India", "color": INDIA, "values": [rnd(s["ir"], 1) for s in duty_secs]},
                    {"label": "Rivals combined", "color": USA, "values": [rnd(s["rr"], 1) for s in duty_secs]},
                    {"label": "China", "color": CHINA, "values": [rnd(s["ch"], 1) for s in duty_secs]}],
          details=explain(
              "The duty India pays in each category, set beside the rate its 22 rivals pay together and the rate China pays on the same products.",
              f"Across the 540 products India paid {quarter_rate:.1f}% in August–October 2026. India pays less than China in {'all' if china_wins == len(duty_secs) else china_wins} {'' if china_wins == len(duty_secs) else 'of '}{len(duty_secs)} categories.",
              "US duties now differ sharply by country; where India pays more than its rivals, buyers have a reason to switch supplier."))
    ranked_secs = [s for s in duty_secs if s["rank"] is not None]
    best_rank = min(ranked_secs, key=lambda s: (s["rank"] - 1) / s["suppliers"])
    worst_rank = max(ranked_secs, key=lambda s: (s["rank"] - 1) / s["suppliers"])
    g.add("usmkt_section_rank", "India's Place in the Duty Queue by Category",
          "India's rank among suppliers with data, lowest duty first (1 = India pays the least), and the number of suppliers compared, August–October 2026",
          labels=[s["name"] for s in ranked_secs], suffix="", unit="rank", frequency="Quarterly (Aug–Oct 2026)", index_axis="y", scope_label="HS section",
          source=census, note=duty_note,
          datasets=[{"label": "India's rank (1 = lowest duty)", "color": INDIA, "values": [s["rank"] for s in ranked_secs]},
                    {"label": "Suppliers compared", "color": GREY, "values": [s["suppliers"] for s in ranked_secs]}],
          details=explain(
              "Where India stands among all suppliers of each category once they are lined up from lowest duty to highest.",
              f"Measured against the size of each field, India does best in {best_rank['name']} ({ordinal(best_rank['rank'])} of {best_rank['suppliers']} suppliers) and worst in {worst_rank['name']} ({ordinal(worst_rank['rank'])} of {worst_rank['suppliers']}). It is in the cheaper half of suppliers in {sum(1 for s in ranked_secs if s['rank'] <= s['suppliers'] / 2)} of {len(ranked_secs)} categories.",
              "Rank matters more than the rate itself: importers compare suppliers, so a moderate duty is a handicap if everyone else pays less."))
    g.add("usmkt_section_lowest_duty", "Products Where India Pays the Lowest Duty",
          "Products in each category where India's duty is at or below every rival's, against products with rival data, August–October 2026",
          labels=[s["name"] for s in duty_secs], suffix=" products", unit="products", frequency="Quarterly (Aug–Oct 2026)", index_axis="y", scope_label="HS section",
          source=census, note=duty_note,
          datasets=[{"label": "India pays the lowest duty", "color": GREEN, "values": [s["beat"] for s in duty_secs]},
                    {"label": "Products with rival data", "color": GREY, "values": [s["with_rivals"] for s in duty_secs]}],
          details=explain(
              "Product by product, how often India pays no more duty than the cheapest rival.",
              f"India pays the lowest duty on {sum(s['beat'] for s in duty_secs)} of {sum(s['with_rivals'] for s in duty_secs)} products that have rival data.",
              "Each of these products is one where India's price at the US border is not handicapped by tariffs."))
    agg = defaultdict(lambda: [0.0, 0.0])
    for r in rows:
        for iso, (val, rate) in r["lanes"].items():
            agg[iso][0] += val
            agg[iso][1] += val * rate / 100
    rival_rates = {iso: a[1] / a[0] * 100 for iso, a in agg.items() if a[0] > 0}
    rival_rates["IND"] = quarter_rate
    order = sorted(rival_rates, key=rival_rates.get)
    rate_labels = ["India" if iso == "IND" else rival_name.get(iso, iso) for iso in order]
    g.add("usmkt_rival_rates", "Duty Rate Paid by Each Supplier on India's 540 Products",
          "Calculated duty as a share of imports for consumption across the 540 products, per cent, August–October 2026, India and 22 rivals",
          labels=rate_labels, suffix="%", unit="% duty", frequency="Quarterly (Aug–Oct 2026)", index_axis="y", scope_label="Supplier",
          source=census, note=duty_note + " Each rival's rate pools only the products where it shipped at least US$250,000.",
          datasets=[{"label": "Duty rate", "colors": highlight(rate_labels, "India", INDIA, USA), "values": [rnd(rival_rates[iso], 1) for iso in order]}],
          details=explain(
              "The overall duty each country paid on its shipments of the products India sells most, ranked from lowest to highest.",
              f"India paid {quarter_rate:.1f}%, {ordinal(order.index('IND') + 1)} of {len(order)}; {rate_labels[0]} paid the least at {rival_rates[order[0]]:.1f}% and {rate_labels[-1]} the most at {rival_rates[order[-1]]:.1f}%.",
              "A single number for India's tariff position: the further up this list, the cheaper Indian goods are at the US border."))

    # 4. Top products ---------------------------------------------------------
    g.subgroup("Top 20 Products and Their Markets", "top-20-products-and-their-markets",
               "India's Largest Exports to the US, Product by Product",
               "India's 20 largest exports to the US, its share of each market, the duty it pays against rivals, the "
               "biggest markets India barely supplies, and who else sells America the same goods.", "india-us-products.svg")
    top = sorted(rows, key=lambda r: r["v"], reverse=True)[:20]
    prod_note = "Six-digit HS products; names are short plain-English labels written for the source page. 2025 general imports, customs value."
    g.add("usmkt_top_products", "India's 20 Largest Exports to the US, 2025",
          "India's 2025 sales to the US by six-digit product, US$ billion",
          labels=[r["p"] for r in top], suffix=" USD bn", unit="US$ billion", frequency="Annual (2025)", index_axis="y", scope_label="Product",
          source=census, note=prod_note,
          datasets=[{"label": "India's 2025 sales", "color": INDIA, "values": [bn(r["v"]) for r in top]}],
          details=explain(
              "The 20 products that earn India the most in America.",
              f"{top[0]['p']} lead at {money(top[0]['v'] / 1000)}, {share(top[0]['v'], covered, 0):.0f}% of the 540 products' value; the top 20 together make {share(sum(r['v'] for r in top), covered, 0):.0f}%.",
              "A few products — phones, medicines, diamonds, fuels — carry India's US trade, so a duty change on any one of them moves the total."))
    g.add("usmkt_top_share", "India's Share of the US Market in Its Top 20 Products",
          "India's 2025 sales as a share of US imports of the product from the world, per cent",
          labels=[r["p"] for r in top], suffix="%", unit="% of US imports", frequency="Annual (2025)", index_axis="y", scope_label="Product",
          source=census, note=prod_note,
          datasets=[{"label": "India's share", "color": INDIA, "values": [rnd(r["sh"], 1) for r in top]}],
          details=explain(
              "How much of America's imports of each of India's top 20 products India supplies.",
              f"India's share runs from {max(top, key=lambda r: r['sh'])['sh']:.1f}% of US imports ({max(top, key=lambda r: r['sh'])['p']}) down to {min(top, key=lambda r: r['sh'])['sh']:.1f}% ({min(top, key=lambda r: r['sh'])['p']}).",
              "Where India already dominates, growth must come from the market itself; where its share is small, there is room to take business from rivals."))

    def rivals_combined(r):
        vals = r["lanes"].values()
        total = sum(v for v, _ in vals)
        return sum(v * rate for v, rate in vals) / total if total else None

    g.add("usmkt_top_duty", "Duty on India's Top 20 Products: India Against Rivals",
          "Calculated duty as a share of imports for consumption, per cent, August–October 2026",
          labels=[r["p"] for r in top], suffix="%", unit="% duty", frequency="Quarterly (Aug–Oct 2026)", index_axis="y", scope_label="Product",
          source=census, note=duty_note,
          datasets=[{"label": "India", "color": INDIA, "values": [rnd(r["now"], 1) for r in top]},
                    {"label": "Rivals combined", "color": USA, "values": [rnd(rivals_combined(r), 1) for r in top]}],
          details=explain(
              "For each of India's 20 largest US exports, the duty India pays against the pooled rate of its rivals.",
              f"India pays more than its rivals combined on {sum(1 for r in top if r['now'] is not None and rivals_combined(r) is not None and r['now'] > rivals_combined(r))} of the 20 products.",
              "Products where India pays more are where US buyers have the strongest incentive to switch supplier."))
    room = sorted(rows, key=lambda r: r["w"] - r["v"], reverse=True)[:15]
    g.add("usmkt_untapped_products", "The Biggest US Markets India Barely Supplies",
          "US imports from countries other than India in 2025 for the 15 largest of India's 540 products, US$ billion",
          labels=[r["p"] for r in room], suffix=" USD bn", unit="US$ billion", frequency="Annual (2025)", index_axis="y", scope_label="Product",
          source=census, note=prod_note + " Untapped = US imports from the world minus India's sales.",
          datasets=[{"label": "Untapped market", "color": GREY, "values": [bn(r["w"] - r["v"]) for r in room]},
                    {"label": "India's sales", "color": INDIA, "values": [bn(r["v"]) for r in room]}],
          details=explain(
              "Among products India already sells America, the ones where the market supplied by others is largest.",
              f"{room[0]['p']}: America bought {money((room[0]['w'] - room[0]['v']) / 1000)} from other suppliers in 2025, while India sold {money(room[0]['v'] / 1000)}.",
              "These markets are big enough that a single point of share is worth more than many of India's whole product lines."))
    u_rivals = data["u_rivals"]
    supply = {iso: sum((r["u"] or {}).get(iso) or 0 for r in rows) for iso in u_rivals}
    supply["IND"] = covered
    sup_order = sorted(supply, key=supply.get, reverse=True)
    sup_labels = ["India" if iso == "IND" else rival_name.get(iso, iso) for iso in sup_order]
    g.add("usmkt_who_supplies", "Who Supplies America with India's 540 Products",
          "US imports in 2025 of the 540 products from India and 18 rivals, US$ billion",
          labels=sup_labels, suffix=" USD bn", unit="US$ billion", frequency="Annual (2025)", index_axis="y", scope_label="Supplier",
          source=census, note="2025 general imports of the 540 products from each country, customs value. Available for India and 18 of the 22 rivals.",
          datasets=[{"label": "2025 US imports of the 540 products", "colors": highlight(sup_labels, "India", INDIA, USA),
                     "values": [bn(supply[iso]) for iso in sup_order]}],
          details=explain(
              "Who else sells America the products India sells most, summed across all 540.",
              f"{sup_labels[0]} supplied {money(supply[sup_order[0]] / 1000)}; India {money(covered / 1000)}, {ordinal(sup_order.index('IND') + 1)} of {len(sup_order)}.",
              "These are India's real competitors in the US: the countries an American buyer weighs against an Indian supplier."))

    # 5. Labour intensity -----------------------------------------------------
    g.subgroup("Labour-Intensive Exports", "labour-intensive-exports",
               "How Many Jobs India's US Exports Carry",
               "India's US sales split by how labour-intensive the industry making them is (persons engaged per ₹1 crore of "
               "value added, Annual Survey of Industries 2023-24), and the duty each band pays against rivals.", "india-us-labour.svg")
    asi_note = ("Labour intensity: persons engaged per ₹1 crore of gross value added in the industry making the product, MoSPI "
                "Annual Survey of Industries 2023-24, Statement 5A. High is 10 or more, Middle 6 to 10, Low under 6.")
    bands = ["High", "Middle", "Low"]
    band_rows = {b: [r for r in rows if r["t"] == b] for b in bands}
    unclassified = [r for r in rows if r["t"] not in bands]
    band_labels = [f"{b} labour intensity" for b in bands] + (["Not classified"] if unclassified else [])
    band_values = [sum(r["v"] for r in band_rows[b]) for b in bands] + ([sum(r["v"] for r in unclassified)] if unclassified else [])
    high_top = sorted(band_rows["High"], key=lambda r: r["v"], reverse=True)[:5]
    g.add("usmkt_labour_sales", "India's US Sales by Labour Intensity, 2025",
          "India's 2025 sales of the 540 products by the labour intensity of the industry, US$ billion",
          labels=band_labels, suffix=" USD bn", unit="US$ billion", frequency="Annual (2025)", chart_type="doughnut", scope_label="Labour intensity",
          source=census_asi, note=asi_note,
          datasets=[{"label": "2025 sales", "colors": [GREEN, GOLD, USA, GREY][:len(band_labels)], "values": [bn(v) for v in band_values]}],
          details=explain(
              "How much of India's US sales come from industries that employ many people per rupee of output, and how much from capital-intensive ones.",
              f"High labour-intensity products earned {money(band_values[0] / 1000)} ({share(band_values[0], covered, 0):.0f}%), middle {money(band_values[1] / 1000)} ({share(band_values[1], covered, 0):.0f}%) and low {money(band_values[2] / 1000)} ({share(band_values[2], covered, 0):.0f}%).",
              f"The high band — led by {join_and(r['p'].lower() for r in high_top)} — is where US duties cost Indian jobs most directly."))
    g.add("usmkt_labour_products", "Number of Products by Labour Intensity",
          "How many of the 540 products fall in each labour-intensity band",
          labels=band_labels, suffix=" products", unit="products", frequency="Annual (2025)", scope_label="Labour intensity",
          source=census_asi, note=asi_note,
          datasets=[{"label": "Products", "colors": [GREEN, GOLD, USA, GREY][:len(band_labels)],
                     "values": [len(band_rows[b]) for b in bands] + ([len(unclassified)] if unclassified else [])}],
          details=explain(
              "The count of products in each labour-intensity band.",
              f"{len(band_rows['High'])} products are high labour intensity, {len(band_rows['Middle'])} middle and {len(band_rows['Low'])} low.",
              "Job-rich sales are spread over many product lines rather than a few large ones, so a tariff on any single line touches only part of them."))

    def band_rate(items, rival=False):
        if not rival:
            c = sum(r["c"] for r in items)
            return sum(r["d"] for r in items) / c * 100 if c else None
        val = sum(v for r in items for v, _ in r["lanes"].values())
        return sum(v * rate for r in items for v, rate in r["lanes"].values()) / val if val else None

    g.add("usmkt_labour_duty", "Duty by Labour Intensity: India Against Rivals",
          "Calculated duty as a share of imports for consumption, per cent, August–October 2026",
          labels=band_labels[:3], suffix="%", unit="% duty", frequency="Quarterly (Aug–Oct 2026)", scope_label="Labour intensity",
          source=census_asi, note=duty_note + " " + asi_note,
          datasets=[{"label": "India", "color": INDIA, "values": [rnd(band_rate(band_rows[b]), 1) for b in bands]},
                    {"label": "Rivals combined", "color": USA, "values": [rnd(band_rate(band_rows[b], True), 1) for b in bands]}],
          details=explain(
              "The duty India pays on products from labour-intensive, middle and capital-intensive industries, against its rivals on the same products.",
              f"On high labour-intensity products India paid {band_rate(band_rows['High']):.1f}% against {band_rate(band_rows['High'], True):.1f}% for rivals combined; on low-intensity products {band_rate(band_rows['Low']):.1f}% against {band_rate(band_rows['Low'], True):.1f}%.",
              "If the heaviest duties fall on the most job-rich goods, the employment cost of US tariffs is larger than the trade numbers alone suggest."))
    high = sorted(band_rows["High"], key=lambda r: r["v"], reverse=True)[:15]
    g.add("usmkt_labour_top", "India's Largest Labour-Intensive Exports to the US",
          "The 15 largest high labour-intensity products by 2025 sales, US$ million",
          labels=[r["p"] for r in high], suffix=" USD million", unit="US$ million", frequency="Annual (2025)", index_axis="y", scope_label="Product",
          source=census_asi, note=asi_note,
          datasets=[{"label": "India's 2025 sales", "color": GREEN, "values": [rnd(r["v"]) for r in high]}],
          details=explain(
              "The biggest US earners among products made by India's most labour-intensive industries.",
              f"{high[0]['p']} lead at {money_m(high[0]['v'])}; its industry engages {high[0]['j']:.1f} persons per ₹1 crore of value added.",
              "These are the products where a US order book translates most directly into factory jobs in India."))
    jobs = []
    for s in sections:
        items = [r for r in rows if r["s"] == s["roman"] and r["j"] is not None]
        weight = sum(r["v"] for r in items)
        if weight:
            jobs.append((s["name"], sum(r["v"] * r["j"] for r in items) / weight))
    jobs.sort(key=lambda item: item[1], reverse=True)
    g.add("usmkt_labour_by_category", "Labour Intensity by Category",
          "Persons engaged per ₹1 crore of gross value added, weighted by India's 2025 sales, by HS section",
          labels=[j[0] for j in jobs], suffix=" persons per ₹1 crore GVA", unit="persons per ₹1 crore of GVA", frequency="ASI 2023-24", index_axis="y", scope_label="HS section",
          source=census_asi, note=asi_note + " Each section's figure is the sales-weighted average of its products.",
          datasets=[{"label": "Persons per ₹1 crore GVA", "color": GREEN, "values": [rnd(j[1], 1) for j in jobs]}],
          details=explain(
              "How many people India's industries engage per crore of value added, for each export category, weighted by what India sells.",
              f"{jobs[0][0]} are the most labour-intensive at {jobs[0][1]:.1f} persons per ₹1 crore; {jobs[-1][0]} the least at {jobs[-1][1]:.1f}.",
              "The same dollar of exports supports very different numbers of jobs depending on what is sold."))
    return g


def main() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    groups = [build_cepa(json.loads(CEPA_PATH.read_text(encoding="utf-8"))),
              build_us(json.loads(US_PATH.read_text(encoding="utf-8")))]
    for group in groups:
        existing = next((c for c in catalog["categories"] if c["slug"] == group.category["slug"]), None)
        if existing:
            group.category["order"] = existing["order"]
            existing.clear()
            existing.update(group.category)
        else:
            group.category["order"] = len(catalog["categories"])
            catalog["categories"].append(group.category)
    names = {group.category["name"] for group in groups}
    fresh = {ind["key"]: ind for group in groups for ind in group.indicators}
    catalog["indicators"] = [ind for ind in catalog["indicators"] if ind["category"] not in names and ind["key"] not in fresh]
    catalog["indicators"].extend(fresh.values())
    # Same serialisation as add_metro_to_catalog.py, the previous writer, so a full export stays byte-stable.
    with open(CATALOG_PATH, "w", encoding="utf-8") as handle:
        json.dump(catalog, handle, indent=2)
    for group in groups:
        print(f"{group.category['name']}: {len(group.category['subgroups'])} subgroups, {len(group.indicators)} indicators")


if __name__ == "__main__":
    main()
