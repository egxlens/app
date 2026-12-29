/* 4.7.349 — تصحيح كلام ناقص في شيت «خطة الخروج».
   إضافة بس: ملف مستقل، مفيش أي لمس لـ exit.js ولا لأي دالة موجودة.
   لو المتوسط مكتوب وعدد الأسهم ناقص (أو العكس)، الشيت كان بيقول
   «اكتب متوسط الشراء وعدد الأسهم فوق» — بنخليه يقول الناقص بس. */
(function () {
  'use strict';
  var OLD = 'اكتب متوسط الشراء وعدد الأسهم فوق';
  var TAIL = '، وهنجهزلك خطوات الخروج بالأرقام.';

  function val(id) {
    var e = document.getElementById(id);
    if (!e) return null;
    var n = Number(e.value);
    return (isFinite(n) && n > 0) ? n : null;
  }

  function fix() {
    var box = document.getElementById('egxex');
    if (!box) return;
    var a = val('egxexA'), s = val('egxexS');
    if (a && s) return;
    var want = (a ? 'اكتب عدد الأسهم فوق' : (s ? 'اكتب متوسط الشراء فوق' : OLD)) + TAIL;
    var nodes = box.querySelectorAll('span,div,p');
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      if (el.children.length) continue;
      var t = (el.textContent || '').trim();
      if (t.indexOf(OLD) === 0 && t !== want) el.textContent = want;
    }
  }

  function boot() {
    try {
      var mo = new MutationObserver(function () { fix(); });
      mo.observe(document.body, { childList: true, subtree: true, characterData: true });
    } catch (e) {}
    document.addEventListener('input', function () { setTimeout(fix, 60); }, true);
    document.addEventListener('click', function () { setTimeout(fix, 80); }, true);
    setInterval(fix, 1200);
    fix();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
