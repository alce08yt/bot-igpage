"""HRTZ CULTURE bot: hard house / trance news as an editorial carousel: headline, summary, verified quote (only if real), context detail (only if useful), source + question.
Every page has a photo from the news or a sober graphic. A small JSON "dossier" (slide texts, images, sources, quote link) is saved next to the images.
Run: python bot.py   (publishes only if config.json has "pubblica": true)
All text on the images and in the caption is in English.
"""
import json, os, re, io, time, base64, hashlib, html, random, datetime as dt
from urllib.parse import urlparse, parse_qs, quote_plus
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageStat

BASE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
HIST_PATH = os.path.join(BASE, "data", "history.json")
FACTS_PATH = os.path.join(BASE, "data", "facts.json")   # optional: your own curiosities (fallback)
OUT_DIR = os.path.join(BASE, "docs", "cards")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
FONT_REG = ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]
FONT_BOLD = ["/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]
S = 1080                      # square post, like the HRTZ template
PURPLE = (150, 90, 235)       # frame and accents (from the template)
WHITE = (240, 238, 245)
GREY = (160, 158, 172)
LOGO_B64 = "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"


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


FONT_URLS = {   # Russo One (angular, heavy: headlines) + Chakra Petch (techno, readable: body text). Open licence (OFL), from Google Fonts on GitHub.
    "RussoOne-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/russoone/RussoOne-Regular.ttf",
    "ChakraPetch-Regular.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/chakrapetch/ChakraPetch-Regular.ttf",
}
FONT_DIR = os.path.join(BASE, "assets", "fonts")
_FONT_CACHE = {}


def ensure_fonts():
    """Downloads the two theme fonts once (kept in assets/fonts). If it fails, the old fonts are used and the log says so."""
    os.makedirs(FONT_DIR, exist_ok=True)
    ok = True
    for name, url in FONT_URLS.items():
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p) and os.path.getsize(p) > 20000:
            continue
        try:
            r = requests.get(url, headers=UA, timeout=25)
            if r.status_code == 200 and len(r.content) > 20000:
                open(p, "wb").write(r.content)
            else:
                ok = False
        except Exception as e:
            ok = False
            print("Font download failed:", str(e)[:80])
    print("Fonts:", "Russo One + Chakra Petch" if ok else "NOT downloaded, using the fallback fonts")
    return ok


def page_handle():
    """Instagram username of the page (no @). Set "handle_ig" in config.json if it differs from the page name."""
    return (CFG.get("handle_ig") or CFG["nome_pagina"].replace(" ", "")).strip().lstrip("@").lower()


def font(size, bold=False):
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    theme = os.path.join(FONT_DIR, "RussoOne-Regular.ttf" if bold else "ChakraPetch-Regular.ttf")
    for f in [theme] + (FONT_BOLD if bold else FONT_REG):
        if os.path.exists(f):
            try:
                _FONT_CACHE[key] = ImageFont.truetype(f, size)
                return _FONT_CACHE[key]
            except Exception:
                continue
    return ImageFont.load_default()


_ODD = {"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2212": "-", "\u202f": " ", "\u2009": " ", "\u200a": " ", "\u2007": " ", "\u2008": " ",
        "\u200b": "", "\u200c": "", "\u200d": "", "\u2060": "", "\ufeff": "", "\u00ad": "", "\u2192": "->"}


def glyph_safe(x):
    """The slide fonts have no glyph for the non-breaking hyphen, thin spaces and similar characters (they would show as empty boxes): replace them. Works on text, lists and dicts."""
    if isinstance(x, str):
        return "".join(_ODD.get(c, c) for c in x)
    if isinstance(x, list):
        return [glyph_safe(i) for i in x]
    if isinstance(x, dict):
        return {k: glyph_safe(v) for k, v in x.items()}
    return x


def clean(t):
    t = re.sub(r"<[^>]+>", " ", t or "")     # tags become spaces, so "<a>The Portal</a>," leaves " The Portal ," behind: fixed below
    t = html.unescape(t)
    t = re.sub(r"\s+", " ", glyph_safe(t)).strip()
    t = re.sub(r"([\u2018\u201c]) ([^\u2018\u2019\u201c\u201d]{1,80}?) \1", lambda m: m.group(1) + m.group(2) + {"\u2018": "\u2019", "\u201c": "\u201d"}[m.group(1)], t)
    t = re.sub(r"([\u2018\u201c(\[]) +", r"\1", t)
    t = re.sub(r" +([\u2019\u201d)\],.;:!?])", r"\1", t)
    return t


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"
_GEM = {"model": None}


def gemini_models(key):
    """Flash models this key can really use, newest first (Google retires old ones: gemini-2.5-flash gives 404 now)."""
    r = requests.get(GEMINI_URL + "/models", params={"key": key, "pageSize": 200}, timeout=30)
    r.raise_for_status()
    found = []
    for m in r.json().get("models", []):
        n = m.get("name", "").replace("models/", "")
        mm = re.fullmatch(r"gemini-(\d+(?:\.\d+)?)-flash", n)   # plain flash only: no lite / preview / image / tts / live
        if mm and "generateContent" in m.get("supportedGenerationMethods", []):
            found.append((float(mm.group(1)), n))
    return [n for _, n in sorted(found, reverse=True)]


def _gem_extras(model):
    """New Gemini models 'think' before answering, which can take minutes: ask for the lightest thinking."""
    if "2.5" in model:
        return {"thinkingConfig": {"thinkingBudget": 0}}
    if re.search(r"gemini-(\d+)", model) and int(re.search(r"gemini-(\d+)", model).group(1)) >= 3:
        return {"thinkingConfig": {"thinkingLevel": "low"}}
    return {}


def _gem_call(model, params, timeout, json):
    """One request to one model. If the model refuses an option (HTTP 400) the options are removed one by one."""
    url = "%s/models/%s:generateContent" % (GEMINI_URL, model)
    cfg0 = dict((json or {}).get("generationConfig", {}))
    variants = [dict(cfg0, **_gem_extras(model))]
    if "temperature" in cfg0:
        variants.append({k: v for k, v in variants[0].items() if k != "temperature"})
    variants.append({k: v for k, v in cfg0.items() if k not in ("temperature", "thinkingConfig")})
    seen, r = [], None
    for cfg in variants:
        if cfg in seen:
            continue
        seen.append(cfg)
        r = requests.post(url, params=params, timeout=timeout, json=dict(json, generationConfig=cfg) if cfg or "generationConfig" in json else json)
        if r.status_code != 400:
            break
    return r


def gemini_post(params=None, timeout=40, json=None):
    """One place for every Gemini call. The first call looks for a model that really answers (config model, then the newest flash
    models the key can use, then 'gemini-flash-latest'), testing each with a tiny question and a short timeout. Models that are
    retired (404), overloaded (429/5xx) or silent (timeout) are skipped for the rest of the run. If no model answers, Gemini is
    switched off for the run, so the bot goes on with its own rules instead of waiting minutes on every step."""
    key = (params or {}).get("key", "")
    if _GEM.get("down"):
        raise RuntimeError("Gemini switched off for this run (no model answered)")
    dead = _GEM.setdefault("dead", set())
    if not _GEM["model"]:
        print("Gemini key:", ("set (%d characters)" % len(key)) if key else "EMPTY: the secret GEMINI_API_KEY is missing or not passed in the workflow env")
        order = [CFG.get("modello_gemini")]
        try:
            order += gemini_models(key) + ["gemini-flash-latest"]
        except Exception as e:
            print("Gemini model list failed:", str(e)[:80])
            order += ["gemini-flash-latest"]
        probe = {"contents": [{"parts": [{"text": "Reply with the single word OK."}]}], "generationConfig": {"maxOutputTokens": 16}}
        tested = 0
        for model in [m for i, m in enumerate(order) if m and m not in order[:i] and m not in dead]:
            if tested >= 5:
                break
            tested += 1
            try:
                r = _gem_call(model, params, 20, probe)
            except requests.exceptions.RequestException as e:
                print("Gemini model not answering (%s): %s" % (type(e).__name__, model))
                dead.add(model)
                continue
            if r.status_code < 400:
                _GEM["model"] = model
                print("Gemini model in use:", model)
                break
            try:
                why = (r.json().get("error") or {}).get("message", "")[:140]
            except Exception:
                why = r.text[:140]
            print("Gemini model not available (%d): %s | %s" % (r.status_code, model, why))
            dead.add(model)
        if not _GEM["model"]:
            _GEM["down"] = True
            print("Gemini: no model answered, switched off for this run (the bot uses its own rules)")
            raise RuntimeError("no Gemini model available")
    model = _GEM["model"]
    last = None
    for attempt in range(3):
        try:
            r = _gem_call(model, params, timeout, json)
        except requests.exceptions.RequestException as e:
            print("Gemini call failed (%s), attempt %d" % (type(e).__name__, attempt + 1))
            _GEM["fails"] = _GEM.get("fails", 0) + 1
            if _GEM["fails"] >= 3:
                _GEM["down"] = True
                print("Gemini: too many failures, switched off for this run")
                raise RuntimeError("Gemini not answering")
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            last = r
            time.sleep(4 * (attempt + 1))
            continue
        if r.status_code < 400:
            _GEM["fails"] = 0
        return r
    if last is not None:
        return last
    raise RuntimeError("Gemini not answering")


# ---------------------------------------------------------------- text AI: Groq (free) first, Gemini as second choice
GROQ_URL = "https://api.groq.com/openai/v1"
GROQ_PREFERRED = ["llama-3.3-70b-versatile", "openai/gpt-oss-120b", "meta-llama/llama-4-scout-17b-16e-instruct", "openai/gpt-oss-20b", "qwen/qwen3-32b"]
_GQ = {"model": None, "down": False, "dead": set()}


def groq_key():
    return os.environ.get("GROQ_API_KEY", "").strip()


def llm_ready():
    """True if at least one text AI is configured (secret GROQ_API_KEY and / or GEMINI_API_KEY)."""
    return bool(groq_key() or os.environ.get("GEMINI_API_KEY", "").strip())


def groq_models(key):
    r = requests.get(GROQ_URL + "/models", headers={"Authorization": "Bearer " + key}, timeout=20)
    r.raise_for_status()
    ids = [m.get("id", "") for m in r.json().get("data", []) if m.get("active", True)]
    bad = re.compile(r"whisper|guard|tts|playai|orpheus|embed|distil|safeguard", re.I)
    ok = [i for i in ids if i and not bad.search(i)]
    order = [CFG.get("modello_groq")] + [m for m in GROQ_PREFERRED if m in ok] + [i for i in ok if re.search(r"70b|120b|scout|maverick|32b", i)] + ok
    out = []
    for m in order:
        if m and m not in out and m not in _GQ["dead"]:
            out.append(m)
    return out[:4]


def groq_json(prompt, timeout=45, temperature=0, system=None):
    """One answer in JSON from Groq. Raises on failure; after repeated failures Groq is switched off for the rest of the run."""
    key = groq_key()
    if not key or _GQ["down"]:
        raise RuntimeError("Groq not available")
    models = [_GQ["model"]] if _GQ["model"] else groq_models(key)
    last = None
    for model in models:
        for attempt in range(3):
            try:
                r = requests.post(GROQ_URL + "/chat/completions", headers={"Authorization": "Bearer " + key}, timeout=timeout,
                                  json={"model": model, "temperature": temperature, "response_format": {"type": "json_object"},
                                        "messages": [{"role": "system", "content": (system or "You are a careful news editor.") + " Answer with one valid JSON object and nothing else."},
                                                     {"role": "user", "content": prompt}]})
            except requests.exceptions.RequestException as e:
                last = "%s" % type(e).__name__
                break
            if r.status_code == 429:
                try:
                    wait = min(25.0, float(r.headers.get("retry-after") or 0))
                except Exception:
                    wait = 0
                time.sleep(wait or 8 * (attempt + 1))
                last = "429 rate limit"
                continue
            if r.status_code >= 400:
                try:
                    last = "%d %s" % (r.status_code, (r.json().get("error") or {}).get("message", "")[:110])
                except Exception:
                    last = str(r.status_code)
                if r.status_code in (400, 404):
                    _GQ["dead"].add(model)
                break
            try:
                out = json.loads(r.json()["choices"][0]["message"]["content"])
            except Exception as e:
                last = "bad JSON (%s)" % type(e).__name__
                break
            if _GQ["model"] != model:
                _GQ["model"] = model
                print("Groq model in use:", model)
            _GQ["fails"] = 0
            return out
        print("Groq model not usable: %s | %s" % (model, last))
    if str(last).startswith("429"):      # per-minute limit of the free plan: only this call goes to the next AI, Groq is asked again next time
        raise RuntimeError("Groq busy (rate limit)")
    _GQ["fails"] = _GQ.get("fails", 0) + 1
    if _GQ["fails"] >= 3 or not _GQ["model"]:
        _GQ["down"] = True
        print("Groq: switched off for this run |", last)
    raise RuntimeError("Groq failed: %s" % last)


def llm_json(prompt, timeout=60, temperature=0, system=None):
    """Text AI call used by the editor, the fact-checker and the name finders. Order: Groq, then Gemini. Returns (dict, engine name)."""
    errs = []
    if groq_key() and not _GQ["down"]:
        try:
            return glyph_safe(groq_json(prompt, min(timeout, 50), temperature, system)), "Groq"
        except Exception as e:
            errs.append(str(e)[:70])
    gkey = os.environ.get("GEMINI_API_KEY", "").strip()
    if gkey and not _GEM.get("down"):
        try:
            r = gemini_post(params={"key": gkey}, timeout=min(timeout, 45),
                            json={"contents": [{"parts": [{"text": ((system + "\n\n") if system else "") + prompt}]}],
                                  "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}})
            r.raise_for_status()
            return glyph_safe(json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])), "Gemini"
        except Exception as e:
            errs.append(str(e)[:70])
    raise RuntimeError(" | ".join(errs) or "no text AI configured")


# ---------------------------------------------------------------- reading feeds
def feed_image(it):
    """Photo address found inside an RSS item (media:content, thumbnail, enclosure, <img> in the text)."""
    for el in it.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("content", "thumbnail", "enclosure") and el.get("url"):
            t = (el.get("type") or el.get("medium") or "image").lower()
            if "image" in t or re.search(r"\.(jpe?g|png|webp)(\?|$)", el.get("url"), re.I):
                return el.get("url")
    raw = " ".join((e.text or "") for e in it.iter() if e.tag.split("}")[-1] in ("description", "encoded"))
    m = re.search(r'<img[^>]+src=["\']([^"\']+)', html.unescape(raw), re.I)
    return m.group(1) if m else ""


