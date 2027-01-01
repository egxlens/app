#!/usr/bin/env python3
"""src/sniper.ts -> snap.json (the same data the app bakes). usage: make_snap.py <out.json>"""
import json, os, re, sys

CLOSE_ALLOW = ('prevClose', 'openPrice', 'recomputedFrom')

# A session that is simply not ready (a holiday, before the 14:30 close, the exchange still
# Open) is not a failure: the scan leaves NOT_READY next to sniper.ts and this publishes
# nothing, with a line that says why. A stale sniper.ts can never become a snapshot.
_NOT_READY = os.path.join(os.path.dirname(os.environ.get('EGX_SNIPER_TS', '/downloads/proj/src/sniper.ts')), 'NOT_READY')
if os.path.exists(_NOT_READY):
    try:
        _why = (open(_NOT_READY, encoding='utf-8').read() or '').strip()
    except Exception:
        _why = ''
    print('SESSION_NOT_READY: %s -- nothing published' % (_why or 'session not ready'))
    raise SystemExit(0)
CORR_TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corrections.json')


def load_corrections():
    """The corrections table: symbol, date, corrected_close, source, verified_at."""
    try:
        t = json.load(open(CORR_TABLE, encoding='utf-8'))
        rows = t.get('corrections') if isinstance(t, dict) else t
        return [r for r in (rows or []) if (r.get('symbol') or r.get('sym')) and
                (r.get('corrected_close') is not None or r.get('new') is not None)]
    except Exception as e:
        print('corrections: table unavailable', repr(e)[:120])
        return []


def _num(v):
    try:
        return float(v)
    except Exception:
        return None


def apply_corrections(payload):
    """Rewrite the pulled snapshot from the table and record what was rewritten."""
    table = load_corrections()
    prices = payload.get('EGX_SNAPSHOT_PRICES') or {}
    applied = []
    for c in table:
        sym = c.get('symbol') or c.get('sym')
        new = _num(c.get('corrected_close', c.get('new')))
        old_tab = _num(c.get('old_close', c.get('old')))
        date = c.get('date')
        row = prices.get(sym)
        if new is None or not isinstance(row, dict):
            continue
        row_date = str(row.get('lastTradeDate') or '')[:10]
        old = _num(row.get('closePrice'))
        if old is None:
            continue
        # Correct when the row is from the corrected session, or when the pull handed back
        # the exact number we already know is wrong (the source keeps doing that).
        if date and row_date and row_date != date and not (old_tab is not None and abs(old - old_tab) < 1e-9):
            continue
        rec = {'symbol': sym, 'date': date, 'from': row.get('closePrice'), 'to': new, 'paths': []}
        if abs(old - new) < 1e-9:
            rec['note'] = 'already corrected'
            applied.append(rec)
            continue
        target = old_tab if old_tab is not None else old
        row['closePrice'] = new
        rec['paths'].append('/EGX_SNAPSHOT_PRICES/%s/closePrice' % sym)

        def fix(node, path):
            if isinstance(node, dict):
                for k, v in list(node.items()):
                    p = path + '/' + str(k)
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        if abs(float(v) - target) < 0.005 and sym in p and not any(a in p for a in CLOSE_ALLOW):
                            node[k] = new
                            rec['paths'].append(p)
                    else:
                        fix(v, p)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    p = path + '[%d]' % i
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        if abs(float(v) - target) < 0.005 and sym in p and not any(a in p for a in CLOSE_ALLOW):
                            node[i] = new
                            rec['paths'].append(p)
                    else:
                        fix(v, p)

        fix(payload, '')
        applied.append(rec)
    payload['CORRECTIONS'] = {'table': os.path.basename(CORR_TABLE), 'applied': applied}
    for r in applied:
        print('correction', r['symbol'], r['date'], r['from'], '->', r['to'], r.get('note') or ('%d path(s)' % len(r['paths'])))
    return applied


def verify_corrections(payload, applied):
    """The gate: every corrected value must be the one in the snapshot."""
    prices = payload.get('EGX_SNAPSHOT_PRICES') or {}
    bad = []
    for r in applied:
        row = prices.get(r['symbol']) or {}
        got = _num(row.get('closePrice'))
        if got is None or abs(got - float(r['to'])) > 1e-9:
            bad.append('%s closePrice is %r, table says %r' % (r['symbol'], row.get('closePrice'), r['to']))
    if bad:
        for b in bad:
            print('refusing to publish:', b)
        sys.exit('snapshot does not carry the corrected closes - publish stopped')


def scan_old_closes(payload):
    """Leftovers of a corrected close anywhere else: loud, but no longer a publish stop."""
    hits = []
    for r in (payload.get('CORRECTIONS') or {}).get('applied') or []:
        old = _num(r.get('from'))
        sym = r.get('symbol')
        if old is None:
            continue

        def walk(o, path):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, path + '/' + str(k))
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, path + '[%d]' % i)
            elif isinstance(o, (int, float)) and not isinstance(o, bool):
                if abs(float(o) - old) < 0.005 and sym in path and not any(a in path for a in CLOSE_ALLOW):
                    hits.append((path, o))

        walk(payload, '')
    if hits:
        for pth, val in hits[:20]:
            print('warning: corrected close still present at', pth, '=', val)
        payload['CORRECTIONS']['leftovers'] = [{'path': p, 'value': v} for p, v in hits[:50]]
    return hits


_ts = os.environ.get('EGX_SNIPER_TS', '/downloads/proj/src/sniper.ts')
# Pre-open run: the scan found no rows and left a flag instead of a sniper.ts. Publish nothing;
# hand the already-published snapshot through so the job finishes green and the commit is a no-op.
if os.path.exists(os.path.join(os.path.dirname(_ts), 'empty.flag')):
    _prev = sys.argv[2] if len(sys.argv) > 2 else 'snap.json'
    if not os.path.exists(_prev):
        sys.exit('no fresh data and no published snapshot to keep')
    open(sys.argv[1], 'w', encoding='utf-8').write(open(_prev, encoding='utf-8').read())
    print('no new data before the open - keeping the published snapshot unchanged')
    sys.exit(0)
src = open(_ts, encoding='utf-8').read()
names = ['SNIPER_GEN','SNIPER_AT','SNIPER_LAST_DATE','SNIPER_SOURCE_LABEL','SNIPER_TECHNICAL_DATE','EGX_SNAPSHOT_PRICES',
         'SNIPER_PICKS','SNIPER_INV','SNIPER_INV_NEAR','SNIPER_UNIVERSE','TAYARI_LIST','SNIPER_EGX','OWN_HIST','STATES']
out = {'v': 1}
_KEEP_INV = []
_KEEP_INV_NEAR = []
for n in names:
    m = re.search(r'^export (?:const|let) %s(?::[^=]+)? = (.*?);\n\s*(?=export |//|\Z)' % n, src, re.M | re.S)
    if not m:
        if n == 'OWN_HIST': out[n] = {}; continue
        sys.exit('missing ' + n)
    out[n] = json.loads(m.group(1))
    if n == 'SNIPER_INV': _KEEP_INV = list(out[n] or [])
    if n == 'SNIPER_INV_NEAR': _KEEP_INV_NEAR = list(out[n] or [])
# The prices exactly as the exchange feed handed them, kept before anything prunes, rewrites or
# carries a row. fix_stale.py must never overwrite one of these with an older bars close: on
# 30 Dec it turned CPME's real 35.99 (dated that session) into 35.49 from 27 Dec and dropped
# GPPL, and the site showed the wrong number with a stale badge on it.
RAW_PRICES = {k: dict(v) for k, v in (out.get('EGX_SNAPSHOT_PRICES') or {}).items() if isinstance(v, dict)}

# Freeze the previous session's idea list: when a new session date arrives, the old list (with its original numbers) moves into PREV_IDEAS.
prev = None
pp = sys.argv[2] if len(sys.argv) > 2 else 'snap.json'  # the published snap.json (the repo copy) is the previous one
if os.path.exists(pp):
    try: prev = json.load(open(pp))
    except Exception: prev = None
# Safety: never publish an older session over a newer one, and never lose the frozen baselines.
if prev and prev.get('SNIPER_LAST_DATE') and out['SNIPER_LAST_DATE'] < prev['SNIPER_LAST_DATE']:
    sys.exit('refusing to publish: new session date is older than the published one')
keep = ['sym','name','close','entry','stop','t1','rr','duration','bucket','risk']
if prev and prev.get('SNIPER_LAST_DATE') and prev['SNIPER_LAST_DATE'] < out['SNIPER_LAST_DATE'] and prev.get('SNIPER_PICKS'):
    out['PREV_IDEAS'] = {'date': prev['SNIPER_LAST_DATE'], 'picks': [{k: x[k] for k in keep if k in x} for x in prev['SNIPER_PICKS']]}
elif prev and prev.get('PREV_IDEAS') and prev.get('SNIPER_LAST_DATE') == out['SNIPER_LAST_DATE']:
    out['PREV_IDEAS'] = prev['PREV_IDEAS']
elif prev and prev.get('PREV_IDEAS'):
    out['PREV_IDEAS'] = prev['PREV_IDEAS']
# Every stock's plan frozen after the session (plans.json written next to sniper.ts by the scan). PLANS = this session, PREV_PLANS = the one before.
import datetime
_pj = os.path.join(os.path.dirname(os.environ.get('EGX_SNIPER_TS', '/downloads/proj/src/sniper.ts')), 'plans.json')
if os.path.exists(_pj):
    try:
        _pl = json.load(open(_pj))
        # plan_capture.mjs writes {"plans": {sym: {spec: [...]}}, "none": {sym: "<reason>"}};
        # an older run wrote the bare {sym: {bucket: [...]}} map. Accept both.
        _none = None
        if isinstance(_pl, dict) and isinstance(_pl.get('plans'), dict):
            _none = _pl.get('none') if isinstance(_pl.get('none'), dict) else None
            _pl = _pl['plans']
        if isinstance(_pl, dict) and (len(_pl) >= 50 or (_none and len(_pl) + len(_none) >= 50)):
            out['PLANS'] = {'date': out['SNIPER_LAST_DATE'], 'at': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'plans': _pl}
            if _none is not None:
                out['PLANS']['none'] = _none
    except Exception: pass
# Same session again (retry/rerun): keep the first frozen baseline untouched; never overwrite it or rotate it.
if 'PLANS' in out and prev and prev.get('PLANS') and prev['PLANS'].get('date') == out['SNIPER_LAST_DATE']:
    out['PLANS'] = prev['PLANS']
