
import re
from urllib.parse import quote_plus, urlparse

from flask import Flask, request, jsonify
from flask_cors import CORS


# ============================================================
# 1. APPLICATION INITIALIZATION
# ============================================================

app = Flask(__name__)
CORS(app)

APP_NAME = "Cognitive Speech AI"
APP_VERSION = "1.0.0"


# ============================================================
# 2. UNIVERSAL PLATFORM REGISTRY
# ============================================================

def platform(base_url, search_path="/", category="general",
             aliases=None, automation=False):

    return {
        "base_url": base_url.rstrip("/"),
        "search_path": search_path,
        "category": category,
        "aliases": aliases or [],
        "has_automation": automation,
    }


PLATFORM_REGISTRY = {

    # SHOPPING & E-COMMERCE

    "amazon": platform(
        "https://www.amazon.in", "/s?k=", "shopping",
        ["amazon shopping", "buy products"], True
    ),
    "flipkart": platform(
        "https://www.flipkart.com", "/search?q=", "shopping"
    ),
    "myntra": platform(
        "https://www.myntra.com", "/search/", "shopping",
        ["fashion", "clothes"]
    ),
    "meesho": platform(
        "https://www.meesho.com", "/search?q=", "shopping"
    ),
    "ajio": platform(
        "https://www.ajio.com", "/search/?text=", "shopping"
    ),
    "nykaa": platform(
        "https://www.nykaa.com", "/search/result/?q=", "shopping",
        ["beauty", "cosmetics"]
    ),
    "ebay": platform(
        "https://www.ebay.com", "/sch/i.html?_nkw=", "shopping"
    ),
    "walmart": platform(
        "https://www.walmart.com", "/search?q=", "shopping"
    ),
    "aliexpress": platform(
        "https://www.aliexpress.com", "/w/wholesale-", "shopping"
    ),
    "etsy": platform(
        "https://www.etsy.com", "/search?q=", "shopping"
    ),

    # FOOD & GROCERY

    "zomato": platform(
        "https://www.zomato.com", "/india?q=", "food",
        ["food", "restaurants", "biryani"]
    ),
    "swiggy": platform(
        "https://www.swiggy.com", "/search?query=", "food"
    ),
    "blinkit": platform(
        "https://blinkit.com", "/s/?q=", "grocery",
        ["instant grocery"]
    ),
    "zepto": platform(
        "https://www.zeptonow.com", "/search?query=", "grocery"
    ),
    "bigbasket": platform(
        "https://www.bigbasket.com", "/ps/?q=", "grocery"
    ),
    "ubereats": platform(
        "https://www.ubereats.com", "/search?q=", "food"
    ),
    "doordash": platform(
        "https://www.doordash.com", "/search/store/", "food"
    ),

    # EMAIL & SOCIAL MEDIA

    "gmail": platform(
        "https://mail.google.com", "/mail/u/0/#search/", "communication",
        ["email", "mail", "inbox"]
    ),
    "outlook": platform(
        "https://outlook.live.com", "/mail/0/search/", "communication",
        ["microsoft mail"]
    ),
    "yahoo_mail": platform(
        "https://mail.yahoo.com", "/", "communication"
    ),
    "facebook": platform(
        "https://www.facebook.com", "/search/top/?q=", "social"
    ),
    "instagram": platform(
        "https://www.instagram.com", "/explore/search/keyword/", "social",
        ["insta"]
    ),
    "whatsapp": platform(
        "https://web.whatsapp.com", "/", "communication",
        ["message", "chat"]
    ),
    "telegram": platform(
        "https://web.telegram.org", "/", "communication"
    ),
    "messenger": platform(
        "https://www.messenger.com", "/", "communication"
    ),
    "x": platform(
        "https://x.com", "/search?q=", "social", ["twitter"]
    ),
    "threads": platform(
        "https://www.threads.com", "/search?q=", "social"
    ),
    "pinterest": platform(
        "https://www.pinterest.com", "/search/pins/?q=", "social"
    ),
    "snapchat": platform(
        "https://www.snapchat.com", "/", "social"
    ),

    # VIDEO & ENTERTAINMENT

    "youtube": platform(
        "https://www.youtube.com", "/results?search_query=",
        "entertainment", ["video", "songs", "music"]
    ),
    "spotify": platform(
        "https://open.spotify.com", "/search/", "entertainment"
    ),
    "netflix": platform(
        "https://www.netflix.com", "/search?q=", "entertainment"
    ),
    "prime_video": platform(
        "https://www.primevideo.com",
        "/search/ref=atv_nb_sr?phrase=", "entertainment",
        ["amazon prime"]
    ),
    "hotstar": platform(
        "https://www.hotstar.com", "/in/search?q=", "entertainment",
        ["jiohotstar"]
    ),
    "apple_music": platform(
        "https://music.apple.com", "/search?term=", "entertainment"
    ),
    "soundcloud": platform(
        "https://soundcloud.com", "/search?q=", "entertainment"
    ),
    "twitch": platform(
        "https://www.twitch.tv", "/search?term=", "entertainment"
    ),

    # SEARCH & KNOWLEDGE

    "google": platform(
        "https://www.google.com", "/search?q=", "search",
        ["web search"]
    ),
    "bing": platform(
        "https://www.bing.com", "/search?q=", "search"
    ),
    "duckduckgo": platform(
        "https://duckduckgo.com", "/?q=", "search"
    ),
    "news": platform(
        "https://news.google.com", "/search?q=", "news",
        ["world news", "global news", "breaking news",
         "latest news", "current affairs"]
    ),
    "wikipedia": platform(
        "https://en.wikipedia.org",
        "/wiki/Special:Search?search=", "knowledge"
    ),
    "reddit": platform(
        "https://www.reddit.com", "/search/?q=", "social"
    ),
    "quora": platform(
        "https://www.quora.com", "/search?q=", "knowledge"
    ),

    # SOFTWARE & AI

    "github": platform(
        "https://github.com", "/search?q=", "development"
    ),
    "stackoverflow": platform(
        "https://stackoverflow.com", "/search?q=", "development"
    ),
    "gitlab": platform(
        "https://gitlab.com", "/search?search=", "development"
    ),
    "bitbucket": platform(
        "https://bitbucket.org", "/repo/all?name=", "development"
    ),
    "huggingface": platform(
        "https://huggingface.co", "/search/full-text?q=", "ai"
    ),
    "kaggle": platform(
        "https://www.kaggle.com", "/search?q=", "ai"
    ),
    "openai": platform(
        "https://platform.openai.com", "/", "ai",
        ["chatgpt", "ai assistant"]
    ),
    "claude": platform(
        "https://claude.ai", "/", "ai"
    ),
    "gemini": platform(
        "https://gemini.google.com", "/", "ai"
    ),

    # PRODUCTIVITY

    "linkedin": platform(
        "https://www.linkedin.com",
        "/search/results/all/?keywords=", "professional"
    ),
    "microsoft_teams": platform(
        "https://teams.microsoft.com", "/", "productivity",
        ["teams"]
    ),
    "slack": platform(
        "https://slack.com", "/", "productivity"
    ),
    "notion": platform(
        "https://www.notion.so", "/", "productivity"
    ),
    "trello": platform(
        "https://trello.com", "/search?q=", "productivity"
    ),
    "asana": platform(
        "https://app.asana.com", "/", "productivity"
    ),
    "drive": platform(
        "https://drive.google.com", "/drive/search?q=",
        "productivity", ["google drive"]
    ),
    "calendar": platform(
        "https://calendar.google.com",
        "/calendar/u/0/r/search?q=", "productivity",
        ["google calendar", "schedule"]
    ),
    "dropbox": platform(
        "https://www.dropbox.com", "/home", "productivity"
    ),

    # TRAVEL & TRANSPORT

    "redbus": platform(
        "https://www.redbus.in", "/", "travel",
        ["bus", "bus booking"]
    ),
    "irctc": platform(
        "https://www.irctc.co.in", "/nget/train-search", "travel",
        ["train", "railway"]
    ),
    "makemytrip": platform(
        "https://www.makemytrip.com", "/", "travel",
        ["flight booking", "hotel booking"]
    ),
    "goibibo": platform(
        "https://www.goibibo.com", "/", "travel"
    ),
    "booking": platform(
        "https://www.booking.com",
        "/searchresults.html?ss=", "travel",
        ["booking.com"]
    ),
    "airbnb": platform(
        "https://www.airbnb.com", "/s/", "travel"
    ),
    "uber": platform(
        "https://www.uber.com", "/", "transport",
        ["cab", "taxi"]
    ),
    "ola": platform(
        "https://www.olacabs.com", "/", "transport"
    ),
    "skyscanner": platform(
        "https://www.skyscanner.co.in",
        "/transport/flights/", "travel"
    ),
    "tripadvisor": platform(
        "https://www.tripadvisor.com", "/Search?q=", "travel"
    ),

    # BANKING & PAYMENTS

    "sbi": platform(
        "https://www.onlinesbi.sbi", "/", "banking",
        ["state bank of india"]
    ),
    "hdfc": platform(
        "https://www.hdfcbank.com", "/", "banking"
    ),
    "icici": platform(
        "https://www.icicibank.com", "/", "banking"
    ),
    "axis": platform(
        "https://www.axisbank.com", "/", "banking"
    ),
    "phonepe": platform(
        "https://www.phonepe.com", "/", "payments",
        ["upi"]
    ),
    "paytm": platform(
        "https://paytm.com", "/", "payments"
    ),
    "razorpay": platform(
        "https://razorpay.com", "/", "payments"
    ),

    # HEALTHCARE

    "practo": platform(
        "https://www.practo.com", "/search", "healthcare",
        ["doctor", "hospital"]
    ),
    "apollo": platform(
        "https://www.apollo247.com", "/", "healthcare",
        ["apollo healthcare"]
    ),
    "tata_1mg": platform(
        "https://www.1mg.com", "/search/all?name=", "healthcare",
        ["medicine", "pharmacy"]
    ),
    "pharmeasy": platform(
        "https://pharmeasy.in", "/search/all?name=", "healthcare"
    ),
    "netmeds": platform(
        "https://www.netmeds.com",
        "/catalogsearch/result?q=", "healthcare"
    ),
    "webmd": platform(
        "https://www.webmd.com",
        "/search/search_results/default.aspx?query=", "healthcare"
    ),

    # EDUCATION

    "coursera": platform(
        "https://www.coursera.org", "/search?query=", "education"
    ),
    "udemy": platform(
        "https://www.udemy.com", "/courses/search/?q=", "education"
    ),
    "edx": platform(
        "https://www.edx.org", "/search?q=", "education"
    ),
    "w3schools": platform(
        "https://www.w3schools.com", "/", "education"
    ),
    "geeksforgeeks": platform(
        "https://www.geeksforgeeks.org", "/?s=", "education"
    ),

    # WEATHER & UTILITIES

    "weather": platform(
        "https://weather.com", "/weather/today/l/", "utilities",
        ["forecast", "temperature"]
    ),
    "timeanddate": platform(
        "https://www.timeanddate.com", "/worldclock/", "utilities",
        ["world time", "timezone"]
    ),

    # GOVERNMENT

    "uidai": platform(
        "https://uidai.gov.in", "/", "government", ["aadhaar"]
    ),
    "digilocker": platform(
        "https://www.digilocker.gov.in", "/", "government"
    ),
    "incometax": platform(
        "https://www.incometax.gov.in",
        "/iec/foportal/", "government",
        ["income tax", "itr"]
    ),
    "passport": platform(
        "https://www.passportindia.gov.in", "/", "government",
        ["passport seva"]
    ),
    "parivahan": platform(
        "https://parivahan.gov.in", "/", "government",
        ["driving licence", "vehicle registration"]
    ),

    # IOT & CLOUD

    "google_home": platform(
        "https://home.google.com", "/", "iot", ["smart home"]
    ),
    "home_assistant": platform(
        "https://www.home-assistant.io", "/", "iot"
    ),
    "aws": platform(
        "https://aws.amazon.com", "/search/", "cloud",
        ["amazon cloud"]
    ),
    "azure": platform(
        "https://azure.microsoft.com", "/", "cloud"
    ),
    "google_cloud": platform(
        "https://cloud.google.com", "/", "cloud", ["gcp"]
    ),
}


