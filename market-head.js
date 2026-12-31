/* 31 Dec 2026 2:14am (أحمد): ترتيب صفحة السوق:
   «فرص القناص» (منورة) ← الشباك ← خط فاصل ← «أسهم السوق» ← البحث ← الكروت.
   الملف ده مسؤول عن الخط الفاصل وعنوان «أسهم السوق» بس. مفيش أي حساب بيانات هنا،
   ومفيش أي كتابة إلا لو العنصر مش موجود أو ترتيبه اتغير. */
;(function () {
  'use strict';
  function css() {
    if (document.getElementById('egx-mkhead-css')) return;
    var c = document.createElement('style'); c.id = 'egx-mkhead-css';
    c.textContent =
      '#egx-mk-div{height:1px;margin:12px 2px 0;border:0;direction:rtl;' +
      'background:linear-gradient(90deg,rgba(255,216,74,0) 0%,rgba(255,216,74,.55) 18%,rgba(255,255,255,.30) 50%,rgba(255,216,74,.55) 82%,rgba(255,216,74,0) 100%);' +
      'box-shadow:0 0 10px rgba(255,216,74,.22)}' +
      '#egx-mk-head{display:block;font-size:16px;font-weight:900;line-height:1.4;color:#EAF0FF;' +
      'margin:14px 2px 6px;direction:rtl;letter-spacing:0}' +
      '#egx-mk-head::after{content:"";display:block;height:2px;width:46px;margin-top:6px;border-radius:2px;' +
      'background:linear-gradient(90deg,#FFD84A,rgba(255,216,74,0))}';
    (document.head || document.documentElement).appendChild(c);
  }
  function build() {
    var scr = document.querySelector('.egxd-scr[data-scr="market"]');
    if (!scr) return;
    var strip = document.getElementById('egx-mstrip');
    var div = document.getElementById('egx-mk-div');
    var head = document.getElementById('egx-mk-head');
    var need = false;
    if (!div) { div = document.createElement('div'); div.id = 'egx-mk-div'; need = true; }
    if (!head) { head = document.createElement('h2'); head.id = 'egx-mk-head'; need = true; }
    var ht = 'أسهم السوق';
    if (head.textContent !== ht) head.textContent = ht;
    /* المكان المطلوب: بعد الشباك على طول (أو أول الصفحة لو الشباك مش موجود) */
    /* 31 Dec 2026 3:22am: الفحص كان بيحسب «اللي بعد الشباك» غلط، فكان بيشيل ويعيد
       إضافة الخط والعنوان كل دورة (رعشة). الصح: الخط بعد الشباك، والعنوان بعد الخط. */
    var okOrder = (div.parentNode === scr) && (head.parentNode === scr) &&
      (strip ? (strip.nextSibling === div) : (scr.firstChild === div)) &&
      (div.nextSibling === head);
    if (!okOrder) {
      css();
      if (div.parentNode) div.parentNode.removeChild(div);
      if (head.parentNode) head.parentNode.removeChild(head);
      if (strip && strip.parentNode === scr) {
        if (strip.nextSibling) scr.insertBefore(div, strip.nextSibling); else scr.appendChild(div);
        scr.insertBefore(head, div.nextSibling);
      } else {
        scr.insertBefore(head, scr.firstChild);
        scr.insertBefore(div, head);
      }
    } else if (!document.getElementById('egx-mkhead-css')) {
      css();
    }
  }
  setInterval(build, 1200);
  if (document.readyState !== 'loading') setTimeout(build, 700);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 700); });
})();
