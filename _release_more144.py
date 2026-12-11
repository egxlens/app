# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.143", "4.7.144", 412
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

# 1. keep the gift tile code verbatim
gi = js.find('(()=>{let on=false')
gj = js.find('})()', gi) + len('})()')
assert gi > 0 and gj > gi
GIFT = js[gi:gj]

# 2. rebuild the home grid: 6 tiles only
start = js.find('l.default.createElement("div",{className:"egx-bubbles"},')
end = js.find(',l.default.createElement(Qk7,null)', start)
assert start > 0 and end > start


def tile(icon, label, click, cls="", extra=""):
    return ('l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm%s",onClick:%s},'
            'l.default.createElement("i",null,l.default.createElement(D,{n:"%s"})),'
            'l.default.createElement("b",null,"%s")%s)') % (cls, click, icon, label, extra)


GRID = ('l.default.createElement("div",{className:"egx-bubbles egx-bubbles-6"},'
        + tile("radar", "القناص", '()=>pt("sniper")') + ','
        + tile("target", "أسهم قيادية", '()=>pt("accum")') + ','
        + GIFT + ','
        + tile("briefcase", "محفظتي", '()=>pt("watch")') + ','
        + tile("cap", "أتعلّم", '()=>he("learn")') + ','
        + 'l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm egx-bub-more",onClick:()=>pt("more")},'
          'l.default.createElement("i",null,l.default.createElement(D,{n:"grid"})),'
          'l.default.createElement("b",null,"المزيد"),l.default.createElement("small",null,"٣ قوايم"))'
        + ')')
js = js[:start] + GRID + js[end:]

# 3. the More screen
MORE = '''function EgxMoreScreen({onLive,onWatch,onTayari}){
 return l.default.createElement("div",{className:"egx-ty"},
  l.default.createElement("div",{className:"egx-al-top"},l.default.createElement("b",null,"المزيد")),
  l.default.createElement("div",{className:"egx-al-note"},"كل قايمة في مكان واحد. تعليمي، مش توصية."),
  l.default.createElement("div",{className:"egx-bubbles egx-bubbles-more"},
   l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:onLive},l.default.createElement("i",null,l.default.createElement(D,{n:"bolt"})),l.default.createElement("b",null,"أسهم السوق")),
   l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:onWatch},l.default.createElement("i",null,l.default.createElement(D,{n:"target"})),l.default.createElement("b",null,"تحت المراقبة")),
   l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm red",onClick:onTayari},l.default.createElement("i",null,l.default.createElement(D,{n:"plane"})),l.default.createElement("b",null,"الطياري"))));
}
'''
anchor_fn = 'function EgxLeadersScreen('
assert js.count(anchor_fn) == 1
js = js.replace(anchor_fn, MORE + anchor_fn, 1)

# 4. route + tab list
a_route = 'O==="accum"&&l.default.createElement(EgxLeadersScreen'
assert js.count(a_route) == 1
js = js.replace(a_route, 'O==="more"&&l.default.createElement(EgxMoreScreen,{onLive:()=>pt("live"),onWatch:()=>he("today"),onTayari:()=>pt("tayari")}),' + a_route, 1)
a_tabs = '"hits","safara","accum"]'
assert js.count(a_tabs) == 1
js = js.replace(a_tabs, '"hits","safara","accum","more"]', 1)

# 5. safara list stays inside القناص
a_sn = 'O==="sniper"&&l.default.createElement(l.default.Fragment,null,l.default.createElement("div",{className:"egx-stamp"}'
assert js.count(a_sn) == 1
js = js.replace(a_sn, 'O==="sniper"&&l.default.createElement(l.default.Fragment,null,'
              'l.default.createElement("div",{className:"egx-safara-row"},'
              'l.default.createElement("button",{type:"button",className:"egx-safara-link",onClick:()=>pt("safara")},"أسهم الصفارة")),'
              'l.default.createElement("div",{className:"egx-stamp"}', 1)

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

CSS = """
.egx-bubbles-6{gap:16px 10px!important;margin-top:10px!important}
.egx-bub-more{border:1px dashed rgba(167,139,250,.45)!important;border-radius:18px}
.egx-bub-more small{font-size:10px;color:#b9a8e8}
.egx-bubbles-more{margin-top:18px!important;gap:18px 10px!important}
.egx-safara-row{display:flex;justify-content:flex-start;margin:0 2px 8px}
.egx-safara-link{font:inherit;font-size:11.5px;padding:6px 12px;border-radius:999px;border:1px solid #5a4a86;background:#241a3d;color:#d9cffa;cursor:pointer}
"""
anchor_css = ".egx-gift-bub.on b{color:#fff!important}"
assert h.count(anchor_css) == 1
h = h.replace(anchor_css, anchor_css + "\n" + CSS.strip())

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v416', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
