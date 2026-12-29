import json
import math
import os
import subprocess

snap = json.load(open('snap.json', encoding='utf-8'))
st = snap['STATES']['s']
bars = (json.load(open('bars.json', encoding='utf-8')) or {}).get('bars') or {}
px = snap['EGX_SNAPSHOT_PRICES']
FEE = 0.0018
CAPITAL = 20000
AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def ar(v):
    return str(v)


def money(v):
    return '{:,.0f}'.format(round(v))


def fmt(v, d=3):
    return ('%.*f' % (d, v)).rstrip('0').rstrip('.')


rows = []
for sym, v in st.items():
    seq = {int(b[0]): b for b in (bars.get(sym) or [])}
    b = seq.get(20261229)
    hi = float(b[2]) if b else None
    close = float(b[4]) if b else None
    e = v.get('entry')
    rows.append({'sym': sym, 'name': (px.get(sym) or {}).get('nameA') or sym, 'e': e,
                 'hi': hi, 'close': close, 'rr': v.get('rr') or 0,
                 'filled': bool(hi and e and hi >= e),
                 'pct': ((hi / e - 1) * 100) if (hi and e and hi >= e) else None})
rows.sort(key=lambda r: -r['rr'])
filled = [r for r in rows if r['filled']]
top = filled[:5]
cash = CAPITAL
cap = CAPITAL * 0.20
out = []
for r in top:
    qty = int(math.floor(min(cap, cash) / r['e']))
    while qty > 0 and qty * r['e'] * (1 + FEE) > cash:
        qty -= 1
    cost = qty * r['e']
    fi = cost * FEE
    pr = qty * r['hi']
    fo = pr * FEE
    cash -= cost + fi
    out.append(dict(r, qty=qty, cost=cost, fee_in=fi, proceeds=pr, fee_out=fo,
                    profit=pr - fo - cost - fi))
out.sort(key=lambda x: -x['profit'])
# نفس الصفقات لو خرجت على إغلاق الجلسة بدل أعلى سعر
close_profit = 0.0
for x in out:
    pr = x['qty'] * x['close']
    close_profit += pr - pr * FEE - x['cost'] - x['fee_in']
inv = sum(x['cost'] + x['fee_in'] for x in out)
prof = sum(x['profit'] for x in out)
fees = sum(x['fee_in'] + x['fee_out'] for x in out)
missing = [r['sym'] for r in rows if not r['filled']]

miss_rows = []
for r in rows:
    if not r['filled']:
        miss_rows.append('%s <i>%s</i> (أعلى %s)' % (r['sym'], fmt(r['e']), fmt(r['hi']) if r['hi'] else '—'))
trs = []
for x in out:
    trs.append('<div class="row"><div class="nm"><b>%s</b><i>%s</i></div>'
               '<div class="v">%s</div><div class="v">%s</div><div class="v">%s</div>'
               '<div class="p" dir="ltr">%s</div><div class="p %s" dir="ltr">%s</div></div>'
               % (x['name'][:26], x['sym'], ar(x['qty']), fmt(x['e']), fmt(x['hi']),
                  '%+.2f%%' % x['pct'], 'up' if x['profit'] > 0 else 'dn',
                  ('+%s' % money(x['profit']))))

html = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@page{margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{background:radial-gradient(900px 620px at 82% -8%,#3a1780 0,#150a2c 52%,#0c0619 100%);
 color:#f4f0fa;font-family:"Noto Kufi Arabic",sans-serif;display:flex;flex-direction:column;padding:34px}
.brand{display:flex;align-items:center;gap:14px}
.brand img{width:58px;height:58px;border-radius:16px;box-shadow:0 0 0 2px rgba(255,224,58,.3)}
.brand .t{font-size:34px;font-weight:900;background:linear-gradient(180deg,#fff4b8,#e3b95b 58%,#b8862a);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.brand .d{font-size:16px;color:#bdaed8;font-weight:600;margin-top:2px}
.kpi{display:grid;grid-template-columns:repeat(4,1fr);gap:9px;margin:20px 0 14px}
.kpi div{background:rgba(180,150,255,.1);border-radius:14px;padding:12px 6px;text-align:center}
.kpi span{display:block;color:#9d8fc0;font-size:12.5px}
.kpi b{display:block;font-size:21px;font-weight:900;margin-top:3px;font-variant-numeric:tabular-nums}
.head{display:grid;grid-template-columns:1fr 90px 100px 100px 110px 110px;gap:8px;padding:0 12px 8px;
 color:#9d8fc0;font-size:15px;font-weight:700;border-bottom:1px solid rgba(180,150,255,.22)}
.head div:not(:first-child){text-align:center}
.list{display:flex;flex-direction:column;gap:12px;margin-top:14px}
.row{display:grid;grid-template-columns:1fr 90px 100px 100px 110px 110px;gap:8px;align-items:center;
 background:linear-gradient(180deg,rgba(46,28,92,.92),rgba(31,18,64,.92));
 border:1px solid rgba(180,150,255,.18);border-radius:18px;padding:26px 16px}
.row>div{min-width:0}
.row .nm b{display:block;font-size:20px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .nm i{display:block;font-style:normal;color:#9d8fc0;font-size:12.5px;font-weight:700}
.row .v{text-align:center;font-size:19px;font-weight:800;font-variant-numeric:tabular-nums}
.row .p{text-align:center;font-size:19px;font-weight:900;font-variant-numeric:tabular-nums}
.up{color:#3ddc84}.dn{color:#ff7a9a}
.note{margin-top:auto;font-size:13px;color:#bdaed8;line-height:1.9}
.note b{color:#e3b95b}
.alt{margin-top:16px;background:rgba(227,185,91,.08);border:1px solid rgba(227,185,91,.35);border-radius:14px;padding:12px 14px;font-size:13.5px;color:#e7d7b6}
.alt b{color:#e3b95b}
.alt i{font-style:normal;color:#3ddc84;font-weight:900}
.miss{margin-top:16px;background:rgba(180,150,255,.07);border:1px solid rgba(180,150,255,.2);border-radius:14px;padding:12px 14px;font-size:13px;color:#bdaed8;line-height:2}
.miss b{color:#e3b95b}
.miss i{font-style:normal;color:#f4f0fa;font-weight:800}
.disc{margin-top:10px;font-size:12.5px;color:#ffb37a;font-weight:800;text-align:center;
 border:1px solid rgba(255,179,122,.4);background:rgba(255,179,122,.07);border-radius:12px;padding:9px}
</style></head><body>
<div class="brand"><img src="file://__ICON__"><div><div class="t">أفضل ٥ في القناص</div>
<div class="d">قايمة الثلاثاء ٢٩ ديسمبر · دخول عند سعر الخطة وخروج على أعلى سعر في نفس الجلسة</div></div></div>
<div class="kpi">
  <div><span>رأس المال</span><b>__CAP__ ج</b></div>
  <div><span>أسهم ممولة</span><b>__N__</b></div>
  <div><span>المستثمر</span><b>__INV__ ج</b></div>
  <div><span>صافي الربح</span><b class="up">+__PROF__ ج</b></div>
</div>
<div class="head"><div>السهم</div><div>الكمية</div><div>الدخول</div><div>أعلى سعر</div><div>النسبة</div><div>الربح</div></div>
<div class="list">__ROWS__</div>
<div class="alt">
  <b>ولو خرجت على إغلاق الجلسة بدل أعلى سعر:</b> صافي <i>+__CPROF__ ج</i> (__CRET__%) — الفرق __DIFF__ ج
</div>
<div class="miss">
  <b>ما لمستش سعر الدخول في الجلسة (مش داخلة في الحساب):</b> __MISSROWS__
</div>
<div class="note">
  <b>العائد على رأس المال:</b> __RET__% · <b>المصاريف:</b> ٠٫١٨٪ في الجهتين = __FEES__ ج ·
  <b>كاش مش متشغل:</b> __IDLE__ ج<br>
  <b>الترتيب:</b> بقوة الإعداد (عائد/مخاطرة) من الأعلى · <b>الكميات:</b> عدد صحيح من الأسهم
</div>
<div class="disc">محاكاة على بيانات حقيقية — مش نتيجة فعلية ومش توصية</div>
</body></html>""" \
    .replace('__ICON__', os.path.abspath('icon-192.png')) \
    .replace('__CAP__', money(CAPITAL)).replace('__N__', ar(len(out))) \
    .replace('__INV__', money(inv)).replace('__PROF__', money(prof)) \
    .replace('__RET__', '%.2f' % (prof / CAPITAL * 100)).replace('__FEES__', money(fees)) \
    .replace('__IDLE__', money(cash)).replace('__MISSROWS__', ' · '.join(miss_rows)) \
    .replace('__ROWS__', ''.join(trs))     .replace('__CPROF__', money(close_profit)).replace('__CRET__', '%.2f' % (close_profit / CAPITAL * 100))     .replace('__DIFF__', money(prof - close_profit))

open('share/_top5.html', 'w', encoding='utf-8').write(html)
outp = os.path.abspath('share/top5-today.png')
subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                '--force-device-scale-factor=1', '--window-size=1080,1350',
                '--screenshot=' + outp, 'file://' + os.path.abspath('share/_top5.html')],
               capture_output=True, text=True, timeout=120)
print('wrote', outp, os.path.getsize(outp) if os.path.exists(outp) else 'MISSING')
print('top5', [(x['sym'], x['rr'], round(x['pct'], 2), round(x['profit'], 2)) for x in out])
print('inv %.2f profit %.2f ret %.2f%% fees %.2f idle %.2f' % (inv, prof, prof / CAPITAL * 100, fees, cash))
