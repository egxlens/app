#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""خطط الأيام اللي فاتت: آخر ٥ جلسات، الأفكار اللي السعر دخلها فعلًا بس.

المصدر: history/sessions/<date>.json (الأفكار كما نزلت بأرقامها) + bars.json (شموع الجلسات).
القواعد:
  - الفكرة تتفتح أول جلسة بعد نشرها يكون فيها أدنى سعر <= الدخول.
  - النتيجة: أول جلسة بعد الفتح تلمس الهدف = «لمس الهدف»، أو تضرب الوقف = «ضرب الوقف»،
    ولو الاتنين في نفس الجلسة تتحسب «ضرب الوقف» (أسوأ حالة، زي قاعدة السجل).
  - لو لسه محصلش حاجة: «لسه مفتوحة» بسعر آخر إغلاق.
  - النسبة من الدخول لسعر الخروج.
  - الفكرة اللي السعر مالمسش دخولها ما بتظهرش خالص.

usage: make_past_plans.py [--sessions N] [--out PATH]
"""
import json, os, sys, argparse, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(name):
    with open(os.path.join(ROOT, name), encoding='utf-8') as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sessions', type=int, default=5)
    ap.add_argument('--dates', default='', help='comma-separated session dates, oldest first (overrides --sessions)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'past-plans.json'))
    a = ap.parse_args()

    bars = load('bars.json').get('bars') or {}
    try:
        names = load('names.json')
    except Exception:
        names = {}

    def bar(sym, day):
        for b in bars.get(sym) or []:
            if isinstance(b, list) and b[0] == day:
                return b
        return None

    alldays = sorted({b[0] for arr in bars.values() for b in arr if isinstance(b, list)})
    sdir = os.path.join(ROOT, 'history', 'sessions')
    files = sorted(f for f in os.listdir(sdir) if f.endswith('.json') and f != 'index.json')
    dates = [f[:-5] for f in files][-a.sessions:]
    if a.dates:
        dates = [d.strip() for d in a.dates.split(',') if d.strip()]

    def sday(d):
        return int(d.replace('-', ''))

    sessions = []
    for sd in dates:
        try:
            doc = json.load(open(os.path.join(sdir, sd + '.json'), encoding='utf-8'))
        except Exception:
            sessions.append({'date': sd, 'ideas': 0, 'filled': 0, 'missing': True, 'rows': []})
            continue
        ideas = doc.get('ideas') or []
        rows = []
        for it in ideas:
            sym = it.get('sym'); e = it.get('entry'); t1 = it.get('t1'); st = it.get('stop')
            if not sym or None in (e, t1, st):
                continue
            fill = None
            for day in [x for x in alldays if x > sday(sd)]:
                b = bar(sym, day)
                if b and b[3] <= e:
                    fill = day
                    break
            if fill is None:
                continue                      # السعر ما دخلش — ما بتظهرش
            outcome, exitp, resday = None, None, None
            for day in [x for x in alldays if x > sday(sd)]:
                b = bar(sym, day)
                if not b or day < fill:
                    continue
                if b[3] <= st:
                    outcome, exitp, resday = 'stop', st, day
                    break
                if b[2] >= t1:
                    outcome, exitp, resday = 'target', t1, day
                    break
            if outcome is None:
                last = [x for x in alldays if x >= fill]
                b = bar(sym, last[-1]) if last else None
                outcome, exitp, resday = 'open', (b[4] if b else e), (last[-1] if last else None)
            closes = []
            for d in dates:
                b = bar(sym, sday(d))
                closes.append([d, round(b[4], 4) if b else None])
            rows.append({
                'sym': sym,
                'name': names.get(sym) or names.get(sym + '.CA') or '',
                'entry': e, 't1': t1, 'stop': st,
                'fill': fill, 'outcome': outcome, 'exit': exitp, 'resday': resday,
                'pct': round((exitp / e - 1) * 100, 2) if e else None,
                'closes': closes,
            })
        rows.sort(key=lambda r: -(r['pct'] if r['pct'] is not None else -999))
        sessions.append({'date': sd, 'ideas': len(ideas), 'filled': len(rows), 'rows': rows})

    sessions.sort(key=lambda s: s['date'], reverse=True)
    out = {'v': 1, 'generated': datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).strftime('%Y-%m-%d %H:%M'),
           'sessions': sessions}
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('past-plans: %d sessions, %d filled rows, %d bytes' % (
        len(sessions), sum(s['filled'] for s in sessions), os.path.getsize(a.out)))
    for s in sessions:
        print('  %s ideas=%d filled=%d%s' % (s['date'], s['ideas'], s['filled'], ' MISSING' if s.get('missing') else ''))


if __name__ == '__main__':
    main()
