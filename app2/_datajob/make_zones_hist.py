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
KEEP = 100         # sessions kept in the state file
STRIP = 60         # sessions published per stock
NEED = 30          # lookback for the floor
SWING_N = 2        # candles on each side that make a swing high/low
LEVEL_WINDOW = 30  # sessions the ladder is built from (the same 30 the strip publishes)
TOUCH_PCT = 0.3    # how close a high/low must come to a level to count as a touch (%)
MAX_LEVELS = 5     # levels published per side

LADDER_RULE = {
    'window_sessions': LEVEL_WINDOW,
    'swing_high': 'a high higher than the %d candles on each side of it' % SWING_N,
    'swing_low': 'a low lower than the %d candles on each side of it' % SWING_N,
    'touch': ('a session whose high comes within %s%% of a resistance, or whose low comes within %s%% of a support'
              % (TOUCH_PCT, TOUCH_PCT)),
    'reversal': 'that same session closes back on the near side (below a resistance, above a support)',
    'touches': 'how many sessions in the window touched the level and reversed',
    'order': 'resistances are swing highs ranked from the nearest above the close upward; supports are swing lows ranked from the nearest below the close downward',
    'zone_edges': 'the zone floor and top are ranked inside the same ladder and flagged kind=zone_floor / zone_top',
    'cap': ('up to %d rows each side, fewer when the window has fewer; the zone floor and top always hold a slot on the side they fall on '
            'and the remaining slots go to the nearest swings; nothing is invented to fill the list' % MAX_LEVELS),
    'note': 'a swing needs %d candles after it, so the newest detectable swing is %d sessions back' % (SWING_N, SWING_N),
}

RULE = {
    'swing_high': 'a high higher than the %d candles on each side of it' % SWING_N,
    'swing_low': 'a low lower than the %d candles on each side of it' % SWING_N,
    'window_sessions': LEVEL_WINDOW,
    'resistance': 'the nearest swing high strictly above the current close',
    'support': 'the nearest swing low strictly below the current close',
    'note': ('a swing needs %d candles after it, so the newest detectable swing is %d sessions back; '
             'when nothing qualifies inside the window the field is null and no wider window is used'
             % (SWING_N, SWING_N)),
}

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

def count_touches(days, ser, level, side):
    """sessions in the window that touched the level and closed back on the near side"""
    n = 0
    for d in days[-LEVEL_WINDOW:]:
        h, l, c = ser[d][0], ser[d][1], ser[d][2]
        if side == 'up':
            if h >= level * (1 - TOUCH_PCT / 100.0) and c < level:
                n += 1
        else:
            if l <= level * (1 + TOUCH_PCT / 100.0) and c > level:
                n += 1
    return n

