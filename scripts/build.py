"""Build a static IFSC lookup site from Razorpay's open IFSC dataset (MIT licence).

Usage: python scripts/build.py IFSC.csv site/ [pages-manifest.json]
Creates one page per bank, one per bank + district, plus a home page and sitemap.
"""
import csv, hashlib, html, json, os, re, sys, datetime, urllib.parse
from collections import defaultdict

SITE_URL = os.environ.get("SITE_URL", "https://YOUR-USERNAME.github.io/ifsc")
AFFILIATE_HTML = os.environ.get("AFFILIATE_HTML", "")  # optional raw HTML banner (advanced)
# Money settings. Each is hidden on the site until you set it as a repo variable.
# Values come from config.json in the repo root; a repo variable with the same name overrides it.
_CFG_PATH = os.environ.get("CONFIG_PATH") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")
_CFG = json.load(open(_CFG_PATH, encoding="utf-8")) if os.path.exists(_CFG_PATH) else {}


def setting(name):
    return (os.environ.get(name) or str(_CFG.get(name, ""))).strip()


REFERRAL_URL = setting("REFERRAL_URL")    # e.g. your EarnKaro profit link
REFERRAL_TEXT = setting("REFERRAL_TEXT") or "Open a zero-balance savings account or get a lifetime-free credit card"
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
        parts.append(f'{html.escape(o["text"])}: <a href="{html.escape(o["url"])}" '
                     f'rel="sponsored noopener" target="_blank"><b>Apply here</b></a> '
                     f'<small>(referral link, this site may earn a commission)</small>')
    return f'<div class="ad">{"<br>".join(parts)}</div>' if parts else ""


def upi_link():
    return "upi://pay?" + urllib.parse.urlencode({"pa": UPI_ID, "pn": UPI_NAME, "cu": "INR", "tn": "Support IFSC Code Finder"}, safe="@")


def tip_html():
    if not re.fullmatch(r"[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,64}", UPI_ID):
        return ""
    return (f'<div class="tip"><b>Found this useful?</b> Support this free site with any amount by UPI.<br>'
            f'<a class="btn" href="{html.escape(upi_link())}">Pay by UPI app</a> '
            f'or scan: <img src="{SITE_URL}/upi.svg" alt="UPI QR for {html.escape(UPI_ID)}" width="140" height="140"> '
            f'<br><small>UPI ID: {html.escape(UPI_ID)}</small></div>')

SEARCH = """<form id="q" onsubmit="go();return false"><label>Know the IFSC? Check it:
<input id="c" maxlength="11" placeholder="SBIN0000691" style="text-transform:uppercase"></label>
<button>Find</button> <span id="m"></span></form>
<script>async function go(){const c=document.getElementById('c').value.trim().toUpperCase();
const m=document.getElementById('m');if(!/^[A-Z]{4}0[A-Z0-9]{6}$/.test(c)){m.textContent='IFSC is 11 characters, like SBIN0000691';return}
try{const r=await fetch('idx/'+c.slice(0,4)+'.json');const j=await r.json();
if(j[c]){location.href=j[c]+'#'+c}else{m.textContent='Not found'}}catch(e){m.textContent='Not found'}}</script>"""

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "na"

OFFERS = []
TIP = VERIFY = ""


def page(title, body, desc):
    BANNER = banner_html(title)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{VERIFY}<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<style>body{{font-family:system-ui,sans-serif;max-width:900px;margin:auto;padding:1rem;line-height:1.5}}
