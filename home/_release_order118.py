import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# add a clean compact row renderer next to the merged list
anchor = 'let cur=sel||"all";'
assert src.count(anchor) == 1
mcard = ('let mcard=(r,bdg)=>{'
         'let gate=egxSweepLine(l.default,{sym:r.sym,entry:r.entry,stop:r.stop,t1:r.t1,atrPct:atrM[r.sym]});'
         'return l.default.createElement("div",{key:r.sym,className:"egx-pick",onClick:function(){try{onPick&&onPick(r.sym)}catch(e){}}},'
         'l.default.createElement("span",{className:"egx-mrow-h"},'
         'l.default.createElement("b",{dir:"ltr"},r.sym),'
         'l.default.createElement("span",{className:"egx-zf-bdg"+(bdg==="none"?" no":"")},bdg==="none"?"لا يوجد دخول":"دخول متاح")),'
         'l.default.createElement("span",{className:"egx-pick-grid"},'
         'l.default.createElement("span",null,l.default.createElement("i",null,"دخول"),l.default.createElement("b",null,R(r.entry))),'
         'l.default.createElement("span",null,l.default.createElement("i",null,"هدف"),l.default.createElement("b",{className:"g"},R(r.t1))),'
         'l.default.createElement("span",null,l.default.createElement("i",null,"وقف"),l.default.createElement("b",{className:"r"},R(r.stop)))),'
         'gate||null)};\n ')
src = src.replace(anchor, mcard + anchor, 1)

# use it in the merged list
a = 'pos.forEach(function(r){out.push(card(r,!0))})'
assert src.count(a) == 1
src = src.replace(a, 'pos.forEach(function(r){out.push(mcard(r,!0))})', 1)
a = 'neg.forEach(function(r){out.push(card(r,"none"))})'
assert src.count(a) == 1
src = src.replace(a, 'neg.forEach(function(r){out.push(mcard(r,"none"))})', 1)

assert 'var B="4.7.117"' in src
src = src.replace('var B="4.7.117"', 'var B="4.7.118"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
ih = ih.replace(old, new)
anchor = '.egx-zf-bdg.no{background:rgba(240,110,110,.12);color:#ff8b8b;border-color:rgba(240,110,110,.35)}'
assert ih.count(anchor) == 1
ih = ih.replace(anchor, anchor +
                '\n.egx-mrow-h{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 7px}'
                '\n.egx-mrow-h b{font-size:15px;color:#efe9ff;letter-spacing:.6px}', 1)
open('index.html', 'w', encoding='utf-8').write(ih)

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v388'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v388'", "'egxlens-pwa-v389'"))
json.dump({"v": "4.7.118", "code": 386}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
