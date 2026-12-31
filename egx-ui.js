/* ===== market-strip.js ===== */
/* 31 Dec 2026 1:26am (أحمد): شباك ثابت فوق صفحة السوق — سكرول أفقي في الفرص القوية
   (الجاهزة بشروطنا). يتولّد مرة واحدة، الدوسة بترمز السهم نفسه، ويختفي لو مفيش فرص. */
;(function () {
  'use strict';
  function num(x) { var n = Number(x); return isFinite(n) ? String(n >= 1 ? Math.round(n * 100) / 100 : Math.round(n * 1000) / 1000) : ''; }
  function openSym(sym) {
    try {
      sessionStorage.setItem('egx_nav_intent', '1');
      sessionStorage.setItem('egx_view_v1', JSON.stringify({ tab: 'chart', sym: sym, menu: false, mp: null }));
      var u = new URL(location.href); u.searchParams.set('tab', 'chart'); u.searchParams.set('s', sym);
      u.hash = '#/chart';
      history.replaceState(null, '', u.toString());
      location.reload();
    } catch (e) {}
  }
  function css() {
    if (document.getElementById('egx-mstrip-css')) return;
    var c = document.createElement('style'); c.id = 'egx-mstrip-css';
    c.textContent =
      '#egx-mstrip{position:sticky;top:0;z-index:40;display:flex;flex-direction:column;gap:6px;' +
      'padding:8px 10px 6px;direction:rtl;' +
      'background:linear-gradient(180deg,rgba(26,11,52,.98),rgba(26,11,52,.94));border-bottom:1px solid rgba(255,255,255,.10)}' +
      '#egx-mstrip .egxms-h{display:block}' +
      /* 31 Dec 2026 2:14am (أحمد): «فرص القناص» مبروزة ومنورة — أهم عنوان في الصفحة */
      '#egx-mstrip .egxms-t{display:block;font-size:18px;font-weight:900;line-height:1.35;direction:rtl;' +
      'background:linear-gradient(180deg,#FFF7CC 0%,#FFD84A 55%,#E9B949 100%);-webkit-background-clip:text;background-clip:text;' +
      'color:transparent;-webkit-text-fill-color:transparent;filter:drop-shadow(0 0 7px rgba(255,216,74,.55)) drop-shadow(0 0 16px rgba(255,216,74,.28))}' +
      '#egx-mstrip .egxms-b{display:block;font-size:10.5px;line-height:1.6;color:#CFC4DD;opacity:.92;margin-top:2px}' +
      '#egx-mstrip .egxms-row{display:flex;gap:8px;overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:none}' +
      '#egx-mstrip .egxms-row::-webkit-scrollbar{display:none}' +
      '#egx-mstrip .egxm-c{flex:0 0 auto;min-width:132px;border-radius:12px;padding:8px 10px;font-size:11.5px;line-height:1.5;' +
      'cursor:pointer;direction:rtl;text-align:right;border:1px solid rgba(61,220,132,.45);background:rgba(61,220,132,.08)}' +
      '#egx-mstrip .egxm-c b{display:block;font-size:13px;font-weight:900;color:#FFD84A;margin-bottom:2px}' +
      '#egx-mstrip .egxm-c span{display:block;opacity:.92;white-space:nowrap}' +
      '#egx-mstrip .egxm-c .s{color:#FF9B9B}' +
      '#egx-mstrip .egxms-none{display:block;font-size:12px;color:#CFC4DD;opacity:.9;padding:4px 2px}';
    (document.head || document.documentElement).appendChild(c);
  }
  function card(sym, C) {
    var d = document.createElement('div');
    d.className = 'egxm-c'; d.setAttribute('data-symbol', sym);
    var h = '<b>' + sym + '</b>';
    if (C && C.zone && C.zone.length === 2) h += '<span>\u062f\u062e\u0648\u0644 \u2066' + num(C.zone[0]) + ' \u2013 ' + num(C.zone[1]) + '\u2069</span>';
    if (C && C.t1 != null) h += '<span>\u0647\u062f\u0641 \u0661 ' + num(C.t1) + '</span>';
    if (C && C.t2 != null && isFinite(Number(C.t2))) h += '<span>\u0647\u062f\u0641 \u0662 ' + num(C.t2) + '</span>';
    if (C && C.s != null) h += '<span class="s">\u0648\u0642\u0641 ' + num(C.s) + '</span>';
    d.innerHTML = h;
    d.addEventListener('click', function (ev) {
      try { ev.stopPropagation(); ev.preventDefault(); } catch (e) {}
      openSym(d.getAttribute('data-symbol') || sym);
    });
    return d;
  }
  /* 31 Dec 2026 2:20am (أحمد): القايمة من البيلد بس — حقل READY_OPPS في ملف البيانات.
     مفيش localStorage، مفيش حساب جاهزية في المتصفح، مفيش تعريف تاني للجاهز.
     لو الحقل مش موجود: «مفيش فرص» — ممنوع نختار قايمة من دماغنا. */
  function oppRows(S) {
    var r = (S && S.READY_OPPS) || null;
    var rows = (r && r.rows) || [];
    var out = [];
    for (var i = 0; i < rows.length; i++) {
      var x = rows[i] || {};
      if (x.sym) out.push(x);
    }
    return out;
  }
  function build() {
    var scr = document.querySelector('.egxd-scr[data-scr="market"]');
    var old = document.getElementById('egx-mstrip');
    if (!scr) { if (old && old.parentNode) old.parentNode.removeChild(old); window.__egxStripSig = null; return; }
    var S = window.__EGX_SNAPD || null;
    /* البيانات لسه ما نزلتش: استنى التِك الجاي بدل ما نكتب «مفيش فرص» غلط */
    if (!S || !Object.keys(S).length) return;
    var list = oppRows(S);
    var sig = list.map(function (r) { return r.sym; }).join(',') || '-';
    if (old) {
      if (window.__egxStripSig === sig) return;
      if (old.parentNode) old.parentNode.removeChild(old);
    }
    window.__egxStripSig = sig;
    css();
    var st = document.createElement('div'); st.id = 'egx-mstrip';
    var hd = document.createElement('div'); hd.className = 'egxms-h';
    hd.innerHTML = '<span class="egxms-t">\u0641\u0631\u0635 \u0627\u0644\u0642\u0646\u0627\u0635</span>' +
      '<span class="egxms-b">\u0627\u0644\u0642\u0646\u0627\u0635 \u0645\u0628\u0646\u064a \u0639\u0644\u0649: \u0627\u0644\u0633\u0639\u0631 \u062c\u0648\u0651\u0647 \u0645\u0646\u0637\u0642\u0629 \u0627\u0644\u062f\u062e\u0648\u0644 + \u0634\u0645\u0639\u0629 \u062a\u0623\u0643\u064a\u062f \u0628\u0639\u062f \u0627\u0644\u0627\u062e\u062a\u0631\u0627\u0642 + \u0633\u064a\u0648\u0644\u0629 \u0641\u0648\u0642 \u0627\u0644\u0645\u062a\u0648\u0633\u0637</span>';
    st.appendChild(hd);
    if (!list.length) {
      var none = document.createElement('div');
      none.className = 'egxms-none';
      none.textContent = '\u0645\u0641\u064a\u0634 \u0641\u0631\u0635 \u0627\u0644\u0646\u0647\u0627\u0631\u062f\u0629';
      st.appendChild(none);
    } else {
      var row = document.createElement('div'); row.className = 'egxms-row';
      list.forEach(function (r) { row.appendChild(card(r.sym, { zone: r.zone, t1: r.t1, s: r.s })); });
      st.appendChild(row);
    }
    scr.insertBefore(st, scr.firstChild);
  }
  (window.__egxTick=window.__egxTick||[]).push(build);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();

;
/* ===== market-head.js ===== */
/* 31 Dec 2026 2:14am (أحمد): ترتيب صفحة السوق:
   «فرص القناص» (منورة) ← الشباك ← خط فاصل ← «أسهم السوق» ← البحث ← الكروت.
   الملف ده مسؤول عن الخط الفاصل وعنوان «أسهم السوق» بس. مفيش أي حساب بيانات هنا،
   ومفيش أي كتابة إلا لو العنصر مش موجود أو ترتيبه اتغير. */
;(function () {
  'use strict';
  function css() {
    if (document.getElementById('egx-mkhead-css')) return;
    var c = document.createElement('style'); c.id = 'egx-mkhead-css';
    c.textContent =
      '#egx-mk-div{height:1px;margin:12px 2px 0;border:0;direction:rtl;' +
      'background:linear-gradient(90deg,rgba(255,216,74,0) 0%,rgba(255,216,74,.55) 18%,rgba(255,255,255,.30) 50%,rgba(255,216,74,.55) 82%,rgba(255,216,74,0) 100%);' +
      'box-shadow:0 0 10px rgba(255,216,74,.22)}' +
      '#egx-mk-head{display:block;font-size:16px;font-weight:900;line-height:1.4;color:#EAF0FF;' +
      'margin:14px 2px 6px;direction:rtl;letter-spacing:0}' +
      '#egx-mk-head::after{content:"";display:block;height:2px;width:46px;margin-top:6px;border-radius:2px;' +
      'background:linear-gradient(90deg,#FFD84A,rgba(255,216,74,0))}';
    (document.head || document.documentElement).appendChild(c);
  }
  function build() {
    var scr = document.querySelector('.egxd-scr[data-scr="market"]');
    if (!scr) return;
    var strip = document.getElementById('egx-mstrip');
    var div = document.getElementById('egx-mk-div');
    var head = document.getElementById('egx-mk-head');
    var need = false;
    if (!div) { div = document.createElement('div'); div.id = 'egx-mk-div'; need = true; }
    if (!head) { head = document.createElement('h2'); head.id = 'egx-mk-head'; need = true; }
    var ht = 'أسهم السوق';
    if (head.textContent !== ht) head.textContent = ht;
    /* المكان المطلوب: بعد الشباك على طول (أو أول الصفحة لو الشباك مش موجود) */
    /* 31 Dec 2026 3:22am: الفحص كان بيحسب «اللي بعد الشباك» غلط، فكان بيشيل ويعيد
       إضافة الخط والعنوان كل دورة (رعشة). الصح: الخط بعد الشباك، والعنوان بعد الخط. */
    var okOrder = (div.parentNode === scr) && (head.parentNode === scr) &&
      (strip ? (strip.nextSibling === div) : (scr.firstChild === div)) &&
      (div.nextSibling === head);
    if (!okOrder) {
      css();
      if (div.parentNode) div.parentNode.removeChild(div);
      if (head.parentNode) head.parentNode.removeChild(head);
      if (strip && strip.parentNode === scr) {
        if (strip.nextSibling) scr.insertBefore(div, strip.nextSibling); else scr.appendChild(div);
        scr.insertBefore(head, div.nextSibling);
      } else {
        scr.insertBefore(head, scr.firstChild);
        scr.insertBefore(div, head);
      }
    } else if (!document.getElementById('egx-mkhead-css')) {
      css();
    }
  }
  (window.__egxTick=window.__egxTick||[]).push(build);
  if (document.readyState !== 'loading') setTimeout(build, 700);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 700); });
})();

