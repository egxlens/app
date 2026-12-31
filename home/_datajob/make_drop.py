#!/usr/bin/env python3
"""Build drop.json: sector liquidity + the 11:00 early-liquidity drop.
usage: make_drop.py <out.json> [previous drop.json]

Source: the official EGX market-watch feed (same one scan_sniper.py uses).
No new dependency, no key, no cost.
"""
import json, os, sys, urllib.request, datetime, statistics
from concurrent.futures import ThreadPoolExecutor

H = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json',
     'x-egx-bff-request': '1', 'x-egx-bff-client': 'web'}
WATCH = 'https://beta.egx.com.eg/api/bff/egx/market-watch?Page=1&PageSize=400&SortBy=value&SortDescending=true'
STATUS = 'https://beta.egx.com.eg/api/bff/egx/market-status'

def _carry_gift(prev_path, today):
    """After the close the gift is not re-picked (it is an intraday, unmoved-leader
    pick), so carry the gift already chosen during this same session instead of
    dropping it: Ahmed's rule is that the stock sits inside the gift box
    (\u00ab\u0627\u0644\u0633\u0647\u0645 \u062c\u0648 \u0639\u0644\u0628\u0647 \u0627\u0644\u0647\u062f\u064a\u0647\u00bb). The app re-checks that the
    carried gift still sits in its entry zone before showing it, and the object keeps
    its own session and observation time. Same session only, never yesterday's."""
    try:
        if not prev_path or not os.path.exists(prev_path):
            return None
        prev = json.load(open(prev_path, encoding='utf8')) or {}
        g = prev.get('gift')
        if g and g.get('sym') and str(prev.get('date') or '')[:10] == str(today)[:10]:
            print('gift carried from this session:', g.get('sym'), g.get('px'), g.get('obs_at'))
            return g
    except Exception as _e:
        print('gift carry skipped:', _e)
    return None

GIFTS_ENABLED = False     # Ahmed, 15 Dec 19:0x: no more gifts. The gift is retired from the app and the feed.
ZONE_ABOVE = 1.08        # a gift may sit at most 8% above the top of its zone (same limit the app uses)
MIN_VALUE = 5e6          # today's turnover floor for the drop list
MAX_CHG = 5.0            # already up more than this: excluded
MIN_CHG = -5.0           # falling hard: excluded, this is not an entry list
MIN_RATIO = 1.0          # at least its own 20-session average
MAX_ABOVE_AVG = 8.0      # last close this far above its 20-session average close: already ran, skip
MIN_BELOW_HIGH = 2.0     # last close this close to its 30-session high: at the top, skip
RELAX_ABOVE = 15.0       # if the strict rule leaves fewer than 2 names, widen once to this
RELAX_BELOW = 0.5
READY_HHMM = '11:00'     # Cairo
SECOND_SECTOR = 0.6      # a second sector shows only if >= 60% of the top one's turnover


def boubyan():
    """Symbols on the Boubyan Capital Sharia list shipped with the app (sharia.json). Empty set if unreadable."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        for base in (os.path.join(here, '..'), here, os.getcwd()):
            f = os.path.join(base, 'sharia.json')
            if os.path.exists(f):
                return {str(x['s']).upper() for x in json.load(open(f, encoding='utf8')).get('list', []) if x.get('s')}
    except Exception:
        pass
    return set()


def zones():
    """Entry zones shipped with the app snapshot (snap.json ZONES.z): symbol -> [lo, hi, price]."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        for base in (os.path.join(here, '..'), here, os.getcwd()):
            f = os.path.join(base, 'snap.json')
            if os.path.exists(f):
                z = (json.load(open(f, encoding='utf8')).get('ZONES') or {}).get('z') or {}
                return {str(k).upper(): v for k, v in z.items() if isinstance(v, list) and len(v) >= 2}
    except Exception:
        pass
    return {}


