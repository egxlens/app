#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish gate for a session snapshot (design agreed 30 Dec 2026).

Blocks only on things that make the data WRONG, never on things that make it LATE:
  1. the snapshot's close date is not the session being published;
  2. the exchange check could not run at all and this session was never verified;
  3. more than 2% of the priced stocks differ from the exchange feed by more than 0.5%.
Anything smaller publishes, and the measured numbers are written into the record.

Every run records: whether the full check ran, how many stocks it compared, how many
differed, the largest difference, and the session date — so a later question can be
answered from the data instead of from memory.

Exit codes: 0 = publish allowed, 3 = blocked (reason printed and recorded).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIFF_TOL_PCT = 0.5      # a stock counts as differing above this
MATERIAL_SHARE = 0.02   # more than 2% of priced stocks differing blocks the publish


def load_snapshot(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def snapshot_session(snap):
    st = snap.get('STATES') or {}
    d = (st.get('date') or '').strip()
    if d:
        return d
    return str((snap.get('SNIPER_EGX') or {}).get('snapshotDate') or '').strip()


def priced_rows(snap):
    out = {}
    for sym, row in (snap.get('EGX_SNAPSHOT_PRICES') or {}).items():
        try:
            c = float((row or {}).get('closePrice'))
        except (TypeError, ValueError):
            continue
        if c > 0:
            out[sym] = c
    return out


def load_verified_sessions(path=None):
    path = path or os.path.join(HERE, 'verified_sessions.json')
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        return set(str(x) for x in d) if isinstance(d, list) else set()
    except Exception:
        return set()


def compare(priced, feed):
    compared = 0
    differing = 0
    worst = 0.0
    worst_sym = ''
    for sym, published in priced.items():
        row = feed.get(sym)
        if not row:
            continue
        try:
            official = float(row.get('closePrice'))
        except (TypeError, ValueError):
            continue
        if official <= 0:
            continue
        compared += 1
        diff = abs(published / official - 1) * 100
        if diff > worst:
            worst, worst_sym = diff, sym
        if diff > DIFF_TOL_PCT:
            differing += 1
    share = (differing / compared) if compared else 0.0
    return dict(compared=compared, differed=differing, share=share,
                max_diff_pct=round(worst, 4), max_diff_sym=worst_sym)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--snapshot', required=True)
    ap.add_argument('--session', required=True, help='the session being published, YYYY-MM-DD')
    ap.add_argument('--offline', action='store_true', help='skip the exchange read (records ran=false)')
    ap.add_argument('--json-out', default='')
    a = ap.parse_args()

    snap = load_snapshot(a.snapshot)
    session = snapshot_session(snap)
    priced = priced_rows(snap)
    rec = dict(session=session, publishing=a.session, ran=False, compared=0,
               differed=0, max_diff_pct=None, max_diff_sym=None, blocked_by='', verified=False)

    blocks = []
    if session != a.session:
        blocks.append('snapshot session %r is not the session being published %r' % (session, a.session))

    if not a.offline:
        try:
            import scan_sniper as scan
            feed = scan.egx_market_watch()
        except Exception as e:  # noqa: BLE001
            feed = None
            rec['feed_error'] = str(e)[:200]
        if feed:
            rec['ran'] = True
            rec.update(compare(priced, feed))
            if rec['compared'] and rec['share'] > MATERIAL_SHARE:
                blocks.append('%d of %d priced stocks (%0.2f%%) differ from the exchange by more than %s%% (worst %s %s%%)'
                              % (rec['differed'], rec['compared'], rec['share'] * 100, DIFF_TOL_PCT,
                                 rec['max_diff_sym'], rec['max_diff_pct']))
        else:
            rec['feed_error'] = rec.get('feed_error') or 'the exchange feed returned nothing'

    if not rec['ran']:
        s8 = session.replace('-', '')
        rec['verified'] = s8 in load_verified_sessions()
        if not rec['verified']:
            blocks.append('the exchange check could not run and session %s was never verified' % session)

    if rec['ran'] and not blocks:
        rec['verified'] = True
    if blocks:
        rec['blocked_by'] = ' | '.join(blocks)

    print(json.dumps(rec, ensure_ascii=False))
    if a.json_out:
        with open(a.json_out, 'w', encoding='utf-8') as f:
            json.dump(rec, f, ensure_ascii=False)
    return 3 if blocks else 0


if __name__ == '__main__':
    sys.exit(main())
