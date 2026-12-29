#!/usr/bin/env python3
"""bars.json + the 27 Dec session -> share/week-<session>.png (1080x1350).

The eleven Sunday ideas, day by day: each session's close with that day's move, the total from
the entry, and the highest price the stock reached. Numbers only.
usage: make_week_card.py [--session 2026-12-29] [--from 2026-12-27] [--out share/]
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


def d2i(d):
    return int(str(d).replace('-', '')[:8])


def i2d(i):
    s = str(i)
    return s[:4] + '-' + s[4:6] + '-' + s[6:8]


def day_label(ds):
    import datetime
    y, m, d = [int(x) for x in ds.split('-')]
    return AR_D[datetime.date(y, m, d).weekday()] + ' ' + ar(d) + ' ' + AR_M[m - 1]


def short(ds):
    p = [int(x) for x in ds.split('-')]
    return ar(p[2]) + ' ' + AR_M[p[1] - 1]


def fmt(v):
    if v is None:
        return '—'
    v = float(v)
    if v < 1:
        return ('%.4f' % v).rstrip('0').rstrip('.')
    if v < 10:
        return ('%.3f' % v).rstrip('0').rstrip('.')
    return '%.2f' % v


def pct(v, sign=True):
    if v is None:
        return '—'
    return (('%+.1f%%' % v) if sign else ('%.1f%%' % v)).replace('-', '\u2212')


def main():
    session = '2026-12-29'
    first = '2026-12-27'
    out = os.path.join(ROOT, 'share')
    a = sys.argv[1:]
    for i, x in enumerate(a):
        if x == '--session' and i + 1 < len(a):
            session = a[i + 1]
        if x == '--from' and i + 1 < len(a):
            first = a[i + 1]
        if x == '--out' and i + 1 < len(a):
            out = a[i + 1]
    bars = (json.load(open(os.path.join(ROOT, 'bars.json'), encoding='utf-8')) or {}).get('bars') or {}
    ix = json.load(open(os.path.join(ROOT, 'history', 'sessions', 'index.json'), encoding='utf-8'))
    day = [s for s in ix.get('sessions') or [] if s.get('date') == first]
    if not day:
        print('no session', first)
        return 1
    ideas = day[0].get('ideas') or []
    snap = json.load(open(os.path.join(ROOT, 'snap.json'), encoding='utf-8'))
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    days = []
    d = d2i(first)
    end = d2i(session)
    for b in sorted({int(x[0]) for x in (bars.get((ideas[0].get('sym') if ideas else '')) or [])}):
        pass
    # the sessions in the window: every bar date between first and session
    all_days = set()
    for it in ideas:
        for b in bars.get(it['sym']) or []:
            try:
                bd = int(b[0])
            except Exception:
                continue
            if d <= bd <= end:
                all_days.add(bd)
    days = sorted(all_days)

    rows = []
    for it in ideas:
        sym = it['sym']
        seq = {int(b[0]): b for b in (bars.get(sym) or [])}
        ordered = sorted(k for k in seq if k <= end)
        prev = {}
        for i, k in enumerate(ordered):
            prev[k] = float(seq[ordered[i - 1]][4]) if i else None
        e = it.get('entry')
        cells = []
        for k in days:
            c = float(seq[k][4]) if k in seq else None
            p = (c / prev[k] - 1) * 100 if (c and prev.get(k)) else None
            cells.append((c, p))
        last = cells[-1][0] if cells else None
        cum = (last / e - 1) * 100 if (last and e) else None
        hi = None
        hidx = None
        for k in days:
            if k in seq:
                h = float(seq[k][2])
                if hi is None or h > hi:
                    hi = h
                    hidx = k
        nm = (px.get(sym) or {}).get('nameA') or it.get('name') or sym
        import re as _re
        if _re.search('[\u0600-\u06FF]', nm) and _re.search('[A-Za-z]', nm):
            _n2 = _re.sub(r'\s*[A-Za-z][A-Za-z.\s]*$', '', nm).strip()
            if len(_n2) >= 6:
                nm = _n2
        rows.append({'sym': sym, 'name': nm,
                     'entry': e, 'cells': cells, 'cum': cum, 'high': hi,
                     'high_pct': (hi / e - 1) * 100 if (hi and e) else None, 'high_day': hidx})
    rows.sort(key=lambda r: -(r['cum'] if r['cum'] is not None else -999))

    head = ''.join('<div>%s</div>' % short(i2d(k)) for k in days)
    body = []
    for r in rows:
        tds = []
        for c, p in r['cells']:
            cls = 'up' if (p or 0) > 0 else ('dn' if (p or 0) < 0 else 'flat')
            tds.append('<div class="d"><b>%s</b><s class="%s" dir="ltr">%s</s></div>' % (fmt(c), cls, pct(p)))
        cumcls = 'up' if (r['cum'] or 0) > 0 else ('dn' if (r['cum'] or 0) < 0 else 'flat')
        body.append('<div class="row"><div class="nm"><b>%s</b><i>%s · دخول %s</i></div>%s'
                    '<div class="c %s" dir="ltr">%s</div>'
                    '<div class="h"><b>%s</b><s class="%s" dir="ltr">%s</s></div></div>'
                    % (r['name'], r['sym'], fmt(r['entry']), ''.join(tds), cumcls, pct(r['cum']),
                       fmt(r['high']), 'up' if (r['high_pct'] or 0) >= 0 else 'dn', pct(r['high_pct'])))

    icon = os.path.join(ROOT, 'icon-192.png')
    icon_uri = 'file://' + icon if os.path.exists(icon) else ''
    tpl = """<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@page{margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1350px;overflow:hidden}
