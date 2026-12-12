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

## verify_publish.py (pre-publish gate)
Ahmed's rule: the numbers must be right, 100%. make_snap.py and make_drop.py call this
themselves once the artifact is written and exit non-zero if anything differs, so the
workflow stops before its commit step and a wrong number never reaches the site. The
gate therefore cannot be skipped by editing a workflow. `EGX_SKIP_GATE=1` skips it and
prints a loud line, for a manual re-publish of an artifact already known good.
`--only drop` verifies just the 11:00 liquidity card in its own job (its own date and
build times, its total, sector shares and pick prices); the default `--only all` covers
the snapshot, every zone and support, every sniper entry/stop/target and its reward/risk,
every frozen stock-page plan, the card and the live log. It re-reads the official EGX
market-watch snapshot and the Yahoo daily bars, so it needs network; `--offline` checks
stamps and arithmetic only, `--selftest` injects faults and proves each one is caught,
`--json` writes the report.

## verify_breadth.py (one session label, one row set)
snap.json keeps every symbol it knows about, including rows whose last trade was an
earlier session (2026-12-10: 225 rows, 37 stale). Counting all of them mixes sessions:
225 rows give 99/102/24 while the session's own 188 rows give 85/84/19. Every breadth
number must be counted over the row set of the session it is labelled with.

    python3 _datajob/verify_breadth.py snap.json                     # report both sets
    python3 _datajob/verify_breadth.py snap.json --expect "188 85 84 19"
    python3 _datajob/verify_breadth.py snap.json --feed              # also re-read the feed

It fails when a row has no session, a row is dated after the session, the session row
set is empty, a breadth block inside the snapshot disagrees with the session set, or
`--expect` (a number read off a screen) disagrees with it. `verify_publish.py` runs the
same check on every publish, so a mixed-session count cannot ship.

## verify_bars.py also guards the series, not only the date
A date-only freshness check passes a broken series: ORAS carried 130 zero-volume bars
at 71.05 and then printed 728 in the session bar. So for every symbol carrying the
session bar the check now also requires comparable price units (no jump past 1.5x or
under 0.67x from the bar before it, and the bar before it must agree with snap.json's
previous close), no run of two or more zero-volume bars immediately before the session
bar, and the session bar's high and low equal to snap.json's. Symbols failing any of
these are listed as not chart-eligible in the output and in bars_log.json. Nothing is
ever rescaled, patched or deleted: a suspect series is flagged, never rewritten.
`--strict` makes a single not chart-eligible symbol exit non-zero.
