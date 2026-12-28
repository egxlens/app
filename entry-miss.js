/* 4.7.333 — سطر «فات الدخول» جوه كارت السهم في القناص.
   إضافة بس: ملف مستقل، بيقرا نفس أرقام الخطة اللي على الكارت (منطقة الدخول + هدف ١)
   والسعر من سنابشوت الجلسة. مفيش أي حساب جديد ولا لمس app.js. */
(function () {
  'use strict';
  var CSSID = 'egxMissCss';

  function css() {
    if (document.getElementById(CSSID)) return;
    var s = document.createElement('style'); s.id = CSSID;
    s.textContent = '.egx-miss{font-size:10.5px;line-height:1.55;color:#ffd7a1;background:rgba(255,180,60,.10);'
      + 'border:1px solid rgba(255,180,60,.35);border-radius:9px;padding:5px 8px;margin:5px 2px 0;'
      + 'direction:rtl;text-align:right;font-weight:700}'
      + '.egx-miss b{direction:ltr;unicode-bidi:isolate}'
      + '.egx-miss.hot{color:#ffb3b8;background:rgba(255,90,110,.10);border-color:rgba(255,90,110,.35)}';
    document.head.appendChild(s);
  }

  function snapPx(sym) {
    try {
      var s = window.__EGX_SNAPD || null;
      var p = s && s.EGX_SNAPSHOT_PRICES ? s.EGX_SNAPSHOT_PRICES[sym] : null;
      var c = p ? Number(p.closePrice) : null;
      return (c && isFinite(c) && c > 0) ? c : null;
    } catch (e) { return null; }
  }

  function fmt(x) { return (Math.round(x * 100) / 100).toFixed(2); }

  function paint() {
    var rows = document.querySelectorAll('.egx-strow'), i, r, sym, nTxt, m, t1m, lo, hi, t1, px, over, rest, cls, html;
    for (i = 0; i < rows.length; i++) {
      r = rows[i];
      sym = ((r.querySelector('.t b') || { textContent: '' }).textContent || '').trim().toUpperCase();
      var nEl = r.querySelector('.n');
      if (!sym || !nEl) continue;
      nTxt = (nEl.innerText || nEl.textContent || '').replace(/\s+/g, ' ');
      m = /منطقة الدخول\s*([\d.]+)\s*[–\-]\s*([\d.]+)/.exec(nTxt);
      t1m = /هدف 1\s*([\d.]+)/.exec(nTxt);
      var old = r.querySelector('.egx-miss');
      if (!m || !t1m) { if (old) old.remove(); continue; }
      lo = m[1]; hi = m[2]; t1 = parseFloat(t1m[1]);
      px = snapPx(sym);
      if (px == null || !isFinite(t1)) { if (old) old.remove(); continue; }
      if (px <= parseFloat(hi)) { if (old) old.remove(); continue; }
      over = (px - parseFloat(hi)) / parseFloat(hi) * 100;
      rest = (t1 - px) / px * 100;
      var restTxt = (rest < 0.5) ? 'الهدف الأول عدّى' : ('فاضل للهدف الأول ' + fmt(rest) + '٪');
      if (over <= 1) {
        cls = '';
        html = 'فات الدخول · كان <b>' + lo + '–' + hi + '</b> · السعر <b>' + fmt(px) + '</b> · لسه تقدر تدخل · ' + restTxt;
      } else {
        cls = ' hot';
        html = 'فات الدخول · متجريش وراه · ' + restTxt;
      }
      if (!old) {
        old = document.createElement('div');
        old.className = 'egx-miss' + cls;
        var macd = r.querySelector('.egx-macdln');
        if (macd && macd.nextSibling) r.insertBefore(old, macd.nextSibling);
        else r.appendChild(old);
      } else { old.className = 'egx-miss' + cls; }
      if (old.innerHTML !== html) old.innerHTML = html;
    }
  }

  function boot() {
    css();
    try { var mo = new MutationObserver(function () { paint(); }); mo.observe(document.body, { childList: true, subtree: true }); } catch (e) {}
    setTimeout(paint, 1500); setTimeout(paint, 4000);
    paint();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
