# -*- coding: utf-8 -*-
"""4.7.52: sector order by count, leaders market cap in latin digits,
the live-chart section renamed to the market catalogue, safara count in arabic digits."""
import io

def esc(s):
    return ''.join(c if ord(c) < 128 else '\\u%04X' % ord(c) for c in s)

p = '_datajob/leaders.py'
s = io.open(p, encoding='utf-8').read()
if "(-g['n'], -g['top'][0]['mcap_bn'])" not in s:
    a = "    sectors.sort(key=lambda g: -g['top'][0]['mcap_bn'])"
    assert s.count(a) == 1
    s = s.replace(a, "    sectors.sort(key=lambda g: (-g['n'], -g['top'][0]['mcap_bn']))")
    io.open(p, 'w', encoding='utf-8').write(s)

p = 'index.html'
h = io.open(p, encoding='utf-8').read()

# 1) leaders row: market cap in latin digits
a1 = 'ar(r.mcap_bn)+" '
assert h.count(a1) == 1
h = h.replace(a1, 'String(r.mcap_bn)+" ')

# 2) home tile label (the second occurrence; the first is a note elsewhere)
lbl = esc('الشارت الحي')
j = h.find(lbl, 1400000)
assert j > 0, 'tile label not found'
h = h[:j] + esc('أسهم السوق') + h[j + len(lbl):]

# 3) screen title: ' شارت مباشر — '
t = esc('شارت مباشر') + ' \\u2014 '
assert h.count(t) == 1, h.count(t)
h = h.replace(t, esc('أسهم السوق') + ' \\u2014 ')

# 4) safara tile count in arabic digits
a4 = 'return n?l.default.createElement("small",null,n):null}'
b4 = 'return n?l.default.createElement("small",null,String(n).replace(/[0-9]/g,d=>"' + esc('٠١٢٣٤٥٦٧٨٩') + '"[d])):null}'
assert h.count(a4) == 1
h = h.replace(a4, b4)

io.open(p, 'w', encoding='utf-8').write(h)
io.open('version.json', 'w', encoding='utf-8').write('{"v": "4.7.52", "code": 321}')
w = io.open('sw.js', encoding='utf-8').read()
assert w.count("egxlens-pwa-v325") == 1
io.open('sw.js', 'w', encoding='utf-8').write(w.replace("egxlens-pwa-v325", "egxlens-pwa-v326"))
print('patched ok')
