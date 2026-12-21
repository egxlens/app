# -*- coding: utf-8 -*-
"""أرشيف جلسات التوصيات: كل جلسة بأرقامها المجمدة وقتها + النتيجة من حركة السهم بعدها.

- الملفات في _datajob/sessions/<date>.json وبتتكتب مرة واحدة ومش بتتغير بعد كده.
- جلسة النهارده بتتأرشف أول ما الـ snap يتبني (من COURSE_PLANS).
- snap.json بياخد YDAYS = آخر 5 جلسات (الأحدث الأول)، وYDAY = الأحدث (للتوافق).
"""
import json, os, glob

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
ARCH = os.path.join(BASE, 'sessions')
MAX_SESSIONS = 5


def _bars(sym):
    p = os.path.join(ROOT, 'hist', sym + '.json')
    if not os.path.exists(p):
        return []
    try:
        f = json.load(open(p, encoding='utf-8'))
    except Exception:
        return []
    return f.get('sessions') or []


def _num(x):
    try:
        return None if x is None else float(x)
    except Exception:
        return None


def load_archive():
    out = {}
    if not os.path.isdir(ARCH):
        return out
    for fn in sorted(glob.glob(os.path.join(ARCH, '*.json'))):
        try:
            j = json.load(open(fn, encoding='utf-8'))
        except Exception:
            continue
        d = str(j.get('date') or '')[:10]
        if d and j.get('picks'):
            out[d] = j
    return out


def _save(day, picks, src):
    if not os.path.isdir(ARCH):
        os.makedirs(ARCH)
    j = {'date': day, 'source': src, 'picks': picks}
    json.dump(j, open(os.path.join(ARCH, day + '.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    return j


def seed_frozen_yday(arch):
    """جلسة 17 ديسمبر المجمدة (yday_picks.json) لو مش متأرشفة."""
    p = os.path.join(BASE, 'yday_picks.json')
    if not os.path.exists(p):
        return arch
    try:
        fr = json.load(open(p, encoding='utf-8'))
    except Exception:
        return arch
    d = str(fr.get('date') or '')[:10]
    if not d or d in arch:
        return arch
    picks = []
    for x in fr.get('picks') or []:
        picks.append({'sym': x.get('sym'), 'entry': _num(x.get('entry')),
                      't1': _num(x.get('t1')), 't2': _num(x.get('t2')),
                      'stop': _num(x.get('stop'))})
    arch[d] = _save(d, picks, 'frozen')
    return arch


def archive_today(arch, snap):
    """جلسة النهارده من STATES (كروت القناص) — تتكتب مرة واحدة بس."""
    st = (snap.get('STATES') or {}).get('s') or {}
    cp = snap.get('COURSE_PLANS') or {}
    day = str((snap.get('PLANS') or {}).get('date') or snap.get('SNIPER_LAST_DATE') or '')[:10]
    if not day:
        days = [str(v.get('date'))[:10] for v in cp.values() if isinstance(v, dict) and v.get('date')]
        if not days:
            return arch
        day = max(days)
    if day in arch:
        return arch
    picks = []
    for sym, v in st.items():
        if not isinstance(v, dict) or v.get('entry') is None:
            continue
        picks.append({'sym': sym, 'entry': _num(v.get('entry')),
                      't1': _num(v.get('target')), 't2': _num(v.get('t2')),
                      'stop': _num(v.get('stop'))})
    if not picks:
        for sym, v in cp.items():
            if not isinstance(v, dict) or not v.get('entry'):
                continue
            picks.append({'sym': sym, 'entry': _num(v.get('entry')),
                          't1': _num(v.get('target')), 't2': _num(v.get('t2')),
                          'stop': _num(v.get('stop'))})
    if not picks:
        return arch
    picks.sort(key=lambda r: r['sym'])
    arch[day] = _save(day, picks, 'live')
    return arch


def _session_out(j):
    day = j['date']
    rows = []
    for p in j['picks']:
        ss = [s for s in _bars(p['sym']) if str(s.get('date', ''))[:10] > day]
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
        rows.append({'sym': p['sym'], 'entry': entry, 't1': t1, 't2': p.get('t2'),
                     'stop': stop, 'last': last, 'pct': pct, 'status': st,
                     'last_date': str(ss[-1]['date'])[:10] if ss else None})
    asof = max([r['last_date'] for r in rows if r['last_date']] or [day])
    return {'date': day, 'asof': asof, 'rows': rows}


def build(write=True):
    sp = os.path.join(ROOT, 'snap.json')
    snap = json.load(open(sp, encoding='utf-8'))
    arch = load_archive()
    arch = seed_frozen_yday(arch)
    arch = archive_today(arch, snap)
    days = sorted(arch.keys(), reverse=True)[:MAX_SESSIONS]
    out = [_session_out(arch[d]) for d in days]
    if write:
        snap['YDAYS'] = out
        if out:
            done = [x for x in out if x['asof'] and x['asof'] > x['date']]
            snap['YDAY'] = done[0] if done else out[0]
        json.dump(snap, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)
    return out


if __name__ == '__main__':
    o = build()
    for s in o:
        n = {'target': 0, 'open': 0, 'stop': 0}
        for r in s['rows']:
            n[r['status']] = n.get(r['status'], 0) + 1
        print('session', s['date'], 'asof', s['asof'], len(s['rows']), 'syms', n)
