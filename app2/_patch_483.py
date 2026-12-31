# -*- coding: utf-8 -*-
"""4.7.167: أي سهم ليه سعر لازم يظهر في صفحة السهم بالهيرو (الرمز + الاسم + السعر + التغيير + تاريخ الجلسة)،
حتى لو مفيش شموع محفوظة. الترتيب: هيرو → حالة الشارت → صفقتك في السهم."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

block = """
/* 4.7.167 (23 ديسمبر 12:17 ص): السهم اللي مالهوش شموع (٣٦ سهم) كان بيدخل صفحة من غير هيرو —
   لا رمز ولا اسم ولا سعر. دلوقتي الهيرو بيتبني من أسعار اللقطة لأي سهم ليه سعر،
   والترتيب: هيرو → حالة الشارت → صفقتك في السهم. */
(function(){
  var snap=null, busy=false;
  function sym(){ try{ var v=JSON.parse(sessionStorage.getItem('egx_view_v1')||'null'); return (v&&v.tab==='chart'&&v.sym)?String(v.sym):null; }catch(e){ return null; } }
  function fmt(n){ var x=Number(n); return isFinite(x)?x.toLocaleString('en-US',{maximumFractionDigits:3}):''; }
  function adate(d){ try{ var t=new Date(d+'T00:00:00'); return t.toLocaleDateString('ar-EG',{day:'numeric',month:'long'}); }catch(e){ return d; } }
  function kill(){ var e=document.getElementById('egx-hero2'); if(e&&e.parentNode) e.parentNode.removeChild(e); }
  function tick(){
    try{
      var s=sym(); if(!s){ kill(); return; }
      var pane=document.querySelector('.egx-pane'); if(!pane) return;
      if(pane.querySelector('.egx-hero')){ kill(); return; }
      var ex=document.getElementById('egx-hero2');
      if(ex && ex.getAttribute('data-sym')===s && pane.contains(ex)) return;
      kill();
      if(!snap){
        if(!busy){ busy=true;
          fetch('snap.json?x='+Date.now(),{cache:'force-cache'}).then(function(r){return r.json();})
            .then(function(j){ snap=j; }).catch(function(){}).then(function(){ busy=false; });
        }
        return;
      }
      var p=(snap.EGX_SNAPSHOT_PRICES||{})[s];
      if(!p||typeof p.closePrice!=='number'||!(p.closePrice>0)) return;
      var prev=(typeof p.prevClose==='number'&&p.prevClose>0)?p.prevClose:null;
      var chg=prev!=null?(p.closePrice-prev):null;
      var pct=prev!=null?((p.closePrice/prev-1)*100):null;
      var up=(chg==null)?true:(chg>=0);
      var d=p.lastTradeDate?String(p.lastTradeDate).slice(0,10):'';
      var el=document.createElement('div');
      el.id='egx-hero2'; el.className='egx-hero'; el.setAttribute('data-sym',s);
      el.innerHTML='<div class="egx-hero-top"><b class="egx-hero-sym" dir="ltr">'+s+'</b>'
        +'<div class="egx-hero-names"><strong>'+(p.nameA||'')+'</strong></div></div>'
        +'<div class="egx-hero-price" dir="ltr"><b>'+fmt(p.closePrice)+'</b>'
        +'<span class="egx-change '+(up?'up':'dn')+'">'+(chg==null?'':((chg>=0?'+':'')+chg.toFixed(3)+' ('+(pct>=0?'+':'')+pct.toFixed(2)+'%)'))+'</span></div>'
        +'<div class="egx-delay">أسعار متأخرة ١٥ دقيقة</div>'
        +'<div class="egx-hero-date">'+(d?('إغلاق '+adate(d)):'')+'</div>';
      var anchor=pane.querySelector('form.egx-search');
      var sk=pane.querySelector('.egx-skel');
      if(anchor&&anchor.parentNode===pane) pane.insertBefore(el,anchor.nextSibling);
      else if(sk&&sk.parentNode===pane) pane.insertBefore(el,sk);
      else pane.insertBefore(el,pane.firstChild);
    }catch(e){}
  }
  setInterval(tick,700);
})();
"""
assert s.count("4.7.167") == 0
s = s.rstrip('\n') + '\n' + block
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.166') == 1 and h.count("window.EGX_VER='4.7.166'") == 1
h = h.replace('app.js?v=4.7.166', 'app.js?v=4.7.167').replace("window.EGX_VER='4.7.166'", "window.EGX_VER='4.7.167'")
io.open('index.html', 'w', encoding='utf-8').write(h)

v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.167'; v['code'] = 267
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
