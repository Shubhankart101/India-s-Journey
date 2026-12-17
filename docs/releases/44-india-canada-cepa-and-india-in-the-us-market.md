# Release 44: India–Canada Trade & CEPA, and India in the US Market

**Release Date**: December 16, 2026  
**Target Environments**: GitHub Pages static site (`docs/`) and the Azure App Service web app. Both serve the same catalogue.

---

## 1. Summary

This release adds two groups, bringing the atlas to 15 groups, 150 subgroups and 3,228 indicators. Both are built from the data published in two PolityPolicy trade tools:

- **India–Canada Trade & CEPA** ([How to Read CEPA](https://politypolicy.com/HowToReadCEPA)): 31 indicators in 6 subgroups. India and Canada concluded the Comprehensive Economic Partnership Agreement on 12 December 2026 in Ottawa. It is due to be signed in 2027 and aims for C$70 billion of two-way trade by 2030. Two-way trade was US$7.96 billion in 2025-26, and 62% of Canada's imports from India already enter duty free.
- **India in the US Market** ([India in the US Market](https://politypolicy.com/IndiaInTheUSMarket)): 22 indicators in 5 subgroups. India sold US$103.8 billion of goods into the US, 3.0% of US$3.41 trillion of imports. Duty on those goods peaked at 22.0% in October 2025 and was 8.3% in August–October 2026, 13th of 23 comparable suppliers.

The figures are read from data embedded in the two pages, not retyped. Every chart credits the original publisher: DGCI&S, RBI, Statistics Canada, UN Comtrade, Global Affairs Canada, CBSA, USGS, the World Nuclear Association, the IMF, the US Census Bureau or MoSPI.

The release also repaints all 261 site backdrops and card illustrations as realistic, painterly landscapes and landmarks, and fixes a set of data, pipeline and navigation bugs (section E).

---

## 2. What's New

### A. India–Canada Trade & CEPA (order 13, 🍁)
- **Two Ledgers: What Each Side Records**: India's exports compared with Canada's recorded imports, and the reverse. The gap is mostly a matter of origin versus consignment.
- **Canada Among the 25 Largest Economies**: where Canada ranks as a partner for India.
- **What India and Canada Trade**: the main product groups in each direction.
- **The Duty Gap CEPA Would Close**: Canadian duty on Indian goods by category.
- **Strategic Goods: Pulses, Potash, Crude and Uranium**: the commodities behind much of the trade.
- **Critical Minerals: Reserves and Imports**: Canada's reserves compared with India's imports.

### B. India in the US Market (order 14, 🗽)
- **Month by Month: Sales and Duty**: monthly US imports from India and the effective duty rate.
- **21 Categories of the US Tariff Schedule**: India's sales and duty in each section.
- **Duty Paid Against Rivals**: India's effective rate compared with other suppliers that sell at least US$250,000 in the same products.
- **Top 20 Products and Their Markets**: India's largest lines into the US and who else supplies them.
- **Labour-Intensive Exports**: products grouped by the employment bands in MoSPI's Annual Survey of Industries.

### C. Pipeline
- `scripts/pull_politypolicy_trade.py` saves the two pages' data as `data/india-canada-cepa.json` and `data/india-us-market.json`. Use `--html DIR` to parse saved copies offline.
- `scripts/add_trade_partner_groups.py` turns the snapshots into the two groups. `scripts/export_catalog.mjs` runs it after the other group injectors.
- `scripts/update_all_data.py` registers the step `pull-politypolicy-trade` and both snapshots in `DATASET_REGISTRY`.
- `scripts/trade_partner_explainers.py` writes the explainers for each subgroup. `build_explainers.py`, `rich_article_content.py` and `subgroup_articles.py` call it.

### D. Interface and artwork
- Explore has callouts for both groups, linking the PolityPolicy pages and the primary sources (Global Affairs Canada, the US Census Bureau trade API).
- Sources lists the 12 new publishers, both PolityPolicy pages and the new illustrations.
- There are Sanskrit titles for both groups; the dashboard and API pages say 15 groups.
- 13 new illustrations (2 group, 11 subgroup) in `docs/art/` and `frontend/public/art/`.
- **Painted artwork across the site.** All 261 backdrops and card illustrations in `frontend/public/art/` and `docs/art/` are repainted as realistic, softly painterly scenes in the spirit of hand-painted anime backgrounds. Examples include the Taj Mahal over its garden pool, the Hampi vimana among granite boulders, a GSLV lifting off across the Sriharikota lagoon, monsoon paddies, Varanasi's ghats and a night flight over city lights.
  - `scripts/artkit/` is a small procedural renderer built on numpy and Pillow. It combines sky and cloud painting, heightfield terrain, a signed-distance raymarcher for buildings and machines, and a painterly finishing pass.
  - `scripts/paint_art.py` maps every file to a scene and writes both folders. It accepts name filters, `--list`, `--jobs` and `--sheet`.
  - File names are unchanged. Each file is still an SVG, now wrapping a WebP painting with a slow drift animation that stops under `prefers-reduced-motion`. The India in Maps files keep their `data-art` motifs.
  - The old flat-vector generators (`generate_art.py`, `generate_all_subgroup_art.py`, `make_all_art_transparent.py`) and the art code in `build_india_maps.py` are removed.
  - Group cards and Explore tiles now crop the paintings to fill a rounded frame (`object-fit: cover`) instead of floating transparent drawings. Cache keys for the India in Maps art are bumped.

### E. Fixes
- `add_indus_valley_group.py` and `add_ancient_empires_and_art.py` no longer rewrite `frontend/src/data/group-explainers.json`. `build_explainers.py` already rebuilt that file from the catalogue. When `export_catalog.mjs` ran alone, as it does in the test suite, those writes reordered the tracked file.
- **WPI on the Pulse dashboard.** The OEA site serves an incomplete certificate chain, so the monthly fetcher failed and replaced the WPI series with an error.
  - `fetch_economic_survey_monthly.py` now completes the chain from the certificate's own issuer link, with verification left on.
  - It keeps the previous series if a fetch fails.
  - It reports year-on-year inflation from the 2022-23 index (November 2026: 11.92%). The Pulse card had shown a stale 2.36%.
- **Judiciary charts.**
  - NJDG no longer names the jurisdictions in its High Court senior-citizen and women tables. The 12 charts built from them showed 15 bars all labelled "None" and have been dropped.
  - Links to the two affected subgroups redirect to the merged "Leading jurisdictions" subgroup.
  - Unrecorded case stages now read "Not recorded".
  - Stray quote marks around NJDG labels are removed.
  - Categories that NJDG lists twice under one name are summed into one bar.
- **Data pipeline registry.** `update_all_data.py` now registers the DPI payments, infrastructure and market-indices collectors and the OpenAPI schema. The refresh-sports step recorded its flag instead of its script.
- **Source audit.**
  - The audit's RBI table-to-URL rule now applies only to the Handbook of Statistics on Indian States, the publication its page numbering belongs to.
  - The Kushan monasteries chart names its ASI publisher first.
- **Explore and maps.**
  - The metro length chart is a city bar chart, not a state map, and cites its source at the top level.
  - Coal, Oil & Gas is held to six article sections.
  - The sign-in page shows the live indicator count instead of a fixed 3,082.
  - Old subgroup links whose names contain "&" (for example "Per Capita Income & Wealth") now follow their redirect. Previously they fell through to a guessed subgroup. A link that already names a live subgroup is never redirected.

### F. Documentation
- `docs/PIPELINES.md`: both snapshots, both groups, and a section on the formulas and the rival threshold.
- `docs/SOURCES-AND-LIMITATIONS.md`: a new section, "India–Canada trade and the US import market".
- `README.md`: badges, the groups table, features, sources and credits.

---

## 3. Upgrade Notes

1. Rebuild the catalogue and site: `node scripts/export_catalog.mjs`, `python scripts/build_explainers.py`, `node scripts/export_static_api.mjs`, then `npm ci`, `npm test` and `npm run build:static` in `frontend/`.
2. To refresh the figures, run `python scripts/pull_politypolicy_trade.py`, or `python scripts/update_all_data.py --only pull-politypolicy-trade`. The step needs network access; the committed snapshots are used otherwise.
3. To repaint artwork, install the art dependencies with `python -m pip install -r scripts/requirements-art.txt`. Then run `python scripts/paint_art.py`, or pass name filters such as `python scripts/paint_art.py taj maps-`. A full repaint takes about 1–2 hours on four cores, and output is deterministic per file name.

---

## 4. Verification and Known Limits

- New tests in `tests/test_trade_partner_groups.py` cover:
  - the literal parser;
  - the step and dataset registration;
  - that the catalogue matches a fresh build from the snapshots;
  - that every chart is complete, credited and illustrated;
  - the US duty calculation (sum of duty over sum of value);
  - the explainer sections.
- The two ledgers disagree. India counts goods by consignment and Canada by origin. For example, Canada records Indian crude imports that India's ledger does not show as going to Canada. Both are shown, and neither is "corrected".
- The 540 products charted in detail cover US$93.4 billion, 90% of India's US$103.8 billion. The other 3,533 tariff lines and the special HS chapters 98–99 appear only in the coverage chart.
- The CEPA has been concluded but not signed, and its tariff schedules are not public. The duty charts show the rates actually paid in calendar 2025, not CEPA rates.
- For 21 of the 34 critical minerals, the source gives no reserve figure for Canada.

Previous: [GenAI and Agentic "Ask the Atlas", Under a Hard Monthly Budget](./43-genai-agentic-ask-the-atlas-under-budget.md)
