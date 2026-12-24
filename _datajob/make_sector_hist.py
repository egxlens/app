#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sector_hist.json: one compact record per session of where the money went by sector.

Ahmed (24 Dec 18:03) asked whether the sector history carries 23 and 24. There was no
such file at all - the sector table only ever existed for the live session inside
snap.LEADERS. This writes it down every build so the history starts accumulating, and
never invents a session that has no snapshot behind it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = 60


def main(root=None, snap_p=None):
    root = root or HERE
    if root.endswith('.json'):
        snap_p = root
        root = HERE
    snap_p = snap_p or os.path.join(root, 'snap.json')
    out_p = os.path.join(root, 'sector_hist.json')
    with open(snap_p, encoding='utf-8') as f:
        snap = json.load(f)
    lead = snap.get('LEADERS') or {}
    date = str(lead.get('date') or snap.get('SNIPER_LAST_DATE') or '')[:10]
    sectors = lead.get('sectors') or []
    if not date or not isinstance(sectors, list) or not sectors:
        print('sector_hist: nothing to record (date=%r sectors=%d)' % (date, len(sectors or [])))
        return 0
    rows = []
    for sec in sectors:
        if not isinstance(sec, dict):
            continue
        top = []
        for st in (sec.get('top') or [])[:3]:
            if isinstance(st, dict) and st.get('sym'):
                top.append({'sym': st['sym'], 'dz': st.get('dz'), 'turn20': st.get('turn20')})
        rows.append({'name': sec.get('name'), 'n': sec.get('n'), 'top': top})
    try:
        with open(out_p, encoding='utf-8') as f:
            doc = json.load(f)
        if not isinstance(doc, dict):
            doc = {}
    except Exception:
        doc = {}
    doc.setdefault('v', 1)
    sessions = doc.get('sessions')
    if not isinstance(sessions, dict):
        sessions = {}
    sessions[date] = rows
    for k in sorted(sessions)[:-KEEP]:
        sessions.pop(k, None)
    doc['sessions'] = sessions
    doc['last'] = date
    with open(out_p, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    print('sector_hist: %s, %d sectors, %d sessions on file' % (date, len(rows), len(sessions)))
    return len(rows)


if __name__ == '__main__':
    sys.exit(0 if main(sys.argv[1] if len(sys.argv) > 1 else None) else 0)
