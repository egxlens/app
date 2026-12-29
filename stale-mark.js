/* stale-mark — سهم ما تداولش الجلسة دي (أو شمعته مستحيلة) بيفضل في التطبيق بآخر إغلاق سليم،
   مع علامة تقول آخر يوم اتداول فيه. إضافة بحتة: مفيش لمس لأي دالة في التطبيق. */
(function () {
  'use strict';
  var AR_M = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  var AR_NUM = { '0': '٠', '1': '١', '2': '٢', '3': '٣', '4': '٤', '5': '٥', '6': '٦', '7': '٧', '8': '٨', '9': '٩' };

  function ar(s) {
    return String(s).replace(/[0-9]/g, function (d) { return AR_NUM[d]; });
  }

  function label(ds) {
    try {
      var p = String(ds).split('-').map(Number);
      return ar(p[2]) + ' ' + AR_M[p[1] - 1];
    } catch (e) { return ds; }
  }

  function snap() {
    try { return window.__EGX_SNAPD || window.SNAPD || null; } catch (e) { return null; }
  }

  function currentSym() {
    try {
      var q = new URLSearchParams(location.search);
      var s = q.get('s');
      if (s) return String(s).toUpperCase();
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      return String(v.sym || '').toUpperCase();
    } catch (e) { return ''; }
  }

  function staleRow(sym) {
    var d = snap();
    var px = (d && d.EGX_SNAPSHOT_PRICES) || null;
    if (!px) return null;
    var row = px[sym] || px[String(sym).replace(/_/g, '')] || null;
    if (!row) return null;
    var sess = String((d && d.SNIPER_LAST_DATE) || '').slice(0, 10);
    var ltd = String(row.lastTradeDate || '').slice(0, 10);
    if (row.stale || (sess && ltd && ltd < sess)) return { row: row, last: ltd || row.lastValidDate, session: sess };
    return null;
  }

  function show(info) {
    var id = 'egx-stale-mark';
    var old = document.getElementById(id);
    if (!info) { if (old) old.remove(); return; }
    if (old) old.remove();
    var box = document.createElement('div');
    box.id = id;
    box.setAttribute('dir', 'rtl');
    box.style.cssText = 'position:fixed;left:10px;right:10px;bottom:76px;z-index:99998;'
      + 'padding:10px 14px;border-radius:14px;background:rgba(40,24,10,.96);'
      + 'border:1px solid rgba(227,185,91,.45);box-shadow:0 10px 26px rgba(0,0,0,.45);'
      + 'font-size:12.5px;line-height:1.7;text-align:center;color:#f6e7c4';
    var t = document.createElement('div');
    t.style.cssText = 'font-weight:800;font-size:13.5px';
    t.textContent = 'آخر تداول: ' + label(info.last) + ' — ما تداولش الجلسة دي';
    var s = document.createElement('div');
    s.style.cssText = 'opacity:.78;font-size:11.5px;margin-top:1px';
    s.textContent = 'السعر المعروض هو آخر إغلاق سليم. السهم مش داخل في كروت ولا خطط لحد ما تيجي جلسة بشمعة سليمة.';
    box.appendChild(t);
    box.appendChild(s);
    document.body.appendChild(box);
  }

  // التسمية اللي جنب السعر بتقول «إغلاق ٢٩ ديسمبر» والسعر إغلاق ٢٨ — بنصححها لآخر تداول فعلي
  function fixLabels(info) {
    if (!info || !info.last) return;
    var want = 'آخر إغلاق ' + label(info.last);
    var re = /^إغلاق\s+\S+\s+\S+$/;
    var pane = document.querySelector('.egx-pane');
    if (!pane) return;
    var walk = document.createTreeWalker(pane, NodeFilter.SHOW_TEXT, null);
    var n;
    while ((n = walk.nextNode())) {
      var t = (n.nodeValue || '').trim();
      if (re.test(t) && t !== want) n.nodeValue = want;
    }
  }

  function check() {
    var sym = currentSym();
    if (!sym) { show(null); return; }
    var info = staleRow(sym);
    show(info);
    fixLabels(info);
  }

  function boot() {
    var n = 0;
    var t = setInterval(function () { n++; check(); if (n > 30) clearInterval(t); }, 500);
    try { window.addEventListener('hashchange', function () { setTimeout(check, 500); }); } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
