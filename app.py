import inspect
import os
import re
from urllib.parse import quote, quote_plus

from flask import Flask, jsonify, request
from flask_cors import CORS

from config.assistant_schema import CommandRequest
from db.repository import AssistantRepository
from services.agent_router import AgentRouterimport inspect
import os
import re
import time
from urllib.parse import quote, quote_plus, urlparse

from flask import Flask, jsonify, request
from flask_cors import CORS

from config.assistant_schema import CommandRequest
from db.repository import AssistantRepository
from services.agent_router import AgentRouter

PLATFORMS = [
    {"name": "amazon", "aliases": ["amazon shopping", "buy products", "அமேசான்", "अमेज़न", "ಅಮೆಜಾನ್"], "base": "https://www.amazon.in/", "search": "/s?k="},
    {"name": "flipkart", "aliases": ["flipkart shopping"], "base": "https://www.flipkart.com/", "search": "/search?q="},
    {"name": "myntra", "aliases": ["fashion", "clothes", "clothing"], "base": "https://www.myntra.com/", "search": "/"},
    {"name": "meesho", "aliases": [], "base": "https://www.meesho.com/", "search": "/search?q="},
    {"name": "ajio", "aliases": ["fashion shopping"], "base": "https://www.ajio.com/", "search": "/search/?text="},
    {"name": "nykaa", "aliases": ["beauty", "cosmetics"], "base": "https://www.nykaa.com/", "search": "/search/result/?q="},
    {"name": "ebay", "aliases": [], "base": "https://www.ebay.com/", "search": "/sch/i.html?_nkw="},
    {"name": "walmart", "aliases": [], "base": "https://www.walmart.com/", "search": "/search?q="},
    {"name": "aliexpress", "aliases": [], "base": "https://www.aliexpress.com/", "search": "/w/wholesale-"},
    {"name": "etsy", "aliases": [], "base": "https://www.etsy.com/", "search": "/search?q="},
    {"name": "play store", "aliases": ["google play store", "google play", "playstore"], "base": "https://play.google.com/store", "search": "/search?q="},
    {"name": "zomato", "aliases": ["food", "restaurants", "biryani"], "base": "https://www.zomato.com/", "search": "/india?q="},
    {"name": "swiggy", "aliases": [], "base": "https://www.swiggy.com/", "search": "/search?query="},
    {"name": "blinkit", "aliases": ["instant grocery", "grocery delivery"], "base": "https://blinkit.com/", "search": "/s/?q="},
    {"name": "zepto", "aliases": [], "base": "https://www.zeptonow.com/", "search": "/search?query="},
    {"name": "bigbasket", "aliases": [], "base": "https://www.bigbasket.com/", "search": "/ps/?q="},
    {"name": "ubereats", "aliases": [], "base": "https://www.ubereats.com/", "search": "/search?q="},
    {"name": "doordash", "aliases": [], "base": "https://www.doordash.com/", "search": "/search/store/"},
    {"name": "gmail", "aliases": ["google mail", "email", "mail", "inbox"], "base": "https://mail.google.com/mail/u/0/", "search": "#search/"},
    {"name": "outlook", "aliases": ["microsoft mail"], "base": "https://outlook.live.com/", "search": "/mail/0/search/"},
    {"name": "yahoo_mail", "aliases": ["yahoo mail"], "base": "https://mail.yahoo.com/", "search": "/d/search/keyword="},
    {"name": "facebook", "aliases": ["fb", "முகநூல்", "फेसबुक", "ಫೇಸ್‌ಬುಕ್"], "base": "https://www.facebook.com/", "search": "/search/top/?q="},
    {"name": "instagram", "aliases": ["insta"], "base": "https://www.instagram.com/", "search": "/explore/search/keyword/?q="},
    {"name": "whatsapp", "aliases": ["whatsapp web", "message", "chat"], "base": "https://web.whatsapp.com/", "search": ""},
    {"name": "telegram", "aliases": [], "base": "https://web.telegram.org/", "search": ""},
    {"name": "messenger", "aliases": [], "base": "https://www.messenger.com/", "search": ""},
    {"name": "x", "aliases": ["twitter"], "base": "https://x.com/", "search": "/search?q="},
    {"name": "threads", "aliases": [], "base": "https://www.threads.com/", "search": "/search?q="},
    {"name": "pinterest", "aliases": [], "base": "https://www.pinterest.com/", "search": "/search/pins/?q="},
    {"name": "snapchat", "aliases": [], "base": "https://www.snapchat.com/", "search": ""},
    {"name": "youtube", "aliases": ["videos", "video", "music", "songs", "யூடியூப்", "यूट्यूब", "ಯೂಟ್ಯೂಬ್"], "base": "https://www.youtube.com/", "search": "/results?search_query="},
    {"name": "youtube tv", "aliases": ["youtube television", "youtube live tv"], "base": "https://tv.youtube.com/", "search": ""},
    {"name": "spotify", "aliases": [], "base": "https://open.spotify.com/", "search": "/search/"},
    {"name": "netflix", "aliases": [], "base": "https://www.netflix.com/", "search": "/search?q="},
    {"name": "prime_video", "aliases": ["prime video"], "base": "https://www.primevideo.com/", "search": "/search/ref=atv_nb_sr?phrase="},
    {"name": "hotstar", "aliases": ["jiohotstar"], "base": "https://www.hotstar.com/", "search": "/in/search?q="},
    {"name": "apple_music", "aliases": ["apple music"], "base": "https://music.apple.com/", "search": "/search?term="},
    {"name": "soundcloud", "aliases": [], "base": "https://soundcloud.com/", "search": "/search?q="},
    {"name": "twitch", "aliases": [], "base": "https://www.twitch.tv/", "search": "/search?term="},
    {"name": "google", "aliases": ["google search", "web search"], "base": "https://www.google.com/", "search": "/search?q="},
    {"name": "bing", "aliases": [], "base": "https://www.bing.com/", "search": "/search?q="},
    {"name": "duckduckgo", "aliases": [], "base": "https://duckduckgo.com/", "search": "/?q="},
    {"name": "news", "aliases": ["google news", "world news", "global news", "breaking news", "latest news", "current affairs"], "base": "https://news.google.com/", "search": "/search?q="},
    {"name": "wikipedia", "aliases": ["wiki"], "base": "https://en.wikipedia.org/", "search": "/wiki/Special:Search?search="},
    {"name": "reddit", "aliases": [], "base": "https://www.reddit.com/", "search": "/search/?q="},
    {"name": "quora", "aliases": [], "base": "https://www.quora.com/", "search": "/search?q="},
    {"name": "github", "aliases": [], "base": "https://github.com/", "search": "/search?q="},
    {"name": "stackoverflow", "aliases": ["stack overflow"], "base": "https://stackoverflow.com/", "search": "/search?q="},
    {"name": "gitlab", "aliases": [], "base": "https://gitlab.com/", "search": "/search?search="},
    {"name": "bitbucket", "aliases": [], "base": "https://bitbucket.org/", "search": "/repo/all?name="},
    {"name": "huggingface", "aliases": [], "base": "https://huggingface.co/", "search": "/search/full-text?q="},
    {"name": "kaggle", "aliases": [], "base": "https://www.kaggle.com/", "search": "/search?q="},
    {"name": "openai", "aliases": ["chatgpt", "ai assistant"], "base": "https://platform.openai.com/", "search": ""},
    {"name": "claude", "aliases": [], "base": "https://claude.ai/", "search": ""},
    {"name": "gemini", "aliases": [], "base": "https://gemini.google.com/", "search": ""},
    {"name": "linkedin", "aliases": [], "base": "https://www.linkedin.com/", "search": "/search/results/all/?keywords="},
    {"name": "microsoft_teams", "aliases": ["microsoft teams", "teams"], "base": "https://teams.microsoft.com/", "search": ""},
    {"name": "slack", "aliases": [], "base": "https://slack.com/", "search": ""},
    {"name": "notion", "aliases": [], "base": "https://www.notion.so/", "search": ""},
    {"name": "trello", "aliases": [], "base": "https://trello.com/", "search": "/search?q="},
    {"name": "asana", "aliases": [], "base": "https://app.asana.com/", "search": ""},
    {"name": "google maps", "aliases": ["maps", "navigation"], "base": "https://www.google.com/maps", "search": "/search/"},
    {"name": "google drive", "aliases": ["drive"], "base": "https://drive.google.com/drive/u/0/", "search": "/drive/search?q="},
    {"name": "google calendar", "aliases": ["calendar", "schedule"], "base": "https://calendar.google.com/calendar/u/0/r", "search": "/calendar/u/0/r/search?q="},
    {"name": "google meet", "aliases": ["meet"], "base": "https://meet.google.com/", "search": ""},
    {"name": "google photos", "aliases": ["photos"], "base": "https://photos.google.com/", "search": ""},
    {"name": "google docs", "aliases": ["docs"], "base": "https://docs.google.com/document/u/0/", "search": ""},
    {"name": "google sheets", "aliases": ["sheets"], "base": "https://sheets.google.com/", "search": ""},
    {"name": "dropbox", "aliases": [], "base": "https://www.dropbox.com/", "search": "/home"},
    {"name": "redbus", "aliases": ["bus", "bus booking"], "base": "https://www.redbus.in/", "search": ""},
    {"name": "irctc", "aliases": ["train", "railway"], "base": "https://www.irctc.co.in/", "search": "/nget/train-search"},
    {"name": "makemytrip", "aliases": ["flight booking", "hotel booking"], "base": "https://www.makemytrip.com/", "search": ""},
    {"name": "goibibo", "aliases": [], "base": "https://www.goibibo.com/", "search": ""},
    {"name": "booking", "aliases": ["booking.com"], "base": "https://www.booking.com/", "search": "/searchresults.html?ss="},
    {"name": "airbnb", "aliases": [], "base": "https://www.airbnb.com/", "search": "/s/"},
    {"name": "rapido", "aliases": ["bike taxi", "auto ride", "rapido bike", "ராபிடோ", "रैपिडो", "ರಾಪಿಡೊ"], "base": "https://www.rapido.bike/", "search": ""},
    {"name": "uber", "aliases": ["cab", "taxi"], "base": "https://www.uber.com/", "search": ""},
    {"name": "ola", "aliases": [], "base": "https://www.olacabs.com/", "search": ""},
    {"name": "skyscanner", "aliases": [], "base": "https://www.skyscanner.co.in/", "search": "/transport/flights/"},
    {"name": "tripadvisor", "aliases": [], "base": "https://www.tripadvisor.com/", "search": "/Search?q="},
    {"name": "sbi", "aliases": ["state bank of india"], "base": "https://www.onlinesbi.sbi/", "search": ""},
    {"name": "hdfc", "aliases": [], "base": "https://www.hdfcbank.com/", "search": ""},
    {"name": "icici", "aliases": [], "base": "https://www.icicibank.com/", "search": ""},
    {"name": "axis", "aliases": [], "base": "https://www.axisbank.com/", "search": ""},
    {"name": "phonepe", "aliases": [], "base": "https://www.phonepe.com/", "search": ""},
    {"name": "paytm", "aliases": [], "base": "https://paytm.com/", "search": ""},
    {"name": "razorpay", "aliases": [], "base": "https://razorpay.com/", "search": ""},
    {"name": "practo", "aliases": ["doctor", "hospital"], "base": "https://www.practo.com/", "search": "/search"},
    {"name": "apollo", "aliases": ["apollo healthcare"], "base": "https://www.apollo247.com/", "search": ""},
    {"name": "tata_1mg", "aliases": ["tata 1mg", "medicine", "pharmacy"], "base": "https://www.1mg.com/", "search": "/search/all?name="},
    {"name": "pharmeasy", "aliases": [], "base": "https://pharmeasy.in/", "search": "/search/all?name="},
    {"name": "netmeds", "aliases": [], "base": "https://www.netmeds.com/", "search": "/catalogsearch/result?q="},
    {"name": "webmd", "aliases": [], "base": "https://www.webmd.com/", "search": "/search/search_results/default.aspx?query="},
    {"name": "coursera", "aliases": [], "base": "https://www.coursera.org/", "search": "/search?query="},
    {"name": "udemy", "aliases": [], "base": "https://www.udemy.com/", "search": "/courses/search/?q="},
    {"name": "edx", "aliases": [], "base": "https://www.edx.org/", "search": "/search?q="},
    {"name": "w3schools", "aliases": [], "base": "https://www.w3schools.com/", "search": ""},
    {"name": "geeksforgeeks", "aliases": [], "base": "https://www.geeksforgeeks.org/", "search": "/?s="},
    {"name": "weather", "aliases": ["forecast", "temperature"], "base": "https://weather.com/", "search": "/weather/today/l/"},
    {"name": "timeanddate", "aliases": ["world time", "timezone"], "base": "https://www.timeanddate.com/", "search": "/worldclock/"},
    {"name": "uidai", "aliases": ["id verification"], "base": "https://uidai.gov.in/", "search": ""},
    {"name": "digilocker", "aliases": [], "base": "https://www.digilocker.gov.in/", "search": ""},
    {"name": "incometax", "aliases": ["income tax", "itr"], "base": "https://www.incometax.gov.in/", "search": "/iec/foportal/"},
    {"name": "passport", "aliases": ["passport seva"], "base": "https://www.passportindia.gov.in/", "search": ""},
    {"name": "parivahan", "aliases": ["driving licence", "vehicle registration"], "base": "https://parivahan.gov.in/", "search": ""},
    {"name": "google_home", "aliases": ["google home", "smart home"], "base": "https://home.google.com/", "search": ""},
    {"name": "home_assistant", "aliases": ["home assistant"], "base": "https://www.home-assistant.io/", "search": ""},
    {"name": "aws", "aliases": ["amazon cloud"], "base": "https://aws.amazon.com/", "search": "/search/"},
    {"name": "azure", "aliases": [], "base": "https://azure.microsoft.com/", "search": ""},
    {"name": "google_cloud", "aliases": ["google cloud"], "base": "https://cloud.google.com/", "search": ""},
]

