# -*- coding: utf-8 -*-
"""4.7.172: اسم الدالة L0 كان متعارض مع متغير موجود في نفس الموديول (var L0=null)،
فالنداء كان بيرمي TypeError والصفحة كانت تروح للمصدر الحي. الاسم بقى Kq7."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()
assert s.count('async function L0(e){') == 1
assert s.count('let L=await L0(e);') == 1
s = s.replace('async function L0(e){', 'async function Kq7(e){', 1)
s = s.replace('let L=await L0(e);', 'let L=await Kq7(e);', 1)
assert s.count('Kq7') == 2
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.171') == 1 and h.count("window.EGX_VER='4.7.171'") == 1
h = h.replace('app.js?v=4.7.171', 'app.js?v=4.7.172').replace("window.EGX_VER='4.7.171'", "window.EGX_VER='4.7.172'")
io.open('index.html', 'w', encoding='utf-8').write(h)
v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.172'; v['code'] = 272
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
