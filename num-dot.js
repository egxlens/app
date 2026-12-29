/* 4.7.370 — فاصلة عشرية واحدة (نقطة) في أرقام كروت القناص. إضافة بس: ملف مستقل، مفيش شاشة ولا دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxNumDot) return; window.__egxNumDot = 1;
  var SEL = '.egxsn-pin b,.n b,.egx-rr b,.egx-macdln b,.egx-csm,.lv b,.egx-pin .pn b';
  function fix() {
    var els = document.querySelectorAll(SEL), i, e, t, n;
    for (i = 0; i < els.length; i++) {
      e = els[i]; t = e.textContent || '';
      if (t.indexOf(',') < 0) continue;
      n = t.replace(/(\d),(\d)/g, '$1.$2');
      if (n !== t) e.textContent = n;
    }
  }
  function boot() { fix(); try { setInterval(fix, 400); } catch (e) {} }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
