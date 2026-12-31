/* stock-targets.js — 4.7.362
   إضافة بس: بلوك «الأهداف» على شاشة السهم.
   كل رقم هنا مقروء من نفس المصادر اللي التطبيق بيقرأ منها:
   SNAPD.CARDS[sym] (t1,t2,t3,s,rr,e) و SNAPD.HORIZONS[sym] (spec/swing/inv: t,s).
   مفيش أي حساب مستويات جديد على الشاشة. مفيش لمس لأي شاشة أو دالة موجودة. */
(function () {
  if (window.__egxStockTargets) return;
  window.__egxStockTargets = 1;

  var HZ = [
    { k: 'spec', n: '\u0645\u0636\u0627\u0631\u0628\u0629' },
    { k: 'swing', n: '\u0645\u062a\u0648\u0633\u0637 \u0627\u0644\u0623\u062c\u0644' },
    { k: 'inv', n: '\u0627\u0633\u062a\u062b\u0645\u0627\u0631' }
  ];

  function iso(x) { return '\u2066' + x + '\u2069'; }
  function num(x) {
    /* 4.7.390: القيمة الفاضية أو الصفر مش رقم — null كان بيتحول لـ 0 ويتطبع كهدف.
       مفيش هدف ولا وقف بيتطبع غير لما يكون رقم أكبر من صفر. */
    if (x === null || x === undefined || x === '') return null;
    var n = Number(x);
    if (!isFinite(n) || n <= 0) return null;
    return String(n >= 1 ? (Math.round(n * 100) / 100) : (Math.round(n * 1000) / 1000));
  }
  function snap() { return window.__EGX_SNAPD || window.SNAPD || null; }
  function curSym() {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || 'null');
      if (v && v.tab === 'chart' && v.sym) return String(v.sym);
    } catch (e) {}
    return null;
  }

  function css() {
    if (document.getElementById('egx-tgt-css')) return;
    var st = document.createElement('style');
    st.id = 'egx-tgt-css';
    st.textContent =
      '#egx-targets{margin:8px 0 0;padding:8px 10px;border:1px solid rgba(255,255,255,.10);border-radius:11px;' +
      'background:rgba(255,255,255,.035);font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif}' +
      '#egx-targets .st-h{display:flex;align-items:center;justify-content:space-between;font-size:11.5px;font-weight:800;color:#CFC4DD;margin-bottom:6px}' +
      '#egx-targets .st-h em{font-style:normal;font-weight:700;opacity:.7;font-size:10.5px}' +
      '#egx-targets .st-r{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}' +
      '#egx-targets .st-r:last-child{margin-bottom:0}' +
      '#egx-targets .st-c{display:inline-flex;align-items:baseline;gap:5px;background:rgba(255,255,255,.05);' +
      'border:1px solid rgba(255,255,255,.10);border-radius:9px;padding:4px 9px;font-size:12px;color:#DCE3EE;line-height:1.5}' +
      '#egx-targets .st-c b{font-weight:800;font-variant-numeric:tabular-nums;color:#FFD84A}' +
      '#egx-targets .st-c.stop b{color:#FF7B7B}' +
      '#egx-targets .st-c em{font-style:normal;font-size:10.5px;opacity:.8}' +
      '#egx-targets .st-lbl{font-size:11px;font-weight:800;color:#9FB0C6;align-self:center;min-width:52px}' +
      '#egx-targets .st-sep{height:1px;background:rgba(255,255,255,.08);margin:7px 0}' +
      '#egx-targets .st-none{font-size:11.5px;color:#CFC4DD;opacity:.85}';
    document.head.appendChild(st);
  }

  function cardRow(c, H) {
    /* 31 Dec 2026 1:50am (أحمد): مكان واحد للأرقام — نطاق الدخول + هدف ١ (أفق المضاربة)
       + الوقف + عائد/مخاطرة محسوب من سقف النطاق (أسوأ دخول)، مش من الإغلاق. */
    var out = [];
    var lo = c && c.zone && c.zone.length === 2 ? Number(c.zone[0]) : null;
    var hi = c && c.zone && c.zone.length === 2 ? Number(c.zone[1]) : null;
    if (lo != null && hi != null && isFinite(lo) && isFinite(hi)) {
      out.push('<span class="st-c"><em>\u0646\u0637\u0627\u0642 \u0627\u0644\u062f\u062e\u0648\u0644</em><b>\u2066' + iso(lo) + ' \u2013 ' + iso(hi) + '\u2069</b></span>');
    }
    var sp = (H && H.spec) || null;
    var t1 = num(sp && sp.t != null ? sp.t : c.t1);
    var st = num(sp && sp.s != null ? sp.s : c.s);
    /* 31 Dec 2026 3:35am (أحمد): هدف ١ جوّه نطاق الدخول أو عند سقفه = خطة مستحيلة.
       ممنوع نطبع أرقام متناقضة — بنكتب «مش صفقة» بدل الخطة. */
    var impossible = (sp && sp.ok === false) ||
      (hi != null && isFinite(hi) && t1 && isFinite(Number(t1)) && Number(t1) <= hi);
    if (impossible) {
      out.push('<span class="st-c"><em>\u0627\u0644\u062e\u0637\u0629</em><b>\u0645\u0634 \u0635\u0641\u0642\u0629</b></span>');
      return out.join('');
    }
    if (t1) out.push('<span class="st-c"><em>\u0647\u062f\u0641 1</em><b>' + iso(t1) + '</b></span>');
    if (st) out.push('<span class="st-c stop"><em>\u0627\u0644\u0648\u0642\u0641</em><b>' + iso(st) + '</b></span>');
    var rr = rrFrom(hi != null ? hi : num(c.e), num(st), num(t1));
    if (rr) out.push(rrCell(rr));
    return out.length ? out.join('') : '';
  }

  /* 31 Dec 2026 2:00am (أحمد): أي صفقة عائدها/مخاطرتها أقل من ١ تتكتب «مش صفقة» بدل رقم صغير */
  function rrCell(rr) {
    var v = Number(rr);
    if (isFinite(v) && v < 1) {
      return '<span class="st-c"><em>\u0639\u0627\u0626\u062f/\u0645\u062e\u0627\u0637\u0631\u0629</em><b>\u0645\u0634 \u0635\u0641\u0642\u0629</b></span>';
    }
    return '<span class="st-c"><em>\u0639\u0627\u0626\u062f/\u0645\u062e\u0627\u0637\u0631\u0629</em><b>' + iso(rr) + '</b></span>';
  }

  /* عائد/مخاطرة من أسوأ نقطة دخول (سقف النطاق) — رقم متحفظ مش متفائل */
  function rrFrom(entryTop, stop, target) {
    if (!(entryTop > 0) || !(stop > 0) || !(target > 0)) return '';
    if (!(entryTop > stop) || !(target > entryTop)) return '';
    return String(Math.round(((target - entryTop) / (entryTop - stop)) * 100) / 100);
  }

  function hzRows(H, c) {
    var rows = [];
    var hi = c && c.zone && c.zone.length === 2 ? Number(c.zone[1]) : null;
    for (var i = 0; i < HZ.length; i++) {
      var h = H && H[HZ[i].k];
      if (!h || h.ok === false) continue;
      var t = num(h.t), s = num(h.s);
      if (!t && !s) continue;
      var cells = [];
      if (t) cells.push('<span class="st-c"><em>\u0647\u062f\u0641</em><b>' + iso(t) + '</b></span>');
      if (s) cells.push('<span class="st-c stop"><em>\u0648\u0642\u0641</em><b>' + iso(s) + '</b></span>');
      var rr = rrFrom(hi != null ? hi : num(c && c.e), num(s), num(t));
      if (rr) cells.push(rrCell(rr));
      rows.push('<div class="st-r"><span class="st-lbl">' + HZ[i].n + '</span>' + cells.join('') + '</div>');
    }
    return rows.join('');
  }

  function render() {
    try {
      var line = document.querySelector('.egx-entryline');
      var old = document.getElementById('egx-targets');
      if (!line) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      /* الكارت نفسه التطبيق بيعيد كتابة محتواه كل تحديث، فبنحط البلوك كأخ
         للكارت جوه .egx-pane — مكان ثابت مش بيتمسح. */
      var card = (line.closest && line.closest('.egx-cplan')) || line.parentNode;
      /* 31 Dec 2026 1:55am (أحمد): كارت «السعر والدخول» القديم يتشال بالكامل — مكانه الأهداف. */
      try { if (card && card.style && card.style.display !== 'none') card.style.display = 'none'; } catch (e) {}
      var host = card && card.parentNode;
      if (!host) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      var sym = curSym();
      var S = snap();
      if (!sym || !S) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      var C = (S.CARDS || {})[sym] || null;
      var H = (S.HORIZONS || {})[sym] || null;
      var cHtml = (C && C.ok) ? cardRow(C, H) : '';
      var hHtml = hzRows(H, C);
      if (!cHtml && !hHtml) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }

      var html = '<div class="st-h"><span>\u0627\u0644\u0623\u0647\u062f\u0627\u0641</span><em>' + sym + '</em></div>';
      if (cHtml) html += '<div class="st-r">' + cHtml + '</div>';
      if (cHtml && hHtml) html += '<div class="st-sep"></div>';
      html += hHtml;

      var el = old;
      if (!el) {
        el = document.createElement('div');
        el.id = 'egx-targets';
        el.setAttribute('dir', 'rtl');
        if (card.nextSibling) host.insertBefore(el, card.nextSibling);
        else host.appendChild(el);
      } else if (el.parentNode !== host) {
        /* 30 Dec 2026 11:37pm: شرط previousSibling كان بيخلي السكربت ده وentry-line-fix
           يقلبوا على بعض كل ٩٠٠ مللي (رعشة صفحة السهم). الترتيب النهائي ثابت:
           الكارت → #egx-entry1 → #egx-targets. */
        host.insertBefore(el, card.nextSibling);
      }
      if (el.innerHTML !== html) el.innerHTML = html;
      css();
    } catch (e) {}
  }

  var t = null;
  function soon() { if (t) return; t = setTimeout(function () { t = null; render(); }, 0); }
  try {
    var mo = new MutationObserver(soon);
    mo.observe(document.body, { childList: true, subtree: true });
  } catch (e) {}
  setInterval(render, 900);
  if (document.readyState !== 'loading') setTimeout(render, 300);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(render, 300); });
})();
