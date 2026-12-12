#!/usr/bin/env python3
"""Guard the daily bars file the app charts read.

Checks
  1. bars.json carries a bar dated the last session (snap.json SNIPER_LAST_DATE).
  2. Almost every symbol has that last-session bar.
  3. The symbol count did not drop sharply against the previous successful run.
  4. Series sanity for every symbol, before a bar may feed a chart or a level:
     a. price units. The session bar must sit in the same units as the bar before
        it: a jump past 1.5x or under 0.67x is a structural break, not a session
        move, and the bar before it must agree with snap.json's previous close.
        A date-only freshness check passes such a series, so this check exists.
     b. zero-volume carry-forward. Two or more zero-volume bars immediately before
        the session bar means the price was carried, not printed.
     c. the session bar's high and low must equal snap.json's verified high and low.
        snap.json owns the session high/low; they are never re-derived from bars.
  A symbol that fails 4 is reported as not chart-eligible, with its reasons, and
  recorded in bars_log.json. Nothing is ever rescaled, patched or deleted here: a
  suspect series is flagged, never rewritten on conjecture.

usage: verify_bars.py [bars.json] [snap.json] [--strict]
exit 0 = healthy, 1 = problem (reason printed and logged). With --strict, also 1
when any symbol is not chart-eligible.
"""
import json, os, sys, datetime

here = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith('--')]
strict = '--strict' in sys.argv
bars_path = args[0] if len(args) > 0 else os.path.join(here, '..', 'bars.json')
snap_path = args[1] if len(args) > 1 else os.path.join(here, '..', 'snap.json')
log_path = os.path.join(here, 'bars_log.json')

# a session bar may not be more than this far from the bar before it and still be
# the same price series (EGX daily limit is 10-20%, so 1.5x is far outside a move)
JUMP_HI = 1.5
JUMP_LO = 0.67
PREV_TOL = 0.01          # previous bar close vs snap.json prevClose
HL_TOL = 0.01            # session bar high/low vs snap.json high/low
ZERO_TAIL = 2            # zero-volume bars right before the session bar

reason = None
session = None
syms = 0
with_last = 0
not_ok = []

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

    # 4. per-symbol series sanity, for the symbols that carry the session bar
    if reason is None:
        for sym, rows in sorted(data.items()):
            if not rows or int(rows[-1][0]) != want:
                continue
            last = rows[-1]
            s = px.get(sym) or {}
            why = []
            prev_close = rows[-2][4] if len(rows) > 1 else None
            if prev_close:
                ratio = float(last[4]) / float(prev_close)
                if ratio > JUMP_HI or ratio < JUMP_LO:
                    why.append('units break: %s after %s (%.2fx)' % (last[4], prev_close, ratio))
            if prev_close and s.get('prevClose'):
                if abs(float(prev_close) / float(s['prevClose']) - 1) > PREV_TOL:
                    why.append('previous bar close %s != snap prevClose %s' % (prev_close, s['prevClose']))
            zero_run = 0
            for row in reversed(rows[:-1]):
                if row[5] == 0:
                    zero_run += 1
                else:
                    break
            if zero_run >= ZERO_TAIL:
                why.append('%d zero-volume bars before the session bar' % zero_run)
            if not last[5]:
                why.append('session bar has zero volume')
            if s.get('high') and s.get('low'):
                if abs(float(last[2]) / float(s['high']) - 1) > HL_TOL:
                    why.append('high %s != snap high %s' % (last[2], s['high']))
                if abs(float(last[3]) / float(s['low']) - 1) > HL_TOL:
                    why.append('low %s != snap low %s' % (last[3], s['low']))
            if why:
                not_ok.append({'sym': sym, 'why': why})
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
            'not_ok': len(not_ok), 'not_ok_syms': [x['sym'] for x in not_ok][:40],
            'ok': reason is None, 'reason': reason})
json.dump(log[-200:], open(log_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print(json.dumps({'ok': reason is None, 'session': session, 'symbols': syms,
                  'with_last': with_last, 'not_ok': len(not_ok),
                  'not_ok_syms': not_ok[:20], 'reason': reason},
                 ensure_ascii=False))
sys.exit(0 if reason is None and not (strict and not_ok) else 1)
