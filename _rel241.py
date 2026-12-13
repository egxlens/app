#!/usr/bin/env python3
# 4.7.241: the visible ready chip (egx-typ-deco) and the home "دخول متاح" count (egx-fit1-js)
# are decided on the live quote when one is loaded, and the chip follows egx-q.
import hashlib, json, os, re
os.chdir('/downloads/rc2')
h = open('index.html', encoding='utf-8').read()
assert h.count('window.__egxQ.q&&window.__egxQ.q[sym]') == 1, h.count('window.__egxQ.q&&window.__egxQ.q[sym]')
assert h.count('window.__egxQ.q&&window.__egxQ.q[p.sym]') == 1
assert h.count('window.addEventListener("egx-q",q);') == 1
b = re.search(r'app\.[a-f0-9]{10}\.js', h).group(0)
src = open(b, encoding='utf-8').read()
assert src.count('var B="4.7.240"') == 1
src = src.replace('var B="4.7.240"', 'var B="4.7.241"')
md5 = hashlib.md5(src.encode('utf-8')).hexdigest()
nb = 'app.%s.js' % md5[:10]
open(nb, 'w', encoding='utf-8').write(src)
h = h.replace(b, nb)
v = json.load(open('version.json', encoding='utf-8'))
v['v'] = '4.7.241'; v['code'] = 509
open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
sw = open('sw.js', encoding='utf-8').read()
sw2, n = re.subn(r'egxlens-pwa-v\d+', 'egxlens-pwa-v513', sw)
open('sw.js', 'w', encoding='utf-8').write(sw2)
open('index.html', 'w', encoding='utf-8').write(h)
print('bundle', nb, 'md5', md5, 'swrepl', n, v)
