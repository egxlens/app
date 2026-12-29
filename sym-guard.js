/* sym-guard — رمز فيه شرطة سفلية (حقوق/اكتتاب زي DEIN_R1) كان بيطلب من المصدر
   باسم مش موجود، فالسهم يطلع من غير شارت ومن غير سعر. الملف ده إضافة بحتة:
   بيحوّل طلب الرمز للرمز الأصلي اللي قبل الشرطة، ولو الرمز مش عندنا خالص
   بيكتب على الشاشة «السهم مش متاح» بدل شاشة فاضية. مش بيلمس أي دالة في التطبيق. */
(function () {
  'use strict';
  var BASE_OF = {};            // DEIN_R1 -> DEIN
  var MISSING = {};            // sym -> 1 once we know the source has nothing

  function baseOf(sym) {
    var s = String(sym || '');
    var i = s.indexOf('_');
    if (i <= 0) return null;
    return s.slice(0, i);
  }

  function remember(sym) {
    var b = baseOf(sym);
    if (b) BASE_OF[sym] = b;
    return b;
  }

  // ١) أي طلب للسعر أو الشارت بيروح للمصدر بالرمز الأصلي
  function fixUrl(u) {
    try {
      var s = String(u || '');
      if (s.indexOf('_') < 0) return u;
      var out = s.replace(/([A-Za-z0-9]+)_[A-Za-z0-9]+(\.CA|%2ECA)/gi, function (m, sym, ext) {
        remember(sym + '_x');
        return sym + ext;
      });
      return out === s ? u : out;
    } catch (e) { return u; }
  }

  try {
    var f = window.fetch;
    if (f && !f.__egxSymGuard) {
      var wrapped = function (u, o) {
        try {
          if (typeof u === 'string') u = fixUrl(u);
          else if (u && u.url) u = new Request(fixUrl(u.url), u);
        } catch (e) {}
        return f.apply(this, arguments.length ? [u, o] : [u]);
      };
      wrapped.__egxSymGuard = 1;
      window.fetch = wrapped;
    }
  } catch (e) {}

  try {
    var X = window.XMLHttpRequest;
    if (X && X.prototype && !X.prototype.__egxSymGuard) {
      var op = X.prototype.open;
      X.prototype.open = function (m, u) {
        try { arguments[1] = fixUrl(u); } catch (e) {}
        X.prototype.__egxSymGuard = 1;
        return op.apply(this, arguments);
      };
    }
  } catch (e) {}

  // ٢) لو الرمز اللي على الشاشة مش موجود في بياناتنا: كارت واضح بدل شاشة فاضية
  function prices() {
    try {
      var d = window.__EGX_SNAPD || null;
      return (d && d.EGX_SNAPSHOT_PRICES) || null;
    } catch (e) { return null; }
  }

  function currentSym() {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      return String(v.sym || '');
    } catch (e) { return ''; }
  }

  function notice(sym) {
    var pane = document.querySelector('.egx-pane');
    if (!pane) return;
    if (pane.querySelector('.egx-sym-na')) return;
    var card = document.createElement('div');
    card.className = 'egx-sym-na';
    card.setAttribute('dir', 'rtl');
    card.style.cssText = 'margin:14px 12px;padding:16px;border-radius:16px;background:rgba(255,255,255,.05);'
      + 'border:1px solid rgba(180,150,255,.25);text-align:center;font-size:14px;line-height:1.7';
    var t = document.createElement('div');
    t.style.cssText = 'font-weight:800;font-size:15px;margin-bottom:4px';
    t.textContent = 'السهم مش متاح';
    var s = document.createElement('div');
    s.style.cssText = 'opacity:.75;font-size:12.5px';
    s.textContent = 'الرمز ' + sym + ' مفيش له بيانات في آخر جلسة.';
    card.appendChild(t);
    card.appendChild(s);
    pane.insertBefore(card, pane.firstChild);
  }

  function check() {
    var sym = currentSym();
    if (!sym) return;
    var px = prices();
    if (!px) return;
    var has = !!px[sym] || !!px[String(sym).replace(/_/g, '')] || !!px[baseOf(sym)];
    if (!has) notice(sym);
    else {
      var old = document.querySelector('.egx-sym-na');
      if (old) old.remove();
    }
  }

  function boot() {
    check();
    var n = 0;
    var t = setInterval(function () {
      n++;
      check();
      if (n > 24) clearInterval(t);
    }, 500);
    try {
      window.addEventListener('hashchange', function () { setTimeout(check, 400); });
      document.addEventListener('click', function () { setTimeout(check, 600); }, true);
    } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
