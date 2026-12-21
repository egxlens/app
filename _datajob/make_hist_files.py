#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Full stored history per symbol -> hist/<SYM>.json plus hist/index.json.

Every session stored for the stock (daily bars plus the session snapshots that came after the bars file),
oldest to newest, each with close/high/low and that session's zone computed with no look-ahead:
  floor = min low of the 30 sessions up to and including that session
  top   = min(avg close of the 20 sessions up to and including that session, floor * 1.03)
  valid only when floor > 0 and top >= floor * 1.005
The first 29 sessions have no zone (the 30-session floor does not exist yet) and carry zone = null.

usage: make_hist_files.py [--snap PATH] [--outdir DIR]
"""
import json, os, subprocess, sys, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NEED = 30
MIN_WIDTH = 1.005

RULE = {
    'floor': 'min low of the 30 sessions up to and including that session',
    'top': 'min(avg close of the 20 sessions up to and including that session, floor*1.03)',
    'min_width_pct': 0.5,
    'note': 'the first 29 stored sessions carry zone = null because the 30-session floor does not exist yet',
}

def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True).stdout

def d8(n):
    s = str(n)
    return '%s-%s-%s' % (s[0:4], s[4:6], s[6:8])

def full_series():
    """symbol -> {date: [high, low, close]} from bars.json plus every snap.json session commit"""
    ser = {}
    bp = os.path.join(ROOT, 'bars.json')
    if os.path.exists(bp):
        for sym, rows in (json.load(open(bp, encoding='utf8')).get('bars') or {}).items():
            m = ser.setdefault(sym, {})
            for r in rows:
                if r[2] is None or r[3] is None or r[4] is None:
                    continue
                m[d8(r[0])] = [r[2], r[3], r[4]]
    seen = set()
    for sha in git('log', '--format=%H', '--', 'snap.json').strip().split('\n'):
        sha = sha.strip()
        if not sha:
            continue
        try:
            d = json.loads(git('show', '%s:snap.json' % sha))
        except Exception:
            continue
        sess = d.get('SNIPER_LAST_DATE')
        if not sess or sess in seen:
            continue
        seen.add(sess)
        for sym, q in (d.get('EGX_SNAPSHOT_PRICES') or {}).items():
            if q.get('closePrice') is None or q.get('high') is None or q.get('low') is None:
                continue
            ser.setdefault(sym, {})[sess] = [q['high'], q['low'], q['closePrice']]
    return ser

def zone_at(days, ser, i):
    if i + 1 < NEED:
        return None
    window = days[i - NEED + 1:i + 1]
    floor = min(ser[d][1] for d in window)
    cw = days[i - 19:i + 1]
    if len(cw) < 20:
        return None
    top = min(sum(ser[d][2] for d in cw) / 20.0, floor * 1.03)
    if not (floor > 0) or not (top >= floor * MIN_WIDTH):
        return None
    return {'from': round(floor, 4), 'to': round(top, 4)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--snap', default=os.path.join(ROOT, 'snap.json'))
    ap.add_argument('--outdir', default=os.path.join(ROOT, 'hist'))
    a = ap.parse_args()

    snap = json.load(open(a.snap, encoding='utf8'))
    zz = (snap.get('ZONES') or {}).get('z') or {}
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    ser_all = full_series()
    os.makedirs(a.outdir, exist_ok=True)

    try:  # an imported symbol stays out of the app's charts and cards until Ahmed says otherwise
        import ext_hist as _eh
        _ext = set(_eh.load())
    except Exception:
        _ext = set()
    index, written, total_rows = [], 0, 0
    for sym in sorted(zz):
        if sym in _ext:
            continue
        ser = ser_all.get(sym) or {}
        days = sorted(ser)
        if not days:
            continue
        rows = []
        for i, day in enumerate(days):
            rows.append({'date': day, 'close': ser[day][2], 'high': ser[day][0],
                         'low': ser[day][1], 'zone': zone_at(days, ser, i)})
        doc = {'symbol': sym, 'name_ar': (px.get(sym) or {}).get('nameA') or '',
               'rule': RULE, 'sessions_available': len(rows),
               'first': days[0], 'last': days[-1], 'sessions': rows}
        json.dump(doc, open(os.path.join(a.outdir, sym + '.json'), 'w', encoding='utf8'),
                  ensure_ascii=False, separators=(',', ':'))
        written += 1
        total_rows += len(rows)
        index.append({'symbol': sym, 'name_ar': doc['name_ar'], 'first': days[0],
                      'last': days[-1], 'sessions': len(rows)})

    json.dump({'session': snap.get('SNIPER_LAST_DATE'), 'rule': RULE, 'count': len(index), 'stocks': index},
              open(os.path.join(a.outdir, 'index.json'), 'w', encoding='utf8'),
              ensure_ascii=False, separators=(',', ':'))
    deep = sorted(index, key=lambda r: -r['sessions'])
    shallow = sorted(index, key=lambda r: r['sessions'])
    print('hist: %d files, %d session rows, index %d stocks, %d bytes of index'
          % (written, total_rows, len(index), os.path.getsize(os.path.join(a.outdir, 'index.json'))))
    print('deepest: %s (%d sessions from %s)' % (deep[0]['symbol'], deep[0]['sessions'], deep[0]['first']))
    print('shallowest: %s (%d sessions from %s)' % (shallow[0]['symbol'], shallow[0]['sessions'], shallow[0]['first']))
    short = [r for r in index if r['sessions'] < 45]
    print('stocks under 45 sessions: %d %s' % (len(short), [(r['symbol'], r['sessions']) for r in short[:10]]))

if __name__ == '__main__':
    main()
