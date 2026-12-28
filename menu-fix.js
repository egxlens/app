/* 4.7.309 — إصلاح لينكات شاشة «مضاربة»: كانت كلها بتدوّر على .egx-bubble بالاسم،
   والبابل اتشال من الرئيسية فبقيت كلها بترجع للرئيسية أو تقف. الشغل هنا إضافة بس:
   بنمسك الضغطة قبل معالج التطبيق وننقّل بالميكانيزم اللي التطبيق نفسه بيستخدمه
   (egx_view_v1 + الهاش)، وبعد الرندر بنعمل تمرير للقسم المطلوب لو موجود. */
(function () {
  'use strict';
  var SLUG = { sniper: 'qannas', chart: 'chart', home: 'home', tools: 'tools', wallet: 'wallet' };
  var MAP = {
    'bubble:القناص': { tab: 'sniper' },
    'bubble:تحت المراقبة': { tab: 'sniper', scroll: 'watch' },
    'bubble:الشارت الحي': { tab: 'chart' },
    'bubble:نتيجة الفرص': { tab: 'sniper' },
    'id:egxSessTile': { tab: 'home', scroll: 'egxSess' },
    'bubble:الطياري': { tab: 'sniper' },
    'bubble:أدوات': { tab: 'tools' }
  };

  function setView(tab) {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      v.tab = tab; v.menu = false;
      if (tab !== 'chart') delete v.sym;
      sessionStorage.setItem('egx_view_v1', JSON.stringify(v));
    } catch (e) {}
  }

  function go(plan) {
    try { sessionStorage.removeItem('egxd_pending'); } catch (e) {}
    setView(plan.tab);
    if (plan.scroll) { try { sessionStorage.setItem('egxd_scroll', plan.scroll); } catch (e) {} }
    var base = location.pathname.replace(/[^\/]*$/, '');
    location.href = base + '#/' + (SLUG[plan.tab] || 'home');
  }

  function doScroll(kind) {
    var t = null;
    if (kind === 'egxSess') t = document.getElementById('egxSess');
    else if (kind === 'watch') {
      var els = [].slice.call(document.querySelectorAll('div,section,h3,h4'));
      for (var i = 0; i < els.length; i++) {
        var tx = (els[i].textContent || '').trim();
        if (tx.indexOf('تحت المراقبة') === 0 && tx.length < 40) { t = els[i]; break; }
      }
    }
    if (t && t.scrollIntoView) { try { t.scrollIntoView({ block: 'start' }); } catch (e) { t.scrollIntoView(); } }
  }

  function pendingScroll() {
    var k = null;
    try { k = sessionStorage.getItem('egxd_scroll'); } catch (e) {}
    if (!k) return;
    try { sessionStorage.removeItem('egxd_scroll'); } catch (e) {}
    var tries = 0;
    var t = setInterval(function () {
      tries++;
      doScroll(k);
      if (tries > 20) clearInterval(t);
    }, 250);
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('.egxd-links a[data-dest]') : null;
    if (!a) return;
    var plan = MAP[a.getAttribute('data-dest')];
    if (!plan) return;
    e.preventDefault();
    e.stopPropagation();
    if (e.stopImmediatePropagation) e.stopImmediatePropagation();
    go(plan);
  }, true);

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', pendingScroll);
  else pendingScroll();
})();
