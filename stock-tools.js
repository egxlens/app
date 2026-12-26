/* 4.7.264 — إضافات صفحة السهم: خانة البحث، ومحدد طبقات الشارت، ورجوع «الشروط» للشريط.
   كل حاجة هنا زيادة برة الكود القديم: مفيش دالة أو شاشة موجودة اتعدلت، والطبقات
   بتتخفي وتظهر بكلاس على الـsvg نفسه، فيبوناتشي بس هي اللي بترسم (بمقياس الشارت نفسه). */
(function(){
  'use strict';
  if(window.__egxStockTools) return; window.__egxStockTools=1;
  var NS='http://www.w3.org/2000/svg';

  /* ---------- 1. الستايل ---------- */
  var CSS=[
    /* خانة البحث اللي في الكود كانت مخفية على صفحة السهم */
    'html.egxd-chart .egx-search{display:flex !important;margin:2px 0 10px !important}',
    /* صف المحدد تحت الشارت */
    '.egxst-row{display:flex;flex-wrap:wrap;gap:7px;align-items:center;margin:8px 0 2px;direction:rtl}',
    '.egxst-row .egxst-h{font-size:11.5px;opacity:.65;margin-inline-end:2px}',
    '.egxst-chip{font-family:inherit;font-size:12.5px;font-weight:700;line-height:1;border-radius:999px;padding:8px 12px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.05);color:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}',
    '.egxst-chip.on{background:rgba(255,214,10,.15);border-color:rgba(255,214,10,.55);color:#ffd60a}',
    '.egxst-chip:active{transform:scale(.97)}',
    /* إخفاء الطبقات */
    '.egxst-nosr .egx-lvl-sup,.egxst-nosr .egx-lvl-res,.egxst-nosr .egx-zone-sup,.egxst-nosr .egx-zone-res{display:none}',
    '.egxst-noma .egx-ma20,.egxst-noma .egx-ma50,.egxst-noma .egx-ma20-lbl,.egxst-noma .egx-ma50-lbl{display:none}',
    '.egxst-noplan .egx-stop,.egxst-noplan .egx-target,.egxst-noplan .egx-mark-entry,.egxst-noplan .egx-mark-stop,.egxst-noplan .egx-mark-target{display:none}',
    '.egxst-nofib .egxst-fib{display:none}',
    /* رسم فيبوناتشي */
    '.egxst-fib line{stroke:#8a6bff;stroke-width:1;stroke-dasharray:3 3;opacity:.9}',
    '.egxst-fib g.key line{stroke:#b9a2ff;stroke-width:1.4;stroke-dasharray:none}',
    '.egxst-fib text{fill:#b9a2ff;font-size:9px;font-weight:700}'
  ].join('');
  function addCss(){ if(document.getElementById('egxst-css')) return;
    var s=document.createElement('style'); s.id='egxst-css'; s.textContent=CSS; document.head.appendChild(s); }

  /* ---------- 2. الحالة ---------- */
  var LAYERS={sr:true,fib:false,ma:true,plan:true};
  try{ var saved=JSON.parse(localStorage.getItem('egxst_layers_v1')||'null');
    if(saved) for(var k in LAYERS) if(typeof saved[k]==='boolean') LAYERS[k]=saved[k]; }catch(e){}
  function saveLayers(){ try{ localStorage.setItem('egxst_layers_v1',JSON.stringify(LAYERS)); }catch(e){} }
  function view(){ try{ return JSON.parse(sessionStorage.getItem('egx_view_v1')||'{}')||{}; }catch(e){ return {}; } }
  function sym(){ var v=view(); return (v&&v.tab==='chart'&&v.sym)?String(v.sym):null; }
  function svgEl(){ return document.querySelector('.egx-chart svg'); }

  /* ---------- 3. طبقات: إظهار/إخفاء ---------- */
  function applyLayers(){
    var svg=svgEl(); if(!svg) return;
    svg.classList.toggle('egxst-nosr',!LAYERS.sr);
    svg.classList.toggle('egxst-noma',!LAYERS.ma);
    svg.classList.toggle('egxst-noplan',!LAYERS.plan);
    svg.classList.toggle('egxst-nofib',!LAYERS.fib);
  }

  /* ---------- 4. مقياس السعر من شموع الشارت نفسه ---------- */
  var SCALE=null, SCALE_SYM=null, LASTSERIES=null;
  function candleYs(){
    var svg=svgEl(); if(!svg) return null;
    var gs=[].slice.call(svg.querySelectorAll('g.egx-up, g.egx-down'));
    if(gs.length<10) return null;
    var out=[];
    for(var i=0;i<gs.length;i++){ var l=gs[i].querySelector('line');
      if(!l) return null;
      var a=Number(l.getAttribute('y1')), b=Number(l.getAttribute('y2'));
      if(!isFinite(a)||!isFinite(b)) return null;
      out.push([a,b]); }
    return out;
  }
  function seriesFor(s){
    return fetch('hist/'+encodeURIComponent(s)+'.json?t='+Date.now(),{cache:'no-store'})
      .then(function(r){ return r.json(); })
      .then(function(d){
        var arr=null;
        if(d&&d.bars) arr=d.bars.map(function(r){ return {h:Number(r[2]),l:Number(r[3]),c:Number(r[4])}; });
        else if(d&&d.sessions) arr=d.sessions.map(function(x){ return {h:Number(x.high),l:Number(x.low),c:Number(x.close)}; });
        if(!arr||arr.length<10) return null;
        return arr.slice(-90);
      })
      .catch(function(){ return null; });
  }
  function fitScale(){
    var ys=candleYs(); var s=sym();
    if(!ys||!s) return;
    seriesFor(s).then(function(series){
      if(!series) return;
      var n=Math.min(series.length,ys.length), off=series.length-n;
      var N=0,SY=0,SP=0,SYY=0,SYP=0;
      for(var i=0;i<n;i++){
        var p=series[off+i], y=ys[i];
        if(!p||!isFinite(p.h)||!isFinite(p.l)||!y) continue;
        N+=2; SY+=y[0]+y[1]; SP+=p.h+p.l; SYY+=y[0]*y[0]+y[1]*y[1]; SYP+=y[0]*p.h+y[1]*p.l;
      }
      var den=N*SYY-SY*SY; if(!den) return;
      var B=(N*SYP-SY*SP)/den, A=(SP-B*SY)/N;
      if(!isFinite(A)||!isFinite(B)||B===0) return;
      var maxr=0;
      for(var j=0;j<n;j++){ var p2=series[off+j], y2=ys[j];
        if(!p2||!y2) continue;
        maxr=Math.max(maxr,Math.abs(A+B*y2[0]-p2.h),Math.abs(A+B*y2[1]-p2.l)); }
      if(maxr>2.5) return;          /* الشارت والبيانات مش متطابقين — منرسمش رقم غلط */
      SCALE={A:A,B:B}; SCALE_SYM=s; LASTSERIES=series;
      drawFib();
    });
  }
  function yOf(price){ if(!SCALE||!SCALE.B) return null; var y=(price-SCALE.A)/SCALE.B; return isFinite(y)?y:null; }

  /* ---------- 5. رسم فيبوناتشي على الشارت ---------- */
  var FR=[0,.236,.382,.5,.618,.786,1];
  function drawFib(){
    var svg=svgEl(); if(!svg) return;
    var old=svg.querySelector('g.egxst-fib'); if(old) old.parentNode.removeChild(old);
    if(!LAYERS.fib||!SCALE||!LASTSERIES||SCALE_SYM!==sym()) return;
    var hi=-Infinity, lo=Infinity;
    for(var i=0;i<LASTSERIES.length;i++){ var p=LASTSERIES[i];
      if(p.h>hi) hi=p.h; if(p.l<lo) lo=p.l; }
    if(!(hi>lo)) return;
    var g=document.createElementNS(NS,'g'); g.setAttribute('class','egxst-fib');
    var grid=svg.querySelector('line.egx-grid');
    var x1=grid?Number(grid.getAttribute('x1')):4, x2=grid?Number(grid.getAttribute('x2')):312;
    var top=10, bot=214;
    for(var f=0;f<FR.length;f++){
      var price=hi-(hi-lo)*FR[f], y=yOf(price);
      if(y==null||y<top||y>bot) continue;
      var key=(FR[f]===0.382||FR[f]===0.618);
      var gg=document.createElementNS(NS,'g'); if(key) gg.setAttribute('class','key');
      var ln=document.createElementNS(NS,'line');
      ln.setAttribute('x1',x1); ln.setAttribute('x2',x2);
      ln.setAttribute('y1',y); ln.setAttribute('y2',y);
      gg.appendChild(ln);
      var tx=document.createElementNS(NS,'text');
      tx.setAttribute('x',x2-2); tx.setAttribute('y',y-2);
      tx.setAttribute('text-anchor','end');
      tx.textContent=(FR[f]===0?'قمة':FR[f]===1?'قاع':(FR[f]*100).toFixed(1).replace(/\.0$/,'')+'%');
      gg.appendChild(tx);
      g.appendChild(gg);
    }
    svg.appendChild(g);
  }

  /* ---------- 6. صف المحدد تحت الشارت ---------- */
  var DEFS=[['sr','دعوم ومقاومات'],['fib','فيبوناتشي'],['ma','متوسطات'],['plan','مستويات الخطة']];
  function syncRow(){
    var row=document.querySelector('.egxst-row'); if(!row) return;
    var bs=row.querySelectorAll('.egxst-chip');
    for(var i=0;i<bs.length;i++){ var k=bs[i].getAttribute('data-k');
      if(!k) continue;
      if(LAYERS[k]) bs[i].classList.add('on'); else bs[i].classList.remove('on');
      bs[i].setAttribute('aria-pressed',LAYERS[k]?'true':'false'); }
  }
  function buildRow(){
    var pane=document.querySelector('.egx-pane'); if(!pane) return;
    var chart=pane.querySelector('.egx-chart'); if(!chart) return;
    if(pane.querySelector('.egxst-row')) return;
    var row=document.createElement('div'); row.className='egxst-row';
    var h=document.createElement('span'); h.className='egxst-h'; h.textContent='طبقات الشارت'; row.appendChild(h);
    DEFS.forEach(function(d){
      var b=document.createElement('button'); b.type='button';
      b.className='egxst-chip'+(LAYERS[d[0]]?' on':''); b.setAttribute('data-k',d[0]);
      b.setAttribute('aria-pressed',LAYERS[d[0]]?'true':'false'); b.textContent=d[1];
      b.addEventListener('click',function(){
        LAYERS[d[0]]=!LAYERS[d[0]]; saveLayers(); syncRow(); applyLayers();
        if(d[0]==='fib'){
          if(LAYERS.fib){ if(SCALE&&SCALE_SYM===sym()) drawFib(); else fitScale(); }
          else drawFib();
        }
      });
      row.appendChild(b);
    });
    if(chart.parentNode) chart.parentNode.insertBefore(row,chart.nextSibling);
  }

  /* ---------- 7. «الشروط» ترجع للشريط ---------- */
  function addConds(){
    var nav=document.querySelector('.egx-tabs'); if(!nav) return;
    if(nav.querySelector('[data-egxst-conds]')) return;
    var b=document.createElement('button'); b.type='button'; b.setAttribute('data-egxst-conds','1');
    b.innerHTML='<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0-6 6c0 4-1.5 5-2 6h16c-.5-1-2-2-2-6a6 6 0 0 0-6-6z"></path><path d="M10 19a2 2 0 0 0 4 0"></path></svg><span>الشروط</span>';
    b.addEventListener('click',function(){
      try{ sessionStorage.setItem('egx_view_v1',JSON.stringify({tab:'conds',sym:null,menu:false})); }catch(e){}
      try{ location.href=location.pathname+'?t='+Date.now(); }catch(e){}
    });
    nav.appendChild(b);
  }

  /* ---------- 8. تشغيل ومتابعة ---------- */
  function tick(){
    addCss();
    applyLayers();
    buildRow();
    addConds();
    var svg=svgEl();
    if(svg && LAYERS.fib){
      if(!svg.querySelector('g.egxst-fib')){ if(SCALE&&SCALE_SYM===sym()) drawFib(); else fitScale(); }
    }
    if(svg && SCALE && SCALE_SYM!==sym()){ SCALE=null; LASTSERIES=null; }
  }
  function boot(){
    tick();
    setInterval(tick,1200);
    if(window.MutationObserver){
      try{ new MutationObserver(function(){ if(!document.querySelector('.egxst-row')) buildRow(); if(!document.querySelector('[data-egxst-conds]')) addConds(); }).observe(document.body,{childList:true,subtree:true}); }catch(e){}
    }
    var s=sym(); if(s&&LAYERS.fib) setTimeout(fitScale,600);
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',boot);
  else boot();
  window.__egxStockToolsTick=tick;
})();
