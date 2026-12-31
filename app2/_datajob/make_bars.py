#!/usr/bin/env python3
"""Publish daily bars for the app charts.

Reads either
  * a directory of Yahoo chart JSON files (SYM.json, one per symbol), or
  * the scan's bars_pub.json  {SYM: [[yyyymmdd,o,h,l,c,v], ...]}
and writes the compact app file: {"date": "<last session>", "bars": {SYM: [[yyyymmdd,o,h,l,c,v], ...]}}

usage: make_bars.py <source> <out.json> [n_bars] [snap.json]

The last session is often still empty in the source feed when the job runs, so any
symbol the snapshot has a finished session for gets that bar appended (or replaced).
"""
import json, os, sys, datetime, glob

src = sys.argv[1]
out_path = sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 0  # 0 = keep the full history the source returns (was 130)
SNAP = sys.argv[4] if len(sys.argv) > 4 else None


def from_yahoo_dir(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, '*.json'))):
        sym = os.path.basename(f)[:-5].upper()
        try:
            j = json.load(open(f))
            r = j['chart']['result'][0]
            ts = r.get('timestamp') or []
            q = r['indicators']['quote'][0]
            rows = []
            for i, t in enumerate(ts):
                o, h, l, c = q['open'][i], q['high'][i], q['low'][i], q['close'][i]
                if None in (o, h, l, c):
                    continue
                day = datetime.datetime.utcfromtimestamp(t).strftime('%Y%m%d')
                rows.append([int(day), round(o, 4), round(h, 4), round(l, 4), round(c, 4), int(q['volume'][i] or 0)])
            if len(rows) >= 30:
                out[sym] = rows[-N:] if N > 0 else rows
        except Exception:
            continue
    return out


if os.path.isdir(src):
    bars = from_yahoo_dir(src)
else:
    j = json.load(open(src))
    bars = {k.upper(): (v[-N:] if N > 0 else v) for k, v in j.items() if isinstance(v, list) and len(v) >= 30}

if SNAP and os.path.exists(SNAP):
    try:
        px = (json.load(open(SNAP, encoding='utf-8')) or {}).get('EGX_SNAPSHOT_PRICES') or {}
    except Exception:
        px = {}
    for sym, q in px.items():
        try:
            day = int(str(q.get('lastTradeDate') or '')[:10].replace('-', ''))
            c = q.get('closePrice')
            o = q.get('openPrice') or c
            h = q.get('high') or max([x for x in (o, c) if x] or [0])
            l = q.get('low') or min([x for x in (o, c) if x] or [0])
            v = int(q.get('volume') or 0)
            if not day or None in (o, h, l, c) or min(o, h, l, c) <= 0:
                continue
            rows = bars.setdefault(sym.upper(), [])
            row = [day, round(o, 4), round(h, 4), round(l, 4), round(c, 4), v]
            if rows and rows[-1][0] == day:
                rows[-1] = row
            elif not rows or rows[-1][0] < day:
                rows.append(row)
        except Exception:
            continue

last = max((r[0] for rows in bars.values() for r in rows), default=0)
doc = {'date': '%04d-%02d-%02d' % (last // 10000, (last // 100) % 100, last % 100) if last else None,
       'bars': bars}
s = json.dumps(doc, separators=(',', ':'))
open(out_path, 'w', encoding='utf-8').write(s)
print(json.dumps({'symbols': len(bars), 'date': doc['date'], 'bytes': len(s), 'kb': round(len(s) / 1024), 'out': out_path}))
