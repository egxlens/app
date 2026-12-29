/* حاجز: كل MutationObserver ينفّذ مرة كل ٨٠ مللي على الأكثر بدل كل تغيير في الصفحة. */
(function(){
  var N = window.MutationObserver; if(!N) return;
  if(window.__egxMOThrottle) return; window.__egxMOThrottle = 1;
  function MO(cb){
    if(typeof cb !== 'function') return new N(cb);
    var t=null, last=null, obs=null;
    var wrapped=function(list,o){
      last=list; obs=o;
      if(t) return;
      t=setTimeout(function(){ t=null; var l=last; last=null; try{ cb(l,obs); }catch(e){} }, 80);
    };
    return new N(wrapped);
  }
  MO.prototype = N.prototype;
  window.MutationObserver = MO;
})();
