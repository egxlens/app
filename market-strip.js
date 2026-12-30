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
      '#egx-mstrip .egxms-t{display:block;font-size:13px;font-weight:900;color:#FFD84A}' +
      '#egx-mstrip .egxms-b{display:block;font-size:10.5px;line-height:1.6;color:#CFC4DD;opacity:.92;margin-top:2px}' +
      '#egx-mstrip .egxms-row{display:flex;gap:8px;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:none}' +
      '#egx-mstrip .egxms-row::-webkit-scrollbar{display:none}' +
      '#egx-mstrip .egxm-c{flex:0 0 auto;min-width:132px;border-radius:12px;padding:8px 10px;font-size:11.5px;line-height:1.5;' +
      'cursor:pointer;direction:rtl;text-align:right;border:1px solid rgba(61,220,132,.45);background:rgba(61,220,132,.08)}' +
      '#egx-mstrip .egxm-c b{display:block;font-size:13px;font-weight:900;color:#FFD84A;margin-bottom:2px}' +
      '#egx-mstrip .egxm-c span{display:block;opacity:.92;white-space:nowrap}' +
      '#egx-mstrip .egxm-c .s{color:#FF9B9B}';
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
  /* 31 Dec 2026 1:33am (أحمد): الشباك = نفس قايمة فرص الدخول في القناص بالظبط،
     من نفس المصدر (__egxReadySyms اللي القناص بيحسبها). مفيش تعريف تاني للجاهز هنا. */
  function readyList(S) {
    try { if (window.__egxReadySyms && window.__egxReadySyms.length) return window.__egxReadySyms.slice(); } catch (e) {}
    /* آخر قايمة معروفة من القناص (نفس المصدر) — عشان الشباك يبان لو المستخدم فتح السوق الأول */
    try { var c = localStorage.getItem('egx_ready_v1'); if (c) return c.split(',').filter(function (x) { return x; }); } catch (e) {}
    /* 31 Dec 2026 1:58am (أحمد): الشباك ممنوع يختفي وهو فيه فرص — بديل من البيانات نفسها:
       جاهز في STATES + السعر جوّه نطاق الدخول. (ده أوسع من قايمة القناص لحد ما البيلد يطلّع قايمة جاهزة موحّدة) */
    var out = [], ST = (S && S.STATES && S.STATES.s) || {}, C = (S && S.CARDS) || {}, P = (S && S.EGX_SNAPSHOT_PRICES) || {};
    Object.keys(C).forEach(function (sym) {
      var t = ST[sym], c2 = C[sym];
      if (!t || t.state !== 'ready' || !c2 || !c2.ok || !c2.zone || c2.zone.length !== 2) return;
      var px = P[sym] && P[sym].closePrice != null ? Number(P[sym].closePrice) : null;
      if (!(px > 0)) return;
      if (px >= Number(c2.zone[0]) && px <= Number(c2.zone[1])) out.push(sym);
    });
    return out;
  }
  function build() {
    var scr = document.querySelector('.egxd-scr[data-scr="market"]');
    var old = document.getElementById('egx-mstrip');
    if (!scr) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
    var S = window.__EGX_SNAPD || {};
    var list = readyList(S);
    var sig = list.join(',');
    if (old) {
      if (window.__egxStripSig === sig) return;
      if (old.parentNode) old.parentNode.removeChild(old);
    }
    if (!list.length) return;
    window.__egxStripSig = sig;
    css();
    var st = document.createElement('div'); st.id = 'egx-mstrip';
    var hd = document.createElement('div'); hd.className = 'egxms-h';
    hd.innerHTML = '<span class="egxms-t">فرص القناص</span>' +
      '<span class="egxms-b">القناص مبني على: السعر جوّه منطقة الدخول + شمعة تأكيد بعد الاختراق + سيولة فوق المتوسط</span>';
    st.appendChild(hd);
    var row = document.createElement('div'); row.className = 'egxms-row';
    list.forEach(function (sym) { row.appendChild(card(sym, (S.CARDS || {})[sym])); });
    st.appendChild(row);
    scr.insertBefore(st, scr.firstChild);
  }
  setInterval(build, 1500);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();