def read_feed(url):
    """Read an RSS feed (retries on 429/5xx). Returns a list of dicts: titolo, link, riassunto, data, fonte, foto."""
    r = None
    for attempt in range(3):
        r = requests.get(url, timeout=30, headers=UA)
        if r.status_code in (429, 500, 502, 503) and attempt < 2:
            time.sleep(8 * (attempt + 1))
            continue
        break
    r.raise_for_status()
    root = ET.fromstring(r.content)
    items = []
    canale = clean(root.findtext("./channel/title") or url)
    for it in root.iter("item"):
        d = None
        try:
            d = parsedate_to_datetime(it.findtext("pubDate"))
        except Exception:
            pass
        titolo = clean(it.findtext("title"))
        fonte = clean(it.findtext("source")) or canale   # Google News puts the outlet in <source>
        if it.findtext("source") and titolo.endswith(" - " + fonte):
            titolo = titolo[: -len(fonte) - 3]
        link = (it.findtext("link") or "").strip()
        if "bing.com/news/apiclick" in link:   # Bing News: the real article address is inside the link
            real = parse_qs(urlparse(link).query).get("url")
            if real:
                link = real[0]
            for el in it:
                if el.tag.split("}")[-1].lower() == "source" and (el.text or "").strip():
                    fonte = clean(el.text)
        items.append(dict(titolo=titolo, link=link,
                          riassunto=clean(it.findtext("description")), data=d, fonte=fonte, foto=feed_image(it)))
    return items


def collect(feeds, keywords, max_days, history, extra_words=None):
    """Return the candidates from the feeds, best first. extra_words: at least one must appear."""
    seen = {h["id"] for h in history}
    seen_titles = {h.get("titolo", "").lower() for h in history}
    now = dt.datetime.now(dt.timezone.utc)
    cands = []
    ok_feeds = 0
    for url in feeds:
        if "news.google.com" in url or "bing.com" in url:
            time.sleep(3 if "google" in url else 1)   # be gentle: Google News throttles quick repeated requests
        try:
            cands += read_feed(url)
            ok_feeds += 1
        except Exception as e:
            print("Feed not read:", url[:90], str(e)[:80])
    kw = [k.lower() for k in keywords]
    ex = [k.lower() for k in (extra_words or [])]
    out = []
    cnt = dict(used=0, nokw=0, genre=0, old=0)
    for c in cands:
        c["id"] = hashlib.sha1((c["link"] or c["titolo"]).encode()).hexdigest()[:12]
        text = (c["titolo"] + " " + c["riassunto"]).lower()
        c["hit"] = sum(k in text for k in kw)
        if any(a.lower() in text for a in CFG.get("artisti_emergenti", [])):
            c["hit"] += 3   # emerging artists you follow come first
        if c["id"] in seen or c["titolo"].lower() in seen_titles or not c["titolo"]:
            cnt["used"] += 1
            continue
        if c["hit"] == 0:
            cnt["nokw"] += 1
            continue
        if off_scene(text, c.get("fonte", "")):
            cnt["genre"] += 1
            continue
        if ex and not any(k in text for k in ex):
            cnt["nokw"] += 1
            continue
        # only hard house / trance world: no techno, no 90s classic eurodance
        if any(k in text for k in CFG.get("parole_escluse", [])) and not any(k in text for k in ("hard house", "hard dance", "trance")):
            cnt["genre"] += 1
            continue
        if "eurodance" in text and any(k in text for k in CFG.get("eurodance_vecchia", [])):
            cnt["genre"] += 1
            continue
        if c["data"] and max_days and (now - c["data"]).days > max_days:
            cnt["old"] += 1
            continue
        out.append(c)
    uniq, seen_t = [], set()
    for c in out:   # the same story often comes from several feeds: keep one
        k = norm_txt(c["titolo"])[:70]
        if k not in seen_t:
            seen_t.add(k)
            uniq.append(c)
    out = uniq
    # direct links (the article opens easily) before Google News links (hidden, often cannot be opened)
    out.sort(key=lambda c: ("news.google.com" in c["link"], -c["hit"], -(c["data"].timestamp() if c["data"] else 0)))
    print("Feeds read: %d of %d | articles: %d | usable: %d | dropped: already used %d, no keyword %d, wrong genre %d, too old %d"
          % (ok_feeds, len(feeds), len(cands), len(out), cnt["used"], cnt["nokw"], cnt["genre"], cnt["old"]))
    return out


# ---------------------------------------------------------------- photo + more text from the article page
def real_url(link):
    """Google News links hide the real article: try to open them (optional package googlenewsdecoder)."""
    if "news.google.com" not in link:
        return link
    try:
        from googlenewsdecoder import gnewsdecoder
        r = {}
        for attempt in range(3):   # Google sometimes answers "Failed to fetch": wait a little and ask again
            r = gnewsdecoder(link, interval=1)
            u = r.get("decoded_url") or ""
            if u.startswith("http") and "news.google.com" not in u:   # newer versions answer {"success": True, ...}, older ones {"status": True, ...}
                return u
            time.sleep(2 * (attempt + 1))
        print("Google News link not decoded:", str(r.get("message", r))[:80])
    except Exception as e:
        print("Google News link not opened:", e)
    return ""


def meta(page, *names):
    for n in names:
        for pat in (r'<meta[^>]+(?:property|name)=["\']%s["\'][^>]+content=["\']([^"\']+)' % re.escape(n),
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']%s["\']' % re.escape(n)):
            m = re.search(pat, page, re.I)
            if m:
                return html.unescape(m.group(1)).strip()
    return ""


MIN_SHORT, MIN_LONG, MIN_SHARP = 700, 1000, 90   # quality gate: the photo is the whole page, so small or soft photos are dropped


def sharpness(im):
    """Variance of the edges at a fixed size: blurred / upscaled / soft photos score low (below ~90)."""
    g = im.convert("L")
    g.thumbnail((800, 800))
    e = g.filter(ImageFilter.Kernel((3, 3), [0, -1, 0, -1, 4, -1, 0, -1, 0], 1, 128))
    return ImageStat.Stat(e).var[0]


