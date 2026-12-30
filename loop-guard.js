/* 4.7.392 — كسر حلقة الرسم الذاتية.
   التطبيق بيراقب الـDOM بـ MutationObserver، وكل دورة رسم بتكتب في نفس الـDOM،
   فالكتابة بتولّد دورة جديدة… الكارت بيقفل ويفتح والكلام بيتغيّر من غير أي لمسة.
   هنا بنلفّ MutationObserver بحاجز بسيط: وهو المستخدم ساكن (مفيش لمس/تمرير من أكتر من
   ثانيتين) بنمنع الدورة اللي بتيجي أسرع من ٤ ثواني من اللي قبلها. أول 8 ثواني تحميل
   مفيش أي حجب خالص، وأي لمسة بترجّع السلوك الطبيعي فورًا.
   إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxLoopGuard) return; window.__egxLoopGuard = 1;
  var MO = window.MutationObserver;
  if (!MO) return;
  var t0 = Date.now(), lastInput = 0;
  ['click', 'touchstart', 'pointerdown', 'keydown', 'input', 'scroll'].forEach(function (e) {
    try { window.addEventListener(e, function () { lastInput = Date.now(); }, { capture: true, passive: true }); } catch (x) {}
  });
  function Wrapped(cb) {
    var lastRun = 0;
    var inst = new MO(function (recs, obs) {
      var now = Date.now();
      if (now - t0 > 8000 && now - lastInput > 2000 && now - lastRun < 4000) return;
      lastRun = now;
      return cb.call(inst, recs, obs);
    });
    return inst;
  }
  Wrapped.prototype = MO.prototype;
  try { window.MutationObserver = Wrapped; } catch (e) {}
})();