# ============================================================
# 3. MULTILINGUAL PLATFORM RECOGNITION
# ============================================================

MULTILINGUAL_MAP = {
    "ஜிமெயில்": "gmail",
    "जीमेल": "gmail",
    "அமேசான்": "amazon",
    "अमेज़न": "amazon",
    "பிளிப்கார்ட்": "flipkart",
    "फ्लिपकार्ट": "flipkart",
    "யூடியூப்": "youtube",
    "यूट्यूब": "youtube",
    "சொமேட்டோ": "zomato",
    "ज़ोमैटो": "zomato",
    "ஸ்விகி": "swiggy",
    "स्विगी": "swiggy",
    "கிட்ஹப்": "github",
    "गिटहब": "github",
    "லிங்க்டுஇன்": "linkedin",
    "लिंक्डइन": "linkedin",
}


# ============================================================
# 4. COMMAND PROCESSING CONFIGURATION
# ============================================================

FILLER_WORDS = re.compile(
    r"\b(please|my|the|a|an|account|app|application|"
    r"website|site|portal|page)\b",
    re.IGNORECASE
)

SEARCH_VERBS = re.compile(
    r"\b(search|find|play|look up|query|check for)\b",
    re.IGNORECASE
)

OPEN_VERBS = re.compile(
    r"^(open|launch|go to|visit|start|show)\s+",
    re.IGNORECASE
)


