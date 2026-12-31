#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Price-action screen (preview only) — the three setups Ahmed named on 28 Dec 2026.

  1) اختراق + شمعة تأكيد          breakout candle above a level, next session confirms
  2) اختراق بشمعة ابتلاعية شرائية  the breakout candle is itself a bullish engulfing
  3) ارتداد من مستوى              pullback to a level, strong bullish candle (or two) off it

All numbers come from lecture3.py (the lecture-3 engine: body/range/wick ratios,
engulfing test, 0.50 body-above-level rule, 0.98 stop, MIN_RR 1.2) — this file only
arranges them into the three named setups. Nothing existing is modified.

usage: pa_setups.py [bars.json] [out.json]
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lecture3 as L3  # noqa: E402

bars_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'bars.json')
out_path = sys.argv[2] if len(sys.argv) > 2 else '/downloads/preview/pa.json'

STOP_BELOW = L3.STOP_BELOW      # 0.98
TOUCH = L3.TOUCH                # 0.01
LEVEL_NEAR = L3.LEVEL_NEAR      # 0.08
MIN_RR = L3.MIN_RR              # 1.2

S1, S2, S3 = 'break_confirm', 'break_engulf', 'level_reversal'
NAMES = {S1: 'اختراق + شمعة تأكيد', S2: 'اختراق بشمعة ابتلاعية شرائية', S3: 'ارتداد من مستوى'}


def load_bars():
    d = json.load(open(bars_path))
    out = {}
    for sym, rows in (d.get('bars') or {}).items():
        seq = []
        for r in rows:
            if not r or len(r) < 5:
                continue
            seq.append(dict(d=str(r[0]), o=float(r[1]), h=float(r[2]),
                            l=float(r[3]), c=float(r[4]), v=float(r[5]) if len(r) > 5 else 0.0))
        out[sym] = seq
    return d.get('date'), out


def names():
    n = {}
    for f in os.listdir(os.path.join(ROOT, 'hist')):
        if not f.endswith('.json'):
            continue
        try:
            j = json.load(open(os.path.join(ROOT, 'hist', f)))
            n[j.get('symbol') or f[:-5]] = j.get('name_ar') or ''
        except Exception:
            pass
    return n


def next_res(bars, entry):
    res = L3.levels(bars, entry)[1]
    above = [r for r in res if r > entry]
    return min(above) if above else None


def card(setup, lvl, entry, stop, target, why, bars, conf=1):
    rr = None
    if target and entry > stop:
        rr = (target - entry) / (entry - stop)
    ready = rr is not None and rr >= MIN_RR and entry > lvl * 1.001 and stop < entry
    if ready:
        reason = ''
    elif target is None or rr is None:
        reason = 'مفيش مقاومة فوق الهدف'
    elif (target - entry) < (entry - stop):
        reason = 'مفيش مساحة للمقاومة'
    elif rr < MIN_RR:
        reason = 'العائد/المخاطرة أقل من ١٫٢'
    else:
        reason = 'الدخول مش فوق المستوى'
    score = (rr if rr is not None else 0.0) + 0.5 * conf + 0.5
    return dict(setup=setup, setup_ar=NAMES[setup], level=round(lvl, 3), entry=round(entry, 3),
                stop=round(stop, 3), target=round(target, 3) if target else None,
                rr=round(rr, 2) if rr is not None else None,
                conf=conf, score=round(score, 3),
                state='ready' if ready else 'weak', why=why, reason=reason)


