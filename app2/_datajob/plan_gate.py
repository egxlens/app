# -*- coding: utf-8 -*-
"""بوابة خطة السهم (31 Dec 2026, أحمد): هدف ١ لازم يكون **فوق سقف نطاق الدخول** بهامش،
والعائد/المخاطرة محسوب من سقف النطاق. أي سهم مستحيل فيه ده (هدف جوّه النطاق أو عند السقف)
بيتعلّم plan_ok=False وrr=None، والواجهة بتكتب «مش صفقة» بدل أرقام متناقضة.
"""
import json


def apply(out):
    C = out.get('CARDS') or {}
    bad = []
    for sym, c in C.items():
        if not isinstance(c, dict) or not c.get('ok'):
            continue
        z, t1 = c.get('zone'), c.get('t1')
        try:
            lo, hi = float(z[0]), float(z[1])
        except (TypeError, ValueError, IndexError):
            continue
        try:
            t1 = float(t1)
        except (TypeError, ValueError):
            continue
        ok = (t1 > hi) and ((t1 - hi) / hi > 0.001)     # فوق السقف بـ0.1% على الأقل
        c['plan_ok'] = bool(ok)
        if not ok:
            c['plan_why'] = 'هدف ١ عند سقف نطاق الدخول أو جوّه'
            c['rr'] = None
            bad.append((sym, round(lo, 4), round(hi, 4), round(t1, 4)))
        else:
            c.pop('plan_why', None)
    # الآفاق كمان: أي هدف أفق جوّه نطاق الدخول = خطة مستحيلة → ok=False وr=None
    H = out.get('HORIZONS') or {}
    hbad = []
    for sym, hz in H.items():
        c = C.get(sym) or {}
        z = c.get('zone')
        try:
            lo, hi = float(z[0]), float(z[1])
        except (TypeError, ValueError, IndexError):
            continue
        for k, h in (hz or {}).items():
            if not isinstance(h, dict):
                continue
            try:
                t = float(h.get('t'))
            except (TypeError, ValueError):
                continue
            if t <= hi:
                h['ok'] = False
                h['r'] = None
                h['why'] = 'هدف %s عند سقف نطاق الدخول أو جوّه' % k
                hbad.append((sym, k, round(t, 4), round(hi, 4)))
    out['PLAN_GATE'] = {'n_bad': len(bad), 'bad': [b[0] for b in bad],
                        'n_hz_bad': len(hbad), 'hz_bad': [h[0] + ':' + h[1] for h in hbad]}
    print('plan gate: %d cards ok, %d marked مش صفقة%s' % (
        len([1 for c in C.values() if isinstance(c, dict) and c.get('plan_ok')]), len(bad),
        (' (' + ', '.join(b[0] for b in bad) + ')') if bad else ''))
    return bad


if __name__ == '__main__':
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else 'snap.json'
    d = json.load(open(p, encoding='utf-8'))
    bad = apply(d)
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    for b in bad:
        print('  bad %s zone %s-%s t1 %s' % b)
