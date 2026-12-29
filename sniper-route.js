/* راوت القناص — إضافة بحتة، صفر لمس للباكدج.
   السبب (٢٩ ديسمبر): التحويل الداخلي لشاشة القناص بيهنّج التاب، بينما تحميل الصفحة
   على #/qannas بيرسم القناص عادي. فالملف ده بيحوّل أي طلب للقناص إلى تحميل صفحة
   كاملة على #/qannas بدل التحويل الداخلي. */
(function () {
  'use strict';
  var p = null;
  try { p = new URLSearchParams(location.search); } catch (e) { p = null; }
  var onQannas = /^#\/qannas/.test(location.hash);

  function go() {
    try {
      if (window.__snGoing) return;
      window.__snGoing = 1;
      window.location.replace('/app/?tab=sniper&s=COMI&q=' + Date.now() + '#/qannas');
    } catch (e) {}
  }

  // ١) الرابط: ?tab=sniper من غير هاش القناص → تحميل كامل على #/qannas
  if (p && p.get('tab') === 'sniper' && !onQannas) { go(); return; }

  // ٢) الزرار: في طور الـcapture، قبل ما React يشوف الضغطة
  document.addEventListener('click', function (e) {
    var el = e.target;
    for (var i = 0; el && el !== document.body && i < 6; i++, el = el.parentElement) {
      if (el.tagName === 'BUTTON' || el.tagName === 'A') {
        var tx = (el.innerText || '').replace(/\s+/g, ' ').trim();
        if (tx === 'القناص') {
          e.preventDefault(); e.stopPropagation();
          if (e.stopImmediatePropagation) e.stopImmediatePropagation();
          go(); return;
        }
      }
    }
  }, true);
})();
