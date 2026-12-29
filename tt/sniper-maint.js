/* شاشة صيانة القناص — إضافة بحتة على مسار التجربة /app/tt/ فقط.
   سبب الوجود: فتح شاشة القناص في 4.7.353 بيهنّج التاب (حلقة في رسم الشاشة).
   الملف ده بيحوّل ?tab=sniper قبل ما التطبيق يقرا العنوان، وبيوقف أي ضغطة على «القناص»،
   وبيعرض شاشة قصيرة بدلها. مفيش أي لمس للباكدج. */
(function () {
  'use strict';
  var MSG = 'القناص تحت صيانة النهاردة';
  var SUB = 'الفرص كلها موجودة في الكروت — نفس الأرقام ونفس الخطط.';
  var BTN = 'شوف الكروت';
  var want = false;
  var KEY = 'sn_maint_v1';

  try {
    var q = new URLSearchParams(location.search);
    if (q.get('tab') === 'sniper') {
      sessionStorage.setItem(KEY, '1');
      q.set('tab', 'home');
      history.replaceState(null, '', location.pathname + '?' + q.toString() + location.hash);
    }
    if (sessionStorage.getItem(KEY) === '1') want = true;
  } catch (e) {}

  function show() {
    if (document.getElementById('sn-maint')) return;
    var d = document.createElement('div');
    d.id = 'sn-maint';
    d.setAttribute('dir', 'rtl');
    d.style.cssText = 'position:fixed !important;inset:0;z-index:2147483000;visibility:visible !important;opacity:1 !important;background:#150e1f;color:#f7f5f9;'
      + 'display:flex !important;flex-direction:column;align-items:center;justify-content:center;gap:14px;'
      + 'padding:28px;text-align:center;font-family:Cairo,-apple-system,Tahoma,sans-serif';
    var t = document.createElement('div');
    t.textContent = MSG;
    t.style.cssText = 'font-size:19px;font-weight:800;line-height:1.6';
    var s = document.createElement('div');
    s.textContent = SUB;
    s.style.cssText = 'font-size:13.5px;color:#b9a9d4;line-height:1.9;max-width:320px';
    var b = document.createElement('button');
    b.textContent = BTN;
    b.style.cssText = 'margin-top:6px;background:#ffd60a;color:#1b1226;border:0;border-radius:14px;'
      + 'padding:13px 26px;font-size:15px;font-weight:800;font-family:inherit;cursor:pointer';
    b.onclick = function () { try { sessionStorage.removeItem(KEY); } catch (e) {} d.remove(); location.href = '/app/tt/?tab=home'; };
    d.appendChild(t); d.appendChild(s); d.appendChild(b);
    document.body.appendChild(d);
  }

  document.addEventListener('click', function (e) {
    var el = e.target;
    for (var i = 0; el && el !== document.body && i < 6; i++, el = el.parentElement) {
      if (el.tagName === 'BUTTON' || el.tagName === 'A') {
        var tx = (el.innerText || '').replace(/\s+/g, ' ').trim();
        if (tx.indexOf('القناص') === 0) {
          e.preventDefault(); e.stopPropagation(); show(); return;
        }
      }
    }
  }, true);

  function boot() {
    if (!want) return;
    show();
    // لو التطبيق شال الشاشة أثناء إعادة الرسم، ترجع تظهر
    try {
      new MutationObserver(function () {
        if (want && !document.getElementById('sn-maint')) show();
      }).observe(document.documentElement, { childList: true, subtree: true });
    } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
