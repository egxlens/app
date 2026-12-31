/* 4.7.383 — ثبات تبويب القناص: العناصر اللي بتتخفي على القناص (محفظة استثمارية، قرار النهاردة، إلخ)
   بتتخفي بقاعدة CSS بـ !important بدل ستايل إنلاين. التطبيق لما يعيد الرسم كان بيرجّعها فتتحرك
   القايمة 72px كل شوية (الرعشة). إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxNoFlicker) return; window.__egxNoFlicker = 1;
  var SEL = ['#egxInvBar', '#egxso', '#egxPastPlansBtn', '#egxStandingBtn', '#egxSess', '#egxLiq2',
    '.egx-tt-foot', '.egx-pane .egx-stamp', '.egx-pane .egx-sec-intro', '.egx-pane .egx-mstate'];
  var st = document.createElement('style');
  st.id = 'egx-nf-css';
  st.textContent = SEL.map(function (s) { return 'html[data-egx-sniper] ' + s; }).join(',') + '{display:none!important}';
  function ensureStyle() {
    try { if (document.head && document.head.lastElementChild !== st) document.head.appendChild(st); } catch (e) {}
  }
  /* دالة جديدة: التبويب المفتوح هو القناص؟ بنعتمد على زرار التبويب النشط (class="on").
     لو مفيش زرار نشط (وقت الرسم) بنسيب الحالة زي ما هي ومش بنغيّر حاجة. */
  function decide() {
    try {
      var b = document.querySelector('.egx-tabs button.on');
      if (!b) return null;
      return /القناص/.test(b.textContent || '');
    } catch (e) { return null; }
  }
  function sync() {
    ensureStyle();
    try {
      var on = decide();
      var de = document.documentElement;
      if (on === null) return;
      if (on) { if (!de.hasAttribute('data-egx-sniper')) de.setAttribute('data-egx-sniper', '1'); }
      else if (de.hasAttribute('data-egx-sniper')) de.removeAttribute('data-egx-sniper');
    } catch (e) {}
  }
  function boot() {
    sync();
    try { setInterval(sync, 700); } catch (e) {}
    try {
      document.addEventListener('click', function () { setTimeout(sync, 60); setTimeout(sync, 450); }, true);
    } catch (e) {}
    try { window.addEventListener('hashchange', function () { setTimeout(sync, 60); }); } catch (e) {}
    try { window.addEventListener('popstate', function () { setTimeout(sync, 60); }); } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
