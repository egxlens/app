#!/usr/bin/env python3
"""learn_daily.py: educational research log. Writes patterns.json and movers_today.json at the repo root.
Stateless: re-derives everything from 1y of Yahoo daily bars plus today's official EGX snapshot, so it needs no stored log.
It never touches snap.json or sniper levels, and the app does not read its output (until the owner agrees).
Strict promotion rule: a pattern is marked promoted only if, on weak-market days, its next-day hit rate beats the base rate by
>= 8 points in BOTH the learning part (older 70% of weak days) and the test part (newest 30%), with >= 150 cases in each part.
Run from the repo root. Never fails the daily job: errors are printed and the script exits 0."""
import json, os, sys, time, datetime, statistics as st, urllib.request, concurrent.futures as cf, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = os.environ.get('LEARN_OUT_DIR') or os.path.join(HERE, '..')
MIN_LIFT, MIN_N = 0.08, 150

def yahoo(sym):
    url = f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}.CA?range=1y&interval=1d'
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=25) as r:
                j = json.load(r)['chart']['result'][0]
            ts = j['timestamp']; q = j['indicators']['quote'][0]; out = []
            for i, t in enumerate(ts):
                if None in (q['open'][i], q['high'][i], q['low'][i], q['close'][i]): continue
                d = datetime.datetime.fromtimestamp(t + 7200, datetime.timezone.utc).strftime('%Y-%m-%d')
                out.append([d, q['open'][i], q['high'][i], q['low'][i], q['close'][i], q['volume'][i] or 0])
            return out
        except Exception:
            time.sleep(1)
    return None

def sma(a, n): return sum(a[-n:]) / n if len(a) >= n else None
def rsi(c, n=14):
    if len(c) < n + 1: return None
    g = l = 0
    for i in range(-n, 0):
        d = c[i] - c[i - 1]
        if d > 0: g += d
        else: l -= d
    return 100 if l == 0 else 100 - 100 / (1 + g / l)
def feats(bars):
    c = [b[4] for b in bars]; h = [b[2] for b in bars]; l = [b[3] for b in bars]; o = [b[1] for b in bars]; v = [b[5] for b in bars]
    if len(c) < 50: return None
    f = {}; s20, s50 = sma(c, 20), sma(c, 50)
    f['vs_sma20'] = c[-1] / s20 - 1; f['vs_sma50'] = c[-1] / s50 - 1
    f['rsi14'] = rsi(c)
    hi20, lo20 = max(h[-20:]), min(l[-20:])
    f['pos20'] = (c[-1] - lo20) / (hi20 - lo20) if hi20 > lo20 else .5
    f['ret5'] = c[-1] / c[-6] - 1; f['ret20'] = c[-1] / c[-21] - 1
    va = sum(v[-21:-1]) / 20
    f['vol_ratio'] = v[-1] / va if va else None
    rng = h[-1] - l[-1]
    f['close_loc'] = (c[-1] - l[-1]) / rng if rng > 0 else .5
    f['body'] = (c[-1] - o[-1]) / o[-1] if o[-1] else 0
    f['lower_wick'] = (min(o[-1], c[-1]) - l[-1]) / rng if rng > 0 else 0
    f['hammer'] = 1 if (f['lower_wick'] > .5 and f['close_loc'] > .6) else 0
    f['above20_50'] = 1 if (c[-1] > s20 and c[-1] > s50) else 0
    f['value20'] = sum(c[i] * v[i] for i in range(-20, 0)) / 20
    return f

