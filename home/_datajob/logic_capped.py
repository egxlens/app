"""نفس منطقات الاختيار التلاتة بس بوقف مسقوف عند 1.5 ATR — عشان الاختبار يقيس الفكرة مش حجم الوقف."""
import json, os, sys
repo = sys.argv[1] if len(sys.argv) > 1 else '/downloads/rc2'
out = sys.argv[2] if len(sys.argv) > 2 else '/tmp/logic_capped.json'
WINDOW, ATR_N = 90, 14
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
    atr = atr_at(b, i)
    if not atr or stop >= e:
        return None
    cap = e - 1.5 * atr
    if stop < cap:
        stop = cap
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

res = {}
for name in ('mom2', 'bounce', 'rs'):
    rows = []
    for sym, b in series.items():
        n = len(b)
        for i in range(max(n - WINDOW, 130), n):
            e = float(b[i]['close'])
            atr = atr_at(b, i)
            if not atr or e <= 0:
                continue
            cl = [float(x['close']) for x in b[:i]]
            hi = [float(x['high']) for x in b[:i]]
            lo = [float(x['low']) for x in b[:i]]
            ma50 = sum(cl[-50:]) / 50
            ma20 = sum(cl[-20:]) / 20
            stop = None
            if name == 'mom2' and e > ma50 and e > cl[-20] and e > max(hi[-20:]):
                stop = min(lo[-10:]) - atr
            elif name == 'bounce' and (cl[-1] < cl[-2] < cl[-3] < cl[-4] or e < ma20 - 2 * atr) and e > cl[-1]:
                stop = min(lo[-5:]) - atr
            elif name == 'rs':
                r20 = {s: (float(bb[-1]['close']) / float(bb[-21]['close']) - 1) for s, bb in series.items() if len(bb) > 21}
                if r20.get(sym) is None:
                    continue
                cut = sorted(r20.values())[int(len(r20) * 0.8)]
                if r20[sym] >= cut and e > max(hi[-20:]):
                    stop = min(lo[-10:]) - atr
            if stop is None:
                continue
            r = sim(b, i, e, stop, e + 2 * (e - stop))
            if r:
                rows.append(r)
    if not rows:
        continue
    half = len(rows) // 2
    def m(r):
        return dict(n=len(r), win=round(100 * sum(1 for x in r if x[1] > 0) / len(r), 1),
                    avgR=round(sum(x[1] for x in r) / len(r), 2),
                    net=round(sum(x[0] for x in r) / len(r), 2))
    res[name] = dict(all=m(rows), h1=m(rows[:half]), h2=m(rows[half:]))
    print(name, res[name])
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