NEARBY_MAP = [
    {"keys": ["school", "schools", "பள்ளி", "स्कूल", "ಶಾಲೆ", "పాఠశాల", "സ്കൂൾ", "શાળા", "স্কুল"], "q": "schools"},
    {"keys": ["college", "colleges", "university", "கல்லூரி", "कॉलेज", "ಕಾಲೇಜು", "కళాశాల", "കോളേജ്", "કોલેજ"], "q": "colleges"},
    {"keys": ["hospital", "hospitals", "clinic", "மருத்துவமனை", "अस्पताल", "ಆಸ್ಪತ್ರೆ", "ఆసుపత్రి", "ആശുപത്രി", "હોસ્પિટલ", "হাসপাতাল"], "q": "hospitals"},
    {"keys": ["medical", "pharmacy", "chemist", "medicine", "மருந்தகம்", "मेडिकल", "ಮೆಡಿಕಲ್", "మెడికల్", "മെഡിക്കൽ", "મેડિકલ"], "q": "medical shops pharmacy"},
    {"keys": ["grocery", "groceries", "supermarket", "kirana", "மளிகை", "किराना", "ಕಿರಾಣಿ", "కిరాణా", "പലചരക്ക്", "કરિયાણા"], "q": "grocery shops"},
    {"keys": ["vegetable", "vegetables", "sabzi", "mandi", "காய்கறி", "सब्जी", "ತರಕಾರಿ", "కూరగాయలు", "പച്ചക്കറി", "શાકભાજી"], "q": "vegetable markets"},
]

