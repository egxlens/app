# -*- coding: utf-8 -*-
import hashlib, io, json, os, re, subprocess, sys

OLDV, NEWV, NEWCODE, OLDSW, NEWSW = "4.7.136", "4.7.137", 405, "v407", "v408"
h = open("index.html", encoding="utf-8").read()
orig_h = h

# 1) band: add the "far" band, >20% above the zone top (v[1])
a = 'if(p>=v[0]*0.995&&p<=v[1]*1.005)return "in";return p>v[1]?"above":"below"}'
b = 'if(p>=v[0]*0.995&&p<=v[1]*1.005)return "in";if(p>v[1]*1.2)return "far";return p>v[1]?"above":"below"}'
assert h.count(a) == 1, ("band", h.count(a))
h = h.replace(a, b)

# 2) pill label + class
a2 = ('var want=b3==="in"?"\\u062c\\u0627\\u0647\\u0632 \\u0644\\u0644\\u062f\\u062e\\u0648\\u0644":(b3==="above"?"\\u0645\\u0646\\u062a\\u0638\\u0631 \\u0627\\u0644\\u062f\\u062e\\u0648\\u0644":"\\u062a\\u062d\\u062a \\u0627\\u0644\\u0645\\u0646\\u0637\\u0642\\u0629 \\u2014 \\u0627\\u0633\\u062a\\u0646\\u0649");\n'
      '      var cls="egx-st "+(b3==="in"?"rd":(b3==="above"?"wt":"bl"));')
b2 = ('var want=b3==="in"?"\\u062c\\u0627\\u0647\\u0632 \\u0644\\u0644\\u062f\\u062e\\u0648\\u0644":(b3==="far"?"\\u0641\\u0627\\u062a \\u0627\\u0644\\u062f\\u062e\\u0648\\u0644":(b3==="above"?"\\u0645\\u0646\\u062a\\u0638\\u0631 \\u0627\\u0644\\u062f\\u062e\\u0648\\u0644":"\\u062a\\u062d\\u062a \\u0627\\u0644\\u0645\\u0646\\u0637\\u0642\\u0629 \\u2014 \\u0627\\u0633\\u062a\\u0646\\u0649"));\n'
      '      var cls="egx-st "+(b3==="in"?"rd":(b3==="far"?"fr":(b3==="above"?"wt":"bl")));')
assert h.count(a2) == 1, ("pill", h.count(a2))
h = h.replace(a2, b2)

# 3) CSS for the red far pill, right after the .bl rule
a3 = '.egx-st.bl{background:#5a2a2a;border-color:#8a3c3c;color:#ffd9d9}'
b3s = a3 + '\n.egx-st.fr{background:#b3261e;border-color:#d43b31;color:#fff5f4}'
assert h.count(a3) == 1, ("css", h.count(a3))
h = h.replace(a3, b3s)

# 4) bundle version bump + rename to its own md5 prefix
m = re.search(r'app\.[0-9a-f]{10}\.js', h)
assert m, 'no bundle ref in index.html'
old_js = m.group(0)
src = open(old_js, encoding="utf-8").read()
assert src.count('var B="%s"' % OLDV) == 1, "bundle version literal"
src = src.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = src.encode("utf-8")
new_hash = hashlib.md5(data).hexdigest()[:10]
new_js = "app.%s.js" % new_hash
open(new_js, "wb").write(data)
assert h.count(old_js) == 1, ("index ref", h.count(old_js))
h = h.replace(old_js, new_js)

# 5) service worker + version.json
sw = open("sw.js", encoding="utf-8").read()
assert sw.count("egxlens-pwa-" + OLDSW) == 1, "sw version"
sw = sw.replace("egxlens-pwa-" + OLDSW, "egxlens-pwa-" + NEWSW)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))

open("index.html", "w", encoding="utf-8").write(h)
os.remove(old_js)
print("bundle", new_js, "md5", hashlib.md5(data).hexdigest())
print("index.html bytes", len(orig_h), "->", len(h))
