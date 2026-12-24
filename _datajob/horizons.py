"""Three horizons per card: the card's own numbers for a few days, then two
wider steps on the same course rules.

- spec  = the card itself (entry / target / stop), i.e. the nearest resistance
          and the nearest support.
- swing = the first 3-bar swing high above the card target, stop under the
          card stop at the same scale.
- inv   = the highest peak of the year above the swing target, stop under the
          swing stop at the 5-bar scale.

A horizon that cannot be built, or whose first target is under 1.5 x the stop
distance, is published as null so the app can say "مفيش" instead of inventing
a plan. Everything is read from the frozen session in hist/, never recomputed
from live prices.
"""
import json, os

MERGE = 0.012
SELL_BEFORE = 0.005
STOP_BUFFER = 0.001
MIN_RR = 1.5

# Two-sided ATR gate (owner, 24 Dec): a published plan has to keep its risk inside
# one ATR and put its first target at least one ATR above the entry. A plan that
# misses either side is published as "no plan" instead of a spread that reads like
# a trade. ATR is the scan's own per-symbol atr percent.
ATR_MULT = 1.0
MIN_ATR_RISK = 0.5   # risk must also be at least half an ATR: a stop inside noise is hit by the first candle
DEFAULT_ATR_PCT = 2.5


def atr_pct_of(out, sym):
    c = ((out.get('CSTATES') or {}).get('s') or {}).get(sym) or {}
    a = c.get('atr')
    if isinstance(a, (int, float)) and not isinstance(a, bool) and a > 0:
        return float(a)
    for row in (out.get('TAYARI_LIST') or []):
        if isinstance(row, dict) and row.get('sym') == sym:
            b = row.get('atrPct')
            if isinstance(b, (int, float)) and not isinstance(b, bool) and b > 0:
                return float(b)
            break
    return DEFAULT_ATR_PCT


def atr_gate(entry, stop, t1, atr_pct):
    """'' when the plan clears both sides of the ATR gate, else the reason."""
    e = float(entry)
    step = float(atr_pct) / 100.0 * e * ATR_MULT
    if e - float(stop) > step:
        return 'الوقف بعيد عن الدخول أكتر من ATR'
    if e - float(stop) < step * MIN_ATR_RISK:
        return 'الوقف قريب من الدخول أقل من نص ATR'
    if float(t1) - e < step:
        return 'الهدف الأول قريب من الدخول أقل من ATR'
    return ''


def rows_of(root, sym):
    p = os.path.join(root, 'hist', sym + '.json')
    if not os.path.exists(p):
        return None
    try:
        j = json.load(open(p, encoding='utf-8'))
    except Exception:
        return None
    out = []
    for x in (j.get('sessions') or []):
        try:
            out.append({'d': str(x['date'])[:10], 'h': float(x['high']),
                        'l': float(x['low']), 'c': float(x['close'])})
        except Exception:
            continue
    out.sort(key=lambda r: r['d'])
    return out


def pivots(rows, k, win, field):
    n = len(rows)
    lo = max(0, n - win)
    vals = []
    for p in range(lo + k, n - k):
        x = rows[p][field]
        if field == 'h':
            ok = all(x > rows[p - i][field] for i in range(1, k + 1)) and \
                 all(x > rows[p + i][field] for i in range(1, k + 1))
        else:
            ok = all(x < rows[p - i][field] for i in range(1, k + 1)) and \
                 all(x < rows[p + i][field] for i in range(1, k + 1))
        if ok:
            vals.append(x)
    vals.sort()
    merged = []
    for v in vals:
        if not merged or abs(v - merged[-1]) / v >= MERGE:
            merged.append(v)
    return merged


def plan(entry, target, stop):
    if target is None or stop is None:
        return None
    t = float(target) * (1 - SELL_BEFORE)
    s = float(stop) * (1 - STOP_BUFFER)
    risk = entry - s
    if risk <= 0 or t <= entry:
        return None
    rr = (t - entry) / risk
    return {'e': round(entry, 4), 't': round(t, 4), 's': round(s, 4),
            'r': round(rr, 2), 'ok': bool(rr >= MIN_RR)}


