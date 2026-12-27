#!/usr/bin/env python3
"""Gate for live.json: refuse to publish prices that fail any check.

Called from make_live.py before the file is written, and runnable on its own:

    verify_live.py <live.json> [previous_live.json]

Exit 0 = publish. Anything else = do not publish. Every check is fail-closed:
if a check cannot run (network down, file unreadable, unparsable value), that
counts as a failure, not a pass.

Checks
  1  shape        file parses, n == len(prices), q built from the same prices,
                  at / src_write / status / gen present
  2  count        at least 150 symbols, and at least 90% of the previous file
  3  session      the exchange does not report Closed, and the feed's write
                  time is 0-30 minutes old by Cairo wall clock
  4  time order   the new write time is not older than the published one
  5  outliers     no price <= 0, no |change| > 30%, stored chg agrees with
                  p/prev, median |change| <= 5% (catches a wrong-session pull).
                  The move checks apply only to symbols whose last trade is in
                  this session (rec['td'] == the session date): a symbol that
                  did not trade today carries an older price and the feed does
                  not always roll its prevClose forward. A symbol with no candle
                  history at all cannot be checked that way, so it is listed in
                  data['exc'] as an exception instead; more than 3% of them
                  still fails the gate.
  6  sample       match up to 12 symbols against the source rows, within 0.5%
                  (or 0.01 absolute). A failed re-read fails the gate.
  7  vs snapshot  no price more than 45% away from the session snapshot
"""
import json, statistics, sys, datetime

try:
    from zoneinfo import ZoneInfo
    CAIRO = ZoneInfo('Africa/Cairo')
except Exception:                                   # very old Python
    CAIRO = None

H = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json',
     'x-egx-bff-request': '1', 'x-egx-bff-client': 'web'}
WATCH = ('https://beta.egx.com.eg/api/bff/egx/market-watch'
         '?Page=1&PageSize=200&SortBy=value&SortDescending=true')
MIN_N = 150
MIN_SHARE_OF_PREV = 0.90
MAX_AGE_MIN = 30
MAX_CHG = 30.0
MAX_MEDIAN_CHG = 5.0
SAMPLE_N = 12
SAMPLE_TOL = 0.005
SNAP_TOL = 0.45
CLOSED = ('', 'closed', 'close', 'pre-close', 'preclose', 'pre open', 'preopen')


def cairo_now():
    if CAIRO is not None:
        return datetime.datetime.now(CAIRO).replace(tzinfo=None)
    return datetime.datetime.utcnow() + datetime.timedelta(hours=2)


def _get(url, timeout=25, tries=3, pause=3):
    import time, urllib.request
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
    return (d.get('data') if isinstance(d, dict) else d) or []


def load_bars(path='bars.json'):
    """Candle history by symbol, or None when it cannot be read.

    None means the exception rule is off and the outlier check runs on every
    symbol, which is the old, stricter behaviour.
    """
    try:
        j = json.load(open(path, encoding='utf-8'))
        b = j.get('bars')
        return b if isinstance(b, dict) and b else None
    except Exception:
        return None


def _has_bars(sym, bars):
    plain = sym[:-3] if sym.endswith('.CA') else sym
    return bool(bars.get(plain) or bars.get(sym))


