# -*- coding: utf-8 -*-
import io, json

P = '/downloads/rc2/index.html'
s = io.open(P, encoding='utf-8').read()

def esc(x):
    out = []
    for ch in x:
        o = ord(ch)
        if o < 128:
            out.append(ch)
        elif o <= 0xFFFF:
            out.append('\\u%04x' % o)
        else:
            out.append(ch)
    return ''.join(out)

LRI = esc(u'\u2066'); PDI = esc(u'\u2069')

# ---- 1) getLive also keeps the feed's own timestamp ----
old = "  var _LP=null,_LPT=0;\n"
assert s.count(old) == 1
s = s.replace(old, "  var _LP=null,_LPT=0,_LAT='';\n", 1)
old = "then(function(j){ _LP=(j&&j.prices)||{}; _LPT=Date.now(); cb(_LP); })"
assert s.count(old) == 1
s = s.replace(old, "then(function(j){ _LP=(j&&j.prices)||{}; _LAT=(j&&j.at)||''; _LPT=Date.now(); cb(_LP); })", 1)

# ---- 2) heroLive(): live price in the hero + last close underneath ----
anchor = "  function entryLine(){"
assert s.count(anchor) == 1

LASTCLOSE = u'\u0622\u062e\u0631 \u0625\u063a\u0644\u0627\u0642'      # آخر إغلاق
CLOSE = u'\u0625\u063a\u0644\u0627\u0642'                              # إغلاق

hero = (
"  function heroLive(){\n"
"    try{\n"
"      var L=function(x){ return '" + LRI + "'+x+'" + PDI + "'; };\n"
"      var vv=null; try{ vv=JSON.parse(sessionStorage.getItem('egx_view_v1')||'null'); }catch(e){}\n"
"      var hero=document.querySelector('.egx-hero');\n"
"      if(!hero||!vv||vv.tab!=='chart'||!vv.sym) return;\n"
"      var sym=vv.sym;\n"
"      var lbl=hero.querySelector('.egx-hero-sym');\n"
"      if(!lbl||String(lbl.textContent||'').trim()!==sym) return;\n"
"      var pb=hero.querySelector('.egx-hero-price b');\n"
"      var ch=hero.querySelector('.egx-change');\n"
"      var dt=hero.querySelector('.egx-hero-date');\n"
"      if(!pb) return;\n"
"      if(hero.getAttribute('data-sym')!==sym){\n"
"        hero.removeAttribute('data-close'); hero.removeAttribute('data-chg'); hero.removeAttribute('data-chgcls'); hero.removeAttribute('data-date');\n"
"        hero.setAttribute('data-sym', sym);\n"
"      }\n"
"      if(hero.getAttribute('data-close')===null){\n"
"        hero.setAttribute('data-close', String(pb.textContent||'').trim());\n"
"        hero.setAttribute('data-chg', ch?String(ch.textContent||''):'');\n"
"        hero.setAttribute('data-chgcls', ch?String(ch.className||''):'');\n"
"        var dn=dt?dt.firstChild:null;\n"
"        hero.setAttribute('data-date', (dn&&dn.nodeType===3)?String(dn.nodeValue||''):'');\n"
"      }\n"
"      var closeTxt=hero.getAttribute('data-close')||'';\n"
"      var closeN=parseFloat(String(closeTxt).replace(/,/g,''));\n"
"      var restore=function(){\n"
"        if(pb.textContent!==closeTxt) pb.textContent=closeTxt;\n"
"        var c0=hero.getAttribute('data-chg')||'', cc0=hero.getAttribute('data-chgcls')||'';\n"
"        if(ch&&c0&&ch.textContent!==c0) ch.textContent=c0;\n"
"        if(ch&&cc0&&ch.className!==cc0) ch.className=cc0;\n"
"        var d0=hero.getAttribute('data-date')||'';\n"
"        if(dt&&d0&&dt.firstChild&&dt.firstChild.nodeType===3&&dt.firstChild.nodeValue!==d0) dt.firstChild.nodeValue=d0;\n"
"      };\n"
"      getLive(function(pr){\n"
"        var p=pr&&pr[sym+'.CA']&&pr[sym+'.CA'].p;\n"
"        if(p==null||!isFinite(closeN)||closeN<=0||!_LAT||_LAT<cairoStamp(-35)){ restore(); return; }\n"
"        var v=Number(p).toFixed(2);\n"
"        if(pb.textContent!==v) pb.textContent=v;\n"
"        var d=p-closeN, pct=d/closeN*100, sign=d>0?'+':'';\n"
"        if(ch){\n"
"          var cls='egx-change '+(d>=0?'up':'dn'); if(ch.className!==cls) ch.className=cls;\n"
"          var t=sign+d.toFixed(2)+' ('+L(sign+pct.toFixed(2)+'%')+')'; if(ch.textContent!==t) ch.textContent=t;\n"
"        }\n"
"        if(dt&&dt.firstChild&&dt.firstChild.nodeType===3){\n"
"          var d0=hero.getAttribute('data-date')||'';\n"
"          var rest=d0.replace(/^" + esc(CLOSE) + "\\s*/,'');\n"
"          var nt='" + esc(LASTCLOSE) + " '+rest+' " + esc(u'\u2014') + " '+L(closeTxt);\n"
"          if(dt.firstChild.nodeValue!==nt) dt.firstChild.nodeValue=nt;\n"
"        }\n"
"      });\n"
"    }catch(e){}\n"
"  }\n"
)
s = s[:s.index(anchor)] + hero + s[s.index(anchor):]

# ---- 3) run it from the debounce chain and from a throttled hero observer ----
a3 = "render();keyNote();staleBanner();toolsVer();markAbove();entryLine();"
assert s.count(a3) == 1
s = s.replace(a3, "render();keyNote();staleBanner();toolsVer();markAbove();entryLine();heroLive();", 1)

a4 = "    new MutationObserver(function(){if(NAVDONE)return;clearTimeout(t);"
assert s.count(a4) == 1
obs = ("    var _hT=0;\n"
       "    new MutationObserver(function(){ var n=Date.now(); if(n-_hT<800) return; _hT=n; heroLive(); }).observe(document.body,{childList:true,subtree:true,characterData:true});\n")
s = s.replace(a4, obs + a4, 1)

# ---- 4) the feed is ~15 min behind by design: give it 35 min before calling it stale ----
assert s.count("at<cairoStamp(-25)") == 1
s = s.replace("at<cairoStamp(-25)", "at<cairoStamp(-35)", 1)

# ---- 5) version ----
assert s.count('var gu="4.6.77"') == 1
s = s.replace('var gu="4.6.77"', 'var gu="4.6.78"')

io.open(P, 'w', encoding='utf-8').write(s)
vj = json.load(io.open('/downloads/rc2/version.json', encoding='utf-8'))
vj['v'] = '4.6.78'; vj['code'] = 78
io.open('/downloads/rc2/version.json', 'w', encoding='utf-8').write(json.dumps(vj, ensure_ascii=False))
print('ok')
