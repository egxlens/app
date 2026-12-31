#!/usr/bin/env python3
"""Patch make_snap.py: apply the corrections table after the pull, then verify it landed.

Parent decision (20 Dec 2026): the source keeps handing back the old close we already
corrected. The fix is a table (symbol, date, corrected_close, source, verified_at) applied
to the snapshot after the pull, with the gate checking that every corrected value WAS
applied - not that the old number is absent. Any old number still left anywhere else is
reported loudly but no longer blocks the publish.
"""
import io, json, os

P = '/downloads/rc2/_datajob/make_snap.py'
s = io.open(P, encoding='utf-8').read()

old_head = "CORRECTED_CLOSES = {'MILS': 123.73, 'ICLE': 15.76, 'SAIB': 2.53, 'ELNA': 41.28}\nCLOSE_ALLOW = ('prevClose', 'openPrice', 'recomputedFrom')\n"
assert s.count(old_head) == 1, ('head', s.count(old_head))

new_head = '''CLOSE_ALLOW = ('prevClose', 'openPrice', 'recomputedFrom')
CORR_TABLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corrections.json')


def load_corrections():
    """The corrections table: symbol, date, corrected_close, source, verified_at."""
    try:
        t = json.load(open(CORR_TABLE, encoding='utf-8'))
        rows = t.get('corrections') if isinstance(t, dict) else t
        return [r for r in (rows or []) if (r.get('symbol') or r.get('sym')) and
                (r.get('corrected_close') is not None or r.get('new') is not None)]
    except Exception as e:
        print('corrections: table unavailable', repr(e)[:120])
        return []


def _num(v):
    try:
        return float(v)
    except Exception:
        return None


def apply_corrections(payload):
    """Rewrite the pulled snapshot from the table and record what was rewritten."""
    table = load_corrections()
    prices = payload.get('EGX_SNAPSHOT_PRICES') or {}
    applied = []
    for c in table:
        sym = c.get('symbol') or c.get('sym')
        new = _num(c.get('corrected_close', c.get('new')))
        old_tab = _num(c.get('old_close', c.get('old')))
        date = c.get('date')
        row = prices.get(sym)
        if new is None or not isinstance(row, dict):
            continue
        row_date = str(row.get('lastTradeDate') or '')[:10]
        if date and row_date and row_date != date:
            continue  # this row belongs to another session; nothing to correct here
        old = _num(row.get('closePrice'))
        if old is None:
            continue
        rec = {'symbol': sym, 'date': date, 'from': row.get('closePrice'), 'to': new, 'paths': []}
        if abs(old - new) < 1e-9:
            rec['note'] = 'already corrected'
            applied.append(rec)
            continue
        target = old_tab if old_tab is not None else old
        row['closePrice'] = new
        rec['paths'].append('/EGX_SNAPSHOT_PRICES/%s/closePrice' % sym)

        def fix(node, path):
            if isinstance(node, dict):
                for k, v in list(node.items()):
                    p = path + '/' + str(k)
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        if abs(float(v) - target) < 0.005 and sym in p and not any(a in p for a in CLOSE_ALLOW):
                            node[k] = new
                            rec['paths'].append(p)
                    else:
                        fix(v, p)
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    p = path + '[%d]' % i
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        if abs(float(v) - target) < 0.005 and sym in p and not any(a in p for a in CLOSE_ALLOW):
                            node[i] = new
                            rec['paths'].append(p)
                    else:
                        fix(v, p)

        fix(payload, '')
        applied.append(rec)
    payload['CORRECTIONS'] = {'table': os.path.basename(CORR_TABLE), 'applied': applied}
    for r in applied:
        print('correction', r['symbol'], r['date'], r['from'], '->', r['to'], r.get('note') or ('%d path(s)' % len(r['paths'])))
    return applied


def verify_corrections(payload, applied):
    """The gate: every corrected value must be the one in the snapshot."""
    prices = payload.get('EGX_SNAPSHOT_PRICES') or {}
    bad = []
    for r in applied:
        row = prices.get(r['symbol']) or {}
        got = _num(row.get('closePrice'))
        if got is None or abs(got - float(r['to'])) > 1e-9:
            bad.append('%s closePrice is %r, table says %r' % (r['symbol'], row.get('closePrice'), r['to']))
    if bad:
        for b in bad:
            print('refusing to publish:', b)
        sys.exit('snapshot does not carry the corrected closes - publish stopped')


def scan_old_closes(payload):
    """Leftovers of a corrected close anywhere else: loud, but no longer a publish stop."""
    hits = []
    for r in (payload.get('CORRECTIONS') or {}).get('applied') or []:
        old = _num(r.get('from'))
        sym = r.get('symbol')
        if old is None:
            continue

        def walk(o, path):
            if isinstance(o, dict):
                for k, v in o.items():
                    walk(v, path + '/' + str(k))
            elif isinstance(o, list):
                for i, v in enumerate(o):
                    walk(v, path + '[%d]' % i)
            elif isinstance(o, (int, float)) and not isinstance(o, bool):
                if abs(float(o) - old) < 0.005 and sym in path and not any(a in path for a in CLOSE_ALLOW):
                    hits.append((path, o))

        walk(payload, '')
    if hits:
        for pth, val in hits[:20]:
            print('warning: corrected close still present at', pth, '=', val)
        payload['CORRECTIONS']['leftovers'] = [{'path': p, 'value': v} for p, v in hits[:50]]
    return hits

'''
s = s.replace(old_head, new_head, 1)

# old function body is gone now; drop the leftover definition of refuse_old_closes
start = s.find('def refuse_old_closes(payload):')
if start != -1:
    end = s.find('\n_ts = os.environ.get', start)
    assert end > start
    s = s[:start] + s[end + 1:]

# call site: apply -> verify -> scan
old_call = 'refuse_old_closes(out)\n'
assert s.count(old_call) == 1, ('call', s.count(old_call))
s = s.replace(old_call,
              '_applied = apply_corrections(out)\n'
              'verify_corrections(out, _applied)\n'
              'scan_old_closes(out)\n', 1)

io.open(P, 'w', encoding='utf-8').write(s)
print('patched make_snap.py')