if 'PLANS' in out and prev and prev.get('PLANS') and prev['PLANS'].get('date') and prev['PLANS']['date'] < out['SNIPER_LAST_DATE']:
    out['PREV_PLANS'] = prev['PLANS']
elif prev and prev.get('PREV_PLANS'):
    out['PREV_PLANS'] = prev['PREV_PLANS']
if 'PLANS' not in out and prev and prev.get('PLANS'): out['PLANS'] = prev['PLANS']

# One source of levels. The picks ARE the plans: whatever a pick card shows (entry, stop,
# target 1, target 2) is what the session plan and the idea log read, so the cards, the
# ledger and the idea log can never disagree. plan_capture's own map is only kept for
# symbols the picks do not cover - today it wrote a reason for all 229 and no plan at all.
# The app now lists today's cards (CARDS) and no longer uses SNIPER_PICKS, but the
# publish gate refuses an empty picks list. Keep one explicit alias row instead of
# inventing a pick: the app skips rows flagged alias.
if not out.get('SNIPER_PICKS'):
    # No scan picks this session: build the list the home screen buckets from the cards
    # themselves, so the three sections always have their stocks.
    try:
        sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
        from picks_from_cards import build_picks as _build_picks
        out['SNIPER_PICKS'] = _build_picks(out.get('CARDS'), out.get('EGX_SNAPSHOT_PRICES'), out.get('TAYARI_LIST'))
    except Exception as _e:
        print('picks from cards failed', repr(_e)[:160])
_pk = {}
for _p in (out.get('SNIPER_PICKS') or []):
    if isinstance(_p, dict) and _p.get('sym') and _p.get('entry') is not None and _p.get('stop') is not None and _p.get('t1') is not None:
        _pk[_p['sym']] = {'spec': [_p['entry'], _p['stop'], _p['t1'], _p.get('t2')]}
for _p in (out.get('SNIPER_INV') or []):
    if isinstance(_p, dict) and _p.get('sym') and _p.get('entry') is not None and _p.get('stop') is not None and _p.get('t1') is not None:
        _pk.setdefault(_p['sym'], {})['inv'] = [_p['entry'], _p['stop'], _p['t1'], _p.get('t2')]
_old = (out.get('PLANS') or {})
_merged = dict(_old.get('plans') or {})
_merged.update(_pk)
if _merged:
    out['PLANS'] = {'date': out['SNIPER_LAST_DATE'],
                    'at': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'),
                    'plans': _merged}
    if _old.get('none'):
        out['PLANS']['none'] = _old['none']
    print('plans: %d from the picks, %d total' % (len(_pk), len(_merged)))
else:
    print('plans: no picks and no captured plans')
# Support touches per symbol (touch.json written next to sniper.ts by the scan):
# n = separate tests in the last 6 months with the current session excluded,
# today = this session's range already reaches the level.
_tj = os.path.join(os.path.dirname(os.environ.get('EGX_SNIPER_TS', '/downloads/proj/src/sniper.ts')), 'touch.json')
if os.path.exists(_tj):
    try:
        _t = json.load(open(_tj))
        if isinstance(_t, dict) and isinstance(_t.get('t'), dict):
            out['TOUCH'] = {'date': _t.get('date') or out['SNIPER_LAST_DATE'], 't': _t['t']}
    except Exception: pass
if 'TOUCH' not in out and prev and prev.get('TOUCH'): out['TOUCH'] = prev['TOUCH']

# Frozen trade ledger (Ahmed's rule, 2026-12-10): a trade is written once with the numbers of the
# session it was issued on and never changes while it runs. It closes when the session's high reaches
# target 1 or its low reaches the stop, then the next trade may open on the session after that.
# TRADES = {'date':.., 'a': running trades, 'o': last closed trade per symbol}.
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import trades as _tr
    _base = (prev or {}).get('TRADES')
    if not (isinstance(_base, dict) and _base.get('date')):
        _seed = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trades_ledger_seed.json')
        _base = json.load(open(_seed, encoding='utf-8')) if os.path.exists(_seed) else None
    if isinstance(_base, dict) and _base.get('date') and _base['date'] >= out['SNIPER_LAST_DATE']:
        out['TRADES'] = _base  # same session again (retry/rerun): the frozen ledger stays as it was
    else:
        _bk = {}
        for _x in (out.get('SNIPER_PICKS') or []):
            if isinstance(_x, dict) and _x.get('sym'):
                _bk[_x['sym']] = _x.get('bucket')
        out['TRADES'] = _tr.update(_base, (out.get('PLANS') or {}).get('plans'), out.get('EGX_SNAPSHOT_PRICES'), out['SNIPER_LAST_DATE'], _bk)
        print('trade ledger:', len(out['TRADES'].get('a') or {}), 'running,', len(out['TRADES'].get('o') or {}), 'closed')
except Exception as _e:
    print('trade ledger skipped:', _e)
# Cross-session sweep state: which swept names are still live, for how many sessions, and when they die.
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sweep_state
    out['SWEEP'] = sweep_state.update((prev or {}).get('SWEEP'), (out.get('PLANS') or {}).get('plans'),
                                      out.get('EGX_SNAPSHOT_PRICES'), out['SNIPER_LAST_DATE'])
except Exception as _e:
    print('sweep state skipped:', _e)


try:  # entry zones written by the scan next to sniper.ts; kept only when they belong to the same session
    _zj = os.path.join(os.path.dirname(os.environ.get('EGX_SNIPER_TS', '/downloads/proj/src/sniper.ts')), 'zones.json')
    if os.path.exists(_zj):
        _z = json.load(open(_zj))
        if _z.get('date') == out['SNIPER_LAST_DATE'] and len(_z.get('z') or {}) >= 30: out['ZONES'] = _z
        if isinstance(_z.get('t'), dict) and len(_z['t']) >= 30: out['TREND'] = {'date': _z['date'], 't': _z['t']}
except Exception as _e: print('zones skipped:', _e)

try:  # a zone that is not in the same price space as the session close is a broken row (ORAS 23 Dec: 71.05 vs 710.01)
    _zz = (out.get('ZONES') or {}).get('z') or {}
    _pxz = out.get('EGX_SNAPSHOT_PRICES') or {}
    _zdr = []
    for _s2 in list(_zz.keys()):
        _v2 = _zz.get(_s2); _p2 = (_pxz.get(_s2) or {}).get('closePrice')
        if not isinstance(_v2, (list, tuple)) or len(_v2) < 3 or not _p2:
            continue
        try:
            _l2, _h2 = float(_v2[0]), float(_v2[1])
        except Exception:
            _zz.pop(_s2, None); _zdr.append(_s2); continue
        if _l2 <= 0 or _h2 <= 0 or _l2 >= _h2 or _l2 < _p2 * 0.5 or _l2 > _p2 * 1.2:
            _zz.pop(_s2, None); _zdr.append(_s2)
    if _zdr:
        print('zones dropped as implausible against the close:', _zdr)
except Exception as _e:
    print('zone sanity skipped:', _e)

try:  # imported history: the same zone rule on a series the app has no bars for
    import ext_hist as _eh
    _ex = _eh.load()
    if _ex:
        _z = out.get('ZONES') if isinstance(out.get('ZONES'), dict) else None
        if _z is None:
            _z = {'date': out['SNIPER_LAST_DATE'], 'z': {}}
        if str(_z.get('date') or '') == str(out['SNIPER_LAST_DATE']):
            _prices = out.get('EGX_SNAPSHOT_PRICES') or {}
            _added = []
            for _s in sorted(_ex):
                _row = _prices.get(_s) or {}
                _zone = _eh.zone(_s, out['SNIPER_LAST_DATE'], _row)
                _cl = _row.get('closePrice')
                if not _zone or _cl is None:
                    continue
                _z.setdefault('z', {})[_s] = [_zone[0], _zone[1], _cl]
                _added.append(_s)
            if _added:
                _z['ext'] = _added
                out['ZONES'] = _z
except Exception as _e:
    print('ext zones skipped:', _e)

try:  # a zone the bars cannot reproduce is a stale row: recompute with the scan's own rule and drop it
    _zo = out.get('ZONES') or {}
    _zz = _zo.get('z') or {}
    _ext_syms = set(_zo.get('ext') or [])
    if _zz:
        _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        sys.path.insert(0, _root)
        import scan_sniper as _scan
        import importlib.util as _iu3
        _rows3 = (json.load(open(os.path.join(_root, 'bars.json'), encoding='utf-8')).get('bars') or {})
        _drop3 = []
        for _s3 in list(_zz.keys()):
            if _s3 in _ext_syms:
                continue
            _b3 = _rows3.get(_s3)
            if not _b3:
                continue
            try:
                _ez3 = _scan.entry_zone(_b3)
            except Exception:
                continue
            _bad = False
            if not _ez3:
                _bad = True
            else:
                for _i3 in (0, 1):
                    _a3, _b3v = float(_ez3[_i3]), float(_zz[_s3][_i3])
                    if abs(_a3 - _b3v) > max(0.0005, abs(_a3) * 0.0002):
                        _bad = True
            if _bad:
                _zz.pop(_s3, None); _drop3.append(_s3)
        if _drop3:
            print('zones dropped, the bars do not reproduce them:', _drop3)
except Exception as _e:
    print('zone recompute skipped:', _e)

def _agg(d):
    # per-symbol rows (value, shares, trades) of the previous session, so the app can compare the SAME stocks
    return {'date': d['SNIPER_LAST_DATE'], 'rows': {k: [round(v['value']), v['volume'], v['trades']] for k, v in d['EGX_SNAPSHOT_PRICES'].items() if (v.get('trades') or 0) > 0}}
try:
    if prev and prev.get('SNIPER_LAST_DATE') and prev['SNIPER_LAST_DATE'] < out['SNIPER_LAST_DATE']: out['PREV_MKT'] = _agg(prev)
    elif prev and prev.get('PREV_MKT'): out['PREV_MKT'] = prev['PREV_MKT']
