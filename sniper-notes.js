/* 4.7.270 — سطر تحذير على كارت سهم في القناص (زيادة رأس المال).
   إضافة بس: مفيش أي دالة أو شاشة موجودة اتعدلت، السطر بيتحط جوه الكارت تحت الأرقام. */
(function(){
  'use strict';
  if(window.__egxSniperNotes) return; window.__egxSniperNotes=1;
  var NOTES={'IEEC':'الشركة عاملة زيادة رأس مال — السعر النظري بعد التعديل ≈ 0.417، فالمستويات دي بتتغير بعد التعديل'};
  var st=document.createElement('style'); st.id='egxsn-css';
  st.textContent='.egxsn-note{display:block;margin-top:8px;padding:7px 10px;border-radius:11px;font-size:11.5px;line-height:1.6;font-weight:700;'+
    'background:rgba(255,214,10,.12);border:1px solid rgba(255,214,10,.45);color:#ffd60a}';
  document.head.appendChild(st);
  function tick(){
    try{
      var panes=document.querySelectorAll('.egx-pane, .egx-app');
      for(var p=0;p<panes.length;p++){
        var cards=panes[p].querySelectorAll('.egx-sp, .egx-card, .egx-idea, .egx-cplan, div');
        for(var i=0;i<cards.length;i++){
          var c=cards[i];
          var t=c.textContent||'';
          for(var sym in NOTES){
            if(t.indexOf(sym)<0) continue;
            if(c.querySelector('.egxsn-note')) continue;
            if(t.length>900) continue;          /* مش الكارت الكبير اللي فيه كل حاجة */
            var d=document.createElement('div'); d.className='egxsn-note'; d.setAttribute('data-sym',sym);
            d.textContent=NOTES[sym];
            c.appendChild(d);
            return;
          }
        }
      }
    }catch(e){}
  }
  function boot(){ tick(); setInterval(tick,1500); }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',boot); else boot();
})();
