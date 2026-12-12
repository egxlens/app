#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Guard the breadth counts: one session label, one row set.

Ahmed's rule: the numbers must be right, 100%. Breadth (up / down / flat and the
traded count) is the easiest number on the site to get wrong, because snap.json
keeps every symbol it knows about, including rows whose last trade is an earlier
session. Counting all of them mixes sessions: on 2026-12-10 that gives 225 rows
99/102/24, while the session itself is 188 rows 85/84/19.

So every breadth number must come from the row set of the session it is labelled
with: rows whose lastTradeDate is that session. This script recomputes both sets,
prints them, and fails when a published or rendered breadth count cannot be
derived from the session row set.

usage
  verify_breadth.py [snap.json]                 # report both sets, fail on a mixed snapshot
  verify_breadth.py snap.json --expect "188 85 84 19"
                                                # also require a screen's numbers to match
  verify_breadth.py snap.json --feed            # also re-read the official feed (network)
exit 0 = every breadth number traces to the session row set, 1 = it does not.
"""
import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))

BREADTH_KEYS = ('M', 'BREADTH', 'MARKET', 'BREADTH_TODAY', 'SESSION_BREADTH')


def breadth(rows):
    up = sum(1 for r in rows if (r.get('closePrice') or 0) > (r.get('prevClose') or 0))
    dn = sum(1 for r in rows if (r.get('closePrice') or 0) < (r.get('prevClose') or 0))
    return {'traded': len(rows), 'up': up, 'down': dn, 'flat': len(rows) - up - dn}


def parse_expect(text):
    parts = [p for p in str(text).replace('/', ' ').replace(',', ' ').split() if p]
    nums = [int(p) for p in parts]
    if len(nums) == 4:
        return dict(zip(('traded', 'up', 'down', 'flat'), nums))
    if len(nums) == 3:
        return dict(zip(('up', 'down', 'flat'), nums))
    raise SystemExit('--expect needs 3 numbers (up down flat) or 4 (traded up down flat)')


def main(argv):
    args = [a for a in argv[1:] if not a.startswith('--')]
    opts = {}
    for i, a in enumerate(argv[1:]):
        if a.startswith('--') and '=' in a:
            k, v = a[2:].split('=', 1)
            opts[k] = v
        elif a in ('--session', '--expect'):
            opts[a[2:]] = argv[1:][i + 1] if i + 1 < len(argv[1:]) else ''
    snap_path = args[0] if args else os.path.join(here, '..', 'snap.json')
    want_feed = '--feed' in argv

    problems = []
    try:
        snap = json.load(open(snap_path, encoding='utf-8'))
    except Exception as e:
        print(json.dumps({'ok': False, 'reason': 'cannot read %s: %s' % (snap_path, e)}))
        return 1

    session = str(opts.get('session') or snap.get('SNIPER_LAST_DATE') or '')[:10]
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    if not session:
        problems.append('snap.json carries no session date, so no breadth count can be labelled')
    if not px:
        problems.append('EGX_SNAPSHOT_PRICES is empty')

    dated = {}
    for sym, row in px.items():
        d = str(row.get('lastTradeDate') or '')[:10]
        if not d:
            problems.append('%s has no lastTradeDate' % sym)
            continue
        if session and d > session:
            problems.append('%s is dated %s, after the session %s' % (sym, d, session))
        dated[sym] = d

    session_rows = [px[s] for s, d in dated.items() if d == session and not px[s].get('carried')]
    all_rows = list(px.values())
    if not session_rows:
        problems.append('no row carries the session %s' % session)
    b_session = breadth(session_rows)
    b_all = breadth(all_rows)
    stale = len(all_rows) - len(session_rows)

    # any breadth number the snapshot itself publishes must be the session set
    embedded = []
    for key in BREADTH_KEYS:
        block = snap.get(key)
        if not isinstance(block, dict):
            continue
        for f in ('traded', 'up', 'down', 'flat'):
            if isinstance(block.get(f), (int, float)) and not isinstance(block.get(f), bool):
                embedded.append((key + '.' + f, int(block[f]), b_session[f]))

    for label, got, want in embedded:
        if got != want:
            problems.append('%s is %s but the %s row set gives %s' % (label, got, session, want))

    expect = None
    if 'expect' in opts and opts['expect']:
        expect = parse_expect(opts['expect'])
        for f, got in expect.items():
            if got != b_session[f]:
                problems.append('the screen shows %s %s, the %s row set gives %s' % (f, got, session, b_session[f]))

    feed_b = None
    if want_feed:
        try:
            sys.path.insert(0, here)
            import scan_sniper as scan
            feed = scan.egx_market_watch() or {}
            rows = [r for r in feed.values()
                    if str(r.get('lastTradeDate') or '')[:10] == session and (r.get('trades') or 0) > 0]
            feed_b = breadth(rows)
            if rows and feed_b != b_session:
                problems.append('the official feed gives %s for %s, the published rows give %s'
                                % (feed_b, session, b_session))
        except Exception as e:
            problems.append('could not re-read the official feed: %s' % e)

    report = {
        'ok': not problems,
        'session': session,
        'session_set': b_session,
        'all_rows': b_all,
        'stale_rows': stale,
        'expect': expect,
        'feed': feed_b,
        'problems': problems,
    }
    print(json.dumps(report, ensure_ascii=False))
    if problems:
        for p in problems:
            print('  ! ' + p)
        print('a breadth count that mixes sessions may not be published or shown')
        return 1
    if stale:
        print('  note: %d of %d rows are from earlier sessions and are excluded from breadth'
              % (stale, len(all_rows)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
