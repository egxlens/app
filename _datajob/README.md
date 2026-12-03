# _datajob
Daily data job (runs on GitHub Actions, see .github/workflows/daily-snap.yml).
scan_sniper.py reads Yahoo daily bars and the official EGX market-watch snapshot, make_snap.py turns the result into snap.json.
This folder starts with an underscore, so GitHub Pages does not serve it on the site.

## learn_daily.py (research log)
Runs at the end of make_snap.py, best effort (errors never fail the snap). Re-derives everything from 1y Yahoo bars plus the official snapshot, so it keeps no state.
Writes `patterns.json` (candidate rules, learn/test stats, promoted flag) and `movers_today.json` (top risers and fallers with tags) at the repo root, and commits only those two files itself (the workflow yml only commits snap.json).
Promotion rule: on weak-market days, hit rate beats the base rate by 8+ points in BOTH the older 70% and newest 30% of days, n >= 150 each. Nothing here feeds the app or the sniper levels.
Set LEARN_NO_PUSH=1 to skip the git step.

## hits_log.py
Keeps hits.json (ideas from the previous-session list that reached target 1 after entry, confirmed cases only, never removed). Run before learn_daily; committed by learn_daily's git step. The app's 'الفرص اللي تحققت' tab reads it.
