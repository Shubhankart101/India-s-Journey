"""Hand-written explainer content for the two PolityPolicy trade groups.

India–Canada Trade & CEPA (https://politypolicy.com/HowToReadCEPA) and India in the US Market
(https://politypolicy.com/IndiaInTheUSMarket) are built by scripts/add_trade_partner_groups.py. This module holds
the prose that build_explainers.py, subgroup_articles.py and rich_article_content.py use for them. The prose avoids
figures that move when the snapshots are refreshed; section text takes its numbers from each chart's own
"How to read it" line, which the injector computes from the data.
"""

GROUP_TEXT = {
    "India–Canada Trade & CEPA": [
        "On 12 December 2026, in Ottawa, India and Canada concluded negotiations on a Comprehensive Economic "
        "Partnership Agreement. Signing is expected in 2027, and both governments want two-way trade to reach "
        "C$70 billion by 2030. This chapter sets out the goods trade that target starts from.",
        "Before any total, it shows how the trade is counted. India's DGCI&S records financial years, values imports "
        "CIF and credits them to the country of consignment; Statistics Canada records calendar years, values imports "
        "FOB and credits them to the country of origin. The two ledgers never agree, so every chart names the one it uses.",
        "From there the chapter places Canada among the 25 largest economies India trades with, lists what crosses the "
        "border each way, measures the duty Indian goods pay in Canada today, and follows the goods both governments "
        "call strategic: pulses, potash, crude oil, uranium and the critical minerals in Canada's rocks.",
        "All figures are taken from Tushar Gupta's data story How to Read CEPA on PolityPolicy.com, which compiles "
        "DGCI&S TRADESTAT, the RBI Handbook of Statistics, Statistics Canada via UN Comtrade, Canada's Customs Tariff, "
        "the World Nuclear Association, USGS Mineral Commodity Summaries and the IMF World Economic Outlook.",
    ],
    "India in the US Market": [
        "America imported US$3.4 trillion of goods in 2025, and India supplied about 3% of them. This chapter "
        "reads India's place in that market from America's own customs records, as published by the US Census "
        "Bureau: what India sells, how big each market is, and what the border takes in duty.",
        "Every duty comparison uses the same products, the same months and the same formula for India and every "
        "rival: calculated duty divided by imports for consumption. A rival is counted on a product only if it "
        "shipped at least US$250,000 of it in the quarter, so occasional consignments do not set the benchmark.",
        "The chapter begins month by month, with the value of Indian goods arriving and the duty calculated on them "
        "since January 2025. It then takes apart the 540 products that make up 90% of India's 2025 sales: by the 21 "
        "sections of the US tariff schedule, by the duty India pays against 22 rival exporters, product by product for "
        "the twenty largest, and by how many people the Indian industry making each product employs.",
        "All figures are taken from Tushar Gupta's India in the US Market data tool on PolityPolicy.com, built on the "
        "US Census Bureau's International Trade API and MoSPI's Annual Survey of Industries 2023-24.",
    ],
    # Subgroup entries: the first paragraph opens the subgroup's first section.
    "Two Ledgers: What Each Side Records": [
        "Every shipment between India and Canada is counted twice, once by each customs service, and the two counts never match.",
    ],
    "Canada Among the 25 Largest Economies": [
        "Canada is one of the world's ten largest economies, but it sits near the foot of the 25 largest in India's goods trade.",
    ],
    "What India and Canada Trade": [
        "India sends Canada medicines, jewellery and machinery; Canada sends India pulses, aircraft, coal and potash.",
    ],
    "The Duty Gap CEPA Would Close": [
        "Most Indian goods already enter Canada duty free, so the agreement's tariff gains sit in a smaller dutiable "
        "slice and in products the two countries barely trade yet.",
    ],
    "Strategic Goods: Pulses, Potash, Crude and Uranium": [
        "India's dal bowl leans on Canada; its fuel tank barely does.",
    ],
    "Critical Minerals: Reserves and Imports": [
        "Canada has the rocks; India barely buys them.",
    ],
    "Month by Month: Sales and Duty": [
        "US customs records show, month by month, how much India sold America and how much duty its goods paid at the border.",
    ],
    "21 Categories of the US Tariff Schedule": [
        "The 540 products fall into all 21 sections of the US tariff schedule, but a few categories carry most of the value.",
    ],
    "Duty Paid Against Rivals": [
        "At the US border what counts is not India's duty rate on its own but the rate its competitors pay on the same goods.",
    ],
    "Top 20 Products and Their Markets": [
        "A short list of products carries most of India's US sales, led by smartphones and generic medicines.",
    ],
    "Labour-Intensive Exports": [
        "The same dollar of exports supports very different numbers of Indian jobs depending on what is sold.",
    ],
}

