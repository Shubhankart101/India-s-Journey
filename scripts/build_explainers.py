import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

try:
    from scripts.subgroup_articles import build_subgroup_article
    from scripts.rich_article_content import get_subgroup_article_paragraphs
    from scripts.trade_partner_explainers import GROUP_TEXT as TRADE_PARTNER_TEXT
except ImportError:
    from subgroup_articles import build_subgroup_article
    from rich_article_content import get_subgroup_article_paragraphs
    from trade_partner_explainers import GROUP_TEXT as TRADE_PARTNER_TEXT

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = (
    "lede-stat-strip",
    "question-answer",
    "reading-journey",
    "by-the-numbers",
    "two-lenses",
    "pull-quote",
    "annotated-captions",
)
VERSES = json.loads(r"""[
  ["\u0938\u0924\u094d\u092f\u092e\u0947\u0935 \u091c\u092f\u0924\u0947", "satyam eva jayate", "Truth alone triumphs."],
  ["\u0935\u0938\u0941\u0927\u0948\u0935 \u0915\u0941\u091f\u0941\u092e\u094d\u092c\u0915\u092e\u094d", "vasudhaiva kutumbakam", "The world is one family."],
  ["\u092f\u0924\u094b \u0927\u0930\u094d\u092e\u0938\u094d\u0924\u0924\u094b \u091c\u092f\u0903", "yato dharmas tato jayah", "Where there is dharma, there is victory."],
  ["\u0905\u0939\u093f\u0902\u0938\u093e \u092a\u0930\u092e\u094b \u0927\u0930\u094d\u092e\u0903", "ahimsa paramo dharmah", "Non-violence is the highest dharma."],
  ["\u0935\u093f\u0926\u094d\u092f\u093e \u0926\u0926\u093e\u0924\u093f \u0935\u093f\u0928\u092f\u092e\u094d", "vidya dadati vinayam", "Learning gives humility."],
  ["\u092f\u094b\u0917\u0903 \u0915\u0930\u094d\u092e\u0938\u0941 \u0915\u094c\u0936\u0932\u092e\u094d", "yogah karmasu kaushalam", "Yoga is skill in action."],
  ["\u0938\u0930\u094d\u0935\u0947 \u092d\u0935\u0928\u094d\u0924\u0941 \u0938\u0941\u0916\u093f\u0928\u0903", "sarve bhavantu sukhinah", "May all be happy."],
  ["\u0905\u0938\u0924\u094b \u092e\u093e \u0938\u0926\u094d\u0917\u092e\u092f", "asato ma sadgamaya", "Lead me from the unreal to the real."],
  ["\u0924\u092e\u0938\u094b \u092e\u093e \u091c\u094d\u092f\u094b\u0924\u093f\u0930\u094d\u0917\u092e\u092f", "tamaso ma jyotirgamaya", "Lead me from darkness to light."],
  ["\u092e\u093e\u0924\u0943\u0926\u0947\u0935\u094b \u092d\u0935", "matrdevo bhava", "Revere your mother as divine."],
  ["\u0905\u0924\u093f\u0925\u093f\u0926\u0947\u0935\u094b \u092d\u0935", "atithidevo bhava", "Revere your guest as divine."],
  ["\u0906 \u0928\u094b \u092d\u0926\u094d\u0930\u093e\u0903 \u0915\u094d\u0930\u0924\u0935\u094b \u092f\u0928\u094d\u0924\u0941 \u0935\u093f\u0936\u094d\u0935\u0924\u0903", "aa no bhadrah kratavo yantu vishvatah", "May noble thoughts come to us from every side."],
  ["उद्यमेन हि सिध्यन्ति कार्याणि न मनोरथैः", "udyamena hi siddhyanti karyani na manorathaih", "Tasks succeed through effort, not by wishing."],
  ["धर्मो रक्षति रक्षितः", "dharmo rakshati rakshitah", "Dharma protects those who protect it."],
  ["कर्मण्येवाधिकारस्ते मा फलेषु कदाचन", "karmany evadhikaras te ma phaleshu kadachana", "Your right is to the work alone, never to its fruits."],
  ["उत्तिष्ठत जाग्रत प्राप्य वरान्निबोधत", "uttishthata jagrata prapya varan nibodhata", "Arise, awake, and learn from the worthy."],
  ["शरीरमाद्यं खलु धर्मसाधनम्", "shariram adyam khalu dharmasadhanam", "The body is the first instrument of dharma."],
  ["माता भूमिः पुत्रोऽहं पृथिव्याः", "mata bhumih putro'ham prithivyah", "The Earth is my mother; I am her child."],
  ["अन्नं बहु कुर्वीत", "annam bahu kurvita", "Make food abundant."],
  ["सत्यं वद धर्मं चर", "satyam vada dharmam chara", "Speak the truth; practise dharma."],
  ["आचार्यदेवो भव", "acharyadevo bhava", "Revere your teacher as divine."],
  ["चरैवेति चरैवेति", "charaiveti charaiveti", "Keep moving, keep moving."],
  ["जननी जन्मभूमिश्च स्वर्गादपि गरीयसी", "janani janmabhumish cha svargad api gariyasi", "Mother and motherland are greater than heaven."],
  ["योगक्षेमं वहाम्यहम्", "yogakshemam vahamy aham", "I secure the welfare of those who rely on me."],
  ["नभः स्पृशं दीप्तम्", "nabhah sprisham diptam", "Touch the sky with glory."],
  ["शं नो वरुणः", "sham no varunah", "May Varuna, lord of the waters, be gracious to us."],
  ["सिन्धोः प्रभावे तद् अस्य वर्धते यत् स्तोतृभ्यः शंस्यं राध एति", "sindhoh prabhave tad asya vardhate", "By the mighty power of the Indus, may fortune flourish and abundance flow unto the singers."]
]""")
# Thematic pairing by transliteration; groups not listed fall back to round-robin.
GROUP_VERSE = {
    "Economy & Markets": "udyamena hi siddhyanti karyani na manorathaih",
    "Public Finance & States": "sarve bhavantu sukhinah",
    "Industry, Energy & Technology": "yogah karmasu kaushalam",
    "Infrastructure & Mobility": "charaiveti charaiveti",
    "People, Health & Society": "vasudhaiva kutumbakam",
    "Environment, Agriculture & Food": "annam bahu kurvita",
    "Security, Justice & Defence": "ahimsa paramo dharmah",
    "Elections & Democracy": "satyam eva jayate",
    "Culture, Heritage & Sport": "shariram adyam khalu dharmasadhanam",
    "Epics, Faiths & Journeys": "asato ma sadgamaya",
    "India in Maps": "janani janmabhumish cha svargad api gariyasi",
    "Indus Valley Civilisation": "sindhoh prabhave tad asya vardhate",
    "Empires of Ancient India": "dharmo rakshati rakshitah",
    "India–Canada Trade & CEPA": "aa no bhadrah kratavo yantu vishvatah",
    "India in the US Market": "uttishthata jagrata prapya varan nibodhata",
    "Economic": "udyamena hi siddhyanti karyani na manorathaih",
    "Industry Trends & Performance": "yogah karmasu kaushalam",
    "Mining & Natural Resources": "mata bhumih putro'ham prithivyah",
    "Payments & Digital Banking": "yogakshemam vahamy aham",
    "State Performance & Regional Health": "asato ma sadgamaya",
    "Public Health & Epidemiology": "sarve bhavantu sukhinah",
    "Social": "vasudhaiva kutumbakam",
    "Environment & Climate": "tamaso ma jyotirgamaya",
    "Agriculture & Food": "annam bahu kurvita",
    "Defence & Strategic": "ahimsa paramo dharmah",
    "Crime & Security": "dharmo rakshati rakshitah",
    "Judiciary & Pending Cases": "yato dharmas tato jayah",
    "Pew Research": "aa no bhadrah kratavo yantu vishvatah",
    "Elections": "satyam eva jayate",
    "U.S. Elections": "satyam vada dharmam chara",
    "Tourism & Heritage": "atithidevo bhava",
    "Air Travel & Civil Aviation": "nabhah sprisham diptam",
    "Indian Railways": "charaiveti charaiveti",
    "Water Transport & Shipping": "sham no varunah",
    "Logistics & Freight": "karmany evadhikaras te ma phaleshu kadachana",
    "Union Budget": "sarve bhavantu sukhinah",
    "Innovation & Technology": "vidya dadati vinayam",
    "Sports": "shariram adyam khalu dharmasadhanam",
    "Cricket": "acharyadevo bhava",
    "Hockey": "uttishthata jagrata prapya varan nibodhata",
    "Football": "matrdevo bhava",
}

