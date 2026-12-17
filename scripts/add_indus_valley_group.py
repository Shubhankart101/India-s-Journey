#!/usr/bin/env python3
"""
Adds/updates the "Indus Valley Civilisation" category in data/catalog.json
as a SINGLE unified subgroup article:
  "The Indus Valley Civilisation Comprehensive Excavation Map"
All 5 IVC indicators belong to this single subgroup.
"""

import json

CATALOG_PATH = 'data/catalog.json'

with open(CATALOG_PATH, 'r', encoding='utf-8') as f:
    catalog = json.load(f)

SUBGROUP_NAME = "The Indus Valley Civilisation Comprehensive Excavation Map"
SUBGROUP_SLUG = "the-indus-valley-civilisation-comprehensive-excavation-map"

# 1. Ensure category in catalog
ivc_category = {
    "name": "Indus Valley Civilisation",
    "slug": "indus-valley-civilisation",
    "order": 11,
    "title": "Indus Valley Civilisation",
    "description": "Comprehensive archaeological atlas of 49+ excavations, urban planning, metallurgy, maritime trade networks, undeciphered script concordance, and material culture (c. 3300 – 1300 BCE).",
    "badges": ["Archeology", "Bronze Age", "Epigraphy", "Maritime Trade"],
    "color": "#d4a72c",
    "icon": "citadel",
    "art": "indus-valley.svg",
    "subgroups": [
        {
            "name": SUBGROUP_NAME,
            "slug": SUBGROUP_SLUG,
            "order": 0,
            "title": "The Indus Valley Civilisation Comprehensive Excavation Map & Epigraphy",
            "description": "Comprehensive GIS excavation atlas across 49+ sites and 9 countries, Harappan urban planning, script concordance, metallurgy, maritime trade networks, and material culture.",
            "art": "indus-valley.svg"
        }
    ]
}

existing_cat = next((c for c in catalog['categories'] if c['name'] == 'Indus Valley Civilisation' or c.get('slug') == 'indus-valley-civilisation'), None)
if existing_cat:
    existing_cat.update(ivc_category)
else:
    ivc_category['order'] = len(catalog['categories'])
    catalog['categories'].append(ivc_category)

