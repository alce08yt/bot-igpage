"""Instagram page bot: hard house / trance news and curiosities as a carousel, with source credit.
Run: python bot.py   (publishes only if config.json has "pubblica": true)
All text on the images and in the caption is in English.
"""
import json, os, re, time, hashlib, datetime as dt
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
import requests
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(BASE, "config.json"), encoding="utf-8"))
HIST_PATH = os.path.join(BASE, "data", "history.json")
FACTS_PATH = os.path.join(BASE, "data", "facts.json")   # optional: your own curiosities (fallback)
OUT_DIR = os.path.join(BASE, "docs", "cards")
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
         "C:/Windows/Fonts/arialbd.ttf"]
W, H = 1080, 1350


def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def clean(t):
    t = re.sub(r"<[^>]+>", " ", t or "")
    t = t.replace("&nbsp;", " ").replace("&amp;", "&")
    return re.sub(r"\s+", " ", t).strip()


def read_feed(url):
    """Read an RSS feed. Returns a list of dicts: titolo, link, riassunto, data, fonte."""
    r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (fanpage-bot)"})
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
        items.append(dict(titolo=titolo, link=(it.findtext("link") or "").strip(),
                          riassunto=clean(it.findtext("description")), data=d, fonte=fonte))
    return items


def collect(feeds, keywords, max_days, history, extra_words=None):
    """Return the candidates from the feeds, best first. extra_words: at least one must appear."""
    seen = {h["id"] for h in history}
    seen_titles = {h.get("titolo", "").lower() for h in history}
    now = dt.datetime.now(dt.timezone.utc)
    cands = []
    for url in feeds:
        try:
            cands += read_feed(url)
        except Exception as e:
            print("Feed not read:", url, e)
    kw = [k.lower() for k in keywords]
    ex = [k.lower() for k in (extra_words or [])]
    out = []
    for c in cands:
        c["id"] = hashlib.sha1((c["link"] or c["titolo"]).encode()).hexdigest()[:12]
        text = (c["titolo"] + " " + c["riassunto"]).lower()
        c["hit"] = sum(k in text for k in kw)
        if any(a.lower() in text for a in CFG.get("artisti_emergenti", [])):
            c["hit"] += 3   # emerging artists you follow come first
        if (c["id"] in seen or c["titolo"].lower() in seen_titles or c["hit"] == 0 or not c["titolo"]):
            continue
        if ex and not any(k in text for k in ex):
            continue
        # only hard house / trance world: no techno, no 90s classic eurodance
        if any(k in text for k in CFG.get("parole_escluse", [])) and not any(k in text for k in ("hard house", "hard dance", "trance")):
            continue
        if "eurodance" in text and any(k in text for k in CFG.get("eurodance_vecchia", [])):
            continue
        if c["data"] and max_days and (now - c["data"]).days > max_days:
            continue
        out.append(c)
    out.sort(key=lambda c: (-c["hit"], -(c["data"].timestamp() if c["data"] else 0)))
    return out


def pick_news(history):
    feeds = list(CFG["feeds"])
    for a in CFG.get("artisti_emergenti", []):   # one search per emerging artist you follow
        feeds.append("https://news.google.com/rss/search?q=%22" + a.replace(" ", "+") + "%22+when%3A14d&hl=en-US&gl=US&ceid=US:en")
    kws = list(CFG["parole_chiave"]) + list(CFG.get("artisti_emergenti", []))
    ok = collect(feeds, kws, CFG["max_eta_giorni"], history)
    return ok[0] if ok else None


def pick_curiosity(history):
    """Curiosity found online: articles from magazines about history, origins, records, 'did you know'..."""
    ok = collect(CFG["feeds_curiosita"], CFG["parole_chiave"], CFG["max_eta_curiosita_giorni"],
                 history, CFG["parole_curiosita"])
    if ok:
        c = ok[0]
        c["fatto"] = True
        return c
    # fallback: your own curiosities in data/facts.json (if you added any)
    seen = {h["id"] for h in history}
    for f in load(FACTS_PATH, []):
        fid = "f" + hashlib.sha1(f["testo"].encode()).hexdigest()[:11]
        if fid not in seen:
            return dict(id=fid, titolo=f["testo"], riassunto="", link=f.get("fonte", ""),
                        fonte=f.get("fonte", ""), fatto=True)
    return None


def base_img():
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):  # purple -> black gradient
        t = y / H
        c = (int(60 * (1 - t) + 8 * t), int(10 * (1 - t) + 4 * t), int(110 * (1 - t) + 20 * t))
        for x in range(W):
            px[x, y] = c
    return img


def head(d, etichetta, n, tot):
    d.rectangle([60, 90, 74, 150], fill=(255, 80, 200))
    d.text((95, 92), etichetta.upper(), font=font(46), fill=(255, 255, 255))
    d.text((W - 60 - 130, 100), f"{n}/{tot}", font=font(36), fill=(210, 190, 255))


def wrap_px(testo, f, maxw=960):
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


def draw_text(d, testo, y, size_max, size_min, larg, max_righe, colore=(255, 255, 255)):
    size = size_max
    lines = wrap_px(testo, font(size))
    while len(lines) > max_righe and size > size_min:
        size -= 4
        lines = wrap_px(testo, font(size))
    if len(lines) > max_righe:
        lines = lines[:max_righe]
        lines[-1] = lines[-1].rstrip(" .,;:") + "…"
    for ln in lines:
        d.text((60, y), ln, font=font(size), fill=colore)
        y += int(size * 1.3)
    return y


