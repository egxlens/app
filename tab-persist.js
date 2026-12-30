/* tab-persist.js — keep the chosen tab and the scroll place across a page reload.
   Phones discard a backgrounded page; sessionStorage goes with it and the app
   falls back to its default tab, which reads as the app changing page on its own.
   This stores the same view in localStorage and puts it back before the app boots. */
(function(){
  var SS='egx_view_v1', LS='egx_tab_v1';
  function rd(k){ try{ return localStorage.getItem(k); }catch(e){ return null; } }
  function wr(k,v){ try{ localStorage.setItem(k,v); }catch(e){} }
  /* 1) restore the view into sessionStorage before the app reads it */
  try{
    var ss=null; try{ ss=sessionStorage.getItem(SS); }catch(e){}
    var ls=rd(LS);
    var empty=function(x){ return !x || x==='null' || x==='{}' || x===''; };
    if(empty(ss) && !empty(ls)){ try{ sessionStorage.setItem(SS,ls); }catch(e){} }
  }catch(e){}
  /* 2) keep the copy fresh */
  function sync(){
    try{
      var v=sessionStorage.getItem(SS);
      if(v && v!=='null' && v!=='{}' && rd(LS)!==v) wr(LS,v);
    }catch(e){}
  }
  setInterval(sync,700);
  window.addEventListener('pagehide',sync);
  window.addEventListener('beforeunload',sync);
  document.addEventListener('visibilitychange',sync);
  /* 3) scroll restore was removed in 4.7.425: it never applied after a real reload
     (measured y=0 twenty-one seconds in), so the page always starts at the top. */
})();
