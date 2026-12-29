/* حماية فتح التطبيق — إضافة بحتة، صفر لمس للباكدج.
   ٢٩ ديسمبر: لو العرض المحفوظ آخر تاب فيه كان «القناص»، التطبيق بيقوم عليه ويهنّج
   من غير أي ضغطة. الملف ده بيرجّع العرض المحفوظ للرئيسية قبل ما app.js يقراه.
   مفيش أي اعتراض على الزرار ولا شاشة صيانة — زرار القناص زي ما كان بالظبط. */
(function () {
  'use strict';
  function fix(store, key) {
    try {
      var v = JSON.parse(store.getItem(key) || 'null');
      if (v && v.tab === 'sniper') {
        v.tab = 'home'; v.menu = true; v.mp = null;
        store.setItem(key, JSON.stringify(v));
      }
    } catch (e) {}
  }
  fix(sessionStorage, 'egx_view_v1');
  fix(localStorage, 'egx_view_persist_v1');
})();
