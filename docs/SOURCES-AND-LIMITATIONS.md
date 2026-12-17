# Sources, cadence, and limitations

## Essential services and population

The dashboard includes World Bank annual national series for electricity access, basic drinking-water access, basic sanitation, clean cooking fuel access, fertility, crude birth and death rates, population, primary/secondary/tertiary enrollment, and other indicators. World Bank series are annual estimates and may be revised; they are not daily administrative counts. Clean cooking access is not a direct count of LPG connections or gas network coverage.

Some state comparisons use RBI publications, Jal Jeevan Mission reporting, and other cited portals. They are snapshots where the source publishes one comparable year, not annual histories, and their cards show the frequency **Static snapshot**. These are: state GST collections, PM-JAY cards, PM SVANidhi vendors, literacy, EV adoption, the Export Preparedness Index, ease of doing business, PMAY homes, JJM tap-water coverage, MUDRA loans, social-category literacy, religious demographics and the PM MUDRA social breakdown. National series that were hand-typed with smoothed or extrapolated future years have been removed: infant mortality, maternal mortality, TB incidence, NCD burden, health expenditure, state FDI, state debt-to-GSDP, and the Jan Dhan, PMAY, Jal Jeevan, Ayushman Bharat, SC/ST scholarship and SVANidhi scheme trends. Health indicators now come only from the official World Bank and RBI layers. A state metric is not described as complete coverage unless its generated dataset contains every expected State observation.

Additional annual World Bank series now cover agricultural employment (`SL.AGR.EMPL.ZS`), urban population growth (`SP.URB.GROW`), net energy imports (`EG.IMP.CONS.ZS`), lower-secondary completion (`SE.SEC.CMPT.LO.ZS`), government health spending per capita in current US dollars (`SH.XPD.GHED.PC.CD`), and safely managed drinking water (`SH.H2O.SMDW.ZS`). Their latest observation years differ. Net energy imports may be negative for a net exporter, and current-dollar health spending is not inflation-adjusted.

State-wise birth and death counts and a comparable annual state TFR series are not included. SRS and Civil Registration System publications have different reference periods, availability, and definitions. A state series must be assembled from published tables before it can be plotted; national annual fertility estimates are not a substitute for state observations.

## MoSPI official statistics (environment, agriculture, gender, education)

The Environment & Climate and Agriculture & Food groups, and several Social and Public Health charts, use MoSPI's eSankhyiki API. Its sources are:
- EnviStats India: IMD temperature and rainfall, ISFR forest cover, CPCB waste, disasters, energy, and crop, fertiliser, livestock and fish production;
- Women & Men in India: SRS life expectancy, maternal mortality and sex ratios;
- AISHE: higher-education enrolment;
- PLFS: labour-force participation and unemployment by sex.

Limitations:
- **Frequency.** Most of these are annual or survey-year compilations, not monthly feeds. A compendium may lag its underlying survey by one to two years.
- **Provisional years.** Years the source marks provisional `(P)` are named in each chart's note.
- **Hidden national totals.** ISFR forest tables file the national total under a State name; the layer detects and relabels it.
- **Units.** Oilseed and sugarcane production are reported in lakh tonnes even though the source label says million tonnes. The Uttarakhand solid-waste figure looks anomalous and is shown with a caveat.
- **Projections excluded.** SRS life-expectancy projections (2021-25 onward) are not plotted.
- **One-year waste funnel.** The solid-waste generation-to-treatment funnel has only one reporting year, so it is a snapshot, not a trend.

## Chart tools

The **Δ Change** view plots period-on-period change: percentage points for series already expressed in %, and relative % change otherwise. The **Trend line** is an ordinary least-squares fit over the visible range. It is descriptive only, not a forecast, and a low R² means the series is not well described by a straight line.

## Fuel prices and energy

The fuel-consumption series measures activity/volume, not retail prices. The Indian crude basket price is a distinct crude-price measure, not a petrol/diesel pump price. PPAC's retail selling price archive and oil-marketing-company pages did not yield a verified, openly downloadable daily retail-price table for automated collection. No daily Indian retail prices are estimated or copied from unofficial aggregators.

## Elections

See [Election data coverage](ELECTIONS.md) for ECI provisional status, the partial historical workbook archive, SSR/SIR gaps, U.S. Electoral College outcomes and FEC campaign-finance aggregates. FEC receipts and spending are not vote or turnout data.

