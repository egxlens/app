/* 4.7.394 — كسر حلقة الرسم الذاتية، من غير ما يتوه أي تحديث حقيقي.
   التطبيق بيراقب الـDOM بـ MutationObserver، وكل دورة رسم بتكتب في نفس الـDOM،
   فالكتابة بتولّد دورة جديدة… الكارت بيقفل ويفتح والكلام بيتغيّر من غير أي لمسة.

   القاعدة هنا:
   • أي دورة سببها بيانات جديدة (fetch)، أو نسخة بيانات جديدة (egx_dv)، أو تغيير
     شاشة/سهم (egx_view_v1)، أو أي لمسة/تمرير من المستخدم — بتعدّي فورًا دايمًا.
   • الدورة اللي بتيجي أسرع من ٤ ثواني من اللي قبلها وهي مفيش فيها أي حاجة من دول
     بتتأجّل، مش بتتشال: بتتنفّذ بعد ٤ ثواني بالظبط بكل التغييرات اللي اتجمعت.
     يعني مفيش تحديث بيتوه، أقصى حاجة يتأخر ثواني وهو ساكن.
   • أول ٨ ثواني تحميل مفيش أي تأجيل خالص.
   إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxLoopGuard) return; window.__egxLoopGuard = 1;
  var MO = window.MutationObserver;
  if (!MO) return;

  var t0 = Date.now(), lastInput = 0, lastReal = 0;
  var lastDv = null, lastView = null;

  ['click', 'touchstart', 'pointerdown', 'keydown', 'input', 'scroll'].forEach(function (e) {
    try { window.addEventListener(e, function () { lastInput = Date.now(); }, { capture: true, passive: true }); } catch (x) {}
  });

  /* أي طلب شبكة = بيانات جديدة → مفيش تأجيل */
  try {
    var of = window.fetch;
    if (typeof of === 'function') {
      window.fetch = function () { lastReal = Date.now(); return of.apply(this, arguments); };
    }
  } catch (e) {}

  /* نسخة البيانات أو الشاشة اتغيّرت → مفيش تأجيل */
  try { lastDv = localStorage.getItem('egx_dv'); } catch (e) {}
  try { lastView = sessionStorage.getItem('egx_view_v1'); } catch (e) {}
  setInterval(function () {
    try {
      var dv = localStorage.getItem('egx_dv');
      if (dv !== lastDv) { lastDv = dv; lastReal = Date.now(); }
    } catch (e) {}
    try {
      var vv = sessionStorage.getItem('egx_view_v1');
      if (vv !== lastView) { lastView = vv; lastReal = Date.now(); }
    } catch (e) {}
  }, 400);

  var DELAY = 4000;

  function Wrapped(cb) {
    var lastRun = 0, pend = null, pendT = 0;
    function run(recs, obs) {
      lastRun = Date.now();
      pend = null;
      if (pendT) { clearTimeout(pendT); pendT = 0; }
      return cb.call(inst, recs, obs);
    }
    var inst = new MO(function (recs, obs) {
      var now = Date.now();
      var idle = (now - t0 > 8000) && (now - lastInput > 2000) && (now - lastReal > DELAY);
      if (idle && now - lastRun < DELAY) {
        pend = { r: recs, o: obs };
        if (!pendT) {
          pendT = setTimeout(function () {
            pendT = 0;
            if (!pend) return;
            /* 4.7.395: بننفّذ المؤجّل بس لو حصل في النص إشارة حقيقية
               (بيانات/نسخة/شاشة/لمسة). لو مفيش، يبقى دي كتابة داخلية بتولّد
               نفسها — وبنرميها بدل ما نعيد تشغيل الحلقة. */
            if (lastReal > lastRun || lastInput > lastRun) run(pend.r, pend.o);
            else pend = null;
          }, DELAY + 100);
        }
        return;
      }
      return run(recs, obs);
    });
    return inst;
  }
  Wrapped.prototype = MO.prototype;
  try { window.MutationObserver = Wrapped; } catch (e) {}
})();
