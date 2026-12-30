/* 4.7.406 — القناص: عنوانين ظاهرين (جاهز للدخول / تحت المراقبة) من غير أي تغيير في ترتيب الصفوف.
   إضافة بس: ملف مستقل. العنوان بيتحط جوه الصف نفسه (absolute فوقه) عشان مفيش عقدة جديدة جوه القايمة. */
(function () {
  'use strict';
  if (window.__egxSections) return; window.__egxSections = 1;
  var st = document.createElement('style'); st.id = 'egx-sec-css';
  st.textContent =
    '#egx-sec-ready,#egx-sec-watch{position:absolute!important;right:0!important;left:0!important;top:-38px!important;height:32px!important;box-sizing:border-box!important;' +
    'padding:0 12px!important;border-radius:10px!important;text-align:right!important;direction:rtl!important;pointer-events:none!important;z-index:3!important;' +
    'display:block!important;visibility:visible!important;opacity:1!important;font:900 13px/32px system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif!important}' +
    '#egx-sec-ready{color:#3ddc84!important;background:rgba(61,220,132,.14)!important;border:1px solid rgba(61,220,132,.45)!important}' +
    '#egx-sec-watch{color:#cfc4dd!important;background:rgba(255,255,255,.07)!important;border:1px solid rgba(255,255,255,.18)!important}' +
    '.egx-strow[data-egx-h="1"]{position:relative!important;margin-top:46px!important}';
  document.head.appendChild(st);
  function keepLast() { try { if (document.head.lastElementChild !== st) document.head.appendChild(st); } catch (e) {} }
  function vis(e) { var r = e.getBoundingClientRect(); var s = getComputedStyle(e); return r.height > 2 && r.width > 2 && s.display !== 'none' && s.visibility !== 'hidden' && s.opacity !== '0'; }
  function isReady(r) { var b = r.querySelector('.egx-st'); if (b && b.getAttribute('data-sq') === 'ready') return true; return r.classList.contains('rd') && !r.classList.contains('wait'); }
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
  var busy = false;
  function apply() {
    if (busy) return; busy = true;
    try {
      keepLast();
      var rows = [].slice.call(document.querySelectorAll('.egx-strow')).filter(vis);
      var firstReady = null, firstWatch = null, i, head1 = null, head2 = null;
      /* العناوين بتتحط على أول صف في القايمة وأول صف بيغيّر حالته — من غير أي افتراض عن الترتيب */
      if (rows.length) {
        head1 = rows[0];
        var r0 = isReady(rows[0]);
        for (i = 1; i < rows.length; i++) { if (isReady(rows[i]) !== r0) { head2 = rows[i]; break; } }
        if (r0) { firstReady = head1; firstWatch = head2; } else { firstWatch = head1; firstReady = head2; }
      }
      put(firstReady, 'ready', 'جاهز للدخول');
      put(firstWatch, 'watch', 'تحت المراقبة');
      var keep = [firstReady, firstWatch];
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
  setInterval(apply, 900);
})();
