#!/usr/bin/env python3
"""Cross-session sweep state.

A swept-and-reclaimed name stays live for three sessions and dies when it closes
under its sweep low or back under the level. Called from make_snap:

    out['SWEEP'] = sweep_state.update(prev_sweep, plans, prices, session_date)
"""
MAX_SESSIONS = 3


def _f(x):
    try:
        v = float(x)
        return v if v == v else None
    except Exception:
        return None


def update(prev, plans, prices, date, max_sessions=MAX_SESSIONS):
    prev = prev or {}
    ps = prev.get('s') or {}
    out = {}
    for sym, plan in (plans or {}).items():
        if not isinstance(plan, (list, tuple)) or len(plan) < 2:
            continue
        lvl = _f(plan[1])
        if not lvl or lvl <= 0:
            continue
        px = (prices or {}).get(sym) or {}
        lo, cl = _f(px.get('low')), _f(px.get('closePrice'))
        if lo is None or cl is None or lo <= 0 or cl <= 0:
            continue
        old = ps.get(sym) or None
        rec = None
        if lo < lvl * 0.999 and cl > lvl:
            rec = {'low': lo, 'd': date, 'n': 1}
        elif old and old.get('d') == date:
            rec = {'low': _f(old.get('low')) or lo, 'd': date, 'n': int(old.get('n') or 1)}
        elif old and prev.get('date') == date:
            rec = {'low': _f(old.get('low')) or lo, 'd': old.get('d'), 'n': int(old.get('n') or 1)}
        elif old:
            n = int(old.get('n') or 1) + 1
            low0 = _f(old.get('low')) or lo
            if n <= max_sessions and cl > lvl and cl >= low0:
                rec = {'low': low0, 'd': old.get('d'), 'n': n}
        if rec:
            out[sym] = rec
    return {'date': date, 's': out}
