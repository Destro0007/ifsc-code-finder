"""Build a static IFSC lookup site from Razorpay's open IFSC dataset (MIT licence).

Usage: python scripts/build.py IFSC.csv site/ [pages-manifest.json]
Creates one page per bank, one per bank + district, plus a home page and sitemap.
"""
import csv, hashlib, html, json, os, re, shutil, sys, datetime, urllib.parse
from collections import defaultdict

SITE_URL = os.environ.get("SITE_URL", "https://YOUR-USERNAME.github.io/ifsc")
AFFILIATE_HTML = os.environ.get("AFFILIATE_HTML", "")  # optional raw HTML banner (advanced)
# Money settings. Each is hidden on the site until you set it as a repo variable.
# Values come from config.json in the repo root; a repo variable with the same name overrides it.
_CFG_PATH = os.environ.get("CONFIG_PATH") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
_CFG = json.load(open(_CFG_PATH, encoding="utf-8")) if os.path.exists(_CFG_PATH) else {}


def setting(name):
    return (os.environ.get(name) or str(_CFG.get(name, ""))).strip()


REFERRAL_URL = setting("REFERRAL_URL")    # e.g. your EarnKaro profit link
REFERRAL_TEXT = setting("REFERRAL_TEXT") or "Open a zero-balance savings account or get a lifetime-free credit card"
# Sister sites (all free, same owner): shown in the footer so visitors find the others.
NETWORK_HTML = "<b>📘 Exam &amp; job kits:</b> <a href=https://topmate.io/gulzar_ahmed14 rel=noopener>2027 exam planner, fresher resume kit, 90 AI prompts (from ₹49)</a><br><b>More free tools:</b> " + " · ".join(f'<a href="{u}" rel="noopener">{n}</a>' for n, u in [
    ("🧾 UPI QR poster maker", "https://upi-qr-maker.pages.dev/"),
    ("📈 Mutual fund NAV today", "https://mf-nav-today.pages.dev/"),
    ("📸 Exam photo &amp; signature resizer", "https://exam-photo-resizer.pages.dev/"),
    ("📰 Daily current affairs PDF", "https://daily-current-affairs-pdf.pages.dev/"),
    ("🌫️ India AQI today", "https://india-aqi-today.pages.dev/"),
])
UPI_ID = setting("UPI_ID")                # e.g. yourname@okaxis
UPI_NAME = setting("UPI_NAME") or "IFSC Code Finder"
INDEXNOW_KEY = setting("INDEXNOW_KEY")    # lets Bing, Yandex and others learn about new pages
GOOGLE_VERIFY = setting("GOOGLE_SITE_VERIFICATION")  # the content="..." value Search Console gives you
BING_VERIFY = setting("BING_SITE_VERIFICATION")      # the content="..." value Bing Webmaster gives you


def verify_meta():
    tags = []
    for name, val in (("google-site-verification", GOOGLE_VERIFY), ("msvalidate.01", BING_VERIFY)):
        m = re.search(r'content="([^"]+)"', val)  # accept the whole <meta> tag or just the code
        val = m.group(1) if m else val
        if re.fullmatch(r"[A-Za-z0-9_\-]{10,100}", val or ""):
            tags.append(f'<meta name="{name}" content="{val}">')
    return "".join(tags)


def referral_offers():
    """All referral offers: REFERRAL_URL plus the REFERRALS list in config.json."""
    offers = []
    if REFERRAL_URL:
        offers.append({"url": REFERRAL_URL, "text": REFERRAL_TEXT})
    for o in _CFG.get("REFERRALS", []):
        o = {"url": o, "text": ""} if isinstance(o, str) else o
        offers.append({"url": str(o.get("url", "")).strip(), "text": str(o.get("text", "")).strip() or REFERRAL_TEXT})
    seen, good = set(), []
    for o in offers:
        if o["url"].startswith("https://") and o["url"] not in seen:
            seen.add(o["url"])
            good.append(o)
    return good


def banner_html(key=""):
    """Banner for one page. Pages rotate through the offers so every link gets visitors."""
    parts = []
    if AFFILIATE_HTML:
        parts.append(AFFILIATE_HTML)
    if OFFERS:
        o = OFFERS[int(hashlib.sha1(key.encode()).hexdigest(), 16) % len(OFFERS)]
        parts.append(f'<div><b>{html.escape(o["text"])}</b><br><a href="{html.escape(o["url"])}" '
                     f'rel="sponsored noopener" target="_blank">Apply here</a> '
                     f'<small>Referral link. This site may earn a commission.</small></div>')
    return f'<aside class="offer">{"".join(parts)}</aside>' if parts else ""


