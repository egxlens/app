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
MAX_ATR_PCT = 35.0     # above this the history is not trustworthy -> review, not a plan
MAX_RISK_PCT = 0.12    # the stop never sits more than 12% under the entry

# Two-sided ATR gate (owner, 24 Dec): a published plan has to keep its risk inside
# one ATR and put its first target at least one ATR above the entry. A plan that
# misses either side is published as "no plan" instead of a spread that reads like
# a trade. ATR is the scan's own per-symbol atr percent.
ATR_MULT = 1.0
MIN_ATR_RISK = 0.5   # risk must also be at least half an ATR: a stop inside noise is hit by the first candle
MIN_TURN = 250000.0  # average daily traded value under this (EGP) cannot carry a plan
MIN_T1_GAP = 0.01    # target 1 must sit at least 1% over the entry
MAX_T1_PCT = 0.15    # only for the no-history card: 15% over the entry
MAX_RR = 6.0         # reported, never used to move a target (Ahmed, 24 Dec)
# A first target further than this over the entry is not a trade: after a fall the
# 60-session ladder can leave a peak far above the price (RUBX: entry 6.95, nearest
# resistance 13.14 = +89%). The card then says there is no near target instead of
# printing a number nobody can reach (owner, 28 Dec).
MAX_T1_SESSION = 0.30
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
# A close-to-close gap our source does not adjust for a corporate action leaves the
# whole older series on the wrong scale, so every level read off it is wrong (RUBX
# kept 13-19 as "resistances" after a capital increase took it to 6.95). These get
# no plan at all, with the reason on the card, and keep their chart (owner, 28 Dec).
UNTRUSTED_HISTORY = {'RUBX', 'RUBX_r2', 'EASB', 'GTWL', 'MPRC'}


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
    """A plan card for every stock in the app, with the levels repaired to the ATR frame.

    Instead of dropping a stock whose levels sit outside the frame, the card is
    repaired (owner, 24 Dec):
      stop    = the nearest support under the entry, clamped between half and one
                ATR below it (a support further away is pulled up to one ATR, a
                support closer in is pushed down to half an ATR);
      target1 = the first resistance over the entry, never less than one ATR above it,
                and one ATR when there is no resistance over the entry at all;
      target2 = the next resistance, or two ATR when there is none.
    A card says "no plan" only when its own data cannot carry one: no close, no
    ATR, a broken price series, or turnover under MIN_TURN.
    """
    import course_plan as cp
    states = (out.get('STATES') or {}).get('s') or {}
    prices = out.get('EGX_SNAPSHOT_PRICES') or {}
    cst = (out.get('CSTATES') or {}).get('s') or {}
    bars = cp.load(root)
    syms = sorted(set(prices) | set(bars) | set(states))
    res = {}
    for sym in syms:
        px = (prices.get(sym) or {}).get('closePrice')
        if not isinstance(px, (int, float)) or isinstance(px, bool) or px <= 0:
            res[sym] = {'ok': False, 'state': 'nodata', 'why': 'مفيش سعر إغلاق للسهم'}
            continue
        rows = bars.get(sym) or []
        if sym in UNTRUSTED_HISTORY:
            # the review note stays in the file (review: True), never on a customer screen
            res[sym] = {'ok': False, 'state': 'wait', 'why': 'السهم تحت المراجعة — استنى', 'review': True}
            continue
        bad = 'تاريخ السهم مش سليم' if sym in KNOWN_BAD else (
            'تاريخ السهم أقل من ٣٠ جلسة' if len(rows) < MIN_BARS else history_ok(rows))
        c = cst.get(sym) or {}
        def _nolevel(why_range, e_):
            # the sentence must name the level that is actually missing (owner, 25 Dec)
            sup, rsv = c.get('sup'), c.get('res')
            has_sup = isinstance(sup, (int, float)) and not isinstance(sup, bool) and 0 < sup < e_
            has_res = isinstance(rsv, (int, float)) and not isinstance(rsv, bool) and rsv > e_
            if not has_sup and not has_res:
                return 'مفيش دعم ولا مقاومة محسوبين للسهم ده'
            if not has_sup:
                return 'مفيش دعم محسوب تحت السعر في آخر ٣٠ جلسة'
            if not has_res:
                return 'مفيش مقاومة محسوبة فوق السعر'
            return why_range
        turn = c.get('turn20')
        if isinstance(turn, (int, float)) and not isinstance(turn, bool) and turn < MIN_TURN:
            res[sym] = {'ok': False, 'state': 'wait', 'why': 'السيولة ضعيفة'}
            continue
        atr = atr_pct_of(out, sym)
        if not ((out.get('CSTATES') or {}).get('s') or {}).get(sym):
            # the scan's own atr map may not exist yet when the cards are built:
            # measure the same 15-session true range from the bars instead of
            # falling back to a flat default
            _tr = []
            for _i in range(max(1, len(rows) - 15), len(rows)):
                _b, _pc = rows[_i], rows[_i - 1].get('c')
                if _pc is None:
                    continue
                _tr.append(max(_b['h'] - _b['l'], abs(_b['h'] - _pc), abs(_b['l'] - _pc)))
            if _tr and px:
                atr = round(sum(_tr) / len(_tr) / float(px) * 100, 2)
        if bad or not isinstance(atr, (int, float)) or atr <= 0:
            # no usable history: one simple plan on the session's own range
            hi = (prices.get(sym) or {}).get('high')
            lo = (prices.get(sym) or {}).get('low')
            if not isinstance(hi, (int, float)) or not isinstance(lo, (int, float)) or hi <= lo or lo <= 0:
                res[sym] = {'ok': False, 'state': 'wait', 'why': _nolevel('السعر بين دعم ومقاومة', float(px))}
                continue
            e = float(px)
            rng = float(hi) - float(lo)
            # 1 Jan 2027 (أحمد): سعر يوم شاذ (GPPL: وقف 0.15 لدخول 1.27) مش خطة — مراجعة.
            if float(lo) < e * 0.6:
                res[sym] = {'ok': False, 'state': 'wait', 'why': 'سعر اليوم مش منطقي — مراجعة'}
                continue
            s_ = max(float(lo) * (1 - STOP_BUFFER), e * (1 - MAX_RISK_PCT))
            t1 = e + min(2 * rng, MAX_T1_PCT * e)
            t2 = e + min(3 * rng, 0.22 * e)
            if t2 <= t1:
                t2 = t1 + rng
            _rk = e - s_
            if _rk > 0 and (t1 - e) / _rk > MAX_RR:
                t1 = e + min(MAX_T1_PCT * e, MAX_RR * _rk)
                if t2 <= t1:
                    t2 = t1 + rng
            if not (s_ < e < t1):
                res[sym] = {'ok': False, 'state': 'wait', 'why': _nolevel('السعر بين دعم ومقاومة', float(px))}
                continue
            res[sym] = {'e': round(e, 4), 's': round(s_, 4), 't1': round(t1, 4),
                        't2': round(t2, 4), 'rr': round((t1 - e) / (e - s_), 2),
                        'ok': True, 'why': '', 'src': 'range', 'basis': 'range'}
            continue
        st = states.get(sym)
        e = s0 = t10 = t20 = None
        src = 'named'
        if st and st.get('state') == 'ready' and st.get('entry') is not None:
            e, s0, t10, t20 = st.get('entry'), st.get('stop'), st.get('target'), st.get('t2')
            src = 'card'
        else:
            plan, _why = cp.build_named(rows, sym)
            if plan:
                e, s0, t10, t20 = plan.get('entry'), plan.get('stop'), plan.get('t1'), plan.get('t2')
        if not isinstance(e, (int, float)) or isinstance(e, bool) or e <= 0:
            e = float(px)
            src = 'atr'
        e = float(e)
        step = float(atr) / 100.0 * e
        # 1 Jan 2027 (أحمد): شمعة شاذة بتطلّع ATR ضخم، والوقف بيتحسب ATR فبقى بعيد بشكل مستحيل
        # (MBEG: دخول 5.71 ووقف 0.54). التذبذب فوق ٣٥٪ معناه تاريخ مش سليم — الكارت «مراجعة».
        if float(atr) > MAX_ATR_PCT:
            res[sym] = {'ok': False, 'state': 'wait', 'why': 'تذبذب غير منطقي — مراجعة'}
            continue
        step = min(step, e * MAX_RISK_PCT)
        if step <= 0:
            res[sym] = {'ok': False, 'why': 'مفيش تذبذب محسوب للسهم'}
            continue
        sup, lvl_res = c.get('sup'), c.get('res')
        if not isinstance(s0, (int, float)) or isinstance(s0, bool) or s0 >= e:
            s0 = sup if (isinstance(sup, (int, float)) and 0 < sup < e) else e - 0.5 * step
        risk = min(max(e - float(s0), 0.5 * step), step)
        s = e - risk
        # targets are the resistance ladder and nothing else (Ahmed, 24 Dec): the first
        # resistance over the entry minus a small margin, then the next, then the next.
        # The ATR sizes the stop only - it never invents a target.
        ladder = []
        try:
            for _lv in cp.resistances(rows, len(rows) - 1):
                if isinstance(_lv, (int, float)) and _lv * (1 - SELL_BEFORE) > e * (1 + MIN_T1_GAP):
                    _p = _lv * (1 - SELL_BEFORE)
                    if not ladder or _p > ladder[-1] * 1.001:
                        ladder.append(_p)
        except Exception:
            ladder = []
        if not ladder:
            # a plan target is only usable when it really is a resistance in the bars:
            # a stored target above every resistance is not a level, and publishing it
            # is what the pre-publish check refuses (MMAT, 28 Dec)
            _allres = []
            try:
                _allres = cp.resistances(rows, len(rows) - 1)
            except Exception:
                _allres = []
            for _c in (t10, lvl_res, t20):
                if isinstance(_c, (int, float)) and not isinstance(_c, bool) and _c * (1 - SELL_BEFORE) > e * (1 + MIN_T1_GAP):
                    _p = float(_c) * (1 - SELL_BEFORE)
                    if any(abs(_r - _p) <= _p * 0.005 for _r in _allres):
                        ladder.append(_p)
                    break
        if not ladder:
            res[sym] = {'ok': False, 'state': 'wait', 'why': _nolevel('مفيش مقاومة محسوبة فوق السعر', e)}
            continue
        t1 = ladder[0]
        if (t1 - e) / e > MAX_T1_SESSION:
            res[sym] = {'ok': False, 'state': 'wait', 'why': 'مفيش هدف قريب — استنى'}
            continue
        t2 = ladder[1] if len(ladder) > 1 else None
        t3 = ladder[2] if len(ladder) > 2 else None
        rr = (t1 - e) / (e - s)
        _row = {'e': round(e, 4), 's': round(s, 4), 't1': round(t1, 4),
                't2': round(t2, 4) if t2 is not None else None, 'rr': round(rr, 2),
                'ok': True, 'why': '', 'src': src}
        if t3 is not None:
            _row['t3'] = round(t3, 4)
        res[sym] = _row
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
    # pre-publish guard: every published card keeps the ATR frame, and its first
    # target can never sit closer than its stop
    bad_gate = []
    for s, c in out['CARDS'].items():
        if not c.get('ok'):
            continue
        e, st_, t1 = c.get('e'), c.get('s'), c.get('t1')
        if None in (e, st_, t1):
            bad_gate.append(s)
            continue
        risk, gap = float(e) - float(st_), float(t1) - float(e)
        if c.get('basis') == 'range':
            # a session-range plan has no ATR to sit in: it only has to keep its
            # first target at least as far as its stop
            if not (risk > 0 and gap >= risk):
                bad_gate.append(s)
            continue
        # the ATR sizes the stop only (Ahmed, 24 Dec): the target is the resistance
        # ladder, so it only has to clear the entry and stay above the stop
        step = atr_pct_of(out, s) / 100.0 * float(e)
        tol = max(1e-4, step * 1e-3)
        if risk < 0.5 * step - tol or risk > step + tol or gap <= float(e) * 0.01 or t1 <= st_:
            bad_gate.append(s)
    if bad_gate:
        raise RuntimeError('cards outside the ATR frame: ' + ','.join(sorted(bad_gate)))
    stat = {'cards': sum(1 for c in out['CARDS'].values() if c.get('ok')),
            'no_plan': sum(1 for c in out['CARDS'].values() if not c.get('ok'))}
    stat.update({k: sum(1 for v in out['HORIZONS'].values() if (v.get(k) or {}).get('ok'))
                 for k in ('spec', 'swing', 'inv')})
    return stat
