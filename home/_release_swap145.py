# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.144", "4.7.145", 413
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

gi = js.find('(()=>{let on=false')
gj = js.find('})()', gi) + len('})()')
assert gi > 0 and gj > gi
GIFT = js[gi:gj]

LEARN = ('l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:()=>he("learn")},'
         'l.default.createElement("i",null,l.default.createElement(D,{n:"cap"})),l.default.createElement("b",null,"أتعلّم"))')
assert js.count(LEARN) == 1, js.count(LEARN)

# swap: gift goes where أتعلّم was (the middle cell), أتعلّم goes where the gift was
js = js.replace(GIFT + ',' + LEARN, LEARN + ',' + GIFT, 1)
assert js.count('egx-gift-bub') == 1

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v417', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