# Hand-written article text for the journeys group (the other groups use the generic chapter text).
JOURNEY_TEXT = {
    "Empires of Ancient India": [
        "From the democratic assemblies of the Mahajanapadas to the 5-million km² pan-Indian state of Ashoka, the silk-road synthesis of the Kushans, and the Classical Golden Age of the Guptas, this chapter maps ten ancient imperial horizons.",
        "Each era is documented with geo-referenced imperial boundaries, decisive battlefields marked with crossed swords, and authentic epigraphs in their original script and language (Sanskrit, Ashokan Brahmi, Ancient Greek, and Sangam Tamil).",
    ],
    "Indus Valley Civilisation": [
        "The Indus Valley Civilisation (c. 3300 – 1300 BCE) represents one of the foundational cradles of Afro-Eurasian urban civilisation alongside Egypt and Mesopotamia, surpassing both in geographical extent, standardized metrology, and public sanitation.",
        "Across 1.5 million square kilometres from the Oxus to the Arabian Sea, Harappan engineers pioneered orthogonal grid planning, hydraulic drainage, binary-decimal weights, and oceanic seafaring to Mesopotamia.",
    ],
    "The Indus Valley Civilisation Comprehensive Excavation Map": [
        "Comprehensive GIS excavation atlas across 49+ sites and 9 countries, Harappan urban planning, script concordance, metallurgy, maritime trade networks, and material culture.",
    ],
    "Empires of Ancient India: Dynastic Atlases, Battles & Inscriptions": [
        "Interactive geospatial atlases mapping shifting imperial frontiers, decisive battlefields, and epigraphic records in Ashokan Brahmi, Classical Sanskrit, Ancient Greek, and Sangam Tamil.",
    ],
    "Epics, Faiths & Journeys": [
        "India's oldest stories are also journeys. Rama walks from Ayodhya to Lanka and back, the Pandavas wander from Hastinapura through exile to Kurukshetra, the Buddha teaches his way from Lumbini to Kushinagar, and Guru Nanak sets out on his long udasis. This chapter puts those routes on a map and lets you walk them one stop at a time.",
        "Each stop carries a short description in our own words and a verse in the original language (Sanskrit, Pali, Prakrit or Gurmukhi) with an English translation, an exact citation and a link to the page it was checked against. Where no verse about the exact place could be verified, the stop shows a verified verse of the same text and says so.",
        "Locations are approximate: many ancient places are identified with modern sites by tradition and by scholars, and the straight-line distances are for scale, not the path actually walked.",
    ],
    "Epics: Mahabharata & Ramayana": [
        "The two epics are mapped place by place: the kingdoms of the Mahabharata war and the lands of the Ramayana, each with its ruler, its role in the story and a shloka. Switch on the route to follow Rama from Ayodhya to Lanka, or the Pandavas from Hastinapura to the Himalaya.",
        "The routes follow the narrative order of the epics and link stops that tradition identifies with present-day places; the lines show sequence, not roads.",
    ],
    "Vedic & Upanishadic Journeys": [
        "The Vedic hymns grew up in the land of the seven rivers, the Sapta Sindhu, and the tradition then moved east to the Ganga-Yamuna country, where the Brahmanas and the early Upanishads took shape. The map follows that eastward drift with a verse for each stop.",
    ],
    "Buddhist Journeys": [
        "The Buddha's life is anchored by four places that later pilgrims revered: his birth at Lumbini, his awakening at Bodh Gaya, his first sermon at Sarnath and his death at Kushinagar. A second route follows the teaching outward across Asia.",
    ],
    "Jain Journeys": [
        "Mahavira was born near Vaishali, left home at thirty, wandered for twelve years and taught for three decades before reaching liberation at Pavapuri. The route follows those places with verses from the Jain canon.",
    ],
    "Sikh Journeys": [
        "From Guru Nanak's birthplace at Talwandi to Guru Gobind Singh at Patna Sahib and Anandpur, each of the ten Gurus is tied to places that still draw pilgrims. Choose a Guru to see their route, and Guru Nanak's udasis for the longest one.",
    ],
    "Folk & Story Traditions": [
        "The Panchatantra, a Sanskrit book of animal fables, travelled from India to Persia in the sixth century, into Arabic as Kalila wa Dimna, and from there into Europe. The map follows the book's road with a verse for each stage.",
        "The Jataka tales, 547 stories of the Buddha's past lives, are set in Benares, Takkasila, Mithila and the Sivi kingdom, and were carved at Bharhut and Sanchi, painted at Ajanta and carried to Kizil, Dunhuang, Borobudur, Bagan and Sukhothai. Each stop shows a Pali gatha from the tale.",
    ],
}
JOURNEY_TEXT.update(TRADE_PARTNER_TEXT)


