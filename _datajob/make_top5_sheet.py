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


def money(v):
    return '{:,.0f}'.format(round(v))


def fmt(v, d=3):
    return ('%.*f' % (d, v)).rstrip('0').rstrip('.')


rows = []
for sym, v in st.items():
    seq = {int(b[0]): b for b in (bars.get(sym) or [])}
    b = seq.get(20261229)
    hi = float(b[2]) if b else None
    e = v.get('entry')
    rows.append({'sym': sym, 'name': (px.get(sym) or {}).get('nameA') or sym, 'e': e,
                 'hi': hi, 'rr': v.get('rr') or 0,
                 'filled': bool(hi and e and hi >= e),
                 'pct': ((hi / e - 1) * 100) if (hi and e and hi >= e) else None})
rows.sort(key=lambda r: -r['rr'])
filled = [r for r in rows if r['filled']]
cash = CAPITAL
cap = CAPITAL * 0.20
out = []
for r in filled[:5]:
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
prof = sum(x['profit'] for x in out)
missing = [r['sym'] for r in rows if not r['filled']]

trs = []
for x in out:
    trs.append(
        '<div class="row">'
        '<div class="nm"><b>%s</b><i>%s</i></div>'
        '<div class="c"><span>الدخول</span><b>%s</b></div>'
        '<div class="c"><span>أعلى سعر</span><b>%s</b></div>'
        '<div class="c"><span>النسبة</span><b class="up">%+.2f%%</b></div>'
        '<div class="c"><span>الربح</span><b class="up">+%s ج</b></div>'
        '</div>' % (x['name'][:24], x['sym'], fmt(x['e']), fmt(x['hi']), x['pct'], money(x['profit'])))

html = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@page{margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{background:radial-gradient(900px 620px at 82% -8%,#3a1780 0,#150a2c 52%,#0c0619 100%);
 color:#ffffff;font-family:"Noto Kufi Arabic",sans-serif;display:flex;flex-direction:column;padding:38px 34px 30px}
.top{display:flex;align-items:center;gap:14px}
.top img{width:56px;height:56px;border-radius:16px}
.top .t{font-size:40px;font-weight:900;background:linear-gradient(180deg,#fff4b8,#e3b95b 58%,#b8862a);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.top .d{font-size:20px;color:#c9bde3;font-weight:700;margin-top:1px}
.hero{margin:22px 0 18px;background:linear-gradient(180deg,rgba(61,220,132,.18),rgba(31,18,64,.85));
 border:2px solid rgba(61,220,132,.55);border-radius:24px;padding:18px 22px;text-align:center}
.hero .k{font-size:22px;color:#c9bde3;font-weight:800}
.hero .v{font-size:74px;font-weight:900;color:#3ddc84;line-height:1.15;font-variant-numeric:tabular-nums}
.hero .s{font-size:22px;color:#ffffff;font-weight:800;margin-top:2px}
.list{display:flex;flex-direction:column;gap:13px}
.row{display:grid;grid-template-columns:1fr 165px 165px 150px 165px;gap:10px;align-items:center;
 background:rgba(46,28,92,.92);border:1px solid rgba(180,150,255,.28);border-radius:20px;padding:18px 18px}
.row>div{min-width:0}
.nm b{display:block;font-size:22px;font-weight:900;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.nm i{display:block;font-style:normal;color:#c9bde3;font-size:17px;font-weight:800;margin-top:1px}
.c{text-align:center}
.c span{display:block;font-size:15px;color:#c9bde3;font-weight:700}
.c b{display:block;font-size:27px;font-weight:900;margin-top:2px;font-variant-numeric:tabular-nums}
.up{color:#3ddc84}
.miss{margin-top:16px;font-size:19px;color:#c9bde3;font-weight:700;text-align:center}
.miss b{color:#ffffff;font-weight:900}
.disc{margin-top:auto;font-size:19px;color:#ffd08a;font-weight:900;text-align:center;
 border:2px solid rgba(255,179,122,.5);background:rgba(255,179,122,.1);border-radius:14px;padding:12px}
</style></head><body>
<div class="top"><img src="file://__ICON__"><div><div class="t">أفضل ٥ في القناص</div>
<div class="d">٢٩ ديسمبر · ٢٠,٠٠٠ ج · بيع في نفس الجلسة</div></div></div>
<div class="hero"><div class="k">صافي الربح</div><div class="v">+__PROF__ ج</div>
<div class="s"><span dir="ltr">__RET__%</span> على رأس المال</div></div>
<div class="list">__ROWS__</div>
<div class="miss">٣ أسهم ما لمستش الدخول: <b>__MISS__</b></div>
<div class="disc">محاكاة على بيانات حقيقية — مش نتيجة فعلية ومش توصية</div>
</body></html>""" \
    .replace('__ICON__', os.path.abspath('icon-192.png')) \
    .replace('__PROF__', money(prof)).replace('__RET__', '%+.2f' % (prof / CAPITAL * 100)) \
    .replace('__MISS__', ' · '.join(missing)).replace('__ROWS__', ''.join(trs))

open('share/_top5.html', 'w', encoding='utf-8').write(html)
outp = os.path.abspath('share/top5-today.png')
subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                '--force-device-scale-factor=1', '--window-size=1080,1350',
                '--screenshot=' + outp, 'file://' + os.path.abspath('share/_top5.html')],
               capture_output=True, text=True, timeout=120)
print('wrote', outp, os.path.getsize(outp) if os.path.exists(outp) else 'MISSING')
print('profit %.2f ret %.2f%% top5 %s' % (prof, prof / CAPITAL * 100, [(x['sym'], round(x['profit'])) for x in out]))
