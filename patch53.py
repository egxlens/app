# -*- coding: utf-8 -*-
"""4.7.53: the section is called اسهم السوق, so the index note and the bottom tab follow it."""
import io

def esc(s):
    return ''.join(c if ord(c) < 128 else '\\u%04X' % ord(c) for c in s)

p = 'index.html'
h = io.open(p, encoding='utf-8').read()

# 1) bottom tab label: positional, right after cs.chart in the nav
pre = 'cs.chart,l.default.createElement("span",null,'
i = h.find(pre)
assert i > 0, 'nav tab not found'
start = i + len(pre) + 1
end = h.index('"', start)
assert h[start:end] == esc('الشارت'), h[start:end]
h = h[:start] + esc('السوق') + h[end:]

# 2) the index note
old_note = esc('تابع المؤشر من الشارت الحي')
assert h.count(old_note) == 1, h.count(old_note)
h = h.replace(old_note, esc('تابع السوق'))

io.open(p, 'w', encoding='utf-8').write(h)
io.open('version.json', 'w', encoding='utf-8').write('{"v": "4.7.53", "code": 322}')
w = io.open('sw.js', encoding='utf-8').read()
assert w.count("egxlens-pwa-v326") == 1
io.open('sw.js', 'w', encoding='utf-8').write(w.replace("egxlens-pwa-v326", "egxlens-pwa-v327"))
print('patched ok')