def upi_link():
    return "upi://pay?" + urllib.parse.urlencode({"pa": UPI_ID, "pn": UPI_NAME, "cu": "INR", "tn": "Support IFSC Code Finder"}, safe="@")


def tip_html():
    if not re.fullmatch(r"[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,64}", UPI_ID):
        return ""
    return (f'<div class="tip"><div><b>Found your IFSC? ☕ Buy us a chai.</b><br>'
            f'<small>This site is free with no login. Any amount by UPI keeps it running.</small><br>'
            f'<a class="btn" href="{html.escape(upi_link())}">Pay by UPI app</a><br>'
            f'<small>UPI ID: {html.escape(UPI_ID)}</small></div>'
            f'<img src="{SITE_URL}/upi.svg" alt="UPI QR for {html.escape(UPI_ID)}" width="120" height="120" loading="lazy"></div>')


SEARCH = """<form class="cheque" id="q"><label for="c">Enter IFSC code to check it</label>
<div class="row"><input id="c" maxlength="11" placeholder="SBIN0000691" autocomplete="off" autocapitalize="characters" spellcheck="false">
<button>Find</button></div><div class="msg" id="m" aria-live="polite"></div>
</form>"""

# Home page illustration: a bank facade, a cheque flying to a second bank, coins. Drawn once, inline.
HERO_ART = """<svg class="art" viewBox="0 0 520 260" role="img" aria-label="Money moving between two banks using an IFSC code">
<defs><linearGradient id="g1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4e7c7"/><stop offset="1" stop-color="#e2cf9f"/></linearGradient></defs>
<g opacity=".25" fill="none" stroke="#c8962e"><path d="M10 230h500"/><path d="M30 244h460" stroke-dasharray="4 6"/></g>
<g transform="translate(20 60)"><path d="M0 50 85 8l85 42z" fill="#c8962e"/><text x="85" y="44" text-anchor="middle" font-family="Georgia,serif" font-size="26" font-weight="700" fill="#0f2a4a">&#8377;</text>
<rect x="8" y="50" width="154" height="10" fill="#e2cf9f"/><g fill="url(#g1)"><rect x="18" y="62" width="16" height="88"/><rect x="50" y="62" width="16" height="88"/><rect x="104" y="62" width="16" height="88"/><rect x="136" y="62" width="16" height="88"/></g>
<rect x="72" y="92" width="26" height="58" rx="13" fill="#0b1f38" stroke="#c8962e"/><rect x="0" y="150" width="170" height="10" fill="#e2cf9f"/><rect x="-8" y="160" width="186" height="10" fill="#c8962e"/></g>
<g transform="translate(370 92)"><path d="M0 34 60 4l60 30z" fill="#1f7a4d"/><rect x="6" y="34" width="108" height="7" fill="#cfe7d8"/><g fill="#e6f3eb"><rect x="14" y="43" width="11" height="62"/><rect x="36" y="43" width="11" height="62"/><rect x="73" y="43" width="11" height="62"/><rect x="95" y="43" width="11" height="62"/></g><rect x="0" y="105" width="120" height="8" fill="#cfe7d8"/><rect x="-6" y="113" width="132" height="8" fill="#1f7a4d"/></g>
<path d="M195 120C260 40 320 50 380 100" fill="none" stroke="#c8962e" stroke-width="2.5" stroke-dasharray="6 7"><animate attributeName="stroke-dashoffset" from="26" to="0" dur="1.2s" repeatCount="indefinite"/></path>
<g transform="translate(205 40) rotate(-8)"><rect width="172" height="66" rx="6" fill="#fffdf7" stroke="#c8962e" stroke-width="2"/><rect x="8" y="9" width="60" height="6" rx="3" fill="#0f2a4a"/><text x="10" y="40" font-family="monospace" font-size="17" font-weight="700" letter-spacing="1.5" fill="#0f2a4a">SBIN0000691</text><path d="M10 52h90" stroke="#c8d4e3" stroke-width="2"/><circle cx="152" cy="44" r="10" fill="none" stroke="#b3372b" stroke-width="2"/><path d="M147 44l4 4 7-8" fill="none" stroke="#b3372b" stroke-width="2.4"/></g>
<g transform="translate(250 175)"><ellipse cx="0" cy="40" rx="26" ry="8" fill="#a8792a"/><rect x="-26" y="10" width="52" height="30" fill="#c8962e"/><ellipse cx="0" cy="10" rx="26" ry="8" fill="#e8c56f"/><ellipse cx="0" cy="25" rx="26" ry="8" fill="none" stroke="#a8792a"/>
<ellipse cx="52" cy="46" rx="20" ry="6" fill="#a8792a"/><rect x="32" y="30" width="40" height="16" fill="#c8962e"/><ellipse cx="52" cy="30" rx="20" ry="6" fill="#e8c56f"/><text x="0" y="14" text-anchor="middle" font-size="10" font-weight="700" fill="#a8792a">&#8377;</text></g>
</svg>"""

