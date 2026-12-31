#!/usr/bin/env python3
"""history/sessions/index.json + bars.json -> log/log.json (سجل القناص بالأيام).

Reads only what the site already publishes: the session archive index (the unified record of
what went out each session and how each idea ended) and bars.json for the highest price each
idea reached. Writes one block per session day, oldest first, and a total on top.
usage: make_log.py [out.json]
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, '_datajob', 'log.json')
FIRST_DAY = '2026-12-27'   # the log opens on Sunday 27 Dec
MAX_DAYS = 12


def _d2i(d):
    return int(str(d).replace('-', '')[:8])


def main():
    ix = json.load(open(os.path.join(ROOT, 'history', 'sessions', 'index.json'), encoding='utf-8'))
    bars = (json.load(open(os.path.join(ROOT, 'bars.json'), encoding='utf-8')) or {}).get('bars') or {}
    try:
        snap = json.load(open(os.path.join(ROOT, 'snap.json'), encoding='utf-8'))
    except Exception:
        snap = {}
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    cards = snap.get('CARDS') or {}
    session = str((snap.get('SNIPER_LAST_DATE') or '') or '')[:10]
    if not session:
        try:
            session = str((json.load(open(os.path.join(ROOT, 'bars.json'), encoding='utf-8')) or {}).get('date') or '')[:10]
        except Exception:
            session = ''

    def name_of(sym):
        row = px.get(sym) or {}
        n = row.get('nameA')
        if n:
            return n
        c = cards.get(sym) or {}
        return c.get('n') or c.get('name') or sym

    def seq(sym):
        return bars.get(sym) or bars.get(sym.replace('_', '').upper()) or []

    days = []
    totals = {'target': 0, 'stop': 0, 'both': 0, 'open': 0, 'nodata': 0, 'ideas': 0}
    for s in ix.get('sessions') or []:
        d = str(s.get('date') or '')[:10]
        if not d or d < FIRST_DAY or (session and d > session):
            continue
        rows = []
        for it in s.get('ideas') or []:
            sym = str(it.get('sym') or '')
            e = it.get('entry')
            st = it.get('stop')
            t1 = it.get('t1')
            t2 = it.get('t2')
            r = {'sym': sym, 'name': name_of(sym), 'entry': e, 'stop': st, 't1': t1, 't2': t2,
                 'outcome': it.get('outcome') or 'open', 'outcome_date': it.get('outcome_date'),
                 'close': it.get('close'), 'pct': it.get('pct')}
            # highest price the idea reached after it was published, and the close it carries now
            hi = None
            last = None
            last_d = None
            for b in seq(sym):
                try:
                    bd = int(b[0])
                except Exception:
                    continue
                if session and bd > _d2i(session):
                    continue
                # the close it carries now is the newest session close at or before this session
                try:
                    last = float(b[4])
                    last_d = str(bd)
                except Exception:
                    pass
                # the move belongs to the sessions after the idea was published: the session it
                # was written on never counts for its own entry, stop or target
                if bd <= _d2i(d):
                    continue
                try:
                    h = float(b[2])
                except Exception:
                    continue
                hi = h if hi is None else max(hi, h)
            if hi is not None and e:
                r['hi'] = round(hi, 4)
                r['hi_pct'] = round((hi / float(e) - 1.0) * 100.0, 2)
                r['touched'] = bool(float(e) and hi >= float(e))
            else:
                r['hi'] = None
                r['hi_pct'] = None
                r['touched'] = False
            # the three numbers the private day sheet carries: the price before that session,
            # the highest price it reached inside the session, and the move between them
            pre = None
            hi_day = None
            for b in seq(sym):
                try:
                    bd = int(b[0])
                except Exception:
                    continue
                if bd < _d2i(d):
                    try:
                        pre = float(b[4])
                    except Exception:
                        pass
                elif bd == _d2i(d):
                    try:
                        hi_day = float(b[2])
                    except Exception:
                        pass
            r['pre'] = pre
            r['hi_day'] = hi_day
            r['day_pct'] = round((hi_day / pre - 1.0) * 100.0, 2) if (pre and hi_day) else None
            r['last'] = last
            r['last_date'] = last_d[:4] + '-' + last_d[4:6] + '-' + last_d[6:8] if last_d else None
            r['last_pct'] = round((last / float(e) - 1.0) * 100.0, 2) if (last and e) else None
            rows.append(r)
            totals[r['outcome'] if r['outcome'] in totals else 'open'] = \
                totals.get(r['outcome'] if r['outcome'] in totals else 'open', 0) + 1
            totals['ideas'] += 1
        counts = dict(s.get('counts') or {})
        # one line per day: how many stocks went out, the best move any of them reached, and
        # where the day's stocks closed against their entry
        top = None
        for r in rows:
            if r.get('touched') and r.get('hi_pct') is not None:
                if top is None or r['hi_pct'] > top['hi_pct']:
                    top = {'sym': r['sym'], 'name': r['name'], 'hi_pct': r['hi_pct']}
        closes = [r['last_pct'] for r in rows if r.get('last_pct') is not None]
        agg = {'n': len(rows), 'top': top,
               'close_avg_pct': round(sum(closes) / len(closes), 2) if closes else None,
               'up': sum(1 for c in closes if c > 0), 'down': sum(1 for c in closes if c < 0),
               'flat': sum(1 for c in closes if c == 0)}
        days.append({'date': d, 'counts': counts, 'agg': agg, 'rows': rows})
    days = days[-MAX_DAYS:]

    resolved = totals['target'] + totals['stop']
    doc = {
        'v': 1,
        'session': session,
        'at': str(snap.get('SNIPER_GEN') or ''),
        'days': days,
        'totals': {'ideas': totals['ideas'], 'target': totals['target'], 'stop': totals['stop'],
                   'both': totals['both'], 'open': totals['open'],
                   'win_pct': round(100.0 * totals['target'] / resolved, 1) if resolved else None},
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(doc, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('log', OUT, os.path.getsize(OUT), 'bytes,', len(days), 'days,', totals['ideas'], 'ideas',
          'target', totals['target'], 'stop', totals['stop'], 'open', totals['open'])


if __name__ == '__main__':
    main()
