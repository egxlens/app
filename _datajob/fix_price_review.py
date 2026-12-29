#!/usr/bin/env python3
"""Three price fixes from the 17:20 review.

1) A card with levels but no price is not allowed: DEIN, DEIN_R1, DGTZ, GPPL, SAIB come out of
   CARDS (and DGTZ out of ZONES).
2) ELNA's 27 Dec candle has an open above its high; the close 39.22 and the low 39.22 are real,
   so the row takes 39.22 dated 27 Dec instead of an old 41.28.
3) A rights symbol (GTWL_r1 / CCAP_r2 / RUBX_r2) is priced under the underscore key while its
   candles are stored without it (GTWLR1 …): the candle row is copied to the underscore key so
   today's candle is found.
usage: fix_price_review.py snap.json bars.json
"""
import json
import os
import sys

DROP_CARDS = ['DEIN', 'DEIN_R1', 'DGTZ', 'GPPL', 'SAIB']
DROP_ZONES = ['DGTZ']


def relaxed_ok(b):
    """a bar whose open sits outside [low, high] but whose close and range are real"""
    try:
        o, h, l, c = float(b[1]), float(b[2]), float(b[3]), float(b[4])
    except Exception:
        return None
    if min(h, l, c) <= 0 or h < l:
        return None
    if not (l - 1e-9 <= c <= h + 1e-9):
        return None
    if not (l - 1e-9 <= o <= h + 1e-9):
        return {'open': c, 'high': h, 'low': l, 'close': c}
    return {'open': o, 'high': h, 'low': l, 'close': c}


def main():
    snap_p, bars_p = sys.argv[1], sys.argv[2]
    snap = json.load(open(snap_p, encoding='utf-8'))
    barsj = json.load(open(bars_p, encoding='utf-8')) or {}
    bars = barsj.get('bars') or {}
    session = str(snap.get('SNIPER_LAST_DATE') or '')[:10]
    px = snap.get('EGX_SNAPSHOT_PRICES') or {}

    # 1) cards without a price
    cards = snap.get('CARDS') or {}
    gone = [s for s in DROP_CARDS if s in cards]
    for s in gone:
        cards.pop(s, None)
    z = snap.get('ZONES')
    zdone = []
    if isinstance(z, dict):
        for s in DROP_ZONES:
            for k in ('z', 'ext', 't'):
                if isinstance(z.get(k), dict) and s in z[k]:
                    z[k].pop(s, None)
                    zdone.append(s)
    print('cards removed (no price):', gone, '| zones removed:', sorted(set(zdone)))

    # 2) ELNA: the 27 Dec close, not an older number
    row = px.get('ELNA')
    seq = bars.get('ELNA') or []
    want = int(session.replace('-', '')[:8]) if session else 0
    fixed = None
    for b in seq:
        try:
            bd = int(b[0])
        except Exception:
            continue
        if want and bd > want:
            continue
        v = relaxed_ok(b)
        if not v:
            continue
        fixed = (bd, v)
    if row is not None and fixed:
        bd, v = fixed
        row['closePrice'] = v['close']
        row['openPrice'] = v['open']
        row['high'] = v['high']
        row['low'] = v['low']
        row['lastTradeDate'] = '%s-%s-%sT00:00:00' % (str(bd)[:4], str(bd)[4:6], str(bd)[6:8])
        row['lastValidDate'] = row['lastTradeDate'][:10]
        row['carriedFrom'] = row['lastValidDate']
        print('ELNA: close %s dated %s' % (v['close'], row['lastValidDate']))

    # 3) the candle row follows the price key
    copied = []
    for k in list(px):
        if '_' not in k:
            continue
        alt = k.replace('_', '').upper()
        if k not in bars and alt in bars:
            bars[k] = bars[alt]
            copied.append('%s<-%s' % (k, alt))
    if copied:
        barsj['bars'] = bars
        json.dump(barsj, open(bars_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('candle rows copied to the price key:', copied)

    json.dump(snap, open(snap_p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('prices', len(px), 'cards', len(cards), 'ok', sum(1 for v in cards.values() if v.get('ok')))


if __name__ == '__main__':
    main()
