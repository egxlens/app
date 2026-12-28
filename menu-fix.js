/* 4.7.315 — لينكات شاشة «مضاربة»: التنقّل بميكانيزم التطبيق نفسه (egx_view_v1 + الهاش)،
   والتمرير للقسم المطلوب بمشاهدة تغيّر الحاوية (MutationObserver + resize) بدل مؤقت ثابت:
   يعيد التطبيق كل مرة الطول يتغير لحد ما يثبت ثانيتين، بسقف ٣٠ ثانية، ويتقفل مع أي لمسة من المستخدم.
   النية بتتحفظ في sessionStorage وتتنفّذ تاني في أي تحميل جديد، وبتتشال بس بعد ما التمرير يوصل فعلًا.
   إضافة بس: مفيش تعديل على أي دالة موجودة. */
(function () {
  'use strict';
  var SLUG = { sniper: 'qannas', chart: 'chart', home: 'home', tools: 'tools', wallet: 'port' };
  var MAP = {
    'bubble:القناص': { tab: 'sniper' },
    'bubble:تحت المراقبة': { tab: 'sniper', texts: ['أسهم تحت المراقبة', 'تحت المراقبة'] },
    'bubble:الشارت الحي': { tab: 'chart' },
    'bubble:نتيجة الفرص': { tab: 'sniper', texts: ['فرص النهاردة', 'نتيجة الفرص'] },
    'id:egxSessTile': { tab: 'home', id: 'egxSess', texts: ['الجلسات الخمسة'] },
    'bubble:الطياري': { tab: 'tools', texts: ['أسهم الطياري'] },
    'bubble:أدوات': { tab: 'tools' }
  };
  var KEY = 'egxd_scroll', SESS_KEY = 'egxd_sess', MAX_MS = 30000, STABLE_MS = 2000, FRESH_MS = 180000;

  function setView(tab) {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      v.tab = tab; v.menu = false;
      if (tab !== 'chart') delete v.sym;
      sessionStorage.setItem('egx_view_v1', JSON.stringify(v));
    } catch (e) {}
  }

  function saveIntent(plan) {
    try {
      sessionStorage.setItem(KEY, JSON.stringify({ tab: plan.tab, texts: plan.texts || [], id: plan.id || '', at: Date.now() }));
    } catch (e) {}
  }

  function clearIntent() { try { sessionStorage.removeItem(KEY); } catch (e) {} }

  function go(plan) {
    try { sessionStorage.removeItem('egxd_pending'); } catch (e) {}
    setView(plan.tab);
    if (plan.texts || plan.id) saveIntent(plan); else clearIntent();
    var base = location.pathname.replace(/[^\/]*$/, '');
    location.href = base + '#/' + (SLUG[plan.tab] || 'home');
    if (plan.texts || plan.id) setTimeout(function () { runScroll(plan); }, 400);
  }

  function findAnchor(spec) {
    var k, i, e, rr, t;
    if (spec.id) {
      e = document.getElementById(spec.id);
      if (e) { rr = e.getBoundingClientRect(); if (e.offsetParent || rr.height > 0) return e; }
    }
    var list = spec.texts || [];
    var els = [].slice.call(document.querySelectorAll('div,section,h3,h4,span,b,strong,.egx-stsec,.egx-sec-title'));
    for (k = 0; k < list.length; k++) {
      var txt = list[k];
      for (i = 0; i < els.length; i++) {
        e = els[i];
        if (e.children && e.children.length > 4) continue;
        rr = e.getBoundingClientRect();
        if (!e.offsetParent && rr.height === 0) continue;
        t = (e.textContent || '').trim();
        if (t.indexOf(txt) === 0 && t.length < 60) return e;
      }
    }
    return null;
  }

  function runScroll(spec) {
    if (!spec || (!spec.id && !(spec.texts && spec.texts.length))) return;
    var start = Date.now(), lastH = -1, lastChange = Date.now();
    var done = false, mo = null, iv = null, pending = false;

    function stop() {
      if (done) return;
      done = true;
      if (mo) { try { mo.disconnect(); } catch (e) {} }
      if (iv) clearInterval(iv);
      clearIntent();
    }

    function apply() {
      if (done) return;
      if (Date.now() - start > MAX_MS) { stop(); return; }
      if (spec.tab) {
        var want = '#/' + (SLUG[spec.tab] || 'home');
        if (location.hash && location.hash !== want) { stop(); return; }
      }
      var h = document.documentElement.scrollHeight;
      if (h !== lastH) { lastH = h; lastChange = Date.now(); }
      var t = findAnchor(spec);
      if (t) {
        var r = t.getBoundingClientRect();
        if (r.top < -24 || r.top > 150) {
          try { t.scrollIntoView({ block: 'start' }); } catch (e) { t.scrollIntoView(); }
        }
        var onScreen = r.top >= -24 && r.top <= 150;
        if (onScreen && Date.now() - lastChange > STABLE_MS && Date.now() - start > 3000) { stop(); return; }
      }
    }

    function schedule() {
      if (done || pending) return;
      pending = true;
      setTimeout(function () { pending = false; apply(); }, 120);
    }

    try {
      mo = new MutationObserver(schedule);
      mo.observe(document.documentElement, { childList: true, subtree: true, characterData: true, attributes: true });
    } catch (e) {}
    window.addEventListener('resize', schedule);
    iv = setInterval(apply, 400);
    var end = function () { stop(); };
    try {
      document.addEventListener('touchstart', end, { passive: true, once: true });
      document.addEventListener('wheel', end, { passive: true, once: true });
      document.addEventListener('mousedown', end, { passive: true, once: true });
      document.addEventListener('keydown', end, { once: true });
    } catch (e) {}
    setTimeout(stop, MAX_MS + 500);
    apply();
  }

  function pendingScroll() {
    var raw = null;
    try { raw = sessionStorage.getItem(KEY); } catch (e) {}
    if (!raw) return;
    var spec = null;
    try { spec = JSON.parse(raw); } catch (e) {}
    if (!spec || (spec.at && Date.now() - spec.at > FRESH_MS)) { clearIntent(); return; }
    runScroll(spec);
  }

  function openSess(tries) {
    tries = tries || 0;
    var t = document.getElementById('egxSessTile');
    if (t) {
      try { t.click(); } catch (e) {}
      setTimeout(function () {
        var p = document.getElementById('egxSessPage');
        if (p && p.classList && p.classList.contains('on')) { try { sessionStorage.removeItem(SESS_KEY); } catch (e2) {} return; }
        if (tries < 14) openSess(tries + 1);
      }, 260);
      return;
    }
    if (tries < 24) setTimeout(function () { openSess(tries + 1); }, 250);
  }

  function pendingSess() {
    var raw = null;
    try { raw = sessionStorage.getItem(SESS_KEY); } catch (e) {}
    if (!raw) return;
    var at = parseInt(raw, 10) || 0;
    if (Date.now() - at > FRESH_MS) { try { sessionStorage.removeItem(SESS_KEY); } catch (e) {} return; }
    openSess(0);
  }

  function openPlan(tries) {
    tries = tries || 0;
    if (typeof window.__egxPlanOpen === 'function') { try { window.__egxPlanOpen(); return; } catch (e) {} }
    if (tries < 12) setTimeout(function () { openPlan(tries + 1); }, 250);
  }

  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('.egxd-links a[data-dest]') : null;
    if (!a) return;
    if (a.getAttribute('data-dest') === 'pd:open') {
      e.preventDefault();
      e.stopPropagation();
      if (e.stopImmediatePropagation) e.stopImmediatePropagation();
      openPlan(0);
      return;
    }
    if (a.getAttribute('data-dest') === 'id:egxSessTile') {
      e.preventDefault();
      e.stopPropagation();
      if (e.stopImmediatePropagation) e.stopImmediatePropagation();
      try { sessionStorage.setItem(SESS_KEY, String(Date.now())); } catch (e3) {}
      if (location.hash !== '#/home') {
        setView('home');
        location.href = location.pathname.replace(/[^\/]*$/, '') + '#/home';
      } else { openSess(0); }
      return;
    }
    var plan = MAP[a.getAttribute('data-dest')];
    if (!plan) return;
    e.preventDefault();
    e.stopPropagation();
    if (e.stopImmediatePropagation) e.stopImmediatePropagation();
    go(plan);
  }, true);

  function boot() { pendingScroll(); pendingSess(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