RULES = {
    'green_upper_close': ('Previous day green, closed in the top 40% of its range', lambda f: f['body'] > 0 and f['close_loc'] >= .6),
    'green_upper_vol1': ('Same, with volume >= 1x its 20-day average', lambda f: f['body'] > 0 and f['close_loc'] >= .6 and (f['vol_ratio'] or 0) >= 1),
    'green_upper_vol15': ('Same, with volume >= 1.5x its 20-day average', lambda f: f['body'] > 0 and f['close_loc'] >= .6 and (f['vol_ratio'] or 0) >= 1.5),
    'above_sma20_50': ('Closed above both SMA20 and SMA50', lambda f: f['above20_50'] == 1),
    'oversold_hammer': ('RSI14 < 35 with a hammer candle', lambda f: f['rsi14'] is not None and f['rsi14'] < 35 and f['hammer'] == 1),
}
TAGS = {
    'oversold_at_20d_low': lambda f: f['rsi14'] is not None and f['rsi14'] < 30 and f['pos20'] < .15,
    'volume_spike_prev_day': lambda f: (f['vol_ratio'] or 0) >= 2,
    'extended_5d_gain_at_high': lambda f: f['ret5'] >= .15 and f['pos20'] >= .9,
    'green_upper_close_volume': lambda f: f['body'] > 0 and f['close_loc'] >= .6 and (f['vol_ratio'] or 0) >= 1.5,
}

