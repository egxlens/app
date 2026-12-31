# -*- coding: utf-8 -*-
"""4.7.169: الحقيقة عن الشموع. أغلب الأسهم اللي مالهاش ملف hist عندها شموع في bars.json
والشارت بيرسم بعد ما الملف الكبير يوصل — فمينفعش نقول «مفيش شموع» وهي موجودة.
بقى: قايمة صغيرة nocandles.json للأسهم اللي فعلاً مالهاش ولا شمعة، وغير كده رسالة تحميل صادقة."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

start = s.find("/* 4.7.165 (أحمد، 23 ديسمبر 12:10 ص): سهم زي UEGC")
assert start > 0
end_marker = "  setInterval(tick, 500);\n})();\n"
end = s.find(end_marker, start)
assert end > 0
end += len(end_marker)

new = """/* 4.7.169: الشارت مش ناقص عند الأسهم اللي مالهاش ملف hist — شموعها في bars.json وبتظهر
   بعد ما الملف الكبير يوصل. فالرسالة بقت صادقة: تحميل بطيء، إلا لسهم فعلاً مالهوش ولا شمعة
   (قايمة nocandles.json). */
(function(){
  var list=null, busy=false, since=0, msg='';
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
    sk.style.height='auto';
    sk.style.minHeight='0';
    sk.style.padding='20px 14px';
    sk.style.background='rgba(255,255,255,.045)';
    sk.style.animation='none';
  }
  function tick(){
    try{
      var sk=document.querySelector('.egx-skel');
      if(!sk){ since=0; msg=''; return; }
      if(drawn()){ since=0; return; }
      var s=sym();
      if(!since) since=Date.now();
      if(list===null){
        if(!busy){ busy=true;
          fetch('nocandles.json',{cache:'force-cache'}).then(function(r){return r.json();})
            .then(function(j){ list=(j&&j.symbols)||[]; }).catch(function(){ list=[]; })
            .then(function(){ busy=false; });
        }
        return;
      }
      if(s && list.indexOf(s)>=0){
        say(sk,'مفيش شموع محفوظة للسهم ده — الشارت مش متاح.');
        return;
      }
      if(Date.now()-since>8000) say(sk,'الشارت لسه بيحمّل — الملف تقيل على النت. استنى شوية أو حدّث الصفحة.');
    }catch(e){}
  }
  setInterval(tick, 500);
})();
"""
s = s[:start] + new + s[end:]
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.168') == 1 and h.count("window.EGX_VER='4.7.168'") == 1
h = h.replace('app.js?v=4.7.168', 'app.js?v=4.7.169').replace("window.EGX_VER='4.7.168'", "window.EGX_VER='4.7.169'")
io.open('index.html', 'w', encoding='utf-8').write(h)
v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.169'; v['code'] = 269
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