;
/* ===== movers-pro.js ===== */
/* 31 Dec 2026 3:08am (أحمد): بلوك «الأكثر تحركًا» زي ثاندر:
   - ٥ أسهم في كل تاب (رابحة · خاسرة · الأكثر نشاطًا)
   - أيقونة/حروف السهم جنب الاسم + الاسم العربي + السعر + النسبة
   - النسبة من نفس المرجع الرسمي: (closePrice − prevClose) ÷ prevClose
   - الدوسة تفتح صفحة السهم بنفس مسار التطبيق.
   البلوك الأصلي بيتخفي (مش بيتمسح) والبيانات كلها من اللقطة نفسها. */
;(function () {
  'use strict';
  var CSS = 'egx-mvp-css';
  function css() {
    if (document.getElementById(CSS)) return;
    var c = document.createElement('style'); c.id = CSS;
    c.textContent =
      '.egx-mv{display:none!important}' +
      '#egx-mvpro{order:-5;display:block;margin:10px 10px 6px;direction:rtl;' +
      'background:linear-gradient(180deg,rgba(30,16,58,.92),rgba(22,12,44,.92));' +
      'border:1px solid rgba(255,255,255,.10);border-radius:18px;padding:10px 10px 6px}' +
      '#egx-mvpro .hd{font-size:13.5px;font-weight:900;color:#EAF0FF;margin:2px 2px 8px}' +
      '#egx-mvpro .tabs{display:flex;gap:6px;margin:0 0 8px}' +
      '#egx-mvpro .tabs button{flex:1 1 0;font-family:inherit;font-size:12px;font-weight:800;padding:7px 4px;' +
      'border-radius:10px;cursor:pointer;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.14);color:#CFC4DD}' +
      '#egx-mvpro .tabs button.on{color:#1A0B34;background:linear-gradient(180deg,#FFD84A,#E9B949);border-color:#FFD84A}' +
      '#egx-mvpro .row{display:flex;align-items:center;gap:9px;padding:8px 6px;border-top:1px solid rgba(255,255,255,.07);cursor:pointer}' +
      '#egx-mvpro .row:first-of-type{border-top:0}' +
      '#egx-mvpro .bg{flex:0 0 auto;width:32px;height:32px;border-radius:10px;display:flex;align-items:center;justify-content:center;' +
      'font-size:11.5px;font-weight:900;color:#0E0A1E;background:linear-gradient(180deg,#FFD84A,#E9B949)}' +
      '#egx-mvpro .nm{flex:1 1 auto;min-width:0}' +
      '#egx-mvpro .nm b{display:block;font-size:12.5px;font-weight:900;color:#EAF0FF;direction:ltr;text-align:right}' +
      '#egx-mvpro .nm small{display:block;font-size:10.5px;color:#CFC4DD;opacity:.85;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}' +
      '#egx-mvpro .px{flex:0 0 auto;text-align:left;direction:ltr}' +
      '#egx-mvpro .px b{display:block;font-size:12.5px;color:#EAF0FF}' +
      '#egx-mvpro .px span{display:block;font-size:11.5px;font-weight:800}' +
      '#egx-mvpro .up{color:#3DDC84}#egx-mvpro .dn{color:#FF7A7A}';
    (document.head || document.documentElement).appendChild(c);
  }
  function open(sym) {
    try {
      sessionStorage.setItem('egx_nav_intent', '1');
      sessionStorage.setItem('egx_view_v1', JSON.stringify({ tab: 'chart', sym: sym, menu: false, mp: null }));
      var u = new URL(location.href); u.searchParams.set('tab', 'chart'); u.searchParams.set('s', sym);
      history.replaceState(null, '', u.toString());
      location.reload();
    } catch (e) {}
  }
  function num(x) {
    var n = Number(x); if (!isFinite(n)) return '';
    return String(n >= 1 ? Math.round(n * 100) / 100 : Math.round(n * 1000) / 1000);
  }
  function rows(S) {
    var P = (S && S.EGX_SNAPSHOT_PRICES) || {};
    var seen = {}, all = [];
    Object.keys(P).forEach(function (sym) {
      var p = P[sym] || {};
      var pc = Number(p.prevClose), c = Number(p.closePrice);
      if (!(pc > 0) || !(c > 0)) return;
      /* سلسلة الحقوق بتتكتب مرتين: CCAPR2 و CCAP_r2 — بنوحّدهم على الجذر CCAP */
      var base = sym.replace(/_r\d+$/i, '').replace(/R\d+$/i, '').toUpperCase();
      var chg = (c - pc) / pc * 100;
      var vol = Number(p.volume) || 0;
      var row = { sym: sym, base: base, name: p.nameA || '', close: c, chg: chg, vol: vol };
      var prev = seen[base];
      /* سلسلة الحقوق (_r1/_r2) بتظهر كسهم تاني — بنسيب الأعلى حركةً بس */
      if (!prev || Math.abs(chg) > Math.abs(prev.chg)) { seen[base] = row; }
      all.push(row);
    });
    var uniq = Object.keys(seen).map(function (k) { return seen[k]; });
    var up = uniq.slice().sort(function (a, b) { return b.chg - a.chg; }).slice(0, 5);
    var dn = uniq.slice().sort(function (a, b) { return a.chg - b.chg; }).slice(0, 5);
    var act = uniq.slice().sort(function (a, b) { return b.vol - a.vol; }).slice(0, 5);
    return { up: up, dn: dn, act: act };
  }
  var SEL = 'up';
  function render(box, R) {
    var list = R[SEL] || [];
    var sig = SEL + '|' + list.map(function (r) { return r.sym + r.chg.toFixed(2); }).join(',');
    if (box.getAttribute('data-sig') === sig) return;
    box.setAttribute('data-sig', sig);
    var head = box.querySelector('.hd'), tabs = box.querySelector('.tabs'), body = box.querySelector('.body');
    if (!head) { head = document.createElement('div'); head.className = 'hd'; head.textContent = 'الأسهم الأكثر تحركًا'; box.appendChild(head); }
    if (!tabs) {
      tabs = document.createElement('div'); tabs.className = 'tabs';
      [['up', 'رابحة'], ['dn', 'خاسرة'], ['act', 'الأكثر تداولًا']].forEach(function (t) {
        var b = document.createElement('button'); b.type = 'button'; b.setAttribute('data-t', t[0]); b.textContent = t[1];
        b.addEventListener('click', function (e) { e.stopPropagation(); SEL = t[0]; box.setAttribute('data-sig', ''); render(box, R); });
        tabs.appendChild(b);
      });
      box.appendChild(tabs);
    }
    [].slice.call(tabs.children).forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-t') === SEL); });
    if (!body) { body = document.createElement('div'); body.className = 'body'; box.appendChild(body); }
    body.innerHTML = '';
    list.forEach(function (r) {
      var d = document.createElement('div');
      d.className = 'row'; d.setAttribute('data-symbol', r.sym);
      var cls = r.chg >= 0 ? 'up' : 'dn';
      var sign = r.chg >= 0 ? '+' : '';
      d.innerHTML = '<span class="bg">' + r.sym.replace(/_r\d+$/i, '').slice(0, 2) + '</span>' +
        '<span class="nm"><b>' + r.sym + '</b><small>' + (r.name || '') + '</small></span>' +
        '<span class="px"><b>' + num(r.close) + '</b><span class="' + cls + '">' + sign + r.chg.toFixed(2) + '%</span></span>';
      d.addEventListener('click', function (e) { e.stopPropagation(); open(r.sym); });
      body.appendChild(d);
    });
  }
  function build() {
    var S = window.__EGX_SNAPD;
    var mv = document.querySelector('.egx-mv');
    if (!S || !S.EGX_SNAPSHOT_PRICES || !mv) return;
    css();
    var box = document.getElementById('egx-mvpro');
    if (!box) {
      box = document.createElement('div'); box.id = 'egx-mvpro';
      if (mv.parentNode) mv.parentNode.insertBefore(box, mv);
    } else if (!box.parentNode && mv.parentNode) {
      mv.parentNode.insertBefore(box, mv);
    }
    render(box, rows(S));
  }
  (window.__egxTick=window.__egxTick||[]).push(build);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();

;
/* ===== winners-podium.js ===== */
/* 31 Dec 2026 3:13am (أحمد): «مدرج الأبطال» بدل بلوك «نشاط الأسهم المعروضة في التطبيق».
   أعلى ٣ أسهم من قايمة القناص حققوا هدفهم في الجلسة، مرتّبين بفرق النسبة:
   الأول في النص وأعلى، التاني يمين، التالت شمال. كأس + رقم المركز + الاسم + النسبة.
   مفيش فايز → «مفيش فايز النهاردة».
   البيانات من اللقطة نفسها: هدف الكارت (CARDS[sym].t1) وأعلى سعر في الجلسة (high). */
;(function () {
  'use strict';
  var CSS = 'egx-podium-css';
  function css() {
    if (document.getElementById(CSS)) return;
    var c = document.createElement('style'); c.id = CSS;
    c.textContent =
      '#egx-podium{order:-6;display:block;margin:12px 10px 6px;direction:rtl}' +
      '#egx-podium .ttl{font-size:13.5px;font-weight:900;color:#FFD84A;margin:2px 2px 10px;' +
      'filter:drop-shadow(0 0 6px rgba(255,216,74,.45))}' +
      '#egx-podium .stage{display:flex;align-items:flex-end;justify-content:center;gap:8px}' +
      '#egx-podium .p{flex:1 1 0;border-radius:14px 14px 6px 6px;padding:8px 6px;text-align:center;' +
      'background:linear-gradient(180deg,rgba(255,216,74,.16),rgba(255,255,255,.04));' +
      'border:1px solid rgba(255,216,74,.35);cursor:pointer}' +
      '#egx-podium .p.first{background:linear-gradient(180deg,rgba(255,216,74,.34),rgba(255,255,255,.06));' +
      'border-color:rgba(255,216,74,.75);padding-bottom:14px;box-shadow:0 0 14px rgba(255,216,74,.22)}' +
      '#egx-podium .p .cup{font-size:16px;line-height:1}' +
      '#egx-podium .p .rk{font-size:10.5px;font-weight:900;color:#1A0B34;background:#FFD84A;border-radius:999px;' +
      'padding:1px 7px;display:inline-block;margin:3px 0}' +
      '#egx-podium .p b{display:block;font-size:12.5px;color:#EAF0FF;direction:ltr}' +
      '#egx-podium .p small{display:block;font-size:10px;line-height:1.35;color:#CFC4DD;opacity:.9;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}' +
      '#egx-podium .p .ch{display:block;font-size:11.5px;font-weight:900}' +
      '#egx-podium .p .ch.up{color:#3DDC84}#egx-podium .p .ch.dn{color:#FF7A7A}' +
      '#egx-podium .none{font-size:12.5px;color:#CFC4DD;padding:10px 4px;text-align:center}';
    (document.head || document.documentElement).appendChild(c);
  }
  function open(sym) {
    try {
      sessionStorage.setItem('egx_nav_intent', '1');
      sessionStorage.setItem('egx_view_v1', JSON.stringify({ tab: 'chart', sym: sym, menu: false, mp: null }));
      var u = new URL(location.href); u.searchParams.set('tab', 'chart'); u.searchParams.set('s', sym);
      history.replaceState(null, '', u.toString());
      location.reload();
    } catch (e) {}
  }
  function winners(S) {
    var P = (S && S.EGX_SNAPSHOT_PRICES) || {}, C = (S && S.CARDS) || {};
    var st = (S && S.STATES && S.STATES.s) || {};
    var ten = ((S && S.SNIPER_TEN) || {}).rows || [];
    var set = {};
    ten.forEach(function (r) { if (r && r.sym) set[r.sym] = 1; });
    Object.keys(st).forEach(function (k) { set[k] = 1; });
    var out = [];
    Object.keys(set).forEach(function (sym) {
      var c = C[sym] || {}, p = P[sym] || {};
      var t1 = Number(c.t1), hi = Number(p.high), cl = Number(p.closePrice), pc = Number(p.prevClose);
      if (!(t1 > 0) || !(hi > 0) || hi < t1) return;
      var chg = (pc > 0 && cl > 0) ? (cl - pc) / pc * 100 : 0;
      out.push({ sym: sym, chg: chg, t1: t1, high: hi, name: p.nameA || '' });
    });
    out.sort(function (a, b) { return b.chg - a.chg; });
    return out.slice(0, 3);
  }
  function render(box, list) {
    var sig = list.map(function (r) { return r.sym + r.chg.toFixed(2); }).join(',') || 'none';
    if (box.getAttribute('data-sig') === sig) return;
    box.setAttribute('data-sig', sig);
    box.innerHTML = '';
    var t = document.createElement('div'); t.className = 'ttl'; t.textContent = 'مدرج أبطال القناص';
    box.appendChild(t);
    if (!list.length) {
      var n = document.createElement('div'); n.className = 'none'; n.textContent = 'مفيش فايز النهاردة';
      box.appendChild(n); return;
    }
    var stage = document.createElement('div'); stage.className = 'stage';
    /* الترتيب البصري: التاني يمين، الأول في النص، التالت شمال */
    var order = [1, 0, 2];
    order.forEach(function (idx) {
      var r = list[idx];
      if (!r) { var sp = document.createElement('div'); sp.style.flex = '1 1 0'; stage.appendChild(sp); return; }
      var d = document.createElement('div');
      d.className = 'p' + (idx === 0 ? ' first' : '');
      d.setAttribute('data-symbol', r.sym);
      var cls = r.chg >= 0 ? 'up' : 'dn';
      d.innerHTML = '<div class="cup">🏆</div><div class="rk">' + (idx + 1) + '</div>' +
        '<b>' + r.sym + '</b><small>' + (r.name || '') + '</small>' +
        '<span class="ch ' + cls + '">' + (r.chg >= 0 ? '+' : '') + r.chg.toFixed(2) + '%</span>';
      d.addEventListener('click', function (e) { e.stopPropagation(); open(r.sym); });
      stage.appendChild(d);
    });
    box.appendChild(stage);
  }
  function build() {
    var S = window.__EGX_SNAPD;
    if (!S || !S.EGX_SNAPSHOT_PRICES) return;
    var prevs = [].slice.call(document.querySelectorAll('.egx-prev'));
    var act = prevs.filter(function (e) { return (e.textContent || '').indexOf('نشاط الأسهم') >= 0; })[0];
    if (!act) return;
    css();
    /* بلوك النشاط بيتخفي (مش بيتمسح) والمدرج بياخد مكانه */
    if (act.style.display !== 'none') act.style.display = 'none';
    var box = document.getElementById('egx-podium');
    if (!box) {
      box = document.createElement('div'); box.id = 'egx-podium';
      act.parentNode.insertBefore(box, act);
    } else if (!box.parentNode) {
      act.parentNode.insertBefore(box, act);
    }
    render(box, winners(S));
  }
  (window.__egxTick=window.__egxTick||[]).push(build);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();

;
/* ===== home-trim.js ===== */
/* 31 Dec 2026 2:25am (أحمد): تخفيف الرئيسية — ٣ حاجات اتشالوا من الشاشة والداتا بتاعتهم
   محفوظة زي ما هي (مفيش أي حذف):
   ١) عنوان «القناص» الكبير + سهم الرجوع اللي جنبه (العنوان مكرر مع «فرص القناص» فوقه).
   ٢) خانة البحث «ابحث عن سهم أو اسم شركة» وزرار «عرض» (البحث مكانه صفحة السوق).
   ٣) سطر «أسهم استثمارية · ٩ أسهم · أفق شموع» (#egxInvBar).
   كل ده إخفاء في الواجهة بس، ومحدش بيلمس البيانات. */
;(function () {
  'use strict';
  function css() {
    if (document.getElementById('egx-trim-css')) return;
    var c = document.createElement('style'); c.id = 'egx-trim-css';
    c.textContent =
      '.egx-search.egx-hsearch{display:none!important}' +
      '#egxInvBar{display:none!important}' +
      /* 31 Dec 2026 3:19am (أحمد): مدخل القناص لازم يبان في الرئيسية — الصف اللي فيه
         «القناص / الطياري» كان مخفي من التطبيق نفسه. بنظهره ونحطه تحت المدرج/الأكثر تحركًا. */
      '.egx-home-row{display:flex!important;order:-4!important;gap:8px;margin:10px 10px 4px;direction:rtl}' +
      '.egx-home-row button{flex:1 1 0;font-family:inherit;font-size:13px;font-weight:900;padding:11px 8px;' +
      'border-radius:14px;cursor:pointer;color:#1A0B34;background:linear-gradient(180deg,#FFD84A,#E9B949);' +
      'border:1px solid #FFD84A;box-shadow:0 0 12px rgba(255,216,74,.35)}' +
      '#egxdTitle{display:none!important}' +          /* العنوان الكبير — سهم الرجوع بس */
      '#egxdBack{width:30px!important;height:30px!important;padding:0!important;font-size:15px!important}';
    (document.head || document.documentElement).appendChild(c);
  }
  function hideReviewButtons() {
    /* زرار «عرض» اللي جنب خانة البحث */
    var bs = document.querySelectorAll('.egx-app button, .egx-app form button');
    for (var i = 0; i < bs.length; i++) {
      var b = bs[i];
      var t = (b.textContent || '').replace(/\s+/g, ' ').trim();
      if (t === 'عرض' && b.style.display !== 'none') b.style.display = 'none';
      /* 31 Dec 2026 3:17am (أحمد): كارت «سهم · تحليل فوري» بيتشال من الرئيسية (موجود في السوق) */
      if (t.indexOf('تحليل فوري') >= 0 && b.style.display !== 'none') b.style.display = 'none';
    }
  }
  function build() { css(); hideReviewButtons(); }
  (window.__egxTick=window.__egxTick||[]).push(build);
  if (document.readyState !== 'loading') setTimeout(build, 800);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 800); });
})();

;
/* ===== home-order.js ===== */
/* 31 Dec 2026 2:34am (أحمد): ترتيب الرئيسية — بالـCSS `order` مش بنقل عناصر.
   السبب: الرئيسية بتترسم بـReact، وأي نقل في الـDOM بيترجع في الرسمة اللي بعدها.
   الـ`order` بيفضل مظبوط لأنه مش جزء من رسم React.
   الترتيب: اللوجو + الاسم + السطر الصغير + عدد المشتركين ← أكثر الأسهم ← السيولة ←
   (باقي الرئيسية زي ما هو) ← نشاط الأسهم تحت خالص.
   كل كتابة محروسة: مفيش أي تغيير لو القيمة أصلاً صح. */
;(function () {
  'use strict';
  var CSS_ID = 'egx-ord-css';
  function css() {
    if (document.getElementById(CSS_ID)) return;
    var c = document.createElement('style'); c.id = CSS_ID;
    c.textContent = '.egx-home{display:flex;flex-direction:column}';
    (document.head || document.documentElement).appendChild(c);
  }
  function put(el, n) {
    if (!el) return;
    var v = String(n);
    if (el.style.order !== v) el.style.order = v;
  }
  function build() {
    var box = document.querySelector('.egx-home');
    if (!box) return;
    var kids = [].slice.call(box.children);
    if (kids.length < 6) return;
    css();
    var txt = function (e) { return (e.textContent || '').replace(/\s+/g, ' '); };
    put(box.querySelector('.egx-home-logo'), -10);
    put(box.querySelector('.egx-home-t'), -9);
    put(box.querySelector('.egx-home-s'), -8);
    put(box.querySelector('.egx-subs-pill'), -7);
    put(box.querySelector('.egx-mv'), -6);
    var prevs = kids.filter(function (k) { return k.classList && k.classList.contains('egx-prev'); });
    var liq = prevs.filter(function (k) { return txt(k).indexOf('السيولة') >= 0; })[0];
    var act = prevs.filter(function (k) { return txt(k).indexOf('نشاط الأسهم') >= 0; })[0];
    put(liq, -3);
    put(act, 100);
  }
  (window.__egxTick=window.__egxTick||[]).push(build);
  if (document.readyState !== 'loading') setTimeout(build, 600);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 600); });
})();