def main():
    global T0; T0 = time.time()
    snapp = os.environ.get('LEARN_SNAP')
    if snapp: egx = json.load(open(snapp))['EGX_SNAPSHOT_PRICES']
    else:
        from scan_sniper import egx_market_watch
        egx = egx_market_watch()
    if not egx or len(egx) < 100: print('learn_daily: no official snapshot, skipping'); return
    from collections import Counter
    wd = Counter(str(r.get('writeTime') or '')[:8] for r in egx.values() if str(r.get('writeTime') or '')[:8].isdigit())
    sd8 = wd.most_common(1)[0][0]; session = sd8[:4] + '-' + sd8[4:6] + '-' + sd8[6:8]
    syms = [s for s, r in egx.items() if r.get('prevClose') and r.get('closePrice') and str(r.get('writeTime') or '')[:8] == sd8 and (r.get('volume') or 0) > 0]
    with cf.ThreadPoolExecutor(8) as ex: hist = dict(zip(syms, ex.map(yahoo, syms)))
    print('t fetch done', time.time()-T0, flush=True)
    B = {}
    for s, bars in hist.items():
        if not bars: continue
        bars = [b for b in bars if b[0] < session]          # Yahoo may lag or include today: keep only completed earlier sessions
        if len(bars) < 80: continue
        pc = egx[s]['prevClose']
        if abs(bars[-1][4] / pc - 1) > 0.02: continue       # history must end at yesterday's official close
        B[s] = bars
    if len(B) < 60: print('learn_daily: too little aligned history', len(B)); return
    dates = sorted({b[0] for bars in B.values() for b in bars}); idx = {s: {b[0]: i for i, b in enumerate(bars)} for s, bars in B.items()}
    mret = {}
    for d in dates:
        rs = [B[s][idx[s][d]][4] / B[s][idx[s][d] - 1][4] - 1 for s in B if idx[s].get(d) and idx[s][d] > 0 and B[s][idx[s][d] - 1][4] > 0]
        if len(rs) > 60: mret[d] = st.median(rs)
    days = [d for d in dates if d in mret][60:]
    down = [d for d in days if mret[d] <= -0.003]
    def rows_for(dl):
        out = []
        for d in dl:
            for s, bars in B.items():
                i = idx[s].get(d)
                if not i or i < 60 or bars[i - 1][4] <= 0: continue
                f = feats(bars[:i])
                if f: out.append((bars[i][4] / bars[i - 1][4] - 1, f))
        return out
    print('t pre-rows', time.time()-T0, len(down), flush=True)
    cut = int(len(down) * .7); L, T = rows_for(down[:cut]), rows_for(down[cut:])
    def part(rows, pred):
        if not rows: return None
        base = sum(1 for r in rows if r[0] > 0) / len(rows)
        sel = [r for r in rows if pred(r[1])]
        if not sel: return dict(n=0, hit=None, base=round(base, 4), lift=None)
        hit = sum(1 for r in sel if r[0] > 0) / len(sel)
        return dict(n=len(sel), hit=round(hit, 4), base=round(base, 4), lift=round(hit - base, 4))
    rules = []
    for rid, (desc, pred) in RULES.items():
        a, b = part(L, pred), part(T, pred)
        ok = bool(a and b and a['n'] >= MIN_N and b['n'] >= MIN_N and a['lift'] is not None and b['lift'] is not None and a['lift'] >= MIN_LIFT and b['lift'] >= MIN_LIFT)
        rules.append(dict(id=rid, desc=desc, learn=a, test=b, promoted=ok))
    prom = [r['id'] for r in rules if r['promoted']]
    today = []
    for s, bars in B.items():
        r = egx[s]; f = feats(bars)
        if not f: continue
        chg = r['closePrice'] / r['prevClose'] - 1
        va = sum(b[5] for b in bars[-20:]) / 20
        tags = [k for k, p in TAGS.items() if p(f)]
        if chg > 0 and (r['volume'] / va if va else 9) < 0.8: tags.append('quiet_riser_low_volume')
        today.append(dict(sym=s, chg=round(chg * 100, 2), vol_x=round(r['volume'] / va, 2) if va else None, rsi=round(f['rsi14'], 0) if f['rsi14'] is not None else None, pos20=round(f['pos20'], 2), ret5=round(f['ret5'] * 100, 1), prev_vol_x=round(f['vol_ratio'], 2) if f['vol_ratio'] else None, tags=tags, promoted_rule_hits=[rid for rid in prom if RULES[rid][1](f)]))
    # Breadth covers the whole session, not only the symbols that carry enough stored history
    # for the feature rows: every snapshot row with a previous close counts, so the market card
    # matches the session the app is showing instead of a subset of it.
    _all = [(r['closePrice'] / r['prevClose'] - 1) * 100 for r in egx.values()
            if isinstance(r, dict) and r.get('closePrice') and r.get('prevClose')]
    chgs = _all if len(_all) >= len(today) else [t['chg'] for t in today]
    med = st.median(chgs)
    today.sort(key=lambda t: -t['chg'])
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    market = dict(median_chg=round(med, 2), up=sum(1 for c in chgs if c > 0), down=sum(1 for c in chgs if c < 0), flat=sum(1 for c in chgs if c == 0), n=len(chgs), weak_day=med <= -0.3)
    movers = dict(v=1, date=session, generated=now, market=market, risers=today[:15], fallers=today[::-1][:15],
                  contrarian_risers=[t for t in today if t['chg'] >= 1.5][:15] if market['weak_day'] else [],
                  promoted_rule_hits=[t['sym'] for t in today if t['promoted_rule_hits']],
                  note='Educational research log. Not advice. Not read by the app.')
    pats = dict(v=1, date=session, generated=now, universe=len(B), weak_days_used=len(down), learn_days=cut, test_days=len(down) - cut,
                promotion_rule=f'hit rate beats the weak-day base rate by >= {int(MIN_LIFT*100)} points in both learn and test parts, n >= {MIN_N} in each',
                rules=rules, promoted=prom, note='Educational research log. Not advice. Not read by the app.')
    os.makedirs(OUT, exist_ok=True)
    json.dump(pats, open(os.path.join(OUT, 'patterns.json'), 'w'), ensure_ascii=False, indent=1)
    json.dump(movers, open(os.path.join(OUT, 'movers_today.json'), 'w'), ensure_ascii=False, indent=1)
    print('learn_daily: session', session, 'universe', len(B), 'weak days', len(down), 'promoted', prom)
    if os.environ.get('GITHUB_ACTIONS') == 'true' and not os.environ.get('LEARN_NO_PUSH'):
        try:
            sh = lambda *a: subprocess.run(a, cwd=OUT, check=True, capture_output=True, text=True, timeout=60)
            sh('git', 'config', 'user.name', 'egx-daily'); sh('git', 'config', 'user.email', 'egx-daily@users.noreply.github.com')
            sh('git', 'add', 'patterns.json', 'movers_today.json', 'hits.json')
            if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=OUT).returncode != 0:
                sh('git', 'commit', '-m', 'learn ' + session)
                sh('git', 'pull', '--rebase', 'origin', 'main'); sh('git', 'push')
                print('learn_daily: pushed')
        except Exception as e:
            print('learn_daily: git step failed (ignored):', getattr(e, 'stderr', e))

if __name__ == '__main__':
    try: main()
    except BaseException as e: print('learn_daily FAILED (ignored):', repr(e)[:300])
    sys.exit(0)
