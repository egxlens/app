#!/usr/bin/env python3
"""Scan EGX tickers on Yahoo Finance, rank opportunities, emit src/sniper.ts."""
import json, math, os, time, urllib.request, sys

CANDIDATES = ['COMI','ETEL','SWDY','HRHO','NIPH','SEIG','TMGH','EAST','ABUK','MFPC','SKPC','ALCN','AMOC','ISPH','CLHO','ORAS','ORWE','PHDC','TALM','HELI','JUFO','BTFH','RAYA','FWRY','ADIB','CIRA','MASR','ACAMD','ARCC','CCAP','OCDI','ATQA','MCQE','PRCL','ISMQ','EMFD','AMER','EGTS','ORHD','EFID','SUGR','BINV','CICH','CSAG','DOMT','AMIA','MTIE','ASCM','POUL','EGBE','ATLC','ELEC','GTWL','MPCI','BIOC','ZMID','MAAL','LUTS','AMES','LCSW','EGAL','GBCO','INFI','MPCO','KABO','EGCH','EFIH','ARAB','SVCE','ZEOT','MBSC','AJWA','MCRO','CANA','HDBK','PHAR','ELSH','AFMC','COSG','MENA','ACGC','AIFI','ETRS','SCEM','OIH','RUBX','GRCA','DTPP','ICFC','CERA','MPRC','CAED','GIHD','IEEC','KZPC','SIPC','ENGC','MHOT','COPR','GDWA','RMDA','MBEG','EEII','SAUD','CCRS','RACC','GGCC','DAPH','ELKA','SDTI','FAIT','MOSC','PRDC','SPIN','UEGC','IRON','MICH','PRMH','MOIN','MILS','NCCW','MOED','ASPI','AXPH','OFH','AREH','SNFC','MOIL','DSCW','UNIP','EGREF','CNFN','ADCI','NINH','ROTO','CIEB','EHDR','EXPA','CPCI','SMFR','EFIC','OBRI','AALR','SPMD','FAITA','ODIN','MEPA','ADPC','RREI','CEFM','ISMA','KWIN','NHPS','SCFM','ICID','EASB','OLFI','EGAS','IFAP','GSSC','ALUM','EBSC','IDRE','NAHO','UNIT','OCPH','EALR','WKOL','FERC','AFDI','EPCO','MIPH','SCTS','ECAP','EDFM','UEFM','MFSC','GMCI','PHTV','ELWA','WCDF','EGSA','NEDA','MMAT','EOSB','RAKT','ELNA','TRTO']

EGX_HEADERS = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json', 'x-egx-bff-request': '1', 'x-egx-bff-client': 'web'}

# Why the last egx_market_watch() came back empty: 'empty' (feed answered with no rows) or 'error'.
WATCH_FAIL = None

def egx_market_watch(retries=None, wait=None):
    """One official EGX market-watch snapshot, keyed by Reuters symbol.

    Before the session starts the feed can answer with an empty list. Wait and
    retry a few times so an early scheduled run still succeeds once data lands.
    An empty snapshot is never returned: after the last attempt this returns None
    and the caller refuses to publish.
    """
    if retries is None:
        try: retries = max(1, int(os.environ.get('EGX_WATCH_RETRIES', '6')))
        except ValueError: retries = 6
    if wait is None:
        try: wait = max(0, int(os.environ.get('EGX_WATCH_WAIT', '60')))
        except ValueError: wait = 60
    url = 'https://beta.egx.com.eg/api/bff/egx/market-watch?Page=1&PageSize=400&SortBy=value&SortDescending=true'
    last = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers=EGX_HEADERS)
            with urllib.request.urlopen(req, timeout=20) as r:
                d = json.loads(r.read())
            items = d['data']['data'] if isinstance(d.get('data'), dict) else d['data']
            out = {}
            for it in items:
                sym = (it.get('reuters') or '').replace('.CA', '').strip()
                close = it.get('closePrice')
                if sym and close is not None:
                    out[sym] = {k: it.get(k) for k in ('closePrice','prevClose','openPrice','high','low','volume','value','trades','lastTradeDate','writeTime','mc','sectorA','nameA')}
            if out:
                if attempt > 1:
                    print('market-watch: %d rows after %d attempts' % (len(out), attempt), file=sys.stderr)
                return out
            last = 'feed returned an empty list'
            print('market-watch: empty list on attempt %d/%d' % (attempt, retries), file=sys.stderr)
        except Exception as e:
            last = e
            print('market-watch: attempt %d/%d failed: %s' % (attempt, retries, e), file=sys.stderr)
        if attempt < retries:
            time.sleep(wait)
    print('EGX market-watch FAILED after %d attempts: %s' % (retries, last), file=sys.stderr)
    global WATCH_FAIL
    WATCH_FAIL = 'empty' if isinstance(last, str) else 'error'
    return None

def egx_market_status():
    """Official EGX market status: (status_Ar, statusDate) or None."""
    url = 'https://beta.egx.com.eg/api/bff/egx/market-status'
    try:
        req = urllib.request.Request(url, headers=EGX_HEADERS)
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.loads(r.read())
        dd = d.get('data') or {}
        return dd.get('status_Ar') or dd.get('status') or '', dd.get('statusDate') or ''
    except Exception as e:
        print('EGX market-status FAILED:', e, file=sys.stderr)
        return None

def fetch(sym):
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}.CA?range=1y&interval=1d'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            _raw = r.read()
            d = json.loads(_raw)
        # keep the raw chart so the daily job can publish app bars (make_bars.py)
        try:
            _bd = os.path.join(os.environ.get('EGX_OUT_DIR', '/downloads/egx-lens'), 'yahoo')
            os.makedirs(_bd, exist_ok=True)
            open(os.path.join(_bd, sym.upper() + '.json'), 'wb').write(_raw)
        except Exception:
            pass
    except Exception as e:
        return None
    res = d.get('chart', {}).get('result')
    if not res: return None
    res = res[0]
    ts = res.get('timestamp') or []
    q = res['indicators']['quote'][0]
    bars = []
    for i, t in enumerate(ts):
        c, h, l, o = q['close'][i], q['high'][i], q['low'][i], q['open'][i]
        v = q['volume'][i] or 0
        if c is None or h is None or l is None: continue
        bars.append(dict(t=t*1000, o=o or c, h=h, l=l, c=c, v=v))
    if len(bars) < 130: return None
    name = (res.get('meta') or {}).get('longName') or sym
    return name, bars