# subgroup -> [(section title, indicator keys, closing context paragraph)]
SUBGROUP_SECTIONS = {
    "Two Ledgers: What Each Side Records": [
        ("India's Sales to Canada, Counted Twice", ["cepa_ledger_india_sells"],
         "Canada records an import from India wherever the goods were made, even if they reached Canada through a US "
         "or European port; India records an export against the country it shipped the goods to. Indian-made goods "
         "routed through third countries therefore appear on Canada's ledger but not on India's Canada line."),
        ("Canada's Sales to India, Counted Twice", ["cepa_ledger_india_buys"],
         "India values its imports CIF, with freight and insurance to an Indian port included, while Canada values its "
         "exports FOB at its own port of exit. The same cargo is therefore worth more on India's ledger than on "
         "Canada's, before any difference in which country it is credited to."),
        ("How Far Apart the Ledgers Are", ["cepa_ledger_gap", "cepa_ledger_latest"],
         "A third difference is the calendar: India's financial year runs April to March and Canada's January to "
         "December, so each Indian year is set beside the Canadian year it starts in. None of the three differences "
         "means trade is missing; they mean any bilateral total, including the C$70 billion target, needs its ledger named."),
    ],
    "Canada Among the 25 Largest Economies": [
        ("Canada Against the 25 Largest Economies", ["cepa_partner_trade", "cepa_trade_intensity"],
         "The 25 economies are the largest by 2025 GDP in current US dollars in the IMF's October 2026 World Economic "
         "Outlook, with India left out. Dividing trade by the partner's GDP corrects for size: an economy that trades "
         "little with India sits low on the second chart however large it is."),
        ("Rank and Share Year by Year", ["cepa_partner_rank", "cepa_canada_share"],
         "Rank and share strip out the growth of India's trade as a whole, which lifts most partners' totals over time. "
         "A partner can trade more with India every year and still lose ground if others grow faster; on the rank chart "
         "a lower number is better."),
        ("Two-Way Trade and the Balance", ["cepa_two_way"],
         "These are India's records: exports FOB and imports CIF, by financial year. The balance is exports minus "
         "imports, so a positive value is an Indian surplus on India's own count; Canada's ledger shows a larger "
         "Indian surplus in every year."),
    ],
    "What India and Canada Trade": [
        ("What India Sells Canada", ["cepa_export_chapters", "cepa_export_products"],
         "Chapters are the two-digit level of the Harmonized System and headings the four-digit products beneath them, "
         "so one chapter bar adds up many headings. Bars are ranked by the latest financial year with the year before "
         "beside them, which shows which lines are growing and which are shrinking."),
        ("What India Buys from Canada", ["cepa_import_chapters", "cepa_import_products"],
         "India's purchases are a commodity basket: pulses depend on Indian harvests and import duties, aircraft arrive "
         "as single large orders, and coal, potash and wood pulp follow world prices. Swings in this list from one year "
         "to the next say more about those forces than about the relationship."),
        ("How Concentrated the Export Basket Is", ["cepa_export_concentration"],
         "A basket spread across many product groups is less exposed to a shock in any one sector. Whether the top five "
         "chapters' share falls is one simple test of whether the agreement broadens the trade rather than deepening a few lines."),
    ],
    "The Duty Gap CEPA Would Close": [
        ("Duty Bands on Canada's Imports from India", ["cepa_duty_bands"],
         "These are Canada's records, by country of origin, for calendar 2025. Each product's duty is the average of "
         "Canada's Customs Tariff rates on the eight-digit lines beneath its six-digit code, at the rates in force in "
         "December 2026; India pays the standard most-favoured-nation rate."),
        ("The Six Sectors Where Duty Goes to Zero", ["cepa_six_sectors_market", "cepa_six_sectors_share", "cepa_six_sectors_duty"],
         "The six sectors are those where, by India's Commerce Ministry's account, the agreement brings duty to zero. "
         "Each rival is shown at the lowest rate its own trade agreements or preferences give it, so the cut matters "
         "most where Canada's market is large, India's share is small and today's duty is high."),
        ("Missed Connections", ["cepa_missed_connections"],
         "Overlap is the smaller of Canada's imports of a product from the world and India's exports of it to the world: "
         "trade that could happen if Indian sellers met Canadian buyers. Where such products already enter duty free, "
         "the barrier is distance, standards or buyer links rather than tariffs."),
    ],
    "Strategic Goods: Pulses, Potash, Crude and Uranium": [
        ("Who Depends on Whom", ["cepa_strategic_dependence", "cepa_strategic_reliance"],
         "The sixteen goods are those both governments call strategic, from pulses and potash to metals, fuels, uranium "
         "and aero engines. Both charts are calendar 2025 by value: India's imports by country of origin and Canada's "
         "exports by destination, each as reported to UN Comtrade."),
        ("One Barrel, Three Answers", ["cepa_crude_three_ways"],
         "Origin credits the country where the oil was produced, consignment the country it was shipped from, and Canada "
         "records exports by the destination known when they leave. The joint statement of 2 March 2026 says India "
         "intends to source LNG from Canada and work toward its first long-term LPG supply arrangement, and also names "
         "potash and heavy oil."),
        ("Uranium and the Cameco Contract", ["cepa_uranium_requirements", "cepa_cameco_coverage"],
         "Cameco, based in Saskatoon, is one of the world's largest uranium producers. In March 2026 India's Department "
         "of Atomic Energy signed with it for nearly 22 million pounds of uranium concentrate, to be delivered from 2027 "
         "to 2035; delivery schedules are not public, so the yearly figure spreads the contract evenly over nine years."),
        ("India's Nuclear Pipeline", ["cepa_nuclear_pipeline"],
         "The World Nuclear Association's reactor table counts operable capacity net and other stages gross; planned "
         "reactors are approved, funded or committed, and proposed ones are specific programmes or sites. The gap to "
         "100 GW by 2047 is capacity that no project yet stands behind."),
    ],
    "Critical Minerals: Reserves and Imports": [
        ("Canada's Share of World Reserves", ["cepa_minerals_reserves", "cepa_minerals_rank"],
         "Reserves are the part of known deposits that can be mined at today's prices with today's technology, reported "
         "by USGS on the basis it states for each mineral, such as K2O for potash or contained metal for nickel. Uranium "
         "is shown by known recoverable resources from the World Nuclear Association, a wider measure, so compare it with care."),
        ("What Canada Mines", ["cepa_minerals_production"],
         "Mine output is what can be shipped this decade, while reserves describe the longer run. A large share of world "
         "production means a partner can supply now; a large reserve share with little production points to projects "
         "that would need investment first."),
        ("What India Imports, and From Canada", ["cepa_minerals_battery_imports", "cepa_minerals_metal_imports"],
         "The battery and magnet minerals are India's imports by country of consignment (DGCI&S), and the metals and "
         "potash by country of origin (UN Comtrade), both for calendar 2025. The memorandum of understanding on critical "
         "minerals signed on 2 March 2026 names no minerals or projects."),
        ("Where No Reserve Figure Exists", ["cepa_minerals_list_coverage"],
         "Canada's critical minerals list, published in June 2024, names 34 minerals. Where USGS publishes no reserve "
         "figure for Canada, any claim about Canada's share of that mineral rests on production or exploration data instead."),
    ],
    "Month by Month: Sales and Duty": [
        ("Monthly Sales Since January 2025", ["usmkt_monthly_value"],
         "These are general imports: the customs value of all goods arriving from India, including those entering bonded "
         "warehouses before release, excluding freight and insurance. Monthly totals move with shipping schedules and "
         "seasonal orders as well as with tariffs, so read single months with care."),
        ("The Duty Rate Month by Month", ["usmkt_monthly_duty"],
         "The monthly rate divides the duty US Customs calculated by the value of all goods arriving that month. It is "
         "what Indian goods actually paid on average, so it moves with the mix of products shipped as well as with the "
         "tariff schedule."),
        ("Year to Date and Coverage", ["usmkt_year_to_date", "usmkt_coverage"],
         "Comparing the same months of two years removes seasonality. The 540 products are India's largest lines in "
         "2025, ranked by value until they add up to 90% of its sales; the rest is spread over thousands of smaller "
         "product lines and the special codes of HS chapters 98 and 99."),
    ],
    "21 Categories of the US Tariff Schedule": [
        ("Sales and Products by Category", ["usmkt_section_sales", "usmkt_section_products"],
         "The 21 sections of the Harmonized System group its 97 chapters, from live animals to works of art; the short "
         "names here were written for the source page. A category built on a few large lines is more exposed to a single "
         "tariff action than one spread across many products."),
        ("India's Share of Each US Market", ["usmkt_section_share"],
         "Share is India's sales divided by US imports of the same products from all countries, so it is measured only on "
         "the products India already sells, not on the whole of each section."),
        ("The Untapped Market", ["usmkt_section_untapped"],
         "Untapped is the US market for these products minus India's sales. Because India already sells every product "
         "counted, gaining share here is a matter of price, scale and duty rather than entering a new market."),
    ],
    "Duty Paid Against Rivals": [
        ("India, Rivals and China by Category", ["usmkt_section_duty_vs_rivals"],
         "Duty is calculated duty divided by imports for consumption over the latest three months published, the same "
         "formula for every country. Rivals combined pools all 22 rivals' shipments of the same products, so it leans "
         "towards the largest rival suppliers in each category."),
        ("India's Place in the Duty Queue", ["usmkt_section_rank", "usmkt_section_lowest_duty"],
         "India's rank is its place among every supplier with data, lowest duty first. Importers compare suppliers, so a "
         "moderate rate is a handicap when the field pays less, and a high one can still be an edge when rivals pay more."),
        ("Twenty-Three Suppliers Compared", ["usmkt_rival_rates"],
         "Each country's rate pools only those of the 540 products where it shipped at least US$250,000 in the quarter, "
         "so the rates cover different baskets: a supplier selling mostly duty-free goods ranks well even if it pays "
         "heavy duty on a few lines."),
    ],
    "Top 20 Products and Their Markets": [
        ("The Top 20 and India's Share", ["usmkt_top_products", "usmkt_top_share"],
         "Products are six-digit HS codes with short plain-English names written for the source page; values are 2025 "
         "general imports at customs value. A few very large lines make India's US sales sensitive to any tariff "
         "decision on them."),
        ("Duty on the Top 20", ["usmkt_top_duty"],
         "Where India pays more than its rivals on a top product, US buyers have the clearest reason to switch supplier; "
         "where it pays less, the gap is an advantage to defend."),
        ("Big Markets and Big Rivals", ["usmkt_untapped_products", "usmkt_who_supplies"],
         "Who supplies is each country's 2025 US sales of India's 540 products, available for India and 18 of the 22 "
         "rivals. The untapped list shows markets where a single point of share would be worth more than many of "
         "India's smaller product lines."),
    ],
    "Labour-Intensive Exports": [
        ("Sales and Products by Labour Band", ["usmkt_labour_sales", "usmkt_labour_products"],
         "Labour intensity is persons engaged per ₹1 crore of gross value added in the Indian industry that makes each "
         "product, from MoSPI's Annual Survey of Industries 2023-24 (Statement 5A). High is 10 or more, middle 6 to 10 "
         "and low under 6; it describes the industry, not the individual exporter."),
        ("Duty by Labour Band", ["usmkt_labour_duty"],
         "The duty comparison uses the same quarter and formula as the rest of the group. If the heaviest duties fall on "
         "the most job-rich goods, the employment cost of US tariffs is larger than the trade figures alone suggest."),
        ("The Most Job-Rich Exports", ["usmkt_labour_top", "usmkt_labour_by_category"],
         "Category figures are sales-weighted averages of their products. Because the same dollar of exports supports "
         "very different numbers of jobs, the composition of the basket matters as much as its size."),
    ],
}

