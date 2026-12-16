#!/usr/bin/env python3
"""Record EGX intraday points and build 5/15/30/60-minute candles from them.

The exchange feed gives one row per listed stock with: last price, the session's cumulative
high, low and volume, and the feed's own write time (minute resolution, ~15 minutes behind the
wall clock). We poll it every 5 minutes and keep every point, so candles are built on exchange
time, never on our clock.

One run = one poll:
  - fetch the official market-watch feed (one request)
  - append one line per symbol to  intraday/points-<date>.jsonl   (append-only, deduped by write time)
  - rebuild                          intraday/candles-<date>.json  (5, 15, 30, 60 minutes)

Candle high/low: the feed's high and low are cumulative for the session, so the high of an
interval is exactly the new cumulative high when it moved; when it did not move, the interval high
is the best price we actually saw. Same for the low. That is why we store the cumulative fields
rather than a bare last price.

Candle volume: the feed's volume is cumulative for the session, so a candle's volume is the
difference between the last cumulative volume inside the candle and the last one before it.

Usage: python3 _datajob/intraday_bars.py [OUTDIR]   (default OUTDIR is <repo>/intraday)
Prints one line: POINTS <date> +<n> points, <syms> symbols, feed <from>-<to> | SKIP <reason>
"""
import json, os, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_drop

ROOT = os.path.abspath(os.path.join(HERE, '..'))
WINDOWS = (5, 15, 30, 60)


def cairo_now():
    return make_drop.cairo_now()


def fetch_rows():
    feed = make_drop.get(make_drop.WATCH)
    rows = feed['data']['data'] if isinstance(feed.get('data'), dict) else feed['data']
    out = []
    for r in rows:
        sym = (r.get('reuters') or '').replace('.CA', '').strip()
        wt = str(r.get('writeTime') or '')
        if not sym or len(wt) < 12 or not wt.isdigit():
            continue
        try:
            out.append({
                's': sym, 't': wt[8:12], 'wt': wt,
                'p': float(r.get('closePrice') or 0),
                'h': float(r.get('high') or 0),
                'l': float(r.get('low') or 0),
                'v': int(r.get('volume') or 0),
                'val': float(r.get('value') or 0),
            })
        except (TypeError, ValueError):
            continue
    return out


def load_points(path):
    pts = {}
    if os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            pts.setdefault(d['s'], []).append([d['t'], d['p'], d['h'], d['l'], d['v'], d.get('val', 0)])
    return pts


def append_points(path, rows):
    have = {}
    if os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            try:
                d = json.loads(line)
                have[d['s']] = d['t']
            except Exception:
                pass
    added = 0
    with open(path, 'a', encoding='utf-8') as f:
        for r in rows:
            if have.get(r['s']) == r['t']:
                continue
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
            added += 1
    return added


def candles_for(series, minutes):
    """series: [[t, p, cumhi, cumlo, cumvol, cumval], ...] in feed order."""
    out = []
    prev_hi = prev_lo = None
    prev_vol = prev_val = None
    bucket = None
    cur = None
    for t, p, hi, lo, vol, val in series:
        b = (int(t[:2]) * 60 + int(t[2:])) // minutes
        iv_hi = hi if (prev_hi is None or hi > prev_hi) else p
        iv_lo = lo if (prev_lo is None or lo < prev_lo) else p
        dv = 0 if prev_vol is None else max(0, vol - prev_vol)
        dval = 0.0 if prev_val is None else max(0.0, val - prev_val)
        prev_hi, prev_lo, prev_vol, prev_val = max(hi, prev_hi or hi), min(lo, prev_lo or lo), vol, val
        if bucket != b:
            if cur:
                out.append(cur)
            bucket = b
            cur = {'t': '%02d:%02d' % (b * minutes // 60, b * minutes % 60),
                   'o': p, 'h': iv_hi, 'l': iv_lo, 'c': p, 'v': dv, 'val': round(dval, 2)}
        else:
            cur['h'] = max(cur['h'], iv_hi)
            cur['l'] = min(cur['l'], iv_lo)
            cur['c'] = p
            cur['v'] += dv
            cur['val'] = round(cur['val'] + dval, 2)
    if cur:
        out.append(cur)
    return out


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'intraday')
    now = cairo_now()
    if now.weekday() in (4, 5):
        return print('SKIP weekend')
    hm = now.strftime('%H:%M')
    if hm < '10:00' or hm > '14:40':
        return print('SKIP outside session', hm)
    rows = fetch_rows()
    if not rows:
        return print('SKIP feed empty')
    wt = max(r['wt'] for r in rows)
    d8 = wt[:8] if wt[:8].isdigit() else now.strftime('%Y%m%d')
    date = d8[:4] + '-' + d8[4:6] + '-' + d8[6:8]
    wt = wt[8:12]
    os.makedirs(outdir, exist_ok=True)
    ppath = os.path.join(outdir, 'points-%s.jsonl' % date)
    added = append_points(ppath, rows)
    pts = load_points(ppath)
    candles = {}
    for m in WINDOWS:
        candles[str(m)] = {s: candles_for(series, m) for s, series in pts.items()}
    cpath = os.path.join(outdir, 'candles-%s.json' % date)
    json.dump({'date': date, 'built_at': now.strftime('%Y-%m-%dT%H:%M'), 'feed_write': wt,
               'symbols': len(pts), 'minutes': candles},
              open(cpath, 'w', encoding='utf-8'), ensure_ascii=False)
    tmin = min(s[0][0] for s in pts.values())
    tmax = max(s[-1][0] for s in pts.values())
    print('POINTS %s +%d points, %d symbols, feed %s-%s' % (date, added, len(pts), tmin, tmax))


if __name__ == '__main__':
    main()