def entry_zone(bars):
    # educational entry zone: from the lowest low of the last 30 sessions up to the lower of (20-day average close, that low + 3%)
    if len(bars) < 30: return None
    lo = min(b['l'] for b in bars[-30:])
    av = sum(b['c'] for b in bars[-20:]) / 20
    hi = min(av, lo * 1.03)
    if not (lo > 0) or not (hi >= lo * 1.005): return None
    return round(lo, 4), round(hi, 4)

def sma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None

# Daily cluster: how many independent tools sit in one narrow zone around the
# close (fib levels of the year range, tested pivots, MA20/MA50, 36-bar trend).
# Same math as the app's EgxClus so the card line matches the live scan.
def egx_clus(bars):
    try:
        if not bars or len(bars) < 60:
            return dict(n=0, t=[], lo=0, hi=0, d=99)
        w = bars[-250:]
        p = w[-1]['c']
        hi = max(b['h'] for b in w); lo = min(b['l'] for b in w)
        if not (hi > lo) or not (p > 0):
            return dict(n=0, t=[], lo=0, hi=0, d=99)
        FB = 'فيبوناتشي'; SR = 'دعم/مقاومة'
        L = [[hi - (hi - lo) * f, FB] for f in (0.236, 0.382, 0.5, 0.618, 0.786)]
        for i in range(2, len(w) - 2):
            isH = isL = True
            for k in range(i - 2, i + 3):
                if k == i: continue
                if w[k]['h'] > w[i]['h']: isH = False
                if w[k]['l'] < w[i]['l']: isL = False
            if isH: L.append([w[i]['h'], SR])
            if isL: L.append([w[i]['l'], SR])
        c = [b['c'] for b in w]
        a20 = sma(c, 20); a50 = sma(c, 50)
        if a20: L.append([a20, 'متوسط ٢٠'])
        if a50: L.append([a50, 'متوسط ٥٠'])
        k = min(36, len(c)); ys = c[-k:]; mx = (k - 1) / 2.0
        my = sum(ys) / float(k)
        den = sum((j - mx) * (j - mx) for j in range(k))
        num = sum((j - mx) * (ys[j] - my) for j in range(k))
        sl = (num / den) if den else 0.0
        L.append([my + sl * (k - 1 - mx), 'ترند'])
        L = [x for x in L if x[0] > 0]
        L.sort(key=lambda x: x[0])
        best = dict(n=0, t=[], lo=0, hi=0, d=99)
        groups = []
        for lv in L:
            if groups and abs(lv[0] - groups[-1][0][0]) / groups[-1][0][0] <= 0.02:
                groups[-1].append(lv); continue
            groups.append([lv])
        for g in groups:
            t = []
            zl = zh = g[0][0]
            for lv in g:
                if lv[1] not in t: t.append(lv[1])
                zl = min(zl, lv[0]); zh = max(zh, lv[0])
            if len(t) >= 2 and zl > 0 and (zh - zl) / zl <= 0.06:
                d = 0.0 if zl <= p <= zh else min(abs(p - zl), abs(p - zh)) / p * 100
                if d <= 5 and (len(t) > best['n'] or (len(t) == best['n'] and d < best['d'])):
                    best = dict(n=len(t), t=t, lo=round(zl, 2), hi=round(zh, 2), d=round(d, 1))
        return best
    except Exception:
        return dict(n=0, t=[], lo=0, hi=0, d=99)

def atr14(bars):
    trs = []
    for i in range(max(1, len(bars)-15), len(bars)):
        b, pc = bars[i], bars[i-1]['c']
        trs.append(max(b['h']-b['l'], abs(b['h']-pc), abs(b['l']-pc)))
    return sum(trs)/len(trs) if trs else None

def levels(bars, current_price=None):
    """Replicate the App.tsx approach loosely: swing highs/lows over 6m + floor pivots."""
    recent = bars[-126:]
    highs = [b['h'] for b in recent]; lows = [b['l'] for b in recent]
    last = current_price if current_price is not None else bars[-1]['c']
    # swing points
    res, sup = [], []
    for i in range(2, len(recent)-2):
        h = recent[i]['h']; l = recent[i]['l']
        if h == max(x['h'] for x in recent[i-2:i+3]): res.append(h)
        if l == min(x['l'] for x in recent[i-2:i+3]): sup.append(l)
    # floor pivots from last month
    m = bars[-21:]
    p = (max(b['h'] for b in m) + min(b['l'] for b in m) + m[-1]['c']) / 3
    res += [2*p - min(b['l'] for b in m)]
    sup += [2*p - max(b['h'] for b in m)]
    res = sorted({round(x,3) for x in res if x > last})
    sup = sorted({round(x,3) for x in sup if x < last}, reverse=True)
    return sup, res

def touch_count(bars, level, pct=0.008, exclude_last=False):
    """How many separate times price came back to this level in the last 6 months.

    exclude_last=True drops the current session from the count: a level price is
    sitting on today is not yet a tested support, it is the live test. Callers
    that count touches for a setup use that mode and report the current-session
    touch separately via touched_today().
    """
    seq = bars[-126:-1] if (exclude_last and len(bars) > 1) else bars[-126:]
    visits, touching = 0, False
    for b in seq:
        hit = abs(b['l']-level)/level <= pct or (b['l'] <= level <= b['h'])
        if hit and not touching:
            visits += 1
        touching = hit
    return visits

def touched_today(bars, level, pct=0.008):
    """True when the latest session's range already reaches this level."""
    if not bars: return False
    b = bars[-1]
    return abs(b['l']-level)/level <= pct or (b['l'] <= level <= b['h'])

