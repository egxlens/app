#!/usr/bin/env python3
"""Refresh live.json from the feed, next to the intraday drop job.

This is the publisher for live.json: the same intraday job that refreshes
drop.json runs it, every five minutes, so no scheduled workflow is needed. It
never blocks the drop publish: any failure prints LIVE FAIL and exits 0, so the
caller keeps whatever live.json is already published, and a failed feed build
is retried once before that verdict. Writes live.json only when the feed
actually moved, so the repo gets one commit per real change, not one per run.

usage: intraday_live.py [live.json]
prints: LIVE PUBLISH <src_write> n=<n> | LIVE SKIP | LIVE FAIL <reason>
"""
import json, os, subprocess, sys, tempfile

OUT = sys.argv[1] if len(sys.argv) > 1 else 'live.json'
HERE = os.path.dirname(os.path.abspath(__file__))


def save(out, new):
    n = int(new.get('n') or 0)
    stamp = str(new.get('src_write') or '')
    if n < 150 or len(stamp) != 12:
        return 'LIVE FAIL thin file n=%d stamp=%s' % (n, stamp)
    old = {}
    try:
        old = json.load(open(out, encoding='utf-8'))
    except Exception:
        pass
    if str(old.get('src_write') or '') == stamp and int(old.get('n') or 0) == n:
        return 'LIVE SKIP %s n=%d' % (stamp, n)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(new, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    return 'LIVE PUBLISH %s n=%d' % (stamp, n)


def from_feed(out):
    tmp = os.path.join(tempfile.gettempdir(), 'live_intraday.json')
    try:
        os.remove(tmp)          # never let an older build stand in for this one
    except OSError:
        pass
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'make_live.py'), tmp],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:
        return 'LIVE FAIL build %s' % e
    if r.returncode != 0:
        return 'LIVE FAIL build rc=%d %s' % (r.returncode, (r.stderr or '').strip()[:160])
    if 'skipped: market closed' in (r.stdout or ''):
        return 'LIVE SKIP market closed'
    if not os.path.exists(tmp):
        return 'LIVE FAIL build wrote nothing'
    try:
        return save(out, json.load(open(tmp, encoding='utf-8')))
    except Exception as e:
        return 'LIVE FAIL parse %s' % e


def main():
    res = from_feed(OUT)
    if res.startswith('LIVE FAIL'):
        print('retry after: ' + res)
        res = from_feed(OUT)
    print(res)


if __name__ == '__main__':
    main()