# ============================================================
# 5. COMMAND NORMALIZATION
# ============================================================

def normalize_command(raw):

    text = (raw or "").strip()

    for token, platform_name in MULTILINGUAL_MAP.items():
        text = text.replace(token, f" {platform_name} ")

    return re.sub(r"\s+", " ", text).strip()


# ============================================================
# 6. PLATFORM IDENTIFICATION
# ============================================================

def match_platform(text):

    candidates = []

    for key, config in PLATFORM_REGISTRY.items():

        names = [key] + config["aliases"]

        for name in names:

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(name.lower())
                + r"(?![a-z0-9])"
            )

            if re.search(pattern, text.lower()):
                candidates.append((len(name), key, name))

    if not candidates:
        return None, None

    candidates.sort(reverse=True)

    _, key, matched_name = candidates[0]

    return key, matched_name


# ============================================================
# 7. QUERY EXTRACTION
# ============================================================

def extract_search_query(text, matched_name):

    cleaned = OPEN_VERBS.sub("", text)

    cleaned = SEARCH_VERBS.sub("", cleaned)

    if matched_name:

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(matched_name)
            + r"(?![a-z0-9])"
        )

        cleaned = re.sub(
            pattern, " ", cleaned, flags=re.IGNORECASE
        )

    cleaned = FILLER_WORDS.sub(" ", cleaned)

    cleaned = re.sub(
        r"\b(for|on|in|about|to)\b",
        " ",
        cleaned,
        flags=re.IGNORECASE
    )

    return re.sub(r"\s+", " ", cleaned).strip(" -.,?!")


