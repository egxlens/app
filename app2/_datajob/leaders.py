# -*- coding: utf-8 -*-
"""Leaders (أسهم قيادية): the heavy names of each sector, three per sector.

The rule, fixed by the user on 9 Dec 2026:

  * no absolute market-cap gate. Every sector takes its own three largest names,
    ranked by market cap, so the gate is the sector's own size.
  * a name must trade at least MIN_VALUE in the session (سيولة يومية ٥ مليون),
    so an untraded name never gets in.
  * a name must not carry the app's own risk classification: no «مخاطرة مرتفعة»,
    no طياري warning, and not on the الطياري list. القيادية والطياري متنافيان.
  * which sectors appear is decided by SECTOR_MIN_MCAP / SECTOR_MIN_VALUE: a sector
    counts when it holds one heavy, traded name. Without that, all twenty exchange
    sectors would appear and five of them cannot fill three names.

Every excluded name is recorded with its reason in `dropped`, so the card can be
audited without recomputing anything.
"""
SEC_SHORT = {
    'اتصالات و اعلام و تكنولوجيا المعلومات': 'اتصالات',
    'خدمات و منتجات صناعية وسيارات': 'صناعية وسيارات',
    'مقاولات و إنشاءات هندسية': 'مقاولات',
    'أغذية و مشروبات و تبغ': 'أغذية',
    'خدمات النقل والشحن': 'نقل وشحن',
}

def _rank_fields(sym, px_row, rk, trend, zones, plans):
    """The numbers the leaders page sorts by, taken from data the app already has.

    t      : the app's own trend code (TREND.t): 2 up, 1 sideways, 0 down.
    dz     : distance from the entry zone in %, 0 when the price is inside it,
             positive above the zone top and negative below the zone floor.
    turn20 : 20-session average turnover in EGP (the app's own سيولة figure).
    rr     : reward/risk from the app's plan for the symbol, when it has one.
    """
    t = trend.get(sym) if isinstance(trend, dict) else None
    z = zones.get(sym) if isinstance(zones, dict) else None
    dz = None
    try:
        p = float((px_row or {}).get('closePrice') or 0)
    except (TypeError, ValueError):
        p = 0
    if isinstance(z, (list, tuple)) and len(z) >= 2 and p > 0:
        try:
            lo, hi = float(z[0]), float(z[1])
        except (TypeError, ValueError):
            lo, hi = 0, 0
        if hi > lo > 0:
            if lo * 0.995 <= p <= hi * 1.005:
                dz = 0.0
            elif p > hi:
                dz = round((p / hi - 1) * 100, 2)
            else:
                dz = round((p / lo - 1) * 100, 2)
    rr = plans.get(sym) if isinstance(plans, dict) else None
    return {'t': t, 'dz': dz, 'turn20': (rk or {}).get('turn20'), 'rr': rr}


MIN_VALUE = 5000000            # سيولة يومية لا تقل عن ٥ مليون جنيه
PER_SECTOR = 3
SECTOR_MIN_MCAP = 30000000000  # sector set: a sector needs one name this heavy...
SECTOR_MIN_VALUE = 10000000    # ...that also trades this much
SHARIA_FILTER = False          # 31 Dec 2026 12:24am (أحمد): «ما تفلترش شرعي» — التصنيف علامة مش شرط دخول


def _norm(x):
    return ' '.join(str(x or '').split())


def build_leaders(px, date, risk=None, sharia=None, min_value=MIN_VALUE,
                  per_sector=PER_SECTOR, sector_min_mcap=SECTOR_MIN_MCAP,
                  sector_min_value=SECTOR_MIN_VALUE, sharia_filter=SHARIA_FILTER,
                  max_dropped=12, trend=None, zones=None, plans=None):
    px = px or {}
    risk = risk or {}
    sharia = set(sharia or [])
    rows = []
    for sym, row in px.items():
        if not isinstance(row, dict):
            continue
        try:
            mc = float(row.get('mc') or 0)
            val = float(row.get('value') or 0)
        except (TypeError, ValueError):
            continue
        if mc <= 0:
            continue
        sec = _norm(row.get('sectorA'))
        if not sec or sec == '?':
            continue
        rows.append({'sym': sym, 'name': _norm(row.get('nameA')) or sym,
                     'sec': SEC_SHORT.get(sec, sec), 'mc': mc, 'val': val})
    sectors = [s for s in set(r['sec'] for r in rows)
               if any(r['sec'] == s and r['mc'] >= sector_min_mcap and r['val'] >= sector_min_value for r in rows)]
    out = []
    for name in sectors:
        mine = sorted([r for r in rows if r['sec'] == name], key=lambda r: -r['mc'])
        keep, dropped = [], []
        for r in mine:
            rk = risk.get(r['sym'])
            why = []
            if r['val'] < min_value:
                why.append('سيولة أقل من %s مليون' % round(min_value / 1e6, 1))
            if rk is None:
                why.append('مفيش تصنيف خطر')
            else:
                why.extend(rk.get('flags') or [])
            if sharia_filter and r['sym'] not in sharia:
                why.append('غير مصنّف شرعياً')
            rec = {'sym': r['sym'], 'name': r['name'], 'mcap_bn': round(r['mc'] / 1e9, 1),
                   'liq_m': round(r['val'] / 1e6, 1), 'atr_pct': (rk or {}).get('atrPct'),
                   'risk': (rk or {}).get('risk'), 'sh': r['sym'] in sharia}
            rec.update(_rank_fields(r['sym'], px.get(r['sym']), rk, trend, zones, plans))
            if why:
                dropped.append({'sym': r['sym'], 'why': why, 'mcap_bn': rec['mcap_bn']})
            else:
                keep.append(rec)
        chosen = keep[:max(per_sector, 1)]
        if chosen:
            # list = every name in the sector that passes the filters; the page shows
            # all of them and marks the first `per_sector` as the sector's leaders.
            out.append({'name': name, 'n': len(keep), 'top': chosen, 'list': keep,
                        'short': len(keep) < per_sector,
                        'dropped': dropped[:max_dropped], 'dropped_n': len(dropped)})
    out.sort(key=lambda g: (-g['n'], -g['top'][0]['mcap_bn']))
    return {'date': date, 'min_value': min_value, 'sector_min_mcap': sector_min_mcap,
            'per_sector': per_sector, 'sharia_filter': sharia_filter,
            'stocks': sum(g['n'] for g in out), 'sectors': out}
