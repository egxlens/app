/* 31 Dec 2026 1:26am (أحمد): شباك ثابت فوق صفحة السوق — سكرول أفقي في الفرص القوية
   (الجاهزة بشروطنا). يتولّد مرة واحدة، الدوسة بترمز السهم نفسه، ويختفي لو مفيش فرص. */
;(function () {
  'use strict';
  function num(x) { var n = Number(x); return isFinite(n) ? String(n >= 1 ? Math.round(n * 100) / 100 : Math.round(n * 1000) / 1000) : ''; }
  function openSym(sym) {
    try {
      sessionStorage.setItem('egx_nav_intent', '1');
      sessionStorage.setItem('egx_view_v1', JSON.stringify({ tab: 'chart', sym: sym, menu: false, mp: null }));
      var u = new URL(location.href); u.searchParams.set('tab', 'chart'); u.searchParams.set('s', sym);
      u.hash = '#/chart';
      history.replaceState(null, '', u.toString());
      location.reload();
    } catch (e) {}
  }
  function css() {
    if (document.getElementById('egx-mstrip-css')) return;
    var c = document.createElement('style'); c.id = 'egx-mstrip-css';
    c.textContent =
      '#egx-mstrip{position:sticky;top:0;z-index:40;display:flex;flex-direction:column;gap:6px;' +
      'padding:8px 10px 6px;direction:rtl;' +
      'background:linear-gradient(180deg,rgba(26,11,52,.98),rgba(26,11,52,.94));border-bottom:1px solid rgba(255,255,255,.10)}' +
      '#egx-mstrip .egxms-h{display:block}' +
      /* 31 Dec 2026 2:14am (أحمد): «فرص القناص» مبروزة ومنورة — أهم عنوان في الصفحة */
      '#egx-mstrip .egxms-t{display:block;font-size:18px;font-weight:900;line-height:1.35;direction:rtl;' +
      'background:linear-gradient(180deg,#FFF7CC 0%,#FFD84A 55%,#E9B949 100%);-webkit-background-clip:text;background-clip:text;' +
      'color:transparent;-webkit-text-fill-color:transparent;filter:drop-shadow(0 0 7px rgba(255,216,74,.55)) drop-shadow(0 0 16px rgba(255,216,74,.28))}' +
      '#egx-mstrip .egxms-b{display:block;font-size:10.5px;line-height:1.6;color:#CFC4DD;opacity:.92;margin-top:2px}' +
      '#egx-mstrip .egxms-row{display:flex;gap:8px;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:none}' +
      '#egx-mstrip .egxms-row::-webkit-scrollbar{display:none}' +
      '#egx-mstrip .egxm-c{flex:0 0 auto;min-width:132px;border-radius:12px;padding:8px 10px;font-size:11.5px;line-height:1.5;' +
      'cursor:pointer;direction:rtl;text-align:right;border:1px solid rgba(61,220,132,.45);background:rgba(61,220,132,.08)}' +
      '#egx-mstrip .egxm-c b{display:block;font-size:13px;font-weight:900;color:#FFD84A;margin-bottom:2px}' +
      '#egx-mstrip .egxm-c span{display:block;opacity:.92;white-space:nowrap}' +
      '#egx-mstrip .egxm-c .s{color:#FF9B9B}' +
      '#egx-mstrip .egxms-none{display:block;font-size:12px;color:#CFC4DD;opacity:.9;padding:4px 2px}';
    (document.head || document.documentElement).appendChild(c);
  }
  function card(sym, C) {
    var d = document.createElement('div');
    d.className = 'egxm-c'; d.setAttribute('data-symbol', sym);
    var h = '<b>' + sym + '</b>';
    if (C && C.zone && C.zone.length === 2) h += '<span>\u062f\u062e\u0648\u0644 \u2066' + num(C.zone[0]) + ' \u2013 ' + num(C.zone[1]) + '\u2069</span>';
    if (C && C.t1 != null) h += '<span>\u0647\u062f\u0641 \u0661 ' + num(C.t1) + '</span>';
    if (C && C.t2 != null && isFinite(Number(C.t2))) h += '<span>\u0647\u062f\u0641 \u0662 ' + num(C.t2) + '</span>';
    if (C && C.s != null) h += '<span class="s">\u0648\u0642\u0641 ' + num(C.s) + '</span>';
    d.innerHTML = h;
    d.addEventListener('click', function (ev) {
      try { ev.stopPropagation(); ev.preventDefault(); } catch (e) {}
      openSym(d.getAttribute('data-symbol') || sym);
    });
    return d;
  }
  /* 31 Dec 2026 2:20am (أحمد): القايمة من البيلد بس — حقل READY_OPPS في ملف البيانات.
     مفيش localStorage، مفيش حساب جاهزية في المتصفح، مفيش تعريف تاني للجاهز.
     لو الحقل مش موجود: «مفيش فرص» — ممنوع نختار قايمة من دماغنا. */
  function oppRows(S) {
    var r = (S && S.READY_OPPS) || null;
    var rows = (r && r.rows) || [];
    var out = [];
    for (var i = 0; i < rows.length; i++) {
      var x = rows[i] || {};
      if (x.sym) out.push(x);
    }
    return out;
  }
  function build() {
    var scr = document.querySelector('.egxd-scr[data-scr="market"]');
    var old = document.getElementById('egx-mstrip');
    if (!scr) { if (old && old.parentNode) old.parentNode.removeChild(old); window.__egxStripSig = null; return; }
    var S = window.__EGX_SNAPD || null;
    /* البيانات لسه ما نزلتش: استنى التِك الجاي بدل ما نكتب «مفيش فرص» غلط */
    if (!S || !Object.keys(S).length) return;
    var list = oppRows(S);
    var sig = list.map(function (r) { return r.sym; }).join(',') || '-';
    if (old) {
      if (window.__egxStripSig === sig) return;
      if (old.parentNode) old.parentNode.removeChild(old);
    }
    window.__egxStripSig = sig;
    css();
    var st = document.createElement('div'); st.id = 'egx-mstrip';
    var hd = document.createElement('div'); hd.className = 'egxms-h';
    hd.innerHTML = '<span class="egxms-t">\u0641\u0631\u0635 \u0627\u0644\u0642\u0646\u0627\u0635</span>' +
      '<span class="egxms-b">\u0627\u0644\u0642\u0646\u0627\u0635 \u0645\u0628\u0646\u064a \u0639\u0644\u0649: \u0627\u0644\u0633\u0639\u0631 \u062c\u0648\u0651\u0647 \u0645\u0646\u0637\u0642\u0629 \u0627\u0644\u062f\u062e\u0648\u0644 + \u0634\u0645\u0639\u0629 \u062a\u0623\u0643\u064a\u062f \u0628\u0639\u062f \u0627\u0644\u0627\u062e\u062a\u0631\u0627\u0642 + \u0633\u064a\u0648\u0644\u0629 \u0641\u0648\u0642 \u0627\u0644\u0645\u062a\u0648\u0633\u0637</span>';
    st.appendChild(hd);
    if (!list.length) {
      var none = document.createElement('div');
      none.className = 'egxms-none';
      none.textContent = '\u0645\u0641\u064a\u0634 \u0641\u0631\u0635 \u0627\u0644\u0646\u0647\u0627\u0631\u062f\u0629';
      st.appendChild(none);
    } else {
      var row = document.createElement('div'); row.className = 'egxms-row';
      list.forEach(function (r) { row.appendChild(card(r.sym, { zone: r.zone, t1: r.t1, s: r.s })); });
      st.appendChild(row);
    }
    scr.insertBefore(st, scr.firstChild);
  }
  setInterval(build, 1500);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();
