#!/usr/bin/env python3
"""Refuse to publish a snapshot that still carries a corrected close.
usage: verify_closes.py snap.json  -> exit 1 and print a report when an old close is found.
"""
import json, sys

CORRECTED = {'MILS': 123.73, 'ICLE': 15.76, 'SAIB': 2.53, 'ELNA': 41.28}
# previous-session values legitimately equal the old close for a stock that did not trade
ALLOW = ('prevClose', 'openPrice', 'recomputedFrom')

path = sys.argv[1] if len(sys.argv) > 1 else 'snap.json'
s = json.load(open(path, encoding='utf-8'))
hits = []


def walk(o, p):
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, p + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, p + '[%d]' % i)
    elif isinstance(o, (int, float)):
        for sym, old in CORRECTED.items():
            if abs(o - old) < 0.005 and sym in p and not any(a in p for a in ALLOW):
                hits.append((p, o))


walk(s, '')
if hits:
    print('STOP: the snapshot still carries a corrected close')
    for p, v in hits:
        print('  ', p, '=', v)
    sys.exit(1)
print('closes check: clean')