NEARBY_CUE_RE = re.compile(
    r"(nearby|near me|around me|அருகிலுள்ள|पास|ಹತ್ತಿರ|దగ్గరలో|സമീപത്ത്|નજીક|কাছাকাছি)|\b(?:in|at|near|around)\s+\S+",
    re.I,
)
LOC_TAIL_RE = re.compile(r"(?:^|\s)(?:in|at|near|around)\s+([^\n,?.!]{2,50})$", re.I)

OPEN_RE = re.compile(r"^(open|launch|go to|visit|start|show)\s+", re.I)
SEARCH_RE = re.compile(r"\b(search|find|play|look up|query|check for)\b", re.I)
FILLER_RE = re.compile(
    r"\b(please|my|the|a|an|account|app|application|website|site|portal|page|for|on|in|about|to)\b",
    re.I,
)


def _is_safe_http_url(url: str) -> bool:
    try:
        parsed = urlparse((url or "").strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _normalized_platforms(multilingual_map=None):
    mapping = multilingual_map or {}
    items = [{**p, "aliases": list(p.get("aliases", []))} for p in PLATFORMS]
    for alias, target_name in mapping.items():
        for p in items:
            if p["name"] == target_name and alias not in p["aliases"]:
                p["aliases"].append(alias)
    return items


def resolve_nearby_location(raw: str, area: str | None = None, coords: dict | None = None):
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text or not NEARBY_CUE_RE.search(text):
        return None

    loc_match = LOC_TAIL_RE.search(text)
    explicit_area = (
        re.sub(r"\b(please|now|today)\b", "", loc_match.group(1), flags=re.I).strip()
        if loc_match
        else ""
    )
    target_area = explicit_area or (area or "Bengaluru")
    lower = text.lower()

    for item in NEARBY_MAP:
        if any(k.lower() in lower for k in item["keys"]):
            query = quote(f"{item['q']} near {target_area}")
            suffix = (
                f"/@{coords['lat']},{coords['lon']},14z"
                if (not explicit_area and coords and "lat" in coords and "lon" in coords)
                else ""
            )
            return {
                "status": "success",
                "intent": "NEARBY_PLACES",
                "platform": "google maps",
                "query": f"{item['q']} near {target_area}",
                "action": f"Finding {item['q']} near {target_area}",
                "url": f"https://www.google.com/maps/search/{query}{suffix}",
            }
    return None


def resolve_direct_command(
    raw: str,
    multilingual_map=None,
    area: str | None = None,
    coords: dict | None = None,
) -> dict:
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text:
        return {"status": "error", "intent": "EMPTY", "platform": "", "query": "", "action": "No command received.", "url": ""}

    nearby = resolve_nearby_location(text, area=area, coords=coords)
    if nearby:
        return nearby

    url_match = re.search(r"https?://\S+", text, re.I)
    if url_match:
        u = url_match.group(0).rstrip(".,!?")
        if _is_safe_http_url(u):
            return {"status": "success", "intent": "DIRECT_URL", "platform": "url", "query": "", "action": f"Opening {u}", "url": u}

    domain_match = re.search(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+)+\.[a-z]{2,}(?:/\S*)?)\b", text, re.I)
    if domain_match and not SEARCH_RE.search(text):
        u = f"https://{domain_match.group(1).rstrip('.,!?')}"
        if _is_safe_http_url(u):
            return {"status": "success", "intent": "DIRECT_DOMAIN", "platform": "domain", "query": "", "action": f"Opening {u}", "url": u}

    lower = text.lower()
    best = None
    for p in _normalized_platforms(multilingual_map):
        for term in [p["name"]] + p.get("aliases", []):
            t = term.lower()
            if not t:
                continue
            is_ascii = bool(re.fullmatch(r"[a-z0-9._\s-]+", t))
            pattern = (
                re.compile(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", re.I)
                if is_ascii
                else re.compile(re.escape(t), re.I)
            )
            if pattern.search(lower):
                score = (len(t), 1 if t == p["name"].lower() else 0)
                if not best or score > best[0]:
                    best = (score, p, term, pattern)

    if best:
        _, p, term, term_pattern = best
        cleaned = OPEN_RE.sub("", text)
        cleaned = SEARCH_RE.sub(" ", cleaned)
        cleaned = term_pattern.sub(" ", cleaned)
        query = re.sub(
            r"^(?:\s*(?:and|please|my|the|a|an|for|on|in|about|to))+\s+",
            " ",
            cleaned,
            flags=re.I,
        )
        query = re.sub(
            r"\s+(?:please|my|account|app|application|website|site|portal|page)$",
            " ",
            query,
            flags=re.I,
        )
        query = re.sub(r"\s+", " ", query).strip(" -.,?!")
        search_prefix = p.get("search", "")
        if query and search_prefix and search_prefix != "/":
            encoded = quote(query) if p["name"] == "gmail" else quote_plus(query)
            base = p["base"].rstrip("/")
            sep = "" if search_prefix.startswith(("#", "/")) else "/"
            url = f"{base}{sep}{search_prefix}{encoded}"
            return {
                "status": "success",
                "intent": f"SEARCH_{p['name'].upper()}",
                "platform": p["name"],
                "query": query,
                "action": f"Searching {p['name']} for {query}",
                "url": url,
            }

        return {
            "status": "success",
            "intent": f"OPEN_{p['name'].upper()}",
            "platform": p["name"],
            "query": "",
            "action": f"Opening {p['name']}",
            "url": p["base"],
        }

    return {
        "status": "success",
        "intent": "GLOBAL_WEB_SEARCH",
        "platform": "google",
        "query": text,
        "action": f"Searching for {text}",
        "url": f"https://www.google.com/search?q={quote_plus(text)}",
    }


def _parse_allowed_origins() -> list[str]:
    raw = os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "https://rames-qa.github.io,http://localhost:5000,http://127.0.0.1:5000,http://localhost:5500,http://127.0.0.1:5500",
    )
    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return origins or ["*"]


