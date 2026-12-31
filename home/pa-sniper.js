/* 4.7.308 — قسم «فرص برايس أكشن» بنفس كومبوننت كروت القناص (نفس الكلاسات: egx-strow / egx-st / n / egx-rr / egx-why / lv)
   عشان مفيش شكل مميز ولا ستايل مختلف. الترتيب بالقوة: عائد/مخاطرة + نص لكل تأكيد + نص لأنها على مستوى.
   إضافة بس: مفيش شاشة ولا دالة موجودة اتعدلت، ومفيش CSS جديد للكروت. */
(function () {
  'use strict';
  var MOUNTED_SIG = '';
  if (window.__egxPA) return; window.__egxPA = 1;
  var DATA = null, LOADING = false, FAILED = false, MOUNTED_KEY = '', MOUNTED_SIG = '';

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
  function L(x) { return '\u2066' + x + '\u2069'; }

  /* حجم الصفقة: السهم السلبي عند التطبيق = حجم صغير ٤–٥٪، غير كده عادي (٢٠٪ بتأكيدين، ١٠٪ بتأكيد واحد) */
  function sizeTxt(sym, cf) {
    var neg = false;
    try { var cs = window.__egxCS && window.__egxCS[sym]; if (cs && cs.st === 'dn') neg = true; } catch (e) {}
    if (neg) return { t: 'حجم صغير 4–5%', c: 'dn' };
    return { t: 'حجم عادي ' + ((cf != null && cf >= 2) ? '20%' : '10%'), c: 'up' };
  }
  function sizeChip(sym, cf) {
    var z = sizeTxt(sym, cf);
    return '<span class="egx-cst egx-pz ' + z.c + '" data-sym="' + sym + '" data-cf="' + (cf == null ? 1 : cf) + '">' + z.t + '</span>';
  }
  function fixSizes() {
    try {
      var els = document.querySelectorAll('.egx-pz');
      for (var i = 0; i < els.length; i++) {
        var el = els[i], sym = el.getAttribute('data-sym'), cf = +(el.getAttribute('data-cf') || 1);
        var z = sizeTxt(sym, cf);
        if (el.textContent !== z.t) { el.textContent = z.t; el.className = 'egx-cst egx-pz ' + z.c; }
      }
    } catch (e) {}
  }

  /* نفس ماركب row() بتاع التطبيق بالحرف */
  function readyRow(r) {
    var up = (r.e && r.g != null) ? (r.g - r.e) / r.e * 100 : null;
    var dn = (r.e && r.x != null) ? (r.e - r.x) / r.e * 100 : null;
    var rrTxt = (r.rr == null) ? '—' : (Math.round(r.rr * 100) / 100).toFixed(2);
    return '<div class="egx-strow rd"><div class="t"><b>' + r.s + '</b>'
      + '<span class="egx-cst up">' + (r.t || '') + '</span>'
      + '<span class="egx-st ready">جاهز للدخول</span>' + sizeChip(r.s, r.cf) + '</div>'
      + '<div class="egx-why">' + (r.w || '') + '</div>'
      + '<div class="n"><span>دخول <b>' + px(r.e) + '</b></span>'
      + '<span>هدف 1 <b>' + (r.g == null ? '—' : px(r.g)) + '</b></span>'
      + (r.g2 == null ? '' : '<span>هدف ٢ <b>' + px(r.g2) + '</b></span>')
      + '<span>وقف <b>' + px(r.x) + '</b></span></div>'
      + (up == null ? '' : '<div class="egx-rr">ربح متوقع <b>' + L(up.toFixed(1) + '٪') + '</b> · خسارة متوقعة <b>'
        + L(dn.toFixed(1) + '٪') + '</b> · العائد/المخاطرة <b>' + L(rrTxt) + '</b></div>')
      + '</div>';
  }
  function weakRow(r) {
    var up = (r.e && r.g != null) ? (r.g - r.e) / r.e * 100 : null;
    var dn = (r.e && r.x != null) ? (r.e - r.x) / r.e * 100 : null;
    var rrTxt = (r.rr == null) ? '—' : (Math.round(r.rr * 100) / 100).toFixed(2);
    return '<div class="egx-strow"><div class="t"><b>' + r.s + '</b>'
      + '<span class="egx-cst">' + (r.t || '') + '</span>'
      + '<span class="egx-st wait">مستني سعر أحسن</span>' + sizeChip(r.s, r.cf) + '</div>'
      + '<div class="egx-why">' + (r.r || '') + '</div>'
      + '<div class="n"><span>دخول <b>' + px(r.e) + '</b></span>'
      + '<span>هدف 1 <b>' + (r.g == null ? '—' : px(r.g)) + '</b></span>'
      + (r.g2 == null ? '' : '<span>هدف ٢ <b>' + px(r.g2) + '</b></span>')
      + '<span>وقف <b>' + px(r.x) + '</b></span></div>'
      + (up == null ? '' : '<div class="egx-rr">ربح متوقع <b>' + L(up.toFixed(1) + '٪') + '</b> · خسارة متوقعة <b>'
        + L(dn.toFixed(1) + '٪') + '</b> · العائد/المخاطرة <b>' + L(rrTxt) + '</b></div>')
      + '</div>';
  }
  function watchRow(r) {
    return '<div class="egx-strow"><div class="t"><b>' + r.s + '</b>'
      + '<span class="egx-st none">مستني شمعة</span></div>'
      + '<div class="lv">المستوى ' + px(r.l) + '</div>'
      + '<div class="egx-why">' + (r.t || '') + ' · ' + (r.w || '') + '</div></div>';
  }

  function build(d) {
    var ready = (d.ready || []).slice().sort(function (a, b) { return (b.sc || 0) - (a.sc || 0); });
    var weak = (d.weak || []).slice().sort(function (a, b) { return (b.sc || 0) - (a.sc || 0); });
    var watch = (d.watch || []).slice().sort(function (a, b) { return (b.l || 0) - (a.l || 0); });
    var h = '<div class="egx-stsec"><b>فرص برايس أكشن</b><em>' + ready.length + ' فرصة · جلسة ' + arDate(d.session) + '</em></div>';
    h += '<div class="egx-why">الترتيب بالأقوى: عائد/مخاطرة + نص لكل تأكيد + نص لأن الإشارة على مستوى</div>';
    h += ready.length ? ready.map(readyRow).join('') : '<div class="egx-why">مفيش فرصة مكتملة على آخر جلسة</div>';
    var w = '<div class="egx-stsec"><b>تحت المراقبة — الإعداد كامل ومستني سعر أحسن</b><em>' + weak.length + ' سهم</em></div>';
    w += weak.length ? weak.map(weakRow).join('') : '<div class="egx-why">مفيش</div>';
    w += '<div class="egx-stsec"><b>تحت المراقبة — مستني شمعة</b><em>' + watch.length + ' سهم</em></div>';
    w += watch.length ? watch.map(watchRow).join('') : '<div class="egx-why">مفيش</div>';
    return { ready: h, watch: w };
  }

  function load(cb) {
    if (!DATA && window.__PA_DATA) DATA = window.__PA_DATA;
    if (DATA) { cb(DATA); return; }
    if (LOADING) { setTimeout(function () { load(cb); }, 200); return; }
    if (FAILED) return;
    LOADING = true;
    fetch('../pa-sniper.json?t=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) { DATA = d; LOADING = false; cb(d); })
      .catch(function () { LOADING = false; FAILED = true; });
  }

  function mount() {
    var box = document.getElementById('egx-states');
    if (!box || !box.parentNode) return;
    var pane = box.parentNode;
    var bar = document.querySelector('.egx-appbar');
    var app = bar ? bar.parentNode : null;
    var key = box.getAttribute('data-k') || '';
    var top0 = document.getElementById('egxPAready');
    var placed = (bar && app) ? (top0 && top0.parentNode === app && top0.previousElementSibling === bar)
      : (top0 && pane.firstChild === top0);
    /* 31 Dec 2026 3:26am (أحمد): كان بيبني القسمين من أول وجديد كل ٩٠٠ مللي لأن الفحص كان
       بيتشرط على «مكان» العنصر بالظبط، والقناص بيرتّب صفوفه في نفس الوقت → رعشة (٦٦٨ تغيير
       في ٦ ثواني). بقى الفحص: العنصرين موجودين في الصفحة + نفس بصمة البيانات → مفيش كتابة. */
    var sig = key + '|' + (box.children ? box.children.length : 0);
    if (top0 && document.getElementById('egxPAwatch') && MOUNTED_KEY === key
      && top0.isConnected && document.getElementById('egxPAwatch').isConnected
      && MOUNTED_SIG === sig) return;
    load(function (d) {
      var html = build(d);
      var top = document.getElementById('egxPAready');
      if (!top) { top = document.createElement('div'); top.id = 'egxPAready'; }
      top.innerHTML = html.ready;
      fixSizes();
      if (bar && app) {
        if (top.parentNode !== app || top.previousElementSibling !== bar) app.insertBefore(top, bar.nextSibling);
      } else if (pane.firstChild !== top) pane.insertBefore(top, pane.firstChild);
      top.style.paddingTop = document.getElementById('egx-cu-zone') ? '38px' : '0';
      var bot = document.getElementById('egxPAwatch');
      if (!bot) { bot = document.createElement('div'); bot.id = 'egxPAwatch'; }
      bot.innerHTML = html.watch;
      fixSizes();
      if (box.nextSibling !== bot) pane.insertBefore(bot, box.nextSibling);
      MOUNTED_KEY = box.getAttribute('data-k') || '';
      MOUNTED_SIG = MOUNTED_KEY + '|' + (box.children ? box.children.length : 0);
    });
  }

  setInterval(mount, 900);
  setInterval(fixSizes, 1500);
  document.addEventListener('DOMContentLoaded', mount);
  window.addEventListener('popstate', function () { MOUNTED_KEY = ''; setTimeout(mount, 300); });
})();
