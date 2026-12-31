#!/usr/bin/env python3
"""90-session backtest of the ATR level rule, built only from hist/<sym>.json.

Rule (parent proposal, same as the 16-session study):
  entry      = that session's close
  support    = the highest pivot low below the entry in the previous 60 sessions
  resistance = the lowest pivot high above the entry in the same window
  stop       = support - 1 ATR, rejected when it is further than 1.5 ATR from the entry
  ATR        = the mean of (high - low) over the 14 sessions before the entry session

Two exits are measured on the same ideas: one target at the resistance, and a two-stage
exit (half at the resistance, the rest trailing 1 ATR under the close, stop to break-even
once the first half is out). The stop is checked before the target inside a session.
No turnover is available in hist/, so the liquidity filter cannot be measured here - the
script says so instead of approximating it.

usage: hist_study.py <repo> [out.json]
"""
import json
import os
import sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else ''
WINDOW = 90
HALF = 45
PIVOT_SPAN = 2
LOOKBACK = 60
ATR_N = 14
COMM = 0.36

files = sorted(os.listdir(os.path.join(repo, 'hist')))
ideas = []
skipped = {'no_levels': 0, 'stop_too_wide': 0, 'no_atr': 0}

for fn in files:
    if not fn.endswith('.json') or fn == 'index.json':
        continue
    try:
        d = json.load(open(os.path.join(repo, 'hist', fn), encoding='utf-8'))
    except Exception:
        continue
    bars = d.get('s') or d.get('sessions') or d.get('bars') or []
    if len(bars) < LOOKBACK + ATR_N + 2:
        continue
    sym = d.get('symbol') or fn[:-5]
    bars = bars[-WINDOW - LOOKBACK - ATR_N:]
    n = len(bars)
    start = n - WINDOW
    for i in range(max(start, LOOKBACK), n):
        b = bars[i]
        try:
            entry = float(b['close'])
        except Exception:
            continue
        if entry <= 0:
            continue
        seg = bars[i - ATR_N:i]
        try:
            atr = sum(float(x['high']) - float(x['low']) for x in seg) / len(seg)
        except Exception:
            skipped['no_atr'] += 1
            continue
        if atr <= 0:
            skipped['no_atr'] += 1
            continue
        win = bars[i - LOOKBACK:i]
        sup = None
        res = None
        for j in range(PIVOT_SPAN, len(win) - PIVOT_SPAN):
            lo, hi = float(win[j]['low']), float(win[j]['high'])
            is_lo = all(lo <= float(win[k]['low']) for k in range(j - PIVOT_SPAN, j + PIVOT_SPAN + 1) if k != j)
            is_hi = all(hi >= float(win[k]['high']) for k in range(j - PIVOT_SPAN, j + PIVOT_SPAN + 1) if k != j)
            if is_lo and lo < entry and (sup is None or lo > sup):
                sup = lo
            if is_hi and hi > entry and (res is None or hi < res):
                res = hi
        if sup is None or res is None:
            skipped['no_levels'] += 1
            continue
        stop = sup - atr
        if stop >= entry or (entry - stop) > 1.5 * atr:
            skipped['stop_too_wide'] += 1
            continue
        ideas.append({'sym': sym, 'date': b['date'], 'idx': i, 'bars': bars, 'entry': entry,
                      'stop': stop, 'target': res, 'atr': atr})

for it in ideas:
    bars = it['bars']
    # single target
    it['one'] = None
    for k in range(it['idx'] + 1, len(bars)):
        lo, hi = float(bars[k]['low']), float(bars[k]['high'])
        if lo <= it['stop']:
            it['one'] = (it['stop'] / it['entry'] - 1) * 100 - COMM
            it['one_r'] = -1.0
            break
        if hi >= it['target']:
            it['one'] = (it['target'] / it['entry'] - 1) * 100 - COMM
            it['one_r'] = (it['target'] - it['entry']) / (it['entry'] - it['stop'])
            break
    # two stage
    trail = it['stop']
    half = False
    got = 0.0
    left = 1.0
    for k in range(it['idx'] + 1, len(bars)):
        lo, hi, close = float(bars[k]['low']), float(bars[k]['high']), float(bars[k]['close'])
        if lo <= trail:
            got += left * (trail / it['entry'] - 1) * 100
            left = 0.0
            break
        if not half and hi >= it['target']:
            got += 0.5 * (it['target'] / it['entry'] - 1) * 100
            left = 0.5
            half = True
            trail = max(trail, it['entry'])
        if half:
            trail = max(trail, close - it['atr'])
    if left > 0:
        got += left * (float(bars[-1]['close']) / it['entry'] - 1) * 100
    it['two'] = got - COMM
    it['two_r'] = got / 100.0 * (it['entry'] / (it['entry'] - it['stop']))


def block(sel, label):
    one = [x for x in sel if x['one'] is not None]
    two = [x for x in sel if x['two'] is not None]
    def agg(vals, rs):
        if not vals:
            return None
        wins = [v for v in vals if v > 0]
        return {'n': len(vals), 'win': round(100 * len(wins) / len(vals), 1),
                'avgR': round(sum(rs) / len(rs), 2), 'avg_net': round(sum(vals) / len(vals), 2)}
    return {'period': label, 'ideas': len(sel), 'closed_one': len(one),
            'one_target': agg([x['one'] for x in one], [x['one_r'] for x in one]),
            'two_stage': agg([x['two'] for x in two], [x['two_r'] for x in two])}


dates = sorted({x['date'] for x in ideas})
half = len(dates) // 2
mid = dates[half] if dates else ''
res = {
    'window': WINDOW, 'dates': len(dates), 'ideas': len(ideas), 'skipped': skipped,
    'all': block(ideas, 'all %d sessions' % WINDOW),
    'first_half': block([x for x in ideas if x['date'] < mid], 'first %d sessions' % half),
    'second_half': block([x for x in ideas if x['date'] >= mid], 'second %d sessions' % (len(dates) - half)),
    'note': 'no turnover in hist/, so the liquidity filter is not measured here; '
            'commission 0.18% per side; stop before target inside a session',
}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