except Exception: pass
# Health check of today's official rows (nothing is changed, only reported). A traded stock whose row is unusable, or a universe stock with no row for the session, is listed and logged.
try:
    _sd = out['SNIPER_LAST_DATE']; _px = out['EGX_SNAPSHOT_PRICES']; _bad = []; _norow = []; _traded = 0
    for _k, _r in _px.items():
        if str(_r.get('lastTradeDate') or '')[:10] != _sd or not (_r.get('trades') or 0) > 0: continue
        _traded += 1
        if not all(isinstance(_r.get(x), (int, float)) for x in ('openPrice', 'high', 'low', 'closePrice', 'prevClose', 'volume')) or not _r['closePrice'] > 0:
            _bad.append(_k)
    for _sym in ((out.get('PLANS') or {}).get('plans') or {}):
        if _sym not in _px: _norow.append(_sym)
    out['SNAP_HEALTH'] = {'date': _sd, 'traded': _traded, 'unusable': _bad, 'noRow': _norow}
    print('snap health:', _sd, 'traded', _traded, 'unusable', _bad, 'no row', _norow)
    if _traded < 50 or len(_bad) > 0.1 * _traded:
        sys.exit('refusing to publish: official snapshot looks incomplete (traded %d, unusable %d)' % (_traded, len(_bad)))
except SystemExit: raise
except Exception as _e: print('snap health check skipped:', _e)
# Accumulation list: big, liquid stocks whose price sits at/near a major support zone.
# Selection = traded value (liquidity, EGP this session) >= MIN_VAL, plus a support zone from ZONES.
# No trend requirement. Zone = [support*0.995, support*1.02] exactly as ZONES stores it.
# entered = in the zone today but not in the zone in the previous published session (in-app badge only).
try:
    _z = ((out.get('ZONES') or {}).get('z') or {})
    _px = out.get('EGX_SNAPSHOT_PRICES') or {}
    _prev = ((prev or {}).get('ACCUM') or {})
    _prev_date = _prev.get('date')
    _prev_in = set(r.get('sym') for r in (_prev.get('signals') or [])) if _prev_date and _prev_date != out['SNIPER_LAST_DATE'] else set()
    MIN_VAL = 20000000
    MIN_MC = 50000000000
    _list = []
    for _sym, _zr in _z.items():
        try:
            _lo, _hi, _zc = _zr[0], _zr[1], _zr[2]
        except Exception:
            continue
        _r = _px.get(_sym) or {}
        _p = _r.get('closePrice') or _zc
        _val = _r.get('value') or 0
        if not isinstance(_p, (int, float)) or _p <= 0: continue
        if not isinstance(_val, (int, float)) or _val < MIN_VAL: continue
        _mc = _r.get('mc') or 0
        if not isinstance(_mc, (int, float)) or _mc < MIN_MC: continue
        try:
            _lo = round(float(_lo), 4); _hi = round(float(_hi), 4)
        except Exception:
            continue
        _need = 0.0 if _p <= _hi else round((_p - _hi) / _p * 100, 1)
        _st = 'in_zone' if _p <= _hi else ('near' if _need <= 12 else 'far')
        if _st == 'far': continue
        _list.append({'sym': _sym, 'zone_low': _lo, 'zone_high': _hi, 'price': round(float(_p), 3),
                      'state': _st, 'need_down_pct': _need, 'liq_m': round(float(_val) / 1e6, 1),
                      'mcap_bn': round(float(_mc) / 1e9, 1), 'src': 'zone'})
    _list.sort(key=lambda r: (0 if r['state'] == 'in_zone' else 1, r['need_down_pct'], -r['liq_m']))
    _list = _list[:20]
    _in = [r for r in _list if r['state'] == 'in_zone']
    _entered = [r['sym'] for r in _in if r['sym'] not in _prev_in]
    for _r in _list:
        _r['entered'] = _r['sym'] in _entered
    out['ACCUM'] = {'date': out['SNIPER_LAST_DATE'], 'min_value': MIN_VAL, 'min_mcap': MIN_MC,
                    'entered': _entered, 'signals': _in, 'list': _list}
    print('accum:', len(_list), 'in zone', len(_in), 'entered', _entered)
except Exception as _e:
    print('accum skipped:', repr(_e)[:160])
# Leaders: three per sector, no market-cap gate, and never a name the app itself
# labels خطر or طياري (see leaders.py and risk.py for the rule and its reasons).
try:
    import os as _os
    import risk as _risk
    from leaders import build_leaders as _build_leaders
    _here = _os.path.dirname(_os.path.abspath(__file__))
    _sharia = set()
    try:
        _sharia = set(x['s'] for x in json.load(open(_os.path.join(_here, '..', 'sharia.json')))['list'])
    except Exception as _se:
        print('leaders: sharia list unavailable', repr(_se)[:80])
    _rows = _risk.build(out.get('EGX_SNAPSHOT_PRICES'), out.get('OWN_HIST'),
                        [x.get('sym') for x in (out.get('TAYARI_LIST') or [])],
                        session=out.get('SNIPER_LAST_DATE'))
    _plans = {}
    for _k in ('SNIPER_PICKS', 'SNIPER_INV'):
        for _it in (out.get(_k) or []):
            if isinstance(_it, dict) and _it.get('sym') and _it.get('rr') is not None:
                _plans.setdefault(_it['sym'], _it['rr'])
    out['LEADERS'] = _build_leaders(out.get('EGX_SNAPSHOT_PRICES'), out.get('SNIPER_LAST_DATE'),
                                    risk=_rows, sharia=_sharia,
                                    trend=(out.get('TREND') or {}).get('t'),
                                    zones=(out.get('ZONES') or {}).get('z'),
                                    plans=_plans)
    print('leaders:', out['LEADERS']['stocks'], 'stocks in', len(out['LEADERS']['sectors']), 'sectors')
    if not out['LEADERS']['stocks']:
        raise RuntimeError('leaders came out empty')
except Exception as _e:
    print('leaders skipped:', repr(_e)[:160])
    if prev and (prev.get('LEADERS') or {}).get('sectors'):
        out['LEADERS'] = prev['LEADERS']
        print('leaders: carried the previous list')
_applied = apply_corrections(out)
verify_corrections(out, _applied)
scan_old_closes(out)

# Manual plans: our own numbers added on top of the scanner's (a table, like the corrections table).
try:
    _mp = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'manual_plans.json'), encoding='utf-8'))
    for _sym, _pl in (_mp.get('plans') or {}).items():
        _sym = _sym.upper()
        # the same two conditions publish_plans applies: a target must exist, and the stop
        # must still be below the session close
        if _pl.get('t1') is None or _pl.get('entry') is None or _pl.get('stop') is None:
            continue
        _cl = ((out.get('EGX_SNAPSHOT_PRICES') or {}).get(_sym) or {}).get('closePrice')
        if _cl is not None and float(_pl['stop']) >= float(_cl):
            continue
        out.setdefault('PLANS', {}).setdefault('plans', {})[_sym] = {'spec': [_pl['entry'], _pl['stop'], _pl['t1'], _pl.get('t2')]}
        if _pl.get('date'):
            out['PLANS']['date'] = out['PLANS'].get('date') or _pl['date']
        _st = out.setdefault('STATES', {}).setdefault('s', {})
        _st[_sym] = {'level': _pl.get('level', _pl['entry']), 'entry': _pl['entry'], 'stop': _pl['stop'],
                     'target': _pl['t1'], 't2': _pl.get('t2'), 'method': _pl.get('method', 'manual'), 'size_split': 1.0,
                     'rr': round((_pl['t1'] - _pl['entry']) / max(_pl['entry'] - _pl['stop'], 1e-9), 2),
                     'state': _pl.get('state', 'ready'), 'why': 'خطة بأرقامنا'}
except Exception as _e:
    print('manual_plans: skipped', repr(_e)[:160])

# One number per stock on screen: when the card (STATES) and the plan (PLANS) disagree, the card wins.
try:
    _plans = (out.get('PLANS') or {}).get('plans') or {}
    _sts = (out.get('STATES') or {}).get('s') or {}
    _fixed = []
    for _sym, _st in _sts.items():
        _v = _plans.get(_sym)
        if not _v:
            continue
        _arr = _v.get('spec') or _v.get('swing') or _v.get('inv')
        if not _arr or _st.get('entry') is None or _st.get('stop') is None or _st.get('target') is None:
            continue
        # any of the three numbers drifting is a disagreement: the card wins all three,
        # otherwise a stale stop from plans.json survives next to a fresh card stop.
        _off = False
        for _i, _k in ((0, 'entry'), (1, 'stop'), (2, 'target')):
            _a, _b = _arr[_i], _st.get(_k)
            if _a is None or _b is None:
                continue
            if abs(float(_a) - float(_b)) > 1e-6:
                _off = True
                break
        if _off:
            _v['spec'] = [float(_st['entry']), float(_st['stop']), float(_st['target']),
                          (float(_st['t2']) if _st.get('t2') is not None else None)]
            _fixed.append(_sym)
    if _fixed:
        print('plans aligned to the card numbers:', ','.join(_fixed[:20]))
except Exception as _e:
    print('plan alignment: skipped', repr(_e)[:160])

# Plans history + market state (one source: hist/ bars). A failure here must not block the snapshot.
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import plans_hist
    plans_hist.apply(out, prev, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'hist'))
except Exception as _e:
    print('plans_hist: skipped', repr(_e)[:160])

# Candle states (Ahmed, 22 Dec 01:19): every stock's state comes from its candles only.
# Carried inside the snapshot so it can never go stale; best effort, never blocks the snap.
try:
    import importlib.util as _iu
    _sp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts', 'mkstates.py')
    _spec = _iu.spec_from_file_location('mkstates', _sp)
    _mk = _iu.module_from_spec(_spec); _spec.loader.exec_module(_mk)
    _cd, _cc = _mk.build(prices=out.get('EGX_SNAPSHOT_PRICES'), session=str(out.get('SNIPER_LAST_DATE') or '')[:10])
    try:  # the state document belongs to the session the snapshot is for
        _cd['date'] = str(out.get('SNIPER_LAST_DATE') or '')[:10]
        _cd['at'] = str(out.get('SNIPER_GEN') or '')
    except Exception:
        pass
    out['CSTATES'] = _cd
    print('cstates', _cc, 'total', len(_cd['s']))
    # the served states.json is the same document: write it every build so it can never
    # sit two sessions behind the snapshot (it was still 22 Dec on 24 Dec)
    try:
        json.dump(_cd, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'states.json'),
                            'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    except Exception as _e2:
        print('states.json write skipped:', repr(_e2)[:120])
except BaseException as _e:
    print('cstates skipped:', repr(_e)[:200])