def tayari():
    """Symbols on the snapshot's TAYARI_LIST (the app's own risk and طياري classification, see risk.py).
    A gift is an unmoved sector leader, so a name on this list is never a candidate."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        for base in (os.path.join(here, '..'), here, os.getcwd()):
            f = os.path.join(base, 'snap.json')
            if os.path.exists(f):
                return {str(x.get('sym')).upper() for x in (json.load(open(f, encoding='utf8')).get('TAYARI_LIST') or []) if isinstance(x, dict) and x.get('sym')}
    except Exception:
        pass
    return set()


DROPPED_TAYARI = []


def eod_from_snap(today):
    """Last completed session, built from snap.json (official end-of-day rows), never from a first-hour reading.

    Used only when every row of that session was written at or after 14:30 Cairo, i.e. the full session.
    Returns {'date','total','sectors','top'} or None.
    """
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        for base in (os.path.join(here, '..'), here, os.getcwd()):
            f = os.path.join(base, 'snap.json')
            if not os.path.exists(f):
                continue
            j = json.load(open(f, encoding='utf8'))
            D = str(j.get('SNIPER_LAST_DATE') or '')[:10]
            if not D or D >= today:
                return None
            agg, wts = {}, []
            for v in (j.get('EGX_SNAPSHOT_PRICES') or {}).values():
                if not isinstance(v, dict) or str(v.get('lastTradeDate') or '')[:10] != D or not v.get('sectorA'):
                    continue
                a = agg.setdefault(v['sectorA'], {'s': v['sectorA'], 'v': 0.0, 'n': 0, 'tr': 0})
                a['v'] += v.get('value') or 0
                a['n'] += 1
                a['tr'] += 1 if (v.get('volume') or 0) > 0 else 0
                wts.append(str(v.get('writeTime') or ''))
            tot = sum(a['v'] for a in agg.values())
            if not agg or tot <= 0 or not wts or min(wts)[8:12] < '1430':
                return None
            secs = sorted(agg.values(), key=lambda a: -a['v'])
            out = [{'s': a['s'], 'share': round(100 * a['v'] / tot, 1), 'n': a['n'], 'tr': a['tr']} for a in secs[:6]]
            return {'date': D, 'total': round(tot), 'sectors': out, 'top': out[0]}
    except Exception:
        pass
    return None


def snapshot_prices():
    """Per-symbol close and session date from the snapshot shipped with the app (snap.json)."""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        for base in (os.path.join(here, '..'), here, os.getcwd()):
            f = os.path.join(base, 'snap.json')
            if os.path.exists(f):
                j = json.load(open(f, encoding='utf8'))
                pr = j.get('EGX_SNAPSHOT_PRICES') or {}
                dd = str(j.get('SNIPER_LAST_DATE') or '')[:10]
                out = {}
                for k, v in pr.items():
                    if isinstance(v, dict):
                        out[str(k).upper()] = {'close': v.get('closePrice'),
                                               'date': str(v.get('lastTradeDate') or '')[:10] or dd}
                return out
    except Exception:
        pass
    return {}


def get(url):
    req = urllib.request.Request(url, headers=H)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read())


def cairo_now():
    return datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)


def yahoo_stats(sym):
    """Turnover average over the 20 sessions before the latest, plus where the price sits now.

    avg:     turnover average (volume x close), the same measure the drop list ranks on
    last:    the latest close (or the live price when the feed carries today's bar)
    avg20c:  plain average close of those same 20 sessions
    hi30:    highest high of the last 30 sessions
    """
    url = 'https://query1.finance.yahoo.com/v8/finance/chart/%s.CA?range=1y&interval=1d' % sym
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as r:
            d = json.loads(r.read())
        res = (d.get('chart') or {}).get('result')
        if not res:
            return None
        q = res[0]['indicators']['quote'][0]
        highs = q.get('high') or q['close']
        bars = [(c, v or 0, h if h is not None else c)
                for c, v, h in zip(q['close'], q['volume'], highs) if c is not None]
        if len(bars) < 25:
            return None
        last20 = bars[-21:-1]
        avg = sum(c * v for c, v, h in last20) / len(last20) or None
        return {'avg': avg,
                'last': bars[-1][0],
                'avg20c': sum(c for c, v, h in last20) / len(last20),
                'hi30': max(h for c, v, h in bars[-30:])}
    except Exception:
        return None


def not_extended(st, above=MAX_ABOVE_AVG, below=MIN_BELOW_HIGH):
    """False when the stock has already run: too far above its own average, or sitting at its high."""
    if not st:
        return False
    if st['avg20c'] and st['last'] > st['avg20c'] * (1 + above / 100.0):
        return False
    if st['hi30'] and st['last'] > st['hi30'] * (1 - below / 100.0):
        return False
    return True


def plans():
    """The frozen per-stock plans from snap.json PLANS: symbol -> {spec,swing,inv}."""
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (os.path.join(here, '..'), here, os.getcwd()):
        f = os.path.join(base, 'snap.json')
        if os.path.exists(f):
            try:
                j = json.load(open(f, encoding='utf8'))
                return (j.get('PLANS') or {}).get('plans') or {}
            except Exception:
                return {}
    return {}


def main():
    out_path = sys.argv[1]
    prev_path = sys.argv[2] if len(sys.argv) > 2 else None
    now = cairo_now()
    today = now.strftime('%Y-%m-%d')

    try:
        d = get(WATCH)
        items = d['data']['data'] if isinstance(d.get('data'), dict) else d['data']
    except Exception as e:
        sys.exit('market-watch failed: %s' % e)
    try:
        st = get(STATUS).get('data') or {}
        status = st.get('status') or ''
    except Exception:
        status = ''

    # The exchange's own status lags the clock by up to a quarter of an hour, so the last build of
    # the day still saw "Open" and left an Open card on the page all evening. The clock wins: after
    # the 14:30 close the session is closed whatever the status endpoint still says.
    _hm = now.strftime('%H:%M')
    _past_close = now.weekday() not in (4, 5) and _hm >= '14:31'
    is_open = status.lower().startswith('open') and not _past_close
    if _past_close and status.lower().startswith('open'):
        status = 'Closed'
        print('status endpoint still said open at %s: treating the session as closed' % _hm)
    write_times = [str(x.get('writeTime') or '') for x in items if x.get('writeTime')]
    src_write = max(write_times) if write_times else ''
    lag_min = None
    if len(src_write) >= 12:
        try:
            # writeTime is Cairo wall-clock time; compare it with the Cairo wall clock (both naive).
            wt = datetime.datetime.strptime(src_write[:12], '%Y%m%d%H%M')
            lag_min = max(0, int((now.replace(tzinfo=None) - wt).total_seconds() // 60))
        except Exception:
            lag_min = None

    # sector totals over the symbols that belong to the current session only. Rows whose
    # lastTradeDate is older than the session carry a stale price and are counted nowhere;
    # their number is published so the card can say they are left out.
    _sess = max((str(x.get('lastTradeDate') or '')[:10] for x in items), default='')
    stale_n = 0
    agg = {}
    for it in items:
        sec = it.get('sectorA')
        if not sec:
            continue
        if _sess and str(it.get('lastTradeDate') or '')[:10] != _sess:
            stale_n += 1
            continue
        v = it.get('value') or 0
        a = agg.setdefault(sec, {'s': sec, 'v': 0.0, 'n': 0, 'tr': 0, 'sym': []})
        a['v'] += v
        a['n'] += 1
        if (it.get('volume') or 0) > 0:
            a['tr'] += 1
        a['sym'].append((v, (it.get('reuters') or '').replace('.CA', ''), it))
    sectors = sorted(agg.values(), key=lambda a: -a['v'])
    total = sum(a['v'] for a in sectors) or 1
    for a in sectors:
        a['share'] = round(100 * a['v'] / total, 1)
    top = sectors[0] if sectors else None
    BOUB = boubyan()
    TAY = tayari()

    # the drop list: rank by today's turnover against the stock's own 20-session average
    picks = []
    # The list is built after the close too, from the session's final turnover: the card keeps
    # its two rows in the evening instead of emptying just because the market shut. Same rule
    # either way (turnover against the 20-session average, the zone band, the lists).
    if top:
        cand = []
        for v, sym, it in top['sym']:
            if sym.upper() in TAY:
                DROPPED_TAYARI.append(sym)
                continue   # a risk-flagged / tayari name is never a gift
            if BOUB and sym.upper() not in BOUB:
                continue   # the gift only carries names on the Boubyan list
            if v < MIN_VALUE:
                continue
            chg = it.get('chgPer')
            if chg is None or chg > MAX_CHG or chg < MIN_CHG:
                continue
            cand.append((v, sym, it, chg))
        cand.sort(key=lambda c: -c[0])
        cand = cand[:14]
        with ThreadPoolExecutor(max_workers=8) as ex:
            stats = dict(zip([c[1] for c in cand], ex.map(lambda c: yahoo_stats(c[1]), cand)))

        def build(cands, above, below, st_map=None, sector=None):
            out = []
            for v, sym, it, chg in cands:
                st = (st_map or stats).get(sym)
                if not st or not st['avg']:
                    continue
                ratio = v / st['avg']
                if ratio < MIN_RATIO:
                    continue
                if not not_extended(st, above, below):
                    continue
                row = {'sym': sym, 'name': it.get('nameA') or it.get('name') or '',
                       'val': round(v), 'ratio': round(ratio, 2), 'chg': round(chg, 2)}
                if sector:
                    row['sector'] = sector
                out.append(row)
            return out

        picks = build(cand, MAX_ABOVE_AVG, MIN_BELOW_HIGH, None, top['s'])
        if len(picks) < 2:
            picks = build(cand, RELAX_ABOVE, RELAX_BELOW, None, top['s'])
        picks.sort(key=lambda p: -p['ratio'])
        picks = picks[:5]
        if not picks:
            # the top sector has no name that can carry the gift (off the list, already run,
            # or too thin), so walk the sectors in order and take the first that can. The gift
            # never publishes a name off the list, and never publishes nothing while a later
            # sector still has a name that fits.
            for sec in sectors:
                cand = []
                for v, sym, it in sec['sym']:
                    if sym.upper() in TAY:
                        DROPPED_TAYARI.append(sym)
                        continue
                    if BOUB and sym.upper() not in BOUB:
                        continue
                    if v < MIN_VALUE:
                        continue
                    chg = it.get('chgPer')
                    if chg is None or chg > MAX_CHG or chg < MIN_CHG:
                        continue
                    cand.append((v, sym, it, chg))
                cand.sort(key=lambda c: -c[0])
                cand = cand[:14]
                if not cand:
                    continue
                with ThreadPoolExecutor(max_workers=8) as ex:
                    st2 = dict(zip([c[1] for c in cand], ex.map(lambda c: yahoo_stats(c[1]), cand)))
                p2 = build(cand, MAX_ABOVE_AVG, MIN_BELOW_HIGH, st2, sec['s'])
                if len(p2) < 2:
                    p2 = build(cand, RELAX_ABOVE, RELAX_BELOW, st2, sec['s'])
                if p2:
                    p2.sort(key=lambda p: -p['ratio'])
                    picks = p2[:5]
                    break
        # a second sector block, only if it is genuinely active too
        if len(sectors) > 1 and sectors[1]['v'] >= SECOND_SECTOR * top['v']:
            s2 = sectors[1]
            cand2 = [(v, sym, it) for v, sym, it in s2['sym'] if v >= MIN_VALUE and (it.get('chgPer') or 0) <= MAX_CHG and (not BOUB or sym.upper() in BOUB) and sym.upper() not in TAY]
            cand2.sort(key=lambda c: -c[0])
            cand2 = cand2[:6]
            with ThreadPoolExecutor(max_workers=6) as ex:
                stats2 = dict(zip([c[1] for c in cand2], ex.map(lambda c: yahoo_stats(c[1]), cand2)))
            p2 = []
            for (v, sym, it) in cand2:
                st = stats2.get(sym)
                if not st or not st['avg']:
                    continue
                r = v / st['avg']
                if r < MIN_RATIO:
                    continue
                if not not_extended(st):
                    continue
                p2.append({'sym': sym, 'name': it.get('nameA') or it.get('name') or '',
                           'val': round(v), 'ratio': round(r, 2), 'chg': round(it.get('chgPer') or 0, 2),
                           'sector': s2['s']})
            p2.sort(key=lambda p: -p['ratio'])
            if p2:
                top['second'] = {'s': s2['s'], 'share': s2['share'], 'n': s2['n'], 'tr': s2['tr'], 'picks': p2[:3]}

    hist = []
    if top:
        big = max(top['sym'], key=lambda t: t[0]) if top['sym'] else None
        # Sector share history: one line per session, so the 20-session average is exact
        # instead of being rebuilt from per-symbol averages. The multiple is published
        # only once enough sessions sit behind it.
        MIN_HIST = 10
        _shares = {x['s']: x['share'] for x in sectors[:6]}
        hist = []
        if prev_path and os.path.exists(prev_path):
            try:
                _pv = json.load(open(prev_path))
                hist = _pv.get('sector_hist') or []
                if not hist and _pv.get('date') and _pv.get('sectors'):
                    hist = [{'d': _pv['date'], 's': {x['s']: x['share'] for x in _pv['sectors']}}]
            except Exception:
                hist = []
        hist = [h for h in hist if h.get('d') != today][-59:]  # one row per session, last 60 only
        hist.append({'d': today, 's': _shares})
        top_out = {'s': top['s'], 'share': top['share'], 'n': top['n'], 'tr': top['tr'], 'stale': stale_n,
                   'big': ({'sym': big[1], 'share': round(100 * big[0] / (top['v'] or 1), 1)} if big else None)}
        if 'second' in top:
            top_out['second'] = top['second']
        _prior = [h['s'].get(top_out['s']) for h in hist if h.get('d') != today]
        _prior = [x for x in _prior if isinstance(x, (int, float)) and x > 0][-20:]
        top_out['days'] = len(_prior)
        if len(_prior) >= MIN_HIST:
            _avg = sum(_prior) / len(_prior)
            if _avg > 0:
                top_out['avg'] = round(_avg, 1)
                top_out['mult'] = round(top_out['share'] / _avg, 1)
    else:
        top_out = None

    sectors_out = [{'s': a['s'], 'share': a['share'], 'n': a['n'], 'tr': a['tr']} for a in sectors[:6]]
    # today's turnover for every symbol, so the app can rank the names inside a sector from the
    # same session as the shares above (the shipped snapshot only carries the last completed
    # session, which made a card built from it disagree with this one during the session)
    syms_out = {}
    for a in sectors:
        for v, sym, it in a['sym']:
            if sym:
                syms_out[str(sym).upper()] = round(float(v or 0))

    # last completed session, for the "data not here yet" fallback
    eod = None
    if prev_path and os.path.exists(prev_path):
        try:
            prev = json.load(open(prev_path))
            if prev.get('date') and prev.get('date') != today and prev.get('sectors'):
                eod = {'date': prev['date'], 'total': prev.get('total'), 'sectors': prev['sectors'], 'top': prev.get('top')}
            elif prev.get('eod') and prev['eod'].get('date') != today:
                eod = prev['eod']
        except Exception:
            pass
    _se = eod_from_snap(today)
    if _se and (eod is None or str(eod.get('date') or '') < _se['date']):
        eod = _se   # the newest full session in the snapshot wins over an older carried block
    # After the close, the session that just finished is the newest complete one. Use the
    # payload's own feed totals for it (the snapshot's per-row lastTradeDate lags on many
    # names, which undercounts the day), so the closed card and the liquidity line agree.
    _sw = str(src_write or '')
    if (not is_open) and _sw[:8] == today.replace('-', '') and _sw[8:12] >= '1430' and top_out:
        eod = {'date': today, 'total': round(total), 'sectors': sectors_out, 'top': top_out}
    if eod is None and not is_open and top_out:
        eod = {'date': src_write[:8] and '%s-%s-%s' % (src_write[0:4], src_write[4:6], src_write[6:8]),
               'total': round(total), 'sectors': sectors_out, 'top': top_out}

    # each pick carries the session price and the plan's entry zone, so the app can say
    # whether the name is at an entry point or outside it
    Z = zones()
    SNAP = snapshot_prices()
    it_by = {}
    for it in items:
        s_ = (it.get('reuters') or '').replace('.CA', '')
        if s_:
            it_by[s_.upper()] = it

    def stamp(_p):
        """Observed price (lastPrice, the intraday field), when it was observed, and its session.

        A row counts as today's only once the feed has rolled it over: its prevClose then
        equals the close we hold in the snapshot. Before that the row still carries the
        previous session's close, turnover and change, and saying otherwise is a lie.
        """
        sym = str(_p.get('sym', '')).upper()
        it = it_by.get(sym) or {}
        # one source for the price and the change: the feed's chgPer is derived from closePrice,
        # so the published px must come from closePrice too, or the card shows a price that does
        # not match its own change. lastPrice is only the fallback when closePrice is missing.
        px = it.get('closePrice') or it.get('lastPrice')
        if px:
            _p['px'] = round(float(px), 3)
        wt = str(it.get('writeTime') or '')
        if len(wt) >= 12:
            _p['obs_at'] = '%s-%s-%sT%s:%s:00+02:00' % (wt[0:4], wt[4:6], wt[6:8], wt[8:10], wt[10:12])
        sn = SNAP.get(sym) or {}
        pc = it.get('prevClose')
        rolled = bool(pc and sn.get('close') and abs(float(pc) - float(sn['close'])) < 1e-6)
        # After the close the feed's own write stamp already belongs to the finished session,
        # so the row is today's even though prevClose no longer matches the snapshot close.
        if not is_open and len(wt) >= 8 and wt[:8] == today.replace('-', ''):
            rolled = True
        _p['session'] = today if rolled else (sn.get('date') or '')
        _z = Z.get(sym)
        if _z:
            _p['ez'] = [round(float(_z[0]), 3), round(float(_z[1]), 3)]

    for _p in picks + ((top or {}).get('second') or {}).get('picks', []):
        stamp(_p)

    def pick_gift():
        """The gift: walk the sectors in turnover order and take the first one that still has a
        stock which has not moved - price inside its zone, or at most 8% above the top of it.
        Inside the zone beats near it; within the same band the highest turnover wins."""
        PL = plans()
        for sec in sectors:
            best = None
            for v, sym, it in sec['sym']:
                su = str(sym).upper()
                if su in TAY or (BOUB and su not in BOUB):
                    continue
                z = Z.get(su)
                px = it.get('lastPrice') or it.get('closePrice')
                if not z or not px or not z[1]:
                    continue
                px = float(px)
                if not (z[0] <= px <= z[1] * ZONE_ABOVE):
                    continue
                chg = it.get('chgPer')
                if chg is None or chg > MAX_CHG or chg < MIN_CHG:
                    continue   # already up more than 5% today, or falling hard: not the gift
                pl = PL.get(su) or {}
                spec = pl.get('spec') or []
                swing = pl.get('swing') or []
                stop = float(spec[1]) if len(spec) > 1 and spec[1] else None
                tgt = None
                if len(spec) > 3 and spec[3]:
                    tgt = float(spec[3])
                elif len(swing) > 3 and swing[3]:
                    tgt = float(swing[3])
                elif len(swing) > 2 and swing[2]:
                    tgt = float(swing[2])
                if not (stop and tgt and stop < px < tgt):
                    stop = tgt = None   # no usable plan: the gift still stands, shown without one
                key = (0 if px <= z[1] else 1, -float(v))
                if best is None or key < best[0]:
                    best = (key, su, it, px, z, stop, tgt, sec['s'], float(v))
            if best:
                _, su, it, px, z, stop, tgt, sname, vv = best
                wt = str(it.get('writeTime') or '')
                obs = ('%s-%s-%sT%s:%s:00+02:00' % (wt[0:4], wt[4:6], wt[6:8], wt[8:10], wt[10:12])) if len(wt) >= 12 else ''
                sn_ = SNAP.get(su) or {}
                pc = it.get('prevClose')
                rolled = bool(pc and sn_.get('close') and abs(float(pc) - float(sn_['close'])) < 1e-6)
                return {'sym': su, 'name': it.get('nameA') or it.get('name') or '', 'sector': sname,
                        'px': round(px, 3), 'ez': [round(float(z[0]), 3), round(float(z[1]), 3)],
                        'obs_at': obs, 'session': today if rolled else (sn_.get('date') or ''),
                        'stop': round(stop, 3) if stop else None,
                        'target': round(tgt, 3) if tgt else None,
                        'chg': round(float(it.get('chgPer') or 0), 2), 'val': round(vv)}
        return None

    # live quotes for the app's price display: symbol -> [last price, previous close].
    # A name goes in only once the feed has rolled it over (its prevClose equals the close we hold
    # in the snapshot) and it has actually traded, so the app never shows an old close as live.
    # Plans, zones, levels and every calculation keep using the official close.
    quotes = {}
    for _s, _it in it_by.items():
        _px = _it.get('lastPrice') or _it.get('closePrice')
        _pc = _it.get('prevClose')
        try:
            _px = float(_px)
            _pc = float(_pc)
        except (TypeError, ValueError):
            continue
        _sn = SNAP.get(_s) or {}
        if not (_px > 0 and _pc > 0):
            continue
        if not (_sn.get('close') and abs(_pc - float(_sn['close'])) < 1e-6):
            continue
        if not ((_it.get('volume') or 0) > 0):
            continue
        quotes[_s] = [round(_px, 3), round(_pc, 3)]

    ready = '%sT%s:00+02:00' % (today, READY_HHMM)
    out = {
        'v': 1,
        'date': today,
        'ready_at': ready,
        'built_at': now.strftime('%Y-%m-%dT%H:%M:%S+02:00'),
        'market': 'open' if is_open else 'closed',
        'status': status,
        'live': bool(is_open and lag_min is not None and lag_min <= 45),
        'src_write': src_write,
        'src_lag_min': lag_min,
        'total': round(total),
        'sectors': sectors_out,
        'syms': syms_out,
        'sector_hist': hist,
        'top': top_out,
        'picks': picks,
        # gift retired (Ahmed, 15 Dec): nothing is published under this name any more
        'eod': eod,
        'q': quotes,
    }
    # The gift lane is retired, but a gift Ahmed names by hand (one-off card) must survive
    # a rebuild until its own hideFrom date. Carry it forward untouched; nothing generates one.
    try:
        if prev_path and os.path.exists(prev_path):
            _hg = (json.load(open(prev_path, encoding='utf8')) or {}).get('gift')
            if isinstance(_hg, dict) and str(_hg.get('hideFrom') or '') > str(out.get('date') or ''):
                out['gift'] = _hg
    except Exception as _he:
        print('gift carry skipped:', _he)
    try:
        import gifts_ledger
        _pg = None
        if prev_path and os.path.exists(prev_path):
            _pg = (json.load(open(prev_path, encoding='utf8')) or {}).get('gifts')
        out['gifts'] = gifts_ledger.update(_pg, out, today) if GIFTS_ENABLED else None
        if out.get('gifts') is None: out.pop('gifts', None)
    except Exception as _e:
        print('gifts ledger skipped:', _e)
        if prev_path and os.path.exists(prev_path):
            try:
                pass
            except Exception:
                pass
    json.dump(out, open(out_path, 'w'), ensure_ascii=False)
    print('tayari candidates dropped:', len(set(DROPPED_TAYARI)), sorted(set(DROPPED_TAYARI)))
    print('drop', out['date'], out['market'], 'live', out['live'], 'lag', lag_min,
          'sectors', len(sectors_out), 'picks', len(picks), 'top', top_out['s'] if top_out else None)

    # Pre-publish gate: the card's total, its sector shares and every pick price are
    # re-read from the official rows it was built from. One difference stops the job
    # before the workflow commits, so a wrong card never reaches the site.
    if os.environ.get('EGX_SKIP_GATE') == '1':
        print('!! pre-publish gate SKIPPED by EGX_SKIP_GATE')
    else:
        import shutil as _sh, subprocess as _sub, tempfile as _tf
        _gd = os.path.dirname(os.path.abspath(__file__))
        _stage = _tf.mkdtemp(prefix='egx-gate-')
        _sh.copy(out_path, os.path.join(_stage, 'drop.json'))
        _rc = _sub.call([sys.executable, os.path.join(_gd, 'verify_publish.py'),
                         '--root', _stage, '--only', 'drop', '--jobs', '4'])
        if _rc != 0:
            sys.exit('refusing to publish: the pre-publish check found a difference (see above)')


if __name__ == '__main__':
    main()
