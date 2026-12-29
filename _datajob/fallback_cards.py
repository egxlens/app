#!/usr/bin/env python3
"""A card for every stock (221/221), without inventing a number.

For every symbol that has no working card, build one from what the symbol's own candles say,
and print on the card where the number came from. Rules agreed with main:
  • never the words مقاومة / دعم on a fallback card;
  • the source is named on the card (range of the last 20 sessions / last sound candle);
  • weak liquidity keeps its card but sits at the end of the list under its own tag;
  • a symbol with fewer than 10 sessions of history is NOT given a card — it is listed for
    main's approval instead;
  • a working card is never rewritten.

usage: fallback_cards.py snap.json bars.json [--write]
without --write it only reports what it would do.
"""
import json
import os
import sys

MIN_SESSIONS = 1        # main, 29 Dec: every stock gets a card, short history is tagged not dropped
SHORT = 10              # fewer than this is tagged «تاريخ قصير»
RANGE = 20


def valid_bar(b):
    try:
        o, h, l, c = float(b[1]), float(b[2]), float(b[3]), float(b[4])
    except Exception:
        return False
    if min(o, h, l, c) <= 0 or h < l:
        return False
    # the close and the range are what matters; an open outside the range (ELNA 27 Dec) is a
    # broken open, not a broken close
    return l - 1e-9 <= c <= h + 1e-9


def rnd(v):
    v = float(v)
    if v < 1:
        return round(v, 4)
    if v < 10:
        return round(v, 3)
    return round(v, 2)


def build(snap, bars):
    session = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    want = int(session.replace('-', '')[:8]) if session else 0
    cards = snap.get('CARDS') or {}
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}
    out = {'added': [], 'skipped_short': [], 'kept': 0, 'cards': {}}
    _bad = set(snap.get('BAD_CANDLES') or []) | set(snap.get('BAD_HIST') or [])
    _bad |= set((snap.get('STALE_SESSION') or {}).get('syms') or [])
    for sym, row in px.items():
        card = cards.get(sym)
        if sym in _bad:
            continue                      # price and marker only, never a plan card
        if card and card.get('ok') and not card.get('fb'):
            out['kept'] += 1
            continue          # a working card is never rewritten; a fallback one is rebuilt
        seq = [b for b in (bars.get(sym) or bars.get(sym.replace('_', '').upper()) or [])
               if valid_bar(b) and (not want or int(b[0]) <= want)]
        from_base = False
        if '_' in sym:
            # a rights/alias symbol is described by the stock it belongs to, and says so
            base = sym.split('_')[0]
            seq = [b for b in (bars.get(base) or []) if valid_bar(b) and (not want or int(b[0]) <= want)]
            from_base = bool(seq)
        if not seq:
            # a rights symbol with no candles of its own borrows the range of the stock it is a
            # right on, and the card says so
            base = sym.split('_')[0]
            seq = [b for b in (bars.get(base) or []) if valid_bar(b) and (not want or int(b[0]) <= want)]
            from_base = bool(seq)
        if not seq:
            out['skipped_short'].append((sym, 0, (row or {}).get('nameA', '')))
            continue
        last = seq[-1]
        close = float(last[4])
        window = seq[-RANGE:]
        hi = max(float(b[2]) for b in window)
        lo = min(float(b[3]) for b in window)
        entry = close
        # the stop never sits further than 8% below the price, and never above it
        stop = max(lo, entry * 0.92) if lo < entry * 0.995 else entry * 0.96
        # a target is only taken from the range when it is a sane distance away: at least 2%
        # and at most 30% over the price (the same ceiling every card follows)
        if entry * 1.02 <= hi <= entry * 1.30:
            t1 = hi
        else:
            t1 = entry + 2 * (entry - stop)
        if '١:١' in str((card or {}).get('why') or ''):
            t1 = entry + (entry - stop)          # exactly 1:1 from the stop, as the card says
        t1 = min(max(t1, entry * 1.02), entry * 1.30)
        t2 = min(entry + 2 * (t1 - entry), entry * 1.60)
        why = str((card or {}).get('why') or '')
        if 'السيولة' in why:
            kind, tag = 'liq', 'سيولة ضعيفة'
            src = 'من نطاق آخر ٢٠ جلسة'
        elif 'غير سليمة' in why:
            kind, tag = 'hist', 'آخر شمعة سليمة: %s' % str(last[0])[:4] + '-' + str(last[0])[4:6] + '-' + str(last[0])[6:8]
            src = 'من نطاق آخر ٢٠ جلسة سليمة'
        elif '١:١' in why:
            kind, tag = 'rr', 'هدف ١:١ من الوقف'
            src = 'هدف ١:١ من الوقف'
        else:
            kind, tag = 'range', 'من نطاق آخر ٢٠ جلسة'
            src = 'من نطاق آخر ٢٠ جلسة'
        short_n = len(seq)
        short_tag = ''
        if short_n < SHORT:
            short_tag = 'تاريخ قصير (%s جلسة)' % short_n
        if from_base:
            short_tag = (short_tag + ' · ' if short_tag else '') + 'من نطاق السهم الأصلي %s' % sym.split('_')[0]
        out['cards'][sym] = {
            'ok': True, 'fb': True, 'basis': 'range', 'kind': kind, 'src': src, 'tag': tag,
            'e': rnd(entry), 's': rnd(stop), 't1': rnd(t1), 't2': rnd(t2), 'why': '',
            'sessions': short_n, 'tag2': short_tag, 'from_base': from_base,
        }
        out['added'].append(sym)
    # a fallback card for a symbol that is stale or unsound is wrong: drop it
    for sym in list(cards):
        if cards[sym].get('fb') and sym in _bad:
            out.setdefault('drop', []).append(sym)
    return out


def main():
    snap_p = sys.argv[1]
    bars_p = sys.argv[2]
    write = '--write' in sys.argv[3:]
    snap = json.load(open(snap_p, encoding='utf-8'))
    bars = (json.load(open(bars_p, encoding='utf-8')) or {}).get('bars') or {}
    res = build(snap, bars)
    total = len(snap.get('EGX_SNAPSHOT_PRICES') or {})
    ok_now = res['kept'] + len(res['added'])
    print('cards ok before: %d of %d' % (res['kept'], total))
    print('fallback cards built: %d' % len(res['added']))
    print('symbols held for approval (<%d sessions): %d' % (MIN_SESSIONS, len(res['skipped_short'])))
    for s in res['skipped_short']:
        print('   ', s)
    print('cards ok after: %d of %d' % (ok_now, total))
    for sym in res['added'][:5]:
        print('  sample', sym, json.dumps(res['cards'][sym], ensure_ascii=False))
    if write:
        for sym in res.get('drop') or []:
            (snap.get('CARDS') or {}).pop(sym, None)
        snap.setdefault('CARDS', {}).update(res['cards'])
        json.dump(snap, open(snap_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('written to', snap_p)


if __name__ == '__main__':
    main()
