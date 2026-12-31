#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قاعدة العرض: ممنوع كارت يعرض هدف أول أقرب من الوقف.

لما rr(t1) < 1، الكارت بيعرض t2 كهدف، وt1 القديم بيتحول لـ«مقاومة قريبة» (near).
الكارت اللي مالوش t2 بيتشال منه الهدف ويفضل معاه المقاومة القريبة.
الأرقام نفسها ما بتتحسبش من جديد: نفس المستويات اللي في الداتا، بس العرض يتغيّر.
PLANS_HIST ما بيتلمسش (تاريخ مجمّد).

usage: rr_show.py [snap.json]
"""
import json, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def apply(snap):
    cards = snap.get('CARDS') or {}
    states = ((snap.get('STATES') or {}).get('s') or {})
    plans = ((snap.get('PLANS') or {}).get('plans') or {})
    course = snap.get('COURSE_PLANS') or {}
    changed, dropped = [], []
    for sym, c in cards.items():
        if not isinstance(c, dict) or not c.get('ok'):
            continue
        e, s, t1 = c.get('e'), c.get('s'), c.get('t1')
        try:
            e, s, t1 = float(e), float(s), float(t1)
        except Exception:
            continue
        if s >= e or t1 <= e:
            continue
        if (t1 - e) / (e - s) >= 1:
            continue
        old1 = t1
        t2, t3 = c.get('t2'), c.get('t3')
        # أول هدف فوق الدخول بيحقق ١:١ مع الوقف — نلف على t2 وt3 بالترتيب
        new1 = None
        for cand in (c.get('t2'), c.get('t3')):
            if isinstance(cand, (int, float)) and cand > e * 1.005 and (float(cand) - e) / (e - s) >= 1:
                new1 = float(cand)
                break
        c['near'] = round(old1, 4)
        if new1 is None:
            # مفيش مستوى يحقق ١:١: الكارت ميبقاش خطة بدل ما يعرض «هدف 0»
            c['t1'] = round(old1, 4)
            c['t2'] = None
            c['ok'] = False
            c['state'] = 'wait'
            c['why'] = 'مفيش هدف ١:١ من الوقف'
            dropped.append(sym)
        else:
            c['t1'] = round(new1, 4)
            c['t2'] = round(float(t3), 4) if isinstance(t3, (int, float)) and t3 > new1 else None
            c['rr'] = round((new1 - e) / (e - s), 2)
            changed.append(sym)
        for box in (states.get(sym), course.get(sym)):
            if isinstance(box, dict):
                if box.get('target') is not None and abs(float(box['target']) - old1) < 1e-6:
                    box['target'] = c['t1']
                if box.get('t2') is not None and (c['t1'] is None or float(box['t2']) <= float(c['t1'])):
                    box['t2'] = c['t2']
                if c['t1'] is not None:
                    box['rr'] = c['rr']
        pl = plans.get(sym)
        if isinstance(pl, dict) and isinstance(pl.get('spec'), list) and len(pl['spec']) > 2:
            if pl['spec'][2] is not None and abs(float(pl['spec'][2]) - old1) < 1e-6:
                pl['spec'][2] = c['t1']
                if len(pl['spec']) > 3:
                    pl['spec'][3] = c['t2']
    return {'retargeted': len(changed), 'target_dropped': len(dropped), 'dropped': dropped}


def main():
    p = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'snap.json')
    snap = json.load(open(p, encoding='utf-8'))
    res = apply(snap)
    json.dump(snap, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(json.dumps(res, ensure_ascii=False))


if __name__ == '__main__':
    main()