PUBLISHER_HOSTS = {
    "asi.nic.in": "Archaeological Survey of India",
    "worldbank.org": "World Bank",
    "mospi.gov.in": "MoSPI",
    "rbi.org.in": "Reserve Bank of India",
    "ecourts.gov.in": "National Judicial Data Grid",
    "indianrailways.gov.in": "Indian Railways Year Book",
    "shipmin.gov.in": "Ministry of Ports, Shipping & Waterways",
    "nhai.gov.in": "NHAI",
    "aai.aero": "Airports Authority of India",
    "dgca.gov.in": "DGCA",
    "fec.gov": "U.S. Federal Election Commission",
    "pewresearch.org": "Pew Research Center",
    "satp.org": "South Asia Terrorism Portal",
    "olympics.com": "International Olympic Committee",
    "paralympic.org": "International Paralympic Committee",
    "thecgf.com": "Commonwealth Games Federation",
    "ocasia.org": "Olympic Council of Asia",
    "fih.hockey": "FIH (International Hockey Federation)",
    "fifa.com": "FIFA",
    "espncricinfo.com": "ESPNcricinfo",
    "ourworldindata.org": "Our World in Data",
    "eci.gov.in": "Election Commission of India",
    "whc.unesco.org": "UNESCO World Heritage Centre",
    "pib.gov.in": "Press Information Bureau",
    "niti.gov.in": "NITI Aayog",
    "orfonline.org": "Observer Research Foundation",
    "icfs.org.uk": "International Centre for Sustainability and Futures",
    "sansad.in": "Parliament of India (Sansad)",
    "civilaviation.gov.in": "Ministry of Civil Aviation",
    "archives.gov": "U.S. National Archives",
    "siam.in": "SIAM (Society of Indian Automobile Manufacturers)",
    "icc-cricket.com": "ICC",
    "fide.com": "FIDE",
    "dpiit.gov.in": "DPIIT",
    "bwfbadminton.com": "BWF",
    "wikipedia.org": "Wikipedia",
    "indiabudget.gov.in": "Union Budget of India (Ministry of Finance)",
    "ncrb.gov.in": "National Crime Records Bureau (NCRB)",
    "sa.wikisource.org": "Wikisource (Sanskrit)",
    "suttacentral.net": "SuttaCentral",
    "sikhitothemax.org": "SikhiToTheMax",
    "sanskritdocuments.org": "Sanskrit Documents",
    "valmikiramayan.net": "Valmiki Ramayana (valmikiramayan.net)",
    "chess-results.com": "Chess-Results",
    "issf-sports.org": "ISSF (International Shooting Sport Federation)",
    "worldathletics.org": "World Athletics",
    "worldarchery.sport": "World Archery",
    "billiejeankingcup.com": "Billie Jean King Cup",
    "daviscup.com": "Davis Cup",
    "prokabaddi.com": "Pro Kabaddi League",
    "uww.org": "United World Wrestling",
    "iba.sport": "International Boxing Association",
    "iwf.sport": "International Weightlifting Federation",
}

