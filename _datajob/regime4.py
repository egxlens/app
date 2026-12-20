"""أربع حالات للسوق: المؤشر مقابل متوسطيه ٥٠ و٢٠ — على الدخول العشوائي ومنطق الارتداد من التشبع."""
import json, os, sys, statistics as st
repo = sys.argv[1] if len(sys.argv) > 1 else '/downloads/rc2'
out_path = sys.argv[2] if len(sys.argv) > 2 else '/tmp/regime4.json'
ATR_N = 14
series = {}
for fn in sorted(os.listdir(repo + '/hist')):
    if not fn.endswith('.json') or fn == 'index.json':
        continue
    d = json.load(open(repo + '/hist/' + fn, encoding='utf-8'))
    b = d.get('sessions') or []
    if len(b) >= 300:
        series[d.get('symbol') or fn[:-5]] = b
dates = [x['date'] for x in list(series.values())[0]]
idx = {d: i for i, d in enumerate(dates)}
maps = {s: {x['date']: float(x['close']) for x in b} for s, b in series.items()}
eq = []
for d in dates:
    vals = [m[d] / m[dates[0]] for m in maps.values() if d in m and m.get(dates[0])]
    eq.append(sum(vals) / len(vals) if vals else None)

def ma(n):
    out = [None] * len(eq)
    for i in range(n - 1, len(eq)):
        seg = [x for x in eq[i - n + 1:i + 1] if x]
        if len(seg) == n:
            out[i] = sum(seg) / n
    return out

M50, M20 = ma(50), ma(20)

def atr_at(b, i):
    seg = b[i - ATR_N:i]
    return sum(float(x['high']) - float(x['low']) for x in seg) / ATR_N if len(seg) == ATR_N else None

def sim(b, i, e, stop, tgt):
    risk = e - stop
    for j in range(i + 1, len(b)):
        if float(b[j]['low']) <= stop:
            return (stop - e) / e * 100, (stop - e) / risk
        if float(b[j]['high']) >= tgt:
            return (tgt - e) / e * 100, (tgt - e) / risk
    last = float(b[-1]['close'])
    return (last - e) / e * 100, (last - e) / risk

def stats(rows):
    if not rows:
        return None
    half = len(rows) // 2
    def m(r):
        return dict(n=len(r), win=round(100 * sum(1 for x in r if x[1] > 0) / len(r), 1),
                    avgR=round(sum(x[1] for x in r) / len(r), 2),
                    net=round(sum(x[0] for x in r) / len(r), 2))
    return dict(all=m(rows), h1=m(rows[:half]), h2=m(rows[half:]))

buckets = {}
for tag in ('A', 'B', 'C', 'D'):
    buckets[tag + '_base'] = []
    buckets[tag + '_bounce'] = []
for sym, b in series.items():
    for i in range(ATR_N + 25, len(b)):
        d = b[i]['date']
        k = idx.get(d)
        if k is None or M50[k] is None or M20[k] is None or eq[k] is None:
            continue
        up50 = eq[k] > M50[k]
        up20 = eq[k] > M20[k]
        tag = ('A' if up20 else 'B') if up50 else ('C' if up20 else 'D')
        e = float(b[i]['close'])
        atr = atr_at(b, i)
        if not atr or e <= 0:
            continue
        stop = max(e - 1.5 * atr, e * 0.92)
        if stop < e:
            r = sim(b, i, e, stop, e + 2 * (e - stop))
            if r:
                buckets[tag + '_base'].append(r)
        cl = [float(x['close']) for x in b[:i]]
        lo = [float(x['low']) for x in b[:i]]
        ma20s = sum(cl[-20:]) / 20
        if (cl[-1] < cl[-2] < cl[-3] < cl[-4] or e < ma20s - 2 * atr) and e > cl[-1]:
            stop2 = max(min(lo[-5:]) - atr, e - 1.5 * atr, e * 0.92)
            if stop2 < e:
                r = sim(b, i, e, stop2, e + 2 * (e - stop2))
                if r:
                    buckets[tag + '_bounce'].append(r)
res = {k: stats(v) for k, v in buckets.items()}
for k in sorted(res):
    print(k, res[k])
json.dump(res, open(out_path, 'w'), ensure_ascii=False, indent=1)
