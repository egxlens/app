/* tab-persist.js — keep the chosen tab and the scroll place across a page reload.
   Phones discard a backgrounded page; sessionStorage goes with it and the app
   falls back to its default tab, which reads as the app changing page on its own.
   This stores the same view in localStorage and puts it back before the app boots. */
(function(){
  var SS='egx_view_v1', LS='egx_tab_v1', SY='egx_scroll_v1';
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
      var y=String(Math.round(window.scrollY||0));
      if(rd(SY)!==y) wr(SY,y);
    }catch(e){}
  }
  setInterval(sync,700);
  window.addEventListener('pagehide',sync);
  window.addEventListener('beforeunload',sync);
  document.addEventListener('visibilitychange',sync);
  window.addEventListener('scroll',function(){
    try{ wr(SY,String(Math.round(window.scrollY||0))); }catch(e){}
  },{passive:true});
  /* 3) put the scroll place back after the app has rendered; stop if the user touches the screen */
  try{
    var want=parseInt(rd(SY)||'0',10)||0;
    if(want>50){
      var userMoved=false;
      var mark=function(){ userMoved=true; };
      ['touchstart','wheel','keydown','pointerdown'].forEach(function(ev){
        window.addEventListener(ev,mark,{passive:true,once:true});
      });
      var tries=0;
      var t=setInterval(function(){
        tries++;
        if(userMoved || tries>40){ clearInterval(t); return; }
        var h=document.documentElement.scrollHeight||0;
        if(h < want + Math.round(window.innerHeight*0.6)) return;
        if(Math.abs(Math.round(window.scrollY)-want) > 8){ try{ window.scrollTo(0,want); }catch(e){} }
      },300);
    }
  }catch(e){}
})();
