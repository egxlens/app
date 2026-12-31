#!/usr/bin/env python3
"""hits_log.py: keeps hits.json, the list of past ideas that reached their first target (same rule as the app's judge()).
Reads the snap (PREV_IDEAS vs the latest official bars), merges into the existing hits.json (never removes an entry).
Usage: hits_log.py SNAP [OUT]   |   hits_log.py --backfill  (walks git history of snap.json)"""
import json, sys, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
def judge_hit(p, snap):
    b = (snap.get('EGX_SNAPSHOT_PRICES') or {}).get(p['sym'])
    last = snap.get('SNIPER_LAST_DATE') or ''
    pv = (snap.get('PREV_IDEAS') or {}).get('date') or ''
    if not b or not pv or not last > pv or not (b.get('trades') or 0) > 0: return None
    try:
        hi, lo, op, cl = b['high'], b['low'], b['openPrice'], b['closePrice']
    except KeyError: return None
    e = 0.0051
    if not (lo <= hi + e and all(lo - e <= v <= hi + e for v in (op, cl))): return None
    if lo > p['entry']: return None
    hitT, hitS = hi >= p['t1'], lo <= p['stop']
    if hitS: return None
    if hitT and op <= p['entry']:
        return {'sym': p['sym'], 'name': p.get('name', ''), 'ideaDate': pv, 'hitDate': last, 'entry': p['entry'], 't1': p['t1'], 'high': hi, 'kind': 't1'}
    # v4.6.25 (Ahmed): a move of +4% or more from the entry price also counts as achieved,
    # even if the first target was not reached. Entry zone must have been touched.
    if hi >= p['entry'] * 1.04:
        return {'sym': p['sym'], 'name': p.get('name', ''), 'ideaDate': pv, 'hitDate': last, 'entry': p['entry'], 't1': p['t1'], 'high': hi, 'kind': 'p4'}
    return None
def merge(hits, snap):
    keys = {(h['sym'], h['ideaDate']) for h in hits}
    for p in (snap.get('PREV_IDEAS') or {}).get('picks') or []:
        h = judge_hit(p, snap)
        if h and (h['sym'], h['ideaDate']) not in keys: hits.append(h); keys.add((h['sym'], h['ideaDate']))
    return hits
def save(hits, out):
    hits.sort(key=lambda h: (h['hitDate'], h['sym']), reverse=True)
    json.dump({'v': 1, 'hits': hits}, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
if __name__ == '__main__':
    try:
        out = os.path.join(ROOT, 'hits.json')
        hits = json.load(open(out))['hits'] if os.path.exists(out) else []
        if sys.argv[1] == '--backfill':
            revs = subprocess.run(['git', 'log', '--reverse', '--format=%H', '--', 'snap.json'], cwd=ROOT, capture_output=True, text=True).stdout.split()
            for r in revs:
                try: merge(hits, json.loads(subprocess.run(['git', 'show', r + ':snap.json'], cwd=ROOT, capture_output=True, text=True, check=True).stdout))
                except Exception as e: print('skip', r[:7], e)
        else:
            if len(sys.argv) > 2: out = sys.argv[2]
            merge(hits, json.load(open(sys.argv[1])))
        save(hits, out); print('hits_log:', len(hits), 'entries')
    except BaseException as e: print('hits_log skipped:', repr(e)[:200])
    sys.exit(0)
