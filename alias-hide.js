/* إخفاء صفوف البدائل من القوايم — إضافة بحتة، صفر لمس للباكدج.
   البدائل (RUBXR2/CCAPR2/GTWLR1/DEINR1) بتفضل في الأسعار عشان البحث بالكود يلاقيها،
   بس ممنوع تظهر كسهم تاني في أي قايمة (كانت بتظهر مرتين في «أكثر الأسهم ارتفاعًا/انخفاضًا»). */
(function () {
  'use strict';
  function aliases() {
    var S = window.__EGX_SNAPD || {};
    var pr = S.EGX_SNAPSHOT_PRICES || {};
    var out = {};
    for (var k in pr) {
      if (k.indexOf('_') < 0 && pr[k.replace(/[^A-Za-z0-9]/g, '').toUpperCase()] !== undefined) out[k] = 1;
    }
    for (var j in pr) {
      if (j.indexOf('_') >= 0) {
        var n = j.replace(/_/g, '').toUpperCase();
        if (n !== j && pr[n] !== undefined) out[n] = 1;
      }
    }
    return out;
  }

  function hide() {
    var A = aliases();
    var names = Object.keys(A);
    if (!names.length) return;
    var i, el;
    for (i = 0; i < names.length; i++) {
      var sym = names[i];
      var leaves = [].slice.call(document.querySelectorAll('b,span,div'));
      for (var k = 0; k < leaves.length; k++) {
        el = leaves[k];
        if (el.children.length) continue;
        if ((el.textContent || '').trim() !== sym) continue;
        // طلّع لأقرب صف فيه كذا أخ في نفس الأب
        var row = el;
        for (var d = 0; d < 5 && row && row.parentElement && row.parentElement !== document.body; d++) {
          if (row.parentElement.children.length > 1) break;
          row = row.parentElement;
        }
        if (row && row !== document.body && row.style.display !== 'none') row.style.display = 'none';
      }
    }
  }

  var t = null;
  function later() { clearTimeout(t); t = setTimeout(function () { try { hide(); } catch (e) {} }, 300); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', later);
  else later();
  setInterval(function () { try { hide(); } catch (e) {} }, 1500);
  try { new MutationObserver(later).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
})();
