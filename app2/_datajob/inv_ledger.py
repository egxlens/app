#!/usr/bin/env python3
"""Build the investment-idea ledger from the real history of snap.json in git.

Every commit that touched snap.json carries SNIPER_LAST_DATE and the SNIPER_INV list
for that session, plus that session's own EGX_SNAPSHOT_PRICES (high/low/close). Nothing
here is estimated: a symbol's issue date and levels come from the first snapshot that
listed it, and its outcome is read off the later sessions' own highs and lows.

It also folds in the app's own pinned investment list (invest.json): those rows keep
the list's own issue date and the levels frozen with them (entry zone, targets,
invalidation) and are never recomputed.

Rows are added, never rewritten: a row already in the CSV keeps the date it was
recorded on, so the file is a daily record that only grows.

usage: inv_ledger.py <repo> <out.csv> [<out.json>]
"""
import csv
import json
import os
import subprocess
import sys
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
    TODAY = datetime.now(ZoneInfo('Africa/Cairo')).strftime('%Y-%m-%d')
except Exception:
    TODAY = datetime.utcnow().strftime('%Y-%m-%d')

repo = sys.argv[1]
out_csv = sys.argv[2]
out_json = sys.argv[3] if len(sys.argv) > 3 else ''


def sh(args):
    return subprocess.run(args, cwd=repo, capture_output=True, text=True).stdout


commits = [c for c in sh(['git', 'log', '--format=%h', '--', 'snap.json']).split() if c]
commits.reverse()  # oldest first

sessions = {}   # date -> {'inv': {sym: rec}, 'prices': {...}}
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
    inv = {}
    for it in (d.get('SNIPER_INV') or []):
        if isinstance(it, dict) and it.get('sym'):
            inv[it['sym']] = it
    prices = d.get('EGX_SNAPSHOT_PRICES') or {}
    # the newest commit for a session wins
    sessions[date] = {'inv': inv, 'prices': prices}

dates = sorted(sessions)
rows = []
seen = {}
for date in dates:
    for sym, rec in sessions[date]['inv'].items():
        if sym in seen:
            continue
        seen[sym] = True
        rows.append({'sym': sym, 'issued': date, 'entry': rec.get('entry'), 't1': rec.get('t1'),
                     'stop': rec.get('stop'), 'rr': rec.get('rr'), 'name': rec.get('name', ''),
                     'zone_lo': '', 'zone_hi': '', 't2': '', 'source': 'sniper_inv'})

# the app's own pinned investment list: frozen levels, its own issue date
invest_path = os.path.join(repo, 'invest.json')
if os.path.exists(invest_path):
    try:
        iv = json.load(open(invest_path, encoding='utf-8'))
    except Exception:
        iv = {}
    iv_date = str(iv.get('added') or iv.get('session') or '')
    seen_inv = set()
    for block in (iv.get('blocks') or []):
        for rec in (block.get('rows') or []):
            sym = str(rec.get('sym') or '').upper()
            lo, hi = rec.get('zone_lo'), rec.get('zone_hi')
            if hi in (None, '') and rec.get('zone_txt'):
                # الإضافات اليدوية بتحمل المنطقة كنص «275 – 279»
                try:
                    _z = str(rec.get('zone_txt')).replace('\u2066','').replace('\u2069','').replace(',', '.').split('–')
                    lo = float(_z[0].strip()); hi = float((_z[1] if len(_z) > 1 else _z[0]).strip())
                except Exception:
                    lo = hi = None
            t1, t2 = rec.get('t_near'), rec.get('t_far')
            stop = rec.get('invalid_under')
            if not sym or hi in (None, ''):
                continue          # no entry zone: never invent a row
            if sym in seen_inv:
                continue
            seen_inv.add(sym)
            entry = float(hi)
            rr = ''
            try:
                if stop not in (None, '') and t1 not in (None, '') and float(stop) < entry < float(t1):
                    rr = round((float(t1) - entry) / (entry - float(stop)), 2)
            except (TypeError, ValueError):
                rr = ''
            rows.append({'sym': sym, 'issued': iv_date, 'entry': entry, 't1': t1,
                         'stop': stop, 'rr': rr, 'name': rec.get('name', ''),
                         'zone_lo': lo, 'zone_hi': hi, 't2': t2, 'source': 'invest_list'})

