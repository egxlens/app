# -*- coding: utf-8 -*-
"""أكبر ٣ أسهم في كل قطاع بالسيولة — من نفس لقطة الجلسة المجمدة (snap.json)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _names():
    try:
        return json.load(open(os.path.join(HERE, 'ar_names.json'), encoding='utf-8'))
    except Exception:
        return {}


def build(n=3, sectors=6):
    sp = os.path.join(ROOT, 'snap.json')
    snap = json.load(open(sp, encoding='utf-8'))
    D = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    agg = {}
    for sym, v in px.items():
        if not isinstance(v, dict) or str(v.get('lastTradeDate') or '')[:10] != D or not v.get('sectorA'):
            continue
        a = agg.setdefault(v['sectorA'], {'s': v['sectorA'], 'v': 0.0, 'rows': []})
        val = float(v.get('value') or 0)
        a['v'] += val
        a['rows'].append((sym, val))
    if not agg:
        return None
    names = _names()
    total = sum(a['v'] for a in agg.values())
    out = []
    for a in sorted(agg.values(), key=lambda x: -x['v'])[:sectors]:
        rows = sorted(a['rows'], key=lambda r: -r[1])[:n]
        out.append({
            's': a['s'],
            'v': round(a['v']),
            'top': [
                {'sym': s, 'name': (names.get(s) or ''), 'v': round(val),
                 'share': round(100 * val / a['v'], 1) if a['v'] else 0.0}
                for s, val in rows if val > 0
            ],
        })
    res = {'date': D, 'total': round(total), 'sectors': out}
    snap['SEC_TOP'] = res
    json.dump(snap, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    return res


if __name__ == '__main__':
    r = build()
    if not r:
        print('no data')
    else:
        print('SEC_TOP', r['date'], len(r['sectors']))
        for s in r['sectors'][:3]:
            print(s['s'], s['v'], [(t['sym'], t['v'], t['share']) for t in s['top']])
