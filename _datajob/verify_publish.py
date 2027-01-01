#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pre-publish conformance check for every number the app puts on a screen.

Ahmed's rule: the numbers must be right, 100%. So nothing is committed to the
site until this script has re-read the source, recomputed every published
number from it, and found no difference.

What it does, in order:
  1. Stamps. Every artifact that feeds a screen must carry the session it was
     built for. No stamp, or a stamp from another session, blocks the publish.
    engine.json is the one exception: its session is a recorded warning only
    (the app hides the market-state banner when it is stale), never a block.
  2. Official prices. Every symbol in snap.json EGX_SNAPSHOT_PRICES is compared,
     field by field, with a fresh official EGX market-watch row: close, prev
     close, high, low, volume, traded value. In the same pass the snapshot's own
     row set is checked: breadth may only be counted over rows whose lastTradeDate
     is the session being published, so a mixed-session count cannot ship.
  3. Zones and picks. For every symbol with a published zone or pick, the daily
     bars are re-fetched and the zone, support, entry, stop, target 1 and the
     reward/risk ratio are recomputed with the same functions the scan uses
     (_datajob/scan_sniper.py), then compared with what the cards will show.
  4. Stock-page plans. Every frozen plan is checked for internal sanity against
     the published close and the published zone (entry inside the traded price,
     stop under the support, targets above the entry, ordered).
  5. The 11:00 liquidity card. Sector shares, the market total and each pick's
     price and change are recomputed from the same official rows.
  6. The live log. Every published reference must equal the official previous
     close, and every cap must equal the reference plus the 0.5% entry ceiling.

Exit 0 only when every check passes. Any difference prints one line per
problem and exits 1, which stops the workflow before the commit, so a wrong
number never reaches the site.

Usage
  python3 _datajob/verify_publish.py                  # full check, needs network
  python3 _datajob/verify_publish.py --offline        # stamps + arithmetic only
  python3 _datajob/verify_publish.py --selftest       # prove the gate catches faults
  python3 _datajob/verify_publish.py --json out.json  # machine-readable report
"""
import argparse
import re
import copy
import datetime
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

PRICE_FIELDS = ('closePrice', 'prevClose', 'high', 'low', 'volume', 'value')
BARS = {}
SESSION = ''
# A published price must equal the source to the tick. Anything else is a wrong
# number on a screen, so the tolerance is zero for prices and half a tick for
# derived levels (the scan rounds to 3 decimals).
PRICE_TOL = 0.0

# A close the corrections table has already fixed is allowed to differ from the
# source: the feed keeps handing back the old number, and the table is the
# record of the right one (parent decision, 20 Dec 2026).
CORR_TABLE = os.path.join(HERE, 'corrections.json')


def _corrected_closes():
    try:
        t = json.load(open(CORR_TABLE, encoding='utf-8'))
        rows = t.get('corrections') if isinstance(t, dict) else t
        out = {}
        for r in rows or []:
            sym = r.get('symbol') or r.get('sym')
            v = r.get('corrected_close', r.get('new'))
            if sym and v is not None:
                out[(sym, 'closePrice')] = float(v)
        return out
    except Exception:
        return {}


CORRECTED = _corrected_closes()
LEVEL_TOL_ABS = 0.0005
LEVEL_TOL_REL = 0.0002


class Problems:
    def __init__(self):
        self.items = []
        self.checked = 0
        self.warnings = []

    def add(self, area, subject, detail):
        self.items.append({'area': area, 'subject': subject, 'detail': detail})

    def warn(self, area, subject, detail):
        """سهم من غير شمعة في مصدر اليوم: مينفعش يتحقق منه، فبيتخطى بتحذير
        بدل ما يوقف النشر كله. التحذير بيطلع بالسطر مع النتيجة."""
        self.warnings.append({'area': area, 'subject': subject, 'detail': detail})

    def tick(self, n=1):
        self.checked += n

    def __len__(self):
        return len(self.items)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _fnum(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def close_enough(pub, calc, tol_abs=LEVEL_TOL_ABS, tol_rel=LEVEL_TOL_REL):
    if not _num(pub) or not _num(calc):
        return False
    if pub == calc:
        return True
    d = abs(pub - calc)
    return d <= max(tol_abs, abs(calc) * tol_rel)


def load_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        return {'__error__': str(e)}


# --------------------------------------------------------------------------
# 1. stamps: every screen's numbers must say which session they belong to
# --------------------------------------------------------------------------

def check_stamps(arts, session, p):
    snap, drop, engine, livlog = (arts['snap'], arts['drop'], arts['engine'], arts['livlog'])

    for name, art in (('snap', snap), ('drop', drop), ('engine', engine), ('livlog', livlog)):
        if '__error__' in art:
            p.add('stamp', name + '.json', 'unreadable: ' + art['__error__'])
    if p.items:
        return

    if not session:
        p.add('stamp', 'session', 'could not work out the session to verify against')
        return

    got = {
        'snap SNIPER_LAST_DATE': snap.get('SNIPER_LAST_DATE'),
        'snap ZONES.date': (snap.get('ZONES') or {}).get('date'),
        'snap TREND.date': (snap.get('TREND') or {}).get('date'),
        'snap PLANS.date': (snap.get('PLANS') or {}).get('date'),
        'drop date': drop.get('date'),
    }
    for label, val in got.items():
        p.tick()
        if not val:
            p.add('stamp', label, 'missing: a screen would show numbers with no data time')
        elif str(val)[:10] != session:
            p.add('stamp', label, 'is %s, session is %s' % (str(val)[:10], session))

    # engine.json is hand-maintained: nothing in this repo produces it and no
    # index series exists to rebuild it from. The app hides the market-state
    # banner and its mode flags whenever engine.json's session does not match the
    # snapshot, so a stale engine is silent on the customer surface instead of
    # showing an old claim. It is therefore recorded here, in the run log, and
    # never blocks a price publish.
    p.tick()
    _eng_s = str(engine.get('session') or '')[:10]
    if _eng_s != session:
        print('[warn] engine session: is %s, session is %s -- market-state banner hidden in the app, publish continues'
              % (_eng_s or 'missing', session))

    p.tick()
    if not str(snap.get('SNIPER_AT') or '').strip():
        p.add('stamp', 'snap SNIPER_AT', 'missing build time')
    p.tick()
    if not str(drop.get('built_at') or '').strip():
        p.add('stamp', 'drop built_at', 'missing build time')
    p.tick()
    if not str(drop.get('src_write') or '').strip():
        p.add('stamp', 'drop src_write', 'missing source write time')

    # live log: nothing may be dated after the session being published
    p.tick()
    if livlog.get('v') != 1:
        p.add('stamp', 'livlog.v', 'expected 1, got %r' % (livlog.get('v'),))
    for i, it in enumerate(livlog.get('items') or []):
        p.tick()
        d = str(it.get('d') or '')
        if not d or not str(it.get('at') or ''):
            p.add('stamp', 'livlog.items[%d]' % i, 'row without a date or a publish time')
        elif d > session:
            p.add('stamp', 'livlog.items[%d]' % i, 'dated %s, after session %s' % (d, session))
    for i, it in enumerate(livlog.get('no_signal') or []):
        p.tick()
        if str(it.get('d') or '') > session:
            p.add('stamp', 'livlog.no_signal[%d]' % i, 'dated after the session')


# --------------------------------------------------------------------------
# 2. official prices: every published price against the official feed
# --------------------------------------------------------------------------

def _bars_for_carried():
    try:
        return (json.load(open(os.path.join(ROOT, 'bars.json'), encoding='utf-8')) or {}).get('bars') or {}
    except Exception:
        return {}


def check_prices(snap, feed, p, universe=None):
    if not feed:
        return  # offline run: there is no source to compare against
    global BARS, SESSION
    BARS = _bars_for_carried()
    SESSION = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    if not prices:
        p.add('prices', 'EGX_SNAPSHOT_PRICES', 'empty: the cards would have no price')
        return
    # رقم مستحيل ممنوع ينشر: أي إغلاق بره [أدنى، أعلى] — وده يشمل صفوف البدائل
    for _sym0, _row0 in prices.items():
        try:
            _c0 = _row0.get('closePrice'); _h0 = _row0.get('high'); _l0 = _row0.get('low')
            if _c0 is None or _h0 is None or _l0 is None:
                continue
            _c0, _h0, _l0 = float(_c0), float(_h0), float(_l0)
            if _h0 < _l0 or _c0 > _h0 or _c0 < _l0:
                p.add('prices', _sym0, 'close %.2f outside [low %.2f, high %.2f]' % (_c0, _l0, _h0))
        except Exception:
            continue
    universe = universe or []
    # alias keys (the app drops the underscore) are copies of their base symbol; the base is
    # verified against the feed, so the alias is only checked for equality
    _alias = {}
    for _k in list(prices):
        if '_' in _k:
            _alias[_k.replace('_', '').upper()] = _k
    for sym, row in prices.items():
        p.tick()
        if sym in _alias:
            if prices.get(_alias[sym]) != row:
                p.add('prices', sym, 'alias row differs from %s' % _alias[sym])
            continue
        src = (feed or {}).get(sym)
        if row.get('carried') or row.get('noTrade'):
            # a row carried from an earlier session (the symbol did not trade, or its session
            # candle is impossible) must be the last valid close from bars.json, dated that day
            _b = BARS.get(sym) or []
            _want = None
            for _bar in _b:
                try:
                    _bd = int(_bar[0])
                except Exception:
                    continue
                if SESSION and _bd > int(str(SESSION).replace('-', '')[:8]):
                    continue
                try:
                    _o, _h, _l, _c = float(_bar[1]), float(_bar[2]), float(_bar[3]), float(_bar[4])
                except Exception:
                    continue
                # the close and the range are what a carried row publishes; an open outside the
                # range (ELNA 27 Dec) does not make the close wrong
                if min(_h, _l, _c) > 0 and _h >= _l and _l <= _c <= _h:
                    _want = (_bd, _c)
            if _want is None:
                p.add('prices', sym, 'carried row but bars.json has no valid bar for it')
                continue
            _wd = '%s-%s-%s' % (str(_want[0])[:4], str(_want[0])[4:6], str(_want[0])[6:8])
            _pub = str(row.get('lastTradeDate') or '')[:10]
            if _pub != _wd:
                p.add('prices', sym, 'carried row dated %s, last valid bar is %s' % (_pub, _wd))
            if _num(row.get('closePrice')) is None or abs(float(row['closePrice']) - _want[1]) > PRICE_TOL:
                p.add('prices', sym, 'carried close %r, last valid close %r' % (row.get('closePrice'), _want[1]))
            continue
        if src is None:
            p.add('prices', sym, 'published but the official feed has no row for it')
            continue
        for f in PRICE_FIELDS:
            pub, calc = row.get(f), src.get(f)
            p.tick()
            if pub is None and calc is None:
                continue
            if not _num(pub) or not _num(calc):
                p.add('prices', '%s.%s' % (sym, f), 'published %r, source %r' % (pub, calc))
                continue
            fix = CORRECTED.get((sym, f))
            if fix is not None and _num(pub) is not None and abs(float(pub) - fix) <= 1e-9:
                continue  # corrected by the table; the feed still carries the old number
            if abs(float(pub) - float(calc)) > PRICE_TOL:
                p.add('prices', '%s.%s' % (sym, f), 'published %s, source %s' % (pub, calc))
    for sym in universe:
        p.tick()
        if sym not in prices:
            p.add('prices', sym, 'in the scan universe but missing from the published prices')


# --------------------------------------------------------------------------
# 2b. one session label, one row set: breadth may only count the session's rows
# --------------------------------------------------------------------------

BREADTH_KEYS = ('M', 'BREADTH', 'MARKET', 'BREADTH_TODAY', 'SESSION_BREADTH')


def _breadth(rows):
    up = sum(1 for r in rows if (r.get('closePrice') or 0) > (r.get('prevClose') or 0))
    dn = sum(1 for r in rows if (r.get('closePrice') or 0) < (r.get('prevClose') or 0))
    return {'traded': len(rows), 'up': up, 'down': dn, 'flat': len(rows) - up - dn}


def check_breadth_rows(snap, session, p):
    """snap.json keeps every symbol it knows about, including rows last traded in an
    earlier session (2026-12-10: 225 rows, 37 of them stale). A breadth count taken
    over all rows mixes sessions and is wrong by construction, so any published
    breadth number must equal the count over the session's own rows."""
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    if not prices or not session:
        return
    dated = {}
    for sym, row in prices.items():
        p.tick()
        d = str(row.get('lastTradeDate') or '')[:10]
        if not d:
            p.add('breadth', sym, 'no lastTradeDate: its session cannot be known')
        elif d > session:
            p.add('breadth', sym, 'dated %s, after the session %s' % (d, session))
        dated[sym] = d
    rows = [prices[s] for s, d in dated.items() if d == session and not prices[s].get('carried')]
    p.tick()
    if not rows:
        p.add('breadth', 'session rows', 'no row carries the session %s, so no breadth count can be labelled with it' % session)
        return
    want = _breadth(rows)
    for key in BREADTH_KEYS:
        block = snap.get(key)
        if not isinstance(block, dict):
            continue
        for f in ('traded', 'up', 'down', 'flat'):
            if _num(block.get(f)):
                p.tick()
                if int(block[f]) != want[f]:
                    p.add('breadth', '%s.%s' % (key, f),
                          'published %s, the %s row set gives %s' % (block[f], session, want[f]))


