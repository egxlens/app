/* راوت القناص على مسار التجربة /app/tt/ — إضافة بحتة، صفر لمس للباكدج.
   التحويل الداخلي لشاشة القناص بيهنّج التاب، بينما تحميل الصفحة على #/qannas
   بيرسم القناص عادي. فالملف ده بيعترض طلب القناص ويعمل تحميل صفحة كاملة
   على ?tab=sniper...#/qannas مع علامة r= تمنع أي إعادة توجيه تانية. */
(function () {
  'use strict';
  var BASE = '/app/tt/';

  function q() { try { return new URLSearchParams(location.search); } catch (e) { return null; } }
  var p = q();
  var landed = !!(p && p.get('r')) && /^#\/qannas/.test(location.hash);

  function go() {
    try {
      if (window.__snGoing) return;
      window.__snGoing = 1;
      location.assign(BASE + '?tab=sniper&r=' + Date.now() + '#/qannas');
    } catch (e) {}
  }

  if (!landed && p && p.get('tab') === 'sniper') { go(); return; }

  document.addEventListener('click', function (e) {
    var el = e.target;
    for (var i = 0; el && el !== document.body && i < 6; i++, el = el.parentElement) {
      if (el.tagName === 'BUTTON' || el.tagName === 'A') {
        var tx = (el.innerText || '').replace(/\s+/g, ' ').trim();
        if (tx.indexOf('القناص') === 0) { e.preventDefault(); e.stopPropagation(); go(); return; }
      }
    }
  }, true);
})();
