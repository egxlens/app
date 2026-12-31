#!/usr/bin/env python3
"""Build live.json: the session's latest price per symbol, with the feed's own timestamp.

usage: make_live.py <out.json>

Source: the official EGX market-watch feed, the same one scan_sniper.py and
make_drop.py already use. No key, no cost, no browser.

The feed runs about 15 minutes behind the wall clock (measured: at 10:24 the rows
carried writeTime 10:09). So this file never claims to be real time: every price
carries `wt`, the feed's own write time, and the file carries `lag`, the minutes
between that write time and the moment it was built. The app shows the price with
its time, and if this file is missing or older than a session it falls back to
yesterday's close and says so.

An empty feed is never published: the caller refuses to write the file.
"""
import json, os, sys, time, urllib.request, datetime

H = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json',
     'x-egx-bff-request': '1', 'x-egx-bff-client': 'web'}
WATCH = ('https://beta.egx.com.eg/api/bff/egx/market-watch'
         '?Page=%d&PageSize=200&SortBy=value&SortDescending=true')
STATUS = 'https://beta.egx.com.eg/api/bff/egx/market-status'
MAX_PAGES = 4


def get(url, timeout=30, tries=3, pause=2):
    """The feed resets connections now and then; one bad page must not ship a
    short file, so every request gets a few tries before it is called failed."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=H)
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.loads(f.read().decode('utf-8'))
        except Exception as e:
            last = e
            if i + 1 < tries:
                time.sleep(pause)
    raise last


def rows_of(payload):
    d = payload.get('data')
    if isinstance(d, dict):
        return d.get('data') or []
    return d or []


CLOSED_CHECK = 'exchange status is '


def closed_skip(fails):
    """A closed exchange is not a build failure: the gate is right and live.json
    must stay untouched. That single check alone exits 0 with one clear line, so
    a real failure is not buried under a daily red run. Any other refusal, or a
    closed status alongside another failed check, still fails loudly."""
    fs = [str(f) for f in fails]
    if not fs or not fs[0].startswith(CLOSED_CHECK):
        return None
    # after the close the feed's last write keeps ageing, so the staleness check
    # fires alongside the closed check every evening; that pair is still just
    # "market closed", not a broken build.
    def _stale(m):
        return ' is ' in m and ' minutes old (limit ' in m
    if all(_stale(m) for m in fs[1:]):
        return 'skipped: market closed, live.json untouched (%s)' % '; '.join(fs)
    return None


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else 'live.json'
    now = datetime.datetime.now()
    # The feed stamps its rows in Cairo wall clock, so the age of a row has to
    # be measured against Cairo too. The runner is on UTC; using its clock here
    # made every published lag read two hours worse than it was.
    try:
        from zoneinfo import ZoneInfo
        now_cairo = datetime.datetime.now(ZoneInfo('Africa/Cairo')).replace(tzinfo=None)
    except Exception:
        now_cairo = now + datetime.timedelta(hours=2)

    try:
        st = get(STATUS).get('data') or {}
        status = st.get('status') or ''
    except Exception as e:
        status = ''
        print('status failed: %s' % e, file=sys.stderr)
    # One rule for the whole pipeline: after the 14:31 close the session is closed whatever the
    # status endpoint still says (it lags by up to a quarter of an hour). make_drop.py uses the
    # same rule, so the card and this file can never disagree about whether the market is open.
    try:
        import datetime as _dt
        try:
            from zoneinfo import ZoneInfo
            _now = _dt.datetime.now(ZoneInfo('Africa/Cairo'))
        except Exception:
            _now = _dt.datetime.now()
        if _now.weekday() not in (4, 5) and _now.strftime('%H:%M') >= '14:31' and status.lower().startswith('open'):
            status = 'Closed'
            print('status endpoint still said open at %s: treating the session as closed' % _now.strftime('%H:%M'))
    except Exception:
        pass

    items, seen = [], set()
    for page in range(1, MAX_PAGES + 1):
        try:
            chunk = rows_of(get(WATCH % page))
        except Exception as e:
            print('market-watch page %d failed: %s' % (page, e), file=sys.stderr)
            break
        if not chunk:
            break
        new = 0
        for x in chunk:
            sym = str(x.get('reuters') or x.get('symbol') or x.get('code') or '').strip().upper()
            if not sym or sym in seen:
                continue
            seen.add(sym)
            items.append(x)
            new += 1
        if new == 0 or len(chunk) < 200:
            break

    if not items:
        sys.exit('market-watch returned no rows: refusing to publish an empty live.json')

    prices, wt_max = {}, ''
    for x in items:
        sym = str(x.get('reuters') or x.get('symbol') or x.get('code') or '').strip().upper()
        last = x.get('lastPrice')
        close = x.get('closePrice')
        prev = x.get('prevClose')
        wt = str(x.get('writeTime') or '')
        p = last if isinstance(last, (int, float)) and last else close
        if not isinstance(p, (int, float)) or not p:
            continue
        rec = {'p': round(float(p), 3)}
        if isinstance(close, (int, float)) and close:
            rec['close'] = round(float(close), 3)
        if isinstance(prev, (int, float)) and prev:
            rec['prev'] = round(float(prev), 3)
            rec['chg'] = round((p - prev) / prev * 100, 2)
        if wt:
            rec['wt'] = wt[8:10] + ':' + wt[10:12]
            if wt > wt_max:
                wt_max = wt
        # The session this price actually traded in. The gate needs it to tell a
        # live move from a price carried over from an older session whose
        # prevClose the feed never rolled forward.
        tdate = str(x.get('lastTradeDate') or '')[:10]
        if len(tdate) == 10 and tdate[4] == '-' and tdate[7] == '-':
            rec['td'] = tdate
        prices[sym] = rec

    if not prices:
        sys.exit('market-watch rows carried no usable price: refusing to publish')

    # A page that still failed after its retries leaves a short file. The
    # session normally carries ~219 symbols, so anything under this is a
    # partial pull: keep yesterday's file rather than a thin one.
    if len(prices) < 150:
        sys.exit('market-watch returned only %d prices: refusing to publish a partial live.json' % len(prices))

    lag = None
    at = ''
    if len(wt_max) >= 12:
        try:
            w = datetime.datetime.strptime(wt_max[:12], '%Y%m%d%H%M')
            lag = max(0, int((now_cairo - w).total_seconds() // 60))
            at = w.strftime('%Y-%m-%dT%H:%M')
        except Exception:
            lag = None

    q = {}
    for sym, rec in prices.items():
        plain = sym[:-3] if sym.endswith('.CA') else sym
        if rec.get('p') and rec.get('prev'):
            q[plain] = [rec['p'], rec['prev']]

    data = {
        'v': 1,
        'live': True,
        'src_write': wt_max[:12],
        'q': q,
        'at': at,                       # the feed's own write time, Cairo wall clock
        'gen': now.strftime('%Y-%m-%dT%H:%M'),
        'status': status,               # Open / Closed as the exchange reports it
        'lag': lag,                     # minutes between the feed and the build
        'n': len(prices),
        'prices': prices,
    }
    # The gate. Nothing is written, and so nothing is committed, unless every
    # check in verify_live.py passes. The file already at `out` is the
    # published one, so it is the reference for count and time order.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import verify_live
    prev = None
    try:
        with open(out, encoding='utf-8') as f:
            prev = json.load(f)
    except Exception:
        prev = None
    snap = None
    try:
        snap = json.load(open('snap.json', encoding='utf-8'))['EGX_SNAPSHOT_PRICES']
    except Exception as e:
        print('gate: snapshot not readable (%s)' % e, file=sys.stderr)
    fails, notes = verify_live.check(data, prev=prev, feed_rows=items, snap=snap,
                                     bars=verify_live.load_bars())
    for m in notes:
        print('gate note: ' + m)
    if fails:
        skip = closed_skip(fails)
        if skip:
            print(skip)
            # The gate is right that these are not live prices, so nothing is republished.
            # The one thing that must not survive the close is a file that still says the
            # market is open: stamp the published status and leave every price alone.
            try:
                cur = json.load(open(out, encoding='utf-8'))
                if str(cur.get('status') or '').lower().startswith('open'):
                    cur['status'] = 'Closed'
                    cur['gen'] = now.strftime('%Y-%m-%dT%H:%M')
                    with open(out, 'w', encoding='utf-8') as f:
                        json.dump(cur, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
                    print('closed: %s now carries status=Closed (prices untouched)' % out)
            except Exception as e:
                print('closed: could not stamp %s (%s)' % (out, e), file=sys.stderr)
            return
        for m in fails[:20]:
            print('gate fail: ' + m, file=sys.stderr)
        sys.exit('gate: refusing to write %s (%d failed checks)' % (out, len(fails)))

    with open(out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    print('ok %s at=%s lag=%s status=%s n=%d bytes=%d'
          % (out, at, lag, status, len(prices), os.path.getsize(out)))


if __name__ == '__main__':
    main()
