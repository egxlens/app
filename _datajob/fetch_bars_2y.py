#!/usr/bin/env python3
"""Fetch two years of daily bars for every traded symbol, for the app chart file.

The scan keeps its own one-year fetch (its analysis is tuned to that window), so the
chart's bars come from here instead. Writes SYM.json per symbol, Yahoo chart format.

usage: fetch_bars_2y.py <out_dir> [snap.json]
"""
import json, os, sys, time, urllib.request

out = sys.argv[1] if len(sys.argv) > 1 else '/downloads/egx-lens/yahoo2y'
snap = sys.argv[2] if len(sys.argv) > 2 else '/downloads/rc2/snap.json'
os.makedirs(out, exist_ok=True)
try:
    syms = sorted((json.load(open(snap, encoding='utf-8')) or {}).get('EGX_SNAPSHOT_PRICES') or {})
except Exception:
    syms = []
if not syms:
    print('no symbols', file=sys.stderr); sys.exit(1)

ok = fail = 0
for s in syms:
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{s}.CA?range=2y&interval=1d'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
        j = json.loads(raw)
        if not (j.get('chart') or {}).get('result'):
            fail += 1; continue
        open(os.path.join(out, s.upper() + '.json'), 'wb').write(raw)
        ok += 1
    except Exception:
        fail += 1
    time.sleep(0.06)
print(f'fetched {ok} ok, {fail} failed, out={out}')
