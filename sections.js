/* 4.7.421 — القناص: ١٠ أسهم في العنوان الأول، والباقي تحت المراقبة.
   4.7.406 — القناص: عنوانين ظاهرين (جاهز للدخول / تحت المراقبة) من غير أي تغيير في ترتيب الصفوف.
   إضافة بس: ملف مستقل. العنوان بيتحط جوه الصف نفسه (absolute فوقه) عشان مفيش عقدة جديدة جوه القايمة. */
(function () {
  'use strict';
  if (window.__egxSections) return; window.__egxSections = 1;
  var st = document.createElement('style'); st.id = 'egx-sec-css';
  st.textContent =
    '#egx-sec-ready,#egx-sec-watch{position:static!important;display:block!important;visibility:visible!important;opacity:1!important;' +
    'height:auto!important;min-height:30px!important;box-sizing:border-box!important;padding:5px 12px!important;margin:0 0 8px!important;' +
    'border-radius:9px!important;text-align:right!important;direction:rtl!important;font:900 13px/20px system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif!important}' +
    '#egx-sec-ready{color:#3ddc84!important;background:rgba(61,220,132,.16)!important;border:1px solid rgba(61,220,132,.5)!important}' +
    '#egx-sec-watch{color:#cfc4dd!important;background:rgba(255,255,255,.08)!important;border:1px solid rgba(255,255,255,.2)!important}' +
    '.egx-strow[data-egx-h="1"]{position:relative!important}' +
    /* 4.7.418: سطر الحالة لازم يبان — كان مخفي بـCSS على كروت .rd فالكارت كان بيقول نص الحكم بس */
    '.egx-strow.rd .egx-above:not(:empty){display:block!important;margin:6px 2px 0!important;padding:5px 8px!important;' +
    'border-radius:9px!important;background:rgba(255,255,255,.05)!important;border:1px solid rgba(255,255,255,.16)!important;' +
    'font-size:11px!important;line-height:1.6!important;color:#dfe6f2!important;direction:rtl!important;text-align:right!important;font-weight:700!important}' +
    '.egx-strow.rd:has(.egx-st.dead) .egx-above:not(:empty){background:rgba(255,90,110,.10)!important;border-color:rgba(255,90,110,.38)!important;color:#ffc2c8!important}';
  document.head.appendChild(st);
  function keepLast() { try { if (document.head.lastElementChild !== st) document.head.appendChild(st); } catch (e) {} }
  function vis(e) { var r = e.getBoundingClientRect(); var s = getComputedStyle(e); return r.height > 2 && r.width > 2 && s.display !== 'none' && s.visibility !== 'hidden' && s.opacity !== '0'; }
  /* مصدر واحد للحالة: البادج نفسه (data-sq) — مفيش أي استنتاج من كلاس الكارت */
  /* العنوان بيتبع حكم الكارت (البادج) — عشان مفيش كارت يقعد تحت عنوان مش بتاعه.
     الترتيب في app.js بيتبع حالة السهم (data-st)، فالمختارين بيطلعوا فوق برضه. */
  function isReady(r) { var b = r.querySelector('.egx-st'); return !!(b && b.getAttribute('data-sq') === 'ready'); }
  function head(kind, txt) {
    var el = document.getElementById('egx-sec-' + kind);
    if (!el) { el = document.createElement('div'); el.id = 'egx-sec-' + kind; el.setAttribute('data-egx-sec', '1'); el.textContent = txt; }
    return el;
  }
  function put(row, kind, txt) {
    if (!row) return;
    if (row.getAttribute('data-egx-h') !== '1') row.setAttribute('data-egx-h', '1');
    var el = head(kind, txt);
    if (el.parentElement !== row) row.insertBefore(el, row.firstChild);
    var other = document.getElementById(kind === 'ready' ? 'egx-sec-watch' : 'egx-sec-ready');
    if (other && other.parentElement === row) other.parentElement.removeChild(other);
  }
  /* الفاصل المنوّر اللي أحمد بيحبه بين القسمين — خط رفيع متوهج مش عنوان */
  function styleDivider() {
    var el = document.getElementById('egx-sec-watch');
    if (!el) return;
    el.textContent = '';
    el.style.setProperty('height', '2px', 'important');
    el.style.setProperty('min-height', '2px', 'important');
    el.style.setProperty('padding', '0', 'important');
    el.style.setProperty('margin', '14px 4px', 'important');
    el.style.setProperty('border', '0', 'important');
    el.style.setProperty('border-radius', '2px', 'important');
    el.style.setProperty('background', 'linear-gradient(90deg,rgba(255,214,10,0) 0%,rgba(255,214,10,.75) 18%,rgba(255,255,255,.95) 50%,rgba(255,214,10,.75) 82%,rgba(255,214,10,0) 100%)', 'important');
    el.style.setProperty('box-shadow', '0 0 10px rgba(255,214,10,.55),0 0 22px rgba(255,214,10,.28)', 'important');
  }
  var busy = false;
  function apply() {
    if (busy) return; busy = true;
    try {
      keepLast();
      try { if (window.__egxOrder) window.__egxOrder(); } catch (e) {}
      var rows = [].slice.call(document.querySelectorAll('.egx-strow')).filter(vis);
      var i, head1 = null, head2 = null;
      /* 4.7.421 (أحمد ٦:٣٣ م): القناص عشرة أسهم، مش قايمة طويلة. أول عشرة بالترتيب الموجود
         (app.js.__egxOrder) هم القناص، والباقي تحت «تحت المراقبة». مفيش تغيير في الترتيب
         ولا في الفلاتر — بس مكان الخط. لو الأقل من عشرة، مفيش عنوان تاني ومفيش حشو. */
      var CAP = 10;
      /* 30 Dec 2026 (أحمد): القناص = العشرة المنشورة في SNIPER_TEN، بنفس ترتيبها — نفس الملف
         اللي صورة القناص اليومية بتقرا منه. لو العشرة مش كلها موجودة في الصفوف، منعملش حاجة
         (بنسيب ترتيب التطبيق) بدل ما نعرض مجموعة غلط. */
      try {
        var _S = window.__EGX_SNAPD || {};
        var _t = (_S.SNIPER_TEN && _S.SNIPER_TEN.rows) || null;
        if (_t && _t.length) {
          var _want = _t.map(function (r) { return String(r.sym || '').toUpperCase(); });
          var _by = {};
          for (i = 0; i < rows.length; i++) {
            var _b = rows[i].querySelector('.t b');
            if (_b) _by[(_b.textContent || '').trim().toUpperCase()] = rows[i];
          }
          var _pick = [], _ok = true;
          for (i = 0; i < _want.length; i++) { if (_by[_want[i]]) _pick.push(_by[_want[i]]); else { _ok = false; break; } }
          if (_ok && _pick.length === _want.length) {
            var _same = true;
            for (i = 0; i < _pick.length; i++) { if (rows[i] !== _pick[i]) { _same = false; break; } }
            /* 30 Dec 2026 10:15pm: تحريك الصفوف في الـDOM كان بيعمل حلقة مع التطبيق — التطبيق
               بيعيد رسم القايمة بترتيبه، وإحنا بنعيد ترتيبها كل ٩٠٠ مللي، فالصفحة بتومض. الترتيب
               يتعمل في البايلد نفسه (السيرفر) مش بحركة في الـDOM. هنا بنسيب ترتيب التطبيق. */
            /* الترتيب مرة واحدة بس: التطبيق بيرسم القايمة مرة، فلو رتّبنا بعدها بيقعد. بنسجّل
               بصمة (أول رمز + عدد الصفوف) وبنعيد الترتيب بس لو القايمة اتبنت من جديد فعلًا —
               كده مفيش ترتيب متكرر ومفيش وميض. */
            var _sig = (_pick.length ? ((_pick[0].querySelector('.t b') || {}).textContent || '') : '') + '|' + rows.length;
            var _doIt = (!_same) && (window.__egxTenSig !== _sig);
            if (_doIt) {
              window.__egxTenSig = _sig;
              var _cont = rows[0].parentElement;
              for (i = _pick.length - 1; i >= 0; i--) { _cont.insertBefore(_pick[i], _cont.firstChild); }
              rows = [].slice.call(document.querySelectorAll('.egx-strow')).filter(vis);
            }
          }
        }
      } catch (e) {}
      if (rows.length) {
        head1 = rows[0];
        head2 = rows.length > CAP ? rows[CAP] : null;
      }
      put(head1, 'ready', 'فرص الدخول');
      put(head2, 'watch', 'تحت المراقبة');
      try { styleDivider(); } catch (e) {}
      /* 30 Dec 2026 (أحمد): تاب القناص عشرة أسهم وبس. الصفوف اللي بعد العاشر بتتشال من العرض
         (display:none، مش من البيانات) وكلها موجودة في تاب السوق بالكامل — مفيش سهم اتشال من
         التطبيق. لو الأقل من عشرة، مفيش حاجة تتشال. */
      /* 30 Dec 2026 9:41pm (أحمد): القناص صفحة واحدة — فرص الدخول فوق، فاصل منوّر، وبعديه
         اللي تحت المراقبة. مفيش صف بيتشال من العرض؛ الترتيب والفواصل بس. */
      for (i = 0; i < rows.length; i++) {
        if (rows[i].style.display === 'none' && rows[i].getAttribute('data-egx-hid') === '1') rows[i].style.display = '';
      }
      var keep = [head1, head2];
      for (i = 0; i < rows.length; i++) {
        if (keep.indexOf(rows[i]) < 0 && rows[i].getAttribute('data-egx-h') === '1') rows[i].removeAttribute('data-egx-h');
      }
      var ids = ['egx-sec-ready', 'egx-sec-watch'];
      for (i = 0; i < ids.length; i++) {
        var e2 = document.getElementById(ids[i]);
        if (e2 && keep.indexOf(e2.parentElement) < 0) e2.parentElement.removeChild(e2);
      }
    } catch (e) {}
    busy = false;
  }
  apply();
  /* 30 Dec 2026 10:26pm: مفيش مؤقّت بيلف. بنشتغل لما القايمة تتغيّر فعلًا (بناء/إضافة صفوف)،
     وبعد ثانية ونص من آخر تغيير — عشان الترتيب يحصل بعد ما صفوف العشرة تتضاف، مرة واحدة. */
  var _t = null;
  function _soon() { if (_t) clearTimeout(_t); _t = setTimeout(function () { _t = null; apply(); }, 1500); }
  try {
    var _host = document.getElementById('egx-states') || document.querySelector('.egx-pane') || document.body;
    new MutationObserver(_soon).observe(_host, { childList: true, subtree: false });
  } catch (e) {}
  _soon();
  setTimeout(apply, 3500);
})();