SHARE_SITE = """<section class="share"><p>Helped you? Send it to family &amp; friends who ask "bank ka IFSC kya hai?"</p>
<div class="row"><button class="wa" data-share-site="wa">Share on WhatsApp</button>
<button class="ghost" data-share-site="native">More apps</button><button class="ghost" data-share-site="copy">Copy link</button></div></section>"""


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "na"


def initials(name):
    words = [w for w in re.findall(r"[A-Za-z]+", name) if w.lower() not in ("of", "the", "and", "ltd", "limited", "co", "bank")]
    return ("".join(w[0] for w in words[:2]) or name[:2]).upper()


def mono(name, cls="mono"):
    hue = [205, 150, 25, 260, 345, 190, 40, 120, 220, 0][int(hashlib.md5(name.encode()).hexdigest(), 16) % 10]
    return f'<span class="{cls}" style="--h:{hue}" aria-hidden="true">{html.escape(initials(name))}</span>'


def inr(n):
    """Indian digit grouping: 177215 -> 1,77,215."""
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return f"{head},{tail}"


OFFERS = []
TIP = VERIFY = ASSET_V = ""


def page(title, body, desc, path="", crumbs="", hero=""):
    banner = banner_html(title)
    url = f"{SITE_URL}/{path}"
    t, d = html.escape(title), html.escape(desc)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#0f2a4a">
{VERIFY}<title>{t}</title><meta name="description" content="{d}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="IFSC Code Finder"><meta property="og:title" content="{t}">
<meta property="og:description" content="{d}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE_URL}/assets/og.jpg">
<meta name="twitter:card" content="summary_large_image"><link rel="icon" href="{SITE_URL}/assets/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{SITE_URL}/assets/s.css?v={ASSET_V}"></head><body>
<header class="top"><div class="in"><a class="logo" href="{SITE_URL}/">IFSC <b>Finder</b></a><span class="sp"></span>
<button class="wa" data-share-site="wa" aria-label="Share this site on WhatsApp">Share</button></div></header>
<main>{hero}{crumbs}{body}{banner}{SHARE_SITE}{TIP}</main>
<footer>Data: <a href="https://github.com/razorpay/ifsc">Razorpay IFSC</a> (MIT), updated {datetime.date.today():%d %b %Y}.
Always confirm with your bank before a large transfer.<br>Free, no login, made in India 🇮🇳<br><br>{NETWORK_HTML}</footer>
<script src="{SITE_URL}/assets/s.js?v={ASSET_V}" defer></script></body></html>"""


def crumb(*links):
    return '<p class="crumb">' + " › ".join(f'<a href="{u}">{html.escape(n)}</a>' if u else html.escape(n) for n, u in links) + "</p>"


def branch_card(r):
    modes = "".join(f'<i{"" if r.get(m, "").lower() == "true" else " class=no"}>{m}</i>' for m in ("NEFT", "RTGS", "IMPS", "UPI"))
    place = r["CITY"].title() or r["CENTRE"].title()
    return (f'<article class="br" id="{r["IFSC"]}"><h3>{html.escape(r["BRANCH"].title())}</h3>'
            f'<p class="code"><span>IFSC</span><b>{r["IFSC"]}</b></p>'
            f'<p class="addr">{html.escape(r["ADDRESS"])}</p>'
            f'<p class="meta"><span>MICR <b class="micr-v">{html.escape(r["MICR"] or "-")}</b></span>'
            f'<span class="place">{html.escape(place)}</span>{modes}</p></article>')


FAQ = """<h2>Quick answers</h2><div class="faq">
<details><summary>What is an IFSC code?</summary><p>The Indian Financial System Code is an 11-character code that identifies one bank branch. You need it to send money by NEFT, RTGS or IMPS, and to add a new payee in net banking.</p></details>
<details><summary>Where do I find my IFSC?</summary><p>It is printed on your cheque leaf and on the first page of your passbook. You can also search your bank and district on this site.</p></details>
<details><summary>What is a MICR code?</summary><p>MICR is the 9-digit number printed at the bottom of a cheque in magnetic ink. Banks use it to sort and clear cheques faster.</p></details>
<details><summary>NEFT, RTGS, IMPS: which one should I use?</summary><p>IMPS is instant, any time, for smaller amounts. NEFT settles in half-hourly batches, any amount. RTGS is for ₹2 lakh and above, in real time. Each branch card shows which ones that branch supports.</p></details>
</div>"""
def main(csv_path, out, manifest=None):
    global OFFERS, TIP, VERIFY, ASSET_V
    hashes = {}  # page URL -> hash of its branch data, so IndexNow only gets pages whose data changed
    OFFERS, TIP, VERIFY = referral_offers(), tip_html(), verify_meta()
    banks = defaultdict(lambda: defaultdict(list))
    index = defaultdict(dict)  # IFSC prefix -> {IFSC: page path}, powers the search box
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            bank = r["BANK"] or r["IFSC"][:4]
            banks[bank][(r["STATE"].title(), r["DISTRICT"].title())].append(r)
    urls = []
    os.makedirs(out, exist_ok=True)
    # Shared stylesheet, script and images: cached once by the phone instead of repeated in 90k pages.
    shutil.copytree(ASSETS, f"{out}/assets", dirs_exist_ok=True)
    ASSET_V = hashlib.sha1(b"".join(open(os.path.join(ASSETS, n), "rb").read() for n in ("s.css", "s.js"))).hexdigest()[:8]
    if TIP:
        import segno  # pure-Python QR generator, installed by the workflow
        segno.make(upi_link(), error="m").save(f"{out}/upi.svg", scale=4, border=2, dark="#0f2a4a")
    total = sum(len(rows) for d in banks.values() for rows in d.values())
    top = sorted(banks, key=lambda b: -sum(len(x) for x in banks[b].values()))[:12]
    bank_slug, used_banks = {}, set()
    for bank in sorted(banks):
        b = base_b = slug(bank)
        n = 2
        while b in used_banks:  # e.g. "XYZ Bank" and "XYZ Bank." share a slug
            b, n = f"{base_b}-{n}", n + 1
        used_banks.add(b)
        bank_slug[bank] = b
    home_crumb = ("Home", f"{SITE_URL}/")
    for bank in sorted(banks):
        b = bank_slug[bank]
        os.makedirs(f"{out}/{b}", exist_ok=True)
        by_state = defaultdict(list)
        used = set()
        n_branches = 0
        for (state, district), rows in sorted(banks[bank].items()):
            d = base = slug(f"{state}-{district}")
            n = 2
            while d in used:  # two districts can share a slug, e.g. differing only in punctuation
                d, n = f"{base}-{n}", n + 1
            used.add(d)
            n_branches += len(rows)
            rows = sorted(rows, key=lambda r: r["BRANCH"])
            cards = "".join(branch_card(r) for r in rows)
            t = f"{bank} IFSC codes in {district}, {state}"
            filt = (f'<input class="find" data-for="#brs" placeholder="Filter {len(rows)} branches by name or area" aria-label="Filter branches">'
                    if len(rows) > 6 else "")
            body = (f'<h1 data-bank="{html.escape(bank)}">{html.escape(bank)} IFSC codes in {html.escape(district)}</h1>'
                    f'<p class="lede">{len(rows)} branch{"es" if len(rows) != 1 else ""} in {html.escape(district)}, {html.escape(state)}. '
                    f'Tap a button to copy the IFSC or send the details on WhatsApp.</p>{filt}<div class="brs" id="brs">{cards}</div>')
            cr = crumb(home_crumb, (bank, f"{SITE_URL}/{b}/"), (district, ""))
            with open(f"{out}/{b}/{d}.html", "w", encoding="utf-8") as fh:
                fh.write(page(t, body, f"IFSC, MICR and address of all {len(rows)} {bank} branches in {district}, {state}. Copy or share on WhatsApp in one tap.",
                              f"{b}/{d}.html", cr))
            urls.append(f"{SITE_URL}/{b}/{d}.html")
            data = "|".join(",".join(r[k] for k in ("IFSC", "BRANCH", "MICR", "ADDRESS", "CITY", "NEFT", "RTGS", "IMPS", "UPI")) for r in rows)
            hashes[f"{SITE_URL}/{b}/{d}.html"] = hashlib.sha1(data.encode()).hexdigest()[:12]
            for r in rows:
                index[r["IFSC"][:4]][r["IFSC"]] = f"{b}/{d}.html"
            by_state[state].append(f'<li><a href="{d}.html">{html.escape(district)} <small>{len(rows)}</small></a></li>')
        t = f"{bank} IFSC codes by district"
        if len(used) > 60:  # big banks: fold each state so the page stays short on a phone
            groups = "".join(f'<details class="st"><summary class="state">{html.escape(st)} <small>{len(li)}</small></summary><ul class="chips">{"".join(li)}</ul></details>'
                             for st, li in sorted(by_state.items()))
        else:
            groups = "".join(f'<p class="state">{html.escape(st)}</p><ul class="chips">{"".join(li)}</ul>' for st, li in sorted(by_state.items()))
        body = (f'<div class="bankhead big">{mono(bank)}<h1 data-bank="{html.escape(bank)}">{html.escape(bank)} IFSC codes</h1></div>'
                f'<div class="stat"><span><b>{inr(n_branches)}</b> branches</span><span><b>{inr(len(used))}</b> areas</span>'
                f'<span><b>{len(by_state)}</b> states</span></div>'
                f'<p class="lede">Pick your district to see every branch with its IFSC, MICR and address.</p>'
                f'<input class="find" data-for="#dl" placeholder="Type your district or state" aria-label="Filter districts"><div id="dl">{groups}</div>')
        with open(f"{out}/{b}/index.html", "w", encoding="utf-8") as fh:
            fh.write(page(t, body, f"IFSC codes of all {inr(n_branches)} {bank} branches, district by district, with MICR and address.",
                          f"{b}/", crumb(home_crumb, (bank, ""))))
        urls.append(f"{SITE_URL}/{b}/")
    hero = (f'<section class="hero"><div><h1>Find any bank\'s <em>IFSC code</em> in seconds</h1>'
            f'<p>{inr(total)} branches of {inr(len(banks))} banks across India. Free, no app, no login.</p>{SEARCH}</div>{HERO_ART}</section>')
    tiles = "".join(f'<li><a href="{bank_slug[k]}/">{mono(k)}<span>{html.escape(k)}</span></a></li>' for k in top)
    allb = "".join(f'<li><a href="{bank_slug[k]}/">{html.escape(k)}</a></li>' for k in sorted(banks))
    home = (f'<h2>How to read an IFSC</h2><div class="anat"><div class="a1"><b>SBIN</b><small>Bank code</small></div>'
            f'<div class="a2"><b>0</b><small>Zero</small></div><div class="a3"><b>000691</b><small>Branch code</small></div></div>'
            f'<h2>Popular banks</h2><ul class="tiles">{tiles}</ul>'
            f'<h2>All {inr(len(banks))} banks</h2><input class="find" data-for="#all" placeholder="Type your bank name" aria-label="Filter banks">'
            f'<ul class="chips scroll" id="all">{allb}</ul>{FAQ}')
    os.makedirs(f"{out}/idx", exist_ok=True)
    for prefix, m in index.items():
        with open(f"{out}/idx/{prefix}.json", "w") as fh:
            json.dump(m, fh, separators=(",", ":"))
    with open(f"{out}/index.html", "w", encoding="utf-8") as fh:
        fh.write(page("IFSC Code Finder: IFSC, MICR and address of every Indian bank branch", home,
                      f"Find the IFSC code of any of {inr(total)} bank branches in India. Copy it in one tap or share on WhatsApp. Free, updated weekly.",
                      "", "", hero))
    # Google accepts up to 50,000 URLs per sitemap file, so split into several.
    maps = []
    for i in range(0, len(urls), 50000):
        name = f"sitemap-{i // 50000}.xml"
        with open(f"{out}/{name}", "w") as fh:
            fh.write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
            fh.write("".join(f"<url><loc>{html.escape(u)}</loc></url>" for u in urls[i:i + 50000]) + "</urlset>")
        maps.append(name)
    with open(f"{out}/sitemap.xml", "w") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
        fh.write("".join(f"<sitemap><loc>{SITE_URL}/{m}</loc></sitemap>" for m in maps) + "</sitemapindex>")
    if re.fullmatch(r"[A-Za-z0-9-]{8,128}", INDEXNOW_KEY):
        with open(f"{out}/{INDEXNOW_KEY}.txt", "w") as fh:
            fh.write(INDEXNOW_KEY)
    with open(f"{out}/404.html", "w", encoding="utf-8") as fh:
        fh.write(page("Page not found", f"<h1>Page not found</h1><p class='lede'>That page has moved. Check your IFSC here or <a href='{SITE_URL}/'>browse all banks</a>.</p>{SEARCH}",
                      "Not found", "404.html"))
    with open(f"{out}/robots.txt", "w") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    if manifest:
        with open(manifest, "w") as fh:
            json.dump(hashes, fh, separators=(",", ":"))
    print(f"Built {len(urls)} pages for {len(banks)} banks")

if __name__ == "__main__":
    main(*sys.argv[1:4])
