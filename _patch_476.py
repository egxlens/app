# -*- coding: utf-8 -*-
import io, json, re, sys

P = '/downloads/rc2/index.html'
s = io.open(P, encoding='utf-8').read()
orig = s

def esc(x):
    # keep ASCII source: produce \uXXXX escapes for non-ascii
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

def rep(old, new, count=1):
    global s
    assert s.count(old) == count, ('anchor count', s.count(old), old[:80])
    s = s.replace(old, new, count)

# ---------- 1) ready-list header count reflects above-entry rows ----------
anchor1 = "      }).catch(function(){});\n    }catch(e){}\n  }\n  function toolsVer(){"
assert s.count(anchor1) == 1, ('anchor1', s.count(anchor1))

count_js = (
"        var _nr=0,_na=0;\n"
"        rows.forEach(function(r){ var _b=r.querySelector('.egx-st'); var _t=_b?_b.textContent:''; if(_t.indexOf('" + esc(u'\u0633\u0628\u0642\u062a') + "')===0)_na++; else _nr++; });\n"
"        var _sec=document.querySelector('.egx-stsec'), _em=_sec&&_sec.querySelector('em');\n"
"        if(_em){ var _nt='" + esc(u'\u2066') + "'+_nr+'" + esc(u'\u2069') + " " + esc(u'\u0633\u0647\u0645') + "'+(_na?(' " + esc(u'\u00b7') + " " + esc(u'\u2066') + "'+_na+'" + esc(u'\u2069') + " " + esc(u'\u0633\u0628\u0642\u062a') + "'):''); if(_em.textContent!==_nt)_em.textContent=_nt; }\n"
)

new1 = count_js + anchor1
rep(anchor1, new1)

# ---------- 2) one-line entry / current price / diff on the stock page ----------
anchor2 = "  function render(){"
assert s.count(anchor2) == 1, ('anchor2', s.count(anchor2))

entry_fn = (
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
"          card.innerHTML='<div class=\"h\"><b>" + esc(u'\u0627\u0644\u0633\u0639\u0631 \u0648\u0627\u0644\u062f\u062e\u0648\u0644') + "</b><em>'+vv.sym+'</em></div>';\n"
"          card.appendChild(line); host.insertBefore(card, host.firstChild);\n"
"        }\n"
"      }\n"
"      var sym=vv.sym, entry=st.entry;\n"
"      line.textContent='" + esc(u'\u0627\u0644\u062f\u062e\u0648\u0644') + " '+L(entry)+' " + esc(u'\u00b7 \u0627\u0644\u0633\u0639\u0631 \u0627\u0644\u062d\u0627\u0644\u064a') + " '+(cp?'':'" + esc(u'\u2026') + "');\n"
"      fetch('/app/live.json?x='+Date.now(),{cache:'no-store'}).then(function(r){return r.json();}).then(function(j){\n"
"        var el=document.querySelector('.egx-entryline'); if(!el) return;\n"
"        var p=j&&j.prices&&j.prices[sym+'.CA']&&j.prices[sym+'.CA'].p;\n"
"        if(p==null){ el.textContent='" + esc(u'\u0627\u0644\u062f\u062e\u0648\u0644') + " '+L(entry)+' " + esc(u'\u00b7 \u0627\u0644\u0633\u0639\u0631 \u0627\u0644\u062d\u0627\u0644\u064a \u0645\u0634 \u0645\u062a\u0627\u062d') + "'; return; }\n"
"        var d=(p/entry-1)*100; var sign=d>0?'+':'';\n"
"        el.textContent='" + esc(u'\u0627\u0644\u062f\u062e\u0648\u0644') + " '+L(entry)+' " + esc(u'\u00b7 \u0627\u0644\u0633\u0639\u0631 \u0627\u0644\u062d\u0627\u0644\u064a') + " '+L(p)+' " + esc(u'\u00b7 \u0627\u0644\u0641\u0631\u0642') + " '+L(sign+d.toFixed(1)+'%');\n"
"      }).catch(function(){});\n"
"    }catch(e){}\n"
"  }\n"
)
rep(anchor2, entry_fn + anchor2)

# ---------- 3) call it from the debounce ----------
anchor3 = "render();keyNote();staleBanner();toolsVer();markAbove();"
assert s.count(anchor3) == 1, ('anchor3', s.count(anchor3))
rep(anchor3, "render();keyNote();staleBanner();toolsVer();markAbove();entryLine();")

# ---------- 4) version ----------
assert s.count('var gu="4.6.75"') == 1
rep('var gu="4.6.75"', 'var gu="4.6.76"')

io.open(P, 'w', encoding='utf-8').write(s)

vj = json.load(io.open('/downloads/rc2/version.json', encoding='utf-8'))
vj['v'] = '4.6.76'; vj['code'] = 76
io.open('/downloads/rc2/version.json', 'w', encoding='utf-8').write(json.dumps(vj, ensure_ascii=False))
print('ok', len(orig), '->', len(s))
print(io.open('/downloads/rc2/version.json', encoding='utf-8').read())
