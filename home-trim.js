/* 31 Dec 2026 2:25am (أحمد): تخفيف الرئيسية — ٣ حاجات اتشالوا من الشاشة والداتا بتاعتهم
   محفوظة زي ما هي (مفيش أي حذف):
   ١) عنوان «القناص» الكبير + سهم الرجوع اللي جنبه (العنوان مكرر مع «فرص القناص» فوقه).
   ٢) خانة البحث «ابحث عن سهم أو اسم شركة» وزرار «عرض» (البحث مكانه صفحة السوق).
   ٣) سطر «أسهم استثمارية · ٩ أسهم · أفق شموع» (#egxInvBar).
   كل ده إخفاء في الواجهة بس، ومحدش بيلمس البيانات. */
;(function () {
  'use strict';
  function css() {
    if (document.getElementById('egx-trim-css')) return;
    var c = document.createElement('style'); c.id = 'egx-trim-css';
    c.textContent =
      '.egx-search.egx-hsearch{display:none!important}' +
      '#egxInvBar{display:none!important}' +
      /* 31 Dec 2026 3:19am (أحمد): مدخل القناص لازم يبان في الرئيسية — الصف اللي فيه
         «القناص / الطياري» كان مخفي من التطبيق نفسه. بنظهره ونحطه تحت المدرج/الأكثر تحركًا. */
      '.egx-home-row{display:flex!important;order:-4!important;gap:8px;margin:10px 10px 4px;direction:rtl}' +
      '.egx-home-row button{flex:1 1 0;font-family:inherit;font-size:13px;font-weight:900;padding:11px 8px;' +
      'border-radius:14px;cursor:pointer;color:#1A0B34;background:linear-gradient(180deg,#FFD84A,#E9B949);' +
      'border:1px solid #FFD84A;box-shadow:0 0 12px rgba(255,216,74,.35)}' +
      '#egxdTitle{display:none!important}' +          /* العنوان الكبير — سهم الرجوع بس */
      '#egxdBack{width:30px!important;height:30px!important;padding:0!important;font-size:15px!important}';
    (document.head || document.documentElement).appendChild(c);
  }
  function hideReviewButtons() {
    /* زرار «عرض» اللي جنب خانة البحث */
    var bs = document.querySelectorAll('.egx-app button, .egx-app form button');
    for (var i = 0; i < bs.length; i++) {
      var b = bs[i];
      var t = (b.textContent || '').replace(/\s+/g, ' ').trim();
      if (t === 'عرض' && b.style.display !== 'none') b.style.display = 'none';
      /* 31 Dec 2026 3:17am (أحمد): كارت «سهم · تحليل فوري» بيتشال من الرئيسية (موجود في السوق) */
      if (t.indexOf('تحليل فوري') >= 0 && b.style.display !== 'none') b.style.display = 'none';
    }
  }
  function build() { css(); hideReviewButtons(); }
  setInterval(build, 1500);
  if (document.readyState !== 'loading') setTimeout(build, 800);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 800); });
})();
