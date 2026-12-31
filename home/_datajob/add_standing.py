# -*- coding: utf-8 -*-
"""Adds the standing plan (retest-of-support geometry) to every state entry.

states.json stays the single source the client reads: each symbol gets a `pl`
block with the entry zone, the stop, the two targets and the window it was
computed on. Nothing else in the state entry is touched.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import course_plan


def run(root=ROOT):
    bars = course_plan.load(root)
    p = os.path.join(root, 'states.json')
    doc = json.load(open(p, encoding='utf-8'))
    s = doc.get('s') or {}
    added = 0
    miss = []
    for sym, ent in s.items():
        rows = bars.get(sym.upper())
        if not rows:
            miss.append(sym)
            ent.pop('pl', None)
            continue
        plan, why = course_plan.build_standing(rows)
        if not plan:
            miss.append(sym)
            ent.pop('pl', None)
            continue
        # عدد المرات اللي السعر رجع فيها للدعم في آخر ١٢٦ جلسة (سماحية ٠٫٨٪) — لسطر «ليه السهم ده»
        try:
            _sup=plan.get('sup')
            _tch=0; _touch=False
            for _r in rows[-126:]:
                _hit = abs(_r['l']-_sup)/_sup<=0.008 or (_r['l']<=_sup<=_r['h'])
                if _hit and not _touch: _tch+=1
                _touch=_hit
            plan['tch']=_tch
        except Exception:
            pass
        ent['pl'] = plan
        added += 1
    json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return {'added': added, 'total': len(s), 'missing': miss}


if __name__ == '__main__':
    print(run())