app = Flask(__name__)
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": _parse_allowed_origins(),
            "methods": ["GET", "POST", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
        }
    },
)

repository = AssistantRepository()
router_params = inspect.signature(AgentRouter.__init__).parameters
router_kwargs = {
    "platforms": PLATFORMS,
    "nearby_map": NEARBY_MAP,
    "resolve_nearby_fn": resolve_nearby_location,
    "resolve_direct_fn": resolve_direct_command,
}
if "repository" in router_params:
    router_kwargs["repository"] = repository
agent_router = AgentRouter(**router_kwargs)


def _fetch_history_items(limit: int, user_key: str | None = None) -> list[dict]:
    for method_name in ("list_audit_logs", "get_history", "recent_commands", "list_history"):
        fn = getattr(repository, method_name, None)
        if not callable(fn):
            continue
        sig = inspect.signature(fn)
        kwargs = {}
        if "limit" in sig.parameters:
            kwargs["limit"] = limit
        if "user_key" in sig.parameters and user_key:
            kwargs["user_key"] = user_key
        rows = fn(**kwargs) if kwargs else fn(limit)
        if isinstance(rows, list):
            return rows
    return []


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "success",
        "application": "Cognitive Speech AI",
        "message": "API is running",
        "version": "1.1.0",
    })


@app.route("/api/health", methods=["GET", "OPTIONS"])
def health():
    if request.method == "OPTIONS":
        return ("", 204)
    db_ok = bool(getattr(repository, "postgres_enabled", False))
    ping_fn = getattr(repository, "ping", None)
    if callable(ping_fn):
        try:
            db_ok = bool(ping_fn())
        except Exception:
            db_ok = False
    return jsonify({
        "status": "ok",
        "application": "Cognitive Speech AI",
        "postgres_enabled": getattr(repository, "postgres_enabled", False),
        "db_reachable": db_ok,
    })


@app.route("/api/platforms", methods=["GET", "OPTIONS"])
def platforms():
    if request.method == "OPTIONS":
        return ("", 204)
    return jsonify({
        "status": "success",
        "count": len(PLATFORMS),
        "platforms": PLATFORMS,
    })


@app.route("/api/history", methods=["GET", "OPTIONS"])
def history():
    if request.method == "OPTIONS":
        return ("", 204)
    try:
        limit = max(1, min(int(request.args.get("limit", 25)), 100))
    except ValueError:
        limit = 25
    user_key = request.args.get("user_key") or None
    try:
        items = _fetch_history_items(limit=limit, user_key=user_key)
        return jsonify({"status": "success", "count": len(items), "items": items})
    except Exception as exc:
        return jsonify({"status": "error", "message": f"Failed to load history: {exc}", "items": []}), 500


@app.route("/api/command", methods=["POST", "OPTIONS"])
def command():
    if request.method == "OPTIONS":
        return ("", 204)

    started_at = time.monotonic()
    data = request.get_json(silent=True) or {}
    user_command = str(data.get("command", "")).strip()
    user_key = str(data.get("user_key", "default")).strip() or "default"
    mode = str(data.get("mode", "TEXT")).strip() or "TEXT"
    lang = str(data.get("lang", "en")).strip() or "en"
    confirmed = bool(data.get("confirm", False))

    if not user_command:
        return jsonify({
            "status": "error",
            "message": "Command is required",
        }), 400

    req_obj = CommandRequest(
        command=user_command,
        lang=lang,
        mode=mode,
        area=data.get("area"),
        coords=data.get("coords"),
        confirm=confirmed,
        multilingual_map=data.get("multilingual_map"),
    )
    result = agent_router.route(req_obj)

    if result.get("requires_confirmation") and result.get("confirmation_payload"):
        payload = result["confirmation_payload"]
        conf_id = repository.create_pending_confirmation(
            user_key=user_key,
            intent=result.get("intent", "UNKNOWN"),
            target=payload.get("target", ""),
            summary=payload.get("summary", result.get("action", "")),
            payload=payload,
        )
        result["confirmation_id"] = conf_id

    duration_ms = int((time.monotonic() - started_at) * 1000)
    result.setdefault("duration_ms", duration_ms)

    audit_kwargs = {
        "user_key": user_key,
        "mode": mode,
        "language": result.get("language", lang),
        "raw_command": user_command,
        "intent": result.get("intent", "UNKNOWN"),
        "status": result.get("status", "unknown"),
        "target_url": result.get("url", ""),
    }
    audit_sig = inspect.signature(repository.record_audit).parameters
    if "duration_ms" in audit_sig:
        audit_kwargs["duration_ms"] = duration_ms
    repository.record_audit(**audit_kwargs)

    return jsonify(result)


