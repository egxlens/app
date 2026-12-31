#!/usr/bin/env python3
"""_datajob/log.json -> private day sheet: share/day-<date>.png + share/sniper-days.pdf

One page per session in the site's own identity, three numbers per stock: the price before
that session, the highest price it reached inside it, and the move between them. This file is
private to Ahmed — it is not published on the site.
usage: make_daysheet.py [--log _datajob/log.json] [--out share/]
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
    return '%s %s %s %s' % (AR_D[datetime.date(y, m, d).weekday()], ar(d), AR_M[m - 1], ar(y))


def fmt(v):
    if v is None:
        return '—'
    v = float(v)
    if v < 1:
        return ('%.4f' % v).rstrip('0').rstrip('.')
    if v < 10:
        return ('%.3f' % v).rstrip('0').rstrip('.')
    return '%.2f' % v


CSS = """
@page{size:1080px 1350px;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;background:#0c0619}
body{color:#f4f0fa;font-family:"Noto Kufi Arabic",sans-serif;-webkit-font-smoothing:antialiased}
.page{width:1080px;height:1350px;overflow:hidden;position:relative;
 background:radial-gradient(900px 620px at 82% -8%,#3a1780 0,#150a2c 52%,#0c0619 100%);
 padding:34px 36px 0;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:16px}
.brand img{width:64px;height:64px;border-radius:18px;box-shadow:0 0 0 2px rgba(255,224,58,.3)}
.brand .t{font-size:42px;font-weight:900;line-height:1.1;
 background:linear-gradient(180deg,#fff4b8,#e3b95b 58%,#b8862a);-webkit-background-clip:text;background-clip:text;
 -webkit-text-fill-color:transparent}
.brand .d{font-size:20px;color:#bdaed8;font-weight:600;margin-top:4px}
.head{display:grid;grid-template-columns:1fr 190px 190px 150px;gap:10px;margin-top:20px;
 padding:0 16px 8px;color:#9d8fc0;font-size:18px;font-weight:700;border-bottom:1px solid rgba(180,150,255,.22)}
.head div:not(:first-child){text-align:center}
.list{display:flex;flex-direction:column;gap:7px;margin-top:12px}
.row{display:grid;grid-template-columns:1fr 190px 190px 150px;gap:10px;align-items:center;
 background:linear-gradient(180deg,rgba(46,28,92,.92),rgba(31,18,64,.92));
 border:1px solid rgba(180,150,255,.18);border-radius:16px;padding:10px 14px}
.row .nm b{display:block;font-size:20px;font-weight:800;line-height:1.3}
.row .nm i{display:block;font-style:normal;color:#9d8fc0;font-size:15px;font-weight:700;margin-top:2px;letter-spacing:.5px}
.row .v{text-align:center;font-size:22px;font-weight:800;font-variant-numeric:tabular-nums}
.row .p{text-align:center;font-size:23px;font-weight:900;font-variant-numeric:tabular-nums}
.up{color:#3ddc84}.dn{color:#ff7a9a}.flat{color:#bdaed8}
.foot{margin-top:auto;padding:10px 4px 16px;display:flex;justify-content:space-between;color:#8f81b4;font-size:17px}
"""


def clean_name(n):
    """a Latin tail on an Arabic name is a feed artifact (أم بي للهندسةM.B)."""
    import re
    n = n or ''
    if re.search('[\u0600-\u06FF]', n) and re.search('[A-Za-z]', n):
        n2 = re.sub(r'\s*[A-Za-z][A-Za-z.\s]*$', '', n).strip()
        if len(n2) >= 6:
            return n2
    return n


def page_html(day, icon_uri):
    rows = sorted([r for r in day['rows'] if r.get('day_pct') is not None],
                  key=lambda r: -(r.get('day_pct') or 0))
    tr = []
    for r in rows:
        v = r['day_pct']
        cls = 'up' if v > 0 else ('dn' if v < 0 else 'flat')
        tr.append('<div class="row"><div class="nm"><b>%s</b><i>%s</i></div>'
                  '<div class="v">%s</div><div class="v">%s</div>'
                  '<div class="p %s" dir="ltr">%s</div></div>'
                  % (clean_name(r.get('name')) or r['sym'], r['sym'], fmt(r.get('pre')), fmt(r.get('hi_day')),
                     cls, ('%+.2f%%' % v)))
    return """<div class="page">
<div class="brand"><img src="__ICON__"><div><div class="t">سجل القناص</div><div class="d">__DAY__</div></div></div>
<div class="head"><div>السهم</div><div>قبل الجلسة</div><div>أعلى سعر في الجلسة</div><div>النسبة</div></div>
<div class="list">__ROWS__</div>
<div class="foot"><span>__N__ سهم</span><span>__DAY__</span></div>
</div>""".replace('__ICON__', icon_uri).replace('__DAY__', day_label(day['date'])) \
          .replace('__ROWS__', ''.join(tr)).replace('__N__', ar(len(rows)))


def render(html_path, png, pdf=False):
    cmd = ['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
           '--force-device-scale-factor=1', '--window-size=1080,1350']
    if pdf:
        cmd += ['--no-pdf-header-footer', '--print-to-pdf=' + pdf, 'file://' + html_path]
    else:
        cmd += ['--screenshot=' + png, 'file://' + html_path]
    subprocess.run(cmd, capture_output=True, text=True, timeout=180)


def main():
    logp = os.path.join(ROOT, '_datajob', 'log.json')
    out = os.path.join(ROOT, 'share')
    a = sys.argv[1:]
    for i, x in enumerate(a):
        if x == '--log' and i + 1 < len(a):
            logp = a[i + 1]
        if x == '--out' and i + 1 < len(a):
            out = a[i + 1]
    d = json.load(open(logp, encoding='utf-8'))
    os.makedirs(out, exist_ok=True)
    icon = os.path.join(ROOT, 'icon-192.png')
    icon_uri = 'file://' + icon if os.path.exists(icon) else ''
    pages, written = [], []
    for day in d.get('days') or []:
        h = ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>%s</style></head>'
             '<body>%s</body></html>' % (CSS, page_html(day, icon_uri)))
        p = os.path.join(out, '_day-%s.html' % day['date'])
        open(p, 'w', encoding='utf-8').write(h)
        png = os.path.join(out, 'day-%s.png' % day['date'])
        render(p, png)
        if os.path.exists(png):
            written.append(png)
        pages.append(page_html(day, icon_uri))
    if pages:
        h = ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>%s'
             '.page{page-break-after:always}</style></head><body>%s</body></html>'
             % (CSS, ''.join(pages)))
        p = os.path.join(out, '_days.html')
        open(p, 'w', encoding='utf-8').write(h)
        pdf = os.path.join(out, 'sniper-days-%s.pdf' % (d.get('session') or 'latest'))
        render(p, None, pdf=pdf)
        if os.path.exists(pdf):
            written.append(pdf)
    for w in written:
        print('wrote', w, os.path.getsize(w))
    return 0 if written else 1


if __name__ == '__main__':
    sys.exit(main())
