#!/usr/bin/env python3
"""One comparison table for the exit and filter variants, same 16 sessions.

Entries and stops are the ATR-built ones (stop = nearest support - 1 ATR, stop no
further than 1.5 ATR) unless a row says otherwise. Every variant is resolved on the
sessions' own high/low/close; the stop is checked before the target inside a session
(the pessimistic reading). Commission 0.18% per side.

usage: exit_study.py <repo> [out.json]
"""
import json
import sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else ''
sys.argv = ['x', repo]
src = open(repo + '/_datajob/atr_levels.py', encoding='utf-8').read().split('res = {')[0]
ns = {'__name__': 'exit_study'}
exec(src, ns)

dates = ns['dates']
sessions = ns['sessions']
COMM = 0.36


def prices(sym, date):
    return (sessions[date].get('EGX_SNAPSHOT_PRICES') or {}).get(sym) or {}


def atr_of(sym, issued, entry):
    for p in (sessions[issued].get('SNIPER_PICKS') or []):
        if p.get('sym') == sym and p.get('atrPct'):
            return float(p['atrPct']) / 100.0 * entry
    return entry * 0.01


def pick_of(sym, issued):
    for p in (sessions[issued].get('SNIPER_PICKS') or []):
        if p.get('sym') == sym:
            return p
    return {}


def single(r, target):
    """One exit at `target`."""
    for date in dates:
        if date <= r['issued']:
            continue
        px = prices(r['sym'], date)
        hi, lo = px.get('high'), px.get('low')
        if hi is None or lo is None:
            continue
        if float(lo) <= r['stop']:
            return -1.0, (r['stop'] / r['entry'] - 1) * 100 - COMM
        if float(hi) >= target:
            rr = (target - r['entry']) / (r['entry'] - r['stop'])
            return rr, (target / r['entry'] - 1) * 100 - COMM
    return None, None


def two_stage(r, target):
    atr = atr_of(r['sym'], r['issued'], r['entry'])
    half = False
    trail = r['stop']
    got = 0.0
    left = 1.0
    for date in dates:
        if date <= r['issued']:
            continue
        px = prices(r['sym'], date)
        hi, lo, close = px.get('high'), px.get('low'), px.get('closePrice')
        if hi is None or lo is None:
            continue
        if float(lo) <= trail:
            got += left * (trail / r['entry'] - 1) * 100
            left = 0.0
            break
        if not half and float(hi) >= target:
            got += 0.5 * (target / r['entry'] - 1) * 100
            left = 0.5
            half = True
            trail = max(trail, r['entry'])
        if half and close is not None:
            trail = max(trail, float(close) - atr)
    if left > 0:
        last = ''
        for date in dates:
            if date <= r['issued']:
                continue
            c = prices(r['sym'], date).get('closePrice')
            if c is not None:
                last = c
        if last:
            got += left * (float(last) / r['entry'] - 1) * 100
    rr = got / 100.0 * (r['entry'] / (r['entry'] - r['stop']))
    return rr, got - COMM


def row(label, rs, rr_nets):
    n = len(rs)
    closed = [x for x in rr_nets if x[0] is not None]
    if not closed:
        return {'variant': label, 'ideas': n, 'per_session': round(n / len(dates), 2)}
    wins = [x for x in closed if x[1] > 0]
    return {'variant': label, 'ideas': n, 'per_session': round(n / len(dates), 2),
            'closed': len(closed), 'win': round(100 * len(wins) / len(closed), 1),
            'avgR': round(sum(x[0] for x in closed) / len(closed), 2),
            'avg_net': round(sum(x[1] for x in closed) / len(closed), 2)}


rows = ns['atr_rows']
base = ns['base']

table = []
table.append(row('0. published levels, exit at target 1',
                 base, [single(r, r['target']) for r in base]))
table.append(row('1. ATR levels, exit at target 1 (nearest resistance)',
                 rows, [single(r, r['target']) for r in rows]))
table.append(row('2. ATR levels, exit at target 2 (next resistance)',
                 rows, [single(r, float(pick_of(r['sym'], r['issued']).get('t2') or r['target'])) for r in rows]))
table.append(row('3. ATR levels, two-stage: half at target 1, rest trails 1 ATR',
                 rows, [two_stage(r, r['target']) for r in rows]))

liq = []
for r in rows:
    p = pick_of(r['sym'], r['issued'])
    val = prices(r['sym'], r['issued']).get('value')
    t20 = p.get('turn20')
    if val is None or not t20:
        continue
    if float(val) >= float(t20):
        liq.append(r)
table.append(row('4. ATR levels + session turnover above its 20-session average',
                 liq, [single(r, r['target']) for r in liq]))
table.append(row('5. ATR levels + liquidity + two-stage',
                 liq, [two_stage(r, r['target']) for r in liq]))

res = {'sessions': len(dates), 'table': table,
       'note': 'stop before target inside a session; commission 0.18% per side; '
               'ATR from the pick atrPct, 1% of price when a pick carries none'}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
for t in table:
    print(t)
