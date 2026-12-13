#!/usr/bin/env python3
# 4.7.244: session-only counting. The losers panel and the sector totals count only rows whose
# lastTradeDate is the current session; rows on an older session are left out and named in a note.
import hashlib, json, os, re
os.chdir('/downloads/rc2')
h = open('index.html', encoding='utf-8').read()
b = re.search(r'app\.[a-f0-9]{10}\.js', h).group(0)
src = open(b, encoding='utf-8').read()
assert src.count('_st++') == 1
assert src.count('var B="4.7.243"') == 1
src = src.replace('var B="4.7.243"', 'var B="4.7.244"')
md5 = hashlib.md5(src.encode('utf-8')).hexdigest()
nb = 'app.%s.js' % md5[:10]
open(nb, 'w', encoding='utf-8').write(src)
h = h.replace(b, nb)
v = json.load(open('version.json', encoding='utf-8'))
v['v'] = '4.7.244'; v['code'] = 512
open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
sw = open('sw.js', encoding='utf-8').read()
sw2, n = re.subn(r'egxlens-pwa-v\d+', 'egxlens-pwa-v516', sw)
open('sw.js', 'w', encoding='utf-8').write(sw2)
open('index.html', 'w', encoding='utf-8').write(h)
print('bundle', nb, 'md5', md5, 'sw', n, v)
