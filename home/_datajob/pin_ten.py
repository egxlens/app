#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pin the published ten to one session file.

Ahmed (30 Dec 10:18pm): «الأرقام بتتعدل مرة واحدة وهي بعد انتهاء الجلسة». The ten used to be
recomputed on every build, so it moved during the day and the app, the image and the records
could disagree. Now the first build of a session writes records/sniper-ten-<session>.json and
every later build for that session replaces SNIPER_TEN with that file, so the app and the image
read one stored list. A difference between what the build computed and what is stored is printed
loudly and the stored list wins; the publish check fails on it separately.

usage: pin_ten.py [root]
"""
import json
import os
import sys


def run(root='.'):
    snap_p = os.path.join(root, 'snap.json')
    snap = json.load(open(snap_p, encoding='utf-8'))
    ten = snap.get('SNIPER_TEN') or {}
    rows = ten.get('rows') or []
    session = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    if not session or not rows:
        return 'nothing to pin (session %r, rows %d)' % (session, len(rows))
    d = os.path.join(root, 'records')
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, 'sniper-ten-%s.json' % session)
    computed = [str((r or {}).get('sym') or '').upper() for r in rows]
    if os.path.exists(path):
        old = json.load(open(path, encoding='utf-8'))
        stored = old.get('rows') or []
        stored_syms = [str((r or {}).get('sym') or '').upper() for r in stored]
        if stored_syms != computed:
            print('PINNED LIST WINS: computed %s vs stored %s' % (','.join(computed), ','.join(stored_syms)))
        snap['SNIPER_TEN'] = dict(session=session, rule=old.get('rule') or ten.get('rule'),
                                  n=len(stored), rows=stored, pinned=True,
                                  pinned_at=old.get('written_at'))
        json.dump(snap, open(snap_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        return 'pinned from %s (%d rows)' % (os.path.basename(path), len(stored))
    json.dump(dict(session=session, rule=ten.get('rule'), n=len(rows), rows=rows,
                   written_at=str(snap.get('SNIPER_GEN') or '')),
              open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    snap['SNIPER_TEN'] = dict(ten, pinned=True, pinned_at=str(snap.get('SNIPER_GEN') or ''))
    json.dump(snap, open(snap_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return 'pinned (first write for %s): %s' % (session, ','.join(computed))


if __name__ == '__main__':
    print(run(sys.argv[1] if len(sys.argv) > 1 else '.'))
