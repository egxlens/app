/* 31 Dec 2026 2:29am (أحمد): ترتيب الرئيسية من فوق لتحت:
   ١) اللوجو + «محو أمية المتداولين» + السطر الصغير + عدد المشتركين
   ٢) أكثر الأسهم ارتفاعاً/انخفاضاً
   ٣) «السيولة راحت فين»
   ٤) «نشاط الأسهم الموزعة في التطبيق» تحت خالص
   بنعيد ترتيب العناصر اللي بنعرفها بالنص/الكلاس بس، وباقي العناصر مكانها مايتغيّرش.
   مفيش أي كتابة إلا لو الترتيب مختلف فعلاً (مفيش رعشة). */
;(function () {
  'use strict';
  function txt(e) { return (e.textContent || '').replace(/\s+/g, ' '); }
  function rank(e) {
    var t = txt(e);
    if (e.querySelector && e.querySelector('.egx-home-t')) return 1;
    if (/محو أمية المتداولين/.test(t) && t.length < 120) return 1;
    if (/أكتر الأسهم|أكثر الأسهم|اكثر الاسهم|الرابحين|الخاسرين|أعلى ارتفاع|أعلى انخفاض/.test(t)) return 2;
    if (/السيولة/.test(t)) return 3;
    if (/نشاط الأسهم/.test(t)) return 4;
    return 0;
  }
  function container() {
    var t = document.querySelector('.egx-home-t');
    if (!t) return null;
    var root = document.getElementById('root') || document.body;
    var e = t;
    while (e && e.parentNode && e.parentNode !== root) e = e.parentNode;
    return (e && e.parentNode === root && e.children && e.children.length > 3) ? e : null;
  }
  function apply() {
    var box = container();
    if (!box) return;
    var kids = [].slice.call(box.children);
    var ranked = kids.filter(function (k) { return rank(k) > 0; });
    if (ranked.length < 2) return;
    var order = ranked.slice().sort(function (a, b) { return rank(a) - rank(b); });
    var same = order.every(function (n, i) { return n === ranked[i]; });
    if (same) return;
    var marks = ranked.map(function (n) {
      var m = document.createComment('egx-ord');
      box.replaceChild(m, n);
      return m;
    });
    order.forEach(function (n, i) { box.replaceChild(n, marks[i]); });
  }
  setInterval(apply, 1500);
  if (document.readyState !== 'loading') setTimeout(apply, 1000);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(apply, 1000); });
})();
