# -*- coding: utf-8 -*-
"""Gift ledger carried inside drop.json as `gifts`. Entries are added once and never deleted.

entry  = the quote observed when the gift was published (px, time, session)
t1     = the plan's first target (PLANS plan[2], the number the app shows)
stop   = the bottom of the entry zone (ez[0]): the support broke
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


def valid(p, date):
    try:
        ez, px = p.get('ez'), p.get('px')
        return bool(ez and px and ez[0] <= px <= ez[1] * ZONE_ABOVE and str(p.get('session') or '')[:10] == date
                    and str(p.get('obs_at') or '')[:10] == date)
    except Exception:
        return False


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
        picks = list(d.get('picks') or []) + list(((d.get('top') or {}).get('second') or {}).get('picks') or [])
        for p in picks:
            if not valid(p, today):
                continue
            pl = ((snap.get('PLANS') or {}).get('plans') or {}).get(p['sym']) or {}
            plan = pl.get('spec') or pl.get('swing') or pl.get('inv')
            if not plan or len(plan) < 3 or not plan[2] or plan[2] <= p['px'] or p['ez'][0] >= p['px']:
                continue
            gifts.append({'sym': p['sym'], 'name': p.get('name'), 'date': today, 'entry': p['px'],
                          'entry_at': p.get('obs_at'), 'entry_session': p.get('session'),
                          't1': plan[2], 'stop': p['ez'][0], 'status': 'open'})
            break
    return gifts
