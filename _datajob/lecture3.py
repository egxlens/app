"""Lecture-3 entry engine (Ahmed, 18 Dec 2026). Numbers come from the lecture only."""
EPS = 1e-9
STOP_BELOW = 0.98
BREAK_BODY = 0.50
TOUCH = 0.01
SWEEP_UNDER = 0.999
LEVEL_NEAR = 0.08
NEAR_SUP = 0.03
SEQ_LOOK = 10
PA_FRESH = 3
MIN_RR = 1.2            # decision 3: only «جاهز للدخول» needs reward/risk >= 1.2

S_BREAK = 'break_wait_confirm'
S_RETEST = 'break_wait_retest'
S_SUP = 'support_wait_reaction'
S_READY = 'ready'
S_NONE = 'none'
AR = {S_BREAK: 'اخترق ومستني تأكيد', S_RETEST: 'مستني رجوع للمستوى',
      S_SUP: 'عند الدعم مستني رد فعل', S_READY: 'جاهز للدخول', S_NONE: 'مفيش إشارة'}

def body(b): return abs(b['c'] - b['o'])
def rng(b): return max(b['h'] - b['l'], EPS)
def low_wick(b): return min(b['o'], b['c']) - b['l']
def up_wick(b): return b['h'] - max(b['o'], b['c'])

def body_above(b, lvl):
    return b['c'] > lvl and body(b) > 0 and (b['c'] - lvl) / body(b) > BREAK_BODY

def reversal_candle(b, lvl):
    return (low_wick(b) >= 0.45 * rng(b) and up_wick(b) <= 0.25 * rng(b)
            and b['c'] >= b['o'] and b['l'] <= lvl * (1 + TOUCH) and b['c'] >= lvl * STOP_BELOW)

def engulfing(prev, cur):
    return (cur['c'] > cur['o'] and prev['c'] <= prev['o']
            and cur['c'] >= prev['o'] and cur['o'] <= prev['c'])

def sma(v, n): return sum(v[-n:]) / n if len(v) >= n else None

def levels(bars, price):
    w = bars[-126:]
    if len(w) < 30 or price <= 0: return [], []
    last = w[-1]
    p = (last['h'] + last['l'] + last['c']) / 3.0
    raw = [(p + (last['h'] - last['l']), 'res'), (2 * p - last['l'], 'res'),
           (2 * p - last['h'], 'sup'), (p - (last['h'] - last['l']), 'sup')]
    for i in range(2, len(w) - 2):
        h, l = w[i]['h'], w[i]['l']
        if h > w[i-1]['h'] and h > w[i-2]['h'] and h > w[i+1]['h'] and h > w[i+2]['h']: raw.append((h, 'res'))
        if l < w[i-1]['l'] and l < w[i-2]['l'] and l < w[i+1]['l'] and l < w[i+2]['l']: raw.append((l, 'sup'))
    raw.sort(key=lambda x: x[0])
    kept = []
    for v, side in raw:
        if not kept or abs(v - kept[-1][0]) / price >= 0.012: kept.append((v, side))
    res = [v for v, s in kept if s == 'res' and v >= price * 0.995][:3]
    sup = [v for v, s in kept if s == 'sup' and v < price * 0.995][-3:]
    return sup, res

def downtrend(bars):
    c = [b['c'] for b in bars]
    m50, m100 = sma(c, 50), sma(c, 100)
    return bool(m50 and m100 and c[-1] < m50 and m50 < m100)

def _ready(lvl, entry, method, split, target):
    """A completed sequence. Reward/risk >= 1.2 makes it «جاهز للدخول»; below that the
    stock is never dropped from the screen, it drops to «مستني رجوع للمستوى»."""
    stop = lvl * STOP_BELOW
    if not (entry > lvl and stop < entry): return None
    rr = ((target - entry) / (entry - stop)) if target else None
    d = dict(level=round(lvl, 3), entry=round(entry, 3), stop=round(stop, 3),
             target=round(target, 3) if target else None, method=method,
             size_split=split, rr=round(rr, 2) if rr is not None else None)
    if rr is not None and rr >= MIN_RR:
        d['state'] = S_READY
    else:
        d['state'] = S_RETEST
        d['why'] = 'اكتملت الشروط بس العائد/المخاطرة أقل من ١٫٢ — سايبينه على الشاشة'
    return d

