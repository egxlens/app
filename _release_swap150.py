# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.149", "4.7.150", 418
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

gi = js.find('(()=>{let on=false')
gj = js.find('})()', gi) + len('})()')
assert gi > 0 and gj > gi
GIFT = js[gi:gj]

LEARN_START = 'l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:()=>he("learn")}'
li = js.find(LEARN_START)
assert li > 0, "learn tile not found"
lj = js.find('l.default.createElement("b",null,"أتعلّم"))', li)
assert lj > li
lj += len('l.default.createElement("b",null,"أتعلّم"))')
LEARN = js[li:lj]

# swap the two tiles in place, keeping whatever sits between them (محفظتي)
between = js[gj:li]
assert 'محفظتي' in between, repr(between[:120])
js = js[:gi] + LEARN + between + GIFT + js[lj:]

# sanity: order in the grid string
seg = js[js.find('egx-bubbles-6'):js.find('egx-bubbles-6') + 4000]
assert seg.find('he("learn")') < seg.find('egx-gift-bub'), "swap did not apply"

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v422', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
