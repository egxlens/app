#!/usr/bin/env python3
"""Intraday liquidity refresh of drop.json. Runs every 5 minutes while the market is open
(the scheduler only calls it). Each call is cheap:

  - outside Sun-Thu 11:15-14:30 Cairo: do nothing
  - read the feed's newest writeTime; if it equals the src_write of the drop already published
    today: do nothing
  - otherwise build with make_drop.py unchanged; publish only if the build is today's, open and
    live (lag 45 min or less)
  - the gift was removed from the product on 15 December 2026, so nothing here reads, carries or
    writes a gift: any gift-shaped key that ever reaches this point is dropped before publishing

Usage: python _datajob/gift_intraday.py OUT.json   (OUT.json is written only when there is
something to publish; the last line printed is PUBLISH or SKIP <reason>)

The file keeps its old name because the scheduler and the workflow call it by that name.
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_drop

ROOT = os.path.abspath(os.path.join(HERE, '..'))


def strip_gift(d):
    """No gift-shaped key leaves this script: the gift was removed from the product."""
    dropped = []
    for k in list(d.keys()):
        if 'gift' in k.lower():
            d.pop(k, None)
            dropped.append(k)
    return dropped


def main():
    out = sys.argv[1]
    now = make_drop.cairo_now()
    today = now.strftime('%Y-%m-%d')
    hm = now.strftime('%H:%M')
    if now.weekday() in (4, 5):
        return print('SKIP weekend')
    if hm < '11:15' or hm > '14:45':
        return print('SKIP outside market hours', hm)
    post_close = hm > '14:30'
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
    if cur.get('date') == today and cur.get('src_write') and cur.get('src_write') == newest \
            and not (post_close and cur.get('market') == 'open'):
        return print('SKIP feed unchanged since the published drop', newest)
    tmp = out + '.build'
    r = subprocess.run([sys.executable, os.path.join(HERE, 'make_drop.py'), tmp, cur_f], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode != 0:
        return print('SKIP build failed', r.stderr.strip()[-200:])
    d = json.load(open(tmp, encoding='utf8'))
    _sw = str(d.get('src_write') or '')
    _same_day = _sw[:8] == today.replace('-', '')
    if post_close:
        # After the close the card must stop saying the market is open. Accept the closed build
        # for today's session (the feed's last write of the day is the closing one).
        ok = (d.get('date') == today and d.get('market') == 'closed' and _same_day
              and d.get('sectors') and d.get('total'))
        if not ok:
            return print('SKIP closed build not usable', d.get('date'), d.get('market'), _sw)
    elif d.get('date') != today or d.get('market') != 'open' or not d.get('live') or not d.get('sectors') or not d.get('total'):
        return print('SKIP feed not live or not today', d.get('date'), d.get('market'), d.get('live'))
    dropped = strip_gift(d)
    if dropped:
        print('stripped gift keys:', dropped)
    os.replace(tmp, out)
    json.dump(d, open(out, 'w', encoding='utf8'), ensure_ascii=False)
    print('liquidity refresh, no gift;')
    print('PUBLISH')


if __name__ == '__main__':
    main()
