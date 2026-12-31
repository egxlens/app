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
      target2Low: 26.00, target2High: 26.64,
      why: 'ارتداد من الدعم 22.16، والوقف تحته.'
    }
  };
  window.__egxPlanOverride = OVERRIDE;

  /* 31 Dec 2026 3:22am (أحمد): الملف ده معمول لسهم واحد (OCDI). كان بيلفّ textContent
     على كل الصفحة ويكتب في سطر الدخول كل ١٢٠٠ مللي لكل سهم → رعشة صفحة السهم.
     بقى شغال على OCDI بس؛ أي سهم تاني مفيش أي كتابة. */
  function curSym() {
    try {
      var m = location.search.match(/[?&]s=([A-Za-z0-9_]+)/);
      if (m) return m[1].toUpperCase();
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || 'null');
      return (v && v.sym) ? String(v.sym).toUpperCase() : '';
    } catch (e) { return ''; }
  }
  function needed() { return curSym() === 'OCDI'; }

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
     بنغيّر النطاق والنسب بس، وباقي السطر (دخول/وقف/هدف/إغلاق) جاي من __egxPlan ومظبوط أصلًا.
     بيشتغل على كل مكان بيعرض النطاق، وبيقارن النص نفسه (مش علامة على العنصر) عشان أي إعادة رسم تاخد القيمة الصح. */
  function pctPair(d, o, px) {
    if (!(px > 0) || d.indexOf('٪') < 0) return d;
    var lo = (o.entryLow / px - 1) * 100, hi = (o.entryHigh / px - 1) * 100;
    return d.replace(/([-+]?[\d.]+)٪(\s*\/\s*)([-+]?[\d.]+)٪/,
      function () { return (lo >= 0 ? '+' : '') + lo.toFixed(1) + '٪ / ' + (hi >= 0 ? '+' : '') + hi.toFixed(1) + '٪'; });
  }

  function patchNode(el, o, px) {
    var txt = el.textContent || '';
    if (txt.indexOf('نطاق الدخول') < 0) return;
    if (!el.children.length) {
      var out = txt;
      if (px > 0) {
        var lo = (o.entryLow / px - 1) * 100, hi = (o.entryHigh / px - 1) * 100;
        out = out.replace(/(نطاق الدخول[\s\u2066]*)([-+]?[\d.]+)٪(\s*\/\s*)([-+]?[\d.]+)٪/,
          function (_, a) { return a + (lo >= 0 ? '+' : '') + lo.toFixed(1) + '٪ / ' + (hi >= 0 ? '+' : '') + hi.toFixed(1) + '٪'; });
      }
      out = out.replace(/حوالى السعر \(([^)]*)\)/, 'حوالى السعر (' + n2(o.entryLow) + ' – ' + n2(o.entryHigh) + ')');
      out = out.replace(/([\u2066]?)(\d+(?:\.\d+)?)\s*–\s*(\d+(?:\.\d+)?)([\u2069]?)/,
        function (m, a, b, c, d) { return a + n2(o.entryLow) + ' – ' + n2(o.entryHigh) + d; });
      if (out !== txt) el.textContent = out;
      return;
    }
    if (el.getAttribute && el.getAttribute('data-egxcol') === '1') return;
    /* النطاق متقسم على عناصر صغيرة: بنغيّر أول رقمين + النسب، وبس */
    var nums = [];
    (function walk(n) {
      for (var c = n.firstChild; c; c = c.nextSibling) {
        if (c.nodeType === 3) {
          var d = c.nodeValue || '', nd = pctPair(d, o, px);
          nd = nd.replace(/([\u2066]?)(\d+(?:\.\d+)?)\s*–\s*(\d+(?:\.\d+)?)([\u2069]?)/,
            function (m, a, b, cc, dd) { return a + n2(o.entryLow) + ' – ' + n2(o.entryHigh) + dd; });
          if (nd !== d) c.nodeValue = nd;
        } else if (c.nodeType === 1) {
          if (/^[\s\u2066\u2069]*\d+(\.\d+)?[\s\u2066\u2069]*$/.test(c.textContent || '')) nums.push(c);
          else walk(c);
        }
      }
    })(el);
    if (nums.length >= 2) {
      if (nums[0].textContent !== n2(o.entryLow)) nums[0].textContent = n2(o.entryLow);
      if (nums[1].textContent !== n2(o.entryHigh)) nums[1].textContent = n2(o.entryHigh);
    }
  }

  function apply() {
    var sym = curSym();
    if (!sym) return;
    var o = OVERRIDE[sym];
    if (!o || o.entryLow == null || o.entryHigh == null) return;
    var px = null;
    try { var p = window.__egxPlan ? window.__egxPlan(sym) : null; if (p && p.close != null) px = p.close; } catch (e) {}
    var all = [], i, el;
    var scope = document.querySelectorAll('.egx-pane *, .egx-cplan *');
    for (i = 0; i < scope.length; i++) {
      el = scope[i];
      if (el.closest && el.closest('#egxgc')) continue;
      if ((el.textContent || '').indexOf('نطاق الدخول') >= 0) all.push(el);
    }
    /* بس أعمق حاوية فيها النص، عشان ما نلمسش أرقام تانية */
    for (i = 0; i < all.length; i++) {
      el = all[i];
      var inner = false;
      for (var j = 0; j < all.length; j++) {
        if (j !== i && el !== all[j] && el.contains(all[j])) { inner = true; break; }
      }
      if (inner) continue;
      patchNode(el, o, px);
    }
    try { ensureT2(); } catch (e) {}
    try {
      var ln = document.querySelector('.egx-cplan .egx-entryline');
      if (ln) colorize(ln);
      var ps = document.querySelectorAll('.egx-hz span');
      for (var k = 0; k < ps.length; k++) {
        if (/^\s*(دخول|وقف|هدف)/.test(ps[k].textContent || '')) colorize(ps[k]);
      }
    } catch (e) {}
  }
  window.__egxBandApply = apply;

  /* ---------- ٣) الهدف التاني على صفحة السهم: بس للسهم اللي الأوفررايد بتاعه فيه هدف تاني ---------- */
  function t2Text(o) {
    if (!o || o.target2Low == null || o.target2High == null) return null;
    return 'هدف تاني ' + n2(o.target2Low) + ' – ' + n2(o.target2High);
  }

  function ensureT2() {
    var sym = curSym();
    var o = sym ? OVERRIDE[sym] : null;
    var txt = t2Text(o);
    var host = document.querySelector('.egx-cplan');
    var cur = document.getElementById('egx-t2line');
    if (!txt) { if (cur && cur.parentNode) cur.parentNode.removeChild(cur); return; }
    if (!host) { if (cur && cur.parentNode) cur.parentNode.removeChild(cur); return; }
    var anchor = host.querySelector('.egx-entryline');
    if (!anchor) return;
    if (!cur) {
      cur = document.createElement('div');
      cur.id = 'egx-t2line';
      cur.setAttribute('dir', 'rtl');
      cur.style.cssText = 'margin:6px 0 0;font-size:11px;line-height:1.7;font-weight:700;color:#ffd60a;'
        + 'font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif;';
    }
    if (cur.innerHTML !== '<span style="' + S_TGT + '">' + txt + '</span>') {
      cur.innerHTML = '<span style="' + S_TGT + '">' + txt + '</span>';
    }
    if (anchor.nextSibling !== cur) anchor.parentNode.insertBefore(cur, anchor.nextSibling);
  }
  window.__egxT2Apply = ensureT2;

  /* الحارس الحقيقي: التطبيق بيكتب السطر من جديد مع كل تحديث سعر، فبنصلّح النص
     قبل ما يتكتب أصلًا (مفيش وميض)، والقيمة بتتصلّح بس للسهم اللي عليه override. */
  function fixText(txt, o, px) {
    if (typeof txt !== 'string' || txt.indexOf('نطاق الدخول') < 0) return txt;
    var out = txt;
    if (px > 0) {
      var lo = (o.entryLow / px - 1) * 100, hi = (o.entryHigh / px - 1) * 100;
      out = out.replace(/(نطاق الدخول[\s\u2066]*)([-+]?[\d.]+)٪(\s*\/\s*)([-+]?[\d.]+)٪/,
        function (_, a) { return a + (lo >= 0 ? '+' : '') + lo.toFixed(1) + '٪ / ' + (hi >= 0 ? '+' : '') + hi.toFixed(1) + '٪'; });
    }
    out = out.replace(/حوالى السعر \(([^)]*)\)/, 'حوالى السعر (' + n2(o.entryLow) + ' – ' + n2(o.entryHigh) + ')');
    out = out.replace(/([\u2066]?)(\d+(?:\.\d+)?)\s*–\s*(\d+(?:\.\d+)?)([\u2069]?)/,
      function (m, a, b, c, d) { return a + n2(o.entryLow) + ' – ' + n2(o.entryHigh) + d; });
    return out;
  }

  function bandOverrideFor(el) {
    if (!el || el.nodeType !== 1) return null;
    if (el.closest && el.closest('#egxgc')) return null;
    var sym = curSym(); if (!sym) return null;
    var o = OVERRIDE[sym];
    if (!o || o.entryLow == null || o.entryHigh == null) return null;
    var px = null;
    try { var p = window.__egxPlan ? window.__egxPlan(sym) : null; if (p && p.close != null) px = p.close; } catch (e) {}
    return { o: o, px: px };
  }

  /* ---------- ٤) ألوان المستويات: الدخول سماوي، الأهداف أصفر منوّر، الوقف أحمر ----------
     ألوان بس — مفيش أي رقم أو منطق بيتغير. بندخل اللون في نفس اللحظة اللي التطبيق
     بيكتب فيها النص، فمفيش وميض ولا رجوع للألوان القديمة. */
  var S_ENT = 'color:#5fd7ff;font-weight:800';
  var S_TGT = 'color:#ffd60a;font-weight:800;text-shadow:0 0 8px rgba(255,214,10,.7)';
  var S_STP = 'color:#ff4d5e;font-weight:800';

  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function w(style, txt) { return '<span style="' + style + '">' + txt + '</span>'; }

  function colorize(el) {
    if (!el || el.nodeType !== 1) return;
    var t = el.textContent || '';
    if (!t) return;
    var html = null, m;
    if (el.classList && el.classList.contains('egx-entryline')) {
      if (!/(الدخول|الوقف|الهدف)[\s\u2066]*\d/.test(t)) return;
      html = esc(t)
        .replace(/(الدخول[\s\u2066]*)(\d+(?:\.\d+)?)/, function (x, a, b) { return a + w(S_ENT, b); })
        .replace(/(الوقف[\s\u2066]*)(\d+(?:\.\d+)?)/, function (x, a, b) { return a + w(S_STP, b); })
        .replace(/(الهدف[\s\u2066]*)(\d+(?:\.\d+)?)/, function (x, a, b) { return a + w(S_TGT, b); });
    } else {
      m = t.match(/^\s*(دخول|وقف|هدف)([\s\u2066]*)(\d+(?:\.\d+)?)([\s\S]*)$/);
      if (m) {
        var st = m[1] === 'دخول' ? S_ENT : (m[1] === 'وقف' ? S_STP : S_TGT);
        html = m[1] + m[2] + w(st, m[3]) + esc(m[4]);
      }
    }
    if (html == null) return;
    if (!needed()) return;
    if (el.getAttribute('data-egxcol') === '1' && el.innerHTML === html) return;
    el.setAttribute('data-egxcol', '1');
    el.innerHTML = html;
  }
  window.__egxColorize = colorize;

  try {
    var d0 = Object.getOwnPropertyDescriptor(Node.prototype, 'textContent');
    if (d0 && d0.set) {
      Object.defineProperty(Node.prototype, 'textContent', {
        configurable: true, enumerable: d0.enumerable,
        get: d0.get,
        set: function (v) {
          try {
            if (typeof v === 'string' && v.indexOf('نطاق الدخول') >= 0) {
              var b = bandOverrideFor(this);
              if (b) v = fixText(v, b.o, b.px);
            }
          } catch (e) {}
          try {
            if (typeof v === 'string' && (v.indexOf('الدخول') >= 0 || v.indexOf('الوقف') >= 0 || v.indexOf('الهدف') >= 0)) {
              var self = this;
              var rr = d0.set.call(this, v);
              if (needed()) { try { colorize(this); } catch (e) {}
              setTimeout(function () { try { if (needed()) colorize(self); } catch (e) {} }, 0); }
              return rr;
            }
          } catch (e) {}
          return d0.set.call(this, v);
        }
      });
      window.__egxBandHook = true;
    }
  } catch (e) {}

  var t = null;
  function soon() { if (!needed()) return; if (t) return; t = setTimeout(function () { t = null; try { apply(); } catch (e) {} }, 0); }

  try {
    var mo = new MutationObserver(soon);
    mo.observe(document.body, { childList: true, subtree: true, characterData: true });
  } catch (e) {}
  setInterval(soon, 1200);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', soon); else soon();
})();
