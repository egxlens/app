# EGX Lens - brief for a developer or an AI assistant

## What it is
A phone-first web app for Egyptian stock analysis. Arabic UI, right to left, built for retail investors who follow the Egyptian Exchange (EGX). It shows a daily snapshot of the market, a short list of names with entry/stop/target levels, sector and turnover context, a watchlist, charts, and a licence screen that gates the paid features. Everything runs in the browser from static files. There is no backend server.

Live: https://egxlens.github.io/app/
Repo: https://github.com/egxlens/app (public, owner: egxlens, branch: main)

## Layout
- `index.html` - the single page shell, styles, and the inline boot code. This is the entry point.
- `app.<hash>.js` - the compiled React app bundle that index.html loads. Only the hash referenced inside index.html is live; the older bundles are kept for rollback. There is no application source tree in the repo: the bundle is the source of truth, so changes are made by careful edits to the bundle or to index.html, then verified in a browser.
- `sw.js`, `manifest.webmanifest`, icons - PWA install and offline shell.
- `version.json` - the published version. The bundle carries a baked copy of the same version string; the two must match or the app reloads itself in a loop.
- `_datajob/` - Python 3 jobs (standard library only) that produce the data files. See the pipeline below. `_datajob/README.md` describes each script.
- `.github/workflows/` - the scheduled GitHub Actions that run those jobs and commit their output.
- Data files served next to the app: `snap.json` (daily snapshot: prices, picks, plans, own candle history), `drop.json` (intraday liquidity and sector drop), `live.json` (latest prices), `hist.json` (daily candles), `flags.json`, `learn.json`, `sharia.json`, `patterns.json`, `engine.json`, `notices.json`, `movers_today.json`, `hits.json`, `livlog.json`, `subs.json`, `offer.json`.
- `archive/`, `audio/`, `ads/`, `ocr/`, `dl/` - historical plans, chart audio, ad images, the OCR library used by the chart-reading tool, and install files. Not needed to work on the app.
- `patch*.py` - the small scripts used to make individual bundle edits. They document the edit history.

## Data pipeline
Sources: the Egyptian Exchange's public market-watch feed (delayed roughly 15 minutes), Yahoo Finance daily bars for the symbols it still covers, and a hand-maintained sharia screen list.

Jobs, all in `_datajob/`, all writing JSON into the repo root:
- `scan_sniper.py` - once per trading day, reads the exchange feed, ranks the universe, writes `snap.json` (prices, the day's picks, the published plans, and the accumulating own candle history for symbols Yahoo cannot chart).
- `make_drop.py` / `gift_intraday.py` - intraday liquidity and sector view, writes `drop.json`.
- `make_live.py` / `intraday_live.py` - the latest price table, writes `live.json`.
- `learn_daily.py`, `leaders.py`, `risk.py`, `make_flags.py`, `hits_log.py`, `livlog_publish.py` - supporting outputs.
- `verify_publish.py` - checks a published file actually serves what was just committed.

Schedule: GitHub Actions. `daily-snap.yml` runs the daily snapshot after the close, `liq-1100.yml` the 11:00 Cairo liquidity pass, `live-prices.yml` the intraday price refresh. Times in the workflows are UTC. Each job commits its own output file and pushes to main.

Serving: GitHub Pages serves the repo root at https://egxlens.github.io/app/ , so every committed data file is immediately fetchable at https://egxlens.github.io/app/<file>. The app reads them with cache-busting query strings.

## How a release goes out
1. Start from the last good state: `git fetch origin main && git reset --hard FETCH_HEAD`.
2. Make one change only. Verify it in a browser at phone width (390x844) before anything else.
3. Bump the version in both `version.json` and the baked string in the bundle.
4. Commit only the files that changed, push to main. GitHub Pages publishes in under a minute.
5. Verify live: fetch the served file with a cache-busting parameter and confirm it carries the change.

Rollback: every release is tagged and archived as a zip. To roll back, check out the previous tag, restore it over main with a new commit (never rewrite pushed history), bump the version, push.

## Hard rules
- The UI is Arabic, right to left, and customer-facing text never mentions AI, models, servers, internal limits, or where the data comes from. Short, calm, factual. No recommendations, no urgency, no verdicts, never single out one stock.
- No secrets in the repo: no tokens, keys, passwords, .env files or personal identifiers. Anything the app needs that is secret must stay outside it.
- One change at a time, always from the last good version, always tested before it ships.
- Do not change the level mathematics (entry, stop, targets), the licence format or the storage keys. The licence/paywall screen stays as it is.
- Never delete data or a feature. Corrections are follow-up commits.
- Never `git add -A`; add the exact paths you changed.

## Open gaps
- Candle history for the symbols Yahoo does not cover is short: the exchange feed serves one session per request and has no history endpoint, so daily bars only accumulate forward. As of this release the non-Yahoo names have about 9 sessions each; reaching 25 takes roughly 16 more trading days. Do not interpolate or invent a bar.
- The scoring/engine specification is still waiting on final numbers from the product owner.
