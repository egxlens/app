# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.148", "4.7.149", 417
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

# 1. home «أتعلّم» tile: back to the plain handler (the IIFE was running at render time)
old_learn = 'onClick:(()=>{try{Ft(!0)}catch(e){}he("learn")})()'
assert js.count(old_learn) == 1, js.count(old_learn)
js = js.replace(old_learn, 'onClick:()=>he("learn")', 1)

# 2. route handler opens the menu and sets the panel (router scope has he and Ft)
old_route = 'onWatch:()=>he("today")'
assert js.count(old_route) == 1, js.count(old_route)
js = js.replace(old_route, 'onWatch:()=>{try{Ft(!0)}catch(e){}he("today")}', 1)

# 3. the More button uses its prop
old_btn = 'className:"egx-bubble egx-bub-sm",onClick:()=>(()=>{try{Ft(!0)}catch(e){}he("today")})()}'
if js.count(old_btn) == 1:
    js = js.replace(old_btn, 'className:"egx-bubble egx-bub-sm",onClick:onWatch}', 1)
else:
    # already a prop, or written differently: report what is there
    i = js.find('function EgxMoreScreen')
    print("MORE SCREEN:", js[i:i+900].replace("\n", " "))

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v421', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