def state_for(bars, price=None, near_sup=NEAR_SUP):
    if not bars or len(bars) < 60: return dict(state=S_NONE, why='bars')
    n = len(bars)
    close = price if price else bars[-1]['c']
    sup, res = levels(bars, close)
    nxt_res = lambda e: ([r for r in res if r > e] or [None])[0]

    if not downtrend(bars):
        for i in range(n - 1, max(n - SEQ_LOOK, 40), -1):
            b = bars[i]
            ref = bars[i - 1]['c']
            hits = [r for r in levels(bars[:i], ref)[1] if r > ref and body_above(b, r)]
            for lvl in sorted(hits, reverse=True):
                if any(x['c'] < lvl for x in bars[i + 1:]):
                    continue
                if i == n - 1:
                    return dict(state=S_BREAK, level=round(lvl, 3), why='breakout candle closed above the level')
                if i == n - 2:
                    return dict(state=S_RETEST, level=round(lvl, 3), entry=round(close, 3),
                                stop=round(lvl * STOP_BELOW, 3), size_split=0.4, target=nxt_res(close),
                                method='breakout_third', why='confirmed; 40% at the third close, 60% at the retest')
                third = bars[i + 2]
                pa_at = None
                for k in range(i + 3, n):
                    c = bars[k]
                    if c['l'] <= lvl * (1 + TOUCH):
                        prev = bars[k - 1]
                        if engulfing(prev, c) or (reversal_candle(c, lvl) and k + 1 < n and bars[k + 1]['c'] >= c['c']):
                            pa_at = k
                        break
                if pa_at is not None and n - 1 - pa_at < PA_FRESH:
                    r = _ready(lvl, bars[pa_at]['c'], 'breakout_retest', 1.0, nxt_res(bars[pa_at]['c']))
                    if r: return r
                if i == n - 3:
                    r = _ready(lvl, third['c'], 'breakout_third', 0.4, nxt_res(third['c']))
                    if r: return r
                return dict(state=S_RETEST, level=round(lvl, 3), entry=round(third['c'], 3),
                            stop=round(lvl * STOP_BELOW, 3), size_split=0.4, target=nxt_res(third['c']),
                            method='breakout_third', why='40% at the third close, 60% waits for the retest')

    for j in range(n - 1, max(n - 4, 40), -1):
        b = bars[j]
        hits = [s for s in levels(bars[:j], b['c'])[0]
                if b['l'] < s * SWEEP_UNDER and b['c'] > s and close * (1 - LEVEL_NEAR) <= s <= close]
        for lvl in sorted(hits, reverse=True):
            if any(x['c'] < lvl for x in bars[j + 1:]):
                continue
            if j >= n - 2:
                return dict(state=S_SUP, level=round(lvl, 3), why='swept the support, confirmation still to come')
            r = _ready(lvl, bars[j + 2]['c'], 'false_breakdown', 1.0, nxt_res(bars[j + 2]['c']))
            if r: return r

    for j in range(n - 1, max(n - 4, 40), -1):
        hits = [s for s in levels(bars[:j + 1], bars[j]['c'])[0]
                if close * (1 - LEVEL_NEAR) <= s <= close * 1.005 and reversal_candle(bars[j], s)]
        for lvl in sorted(hits, reverse=True):
            if any(x['c'] < lvl for x in bars[j + 1:]):
                continue
            if j >= n - 2:
                return dict(state=S_SUP, level=round(lvl, 3), why='reversal candle at the support, confirmation still to come')
            r = _ready(lvl, bars[j + 2]['c'], 'reversal_third', 1.0, nxt_res(bars[j + 2]['c']))
            if r: return r

    if sup:
        lvl = max(sup)
        if close >= lvl and (close - lvl) / close <= near_sup:
            return dict(state=S_SUP, level=round(lvl, 3), why='at the support, no reaction candle yet')
    return dict(state=S_NONE, why='no level, no sequence')
