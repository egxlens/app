#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Freeze what a session actually did, once, from the entries that were live during it.

Why this exists: on 30 Dec the same session was built twice. The first build had 44 plans
entered; the rebuild re-based 17 entries onto that day's close and the count fell to 31. The
trades still happened - only the file forgot them. So the record is written the first time a
session is published and is NEVER recomputed afterwards, the same rule past-plans.json follows.

usage: session_record.py snap.json [records/]
Writes records/session-<date>.json. If that file exists it is left untouched and printed.
"""
import json
import os
import sys


def build(snap, session):
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    cards = snap.get('CARDS') or {}
    ok = [s for s, c in cards.items() if isinstance(c, dict) and c.get('ok')]
    plans, entered, rows = [], [], []
    for sym in sorted(ok):
        c = cards[sym]
        e = c.get('e')
        p = px.get(sym) or {}
        close, lo, hi = p.get('closePrice'), p.get('low'), p.get('high')
        if e is None or close is None:
            continue
        try:
            e, close = float(e), float(close)
        except (TypeError, ValueError):
            continue
        if abs(e - close) < 1e-9:
            continue
        plans.append(sym)
        # 30 Dec 2026: the entry is a zone, so the question is whether the session traded into
        # the zone at all, not whether it touched one price. The zone is the one stored with the
        # card at build time; a card from an older snapshot without a zone falls back to the point.
        z = c.get('zone')
        zlo = zhi = None
        try:
            if isinstance(z, list) and len(z) == 2:
                zlo, zhi = float(z[0]), float(z[1])
        except (TypeError, ValueError):
            zlo = zhi = None
        try:
            if zlo is not None and zhi is not None:
                touched = lo is not None and hi is not None and float(lo) <= zhi and float(hi) >= zlo
            else:
                touched = lo is not None and hi is not None and float(lo) <= e <= float(hi)
        except (TypeError, ValueError):
            touched = False
        if not touched:
            continue
        entered.append(sym)
        rows.append(dict(sym=sym, entry=e, zone=[zlo, zhi] if zlo is not None else None,
                         close=close, pct=round((close / e - 1) * 100, 2),
                         t1=bool(c.get('t1') and hi is not None and float(hi) >= float(c['t1'])),
                         stop=bool(c.get('s') and lo is not None and float(lo) <= float(c['s']))))
    rows.sort(key=lambda r: -r['pct'])
    up = [r for r in rows if r['pct'] >= 0]
    down = [r for r in rows if r['pct'] < 0]
    return dict(
        session=session,
        written_from=str(snap.get('SNIPER_AT') or ''),
        counts=dict(prices=len(px), cards=len(cards), ok=len(ok), plans=len(plans),
                    entered=len(entered), up=len(up), down=len(down),
                    t1=sum(1 for r in rows if r['t1']), stop=sum(1 for r in rows if r['stop']),
                    avg_pct=round(sum(r['pct'] for r in rows) / len(rows), 2) if rows else None),
        rows=rows,
        not_entered=sorted(s for s in plans if s not in set(entered)),
        definitions={
            'entered': 'an ok card whose stored entry zone overlaps that session low..high'
                       ' (from 2026-12-30 on; earlier records used the single entry price)',
            'plans': 'an ok card whose entry differs from that session close',
            'SNIPER_PICKS': 'meaning changes on 2026-12-29: 0/1 before, 31 from that session on',
            'open_plans': 'sensitive to a rebuild - never compare across two builds of one session',
            'rule': 'written once, never recomputed; a later build must not rewrite this file',
        },
    )


def main():
    snap_p = sys.argv[1]
    outdir = sys.argv[2] if len(sys.argv) > 2 else 'records'
    snap = json.load(open(snap_p, encoding='utf-8'))
    session = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    if not session:
        sys.exit('snapshot has no session date')
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, 'session-%s.json' % session)
    if os.path.exists(path):
        old = json.load(open(path, encoding='utf-8'))
        print('session record already frozen for %s: entered %s of %s plans (kept)'
              % (session, (old.get('counts') or {}).get('entered'), (old.get('counts') or {}).get('plans')))
        return 0
    rec = build(snap, session)
    json.dump(rec, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    c = rec['counts']
    print('session record %s: ok %d, plans %d, entered %d (%d up / %d down, avg %s%%), t1 %d, stop %d'
          % (session, c['ok'], c['plans'], c['entered'], c['up'], c['down'], c['avg_pct'], c['t1'], c['stop']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
