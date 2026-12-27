"""خطط الجلسات: صف لكل سهم لكل جلسة، آخر ٧ جلسات، من غير أي إعادة تسعير.

كل صف: d (التاريخ), e (الدخول), t1 (الهدف), s (الوقف), st
st: ready = خطة النهاردة · open = خطة قديمة لسه ما اتحلتش · tgt = لمست الهدف · stp = ضربت الوقف

القواعد:
- الأرقام بتتكتب يوم الخطة وبتفضل زي ما هي (مفيش إعادة تسعير).
- الحالة بتتحسب من شموع الجلسات اللي بعد تاريخ الخطة.
- الخطة اللي ضربت هدف أو وقف بتتشال في البناء اللي بعده (بتظهر مرة واحدة بحالتها).
- أي خطة أقدم من آخر ٧ جلسات بتتشال.
"""
import json, os

MAX_SESSIONS = 7


def _bars(hist_dir):
    out = {}
    try:
        names = os.listdir(hist_dir)
    except Exception:
        return out
    for fn in names:
        if not fn.endswith('.json') or fn == 'index.json':
            continue
        sym = fn[:-5].upper()
        try:
            j = json.load(open(os.path.join(hist_dir, fn), encoding='utf-8'))
        except Exception:
            continue
        ss = j.get('sessions') or []
        rows = []
        for x in ss:
            try:
                rows.append((str(x['date'])[:10], float(x['high']), float(x['low']), float(x['close'])))
            except Exception:
                continue
        rows.sort()
        if rows:
            out[sym] = rows
    return out


def _resolve(entry, rows):
    """أول حاجة بتحصل بعد تاريخ الخطة: الوقف ولا الهدف."""
    d = entry.get('d')
    if not d:
        return None
    t1 = entry.get('t1')
    st = entry.get('s')
    for day, hi, lo, cl in rows:
        if day <= d:
            continue
        if st is not None and lo <= st:
            return 'stp'
        if t1 is not None and hi >= t1:
            return 'tgt'
    return None


def market_state(bars, session, prices=None):
    """المؤشر متساوي الأوزان مقابل متوسطيه ٥٠ و٢٠: above / recovery / below."""
    dates = sorted({r[0] for rows in bars.values() for r in rows})
    if len(dates) < 60:
        return {'date': session, 'state': 'unknown', 'n': 0}
    keep = dates[-90:]
    base = {}
    for sym, rows in bars.items():
        m = {r[0]: r[3] for r in rows}
        if keep[0] in m and m[keep[0]] > 0:
            base[sym] = m
    if len(base) < 30:
        return {'date': session, 'state': 'unknown', 'n': 0}
    idx = []
    for d in keep:
        vals = [m[d] / m[keep[0]] for m in base.values() if d in m]
        idx.append(sum(vals) / len(vals) if vals else None)
    # جلسة النهاردة: hist ممكن يكون متأخر جلسة، فبنمدّ المؤشر بحركة النهاردة من اللقطة
    try:
        chg = []
        if dates[-1] != session:
            for sym, m in base.items():
                q = (prices or {}).get(sym) or {}
                c, pc = q.get('closePrice'), q.get('prevClose')
                if c and pc and float(pc) > 0:
                    chg.append(float(c) / float(pc) - 1)
            if chg:
                idx.append(idx[-1] * (1 + sum(chg) / len(chg)))
    except Exception:
        pass
    cur = idx[-1]
    # نافذة على آخر ٥٠ نقطة فيها بيانات: يوم في السلسلة من غير أي سهم
    # (زي صف شاذ لسهم واحد) كان بيخلي الطول ٤٩ فيطلع «مش محسوبة»
    avail = [v for v in idx if v is not None]
    l50 = avail[-50:]
    l20 = avail[-20:]
    if cur is None or len(l50) < 50 or len(l20) < 20:
        return {'date': session, 'state': 'unknown', 'n': len(base)}
    m50 = sum(l50) / len(l50)
    m20 = sum(l20) / len(l20)
    st = 'above' if cur > m50 else ('recovery' if cur > m20 else 'below')
    return {'date': session, 'state': st, 'ma50': round(m50, 5), 'ma20': round(m20, 5),
            'idx': round(cur, 5), 'n': len(base)}


