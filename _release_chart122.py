import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# per-symbol 10-minute cache on the 6-month bar loader
a = ('n=async s=>{try{let c=e8(await e("https://query1.finance.yahoo.com/v8/finance/chart/"+s+".CA?range=6mo&interval=1d"),s);'
     'c&&r.push(c)}catch{}}')
assert src.count(a) == 1
b = ('n=async s=>{try{var cc=(window.__egx6mo=window.__egx6mo||{}),hi=cc[s];'
     'if(hi&&Date.now()-hi.t<6e5){hi.c&&r.push(hi.c);return}'
     'let c=e8(await e("https://query1.finance.yahoo.com/v8/finance/chart/"+s+".CA?range=6mo&interval=1d"),s);'
     'if(c){cc[s]={t:Date.now(),c};r.push(c)}}catch{}}')
src = src.replace(a, b, 1)

# gentler fan-out: 2 workers with a 300ms gap instead of 5 workers flat out
a = 'Array.from({length:5},async()=>{for(;i.length;)await n(i.shift())})'
assert src.count(a) == 1
b = 'Array.from({length:2},async()=>{for(;i.length;){await n(i.shift());await new Promise(s=>setTimeout(s,300))}})'
src = src.replace(a, b, 1)

assert 'var B="4.7.121"' in src
src = src.replace('var B="4.7.121"', 'var B="4.7.122"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v392'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v392'", "'egxlens-pwa-v393'"))
json.dump({"v": "4.7.122", "code": 390}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
