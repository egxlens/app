/* 4.7.326 — كارت الماكد (12،26،9) في صفحة السهم (شيت إدارة الصفقة).
   إضافة بس: ملف مستقل، بيقرا macd.json وبيضيف كارت جوّه #egx-pfbody لما الشيت يفتح.
   مفيش أي تعديل على دالة أو شاشة موجودة. */
(function () {
  'use strict';
  var DATA = null, CSSID = 'egxMacdCss';

  function css() {
    if (document.getElementById(CSSID)) return;
    var s = document.createElement('style'); s.id = CSSID;
    s.textContent =
      '#egx-pfbody .egxmacd{margin:10px 0 14px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.12);border-radius:13px;padding:10px 12px;direction:rtl;text-align:right}'
      + '#egx-pfbody .egxmacd .h{display:flex;justify-content:space-between;align-items:center;font-size:12px;color:rgba(255,255,255,.6);margin-bottom:6px}'
      + '#egx-pfbody .egxmacd .h b{font-size:12.5px;color:#f3ecff}'
      + '#egx-pfbody .egxmacd .v{display:flex;gap:6px;margin-bottom:7px}'
      + '#egx-pfbody .egxmacd .v i{flex:1;font-style:normal;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.09);border-radius:9px;padding:5px 4px;text-align:center;font-size:10.5px;color:rgba(255,255,255,.55)}'
      + '#egx-pfbody .egxmacd .v i b{display:block;font-size:12.5px;margin-top:2px;color:#fff;direction:ltr}'
      + '#egx-pfbody .egxmacd .j{font-size:11.5px;line-height:1.6;font-weight:700}'
      + '#egx-pfbody .egxmacd .j.up{color:#4ade80}#egx-pfbody .egxmacd .j.dn{color:#ff6b81}#egx-pfbody .egxmacd .j.fl{color:rgba(255,255,255,.72)}'
      + '#egx-pfbody .egxmacd .d{font-size:11.5px;color:rgba(255,255,255,.72);margin:0 0 7px;direction:rtl;text-align:right}'
      + '#egx-pfbody .egxmacd .t{font-size:10.5px;line-height:1.6;color:rgba(255,255,255,.5);margin-top:4px;border-top:1px solid rgba(255,255,255,.08);padding-top:5px}';
    document.head.appendChild(s);
  }

  function load(cb) {
    if (DATA) { cb(DATA); return; }
    try {
      var x = new XMLHttpRequest();
      x.open('GET', '../macd.json?v=4.7.326', true);
      x.onload = function () {
        try { DATA = JSON.parse(x.responseText); } catch (e) { DATA = { d: {} }; }
        cb(DATA);
      };
      x.onerror = function () { DATA = { d: {} }; cb(DATA); };
      x.send();
    } catch (e) { cb({ d: {} }); }
  }

  function fmt(v) { return (v == null) ? '—' : (v > 0 ? '+' : '') + v.toFixed(3); }

  function paint() {
    var box = document.getElementById('egx-pfbody');
    var sheet = document.getElementById('egx-pfsheet');
    if (!box || !sheet || !sheet.classList.contains('on')) return;
    if (box.querySelector('.egxmacd')) return;
    var h = box.querySelector('h3'); if (!h) return;
    var m = /·\s*([A-Z0-9]+)/.exec(h.textContent || ''); if (!m) return;
    var sym = m[1];
    load(function (d) {
      var r = (d.d || {})[sym]; if (!r) return;
      css();
      var pos = r.m > 0;
      var j, cls;
      if (r.st === 'pos') { j = pos ? 'تقاطع إيجابي فوق الصفر' : 'تقاطع إيجابي تحت الصفر'; cls = 'up'; }
      else if (r.st === 'neg') { j = pos ? 'تقاطع سلبي فوق الصفر' : 'تقاطع سلبي تحت الصفر'; cls = 'dn'; }
      else { j = pos ? 'مفيش تقاطع — الماكد فوق الصفر' : 'مفيش تقاطع — الماكد تحت الصفر'; cls = 'fl'; }
      var el = document.createElement('div');
      el.className = 'egxmacd';
      el.innerHTML = '<div class="h"><b>الماكد</b><span dir="ltr" style="unicode-bidi:isolate">12 · 26 · 9</span></div>'
        + '<div class="v"><i>الماكد<b>' + fmt(r.m) + '</b></i><i>متوسطه<b>' + fmt(r.s) + '</b></i></div>'
        + '<div class="d">الفرق بينهم: <b dir="ltr" style="unicode-bidi:isolate">' + fmt(r.h) + '</b></div>'
        + '<div class="j ' + cls + '">' + j + '</div>'
        + '<div class="t">فوق الصفر = السهم قوي · تحت الصفر = السهم ضعيف</div>';
      var del = box.querySelector('#egx-pfdel');
      if (del && del.parentNode === box) box.insertBefore(el, del); else box.appendChild(el);
    });
  }

  function boot() {
    css();
    try {
      var mo = new MutationObserver(function () { paint(); });
      mo.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
    } catch (e) {}
    document.addEventListener('click', function () { setTimeout(paint, 60); setTimeout(paint, 400); }, true);
    paint();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
