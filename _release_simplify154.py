# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.153", "4.7.154", 422
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

# --- 1. home grid: four tiles only
gi = js.find('(()=>{let on=false')
gj = js.find('})()', gi) + len('})()')
GIFT = js[gi:gj]

LEADERS = ('l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:()=>pt("accum")},'
           'l.default.createElement("i",null,l.default.createElement(D,{n:"target"})),l.default.createElement("b",null,"أسهم قيادية"))')
LEARN = ('l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:()=>he("learn")},'
         'l.default.createElement("i",null,l.default.createElement(D,{n:"cap"})),l.default.createElement("b",null,"أتعلّم"))')
for s in (LEADERS, LEARN):
    assert js.count(s) == 1, (s[:60], js.count(s))
    js = js.replace(s + ',', '', 1)

# --- 2. More screen gets them
old_more = 'l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm red",onClick:onTayari}'
assert js.count(old_more) == 1
MORE_ADD = ('l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:onLeaders},'
            'l.default.createElement("i",null,l.default.createElement(D,{n:"target"})),l.default.createElement("b",null,"أسهم قيادية")),'
            'l.default.createElement("button",{type:"button",className:"egx-bubble egx-bub-sm",onClick:onLearn},'
            'l.default.createElement("i",null,l.default.createElement(D,{n:"cap"})),l.default.createElement("b",null,"أتعلّم")),')
js = js.replace(old_more, MORE_ADD + old_more, 1)
old_sig = 'function EgxMoreScreen({onLive,onWatch,onTayari})'
assert js.count(old_sig) == 1
js = js.replace(old_sig, 'function EgxMoreScreen({onLive,onWatch,onTayari,onLeaders,onLearn})', 1)
old_route = 'O==="more"&&l.default.createElement(EgxMoreScreen,{onLive:()=>pt("live"),onWatch:()=>{try{Ft(!0)}catch(e){}he("today")},onTayari:()=>pt("tayari")})'
assert js.count(old_route) == 1, js.count(old_route)
js = js.replace(old_route, 'O==="more"&&l.default.createElement(EgxMoreScreen,{onLive:()=>pt("live"),onWatch:()=>{try{Ft(!0)}catch(e){}he("today")},onTayari:()=>pt("tayari"),onLeaders:()=>pt("accum"),onLearn:()=>he("learn")})', 1)

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

# --- 3. CSS: slimming + folding styles
CSS = """
.egx-menu .egx-msearch,.egx-menu .egx-menu-off,.egx-menu .egx-fit-in,.egx-menu .egx-fit-det,.egx-menu .egx-acc-today{display:none!important}
.egx-why{margin:8px 2px 6px;font-size:11.5px;color:#b9a8e8}
.egx-why summary{cursor:pointer;list-style:none;display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border-radius:999px;border:1px solid #5a4a86;background:#241a3d;color:#d9cffa;font-size:11.5px}
.egx-why summary::-webkit-details-marker{display:none}
.egx-why[open] summary{margin-bottom:8px}
.egx-why .egx-menu-info{display:block!important;margin-top:6px;padding:10px 12px;border-radius:12px;background:#190b2a;border:1px solid #3e1a67}
.egx-pick .egx-zf-typ,.egx-pick .egx-zf-touch,.egx-pick .egx-sw,.egx-pick .egx-mrow-d{display:none!important}
.egx-more-off{display:flex;align-items:center;gap:8px;margin:10px 2px;font-size:12px;color:#c9bfdc}
.egx-more-off input{width:16px;height:16px}
"""
anchor_css = ".egx-wp-empty span{font-size:11.5px;color:#a99bd0}"
assert h.count(anchor_css) == 1
h = h.replace(anchor_css, anchor_css + "\n" + CSS.strip())

# --- 4. decorator: fold the update info behind «ليه؟» and put the menu-off toggle in أدوات
DECO = """
<script id="egx-simplify154">
(function(){
  function menu(){return document.querySelector('.egx-menu')}
  function fold(){
    var m=menu(); if(!m)return;
    var info=m.querySelector('.egx-menu-info'); if(!info)return;
    var det=m.querySelector('.egx-why');
    if(!det){
      det=document.createElement('details'); det.className='egx-why';
      var s=document.createElement('summary'); s.textContent='آخر تحديث · ليه؟';
      det.appendChild(s); info.parentNode.insertBefore(det,info);
    }
    if(info.parentNode!==det)det.appendChild(info);
  }
  function toolsToggle(){
    var t=document.querySelector('.egx-tools,.egx-ty'); if(!t)return;
    if(t.querySelector('.egx-more-off'))return;
    if(!/اشتراكي|النسخ الاحتياطي/.test(t.innerText||''))return;
    var lab=document.createElement('label'); lab.className='egx-more-off';
    var cb=document.createElement('input'); cb.type='checkbox';
    try{cb.checked=localStorage.getItem('egx_menu_off_v1')==='1'}catch(e){}
    cb.addEventListener('change',function(){try{localStorage.setItem('egx_menu_off_v1',cb.checked?'1':'')}catch(e){}});
    lab.appendChild(cb); lab.appendChild(document.createTextNode(' متظهرش شاشة الدخول تاني'));
    t.appendChild(lab);
  }
  var tm=null;function q(){clearTimeout(tm);tm=setTimeout(function(){try{fold();toolsToggle()}catch(e){}},120)}
  if(document.readyState!=='loading')q();else document.addEventListener('DOMContentLoaded',q);
  try{new MutationObserver(q).observe(document.documentElement,{childList:true,subtree:true})}catch(e){}
  setInterval(function(){try{fold();toolsToggle()}catch(e){}},1500);
})();
</script>
"""
assert h.count("</body>") == 1
h = h.replace("</body>", DECO + "</body>", 1)

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v426', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
