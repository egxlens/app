#!/usr/bin/env python3
"""Intraday gift check. Runs every 15 minutes while the market is open (the workflow only schedules it).

Same rules as the 11:00 drop: it calls make_drop.py unchanged. It only decides whether the result may replace drop.json:
  - outside Sun-Thu 11:15-14:30 Cairo: do nothing
  - today's drop.json already carries a valid gift (price inside its entry zone, or at most 8% above it,
    quote observed in today's session): do nothing, the check stops for the day
  - otherwise build; publish only if the new build is today's, open, live, and has a valid gift
Usage: python _datajob/gift_intraday.py OUT.json   (OUT.json is written only when there is something to publish;
the last line printed is PUBLISH or SKIP <reason>)
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_drop

ROOT = os.path.abspath(os.path.join(HERE, '..'))
ZONE_ABOVE = 1.08   # same limit the app uses: price may sit at most 8% above the top of the zone


def valid(p, d):
    try:
        ez, px = p.get('ez'), p.get('px')
        if not ez or not px or not (ez[0] <= px <= ez[1] * ZONE_ABOVE):
            return False
        if str(p.get('session') or '')[:10] != d.get('date'):
            return False
        return str(p.get('obs_at') or '')[:10] == d.get('date')
    except Exception:
        return False


def gifts(d):
    ps = list(d.get('picks') or []) + list(((d.get('top') or {}).get('second') or {}).get('picks') or [])
    return [p for p in ps if valid(p, d)]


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
    if cur.get('date') == today and cur.get('market') == 'open' and gifts(cur):
        return print('SKIP a gift is already published today:', [p['sym'] for p in gifts(cur)])
    tmp = out + '.build'
    r = subprocess.run([sys.executable, os.path.join(HERE, 'make_drop.py'), tmp, cur_f], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        return print('SKIP build failed', r.stderr.strip()[-200:])
    d = json.load(open(tmp, encoding='utf8'))
    if d.get('date') != today or d.get('market') != 'open' or not d.get('live') or not d.get('sectors') or not d.get('total'):
        return print('SKIP feed not live or not today', d.get('date'), d.get('market'), d.get('live'))
    g = gifts(d)
    if not g:
        return print('SKIP no stock inside its zone yet; picks:',
                     [(p.get('sym'), p.get('px'), p.get('ez')) for p in d.get('picks') or []])
    for p in g:
        print('GIFT', p['sym'], 'price', p.get('px'), 'zone', p.get('ez'), 'change today', p.get('chg'),
              'turnover', p.get('val'), 'ratio', p.get('ratio'), 'session', p.get('session'), 'observed', p.get('obs_at'))
    os.replace(tmp, out)
    print('PUBLISH')


if __name__ == '__main__':
    main()
