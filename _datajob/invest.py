#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""محفظة استثمارية: the platform's investment list, one row per stock, pinned.

The rule (Ahmed, 10 December 2026): a trade keeps its date and is not re-priced
every session. A row leaves the list only when it reaches its target or its stop,
and a new row is added only when a new setup appears.

What this script does:
  * reads invest.json (the pinned list) and snap.json (the app's own snapshot)
  * updates each open row's status from the app's own close: target reached,
    stopped out, or still open, with the session it happened on
  * never recomputes entry/target/stop: those are frozen when the row is added,
    taken from the stock page's own investment-horizon plan
  * --seed builds the list once from a captured seed file

Usage:
  python3 _datajob/invest.py                # status pass, prints what changed
  python3 _datajob/invest.py --seed f.json  # build invest.json from a seed
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
CASH_PCT = 20.0          # the lecture-8 rule keeps 20% in cash
MAX_WEIGHT = 20.0        # and never puts more than 20% in one name


def _snap():
    for base in (ROOT, HERE, os.getcwd()):
        f = os.path.join(base, 'snap.json')
        if os.path.exists(f):
            return json.load(open(f, encoding='utf8'))
    return {}


def _prices(snap):
    out = {}
    for sym, row in (snap.get('EGX_SNAPSHOT_PRICES') or {}).items():
        try:
            out[str(sym).upper()] = float(row.get('closePrice') or 0)
        except (TypeError, ValueError, AttributeError):
            pass
    return out


def _score(row):
    """The lecture-8 ceiling: 10% at support/resistance, +5 with a price-action
    pattern, +5 more when the app's own trend is up. Capped at 20%."""
    s = 10.0
    if row.get('pattern'):
        s += 5.0
    if row.get('trend') == 2:
        s += 5.0
    return min(s, MAX_WEIGHT)


def weights(rows):
    """Suggested weights as a share of capital, scaled so the whole list holds
    CASH_PCT in cash and the rest is split by the lecture-8 ceiling."""
    live = [r for r in rows if r.get('status') == 'open']
    tot = sum(_score(r) for r in live) or 1.0
    room = 100.0 - CASH_PCT
    for r in rows:
        r['weight'] = None
    for r in live:
        r['weight'] = round(room * _score(r) / tot, 1)
    if live:
        drift = round(room - sum(r['weight'] for r in live), 1)
        if drift:
            live[0]['weight'] = round(live[0]['weight'] + drift, 1)
    return rows


def status_pass(rows, prices, session):
    changed = []
    for r in rows:
        if r.get('status') != 'open':
            continue
        px = prices.get(r['sym'])
        if not px:
            continue
        r['last_price'] = px
        if px >= float(r['t1']):
            r['status'], r['closed'], r['close_price'] = 'target', session, px
            changed.append((r['sym'], 'target', px))
        elif px <= float(r['stop']):
            r['status'], r['closed'], r['close_price'] = 'stopped', session, px
            changed.append((r['sym'], 'stopped', px))
    return changed


def main():
    args = sys.argv[1:]
    snap = _snap()
    session = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    if args and args[0] == '--seed':
        seed = json.load(open(args[1], encoding='utf8'))
        rows = seed['rows']
        weights(rows)
        out = {'v': 1, 'added': seed['added'], 'session': session,
               'cash_pct': CASH_PCT, 'max_weight': MAX_WEIGHT,
               'note': seed.get('note') or '', 'rows': rows}
        json.dump(out, open(os.path.join(ROOT, 'invest.json'), 'w', encoding='utf8'),
                  ensure_ascii=False, indent=1)
        print('seeded', len(rows), 'rows ->', os.path.join(ROOT, 'invest.json'))
        return
    f = os.path.join(ROOT, 'invest.json')
    j = json.load(open(f, encoding='utf8'))
    changed = status_pass(j['rows'], _prices(snap), session)
    weights(j['rows'])
    j['session'] = session
    json.dump(j, open(f, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('session', session, 'changed', changed)


if __name__ == '__main__':
    main()