def build(root, states):
    out = {}
    for sym, st in (states or {}).items():
        e, s0, t0 = st.get('entry'), st.get('stop'), st.get('target')
        row = {'spec': None, 'swing': None, 'inv': None}
        if e is not None and s0 is not None and t0 is not None:
            # the short horizon is the card itself: same numbers, no second set
            risk = float(e) - float(s0)
            rr = (float(t0) - float(e)) / risk if risk > 0 else 0
            # الكارت هو المصدر الوحيد: المضاربة بتاخد أرقام الكارت زي ما هي،
            # ومفيش شرط 1.5R على الصفحة (اتشال بقرار المالك)
            row['spec'] = {'e': round(float(e), 4), 't': round(float(t0), 4),
                           's': round(float(s0), 4), 'r': round(rr, 2),
                           'ok': True}
        rows = rows_of(root, sym)
        if rows and e is not None and s0 is not None and t0 is not None:
            e = float(e)
            h3 = [v for v in pivots(rows, 3, 120, 'h') if v > float(t0) / (1 - SELL_BEFORE)]
            l3 = [v for v in pivots(rows, 3, 120, 'l') if v < float(s0)]
            row['swing'] = plan(e, h3[0] if h3 else None, l3[-1] if l3 else None)
            # the long horizon stands on its own: it only borrows the swing step
            # when there is one, otherwise it starts from the card itself
            base_t = row['swing']['t'] if row['swing'] else float(t0)
            base_s = row['swing']['s'] if row['swing'] else float(s0)
            h5 = [v for v in pivots(rows, 5, 260, 'h') if v > base_t / (1 - SELL_BEFORE)]
            l5 = [v for v in pivots(rows, 5, 250, 'l') if v < base_s]
            row['inv'] = plan(e, h5[-1] if h5 else None, l5[-1] if l5 else None)
        out[sym] = row
    return out


MIN_BARS = 30
FLAT_RUN = 8          # identical closes in a row = stale placeholder rows
MAX_JUMP = 0.40       # one session moving more than 40% = units / split error
MAX_OUTSIDE = 0.02    # close this far outside its own high-low = broken row
# symbols the old chart guard already refuses to extend: their bars are not real prices
KNOWN_BAD = {'MPRC'}  # ORAS's series was replaced with real sessions on 2026-12-22


def history_ok(rows):
    """'' when the stored series can be trusted for levels, else the reason.

    The old chart guard already refuses to extend a few symbols (ORAS among
    them) because their bars are not real: they sit on one price with no
    volume and then jump tenfold in a single session. Levels computed from a
    series like that are noise, so those symbols must say so instead.
    """
    if not rows:
        return 'تاريخ السهم قليل — مش كفاية لحساب خطة'
    def g(x, *names):
        for n in names:
            if n in x and x[n] is not None:
                return float(x[n])
        return 0.0
    tail = rows[-40:]
    closes = [g(x, 'close', 'c') for x in tail]
    run = best = 1
    for i in range(1, len(closes)):
        run = run + 1 if closes[i] == closes[i - 1] else 1
        best = max(best, run)
    if best >= FLAT_RUN:
        return 'تاريخ السهم مش سليم — محتاج مراجعة'
    for i in range(1, len(closes)):
        if closes[i - 1] > 0 and abs(closes[i] / closes[i - 1] - 1) > MAX_JUMP:
            return 'تاريخ السهم مش سليم — محتاج مراجعة'
    for x in tail:
        lo, hi, c = g(x, 'low', 'l'), g(x, 'high', 'h'), g(x, 'close', 'c')
        if lo <= 0 or hi <= 0:
            return 'تاريخ السهم مش سليم — محتاج مراجعة'
        if c < lo * (1 - MAX_OUTSIDE) or c > hi * (1 + MAX_OUTSIDE):
            return 'تاريخ السهم مش سليم — محتاج مراجعة'
    return ''



