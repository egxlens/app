/* 4.7.371 — القناص: قايمة واحدة مرتّبة (جاهز للدخول ← مستني سعر أحسن ← تحت المراقبة ← الباقي)
   وحالة السهم في شيب صغير بدل البانر الأصفر العريض. إضافة بس: ملف مستقل، مفيش دالة موجودة اتعدلت. */
(function () {
  'use strict';
  if (window.__egxSniperOrder) return; window.__egxSniperOrder = 1;
  var st = document.createElement('style'); st.id = 'egx-so-css';
  st.textContent =
    'body .egx-st{white-space:nowrap!important;max-width:100%!important;overflow:hidden;text-overflow:ellipsis;display:inline-block;vertical-align:middle;line-height:1.5!important;padding:2px 10px!important}' +
    'body .egx-st[data-sq="wait"]{font-size:11.5px!important;background:rgba(255,216,74,.13)!important;color:#ffd84a!important;border-color:rgba(255,216,74,.42)!important}' +
    'body .egx-st[data-sq="dead"]{font-size:11.5px!important;background:rgba(255,90,110,.13)!important;color:#ff9aa4!important;border-color:rgba(255,90,110,.42)!important}' +
    'body .egx-st[data-sq="ready"]{background:rgba(61,220,132,.16)!important;color:#3ddc84!important;border-color:rgba(61,220,132,.5)!important}' +
    'body .egx-st[data-sq="weak"]{background:rgba(233,185,73,.12)!important;color:#e9b949!important;border-color:rgba(233,185,73,.38)!important}' +
    'body .egx-st[data-sq="watch"]{background:rgba(255,255,255,.07)!important;color:#cfc4dd!important;border-color:rgba(255,255,255,.18)!important}';
  document.head.appendChild(st);
  function keepLast(){ try{ if(document.head.lastElementChild!==st) document.head.appendChild(st); }catch(e){} }
  function rank(t) {
    if (/جاهز للدخول/.test(t)) return 0;
    if (/أحسن/.test(t)) return 1;
    if (/شمعة/.test(t)) return 2;
    return 3;
  }
  function gkey(r) {
    var p = r.closest ? r.closest('.egx-pane') : null;
    if (p) return p;
    var pa = r.closest ? r.closest('[id^="egxPA"]') : null;
    if (pa) return pa;
    return r.parentElement;
  }
  var last = 0, busy = false, lastScroll = 0;
  function apply() {
    if (busy) return; busy = true;
    try {
      var rows = [].slice.call(document.querySelectorAll('.egx-strow'));
      if (!rows.length) { busy = false; return; }
      var i, r, c, t, k, want;
      for (i = 0; i < rows.length; i++) {
        r = rows[i]; c = r.querySelector('.egx-st'); if (!c) continue;
        t = c.textContent || ''; k = rank(t);
        want = k === 0 ? 'ready' : (k === 1 ? 'weak' : (k === 2 ? 'watch' : 'wait'));
        /* 4.7.417: البادج بيعرض نصه الحقيقي — لو الكارت حالته «فات الدخول» بنلوّنه أحمر ومش بنستبدل كلامه */
        try{ if(c.className && c.className.indexOf('dead')>=0) want='dead'; }catch(e){}
        if (c.getAttribute('data-sq') !== want) c.setAttribute('data-sq', want);
      }
      /* نفس السهم ما يتكررش مرتين: بنسيب أول كارت (الأقوى ترتيبًا) ونخفي اللي بعده */
      var seen = {};
      try {
        var dec = document.getElementById('egxso');
        if (dec && dec.style.display === 'none') dec = null;
        if (dec) {
          var decRows = dec.querySelectorAll('.egx-strow');
          for (var di = 0; di < decRows.length; di++) { var db = decRows[di].querySelector('b'); if (db) seen[(db.textContent || '').trim()] = 2; }
          var cands = dec.querySelectorAll('b,strong,span,div,em');
          for (var ci2 = 0; ci2 < cands.length; ci2++) {
            var ct = (cands[ci2].textContent || '').trim();
            if (/^[A-Z]{3,5}$/.test(ct)) { seen[ct] = 2; break; }
          }
        }
      } catch (e) {}
      for (i = 0; i < rows.length; i++) {
        var symEl = rows[i].querySelector('b');
        var sym = symEl ? (symEl.textContent || '').trim() : '';
        if (!sym) continue;
        if (seen[sym]) { if (rows[i].style.display !== 'none') rows[i].style.display = 'none'; }
        else if (seen[sym] === 2) { if (rows[i].style.display !== 'none') rows[i].style.display = 'none'; }
        else { seen[sym] = 1; if (rows[i].style.display === 'none') rows[i].style.display = ''; }
      }
      /* 4.7.411: الترتيب بقى في app.js (window.__egxOrder) — هنا بنكتب البادج وبنخفي المكرر بس */
    } catch (e) {}
    busy = false;
  }
  function hideOnSniper(el, on) {
    if (!el) return;
    try {
      if (on) {
        if (el.getAttribute('data-sqdisp') === null) el.setAttribute('data-sqdisp', el.style.display || '');
        if (el.style.display !== 'none') el.style.display = 'none';
      } else if (el.getAttribute('data-sqdisp') !== null) {
        el.style.display = el.getAttribute('data-sqdisp');
        el.removeAttribute('data-sqdisp');
      }
    } catch (e) {}
  }
  function restructure() {
    try {
      var app = document.querySelector('.egx-app');
      var pane = document.querySelector('.egx-pane');
      if (!app || !pane) return;
      var uni = document.getElementById('egx-states');
      var main = document.getElementById('egxPAwatch');
      var pa = document.getElementById('egxPAready');
      var inv = document.getElementById('egxInvBar');
      if (uni && main) {
        var moved = 0, i, rs;
        if (pa) {
          rs = [].slice.call(pa.querySelectorAll('.egx-strow'));
          for (i = 0; i < rs.length; i++) { uni.appendChild(rs[i]); moved++; }
          if (rs.length && pa.style.display !== 'none') pa.style.display = 'none';
        }
        rs = [].slice.call(main.querySelectorAll('.egx-strow'));
        for (i = 0; i < rs.length; i++) { uni.appendChild(rs[i]); moved++; }
        if (rs.length && main.style.display !== 'none') main.style.display = 'none';
      }
      /* 30 Dec 2026 10:29pm: العشرة المنشورة تتحط فوق بترتيب ملف الجلسة — مرة واحدة لكل بصمة،
         جوه نفس الدالة اللي بتعمل الدمج، عشان مفيش كاتب تاني بيتخانق مع التطبيق. */
      try {
        var _S = window.__EGX_SNAPD || {};
        var _ten = (_S.SNIPER_TEN && _S.SNIPER_TEN.rows) || null;
        if (uni && _ten && _ten.length) {
          var _want = _ten.map(function (r) { return String(r.sym || '').toUpperCase(); });
          var _by = {};
          var _rs = [].slice.call(uni.querySelectorAll('.egx-strow'));
          for (var _i = 0; _i < _rs.length; _i++) {
            var _b = _rs[_i].querySelector('.t b');
            if (_b) _by[(_b.textContent || '').trim().toUpperCase()] = _rs[_i];
          }
          var _pick = [], _ok = true;
          for (var _j = 0; _j < _want.length; _j++) { if (_by[_want[_j]]) _pick.push(_by[_want[_j]]); else { _ok = false; break; } }
          if (_ok) {
            var _sig2 = _want.join(',') + '|' + _rs.length;
            if (window.__egxTenSig !== _sig2) {
              var _sameOrder = true;
              for (var _k = 0; _k < _pick.length; _k++) { if (_rs[_k] !== _pick[_k]) { _sameOrder = false; break; } }
              if (!_sameOrder) {
                for (var _m = _pick.length - 1; _m >= 0; _m--) { uni.insertBefore(_pick[_m], uni.firstChild); }
              }
              window.__egxTenSig = _sig2;
            }
          }
        }
      } catch (e) {}
      /* القناص = قايمة الأسهم بس: بنخفي كل حاجة تانية على تبويب القناص وترجع زي ما هي في باقي التبويبات */
      var sniperOn = pane.getBoundingClientRect().height > 0;
      var keep = ['egxso', 'egxPastPlansBtn', 'egxStandingBtn', 'egxInvBar', 'egxSess', 'egxLiq2', 'egx-tt-foot'];
      for (var ki = 0; ki < keep.length; ki++) hideOnSniper(document.getElementById(keep[ki]) || document.querySelector('.' + keep[ki]), sniperOn);
      var extra = pane.querySelectorAll('.egx-stamp, .egx-sec-intro, .egx-mstate');
      for (var ei = 0; ei < extra.length; ei++) hideOnSniper(extra[ei], sniperOn);
      var wl = pane.querySelectorAll('.egx-wline');
      for (var wi = 0; wi < wl.length; wi++) {
        if (!wl[wi].closest('.egx-strow')) hideOnSniper(wl[wi], sniperOn);
      }
      var dirEls = app.querySelectorAll('div');
      for (var di2 = 0; di2 < dirEls.length; di2++) {
        var dt = (dirEls[di2].textContent || '').trim();
        if (dt.length < 30 && /^اتجاه النهارده/.test(dt) && dirEls[di2].children.length <= 2) hideOnSniper(dirEls[di2], sniperOn);
      }
    } catch (e) {}
  }
  function hideStateHeads() {
    try {
      var els = document.querySelectorAll('.egx-pane div, .egx-pane section, .egx-pane summary, .egx-pane h3, .egx-pane h4, .egx-pane p, .egx-pane span, .egx-pane b');
      for (var i = 0; i < els.length; i++) {
        var e = els[i];
        if (e.classList.contains('egx-strow') || e.closest('.egx-strow')) continue;
        var t = (e.textContent || '').replace(/\s+/g, ' ').trim();
        if (t.length > 45 || e.children.length > 3) continue;
        if (e.querySelector && e.querySelector('.egx-strow')) continue;
        if (e.closest && e.closest('#egxso')) continue;
        if (e.classList.contains('egx-keep')) continue;
        if (/^(أسهم )?تحت المراقبة/.test(t) || /^تحت المراقبة\s*—/.test(t) || /^فرص النهاردة/.test(t)) {
          if (e.style.display !== 'none') e.style.display = 'none';
        }
      }
    } catch (e) {}
  }
  function quick() {
    try {
      var cs = document.querySelectorAll('.egx-st');
      for (var i = 0; i < cs.length; i++) {
        var c = cs[i], t = c.textContent || '';
        var k = rank(t), want = k === 0 ? 'ready' : (k === 1 ? 'weak' : (k === 2 ? 'watch' : 'wait'));
        if (c.getAttribute('data-sq') !== want) c.setAttribute('data-sq', want);
      }
    } catch (e) {}
  }
  function tick() {
    keepLast();
    if (Date.now() - lastScroll < 600) return;   /* مفيش أي لمس للقايمة أثناء السكرول */
    restructure();
    hideStateHeads();
    if (Date.now() - last < 400) return;
    apply();
  }
  function boot() {
    keepLast(); restructure(); hideStateHeads(); apply();
    try { window.addEventListener('scroll', function () { lastScroll = Date.now(); }, { passive: true }); } catch (e) {}
    try { new MutationObserver(function (ms) {
      var fast = false;
      for (var j = 0; j < ms.length; j++) { var tg = ms[j].target; if (ms[j].type === 'characterData' || ms[j].type === 'attributes' || (tg && tg.classList && tg.classList.contains('egx-st'))) { fast = true; break; } }
      if (fast) quick();
      for (var i = 0; i < ms.length; i++) { if (ms[i].type === 'childList' && ms[i].addedNodes.length) { setTimeout(tick, 150); return; } }
    }).observe(document.querySelector('.egx-app') || document.body, { childList: true, subtree: true }); } catch (e) {}
    /* 30 Dec 2026: مفيش tick كل ٣ ثواني — التغييرات بتيجي من المراقب تحت، والقايمة تترسم مرة */
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
})();
