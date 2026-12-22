import os
#!/usr/bin/env python3
"""Build the app's bars.json from a directory of Yahoo chart JSON, guarded.

Rules (these are the reason the file can be extended safely):
  * A symbol is extended ONLY if every session we already publish reappears in the
    source with the same open/high/low/close to four decimals and the same volume.
  * Any mismatch, any missing session, or a symbol on the reject list keeps its
    current rows untouched - the whole extension is dropped, never patched.
  * The last N rows of every symbol must equal the published rows exactly, asserted
    before writing.

usage: build_bars_guarded.py <source_dir> <current_bars.json> <out.json> [reject_csv]
"""
import json, os, sys, datetime, glob

src, cur_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
reject = set((sys.argv[4] if len(sys.argv) > 4 else 'ORAS,MPRC').upper().split(','))

cur = json.load(open(cur_path, encoding='utf-8'))
cb = cur.get('bars') or {}
out = {}
gained = rejected = nosrc = 0
for sym, rows in cb.items():
    cand = None
    p = os.path.join(src, sym + '.json')
    if os.path.exists(p):
        try:
            r = json.load(open(p, encoding='utf-8'))['chart']['result'][0]
            ts, q = r.get('timestamp') or [], r['indicators']['quote'][0]
            cand = []
            for i, t in enumerate(ts):
                o, h, l, c = q['open'][i], q['high'][i], q['low'][i], q['close'][i]
                if None in (o, h, l, c):
                    continue
                day = int(datetime.datetime.utcfromtimestamp(t).strftime('%Y%m%d'))
                cand.append([day, round(o, 4), round(h, 4), round(l, 4), round(c, 4), int(q['volume'][i] or 0)])
        except Exception:
            cand = None
    if sym in reject or not cand:
        out[sym] = rows
        if cand: rejected += 1
        else: nosrc += 1
        continue
    cm = {r[0]: r for r in cand}
    if any(r[0] not in cm for r in rows) or any(cm[r[0]] != r for r in rows):
        out[sym] = rows; rejected += 1; continue
    if len(cand) <= len(rows):
        out[sym] = rows; continue
    out[sym] = cand; gained += 1

for sym, rows in cb.items():
    assert out[sym][-len(rows):] == rows, 'published rows changed for ' + sym

json.dump({'date': cur.get('date'), 'bars': out}, open(out_path, 'w'), separators=(',', ':'))
# 4.7.170: same data, one small file per symbol, so the app draws the chart
# from ~16 KB instead of waiting on the live feed.
_bdir = os.path.join(os.path.dirname(out_path) or '.', 'bars')
os.makedirs(_bdir, exist_ok=True)
for _s, _rows in out.items():
    if not _rows:
        continue
    with open(os.path.join(_bdir, _s + '.json'), 'w', encoding='utf-8') as _f:
        json.dump({'name': _s, 'bars': _rows}, _f, ensure_ascii=False, separators=(',', ':'))

n = [len(v) for v in out.values()]
print(f'symbols {len(out)} median {sorted(n)[len(n)//2]} max {max(n)} min {min(n)} '
      f'gained {gained} rejected {rejected} no_source {nosrc}')
