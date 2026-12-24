#!/usr/bin/env python3
"""The market-reading banner's file, engine.json (owner, 24 Dec 2026).

The index is the EGX30 as Yahoo publishes it under ^CASE30 — the same endpoint the
app itself reads at runtime. Nothing here is invented: the file carries the session
it belongs to, the index level of that session, and the 50-session average only
once 50 sessions have actually been recorded.

  - session   = the snapshot's session (SNIPER_LAST_DATE) when given, else today
  - index     = ^CASE30 regularMarketPrice for that session
  - ma50      = the mean of the recorded index values once 50 sessions exist, else null
  - state     = 'صاعد' / 'هابط' only when ma50 exists, else 'مش متاح'
  - gap_pct   = index vs ma50 when ma50 exists, else null

Values are recorded in _datajob/engine_hist.json keyed by session date, so the
average builds itself as the daily job runs. Events and mode flags are carried over
from the previous file unchanged.

usage: make_engine.py [session YYYY-MM-DD] [out path]
"""
import json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(HERE, 'engine_hist.json')
OUT = os.path.join(os.path.dirname(HERE), 'engine.json')
URL = 'https://query1.finance.yahoo.com/v8/finance/chart/%5ECASE30?range=5d&interval=1d'


def index_now():
    req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
    d = json.loads(urllib.request.urlopen(req, timeout=30).read())
    m = d['chart']['result'][0]['meta']
    p = m.get('regularMarketPrice')
    if not isinstance(p, (int, float)) or p <= 0:
        raise RuntimeError('no index price in the source')
    return round(float(p), 1)


def main():
    session = sys.argv[1].strip() if len(sys.argv) > 1 and sys.argv[1].strip() else None
    out_path = sys.argv[2] if len(sys.argv) > 2 else OUT
    try:
        prev = json.load(open(out_path, encoding='utf8'))
    except Exception:
        prev = {}
    if not session:
        session = prev.get('session') or ''
    hist = {}
    try:
        hist = json.load(open(HIST, encoding='utf8'))
    except Exception:
        hist = {}
    price = index_now()
    if session:
        hist[session] = price
    keys = sorted(hist)
    vals = [hist[k] for k in keys if isinstance(hist.get(k), (int, float))]
    ma50 = round(sum(vals[-50:]) / 50.0, 1) if len(vals) >= 50 else None
    gap = round((price / ma50 - 1) * 100, 1) if ma50 else None
    state = ('صاعد' if price >= ma50 else 'هابط') if ma50 else 'مش متاح'
    events = [e for e in (prev.get('events') or [])
              if isinstance(e, dict) and str(e.get('date') or '') >= str(session or '')]
    out = {'session': session, 'state': state, 'index': price, 'ma50': ma50,
           'gap_pct': gap, 'index_source': '^CASE30',
           'sessions_recorded': len(vals),
           'events': events,
           'modes': prev.get('modes') or {'bounce': {'open': True, 'label': 'وضع الارتداد'},
                                          'trend': {'open': False, 'label': 'وضع الاتجاه'}}}
    json.dump(out, open(out_path, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(hist, open(HIST, 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print('engine: session %s index %s ma50 %s state %s (sessions recorded %d)'
          % (session, price, ma50, state, len(vals)))


if __name__ == '__main__':
    main()