The ECI archive currently supplies candidate-level workbook observations for selected State Assembly elections. It does not establish complete historic coverage, and unsupported PDF layouts remain absent. The dataset and explorer expose only parsed observations and their original report links.

## Tourism and World Heritage

International tourism arrival, departure, and receipt series use World Bank indicators (`ST.INT.ARVL`, `ST.INT.DPRT`, `ST.INT.RCPT.CD`). Coverage is annual and latest years differ; receipts are nominal current US dollars. These series do not describe domestic travel or visits to specific destinations.

UNESCO property counts are reconstructed from current World Heritage List pages and inscription dates, not from archived snapshots of the list. The result is a count of currently listed properties by inscription year, not visitor attendance or tourism revenue. State-wise tourism and monument-level annual visitation are not presented without a comparable source.

## India–Canada trade and the US import market

The **India–Canada Trade & CEPA** and **India in the US Market** groups use the data embedded in two PolityPolicy tools by Tushar Gupta: [How to Read CEPA](https://politypolicy.com/HowToReadCEPA) and [India in the US Market](https://politypolicy.com/IndiaInTheUSMarket). The tools draw on DGCI&S TRADESTAT, the RBI Handbook, Statistics Canada, UN Comtrade, the CBSA Customs Tariff, USGS, the World Nuclear Association, the IMF, the US Census Bureau International Trade API and MoSPI's Annual Survey of Industries. Every chart credits both the official publisher and PolityPolicy. The snapshot is refreshed only when the page changes; it is not a live feed.

- **Two ledgers.** India (DGCI&S) counts by financial year (April–March), values exports FOB and imports CIF, and credits imports to the country of consignment. Canada (Statistics Canada, via UN Comtrade) counts by calendar year, values imports FOB and credits them to the country of origin. The two totals never match. Each financial year is plotted against the calendar year it starts in, so it is an approximate pairing, not an exact one.
- **Origin against consignment.** Goods shipped through a third country are credited differently by each ledger. Canadian crude oil is the clearest case: US$1,981 million by origin in 2025, US$46 million by consignment, and none on Canada's own export record.
- **Duty in the US market.** Product duty is calculated duty ÷ imports for consumption (`CAL_DUT_MO / CON_VAL_MO`) for August–October 2026. The same formula applies to India and every rival. A rival is counted on a product only if it shipped at least US$250,000 of it in the quarter. Monthly duty divides calculated duty by general imports (`GEN_VAL_MO`), which include goods entering bonded warehouses, so it is not directly comparable with the quarterly product rates. Customs values exclude freight and insurance.
- **Product coverage.** The product, rival and labour charts use only the 540 largest products. Those carry US$93.4 billion, 90% of India's US$103.8 billion of 2025 sales. The other 3,533 product lines and the special codes (HS chapters 98–99) appear only in the coverage chart.
- **Labour intensity** is persons engaged per ₹1 crore of gross value added in the industry that makes the product (MoSPI ASI 2023-24, Statement 5A): High is 10 or more, Middle 6 to 10, Low under 6. It describes the industry, not the specific exporting firm.
- **Critical minerals.** Reserve ranks use USGS *Mineral Commodity Summaries 2026*; uranium uses known recoverable resources from the World Nuclear Association. Of the 34 minerals on Canada's 2024 critical minerals list, 21 have no published Canadian reserve figure, and they are shown as such rather than estimated.
- **Agreement terms.** The CEPA was concluded in December 2026 and is yet to be signed. The duty-gap charts show what goods paid in calendar 2025 under the tariffs then in force, not the agreed CEPA schedule.

## Interpreting frequency

Refresh schedules describe how often a pipeline checks a source, not how often the source publishes new observations. A three-hourly election-page check may return unchanged counts; annual estimates remain annual even if an API is queried daily.

Interpret each chart alongside its displayed source, unit, frequency, note, and observation period. Missing or inaccessible source values are not interpolated or represented as zero.

## Pie and doughnut charts

Pie/doughnut views are added only when categories form a documented whole or the chart explicitly labels a calculated residual/complement. Examples include the reported State GSDP shares, urban/rural population shares, net energy-import dependence, electoral-vote composition, and candidate-receipt or provisional-lead shares. Independent rates, survey answers to different questions, and unlike State indicators are not turned into pie slices. Hover tooltips report values and shares; clicking a slice or legend item toggles it and recalculates visible-category shares.