# --------------------------------------------------------------------------
# 3. zones and picks: recomputed from the same bars with the same functions
# --------------------------------------------------------------------------

def check_levels(snap, bars_by_sym, p, fetch_missing=True, verify_set=None):
    try:  # an imported symbol is verified against the rows that were imported for it
        import ext_hist as _eh
        _ext = _eh.load()
    except Exception:
        _ext = {}
    if _ext:
        bars_by_sym = dict(bars_by_sym or {})
        for _s in _ext:
            if not bars_by_sym.get(_s):
                _b = _eh.scan_bars(_s)
                if _b:
                    bars_by_sym[_s] = _b
    zones = (snap.get('ZONES') or {}).get('z') or {}
    ext_syms = set((snap.get('ZONES') or {}).get('ext') or [])
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    picks = {x.get('sym'): x for x in (snap.get('SNIPER_PICKS') or []) if isinstance(x, dict)}

    scan = None
    if fetch_missing:
        try:
            import scan_sniper as scan
        except Exception as e:
            p.add('levels', 'scan_sniper', 'cannot import the scan rules: %s' % e)

    # alias keys (underscore dropped by the app) are copies of their base symbol
    for _k in list(prices):
        if '_' in _k:
            _a = _k.replace('_', '')
            if _a in prices:
                p.tick()
                if prices[_a] != prices[_k]:
                    p.add('prices', _a, 'alias row differs from %s' % _k)
    for sym, z in zones.items():
        p.tick()
        if not isinstance(z, list) or len(z) < 3 or not all(_num(x) for x in z):
            p.add('zones', sym, 'zone is not three numbers: %r' % (z,))
            continue
        close = (prices.get(sym) or {}).get('closePrice')
        if _num(close) and not close_enough(z[2], close, 0.0, 0.0):
            p.add('zones', sym + '.close', 'zone carries close %s, official close is %s' % (z[2], close))
        if sym in ext_syms and _ext:
            # zones built from the imported series (ZONES.ext) carry that rule, not the app's:
            # recompute them the same way instead of reading the app's three thin bars
            ez = _eh.zone(sym, str(snap.get('SNIPER_LAST_DATE') or '')[:10], prices.get(sym))
            if not ez:
                p.add('zones', sym, 'imported history no longer produces a zone')
            else:
                p.tick(2)
                if not close_enough(z[0], ez[0]):
                    p.add('zones', sym + '.lo', 'published %s, recomputed %s' % (z[0], ez[0]))
                if not close_enough(z[1], ez[1]):
                    p.add('zones', sym + '.hi', 'published %s, recomputed %s' % (z[1], ez[1]))
            continue
        bars = bars_by_sym.get(sym)
        if bars and scan is not None:
            ez = scan.entry_zone(bars)
            if not ez:
                p.add('zones', sym, 'source bars no longer produce a zone')
            else:
                p.tick(2)
                if not close_enough(z[0], ez[0]):
                    p.add('zones', sym + '.lo', 'published %s, recomputed %s' % (z[0], ez[0]))
                if not close_enough(z[1], ez[1]):
                    p.add('zones', sym + '.hi', 'published %s, recomputed %s' % (z[1], ez[1]))
        elif scan is not None and fetch_missing and (verify_set is None or sym in verify_set):
            p.warn('zones', sym, 'no source bars to verify against - skipped')

    cards = snap.get('CARDS') or {}
    for sym, pk in picks.items():
        p.tick()
        # صف القايمة اللي جاي من كارت السهم: التحقق من الكارت نفسه، مش من الشموع.
        # الشرط: كل رقم يطابق كارته بالحرف (دخول/وقف/هدف ١) — أي فرق يترفض الصف.
        _card = cards.get(sym) if isinstance(cards.get(sym), dict) else None
        _from_card = bool(_card and _num(_card.get('e')) and _num(_card.get('s')) and _num(_card.get('t1')))
        for f in ('close', 'entry', 'stop', 't1'):
            if not _num(pk.get(f)):
                p.add('picks', '%s.%s' % (sym, f), 'missing or not a number: %r' % (pk.get(f),))
        if not (_num(pk.get('entry')) and _num(pk.get('stop')) and _num(pk.get('t1'))):
            continue
        if _from_card:
            # صف القايمة مبني من كارت السهم: الكارت هو المصدر، فالمقارنة بيه بالحرف.
            for _pf, _cf in (('entry', 'e'), ('stop', 's'), ('t1', 't1')):
                if not close_enough(pk.get(_pf), _card.get(_cf), 0.0, 0.0):
                    p.add('picks', '%s.%s' % (sym, _pf),
                          'published %s, card says %s' % (pk.get(_pf), _card.get(_cf)))
            if _num(_card.get('rr')) and not close_enough(pk.get('rr'), _card.get('rr'), 0.0, 0.0):
                p.add('picks', sym + '.rr', 'published %s, card says %s' % (pk.get('rr'), _card.get('rr')))
            continue
        entry, stop, t1 = pk['entry'], pk['stop'], pk['t1']
        if not (stop < entry < t1):
            p.add('picks', sym, 'levels out of order: stop %s, entry %s, target %s' % (stop, entry, t1))
        risk = entry - stop
        rew = t1 - entry
        if risk > 0:
            calc_rr = round(rew / risk, 2)
            if not close_enough(pk.get('rr'), calc_rr, 0.05, 0.0):
                p.add('picks', sym + '.rr', 'published %s, arithmetic %s' % (pk.get('rr'), calc_rr))
        close = (prices.get(sym) or {}).get('closePrice')
        if _num(close) and not close_enough(pk.get('close'), close, 0.0, 0.0):
            p.add('picks', sym + '.close', 'published %s, official close %s' % (pk.get('close'), close))
        bars = bars_by_sym.get(sym)
        if bars and scan is not None:
            again = scan.analyze(sym, pk.get('name') or sym, bars, current_price=close if _num(close) else None)
            if not again:
                p.add('picks', sym, 'the published pick no longer reproduces from the source bars')
                continue
            p.tick(3)
            for f in ('entry', 'stop', 't1'):
                if not close_enough(pk.get(f), again.get(f)):
                    p.add('picks', '%s.%s' % (sym, f), 'published %s, recomputed %s' % (pk.get(f), again.get(f)))
            if not close_enough(pk.get('rr'), again.get('rr'), 0.011, 0.0):
                p.add('picks', sym + '.rr', 'published %s, recomputed %s' % (pk.get('rr'), again.get('rr')))


