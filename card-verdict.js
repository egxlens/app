/* 4.7.396 — حكم واحد لكل كارت في القناص.
   المشكلة: البادج («جاهز للدخول») بيتكتب من أكتر من مكان في app.js والملفات المساعدة،
   وسطر «فات الدخول» بيتكتب من entry-miss.js — فكارت واحد كان بيطلع بالحكمين مع بعض.
   هنا الحكم بيتحسب مرة واحدة لكل سهم من أرقام الكارت نفسه (منطقة الدخول + هدف ١) ومن
   سعر إغلاق الجلسة، والبادج والسطر بياخدوا منه الاتنين. مفيش أي حساب جديد للمستويات.
   إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxVerdict) return; window.__egxVerdict = 1;

  var CSS = 'egx-verdict-css';
  function css() {
    if (document.getElementById(CSS)) return;
    var s = document.createElement('style'); s.id = CSS;
    s.textContent =
      '.egx-st.egx-missed{background:#3a1b22!important;color:#ffc9cf!important;border-color:#7d3b46!important;font-weight:900!important}' +
      '.egx-verdict-note{font-size:10.5px;line-height:1.55;color:#ffd7a1;background:rgba(255,180,60,.10);' +
      'border:1px solid rgba(255,180,60,.35);border-radius:9px;padding:5px 8px;margin:5px 2px 0;' +
      'direction:rtl;text-align:right;font-weight:700}' +
      '.egx-verdict-note b{direction:ltr;unicode-bidi:isolate}' +
      '.egx-verdict-note.hot{color:#ffb3b8;background:rgba(255,90,110,.10);border-color:rgba(255,90,110,.35)}';
    document.head.appendChild(s);
  }

  function price(sym) {
    try {
      var s = window.__EGX_SNAPD || null;
      var p = s && s.EGX_SNAPSHOT_PRICES ? s.EGX_SNAPSHOT_PRICES[sym] : null;
      var c = p ? Number(p.closePrice) : null;
      return (c && isFinite(c) && c > 0) ? c : null;
    } catch (e) { return null; }
  }
  function fmt(x) { return (Math.round(x * 100) / 100).toFixed(2); }

  function zone(nTxt) {
    var m = /منطقة الدخول\s*([\d.]+)\s*[–\-]\s*([\d.]+)/.exec(nTxt);
    if (m) return { lo: parseFloat(m[1]), hi: parseFloat(m[2]) };
    var one = /(?:^|\s)(?:ال)?دخول\s*([\d.]+)/.exec(nTxt);
    if (one) return { lo: parseFloat(one[1]), hi: parseFloat(one[1]) };
    return null;
  }

  function run() {
    css();
    var rows = document.querySelectorAll('.egx-strow.rd, .egx-strow');
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var sym = ((r.querySelector('.t b') || {}).textContent || '').trim().toUpperCase();
      var nEl = r.querySelector('.n');
      if (!sym || !nEl) continue;
      var nTxt = (nEl.innerText || nEl.textContent || '').replace(/\s+/g, ' ');
      var z = zone(nTxt);
      var t1m = /هدف 1\s*([\d.]+)/.exec(nTxt);
      var px = price(sym);
      var badge = r.querySelector('.egx-st');
      var note = r.querySelector('.egx-miss') || r.querySelector('.egx-verdict-note');
      if (!z || !t1m || px == null || !badge) continue;
      var t1 = parseFloat(t1m[1]);
      var missed = px > z.hi;
      if (!missed) {
        /* الدخول لسه متاح: البادج زي ما التطبيق كتبه، ومفيش سطر «فات الدخول» */
        if (badge.classList.contains('egx-missed')) { badge.classList.remove('egx-missed'); }
        if (note) note.remove();
        continue;
      }
      /* 4.7.398: البادج وحده بيحمل الحكم — مفيش سطر إضافي بيتكتب في الكارت،
         عشان مفيش أي كتابة متكررة تولّد دورة رسم جديدة. */
      if (badge.textContent.trim() !== 'فات الدخول') badge.textContent = 'فات الدخول';
      if (!badge.classList.contains('egx-missed')) badge.classList.add('egx-missed');
    }
  }

  function boot() {
    run();
    try { setInterval(run, 1000); } catch (e) {}
    try { document.addEventListener('click', function () { setTimeout(run, 80); }, true); } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
