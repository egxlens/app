import json
import math
import os
import subprocess

ix = json.load(open('history/sessions/index.json', encoding='utf-8'))
day = [s for s in ix['sessions'] if s['date'] == '2026-12-27'][0]
ideas = day['ideas']
bars = (json.load(open('bars.json', encoding='utf-8')) or {}).get('bars') or {}
snap = json.load(open('snap.json', encoding='utf-8'))
px = snap['EGX_SNAPSHOT_PRICES']
FEE = 0.0018
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def ar(v):
    return str(v).translate(AR)


def name(s):
    n = (px.get(s) or {}).get('nameA') or s
    return n


rows = []
for it in ideas:
    s = it['sym']
    e = it.get('entry')
    seq = [b for b in (bars.get(s) or []) if 20261227 < int(b[0]) <= 20261229]
    hi = max((float(b[2]) for b in seq), default=None)
    hid = [int(b[0]) for b in seq if hi is not None and float(b[2]) == hi]
    rows.append({'sym': s, 'name': name(s), 'entry': e, 'stop': it.get('stop'), 't1': it.get('t1'),
                 'hi': hi, 'hi_day': hid[0] if hid else None, 'rr': it.get('rr') or 0,
                 'filled': bool(hi and e and hi >= e)})
rows.sort(key=lambda r: -r['rr'])


def simulate(capital, frac):
    cash = capital
    cap = capital * frac
    out = []
    for r in rows:
        if not r['filled']:
            continue
        e = r['entry']
        alloc = min(cap, cash)
        qty = int(math.floor(alloc / e)) if e else 0
        while qty > 0 and qty * e * (1 + FEE) > cash:
            qty -= 1
        if qty <= 0:
            continue
        cost = qty * e
        fee_in = cost * FEE
        proceeds = qty * r['hi']
        fee_out = proceeds * FEE
        profit = proceeds - fee_out - cost - fee_in
        cash -= cost + fee_in
        out.append(dict(r, qty=qty, cost=cost, fee_in=fee_in, proceeds=proceeds, fee_out=fee_out,
                        profit=profit, pct=(r['hi'] / e - 1) * 100))
    return out, sum(x['cost'] + x['fee_in'] for x in out), cash, sum(x['profit'] for x in out)


def fmt(v, d=2):
    return ('%.*f' % (d, v)).rstrip('0').rstrip('.') if d else str(int(round(v)))


def money(v):
    return '{:,.0f}'.format(round(v))


