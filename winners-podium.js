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
  setInterval(build, 1500);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();