@app.route("/api/confirmations/<confirmation_id>", methods=["POST", "OPTIONS"])
def resolve_confirmation(confirmation_id: str):
    if request.method == "OPTIONS":
        return ("", 204)
    data = request.get_json(silent=True) or {}
    approved = bool(data.get("approved", False))
    record = repository.resolve_confirmation(confirmation_id, approved)
    if not record:
        return jsonify({"status": "error", "message": "Confirmation not found"}), 404
    return jsonify({"status": "success", "confirmation": record})


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    app.run(
        host=host,
        port=port,
        debug=False,
        use_reloader=False,
    )

PLATFORMS = [
    {"name": "amazon", "aliases": ["amazon shopping", "buy products", "அமேசான்", "अमेज़न", "ಅಮೆಜಾನ್"], "base": "https://www.amazon.in/", "search": "/s?k="},
    {"name": "flipkart", "aliases": ["flipkart shopping"], "base": "https://www.flipkart.com/", "search": "/search?q="},
    {"name": "myntra", "aliases": ["fashion", "clothes", "clothing"], "base": "https://www.myntra.com/", "search": "/"},
    {"name": "meesho", "aliases": [], "base": "https://www.meesho.com/", "search": "/search?q="},
    {"name": "ajio", "aliases": ["fashion shopping"], "base": "https://www.ajio.com/", "search": "/search/?text="},
    {"name": "nykaa", "aliases": ["beauty", "cosmetics"], "base": "https://www.nykaa.com/", "search": "/search/result/?q="},
    {"name": "ebay", "aliases": [], "base": "https://www.ebay.com/", "search": "/sch/i.html?_nkw="},
    {"name": "walmart", "aliases": [], "base": "https://www.walmart.com/", "search": "/search?q="},
    {"name": "aliexpress", "aliases": [], "base": "https://www.aliexpress.com/", "search": "/w/wholesale-"},
    {"name": "etsy", "aliases": [], "base": "https://www.etsy.com/", "search": "/search?q="},
    {"name": "play store", "aliases": ["google play store", "google play", "playstore"], "base": "https://play.google.com/store", "search": "/search?q="},
    {"name": "zomato", "aliases": ["food", "restaurants", "biryani"], "base": "https://www.zomato.com/", "search": "/india?q="},
    {"name": "swiggy", "aliases": [], "base": "https://www.swiggy.com/", "search": "/search?query="},
    {"name": "blinkit", "aliases": ["instant grocery", "grocery delivery"], "base": "https://blinkit.com/", "search": "/s/?q="},
    {"name": "zepto", "aliases": [], "base": "https://www.zeptonow.com/", "search": "/search?query="},
    {"name": "bigbasket", "aliases": [], "base": "https://www.bigbasket.com/", "search": "/ps/?q="},
    {"name": "ubereats", "aliases": [], "base": "https://www.ubereats.com/", "search": "/search?q="},
    {"name": "doordash", "aliases": [], "base": "https://www.doordash.com/", "search": "/search/store/"},
    {"name": "gmail", "aliases": ["google mail", "email", "mail", "inbox"], "base": "https://mail.google.com/mail/u/0/", "search": "#search/"},
    {"name": "outlook", "aliases": ["microsoft mail"], "base": "https://outlook.live.com/", "search": "/mail/0/search/"},
    {"name": "yahoo_mail", "aliases": ["yahoo mail"], "base": "https://mail.yahoo.com/", "search": "/d/search/keyword="},
    {"name": "facebook", "aliases": ["fb", "முகநூல்", "फेसबुक", "ಫೇಸ್‌ಬುಕ್"], "base": "https://www.facebook.com/", "search": "/search/top/?q="},
    {"name": "instagram", "aliases": ["insta"], "base": "https://www.instagram.com/", "search": "/explore/search/keyword/?q="},
    {"name": "whatsapp", "aliases": ["whatsapp web", "message", "chat"], "base": "https://web.whatsapp.com/", "search": ""},
    {"name": "telegram", "aliases": [], "base": "https://web.telegram.org/", "search": ""},
    {"name": "messenger", "aliases": [], "base": "https://www.messenger.com/", "search": ""},
    {"name": "x", "aliases": ["twitter"], "base": "https://x.com/", "search": "/search?q="},
    {"name": "threads", "aliases": [], "base": "https://www.threads.com/", "search": "/search?q="},
    {"name": "pinterest", "aliases": [], "base": "https://www.pinterest.com/", "search": "/search/pins/?q="},
    {"name": "snapchat", "aliases": [], "base": "https://www.snapchat.com/", "search": ""},
    {"name": "youtube", "aliases": ["videos", "video", "music", "songs", "யூடியூப்", "यूट्यूब", "ಯೂಟ್ಯೂಬ್"], "base": "https://www.youtube.com/", "search": "/results?search_query="},
    {"name": "youtube tv", "aliases": ["youtube television", "youtube live tv"], "base": "https://tv.youtube.com/", "search": ""},
    {"name": "spotify", "aliases": [], "base": "https://open.spotify.com/", "search": "/search/"},
    {"name": "netflix", "aliases": [], "base": "https://www.netflix.com/", "search": "/search?q="},
    {"name": "prime_video", "aliases": ["prime video"], "base": "https://www.primevideo.com/", "search": "/search/ref=atv_nb_sr?phrase="},
    {"name": "hotstar", "aliases": ["jiohotstar"], "base": "https://www.hotstar.com/", "search": "/in/search?q="},
    {"name": "apple_music", "aliases": ["apple music"], "base": "https://music.apple.com/", "search": "/search?term="},
    {"name": "soundcloud", "aliases": [], "base": "https://soundcloud.com/", "search": "/search?q="},
    {"name": "twitch", "aliases": [], "base": "https://www.twitch.tv/", "search": "/search?term="},
    {"name": "google", "aliases": ["google search", "web search"], "base": "https://www.google.com/", "search": "/search?q="},
    {"name": "bing", "aliases": [], "base": "https://www.bing.com/", "search": "/search?q="},
    {"name": "duckduckgo", "aliases": [], "base": "https://duckduckgo.com/", "search": "/?q="},
    {"name": "news", "aliases": ["google news", "world news", "global news", "breaking news", "latest news", "current affairs"], "base": "https://news.google.com/", "search": "/search?q="},
    {"name": "wikipedia", "aliases": ["wiki"], "base": "https://en.wikipedia.org/", "search": "/wiki/Special:Search?search="},
    {"name": "reddit", "aliases": [], "base": "https://www.reddit.com/", "search": "/search/?q="},
    {"name": "quora", "aliases": [], "base": "https://www.quora.com/", "search": "/search?q="},
    {"name": "github", "aliases": [], "base": "https://github.com/", "search": "/search?q="},
    {"name": "stackoverflow", "aliases": ["stack overflow"], "base": "https://stackoverflow.com/", "search": "/search?q="},
    {"name": "gitlab", "aliases": [], "base": "https://gitlab.com/", "search": "/search?search="},
    {"name": "bitbucket", "aliases": [], "base": "https://bitbucket.org/", "search": "/repo/all?name="},
    {"name": "huggingface", "aliases": [], "base": "https://huggingface.co/", "search": "/search/full-text?q="},
    {"name": "kaggle", "aliases": [], "base": "https://www.kaggle.com/", "search": "/search?q="},
    {"name": "openai", "aliases": ["chatgpt", "ai assistant"], "base": "https://platform.openai.com/", "search": ""},
    {"name": "claude", "aliases": [], "base": "https://claude.ai/", "search": ""},
    {"name": "gemini", "aliases": [], "base": "https://gemini.google.com/", "search": ""},
    {"name": "linkedin", "aliases": [], "base": "https://www.linkedin.com/", "search": "/search/results/all/?keywords="},
    {"name": "microsoft_teams", "aliases": ["microsoft teams", "teams"], "base": "https://teams.microsoft.com/", "search": ""},
    {"name": "slack", "aliases": [], "base": "https://slack.com/", "search": ""},
    {"name": "notion", "aliases": [], "base": "https://www.notion.so/", "search": ""},
    {"name": "trello", "aliases": [], "base": "https://trello.com/", "search": "/search?q="},
    {"name": "asana", "aliases": [], "base": "https://app.asana.com/", "search": ""},
    {"name": "google maps", "aliases": ["maps", "navigation"], "base": "https://www.google.com/maps", "search": "/search/"},
    {"name": "google drive", "aliases": ["drive"], "base": "https://drive.google.com/drive/u/0/", "search": "/drive/search?q="},
    {"name": "google calendar", "aliases": ["calendar", "schedule"], "base": "https://calendar.google.com/calendar/u/0/r", "search": "/calendar/u/0/r/search?q="},
    {"name": "google meet", "aliases": ["meet"], "base": "https://meet.google.com/", "search": ""},
    {"name": "google photos", "aliases": ["photos"], "base": "https://photos.google.com/", "search": ""},
    {"name": "google docs", "aliases": ["docs"], "base": "https://docs.google.com/document/u/0/", "search": ""},
    {"name": "google sheets", "aliases": ["sheets"], "base": "https://sheets.google.com/", "search": ""},
    {"name": "dropbox", "aliases": [], "base": "https://www.dropbox.com/", "search": "/home"},
    {"name": "redbus", "aliases": ["bus", "bus booking"], "base": "https://www.redbus.in/", "search": ""},
    {"name": "irctc", "aliases": ["train", "railway"], "base": "https://www.irctc.co.in/", "search": "/nget/train-search"},
    {"name": "makemytrip", "aliases": ["flight booking", "hotel booking"], "base": "https://www.makemytrip.com/", "search": ""},
    {"name": "goibibo", "aliases": [], "base": "https://www.goibibo.com/", "search": ""},
    {"name": "booking", "aliases": ["booking.com"], "base": "https://www.booking.com/", "search": "/searchresults.html?ss="},
    {"name": "airbnb", "aliases": [], "base": "https://www.airbnb.com/", "search": "/s/"},
    {"name": "rapido", "aliases": ["bike taxi", "auto ride", "rapido bike", "ராபிடோ", "रैपिडो", "ರಾಪಿಡೊ"], "base": "https://www.rapido.bike/", "search": ""},
    {"name": "uber", "aliases": ["cab", "taxi"], "base": "https://www.uber.com/", "search": ""},
    {"name": "ola", "aliases": [], "base": "https://www.olacabs.com/", "search": ""},
    {"name": "skyscanner", "aliases": [], "base": "https://www.skyscanner.co.in/", "search": "/transport/flights/"},
    {"name": "tripadvisor", "aliases": [], "base": "https://www.tripadvisor.com/", "search": "/Search?q="},
    {"name": "sbi", "aliases": ["state bank of india"], "base": "https://www.onlinesbi.sbi/", "search": ""},
    {"name": "hdfc", "aliases": [], "base": "https://www.hdfcbank.com/", "search": ""},
    {"name": "icici", "aliases": [], "base": "https://www.icicibank.com/", "search": ""},
    {"name": "axis", "aliases": [], "base": "https://www.axisbank.com/", "search": ""},
    {"name": "phonepe", "aliases": [], "base": "https://www.phonepe.com/", "search": ""},
    {"name": "paytm", "aliases": [], "base": "https://paytm.com/", "search": ""},
    {"name": "razorpay", "aliases": [], "base": "https://razorpay.com/", "search": ""},
    {"name": "practo", "aliases": ["doctor", "hospital"], "base": "https://www.practo.com/", "search": "/search"},
    {"name": "apollo", "aliases": ["apollo healthcare"], "base": "https://www.apollo247.com/", "search": ""},
    {"name": "tata_1mg", "aliases": ["tata 1mg", "medicine", "pharmacy"], "base": "https://www.1mg.com/", "search": "/search/all?name="},
    {"name": "pharmeasy", "aliases": [], "base": "https://pharmeasy.in/", "search": "/search/all?name="},
    {"name": "netmeds", "aliases": [], "base": "https://www.netmeds.com/", "search": "/catalogsearch/result?q="},
    {"name": "webmd", "aliases": [], "base": "https://www.webmd.com/", "search": "/search/search_results/default.aspx?query="},
    {"name": "coursera", "aliases": [], "base": "https://www.coursera.org/", "search": "/search?query="},
    {"name": "udemy", "aliases": [], "base": "https://www.udemy.com/", "search": "/courses/search/?q="},
    {"name": "edx", "aliases": [], "base": "https://www.edx.org/", "search": "/search?q="},
    {"name": "w3schools", "aliases": [], "base": "https://www.w3schools.com/", "search": ""},
    {"name": "geeksforgeeks", "aliases": [], "base": "https://www.geeksforgeeks.org/", "search": "/?s="},
    {"name": "weather", "aliases": ["forecast", "temperature"], "base": "https://weather.com/", "search": "/weather/today/l/"},
    {"name": "timeanddate", "aliases": ["world time", "timezone"], "base": "https://www.timeanddate.com/", "search": "/worldclock/"},
    {"name": "uidai", "aliases": ["id verification"], "base": "https://uidai.gov.in/", "search": ""},
    {"name": "digilocker", "aliases": [], "base": "https://www.digilocker.gov.in/", "search": ""},
    {"name": "incometax", "aliases": ["income tax", "itr"], "base": "https://www.incometax.gov.in/", "search": "/iec/foportal/"},
    {"name": "passport", "aliases": ["passport seva"], "base": "https://www.passportindia.gov.in/", "search": ""},
    {"name": "parivahan", "aliases": ["driving licence", "vehicle registration"], "base": "https://parivahan.gov.in/", "search": ""},
    {"name": "google_home", "aliases": ["google home", "smart home"], "base": "https://home.google.com/", "search": ""},
    {"name": "home_assistant", "aliases": ["home assistant"], "base": "https://www.home-assistant.io/", "search": ""},
    {"name": "aws", "aliases": ["amazon cloud"], "base": "https://aws.amazon.com/", "search": "/search/"},
    {"name": "azure", "aliases": [], "base": "https://azure.microsoft.com/", "search": ""},
    {"name": "google_cloud", "aliases": ["google cloud"], "base": "https://cloud.google.com/", "search": ""},
]

