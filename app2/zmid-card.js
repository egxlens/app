/* 4.7.328 — زهراء المعادي (ZMID) في «تحت المراقبة» جوه القناص.
   إضافة بس: ملف مستقل بيضيف كارت واحد بالأرقام المتفق عليها، من غير أي تغيير في منطق الفرز
   ولا في شاشة تانية. بيشتغل بس لما قسم «تحت المراقبة» يكون موجود في شاشة القناص. */
(function () {
  'use strict';
  var SYM = 'ZMID';
  var CARD = { t: 'ارتداد من مستوى', w: 'مفيش مساحة للمقاومة', e: 6.30, g: 6.35, x: 6.096, rr: 0.24 };

  function px(v) {
    if (v == null) return '—';
    var s = v.toFixed(3);
    if (s.slice(-1) === '0' && s.charAt(s.length - 2) !== '.') s = s.slice(0, -1);
    return s;
  }
  function up() { return (CARD.g - CARD.e) / CARD.e * 100; }
  function dn() { return (CARD.e - CARD.x) / CARD.e * 100; }

  function html() {
    return '<div class="egx-strow" data-zmid="1"><div class="t"><b>' + SYM + '</b>'
      + '<span class="egx-cst">' + CARD.t + '</span>'
      + '<span class="egx-st wait">مستني سعر أحسن</span></div>'
      + '<div class="egx-why">' + CARD.w + '</div>'
      + '<div class="n"><span>دخول <b>' + px(CARD.e) + '</b></span>'
      + '<span>هدف 1 <b>' + px(CARD.g) + '</b></span>'
      + '<span>وقف <b>' + px(CARD.x) + '</b></span></div>'
      + '<div class="egx-rr">ربح متوقع <b>' + up().toFixed(1) + '٪</b> · خسارة متوقعة <b>'
      + dn().toFixed(1) + '٪</b> · العائد/المخاطرة <b>' + CARD.rr.toFixed(2) + '</b></div></div>';
  }

  function paint() {
    if (document.querySelector('.egx-strow[data-zmid]')) return;
    var hdr = null, secs = document.querySelectorAll('.egx-stsec');
    for (var i = 0; i < secs.length; i++) {
      if (/تحت المراقبة\s*—\s*الإعداد كامل/.test(secs[i].textContent || '')) { hdr = secs[i]; break; }
    }
    if (!hdr || !hdr.parentNode) return;
    var next = hdr.nextSibling, stop = null;
    while (next) {
      if (next.nodeType === 1 && next.classList && next.classList.contains('egx-stsec')) { stop = next; break; }
      next = next.nextSibling;
    }
    var wrap = document.createElement('div');
    wrap.innerHTML = html();
    var card = wrap.firstChild;
    if (stop) hdr.parentNode.insertBefore(card, stop); else hdr.parentNode.appendChild(card);
    var em = hdr.querySelector('em');
    if (em && !hdr.getAttribute('data-zmid-c')) {
      var m = /(\d+)/.exec(em.textContent || '');
      if (m) em.textContent = em.textContent.replace(m[1], String(parseInt(m[1], 10) + 1));
      hdr.setAttribute('data-zmid-c', '1');
    }
  }

  function boot() {
    try {
      var mo = new MutationObserver(function () { paint(); });
      mo.observe(document.body, { childList: true, subtree: true });
    } catch (e) {}
    setTimeout(paint, 800); setTimeout(paint, 2500); setTimeout(paint, 5000);
    paint();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
