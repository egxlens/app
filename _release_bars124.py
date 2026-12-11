import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

a = ('async function r6(e){try{var cc=(window.__egxBarsCache=window.__egxBarsCache||{}),hi=cc[e];'
     'if(hi&&Date.now()-hi.t<3e5)return{data:hi.data,cached:!1};'
     'let t=await $8(e);return cc[e]={t:Date.now(),data:t},R8(e,t),{data:t,cached:!1}}')
assert src.count(a) == 1
b = ('var __egxBarsPubP=null;'
     'function egxBarsPub(){return __egxBarsPubP||(__egxBarsPubP=fetch("bars.json",{cache:"force-cache"})'
     '.then(function(r){return r&&r.ok?r.json():null}).catch(function(){return null}))}'
     'async function r6(e){try{var cc=(window.__egxBarsCache=window.__egxBarsCache||{}),hi=cc[e];'
     'if(hi&&Date.now()-hi.t<3e5)return{data:hi.data,cached:!1};'
     'var pub=await egxBarsPub(),pb=pub&&pub.bars&&pub.bars[String(e).toUpperCase()];'
     'if(Array.isArray(pb)&&pb.length>=30){'
     'var bb=pb.map(function(r){var s=String(r[0]);'
     'return {t:Date.parse(s.slice(0,4)+"-"+s.slice(4,6)+"-"+s.slice(6,8)+"T12:00:00Z"),o:r[1],h:r[2],l:r[3],c:r[4],v:r[5]||0}});'
     'var d0={name:e,bars:bb,own:bb.length};cc[e]={t:Date.now(),data:d0};return {data:d0,cached:!1}}'
     'let t=await $8(e);return cc[e]={t:Date.now(),data:t},R8(e,t),{data:t,cached:!1}}')
src = src.replace(a, b, 1)

assert 'var B="4.7.123"' in src
src = src.replace('var B="4.7.123"', 'var B="4.7.124"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v394'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v394'", "'egxlens-pwa-v395'"))
json.dump({"v": "4.7.124", "code": 392}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
