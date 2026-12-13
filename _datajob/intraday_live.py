#!/usr/bin/env python3
"""Refresh live.json from the feed, next to the intraday drop job.

Never blocks the drop publish: any failure prints LIVE FAIL and exits 0, so the
caller keeps whatever live.json is already published. When the feed build fails
for any reason, the file is rebuilt from the drop.json this same run already
published (same feed rows, same write time), so prices keep moving instead of
freezing because one row could not be checked. Writes live.json only when the
feed actually moved, so the repo gets one commit per real change, not one per
run.

usage: intraday_live.py [live.json]
prints: LIVE PUBLISH <src_write> n=<n> | LIVE SKIP | LIVE FAIL <reason>
"""
import datetime, json, os, subprocess, sys, tempfile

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
        r = subprocess.run([sys.executable, os.path.join(HERE, 'make_live.py'), tmp],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:
        return 'LIVE FAIL build %s' % e
    if r.returncode != 0:
        return 'LIVE FAIL build rc=%d %s' % (r.returncode, (r.stderr or '').strip()[:160])
    try:
        return save(out, json.load(open(tmp, encoding='utf-8')))
    except Exception as e:
        return 'LIVE FAIL parse %s' % e


def from_drop(out):
    """Fallback: rebuild live.json from the drop.json this run already published."""
    try:
        d = json.load(open('drop.json', encoding='utf-8'))
    except Exception as e:
        return 'LIVE FAIL fallback: drop.json unreadable (%s)' % e
    q = d.get('q') or {}
    sw = str(d.get('src_write') or '')
    if not d.get('live') or len(q) < 150 or len(sw) != 12:
        return 'LIVE FAIL fallback: drop not live (live=%r q=%d)' % (d.get('live'), len(q))
    prices = {}
    for sym, pair in q.items():
        try:
            p, pv = float(pair[0]), float(pair[1])
        except Exception:
            continue
        if p > 0 and pv > 0:
            prices[sym + '.CA'] = {'p': p, 'prev': pv, 'chg': round((p - pv) / pv * 100.0, 2)}
    data = {
        'v': 1, 'live': True, 'src_write': sw, 'q': q,
        'at': '%s-%s-%sT%s:%s' % (sw[0:4], sw[4:6], sw[6:8], sw[8:10], sw[10:12]),
        'gen': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M'),
        'status': str(d.get('status') or 'Open'), 'lag': d.get('src_lag_min'),
        'n': len(prices), 'prices': prices, 'gen_src': 'drop',
    }
    sys.path.insert(0, HERE)
    try:
        import verify_live
        prev = None
        try:
            prev = json.load(open(out, encoding='utf-8'))
        except Exception:
            pass
        fails, notes = verify_live.check(data, prev=prev, bars=verify_live.load_bars())
        for m in notes:
            print('fallback gate note: ' + m)
        if fails:
            return 'LIVE FAIL fallback gate: %s' % '; '.join(fails[:3])
    except Exception as e:
        return 'LIVE FAIL fallback gate %s' % e
    return save(out, data)


def main():
    res = from_feed(OUT)
    print(res)
    if res.startswith('LIVE FAIL'):
        print(from_drop(OUT))


if __name__ == '__main__':
    main()