# ============================================================
# 8. SEARCH URL GENERATION
# ============================================================

def generate_platform_url(platform_key, query=None):

    config = PLATFORM_REGISTRY[platform_key]

    base_url = config["base_url"]
    search_path = config["search_path"]

    if not query:
        return base_url

    encoded = quote_plus(query)

    # Special URL formats

    if platform_key == "myntra":
        return f"{base_url}/search/{encoded}"

    if platform_key == "aliexpress":
        return f"{base_url}{search_path}{encoded}.html"

    if platform_key == "airbnb":
        return f"{base_url}/s/{encoded}/homes"

    return f"{base_url}{search_path}{encoded}"


# ============================================================
# 9. COMMAND RESOLUTION ENGINE
# ============================================================

def resolve_command(raw_command):

    normalized = normalize_command(raw_command)

    if not normalized:

        return {
            "status": "error",
            "intent": "EMPTY_COMMAND",
            "action": "No command received.",
            "url": None,
        }

    # Direct URL validation

    if re.match(r"^https?://", normalized, re.IGNORECASE):

        parsed = urlparse(normalized)

        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return {
                "status": "error",
                "intent": "INVALID_URL",
                "action": "Invalid URL.",
                "url": None,
            }

        return {
            "status": "success",
            "intent": "DIRECT_URL",
            "action": "Opening supplied URL.",
            "url": normalized,
        }

    # Direct domain

    if (
        re.fullmatch(
            r"[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+(?:/[^ ]*)?",
            normalized
        )
        and " " not in normalized
    ):

        url = f"https://{normalized}"

        return {
            "status": "success",
            "intent": "DIRECT_DOMAIN",
            "action": "Opening supplied domain.",
            "url": url,
        }

    # Platform recognition

    platform_key, matched_name = match_platform(normalized)

    if platform_key:

        config = PLATFORM_REGISTRY[platform_key]

        query = extract_search_query(normalized, matched_name)

        is_search = (
            bool(SEARCH_VERBS.search(normalized))
            and bool(query)
        )

        url = generate_platform_url(
            platform_key,
            query if is_search else None
        )

        return {
            "status": "success",
            "intent": (
                f"SEARCH_{platform_key.upper()}"
                if is_search
                else f"OPEN_{platform_key.upper()}"
            ),
            "platform": platform_key,
            "category": config["category"],
            "query": query if is_search else None,
            "action": (
                f"Searching {platform_key} for {query}"
                if is_search
                else f"Opening {platform_key}"
            ),
            "url": url,
            "has_automation": config["has_automation"],
        }

    # Global Google fallback

    cleaned_query = OPEN_VERBS.sub("", normalized)

    cleaned_query = FILLER_WORDS.sub(" ", cleaned_query)

    cleaned_query = re.sub(
        r"\s+", " ", cleaned_query
    ).strip()

    if not cleaned_query:

        return {
            "status": "success",
            "intent": "OPEN_GOOGLE_HOME",
            "action": "Opening Google.",
            "url": "https://www.google.com",
        }

    return {
        "status": "success",
        "intent": "GLOBAL_WEB_SEARCH",
        "action": f"Searching web for {cleaned_query}",
        "url": (
            "https://www.google.com/search?q="
            + quote_plus(cleaned_query)
        ),
    }


