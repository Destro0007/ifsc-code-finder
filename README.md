# IFSC Code Finder

A free, fully automated website that lists the IFSC code, MICR code and address of every
Indian bank branch. GitHub Actions downloads the open [Razorpay IFSC dataset](https://github.com/razorpay/ifsc)
(MIT licence) every Sunday, rebuilds about 91,000 pages (one per bank and district) and
publishes them to GitHub Pages. Nothing costs money and nothing needs doing after setup.

## One-time setup (about 10 minutes)

1. **Make the repo public**: Settings > General > Danger Zone > Change visibility > Public.
   Free GitHub Pages and unlimited free Actions minutes need a public repo.
2. **Turn on Pages**: Settings > Pages > Build and deployment > Source: **GitHub Actions**.
3. **Optional, your referral banner**: Settings > Secrets and variables > Actions > Variables >
   New variable named `AFFILIATE_HTML`, value for example
   `Open a zero-balance account: <a href="YOUR-REFERRAL-LINK" rel="sponsored">apply here</a>`.
4. **First run**: Actions tab > "Rebuild IFSC site" > Run workflow. It takes about 3 minutes.
   Your site is then live at `https://destro0007.github.io/ifsc-code-finder/`.
5. **Get Google traffic**: add the site in [Google Search Console](https://search.google.com/search-console)
   (URL-prefix property, verify with the HTML-file method by committing the file Google gives you),
   then submit `sitemap.xml`.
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
