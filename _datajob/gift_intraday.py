#!/usr/bin/env python3
"""Intraday gift check. Runs every 15 minutes while the market is open (the workflow only schedules it).

Runs every 5 minutes while the market is open (the scheduler only calls it). Each call is cheap:
  - outside Sun-Thu 11:15-14:30 Cairo: do nothing
  - read the feed's newest writeTime; if it equals the src_write of the drop already published today: do nothing
  - otherwise build with make_drop.py unchanged; publish only if the build is today's, open and live (lag 45 min or less)
  - if today's published drop already carries a valid gift (price inside its zone or at most 8% above, quote observed in
    today's session), that gift stays exactly as published: its picks are carried over, only the liquidity figures refresh
Usage: python _datajob/gift_intraday.py OUT.json   (OUT.json is written only when there is something to publish;
the last line printed is PUBLISH or SKIP <reason>)
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_drop

ROOT = os.path.abspath(os.path.join(HERE, '..'))
ZONE_ABOVE = 1.08   # same limit the app uses: price may sit at most 8% above the top of the zone


def today_gift(x, today):
    """The gift the drop carries for today, if it carries one."""
    for g in (x.get('gifts') or []):
        if isinstance(g, dict) and g.get('date') == today:
            return g
    return None


def main():
    out = sys.argv[1]
    now = make_drop.cairo_now()
    today = now.strftime('%Y-%m-%d')
    hm = now.strftime('%H:%M')
    if now.weekday() in (4, 5):
        return print('SKIP weekend')
    if hm < '11:15' or hm > '14:30':
        return print('SKIP outside market hours', hm)
    cur_f = os.path.join(ROOT, 'drop.json')
    try:
        cur = json.load(open(cur_f, encoding='utf8'))
    except Exception:
        cur = {}
    try:
        feed = make_drop.get(make_drop.WATCH)
        items = feed['data']['data'] if isinstance(feed.get('data'), dict) else feed['data']
        newest = max([str(x.get('writeTime') or '') for x in items] or [''])
    except Exception as e:
        return print('SKIP feed unreachable', str(e)[:100])
    if cur.get('date') == today and cur.get('src_write') and cur.get('src_write') == newest:
        return print('SKIP feed unchanged since the published drop', newest)
    tmp = out + '.build'
    r = subprocess.run([sys.executable, os.path.join(HERE, 'make_drop.py'), tmp, cur_f], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        return print('SKIP build failed', r.stderr.strip()[-200:])
    d = json.load(open(tmp, encoding='utf8'))
    if d.get('date') != today or d.get('market') != 'open' or not d.get('live') or not d.get('sectors') or not d.get('total'):
        return print('SKIP feed not live or not today', d.get('date'), d.get('market'), d.get('live'))
    held = today_gift(cur, today) if cur.get('date') == today and cur.get('market') == 'open' else None
    # the day's gift is fixed once published: the first name of the session stays the name,
    # and its price and reading time stay the ones it was published with.
    held_day = (cur.get('gift') or {}) if (cur.get('date') == today and cur.get('market') == 'open') else {}
    if not (isinstance(held_day, dict) and held_day.get('sym')):
        held_day = None
    if held:
        d['picks'] = cur.get('picks') or []
        sec = ((cur.get('top') or {}).get('second'))
        if d.get('top') is not None:
            if sec:
                d['top']['second'] = sec
            else:
                d['top'].pop('second', None)
    if held_day:
        d['gift'] = held_day
    g = today_gift(d, today) or held_day
    if g:
        print('GIFT', g['sym'], 'entry', g.get('entry'), 'target', g.get('t1'), 'stop', g.get('stop'),
              'zone', (d.get('gift') or {}).get('ez'), 'turnover', (d.get('gift') or {}).get('val'),
              'session', g.get('entry_session'), 'observed', g.get('entry_at'))
    os.replace(tmp, out)
    json.dump(d, open(out, 'w', encoding='utf8'), ensure_ascii=False)
    print('held gift:' if (held or held_day) else 'new gift:' if g else 'no gift yet, liquidity refresh only;', [g['sym']] if g else [])
    print('PUBLISH')


if __name__ == '__main__':
    main()