;
/* ===== stock-targets.js ===== */
/* stock-targets.js — 4.7.362
   إضافة بس: بلوك «الأهداف» على شاشة السهم.
   كل رقم هنا مقروء من نفس المصادر اللي التطبيق بيقرأ منها:
   SNAPD.CARDS[sym] (t1,t2,t3,s,rr,e) و SNAPD.HORIZONS[sym] (spec/swing/inv: t,s).
   مفيش أي حساب مستويات جديد على الشاشة. مفيش لمس لأي شاشة أو دالة موجودة. */
(function () {
  if (window.__egxStockTargets) return;
  window.__egxStockTargets = 1;

  var SEL = 'spec';   /* 31 Dec 2026 4:05am: الأفق المختار — مصدر واحد للأرقام */
  var HZ = [
    { k: 'spec', n: '\u0645\u0636\u0627\u0631\u0628\u0629' },
    { k: 'swing', n: '\u0645\u062a\u0648\u0633\u0637 \u0627\u0644\u0623\u062c\u0644' },
    { k: 'inv', n: '\u0627\u0633\u062a\u062b\u0645\u0627\u0631' }
  ];

  function iso(x) { return '\u2066' + x + '\u2069'; }
  function num(x) {
    /* 4.7.390: القيمة الفاضية أو الصفر مش رقم — null كان بيتحول لـ 0 ويتطبع كهدف.
       مفيش هدف ولا وقف بيتطبع غير لما يكون رقم أكبر من صفر. */
    if (x === null || x === undefined || x === '') return null;
    var n = Number(x);
    if (!isFinite(n) || n <= 0) return null;
    return String(n >= 1 ? (Math.round(n * 100) / 100) : (Math.round(n * 1000) / 1000));
  }
  function snap() { return window.__EGX_SNAPD || window.SNAPD || null; }
  function curSym() {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || 'null');
      if (v && v.tab === 'chart' && v.sym) return String(v.sym);
    } catch (e) {}
    return null;
  }

  function css() {
    if (document.getElementById('egx-tgt-css')) return;
    var st = document.createElement('style');
    st.id = 'egx-tgt-css';
    st.textContent =
      '#egx-targets{margin:8px 0 0;padding:8px 10px;border:1px solid rgba(255,255,255,.10);border-radius:11px;' +
      'background:rgba(255,255,255,.035);font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif}' +
      '#egx-targets .st-h{display:flex;align-items:center;justify-content:space-between;font-size:11.5px;font-weight:800;color:#CFC4DD;margin-bottom:6px}' +
      '#egx-targets .st-h em{font-style:normal;font-weight:700;opacity:.7;font-size:10.5px}' +
      '#egx-targets .st-r{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 6px}' +
      '#egx-targets .st-r:last-child{margin-bottom:0}' +
      '#egx-targets .st-c{display:inline-flex;align-items:baseline;gap:5px;background:rgba(255,255,255,.05);' +
      'border:1px solid rgba(255,255,255,.10);border-radius:9px;padding:4px 9px;font-size:12px;color:#DCE3EE;line-height:1.5}' +
      '#egx-targets .st-c b{font-weight:800;font-variant-numeric:tabular-nums;color:#FFD84A}' +
      '#egx-targets .st-c.stop b{color:#FF7B7B}' +
      '#egx-targets .st-c em{font-style:normal;font-size:10.5px;opacity:.8}' +
      '#egx-targets .st-lbl{font-size:11px;font-weight:800;color:#9FB0C6;align-self:center;min-width:52px}' +
      '#egx-targets .st-sep{height:1px;background:rgba(255,255,255,.08);margin:7px 0}' +
      '#egx-targets .st-none{font-size:11.5px;color:#CFC4DD;opacity:.85}' +
      '#egx-targets .st-tabs{display:flex;gap:6px;margin:2px 0 7px}' +
      '#egx-targets .st-tab{flex:1;appearance:none;-webkit-appearance:none;font-family:inherit;font-size:11.5px;font-weight:800;' +
      'color:#CFC4DD;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);border-radius:9px;padding:6px 4px;cursor:pointer}' +
      '#egx-targets .st-tab.on{color:#12121A;background:#FFD84A;border-color:#FFD84A}' +
      /* 31 Dec 2026 4:06am: صف «مدة الصفقة» القديم كان تابات ميتة تحت التابات الشغالة — مخفي،
         والتابات الحقيقية بقت جوه بلوك «الأهداف». */
      '.egx-pane .egx-hz{display:none !important}' +
      '.egx-explain-btn,#egx-explain,.egx-explain-sheet{display:none !important}';
    document.head.appendChild(st);
  }

  function cardRow(c, H) {
    /* 31 Dec 2026 1:50am (أحمد): مكان واحد للأرقام — نطاق الدخول + هدف ١ (أفق المضاربة)
       + الوقف + عائد/مخاطرة محسوب من سقف النطاق (أسوأ دخول)، مش من الإغلاق. */
    var out = [];
    var lo = c && c.zone && c.zone.length === 2 ? Number(c.zone[0]) : null;
    var hi = c && c.zone && c.zone.length === 2 ? Number(c.zone[1]) : null;
    if (lo != null && hi != null && isFinite(lo) && isFinite(hi)) {
      out.push('<span class="st-c"><em>\u0646\u0637\u0627\u0642 \u0627\u0644\u062f\u062e\u0648\u0644</em><b>\u2066' + iso(lo) + ' \u2013 ' + iso(hi) + '\u2069</b></span>');
    }
    var sp = (H && H.spec) || null;
    var t1 = num(sp && sp.t != null ? sp.t : c.t1);
    var st = num(sp && sp.s != null ? sp.s : c.s);
    /* 31 Dec 2026 3:35am (أحمد): هدف ١ جوّه نطاق الدخول أو عند سقفه = خطة مستحيلة.
       ممنوع نطبع أرقام متناقضة — بنكتب «مش صفقة» بدل الخطة. */
    var impossible = (sp && sp.ok === false) ||
      (hi != null && isFinite(hi) && t1 && isFinite(Number(t1)) && Number(t1) <= hi);
    if (impossible) {
      out.push('<span class="st-c"><em>\u0627\u0644\u062e\u0637\u0629</em><b>\u0645\u0634 \u0635\u0641\u0642\u0629</b></span>');
      return out.join('');
    }
    if (t1) out.push('<span class="st-c"><em>\u0647\u062f\u0641 1</em><b>' + iso(t1) + '</b></span>');
    if (st) out.push('<span class="st-c stop"><em>\u0627\u0644\u0648\u0642\u0641</em><b>' + iso(st) + '</b></span>');
    var rr = rrFrom(hi != null ? hi : num(c.e), num(st), num(t1));
    if (rr) out.push(rrCell(rr));
    return out.length ? out.join('') : '';
  }

  /* 31 Dec 2026 2:00am (أحمد): أي صفقة عائدها/مخاطرتها أقل من ١ تتكتب «مش صفقة» بدل رقم صغير */
  function rrCell(rr) {
    var v = Number(rr);
    if (isFinite(v) && v < 1) {
      return '<span class="st-c"><em>\u0639\u0627\u0626\u062f/\u0645\u062e\u0627\u0637\u0631\u0629</em><b>\u0645\u0634 \u0635\u0641\u0642\u0629</b></span>';
    }
    return '<span class="st-c"><em>\u0639\u0627\u0626\u062f/\u0645\u062e\u0627\u0637\u0631\u0629</em><b>' + iso(rr) + '</b></span>';
  }

  /* عائد/مخاطرة من أسوأ نقطة دخول (سقف النطاق) — رقم متحفظ مش متفائل */
  function rrFrom(entryTop, stop, target) {
    if (!(entryTop > 0) || !(stop > 0) || !(target > 0)) return '';
    if (!(entryTop > stop) || !(target > entryTop)) return '';
    return String(Math.round(((target - entryTop) / (entryTop - stop)) * 100) / 100);
  }

  function hzRows(H, c) {
    var rows = [];
    var hi = c && c.zone && c.zone.length === 2 ? Number(c.zone[1]) : null;
    for (var i = 0; i < HZ.length; i++) {
      var h = H && H[HZ[i].k];
      if (!h || h.ok === false) continue;
      var t = num(h.t), s = num(h.s);
      if (!t && !s) continue;
      var cells = [];
      if (t) cells.push('<span class="st-c"><em>\u0647\u062f\u0641</em><b>' + iso(t) + '</b></span>');
      if (s) cells.push('<span class="st-c stop"><em>\u0648\u0642\u0641</em><b>' + iso(s) + '</b></span>');
      var rr = rrFrom(hi != null ? hi : num(c && c.e), num(s), num(t));
      if (rr) cells.push(rrCell(rr));
      rows.push('<div class="st-r"><span class="st-lbl">' + HZ[i].n + '</span>' + cells.join('') + '</div>');
    }
    return rows.join('');
  }


  /* 31 Dec 2026 4:05am (أحمد): التابات التلاتة تشتغل — كل تاب بيبدّل أرقام الأفق بتاعه
     من نفس المصدر (HORIZONS). بلوك واحد، صف واحد، تبديل من غير أي إعادة تحميل. */
  function zoneCell(c) {
    var lo = c && c.zone && c.zone.length === 2 ? Number(c.zone[0]) : null;
    var hi = c && c.zone && c.zone.length === 2 ? Number(c.zone[1]) : null;
    if (lo == null || hi == null || !isFinite(lo) || !isFinite(hi)) return '';
    return '<span class="st-c"><em>\u0646\u0637\u0627\u0642 \u0627\u0644\u062f\u062e\u0648\u0644</em><b>\u2066' + iso(lo) + ' \u2013 ' + iso(hi) + '\u2069</b></span>';
  }
  /* 31 Dec 2026 4:13am (أحمد): الكارت النهائي — خمس قيم بس، ومفيش أي أفق (مضاربة/متوسط/استثمار)
     على صفحة السهم خالص. عائد/مخاطرة من الدخول الفعلي مش من سقف النطاق. */
  function cell(lbl, val, cls) {
    return '<span class="st-c' + (cls ? ' ' + cls : '') + '"><em>' + lbl + '</em><b>' + iso(val) + '</b></span>';
  }
  function fiveRow(c) {
    if (!c) return '';
    var cells = [];
    var e = num(c.e), t1 = num(c.t1), t2 = num(c.t2), st = num(c.s);
    var lo = c.zone && c.zone.length === 2 ? Number(c.zone[0]) : null;
    var hi = c.zone && c.zone.length === 2 ? Number(c.zone[1]) : null;
    if (e) cells.push(cell('\u062f\u062e\u0648\u0644', e));
    if (lo != null && hi != null && isFinite(lo) && isFinite(hi)) {
      cells.push('<span class="st-c"><em>\u0645\u0646\u0637\u0642\u0629 \u0627\u0644\u062f\u062e\u0648\u0644</em><b>\u2066' + iso(lo) + ' \u2013 ' + iso(hi) + '\u2069</b></span>');
    }
    if (t1) cells.push(cell('\u0647\u062f\u0641 \u0623\u0648\u0644', t1));
    if (t2) cells.push(cell('\u0647\u062f\u0641 \u062b\u0627\u0646\u064a', t2));
    if (st) cells.push(cell('\u0648\u0642\u0641 \u062e\u0633\u0627\u0631\u0629', st, 'stop'));
    var rr = rrFrom(Number(e), Number(st), Number(t1));
    if (rr) cells.push(rrCell(rr));
    return cells.length ? '<div class="st-r">' + cells.join('') + '</div>' : '';
  }
  function tabsHtml() {
    var h = '<div class="st-tabs">';
    for (var i = 0; i < HZ.length; i++) {
      h += '<button type="button" class="st-tab' + (SEL === HZ[i].k ? ' on' : '') + '" data-hz="' + HZ[i].k + '">' + HZ[i].n + '</button>';
    }
    return h + '</div>';
  }
  function hzRow(H, c, key) {
    var cells = [];
    var z = zoneCell(c); if (z) cells.push(z);
    var h = H && H[key];
    var t = num(h && h.t), st = num(h && h.s);
    if (h && h.ok === false) t = st = null;
    var hi = c && c.zone && c.zone.length === 2 ? Number(c.zone[1]) : null;
    if (t && hi != null && isFinite(hi) && Number(t) <= hi) { t = null; st = null; }
    if (t) cells.push('<span class="st-c"><em>\u0647\u062f\u0641</em><b>' + iso(t) + '</b></span>');
    if (st) cells.push('<span class="st-c stop"><em>\u0648\u0642\u0641</em><b>' + iso(st) + '</b></span>');
    var rr = rrFrom(hi != null ? hi : num(c && c.e), st, t);
    if (rr) cells.push(rrCell(rr));
    if (!t && !st) cells.push('<span class="st-c"><em>\u0639\u0627\u0626\u062f/\u0645\u062e\u0627\u0637\u0631\u0629</em><b>\u0645\u0634 \u0635\u0641\u0642\u0629</b></span>');
    return '<div class="st-r">' + cells.join('') + '</div>';
  }
  function blockHtml(sym, S) {
    var C = (S.CARDS || {})[sym] || null;
    var H = (S.HORIZONS || {})[sym] || null;
    var body = tabsHtml() + hzRow(H, C, SEL);
    return '<div class="st-h"><span>\u0627\u0644\u0623\u0647\u062f\u0627\u0641</span><em>' + sym + '</em></div>' + body;
  }
  function repaint() {
    try {
      var el = document.getElementById('egx-targets');
      var sym = curSym(), S = snap();
      if (!el || !sym || !S) return;
      var html = blockHtml(sym, S);
      if (el.innerHTML !== html) el.innerHTML = html;
    } catch (e) {}
  }
  try {
    document.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('#egx-targets .st-tab') : null;
      if (!b) return;
      var k = b.getAttribute('data-hz');
      if (!k || k === SEL) return;
      SEL = k;
      repaint();
    }, true);
  } catch (e) {}
  function render() {
    try {
      var line = document.querySelector('.egx-entryline');
      var old = document.getElementById('egx-targets');
      /* الكارت نفسه التطبيق بيعيد كتابة محتواه كل تحديث، فبنحط البلوك كأخ
         للكارت جوه .egx-pane — مكان ثابت مش بيتمسح. */
      var card = line ? ((line.closest && line.closest('.egx-cplan')) || line.parentNode) : null;
      /* 31 Dec 2026 1:55am (أحمد): كارت «السعر والدخول» القديم يتشال بالكامل — مكانه الأهداف. */
      /* 31 Dec 2026 4:34am (أحمد): مفيش إظهار/إخفاء خالص — كارت «السعر والدخول» جزء ثابت من الصفحة. */
      var host = (card && card.parentNode) ? card.parentNode : document.querySelector('.egx-pane');
      if (!host) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      var sym = curSym();
      var S = snap();
      if (!sym || !S) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      var C = (S.CARDS || {})[sym] || null;
      var H = (S.HORIZONS || {})[sym] || null;
      /* 31 Dec 2026 4:37am (أحمد): كارت «السعر والدخول» كان فاضي (هيدر بس). بنكتب محتواه مرة واحدة
         من نفس مصادر بلوك الأهداف: سعر اللقطة + منطقة الدخول + الدخول. */
      try {
        var ln = document.querySelector('.egx-entryline');
        if (ln && !(ln.textContent || '').trim() && C) {
          var pz = (S.EGX_SNAPSHOT_PRICES || {})[sym + '.CA'] || (S.EGX_SNAPSHOT_PRICES || {})[sym] || null;
          var pp = pz != null ? Number(pz.p != null ? pz.p : pz) : null;
          var bits = [];
          if (isFinite(pp) && pp > 0) bits.push('\u0627\u0644\u0633\u0639\u0631 ' + iso(pp));
          if (C.zone && C.zone.length === 2) bits.push('\u0645\u0646\u0637\u0642\u0629 \u0627\u0644\u062f\u062e\u0648\u0644 ' + iso(C.zone[0]) + ' \u2013 ' + iso(C.zone[1]));
          var ee = num(C.e);
          if (ee) bits.push('\u062f\u062e\u0648\u0644 ' + iso(ee));
          if (bits.length) ln.textContent = bits.join(' \u00b7 ');
        }
      } catch (e) {}
      var cHtml = fiveRow(C);
      var hHtml = '';
      if (!cHtml && !hHtml) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }

      var html = '<div class="st-h"><span>\u0627\u0644\u0623\u0647\u062f\u0627\u0641</span><em>' + sym + '</em></div>';
      if (cHtml) html += '<div class="st-r">' + cHtml + '</div>';
      if (cHtml && hHtml) html += '<div class="st-sep"></div>';
      html += hHtml;

      var el = old;
      if (!el) {
        el = document.createElement('div');
        el.id = 'egx-targets';
        el.setAttribute('dir', 'rtl');
        /* 31 Dec 2026 5:14am: مفيش كارت سعر/دخول خلاص، فبلوك الأهداف كان بيروح آخر الصفحة
           (top 1491 وهو تحت الشاشة) — مكانه فوق، جوّه أول الصفحة تحت هيدر السهم. */
        if (card && card.nextSibling) host.insertBefore(el, card.nextSibling);
        else host.insertBefore(el, host.firstChild);
      } else if (el.parentNode !== host) {
        /* 30 Dec 2026 11:37pm: شرط previousSibling كان بيخلي السكربت ده وentry-line-fix
           يقلبوا على بعض كل ٩٠٠ مللي (رعشة صفحة السهم). الترتيب النهائي ثابت:
           الكارت → #egx-entry1 → #egx-targets. */
        host.insertBefore(el, card.nextSibling);
      }
      if (el.innerHTML !== html) el.innerHTML = html;
      css();
    } catch (e) {}
  }

  /* 31 Dec 2026 5:08am (أحمد): البلوك يترسم عند وصول البيانات — مش في نافذة زمنية. */
  window.__egxStockTargetsRender = render;
  /* 31 Dec 2026 5:12am: البلوك مايظهرش غير لما (sym + بيانات) يكونوا موجودين. بنعيد المحاولة
     عند أي تنقل/ضغط وبعد التحميل بثواني — محاولات محدودة، والكتابة نفسها محروسة بالقيمة. */
  try{
    document.addEventListener('click', function(){ setTimeout(render, 350); }, true);
    window.addEventListener('popstate', function(){ setTimeout(render, 350); });
    [1500, 3000, 5000, 8000].forEach(function(ms){ setTimeout(render, ms); });
  }catch(e){}

  var t = null;
  function soon() { if (t) return; t = setTimeout(function () { t = null; render(); }, 0); }
  try {
    var mo = new MutationObserver(soon);
    mo.observe(document.body, { childList: true, subtree: true });
  } catch (e) {}
  (window.__egxTick=window.__egxTick||[]).push(render);
  if (document.readyState !== 'loading') setTimeout(render, 300);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(render, 300); });
})();

