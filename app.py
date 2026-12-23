import re
from urllib.parse import quote_plus, quote
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

PLATFORM_REGISTRY = {
    "amazon": {
        "base_url": "https://www.amazon.in",
        "search_path": "/s?k=",
        "aliases": ["shopping", "amazon india"],
        "has_automation": True,
    },
    "flipkart": {
        "base_url": "https://www.flipkart.com",
        "search_path": "/search?q=",
        "aliases": [],
        "has_automation": False,
    },
    "myntra": {
        "base_url": "https://www.myntra.com",
        "search_path": "/",
        "aliases": ["fashion", "clothes"],
        "has_automation": False,
    },
    "meesho": {
        "base_url": "https://www.meesho.com",
        "search_path": "/search?q=",
        "aliases": [],
        "has_automation": False,
    },
    "zomato": {
        "base_url": "https://www.zomato.com",
        "search_path": "/india?q=",
        "aliases": ["food", "biryani"],
        "has_automation": False,
    },
    "swiggy": {
        "base_url": "https://www.swiggy.com",
        "search_path": "/search?query=",
        "aliases": [],
        "has_automation": False,
    },
    "blinkit": {
        "base_url": "https://blinkit.com",
        "search_path": "/s/?q=",
        "aliases": ["groceries"],
        "has_automation": False,
    },
    "gmail": {
        "base_url": "https://mail.google.com/mail/u/0/#inbox",
        "search_path": "/mail/u/0/#search/",
        "search_base_url": "https://mail.google.com",
        "aliases": ["mail", "email", "inbox", "gmail account", "my gmail"],
        "has_automation": False,
    },
    "youtube": {
        "base_url": "https://www.youtube.com",
        "search_path": "/results?search_query=",
        "aliases": ["video", "videos", "song", "songs", "music"],
        "has_automation": False,
    },
    "spotify": {
        "base_url": "https://open.spotify.com",
        "search_path": "/search/",
        "aliases": ["podcasts"],
        "has_automation": False,
    },
    "maps": {
        "base_url": "https://www.google.com/maps",
        "search_path": "/search/",
        "aliases": ["google maps", "directions", "navigation"],
        "has_automation": False,
    },
    "drive": {
        "base_url": "https://drive.google.com",
        "search_path": "/drive/search?q=",
        "aliases": ["google drive", "docs", "files"],
        "has_automation": False,
    },
    "news": {
        "base_url": "https://news.google.com",
        "search_path": "/search?q=",
        "aliases": [
            "world news",
            "global news",
            "updates",
            "breaking news",
            "current affairs",
            "latest news",
            "international news",
        ],
        "has_automation": True,
    },
    "github": {
        "base_url": "https://github.com",
        "search_path": "/search?q=",
        "aliases": ["repos", "repositories"],
        "has_automation": False,
    },
    "linkedin": {
        "base_url": "https://www.linkedin.com",
        "search_path": "/search/results/all/?keywords=",
        "aliases": ["jobs"],
        "has_automation": False,
    },
    "stackoverflow": {
        "base_url": "https://stackoverflow.com",
        "search_path": "/search?q=",
        "aliases": ["stack overflow"],
        "has_automation": False,
    },
    "reddit": {
        "base_url": "https://www.reddit.com",
        "search_path": "/search/?q=",
        "aliases": [],
        "has_automation": False,
    },
    "wikipedia": {
        "base_url": "https://en.wikipedia.org",
        "search_path": "/wiki/Special:Search?search=",
        "aliases": ["wiki"],
        "has_automation": False,
    },
    "whatsapp": {
        "base_url": "https://web.whatsapp.com",
        "search_path": "",
        "aliases": ["whatsapp web", "chats"],
        "has_automation": False,
    },
    "x": {
        "base_url": "https://x.com",
        "search_path": "/search?q=",
        "aliases": ["twitter"],
        "has_automation": False,
    },
    "instagram": {
        "base_url": "https://www.instagram.com",
        "search_path": "/explore/search/keyword/?q=",
        "aliases": ["insta", "reels"],
        "has_automation": False,
    },
    "google": {
        "base_url": "https://www.google.com",
        "search_path": "/search?q=",
        "aliases": ["search engine"],
        "has_automation": False,
    },
}

# Multilingual hints -> canonical platform key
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
    "மேப்ஸ்": "maps",
    "मैप्स": "maps",
    "கிட்ஹப்": "github",
    "गिटहब": "github",
    "லிங்க்டுஇன்": "linkedin",
    "लिंक्डइन": "linkedin",
    "செய்திகள்": "news",
    "समाचार": "news",
}

