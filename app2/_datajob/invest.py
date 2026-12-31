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
    preview = '--preview' in args
    prices = _prices(snap)
    changed = []
    for bl in (j.get('blocks') or []):
        if str(bl.get('id')) == 'watch':
            continue  # للعرض مش للمحفظة
        for r in (bl.get('rows') or []):
            px = prices.get(r.get('sym'))
            if not px:
                continue
            r['last_price'] = px
            r['last_date'] = session
            _card = (snap.get('CARDS') or {}).get(r.get('sym')) or {}
            entry = _card.get('e') or _entry_of(r)
            if entry:
                r['entry_ref'] = round(entry, 4)
                r['pnl_pct'] = round((px / entry - 1) * 100, 2)
            stop = (float(r['invalid_under']) if r.get('invalid_under') else (_card.get('s') or r.get('stop')))
            if stop:
                r['stop_used'] = stop
            if r.get('status') in ('target', 'stopped', 'تم الهدف', 'وقف'):
                continue
            tn, tf = r.get('t_near'), r.get('t_far')
            if tn and px >= float(tn):
                r['status'], r['closed'], r['close_price'] = 'target', session, px
                changed.append((r['sym'], 'target', px))
            elif stop and px <= float(stop):
                r['status'], r['closed'], r['close_price'] = 'stopped', session, px
                changed.append((r['sym'], 'stopped', px))
    j['session'] = session
    out = os.path.join(ROOT, 'invest.preview.json') if preview else f
    json.dump(j, open(out, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('session', session, 'changed', changed, '->', os.path.basename(out))


def _zone(r):
    """lo, hi from the row's own numbers: zone_lo/zone_hi, else parsed from «275 – 279»."""
    lo, hi = r.get('zone_lo'), r.get('zone_hi')
    if lo is None or hi is None:
        txt = str(r.get('zone_txt') or '').replace('\u2066', '').replace('\u2069', '').replace(',', '.')
        parts = [x for x in txt.replace('–', '-').split('-') if x.strip()]
        try:
            lo = float(parts[0].strip())
            hi = float(parts[1].strip()) if len(parts) > 1 else lo
        except Exception:
            return None, None
    try:
        return float(lo), float(hi)
    except Exception:
        return None, None


def _entry_of(r):
    lo, hi = _zone(r)
    if lo and hi:
        return (lo + hi) / 2.0
    return r.get('price')


def _stop_of(r):
    """The stop comes from numbers already in the row, never from opinion:
    the platform's own invalid_under when the row has it, else the support the row's
    own reason names (دعم X), else a tenth of a percent under the zone floor."""
    if r.get('stop'):
        return float(r['stop'])
    if r.get('invalid_under'):
        return float(r['invalid_under'])
    import re as _re
    m = _re.search(r'دعم\s*([0-9]+(?:[.,][0-9]+)?)', str(r.get('reason') or ''))
    if m:
        return round(float(m.group(1).replace(',', '.')) * 0.999, 3)
    lo, hi = _zone(r)
    if lo:
        return round(lo * 0.999, 3)
    return None


if __name__ == '__main__':
    main()
