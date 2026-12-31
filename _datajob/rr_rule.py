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
WHY_STOP = 'وقف بعيد عن الدخول — مراجعة'
MAX_STOP_DROP = 0.5   # stop more than 50% below the entry is not a plan, it is a data problem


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
        # 1 Jan 2027 (أحمد): كارت من نطاق يوم واحد ووقفه بعيد أكتر من ١٢٪ — مراجعة.
        if c.get('basis') == 'range':
            try:
                _e2 = float(c.get('e')); _s2 = float(c.get('s'))
                if _e2 > 0 and _s2 < _e2 * (1 - 0.12):
                    c['gate'] = 'stop'
                    c['gate_why'] = 'نطاق يوم واحد ووقف بعيد — مراجعة'
                    blocked.append(sym)
                    continue
            except (TypeError, ValueError):
                pass
        # 1 Jan 2027 (أحمد): وقف لازق في الدخول (أقرب من ١٪) مش وقف — «مراجعة».
        try:
            _e3 = float(c.get('e')); _s3 = float(c.get('s'))
            if _e3 > 0 and _s3 >= _e3 * 0.99:
                c['gate'] = 'stop'
                c['gate_why'] = 'وقف لازق في الدخول — مراجعة'
                blocked.append(sym)
                continue
        except (TypeError, ValueError):
            pass
        # 1 Jan 2027 (أحمد): وقف بعيد بشكل مستحيل (أكتر من ٥٠٪ تحت الدخول) مش خطة — الكارت بيقول «مراجعة».
        try:
            _e = float(c.get('e')); _s = float(c.get('s'))
            if _e > 0 and _s > 0 and _s < _e * (1 - MAX_STOP_DROP):
                c['gate'] = 'stop'
                c['gate_why'] = WHY_STOP
                blocked.append(sym)
                continue
        except (TypeError, ValueError):
            pass
        # 1 Jan 2027 (أحمد): النطاق لازم يحتوي الدخول — لو الأرقام اتحدثت والنطاق قديم، بنعيد بناءه.
        try:
            _zz = c.get('zone') or []
            _ee = float(c.get('e'))
            if len(_zz) == 2:
                _lo, _hi = float(_zz[0]), float(_zz[1])
                if not (_lo <= _ee <= _hi):
                    _hi2 = _ee * 1.02
                    try:
                        _t1v = float(c.get('t1'))
                        if _hi2 >= _t1v:
                            _hi2 = _t1v * 0.999
                    except (TypeError, ValueError):
                        pass
                    c['zone'] = [round(_ee, 4), round(_hi2, 4)]
        except (TypeError, ValueError):
            pass
        # 1 Jan 2027 (أحمد): «جاهز للدخول» = سقف النطاق تحت هدف ١. الكارت كان بيخالف القاعدة دي.
        try:
            _z = c.get('zone') or []
            if len(_z) == 2 and float(_z[1]) >= float(c.get('t1')):
                c['gate'] = 'zone'
                c['gate_why'] = 'سقف النطاق فوق هدف ١'
                blocked.append(sym)
                continue
        except (TypeError, ValueError):
            pass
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