# outcome per idea, from the sessions that came after the issue date
for r in rows:
    sym = r['sym']
    e, t1, s = r['entry'], r['t1'], r['stop']
    r['status'] = 'open'
    r['closed'] = ''
    r['close_px'] = ''
    if t1 in (None, '') and s in (None, ''):
        r['status'] = 'watch'
    # مستويات مقلوبة أو هدف تحت الدخول = صف مش صالح، يفضل مفتوح وميتقفلش غلط
    try:
        if e not in (None, 0) and t1 not in (None, '') and float(t1) <= float(e):
            r['status'] = 'open'
            r['note'] = 'target not above entry'
            continue
        if e not in (None, 0) and s not in (None, '') and float(s) >= float(e):
            r['status'] = 'open'
            r['note'] = 'stop not below entry'
            continue
    except (TypeError, ValueError):
        pass
    r['last_close'] = ''
    r['chg_pct'] = ''
    if e in (None, 0) or r['status'] == 'watch':
        continue
    for date in dates:
        if date <= r['issued']:
            continue
        px = sessions[date]['prices'].get(sym) or {}
        hi, lo = px.get('high'), px.get('low')
        if hi is not None and t1 is not None and float(hi) >= float(t1):
            r['status'] = 'tgt'
            r['closed'] = date
            r['close_px'] = float(t1)
            break
        if lo is not None and s is not None and float(lo) <= float(s):
            r['status'] = 'stp'
            r['closed'] = date
            r['close_px'] = float(s)
            break
    last = ''
    last_date = ''
    for date in dates:
        if date <= r['issued']:
            continue
        px = sessions[date]['prices'].get(sym) or {}
        if px.get('closePrice') is not None:
            last = px['closePrice']
            last_date = date
    r['last_close'] = last
    r['last_date'] = last_date
    # الصف المقفول بيتقاس بسعر الإقفال نفسه (الهدف أو الوقف)، والمفتوح بآخر إغلاق
    ref = r.get('close_px') if r['status'] in ('tgt', 'stp') else last
    if ref not in ('', None):
        r['chg_pct'] = round((float(ref) / float(e) - 1) * 100, 2)

fields = ['sym', 'name', 'source', 'issued', 'recorded', 'zone_lo', 'zone_hi', 'entry', 't1', 't2',
          'stop', 'rr', 'status', 'closed', 'close_px', 'last_close', 'last_date', 'chg_pct']

# a row already in the file keeps the day it was first recorded
prev = {}
if os.path.exists(out_csv):
    try:
        with open(out_csv, newline='', encoding='utf-8') as f:
            for old in csv.DictReader(f):
                key = (old.get('sym'), old.get('issued'), old.get('source') or 'sniper_inv')
                if old.get('recorded'):
                    prev[key] = old['recorded']
    except Exception:
        prev = {}
for r in rows:
    r['source'] = r.get('source') or 'sniper_inv'

# فكرة اتسجلت قبل كده مابتتشالش من السجل لما تخرج من القايمة الحالية
try:
    if os.path.exists(out_csv):
        have = {(r['sym'], r['issued'], r['source']) for r in rows}
        with open(out_csv, newline='', encoding='utf-8') as f:
            for old in csv.DictReader(f):
                key = (old.get('sym'), old.get('issued'), old.get('source') or 'sniper_inv')
                if key in have:
                    continue
                def _f(v):
                    try:
                        return float(v)
                    except (TypeError, ValueError):
                        return ''
                rows.append({'sym': old.get('sym'), 'name': old.get('name', ''),
                             'source': old.get('source') or 'sniper_inv', 'issued': old.get('issued'),
                             'recorded': old.get('recorded'), 'zone_lo': _f(old.get('zone_lo')),
                             'zone_hi': _f(old.get('zone_hi')), 'entry': _f(old.get('entry')),
                             't1': _f(old.get('t1')), 't2': _f(old.get('t2')), 'stop': _f(old.get('stop')),
                             'rr': old.get('rr'), 'status': old.get('status') or 'open',
                             'closed': old.get('closed'), 'close_px': _f(old.get('close_px')),
                             'last_close': _f(old.get('last_close')), 'last_date': old.get('last_date'),
                             'chg_pct': _f(old.get('chg_pct'))})
                _row = rows[-1]
                if _row['status'] in ('tgt', 'stp') and _row.get('close_px') in ('', None):
                    _row['close_px'] = _row['t1'] if _row['status'] == 'tgt' else _row['stop']
                if _row['status'] in ('tgt', 'stp') and _row.get('close_px') not in ('', None) and _row.get('entry') not in ('', None, 0):
                    try:
                        _row['chg_pct'] = round((float(_row['close_px']) / float(_row['entry']) - 1) * 100, 2)
                    except (TypeError, ValueError):
                        pass
                have.add(key)
except Exception:
    pass
    r['recorded'] = prev.get((r['sym'], r['issued'], r['source'])) or TODAY

with open(out_csv, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in sorted(rows, key=lambda x: (x['issued'], x['source'], x['sym'])):
        w.writerow({k: r.get(k) for k in fields})

summary = {'sessions': dates, 'ideas': len(rows), 'today': TODAY,
           'recorded_today': sum(1 for r in rows if r.get('recorded') == TODAY),
           'issued_today': sum(1 for r in rows if r.get('issued') == TODAY),
           'tgt': sum(1 for r in rows if r['status'] == 'tgt'),
           'stp': sum(1 for r in rows if r['status'] == 'stp'),
           'open': sum(1 for r in rows if r['status'] == 'open')}
if out_json:
    json.dump(summary, open(out_json, 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False))
for r in rows:
    print(' ', r['issued'], r['sym'], r['entry'], r['t1'], r['stop'], r['status'], r['closed'], r['chg_pct'])
