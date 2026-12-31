/* 4.7.339 — سطر الطمأنة تحت خطوات الخروج في شيت «خطة الخروج» الداخلي.
   إضافة بس: ملف مستقل بيحط نفس السطر اللي على صفحة الزوار، بنفس الحرف،
   قبل سطر «تعليمي، مش توصية» — بخط صغير بلون هادي، مش تحذير.
   مفيش أي لمس لـ exit.js ولا لأي دالة موجودة. */
(function () {
  'use strict';
  var TXT = 'السوق متذبذب — لو بعت والسعر طلع أو نزل بعدها، متندمش. القرار الصح إنك مشيت على خطتك.';
  var CSSID = 'egxNoteCss';

  function css() {
    if (document.getElementById(CSSID)) return;
    var s = document.createElement('style'); s.id = CSSID;
    s.textContent = '#egxex .egxex-calm{font-size:11.5px;line-height:1.85;color:#b9a9d4;'
      + 'margin:10px 6px 0;text-align:center;font-weight:600;direction:rtl}';
    document.head.appendChild(s);
  }

  function paint() {
    var wrap = document.querySelector('#egxex .wrap');
    if (!wrap) return;
    if (wrap.querySelector('.egxex-calm')) return;
    var d = document.createElement('div');
    d.className = 'egxex-calm';
    d.textContent = TXT;
    var foot = wrap.querySelector('.foot');
    if (foot && foot.parentNode === wrap) wrap.insertBefore(d, foot);
    else wrap.appendChild(d);
  }

  function boot() {
    css();
    try {
      var mo = new MutationObserver(function () { paint(); });
      mo.observe(document.body, { childList: true, subtree: true });
    } catch (e) {}
    setTimeout(paint, 1500); setTimeout(paint, 4000); setTimeout(paint, 9000);
    paint();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