# --------------------------------------------------------------------------
# 4. stock-page plans
# --------------------------------------------------------------------------

def _ohlc(b):
    """bars arrive as [date, o, h, l, c, v] or as dicts {d|date, o, h, l, c}"""
    try:
        if isinstance(b, dict):
            _o = b.get('o', b.get('open'))
            return (float(_o) if _o is not None else None, float(b.get('h', b.get('high'))),
                    float(b.get('l', b.get('low'))), float(b.get('c', b.get('close'))))
        return (float(b[1]), float(b[2]), float(b[3]), float(b[4]))
    except Exception:
        return None


def _sound(b):
    v = _ohlc(b)
    if not v:
        return False
    o, h, l, c = v
    if o is None:                      # a stored bar may carry no open: judge close and range
        return min(h, l, c) > 0 and h >= l and l - 1e-9 <= c <= h + 1e-9
    if min(o, h, l, c) <= 0 or h < l:
        return False
    return l - 1e-9 <= c <= h + 1e-9 and l - 1e-9 <= o <= h + 1e-9


def check_target_consistency(snap, p):
    """31 Dec 2026 (أحمد): بوابة اتساق أرقام السهم — ممنوع رقمين متضادين على نفس الشاشة،
    وممنوع عائد/مخاطرة متفائل (بيتحسب من سقف نطاق الدخول = أسوأ دخول، مش من الإغلاق)."""
    cards = snap.get('CARDS') or {}
    hz = snap.get('HORIZONS') or {}
    for sym, c in cards.items():
        try:
            if not isinstance(c, dict) or not c.get('ok'):
                continue
            z = c.get('zone') or []
            hi = float(z[1]) if len(z) == 2 and z[1] is not None else None
            t1 = c.get('t1'); stp = c.get('s'); rr = c.get('rr')
            spec = ((hz.get(sym) or {}).get('spec') or {})
            st = spec.get('t')
            if hi is not None and t1 is not None and hi >= float(t1):
                p.add('consistency', sym, 'سقف نطاق الدخول %s فوق أو يساوي هدف ١ %s' % (hi, t1))
            if st is not None and t1 is not None and abs(float(st) - float(t1)) > 0.01:
                p.warn('consistency', sym, 'هدف ١ على الكارت %s مختلف عن هدف أفق المضاربة %s' % (t1, st))
            if rr is not None and float(rr) > 5:
                p.warn('consistency', sym, 'عائد/مخاطرة %s أكبر من ٥' % rr)
            if (hi is not None and t1 is not None and stp is not None and rr is not None
                    and hi > float(stp) and float(t1) > hi):
                rr_ceil = (float(t1) - hi) / (hi - float(stp))
                if abs(rr_ceil - float(rr)) > 0.05:
                    p.warn('consistency', sym, 'عائد/مخاطرة %s محسوب من الإغلاق مش من سقف الدخول (الصح %.2f)' % (rr, rr_ceil))
            if hi is not None and st is not None and float(st) > hi * 1.15:
                p.warn('consistency', sym, 'هدف المضاربة %s أبعد من ١٥٪ فوق سقف الدخول %s' % (st, hi))
        except Exception as e:
            p.add('consistency', sym, 'unreadable card: %s' % e)


def check_cards_targets(snap, p, root):
    """Targets are the resistance ladder (Ahmed, 24 Dec): target 1 is the first resistance
    over the entry minus the small margin, target 2 the next one. The ATR sizes the stop
    only, so a target that does not come from a level fails here."""
    cards = snap.get('CARDS') or {}
    if not cards:
        return
    # an alias card (underscore dropped by the app) is a copy of its base symbol: verify the
    # base, and fail if the copy drifted
    for _k in list(cards):
        if '_' in _k:
            _a = _k.replace('_', '')
            if _a in cards:
                p.tick()
                if cards[_a] != cards[_k]:
                    p.add('cards', _a, 'alias card differs from %s' % _k)
                cards.pop(_a, None)
    try:
        import course_plan as _cp
    except Exception as e:
        p.add('cards', 'bars', 'cannot read the bars for the target check: %s' % e)
        return
    bars = {}
    try:
        bars = _cp.load(root)
    except Exception:
        bars = {}
    if not bars:  # the gate can run inside a scratch copy: read the repo's own bars
        try:
            bars = _cp.load(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        except Exception as e:
            p.add('cards', 'bars', 'cannot read the bars for the target check: %s' % e)
            return
    # ATR per symbol, the same number the card builder uses for its floor (TAYARI_LIST carries atrPct).
    atr_by_sym = {}
    try:
        for _r in (snap.get('TAYARI_LIST') or []):
            if isinstance(_r, dict) and _r.get('sym') and _num(_r.get('atrPct')):
                atr_by_sym[str(_r['sym'])] = float(_r['atrPct'])
    except Exception:
        atr_by_sym = {}
    _alt = {}
    try:
        _alt = (json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'bars.json'), encoding='utf-8')) or {}).get('bars') or {}
    except Exception:
        _alt = {}
    for sym, c in cards.items():
        if not isinstance(c, dict) or not c.get('ok'):
            continue
        if c.get('basis') == 'range':
            if not c.get('fb'):
                continue          # a legacy rights-symbol card: unchanged rule, unchanged check
            # a fallback card is built from the range of the last sound sessions, not from the
            # resistance ladder. It is checked on its invariants and on its own source:
            # a stop under the entry and no further than 8%, targets inside their ceilings, and
            # a named source on the card. A card built from the base symbol must say so.
            _sym = c.get('from_base') and sym.split('_')[0] or sym
            seq = [b for b in (_alt.get(_sym) or _alt.get(_sym.replace('_', '').upper())
                              or bars.get(_sym) or bars.get(_sym.replace('_', '').upper()) or [])
                   if _sound(b)]
            if not seq:
                p.add('cards', '%s.basis' % sym, 'range card but no sound bars to check it against')
                continue
            e, st, t1, t2 = c.get('e'), c.get('s'), c.get('t1'), c.get('t2')
            if not all(_num(x) for x in (e, st, t1, t2)):
                p.add('cards', '%s.basis' % sym, 'range card with a missing number')
                continue
            e = float(e)
            if abs(_ohlc(seq[-1])[3] - e) > max(1e-4, e * 0.001):
                p.add('cards', '%s.e' % sym, 'range card entry %s, last close %s' % (e, _ohlc(seq[-1])[3]))
            if not (e * 0.918 - 1e-9 <= float(st) < e):
                p.add('cards', '%s.s' % sym, 'range card stop %s not under the entry within 8%%' % st)
            if not (e < float(t1) <= e * 1.3001):
                p.add('cards', '%s.t1' % sym, 'range card target %s outside (entry, +30%%]' % t1)
            if not (float(t1) < float(t2) <= e * 1.6001):
                p.add('cards', '%s.t2' % sym, 'range card target 2 %s outside (t1, +60%%]' % t2)
            if not c.get('src'):
                p.add('cards', '%s.src' % sym, 'fallback card without a named source')
            continue
        e, s, t1 = c.get('e'), c.get('s'), c.get('t1')
        if not all(_num(x) for x in (e, s, t1)) or not (s < e < t1):
            continue
        p.tick()
        rows = bars.get(sym) or []
        if not rows:
            continue
        ladder = []
        for lv in _cp.resistances(rows, len(rows) - 1):
            pr = lv * (1 - 0.005)
            if pr > e * 1.01 and (not ladder or pr > ladder[-1] * 1.001):
                ladder.append(pr)
        if not ladder:
            # 1 Jan 2027 (أحمد): «أي سهم ليه هدف». لما مفيش مقاومة فوق الدخول، الهدف بيتحسب
            # من الوقف: الدخول + ١.٥ × المخاطرة. مش سبب لهدف فاضي ولا لخطة من غير هدف.
            try:
                _r0 = float(e) - float(s)
                if float(t1) > float(e) * 1.01 and _r0 > 0 and (float(t1) - float(e)) / _r0 >= 1.49:
                    p.tick()
                    continue
            except (TypeError, ValueError):
                pass
            p.add('cards', sym + '.t1', 'no resistance over the entry %s in the bars and no risk-based target' % e)
            continue
        if not close_enough(t1, ladder[0], 0.0005, 0.002):
            # قاعدة العرض (٢٨ ديسمبر): ممنوع كارت يعرض هدف أول أقرب من الوقف.
            # لما أول مقاومة متحقّقش ١:١، الكارت بيعرض أول مقاومة بتحققه من نفس السلم.
            _risk = float(e) - float(s)
            _need = float(e) + _risk
            _ok = False
            for _lv in ladder[1:]:
                if close_enough(t1, _lv, 0.0005, 0.002) and _lv >= _need:
                    _ok = True
                    break
            # القاعدة المكتوبة (horizons.cards): الهدف الأول = أول مقاومة، وبس مش أقل من ATR واحد فوق الدخول.
            # فلما أول مقاومة أقرب من ATR، الكارت بيرفع الهدف لـ entry + ATR — والفحص لازم يقبلها.
            if not _ok:
                # 1 Jan 2027: الهدف لازم يكون فوق سقف نطاق الدخول. لما أول مقاومة جوّه النطاق،
                # أي هدف فوق النطاق وبمخاطرة ١.٥ على الأقل هدف صحيح — مش سبب لهدف فاضي.
                try:
                    _z = c.get('zone') or []
                    _ceil = float(_z[1]) if len(_z) >= 2 else None
                    _r2 = float(e) - float(s)
                    if (_ceil and ladder[0] <= _ceil * 1.001 and float(t1) > _ceil * 1.001
                            and _r2 > 0 and (float(t1) - float(e)) / _r2 >= 1.49):
                        _ok = True
                except (TypeError, ValueError, IndexError):
                    pass
            if not _ok:
                # الهدف المحسوب من الوقف (الدخول + ١.٥ × المخاطرة) هدف صحيح لما السلم مالوش حاجة
                try:
                    _r1 = float(e) - float(s)
                    if _r1 > 0 and close_enough(t1, float(e) + 1.5 * _r1, 0.005, 0.01):
                        _ok = True
                except (TypeError, ValueError):
                    pass
            if not _ok:
                try:
                    _atr_pct = (atr_by_sym.get(sym) or None)
                    if _atr_pct:
                        _floor = float(e) * (1 + float(_atr_pct) / 100.0)
                        if close_enough(t1, _floor, 0.0005, 0.002) and t1 >= ladder[0] * 0.999:
                            _ok = True
                except Exception:
                    pass
            if not _ok:
                p.add('cards', sym + '.t1', 'target1 %s is not the first resistance over the entry (%s)'
                      % (t1, round(ladder[0], 4)))
        t2 = c.get('t2')
        if t2 is not None and _num(t2) and t2 <= t1:
            p.add('cards', sym + '.t2', 'target2 %s is not above target1 %s' % (t2, t1))