def empirical_days(bars, entry, stop, t1):
    durs = []
    for i in range(len(bars)-130, len(bars)-3):
        if i < 0: continue
        c = bars[i]['c']
        if not (entry * 0.995 <= c <= entry * 1.02): continue
        for j in range(i+1, min(i+41, len(bars))):
            if bars[j]['l'] <= stop: break
            if bars[j]['h'] >= t1:
                durs.append(j - i); break
    if len(durs) >= 2:
        durs.sort()
        return durs[len(durs)//2]
    return None

def pattern(b):
    rng = b['h'] - b['l']
    if rng <= 0: return None
    body = abs(b['c'] - b['o']); bull = b['c'] >= b['o']
    lw = min(b['c'], b['o']) - b['l']; uw = b['h'] - max(b['c'], b['o'])
    if bull and lw >= rng*0.45 and uw <= rng*0.2: return 'hammer'
    if bull and body >= rng*0.65: return 'marubozu'
    return None

def bucket_of(days):
    """Trade-duration bucket matching the chart tab's horizon chips."""
    if days is None: return 'swing'
    if days <= 3: return 'spec'
    if days <= 14: return 'swing'
    return 'inv'

def risk_tier(atr, close):
    """Same thresholds as the chart risk chip: ATR14/price."""
    if not atr or not close: return None
    r = atr / close
    if r < 0.02: return 'low'
    if r <= 0.035: return 'mid'
    return 'high'

def volatility_fields(bars, close):
    """v3.8 (Ahmed): data for the طياري (speculative) warning - ATR14 as % of
    price and average 20-session turnover in EGP. Presentation only."""
    atr = atr14(bars)
    atr_pct = round(atr / close * 100, 1) if atr and close else None
    vavg = sma([b['v'] for b in bars if b['v'] > 0][-20:] or [0], 20)
    turn20 = round(vavg * close, -3) if vavg and close else None
    return atr_pct, turn20

def is_tayari(close, atr_pct, turn20):
    """v3.8 (Ahmed): mirror of src/tayari.ts - speculative / penny flag for the
    الأسهم الطيارة screen. Any one condition flags the stock."""
    if not close or close <= 0: return False
    if close < 1: return True
    if turn20 is not None and turn20 < 750000: return True
    if close < 5 and atr_pct is not None and atr_pct > 4: return True
    if atr_pct is not None and atr_pct > 7: return True
    return False

def duration_label(days):
    n = ar(days, 0)
    if days <= 1: return 'جلسة أو اتنين'
    if days <= 5: return 'أيام قليلة (~' + n + ' جلسات)'
    if days <= 12: return 'أسبوع لأسبوعين (~' + n + ' جلسات)'
    if days <= 25: return '٢ لـ٤ أسابيع (~' + n + ' جلسة)'
    return 'أكتر من شهر (~' + n + ' جلسة)'

AR_DIG = str.maketrans('0123456789.', '٠١٢٣٤٥٦٧٨٩.')
def ar(x, nd=2):
    return f'{x:.{nd}f}'.translate(AR_DIG)

# v3.6 (Ahmed): استثمار gets its own honest long-horizon pass instead of
# whatever the short-term scan happened to tag >14 sessions (usually nothing).
# Selection only: long-term uptrend + price near a MAJOR (well-tested) support.
# The entry/stop/target shown reuse the exact same level and stop math as the
# short-term pass; only the candidate filter and the target choice differ
# (farthest of 3 resistances, mirroring the chart tab's استثمار horizon).
def analyze_inv(sym, name, bars, current_price=None):
    last = bars[-1]
    close = current_price if current_price is not None else last['c']
    closes = [b['c'] for b in bars]
    s50, s100 = sma(closes, 50), sma(closes, 100)
    if s50 is None or s100 is None: return None
    if not (close > s100 and s50 > s100): return None  # long-horizon uptrend
    sup, res = levels(bars, close)
    if not sup: return None
    support = sup[0]
    dist = (close - support) / close
    if dist < -0.005 or dist > 0.06: return None
    entry = round(close, 3)  # near the major support
    touches = touch_count(bars, support, exclude_last=True)
    tday = touched_today(bars, support)
    if touches < 3: return None  # major = tested
    stop = round(support * 0.97, 3)  # buffer below historical support; entry is current EGX snapshot close
    hi52 = max(b['h'] for b in bars)
    # farthest of the first 3 resistances, like the chart tab's استثمار horizon
    t1 = res[2] if len(res) > 2 else (res[1] if len(res) > 1 else (res[0] if res else None))
    far = 'أبعد مقاومة في البيانات'
    if t1 is None or t1 < entry * 1.06:
        if hi52 >= close * 1.08:
            t1, far = hi52, 'أعلى سعر في سنة'
        else:
            return None
    t1 = round(t1, 3)
    risk = entry - stop; rew = t1 - entry
    if risk <= 0 or rew / risk < 1.5: return None
    atr = atr14(bars)
    score = touches + min(rew / risk, 3) + min(((t1 - close) / close) * 25, 3)
    reason = ('اتجاه صاعد على المدى الطويل (متوسط ٥٠ يوم فوق ١٠٠ يوم والسعر فوقهم)، والسعر قريب من دعم رئيسي ' + ar(entry) +
              ' ارتد منه حوالي ' + ar(touches, 0) + ' مرات في ٦ شهور — الهدف المعروض هو ' + far + ' ' + ar(t1) +
              ' والوقف ' + ar(stop) + ' تحت الدعم')
    return dict(sym=sym, name=name, close=round(close,3), entry=entry, stop=stop, t1=t1,
                rr=round(rew/risk,2), days=None, duration='٣ لـ٦ شهور (مدة طويلة)',
                bucket='inv', risk=risk_tier(atr, close) or 'mid',
                atrPct=volatility_fields(bars, close)[0], turn20=volatility_fields(bars, close)[1],
                reason=reason, score=round(score,2), cl=egx_clus(bars),
                last_date=time.strftime('%Y-%m-%d', time.gmtime(last['t']/1000)))

# Closest-to-qualifying: real uptrends whose price is just too far above their
# major support today. Shown under a clear "watch, don't enter" label when
# استثمار has no picks — never dressed up as opportunities.
def analyze_inv_near(sym, name, bars, current_price=None):
    last = bars[-1]
    close = current_price if current_price is not None else last['c']
    closes = [b['c'] for b in bars]
    s50, s100 = sma(closes, 50), sma(closes, 100)
    if s50 is None or s100 is None: return None
    if not (close > s100 and s50 > s100): return None
    sup, _ = levels(bars, close)
    if not sup: return None
    support = sup[0]
    dist = (close - support) / close
    if dist <= 0.06 or dist > 0.2: return None
    entry = round(close, 3)
    touches = touch_count(bars, support, exclude_last=True)
    tday = touched_today(bars, support)
    if touches < 3: return None
    atr_pct, turn20 = volatility_fields(bars, close)
    return dict(sym=sym, name=name, close=round(close,3), distPct=dist*100, touches=touches,
                atrPct=atr_pct, turn20=turn20, cl=egx_clus(bars),
                note='اتجاهه صاعد على المدى الطويل، بس سعره أعلى من دعمه الرئيسي ' + ar(support) +
                     ' بحوالي ' + ar(dist*100, 1) + '٪ — الفكرة الاستثمارية تتحسن لو قرب من الدعم تاني')

def analyze(sym, name, bars, current_price=None):
    last = bars[-1]
    close = current_price if current_price is not None else last['c']
    closes = [b['c'] for b in bars]
    s20, s50 = sma(closes, 20), sma(closes, 50)
    sup, res = levels(bars, close)
    if not sup or not res: return None
    support = sup[0]
    dist = (close - support) / close
    if dist < -0.005 or dist > 0.03: return None  # near historical support only
    entry = round(close, 3)
    t1 = res[0]
    atr = atr14(bars)
    # v2 (Ahmed, 7 Dec): the stop sits one ATR14 under the support that carries the
    # setup, instead of a flat 3% under it. These names move 3-4.5% a day, so the old
    # stop sat inside one day's noise and ordinary movement took it out.
    stop = round(support - atr, 3) if atr else round(support * 0.97, 3)
    if stop >= entry: stop = round(min(support * 0.97, entry * 0.99), 3)
    risk = entry - stop; rew = t1 - entry
    if risk <= 0 or rew / risk < 1.2: return None
    touches = touch_count(bars, support, exclude_last=True)
    tday = touched_today(bars, support)
    if touches < 3: return None
    days = empirical_days(bars, entry, stop, t1)
    if days is None and atr:
        days = max(2, round((t1 - entry) / (atr * 0.6)))
    vavg = sma([b['v'] for b in bars if b['v'] > 0][-20:] or [0], 20)
    vol_ok = False if current_price is not None else (vavg and last['v'] >= vavg * 0.9)
    above20 = s20 and close >= s20
    above50 = s50 and close >= s50
    pat = None if current_price is not None else pattern(last)
    score = 0
    score += touches
    if above50: score += 2
    if above20: score += 1
    if vol_ok: score += 2
    if pat: score += 1.5
    score += min(rew/risk, 3)
    # reason line
    bits = [f'الدخول التعليمي عند لقطة الإغلاق {ar(entry)}، وأقرب دعم تاريخي {ar(support)} ارتد منه حوالي {ar(touches,0)} مرات في ٦ شهور']
    if tday: bits.append('والدعم اتلمس كمان في جلسة النهاردة — اللمسة دي مش محسوبة في العدد')
    if current_price is not None: bits.append('السعر الحالي من لقطة البورصة الرسمية؛ الدعوم والمقاومات من حركة السهم الأخيرة')
    if above50: bits.append('فوق متوسط ٥٠ يوم')
    elif above20: bits.append('فوق متوسط ٢٠ يوم')
    if vol_ok: bits.append('والتداول ماشي كويس')
    if pat == 'hammer': bits.append('والشمعة الأخيرة هامر')
    elif pat == 'marubozu': bits.append('والشمعة الأخيرة صاعدة قوية')
    reason = '، '.join(bits)
    return dict(sym=sym, name=name, close=round(close,3), entry=entry, stop=stop, t1=t1,
                rr=round(rew/risk,2), days=days, duration=duration_label(days or 99),
                bucket=bucket_of(days), risk=risk_tier(atr, close) or 'mid',
                atrPct=volatility_fields(bars, close)[0], turn20=volatility_fields(bars, close)[1],
                reason=reason, score=round(score,2), touches=touches, touchedToday=tday,
                cl=egx_clus(bars),
                last_date=time.strftime('%Y-%m-%d', time.gmtime(last['t']/1000)))

SNAP_APPLY = "\nexport const SNIPER_BAKED_GEN = SNIPER_GEN;\n// Fresh-data hook: snap-boot.ts passes a validated daily snapshot (same shapes as the exports above). Arrays/objects are\n// refilled in place and the text/number exports are live bindings, so every importer sees the new values.\nexport function applySnap(s: any): boolean {\n  try {\n    const okPick = (x: any) => x && typeof x.sym === 'string' && [x.close, x.entry, x.stop, x.t1].every((n: any) => typeof n === 'number' && isFinite(n) && n > 0);\n    if (!s || typeof s !== 'object' || s.v !== 1) return false;\n    if (!Array.isArray(s.SNIPER_PICKS) || s.SNIPER_PICKS.length > 40 || !s.SNIPER_PICKS.every(okPick)) return false;\n    if (!Array.isArray(s.SNIPER_INV) || s.SNIPER_INV.length > 40 || !s.SNIPER_INV.every(okPick)) return false;\n    if (!Array.isArray(s.SNIPER_INV_NEAR) || !Array.isArray(s.TAYARI_LIST) || s.TAYARI_LIST.length > 400) return false;\n    if (!s.EGX_SNAPSHOT_MOVERS || !Array.isArray(s.EGX_SNAPSHOT_MOVERS.up) || !Array.isArray(s.EGX_SNAPSHOT_MOVERS.dn)) return false;\n    if (!s.EGX_SNAPSHOT_PRICES || typeof s.EGX_SNAPSHOT_PRICES !== 'object' || !s.SNIPER_EGX || typeof s.SNIPER_EGX !== 'object') return false;\n    if (![s.SNIPER_AT, s.SNIPER_LAST_DATE, s.SNIPER_SOURCE_LABEL, s.SNIPER_TECHNICAL_DATE].every((t: any) => typeof t === 'string' && t.length > 0)) return false;\n    if (typeof s.SNIPER_UNIVERSE !== 'number' || typeof s.SNIPER_GEN !== 'number' || s.SNIPER_GEN <= SNIPER_GEN) return false;\n    const okHist = s.OWN_HIST === undefined || (s.OWN_HIST && typeof s.OWN_HIST === 'object' && Object.keys(s.OWN_HIST).length < 400 && Object.values(s.OWN_HIST).every((a: any) => Array.isArray(a) && a.length <= 400 && a.every((b: any) => Array.isArray(b) && b.length === 6 && typeof b[0] === 'string' && b.slice(1).every((n: any) => typeof n === 'number' && isFinite(n)))));\n    if (!okHist) return false;\n    const fill = (a: any[], b: any[]) => { a.length = 0; for (const x of b) a.push(x); };\n    const fillO = (a: any, b: any) => { for (const k of Object.keys(a)) delete a[k]; Object.assign(a, b); };\n    fill(SNIPER_PICKS, s.SNIPER_PICKS); fill(SNIPER_INV, s.SNIPER_INV); fill(SNIPER_INV_NEAR, s.SNIPER_INV_NEAR); fill(TAYARI_LIST, s.TAYARI_LIST);\n    fillO(EGX_SNAPSHOT_MOVERS, s.EGX_SNAPSHOT_MOVERS); fillO(EGX_SNAPSHOT_PRICES, s.EGX_SNAPSHOT_PRICES); fillO(SNIPER_EGX, s.SNIPER_EGX); if (s.OWN_HIST) fillO(OWN_HIST, s.OWN_HIST);\n    SNIPER_AT = s.SNIPER_AT; SNIPER_LAST_DATE = s.SNIPER_LAST_DATE; SNIPER_SOURCE_LABEL = s.SNIPER_SOURCE_LABEL;\n    SNIPER_TECHNICAL_DATE = s.SNIPER_TECHNICAL_DATE; SNIPER_UNIVERSE = s.SNIPER_UNIVERSE; SNIPER_GEN = s.SNIPER_GEN;\n    return true;\n  } catch { return false; }\n}\n"
SNAP_LETS = ['SNIPER_AT', 'SNIPER_LAST_DATE', 'SNIPER_SOURCE_LABEL', 'SNIPER_TECHNICAL_DATE', 'SNIPER_UNIVERSE']
def snap_finalize(js):
    """Live bindings + applySnap so the app can load the daily snapshot without a new install."""
    import re as _re
    for n in SNAP_LETS:
        js = _re.sub(r'^export const %s =' % n, 'export let %s =' % n, js, flags=_re.M)
    js = _re.sub(r'^export let SNIPER_AT =', 'export let SNIPER_GEN = %d;\nexport let SNIPER_AT =' % int(time.time()), js, count=1, flags=_re.M)
    return js + SNAP_APPLY


def _bar_ms(session):
    import calendar, datetime as _dt
    y, m, d = (int(x) for x in session.split('-'))
    return calendar.timegm(_dt.datetime(y, m, d, 12, 0, 0).timetuple()) * 1000

def append_session_bar(bars, row, session):
    """Append the exchange snapshot's own daily bar when the vendor feed lags a session.

    Only when the snapshot's session is ahead of the last bar and the stock actually traded it,
    and only after the appended bar agrees with the snapshot on close, high, low and volume.
    The bar is labelled src='exchange' so it can be told apart from a vendor bar later, and it is
    never appended over a session the vendor already has.
    """
    if not bars: return bars, 'skip:nobars'
    import time as _t
    try:
        lastd = _t.strftime('%Y-%m-%d', _t.gmtime((bars[-1].get('t') or 0) / 1000))
    except Exception:
        return bars, 'skip:badlast'
    if lastd >= session: return bars, 'already'
    if str(row.get('writeTime') or '')[:8] != session.replace('-', ''): return bars, 'skip:notthissession'
    if (row.get('volume') or 0) <= 0 or (row.get('trades') or 0) <= 0: return bars, 'skip:notraded'
    try:
        o = float(row.get('openPrice')); h = float(row.get('high')); l = float(row.get('low'))
        c = float(row.get('closePrice')); v = float(row.get('volume'))
    except Exception:
        return bars, 'skip:fields'
    if not (c > 0 and h > 0 and l > 0 and o > 0): return bars, 'skip:fields'
    if not (l <= min(o, c) and h >= max(o, c) and l <= c <= h): return bars, 'skip:ohlc'
    if abs(c - float(row.get('closePrice'))) > 1e-9: return bars, 'skip:close'
    bar = dict(t=_bar_ms(session), o=o, h=h, l=l, c=c, v=v, src='exchange', asof=str(row.get('writeTime') or ''))
    return bars + [bar], 'appended'

def main():
    egx = egx_market_watch()
    # The exchange endpoint sometimes hands back a partial list: on 30 Dec CPME, GPPL and eight
    # other names were missing from the read at scan time and present four minutes later, and the
    # snapshot built on that read silently kept yesterday's prices for them. Read again until the
    # universe is actually complete, keeping the newer row for every symbol.
    try:
        _sd8 = session.replace('-', '')
        for _try in range(3):
            _have = sum(1 for _s in CANDIDATES if _s in egx)
            _fresh = sum(1 for _s in CANDIDATES
                         if str((egx.get(_s) or {}).get('writeTime') or '')[:8] == _sd8
                         and ((egx.get(_s) or {}).get('volume') or 0) > 0)
            print('feed read %d: %d/%d candidates present, %d dated this session'
                  % (_try + 1, _have, len(CANDIDATES), _fresh), file=sys.stderr)
            if _have >= len(CANDIDATES) and _fresh >= 0.97 * len(CANDIDATES):
                break
            if _try == 2:
                print('feed still incomplete after 3 reads', file=sys.stderr)
                break
            time.sleep(60)
            _more = egx_market_watch() or {}
            for _s, _r in _more.items():
                if str(_r.get('writeTime') or '') >= str((egx.get(_s) or {}).get('writeTime') or ''):
                    egx[_s] = _r
    except Exception as _e:
        print('feed coverage check skipped', repr(_e)[:120], file=sys.stderr)
    if not egx:
        # The feed is empty before the session opens. That is not a failure: keep the published
        # snapshot and exit 0. A real outage, or anything after the close, still fails.
        import datetime as _dt
        try:
            from zoneinfo import ZoneInfo
            _now = _dt.datetime.now(ZoneInfo('Africa/Cairo'))
        except Exception:
            _now = _dt.datetime.utcnow() + _dt.timedelta(hours=2)
        _after_close = (_now.hour * 100 + _now.minute) >= 1500
        if os.environ.get('EGX_REQUIRE_FRESH', '') == '1' or _after_close or WATCH_FAIL != 'empty':
            raise SystemExit('Official EGX market-watch snapshot unavailable; refusing to refresh snapshot.')
        _od = os.environ.get('EGX_OUT_DIR') or ''
        if _od:
            try:
                os.makedirs(_od, exist_ok=True)
                open(os.path.join(_od, 'empty.flag'), 'w').write(_now.strftime('%Y-%m-%dT%H:%M'))
            except Exception:
                pass
        print('no new data before the open - nothing to publish (Cairo %s)' % _now.strftime('%Y-%m-%d %H:%M'), file=sys.stderr)
        return
    # Session date = the date the official snapshot was written for (EGX's own lastTradeDate field lags one session).
    from collections import Counter
    wd = Counter((r.get('writeTime') or '')[:8] for r in egx.values() if (r.get('writeTime') or '')[:8].isdigit())
    if len(egx) < 150 or not wd:
        raise SystemExit('Official EGX snapshot too small or undated (' + str(len(egx)) + ' rows); refusing to refresh snapshot.')
    sd8, sdn = wd.most_common(1)[0]
    if sdn < 0.6 * len(egx):
        raise SystemExit('Official EGX snapshot rows carry mixed write dates ' + str(dict(wd)) + '; refusing mixed-date refresh.')
    session = sd8[:4] + '-' + sd8[4:6] + '-' + sd8[6:8]
    prev = {}; prev_hist = {}
    try:
        _pp = os.environ.get('EGX_PREV_SNAP') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'snap.json')
        if os.path.exists(_pp):
            _ps = json.load(open(_pp, encoding='utf-8'))
        else:  # packaged copy has no snap.json next to it: use the published one
            with urllib.request.urlopen('https://egxlens.github.io/app/snap.json', timeout=20) as _r:
                _ps = json.loads(_r.read())
        prev = _ps.get('EGX_SNAPSHOT_PRICES') or {}
        prev_hist = _ps.get('OWN_HIST') or {}
    except Exception as e:
        print('previous snapshot unavailable:', e, file=sys.stderr)
    notrade, carried, unavailable = [], [], []
    for sym in CANDIDATES:
        r = egx.get(sym)
        if r is None:
            pr = prev.get(sym)
            if pr and isinstance(pr.get('closePrice'), (int, float)):
                pw = str(pr.get('writeTime') or '')[:8]
                asof = (pw[:4] + '-' + pw[4:6] + '-' + pw[6:8]) if pw.isdigit() and len(pw) == 8 else str(pr.get('lastTradeDate') or '')[:10]
                egx[sym] = dict(pr, lastTradeDate=asof + 'T00:00:00', noTrade=True, asOf=asof, carried=True)
                carried.append(sym)
            else:
                unavailable.append(sym)
            continue
        wt = (r.get('writeTime') or '')[:8]
        traded = wt == sd8 and (r.get('volume') or 0) > 0
        if traded:
            r['lastTradeDate'] = session + 'T00:00:00'
        else:
            r['noTrade'] = True
            r['asOf'] = str(r.get('lastTradeDate') or '')[:10]
            notrade.append(sym)
    bad = len(carried) + len(unavailable) + len(notrade)
    print('session', session, '| no trade today:', notrade, '| carried from previous snapshot:', carried, '| unavailable:', unavailable)
    if len(carried) + len(unavailable) > 0.12 * len(CANDIDATES) or bad > 0.4 * len(CANDIDATES):
        raise SystemExit('Official EGX snapshot is missing/untraded for ' + str(bad) + ' of ' + str(len(CANDIDATES)) + ' candidates; refusing refresh (broken snapshot).')
    mstat = egx_market_status()
    out, inv_all, near_all = [], [], []
    tayari_all = []
    covered, failed = [], []
    appended, append_skip = [], []
    plan_in = {}
    zones_out = {}
    for sym in CANDIDATES:
        if sym in egx and egx[sym].get('noTrade') or sym not in egx:
            continue  # no trade this session: carried close shown in prices only, never mixed into picks
        r = fetch(sym)
        if not r:
            failed.append(sym); print(f'{sym}: NO DATA', file=sys.stderr); continue
        name, bars = r
        bars, _how = append_session_bar(bars, egx[sym], session)
        if _how == 'appended':
            appended.append(sym)
        elif _how.startswith('skip:'):
            append_skip.append(sym + ':' + _how[5:])
        cl = float(egx[sym]['closePrice'])
        if cl > 0 and abs(bars[-1]['c'] / cl - 1) > 0.25:
            failed.append(sym); print(f'{sym}: Yahoo feed far from official close, own history only', file=sys.stderr); continue
        covered.append(sym)
        plan_in[sym] = {'bars': bars, 'snap': cl}
        try:
            _z = entry_zone(bars)
            if _z: zones_out[sym] = [_z[0], _z[1], cl]
        except Exception: pass
        ap, tn = volatility_fields(bars, cl)
        if is_tayari(cl, ap, tn):
            tayari_all.append(dict(sym=sym, name=name, close=cl, atrPct=ap, turn20=tn))
        a = analyze(sym, name, bars, current_price=cl)
        if a: out.append(a)
        ai = analyze_inv(sym, name, bars, current_price=cl)
        if ai: inv_all.append(ai)
        else:
            an = analyze_inv_near(sym, name, bars, current_price=cl)
            if an: near_all.append(an)
        time.sleep(0.4)
    # Lecture-3 states (Ahmed, 18 Dec 2026): one state per scanned stock, decided by the
    # breakout / retest / reversal / false-breakdown rules, never by a score. Data only:
    # the app keeps rendering the same cards until the next release reads STATES.
    states_out = {}
    try:
        import lecture3 as _l3
        for _s, _p in plan_in.items():
            try:
                _st = _l3.state_for(_p.get('bars') or [], _p.get('snap'))
                if _st and _st.get('state'):
                    states_out[_s] = _st
            except Exception:
                pass
        print('lecture-3 states:', len(states_out))
    except Exception as _e:
        print('states skipped:', _e, file=sys.stderr)
    print('session bar from the exchange snapshot: appended', len(appended), '| skipped', len(append_skip), append_skip[:6])
    # Own daily history (official EGX snapshot OHLC) for every listed stock Yahoo cannot chart. One bar per traded session.
    own_hist = {}
    def _d8(w):
        w = str(w or '')[:8]
        return (w[:4] + '-' + w[4:6] + '-' + w[6:8]) if len(w) == 8 and w.isdigit() else None
    def _bar(d, r):
        try:
            vals = [float(r['openPrice']), float(r['high']), float(r['low']), float(r['closePrice'])]
            if min(vals) <= 0 or vals[1] < vals[2]: return None
            return [d] + vals + [int(r.get('volume') or 0)]
        except (TypeError, ValueError, KeyError): return None
    cov = set(covered)
    for sym, row in egx.items():
        if sym in cov: continue
        hist = [b for b in (prev_hist.get(sym) or []) if isinstance(b, list) and len(b) == 6]
        if not hist and not row.get('carried') and sym in prev:
            pr = prev[sym]; d = _d8(pr.get('writeTime')); b = _bar(d, pr) if d and (pr.get('volume') or 0) > 0 else None
            if b: hist.append(b)
        if not row.get('noTrade') and not row.get('carried') and (row.get('volume') or 0) > 0:
            b = _bar(session, row)
            if b:
                hist = [x for x in hist if x[0] != session] + [b]
        hist.sort(key=lambda x: x[0])
        if hist: own_hist[sym] = hist[-400:]
    print('own history symbols:', len(own_hist), 'days:', sorted(set(len(v) for v in own_hist.values())))
    out.sort(key=lambda x: -x['score'])
    inv_all.sort(key=lambda x: -x['score'])
    near_all.sort(key=lambda x: (-x['touches'], x['distPct']))
    egx_verified, egx_dropped = False, []
    print('covered:', len(covered), covered)
    print('no data:', failed)
    print('opportunities:', len(out))
    for o in out:
        print(json.dumps(o, ensure_ascii=False))
    top = out[:15]
    inv_top = [o for o in inv_all if not any(p['sym'] == o['sym'] for p in top)][:5]
    inv_near = [o for o in near_all if not any(p['sym'] == o['sym'] for p in top) and not any(p['sym'] == o['sym'] for p in inv_top)][:5]
    months = ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']
    ct = time.gmtime(time.time() + 2*3600)
    day = str(ct.tm_mday).translate(AR_DIG); mon = months[ct.tm_mon-1]; yr = str(ct.tm_year).translate(AR_DIG)
    h = ct.tm_hour % 12 or 12; hh = str(h).translate(AR_DIG); mm = ('%02d' % ct.tm_min).translate(AR_DIG)
    part = 'صباحا' if ct.tm_hour < 12 else 'عصرا'
    ts = f'{day} {mon} {yr} الساعة {hh}:{mm} {part} بتوقيت القاهرة'
    js = '// AUTO-GENERATED snapshot at publish time by scan_sniper.py\n'
    js += 'export const SNIPER_AT = ' + json.dumps(ts) + ';\n'
    js += 'export const SNIPER_LAST_DATE = ' + json.dumps(session) + ';\n'
    js += 'export const SNIPER_SOURCE_LABEL = ' + json.dumps('بورصة مصر · لقطة ' + str(int(session[8:])) + ' ' + months[int(session[5:7])-1], ensure_ascii=False) + ';\n'
    js += 'export const SNIPER_TECHNICAL_DATE = ' + json.dumps((out or inv_all)[0]['last_date'] if (out or inv_all) else '') + ';\n'
    basket = ['COMI','ETEL','SWDY','HRHO','TMGH','EAST','ABUK','MFPC','SKPC','ALCN','AMOC','ISPH','ORAS','ORWE','PHDC','TALM','JUFO','BTFH','FWRY','ADIB','EFIH','CLHO','ORHD','EMFD','SUGR','CIRA']
    mover_rows = []
    for sym in basket:
        row = egx.get(sym) or {}
        if row.get('noTrade'): continue
        try:
            c, prev = float(row['closePrice']), float(row['prevClose'])
            if prev > 0:
                mover_rows.append(dict(sym=sym, close=c, chg=(c/prev-1)*100))
        except (TypeError,ValueError,KeyError): pass
    mover_rows.sort(key=lambda x: x['chg'])
    js += 'export const EGX_SNAPSHOT_MOVERS = ' + json.dumps(dict(up=sorted(mover_rows,key=lambda x:-x['chg'])[:3],dn=mover_rows[:3],date=session,at=int(time.time()*1000),n=len(mover_rows)), ensure_ascii=False) + ';\n'
    snapshot_prices = {}
    for sym, row in egx.items():
        try:
            # Symbols outside CANDIDATES never went through the traded/notrade pass above, so they kept the feed's own
            # lastTradeDate, and that field lags one session (see the session-date note at the top of this block). A row
            # whose writeTime is this session and whose volume is above zero did trade today, so date it today exactly
            # as a candidate row would be; otherwise keep the feed date and flag it untraded like a candidate.
            _wt8 = str(row.get('writeTime') or '')[:8]
            if sym not in CANDIDATES:
                if _wt8 == sd8 and (row.get('volume') or 0) > 0:
                    row = dict(row, lastTradeDate=session + 'T00:00:00')
                    row.pop('noTrade', None); row.pop('asOf', None)
                else:
                    row = dict(row, noTrade=True, asOf=str(row.get('lastTradeDate') or '')[:10])
            snapshot_prices[sym] = {k: float(row[k]) if k in ('closePrice','prevClose','openPrice','high','low') and row.get(k) is not None else row.get(k) for k in ('closePrice','prevClose','openPrice','high','low','volume','value','trades','lastTradeDate','writeTime','mc','sectorA','nameA')}
            if row.get('noTrade'): snapshot_prices[sym].update(noTrade=True, asOf=row.get('asOf'))
        except (TypeError,ValueError): pass
    js += 'export const EGX_SNAPSHOT_PRICES = ' + json.dumps(snapshot_prices, ensure_ascii=False) + ';\n'

    js += 'export interface SniperPick { sym: string; name: string; close: number; entry: number; stop: number; t1: number; rr: number; days: number | null; duration: string; bucket: \'spec\' | \'swing\' | \'inv\'; risk: \'low\' | \'mid\' | \'high\'; reason: string; atrPct?: number | null; turn20?: number | null }\n'
    js += 'export const SNIPER_PICKS: SniperPick[] = ' + json.dumps([{k: v for k, v in o.items() if k not in ('score','touches','last_date','touchedToday')} for o in top], ensure_ascii=False, indent=1) + ';\n'
    js += 'export const SNIPER_INV: SniperPick[] = ' + json.dumps([{k: v for k, v in o.items() if k not in ('score','last_date')} for o in inv_top], ensure_ascii=False, indent=1) + ';\n'
    js += 'export type InvNear = { sym: string; name: string; close: number; note: string; atrPct?: number | null; turn20?: number | null }\n'
    js += 'export const SNIPER_INV_NEAR: InvNear[] = ' + json.dumps([{k: v for k, v in o.items() if k in ('sym','name','close','note','atrPct','turn20','distPct','cl')} for o in inv_near], ensure_ascii=False, indent=1) + ';\n'
    js += 'export const SNIPER_UNIVERSE = ' + json.dumps(len(covered)) + ';\n'
    js += 'export const STATES = ' + json.dumps({'date': session, 's': states_out}, ensure_ascii=False) + ';\n'
    tayari_all.sort(key=lambda x: -(x['atrPct'] or 0))
    js += 'export type TayariRow = { sym: string; name: string; close: number; atrPct: number | null; turn20: number | null }\n'
    js += 'export const TAYARI_LIST: TayariRow[] = ' + json.dumps(tayari_all, ensure_ascii=False, indent=1) + ';\n'
    mstat_ar = mstat[0] if mstat else ''
    egx_dropped = list(dict.fromkeys(egx_dropped))  # a symbol can drop from both lists
    egx_meta = dict(verified=egx_verified, dropped=0, droppedSyms=[], marketAr=mstat_ar, snapshotDate=session, technicalDate=(out or inv_all)[0]['last_date'] if (out or inv_all) else '')
    js += 'export const SNIPER_EGX = ' + json.dumps(egx_meta, ensure_ascii=False) + ';\n'
    js += 'export const OWN_HIST: Record<string, (string | number)[][]> = ' + json.dumps(own_hist, ensure_ascii=False, separators=(',', ':')) + ';\n'
    # v4.1: sidecar for the studio-voice pipeline (make_voice_texts.py): full
    # pick dicts incl. touches, which sniper.ts strips. Additive; no logic change.
    OUT_DIR = os.environ.get('EGX_OUT_DIR', '/downloads/egx-lens')
    os.makedirs(OUT_DIR + '/out', exist_ok=True)
    # v4.3.2 (Ahmed): 'all'/'all_inv' = every stock with a valid trade, for the
    # automatic edge-tts voice pipeline (additive; picks/inv unchanged).
    json.dump({'picks': top, 'inv': inv_top, 'all': out, 'all_inv': inv_all}, open(OUT_DIR + '/out/voice-picks.json', 'w'), ensure_ascii=False)
    # Freeze every stock's stock-page plan (same math as the app, built from src/plan-core.ts) for the previous-plan view.
    try:
        import subprocess
        # Only a COMPLETE session may be frozen: the snapshot's writeTime for the session date must be at/after 14:30 Cairo close.
        _hm = max((str(r.get('writeTime') or '')[8:12] for r in egx.values() if str(r.get('writeTime') or '')[:8] == sd8), default='')
        _pp0 = OUT_DIR + '/plans.json'
        if os.path.exists(_pp0): os.remove(_pp0)

        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from plan_gate import plan_gate, load_verified
        _n_on = sum(1 for r in egx.values() if str(r.get('writeTime') or '')[:8] == sd8)
        import datetime as _dt
        try:
            from zoneinfo import ZoneInfo
            _now = _dt.datetime.now(ZoneInfo('Africa/Cairo'))
        except Exception:
            _now = None
        _ms = egx_market_status()
        _closed = bool(_ms) and (str(_ms[0]) in ('مغلق',) or 'close' in str(_ms[0]).lower())
        _late = sum(1 for r in egx.values() if str(r.get('writeTime') or '')[:8] == sd8 and str(r.get('writeTime') or '')[8:12] >= '1430')
        _pm = None
        try:
            _ps = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'snap.json')))
            _pp = _ps.get('EGX_SNAPSHOT_PRICES') or {}
            _pd = _ps.get('SNIPER_LAST_DATE') or ''
            if _pd and _pd.replace('-', '') < sd8:
                _com = [k for k in egx if k in _pp and _pp[k].get('closePrice') and egx[k].get('prevClose')]
                if len(_com) >= 100:
                    _pm = sum(1 for k in _com if abs(float(egx[k]['prevClose']) - float(_pp[k]['closePrice'])) <= 0.0051) / len(_com)
        except Exception:
            _pm = None
        _auto = dict(closed=_closed, now=_now, prev_close_match=_pm, rows_after_close=(_late / _n_on if _n_on else 0))
        _ok, _why = plan_gate(sd8, _hm, _n_on, len(egx), load_verified(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verified_sessions.json')), _auto)
        print('plan gate:', _ok, _why, 'prev_close_match', _pm)
        if not _ok:
            # "not ready yet" is not a failure: a holiday, before the close, the exchange still
            # Open. Say so plainly and leave a marker so make_snap publishes nothing.
            _benign = ('not a trading weekday', 'written before the 14:30 close',
                       'session not over yet', 'official status is not Closed')
            if _why in _benign:
                try:
                    with open(os.path.join(OUT_DIR, 'NOT_READY'), 'w', encoding='utf-8') as _f:
                        _f.write(_why + '\n')
                except Exception:
                    pass
                print('SESSION_NOT_READY: %s -- nothing to publish for %s, exiting clean' % (_why, sd8))
                return
            raise RuntimeError('plans not frozen: ' + _why)
        json.dump(plan_in, open(OUT_DIR + '/bars.json', 'w'))
        _pc = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plan_capture.mjs')
        if os.path.exists(_pc):
            subprocess.run(['node', _pc, OUT_DIR + '/bars.json', OUT_DIR + '/plans.json'], check=True, timeout=120)
    except Exception as e:
        print('plan capture skipped:', e, file=sys.stderr)
    # Every symbol in the snapshot must carry a written reason when it has no plan, so the publish gate
    # can tell "no plan today" apart from "the capture broke".
    try:
        _pp1 = OUT_DIR + '/plans.json'
        if os.path.exists(_pp1):
            _pj = json.load(open(_pp1, encoding='utf-8'))
            if isinstance(_pj, dict) and isinstance(_pj.get('plans'), dict):
                _pl = _pj['plans']; _nn = _pj.get('none') if isinstance(_pj.get('none'), dict) else {}
                _added = 0
                for _s, _row in egx.items():
                    if _s in _pl or _s in _nn: continue
                    _nn[_s] = 'مفيش تداول للسهم في الجلسة' if _row.get('noTrade') else 'مفيش بارات كافية للسهم ده'
                    _added += 1
                if _added:
                    _pj['none'] = _nn
                    json.dump(_pj, open(_pp1, 'w', encoding='utf-8'), ensure_ascii=False)
                    print('plans: added a written reason for', _added, 'symbols with no plan')
    except Exception as e:
        print('plan reason fill skipped:', e, file=sys.stderr)
    try:  # best effort: entry zones for the app's "inside the zone" list; never blocks the snapshot
        trend_out = {}
        try:  # trend tag per zone symbol: 2 above SMA50 and SMA200, 0 below both, 1 mixed
            for _s in zones_out:
                _b = ((plan_in.get(_s) or {}).get('bars') or [])
                if len(_b) < 200: continue
                _cl = [x['c'] for x in _b]; _last = _cl[-1]
                _m50 = sum(_cl[-50:]) / 50.0; _m200 = sum(_cl[-200:]) / 200.0
                trend_out[_s] = 2 if (_last > _m50 and _last > _m200) else (0 if (_last < _m50 and _last < _m200) else 1)
        except Exception as _te:
            trend_out = {}; print('trend skipped:', _te, file=sys.stderr)
        if os.environ.get('EGX_OUT_DIR') and len(zones_out) >= 30:
            json.dump({'date': session, 'n': len(covered), 'z': zones_out, 't': trend_out}, open(OUT_DIR + '/zones.json', 'w'))
    except Exception as _e: print('zones skipped:', _e, file=sys.stderr)
    # Touch bookkeeping for the cards: how many separate tests a support has (current
    # session excluded) and whether this session is itself sitting on it.
    try:
        _td = {}
        for _o in list(top or []) + list(inv_top or []) + list(inv_near or []):
            _sy = _o.get('sym')
            if not _sy: continue
            _td[_sy] = {'n': _o.get('touches'), 'today': bool(_o.get('touchedToday'))}
        if os.environ.get('EGX_OUT_DIR') and _td:
            json.dump({'date': session, 't': _td}, open(OUT_DIR + '/touch.json', 'w'))
    except Exception as _e: print('touch file skipped:', _e, file=sys.stderr)
    js = snap_finalize(js)
    _tp = (OUT_DIR + '/sniper.ts') if os.environ.get('EGX_OUT_DIR') else '/downloads/egx-lens/src/sniper.ts'
    open(_tp, 'w').write(js)
    print('wrote src/sniper.ts with', len(top), 'picks +', len(inv_top), 'inv +', len(inv_near), 'inv-near')

if __name__ == '__main__':  # importable: verify_publish.py reuses these rules
    main()
