import{r as e,t}from"./vendor-WanRA0GQ.js";import{B as n,X as r,nt as i,ot as a,q as o,tt as s}from"./index-B8XL_TbE.js";import{g as c}from"./charts-B6pdgxOd.js";var l=`<div align="center">\r
\r
# India's Journey\r
\r
**India, in perspective.** A public-data atlas of India, from 1947 to today.\r
\r
[![11 groups](https://img.shields.io/badge/groups-11-138808?style=flat-square)](#groups)\r
[![3,031 indicators](https://img.shields.io/badge/indicators-3%2C031-ff9933?style=flat-square)](#groups)\r
[![10 display modes](https://img.shields.io/badge/display%20modes-10-9b1b30?style=flat-square)](#themes)\r
[![Release 32](https://img.shields.io/badge/release-32-c2185b?style=flat-square)](docs/releases/32-9e65ede-india-in-maps-and-display-themes.md)\r
\r
[![Static dashboard](https://img.shields.io/badge/Explore-Netlify-00C7B7?style=for-the-badge&logo=netlify&logoColor=white)](https://indiasjourney.netlify.app)\r
[![Web app](https://img.shields.io/badge/Web%20app-Azure-0078d4?style=for-the-badge&logo=microsoftazure&logoColor=white)](https://indias-journey-m5ag64.azurewebsites.net)\r
[![AI Roadmap](https://img.shields.io/badge/AI%20Roadmap-Phased%20Plan-8A2BE2?style=for-the-badge&logo=openai&logoColor=white)](docs/AI-ROADMAP.md)\r
[![GitHub Pages mirror](https://img.shields.io/badge/Backup-GitHub%20Pages-2088FF?style=for-the-badge&logo=github&logoColor=white)](https://shubhankart101.github.io/India-s-Journey/)\r
[![Actions](https://img.shields.io/badge/CI-GitHub%20Actions-2ea44f?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/Shubhankart101/India-s-Journey/actions)\r
\r
</div>\r
\r
<a id="contents"></a>\r
## Contents\r
\r
[Explore live](#explore-live) | [About](#about) | [Groups](#groups) | [Features](#features) | [Themes](#themes) | [Sources and caveats](#sources-and-caveats) | [Architecture](#architecture) | [Documentation](#documentation) | [AI Roadmap](docs/AI-ROADMAP.md) | [Run locally](#run-locally) | [Testing](#testing) | [Deployment](#deployment) | [Release notes](#release-notes) | [Credits and licence](#credits-and-licence)\r
\r
<a id="explore-live"></a>\r
## Explore live\r
\r
<details open>\r
<summary>Choose an application or dashboard view</summary>\r
\r
| View | Open | Description |\r
|---|---|---|\r
| **Production Web App (Azure)** | [Open Azure App](https://indias-journey-m5ag64.azurewebsites.net) | Full containerized web app with dynamic indicator charts, state atlases and transit maps |\r
| **API Health & Metrics** | [Check /api/health/](https://indias-journey-m5ag64.azurewebsites.net/api/health/) | Real-time health probe verifying 3,082 loaded indicators and Gunicorn worker health |\r
| **Interactive API Explorer** | [Open API Docs](https://indias-journey-m5ag64.azurewebsites.net/api/docs/) | OpenAPI Swagger interactive API explorer and schemas |\r
| **AI Roadmap** | [Read AI Blueprint](docs/AI-ROADMAP.md) | GenAI and agentic plan for Ask the Atlas, with a hard monthly spend cap |\r
| Static Dashboard (Netlify) | [Explore the catalogue](https://indiasjourney.netlify.app/#/explore) | Static browser fallback always available even when backend is offline |\r
| India in Maps | [Open the map atlas](https://indias-journey-m5ag64.azurewebsites.net/#/explore?category=india-in-maps) | Interactive state choropleth and geographic maps |\r
| Lok Sabha elections | [Open election history](https://indias-journey-m5ag64.azurewebsites.net/#/elections) | 1952–2024 national election results and party seat distributions |\r
| Voter-roll guide | [Open the SSR/SIR explainer](https://indias-journey-m5ag64.azurewebsites.net/#/voter-list-sir-ssr) | Electoral roll revision procedures and timelines |\r
| Sources & Provenance | [Browse data sources](https://indias-journey-m5ag64.azurewebsites.net/#/sources) | Verifiable source links, cadence, and data methodologies |\r
\r
</details>\r
\r
<a id="about"></a>\r
## About\r
\r
India's Journey is an independent dashboard for exploring long-run public indicators, state comparisons, maps, elections, fiscal data and cultural journeys. Indicator cards retain their source links, units, frequency and caveats. The static site and Django + React application share the exported catalogue and generated data.\r
\r
<a id="groups"></a>\r
## Groups\r
The catalogue contains **3,031 indicators across 11 groups and 133 subgroups**. Counts below are computed from \`data/catalog.json\` (\`indicators\` assigned to each category; subgroups listed on that category).\r
\r
<details open>\r
<summary>Show all 11 groups and catalogue counts</summary>\r
\r
| Group | Subgroups | Indicators |\r
|---|---:|---:|\r
| Economy & Markets | 8 | 180 |\r
| Public Finance & States | 6 | 148 |\r
| Industry, Energy & Technology | 12 | 308 |\r
| Infrastructure & Mobility | 13 | 285 |\r
| People, Health & Society | 11 | 251 |\r
| Environment, Agriculture & Food | 4 | 79 |\r
| Security, Justice & Defence | 35 | 874 |\r
| Elections & Democracy | 19 | 461 |\r
| Culture, Heritage & Sport | 9 | 176 |\r
| Epics, Faiths & Journeys | 6 | 19 |\r
| India in Maps | 10 | 250 |\r
| **Total** | **133** | **3,031** |\r
\r
</details>\r
\r
<a id="features"></a>\r
## Features\r
\r
<details open>\r
<summary>Atlases, explainers and data tools</summary>\r
\r
- **India in Maps:** compact state maps on relevant indicator cards and restored home-page mini maps, with an interactive full map, accessible state readouts and map/bar views.\r
- **Lok Sabha atlas (1952–2024):** explore election results by year and State/UT, including state-by-state political history.\r
- **Electoral-roll explainer:** an interactive guide to SSR (Special Summary Revision) and SIR (Special Intensive Revision), timelines, eligibility and forms. It is an explainer, not an application.\r
- **Fiscal views:** State Finances Matrix, GDP explorer, spending by function, state head-to-head comparisons, Union Budget anatomy and How India Borrows.\r
- **Epic atlas:** switch between **Kingdoms**, **Allegiance** and **Route** for the Mahabharata and Ramayana.\r
- **Faith and story journeys:** maps for the Vedas and Upanishads, Panchatantra, Buddha, Mahavira and the ten Sikh Gurus.\r
- **Article-style explainers** add context, methodology and source notes to groups and subgroups. Publisher chips are concise, with additional sources expandable.\r
- **Scripture verses:** Hindu, Buddhist, Jain and Sikh traditions are represented in original languages with English translations on indicator cards, maps and explainers.\r
- **Sources audit:** \`scripts/audit_sources.py\` checks exported indicator attribution. The release-32 audit found **0 errors across 3,031 indicators**.\r
- **Performance:** charts are loaded on demand, with lazy rendering for off-screen content; the home page uses group cards instead of the former scrolling chip marquee.\r
- **Static/Django parity:** catalogue remapping and shared data builders keep group names, map and atlas datasets aligned between the static site and the Django-served React app. Legacy group and subgroup query parameters resolve through compatibility aliases.\r
\r
</details>\r
\r
<details open>\r
<summary>Anthem, India's Music and the 15 August midnight</summary>\r
\r
- **Opening screen:** both apps open with *Jana Gana Mana* (Wikimedia Commons recording) over a waving Tiranga against the sky, with the full anthem subtitled line by line in Devanagari. The site opens when the anthem ends, or on **Skip**; it is shown at most once every 20 minutes.\r
- **India's Music tab:** a top-down vinyl turntable that lowers each record onto the platter, plays the playlist in a loop. The library has **240+ recordings**, filterable by era (before and after 1947) and group: INA marching songs and *Shubh Sukh Chain*, 78-rpm *Vande Mataram* records, Gandhi's bhajans, the 1963 HMV and a later live *Ae Mere Watan Ke Logon*, *Kar Chale Hum Fida* (Haqeeqat, 1964), film classics, Government of India (CCRT/ICCR) freedom-movement recordings and A. R. Rahman's *Vande Mataram* (1997).\r
- **Player behaviour:** next and previous stay inside the tab you are browsing (Bands, INA, Speeches and so on). The play button shows ⏸ while a record is being lowered and pauses it at once. The seek bar is disabled until a track's length is known, so broken durations can't break it. Play, pause, next, previous and seek also work from keyboard media keys, headsets and the phone lock screen (Media Session API). YouTube tracks queue until the YouTube player is ready, so a quick tap no longer gets lost. Opening a presentation stops the music even mid-record-change, and the band playlist resumes when it closes.\r
- **Armed Forces Bands:** martial tunes by the Indian Army Band (*Amar Senani*, *Abhinandan*, *26 January*, *Abide with Me*), eight tunes from the Indian Army's official **"Martial Music: Indian Army"** series (ADGPI: *Bhupal*, *Giri Raj*, *Sam Bahadur*, *Bansiwala*, *Sitare Hind* and more), and a set of service marches: *Kadam Kadam Badhaye Ja*, the Navy's *Jai Bharti* and *Indian Fleet*, the Air Force slow march *Vaayu Sena Nishan*, *Samman Guard*, *Sam Bahadur*, *Almora*, *Veer Bharat*, *Aakash Ganga*, *Hanste Lushai*, *Anand Lok*, *Samudra Manthan*, *Northern Border*, *Vijay Bharat*, *Gorkha Brigade* pipes and drums, *Drummer's Call* and more. It also has the Air Force and Navy bands at Beating Retreat (2020, 2021 and the *Operation Sindoor* tribute), *Sare Jahan Se Achha* and *Abide with Me* by the massed bands, the Indian Navy Band's *Jai Bharati*, the Films Division *Beating Retreat* (1972) and the 2019 Beating Retreat at Vijay Chowk in five parts. **Only these band recordings play as background music** after the opening anthem; picking any song on the Music tab plays the full playlist. All band recordings are bundled under \`frontend/public/music/bands/\`, so background music never depends on a YouTube embed. Other songs stream from the Internet Archive or play through YouTube's embedded player. Every track lists its source and copyright holder.\r
- **Armed Forces Songs:** sung versions of the Navy's *Jai Bharati*, the *Indian Air Force Song* (Air HQ, 2020), the Navy's *Hum Taiyyar Hain* (2022) and *Navy Song Reloaded* (2024), and the Indian Naval Academy song, streamed from the official uploads.\r
- **War anniversary presentations:** at 00:00 IST on 1 November (Zoji La, 1948), 20 October (1962 war), 23 September (1965 ceasefire), 16 December (Vijay Diwas, 1971) and 26 July (Kargil Vijay Diwas) the site opens a full-screen presentation like the 15 August one. Each has 13-19 Wikimedia Commons photographs of the war and its Param Vir Chakra heroes (public domain, GODL-India and CC licences, each credited). Every speech is a real recording served locally and played back to back:\r
  - **1947-48:** Field Marshal K. M. Cariappa in his own voice (Prasar Bharati Archives interview; no recording of his Zoji La orders is online), then Sardar Patel's AIR broadcast of 15 August 1948, made while the war in Kashmir was still being fought.\r
  - **1962:** Nehru's original All India Radio broadcast of **22 October 1962**, two days after China attacked ("हमारी सीमा पर ज़बरदस्त हमले चीनी फ़ौजों ने किये हैं…"). It comes from the HMV gramophone record of the broadcast, with the narrator of the source programme cut out so only Nehru is heard. Prasar Bharati's 1962 war footage plays alongside, and the 19 November "people of Assam" broadcast is linked. Lata Mangeshkar's 1963 *Ae Mere Watan Ke Logon*, written for the soldiers of this war, follows the speech.\r
  - **1965:** Shastri's "Jai Jawan, Jai Kisan" and his broadcast to the nation on the ceasefire, 23 September 1965.\r
  - **1971:** Indira Gandhi's broadcast of 3 December 1971, in English and in Hindi, with two silent Prasar Bharati newsreels (the forces in 1971 and the Dhaka surrender).\r
  - **1999:** Vajpayee on Kargil, then Doordarshan's 1999 report with Captain Vikram Batra ("Yeh Dil Maange More"), with the IAF Mirage 2000 strike film.\r
\r
  If one recording fails to load, the next one plays. Footer buttons preview each presentation.
- **First Republic Day at 08:00:** at 08:00 IST on 26 January the site opens a presentation of 26 January 1950: 13 photographs (the signing of the Constitution, Rajagopalachari's proclamation in Durbar Hall, President Prasad's state coach, the first parade, the inauguration stamps), the recordings from that day played back to back (the newsreel of Dr Rajendra Prasad's swearing-in and V. K. Krishna Menon's proclamation speech at India House, London) and three silent films (the swearing-in, British Pathé's Republic Day 1950 footage and the India House ceremony). **Preview the 26 January Republic Day presentation** in the footer shows it at any time.\r
- **Tryst with Destiny at midnight:** at 00:00 IST on 15 August the site plays Nehru's speech as a full-screen presentation with 26 public-domain photographs of that night and of Delhi on 15 August 1947 (newspapers, crowds at North and South Block, Chandni Chowk, the Red Fort, the evening illuminations) and a reel of silent films: 1947 colour footage of New Delhi and the Films Division's archival footage of the midnight session and flag hoisting. Photos can be picked from the thumbnail strip, and the films have previous/next controls. Use **Preview the 15 August midnight presentation** in the footer to see it at any time.\r
- **Faiths and stories:** Hindu, Buddhist, Jain and Sikh traditions, Jataka tales and the Panchatantra, and sounds of devotion, against themed background art that recedes as you scroll so text stays readable.\r
\r
</details>\r
\r
<a id="themes"></a>\r
## Themes\r
\r
<details>\r
<summary>Ten display modes</summary>\r
\r
Choose **Light**, **Dark**, **Newspaper**, **Pamphlet**, **Military**, **Parliamentary**, **Desi**, **Air Force**, **Navy** or **Police** from the theme selector. Newspaper and Pamphlet use a 1947-inspired vintage treatment; the other modes draw on their namesake Indian institutions and styles. All ten are available across the static and Django/React interfaces, and chart/map colours adapt with the selected mode.\r
\r
</details>\r
\r
<a id="sources-and-caveats"></a>\r
## Sources and caveats\r
\r
<details>\r
<summary>Data sources and interpretation notes</summary>\r
\r
The catalogue combines public datasets and official releases, including World Bank indicators, RBI publications, MOSPI and its eSankhyiki APIs, Union and State budget documents, the Election Commission of India, and other source links shown with the relevant indicators. Scripture and epic quotations link to the consulted text pages; translations and place identifications are documented with the relevant content.\r
\r
- The Lok Sabha historical atlas uses a CC0 constituency dataset alongside sourced election data. The 1984/85 and 1991/92 polling periods are each represented as a merged year; turnout is unavailable for 2014–2024 in the atlas source. Seat totals for 1952 and 1957 are affected by two-member constituencies.\r
- Epic shlokas were checked against cited online text pages, not the Bhandarkar Oriental Research Institute (BORI) Critical Edition. General epic verses are labelled as general rather than presented as place-specific quotations.\r
- Coverage, update dates and definitions vary by publisher. A source's refresh schedule does not imply the underlying observations are equally frequent. Read the source and caveat on each card before comparing values.\r
- NITI Aayog report indices (state and UT rankings, built by \`scripts/build_niti_reports.py\`): Health Index Round IV 2019-20, Fiscal Health Index 2025 (FY2023), National MPI Progress Review 2023, School Education Quality Index 2019, Export Preparedness Index 2022 and India Innovation Index 2021. Planning Commission Five-Year Plan series and the SDG India Index are not yet included.\r
- Maoist / Left-Wing Extremism indices (\`scripts/build_lwe_insurgency.py\`) from the PIB backgrounder "Naxal-Free India" (Aug 2026), ORF's "Reclaiming the Heartland" and ICFS's "Closing the Red Corridor": affected districts, incidents, fatalities, civilians killed, attacks on infrastructure, surrenders, security build-up, roads, towers, banking, schooling and central funding. Unlabelled chart values and conflicting figures are omitted or flagged in each card's note.\r
\r
</details>\r
\r
<a id="architecture"></a>\r
## Architecture\r
\r
\`\`\`mermaid\r
flowchart LR\r
  S[Public and official sources] --> C[Collectors and dataset builders]\r
  C --> D[Generated JSON and chart data]\r
  D --> X[Catalog export and legacy URL remapping]\r
  X --> J[data/catalog.json]\r
  D --> W[Static site in docs/]\r
  J --> I[Django catalog import]\r
  I --> A[Read-only API]\r
  A --> R[React web app]\r
  G[GitHub Actions] --> C\r
  G --> P[Pages and Netlify deployment]\r
  G --> H[Web-app CI and deployment]\r
\`\`\`\r
\r
The static site reads generated assets under \`docs/\`. \`scripts/export_catalog.mjs\` produces the shared \`data/catalog.json\`; Django imports it for the API and React frontend. Scheduled workflows refresh data and re-export the catalogue. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/PIPELINES.md](docs/PIPELINES.md) and [docs/diagrams/architecture.drawio](docs/diagrams/architecture.drawio).\r
\r
<a id="run-locally"></a>\r
## Run locally\r
\r
### Static dashboard\r
\r
From the repository root:\r
\r
\`\`\`powershell\r
python -m http.server 8772 --directory docs\r
\`\`\`\r
\r
Open <http://localhost:8772>.\r
\r
### Django + React web app\r
\r
Install dependencies and build the frontend from the repository root, then migrate and import the catalogue:\r
\r
\`\`\`powershell\r
python -m venv .venv\r
.venv\\Scripts\\python.exe -m pip install -r webapp\\requirements.txt\r
cd frontend\r
npm install\r
npm run build\r
cd ..\\webapp\r
..\\.venv\\Scripts\\python.exe manage.py migrate\r
..\\.venv\\Scripts\\python.exe manage.py import_catalog\r
..\\.venv\\Scripts\\python.exe manage.py runserver\r
\`\`\`\r
\r
Open <http://localhost:8000>. To work on the React frontend with its dev server instead, run \`npm run dev\` from \`frontend\` while Django is running; the frontend proxies API requests to Django. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for configuration.\r
\r
<a id="testing"></a>\r
## Testing\r
\r
Current validation: **196 passing Vitest tests**, **175 passing Django tests** and **48 Playwright end-to-end tests** (desktop and mobile, signed in through a real Django session), plus the pytest data-pipeline suite. CI also validates the OpenAPI schema and builds/smoke-tests the container. Run the relevant suites locally:\r
\r
\`\`\`powershell\r
python -m pytest tests -q --ignore=tests\\test_dashboard_endpoints.py\r
cd webapp\r
..\\.venv\\Scripts\\python.exe manage.py test indicators\r
cd ..\\frontend\r
npm test\r
npm run test:e2e\r
\`\`\`\r
\r
See [docs/TESTING.md](docs/TESTING.md) and [Web app CI](.github/workflows/webapp-ci.yml).\r
\r
<a id="deployment"></a>\r
## Deployment\r
\r
- **Static dashboard:** Netlify is configured for \`docs/\`; GitHub Pages provides a mirror. See [\`netlify.toml\`](netlify.toml) and [the Pages workflow](.github/workflows/deploy-dashboard.yml).\r
- **Microsoft Azure (Terraform & CI/CD):** Production deployment on Azure Linux App Service (B1 tier, ~₹1,100/month) at [https://indias-journey-m5ag64.azurewebsites.net](https://indias-journey-m5ag64.azurewebsites.net) with modularized Terraform Infrastructure-as-Code (\`terraform/modules/\`), cost safeguards (₹12,500 budget alert), and automated GitHub Actions deployment. See [\`terraform/\`](terraform/), [AI Analytics Roadmap](docs/AI-ROADMAP.md), and [deployment options](docs/DEPLOYMENT.md).\r
\r
Free-tier container filesystems may be ephemeral; configure persistent storage if application data must survive redeploys. The indicator catalogue is re-imported from source data at startup.\r
\r
<a id="release-notes"></a>\r
## Release notes\r
\r
See the [release index](docs/releases/README.md) for the full history and [release 32](docs/releases/32-9e65ede-india-in-maps-and-display-themes.md) for the maps, regrouping, fiscal and cultural atlases, themes and fixes in this release.\r
\r
<a id="documentation"></a>\r
## Documentation\r
\r
<details>\r
<summary>Browse project guides</summary>\r
\r
Start with the [documentation index](docs/README.md), then open a focused guide:\r
\r
| Topic | Guides |\r
|---|---|\r
| Data and interpretation | [Sources and limitations](docs/SOURCES-AND-LIMITATIONS.md), [Elections](docs/ELECTIONS.md), [India in Maps](docs/INDIA-IN-MAPS.md), [Tourism and heritage](docs/TOURISM-AND-HERITAGE.md), [Sports](docs/SPORTS.md) |\r
| Transport and infrastructure | [Air travel](docs/AIR-TRAVEL-AND-CIVIL-AVIATION.md), [Indian Railways](docs/INDIAN-RAILWAYS.md), [Water transport](docs/WATER-TRANSPORT.md), [Logistics and freight](docs/LOGISTICS-AND-FREIGHT.md) |\r
| Build and operate | [Architecture](docs/ARCHITECTURE.md), [API](docs/API.md), [Pipelines](docs/PIPELINES.md), [Testing](docs/TESTING.md), [Deployment](docs/DEPLOYMENT.md), [Static site and backup](docs/BACKUP.md), [Authentication](docs/AUTHENTICATION.md), [AI Roadmap](docs/AI-ROADMAP.md) |\r
\r
</details>\r
\r
<a id="credits-and-licence"></a>\r
## Credits and licence\r
\r
This is an independent dashboard built from the public sources cited in the catalogue. Acknowledgements for [PolityPolicy](https://politypolicy.com/), [Polity and Policy on Substack](https://politypolicy.substack.com/) and [Indian Matrix](https://substack.com/@indianmatrix) are provided for attribution and public-data storytelling context; the project does not reproduce their interactive chart rendering. Thanks also to the public agencies and data publishers linked throughout the site.\r
\r
No \`LICENSE\` or \`LICENCE\` file is currently present in the repository; no project-code reuse licence is asserted here. Third-party data and assets remain subject to their own terms. See [docs/SOURCES-AND-LIMITATIONS.md](docs/SOURCES-AND-LIMITATIONS.md) for source notes and limitations.\r
\r
[Back to top](#contents)\r
`,u=c(),d=t.parse(l).replace(/\sid="([^"]+)"/g,` id="readme-$1"`).replace(/href="#([^"]+)"/g,`href="#readme-$1"`).replace(/href="(?!https?:|mailto:|#)([^"]+)"/g,`href="https://github.com/Shubhankart101/India-s-Journey/blob/main/$1"`);function f(e){let t=e.target.closest?.(`a[href^="#readme-"]`),n=t&&document.getElementById(t.hash.slice(1));n&&e.currentTarget.contains(n)&&(e.preventDefault(),n.scrollIntoView({behavior:`smooth`,block:`start`}))}function p(){r(`About`);let t=o(e=>a.stats(e),[]);return(0,u.jsxs)(u.Fragment,{children:[(0,u.jsxs)(`section`,{className:`page-hero with-art`,children:[(0,u.jsx)(s,{art:i}),(0,u.jsx)(`p`,{className:`eyebrow`,children:`About the atlas`}),(0,u.jsxs)(`h1`,{children:[`Understand the data, `,(0,u.jsx)(`span`,{className:`gradient-text`,children:`not just the line.`})]}),t.data&&(0,u.jsxs)(`p`,{className:`muted`,children:[t.data.indicators.toLocaleString(`en-IN`),` indicators · `,t.data.subgroups,` subgroups · last refresh `,n(t.data.last_refresh)||`pending`]})]}),(0,u.jsxs)(`section`,{className:`section two-col`,id:`about`,children:[(0,u.jsxs)(`div`,{children:[(0,u.jsx)(`span`,{className:`eyebrow`,children:`The idea behind the atlas`}),(0,u.jsx)(`h2`,{children:`Big change is easier to see, one signal at a time.`}),(0,u.jsx)(`p`,{children:`India’s story isn’t a single headline or a single number. This independent, public-data project brings together long-run indicators and current snapshots so you can explore what changed, when it changed, and how the evidence is measured.`}),(0,u.jsx)(`p`,{children:`Start with a theme, search for an indicator and narrow the period. Hover for exact values, zoom into a moment, or open any chart for the full series, notes and cited source. Every chart keeps its frequency and limitations visible; unavailable data is never filled with an estimate.`})]}),(0,u.jsxs)(`div`,{children:[(0,u.jsx)(`span`,{className:`eyebrow`,children:`Reading the numbers`}),(0,u.jsx)(`h2`,{children:`How numbers are shown`}),(0,u.jsx)(`p`,{children:`Values in U.S. dollars use the international system (thousand, million, billion). Everything else uses the Indian system (lakh, crore).`}),(0,u.jsx)(`p`,{children:`Pie charts show the largest eleven slices and fold the rest into “Other”. Additive categorical charts can switch between pie and bar views.`})]})]}),(0,u.jsxs)(`section`,{className:`section`,children:[(0,u.jsx)(`span`,{className:`eyebrow`,children:`Evidence before inference`}),(0,u.jsx)(`h2`,{children:`Public data. Clear provenance.`}),(0,u.jsx)(`p`,{className:`muted`,children:`Each graph links to its underlying source and explains its unit and cadence. Some indicators are annual, some are survey snapshots, and some are assembled from official tables. Read the chart note before comparing unlike measures.`}),(0,u.jsxs)(`div`,{className:`about-steps`,children:[(0,u.jsxs)(`div`,{className:`card about-step`,children:[(0,u.jsx)(`span`,{className:`eyebrow`,children:`1 · Choose`}),(0,u.jsx)(`strong`,{children:`Pick a group.`}),(0,u.jsx)(`span`,{className:`muted`,children:`Eleven groups cover the economy, industry, health, environment, agriculture, security, elections and more. Each has subgroups.`})]}),(0,u.jsxs)(`div`,{className:`card about-step`,children:[(0,u.jsx)(`span`,{className:`eyebrow`,children:`2 · Inspect`}),(0,u.jsx)(`strong`,{children:`Hover, zoom, switch.`}),(0,u.jsx)(`span`,{className:`muted`,children:`Hover for exact values, zoom in, and switch between line, bar and pie views where the data allows.`})]}),(0,u.jsxs)(`div`,{className:`card about-step`,children:[(0,u.jsx)(`span`,{className:`eyebrow`,children:`3 · Verify`}),(0,u.jsx)(`strong`,{children:`Open the source.`}),(0,u.jsx)(`span`,{className:`muted`,children:`Open any chart for the full series, the method and the cited publisher behind each indicator.`})]})]})]}),(0,u.jsx)(`section`,{className:`section two-col`,children:(0,u.jsxs)(`div`,{children:[(0,u.jsx)(`h2`,{children:`Using the data`}),(0,u.jsxs)(`p`,{children:[`Every indicator has its own page with a CSV and JSON download. The same data is available from the `,(0,u.jsx)(`a`,{href:`/api`,children:`API explorer`}),`.`]}),(0,u.jsx)(`p`,{children:`Compare indicators side by side without an account.`}),(0,u.jsx)(`p`,{children:`The complete project README is included below.`}),(0,u.jsx)(`p`,{children:`Browse the complete article collection in its own window.`}),(0,u.jsxs)(e,{className:`btn btn-primary`,to:`/articles`,target:`_blank`,rel:`noopener noreferrer`,children:[`Open articles `,(0,u.jsx)(`span`,{"aria-hidden":`true`,children:`↗`})]})]})}),(0,u.jsxs)(`section`,{className:`section`,id:`pew-research`,children:[(0,u.jsx)(`span`,{className:`eyebrow`,children:`Pew Research indices`}),(0,u.jsx)(`h2`,{children:`Browse the Pew collections`}),(0,u.jsx)(`p`,{className:`muted`,children:`The Pew indicators are grouped under People, Health & Society. Open either subgroup to see its indices and survey snapshots.`}),(0,u.jsx)(`p`,{children:(0,u.jsx)(e,{to:`/explore/people-health-society/pew-research-public-opinion-on-india`,children:`Public opinion on India`})}),(0,u.jsx)(`p`,{children:(0,u.jsx)(e,{to:`/explore/people-health-society/pew-research-reports-survey-snapshots`,children:`Reports and survey snapshots`})})]}),(0,u.jsxs)(`section`,{className:`section about-readme`,id:`project-readme`,onClick:f,children:[(0,u.jsx)(`h2`,{children:`Project README`}),(0,u.jsx)(`div`,{dangerouslySetInnerHTML:{__html:d}})]})]})}export{p as default};