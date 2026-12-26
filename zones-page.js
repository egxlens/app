/* 4.7.276 — «ديب مصر · نطاقات سعرية»: كارت في أول «السوق» يفتح صفحة نطاقات كل سهم
   (الحد السفلي والحد العلوي من zones-hist.json). إضافة بس: الشريط زي ما هو، ومفيش تاب سابع. */
(function(){
  'use strict';
  if(window.__egxZonesPage) return; window.__egxZonesPage=1;
  var Z=null, LOADING=false;
  var st=document.createElement('style'); st.id='egxzn-css';
  st.textContent='.egxzn-card{margin:2px 0 12px;width:100%;display:flex;align-items:center;gap:11px;text-align:right;font-family:inherit;'+
    'background:linear-gradient(135deg,rgba(138,107,255,.22),rgba(61,220,132,.14));border:1px solid rgba(185,162,255,.45);'+
    'border-radius:16px;padding:13px 14px;color:inherit;cursor:pointer}'+
    '.egxzn-card b{display:block;font-size:15px;font-weight:900}'+
    '.egxzn-card small{display:block;font-size:11.5px;opacity:.8;margin-top:3px}'+
    '.egxzn-card .ic{width:34px;height:34px;flex:0 0 34px;border-radius:11px;display:grid;place-items:center;background:rgba(255,255,255,.10);font-size:17px}'+
    '.egxzn-pg{position:fixed;top:62px;left:0;right:0;bottom:0;z-index:99999;background:#0b1322;display:none;flex-direction:column;direction:rtl}'+
    '.egxzn-pg.on{display:flex}'+
    '.egxzn-h{display:flex;align-items:center;gap:10px;padding:14px 14px 10px;border-bottom:1px solid rgba(255,255,255,.10);background:#0b1322;position:relative;z-index:3}'+
    '.egxzn-h b{font-size:15px;font-weight:900}.egxzn-h small{font-size:11px;opacity:.72}'+
    '.egxzn-b{flex:1;overflow:auto;padding:10px 12px 26px}'+
    '.egxzn-row{display:flex;align-items:baseline;gap:9px;padding:9px 4px;border-bottom:1px solid rgba(255,255,255,.07);font-size:12.5px}'+
    '.egxzn-row .s{font-weight:900;min-width:52px}.egxzn-row .n{flex:1;opacity:.82;font-size:11.5px}'+
    '.egxzn-row .z{font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate;font-weight:800;color:#ffd84a;white-space:nowrap}'+
    '.egxzn-x{background:none;border:1px solid rgba(255,255,255,.2);color:inherit;border-radius:999px;padding:6px 12px;font-family:inherit;font-size:12.5px;cursor:pointer}';
  document.head.appendChild(st);
  function num(v){ var n=Number(v); if(!isFinite(n)) return '—'; return (Math.round(n*100)/100).toString().replace('.',','); }
  function load(cb){
    if(Z){ cb(); return; }
    if(LOADING) return; LOADING=true;
    fetch('zones-hist.json?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.json();}).then(function(j){
      var map=[];
      (j.stocks||[]).forEach(function(s){
        var ss=s.sessions||[]; if(!ss.length) return;
        var z=ss[ss.length-1].zone; if(!z||z.from==null||z.to==null) return;
        map.push({sym:s.symbol,name:s.name_ar||'',lo:z.from,hi:z.to});
      });
      map.sort(function(a,b){return a.sym<b.sym?-1:1;});
      Z={session:j.session,rows:map}; LOADING=false; cb();
    }).catch(function(){ LOADING=false; });
  }
  function open(){
    load(function(){
      var pg=document.getElementById('egxzn-pg');
      if(!pg){
        pg=document.createElement('div'); pg.id='egxzn-pg'; pg.className='egxzn-pg';
        pg.innerHTML='<div class="egxzn-h"><button class="egxzn-x" type="button">→</button><div><b>ديب مصر · نطاقات سعرية</b>'+
          '<small>الحد السفلي والحد العلوي لكل سهم</small></div></div><div class="egxzn-b" id="egxzn-b"></div>';
        document.body.appendChild(pg);
        pg.querySelector('.egxzn-x').addEventListener('click',function(){ pg.classList.remove('on'); });
      }
      var body=pg.querySelector('#egxzn-b');
      body.innerHTML=(Z.rows||[]).map(function(r){
        return '<div class="egxzn-row"><span class="s">'+r.sym+'</span><span class="n">'+r.name+'</span>'+
               '<span class="z">'+num(r.lo)+' – '+num(r.hi)+'</span></div>';
      }).join('');
      pg.classList.add('on');
    });
  }
  function card(){
    try{
      var mk=document.querySelector('.egxd-mk'); if(!mk) return;
      if(document.getElementById('egxzn-card')) return;
      var b=document.createElement('button'); b.type='button'; b.id='egxzn-card'; b.className='egxzn-card';
      b.innerHTML='<span class="ic">▤</span><span><b>ديب مصر · نطاقات سعرية</b><small>الحد السفلي والعلوي لكل سهم في السوق</small></span>';
      b.addEventListener('click',open);
      var grid=mk.querySelector('.grid');
      if(grid&&grid.parentNode) grid.parentNode.insertBefore(b,grid); else mk.insertBefore(b,mk.firstChild);
    }catch(e){}
  }
  function boot(){ card(); setInterval(card,1500); }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',boot); else boot();
})();
