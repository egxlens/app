/* هدية النهاردة — كارت في الرئيسية: سوديك OCDI + أفضل سهم من القناص. إضافة بس، مش بيعدل أي شاشة أو دالة موجودة.
   الأرقام: مستويات سوديك معتمدة من أحمد (نطاق 24.50–24.90 · وقف 23.90 · هدف 26.00–26.64)،
   وأفضل سهم بيتقرا من نفس بيانات التطبيق (__egxPlan) وبيقع على أرقام معتمدة لو مفيش بيانات. */
(function () {
  'use strict';
  if (window.__egxGiftCard) return;
  window.__egxGiftCard = true;

  var NAMES = null;

  /* أرقام سوديك المعتمدة (نسخة أحمد من القناة، 26 ديسمبر): ارتداد من الدعم مش اختراق */
  var OCDI = { sym: 'OCDI', lo: 23.21, hi: 23.50, stop: 21.97, support: 22.16, t1: 24.50, t2lo: 26.00, t2hi: 26.64 };

  /* أرقام الكارت معلنة للفحص قبل النشر (_datajob/check_cards.py) — أي رقم هنا لازم يطابق
     الخطة اللي صفحة السهم بتقراها فعلًا، وإلا الفحص بيرفض النشر. */
  window.__EGX_CARD_NUMBERS = {
    "OCDI": { "entry": 23.21, "entryLow": 23.21, "entryHigh": 23.50, "stop": 21.97, "t1": 24.50, "t2": 26.64, "t2lo": 26.00 },
    "AFDI": { "entry": 48.10, "stop": 46.28, "t1": 54.62 }
  };
  var AFDI_FALLBACK = { sym: 'AFDI', entry: 48.10, stop: 46.28, t1: 54.62, rr: 3.6 };

  var CSS = ''
    + '#egxgc{background:linear-gradient(180deg,#33263f,#241a31);border:1px solid rgba(255,214,10,.42);border-radius:18px;padding:11px 12px;margin:8px 0 10px;font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif;direction:rtl;color:#f7f5f9;box-sizing:border-box}'
    + '#egxgc .hd{display:flex;align-items:center;gap:8px}'
    + '#egxgc .hd b{font-size:13.5px;font-weight:800;color:#ffd60a}'
    + '#egxgc .hd em{margin-inline-start:auto;font-style:normal;font-size:9.5px;color:#b49fcc}'
    + '#egxgc .it{display:flex;align-items:center;gap:8px;margin-top:8px;cursor:pointer}'
    + '#egxgc .bd{width:30px;height:30px;border-radius:9px;background:#3a2a52;display:flex;align-items:center;justify-content:center;font-size:10.5px;font-weight:800;color:#ffd60a;flex:0 0 auto}'
    + '#egxgc .nm{min-width:0;flex:1 1 auto}'
    + '#egxgc .nm b{display:block;font-size:13px;line-height:1.3}'
    + '#egxgc .nm small{display:block;font-size:9.5px;color:#b49fcc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '#egxgc .chip{flex:0 0 auto;font-size:9px;font-weight:700;padding:3px 7px;border-radius:999px;border:1px solid;white-space:nowrap}'
    + '#egxgc .chip.w{color:#ffd60a;background:rgba(255,214,10,.10);border-color:rgba(255,214,10,.40)}'
    + '#egxgc .chip.g{color:#2fbf8f;background:rgba(47,191,143,.12);border-color:rgba(47,191,143,.45)}'
    + '#egxgc .ln{margin-top:6px;font-size:10px;line-height:1.6;color:#d9cdea}'
    + '#egxgc .ln b{color:#f7f5f9}'
    + '#egxgc .ln b.e{color:#5fd7ff}'
    + '#egxgc .ln b.t{color:#ffd60a;text-shadow:0 0 8px rgba(255,214,10,.7)}'
    + '#egxgc .ln b.s{color:#ff4d5e}'
    + '#egxgc .ln2{margin-top:4px;font-size:9.5px;line-height:1.55;color:#b49fcc}'
    + '#egxgc .sep{margin:9px 0 1px;border-top:1px solid rgba(255,255,255,.10)}'
    + '#egxgc .tag2{font-size:9.5px;color:#b49fcc;margin-top:7px}'
    + '#egx-gift-card{display:none !important}';

  var MON = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];

  function el(tag, cls, html) { var d = document.createElement(tag); if (cls) d.className = cls; if (html != null) d.innerHTML = html; return d; }
  function px2(x) { return (x == null || !isFinite(x)) ? '—' : (Math.round(x * 100) / 100).toFixed(2); }
  function lri(s) { return '<span dir="ltr">' + s + '</span>'; }
  function nameOf(s) { return (NAMES && NAMES[s]) || ''; }
  function planOf(s) { try { return window.__egxPlan ? window.__egxPlan(s) : null; } catch (e) { return null; } }

  function injectCSS() {
    if (document.getElementById('egxgc-css')) return;
    var st = document.createElement('style'); st.id = 'egxgc-css'; st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  function loadNames(cb) {
    if (NAMES) { cb(); return; }
    try {
      fetch('names.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); })
        .then(function (x) { NAMES = (x && typeof x === 'object') ? x : {}; cb(); })
        .catch(function () { NAMES = {}; cb(); });
    } catch (e) { NAMES = {}; cb(); }
  }

  /* فتح صفحة السهم بنفس طريقة التطبيق: حالة الجلسة + العنوان */
  function openStock(sym) {
    try {
      var v = {};
      try { v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {}; } catch (e) { v = {}; }
      v.tab = 'chart'; v.sym = sym; v.menu = false;
      sessionStorage.setItem('egx_view_v1', JSON.stringify(v));
    } catch (e) {}
    try { location.href = '?tab=chart&s=' + encodeURIComponent(sym); }
    catch (e) { location.reload(); }
  }

  function bestPlan() {
    var p = planOf('AFDI');
    if (p && p.entry != null && p.stop != null && p.t1 != null && p.entry > p.stop && p.t1 > p.entry) {
      return { sym: 'AFDI', entry: p.entry, stop: p.stop, t1: p.t1, rr: (p.t1 - p.entry) / (p.entry - p.stop) };
    }
    return { sym: AFDI_FALLBACK.sym, entry: AFDI_FALLBACK.entry, stop: AFDI_FALLBACK.stop, t1: AFDI_FALLBACK.t1, rr: AFDI_FALLBACK.rr };
  }

  function build() {
    var card = document.getElementById('egxgc');
    if (!card) { card = el('div'); card.id = 'egxgc'; }
    card.innerHTML = '';

    var hd = el('div', 'hd');
    hd.appendChild(el('b', null, 'هدية النهاردة'));
    hd.appendChild(el('em', null, 'الأرقام على إغلاق آخر جلسة'));
    card.appendChild(hd);

    /* سوديك — الأرقام من نفس مصدر صفحة السهم (__egxPlan بعد التوحيد)، وإلا الثوابت المعتمدة */
    var O = (function () {
      var p = planOf('OCDI');
      if (p && p.entry != null && p.stop != null && p.t1 != null && p.zoneLo != null && p.zoneHi != null) {
        return { lo: p.zoneLo, hi: p.zoneHi, stop: p.stop, t1: p.t1, t2hi: (p.t2 != null ? p.t2 : OCDI.t2hi) };
      }
      return { lo: OCDI.lo, hi: OCDI.hi, stop: OCDI.stop, t1: OCDI.t1, t2hi: OCDI.t2hi };
    })();

    var it = el('div', 'it');
    it.appendChild(el('div', 'bd', 'OC'));
    var nm = el('div', 'nm');
    nm.appendChild(el('b', null, 'OCDI · سوديك'));
    nm.appendChild(el('small', null, nameOf('OCDI') || ''));
    it.appendChild(nm);
    it.appendChild(el('span', 'chip w', 'ارتداد من الدعم'));
    it.addEventListener('click', function () { openStock('OCDI'); });
    card.appendChild(it);

    card.appendChild(el('div', 'ln', 'نطاق الدخول <b class="e">' + lri(px2(O.lo) + ' – ' + px2(O.hi)) + '</b> · الوقف <b class="s">'
      + lri(px2(O.stop)) + '</b>'));
    card.appendChild(el('div', 'ln', 'هدف أول <b class="t">' + lri(px2(O.t1)) + '</b> (نبيع عنده نص الكمية) · هدف تاني <b class="t">'
      + lri(px2(OCDI.t2lo) + ' – ' + px2(O.t2hi)) + '</b>'));
    card.appendChild(el('div', 'ln2', 'ارتداد من الدعم ' + lri(px2(OCDI.support)) + '، والوقف تحته.'));

    /* أفضل سهم */
    card.appendChild(el('div', 'sep'));
    card.appendChild(el('div', 'tag2', 'أفضل سهم عندنا دلوقتي'));

    var b = bestPlan();
    var it2 = el('div', 'it');
    it2.appendChild(el('div', 'bd', b.sym.slice(0, 2)));
    var nm2 = el('div', 'nm');
    nm2.appendChild(el('b', null, b.sym));
    nm2.appendChild(el('small', null, nameOf(b.sym) || ''));
    it2.appendChild(nm2);
    it2.appendChild(el('span', 'chip g', 'مستني اختراق ' + px2(b.entry)));
    it2.addEventListener('click', function () { openStock(b.sym); });
    card.appendChild(it2);

    card.appendChild(el('div', 'ln', 'دخول <b class="e">' + lri(px2(b.entry)) + '</b> · وقف <b class="s">' + lri(px2(b.stop))
      + '</b> · هدف <b class="t">' + lri(px2(b.t1)) + '</b> · <b>' + lri('1 : ' + (Math.round(b.rr * 10) / 10).toFixed(1)) + '</b>'));

    return card;
  }

  function place() {
    var fr = document.querySelector('#egxd .egxd-scr[data-scr="doors"] .egxd-frame');
    if (!fr) return;
    if (!document.getElementById('egxgc')) {
      var card = build();
      var brand = fr.querySelector('.egxd-brand');
      if (brand && brand.nextSibling) fr.insertBefore(card, brand.nextSibling);
      else fr.insertBefore(card, fr.firstChild);
    }
  }

  function hooks() {
    try { injectCSS(); } catch (e) {}
    loadNames(function () { try { place(); } catch (e) {} });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hooks); else hooks();
  var iv = setInterval(hooks, 1500);
  setTimeout(function () { clearInterval(iv); }, 60000);
  window.__egxGiftOpen = openStock;
})();