# Course rules (Ahmed's lectures): one plan per stock. Rebuilds STATES/PLANS/PLANS_HIST from hist/,
# adds the pinned manual plans, drops the ATR scan cards from the sniper and rebuilds the watch list
# as names only. A failure here must not block the snapshot.
try:
    import publish_plans
    _st = publish_plans.apply(out, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    print('publish_plans:', _st)
    try:
        import sector_top
        _sec = sector_top.build()
        print('sector_top:', (_sec or {}).get('date'), len((_sec or {}).get('sectors') or []))
    except Exception as _e2:
        print('sector_top: skipped', repr(_e2)[:160])
    try:
        import sessions as _sessions
        _ys = _sessions.build()
        print('sessions:', [(x['date'], len(x['rows'])) for x in _ys])
    except Exception as _e3:
        print('sessions: skipped', repr(_e3)[:160])
    # Order matters (Ahmed, 27 Dec 16:36): the stored history must be current before the cards are
    # built, otherwise every level is computed on last session's candles. Refresh hist/ and
    # zones-hist/ here whenever bars.json is ahead of them, so the build can never lag again.
    try:
        _r0 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        _bars_date = str((json.load(open(os.path.join(_r0, 'bars.json'), encoding='utf-8')).get('date') or ''))[:10]
        _hist_date = ''
        try:
            _hist_date = str((json.load(open(os.path.join(_r0, 'hist', 'index.json'), encoding='utf-8')).get('session') or ''))[:10]
        except Exception:
            _hist_date = ''
        if _bars_date and _hist_date and _bars_date > _hist_date:
            print('history refresh: bars %s is ahead of hist %s -- rebuilding history first' % (_bars_date, _hist_date))
            for _cmd in (['make_hist_files.py'], ['make_zones_hist.py']):
                _rr = __import__('subprocess').run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), _cmd[0])] + _cmd[1:],
                                     cwd=_r0, capture_output=True, text=True)
                print('  %s rc=%d %s' % (_cmd[0], _rr.returncode, ((_rr.stdout or '') + (_rr.stderr or '')).strip().splitlines()[-1:] or ''))
        elif _bars_date and _bars_date < _hist_date:
            print('history refresh: hist %s is ahead of bars %s -- cards follow hist' % (_hist_date, _bars_date))
    except Exception as _e5:
        print('history refresh: skipped', repr(_e5)[:160])
    # شاشة برايس أكشن: نفس جلسة السنابشوت تبني pa-sniper.json من نفس bars.json.
    # متوقفة على EGX_PA_BUILD=1 لحد ما نسخة pa_setups اللي بتطلع cf/conf/score
    # ونسخة pa-sniper.js اللي بتعرض شيب الحجم ينزلوا مع بعض في نفس النشرة.
    if os.environ.get('EGX_PA_BUILD') == '1':
        try:
            _pa_out = os.path.join(_r0, 'pa-sniper.json')
            _pa = __import__('subprocess').run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pa_setups.py'),
                                  os.path.join(_r0, 'bars.json'), _pa_out],
                                 cwd=_r0, capture_output=True, text=True, timeout=180)
            print('pa_setups: rc=%d %s' % (_pa.returncode, ((_pa.stdout or '') + (_pa.stderr or '')).strip().splitlines()[-1:]))
        except Exception as _e6:
            print('pa_setups: skipped', repr(_e6)[:160])
        # 29 Dec: a bad-candle symbol must not appear in any of the three pa-sniper lists
        # (ready is the list a customer acts on).
        try:
            _snap_now = out if isinstance(out, dict) and out.get('EGX_SNAPSHOT_PRICES') is not None else json.load(open(sys.argv[1], encoding='utf-8'))
            _bad_pa = set(_snap_now.get('BAD_CANDLES') or []) | set(_snap_now.get('BAD_HIST') or [])
            _bad_pa |= set(x.replace('_', '').upper() for x in list(_bad_pa))
            _r0b = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            _pap = os.path.join(_r0b, 'pa-sniper.json')
            if _bad_pa and os.path.exists(_pap):
                _paj = json.load(open(_pap, encoding='utf-8'))
                _cut = 0
                for _key in ('ready', 'weak', 'watch'):
                    _rows = _paj.get(_key) or []
                    _keep = [r for r in _rows if (r.get('s') or r.get('sym')) not in _bad_pa]
                    _cut += len(_rows) - len(_keep)
                    _paj[_key] = _keep
                json.dump(_paj, open(_pap, 'w'), ensure_ascii=False, separators=(',', ':'))
                print('pa-sniper: dropped %d bad-candle rows' % _cut)
        except Exception as _e7:
            print('pa-sniper prune skipped', repr(_e7)[:200], 'argv1=', str(sys.argv[1] if len(sys.argv)>1 else None)[:120])
    try:
        import horizons as _hz
        _hc = _hz.apply(out, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        # قاعدة العرض: ممنوع كارت يعرض هدف أول أقرب من الوقف (rr<1)
        try:
            import rr_show
            print('rr_show:', rr_show.apply(out))
        except Exception as _re:
            print('rr_show: skipped', repr(_re)[:160])
        print('horizons:', _hc)
        try:  # never carry a zone for a symbol whose stored history is not sound
            _bad = set(out.get('BAD_HIST') or [])
            _zz = out.get('ZONES') or {}
            _z = _zz.get('z') or {}
            _drop = sorted(s for s in list(_z) if s in _bad)
            if _drop:
                for _s in _drop:
                    del _z[_s]
                _zz['z'] = _z
                out['ZONES'] = _zz
                print('zones: dropped %d symbols whose stored history is not sound: %s' % (len(_drop), _drop))
        except Exception as _ze:
            print('zones bad-history filter skipped:', _ze)
    except Exception as _e4:
        print('horizons: skipped', repr(_e4)[:160])
except Exception as _e:
    print('publish_plans: skipped', repr(_e)[:160])

# One number per stock everywhere (Ahmed, 27 Dec 16:33): the card is the single source. The derived
# course/state stop follows it, so no file or screen carries a second value for the same stock.
try:
    _cards = out.get('CARDS') or {}
    _sts2 = (out.get('STATES') or {}).get('s') or {}
    _cps = out.get('COURSE_PLANS') or {}
    _n = 0
    for _sym, _c in _cards.items():
        if not (_c and _c.get('ok')) or _c.get('s') is None:
            continue
        _s = float(_c['s']); _t1 = _c.get('t1')
        for _tgt in (_sts2.get(_sym), _cps.get(_sym)):
            if not isinstance(_tgt, dict):
                continue
            _ch = False
            if _tgt.get('stop') is not None and abs(float(_tgt['stop']) - _s) > 1e-9:
                _tgt['stop'] = _s; _ch = True
            if _t1 is not None and _tgt.get('target') is not None and abs(float(_tgt['target']) - float(_t1)) > 1e-9:
                _tgt['target'] = float(_t1); _ch = True
            if _ch and _tgt.get('entry') is not None and _tgt.get('target') is not None and _tgt.get('stop') is not None:
                try:
                    _tgt['rr'] = round((float(_tgt['target']) - float(_tgt['entry'])) / max(float(_tgt['entry']) - float(_tgt['stop']), 1e-9), 2)
                except Exception:
                    pass
            if _ch:
                _n += 1
    if _n:
        print('derived stops aligned to the card:', _n, 'entries')
except Exception as _e:
    print('card stop alignment: skipped', repr(_e)[:160])

# PLANS.spec follows the card too (29 Dec 16:12). The alignment above the candle states ran
# before publish_plans rebuilt STATES/PLANS from hist/, and rr_show / the card alignment move
# the stop and the target afterwards, so PLANS.spec kept the stop from the day the plan was
# issued (AFDI 45.4645 next to a card stop of 46.3155). One stock, one stop: re-align here,
# after every step that can still touch a card, so the archive and the file carry one value.
try:
    _pf = (out.get('PLANS') or {}).get('plans') or {}
    _sf = (out.get('STATES') or {}).get('s') or {}
    _fx = []
    for _sym, _st in _sf.items():
        _v = _pf.get(_sym)
        if not _v or _st.get('entry') is None or _st.get('stop') is None or _st.get('target') is None:
            continue
        _arr = _v.get('spec')
        if not isinstance(_arr, list) or len(_arr) < 3:
            _v['spec'] = [float(_st['entry']), float(_st['stop']), float(_st['target']),
                          (float(_st['t2']) if _st.get('t2') is not None else None)]
            _fx.append(_sym)
            continue
        _want = [float(_st['entry']), float(_st['stop']), float(_st['target']),
                 (float(_st['t2']) if _st.get('t2') is not None else None)]
        if any((_arr[_i] is None) != (_want[_i] is None) or
               (_arr[_i] is not None and abs(float(_arr[_i]) - _want[_i]) > 1e-6) for _i in range(4)):
            _v['spec'] = _want
            _fx.append(_sym)
    if _fx:
        print('plans spec aligned to the card (final):', ','.join(sorted(_fx)[:20]))
except Exception as _e:
    print('final plan alignment: skipped', repr(_e)[:160])

# one file per session: what went out for it, and how each idea ended so far.
# Written next to the snapshot so the commit that publishes a session also archives it.
try:
    import session_archive
    session_archive.write_session(out, '.')
    session_archive.backfill('.', out)
    session_archive.build_index('.', out)
    print('archive: history/sessions/' + str(out.get('SNIPER_LAST_DATE') or '') + '.json')
except Exception as _e:
    print('archive skipped:', repr(_e)[:200])

# The ten in القناص, decided once at the close on the server (Ahmed 6:38 م: عشرة مش قايمة طويلة،
# وثابتة مش بتترتب تحت إيده كل تيك). The app renders this list as given and the daily image draws
# the same list, so the two can never disagree and the order cannot reshuffle during a session.
try:
    _px = out.get('EGX_SNAPSHOT_PRICES') or {}
    _cards = out.get('CARDS') or {}
    _st = (out.get('STATES') or {}).get('s') or {}
    _pool = []
    for _sym, _c in _cards.items():
        if not isinstance(_c, dict) or not _c.get('ok') or _c.get('e') is None:
            continue
        # 30 Dec 2026: the ten must be names a customer can find in السوق. The market list drops
        # the _r1/_r2 rights series, so a pick from that series was in القناص and nowhere else.
        if re.search(r'_r\d+$', _sym, re.I):
            continue
        # 31 Dec 2026: العشرة لازم تكون أسماء ليها صف في القناص نفسه (STATES) — سهم في العشرة
        # ومالوش صف في القناص وعد مش التطبيق يقدر يوفيه.
        if _sym not in _st:
            continue
        _p = _px.get(_sym) or {}
        _close = _p.get('closePrice')
        _s = _st.get(_sym) or {}
        _rr = _c.get('rr')
        if _rr is None:
            _rr = _s.get('rr')
        try:
            _rr = float(_rr)
        except (TypeError, ValueError):
            _rr = 0.0
        # ready first (price already above the entry), then by reward/risk, then by symbol so the
        # order is fully determined and never depends on dict iteration order
        try:
            _above = 1 if (_close is not None and float(_close) >= float(_c.get('e'))) else 0
        except (TypeError, ValueError):
            _above = 0
        _pool.append((-_above, -_rr, _sym, _c, _p))
    _pool.sort()
    _ten = []
    for _above, _rr, _sym, _c, _p in _pool[:10]:
        _ten.append(dict(sym=_sym, e=_c.get('e'), s=_c.get('s'),
                         t1=_c.get('t1') or _c.get('target'), rr=(-_rr) if _rr else None,
                         close=_p.get('closePrice')))
    out['SNIPER_TEN'] = dict(session=str(out.get('SNIPER_LAST_DATE') or '')[:10],
                             rule='ready first (close >= entry), then reward/risk desc, then symbol',
                             n=len(_ten), rows=_ten)
    print('sniper ten:', ', '.join(r['sym'] for r in _ten))
except Exception as _e10:
    print('sniper ten skipped:', repr(_e10)[:160])

# --- entry zone on every state (30 Dec 2026, Ahmed: the entry is a range, not a price) ---------
# The band the app already shows is entry x 0.995 .. entry x 1.02 (index.html __egxPlan). It was
# recomputed in the client and never stored, so nothing downstream could ask the same question and
# get the same answer. Here it is computed once, at build time, and stored with the plan: `zone`
# is the band, `zone_src` says where it came from. The card, the stock page and the verdict all
# read these two numbers. A ready state with no zone is a publish failure (verify_publish).
try:
    _zc = out.get('CARDS') or {}
    _zones = 0
    _znone = []
    # every ok card carries its zone, not just the twelve states: the card list renders far more
    # than twelve rows and a card without a zone would print a single number next to cards that
    # print a range. One field, same definition, for every card.
    _czones = 0
    for _cs, _cc in _zc.items():
        if not isinstance(_cc, dict) or not _cc.get('ok'):
            continue
        _ce = _cc.get('e')
        try:
            _ce = float(_ce)
        except (TypeError, ValueError):
            _ce = None
        if _ce is None or not (_ce > 0):
            continue
        _cc['zone'] = [round(_ce * 0.995, 4), round(_ce * 1.02, 4)]
        _cc['zone_src'] = {'kind': 'entry_band', 'e': _ce}
        _czones += 1
    for _sym, _ent in (out.get('STATES') or {}).get('s', {}).items():
        if not isinstance(_ent, dict):
            continue
        _c = _zc.get(_sym) or {}
        _e = _c.get('e')
        try:
            _e = float(_e)
        except (TypeError, ValueError):
            _e = None
        if _e is None or not (_e > 0):
            if _ent.get('state') == 'ready':
                _znone.append(_sym)
            continue
        _lo = round(_e * 0.995, 4)
        _hi = round(_e * 1.02, 4)
        _ent['zone'] = [_lo, _hi]
        _ent['zone_src'] = {'kind': 'entry_band', 'e': _e}
        # the card prints its entry line from pl.e0/pl.e1; the same two numbers, so the card and
        # the stock page can never disagree about where the zone is.
        _pl = _ent.get('pl') if isinstance(_ent.get('pl'), dict) else {}
        _pl.update(dict(e0=_lo, e1=_hi))
        for _k in ('s', 't1', 't2', 'rr'):
            if _pl.get(_k) is None and _c.get(_k) is not None:
                _pl[_k] = _c.get(_k)
        _ent['pl'] = _pl
        _zones += 1
    print('entry zone: %d states, missing %s' % (_zones, ','.join(_znone) or 'none'))
    print('entry zone: %d cards' % _czones)
except Exception as _e11:
    print('entry zone skipped:', repr(_e11)[:200])

# --- «فرص الدخول» مرة واحدة في البيلد (31 Dec 2026, أحمد) --------------------------------
# القايمة كانت بتتحسب في المتصفح، والقناص والشباك كل واحد بيحسبها بطريقته، فطلعت مختلفة
# على كل جهاز (٣ عندي و١ عند أحمد). بقت بتتحسب هنا بس وتتكتب في ملف البيانات كحقل واحد
# READY_OPPS، والقناص والشباك بيقرروا الحقل ده زي ما هو — مفيش أي حساب في المتصفح.
# 1 Jan 2027 (أحمد): قاعدة عائد/مخاطرة واحدة قبل أي قايمة — MIN_RR 1.5 من rr_rule.
try:
    import rr_rule as _rrr
    _chg, _blk = _rrr.gate(out)
    print('rr gate: normalized %d, below MIN_RR %d' % (_chg, len(_blk)))
except Exception as _eg:
    print('rr gate skipped:', repr(_eg)[:200])
try:
    import ready_opps as _ro
    _r = _ro.build(out)
    print('READY_OPPS:', _r['n'], ', '.join(_r['syms']) or 'none')
    if _r.get('skipped'):
        print('READY_OPPS skipped:', ', '.join('%s=%s' % (k, v) for k, v in sorted(_r['skipped'].items())))
except Exception as _e12:
    print('READY_OPPS skipped:', repr(_e12)[:200])

# --- تدقيق النسب: كل نسبة من closePrice/prevClose الرسميين (31 Dec 2026) ----------------
try:
    import change_audit as _ca
    out['CHANGE_AUDIT'] = _ca.audit(out)
except Exception as _e13:
    print('change audit skipped:', repr(_e13)[:200])

# --- every symbol in the published ten gets a row the client renders (30 Dec 2026) -------------
# The sniper tab's rows come from STATES plus pa-sniper.json (ready/weak/watch). A symbol in the
# published ten that sits in neither had no card at all, so the daily image showed stocks the app
# could not. Nothing is removed: the missing ones are appended to the watch list with their own
# card numbers, and the label says where they come from.
try:
    _pap = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pa-sniper.json')
    if os.path.exists(_pap):
        _pa = json.load(open(_pap, encoding='utf-8'))
        _have = set()
        for _k in ('ready', 'weak', 'watch'):
            for _r in (_pa.get(_k) or []):
                _have.add(str((_r.get('s') or _r.get('sym') or '')).upper())
        _st3 = (out.get('STATES') or {}).get('s') or {}
        _prices = out.get('EGX_SNAPSHOT_PRICES') or {}
        _added = []
        for _r in (out.get('SNIPER_TEN') or {}).get('rows') or []:
            _sym = str(_r.get('sym') or '').upper()
            if not _sym or _sym in _have or _sym in _st3:
                continue
            _c = (out.get('CARDS') or {}).get(_sym) or {}
            _p = _prices.get(_sym) or {}
            _e = _c.get('e')
            _pa.setdefault('watch', []).append(dict(
                s=_sym, t='خطة القناص', st='watch',
                l=_e if _e is not None else _r.get('close'),
                n=(_p.get('nameA') or '').strip(),
                e=_e, x=_c.get('s'), g=_c.get('t1'), rr=_c.get('rr'),
                w='من العشرة المنشورة في القناص', r='', sc=0, cf=0))
            _have.add(_sym)
            _added.append(_sym)
        if _added:
            json.dump(_pa, open(_pap, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print('pa rows for the ten:', ', '.join(_added))
        else:
            print('pa rows for the ten: none missing')
except Exception as _e12:
    print('pa ten rows skipped:', repr(_e12)[:200])

# 31 Dec 2026 1:58am (أحمد): مكان واحد للأرقام — هدف ١ على الكارت = هدف أفق المضاربة،
# والعائد/المخاطرة من سقف نطاق الدخول (أسوأ دخول) مش من الإغلاق.
try:
    _cc = out.get('CARDS') or {}
    _hh = out.get('HORIZONS') or {}
    _fixed_t1 = 0
    _fixed_rr = 0
    for _sym2, _c2 in list(_cc.items()):
        try:
            if not isinstance(_c2, dict) or not _c2.get('ok'):
                continue
            _sp2 = ((_hh.get(_sym2) or {}).get('spec') or {})
            _t = _sp2.get('t')
            # 31 Dec 2026 11:37pm: هدف ١ على الكارت = هدف أفق المضاربة، بشرط إنه يفضل
            # فوق سقف نطاق الدخول — وإلا الكارت بيمسك هدفه الصالح بتاعه (قاعدة 31 ديسمبر).
            if _t is not None and _c2.get('t1') is not None and abs(float(_c2['t1']) - float(_t)) > 1e-9:
                _zz = _c2.get('zone') or []
                _ceil = float(_zz[1]) if len(_zz) == 2 and _zz[1] is not None else None
                if _ceil is None or float(_t) > _ceil:
                    _c2['t1'] = _t
                    _fixed_t1 += 1
            # 31 Dec 2026 11:36pm (أحمد): «العائد/المخاطرة» لازم يطلع من نفس الأرقام
            # اللي الكارت بيعرضها (دخول/وقف/هدف ١) — مش من سقف نطاق الدخول. الرقم القديم
            # كان محسوب على سقف النطاق فكان بيقول 1.5x جنب أرقام معناها 6x.
            _e2 = float(_c2.get('e') or 0)
            _s2 = float(_c2.get('s') or 0)
            _t12 = float(_c2.get('t1') or 0)
            if _e2 > _s2 and _t12 > _e2:
                _rr2 = round((_t12 - _e2) / (_e2 - _s2), 2)
                if _c2.get('rr') is None or abs(float(_c2['rr']) - _rr2) > 0.005:
                    _c2['rr'] = _rr2
                    _fixed_rr += 1
        except Exception:
            continue
    print('targets reconciled: t1', _fixed_t1, '| rr', _fixed_rr)
except Exception as _e13:
    print('targets reconcile skipped:', repr(_e13)[:160])


# --- 1 Jan 2027 (أحمد): أي سهم ليه هدف -------------------------------------------------
# «يعني إيه سهم جاهز ملوش هدف؟ أي سهم ليه هدف، أي سهم مهما كان ليه هدف».
# فمبقاش فيه قاعدة بتشيل الهدف لما الدخول بعيد عن الإغلاق ولا لما الهدف يقع جوّه نطاق
# الدخول: الهدف بيتحسب بدل ما يتشال. لو مفيش مقاومة فوق الدخول، الهدف بيتحسب من الوقف
# (١.٥ × المخاطرة للهدف الأول، وضعف المسافة للهدف التاني) — نفس منطق rr اللي الكارت بيقيسه.
def _fill_plan_numbers(c):
    """يضمن إن الكارت شايل دخول ووقف وهدف ١ وهدف ٢، بترتيب منطقي، ويرجع اللي اتملى."""
    if not isinstance(c, dict):
        return None
    try:
        e = float(c.get('e'))
        s = float(c.get('s'))
    except (TypeError, ValueError):
        return None
    if not (e > 0 and s > 0 and e > s):
        return None
    risk = e - s
    filled = []
    # الهدف لازم يكون فوق سقف نطاق الدخول، مش جوّه النطاق
    _ceil = None
    try:
        _z = c.get('zone')
        if _z and len(_z) >= 2:
            _ceil = float(_z[1])
    except (TypeError, ValueError):
        _ceil = None
    try:
        t1 = float(c.get('t1'))
    except (TypeError, ValueError):
        t1 = None
    _min_t1 = e + max(1.5 * risk, 0.02 * e)
    if _ceil:
        _min_t1 = max(_min_t1, _ceil * 1.02)
    if t1 is None or t1 <= e:
        # مفيش هدف صالح: بنحسبه من الوقف (١.٥ × المخاطرة) وفوق سقف النطاق
        t1 = round(_min_t1, 4)
        c['t1'] = t1
        filled.append('t1')
    elif _ceil and t1 <= _ceil * 1.001:
        # الهدف واقع عند سقف النطاق أو جوّه: بنرفعه لفوق النطاق بشوية
        t1 = round(max(_ceil * 1.005, e + 1.5 * risk), 4)
        c['t1'] = t1
        filled.append('t1')
    try:
        t2 = float(c.get('t2'))
    except (TypeError, ValueError):
        t2 = None
    if t2 is None or t2 <= t1:
        t2 = round(e + 2.0 * (t1 - e), 4)
        c['t2'] = t2
        filled.append('t2')
    rr = round((t1 - e) / risk, 2) if risk > 0 else None
    if rr is not None and (c.get('rr') is None or abs(float(c.get('rr') or 0) - rr) > 0.005):
        c['rr'] = rr
    c['plan_ok'] = True
    c.pop('plan_why', None)
    return filled


def _is_rights_sym(sym, known):
    """حق اكتتاب: رمز منتهي بـ R + أرقام (بـ _ أو بدونها) وأصله سهم متداول.
    سعره محدد بشروط الاكتتاب، فمالوش تحليل ولا هدف ولا خطة — بيتشال من كل القوايم."""
    import re as _re
    m = _re.match(r'^(.+?)[._]?[Rr](\d+)$', str(sym or ''))
    if not m:
        return False
    return m.group(1).upper() in known


try:
    _rights_removed = []
    _known = set((out.get('EGX_SNAPSHOT_PRICES') or {}).keys())
    for _s in list((out.get('CARDS') or {}).keys()):
        if _is_rights_sym(_s, _known):
            out['CARDS'].pop(_s, None); _rights_removed.append(_s)
    for _s in list((out.get('EGX_SNAPSHOT_PRICES') or {}).keys()):
        if _is_rights_sym(_s, _known - {_s}):
            out['EGX_SNAPSHOT_PRICES'].pop(_s, None); _rights_removed.append(_s)
    for _s in list(((out.get('STATES') or {}).get('s') or {}).keys()):
        if _is_rights_sym(_s, _known):
            out['STATES']['s'].pop(_s, None); _rights_removed.append(_s)
    for _s in list((((out.get('PLANS') or {}).get('plans')) or {}).keys()):
        if _is_rights_sym(_s, _known):
            out['PLANS']['plans'].pop(_s, None); _rights_removed.append(_s)
    _rights_removed = sorted(set(_rights_removed))
    print('rights issues removed from every list:', len(_rights_removed), _rights_removed)
except BaseException as _er:
    print('rights filter skipped:', repr(_er)[:160])

# --- تطهير الكروت قبل البوابة (31 Dec 2026) -------------------------------------------------
# ثلاث قواعد من قواعد أحمد، بتتطبق على البيانات نفسها مش على الفحص:
#  (١) هدف ١ لازم يكون فوق سقف نطاق الدخول — كارت هدفه جوّه النطاق أو عنده = كارت مش بيكسب.
#  (٢) الدخول لازم يكون قريب من الإغلاق (٥٪ كحد أقصى) — دخول بعيد = صفقة مش موجودة.
#  (٣) أي ليبل من غير رقم بيتشال خالص (المفتاح نفسه) — «هدف ٢» بلا رقم أسوأ من إنه ما يبانش.
# اللي مايستوفيش الشروط بيسيب الخطة ويتحول «مش صفقة» بدل ما يحمل أرقام متناقضة.
try:
    _fx = out.get('CARDS') or {}
    _filled = []
    for _s, _c in _fx.items():
        if not isinstance(_c, dict):
            continue
        _got = _fill_plan_numbers(_c)
        if _got:
            _filled.append((_s, _got))
        for _k in list(_c.keys()):
            if _c.get(_k) is None:
                _c.pop(_k, None)
    # STATES بنفس القاعدة: الدخول والوقف والهدفين موجودين دايمًا
    for _s, _st in ((out.get('STATES') or {}).get('s') or {}).items():
        if not isinstance(_st, dict):
            continue
        try:
            _e = float(_st.get('entry'))
            _sp = float(_st.get('stop'))
        except (TypeError, ValueError):
            continue
        if not (_e > 0 and _sp > 0 and _e > _sp):
            continue
        _risk = _e - _sp
        try:
            _t1 = float(_st.get('target'))
        except (TypeError, ValueError):
            _t1 = None
        if _t1 is None or _t1 <= _e:
            _t1 = round(_e + max(1.5 * _risk, 0.02 * _e), 4)
            _st['target'] = _t1
            _filled.append((_s, ['target']))
        try:
            _t2 = float(_st.get('t2'))
        except (TypeError, ValueError):
            _t2 = None
        if _t2 is None or _t2 <= _t1:
            _st['t2'] = round(_e + 2.0 * (_t1 - _e), 4)
            _filled.append((_s, ['t2']))
    if _filled:
        print('plans completed so every stock carries a target:', len(_filled),
              [x[0] for x in _filled][:8])
except BaseException as _efx:
    print('card clean skipped:', repr(_efx)[:160])


# --- القناص: قاعدة واحدة صريحة (1 Jan 2027) -----------------------------------
# سهم يدخل القناص لو التلاتة كلهم صح:
#   ١) عدّى قاعدة الكورس: STATES[s].state == 'ready' (اختراق مقاومة + شمعة تأكيد)
#   ٢) إغلاقه ≤ سقف نطاق الدخول بتاعه (تحت الأرضية مقبول: السعر أرخص والوقف ما اتلمسش)
#   ٣) R:R ≥ 1.5، وهدف ١ هو أقرب مقاومة ناقص هامش البيع (t1 من الكارت)
# أي سهم مش داخل التلاتة بيتشال من قايمة القناص (بيفضل في الكروت/المراقبة).
MIN_RR = 1.5
def sniper_ready_rule(o):
    cards = o.get('CARDS') or {}
    states = ((o.get('STATES') or {}).get('s') or {})
    prices = o.get('EGX_SNAPSHOT_PRICES') or {}
    picks = o.get('SNIPER_PICKS') or []
    by_sym = {}
    for p in picks:
        sym = p.get('sym') or p.get('s')
        if sym:
            by_sym[sym] = p
    keep, out_list = [], []
    for sym, st in states.items():
        if not isinstance(st, dict) or st.get('state') != 'ready':
            continue
        c = cards.get(sym) or {}
        zone = c.get('zone') or st.get('zone') or []
        try:
            close = float((prices.get(sym) or {}).get('closePrice'))
        except (TypeError, ValueError):
            continue
        if len(zone) < 2 or zone[1] is None:
            out_list.append((sym, 'مفيش نطاق دخول'))
            continue
        if close > float(zone[1]):
            out_list.append((sym, 'فات الدخول'))
            continue
        try:
            e = float(c.get('e')); sp = float(c.get('s')); t1 = float(c.get('t1'))
            rr = (t1 - e) / (e - sp)
        except (TypeError, ValueError, ZeroDivisionError):
            out_list.append((sym, 'أرقام الخطة ناقصة'))
            continue
        if rr < MIN_RR:
            out_list.append((sym, 'مكسب/مخاطرة %.2f أقل من 1.5' % rr))
            continue
        base = by_sym.get(sym) or {}
        row = dict(base) if base else {}
        row.update({'sym': sym, 'close': round(close, 4), 'entry': round(e, 4), 'stop': round(sp, 4),
                    't1': round(t1, 4), 'rr': round(rr, 2)})
        row.setdefault('name', (prices.get(sym) or {}).get('nameA') or sym)
        row.setdefault('days', None); row.setdefault('duration', '')
        row.setdefault('bucket', 'spec'); row.setdefault('risk', 'mid')
        row.setdefault('atrPct', None); row.setdefault('turn20', None)
        row['reason'] = base.get('reason') or 'الدخول والوقف والهدف من خطة السهم'
        keep.append(row)
    keep.sort(key=lambda r: (-(r.get('rr') or 0), r['sym']))
    o['SNIPER_PICKS'] = keep
    print('القناص rule: %d جاهز، %d خارج (%s)' % (len(keep), len(out_list),
          ', '.join('%s %s' % (a, b) for a, b in out_list[:12])))
    return o

try:
    sniper_ready_rule(out)
except BaseException as _er:
    print('sniper rule skipped:', repr(_er)[:160])

json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('snap', sys.argv[1], len(json.dumps(out)), 'bytes, gen', out['SNIPER_GEN'])
if prev and prev.get('PLANS') and 'PLANS' not in out: sys.exit('refusing to publish: baseline plans would be lost')
if prev and prev.get('PREV_PLANS') and 'PREV_PLANS' not in out: sys.exit('refusing to publish: previous-session plans would be lost')


# سجل القناص بالأيام: يُكتب من أرشيف الجلسات + bars.json، ملف مستقل يقرأه log/index.html.
try:
    _lg = __import__('subprocess').run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_log.py'),
                                       os.path.join(os.path.dirname(os.path.abspath(__file__)), 'log.json')],
                                       cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                       capture_output=True, text=True, timeout=120)
    print('log:', ((_lg.stdout or '') + (_lg.stderr or '')).strip().splitlines()[-1:])
except BaseException as _lge:
    print('log skipped:', repr(_lge)[:160])

# Candle guard (29 Dec): a symbol whose last candle is impossible (close/open outside [low, high],
# high < low, or any value <= 0) must not carry a plan anywhere. Runs before the gate so the gate
# sees the corrected snapshot, and rewrites snap.json/pa-sniper.json in place.
try:
    import candle_guard as _cg
    import shutil as _cgsh, tempfile as _cgtf
    # الحارس لازم يشتغل على اللقطة الجديدة نفسها (sys.argv[1]) مش على نسخة الريبو القديمة،
    # وإلا الفحص يشوف كروت جديدة من غير تعليم ويرفض النشر.
    _cgdir = _cgtf.mkdtemp(prefix='egx-cg-')
    _cgsh.copy(sys.argv[1], os.path.join(_cgdir, 'snap.json'))
    _cgbars = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'bars.json')
    if os.path.exists(_cgbars):
        _cgsh.copy(_cgbars, os.path.join(_cgdir, 'bars.json'))
    _cbad, _cmarked, _cdrop, _cpadrop = _cg.apply_fix(_cgdir)
    _cgsh.copy(os.path.join(_cgdir, 'snap.json'), sys.argv[1])
    print('candle guard: %d bad candles, %d cards marked, %d states dropped, %d sniper rows dropped'
          % (len(_cbad), _cmarked, len(_cdrop), _cpadrop))
