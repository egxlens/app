"""اختبار إعادة اختبار المستوى: المستوى = أدنى قاع آخر 20 جلسة (دعم).
الدخول: السعر يلمس المستوى (±0.5%) ويقفل فوقه، وشرط إنه كان فوقه بـ1% على الأقل الجلسة اللي قبلها.
الوقف: تحت المستوى بـ1.5 ATR، وبحد أقصى 8% من سعر الدخول. الهدف 2R، ومرفوض لو فيه مقاومة (أعلى قمة آخر 20 جلسة) قبل الهدف.
لو السعر قفل تحت المستوى قبل اللمسة → مفيش صفقة (المستوى اتكسر)."""
import json, os, sys, statistics as st
repo = sys.argv[1] if len(sys.argv) > 1 else '/downloads/rc2'
out = sys.argv[2] if len(sys.argv) > 2 else '/tmp/retest.json'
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

rows, stops, n_res_rej, n_touch = [], [], 0, 0
for sym, b in series.items():
    n = len(b)
    for i in range(max(n - WINDOW, 130), n):
        e = float(b[i]['close'])
        atr = atr_at(b, i)
        if not atr or e <= 0:
            continue
        lo = [float(x['low']) for x in b[:i]]
        hi = [float(x['high']) for x in b[:i]]
        cl = [float(x['close']) for x in b[:i]]
        L = min(lo[-20:])                      # الدعم
        if cl[-1] <= L * 1.01:                  # لازم يكون بعيد عن المستوى قبل اللمسة
            continue
        if not (float(b[i]['low']) <= L * 1.005 and e >= L * 1.005):   # لمس + قفل فوقه
            continue
        n_touch += 1
        stop = max(L - 1.5 * atr, e * 0.92)     # سقف 8% و1.5 ATR
        risk = e - stop
        if risk <= 0:
            continue
        tgt = e + 2 * risk
        res_h = max(hi[-20:])
        if e < res_h < tgt:
            n_res_rej += 1
            continue
        r = sim(b, i, e, stop, tgt)
        if r:
            rows.append(r)
            stops.append(risk / e * 100)

half = len(rows) // 2
def m(r):
    return dict(n=len(r), win=round(100 * sum(1 for x in r if x[1] > 0) / len(r), 1),
                avgR=round(sum(x[1] for x in r) / len(r), 2),
                net=round(sum(x[0] for x in r) / len(r), 2))
res = dict(name='retest', all=m(rows), h1=m(rows[:half]), h2=m(rows[half:]),
           stop_mean=round(sum(stops) / len(stops), 2), stop_median=round(st.median(stops), 2),
           touches=n_touch, rejected_resistance=n_res_rej)
print(res)
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
