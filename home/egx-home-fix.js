/* 31 Dec 2026 (أحمد): إصلاحات الرئيسية — إضافة بس، مش لمس أي كود قديم.
   1) رقم واحد للاتجاه: حساب واحد، تقريب واحد، والشريط والزرار بيقروا منه.
   2) المدرج تلاتة دايمًا: أعلى 3 كسبانين في الجلسة.
   3) الشريط بيغطي السوق كله: طالع + نازل + ثابت = 100٪.
   6) «آخر تحديث» تحت الصفحة.
   5) تنظيف الرابط من أي سهم/تاب قديم. */
(function () {
  'use strict';
  var DONE = false;

  function pct(part, total) { return total ? Math.round(part * 100 / total) : 0; }

  function counts(P) {
    var up = 0, dn = 0, fl = 0;
    Object.keys(P || {}).forEach(function (k) {
      if (/_r\d+$/i.test(k)) return;
      var r = P[k] || {}, c = r.closePrice, p = r.prevClose;
      if (c == null || !p) return;
      if (c > p) up++; else if (c < p) dn++; else fl++;
    });
    var total = up + dn + fl;
    var a = pct(up, total), b = pct(dn, total), f = pct(fl, total);
    var diff = 100 - (a + b + f);
    if (diff) { /* الفرق كله يروح على أكبر شريحة، مش على الثابت */
      if (a >= b && a >= f) a += diff; else if (b >= a && b >= f) b += diff; else f += diff;
    }
    return { up: up, dn: dn, fl: fl, total: total, pu: a, pd: b, pf: f };
  }

  function writeStrip(k) {
    var up = document.getElementById('egxdUp'), dn = document.getElementById('egxdDn');
    var g = document.getElementById('egxdG'), r = document.getElementById('egxdR'), f = document.getElementById('egxdF');
    if (up) up.textContent = 'طالع ' + k.pu + '٪';
    if (dn) dn.textContent = 'نازل ' + k.pd + '٪';
    if (g) g.style.width = k.pu + '%';
    if (r) r.style.width = k.pd + '%';
    if (f) f.style.width = k.pf + '%';
  }

  function writeGauge(k) {
    var b = document.querySelector('.egx-gg-b');
    if (!b) return;
    var g = b.querySelector('.g'), f = b.querySelector('.f'), r = b.querySelector('.r');
    if (g) { g.textContent = 'طالع ' + k.pu + '%'; g.style.flexGrow = k.pu; }
    if (r) { r.textContent = 'نازل ' + k.pd + '%'; r.style.flexGrow = k.pd; }
    if (f) { f.style.flexGrow = k.pf; }
    try { b.setAttribute('aria-label', 'الأسهم الطالعة ' + k.pu + ' في المية، والنازلة ' + k.pd); } catch (e) {}
  }

  function podium(S) {
    var stage = document.querySelector('#egx-podium .stage');
    if (!stage) return;
    var P = S.EGX_SNAPSHOT_PRICES || {};
    var rows = Object.keys(P).filter(function (k) { return !/_r\d+$/i.test(k); }).map(function (k) {
      var r = P[k] || {}, c = r.closePrice, p = r.prevClose;
      if (c == null || !p || c <= p) return null;
      return { sym: k, name: r.nameA || '', chg: (c - p) / p * 100 };
    }).filter(Boolean).sort(function (a, b) { return b.chg - a.chg; }).slice(0, 3);
    if (!rows.length) return;

    function card(x, rank) {
      var cls = 'p' + (rank === 1 ? ' first' : '');
      return '<div class="' + cls + '" data-symbol="' + x.sym + '">' +
        '<div class="cup">🏆</div><div class="rk">' + rank + '</div>' +
        '<b>' + x.sym + '</b><small>' + (x.name || '') + '</small>' +
        '<span class="ch up">+' + x.chg.toFixed(2) + '%</span></div>';
    }
    /* الترتيب على الشاشة (RTL): التاني يمين ← الأول في النص ← التالت شمال */
    var order = [];
    if (rows[1]) order.push(card(rows[1], 2));
    order.push(card(rows[0], 1));
    if (rows[2]) order.push(card(rows[2], 3));
    stage.innerHTML = order.join('');
  }

  function stamp(S) {
    var pane = document.querySelector('.egx-pane') || document.body;
    var el = document.getElementById('egx-updated');
    var d = (S && (S.SNIPER_LAST_DATE || S.SNIPER_AT)) || '';
    if (!el) {
      el = document.createElement('div');
      el.id = 'egx-updated';
      el.style.cssText = 'text-align:center;font-size:11px;color:#8b93a8;padding:14px 0 6px;direction:rtl';
      pane.appendChild(el);
    }
    var txt = 'آخر تحديث: ' + d;
    if (el.textContent !== txt) el.textContent = txt;
  }

  function cleanUrl() {
    try {
      var u = new URL(location.href), ch = false;
      ['s', 'tab'].forEach(function (k) { if (u.searchParams.has(k)) { u.searchParams.delete(k); ch = true; } });
      if (ch) history.replaceState(null, '', u.toString());
    } catch (e) {}
  }

  function run() {
    fetch('../snap.json?fx=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (S) {
        var k = counts(S.EGX_SNAPSHOT_PRICES || {});
        writeStrip(k);
        writeGauge(k);
        podium(S);
        stamp(S);
        cleanUrl();
        DONE = true;
      })
      .catch(function () {});
  }

  /* تمريرتان بس — مفيش مراقبين ولا مؤقتات متكررة، عشان الصفحة تستقر */
  setTimeout(run, 1200);
  setTimeout(run, 3200);
})();
