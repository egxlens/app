#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""محفظة استثمارية: القائمة بتتولد من فلتر analyze_inv نفسه، مش مثبتة بإيد.

كل سهم في القائمة لازم يستوفي الشروط المكتوبة فوقها في التطبيق:
اتجاه صاعد (السعر فوق متوسط ١٠٠ ومتوسط ٥٠ فوق ١٠٠) · دعم رئيسي متجرّب ٣ مرات
على الأقل في ٦ شهور · السعر في حدود ٦٪ من الدعم · عائد/مخاطرة ١.٥ على الأقل.
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import scan_sniper as S


def iso2ms(d):
    try:
        return int(time.mktime(time.strptime(str(d)[:10], '%Y-%m-%d'))) * 1000
    except Exception:
        return 0


def series(snap):
    bars = json.load(open(os.path.join(ROOT, 'bars.json'), encoding='utf-8')).get('bars') or {}
    out = {}
    for sym, rows in bars.items():
        out[sym] = [{'t': iso2ms(r[0]), 'o': r[1], 'h': r[2], 'l': r[3], 'c': r[4], 'v': r[5] if len(r) > 5 else 0}
                    for r in rows if isinstance(r, list) and len(r) >= 5]
    for sym, rows in (snap.get('OWN_HIST') or {}).items():
        have = {r['t'] for r in out.get(sym, [])}
        add = []
        for b in rows:
            if not isinstance(b, list) or len(b) < 5:
                continue
            ms = iso2ms(b[0])
            if ms in have or not b[2] or not b[3] or not b[4]:
                continue
            add.append({'t': ms, 'o': b[1] if b[1] is not None else b[4], 'h': b[2], 'l': b[3], 'c': b[4],
                        'v': b[5] if len(b) > 5 and b[5] is not None else 0})
        if add:
            out[sym] = sorted(out.get(sym, []) + add, key=lambda x: x['t'])
    return out


def build(top_n=8):
    snap = json.load(open(os.path.join(ROOT, 'snap.json'), encoding='utf-8'))
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    ser = series(snap)
    picked, rejected = [], []
    for sym in S.CANDIDATES:
        if sym == 'EAST':
            continue
        row = prices.get(sym) or {}
        bars = ser.get(sym) or []
        if len(bars) < 100:
            continue
        px = row.get('closePrice')
        try:
            px = float(px)
        except (TypeError, ValueError):
            px = None
        # شرطين السيولة والسعر (قرار ٢٢ ديسمبر ١٠:٠٧): مش أقل من ٧٥٠ ألف جنيه متوسط تداول ٢٠ جلسة، وسعر ≥ ١ جنيه
        if px is None or px < 1:
            continue
        try:
            _atr_pct, _turn20 = S.volatility_fields(bars, px)
        except Exception:
            _turn20 = None
        if _turn20 is None or _turn20 < 750000:
            continue
        r = S.analyze_inv(sym, row.get('nameA') or sym, bars, current_price=px)
        if not r:
            continue
        r['turn20'] = _turn20
        r['sec'] = row.get('sectorA') or ''
        try:
            _sup, _res = S.levels(bars, r['entry'])
            r['t_near'] = _res[0] if _res else r['t1']
        except Exception:
            r['t_near'] = r['t1']
        try:
            r['touches'] = S.touch_count(bars, r['stop'] / 0.97, exclude_last=True)
        except Exception:
            r['touches'] = 0
        r['px'] = px
        picked.append(r)
    picked.sort(key=lambda x: -x['score'])
    return picked[:top_n], len(picked)


