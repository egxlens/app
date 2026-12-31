# -*- coding: utf-8 -*-
"""Rebuild only LEADERS in snap.json: every passing name per sector + rank fields."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk as R
import leaders as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
snap = json.load(open(os.path.join(ROOT, 'snap.json'), encoding='utf-8'))
bars = json.load(open(os.path.join(ROOT, 'bars.json'), encoding='utf-8')).get('bars') or {}
px = snap['EGX_SNAPSHOT_PRICES']
tayari = set(x.get('sym') for x in (snap.get('TAYARI_LIST') or []) if isinstance(x, dict))
sharia = set(x['s'] for x in json.load(open(os.path.join(ROOT, 'sharia.json'), encoding='utf-8'))['list'])
trend = (snap.get('TREND') or {}).get('t') or {}
zones = (snap.get('ZONES') or {}).get('z') or {}
plans = {}
for k in ('SNIPER_PICKS', 'SNIPER_INV'):
    for it in snap.get(k) or []:
        if isinstance(it, dict) and it.get('sym') and it.get('rr') is not None:
            plans.setdefault(it['sym'], it['rr'])

rows = {}
for sym, row in px.items():
    if not isinstance(row, dict) or not (row.get('closePrice') or 0) > 0:
        continue
    close = float(row['closePrice'])
    b = [(x[0], x[1], x[2], x[3], x[4], x[5]) for x in (bars.get(sym) or [])
         if isinstance(x, list) and len(x) == 6]
    if len(b) < 5:
        rows[sym] = {'atrPct': None, 'risk': None, 'turn20': None, 'flags': ['مفيش بيانات تذبذب'], 'src': None}
        continue
    atr = R._atr(b)
    ap = None if not atr else round(atr / close * 1000) / 10
    ratio = (atr / close) if atr else None
    rk = None if ratio is None else ('low' if ratio < R.ATR_LOW else ('mid' if ratio <= R.ATR_HIGH else 'high'))
    t20 = R._turn20(b, close)
    f = R.flags(close, ap, t20, rk)
    if sym in tayari and 'في قايمة الطياري' not in f:
        f.append('في قايمة الطياري')
    rows[sym] = {'atrPct': ap, 'risk': rk, 'turn20': t20, 'flags': f, 'src': 'bars'}

new = L.build_leaders(px, snap.get('SNIPER_LAST_DATE'), risk=rows, sharia=sharia,
                      trend=trend, zones=zones, plans=plans)
old = snap.get('LEADERS') or {}
old_top = sorted((g['name'], r['sym']) for g in old.get('sectors') or [] for r in g.get('top') or [])
new_top = sorted((g['name'], r['sym']) for g in new['sectors'] for r in g['top'])
print('sectors old/new', len(old.get('sectors') or []), len(new['sectors']))
print('top3 identical:', old_top == new_top)
if old_top != new_top:
    print('  only old:', [x for x in old_top if x not in new_top][:8])
    print('  only new:', [x for x in new_top if x not in old_top][:8])
for g in new['sectors']:
    print('%-26s list=%d leaders=%d dropped=%d' % (g['name'], len(g['list']), len(g['top']), len(g['dropped'])))

snap2 = dict(snap)
snap2['LEADERS'] = new
diff = [k for k in set(snap) | set(snap2) if json.dumps(snap.get(k), sort_keys=True, ensure_ascii=False) != json.dumps(snap2.get(k), sort_keys=True, ensure_ascii=False)]
print('changed keys:', diff)
if diff == ['LEADERS']:
    json.dump(snap2, open(os.path.join(ROOT, 'snap.json.new'), 'w', encoding='utf-8'),
              ensure_ascii=False, separators=(',', ':'))
    print('wrote snap.json.new', os.path.getsize(os.path.join(ROOT, 'snap.json.new')), 'bytes')
else:
    print('REFUSING: unexpected key changes')