;
/* ===== nav-restore.js ===== */
/* 31 Dec 2026 2:40am (أحمد): الريفريش جوه جلسة يفضل على نفس الصفحة:
   - الفتح الجديد (تاب جديد / بعد قفل التاب) = الرئيسية.
   - الريفريش وانت في السوق = السوق، وانت في صفحة سهم = نفس السهم.
   بنسجّل الشاشة المفتوحة من الطبقة (egxd) في sessionStorage، وبنعيد فتحها بعد التحميل
   بنفس زرار الشريط بتاعها (مش بتحويل ولا reload زيادة).
   ممنوع أي reload تلقائي وسط الجلسة. */
;(function () {
  'use strict';
  var K = 'egxd_scr_v1';
  var BAR = { market: 'market', inv: 'wallet' };
  function set(v) { try { sessionStorage.setItem(K, v); } catch (e) {} }
  function clear() { try { sessionStorage.removeItem(K); } catch (e) {} }
  document.addEventListener('click', function (e) {
    var b = e.target && e.target.closest ? e.target.closest('[data-bar],[data-go]') : null;
    if (!b) return;
    var k = b.getAttribute('data-bar') || b.getAttribute('data-go');
    if (k === 'back' || k === 'home') { clear(); return; }
    if (k === 'wallet') { set('inv'); return; }
    if (k === 'market' || k === 'spec') { set('market'); return; }
    if (k === 'inv') { set('inv'); return; }
  }, true);
  function boot() {
    var v = null; try { v = sessionStorage.getItem(K); } catch (e) {}
    /* تنظيف: لو إحنا على الرئيسية مفيش داعي لسهم في الرابط */
    try {
      var view = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      if (!v && view.tab === 'home' && !view.sym) {
        var u = new URL(location.href);
        if (u.searchParams.get('s')) { u.searchParams.delete('s'); history.replaceState(null, '', u.toString()); }
      }
    } catch (e) {}
    if (!v) return;
    /* 31 Dec 2026 3:10am (أحمد): لو المستخدم دوس على سهم وفتح صفحة السهم، ممنوع نعيد فتح
       طبقة السوق/المحفظة فوقها — ده كان بيخلي الدوسة تحس إنها مش بتدخل السهم. */
    try {
      var vw = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      if (vw.tab === 'chart' && vw.sym) { clear(); return; }
    } catch (e) {}
    var bar = BAR[v] || v;
    var b = document.querySelector('[data-bar="' + bar + '"]');
    if (b) { try { b.click(); } catch (e) {} }
  }
  if (document.readyState !== 'loading') setTimeout(boot, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(boot, 900); });
})();

