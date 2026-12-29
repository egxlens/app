/* راوت القناص — إضافة بحتة، صفر لمس للباكدج.
   السبب (٢٩ ديسمبر): التحويل الداخلي لشاشة القناص بيهنّج التاب — الضغط على زرار «القناص»
   من الرئيسية، وكذلك فتح التطبيق والعرض المحفوظ فيه tab=sniper. الصفحة بتبقى مش مستجيبة
   خلاص، فالعميل بيفتح التطبيق على شاشة معلّقة.
   الملف ده بيمنع الحالتين قبل ما يحصلوا، وبيوري شاشة قصيرة بدلها. */
(function () {
  'use strict';
  var KEY = 'egx_sniper_notice_v1';
  var want = false;

  function readJSON(store, k) {
    try { return JSON.parse(store.getItem(k) || 'null') || {}; } catch (e) { return {}; }
  }

  // ١) العرض المحفوظ: لو آخر تاب كان القناص، التطبيق بيقوم عليه ويهنّج من غير أي ضغطة.
  //    السكربت ده بيشتغل قبل app.js، فبنمسح العرض المحفوظ قبل ما يقراه.
  try {
    var v1 = readJSON(sessionStorage, 'egx_view_v1');
    if (v1.tab === 'sniper') {
      v1.tab = 'home'; v1.menu = true; v1.mp = null;
      sessionStorage.setItem('egx_view_v1', JSON.stringify(v1));
      want = true;
    }
    var v2 = readJSON(localStorage, 'egx_view_persist_v1');
    if (v2.tab === 'sniper') {
      v2.tab = 'home'; v2.menu = true; v2.mp = null;
      localStorage.setItem('egx_view_persist_v1', JSON.stringify(v2));
      want = true;
    }
  } catch (e) {}

  // ٢) الرابط: ?tab=sniper
  try {
    var q = new URLSearchParams(location.search);
    if (q.get('tab') === 'sniper') {
      want = true;
      q.set('tab', 'home');
      history.replaceState(null, '', location.pathname + '?' + q.toString() + location.hash);
    }
  } catch (e) {}

  function show() {
    if (document.getElementById('egx-sniper-note')) return;
    var d = document.createElement('div');
    d.id = 'egx-sniper-note';
    d.setAttribute('dir', 'rtl');
    d.style.cssText = 'position:fixed !important;inset:0;z-index:2147483000;visibility:visible !important;'
      + 'opacity:1 !important;display:flex !important;flex-direction:column;align-items:center;'
      + 'justify-content:center;gap:14px;padding:28px;text-align:center;background:#150e1f;color:#f7f5f9;'
      + 'font-family:Cairo,-apple-system,Tahoma,sans-serif';
    var t = document.createElement('div');
    t.textContent = 'القناص تحت صيانة النهاردة';
    t.style.cssText = 'font-size:19px;font-weight:800;line-height:1.6';
    var s = document.createElement('div');
    s.textContent = 'الفرص كلها موجودة في الكروت — نفس الأرقام ونفس الخطط.';
    s.style.cssText = 'font-size:13.5px;color:#b9a9d4;line-height:1.9;max-width:320px';
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = 'شوف الكروت';
    b.style.cssText = 'margin-top:6px;background:#ffd60a;color:#1b1226;border:0;border-radius:14px;'
      + 'padding:13px 26px;font-size:15px;font-weight:800;font-family:inherit;cursor:pointer';
    b.onclick = function () { d.remove(); location.assign('/app/?tab=home'); };
    d.appendChild(t); d.appendChild(s); d.appendChild(b);
    document.body.appendChild(d);
  }

  // ٣) الزرار: في طور الـcapture، قبل ما React يشوف الضغطة
  document.addEventListener('click', function (e) {
    var el = e.target;
    for (var i = 0; el && el !== document.body && i < 6; i++, el = el.parentElement) {
      if (el.tagName === 'BUTTON' || el.tagName === 'A') {
        var tx = (el.innerText || '').replace(/\s+/g, ' ').trim();
        // المطابقة بالاسم بالحرف — «القناص خطط الجلسة» شاشة تانية وممنوع تتقفل
        if (tx === 'القناص') {
          e.preventDefault(); e.stopPropagation();
          if (e.stopImmediatePropagation) e.stopImmediatePropagation();
          show(); return;
        }
      }
    }
  }, true);

  function boot() {
    if (!want) return;
    show();
    try {
      new MutationObserver(function () {
        if (want && !document.getElementById('egx-sniper-note')) show();
      }).observe(document.documentElement, { childList: true, subtree: true });
    } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
