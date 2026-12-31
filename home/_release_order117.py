import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

ih = open('index.html', encoding='utf-8').read()
anchor = '.egx-zf-bdg.no{background:rgba(240,110,110,.12);color:#ff8b8b;border-color:rgba(240,110,110,.35)}'
assert ih.count(anchor) == 1
add = (anchor +
       '\n.egx-zf-neg .egx-pick-top{flex-wrap:nowrap;align-items:center;gap:6px}'
       '\n.egx-zf-neg .egx-symchip{flex:1 1 auto;min-width:0;width:auto;max-width:100%}'
       '\n.egx-zf-neg .egx-symchip-s{font-size:13px}'
       '\n.egx-zf-neg .egx-symchip-n{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}'
       '\n.egx-zf-neg .egx-pick-star{flex:0 0 auto}'
       '\n.egx-zf-neg .egx-pick-top .egx-zf-bdg{margin-left:auto}')
ih = ih.replace(anchor, add, 1)
open('index.html', 'w', encoding='utf-8').write(ih)

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', ih).group(1)
src = open(old, encoding='utf-8').read()
assert 'var B="4.7.116"' in src
src = src.replace('var B="4.7.116"', 'var B="4.7.117"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)
ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v387'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v387'", "'egxlens-pwa-v388'"))
json.dump({"v": "4.7.117", "code": 385}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-200:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
