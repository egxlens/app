/* 4.7.384 — لوحة «إعلانات سريعة»: كانت بتتفتح تحت شريط الحالة العلوي (z-index أعلى منها)
   فكان عنوان اللوحة وزرار الإقفال مستخبيين ومش بيتلمسوا. رفعنا اللوحة فوق الشريط.
   إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxAdsSheet) return; window.__egxAdsSheet = 1;
  var st = document.createElement('style');
  st.id = 'egx-sheet-css';
  st.textContent = '.egx-cu{z-index:100010!important}';
  function keep() {
    try { if (document.head && document.head.lastElementChild !== st) document.head.appendChild(st); } catch (e) {}
  }
  keep();
  try { setInterval(keep, 1500); } catch (e) {}
})();
