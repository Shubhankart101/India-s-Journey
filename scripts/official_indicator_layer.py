"""Self-describing World Bank (official national statistics) indicators and composition pies.

Every series carries ``meta`` so the dashboard registers it without a hand-written definition.
"""
from __future__ import annotations

from typing import Callable

WB_URL = "https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json&per_page=100"

# key, World Bank code, title, subtitle, category, subgroup, color, suffix
LINE_INDICATORS = (
    ("wb_lending_rate", "FR.INR.LEND", "Bank Lending Interest Rate", "Average commercial-bank lending rate", "Economic", "Monetary Policy", "#58a6ff", "%"),
    ("wb_real_interest_rate", "FR.INR.RINR", "Real Interest Rate", "Lending rate adjusted for GDP-deflator inflation", "Economic", "Monetary Policy", "#bc8cff", "%"),
    ("wb_agriculture_growth", "NV.AGR.TOTL.KD.ZG", "Agriculture Value-Added Growth", "Real annual growth of agriculture, forestry and fishing", "Economic", "Production & Commodities", "#3fb950", "%"),
    ("wb_services_growth", "NV.SRV.TOTL.KD.ZG", "Services Value-Added Growth", "Real annual growth of services", "Economic", "Production & Commodities", "#58a6ff", "%"),
    ("wb_manufacturing_growth", "NV.IND.MANF.KD.ZG", "Manufacturing Value-Added Growth", "Real annual growth of manufacturing", "Industry Trends & Performance", "Manufacturing & Industrial Growth", "#ff9933", "%"),
    ("wb_high_tech_exports", "TX.VAL.TECH.MF.ZS", "High-Technology Exports", "High-tech share of manufactured exports", "Industry Trends & Performance", "Manufacturing & Industrial Growth", "#a371f7", "%"),
    ("wb_journal_articles", "IP.JRN.ARTC.SC", "Scientific & Technical Journal Articles", "Peer-reviewed articles published by India-based authors", "Economic", "Media & Publications", "#f778ba", " articles"),
    ("wb_resident_patents", "IP.PAT.RESD", "Resident Patent Applications", "Patent applications filed by Indian residents", "Economic", "Media & Publications", "#e3b341", " applications"),
    ("wb_secure_servers", "IT.NET.SECR.P6", "Secure Internet Servers", "Secure internet servers per million people", "Economic", "Media & Publications", "#79c0ff", " per million"),
    ("wb_atms_per_100k", "FB.ATM.TOTL.P5", "ATMs per 100,000 Adults", "Automated teller machine density", "Payments & Digital Banking", "Digital Financial Index", "#ff9933", " per 100k adults"),
    ("wb_bank_branches_per_100k", "FB.CBK.BRCH.P5", "Bank Branches per 100,000 Adults", "Commercial-bank branch density", "Payments & Digital Banking", "Digital Financial Index", "#3fb950", " per 100k adults"),
    ("wb_account_ownership", "FX.OWN.TOTL.ZS", "Account Ownership (Global Findex)", "Adults with an account at a financial institution or mobile-money provider", "Payments & Digital Banking", "Digital Financial Index", "#58a6ff", "%"),
    ("wb_rural_electricity_access", "EG.ELC.ACCS.RU.ZS", "Rural Electricity Access (All-India)", "Rural population with access to electricity", "State Performance & Regional Health", "State Infrastructure & Services", "#f6c344", "%"),
    ("wb_basic_sanitation", "SH.STA.BASS.ZS", "Basic Sanitation Coverage (All-India)", "Population using at least basic sanitation services", "State Performance & Regional Health", "State Infrastructure & Services", "#39c5bb", "%"),
    ("wb_rural_basic_water", "SH.H2O.BASW.RU.ZS", "Rural Basic Drinking Water (All-India)", "Rural population using at least basic drinking-water services", "State Performance & Regional Health", "State Infrastructure & Services", "#58a6ff", "%"),
    ("wb_infant_mortality", "SP.DYN.IMRT.IN", "Infant Mortality Rate", "Deaths before age one per 1,000 live births", "Public Health & Epidemiology", "Mortality & Lifespan Milestones", "#ff7b72", " per 1,000"),
    ("wb_neonatal_mortality", "SH.DYN.NMRT", "Neonatal Mortality Rate", "Deaths in the first 28 days per 1,000 live births", "Public Health & Epidemiology", "Mortality & Lifespan Milestones", "#f778ba", " per 1,000"),
    ("wb_maternal_mortality", "SH.STA.MMRT", "Maternal Mortality Ratio", "Modeled maternal deaths per 100,000 live births", "Public Health & Epidemiology", "Mortality & Lifespan Milestones", "#d2a8ff", " per 100k births"),
    ("wb_tb_incidence", "SH.TBS.INCD", "Tuberculosis Incidence", "New and relapse TB cases per 100,000 people", "Public Health & Epidemiology", "Disease Burden & Epidemiology", "#ffa657", " per 100k"),
    ("wb_hospital_beds", "SH.MED.BEDS.ZS", "Hospital Beds", "Hospital beds per 1,000 people", "Public Health & Epidemiology", "Health Infrastructure & Spending", "#79c0ff", " per 1,000"),
    ("wb_dpt_immunization", "SH.IMM.IDPT", "DPT Immunization", "Children aged 12-23 months immunized against DPT", "Public Health & Epidemiology", "Health Infrastructure & Spending", "#3fb950", "%"),
    ("wb_armed_forces_personnel", "MS.MIL.TOTL.P1", "Armed Forces Personnel", "Active-duty military personnel including paramilitary", "Defence & Strategic", "Strategic Stockpiles & Capabilities", "#ff7b72", " personnel"),
    ("wb_arms_imports_tiv", "MS.MIL.MPRT.KD", "Arms Imports (SIPRI TIV)", "Major conventional arms imports, SIPRI trend-indicator values", "Defence & Strategic", "Strategic Stockpiles & Capabilities", "#ffa657", " TIV"),
    ("wb_arms_exports_tiv", "MS.MIL.XPRT.KD", "Arms Exports (SIPRI TIV)", "Major conventional arms exports, SIPRI trend-indicator values", "Defence & Strategic", "Defence Exports & Production", "#3fb950", " TIV"),
    ("wb_tourism_expenditure", "ST.INT.XPND.CD", "Outbound Tourism Expenditure", "International tourism expenditure in current US dollars", "Tourism & Heritage", "International Visitor Trends", "#58a6ff", " USD"),
    ("wb_tourism_receipts_export_share", "ST.INT.RCPT.XP.ZS", "Tourism Receipts Share of Exports", "International tourism receipts as a share of total exports", "Tourism & Heritage", "International Visitor Trends", "#ff9933", "%"),
    ("wb_mineral_rents", "NY.GDP.MINR.RT.ZS", "Mineral Rents", "Mineral rents as a share of GDP", "Mining & Natural Resources", "Metallic Minerals & Ores", "#e3b341", "% GDP"),
    ("wb_fossil_fuel_share", "EG.USE.COMM.FO.ZS", "Fossil-Fuel Energy Consumption", "Fossil fuels as a share of total energy consumption", "Mining & Natural Resources", "Energy Minerals & Fuel", "#8b949e", "%"),
    ("wb_gini_index", "SI.POV.GINI", "Gini Index", "Consumption inequality (0 = perfect equality)", "Social", "Welfare", "#bc8cff", ""),
    ("wb_dependency_ratio", "SP.POP.DPND", "Age Dependency Ratio", "Dependants (under 15 and 65+) per 100 working-age people", "Social", "Demographics", "#79c0ff", ""),
    ("wb_poverty_extreme", "SI.POV.DDAY", "Extreme Poverty Headcount", "Population below the World Bank international extreme-poverty line (line value is revised by the Bank over time)", "Social", "Welfare", "#ff7b72", "%"),
    ("wb_poverty_lower_middle", "SI.POV.LMIC", "Lower-Middle-Income Poverty Headcount", "Population below the lower-middle-income-country poverty line", "Social", "Welfare", "#ffa657", "%"),
    ("wb_poverty_upper_middle", "SI.POV.UMIC", "Upper-Middle-Income Poverty Headcount", "Population below the upper-middle-income-country poverty line", "Social", "Welfare", "#e3b341", "%"),
    ("wb_female_labor_share", "SL.TLF.TOTL.FE.ZS", "Women's Share of the Labour Force", "Female labour force as a share of the total labour force", "Social", "Welfare", "#f778ba", "%"),
    ("wb_primary_completion", "SE.PRM.CMPT.ZS", "Primary Completion Rate", "Children completing the last year of primary school", "Social", "Welfare", "#3fb950", "%"),
    ("wb_net_migration", "SM.POP.NETM", "Net Migration", "Net migrants (immigrants minus emigrants) over five-year periods", "Social", "Demographics", "#79c0ff", " people"),
    ("wb_internet_users", "IT.NET.USER.ZS", "Internet Users", "Individuals using the internet as a share of the population", "Payments & Digital Banking", "Digital Financial Index", "#58a6ff", "%"),
    ("wb_ict_goods_exports", "TX.VAL.ICTG.ZS.UN", "ICT Goods Exports", "ICT goods as a share of total merchandise exports", "Industry Trends & Performance", "Manufacturing & Industrial Growth", "#bc8cff", "%"),
    ("wb_ict_goods_imports", "TM.VAL.ICTG.ZS.UN", "ICT Goods Imports", "ICT goods as a share of total merchandise imports", "Economic", "Trade & External", "#79c0ff", "%"),
    ("wb_military_gdp", "MS.MIL.XPND.GD.ZS", "Military Expenditure (% of GDP)", "Military spending as a share of GDP (SIPRI)", "Defence & Strategic", "Defence Budget & Modernization", "#ff7b72", "% GDP"),
    ("wb_military_govt", "MS.MIL.XPND.ZS", "Military Share of Government Expenditure", "Military spending as a share of general government expenditure (SIPRI)", "Defence & Strategic", "Defence Budget & Modernization", "#ffa657", "%"),
    ("wb_road_deaths", "SH.STA.TRAF.P5", "Road Traffic Death Rate", "Road-traffic deaths per 100,000 people (WHO)", "Crime & Security", "Violence & Crime", "#ff7b72", " per 100k"),
    ("wb_suicide_rate", "SH.STA.SUIC.P5", "Suicide Mortality Rate", "Suicide deaths per 100,000 people (WHO)", "Crime & Security", "Violence & Crime", "#d2a8ff", " per 100k"),
    ("wb_smoking", "SH.PRV.SMOK", "Smoking Prevalence", "Adults who smoke (WHO age-standardised)", "Public Health & Epidemiology", "Disease Burden & Epidemiology", "#8b949e", "%"),
    ("wb_malaria_incidence", "SH.MLR.INCD.P3", "Malaria Incidence", "Malaria cases per 1,000 people at risk", "Public Health & Epidemiology", "Disease Burden & Epidemiology", "#ffa657", " per 1,000"),
    ("wb_government_health_share", "SH.XPD.GHED.GE.ZS", "Health in Government Expenditure", "Domestic general government health expenditure as a share of total government spending", "Public Health & Epidemiology", "Health Infrastructure & Spending", "#3fb950", "%"),
    ("wb_renewable_final_energy", "EG.FEC.RNEW.ZS", "Renewables in Final Energy Consumption", "Renewable energy as a share of total final energy consumption", "Mining & Natural Resources", "Energy Minerals & Fuel", "#56d364", "%"),
    ("wb_protected_land", "ER.LND.PTLD.ZS", "Terrestrial Protected Areas", "Protected land as a share of total land area", "Mining & Natural Resources", "Non-Metallic & Industrial Minerals", "#3fb950", "%"),
    ("wb_total_resource_rents", "NY.GDP.TOTL.RT.ZS", "Total Natural Resource Rents", "Oil, gas, coal, mineral and forest rents as a share of GDP", "Mining & Natural Resources", "Metallic Minerals & Ores", "#ff9933", "% GDP"),
    ("wb_coal_rents", "NY.GDP.COAL.RT.ZS", "Coal Rents", "Coal rents (hard and soft coal) as a share of GDP", "Mining & Natural Resources", "Energy Minerals & Fuel", "#8b949e", "% GDP"),
    ("wb_oil_rents", "NY.GDP.PETR.RT.ZS", "Oil Rents", "Crude oil rents as a share of GDP", "Mining & Natural Resources", "Energy Minerals & Fuel", "#bc8cff", "% GDP"),
    ("wb_natural_gas_rents", "NY.GDP.NGAS.RT.ZS", "Natural Gas Rents", "Natural gas rents as a share of GDP", "Mining & Natural Resources", "Energy Minerals & Fuel", "#58a6ff", "% GDP"),
    ("wb_mineral_depletion", "NY.ADJ.DMIN.GN.ZS", "Mineral Depletion", "Value of mineral stocks extracted, as a share of GNI", "Mining & Natural Resources", "Metallic Minerals & Ores", "#d29922", "% GNI"),
    ("wb_energy_depletion", "NY.ADJ.DNGY.GN.ZS", "Energy Depletion", "Value of coal, oil and gas stocks extracted, as a share of GNI", "Mining & Natural Resources", "Energy Minerals & Fuel", "#ff7b72", "% GNI"),
    ("wb_ores_metals_exports", "TX.VAL.MMTL.ZS.UN", "Ores & Metals Exports", "Ores and metals as a share of merchandise exports", "Mining & Natural Resources", "Mineral Exports & Trade", "#e3b341", "%"),
    ("wb_ores_metals_imports", "TM.VAL.MMTL.ZS.UN", "Ores & Metals Imports", "Ores and metals as a share of merchandise imports", "Mining & Natural Resources", "Mineral Exports & Trade", "#ffa657", "%"),
    ("wb_fuel_exports", "TX.VAL.FUEL.ZS.UN", "Fuel Exports", "Fuels as a share of merchandise exports", "Mining & Natural Resources", "Mineral Exports & Trade", "#3fb950", "%"),
    ("wb_fuel_imports", "TM.VAL.FUEL.ZS.UN", "Fuel Imports", "Fuels as a share of merchandise imports", "Mining & Natural Resources", "Mineral Exports & Trade", "#ff7b72", "%"),
)

