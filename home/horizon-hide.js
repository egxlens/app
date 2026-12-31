/* 4.7.347 — تبويبات مدة الصفقة (مضاربة / متوسط الأجل / استثمار) مخفية لحد ما يبقى لكل أفق
   أرقامه الحقيقية. إضافة بس: ملف مستقل بيخفي الشريط، ومش بيلمس أي حساب —
   الأرقام الظاهرة هي أرقام خطة السهم (CARDS) زي ما هي. */
(function () {
  'use strict';
  var ID = 'egxHzHide';
  function css() {
    if (document.getElementById(ID)) return;
    var s = document.createElement('style'); s.id = ID;
    s.textContent = '.egx-hz{display:none!important}'
      + '.egx-rr-toggle[aria-label*="مدة الصفقة"]{display:none!important}';
    document.head.appendChild(s);
  }
  function boot() { css(); setTimeout(css, 1500); setTimeout(css, 5000); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
