/* 4.7.271 — أرقام أسهم الاستثمار جوّه صفحة «محفظة استثمارية»:
   استنى عند (نطاق التجميع) · الهدف القريب · الهدف البعيد · إبطال الفكرة. من غير سعر حالي.
   إضافة بس: البلوك بيتحط تحت كارت السهم، ومفيش أي عنصر موجود بيتغير. */
(function(){
  'use strict';
  if(window.__egxInvestNumbers) return; window.__egxInvestNumbers=1;
  var st=document.createElement('style'); st.id='egxin-css';
  st.textContent='.egxin{margin-top:9px;padding:9px 11px;border-radius:12px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.10);'+
    'display:flex;flex-wrap:wrap;gap:6px 14px;font-size:12px;line-height:1.5;direction:rtl}'+
    '.egxin span{display:inline-flex;align-items:baseline;gap:5px;white-space:nowrap}'+
    '.egxin span>i{font-style:normal;opacity:.72}'+
    '.egxin b{font-weight:800;color:#ffd84a;font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate}'+
    '.egxin .inv b{color:#ff6b6b}';
  document.head.appendChild(st);
  function num(v){
    if(v==null) return null;
    var n=Number(v); if(!isFinite(n)) return null;
    var s=(Math.round(n*100)/100).toString();
    return s.replace('.',',');
  }
  function zoneOf(row){
    if(row.zone_lo!=null&&row.zone_hi!=null) return [Number(row.zone_lo),Number(row.zone_hi)];
    var z=String(row.zone_txt||'').replace(/,/g,'.');
    var m=z.match(/([0-9.]+)\s*[–-]\s*([0-9.]+)/);
    if(m) return [Number(m[1]),Number(m[2])];
    return null;
  }
  function build(sym,row){
    var z=zoneOf(row);
    var tn=row.t_near, tf=row.t_far!=null?row.t_far:row.target;
    var inval=row.invalid_under!=null?Number(row.invalid_under):null;
    if(inval==null){                       /* مفيش إبطال في القايمة: ناخد وقف الخطة نفسه من التطبيق */
      try{ var P0=window.__egxPlan?window.__egxPlan(sym):null;
        if(P0&&P0.stop!=null&&isFinite(Number(P0.stop))) inval=Number(P0.stop); }catch(e){}
    }
    var parts=[];
    if(z) parts.push('<span><i>استنى عند</i><b>'+num(z[0])+' – '+num(z[1])+'</b></span>');
    else if(row.sym==='BONY'){
      var P=null; try{ P=window.__egxPlan?window.__egxPlan('BONY'):null; }catch(e){}
      if(P&&P.zoneLo!=null&&P.zoneHi!=null) parts.push('<span><i>منطقة دخول</i><b>'+num(P.zoneLo)+' – '+num(P.zoneHi)+'</b></span>');
    }
    if(tn!=null) parts.push('<span><i>هدف قريب</i><b>'+num(tn)+'</b></span>');
    if(tf!=null) parts.push('<span><i>هدف بعيد</i><b>'+num(tf)+'</b></span>');
    if(inval!=null) parts.push('<span class="inv"><i>إبطال الفكرة</i><b>&lt; '+num(inval)+'</b></span>');
    if(!parts.length) return null;
    var d=document.createElement('div'); d.className='egxin'; d.setAttribute('data-egxst-keep','1'); d.setAttribute('data-sym',sym);
    d.innerHTML=parts.join('');
    return d;
  }
  /* 4.7.272 — قسم الاستثمار من غير كلام تقسيم/دفعات (طلب أحمد ١٠:١٦ م) */
  var ALLOC=/دفعة|دفعات|سقف الوزن|المبلغ المخصص|% من المبلغ|توزيع الدخول|^مفيش خطة/;
  function stripAlloc(){
    try{
      var pg=document.getElementById('egxInvPage'); if(!pg) return;
      var els=pg.querySelectorAll('i,small,div,span,p,li');
      for(var i=0;i<els.length;i++){
        var e=els[i];
        if(e.classList&&(e.classList.contains('egxin')||e.classList.contains('ivcard'))) continue;
        if(e.getAttribute('data-egxst-keep')) continue;
        var t=(e.textContent||'').replace(/\s+/g,' ').trim();
        if(!t||t.length>140) continue;
        if(e.querySelector('div,i,small,p,li')) continue;
        if(ALLOC.test(t)) e.style.display='none';
      }
    }catch(e){}
  }
  function tick(){
    try{
      var pg=document.getElementById('egxInvPage'); if(!pg) return;
      stripAlloc();
      var data=window.__EGXINV; if(!data||!data.blocks) return;
      var rows={};
      data.blocks.forEach(function(b){ (b.rows||[]).forEach(function(r){ rows[r.sym]=r; }); });
      var cards=pg.querySelectorAll('.ivcard');
      for(var i=0;i<cards.length;i++){
        var c=cards[i];
        if(c.querySelector('.egxin')) continue;
        var symEl=c.querySelector('.ivsym');
        var sym=symEl?String(symEl.textContent||'').trim().split(/\s+/)[0]:'';
        if(!sym||!rows[sym]) continue;
        var d=build(sym,rows[sym]);
        if(d) c.appendChild(d);
      }
    }catch(e){}
  }
  function boot(){ tick(); setInterval(tick,1500); }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',boot); else boot();
})();