# One display name for a publisher that series.source spells many ways; the first match wins.
# The optional URL is the publisher's own home page, used when no indicator source page can be trusted as one.
PUBLISHER_ALIASES = [(re.compile(pattern, re.I), name, home) for pattern, name, home in (
    (r"^(derived from )?world bank", "World Bank", None),
    (r"^(u\.s\. )?federal election commission", "U.S. Federal Election Commission", "https://www.fec.gov/data/browse-data/?tab=bulk-data"),
    (r"^(calculated from )?election commission of india", "Election Commission of India", "https://www.eci.gov.in/statistical-reports"),
    (r"^(reserve bank of india|rbi)\b", "Reserve Bank of India", "https://www.rbi.org.in/"),
    (r"^mospi\b", "MoSPI", "https://www.mospi.gov.in/"),
    (r"^pew research", "Pew Research Center", "https://www.pewresearch.org/global/topic/india/"),
    (r"^derived from our world in data|^our world in data", "Our World in Data", "https://ourworldindata.org/"),
    (r"^global terrorism database", "Global Terrorism Database (via Our World in Data)", "https://ourworldindata.org/terrorism"),
    (r"^(union budget|ministry of finance budget|indiabudget\.gov\.in)", "Union Budget of India (Ministry of Finance)", "https://www.indiabudget.gov.in/"),
    (r"^economic survey", "Economic Survey of India (Ministry of Finance)", "https://www.indiabudget.gov.in/economicsurvey/"),
    (r"^ncrb", "National Crime Records Bureau (NCRB)", "https://ncrb.gov.in/"),
    (r"^(asi\b|archaeological survey|archeological survey)", "Archaeological Survey of India", "https://asi.nic.in/"),
    (r"^(indian bureau of mines|ibm\b)", "Indian Bureau of Mines (IBM)", "https://ibm.gov.in/"),
    (r"^(ministry of home affairs|mha\b)", "Ministry of Home Affairs", "https://www.mha.gov.in/"),
    (r"^(ministry of defence|india defence exports|total defence production|value of indigenous defence)",
     "Ministry of Defence (Department of Defence Production)", "https://www.ddpmod.gov.in/"),
    (r"^(siam\b|society of indian automobile)", "SIAM (Society of Indian Automobile Manufacturers)", "https://www.siam.in/"),
    (r"^dpiit", "DPIIT", "https://www.dpiit.gov.in/"),
    (r"^niti aayog", "NITI Aayog", "https://www.niti.gov.in/"),
    (r"^(bse and nse|nse india|bse india)", "BSE India & NSE India", None),
    (r"^indian matrix", "Indian Matrix", "https://substack.com/@indianmatrix"),
    (r"^(sipri|stockholm international peace)", "SIPRI (Stockholm International Peace Research Institute)", "https://www.sipri.org/"),
    (r"^tushar gupta", "PolityPolicy.com (Tushar Gupta)", "https://politypolicy.com/"),
    (r"^cea\b", "Central Electricity Authority (CEA)", "https://cea.nic.in/"),
    (r"^statistics canada", "Statistics Canada (via UN Comtrade)", "https://www.statcan.gc.ca/"),
    (r"^un comtrade", "UN Comtrade", "https://comtrade.un.org/"),
    (r"^us census bureau", "U.S. Census Bureau (International Trade API)", "https://www.census.gov/foreign-trade/index.html"),
    (r"^dgci", "DGCI&S TRADESTAT", "https://tradestat.commerce.gov.in/"),
    (r"^imf\b", "IMF World Economic Outlook", "https://www.imf.org/en/Publications/WEO"),
    (r"^world nuclear association", "World Nuclear Association", "https://world-nuclear.org/"),
    (r"^usgs", "USGS Mineral Commodity Summaries", "https://www.usgs.gov/"),
    (r"^cbsa", "CBSA Customs Tariff", "https://www.cbsa-asfc.gc.ca/"),
    (r"^government of canada", "Government of Canada Critical Minerals List", "https://www.canada.ca/"),
    (r"^cameco", "Cameco", "https://www.cameco.com/"),
    (r"^prime minister of canada", "Prime Minister of Canada", "https://www.pm.gc.ca/"),
)]
REGISTRY = json.loads((ROOT / "data" / "source_publishers.json").read_text(encoding="utf-8"))["publishers"]
NON_NAME_LABELS = {"www", "com", "org", "in", "gov", "nic", "co", "net", "uk", "edu", "aero", "sport", "int", "gc", "ca"}


