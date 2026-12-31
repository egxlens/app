#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""أرشيف كل الأسهم لكل جلسة: القفل والدعم والمقاومة والدخول وسبب عدم النشر.

المصدر: course_plan.load (سلسلة الشموع لكل سهم) + history/sessions/<date>.json
(الخطط المنشورة فعلًا). كل رقم محسوب من نفس دوال القواعد، مش مكتوب بالعين.
الأسهم اللي ملهاش خطة منشورة بتتحفظ بردو، ومعاها سبب الرفض بالسطر.

usage: make_sessions_all.py [--sessions 5] [--out sessions-all.json]
"""
import json, os, sys, argparse, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import course_plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sessions', type=int, default=5)
    ap.add_argument('--out', default=os.path.join(ROOT, 'sessions-all.json'))
    a = ap.parse_args()

    bars = json.load(open(os.path.join(ROOT, 'bars.json'), encoding='utf-8')).get('bars') or {}
    alldates = sorted({str(b[0]) for rows in bars.values() for b in rows if isinstance(b, list)})
    dates = [d[:4] + '-' + d[4:6] + '-' + d[6:] for d in alldates[-a.sessions:]]

    ideas = {}
    for d in dates:
        p = os.path.join(ROOT, 'history', 'sessions', d + '.json')
        if os.path.exists(p):
            j = json.load(open(p, encoding='utf-8'))
            ideas[d] = {x.get('sym'): x for x in (j.get('ideas') or [])}
        else:
            ideas[d] = None

    series = course_plan.load(ROOT)
    syms = {}
    for sym in sorted(series):
        rows = series[sym]
        recs = []
        for d in dates:
            upto = [r for r in rows if r['d'] <= d]
            if len(upto) < course_plan.MIN_SESSIONS:
                continue
            rec = {'d': d, 'c': round(upto[-1]['c'], 4)}
            st = None
            try:
                st, _ = course_plan.build_standing(upto)
            except Exception:
                st = None
            if st:
                rec['sup'] = st.get('sup')
                rec['res'] = st.get('res1')
            arch = ideas.get(d)
            if arch is None:
                rec['p'] = 0
                rec['w'] = 'مفيش أرشيف محفوظ للجلسة دي'
            elif sym in arch:
                it = arch[sym]
                rec['p'] = 1
                rec['e'] = it.get('entry')
                rec['s'] = it.get('stop')
                rec['t1'] = it.get('t1')
            else:
                rec['p'] = 0
                try:
                    _p, why = course_plan.build(upto)
                    rec['w'] = why or ''
                except Exception:
                    rec['w'] = 'تعذر الحساب'
            recs.append(rec)
        if recs:
            syms[sym] = recs

    out = {'v': 1,
           'generated': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M'),
           'sessions': dates, 'syms': syms}
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    n_pub = sum(1 for s in syms.values() for r in s if r.get('p'))
    print('sessions', dates, 'syms', len(syms), 'rows', sum(len(v) for v in syms.values()),
          'published rows', n_pub, 'bytes', os.path.getsize(a.out))


if __name__ == '__main__':
    main()
