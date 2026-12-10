# IFSC Code Finder

A free, fully automated website that lists the IFSC code, MICR code and address of every
Indian bank branch. GitHub Actions downloads the open [Razorpay IFSC dataset](https://github.com/razorpay/ifsc)
(MIT licence) every Sunday, rebuilds about 91,000 pages (one per bank and district) and
publishes them to GitHub Pages. Nothing costs money and nothing needs doing after setup.

## One-time setup (about 10 minutes)

1. **Make the repo public**: Settings > General > Danger Zone > Change visibility > Public.
   Free GitHub Pages and unlimited free Actions minutes need a public repo.
2. **Turn on Pages**: Settings > Pages > Build and deployment > Source: **GitHub Actions**.
3. **Money settings (optional, each stays hidden until set)**: edit `config.json` in the repo
   (pencil icon on GitHub, then Commit; the site rebuilds by itself), or, to override it, add a repository
   variable with the same name under Settings > Secrets and variables > Actions > Variables:

   | Variable | Example | What it shows |
   | --- | --- | --- |
   | `REFERRAL_URL` | `https://ekaro.in/...` | A bank account / credit card referral banner on every page |
   | `REFERRAL_TEXT` | `Get a lifetime-free credit card` | Optional wording for that banner |
   | `UPI_ID` | `yourname@okaxis` | A "support this site" box with a UPI pay button and QR code |
   | `UPI_NAME` | `Gulzar` | Optional payee name shown in UPI apps |

   More referral links: add them to the `REFERRALS` list in `config.json`
   (`{"url": "https://...", "text": "Get the XYZ credit card"}`). Pages rotate through all
   links evenly, so each one gets visitors.

   Editing `config.json` rebuilds the site automatically. After changing a repo variable, run the workflow once (step 4).
4. **First run**: Actions tab > "Rebuild IFSC site" > Run workflow. It takes about 3 minutes.
   Your site is then live at `https://destro0007.github.io/ifsc-code-finder/`.
5. **Search engines**: every build automatically tells Bing, Yandex and other IndexNow engines
   about new or changed pages (key in `config.json`). For Google, one manual step is needed:
   **Get Google traffic**: add the site in [Google Search Console](https://search.google.com/search-console)
   (URL-prefix property `https://destro0007.github.io/ifsc-code-finder/`), choose the "HTML tag"
   method, paste the code into `GOOGLE_SITE_VERIFICATION` in `config.json`, wait 3 minutes for the
   rebuild, click Verify, then submit `sitemap.xml`. Bing Webmaster Tools can import the site from
   Search Console, or use `BING_SITE_VERIFICATION` the same way.
6. **Launch promotion (one time)**: share the site where people ask for IFSC codes
   (r/IndiaInvestments, r/personalfinanceindia, Quora answers, Telegram finance groups you belong to).

After that, it rebuilds itself every Sunday at 2:00 AM IST and commits `last-updated.txt`,
so GitHub never pauses the schedule.

## How it works

| File | What it does |
| --- | --- |
| `.github/workflows/build.yml` | Weekly schedule: test, download data, build, deploy to Pages |
| `scripts/build.py` | Turns the CSV into bank pages, bank + district pages, a search index, sitemaps |
| `tests/` | Small sample of the data and a build test |

Run locally:

```
curl -fsSL -o IFSC.csv https://github.com/razorpay/ifsc/releases/latest/download/IFSC.csv
python scripts/build.py IFSC.csv site
python -m http.server -d site
```

## Data and rules

Data © Razorpay, MIT licence; keep the footer credit. Codes can change, so the site tells users to
confirm with their bank before large transfers.
