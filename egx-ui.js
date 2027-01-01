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
/* 31 Dec 2026 3:08am (أحمد): بلوك «الأكثر تحركًا» زي ثاندر:
   - ٥ أسهم في كل تاب (رابحة · خاسرة · الأكثر نشاطًا)
   - أيقونة/حروف السهم جنب الاسم + الاسم العربي + السعر + النسبة
   - النسبة من نفس المرجع الرسمي: (closePrice − prevClose) ÷ prevClose
   - الدوسة تفتح صفحة السهم بنفس مسار التطبيق.
   البلوك الأصلي بيتخفي (مش بيتمسح) والبيانات كلها من اللقطة نفسها. */
;(function () {
  'use strict';
  /* 1 Jan 2027 (أحمد): اللوجو + الاسم + السطر + عدد المشتركين بيجوا الأول،
     بعدهم النجم، بعدهم الأسهم الأكثر تحركًا، بعدهم السيولة. عشان ده يحصل
     الحاوية بتقعد جوه الرئيسية نفسها (مع اللوجو) وبتاخد order -6،
     فمفيش أي عنصر بيتنقل من مكانه. */
  function homeWrap() {
    var home = document.querySelector('.egx-home');
    var w = document.getElementById('egx-homeblocks');
    if (!w) { w = document.createElement('div'); w.id = 'egx-homeblocks'; }
    if (home) {
      if (w.parentNode !== home) home.appendChild(w);
      if (w.style.order !== '-6') w.style.order = '-6';
      return w;
    }
    /* مفيش رئيسية على الشاشة (صفحة سهم مثلاً): الحاوية بترجع لمكانها القديم
       بره الصفحة ومخفية، عشان البلوكين ميطلعوش فوق صفحة السهم. */
    var app = document.querySelector('.egx-app');
    if (app && w.parentNode !== app) {
      var pane = app.querySelector('.egx-pane');
      if (pane && pane.parentNode === app) app.insertBefore(w, pane); else app.insertBefore(w, app.firstChild);
    }
    if (w.style.order !== '') w.style.order = '';
    return w;
  }
  function onHome() {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}');
      if (v && v.tab) return v.tab === 'home';
    } catch (e) {}
    try {
      var t = new URL(location.href).searchParams.get('tab');
      return !t || t === 'home';
    } catch (e) { return true; }
  }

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
    var up = uniq.slice().sort(function (a, b) { return b.chg - a.chg; }).slice(0, 3);
    var dn = uniq.slice().sort(function (a, b) { return a.chg - b.chg; }).slice(0, 3);
    var act = uniq.slice().sort(function (a, b) { return b.vol - a.vol; }).slice(0, 3);
    return { up: up, dn: dn, act: act };
  }
  var SEL = 'up';
  try { var _sv = sessionStorage.getItem('egx_mv_tab'); if (_sv) SEL = _sv; } catch (e) {}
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
        b.addEventListener('click', function (e) { e.stopPropagation(); SEL = t[0]; try { sessionStorage.setItem('egx_mv_tab', SEL); } catch (er) {} box.setAttribute('data-sig', ''); render(box, R); });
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
    if (!S || !S.EGX_SNAPSHOT_PRICES) return;
    var mv = document.querySelector('.egx-mv');
    var host = (mv && mv.parentNode) ? mv.parentNode
      : (document.querySelector('.egx-home') || document.querySelector('.egx-app'));
    if (!host) return;
    css();
    var wrap = homeWrap();
    if (wrap) wrap.style.display = onHome() ? 'flex' : 'none';
    var box = document.getElementById('egx-mvpro');
    if (!box) {
      box = document.createElement('div'); box.id = 'egx-mvpro';
      if (mv && mv.parentNode) mv.parentNode.insertBefore(box, mv);
      else (wrap || host).insertBefore(box, (wrap || host).firstChild);
    } else if (!box.parentNode) {
      if (mv && mv.parentNode) mv.parentNode.insertBefore(box, mv);
      else (wrap || host).insertBefore(box, (wrap || host).firstChild);
    }
    render(box, rows(S));
  }
  setInterval(build, 1500);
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
   الترتيب: اللوجو + الاسم + السطر الصغير + عدد المشتركين ← السيولة ←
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
      '#egx-targets .st-none{font-size:11.5px;color:#CFC4DD;opacity:.85}';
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

  function render() {
    try {
      var line = document.querySelector('.egx-entryline');
      var old = document.getElementById('egx-targets');
      if (!line) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      /* الكارت نفسه التطبيق بيعيد كتابة محتواه كل تحديث، فبنحط البلوك كأخ
         للكارت جوه .egx-pane — مكان ثابت مش بيتمسح. */
      var card = (line.closest && line.closest('.egx-cplan')) || line.parentNode;
      /* 31 Dec 2026 1:55am (أحمد): كارت «السعر والدخول» القديم يتشال بالكامل — مكانه الأهداف. */
      try { if (card && card.style && card.style.display !== 'none') card.style.display = 'none'; } catch (e) {}
      var host = card && card.parentNode;
      if (!host) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      var sym = curSym();
      var S = snap();
      if (!sym || !S) { if (old && old.parentNode) old.parentNode.removeChild(old); return; }
      var C = (S.CARDS || {})[sym] || null;
      var H = (S.HORIZONS || {})[sym] || null;
      var cHtml = (C && C.ok) ? cardRow(C, H) : '';
      var hHtml = hzRows(H, C);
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
        if (card.nextSibling) host.insertBefore(el, card.nextSibling);
        else host.appendChild(el);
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
    var els=document.querySelectorAll('#egx-chartplan, .egx-cplan');
    for(var i=0;i<els.length;i++){ if(els[i].parentNode) els[i].parentNode.removeChild(els[i]); }
  }
  function run(){ dropHorizon(); var t=window.__egxTick||[]; for(var i=0;i<t.length;i++){ try{ t[i](); }catch(e){} } }
  function boot(){ setTimeout(run,700); setTimeout(run,2200); setTimeout(run,5500); }
  if(document.readyState!=='loading') boot(); else document.addEventListener('DOMContentLoaded', boot);
  document.addEventListener('visibilitychange', function(){ if(document.visibilityState==='visible') run(); });
})();