def cards(root, out):
    """A plan card for every stock in the app, not only the sniper's twelve.

    The sniper cards stay exactly as published (one source). Every other symbol
    is built with the same course geometry as a hand-named stock: entry on the
    retest level of the last broken resistance (or the close), stop under the
    first confirmed support, two targets just before the next resistances.
    Symbols with too little stored history, or with no level on one side, come
    back with a reason so the page can say so instead of showing a hole.
    """
    import course_plan as cp
    states = (out.get('STATES') or {}).get('s') or {}
    prices = out.get('EGX_SNAPSHOT_PRICES') or {}
    bars = cp.load(root)
    syms = sorted(set(prices) | set(bars) | set(states))
    res = {}
    for sym in syms:
        row = None
        st = states.get(sym)
        if st and st.get('state') == 'ready' and st.get('entry') is not None:
            row = {'e': st.get('entry'), 's': st.get('stop'), 't1': st.get('target'),
                   't2': st.get('t2'), 'rr': st.get('rr'), 'ok': True, 'why': '', 'src': 'card'}
        else:
            rows = bars.get(sym) or []
            if sym in KNOWN_BAD:
                row = {'ok': False, 'why': 'تاريخ السهم مش سليم — محتاج مراجعة'}
            elif len(rows) < MIN_BARS:
                row = {'ok': False, 'why': 'تاريخ السهم قليل — مش كفاية لحساب خطة'}
            else:
                bad = history_ok(rows)
                if bad:
                    row = {'ok': False, 'why': bad}
                else:
                    plan, why = cp.build_named(rows, sym)
                    if plan and not (float(plan['t1']) > float(plan['entry'])):
                        plan, why = None, 'الهدف الأول عند الدخول أو تحته'
                    if not plan:
                        w = 'مفيش دعم واضح تحت السعر' if 'دعم' in (why or '') else (
                            'مفيش مقاومة واضحة فوق السعر' if 'مقاومة' in (why or '') else 'مفيش خطة صالحة')
                        row = {'ok': False, 'why': w}
                    else:
                        row = {'e': plan['entry'], 's': plan['stop'], 't1': plan['t1'],
                               't2': plan.get('t2'), 'rr': plan.get('rr'), 'ok': True,
                               'why': '', 'src': 'named'}
        # the same gate on every card, however its levels were built
        if row.get('ok') and None not in (row.get('e'), row.get('s'), row.get('t1')):
            gate = atr_gate(row['e'], row['s'], row['t1'], atr_pct_of(out, sym))
            if gate:
                row = {'ok': False, 'why': gate}
        res[sym] = row
    return res


def apply(out, root):
    out['CARDS'] = cards(root, out)
    # the chart is drawn from bars.json, a different file: name the symbols whose
    # stored prices cannot be trusted so the app can drop the chart for them
    out['BAD_HIST'] = sorted(s for s, c in out['CARDS'].items()
                             if not c.get('ok') and 'مش سليم' in (c.get('why') or ''))
    states_like = {}
    for sym, c in out['CARDS'].items():
        if c.get('ok'):
            states_like[sym] = {'entry': c['e'], 'stop': c['s'], 'target': c['t1'], 't2': c.get('t2'),
                                'rr': c.get('rr')}
    out['HORIZONS'] = build(root, states_like)
    bad_t1 = [s for s, c in out['CARDS'].items()
              if c.get('ok') and not (float(c.get('t1') or 0) > float(c.get('e') or 0))]
    if bad_t1:
        raise RuntimeError('cards with target <= entry: ' + ','.join(sorted(bad_t1)))
    # pre-publish guard: no card may go out outside the two-sided ATR gate
    bad_gate = []
    for s, c in out['CARDS'].items():
        if not c.get('ok'):
            continue
        if None in (c.get('e'), c.get('s'), c.get('t1')) or \
                atr_gate(c['e'], c['s'], c['t1'], atr_pct_of(out, s)):
            bad_gate.append(s)
    if bad_gate:
        raise RuntimeError('cards outside the ATR gate: ' + ','.join(sorted(bad_gate)))
    stat = {'cards': sum(1 for c in out['CARDS'].values() if c.get('ok')),
            'no_plan': sum(1 for c in out['CARDS'].values() if not c.get('ok')),
            'no_plan_atr': sum(1 for c in out['CARDS'].values()
                               if not c.get('ok') and 'ATR' in (c.get('why') or ''))}
    stat.update({k: sum(1 for v in out['HORIZONS'].values() if (v.get(k) or {}).get('ok'))
                 for k in ('spec', 'swing', 'inv')})
    return stat
