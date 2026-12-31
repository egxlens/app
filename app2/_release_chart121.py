import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# 1) three attempts in the browser path instead of one (the loop already waits 1.5s between tries)
a = 'n=nt?[t,r,t]:[r]'
assert src.count(a) == 1
src = src.replace(a, 'n=nt?[t,r,t]:[r,r,r]', 1)

# 2) five-minute in-memory cache so repeated chart opens do not re-hit the source
a = 'async function r6(e){try{let t=await $8(e);return R8(e,t),{data:t,cached:!1}}'
assert src.count(a) == 1
b = ('async function r6(e){try{var cc=(window.__egxBarsCache=window.__egxBarsCache||{}),hi=cc[e];'
     'if(hi&&Date.now()-hi.t<3e5)return{data:hi.data,cached:!1};'
     'let t=await $8(e);return cc[e]={t:Date.now(),data:t},R8(e,t),{data:t,cached:!1}}')
src = src.replace(a, b, 1)

# 3) slow the live-chart refresh from ~80s to 5 minutes
a = 'Date.now()-Pi.current>8e4'
assert src.count(a) == 1
src = src.replace(a, 'Date.now()-Pi.current>3e5', 1)
a = 'Date.now()-Pi.current>12e4'
assert src.count(a) == 1
src = src.replace(a, 'Date.now()-Pi.current>3e5', 1)

assert 'var B="4.7.120"' in src
src = src.replace('var B="4.7.120"', 'var B="4.7.121"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v391'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v391'", "'egxlens-pwa-v392'"))
json.dump({"v": "4.7.121", "code": 389}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
