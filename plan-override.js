/* توحيد أرقام سهم واحد مع الكارت المعتمد — سوديك OCDI.
   إضافة بس: بيلفّ window.__egxPlan اللي التطبيق بيستخدمه (صفحة السهم، القناص، خطة الخروج)
   ويرجّع أرقام سوديك المعتمدة، وبيسيب أي سهم تاني زي ما هو بالحرف. */
(function () {
  'use strict';
  if (!window.__egxPlan || window.__egxPlan.__egxOverride) return;

  /* الأرقام المعتمدة (نسخة أحمد من القناة، 26 ديسمبر): ارتداد من الدعم مش اختراق */
  var OVERRIDE = {
    OCDI: {
      entry: 23.21, zoneLo: 23.21, zoneHi: 23.50,
      stop: 21.97, t1: 24.50, t2: 26.64,
      why: 'ارتداد من الدعم 22.16، والوقف تحته.'
    }
  };

  var base = window.__egxPlan;

  function wrapped(sym) {
    var res = base.apply(this, arguments);
    var key = String(sym || '').toUpperCase();
    var o = OVERRIDE[key];
    if (!o) return res;
    var close = (res && res.close != null && isFinite(res.close)) ? res.close : null;
    var state = 'available', label = 'ارتداد من الدعم', gap = null;
    if (close != null && close > 0) {
      if (close > o.zoneHi * 1.005) { state = 'waiting'; label = 'مستني ينزل للمنطقة'; gap = (close / o.zoneHi - 1) * 100; }
      else if (close < o.stop) { state = 'expired'; label = 'انتهت — اتضرب الوقف'; gap = (o.stop / close - 1) * 100; }
    }
    return {
      state: state, label: label,
      entry: o.entry, zoneLo: o.zoneLo, zoneHi: o.zoneHi,
      stop: o.stop, t1: o.t1, t2: o.t2,
      close: close, gap: gap, why: o.why
    };
  }

  wrapped.__egxOverride = true;
  window.__egxPlan = wrapped;
  window.__egxPlanOverride = OVERRIDE;
})();