def footer(d):
    d.text((60, H - 95), CFG["nome_pagina"], font=font(34), fill=(255, 80, 200))


def has_summary(item):
    riass = item["riassunto"].strip()
    return len(riass) >= 80 and riass.lower()[:40] != item["titolo"].lower()[:40]


def make_slides(item):
    """Return the list of images (PIL) of the carousel."""
    fatto = item.get("fatto")
    riass = item["riassunto"].strip()
    ha_riass = has_summary(item)
    tot = 3 if ha_riass else 2
    slides = []
    # 1) cover
    img = base_img(); d = ImageDraw.Draw(img)
    head(d, "Did you know?" if fatto else "News", 1, tot)
    draw_text(d, item["titolo"], 260, 78, 44, 20, 11)
    d.text((60, H - 150), "Swipe  >>>", font=font(38), fill=(210, 190, 255))
    footer(d); slides.append(img)
    # 2) in short (only if the feed gives a real summary: nothing invented)
    if ha_riass:
        img = base_img(); d = ImageDraw.Draw(img)
        head(d, "In short", 2, tot)
        draw_text(d, riass[:520], 260, 52, 36, 26, 15)
        footer(d); slides.append(img)
    # last) source and call to action
    img = base_img(); d = ImageDraw.Draw(img)
    head(d, "Source", tot, tot)
    y = draw_text(d, item["fonte"] or "Source not listed", 260, 64, 40, 22, 4, (255, 255, 255))
    if item.get("link", "").startswith("http"):
        draw_text(d, "Full article: link in the caption.", y + 40, 40, 34, 32, 4, (210, 190, 255))
    d.text((60, H - 330), "Liked it?", font=font(48), fill=(255, 255, 255))
    d.text((60, H - 260), "Save it and share it with a friend", font=font(34), fill=(210, 190, 255))
    footer(d); slides.append(img)
    return slides


def caption(item):
    c = f"{item['titolo']}\n\n"
    if has_summary(item):
        riass = item["riassunto"]
        if len(riass) > 300:
            riass = riass[:300].rsplit(" ", 1)[0] + "…"
        c += riass + "\n\n"
    if item.get("link", "").startswith("http"):
        c += f"Source: {item['fonte']} - {item['link']}\n\n"
    elif item.get("fonte"):
        c += f"Source: {item['fonte']}\n\n"
    return c + "#hardhouse #trance #psytrance #harddance #dj #edm #electronicmusic #clubbing #festival"


def ig(path, **data):
    uid, tok = os.environ["IG_USER_ID"], os.environ["IG_ACCESS_TOKEN"]
    r = requests.post(f"https://graph.facebook.com/v21.0/{uid}/{path}",
                      data=dict(access_token=tok, **data), timeout=60)
    r.raise_for_status()
    return r.json()["id"]


def wait_ready(cid):
    tok = os.environ["IG_ACCESS_TOKEN"]
    for _ in range(20):
        s = requests.get(f"https://graph.facebook.com/v21.0/{cid}",
                         params=dict(fields="status_code", access_token=tok), timeout=30).json()
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") == "ERROR":
            raise RuntimeError("Instagram rejected an image: " + str(s))
        time.sleep(3)


def publish_carousel(urls, text):
    kids = []
    for u in urls:
        k = ig("media", image_url=u, is_carousel_item="true")
        wait_ready(k); kids.append(k)
    cid = ig("media", media_type="CAROUSEL", children=",".join(kids), caption=text)
    wait_ready(cid)
    return ig("media_publish", creation_id=cid)


def post(item, history):
    slides = make_slides(item)
    names = []
    os.makedirs(OUT_DIR, exist_ok=True)
    for i, im in enumerate(slides, 1):
        n = f"{item['id']}_{i}.jpg"
        im.save(os.path.join(OUT_DIR, n), "JPEG", quality=92); names.append(n)
    text = caption(item)
    print("--- POST (%d slides) ---\n%s\n------------" % (len(names), text))
    entry = dict(id=item["id"], titolo=item["titolo"], data=dt.date.today().isoformat(), pubblicato=False)
    if CFG["pubblica"]:
        repo, branch = os.environ["GITHUB_REPOSITORY"], os.environ.get("GITHUB_REF_NAME", "main")
        add = " ".join("docs/cards/" + n for n in names)
        os.system("git config user.email bot@users.noreply.github.com && git config user.name fanpage-bot && "
                  f"git add {add} && git commit -m 'card {item['id']}' && git push")
        time.sleep(10)  # wait until GitHub serves the files
        urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/docs/cards/{n}" for n in names]
        entry["post_id"] = publish_carousel(urls, text)
        entry["pubblicato"] = True
        print("Published:", entry["post_id"])
    else:
        print("Test mode: nothing published (config.json -> pubblica: false). Images in", OUT_DIR)
    history.append(entry)
    json.dump(history, open(HIST_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def main():
    history = load(HIST_PATH, [])
    # 1) EVERY day: the news (the page is built on news)
    news = pick_news(history)
    if news:
        post(news, history)
    else:
        print("No new news today.")
    # 2) only on some days of the week (config: giorni_curiosita, 0=Mon ... 6=Sun): one extra curiosity post
    if dt.date.today().weekday() in CFG.get("giorni_curiosita", []):
        fact = pick_curiosity(history)
        if fact:
            post(fact, history)
        else:
            print("No new curiosity found today.")


if __name__ == "__main__":
    main()
      
