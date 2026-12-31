#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""livlog publish — writes livlog.json for the session at 09:40.

Definition (fixed by Ahmed, 2026-12-09):
  reference = previous session close
  cap       = reference x 1.005
  entry     = the cap itself when the session's low <= cap (worst allowed price)
  cancelled = when the session's low > cap (nobody could enter at the cap)

Usage:
  python3 livlog_publish.py                 # dry run, prints the file it would write
  python3 livlog_publish.py --write         # writes livlog.json in the repo root
  python3 livlog_publish.py --signals F     # engine output (default engine_today.json)
  python3 livlog_publish.py --no-signal "reason"   # write the no-signal record
"""
import argparse, io, json, os, sys, datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, 'livlog.json')
DEFAULT_SIGNALS = '/downloads/engine/repro/engine_today.json'


def cairo_now():
    return datetime.datetime.utcnow() + datetime.timedelta(hours=2)


def load_prev(out_path):
    try:
        return json.load(io.open(out_path, encoding='utf-8'))
    except Exception:
        return {'v': 1, 'start': '', 'items': [], 'no_signal': []}


def build(signals_path, session_date, at):
    sig = json.load(io.open(signals_path, encoding='utf-8'))
    session = sig.get('session') or session_date
    items = []
    for s in sig.get('signals', []):
        ref = round(float(s['entry']), 4)          # entry was the signal session's close
        items.append({
            'd': session_date,
            'at': at,
            'sym': s['sym'],
            'ref': ref,
            'cap': round(ref * 1.005, 4),
            'status': 'open',
        })
    return session, items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--signals', default=DEFAULT_SIGNALS)
    ap.add_argument('--date', default=None, help='session date the signals are published for (YYYY-MM-DD)')
    ap.add_argument('--at', default='09:40')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--no-signal', action='store_true', help='write the no-signal record for today')
    ap.add_argument('--mode-closed', action='store_true', help='the mode itself is shut today')
    a = ap.parse_args()

    prev = load_prev(OUT)
    date = a.date or cairo_now().strftime('%Y-%m-%d')

    if a.no_signal:
        reason = 'مفيش سهم مستوفي شروط الدخول'
        if a.mode_closed:
            reason += '، ووضع الارتداد مقفول النهاردة'
        rec = {'d': date, 'at': a.at, 'reason': reason}
        prev['no_signal'] = [r for r in prev.get('no_signal', []) if r.get('d') != date] + [rec]
        prev['items'] = [i for i in prev.get('items', []) if i.get('d') != date]
        print('no-signal record for', date, '->', reason)
    else:
        session, items = build(a.signals, date, a.at)
        if not items:
            sys.exit('FAIL: engine output has no signals and no --no-signal reason was given')
        prev['items'] = [i for i in prev.get('items', []) if i.get('d') != date] + items
        prev['no_signal'] = [r for r in prev.get('no_signal', []) if r.get('d') != date]
        print('publishing %d signals for %s (engine session %s)' % (len(items), date, session))
        for i in items:
            print('  %-6s ref %-10s cap %s' % (i['sym'], i['ref'], i['cap']))

    if not prev.get('start'):
        prev['start'] = date
    prev['v'] = 1
    prev['items'].sort(key=lambda x: (x['d'], x['sym']))
    body = json.dumps(prev, ensure_ascii=False, separators=(',', ':'))
    if a.write:
        io.open(OUT, 'w', encoding='utf-8').write(body)
        print('wrote', OUT, len(body), 'bytes')
    else:
        print('DRY RUN (no write):', body[:400])


if __name__ == '__main__':
    main()
