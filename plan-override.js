/* توحيد أرقام سهم واحد مع الكارت المعتمد — سوديك OCDI.
   إضافة بس: بيلفّ window.__egxPlan اللي التطبيق بيستخدمه (صفحة السهم، القناص، خطة الخروج)
   ويرجّع أرقام سوديك المعتمدة، وبيسيب أي سهم تاني زي ما هو بالحرف.
   وكمان: لو الـoverride فيه نطاق دخول (entryLow/entryHigh)، سطر «نطاق الدخول» في صفحة السهم
   بياخد النطاق ده — ولأي سهم تاني السطر بيفضل زي ما التطبيق بيحسبه بالحرف. */
(function () {
  'use strict';

  /* الأرقام المعتمدة (نسخة أحمد من القناة، 26 ديسمبر): ارتداد من الدعم مش اختراق */
  var OVERRIDE = {
    OCDI: {
      entry: 23.21, entryLow: 23.21, entryHigh: 23.50,
      zoneLo: 23.21, zoneHi: 23.50,
      stop: 21.97, t1: 24.50, t2: 26.64,
      why: 'ارتداد من الدعم 22.16، والوقف تحته.'
    }
  };
  window.__egxPlanOverride = OVERRIDE;

  /* ---------- ١) المستويات: لف __egxPlan ---------- */
  if (window.__egxPlan && !window.__egxPlan.__egxOverride) {
    var base = window.__egxPlan;

    var wrapped = function (sym) {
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
    };

    wrapped.__egxOverride = true;
    wrapped.__egxBase = base;
    window.__egxPlan = wrapped;
  }

  /* ---------- ٢) سطر «نطاق الدخول» في صفحة السهم: بس للسهم اللي ليه نطاق في الـoverride ---------- */
  if (window.__egxBandPatch) return;
  window.__egxBandPatch = true;

  function curSym() {
    try { var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {}; return v.tab === 'chart' ? String(v.sym || '').toUpperCase() : ''; } catch (e) { return ''; }
  }
  function n2(x) { return (Math.round(x * 100) / 100).toFixed(2); }

  /* سطر صفحة السهم: «نطاق الدخول -0.7٪ / +1.8٪ حوالى السعر (206.51 – 211.7) · الدخول …»
     بنغيّر النطاق والنسب بس، وباقي السطر (دخول/وقف/هدف/إغلاق) جاي من __egxPlan ومظبوط أصلًا. */
  function apply() {
    var sym = curSym();
    if (!sym) return;
    var o = OVERRIDE[sym];
    if (!o || o.entryLow == null || o.entryHigh == null) return;
    var el = document.querySelector('.egx-cplan .egx-entryline') || document.querySelector('.egx-entryline');
    if (!el) return;
    var txt = el.textContent || '';
    if (txt.indexOf('نطاق الدخول') < 0) return;
    var want = n2(o.entryLow) + ' – ' + n2(o.entryHigh);
    if (el.getAttribute('data-egxband') === want) return;
    var px = null;
    try { var p = window.__egxPlan ? window.__egxPlan(sym) : null; if (p && p.close != null) px = p.close; } catch (e) {}
    var out = txt;
    if (px > 0) {
      var lo = (o.entryLow / px - 1) * 100, hi = (o.entryHigh / px - 1) * 100;
      out = out.replace(/(نطاق الدخول[\s\u2066]*)([-+]?[\d.]+)٪(\s*\/\s*)([-+]?[\d.]+)٪/,
        function (_, a) { return a + (lo >= 0 ? '+' : '') + lo.toFixed(1) + '٪ / ' + (hi >= 0 ? '+' : '') + hi.toFixed(1) + '٪'; });
    }
    out = out.replace(/حوالى السعر \(([^)]*)\)/, 'حوالى السعر (' + want + ')');
    if (out !== txt) { el.textContent = out; el.setAttribute('data-egxband', want); }
  }

  var t = null;
  function soon() { if (t) return; t = setTimeout(function () { t = null; try { apply(); } catch (e) {} }, 120); }

  try {
    var mo = new MutationObserver(soon);
    mo.observe(document.body, { childList: true, subtree: true });
  } catch (e) {}
  setInterval(soon, 1200);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', soon); else soon();
})();
