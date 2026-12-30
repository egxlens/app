/* 4.7.385/386 — زرار «إعلانات» العايم:
   1) بيختفي أثناء السكرول ويرجع بعد 600ms من الوقوف.
   2) ومش بيرجع أبدًا وهو واقف فوق كارت — مفيش حاجة مستخبية تحت حاجة.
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
  var timer = 0, watch = 0;
  function zone() { try { return document.querySelector('.egx-cu-zone'); } catch (e) { return null; } }
  function setFade(on) {
    try {
      var z = zone();
      if (!z) return;
      if (on) { if (!z.classList.contains('egx-fade')) z.classList.add('egx-fade'); }
      else if (z.classList.contains('egx-fade')) z.classList.remove('egx-fade');
    } catch (e) {}
  }
  /* دالة جديدة: هل الزرار واقف فوق كارت؟ بنقيس النقط اللي تحته وهو مخفي (pointer-events:none) */
  function overCard() {
    try {
      var z = zone();
      if (!z) return false;
      var r = z.getBoundingClientRect();
      if (r.height < 2 || r.width < 2) return false;
      var xs = [r.left + r.width / 2, r.left + 6, r.right - 6];
      var ys = [r.top + r.height / 2, r.top + 5, r.bottom - 5];
      for (var i = 0; i < xs.length; i++) {
        for (var j = 0; j < ys.length; j++) {
          var el = null;
          try { el = document.elementFromPoint(xs[i], ys[j]); } catch (e) { el = null; }
          if (!el || z.contains(el)) continue;
          if (el.closest && el.closest('.egx-strow')) return true;
        }
      }
    } catch (e) {}
    return false;
  }
  function settle() {
    clearTimeout(watch); watch = 0;
    if (overCard()) { setFade(true); watch = setTimeout(settle, 500); return; }
    setFade(false);
  }
  function onScroll() {
    setFade(true);
    clearTimeout(timer); clearTimeout(watch); watch = 0;
    timer = setTimeout(settle, 600);
  }
  function boot() {
    keepStyle();
    try { window.addEventListener('scroll', onScroll, { passive: true, capture: true }); } catch (e) {}
    try { document.addEventListener('scroll', onScroll, { passive: true, capture: true }); } catch (e) {}
    try { setInterval(keepStyle, 1500); } catch (e) {}
    try { setTimeout(settle, 1200); } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