;
/* ===== star-session.js ===== */
/* 1 Jan 2027 (أحمد): «نجم جلسة اليوم» — بلوك في الرئيسية بدل مدرج الأبطال القديم.
   التلاتة من قايمة القناص (CARDS)، مرتّبين بتغيّر سعر الجلسة الحقيقي
   (closePrice − prevClose) ÷ prevClose، الأعلى الأول. ميدالية غار كبيرة وقرص جوّاها
   للرمز، تاج على الأول، منصّة مدرّجة بالرقم الكبير، شارة نسبة، وكونفيتي.
   الاسم العربي كامل في سطرين، والدوسة تفتح صفحة السهم. أقل من ٣ = مكان فاضي. */
;(function () {
  'use strict';
  var CSS = 'egx-star-css';
  function css() {
    if (document.getElementById(CSS)) return;
    var c = document.createElement('style'); c.id = CSS;
    c.textContent =
      '#egx-homeblocks{display:flex;flex-direction:column}' +
      '#egx-star{order:-6;display:block;margin:14px 10px 10px;direction:rtl;position:relative}' +
      '#egx-star .ttl{font-size:15px;font-weight:900;color:#FFD84A;margin:2px 2px 2px;' +
      'filter:drop-shadow(0 0 7px rgba(255,216,74,.5))}' +
      '#egx-star .dt{font-size:10.5px;font-weight:700;color:#CFC4DD;margin:0 2px 6px}' +
      '#egx-star .src{font-size:9.5px;font-weight:700;color:#A99AC9;margin:0 2px 5px;opacity:.9}' +
      '#egx-star .stage{display:flex;align-items:flex-end;justify-content:center;gap:8px;position:relative;' +
      'padding:18px 2px 0;min-height:300px}' +
      '#egx-star .p{flex:1 1 0;min-width:0;display:flex;flex-direction:column;align-items:center;cursor:pointer}' +
      '#egx-star .p .crown{font-size:16px;line-height:1;margin-bottom:1px;filter:drop-shadow(0 0 8px rgba(255,216,74,.85))}' +
      '#egx-star .p .medal{position:relative;width:100%;max-width:104px;aspect-ratio:1/1;display:flex;' +
      'align-items:center;justify-content:center;margin:0 auto}' +
      '#egx-star .p.gold .medal{max-width:128px}' +
      '#egx-star .p .medal svg{position:absolute;inset:0;width:100%;height:100%}' +
      '#egx-star .p .medal .disc{position:absolute;inset:15%;border-radius:50%;' +
      'background:radial-gradient(circle at 34% 28%,rgba(255,255,255,.22),rgba(26,11,52,.96) 72%);' +
      'border:1px solid rgba(255,255,255,.16)}' +
      '#egx-star .p.gold .medal .disc{border-color:rgba(255,216,74,.65);box-shadow:0 0 26px rgba(255,216,74,.5)}' +
      '#egx-star .p.silver .medal .disc{border-color:rgba(201,210,227,.5)}' +
      '#egx-star .p.bronze .medal .disc{border-color:rgba(205,139,90,.5)}' +
      '#egx-star .p .medal b{position:relative;font-size:13.5px;font-weight:900;color:#F3F0FF;direction:ltr;letter-spacing:.4px}' +
      '#egx-star .p.gold .medal b{font-size:16px}' +
      '#egx-star .p .nm{font-size:8.5px;line-height:1.3;color:#D8CFF0;text-align:center;margin-top:7px;min-height:34px;' +
      'display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;' +
      'overflow-wrap:anywhere;word-break:break-word;padding:0 2px}' +
      '#egx-star .p .ch{margin-top:6px;font-size:11.5px;font-weight:900;color:#3DDC84;direction:ltr;' +
      'background:rgba(61,220,132,.15);border:1px solid rgba(61,220,132,.5);border-radius:999px;padding:2px 10px}' +
      '#egx-star .p.gold .ch{font-size:13px;padding:3px 12px}' +
      '#egx-star .p .ch.dn{color:#FF7A7A;background:rgba(255,122,122,.15);border-color:rgba(255,122,122,.5)}' +
      '#egx-star .p .step{width:100%;margin-top:9px;border-radius:10px 10px 0 0;display:flex;align-items:center;' +
      'justify-content:center;font-weight:900;border:1px solid rgba(255,255,255,.12);border-bottom:0}' +
      '#egx-star .p.gold .step{height:64px;font-size:32px;color:#2A1A05;' +
      'background:linear-gradient(180deg,#FFE27A 0%,#FFD84A 45%,#C79A18 100%);' +
      'border-color:rgba(255,226,122,.9);box-shadow:0 -8px 26px rgba(255,216,74,.35),inset 0 1px 0 rgba(255,255,255,.6)}' +
      '#egx-star .p.silver .step{height:46px;font-size:25px;color:#1B2030;' +
      'background:linear-gradient(180deg,#E6ECF7 0%,#C9D2E3 48%,#8E97A8 100%);border-color:rgba(201,210,227,.75)}' +
      '#egx-star .p.bronze .step{height:34px;font-size:22px;color:#2A1508;' +
      'background:linear-gradient(180deg,#E0A877 0%,#CD8B5A 48%,#8E5530 100%);border-color:rgba(205,139,90,.75)}' +
      '#egx-star .p.empty{pointer-events:none;cursor:default}' +
      '#egx-star .p.empty .step{height:18px;background:rgba(255,255,255,.04);border-color:rgba(255,255,255,.06)}' +
      '#egx-star .confetti{position:absolute;inset:0;pointer-events:none;overflow:hidden}' +
      '#egx-star .confetti i{position:absolute;display:block;border-radius:1px}' +
      '#egx-star .none{font-size:12.5px;color:#CFC4DD;padding:10px 4px;text-align:center}';
    (document.head || document.documentElement).appendChild(c);
  }
  /* 1 Jan 2027 (أحمد): البلوكين بيتحقنوا في حاوية خاصة بالرئيسية بس، وبتختفي
     أول ما تفتح صفحة سهم — عشان صفحة السهم تبدأ من أول الشاشة. الحالة بتتحفظ
     لأننا بنخفي الحاوية مش بنمسحها. */
  /* 1 Jan 2027 (أحمد): اللوجو + الاسم + السطر + عدد المشتركين بيجوا الأول،
     بعدهم النجم، بعدهم الأسهم الأكثر تحركًا، بعدهم السيولة. عشان ده يحصل
     الحاوية بتقعد جوه الرئيسية نفسها (مع اللوجو) وبتاخد order -6،
     فمفيش أي عنصر بيتنقل من مكانه. */
  function homeWrap() {
    var home = document.querySelector('.egx-home');
    var w = document.getElementById('egx-homeblocks');
    if (!w) { w = document.createElement('div'); w.id = 'egx-homeblocks'; }
    if (home) {
      if (w.parentNode !== home) home.appendChild(w);
      if (w.style.order !== '-6') w.style.order = '-6';
      return w;
    }
    /* مفيش رئيسية على الشاشة (صفحة سهم مثلاً): الحاوية بترجع لمكانها القديم
       بره الصفحة ومخفية، عشان البلوكين ميطلعوش فوق صفحة السهم. */
    var app = document.querySelector('.egx-app');
    if (app && w.parentNode !== app) {
      var pane = app.querySelector('.egx-pane');
      if (pane && pane.parentNode === app) app.insertBefore(w, pane); else app.insertBefore(w, app.firstChild);
    }
    if (w.style.order !== '') w.style.order = '';
    return w;
  }
  function onHome() {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}');
      if (v && v.tab) return v.tab === 'home';
    } catch (e) {}
    try {
      var t = new URL(location.href).searchParams.get('tab');
      return !t || t === 'home';
    } catch (e) { return true; }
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
  function fmtDate(iso) {
    try {
      var d = new Date(String(iso).slice(0, 10) + 'T12:00:00Z');
      if (isNaN(d.getTime())) return '';
      return d.toLocaleDateString('ar-EG', { numberingSystem: 'latn', day: 'numeric', month: 'long', timeZone: 'UTC' });
    } catch (e) { return ''; }
  }
  /* إكليل غار: قوسين تخينين + ورقات كبيرة متوزّعة عليهم */
  function wreath(color) {
    var leaves = '', cx = 50, cy = 50, R = 36, i, a, lx, ly, rx, ry, rot;
    for (i = 0; i < 8; i++) {
      a = Math.PI * (0.10 + i * 0.105);
      lx = cx - Math.cos(a) * R; ly = cy + Math.sin(a) * R;
      rx = cx + Math.cos(a) * R; ry = cy + Math.sin(a) * R;
      rot = -30 + i * 11;
      leaves += '<ellipse cx="' + lx.toFixed(1) + '" cy="' + ly.toFixed(1) + '" rx="6.4" ry="2.9" fill="' + color +
        '" opacity="' + (0.98 - i * 0.045).toFixed(2) + '" transform="rotate(' + rot + ' ' + lx.toFixed(1) + ' ' + ly.toFixed(1) + ')"/>';
      leaves += '<ellipse cx="' + rx.toFixed(1) + '" cy="' + ry.toFixed(1) + '" rx="6.4" ry="2.9" fill="' + color +
        '" opacity="' + (0.98 - i * 0.045).toFixed(2) + '" transform="rotate(' + (-rot) + ' ' + rx.toFixed(1) + ' ' + ry.toFixed(1) + ')"/>';
    }
    return '<svg viewBox="0 0 100 100" aria-hidden="true">' +
      '<path d="M50 93 A43 43 0 0 1 9 42" fill="none" stroke="' + color + '" stroke-width="5" opacity=".95" stroke-linecap="round"/>' +
      '<path d="M50 93 A43 43 0 0 0 91 42" fill="none" stroke="' + color + '" stroke-width="5" opacity=".95" stroke-linecap="round"/>' +
      leaves + '</svg>';
  }
  function confetti() {
    var cols = ['#FFD84A', '#3DDC84', '#C9D2E3', '#CD8B5A', '#A78BFA', '#FF7A7A'];
    var out = '';
    for (var i = 0; i < 30; i++) {
      var left = (i * 3.37) % 96, top = (i * 13.7) % 62;
      var w = 3 + (i % 4), h = 6 + (i % 5), rad = (i % 3 === 0) ? '50%' : '1px';
      out += '<i style="left:' + left.toFixed(1) + '%;top:' + top.toFixed(1) + '%;width:' + w + 'px;height:' + h +
        'px;border-radius:' + rad + ';background:' + cols[i % cols.length] + ';opacity:' + (0.5 + (i % 3) * 0.15).toFixed(2) +
        ';transform:rotate(' + (i * 53) % 180 + 'deg)"></i>';
    }
    return out;
  }
  function top3(S) {
    var P = (S && S.EGX_SNAPSHOT_PRICES) || {};
    /* 1 Jan 2027 (أحمد): النجم من قايمة القناص بس — اتحاد SNIPER_TEN وSTATES.s.
       ممنوع أي سهم من برّه القناص يظهر هنا، حتى لو كسب أكتر. */
    var st = (S && S.STATES && S.STATES.s) || {};
    var ten = (S && S.SNIPER_TEN && S.SNIPER_TEN.rows) || [];
    var pool = {};
    ten.forEach(function (r) { if (r && r.sym) pool[r.sym] = 1; });
    Object.keys(st).forEach(function (k) { pool[k] = 1; });
    var rows = [], date = '';
    Object.keys(pool).forEach(function (sym) {
      var p = P[sym]; if (!p) return;
      var cl = Number(p.closePrice), pc = Number(p.prevClose);
      if (!(cl > 0) || !(pc > 0)) return;
      if (!date && p.lastTradeDate) date = p.lastTradeDate;
      rows.push({ sym: sym, chg: (cl - pc) / pc * 100, name: p.nameA || '' });
    });
    rows.sort(function (a, b) { return b.chg - a.chg; });
    if (!date) { try { var k0 = Object.keys(P)[0]; if (k0 && P[k0].lastTradeDate) date = P[k0].lastTradeDate; } catch (e) {} }
    return { rows: rows.slice(0, 3), date: date };
  }
  function render(box, data) {
    var list = data.rows;
    var sig = list.map(function (r) { return r.sym + r.chg.toFixed(2); }).join(',') + '|' + data.date;
    if (box.getAttribute('data-sig') === sig) return;
    box.setAttribute('data-sig', sig);
    box.innerHTML = '';
    var t = document.createElement('div'); t.className = 'ttl'; t.textContent = 'نجم جلسة اليوم';
    box.appendChild(t);
    var src = document.createElement('div'); src.className = 'src'; src.textContent = 'من قائمة القناص';
    box.appendChild(src);
    var dd = fmtDate(data.date);
    if (dd) { var s2 = document.createElement('div'); s2.className = 'dt'; s2.textContent = 'آخر جلسة ' + dd; box.appendChild(s2); }
    if (!list.length) {
      var n = document.createElement('div'); n.className = 'none'; n.textContent = 'مفيش بيانات جلسة النهاردة';
      box.appendChild(n); return;
    }
    var stage = document.createElement('div'); stage.className = 'stage';
    var cf = document.createElement('div'); cf.className = 'confetti'; cf.innerHTML = confetti(); stage.appendChild(cf);
    var meta = [
      { idx: 1, cls: 'silver', col: '#C9D2E3' },
      { idx: 0, cls: 'gold', col: '#FFD84A' },
      { idx: 2, cls: 'bronze', col: '#CD8B5A' }
    ];
    meta.forEach(function (m) {
      var r = list[m.idx];
      var d = document.createElement('div');
      if (!r) { d.className = 'p empty'; d.innerHTML = '<div class="step"></div>'; stage.appendChild(d); return; }
      d.className = 'p ' + m.cls;
      d.setAttribute('data-symbol', r.sym);
      var chg = r.chg;
      d.innerHTML =
        (m.idx === 0 ? '<div class="crown">\uD83D\uDC51</div>' : '') +
        '<div class="medal">' + wreath(m.col) + '<div class="disc"></div><b>' + r.sym + '</b></div>' +
        '<div class="nm">' + (r.name || '') + '</div>' +
        '<span class="ch' + (chg >= 0 ? '' : ' dn') + '">' + (chg >= 0 ? '+' : '') + chg.toFixed(2) + '%</span>' +
        '<div class="step">' + (m.idx + 1) + '</div>';
      d.addEventListener('click', function (e) { e.stopPropagation(); open(r.sym); });
      stage.appendChild(d);
    });
    box.appendChild(stage);
  }
  function build() {
    var S = window.__EGX_SNAPD;
    if (!S || !S.EGX_SNAPSHOT_PRICES) return;
    var home = document.querySelector('.egx-home') || document.querySelector('.egx-app');
    if (!home) return;
    css();
    /* البلوك القديم «نشاط الأسهم المعروضة في التطبيق» فضل مخفي زي ما المدرج القديم كان بيعمله */
    try {
      var prevs = [].slice.call(document.querySelectorAll('.egx-prev'));
      var act = prevs.filter(function (e) { return (e.textContent || '').indexOf('\u0646\u0634\u0627\u0637 \u0627\u0644\u0623\u0633\u0647\u0645') >= 0; })[0];
      if (act && act.style.display !== 'none') act.style.display = 'none';
    } catch (e) {}
    var wrap = homeWrap();
    if (wrap) wrap.style.display = onHome() ? 'flex' : 'none';
    var box = document.getElementById('egx-star');
    if (!box) {
      box = document.createElement('div'); box.id = 'egx-star';
      var host = wrap || home;
      host.insertBefore(box, host.firstChild);
    }
    render(box, top3(S));
  }
  (window.__egxTick = window.__egxTick || []).push(build);
  if (document.readyState !== 'loading') setTimeout(build, 1100);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 1100); });
})();
;
/* ===== tight-home.js ===== */
/* 1 Jan 2027 (أحمد): الرئيسية كلها في شاشة واحدة من غير سكرول — لوجو وعنوان أصغر،
   النجم مضغوط وباين، الأسهم ٣ صفوف بس، والكارت بقى سطر واحد. */
