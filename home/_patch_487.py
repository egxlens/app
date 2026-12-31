# -*- coding: utf-8 -*-
"""4.7.171: bars/<SYM>.json بيكتب التواريخ بصيغة 20241210 (زي bars.json)، فالقارئ
لازم يقبل الصيغتين — قبل كده كان بيرجع null ويروح للمصدر الحي تاني."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

old = 'for(let n of a){let t=Date.parse(String(n[0])+"T12:00:00Z");isFinite(t)&&n[2]>=n[3]&&n[3]>0&&o.push({t:t,o:n[1],h:n[2],l:n[3],c:n[4],v:n[5]})}'
new = ('for(let n of a){let d=String(n[0]);if(/^\\d{8}$/.test(d))d=d.slice(0,4)+"-"+d.slice(4,6)+"-"+d.slice(6,8);'
       'let t=Date.parse(d+"T12:00:00Z");isFinite(t)&&n[2]>=n[3]&&n[3]>0&&o.push({t:t,o:n[1],h:n[2],l:n[3],c:n[4],v:n[5]})}')
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new, 1)
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.170') == 1 and h.count("window.EGX_VER='4.7.170'") == 1
h = h.replace('app.js?v=4.7.170', 'app.js?v=4.7.171').replace("window.EGX_VER='4.7.170'", "window.EGX_VER='4.7.171'")
io.open('index.html', 'w', encoding='utf-8').write(h)
v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.171'; v['code'] = 271
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