def _split_top_level(raw):
    parts, depth, current = [], 0, ""
    for index, char in enumerate(raw):
        depth += char == "("
        depth -= char == ")" and depth > 0
        if depth == 0 and (char == ";" or raw.startswith(" · ", index) or raw.startswith(" | ", index)):
            parts.append(current)
            current = ""
            continue
        current += char
    parts.append(current)
    return [part.strip(" ·|") for part in parts]


def _publisher(part):
    part = re.sub(r"\s*\(data/[^)]*\)", "", part).strip(" .,;")
    if not part or (part[0].islower() and not part.startswith("http")):
        return ""
    url = re.search(r"https?://([^/\s]+)", part)
    if url:
        before = part[:url.start()].strip(" ,(")
        if len(before) > 3:
            part = before
        else:
            host = url.group(1).lower().removeprefix("www.")
            repo = re.search(r"github\.com/([^/\s]+)/([^/\s#?]+)", part) if host == "github.com" else None
            if repo:
                return f"{repo[2].replace('-', ' ').title()} ({repo[1]} on GitHub)"
            return next((label for key, label in PUBLISHER_HOSTS.items() if host == key or host.endswith("." + key)), host)
    part = re.split(r",\s*Table\b|\s[-–]\s*Table\b", part, maxsplit=1)[0]
    part = re.sub(r"\s*\([^()]*\)\s*$", "", part).strip(" .,(")
    return part if len(part) > 3 and re.search(r"[A-Za-z]{3}", part) and "=" not in part else ""