def gemini_quality(im):
    """Optional: Gemini looks at the photo and rejects watermarks, stock overlays, text/logo banners, collages, blur, artefacts.
    Returns (ok, reason). Without key or on any error: (True, '') so the bot never stops."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return True, ""
    try:
        t = im.copy()
        t.thumbnail((900, 900))
        buf = io.BytesIO()
        t.save(buf, "JPEG", quality=85)
        prompt = ("Judge this photo for use as a full-screen background of a premium music-news Instagram post. "
                  "Say ok=false if ANY of these is true: visible watermark or stock-agency mark (Getty, Shutterstock, Alamy, ...); "
                  "text, logo, banner or caption burned into the picture; it is a collage, screenshot, flyer or poster; "
                  "blurry, pixelated or heavily compressed; very dark or washed out with no clear subject; faces badly cropped. "
                  'Return JSON only: {"ok": true|false, "reason": "max 8 words"}')
        model = CFG.get("modello_gemini", "gemini-2.5-flash")
        r = gemini_post(
                          params={"key": key}, timeout=30,
                          json={"contents": [{"parts": [{"text": prompt},
                                                        {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}}]}],
                                "generationConfig": {"responseMimeType": "application/json", "temperature": 0}})
        r.raise_for_status()
        out = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        return bool(out.get("ok", True)), str(out.get("reason", ""))[:60]
    except Exception as e:
        print("Gemini quality check failed, skipped:", str(e)[:80])
        return True, ""


def download_photo(url):
    """Download a photo and keep it only if it is good enough for a full-page background:
    big (short side >= 700 px, long side >= 1000 px), not a banner, sharp, and (with Gemini) without watermarks or text on it."""
    if not url.startswith("http"):
        return None
    try:
        r = requests.get(url, timeout=25, headers=UA)
        r.raise_for_status()
        im = Image.open(io.BytesIO(r.content)).convert("RGB")
    except Exception as e:
        print("Photo not usable:", url[:80], e)
        return None
    short, long_ = min(im.size), max(im.size)
    if short < MIN_SHORT or long_ < MIN_LONG or long_ / short > 2.6:
        print("Photo dropped (size %dx%d):" % im.size, url[:70])
        return None
    sh = sharpness(im)
    if sh < MIN_SHARP:
        print("Photo dropped (soft/blurry, sharpness %d):" % sh, url[:70])
        return None
    ok, why = gemini_quality(im)
    if not ok:
        print("Photo dropped (Gemini: %s):" % why, url[:70])
        return None
    return im


HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
       "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
       "Accept-Language": "en-US,en;q=0.9"}
BAD_IMG = re.compile(r"(getty|shutterstock|alamy|istock|depositphotos|dreamstime|123rf|watermark|[_-]wm[_.-]|/thumbs?/|thumbnail|[_-]small|-\d{2,3}x\d{2,3}\.|logo|icon|avatar|sprite|banner|advert|/ads?/|pixel|tracking|placeholder|\.svg|\.gif|emoji|author|profile|gravatar|badge|button|share|newsletter)", re.I)


def ahash(im):
    """Tiny fingerprint of a photo, to skip the same photo found twice (different crops/sizes)."""
    g = im.convert("L").resize((8, 8), Image.LANCZOS)
    px = list(g.tobytes())
    avg = sum(px) / 64
    return sum((1 << i) for i, p in enumerate(px) if p > avg)


def same_photo(a, b):
    return bin(a ^ b).count("1") <= 8


def article_images(page, base):
    """Photo addresses in the article page: social image first, then the photos inside the article text."""
    urls = [meta(page, "og:image", "twitter:image")]
    m = re.search(r"<article\b.*?</article>", page, re.S | re.I)
    body = m.group(0) if m else page
    for t in re.findall(r"<img\b[^>]*>", body, re.I):
        best = ""
        ss = re.search(r'(?:data-)?srcset=["\']([^"\']+)', t, re.I)
        if ss:
            opts = []
            for part in ss.group(1).split(","):
                bits = part.strip().split()
                if bits:
                    w = int(re.sub(r"\D", "", bits[1]) or 0) if len(bits) > 1 else 0
                    opts.append((w, bits[0]))
            if opts:
                best = max(opts)[1]
        if not best:
            s_ = re.search(r'(?:data-lazy-src|data-src|src)=["\']([^"\']+)', t, re.I)
            best = s_.group(1) if s_ else ""
        if best and not best.startswith("data:") and not BAD_IMG.search(best):
            urls.append(best)
    for l in re.findall(r"!\[[^\]]*\]\((https?://[^)\s]+)", page):   # reader (markdown) version
        if not BAD_IMG.search(l):
            urls.append(l)
    out = []
    for u in urls:
        u = requests.compat.urljoin(base or "", html.unescape(u or "").strip())
        if u.startswith("http") and u not in out:
            out.append(u)
    return out


def download_photos(urls, want=4, known=None):
    """Download up to `want` different photos (at least 600 px wide). Returns (photos, their addresses)."""
    got, hashes, used = [], [ahash(k) for k in (known or [])], []
    for u in urls[:16]:
        im = download_photo(u)
        if im is None:
            continue
        h = ahash(im)
        if any(same_photo(h, x) for x in hashes):
            continue
        hashes.append(h)
        got.append(im)
        used.append(u)
        if len(got) >= want:
            break
    return got, used


def find_quotes(paras):
    """Quotes written inside the article (between quote marks), with who said it when the text tells."""
    out = []
    name = r"([A-Z][\w\-']+(?: (?:(?:van|von|de|der|di|da|le|la|del) )?[A-Z][\w\-']+){0,3})"
    verb = r"(?:said|says|added|explained|explains|told [^,.]{1,30}|revealed|reveals|continued|admitted|noted|commented)"
    for p in paras:
        for m in re.finditer(r"[“\"]([^”\"]{45,230})[”\"]", p):
            q = m.group(1).strip().rstrip(",")
            who = ""
            a = re.match(r"\s*,?\s*" + verb + r"\s+" + name, p[m.end(): m.end() + 80]) or re.match(r"\s*,?\s*" + name + r"\s+" + verb, p[m.end(): m.end() + 80])
            b = re.search(name + r"\s+" + verb + r",?:?\s*$", p[max(0, m.start() - 80): m.start()])
            if a:
                who = a.group(1)
            elif b:
                who = b.group(1)
            if q.count(" ") >= 7 and q not in [x["text"] for x in out]:
                out.append(dict(text=q, who=who))
    return out[:2]


def norm_txt(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def fetch_page(url):
    """Open the article like a normal browser. Returns the page text or ''. Falls back to a free 'reader' service if the site refuses."""
    for attempt in (lambda: requests.get(url, timeout=25, headers=HDR),
                    lambda: requests.get("https://r.jina.ai/" + url, timeout=40, headers={"Accept": "text/plain", "User-Agent": HDR["User-Agent"]})):
        try:
            r = attempt()
            r.raise_for_status()
            if len(r.text) > 1500:
                return r.text[:900000]
        except Exception as e:
            print("Article not opened:", url[:80], e)
    return ""


def drop_title_echo(text, title):
    """Page headers often come as 'Music <the title cut short>' before the real text: remove the sentences that just repeat the headline."""
    tt = set(norm_txt(title).split())
    if not tt or not text:
        return text
    keep = []
    for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z\u2018\u201c])", text):
        toks = norm_txt(sent).split()
        if toks and len(toks) >= 4 and sum(1 for w in toks if w in tt) / len(toks) >= 0.7:
            continue
        keep.append(sent)
    return " ".join(keep).strip()


def enrich(item):
    """Adds item['imgs'] (list of PIL photos, best first), item['img'] (the first one or None), item['paras'], item['quotes']
    and a longer summary taken from the article page (with credit)."""
    item["img"], item["imgs"], item["img_urls"], item["paras"], item["quotes"] = None, [], [], [], []
    item["riassunto"] = strip_css(item.get("riassunto", ""))   # no website code in the text
    url = real_url(item.get("link", ""))
    page = fetch_page(url) if url else ""
    if page:
        item["link_vero"] = url
        item["ig_links"] = ig_links_from_page(page)
    cand = (article_images(page, url) if page else []) + ([requests.compat.urljoin(url or "", item["foto"])] if item.get("foto") else [])
    print("Article:", "opened (%d chars)" % len(page) if page else ("NOT opened" + (" (Google News link not decoded)" if not url else "")), "|", item["titolo"][:60])
    item["imgs"], item["img_urls"] = download_photos(cand)
    item["img"] = item["imgs"][0] if item["imgs"] else None
    if page:
        desc = drop_title_echo(strip_css(clean(meta(page, "og:description", "description"))), item["titolo"])
        if "<p" in page.lower():
            paras = [clean(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", page, re.S | re.I)]
        else:   # reader (markdown) text
            paras = [clean(re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", l)) for l in page.splitlines() if not l.lstrip().startswith(("!", "#", "[", "Title:", "URL"))]
        paras = [strip_css(p) for p in paras]   # drop website code inside article paragraphs
        paras = [drop_title_echo(p, item["titolo"]) for p in paras]
        paras = [p for p in paras if len(p) > 70 and not is_css(p) and not re.search(r"cookie|subscribe|newsletter|all rights reserved", p, re.I)]
        item["paras"] = paras[:25]
        item["testo"] = " ".join(paras[:14])[:7000]   # longer text for the journalist step
        item["quotes"] = find_quotes(paras[:25])
        longer = " ".join(([desc] if desc else []) + paras[:2])
        if len(longer) > len(item["riassunto"]) + 40:
            item["riassunto"] = longer
    return item


# ---------------------------------------------------------------- journalist: turns raw feed text into a magazine piece
def clean_title(t):
    """Remove site names, [tags], 'Review:' prefixes and shouting from a raw feed title."""
    t = re.sub(r"\s*[\[(](festival review|review|watch|listen|premiere|exclusive|video|stream|interview|news|update)[\])]\s*", " ", t, flags=re.I)
    m = re.search(r"\s[|\u2013\u2014-]\s+([^|\u2013\u2014-]{2,40})$", t)
    if m and len(m.group(1).split()) <= 4 and len(t.split()) > 6:   # trailing " - Site Name"
        t = t[:m.start()]
    t = re.sub(r"^(exclusive|watch|listen|premiere|stream)\s*[:|]\s*", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" -:|")
    if t.isupper():
        t = t.title()
    return t[:1].upper() + t[1:] if t else t


OFF_RX = re.compile(r"\b(hip[- ]?hop|rapper|rappers|rap|trap|r&b|k-?pop|drill|grime|country music)\b", re.I)
OFF_SOURCE_RX = re.compile(r"hip[- ]?hop|rap\b|hot ?new|xxl|complex|pitchfork|country|k-?pop", re.I)
DANCE_RX = re.compile(r"\b(hard ?house|hard ?dance|hardstyle|hardcore|gabber|psy-?trance|uplifting|techno|dj set|b2b|rave|edm|house music|electronic music|dance music|club night|dancefloor|awakenings|tomorrowland|dreamstate)\b", re.I)


def off_scene(text, source=""):
    """Rule check, no AI: True when the news is clearly another genre (hip-hop, rap, trap, k-pop...). The bare word 'trance' does NOT count
    as proof of the scene: it can be a song title (a rap song called 'Trance')."""
    off = len(OFF_RX.findall(text)) + (2 if OFF_SOURCE_RX.search(source or "") else 0)
    dance = len(DANCE_RX.findall(text))
    return off >= 2 and dance < 2


def gemini_review(item):
    """Second, independent check of the finished piece against the article: right genre? every claim supported?
    Returns (ok, problem). Without key or on error: (True, '')."""
    if not llm_ready() or not item.get("ai"):
        return True, ""
    try:
        piece = {"headline": item.get("h"), "points": item.get("pts"), "detail": item.get("detail"),
                 "quotes": item.get("quotes"), "caption": item.get("cap")}
        prompt = ("You are the fact-checker of a hard house / trance news page. Compare the PIECE with the SOURCE TEXT. "
                  "scene_ok = true only if the news is really about hard house, hard dance, hardstyle, trance, psytrance, techno or the electronic dance scene "
                  "(artists, labels, festivals, clubs, releases in those genres). A rap, hip-hop, pop or rock release does NOT count, even if a word like 'trance' "
                  "appears in a song title or lyrics. "
                  "supported = true only if every claim in the PIECE is stated in the SOURCE TEXT and nothing contradicts it (names, dates, titles, numbers, genres). "
                  'Return JSON only: {"scene_ok": true|false, "supported": true|false, "problem": "max 15 words, empty if none"}\n\n'
                  "SOURCE TEXT: " + (item.get("testo") or item.get("riassunto") or "")[:6000] + "\n\nPIECE: " + json.dumps(piece, ensure_ascii=False))
        out, _engine = llm_json(prompt, timeout=60, temperature=0, system="You are the fact-checker of a news magazine. You are strict: anything not stated in the source text is unsupported.")
        ok = bool(out.get("scene_ok", True)) and bool(out.get("supported", True))
        return ok, str(out.get("problem", ""))[:120]
    except Exception as e:
        print("AI fact-check failed, skipped:", str(e)[:80])
        return True, ""


EDITOR_SYSTEM = (
    "You are the senior news editor of HRTZ CULTURE, an independent magazine on hard house, hard dance and trance with the standards of "
    "Resident Advisor, Mixmag and Pitchfork: you verify every claim against the source, you write tight, specific, neutral news copy, "
    "and you would rather skip a story than publish something you cannot support. You never invent anything."
)

EDITOR_GUIDE = (
    "HOW TO WRITE IT (house style). "
    "HEADLINE: present tense, active verb, the news first (who does what), concrete nouns, under 75 characters; no colon-teasers, no questions, no 'You won't believe'. "
    "POINTS: write 3 or 4 sentences in this order: (1) what happened, with who, what and when or where; (2) the most useful concrete detail (format, label, date, line-up, place, ticketing); "
    "(3) a second detail or the context that the source itself gives; (4) only if the source says it, why it matters for the scene. One idea per sentence, 12 to 24 words, varied openings, "
    "first mention of a person with the full name, then surname only. Keep dates, numbers, titles and names exactly as in the source. Use 'said' for quotes, not 'revealed' or 'stated'. "
    "No praise or opinion of your own, no adjectives like massive, huge, incredible, legendary, iconic unless inside a real quote. "
    "CAPTION: 2 or 3 sentences that add a different angle from the carousel (for example the date and place, or the context), not a copy of the headline. "
    "QUESTION: about this news, with the real names in it, giving people a side to take. "
    "CHECK BEFORE ANSWERING: is every name, date, number and title in the source? is there any hype word? does the headline say the same as the first point? Fix it, then answer. "
    "EXAMPLE of the standard (invented names, never reuse any word of it): source says 'Lena Voss will release the four-track EP Night Shift on Rhythm Works on 12 March, with a limited vinyl run of 500 copies.' "
    '-> headline "Lena Voss returns to Rhythm Works with the EP Night Shift"; points ["Lena Voss releases the four-track EP Night Shift on Rhythm Works on 12 March.", '
    '"A vinyl edition is limited to 500 copies."]; question "Night Shift or her last EP: which Lena Voss release holds up better?". '
)


def journalist_ai(item):
    """Optional: Gemini rewrites the piece (needs the secret GEMINI_API_KEY). Returns dict or None."""
    text = (item.get("testo") or item.get("riassunto") or "").strip()
    if not llm_ready() or len(text) < 200:
        return None
    prompt = (
        "You are the editor and art director of HRTZ CULTURE, a contemporary Instagram news magazine about hard house and trance. "
        "Write one news carousel in a modern editorial style: sharp headline, quick clear summary, quote in evidence. "
        "Write it in your own words: never copy sentences from the source, except real quotes. "
        "Use ONLY facts present in the source text: never invent names, dates, places, track titles, numbers, quotes or attributions. "
        + EDITOR_GUIDE +
        "Write like an editor at Mixmag, Resident Advisor or Pitchfork: precise, restrained, informative, third person, news tense, specific nouns and verbs, "
        "short clear sentences. NEVER use hype or filler: no exclamation marks, no emojis, no hashtags, no questions to the reader inside the caption, no second-person pitch, "
        "no clichés such as dive into, buckle up, get ready, unleash, electrifying, game-changer, epic, banger, sonic journey, stay tuned, a testament to, whether you. "
        "Do not praise or judge the music unless the source quotes someone doing it. "
        "The headline must hook the reader but stay truthful, never false clickbait. "
        "Return JSON only with keys: "
        '"headline" (max 75 chars, active voice, no site name, no brackets), '
        '"standfirst" (one sentence, max 130 chars, adds context to the headline; empty string if it adds nothing), '
        '"points" (2 to 4 short sentences, each max 130 chars: what happened, who is involved, why it matters for the scene), '
        '"quotes" (0 to 2 objects {"text","who"}: "text" copied WORD FOR WORD from the source text, 45 to 220 chars; "who" = the person who said it, named in the text. If there is no real quote with a named speaker, return an empty list), '
        '"detail" (ONE useful extra detail, a checked curiosity or a short explanation of how the news ties to the scene, max 160 chars, taken from the source text. Empty string if the summary already says everything or the source has nothing more), '
        '"question" (the engagement question shown on the last slide and under the caption. It must be about THIS news and name its main artist, event, track or label exactly as written in the text. '
        'Make it easy to answer in one line and give people a side to take: a choice between two real options from the text, a pick (favourite, first track, which day or stage), or a clear opinion on the move. '
        'Prefer "this or that" or "which" questions to yes/no questions. Never generic. Never invent names. Plain words, max 95 chars, ends with a question mark, no emoji. The question must NOT state any fact: only use names and titles as they appear in the text, and never say who produced, wrote, played or remixed something unless the text says exactly that. Write "prefer", never "favor"), '
        '"cue" (the call to action under the question, exactly one of: "COMMENT BELOW", "VOTE IN THE COMMENTS", "TAG YOUR CREW"; use TAG YOUR CREW only for events, festivals and tours), '
        '"caption" (2 to 3 factual sentences for the Instagram caption, max 380 chars: what happened, who, when or where, and the one detail that matters; it must add to the carousel, not repeat the headline). '
        "Return {\"skip\": true} if the news is not really about hard house, hard dance, hardstyle, trance, psytrance, techno or the electronic dance scene, or it is too thin to verify. A word like 'trance' in a song title does NOT make it a trance story: a rap, hip-hop, pop or rock release is not our scene. Never state the genre of a track unless the text says it.\n\n"
        + ("THIS PIECE IS FOR THE 'DID YOU KNOW' SLOT: it must be a curiosity, a piece of history, an origin story or a record. If the text is a current news announcement (a release, tour, line-up, new festival, signing, event date), return {\"skip\": true}. " if item.get("fatto") and not item.get("propria") else "") +
        "TITLE: " + item["titolo"] + "\nSOURCE: " + item.get("fonte", "") + "\nTEXT: " + text[:6000])
    try:
        out, engine = llm_json(prompt, timeout=60, temperature=0.3, system=EDITOR_SYSTEM)
        item["ai_engine"] = engine
        if out.get("skip") or not out.get("headline") or len(out.get("points") or []) < 2:
            return {"skip": True} if out.get("skip") else None
        return out
    except Exception as e:
        print("AI editor failed, using the simple editor:", e)
        return None


def question_problem(qn, src, title):
    """'' if the engagement question is usable, otherwise the reason it is not."""
    if not qn:
        return "empty"
    if not (12 <= len(qn) <= 105):
        return "length %d" % len(qn)
    if not qn.endswith("?"):
        return "no question mark"
    if re.search(r"[!\U0001F300-\U0001FAFF]", qn):
        return "emoji or exclamation"
    bad = [w for w in re.findall(r"(?<![.!?] )(?<!^)\b[A-Z][\w\u00c0-\u00ff'\u2019-]{2,}", qn)
           if norm_txt(w) not in src and norm_txt(w) not in norm_txt(title)]
    if bad:
        return "name not in the article: " + ", ".join(bad[:3])
    return ""


def ask_question(item, ai, src):
    """Second, small request to the AI for the engagement question only, when the first one was not usable. Returns '' if it fails too."""
    if not llm_ready():
        return ""
    try:
        prompt = ("Write ONE engagement question for the last Instagram slide of this news. It must be about this news, use the real names or titles exactly as written below, "
                  "and give people a side to take: a choice between two real options from the text, a pick (favourite, first track, which day or stage), or a clear opinion on the move. "
                  "Prefer 'this or that' or 'which' questions to yes/no questions. Do not state any fact. Plain words, max 95 characters, ends with a question mark, no emoji. "
                  'Return JSON only: {"question": "..."}\n\n'
                  "HEADLINE: " + str(ai.get("headline") or item["titolo"]) + "\nPOINTS: " + " ".join(ai.get("points") or [])[:700] +
                  "\nSOURCE TEXT: " + (item.get("testo") or item.get("riassunto") or "")[:2500])
        out, _e = llm_json(prompt, timeout=40, temperature=0.5, system=EDITOR_SYSTEM)
        qn = (out.get("question") or "").strip()
        why = question_problem(qn, src, item["titolo"])
        if why:
            print("AI question (second try) rejected (%s): %s" % (why, qn[:100]))
            return ""
        return qn
    except Exception as e:
        print("AI question (second try) failed:", str(e)[:80])
        return ""


def journalist(item):
    """Fills item['h'] (headline), item['sub'], item['pts'] (summary), item['quotes'] (verified, with speaker),
    item['detail'], item['question'], item['cap']. Everything is checked against the article text."""
    ai = journalist_ai(item)
    if ai and ai.get("skip"):
        item["scarta"] = True
        return item
    src = norm_txt(item.get("testo") or item.get("riassunto"))
    if ai:
        pts = [p.strip() for p in ai["points"] if p.strip() and grounded(p, src)][:4]
        if len(pts) < 2:
            print("Gemini text not verifiable against the article: using the simple editor")
            ai = None
    if ai:
        item["h"] = clean_title(ai["headline"])
        item["sub"] = (ai.get("standfirst") or "").strip() if grounded(ai.get("standfirst") or "", src) else ""
        item["pts"] = pts
        good = []
        for q in (ai.get("quotes") or []):   # a quote is kept only if it appears word for word in the article AND has a named speaker
            t = (q.get("text") or "").strip().strip("“”\"")
            if 30 <= len(t) <= 240 and norm_txt(t) in src and (q.get("who") or "").strip():
                good.append(dict(text=t, who=q["who"].strip()))
        item["quotes"] = good[:2]
        det = (ai.get("detail") or "").strip()
        item["detail"] = det if det and grounded(det, src) and det.lower()[:30] not in " ".join(pts).lower() else ""
        qn = (ai.get("question") or "").strip()
        why = question_problem(qn, src, item["titolo"])
        if why:
            print("AI question rejected (%s): %s" % (why, qn[:100]))
            qn = ask_question(item, ai, src)
        item["question"] = qn
        cue = (ai.get("cue") or "").strip().upper()
        item["cue"] = cue if cue in CUES else ""
        item["cap"] = (ai.get("caption") or "").strip()
        item["ai"] = True
    else:
        item["h"] = clean_title(item["titolo"])
        item["sub"] = ""
        text = item.get("testo") or item["riassunto"]
        pts = []
        for s_ in sentences(text, n=16, max_chars=6000):
            if len(s_) > 170 or s_.lower()[:40] == item["titolo"].lower()[:40] or "“" in s_ or '"' in s_:
                continue
            if re.search(r"(subscribe|newsletter|sign up|follow us|read more|all rights|advert)", s_, re.I):
                continue
            pts.append(s_)
            if len(pts) == 5:
                break
        pts = pts if len(pts) >= 2 else []
        item["pts"] = pts[:3] if len(pts) >= 5 else pts[:4]
        item["detail"] = pts[3] if len(pts) >= 5 else ""   # the context page exists only if there is something extra to say
        item["question"] = ""
        item["cap"] = ""
    item["quotes"] = [q for q in item.get("quotes", []) if q.get("who")]   # never a quote without who said it
    if not item["question"]:
        item["question"] = engagement_question(item)
    if item.get("cue") not in CUES:
        item["cue"] = "TAG YOUR CREW" if kind_of(item) == "Event" else "COMMENT BELOW"
    return item


# ---------------------------------------------------------------- facts
def kind_of(item):
    t = (item["titolo"] + " " + item["riassunto"]).lower()
    if item.get("fatto"):
        return "Story"
    for label, words in (("New music", ("release", "ep ", " ep", "album", "single", "remix", "new track", "out now", "debut", "drops")),
                         ("Event", ("festival", "line-up", "lineup", "tour", "tickets", "club night", "event", "headline")),
                         ("Label news", ("label", "signs", "signed", "imprint")),
                         ("Interview", ("interview", "talks", "speaks"))):
        if any(w in t for w in words):
            return label
    return "News"


def artists_in(item):
    t = (item["titolo"] + " " + item["riassunto"]).lower()
    names = list(CFG.get("artisti_emergenti", [])) + list(CFG.get("artisti_noti", []))
    found = []
    for n in names:
        if n.lower() in t and n not in found:
            found.append(n)
    return found[:4]


def sentences(text, n=4, max_chars=560):
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) > 25 and not is_css(s)]
    out, tot = [], 0
    for s in parts:
        if tot + len(s) > max_chars and out:
            break
        out.append(s)
        tot += len(s)
        if len(out) == n:
            break
    return out


def has_summary(item):
    if item.get("pts"):
        return True
    riass = item["riassunto"].strip()
    return len(riass) >= 80 and riass.lower()[:40] != item["titolo"].lower()[:40]


# ---------------------------------------------------------------- drawing (HRTZ CULTURE template look)
def background():
    """Dark grainy square with the purple frame, like the stock template."""
    img = Image.new("RGB", (S, S), (10, 10, 11))
    grain = Image.effect_noise((S, S), 10).convert("RGB")
    img = ImageChops.add(img, grain.point(lambda v: v // 16))
    d = ImageDraw.Draw(img)
    d.rectangle([78, 74, S - 78, S - 74], outline=PURPLE, width=2)
    return img


def logo():
    try:
        p = os.path.join(BASE, "assets", "logo.png")
        im = Image.open(p if os.path.exists(p) else io.BytesIO(base64.b64decode(LOGO_B64))).convert("RGBA")
        return im
    except Exception:
        return None


def paste_logo(img, width=250, x_right=S - 96, y=140):
    lg = logo()
    if lg is None:
        ImageDraw.Draw(img).text((x_right - 200, y), CFG["nome_pagina"], font=font(30, True), fill=PURPLE)
        return
    h = int(lg.height * width / lg.width)
    lg = lg.resize((width, h), Image.LANCZOS)
    img.paste(lg, (x_right - width, y), lg)


def chrome(img, label, issue, n, tot):
    """Header, footer and logo of the template."""
    d = ImageDraw.Draw(img)
    f = font(21)
    d.text((97, 100), "CULTURE FEED // RADAR", font=f, fill=WHITE)
    t = "VOL. 01 // %s" % label.upper()
    d.text((S - 97 - 36 - d.textlength(t, font=f), 100), t, font=f, fill=WHITE)
    d.rectangle([S - 97 - 20, 103, S - 97, 123], fill=PURPLE)
    d.rectangle([100, 948, 118, 966], fill=PURPLE)
    d.text((97, 974), "@" + page_handle().upper(), font=f, fill=WHITE)
    t = "PAGE // %d/%d" % (n, tot)
    d.text((S - 97 - d.textlength(t, font=f), 974), t, font=f, fill=WHITE)
    paste_logo(img)


def wrap_px(testo, f, maxw):
    righe, cur = [], ""
    for w in testo.split():
        prova = (cur + " " + w).strip()
        if f.getlength(prova) <= maxw:
            cur = prova
        else:
            if cur:
                righe.append(cur)
            cur = w
    if cur:
        righe.append(cur)
    return righe


def draw_text(d, testo, x, y, maxw, size_max, size_min, max_righe, colore=WHITE, bold=False, gap=1.28):
    size = size_max
    lines = wrap_px(testo, font(size, bold), maxw)
    while len(lines) > max_righe and size > size_min:
        size -= 2
        lines = wrap_px(testo, font(size, bold), maxw)
    if len(lines) > max_righe:
        lines = lines[:max_righe]
        lines[-1] = lines[-1].rstrip(" .,;:") + "…"
    for ln in lines:
        d.text((x, y), ln, font=font(size, bold), fill=colore)
        y += int(size * gap)
    return y


def fit_photo(im, w, h, focus_y=0.35, zoom=1.0, focus_x=0.5):
    """Crop the photo to w x h. focus_y / focus_x = point of the photo kept in the middle of the crop (0 = top/left edge, 1 = bottom/right edge).
    zoom > 1 enlarges the photo (used when the same photo appears on more than one page, so the pages do not look identical)."""
    r = max(w / im.width, h / im.height) * zoom
    im = im.resize((int(im.width * r) + 1, int(im.height * r) + 1), Image.LANCZOS)
    x = max(0, min(im.width - w, int(focus_x * im.width - w / 2)))
    y = max(0, min(im.height - h, int(focus_y * im.height - h / 2)))
    return im.crop((x, y, x + w, y + h))


def tag(d, x, y, text):
    f = font(22, True)
    w = int(d.textlength(text, font=f)) + 28
    d.rectangle([x, y, x + w, y + 38], fill=PURPLE)
    d.text((x + 14, y + 6), text.upper(), font=f, fill=(15, 10, 25))
    return x + w


X0, W0 = 97, S - 194   # content column inside the frame


def fit_title(txt, maxw, max_h, smax=104, smin=46, gap=1.08):
    """Biggest size at which the headline fits in the box. Returns (size, lines)."""
    size = smax
    while True:
        lines = wrap_px(txt, font(size, True), maxw)
        if len(lines) * int(size * gap) <= max_h or size <= smin:
            break
        size -= 2
    while len(lines) * int(size * gap) > max_h and len(lines) > 1:
        lines = lines[:-1]
        lines[-1] = lines[-1].rstrip(" .,;:") + "…"
    return size, lines


def darken(im, top=0.5, bottom=0.95):
    """Photo darker towards the bottom, so white text stays readable on top of it."""
    w, h = im.size
    mask = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(255 * (top + (bottom - top) * (v / 255) ** 1.4)))
    return Image.composite(Image.new("RGB", (w, h), (10, 10, 11)), im, mask)


def credit(img, d, x, y, text):
    f = font(18)
    w = int(d.textlength(text, font=f)) + 16
    d.rectangle([x, y - 26, x + w, y], fill=(10, 10, 11))
    d.text((x + 8, y - 23), text, font=f, fill=GREY)


def shade(img, x0, y0, x1, y1, alpha=185):
    """Soft dark panel under the text (the photo shows through a little)."""
    img.paste(Image.new("RGB", (x1 - x0, y1 - y0), (9, 8, 13)), (x0, y0), Image.new("L", (x1 - x0, y1 - y0), alpha))
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x0 + 6, y1], fill=PURPLE)


PANEL_X0, PANEL_X1, PANEL_BOTTOM, PAD = X0, X0 + W0, 920, 30
STORY_MAX = 600   # tallest text panel


def photo_page(item, idx, lay):
    """Full-page photo background (inside the frame), a little darker at top and bottom so header and footer stay readable.
    Returns (image, drawer, info for the dossier)."""
    img = background()
    lay = lay or {}
    FX0, FY0, FX1, FY1 = 80, 76, S - 80, S - 76
    im, url = pick(item, idx)
    if lay.get("photo_index") is not None and item.get("imgs"):
        im, url = pick(item, lay["photo_index"] % len(item["imgs"]))
    if im is not None:
        ph = fit_photo(im, S, S, lay.get("focus_y", 0.3), lay.get("zoom", 1.0), lay.get("focus_x", 0.5))   # full bleed: the photo goes to the edges, the purple frame sits on top
        img.paste(darken(ph, 0.45, 0.6), (0, 0))
        info = dict(type="photo", photo_url=url, credit="Photo: " + photo_credit(item),
                    article=item.get("link_vero") or item.get("link", ""), zoom=lay.get("zoom", 1.0))
        d = ImageDraw.Draw(img)
    else:
        d = ImageDraw.Draw(img)
        motif(img, d, item, X0, 215, W0, 480)
        info = dict(type="graphic", note="no authentic photo found: sober audio-bars graphic with the artist or the kind of news")
    d.rectangle([78, 74, S - 78, S - 74], outline=PURPLE, width=2)
    return img, d, info


def slide_cover(item, issue, tot):
    """Page 1: the whole page is the headline. With a photo it is the full background."""
    img = background()
    label = "DID YOU KNOW" if item.get("fatto") else "NEWS"
    head = item.get("h") or item["titolo"]
    FX0, FY0, FX1, FY1 = 80, 76, S - 80, S - 76
    if item.get("img"):
        ph = darken(fit_photo(item["img"], S, S))     # full bleed
        img.paste(ph, (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([78, 74, S - 78, S - 74], outline=PURPLE, width=2)
    sub = item.get("sub", "")
    sub_lines = wrap_px(sub, font(30), W0)[:2] if sub else []
    sub_h = (len(sub_lines) * 40 + 24) if sub_lines else 0
    y_end = 890
    size, lines = fit_title(head, W0, y_end - sub_h - 270 - 70)   # box between the logo and the footer
    total = len(lines) * int(size * 1.08)
    y = y_end - sub_h - total
    tag(d, X0, y - 62, label)
    for ln in lines:
        d.text((X0, y), ln, font=font(size, True), fill=WHITE)
        y += int(size * 1.08)
    y += 20
    for ln in sub_lines:
        d.text((X0, y), ln, font=font(30), fill=(205, 200, 220))
        y += 40
    if not item.get("img"):
        room = (y_end - sub_h - total - 70) - 215   # free space above the tag: big logo there, never over the text
        if room >= 110:
            w = min(560, int(room * 5.6))
            paste_logo(img, w, (S + w) // 2, 215 + (room - int(w * 0.18)) // 2)
    d.text((X0 + W0 - 130, 922), "Swipe >>>", font=font(22), fill=WHITE if item.get("img") else GREY)
    chrome(img, "NEWS" if not item.get("fatto") else "STORY", issue, 1, tot)
    return img


def grounded(text, src_norm):
    """True if the sentence can be checked against the article: every number and most words must appear in the source."""
    toks = norm_txt(text).split()
    src_words = set(src_norm.split())
    if any(t.isdigit() and t not in src_words for t in toks):
        return False
    words = [w for w in toks if len(w) > 4]
    return not words or sum(w in src_words for w in words) / len(words) >= 0.6


CUES = ("COMMENT BELOW", "VOTE IN THE COMMENTS", "TAG YOUR CREW")
QUESTIONS = {"New music": "Have you heard it yet? Tell us your favourite moment.",
             "Event": "Are you going? Tag who you are going with.",
             "Label news": "{x}: good move? Tell us what you think.",
             "Interview": "What would you ask {x}? Drop it below.",
             "Story": "Did you know this? Tell us your favourite classic.",
             "News": "What do you make of the news from {x}? Tell us below."}
QUESTIONS_PLAIN = {"New music": "Have you heard it yet? Tell us your favourite moment.",
                   "Event": "Are you going? Tag who you are going with.",
                   "Label news": "Good move? Tell us what you think.",
                   "Interview": "What would you ask them? Drop it below.",
                   "Story": "Did you know this? Tell us your favourite classic.",
                   "News": "What do you make of this? Tell us below."}


def engagement_question(item):
    """Question for the last slide when Gemini did not write one: the same templates, with the main name of THIS news in it."""
    kind = kind_of(item)
    name = ""
    for n, k in (item.get("entities") or []):
        if k in ("artist", "festival", "label", "group", "event"):
            name = n
            break
    if not name:
        for n in regex_subjects(item):
            if len(n) >= 4:
                name = n
                break
    name = re.sub(r"[\u2019']s$", "", (name or "").strip())
    q = QUESTIONS[kind].format(x=name) if name and "{x}" in QUESTIONS[kind] else QUESTIONS_PLAIN[kind]
    return q if len(q) <= 105 else QUESTIONS_PLAIN[kind]


CSS_MARKS = ("{", "}", "@media", "px;", ";}")


def is_css(t):
    """True if the text looks like style code from a website (e.g. '.tdi_15{min-height:0}')."""
    t = t or ""
    return any(m in t for m in CSS_MARKS) or bool(re.search(r"[.#][\w-]+\s*\{", t))


def strip_css(text):
    """Remove every sentence that looks like website code. The rest of the text stays."""
    parts = re.split(r"(?<=[.!?])\s+", text or "")
    return " ".join(p for p in parts if not is_css(p)).strip()


LOW_STRIP = 260   # photo strips this low (or lower) need the focus high up, so heads stay in


def pick_wide(item):
    """Index of the widest photo (width / height), the best one for a low strip. None if there are no photos."""
    imgs = item.get("imgs") or []
    return max(range(len(imgs)), key=lambda k: imgs[k].width / imgs[k].height) if imgs else None


def gemini_focus(im):
    """Optional: ask Gemini at which vertical point (0-1) the faces are. Returns a number 0.05-0.6 or None. Never stops the bot."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    try:
        t = im.copy()
        t.thumbnail((640, 640))
        buf = io.BytesIO()
        t.save(buf, "JPEG", quality=80)
        prompt = ("Look at this photo. At what vertical position (0 = top edge, 1 = bottom edge) are the faces of the people? "
                  "With several people, give the average position of their faces. If there are no faces, give the position of the main subject. "
                  'Return JSON only: {"focus_y": number}')
        model = CFG.get("modello_gemini", "gemini-2.5-flash")
        r = gemini_post(
                          params={"key": key}, timeout=30,
                          json={"contents": [{"parts": [{"text": prompt},
                                                        {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}}]}],
                                "generationConfig": {"responseMimeType": "application/json", "temperature": 0}})
        r.raise_for_status()
        v = float(json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])["focus_y"])
        return max(0.05, min(0.6, v))
    except Exception as e:
        print("Gemini focus failed, using the rules:", e)
        return None