;(function () {
  'use strict';
  var ID = 'egx-tight-css';
  function css() {
    if (document.getElementById(ID)) return;
    var c = document.createElement('style'); c.id = ID;
    c.textContent =
      '.egx-home{gap:0!important}' +
      /* الهيرو */
      '.egx-home .egx-home-logo{width:46px!important;height:46px!important}' +
      '.egx-home .egx-home-t{font-size:16px!important;line-height:1.2!important;margin:0!important}' +
      '.egx-home .egx-home-tag{font-size:9.5px!important;margin-top:1px!important}' +
      '.egx-home .egx-home-s{font-size:10.5px!important;line-height:1.3!important;margin:3px 0 0!important}' +
      '.egx-home .egx-subs-pill{font-size:10.5px!important;padding:2px 10px!important;margin-top:4px!important;min-height:0!important}' +
      '.egx-home .egx-subs-pill b{font-size:12px!important}' +
      /* النجم */
      '#egx-star{margin:1px 10px 1px!important}' +
      '#egx-star .ttl{font-size:13px!important;margin:0 2px!important}' +
      '#egx-star .dt{font-size:9px!important;margin:0 2px 1px!important}' +
      '#egx-star .src{font-size:8.5px!important;margin:0 2px 2px!important}' +
      '#egx-star .stage{height:auto!important;min-height:0!important;padding:0!important}' +
      '#egx-star .p .crown{font-size:11px!important;margin-bottom:0!important}' +
      '#egx-star .p .medal{max-width:44px!important}' +
      '#egx-star .p.gold .medal{max-width:54px!important}' +
      '#egx-star .p .medal b{font-size:7.5px!important}' +
      '#egx-star .p.gold .medal b{font-size:9px!important}' +
      '#egx-star .p .nm{font-size:7px!important;min-height:0!important;margin-top:1px!important;line-height:1.1!important;' +
        'display:-webkit-box!important;-webkit-line-clamp:1!important;-webkit-box-orient:vertical!important;overflow:hidden!important}' +
      '#egx-star .p .ch{font-size:9.5px!important;margin-top:1px!important;padding:0 7px!important}' +
      '#egx-star .p.gold .ch{font-size:10px!important;padding:1px 9px!important}' +
      '#egx-star .p .steps,#egx-star .p .step{height:auto!important}' +
      /* الأسهم الأكثر تحركًا */
      '#egx-mvpro{margin:0 10px 0!important}' +
      '#egx-mvpro .hd{font-size:11.5px!important;margin:0 2px 3px!important}' +
      '#egx-mvpro .tabs{gap:4px!important;margin:0 0 3px!important}' +
      '#egx-mvpro .tabs button{font-size:10px!important;padding:3px 3px!important}' +
      '#egx-mvpro .row{padding:0 4px!important;gap:6px!important}' +
      '#egx-mvpro .bg{width:19px!important;height:19px!important;border-radius:6px!important;font-size:8px!important}' +
      '#egx-mvpro .nm b{font-size:10.5px!important}' +
      '#egx-mvpro .nm small{font-size:8.5px!important}' +
      '#egx-mvpro .px b{font-size:10.5px!important}' +
      '#egx-mvpro .px span{font-size:9.5px!important}' +
      /* كارت السيولة: سطر واحد */
      '.egx-home .egx-prev.egx-liqline{display:flex!important;align-items:center;gap:6px!important;' +
        'padding:2px 10px!important;min-height:0!important;margin:0 10px!important}' +
      '.egx-liqline>b{font-size:10px!important;margin:0!important;flex:0 0 auto;white-space:nowrap}' +
      '.egx-liqline .egx-prev-now{flex:1 1 auto!important;min-width:0;font-size:9.5px!important;margin:0!important;' +
        'display:block!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important}' +
      '.egx-liqline .egx-prev-note{display:none!important}' +
      /* الباقي */
      '.egx-home .egx-home-st{font-size:9px!important;padding:1px 6px!important;margin:0 auto!important;min-height:0!important}' +
      '.egx-home .egx-home-f{font-size:8px!important;margin:0!important;line-height:1.1!important}' +
      '.egx-home .egx-dlbtn{display:none!important}' +
      '@media (max-height:780px){' +
        '.egx-home .egx-home-st{display:none!important}' +
        '.egx-home .egx-home-s{display:none!important}' +
        '.egx-home .egx-home-tag{display:none!important}' +
        '#egx-star .p .crown{display:none!important}' +
        '#egx-mvpro .tabs button{padding:2px 3px!important}' +
        '.egx-home .egx-home-f{display:none!important}' +
        '#egx-star .dt{display:none!important}' +
        '#egx-star .src{display:none!important}' +
        '#egx-star .p .medal{max-width:38px!important}' +
        '#egx-star .p.gold .medal{max-width:46px!important}' +
        '#egx-mvpro .nm small{display:none!important}' +
      '}';
    (document.head || document.documentElement).appendChild(c);
  }
  function tick() { try { if (document.querySelector('.egx-home')) css(); } catch (e) {} }
  (window.__egxTick = window.__egxTick || []).push(tick);
  if (document.readyState !== 'loading') setTimeout(tick, 400);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(tick, 400); });
})();
