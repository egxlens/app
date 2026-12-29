#!/usr/bin/env python3
"""snap.json -> share/sniper-<session>.png (1080x1350, the site's own identity).

The daily sheet Ahmed shows to his audience: the session's sniper list, numbers only, no
commentary. Rebuilt from the published snapshot so it can never disagree with the app.
usage: make_card.py [--snap snap.json] [--out share/]
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR_D = ['الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت', 'الأحد']
AR_M = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
AR_NUM = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def ar(n):
    return str(n).translate(AR_NUM)


def day_label(ds):
    import datetime
    y, m, d = [int(x) for x in ds.split('-')]
    wd = datetime.date(y, m, d).weekday()   # 0 = Monday
    return '%s %s %s %s' % (AR_D[wd], ar(d), AR_M[m - 1], ar(y))


def fmt(v):
    if v is None:
        return '—'
    v = float(v)
    if v < 1:
        return ('%.4f' % v).rstrip('0').rstrip('.')
    if v < 10:
        return ('%.3f' % v).rstrip('0').rstrip('.')
    return '%.2f' % v


def build_html(snap, root):
    st = ((snap.get('STATES') or {}).get('s') or {})
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    sess = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    rows = []
    for sym, v in st.items():
        p = px.get(sym) or {}
        close = p.get('closePrice')
        prev = p.get('prevClose')
        chg = (close / prev - 1.0) * 100.0 if (close and prev) else None
        rows.append({'sym': sym, 'name': p.get('nameA') or sym, 'e': v.get('entry'), 's': v.get('stop'),
                     't1': v.get('target'), 't2': v.get('t2'), 'close': close, 'chg': chg,
                     'rr': v.get('rr') or 0})
    import re as _re
    for r in rows:
        n = r['name'] or ''
        if _re.search('[\u0600-\u06FF]', n) and _re.search('[A-Za-z]', n):
            n2 = _re.sub(r'\s*[A-Za-z][A-Za-z.\s]*$', '', n).strip()
            if len(n2) >= 6:
                r['name'] = n2
    rows.sort(key=lambda r: -r['rr'])
    icon = os.path.join(root, 'icon-192.png')
    icon_uri = 'file://' + icon if os.path.exists(icon) else ''
    tr = []
    for i, r in enumerate(rows):
        cls = 'up' if (r['chg'] or 0) >= 0 else 'dn'
        tr.append(
            '<div class="row">'
            '<div class="nm"><b>%s</b><i>%s</i></div>'
            '<div class="v">%s</div><div class="v">%s</div><div class="v">%s</div><div class="v">%s</div>'
            '<div class="px"><b>%s</b><s class="%s" dir="ltr">%s</s></div>'
            '</div>' % (r['name'], r['sym'], fmt(r['e']), fmt(r['s']), fmt(r['t1']), fmt(r['t2']),
                        fmt(r['close']), cls,
                        ('%+.2f%%' % r['chg']).replace('+', '+').replace('-', '−') if r['chg'] is not None else '—'))
    tpl = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<style>
@page{margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{background:radial-gradient(900px 620px at 82% -8%,#3a1780 0,#150a2c 52%,#0c0619 100%);
 color:#f4f0fa;font-family:"Noto Kufi Arabic",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{padding:34px 36px 0;height:100%;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:18px}
.brand img{width:64px;height:64px;border-radius:22px;box-shadow:0 0 0 2px rgba(255,224,58,.3)}
.brand .t{font-size:44px;font-weight:900;line-height:1.1;
 background:linear-gradient(180deg,#fff4b8,#e3b95b 58%,#b8862a);-webkit-background-clip:text;background-clip:text;
 -webkit-text-fill-color:transparent}
.brand .d{font-size:20px;color:#bdaed8;font-weight:600;margin-top:6px}
.head{display:grid;grid-template-columns:1fr 104px 104px 104px 104px 138px;gap:8px;margin-top:18px;
 padding:0 16px 8px;color:#9d8fc0;font-size:17px;font-weight:700;border-bottom:1px solid rgba(180,150,255,.22)}
.head div:not(:first-child){text-align:center}
.list{display:flex;flex-direction:column;gap:6px;margin-top:10px}
.row{display:grid;grid-template-columns:1fr 104px 104px 104px 104px 138px;gap:8px;align-items:center;
 background:linear-gradient(180deg,rgba(46,28,92,.92),rgba(31,18,64,.92));
 border:1px solid rgba(180,150,255,.18);border-radius:16px;padding:9px 14px;box-shadow:0 8px 22px rgba(0,0,0,.25)}
.row .nm{overflow:hidden}
.row .nm b{display:block;font-size:19px;font-weight:800;line-height:1.3;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.row .nm i{display:block;font-style:normal;color:#9d8fc0;font-size:15px;font-weight:700;margin-top:2px;letter-spacing:.5px}
.row .v{text-align:center;font-size:20px;font-weight:800;font-variant-numeric:tabular-nums}
.row .px{text-align:center}
.row .px b{display:block;font-size:21px;font-weight:900;font-variant-numeric:tabular-nums}
.row .px s{display:block;text-decoration:none;font-size:16px;font-weight:800;margin-top:2px;font-variant-numeric:tabular-nums}
.up{color:#3ddc84}.dn{color:#ff7a9a}
.foot{margin-top:auto;padding:8px 4px 12px;display:flex;justify-content:space-between;color:#8f81b4;font-size:18px}
</style></head><body><div class="wrap">
<div class="brand"><img src="__ICON__"><div><div class="t">القناص</div><div class="d">__DAY__</div></div></div>
<div class="head"><div>السهم</div><div>الدخول</div><div>الوقف</div><div>هدف ١</div><div>هدف ٢</div><div>السعر</div></div>
<div class="list">__ROWS__</div>
<div class="foot"><span>__N__ سهم</span><span>__DAY__</span></div>
</div></body></html>"""
    return (tpl.replace('__ICON__', icon_uri).replace('__DAY__', day_label(sess))
               .replace('__ROWS__', ''.join(tr)).replace('__N__', ar(len(rows))))


def main():
    snap_path = os.path.join(ROOT, 'snap.json')
    outdir = os.path.join(ROOT, 'share')
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == '--snap' and i + 1 < len(args):
            snap_path = args[i + 1]
        if a == '--out' and i + 1 < len(args):
            outdir = args[i + 1]
    snap = json.load(open(snap_path, encoding='utf-8'))
    sess = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    os.makedirs(outdir, exist_ok=True)
    html = build_html(snap, ROOT)
    tmp = os.path.join(outdir, '_card.html')
    open(tmp, 'w', encoding='utf-8').write(html)
    targets = [os.path.join(outdir, 'sniper-%s.png' % sess), os.path.join(outdir, 'sniper-today.png')]
    chrome = 'google-chrome'
    for t in targets:
        cmd = [chrome, '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
               '--force-device-scale-factor=1', '--window-size=1080,1350',
               '--screenshot=' + t, 'file://' + tmp]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if not os.path.exists(t):
            print('render failed', r.returncode, (r.stderr or '')[-300:])
            return 1
    print('card', targets[0], os.path.getsize(targets[0]), 'bytes')


if __name__ == '__main__':
    sys.exit(main())
