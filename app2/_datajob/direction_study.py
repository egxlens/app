#!/usr/bin/env python3
"""Two directions on the same 90 sessions: pullback (with new exits) and breakout.

A. Pullback (the current product idea): entry = close, support = highest pivot low
   below it, stop = support - 1 ATR. Exits measured: target at 1R, target at 1R with
   the stop moved to break-even once price has gone 0.5R, and target at the nearest
   resistance (the baseline already reported).
B. Breakout: entry = close when it is above the highest pivot high of the last 20
   sessions, stop = that broken level - 1 ATR, target = the next pivot high above.
   This drops "wait for the pullback" completely.

Both use hist/<sym>.json only, the same 90-session window, the pessimistic reading
(stop before target inside a session) and 0.18% commission per side.

usage: direction_study.py <repo> [out.json]
"""
import json
import os
import sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else ''
WINDOW, LOOK, ATR_N, SPAN = 90, 60, 14, 2
COMM = 0.36


def pivots(win):
    highs, lows = [], []
    for j in range(SPAN, len(win) - SPAN):
        hi, lo = float(win[j]['high']), float(win[j]['low'])
        if all(hi >= float(win[k]['high']) for k in range(j - SPAN, j + SPAN + 1) if k != j):
            highs.append(hi)
        if all(lo <= float(win[k]['low']) for k in range(j - SPAN, j + SPAN + 1) if k != j):
            lows.append(lo)
    return highs, lows


def walk(bars, i, entry, stop, target, be_at=None):
    """Return (net %, realised R). Break-even moves the stop to the entry at `be_at` R."""
    risk = entry - stop
    if risk <= 0:
        return None, None
    moved = False
    for k in range(i + 1, len(bars)):
        lo, hi = float(bars[k]['low']), float(bars[k]['high'])
        if lo <= stop:
            r = (stop - entry) / risk
            return (stop / entry - 1) * 100 - COMM, r
        if be_at is not None and not moved and hi >= entry + be_at * risk:
            stop = entry
            moved = True
        if hi >= target:
            r = (target - entry) / risk
            return (target / entry - 1) * 100 - COMM, r
    return None, None


pullback, breakout = [], []
skipped = {'no_levels': 0, 'stop_too_wide': 0, 'no_atr': 0, 'no_next_res': 0}

for fn in sorted(os.listdir(os.path.join(repo, 'hist'))):
    if not fn.endswith('.json') or fn == 'index.json':
        continue
    try:
        d = json.load(open(os.path.join(repo, 'hist', fn), encoding='utf-8'))
    except Exception:
        continue
    bars = d.get('sessions') or []
    if len(bars) < LOOK + ATR_N + 2:
        continue
    sym = d.get('symbol') or fn[:-5]
    bars = bars[-WINDOW - LOOK - ATR_N:]
    n = len(bars)
    for i in range(max(n - WINDOW, LOOK), n):
        e = float(bars[i]['close'])
        if e <= 0:
            continue
        seg = bars[i - ATR_N:i]
        atr = sum(float(x['high']) - float(x['low']) for x in seg) / len(seg)
        if atr <= 0:
            skipped['no_atr'] += 1
            continue
        highs, lows = pivots(bars[i - LOOK:i])
        sup = max([x for x in lows if x < e], default=None)
        res = min([x for x in highs if x > e], default=None)

        # A. pullback to support
        if sup is not None and res is not None:
            stop = sup - atr
            if stop >= e or (e - stop) > 1.5 * atr:
                skipped['stop_too_wide'] += 1
            else:
                risk = e - stop
                pullback.append({'sym': sym, 'date': bars[i]['date'], 'entry': e, 'stop': stop,
                                 'target': e + risk,
                                 'be': walk(bars, i, e, stop, e + risk, be_at=0.5),
                                 'plain': walk(bars, i, e, stop, e + risk),
                                 'res': walk(bars, i, e, stop, res)})
        else:
            skipped['no_levels'] += 1

        # B. breakout above the last 20 sessions' high
        prior = bars[i - 20:i]
        broken = max(float(x['high']) for x in prior)
        if e > broken:
            stop = broken - atr
            above = [x for x in highs if x > e]
            if stop < e and above:
                breakout.append({'sym': sym, 'date': bars[i]['date'], 'entry': e, 'stop': stop,
                                 'target': min(above),
                                 'plain': walk(bars, i, e, stop, min(above))})
            else:
                skipped['no_next_res'] += 1


def summarise(sel, key, label):
    vals = [x[key] for x in sel if x[key][0] is not None]
    if not vals:
        return {'variant': label, 'n': 0}
    nets = [v[0] for v in vals]
    rs = [v[1] for v in vals]
    wins = [v for v in nets if v > 0]
    dates = sorted({x['date'] for x in sel})
    return {'variant': label, 'ideas': len(sel), 'per_session': round(len(sel) / max(1, len(dates)), 2),
            'trades': len(vals), 'win': round(100 * len(wins) / len(vals), 1),
            'avgR': round(sum(rs) / len(rs), 2), 'avg_net': round(sum(nets) / len(nets), 2),
            'small_sample': len(vals) < 30}


def halves(sel, key, label):
    dates = sorted({x['date'] for x in sel})
    if not dates:
        return []
    mid = dates[len(dates) // 2]
    a = summarise([x for x in sel if x['date'] < mid], key, label + ' - first half')
    b = summarise([x for x in sel if x['date'] >= mid], key, label + ' - second half')
    return [a, b]


table = []
table.append(summarise(pullback, 'plain', 'A1 pullback, target 1R'))
table.append(summarise(pullback, 'be', 'A2 pullback, target 1R, stop to break-even at 0.5R'))
table.append(summarise(pullback, 'res', 'A3 pullback, target at nearest resistance'))
table.append(summarise(breakout, 'plain', 'B  breakout above the 20-session high, target at the next resistance'))
table += halves(pullback, 'plain', 'A1')
table += halves(breakout, 'plain', 'B')

res = {'window': WINDOW, 'skipped': skipped, 'table': table,
       'note': 'stop before target inside a session; commission 0.18% per side; '
               'small_sample marks under 30 trades'}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
for t in table:
    print(t)
