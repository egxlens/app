/* sym-guard — رمز فيه شرطة سفلية (حقوق/اكتتاب زي GTWL_r1) كان التطبيق بيشيل الشرطة
   فيبقى GTWLR1، مالوش وجود، فيطلع «مش رمز سهم في قائمة البورصة» أو سهم تاني خالص.
   الملف ده إضافة بحتة ومش بيلمس أي دالة في التطبيق:
   ١) بيحوّل طلب الرمز اللي فيه شرطة لرمزه الأصلي (اللي قبل الشرطة) لو الأصلي عنده بيانات،
      وبيوضح سطر واحد على الشاشة إن المعروض هو السهم الأصلي.
   ٢) لو مفيش بيانات لا للرمز ولا لأصله، بيكتب كارت «السهم مش متاح» بدل ما يعرض سهم غلط. */
(function () {
  'use strict';
  var REQ = '';          // الرمز اللي اتطلب فعلًا من اللينك
  var BASE = '';         // الرمز الأصلي بعد شيل الشرطة
  var RESOLVED = false;  // عرضنا الأصلي فعلًا

  function baseOf(sym) {
    var s = String(sym || '');
    var i = s.indexOf('_');
    if (i <= 0) return '';
    return s.slice(0, i).toUpperCase();
  }

  function reqSym() {
    try {
      var q = new URLSearchParams(location.search);
      var s = q.get('s') || '';
      if (!s) {
        var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
        s = String(v.sym || '');
      }
      return String(s || '').trim();
    } catch (e) { return ''; }
  }

  // ١) قبل ما التطبيق يقرا الرمز: حوّل الرمز اللي فيه شرطة لأصله في اللينك نفسه
  REQ = reqSym();
  BASE = baseOf(REQ);
  if (BASE) {
    try {
      var q = new URLSearchParams(location.search);
      if (q.get('s')) {
        q.set('s', BASE);
        history.replaceState(null, '', location.pathname + '?' + q.toString() + location.hash);
      }
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      if (String(v.sym || '').toUpperCase() === REQ.toUpperCase()) {
        v.sym = BASE;
        sessionStorage.setItem('egx_view_v1', JSON.stringify(v));
      }
    } catch (e) {}
  }

  function snapData() {
    try { return window.__EGX_SNAPD || window.SNAPD || null; } catch (e) { return null; }
  }

  function hasData(sym) {
    var d = snapData();
    var px = (d && d.EGX_SNAPSHOT_PRICES) || null;
    if (!px) return null;                       // لسه ماوصلناش
    return !!px[sym] || !!px[String(sym).replace(/_/g, '')] || !!px[baseOf(sym)];
  }

  function card(kind, sym) {
    var pane = document.querySelector('.egx-pane');
    if (!pane) return;
    var id = 'egx-sym-' + kind;
    var old = document.querySelector('#' + id);
    if (old) return;
    var box = document.createElement('div');
    box.id = id;
    box.setAttribute('dir', 'rtl');
    box.style.cssText = 'margin:12px;padding:14px 16px;border-radius:16px;background:rgba(255,255,255,.05);'
      + 'border:1px solid rgba(180,150,255,.28);font-size:13.5px;line-height:1.75;text-align:center';
    var t = document.createElement('div');
    t.style.cssText = 'font-weight:800;font-size:15px;margin-bottom:3px';
    var s = document.createElement('div');
    s.style.cssText = 'opacity:.78;font-size:12.5px';
    if (kind === 'na') {
      t.textContent = 'السهم مش متاح';
      s.textContent = 'الرمز ' + sym + ' مفيش له بيانات في آخر جلسة.';
    } else {
      t.textContent = 'المعروض: سهم ' + BASE;
      s.textContent = 'الرمز ' + REQ + ' حقوق على سهم ' + BASE + ' — البيانات المعروضة للسهم الأصلي.';
    }
    box.appendChild(t);
    box.appendChild(s);
    pane.insertBefore(box, pane.firstChild);
  }

  function check() {
    if (!REQ) return;
    var has = hasData(REQ);
    if (has === null) return;
    if (has) {
      if (BASE) { RESOLVED = true; card('base', REQ); }
      return;
    }
    card('na', REQ);
  }

  function boot() {
    var n = 0;
    var t = setInterval(function () {
      n++;
      check();
      if (n > 30) clearInterval(t);
    }, 500);
    try {
      window.addEventListener('hashchange', function () { setTimeout(check, 500); });
    } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
