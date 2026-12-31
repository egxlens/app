import json
import os
import subprocess

AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def ar(v):
    return str(v).translate(AR)


def money(v):
    return '{:,.0f}'.format(round(v))


def fmt(v):
    return ('%.4f' % v).rstrip('0').rstrip('.')


snap = json.load(open('snap.json', encoding='utf-8'))
name = (snap['EGX_SNAPSHOT_PRICES'].get('SVCE') or {}).get('nameA') or 'SVCE'

html = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@page{margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{background:radial-gradient(900px 620px at 82% -8%,#3a1780 0,#150a2c 52%,#0c0619 100%);
 color:#f4f0fa;font-family:"Noto Kufi Arabic",sans-serif;padding:34px;
 display:flex;flex-direction:column;height:1350px}
.brand{display:flex;align-items:center;gap:14px;margin-bottom:20px}
.brand img{width:58px;height:58px;border-radius:16px;box-shadow:0 0 0 2px rgba(255,224,58,.3)}
.brand .t{font-size:32px;font-weight:900;background:linear-gradient(180deg,#fff4b8,#e3b95b 58%,#b8862a);
 -webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.brand .d{font-size:16px;color:#bdaed8;font-weight:600;margin-top:2px}
.card{background:linear-gradient(180deg,rgba(46,28,92,.95),rgba(31,18,64,.95));
 border:1px solid rgba(180,150,255,.22);border-radius:22px;padding:20px;margin-bottom:16px}
.hd{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:14px}
.nm{font-size:26px;font-weight:900}
.nm i{display:block;font-style:normal;color:#9d8fc0;font-size:15px;font-weight:700;margin-top:3px}
.pill{font-size:13px;font-weight:800;color:#3ddc84;border:1px solid rgba(61,220,132,.45);
 background:rgba(61,220,132,.1);border-radius:999px;padding:5px 12px}
.lv{display:grid;grid-template-columns:repeat(4,1fr);gap:9px}
.lv div{background:rgba(180,150,255,.1);border-radius:13px;padding:10px 5px;text-align:center}
.lv span{display:block;color:#9d8fc0;font-size:12.5px}
.lv b{display:block;font-size:20px;font-weight:900;margin-top:3px;font-variant-numeric:tabular-nums}
h2{font-size:17px;font-weight:900;color:#e3b95b;margin:6px 0 10px}
.days{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}
.days div{background:rgba(180,150,255,.08);border-radius:13px;padding:11px 6px;text-align:center}
.days span{display:block;color:#9d8fc0;font-size:12.5px}
.days b{display:block;font-size:19px;font-weight:900;margin-top:3px}
.days s{display:block;text-decoration:none;font-size:12.5px;font-weight:800;margin-top:2px}
.up{color:#3ddc84}.dn{color:#ff7a9a}.mute{color:#bdaed8}
.calc{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-top:6px}
.calc div{background:rgba(180,150,255,.08);border-radius:13px;padding:11px 6px;text-align:center}
.calc span{display:block;color:#9d8fc0;font-size:12px}
.calc b{display:block;font-size:18px;font-weight:900;margin-top:3px;font-variant-numeric:tabular-nums}
.big{background:linear-gradient(180deg,rgba(61,220,132,.16),rgba(31,18,64,.9));border:1px solid rgba(61,220,132,.4)}
.big b{color:#3ddc84;font-size:22px}
.disc{margin-top:auto;font-size:12.5px;color:#ffb37a;font-weight:800;text-align:center;
 border:1px solid rgba(255,179,122,.4);background:rgba(255,179,122,.07);border-radius:12px;padding:9px}
.why{font-size:13.5px;color:#bdaed8;line-height:1.9;margin-top:8px}
</style></head><body>
<div class="brand"><img src="file://__ICON__"><div><div class="t">أفضل سهم في المنصة</div>
<div class="d">من قايمة الأحد ٢٧ ديسمبر · الحساب على أعلى سعر وصله بعد النشر</div></div></div>

<div class="card">
  <div class="hd"><div class="nm">__NAME__<i>SVCE</i></div><span class="pill">ضرب الهدف الأول ٢٨ ديسمبر</span></div>
  <div class="lv">
    <div><span>الدخول</span><b>8.35</b></div>
    <div><span>الوقف</span><b>8.0786</b></div>
    <div><span>هدف ١</span><b>8.5073</b></div>
    <div><span>هدف ٢</span><b>9.1043</b></div>
  </div>
</div>

<div class="card">
  <h2>عمل إيه من الأحد للنهاردة</h2>
  <div class="days">
    <div><span>الأحد ٢٧</span><b>8.77</b><s class="up">+3.4%</s></div>
    <div><span>الاثنين ٢٨</span><b>8.60</b><s class="dn">−1.9%</s></div>
    <div><span>الثلاثاء ٢٩</span><b>8.65</b><s class="up">+0.6%</s></div>
  </div>
  <div class="why">أعلى سعر وصله بعد النشر: <b style="color:#3ddc84">8.87</b> يوم الاثنين ٢٨ ·
    من الدخول 8.35 = <b style="color:#3ddc84">+6.2%</b> · وضرب الهدف الأول 8.5073 في نفس اليوم.</div>
</div>

<div class="card">
  <h2>لو دخلت بـ ١٠,٠٠٠ ج وخرجت على أعلى سعر</h2>
  <div class="calc">
    <div><span>الكمية</span><b>__QTY__</b></div>
    <div><span>تكلفة الشراء</span><b>__COST__ ج</b></div>
    <div><span>قيمة البيع</span><b>__PROC__ ج</b></div>
  </div>
  <div class="calc" style="margin-top:9px">
    <div><span>مصاريف ٠٫١٨٪ (شراء + بيع)</span><b>__FEES__ ج</b></div>
    <div><span>العائد على رأس المال</span><b class="up">+__PCT__%</b></div>
    <div class="big"><span>صافي الربح</span><b>+__PROF__ ج</b></div>
  </div>
</div>

<div class="card">
  <h2>ليه هو الأفضل من الـ١١</h2>
  <div class="days">
    <div><span>SVCE</span><b>+6.2%</b><s class="up">الأعلى</s></div>
    <div><span>IEEC</span><b>+4.9%</b><s class="mute">التاني</s></div>
    <div><span>UEGC</span><b>+4.4%</b><s class="mute">التالت</s></div>
  </div>
  <div class="why">النسبة محسوبة من سعر الدخول لأعلى سعر بعد النشر. SVCE الأعلى، وكمان ضرب هدفه الأول،
    وكان أوسعهم حركة في اليوم الأول.</div>
</div>

<div class="disc">محاكاة على بيانات حقيقية — مش نتيجة فعلية ومش توصية</div>
</body></html>""" \
    .replace('__ICON__', os.path.abspath('icon-192.png')) \
    .replace('__NAME__', name) \
    .replace('__QTY__', ar(1197)).replace('__COST__', money(9994.95)) \
    .replace('__PROC__', money(10617.39)).replace('__FEES__', money(37.10)) \
    .replace('__PCT__', '5.85').replace('__PROF__', money(585.34))

open('share/_best.html', 'w', encoding='utf-8').write(html)
out = os.path.abspath('share/best-SVCE.png')
subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                '--force-device-scale-factor=1', '--window-size=1080,1350',
                '--screenshot=' + out, 'file://' + os.path.abspath('share/_best.html')],
               capture_output=True, text=True, timeout=120)
print('wrote', out, os.path.getsize(out) if os.path.exists(out) else 'MISSING')
