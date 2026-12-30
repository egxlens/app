/* 4.7.388 — شاشة السهم: صندوق «السعر والدخول» الأخضر بيتشال بالكامل.
   فضل سطر واحد بس للدخول والإغلاق، والأهداف (هدف 1 / هدف 2 / الوقف) زي ما هي.
   الأرقام بتتقري مرة واحدة لكل سهم وبتتجمّد، فمفيش أي حاجة بتتحسب تاني والشاشة مفتوحة.
   إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxEntryLine) return; window.__egxEntryLine = 1;
  var st = document.createElement('style');
  st.id = 'egx-entryline-css';
  st.textContent = '#egx-entryline{display:none!important}' +
    '#egx-entry1{display:flex;gap:8px;justify-content:center;align-items:baseline;margin:2px 0 8px;padding:0;' +
    'background:none;border:0;font-size:12.5px;color:#9db8d6;direction:rtl}' +
    '#egx-entry1 b{font-size:14px;color:#eaf3ff;font-weight:700;margin-inline-start:4px}' +
    '#egx-entry1 i{font-style:normal;opacity:.45;margin:0 2px}';
  function keep() {
    try { if (document.head && document.head.lastElementChild !== st) document.head.appendChild(st); } catch (e) {}
  }
  keep();
  function read() {
    try {
      var src = document.querySelector('#egx-entryline .egx-entryline');
      if (!src) return null;
      var t = (src.textContent || '').replace(/[\u2066-\u2069]/g, '');
      var e = t.match(/الدخول\s*([\d.,]+)/), c = t.match(/إغلاق\s*([\d.,]+)/);
      if (!e || !c) return null;
      return { entry: e[1], close: c[1] };
    } catch (x) { return null; }
  }
  function paint() {
    keep();
    try {
      var box = document.getElementById('egx-entryline');
      if (!box) return;
      var sym = '';
      try { sym = new URL(location.href).searchParams.get('s') || ''; } catch (e) {}
      if (window.__egxEntrySym !== sym) { window.__egxEntrySym = sym; window.__egxEntryVals = read(); }
      var v = window.__egxEntryVals;
      if (!v) return;
      var line = document.getElementById('egx-entry1');
      if (!line) { line = document.createElement('div'); line.id = 'egx-entry1'; }
      /* 30 Dec 2026 11:43pm (أحمد): الدخول يبان نطاق من zone المخزّن، مش رقم واحد. */
      var zl = null, zh = null;
      try {
        var S = window.__EGX_SNAPD || {};
        var cc = (S.CARDS || {})[sym];
        if (cc && cc.zone && cc.zone.length === 2 && isFinite(Number(cc.zone[0])) && isFinite(Number(cc.zone[1]))) {
          zl = Number(cc.zone[0]); zh = Number(cc.zone[1]);
        }
      } catch (e) {}
      var fnum = function(x) { var n = Number(x); return String(n >= 1 ? (Math.round(n * 100) / 100) : (Math.round(n * 1000) / 1000)); };
      var entryTxt = (zl != null && zh != null) ? (fnum(zl) + ' \u2013 ' + fnum(zh)) : v.entry;
      var html = '<span>\u062f\u062e\u0648\u0644 <b>' + entryTxt + '</b></span><i>\u00b7</i><span>\u0625\u063a\u0644\u0627\u0642 <b>' + v.close + '</b></span>';
      if (line.innerHTML !== html) line.innerHTML = html;
      var tgt = document.getElementById('egx-targets');
      var anchor = (tgt && tgt.parentNode === box.parentNode) ? tgt : box.nextSibling;
      /* 30 Dec 2026 11:37pm: كان بيعيد إدخال السطر كل ٩٠٠ مللي لأنه بيتخانق مع
         stock-targets.js على نفس المكان → رعشة. بننقل بس لو مكانه مش صح فعلًا. */
      if (box.parentNode && anchor && anchor !== line && line.nextSibling !== anchor) box.parentNode.insertBefore(line, anchor);
    } catch (x) {}
  }
  function boot() { paint(); try { setInterval(paint, 900); } catch (e) {} }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
