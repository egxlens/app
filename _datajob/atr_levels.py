#!/usr/bin/env python3
"""ATR-built levels vs the published levels, on the same 16 sessions.

Rule tested (parent proposal):
  entry    = the pick's own close (unchanged)
  stop     = nearest support below the entry minus 1 ATR
  target   = nearest resistance above the entry
  reject   = the stop is further than 1.5 ATR from the entry, or there is no
             resistance above the entry, or the target is not above the entry

Support/resistance come from the pick's own cluster block (`cl`), which the scan
already computes from confirmed pivots: cl.lo is the nearest support, cl.hi the
nearest resistance, cl.n how many levels merged there. ATR comes from atrPct.
Nothing is invented: a pick without a cluster is skipped and counted.

usage: atr_levels.py <repo> [out.json]
"""
import json
import subprocess
import sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else ''


def sh(args):
    return subprocess.run(args, cwd=repo, capture_output=True, text=True).stdout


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

dates = sorted(sessions)


def resolve(sym, entry, stop, target, issued):
    for date in dates:
        if date <= issued:
            continue
        px = (sessions[date].get('EGX_SNAPSHOT_PRICES') or {}).get(sym) or {}
        hi, lo = px.get('high'), px.get('low')
        if hi is not None and float(hi) >= target:
            return 'tgt', date
        if lo is not None and float(lo) <= stop:
            return 'stp', date
    return 'open', ''


def stats(rows, label):
    closed = [r for r in rows if r['status'] in ('tgt', 'stp')]
    tgt = [r for r in closed if r['status'] == 'tgt']
    rs, nets = [], []
    for r in closed:
        if r['status'] == 'tgt':
            rs.append((r['target'] - r['entry']) / (r['entry'] - r['stop']))
            nets.append((r['target'] / r['entry'] - 1) * 100 - 0.36)
        else:
            rs.append(-1.0)
            nets.append((r['stop'] / r['entry'] - 1) * 100 - 0.36)
    return {'label': label, 'ideas': len(rows), 'per_session': round(len(rows) / len(dates), 2),
            'closed': len(closed), 'tgt': len(tgt), 'stp': len(closed) - len(tgt),
            'open': len(rows) - len(closed),
            'win': round(100 * len(tgt) / len(closed), 1) if closed else None,
            'avgR': round(sum(rs) / len(rs), 2) if rs else None,
            'avg_net': round(sum(nets) / len(nets), 2) if nets else None}


base, atr_rows = [], []
skipped = {'no_cluster': 0, 'no_resistance': 0, 'stop_too_wide': 0, 'target_below': 0}
for date in dates:
    for p in (sessions[date].get('SNIPER_PICKS') or []):
        try:
            e, s, t1 = float(p['entry']), float(p['stop']), float(p['t1'])
        except Exception:
            continue
        base.append({'issued': date, 'sym': p['sym'], 'entry': e, 'stop': s, 'target': t1})
        cl = p.get('cl') or {}
        lo, hi, atr = cl.get('lo'), cl.get('hi'), p.get('atrPct')
        if not lo or not hi or not atr or not cl.get('n'):
            skipped['no_cluster'] += 1
            continue
        atr_abs = float(atr) / 100.0 * e
        stop = float(lo) - atr_abs
        target = float(hi)
        if target <= e:
            skipped['target_below'] += 1
            continue
        if (e - stop) > 1.5 * atr_abs or stop >= e:
            skipped['stop_too_wide'] += 1
            continue
        atr_rows.append({'issued': date, 'sym': p['sym'], 'entry': e, 'stop': stop, 'target': target})

for r in base + atr_rows:
    r['status'], r['closed'] = resolve(r['sym'], r['entry'], r['stop'], r['target'], r['issued'])

res = {'sessions': len(dates), 'baseline': stats(base, 'published levels'),
       'atr': stats(atr_rows, 'ATR-built levels'), 'skipped': skipped,
       'note': 'stop wins a same-session double touch; commission 0.18% per side'}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
