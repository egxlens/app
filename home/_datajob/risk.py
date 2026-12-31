# -*- coding: utf-8 -*-
"""The app's own risk and طياري classification, computed exactly the way the client does.

The client never stores a risk label; it derives it from the last 14 sessions:
    atr    = mean(true range over the last 14 bars)
    ratio  = atr / close        < 0.02 low   <= 0.035 mid   otherwise high
and it raises a طياري warning when any of these holds:
    price < 1 EGP, ATR% > 7, price < 5 with ATR% > 4, risk == high,
    20-session average turnover < 750,000 EGP.

Bars come from the Yahoo chart API (the app's own source). When Yahoo has no usable
series for a symbol, the stock's own EGX history carried in the previous snap
(OWN_HIST) is used instead, which is what the app falls back to as well.
"""
import json
import datetime
import urllib.request
import concurrent.futures as cf

MIN_TURN = 750000          # سيولة ضعيفة
ATR_HIGH = 0.035           # risk high
ATR_LOW = 0.02             # risk low
PRICE_TINY = 1             # سعر أقل من جنيه
PRICE_SMALL = 5            # سعر صغير
ATR_LOUD = 7               # تذبذب أكثر من ٧٪
ATR_SMALL_LOUD = 4


def _yahoo(sym):
    url = 'https://query1.finance.yahoo.com/v8/finance/chart/%s.CA?range=1y&interval=1d' % sym
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=20))
        r = d['chart']['result'][0]
        q = r['indicators']['quote'][0]
        bars = [(t, o, h, l, c, v) for t, o, h, l, c, v in
                zip(r['timestamp'], q['open'], q['high'], q['low'], q['close'], q['volume'])
                if None not in (o, h, l, c)]
        return bars or None
    except Exception:
        return None


def _own(hist):
    out = []
    for b in hist or []:
        if isinstance(b, list) and len(b) == 6 and b[2] >= b[3] and b[3] > 0:
            ts = None
            try:
                ts = int(datetime.datetime.strptime(str(b[0])[:10], '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc).timestamp())
            except Exception:
                ts = None
            out.append((ts, b[1], b[2], b[3], b[4], b[5]))
    return out or None


def _atr(bars):
    trs = []
    for i in range(max(1, len(bars) - 15), len(bars)):
        t, o, h, l, c, v = bars[i]
        pc = bars[i - 1][4]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return (sum(trs) / len(trs)) if trs else None


def _turn20(bars, close):
    vs = [b[5] for b in bars if b[5] and b[5] > 0][-20:]
    return (sum(vs) / len(vs) * close) if vs else None


def flags(close, ap, t20, rk):
    f = []
    if close < PRICE_TINY:
        f.append('سعر أقل من جنيه')
    if ap is not None and ap > ATR_LOUD:
        f.append('تذبذب أكثر من ٧٪ في اليوم')
    elif ap is not None and close < PRICE_SMALL and ap > ATR_SMALL_LOUD:
        f.append('سعر صغير وتذبذب أكثر من ٤٪')
    if rk == 'high':
        f.append('مخاطرة مرتفعة')
    if t20 is not None and t20 < MIN_TURN:
        f.append('سيولة ضعيفة')
    return f


def build(px, own_hist=None, tayari=None, session=None, workers=8):
    """Return {sym: {atrPct, risk, turn20, flags, src}} for every priced symbol."""
    px = px or {}
    own_hist = own_hist or {}
    tayari = set(tayari or [])
    syms = [s for s, r in px.items() if isinstance(r, dict) and (r.get('closePrice') or 0) > 0]
    fetched = {}
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for s, b in zip(syms, ex.map(_yahoo, syms)):
            if b:
                fetched[s] = b
    out = {}
    for s in syms:
        close = px[s]['closePrice']
        bars = fetched.get(s)
        if bars:
            last = [x for x in bars if x[4]][-1]
            # Yahoo often lags the official close by a session or two. Accept a recent
            # series on the same scale; refuse one that is months old or on another scale.
            lag_ok = True
            if session and last[0]:
                try:
                    day = datetime.datetime.strptime(str(session)[:10], '%Y-%m-%d').replace(tzinfo=datetime.timezone.utc).timestamp()
                    lag_ok = (day - last[0]) <= 10 * 86400
                except Exception:
                    lag_ok = True
            if not lag_ok or not (0.75 <= last[4] / close <= 1.33):
                bars = None
        src = 'yahoo' if bars else None
        if not bars:
            bars = _own(own_hist.get(s))
            src = 'own' if bars else None
        if not bars or len(bars) < 5:
            out[s] = {'atrPct': None, 'risk': None, 'turn20': None,
                      'flags': ['مفيش بيانات تذبذب'], 'src': None}
            continue
        atr = _atr(bars)
        ap = None if not atr or not close else round(atr / close * 1000) / 10
        ratio = (atr / close) if (atr and close) else None
        rk = None if ratio is None else ('low' if ratio < ATR_LOW else ('mid' if ratio <= ATR_HIGH else 'high'))
        t20 = _turn20(bars, close)
        f = flags(close, ap, t20, rk)
        if s in tayari and 'في قايمة الطياري' not in f:
            f.append('في قايمة الطياري')
        out[s] = {'atrPct': ap, 'risk': rk, 'turn20': t20, 'flags': f, 'src': src}
    return out
