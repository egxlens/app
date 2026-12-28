/* 4.7.314 — إصلاح لينكات شاشة «مضاربة» (تكملة 4.7.309): التنقّل بالميكانيزم اللي التطبيق
   نفسه بيستخدمه (egx_view_v1 + الهاش)، والتمرير للقسم المطلوب بيدور عليه بنص العنوان
   ويعيد المحاولة لحد ما الرندر يخلص. إضافة بس: مفيش تعديل على أي دالة موجودة. */
(function () {
  'use strict';
  var SLUG = { sniper: 'qannas', chart: 'chart', home: 'home', tools: 'tools', wallet: 'wallet' };
  var MAP = {
    'bubble:القناص': { tab: 'sniper' },
    'bubble:تحت المراقبة': { tab: 'sniper', texts: ['أسهم تحت المراقبة', 'تحت المراقبة'] },
    'bubble:الشارت الحي': { tab: 'chart' },
    'bubble:نتيجة الفرص': { tab: 'sniper', texts: ['نتيجة الفرص', 'فرص النهاردة'] },
    'id:egxSessTile': { tab: 'home', id: 'egxSess' },
    'bubble:الطياري': { tab: 'sniper', texts: ['أسهم الطياري'] },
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
    try {
      if (plan.texts || plan.id) sessionStorage.setItem('egxd_scroll', JSON.stringify({ texts: plan.texts || [], id: plan.id || '' }));
      else sessionStorage.removeItem('egxd_scroll');
    } catch (e) {}
    var base = location.pathname.replace(/[^\/]*$/, '');
    location.href = base + '#/' + (SLUG[plan.tab] || 'home');
    if (plan.texts || plan.id) setTimeout(function () { runScroll(plan); }, 500);
  }

  function findAnchor(list) {
    var els = [].slice.call(document.querySelectorAll('div,section,h3,h4,span,b,strong'));
    for (var k = 0; k < list.length; k++) {
      var txt = list[k];
      for (var i = 0; i < els.length; i++) {
        var e = els[i];
        if (e.children && e.children.length > 4) continue;
        var rr = e.getBoundingClientRect();
        if (!e.offsetParent && rr.height === 0) continue;
        var t = (e.textContent || '').trim();
        if (t.indexOf(txt) === 0 && t.length < 60) return e;
      }
    }
    return null;
  }

  function runScroll(spec) {
    var ticks = 0, stopped = false;
    var iv = setInterval(function () {
      if (stopped) { clearInterval(iv); return; }
      ticks++;
      var t = null;
      if (spec.id) {
        t = document.getElementById(spec.id);
        if (t) { var ir = t.getBoundingClientRect(); if (!t.offsetParent && ir.height === 0) t = null; }
      } else t = findAnchor(spec.texts || []);
      if (t) {
        var r = t.getBoundingClientRect();
        if (r.top < -24 || r.top > 150) {
          try { t.scrollIntoView({ block: 'start' }); } catch (e) { t.scrollIntoView(); }
        }
      }
      if (ticks > 240) clearInterval(iv);
    }, 250);
    var stop = function () { stopped = true; };
    try {
      document.addEventListener('touchstart', stop, { passive: true, once: true });
      document.addEventListener('wheel', stop, { passive: true, once: true });
      document.addEventListener('keydown', stop, { once: true });
    } catch (e) {}
  }

  function pendingScroll() {
    var raw = null;
    try { raw = sessionStorage.getItem('egxd_scroll'); } catch (e) {}
    if (!raw) return;
    try { sessionStorage.removeItem('egxd_scroll'); } catch (e) {}
    var spec = null;
    try { spec = JSON.parse(raw); } catch (e) {}
    if (!spec) return;
    runScroll(spec);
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
