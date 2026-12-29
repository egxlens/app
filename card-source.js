/* card-source — الكارت البديل لازم يقول مصدره على نفسه (شرط main، ٢٩ ديسمبر).
   إضافة بحتة: بتقرا snap.json CARDS وبتضيف سطر صغير جوه كارت الخطة نفسه لما يكون
   الكارت بديل (fb)، ومعاه تاج «تاريخ قصير (N جلسة)» لو السهم تاريخه قصير.
   مفيش لمس لأي دالة في التطبيق، ولو ملقيتش كارت الخطة مبتعملش حاجة. */
(function () {
  'use strict';

  function snap() {
    try { return window.__EGX_SNAPD || window.SNAPD || null; } catch (e) { return null; }
  }

  function currentSym() {
    try {
      var q = new URLSearchParams(location.search);
      var s = q.get('s');
      if (s) return String(s).toUpperCase();
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      return String(v.sym || '').toUpperCase();
    } catch (e) { return ''; }
  }

  function cardOf(sym) {
    var d = snap();
    var c = (d && d.CARDS) || null;
    if (!c) return null;
    return c[sym] || c[String(sym).replace(/_/g, '')] || null;
  }

  function paint() {
    var sym = currentSym();
    if (!sym) return;
    var card = cardOf(sym);
    var pane = document.querySelector('.egx-pane');
    if (!pane) return;
    var old = pane.querySelector('.egx-fb-src');
    if (!card || !card.fb) { if (old) old.remove(); return; }
    if (old) return;
    // كارت الخطة = أصغر بلوك جوه الشاشة فيه الدخول والوقف والهدف — بنضيف سطر المصدر جواه
    var host = null;
    var best = 1e9;
    var all = pane.querySelectorAll('div');
    for (var i = 0; i < all.length; i++) {
      var el = all[i];
      var t = el.innerText || '';
      if (t.indexOf('الدخول') < 0 || t.indexOf('الوقف') < 0) continue;
      var r = el.getBoundingClientRect();
      if (!el.offsetParent || r.height < 10) continue;      // the block the reader actually sees
      var n = el.getElementsByTagName('*').length;
      if (n < best) { best = n; host = el; }
    }
    if (!host) return;
    var line = document.createElement('div');
    line.className = 'plf egx-fb-src';
    line.setAttribute('dir', 'rtl');
    line.style.cssText = 'margin-top:6px;padding-top:6px;border-top:1px dashed rgba(180,150,255,.25);'
      + 'font-size:11.5px;line-height:1.7;opacity:.9';
    var a = document.createElement('span');
    a.textContent = 'المصدر: ' + (card.src || 'من نطاق آخر ٢٠ جلسة');
    line.appendChild(a);
    if (card.tag2) {
      var b = document.createElement('span');
      b.textContent = ' · ' + card.tag2;
      b.style.cssText = 'color:#ffb37a;font-weight:800';
      line.appendChild(b);
    }
    host.appendChild(line);
  }

  function boot() {
    var n = 0;
    var t = setInterval(function () { n++; paint(); if (n > 30) clearInterval(t); }, 500);
    try { window.addEventListener('hashchange', function () { setTimeout(paint, 600); }); } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
