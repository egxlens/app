#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Imported daily history for symbols the app has no bars for.

A newly listed stock has no Yahoo series, so bars.json carries nothing for it and
every rule that needs a ladder says "not enough history". ext_hist.json holds a
checked daily series for those symbols, with its source and the cross-check that
was done against our own snapshot before it was written here. It is never merged
into bars.json: the app's own chart and card stay exactly as they are.

Only high/low/close are used (the zone, the ladder and the plan rules never read
open); the source leaves open null on the rows where it only repeated the previous
close.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, 'ext_hist.json')
NEED = 30          # the zone rule's lookback
MIN_WIDTH = 1.005  # the zone's minimum width


def load():
    try:
        d = json.load(open(PATH, encoding='utf-8'))
        return d.get('symbols') or {}
    except Exception:
        return {}


def rows(sym):
    """[{'d','o','h','l','c','v'}] oldest first, high/low/close only guaranteed."""
    s = load().get(sym) or {}
    out = []
    for b in (s.get('bars') or []):
        if not isinstance(b, list) or len(b) < 5:
            continue
        d, o, h, l, c = b[0], b[1], b[2], b[3], b[4]
        if h is None or l is None or c is None:
            continue
        try:
            out.append({'d': str(d), 'o': o, 'h': float(h), 'l': float(l), 'c': float(c),
                        'v': (b[5] if len(b) > 5 else None)})
        except (TypeError, ValueError):
            continue
    out.sort(key=lambda r: r['d'])
    return out


def scan_bars(sym):
    """the same shape scan_sniper.fetch() returns, so the existing rules accept it"""
    return [{'t': 0, 'o': r['o'], 'h': r['h'], 'l': r['l'], 'c': r['c'], 'v': r['v']} for r in rows(sym)]


def zone(sym, session=None, last_row=None):
    """the pipeline's entry zone, from the imported rows: min low of the last 30
    sessions up to the lower of (20-session average close, that low + 3%).

    When the import stops before the session the app is on, that session's own
    snapshot row is appended first, so the zone always ends on the session it is
    published for (the same bar the publish gate appends when it recomputes)."""
    r = rows(sym)
    if session and last_row and (not r or r[-1]['d'] < str(session)[:10]):
        try:
            if last_row.get('high') is not None and last_row.get('low') is not None and last_row.get('closePrice') is not None:
                r = r + [{'d': str(session)[:10], 'o': last_row.get('openPrice'),
                          'h': float(last_row['high']), 'l': float(last_row['low']),
                          'c': float(last_row['closePrice']), 'v': last_row.get('volume')}]
        except (TypeError, ValueError):
            pass
    if len(r) < NEED:
        return None
    lo = min(x['l'] for x in r[-NEED:])
    av = sum(x['c'] for x in r[-20:]) / 20.0
    hi = min(av, lo * 1.03)
    if not (lo > 0) or not (hi >= lo * MIN_WIDTH):
        return None
    return round(lo, 4), round(hi, 4)


def name_ar(sym):
    return (load().get(sym) or {}).get('name_ar') or ''
