/* 4.7.371 — القناص: قايمة واحدة مرتّبة (جاهز للدخول ← مستني سعر أحسن ← تحت المراقبة ← الباقي)
   وحالة السهم في شيب صغير بدل البانر الأصفر العريض. إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxSniperOrder) return; window.__egxSniperOrder = 1;
  var st = document.createElement('style'); st.id = 'egx-so-css';
  st.textContent =
    '.egx-pane .egx-st{white-space:nowrap!important;max-width:100%!important;overflow:hidden;text-overflow:ellipsis;display:inline-block;vertical-align:middle;line-height:1.5!important;padding:2px 10px!important}' +
    '.egx-pane .egx-st.sq-wait{font-size:0!important;background:rgba(255,216,74,.13)!important;color:#ffd84a!important;border-color:rgba(255,216,74,.42)!important}' +
    '.egx-pane .egx-st.sq-wait::after{content:"استنى تأكيد";font-size:11.5px;font-weight:900;white-space:nowrap;line-height:1.5}' +
    '.egx-pane .egx-st.sq-ready{background:rgba(61,220,132,.16)!important;color:#3ddc84!important;border-color:rgba(61,220,132,.5)!important}' +
    '.egx-pane .egx-st.sq-weak{background:rgba(233,185,73,.12)!important;color:#e9b949!important;border-color:rgba(233,185,73,.38)!important}' +
    '.egx-pane .egx-st.sq-watch{background:rgba(255,255,255,.07)!important;color:#cfc4dd!important;border-color:rgba(255,255,255,.18)!important}';
  document.head.appendChild(st);
  function rank(t) {
    if (/جاهز للدخول/.test(t)) return 0;
    if (/أحسن/.test(t)) return 1;
    if (/شمعة/.test(t)) return 2;
    return 3;
  }
  var last = 0, busy = false;
  function apply() {
    if (busy) return; busy = true;
    try {
      var rows = [].slice.call(document.querySelectorAll('.egx-pane .egx-strow'));
      if (!rows.length) { busy = false; return; }
      var i, r, c, t, k, want, conts = [], caps = [];
      var sorted = [];
      for (i = 0; i < rows.length; i++) {
        r = rows[i]; c = r.querySelector('.egx-st');
        t = c ? (c.textContent || '') : ''; k = rank(t);
        want = k === 0 ? 'sq-ready' : (k === 1 ? 'sq-weak' : (k === 2 ? 'sq-watch' : 'sq-wait'));
        if (c && !c.classList.contains(want)) {
          c.classList.remove('sq-wait', 'sq-ready', 'sq-weak', 'sq-watch');
          c.classList.add(want);
        }
        var p = r.parentElement;
        if (p && conts.indexOf(p) < 0) { conts.push(p); caps.push(0); }
        if (p) caps[conts.indexOf(p)]++;
        sorted.push({ r: r, k: k, i: i });
      }
      if (conts.length < 1) { busy = false; return; }
      sorted.sort(function (a, b) { return a.k - b.k || a.i - b.i; });
      var same = true;
      for (i = 0; i < sorted.length; i++) { if (sorted[i].r !== rows[i]) { same = false; break; } }
      if (same) { busy = false; return; }
      last = Date.now();
      var idx = 0;
      for (var ci = 0; ci < conts.length; ci++) {
        var end = idx + caps[ci];
        for (i = idx; i < end; i++) conts[ci].appendChild(sorted[i].r);
        idx = end;
      }
    } catch (e) {}
    busy = false;
  }
  function quick() {
    try {
      var cs = document.querySelectorAll('.egx-pane .egx-st');
      for (var i = 0; i < cs.length; i++) {
        var c = cs[i], t = c.textContent || '';
        var k = rank(t), want = k === 0 ? 'sq-ready' : (k === 1 ? 'sq-weak' : (k === 2 ? 'sq-watch' : 'sq-wait'));
        if (!c.classList.contains(want)) { c.classList.remove('sq-wait', 'sq-ready', 'sq-weak', 'sq-watch'); c.classList.add(want); }
      }
    } catch (e) {}
  }
  function tick() { if (Date.now() - last < 400) return; apply(); }
  function boot() {
    apply();
    try { new MutationObserver(function (ms) {
      var fast = false;
      for (var j = 0; j < ms.length; j++) { var tg = ms[j].target; if (ms[j].type === 'characterData' || (tg && tg.classList && tg.classList.contains('egx-st'))) { fast = true; break; } }
      if (fast) quick();
      for (var i = 0; i < ms.length; i++) { if (ms[i].type === 'childList' && ms[i].addedNodes.length) { setTimeout(tick, 150); return; } }
    }).observe(document.body, { childList: true, subtree: true, characterData: true }); } catch (e) {}
    try { setInterval(tick, 1200); } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