def apply(out, prev, hist_dir):
    """يضيف PLANS_HIST و MKT_STATE على اللقطة. ما بيرمي أي حاجة موجودة."""
    bars = _bars(hist_dir)
    session = out.get('SNIPER_LAST_DATE')
    plans = ((out.get('PLANS') or {}).get('plans') or {})
    hist = {}
    ph = (prev or {}).get('PLANS_HIST')
    if isinstance(ph, dict):
        for sym, rows in ph.items():
            if isinstance(rows, list):
                hist[sym] = [r for r in rows if isinstance(r, dict) and r.get('d')]
    # 0) أول بناء: نبدأ السجل من خطط الجلسات السابقة الموجودة في اللقطة
    if not hist:
        for key in ('PREV_PLANS', 'PLANS'):
            blk = (prev or {}).get(key) or {}
            d0 = blk.get('date')
            if not d0 or d0 == session:
                continue
            for sym, p in (blk.get('plans') or {}).items():
                vals = None
                if isinstance(p, dict):
                    for bk in ('spec', 'swing', 'inv'):
                        if isinstance(p.get(bk), list):
                            vals = p[bk]
                            break
                elif isinstance(p, list):
                    vals = p
                if not vals or len(vals) < 3:
                    continue
                try:
                    e, s, t1 = float(vals[0]), float(vals[1]), float(vals[2])
                except Exception:
                    continue
                hist.setdefault(sym.upper(), []).append(
                    {'d': d0, 'e': round(e, 4), 's': round(s, 4),
                     't1': round(t1, 4) if t1 is not None else None, 'st': 'open'})
        # كمان الأفكار اللي كانت معروضة في الجلسة السابقة (بنفس أرقامها يومها)
        pi = (prev or {}).get('PREV_IDEAS') or {}
        d1 = pi.get('date')
        if d1 and d1 != session:
            for it in (pi.get('picks') or []):
                try:
                    sym = str(it.get('sym') or '').upper()
                    e, s, t1 = float(it.get('entry')), float(it.get('stop')), float(it.get('t1'))
                except Exception:
                    continue
                if not sym:
                    continue
                rows0 = hist.setdefault(sym, [])
                if any(r.get('d') == d1 for r in rows0):
                    continue
                rows0.append({'d': d1, 'e': round(e, 4), 's': round(s, 4),
                              't1': round(t1, 4) if t1 is not None else None, 'st': 'open'})

    # 1) تحديث حالة الخطط القديمة وشيل المحلول
    for sym in list(hist):
        rows = bars.get(sym) or []
        keep = []
        for e in hist[sym]:
            if e.get('st') in ('tgt', 'stp'):
                continue                      # اتحلت في بناء سابق → تتمسح
            if e.get('d') == session:
                continue                      # هتتكتب من جديد تحت
            got = _resolve(e, rows)
            if got:
                e['st'] = got                 # بتظهر مرة واحدة بحالتها
                keep.append(e)
            else:
                e['st'] = 'open'
                keep.append(e)
        hist[sym] = keep
    # 2) خطة النهاردة لكل سهم عنده خطة في STATES (كل الأسهم، مش بس القناص)
    stt = ((out.get('STATES') or {}).get('s') or {})
    for sym, v in stt.items():
        try:
            e = float(v.get('entry'))
            s0 = float(v.get('stop'))
            t1 = v.get('target')
            t1 = float(t1) if t1 is not None else None
        except Exception:
            continue
        if not session:
            continue
        rows = [r for r in (hist.get(sym.upper()) or []) if r.get('d') != session]
        rows.append({'d': session, 'e': round(e, 4), 's': round(s0, 4),
                     't1': round(t1, 4) if t1 is not None else None,
                     'st': 'ready' if v.get('state') == 'ready' else 'open'})
        hist[sym.upper()] = rows
    # 2) خطة النهاردة
    for sym, p in plans.items():
        vals = None
        if isinstance(p, dict):
            for bk in ('spec', 'swing', 'inv'):
                if isinstance(p.get(bk), list):
                    vals = p[bk]
                    break
            if vals is None:
                for v in p.values():
                    if isinstance(v, list):
                        vals = v
                        break
        elif isinstance(p, list):
            vals = p
        if not vals or len(vals) < 3:
            continue
        try:
            e, s, t1 = float(vals[0]), float(vals[1]), float(vals[2])
        except Exception:
            continue
        if not session:
            continue
        rows = [r for r in (hist.get(sym) or []) if r.get('d') != session]
        rows.append({'d': session, 'e': round(e, 4), 's': round(s, 4),
                     't1': round(t1, 4) if t1 is not None else None, 'st': 'ready'})
        hist[sym] = rows
    # 3) آخر ٧ جلسات لكل سهم
    for sym in list(hist):
        rows = sorted(hist[sym], key=lambda x: x['d'])
        # آخر ٧ جلسات من سجل الخطط نفسه (مش من hist، عشان hist ممكن يكون متأخر جلسة)
        hist[sym] = rows[-MAX_SESSIONS:]
        if not hist[sym]:
            del hist[sym]
    out['PLANS_HIST'] = hist
    out['MKT_STATE'] = market_state(bars, session, out.get('EGX_SNAPSHOT_PRICES'))
    return out
