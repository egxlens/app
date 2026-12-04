#!/usr/bin/env python3
"""src/sniper.ts -> snap.json (the same data the app bakes). usage: make_snap.py <out.json>"""
import json, os, re, sys
src = open(os.environ.get('EGX_SNIPER_TS', '/downloads/proj/src/sniper.ts'), encoding='utf-8').read()
names = ['SNIPER_GEN','SNIPER_AT','SNIPER_LAST_DATE','SNIPER_SOURCE_LABEL','SNIPER_TECHNICAL_DATE','EGX_SNAPSHOT_MOVERS','EGX_SNAPSHOT_PRICES',
         'SNIPER_PICKS','SNIPER_INV','SNIPER_INV_NEAR','SNIPER_UNIVERSE','TAYARI_LIST','SNIPER_EGX','OWN_HIST']
out = {'v': 1}
for n in names:
    m = re.search(r'^export (?:const|let) %s(?::[^=]+)? = (.*?);\n\s*(?=export |//|\Z)' % n, src, re.M | re.S)
    if not m:
        if n == 'OWN_HIST': out[n] = {}; continue
        sys.exit('missing ' + n)
    out[n] = json.loads(m.group(1))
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
        if len(_pl) >= 50:
            out['PLANS'] = {'date': out['SNIPER_LAST_DATE'], 'at': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'plans': _pl}
    except Exception: pass
# Same session again (retry/rerun): keep the first frozen baseline untouched; never overwrite it or rotate it.
if 'PLANS' in out and prev and prev.get('PLANS') and prev['PLANS'].get('date') == out['SNIPER_LAST_DATE']:
    out['PLANS'] = prev['PLANS']
if 'PLANS' in out and prev and prev.get('PLANS') and prev['PLANS'].get('date') and prev['PLANS']['date'] < out['SNIPER_LAST_DATE']:
    out['PREV_PLANS'] = prev['PLANS']
elif prev and prev.get('PREV_PLANS'):
    out['PREV_PLANS'] = prev['PREV_PLANS']
if 'PLANS' not in out and prev and prev.get('PLANS'): out['PLANS'] = prev['PLANS']

try:  # entry zones written by the scan next to sniper.ts; kept only when they belong to the same session
    _zj = os.path.join(os.path.dirname(os.environ.get('EGX_SNIPER_TS', '/downloads/proj/src/sniper.ts')), 'zones.json')
    if os.path.exists(_zj):
        _z = json.load(open(_zj))
        if _z.get('date') == out['SNIPER_LAST_DATE'] and len(_z.get('z') or {}) >= 30: out['ZONES'] = _z
except Exception as _e: print('zones skipped:', _e)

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
# Accumulation list: the investable bucket only, one machine-readable block so an alert can fire when a stock enters its zone.
# price = the row's close (the same number the app shows). Zone = support +-: lo = sup*0.995, hi = sup*1.02.
# INV picks sit on their support (entry). NEAR rows are above it by distPct, so sup = close/(1+distPct/100).
try:
    _rows = []
    for _x in (out.get('SNIPER_INV') or []):
        _p = _x.get('close'); _sup = _x.get('entry') or _p
        if not all(isinstance(v, (int, float)) and v > 0 for v in (_p, _sup)): continue
        _rows.append((_x.get('sym'), _p, _sup, 'inv'))
    for _x in (out.get('SNIPER_INV_NEAR') or []):
        _p = _x.get('close'); _d = _x.get('distPct')
        if not isinstance(_p, (int, float)) or _p <= 0: continue
        _sup = round(_p / (1 + _d / 100.0), 4) if isinstance(_d, (int, float)) and _d > 0 else None
        _rows.append((_x.get('sym'), _p, _sup, 'near'))
    _list = []
    for _sym, _p, _sup, _tag in _rows:
        if not _sup:
            _list.append({'sym': _sym, 'zone_low': None, 'zone_high': None, 'price': _p,
                          'state': 'near', 'need_down_pct': None, 'src': _tag}); continue
        _lo = round(_sup * 0.995, 4); _hi = round(_sup * 1.02, 4)
        _need = 0.0 if _p <= _hi else round((_p - _hi) / _p * 100, 1)
        _st = 'in_zone' if _p <= _hi else ('near' if _need <= 12 else 'far')
        _list.append({'sym': _sym, 'zone_low': _lo, 'zone_high': _hi, 'price': _p,
                      'state': _st, 'need_down_pct': _need, 'src': _tag})
    _list.sort(key=lambda r: (0 if r['state'] == 'in_zone' else 1, r['need_down_pct'] if r['need_down_pct'] is not None else 99))
    out['ACCUM'] = {'date': out['SNIPER_LAST_DATE'],
                    'signals': [r for r in _list if r['state'] == 'in_zone'],
                    'list': _list}
    print('accum:', len(_list), 'in zone', len(out['ACCUM']['signals']))
except Exception as _e:
    print('accum skipped:', repr(_e)[:160])
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('snap', sys.argv[1], len(json.dumps(out)), 'bytes, gen', out['SNIPER_GEN'])
if prev and prev.get('PLANS') and 'PLANS' not in out: sys.exit('refusing to publish: baseline plans would be lost')
if prev and prev.get('PREV_PLANS') and 'PREV_PLANS' not in out: sys.exit('refusing to publish: previous-session plans would be lost')
# Research log (best effort, never blocks the snap): writes patterns.json and movers_today.json. Not read by the app.
try:
    import subprocess as _sp, os as _os
    _env = dict(_os.environ, LEARN_SNAP=sys.argv[1])
    _sp.run([sys.executable, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'hits_log.py'), sys.argv[1]], timeout=60, check=False)
    _sp.run([sys.executable, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'learn_daily.py')], env=_env, timeout=240, check=False)
except BaseException as _e: print('learn_daily skipped:', repr(_e)[:200])
