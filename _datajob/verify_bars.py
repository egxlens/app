#!/usr/bin/env python3
"""Guard the daily bars file the app charts read.

Checks
  1. bars.json carries a bar dated the last session (snap.json SNIPER_LAST_DATE).
  2. Almost every symbol has that last-session bar.
  3. The symbol count did not drop sharply against the previous successful run.

Every run appends one line to _datajob/bars_log.json so a repeat failure can be
diagnosed instead of guessed at.

usage: verify_bars.py [bars.json] [snap.json]
exit 0 = healthy, 1 = problem (reason printed and logged)
"""
import json, os, sys, datetime

here = os.path.dirname(os.path.abspath(__file__))
bars_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '..', 'bars.json')
snap_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, '..', 'snap.json')
log_path = os.path.join(here, 'bars_log.json')

reason = None
session = None
syms = 0
with_last = 0

try:
    bars = json.load(open(bars_path, encoding='utf-8'))
    snap = json.load(open(snap_path, encoding='utf-8'))
    session = str(snap.get('SNIPER_LAST_DATE') or '')
    want = int(session.replace('-', '')) if session else 0
    data = bars.get('bars') or {}
    syms = len(data)
    for rows in data.values():
        if rows and int(rows[-1][0]) == want:
            with_last += 1
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    traded = sum(1 for v in px.values() if str(v.get('lastTradeDate') or '')[:10] == session)
    if not want:
        reason = 'snap.json has no SNIPER_LAST_DATE'
    elif bars.get('date') != session:
        reason = 'bars.json date %s != session %s' % (bars.get('date'), session)
    elif syms < 50:
        reason = 'only %d symbols in bars.json' % syms
    elif traded and with_last < traded * 0.95:
        reason = 'only %d symbols carry the %s bar but %d traded' % (with_last, session, traded)
except Exception as e:
    reason = 'cannot read bars: %s' % e

prev_syms = None
try:
    log = json.load(open(log_path, encoding='utf-8'))
except Exception:
    log = []
for row in reversed(log):
    if row.get('ok'):
        prev_syms = row.get('symbols')
        break
if reason is None and prev_syms and syms < prev_syms * 0.8:
    reason = 'symbol count dropped from %d to %d' % (prev_syms, syms)

log.append({'at': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'),
            'session': session, 'symbols': syms, 'with_last': with_last,
            'ok': reason is None, 'reason': reason})
json.dump(log[-200:], open(log_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print(json.dumps({'ok': reason is None, 'session': session, 'symbols': syms,
                  'with_last': with_last, 'reason': reason}))
sys.exit(0 if reason is None else 1)
