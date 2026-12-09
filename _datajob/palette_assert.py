#!/usr/bin/env python3
"""Fail the build if a non-semantic rule still carries a literal gold colour.

Gold is reserved for four families: the gift, warnings, the مضاربة risk tags and the
devotional greeting/verse. The paywall surface is left exactly as it is. Everything else
must read its colour from --r-gold / --acc (or an rgba of the accent).

usage: palette_assert.py [index.html]
"""
import re, sys, glob, os

WARM = lambda r, g, b: r > 200 and g > 150 and b < 130
HEX = re.compile(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
RGBA = re.compile(r'rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})')

FAMILIES = [
    ('gift',      r'gift|egx-gt|egx-gbox|egx-box-|flying-stocks|egx-bull'),
    ('warning',   r'alert10|urgent|flagbadge|flagbox|stale-b|cu-i\.warning|cu-h\.new'),
    ('masdarba',  r'\.spec|hz-spec|hz-note|pl-hzt|zf-t-spec'),
    ('devotional',r'bless-a|cu-ayah|cu-brand|cu-sheet header b|gg-tip'),
    ('paywall',   r'sub-half|sub-fri|subcard|subs-pill|gate-old'),
    ('theme',     r'^html\[data-theme=(dark|light)\]$'),
    ('notice-strip', r'^\.egx-notice$'),
    ('home-block', r'home-b:nth-of-type\(2\)'),
]

def warm_in(decl):
    out = []
    for m in HEX.finditer(decl):
        v = m.group(1)
        if len(v) == 3: v = ''.join(c * 2 for c in v)
        if WARM(int(v[0:2],16), int(v[2:4],16), int(v[4:6],16)): out.append(m.group(0))
    for m in RGBA.finditer(decl):
        if WARM(int(m.group(1)), int(m.group(2)), int(m.group(3))): out.append(m.group(0))
    return out

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
    h = open(src, encoding='utf-8').read()
    leftovers = []
    for block in re.findall(r'<style[^>]*>(.*?)</style>', h, re.S):
        for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', block):
            sel = m.group(1).strip().replace('\n', ' ')
            w = warm_in(m.group(2))
            if w: leftovers.append((sel, sorted(set(w))))
    unmatched = [(s, w) for s, w in leftovers if not any(re.search(p, s) for _, p in FAMILIES)]
    used = {name for s, _ in leftovers for name, p in FAMILIES if re.search(p, s)}
    missing = [name for name, _ in FAMILIES if name not in used]
    print('leftover rules with a gold literal: %d' % len(leftovers))
    for s, w in leftovers:
        fam = next((n for n, p in FAMILIES if re.search(p, s)), 'UNMATCHED')
        print('  %-10s %-70s %s' % (fam, s[:70], ','.join(w)[:60]))
    print('\nexpected families present:', ', '.join(sorted(used)))
    if missing: print('families with no leftover rule (unexpected):', ', '.join(missing))
    if unmatched:
        print('\nFAIL: %d rule(s) outside the agreed gold families still carry a gold literal' % len(unmatched))
        for s, w in unmatched: print('  ', s, w)
        return 1
    # the bundle: only the gift icon, the gift sparks and the status dot may stay gold
    bundles = [f for f in glob.glob(os.path.join(os.path.dirname(src) or '.', 'app.*.js'))]
    for b in bundles:
        js = open(b, encoding='utf-8').read()
        hits = [m.group(0) for m in re.finditer(r'#(?:FFD60A|ffe03a|FFF176|f5c518)', js, re.I)]
        print('\nbundle %s: %d gold literals %s' % (os.path.basename(b), len(hits), sorted(set(hits))))
        if len(hits) > 5:
            print('FAIL: bundle carries more gold than the gift icon, the sparks and the status dot')
            return 1
    print('\nPASS: gold is confined to the agreed families')
    return 0

if __name__ == '__main__':
    sys.exit(main())
