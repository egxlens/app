/* 4.7.371 — القناص: قايمة واحدة مرتّبة (جاهز للدخول ← مستني سعر أحسن ← تحت المراقبة ← الباقي)
   وحالة السهم في شيب صغير بدل البانر الأصفر العريض. إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxSniperOrder) return; window.__egxSniperOrder = 1;
  var st = document.createElement('style'); st.id = 'egx-so-css';
  st.textContent =
    'body .egx-st{white-space:nowrap!important;max-width:100%!important;overflow:hidden;text-overflow:ellipsis;display:inline-block;vertical-align:middle;line-height:1.5!important;padding:2px 10px!important}' +
    'body .egx-st[data-sq="wait"]{font-size:0!important;background:rgba(255,216,74,.13)!important;color:#ffd84a!important;border-color:rgba(255,216,74,.42)!important}' +
    'body .egx-st[data-sq="wait"]::after{content:"استنى تأكيد";font-size:11.5px;font-weight:900;white-space:nowrap;line-height:1.5}' +
    'body .egx-st[data-sq="ready"]{background:rgba(61,220,132,.16)!important;color:#3ddc84!important;border-color:rgba(61,220,132,.5)!important}' +
    'body .egx-st[data-sq="weak"]{background:rgba(233,185,73,.12)!important;color:#e9b949!important;border-color:rgba(233,185,73,.38)!important}' +
    'body .egx-st[data-sq="watch"]{background:rgba(255,255,255,.07)!important;color:#cfc4dd!important;border-color:rgba(255,255,255,.18)!important}';
  document.head.appendChild(st);
  function keepLast(){ try{ if(document.head.lastElementChild!==st) document.head.appendChild(st); }catch(e){} }
  function rank(t) {
    if (/جاهز للدخول/.test(t)) return 0;
    if (/أحسن/.test(t)) return 1;
    if (/شمعة/.test(t)) return 2;
    return 3;
  }
  function gkey(r) {
    var p = r.closest ? r.closest('.egx-pane') : null;
    if (p) return p;
    var pa = r.closest ? r.closest('[id^="egxPA"]') : null;
    if (pa) return pa;
    return r.parentElement;
  }
  var last = 0, busy = false;
  function apply() {
    if (busy) return; busy = true;
    try {
      var rows = [].slice.call(document.querySelectorAll('.egx-strow'));
      if (!rows.length) { busy = false; return; }
      var i, r, c, t, k, want, conts = [], caps = [], gs = [];
      var sorted = [];
      for (i = 0; i < rows.length; i++) {
        r = rows[i]; c = r.querySelector('.egx-st');
        t = c ? (c.textContent || '') : ''; k = rank(t);
        want = k === 0 ? 'ready' : (k === 1 ? 'weak' : (k === 2 ? 'watch' : 'wait'));
        if (c && c.getAttribute('data-sq') !== want) c.setAttribute('data-sq', want);
        var g = gkey(r), p = r.parentElement;
        if (p && conts.indexOf(p) < 0) { conts.push(p); caps.push(0); gs.push(g); }
        if (p) caps[conts.indexOf(p)]++;
        sorted.push({ r: r, k: k, i: i, g: g });
      }
      if (conts.length < 1) { busy = false; return; }
      sorted.sort(function (a, b) { return a.k - b.k || a.i - b.i; });
      /* sort inside each group only: rows never move between tabs or blocks */
      var groups = [];
      for (i = 0; i < sorted.length; i++) {
        var gi = groups.map(function (x) { return x.g; }).indexOf(sorted[i].g);
        if (gi < 0) { groups.push({ g: sorted[i].g, rows: [sorted[i].r] }); }
        else groups[gi].rows.push(sorted[i].r);
      }
      var changed = false;
      for (var gi2 = 0; gi2 < groups.length; gi2++) {
        var G = groups[gi2];
        var cur = [].slice.call(rows).filter(function (x) { return gkey(x) === G.g; });
        for (i = 0; i < G.rows.length; i++) { if (G.rows[i] !== cur[i]) { changed = true; break; } }
      }
      if (!changed) { busy = false; return; }
      last = Date.now();
      for (var gi3 = 0; gi3 < groups.length; gi3++) {
        var G2 = groups[gi3];
        var contsIn = [];
        for (i = 0; i < G2.rows.length; i++) { var pp = G2.rows[i].parentElement; if (contsIn.indexOf(pp) < 0) contsIn.push(pp); }
        var capsIn = contsIn.map(function (c) { return [].slice.call(c.children).filter(function (x) { return x.classList && x.classList.contains('egx-strow'); }).length; });
        var idx = 0;
        for (var ci = 0; ci < contsIn.length; ci++) {
          var end = idx + capsIn[ci];
          for (i = idx; i < end; i++) contsIn[ci].appendChild(G2.rows[i]);
          idx = end;
        }
      }
    } catch (e) {}
    busy = false;
  }
  function quick() {
    try {
      var cs = document.querySelectorAll('.egx-st');
      for (var i = 0; i < cs.length; i++) {
        var c = cs[i], t = c.textContent || '';
        var k = rank(t), want = k === 0 ? 'ready' : (k === 1 ? 'weak' : (k === 2 ? 'watch' : 'wait'));
        if (c.getAttribute('data-sq') !== want) c.setAttribute('data-sq', want);
      }
    } catch (e) {}
  }
  function tick() { keepLast(); if (Date.now() - last < 400) return; apply(); }
  function boot() {
    keepLast(); apply();
    try { new MutationObserver(function (ms) {
      var fast = false;
      for (var j = 0; j < ms.length; j++) { var tg = ms[j].target; if (ms[j].type === 'characterData' || ms[j].type === 'attributes' || (tg && tg.classList && tg.classList.contains('egx-st'))) { fast = true; break; } }
      if (fast) quick();
      for (var i = 0; i < ms.length; i++) { if (ms[i].type === 'childList' && ms[i].addedNodes.length) { setTimeout(tick, 150); return; } }
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['class'] }); } catch (e) {}
    try { setInterval(tick, 1200); } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
