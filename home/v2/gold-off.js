/* 4.7.353 — شيل كارت «اشتراك جولد ٥٠٠ ج · غير متوفر» من شاشة الاشتراك (قرار ٦ ديسمبر).
   إضافة بس: ملف مستقل بيشيل العنصر من الشاشة، مفيش أي لمس لـ app.js ولا لأي دالة موجودة. */
(function () {
  'use strict';
  var SEL = '.egx-sub-gold';
  function kill() {
    var n = document.querySelectorAll(SEL);
    for (var i = 0; i < n.length; i++) {
      var e = n[i];
      if (e && e.parentNode) e.parentNode.removeChild(e);
    }
  }
  function boot() {
    try {
      var mo = new MutationObserver(function () { kill(); });
      mo.observe(document.body, { childList: true, subtree: true });
    } catch (e) {}
    setInterval(kill, 800);
    kill();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
