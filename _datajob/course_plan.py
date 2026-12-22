"""خطة بالقواعد اللي في الكورس.

1) الدخول: بعد اختراق مقاومة + شمعة تأكيد بعد شمعة الاختراق.
2) الوقف: تحت أول دعم، وتحت ذيل شمعة الدعم (مش نسبة ومش ATR).
3) الهدف ١: قبل أقرب مقاومة، بشرط >= 1.5 × مسافة الوقف. الهدف ٢: قبل المقاومة اللي بعدها بنفس الشرط.
4) أي خطة مش مستوفية الشرط تترفض.
"""
import json, os

PIVOT_SPAN = 2
RES_WINDOW = 60
MERGE = 0.012
SELL_BEFORE = 0.005
STOP_BUFFER = 0.001
MIN_RR = 1.5
BREAK_LOOKBACK = 6
MIN_SESSIONS = 20      # shortest window a plan may be built on


def load(repo):
    out = {}
    d = os.path.join(repo, 'hist')
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.json') or fn == 'index.json':
            continue
        try:
            j = json.load(open(os.path.join(d, fn), encoding='utf-8'))
        except Exception:
            continue
        rows = []
        for x in (j.get('sessions') or []):
            try:
                rows.append({'d': str(x['date'])[:10], 'h': float(x['high']),
                             'l': float(x['low']), 'c': float(x['close'])})
            except Exception:
                continue
        rows.sort(key=lambda r: r['d'])
        if len(rows) >= MIN_SESSIONS:
            out[fn[:-5].upper()] = rows
    # a stock the app has no series for still gets its checked imported history:
    # the shortest sufficient window beats an empty card
    try:
        import ext_hist
        for sym in ext_hist.load():
            u = sym.upper()
            if u in out:
                continue
            rows = [{'d': r['d'], 'h': r['h'], 'l': r['l'], 'c': r['c']}
                    for r in ext_hist.rows(sym) if r.get('h') and r.get('l') and r.get('c')]
            rows.sort(key=lambda r: r['d'])
            if len(rows) >= MIN_SESSIONS:
                out[u] = rows
    except Exception:
        pass
    return out


def resistances(rows, upto):
    lo = max(0, upto - RES_WINDOW)
    res = []
    for p in range(lo + PIVOT_SPAN, upto - PIVOT_SPAN):
        x = rows[p]['h']
        if all(x > rows[p - k]['h'] for k in range(1, PIVOT_SPAN + 1)) and \
           all(x > rows[p + k]['h'] for k in range(1, PIVOT_SPAN + 1)):
            res.append(x)
    res.sort()
    merged = []
    for v in res:
        if not merged or abs(v - merged[-1]) / v >= MERGE:
            merged.append(v)
    return merged


def support(rows, entry_i):
    """أول دعم تحت الدخول: أقرب قاع مؤكد (pivot low) تحت سعر الدخول، وذيل شمعته."""
    lo = max(0, entry_i - 40)
    entry = rows[entry_i]['c']
    cands = []
    for p in range(lo + PIVOT_SPAN, entry_i - PIVOT_SPAN):
        x = rows[p]['l']
        if all(x < rows[p - k]['l'] for k in range(1, PIVOT_SPAN + 1)) and \
           all(x < rows[p + k]['l'] for k in range(1, PIVOT_SPAN + 1)):
            if x < entry:
                cands.append((x, p))
    if not cands:
        seg = rows[max(0, entry_i - 10):entry_i]
        if not seg:
            return None
        return min(seg, key=lambda r: r['l'])
    cands.sort(key=lambda t: -t[0])
    return rows[cands[0][1]]


def build(rows):
    n = len(rows)
    entry_i = None
    for i in range(n - 2, max(n - 1 - BREAK_LOOKBACK, PIVOT_SPAN * 2), -1):
        res = resistances(rows, i)
        if not res:
            continue
        prev_c = rows[i - 1]['c']
        broke = [r for r in res if rows[i]['c'] > r and prev_c <= r]
        if not broke:
            continue
        if rows[i + 1]['c'] > rows[i]['c']:
            entry_i = i + 1
            break
    if entry_i is None:
        return None, 'مفيش اختراق مقاومة + شمعة تأكيد'
    entry = rows[entry_i]['c']
    sup = support(rows, entry_i)
    if not sup or sup['l'] >= entry:
        return None, 'مفيش دعم تحت الدخول'
    stop = sup['l'] * (1 - STOP_BUFFER)
    risk = entry - stop
    if risk <= 0:
        return None, 'الوقف فوق الدخول'
    res = [r for r in resistances(rows, entry_i) if r > entry]
    if not res:
        return None, 'مفيش مقاومة فوق الدخول'
    t1 = res[0] * (1 - SELL_BEFORE)
    if (t1 - entry) < MIN_RR * risk:
        return None, 'الهدف 1 أقل من 1.5 ضعف الوقف'
    t2 = res[1] * (1 - SELL_BEFORE) if len(res) > 1 else None
    if t2 is not None and (t2 - entry) < MIN_RR * risk:
        t2 = None
    return {'entry': round(entry, 4), 'stop': round(stop, 4), 't1': round(t1, 4),
            't2': round(t2, 4) if t2 else None, 'rr': round((t1 - entry) / risk, 2),
            'support': round(sup['l'], 4), 'res1': round(res[0], 4),
            'res2': round(res[1], 4) if len(res) > 1 else None,
            'date': rows[entry_i]['d']}, None


