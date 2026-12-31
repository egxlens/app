/* رسالة الدخول المثبتة على شاشة الدخول — إضافة بس: مفيش تعديل على أي شاشة أو دالة موجودة.
   بتتحط جوّه كارت الدخول فوق الخانات، وبتفضل موجودة مع أي تحديث. النص من صاحب التطبيق. */
(function () {
  'use strict';
  if (window.__egxLoginNote) return;
  window.__egxLoginNote = true;

  var TITLE = 'مشترك جديد؟ الدخول خطوتين وبس';
  var L1 = '١ — اسم المستخدم: رقمك اللي اشتركت بيه، من غير +';
  var L2 = '٢ — المفتاح: الكود اللي وصلك، انسخه وألصقه زي ما هو';
  var FOOT = 'لو ظهرت رسالة خطأ، ابعت صورة الشاشة على تليجرام وأنا معاك. مفيش حد هيتقفل بره.';

  function css() {
    if (document.getElementById('egxln-css')) return;
    var s = document.createElement('style');
    s.id = 'egxln-css';
    s.textContent = ''
      + 'body #egxLoginNote{display:block;margin:8px 0 10px;padding:10px 12px;border:1px solid rgba(255,255,255,.14);border-radius:12px;background:rgba(255,255,255,.05);text-align:start}'
      + 'body #egxLoginNote b{display:block;font-size:13px;font-weight:800;color:#ffd84a;margin-bottom:6px;line-height:1.5}'
      + 'body #egxLoginNote span{display:block;font-size:12px;color:#f2eefb;line-height:1.75}'
      + 'body #egxLoginNote i{display:block;font-style:normal;font-size:11px;color:#b9a9d6;margin-top:6px;line-height:1.6}';
    document.head.appendChild(s);
  }

  function mount() {
    var card = document.querySelector('.egx-gate-card');
    if (!card) return;
    if (document.getElementById('egxLoginNote')) return;
    css();
    var box = document.createElement('div');
    box.id = 'egxLoginNote';
    var b = document.createElement('b');
    b.textContent = TITLE;
    box.appendChild(b);
    var s1 = document.createElement('span'); s1.textContent = L1; box.appendChild(s1);
    var s2 = document.createElement('span'); s2.textContent = L2; box.appendChild(s2);
    var f = document.createElement('i'); f.textContent = FOOT; box.appendChild(f);
    var title = card.querySelector('b');
    if (title && title.parentNode === card) card.insertBefore(box, title.nextSibling);
    else card.insertBefore(box, card.firstChild);
  }

  setInterval(mount, 700);
  document.addEventListener('DOMContentLoaded', mount);
})();
