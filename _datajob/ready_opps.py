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

# أكواد حقوق/إصدارات مالهاش كارت في الشبكة — مصدر واحد، بيتكتب في البيانات كمان.
EXCLUDE_SYMS = ('EGBKRSK01CV',)


def build(out, session=None):
    st = ((out.get('STATES') or {}).get('s')) or {}
    cards = out.get('CARDS') or {}
    px = out.get('EGX_SNAPSHOT_PRICES') or {}
    rows, skipped = [], {}
    import re as _re
    for sym in sorted(cards):
        # نفس فلتر الشبكة: حقوق/إصدارات مكررة (_r1/_r2) وأكواد الحقوق مش بتظهر ككارت،
        # فماتتحسبش في العدّاد. القايمة دي بتتكتب في البيانات والواجهة بتقراها.
        if _re.search(r'_r\d+$', sym, _re.I) or sym in EXCLUDE_SYMS:
            skipped[sym] = 'إصدار حقوق مش سهم'
            continue
        ent = st.get(sym) or {}
        c = cards.get(sym) or {}
        if not c.get('ok'):
            skipped[sym] = 'no card'
            continue
        # 1 Jan 2027 (أحمد): القناص = اللي عدّى شرط الكورس (state ready) + السعر مش فوق
        # سقف نطاقه + عائد/مخاطرة ≥ ١.٥. أي حاجة تانية تتحسب «تحت المراقبة» بس.
        if ent.get('state') != 'ready':
            skipped[sym] = 'مش جاهز للدخول (شرط الكورس)'
            continue
        # 1 Jan 2027 (أحمد): أي كارت عليه بوابة (rr أو وقف مستحيل) مش «جاهز للدخول» — العدّاد
        # لازم يطابق اللي على الشبكة بالحرف.
        if c.get('gate'):
            skipped[sym] = c.get('gate_why') or 'بوابة'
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
        # 1 Jan 2027 (أحمد): السعر تحت الحد الأدنى للنطاق بيتحسب — الشرط سقف النطاق بس.
        t1 = c.get('t1')
        try:
            t1 = float(t1)
        except (TypeError, ValueError):
            t1 = None
        if t1 is not None and hi >= t1:
            skipped[sym] = 'سقف الدخول فوق هدف ١'
            continue
        if t1 is not None and close >= t1:
            skipped[sym] = 'عدى الهدف الأول'
            continue
        # الكارت مايعرضش «جاهز للدخول» غير لما تكون الأربعة أرقام كاملة — نفس الشرط هنا.
        if c.get('t2') is None:
            skipped[sym] = 'هدف ٢ مش محسوب'
            continue
        s = c.get('s')
        try:
            t2 = float(c.get('t2'))
        except (TypeError, ValueError):
            t2 = None
        e = c.get('e')
        try:
            e = float(e)
        except (TypeError, ValueError):
            e = None
        # 1 Jan 2027 (أحمد): كارت أرقامه مش ماشية على بعضها (هدف تحت الدخول، أو هدف ٢ تحت
        # هدف ١، أو وقف فوق الدخول) مايدخلش القايمة — ده اللي بيطلّع رقم غلط على كارت حي.
        if e is None or s is None or t1 is None or t2 is None:
            skipped[sym] = 'أرقام الكارت ناقصة'
            continue
        if not (e > s and t1 > e and t2 > t1):
            skipped[sym] = 'أرقام الكارت مش ماشية على بعضها'
            continue
        # 1 Jan 2027: الرقم من القاعدة الواحدة (rr_rule) ومن أرقام الكارت نفسه،
        # وأي سهم تحت MIN_RR مايدخلش القايمة — نفس حكم الكارت.
        import rr_rule as _rrr
        rr = _rrr.rr(c.get('e'), s, t1)
        if rr is None or rr < _rrr.MIN_RR:
            skipped[sym] = _rrr.WHY_LOW if rr is not None else 'عائد/مخاطرة مش محسوب'
            continue
        row = dict(sym=sym, close=round(close, 4), zone=[round(lo, 4), round(hi, 4)],
                   e=round(e, 4), s=round(float(s), 4), t1=round(t1, 4), t2=round(t2, 4),
                   rr=rr, state='ready', why=(ent.get('why') or ''))
        rows.append(row)
    rows.sort(key=lambda r: (-(r['rr'] if r['rr'] is not None else -1.0), r['sym']))
    # 1 Jan 2027 (أحمد): «جاهز للدخول» = السعر جوّه المنطقة + عائد/مخاطرة ≥ ١.٥ + سقف النطاق
    # تحت هدف ١ — نفس قاعدة الكارت بالحرف، فالعدّاد والشبكة بيطلعوا نفس الرقم.
    # المجموعة الأشد (حالة ready = شمعة تأكيد + سيولة) بقت CONFIRMED_OPPS باسم «فرص مؤكدة».
    out['EXCLUDE_SYMS'] = list(EXCLUDE_SYMS)
    # 1 Jan 2027 (أحمد): مفتاح واحد للقناص، والقناص بيقرا CONFIRMED_OPPS وبيرجع لـ READY_OPPS.
    # الاتنين بنفس القايمة بالحرف — مفيش أي مفتاح تاني فيه قايمة قديمة تتقرا.
    _rule = 'ready state + close at or below entry zone ceiling + rr >= MIN_RR + zone ceiling below target 1 + card numbers in order'
    _session = str(session or out.get('SNIPER_LAST_DATE') or '')[:10]
    _syms = [r['sym'] for r in rows]
    out['CONFIRMED_OPPS'] = dict(session=_session, rule=_rule, n=len(rows), syms=_syms, rows=rows)
    out['READY_OPPS'] = dict(session=_session, rule=_rule, n=len(rows), syms=_syms, rows=rows,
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
