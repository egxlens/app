/* 4.7.307 — قسم «برايس أكشن» جوه شاشة القناص نفسها:
   فوق: فرص الدخول اللي جاية من مستوى فعلي.
   القناص القديم زي ما هو (الخطط المثبتة + فرص النهاردة + سطر تحت المراقبة) — مفيش أي لمس ليه.
   تحت: الإعدادات الكاملة اللي مستنية سعر أحسن، وبعدها اللي مستنية شمعة.
   إضافة بس: مفيش شاشة ولا دالة موجودة اتعدلت. الأرقام بتيجي جاهزة من pa-sniper.json. */
(function () {
  'use strict';
  if (window.__egxPA) return; window.__egxPA = 1;
  var DATA = null, LOADING = false, FAILED = false, MOUNTED_KEY = '';

  function css() {
    if (document.getElementById('egxpa-css')) return;
    var s = document.createElement('style');
    s.id = 'egxpa-css';
    s.textContent = ''
      + 'body #egxPAready,body #egxPAwatch{direction:rtl;font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif}'
      + 'body #egxPAready{margin:0 0 12px}'
      + 'body #egxPAwatch{margin:10px 0 0}'
      + 'body #egxPAready .pa-sec,body #egxPAwatch .pa-sec{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin:12px 2px 8px}'
      + 'body #egxPAready .pa-sec b,body #egxPAwatch .pa-sec b{font-size:14.5px;font-weight:900;color:#e3b95b}'
      + 'body #egxPAready .pa-sec em,body #egxPAwatch .pa-sec em{font-style:normal;font-size:11px;color:#a99bc4;font-weight:700}'
      + 'body #egxPAready .pa-card{padding:11px 13px;margin:0 0 9px;border:1px solid rgba(227,185,91,.45);border-radius:17px;'
      + 'background:linear-gradient(135deg,rgba(227,185,91,.13),rgba(227,185,91,.04))}'
      + 'body #egxPAready .pa-top{display:flex;align-items:center;justify-content:space-between;gap:8px}'
      + 'body #egxPAready .pa-sym{font-size:16px;font-weight:900;letter-spacing:.4px}'
      + 'body #egxPAready .pa-tag{font-size:10px;font-weight:800;color:#ffd60a;background:rgba(255,214,10,.10);'
      + 'border:1px solid rgba(255,214,10,.35);border-radius:999px;padding:3px 8px;white-space:nowrap}'
      + 'body #egxPAready .pa-name{font-size:10.5px;color:#a99bc4;margin:2px 0 8px}'
      + 'body #egxPAready .pa-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}'
      + 'body #egxPAready .pa-grid div{background:rgba(0,0,0,.28);border:1px solid rgba(255,255,255,.09);border-radius:9px;padding:5px 7px}'
      + 'body #egxPAready .pa-grid i{display:block;font-style:normal;font-size:9.5px;color:#a99bc4;margin-bottom:2px}'
      + 'body #egxPAready .pa-grid b{display:block;font-size:13px;font-weight:800;direction:ltr;unicode-bidi:isolate;text-align:right;font-variant-numeric:tabular-nums}'
      + 'body #egxPAready .pa-grid .ok b{color:#3ddc84}'
      + 'body #egxPAready .pa-why{margin-top:6px;font-size:10px;color:#a99bc4;line-height:1.55}'
      + 'body #egxPAwatch .pa-mini{padding:8px 10px;margin:0 0 6px;border:1px solid rgba(255,255,255,.10);border-radius:12px;background:#150f22}'
      + 'body #egxPAwatch .pa-mrow{display:flex;align-items:baseline;gap:7px;flex-wrap:wrap}'
      + 'body #egxPAwatch .pa-sym{font-size:13.5px;font-weight:900}'
      + 'body #egxPAwatch .pa-tag{font-size:9.5px;font-weight:800;color:#ffd60a;background:rgba(255,214,10,.10);'
      + 'border:1px solid rgba(255,214,10,.35);border-radius:999px;padding:2px 7px;white-space:nowrap}'
      + 'body #egxPAwatch .pa-rr{margin-inline-start:auto;font-size:10px;font-weight:800;color:#ffb020;direction:ltr;font-variant-numeric:tabular-nums}'
      + 'body #egxPAwatch .pa-nums{display:flex;gap:10px;flex-wrap:wrap;margin-top:4px;font-size:10px;color:#a99bc4}'
      + 'body #egxPAwatch .pa-nums b{color:#f2eefb;font-size:11.5px;direction:ltr;unicode-bidi:isolate;font-variant-numeric:tabular-nums;margin-inline-start:5px}'
      + 'body #egxPAwatch .pa-reason{margin-top:4px;font-size:9.5px;color:#ffb020}'
      + 'body #egxPAwatch .pa-w{display:flex;gap:6px;align-items:baseline;padding:5px 9px;margin:0 0 4px;'
      + 'border:1px solid rgba(255,255,255,.09);border-radius:9px;background:#120d1e;font-size:10.5px}'
      + 'body #egxPAwatch .pa-w .pa-sym{font-size:11.5px}'
      + 'body #egxPAwatch .pa-lvl{direction:ltr;unicode-bidi:isolate;font-variant-numeric:tabular-nums}'
      + 'body #egxPAwatch .pa-why2{margin-inline-start:auto;color:#a99bc4;font-size:9.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
      + 'body #egxPAwatch .pa-empty{font-size:11px;color:#a99bc4;padding:6px 2px}';
    document.head.appendChild(s);
  }

  function px(v) {
    if (v == null || !isFinite(v)) return '—';
    return (Math.round(v * 1000) / 1000).toFixed(3).replace(/0+$/, '').replace(/\.$/, '');
  }
  function arDate(d) {
    var p = String(d || '').split('-');
    if (p.length !== 3) return d || '';
    var m = { '01': 'يناير', '02': 'فبراير', '03': 'مارس', '04': 'أبريل', '05': 'مايو', '06': 'يونيو', '07': 'يوليو', '08': 'أغسطس', '09': 'سبتمبر', '10': 'أكتوبر', '11': 'نوفمبر', '12': 'ديسمبر' };
    return (+p[2]) + ' ' + (m[p[1]] || p[1]);
  }

  function card(r) {
    return '<div class="pa-card"><div class="pa-top"><span class="pa-sym">' + r.s + '</span>'
      + '<span class="pa-tag">' + (r.t || '') + '</span></div>'
      + '<div class="pa-name">' + (r.n || '') + '</div><div class="pa-grid">'
      + '<div><i>المستوى</i><b>' + px(r.l) + '</b></div>'
      + '<div><i>دخول</i><b>' + px(r.e) + '</b></div>'
      + '<div><i>وقف</i><b>' + px(r.x) + '</b></div>'
      + '<div><i>هدف</i><b>' + px(r.g) + '</b></div>'
      + '<div class="ok"><i>عائد/مخاطرة</i><b>' + (r.rr == null ? '—' : (Math.round(r.rr * 100) / 100).toFixed(2)) + '</b></div>'
      + '</div><div class="pa-why">' + (r.w || '') + '</div></div>';
  }
  function mini(r) {
    return '<div class="pa-mini"><div class="pa-mrow"><span class="pa-sym">' + r.s + '</span>'
      + '<span class="pa-tag">' + (r.t || '') + '</span>'
      + '<span class="pa-rr">RR ' + (r.rr == null ? '—' : (Math.round(r.rr * 100) / 100).toFixed(2)) + '</span></div>'
      + '<div class="pa-nums"><span>مستوى<b>' + px(r.l) + '</b></span><span>دخول<b>' + px(r.e) + '</b></span>'
      + '<span>وقف<b>' + px(r.x) + '</b></span><span>هدف<b>' + px(r.g) + '</b></span></div>'
      + (r.r ? '<div class="pa-reason">' + r.r + '</div>' : '') + '</div>';
  }
  function wrow(r) {
    return '<div class="pa-w"><span class="pa-sym">' + r.s + '</span><span class="pa-tag">' + (r.t || '') + '</span>'
      + '<span class="pa-lvl">' + px(r.l) + '</span><span class="pa-why2">' + (r.w || '') + '</span></div>';
  }

  function build(d) {
    var ready = '<div class="pa-sec"><b>فرص برايس أكشن</b><em>' + ((d.ready || []).length) + ' فرصة · جلسة ' + arDate(d.session) + '</em></div>';
    ready += (d.ready && d.ready.length) ? d.ready.map(card).join('')
      : '<div class="pa-empty">مفيش فرصة مكتملة على آخر جلسة</div>';

    var watch = '<div class="pa-sec"><b>تحت المراقبة — الإعداد كامل ومستني سعر أحسن</b><em>' + ((d.weak || []).length) + ' سهم</em></div>';
    watch += (d.weak && d.weak.length) ? d.weak.map(mini).join('') : '<div class="pa-empty">مفيش</div>';
    watch += '<div class="pa-sec"><b>تحت المراقبة — مستني شمعة</b><em>' + ((d.watch || []).length) + ' سهم</em></div>';
    watch += (d.watch && d.watch.length) ? d.watch.map(wrow).join('') : '<div class="pa-empty">مفيش</div>';
    return { ready: ready, watch: watch };
  }

  function load(cb) {
    if (!DATA && window.__PA_DATA) DATA = window.__PA_DATA;
    if (DATA) { cb(DATA); return; }
    if (LOADING) { setTimeout(function () { load(cb); }, 200); return; }
    if (FAILED) return;
    LOADING = true;
    fetch('pa-sniper.json?t=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) { DATA = d; LOADING = false; cb(d); })
      .catch(function () { LOADING = false; FAILED = true; });
  }

  function mount() {
    css();
    var box = document.getElementById('egx-states');
    if (!box || !box.parentNode) return;
    var pane = box.parentNode;
    var bar = document.querySelector('.egx-appbar');
    var app = bar ? bar.parentNode : null;
    var key = box.getAttribute('data-k') || '';
    var top0 = document.getElementById('egxPAready');
    var placed = bar && app ? (top0 && top0.parentNode === app && top0.previousElementSibling === bar)
      : (top0 && pane.firstChild === top0);
    if (top0 && document.getElementById('egxPAwatch') && MOUNTED_KEY === key && placed
      && box.nextSibling && box.nextSibling.id === 'egxPAwatch') return;
    load(function (d) {
      var html = build(d);
      var top = document.getElementById('egxPAready');
      if (!top) { top = document.createElement('div'); top.id = 'egxPAready'; }
      top.innerHTML = html.ready;
      if (bar && app) {
        if (top.parentNode !== app || top.previousElementSibling !== bar) app.insertBefore(top, bar.nextSibling);
      } else if (pane.firstChild !== top) pane.insertBefore(top, pane.firstChild);
      top.style.paddingTop = document.getElementById('egx-cu-zone') ? '38px' : '0';
      var bot = document.getElementById('egxPAwatch');
      if (!bot) { bot = document.createElement('div'); bot.id = 'egxPAwatch'; }
      bot.innerHTML = html.watch;
      if (box.nextSibling !== bot) box.parentNode.insertBefore(bot, box.nextSibling);
      MOUNTED_KEY = box.getAttribute('data-k') || '';
    });
  }

  setInterval(mount, 900);
  document.addEventListener('DOMContentLoaded', mount);
  window.addEventListener('popstate', function () { MOUNTED_KEY = ''; setTimeout(mount, 300); });
})();
