/* 4.7.385 — زرار «إعلانات» العايم بيختفي أثناء السكرول ويرجع بعد 600ms من الوقوف.
   الشفافية بس (opacity + pointer-events) على عنصر position:fixed، فمفيش أي إعادة تخطيط
   ولا حركة في القايمة. إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxAdFade) return; window.__egxAdFade = 1;
  var st = document.createElement('style');
  st.id = 'egx-adfade-css';
  st.textContent = '.egx-cu-zone{transition:opacity .22s linear!important}' +
    '.egx-cu-zone.egx-fade{opacity:0!important;pointer-events:none!important;transition:opacity .16s linear!important}';
  document.head.appendChild(st);
  function keepStyle() { try { if (document.head && document.head.lastElementChild !== st) document.head.appendChild(st); } catch (e) {} }
  var timer = 0;
  function setFade(on) {
    try {
      var z = document.querySelector('.egx-cu-zone');
      if (!z) return;
      if (on) { if (!z.classList.contains('egx-fade')) z.classList.add('egx-fade'); }
      else if (z.classList.contains('egx-fade')) z.classList.remove('egx-fade');
    } catch (e) {}
  }
  function onScroll() { setFade(true); clearTimeout(timer); timer = setTimeout(function () { setFade(false); }, 600); }
  function boot() {
    keepStyle();
    try { window.addEventListener('scroll', onScroll, { passive: true, capture: true }); } catch (e) {}
    try { document.addEventListener('scroll', onScroll, { passive: true, capture: true }); } catch (e) {}
    try { setInterval(keepStyle, 1500); } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
