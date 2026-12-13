#!/usr/bin/env python3
# 4.7.247: card language stage two, part two - the losers rows take the shared card,
# gold price, quiet sector and turnover.
import hashlib, json, os, re
os.chdir('/downloads/rc2')
h = open('index.html', encoding='utf-8').read()
assert h.count('html body .egx-ls-r{') == 1
b = re.search(r'app\.[a-f0-9]{10}\.js', h).group(0)
src = open(b, encoding='utf-8').read()
assert src.count('var B="4.7.246"') == 1
src = src.replace('var B="4.7.246"', 'var B="4.7.247"')
md5 = hashlib.md5(src.encode('utf-8')).hexdigest()
nb = 'app.%s.js' % md5[:10]
open(nb, 'w', encoding='utf-8').write(src)
h = h.replace(b, nb)
v = json.load(open('version.json', encoding='utf-8'))
v['v'] = '4.7.247'; v['code'] = 515
open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
sw = open('sw.js', encoding='utf-8').read()
sw2, n = re.subn(r'egxlens-pwa-v\d+', 'egxlens-pwa-v519', sw)
open('sw.js', 'w', encoding='utf-8').write(sw2)
open('index.html', 'w', encoding='utf-8').write(h)
print('bundle', nb, 'md5', md5, 'sw', n, v)
