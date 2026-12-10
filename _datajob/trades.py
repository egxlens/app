#!/usr/bin/env python3
"""Frozen trade ledger.

Ahmed's rule (2026-12-10): a trade is written once, labelled with the session it
was issued for, and its entry/stop/targets never change while it runs. It ends
only when the session's high reaches target 1 or its low reaches the stop; then
it moves to the closed slot and a new trade may open on the NEXT session when a
signal exists. The last closed trade and the running one are both shown, each
with its own date and status.

Shape written into snap.json:

    TRADES = {
      'date': 'YYYY-MM-DD',            # session the ledger was last evaluated on
      'a': {SYM: rec},                 # running trade (frozen numbers)
      'o': {SYM: rec},                 # last closed trade
    }
    rec = {'d': issue session, 'e': entry, 's': stop, 't1': .., 't2': ..,
           'b': bucket, 'st': 'open'|'tgt'|'stp', 'cd': close session}

`update` is pure: give it the previous ledger, this session's plans, the
session's prices and its date, and it returns the next ledger. No clock, no
state on disk, so a re-run on the same session changes nothing.
"""
STATUS_OPEN = 'open'
STATUS_TARGET = 'tgt'
STATUS_STOP = 'stp'


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except Exception:
        return None


def _plan_of(plans, sym):
    """The session plan the app would show: the pick's bucket, else spec/swing/inv."""
    p = (plans or {}).get(sym)
    if not isinstance(p, dict):
        return None, None
    for b in ('spec', 'swing', 'inv'):
        v = p.get(b)
        if isinstance(v, (list, tuple)) and len(v) >= 3:
            e, s, t1 = _f(v[0]), _f(v[1]), _f(v[2])
            t2 = _f(v[3]) if len(v) > 3 else None
            if e and s and t1 and s <= e < t1:
                return b, (e, s, t1, t2)
    return None, None


def _rec(d, e, s, t1, t2, b, st=STATUS_OPEN, cd=None):
    r = {'d': d, 'e': e, 's': s, 't1': t1, 't2': t2, 'b': b, 'st': st}
    if cd:
        r['cd'] = cd
    return r


def update(prev, plans, prices, date, buckets=None):
    """One session step. `buckets` maps sym -> the bucket the pick was made on."""
    prev = prev or {}
    act = dict(prev.get('a') or {})
    old = dict(prev.get('o') or {})
    same = prev.get('date') == date
    prices = prices or {}
    syms = set(act) | set((plans or {}))
    for sym in syms:
        px = prices.get(sym) or {}
        hi, lo = _f(px.get('high')), _f(px.get('low'))
        cur = act.get(sym)
        if cur:
            # the numbers are frozen: only the outcome is read off this session
            if hi is not None and hi >= cur['t1']:
                old[sym] = dict(cur, st=STATUS_TARGET, cd=date)
                act.pop(sym, None)
            elif lo is not None and lo <= cur['s']:
                old[sym] = dict(cur, st=STATUS_STOP, cd=date)
                act.pop(sym, None)
            continue
        if same:
            continue  # a re-run of the same session never opens a second trade
        last = old.get(sym)
        if last and last.get('cd') == date:
            continue  # the trade closed today: the next one waits for the next session
        b, lv = _plan_of(plans, sym)
        if not lv:
            continue
        want = (buckets or {}).get(sym)
        if want and want != b:
            alt = (plans.get(sym) or {}).get(want)
            if isinstance(alt, (list, tuple)) and len(alt) >= 3:
                e, s, t1 = _f(alt[0]), _f(alt[1]), _f(alt[2])
                if e and s and t1 and s <= e < t1:
                    b, lv = want, (e, s, t1, _f(alt[3]) if len(alt) > 3 else None)
        act[sym] = _rec(date, lv[0], lv[1], lv[2], lv[3], b)
    return {'date': date, 'a': act, 'o': old}