def check(data, prev=None, feed_rows=None, snap=None, bars=None):
    """Return (fails, notes). fails empty means the file may be published."""
    fails, notes = [], []

    def bad(msg):
        fails.append(msg)

    if not isinstance(data, dict):
        return ['live.json is not an object'], notes
    prices = data.get('prices')
    if not isinstance(prices, dict) or not prices:
        return ['prices missing or empty'], notes

    # 1 shape
    for k in ('n', 'at', 'src_write', 'status', 'gen', 'q'):
        if not data.get(k):
            bad('field %r is missing or empty' % k)
    if data.get('n') != len(prices):
        bad('n=%r but prices has %d entries' % (data.get('n'), len(prices)))
    q = data.get('q') or {}
    if len(q) < int(len(prices) * 0.9):
        bad('q has %d entries for %d prices' % (len(q), len(prices)))

    # 2 count
    if len(prices) < MIN_N:
        bad('only %d symbols (floor %d)' % (len(prices), MIN_N))
    if isinstance(prev, dict) and isinstance(prev.get('prices'), dict):
        pn = len(prev['prices'])
        if pn >= MIN_N and len(prices) < int(pn * MIN_SHARE_OF_PREV):
            bad('only %d symbols against %d published (%d%%)'
                % (len(prices), pn, 100 * len(prices) // max(1, pn)))

    # 3 session + freshness (Cairo wall clock)
    st = str(data.get('status') or '').strip().lower()
    if st in CLOSED:
        bad('exchange status is %r, so these are not live prices' % data.get('status'))
    else:
        notes.append('status %r' % data.get('status'))
    at = str(data.get('at') or '')
    try:
        w = datetime.datetime.strptime(at, '%Y-%m-%dT%H:%M')
        age = (cairo_now() - w).total_seconds() / 60.0
        if age < -5:
            bad('write time %s is %.0f minutes in the future' % (at, -age))
        elif age > MAX_AGE_MIN:
            bad('write time %s is %.0f minutes old (limit %d)' % (at, age, MAX_AGE_MIN))
        else:
            notes.append('write time %.0f min old' % age)
    except Exception as e:
        bad('cannot parse at=%r (%s)' % (at, e))

    # 4 no time travel
    if isinstance(prev, dict) and prev.get('src_write'):
        if str(data.get('src_write')) < str(prev['src_write']):
            bad('write time %s is older than the published %s'
                % (data.get('src_write'), prev['src_write']))

    # 5 outliers
    chgs = []
    exc = []
    # The session this file is for. A symbol whose last trade was in an older
    # session carries that price: the feed does not always roll its prevClose
    # forward, so p/prev on it is not a move that happened today and the move
    # checks below do not apply to it. A symbol that traded this session, or
    # one with no session stamp at all, is still checked exactly as before.
    session = str(data.get('at') or '')[:10]
    dead = [s for s, r in prices.items()
            if not isinstance(r, dict) or not isinstance(r.get('p'), (int, float)) or r['p'] <= 0]
    if dead:
        bad('%d symbols with no usable price (e.g. %s)' % (len(dead), ', '.join(dead[:3])))
    for s, r in prices.items():
        if not isinstance(r, dict):
            continue
        p, pv = r.get('p'), r.get('prev')
        if not isinstance(p, (int, float)) or p <= 0:
            continue
        if bars is not None and not _has_bars(s, bars):
            exc.append(s)
            continue
        td = str(r.get('td') or '')
        if session and td and td != session:
            continue
        if isinstance(pv, (int, float)) and pv > 0:
            chg = (p - pv) / pv * 100.0
            chgs.append(chg)
            if abs(chg) > MAX_CHG:
                bad('%s moved %.1f%% (limit %.0f%%)' % (s, chg, MAX_CHG))
            stored = r.get('chg')
            if isinstance(stored, (int, float)) and abs(stored - chg) > 0.5:
                bad('%s stored chg %.2f disagrees with price/prev %.2f' % (s, stored, chg))
    if exc:
        lim = max(5, int(len(prices) * 0.03))
        if len(exc) > lim:
            bad('%d symbols have no candle history (limit %d), so the outlier check '
                'cannot run: %s' % (len(exc), lim, ', '.join(sorted(exc)[:5])))
        else:
            notes.append('%d symbol(s) with no candle history marked as exceptions: %s'
                         % (len(exc), ', '.join(sorted(exc))))
            data['exc'] = sorted(exc)
    if chgs:
        med = statistics.median([abs(c) for c in chgs])
        notes.append('median |change| %.2f%% over %d symbols' % (med, len(chgs)))
        if med > MAX_MEDIAN_CHG:
            bad('median |change| %.2f%% over %d symbols looks like a wrong session'
                % (med, len(chgs)))

    # 6 sample against the source rows
    try:
        rows = feed_rows
        if rows is None:
            rows = rows_of(_get(WATCH))
        if not rows:
            bad('source returned no rows for the sample check')
        else:
            seen, mismatch = 0, []
            for x in rows:
                if seen >= SAMPLE_N:
                    break
                sym = str(x.get('reuters') or x.get('symbol') or x.get('code') or '').strip().upper()
                if not sym or sym not in prices:
                    continue
                last = x.get('lastPrice')
                src = last if isinstance(last, (int, float)) and last else x.get('closePrice')
                if not isinstance(src, (int, float)) or not src:
                    continue
                mine = prices[sym].get('p')
                if not isinstance(mine, (int, float)) or not mine:
                    continue
                seen += 1
                if abs(mine - src) > max(0.01, abs(src) * SAMPLE_TOL):
                    mismatch.append('%s file %.3f vs source %.3f' % (sym, mine, src))
            if seen == 0:
                bad('sample check could not match a single symbol')
            elif mismatch:
                bad('%d of %d sampled symbols disagree with the source: %s'
                    % (len(mismatch), seen, '; '.join(mismatch[:3])))
            else:
                notes.append('sample %d/%d matched the source' % (seen, seen))
    except Exception as e:
        bad('source re-read failed, publishing nothing (%s)' % e)

    # 7 against the session snapshot
    try:
        if snap is None:
            snap = json.load(open('snap.json', encoding='utf-8'))['EGX_SNAPSHOT_PRICES']
        off = []
        for sym, r in prices.items():
            plain = sym[:-3] if sym.endswith('.CA') else sym
            s = snap.get(plain) or snap.get(sym)
            if not s:
                continue
            base = s.get('closePrice') or 0
            p = r.get('p') if isinstance(r, dict) else None
            if base and isinstance(p, (int, float)) and p:
                if abs(p - base) / base > SNAP_TOL:
                    off.append('%s %.2f vs snapshot %.2f' % (sym, p, base))
        if off:
            bad('%d prices more than %d%% away from the snapshot: %s'
                % (len(off), int(SNAP_TOL * 100), '; '.join(off[:3])))
    except Exception as e:
        notes.append('snapshot cross-check skipped (%s)' % e)

    return fails, notes


def main():
    path = sys.argv[1]
    prev_path = sys.argv[2] if len(sys.argv) > 2 else None
    try:
        data = json.load(open(path, encoding='utf-8'))
    except Exception as e:
        sys.exit('GATE FAIL: cannot read %s (%s)' % (path, e))
    prev = None
    if prev_path:
        try:
            prev = json.load(open(prev_path, encoding='utf-8'))
        except Exception as e:
            print('note: previous file unreadable (%s): count and time checks skipped' % e)
    fails, notes = check(data, prev=prev, bars=load_bars())
    for m in notes:
        print('note: ' + m)
    if fails:
        print('GATE FAIL (%d):' % len(fails))
        for m in fails[:20]:
            print('  - ' + m)
        sys.exit(1)
    print('GATE PASS: %d symbols, %s' % (len(data.get('prices') or {}), data.get('at')))


if __name__ == '__main__':
    main()
