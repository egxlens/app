import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# 1) the levels card under the chart: replace its "the chart above is TradingView" sentence
m = re.search(r'\\u0627\\u0644\\u0634\\u0627\\u0631\\u062A \\u0641\\u0648\\u0642 \\u0645\\u0646 TradingView[^"]*', src)
print('sentence found', bool(m))
if m:
    start = m.start()
    # walk back to the opening quote of this literal
    q = src.rfind('"', 0, start)
    end = m.end()
    while src[end] != '"':
        end += 1
    new_lit = json.dumps('مستويات الخطة مرسومة على الشارت فوق، والبيانات تعليمية مش توصية.', ensure_ascii=True)
    src = src[:q] + new_lit + src[end + 1:]

# 2) drop the "open on TradingView" link inside that card
pat = re.compile(r'Te\.default\.createElement\("a",\{href:"https://www\.tradingview\.com/chart/\?symbol=EGX%3A"\+e,target:"_blank",rel:"noreferrer"\},"[^"]*"\),\s*')
print('card link matches', len(pat.findall(src)))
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
print('remaining tradingview strings', len(re.findall('tradingview', src, re.I)))
