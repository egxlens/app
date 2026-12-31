# -*- coding: utf-8 -*-
"""تدقيق النسب (31 Dec 2026, أحمد): كل نسبة في التطبيق لازم تطلع من نفس الحقلين
الرسميين في لقطة البورصة: closePrice و prevClose، وبالسطر ده بنطبع في كل بيلد
عدد الأسهم النضيفة وعدد اللي مدخلاتها مش من جلسة حقيقية (carried/noTrade/stale)
وأسماءهم — دول اللي نسبتهم مش حركة جلسة حقيقية.
"""
import json


def audit(out, verbose=False):
    P = out.get('EGX_SNAPSHOT_PRICES') or {}
    clean, flagged = 0, []
    for sym in sorted(P):
        p = P[sym] or {}
        c, pc = p.get('closePrice'), p.get('prevClose')
        try:
            c, pc = float(c), float(pc)
        except (TypeError, ValueError):
            continue
        if not (pc > 0):
            continue
        chg = (c - pc) / pc * 100.0
        if p.get('carried') or p.get('noTrade') or p.get('stale') or p.get('rebuiltFromBars'):
            flagged.append((sym, round(chg, 2), p.get('carriedFrom') or p.get('lastValidDate') or '', p.get('staleWhy') or ''))
        else:
            clean += 1
    print('change audit: %d clean, %d flagged%s' % (
        clean, len(flagged), (' (' + ', '.join(f[0] for f in flagged) + ')') if flagged else ''))
    if verbose:
        for f in flagged:
            print('   flagged %s %+.2f%% from %s %s' % f)
    return {'clean': clean, 'flagged': flagged}


if __name__ == '__main__':
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else 'snap.json'
    audit(json.load(open(path, encoding='utf-8')), verbose=True)