def ladder_for(days, ser, close, zone):
    """ranked resistances above the close and supports below it, with the zone edges placed inside the ladder"""
    win = days[-LEVEL_WINDOW:]
    last = len(days) - 1
    cand = []
    for i, day in enumerate(win):
        gi = last - (len(win) - 1) + i
        if gi - SWING_N < 0 or gi + SWING_N > last:
            continue
        h, l = ser[day][0], ser[day][1]
        if all(h > ser[days[k]][0] for k in range(gi - SWING_N, gi + SWING_N + 1) if k != gi):
            cand.append((h, 'swing_high', day, last - gi))
        if all(l < ser[days[k]][1] for k in range(gi - SWING_N, gi + SWING_N + 1) if k != gi):
            cand.append((l, 'swing_low', day, last - gi))
    edges = []
    if isinstance(zone, list) and len(zone) >= 2:
        edges = [(float(zone[0]), 'zone_floor', None, None), (float(zone[1]), 'zone_top', None, None)]

    def build(side):
        out = []
        # zone edges first, so a swing that sits on one is the one dropped and the edge stays flagged
        for price, kind, day, back in edges:
            if side == 'up' and not price > close: continue
            if side == 'down' and not price < close: continue
            out.append({'price': price, 'kind': kind, 'date': None, 'sessions_back': None})
        want = 'swing_high' if side == 'up' else 'swing_low'
        for price, kind, day, back in cand:
            if kind != want: continue
            if side == 'up' and not price > close: continue
            if side == 'down' and not price < close: continue
            if any(abs(price - o['price']) <= price * 0.003 for o in out): continue
            out.append({'price': price, 'kind': kind, 'date': day, 'sessions_back': back})
        seen, keep = [], []
        for o in sorted(out, key=lambda x: x['price'], reverse=(side == 'down')):
            if any(abs(o['price'] - k) <= o['price'] * 0.003 for k in seen): continue
            seen.append(o['price']); keep.append(o)
        # the zone edges always hold their slot; the remaining slots go to the nearest swings
        edge_rows = [o for o in keep if o['kind'].startswith('zone_')]
        swing_rows = [o for o in keep if not o['kind'].startswith('zone_')]
        room = max(0, MAX_LEVELS - len(edge_rows))
        keep = sorted(edge_rows + swing_rows[:room], key=lambda x: x['price'], reverse=(side == 'down'))
        for i, o in enumerate(keep, 1):
            o['rank'] = i
            o['pct'] = round((o['price'] / close - 1) * 100.0, 2) if side == 'up' else round((1 - o['price'] / close) * 100.0, 2)
            o['touches'] = count_touches(days, ser, o['price'], side)
            o['price'] = round(o['price'], 4)
        return keep

    return {'resistances': build('up'), 'supports': build('down'), 'window_sessions': len(win)}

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
    try:  # imported daily history for symbols the app has no bars for (ext_hist.json)
        import ext_hist as _eh
        _ext = _eh.load()
        try:
            _sess0 = str((json.load(open(a.snap, encoding='utf8')) or {}).get('SNIPER_LAST_DATE') or '')
        except Exception:
            _sess0 = ''
        for _s in _ext:
            # only rows up to the session the app is on: a later candle belongs to a session
            # the exchange has not published yet and must not be read as history
            _r = [x for x in _eh.rows(_s) if not _sess0 or x['d'] <= _sess0]
            if len(_r) < NEED:
                continue
            for _x in _r:
                state.setdefault(_s, {})[_x['d']] = [_x['h'], _x['l'], _x['c']]
            for _d in [d for d in list(state.get(_s) or {}) if _sess0 and d > _sess0]:
                del state[_s][_d]
    except Exception as _e:
        _ext = {}
        print('ext history skipped:', _e)
    json.dump(state, open(a.state, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))

    stocks, nohist = [], []
    for sym in sorted(set(zz) | set(_ext)):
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
        close = ser[days[-1]][2] if days else None
        rec = {'symbol': sym, 'name_ar': (px.get(sym) or {}).get('nameA') or '',
               'sessions': rows,
               'ladder': ladder_for(days, ser, close, zz.get(sym)) if close else None}
        if len(days) < 45:
            rec['sessions_available'] = len(days)
            rec['sessions_note'] = 'stored %d sessions only, not 45' % len(days)
        if rows and rows[0]['lookback_sessions'] < NEED:
            rec['lookback_note'] = ('first row has only %d sessions behind it, so its zone is not a full 30-session lookback'
                                    % rows[0]['lookback_sessions'])
        stocks.append(rec)

    doc = {'session': today, 'rule': RULE, 'ladder_rule': LADDER_RULE, 'stocks': stocks}
    json.dump(doc, open(a.out, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    n_rows = sum(len(s['sessions']) for s in stocks)
    nulls = sum(1 for s in stocks for r in s['sessions'] if r['zone'] is None)
    no_res = sum(1 for s in stocks if not (s.get('ladder') or {}).get('resistances'))
    no_sup = sum(1 for s in stocks if not (s.get('ladder') or {}).get('supports'))
    print('zones-hist: session %s, %d stocks, %d rows, %d rows without a zone, %d symbols without history, %d bytes'
          % (today, len(stocks), n_rows, nulls, len(nohist), os.path.getsize(a.out)))
    n_res = sum(len((s.get('ladder') or {}).get('resistances') or []) for s in stocks)
    n_sup = sum(len((s.get('ladder') or {}).get('supports') or []) for s in stocks)
    print('ladder: %d resistance rows, %d support rows, %d stocks with no resistance in the window, %d with no support (window %d)'
          % (n_res, n_sup, no_res, no_sup, LEVEL_WINDOW))
    if nohist:
        print('no history for:', nohist[:20])

if __name__ == '__main__':
    main()