ENV, AGRI, SOCIAL, HEALTH = "Environment & Climate", "Agriculture & Food", "Social", "Public Health & Epidemiology"
ECON, IND, MINE = "Economic", "Industry Trends & Performance", "Mining & Natural Resources"
DIGI, TOUR = "Payments & Digital Banking", "Tourism & Heritage"

# Second wave of World Bank series (each code verified to return 8+ India observations).
# key, World Bank code, title, subtitle, category, subgroup, color, suffix
WAVE_TWO_INDICATORS = (
    # Economy, trade and public finance
    ("wb_gdp_per_capita_ppp", "NY.GDP.PCAP.PP.KD", "GDP per Capita (PPP)", "GDP per person in constant 2021 international dollars", ECON, "Macroeconomics", "#ff9933", " intl $"),
    ("wb_exports_gdp", "NE.EXP.GNFS.ZS", "Exports of Goods & Services", "Exports as a share of GDP", ECON, "Trade & External", "#3fb950", "% GDP"),
    ("wb_imports_gdp", "NE.IMP.GNFS.ZS", "Imports of Goods & Services", "Imports as a share of GDP", ECON, "Trade & External", "#ff7b72", "% GDP"),
    ("wb_merchandise_trade_gdp", "TG.VAL.TOTL.GD.ZS", "Merchandise Trade Openness", "Merchandise exports plus imports as a share of GDP", ECON, "Trade & External", "#58a6ff", "% GDP"),
    ("wb_merchandise_imports_usd", "TM.VAL.MRCH.CD.WT", "Merchandise Imports", "Merchandise imports in current US dollars", ECON, "Trade & External", "#ffa657", " USD"),
    ("wb_current_account_usd", "BN.CAB.XOKA.CD", "Current Account Balance", "Balance-of-payments current account in current US dollars", ECON, "Trade & External", "#bc8cff", " USD"),
    ("wb_exports_bop_usd", "BX.GSR.GNFS.CD", "Exports of Goods & Services (BoP)", "Balance-of-payments exports in current US dollars", ECON, "Trade & External", "#3fb950", " USD"),
    ("wb_imports_bop_usd", "BM.GSR.GNFS.CD", "Imports of Goods & Services (BoP)", "Balance-of-payments imports in current US dollars", ECON, "Trade & External", "#ff7b72", " USD"),
    ("wb_remittances_gdp", "BX.TRF.PWKR.DT.GD.ZS", "Remittances Received", "Personal remittances received as a share of GDP", ECON, "Trade & External", "#79c0ff", "% GDP"),
    ("wb_tariff_rate", "TM.TAX.MRCH.SM.AR.ZS", "Applied Tariff Rate", "Simple mean applied tariff on all products", ECON, "Trade & External", "#e3b341", "%"),
    ("wb_export_value_index", "TX.VAL.MRCH.XD.WD", "Export Value Index", "Index of export value, 2015 = 100", ECON, "Trade & External", "#a371f7", ""),
    ("wb_market_cap_usd", "CM.MKT.LCAP.CD", "Stock Market Capitalisation", "Listed domestic companies, current US dollars", ECON, "Macroeconomics", "#58a6ff", " USD"),
    ("wb_industry_share_gdp", "NV.IND.TOTL.ZS", "Industry Share of GDP", "Industry including construction, value added as a share of GDP", ECON, "Production & Commodities", "#ff9933", "% GDP"),
    ("wb_services_share_gdp", "NV.SRV.TOTL.ZS", "Services Share of GDP", "Services value added as a share of GDP", ECON, "Production & Commodities", "#58a6ff", "% GDP"),
    ("wb_industry_growth", "NV.IND.TOTL.KD.ZG", "Industry Value-Added Growth", "Real annual growth of industry including construction", IND, "Manufacturing & Industrial Growth", "#ff9933", "%"),
    ("wb_central_govt_debt", "GC.DOD.TOTL.GD.ZS", "Central Government Debt", "Total central government debt as a share of GDP", ECON, "Fiscal & Union Budget", "#ff7b72", "% GDP"),
    ("wb_govt_expense_gdp", "GC.XPN.TOTL.GD.ZS", "Central Government Expense", "Central government expense as a share of GDP", ECON, "Fiscal & Union Budget", "#ffa657", "% GDP"),
    ("wb_net_lending_gdp", "GC.NLD.TOTL.GD.ZS", "Central Government Net Lending / Borrowing", "Fiscal balance as a share of GDP (negative is a deficit)", ECON, "Fiscal & Union Budget", "#bc8cff", "% GDP"),
    ("wb_bank_claims_on_govt", "FS.AST.CGOV.GD.ZS", "Bank Claims on Central Government", "Banking-system claims on government as a share of GDP", ECON, "Fiscal & Union Budget", "#79c0ff", "% GDP"),
    # Energy and resources
    ("wb_energy_use_per_capita", "EG.USE.PCAP.KG.OE", "Energy Use per Person", "Kilograms of oil equivalent per capita", MINE, "Energy Minerals & Fuel", "#ff9933", " kg oe"),
    ("wb_electricity_use_per_capita", "EG.USE.ELEC.KH.PC", "Electric Power Consumption per Person", "Kilowatt-hours per capita", MINE, "Energy Minerals & Fuel", "#f6c344", " kWh"),
    ("wb_energy_intensity", "EG.EGY.PRIM.PP.KD", "Energy Intensity of the Economy", "Primary energy per unit of PPP GDP (MJ per 2021 PPP dollar)", MINE, "Energy Minerals & Fuel", "#8b949e", " MJ/$"),
    ("wb_grid_losses", "EG.ELC.LOSS.ZS", "Transmission & Distribution Losses", "Electric power losses as a share of output", MINE, "Energy Minerals & Fuel", "#ff7b72", "%"),
    ("wb_renewable_electricity", "EG.ELC.RNEW.ZS", "Renewable Electricity Output", "Renewables as a share of total electricity output", MINE, "Energy Minerals & Fuel", "#56d364", "%"),
    # Environment and agriculture
    ("wb_forest_area_km2", "AG.LND.FRST.K2", "Forest Area", "Forest area in square kilometres", ENV, "Forests & Land", "#3fb950", " sq km"),
    ("wb_forest_area_share", "AG.LND.FRST.ZS", "Forest Cover Share", "Forest area as a share of land area", ENV, "Forests & Land", "#2ea043", "%"),
    ("wb_marine_protected", "ER.MRN.PTMR.ZS", "Marine Protected Areas", "Protected share of territorial waters", ENV, "Forests & Land", "#58a6ff", "%"),
    ("wb_fisheries_total", "ER.FSH.PROD.MT", "Total Fisheries Production", "Capture plus aquaculture, metric tons", AGRI, "Crop Production", "#39c5bb", " t"),
    ("wb_fisheries_capture", "ER.FSH.CAPT.MT", "Capture Fisheries", "Wild-catch production, metric tons", AGRI, "Crop Production", "#58a6ff", " t"),
    ("wb_aquaculture", "ER.FSH.AQUA.MT", "Aquaculture Production", "Farmed fish output, metric tons", AGRI, "Crop Production", "#79c0ff", " t"),
    ("wb_livestock_index", "AG.PRD.LVSK.XD", "Livestock Production Index", "Index of livestock output, 2014-2016 = 100", AGRI, "Crop Production", "#ffa657", ""),
    ("wb_permanent_cropland", "AG.LND.CROP.ZS", "Permanent Cropland", "Permanent crops as a share of land area", AGRI, "Farm Inputs", "#e3b341", "%"),
    # People, health and demography
    ("wb_population_growth", "SP.POP.GROW", "Population Growth", "Annual population growth", SOCIAL, "Demographics", "#79c0ff", "%"),
    ("wb_fertility_rate", "SP.DYN.TFRT.IN", "Total Fertility Rate", "Births per woman", SOCIAL, "Demographics", "#f778ba", " births"),
    ("wb_rural_population", "SP.RUR.TOTL", "Rural Population", "People living in rural areas", SOCIAL, "Demographics", "#3fb950", " people"),
    ("wb_dependency_young", "SP.POP.DPND.YG", "Young-Age Dependency Ratio", "People under 15 per 100 working-age people", SOCIAL, "Demographics", "#58a6ff", ""),
    ("wb_dependency_old", "SP.POP.DPND.OL", "Old-Age Dependency Ratio", "People 65+ per 100 working-age people", SOCIAL, "Demographics", "#bc8cff", ""),
    ("wb_migrant_stock", "SM.POP.TOTL.ZS", "International Migrant Stock", "Foreign-born people as a share of the population", SOCIAL, "Demographics", "#ffa657", "%"),
    ("wb_life_expectancy_male", "SP.DYN.LE00.MA.IN", "Life Expectancy (Male)", "Years of life expected at birth", HEALTH, "Mortality & Lifespan Milestones", "#58a6ff", " years"),
    ("wb_adult_mortality_female", "SP.DYN.AMRT.FE", "Adult Mortality (Female)", "Deaths per 1,000 women aged 15-60", HEALTH, "Mortality & Lifespan Milestones", "#f778ba", " per 1,000"),
    ("wb_adult_mortality_male", "SP.DYN.AMRT.MA", "Adult Mortality (Male)", "Deaths per 1,000 men aged 15-60", HEALTH, "Mortality & Lifespan Milestones", "#79c0ff", " per 1,000"),
    ("wb_under5_mortality", "SH.DYN.MORT", "Under-5 Mortality Rate", "Deaths before age five per 1,000 live births", HEALTH, "Mortality & Lifespan Milestones", "#ff7b72", " per 1,000"),
    ("wb_under5_mortality_female", "SH.DYN.MORT.FE", "Under-5 Mortality Rate (Girls)", "Girls' deaths before age five per 1,000 live births", HEALTH, "Mortality & Lifespan Milestones", "#f778ba", " per 1,000"),
    ("wb_neonatal_deaths", "SH.DTH.NMRT", "Neonatal Deaths", "Number of deaths in the first 28 days", HEALTH, "Mortality & Lifespan Milestones", "#d2a8ff", " deaths"),
    ("wb_maternal_mortality_national", "SH.STA.MMRT.NE", "Maternal Mortality (National Estimate)", "Official national estimate per 100,000 live births", HEALTH, "Mortality & Lifespan Milestones", "#bc8cff", " per 100k births"),
    ("wb_physicians", "SH.MED.PHYS.ZS", "Physicians", "Doctors per 1,000 people", HEALTH, "Health Infrastructure & Spending", "#79c0ff", " per 1,000"),
    ("wb_health_spend_gdp", "SH.XPD.CHEX.GD.ZS", "Current Health Expenditure", "Health spending as a share of GDP", HEALTH, "Health Infrastructure & Spending", "#3fb950", "% GDP"),
    ("wb_health_spend_per_capita", "SH.XPD.CHEX.PC.CD", "Health Spending per Person", "Current health expenditure per capita, US dollars", HEALTH, "Health Infrastructure & Spending", "#58a6ff", " USD"),
    ("wb_govt_health_gdp", "SH.XPD.GHED.GD.ZS", "Government Health Expenditure", "Domestic general government health spending as a share of GDP", HEALTH, "Health Infrastructure & Spending", "#56d364", "% GDP"),
    ("wb_skilled_birth_attendance", "SH.STA.BRTC.ZS", "Births Attended by Skilled Staff", "Share of births attended by skilled health personnel", HEALTH, "Health Infrastructure & Spending", "#3fb950", "%"),
    ("wb_handwashing", "SH.STA.HYGN.ZS", "Basic Handwashing Facilities", "Population with soap and water at home", HEALTH, "Disease Burden & Epidemiology", "#39c5bb", "%"),
    ("wb_tobacco_female", "SH.PRV.SMOK.FE", "Tobacco Use (Women)", "Current tobacco use among adult women", HEALTH, "Disease Burden & Epidemiology", "#f778ba", "%"),
    ("wb_tobacco_male", "SH.PRV.SMOK.MA", "Tobacco Use (Men)", "Current tobacco use among adult men", HEALTH, "Disease Burden & Epidemiology", "#79c0ff", "%"),
    ("wb_alcohol_per_capita", "SH.ALC.PCAP.LI", "Alcohol Consumption", "Litres of pure alcohol per adult per year", HEALTH, "Disease Burden & Epidemiology", "#e3b341", " litres"),
    ("wb_contraceptive_any", "SP.DYN.CONU.ZS", "Contraceptive Prevalence (Any Method)", "Married women aged 15-49", SOCIAL, "Gender & Population", "#bc8cff", "%"),
    ("wb_contraceptive_modern", "SP.DYN.CONM.ZS", "Contraceptive Prevalence (Modern Methods)", "Married women aged 15-49", SOCIAL, "Gender & Population", "#d2a8ff", "%"),
    # Education
    ("wb_education_spend_gdp", "SE.XPD.TOTL.GD.ZS", "Government Education Spending", "Share of GDP", SOCIAL, "Higher Education", "#58a6ff", "% GDP"),
    ("wb_education_spend_govt", "SE.XPD.TOTL.GB.ZS", "Education in Government Spending", "Share of total government expenditure", SOCIAL, "Higher Education", "#3fb950", "%"),
    ("wb_primary_enrolment", "SE.PRM.ENRR", "Primary Enrolment (Gross)", "Gross enrolment ratio, primary school", SOCIAL, "Higher Education", "#3fb950", "%"),
    ("wb_secondary_enrolment", "SE.SEC.ENRR", "Secondary Enrolment (Gross)", "Gross enrolment ratio, secondary school", SOCIAL, "Higher Education", "#58a6ff", "%"),
    ("wb_adult_literacy", "SE.ADT.LITR.ZS", "Adult Literacy", "Share of people aged 15 and over who can read and write", SOCIAL, "Higher Education", "#ff9933", "%"),
    ("wb_youth_literacy", "SE.ADT.1524.LT.ZS", "Youth Literacy", "Share of people aged 15-24 who can read and write", SOCIAL, "Higher Education", "#e3b341", "%"),
    ("wb_adult_literacy_female", "SE.ADT.LITR.FE.ZS", "Adult Literacy (Women)", "Female literacy, ages 15 and over", SOCIAL, "Higher Education", "#f778ba", "%"),
    ("wb_out_of_school_primary", "SE.PRM.UNER", "Children Out of School", "Primary-school-age children not enrolled", SOCIAL, "Higher Education", "#ff7b72", " children"),
    ("wb_lower_secondary_completion", "SE.SEC.CMPT.LO.ZS", "Lower-Secondary Completion", "Completion rate of the relevant age group", SOCIAL, "Higher Education", "#39c5bb", "%"),
    ("wb_school_gender_parity", "SE.ENR.PRSC.FM.ZS", "School Enrolment Gender Parity", "Gender parity index, primary and secondary gross enrolment", SOCIAL, "Gender & Population", "#bc8cff", ""),
    ("wb_pupil_teacher_secondary", "SE.SEC.ENRL.TC.ZS", "Pupil-Teacher Ratio (Secondary)", "Pupils per teacher", SOCIAL, "Higher Education", "#79c0ff", ""),
    # Jobs, poverty and inequality
    ("wb_labour_participation", "SL.TLF.CACT.ZS", "Labour Force Participation", "Share of population aged 15+ (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#58a6ff", "%"),
    ("wb_labour_participation_female", "SL.TLF.CACT.FE.ZS", "Labour Force Participation (Women)", "Share of women aged 15+ (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#f778ba", "%"),
    ("wb_labour_participation_male", "SL.TLF.CACT.MA.ZS", "Labour Force Participation (Men)", "Share of men aged 15+ (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#79c0ff", "%"),
    ("wb_unemployment_female", "SL.UEM.TOTL.FE.ZS", "Unemployment (Women)", "Share of the female labour force (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#f778ba", "%"),
    ("wb_unemployment_male", "SL.UEM.TOTL.MA.ZS", "Unemployment (Men)", "Share of the male labour force (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#79c0ff", "%"),
    ("wb_vulnerable_employment", "SL.EMP.VULN.ZS", "Vulnerable Employment", "Own-account and family workers as a share of employment", SOCIAL, "Employment & Poverty", "#ff7b72", "%"),
    ("wb_family_workers", "SL.FAM.WORK.ZS", "Contributing Family Workers", "Share of total employment (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#ffa657", "%"),
    ("wb_employment_ratio", "SL.EMP.TOTL.SP.ZS", "Employment-to-Population Ratio", "Employed share of people aged 15+ (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#3fb950", "%"),
    ("wb_youth_employment_ratio", "SL.EMP.1524.SP.ZS", "Youth Employment-to-Population Ratio", "Employed share of people aged 15-24 (modelled ILO estimate)", SOCIAL, "Employment & Poverty", "#e3b341", "%"),
    ("wb_labour_force_total", "SL.TLF.TOTL.IN", "Total Labour Force", "People employed or seeking work", SOCIAL, "Employment & Poverty", "#58a6ff", " people"),
    ("wb_poverty_gap", "SI.POV.GAPS", "Poverty Gap", "Average shortfall below the $3.00-a-day (2021 PPP) line", SOCIAL, "Welfare", "#ff7b72", "%"),
    ("wb_income_share_top10", "SI.DST.10TH.10", "Income Share of the Richest 10%", "Share of national income or consumption", SOCIAL, "Welfare", "#bc8cff", "%"),
    ("wb_income_share_bottom10", "SI.DST.FRST.10", "Income Share of the Poorest 10%", "Share of national income or consumption", SOCIAL, "Welfare", "#3fb950", "%"),
    # Digital and connectivity
    ("wb_mobile_subscriptions", "IT.CEL.SETS", "Mobile Cellular Subscriptions", "Total mobile subscriptions", DIGI, "Digital Financial Index", "#58a6ff", " subscriptions"),
    ("wb_fixed_broadband", "IT.NET.BBND", "Fixed Broadband Subscriptions", "Total fixed broadband subscriptions", DIGI, "Digital Financial Index", "#3fb950", " subscriptions"),
    ("wb_fixed_telephone", "IT.MLT.MAIN.P2", "Fixed Telephone Lines", "Fixed telephone subscriptions per 100 people", DIGI, "Digital Financial Index", "#8b949e", " per 100"),
    ("wb_secure_servers_total", "IT.NET.SECR", "Secure Internet Servers (Total)", "Count of secure internet servers", DIGI, "Digital Financial Index", "#79c0ff", " servers"),
    # Governance
    ("wb_cpia_transparency", "IQ.CPA.TRAN.XQ", "CPIA Transparency & Corruption Rating", "World Bank CPIA rating, 1 (low) to 6 (high); series ended 2013", SOCIAL, "Welfare", "#bc8cff", ""),
    ("wb_cpia_property_rights", "IQ.CPA.PROP.XQ", "CPIA Property Rights & Rule-Based Governance", "World Bank CPIA rating, 1 (low) to 6 (high); series ended 2013", SOCIAL, "Welfare", "#58a6ff", ""),
)

