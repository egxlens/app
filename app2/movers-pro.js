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
  setInterval(build, 1500);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();
