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

# ---- 1) hide the "15 min delay" chip (parent 10:06 item 2) ----
a1 = "      '.egx-above{margin-top:6px;font-size:12px;color:#ffcf6b;font-weight:800}',\n"
assert s.count(a1) == 1, ('a1', s.count(a1))
s = s.replace(a1, a1 + "      '.egx-delay{display:none!important}',\n", 1)

# ---- 2) rewrite entryLine with a shared live-price cache ----
start = s.index('  function entryLine(){')
end = s.index('  function render(){', start)
old = s[start:end]
assert 'egx-entryline' in old

D = u'\u0627\u0644\u062f\u062e\u0648\u0644'          # الدخول
S = u'\u0627\u0644\u0633\u0639\u0631 \u0627\u0644\u062d\u0627\u0644\u064a'  # السعر الحالي
F = u'\u0627\u0644\u0641\u0631\u0642'                # الفرق
NA = u'\u0645\u0634 \u0645\u062a\u0627\u062d'        # مش متاح
HDR = u'\u0627\u0644\u0633\u0639\u0631 \u0648\u0627\u0644\u062f\u062e\u0648\u0644'  # السعر والدخول
DOT = u' \u00b7 '

new = (
"  var _LP=null,_LPT=0;\n"
"  function getLive(cb){\n"
"    var t0=Date.now();\n"
"    if(_LP&&t0-_LPT<60000){ cb(_LP); return; }\n"
"    fetch('/app/live.json?x='+t0,{cache:'no-store'}).then(function(r){return r.json();}).then(function(j){ _LP=(j&&j.prices)||{}; _LPT=Date.now(); cb(_LP); }).catch(function(){ cb(_LP||{}); });\n"
"  }\n"
"  function entryLine(){\n"
"    try{\n"
"      var L=function(x){ return '" + esc(u'\u2066') + "'+x+'" + esc(u'\u2069') + "'; };\n"
"      var vv=null; try{ vv=JSON.parse(sessionStorage.getItem('egx_view_v1')||'null'); }catch(e){}\n"
"      var ex=document.getElementById('egx-entryline');\n"
"      var ok=!!(vv&&vv.tab==='chart'&&vv.sym);\n"
"      var st=ok?(DATA&&DATA[vv.sym]):null;\n"
"      if(!ok||!st||st.entry==null){ if(ex&&ex.parentNode) ex.parentNode.removeChild(ex); return; }\n"
"      var cp=document.getElementById('egx-chartplan');\n"
"      var line=cp?cp.querySelector('.egx-entryline'):null;\n"
"      if(!line){\n"
"        if(ex&&ex.parentNode) ex.parentNode.removeChild(ex);\n"
"        line=document.createElement('div'); line.className='f egx-entryline';\n"
"        if(cp){ cp.appendChild(line); }\n"
"        else{\n"
"          var host=document.querySelector('.egx-pane'); if(!host) return;\n"
"          var card=document.createElement('div'); card.id='egx-entryline'; card.className='egx-cplan';\n"
"          card.innerHTML='<div class=\"h\"><b>" + esc(HDR) + "</b><em>'+vv.sym+'</em></div>';\n"
"          card.appendChild(line); host.insertBefore(card, host.firstChild);\n"
"        }\n"
"      }\n"
"      var sym=vv.sym, entry=st.entry;\n"
"      var paint=function(pr){\n"
"        var el=document.querySelector('.egx-entryline'); if(!el) return;\n"
"        var p=pr&&pr[sym+'.CA']&&pr[sym+'.CA'].p;\n"
"        if(p==null){ el.textContent='" + esc(D) + " '+L(entry)+'" + esc(DOT + S + ' ') + "'+'" + esc(NA) + "'; return; }\n"
"        var d=(p/entry-1)*100; var sign=d>0?'+':'';\n"
"        el.textContent='" + esc(D) + " '+L(entry)+'" + esc(DOT + S + ' ') + "'+L(p)+'" + esc(DOT + F + ' ') + "'+L(sign+d.toFixed(1)+'%');\n"
"      };\n"
"      if(_LP) paint(_LP); else line.textContent='" + esc(D) + " '+L(entry)+'" + esc(DOT + S + ' ') + "'+'" + esc(u'\u2026') + "';\n"
"      getLive(paint);\n"
"    }catch(e){}\n"
"  }\n"
)
s = s[:start] + new + s[end:]

# ---- 3) version ----
assert s.count('var gu="4.6.76"') == 1
s = s.replace('var gu="4.6.76"', 'var gu="4.6.77"')

io.open(P, 'w', encoding='utf-8').write(s)
vj = json.load(io.open('/downloads/rc2/version.json', encoding='utf-8'))
vj['v'] = '4.6.77'; vj['code'] = 77
io.open('/downloads/rc2/version.json', 'w', encoding='utf-8').write(json.dumps(vj, ensure_ascii=False))
print('ok')