;(function(){
  /* 31 Dec 2026 3:46am (أحمد): «مدة الصفقة» (تابات الآفاق) بتتشال من صفحة السهم نهائياً —
     بلوك الأرقام الوحيد هو «الأهداف». بنشيل العنصر نفسه، مش بنخفيه. */
  function dropHorizon(){
    /* 31 Dec 2026 4:01am: كان بيشيل كل .egx-cplan — وده كان بيمسح كارت السعر/الدخول
       اللي بلوك «الأهداف» متبنى عليه، فالبلوك كان يختفي خالص. بنشيل لوحة الآفاق بس. */
    /* 31 Dec 2026 4:09am (أحمد): «امسح اشرح لي الصفقة دي خالص مش عايزها» — الزرار والورقة بتوعه
       بيتشالوا من الصفحة، ولو التطبيق رجّعهم يتشالوا تاني في نفس الجولة. */
    var els=document.querySelectorAll('#egx-chartplan, .egx-pane .egx-hz, .egx-explain-btn, #egx-explain, .egx-explain-sheet');
    for(var i=0;i<els.length;i++){ if(els[i].parentNode) els[i].parentNode.removeChild(els[i]); }
  }
  function run(){ dropHorizon(); var t=window.__egxTick||[]; for(var i=0;i<t.length;i++){ try{ t[i](); }catch(e){} } }
  function boot(){ setTimeout(run,700); setTimeout(run,2200); setTimeout(run,5500); }
  if(document.readyState!=='loading') boot(); else document.addEventListener('DOMContentLoaded', boot);
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState==='visible') run(); });
})();