STORY_TOP = 200


STORY_BOTTOM = 880


def story_text_h(sents, size):
    """Height of the points of the summary page (same rules as the drawing)."""
    return sum(min(6, len(wrap_px(s, font(size), W0 - 2 * PAD - 36))) * int(size * 1.3) + 20 for s in sents)


def plan_story(item):
    """Layout agent, page 2: the photo is the whole background and the text sits on a panel that is exactly as tall as the text.
    So there is never empty black space: little text -> bigger letters (up to 52 px, 60 px for one sentence) and a small panel;
    a lot of text -> smaller letters (down to 26 px), then fewer points, so the panel never gets taller than 600 px."""
    sents = list(item.get("pts") or sentences(item["riassunto"]) or [item["riassunto"][:400]])[:4]
    over = 2 * PAD + 38 + 22
    while True:
        top = 60 if len(sents) == 1 else 50
        size = top
        while size > 26 and over + story_text_h(sents, size) > STORY_MAX:
            size -= 2
        if over + story_text_h(sents, size) <= STORY_MAX or len(sents) <= 1:
            break
        sents = sents[:-1]
    panel_h = over + story_text_h(sents, size)
    return dict(variant="photo background + text panel", font=size, panel_h=panel_h, points=len(sents), sents=sents,
                empty_px=0, empty_pct=0.0)

