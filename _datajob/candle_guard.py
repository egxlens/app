#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حارس الشموع: السهم اللي إغلاقه برّه [الأدنى, الأعلى] (أو أعلى أقل من أدنى أو قيمة ≤ 0)
أو الأعلى أقل من الأدنى، أو أي قيمة ≤ 0) ما ينفعش يبقى له خطة.

بيتنادى من make_snap قبل فحص النشر، وبيقدر يتشغل لوحده:
    python3 _datajob/candle_guard.py            # تقرير بس
    python3 _datajob/candle_guard.py --fix      # يعلّم الأسهم في snap.json و pa-sniper.json
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHY = 'بيانات غير سليمة'


def bar_bad(bar):
    """bar = [yyyymmdd, open, high, low, close, volume]"""
    try:
        _, o, h, l, c = bar[0], float(bar[1]), float(bar[2]), float(bar[3]), float(bar[4])
    except (TypeError, ValueError, IndexError):
        return True
    if not all(x == x for x in (o, h, l, c)):   # NaN
        return True
    if min(o, h, l, c) <= 0:
        return True
    if h < l:
        return True
    # الفتح برّه المدى مش عيب: سنابشوت البورصة بيحط openPrice = الإغلاق السابق.
    # الإغلاق هو اللي لازم يبقى جوّه [الأدنى, الأعلى] — ده اللي بتبني عليه الخطط.
    eps = 1e-9
    return (c > h + eps) or (c < l - eps)


def bad_symbols(bars):
    bars = (bars or {}).get('bars') if isinstance(bars, dict) else bars
    out = {}
    for sym, arr in (bars or {}).items():
        if not arr:
            continue
        if bar_bad(arr[-1]):
            out[sym] = arr[-1]
    return out


def apply_fix(root=ROOT):
    snap_p = os.path.join(root, 'snap.json')
    bars_p = os.path.join(root, 'bars.json')
    snap = json.load(open(snap_p, encoding='utf-8'))
    bars = json.load(open(bars_p, encoding='utf-8'))
    bad = bad_symbols(bars)
    try:
        bad = set(bad) | set(json.load(open(snap_p, encoding='utf-8')).get('BAD_CANDLES') or []) | set(json.load(open(snap_p, encoding='utf-8')).get('BAD_HIST') or [])
    except Exception:
        pass

    cards = snap.get('CARDS') or {}
    marked = 0
    for sym in bad:
        c = cards.get(sym) or {}
        if c.get('ok') is False and c.get('why') == WHY:
            continue
        cards[sym] = {'ok': False, 'why': WHY, 'e': None, 's': None, 't1': None,
                      't2': None, 't3': None, 'rr': None}
        marked += 1
    snap['CARDS'] = cards

    # 29 Dec: a bad-candle symbol must not exist in the data at all — no price row,
    # no list row — so no screen (stock page, portfolio, valuation, tayari) has a
    # number to show. Removed, not zeroed.
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    # المفتاح ممكن ييجي بحالة حروف مختلفة (DEIN_R1 / DEIN_r1 / DEINR1) — المقارنة بالشكل المطبَّع
    _bad_u = set()
    for _b in bad:
        _bad_u.add(str(_b)); _bad_u.add(str(_b).upper()); _bad_u.add(str(_b).replace('_', '').upper())
    gone = []
    for _s in list(prices):
        if _s in _bad_u or str(_s).replace('_', '').upper() in _bad_u:
            prices.pop(_s, None)
            gone.append(_s)
    snap['EGX_SNAPSHOT_PRICES'] = prices
    _tay = snap.get('TAYARI_LIST')
    if isinstance(_tay, list):
        snap['TAYARI_LIST'] = [x for x in _tay if (x.get('sym') if isinstance(x, dict) else x) not in bad]
    _mv = snap.get('EGX_SNAPSHOT_MOVERS') or {}
    if isinstance(_mv, dict):
        for _k in ('up', 'dn'):
            if isinstance(_mv.get(_k), list):
                _mv[_k] = [x for x in _mv[_k] if (x.get('sym') if isinstance(x, dict) else x) not in bad]
        snap['EGX_SNAPSHOT_MOVERS'] = _mv
    _eg = snap.get('SNIPER_EGX')
    if isinstance(_eg, dict):
        for _s in list(_eg):
            if _s in bad:
                _eg.pop(_s, None)
    # 29 Dec: the app normalises a typed symbol by dropping the underscore (DEIN_R1 -> DEINR1),
    # so the underscore symbols get an alias key with the same rows — otherwise tapping the stock
    # lands on "not in the list" even though it has a plan.
    _al = 0
    for _s in list(snap.get('EGX_SNAPSHOT_PRICES') or {}):
        if '_' in _s and _s not in _bad_u and str(_s).replace('_', '').upper() not in _bad_u:
            _a = _s.replace('_', '').upper()
            if _a and _a not in snap['EGX_SNAPSHOT_PRICES']:
                snap['EGX_SNAPSHOT_PRICES'][_a] = dict(snap['EGX_SNAPSHOT_PRICES'][_s])
                _al += 1
    for _s in list(snap.get('CARDS') or {}):
        if '_' in _s:
            _a = _s.replace('_', '').upper()
            if _a and _a not in snap['CARDS']:
                snap['CARDS'][_a] = dict(snap['CARDS'][_s])
                _al += 1
    if _al:
        print('candle guard: %d underscore aliases added (DEIN_R1 -> DEINR1 ...)' % _al)
    print('candle guard: removed %d symbols from prices (%d left), %d from tayari, movers pruned'
          % (len(gone), len(prices), len(snap.get('TAYARI_LIST') or [])))

    # the sniper screen and the states must not carry a plan for these either
    dropped = []
    st = (snap.get('STATES') or {}).get('s') or {}
    for sym in bad:
        if sym in st:
            st.pop(sym, None)
            dropped.append(sym)
    if snap.get('STATES'):
        snap['STATES']['s'] = st
    picks = snap.get('SNIPER_PICKS')
    if isinstance(picks, list):
        snap['SNIPER_PICKS'] = [x for x in picks if (x.get('s') or x.get('sym')) not in bad]

    snap['BAD_CANDLES'] = sorted(bad)
    hist = set(snap.get('BAD_HIST') or [])
    hist |= set(bad)
    snap['BAD_HIST'] = sorted(hist)

    with open(snap_p, 'w', encoding='utf-8') as f:
        json.dump(snap, f, ensure_ascii=False, separators=(',', ':'))

    # الكارت بيفضل في القايمة (طلب أحمد: يتشال من الخطط ويظهر له «بيانات غير سليمة» في الكارت)،
    # والقايمة نفسها مش بتتغير — الحارس بيمسح أرقام الخطة بس.
    return bad, marked, dropped, 0


def report(root=ROOT):
    bars = json.load(open(os.path.join(root, 'bars.json'), encoding='utf-8'))
    bad = bad_symbols(bars)
    return bad


if __name__ == '__main__':
    fix = '--fix' in sys.argv
    if fix:
        bad, marked, dropped, pa_dropped = apply_fix()
        print('candle guard: %d bad candles, %d cards marked "%s", %d states dropped, %d sniper rows dropped'
              % (len(bad), marked, WHY, len(dropped), pa_dropped))
        print('bad:', ', '.join(sorted(bad)))
    else:
        bad = report()
        print('candle guard report: %d bad candles' % len(bad))
        for sym, bar in sorted(bad.items()):
            print('  %-8s %s' % (sym, bar))
