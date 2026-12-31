#!/usr/bin/env python3
"""Does any selection logic work on the EGX? Three rules, same 90 sessions.

1. Momentum: close above its 50-session average, the last 20 sessions positive, and the
   entry at the close that breaks the 20-session high. Stop under the lowest low of the
   last 10 sessions minus 1 ATR. Targets 2R and 3R.
2. Oversold bounce: three down closes in a row, or the close more than 2 ATR under the
   20-session average; entry at the first green close. Stop under the lowest low of the
   last 5 sessions minus 1 ATR. Target 1.5R.
3. Relative strength + breakout: the top 20% of 60-session relative strength on that
   date, entry on a 20-session high break, target 2R. hist/ carries no turnover, so the
   liquidity leg of the parent's rule 3 is NOT measured - it says so instead of guessing.

Pessimistic reading (stop before target inside a session), 0.18% commission per side.

usage: logic_study.py <repo> [out.json]
"""
import json
import os
import sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else ''
WINDOW, ATR_N = 90, 14
COMM = 0.36

series = {}
for fn in sorted(os.listdir(os.path.join(repo, 'hist'))):
    if not fn.endswith('.json') or fn == 'index.json':
        continue
    try:
        d = json.load(open(os.path.join(repo, 'hist', fn), encoding='utf-8'))
    except Exception:
        continue
    bars = d.get('sessions') or []
    if len(bars) < 130:
        continue
    series[d.get('symbol') or fn[:-5]] = bars


def atr_at(bars, i):
    seg = bars[i - ATR_N:i]
    if len(seg) < ATR_N:
        return None
    try:
        v = sum(float(x['high']) - float(x['low']) for x in seg) / len(seg)
    except Exception:
        return None
    return v if v > 0 else None


def walk(bars, i, entry, stop, target):
    risk = entry - stop
    if risk <= 0:
        return None
    for k in range(i + 1, len(bars)):
        lo, hi = float(bars[k]['low']), float(bars[k]['high'])
        if lo <= stop:
            return ((stop / entry - 1) * 100 - COMM, -1.0)
        if hi >= target:
            return ((target / entry - 1) * 100 - COMM, (target - entry) / risk)
    return None


trades = {'mom2': [], 'mom3': [], 'bounce': [], 'rs': []}
rs_rows = []

for sym, bars in series.items():
    n = len(bars)
    start = max(n - WINDOW, 130)
    for i in range(start, n):
        e = float(bars[i]['close'])
        atr = atr_at(bars, i)
        if atr is None or e <= 0:
            continue
        closes = [float(x['close']) for x in bars[:i]]
        highs = [float(x['high']) for x in bars[:i]]
        lows = [float(x['low']) for x in bars[:i]]
        ma50 = sum(closes[-50:]) / 50
        ma20 = sum(closes[-20:]) / 20
        date = bars[i]['date']

        # 1 momentum
        if e > ma50 and e > closes[-20] and e > max(highs[-20:]):
            stop = min(lows[-10:]) - atr
            if stop < e:
                risk = e - stop
                for key, mult in (('mom2', 2.0), ('mom3', 3.0)):
                    r = walk(bars, i, e, stop, e + mult * risk)
                    if r:
                        trades[key].append({'date': date, 'net': r[0], 'R': r[1]})

        # 2 oversold bounce
        down3 = closes[-1] < closes[-2] < closes[-3] < closes[-4]
        deep = e < ma20 - 2 * atr
        green = e > closes[-1]
        if (down3 or deep) and green:
            stop = min(lows[-5:]) - atr
            if stop < e:
                r = walk(bars, i, e, stop, e + 1.5 * (e - stop))
                if r:
                    trades['bounce'].append({'date': date, 'net': r[0], 'R': r[1]})

        # 3 relative strength, collected first
        if i >= 60 and closes[-60] > 0:
            rs_rows.append({'date': date, 'sym': sym, 'rs': e / closes[-60] - 1, 'i': i,
                            'breakout': e > max(highs[-20:])})

by_date = {}
for r in rs_rows:
    by_date.setdefault(r['date'], []).append(r)
for date, rows in by_date.items():
    rows.sort(key=lambda x: -x['rs'])
    keep = max(1, int(len(rows) * 0.2))
    for r in rows[:keep]:
        if not r['breakout']:
            continue
        bars = series[r['sym']]
        i = r['i']
        e = float(bars[i]['close'])
        atr = atr_at(bars, i)
        if atr is None:
            continue
        stop = min(float(x['low']) for x in bars[i - 10:i]) - atr
        if stop >= e:
            continue
        out = walk(bars, i, e, stop, e + 2 * (e - stop))
        if out:
            trades['rs'].append({'date': date, 'net': out[0], 'R': out[1]})


def summarise(sel, label):
    if not sel:
        return {'logic': label, 'trades': 0}
    nets = [x['net'] for x in sel]
    wins = [x for x in nets if x > 0]
    dates = sorted({x['date'] for x in sel})
    return {'logic': label, 'trades': len(sel), 'per_session': round(len(sel) / max(1, len(dates)), 2),
            'win': round(100 * len(wins) / len(nets), 1),
            'avgR': round(sum(x['R'] for x in sel) / len(sel), 2),
            'avg_net': round(sum(nets) / len(nets), 2),
            'small_sample': len(sel) < 30}


def halves(sel, label):
    dates = sorted({x['date'] for x in sel})
    if not dates:
        return []
    mid = dates[len(dates) // 2]
    return [summarise([x for x in sel if x['date'] < mid], label + ' - first half'),
            summarise([x for x in sel if x['date'] >= mid], label + ' - second half')]


table = [summarise(trades['mom2'], '1 momentum, target 2R'),
         summarise(trades['mom3'], '1 momentum, target 3R'),
         summarise(trades['bounce'], '2 oversold bounce, target 1.5R'),
         summarise(trades['rs'], '3 top-20% relative strength + 20-session break, target 2R (no turnover in the data)')]
table += halves(trades['mom2'], '1 momentum 2R')
table += halves(trades['bounce'], '2 bounce')
table += halves(trades['rs'], '3 relative strength')

res = {'window': WINDOW, 'symbols': len(series), 'table': table,
       'note': 'stop before target inside a session; 0.18% per side; '
               'rule 3 without its turnover leg because hist/ has no volume'}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
for t in table:
    print(t)
