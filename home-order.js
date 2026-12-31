/* 31 Dec 2026 2:34am (أحمد): ترتيب الرئيسية — بالـCSS `order` مش بنقل عناصر.
   السبب: الرئيسية بتترسم بـReact، وأي نقل في الـDOM بيترجع في الرسمة اللي بعدها.
   الـ`order` بيفضل مظبوط لأنه مش جزء من رسم React.
   الترتيب: اللوجو + الاسم + السطر الصغير + عدد المشتركين ← أكثر الأسهم ← السيولة ←
   (باقي الرئيسية زي ما هو) ← نشاط الأسهم تحت خالص.
   كل كتابة محروسة: مفيش أي تغيير لو القيمة أصلاً صح. */
;(function () {
  'use strict';
  var CSS_ID = 'egx-ord-css';
  function css() {
    if (document.getElementById(CSS_ID)) return;
    var c = document.createElement('style'); c.id = CSS_ID;
    c.textContent = '.egx-home{display:flex;flex-direction:column}';
    (document.head || document.documentElement).appendChild(c);
  }
  function put(el, n) {
    if (!el) return;
    var v = String(n);
    if (el.style.order !== v) el.style.order = v;
  }
  function build() {
    var box = document.querySelector('.egx-home');
    if (!box) return;
    var kids = [].slice.call(box.children);
    if (kids.length < 6) return;
    css();
    var txt = function (e) { return (e.textContent || '').replace(/\s+/g, ' '); };
    put(box.querySelector('.egx-home-logo'), -10);
    put(box.querySelector('.egx-home-t'), -9);
    put(box.querySelector('.egx-home-s'), -8);
    put(box.querySelector('.egx-subs-pill'), -7);
    put(box.querySelector('.egx-mv'), -6);
    var prevs = kids.filter(function (k) { return k.classList && k.classList.contains('egx-prev'); });
    var liq = prevs.filter(function (k) { return txt(k).indexOf('السيولة') >= 0; })[0];
    var act = prevs.filter(function (k) { return txt(k).indexOf('نشاط الأسهم') >= 0; })[0];
    put(liq, -5);
    put(act, 100);
  }
  setInterval(build, 800);
  if (document.readyState !== 'loading') setTimeout(build, 600);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 600); });
})();
