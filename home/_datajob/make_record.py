#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""السجل العلني: كل فرصة نزلت على التطبيق ونتيجتها، محسوبة من نفس أرقام اللقطة.

القاعدة (زي ledger_replay/trades.py): الفرصة تتكتب مرة واحدة بأرقامها المجمدة وقت
نزولها (دخول/وقف/هدف). بعدها:
  - لو السعر ما لمسش الدخول أبداً → «مرفوضة» (محدش دخل).
  - لو لمس الدخول: أول حاجة تحصل بين الوقف والهدف هي النتيجة. لو الاتنين في نفس
    الجلسة → تتحسب خسارة (الأسوأ).
  - لو لسه محصلش حاجة → «مفتوحة».
النسبة من الدخول للخروج، من غير عمولات.

usage: make_record.py <repo> [out.json]
"""
import json, os, subprocess, sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else os.path.join(repo, 'record.json')
NAMES = {}
try:
    NAMES = json.load(open(os.path.join(repo, 'names.json'), encoding='utf-8'))
except Exception:
    pass


def sh(args):
    return subprocess.run(args, cwd=repo, capture_output=True, text=True).stdout


def bars(sym):
    p = os.path.join(repo, 'hist', sym + '.json')
    if not os.path.exists(p):
        return []
    try:
        f = json.load(open(p, encoding='utf-8'))
    except Exception:
        return []
    out = []
    for s in (f.get('sessions') or []):
        try:
            out.append((s['date'], float(s['high']), float(s['low']), float(s['close'])))
        except Exception:
            pass
    return out


commits = [c for c in sh(['git', 'log', '--format=%h', '--', 'snap.json']).split() if c]
commits.reverse()
sessions = {}
for c in commits:
    raw = sh(['git', 'show', '%s:snap.json' % c])
    if not raw.strip():
        continue
    try:
        d = json.loads(raw)
    except Exception:
        continue
    date = d.get('SNIPER_LAST_DATE') or ''
    if date:
        sessions[date] = d

import importlib.util
spec = importlib.util.spec_from_file_location('trades', os.path.join(repo, '_datajob', 'trades.py'))
trades = importlib.util.module_from_spec(spec); spec.loader.exec_module(trades)

ledger = {}
buckets = {}
issued = {}
for date in sorted(sessions):
    d = sessions[date]
    plans = {}
    for p in (d.get('SNIPER_PICKS') or []):
        if isinstance(p, dict) and p.get('sym') and None not in (p.get('entry'), p.get('stop'), p.get('t1')):
            plans[p['sym']] = {'spec': [p['entry'], p['stop'], p['t1'], p.get('t2')]}
            buckets[p['sym']] = 'spec'
    for p in (d.get('SNIPER_INV') or []):
        if isinstance(p, dict) and p.get('sym') and None not in (p.get('entry'), p.get('stop'), p.get('t1')):
            plans.setdefault(p['sym'], {})['inv'] = [p['entry'], p['stop'], p['t1'], p.get('t2')]
            buckets[p['sym']] = 'inv'
    before = set((ledger.get('a') or {}))
    ledger = trades.update(ledger, plans, d.get('EGX_SNAPSHOT_PRICES') or {}, date, buckets)
    for sym in set((ledger.get('a') or {})) - before:
        issued.setdefault((sym, (ledger['a'][sym]).get('d')), (ledger['a'][sym]).get('b'))

closed = dict(ledger.get('o') or {})
running = dict(ledger.get('a') or {})
rows = []
def _fill_ok(sym, d0, d1):
    """هل السعر لمس مستوى الدخول بين تاريخ الإصدار وتاريخ الإغلاق؟"""
    for b in bars(sym):
        if b[0] <= d0:
            continue
        if d1 and b[0] > d1:
            break
        if b[2] <= entry_px:
            return True
    return False

for sym, r in sorted(closed.items(), key=lambda kv: (kv[1].get('cd') or '', kv[0]), reverse=True):
    entry_px, stop, t1 = float(r['e']), float(r['s']), float(r['t1'])
    st = r.get('st')
    filled = _fill_ok(sym, r.get('d') or '', r.get('cd') or '')
    status = 'win' if st == 'tgt' else 'loss'
    if not filled:
        status = 'rejected'
    exit_px = t1 if st == 'tgt' else stop
    pct = round((exit_px / entry_px - 1) * 100, 2) if status in ('win', 'loss') else None
    rows.append({'sym': sym, 'name': NAMES.get(sym, ''), 'date': r.get('d') or '', 'end': r.get('cd') or '',
                 'entry': entry_px, 'stop': stop, 't1': t1, 'status': status, 'exit': exit_px if status != 'rejected' else None, 'pct': pct})
for sym, r in sorted(running.items(), key=lambda kv: (kv[1].get('d') or '', kv[0]), reverse=True):
    rows.append({'sym': sym, 'name': NAMES.get(sym, ''), 'date': r.get('d') or '', 'end': None,
                 'entry': float(r['e']), 'stop': float(r['s']), 't1': float(r['t1']), 'status': 'open', 'exit': None, 'pct': None})

closed = [r for r in rows if r['status'] in ('win', 'loss')]
wins = [r for r in closed if r['status'] == 'win']
losses = [r for r in closed if r['status'] == 'loss']
net = round(sum(r['pct'] for r in closed), 2) if closed else None
dates = sorted({r['date'] for r in rows})
# تاريخ إعادة بناء المحرك (كوميتات ٢٤ ديسمبر): كل حاجة قبله «قبل التصحيح»
CORRECTED = '2026-12-24'
res = {
    'v': 1,
    'corrected': CORRECTED,
    'asof': max([r['end'] for r in rows if r['end']] or dates or ['']),
    'from': dates[0] if dates else '',
    'to': dates[-1] if dates else '',
    'sessions': len(dates),
    'summary': {
        'n': len(closed), 'wins': len(wins), 'losses': len(losses),
        'net': net, 'rejected': sum(1 for r in rows if r['status'] == 'rejected'),
        'open': sum(1 for r in rows if r['status'] == 'open'),
    },
    'rows': rows,
}
json.dump(res, open(out_json, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(json.dumps(res['summary'], ensure_ascii=False), 'from', res['from'], 'to', res['to'], 'asof', res['asof'], 'sessions', res['sessions'], 'rows', len(rows))