NEARBY_MAP = [
    {"keys": ["school", "schools", "பள்ளி", "स्कूल", "ಶಾಲೆ", "పాఠశాల", "സ്കൂൾ", "શાળા", "স্কুল"], "q": "schools"},
    {"keys": ["college", "colleges", "university", "கல்லூரி", "कॉलेज", "ಕಾಲೇಜು", "కళాశాల", "കോളേജ്", "કોલેજ"], "q": "colleges"},
    {"keys": ["hospital", "hospitals", "clinic", "மருத்துவமனை", "अस्पताल", "ಆಸ್ಪತ್ರೆ", "ఆసుపత్రి", "ആശുപത്രി", "હોસ્પિટલ", "হাসপাতাল"], "q": "hospitals"},
    {"keys": ["medical", "pharmacy", "chemist", "medicine", "மருந்தகம்", "मेडिकल", "ಮೆಡಿಕಲ್", "మెడికల్", "മെഡിക്കൽ", "મેડિકલ"], "q": "medical shops pharmacy"},
    {"keys": ["grocery", "groceries", "supermarket", "kirana", "மளிகை", "किराना", "ಕಿರಾಣಿ", "కిరాణా", "പലചരക്ക്", "કરિયાણા"], "q": "grocery shops"},
    {"keys": ["vegetable", "vegetables", "sabzi", "mandi", "காய்கறி", "सब्जी", "ತರಕಾರಿ", "కూరగాయలు", "പച്ചക്കറി", "શાકભાજી"], "q": "vegetable markets"},
]

