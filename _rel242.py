#!/usr/bin/env python3
# 4.7.242: القناص block goes live with one real tip (MCQE); example tips removed.
import hashlib, json, os, re
os.chdir('/downloads/rc2')
h = open('index.html', encoding='utf-8').read()
assert h.count('id="egx-tips-sec-box"') == 1
b = re.search(r'app\.[a-f0-9]{10}\.js', h).group(0)
src = open(b, encoding='utf-8').read()
assert src.count('var B="4.7.241"') == 1
src = src.replace('var B="4.7.241"', 'var B="4.7.242"')
md5 = hashlib.md5(src.encode('utf-8')).hexdigest()
nb = 'app.%s.js' % md5[:10]
open(nb, 'w', encoding='utf-8').write(src)
h = h.replace(b, nb)
v = json.load(open('version.json', encoding='utf-8'))
v['v'] = '4.7.242'; v['code'] = 510
open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
sw = open('sw.js', encoding='utf-8').read()
sw2, n = re.subn(r'egxlens-pwa-v\d+', 'egxlens-pwa-v514', sw)
open('sw.js', 'w', encoding='utf-8').write(sw2)
open('index.html', 'w', encoding='utf-8').write(h)
print('bundle', nb, 'md5', md5, 'sw', n, v)