def _canonical(name):
    """The display name and optional home page for a publisher, merging the ways series.source spells it."""
    return next(((label, home) for pattern, label, home in PUBLISHER_ALIASES if pattern.search(name)), (name, None))


def _host_of(url):
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def _host_belongs(host, name):
    """True when a source page on this host can fairly stand for the publisher: a known host, a registered one, or one named in it."""
    if any((host == key or host.endswith("." + key)) and label == name for key, label in PUBLISHER_HOSTS.items()):
        return True
    if any(re.search(entry["pattern"], name, re.I) and any(host == h or host.endswith("." + h) for h in entry["hosts"]) for entry in REGISTRY):
        return True
    words = re.findall(r"[a-z0-9]+", name.lower())
    initials = "".join(word[0] for word in words if word not in {"of", "and", "the", "for"})
    labels = [label.replace("-", "") for label in host.split(".") if label not in NON_NAME_LABELS and len(label) > 2]
    squashed = "".join(words)
    return any(label in words or label == initials or (len(label) > 4 and label in squashed) for label in labels)


def _publisher_link(name, home, urls):
    """A link for the publisher: its registered home page, else the root of its most-cited source host."""
    if home:
        return home
    for url, _ in urls.most_common():
        host = _host_of(url)
        if host and _host_belongs(host, name):
            parsed = urlparse(url)
            if host == "github.com":
                return "https://github.com/" + "/".join(parsed.path.strip("/").split("/")[:2])
            return f"{parsed.scheme}://{parsed.netloc}/"
    return ""


def _scan_publishers(indicators):
    """Per publisher, the series citing it, its display name, home page and the source pages those series link to."""
    counts, labels, homes, urls = Counter(), {}, {}, defaultdict(Counter)
    for indicator in indicators:
        raw = indicator.get("series", {}).get("source", "") or ""
        seen = set()
        for part in _split_top_level(raw):
            name = _publisher(part.strip())
            if not name:
                continue
            name, home = _canonical(name)
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            labels.setdefault(key, name)
            homes.setdefault(key, home)
            counts[key] += 1
            urls[key][indicator.get("source_url", "")] += 1
    return counts, labels, homes, urls


