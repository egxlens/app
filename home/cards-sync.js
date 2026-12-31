/* 4.7.338 — أرقام كارت السهم في القناص تبقى نفس أرقام شيت «خطة الخروج».
   إضافة بس: ملف مستقل بيقرا CARDS من سنابشوت الجلسة (window.__EGX_SNAPD) —
   نفس المصدر اللي شيت خطة الخروج بيقرا منه — ويكتب الدخول والهدف ١ والوقف
   على الكارت بالحرف. عضوية السهم في القوائم (ready/weak/watch) مش بتتغير هنا.
   سهم مالوش خطة في CARDS أو ok=false → الكارت يقول «مفيش خطة جاهزة».
   مفيش أي سعر لحظي ومفيش أي طلب شبكة جديد: البيانات من السنابشوت المحفوظ. */
(function () {
  'use strict';
  var CSSID = 'egxCsyncCss';

  function css() {
    if (document.getElementById(CSSID)) return;
    var s = document.createElement('style'); s.id = CSSID;
    s.textContent = '.egx-noplan{font-size:12.5px;opacity:.85}'
      + '.egx-csm{font-size:10.5px;line-height:1.55;color:#ffd7a1;background:rgba(255,180,60,.10);'
      + 'border:1px solid rgba(255,180,60,.35);border-radius:9px;padding:5px 8px;margin:5px 2px 0;'
      + 'direction:rtl;text-align:right;font-weight:700}'
      + '.egx-csm b{direction:ltr;unicode-bidi:isolate}'
      + '.egx-csm.hot{color:#ffb3b8;background:rgba(255,90,110,.10);border-color:rgba(255,90,110,.35)}';
    document.head.appendChild(s);
  }

  function snap() { try { return window.__EGX_SNAPD || null; } catch (e) { return null; } }
  function r2(v) { return Math.round(Number(v) * 100) / 100; }
  function f2(v) { return r2(v).toFixed(2); }
  function f1(v) { return (Math.round(Number(v) * 10) / 10).toFixed(1); }
  function iso(t) { return '\u2066' + t + '\u2069'; }

  function closePx(sym) {
    try {
      var s = snap(), p = s && s.EGX_SNAPSHOT_PRICES ? s.EGX_SNAPSHOT_PRICES[sym] : null;
      var c = p ? Number(p.closePrice) : null;
      return (c && isFinite(c) && c > 0) ? c : null;
    } catch (e) { return null; }
  }

  function setText(node, txt) { if (node && node.textContent !== txt) node.textContent = txt; }

  /* 30 Dec 2026 (Ahmed): the entry is a zone, not a price. The build stores it with the plan
     (STATES[sym].zone = [lo, hi]); print those two numbers here instead of the single CARDS entry,
     so the card and the stock page read the same stored band. No zone -> the old single number. */
  function zoneOf(sym) {
    try {
      var s = snap();
      var card = s && s.CARDS ? s.CARDS[sym] : null;
      var st = s && s.STATES && s.STATES.s ? s.STATES.s[sym] : null;
      var z = (card && card.zone) ? card.zone : (st && st.zone ? st.zone : null);
      if (!z || z.length !== 2) return null;
      var lo = Number(z[0]), hi = Number(z[1]);
      return (isFinite(lo) && isFinite(hi) && hi > lo) ? [lo, hi] : null;
    } catch (e) { return null; }
  }

  function relabelEntry(span) {
    for (var i = 0; i < span.childNodes.length; i++) {
      var n = span.childNodes[i];
      if (n.nodeType === 3 && n.nodeValue && n.nodeValue.indexOf('منطقة الدخول') >= 0) {
        n.nodeValue = n.nodeValue.replace('منطقة الدخول', 'دخول');
        return;
      }
    }
  }

  function noPlan(row, box, c) {
    var txt = (c && c.why) ? c.why : 'مفيش خطة جاهزة';
    if (box.getAttribute('data-csync') === 'none' && box.textContent === txt) return;
    box.setAttribute('data-csync', 'none');
    box.innerHTML = '<span class="egx-noplan">' + txt + '</span>';
    var st = row.querySelector('.t .egx-st');
    if (st && st.textContent && st.textContent.indexOf('جاهز للدخول') >= 0) { st.textContent = 'مستني خطة'; st.className = 'egx-st wait'; }
    var rr = row.querySelector('.egx-rr'); if (rr) rr.style.display = 'none';
  }

  function missLine(row, sym, e, t1) {
    /* 4.7.414: الحكم (بادج + سطر) بقى في app.js.markAbove بس — هنا مفيش رسم لحكم تاني */
    var _drop=row.querySelector('.egx-csm'); if(_drop) _drop.remove();
  }

  function plan(row, box, sym, c) {
    if (box.getAttribute('data-csync') === 'none') { box.removeAttribute('data-csync'); }
    var e = r2(c.e), t1 = r2(c.t1), st = r2(c.s);
    var spans = box.querySelectorAll('span'), i;
    for (i = 0; i < spans.length; i++) {
      var sp = spans[i], b = sp.querySelector('b');
      if (!b) continue;
      var lab = (sp.textContent || '').replace(/\s+/g, ' ').trim();
      if (/^(منطقة الدخول|دخول)/.test(lab)) {
        relabelEntry(sp);
        if (!b.hasAttribute('dir')) b.setAttribute('dir', 'ltr');
        var _z = zoneOf(sym);
        setText(b, _z ? (f2(_z[0]) + ' – ' + f2(_z[1])) : f2(e));
      } else if (/^هدف\s*[١1]/.test(lab)) {
        setText(b, f2(t1));
      } else if (/^هدف\s*[٢2]/.test(lab)) {
        if (c.t2 != null) setText(b, f2(c.t2));
      } else if (/^وقف/.test(lab)) {
        setText(b, f2(st));
      }
    }
    var rr = row.querySelector('.egx-rr');
    if (rr) {
      if (rr.style.display === 'none') rr.style.display = '';
      var up = (t1 - e) / e * 100, dn = (e - st) / e * 100;
      var ratio = (dn > 0) ? (up / dn) : null;
      var html = 'ربح متوقع <b>' + iso(f1(up) + '٪') + '</b> · خسارة متوقعة <b>' + iso(f1(dn) + '٪') + '</b>'
        + (ratio != null ? ' · العائد/المخاطرة <b>' + iso(r2(ratio).toFixed(2)) + '</b>' : '');
      if (rr.innerHTML !== html) rr.innerHTML = html;
    }
    missLine(row, sym, e, t1);
  }

  function paint() {
    var s = snap(); if (!s || !s.CARDS) return;
    var rows = document.querySelectorAll('.egx-strow'), i;
    for (i = 0; i < rows.length; i++) {
      var row = rows[i];
      var tb = row.querySelector('.t b'); if (!tb) continue;
      var sym = (tb.textContent || '').trim().toUpperCase(); if (!sym) continue;
      var box = row.querySelector('.n'); if (!box) continue;
      var c = s.CARDS[sym];
      var ok = c && c.ok !== false && c.e != null && c.s != null && c.t1 != null;
      if (!ok) { noPlan(row, box, c); continue; }
      plan(row, box, sym, c);
    }
  }

  function boot() {
    css();
    /* 30 Dec 2026 (أحمد: القناص بيعلّق وبيطفي وينوّر): المراقب كان بيسمع تغييرات النص كمان،
       وpaint بيكتب نص، فكل كتابة كانت بتولّد حدث بيعيد تشغيل paint تاني — حلقة رسم مستمرة.
       الوقتي: بنسمع تغييرات العناصر بس (مش النص)، والاستدعاء بيتجمع في إطار واحد. */
    var _pend = false;
    function _later() {
      if (_pend) return;
      _pend = true;
      (window.requestAnimationFrame || window.setTimeout)(function () { _pend = false; paint(); }, 16);
    }
    try { var mo = new MutationObserver(_later); mo.observe(document.body, { childList: true, subtree: true }); } catch (e) {}
    setTimeout(paint, 1200); setTimeout(paint, 3500); setTimeout(paint, 7000);
    setInterval(paint, 2000);   /* الشاشة بتعيد الرسم لوحدها — بنثبّت الأرقام */
    paint();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
