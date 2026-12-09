# -*- coding: utf-8 -*-
"""Gift ledger carried inside drop.json as `gifts`. Entries are added once and never deleted.

entry  = the quote observed when the gift was published (px, time, session)
t1     = the plan's second target (spec[3], else swing[3] or swing[2]): the number the app shows
stop   = the plan's stop (spec[1]), just below the entry
Closing is judged on the official session CLOSE only (snap.json rows of the last full session):
  close >= t1  -> status 'target';  close <= stop -> status 'stop'.  Whichever comes first ends the gift.
One gift per trading day, the first valid pick of the day.
"""
import json, os

ZONE_ABOVE = 1.08


def _snap():
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (os.path.join(here, '..'), here, os.getcwd()):
        f = os.path.join(base, 'snap.json')
        if os.path.exists(f):
            try:
                return json.load(open(f, encoding='utf8'))
            except Exception:
                return {}
    return {}


def _full_session(snap, D):
    rows = [v for v in (snap.get('EGX_SNAPSHOT_PRICES') or {}).values()
            if isinstance(v, dict) and str(v.get('lastTradeDate') or '')[:10] == D]
    wts = [str(v.get('writeTime') or '') for v in rows]
    return bool(rows) and min(wts)[8:12] >= '1430'


def update(prev_gifts, d, today, snap=None):
    snap = snap if snap is not None else _snap()
    gifts = [dict(g) for g in (prev_gifts or []) if isinstance(g, dict)]
    D = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    P = snap.get('EGX_SNAPSHOT_PRICES') or {}
    if D and _full_session(snap, D):
        for g in gifts:
            if g.get('status') != 'open' or str(g.get('date')) > D or str(g.get('checked') or '') >= D:
                continue
            r = P.get(g.get('sym')) or {}
            c = r.get('closePrice')
            if str(r.get('lastTradeDate') or '')[:10] != D or not isinstance(c, (int, float)) or c <= 0:
                continue
            g['checked'] = D
            if c <= g['stop']:
                g.update(status='stop', closed_session=D, closed_close=c)
            elif c >= g['t1']:
                g.update(status='target', closed_session=D, closed_close=c)
    if d.get('date') == today and d.get('market') == 'open' and not any(g.get('date') == today for g in gifts):
        g = d.get('gift') or {}
        if g.get('sym') and g.get('px') and g.get('stop') and g.get('target') and float(g['stop']) < float(g['px']) < float(g['target']):
            gifts.append({'sym': g['sym'], 'name': g.get('name'), 'sector': g.get('sector'), 'date': today,
                          'entry': g['px'], 'entry_at': g.get('obs_at'), 'entry_session': g.get('session'),
                          't1': g['target'], 'stop': g['stop'], 'status': 'open'})
    return gifts
