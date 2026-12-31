# -*- coding: utf-8 -*-
"""قاعدة «عائد/مخاطرة» — تعريف واحد للمشروع كله (١ يناير ٢٠٢٧، أحمد).

الرقم: (هدف ١ − الدخول) ÷ (الدخول − الوقف)، مقرّب لرقمين عشريين.
  * الدخول هو رقم الدخول اللي الكارت وصفحة السهم بيعرضوه (e)، مش سقف النطاق.
    السبب: الوقف والهدف محسوبين من e، فلو استخدمنا سقف النطاق الرقم يبقى متفائل.
  * الحد الأدنى للدخول: MIN_RR = 1.5. أي كارت أقل من كده مايبقاش «جاهز للدخول».
  * الكارت بيحمل الحقل gate='rr' والسبب في gate_why؛ الواجهة بتقرأ الحقل ده
    ومانها بتحسبش القاعدة بنفسها.
"""
MIN_RR = 1.5
WHY_LOW = 'مكسب/مخاطرة أقل من ١.٥'


def rr(entry, stop, t1):
    try:
        e, s, t = float(entry), float(stop), float(t1)
    except (TypeError, ValueError):
        return None
    if not (e > s and t > e):
        return None
    return round((t - e) / (e - s), 2)


def gate(out):
    """يعاير rr من أرقام الكارت نفسه ويحط البوابة. يرجع (عدد اللي اتغير، عدد المرفوض)."""
    changed = 0
    blocked = []
    for sym, c in (out.get('CARDS') or {}).items():
        if not isinstance(c, dict) or not c.get('ok'):
            continue
        v = rr(c.get('e'), c.get('s'), c.get('t1'))
        if v is None:
            c['rr'] = None
            c['gate'] = 'levels'
            c['gate_why'] = 'أرقام الخطة مش صالحة'
            blocked.append(sym)
            continue
        if c.get('rr') is None or abs(float(c['rr']) - v) > 0.004:
            c['rr'] = v
            changed += 1
        if v < MIN_RR:
            c['gate'] = 'rr'
            c['gate_why'] = WHY_LOW
            blocked.append(sym)
        else:
            c.pop('gate', None)
            c.pop('gate_why', None)
    for p in (out.get('SNIPER_PICKS') or []):
        if not isinstance(p, dict):
            continue
        v = rr(p.get('entry'), p.get('stop'), p.get('t1'))
        if v is not None:
            p['rr'] = v
    return changed, blocked
