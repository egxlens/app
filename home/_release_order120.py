import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

a = 'let mcard=(r,bdg)=>{let gate='
assert src.count(a) == 1
b = 'let mcard=(r,bdg)=>{try{egxSweepFix(r)}catch(e){}if(r&&r.__swNo)bdg="wait";let gate='
src = src.replace(a, b, 1)

a = 'bdg==="none"?"لا يوجد دخول":"مرشح")'
assert src.count(a) == 2
b = 'bdg==="none"?"لا يوجد دخول":bdg==="wait"?"مستني سعر":"مرشح")'
src = src.replace(a, b, 2)

assert 'var B="4.7.119"' in src
src = src.replace('var B="4.7.119"', 'var B="4.7.120"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v390'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v390'", "'egxlens-pwa-v391'"))
json.dump({"v": "4.7.120", "code": 388}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
