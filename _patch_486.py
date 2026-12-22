# -*- coding: utf-8 -*-
"""4.7.170: الشارت بيقرا شموع السهم اللي فاتحه بس من bars/<SYM>.json (١٦ كيلو في المتوسط)
بدل ما يستنى محاولات المصدر الحي (٣ محاولات + انتظار) قبل ما يرسم.
bars.json الكبير لسه بيتولد زي ما هو للبيانات، وبيتقسم لكل سهم في نفس الخطوة."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

old = ('async function v8(e){try{let t=await x8(e);return m8(e,t),{data:t,cached:!1}}'
       'catch(t){let r=h8(e);if(r)return{data:{name:e,bars:r,own:r.length},cached:!1};'
       'if(t.message==="FEED_MISMATCH")throw t;let n=iv(e);if(n)return{data:n,cached:!0};throw t}}')
assert s.count(old) == 1, s.count(old)

new = ('async function L0(e){try{let r=await fetch("bars/"+encodeURIComponent(e)+".json",{cache:"force-cache"});'
       'if(!r.ok)return null;let j=await r.json(),a=(j&&j.bars)||[],o=[];'
       'for(let n of a){let t=Date.parse(String(n[0])+"T12:00:00Z");'
       'isFinite(t)&&n[2]>=n[3]&&n[3]>0&&o.push({t:t,o:n[1],h:n[2],l:n[3],c:n[4],v:n[5]})}'
       'if(!o.length)return null;return{name:(j.name||e),bars:o,own:o.length}}catch(x){return null}}'
       'async function v8(e){let L=await L0(e);'
       'if(L){let c=iv(e);'
       'if(c&&Array.isArray(c.bars)&&c.bars.length&&L.bars.length&&c.bars[c.bars.length-1].t>L.bars[L.bars.length-1].t)L=c;'
       'return m8(e,L),{data:L,cached:!1}}'
       'try{let t=await x8(e);return m8(e,t),{data:t,cached:!1}}'
       'catch(t){let r=h8(e);if(r)return{data:{name:e,bars:r,own:r.length},cached:!1};'
       'if(t.message==="FEED_MISMATCH")throw t;let n=iv(e);if(n)return{data:n,cached:!0};throw t}}')
s = s.replace(old, new, 1)
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.169') == 1 and h.count("window.EGX_VER='4.7.169'") == 1
h = h.replace('app.js?v=4.7.169', 'app.js?v=4.7.170').replace("window.EGX_VER='4.7.169'", "window.EGX_VER='4.7.170'")
io.open('index.html', 'w', encoding='utf-8').write(h)
v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.170'; v['code'] = 270
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))

# split step inside the daily bars builder
p = '_datajob/build_bars_guarded.py'
src = io.open(p, encoding='utf-8').read()
marker = "json.dump({'date': cur.get('date'), 'bars': out}, open(out_path, 'w'), separators=(',', ':'))"
assert src.count(marker) == 1
add = (marker + "\n"
       "# 4.7.170: same data, one small file per symbol, so the app draws the chart\n"
       "# from ~16 KB instead of waiting on the live feed.\n"
       "_bdir = os.path.join(os.path.dirname(out_path) or '.', 'bars')\n"
       "os.makedirs(_bdir, exist_ok=True)\n"
       "for _s, _rows in out.items():\n"
       "    if not _rows:\n"
       "        continue\n"
       "    with open(os.path.join(_bdir, _s + '.json'), 'w', encoding='utf-8') as _f:\n"
       "        json.dump({'name': _s, 'bars': _rows}, _f, ensure_ascii=False, separators=(',', ':'))\n")
src = src.replace(marker, add, 1)
if 'import os' not in src.split('\n\n')[0] and '\nimport os' not in src:
    src = 'import os\n' + src
io.open(p, 'w', encoding='utf-8').write(src)

print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