def rows_for(picked):
    rows = []
    for r in picked:
        entry, stop, t1 = r['entry'], r['stop'], r['t1']
        cap = 15
        rows.append({
            'sym': r['sym'], 'name': r['name'], 'sec': r.get('sec') or '',
            'zone_lo': round(stop / 0.97, 4), 'zone_hi': round(entry, 4),
            'first_lo': round(cap * 0.10, 2), 'first_hi': round(cap * 0.15, 2), 'cap': cap,
            't_near': round(r.get('t_near') or t1, 4), 't_far': round(t1, 4), 'invalid_under': round(stop, 4),
            'status': 'جاهز',
            'status_note': '',
            'reason': 'اتجاه صاعد · دعم متجرّب %d %s · سيولة %s مليون · تذبذب %s' % (
                r['touches'], ('مرة' if r['touches'] >= 11 else 'مرات'),
                ('%g' % (round((r.get('turn20') or 0) / 1e5) / 10)),
                ('منخفض' if (r.get('atrPct') or 0) < 2 else ('متوسط' if (r.get('atrPct') or 0) <= 3.5 else 'مرتفع'))),
            'zone_txt': ('%g – %g' % (round(stop / 0.97, 4), round(entry, 4))).replace('.', ','),
        })
    # قايمة أحمد النهائية (22 ديسمبر 15:41) بترتيبه: EGAL · ORAS · ETEL · AMOC · JUFO
    ORDER = ['EGAL', 'ORAS', 'ETEL', 'AMOC', 'JUFO']
    return sorted(MANUAL_ROWS, key=lambda r: ORDER.index(r['sym']) if r['sym'] in ORDER else 99)


# إضافات يدوية بطلب أحمد (22 ديسمبر 13:22). مش من الفلتر، وبيتكتب عليها «اختيار إضافي».
# أرقامها من داتا التطبيق نفسها: EGAL دعم 265.01 ومقاومة 329 من states.json، والمقاومة اللي بعدها 358 من levels().
MANUAL_ROWS = [
    {
        'sym': 'EGAL', 'name': 'مصر للألومنيوم', 'sec': '',
        'zone_txt': '275 – 279',
        't_near': 329.0, 't_far': 358.0, 'no_stop': True,
        'chip_txt': 'تجميع 10% من المبلغ المخصص',
        'status': 'تجميع', 'status_note': '', 'tag': 'اختيار إضافي',
        'reason': 'إضافة للتجميع بطلب خاص · دعم 265,01 · مقاومة 329',
    },
    {
        'sym': 'ETEL', 'name': 'المصرية للاتصالات', 'sec': '',
        'zone_txt': '142,00 – 145,85',
        't_near': 147.0, 't_far': 151.22, 'no_stop': True,
        'chip_txt': 'تجميع 10% من المبلغ المخصص',
        'status': 'تجميع', 'status_note': '', 'tag': 'اختيار إضافي',
        'reason': 'إضافة للتجميع بطلب خاص · دعم 142,00 · مقاومة 147,00',
    },
    # إضافات أحمد 22 ديسمبر 15:40 — أرقامها من مستويات التطبيق نفسها (دعم/مقاومة من levels())
    {
        'sym': 'AMOC', 'name': 'الاسكندرية للزيوت المعدنية', 'sec': '',
        'zone_txt': '10,65 – 10,87',
        't_near': 12.08, 't_far': 12.53, 'no_stop': True,
        'chip_txt': 'تجميع 10% من المبلغ المخصص',
        'status': 'تجميع', 'status_note': '', 'tag': 'اختيار إضافي',
        'reason': 'إضافة للتجميع بطلب خاص · دعم 10,65 · مقاومة 12,08',
    },
    {
        'sym': 'ORAS', 'name': 'اوراسكوم كونستراكشون', 'sec': '',
        'zone_txt': '712,01 – 717,99',
        't_near': 779, 't_far': 833.48, 'no_stop': True,
        'chip_txt': 'تجميع 10% من المبلغ المخصص',
        'status': 'تجميع', 'status_note': '', 'tag': 'اختيار إضافي',
        'reason': 'إضافة للتجميع بطلب خاص · دعم 712,01 · مقاومة 779',
    },
    {
        'sym': 'JUFO', 'name': 'جهينة للصناعات الغذائية', 'sec': '',
        'zone_txt': '18,70 – 19,71',
        't_near': 22.10, 't_far': 22.70, 'no_stop': True,
        'chip_txt': 'تجميع 10% من المبلغ المخصص',
        'status': 'تجميع', 'status_note': '', 'tag': 'اختيار إضافي',
        'reason': 'إضافة للتجميع بطلب خاص · دعم 18,70 · مقاومة 22,10',
    },
]


if __name__ == '__main__':
    picked, total = build()
    print('qualifying', total, '-> taking', len(picked))
    for r in picked:
        print(' ', r['sym'], 'score', r['score'], 'entry', r['entry'], 'stop', r['stop'], 't1', r['t1'], 'rr', r['rr'], 'touches', r['touches'], 'turn20', r.get('turn20'))
