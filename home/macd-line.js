/* 4.7.331 — سطر الماكد الصغير جوه كارت السهم في القناص.
   إضافة بس: ملف مستقل، بيقرا macd.json وبيحط سطر واحد تحت أرقام الكارت.
   مفيش لمس app.js ولا أي شاشة تانية، ولو السهم مش له ماكد السطر ما يظهرش. */
(function () {
  'use strict';
  var DATA = null, CSSID = 'egxMacdLnCss';

  function css() {
    if (document.getElementById(CSSID)) return;
    var s = document.createElement('style'); s.id = CSSID;
    s.textContent = '.egx-macdln{font-size:10.5px;line-height:1.5;color:rgba(255,255,255,.58);'
      + 'margin:4px 2px 0;direction:rtl;text-align:right;font-weight:600}'
      + '.egx-macdln b{font-weight:800;color:rgba(255,255,255,.8);direction:ltr;unicode-bidi:isolate}'
      + '.egx-macdln.up b{color:#4ade80}.egx-macdln.dn b{color:#ff6b81}';
    document.head.appendChild(s);
  }

  function fmt(v) { return (v > 0 ? '+' : '') + v.toFixed(3); }

  function sentence(r) {
    var pos = r.m > 0, t, cls;
    if (r.st === 'pos') { t = pos ? 'تقاطع إيجابي فوق الصفر' : 'تقاطع إيجابي تحت الصفر'; cls = 'up'; }
    else if (r.st === 'neg') { t = pos ? 'تقاطع سلبي فوق الصفر' : 'تقاطع سلبي تحت الصفر'; cls = 'dn'; }
    else { t = pos ? 'مفيش تقاطع — فوق الصفر' : 'مفيش تقاطع — تحت الصفر'; cls = ''; }
    return { t: t, cls: cls };
  }

  function paint() {
    if (!DATA) return;
    var rows = document.querySelectorAll('.egx-strow'), i, row, b, sym, r, sn, el;
    for (i = 0; i < rows.length; i++) {
      row = rows[i];
      if (row.getAttribute('data-macd')) continue;
      b = row.querySelector('.t b');
      if (!b) continue;
      sym = (b.textContent || '').trim().toUpperCase();
      r = (DATA.d || {})[sym];
      row.setAttribute('data-macd', '1');
      if (!r) continue;
      sn = sentence(r);
      el = document.createElement('div');
      el.className = 'egx-macdln' + (sn.cls ? ' ' + sn.cls : '');
      el.innerHTML = 'الماكد <b>' + fmt(r.m) + '</b> · ' + sn.t;
      var rr = row.querySelector('.egx-rr');
      if (rr && rr.nextSibling) row.insertBefore(el, rr.nextSibling);
      else if (rr) row.appendChild(el);
      else row.appendChild(el);
    }
  }

  function boot() {
    css();
    try {
      var x = new XMLHttpRequest();
      x.open('GET', '../macd.json?v=4.7.331', true);
      x.onload = function () {
        try { DATA = JSON.parse(x.responseText); } catch (e) { DATA = { d: {} }; }
        paint();
      };
      x.onerror = function () { DATA = { d: {} }; };
      x.send();
    } catch (e) { DATA = { d: {} }; }
    try {
      var mo = new MutationObserver(function () { paint(); });
      mo.observe(document.body, { childList: true, subtree: true });
    } catch (e) {}
    setTimeout(paint, 1200); setTimeout(paint, 3000); setTimeout(paint, 6000);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