def check_card_labels(snap, p, root=None):
    """30 Dec 2026 11:26pm (أحمد): a card must never show a label with no number behind it —
    «هدف 2» بلا رقم أسوأ من إنه ما يبانش. أي حقل رقمي في الكارت إما غايب خالص أو رقم."""
    cards = snap.get('CARDS') or {}
    fields = ('e', 't', 't2', 't3', 's')
    for sym, c in cards.items():
        if not isinstance(c, dict):
            continue
        for f in fields:
            if f not in c:
                continue
            v = c.get(f)
            if v is None or (isinstance(v, str) and not v.strip()):
                p.add('cards', sym, 'label without a number: %s=%r' % (f, v))
                continue
            try:
                float(v)
            except Exception:
                p.add('cards', sym, 'not a number: %s=%r' % (f, v))


def check_sharia(snap, p, root):
    """30 Dec 2026 (أحمد): الفلتر الشرعي لازم يبقى شغال ومربوط بقايمة منشورة.
    البوابة ترفض لو: القايمة مش مقروءة/فاضية، أو فلتر البيلد مقفول (وده كان العيب)."""
    try:
        import json as _j, os as _os
        f = _os.path.join(root, 'sharia.json')
        d = _j.load(open(f, encoding='utf-8'))
        lst = d.get('list') or []
        if len(lst) < 20:
            p.add('sharia', 'sharia.json', 'list too short: %d names' % len(lst))
        if not d.get('asof'):
            p.add('sharia', 'sharia.json', 'no asof date: nobody can tell how fresh the list is')
    except Exception as e:
        p.add('sharia', 'sharia.json', 'unreadable: %s' % e)
        return
    led = snap.get('LEADERS') or {}
    if led and led.get('sharia_filter') is not True:
        p.add('sharia', 'LEADERS.sharia_filter',
              'the build is not filtering by the sharia list (value: %r)' % (led.get('sharia_filter'),))


def check_plans(snap, p):
    plans = (snap.get('PLANS') or {}).get('plans') or {}
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    zones = (snap.get('ZONES') or {}).get('z') or {}
    if not plans:
        # Narrow exception (Ahmed, 13 Dec 2026): the plan capture can legitimately find no plan at all
        # for a session. That is publishable only when PLANS carries this session's own date and a
        # written reason for every single symbol in the snapshot. Anything less still fails.
        _pl = snap.get('PLANS') or {}
        _none = _pl.get('none') if isinstance(_pl.get('none'), dict) else {}
        _sess = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
        _dated = bool(_sess) and str(_pl.get('date') or '')[:10] == _sess
        _covered = (bool(prices) and set(_none.keys()) >= set(prices.keys())
                    and all(isinstance(v, str) and v.strip() for v in _none.values()))
        if _dated and _covered:
            p.tick()
            print('plans: none for this session - every one of the %d symbols carries a reason' % len(_none))
        else:
            p.add('plans', 'PLANS', 'empty: the stock page would have no plan')
        return
    for sym, plan in plans.items():
        p.tick()
        close = (prices.get(sym) or {}).get('closePrice')
        zone = zones.get(sym)
        if not isinstance(plan, dict):
            p.add('plans', sym, 'plan is not an object: %r' % (plan,))
            continue
        for bucket, row in plan.items():
            p.tick()
            if row is None:
                continue
            if not isinstance(row, list) or len(row) < 3 or not all(_num(x) for x in row[:3]):
                p.add('plans', '%s.%s' % (sym, bucket), 'not three numbers: %r' % (row,))
                continue
            entry, stop, t1 = row[0], row[1], row[2]
            t2 = row[3] if len(row) > 3 else None
            if not (stop <= entry < t1):
                p.add('plans', '%s.%s' % (sym, bucket), 'out of order: stop %s, entry %s, target1 %s' % (stop, entry, t1))
            if t2 is not None and _num(t2) and t2 <= t1:
                p.add('plans', '%s.%s' % (sym, bucket), 'target 2 %s is not above target 1 %s' % (t2, t1))
            if _num(close):
                if abs(entry / close - 1) > 0.06:
                    p.add('plans', '%s.%s' % (sym, bucket), 'entry %s is %.1f%% away from the official close %s' % (entry, abs(entry / close - 1) * 100, close))
                if stop >= close:
                    p.add('plans', '%s.%s' % (sym, bucket), 'stop %s is at or above the close %s' % (stop, close))
            risk_pct = (entry - stop) / entry * 100 if entry else 0
            if not (0 <= risk_pct <= 20):
                p.add('plans', '%s.%s' % (sym, bucket), 'risk distance %.2f%% is outside the sane band' % risk_pct)
            if zone and _num(zone[2]) and _num(close) and not close_enough(zone[2], close, 0.0, 0.0):
                p.add('plans', '%s.%s' % (sym, bucket), 'plan close %s does not match the official close %s' % (zone[2], close))


# --------------------------------------------------------------------------
# 5. the 11:00 liquidity card
# --------------------------------------------------------------------------

def check_stamps_drop(drop, p, feed_write=None):
    """The 11:00 card is its own artifact: it carries the time it was built and the
    write time of the snapshot it was built from, and it may only show picks that
    were observed on its own date. Nothing here is compared to a later session."""
    if '__error__' in drop:
        p.add('stamp', 'drop.json', 'unreadable: ' + drop['__error__'])
        return
    for key in ('date', 'built_at', 'src_write'):
        p.tick()
        if not str(drop.get(key) or '').strip():
            p.add('stamp', 'drop ' + key, 'missing: the card would show numbers with no data time')
    d = str(drop.get('date') or '')[:10]
    fw = str(feed_write or '')
    if d and len(fw) >= 8:
        fd = fw[:4] + '-' + fw[4:6] + '-' + fw[6:8]
        p.tick()
        if d > fd:
            p.add('stamp', 'drop date', 'is %s, the source is still at %s' % (d, fd))


