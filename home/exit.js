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
    fetch('../names.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (x) {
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

    wrap.appendChild(c1);

    /* الخطوات — الشكل اللي أحمد وافق عليه: سطر خسارة، سطر استعجال، وبعدها مسارين */
    var cSteps = el('div', 'card gold'); cSteps.id = 'egxexSteps';
    var stepsBox = el('div'); cSteps.appendChild(stepsBox);
    wrap.appendChild(cSteps);

    /* الكميات: نفس الخانتين اللي كانت في كارت المتوسط */
    var c7 = el('div', 'card'); c7.appendChild(el('p', 'lbl', 'غيّر الكميات لو حابب'));
    var qRow = el('div'); qRow.style.cssText = 'display:flex;gap:8px';
    var QI = mkInp('تشتري كام عند الدعم', 'egxexQ'), SI2 = mkInp('تبيع كام دلوقتي', 'egxexQ2');
    qRow.appendChild(QI.box); qRow.appendChild(SI2.box); c7.appendChild(qRow);
    c7.appendChild(el('p', 'note', 'سايبهم فاضيين يعني نص الكمية.'));
    wrap.appendChild(c7);

    var S_ENT = 'color:#5fd7ff;font-weight:800';
    var S_TGT = 'color:#ffd60a;font-weight:800;text-shadow:0 0 8px rgba(255,214,10,.7)';
    var S_STP = 'color:#ff4d5e;font-weight:800';
    var S_WHT = 'color:#f7f5f9;font-weight:800';
    function cw(st, t) { return '<span style="' + st + '">' + lri(t) + '</span>'; }
    function line(txt, style) {
      var d = el('div'); d.style.cssText = 'font-size:14px;line-height:1.7;margin:0 0 6px;' + (style || '');
      d.innerHTML = txt; return d;
    }
    function head(txt) {
      var d = el('div'); d.style.cssText = 'font-size:12.5px;font-weight:800;color:#ffd60a;margin:14px 0 6px';
      d.textContent = txt; return d;
    }
    function step(n, txt) {
      var d = el('div');
      d.style.cssText = 'display:flex;gap:9px;align-items:flex-start;background:rgba(255,255,255,.045);'
        + 'border:1px solid rgba(255,255,255,.06);border-radius:13px;padding:9px 11px;margin-top:6px;font-size:13px;line-height:1.65';
      var q = el('span', null, String(n));
      q.style.cssText = 'flex:0 0 auto;width:20px;height:20px;border-radius:50%;background:rgba(255,214,10,.14);'
        + 'border:1px solid rgba(255,214,10,.35);color:#ffd60a;font-size:11.5px;font-weight:800;display:flex;'
        + 'align-items:center;justify-content:center;margin-top:1px';
      var t = el('span'); t.innerHTML = txt; t.style.cssText = 'flex:1 1 auto';
      d.appendChild(q); d.appendChild(t); return d;
    }

    function stepsDraw() {
      var A_ = Number(A.input.value), S_ = Number(S.input.value);
      var Q_ = Number(QI.input.value), q_ = Number(SI2.input.value);
      var hasA = isFinite(A_) && A_ > 0, hasS = isFinite(S_) && S_ > 0;
      stepsBox.innerHTML = '';
      if (PX == null) {
        stepsBox.appendChild(line('السعر مش متاح دلوقتي، فمش هنقدر نحسب.', 'color:#b49fcc'));
        return;
      }
      if (!hasA || !hasS) {
        stepsBox.appendChild(line('اكتب متوسط الشراء وعدد الأسهم فوق، وهنجهزلك خطوات الخروج بالأرقام.', 'color:#b49fcc'));
        return;
      }
      var loss = (PX - A_) * S_;
      if (loss < -0.5) {
        stepsBox.appendChild(line('انت خسران ' + cw(S_STP, money(-loss) + ' جنيه') + ' دلوقتي.', 'font-weight:800'));
      } else if (loss > 0.5) {
        stepsBox.appendChild(line('انت كسبان ' + cw(S_ENT, money(loss) + ' جنيه') + ' دلوقتي.', 'font-weight:800'));
      } else {
        stepsBox.appendChild(line('انت على متوسطك بالظبط دلوقتي.', 'font-weight:800'));
      }
      if (lv) {
        if (PX > lv.stop) {
          stepsBox.appendChild(line('السهم دلوقتي فوق الدعم ' + cw(S_STP, px2(lv.stop)) + '، فالقرار مش مستعجل.', 'color:#d9cdea'));
        } else {
          stepsBox.appendChild(line('السهم دلوقتي تحت الدعم ' + cw(S_STP, px2(lv.stop)) + '، فالقرار مستعجل.', 'color:#ff9aa6'));
        }
      } else {
        stepsBox.appendChild(line('السهم ده مش عنده مستويات محسوبة في البيانات، فمفيش دعم ولا وقف نحسب عليهم.', 'color:#d9cdea'));
      }

      /* مسار ١: تخرج */
      var qSell = (isFinite(q_) && q_ > 0) ? Math.min(Math.round(q_), Math.round(S_)) : Math.max(1, Math.round(S_ / 2));
      if (qSell > S_) qSell = Math.round(S_);
      var cash = qSell * PX;
      var rest = Math.round(S_) - qSell;
      stepsBox.appendChild(head('لو عايز تخرج:'));
      var n = 1;
      stepsBox.appendChild(step(n++, 'بيع ' + cw(S_WHT, String(qSell) + ' سهم') + ' دلوقتي، هتاخد ' + cw(S_ENT, money(cash) + ' جنيه') + '.'));
      if (lv && rest > 0) {
        stepsBox.appendChild(step(n++, 'سيب ' + cw(S_WHT, String(rest)) + '، وحط لهم وقف ' + cw(S_STP, px2(lv.stop)) + ' — أول ما يقفل تحته بيعهم.'));
        if (lv.t1 != null) stepsBox.appendChild(step(n++, 'لو طلع ' + cw(S_TGT, px2(lv.t1)) + ' بيع الباقي.'));
      } else if (rest > 0) {
        stepsBox.appendChild(step(n++, 'سيب ' + cw(S_WHT, String(rest)) + ' لحد ما تلاقي مستوى واضح تبيع عنده.'));
      }

      /* مسار ٢: تفضل */
      if (lv) {
        var qAdd = (isFinite(Q_) && Q_ > 0) ? Math.round(Q_) : Math.max(1, Math.round(S_ / 2));
        var newQty = S_ + qAdd;
        var newCost = A_ * S_ + lv.stop * qAdd;
        var newAvg = newCost / newQty;
        var lossAtStop = newCost - newQty * lv.stop;
        stepsBox.appendChild(head('لو عايز تفضل في السهم:'));
        var m = 1;
        stepsBox.appendChild(step(m++, 'استنى ينزل ' + cw(S_STP, px2(lv.stop)) + '.'));
        stepsBox.appendChild(step(m++, 'لو ارتد منها بشمعة خضرا، اشتري ' + cw(S_WHT, String(qAdd) + ' سهم') + ' بـ' + cw(S_ENT, money(lv.stop * qAdd) + ' جنيه') + '.'));
        stepsBox.appendChild(step(m++, 'متوسطك ينزل لـ' + cw(S_ENT, px2(newAvg)) + '.'));
        var stopTail;
        if (lossAtStop > 0.5) stopTail = 'لو قفل تحته تخرج كلك، وخسارتك ' + cw(S_STP, money(lossAtStop) + ' جنيه') + '.';
        else if (lossAtStop < -0.5) stopTail = 'لو قفل تحته تخرج كلك، وانت لسه كسبان ' + cw(S_ENT, money(-lossAtStop) + ' جنيه') + '.';
        else stopTail = 'لو قفل تحته تخرج كلك على التعادل.';
        stepsBox.appendChild(step(m++, 'وقفك ' + cw(S_STP, px2(lv.stop)) + ' — ' + stopTail));
      }
    }

    QI.input.addEventListener('input', stepsDraw);
    SI2.input.addEventListener('input', stepsDraw);
    A.input.addEventListener('input', stepsDraw);
    S.input.addEventListener('input', stepsDraw);
    A.input.value = ''; S.input.value = '';
    stepsDraw();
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
