import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# 1) state helper for a pick (uses the zone band + last close)
anchor = 'let mcard=(r,bdg)=>{'
assert src.count(anchor) == 1
zst = ('let zst=function(sym){try{var zz=(snap&&snap.ZONES&&snap.ZONES.z)||{},v=zz[sym],qq=(snap&&snap.EGX_SNAPSHOT_PRICES)||{};q=qq[sym];'
       'if(!v||!(v[0]>0)||!(v[1]>v[0]))return {k:"na"};'
       'var p=q&&typeof q.closePrice==="number"&&q.closePrice>0?q.closePrice:v[2];if(!(p>0))return {k:"na"};'
       'if(p>=v[0]*0.995&&p<=v[1]*1.005)return {k:"in"};'
       'if(p>v[1])return {k:"above",pct:(p/v[1]-1)*100};'
       'return {k:"below",pct:(1-p/v[0])*100}}catch(e){return {k:"na"}}};\n ')
src = src.replace(anchor, zst + anchor, 1)

# 2) badge text follows the row's real state
a = ('l.default.createElement("span",{className:"egx-zf-bdg"+(bdg==="none"?" no":"")},'
     'bdg==="none"?"لا يوجد دخول":"دخول متاح")')
assert src.count(a) == 2
b = ('l.default.createElement("span",{className:"egx-zf-bdg"+(bdg==="in"?"":bdg==="none"?" no":" wa")},'
     'bdg==="in"?"دخول متاح":bdg==="above"?"فوق المنطقة — استنى":bdg==="below"?"مستني ارتداد":'
     'bdg==="none"?"لا يوجد دخول":"مرشح")')
src = src.replace(a, b, 2)

# 3) split positives into "دخول متاح" and "مستنيين سعر"
a = ('if(pos.length){out.push(l.default.createElement("div",{key:"h1",className:"egx-zf-sec"},"دخول متاح"));'
     'pos.forEach(function(r){out.push(mcard(r,!0))})}')
assert src.count(a) == 1
b = ('var inRows=pos.filter(function(r){return zst(r.sym).k==="in"}),'
     'waitRows=pos.filter(function(r){return zst(r.sym).k!=="in"});'
     'if(inRows.length){out.push(l.default.createElement("div",{key:"h1",className:"egx-zf-sec"},"دخول متاح"));'
     'inRows.forEach(function(r){out.push(mcard(r,"in"))})}'
     'if(waitRows.length){out.push(l.default.createElement("div",{key:"h2",className:"egx-zf-sec"},"مستنيين سعر"));'
     'waitRows.forEach(function(r){out.push(mcard(r,zst(r.sym).k))})}')
src = src.replace(a, b, 1)

# 4) the no-entry section always shows, with the written line when it is empty
a = ('if(neg.length){out.push(l.default.createElement("div",{key:"h2",className:"egx-zf-sec"},"لا يوجد دخول"));'
     'neg.forEach(function(r){out.push(mcard(r,"none"))})}'
     'if(!out.length)out.push(l.default.createElement("p",{key:"e",className:"egx-zf-e"},"مفيش أسهم في الفرز الأخير."));')
assert src.count(a) == 1
b = ('out.push(l.default.createElement("div",{key:"h3",className:"egx-zf-sec"},"لا يوجد دخول"));'
     'if(neg.length){neg.forEach(function(r){out.push(mcard(r,"none"))})}'
     'else{out.push(l.default.createElement("p",{key:"e",className:"egx-zf-e"},"مفيش أسهم من غير دخول في جلسة "+egxDrillLabel(egxDrillSession())+"."))}')
src = src.replace(a, b, 1)

assert 'var B="4.7.118"' in src
src = src.replace('var B="4.7.118"', 'var B="4.7.119"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
ih = ih.replace(old, new)
anchor = '.egx-zf-bdg.no{background:rgba(240,110,110,.12);color:#ff8b8b;border-color:rgba(240,110,110,.35)}'
assert ih.count(anchor) == 1
ih = ih.replace(anchor, anchor +
                '\n.egx-zf-bdg.wa{background:rgba(240,190,90,.14);color:#ffce6b;border-color:rgba(240,190,90,.38)}', 1)
open('index.html', 'w', encoding='utf-8').write(ih)

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v389'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v389'", "'egxlens-pwa-v390'"))
json.dump({"v": "4.7.119", "code": 387}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