# Long-form subgroup explainers: the first paragraph says what the subgroup covers, the second how to read it.
SUBGROUP_ARTICLES = {
    "Two Ledgers: What Each Side Records": [
        "This subgroup sets India's and Canada's records of the same trade side by side, in both directions, from "
        "2009-10 to the latest year: India's DGCI&S figures by financial year, Statistics Canada's by calendar year, "
        "and the gap between them.",
        "Read each pair of lines as one flow measured twice. Where Canada's line for Indian goods sits above India's, "
        "Canada is crediting India with Indian-made goods that reached it through other countries; where India's line "
        "for Canadian goods sits above Canada's, India's import value includes freight and insurance to Indian ports.",
        "India's records come from DGCI&S TRADESTAT from 2017-18 and from the Direction of Foreign Trade tables in the "
        "RBI Handbook of Statistics on Indian Economy for earlier years. Canada's come from Statistics Canada on a "
        "customs basis, as reported to UN Comtrade in US dollars.",
        "The differences are definitions, not errors: valuation (CIF against FOB), attribution (country of "
        "consignment against country of origin) and the reporting year. Together they decide how balanced the "
        "relationship looks from each capital.",
        "Any target for the relationship, including the C$70 billion goal for 2030, is a number on one of these "
        "ledgers. Naming the ledger is the first step in judging whether the target is met.",
    ],
    "Canada Among the 25 Largest Economies": [
        "This subgroup compares India's goods trade with Canada against its trade with each of the world's 25 largest "
        "economies, from 2009-10 to the latest year: by value, by rank, by share of India's total and scaled by the "
        "partner's GDP.",
        "All values are India's records. Rank is Canada's place among the 25 by exports plus imports, so a lower number "
        "is better; trade per trillion dollars of partner GDP is a rough measure of how closely two economies are tied, "
        "whatever their size.",
        "Canada is the world's 10th largest economy in the IMF's 2025 figures, yet it sits near the foot of India's "
        "list of large partners, and lower still when trade is scaled by GDP. The charts measure that gap; they do not "
        "by themselves explain it.",
        "Canada's shares of India's exports and imports are each around one per cent or less, so even a large rise in "
        "India–Canada trade would leave Canada a modest part of India's total. That frames what the agreement can and "
        "cannot change.",
        "The two-way chart adds the balance on India's records, where India has run a surplus in only a few years. "
        "Canada's own ledger shows a larger Indian surplus in every year, for the reasons set out under Two Ledgers.",
    ],
    "What India and Canada Trade": [
        "This subgroup lists what crosses the border each way on India's records: the largest HS chapters and "
        "four-digit headings India sells to and buys from Canada in the latest two financial years, and how much of "
        "India's sales the top five chapters carry.",
        "Bars are ranked by the latest year, with the previous year beside them in grey. Chapters are broad product "
        "groups and headings the products within them, so the two views of each direction count the same trade at "
        "different levels of detail.",
        "India's sales lean on manufactured goods — medicines, jewellery, machinery, steel articles and chemicals — "
        "while its purchases are a commodity basket of pulses, coal, potash, wood pulp, ores and diamonds, along with aircraft.",
        "Commodity purchases swing with harvests, prices and import duties, and aircraft arrive as single large orders, "
        "so India's imports from Canada can move sharply from one year to the next without any change in policy.",
        "The agreement's tariff schedule matters most for manufactured lines where Canada still charges duty, such as "
        "clothing and footwear; The Duty Gap CEPA Would Close measures those duties line by line, on Canada's records.",
    ],
    "The Duty Gap CEPA Would Close": [
        "This subgroup reads Canada's 2025 imports from India by the duty each product pays today, the six sectors "
        "where the agreement brings duty to zero, and the products Canada buys in bulk and India sells in bulk that "
        "rarely travel between them.",
        "These are Canada's records, by country of origin, with duty taken from Canada's Customs Tariff in force in "
        "December 2026. Trade values are in US dollars; duty rates are averages across the eight-digit tariff lines "
        "beneath each six-digit product.",
        "Most of what India sells Canada already enters duty free, so tariff cuts touch only the dutiable slice. The "
        "agreement's larger gains depend on new products reaching Canada rather than cheaper versions of those already sold.",
        "The six sectors are those named by India's Commerce Ministry: auto parts and transport goods; gems and "
        "jewellery; textiles and clothing; furniture, toys and sports goods; leather and footwear; and glass, ceramics "
        "and headgear. In each, India supplies only a small share of Canada's imports, and rivals with Canadian trade "
        "agreements often pay less duty.",
        "Duty shown is Canada's standard rate. Steel under quota enters duty free for India within quarterly quotas, "
        "with a 50% surtax above them, and US goods may also face Canada's counter-tariffs, which are not shown.",
    ],
    "Strategic Goods: Pulses, Potash, Crude and Uranium": [
        "This subgroup follows the sixteen goods both governments call strategic — pulses, potash, metals, fuels, "
        "uranium and aero engines — measuring how much of India's purchases come from Canada and how much of Canada's "
        "sales go to India, then counting Canadian crude three ways and setting the Cameco uranium contract against "
        "India's reactor needs.",
        "The dependence charts are calendar 2025 by value, from UN Comtrade: India's imports by country of origin and "
        "Canada's exports by destination. A good with no figure on one side is left off that chart and named in its note.",
        "Pulses are the one place where dependence runs both ways: Canada supplies more than half of India's imported "
        "peas and lentils, and India takes a fifth or more of Canada's exports of each. Potash also leans on Canada; "
        "fuels do not, on any of the three counts.",
        "Crude oil shows why the ledger matters. Counted by country of origin, India bought Canadian crude worth close "
        "to US$2 billion in 2025; counted by consignment it bought very little, and Canada recorded none going to India, "
        "because the oil reached India by way of other countries.",
        "Uranium is the most concrete strategic item. The CAD 2.6 billion Cameco contract signed in March 2026 runs from "
        "2027 to 2035, and India's goal of 100 GW of nuclear capacity by 2047 means its fuel needs will grow with every "
        "reactor it builds.",
    ],
    "Critical Minerals: Reserves and Imports": [
        "This subgroup sets Canada's share of world reserves and world mine output, for the critical minerals where a "
        "Canadian reserve figure is published, against what India imports of those minerals and how much of it comes "
        "from Canada.",
        "Reserves and production come from USGS Mineral Commodity Summaries 2026, with uranium from the World Nuclear "
        "Association. Ranks are among countries with a published reserve figure, so a shorter bar is a better place. "
        "India's imports are calendar 2025 values in US dollars, with Canada's part beside the total.",
        "Canada is a top-three holder of potash, titanium, niobium and uranium, and mines a large share of the world's "
        "potash and uranium but a small share of most metals on its list. Production, not reserves, is what can be "
        "shipped this decade.",
        "India buys most of these minerals elsewhere. Its purchases of graphite, lithium and rare earths, the battery "
        "and magnet inputs, are small, although Canada supplies a large part of its natural graphite; Canada supplies "
        "a small part of the copper ore India imports and almost none of its refined copper, aluminium, zinc or iron ore.",
        "A memorandum of understanding on critical minerals cooperation was signed on 2 March 2026, but it names no "
        "minerals or projects. Of the 34 minerals on Canada's list, most have no published Canadian reserve figure, "
        "so claims about Canada's weight in them rest on thinner evidence.",
    ],
    "Month by Month: Sales and Duty": [
        "This subgroup follows the value of Indian goods arriving in the US each month since January 2025, the duty US "
        "Customs calculated on them, the same months of the latest two years side by side, and how much of India's 2025 "
        "sales the 540 products studied in this group cover.",
        "Bars are US$ billion at customs value, excluding freight and insurance; the duty line is a share of that value. "
        "The year-to-date chart compares identical months, which removes the seasonal pattern single months carry.",
        "The duty rate on Indian goods rose several-fold through 2025, peaking in October, and fell back in early 2026; "
        "sales slid from their March 2025 high to a low in February 2026 before recovering. The data shows the timing; "
        "on its own it cannot separate the effect of duties from currency, demand or shipping changes.",
        "General imports count everything arriving, including goods entering bonded warehouses; imports for "
        "consumption, used for the rival comparisons elsewhere in this group, count only goods released into the US "
        "market. The two can differ in any month.",
        "Every other chart in the group is built on the 540 products that make up 90% of India's 2025 sales, so their "
        "coverage is what the group's conclusions rest on.",
    ],
    "21 Categories of the US Tariff Schedule": [
        "This subgroup sorts the 540 products into the 21 sections of the Harmonized System and shows, for each, India's "
        "2025 sales, the number of products, India's share of the US market for them and the part of that market other "
        "countries supply.",
        "Sales and the untapped market are in US$ billion; share is a per cent of US imports of the same products from "
        "all countries. Only products India already sells are counted, so a category's share describes India's footing "
        "in its existing lines, not in the whole section.",
        "Machinery and electronics, chemicals and pharmaceuticals, and textiles and apparel carry most of the value. "
        "India's shares are highest in farm and natural-resource categories such as fats and oils, seafood, wood and "
        "vegetable products, and lowest in instruments, works of art and footwear.",
        "The untapped market is largest in machinery and electronics, where America buys far more from other suppliers "
        "than from India; small shares in very large markets are where growth is most possible.",
        "Electronics, medicines and gems behave very differently under US tariffs, so the mix of categories decides how "
        "exposed India's sales are to any single tariff decision.",
    ],
    "Duty Paid Against Rivals": [
        "This subgroup compares the duty India pays on its 540 largest US exports with the rate 22 rival exporters pay "
        "on the same products — combined, against China and one by one — category by category, over the latest three "
        "months published.",
        "Duty is calculated duty divided by imports for consumption, the same formula for every country. Rank is "
        "India's place among all suppliers with data, lowest duty first; the lowest-duty chart counts products where "
        "India pays no more than the cheapest rival.",
        "India pays less than China in every category, but more than its rivals combined in several, including "
        "vehicles and aircraft, gems and jewellery, and food, drinks and tobacco.",
        "Across the 540 products India sits near the middle of the 23 suppliers, and rates across the field differ "
        "many times over, so where a product comes from now matters at the US border as much as what it is.",
        "A rival enters a product's comparison only if it shipped at least US$250,000 of it in the quarter, which keeps "
        "occasional consignments from setting the benchmark.",
    ],
    "Top 20 Products and Their Markets": [
        "This subgroup looks at India's 20 largest US exports — their 2025 sales, India's share of each US market and "
        "the duty India pays against its rivals — and then at the biggest US markets India barely supplies and the "
        "countries that sell America the same goods.",
        "Sales and market sizes are US$ billion in 2025; duty compares India with all rivals pooled, over the latest "
        "three months published. A share near 100% means India is already the main supplier; a small one means the "
        "market is mostly someone else's.",
        "Smartphones and generic medicines dominate the list, followed by diamonds, fuels, telecom gear, jewellery and "
        "shrimp. India's share runs from near-dominance in polished lab-grown diamonds to a few per cent in network gear.",
        "On duty, India pays more than its rivals on a number of its largest lines, including cut diamonds, vehicle "
        "parts and brakes, which gives US buyers a reason to look elsewhere.",
        "Mexico, China, Vietnam and Ireland sell America more of India's 540 products than India does; they, rather than "
        "the whole world, are the suppliers an American buyer weighs against an Indian one.",
    ],
    "Labour-Intensive Exports": [
        "This subgroup sorts India's US sales by how labour-intensive the Indian industry making each product is, "
        "using persons engaged per ₹1 crore of gross value added in the Annual Survey of Industries 2023-24, and "
        "compares the duty India pays in each band with its rivals.",
        "High labour intensity is 10 or more persons per ₹1 crore of value added, middle 6 to 10 and low under 6. A "
        "small number of products could not be matched to an industry and are shown as not classified. The measure "
        "describes the industry, not each exporting firm.",
        "The high band is led by diamonds, jewellery, shrimp, towels, bed linen and cotton garments. Leather and travel "
        "goods are the most labour-intensive category, and minerals and fuels the least.",
        "On the most job-rich products India pays about what its rivals pay, but those products carry far higher duties "
        "than the rest of India's sales, so US tariffs fall hardest on the goods that employ the most people in India.",
        "The category chart weights each product by India's sales, showing where in the export basket those employment "
        "stakes are concentrated.",
    ],
}
