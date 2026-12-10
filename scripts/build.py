"""Build a static IFSC lookup site from Razorpay's open IFSC dataset (MIT licence).

Usage: python scripts/build.py IFSC.csv site/
Creates one page per bank, one per bank + district, plus a home page and sitemap.
"""
import csv, html, json, os, re, sys, datetime
from collections import defaultdict

SITE_URL = os.environ.get("SITE_URL", "https://YOUR-USERNAME.github.io/ifsc")
AFFILIATE_HTML = os.environ.get("AFFILIATE_HTML", "")  # optional banner, e.g. a referral link

SEARCH = """<form id="q" onsubmit="go();return false"><label>Know the IFSC? Check it:
<input id="c" maxlength="11" placeholder="SBIN0000691" style="text-transform:uppercase"></label>
<button>Find</button> <span id="m"></span></form>
<script>async function go(){const c=document.getElementById('c').value.trim().toUpperCase();
const m=document.getElementById('m');if(!/^[A-Z]{4}0[A-Z0-9]{6}$/.test(c)){m.textContent='IFSC is 11 characters, like SBIN0000691';return}
try{const r=await fetch('idx/'+c.slice(0,4)+'.json');const j=await r.json();
if(j[c]){location.href=j[c]+'#'+c}else{m.textContent='Not found'}}catch(e){m.textContent='Not found'}}</script>"""

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "na"

def page(title, body, desc):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<style>body{{font-family:system-ui,sans-serif;max-width:900px;margin:auto;padding:1rem;line-height:1.5}}
tr:target{{background:#fff3c4}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:.4rem;text-align:left}}
.ad{{background:#f5f5f5;padding:.6rem;margin:1rem 0}}</style></head><body>
<p><a href="{SITE_URL}/">IFSC Code Finder</a></p>{f'<div class="ad">{AFFILIATE_HTML}</div>' if AFFILIATE_HTML else ''}
{body}<footer><p>Data: <a href="https://github.com/razorpay/ifsc">Razorpay IFSC</a> (MIT). Updated {datetime.date.today()}. Confirm with your bank before large transfers.</p></footer></body></html>"""

def main(csv_path, out):
    banks = defaultdict(lambda: defaultdict(list))
    index = defaultdict(dict)  # IFSC prefix -> {IFSC: page path}, powers the search box
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            bank = r["BANK"] or r["IFSC"][:4]
            banks[bank][(r["STATE"].title(), r["DISTRICT"].title())].append(r)
    urls = []
    os.makedirs(out, exist_ok=True)
    home = ["<h1>IFSC Code Finder for every Indian bank branch</h1>", SEARCH, "<h2>Browse by bank</h2><ul>"]
    for bank in sorted(banks):
        b = slug(bank)
        os.makedirs(f"{out}/{b}", exist_ok=True)
        items = []
        for (state, district), rows in sorted(banks[bank].items()):
            d = slug(f"{state}-{district}")
            trs = "".join(
                f"<tr id=\"{r['IFSC']}\"><td>{html.escape(r['BRANCH'])}</td><td><b>{r['IFSC']}</b></td>"
                f"<td>{html.escape(r['MICR'] or '-')}</td><td>{html.escape(r['ADDRESS'])}</td></tr>" for r in rows)
            t = f"{bank} IFSC codes in {district}, {state}"
            body = (f"<h1>{html.escape(t)}</h1><p>{len(rows)} branches.</p><table><tr><th>Branch</th>"
                    f"<th>IFSC</th><th>MICR</th><th>Address</th></tr>{trs}</table>")
            with open(f"{out}/{b}/{d}.html", "w", encoding="utf-8") as fh:
                fh.write(page(t, body, f"IFSC, MICR and address of all {bank} branches in {district}, {state}."))
            urls.append(f"{SITE_URL}/{b}/{d}.html")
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
    with open(f"{out}/404.html", "w", encoding="utf-8") as fh:
        fh.write(page("Page not found", "<h1>Page not found</h1><p><a href='" + SITE_URL + "/'>Search all banks</a></p>", "Not found"))
    with open(f"{out}/robots.txt", "w") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    print(f"Built {len(urls)} pages for {len(banks)} banks")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
