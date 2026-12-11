# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.151", "4.7.152", 420
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

old_h = ('  l.default.createElement("div",{className:"egx-wp-h"},\n'
         '   l.default.createElement("b",null,"أسهم تحت المراقبة"),\n'
         '   l.default.createElement("span",{className:"egx-wp-n"},ar(items.length))),\n')
assert js.count(old_h) == 1, js.count(old_h)
js = js.replace(old_h, '', 1)

old_note = ('  l.default.createElement("div",{className:"egx-wp-note"},dt?("لقطة "+dt+" · كل سهم على مستوى سعر، والبعد بالمئة عن المستوى. تعليمي، مش توصية."):"تعليمي، مش توصية."),')
assert js.count(old_note) == 1, js.count(old_note)
new_note = ('  l.default.createElement("div",{className:"egx-wp-note"},'
            'ar(items.length)+" أسهم · "+(dt?("لقطة "+dt+" · "):"")+"كل سهم على مستوى سعر، والبعد بالمئة عن المستوى. تعليمي، مش توصية."),')
js = js.replace(old_note, new_note, 1)

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v424', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
