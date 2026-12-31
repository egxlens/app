# -*- coding: utf-8 -*-
import hashlib, json, os, re
OLDV, NEWV, NEWCODE = "4.7.152", "4.7.153", 421
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()
a = 'it.state==="confirm"?{t:"اتأكد",c:"ok"}:{t:"مستني",c:"wt"}'
assert js.count(a) == 1, js.count(a)
js = js.replace(a, 'it.state==="confirm"?{t:"عدّى المستوى",c:"ok"}:{t:"مستني المستوى",c:"wt"}', 1)
assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8"); new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data); os.remove(old_js); h = h.replace(old_js, new_js)
sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v425', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