# Indicators that carry a plain-language explainer: (what it shows, how to read it, why it matters).
EXPLAINED_INDICATORS = (
    ("wb_co2_per_capita", "EN.GHG.CO2.PC.CE.AR5", "CO2 Emissions per Person", "Tonnes of CO2 per capita, excluding land use", ENV, "Climate & Weather", "#ff7b72", " t per person", (
        "Carbon dioxide released per Indian each year from fossil fuels, cement and industry.",
        "A rising line means emissions are growing faster than population. India's figure is about a third of the world average and a sixth of the US level.",
        "Per-person emissions frame India's climate-equity argument: total emissions are large, but each citizen's footprint is small.")),
    ("wb_total_ghg", "EN.GHG.ALL.MT.CE.AR5", "Total Greenhouse Gas Emissions", "Million tonnes of CO2-equivalent, excluding land use", ENV, "Climate & Weather", "#ff9933", " Mt CO2e", (
        "All greenhouse gases India emits each year (CO2, methane, nitrous oxide and F-gases), converted to CO2-equivalent.",
        "The slope shows how fast emissions are growing; compare it with GDP growth to judge whether the economy is decarbonising.",
        "India is now the world's third-largest emitter in total, which makes its 2070 net-zero pathway globally significant.")),
    ("wb_protected_areas", "ER.PTD.TOTL.ZS", "Protected Areas", "Terrestrial and marine protected areas, % of territory", ENV, "Forests & Land", "#3fb950", "%", (
        "The share of India's land and territorial waters inside national parks, sanctuaries and other protected areas.",
        "Higher is more protected; the global 30x30 target asks countries to protect 30% by 2030.",
        "Protected areas safeguard tigers, elephants and watersheds, but expanding them must be balanced against forest-dwellers' rights.")),
    ("wb_freshwater_per_capita", "ER.H2O.INTR.PC", "Renewable Freshwater per Person", "Cubic metres of internal renewable water per person", ENV, "Forests & Land", "#58a6ff", " m3 per person", (
        "How much renewable freshwater (rivers and groundwater recharge) India has per person.",
        "The total resource is roughly fixed, so the line falls as population grows. Below 1,700 m3 a country is 'water-stressed'; below 1,000 it is 'water-scarce'.",
        "Falling water per person explains groundwater depletion, inter-State river disputes and the push for micro-irrigation and Jal Jeevan Mission.")),
    ("wb_population_density", "EN.POP.DNST", "Population Density", "People per square kilometre of land", ENV, "Forests & Land", "#bc8cff", " per sq km", (
        "The average number of people living on each square kilometre of India's land.",
        "A steadily rising line; India is one of the most densely populated large countries.",
        "Density raises pressure on land, forests, water and cities, and shapes disaster exposure.")),
    ("wb_fertiliser_per_ha", "AG.CON.FERT.ZS", "Fertiliser Use per Hectare", "Kg of N+P+K nutrients per hectare of arable land", AGRI, "Farm Inputs", "#58a6ff", " kg/ha", (
        "How intensively Indian farmland is fertilised: kilograms of nitrogen, phosphate and potash applied per hectare.",
        "A rising line means more intensive farming. Compare it with cereal yields to see whether extra fertiliser still raises output.",
        "Heavy, unbalanced fertiliser use raises the subsidy bill and degrades soil and groundwater, which is why soil-health cards and nano-urea are being promoted.")),
    ("wb_irrigated_land", "AG.LND.IRIG.AG.ZS", "Irrigated Agricultural Land", "Share of agricultural land that is irrigated, %", AGRI, "Farm Inputs", "#39c5bb", "%", (
        "The share of India's agricultural land that receives irrigation rather than depending only on rain.",
        "Higher means farming is better protected from monsoon failures.",
        "Irrigation is the biggest buffer against drought; PM Krishi Sinchayee Yojana aims to extend it to every farm.")),
    ("wb_arable_land_per_capita", "AG.LND.ARBL.HA.PC", "Arable Land per Person", "Hectares of arable land per person", AGRI, "Farm Inputs", "#f6c344", " ha per person", (
        "How much cropland India has for each person.",
        "The line falls as population grows on a fixed land base; fragmentation means the average farm holding is now about one hectare.",
        "Shrinking land per person makes productivity growth, not area expansion, the only route to feeding more people.")),
    ("wb_food_production_index", "AG.PRD.FOOD.XD", "Food Production Index", "Index of food output, 2014-2016 = 100", AGRI, "Crop Production", "#3fb950", "", (
        "A volume index of all food crops and livestock produced in India, set to 100 for 2014-2016.",
        "A value of 120 means 20% more food than the 2014-16 average. Steady growth with few dips shows resilient farm output.",
        "It summarises whether food supply is keeping pace with population and demand.")),
    ("wb_undernourishment", "SN.ITK.DEFC.ZS", "Prevalence of Undernourishment", "Share of population below minimum calorie needs, %", HEALTH, "Nutrition & Food Security", "#ff7b72", "%", (
        "The FAO estimate of the share of Indians whose usual food intake does not meet minimum energy needs.",
        "Lower is better. It is a three-year average, so it moves slowly.",
        "Hunger is SDG 2 and the target of the National Food Security Act and PM Garib Kalyan Anna Yojana; this is also an input to the Global Hunger Index.")),
    ("wb_child_stunting", "SH.STA.STNT.ZS", "Child Stunting (modelled)", "Children under 5 too short for their age, %", HEALTH, "Nutrition & Food Security", "#f778ba", "%", (
        "The share of children under five who are too short for their age, a sign of chronic undernutrition.",
        "Lower is better; the trend comes from UNICEF/WHO/World Bank modelled estimates that smooth survey years (NFHS).",
        "Stunting harms brain development and lifetime earnings and is the main target of POSHAN Abhiyaan.")),
    ("wb_measles_immunisation", "SH.IMM.MEAS", "Measles Immunisation", "Children aged 12-23 months vaccinated, %", HEALTH, "Disease Burden & Epidemiology", "#3fb950", "%", (
        "The share of young children who have received the measles vaccine.",
        "Higher is better; at least 95% is needed to stop measles outbreaks. Dips show disruptions such as COVID-19.",
        "Measles coverage is a bellwether for the whole routine-immunisation system under Mission Indradhanush.")),
    ("wb_youth_unemployment", "SL.UEM.1524.ZS", "Youth Unemployment (ILO estimate)", "Unemployed as % of labour force aged 15-24", SOCIAL, "Employment & Poverty", "#f778ba", "%", (
        "The ILO-modelled unemployment rate for young people aged 15-24, comparable across countries.",
        "Read it with the PLFS youth chart: the methods differ, but both show youth unemployment far above the overall rate.",
        "It shows how well the economy absorbs new entrants into the workforce each year.")),
    ("wb_women_in_parliament", "SG.GEN.PARL.ZS", "Women in Parliament", "Share of Lok Sabha seats held by women, %", SOCIAL, "Gender & Population", "#bc8cff", "%", (
        "The share of seats in the lower house of Parliament held by women.",
        "Steps in the line follow general elections. The Women's Reservation Act (2023) will reserve one-third of seats once it takes effect.",
        "Representation shapes which issues reach the legislative agenda.")),
    ("wb_rnd_spending", "GB.XPD.RSDV.GD.ZS", "Research & Development Spending", "Gross domestic spending on R&D, % of GDP", SOCIAL, "Higher Education", "#58a6ff", "% of GDP", (
        "Total spending on research and development by government, business and universities as a share of GDP.",
        "India's figure stays near 0.7%, against about 2.5% in China and over 3% in the US and South Korea.",
        "R&D drives innovation and productivity; the Anusandhan National Research Foundation is meant to lift private research spending.")),
    ("wb_researchers", "SP.POP.SCIE.RD.P6", "Researchers per Million People", "Full-time researchers in R&D per million population", SOCIAL, "Higher Education", "#bc8cff", " per million", (
        "The number of people working full-time in research per million population.",
        "Higher means a larger research workforce; India's figure is low by international standards.",
        "A country's research base decides its ability to innovate in fields from vaccines to semiconductors.")),
    ("wb_ict_service_exports", "BX.GSR.CCIS.ZS", "ICT Service Exports", "Computer, communications and other services, % of service exports", "Economic", "Trade & External", "#58a6ff", "%", (
        "The share of India's service exports that come from IT, software, communications and related business services.",
        "A high, rising share shows how central the IT and global-capability-centre industry is to India's exports.",
        "Services exports pay for much of India's merchandise trade deficit, making this sector a pillar of external stability.")),
)


