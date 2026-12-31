#!/usr/bin/env python3
"""Verify the followed channels' recommendations against the app's own measures.

The channel watcher writes the posts it reads, verbatim, to tips_raw.json:

  {"v":1,"tips":[{"id":"<channel>-<message id>","src":"@EGYPTIANBORSA","src_name":"...",
                  "at":"2026-12-13T11:42+02:00","url":"https://t.me/...",
                  "sym":"MCQE","name":"مصر للأسمنت - قنا",
                  "raw":"<the post's own wording>",
                  "levels":{"acc":[166,172.5],"entry":169.25,"stop":163.9,"targets":[183.4,205]},
                  "cond":"<any condition the post attaches>"}]}

This script never edits the raw text or the levels: it adds our verdict and the
outcome, and writes tips.json for the site.

usage: tips_verify.py [tips_raw.json] [tips.json]
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))


def load(name, default=None):
    try:
        return json.load(open(os.path.join(ROOT, name), encoding='utf-8'))
    except Exception:
        return default


def measures(sym, bars, snap):
    b = (bars or {}).get(sym) or []
    if len(b) < 200:
        return None
    cl = [x[4] for x in b]
    hi = [x[2] for x in b]
    vol = [x[5] for x in b]
    ma50 = sum(cl[-50:]) / 50.0
    ma200 = sum(cl[-200:]) / 200.0
    hi52 = max(hi[-250:]) if len(hi) >= 250 else max(hi)
    px = cl[-1]
    tv = sum(cl[i] * vol[i] for i in range(len(cl) - 20, len(cl))) / 20.0
    brk = False
    for i in range(len(b) - 5, len(b)):
        win = [x[2] for x in b[max(0, i - 20):i]]
        if win and cl[i] > max(win):
            brk = True
    return {'px': px, 'ma50': ma50, 'ma200': ma200, 'hi52': hi52, 'tv': tv, 'breakout': brk}


def verdict(tip, m):
    """One pass/fail and one reason, from the app's own measures."""
    if not m:
        return {'pass': False, 'reason': 'تاريخ السهم قليل، مش كفاية للحكم'}
    lv = tip.get('levels') or {}
    px = m['px']
    if px < m['ma50'] and px < m['ma200']:
        return {'pass': False, 'reason': 'تحت متوسط ٥٠ ومتوسط ٢٠٠'}
    if not m['breakout']:
        return {'pass': False, 'reason': 'مفيش اختراق في آخر ٥ جلسات'}
    if lv.get('stop') and lv['stop'] >= px:
        return {'pass': False, 'reason': 'الوقف فوق السعر الحالي'}
    if lv.get('acc') and len(lv['acc']) == 2 and not (lv['acc'][0] <= px <= lv['acc'][1] * 1.08):
        return {'pass': False, 'reason': 'السعر برة منطقة الدخول'}
    if m['hi52'] and px < m['hi52'] * 0.6:
        return {'pass': False, 'reason': 'بعيد عن قمته السنوية بأكثر من ٤٠٪'}
    if m['tv'] < 5e6:
        return {'pass': False, 'reason': 'سيولة ضعيفة'}
    return {'pass': True, 'reason': 'داخل المنطقة وفوق المتوسطين وفيه اختراق'}


def outcome(tip, bars):
    """Close-based: a stop is hit when a session closes below it, a target when it closes at or above."""
    lv = tip.get('levels') or {}
    b = (bars or {}).get(tip.get('sym')) or []
    at = str(tip.get('at') or '')[:10].replace('-', '')
    if not b or not at or not lv.get('stop'):
        return {'status': 'open', 'close': None}
    after = [x for x in b if int(x[0]) > int(at)]
    if not after:
        return {'status': 'open', 'close': None}
    t1 = (lv.get('targets') or [None])[0]
    for x in after:
        c = x[4]
        if t1 and c >= t1:
            return {'status': 'target', 'close': c, 'date': str(x[0])}
        if c < lv['stop']:
            return {'status': 'stop', 'close': c, 'date': str(x[0])}
    return {'status': 'open', 'close': after[-1][4], 'date': str(after[-1][0])}


def main():
    raw_path = sys.argv[1] if len(sys.argv) > 1 else 'tips_raw.json'
    out_path = sys.argv[2] if len(sys.argv) > 2 else 'tips.json'
    raw = load(raw_path, {'tips': []})
    bars = (load('bars.json', {}) or {}).get('bars') or {}
    snap = load('snap.json', {}) or {}
    out = []
    for t in raw.get('tips') or []:
        m = measures(str(t.get('sym') or '').upper(), bars, snap)
        row = dict(t)
        row['verdict'] = verdict(t, m)
        row['outcome'] = outcome(t, bars)
        if m:
            row['meas'] = {'px': round(m['px'], 3), 'ma50': round(m['ma50'], 2),
                           'ma200': round(m['ma200'], 2), 'hi52': round(m['hi52'], 2),
                           'tv': round(m['tv'])}
        out.append(row)
    out.sort(key=lambda r: str(r.get('at') or ''), reverse=True)
    doc = {'v': 1, 'updated': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M+02:00'), 'tips': out}
    json.dump(doc, open(os.path.join(ROOT, out_path), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    ok = sum(1 for r in out if r['verdict']['pass'])
    print('tips %d (pass %d, fail %d) -> %s' % (len(out), ok, len(out) - ok, out_path))


if __name__ == '__main__':
    main()