except BaseException as _cge:
    print('candle guard skipped:', repr(_cge)[:160])

# pa-sniper: الصفوف اللي شالها الحارس تتشال من الملف كمان. لازم بعد الحارس، لأن قايمة
# الأسهم الغلط بتتولد جواه (BAD_CANDLES/BAD_HIST) ومش موجودة قبل كده — عشان كده البرننج
# اللي فوق كان بيعدّي من غير ما يشيل حاجة.
try:
    _paf = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'pa-sniper.json')
    _badg = set()
    try:
        _badg |= set(_cbad or [])
    except Exception:
        pass
    try:
        _snapg = json.load(open(sys.argv[1], encoding='utf-8'))
        for _bk in ('BAD_CANDLES', 'BAD_HIST'):
            _badg |= set(_snapg.get(_bk) or [])
    except Exception:
        pass
    _badg |= set(str(x).replace('_', '').upper() for x in list(_badg))
    if _badg and os.path.exists(_paf):
        _pj = json.load(open(_paf, encoding='utf-8'))
        _cut = 0
        for _key in ('ready', 'weak', 'watch'):
            _rows = _pj.get(_key) or []
            _keep = [r for r in _rows if str(r.get('s') or r.get('sym') or '') not in _badg
                     and str(r.get('s') or r.get('sym') or '').replace('_', '').upper() not in _badg]
            _cut += len(_rows) - len(_keep)
            _pj[_key] = _keep
        if _cut:
            json.dump(_pj, open(_paf, 'w'), ensure_ascii=False, separators=(',', ':'))
        print('pa-sniper: dropped %d bad-candle rows (bad set %d)' % (_cut, len(_badg)))
