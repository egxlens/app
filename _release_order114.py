import hashlib, json, os, re, shutil, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# 1) default view = merged ordered list
a = 'let cur=sel||"spec";'
assert src.count(a) == 1
src = src.replace(a, 'let cur=sel||"all";', 1)

# 2) merged view needs the panel layout class
a = '"egx-zf"+(cur==="none"||cur==="gain"?" has-panel":"")'
assert src.count(a) == 1
src = src.replace(a, '"egx-zf"+(cur==="none"||cur==="gain"||cur==="all"?" has-panel":"")', 1)

# 3) card takes an optional badge
a = ' let card=r=>{'
assert src.count(a) == 1
src = src.replace(a, ' let card=(r,bdg)=>{', 1)

a = 'l.default.createElement("span",{className:"egx-pick-top"},egxSymChip(l.default,r.sym),starBtn(r.sym)),'
assert src.count(a) == 1
src = src.replace(a, 'l.default.createElement("span",{className:"egx-pick-top"},egxSymChip(l.default,r.sym),bdg?l.default.createElement("span",{className:"egx-zf-bdg"+(bdg==="none"?" no":"")},bdg==="none"?"لا يوجد دخول":"دخول متاح"):null,starBtn(r.sym)),', 1)

# 4) map(card) would pass the index as the badge arg
a = 'neg.length?neg.map(card):'
assert src.count(a) == 1
src = src.replace(a, 'neg.length?neg.map(function(r){return card(r)}):', 1)

# 5) merged ordered list branch: positives (badge) -> watch -> no entry with reason
tail = 'egxDrillLabel(egxDrillSession())+".")):null);\n}'
assert src.count(tail) == 1
merged = ('egxDrillLabel(egxDrillSession())+".")):cur==="all"?l.default.createElement("div",{className:"egx-zf-neg"},'
          '(function(){var pos=rows.filter(isCard),out=[];'
          'if(pos.length){out.push(l.default.createElement("div",{key:"h1",className:"egx-zf-sec"},"دخول متاح"));'
          'pos.forEach(function(r){out.push(card(r,!0))})}'
          'var wl=egxWatchList(l.default,snap,onPick);if(wl)out.push(l.default.createElement("div",{key:"wl"},wl));'
          'if(neg.length){out.push(l.default.createElement("div",{key:"h2",className:"egx-zf-sec"},"لا يوجد دخول"));'
          'neg.forEach(function(r){out.push(card(r,"none"))})}'
          'if(!out.length)out.push(l.default.createElement("p",{key:"e",className:"egx-zf-e"},"مفيش أسهم في الفرز الأخير."));'
          'return out})()):null);\n}')
src = src.replace(tail, merged, 1)

assert 'var B="4.7.113"' in src
src = src.replace('var B="4.7.113"', 'var B="4.7.114"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
shutil.move(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
css_anchor = '.egx-wl-r b{font-size:13px;color:#efe9ff;min-width:54px}'
assert ih.count(css_anchor) == 1
css_new = (css_anchor +
           '\n.egx-zf-sec{font-size:12px;color:#b9a8e8;margin:10px 2px 5px;font-weight:700}'
           '\n.egx-zf-bdg{font-size:10px;padding:2px 7px;border-radius:8px;background:rgba(45,214,138,.16);color:#3fe08f;border:1px solid rgba(45,214,138,.4);white-space:nowrap}'
           '\n.egx-zf-bdg.no{background:rgba(240,110,110,.12);color:#ff8b8b;border-color:rgba(240,110,110,.35)}')
ih = ih.replace(css_anchor, css_new, 1)
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v384'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v384'", "'egxlens-pwa-v385'"))
json.dump({"v": "4.7.114", "code": 382}, open('version.json', 'w', encoding='utf-8'))

r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-300:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
print('css', 'egx-zf-bdg' in ih, 'sec', 'egx-zf-sec' in ih)