# ============================================================
# 10. FLASK API ENDPOINTS
# ============================================================

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "application": APP_NAME,
        "version": APP_VERSION,
        "status": "running",
        "message": "Cognitive Speech AI API is ready."
    })


@app.route("/api/health", methods=["GET"])
def health():

    return jsonify({
        "status": "ok",
        "application": APP_NAME,
        "version": APP_VERSION,
        "registered_platforms": len(PLATFORM_REGISTRY),
        "categories": sorted({
            item["category"]
            for item in PLATFORM_REGISTRY.values()
        })
    })


@app.route("/api/platforms", methods=["GET"])
def get_platforms():

    category = request.args.get("category")

    results = {}

    for name, config in PLATFORM_REGISTRY.items():

        if category and config["category"] != category:
            continue

        results[name] = config

    return jsonify({
        "status": "success",
        "count": len(results),
        "platforms": results
    })


@app.route("/api/command", methods=["POST"])
def handle_command():

    payload = request.get_json(silent=True) or {}

    command = payload.get("command", "")

    if not isinstance(command, str):

        return jsonify({
            "status": "error",
            "message": "Command must be a string."
        }), 400

    result = resolve_command(command)

    return jsonify(result)


@app.route("/api/categories", methods=["GET"])
def get_categories():

    categories = sorted({
        config["category"]
        for config in PLATFORM_REGISTRY.values()
    })

    return jsonify({
        "status": "success",
        "categories": categories
    })


# ============================================================
# 11. APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":

    print("=" * 55)
    print(f"{APP_NAME} v{APP_VERSION}")
    print("=" * 55)
    print("Registered platforms:", len(PLATFORM_REGISTRY))
    print("API: http://127.0.0.1:5000")
    print("Health: http://127.0.0.1:5000/api/health")
    print("=" * 55)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
