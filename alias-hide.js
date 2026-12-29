/* إخفاء صفوف البدائل من القوايم — إضافة بحتة، صفر لمس للباكدج.
   البدائل (RUBXR2/CCAPR2/GTWLR1/DEINR1) بتفضل في الأسعار عشان البحث بالكود يلاقيها،
   بس ممنوع تظهر كسهم تاني في أي قايمة. بنقرا اللقطة مرة واحدة ونعرف البدائل منها. */
(function () {
  'use strict';
  var A = null, busy = false;

  function compute(pr) {
    var out = {};
    for (var j in pr) {
      if (j.indexOf('_') >= 0) {
        var n = j.replace(/_/g, '').toUpperCase();
        if (n !== j && pr[n] !== undefined) out[n] = 1;
      }
    }
    return out;
  }

  function load(done) {
    if (A) { done(); return; }
    if (busy) return;
    busy = true;
    fetch('snap.json?ah=1', { cache: 'force-cache' })
      .then(function (r) { return r.json(); })
      .then(function (d) { A = compute((d && d.EGX_SNAPSHOT_PRICES) || {}); busy = false; done(); })
      .catch(function () { busy = false; });
  }

  function hide() {
    var names = Object.keys(A || {});
    if (!names.length) return;
    for (var i = 0; i < names.length; i++) {
      var sym = names[i];
      var leaves = [].slice.call(document.querySelectorAll('b,span,div,i,em'));
      for (var k = 0; k < leaves.length; k++) {
        var el = leaves[k];
        if (el.children.length) continue;
        if ((el.textContent || '').trim() !== sym) continue;
        var row = el;
        for (var d = 0; d < 5 && row && row.parentElement && row.parentElement !== document.body; d++) {
          if (row.parentElement.children.length > 1) break;
          row = row.parentElement;
        }
        if (row && row !== document.body) row.style.display = 'none';
      }
    }
  }

  function tick() { load(function () { try { hide(); } catch (e) {} }); }
  var t = null;
  function later() { clearTimeout(t); t = setTimeout(tick, 300); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tick);
  else tick();
  setInterval(tick, 1500);
  try { new MutationObserver(later).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
})();