;(function(){
  /* 31 Dec 2026 4:17am (أحمد): لو التطبيق اتفتح على صفحة سهم من رابط مباشر، الصفحة كانت
     ما بتكمّلش تركيب وبيفضل محتوى الرئيسية في الـpane. بنكمّل التركيب بنفس مسار الضغط
     على كارت السهم — من غير أي تايمر مستمر: تلات محاولات بس في أول ٥ ثواني. */
  var done = false;
  function mounted() {
    var pane = document.querySelector('.egx-pane');
    if (!pane) return false;
    var t = pane.innerText || '';
    return t.indexOf('منطقة الدخول') >= 0 || t.indexOf('الأهداف') >= 0;
  }
  function nudge() {
    if (done) return;
    var v = null;
    try { v = JSON.parse(sessionStorage.getItem('egx_view_v1') || 'null'); } catch (e) {}
    if (!v || v.tab !== 'chart' || !v.sym) { done = true; return; }
    if (mounted()) { done = true; return; }
    var card = document.querySelector('[data-symbol="' + String(v.sym) + '"]');
    if (card) { try { card.click(); } catch (e) {} }
  }
  [1300, 2800, 4600].forEach(function (ms) { setTimeout(nudge, ms); });
})();

;(function(){
  /* 31 Dec 2026 7:25am (أحمد): «كل كارت عليه نطاقاته وأسعاره وتفاصيله» — كروت «أسهم السوق»
     بقت تشيل نطاق الدخول وهدف ١ والوقف على وشها، من نفس مصادر صفحة السهم (CARDS).
     الكتابة مرة واحدة لكل كارت، ومحروسة: لو الكارت جواه السطر خلاص مش بنكتب تاني. */
  function iso(x){ return '\u2066' + x + '\u2069'; }
  function num(x){ if(x===null||x===undefined||x==='') return null; var n=Number(x); if(!isFinite(n)||n<=0) return null;
    return String(n>=1?(Math.round(n*100)/100):(Math.round(n*1000)/1000)); }
  function css(){
    if(document.getElementById('egx-cn-css')) return;
    var st=document.createElement('style'); st.id='egx-cn-css';
    st.textContent='.row .egx-cn{flex:0 0 100%;display:block;font-size:10.5px;line-height:1.5;color:#CFC4DD;opacity:.92;margin:3px 0 0;' +
      'font-variant-numeric:tabular-nums}.row{flex-wrap:wrap}';
    document.head.appendChild(st);
  }
  function paint(){
    try{
      var S=window.__EGX_SNAPD||window.SNAPD; if(!S) return;
      var C=S.CARDS||{};
      css();
      var cards=document.querySelectorAll('[data-symbol]');
      for(var i=0;i<cards.length;i++){
        var el=cards[i], sym=el.getAttribute('data-symbol');
        if(!sym||el.querySelector('.egx-cn')) continue;
        /* 31 Dec 2026 7:28am: الكارت اللي أصلاً فيه أرقامه (كارت القناص) مايتكررش عليه */
        var _txt=(el.innerText||'');
        if(_txt.indexOf('\u0647\u062f\u0641')>=0 || _txt.indexOf('\u0646\u0637\u0627\u0642')>=0) continue;
        /* 31 Dec 2026 7:33am: كروت المدرج (stage) مش كروت قايمة — مالهاش دعوة بالأرقام */
        if(el.closest && el.closest('.stage')) continue;
        var c=C[sym]; if(!c) continue;
        var lo=c.zone&&c.zone.length===2?num(c.zone[0]):null, hi=c.zone&&c.zone.length===2?num(c.zone[1]):null;
        var t1=num(c.t1), s=num(c.s);
        var bits=[];
        if(lo&&hi) bits.push('\u0646\u0637\u0627\u0642 '+iso(lo)+'\u2013'+iso(hi));
        if(t1) bits.push('\u0647\u062f\u0641 \u0661 '+iso(t1));
        if(s) bits.push('\u0648\u0642\u0641 '+iso(s));
        if(!bits.length) continue;
        var d=document.createElement('span'); d.className='egx-cn'; d.setAttribute('dir','rtl');
        d.textContent=bits.join(' \u00b7 ');
        el.appendChild(d);
      }
    }catch(e){}
  }
  window.__egxPaintCardNums=paint;
  try{
    document.addEventListener('click', function(){ setTimeout(paint, 400); }, true);
    [1200, 2600, 4500, 7000].forEach(function(ms){ setTimeout(paint, ms); });
  }catch(e){}
})();