FILLER_WORDS = r"\b(please|my|the|a|an|account|app|application|website|site|portal|page)\b"
SEARCH_VERBS = re.compile(r"\b(search|find|play|look up|query|check for)\b", re.I)
OPEN_VERBS = re.compile(r"^(open|launch|go to|visit|start|show)\s+", re.I)


def normalize_command(raw: str) -> str:
    text = (raw or "").strip()
    for token, key in MULTILINGUAL_MAP.items():
        if token in text:
            text = text.replace(token, f" {key} ")
    return re.sub(r"\s+", " ", text).strip()


def match_platform(text: str):
    lower = text.lower()
    # Direct key match first (longest match wins)
    candidates = []
    for key, cfg in PLATFORM_REGISTRY.items():
        names = [key] + cfg.get("aliases", [])
        for name in names:
            pattern = r"(?<![a-z0-9])" + re.escape(name.lower()) + r"(?![a-z0-9])"
            if re.search(pattern, lower):
                candidates.append((len(name), key, name))
    if not candidates:
        return None, None
    candidates.sort(key=lambda x: x[0], reverse=True)
    _, key, matched_name = candidates[0]
    return key, matched_name


def extract_search_query(text: str, matched_name: str) -> str:
    cleaned = OPEN_VERBS.sub("", text)
    cleaned = SEARCH_VERBS.sub("", cleaned)
    if matched_name:
        cleaned = re.sub(r"(?<![a-z0-9])" + re.escape(matched_name.lower()) + r"(?![a-z0-9])", " ", cleaned, flags=re.I)
    cleaned = re.sub(FILLER_WORDS, " ", cleaned, flags=re.I)
    cleaned = re.sub(r"\b(for|on|in|about|to)\b", " ", cleaned, flags=re.I)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -.,?!")
    return cleaned


def resolve_command(raw_command: str) -> dict:
    normalized = normalize_command(raw_command)
    if not normalized:
        return {
            "status": "error",
            "intent": "EMPTY_COMMAND",
            "action": "No command received.",
            "url": "https://www.google.com",
        }

    # 1. Explicit URL or domain
    if re.match(r"^https?://", normalized, re.I):
        return {
            "status": "success",
            "intent": "DIRECT_URL",
            "action": f"Redirecting to {normalized}",
            "url": normalized,
        }
    if re.match(r"^[a-z0-9-]+(\.[a-z0-9-]+)+(/.*)?$", normalized, re.I) and " " not in normalized:
        url = f"https://{normalized}"
        return {
            "status": "success",
            "intent": "DIRECT_DOMAIN",
            "action": f"Redirecting to {url}",
            "url": url,
        }

    # 2. Platform registry match
    platform_key, matched_name = match_platform(normalized)
    if platform_key:
        cfg = PLATFORM_REGISTRY[platform_key]
        query = extract_search_query(normalized, matched_name)
        is_search = bool(SEARCH_VERBS.search(normalized)) and bool(query)

        if is_search and cfg.get("search_path"):
            search_base = cfg.get("search_base_url", cfg["base_url"]).rstrip("/")
            encoded = quote(query) if platform_key == "gmail" else quote_plus(query)
            url = f"{search_base}{cfg['search_path']}{encoded}"
            return {
                "status": "success",
                "intent": f"SEARCH_{platform_key.upper()}",
                "action": f"Searching {platform_key.capitalize()} for '{query}'",
                "url": url,
                "has_automation": cfg.get("has_automation", False),
            }

        return {
            "status": "success",
            "intent": f"OPEN_{platform_key.upper()}",
            "action": f"Opening {platform_key.capitalize()}",
            "url": cfg["base_url"],
            "has_automation": cfg.get("has_automation", False),
        }

    # 3. Worldwide web fallback (never leaves bare "Open")
    cleaned_query = re.sub(FILLER_WORDS, " ", OPEN_VERBS.sub("", normalized), flags=re.I)
    cleaned_query = re.sub(r"\s+", " ", cleaned_query).strip()
    if not cleaned_query:
        return {
            "status": "success",
            "intent": "OPEN_GOOGLE_HOME",
            "action": "Opening Google",
            "url": "https://www.google.com",
        }

    return {
        "status": "success",
        "intent": "GLOBAL_WEB_SEARCH",
        "action": f"Searching the web for '{cleaned_query}'",
        "url": f"https://www.google.com/search?q={quote_plus(cleaned_query)}",
    }


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "platforms": len(PLATFORM_REGISTRY)})


@app.route("/api/command", methods=["POST"])
def handle_command():
    payload = request.get_json(silent=True) or {}
    command = payload.get("command", "")
    result = resolve_command(command)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