def screen(seq):
    """Return (card, None) for the strongest setup on the last session, or None."""
    n = len(seq)
    if n < 60:
        return None
    last, prev = seq[-1], seq[-2]
    close = last['c']
    if close <= 0:
        return None
    out = []

    # ---- 1 & 2 share the breakout candle at n-2 (confirmed by the last bar) or n-1 (waiting)
    for i in (n - 2, n - 1):
        b = seq[i]
        ref = seq[i - 1]['c']
        hits = [r for r in L3.levels(seq[:i], ref)[1] if r > ref and L3.body_above(b, r)]
        if not hits:
            continue
        lvl = max(hits)
        engulf = L3.engulfing(seq[i - 1], b)          # 2) breakout candle is a bullish engulfing
        if i == n - 1:
            st = 'اخترق المستوى ومستني شمعة التأكيد'
            if engulf and (close - b['l']) >= 0.5 * L3.rng(b):
                # engulfing + close above the level is already the confirmation itself
                tgt = next_res(seq, close)
                out.append(card(S2, lvl, close, lvl * STOP_BELOW, tgt,
                                'شمعة ابتلاعية شرائية قفلت فوق المستوى', seq, conf=1))
            else:
                out.append(dict(setup=S1, setup_ar=NAMES[S1], level=round(lvl, 3), entry=None,
                                stop=None, target=None, rr=None, state='watch', why=st))
        else:
            conf = seq[n - 1]
            if conf['c'] > b['c'] and conf['c'] > lvl and conf['c'] > conf['o']:
                tgt = next_res(seq, conf['c'])
                out.append(card(S1, lvl, conf['c'], lvl * STOP_BELOW, tgt,
                                'اختراق قفل فوق المستوى وشمعة التأكيد قفلت فوقه', seq, conf=2))
            else:
                out.append(dict(setup=S1, setup_ar=NAMES[S1], level=round(lvl, 3), entry=None,
                                stop=None, target=None, rr=None, state='watch',
                                why='اخترق المستوى ومستني شمعة التأكيد'))

    # ---- 3) reversal off a level (support, or a broken level now acting as support)
    sup, res = L3.levels(seq, close)
    cands = [v for v in (sup + [r for r in res if r <= close]) if v <= close and (close - v) / close <= LEVEL_NEAR]
    for lvl in sorted(cands, reverse=True):
        fresh = last['l'] <= lvl * (1 + TOUCH)
        two = (prev['c'] > prev['o'] and prev['l'] <= lvl * (1 + TOUCH)
               and last['c'] > prev['c'] and last['c'] > last['o']
               and L3.body(prev) >= 0.3 * L3.rng(prev) and L3.body(last) >= 0.3 * L3.rng(last))
        if not (fresh or two):
            continue
        strong = fresh and L3.reversal_candle(last, lvl)
        near = (close - lvl) / close <= 0.03
        if not (strong or two) and not near:
            continue
        if strong or two:
            stop = min(lvl * STOP_BELOW, last['l'] * 0.995)
            tgt = next_res(seq, close)
            out.append(card(S3, lvl, close, stop, tgt,
                            'شمعة شرائية قوية ارتدت من المستوى' if strong else 'شمعتين شرا ارتدوا من المستوى',
                            seq, conf=(1 if strong else 2)))
        else:
            out.append(dict(setup=S3, setup_ar=NAMES[S3], level=round(lvl, 3), entry=None,
                            stop=None, target=None, rr=None, state='watch',
                            why='لمس المستوى ومستني شمعة رد فعل'))
        break

    if not out:
        return None
    rank = {S1: 0, S2: 1, S3: 2}
    ready = [c for c in out if c['state'] == 'ready']
    if ready:
        ready.sort(key=lambda c: (-(c.get('score') or 0), -(c['rr'] or 0), rank[c['setup']]))
        return ready[0]
    return out[0]


def anchored(seq, r):
    """Ahmed's rule (28 Dec 09:19): no signal counts unless it sits AT a level.
    True only if the level exists and the last two candles either closed above it
    (breakout) or touched it within TOUCH (reversal). Nothing mid-range passes."""
    lvl = r.get('level')
    if lvl is None or lvl <= 0:
        return False
    last, prev = seq[-1], seq[-2]
    if r['setup'] in (S1, S2):
        return last['c'] > lvl and (prev['c'] > lvl or last['c'] > lvl)
    touched = last['l'] <= lvl * (1 + TOUCH) or prev['l'] <= lvl * (1 + TOUCH)
    return touched



PINNED = ('MCQE', 'NCCW')   # كروت مسمّاة لازم تظهر في القناص مهما كان الفرز (أحمد، 29 ديسمبر)


def _pinned_rows(rows):
    """Rows for the pinned named cards, taken from snap.json CARDS, so they survive every rebuild."""
    import json as _j
    import os as _o
    try:
        p = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'snap.json')
        snap = _j.load(open(p, encoding='utf-8'))
    except Exception:
        return []
    cards = snap.get('CARDS') or {}
    have = set(r.get('sym') for r in rows)
    add = []
    for s in PINNED:
        if s in have:
            continue
        c = cards.get(s) or {}
        e, st, t1 = c.get('e'), c.get('s'), c.get('t1')
        if e is None or st is None or t1 is None:
            continue
        add.append(dict(sym=s, setup_ar='كرت مسمّى', state='ready', level=e, name_ar='',
                        entry=e, stop=st, target=t1, rr=c.get('rr'),
                        why='كرت مسمّى — متابعة', reason='', score=100, conf=1))
    return add


