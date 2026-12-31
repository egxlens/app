import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# 1) level labels on the left so they do not collide with the price label on the right
a = 'kids.push(Te.default.createElement("text",{key:"t"+j,x:W-44,y:yv(L.v)+3.5,fill:L.c,fontSize:9.5,fontWeight:700},L.t+" "+R(L.v)));'
assert src.count(a) == 1
b = 'kids.push(Te.default.createElement("text",{key:"t"+j,x:6,y:yv(L.v)-3,fill:L.c,fontSize:9.5,fontWeight:700},L.t+" "+R(L.v)));'
src = src.replace(a, b, 1)

# 2) the levels card must not say "no levels" while the chart draws them
m = re.search(r'\\u0645\\u0641\\u064A\\u0634 \\u0645\\u0633\\u062A\\u0648\\u064A\\u0627\\u062A[^"]*', src)
print('card empty text found', bool(m))
if m:
    q = src.rfind('"', 0, m.start())
    end = m.end()
    while src[end] != '"':
        end += 1
    new_lit = json.dumps('الخطوط اللي على الشارت فوق من قائمة القناص لآخر جلسة. للتعلم مش توصية.', ensure_ascii=True)
    src = src[:q] + new_lit + src[end + 1:]

open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)
ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
open('index.html', 'w', encoding='utf-8').write(ih.replace(old, new))
sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, (r.stderr[-300:] if r.returncode else ''))
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