def page(capital):
    out, invested, idle, profit = simulate(capital, 0.10)
    out2, inv2, idle2, profit2 = simulate(capital, 0.20)
    trs = []
    out = sorted(out, key=lambda x: -x['profit'])
    for x in out:
        trs.append('<div class="row"><div class="nm"><b>%s</b><i>%s</i></div>'
                   '<div class="v">%s</div><div class="v">%s</div><div class="v">%s</div>'
                   '<div class="p">%s</div><div class="p %s" dir="ltr">%s</div></div>'
                   % (x['name'][:26], x['sym'], ar(x['qty']), fmt(x['entry'], 3), fmt(x['hi'], 3),
                      money(x['cost']), 'up' if x['profit'] > 0 else 'dn',
                      ('%+.0f' % x['profit']).replace('-', '\u2212')))
    missing = [r['sym'] for r in rows if not r['filled']]
    return """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@page{margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{background:radial-gradient(900px 620px at 82% -8%,#3a1780 0,#150a2c 52%,#0c0619 100%);
 color:#f4f0fa;font-family:"Noto Kufi Arabic",sans-serif}
.wrap{padding:32px 34px 0;height:100%;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:14px}
.brand img{width:58px;height:58px;border-radius:16px;box-shadow:0 0 0 2px rgba(255,224,58,.3)}
.brand .t{font-size:34px;font-weight:900;background:linear-gradient(180deg,#fff4b8,#e3b95b 58%,#b8862a);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.brand .d{font-size:16px;color:#bdaed8;font-weight:600;margin-top:2px}
.kpi{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin:18px 0 14px}
.kpi div{background:rgba(180,150,255,.1);border-radius:14px;padding:11px 6px;text-align:center}
.kpi span{display:block;color:#9d8fc0;font-size:12px}
.kpi b{display:block;font-size:20px;font-weight:900;margin-top:3px;font-variant-numeric:tabular-nums}
.head{display:grid;grid-template-columns:1fr 90px 100px 100px 110px 110px;gap:8px;padding:0 12px 7px;
 color:#9d8fc0;font-size:15px;font-weight:700;border-bottom:1px solid rgba(180,150,255,.22)}
.head div:not(:first-child){text-align:center}
.list{display:flex;flex-direction:column;gap:9px;margin-top:12px}
.row{display:grid;grid-template-columns:1fr 90px 100px 100px 110px 110px;gap:8px;align-items:center;
 background:linear-gradient(180deg,rgba(46,28,92,.92),rgba(31,18,64,.92));
 border:1px solid rgba(180,150,255,.18);border-radius:16px;padding:16px 14px}
.row>div{min-width:0}
.row .nm b{display:block;font-size:18px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .nm i{display:block;font-style:normal;color:#9d8fc0;font-size:12px;font-weight:700}
.row .v{text-align:center;font-size:17px;font-weight:800;font-variant-numeric:tabular-nums}
.row .p{text-align:center;font-size:17px;font-weight:900;font-variant-numeric:tabular-nums}
.up{color:#3ddc84}.dn{color:#ff7a9a}
.note{margin-top:auto;padding:10px 4px 14px;font-size:13px;color:#bdaed8;line-height:1.9}
.note b{color:#e3b95b}
.disc{margin-top:6px;font-size:12.5px;color:#ffb37a;font-weight:800;text-align:center;
 border:1px solid rgba(255,179,122,.4);background:rgba(255,179,122,.07);border-radius:12px;padding:8px}
</style></head><body><div class="wrap">
<div class="brand"><img src="file://__ICON__"><div><div class="t">محاكاة القناص</div>
<div class="d">أسهم الأحد ٢٧ ديسمبر · دخل عند سعر الخطة وخرج على أعلى سعر خلال ٢٨–٢٩ ديسمبر</div></div></div>
<div class="kpi">
  <div><span>رأس المال</span><b>__CAP__ ج</b></div>
  <div><span>أسهم ممولة</span><b>__N__</b></div>
  <div><span>المستثمر</span><b>__INV__ ج</b></div>
  <div><span>صافي الربح</span><b class="up">__PROF__ ج</b></div>
</div>
<div class="head"><div>السهم</div><div>الكمية</div><div>الدخول</div><div>الخروج</div><div>التكلفة</div><div>الربح</div></div>
<div class="list">__ROWS__</div>
<div class="note">
  <b>العائد على رأس المال:</b> __RET__% · <b>كاش مش متشغل:</b> __IDLE__ ج ·
  <b>المصاريف:</b> ٠٫١٨٪ في الجهتين (__FEES__ ج) ·
  <b>بحد ٢٠٪ للسهم:</b> صافي __PROF2__ ج (__RET2__%) على __N2__ سهم
  __MISS__
</div>
<div class="disc">محاكاة على بيانات حقيقية — مش نتيجة فعلية ومش توصية</div>
</div></body></html>""".replace('__ICON__', os.path.abspath('icon-192.png')) \
        .replace('__CAP__', money(capital)).replace('__N__', ar(len(out))) \
        .replace('__INV__', money(invested)).replace('__PROF__', money(profit)) \
        .replace('__RET__', '%.2f' % (profit / capital * 100)).replace('__IDLE__', money(idle)) \
        .replace('__FEES__', money(sum(x['fee_in'] + x['fee_out'] for x in out))) \
        .replace('__PROF2__', money(profit2)).replace('__RET2__', '%.2f' % (profit2 / capital * 100)) \
        .replace('__N2__', ar(len(out2))) \
        .replace('__MISS__', ('· <b>ما وصلش سعر الدخول:</b> ' + ' '.join(missing)) if missing else '') \
        .replace('__ROWS__', ''.join(trs))


os.makedirs('share', exist_ok=True)
for capital in (10000, 20000):
    p = 'share/_sim_%d.html' % capital
    open(p, 'w', encoding='utf-8').write(page(capital))
    png = 'share/sim-%dk.png' % (capital // 1000)
    subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                    '--force-device-scale-factor=1', '--window-size=1080,1350',
                    '--screenshot=' + os.path.abspath(png), 'file://' + os.path.abspath(p)],
                   capture_output=True, text=True, timeout=120)
    print('wrote', png, os.path.getsize(png) if os.path.exists(png) else 'MISSING')

out, invested, idle, profit = simulate(10000, 0.10)
print('10k 10%:', len(out), 'invested %.0f' % invested, 'profit %.2f' % profit, 'ret %.2f%%' % (profit / 100))
out, invested, idle, profit = simulate(20000, 0.10)
print('20k 10%:', len(out), 'invested %.0f' % invested, 'profit %.2f' % profit, 'ret %.2f%%' % (profit / 200))