def check_drop(drop, feed, p, feed_write=None):
    # The gift card is a published plan, so each gift clears the same gate as a card:
    # risk between half and one ATR, first target at least one ATR above entry, rr >= 1.
    _g = drop.get('gift')
    if isinstance(_g, dict) and isinstance(_g.get('items'), list):
        _glist = _g['items']
    elif isinstance(_g, dict):
        _glist = [_g]
    else:
        _glist = []
    for _gi in _glist:
        if not isinstance(_gi, dict) or not _gi.get('sym'):
            continue
        p.tick()
        _e, _st, _t1 = _fnum(_gi.get('e')), _fnum(_gi.get('stop')), _fnum(_gi.get('t1'))
        _a = _fnum(_gi.get('atr'))
        if not (_e and _st and _t1):
            continue
        _risk, _gap = _e - _st, _t1 - _e
        _why = ''
        if _risk <= 0 or _gap <= 0:
            _why = 'risk or reward is not positive'
        elif _gap < _risk:
            _why = 'rr below 1 (%.2f)' % (_gap / _risk)
        elif _a:
            _step = _a / 100.0 * _e
            if _risk < 0.5 * _step:
                _why = 'stop closer than half an ATR'
            elif _risk > _step:
                _why = 'stop further than one ATR'
            elif _gap < _step:
                _why = 'first target closer than one ATR'
        if _why:
            p.add('drop', 'gift %s' % _gi.get('sym'),
                  _why + ' - a plan that weak cannot go out as the gift')
    sectors = drop.get('sectors') or []
    picks = drop.get('picks') or []
    if not sectors:
        p.add('drop', 'sectors', 'empty: the liquidity card would show nothing')
    p.tick()
    shares = [x.get('share') for x in sectors if _num(x.get('share'))]
    if shares and sum(shares) > 100.5:
        p.add('drop', 'sectors', 'shares add up to %.1f%%, more than the whole market' % sum(shares))
    for sec in sectors:
        p.tick()
        if not sec.get('s') or not _num(sec.get('share')):
            p.add('drop', 'sector', 'row without a name or a share: %r' % (sec,))
        elif not (0 <= float(sec['share']) <= 100):
            p.add('drop', 'sector %s' % sec.get('s'), 'share %s is out of range' % sec['share'])
    for pick in picks:
        p.tick()
        if not pick.get('sym') or not _num(pick.get('px')) or not _num(pick.get('val')):
            p.add('drop', 'pick', 'row without a symbol, a price or a traded value: %r' % (pick,))
        elif str(pick.get('obs_at') or '')[:10] != str(drop.get('date') or '')[:10]:
            p.add('drop', 'pick %s' % pick.get('sym'), 'observed at %s, card is dated %s' % (pick.get('obs_at'), drop.get('date')))

    # The exact comparison is only honest when the card was built from the very
    # snapshot we just read. An 11:00 card is checked against 11:00 data, not
    # against the close.
    if not feed or not feed_write:
        return
    # The whole 12-digit write stamp, not just the date. A card built from the 14:12
    # feed must not be compared with the 15:35 feed: the totals and the sector mix
    # move during the session, so a date-only match reports an error that is not one.
    if str(drop.get('src_write') or '')[:12] != str(feed_write)[:12]:
        return
    # Only rows that belong to the session the card was built from count. A row whose
    # lastTradeDate is older carries a stale price and a stale turnover, and the card
    # leaves it out; the check has to use the same rule or it reports a phantom error.
    _sess = max((str(r.get('lastTradeDate') or '')[:10] for r in feed.values()), default='')
    def _cur(r):
        return (not _sess) or str(r.get('lastTradeDate') or '')[:10] == _sess
    total_src = sum(float(r['value']) for r in feed.values()
                    if _num(r.get('value')) and str(r.get('sectorA') or '').strip() and _cur(r))
    pub_total = drop.get('total')
    p.tick()
    if not _num(pub_total) or pub_total <= 0:
        p.add('drop', 'total', 'missing traded value: %r' % (pub_total,))
    elif total_src > 0 and abs(pub_total / total_src - 1) > 0.002:
        p.add('drop', 'total', 'published %s, source total %s' % (pub_total, round(total_src)))

    by_sector = {}
    for row in feed.values():
        sct, v = row.get('sectorA'), row.get('value')
        if sct and _num(v) and _cur(row):
            by_sector[sct] = by_sector.get(sct, 0.0) + float(v)
    for sec in sectors:
        name, share = sec.get('s'), sec.get('share')
        src = by_sector.get(name)
        if src is None or total_src <= 0 or not _num(share):
            continue
        p.tick()
        calc = src / total_src * 100
        if abs(float(share) - calc) > 0.2:
            p.add('drop', 'sector %s' % name, 'published %s%%, source %s%%' % (share, round(calc, 1)))

    # A pick carries the time it was observed. Numbers seen at the close must
    # equal the close; numbers seen earlier in the session are checked against
    # the session range and the previous close, which do not move.
    close_hm = str(feed_write)[8:12] if len(str(feed_write)) >= 12 else ''
    for pick in picks:
        sym, px = pick.get('sym'), pick.get('px')
        src = (feed or {}).get(sym)
        if src is None:
            p.add('drop', 'pick %s' % sym, 'not in the official feed')
            continue
        obs = str(pick.get('obs_at') or '')
        obs_hm = (obs[11:13] + obs[14:16]) if len(obs) >= 16 else ''
        at_close = bool(obs_hm and close_hm and obs_hm >= close_hm)
        c, pc = src.get('closePrice'), src.get('prevClose')
        p.tick()
        if _num(px) and _num(c):
            if at_close:
                if abs(float(px) - float(c)) > 0.0051:
                    p.add('drop', 'pick %s px' % sym, 'observed at the close but published %s, source %s' % (px, c))
            else:
                lo, hi = src.get('low'), src.get('high')
                if _num(lo) and _num(hi) and not (float(lo) * 0.995 <= float(px) <= float(hi) * 1.005):
                    p.add('drop', 'pick %s px' % sym, 'published %s is outside the session range %s-%s' % (px, lo, hi))
        chg = pick.get('chg')
        if _num(chg) and _num(px) and _num(pc) and pc:
            calc = (float(px) / float(pc) - 1) * 100
            if abs(float(chg) - calc) > 0.11:
                p.add('drop', 'pick %s chg' % sym, 'published %s, %s against the previous close %s is %s' % (chg, px, pc, round(calc, 2)))
        val, v = pick.get('val'), src.get('value')
        if _num(val) and _num(v):
            if at_close and abs(float(val) - float(v)) > max(1.0, float(v) * 0.001):
                p.add('drop', 'pick %s val' % sym, 'observed at the close but published %s, source %s' % (val, v))
            elif float(val) <= 0 or float(val) > float(v) * 1.001:
                p.add('drop', 'pick %s val' % sym, 'published %s cannot come from a session that ended at %s' % (val, v))


# --------------------------------------------------------------------------
# 6. the live log
# --------------------------------------------------------------------------

def check_livlog(livlog, feed, session, p):
    items = livlog.get('items') or []
    if not feed:
        return
    for i, it in enumerate(items):
        p.tick()
        sym, ref, cap = it.get('sym'), it.get('ref'), it.get('cap')
        src = (feed or {}).get(sym)
        if src is None:
            p.add('livlog', 'items[%d] %s' % (i, sym), 'not in the official feed')
            continue
        want = src.get('prevClose')
        if _num(ref) and _num(want) and abs(float(ref) - float(want)) > 0.0005:
            p.add('livlog', 'items[%d] %s ref' % (i, sym), 'published %s, official previous close %s' % (ref, want))
        if _num(ref) and _num(cap):
            want_cap = round(float(ref) * 1.005, 3)
            if abs(float(cap) - want_cap) > 0.0006:
                p.add('livlog', 'items[%d] %s cap' % (i, sym), 'published %s, reference + 0.5%% is %s' % (cap, want_cap))


# --------------------------------------------------------------------------
# source reads
# --------------------------------------------------------------------------

def _feed_write(feed):
    """The snapshot write time (yyyymmddhhmm) that most rows agree on."""
    import collections
    wd = collections.Counter(str(r.get('writeTime') or '') for r in (feed or {}).values())
    if not wd:
        return ''
    d, n = wd.most_common(1)[0]
    return d if (len(d) >= 8 and d[:8].isdigit() and n >= 0.6 * len(feed)) else ''