NEARBY_CUE_RE = re.compile(
    r"(nearby|near me|around me|அருகிலுள்ள|पास|ಹತ್ತಿರ|దగ్గరలో|സമീപത്ത്|નજીક|কাছাকাছি)|\b(?:in|at|near|around)\s+\S+",
    re.I,
)
LOC_TAIL_RE = re.compile(r"(?:^|\s)(?:in|at|near|around)\s+([^\n,?.!]{2,50})$", re.I)

OPEN_RE = re.compile(r"^(open|launch|go to|visit|start|show)\s+", re.I)
SEARCH_RE = re.compile(r"\b(search|find|play|look up|query|check for)\b", re.I)
FILLER_RE = re.compile(
    r"\b(please|my|the|a|an|account|app|application|website|site|portal|page|for|on|in|about|to)\b",
    re.I,
)


def _normalized_platforms(multilingual_map=None):
    mapping = multilingual_map or {}
    items = [{**p, "aliases": list(p.get("aliases", []))} for p in PLATFORMS]
    for alias, target_name in mapping.items():
        for p in items:
            if p["name"] == target_name and alias not in p["aliases"]:
                p["aliases"].append(alias)
    return items


def resolve_nearby_location(raw: str, area: str | None = None, coords: dict | None = None):
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text or not NEARBY_CUE_RE.search(text):
        return None

    loc_match = LOC_TAIL_RE.search(text)
    explicit_area = (
        re.sub(r"\b(please|now|today)\b", "", loc_match.group(1), flags=re.I).strip()
        if loc_match
        else ""
    )
    target_area = explicit_area or (area or "India")
    lower = text.lower()

    for item in NEARBY_MAP:
        if any(k.lower() in lower for k in item["keys"]):
            query = quote(f"{item['q']} near {target_area}")
            suffix = (
                f"/@{coords['lat']},{coords['lon']},14z"
                if (not explicit_area and coords and "lat" in coords and "lon" in coords)
                else ""
            )
            return {
                "status": "success",
                "intent": "NEARBY_PLACES",
                "action": f"Finding {item['q']} near {target_area}",
                "url": f"https://www.google.com/maps/search/{query}{suffix}",
            }
    return None