def write_compact(payload, path):
    """pa-sniper.json — the shape pa-sniper.js reads (small, served with the app)."""
    def row(r):
        o = dict(s=r['sym'], t=r['setup_ar'], st=r['state'], l=r['level'])
        if r['state'] != 'watch':
            o.update(n=r.get('name_ar') or '', e=r['entry'], x=r['stop'], g=r['target'],
                     rr=r.get('rr'), w=r.get('why') or '', r=r.get('reason') or '', sc=r.get('score'),
                     cf=r.get('conf'))
        else:
            o.update(w=r.get('why') or '')
        return o
    _pin = _pinned_rows(payload['rows'])
    _pinset = set(r['sym'] for r in _pin)
    _all = _pin + list(payload['rows'])
    out = dict(v='4.7.305', session=payload['session'],
               ready=[row(r) for r in _all if r['state'] == 'ready'],
               # ٢٩ ديسمبر (أحمد): «تحت المراقبة» معناها مستنية إشارة مش فرصة جاهزة — بنستبعد بس
               # الصفوف المكسورة (rr أقل من ٠٫٥). الشاشة الفاضية أسوأ من صف مش مثالي.
               weak=[row(r) for r in _all if r['state'] == 'weak' and (r.get('rr') or 0) >= 0.1 and r['sym'] not in _pinset],
               watch=[row(r) for r in _all if r['state'] == 'watch' and r['sym'] not in _pinset])
    json.dump(out, open(path, 'w'), ensure_ascii=False, separators=(',', ':'))
    return path


def main():
    sess, data = load_bars()
    nm = names()
    rows = []
    DROPPED = []
    for sym, seq in data.items():
        try:
            c = screen(seq)
        except Exception as e:
            print('ERR', sym, e, file=sys.stderr)
            continue
        if c and not anchored(seq, c):
            DROPPED.append(sym)
            continue
        if c:
            c['sym'] = sym
            c['name_ar'] = nm.get(sym, '')
            c['price'] = round(seq[-1]['c'], 3)
            c['last'] = seq[-1]['d']
            rows.append(c)
    # A setup needs today's official price. Two cases must never reach the screen: a symbol the
    # candle guard marked (impossible candle / untrusted history), and a symbol with no price row
    # this session (did not trade, or its close was pruned as impossible).
    try:
        _snap = json.load(open(os.path.join(ROOT, 'snap.json'), encoding='utf-8'))
        _px = _snap.get('EGX_SNAPSHOT_PRICES') or {}
        _bad = set(str(x) for x in (_snap.get('BAD_CANDLES') or []))
        _bad |= set(str(x) for x in (_snap.get('BAD_HIST') or []))
        _bad |= set(x.replace('_', '').upper() for x in list(_bad))
        _keep, _cut = [], []
        for r in rows:
            _sym = str(r['sym'])
            if _sym in _bad or _sym.replace('_', '').upper() in _bad:
                _cut.append((_sym, 'bad candle'))
                continue
            if _px and _sym not in _px:
                _cut.append((_sym, 'no price this session'))
                continue
            _keep.append(r)
        if _cut:
            print('pa: dropped %d row(s) without a usable price: %s'
                  % (len(_cut), ', '.join('%s (%s)' % x for x in _cut[:12])))
        rows = _keep
    except Exception as _e:
        print('pa price filter skipped', repr(_e)[:120])

    order = {'ready': 0, 'weak': 1, 'watch': 2}
    rows.sort(key=lambda r: (order[r['state']], -(r.get('rr') or 0), r['sym']))
    payload = dict(session=sess, dropped_midrange=len(DROPPED), dropped=DROPPED, ready=sum(1 for r in rows if r['state'] == 'ready'),
                   weak=sum(1 for r in rows if r['state'] == 'weak'),
                   watch=sum(1 for r in rows if r['state'] == 'watch'), rows=rows)
    json.dump(payload, open(out_path, 'w'), ensure_ascii=False, indent=1)
    cp = os.path.join(ROOT, 'pa-sniper.json')
    write_compact(payload, cp)
    print('compact', cp, os.path.getsize(cp), 'bytes')
    print('session', sess, 'matched', len(rows), 'ready', payload['ready'],
          'weak', payload['weak'], 'watch', payload['watch'],
          'midrange_dropped', payload['dropped_midrange'])
    for r in rows[:15]:
        print(r['state'], r['sym'], r['setup_ar'], 'lvl', r['level'], 'entry', r['entry'],
              'stop', r['stop'], 'tgt', r['target'], 'rr', r['rr'])


if __name__ == '__main__':
    main()
