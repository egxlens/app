#!/usr/bin/env python3
"""Refresh live.json from the feed, next to the intraday drop job.

Never blocks the drop publish: any failure prints LIVE FAIL and exits 0, so the
caller keeps whatever live.json is already published. Writes live.json only when
the feed actually moved, so the repo gets one commit per real change, not one per
run.

usage: intraday_live.py [live.json]
prints: LIVE PUBLISH <src_write> n=<n> | LIVE SKIP | LIVE FAIL <reason>
"""
import json, os, subprocess, sys, tempfile

OUT = sys.argv[1] if len(sys.argv) > 1 else 'live.json'
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    tmp = os.path.join(tempfile.gettempdir(), 'live_intraday.json')
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'make_live.py'), tmp],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:
        print('LIVE FAIL build %s' % e)
        return
    if r.returncode != 0:
        print('LIVE FAIL build rc=%d %s' % (r.returncode, (r.stderr or '').strip()[:160]))
        return
    try:
        new = json.load(open(tmp, encoding='utf-8'))
    except Exception as e:
        print('LIVE FAIL parse %s' % e)
        return
    n = int(new.get('n') or 0)
    stamp = str(new.get('src_write') or '')
    if n < 150 or len(stamp) != 12:
        print('LIVE FAIL thin file n=%d stamp=%s' % (n, stamp))
        return
    old = {}
    try:
        old = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        pass
    if str(old.get('src_write') or '') == stamp and int(old.get('n') or 0) == n:
        print('LIVE SKIP %s n=%d' % (stamp, n))
        return
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(new, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print('LIVE PUBLISH %s n=%d' % (stamp, n))


if __name__ == '__main__':
    main()
