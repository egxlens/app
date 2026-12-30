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
    '#egx-entry1{display:flex;gap:10px;justify-content:center;align-items:center;margin:2px 0 10px;padding:9px 12px;' +
    'border:1px solid rgba(120,190,255,.26);border-radius:12px;background:rgba(28,58,105,.32);' +
    'font-size:13px;color:#d7e9ff;direction:rtl}' +
    '#egx-entry1 b{font-size:15px;color:#fff;font-weight:700;margin-inline-start:5px}' +
    '#egx-entry1 i{font-style:normal;opacity:.5}';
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
      var html = '<span>الدخول <b>' + v.entry + '</b></span><i>·</i><span>إغلاق <b>' + v.close + '</b></span>';
      if (line.innerHTML !== html) line.innerHTML = html;
      if (box.nextElementSibling !== line && box.parentNode) box.parentNode.insertBefore(line, box.nextSibling);
    } catch (x) {}
  }
  function boot() { paint(); try { setInterval(paint, 900); } catch (e) {} }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
