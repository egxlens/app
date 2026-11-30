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
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('snap', sys.argv[1], len(json.dumps(out)), 'bytes, gen', out['SNIPER_GEN'])