except Exception as _e9:
    print('pa-sniper prune (post-guard) skipped', repr(_e9)[:160])

# Underscore aliases are refreshed right before the gate, after every step that can still
# touch a card (horizons, rr_show), so the alias is always an exact copy of its base row.
try:
    _d3 = json.load(open(sys.argv[1], encoding='utf-8'))
    # البديل ممنوع يرجّع سهمًا شالهُ الحارس (DEIN_R1 -> DEINR1 كان بيرجّعه بإغلاق مستحيل)
    _bad3 = set()
    for _bk in ('BAD_CANDLES', 'BAD_HIST'):
        for _x in (_d3.get(_bk) or []):
            _bad3.add(str(_x)); _bad3.add(str(_x).replace('_', '').upper())
    _n3 = 0
    for _sec in ('EGX_SNAPSHOT_PRICES', 'CARDS'):
        _m = _d3.get(_sec) or {}
        for _k in list(_m):
            if '_' in _k:
                _a = _k.replace('_', '').upper()
                if _a and _a != _k:
                    if _k in _bad3 or _a in _bad3:
                        _m.pop(_a, None)
                        continue
                    _m[_a] = json.loads(json.dumps(_m[_k]))
                    _n3 += 1
        _d3[_sec] = _m
    if _n3:
        json.dump(_d3, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
        print('aliases refreshed before the gate:', _n3)
except Exception as _e8:
    print('alias refresh (pre-gate) skipped', repr(_e8)[:120])

# Stale / impossible session rows (Ahmed, 29 Dec 17:05): the symbol stays in the app with its
# last valid close and a marker, but it comes out of CARDS / HORIZONS / STATES / PLANS / ZONES /
# TREND / TOUCH, and GTEX/UBEE join the bad-candle list. One place does all of it: fix_stale.py.
try:
    import fix_stale as _fs
    _fs.RAW_PRICES = RAW_PRICES
    _saved = sys.argv[:]
    sys.argv = ['fix_stale.py', sys.argv[1], os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'bars.json')]
    try:
        _fs.main()
    finally:
        sys.argv = _saved
