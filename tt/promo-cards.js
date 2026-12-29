/* كروت أحمد المختارة (٢٩ ديسمبر) — إضافة بحتة، مسار تجربة فقط.
   كارت الزهراء المعادي + كارت سوديك، بره قايمة المضاربة، والأرقام من CARDS نفسها. */
(function () {
  'use strict';
  var SYMS = [
    { sym: 'ZMID', name: 'الزهراء المعادي للاستثمار والتعمير', note: '' },
    { sym: 'OCDI', name: 'سوديك — السادس من أكتوبر للتنمية والاستثمار', note: 'شراء دفعة \u0661\u0660\u066A من سيولة الاستثمار واحتفاظ' }
  ];
  var CARDS = null, busy = false;

  function load(cb) {
    if (CARDS) { cb(); return; }
    if (busy) return;
    busy = true;
    fetch('snap.json?pc=1', { cache: 'force-cache' })
      .then(function (r) { return r.json(); })
      .then(function (d) { CARDS = d.CARDS || {}; busy = false; cb(); })
      .catch(function () { busy = false; });
  }

  function fmt(n) {
    if (n == null) return '—';
    var x = Number(n);
    return x.toFixed(2).replace(/0$/, '').replace(/\.$/, '');
  }

  function build() {
    var old = document.getElementById('egx-promo');
    if (old && old.getAttribute('data-k') === 'v1') return;  /* مبني خلاص — مفيش إعادة بناء تخلّي الصفحة تنط */
    if (old) old.remove();
    var wrap = document.createElement('div');
    wrap.id = 'egx-promo';
    wrap.setAttribute('dir', 'rtl');
    wrap.style.cssText = 'margin:14px 12px 6px;display:flex;flex-direction:column;gap:10px';
    var head = document.createElement('div');
    head.textContent = 'مختار النهاردة';
    head.style.cssText = 'font-size:13px;font-weight:800;color:#ffd60a;letter-spacing:.2px';
    wrap.appendChild(head);
    SYMS.forEach(function (s) {
      var c = CARDS[s.sym];
      if (!c || c.ok === false) return;
      var card = document.createElement('div');
      card.style.cssText = 'background:#241a36;border:1px solid #3a2b52;border-radius:16px;padding:14px 14px 12px;color:#f7f5f9';
      var t = document.createElement('div');
      t.textContent = s.name;
      t.style.cssText = 'font-size:14.5px;font-weight:800;line-height:1.6';
      var nums = document.createElement('div');
      nums.textContent = 'السعر ' + fmt(c.e) + ' · دعم ' + fmt(c.s) + ' · مقاومة ' + fmt(c.t1);
      nums.style.cssText = 'font-size:12.5px;color:#b9a9d4;margin-top:6px;line-height:1.8';
      card.appendChild(t);
      if (s.note) {
        var n = document.createElement('div');
        n.textContent = s.note;
        n.style.cssText = 'font-size:13px;font-weight:700;color:#ffd60a;margin-top:8px;line-height:1.8';
        card.appendChild(n);
      }
      card.appendChild(nums);
      wrap.appendChild(card);
    });
    wrap.setAttribute('data-k', 'v1');
    var host = document.querySelector('.egx-pane') || document.body;
    host.insertBefore(wrap, host.firstChild ? host.firstChild.nextSibling : null);
  }

  var t = null;
  function tick() {
    try {
      var v = JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {};
      if (v.tab && v.tab !== 'home') { var o = document.getElementById('egx-promo'); if (o) o.remove(); return; }
    } catch (e) {}
    load(function () { try { build(); } catch (e) {} });
  }
  function later() { clearTimeout(t); t = setTimeout(tick, 400); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', later);
  else later();
  setTimeout(tick, 1500);
  setTimeout(tick, 4000);
  try { new MutationObserver(later).observe(document.body, { childList: true, subtree: true }); } catch (e) {}
})();