# key, title, subtitle, category, subgroup, unit, parts[(label, code)], residual label or None
COMPOSITIONS = (
    ("wb_exports_composition", "Merchandise Exports by Product Group", "Share of merchandise exports", "Economic", "Trade & External", "%",
     (("Manufactures", "TX.VAL.MANF.ZS.UN"), ("Fuels", "TX.VAL.FUEL.ZS.UN"), ("Food", "TX.VAL.FOOD.ZS.UN"),
      ("Agricultural raw materials", "TX.VAL.AGRI.ZS.UN"), ("Ores & metals", "TX.VAL.MMTL.ZS.UN")), "Other / unclassified"),
    ("wb_imports_composition", "Merchandise Imports by Product Group", "Share of merchandise imports", "Economic", "Trade & External", "%",
     (("Manufactures", "TM.VAL.MANF.ZS.UN"), ("Fuels", "TM.VAL.FUEL.ZS.UN"), ("Food", "TM.VAL.FOOD.ZS.UN"),
      ("Agricultural raw materials", "TM.VAL.AGRI.ZS.UN"), ("Ores & metals", "TM.VAL.MMTL.ZS.UN")), "Other / unclassified"),
    ("wb_tax_revenue_mix", "Central Government Revenue Mix", "Share of central government revenue", "Economic", "Fiscal & Union Budget", "%",
     (("Taxes on income & profits", "GC.TAX.YPKG.RV.ZS"), ("Taxes on goods & services", "GC.TAX.GSRV.RV.ZS"),
      ("Taxes on international trade", "GC.TAX.INTT.RV.ZS"), ("Other taxes", "GC.TAX.OTHR.RV.ZS")), "Non-tax revenue & grants"),
    ("wb_employment_by_sector", "Employment by Sector", "Share of total employment", "Industry Trends & Performance", "Production & Commodities", "%",
     (("Agriculture", "SL.AGR.EMPL.ZS"), ("Industry", "SL.IND.EMPL.ZS"), ("Services", "SL.SRV.EMPL.ZS")), None),
    ("wb_population_age_structure", "Population by Age Group", "Share of total population", "Social", "Demographics", "%",
     (("Ages 0-14", "SP.POP.0014.TO.ZS"), ("Ages 15-64", "SP.POP.1564.TO.ZS"), ("Ages 65+", "SP.POP.65UP.TO.ZS")), None),
    ("wb_urban_rural_population", "Urban vs Rural Population", "Share of total population", "Social", "Demographics", "%",
     (("Urban", "SP.URB.TOTL.IN.ZS"), ("Rural", "SP.RUR.TOTL.ZS")), None),
    ("wb_employment_status", "Wage Workers vs Self-Employed", "Share of total employment", "Social", "Welfare", "%",
     (("Wage & salaried workers", "SL.EMP.WORK.ZS"), ("Self-employed", "SL.EMP.SELF.ZS")), None),
    ("wb_income_quintile_shares", "Consumption Share by Quintile", "Share of consumption held by each fifth of the population", "Social", "Welfare", "%",
     (("Poorest 20%", "SI.DST.FRST.20"), ("Second 20%", "SI.DST.02ND.20"), ("Middle 20%", "SI.DST.03RD.20"),
      ("Fourth 20%", "SI.DST.04TH.20"), ("Richest 20%", "SI.DST.05TH.20")), None),
    ("wb_health_financing_mix", "Who Pays for Health Care", "Share of current health expenditure", "Public Health & Epidemiology", "Health Infrastructure & Spending", "%",
     (("Government", "SH.XPD.GHED.CH.ZS"), ("Private (incl. out-of-pocket)", "SH.XPD.PVTD.CH.ZS"), ("External aid", "SH.XPD.EHEX.CH.ZS")), "Unallocated"),
    ("wb_electricity_generation_mix", "Electricity Generation by Source", "Share of electricity production", "Mining & Natural Resources", "Energy Minerals & Fuel", "%",
     (("Coal", "EG.ELC.COAL.ZS"), ("Hydro", "EG.ELC.HYRO.ZS"), ("Natural gas", "EG.ELC.NGAS.ZS"), ("Nuclear", "EG.ELC.NUCL.ZS"),
      ("Oil", "EG.ELC.PETR.ZS"), ("Renewables excl. hydro", "EG.ELC.RNWX.ZS")), "Other sources"),
    ("wb_natural_resource_rents_mix", "Natural Resource Rents by Type", "Composition of total natural-resource rents (each part in % of GDP)", "Mining & Natural Resources", "Metallic Minerals & Ores", "% GDP",
     (("Coal", "NY.GDP.COAL.RT.ZS"), ("Minerals", "NY.GDP.MINR.RT.ZS"), ("Natural gas", "NY.GDP.NGAS.RT.ZS"),
      ("Oil", "NY.GDP.PETR.RT.ZS"), ("Forests", "NY.GDP.FRST.RT.ZS")), None),
    ("wb_land_use_mix", "Land Use", "Share of land area", "Mining & Natural Resources", "Non-Metallic & Industrial Minerals", "%",
     (("Agricultural land", "AG.LND.AGRI.ZS"), ("Forest", "AG.LND.FRST.ZS")), "Other land"),
    ("wb_tourism_receipts_mix", "Tourism Receipts by Type", "International tourism receipts, current US dollars", "Tourism & Heritage", "International Visitor Trends", " USD",
     (("Travel items", "ST.INT.TVLR.CD"), ("Passenger transport", "ST.INT.TRNR.CD")), None),
    ("wb_female_employment_sector", "Women's Employment by Sector", "Share of female employment", "Industry Trends & Performance", "Production & Commodities", "%",
     (("Agriculture", "SL.AGR.EMPL.FE.ZS"), ("Industry", "SL.IND.EMPL.FE.ZS"), ("Services", "SL.SRV.EMPL.FE.ZS")), None),
    ("wb_male_employment_sector", "Men's Employment by Sector", "Share of male employment", "Industry Trends & Performance", "Production & Commodities", "%",
     (("Agriculture", "SL.AGR.EMPL.MA.ZS"), ("Industry", "SL.IND.EMPL.MA.ZS"), ("Services", "SL.SRV.EMPL.MA.ZS")), None),
    ("wb_gdp_expenditure_mix", "GDP by Expenditure", "Share of GDP", "Economic", "Macroeconomics", "%",
     (("Household consumption", "NE.CON.PRVT.ZS"), ("Government consumption", "NE.CON.GOVT.ZS"), ("Gross fixed capital formation", "NE.GDI.FTOT.ZS")), "Net exports & inventories"),
    ("wb_services_exports_mix", "Commercial Services Exports by Type", "Share of commercial service exports", "Economic", "Trade & External", "%",
     (("Travel", "BX.GSR.TRVL.ZS"), ("Transport", "BX.GSR.TRAN.ZS"), ("Insurance & financial", "BX.GSR.INSF.ZS"),
      ("Communications, computer & ICT", "BX.GSR.CMCP.ZS")), "Other business services"),
    ("wb_services_imports_mix", "Commercial Services Imports by Type", "Share of commercial service imports", "Economic", "Trade & External", "%",
     (("Travel", "BM.GSR.TRVL.ZS"), ("Insurance & financial", "BM.GSR.INSF.ZS"), ("Communications, computer & ICT", "BM.GSR.CMCP.ZS")), "Transport & other services"),
    ("wb_government_expense_mix", "Central Government Expense by Type", "Share of central government expense", "Economic", "Fiscal & Union Budget", "%",
     (("Compensation of employees", "GC.XPN.COMP.ZS"), ("Interest payments", "GC.XPN.INTP.ZS"), ("Goods & services", "GC.XPN.GSRV.ZS"),
      ("Subsidies, grants & social benefits", "GC.XPN.TRFT.ZS")), "Other expense"),
    ("wb_external_debt_mix", "External Debt by Maturity and Creditor", "Total external debt stocks, current US dollars", "Economic", "Trade & External", " USD",
     (("Long-term debt", "DT.DOD.DLXF.CD"), ("Short-term debt", "DT.DOD.DSTC.CD"), ("Use of IMF credit", "DT.DOD.DIMF.CD")), None),
    ("wb_gender_population", "Population by Sex", "Share of total population", "Social", "Demographics", "%",
     (("Female", "SP.POP.TOTL.FE.ZS"), ("Male", "SP.POP.TOTL.MA.ZS")), None),
    ("wb_labour_force_status", "Employed vs Unemployed", "Share of the labour force (modelled ILO estimate)", "Social", "Welfare", "%",
     (("Unemployed", "SL.UEM.TOTL.ZS"),), "Employed"),
    ("wb_water_service_level", "Drinking-Water Service Level", "Share of population (JMP)", "State Performance & Regional Health", "State Infrastructure & Services", "%",
     (("Safely managed", "SH.H2O.SMDW.ZS"),), "Basic, limited or unimproved"),
    ("wb_sanitation_service_level", "Sanitation Service Level", "Share of population (JMP)", "State Performance & Regional Health", "State Infrastructure & Services", "%",
     (("Safely managed", "SH.STA.SMSS.ZS"), ("Open defecation", "SH.STA.ODFC.ZS")), "Basic or limited"),
    ("wb_causes_of_death", "Causes of Death", "Share of total deaths (WHO)", "Public Health & Epidemiology", "Disease Burden & Epidemiology", "%",
     (("Communicable, maternal & nutritional", "SH.DTH.COMM.ZS"), ("Non-communicable", "SH.DTH.NCOM.ZS"), ("Injuries", "SH.DTH.INJR.ZS")), None),
    ("wb_health_spending_split", "Out-of-Pocket vs Government Health Spending", "Share of current health expenditure", "Public Health & Epidemiology", "Health Infrastructure & Spending", "%",
     (("Out-of-pocket", "SH.XPD.OOPC.CH.ZS"), ("Government", "SH.XPD.GHED.CH.ZS")), "Other prepaid private & external"),
    ("wb_freshwater_withdrawals", "Freshwater Withdrawals by Sector", "Share of total freshwater withdrawals (FAO AQUASTAT)", "Mining & Natural Resources", "Non-Metallic & Industrial Minerals", "%",
     (("Agriculture", "ER.H2O.FWAG.ZS"), ("Industry", "ER.H2O.FWIN.ZS")), "Domestic use"),
    ("wb_military_budget_share", "Military Share of Government Spending", "Share of general government expenditure (SIPRI)", "Defence & Strategic", "Defence Budget & Modernization", "%",
     (("Military", "MS.MIL.XPND.ZS"),), "All other government spending"),
    ("wb_manufacturing_value_added_mix", "Manufacturing Value Added by Industry", "Share of manufacturing value added (UNIDO)", "Industry Trends & Performance", "Food Processing & Consumer Goods", "%",
     (("Food, beverages & tobacco", "NV.MNF.FBTO.ZS.UN"), ("Machinery & transport equipment", "NV.MNF.MTRN.ZS.UN"),
      ("Chemicals", "NV.MNF.CHEM.ZS.UN"), ("Textiles & clothing", "NV.MNF.TXTL.ZS.UN")), "Other manufacturing (incl. metals)"),
    ("wb_manufacturing_tech_intensity", "Manufacturing by Technology Intensity", "Medium- and high-tech share of manufacturing value added (UNIDO)", "Industry Trends & Performance", "Heavy Industry & Metals", "%",
     (("Medium & high-tech industry", "NV.MNF.TECH.ZS.UN"),), "Low-tech & resource-based industry"),
)