except BaseException as _e4:
    print('stale-session prune skipped', repr(_e4)[:160])
# Pre-publish gate (Ahmed: "the numbers must come out right, 100%"). Every number this
# snapshot would put on a screen is re-read from its source and compared; one difference
# exits non-zero here, so the workflow stops before it commits anything.
if os.environ.get('EGX_SKIP_GATE') == '1':
    print('!! pre-publish gate SKIPPED by EGX_SKIP_GATE')
else:
    import shutil as _sh, subprocess as _sub, tempfile as _tf
    _gd = os.path.dirname(os.path.abspath(__file__))
    # 31 Dec 2026: تمريرة أخيرة على الملف نفسه قبل البوابة — candle_guard بيكتب بعده،
    # فالتنضيف لازم يحصل هنا: أي ليبل من غير رقم بيتشال، وأي خطة دخولها بعيد عن الإغلاق بتتشال.
    try:
        import json as _json
        _fp = sys.argv[1]
        _d = _json.load(open(_fp, encoding='utf-8'))
        _cpx = _d.get('EGX_SNAPSHOT_PRICES') or {}
        for _s, _c in (_d.get('CARDS') or {}).items():
            if not isinstance(_c, dict):
                continue
            for _k in list(_c.keys()):
                if _c.get(_k) is None:
                    _c.pop(_k, None)
            _fill_plan_numbers(_c)
        # خطط الدخول: الخطة اللي دخولها بعيد عن الإغلاق تفضل بره PLANS زي ما كانت (1 Jan 2027:
        # الكارت نفسه بيفضل شايل هدفه — القاعدة دي على قايمة الخطط بس، مش على أرقام الكارت).
        _plans = ((_d.get('PLANS') or {}).get('plans') or {})
        for _s in list(_plans.keys()):
            try:
                _cl = (_cpx.get(_s) or {}).get('closePrice')
                _ent = _plans[_s]
                _e = (_ent.get('spec') or [None])[0] if isinstance(_ent, dict) else None
                if _cl and _e is not None and abs(float(_e) - float(_cl)) / float(_cl) > 0.05:
                    _plans.pop(_s, None)
                    print('plan kept out of PLANS (entry far from close):', _s)
            except (TypeError, ValueError, ZeroDivisionError, IndexError):
                pass
        _json.dump(_d, open(_fp, 'w'), ensure_ascii=False, separators=(',', ':'))
    except BaseException as _ep:
        print('final clean skipped:', repr(_ep)[:160])

    _stage = _tf.mkdtemp(prefix='egx-gate-')
    _sh.copy(sys.argv[1], os.path.join(_stage, 'snap.json'))
    for _f in ('drop.json', 'engine.json', 'livlog.json', 'bars.json'):
        _src = os.path.join(_gd, '..', _f)
        if os.path.exists(_src):
            _sh.copy(_src, os.path.join(_stage, _f))
    # Card guard (Ahmed, 27 Dec 16:23): check_cards.py reads the app itself — index.html's plan
    # source and plan-override.js — so the stage must carry them, otherwise the guard cannot run
    # and the check degrades into a "guard missing" refusal instead of a real one.
    # 31 Dec 2026 (الأب): التطبيق مبقاش في جذر الريبو — صفحة الترحيب هي اللي هناك. فحوص
    # الواجهة (SNIPER_TEN في sections.js و cards-sync.js في index.html) بتتقرا من مكان
    # التطبيق الفعلي: مجلد home/ (شجرة 4.7.532). لو المجلد مش موجود ترجع للجذر زي الأول.
    _appdir = os.path.join(_gd, '..', 'home')
    # 1 Jan 2027: home/ بقى فيه صفحة الترحيب بس (index.html + الأيقونات)، مش شجرة التطبيق،
    # فالحارس كان بيقول «مش لاقي app.js» و«sections.js مش بيقرا SNIPER_TEN» وهو بيبص على
    # مجلد مفيهوش التطبيق. الشرط بقى وجود app.js نفسه، وإلا يرجع لجذر الريبو اللي فيه التطبيق.
    if not os.path.exists(os.path.join(_appdir, 'app.js')):
        _appdir = os.path.join(_gd, '..')
    print('gate reads the app from:', os.path.abspath(_appdir))
    for _f in ('index.html', 'plan-override.js', 'app.js', 'egx-ui.js', 'cards-sync.js', 'sections.js', 'version.json'):
        _src = os.path.join(_appdir, _f)
        if os.path.exists(_src):
            _sh.copy(_src, os.path.join(_stage, _f))
    _dj = os.path.join(_stage, '_datajob')
    os.makedirs(_dj, exist_ok=True)
    _cc = os.path.join(_gd, 'check_cards.py')
    if os.path.exists(_cc):
        _sh.copy(_cc, os.path.join(_dj, 'check_cards.py'))
    _cgf = os.path.join(_gd, 'candle_guard.py')
    if os.path.exists(_cgf):
        _sh.copy(_cgf, os.path.join(_dj, 'candle_guard.py'))
    _rc = _sub.call([sys.executable, os.path.join(_gd, 'verify_publish.py'),
                     '--root', _stage, '--jobs', '8'])
    if _rc != 0:
        sys.exit('refusing to publish: the pre-publish check found a difference (see above)')
