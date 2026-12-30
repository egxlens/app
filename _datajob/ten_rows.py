#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Give every symbol in the published ten a row the sniper tab renders.

The tab's rows come from STATES plus pa-sniper.json (ready/weak/watch). A symbol in the published
ten that sits in neither has no card at all, so the daily image shows stocks the app cannot. This
runs AFTER every rebuild of pa-sniper.json (the publish gate may rebuild it more than once) and
before the pre-publish check, so the rows it adds are the ones that get published. Nothing is
removed; the label says where the row comes from.

usage: ten_rows.py [root]
"""
import json
import os
import sys


def run(root='.'):
    snap_p = os.path.join(root, 'snap.json')
    pa_p = os.path.join(root, 'pa-sniper.json')
    snap = json.load(open(snap_p, encoding='utf-8'))
    ten = ((snap.get('SNIPER_TEN') or {}).get('rows')) or []
    if not ten:
        return 'no SNIPER_TEN'
    if not os.path.exists(pa_p):
        return 'no pa-sniper.json'
    pa = json.load(open(pa_p, encoding='utf-8'))
    have = set()
    for k in ('ready', 'weak', 'watch'):
        for r in (pa.get(k) or []):
            have.add(str((r or {}).get('s') or (r or {}).get('sym') or '').upper())
    states = (snap.get('STATES') or {}).get('s') or {}
    cards = snap.get('CARDS') or {}
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    added = []
    for r in ten:
        sym = str((r or {}).get('sym') or '').upper()
        if not sym or sym in have or sym in states:
            continue
        c = cards.get(sym) or {}
        p = prices.get(sym) or {}
        e = c.get('e')
        # full card, not a watch stub: entry / target 1 / stop come from the card, and the row
        # goes to ready when the close is already at or above the entry, otherwise to weak
        # (waiting for a better price). Both branches render the numbers; the badge stays true.
        close = (r or {}).get('close')
        try:
            close = float(close) if close is not None else None
        except (TypeError, ValueError):
            close = None
        try:
            ee = float(e) if e is not None else None
        except (TypeError, ValueError):
            ee = None
        is_ready = (ee is not None and close is not None and close >= ee)
        row = dict(
            s=sym, t='خطة القناص', st='ready' if is_ready else 'weak',
            l=ee if ee is not None else close,
            n=(p.get('nameA') or '').strip(),
            e=e, x=c.get('s'), g=c.get('t1'), rr=c.get('rr'),
            w='من العشرة المنشورة في القناص', r='من العشرة المنشورة في القناص', sc=0, cf=0)
        pa.setdefault('ready' if is_ready else 'weak', []).append(row)
        have.add(sym)
        added.append(sym)
    if added:
        json.dump(pa, open(pa_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return ('added: ' + ', '.join(added)) if added else 'nothing missing'


if __name__ == '__main__':
    print(run(sys.argv[1] if len(sys.argv) > 1 else '.'))