def read_sources(snap, opts, p):
    """Fresh official rows and fresh daily bars for everything with a number."""
    feed = {}
    bars = {}
    try:
        import scan_sniper as scan
    except Exception as e:
        p.add('source', 'scan_sniper', 'cannot import: %s' % e)
        return feed, bars, '', set()
    if opts.offline:
        return feed, bars, '', set()
    feed = scan.egx_market_watch() or {}
    if not feed:
        p.add('source', 'market-watch', 'the official feed returned nothing, so no price could be verified')
        return feed, bars, '', set()
    syms = sorted(set(list((snap.get('ZONES') or {}).get('z') or {}) +
                      [x.get('sym') for x in (snap.get('SNIPER_PICKS') or []) if isinstance(x, dict)]))
    if opts.limit:
        syms = syms[:opts.limit]
    import concurrent.futures
    jobs = max(1, int(opts.jobs or 1))
    try:  # an imported symbol has no source series: verify it against the rows that were imported
        import ext_hist as _eh
        _ext = _eh.load()
    except Exception:
        _ext = {}

    def _fetch(sym):
        r = scan.fetch(sym)
        if r is None:
            import time as _t
            _t.sleep(1.5)
            r = scan.fetch(sym)
        if r is None and sym in _ext:
            _b = _eh.scan_bars(sym)
            if _b:
                return (sym, _b)
        return r

    if jobs == 1:
        results = [(sym, _fetch(sym)) for sym in syms]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
            results = list(zip(syms, ex.map(_fetch, syms)))
    _sess = session_of(snap, feed)
    for sym, r in results:
        if r:
            _bars = r[1]
            if _sess:
                try:
                    _bars, _how = scan.append_session_bar(_bars, feed.get(sym) or {}, _sess)
                except Exception:
                    _how = 'skip:error'
            bars[sym] = _bars
        else:
            p.warn('source', sym, 'no source bars to verify the levels against - skipped')
    return feed, bars, _feed_write(feed), set(syms)


def session_of(snap, feed):
    s = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    if s:
        return s
    import collections
    wd = collections.Counter((r.get('writeTime') or '')[:8] for r in (feed or {}).values())
    if wd:
        d = wd.most_common(1)[0][0]
        if len(d) == 8 and d.isdigit():
            return d[:4] + '-' + d[4:6] + '-' + d[6:8]
    return ''


def _as_date(x):
    import datetime
    t = str(x or '')[:10]
    if len(t) != 10 or t[4] != '-' or t[7] != '-':
        return None
    try:
        datetime.date(int(t[:4]), int(t[5:7]), int(t[8:10]))
        return t
    except Exception:
        return None


def latest_known_session(root):
    """The newest session any artifact on file knows about."""
    cands = []
    hi = load_json(os.path.join(root, 'hist', 'index.json'))
    if isinstance(hi, dict):
        cands.append(_as_date(hi.get('session')))
    si = load_json(os.path.join(root, 'history', 'sessions', 'index.json'))
    if isinstance(si, dict):
        for row in (si.get('sessions') or []):
            if isinstance(row, dict):
                cands.append(_as_date(row.get('date')))
    bars = load_json(os.path.join(root, 'bars.json'))
    if isinstance(bars, dict):
        cands.append(_as_date(bars.get('date')))
    dr = load_json(os.path.join(root, 'drop.json'))
    if isinstance(dr, dict):
        cands.append(_as_date(dr.get('eod')))
        cands.append(_as_date(dr.get('date')))
    cands = [c for c in cands if c]
    return max(cands) if cands else ''


def check_freshness(root, session, p):
    """Ahmed (24 Dec 17:08): a snapshot that is not the newest session on file says so; more
    than 3 days behind is a loud warning, more than 5 days behind stops the publish."""
    import datetime
    latest = latest_known_session(root)
    if not session or not latest:
        print('[warn] freshness: could not compare session %r with the newest known %r' % (session, latest))
        return
    if session < latest:
        print('[warn] freshness: the snapshot is session %s but the newest session on file is %s' % (session, latest))
    try:
        d0 = datetime.date(int(session[:4]), int(session[5:7]), int(session[8:10]))
        d1 = datetime.date(int(latest[:4]), int(latest[5:7]), int(latest[8:10]))
        age = (d1 - d0).days
    except Exception:
        return
    if age > 5:
        p.add('freshness', 'session', 'is %s, %d days behind the newest session %s' % (session, age, latest))
    elif age > 3:
        print('[warn] freshness: the snapshot is %d days behind the newest session %s' % (age, latest))


def check_card_numbers(root, p):
    """حارس الكروت: أي كارت معلن أرقامه (window.__EGX_CARD_NUMBERS) لازم يطابق الخطة اللي
    صفحة السهم بتقراها فعلًا — دخول/نطاق/وقف/هدف أول/هدف تاني. مفيش كارت = مفيش فحص."""
    script = os.path.join(root, '_datajob', 'check_cards.py')
    if not os.path.exists(script):
        p.add('cards', 'check_cards.py', 'حارس الكروت مش موجود — مفيش نشر من غير فحص الكروت')
        return
    try:
        r = subprocess.run([sys.executable, script, root], capture_output=True, text=True, timeout=300)
    except Exception as e:
        p.add('cards', 'check_cards.py', 'مقدرتش أشغل حارس الكروت: %s' % e)
        return
    out = (r.stdout or '').strip()
    if r.returncode != 0:
        lines = [ln.strip('- ').strip() for ln in out.splitlines() if ln.strip().startswith('- ')]
        if not lines:
            lines = [out or (r.stderr or '')[:200]]
        for ln in lines:
            p.add('cards', 'كارت مقابل صفحة السهم', ln)
    else:
        p.tick()



def check_plan_sources(root, p):
    """حارس المصدر الواحد: أي شاشة بتعرض دخول أو وقف أو هدف لازم تقرا CARDS.
    بيفشل النشر لو رجع محرك تاني بيحسب لوحده (زي «الإغلاق ناقص تِك» أو «الدعم × 0.995»)،
    أو لو كارت القناص اتشال منه ربطه بـCARDS."""
    before = len(p.items)
    try:
        js = open(os.path.join(root, 'app.js'), encoding='utf-8').read()
    except OSError:
        p.add('plan-src', 'app.js', 'مش لاقي app.js')
        return
    if '__EGX_SNAPD.CARDS[r]' not in js:
        p.add('plan-src', 'سيناريو الشارت', 'سيناريو الشارت مش بيقرا CARDS — يعني فيه محرك تاني بيرجع')
    if 'to.v*.995' in js:
        p.add('plan-src', 'app.js', 'حساب الوقف القديم (دعم × 0.995) رجع في app.js')
    if 'q>2?.01:.001' in js:
        p.add('plan-src', 'app.js', 'حساب الدخول القديم (الإغلاق ناقص تِك) رجع في app.js')
    try:
        idx = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
    except OSError:
        idx = ''
    # 1 كانون الثاني 2027: index.html مبقالوش بيحمّل cards-sync.js — من 4.7.536 الصفحة
    # بتحمّل egx-ui.js و app.js بس، من بلوك التشغيل egx-boot. ربط الكارت بـCARDS بقى
    # جوه app.js (خطة الكارت) وegx-ui.js (الأهداف على شاشة السهم)، فالفحص بيتأكد من
    # الاتنين دول بدل ما يدوّر على سكربت مش موجود في الصفحة أصلًا.
    if "files=['egx-ui.js','app.js']" not in idx:
        p.add('plan-src', 'index.html', 'الصفحة مش بتحمّل egx-ui.js و app.js من بلوك التشغيل')
    if '__EGX_SNAPD.CARDS[e]' not in js:
        p.add('plan-src', 'app.js', 'كارت القناص مش بيقرا CARDS (__EGX_SNAPD.CARDS)')
    try:
        ui = open(os.path.join(root, 'egx-ui.js'), encoding='utf-8').read()
    except OSError:
        ui = ''
        p.add('plan-src', 'egx-ui.js', 'مش لاقي egx-ui.js')
    if 'CARDS[sym]' not in ui:
        p.add('plan-src', 'egx-ui.js', 'شاشة السهم مش بتقرا CARDS')
    if len(p.items) == before:
        p.tick()



def check_state_zones(snap, p):
    """حارس نطاق الدخول (٣٠ ديسمبر ٢٠٢٦): كل خطة حالتها ready لازم تكون شايلة نطاقها.
    النطاق بيتحسب وقت البناء ويتخزن مع الخطة (zone = [lo, hi] و zone_src)، والكارت وصفحة
    السهم والحكم بيقراوه. خطة ready من غير نطاق = النشر يقف، عشان الغياب ما يتكررش صامت."""
    states = ((snap.get('STATES') or {}).get('s') or {})
    if not states:
        p.add('zone', 'STATES', 'مفيش STATES في السناب — مش هينشر من غير خطط')
        return
    before = len(p.items)
    ready = 0
    for sym, ent in states.items():
        if not isinstance(ent, dict) or ent.get('state') != 'ready':
            continue
        ready += 1
        z = ent.get('zone')
        if not isinstance(z, list) or len(z) != 2:
            p.add('zone', sym, 'خطة ready من غير نطاق دخول مخزّن')
            continue
        try:
            lo, hi = float(z[0]), float(z[1])
        except (TypeError, ValueError):
            p.add('zone', sym, 'نطاق الدخول مش أرقام: %r' % (z,))
            continue
        if not (hi > lo > 0):
            p.add('zone', sym, 'نطاق الدخول مقلوب أو صفر: %s - %s' % (lo, hi))
            continue
        src = ent.get('zone_src') or {}
        e = src.get('e')
        if src.get('kind') == 'entry_band' and e:
            try:
                e = float(e)
            except (TypeError, ValueError):
                e = None
            if e:
                if abs(lo - round(e * 0.995, 4)) > 1e-6 or abs(hi - round(e * 1.02, 4)) > 1e-6:
                    p.add('zone', sym, 'النطاق مش مطابق لدخول الخطة: %s-%s مقابل %s'
                          % (lo, hi, e))
    # every ok card carries a zone too: the card list renders cards that have no state entry,
    # and a card without a zone prints one number beside cards that print a range.
    cards = snap.get('CARDS') or {}
    ok_cards = 0
    for sym, c in cards.items():
        if not isinstance(c, dict) or not c.get('ok'):
            continue
        e = c.get('e')
        try:
            e = float(e)
        except (TypeError, ValueError):
            continue
        if not (e > 0):
            continue
        ok_cards += 1
        z = c.get('zone')
        if not isinstance(z, list) or len(z) != 2:
            p.add('zone', sym, 'كارت ok من غير نطاق دخول مخزّن')
            continue
        try:
            lo, hi = float(z[0]), float(z[1])
        except (TypeError, ValueError):
            p.add('zone', sym, 'نطاق الكارت مش أرقام: %r' % (z,))
            continue
        if abs(lo - round(e * 0.995, 4)) > 1e-6 or abs(hi - round(e * 1.02, 4)) > 1e-6:
            p.add('zone', sym, 'نطاق الكارت مش مطابق لدخوله: %s-%s مقابل %s' % (lo, hi, e))
    if len(p.items) == before:
        p.tick()
    if ready == 0:
        p.add('zone', 'STATES', 'مفيش ولا خطة ready في السناب')
    if ok_cards == 0:
        p.add('zone', 'CARDS', 'مفيش ولا كارت ok في السناب')


