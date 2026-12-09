# -*- coding: utf-8 -*-
"""Leaders list: the fixed heavy names of the EGX.

A stock is a leader when its market cap clears MIN_MCAP and it actually trades
MIN_VALUE in the session. Grouped by sector, strongest two per sector, ranked by
market cap. Not zone based, so the list does not change session to session; it
changes only when a company crosses the gate.
"""
SEC_SHORT = {
    'اتصالات و اعلام و تكنولوجيا المعلومات': 'اتصالات',
    'خدمات و منتجات صناعية وسيارات': 'صناعية وسيارات',
    'مقاولات و إنشاءات هندسية': 'مقاولات',
    'أغذية و مشروبات و تبغ': 'أغذية',
    'خدمات النقل والشحن': 'نقل وشحن',
}


def _norm(x):
    return ' '.join(str(x or '').split())


def build_leaders(px, date, min_value=20000000, min_mcap=50000000000, per_sector=2):
    groups = {}
    for sym, row in (px or {}).items():
        if not isinstance(row, dict):
            continue
        try:
            mc = float(row.get('mc') or 0)
            val = float(row.get('value') or 0)
        except (TypeError, ValueError):
            continue
        if mc < min_mcap or val < min_value:
            continue
        sec = _norm(row.get('sectorA'))
        name = SEC_SHORT.get(sec, sec) or 'غير مصنّف'
        groups.setdefault(name, []).append({
            'sym': sym,
            'name': _norm(row.get('nameA')) or sym,
            'mcap_bn': round(mc / 1e9, 1),
            'liq_m': round(val / 1e6, 1),
        })
    sectors = []
    for name, lst in groups.items():
        lst.sort(key=lambda r: -r['mcap_bn'])
        sectors.append({'name': name, 'n': len(lst), 'top': lst[:per_sector], 'list': lst})
    sectors.sort(key=lambda g: (-g['n'], -g['top'][0]['mcap_bn']))
    return {'date': date, 'min_mcap': min_mcap, 'min_value': min_value,
            'stocks': sum(g['n'] for g in sectors), 'sectors': sectors}
