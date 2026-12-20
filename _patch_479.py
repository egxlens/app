# -*- coding: utf-8 -*-
"""4.6.79: name the three boxes under the hero «سيناريو الشارت».

Parent ask (20 Dec): the entry/target/stop boxes on the stock page are the chart
scenario, not the sniper plan, and nobody could tell. Label them, keep «خطة القناص»
as the only block called a plan, and show the label alone on stocks that are not in
the sniper list.
"""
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


# ---- 1) the caption's style ----
a1 = "      '.egx-delay{display:none!important}',\n"
assert s.count(a1) == 1
s = s.replace(a1, a1 + "      '.egx-scenlbl{font-size:12.5px;font-weight:800;color:#cbbcf2;margin:0 0 6px;letter-spacing:.2px}',\n", 1)

# ---- 2) chartLabel(): one caption above the entry/target/stop row ----
anchor = "  function heroLive(){"
assert s.count(anchor) == 1

lbl = (
"  function chartLabel(){\n"
"    try{\n"
"      var vv=null; try{ vv=JSON.parse(sessionStorage.getItem('egx_view_v1')||'null'); }catch(e){}\n"
"      var box=document.querySelector('.egx-simple');\n"
"      var ex=document.getElementById('egx-scenlbl');\n"
"      if(!box||!vv||vv.tab!=='chart'){ if(ex&&ex.parentNode) ex.parentNode.removeChild(ex); return; }\n"
"      if(box.firstElementChild&&box.firstElementChild.id==='egx-scenlbl') return;\n"
"      if(!ex){ ex=document.createElement('div'); ex.id='egx-scenlbl'; ex.className='egx-scenlbl'; }\n"
"      ex.textContent='" + esc(u'\u0633\u064a\u0646\u0627\u0631\u064a\u0648 \u0627\u0644\u0634\u0627\u0631\u062a') + "';\n"
"      box.insertBefore(ex, box.firstChild);\n"
"    }catch(e){}\n"
"  }\n"
)
s = s[:s.index(anchor)] + lbl + s[s.index(anchor):]

# ---- 3) keep it applied ----
a3 = "render();keyNote();staleBanner();toolsVer();markAbove();entryLine();heroLive();"
assert s.count(a3) == 1
s = s.replace(a3, "render();keyNote();staleBanner();toolsVer();markAbove();entryLine();heroLive();chartLabel();", 1)

a4 = "new MutationObserver(function(){ var n=Date.now(); if(n-_hT<800) return; _hT=n; heroLive(); })"
assert s.count(a4) == 1
s = s.replace(a4, "new MutationObserver(function(){ var n=Date.now(); if(n-_hT<800) return; _hT=n; heroLive(); chartLabel(); })", 1)

# ---- 4) version ----
assert s.count('var gu="4.6.78"') == 1
s = s.replace('var gu="4.6.78"', 'var gu="4.6.79"')

io.open(P, 'w', encoding='utf-8').write(s)
vj = json.load(io.open('/downloads/rc2/version.json', encoding='utf-8'))
vj['v'] = '4.6.79'; vj['code'] = 79
io.open('/downloads/rc2/version.json', 'w', encoding='utf-8').write(json.dumps(vj, ensure_ascii=False))
print('ok')
