import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

marker = '{className:"egx-live-foot"},'
i = src.find(marker)
assert i > 0, 'footer not found'
q0 = i + len(marker)          # opening quote of the footer text literal
j = q0 + 1
while True:
    if src[j] == '\\':
        j += 2
        continue
    if src[j] == '"':
        break
    j += 1
new_lit = json.dumps('الشارت من بياناتنا اليومية اللي بتتحدث بعد كل جلسة، وللتعلم مش توصية.', ensure_ascii=True)
src = src[:q0] + new_lit + src[j + 1:]

pat = re.compile(r'Te\.default\.createElement\("a",\{href:"https://www\.tradingview\.com/chart/\?symbol=EGX%3A"\+p,target:"_blank",rel:"noreferrer"\},"[^"]*"\)," \\xB7 ",\s*')
print('tv link matches', len(pat.findall(src)))
src = pat.sub('', src, count=1)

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
