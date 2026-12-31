#!/usr/bin/env python3
"""A session row that cannot be true stays in the app with its last valid close and a marker.

Ahmed, 29 Dec 17:05:
 1) a symbol whose candle is impossible must not disappear from the app — it shows its last
    valid close plus «آخر تداول: <date> — ما تداولش الجلسة دي»;
 2) it does come out of CARDS / HORIZONS / the sniper / watch, so no list is built on old data;
 3) GTEX and UBEE belong in the bad-candle list like the rest.
usage: fix_stale.py snap.json [bars.json]
"""
import json
import os
import sys


def valid_bar(b):
    try:
        o, h, l, c = float(b[1]), float(b[2]), float(b[3]), float(b[4])
    except Exception:
        return False
    if min(o, h, l, c) <= 0:
        return False
    if h < l:
        return False
    # the close and the range are what matters; an open outside the range (ELNA 27 Dec) is a
    # broken open, not a broken close
    return l - 1e-9 <= c <= h + 1e-9


def last_valid(bars, sym, session):
    seq = bars.get(sym) or bars.get(sym.replace('_', '').upper()) or []
    want = int(str(session).replace('-', '')[:8])
    best = None
    for b in seq:
        try:
            bd = int(b[0])
        except Exception:
            continue
        if bd > want:
            continue
        if valid_bar(b):
            best = b
    return best


RAW_PRICES = {}   # set by make_snap: the prices exactly as the feed handed them over


def traded_today(row, session):
    """True when the feed itself says this row traded the session being published.

    Such a row's price is the truth and must never be replaced by an older close from the bars.
    A stock whose candle is not sound can still be kept out of the cards; its price stays real.
    """
    if not isinstance(row, dict) or not session:
        return False
    if str(row.get('writeTime') or '')[:8] != session.replace('-', ''):
        return False
    try:
        if float(row.get('volume') or 0) <= 0:
            return False
    except (TypeError, ValueError):
        return False
    try:
        c = float(row.get('closePrice'))
        h = float(row.get('high'))
        l = float(row.get('low'))
    except (TypeError, ValueError):
        return True
    return l <= c <= h