def slide_kinds(item, trim=True):
    """Which pages the carousel has: cover, story, quote (only if real), detail (only if useful), final (no photo).
    Every photo page gets its own DIFFERENT photo: with few photos the last text pages are dropped, never repeated."""
    ha = has_summary(item)
    text_pages = (["story"] if ha else []) + (["quote"] if ha and item.get("quotes") else []) + (["detail"] if ha and item.get("detail") else [])
    if trim:
        text_pages = text_pages[:max(0, len(item.get("imgs") or []) - 1)]
    return ["cover"] + text_pages + ["final"]


def layout_agent(item, plan_kinds):
    """Layout agent: runs after the journalist and before make_slides. Decides, page by page, which photo is the background
    (page k gets photo k: never the same photo twice) and the size of the text. The choices go in item['layout'] and in the dossier (.json)."""
    imgs = item.get("imgs") or []
    focus = {}
    counter = [0]

    def photo(kind):
        counter[0] += 1                      # cover = photo 0, the next photo pages = 1, 2, 3
        k = counter[0]
        if k >= len(imgs):
            return dict(photo_index=None, note="no photo left")
        if k not in focus:
            focus[k] = gemini_focus(imgs[k])
        f, how = 0.3, "rule: normal"
        if focus[k] is not None:
            f, how = focus[k], "Gemini: faces at this height"
        return dict(photo_index=k, photo_ratio=round(imgs[k].width / imgs[k].height, 2), focus_y=round(f, 2), focus_x=0.5, zoom=1.0, focus_how=how)

    lay = {}
    for kind in plan_kinds:
        if kind == "cover":
            lay["cover"] = dict(note="whole page headline, photo 0 darkened behind it")
        elif kind == "story":
            lay["story"] = dict(plan_story(item), **photo("story"))
        elif kind == "final":
            lay["final"] = dict(note="no photo: full-screen question in the centre, big faint '?' and a comment cue as fillers")
        else:
            lay[kind] = dict(variant="photo background + text panel", **photo(kind))
    item["layout"] = lay
    print("Layout agent:", {k: (v.get("variant") or v.get("note", "")[:40]) for k, v in lay.items()})
    return lay


def pick(item, i):
    """Photo number i of the news (cycles if there are fewer). Returns (photo, address) or (None, "")."""
    imgs, urls = item.get("imgs") or [], item.get("img_urls") or []
    if not imgs:
        return None, ""
    k = i % len(imgs)
    return imgs[k], (urls[k] if k < len(urls) else "")


def motif(img, d, item, x, y, w, h):
    """Sober graphic used when there is no real photo: audio bars + the artist (or the kind of news). No fake pictures."""
    d.rectangle([x, y, x + w, y + h], fill=(18, 13, 30), outline=PURPLE, width=2)
    rnd = random.Random(int(hashlib.sha1(item["id"].encode()).hexdigest()[:8], 16))
    n = 44
    bw = (w - 44) / n
    for i in range(n):
        bh = int((0.2 + 0.6 * rnd.random()) * max(h - 80, 20))
        bx = x + 22 + i * bw
        d.rectangle([bx, y + h - 20 - bh, bx + bw * 0.62, y + h - 20], fill=(62, 40, 112))
    label = (artists_in(item) or [kind_of(item)])[0].upper()
    size = 60
    while size > 24 and font(size, True).getlength(label) > w - 44:
        size -= 2
    d.text((x + 22, y + 16), label, font=font(size, True), fill=PURPLE)


def visual(img, d, item, idx, x, y, w, h, lay=None):
    """The picture area of a page: a photo from the news, or the sober graphic. Returns info for the dossier.
    lay = the choices of the layout agent (which photo, where the focus is)."""
    lay = lay or {}
    im, url = pick(item, idx)
    focus = 0.15 if h <= LOW_STRIP else 0.35
    if h <= LOW_STRIP and pick_wide(item) is not None:
        im, url = pick(item, pick_wide(item))
    if lay.get("photo_index") is not None and item.get("imgs"):
        k = lay["photo_index"] % len(item["imgs"])
        im, url = pick(item, k)
        focus = lay.get("focus_y", focus)
    if im is not None:
        img.paste(fit_photo(im, w, h, focus), (x, y))
        d.rectangle([x, y, x + w, y + h], outline=PURPLE, width=2)
        credit(img, d, x + 2, y + h - 2, "Photo: " + (item.get("fonte") or "source"))
        return dict(type="photo", photo_url=url, credit="Photo: " + photo_credit(item), article=item.get("link_vero") or item.get("link", ""))
    motif(img, d, item, x, y, w, h)
    return dict(type="graphic", note="no authentic photo found: sober audio-bars graphic with the artist or the kind of news")


def label_of(item):
    return "NEWS" if not item.get("fatto") else "STORY"


def slide_detail(item, issue, n, tot, idx):
    """One useful extra detail: context or a checked curiosity (only made when there is one). Photo behind, text on a panel."""
    img, d, info = photo_page(item, idx, (item.get("layout") or {}).get("detail"))
    iw = W0 - 2 * PAD
    size, lines = 50, []
    while True:
        lines = wrap_px(item["detail"], font(size, True), iw)
        if (len(lines) <= 8 and len(lines) * int(size * 1.25) <= STORY_MAX - 2 * PAD - 60) or size <= 30:
            break
        size -= 2
    lines = lines[:8]
    ph = 2 * PAD + 38 + 24 + len(lines) * int(size * 1.25)
    y0 = PANEL_BOTTOM - ph
    shade(img, PANEL_X0, y0, PANEL_X1, PANEL_BOTTOM)
    d = ImageDraw.Draw(img)
    tag(d, PANEL_X0 + PAD, y0 + PAD, "DID YOU KNOW" if item.get("fatto") else "CONTEXT")
    y = y0 + PAD + 38 + 24
    for ln in lines:
        d.text((PANEL_X0 + PAD, y), ln, font=font(size, True), fill=WHITE)
        y += int(size * 1.25)
    chrome(img, label_of(item), issue, n, tot)
    return img, dict(kind="context", text=item["detail"], image=info, layout="photo background, text panel at the bottom: tag + one detail in bold")


