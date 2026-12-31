# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.146", "4.7.147", 415
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

a = '(()=>{try{if(window.EgxGoMenu)return window.EgxGoMenu("%s")}catch(e){}he("%s")})()'
n = 0
for panel in ("today", "learn"):
    old = a % (panel, panel)
    new = '(()=>{try{return EgxGoMenu("%s")}catch(e){}he("%s")})()' % (panel, panel)
    assert js.count(old) == 1, (panel, js.count(old))
    js = js.replace(old, new, 1)
    n += 1

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v419', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js, "patched", n)
