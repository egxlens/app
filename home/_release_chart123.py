import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

a = ('n=async s=>{try{var cc=(window.__egx6mo=window.__egx6mo||{}),hi=cc[s];'
     'if(hi&&Date.now()-hi.t<6e5){hi.c&&r.push(hi.c);return}'
     'let c=e8(await e("https://query1.finance.yahoo.com/v8/finance/chart/"+s+".CA?range=6mo&interval=1d"),s);'
     'if(c){cc[s]={t:Date.now(),c};r.push(c)}}catch{}}')
assert src.count(a) == 1
b = ('n=async s=>{try{var cc=(window.__egx6mo=window.__egx6mo||{}),hi=cc[s];'
     'if(hi&&Date.now()-hi.t<6e5){hi.c&&r.push(hi.c);return}'
     'var u="https://query1.finance.yahoo.com/v8/finance/chart/"+s+".CA?range=6mo&interval=1d",c=null;'
     'try{c=e8(await e(u),s)}catch(err){await new Promise(z=>setTimeout(z,1200));c=e8(await e(u),s)}'
     'if(c){cc[s]={t:Date.now(),c};r.push(c)}}catch{}}')
src = src.replace(a, b, 1)

assert 'var B="4.7.122"' in src
src = src.replace('var B="4.7.122"', 'var B="4.7.123"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v393'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v393'", "'egxlens-pwa-v394'"))
json.dump({"v": "4.7.123", "code": 391}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
