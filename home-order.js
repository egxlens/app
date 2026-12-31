/* 31 Dec 2026 2:32am (أحمد): ترتيب الرئيسية من فوق لتحت:
   ١) اللوجو + «محو أمية المتداولين» + السطر الصغير + عدد المشتركين
   ٢) أكثر الأسهم ارتفاعاً/انخفاضاً
   ٣) «السيولة راحت فين»
   ٤) «نشاط الأسهم المعروضة في التطبيق» تحت خالص
   الباقي بيفضل بترتيبه بعد السيولة وقبل النشاط. مفيش أي كتابة إلا لو الترتيب مختلف
   فعلاً (بنقارن التوقيع الأول) — مفيش رعشة ومفيش إعادة ترتيب كل تِك. */
;(function () {
  'use strict';
  function t(e) { return (e.textContent || '').replace(/\s+/g, ' '); }
  function has(e, s) { return e && t(e).indexOf(s) >= 0; }
  function build() {
    var box = document.querySelector('.egx-home');
    if (!box) return;
    var kids = [].slice.call(box.children);
    if (kids.length < 6) return;
    var logo = box.querySelector('.egx-home-logo');
    var h1 = box.querySelector('.egx-home-t');
    var sub = box.querySelector('.egx-home-s');
    var pill = box.querySelector('.egx-subs-pill');
    var mv = box.querySelector('.egx-mv') || kids.filter(function (k) { return /أكثر الأسهم|أكتر الأسهم/.test(t(k)); })[0];
    var prevs = kids.filter(function (k) { return k.classList && k.classList.contains('egx-prev'); });
    var liq = prevs.filter(function (k) { return has(k, 'السيولة'); })[0];
    var act = prevs.filter(function (k) { return has(k, 'نشاط الأسهم'); })[0];
    var head = [logo, h1, sub, pill].filter(Boolean);
    var want = head.concat([mv, liq].filter(Boolean));
    if (want.length < 3) return;                       /* مش لاقي العناصر: مفيش أي تغيير */
    var rest = kids.filter(function (k) { return want.indexOf(k) < 0 && k !== act; });
    want = want.concat(rest);
    if (act) want.push(act);
    var sig = want.map(function (e) { return kids.indexOf(e); }).join(',');
    if (box.getAttribute('data-ord') === sig && kids[0] === want[0]) return;
    var same = want.every(function (e, i) { return kids[i] === e; });
    if (same) { box.setAttribute('data-ord', sig); return; }
    for (var i = 0; i < want.length; i++) box.appendChild(want[i]);
    box.setAttribute('data-ord', sig);
  }
  setInterval(build, 1500);
  if (document.readyState !== 'loading') setTimeout(build, 1000);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 1000); });
})();
