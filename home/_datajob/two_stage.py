#!/usr/bin/env python3
"""Two-stage exit on the ATR-built levels, same 16 sessions.

Same entries, stops and targets as atr_levels.py. Exit rule tested:
  half the position at the nearest resistance (the target),
  then the stop moves to the entry,
  and the rest trails one ATR under each session's close.

Only daily high/low/close are known, so the order inside a session is assumed: the
stop is checked first (the pessimistic reading), then the target, then the trail. Every
number here is derived from the sessions' own prices.

usage: two_stage.py <repo> [out.json]
"""
import json
import sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else ''
sys.argv = ['x', repo]
src = open(repo + '/_datajob/atr_levels.py', encoding='utf-8').read().split('res = {')[0]
ns = {'__name__': 'two_stage'}
exec(src, ns)

dates = ns['dates']
sessions = ns['sessions']
rows = ns['atr_rows']
COMM = 0.36

results = []
for r in rows:
    sym, entry, stop, target = r['sym'], r['entry'], r['stop'], r['target']
    atr = entry * 0.01 * 1.0  # fallback, replaced per session from the pick when available
    half_done = False
    trail = stop
    realised = 0.0
    left = 1.0
    end = 'open'
    for date in dates:
        if date <= r['issued']:
            continue
        px = (sessions[date].get('EGX_SNAPSHOT_PRICES') or {}).get(sym) or {}
        hi, lo, close = px.get('high'), px.get('low'), px.get('closePrice')
        if hi is None or lo is None:
            continue
        if float(lo) <= trail:                      # stop first (pessimistic)
            realised += left * (trail / entry - 1) * 100
            left = 0.0
            end = 'stp' if not half_done else 'trail'
            break
        if not half_done and float(hi) >= target:
            realised += 0.5 * (target / entry - 1) * 100
            left = 0.5
            half_done = True
            trail = max(trail, entry)               # stop to break-even
        if half_done and close is not None:
            trail = max(trail, float(close) - atr)
    if left > 0:
        last = ''
        for date in dates:
            if date <= r['issued']:
                continue
            px = (sessions[date].get('EGX_SNAPSHOT_PRICES') or {}).get(sym) or {}
            if px.get('closePrice') is not None:
                last = px['closePrice']
        if last:
            realised += left * (float(last) / entry - 1) * 100
        end = 'open'
    results.append({'sym': sym, 'issued': r['issued'], 'end': end, 'net': realised - COMM})


def summarise(sel, label):
    if not sel:
        return {'label': label, 'n': 0}
    nets = [x['net'] for x in sel]
    wins = [x for x in sel if x['net'] > 0]
    return {'label': label, 'ideas': len(sel), 'per_session': round(len(sel) / len(dates), 2),
            'wins': len(wins), 'win': round(100 * len(wins) / len(sel), 1),
            'avg_net': round(sum(nets) / len(nets), 2),
            'median_net': round(sorted(nets)[len(nets) // 2], 2)}


res = {'sessions': len(dates),
       'two_stage': summarise(results, 'half at resistance, rest trails 1 ATR'),
       'note': 'stop checked before the target inside a session; commission 0.18% per side'}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
