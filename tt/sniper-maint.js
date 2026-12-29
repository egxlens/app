/* راوت القناص على مسار التجربة /app/tt/ — إضافة بحتة، صفر لمس للباكدج.
   السبب: التحويل الداخلي لشاشة القناص بيهنّج التاب (تغيير حالة من غير إعادة تحميل)،
   بينما تحميل الصفحة على #/qannas بيرسم القناص عادي (١٣ صف، مستجيب).
   فالملف ده بيعترض أي طلب للقناص (زرار «القناص» أو ?tab=sniper) ويعمل تحميل صفحة
   كاملة على #/qannas بدل التحويل الداخلي. */
(function () {
  'use strict';
  var BASE = '/app/tt/';
  var QANNAS = BASE + '?r=' ;

  function go() {
    try {
      if (window.__snGoing) return;
      window.__snGoing = 1;
      location.assign(BASE + '?r=' + Date.now() + '#/qannas');
    } catch (e) {}
  }

  // ١) الرابط: ?tab=sniper قبل ما التطبيق يقرا العنوان
  try {
    var q = new URLSearchParams(location.search);
    if (q.get('tab') === 'sniper') {
      q.set('tab', 'home');
      history.replaceState(null, '', location.pathname + '?' + q.toString() + '#/qannas');
      go();
      return;
    }
  } catch (e) {}

  // ٢) الزرار: أي ضغطة على «القناص» تبقى تحميل صفحة كاملة
  document.addEventListener('click', function (e) {
    var el = e.target;
    for (var i = 0; el && el !== document.body && i < 6; i++, el = el.parentElement) {
      if (el.tagName === 'BUTTON' || el.tagName === 'A') {
        var tx = (el.innerText || '').replace(/\s+/g, ' ').trim();
        if (tx.indexOf('القناص') === 0) {
          e.preventDefault(); e.stopPropagation();
          go(); return;
        }
      }
    }
  }, true);

  // ٣) هاش #/qannas من غير تحميل كامل (مثلاً حد كتبه في العنوان) يبقى تحميل كامل
  window.addEventListener('hashchange', function () {
    if (/^#\/qannas/.test(location.hash)) go();
  });
})();
