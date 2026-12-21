"""One plan per stock, course rules only.

Rebuilds STATES / PLANS / PLANS_HIST from hist/ with the course rules
(breakout + confirm candle, stop under the first support, target before the
nearest resistance, target >= 1.5x risk), adds the pinned manual plans, drops
every ATR-based scan card from the sniper and keeps the watch list (names only,
no numbers). Called from make_snap.py; a failure here must never block the snap.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _hist_bars(root):
    import course_plan
    r = root.rstrip('/')
    if os.path.basename(r) == 'hist':
        r = os.path.dirname(r)
    return course_plan.load(r)


def apply(out, root):
    sys.path.insert(0, HERE)
    import course_plan
    bars = _hist_bars(root)
    if not bars:
        return {'skipped': 'no bars'}
    scan_syms = [p.get('sym') for p in (out.get('SNIPER_PICKS') or [])] + \
                [p.get('sym') for p in (out.get('SNIPER_INV') or [])]
    st, plans, hist = {}, {}, {}
    today = None
    reasons = {}
    for sym, rows in bars.items():
        try:
            plan, why = course_plan.build(rows)
        except Exception:
            continue
        if not plan:
            reasons[why] = reasons.get(why, 0) + 1
            continue
        st[sym] = {'level': plan['support'], 'entry': plan['entry'], 'stop': plan['stop'],
                   'target': plan['t1'], 't2': plan['t2'], 'rr': plan['rr'],
                   'method': 'course', 'size_split': 1.0, 'state': 'ready',
                   'why': 'اختراق مقاومة + شمعة تأكيد'}
        plans[sym] = {'spec': [plan['entry'], plan['stop'], plan['t1'], plan['t2']]}
        hist[sym] = [{'d': plan['date'], 'e': plan['entry'], 's': plan['stop'],
                      't1': plan['t1'], 'st': 'ready'}]
        today = max(today or '', plan['date'])

    # pinned plans Ahmed set by hand: they show with their own numbers, never ATR
    try:
        manual = json.load(open(os.path.join(HERE, 'manual_plans.json'), encoding='utf-8'))
    except Exception:
        manual = {}
    _closes = out.get('EGX_SNAPSHOT_PRICES') or {}
    _retired = []
    for sym, p in (manual.get('plans') or {}).items():
        # a pinned plan is published only while it is still an idea: it needs a target,
        # and its stop must still be below the session close
        if p.get('t1') is None or p.get('entry') is None or p.get('stop') is None:
            _retired.append((sym, 'no target'))
            continue
        _cl = (_closes.get(sym) or {}).get('closePrice')
        if _cl is not None and float(p['stop']) >= float(_cl):
            _retired.append((sym, 'stop already reached (close %s, stop %s)' % (_cl, p['stop'])))
            continue
        st[sym] = {'level': p.get('level', p['entry']), 'entry': p['entry'], 'stop': p['stop'],
                   'target': p.get('t1'), 't2': p.get('t2'), 'rr': p.get('rr'),
                   'method': 'pinned', 'size_split': 1.0, 'state': p.get('state', 'ready'), 'why': ''}
        plans[sym] = {'spec': [p['entry'], p['stop'], p.get('t1'), p.get('t2')]}
        d = p.get('date')
        if d:
            hist[sym] = [{'d': d, 'e': p['entry'], 's': p['stop'], 't1': p.get('t1'), 'st': 'ready'}]
            today = max(today or '', d)

    out.setdefault('STATES', {})['s'] = st
    # the session the block is published for, never the newest plan's own issue date:
    # a plan written on an earlier session stays frozen in PLANS_HIST, not in this stamp
    _sess = str(out.get('SNIPER_LAST_DATE') or today or '')
    out['STATES']['date'] = _sess
    out.setdefault('PLANS', {})['plans'] = plans
    out['PLANS']['date'] = _sess
    out['PLANS']['at'] = out.get('SNIPER_GEN') or ''
    out['PLANS']['none'] = {}
    # each history row carries the close and how it ended, frozen. A plan starts
    # with the session AFTER its date, so the session it was written on never
    # counts against its own stop.
    for sym, rows_ in hist.items():
        seq = bars.get(sym) or []
        dates = [b['d'] for b in seq]
        for row_ in rows_:
            d = row_.get('d')
            if d not in dates:
                continue
            i0 = dates.index(d)
            after = seq[i0 + 1:]
            e, t1, stp = row_.get('e'), row_.get('t1'), row_.get('s')
            res, close = 'ready', None
            for b in after:
                if t1 is not None and b['h'] >= t1:
                    res, close = 'tgt', b['c']
                    break
                if stp is not None and b['l'] <= stp:
                    res, close = 'stp', b['c']
                    break
                close = b['c']
            if close is None:
                close = seq[i0]['c']
            row_['c'] = round(close, 4)
            row_['st'] = res
            if e:
                row_['pct'] = round((close - e) / e * 100, 2)
    out['PLANS_HIST'] = hist
    out['COURSE_PLANS'] = {s: v for s, v in st.items() if v.get('method') == 'course'}

    # the sniper carries the cards above and nothing else: no ATR scan cards, no old lists
    out['SNIPER_PICKS'] = []
    out['SNIPER_INV'] = []
    out['SNIPER_INV_NEAR'] = []
    if isinstance(out.get('PREV_IDEAS'), dict):
        out['PREV_IDEAS']['picks'] = []
    if isinstance(out.get('PREV_PLANS'), dict):
        out['PREV_PLANS']['plans'] = {}
        out['PREV_PLANS']['none'] = {}

    # watch list: names only, no numbers. Hand-kept names plus every stock the
    # scanner flagged today that the course rules did not give a plan.
    try:
        watch = json.load(open(os.path.join(HERE, 'watch_now.json'), encoding='utf-8')).get('watch') or []
    except Exception:
        watch = []
    try:
        ar = json.load(open(os.path.join(HERE, 'ar_names.json'), encoding='utf-8'))
    except Exception:
        ar = {}
    seen, rows = set(), []
    for w in watch:
        s0 = w.get('sym')
        if not s0 or s0 in st or s0 in seen:
            continue
        seen.add(s0)
        rows.append({'sym': s0, 'name': w.get('name') or ar.get(s0, ''), 'state': 'waiting'})
    for s0 in scan_syms:
        if not s0 or s0 in st or s0 in seen:
            continue
        seen.add(s0)
        rows.append({'sym': s0, 'name': ar.get(s0, ''), 'state': 'waiting'})
    out['WATCH_NOW'] = rows

    # pinned blocks (e.g. the portfolio card): same level geometry, never hand numbers
    try:
        pins = json.load(open(os.path.join(HERE, 'pinned_symbols.json'), encoding='utf-8')).get('pinned') or []
    except Exception:
        pins = []
    out['PINNED'] = []
    for s0 in pins:
        rows0 = bars.get(s0)
        if not rows0:
            continue
        plan, _why = course_plan.build_named(rows0, s0)
        if not plan:
            continue
        out['PINNED'].append({'sym': s0, 'name': ar.get(s0, ''), 'entry': plan['entry'],
                              'stop': plan['stop'], 't1': plan['t1'], 't2': plan['t2'],
                              'rr': plan['rr'], 'res1': plan['res1'], 'support': plan['support']})
    if _retired:
        print('pinned plans left out of this session: %s' % _retired)
    return {'plans': len(plans), 'rejected': sum(reasons.values()), 'reasons': reasons}
