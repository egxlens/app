/* 31 Dec 2026 1:02am (أحمد): «شباك» أفقي فوق قايمة القناص — الفرص المتاحة للدخول
   + الأسهم اللي جاهزة الجلسة الجاية. يتولّد مرة واحدة، والدوسة بترمز السهم نفسه. */
;(function () {
  'use strict';
  function num(x) { var n = Number(x); return isFinite(n) ? String(n >= 1 ? Math.round(n * 100) / 100 : Math.round(n * 1000) / 1000) : ''; }
  function openSym(sym) {
    try {
      sessionStorage.setItem('egx_nav_intent', '1');
      sessionStorage.setItem('egx_view_v1', JSON.stringify({ tab: 'chart', sym: sym, menu: false, mp: null }));
      var u = new URL(location.href); u.searchParams.set('tab', 'chart'); u.searchParams.set('s', sym);
      location.replace(u.toString());
    } catch (e) {}
  }
  function card(sym, kind, C) {
    var d = document.createElement('div');
    d.className = 'egxs-c ' + kind;
    d.setAttribute('data-symbol', sym);
    var h = '<b>' + sym + '</b>';
    if (C && C.zone && C.zone.length === 2) h += '<span>\u062f\u062e\u0648\u0644 \u2066' + num(C.zone[0]) + ' \u2013 ' + num(C.zone[1]) + '\u2069</span>';
    if (C && C.t1 != null) h += '<span>\u0647\u062f\u0641 \u0661 ' + num(C.t1) + '</span>';
    if (C && C.s != null) h += '<span class="s">\u0648\u0642\u0641 ' + num(C.s) + '</span>';
    if (kind === 'tom') h += '<em>\u062c\u0627\u0647\u0632 \u0628\u0643\u0631\u0629</em>';
    d.innerHTML = h;
    d.addEventListener('click', function (ev) {
      try { ev.stopPropagation(); ev.preventDefault(); } catch (e) {}
      openSym(d.getAttribute('data-symbol') || sym);
    });
    return d;
  }
  function css() {
    if (document.getElementById('egx-strip-css')) return;
    var c = document.createElement('style'); c.id = 'egx-strip-css';
    c.textContent = '#egx-strip{display:flex;gap:8px;overflow-x:auto;overflow-y:hidden;padding:8px 2px 10px;margin:0 0 6px;direction:rtl;-webkit-overflow-scrolling:touch;scrollbar-width:none}' +
      '#egx-strip::-webkit-scrollbar{display:none}' +
      '#egx-strip .egxs-c{flex:0 0 auto;min-width:120px;border-radius:12px;padding:8px 10px;font-size:11.5px;line-height:1.55;cursor:pointer;direction:rtl;text-align:right;border:1px solid rgba(255,255,255,.14);background:rgba(255,255,255,.05)}' +
      '#egx-strip .egxs-c b{display:block;font-size:13px;font-weight:900;color:#FFD84A;margin-bottom:2px}' +
      '#egx-strip .egxs-c span{display:block;opacity:.9}' +
      '#egx-strip .egxs-c .s{color:#FF9B9B}' +
      '#egx-strip .egxs-c.in{border-color:rgba(61,220,132,.45);background:rgba(61,220,132,.08)}' +
      '#egx-strip .egxs-c.tom{border-color:rgba(255,216,74,.45);background:rgba(255,216,74,.07)}' +
      '#egx-strip .egxs-c.tom em{display:block;font-style:normal;font-size:10px;color:#FFD84A;margin-top:3px}';
    (document.head || document.documentElement).appendChild(c);
  }
  function build() {
    var box = document.getElementById('egx-states');
    var old = document.getElementById('egx-strip');
    if (!box) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
    if (old) return;
    var rows = [].slice.call(box.querySelectorAll('.egx-strow'));
    if (rows.length < 5) return;
    /* لازم نستنى التصنيف يخلص — قبل كده كل الصفوف لسه من غير data-egx-grp */
    if (!box.querySelector('.egx-strow[data-egx-grp="in"]')) { window.__egxStripWait = (window.__egxStripWait || 0) + 1; if (window.__egxStripWait < 14) return; }
    var S = window.__EGX_SNAPD || {}, CARDS = S.CARDS || {};
    var ready = [], tom = [];
    rows.forEach(function (r) {
      var b = r.querySelector('.t b'); if (!b) return;
      var sym = (b.textContent || '').trim().toUpperCase(); if (!sym) return;
      var g = r.getAttribute('data-egx-grp');
      var txt = (r.textContent || '');
      if (g === 'in') { if (ready.indexOf(sym) < 0) ready.push(sym); }
      else if (tom.length < 12 && tom.indexOf(sym) < 0 && /\u0627\u0633\u062a\u0646\u0649 \u062a\u0623\u0643\u064a\u062f|\u0639\u0644\u0649 \u0648\u0634|\u0627\u062e\u062a\u0631\u0627\u0642/.test(txt)) { tom.push(sym); }
    });
    if (!ready.length && !tom.length) return;
    css();
    var st = document.createElement('div'); st.id = 'egx-strip';
    ready.forEach(function (s) { st.appendChild(card(s, 'in', CARDS[s])); });
    tom.forEach(function (s) { st.appendChild(card(s, 'tom', CARDS[s])); });
    box.parentNode.insertBefore(st, box);
  }
  setInterval(build, 1500);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();
