#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""zones-hist.json: the last 10 sessions of every stock that has a zone, each with that session's zone.

Rule (identical to the pipeline's entry zone):
  floor = min low of the 30 sessions up to and including that session
  top   = min(avg close of the 20 sessions up to and including that session, floor * 1.03)
  valid only when floor > 0 and top >= floor * 1.005   (min width 0.5%)
No look-ahead: a session's zone is computed from bars up to and including that session only.

State: _datajob/zones_hist_state.json holds a rolling 60 sessions per symbol
[date, high, low, close] so each run only appends the current session.
`--seed` rebuilds that state from bars.json plus the per-session snap.json commits.

usage: make_zones_hist.py [--snap PATH] [--out PATH] [--state PATH] [--seed]
"""
import json, os, subprocess, sys, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KEEP = 60          # sessions kept in the state file
STRIP = 10         # sessions published per stock
NEED = 30          # lookback for the floor

RULE = {
    'floor': 'min low of the 30 sessions up to and including that session',
    'top': 'min(avg close of the 20 sessions up to and including that session, floor*1.03)',
    'min_width_pct': 0.5,
}

def git(*a):
    return subprocess.run(['git', '-C', ROOT] + list(a), capture_output=True, text=True).stdout

def d8(n):
    s = str(n)
    return '%s-%s-%s' % (s[0:4], s[4:6], s[6:8])

def seed():
    """bars.json (older bars) + every snap.json commit (one session each) -> state"""
    state = {}
    bars_path = os.path.join(ROOT, 'bars.json')
    if os.path.exists(bars_path):
        b = json.load(open(bars_path, encoding='utf8')).get('bars') or {}
        for sym, rows in b.items():
            ser = {}
            for r in rows:
                if r[2] is None or r[3] is None or r[4] is None:
                    continue
                ser[d8(r[0])] = [r[2], r[3], r[4]]      # high, low, close
            state[sym] = ser
    added = 0
    seen_sessions = set()
    for sha in (git('log', '--format=%H', '--', 'snap.json').strip().split('\n')):
        sha = sha.strip()
        if not sha:
            continue
        try:
            d = json.loads(git('show', '%s:snap.json' % sha))
        except Exception:
            continue
        sess = d.get('SNIPER_LAST_DATE')
        if not sess or sess in seen_sessions:
            continue    # newest commit per session wins; older commits of the same session carry intraday values
        seen_sessions.add(sess)
        for sym, q in (d.get('EGX_SNAPSHOT_PRICES') or {}).items():
            if q.get('closePrice') is None or q.get('high') is None or q.get('low') is None:
                continue
            state.setdefault(sym, {})[sess] = [q['high'], q['low'], q['closePrice']]
            added += 1
    print('seed: %d symbols, %d session rows' % (len(state), added))
    return {s: {k: v for k, v in sorted(ser.items())[-KEEP:]} for s, ser in state.items()}

def zone_at(days, ser, i):
    if i + 1 < NEED:
        return None, i + 1
    window = days[i - NEED + 1:i + 1]
    floor = min(ser[d][1] for d in window)
    cw = days[max(0, i - 19):i + 1]
    if len(cw) < 20:
        return None, len(window)
    avg = sum(ser[d][2] for d in cw) / 20.0
    top = min(avg, floor * 1.03)
    if not (floor > 0) or not (top >= floor * 1.005):
        return None, len(window)
    return {'from': round(floor, 4), 'to': round(top, 4)}, len(window)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--snap', default=os.path.join(ROOT, 'snap.json'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'zones-hist.json'))
    ap.add_argument('--state', default=os.path.join(HERE, 'zones_hist_state.json'))
    ap.add_argument('--seed', action='store_true')
    a = ap.parse_args()

    if a.seed or not os.path.exists(a.state):
        state = seed()
    else:
        state = json.load(open(a.state, encoding='utf8'))

    snap = json.load(open(a.snap, encoding='utf8'))
    today = snap.get('SNIPER_LAST_DATE')
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    zz = (snap.get('ZONES') or {}).get('z') or {}
    if not today:
        sys.exit('snap has no SNIPER_LAST_DATE')

    # append the current session for every symbol the snapshot carries numbers for
    for sym, q in px.items():
        if q.get('closePrice') is None or q.get('high') is None or q.get('low') is None:
            continue
        state.setdefault(sym, {})[today] = [q['high'], q['low'], q['closePrice']]
    state = {s: {k: v for k, v in sorted(ser.items())[-KEEP:]} for s, ser in state.items()}
    json.dump(state, open(a.state, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

    stocks, nohist = [], []
    for sym in sorted(zz):
        ser = state.get(sym) or {}
        days = sorted(ser)
        if not days:
            nohist.append(sym)
            continue
        rows = []
        for i in range(max(0, len(days) - STRIP), len(days)):
            day = days[i]
            z, look = zone_at(days, ser, i)
            rows.append({'date': day, 'close': ser[day][2], 'high': ser[day][0],
                         'low': ser[day][1], 'zone': z, 'lookback_sessions': look})
        rec = {'symbol': sym, 'name_ar': (px.get(sym) or {}).get('nameA') or '',
               'sessions': rows}
        if len(days) < 45:
            rec['sessions_available'] = len(days)
            rec['sessions_note'] = 'stored %d sessions only, not 45' % len(days)
        if rows and rows[0]['lookback_sessions'] < NEED:
            rec['lookback_note'] = ('first row has only %d sessions behind it, so its zone is not a full 30-session lookback'
                                    % rows[0]['lookback_sessions'])
        stocks.append(rec)

    doc = {'session': today, 'rule': RULE, 'stocks': stocks}
    json.dump(doc, open(a.out, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    n_rows = sum(len(s['sessions']) for s in stocks)
    nulls = sum(1 for s in stocks for r in s['sessions'] if r['zone'] is None)
    print('zones-hist: session %s, %d stocks, %d rows, %d rows without a zone, %d symbols without history, %d bytes'
          % (today, len(stocks), n_rows, nulls, len(nohist), os.path.getsize(a.out)))
    if nohist:
        print('no history for:', nohist[:20])

if __name__ == '__main__':
    main()
