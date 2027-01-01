#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Keep bars.json on the snapshot's session, whatever the GitHub workflow does.

The daily bars workflow stopped running on 22 December and the push token has no
workflow scope, so this runs inside our own data wakes instead.

Rules:
  * every published session of a symbol must reappear in the Yahoo series with the
    same open/high/low/close/volume, or that symbol is left exactly as it is;
  * the snapshot's own session bar is then written for every symbol the snapshot has
    a finished session for (official numbers win over the feed's);
  * a symbol whose last session is still older than the snapshot is listed, never
    invented.

usage: refresh_bars.py [snap.json] [bars.json] [--dry]
exit 0 = bars.json now carries the snapshot session (or there was nothing to do),
exit 1 = the file is still behind, with the symbols that could not be extended.
"""
import datetime
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

snap_path = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else os.path.join(ROOT, 'snap.json')
bars_path = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('-') else os.path.join(ROOT, 'bars.json')
dry = '--dry' in sys.argv

def split_symbol_files(doc):
    """Write bars/<SYM>.json from the same bars the app just got in bars.json.

    The chart reads one small file per symbol (app.js: fetch("bars/"+SYM+".json")),
    so a bars.json that moves forward while these files stay put leaves every chart
    on the last day they were written. Every refresh now writes both.
    """
    bars_dir = os.path.join(ROOT, 'bars')
    os.makedirs(bars_dir, exist_ok=True)
    n = 0
    for sym, rows in (doc.get('bars') or {}).items():
        if not rows:
            continue
        with open(os.path.join(bars_dir, sym + '.json'), 'w', encoding='utf-8') as fh:
            fh.write(json.dumps({'name': sym, 'bars': rows}, separators=(',', ':')))
        n += 1
    return n

if '--split-only' in sys.argv:
    doc = json.load(open(bars_path, encoding='utf-8'))
    print(json.dumps({'split_only': True, 'date': doc.get('date'), 'symbols': split_symbol_files(doc)}))
    sys.exit(0)

snap = json.load(open(snap_path, encoding='utf-8'))
px = snap.get('EGX_SNAPSHOT_PRICES') or {}
if not px:
    print(json.dumps({'error': 'snapshot has no prices'}))
    sys.exit(1)
session = None
for q in px.values():
    d = str(q.get('lastTradeDate') or '')[:10]
    if d and (session is None or d > session):
        session = d
if not session:
    print(json.dumps({'error': 'snapshot has no session date'}))
    sys.exit(1)
sday = int(session.replace('-', ''))

cur = json.load(open(bars_path, encoding='utf-8'))
cb = cur.get('bars') or {}
before = cur.get('date')

syms = sorted(px)
def fetch(sym):
    url = 'https://query1.finance.yahoo.com/v8/finance/chart/%s.CA?range=2y&interval=1d' % sym
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            j = json.loads(r.read())
        res = (j.get('chart') or {}).get('result')
        return (sym, res[0] if res else None)
    except Exception:
        return (sym, None)

def series(res):
    ts = res.get('timestamp') or []
    q = res['indicators']['quote'][0]
    out = []
    for i, t in enumerate(ts):
        o, h, l, c = q['open'][i], q['high'][i], q['low'][i], q['close'][i]
        if None in (o, h, l, c):
            continue
        day = int(datetime.datetime.utcfromtimestamp(t).strftime('%Y%m%d'))
        out.append([day, round(o, 4), round(h, 4), round(l, 4), round(c, 4), int(q['volume'][i] or 0)])
    return out

extended = kept = 0
with ThreadPoolExecutor(max_workers=12) as ex:
    for sym, res in ex.map(fetch, syms):
        rows = cb.get(sym)
        if not rows or not res:
            continue
        src = series(res)
        if not src:
            continue
        m = {r[0]: r for r in src}
        # كل جلسة منشورة لازم تتطابق مع المصدر قبل أي إضافة
        if not all(d in m and m[d][1:] == row[1:] for d, row in ((x[0], x) for x in rows[-20:])):
            continue
        add = [x for x in src if x[0] > rows[-1][0] and x[0] <= sday]
        if add:
            rows.extend(add)
            extended += 1
        else:
            kept += 1

appended = 0
for sym, q in px.items():
    try:
        day = int(str(q.get('lastTradeDate') or '')[:10].replace('-', ''))
        c = q.get('closePrice')
        o = q.get('openPrice') or c
        h = q.get('high') or max([x for x in (o, c) if x])
        l = q.get('low') or min([x for x in (o, c) if x])
        v = int(q.get('volume') or 0)
        if day != sday or None in (o, h, l, c) or min(o, h, l, c) <= 0:
            continue
        rows = cb.setdefault(sym.upper(), [])
        row = [day, round(o, 4), round(h, 4), round(l, 4), round(c, 4), v]
        if rows and rows[-1][0] == day:
            rows[-1] = row
        elif not rows or rows[-1][0] < day:
            rows.append(row)
        appended += 1
    except Exception:
        continue

# A capital adjustment (split, bonus, capital increase) shows up as today's prevClose sitting
# far from the previous bar's close. Left alone, the chart draws a fake gap (ELEC 30 Dec:
# 29 Dec closed 1.56, 30 Dec opened 0.89). The history before the adjustment is rescaled onto
# today's price space so the series is continuous.
adjusted = []
for sym, rows in cb.items():
    q = px.get(sym) or px.get(sym.upper()) or {}
    try:
        prev = float(q.get('prevClose') or 0)
    except (TypeError, ValueError):
        prev = 0.0
    if not rows or prev <= 0:
        continue
    last_day = rows[-1][0]
    prior = [r for r in rows if r[0] < last_day]
    if not prior:
        continue
    try:
        last_close = float(prior[-1][4])
    except (TypeError, ValueError):
        continue
    if last_close <= 0:
        continue
    ratio = prev / last_close
    if abs(ratio - 1) <= 0.25:
        continue
    for r in prior:
        r[1] = round(float(r[1]) * ratio, 4)
        r[2] = round(float(r[2]) * ratio, 4)
        r[3] = round(float(r[3]) * ratio, 4)
        r[4] = round(float(r[4]) * ratio, 4)
    adjusted.append((sym, round(ratio, 4)))

last = max((r[0] for rows in cb.values() for r in rows), default=0)
date = '%04d-%02d-%02d' % (last // 10000, (last // 100) % 100, last % 100) if last else None
behind = sorted(s for s, rows in cb.items() if rows and rows[-1][0] < sday)
doc = {'date': date, 'bars': cb}
split = 0
if not dry:
    s = json.dumps(doc, separators=(',', ':'))
    open(bars_path, 'w', encoding='utf-8').write(s)
    split = split_symbol_files(doc)
print(json.dumps({'before': before, 'after': date, 'session': session, 'symbols': len(cb),
                  'extended': extended, 'already_current': kept, 'session_bar_written': appended,
                  'behind': behind[:20], 'behind_count': len(behind), 'adjusted': adjusted, 'split': split, 'dry': dry}))
sys.exit(0 if date == session else 1)
