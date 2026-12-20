#!/usr/bin/env python3
"""Replay the trade ledger over the published snapshots with ONE source of levels.

For every session in the snap.json history, the plans are built from that session's own
SNIPER_PICKS (the cards) instead of plan_capture's separate map, then trades.update steps
the ledger with the session's prices. That is exactly what make_snap.py now does, so this
is the number the app's own ledger will produce from today on.

usage: ledger_replay.py <repo> [out.json]
"""
import json
import subprocess
import sys

repo = sys.argv[1]
out_json = sys.argv[2] if len(sys.argv) > 2 else ''
sys.path.insert(0, repo + '/_datajob')
import trades  # noqa: E402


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

ledger = {}
buckets = {}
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
    ledger = trades.update(ledger, plans, d.get('EGX_SNAPSHOT_PRICES') or {}, date, buckets)

closed = ledger.get('o') or {}
running = ledger.get('a') or {}
tgt = [s for s, r in closed.items() if r.get('st') == 'tgt']
stp = [s for s, r in closed.items() if r.get('st') == 'stp']
rets = []
rs = []
for s, r in closed.items():
    e, st, t1 = float(r['e']), float(r['s']), float(r['t1'])
    if r['st'] == 'tgt':
        rets.append((t1 / e - 1) * 100)
        rs.append((t1 - e) / (e - st) if e > st else 0)
    else:
        rets.append((st / e - 1) * 100)
        rs.append(-1.0)
res = {
    'sessions': len(sessions),
    'closed': len(closed), 'tgt': len(tgt), 'stp': len(stp), 'open': len(running),
    'win': round(100 * len(tgt) / len(closed), 1) if closed else None,
    'avgR': round(sum(rs) / len(rs), 2) if rs else None,
    'avg_ret': round(sum(rets) / len(rets), 2) if rets else None,
    'avg_net': round(sum(rets) / len(rets) - 0.36, 2) if rets else None,
}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
