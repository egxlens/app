# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.145", "4.7.146", 414
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

GO = '(()=>{try{if(window.EgxGoMenu)return window.EgxGoMenu("%s")}catch(e){}he("%s")})()'

# home «أتعلّم» tile: he("learn") only set the panel and never opened the menu
a_learn = 'onClick:()=>he("learn")'
assert js.count(a_learn) == 1, js.count(a_learn)
js = js.replace(a_learn, 'onClick:' + (GO % ("learn", "learn")), 1)

# المزيد «تحت المراقبة»: same silent tap
a_more = 'l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:onWatch}'
assert js.count(a_more) == 1, js.count(a_more)
js = js.replace(a_more, 'l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:()=>' + (GO % ("today", "today")) + '}', 1)

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v418', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