;(function(){
  /* 31 Dec 2026 8:12am (أحمد): (1) «السوق» من صفحة سهم لازم تشيل صفحة السهم، (2) سهم الرجوع.
     الحل واحد: نستخدم تنقّل التطبيق نفسه (.egx-tabs) اللي بغيّر التاب فعلاً. */
  function appBtn(label){
    var nav=document.querySelector('.egx-tabs');
    if(!nav) return null;
    var bs=nav.querySelectorAll('button');
    for(var i=0;i<bs.length;i++){ if((bs[i].innerText||'').trim()===label) return bs[i]; }
    return null;
  }
  var HOME='\u0627\u0644\u0631\u0626\u064a\u0633\u064a\u0629', MKT='\u0627\u0644\u0633\u0648\u0642', BACK='\u0631\u062c\u0648\u0639';
  try{
    document.addEventListener('click', function(e){
      var b=e.target&&e.target.closest?e.target.closest('button, .egxd-top .side'):null;
      if(!b) return;
      var r=b.getBoundingClientRect();
      /* 31 Dec 2026 8:14am: سهم الرجوع مش <button> — هو div.side جوّه .egxd-top */
      if(b.classList && b.classList.contains('side')){ b=e.target.closest('.side'); }
      var inDock=!!b.closest('.egxd-bar');
      var txt=(b.innerText||'').trim();
      var isArrow=((b.classList&&b.classList.contains('side')) || !(b.className||'').toString().trim()) && r.width>0 && r.width<72 && r.height<72 && r.top<90 && r.left>(window.innerWidth-95);
      if(inDock && txt===MKT){
        var h=appBtn(HOME); if(h) h.click();   /* يخرج من صفحة السهم — والحدث الأصلي بيفتح السوق */
        return;
      }
      if((inDock && txt===BACK) || isArrow){
        var hb=appBtn(HOME);
        if(hb){ e.preventDefault(); e.stopPropagation(); hb.click(); }
      }
    }, true);
  }catch(e){}
})();

;(function(){
  /* 31 Dec 2026 8:35am (أحمد): «بعد ما بدوس السوق بتظهر القايمة وبعدين تتحول للأسهم الاستثمارية».
     حارس محدود: بعد الضغط على «السوق» بنتأكد مرتين إن الشاشة النشطة سوق — لو اتغيّرت بنرجّعها مرة.
     (٦ فحوصات × ٤٠٠ مللي = ٢٫٤ ثانية وبس، وبعدها مفيش أي متابعة.) */
  function marketBtn(){
    var bar=document.querySelector('.egxd-bar'); if(!bar) return null;
    var bs=bar.querySelectorAll('button');
    for(var i=0;i<bs.length;i++){ if((bs[i].innerText||'').trim()==='\u0627\u0644\u0633\u0648\u0642') return bs[i]; }
    return null;
  }
  function activeScr(){
    var on=document.querySelector('.egxd-scr.on');
    return on?on.getAttribute('data-scr'):null;
  }
  try{
    document.addEventListener('click', function(e){
      var b=e.target&&e.target.closest?e.target.closest('button'):null;
      if(!b || !b.closest('.egxd-bar')) return;
      if((b.innerText||'').trim()!=='\u0627\u0644\u0633\u0648\u0642') return;
      var n=0, fixed=false;
      var t=setInterval(function(){
        n++;
        var cur=activeScr();
        if(cur && cur!=='market' && !fixed){
          fixed=true;
          var mk=marketBtn(); if(mk) mk.click();
        }
        if(n>=6 || fixed) clearInterval(t);
      }, 400);
    }, false);
  }catch(e){}
})();

