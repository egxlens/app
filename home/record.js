/* السجل العلني — كل فرصة نزلت على التطبيق ونتيجتها، من نفس السجلات. إضافة بس، مش بيعدل أي شاشة أو دالة موجودة.
   البيانات من record.json (نفس قاعدة trades.py/ledger_replay): من الدخول للخروج أو الوقف، من غير عمولات. */
(function () {
  'use strict';
  if (window.__egxRecord) return;
  window.__egxRecord = true;

  var D = null, root = null, view = 'closed';

  var CSS = ''
    + '#egxrc{position:fixed;inset:0;z-index:100006;display:none;background:radial-gradient(120% 60% at 50% 0%,#2a1b3d 0%,#1b1226 45%,#150e1f 100%);overflow-y:auto;-webkit-overflow-scrolling:touch;font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif;direction:rtl;color:#f7f5f9}'
    + '#egxrc.on{display:block}'
    + '#egxrc .wrap{padding:14px 14px 30px;display:flex;flex-direction:column;gap:12px;min-height:100%;box-sizing:border-box}'
    + '#egxrc .top{display:flex;align-items:center;gap:9px}'
    + '#egxrc .top h1{font-size:16px;margin:0;font-weight:800}'
    + '#egxrc .bk{width:30px;height:30px;border-radius:50%;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.10);display:flex;align-items:center;justify-content:center;font-size:15px;color:#d5cbe1;cursor:pointer;flex:0 0 auto}'
    + '#egxrc .card{background:linear-gradient(180deg,#2d223a,#241a31);border:1px solid rgba(255,255,255,.07);border-radius:20px;padding:14px}'
    + '#egxrc .card.gold{border-color:rgba(255,214,10,.32)}'
    + '#egxrc .lbl{font-size:11px;color:#b49fcc;margin:0 0 9px}'
    + '#egxrc .sum{display:grid;grid-template-columns:1fr 1fr;gap:8px}'
    + '#egxrc .sum div{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);border-radius:14px;padding:9px 11px}'
    + '#egxrc .sum span{display:block;font-size:10.5px;color:#b49fcc;margin-bottom:3px}'
    + '#egxrc .sum b{font-size:16px;direction:ltr;display:inline-block}'
    + '#egxrc .mini{margin-top:9px;font-size:10.5px;color:#b49fcc;line-height:1.7}'
    + '#egxrc .note{font-size:10.5px;color:#b49fcc;line-height:1.7}'
    + '#egxrc .note b{color:#e8e2f2}'
    + '#egxrc .card.pre{border-color:rgba(255,214,10,.45);background:linear-gradient(180deg,#33263f,#281d35)}'
    + '#egxrc .card.pre b.h{display:block;font-size:13px;color:#ffd60a;margin-bottom:6px}'
    + '#egxrc .card.pre p{margin:0;font-size:11px;line-height:1.75;color:#e8e2f2}'
    + '#egxrc .card.pre small{display:block;margin-top:7px;font-size:10.5px;color:#b49fcc}'
    + '#egxrc .tabs{display:flex;gap:7px}'
    + '#egxrc .tab{flex:1 1 0;text-align:center;font-family:inherit;font-size:11.5px;font-weight:700;color:#d5cbe1;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.09);border-radius:999px;padding:7px 4px;cursor:pointer}'
    + '#egxrc .tab.on{color:#1b1226;background:#ffd60a;border-color:#ffd60a}'
    + '#egxrc .r{display:flex;align-items:center;gap:9px;background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.06);border-radius:15px;padding:10px 11px}'
    + '#egxrc .r+.r{margin-top:7px}'
    + '#egxrc .r .bd{width:32px;height:32px;border-radius:10px;background:#3a2a52;display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;color:#ffd60a;flex:0 0 auto}'
    + '#egxrc .r .nm{min-width:0;flex:1 1 auto}'
    + '#egxrc .r .nm b{display:block;font-size:13px;line-height:1.35}'
    + '#egxrc .r .nm small{display:block;font-size:10px;color:#b49fcc;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
    + '#egxrc .r .nm i{display:block;font-style:normal;font-size:10px;color:#8f7fa8;margin-top:2px;direction:rtl;text-align:right}'
    + '#egxrc .r .v{flex:0 0 auto;text-align:left;direction:ltr}'
    + '#egxrc .r .v b{display:block;font-size:13.5px}'
    + '#egxrc .r .v small{display:block;font-size:10px;color:#b49fcc}'
    + '#egxrc .g{color:#2fbf8f}#egxrc .r2{color:#ff6b6b}#egxrc .y{color:#ffd60a}#egxrc .n{color:#b49fcc}'
    + '#egxrc .chip{font-size:10px;font-weight:700;padding:3px 8px;border-radius:999px;border:1px solid;white-space:nowrap}'
    + '#egxrc .chip.win{color:#2fbf8f;background:rgba(47,191,143,.12);border-color:rgba(47,191,143,.45)}'
    + '#egxrc .chip.loss{color:#ff6b6b;background:rgba(255,107,107,.12);border-color:rgba(255,107,107,.42)}'
    + '#egxrc .chip.rej{color:#b49fcc;background:rgba(255,255,255,.05);border-color:rgba(255,255,255,.14)}'
    + '#egxrc .chip.open{color:#ffd60a;background:rgba(255,214,10,.10);border-color:rgba(255,214,10,.38)}'
    + '#egxrc .empty{font-size:12px;color:#b49fcc;text-align:center;padding:18px 6px}'
    + '#egxrc .foot{font-size:10px;color:#8f7fa8;text-align:center;margin-top:auto;line-height:1.7}'
    + '#egxrc-ent{margin:2px 0 0;display:flex;align-items:center;gap:10px;background:linear-gradient(180deg,#3a2a52,#2d223a);border:1px solid rgba(255,214,10,.30);border-radius:18px;padding:12px 13px;cursor:pointer;font-family:inherit;direction:rtl;box-sizing:border-box;width:100%;text-align:right}'
    + '#egxrc-ent .ic{width:34px;height:34px;border-radius:11px;background:rgba(255,214,10,.14);display:flex;align-items:center;justify-content:center;color:#ffd60a;font-size:16px;flex:0 0 auto}'
    + '#egxrc-ent .tx{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1 1 auto}'
    + '#egxrc-ent .tx b{display:block;font-size:13.5px;line-height:1.45;color:#f7f5f9;font-weight:700}'
    + '#egxrc-ent .tx small{display:block;font-size:10.5px;line-height:1.4;color:#b49fcc;font-weight:400;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}';

  var MON = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];

  function el(tag, cls, html) { var d = document.createElement(tag); if (cls) d.className = cls; if (html != null) d.innerHTML = html; return d; }
  function px2(x) { return (x == null || !isFinite(x)) ? '—' : (Math.round(x * 100) / 100).toFixed(2); }
  function pct(x) { if (x == null || !isFinite(x)) return '—'; var v = Math.round(x * 10) / 10; if (v === 0) return '0.0%'; return (v > 0 ? '+' : '') + v.toFixed(1) + '%'; }
  function cls(x) { if (x == null || !isFinite(x)) return 'n'; var v = Math.round(x * 10) / 10; return v > 0 ? 'g' : (v < 0 ? 'r2' : 'n'); }
  function dmy(s) { if (!s) return ''; var p = String(s).slice(0, 10).split('-'); if (p.length < 3) return s; var d = parseInt(p[2], 10), m = parseInt(p[1], 10) - 1; return d + ' ' + (MON[m] || '') ; }
  function num(n) { return (n == null) ? '—' : String(n); }

  function injectCSS() {
    if (document.getElementById('egxrc-css')) return;
    var st = document.createElement('style'); st.id = 'egxrc-css'; st.textContent = CSS;
    (document.head || document.documentElement).appendChild(st);
  }

  function data(cb) {
    if (D) { cb(D); return; }
    if (window.__EGX_REC) { D = window.__EGX_REC; cb(D); return; }
    try {
      fetch('../record.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.json(); })
        .then(function (x) { D = x; cb(D); }).catch(function () { cb(null); });
    } catch (e) { cb(null); }
  }

  function build() {
    if (root) return root;
    root = el('div'); root.id = 'egxrc';
    document.body.appendChild(root);
    return root;
  }

  function open() {
    build(); root.classList.add('on');
    render();
  }
  function close() { if (root) root.classList.remove('on'); }

  function render() {
    var wrap = el('div', 'wrap'); root.innerHTML = ''; root.appendChild(wrap);

    var top = el('div', 'top');
    var bk = el('div', 'bk', '›');
    bk.addEventListener('click', close);
    top.appendChild(bk);
    top.appendChild(el('h1', null, 'السجل العلني'));
    wrap.appendChild(top);

    data(function (d) {
      if (!d || !d.summary) {
        wrap.appendChild(el('div', 'card', '<div class="note">السجل مش محمّل دلوقتي. جرّب تفتحه تاني.</div>'));
        return;
      }
      var s = d.summary;

      var CORR = d.corrected || '2026-12-24';
      var post = (d.rows || []).filter(function (r) { return String(r.date) >= CORR && (r.status === 'win' || r.status === 'loss'); });

      var pre = el('div', 'card pre');
      pre.appendChild(el('b', 'h', 'الفترة اللي تحت دي قبل التصحيح'));
      pre.appendChild(el('p', null, 'الأرقام دي من ' + dmy(d.from) + ' لـ ' + dmy(d.to) + ' 2026 — قبل ما المحرك يتعاد بناؤه. '
        + 'السجل الجديد بيبدأ من ' + dmy(CORR) + ' ويكمّل، والقديم بيفضل هنا زي ما هو: مش بيتشال ولا بيتخبّى.'));
      pre.appendChild(el('small', null, post.length
        ? ('بعد التصحيح لحد دلوقتي: ' + post.length + ' صفقة مقفولة')
        : 'بعد التصحيح لحد دلوقتي: لسه مفيش صفقة مقفولة'));
      wrap.appendChild(pre);

      var c1 = el('div', 'card gold');
      c1.appendChild(el('div', 'lbl', 'النتيجة من أول ما بدأنا نسجّل (قبل التصحيح)'));
      var g = el('div', 'sum');
      g.appendChild(cell('صفقات مقفولة', num(s.n), ''));
      g.appendChild(cell('الصافي', pct(s.net), cls(s.net)));
      g.appendChild(cell('رابحة', num(s.wins), 'g'));
      g.appendChild(cell('خاسرة', num(s.losses), 'r2'));
      c1.appendChild(g);
      c1.appendChild(el('div', 'mini', 'مرفوضة (السعر ما لمسش الدخول): ' + num(s.rejected) + ' · لسه مفتوحة: ' + num(s.open)));
      wrap.appendChild(c1);

      var c2 = el('div', 'card');
      c2.appendChild(el('div', 'lbl', 'إزاي بنحسب'));
      c2.appendChild(el('div', 'note', 'النسبة من الدخول للخروج أو الوقف، <b>من غير عمولات</b>. الصفقة اللي تضرب الوقف بتتحسب خسارة. الصافي مجموع نسب الصفقات المقفولة، مش نسبة مركّبة.'));
      c2.appendChild(el('div', 'note', 'السجل بيبدأ من <b>' + dmy(d.from) + ' 2026</b> (' + num(d.sessions) + ' جلسة). مفيش سجلات قبل كده، ومش بنخمّم اللي مش موجود.'));
      wrap.appendChild(c2);

      var rows = (d.rows || []);
      var closed = rows.filter(function (r) { return r.status === 'win' || r.status === 'loss'; });
      var rej = rows.filter(function (r) { return r.status === 'rejected'; });
      var openr = rows.filter(function (r) { return r.status === 'open'; });

      var tabs = el('div', 'tabs');
      [['closed', 'مقفولة ' + closed.length], ['rejected', 'مرفوضة ' + rej.length], ['open', 'مفتوحة ' + openr.length]].forEach(function (t) {
        var b = el('button', 'tab' + (view === t[0] ? ' on' : ''), t[1]);
        b.type = 'button';
        b.addEventListener('click', function () { view = t[0]; render(); });
        tabs.appendChild(b);
      });
      wrap.appendChild(tabs);

      var list = el('div');
      var src = view === 'closed' ? closed : (view === 'rejected' ? rej : openr);
      src.sort(function (a, b) { return String(b.end || b.date).localeCompare(String(a.end || a.date)); });
      if (!src.length) list.appendChild(el('div', 'empty', 'مفيش صفوف في الجزء ده.'));
      for (var i = 0; i < src.length; i++) list.appendChild(rowOf(src[i]));
      wrap.appendChild(list);

      wrap.appendChild(el('div', 'foot', 'كل رقم هنا من سجلات التطبيق نفسها · تعليمي، مش توصية'));
    });
  }

  function cell(label, val, k) {
    var d = el('div'); d.appendChild(el('span', null, label));
    d.appendChild(el('b', k || '', val)); return d;
  }

  function rowOf(r) {
    var row = el('div', 'r');
    row.appendChild(el('div', 'bd', r.sym.slice(0, 2)));
    var nm = el('div', 'nm');
    nm.appendChild(el('b', null, r.sym));
    nm.appendChild(el('small', null, r.name || ''));
    var line;
    function L(v) { return '<span dir="ltr">' + v + '</span>'; }
    if (r.status === 'win' || r.status === 'loss') line = 'دخول ' + L(px2(r.entry)) + ' · خروج ' + L(px2(r.exit)) + ' · ' + dmy(r.end || r.date);
    else if (r.status === 'rejected') line = 'دخول ' + L(px2(r.entry)) + ' مااتلمسش · ' + dmy(r.end || r.date);
    else line = 'دخول ' + L(px2(r.entry)) + ' · وقف ' + L(px2(r.stop)) + ' · ' + dmy(r.date);
    nm.appendChild(el('i', null, line));
    row.appendChild(nm);

    var v = el('div', 'v');
    if (r.status === 'win' || r.status === 'loss') {
      v.appendChild(el('b', cls(r.pct), pct(r.pct)));
      v.appendChild(el('small', null, r.status === 'win' ? 'ربح' : 'خسارة'));
    } else if (r.status === 'rejected') {
      v.appendChild(el('span', 'chip rej', 'مرفوضة'));
    } else {
      v.appendChild(el('span', 'chip open', 'مفتوحة'));
    }
    row.appendChild(v);
    return row;
  }

  /* ---------- مدخل ---------- */
  function entry() {
    var fr = document.querySelector('#egxd .egxd-scr[data-scr="doors"] .egxd-frame');
    if (!fr || document.getElementById('egxrc-ent')) return;
    var b = el('div'); b.id = 'egxrc-ent';
    b.appendChild(el('span', 'ic', '▤'));
    var tx = el('div', 'tx');
    tx.appendChild(el('b', null, 'السجل العلني'));
    tx.appendChild(el('small', null, 'كل فرصة نزلت ونتيجتها — من غير تجميل'));
    b.appendChild(tx);
    b.addEventListener('click', function () { open(); });
    var foot = fr.querySelector('.egxd-foot');
    if (foot) fr.insertBefore(b, foot); else fr.appendChild(b);
  }

  function hooks() {
    try { injectCSS(); } catch (e) {}
    try { entry(); } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hooks); else hooks();
  var iv = setInterval(hooks, 1500);
  setTimeout(function () { clearInterval(iv); }, 60000);
  window.__egxRecordOpen = open;
})();
