# -*- coding: utf-8 -*-
"""تدقيق النسب (31 Dec 2026, أحمد): كل نسبة في التطبيق لازم تطلع من نفس الحقلين
الرسميين في لقطة البورصة: closePrice و prevClose، وبالسطر ده بنطبع في كل بيلد
عدد الأسهم النضيفة وعدد اللي مدخلاتها مش من جلسة حقيقية (carried/noTrade/stale)
وأسماءهم — دول اللي نسبتهم مش حركة جلسة حقيقية.
"""
import json
import os

# الحالات المعروفة اللي نسبتنا فيها مختلفة عن ثاندر بالرغم إن الحساب من الحقلين الرسميين.
# المرجع الرسمي مايتغيّرش — التسجيل في الملف ده للتوثيق بس (31 Dec 2026).
KNOWN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'known_change_diffs.json')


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
    try:
        _k = json.load(open(KNOWN_FILE, encoding='utf-8')).get('items') or []
        if _k:
            print('change audit: known diffs vs external app: ' + ', '.join('%s(%+.2f vs %+.2f)' % (i['sym'], i['ours_pct'], i['thndr_pct']) for i in _k))
    except Exception as _e:
        pass
    if verbose:
        for f in flagged:
            print('   flagged %s %+.2f%% from %s %s' % f)
    return {'clean': clean, 'flagged': flagged}


if __name__ == '__main__':
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else 'snap.json'
    audit(json.load(open(path, encoding='utf-8')), verbose=True)
