/* الجلسات الخمسة على صفحة السهم — إضافة بس: مفيش تعديل على أي شاشة أو دالة موجودة.
   الأرقام كلها من sessions-all.json (بيتبني بـ_datajob/make_sessions_all.py من bars.json
   و history/sessions)، والشريط ما بيحسبش أي حاجة بنفسه. */
(function () {
  'use strict';
  if (window.__egxSess) return;
  window.__egxSess = true;

  var DATA = null, LOADING = false, LASTKEY = '';
  var MON = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];

  function arDate(iso) {
    var p = String(iso || '').split('-');
    if (p.length < 3) return iso || '';
    return Number(p[2]) + ' ' + MON[Number(p[1]) - 1];
  }
  function px(v) {
    if (v == null || v === '') return '—';
    var n = Number(v);
    if (!isFinite(n)) return '—';
    // تقريب لنصين عشريين زي كروت التطبيق (48.745 → 48.75)، وبعدها نشيل الأصفار الزايدة
    var dp = n >= 1 ? 2 : 3;
    var f = Math.pow(10, dp);
    var r = Math.round(n * f) / f;
    var out = r.toFixed(dp).replace(/\.?0+$/, '');
    return out === '' || out === '-' ? '0' : out;
  }
  function curSym() {
    var m = /[?&]s=([A-Za-z0-9._]+)/.exec(location.search || '');
    return m ? m[1].toUpperCase() : null;
  }
  function css() {
    if (document.getElementById('egxss-css')) return;
    var s = document.createElement('style');
    s.id = 'egxss-css';
    s.textContent = ''
      + 'body #egxNear{margin:8px 2px 0;font-size:11px;color:#a99bc4}'
      + 'body #egxSess{margin:12px 0 4px;border:1px solid rgba(255,255,255,.10);border-radius:16px;background:#150f22;overflow:hidden;direction:rtl}'
      + 'body #egxSess .ss-h{display:flex;align-items:center;gap:8px;padding:10px 12px;background:rgba(255,255,255,.04);border-bottom:1px solid rgba(255,255,255,.07)}'
      + 'body #egxSess .ss-h b{font-size:13.5px;font-weight:800;color:#ffd84a}'
      + 'body #egxSess .ss-h em{font-style:normal;font-size:10.5px;color:#b9a9d6;margin-inline-start:auto}'
      + 'body #egxSess .ss-r{padding:9px 12px;border-top:1px solid rgba(255,255,255,.06)}'
      + 'body #egxSess .ss-r:first-of-type{border-top:0}'
      + 'body #egxSess .ss-d{display:flex;align-items:baseline;gap:8px;font-size:12.5px;font-weight:800}'
      + 'body #egxSess .ss-d span{font-weight:700;color:#ded4f2}'
      + 'body #egxSess .ss-v{display:flex;flex-wrap:wrap;gap:6px;margin-top:5px;font-size:11px;color:#ded4f2}'
      + 'body #egxSess .ss-v span{background:rgba(255,255,255,.06);border-radius:9px;padding:3px 8px}'
      + 'body #egxSess .ss-w{margin-top:5px;font-size:10.5px;color:#a99bc4;line-height:1.5}'
      + 'body #egxSess .ss-p{color:#9fe0b0}'
      + 'body #egxSess .ss-note{padding:8px 12px;font-size:10.5px;color:#a99bc4;border-top:1px solid rgba(255,255,255,.06)}';
    document.head.appendChild(s);
  }
  function load(cb) {
    if (DATA) return cb(DATA);
    if (LOADING) return;
    LOADING = true;
    fetch('../sessions-all.json?x=' + Date.now())
      .then(function (r) { return r.json(); })
      .then(function (d) { DATA = d; LOADING = false; cb(d); })
      .catch(function () { LOADING = false; });
  }
  function build(sym, recs) {
    var box = document.createElement('div');
    box.id = 'egxSess';
    var h = '<div class="ss-h"><b>الجلسات الخمسة</b><em>' + sym + '</em></div>';
    recs.forEach(function (r) {
      var line = '<div class="ss-r"><div class="ss-d">' + arDate(r.d) + ' <span>قفل ' + px(r.c) + '</span></div>';
      line += '<div class="ss-v"><span>دعم ' + px(r.sup) + '</span><span>مقاومة ' + px(r.res) + '</span>';
      if (r.p) {
        line += '<span class="ss-p">دخول ' + px(r.e) + '</span><span class="ss-p">هدف ' + px(r.t1) + '</span>';
      }
      line += '</div>';
      if (!r.p) line += '<div class="ss-w">' + (r.w || 'مفيش خطة') + '</div>';
      line += '</div>';
      h += line;
    });
    h += '<div class="ss-note">الأرقام من شموع الجلسة نفسها. الخطة بتتنشر لما قواعد الكورس تتحقق، ولو مااتحققتش بيظهر السبب.</div>';
    box.innerHTML = h;
    return box;
  }

  /* سطر «مقاومة قريبة» تحت مستويات الخطة: رقم ومسمّى بس، من CARDS[sym].near */
  function nearLine(sym, plan) {
    var old = document.getElementById('egxNear');
    if (old) old.remove();
    var host = plan;
    if (!host) {
      // سهم من غير خطة: السطر يتحط جنب رسالة «مفيش خطة» نفسها
      var cands = document.querySelectorAll('div,p,span');
      var best = 1e9;
      for (var i = 0; i < cands.length; i++) {
        var tx = (cands[i].textContent || '').trim();
        // أصغر عنصر بيبدأ بالرسالة = الرسالة نفسها، والسطر يتحط تحتها على طول
        if (tx.indexOf('مفيش خطة') === 0 && tx.length < best) { best = tx.length; host = cands[i]; }
      }
    }
    if (!host) host = document.querySelector('.egx-pane');
    if (!host || !host.parentElement) return;
    var snap = window.__EGX_SNAPD || null;
    var c = snap && snap.CARDS ? snap.CARDS[sym] : null;
    if (!c) {
      // التطبيق ممكن يكون لسه ما حمّلش اللقطة: بنجيبها مرة وندخل تاني
      if (!window.__egxSnapFetch) {
        window.__egxSnapFetch = fetch('../snap.json?x=' + Date.now()).then(function (r) { return r.json(); })
          .then(function (d) { window.__EGX_SNAPD = window.__EGX_SNAPD || d; setTimeout(function () { LASTKEY = ''; mount(); }, 50); })
          .catch(function () {});
      }
      return;
    }
    if (!c.near) return;
    var el = document.createElement('div');
    el.id = 'egxNear';
    el.textContent = 'مقاومة قريبة: ' + px(c.near);
    if (plan) plan.parentElement.insertBefore(el, plan.nextSibling);
    else host.parentElement.insertBefore(el, host.nextSibling);
  }

  function mount() {
    var sym = curSym();
    if (!sym) { var old = document.getElementById('egxSess'); if (old) old.remove(); LASTKEY = ''; return; }
    // الخطة بتظهر في أكتر من بانة (التبويبات): نختار اللي ظاهر فعلًا
    var plans = [].slice.call(document.querySelectorAll('.egx-cplan'));
    var plan = null;
    for (var i = 0; i < plans.length; i++) {
      var r = plans[i].getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && plans[i].offsetParent !== null) plan = plans[i];
    }
    if (!plan && plans.length) plan = plans[plans.length - 1];
    if (!plan) {
      // سهم من غير خطة: سطر «مقاومة قريبة» لو موجود، والشريط تحته
      load(function (d) {
        var recs = (d && d.syms && d.syms[sym]) || [];
        if (!recs.length) return;
        if (document.getElementById('egxSess') && LASTKEY === sym) return;
        nearLine(sym, null);
        css();
        var el = build(sym, recs);
        var nearEl = document.getElementById('egxNear');
        var pane = document.querySelector('.egx-pane');
        if (nearEl) nearEl.parentElement.insertBefore(el, nearEl.nextSibling);
        else if (pane && pane.parentElement) pane.parentElement.insertBefore(el, pane.nextSibling);
        LASTKEY = sym;
      });
      return;
    }
    if (!plan.parentElement) return;
    if (document.getElementById('egxSess') && LASTKEY === sym) return;
    load(function (d) {
      var recs = (d && d.syms && d.syms[sym]) || [];
      if (!recs.length) return;
      var old = document.getElementById('egxSess');
      if (old) old.remove();
      css();
      nearLine(sym, plan);
      var el = build(sym, recs);
      var nearEl = document.getElementById('egxNear');
      // الشريط يتزحزح تحت سطر «مقاومة قريبة» عشان السطر يفضل ملزوق في المستويات
      plan.parentElement.insertBefore(el, nearEl ? nearEl.nextSibling : plan.nextSibling);
      LASTKEY = sym;
    });
  }

  /* ── أسهم واقفة: اللي عليهم كارت وملهومش خطة منشورة، وسبب الوقفة ── */
  function standingBtn() {
    var states = document.getElementById('egx-states');
    if (!states || !states.parentNode) return;
    if (document.getElementById('egxStandingBtn')) return;
    var b = document.createElement('button');
    b.type = 'button';
    b.id = 'egxStandingBtn';
    b.innerHTML = '<span>أسهم واقفة</span><em>ملهاش خطة ›</em>';
    b.addEventListener('click', function (e) { e.stopPropagation(); openStanding(); });
    states.parentNode.insertBefore(b, states);
  }
  function lastRecs(d) {
    var sess = (d.sessions || []).slice(-1)[0];
    var out = [];
    var cards = (window.__EGX_SNAPD && window.__EGX_SNAPD.CARDS) || {};
    Object.keys(d.syms || {}).forEach(function (k) {
      var recs = d.syms[k] || [];
      var r = null;
      for (var i = recs.length - 1; i >= 0; i--) { if (recs[i].d === sess) { r = recs[i]; break; } }
      if (!r || r.p) return;
      if (!cards[k]) return;
      out.push({ sym: k, r: r });
    });
    out.sort(function (a, b) { return (b.r.c || 0) - (a.r.c || 0); });
    return { sess: sess, rows: out };
  }
  function openStanding() {
    load(function (d) {
      var pg = document.getElementById('egxStanding');
      if (!pg) {
        pg = document.createElement('div');
        pg.id = 'egxStanding';
        pg.innerHTML = '<div class="ss2-h"><button type="button" class="ss2-back">← رجوع</button><b>أسهم واقفة</b></div><div class="ss2-body"></div>';
        document.body.appendChild(pg);
        pg.querySelector('.ss2-back').addEventListener('click', function (e) { e.stopPropagation(); pg.classList.remove('on'); });
      }
      var info = lastRecs(d);
      var h = '<div class="ss2-note">' + info.rows.length + ' سهم عليهم كارت في التطبيق وملهومش خطة منشورة في جلسة ' + arDate(info.sess) + '. السبب بالسطر — مفيش رقم محسوب هنا.</div>';
      h += info.rows.map(function (x) {
        return '<div class="ss2-r"><div class="ss2-t"><b>' + x.sym + '</b><span>قفل ' + px(x.r.c) + '</span></div>'
          + '<div class="ss2-v"><span>دعم ' + px(x.r.sup) + '</span><span>مقاومة ' + px(x.r.res) + '</span></div>'
          + '<div class="ss2-w">' + (x.r.w || 'مفيش خطة') + '</div></div>';
      }).join('');
      pg.querySelector('.ss2-body').innerHTML = h;
      pg.classList.add('on');
      pg.scrollTop = 0;
    });
  }
  function css2() {
    if (document.getElementById('egxss2-css')) return;
    var s = document.createElement('style');
    s.id = 'egxss2-css';
    s.textContent = ''
      + 'body #egxStanding{position:fixed;inset:0;z-index:2147483000;background:#0d0a14;color:#f2eefb;display:none;overflow:auto;padding:0 14px 90px;direction:rtl;font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif}'
      + 'body #egxStanding.on{display:block}'
      + 'body #egxStanding .ss2-h{position:sticky;top:0;z-index:3;display:flex;align-items:center;gap:10px;margin:0 -14px 10px;padding:calc(10px + env(safe-area-inset-top,0px)) 14px 10px;background:#160f24;border-bottom:1px solid rgba(255,255,255,.1)}'
      + 'body #egxStanding .ss2-back{all:unset;cursor:pointer;font-size:13px;font-weight:800;color:#c9b6ff;padding:6px 10px;border-radius:10px;background:rgba(255,255,255,.06)}'
      + 'body #egxStanding .ss2-h b{font-size:15px;font-weight:800}'
      + 'body #egxStanding .ss2-note{margin:6px 0 12px;font-size:11.5px;color:#a99bc4;line-height:1.6}'
      + 'body #egxStanding .ss2-r{padding:9px 12px;margin:0 0 8px;border:1px solid rgba(255,255,255,.10);border-radius:14px;background:#150f22}'
      + 'body #egxStanding .ss2-t{display:flex;align-items:baseline;gap:8px;font-size:13px;font-weight:800}'
      + 'body #egxStanding .ss2-t span{font-size:11.5px;font-weight:700;color:#ded4f2}'
      + 'body #egxStanding .ss2-v{display:flex;gap:6px;margin-top:5px;font-size:11px;color:#ded4f2}'
      + 'body #egxStanding .ss2-v span{background:rgba(255,255,255,.06);border-radius:9px;padding:3px 8px}'
      + 'body #egxStanding .ss2-w{margin-top:5px;font-size:10.5px;color:#a99bc4;line-height:1.5}';
    document.head.appendChild(s);
  }

  setInterval(function () { css2(); standingBtn(); }, 1200);
  setInterval(mount, 1200);
  document.addEventListener('DOMContentLoaded', mount);
  window.addEventListener('popstate', function () { LASTKEY = ''; mount(); });
})();