def resolve_direct_command(
    raw: str,
    multilingual_map=None,
    area: str | None = None,
    coords: dict | None = None,
) -> dict:
    text = re.sub(r"\s+", " ", (raw or "").strip())
    if not text:
        return {"status": "error", "intent": "EMPTY", "action": "No command received.", "url": ""}

    nearby = resolve_nearby_location(text, area=area, coords=coords)
    if nearby:
        return nearby

    url_match = re.search(r"https?://\S+", text, re.I)
    if url_match:
        u = url_match.group(0).rstrip(".,!?")
        return {"status": "success", "intent": "DIRECT_URL", "action": f"Opening {u}", "url": u}

    domain_match = re.search(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+)+\.[a-z]{2,}(?:/\S*)?)\b", text, re.I)
    if domain_match and not SEARCH_RE.search(text):
        u = f"https://{domain_match.group(1).rstrip('.,!?')}"
        return {"status": "success", "intent": "DIRECT_DOMAIN", "action": f"Opening {u}", "url": u}

    lower = text.lower()
    best = None
    for p in _normalized_platforms(multilingual_map):
        for term in [p["name"]] + p.get("aliases", []):
            t = term.lower()
            if not t:
                continue
            is_ascii = bool(re.fullmatch(r"[a-z0-9._\s-]+", t))
            matched = (
                re.search(rf"(^|[^a-z0-9]){re.escape(t)}([^a-z0-9]|$)", lower)
                if is_ascii
                else re.search(re.escape(t), lower)
            )
            if matched:
                score = (len(t), 1 if t == p["name"].lower() else 0)
                if not best or score > best[0]:
                    best = (score, p, term)

    if best:
        _, p, term = best
        cleaned = OPEN_RE.sub("", text)
        cleaned = SEARCH_RE.sub("", cleaned)
        cleaned = re.sub(re.escape(term), " ", cleaned, flags=re.I)
        query = re.sub(
            r"^(?:\s*(?:please|my|the|a|an|for|on|in|about|to))+\s+",
            " ",
            cleaned,
            flags=re.I,
        )
        query = re.sub(
            r"\s+(?:please|my|account|app|application|website|site|portal|page)$",
            " ",
            query,
            flags=re.I,
        )
        query = re.sub(r"\s+", " ", query).strip(" -.,?!")
        search_prefix = p.get("search", "")
        if query and search_prefix and search_prefix != "/":
            encoded = quote(query) if p["name"] == "gmail" else quote_plus(query)
            base = p["base"].rstrip("/")
            sep = "" if search_prefix.startswith(("#", "/")) else "/"
            url = f"{base}{sep}{search_prefix}{encoded}"
            return {
                "status": "success",
                "intent": f"SEARCH_{p['name'].upper()}",
                "action": f"Searching {p['name']} for {query}",
                "url": url,
            }

        return {
            "status": "success",
            "intent": f"OPEN_{p['name'].upper()}",
            "action": f"Opening {p['name']}",
            "url": p["base"],
        }

    bare = OPEN_RE.sub("", text)
    bare = FILLER_RE.sub(" ", bare)
    bare = re.sub(r"\s+", "", bare).lower()
    if bare and re.fullmatch(r"[a-z0-9-]{2,30}", bare):
        return {
            "status": "success",
            "intent": "GUESS_DOMAIN",
            "action": f"Opening https://{bare}.com",
            "url": f"https://{bare}.com",
        }

    return {
        "status": "success",
        "intent": "GLOBAL_WEB_SEARCH",
        "action": f"Searching for {text}",
        "url": f"https://www.google.com/search?q={quote_plus(text)}",
    }


def _parse_allowed_origins() -> list[str]:
    raw = os.getenv("CORS_ALLOWED_ORIGINS", "https://rames-qa.github.io,http://localhost:5000,http://127.0.0.1:5000")
    origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
    return origins or ["*"]


app = Flask(__name__)
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": _parse_allowed_origins(),
            "methods": ["GET", "POST", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
        }
    },
)

repository = AssistantRepository()
router_params = inspect.signature(AgentRouter.__init__).parameters
router_kwargs = {
    "platforms": PLATFORMS,
    "nearby_map": NEARBY_MAP,
    "resolve_nearby_fn": resolve_nearby_location,
    "resolve_direct_fn": resolve_direct_command,
}
if "repository" in router_params:
    router_kwargs["repository"] = repository
agent_router = AgentRouter(**router_kwargs)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "success",
        "application": "Cognitive Speech AI",
        "message": "API is running",
        "version": "1.0.0",
    })


@app.route("/api/health", methods=["GET", "OPTIONS"])
def health():
    if request.method == "OPTIONS":
        return ("", 204)
    return jsonify({
        "status": "ok",
        "application": "Cognitive Speech AI",
        "postgres_enabled": repository.postgres_enabled,
    })


@app.route("/api/platforms", methods=["GET", "OPTIONS"])
def platforms():
    if request.method == "OPTIONS":
        return ("", 204)
    return jsonify({
        "status": "success",
        "count": len(PLATFORMS),
        "platforms": PLATFORMS,
    })


@app.route("/api/command", methods=["POST", "OPTIONS"])
def command():
    if request.method == "OPTIONS":
        return ("", 204)

    data = request.get_json(silent=True) or {}
    user_command = str(data.get("command", "")).strip()
    user_key = str(data.get("user_key", "default")).strip() or "default"
    mode = str(data.get("mode", "TEXT")).strip() or "TEXT"
    lang = str(data.get("lang", "en")).strip() or "en"
    confirmed = bool(data.get("confirm", False))

    if not user_command:
        return jsonify({
            "status": "error",
            "message": "Command is required",
        }), 400

    req_obj = CommandRequest(
        command=user_command,
        lang=lang,
        mode=mode,
        area=data.get("area"),
        coords=data.get("coords"),
        confirm=confirmed,
        multilingual_map=data.get("multilingual_map"),
    )
    result = agent_router.route(req_obj)

    if result.get("requires_confirmation") and result.get("confirmation_payload"):
        payload = result["confirmation_payload"]
        conf_id = repository.create_pending_confirmation(
            user_key=user_key,
            intent=result.get("intent", "UNKNOWN"),
            target=payload.get("target", ""),
            summary=payload.get("summary", result.get("action", "")),
            payload=payload,
        )
        result["confirmation_id"] = conf_id

    repository.record_audit(
        user_key=user_key,
        mode=mode,
        language=result.get("language", lang),
        raw_command=user_command,
        intent=result.get("intent", "UNKNOWN"),
        status=result.get("status", "unknown"),
        target_url=result.get("url", ""),
    )
    return jsonify(result)


@app.route("/api/confirmations/<confirmation_id>", methods=["POST", "OPTIONS"])
def resolve_confirmation(confirmation_id: str):
    if request.method == "OPTIONS":
        return ("", 204)
    data = request.get_json(silent=True) or {}
    approved = bool(data.get("approved", False))
    record = repository.resolve_confirmation(confirmation_id, approved)
    if not record:
        return jsonify({"status": "error", "message": "Confirmation not found"}), 404
    return jsonify({"status": "success", "confirmation": record})


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    app.run(
        host=host,
        port=port,
        debug=False,
        use_reloader=False,
    )