def publisher_links(indicators):
    """One link per publisher, decided across the whole catalogue so every page links a publisher to the same place."""
    counts, labels, homes, urls = _scan_publishers(indicators)
    return {key: _publisher_link(labels[key], homes[key], urls[key]) for key in counts}


def publication_sources(indicators, links, limit=30):
    """Publishers cited by a set of indicators, most-cited first: ([{name, url, series}], distinct publisher count)."""
    counts, labels, _, _ = _scan_publishers(indicators)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [{"name": labels[key], "url": links.get(key, ""), "series": count} for key, count in ranked][:limit], len(ranked)


YEAR_LABEL = re.compile(r"^(?:FY\s?|Q[1-4]\s?|H[12]\s?|[A-Za-z]{3,9}\.?\s)?((?:18|19|20)\d{2})(?:[-/–]\d{2,4})?(?:[-/ ].{0,6})?$")
CAVEAT = re.compile(
    r"\b(provisional|revised|revision|reconstruct\w*|projected|projection|forecast\w*|approximate\w*|not comparable|not an all-time|"
    r"omitted|not published|not reported|missing|residual|rebased|schematic|may differ|modelled|under-?count\w*|excluded)\b", re.I)
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'‘“A-Z0-9])")
DATA_CODE = re.compile(r"\b[A-Z]{2,}\.[A-Z0-9]{2,}\.")


def _count(number):
    return f"{number:,}"


def _cadence_bucket(frequency):
    text = (frequency or "").lower()
    if text.startswith("annual"):
        return "annual"
    if text.startswith(("monthly", "daily", "weekly", "quarterly")):
        return "monthly or more frequent"
    return "snapshot or event-based"


def _caveat_sentences(note):
    for sentence in SENTENCE_SPLIT.split((note or "").strip()):
        sentence = re.sub(r"^(\d+ of \d+ [^;.]*|India's annual series from \d{4} to \d{4}); ", "", sentence.strip())
        sentence = sentence[:1].upper() + sentence[1:]
        if (
            24 <= len(sentence) <= 240
            and CAVEAT.search(sentence)
            and "http" not in sentence
            and not DATA_CODE.search(sentence)
            and not re.match(r"(Official )?source|not published for", sentence, re.I)
        ):
            yield sentence.rstrip(".") + "."


def build_notes(indicators):
    """Reader-facing notes derived only from the series themselves: coverage, update cadence and caveats their own notes state."""
    if not indicators:
        return []
    notes, years, dated = [], [], 0
    for indicator in indicators:
        found = [int(match[1]) for label in indicator.get("series", {}).get("labels", []) if (match := YEAR_LABEL.match(str(label).strip()))]
        if found:
            dated += 1
            years += found
    if years:
        rest = len(indicators) - dated
        notes.append(
            f"Labelled reporting periods run from {min(years)} to {max(years)} across "
            + (f"all {_count(dated)} series." if not rest else f"{_count(dated)} of {_count(len(indicators))} series; the other {_count(rest)} compare categories, places or one-off snapshots.")
        )
    else:
        total = len(indicators)
        notes.append(
            "No labelled reporting periods: " + (f"these {_count(total)} series compare" if total > 1 else "this series compares")
            + " categories, places or one-off snapshots, so check each chart title for the period covered."
        )
    cadence = Counter(_cadence_bucket(indicator.get("frequency")) for indicator in indicators)
    parts = [f"{_count(count)} {label}" for label, count in cadence.most_common()]
    if len(parts) > 1:
        notes.append("Update cadence: " + ", ".join(parts[:-1]) + " and " + parts[-1] + " series.")
    elif "snapshot or event-based" not in cadence:
        total = len(indicators)
        notes.append(f"All {_count(total)} series are {next(iter(cadence))}." if total > 1 else f"This series is {next(iter(cadence))}.")
    caveats = Counter()
    for indicator in indicators:
        caveats.update(set(_caveat_sentences(indicator.get("series", {}).get("note"))))
    floor = 1 if len(indicators) <= 40 else 2
    for sentence, count in sorted(caveats.items(), key=lambda item: (-item[1], len(item[0]), item[0]))[:3]:
        if count >= floor:
            notes.append(sentence if count == 1 else f"{sentence} (noted on {_count(count)} series)")
    return notes


