#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild exit/data.json (the visitor exit-plan page) from this session's snapshot.

Same source as the app: CARDS for the plan numbers, EGX_SNAPSHOT_PRICES for the
session close and the Arabic name. Runs at the end of make_snap.py, best effort:
a failure here never blocks the snapshot. No live prices, no polling — the page
reads one file per session date.
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(snap_path=None):
    snap_path = snap_path or os.path.join(ROOT, 'snap.json')
    snap = json.load(open(snap_path, encoding='utf-8'))
    cards = snap.get('CARDS') or {}
    # 12 سهم شمعتهم مش سليمة: مايطلعش لهم رقم على صفحة الزوار خالص
    bad = set(snap.get('BAD_CANDLES') or []) | set(snap.get('BAD_HIST') or [])
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    session = str(snap.get('SNIPER_LAST_DATE') or '')
    if not session:
        raise SystemExit('make_exit: snapshot has no SNIPER_LAST_DATE')

    def num(v):
        try:
            f = float(v)
        except (TypeError, ValueError):
            return None
        return f if f == f else None

    d = {}
    for sym in sorted(set(list(cards.keys()) + list(prices.keys()))):
        c = cards.get(sym) or {}
        p = prices.get(sym) or {}
        close = num(p.get('closePrice'))
        prev = num(p.get('prevClose'))
        entry = num(c.get('e'))
        stop = num(c.get('s'))
        t1, t2, t3 = num(c.get('t1')), num(c.get('t2')), num(c.get('t3'))
        if sym in bad:
            continue
        ok = c.get('ok') is not False
        if not ok:
            entry = stop = t1 = t2 = t3 = None
        d[sym] = {
            'n': p.get('nameA') or '',
            'c': close, 'p': prev,
            'e': entry, 'x': stop,
            't1': t1, 't2': t2, 't3': t3,
            'rr': num(c.get('rr')),
        }
    out = {
        'session': session,
        'generated': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
        'n': len(d),
        'd': d,
    }
    dest = os.path.join(ROOT, 'exit', 'data.json')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    names = {k: (v.get('n') or '') for k, v in d.items() if v.get('n')}
    with open(os.path.join(ROOT, 'exit', 'names.json'), 'w', encoding='utf-8') as f:
        json.dump(names, f, ensure_ascii=False, separators=(',', ':'))
    plans = sum(1 for v in d.values() if v['x'] is not None and v['t1'] is not None)
    print('exit/data.json: session %s, %d symbols, %d with a plan' % (session, len(d), plans))
    return out


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else None)
