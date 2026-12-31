/* محفظة استثمارية حقيقية — 4.7.178
   - «أضف السهم للمحفظة» بيدخل السهم في محفظة المستخدم (على الجهاز) بعد شيت تأكيد.
   - التوزيع بموديل الفئات (A/B/C) بأكبر باقي على مستوى الجنيه، والدفعات الأربعة كمان.
   - كل الأرقام (دخول/هدفين/وقف) بتتقرا لايف من اللقطة، مش محفوظة.
*/
(function () {
  'use strict';

  var ITEMS = 'egx_invpf_v1';
  var ALLOC = 'egx_invalloc_v1';
  var CAPK = 'egx_invcap_v1';

  var CATS = [
    { id: 'A', max: 50000, weights: [40, 30, 30], tranches: [25, 20, 15, 40], types: ['lead', 'income', 'income'] },
    { id: 'B', max: 150000, weights: [25, 25, 20, 20, 10], tranches: [20, 15, 10, 55], types: ['lead', 'lead', 'income', 'income', 'growth'] },
    { id: 'C', max: null, weights: [15, 15, 15, 15, 15, 15, 10], tranches: [15, 10, 10, 65], types: ['lead', 'lead', 'lead', 'lead', 'income', 'income', 'growth'] }
  ];
  var TNAME = { lead: 'قيادي', income: 'دخل', growth: 'نمو' };

  var SNAP = null, INV = null, loading = false, waiters = [];

  /* ---------- helpers ---------- */
  function lsGet(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function store() { var m = lsGet(ITEMS); return (m && typeof m === 'object') ? m : {}; }
  function syms() { var m = store(); return Object.keys(m).filter(function (s) { return /^[A-Z0-9]{1,12}$/.test(s); }); }
  function alloc() { var a = lsGet(ALLOC); return (a && typeof a === 'object') ? a : { amount: null, assign: {} }; }
  function saveAlloc(a) { lsSet(ALLOC, a); }
  function n1(x) { return (x == null || !isFinite(x)) ? null : Math.round(x * 100) / 100; }
  function fmt(x) { if (x == null || !isFinite(x)) return '—'; return Math.round(x).toLocaleString('en-US'); }
  function money(x) { return fmt(x) + ' ج'; }
  function lri(t) { return '\u2066' + t + '\u2069'; }
  function el(tag, cls, txt) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (txt != null) e.textContent = txt;
    return e;
  }

  /* ---------- data ---------- */
  function loadData(cb) {
    if (SNAP && INV) { if (cb) cb(); return; }
    if (cb) waiters.push(cb);
    if (loading) return;
    loading = true;
    function done() { loading = false; var w = waiters.slice(); waiters.length = 0; w.forEach(function (f) { try { f(); } catch (e) {} }); }
    var left = 2;
    function tick() { if (--left <= 0) done(); }
    fetch('../snap.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); })
      .then(function (j) { SNAP = j || {}; }).catch(function () { SNAP = SNAP || {}; }).then(tick);
    fetch('../invest.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); })
      .then(function (j) { INV = j || {}; }).catch(function () { INV = INV || {}; }).then(tick);
  }

  function publishedRows() {
    try { return (INV.blocks && INV.blocks[0] && INV.blocks[0].rows) || []; } catch (e) { return []; }
  }
  function publishedCount() { return publishedRows().length; }

  function nameOf(sym) {
    var rows = publishedRows();
    for (var i = 0; i < rows.length; i++) if (rows[i].sym === sym && rows[i].name) return rows[i].name;
    var secs = (SNAP && SNAP.LEADERS && SNAP.LEADERS.sectors) || [];
    for (var j = 0; j < secs.length; j++) {
      var top = secs[j].top || [];
      for (var k = 0; k < top.length; k++) if (top[k].sym === sym && top[k].name) return top[k].name;
    }
    return '';
  }

  function planOf(sym) {
    var s = SNAP || {};
    var st = ((s.STATES || {}).s || {})[sym] || null;
    var card = (s.CARDS || {})[sym] || null;
    var z = ((s.ZONES || {}).z || {})[sym] || null;
    var entry = null, stop = null, t1 = null, t2 = null, ok = false;
    if (st && st.entry != null) { entry = st.entry; stop = st.stop; t1 = st.target; t2 = st.t2; ok = true; }
    if (entry == null && card && card.e != null) { entry = card.e; stop = card.s; t1 = card.t1; t2 = card.t2; ok = !!card.ok; }
    var lo = (z && z.length > 2) ? z[0] : null;
    var hi = (z && z.length > 2) ? z[2] : null;
    var px = (hi != null) ? hi : entry;
    return { entry: entry, stop: stop, t1: t1, t2: t2, lo: lo, hi: hi, px: px, ok: ok, has: (entry != null) };
  }

  function leadSet() {
    var out = {};
    var secs = (SNAP && SNAP.LEADERS && SNAP.LEADERS.sectors) || [];
    secs.forEach(function (sec) { (sec.top || []).forEach(function (r) { out[r.sym] = r; }); });
    return out;
  }
  function typeOf(sym) {
    var leads = leadSet();
    if (leads[sym]) return 'lead';
    var h = ((SNAP || {}).HORIZONS || {})[sym];
    if (h && h.inv && h.inv.ok) return 'growth';
    return 'income';
  }
  function incomeScore(sym) {
    var r = leadSet()[sym];
    var atr = (r && r.atr_pct != null) ? r.atr_pct : 3.2;
    var liq = (r && r.liq_m != null) ? r.liq_m : 0;
    return atr * 100 - liq; /* أقل = أحسن: تذبذب أقل وسيولة أعلى */
  }

  /* ---------- math ---------- */
  function catOf(amount) {
    var a = Number(amount);
    if (!isFinite(a) || a <= 0) return null;
    if (a < CATS[0].max) return CATS[0];
    if (a <= CATS[1].max) return CATS[1];
    return CATS[2];
  }
  function largestRemainder(total, weights) {
    var t = Math.round(Number(total) || 0);
    var w = weights.map(function (x) { return Math.max(0, Number(x) || 0); });
    var sum = w.reduce(function (a, b) { return a + b; }, 0);
    if (sum <= 0 || t <= 0) return w.map(function () { return 0; });
    var raw = w.map(function (x) { return t * x / sum; });
    var out = raw.map(function (x) { return Math.floor(x); });
    var used = out.reduce(function (a, b) { return a + b; }, 0);
    var rem = t - used;
    var order = raw.map(function (x, i) { return { i: i, f: x - Math.floor(x) }; })
      .sort(function (a, b) { return (b.f - a.f) || (a.i - b.i); });
    for (var k = 0; k < rem; k++) out[order[k % order.length].i]++;
    return out;
  }

  /* ---------- plan build ---------- */
  function buildPlan(amount) {
    var cat = catOf(amount);
    if (!cat) return null;
    var list = syms();
    var a = alloc();
    var slots = cat.types.map(function (t, i) {
      return { idx: i, type: t, weight: cat.weights[i], sym: null };
    });
    var used = {};
    /* 1) الاختيارات المحفوظة للمستخدم */
    slots.forEach(function (s) {
      var want = a.assign && a.assign[s.idx];
      if (want && list.indexOf(want) >= 0 && !used[want]) { s.sym = want; used[want] = 1; }
    });
    /* 2) ملا الخانات الفاضية من المحفظة حسب النوع */
    function candidates(type) {
      return list.filter(function (s) { return !used[s]; })
        .filter(function (s) { return typeOf(s) === type; })
        .sort(function (x, y) { return incomeScore(x) - incomeScore(y); });
    }
    slots.forEach(function (s) {
      if (s.sym) return;
      var c = candidates(s.type);
      if (!c.length) c = list.filter(function (x) { return !used[x]; });
      if (c.length) { s.sym = c[0]; used[c[0]] = 1; }
    });
    slots.forEach(function (s) { if (s.sym) s.typeShown = typeOf(s.sym); });
    var filled = slots.filter(function (s) { return s.sym; });
    var extra = list.filter(function (s) { return !used[s]; });
    if (!filled.length) {
      return { cat: cat, amount: Number(amount), slots: slots, filled: [], extra: extra, empty: true };
    }
    /* 3) المبلغ على أوزان الخانات المليانة (بأكبر باقي) */
    var amounts = largestRemainder(amount, filled.map(function (s) { return s.weight; }));
    var totals = [0, 0, 0, 0];
    filled.forEach(function (s, i) {
      s.amount = amounts[i];
      s.weightShown = Math.round(s.amount / Number(amount) * 1000) / 10;
      s.parts = largestRemainder(s.amount, cat.tranches);
      s.plan = planOf(s.sym);
      s.shares1 = (s.plan.px && s.parts[0] > 0) ? Math.floor(s.parts[0] / s.plan.px) : 0;
      s.parts.forEach(function (p, k) { totals[k] += p; });
    });
    slots.forEach(function (s) { if (!s.sym) s.amount = 0; });
    var invested = filled.reduce(function (x, s) { return x + s.amount; }, 0);
    return {
      cat: cat, amount: Number(amount), slots: slots, filled: filled, extra: extra,
      totals: totals, tranches: cat.tranches, invested: invested,
      notYet: Number(amount) - totals[0], empty: false
    };
  }

  /* ---------- css ---------- */
  function css() {
    if (document.getElementById('egxpf-css')) return;
    var st = document.createElement('style');
    st.id = 'egxpf-css';
    st.textContent = [
      '#egxpfBlock{margin:10px 0 4px;padding:12px;border-radius:16px;border:1px solid rgba(138,107,255,.45);background:linear-gradient(160deg,#1d1533,#141022);color:#f4efff;font-family:inherit}',
      '#egxpfBlock .hd{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px}',
      '#egxpfBlock .hd b{font-size:14.5px}',
      '#egxpfBlock .hd em{font-style:normal;font-size:11px;color:#cdc3e6;display:block;margin-top:3px}',
      '.egxpf-card{background:#120e22;border:1px solid rgba(255,255,255,.09);border-radius:12px;padding:10px;margin:8px 0}',
      '.egxpf-card .t{display:flex;align-items:center;justify-content:space-between;gap:8px}',
      '.egxpf-card .s{font-size:14px;font-weight:800}',
      '.egxpf-card .w{font-size:11px;font-weight:800;color:#ffe066;background:rgba(255,214,10,.12);border:1px solid rgba(255,214,10,.4);border-radius:99px;padding:2px 8px}',
      '.egxpf-g{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:8px}',
      '.egxpf-g div{background:#0e0b1a;border-radius:9px;padding:6px 7px;text-align:center}',
      '.egxpf-g span{display:block;font-size:10px;color:#cdc3e6;margin-bottom:2px}',
      '.egxpf-g b{font-size:12.5px}',
      '.egxpf-g .z b{color:#a9c8ff}.egxpf-g .t2 b{color:#8ef0a8}.egxpf-g .st b{color:#ff9aa2}',
      '.egxpf-btn{border:1px solid rgba(138,107,255,.6);background:rgba(138,107,255,.16);color:#e7dcff;border-radius:10px;padding:8px 14px;white-space:nowrap;flex:0 0 auto;font-family:inherit;font-weight:800;font-size:12px;cursor:pointer}',
      '.egxpf-btn.go{background:#ffe066;border-color:#ffe066;color:#141022}',
      '.egxpf-btn.del{background:rgba(255,123,123,.12);border-color:rgba(255,123,123,.5);color:#ffb3b3}',
      '.egxpf-note{font-size:11px;color:#cdc3e6;line-height:1.6;margin-top:6px}',
      '#egxpfSheet{position:fixed;inset:0;z-index:200200;display:none;align-items:flex-end;justify-content:center;background:rgba(6,4,12,.72)}',
      '#egxpfSheet.on{display:flex}',
      '#egxpfSheet .box{width:100%;max-width:460px;max-height:88vh;overflow:auto;background:#171029;border-radius:18px 18px 0 0;border-top:1px solid rgba(138,107,255,.5);padding:16px 14px 20px;color:#f4efff;direction:rtl}',
      '#egxpfSheet h3{margin:0 0 4px;font-size:16px}',
      '#egxpfSheet .sub{font-size:11.5px;color:#cdc3e6;margin-bottom:10px}',
      '.egxpf-row{display:flex;justify-content:space-between;gap:10px;font-size:12.5px;padding:6px 0;border-bottom:1px dashed rgba(255,255,255,.08)}',
      '.egxpf-row b{font-variant-numeric:tabular-nums}',
      '.egxpf-actions{display:flex;gap:8px;margin-top:14px}',
      '.egxpf-actions button{flex:1;padding:11px;border-radius:12px;font-family:inherit;font-weight:800;font-size:13px;cursor:pointer}',
      '#egxpfCap{width:100%;box-sizing:border-box;margin:6px 0 10px;padding:11px;border-radius:11px;border:1px solid rgba(138,107,255,.5);background:#0e0b1a;color:#f4efff;font-family:inherit;font-weight:800;font-size:14px;direction:ltr;text-align:center}',
      '#egxpfAlloc{position:fixed;inset:0;z-index:200100;display:none;overflow:auto;-webkit-overflow-scrolling:touch;background:#0d0a14;color:#f4efff;direction:rtl}',
      '#egxpfAlloc.on{display:block}',
      '#egxpfAlloc .h{position:sticky;top:0;z-index:2;display:flex;align-items:center;gap:10px;padding:13px 12px;border-bottom:1px solid rgba(255,255,255,.12);background:#0d0a14}',
      '#egxpfAlloc .h b{font-size:16px}',
      '#egxpfAlloc .b{padding:10px 12px 46px}',
      '#egxpfAlloc .lab{font-size:12px;color:#cdc3e6;margin:10px 0 4px;display:block}',
      '#egxpfAlloc .cat{display:inline-block;font-size:11px;font-weight:800;color:#141022;background:#ffe066;border-radius:99px;padding:3px 10px;margin:2px 0 8px}',
      '#egxpfAlloc select{width:100%;box-sizing:border-box;padding:10px;border-radius:11px;border:1px solid rgba(138,107,255,.5);background:#120e22;color:#f4efff;font-family:inherit;font-weight:800;font-size:13px;margin-top:6px}',
      '#egxpfAlloc .tot{background:#120e22;border:1px solid rgba(255,214,10,.35);border-radius:14px;padding:12px;margin-top:12px}',
      '#egxpfAlloc .tot .egxpf-row b{color:#ffe066}',
      '#egxpfAlloc .warn{font-size:11.5px;color:#ffd08a;background:rgba(255,180,60,.1);border:1px solid rgba(255,180,60,.35);border-radius:11px;padding:9px 10px;margin-top:10px;line-height:1.6}'
    ].join('');
    document.head.appendChild(st);
  }

  /* ---------- block inside the investment page ---------- */
  function renderBlock() {
    var body = document.getElementById('egxInvBody');
    if (!body) return;
    var list = syms();
    var old = document.getElementById('egxpfBlock');
    if (!list.length) { if (old) old.parentNode.removeChild(old); return; }
    var a = alloc();
    var amt = Number(a.amount) || 0;
    var plan = amt > 0 ? buildPlan(amt) : null;
    var bySym = {};
    if (plan && plan.filled) plan.filled.forEach(function (s) { bySym[s.sym] = s; });

    var box = old || el('div');
    box.id = 'egxpfBlock';
    box.innerHTML = '';
    var hd = el('div', 'hd');
    var left = el('div');
    left.appendChild(el('b', null, 'محفظتي الاستثمارية'));
    var em = el('em');
    em.textContent = list.length + ' سهم' + (plan && !plan.empty ? ' · ' + money(plan.invested) + ' موزّع · ' + money(plan.notYet) + ' لسه ما دخلش' : (amt > 0 ? '' : ''));
    left.appendChild(em);
    hd.appendChild(left);
    var go = el('button', 'egxpf-btn go', 'وزّع محفظتي');
    go.type = 'button';
    go.addEventListener('click', function (e) { e.preventDefault(); e.stopPropagation(); openAlloc(); });
    hd.appendChild(go);
    box.appendChild(hd);

    list.forEach(function (sym) {
      var p = planOf(sym);
      var sl = bySym[sym];
      var c = el('div', 'egxpf-card');
      var t = el('div', 't');
      var nm = el('div');
      nm.appendChild(el('div', 's', sym));
      var nmx = nameOf(sym);
      if (nmx) nm.appendChild(el('div', 'egxpf-note', nmx));
      t.appendChild(nm);
      if (sl) t.appendChild(el('span', 'w', 'وزن ' + sl.weightShown + '% · ' + money(sl.amount)));
      else t.appendChild(el('span', 'w', 'مش داخل التوزيع'));
      c.appendChild(t);
      var g = el('div', 'egxpf-g');
      function cell(lab, val, cls) { var d = el('div', cls || ''); d.appendChild(el('span', null, lab)); d.appendChild(el('b', null, val)); return d; }
      g.appendChild(cell('منطقة الدخول', (p.lo != null && p.hi != null) ? lri(n1(p.lo) + ' – ' + n1(p.hi)) : (p.entry != null ? lri(n1(p.entry)) : '—'), 'z'));
      g.appendChild(cell('هدف قريب', p.t1 != null ? lri(n1(p.t1)) : '—', 't2'));
      g.appendChild(cell('هدف بعيد', p.t2 != null ? lri(n1(p.t2)) : '—', 't2'));
      g.appendChild(cell(p.stop == null ? 'الوقف' : 'وقف', p.stop != null ? lri(n1(p.stop)) : 'بدون وقف', 'st'));
      if (sl) {
        g.appendChild(cell('الدفعة الأولى', money(sl.parts[0])));
        g.appendChild(cell('أسهم الدفعة', sl.shares1 ? lri(String(sl.shares1)) : '—'));
      }
      c.appendChild(g);
      var del = el('button', 'egxpf-btn del', 'شيل من المحفظة');
      del.type = 'button';
      del.addEventListener('click', function (e) {
        e.preventDefault(); e.stopPropagation();
        var m = store(); delete m[sym];
        try { localStorage.setItem(ITEMS, JSON.stringify(m)); } catch (er) {}
        var al = alloc();
        if (al.assign) { Object.keys(al.assign).forEach(function (k) { if (al.assign[k] === sym) delete al.assign[k]; }); saveAlloc(al); }
        renderBlock(); renderBar(); renderAlloc();
      });
      c.appendChild(del);
      box.appendChild(c);
    });
    if (plan && plan.extra && plan.extra.length) {
      box.appendChild(el('div', 'egxpf-note', 'في محفظتك ' + plan.extra.length + ' سهم أكتر من خانات الفئة ' + plan.cat.id + ' — دول مش داخلين التوزيع: ' + plan.extra.join(' · ')));
    }
    if (plan && plan.filled && plan.filled.length && plan.filled.length < plan.cat.types.length) {
      box.appendChild(el('div', 'egxpf-note', 'الفئة ' + plan.cat.id + ' بتوزّع على ' + plan.cat.types.length + ' أسهم، ومحفظتك فيها ' + plan.filled.length + ' — وزّعنا أوزان الفئة كلها عليهم بالتناسب.'));
    }
    if (!old) body.insertBefore(box, body.firstChild);
  }

  function renderBar() {
    var bar = document.getElementById('egxInvBar');
    if (!bar) return;
    var em = bar.querySelector('em');
    if (!em) return;
    var pub = publishedCount(), mine = syms().length;
    var txt = mine ? (pub + ' أسهم + ' + mine + ' في محفظتك · أفق شهور') : (pub + ' أسهم · أفق شهور');
    if (em.textContent !== txt) em.textContent = txt;
  }

  /* ---------- confirm sheet ---------- */
  function sheet() {
    var s = document.getElementById('egxpfSheet');
    if (s) return s;
    s = el('div');
    s.id = 'egxpfSheet';
    var box = el('div', 'box');
    box.id = 'egxpfSheetBox';
    s.appendChild(box);
    s.addEventListener('click', function (e) { if (e.target === s) s.classList.remove('on'); });
    document.body.appendChild(s);
    return s;
  }

  function openConfirm(sym) {
    css();
    loadData(function () {
      var s = sheet(), box = document.getElementById('egxpfSheetBox');
      box.innerHTML = '';
      var m = store();
      var already = !!m[sym];
      box.appendChild(el('h3', null, already ? ('إدارة ' + sym + ' في محفظتك') : ('أضف ' + sym + ' لمحفظتك')));
      var nmx = nameOf(sym);
      if (nmx) box.appendChild(el('div', 'sub', nmx));

      var a = alloc();
      var amt = Number(a.amount) || 0;
      if (!amt) {
        box.appendChild(el('div', 'egxpf-note', 'اكتب المبلغ الكلي اللي بتشتغل بيه — بيتحفظ على جهازك وبنوزّعه على أسهم محفظتك.'));
        var inp = document.createElement('input');
        inp.id = 'egxpfCap';
        inp.type = 'number';
        inp.inputMode = 'decimal';
        inp.placeholder = 'مثالاً 80000';
        box.appendChild(inp);
        var acts0 = el('div', 'egxpf-actions');
        var ok0 = el('button', 'egxpf-btn go', 'احفظ المبلغ');
        ok0.type = 'button';
        ok0.addEventListener('click', function () {
          var v = parseFloat(inp.value);
          if (!isFinite(v) || v < 1000) { inp.style.borderColor = '#ff7b7b'; return; }
          var al = alloc(); al.amount = Math.round(v); saveAlloc(al);
          try { localStorage.setItem(CAPK, String(Math.round(v))); } catch (e) {}
          openConfirm(sym);
        });
        var cancel0 = el('button', 'egxpf-btn', 'إلغاء');
        cancel0.type = 'button';
        cancel0.addEventListener('click', function () { s.classList.remove('on'); });
        acts0.appendChild(ok0); acts0.appendChild(cancel0);
        box.appendChild(acts0);
        s.classList.add('on');
        return;
      }

      /* بعد الإضافة */
      var after = syms().slice();
      if (after.indexOf(sym) < 0) after.push(sym);
      var cat = catOf(amt);
      var nAfter = after.length;
      var slotsN = cat.types.length;
      var amountPerStock = largestRemainder(amt, cat.weights.slice(0, Math.min(nAfter, slotsN)));
      var per = amountPerStock[0] || 0;
      var firstT = cat.tranches[0];
      var p = planOf(sym);

      function row(lab, val) { var r = el('div', 'egxpf-row'); r.appendChild(el('span', null, lab)); r.appendChild(el('b', null, val)); return r; }
      box.appendChild(row('عدد أسهم محفظتك بعد الإضافة', lri(String(nAfter))));
      box.appendChild(row('الفئة', cat.id + ' · ' + slotsN + ' أسهم · أوزان ' + cat.weights.join('/')));
      box.appendChild(row('المبلغ الكلي', money(amt)));
      box.appendChild(row('مخصص السهم (لو الفئة كاملة)', money(per)));
      box.appendChild(row('الدفعة الأولى', money(per * firstT / 100)));
      box.appendChild(row('الباقي على ' + (cat.tranches.length - 1) + ' دفعات', money(per * (100 - firstT) / 100)));
      if (p.has) {
        box.appendChild(row('منطقة الدخول', (p.lo != null && p.hi != null) ? lri(n1(p.lo) + ' – ' + n1(p.hi)) : lri(n1(p.entry))));
        box.appendChild(row('هدف قريب / بعيد', lri(n1(p.t1)) + ' / ' + lri(n1(p.t2))));
        box.appendChild(row('الوقف', p.stop != null ? lri(n1(p.stop)) : 'بدون وقف'));
      } else {
        box.appendChild(el('div', 'egxpf-note', 'مفيش خطة سعرية للسهم ده في اللقطة دلوقتي — هيتحفظ في محفظتك، ومستوياته هتظهر أول ما تبقى متاحة.'));
      }
      if (nAfter > slotsN) {
        box.appendChild(el('div', 'egxpf-note', 'محفظتك هتبقى ' + nAfter + ' سهم والفئة ' + cat.id + ' بتوزّع على ' + slotsN + ' — الزيادة تفضل في المحفظة ومكتوب عليها «مش داخل التوزيع».'));
      }
      if (nAfter < slotsN) {
        box.appendChild(el('div', 'egxpf-note', 'الفئة ' + cat.id + ' بتوزّع على ' + slotsN + ' أسهم — أوزان الخانات الفاضية هتتوزّع بالتناسب على اللي موجود.'));
      }

      var acts = el('div', 'egxpf-actions');
      if (!already) {
        var ok = el('button', 'egxpf-btn go', 'أكّد الإضافة');
        ok.type = 'button';
        ok.addEventListener('click', function () {
          var mm = store();
          mm[sym] = {
            sym: sym, added: new Date().toISOString().slice(0, 10),
            plan: {
              zone: (p.lo != null && p.hi != null) ? (n1(p.lo) + ' – ' + n1(p.hi)) : (p.entry != null ? String(n1(p.entry)) : ''),
              near: p.t1 != null ? String(n1(p.t1)) : '',
              far: p.t2 != null ? String(n1(p.t2)) : '',
              stop: p.stop != null ? String(n1(p.stop)) : 'بدون وقف'
            }
          };
          try { localStorage.setItem(ITEMS, JSON.stringify(mm)); } catch (e) {}
          s.classList.remove('on');
          toast('اتضاف ' + sym + ' لمحفظتك ✓');
          renderBlock(); renderBar();
        });
        acts.appendChild(ok);
      } else {
        var goA = el('button', 'egxpf-btn go', 'وزّع محفظتي');
        goA.type = 'button';
        goA.addEventListener('click', function () { s.classList.remove('on'); openAlloc(); });
        acts.appendChild(goA);
      }
      var cancel = el('button', 'egxpf-btn', 'إلغاء');
      cancel.type = 'button';
      cancel.addEventListener('click', function () { s.classList.remove('on'); });
      acts.appendChild(cancel);
      box.appendChild(acts);
      s.classList.add('on');
    });
  }

  function toast(txt) {
    var t = document.getElementById('egxpfToast');
    if (t && t.parentNode) t.parentNode.removeChild(t);
    t = el('div', null, txt);
    t.id = 'egxpfToast';
    t.style.cssText = 'position:fixed;left:50%;transform:translateX(-50%);bottom:24px;z-index:200300;background:#12321f;color:#7ff0b0;border:1px solid rgba(61,220,132,.55);padding:10px 16px;border-radius:12px;font:800 13px Cairo,sans-serif;direction:rtl';
    document.body.appendChild(t);
    setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, 2200);
  }

  /* ---------- allocation page ---------- */
  function allocPage() {
    var pg = document.getElementById('egxpfAlloc');
    if (pg) return pg;
    pg = el('div');
    pg.id = 'egxpfAlloc';
    var h = el('div', 'h');
    var back = el('button', 'egxpf-btn', '→');
    back.type = 'button';
    back.addEventListener('click', function () { pg.classList.remove('on'); });
    h.appendChild(back);
    h.appendChild(el('b', null, 'وزّع محفظتي'));
    var b = el('div', 'b');
    b.id = 'egxpfAllocBody';
    pg.appendChild(h); pg.appendChild(b);
    document.body.appendChild(pg);
    return pg;
  }

  function openAlloc() {
    css();
    var pg = allocPage();
    loadData(function () { renderAlloc(); pg.classList.add('on'); pg.scrollTop = 0; });
  }

  function renderAlloc() {
    var body = document.getElementById('egxpfAllocBody');
    if (!body) return;
    var a = alloc();
    var amt = Number(a.amount) || 0;
    body.innerHTML = '';
    body.appendChild(el('label', 'lab', 'المبلغ الكلي (جنيه مصري)'));
    var inp = document.createElement('input');
    inp.id = 'egxpfAllocCap';
    inp.type = 'number';
    inp.inputMode = 'decimal';
    inp.placeholder = 'مثالاً 80000';
    inp.value = amt ? String(amt) : '';
    inp.style.cssText = 'width:100%;box-sizing:border-box;padding:11px;border-radius:11px;border:1px solid rgba(138,107,255,.5);background:#120e22;color:#f4efff;font-family:inherit;font-weight:800;font-size:14px;direction:ltr;text-align:center';
    inp.addEventListener('change', function () {
      var v = parseFloat(inp.value);
      var al = alloc();
      al.amount = (isFinite(v) && v > 0) ? Math.round(v) : null;
      if (!al.amount) al.assign = {};
      saveAlloc(al);
      renderAlloc(); renderBlock(); renderBar();
    });
    body.appendChild(inp);

    if (!syms().length) {
      body.appendChild(el('div', 'egxpf-note', 'محفظتك فاضية — ضيف أسهم من صفحة «محفظة استثمارية» الأول.'));
      return;
    }
    if (!amt) {
      body.appendChild(el('div', 'egxpf-note', 'اكتب المبلغ وهنقسّمه على خانات الفئة بأسهم محفظتك.'));
      return;
    }
    var plan = buildPlan(amt);
    if (!plan) return;
    var cat = plan.cat;
    body.appendChild(el('span', 'cat', 'الفئة ' + cat.id + ' · ' + cat.types.length + ' أسهم · أوزان ' + cat.weights.join('/') + ' · دفعات ' + cat.tranches.join('/')));
    if (plan.empty) {
      body.appendChild(el('div', 'egxpf-note', 'مفيش أسهم في محفظتك.')); return;
    }

    plan.filled.forEach(function (s, i) {
      var c = el('div', 'egxpf-card');
      var t = el('div', 't');
      var nm = el('div');
      nm.appendChild(el('div', 's', 'خانة ' + (i + 1) + ' · ' + TNAME[s.typeShown || s.type]));
      var nmx = nameOf(s.sym);
      if (nmx) nm.appendChild(el('div', 'egxpf-note', nmx));
      t.appendChild(nm);
      t.appendChild(el('span', 'w', 'وزن ' + s.weightShown + '%'));
      c.appendChild(t);

      var sel = document.createElement('select');
      var mine = syms();
      mine.forEach(function (x) {
        var o = document.createElement('option');
        o.value = x; o.textContent = x;
        if (x === s.sym) o.selected = true;
        sel.appendChild(o);
      });
      sel.addEventListener('change', function () {
        var al = alloc();
        al.assign = al.assign || {};
        /* بدّل: لو السهم الجديد مستخدم في خانة تانية، اعمله swap */
        var other = null;
        Object.keys(al.assign).forEach(function (k) { if (Number(k) !== s.idx && al.assign[k] === sel.value) other = Number(k); });
        if (other != null) al.assign[other] = s.sym;
        al.assign[s.idx] = sel.value;
        saveAlloc(al);
        renderAlloc(); renderBlock(); renderBar();
      });
      c.appendChild(sel);

      var g = el('div', 'egxpf-g');
      function cell(lab, val, cls) { var d = el('div', cls || ''); d.appendChild(el('span', null, lab)); d.appendChild(el('b', null, val)); return d; }
      g.appendChild(cell('المبلغ', money(s.amount), 'z'));
      g.appendChild(cell('أسهم الدفعة الأولى', s.shares1 ? lri(String(s.shares1)) : '—', 't2'));
      g.appendChild(cell('هدف قريب', s.plan.t1 != null ? lri(n1(s.plan.t1)) : '—', 't2'));
      g.appendChild(cell('هدف بعيد', s.plan.t2 != null ? lri(n1(s.plan.t2)) : '—', 't2'));
      g.appendChild(cell('منطقة الدخول', (s.plan.lo != null && s.plan.hi != null) ? lri(n1(s.plan.lo) + ' – ' + n1(s.plan.hi)) : (s.plan.entry != null ? lri(n1(s.plan.entry)) : '—'), 'z'));
      g.appendChild(cell('الوقف', s.plan.stop != null ? lri(n1(s.plan.stop)) : 'بدون وقف', 'st'));
      c.appendChild(g);

      var tr = el('div', 'egxpf-note');
      tr.textContent = 'الدفعات: ' + s.parts.map(function (p, k) { return 'د' + (k + 1) + ' ' + money(p); }).join(' · ');
      c.appendChild(tr);
      if (!s.plan.has) c.appendChild(el('div', 'warn', 'مفيش خطة سعرية للسهم ده في اللقطة دلوقتي — المبلغ محسوب، والمستويات هتظهر أول ما تبقى متاحة.'));
      body.appendChild(c);
    });

    var tot = el('div', 'tot');
    plan.totals.forEach(function (v, k) {
      var r = el('div', 'egxpf-row');
      r.appendChild(el('span', null, 'إجمالي الدفعة ' + (k + 1) + ' (' + cat.tranches[k] + '%)'));
      r.appendChild(el('b', null, money(v)));
      tot.appendChild(r);
    });
    var r1 = el('div', 'egxpf-row');
    r1.appendChild(el('span', null, 'إجمالي الموزّع'));
    r1.appendChild(el('b', null, money(plan.invested)));
    tot.appendChild(r1);
    var r2 = el('div', 'egxpf-row');
    r2.appendChild(el('span', null, 'لسه ما دخلش (بعد الدفعة الأولى)'));
    r2.appendChild(el('b', null, money(plan.notYet)));
    tot.appendChild(r2);
    body.appendChild(tot);

    if (plan.filled.length < cat.types.length) {
      body.appendChild(el('div', 'warn', 'الفئة ' + cat.id + ' بتوزّع على ' + cat.types.length + ' أسهم، ومحفظتك فيها ' + plan.filled.length + ' — أوزان الخانات الفاضية اتوزّعت بالتناسب على اللي موجود.'));
    }
    if (plan.extra.length) {
      body.appendChild(el('div', 'warn', 'أسهم في محفظتك مش داخلة التوزيع (' + plan.extra.length + '): ' + plan.extra.join(' · ')));
    }
    var save = el('button', 'egxpf-btn go', 'احفظ التوزيع');
    save.type = 'button';
    save.style.cssText = 'width:100%;margin-top:12px;padding:12px';
    save.addEventListener('click', function () {
      var al = alloc();
      al.amount = Math.round(amt);
      al.assign = al.assign || {};
      plan.filled.forEach(function (s) { al.assign[s.idx] = s.sym; });
      saveAlloc(al);
      toast('اتحفظ التوزيع ✓');
      renderBlock(); renderBar();
    });
    body.appendChild(save);
    body.appendChild(el('div', 'egxpf-note', 'التوزيع تعليمي، مش توصية. المستويات من خطة كل سهم في اللقطة.'));
  }

  /* ---------- wiring ---------- */
  function hook() {
    document.addEventListener('click', function (ev) {
      var t = ev.target;
      while (t && t !== document.body && t.nodeType === 1) {
        if (t.classList && t.classList.contains('egx-pfbtn')) {
          ev.preventDefault(); ev.stopPropagation();
          var card = t.closest ? t.closest('.ivcard') : null;
          var symEl = card ? card.querySelector('.ivsym') : null;
          var sym = symEl ? (symEl.textContent || '').trim() : '';
          if (sym) openConfirm(sym);
          return;
        }
        var txt = (t.textContent || '').trim();
        if (t.tagName === 'BUTTON' && txt === 'وزّع محفظتي') {
          ev.preventDefault(); ev.stopPropagation();
          openAlloc();
          return;
        }
        t = t.parentNode;
      }
    }, true);

    setInterval(function () { renderBar(); renderBlock(); }, 1500);
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
    else boot();
  }
  function boot() {
    css();
    loadData(function () { renderBar(); renderBlock(); });
    setTimeout(function () { renderBar(); renderBlock(); }, 1200);
    setTimeout(function () { renderBar(); renderBlock(); }, 3500);
  }

  hook();
})();
