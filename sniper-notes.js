/* 4.7.276 — القناص: صف السهم اللي له خطة مثبتة يعرض أرقام الخطة المثبتة (manual_plans)،
   وسطر تحذير على كارت السهم لو عنده ملاحظة (زيادة رأس مال).
   إضافة بس: الصفوف اللي مالهاش خطة مثبتة زي ما هي. */
(function(){
  'use strict';
  if(window.__egxSniperNotes) return; window.__egxSniperNotes=1;
  var NOTES={'IEEC':'الشركة عاملة زيادة رأس مال — السعر النظري بعد التعديل ≈ 0.417، فالمستويات دي بتتغير بعد التعديل'};
  var st=document.createElement('style'); st.id='egxsn-css';
  st.textContent='.egxsn-note{display:block;margin-top:8px;padding:7px 10px;border-radius:11px;font-size:11.5px;line-height:1.6;font-weight:700;'+
    'background:rgba(255,214,10,.12);border:1px solid rgba(255,214,10,.45);color:#ffd60a}'+
    '.egxsn-pin{display:flex;flex-wrap:wrap;gap:6px 14px;margin-top:8px;padding:7px 10px;border-radius:11px;font-size:12px;font-weight:700;'+
    'background:rgba(61,220,132,.10);border:1px solid rgba(61,220,132,.42);color:#DCE3EE;direction:rtl}'+
    '.egxsn-pin span{display:inline-flex;align-items:baseline;gap:5px;white-space:nowrap}'+
    '.egxsn-pin i{font-style:normal;opacity:.72}'+
    '.egxsn-pin b{color:#3ddc84;font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate}';
  document.head.appendChild(st);
  function num(v){ if(v==null) return null; var n=Number(v); if(!isFinite(n)) return null;
    return (Math.round(n*1000)/1000).toString().replace('.',','); }
  function pinned(sym){
    try{
      var S=window.__EGX_SNAPD||{}; var e=((S.STATES||{}).s||{})[sym];
      if(!e||e.method!=='pinned'||e.entry==null||e.stop==null) return null;
      return {e:e.entry,s:e.stop,t1:e.target,t2:e.t2};
    }catch(x){ return null; }
  }
  function paintRow(c){
    var b=c.querySelector('b');
    var sym=b?String(b.textContent||'').trim():'';
    if(!sym) return;
    var p=pinned(sym);
    if(p&&!c.querySelector('.egxsn-pin')){
      /* نخفي أرقام السكانر جوه الصف، ونحط أرقام الخطة المثبتة */
      var leaves=c.querySelectorAll('span,div,em,small');
      for(var i=0;i<leaves.length;i++){
        var t=(leaves[i].textContent||'').replace(/\s+/g,' ').trim();
        if(/^(منطقة الدخول|هدف 1|هدف 2|وقف)\b/.test(t)&&!leaves[i].querySelector('.egxsn-pin')) leaves[i].style.display='none';
      }
      var d=document.createElement('div'); d.className='egxsn-pin'; d.setAttribute('data-sym',sym);
      var html='<span><i>دخول</i><b>'+num(p.e)+'</b></span>'+
               '<span><i>وقف</i><b>'+num(p.s)+'</b></span>';
      if(p.t1!=null) html+='<span><i>هدف 1</i><b>'+num(p.t1)+'</b></span>';
      if(p.t2!=null) html+='<span><i>هدف 2</i><b>'+num(p.t2)+'</b></span>';
      d.innerHTML=html;
      c.appendChild(d);
    }
    if(NOTES[sym]&&!c.querySelector('.egxsn-note')){
      var n=document.createElement('div'); n.className='egxsn-note'; n.setAttribute('data-sym',sym);
      n.textContent=NOTES[sym]; c.appendChild(n);
    }
  }
  function tick(){
    try{
      var rows=document.querySelectorAll('.egx-strow, .egx-sp');
      for(var i=0;i<rows.length;i++){ if((rows[i].textContent||'').length>10) paintRow(rows[i]); }
    }catch(e){}
  }
  function boot(){ tick(); setInterval(tick,250); }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',boot); else boot();
})();
