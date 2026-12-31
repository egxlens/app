/* 4.7.309 — «صفقة متكاملة»: كارت جوه شاشة المضاربة تحت القناص بيفتح شاشة تحسب
   توزيع فلوس المستخدم على أسهم القناص. إضافة بس: مفيش تعديل على أي شاشة أو دالة
   موجودة، ومفيش أي قفل أو شرط دخول — الشاشة بتفتح لكل مشترك. */
(function () {
  'use strict';

  var MIN_CAP = 5000;          // أقل مبلغ للخطة
  var MAX_PER_STOCK = 0.15;    // سقف السهم الواحد من رأس المال
  var MIN_PRICE = 1;           // السهم اللي سعره أقل من جنيه يستبعد
  var MAX_PER_SECTOR = 2;      // أقصى سهمين من نفس القطاع
  var MIN_RR = 1;              // إعداد ضعيف (rr أقل من ١) مش بيدخل الخطة
  var BAD_HISTORY = { RUBX: 1, EASB: 1, GTWL: 1, MPRC: 1 };   // نفس UNTRUSTED_HISTORY في بناء البيانات
  var LV = {
    low:  { pct: 0.005, max: 6, label: 'حذر' },
    mid:  { pct: 0.01,  max: 8, label: 'متوازن' },
    high: { pct: 0.02,  max: 5, label: 'هجومي' }
  };

  /* الحساب — دالة نقية عشان تتختبر لوحدها على أي عدد أسهم */
  function calc(cap, lvKey, rate, minFee, stocks) {
    var lv = LV[lvKey] || LV.mid;
    var out = { ok: false, rows: [], cap: cap, used: 0, cash: cap, risk: 0, fee: 0, lv: lv, small: false, filtered: 0 };
    if (!(cap >= MIN_CAP)) { out.small = true; return out; }
    var riskPer = cap * lv.pct;
    var capPer = cap * MAX_PER_STOCK;
    var cands = [];
    (stocks || []).forEach(function (s) {
      var e = +s.e, x = +s.x, g = +s.g;
      if (!(e > 0) || !(x > 0) || !(g > 0) || x >= e || g <= e) return;
      if (e < MIN_PRICE) { out.filtered++; return; }
      var sharesRisk = Math.floor(riskPer / (e - x));
      var sharesCap = Math.floor(capPer / e);
      var shares = Math.min(sharesRisk, sharesCap);
      if (shares < 1) { out.filtered++; return; }
      var cost = shares * e;
      var profit = shares * (g - e);
      /* العمولة مش داخلة في الحساب خالص (قرار أحمد) — الأرقام قبل عمولة الوسيط. */
      cands.push({ s: s, shares: shares, cost: cost, risk: shares * (e - x), profit: profit, fee: 0, rr: (+s.rr || 0) });
    });
    cands.sort(function (a, b) { return b.rr - a.rr; });
    var secCount = {}, chosen = [], used = 0;
    for (var i = 0; i < cands.length && chosen.length < lv.max; i++) {
      var c = cands[i];
      var sec = c.s.sec || 'غير مصنّف';
      if ((secCount[sec] || 0) >= MAX_PER_SECTOR) continue;
      if (used + c.cost > cap) {
        var fit = Math.floor((cap - used) / c.s.e);
        if (fit < 1) continue;
        var cost2 = fit * c.s.e;
        c = { s: c.s, shares: fit, cost: cost2, risk: fit * (c.s.e - c.s.x), profit: fit * (c.s.g - c.s.e), fee: 0, rr: c.rr };
      }
      secCount[sec] = (secCount[sec] || 0) + 1;
      chosen.push(c); used += c.cost;
    }
    var risk = 0, fee = 0;
    chosen.forEach(function (c) { risk += c.risk; fee += c.fee; });
    out.ok = chosen.length > 0;
    out.rows = chosen; out.used = used; out.cash = cap - used; out.risk = risk; out.fee = fee;
    return out;
  }

  if (typeof window !== 'undefined') window.__egxPlanCalc = calc;
  if (typeof document === 'undefined') return;   // اختبار في نود: الحساب بس

  var DATA = null, LVL = 'mid', OPEN = false, MOUNT_KEY = '';
  function num(x) { var v = parseFloat(String(x).replace(/[^0-9.]/g, '')); return isFinite(v) ? v : 0; }
  function fm(x) { return Math.round(x).toLocaleString('en-US'); }
  function L(x) { return '\u2066' + x + '\u2069'; }

  function sectorOf(sym) {
    try {
      var p = (window.__EGX_SNAPD && window.__EGX_SNAPD.EGX_SNAPSHOT_PRICES) || {};
      var r = p[sym] || {};
      return r.sectorA || 'غير مصنّف';
    } catch (e) { return 'غير مصنّف'; }
  }
  function nameOf(sym) {
    try {
      var p = (window.__EGX_SNAPD && window.__EGX_SNAPD.EGX_SNAPSHOT_PRICES) || {};
      var r = p[sym] || {};
      return r.nameA || sym;
    } catch (e) { return sym; }
  }

  function load(cb) {
    if (DATA) { cb(DATA); return; }
    fetch('../pa-sniper.json?t=' + Date.now(), { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var list = [];
        /* الجودة الأول: بناخد من «جاهز للدخول» بس (إعداد مكتمل)، مش من weak ولا watch،
           والترتيب زي ما هو (نفس ترتيب قوة القناص). */
        var tayari = {};
        try {
          (window.__EGX_SNAPD && window.__EGX_SNAPD.TAYARI_LIST || []).forEach(function (t) {
            var sym = typeof t === 'string' ? t : (t && (t.sym || t.s));
            if (sym) tayari[sym] = 1;
          });
        } catch (e) {}
        (d.ready || []).forEach(function (r) {
          /* استبعاد الأسهم الخطرة والبيانات المشكوك فيها والإعداد الناقص */
          if (tayari[r.s] || BAD_HISTORY[r.s]) return;
          if (+r.rr < MIN_RR) return;
          if (r.r && String(r.r).trim()) return;
          list.push({ s: r.s, n: r.n || nameOf(r.s), sec: sectorOf(r.s), e: r.e, x: r.x, g: r.g, rr: r.rr, t: r.t, w: r.w, l: r.l });
        });
        DATA = list; cb(DATA);
      })
      .catch(function () { cb([]); });
  }

  var CSS = ''
    + '.pd-open{margin:10px 0 4px;background:linear-gradient(135deg,#2a1846,#1a1030);border:1px solid rgba(255,212,0,.45);border-radius:16px;padding:12px 14px;display:flex;align-items:center;gap:10px;cursor:pointer}'
    + '.pd-open .ic{width:34px;height:34px;border-radius:11px;background:rgba(255,212,0,.15);display:flex;align-items:center;justify-content:center;font-size:17px}'
    + '.pd-open .tx{flex:1;min-width:0}.pd-open .tx b{display:block;font-size:14px;color:#FFD400}'
    + '.pd-open .tx span{display:block;font-size:11px;color:rgba(255,255,255,.6);margin-top:2px}'
    + '.pd-open .go{font-size:18px;color:rgba(255,255,255,.5)}'
    + '#pdWrap{position:fixed;inset:0;z-index:2147483000;background:#0d0717;overflow-y:auto;display:none;padding:34px 12px 26px}'
    + '#pdWrap.on{display:block}'
    + '#pdWrap .pd-h{display:flex;align-items:center;gap:10px;margin-bottom:6px}'
    + '#pdWrap .pd-h b{font-size:18px;font-weight:800;flex:1;line-height:2;padding:4px 0;color:#f3ecff;overflow:visible}'
    + '#pdWrap .pd-why{font-size:11.5px;line-height:1.55;color:rgba(255,255,255,.72);background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.10);border-radius:10px;padding:6px 9px;margin:2px 0 8px}'
    + '#pdWrap .pd-histwrap{margin:2px 0 10px}'
    + '#pdWrap .pd-hist{display:flex;gap:6px}'
    + '#pdWrap .pd-box{flex:1;min-width:0;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.14);border-radius:11px;padding:7px 4px;text-align:center;cursor:pointer}'
    + '#pdWrap .pd-box span{display:block;font-size:10px;color:rgba(255,255,255,.6)}'
    + '#pdWrap .pd-box b{display:block;font-size:12px;margin-top:3px}'
    + '#pdWrap .pd-b-win{border-color:rgba(60,220,130,.55);background:rgba(60,220,130,.10)}#pdWrap .pd-b-win b{color:#4ade80}'
    + '#pdWrap .pd-b-loss{border-color:rgba(255,90,110,.55);background:rgba(255,90,110,.10)}#pdWrap .pd-b-loss b{color:#ff6b81}'
    + '#pdWrap .pd-b-open{border-color:rgba(255,212,0,.45);background:rgba(255,212,0,.08)}#pdWrap .pd-b-open b{color:#FFD400}'
    + '#pdWrap .pd-sum2{margin-top:10px;background:rgba(255,212,0,.08);border:1px solid rgba(255,212,0,.35);border-radius:12px;padding:9px 12px}'
    + '#pdWrap .pd-sum2 .k{display:flex;justify-content:space-between;font-size:12.5px}'
    + '#pdWrap .pd-sum2 b{color:#FFD400}'
    + '#pdWrap .pd-take{width:100%;margin-top:10px;background:linear-gradient(135deg,#FFD400,#f0b400);border:0;border-radius:13px;color:#241a00;font-size:15px;font-weight:800;padding:12px 0}'
    + '#pdWrap .pd-ok{margin:8px 0;background:rgba(60,220,130,.12);border:1px solid rgba(60,220,130,.5);color:#4ade80;border-radius:11px;padding:8px 12px;font-size:12.5px;font-weight:700}'
    + '#pdWrap .pd-x{width:34px;height:34px;border-radius:10px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.16);color:#fff;font-size:16px}'
    + '#pdWrap .pd-sub{font-size:11.5px;color:rgba(255,255,255,.55);margin-bottom:10px}'
    + '#pdWrap .pd-card{background:radial-gradient(120% 90% at 50% 0%,#22142f 0%,#150c24 55%,#100a1a 100%);border:1px solid rgba(123,59,255,.30);border-radius:16px;padding:12px}'
    + '#pdWrap .pd-lbl{font-size:11px;color:rgba(255,255,255,.55);margin-bottom:5px}'
    + '#pdWrap .pd-amt{display:flex;gap:8px;align-items:center}'
    + '#pdWrap .pd-amt input{flex:1;min-width:0;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.16);border-radius:11px;color:#fff;font-size:20px;font-weight:800;padding:9px 12px;direction:ltr;text-align:right}'
    + '#pdWrap .pd-q{display:flex;gap:6px;margin-top:8px}'
    + '#pdWrap .pd-q button{flex:1;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.14);border-radius:10px;color:#fff;font-size:12px;font-weight:700;padding:7px 0}'
    + '#pdWrap .pd-q button.on{background:rgba(255,212,0,.14);border-color:rgba(255,212,0,.55);color:#FFD400}'
    + '#pdWrap .pd-seg{display:flex;gap:6px;margin-top:4px}'
    + '#pdWrap .pd-seg button{flex:1;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.14);border-radius:11px;color:rgba(255,255,255,.8);font-size:12.5px;font-weight:700;padding:9px 0}'
    + '#pdWrap .pd-seg button.on{background:rgba(255,212,0,.14);border-color:rgba(255,212,0,.6);color:#FFD400}'
    + '#pdWrap .pd-seg button i{display:block;font-style:normal;font-size:9.5px;font-weight:600;color:rgba(255,255,255,.45);margin-top:2px}'
    + '#pdWrap .pd-seg button.on i{color:rgba(255,212,0,.75)}'
    + '#pdWrap .pd-row2{display:flex;gap:8px;margin-top:10px}#pdWrap .pd-row2 .f{flex:1}'
    + '#pdWrap .pd-row2 input{width:100%;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);border-radius:10px;color:#fff;font-size:13px;padding:8px 10px;direction:ltr;text-align:right}'
    + '#pdWrap .pd-warn{margin-top:12px;background:rgba(255,107,122,.10);border:1px solid rgba(255,107,122,.45);border-radius:14px;padding:12px;font-size:12.5px;line-height:1.7;color:#ffd7db}'
    + '#pdWrap .pd-srow{display:flex;align-items:center;gap:8px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.08);border-radius:13px;padding:9px 10px;margin-top:8px}'
    + '#pdWrap .pd-srow .sym{font-size:14px;font-weight:800;min-width:52px}'
    + '#pdWrap .pd-srow .nm{font-size:10.5px;color:rgba(255,255,255,.55);flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
    + '#pdWrap .pd-srow .sh{font-size:12px;font-weight:700;color:#FFD400;direction:ltr;white-space:nowrap}'
    + '#pdWrap .pd-nums{display:flex;gap:6px;margin-top:7px}'
    + '#pdWrap .pd-n{flex:1;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.07);border-radius:10px;padding:5px 7px;text-align:center}'
    + '#pdWrap .pd-n span{display:block;font-size:9px;color:rgba(255,255,255,.5)}'
    + '#pdWrap .pd-n b{display:block;font-size:12px;font-weight:700;direction:ltr}'
    + '#pdWrap .pd-n.loss b{color:#FF6B7A}#pdWrap .pd-n.win b{color:#22E06A}'
    + '#pdWrap .pd-sum{margin-top:12px;background:rgba(255,212,0,.07);border:1px solid rgba(255,212,0,.32);border-radius:15px;padding:11px}'
    + '#pdWrap .pd-sum .k{display:flex;justify-content:space-between;font-size:12.5px;padding:4px 0;color:rgba(255,255,255,.85)}'
    + '#pdWrap .pd-sum .k b{direction:ltr}'
    + '#pdWrap .pd-sum .big{font-size:14px;font-weight:800;color:#FFD400;border-top:1px solid rgba(255,212,0,.25);margin-top:6px;padding-top:8px}'
    + '#pdWrap .pd-note{margin-top:10px;font-size:10.5px;line-height:1.7;color:rgba(255,255,255,.45)}';

  function addCss() {
    if (document.getElementById('pdCss')) return;
    var st = document.createElement('style');
    st.id = 'pdCss'; st.textContent = CSS;
    document.head.appendChild(st);
  }


  /* ===== سجل الصفقات: نفس تخزين المحفظة السحابي (مفاتيح egxu:<user>: بتتزامن لوحدها) ===== */
  var BARS = null, LASTP = null;
  function uid() { try { var g = JSON.parse(localStorage.getItem('egx_license_v1') || 'null'); return g && g.u ? String(g.u).trim().toLowerCase() : ''; } catch (e) { return ''; } }
  function dkey() { var u = uid(); return (u ? 'egxu:' + u + ':' : '') + 'egx_deals_v1'; }
  function loadDeals() { try { var a = JSON.parse(localStorage.getItem(dkey()) || '[]'); return Array.isArray(a) ? a : []; } catch (e) { return []; } }
  function saveDeals(a) { try { localStorage.setItem(dkey(), JSON.stringify(a.slice(0, 40))); } catch (e) {} }
  function today() { var d = new Date(); var m = ('0' + (d.getMonth() + 1)).slice(-2); var dd = ('0' + d.getDate()).slice(-2); return d.getFullYear() + '-' + m + '-' + dd; }
  function barsReady(cb) {
    if (BARS) { cb(BARS); return; }
    fetch('../bars.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); })
      .then(function (d) { BARS = d && d.bars ? d.bars : {}; cb(BARS); }).catch(function () { BARS = {}; cb(BARS); });
  }
  function closeOn(bars, sym, iso) {
    var arr = bars[sym]; if (!arr || !arr.length) return null;
    var want = +String(iso).replace(/-/g, '');
    for (var i = arr.length - 1; i >= 0; i--) { if (+arr[i][0] === want) return +arr[i][4]; }
    return null;
  }
  function dealState(d, bars) {
    var cost = 0, val = 0, open = false, stop = false;
    (d.rows || []).forEach(function (r) {
      var c = closeOn(bars, r.s, d.d);
      if (c == null) { open = true; return; }
      cost += r.sh * r.e; val += r.sh * c;
      if (c <= r.x) stop = true;
    });
    if (!cost) return { st: 'open', pct: null };
    var pct = (val - cost) / cost * 100;
    return { st: open ? 'open' : (pct >= 0 ? 'win' : 'loss'), pct: pct, stop: stop };
  }
  function histStrip() {
    var list = loadDeals().slice(0, 7);
    if (!list.length) return '';
    var h = '<div class="pd-hist">';
    list.forEach(function (d, i) {
      h += '<div class="pd-box pd-b-open" data-i="' + i + '"><span>' + d.d.slice(8) + '/' + d.d.slice(5, 7) + '</span><b>···</b></div>';
    });
    h += '</div>';
    return h;
  }
  function paintHist() {
    var wrap = document.getElementById('pdHist');
    if (!wrap) return;
    var list = loadDeals().slice(0, 7);
    barsReady(function (bars) {
      var h = '';
      list.forEach(function (d, i) {
        var st = dealState(d, bars);
        var cls = st.st === 'win' ? 'pd-b-win' : (st.st === 'loss' ? 'pd-b-loss' : 'pd-b-open');
        var lbl = st.pct == null ? 'مفتوحة' : ((st.pct >= 0 ? '+' : '') + st.pct.toFixed(1) + '٪');
        h += '<div class="pd-box ' + cls + '" data-i="' + i + '"><span>' + d.d.slice(8) + '/' + d.d.slice(5, 7) + '</span><b>' + lbl + '</b></div>';
      });
      wrap.innerHTML = h || '<div class="pd-lbl">مفيش صفقات محفوظة بعد.</div>';
      var bs = wrap.querySelectorAll('.pd-box');
      for (var i = 0; i < bs.length; i++) bs[i].addEventListener('click', function () { showDeal(+this.getAttribute('data-i'), bars); });
    });
  }
  function showDeal(i, bars) {
    var host = document.getElementById('pdDeal');
    if (!host) return;
    var d = loadDeals()[i];
    if (!d) { host.innerHTML = ''; return; }
    var st = dealState(d, bars);
    var h = '<div class="pd-card"><div class="pd-lbl">صفقة ' + d.d + ' · ' + (st.st === 'win' ? 'كسب' : st.st === 'loss' ? 'خسارة' : 'مفتوحة') + (st.pct == null ? '' : ' · ' + (st.pct >= 0 ? '+' : '') + st.pct.toFixed(1) + '٪') + '</div>';
    (d.rows || []).forEach(function (r) {
      var c = closeOn(bars, r.s, d.d);
      h += '<div class="pd-srow"><div class="sym">' + r.s + '</div><div class="nm">' + fm(r.sh) + ' سهم · دخول ' + r.e + '</div>'
        + '<div class="sh">' + (c == null ? '—' : c) + '</div></div>';
    });
    h += '<div class="pd-note">المقارنة بسعر الإغلاق الرسمي يوم الصفقة، مش آخر تيك.</div></div>';
    host.innerHTML = h;
    paintHist();
  }
  function saveDeal(p) {
    var a = loadDeals();
    a.unshift({ d: today(), cap: p.cap, lv: p.lv.label, risk: Math.round(p.risk), used: Math.round(p.used), at: Date.now(),
      rows: p.rows.map(function (c) { return { s: c.s.s, sh: c.shares, e: c.s.e, x: c.s.x, g: c.s.g }; }) });
    saveDeals(a);
    paintHist();
    var host = document.getElementById('pdDeal');
    if (host) host.innerHTML = '<div class="pd-ok">اتسجلت في صفقاتك ✓</div>';
  }

  function closeScreen() {
    var w = document.getElementById('pdWrap');
    if (w) w.classList.remove('on');
    OPEN = false;
    try { document.documentElement.style.overflow = ''; } catch (e) {}
  }


  /* «ليه اخترناه» — كلام بسيط من نوع الإعداد وسببه، من غير مصطلحات ولا مصادر. */
  function fmtPrice(x) {
    var n = +x; if (!isFinite(n)) return '';
    return (n >= 1 ? Math.round(n * 100) / 100 : Math.round(n * 1000) / 1000).toString();
  }
  function whyLine(s) {
    var t = String(s.t || ''), w = String(s.w || ''), lv = fmtPrice(s.l != null ? s.l : s.x);
    if (t.indexOf('ارتداد') === 0) {
      var why = w.replace('ارتدت من المستوى', '').replace('ارتدوا من المستوى', '').trim();
      return 'ارتد من مستوى ' + lv + (why ? ' — ' + why : '');
    }
    if (t.indexOf('اختراق') === 0) {
      if (t.indexOf('ابتلاعية') >= 0 || w.indexOf('ابتلاعية') >= 0) return 'اخترق مستوى ' + lv + ' بشمعة ابتلاعية شرائية قفلت فوقه';
      return 'اخترق مستوى ' + lv + ' وقفل فوقه، وشمعة التأكيد قفلت فوقه';
    }
    return w || t;
  }
  function renderScreen() {
    var host = document.getElementById('pdOut');
    if (!host) return;
    var cap = num((document.getElementById('pdAmt') || {}).value);
    var rate = 0, minFee = 0;   /* العمولة خارج الحساب */
    var qs = document.querySelectorAll('#pdWrap .pd-q button');
    for (var i = 0; i < qs.length; i++) qs[i].classList.toggle('on', num(qs[i].getAttribute('data-amt')) === cap);
    var ls = document.querySelectorAll('#pdWrap .pd-seg button');
    for (var j = 0; j < ls.length; j++) ls[j].classList.toggle('on', ls[j].getAttribute('data-lv') === LVL);
    if (!DATA) { host.innerHTML = ''; return; }
    var p = calc(cap, LVL, rate, minFee, DATA);
    LASTP = p;
    if (p.small) {
      host.innerHTML = '<div class="pd-warn"><b>المبلغ صغير.</b> أقل مبلغ للخطة ' + fm(MIN_CAP) + ' جنيه.</div>';
      return;
    }
    if (!p.ok) {
      host.innerHTML = '<div class="pd-warn"><b>مفيش سهم يتحسب.</b> مفيش سهم بسعر ووقف وهدف صالحين عند المبلغ ده.</div>';
      return;
    }
    var h = '<div class="pd-card"><div class="pd-lbl">الخطة — ' + p.rows.length + ' سهم · ' + p.lv.label + '</div>';
    p.rows.forEach(function (c) {
      h += '<div class="pd-srow"><div class="sym">' + c.s.s + '</div><div class="nm">' + (c.s.n || '') + '</div>'
        + '<div class="sh">' + L(fm(c.shares) + ' سهم') + '</div></div>'
        + '<div class="pd-nums">'
        + '<div class="pd-n"><span>الفلوس</span><b>' + fm(c.cost) + '</b></div>'
        + '<div class="pd-n loss"><span>خسارة الوقف</span><b>-' + fm(c.risk) + '</b></div>'
        + '<div class="pd-n win"><span>مكسب الهدف</span><b>+' + fm(c.profit) + '</b></div>'
        + '</div>'
        + '<div class="pd-why">ليه اخترناه: ' + whyLine(c.s)
        + (+c.s.rr > 1 ? ' · مكسب متوقع ' + c.s.rr + ' ضعف الخسارة' : '') + '</div>';
    });
    h += '</div>'
      + '<div class="pd-sum">'
      + '<div class="k"><span>المبلغ</span><b>' + fm(p.cap) + ' ج</b></div>'
      + '<div class="k"><span>المستخدم</span><b>' + fm(p.used) + ' ج</b></div>'
      + '<div class="k"><span>الكاش الفاضل</span><b>' + fm(p.cash) + ' ج</b></div>'
      + '<div class="k"><span>العمولة</span><b>مش محسوبة</b></div>'
      + '<div class="k big"><span>المخاطرة لو كل الأوقاف ضربت</span><b>' + fm(p.risk) + ' ج · ' + (p.risk / p.cap * 100).toFixed(1) + '٪</b></div>'
      + '</div>';
    h += '<div class="pd-sum2"><div class="k big"><span>لو التزمت بالوقف</span><b>أقصى خسارة ' + fm(p.risk) + ' ج = ' + (p.risk / p.cap * 100).toFixed(1) + '٪ من فلوسك</b></div></div>';
    h += '<button class="pd-take" id="pdTake">خدت الصفقة</button>';
    if (p.rows.length < p.lv.max) {
      h += '<div class="pd-warn"><b>النهاردة فيه ' + p.rows.length + ' سهم إعدادهم مكتمل بس</b> — الباقي كاش أحسن من سهم مش جاهز.</div>';
    } else if (p.cash > p.cap * 0.25) {
      h += '<div class="pd-warn"><b>مفيش أسهم كافية تستاهل النهاردة.</b> الباقي ' + fm(p.cash) + ' ج سايب كاش — مش بنحطك في سهم مكسبه مش مستاهل عمولته.</div>';
    }
    host.innerHTML = h;
  }

  function openScreen() {
    load(function () {
      var w = document.getElementById('pdWrap');
      if (!w) {
        w = document.createElement('div');
        w.id = 'pdWrap';
        w.innerHTML = '<div class="pd-h"><b>صفقة متكاملة</b><button class="pd-x" id="pdClose">✕</button></div>'
          + '<div class="pd-sub">تدخل كل سهم بكام، والخسارة لو ضرب الوقف، والمكسب للهدف ١.</div>'
          + '<div class="pd-card"><div class="pd-lbl">المبلغ (جنيه)</div>'
          + '<div class="pd-amt"><input id="pdAmt" type="text" inputmode="numeric" value="5000"><span style="font-size:12px;color:rgba(255,255,255,.5)">ج.م</span></div>'
          + '<div class="pd-q"><button data-amt="5000">' + L('٥٠٠٠') + '</button><button data-amt="10000">' + L('١٠٠٠٠') + '</button><button data-amt="20000">' + L('٢٠٠٠٠') + '</button><button data-amt="50000">' + L('٥٠٠٠٠') + '</button></div>'
          + '<div class="pd-lbl" style="margin-top:12px">درجة المخاطرة</div>'
          + '<div class="pd-seg"><button data-lv="low">حذر<i>' + L('٠.٥٪') + ' للسهم · ' + L('٦') + ' أسهم</i></button>'
          + '<button data-lv="mid" class="on">متوازن<i>' + L('١٪') + ' للسهم · ' + L('٨') + ' أسهم</i></button>'
          + '<button data-lv="high">هجومي<i>' + L('٢٪') + ' للسهم · ' + L('٥') + ' أسهم</i></button></div>'
          + '<div class="pd-note" style="margin-top:10px">العمولة مش محسوبة — بتتضاف على حساب وسيطك.</div>'
          + '</div><div id="pdHist" class="pd-histwrap"></div><div id="pdDeal"></div><div id="pdOut"></div>'
          + '<div class="pd-note">الأسعار من لقطة الجلسة، والوقف والهدف من كارت السهم. الوقف بيتحسب الأول لو الهدف والوقف حصلوا في نفس الجلسة. تعليمي، مش توصية.</div>';
        document.body.appendChild(w);
        document.getElementById('pdClose').addEventListener('click', closeScreen);
        w.addEventListener('click', function (ev) {
          if (ev.target && ev.target.id === 'pdTake' && LASTP) saveDeal(LASTP);
        });
        document.getElementById('pdAmt').addEventListener('input', renderScreen);

        var qb = w.querySelectorAll('.pd-q button');
        for (var i = 0; i < qb.length; i++) qb[i].addEventListener('click', function () { document.getElementById('pdAmt').value = this.getAttribute('data-amt'); renderScreen(); });
        var lb = w.querySelectorAll('.pd-seg button');
        for (var k = 0; k < lb.length; k++) lb[k].addEventListener('click', function () { LVL = this.getAttribute('data-lv'); renderScreen(); });
      }
      w.classList.add('on');
      OPEN = true;
      try { document.documentElement.style.overflow = 'hidden'; } catch (e) {}
      renderScreen();
    });
  }

  function mount() {
    if (OPEN) return;
    var pane = document.getElementById('egx-states');
    if (!pane) return;
    var host = pane.parentNode;
    if (!host) return;
    var key = pane.getAttribute('data-k') || '';
    var btn = document.getElementById('pdOpen');
    var anchor = document.getElementById('egxPAwatch') || document.getElementById('egxPAready');
    if (btn && btn.getAttribute('data-k') === key && btn.parentNode === host) return;
    if (!btn) {
      btn = document.createElement('div');
      btn.id = 'pdOpen';
      btn.className = 'pd-open';
      btn.innerHTML = '<div class="ic">📦</div><div class="tx"><b>صفقة متكاملة</b><span>تدخل كل سهم بكام حسب فلوسك</span></div><div class="go">‹</div>';
      btn.addEventListener('click', openScreen);
    }
    btn.setAttribute('data-k', key);
    if (anchor && anchor.parentNode === host) host.insertBefore(btn, anchor.nextSibling);
    else if (pane.nextSibling) host.insertBefore(btn, pane.nextSibling);
    else host.appendChild(btn);
    MOUNT_KEY = key;
  }

  addCss();
  /* المدخل بقى كارت في قايمة «مضاربة» تحت «القناص»، فمش بنحط كارت تاني جوّه القناص. */
  try { window.__egxPlanOpen = openScreen; } catch (e) {}
  document.addEventListener('DOMContentLoaded', function () { try { window.__egxPlanOpen = openScreen; } catch (e) {} });
  window.addEventListener('popstate', function () { closeScreen(); });
})();