def main():
    snap_p = sys.argv[1]
    bars_p = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'bars.json')
    d = json.load(open(snap_p, encoding='utf-8'))
    bars = (json.load(open(bars_p, encoding='utf-8')) or {}).get('bars') or {}
    session = str(d.get('SNIPER_LAST_DATE') or '')[:10]
    px = d.get('EGX_SNAPSHOT_PRICES') or {}
    stale = []
    IMPOSSIBLE = set()
    # a symbol the earlier build dropped outright has to come back: rebuild its row from the
    # last valid bar so the app can still show it with its real last close
    try:
        known = (d.get('STALE_SESSION') or {}).get('why') or {}
    except Exception:
        known = {}
    for sym, why in list(known.items()):
        if 'outside' in str(why):
            IMPOSSIBLE.add(sym)
        if sym in px:
            continue
        lv = last_valid(bars, sym, session)
        if not lv:
            continue
        seq = bars.get(sym) or []
        prev = None
        for b in seq:
            try:
                bd = int(b[0])
            except Exception:
                continue
            if bd < int(lv[0]) and valid_bar(b):
                prev = b
        name = sym
        try:
            h = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hist', sym + '.json'), encoding='utf-8'))
            name = h.get('name_ar') or name
        except Exception:
            pass
        px[sym] = {
            'closePrice': float(lv[4]), 'openPrice': float(lv[1]), 'high': float(lv[2]),
            'low': float(lv[3]), 'volume': int(lv[5]) if len(lv) > 5 else None,
            'prevClose': float(prev[4]) if prev else float(lv[4]),
            'lastTradeDate': '%s-%s-%sT00:00:00' % (str(lv[0])[:4], str(lv[0])[4:6], str(lv[0])[6:8]),
            'nameA': name, 'rebuiltFromBars': True,
        }
        d['EGX_SNAPSHOT_PRICES'] = px
    for sym, row in list(px.items()):
        if not isinstance(row, dict):
            continue
        why = None
        impossible = False
        ltd = str(row.get('lastTradeDate') or '')[:10]
        try:
            c, h, l = float(row.get('closePrice')), float(row.get('high')), float(row.get('low'))
            if h < l or c > h or c < l:
                impossible = True
                why = 'close %s outside [low %s, high %s]' % (c, l, h)
        except Exception:
            pass
        if why is None and session and ltd and ltd < session:
            why = 'did not trade this session'
        if why and impossible and ltd and ltd < session:
            why = 'did not trade this session; feed close %s outside [low %s, high %s]' % (c, l, h)
        if why and traded_today(RAW_PRICES.get(sym) or row, session):
            why = None
        if why:
            stale.append((sym, why))
            if impossible:
                IMPOSSIBLE.add(sym)
    names = []
    for sym, why in stale:
        row = px[sym]
        lv = last_valid(bars, sym, session)
        if lv:
            row['openPrice'] = float(lv[1])
            row['high'] = float(lv[2])
            row['low'] = float(lv[3])
            row['closePrice'] = float(lv[4])
            row['volume'] = int(lv[5]) if len(lv) > 5 else row.get('volume')
            s = str(lv[0])
            row['lastTradeDate'] = s[:4] + '-' + s[4:6] + '-' + s[6:8] + 'T00:00:00'
            row['lastValidDate'] = row['lastTradeDate'][:10]
        row['stale'] = True
        row['carried'] = True          # the gate's own word for a row carried from an earlier session
        row['noTrade'] = True
        row['carriedFrom'] = str(row.get('lastTradeDate') or '')[:10]
        row['staleWhy'] = why
        row['sessionDate'] = session
        names.append(sym)
        for sec in ('CARDS', 'HORIZONS'):
            (d.get(sec) or {}).pop(sym, None)
        for sec in ('STATES',):
            ((d.get(sec) or {}).get('s') or {}).pop(sym, None)
        ((d.get('PLANS') or {}).get('plans') or {}).pop(sym, None)
        z = d.get('ZONES')
        if isinstance(z, dict):
            for k in ('z', 'ext', 't'):
                if isinstance(z.get(k), dict):
                    z[k].pop(sym, None)
        for sec in ('TREND', 'TOUCH'):
            if isinstance(d.get(sec), dict):
                d[sec].pop(sym, None)
    # (أ) main, 29 Dec 17:16: a bad-candle symbol also appears in the app with its last valid
    # close and the marker — but it never gets a plan card.
    extra = []
    for sym in (d.get('BAD_CANDLES') or []):
        if sym in px:
            continue
        _raw = RAW_PRICES.get(sym) or {}
        if traded_today(_raw, session):
            # the feed says it traded this session: keep its own row, do not invent one
            px[sym] = dict(_raw)
            continue
        lv = last_valid(bars, sym, session)
        if not lv:
            continue
        seq = bars.get(sym) or []
        prev = None
        for b in seq:
            try:
                bd = int(b[0])
            except Exception:
                continue
            if bd < int(lv[0]) and valid_bar(b):
                prev = b
        name = sym
        try:
            h = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hist', sym + '.json'), encoding='utf-8'))
            name = h.get('name_ar') or name
        except Exception:
            pass
        px[sym] = {
            'closePrice': float(lv[4]), 'openPrice': float(lv[1]), 'high': float(lv[2]),
            'low': float(lv[3]), 'volume': int(lv[5]) if len(lv) > 5 else None,
            'prevClose': float(prev[4]) if prev else float(lv[4]),
            'lastTradeDate': '%s-%s-%sT00:00:00' % (str(lv[0])[:4], str(lv[0])[4:6], str(lv[0])[6:8]),
            'nameA': name, 'rebuiltFromBars': True, 'stale': True, 'carried': True, 'noTrade': True,
            'carriedFrom': '%s-%s-%s' % (str(lv[0])[:4], str(lv[0])[4:6], str(lv[0])[6:8]),
            'staleWhy': 'candle not sound', 'sessionDate': session, 'lastValidDate': '%s-%s-%s' % (str(lv[0])[:4], str(lv[0])[4:6], str(lv[0])[6:8]),
        }
        extra.append(sym)
    if extra:
        # a zone is built on that session's price: without a sound session it cannot stand
        _z = d.get('ZONES')
        if isinstance(_z, dict):
            for _k in ('z', 'ext', 't'):
                if isinstance(_z.get(_k), dict):
                    for _s in extra:
                        _z[_k].pop(_s, None)
        for _sec in ('TREND', 'TOUCH', 'HORIZONS'):
            if isinstance(d.get(_sec), dict):
                for _s in extra:
                    d[_sec].pop(_s, None)
        print('bad-candle symbols shown with their last valid close: %s' % ' '.join(sorted(extra)))
        d['EGX_SNAPSHOT_PRICES'] = px
    if names:
        d['STALE_SESSION'] = {'session': session, 'syms': sorted(names),
                              'why': {s: w for s, w in stale}}
        # ٣) الشموع المستحيلة بتتسجل في نفس القايمة اللي الحارس بيقراها
        bad = set(d.get('BAD_CANDLES') or [])
        for sym in IMPOSSIBLE:
            bad.add(sym)
        d['BAD_CANDLES'] = sorted(bad)
        d['BAD_HIST'] = sorted(set(d.get('BAD_HIST') or []) | bad)
    json.dump(d, open(snap_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('stale: %d symbol(s) kept with their last valid close: %s'
          % (len(names), '; '.join('%s (%s)' % (s, w) for s, w in stale)))


if __name__ == '__main__':
    main()
