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
keep = ['sym','name','close','entry','stop','t1','rr','duration','bucket','risk']
if prev and prev.get('SNIPER_LAST_DATE') and prev['SNIPER_LAST_DATE'] < out['SNIPER_LAST_DATE'] and prev.get('SNIPER_PICKS'):
    out['PREV_IDEAS'] = {'date': prev['SNIPER_LAST_DATE'], 'picks': [{k: x[k] for k in keep if k in x} for x in prev['SNIPER_PICKS']]}
elif prev and prev.get('PREV_IDEAS') and prev.get('SNIPER_LAST_DATE') == out['SNIPER_LAST_DATE']:
    out['PREV_IDEAS'] = prev['PREV_IDEAS']
elif prev and prev.get('PREV_IDEAS'):
    out['PREV_IDEAS'] = prev['PREV_IDEAS']
def _agg(d):
    r = [v for v in d['EGX_SNAPSHOT_PRICES'].values() if (v.get('trades') or 0) > 0]
    return {'date': d['SNIPER_LAST_DATE'], 'n': len(r), 'shares': sum(v['volume'] for v in r), 'value': round(sum(v['value'] for v in r)), 'trades': sum(v['trades'] for v in r),
            'up': sum(1 for v in r if v['closePrice'] > v['prevClose']), 'dn': sum(1 for v in r if v['closePrice'] < v['prevClose'])}
try:
    if prev and prev.get('SNIPER_LAST_DATE') and prev['SNIPER_LAST_DATE'] < out['SNIPER_LAST_DATE']: out['PREV_MKT'] = _agg(prev)
    elif prev and prev.get('PREV_MKT'): out['PREV_MKT'] = prev['PREV_MKT']
except Exception: pass
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('snap', sys.argv[1], len(json.dumps(out)), 'bytes, gen', out['SNIPER_GEN'])