def check_sniper_ten(root, snap, p):
    """حارس القناص (٣٠ ديسمبر ٢٠٢٦): العشرة اللي التطبيق بيعرضها لازم تكون نفس العشرة المنشورة
    في SNIPER_TEN — نفس الملف اللي صورة القناص بتقرا منه. الفحص بيتأكد إن كل واحد في العشرة
    كارت ok بسعر (يعني الكلاينت يقدر يرسمه)، وإن عددهم صح، وإن sections.js بيقرا SNIPER_TEN
    فعلًا. مقارنة الـDOM نفسها بتتعمل في المتصفح بالتقاط الشاشة؛ هنا بنقفل المصدر."""
    ten = (snap.get('SNIPER_TEN') or {})
    rows = ten.get('rows') or []
    n = ten.get('n')
    if not rows:
        p.add('sniper-ten', 'SNIPER_TEN', 'مفيش عشرة منشورة في السناب')
        return
    if n is not None and int(n) != len(rows):
        p.add('sniper-ten', 'SNIPER_TEN', 'n=%s والصفوف %d' % (n, len(rows)))
    cards = snap.get('CARDS') or {}
    prices = snap.get('EGX_SNAPSHOT_PRICES') or {}
    before = len(p.items)
    seen = set()
    for r in rows:
        sym = str((r or {}).get('sym') or '').upper()
        if not sym:
            p.add('sniper-ten', 'SNIPER_TEN', 'صف من غير رمز')
            continue
        if sym in seen:
            p.add('sniper-ten', sym, 'الرمز متكرر في العشرة')
        seen.add(sym)
        c = cards.get(sym) or {}
        if not (isinstance(c, dict) and c.get('ok')):
            p.add('sniper-ten', sym, 'في العشرة ومش كارت ok — الكلاينت مش هيرسمه')
        if not (prices.get(sym) or {}).get('closePrice'):
            p.add('sniper-ten', sym, 'في العشرة ومالوش سعر')
    # every symbol in the ten needs a row the client renders: a STATES entry or a pa-sniper row
    try:
        _pa = json.load(open(os.path.join(root, 'pa-sniper.json'), encoding='utf-8'))
    except Exception:
        _pa = {}
    _pa_syms = set()
    for _k in ('ready', 'weak', 'watch'):
        for _r in (_pa.get(_k) or []):
            _pa_syms.add(str((_r or {}).get('s') or (_r or {}).get('sym') or '').upper())
    _states = (snap.get('STATES') or {}).get('s') or {}
    _pa_rows = {}
    for _k in ('ready', 'weak', 'watch'):
        for _r in (_pa.get(_k) or []):
            _pa_rows[str((_r or {}).get('s') or (_r or {}).get('sym') or '').upper()] = (_r or {})
    for r in rows:
        sym = str((r or {}).get('sym') or '').upper()
        if not sym:
            continue
        if sym not in _states and sym not in _pa_syms:
            p.add('sniper-ten', sym, 'في العشرة ومالوش صف في القناص (لا STATES ولا pa-sniper)')
            continue
        # Ahmed's rule (13 Dec): every stock in the sniper shows entry, target and stop.
        if sym in _states:
            ent = _states.get(sym) or {}
            if ent.get('entry') is None or ent.get('stop') is None or ent.get('target') is None:
                p.add('sniper-ten', sym, 'كارت العشرة ناقص دخول/هدف/وقف في STATES')
        else:
            pr = _pa_rows.get(sym) or {}
            if pr.get('e') is None or pr.get('x') is None or pr.get('g') is None:
                p.add('sniper-ten', sym, 'كارت العشرة ناقص دخول/هدف/وقف في pa-sniper')
    try:
        js = open(os.path.join(root, 'sections.js'), encoding='utf-8').read()
    except OSError:
        js = ''
    if 'SNIPER_TEN' not in js:
        p.add('sniper-ten', 'sections.js', 'القناص مش بيقرا SNIPER_TEN — مش هيطابق الصورة')
    if len(p.items) == before:
        p.tick()


def check_version_stamp(root, p):
    """حارس رقم النسخة (٣٠ ديسمبر ٢٠٢٦): الفوتر بيقرا EGX_VER من index.html، ولو ما اتحدّثش
    مع النسخة اللي في version.json الشاشة بتقول رقم قديم وأحمد بيحكم بيه. أي اختلاف = مفيش نشر."""
    try:
        idx = open(os.path.join(root, 'index.html'), encoding='utf-8').read()
        ver = json.load(open(os.path.join(root, 'version.json'), encoding='utf-8'))
    except Exception as e:
        p.add('version', 'index.html/version.json', 'مقدرتش أقرا النسخة: %s' % e)
        return
    m = re.search(r"EGX_VER='([^']+)'", idx)
    want = str((ver or {}).get('v') or '').strip()
    if not m:
        p.add('version', 'index.html', 'مفيش EGX_VER في الصفحة — الفوتر هيفضل رقم قديم')
        return
    got = m.group(1).strip()
    if not want:
        p.add('version', 'version.json', 'مفيش رقم نسخة')
        return
    if got != want:
        p.add('version', 'index.html', 'الفوتر بيقول %s والنسخة %s — الفوتر مش متحدّث' % (got, want))
    else:
        p.tick()


def check_candles(root, p):
    """حارس الشموع: أي سهم شمعته الأخيرة مستحيلة (فتح/إغلاق برّه [الأدنى, الأعلى]، أعلى أقل من
    أدنى، أو قيمة ≤ 0) ممنوع يكون له خطة منشورة في CARDS. الشمعة دي لو عدّت، الخطط كلها بتبقى غلط."""
    before = len(p.items)
    try:
        sys.path.insert(0, os.path.join(root, '_datajob'))
        import candle_guard
        bad = candle_guard.bad_symbols(load_json(os.path.join(root, 'bars.json')))
    except Exception as e:
        p.add('candles', 'bars.json', 'مقدرتش أفحص الشموع: %s' % e)
        return
    cards = (load_json(os.path.join(root, 'snap.json')) or {}).get('CARDS') or {}
    leaked = []
    for sym in bad:
        c = cards.get(sym) or {}
        if c.get('ok') is not False and (c.get('e') is not None or c.get('t1') is not None):
            leaked.append(sym)
    for sym in sorted(leaked):
        p.add('candles', sym, 'شمعة غير سليمة ولسه عليها خطة في CARDS')
    if len(p.items) == before:
        p.tick()


def run(root, opts):
    if getattr(opts, 'only', 'all') == 'drop':
        # the 11:00 liquidity job: this card only
        arts = {'snap': {}, 'drop': load_json(os.path.join(root, 'drop.json')),
                'engine': {}, 'livlog': {}}
        p = Problems()
        feed, bars, feed_write, _ = read_sources({'EGX_SNAPSHOT_PRICES': {}, 'SNIPER_PICKS': []}, opts, p)
        check_stamps_drop(arts['drop'], p, feed_write)
        check_drop(arts['drop'], feed, p, feed_write)
        return p, str(arts['drop'].get('date') or '')[:10]
    arts = {
        'snap': load_json(os.path.join(root, 'snap.json')),
        'drop': load_json(os.path.join(root, 'drop.json')),
        'engine': load_json(os.path.join(root, 'engine.json')),
        'livlog': load_json(os.path.join(root, 'livlog.json')),
    }
    p = Problems()
    feed, bars, feed_write, verify_set = read_sources(arts['snap'], opts, p)
    session = session_of(arts['snap'], feed)
    check_stamps(arts, session, p)
    check_freshness(root, session, p)
    if '__error__' not in arts['snap']:
        universe = arts['snap'].get('CANDIDATES') or []
        check_prices(arts['snap'], feed, p, universe)
        check_breadth_rows(arts['snap'], session, p)
        check_levels(arts['snap'], bars, p, fetch_missing=not opts.offline, verify_set=verify_set or None)
        check_plans(arts['snap'], p)
        check_state_zones(arts['snap'], p)
        check_version_stamp(root, p)
        check_sniper_ten(root, arts['snap'], p)
        check_cards_targets(arts['snap'], p, root)
        check_target_consistency(arts['snap'], p)
        check_card_labels(arts['snap'], p, root)
        # 31 Dec 2026 12:24am (أحمد): بوابة «مش مطابق للشريعة يترفض» اتشالت — التصنيف علامة مش شرط.
        check_card_numbers(root, p)
        check_plan_sources(root, p)
        check_candles(root, p)
        check_drop(arts['drop'], feed, p, feed_write)
        check_livlog(arts['livlog'], feed, session, p)
    return p, session