def _observations(get_json: Callable[[str], object], code: str) -> dict[str, float]:
    payload = get_json(WB_URL.format(code=code))
    if not isinstance(payload, list) or len(payload) < 2 or not payload[1]:
        raise ValueError(f"World Bank returned no observations for {code}")
    return {row["date"]: float(row["value"]) for row in payload[1] if row.get("value") is not None}


def _meta(title: str, subtitle: str, category: str, subgroup: str, color: str, suffix: str, explain: tuple | None = None) -> dict:
    meta = {"title": title, "subtitle": subtitle, "frequency": "Annual", "color": color,
            "suffix": suffix, "category": category, "subgroup": subgroup}
    if explain:
        meta["explain"] = dict(zip(("what", "read", "why"), explain))
    return meta


def build_official_layer(get_json: Callable[[str], object], previous: dict[str, dict]) -> dict[str, dict]:
    cache: dict[str, dict[str, float]] = {}

    def fetch(code: str) -> dict[str, float]:
        if code not in cache:
            for attempt in range(3):
                try:
                    cache[code] = _observations(get_json, code)
                    break
                except ValueError:
                    raise  # no data is a definitive answer, not a transient failure
                except Exception:
                    if attempt == 2:
                        raise
        return cache[code]

    series: dict[str, dict] = {}
    lines = [(*item, None) for item in LINE_INDICATORS + WAVE_TWO_INDICATORS] + list(EXPLAINED_INDICATORS)
    for key, code, title, subtitle, category, subgroup, color, suffix, explain in lines:
        try:
            observed = fetch(code)
            if not observed:
                raise ValueError(f"No numeric observations for {code}")
            years = sorted(observed, key=int)
            series[key] = {
                "labels": years,
                "values": [observed[year] for year in years],
                "source": f"World Bank API {code}",
                "unit": suffix.strip(),
                "note": f"{subtitle}. Official national statistics compiled by the World Bank (indicator {code}); gaps reflect years without a reported value.",
                "meta": _meta(title, subtitle, category, subgroup, color, suffix, explain),
            }
        except Exception:  # keep the last good series when the API is unavailable
            if previous.get(key, {}).get("values"):
                series[key] = previous[key]

    for key, title, subtitle, category, subgroup, unit, parts, residual in COMPOSITIONS:
        try:
            observed = [fetch(code) for _, code in parts]
            common = set.intersection(*(set(item) for item in observed))
            if not common:
                raise ValueError(f"No common year for {key}")
            year = max(common, key=int)
            labels = [label for label, _ in parts]
            values = [round(item[year], 2) for item in observed]
            if residual and unit == "%" and 100 - sum(values) > 0.5:
                labels.append(residual)
                values.append(round(100 - sum(values), 2))
            points = [(label, value) for label, value in zip(labels, values) if value > 0]
            if len(points) < 2:
                raise ValueError(f"Too few positive parts for {key}")
            codes = ", ".join(code for _, code in parts)
            series[key] = {
                "labels": [label for label, _ in points],
                "values": [value for _, value in points],
                "chartType": "doughnut",
                "scope": "category",
                "source": f"World Bank API {codes}",
                "unit": unit.strip(),
                "note": (
                    f"{subtitle}, latest year with every component reported ({year}). World Bank indicators {codes}."
                    + (f" '{residual}' is the residual to 100%, not a directly reported category." if residual and residual in labels else "")
                ),
                "meta": _meta(f"{title} ({year})", subtitle, category, subgroup, "#ff9933", unit if unit.startswith(" ") else f" {unit}" if unit != "%" else "%"),
            }
        except Exception:
            if previous.get(key, {}).get("values"):
                series[key] = previous[key]
    return series