def build_articles(catalog):
    indicators_by_group = defaultdict(list)
    indicators_by_subgroup = defaultdict(list)
    for indicator in catalog.get("indicators", []):
        indicators_by_group[indicator.get("category", "")].append(indicator)
        indicators_by_subgroup[(indicator.get("category", ""), indicator.get("subgroup", ""))].append(indicator)
    links = publisher_links(catalog.get("indicators", []))

    groups = []
    for group_index, category in enumerate(sorted(catalog.get("categories", []), key=lambda item: item.get("order", 0))):
        subgroups = sorted(category.get("subgroups", []), key=lambda item: item.get("order", 0))
        group_indicators = indicators_by_group[category["name"]]
        verse = next((v for v in VERSES if v[1] == GROUP_VERSE.get(category["name"])), VERSES[group_index % len(VERSES)])
        names = [subgroup["name"] for subgroup in subgroups]
        sources, source_count = publication_sources(group_indicators, links)
        group_article = {
            "pattern": PATTERNS[group_index % len(PATTERNS)],
            "headline": category.get("title") or category["name"],
            "dek": category.get("description", ""),
            "paragraphs": JOURNEY_TEXT.get(category["name"]) or [
                f"This chapter brings together {len(subgroups)} catalogued lenses: {', '.join(names)}.",
                "Read the measures alongside their chart titles, reporting periods, units and source notes; no single series is a complete account of its subject.",
            ],
            "watch": "Check the period and unit on each chart, then compare related lenses without assuming their definitions or coverage are identical.",
            "sources": sources,
            "sourceCount": source_count,
            "notes": build_notes(group_indicators),
            "indicatorCount": len(group_indicators),
            "subgroupCount": len(subgroups),
            "verse": {"text": verse[0], "transliteration": verse[1], "meaning": verse[2]},
            "subgroups": [],
        }
        for subgroup_index, subgroup in enumerate(subgroups):
            subgroup_indicators = indicators_by_subgroup[(category["name"], subgroup["name"])]
            if not subgroup_indicators and "metro" in subgroup["name"].lower():
                subgroup_indicators = [item for item in catalog.get("indicators", []) if "metro" in item.get("key", "").lower()]
            subgroup_sources, subgroup_source_count = publication_sources(subgroup_indicators, links)
            group_article["subgroups"].append({
                "name": subgroup["name"],
                "headline": subgroup.get("title") or subgroup["name"],
                "dek": subgroup.get("description", ""),
                "paragraphs": get_subgroup_article_paragraphs(
                    subgroup["name"], category["name"], subgroup.get("description", ""), len(subgroup_indicators)
                ),
                "watch": "Follow each series across its reported periods and check its source note before comparing values.",
                "sources": subgroup_sources,
                "sourceCount": subgroup_source_count,
                "notes": build_notes(subgroup_indicators),
                "indicatorCount": len(subgroup_indicators),
                "pattern": PATTERNS[(group_index + (subgroup_index % (len(PATTERNS) - 1)) + 1) % len(PATTERNS)],
                **build_subgroup_article(
                    subgroup["name"], subgroup.get("description", ""), subgroup_indicators,
                    intro=(JOURNEY_TEXT.get(subgroup["name"]) or [""])[0],
                ),
                "keyNumbers": [
                    {"label": "Indicator series", "value": len(subgroup_indicators)},
                    {"label": "Named publishers", "value": subgroup_source_count},
                ],
                "verse": group_article["verse"],
            })
        groups.append({"name": category["name"], "article": group_article})
    return {"patterns": list(PATTERNS), "groups": groups}


def main():
    catalog = json.loads((ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))
    payload = json.dumps(build_articles(catalog), ensure_ascii=False, indent=2) + "\n"
    targets = (ROOT / "frontend" / "src" / "data" / "group-explainers.json",)
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8")
    print(f"Generated {len(build_articles(catalog)['groups'])} group explainers in {len(targets)} shared copies")


if __name__ == "__main__":
    main()