body{background:radial-gradient(900px 620px at 82% -8%,#3a1780 0,#150a2c 52%,#0c0619 100%);
 color:#f4f0fa;font-family:"Noto Kufi Arabic",sans-serif;-webkit-font-smoothing:antialiased}
.wrap{padding:32px 34px 0;height:100%;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:14px}
.brand img{width:60px;height:60px;border-radius:17px;box-shadow:0 0 0 2px rgba(255,224,58,.3)}
.brand .t{font-size:40px;font-weight:900;line-height:1.1;
 background:linear-gradient(180deg,#fff4b8,#e3b95b 58%,#b8862a);-webkit-background-clip:text;background-clip:text;
 -webkit-text-fill-color:transparent}
.brand .d{font-size:18px;color:#bdaed8;font-weight:600;margin-top:3px}
.head>div{min-width:0}
.head{display:grid;grid-template-columns:1fr 120px 120px 120px 130px 140px;gap:8px;margin-top:16px;
 padding:0 14px 7px;color:#9d8fc0;font-size:15.5px;font-weight:700;border-bottom:1px solid rgba(180,150,255,.22)}
.head div:not(:first-child){text-align:center}
.list{display:flex;flex-direction:column;gap:9px;margin-top:14px}
.row{display:grid;grid-template-columns:1fr 120px 120px 120px 130px 140px;gap:8px;align-items:center;
 background:linear-gradient(180deg,rgba(46,28,92,.92),rgba(31,18,64,.92));
 border:1px solid rgba(180,150,255,.18);border-radius:16px;padding:15px 16px}
.row>div{min-width:0}
.row .nm{overflow:hidden}
.row .nm b{display:block;font-size:19px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.row .nm i{display:block;font-style:normal;color:#9d8fc0;font-size:13px;font-weight:700;margin-top:1px}
.row .d{text-align:center}
.row .d b{display:block;font-size:18px;font-weight:800;font-variant-numeric:tabular-nums}
.row .d s{display:block;text-decoration:none;font-size:13px;font-weight:800;font-variant-numeric:tabular-nums}
.row .c{text-align:center;font-size:19px;font-weight:900;font-variant-numeric:tabular-nums}
.row .h{text-align:center}
.row .h b{display:block;font-size:18px;font-weight:800;font-variant-numeric:tabular-nums}
.row .h s{display:block;text-decoration:none;font-size:13px;font-weight:800;font-variant-numeric:tabular-nums}
.up{color:#3ddc84}.dn{color:#ff7a9a}.flat{color:#bdaed8}
.foot{margin-top:auto;padding:8px 4px 14px;display:flex;justify-content:space-between;color:#8f81b4;font-size:14px}
</style></head><body><div class="wrap">
<div class="brand"><img src="__ICON__"><div><div class="t">أسهم الأحد</div><div class="d">من __FROM__ إلى __TO__ · __N__ سهم</div></div></div>
<div class="head"><div>السهم</div>__HEAD__<div>تراكمي من الدخول</div><div>أعلى سعر</div></div>
<div class="list">__ROWS__</div>
<div class="foot"><span>__FROM__</span><span>__TO__</span></div>
</div></body></html>"""
    html = (tpl.replace('__ICON__', icon_uri).replace('__HEAD__', head)
               .replace('__ROWS__', ''.join(body)).replace('__N__', ar(len(rows)))
               .replace('__FROM__', day_label(first)).replace('__TO__', day_label(session)))
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, '_week.html')
    open(p, 'w', encoding='utf-8').write(html)
    png = os.path.join(out, 'week-%s.png' % session)
    subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
                    '--force-device-scale-factor=1', '--window-size=1080,1350',
                    '--screenshot=' + png, 'file://' + p], capture_output=True, text=True, timeout=120)
    print('card', png, os.path.getsize(png) if os.path.exists(png) else 'MISSING')
    return 0


if __name__ == '__main__':
    sys.exit(main())