def slide_final(item, issue, n, tot, idx):
    """Last page: no photo. The question for the community is in the centre of the page, with two light fillers
    (a big faint question mark and a 'comment below' cue) and the source in small letters at the bottom."""
    img = background()
    d = ImageDraw.Draw(img)
    q = item["question"]
    # filler 1: big faint '?' in the lower right corner of the frame
    fq = font(620, True)
    bb = d.textbbox((0, 0), "?", font=fq)
    d.text((S - 118 - (bb[2] - bb[0]) - bb[0], 905 - (bb[3] - bb[1]) - bb[1]), "?", font=fq, fill=(31, 22, 54))
    # the question, centred
    iw = W0 - 60
    qs = 66
    while qs > 34 and len(wrap_px(q, font(qs, True), iw)) > 5:
        qs -= 2
    lines = wrap_px(q, font(qs, True), iw)
    lh = int(qs * 1.2)
    block = 38 + 34 + len(lines) * lh
    y = (S - block) // 2 - 20
    f = font(22, True)
    tw = int(d.textlength("YOUR TAKE", font=f)) + 28
    d.rectangle([(S - tw) // 2, y, (S + tw) // 2, y + 38], fill=PURPLE)
    d.text(((S - tw) // 2 + 14, y + 6), "YOUR TAKE", font=f, fill=(15, 10, 25))
    y += 38 + 34
    for ln in lines:
        d.text(((S - d.textlength(ln, font=font(qs, True))) // 2, y), ln, font=font(qs, True), fill=WHITE)
        y += lh
    # filler 2: comment cue under the question (small purple square, line of text, little arrow pointing down)
    y += 26
    cue = item.get("cue") if item.get("cue") in CUES else "COMMENT BELOW"
    fc = font(24, True)
    cw = int(d.textlength(cue, font=fc))
    cx = (S - cw) // 2
    d.text((cx, y), cue, font=fc, fill=PURPLE)
    ax = S // 2
    d.polygon([(ax - 11, y + 44), (ax + 11, y + 44), (ax, y + 60)], fill=PURPLE)
    # source in small letters
    outlet = item.get("fonte") or "HRTZ CULTURE archive"
    link = item.get("link_vero") or item.get("link", "")
    dom = urlparse(link).netloc.replace("www.", "") if link.startswith("http") and "news.google.com" not in link else ""
    src = "SOURCE: " + outlet + ((" · " + dom) if dom else "")
    fs = font(22)
    d.text(((S - d.textlength(src, font=fs)) // 2, 890), src, font=fs, fill=GREY)
    chrome(img, label_of(item), issue, n, tot)
    return img, dict(kind="source_and_question", text=dict(source=outlet, link=link, question=q),
                     image=dict(type="none", note="full-screen question page, no photo"),
                     layout="no photo: question centred, big faint '?' and a comment cue as fillers, source small at the bottom")


def slide_story(item, issue, n, tot, idx):
    """Summary page: the photo is the background, the main points sit on a panel at the bottom. The layout agent chose the sizes."""
    img, d, info = photo_page(item, idx, (item.get("layout") or {}).get("story"))
    lay = (item.get("layout") or {}).get("story") or plan_story(item)
    sents, size, ph = lay.get("sents") or plan_story(item)["sents"], lay["font"], lay["panel_h"]
    y0 = PANEL_BOTTOM - ph
    shade(img, PANEL_X0, y0, PANEL_X1, PANEL_BOTTOM)
    d = ImageDraw.Draw(img)
    tag(d, PANEL_X0 + PAD, y0 + PAD, "THE STORY")
    y = y0 + PAD + 38 + 22
    for s in sents:
        d.rectangle([PANEL_X0 + PAD, y + int(size * 0.35), PANEL_X0 + PAD + 14, y + int(size * 0.35) + 14], fill=PURPLE)
        y = draw_text(d, s, PANEL_X0 + PAD + 36, y, W0 - 2 * PAD - 36, size, size, 6, WHITE, False, 1.3) + 20
    chrome(img, label_of(item), issue, n, tot)
    return img, dict(kind="summary", text=sents, image=info,
                     layout="photo background, text panel at the bottom: tag THE STORY, then the points with purple squares")


def slide_quote(item, issue, n, tot, idx):
    """A real quote, word for word, with who said it and where it comes from. Photo behind, text on a panel."""
    img, d, info = photo_page(item, idx, (item.get("layout") or {}).get("quote"))
    q = item["quotes"][0]
    iw = W0 - 2 * PAD
    size = 46
    while size > 28 and len(wrap_px(q["text"], font(size, True), iw)) * int(size * 1.25) > STORY_MAX - 2 * PAD - 80 - 90:
        size -= 2
    lines = wrap_px(q["text"], font(size, True), iw)[:10]
    ph = 2 * PAD + 70 + len(lines) * int(size * 1.25) + 20 + 40 + 34
    y0 = PANEL_BOTTOM - ph
    shade(img, PANEL_X0, y0, PANEL_X1, PANEL_BOTTOM)
    d = ImageDraw.Draw(img)
    d.text((PANEL_X0 + PAD, y0 + PAD - 40), "“", font=font(150, True), fill=PURPLE)
    y = y0 + PAD + 70
    for ln in lines:
        d.text((PANEL_X0 + PAD, y), ln, font=font(size, True), fill=WHITE)
        y += int(size * 1.25)
    y += 20
    d.text((PANEL_X0 + PAD, y), "— " + q["who"], font=font(28, True), fill=PURPLE)
    d.text((PANEL_X0 + PAD, y + 40), "Source: " + (item.get("fonte") or ""), font=font(22), fill=GREY)
    chrome(img, label_of(item), issue, n, tot)
    return img, dict(kind="quote", text=q["text"], speaker=q["who"], quote_source=item.get("link_vero") or item.get("link", ""),
                     image=info, layout="photo background, text panel at the bottom: big quote mark, quote in bold, speaker and source")


def make_slides(item, issue):
    """Carousel: 1 headline, 2 summary, 3 quote (only if real and with a named speaker), 4 context (only if useful), last: source + question.
    Returns (images, plan). The plan is saved as the dossier of the post."""
    kinds = slide_kinds(item)
    tot = len(kinds)
    out, plan = [], []
    for i, k in enumerate(kinds, 1):
        if k == "cover":
            im, url = pick(item, 0)
            sl = slide_cover(item, issue, tot)
            meta = dict(kind="headline", text=dict(headline=item.get("h") or item["titolo"], subtitle=item.get("sub", "")),
                        image=(dict(type="photo", photo_url=url, credit="Photo: " + photo_credit(item))
                               if im is not None else dict(type="template logo", note="no authentic photo found: logo and big headline")),
                        layout="headline big at the bottom, tag NEWS above it, photo darkened behind if there is one")
        elif k == "story":
            sl, meta = slide_story(item, issue, i, tot, 1)
        elif k == "quote":
            sl, meta = slide_quote(item, issue, i, tot, 2)
        elif k == "detail":
            sl, meta = slide_detail(item, issue, i, tot, 3)
        else:
            sl, meta = slide_final(item, issue, i, tot, 0)
        out.append(sl)
        meta["slide"] = i
        plan.append(meta)
    return out, plan





# ---------------------------------------------------------------- Instagram
def ig_token():
    """Instagram token: IG_ACCESS_TOKEN if you set one, otherwise the same Page token used for Facebook (FB_PAGE_ACCESS_TOKEN)."""
    return (os.environ.get("IG_ACCESS_TOKEN", "").strip() or os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip())


def graph_error(r):
    try:
        e = r.json().get("error", {})
        return "%s (code %s, sub %s)" % (e.get("message", r.text[:200]), e.get("code"), e.get("error_subcode"))
    except Exception:
        return r.text[:200]


def ig(path, **data):
    uid, tok = os.environ["IG_USER_ID"].strip(), ig_token()
    r = requests.post(f"https://graph.facebook.com/v21.0/{uid}/{path}",
                      data=dict(access_token=tok, **data), timeout=60)
    if r.status_code >= 400:
        raise RuntimeError("Instagram %s failed: %s%s" % (path, graph_error(r), " | HINT: the token has no valid Page permissions: use the Page token from me/accounts (generated with pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic, instagram_content_publish)" if "impersonating" in r.text else ""))
    return r.json()["id"]


def wait_ready(cid):
    tok = ig_token()
    for _ in range(20):
        s = requests.get(f"https://graph.facebook.com/v21.0/{cid}",
                         params=dict(fields="status_code", access_token=tok), timeout=30).json()
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") == "ERROR":
            raise RuntimeError("Instagram rejected an image: " + str(s))
        time.sleep(3)


def ig_preflight():
    """Read-only check of the Instagram / Facebook credentials, printed in the log, before anything is published.
    Returns an explanation string when something is clearly wrong, otherwise ''."""
    tok = ig_token()
    uid = os.environ.get("IG_USER_ID", "").strip()
    pid = os.environ.get("FB_PAGE_ID", "").strip()
    if not tok or not uid:
        return "IG_USER_ID or the token is missing"
    base = "https://graph.facebook.com/v21.0/"
    problem = ""
    try:
        r = requests.get(base + "me", params=dict(fields="id,name", access_token=tok), timeout=30)
        me = r.json()
        if r.status_code >= 400:
            print("Instagram check: token rejected by Meta:", graph_error(r))
            return "the token is not accepted by Meta (expired, revoked or wrong secret)"
        print("Instagram check: the token belongs to '%s' (id %s)" % (me.get("name"), me.get("id")))
        if pid and me.get("id") != pid:
            problem = ("the token is NOT the Page token of the Page FB_PAGE_ID (%s): it belongs to '%s'. "
                       "In Graph API Explorer run me/accounts and copy the access_token of the Page HRTZ Culture, not the user token" % (pid, me.get("name")))
            print("Instagram check: WARNING,", problem)
        if pid:
            r = requests.get(base + pid, params=dict(fields="name,instagram_business_account{id,username}", access_token=tok), timeout=30)
            if r.status_code < 400:
                ib = r.json().get("instagram_business_account") or {}
                if ib:
                    print("Instagram check: the Page is linked to the Instagram account @%s (id %s)" % (ib.get("username"), ib.get("id")))
                    if ib.get("id") != uid:
                        problem = "IG_USER_ID (%s) is not the Instagram account linked to the Page (%s, @%s): fix the secret IG_USER_ID" % (uid, ib.get("id"), ib.get("username"))
                        print("Instagram check: WARNING,", problem)
                else:
                    problem = "the Page has no Instagram professional account linked (or the token lacks the instagram permissions)"
                    print("Instagram check: WARNING,", problem)
            else:
                print("Instagram check: Page lookup failed:", graph_error(r))
        r = requests.get(base + uid, params=dict(fields="username", access_token=tok), timeout=30)
        print("Instagram check: IG_USER_ID", "-> @" + str(r.json().get("username")) if r.status_code < 400 else "-> lookup failed: " + graph_error(r))
    except Exception as e:
        print("Instagram check skipped:", str(e)[:100])
    return problem


def publish_carousel(urls, text):
    why = ig_preflight()
    if why:
        raise RuntimeError("Instagram not published, credentials problem: " + why)
    kids = []
    for u in urls:
        k = ig("media", image_url=u, is_carousel_item="true")
        wait_ready(k); kids.append(k)
    cid = ig("media", media_type="CAROUSEL", children=",".join(kids), caption=text)
    wait_ready(cid)
    return ig("media_publish", creation_id=cid)


# ---------------------------------------------------------------- Facebook page (cross-post)
def facebook_ready():
    return bool(os.environ.get("FB_PAGE_ID", "").strip() and os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip())


def publish_facebook(paths, text):
    """Same carousel on the Facebook page: the photos are uploaded one by one (not published), then ONE post with all of them.
    Needs the secrets FB_PAGE_ID and FB_PAGE_ACCESS_TOKEN (a Page access token with pages_manage_posts). Returns the post id."""
    pid, tok = os.environ["FB_PAGE_ID"].strip(), os.environ["FB_PAGE_ACCESS_TOKEN"].strip()
    ids = []
    for p in paths:
        with open(p, "rb") as f:
            r = requests.post(f"https://graph.facebook.com/v21.0/{pid}/photos", data=dict(published="false", access_token=tok),
                              files={"source": f}, timeout=120)
        r.raise_for_status()
        ids.append(r.json()["id"])
    data = {"message": text, "access_token": tok}
    for i, mid in enumerate(ids):
        data["attached_media[%d]" % i] = json.dumps({"media_fbid": mid})
    r = requests.post(f"https://graph.facebook.com/v21.0/{pid}/feed", data=data, timeout=60)
    r.raise_for_status()
    return r.json().get("id")


def pick_news(history):
    feeds = list(CFG["feeds"])
    for a in CFG.get("artisti_emergenti", []):   # one search per emerging artist you follow
        feeds.append("https://news.google.com/rss/search?q=%22" + a.replace(" ", "+") + "%22+when%3A14d&hl=en-US&gl=US&ceid=US:en")
    # Bing News searches: their links hold the real article address, so the article can be opened (Google News links often cannot)
    for q in ["hard house", "hard dance", "trance music", "trance DJ", "psytrance", "uplifting trance", "hard trance"] + list(CFG.get("artisti_emergenti", [])):
        feeds.append("https://www.bing.com/news/search?q=" + quote_plus(q) + "&format=rss&setlang=en-US")
    kws = list(CFG["parole_chiave"]) + list(CFG.get("artisti_emergenti", []))
    return collect(feeds, kws, CFG["max_eta_giorni"], history)


def pick_curiosity(history):
    """Curiosity found online: articles from magazines about history, origins, records, 'did you know'..."""
    ok = collect(CFG["feeds_curiosita"], CFG["parole_chiave"], CFG["max_eta_curiosita_giorni"],
                 history, CFG["parole_curiosita"])
    if ok:
        c = ok[0]
        c["fatto"] = True
        return c
    seen = {h["id"] for h in history}
    for f in load(FACTS_PATH, []):
        fid = "f" + hashlib.sha1(f["testo"].encode()).hexdigest()[:11]
        if fid not in seen:
            return dict(id=fid, titolo=f["testo"], riassunto="", link=f.get("fonte", ""),
                        fonte=f.get("fonte", ""), fatto=True, propria=True, data=None, foto="")
    return None


WIKI_UA = {"User-Agent": "HRTZ-CULTURE-bot/1.0 (https://github.com/alce08yt/bot-igpage; Instagram news page) python-requests"}
NAME_STOP = set("""team up new out now drops drop announces announce releases release returns return joins join reveals reveal
launches launch debut debuts unveils unveil shares share premieres premiere tour festival line-up lineup tickets album single
ep remix music track tracks video watch listen the a an and for with on at in of to from by is are has have will this that
his her their they after before first final official exclusive live set sets mix mixes label records record dj djs
hard dance house trance techno psytrance brings revealed return returns return back big biggest massive
january february march april may june july august september october november december""".split())
NAME_JOIN = {"de", "van", "von", "der", "den", "la", "le", "di", "da", "du"}


def norm_name(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t or "")
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in t if not unicodedata.combining(c)).lower()).strip()


def regex_subjects(item):
    """Fallback without Gemini: names of artists/places in the title (groups of capitalised words) + artists from the config."""
    out = list(artists_in(item))
    toks = re.findall(r"[A-Za-z0-9À-ÿ'’\-\.]+|[,&:;|]", item.get("titolo", ""))
    group = []

    def flush():
        g = list(group)
        while g and g[-1].lower() in NAME_JOIN:
            g.pop()
        words = [w for w in g if w.lower() not in NAME_JOIN]
        if words and not all(w.lower() in NAME_STOP for w in words) and len(" ".join(g)) > 3:
            while g and g[0].lower() in NAME_STOP:
                g.pop(0)
            name = " ".join(g).strip(" .,-")
            if len(name) > 3 and name not in out:
                out.append(name)
        group.clear()

    for w in toks:
        if (w[:1].isupper() or w[:1].isdigit()) and w.lower() not in NAME_STOP:
            group.append(w)
        elif w.lower() in NAME_JOIN and group:
            group.append(w)
        else:
            flush()
    flush()
    return out[:4]


def subject_names(item):
    """Who or what the news is about (artists first, then places/festivals/labels). Gemini if available, otherwise the title."""
    text = ((item.get("titolo") or "") + ". " + (item.get("testo") or item.get("riassunto") or ""))[:2500]
    if llm_ready():
        try:
            prompt = ("From this news text list the 1 to 3 main subjects that a photo could show: DJs/artists/groups first, then festivals, clubs or labels. "
                      "Use the exact names as written in the text, never invent. "
                      'Return JSON only: {"subjects": ["name", ...]}\n\n' + text)
            subs = llm_json(prompt, timeout=40, temperature=0)[0].get("subjects") or []
            subs = [s.strip() for s in subs if isinstance(s, str) and 2 < len(s.strip()) < 60][:3]
            if subs:
                return subs
        except Exception as e:
            print("AI subjects failed, using the title:", e)
    return regex_subjects(item)

SCENE_RX = re.compile(r"\b(dj|djs|disc jockey|electronic|electro|techno|trance|house|hardstyle|hardcore|dance|edm|rave|club|nightclub|festival|record label|drum and bass|dnb)\b", re.I)


def known_artist(name):
    return norm_name(name) in {norm_name(a) for a in list(CFG.get("artisti_emergenti", [])) + list(CFG.get("artisti_noti", []))}


def deezer_is_electronic(aid):
    """Genre check through the artist's top tracks: Prince (pop / rock / R&B) must never pass for a hard house DJ named 'the Prince'."""
    try:
        top = requests.get("https://api.deezer.com/artist/%s/top" % aid, params={"limit": 4}, headers=WIKI_UA, timeout=20).json().get("data", [])
        for t in top[:3]:
            alb = (t.get("album") or {}).get("id")
            if not alb:
                continue
            g = requests.get("https://api.deezer.com/album/%s" % alb, headers=WIKI_UA, timeout=20).json().get("genres", {}).get("data", [])
            if any(re.search(r"electro|dance|techno|house|trance|edm|drum", x.get("name", ""), re.I) for x in g):
                return True
    except Exception as e:
        print("Deezer genre check failed:", str(e)[:80])
    return False


def deezer_photos(name):
    """Official artist picture from Deezer (public search, no key). Only if the name matches exactly AND the artist makes electronic music."""
    out = []
    try:
        r = requests.get("https://api.deezer.com/search/artist", params={"q": name, "limit": 5}, headers=WIKI_UA, timeout=20)
        for a in r.json().get("data", []):
            if norm_name(a.get("name")) == norm_name(name):
                u = a.get("picture_xl") or a.get("picture_big") or ""
                if not u or "/images/artist//" in u:
                    break
                if deezer_is_electronic(a.get("id")):
                    out.append((u, "Deezer"))
                else:
                    print("   Deezer: '%s' is not an electronic artist, photo not used" % a.get("name"))
                break
    except Exception as e:
        print("Deezer search failed:", str(e)[:80])
    return out


def commons_photos(name, want=3):
    """Photos from Wikimedia Commons whose file name contains the whole name. Only free licences (CC / public domain)."""
    out = []
    if len(norm_name(name).split()) < 2 and not known_artist(name):
        return out   # one common word ("Prince", "Avalon") is ambiguous: never trust a name search for it
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=WIKI_UA, timeout=25, params={
            "action": "query", "generator": "search", "gsrsearch": name, "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo",
            "iiprop": "url|size|extmetadata", "iiurlwidth": 1600, "format": "json"})
        pages = sorted((r.json().get("query", {}).get("pages", {})).values(), key=lambda p: p.get("index", 99))
        toks = [t for t in norm_name(name).split() if len(t) >= 3]
        for p in pages:
            title = norm_name(p.get("title", "").replace("File:", ""))
            ii = (p.get("imageinfo") or [{}])[0]
            meta_ = ii.get("extmetadata") or {}
            lic = (meta_.get("LicenseShortName") or {}).get("value", "")
            url = ii.get("thumburl") or ii.get("url") or ""
            if not toks or not all(t in title for t in toks):
                continue
            ctx = " ".join(clean((meta_.get(k) or {}).get("value", "")) for k in ("Categories", "ImageDescription", "ObjectName"))
            if not SCENE_RX.search(ctx):   # the file must be tagged as DJ / electronic / festival / club: not just share the name
                continue
            if not re.search(r"\.(jpe?g|png)$", ii.get("url", ""), re.I) or re.search(r"logo|poster|flyer|map|signature|cover|album", title):
                continue
            if ii.get("width", 0) < 900 or not re.match(r"(CC|Public domain|PD)", lic, re.I):
                continue
            who = clean((meta_.get("Artist") or {}).get("value", ""))[:40]
            out.append((url, "Wikimedia Commons%s (%s)" % (" / " + who if who else "", lic)))
            if len(out) >= want:
                break
    except Exception as e:
        print("Commons search failed:", str(e)[:80])
    return out

def wikipedia_photo(name):
    """Main picture of the Wikipedia page about the subject, only if the title matches the name AND the page is about a DJ / producer /
    electronic act / club / festival (so 'Prince' the singer is never used for a club called the Prince)."""
    if len(norm_name(name).split()) < 2 and not known_artist(name):
        return []
    try:
        r = requests.get("https://en.wikipedia.org/w/api.php", headers=WIKI_UA, timeout=20, params={
            "action": "query", "generator": "search", "gsrsearch": name, "gsrlimit": 3, "prop": "pageimages|description",
            "piprop": "original", "format": "json"})
        pages = sorted((r.json().get("query", {}).get("pages", {})).values(), key=lambda p: p.get("index", 99))
        toks = [t for t in norm_name(name).split() if len(t) >= 3]
        for p in pages:
            if toks and all(t in norm_name(p.get("title", "")) for t in toks) and (p.get("original") or {}).get("source"):
                if not SCENE_RX.search((p.get("description") or "") + " " + p.get("title", "")):
                    print("   Wikipedia: '%s' (%s) is not about the dance scene, photo not used" % (p.get("title"), p.get("description", "")))
                    continue
                u = p["original"]["source"]
                if re.search(r"\.(jpe?g|png)$", u, re.I):
                    return [(u, "Wikipedia")]
    except Exception as e:
        print("Wikipedia search failed:", str(e)[:80])
    return []


def find_subject_photos(item, need=4):
    """Looks for authentic photos of the people / places named in the news, to reach `need` DIFFERENT photos in total
    (the ones from the article stay, the new ones are added; the same picture is never used twice).
    Order: Deezer artist picture, Wikimedia Commons (free licences), Wikipedia. Sets item['imgs'], ['img'], ['img_urls'], ['photo_credit']."""
    have = list(item.get("imgs") or [])
    if len(have) >= need:
        return False
    found = []
    names = subject_names(item)
    print("Photo search for:", names, "| have %d photos, need %d" % (len(have), need))
    for name in names:
        got = deezer_photos(name) + commons_photos(name) + (wikipedia_photo(name) if len(found) < 2 else [])
        print("  ", name, "->", ["%s" % c.split(" ")[0] for _, c in got] or "nothing")
        found += got
        if len(found) >= 8:
            break
    if not found:
        return False
    cred = {u: c for u, c in found}
    imgs, urls = download_photos([u for u, _ in found], want=need - len(have), known=have)
    if not imgs:
        return False
    merge_credit(item, have, [cred.get(u, "") for u in urls])
    item["imgs"] = have + imgs
    item["img_urls"] = list(item.get("img_urls") or []) + urls
    item["img"] = item["imgs"][0]
    print("Photos added from the search: %d | credit: %s" % (len(imgs), item["photo_credit"]))
    return True


SCENE_QUERIES = {
    "hard": ["rave crowd lasers", "dj nightclub purple lights", "festival crowd night lights", "dj mixing neon club", "hands up crowd rave"],
    "trance": ["festival crowd lasers night", "dj festival stage lights", "crowd hands up sunset festival", "dj turntables neon", "laser show concert"],
    "default": ["dj nightclub lights", "festival crowd night", "rave lasers crowd", "dj mixer closeup neon", "electronic music festival stage"],
}
AI_SCENES = [
    "volumetric laser beams cutting through dark haze, deep violet and magenta light, empty club space",
    "abstract flowing waveforms of purple light on black, glossy chrome ribbons, depth of field",
    "tunnel of neon light rings in perspective, violet and indigo glow, fog",
    "macro of a vinyl record groove with purple light reflections, shallow depth of field, dark",
    "silhouettes-free festival stage lights and beams from behind, no people, dark atmosphere, violet haze",
    "abstract liquid metal shapes in deep purple and black, soft studio light, high detail",
]


def scene_kind(item):
    t = ((item.get("titolo") or "") + " " + (item.get("riassunto") or "")).lower()
    if re.search(r"hard ?house|hard ?dance|hardstyle|hardcore|gabber", t):
        return "hard"
    if "trance" in t:
        return "trance"
    return "default"


def pexels_photos(item, want):
    """Generic scene photos (crowd, lasers, DJ) from Pexels: real photos, free licence, no watermark. They do NOT show the artist."""
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key or want <= 0:
        return []
    rnd = random.Random(int(hashlib.sha1(item["id"].encode()).hexdigest()[:8], 16))
    queries = list(SCENE_QUERIES[scene_kind(item)])
    rnd.shuffle(queries)
    out = []
    for q in queries[:4]:
        try:
            r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key}, timeout=25,
                             params={"query": q, "per_page": 12, "orientation": "square" if rnd.random() < 0.3 else "landscape", "size": "large"})
            r.raise_for_status()
            photos = r.json().get("photos", [])
            rnd.shuffle(photos)
            for p in photos[:6]:
                src = p.get("src", {})
                u = src.get("large2x") or src.get("large") or src.get("original")
                if u:
                    out.append((u, "Pexels / " + (p.get("photographer") or "photographer")))
        except Exception as e:
            print("Pexels search failed:", str(e)[:80])
    return out


def pixabay_photos(item, want):
    """Generic scene photos from Pixabay (free key PIXABAY_API_KEY, free licence, no attribution needed). They do NOT show the artist."""
    key = os.environ.get("PIXABAY_API_KEY", "").strip()
    if not key or want <= 0:
        return []
    rnd = random.Random(int(hashlib.sha1(item["id"].encode()).hexdigest()[:8], 16) + 1)
    queries = list(SCENE_QUERIES[scene_kind(item)])
    rnd.shuffle(queries)
    out = []
    for q in queries[:4]:
        try:
            r = requests.get("https://pixabay.com/api/", timeout=25, params={
                "key": key, "q": q, "image_type": "photo", "min_width": 1200, "min_height": 800, "safesearch": "true", "per_page": 15, "order": "popular"})
            r.raise_for_status()
            hits = r.json().get("hits", [])
            rnd.shuffle(hits)
            for p in hits[:6]:
                u = p.get("largeImageURL") or p.get("webformatURL")
                if u:
                    out.append((u, "Pixabay / " + (p.get("user") or "photographer")))
        except Exception as e:
            print("Pixabay search failed:", str(e)[:80])
    return out


COMMONS_SCENE = ["crowd festival night", "laser show", "stage lights concert", "nightclub interior", "festival stage"]


def commons_scene_photos(item, want):
    """No key needed: generic crowd / lights / stage photos from Wikimedia Commons. Only CC0, public domain or CC BY (no share-alike),
    large files, no posters or logos. They do NOT show the artist."""
    if want <= 0:
        return []
    rnd = random.Random(int(hashlib.sha1(item["id"].encode()).hexdigest()[:8], 16) + 2)
    queries = list(COMMONS_SCENE)
    rnd.shuffle(queries)
    out = []
    why = {}
    for q in queries[:3]:
        try:
            r = requests.get("https://commons.wikimedia.org/w/api.php", headers=WIKI_UA, timeout=25, params={
                "action": "query", "generator": "search", "gsrsearch": q + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo",
                "iiprop": "url|size|extmetadata", "iiurlwidth": 1800, "format": "json"})
            pages = list((r.json().get("query", {}).get("pages", {})).values())
            rnd.shuffle(pages)
            for p in pages:
                ii = (p.get("imageinfo") or [{}])[0]
                meta_ = ii.get("extmetadata") or {}
                lic = (meta_.get("LicenseShortName") or {}).get("value", "")
                title = norm_name(p.get("title", ""))
                if not re.search(r"\.(jpe?g)$", ii.get("url", ""), re.I) or re.search(r"logo|poster|flyer|map|cover|album|portrait|interview|diagram|screenshot", title):
                    why["type/title"] = why.get("type/title", 0) + 1
                    continue
                if ii.get("width", 0) < 1600 or ii.get("height", 0) < 900:
                    why["too small"] = why.get("too small", 0) + 1
                    continue
                if not (re.match(r"(CC0|Public domain|PD)", lic, re.I) or (re.match(r"CC BY", lic, re.I) and "SA" not in lic.upper())):
                    why["licence " + (lic or "none")[:14]] = why.get("licence " + (lic or "none")[:14], 0) + 1
                    continue
                who = clean((meta_.get("Artist") or {}).get("value", ""))[:40]
                out.append((ii.get("thumburl") or ii.get("url"), "Wikimedia Commons%s (%s)" % (" / " + who if who else "", lic)))
                if len(out) >= want * 3:
                    print("   Commons stock: %d candidates for '%s'" % (len(out), q))
                    return out
            print("   Commons stock: query '%s' -> %d pages, %d usable so far | rejected: %s" % (q, len(pages), len(out), dict(sorted(why.items(), key=lambda kv: -kv[1])[:4])))
        except Exception as e:
            print("Commons scene search failed:", str(e)[:80])
    return out


def merge_credit(item, have, new_credits):
    """Photos credit line = article source (if the article's photos are kept) + the sites where the new photos came from."""
    base = (item.get("photo_credit") or ("courtesy of " + item["fonte"] if item.get("fonte") else "")) if have else ""
    parts = [base] if base else []
    for c in new_credits:
        if c and c not in parts:
            parts.append(c)
    item["photo_credit"] = ", ".join(parts)


def add_scene_photos(item, need):
    """Still not enough photos: generic scene photos (Pexels / Pixabay if you have a key, otherwise Wikimedia Commons), clearly credited as stock."""
    have = list(item.get("imgs") or [])
    want = need - len(have)
    found = pexels_photos(item, want) + pixabay_photos(item, want)
    if len(found) < want * 2:
        found += commons_scene_photos(item, want)     # no key needed
    if not found:
        return False
    cred = {u: c for u, c in found}
    imgs, urls = download_photos([u for u, _ in found], want=need - len(have), known=have)
    if not imgs:
        return False
    merge_credit(item, have, ["%s (stock)" % cred.get(u, "stock") for u in urls])
    item["imgs"] = have + imgs
    item["img_urls"] = list(item.get("img_urls") or []) + urls
    item["img"] = item["imgs"][0]
    item["stock_used"] = True
    print("Stock photos added: %d | credit: %s" % (len(imgs), item["photo_credit"]))
    return True


def gemini_image(prompt, key):
    """One abstract background from a Gemini image model. Returns a PIL image or None."""
    if _GEM.get("down") or _GEM.get("img_down"):
        return None
    slow = 0
    names = []
    try:
        r = requests.get(GEMINI_URL + "/models", params={"key": key, "pageSize": 200}, timeout=30)
        for m in r.json().get("models", []):
            n = m.get("name", "").replace("models/", "")
            if "image" in n and "generateContent" in m.get("supportedGenerationMethods", []) and not re.search(r"preview|exp|imagen", n):
                names.append(n)
    except Exception as e:
        print("Gemini image models list failed:", str(e)[:80])
    names = sorted(names, key=lambda n: ("flash" not in n, n), reverse=False)[:3] or ["gemini-3.1-flash-image"]
    for model in names:
        for cfg in ({"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1"}}, {"responseModalities": ["TEXT", "IMAGE"]}):
            try:
                r = requests.post("%s/models/%s:generateContent" % (GEMINI_URL, model), params={"key": key}, timeout=75,
                                  json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": cfg})
                if r.status_code >= 400:
                    continue
                for part in r.json()["candidates"][0]["content"]["parts"]:
                    d = part.get("inlineData") or part.get("inline_data")
                    if d and d.get("data"):
                        return Image.open(io.BytesIO(base64.b64decode(d["data"]))).convert("RGB")
            except Exception as e:
                print("Gemini image failed:", model, str(e)[:80])
                slow += 1
                if slow >= 2:      # the image service is not answering: stop here, do not wait for every model
                    _GEM["img_down"] = True
                    return None
    return None


def add_abstract_backgrounds(item, need):
    """Last resort (only if config 'sfondi_ai' is true): abstract light / laser backgrounds made with Gemini, in the HRTZ purple palette.
    Never people, never text. Marked as AI-generated in the caption and in the dossier."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    have = list(item.get("imgs") or [])
    if not key or not CFG.get("sfondi_ai", True) or len(have) >= need:
        return False
    rnd = random.Random(int(hashlib.sha1(item["id"].encode()).hexdigest()[:8], 16))
    scenes = list(AI_SCENES)
    rnd.shuffle(scenes)
    added = []
    hashes = [ahash(i) for i in have]
    for sc in scenes:
        if len(have) + len(added) >= need:
            break
        im = gemini_image("Abstract atmospheric background for a premium electronic music news post: %s. Dark, moody, cinematic, "
                          "fine film grain, square format. Absolutely no people, no faces, no text, no letters, no logos, no watermark." % sc, key)
        if im is None or min(im.size) < 700:
            continue
        h = ahash(im)
        if any(same_photo(h, x) for x in hashes):
            continue
        hashes.append(h)
        grain = Image.effect_noise(im.size, 14).convert("RGB")
        im = ImageChops.add(im, grain.point(lambda v: v // 14))   # same fine grain as the template
        added.append(im)
    if not added:
        return False
    merge_credit(item, have, ["abstract visuals generated with AI"])
    item["imgs"] = have + added
    item["img_urls"] = list(item.get("img_urls") or []) + ["ai-generated"] * len(added)
    item["img"] = item["imgs"][0]
    item["ai_visuals"] = True
    print("AI abstract backgrounds added: %d" % len(added))
    return True


def photo_credit(item):
    """Credit line for the photos: the article source, or the sites where the photos were searched."""
    return item.get("photo_credit") or ("courtesy of " + (item.get("fonte") or "the source"))


IG_RESERVED = {"p", "reel", "reels", "explore", "accounts", "stories", "tv", "share", "about", "direct", "web", "legal", "developer", "privacy", "press", "login"}
HANDLE_STRICT = re.compile(r"\b(dj|disc jockey|electronic|techno|trance|house music|hardstyle|gabber|dance music|edm|nightclub|night club|music festival|record label)\b", re.I)
HANDLE_TAGS = re.compile(r"electronic|techno|house|trance|hardstyle|hardcore|dance|edm|drum|rave|dj", re.I)
HANDLES_PATH = os.path.join(BASE, "data", "handles.json")
BAD_CAPTION = re.compile(r"(dive into|buckle up|get ready|unleash|electrify|electrifying|game[- ]?chang|sonic journey|by storm|don'?t miss|mark your calendar|"
                         r"banger|stay tuned|obsessed|mind[- ]?blow|epic|insane|unreal|next level|must[- ]?(see|hear|watch)|hits different|speaks volumes|"
                         r"a testament to|in a world|whether you|tapestry|ever-evolving|landscape of)", re.I)


def ig_links_from_page(page):
    """Instagram profiles linked inside the article (HTML links or reader-mode markdown): [(handle, anchor text), ...]."""
    out = []
    for h, txt in re.findall(r"<a[^>]+href=[\"']https?://(?:www\.)?instagram\.com/([A-Za-z0-9_.]{2,30})/?[^\"']*[\"'][^>]*>(.*?)</a>", page or "", re.S | re.I):
        out.append((h, clean(re.sub(r"<[^>]+>", " ", txt))))
    for txt, h in re.findall(r"\[([^\]]*)\]\(https?://(?:www\.)?instagram\.com/([A-Za-z0-9_.]{2,30})/?[^)]*\)", page or "", re.I):
        out.append((h, clean(txt)))
    seen, res = set(), []
    for h, t in out:
        if h.lower() in IG_RESERVED or h.lower() in seen:
            continue
        seen.add(h.lower())
        res.append((h, t))
    return res


def mention_entities(item):
    """Named artists / groups / labels / festivals / clubs in the news (max 6). Gemini reads the text; each name must really appear in it."""
    text = ((item.get("titolo") or "") + ". " + (item.get("testo") or item.get("riassunto") or ""))[:5000]
    nt = norm_name(text)
    ents = []
    if llm_ready():
        try:
            prompt = ("List every named artist, group, record label, festival or club mentioned in this news text that could have an Instagram account "
                      "(max 6, most important first). Use the exact spelling used in the text, never add names that are not in it. "
                      'Return JSON only: {"entities": [{"name": "...", "kind": "artist|label|festival|venue"}]}\n\n' + text)
            for e in llm_json(prompt, timeout=40, temperature=0)[0].get("entities", [])[:6]:
                n = (e.get("name") or "").strip()
                if 2 < len(n) < 60 and norm_name(n) and norm_name(n) in nt:
                    ents.append((n, e.get("kind", "artist")))
            item["entities_ai"] = bool(ents)
        except Exception as e:
            print("AI entities failed, using the title:", str(e)[:80])
    if not ents:
        ents = [(n, "artist") for n in regex_subjects(item)]
    return ents


def _hn(s):
    return re.sub(r"[^a-z0-9]", "", norm_name(s))


def link_handle(name, links):
    """A profile linked in the article whose handle or link text matches the name."""
    n = _hn(name)
    toks = [t for t in norm_name(name).split() if len(t) >= 3]
    for h, txt in links:
        hn, tn = _hn(h), _hn(txt)
        if len(n) >= 3 and n == tn:     # the link text is exactly the name
            return h
        if len(n) >= 4 and (n in hn or (len(hn) >= 4 and hn in n) or n == tn):
            return h
        if toks and len(toks) >= 2 and all(t in norm_name(txt) or t in hn for t in toks):
            return h
    return None


def wikidata_handle(name):
    """Instagram username (property P2003) of the Wikidata entry, only if it is a DJ / electronic act / club / festival / label."""
    try:
        r = requests.get("https://www.wikidata.org/w/api.php", headers=WIKI_UA, timeout=20,
                         params={"action": "wbsearchentities", "search": name, "language": "en", "limit": 5, "format": "json"})
        for e in r.json().get("search", []):
            if _hn(e.get("label", "")) != _hn(name) or not HANDLE_STRICT.search(e.get("description", "")):
                continue
            c = requests.get("https://www.wikidata.org/w/api.php", headers=WIKI_UA, timeout=20,
                             params={"action": "wbgetentities", "ids": e["id"], "props": "claims", "format": "json"})
            for cl in c.json().get("entities", {}).get(e["id"], {}).get("claims", {}).get("P2003", []):
                if cl.get("rank") != "deprecated":
                    v = cl.get("mainsnak", {}).get("datavalue", {}).get("value")
                    if isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_.]{1,30}", v):
                        return v
    except Exception as e:
        print("Wikidata handle search failed:", str(e)[:80])
    return None


def musicbrainz_handle(name):
    """Instagram link listed on MusicBrainz, only for an artist with the same name tagged as electronic / dance / DJ."""
    try:
        h = {"User-Agent": "HRTZ-CULTURE-bot/1.0 (https://github.com/alce08yt/bot-igpage)"}
        r = requests.get("https://musicbrainz.org/ws/2/artist/", headers=h, timeout=20, params={"query": 'artist:"%s"' % name, "fmt": "json", "limit": 3})
        for a in r.json().get("artists", []):
            tags = " ".join(t.get("name", "") for t in a.get("tags", [])) + " " + (a.get("disambiguation") or "")
            if _hn(a.get("name", "")) != _hn(name) or int(a.get("score", 0)) < 95 or not HANDLE_TAGS.search(tags):
                continue
            time.sleep(1.1)
            d = requests.get("https://musicbrainz.org/ws/2/artist/%s" % a["id"], headers=h, timeout=20, params={"inc": "url-rels", "fmt": "json"}).json()
            for rel in d.get("relations", []):
                m = re.match(r"https?://(?:www\.)?instagram\.com/([A-Za-z0-9_.]{1,30})", (rel.get("url") or {}).get("resource", ""))
                if m and m.group(1).lower() not in IG_RESERVED:
                    return m.group(1)
            time.sleep(1.1)
    except Exception as e:
        print("MusicBrainz handle search failed:", str(e)[:80])
    return None


def find_handle(name, kind, links, cache):
    """Order: handles you set by hand in config.json ("handles_manuali"), saved results, profiles linked in the article, Wikidata, MusicBrainz.
    A handle is never guessed: no source = no tag."""
    for k, v in (CFG.get("handles_manuali") or {}).items():
        if _hn(k) == _hn(name):
            return v.lstrip("@"), "config"
    if _hn(name) in cache:
        return cache[_hn(name)], "saved"
    h = link_handle(name, links)
    src = "article link"
    if not h:
        h, src = wikidata_handle(name), "Wikidata"
    if not h and kind in ("artist", "group"):
        h, src = musicbrainz_handle(name), "MusicBrainz"
    cache[_hn(name)] = h
    return h, src


def resolve_mentions(item):
    """Instagram profiles of the people / labels / festivals in the news, to tag in the caption. Sets item['mentions'] (max 5) and item['entities']."""
    try:
        cache = load(HANDLES_PATH, {})
        ents = mention_entities(item)
        item["entities"] = ents
        found, seen = [], set()
        for name, kind in ents:
            h, src = find_handle(name, kind, item.get("ig_links") or [], cache)
            print("  Tag:", name, "->", ("@" + h + " (" + src + ")") if h else "no verified profile, not tagged")
            if h and h.lower() not in seen and h.lower() not in (page_handle(), CFG["nome_pagina"].replace(" ", ".").lower()):
                seen.add(h.lower())
                found.append((h, name))
        item["mentions"] = [h for h, _ in found[:5]]
        item["mention_names"] = [n for _, n in found[:5]]
        os.makedirs(os.path.dirname(HANDLES_PATH), exist_ok=True)
        json.dump(cache, open(HANDLES_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        print("Tagging skipped:", str(e)[:100])
        item["mentions"] = []
    return item.get("mentions", [])


HASHTAG_JUNK = {"state", "music", "news", "festival", "party", "club", "records", "label", "official", "united", "states", "season", "world"}


def hashtags_for(item):
    """6 to 8 relevant hashtags: the genres the news is about, the main names, the scene, the page. Not a wall of generic tags."""
    t = ((item.get("titolo") or "") + " " + (item.get("riassunto") or "")).lower()   # not the whole page: menus and related links give false genres
    tags = []
    for rx, tg in ((r"hard ?house", "hardhouse"), (r"hard ?dance", "harddance"), (r"hardstyle", "hardstyle"), (r"hardcore|gabber", "hardcore"),
                   (r"psy-?trance", "psytrance"), (r"uplifting", "upliftingtrance"), (r"hard ?techno", "hardtechno"), (r"\btechno\b", "techno"),
                   (r"\btrance\b", "trance"), (r"\bhouse\b", "house"), (r"drum and bass|dnb", "drumandbass")):
        if re.search(rx, t) and tg not in tags:
            tags.append(tg)
    tags = tags[:3] or ["electronicmusic"]
    names = []
    for n, kind in (item.get("entities") or [])[:4]:
        n = re.sub(r"[\u2019']s$", "", n.strip())
        tg = re.sub(r"[^a-z0-9]", "", norm_name(n))
        reliable = item.get("entities_ai") or len(n.split()) >= 2      # names guessed from the headline must have at least two words
        if 5 <= len(tg) <= 26 and tg not in names and tg not in HASHTAG_JUNK and reliable and kind in ("artist", "festival", "label", "group", "venue"):
            names.append(tg)
    out = tags + names[:2] + ["electronicmusic", "dj", "hrtzculture"]
    seen, res = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            res.append("#" + x)
    return " ".join(res[:8])


def clean_caption(cap):
    """The caption must read like a magazine, not like an ad: no exclamation marks, emojis, hype phrases or questions to the reader.
    Returns '' if the text does not pass (the caption is then built from the verified points instead)."""
    cap = (cap or "").strip()
    if not cap or is_css(cap) or "!" in cap or "?" in cap or BAD_CAPTION.search(cap) or re.search(r"[\U0001F300-\U0001FAFF☀-➿]", cap):
        return ""
    return cap


def caption(item, platform="ig"):
    """Magazine-style caption (platform "ig" = Instagram with @tags and hashtags, "fb" = Facebook page: names instead of @tags, 3 hashtags): headline, a short factual paragraph, who is in the story (tagged), source and photo credit, hashtags."""
    c = f"{item.get('h') or item['titolo']}\n\n"
    riass = strip_css(" ".join((item.get("pts") or [])[:3]) or item["riassunto"])   # never website code in the caption
    body = clean_caption(item.get("cap"))
    if not body and has_summary(item) and riass:
        body = riass if len(riass) <= 450 else riass[:450].rsplit(" ", 1)[0] + "…"
    if body:
        c += body + "\n\n"
    if item.get("question"):
        c += item["question"] + "\n\n"    # the same question as the last slide: comments are the strongest signal for reach
    if item.get("mentions"):
        if platform == "fb":   # Instagram handles do not tag anyone on Facebook: use the names
            names = item.get("mention_names") or []
            if names:
                c += "In this story: " + ", ".join(names) + "\n\n"
        else:
            c += "In this story: " + " ".join("@" + h for h in item["mentions"]) + "\n\n"
    if item.get("link", "").startswith("http"):
        c += f"Source: {item['fonte']} - {item.get('link_vero') or item['link']}\n"
    elif item.get("fonte"):
        c += f"Source: {item['fonte']}\n"
    if item.get("imgs") or item.get("img"):
        c += "Photos: " + photo_credit(item) + "\n"
    if item.get("ai_visuals"):
        c += "Some background visuals are AI-generated abstract art (no real people).\n"
    if item.get("stock_used"):
        c += "Stock photos are illustrative and do not show the people in the news.\n"
    if platform == "fb":
        c += "\nFollow " + CFG["nome_pagina"] + " for more.\n"
    else:
        c += "\nFollow @" + page_handle() + " for more.\n"
    c = "\n".join(ln for ln in c.split("\n") if not is_css(ln))   # last safety net
    tags = hashtags_for(item)
    if platform == "fb":
        tags = " ".join(tags.split()[:3])
    return c.rstrip() + "\n\n" + tags


def post(item, history):
    enrich(item)
    if off_scene((item["titolo"] + " " + (item.get("testo") or item.get("riassunto") or ""))[:4000], item.get("fonte", "")):
        print("Skipped (rule): not our scene, looks like hip-hop / rap / pop (the word 'trance' alone is not enough):", item["titolo"][:80])
        item["scarta"] = True
    else:
        journalist(item)
        if item.get("fatto") and not item.get("propria") and not item.get("ai") and not item.get("scarta"):
            print("Skipped: a 'Did you know' piece needs the AI editor to confirm it is a curiosity and not current news:", item["titolo"][:70])
            item["scarta"] = True
        ok, why = (True, "") if item.get("scarta") else gemini_review(item)
        if not ok:
            print("Skipped (fact-check):", why or "genre or facts not supported by the article", "|", item["titolo"][:60])
            item["scarta"] = True
    if not item.get("scarta"):
        resolve_mentions(item)
    if item.get("scarta"):
        print("Editor skipped (not about the scene, or not a real curiosity for the 'Did you know' slot):", item["titolo"][:80])
        history.append(dict(id=item["id"], titolo=item["titolo"], data=dt.date.today().isoformat(), pubblicato=False, scartata=True))
        json.dump(history, open(HIST_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return False
    if not has_summary(item) and not item.get("propria"):
        print("Editor skipped (not enough verifiable text in the article):", item["titolo"][:80])
        if not item.get("paras"):   # the page could not be opened: maybe next time, do not remember it
            return False
        history.append(dict(id=item["id"], titolo=item["titolo"], data=dt.date.today().isoformat(), pubblicato=False, scartata=True))
        json.dump(history, open(HIST_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return False
    need = len(slide_kinds(item, trim=False)) - 1     # photo pages (every page except the last one); each needs a different photo
    if len(item.get("imgs") or []) < need:
        find_subject_photos(item, need)
    if len(item.get("imgs") or []) < need:     # still short: generic scene photos (stock), then abstract AI backgrounds
        add_scene_photos(item, need)
    if len(item.get("imgs") or []) < need:
        add_abstract_backgrounds(item, need)
    if len(item.get("imgs") or []) < 2:   # rule: cover + at least one text page, each with its own real photo
        print("Skipped: fewer than 2 different authentic photos for this news:", item["titolo"][:80])
        if item.get("paras"):
            history.append(dict(id=item["id"], titolo=item["titolo"], data=dt.date.today().isoformat(), pubblicato=False, scartata=True))
            json.dump(history, open(HIST_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return False
    print("Editor:", (item.get("ai_engine") or "AI") if item.get("ai") else "simple (no AI answered, see lines above)", "| headline:", item.get("h"))
    print("Photo:", "found %dx%d" % item["img"].size if item["img"] else "none (text-only cover)",
          "| text length:", len(item["riassunto"]))
    issue = "%03d" % (len(history) + 1)
    layout_agent(item, slide_kinds(item))
    slides, plan = make_slides(item, issue)
    names = []
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, im in enumerate(slides, 1):
        n = f"{item['id']}_{i}.jpg"
        im.save(os.path.join(OUT_DIR, n), "JPEG", quality=92); names.append(n)
    text = caption(item)
    dossier = dict(id=item["id"], issue=issue, date=dt.date.today().isoformat(), source=item.get("fonte"),
                   article=item.get("link_vero") or item.get("link", ""), published_date=str(item.get("data") or ""),
                   slides=plan, layout=item.get("layout"), mentions=["@" + h for h in item.get("mentions") or []],
                   hashtags=hashtags_for(item), caption=text, caption_facebook=caption(item, "fb"))
    json.dump(dossier, open(os.path.join(OUT_DIR, item["id"] + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Dossier saved:", item["id"] + ".json", "| slides:", " / ".join(p["kind"] for p in plan))
    print("--- POST (%d slides) ---\n%s\n------------" % (len(names), text))
    entry = dict(id=item["id"], titolo=item["titolo"], data=dt.date.today().isoformat(), pubblicato=False, fatto=bool(item.get("fatto")))
    if CFG["pubblica"]:
        repo, branch = os.environ["GITHUB_REPOSITORY"], os.environ.get("GITHUB_REF_NAME", "main")
        add = " ".join("docs/cards/" + n for n in names + [item["id"] + ".json"])
        os.system("git config user.email bot@users.noreply.github.com && git config user.name fanpage-bot && "
                  f"git add {add} && git commit -m 'card {item['id']}' && git push")
        time.sleep(10)  # wait until GitHub serves the files
        urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/docs/cards/{n}" for n in names]
        entry["post_id"] = publish_carousel(urls, text)
        entry["pubblicato"] = True
        print("Published on Instagram:", entry["post_id"])
        if CFG.get("facebook", True):
            if facebook_ready():
                try:   # a Facebook problem must never undo or block the Instagram post
                    entry["fb_post_id"] = publish_facebook([os.path.join(OUT_DIR, n) for n in names], caption(item, "fb"))
                    print("Published on Facebook:", entry["fb_post_id"])
                except Exception as e:
                    entry["fb_error"] = str(e)[:200]
                    print("Facebook cross-post FAILED (Instagram is already published):", str(e)[:200])
            else:
                print("Facebook: skipped (secrets FB_PAGE_ID and FB_PAGE_ACCESS_TOKEN not set)")
    else:
        print("Facebook text (test mode, preview):\n" + caption(item, "fb") + "\n------------")
        print("Facebook:", "ready" if facebook_ready() else "secrets FB_PAGE_ID / FB_PAGE_ACCESS_TOKEN not set yet")
        print("Instagram:", "ready (token: %s)" % ("IG_ACCESS_TOKEN" if os.environ.get("IG_ACCESS_TOKEN", "").strip() else "same as Facebook page")
              if os.environ.get("IG_USER_ID", "").strip() and ig_token() else "IG_USER_ID or token not set yet")
        if os.environ.get("IG_USER_ID", "").strip() and ig_token():
            ig_preflight()
        print("Test mode: nothing published (config.json -> pubblica: false). Images in", OUT_DIR)
    history.append(entry)
    json.dump(history, open(HIST_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return True


def main():
    ensure_fonts()
    history = load(HIST_PATH, [])
    # 1) EVERY day: the news (the page is built on news)
    done = False
    today = dt.date.today().isoformat()
    posted_today = sum(1 for h in history if h.get("pubblicato") and h.get("data") == today and not h.get("fatto"))
    if CFG.get("pubblica") and posted_today >= int(CFG.get("max_notizie_giorno", 2)):
        print("A news was already published today (%d): no second news. (config 'max_notizie_giorno' changes the limit)" % posted_today)
        done = True
    for news in ([] if done else pick_news(history)[:10]):   # if the editor skips one, try the next (max 10)
        if post(news, history):
            done = True
            break
    if not done:
        print("No new news today.")
    # 2) only on some days of the week (config: giorni_curiosita, 0=Mon ... 6=Sun): one extra curiosity post
    evening = dt.datetime.utcnow().hour >= int(CFG.get("curiosita_dopo_ora_utc", 12))   # with two runs a day, the curiosity goes out only with the afternoon one
    if dt.date.today().weekday() in CFG.get("giorni_curiosita", []) and evening:
        fact = pick_curiosity(history)
        if fact:
            post(fact, history)
        else:
            print("No new curiosity found today.")


if __name__ == "__main__":
    main()