# 2. Indicators
ivc_indicators = [
    {
        "key": "ivc_urban_settlement_area",
        "title": "Excavated Urban Settlement Area of Major Indus Cities",
        "subtitle": "Estimated maximum urban extent in hectares during Mature Harappan phase",
        "frequency": "archeological",
        "color": "#d4a72c",
        "suffix": " ha",
        "source_url": "https://asi.nic.in",
        "details": "Comparative urban footprint in hectares across primary Indus metropolises based on archeological surveys by ASI and international missions.",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 0,
        "series": {
            "chart_type": "bar",
            "index_axis": "y",
            "source": "Archeological Survey of India & Harappa Archaeological Research Project",
            "labels": ["Rakhigarhi (Haryana)", "Mohenjo-daro (Sindh)", "Harappa (Punjab)", "Dholavira (Gujarat)", "Ganweriwala (Punjab)", "Kalibangan (Rajasthan)", "Banawali (Haryana)", "Lothal (Gujarat)"],
            "datasets": [
                {
                    "label": "Mapped Urban Extent (Hectares)",
                    "colors": ["#f59e0b", "#d97706", "#38bdf8", "#0284c7", "#10b981", "#8b5cf6", "#ec4899", "#06b6d4"],
                    "values": [350, 300, 150, 100, 80, 50, 16, 15]
                }
            ]
        }
    },
    {
        "key": "ivc_steatite_seals_by_site",
        "title": "Cataloged Harappan Inscribed Seals by Excavation Site",
        "subtitle": "Number of inscribed steatite, terracotta, and faience seals in Corpus of Indus Seals",
        "frequency": "archeological",
        "color": "#38bdf8",
        "suffix": " seals",
        "source_url": "https://asi.nic.in",
        "details": "Distribution of inscribed seals and tablets cataloged in the Corpus of Indus Seals and Inscriptions (CISI). Mohenjo-daro and Harappa account for over 85% of all recovered glyptic epigraphs.",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 1,
        "series": {
            "chart_type": "bar",
            "index_axis": "y",
            "source": "Mahadevan Concordance (ASI 1977) & Parpola CISI (Vols 1-3)",
            "labels": ["Mohenjo-daro", "Harappa", "Lothal", "Kalibangan", "Dholavira", "Chanhudaro", "Other Sites (Combined)"],
            "datasets": [
                {
                    "label": "Cataloged Inscribed Objects",
                    "colors": ["#0284c7", "#38bdf8", "#06b6d4", "#10b981", "#f59e0b", "#8b5cf6", "#64748b"],
                    "values": [2150, 1420, 245, 120, 95, 68, 142]
                }
            ]
        }
    },
    {
        "key": "ivc_international_trade_distance",
        "title": "Maritime and Overland Trade Distances from Indus Ports",
        "subtitle": "Kilometres travelled by Harappan merchant expeditions to ancient trade partners",
        "frequency": "historical",
        "color": "#10b981",
        "suffix": " km",
        "source_url": "https://asi.nic.in",
        "details": "Estimated nautical and caravan route distances connecting Indus trade hubs like Lothal and Sutkagan Dor with ancient Gulf and Near Eastern civilizations.",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 2,
        "series": {
            "chart_type": "bar",
            "index_axis": "y",
            "source": "National Institute of Oceanography (Goa) & Possehl Seafaring Studies",
            "labels": ["Meluhha to Mesopotamia (Ur/Kish)", "Lothal to Dilmun (Bahrain/Failaka)", "Makran Coast to Magan (Oman)", "Indus Plains to Shortugai (Oxus River Lapis Mines)", "Gujarat Ports to Susa (Elam)"],
            "datasets": [
                {
                    "label": "Route Distance (km)",
                    "colors": ["#10b981", "#06b6d4", "#38bdf8", "#f59e0b", "#8b5cf6"],
                    "values": [2500, 1850, 950, 1200, 2200]
                }
            ]
        }
    },
    {
        "key": "ivc_top_script_signs_frequency",
        "title": "High-Frequency Signs in the Undeciphered Indus Script",
        "subtitle": "Absolute sign occurrences in the Mahadevan Concordance corpus of 4,000+ texts",
        "frequency": "epigraphic",
        "color": "#f59e0b",
        "suffix": " times",
        "source_url": "https://indusscript.net",
        "details": "Frequency of occurrence of the most common signs in the Indus script corpus according to Iravatham Mahadevan's ASI Concordance (1977).",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 3,
        "series": {
            "chart_type": "bar",
            "index_axis": "y",
            "source": "Iravatham Mahadevan, The Indus Script: Texts, Concordance and Tables (ASI 1977)",
            "labels": ["M-342 (Jar / Vessel Sign)", "M-267 (Bearer / Arrow Sign)", "M-59 (Chevrons / Pincer)", "M-176 (Harrow / Combs)", "M-99 (Fish Sign)", "M-391 (Terminal Strokes)", "M-1 (Standing Human Figure)", "M-48 (Annotated Fish)"],
            "datasets": [
                {
                    "label": "Corpus Occurrences",
                    "colors": ["#f59e0b", "#ea580c", "#d97706", "#0ea5e9", "#10b981", "#8b5cf6", "#ec4899", "#14b8a6"],
                    "values": [1395, 680, 520, 480, 410, 395, 345, 290]
                }
            ]
        }
    },
    {
        "key": "ivc_radiocarbon_phases",
        "title": "Chronological Span of Indus Civilisation Cultural Phases",
        "subtitle": "Calibrated duration (years) alongside urban integration index across Harappan eras",
        "frequency": "chronological",
        "color": "#a855f7",
        "suffix": " yrs",
        "source_url": "https://asi.nic.in",
        "details": "Calibrated chronological sequence of the Indus tradition from Early Regionalization through Mature Urban Climax to Late Post-Urban Localization.",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 4,
        "series": {
            "chart_type": "bar",
            "index_axis": "y",
            "source": "Possehl (2002) & Shaffer Radiocarbon Calibration Synthesis",
            "labels": ["Early Harappan (3300-2600 BCE)", "Mature Harappan (2600-1900 BCE)", "Late Harappan (1900-1300 BCE)"],
            "datasets": [
                {
                    "label": "Calibrated Era Duration (Years)",
                    "colors": ["#f59e0b", "#10b981", "#8b5cf6"],
                    "values": [700, 700, 600]
                }
            ]
        }
    },
    {
        "key": "ivc_settlement_count_by_basin",
        "title": "Harappan Settlement Shifts Across River Basins & Chronological Eras",
        "subtitle": "Surveyed archaeological settlement counts comparing Early, Mature, and Late Harappan horizons",
        "frequency": "archeological",
        "color": "#f59e0b",
        "suffix": " sites",
        "source_url": "https://asi.nic.in",
        "details": "Demonstrates demographic expansion along the Ghaggar-Hakra/Saraswati corridor during the Mature era, followed by dramatic eastward migration into Haryana, Punjab, and western Uttar Pradesh during the Late Harappan phase (Possehl 2002; Mughal 1997).",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 5,
        "series": {
            "chart_type": "bar",
            "source": "Gregory L. Possehl (2002) & M.R. Mughal Cholistan Survey (1997)",
            "labels": ["Cholistan (Saraswati–Hakra)", "Haryana, East Punjab & Doab", "Gujarat (Kutch & Saurashtra)", "Sindh & Lower Indus"],
            "datasets": [
                {
                    "label": "Early Harappan (3300–2600 BCE)",
                    "color": "#f59e0b",
                    "values": [139, 245, 14, 58]
                },
                {
                    "label": "Mature Harappan (2600–1900 BCE)",
                    "color": "#10b981",
                    "values": [174, 218, 290, 86]
                },
                {
                    "label": "Late Harappan (1900–1300 BCE)",
                    "color": "#ef4444",
                    "values": [50, 853, 184, 12]
                }
            ]
        }
    },
    {
        "key": "ivc_inscribed_artifact_typology",
        "title": "Share of Indus Script Inscriptions by Excavated Artifact Medium",
        "subtitle": "Distribution across stamp seals, miniature tablets, pottery graffiti, copper tablets, and clay sealings",
        "frequency": "epigraphic",
        "color": "#ec4899",
        "suffix": " %",
        "source_url": "https://asi.nic.in",
        "details": "Breakdown of inscribed Harappan media cataloged across ASI and HARP corpora, highlighting how administrative stamp seals and miniature votive tablets preserve the bulk of the corpus.",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 6,
        "series": {
            "chart_type": "doughnut",
            "source": "Iravatham Mahadevan ASI Concordance (1977) & Parpola CISI Corpus",
            "labels": ["Steatite Stamp Seals", "Inscribed Miniature Tablets", "Pottery Graffiti Marks", "Incised Copper Tablets & Tools", "Clay Sealings & Tags"],
            "datasets": [
                {
                    "label": "Corpus Share (%)",
                    "values": [58, 19, 11, 6, 6]
                }
            ]
        }
    },
    {
        "key": "ivc_weight_metrology_scale",
        "title": "Harappan Standardized Cubical Chert Weight Series",
        "subtitle": "Binary-to-decimal stone weight progression in grams (ratio 1 = 13.65 g)",
        "frequency": "metrological",
        "color": "#0ea5e9",
        "suffix": " g",
        "source_url": "https://asi.nic.in",
        "details": "Precision-cut banded chert weights from Mohenjo-daro, Harappa, and Lothal adhere to a strict binary progression up to ratio 64 followed by decimal multiples (160, 200, 320), enabling uniform Pan-Indus commerce.",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 7,
        "series": {
            "chart_type": "line",
            "source": "ASI Excavation Reports & Kenoyer Harappan Metrology Studies",
            "labels": ["1/16 (0.85g)", "1/8 (1.71g)", "1/4 (3.42g)", "1/2 (6.84g)", "1 Unit (13.65g)", "2x (27.3g)", "4x (54.6g)", "10x (136.5g)", "20x (273g)"],
            "datasets": [
                {
                    "label": "Calibrated Weight Mass (grams)",
                    "color": "#38bdf8",
                    "values": [0.85, 1.71, 3.42, 6.84, 13.65, 27.3, 54.6, 136.5, 273.0]
                }
            ]
        }
    },
    {
        "key": "ivc_excavated_wells_density",
        "title": "Public Hydraulic Infrastructure: Excavated Masonry Wells by Harappan City",
        "subtitle": "Minimum documented kiln-brick fresh-water wells powering municipal sanitation across cities",
        "frequency": "archeological",
        "color": "#06b6d4",
        "suffix": " wells",
        "source_url": "https://asi.nic.in",
        "details": "Mohenjo-daro alone preserves more than 700 tapering wedge-brick wells serving street blocks and private bathhouses—an urban density of potable groundwater engineering unmatched in the third millennium BCE.",
        "category": "Indus Valley Civilisation",
        "subgroup": SUBGROUP_NAME,
        "subgroup_slug": SUBGROUP_SLUG,
        "position": 8,
        "series": {
            "chart_type": "bar",
            "index_axis": "y",
            "source": "Michael Jansen (Mohenjo-daro Water Works) & ASI Excavation Records",
            "labels": ["Mohenjo-daro (Sindh)", "Harappa (Punjab)", "Chanhudaro (Sindh)", "Dholavira (Kutch Wells + 16 Tanks)", "Lothal (Gujarat)", "Kalibangan (Rajasthan)"],
            "datasets": [
                {
                    "label": "Documented Masonry Wells",
                    "colors": ["#0284c7", "#0ea5e9", "#38bdf8", "#06b6d4", "#10b981", "#14b8a6"],
                    "values": [700, 145, 85, 62, 48, 42]
                }
            ]
        }
    }
]

# Merge/update indicators in catalog
cat_inds_map = {i['key']: i for i in catalog['indicators']}
for ind in ivc_indicators:
    cat_inds_map[ind['key']] = ind
catalog['indicators'] = list(cat_inds_map.values())

with open(CATALOG_PATH, 'w', encoding='utf-8') as f:
    json.dump(catalog, f, indent=2, ensure_ascii=False)

print(f"Updated {CATALOG_PATH} with unified Indus Valley subgroup.")
