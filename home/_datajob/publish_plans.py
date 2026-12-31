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
        # a plan whose stop already sits at or above the session close is not an idea any
        # more: the level it was built on has been passed (same rule the pinned plans follow)
        _cl = ((out.get('EGX_SNAPSHOT_PRICES') or {}).get(sym) or {}).get('closePrice')
        if _cl is not None and float(plan['stop']) >= float(_cl):
            _r = 'الوقف فوق السعر'
            reasons[_r] = reasons.get(_r, 0) + 1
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
    # إضافات «أسهم استثمارية» اليدوية مش بتتكرر في قايمة المراقبة (قاعدة أحمد: مفيش سهم في مكانين)
    MANUAL = {'EGAL', 'ORAS', 'ETEL', 'AMOC', 'JUFO'}
    seen, rows = set(), []
    for _m in list(MANUAL):
        seen.add(_m)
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
    # Watch list (owner, 22 Dec 02:49): only names qualified to rise — a positive candle
    # state, above its support, within 5% of its resistance, and with real liquidity.
    # Ordered by distance to the resistance, closest first. No falling stock gets in just
    # for sitting near a support.
    try:
        import importlib.util as _iu
        _sp = os.path.join(os.path.dirname(HERE), 'scripts', 'mkstates.py')
        _spec = _iu.spec_from_file_location('mkstates_watch', _sp)
        _mk = _iu.module_from_spec(_spec); _spec.loader.exec_module(_mk)
        _cstates = (_mk.build(prices=out.get('EGX_SNAPSHOT_PRICES'), session=str(out.get('SNIPER_LAST_DATE') or '')[:10])[0] or {}).get('s') or {}
    except BaseException as _e:
        print('watch filter skipped (states):', repr(_e)[:160])
        _cstates = {}
    NEAR_RES = 5.0        # percent to the resistance
    MIN_VALUE = 2_000_000  # EGP traded in the session
    kept, dropped = [], []
    for r0 in rows:
        s0 = r0['sym']
        cs = _cstates.get(s0) or {}
        pr = (out.get('EGX_SNAPSHOT_PRICES') or {}).get(s0) or {}
        px = cs.get('px') or pr.get('closePrice')
        res = cs.get('res')
        val = pr.get('value') or 0
        why = ''
        if not cs:
            why = 'no candles'
        elif cs.get('st') != 'up':
            why = 'state ' + str(cs.get('why'))
        elif cs.get('sup') is not None and px is not None and px < cs['sup']:
            why = 'below support'
        elif not res or not px:
            why = 'no resistance'
        elif (res - px) / px * 100 > NEAR_RES:
            why = 'far from resistance'
        elif val < MIN_VALUE:
            why = 'thin liquidity'
        if why:
            dropped.append((s0, why))
            continue
        r0['px'] = round(px, 4)
        r0['res'] = round(res, 4)
        r0['dist'] = round((res - px) / px * 100, 2)
        r0['state'] = 'qualified'
        kept.append(r0)
    kept.sort(key=lambda r0: r0['dist'])
    print('watch: kept', len(kept), 'dropped', len(dropped))
    out['WATCH_NOW'] = kept
    out['WATCH_DROPPED'] = [{'sym': a, 'why': b} for a, b in dropped]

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
