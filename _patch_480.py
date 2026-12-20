# -*- coding: utf-8 -*-
"""4.6.80: state by distance to the target, not a flat 1%; a calm closed-market banner.

Anchors in the injected layer are literal Arabic (that script block is UTF-8 text,
not \\uXXXX escapes), so anchors are plain strings and only the code we insert is escaped.
"""
import io, json

P = '/downloads/rc2/index.html'
s = io.open(P, encoding='utf-8').read()

LRI = '\\u2066'
PDI = '\\u2069'

READY = 'جاهز للدخول'
NEAR = 'فوق الدخول قليلًا — لسه صالح'
PAST = 'سبقت — استنى رجوع للسعر'
UNDER = 'تحت الدخول — استنى تأكيد'
SP = 'السعر '
EN = 'الدخول '
CUT = ' · قطع '
OFWAY = ' من طريق الهدف'
STOPPED = 'الأسعار واقفة — آخر تحديث '
CLOSED_TXT = 'السوق مقفول — إغلاق '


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


# ---------------- 1) markAbove: three states by distance to the target ----------------
start = s.index('  function markAbove(){')
end = s.index('  function toolsVer(){', start)

new_mark = (
"  function markAbove(){\n"
"    try{\n"
"      var L=function(x){ return '" + LRI + "'+x+'" + PDI + "'; };\n"
"      var rows=[].slice.call(document.querySelectorAll('.egx-strow.rd'));\n"
"      if(!rows.length) return;\n"
"      fetch('/app/live.json?x='+Date.now(),{cache:'no-store'}).then(function(r){return r.json();}).then(function(j){\n"
"        var pr=(j&&j.prices)||{};\n"
"        rows.forEach(function(row){\n"
"          var sym=(row.querySelector('.t>b')||{}).textContent; if(!sym) return;\n"
"          var st=DATA&&DATA[sym]; if(!st||st.entry==null) return;\n"
"          var lp=pr[sym+'.CA']&&pr[sym+'.CA'].p; if(lp==null) return;\n"
"          var e=Number(st.entry), t1=(st.target==null?null:Number(st.target)), px=Number(lp);\n"
"          var badge=row.querySelector('.egx-st');\n"
"          var line=row.querySelector('.egx-above');\n"
"          var state='ready', p=null;\n"
"          if(px<e){ state='under'; p=(t1!=null&&t1>e)?((px-e)/(t1-e)):null; }\n"
"          else if(t1!=null&&t1>e){ p=(px-e)/(t1-e); state = p<=0.20 ? 'ready' : (p<=0.40 ? 'near' : 'past'); }\n"
"          else if(e>0){ var dp=(px/e-1); state = dp<=0.01 ? 'ready' : (dp<=0.03 ? 'near' : 'past'); }\n"
"          if(state==='ready'){\n"
"            if(badge && badge.textContent!=='" + esc(READY) + "') badge.textContent='" + esc(READY) + "';\n"
"            if(line&&line.parentNode) line.parentNode.removeChild(line);\n"
"            return;\n"
"          }\n"
"          var txt = state==='near' ? '" + esc(NEAR) + "' : (state==='past' ? '" + esc(PAST) + "' : '" + esc(UNDER) + "');\n"
"          if(badge) badge.textContent=txt;\n"
"          if(!line){ line=document.createElement('div'); line.className='egx-above'; row.appendChild(line); }\n"
"          var pct = (p==null) ? null : Math.round(Math.abs(p)*100);\n"
"          line.textContent='" + esc(SP) + "'+L(px)+'" + esc(CUT) + "'+(pct==null?'':L(pct+'%'))+'" + esc(OFWAY) + "'+'" + esc(EN) + "'+L(e);\n"
"        });\n"
"        var _n={ready:0,near:0,past:0,under:0};\n"
"        rows.forEach(function(r){ var _b=r.querySelector('.egx-st'); var _t=_b?_b.textContent:'';\n"
"          if(_t.indexOf('" + esc(PAST[:4]) + "')===0) _n.past++;\n"
"          else if(_t.indexOf('" + esc(UNDER[:4]) + "')===0) _n.under++;\n"
"          else if(_t.indexOf('" + esc(NEAR[:4]) + "')===0) _n.near++;\n"
"          else _n.ready++; });\n"
"        var _sec=document.querySelector('.egx-stsec'), _em=_sec&&_sec.querySelector('em');\n"
"        if(_em){ var _nt=L(_n.ready)+' " + esc('سهم') + "';\n"
"          if(_n.near) _nt+=' · '+L(_n.near)+' " + esc('فوق قليلًا') + "';\n"
"          if(_n.past) _nt+=' · '+L(_n.past)+' " + esc('سبقت') + "';\n"
"          if(_n.under) _nt+=' · '+L(_n.under)+' " + esc('تحت الدخول') + "';\n"
"          if(_em.textContent!==_nt)_em.textContent=_nt; }\n"
"      }).catch(function(){});\n"
"    }catch(e){}\n"
"  }\n"
)
s = s[:start] + new_mark + s[end:]

