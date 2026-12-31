#!/usr/bin/env python3
"""Backtest the proposed target/stop rule on the real published picks.

Source: every commit that touched snap.json, oldest first. Each one carries its
session date, its SNIPER_PICKS (entry/stop/t1/t2/rr as published) and that
session's own EGX_SNAPSHOT_PRICES (high/low). An idea resolves at the first later
session whose high reaches t1 or whose low reaches the stop; when a single session
touches both, the stop wins (the conservative reading, stated in the output).

usage: ratio_study.py <repo> [out.json]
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
    if not date:
        continue
    picks = []
    for p in (d.get('SNIPER_PICKS') or []):
        if isinstance(p, dict) and p.get('sym') and p.get('entry') and p.get('stop') and p.get('t1'):
            picks.append(p)
    sessions[date] = {'picks': picks, 'prices': d.get('EGX_SNAPSHOT_PRICES') or {}}

dates = sorted(sessions)
ideas = []
for date in dates:
    for p in sessions[date]['picks']:
        e, s, t1 = float(p['entry']), float(p['stop']), float(p['t1'])
        rr = p.get('rr')
        if rr is None and e > s:
            rr = (t1 - e) / (e - s)
        ideas.append({'issued': date, 'sym': p['sym'], 'entry': e, 'stop': s, 't1': t1,
                      'rr': round(float(rr), 3) if rr is not None else None,
                      'stop_pct': round((e - s) / e * 100, 2)})

for it in ideas:
    it['status'] = 'open'
    it['closed'] = ''
    for date in dates:
        if date <= it['issued']:
            continue
        px = sessions[date]['prices'].get(it['sym']) or {}
        hi, lo = px.get('high'), px.get('low')
        hit_stop = lo is not None and float(lo) <= it['stop']
        hit_tgt = hi is not None and float(hi) >= it['t1']
        if hit_stop:                     # conservative: stop wins a same-session double touch
            it['status'] = 'stp'; it['closed'] = date; break
        if hit_tgt:
            it['status'] = 'tgt'; it['closed'] = date; break
    if it['status'] == 'open':
        last = ''
        for date in dates:
            if date <= it['issued']:
                continue
            px = sessions[date]['prices'].get(it['sym']) or {}
            if px.get('closePrice') is not None:
                last = px['closePrice']
        it['last_close'] = last


def block(sel, label):
    closed = [x for x in sel if x['status'] in ('tgt', 'stp')]
    tgt = [x for x in closed if x['status'] == 'tgt']
    stp = [x for x in closed if x['status'] == 'stp']
    rrs = []
    nets = []
    for x in closed:
        if x['status'] == 'tgt':
            r = (x['t1'] - x['entry']) / (x['entry'] - x['stop'])
            nets.append((x['t1'] / x['entry'] - 1) * 100 - 0.36)
        else:
            r = -1.0
            nets.append((x['stop'] / x['entry'] - 1) * 100 - 0.36)
        rrs.append(r)
    n_sessions = len({x['issued'] for x in sel}) or 1
    return {
        'label': label,
        'ideas': len(sel),
        'per_session': round(len(sel) / n_sessions, 2),
        'closed': len(closed),
        'tgt': len(tgt),
        'stp': len(stp),
        'open': sum(1 for x in sel if x['status'] == 'open'),
        'win': round(100 * len(tgt) / len(closed), 1) if closed else None,
        'avgR': round(sum(rrs) / len(rrs), 2) if rrs else None,
        'avg_net_pct': round(sum(nets) / len(nets), 2) if nets else None,
    }


res = {
    'sessions': dates,
    'all': block(ideas, 'all published picks'),
    'rr_ge_2_5': block([x for x in ideas if x['rr'] is not None and x['rr'] >= 2.5], 'R:R >= 2.5'),
    'rr_ge_2_0': block([x for x in ideas if x['rr'] is not None and x['rr'] >= 2.0], 'R:R >= 2.0'),
    'stop_ok_2_5': block([x for x in ideas if x['rr'] is not None and x['rr'] >= 2.5 and x['stop_pct'] <= 2.5],
                         'R:R >= 2.5 and stop <= 2.5%'),
    'note': 'stop wins when one session touches both t1 and the stop; commission 0.18% per side',
}
if out_json:
    json.dump(res, open(out_json, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
