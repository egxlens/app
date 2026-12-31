/* 31 Dec 2026 2:40am (أحمد): الريفريش جوه جلسة يفضل على نفس الصفحة:
   - الفتح الجديد (تاب جديد / بعد قفل التاب) = الرئيسية.
   - الريفريش وانت في السوق = السوق، وانت في صفحة سهم = نفس السهم.
   بنسجّل الشاشة المفتوحة من الطبقة (egxd) في sessionStorage، وبنعيد فتحها بعد التحميل
   بنفس زرار الشريط بتاعها (مش بتحويل ولا reload زيادة).
   ممنوع أي reload تلقائي وسط الجلسة. */
;(function () {
  'use strict';
  var K = 'egxd_scr_v1';
  var BAR = { market: 'market', inv: 'wallet' };
  function set(v) { try { sessionStorage.setItem(K, v); } catch (e) {} }
  function clear() { try { sessionStorage.removeItem(K); } catch (e) {} }
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest ? e.target.closest('[data-bar],[data-go]') : null;
    if (!b) return;
    var k = b.getAttribute('data-bar') || b.getAttribute('data-go');
    if (k === 'back' || k === 'home') { clear(); return; }
    if (k === 'wallet') { set('inv'); return; }
    if (k === 'market' || k === 'spec') { set('market'); return; }
    if (k === 'inv') { set('inv'); return; }
  }, true);
  function boot() {
    var v = null; try { v = sessionStorage.getItem(K); } catch (e) {}
    /* تنظيف: لو إحنا على الرئيسية مفيش داعي لسهم في الرابط */
    try {
      var view = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      if (!v && view.tab === 'home' && !view.sym) {
        var u = new URL(location.href);
        if (u.searchParams.get('s')) { u.searchParams.delete('s'); history.replaceState(null, '', u.toString()); }
      }
    } catch (e) {}
    if (!v) return;
    /* 31 Dec 2026 3:10am (أحمد): لو المستخدم دوس على سهم وفتح صفحة السهم، ممنوع نعيد فتح
       طبقة السوق/المحفظة فوقها — ده كان بيخلي الدوسة تحس إنها مش بتدخل السهم. */
    try {
      var vw = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      if (vw.tab === 'chart' && vw.sym) { clear(); return; }
    } catch (e) {}
    var bar = BAR[v] || v;
    var b = document.querySelector('[data-bar="' + bar + '"]');
    if (b) { try { b.click(); } catch (e) {} }
  }
  if (document.readyState !== 'loading') setTimeout(boot, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(boot, 900); });
})();
