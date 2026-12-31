#!/usr/bin/env python3
"""snap.json -> share/day-<session>.png (سجل القناص) built from the CLOSE SNAPSHOT.

The day record needs three numbers per stock: the price before the session, the highest
price inside the session, and the move between them. All three are already in the close
snapshot (EGX_SNAPSHOT_PRICES: prevClose and high), so this path does not read bars.json
at all — bars lag by a session and used to hold the record back.

usage: make_day_from_snap.py [--snap snap.json] [--out share]
"""
import json
import os
import sys

import make_daysheet as md

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def names():
    try:
        with open(os.path.join(ROOT, '_datajob', 'ar_names.json'), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def build_day(snap):
    session = str(((snap.get('STATES') or {}).get('date')) or (snap.get('SNIPER_LAST_DATE') or ''))[:10]
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    picks = (snap.get('STATES') or {}).get('s') or {}
    nm = names()
    rows = []
    for sym in picks:
        p = prices.get(sym) or {}
        try:
            pre = float(p.get('prevClose'))
            hi = float(p.get('high'))
        except (TypeError, ValueError):
            continue
        if pre <= 0 or hi <= 0:
            continue
        rows.append(dict(sym=sym, name=nm.get(sym) or sym, pre=pre, hi_day=hi,
                         day_pct=(hi / pre - 1) * 100))
    return dict(date=session, rows=rows)


def main():
    snap_path = os.path.join(ROOT, 'snap.json')
    out = os.path.join(ROOT, 'share')
    a = sys.argv[1:]
    for i, x in enumerate(a):
        if x == '--snap' and i + 1 < len(a):
            snap_path = a[i + 1]
        if x == '--out' and i + 1 < len(a):
            out = a[i + 1]
    snap = json.load(open(snap_path, encoding='utf-8'))
    day = build_day(snap)
    if not day['rows']:
        print('no rows: the snapshot carries no prevClose/high for the picks')
        return 1
    os.makedirs(out, exist_ok=True)
    icon = os.path.join(ROOT, 'icon-192.png')
    icon_uri = 'file://' + icon if os.path.exists(icon) else ''
    html = ('<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>%s</style></head>'
            '<body>%s</body></html>' % (md.CSS, md.page_html(day, icon_uri)))
    hp = os.path.join(out, '_day-%s.html' % day['date'])
    open(hp, 'w', encoding='utf-8').write(html)
    png = os.path.join(out, 'day-%s.png' % day['date'])
    md.render(hp, png)
    if not os.path.exists(png):
        print('render failed')
        return 1
    print('wrote %s %d bytes, %d rows, session %s' % (png, os.path.getsize(png), len(day['rows']), day['date']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
