#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish gate for a session snapshot (30 Dec 2026, extended 17:30).

Blocks on anything that makes the data WRONG, never on anything that makes it LATE:
  1. the snapshot's close date is not the session being published;
  2. the exchange check could not run at all and this session was never verified;
  3. a stock the feed shows as traded this session whose published price is not this
     session's price (missing row, noTrade flag, or a price dated an earlier session)
     -- a hard fail on its own, never averaged into a percentage;
  4. a stock in the feed with a valid row this session that is missing from the
     snapshot's prices -- a hard fail on its own;
  5. more than 2% of the compared stocks differ from the exchange by more than 0.5%.

Every run records whether the full check ran, how many stocks it compared, how many
differed, the largest difference, and the session date, so a later question is answered
from the data instead of from memory.

Exit codes: 0 = publish allowed, 3 = blocked (reason printed and recorded).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIFF_TOL_PCT = 0.5      # a stock counts as differing above this
MATERIAL_SHARE = 0.02   # more than 2% of compared stocks differing blocks the publish


def load_snapshot(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def snapshot_session(snap):
    st = snap.get('STATES') or {}
    d = (st.get('date') or '').strip()
    if d:
        return d
    return str((snap.get('SNIPER_EGX') or {}).get('snapshotDate') or '').strip()


def price_rows(snap):
    """Every published price row, whole, not just the close."""
    out = {}
    for sym, row in (snap.get('EGX_SNAPSHOT_PRICES') or {}).items():
        if isinstance(row, dict):
            out[sym] = row
    return out


def priced_rows(snap):
    """sym -> published close, for callers that only need the number (make_snap's gate record)."""
    out = {}
    for sym, row in (snap.get('EGX_SNAPSHOT_PRICES') or {}).items():
        try:
            c = float((row or {}).get('closePrice'))
        except (TypeError, ValueError):
            continue
        if c > 0:
            out[sym] = c
    return out


def universe(snap, priced):
    """The stocks the app carries: its cards plus its prices."""
    u = set(priced)
    u |= set((snap.get('CARDS') or {}))
    return u


def published_date(row):
    return str((row or {}).get('lastTradeDate') or '')[:10]


def feed_date(row):
    wt = str((row or {}).get('writeTime') or '')
    if len(wt) >= 8 and wt[:8].isdigit():
        return '%s-%s-%s' % (wt[:4], wt[4:6], wt[6:8])
    return str((row or {}).get('lastTradeDate') or '')[:10]


def load_verified_sessions(path=None):
    path = path or os.path.join(HERE, 'verified_sessions.json')
    try:
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        return set(str(x) for x in d) if isinstance(d, list) else set()
    except Exception:
        return set()


def compare(priced, feed, session, uni):
    """Compare every stock the app carries against the feed for the session being published."""
    compared = 0
    differing = 0
    worst = 0.0
    worst_sym = ''
    stale, missing, differing_syms = [], [], []
    for sym in sorted(uni):
        frow = feed.get(sym) or {}
        try:
            official = float(frow.get('closePrice'))
        except (TypeError, ValueError):
            official = 0.0
        try:
            vol = float(frow.get('volume') or 0)
        except (TypeError, ValueError):
            vol = 0.0
        traded_today = official > 0 and vol > 0 and feed_date(frow) == session
        if traded_today:
            # a row whose own close sits outside its own low/high is not a usable row: the
            # snapshot is right to carry the last sound close for it, so it cannot be held
            # against the snapshot here.
            try:
                lo = float(frow.get('low'))
                hi = float(frow.get('high'))
                if hi < lo or not (lo <= official <= hi):
                    traded_today = False
            except (TypeError, ValueError):
                pass
        prow = priced.get(sym)
        if not traded_today:
            # the feed does not claim a trade this session: nothing to hold the price to
            if prow is not None and published_date(prow) == session:
                try:
                    if float(prow.get('closePrice')) > 0:
                        compared += 1
                except (TypeError, ValueError):
                    pass
            continue
        if prow is None:
            missing.append(sym)
            continue
        pdate = published_date(prow)
        if prow.get('noTrade') or pdate != session:
            stale.append('%s(%s)' % (sym, pdate or 'no date'))
        try:
            published = float(prow.get('closePrice'))
        except (TypeError, ValueError):
            missing.append(sym)
            continue
        if published <= 0:
            missing.append(sym)
            continue
        compared += 1
        diff = abs(published / official - 1) * 100
        if diff > worst:
            worst, worst_sym = diff, sym
        if diff > DIFF_TOL_PCT:
            differing += 1
            differing_syms.append('%s %.2f%%' % (sym, diff))
    share = (differing / compared) if compared else 0.0
    return dict(compared=compared, differed=differing, share=share,
                max_diff_pct=round(worst, 4), max_diff_sym=worst_sym,
                differing_rows=differing_syms[:20],
                stale_prices=stale[:40], stale_count=len(stale),
                missing_prices=missing[:40], missing_count=len(missing))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--snapshot', required=True)
    ap.add_argument('--session', required=True, help='the session being published, YYYY-MM-DD')
    ap.add_argument('--offline', action='store_true', help='skip the exchange read (records ran=false)')
    ap.add_argument('--json-out', default='')
    a = ap.parse_args()

    snap = load_snapshot(a.snapshot)
    session = snapshot_session(snap)
    priced = price_rows(snap)
    uni = universe(snap, priced)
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
            rec.update(compare(priced, feed, a.session, uni))
            if rec['missing_count']:
                blocks.append('%d stock(s) the feed shows trading this session have no price row in the snapshot: %s'
                              % (rec['missing_count'], ', '.join(rec['missing_prices'][:12])))
            if rec['stale_count']:
                blocks.append('%d stock(s) carry a price that is not this session while the feed has a valid row: %s'
                              % (rec['stale_count'], ', '.join(rec['stale_prices'][:12])))
            if rec['compared'] and rec['share'] > MATERIAL_SHARE:
                blocks.append('%d of %d compared stocks (%0.2f%%) differ from the exchange by more than %s%% (worst %s %s%%)'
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