# ---------------- 2) calm closed-market banner ----------------
old_tail = "      var txt='" + STOPPED + "'+label;\n"
assert s.count(old_tail) == 1, ('banner tail', s.count(old_tail))
new_tail = (
"      var _cl=isClosed();\n"
"      var txt = _cl ? ('" + CLOSED_TXT + "'+label) : ('" + STOPPED + "'+label);\n"
"      if(!el){ el=document.createElement('div'); el.id='egx-stale'; el.className='egx-stale'; document.body.appendChild(el); }\n"
"      var _cls = _cl ? 'egx-stale egx-closed' : 'egx-stale';\n"
"      if(el.className!==_cls) el.className=_cls;\n"
"      if(el.textContent!==txt) el.textContent=txt;\n"
)
s = s.replace(old_tail, new_tail, 1)

old_stale = "      var stale=(!at)||(at<cairoStamp(-35));\n      if(!stale){ if(el&&el.parentNode) el.parentNode.removeChild(el); return; }\n"
assert s.count(old_stale) == 1, ('stale line', s.count(old_stale))
s = s.replace(old_stale,
              "      var stale=(!at)||(at<cairoStamp(-35))||isClosed();\n"
              "      if(!stale){ if(el&&el.parentNode) el.parentNode.removeChild(el); return; }\n", 1)

old_label = "      var label='';\n"
assert s.count(old_label) == 1, ('label', s.count(old_label))
s = s.replace(old_label,
              "      var label='';\n"
              "      if(isClosed()){ var _cd=cairoStamp(0).slice(0,10).split('-'); label=Number(_cd[2])+' '+MONTHS[Number(_cd[1])-1]; }\n", 1)

# the feed-date label must not overwrite the closed session's date
old_feedlabel = "      if(at.length>=10){ var pp=at.slice(0,10).split('-');"
assert s.count(old_feedlabel) == 1, ('feed label', s.count(old_feedlabel))
s = s.replace(old_feedlabel, "      if(!isClosed() && at.length>=10){ var pp=at.slice(0,10).split('-');", 1)

# ---------------- 3) isClosed() + MONTHS ----------------
anchor = "  function staleBanner(){"
assert s.count(anchor) == 1
helper = (
"  var MONTHS=['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];\n"
"  function isClosed(){\n"
"    try{\n"
"      var d=new Date(new Date().toLocaleString('en-US',{timeZone:'Africa/Cairo'}));\n"
"      var wd=d.getDay(); var hm=d.getHours()*100+d.getMinutes();\n"
"      if(wd===5||wd===6) return true;\n"
"      return (hm<1000)||(hm>=1530);\n"
"    }catch(e){ return false; }\n"
"  }\n"
)
s = s[:s.index(anchor)] + helper + s[s.index(anchor):]

# ---------------- 4) calm banner style ----------------
a1 = "      '.egx-scenlbl{font-size:12.5px;font-weight:800;color:#cbbcf2;margin:0 0 6px;letter-spacing:.2px}',\n"
assert s.count(a1) == 1
s = s.replace(a1, a1 + "      '.egx-stale.egx-closed{background:rgba(255,255,255,.05)!important;border-color:rgba(255,255,255,.14)!important;color:#cbbcf2!important;box-shadow:none!important}',\n", 1)

# ---------------- 5) version ----------------
assert s.count('var gu="4.6.79"') == 1
s = s.replace('var gu="4.6.79"', 'var gu="4.6.80"')

io.open(P, 'w', encoding='utf-8').write(s)
vj = json.load(io.open('/downloads/rc2/version.json', encoding='utf-8'))
vj['v'] = '4.6.80'; vj['code'] = 80
io.open('/downloads/rc2/version.json', 'w', encoding='utf-8').write(json.dumps(vj, ensure_ascii=False))
print('ok')
