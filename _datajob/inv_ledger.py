#!/usr/bin/env python3
"""Build the investment-idea ledger from the real history of snap.json in git.

Every commit that touched snap.json carries SNIPER_LAST_DATE and the SNIPER_INV list
for that session, plus that session's own EGX_SNAPSHOT_PRICES (high/low/close). Nothing
here is estimated: a symbol's issue date and levels come from the first snapshot that
listed it, and its outcome is read off the later sessions' own highs and lows.

usage: inv_ledger.py <repo> <out.csv> [<out.json>]
"""
import csv
import json
import os
import subprocess
import sys

repo = sys.argv[1]
out_csv = sys.argv[2]
out_json = sys.argv[3] if len(sys.argv) > 3 else ''


def sh(args):
    return subprocess.run(args, cwd=repo, capture_output=True, text=True).stdout


commits = [c for c in sh(['git', 'log', '--format=%h', '--', 'snap.json']).split() if c]
commits.reverse()  # oldest first

sessions = {}   # date -> {'inv': {sym: rec}, 'prices': {...}}
for c in commits:
    raw = sh(['git', 'show', '%s:snap.json' % c])
    if not raw.strip():
        continue
    try:
        d = json.loads(raw)
    except Exception:
        continue
    date = d.get('SNIPER_LAST_DATE') or ''
    if not date:
        continue
    inv = {}
    for it in (d.get('SNIPER_INV') or []):
        if isinstance(it, dict) and it.get('sym'):
            inv[it['sym']] = it
    prices = d.get('EGX_SNAPSHOT_PRICES') or {}
    # the newest commit for a session wins
    sessions[date] = {'inv': inv, 'prices': prices}

dates = sorted(sessions)
rows = []
seen = {}
for date in dates:
    for sym, rec in sessions[date]['inv'].items():
        if sym in seen:
            continue
        seen[sym] = True
        rows.append({'sym': sym, 'issued': date, 'entry': rec.get('entry'), 't1': rec.get('t1'),
                     'stop': rec.get('stop'), 'rr': rec.get('rr'), 'name': rec.get('name', '')})

# outcome per idea, from the sessions that came after the issue date
for r in rows:
    sym = r['sym']
    e, t1, s = r['entry'], r['t1'], r['stop']
    r['status'] = 'open'
    r['closed'] = ''
    r['last_close'] = ''
    r['chg_pct'] = ''
    if e in (None, 0):
        continue
    for date in dates:
        if date <= r['issued']:
            continue
        px = sessions[date]['prices'].get(sym) or {}
        hi, lo = px.get('high'), px.get('low')
        if hi is not None and t1 is not None and float(hi) >= float(t1):
            r['status'] = 'tgt'
            r['closed'] = date
            break
        if lo is not None and s is not None and float(lo) <= float(s):
            r['status'] = 'stp'
            r['closed'] = date
            break
    last = ''
    for date in dates:
        if date <= r['issued']:
            continue
        px = sessions[date]['prices'].get(sym) or {}
        if px.get('closePrice') is not None:
            last = px['closePrice']
    r['last_close'] = last
    if last not in ('', None):
        r['chg_pct'] = round((float(last) / float(e) - 1) * 100, 2)

fields = ['sym', 'name', 'issued', 'entry', 't1', 'stop', 'rr', 'status', 'closed', 'last_close', 'chg_pct']
with open(out_csv, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in sorted(rows, key=lambda x: (x['issued'], x['sym'])):
        w.writerow({k: r.get(k) for k in fields})

summary = {'sessions': dates, 'ideas': len(rows),
           'tgt': sum(1 for r in rows if r['status'] == 'tgt'),
           'stp': sum(1 for r in rows if r['status'] == 'stp'),
           'open': sum(1 for r in rows if r['status'] == 'open')}
if out_json:
    json.dump(summary, open(out_json, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False))
for r in rows:
    print(' ', r['issued'], r['sym'], r['entry'], r['t1'], r['stop'], r['status'], r['closed'], r['chg_pct'])
