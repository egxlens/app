#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Technical state per symbol from candles only -> states.json.

Series = bars.json rows plus _datajob/ext_hist.json series (bars win on the same date).
Rule (Ahmed, 22 Dec 01:19): a stock's state comes from its candles, nothing else.
  * under 50 sessions -> «بيانات قليلة»
  * price off its 20-day average by more than 60% either way -> «بيانات قليلة» (history not adjusted)
  * price below the last swing low -> سلبي «كسر دعم»
  * above sma20 and sma50 with higher highs and higher lows -> إيجابي «صاعد»
  * below sma20 and sma50 without an uptrend -> سلبي «ترند هابط»
  * below sma50 -> سلبي «تحت المتوسط»
  * otherwise -> إيجابي «فوق دعم»
"""
import json
import sys, os, time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(p):
    with open(os.path.join(HERE, p), encoding='utf-8') as f: return json.load(f)

def iso2int(s):
    s = str(s)
    return int(s.replace('-', '')) if '-' in s else int(s)

def merged():
    bars = load('bars.json')
    rows = {k: list(v) for k, v in (bars.get('bars') or {}).items()}
    try:
        ext = load('_datajob/ext_hist.json').get('symbols') or {}
    except Exception:
        ext = {}
    for sym, rec in ext.items():
        have = {r[0]: r for r in rows.get(sym, [])}
        add = []
        for b in (rec.get('bars') or []):
            if not isinstance(b, list) or len(b) < 5: continue
            d, o, h, l, c = iso2int(b[0]), b[1], b[2], b[3], b[4]
            if h is None or l is None or c is None: continue
            if o is None: o = c
            row = [d, round(float(o), 4), round(float(h), 4), round(float(l), 4), round(float(c), 4),
                   int(b[5]) if len(b) > 5 and b[5] is not None else 0]
            if d in have:
                pub = have[d]
                if pub[4] and abs(row[4] - pub[4]) / pub[4] > 0.02:
                    have[d] = row          # checked source wins for the state when our row is corrupt
                continue
            add.append(row)
        if add:
            rows[sym] = sorted([have[k] for k in have] + add, key=lambda r: r[0])
    return rows, bars.get('date')

def sma(c, n): return sum(c[-n:]) / n if len(c) >= n else None

def atr_pct(v, n=14):
    """Average true range over the last n sessions, as a percent of the last close."""
    if len(v) < n + 1: return None
    trs = []
    for i in range(len(v) - n, len(v)):
        h, l, pc = v[i][2], v[i][3], v[i - 1][4]
        if h is None or l is None or not pc: continue
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if not trs: return None
    px = v[-1][4]
    return round(sum(trs) / len(trs) / px * 100, 2) if px else None

def swings(v, w=2):
    hs, ls = [], []
    for i in range(w, len(v) - w):
        seg = v[i - w:i + w + 1]
        if v[i][2] == max(x[2] for x in seg): hs.append((i, v[i][2]))
        if v[i][3] == min(x[3] for x in seg): ls.append((i, v[i][3]))
    return hs, ls

def build(prices=None, session=None):
    rows, date = merged()
    # The state's price is the session close (Ahmed, 24 Dec 17:08): the bar file can lag a
    # session or two, so the snapshot's own session row is merged in and wins on its date.
    if prices and session:
        try:
            d = iso2int(str(session)[:10])
        except Exception:
            d = None
        if d:
            for sym, pr in (prices or {}).items():
                if not isinstance(pr, dict):
                    continue
                c = pr.get('closePrice')
                if not isinstance(c, (int, float)) or isinstance(c, bool) or c <= 0:
                    continue
                o = pr.get('openPrice') if isinstance(pr.get('openPrice'), (int, float)) else c
                h = pr.get('high') if isinstance(pr.get('high'), (int, float)) else c
                l = pr.get('low') if isinstance(pr.get('low'), (int, float)) else c
                vol = pr.get('volume') if isinstance(pr.get('volume'), (int, float)) else 0
                row = [d, round(float(o), 4), round(float(h), 4), round(float(l), 4),
                       round(float(c), 4), int(vol or 0)]
                v = [r for r in (rows.get(sym) or []) if r[0] != d]
                v.append(row)
                rows[sym] = sorted(v, key=lambda r: r[0])
    out, cnt = {}, {'up': 0, 'dn': 0, 'thin': 0}
    for sym, v in rows.items():
        if not v: continue
        c = [x[4] for x in v]; px = c[-1]
        n = len(v)
        if n < 20:
            out[sym] = {'st': 'thin', 'why': 'بيانات قليلة', 'px': px, 'n': n}; cnt['thin'] += 1; continue
        # owner, 22 Dec 04:29: a stock with 20-49 sessions is read on its 20-day average
        # instead of saying «بيانات قليلة»; the window it was read on rides with the state.
        win = 50 if n >= 50 else 20
        s20 = sma(c, 20)
        s50 = sma(c, 50) if n >= 50 else s20
        if s20 and (px / s20 > 1.6 or px / s20 < 0.6):
            out[sym] = {'st': 'thin', 'why': 'بيانات قليلة', 'px': px, 'n': len(v)}; cnt['thin'] += 1; continue
        hs, ls = swings(v[-40:])
        lastLow = ls[-1][1] if ls else None
        uptrend = len(hs) >= 2 and len(ls) >= 2 and hs[-1][1] > hs[-2][1] and ls[-1][1] > ls[-2][1]
        res = next((h for _, h in hs if h > px), None)
        sup = next((l for _, l in reversed(ls) if l < px), None)
        # second support: the next swing low below the first one (investment tranches)
        sup2 = next((l for _, l in reversed(ls) if sup is not None and l < sup), None)
        if lastLow is not None and px < lastLow: st, why = 'dn', 'كسر دعم'
        elif px > s20 and px > s50 and uptrend: st, why = 'up', 'صاعد'
        elif px < s20 and px < s50 and not uptrend: st, why = 'dn', 'ترند هابط'
        elif px < s50: st, why = 'dn', 'تحت المتوسط'
        else: st, why = 'up', 'فوق دعم'
        _v=[x[5] for x in v if x[5]][-20:]
        _turn=round(sum(_v)/len(_v)*px,-3) if _v else None
        out[sym] = {'st': st, 'why': why, 'px': px, 'turn20': _turn, 'sma20': round(s20, 4), 'sma50': round(s50, 4),
                    'w': win, 'sup': sup, 'sup2': sup2, 'res': res, 'atr': atr_pct(v), 'n': n}
        cnt[st] += 1
    doc = {'date': date, 'at': int(time.time()), 'src': 'bars.json + _datajob/ext_hist.json',
           'rule': 'candles only: sma20 and sma50, sma20 standing in for sma50 when the stock has fewer than 50 sessions; swing highs/lows', 's': out}
    return doc, cnt

def write_danger(root):
    """danger.json: the symbols the app's own طياري screen lists (snap.TAYARI_LIST).

    The badge on cards and the stock page reads this list, so it stays in step with
    the طياري screen instead of re-deriving a threshold.
    """
    try:
        with open(os.path.join(root, 'snap.json'), encoding='utf-8') as f:
            snap = json.load(f)
    except Exception:
        return
    syms = sorted({x['sym'] for x in (snap.get('TAYARI_LIST') or [])
                   if isinstance(x, dict) and x.get('sym')})
    doc = {'at': snap.get('SNIPER_LAST_DATE') or snap.get('SNIPER_TECHNICAL_DATE') or '', 'n': len(syms), 'syms': syms}
    with open(os.path.join(root, 'danger.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))

def main():
    _px, _se = None, None
    try:
        _sn = load('snap.json')
        _px = _sn.get('EGX_SNAPSHOT_PRICES')
        _se = _sn.get('SNIPER_LAST_DATE')
    except Exception:
        pass
    doc, cnt = build(prices=_px, session=_se)
    with open(os.path.join(HERE, 'states.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, separators=(',', ':'))
    write_danger(HERE)
    try:
        sys.path.insert(0, os.path.join(HERE, '_datajob'))
        import add_standing
        print(add_standing.run(HERE))
    except Exception as e:
        print('standing plans skipped:', e)
    print(cnt, 'total', len(doc['s']))

if __name__ == '__main__':
    main()
