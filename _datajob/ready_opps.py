# -*- coding: utf-8 -*-
"""قايمة «فرص الدخول» — تعريف واحد، محسوب مرة واحدة في البيلد.

31 Dec 2026 (أحمد): الشباك والقناص كانوا بيحسبوا القايمة كل واحد لوحده في المتصفح،
فطلعت قايمة مختلفة على كل جهاز (٣ على جهاز، ١ على جهاز). من هنا ورايح القايمة
بتتحسب هنا بس، وبتتكتب في ملف البيانات كحقل واحد `READY_OPPS`، والقناص والشباك
بيقرروا الحقل ده زي ما هو. مفيش أي حساب في المتصفح، ومفيش بديل مختلف.

الشرط (نفس سطر الأساس المنشور: السعر جوّه منطقة الدخول + شمعة تأكيد + سيولة):
  * الحالة في STATES = ready  (الشمعة/الاختراق/السيولة كلها متحققة في السكانر)
  * الكارت موجود وسليم (ok) وفيه نطاق دخول
  * آخر إغلاق جوّه نطاق الدخول (لا فوقه «فات الدخول» ولا تحته «مستني»)
  * سقف النطاق أقل من هدف ١ (الحالة المستحيلة رياضياً مش فرصة)
الترتيب: عائد/مخاطرة أعلى الأول، وبعدين رمز السهم — ترتيب ثابت ميتغيرش.
"""
import json


def build(out, session=None):
    st = ((out.get('STATES') or {}).get('s')) or {}
    cards = out.get('CARDS') or {}
    px = out.get('EGX_SNAPSHOT_PRICES') or {}
    rows, skipped = [], {}
    for sym in sorted(st):
        ent = st[sym] or {}
        if not isinstance(ent, dict) or ent.get('state') != 'ready':
            continue
        c = cards.get(sym) or {}
        if not c.get('ok'):
            skipped[sym] = 'no card'
            continue
        zone = c.get('zone') or ent.get('zone')
        if not zone or len(zone) != 2:
            skipped[sym] = 'no zone'
            continue
        try:
            lo, hi = float(zone[0]), float(zone[1])
        except (TypeError, ValueError):
            skipped[sym] = 'bad zone'
            continue
        close = (px.get(sym) or {}).get('closePrice')
        try:
            close = float(close)
        except (TypeError, ValueError):
            skipped[sym] = 'no close'
            continue
        if close > hi:
            skipped[sym] = 'فات الدخول'
            continue
        if close < lo:
            skipped[sym] = 'مستني السعر'
            continue
        t1 = c.get('t1')
        try:
            t1 = float(t1)
        except (TypeError, ValueError):
            t1 = None
        if t1 is not None and hi >= t1:
            skipped[sym] = 'سقف الدخول فوق هدف ١'
            continue
        s = c.get('s')
        # 1 Jan 2027: الرقم من القاعدة الواحدة (rr_rule) ومن أرقام الكارت نفسه،
        # وأي سهم تحت MIN_RR مايدخلش القايمة — نفس حكم الكارت.
        import rr_rule as _rrr
        rr = _rrr.rr(c.get('e'), s, t1)
        if rr is None or rr < _rrr.MIN_RR:
            skipped[sym] = _rrr.WHY_LOW if rr is not None else 'عائد/مخاطرة مش محسوب'
            continue
        rows.append(dict(sym=sym, close=round(close, 4), zone=[round(lo, 4), round(hi, 4)],
                         t1=(round(t1, 4) if t1 is not None else None),
                         s=(round(float(s), 4) if s is not None else None),
                         rr=rr))
    rows.sort(key=lambda r: (-(r['rr'] if r['rr'] is not None else -1.0), r['sym']))
    out['READY_OPPS'] = dict(
        session=str(session or out.get('SNIPER_LAST_DATE') or '')[:10],
        rule='ready state + close inside entry zone + zone ceiling below target 1; order rr desc then symbol',
        n=len(rows),
        syms=[r['sym'] for r in rows],
        rows=rows,
        skipped=skipped)
    return out['READY_OPPS']


if __name__ == '__main__':
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else 'snap.json'
    d = json.load(open(path, encoding='utf-8'))
    r = build(d)
    json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('READY_OPPS:', r['n'], ', '.join(r['syms']) or 'none')
    print('skipped:', json.dumps(r['skipped'], ensure_ascii=False))
