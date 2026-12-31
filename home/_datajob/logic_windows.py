"""الأربع منطقات على نافذة زمنية محددة + خط أساس عشوائي في نفس النافذة.
الاستخدام: python3 logic_windows.py <repo> <start-date> <end-date> <out.json>"""
import json, os, sys, statistics as st
repo = sys.argv[1]
start, end = sys.argv[2], sys.argv[3]
out = sys.argv[4]
ATR_N = 14
series = {}
for fn in sorted(os.listdir(repo + '/hist')):
    if not fn.endswith('.json') or fn == 'index.json':
        continue
    d = json.load(open(repo + '/hist/' + fn, encoding='utf-8'))
    b = d.get('sessions') or []
    if len(b) >= 130:
        series[d.get('symbol') or fn[:-5]] = b

def atr_at(b, i):
    seg = b[i - ATR_N:i]
    if len(seg) != ATR_N:
        return None
    return sum(float(x['high']) - float(x['low']) for x in seg) / ATR_N

def sim(b, i, e, stop, tgt):
    risk = e - stop
    if risk <= 0:
        return None
    for j in range(i + 1, len(b)):
        if float(b[j]['low']) <= stop:
            return (stop - e) / e * 100, (stop - e) / risk
        if float(b[j]['high']) >= tgt:
            return (tgt - e) / e * 100, (tgt - e) / risk
    last = float(b[-1]['close'])
    return (last - e) / e * 100, (last - e) / risk

def run(select, label, res):
    rows, stops = [], []
    for sym, b in series.items():
        for i in range(ATR_N + 25, len(b)):
            if not (start <= b[i]['date'] <= end):
                continue
            e = float(b[i]['close'])
            atr = atr_at(b, i)
            if not atr or e <= 0:
                continue
            stop = select(sym, b, i, e, atr, series)
            if stop is None or stop >= e:
                continue
            stop = max(stop, e - 1.5 * atr, e * 0.92)
            risk = e - stop
            if risk <= 0:
                continue
            tgt = e + 2 * risk
            hi = [float(x['high']) for x in b[:i]]
            if e < max(hi[-20:]) < tgt:
                continue
            r = sim(b, i, e, stop, tgt)
            if r:
                rows.append(r)
                stops.append(risk / e * 100)
    if not rows:
        res[label] = None
        return
    half = len(rows) // 2
    def m(r):
        return dict(n=len(r), win=round(100 * sum(1 for x in r if x[1] > 0) / len(r), 1),
                    avgR=round(sum(x[1] for x in r) / len(r), 2),
                    net=round(sum(x[0] for x in r) / len(r), 2))
    res[label] = dict(all=m(rows), h1=m(rows[:half]), h2=m(rows[half:]),
                      stop_median=round(st.median(stops), 2))

def mom(sym, b, i, e, atr, series):
    cl = [float(x['close']) for x in b[:i]]
    hi = [float(x['high']) for x in b[:i]]
    lo = [float(x['low']) for x in b[:i]]
    if e > sum(cl[-50:]) / 50 and e > cl[-20] and e > max(hi[-20:]):
        return min(lo[-10:]) - atr
    return None

def bounce(sym, b, i, e, atr, series):
    cl = [float(x['close']) for x in b[:i]]
    lo = [float(x['low']) for x in b[:i]]
    ma20 = sum(cl[-20:]) / 20
    if (cl[-1] < cl[-2] < cl[-3] < cl[-4] or e < ma20 - 2 * atr) and e > cl[-1]:
        return min(lo[-5:]) - atr
    return None

def rs(sym, b, i, e, atr, series):
    hi = [float(x['high']) for x in b[:i]]
    lo = [float(x['low']) for x in b[:i]]
    if e <= max(hi[-20:]):
        return None
    r20 = {}
    for s, bb in series.items():
        if i >= len(bb):
            continue
        r20[s] = float(bb[i]['close']) / float(bb[i - 20]['close']) - 1
    if sym not in r20:
        return None
    cut = sorted(r20.values())[int(len(r20) * 0.8)]
    if r20[sym] >= cut:
        return min(lo[-10:]) - atr
    return None

def retest(sym, b, i, e, atr, series):
    lo = [float(x['low']) for x in b[:i]]
    cl = [float(x['close']) for x in b[:i]]
    L = min(lo[-20:])
    if cl[-1] <= L * 1.01:
        return None
    if not (float(b[i]['low']) <= L * 1.005 and e >= L * 1.005):
        return None
    return L - 1.5 * atr

def baseline(sym, b, i, e, atr, series):
    return e - 1.5 * atr

res = {}
for fn, lab in ((baseline, 'baseline'), (mom, '1 momentum 2R'), (bounce, '2 bounce 2R'), (rs, '3 rel-strength 2R'), (retest, '4 retest 2R')):
    run(fn, lab, res)
    print(lab, res[lab])
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
