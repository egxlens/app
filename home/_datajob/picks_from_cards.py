#!/usr/bin/env python3
"""Build the app's SNIPER_PICKS list from CARDS.

The home screen buckets its opportunities into مضاربة / متوسط الأجل / استثمار and reads
that list from SNIPER_PICKS, while today's cards live in CARDS. The cards carry the
levels (entry, stop, target 1) but no horizon, so the bucket follows how far the target
sits from the entry: up to 8% spec, up to 20% swing, further out inv. Each bucket keeps
its best reward-to-risk rows so all three sections have stocks, and the list stays
inside the 40 rows the app accepts.
"""
import math

MAX_PER_BUCKET = 14
MAX_PICKS = 40
SPEC_MAX_PCT = 8.0
SWING_MAX_PCT = 20.0


def _pos(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and x > 0


def _duration(days):
    if days <= 1:
        return 'جلسة أو اتنين'
    if days <= 5:
        return 'أيام قليلة (~%d جلسات)' % days
    if days <= 12:
        return 'أسبوع لأسبوعين (~%d جلسات)' % days
    return '٣ لـ٦ شهور (مدة طويلة)'


def build_picks(cards, prices=None, tayari=None, default_atr=2.5):
    prices = prices or {}
    atr_by_sym = {}
    for row in (tayari or []):
        if isinstance(row, dict) and row.get('sym') and _pos(row.get('atrPct')):
            atr_by_sym[row['sym']] = row['atrPct']
    buckets = {'spec': [], 'swing': [], 'inv': []}
    for sym, card in (cards or {}).items():
        if not isinstance(card, dict) or not card.get('ok'):
            continue
        entry, stop, t1 = card.get('e'), card.get('s'), card.get('t1')
        if not (_pos(entry) and _pos(stop) and _pos(t1)) or t1 <= entry:
            continue
        info = prices.get(sym) or {}
        close = info.get('closePrice')
        if not _pos(close):
            continue
        target_pct = (t1 / entry - 1.0) * 100.0
        bucket = 'spec' if target_pct <= SPEC_MAX_PCT else ('swing' if target_pct <= SWING_MAX_PCT else 'inv')
        atr = atr_by_sym.get(sym) or default_atr
        days = max(1, int(math.ceil(target_pct / max(float(atr), 0.5))))
        buckets[bucket].append({
            'sym': sym,
            'name': info.get('nameA') or sym,
            'close': round(close, 3),
            'entry': round(entry, 3),
            'stop': round(stop, 3),
            't1': round(t1, 3),
            'rr': card.get('rr') or 0,
            'days': days,
            'duration': _duration(days),
            'bucket': bucket,
            'risk': 'mid',
            'atrPct': atr,
            'turn20': None,
            'reason': 'الدخول والوقف والهدف من خطة السهم',
        })
    out = []
    for name in ('spec', 'swing', 'inv'):
        rows = sorted(buckets[name], key=lambda p: (-(p.get('rr') or 0), p['sym']))
        out.extend(rows[:MAX_PER_BUCKET])
    return out[:MAX_PICKS]