def apply(out, bars=None):
    if bars is None:
        return {}
    st = (out.get('STATES') or {}).get('s') or {}
    plans = (out.get('PLANS') or {}).get('plans') or {}
    stat = {'built': 0, 'rejected': 0, 'changed': 0, 'reasons': {}}
    keep = {}
    for sym in list(st):
        rows = bars.get(sym.upper())
        if not rows:
            continue
        plan, why = build(rows)
        if not plan:
            stat['rejected'] += 1
            stat['reasons'][why] = stat['reasons'].get(why, 0) + 1
            continue
        old = st[sym].get('entry')
        if old is None or abs(float(old) - plan['entry']) > 1e-9 or \
           abs(float(st[sym].get('target') or 0) - plan['t1']) > 1e-9:
            stat['changed'] += 1
        st[sym] = {'level': plan['support'], 'entry': plan['entry'], 'stop': plan['stop'],
                   'target': plan['t1'], 't2': plan['t2'], 'rr': plan['rr'],
                   'method': 'course', 'size_split': 1.0, 'state': 'ready',
                   'why': 'اختراق مقاومة + شمعة تأكيد'}
        plans[sym] = {'spec': [plan['entry'], plan['stop'], plan['t1'], plan['t2']]}
        keep[sym] = plan
        stat['built'] += 1
    for sym in list(st):
        if sym not in keep:
            st.pop(sym, None)
            plans.pop(sym, None)
    out.setdefault('PLANS', {})['plans'] = plans
    out['COURSE_PLANS'] = keep
    return stat


def build_named(rows, sym=None):
    """Card for a stock Ahmed named by hand.

    Same course geometry as build() but without the breakout/confirm gate and
    without the 1.5R filter: entry is the retest level of the last broken
    resistance when price sits above it (else the close), stop under the first
    confirmed support, targets just before the next resistances. Returns the
    plan plus the reason it would have been rejected, so a weak card can be
    flagged instead of hidden.
    """
    n = len(rows)
    if n < PIVOT_SPAN * 2 + 2:
        return None, 'تاريخ قليل'
    i = n - 1
    close = rows[i]['c']
    res = resistances(rows, i)
    entry = close
    level = None
    for j in range(max(0, i - BREAK_LOOKBACK), i + 1):
        for r in resistances(rows, j):
            if r < close and rows[j]['c'] > r and rows[j - 1]['c'] <= r:
                if level is None or r > level:
                    level = r
    if level is not None and (close - level) / close <= 0.08:
        entry = level
    sup = support(rows, i) if entry == close else None
    if sup is None:
        cands = []
        for p in range(max(0, i - 40) + PIVOT_SPAN, i - PIVOT_SPAN):
            x = rows[p]['l']
            if all(x < rows[p - k]['l'] for k in range(1, PIVOT_SPAN + 1)) and \
               all(x < rows[p + k]['l'] for k in range(1, PIVOT_SPAN + 1)) and x < entry:
                cands.append((x, p))
        if cands:
            cands.sort(key=lambda t: -t[0])
            sup = rows[cands[0][1]]
        else:
            sup = min(rows[max(0, i - 10):i], key=lambda r: r['l'])
    if not sup or sup['l'] >= entry:
        return None, 'مفيش دعم تحت الدخول'
    stop = sup['l'] * (1 - STOP_BUFFER)
    risk = entry - stop
    up = [r for r in res if r > entry]
    if not up:
        return None, 'مفيش مقاومة فوق الدخول'
    t1 = up[0] * (1 - SELL_BEFORE)
    t2 = up[1] * (1 - SELL_BEFORE) if len(up) > 1 else None
    rr = (t1 - entry) / risk if risk > 0 else 0
    why = ''
    if rr < MIN_RR:
        why = 'أقل من 1.5R'
    return {'sym': sym, 'entry': round(entry, 4), 'stop': round(stop, 4),
            't1': round(t1, 4), 't2': round(t2, 4) if t2 else None,
            'rr': round(rr, 2), 'support': round(sup['l'], 4),
            'res1': round(up[0], 4), 'res2': round(up[1], 4) if len(up) > 1 else None,
            'close': close, 'level': level, 'date': rows[i]['d']}, why
