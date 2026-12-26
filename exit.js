/* خطة الخروج من الأسهم الخاسرة — وحدة مستقلة (إضافة بس، مش بتعدل أي شاشة موجودة)
   بتقرا: names.json (أسماء الأسهم) · window.__EGX_SNAPD (الأسعار) · window.__egxPlan (المستويات) · egx_invpf_v1 (محفظتي)
*/
(function () {
  'use strict';
  if (window.__egxExitLoaded) return;
  window.__egxExitLoaded = true;

  var NAMES = null, cur = null;

  var CSS = ''
    + '#egxex{position:fixed;inset:0;z-index:100004;display:none;background:radial-gradient(120% 60% at 50% 0%,#2a1b3d 0%,#1b1226 45%,#150e1f 100%);'
    + 'font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif;color:#f7f5f9;direction:rtl;overflow-y:auto;-webkit-overflow-scrolling:touch}'
    + '#egxex.on{display:block}'
    + '#egxex .wrap{padding:14px 14px 26px;display:flex;flex-direction:column;gap:12px;min-height:100%;box-sizing:border-box}'
    + '#egxex .top{display:flex;align-items:center;gap:8px}'
    + '#egxex .top h1{font-size:16px;margin:0;font-weight:700}'
    + '#egxex .bk{width:30px;height:30px;border-radius:50%;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.10);display:flex;align-items:center;justify-content:center;font-size:15px;color:#d5cbe1;cursor:pointer}'
    + '#egxex .card{background:linear-gradient(180deg,#2d223a,#241a31);border:1px solid rgba(255,255,255,.07);border-radius:20px;padding:14px}'
    + '#egxex .card.gold{border-color:rgba(255,214,10,.35)}'
    + '#egxex .lbl{font-size:11px;color:#b49fcc;margin:0 0 8px}'
    + '#egxex .sym{display:flex;align-items:center;gap:10px}'
    + '#egxex .bd{width:34px;height:34px;border-radius:11px;background:#3a2a52;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;color:#ffd60a;flex:0 0 auto}'
    + '#egxex .sym b{font-size:15px}#egxex .sym small{display:block;font-size:11px;color:#b49fcc;font-weight:400}'
    + '#egxex .pr{margin-inline-start:auto;text-align:left;direction:ltr;flex:0 0 auto}#egxex .pr b{font-size:19px}#egxex .pr small{display:block;font-size:11.5px}'
    + '#egxex .srch{display:flex;align-items:center;gap:9px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.10);border-radius:14px;padding:10px 12px}'
    + '#egxex .srch input{flex:1;border:0;background:transparent;color:#f7f5f9;font-family:inherit;font-size:13.5px;outline:none;text-align:right;padding:0}'
    + '#egxex .hit{display:flex;align-items:center;gap:10px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.06);border-radius:15px;padding:10px 12px;cursor:pointer}'
    + '#egxex .hit .nm{min-width:0}#egxex .hit .nm b{font-size:13.5px;display:block}#egxex .hit .nm small{font-size:10.5px;color:#b49fcc;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:190px}'
    + '#egxex .hit .p{margin-inline-start:auto;text-align:left;direction:ltr;flex:0 0 auto}#egxex .hit .p b{font-size:13.5px}#egxex .hit .p small{display:block;font-size:11px}'
    + '#egxex .kv{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}'
    + '#egxex .kv div{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.06);border-radius:14px;padding:9px 11px}'
    + '#egxex .kv span{display:block;font-size:10.5px;color:#b49fcc;margin-bottom:3px}#egxex .kv b{font-size:14px;direction:ltr;display:inline-block}'
    + '#egxex .row{display:flex;align-items:center;gap:9px;background:rgba(255,255,255,.04);border-radius:13px;padding:9px 11px;font-size:12.5px}'
    + '#egxex .row+.row{margin-top:7px}'
    + '#egxex .dot{width:7px;height:7px;border-radius:50%;flex:0 0 auto}'
    + '#egxex .g{color:#2fbf8f}#egxex .r{color:#ff6b6b}#egxex .y{color:#ffd60a}#egxex .n{color:#b49fcc}'
    + '#egxex .v{margin-inline-start:auto;font-weight:700;direction:ltr;white-space:nowrap}'
    + '#egxex .note{font-size:11px;color:#b49fcc;line-height:1.6}'
    + '#egxex .foot{font-size:10.5px;color:#8f7fa8;text-align:center;margin-top:auto;line-height:1.6}'
    + '#egxex .inp{display:flex;flex-direction:column;gap:4px;background:rgba(255,255,255,.05);border:1px dashed rgba(255,255,255,.18);border-radius:13px;padding:9px 11px}'
    + '#egxex .inp span{font-size:10.5px;color:#b49fcc}'
    + '#egxex .inp input{border:0;background:transparent;color:#f7f5f9;font-family:inherit;font-size:13.5px;outline:none;direction:ltr;text-align:right;width:100%;padding:0}'
    + '#egxex .auto{display:flex;align-items:center;gap:8px;background:rgba(47,191,143,.10);border:1px solid rgba(47,191,143,.35);border-radius:13px;padding:9px 11px;font-size:12px}'
    + '#egxex .tag{font-size:10px;padding:2px 7px;border-radius:999px;background:rgba(47,191,143,.18);color:#2fbf8f;border:1px solid rgba(47,191,143,.35);flex:0 0 auto}'
    + '#egxex .ex{display:grid;grid-template-columns:auto 1fr auto;gap:9px;align-items:center;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.06);border-radius:14px;padding:10px 11px}'
    + '#egxex .ex+.ex{margin-top:7px}'
    + '#egxex .ex .q{background:rgba(255,214,10,.12);border:1px solid rgba(255,214,10,.35);color:#ffd60a;font-size:11.5px;font-weight:700;padding:3px 8px;border-radius:999px;white-space:nowrap}'
    + '#egxex .ex .w{font-size:12.5px;line-height:1.45}#egxex .ex .w small{display:block;font-size:10.5px;color:#b49fcc}'
    + '#egxex .ex .cash{direction:ltr;font-weight:700;font-size:12.5px;white-space:nowrap}'
    + '#egxex .ex.stop .q{background:rgba(255,107,107,.12);border-color:rgba(255,107,107,.35);color:#ff6b6b}'
    + '#egxex .ex.re .q{background:rgba(87,30,184,.35);border-color:rgba(87,30,184,.7);color:#d5cbe1}'
    + '#egxex .big{font-size:14.5px;font-weight:700;line-height:1.55}'
    + '#egxex .ent{margin-top:10px;display:flex;align-items:center;gap:10px;background:linear-gradient(180deg,#3a2a52,#2d223a);border:1px solid rgba(255,214,10,.30);border-radius:18px;padding:13px 14px;cursor:pointer}'
    + '#egxex .ent b{font-size:14px}#egxex .ent small{display:block;font-size:11px;color:#b49fcc;font-weight:400}'
    + '#egxex .ent .ic{width:34px;height:34px;border-radius:11px;background:rgba(255,214,10,.14);display:flex;align-items:center;justify-content:center;color:#ffd60a;font-size:16px;flex:0 0 auto}'
    + '#egxex .hdrent{margin-inline-start:8px;font-size:11.5px;font-weight:700;color:#ffd60a;background:rgba(255,214,10,.10);border:1px solid rgba(255,214,10,.40);border-radius:999px;padding:5px 10px;cursor:pointer;white-space:nowrap;font-family:inherit}'
    + '#egxex-ent{margin:2px 0 0;display:flex;align-items:center;gap:10px;background:linear-gradient(180deg,#3a2a52,#2d223a);border:1px solid rgba(255,214,10,.30);border-radius:18px;padding:12px 13px;cursor:pointer;font-family:inherit;direction:rtl;box-sizing:border-box;width:100%}'
    + '#egxex-ent .tx{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1 1 auto;text-align:right}'
    + '#egxex-ent .tx b{display:block;font-size:13.5px;line-height:1.45;color:#f7f5f9;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '#egxex-ent .tx small{display:block;font-size:10.5px;line-height:1.4;color:#b49fcc;font-weight:400;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '#egxex-ent .ic{width:34px;height:34px;border-radius:11px;background:rgba(255,214,10,.14);display:flex;align-items:center;justify-content:center;color:#ffd60a;font-size:16px;flex:0 0 auto}'
    + '#egxex-hdr{display:none;width:auto;height:26px;min-width:0;flex:0 0 auto;margin:0 6px;font-size:11.5px;font-weight:700;color:#ffd60a;background:rgba(255,214,10,.10);border:1px solid rgba(255,214,10,.40);border-radius:999px;padding:0 11px;cursor:pointer;white-space:nowrap;font-family:inherit;line-height:1;align-items:center;justify-content:center}'
    + 'html.egxd-chart #egxex-hdr{display:inline-flex}'

  function el(tag, cls, html) { var d = document.createElement(tag); if (cls) d.className = cls; if (html != null) d.innerHTML = html; return d; }
  function n2(x) { return (x == null || !isFinite(x)) ? null : Math.round(x * 100) / 100; }
  function money(x) { if (x == null || !isFinite(x)) return '—'; return Math.round(x).toLocaleString('en-US'); }
  function px2(x) { return (x == null || !isFinite(x)) ? '—' : (Math.round(x * 100) / 100).toFixed(2); }
  function pct(x) { if (x == null || !isFinite(x)) return '—'; var v = Math.round(x * 10) / 10; if (v === 0) return '0.0%'; return (v > 0 ? '+' : '') + v.toFixed(1) + '%'; }
  function chCls(x) { if (x == null || !isFinite(x)) return 'n'; var v = Math.round(x * 10) / 10; return v > 0 ? 'g' : (v < 0 ? 'r' : 'n'); }
  function lri(s) { return '<span dir="ltr">' + s + '</span>'; }

  function snap() { return window.__EGX_SNAPD || null; }
  function price(sym) {
    var s = snap(); if (!s || !s.EGX_SNAPSHOT_PRICES) return null;
    var r = s.EGX_SNAPSHOT_PRICES[sym]; if (!r || r.closePrice == null) return null;
    return { c: Number(r.closePrice), p: r.prevClose != null ? Number(r.prevClose) : null };
  }
  function change(sym) { var p = price(sym); if (!p || !p.p) return null; return (p.c - p.p) / p.p * 100; }
  function planOf(sym) { try { return window.__egxPlan ? window.__egxPlan(sym) : null; } catch (e) { return null; } }
  function pf() { try { var m = JSON.parse(localStorage.getItem('egx_invpf_v1') || '{}'); return (m && typeof m === 'object') ? m : {}; } catch (e) { return {}; } }
  function nameOf(sym) { return (NAMES && NAMES[sym]) || ''; }

  function loadNames(cb) {
    if (NAMES) { cb(); return; }
    fetch('names.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (x) {
      NAMES = (x && typeof x === 'object') ? x : {}; cb();
    }).catch(function () { NAMES = {}; cb(); });
  }

  /* ---------- UI ---------- */
  var root, wrap, view;

  function injectCSS() {
    if (document.getElementById('egxex-css')) return;
    var st = document.createElement('style'); st.id = 'egxex-css'; st.textContent = CSS; document.head.appendChild(st);
  }
  function build() {
    if (root) return;
    injectCSS();
    root = el('div'); root.id = 'egxex';
    wrap = el('div', 'wrap');
    root.appendChild(wrap);
    document.body.appendChild(root);
  }

  function open(sym) {
    build();
    root.classList.add('on');
    root.style.display = 'block';
    root.scrollTop = 0;
    loadNames(function () { if (sym) showPlan(sym); else showSearch(); });
  }
  function close() { if (root) { root.classList.remove('on'); root.style.display = ''; } }

  function head(title) {
    var t = el('div', 'top');
    var b = el('div', 'bk', '›'); b.setAttribute('role', 'button'); b.setAttribute('aria-label', 'رجوع');
    b.addEventListener('click', function () { if (view === 'plan') { showSearch(); } else { close(); } });
    t.appendChild(b); t.appendChild(el('h1', null, title));
    return t;
  }

  function showSearch() {
    view = 'search';
    wrap.innerHTML = '';
    wrap.appendChild(head('خطة خروج من الأسهم الخاسرة'));

    var box = el('div', 'srch');
    var inp = document.createElement('input');
    inp.type = 'search'; inp.dir = 'rtl'; inp.placeholder = 'اسم السهم أو الكود';
    inp.setAttribute('aria-label', 'بحث');
    box.appendChild(el('span', null, '⌕')); box.appendChild(inp);
    wrap.appendChild(box);
    wrap.appendChild(el('div', 'note', 'اكتب اسم السهم أو الكود، والنتايج بتظهر وانت بتكتب.'));

    var list = el('div'); wrap.appendChild(list);

    function render() {
      list.innerHTML = '';
      var q = (inp.value || '').trim().toLowerCase();
      var s = snap(); var pr = (s && s.EGX_SNAPSHOT_PRICES) || {};
      var out = [];
      Object.keys(pr).forEach(function (k) {
        if (/_r\d+$/i.test(k)) return;
        var nm = nameOf(k) || '';
        if (q && k.toLowerCase().indexOf(q) < 0 && nm.toLowerCase().indexOf(q) < 0) return;
        out.push(k);
      });
      out.sort(function (a, b) { return a.localeCompare(b); });
      out = out.slice(0, 12);
      if (!out.length) { list.appendChild(el('div', 'note', 'مفيش سهم بالاسم أو الكود ده.')); return; }
      out.forEach(function (sym) {
        var p = price(sym), ch = change(sym);
        var h = el('div', 'hit');
        h.appendChild(el('div', 'bd', sym.slice(0, 2)));
        var nm = el('div', 'nm'); nm.appendChild(el('b', null, sym));
        nm.appendChild(el('small', null, nameOf(sym) || '—'));
        h.appendChild(nm);
        var pp = el('div', 'p'); pp.appendChild(el('b', null, px2(p ? p.c : null)));
        pp.appendChild(el('small', chCls(ch), ch == null ? '' : pct(ch)));
        h.appendChild(pp);
        h.addEventListener('click', function () { showPlan(sym); });
        list.appendChild(h);
      });
    }
    inp.addEventListener('input', render);
    render();

    var c = el('div', 'card');
    c.appendChild(el('p', 'lbl', 'إزاي بتشتغل'));
    c.appendChild(el('div', 'big', 'تختار السهم، بتكتب متوسط شراءك وعدد أسهمك لو عايز، وبنقولك انت فين من المستويات وإمتى الخروج، وبعدها خطة تنفيذ بأرقام أسهم وجنيه.'));
    wrap.appendChild(c);
    wrap.appendChild(el('div', 'foot', 'تعليمي، مش توصية · الأسعار من إغلاق آخر جلسة'));
  }

  function showPlan(sym) {
    view = 'plan'; cur = sym;
    var p = price(sym), ch = change(sym), pl = planOf(sym), my = pf()[sym] || null;
    var PX = p ? p.c : null;
    var lv = pl && pl.state === 'available' ? pl : null;

    wrap.innerHTML = '';
    var t = el('div', 'top');
    var b = el('div', 'bk', '›'); b.setAttribute('role', 'button'); b.setAttribute('aria-label', 'رجوع');
    b.addEventListener('click', function () { showSearch(); });
    t.appendChild(b); t.appendChild(el('h1', null, 'خطة الخروج'));
    wrap.appendChild(t);

    /* السهم */
    var c0 = el('div', 'card');
    var sm = el('div', 'sym');
    sm.appendChild(el('div', 'bd', sym.slice(0, 2)));
    var nm = el('div'); nm.appendChild(el('b', null, sym)); nm.appendChild(el('small', null, nameOf(sym) || '')); sm.appendChild(nm);
    var pp = el('div', 'pr'); pp.appendChild(el('b', null, px2(PX)));
    var chs = el('small', chCls(ch), ch == null ? '' : pct(ch)); pp.appendChild(chs);
    sm.appendChild(pp); c0.appendChild(sm);
    wrap.appendChild(c0);

    /* الخطوة ١ */
    var c1 = el('div', 'card gold');
    c1.appendChild(el('p', 'lbl', 'الخطوة 1 · متوسط الشراء (اختياري)'));
    if (my) {
      var a = el('div', 'auto');
      a.appendChild(el('span', 'tag', 'في محفظتك'));
      var z = (my.plan && my.plan.zone) ? my.plan.zone : '';
      a.appendChild(el('span', null, 'منطقة الدخول ' + lri(z) + (my.plan && my.plan.stop ? ' · وقف ' + lri(my.plan.stop) : '')));
      c1.appendChild(a);
    }
    var fields = el('div'); fields.style.cssText = 'display:flex;gap:8px;margin-top:' + (my ? '9px' : '0');
    function mkInp(label, id) {
      var d = el('div', 'inp'); d.style.flex = '1';
      d.appendChild(el('span', null, label));
      var i = document.createElement('input'); i.type = 'number'; i.min = '0'; i.step = 'any'; i.id = id; i.dir = 'ltr';
      i.setAttribute('aria-label', label);
      d.appendChild(i); return { box: d, input: i };
    }
    var A = mkInp('متوسط الشراء', 'egxexA'), S = mkInp('عدد الأسهم', 'egxexS');
    fields.appendChild(A.box); fields.appendChild(S.box);
    c1.appendChild(fields);
    c1.appendChild(el('p', 'note', 'السهم مش في محفظتك أو المحفظة مش محفوظة فيه متوسط — اكتبهم لو عايز حساب الربح والخسارة. لو سبتهم فاضيين، بنعرض المستويات بس.'));

    /* انت فين */
    var c2 = el('div', 'card'); c2.appendChild(el('p', 'lbl', 'انت دلوقتي فين'));
    var big = el('div', 'big'); c2.appendChild(big);
    var kv = el('div', 'kv'); c2.appendChild(kv);
    wrap.appendChild(c1); wrap.appendChild(c2);

    /* الخطة */
    var c3 = el('div', 'card'); c3.appendChild(el('p', 'lbl', 'الخطة'));
    wrap.appendChild(c3);

    /* خطة التنفيذ */
    var c4 = el('div', 'card gold'); c4.appendChild(el('p', 'lbl', 'خطة التنفيذ'));
    wrap.appendChild(c4);

    /* لو عايز تكمل */
    var c5 = el('div', 'card'); c5.appendChild(el('p', 'lbl', 'لو عايز تكمل في السهم'));
    if (lv) {
      [['g', 'الإضافة عند الدعم ' + lri(px2(lv.stop)) + ' لو ارتد منه بشمعة خضرا'],
       ['g', 'أو بعد إغلاق فوق المقاومة ' + lri(px2(lv.entry)) + ' بشمعة تأكيد'],
       ['r', 'الوقف بعد الإضافة: إغلاق تحت ' + lri(px2(lv.stop))],
       ['y', 'شرط الاستمرار: إغلاق فوق ' + lri(px2(lv.entry))],
       ['r', 'شرط الخروج النهائي: إغلاق تحت ' + lri(px2(lv.stop))]
      ].forEach(function (x) {
        var r = el('div', 'row'); var d = el('span', 'dot ' + x[0]); r.appendChild(d); r.appendChild(el('span', null, x[1])); c5.appendChild(r);
      });
      c5.appendChild(el('p', 'note', 'كل الشروط على الإغلاق، مش على السعر اللحظي.'));
    } else {
      c5.appendChild(el('div', 'big', 'مفيش مستويات محسوبة للسهم ده، فمفيش شروط إضافة.'));
    }
    wrap.appendChild(c5);

    /* كارت جديد (إضافة بس، مش بيعدل أي حاجة موجودة): لو عايز تعمل متوسط */
    var c7 = el('div', 'card'); c7.appendChild(el('p', 'lbl', 'لو عايز تعمل متوسط'));
    var qRow = el('div'); qRow.style.cssText = 'display:flex;gap:8px';
    var QI = mkInp('كمية الإضافة', 'egxexQ'), SI2 = mkInp('تبيع كام دلوقتي', 'egxexQ2');
    qRow.appendChild(QI.box); qRow.appendChild(SI2.box); c7.appendChild(qRow);
    var c7kv = el('div', 'kv'); c7.appendChild(c7kv);
    var c7rows = el('div'); c7.appendChild(c7rows);
    var c7note = el('p', 'note', ''); c7.appendChild(c7note);
    wrap.appendChild(c7);

    function avgDraw() {
      var A_ = Number(A.input.value), S_ = Number(S.input.value);
      var Q_ = Number(QI.input.value), q_ = Number(SI2.input.value);
      var hasA = isFinite(A_) && A_ > 0, hasS = isFinite(S_) && S_ > 0;
      c7kv.innerHTML = ''; c7rows.innerHTML = ''; c7note.innerHTML = '';
      if (!lv || PX == null) {
        c7note.innerHTML = 'السهم ده مش عنده مستويات محسوبة في البيانات، فمفيش دعم نحسب عليه إضافة ولا إعادة شراء.';
        return;
      }
      if (!hasA || !hasS) {
        c7note.innerHTML = 'اكتب متوسط الشراء وعدد الأسهم فوق، وبعدها كمية الإضافة — ونحسبلك المتوسط الجديد والكمية والخسارة لو كسر الوقف.';
        return;
      }
      var stop = lv.stop, S0 = Math.round(S_);
      var exitNow = (PX - A_) * S_;
      var needsUp = (A_ / PX - 1) * 100;

      /* ١) أفضل وأضيف عند الدعم */
      var qAdd = isFinite(Q_) && Q_ > 0 ? Q_ : 0;
      var newQty = S_ + qAdd;
      var newCost = A_ * S_ + stop * qAdd;
      var newAvg = newQty > 0 ? newCost / newQty : A_;
      var lossAtStop = newCost - newQty * stop;
      if (qAdd > 0) {
        c7kv.appendChild(kvCell2('متوسطك بعد الإضافة', px2(newAvg)));
        c7kv.appendChild(kvCell2('الكمية بعدها', String(Math.round(newQty)) + ' سهم'));
        c7kv.appendChild(kvCell2('خسارتك لو كسر الوقف', money(lossAtStop) + ' ج', 'r'));
        c7kv.appendChild(kvCell2('تكلفة الإضافة', money(stop * qAdd) + ' ج'));
      }

      /* ٢) أبيع جزء دلوقتي وأشتري أرخص */
      var qSell = (isFinite(q_) && q_ > 0) ? Math.min(q_, S_) : 0;
      var rebuyAvg = null, rebuyLoss = null;
      if (qSell > 0) {
        var cashIn = qSell * PX;
        var realized = (PX - A_) * qSell;
        var costAfter = A_ * S_ - cashIn + qSell * stop;
        rebuyAvg = costAfter / S_;
        rebuyLoss = costAfter - S_ * stop;
        c7rows.appendChild(planRowRow('g',
          'تبيع ' + lri(String(Math.round(qSell))) + ' سهم دلوقتي بـ' + lri(money(cashIn)) + ' ج',
          (realized >= 0 ? '+' : '') + money(realized) + ' ج'));
        c7rows.appendChild(planRowRow('y',
          'وترجع تشتريهم عند ' + lri(px2(stop)) + ' — متوسطك يبقى ' + lri(px2(rebuyAvg)),
          'خسارة الوقف ' + money(rebuyLoss) + ' ج'));
      }

      /* ٣) المقارنة */
      c7rows.appendChild(planRowRow('r', 'تخرج دلوقتي على ' + lri(px2(PX)),
        (exitNow >= 0 ? '+' : '') + money(exitNow) + ' ج'));
      if (qAdd > 0) c7rows.appendChild(planRowRow('y',
        'تفضل وتضيف ' + lri(String(Math.round(qAdd))) + ' سهم عند ' + lri(px2(stop)),
        'متوسطك ' + px2(newAvg) + ' · خسارة الوقف ' + money(lossAtStop) + ' ج'));

      var msg = (A_ > PX)
        ? ('السهم محتاج يرتفع ' + pct(needsUp) + ' عشان ترجع لتعادلك على متوسطك الحالي')
        : ('انت أصلًا فوق متوسطك بـ' + pct((PX / A_ - 1) * 100));
      if (qAdd > 0) msg += (newAvg > PX ? ' · وبعد الإضافة يحتاج ' + pct((newAvg / PX - 1) * 100) : ' · وبعد الإضافة انت فوق متوسطك الجديد');
      c7note.innerHTML = msg + '. الإضافة عند الوقف نفسه مش بتزوّد خسارتك لو كسر الوقف (بتشتري بسعر الوقف)، بس تحت الوقف كل سهم زيادة بيزوّد الخسارة.';

      function planRowRow(dot, text, val) {
        var r = el('div', 'row');
        r.appendChild(el('span', 'dot ' + dot));
        r.appendChild(el('span', null, text));
        if (val) r.appendChild(el('span', 'v', val));
        return r;
      }
    }
    function kvCell2(label, val, cls) {
      var d = el('div'); d.appendChild(el('span', null, label));
      d.appendChild(el('b', cls || '', val)); return d;
    }
    QI.input.addEventListener('input', avgDraw);
    SI2.input.addEventListener('input', avgDraw);
    A.input.addEventListener('input', avgDraw);
    S.input.addEventListener('input', avgDraw);
    avgDraw();

    /* النتيجة */
    var c6 = el('div', 'card'); c6.appendChild(el('p', 'lbl', 'النتيجة لو نفّذت الخطة')); wrap.appendChild(c6);

    wrap.appendChild(el('div', 'foot', 'تعليمي، مش توصية · الأرقام من بيانات الجلسة الماضية'));

    function draw() {
      var A_ = Number(A.input.value), S_ = Number(S.input.value);
      var hasA = isFinite(A_) && A_ > 0, hasS = isFinite(S_) && S_ > 0;
      var cost = (hasA && hasS) ? A_ * S_ : null;

      /* انت فين */
      var parts = [];
      function pabs(x) { var v = Math.round(Math.abs(x) * 10) / 10; return v + '%'; }
      if (hasA && PX != null) parts.push((PX >= A_ ? 'فوق متوسطك بـ' : 'تحت متوسطك بـ') + lri(pabs((PX - A_) / A_ * 100)));
      if (lv && PX != null) parts.push((PX >= lv.stop ? 'وفوق الدعم بـ' : 'وتحت الدعم بـ') + lri(pabs((PX - lv.stop) / lv.stop * 100)));
      if (lv && PX != null && Math.abs(lv.entry - PX) > 0.0001) parts.push((lv.entry > PX ? 'وتحت الدخول بـ' : 'وفوق الدخول بـ') + lri(pabs((PX - lv.entry) / lv.entry * 100)));
      big.innerHTML = parts.length ? parts.join('، ') + '.' : 'مفيش مستويات كفاية للسهم ده عشان نقول انت فين.';
      kv.innerHTML = '';
      if (hasS) {
        var val = PX != null ? S_ * PX : null;
        kv.appendChild(kvCell('القيمة دلوقتي', money(val) + ' ج'));
        if (cost) kv.appendChild(kvCell('الخسارة/المكسب', (val - cost > 0 ? '+' : '') + money(val - cost) + ' ج', val - cost < 0 ? 'r' : 'g'));
        if (cost) kv.appendChild(kvCell('التكلفة', money(cost) + ' ج'));
      }

      /* الخطة */
      c3.innerHTML = '<p class="lbl">الخطة</p>';
      if (!lv) {
        c3.appendChild(el('div', 'big', 'مفيش خطة — ' + ((pl && pl.why) ? pl.why : 'مفيش دعم مؤكد تحت السعر.')));
        c4.innerHTML = '<p class="lbl">خطة التنفيذ</p>';
        c4.appendChild(el('div', 'big', 'مفيش مستويات في البيانات، فمفيش خطة تنفيذ.'));
        c6.innerHTML = '<p class="lbl">النتيجة لو نفّذت الخطة</p>';
        c6.appendChild(el('div', 'big', 'مفيش خطة تتنفذ.'));
        return;
      }
      c3.appendChild(planRow('r',
        'كسر ' + lri(px2(lv.stop)) + ' (الدعم) = خروج' + (hasS ? ' ' + lri(String(Math.round(S_))) + ' سهم بـ' + lri(money(S_ * lv.stop)) + ' ج' : ''),
        (hasS && cost) ? 'خسارة ' + lri(money(cost - S_ * lv.stop)) + ' ج' : (hasS ? money(S_ * lv.stop) + ' ج' : '')));
      c3.appendChild(planRow('y', 'رجع فوق ' + lri(px2(lv.entry)) + ' (الدخول) يعني استنى', 'حتى ' + px2(lv.t1 || lv.entry)));
      if (lv.t1 != null) c3.appendChild(planRow('g',
        'وصل ' + lri(px2(lv.t1)) + ' (الهدف)' + (hasS ? ' = بيع ' + lri(String(Math.round(S_))) + ' سهم بـ' + lri(money(S_ * lv.t1)) + ' ج' : ''),
        (function () { var pf = S_ * (lv.t1 - (hasA ? A_ : lv.entry));
          return (pf > 0 ? '+' : '') + lri(money(pf)) + ' ج ' + (pf >= 0 ? 'ربح' : 'خسارة'); })()));

      /* خطة التنفيذ */
      var levels = [lv.entry, lv.t1, lv.t2].filter(function (x) { return x != null && isFinite(x) && (PX == null || x > PX); }).sort(function (a, b) { return a - b; });
      var uniq = []; levels.forEach(function (x) { if (!uniq.length || Math.abs(uniq[uniq.length - 1] - x) > 0.0001) uniq.push(x); });
      levels = uniq;
      c4.innerHTML = '<p class="lbl">خطة التنفيذ</p>';
      if (!levels.length) {
        c4.appendChild(el('div', 'big', 'مفيش مستوى فوق السعر في البيانات، فمفيش توزيع بيع.'))
      } else {
        var w = levels.length >= 3 ? [0.5, 0.25, 0.25] : (levels.length === 2 ? [0.5, 0.5] : [1]);
        w = w.slice(0, levels.length);
        var left = hasS ? S_ : null;
        levels.forEach(function (L, i) {
          var qty = hasS ? (i === levels.length - 1 ? left : Math.floor(S_ * w[i])) : null;
          if (hasS) left -= qty;
          var label = (Math.abs(L - lv.entry) < 0.0001) ? 'المقاومة (الدخول)' : ((lv.t1 != null && Math.abs(L - lv.t1) < 0.0001) ? 'الهدف' : 'الهدف البعيد');
          var qtag = hasS ? (qty + ' سهم') : (Math.round(w[i] * 100) + '%');
          var cash = hasS ? money(qty * L) + ' ج' : (w[i] * 100) + '% من الكمية';
          var row = el('div', 'ex');
          row.appendChild(el('span', 'q', qtag));
          var wr = el('span', 'w', 'بيع عند ' + lri(px2(L)) + '<small>' + label + '</small>');
          row.appendChild(wr);
          var cs = el('span', 'cash g', cash); row.appendChild(cs);
          c4.appendChild(row);
        });
        var exRow = el('div', 'ex stop');
        exRow.appendChild(el('span', 'q', hasS ? (S_ + ' سهم') : 'كل الكمية'));
        exRow.appendChild(el('span', 'w', 'كسر ' + lri(px2(lv.stop)) + ' قبل أي بيع<small>اقفل الكمية كلها · لو حصل بعد بيع، اقفل الباقي بس</small>'));
        exRow.appendChild(el('span', 'cash r', hasS ? money(S_ * lv.stop) + ' ج' : '—'));
        c4.appendChild(exRow);
        var reRow = el('div', 'ex re');
        reRow.appendChild(el('span', 'q', hasS ? Math.max(1, Math.floor(S_ / 2)) + ' سهم' : 'نص الكمية'));
        reRow.appendChild(el('span', 'w', 'إعادة دخول بعد إغلاق فوق ' + lri(px2(lv.entry)) + ' + شمعة تأكيد<small>الوقف ' + lri(px2(lv.stop)) + '</small>'));
        reRow.appendChild(el('span', 'cash y', 'عند ' + px2(lv.entry)));
        c4.appendChild(reRow);
        c4.appendChild(el('p', 'note', 'التقسيم ' + (levels.length >= 3 ? '50/25/25' : (levels.length === 2 ? '50/50' : '100')) + ' على ' + levels.length + ' مستوى حقيقي في البيانات. مفيش مستوى بنعرضه مش موجود في البيانات.'));

        /* النتيجة */
        c6.innerHTML = '<p class="lbl">النتيجة لو نفّذت الخطة</p>';
        if (hasS) {
          var tot = 0, leftS = S_;
          levels.forEach(function (L, i) {
            var qty = (i === levels.length - 1 ? leftS : Math.floor(S_ * w[i]));
            leftS -= qty; tot += qty * L;
          });
          var kk = el('div', 'kv');
          kk.appendChild(kvCell('لو باع على المستويات', money(tot) + ' ج', 'g'));
          if (cost) kk.appendChild(kvCell('مقابل التكلفة ' + money(cost) + ' ج', (tot - cost > 0 ? '+' : '') + money(tot - cost) + ' ج', tot - cost < 0 ? 'r' : 'g'));
          kk.appendChild(kvCell('لو ضرب الوقف بدري', money(S_ * lv.stop) + ' ج', 'r'));
          if (cost) kk.appendChild(kvCell('الخسارة وقتها', money(S_ * lv.stop - cost) + ' ج', 'r'));
          c6.appendChild(kk);
        } else {
          c6.appendChild(el('div', 'big', 'اكتب عدد الأسهم عشان نحسب الجنيهات.'));
        }
      }
    }

    function kvCell(label, val, cls) {
      var d = el('div'); d.appendChild(el('span', null, label));
      var b = el('b', cls || '', val); d.appendChild(b); return d;
    }
    function planRow(dot, text, val) {
      var r = el('div', 'row');
      r.appendChild(el('span', 'dot ' + dot));
      r.appendChild(el('span', null, text));
      if (val) r.appendChild(el('span', 'v', val));
      return r;
    }

    A.input.addEventListener('input', draw);
    S.input.addEventListener('input', draw);
    A.input.value = ''; S.input.value = '';
    draw();
  }

  /* ---------- مداخل ---------- */
  function entryHome() {
    var fr = document.querySelector('#egxd .egxd-scr[data-scr="doors"] .egxd-frame');
    if (!fr || document.getElementById('egxex-ent')) return;
    var b = el('div', 'ent'); b.id = 'egxex-ent';
    b.appendChild(el('span', 'ic', '↩'));
    var tx = el('div', 'tx'); tx.appendChild(el('b', null, 'خطة خروج من الأسهم الخاسرة'));
    tx.appendChild(el('small', null, 'لو سهمك نازل — اعرف انت فين وإمتى تخرج')); b.appendChild(tx);
    b.addEventListener('click', function () { open(); });
    var foot = fr.querySelector('.egxd-foot');
    if (foot) fr.insertBefore(b, foot); else fr.appendChild(b);
  }
  function entryHeader() {
    var h = document.getElementById('egxdHdr');
    if (!h || document.getElementById('egxex-hdr')) return;
    var b = document.createElement('button'); b.type = 'button'; b.id = 'egxex-hdr'; b.className = 'hdrent';
    b.textContent = 'خطة الخروج';
    b.addEventListener('click', function () {
      var sym = '';
      try { var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}'); sym = v && v.sym ? v.sym : ''; } catch (e) {}
      open(sym || null);
    });
    var sp = h.querySelector('.sp');
    if (sp) h.insertBefore(b, sp); else h.appendChild(b);
  }
  function hooks() {
    try { injectCSS(); } catch (e) {}
    try { entryHome(); entryHeader(); } catch (e) {}
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hooks); else hooks();
  var iv = setInterval(hooks, 1500);
  setTimeout(function () { clearInterval(iv); }, 60000);
  window.__egxExitOpen = open;
})();
