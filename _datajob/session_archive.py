"""One file per session: the ideas that were published for it, and how each one ended.

history/sessions/<date>.json holds what went out for that session (entry, stop, the two
targets, the state at publish time). history/sessions/index.json holds the outcome of
every idea, computed from the stored daily bars: the first later session that reached the
target or the stop, its date, and the latest close. A plan starts counting from the
session AFTER the one it was written on, so the session it was published on never counts
against its own stop. When one session touches both the target and the stop, the daily
bars cannot say which came first, so the outcome says "both" instead of guessing.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = 'history/sessions'


def _dir(root):
    p = os.path.join(root, DIR)
    os.makedirs(p, exist_ok=True)
    return p


def _bars(root):
    sys.path.insert(0, HERE)
    import course_plan
    try:
        return course_plan.load(root.rstrip('/')) or {}
    except Exception:
        return {}


def write_session(snap, root):
    """Write the ideas this snapshot publishes, one file per session."""
    date = str(snap.get('SNIPER_LAST_DATE') or (snap.get('STATES') or {}).get('date') or '')
    st = (snap.get('STATES') or {}).get('s') or {}
    if not date or not st:
        return None
    ideas = []
    for sym, v in sorted(st.items()):
        if v.get('state') != 'ready':
            continue
        if v.get('entry') is None or v.get('stop') is None or v.get('target') is None:
            continue
        ideas.append({'sym': sym, 'entry': v.get('entry'), 'stop': v.get('stop'),
                      't1': v.get('target'), 't2': v.get('t2'), 'rr': v.get('rr'),
                      'method': v.get('method'), 'state': v.get('state')})
    doc = {'v': 1, 'date': date, 'published_at': snap.get('SNIPER_GEN') or '',
           'source': 'sniper', 'ideas': ideas}
    p = os.path.join(_dir(root), date + '.json')
    open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1))
    return p


def backfill(root, snap):
    """A session that only exists in PLANS_HIST gets its file, so nothing before today is lost."""
    ph = snap.get('PLANS_HIST') or {}
    cards = snap.get('CARDS') or {}
    made = []
    d = _dir(root)
    by_date = {}
    for sym, rows in ph.items():
        for r in rows or []:
            dt = r.get('d')
            if not dt or r.get('t1') is None or r.get('s') is None or r.get('e') is None:
                continue
            by_date.setdefault(dt, []).append(
                {'sym': sym, 'entry': r.get('e'), 'stop': r.get('s'), 't1': r.get('t1'),
                 't2': (cards.get(sym) or {}).get('t2'), 'rr': None,
                 'method': 'course', 'state': 'ready', 'backfilled': True})
    for dt, ideas in by_date.items():
        p = os.path.join(d, dt + '.json')
        if os.path.exists(p):
            continue
        open(p, 'w', encoding='utf-8').write(json.dumps(
            {'v': 1, 'date': dt, 'published_at': '', 'source': 'sniper_backfill', 'ideas': ideas},
            ensure_ascii=False, indent=1))
        made.append(p)
    return made


def build_index(root, snap=None):
    """Every session file gets its outcomes, in one index the app can read.

    The stored daily bars can lag the session the snapshot was built for, so the
    snapshot's own price row is appended for that session when it is missing: the
    archive must judge today's ideas against today's high and low.
    """
    d = _dir(root)
    bars = _bars(root)
    sess = str((snap or {}).get('SNIPER_LAST_DATE') or '')
    if sess:
        px = (snap or {}).get('EGX_SNAPSHOT_PRICES') or {}
        for sym, row in px.items():
            hi, lo, cl = row.get('high'), row.get('low'), row.get('closePrice')
            if hi is None or lo is None or cl is None:
                continue
            seq = bars.get(sym)
            if not seq:
                continue
            if seq[-1]['d'] < sess:
                seq.append({'d': sess, 'o': row.get('openPrice') or cl, 'h': hi, 'l': lo, 'c': cl})
            elif seq[-1]['d'] == sess:
                seq[-1].update({'h': hi, 'l': lo, 'c': cl})
    out = []
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.json') or fn == 'index.json':
            continue
        doc = json.load(open(os.path.join(d, fn), encoding='utf-8'))
        date = doc.get('date') or fn[:-5]
        rows, counts = [], {'target': 0, 'stop': 0, 'both': 0, 'open': 0, 'nodata': 0}
        for it in doc.get('ideas') or []:
            sym, e, s, t1 = it.get('sym'), it.get('entry'), it.get('stop'), it.get('t1')
            seq = bars.get(sym) or []
            dates = [b['d'] for b in seq]
            row = {'sym': sym, 'entry': e, 'stop': s, 't1': t1, 't2': it.get('t2'),
                   'rr': it.get('rr'), 'method': it.get('method')}
            if not seq or date not in dates:
                row.update(outcome='nodata', outcome_date=None, close=None, pct=None,
                           last_close=None, last_date=None, last_pct=None)
                counts['nodata'] += 1
                rows.append(row)
                continue
            i0 = dates.index(date)
            after = seq[i0 + 1:]
            res, od, oclose = 'open', None, None
            for b in after:
                hit_t = t1 is not None and b['h'] >= t1
                hit_s = s is not None and b['l'] <= s
                if hit_t and hit_s:
                    res, od, oclose = 'both', b['d'], b['c']
                    break
                if hit_t:
                    res, od, oclose = 'target', b['d'], b['c']
                    break
                if hit_s:
                    res, od, oclose = 'stop', b['d'], b['c']
                    break
            last = after[-1] if after else seq[i0]
            row.update(outcome=res, outcome_date=od,
                       close=(round(oclose, 4) if oclose is not None else None),
                       pct=(round((oclose - e) / e * 100, 2) if (oclose and e) else None),
                       last_close=round(last['c'], 4), last_date=last['d'],
                       last_pct=(round((last['c'] - e) / e * 100, 2) if e else None))
            counts[res] += 1
            rows.append(row)
        out.append({'date': date, 'published_at': doc.get('published_at') or '',
                    'source': doc.get('source') or '', 'counts': counts, 'ideas': rows})
    doc = {'v': 1, 'sessions': out,
           'note': 'كل فكرة تبدأ من الجلسة اللي بعد تاريخ نشرها. لو جلسة واحدة لمست الهدف والوقف مع بعض، النتيجة both لأن ترتيب اللمس مش معروف من الشموع اليومية.'}
    p = os.path.join(d, 'index.json')
    open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, indent=1))
    return p, out


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    snap_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, 'snap.json')
    snap = json.load(open(snap_path, encoding='utf-8'))
    w = write_session(snap, root)
    b = backfill(root, snap)
    p, sessions = build_index(root, snap)
    print('archive: wrote', w, '| backfilled', len(b), '| index', p)
    for s in sessions:
        print('  ', s['date'], s['counts'], 'ideas', len(s['ideas']))


if __name__ == '__main__':
    main()
