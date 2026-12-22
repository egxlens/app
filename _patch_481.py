# -*- coding: utf-8 -*-
"""4.7.165 (أحمد، 23 ديسمبر 12:10 ص):
1) بلوك «خطة القناص» يتشال من صفحة السهم خالص (مش مخفي — متمسوح من الـDOM).
2) بلوك الشارت لسهم مالهوش ملف شموع (زي UEGC) يبقى حالة واضحة على طول، مش «بنجوز» للأبد.
"""
import io, json, re, hashlib, os
os.chdir('/downloads/rc2')

s = io.open('app.js', encoding='utf-8').read()

# ---------- 1) chartPlan(): remove the block from the DOM, never render it ----------
old_head = ("  function chartPlan(){\n"
            "    var vv=null; try{ vv=JSON.parse(sessionStorage.getItem('egx_view_v1')||'null'); }catch(e){}\n")
assert s.count(old_head) == 1, s.count(old_head)
new_head = ("  function chartPlan(){\n"
            "    /* 4.7.165: بلوك «خطة القناص» اتشال من صفحة السهم — نفس الأرقام موجودة في اختيار المدى تحت السعر */\n"
            "    var _kill=document.getElementById('egx-chartplan'); if(_kill&&_kill.parentNode) _kill.parentNode.removeChild(_kill);\n"
            "    return;\n"
            "    var vv=null; try{ vv=JSON.parse(sessionStorage.getItem('egx_view_v1')||'null'); }catch(e){}\n")
s = s.replace(old_head, new_head, 1)

# ---------- 2) chart skeleton: ask for the candle file, show the real state fast ----------
i = s.find('/* شارت السهم (أحمد، 22 ديسمبر 9:01 م)')
assert i > 0
j = s.find('  setInterval(tick, 800);\n})();\n', i)
assert j > 0
j_end = j + len('  setInterval(tick, 800);\n})();\n')
old_block = s[i:j_end]

new_block = """/* 4.7.165 (أحمد، 23 ديسمبر 12:10 ص): سهم زي UEGC مالهوش ملف شموع، وبلوك الشارت كان بيقف
   على «بنجوز شارت السهم…» للأبد. بقى بيسأل عن ملف الشموع على طول: لو مش موجود الحالة بتظهر
   في أقل من ثانية، ولو الملف موجود والشارت بيتأخر بنقول كده — مفيش «بنجوز» بلا نهاية. */
(function(){
  var probe={}, since=0, msg='';
  function sym(){
    try{ var v=JSON.parse(sessionStorage.getItem('egx_view_v1')||'null');
      return (v&&v.tab==='chart'&&v.sym)?String(v.sym):null; }catch(e){ return null; }
  }
  function drawn(){
    try{ return !!document.querySelector('.egx-chart svg, .egx-chart canvas'); }catch(e){ return false; }
  }
  function say(sk,t){
    if(msg===t) return;
    msg=t;
    sk.innerHTML='<span>'+t+'</span>';
    sk.style.opacity='1';
  }
  function tick(){
    try{
      var sk=document.querySelector('.egx-skel');
      if(!sk){ since=0; msg=''; return; }
      if(drawn()){ since=0; return; }
      var s=sym();
      if(!since) since=Date.now();
      if(!s) return;
      if(probe[s]===undefined){
        probe[s]='?';
        fetch('hist/'+s+'.json',{cache:'force-cache'}).then(function(r){ probe[s]=!!r.ok; }).catch(function(){ probe[s]=true; });
        return;
      }
      if(probe[s]===false){
        say(sk,'مفيش شموع محفوظة للسهم ده — المستويات والخطة تحت متاحة عادي.');
        return;
      }
      if(probe[s]==='?') return;
      if(Date.now()-since>8000) say(sk,'الشارت بيتأخر في التحميل — المستويات والخطة تحت متاحة عادي.');
    }catch(e){}
  }
  setInterval(tick, 500);
})();
"""
s = s.replace(old_block, new_block, 1)

io.open('app.js', 'w', encoding='utf-8').write(s)

# ---------- 3) version bump ----------
h = io.open('index.html', encoding='utf-8').read()
assert h.count("app.js?v=4.7.164") == 1
h = h.replace("app.js?v=4.7.164", "app.js?v=4.7.165")
assert h.count("window.EGX_VER='4.7.162'") == 1
h = h.replace("window.EGX_VER='4.7.162'", "window.EGX_VER='4.7.165'")
io.open('index.html', 'w', encoding='utf-8').write(h)

v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.165'; v['code'] = 265
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))

print('app.js bytes', len(s), 'sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
print('version', v)