tr:target{{background:#fff3c4}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:.4rem;text-align:left}}
.ad{{background:#f5f5f5;padding:.6rem;margin:1rem 0}}
.tip{{border:1px solid #ddd;padding:.8rem;margin:1.5rem 0}}.tip img{{vertical-align:middle}}
.btn{{display:inline-block;background:#0a7;color:#fff;padding:.4rem .8rem;border-radius:4px;text-decoration:none}}</style></head><body>
<p><a href="{SITE_URL}/">IFSC Code Finder</a></p>{BANNER}
{body}{TIP}<footer><p>Data: <a href="https://github.com/razorpay/ifsc">Razorpay IFSC</a> (MIT). Updated {datetime.date.today()}. Confirm with your bank before large transfers.</p></footer></body></html>"""

def main(csv_path, out, manifest=None):
    global OFFERS, TIP, VERIFY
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
    if TIP:
        import segno  # pure-Python QR generator, installed by the workflow
        segno.make(upi_link(), error="m").save(f"{out}/upi.svg", scale=4, border=2)
    home = ["<h1>IFSC Code Finder for every Indian bank branch</h1>", SEARCH, "<h2>Browse by bank</h2><ul>"]
    used_banks = set()
    for bank in sorted(banks):
        b = base_b = slug(bank)
        n = 2
        while b in used_banks:  # e.g. "XYZ Bank" and "XYZ Bank." share a slug
            b, n = f"{base_b}-{n}", n + 1
        used_banks.add(b)
        os.makedirs(f"{out}/{b}", exist_ok=True)
        items = []
        used = set()
        for (state, district), rows in sorted(banks[bank].items()):
            d = base = slug(f"{state}-{district}")
            n = 2
            while d in used:  # two districts can share a slug, e.g. differing only in punctuation
                d, n = f"{base}-{n}", n + 1
            used.add(d)
            trs = "".join(
                f"<tr id=\"{r['IFSC']}\"><td>{html.escape(r['BRANCH'])}</td><td><b>{r['IFSC']}</b></td>"
                f"<td>{html.escape(r['MICR'] or '-')}</td><td>{html.escape(r['ADDRESS'])}</td></tr>" for r in rows)
            t = f"{bank} IFSC codes in {district}, {state}"
            body = (f"<h1>{html.escape(t)}</h1><p>{len(rows)} branches.</p><table><tr><th>Branch</th>"
                    f"<th>IFSC</th><th>MICR</th><th>Address</th></tr>{trs}</table>")
            with open(f"{out}/{b}/{d}.html", "w", encoding="utf-8") as fh:
                fh.write(page(t, body, f"IFSC, MICR and address of all {bank} branches in {district}, {state}."))
            urls.append(f"{SITE_URL}/{b}/{d}.html")
            hashes[f"{SITE_URL}/{b}/{d}.html"] = hashlib.sha1(trs.encode()).hexdigest()[:12]
            for r in rows:
                index[r["IFSC"][:4]][r["IFSC"]] = f"{b}/{d}.html"
            items.append(f'<li><a href="{d}.html">{html.escape(district)}, {html.escape(state)}</a></li>')
        t = f"{bank} IFSC codes by district"
        with open(f"{out}/{b}/index.html", "w", encoding="utf-8") as fh:
            fh.write(page(t, f"<h1>{html.escape(t)}</h1><ul>{''.join(items)}</ul>", t))
        urls.append(f"{SITE_URL}/{b}/")
        home.append(f'<li><a href="{b}/">{html.escape(bank)}</a></li>')
    home.append("</ul>")
    os.makedirs(f"{out}/idx", exist_ok=True)
    for prefix, m in index.items():
        with open(f"{out}/idx/{prefix}.json", "w") as fh:
            json.dump(m, fh, separators=(",", ":"))
    with open(f"{out}/index.html", "w", encoding="utf-8") as fh:
        fh.write(page("IFSC Code Finder - all Indian banks", "".join(home), "Find the IFSC code of any Indian bank branch."))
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
        fh.write(page("Page not found", "<h1>Page not found</h1><p><a href='" + SITE_URL + "/'>Search all banks</a></p>", "Not found"))
    with open(f"{out}/robots.txt", "w") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    if manifest:
        with open(manifest, "w") as fh:
            json.dump(hashes, fh, separators=(",", ":"))
    print(f"Built {len(urls)} pages for {len(banks)} banks")

if __name__ == "__main__":
    main(*sys.argv[1:4])
