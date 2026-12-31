/* 4.7.372 — زرار «إعلانات» العايم: شريط خلفه بلون التطبيق ومساحة فوق القايمة عشان ميقعدش فوق كلام كارت.
   إضافة بس: ملف مستقل. */
(function () {
  'use strict';
  if (window.__egxAdsClear) return; window.__egxAdsClear = 1;
  var st = document.createElement('style'); st.id = 'egx-adclear-css';
  st.textContent =
    'body .egx-cu-h{background:#241539!important;border:1px solid rgba(255,255,255,.22)!important;border-radius:999px!important;box-shadow:0 4px 14px rgba(0,0,0,.5)!important}' +
    '#egx-adband{position:fixed;left:0;right:0;height:0;display:none;z-index:9499;pointer-events:none}';
  document.head.appendChild(st);
  try{ setInterval(function(){ if(document.head.lastElementChild!==st) document.head.appendChild(st); },1500); }catch(e){}
  function appbg() {
    try {
      var a = document.querySelector('.egx-app');
      var c = a ? getComputedStyle(a).backgroundColor : '';
      return (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') ? c : '#0f0820';
    } catch (e) { return '#0f0820'; }
  }
  var padded = false;
  function place() {
    try {
      var z = document.querySelector('.egx-cu-zone');
      var band = document.getElementById('egx-adband');
      if (!band) { band = document.createElement('div'); band.id = 'egx-adband'; document.body.appendChild(band); }
      if (!z) { band.style.display = 'none'; return; }
      var panel = document.querySelector('.egx-cu');
      var panelOpen = false;
      try {
        if (panel) {
          var pcs = getComputedStyle(panel);
          var pr2 = panel.getBoundingClientRect();
          panelOpen = (pcs.display !== 'none' && pcs.visibility !== 'hidden' && +pcs.opacity > 0.05 && pr2.height > 60 && pr2.width > 60);
        }
      } catch (e) {}
      var r = z.getBoundingClientRect();
      /* الشريط بتاع الزرار بس: لو الزون كبر أو اللوحة فتحت، الشريط يختفي فورًا */
      if (panelOpen || r.height < 5 || r.height > 48 || r.top < 0 || r.top > innerHeight) { band.style.display = 'none'; return; }
      band.style.display = 'block';
      band.style.top = Math.round(r.top - 3) + 'px';
      band.style.height = Math.min(42, Math.round(r.height + 6)) + 'px';
      band.style.background = appbg();
      if (!padded && scrollY < 5) {
        var panes = [].slice.call(document.querySelectorAll('.egx-pane'));
        for (var i = 0; i < panes.length; i++) {
          if (!panes[i].querySelector('.egx-strow')) continue;
          var pr = panes[i].getBoundingClientRect();
          var need = Math.round(r.bottom + 6 - pr.top);
          if (need > 0 && need < 200) { panes[i].style.paddingTop = need + 'px'; padded = true; }
        }
      }
    } catch (e) {}
  }
  function boot() {
    place();
    try { setInterval(place, 700); } catch (e) {}
    window.addEventListener('resize', place);
    window.addEventListener('scroll', function () { if (!padded) place(); }, { passive: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
