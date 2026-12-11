import hashlib, json, os, re, shutil, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

a = '[fr,z]=(0,l.useState)("spec")'
assert src.count(a) == 1
src = src.replace(a, '[fr,z]=(0,l.useState)("all")', 1)

assert 'var B="4.7.115"' in src
src = src.replace('var B="4.7.115"', 'var B="4.7.116"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
shutil.move(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v386'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v386'", "'egxlens-pwa-v387'"))
json.dump({"v": "4.7.116", "code": 384}, open('version.json', 'w', encoding='utf-8'))

r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-300:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