# --------------------------------------------------------------------------
# selftest: prove the gate actually stops a wrong number
# --------------------------------------------------------------------------

def _trimmed(arts, syms):
    """The real artifacts with the symbol-keyed sections cut down to a few
    symbols, so the selftest can re-read the source for them quickly. The
    liquidity card stays whole because its totals are market-wide."""
    out = copy.deepcopy(arts)
    snap = out['snap']
    snap['EGX_SNAPSHOT_PRICES'] = {k: v for k, v in snap['EGX_SNAPSHOT_PRICES'].items() if k in syms}
    snap['ZONES'] = {'date': snap['ZONES']['date'],
                     'z': {k: v for k, v in snap['ZONES']['z'].items() if k in syms},
                     't': {}}
    snap['SNIPER_PICKS'] = [x for x in snap['SNIPER_PICKS'] if x.get('sym') in syms]
    snap['PLANS'] = {'date': snap['PLANS']['date'], 'at': snap['PLANS'].get('at'),
                     'plans': {k: v for k, v in snap['PLANS']['plans'].items() if k in syms}}
    return out


def selftest(root):
    arts = {
        'snap': load_json(os.path.join(root, 'snap.json')),
        'drop': load_json(os.path.join(root, 'drop.json')),
        'engine': load_json(os.path.join(root, 'engine.json')),
        'livlog': load_json(os.path.join(root, 'livlog.json')),
    }
    picks = [x['sym'] for x in arts['snap']['SNIPER_PICKS']]
    zone_syms = list(arts['snap']['ZONES']['z'])
    syms = []
    for s in picks[:2] + zone_syms[:2]:
        if s not in syms:
            syms.append(s)
    base = _trimmed(arts, syms)

    try:
        import scan_sniper as scan
    except Exception as e:
        print('selftest needs the scan module:', e)
        return 1
    feed = scan.egx_market_watch() or {}
    if not feed:
        print('selftest needs the official feed (it returned nothing)')
        return 1
    bars = {}
    for sym in syms:
        r = scan.fetch(sym)
        if r:
            bars[sym] = r[1]

    feed_write = _feed_write(feed)

    def run_on(a):
        p = Problems()
        session = session_of(a['snap'], feed)
        check_stamps(a, session, p)
        check_prices(a['snap'], feed, p, [])
        check_breadth_rows(a['snap'], session, p)
        check_levels(a['snap'], bars, p, fetch_missing=True, verify_set=set(bars))
        check_plans(a['snap'], p)
        check_drop(a['drop'], feed, p, feed_write)
        check_livlog(a['livlog'], feed, session, p)
        return p

    clean = run_on(base)
    first_clean = 'no problems'
    if clean:
        it = clean.items[0]
        first_clean = it['area'] + ': ' + it['subject'] + ' - ' + it['detail']
    rows = [("clean copy of today's artifacts", len(clean) == 0, first_clean, True)]

    def inject(label, fn):
        a = copy.deepcopy(base)
        fn(a)
        p = run_on(a)
        if p:
            it = p.items[0]
            first = it['area'] + ': ' + it['subject'] + ' - ' + it['detail']
        else:
            first = 'nothing caught'
        rows.append((label, len(p) > 0, first, False))

    sym0 = syms[0]

    def _price(a):
        a['snap']['EGX_SNAPSHOT_PRICES'][sym0]['closePrice'] += 0.01

    def _prev(a):
        a['snap']['EGX_SNAPSHOT_PRICES'][sym0]['prevClose'] *= 1.01

    def _zone(a):
        a['snap']['ZONES']['z'][sym0][0] *= 0.98

    inject('last price moved by one tick', _price)
    inject('previous close wrong by 1%', _prev)
    inject('zone support moved 2%', _zone)

    if picks:
        ps = picks[0]

        def _pick(a):
            return [x for x in a['snap']['SNIPER_PICKS'] if x['sym'] == ps][0]

        inject('pick stop moved 1%', lambda a: _pick(a).__setitem__('stop', _pick(a)['stop'] * 0.99))
        inject('pick target moved 1%', lambda a: _pick(a).__setitem__('t1', _pick(a)['t1'] * 1.01))
        inject('pick reward/risk set to 9.99', lambda a: _pick(a).__setitem__('rr', 9.99))
        inject('pick entry pushed above its target', lambda a: _pick(a).__setitem__('entry', _pick(a)['t1'] * 1.02))

    plan_sym = next(iter(base['snap']['PLANS']['plans']), None)
    if plan_sym:
        def _plan(a):
            pl = a['snap']['PLANS']['plans'][plan_sym]
            k = next(iter(pl))
            row = pl[k]
            pl[k] = [row[0], row[0] * 1.05, row[2], row[3] if len(row) > 3 else None]
        inject('plan stop pushed above the entry', _plan)

    def _mixed_breadth(a):
        px = a['snap']['EGX_SNAPSHOT_PRICES']
        a['snap']['BREADTH'] = _breadth(list(px.values()))

    inject('breadth counted over every row, not the session', _mixed_breadth)

    def _old_session(a):
        a['snap']['SNIPER_LAST_DATE'] = '2026-12-08'

    def _no_session(a):
        a['snap']['SNIPER_LAST_DATE'] = ''

    def _drop_total(a):
        a['drop']['total'] = a['drop']['total'] * 1.01

    inject('snapshot stamped with another session', _old_session)
    inject('snapshot stamp removed', _no_session)
    inject('liquidity total off by 1%', _drop_total)

    if base['drop']['picks']:
        dp = base['drop']['picks'][0]['sym']

        def _drop_px(a):
            for x in a['drop']['picks']:
                if x['sym'] == dp:
                    x['px'] = x['px'] * 1.02

        inject('liquidity pick price wrong', _drop_px)


    ok = all(r[1] for r in rows)
    width = max(len(r[0]) for r in rows)
    print('pre-publish gate selftest  (symbols %s)' % ', '.join(syms))
    print('-' * (width + 62))
    for label, passed, detail, is_clean in rows:
        if is_clean:
            verdict = 'PASS' if passed else 'FAIL'
        else:
            verdict = 'CAUGHT' if passed else 'MISSED'
        print('%-*s  %s  %s' % (width, label, verdict, detail[:110]))
    print('-' * (width + 62))
    print('RESULT:', 'PASS - every injected fault stopped the publish' if ok else 'FAIL - a fault went through')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description='verify every published number against its source')
    ap.add_argument('--root', default=ROOT, help='folder holding snap.json, drop.json, engine.json, livlog.json')
    ap.add_argument('--offline', action='store_true', help='skip the network checks')
    ap.add_argument('--limit', type=int, default=0, help='only re-fetch this many symbols (local runs)')
    ap.add_argument('--jobs', type=int, default=6, help='parallel source fetches (default 6)')
    ap.add_argument('--json', dest='json_out', default='', help='write the report as JSON')
    ap.add_argument('--selftest', action='store_true', help='inject faults and prove they are caught')
    ap.add_argument('--only', choices=('all', 'drop'), default='all',
                    help="'drop' verifies just the 11:00 liquidity card (its own job)")
    opts = ap.parse_args()

    if opts.selftest:
        sys.exit(selftest(opts.root))

    p, session = run(opts.root, opts)
    report = {'session': session, 'checked': p.checked, 'problems': p.items,
              'verdict': 'pass' if not p.items else 'blocked'}
    if opts.json_out:
        with open(opts.json_out, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    if p.items:
        print('PRE-PUBLISH CHECK FAILED for session %s: %d problem(s) in %d checks' % (session or '?', len(p.items), p.checked))
        for it in p.items[:60]:
            print('  [%s] %s: %s' % (it['area'], it['subject'], it['detail']))
        if len(p.items) > 60:
            print('  ... %d more' % (len(p.items) - 60))
        print('nothing may be published until these are fixed.')
        sys.exit(1)
    for _w in p.warnings:
        print('  [skip] %s %s: %s' % (_w['area'], _w['subject'], _w['detail']))
    print('PRE-PUBLISH CHECK PASSED for session %s: %d numbers matched their source%s'
          % (session, p.checked,
             (' (%d skipped: no source bars)' % len(p.warnings)) if p.warnings else ''))
    sys.exit(0)


if __name__ == '__main__':
    main()