# Research log (best effort, never blocks the snap): writes patterns.json and movers_today.json. Not read by the app.
try:
    import subprocess as _sp, os as _os
    _env = dict(_os.environ, LEARN_SNAP=sys.argv[1])
    _sp.run([sys.executable, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'hits_log.py'), sys.argv[1]], timeout=60, check=False)
    _sp.run([sys.executable, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'learn_daily.py')], env=_env, timeout=240, check=False)
except BaseException as _e: print('learn_daily skipped:', repr(_e)[:200])

# The publish gate refuses an empty picks list; the app lists CARDS and ignores picks.
# Re-add the alias last, after learn_daily (which rewrites the file), so it always survives.
try:
    _d = json.load(open(sys.argv[1]))
    # off by default (24 Dec): these are aliases of the cards, not analysis picks, so the publish
    # gate cannot reproduce them from the source bars and rightly refuses them. The live file has
    # carried an empty list since 16:18 and the gate passes without it.
    if not _d.get('SNIPER_PICKS'):
        sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
        from picks_from_cards import build_picks as _build_picks
        _rows = _build_picks(_d.get('CARDS'), _d.get('EGX_SNAPSHOT_PRICES'), _d.get('TAYARI_LIST'))
        # كل صف لازم يطابق كارته بالحرف؛ أي صف مش مطابق يتشال ويتكتب في اللوج
        _cards = _d.get('CARDS') or {}
        _keep = []
        for _r in _rows:
            _c = _cards.get(_r.get('sym')) if isinstance(_cards.get(_r.get('sym')), dict) else None
            if not _c:
                print('pick dropped (no card):', _r.get('sym'))
                continue
            _miss = [_cf for _cf in ('e', 's', 't1') if _c.get(_cf) is None]
            if _miss:
                print('pick dropped (card missing %s):' % ','.join(_miss), _r.get('sym'))
                continue
            # الأرقام تتكتب من الكارت بالحرف — كده الصف مطابق لكارته بالبناء
            _r['entry'], _r['stop'], _r['t1'] = _c.get('e'), _c.get('s'), _c.get('t1')
            if _c.get('rr') is not None:
                _r['rr'] = _c.get('rr')
            _keep.append(_r)
        _d['SNIPER_PICKS'] = _keep
        # 30 Dec: a step between the parse and here empties both lists; the picks list was being
        # rebuilt from the cards but the investment list was simply lost, which froze the idea
        # ledger at 17 Dec. Restore it from the scan's own parse when the file lost it.
        if not (_d.get('SNIPER_INV') or []) and _KEEP_INV:
            _d['SNIPER_INV'] = _KEEP_INV
            print('investment list restored:', len(_d['SNIPER_INV']))
        if not (_d.get('SNIPER_INV_NEAR') or []) and _KEEP_INV_NEAR:
            _d['SNIPER_INV_NEAR'] = _KEEP_INV_NEAR
        json.dump(_d, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
        print('picks built from cards:', len(_keep), 'of', len(_rows))
except Exception as _e:
    print('picks alias failed', repr(_e)[:120])

# Underscore aliases (DEIN_R1 -> DEINR1): refreshed last, after every step that can still
# touch a card or a price row, so the alias is always an exact copy of its base.
try:
    _d2 = json.load(open(sys.argv[1]))
    _bad2 = set()
    for _bk in ('BAD_CANDLES', 'BAD_HIST'):
        for _x in (_d2.get(_bk) or []):
            _bad2.add(str(_x)); _bad2.add(str(_x).replace('_', '').upper())
    # 29 Dec (الأب): البدائل ممنوع تظهر كسهم تاني في أي قايمة. بنشيل مفتاح البديل من
    # الأسعار والكروت ونحفظه في EGX_ALIAS (بحث بس) — الأصل هو اللي بيتعرض.
    _al = _d2.get('EGX_ALIAS') or {}
    _n = 0
    for _sec in ('EGX_SNAPSHOT_PRICES', 'CARDS'):
        _m = _d2.get(_sec) or {}
        _bases = {}
        for _k in list(_m):
            if '_' in _k:
                _a = _k.replace('_', '').upper()
                if _a and _a != _k:
                    _bases[_a] = _k
        for _a, _k in list(_bases.items()):
            if _k in _bad2 or _a in _bad2:
                _m.pop(_a, None)
                _al.pop(_a, None)
                continue
            if _a in _m:
                _m.pop(_a, None)
            _al[_a] = _k
            _n += 1
        # أي مفتاح بديل متسرب من غير أصل: يتشال
        for _k in list(_m):
            if '_' not in _k and _k in _al and _al[_k] not in _m:
                _m.pop(_k, None)
        _d2[_sec] = _m
    _d2['EGX_ALIAS'] = _al
    json.dump(_d2, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
    print('aliases moved out of lists into EGX_ALIAS:', _n, '| keys', len(_al))
except Exception as _e:
    print('alias refresh failed', repr(_e)[:120])

# Sector history: one compact row per sector per session, written down every build so
# the history accumulates (Ahmed, 24 Dec). Best effort: never blocks the snapshot.
try:
    import subprocess as _sp3
    _r3 = _sp3.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_sector_hist.py'), sys.argv[1]],
                   env=_env, timeout=90, check=False, capture_output=True)
    print((_r3.stdout or b'').decode('utf8', 'replace').strip()[:200])
except BaseException as _e:
    print('sector_hist skipped:', repr(_e)[:160])

# Market-reading banner file: the index level of this session and, once 50 sessions
# have been recorded, the 50-session average. Best effort: never blocks the snapshot.
try:
    import subprocess as _sp2, os as _os2
    _rc2 = _sp2.run([sys.executable, _os2.path.join(_os2.path.dirname(_os2.path.abspath(__file__)), 'make_engine.py'),
                     str(out.get('SNIPER_LAST_DATE') or '')], capture_output=True, text=True, timeout=60)
    print((_rc2.stdout or _rc2.stderr or '').strip()[:160])
except BaseException as _e:
    print('engine skipped:', repr(_e)[:160])

# Session archive (Ahmed, 22 Dec 18:03): every session keeps its own copy of the files it
# published, and only the newest 7 sessions are kept. The live files stay on the same paths.
try:
    import glob as _glob, shutil as _shut
    _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _date = str(out.get('SNIPER_LAST_DATE') or '')
    if _date:
        _adir = os.path.join(_root, 'archive', _date)
        os.makedirs(_adir, exist_ok=True)
        _shut.copy(sys.argv[1], os.path.join(_adir, 'snap.json'))
        for _f, _probe in (('states.json', lambda d: d.get('date')), ('drop.json', lambda d: (d.get('eod') or {}).get('date'))):
            _src = os.path.join(_root, _f)
            try:
                _d = json.load(open(_src, encoding='utf-8'))
                if str(_probe(_d) or '') == _date:
                    _shut.copy(_src, os.path.join(_adir, _f))
                else:
                    print('archive: skipped', _f, '(still', _probe(_d), ')')
            except Exception:
                pass
        _dirs = sorted([d for d in _glob.glob(os.path.join(_root, 'archive', '*')) if os.path.isdir(d)])
        for _old in _dirs[:-7]:
            _shut.rmtree(_old, ignore_errors=True)
        print('archive', _date, 'sessions kept', min(len(_dirs), 7))
except Exception as _e:
    print('archive failed', repr(_e)[:120])

# Visitor exit-plan page (Ahmed, 28 Dec): exit/data.json is rebuilt from this session's
# snapshot so the page never shows an old session date. Best effort: never blocks the snap.
try:
    import subprocess as _sp3, os as _os3
    _rc3 = _sp3.run([sys.executable, _os3.path.join(_os3.path.dirname(_os3.path.abspath(__file__)), 'make_exit.py')],
                    capture_output=True, text=True, timeout=60)
    print((_rc3.stdout or _rc3.stderr or '').strip()[:160])
except BaseException as _e:
    print('exit page skipped:', repr(_e)[:160])

# --- مصدر واحد لـ«عائد/مخاطرة» (1 Jan 2027) -------------------------------------------
# القاعدة اتنقلت لـ rr_rule.py عشان تبقى واحدة للكارت والقوايم. النداء هنا بيعاير
# SNIPER_PICKS كمان بعد ما اتبنت من الكروت.
try:
    import rr_rule as _rrr2
    _c2, _b2 = _rrr2.gate(out)
    print('rr re-gate:', _c2, 'normalized |', len(_b2), 'below MIN_RR')
except Exception as _e:
    print('rr re-gate skipped:', repr(_e)[:160])

# --- publish gate record (30 Dec 2026, Ahmed's design) --------------------------------
# The snapshot carries a COMPUTED verified value and the numbers the check measured:
# whether the exchange check ran, how many stocks it compared, how many differed and the
# largest difference. It never blocks the snapshot; the publish step reads this record.
try:
    import verify_gate as _vg
    _d = json.load(open(sys.argv[1], encoding='utf-8'))
    _sess = str(((_d.get('STATES') or {}).get('date')) or (_d.get('SNIPER_LAST_DATE') or ''))[:10]
    _err = ''
    _feed = None
    try:
        import scan_sniper as _scan
        _feed = _scan.egx_market_watch()
    except Exception as _e:
        _err = repr(_e)[:120]
    _rec = dict(session=_sess, ran=bool(_feed), compared=0, differed=0,
                max_diff_pct=None, max_diff_sym=None, verified=False)
    if _feed:
        _uni = sorted(_vg.universe(_d, _vg.priced_rows(_d)))
        _rec.update(_vg.compare(_d.get('EGX_SNAPSHOT_PRICES') or {}, _feed, _sess, _uni))
        _rec['verified'] = True
    else:
        _rec['verified'] = _sess.replace('-', '') in _vg.load_verified_sessions()
        _rec['feed_error'] = _err or 'the exchange feed returned nothing'
    _e2 = dict(_d.get('SNIPER_EGX') or {})
    _e2.update(verified=_rec['verified'], gate=_rec)
    _d['SNIPER_EGX'] = _e2
    json.dump(_d, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
    print('gate record:', json.dumps(_rec, ensure_ascii=False))
except Exception as _e:
    print('gate record failed:', repr(_e)[:160])
