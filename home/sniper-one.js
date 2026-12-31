/* القناص — قرار واحد في اليوم: كارت واحد فوق اللستة. إضافة بس، مش بيعدل أي شاشة أو دالة موجودة.
   بيقرا من الشاشة نفسها: صفوف .egx-strow (الكود + الحالة + السبب) + window.__egxPlan + names.json + __EGX_SNAPD */
(function () {
  'use strict';
  if (window.__egxSniperOne) return;
  window.__egxSniperOne = true;

  var NAMES = null, tries = 0, iv = null;

  var CSS = ''
    + '#egxso{background:linear-gradient(180deg,#2d223a,#241a31);border:1px solid rgba(255,214,10,.42);border-radius:20px;padding:14px;margin:0 0 12px;font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif;direction:rtl;color:#f7f5f9}'
    + '#egxso .h{display:flex;align-items:center;gap:8px;margin-bottom:2px}'
    + '#egxso .h b{font-size:15px;font-weight:800;color:#ffd60a}'
    + '#egxso .h em{margin-inline-start:auto;font-style:normal;font-size:10.5px;color:#b49fcc}'
    + '#egxso .sym{display:flex;align-items:center;gap:9px;margin-top:10px}'
    + '#egxso .sym .bd{width:34px;height:34px;border-radius:11px;background:#3a2a52;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:800;color:#ffd60a;flex:0 0 auto}'
    + '#egxso .sym .nm{min-width:0}'
    + '#egxso .sym .nm b{font-size:14.5px;display:block;line-height:1.3}'
    + '#egxso .sym .nm small{display:block;font-size:10.5px;color:#b49fcc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:170px}'
    + '#egxso .sym .pr{margin-inline-start:auto;text-align:left;direction:ltr;flex:0 0 auto}'
    + '#egxso .sym .pr b{font-size:16px}'
    + '#egxso .sym .pr small{display:block;font-size:11px}'
    + '#egxso .st{margin-top:9px;display:inline-block;font-size:11.5px;font-weight:700;padding:4px 10px;border-radius:999px;border:1px solid}'
    + '#egxso .st.go{color:#2fbf8f;background:rgba(47,191,143,.12);border-color:rgba(47,191,143,.45)}'
    + '#egxso .st.wait{color:#ffd60a;background:rgba(255,214,10,.10);border-color:rgba(255,214,10,.40)}'
    + '#egxso .st.inline{margin-top:0;flex:0 0 auto;font-size:10px;padding:3px 8px;white-space:nowrap}'
    + '#egxso .st.none{color:#b49fcc;background:rgba(255,255,255,.05);border-color:rgba(255,255,255,.14)}'
    + '#egxso .lv{display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px;margin-top:11px}'
    + '#egxso .lv div{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);border-radius:13px;padding:8px 9px;text-align:center}'
    + '#egxso .lv span{display:block;font-size:10px;color:#b49fcc;margin-bottom:3px}'
    + '#egxso .lv b{font-size:13.5px;direction:ltr;display:inline-block}'
    + '#egxso .rr{margin-top:8px;display:flex;align-items:center;gap:8px;background:rgba(255,214,10,.07);border:1px solid rgba(255,214,10,.28);border-radius:13px;padding:8px 10px}'
    + '#egxso .rr b{font-size:13px;color:#ffd60a}'
    + '#egxso .rr small{margin-inline-start:auto;font-size:10.5px;color:#d9cdea;direction:rtl;text-align:left;line-height:1.45}'
    + '#egxso .why{margin-top:10px}'
    + '#egxso .why i{display:block;font-style:normal;font-size:11.5px;color:#e8e2f2;line-height:1.6;padding-inline-start:12px;position:relative}'
    + '#egxso .why i::before{content:"•";position:absolute;inset-inline-start:0;color:#ffd60a}'
    + '#egxso .kill{margin-top:10px;font-size:10.5px;color:#b49fcc;line-height:1.6;border-top:1px solid rgba(255,255,255,.08);padding-top:8px}'
    + '#egxso .kill b{color:#e8e2f2;font-weight:700}';

  function el(tag, cls, html) { var d = document.createElement(tag); if (cls) d.className = cls; if (html != null) d.innerHTML = html; return d; }
  function px2(x) { return (x == null || !isFinite(x)) ? '—' : (Math.round(x * 100) / 100).toFixed(2); }
  function lri(s) { return '<span dir="ltr">' + s + '</span>'; }
  function n2(x) { return (x == null || !isFinite(x)) ? '—' : (Math.round(x * 100) / 100).toFixed(2); }
  function money2(x) { return (x == null || !isFinite(x)) ? '—' : (Math.round(x * 100) / 100).toFixed(2); }

  function injectCSS() {
    if (document.getElementById('egxso-css')) return;
    var st = document.createElement('style'); st.id = 'egxso-css'; st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  function loadNames(cb) {
    if (NAMES) { cb(); return; }
    try {
      fetch('../names.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); })
        .then(function (x) { NAMES = (x && typeof x === 'object') ? x : {}; cb(); })
        .catch(function () { NAMES = {}; cb(); });
    } catch (e) { NAMES = {}; cb(); }
  }

  function planOf(sym) { try { return window.__egxPlan ? window.__egxPlan(sym) : null; } catch (e) { return null; } }
  function priceOf(sym) {
    try {
      var s = window.__EGX_SNAPD || {}; var r = (s.EGX_SNAPSHOT_PRICES || {})[sym];
      if (!r || r.closePrice == null) return null;
      var c = Number(r.closePrice), p = r.prevClose != null ? Number(r.prevClose) : null;
      return { c: c, ch: (p ? (c - p) / p * 100 : null) };
    } catch (e) { return null; }
  }

  function sniperTab() {
    try { var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}'); return v && v.tab === 'sniper'; } catch (e) { return false; }
  }

  function readRows() {
    var out = [];
    var rows = document.querySelectorAll('.egx-pane .egx-strow');
    for (var i = 0; i < rows.length; i++) {
      var r = rows[i];
      var symEl = r.querySelector('.t b'); if (!symEl) continue;
      var sym = (symEl.textContent || '').trim(); if (!sym) continue;
      var trendEl = r.querySelector('.egx-cst');
      var stEl = r.querySelector('.egx-st');
      var dgEl = r.querySelector('.egx-danger');
      out.push({
        sym: sym,
        trend: trendEl ? (trendEl.textContent || '').trim() : '',
        status: stEl ? (stEl.textContent || '').trim() : '',
        danger: dgEl ? (dgEl.textContent || '').trim() : '',
        row: r
      });
    }
    return out;
  }

  /* اختيار واحد بس: أول سهم «جاهز للدخول»، وإلا أول واحد «في منطقة الدخول»، وإلا أول واحد ليه خطة.
     مفيش اختراع: لو مفيش صفوف أو مفيش خطة، الكارت بيقول مفيش قرار. */
  var MIN_RR = 1.5; /* المكافأة لازم تبقى ١٫٥ ضعف المخاطرة على الأقل، وإلا مفيش قرار */

  function rrOf(p) {
    if (!p || p.entry == null || p.stop == null || p.t1 == null) return null;
    var risk = p.entry - p.stop, rew = p.t1 - p.entry;
    if (!(risk > 0) || !(rew > 0)) return null;
    return rew / risk;
  }

  /* الحالة من كلام اللستة نفسه: جاهز للدخول = دخول متاح. تحت الدخول أو جوّه المنطقة = مستني اختراق سعر الدخول.
     فوق الدخول أو سبقت = اتأخرنا، مش قرار. وأي حاجة مكافأتها أقل من ١٫٥ ضعف المخاطرة مش قرار خالص. */
  function pick(rows) {
    var i, r, p, rr, cand = [];
    for (i = 0; i < rows.length; i++) {
      r = rows[i]; p = planOf(r.sym); rr = rrOf(p);
      if (rr == null || rr < MIN_RR - 1e-9) continue;
      var st = String(r.status || ''), tr = String(r.trend || '');
      var ready = st.indexOf('جاهز للدخول') >= 0;
      var below = st.indexOf('تحت الدخول') >= 0 || st.indexOf('في منطقة الدخول') >= 0;
      if (!ready && !below) continue;
      cand.push({ row: r, plan: p, kind: ready ? 'go' : 'wait', rr: rr, bear: (st.indexOf('هابط') >= 0 || tr.indexOf('سلبي') >= 0) ? 1 : 0 });
    }
    if (!cand.length) return null;
    cand.sort(function (a, b) {
      if (a.kind !== b.kind) return a.kind === 'go' ? -1 : 1;
      if (a.bear !== b.bear) return a.bear - b.bear;
      return b.rr - a.rr;
    });
    return cand[0];
  }

  function sessionLine() {
    var secs = document.querySelectorAll('.egx-pane .egx-stsec');
    for (var i = 0; i < secs.length; i++) {
      var t = (secs[i].textContent || '').replace(/\s+/g, ' ').trim();
      var m = t.match(/—\s*(\d{1,2}\s+[^\d\s\u200e\u200f\u2066-\u2069]{2,14})/);
      if (m) return m[1].trim();
      if (t) return t.slice(0, 40);
    }
    return '';
  }

  function build(pane, rows) {
    var card = document.getElementById('egxso');
    if (!card) { card = el('div'); card.id = 'egxso'; }
    card.innerHTML = '';

    var head = el('div', 'h');
    head.appendChild(el('b', null, 'قرار النهاردة'));
    var sl = sessionLine();
    head.appendChild(el('em', null, sl ? ('آخر جلسة · ' + sl) : ''));
    card.appendChild(head);

    var p = pick(rows);
    if (!p) {
      var none = el('div');
      none.appendChild(el('span', 'st none', 'مفيش قرار النهاردة'));
      var why = el('div', 'kill');
      why.innerHTML = rows.length ? 'مفيش سهم النهاردة مكافأته ١٫٥ ضعف المخاطرة على الأقل. مش بنعرض صفقة بتخاطر فيها أكتر ما بتكسب.'
                                  : 'اللستة فاضية — مفيش أسهم مختارة في آخر لقطة.';
      none.appendChild(why);
      card.appendChild(none);
      return card;
    }

    var sym = p.row.sym, pl = p.plan, pr = priceOf(sym);
    var nm = (NAMES && NAMES[sym]) || '';

    var s = el('div', 'sym');
    s.appendChild(el('div', 'bd', sym.slice(0, 2)));
    var nmBox = el('div', 'nm');
    nmBox.appendChild(el('b', null, sym));
    nmBox.appendChild(el('small', null, nm || ''));
    s.appendChild(nmBox);
    if (pr) {
      var prBox = el('div', 'pr');
      prBox.appendChild(el('b', null, n2(pr.c)));
      var chs = el('small', (pr.ch != null && Math.round(pr.ch * 10) / 10 < 0) ? 'r' : (pr.ch != null && Math.round(pr.ch * 10) / 10 > 0 ? 'g' : 'n'),
        pr.ch == null ? '' : ((Math.round(pr.ch * 10) / 10 > 0 ? '+' : '') + (Math.round(pr.ch * 10) / 10 === 0 ? '0.0' : (Math.round(pr.ch * 10) / 10).toFixed(1)) + '%'));
      chs.style.color = (pr.ch == null || Math.round(pr.ch * 10) / 10 === 0) ? '#b49fcc' : (pr.ch < 0 ? '#ff6b6b' : '#2fbf8f');
      prBox.appendChild(chs);
      s.appendChild(prBox);
    }
    var stateText = p.kind === 'go' ? 'دخول متاح' : ('مستني اختراق ' + px2(pl.entry));
    var chip = el('span', 'st inline ' + (p.kind === 'go' ? 'go' : 'wait'), stateText);
    s.appendChild(chip);
    card.appendChild(s);

    var lv = el('div', 'lv');
    lv.appendChild(kv('الدخول', px2(pl.entry)));
    lv.appendChild(kv('الوقف', px2(pl.stop)));
    lv.appendChild(kv('الهدف', px2(pl.t1)));
    card.appendChild(lv);

    var risk = pl.entry - pl.stop, rew = pl.t1 - pl.entry;
    var rr = el('div', 'rr');
    rr.appendChild(el('b', null, '1 : ' + (risk > 0 ? (Math.round(rew / risk * 10) / 10).toFixed(1) : '—')));
    rr.appendChild(el('small', null, 'مخاطرة ' + money2(risk) + ' ج للسهم · مكافأة ' + money2(rew) + ' ج للسهم'));
    card.appendChild(rr);

    var why2 = el('div', 'why');
    if (p.row.trend) why2.appendChild(el('i', null, p.row.trend));
    if (p.row.status) why2.appendChild(el('i', null, p.row.status));
    if (p.row.danger) why2.appendChild(el('i', null, p.row.danger));
    if (why2.children.length) card.appendChild(why2);

    card.appendChild(el('div', 'kill', '<b>امتى الخطة بتتلغي:</b> فتح تحت الوقف قبل الدخول · أو ٣ جلسات من غير دخول.'));
    return card;

    function kv(k, v) { var d = el('div'); d.appendChild(el('span', null, k)); d.appendChild(el('b', null, v)); return d; }
  }

  var lastSig = '';
  function run() {
    if (!sniperTab()) return;
    var pane = document.querySelector('.egx-pane');
    if (!pane) return;
    var rows = readRows();
    if (!rows.length) return;
    /* بصمة المحتوى: لو ماتغيرتش مانعملش أي حاجة — كده مفيش لوب مع المراقب */
    var sig = rows.map(function (r) { return r.sym + ':' + r.status + ':' + r.trend; }).join('|')
      + '#' + rows.length + '#' + (sessionLine() || '');
    if (sig === lastSig && document.getElementById('egxso')) return;
    lastSig = sig;
    var card = build(pane, rows);
    if (card.parentNode !== pane) {
      /* أقرب نقطة فوق اللستة نفسها: هيدر «فرص آخر لقطة»، وإلا أول صف */
      var anchor = null, secs = pane.querySelectorAll('.egx-stsec');
      for (var i = 0; i < secs.length; i++) {
        if ((secs[i].textContent || '').indexOf('فرص آخر لقطة') >= 0) { anchor = secs[i]; break; }
      }
      if (!anchor) anchor = pane.querySelector('.egx-strow');
      var node = anchor;
      while (node && node.parentNode !== pane) node = node.parentNode;
      if (node && node.parentNode === pane) pane.insertBefore(card, node);
      else pane.appendChild(card);
    }
  }

  function start() {
    injectCSS();
    loadNames(function () {
      run();
      iv = setInterval(function () { tries++; run(); if (tries > 60) clearInterval(iv); }, 1200);
      try {
        var host = document.querySelector('.egx-pane') || document.getElementById('root') || document.body;
        var mo = new MutationObserver(function () { run(); });
        mo.observe(host, { childList: true, subtree: true });
      } catch (e) {}
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