;(function(){
  /* 31 Dec 2026 8:37am (أحمد): الصفحة الواحدة: القناص ← «أسهم تحت المراقبة» ← عنوان الصفحة ← السوق كله.
     بلوك المراقبة بيتكتب مرة واحدة من pa-sniper.json (نفس مصدر شاشة القناص) — مفيش حساب جديد هنا. */
  var built=false;
  function esc(x){ return String(x==null?'':x); }
  function stateAr(r){
    if(r.r) return r.r;
    if(r.w) return r.w;
    return r.st==='watch' ? '\u062a\u062d\u062a \u0627\u0644\u062a\u0623\u0643\u064a\u062f' : '\u0645\u0631\u0627\u0642\u0628\u0629';
  }
  function build(list){
    var old=document.getElementById('egx-watchlist');
    var strip=document.getElementById('egx-mstrip');
    if(!strip) return;
    if(old && old.parentNode) old.parentNode.removeChild(old);
    if(!list.length) return;
    var cssId='egx-wl-css';
    if(!document.getElementById(cssId)){
      var st=document.createElement('style'); st.id=cssId;
      st.textContent='#egx-watchlist{margin:8px 10px 0;padding:10px;border:1px solid rgba(255,255,255,.10);border-radius:12px;background:rgba(255,255,255,.035);direction:rtl}' +
        '#egx-watchlist .wl-h{font-size:13px;font-weight:900;color:#FFD84A;margin-bottom:6px}' +
        '#egx-watchlist .wl-r{display:flex;justify-content:space-between;gap:8px;font-size:11.5px;color:#DCE3EE;padding:5px 0;border-top:1px solid rgba(255,255,255,.06)}' +
        '#egx-watchlist .wl-r b{color:#FFF;font-weight:800}' +
        '#egx-watchlist .wl-s{color:#CFC4DD;opacity:.9}' +
        '#egx-watchlist .wl-n{font-variant-numeric:tabular-nums;color:#CFC4DD}';
      document.head.appendChild(st);
    }
    var d=document.createElement('div'); d.id='egx-watchlist'; d.setAttribute('dir','rtl');
    var h='<div class="wl-h">\u0623\u0633\u0647\u0645 \u062a\u062d\u062a \u0627\u0644\u0645\u0631\u0627\u0642\u0628\u0629 ('+Math.min(list.length,12)+')</div>';
    for(var i=0;i<list.length && i<12;i++){
      var r=list[i];
      var bits=[];
      if(r.e) bits.push('\u062f\u062e\u0648\u0644 '+esc(r.e));
      if(r.g) bits.push('\u0647\u062f\u0641 '+esc(r.g));
      if(r.x) bits.push('\u0648\u0642\u0641 '+esc(r.x));
      h+='<div class="wl-r"><span><b>'+esc(r.s)+'</b> <span class="wl-s">'+esc(stateAr(r))+'</span></span>'+
         '<span class="wl-n">'+bits.join(' \u00b7 ')+'</span></div>';
    }
    d.innerHTML=h;
    /* 31 Dec 2026 8:38am: المكان الصح: بعد القناص وقبل عنوان «أسهم السوق» */
    /* 31 Dec 2026 8:40am (أحمد): الترتيب: القناص ← تحت المراقبة ← عنوان «أسهم السوق» ← السوق كله */
    var head=document.getElementById('egx-mk-head');
    if(head && head.parentNode===strip.parentNode){
      strip.parentNode.insertBefore(d, head);
      if(head.parentNode===d.parentNode) d.parentNode.insertBefore(head, d.nextSibling);
    } else strip.parentNode.insertBefore(d, strip.nextSibling);
    built=true;
  }
  function load(){
    if(built) return;
    fetch('pa-sniper.json?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.json();}).then(function(j){
      var rows=[].concat(j.weak||[], j.watch||[]);
      build(rows);
    }).catch(function(){});
  }
  try{
    [1500, 3000, 6000].forEach(function(ms){ setTimeout(load, ms); });
    document.addEventListener('click', function(){ setTimeout(load, 900); }, true);
  }catch(e){}
})();

/* 31 Dec 2026 8:43am (أحمد): التطبيق صفحة واحدة. مفيش تنقّل، مفيش تاب، مفيش دوك.
   الوصول = نفس الصفحة، وأي ضغطة = نفس الصفحة. */
(function(){
  function css(){
    if(document.getElementById('egx-one-css')) return;
    var s=document.createElement('style'); s.id='egx-one-css';
    s.textContent='#egxdBar,.egx-tabs{display:none!important;visibility:hidden!important;height:0!important;overflow:hidden!important}'+
      '.egxd-scr[data-scr="spec"],.egxd-scr[data-scr="inv"],.egxd-scr[data-scr="doors"]{display:none!important}';
    (document.head||document.documentElement).appendChild(s);
  }
  function barBtn(){ return document.querySelector('#egxdBar button[data-bar="market"]'); }
  function onMarket(){
    var s=document.querySelector('.egxd-scr.on'), w=document.getElementById('egxd');
    return !!(s && s.getAttribute('data-scr')==='market' && w && w.classList.contains('on'));
  }
  function land(){
    if(onMarket()) return true;
    var b=barBtn(); if(b){ try{ b.click(); }catch(e){} }
    return onMarket();
  }
  /* 31 Dec 2026 8:44am: لو المستخدم طلب سهم بالذات (?s=) نسيبه يفتح صفحته ومش نرجّعه */
  function stockIntent(){
    /* 31 Dec 2026 8:46am: الإشارة الوحيدة إن المستخدم طلب سهم هي الرابط نفسه (?s=).
       أي تاب محفوظ من زيارة قديمة بيتصفّر، عشان الموقع يفتح على الصفحة الواحدة. */
    return /[?&](s|sym)=/i.test(location.search) || /[?&]tab=chart/i.test(location.search);
  }
  if(!stockIntent()){
    try{ sessionStorage.setItem('egx_view_v1', JSON.stringify({tab:'home',menu:false,sym:null})); }catch(e){}
  }
  var tries=0;
  var t=setInterval(function(){
    css(); tries++;
    if(stockIntent()||land()||tries>80) clearInterval(t);
  },150);
  css(); document.addEventListener('DOMContentLoaded',css); setTimeout(css,0);
  var last=0;
  setInterval(function(){
    if(stockIntent()||onMarket()) return;
    var now=Date.now(); if(now-last<600) return; last=now; land();
  },400);
  /* 31 Dec 2026 8:44am (أحمد): الترتيب: القناص ← تحت المراقبة ← «أسهم السوق» ← السوق كله */
  function order(){
    var scr=document.querySelector('.egxd-scr[data-scr="market"]'); if(!scr) return;
    var w=document.getElementById('egx-watchlist'), h=document.getElementById('egx-mk-head'), dv=document.getElementById('egx-mk-div');
    if(!w||!h||w.parentNode!==scr||h.parentNode!==scr) return;
    if(!(w.compareDocumentPosition(h)&Node.DOCUMENT_POSITION_FOLLOWING)) scr.insertBefore(h,w.nextSibling);
    if(dv && dv.parentNode===scr && dv.nextElementSibling!==h) scr.insertBefore(dv,h);
  }
  var ordT=null;
  function orderSoon(){ if(ordT) return; ordT=setTimeout(function(){ ordT=null; order(); },120); }
  function watchOrder(){
    var scr=document.querySelector('.egxd-scr[data-scr="market"]'); if(!scr) return;
    try{ new MutationObserver(orderSoon).observe(scr,{childList:true}); }catch(e){}
    order();
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',watchOrder); else watchOrder();
  [1200,2500,4500,7000].forEach(function(ms){ setTimeout(order,ms); });
  /* 31 Dec 2026 8:44am (أحمد): كل كارت يفتح صفحة السهم — القناص، تحت المراقبة، والسوق */
  document.addEventListener('click',function(e){
    var t=e.target&&e.target.closest?e.target.closest('#egx-mstrip .egxm-c, #egx-watchlist .wl-r'):null;
    if(!t) return;
    var b=t.querySelector('b'); var sym=b?(b.textContent||'').trim().toUpperCase():'';
    if(!/^[A-Z0-9]{2,12}$/.test(sym)) return;
    e.preventDefault(); e.stopPropagation();
    try{ sessionStorage.setItem('egx_view_v1', JSON.stringify({tab:'chart',sym:sym,menu:false})); }catch(err){}
    location.href=location.pathname.replace(/[^\/]*$/,'')+'?s='+encodeURIComponent(sym)+'&t='+Date.now();
  },true);
  document.addEventListener('click',function(e){
    if(!e.isTrusted) return;
    var el=e.target&&e.target.closest?e.target.closest('#egxdBar,.egx-tabs'):null;
    if(el){ e.preventDefault(); e.stopPropagation(); }
  },true);
})();
