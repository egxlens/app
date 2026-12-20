"""توصيات امبارح: يجمد أرقام التوصية وقتها ويحسب النتيجة من حركة السهم بعدها."""
import json, os, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)

def load_frozen():
    return json.load(open(os.path.join(BASE, 'yday_picks.json'), encoding='utf-8'))

def sessions_after(sym, day):
    p = os.path.join(ROOT, 'hist', sym + '.json')
    if not os.path.exists(p):
        return []
    f = json.load(open(p, encoding='utf-8'))
    out = []
    for s in f.get('sessions') or []:
        if s.get('date', '') > day:
            out.append(s)
    return out

def build():
    fr = load_frozen()
    day = fr['date']
    rows = []
    for p in fr['picks']:
        ss = sessions_after(p['sym'], day)
        hi = max([s['high'] for s in ss], default=None)
        lo = min([s['low'] for s in ss], default=None)
        last = ss[-1]['close'] if ss else None
        t1, stop, entry = p.get('t1'), p.get('stop'), p.get('entry')
        if t1 and hi is not None and hi >= t1:
            st = 'target'
        elif stop and lo is not None and lo <= stop:
            st = 'stop'
        else:
            st = 'open'
        pct = None
        if last is not None and entry:
            pct = round((last - entry) / entry * 100.0, 2)
        rows.append({
            'sym': p['sym'], 'name': p.get('name', ''), 'entry': entry,
            't1': t1, 't2': p.get('t2'), 'stop': stop,
            'last': last, 'pct': pct, 'status': st,
            'last_date': ss[-1]['date'] if ss else None,
        })
    out = {'date': day, 'asof': max([r['last_date'] for r in rows if r['last_date']] or [day]), 'rows': rows}
    json.dump(out, open(os.path.join(BASE, 'yday.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # انشر في snap.json
    sp = os.path.join(ROOT, 'snap.json')
    snap = json.load(open(sp, encoding='utf-8'))
    snap['YDAY'] = out
    json.dump(snap, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    return out

if __name__ == '__main__':
    o = build()
    from collections import Counter
    c = Counter(r['status'] for r in o['rows'])
    print('yday', o['date'], 'asof', o['asof'], dict(c))
    for r in o['rows'][:4]:
        print(r['sym'], r['entry'], r['t1'], r['stop'], r['last'], r['pct'], r['status'])
