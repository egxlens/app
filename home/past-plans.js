/* خطط الأيام اللي فاتت — شاشة واحدة في القناص: آخر ٥ جلسات، والأفكار اللي السعر دخلها فعلًا بس.
   إضافة بس: مفيش تعديل على أي شاشة أو دالة موجودة. الأرقام كلها من past-plans.json
   (بيتبني بـ_datajob/make_past_plans.py من history/sessions + bars.json)، والشاشة ما بتحسبش حاجة. */
(function () {
  'use strict';
  if (window.__egxPastPlans) return;
  window.__egxPastPlans = true;

  var DATA = null, PAGE = null, MOUNTED = false;

  var MON = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  function arDate(iso) {
    var p = String(iso || '').split('-');
    if (p.length < 3) return iso || '';
    return Number(p[2]) + ' ' + MON[Number(p[1]) - 1];
  }
  function arShort(iso) {
    var p = String(iso || '').split('-');
    if (p.length < 3) return iso || '';
    return Number(p[2]) + '/' + Number(p[1]);
  }
  function px(v) {
    if (v == null) return '—';
    var n = Number(v);
    if (!isFinite(n)) return '—';
    return (n >= 1 ? n.toFixed(2) : n.toFixed(3)).replace(/\.?0+$/, function (m) { return m.indexOf('.') === 0 ? '' : m; });
  }
  function pct(v) {
    if (v == null) return '—';
    var n = Number(v);
    return (n > 0 ? '+' : '') + n.toFixed(2) + '%';
  }
  var OUT = {
    target: { t: 'لمس الهدف', c: '#9fe0b0' },
    stop: { t: 'ضرب الوقف', c: '#ff9c9c' },
    open: { t: 'لسه مفتوحة', c: '#ffd84a' }
  };

  function injectCSS() {
    if (document.getElementById('egxpp-css')) return;
    var s = document.createElement('style');
    s.id = 'egxpp-css';
    s.textContent = ''
      + '#egxPastPlans{position:fixed;inset:0;z-index:2147483000;background:#0d0a14;color:#f2eefb;display:none;overflow:auto;padding:0 14px 90px;direction:rtl;font-family:"Cairo",-apple-system,"Segoe UI",Tahoma,sans-serif}'
      + '#egxPastPlans.on{display:block}'
      + '#egxPastPlans .pp-h{position:sticky;top:0;z-index:3;display:flex;align-items:center;gap:10px;margin:0 -14px 10px;padding:calc(10px + env(safe-area-inset-top,0px)) 14px 10px;background:#160f24;border-bottom:1px solid rgba(255,255,255,.1)}'
      + '#egxPastPlans .pp-back{all:unset;cursor:pointer;font-size:13px;font-weight:800;color:#c9b6ff;padding:6px 10px;border-radius:10px;background:rgba(255,255,255,.06)}'
      + '#egxPastPlans .pp-h b{font-size:15px;font-weight:800}'
      + '#egxPastPlans .pp-note{margin:6px 0 12px;font-size:11.5px;color:#a99bc4;line-height:1.5}'
      + '#egxPastPlans .pp-s{margin:0 0 14px;border:1px solid rgba(255,255,255,.1);border-radius:16px;background:#150f22;overflow:hidden}'
      + '#egxPastPlans .pp-sh{display:flex;align-items:center;gap:8px;padding:10px 12px;background:rgba(255,255,255,.04);border-bottom:1px solid rgba(255,255,255,.07)}'
      + '#egxPastPlans .pp-sh b{font-size:13.5px;font-weight:800;color:#ffd84a}'
      + '#egxPastPlans .pp-sh em{font-style:normal;font-size:11px;color:#b9a9d6;margin-inline-start:auto}'
      + '#egxPastPlans .pp-r{padding:10px 12px;border-top:1px solid rgba(255,255,255,.06)}'
      + '#egxPastPlans .pp-r:first-of-type{border-top:0}'
      + '#egxPastPlans .pp-t{display:flex;align-items:baseline;gap:6px}'
      + '#egxPastPlans .pp-t b{font-size:13.5px;font-weight:800}'
      + '#egxPastPlans .pp-t small{font-size:10.5px;color:#a99bc4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
      + '#egxPastPlans .pp-n{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px;font-size:11.5px;color:#ded4f2}'
      + '#egxPastPlans .pp-n span{background:rgba(255,255,255,.06);border-radius:9px;padding:3px 8px}'
      + '#egxPastPlans .pp-o{display:flex;align-items:center;gap:8px;margin-top:6px;font-size:11.5px}'
      + '#egxPastPlans .pp-o b{font-weight:800}'
      + '#egxPastPlans .pp-o em{font-style:normal;color:#b9a9d6}'
      + '#egxPastPlans .pp-c{display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin-top:8px}'
      + '#egxPastPlans .pp-c div{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.07);border-radius:9px;padding:4px 2px;text-align:center}'
      + '#egxPastPlans .pp-c i{display:block;font-style:normal;font-size:9px;color:#9a8cb6;margin-bottom:1px}'
      + '#egxPastPlans .pp-c b{font-size:11px;font-weight:800}'
      + '#egxPastPlans .pp-empty{padding:14px 12px;font-size:11.5px;color:#a99bc4}'
      + '#egxPastPlansBtn{all:unset;display:flex;align-items:center;justify-content:space-between;box-sizing:border-box;width:100%;cursor:pointer;margin:8px 0 10px;padding:11px 14px;border-radius:15px;border:1px solid rgba(190,160,255,.34);background:linear-gradient(180deg,#2b1c4a,#1d1233);color:#f2eefb;font-family:inherit;font-size:13px;font-weight:800}'
      + '#egxPastPlansBtn em{font-style:normal;font-size:11px;color:#bda9e6}';
    document.head.appendChild(s);
  }

  function rowHTML(r) {
    var o = OUT[r.outcome] || OUT.open;
    var cells = (r.closes || []).map(function (c) {
      return '<div><i>' + arShort(c[0]) + '</i><b>' + px(c[1]) + '</b></div>';
    }).join('');
    return '<div class="pp-r">'
      + '<div class="pp-t"><b>' + r.sym + '</b><small>' + (r.name || '') + '</small></div>'
      + '<div class="pp-n"><span>دخول ' + px(r.entry) + '</span><span>هدف ' + px(r.t1) + '</span><span>وقف ' + px(r.stop) + '</span></div>'
      + '<div class="pp-o"><b style="color:' + o.c + '">' + o.t + '</b><em>من الدخول ' + pct(r.pct) + '</em></div>'
      + '<div class="pp-c">' + cells + '</div>'
      + '</div>';
  }

  function render() {
    if (!PAGE) return;
    var body = PAGE.querySelector('.pp-body');
    if (!body) return;
    var html = '<div class="pp-note">الأفكار اللي السعر دخلها بس · النتيجة على حركة الجلسات بعد النشر · الخانات تحت كل سهم هي إغلاقه في كل جلسة من الخمسة (من الأقدم للأحدث)</div>';
    (DATA.sessions || []).forEach(function (s) {
      html += '<div class="pp-s"><div class="pp-sh"><b>' + arDate(s.date) + '</b><em>'
        + (s.missing ? 'أرشيف الجلسة مش محفوظ' : (s.ideas + ' فكرة · دخلها ' + s.filled)) + '</em></div>';
      if (s.missing) {
        html += '<div class="pp-empty">مفيش أرشيف محفوظ للجلسة دي، فمفيش أرقام تتعرض.</div>';
      } else if (!s.rows || !s.rows.length) {
        html += '<div class="pp-empty">مفيش فكرة سعرها دخل النهاردة.</div>';
      } else {
        html += s.rows.map(rowHTML).join('');
      }
      html += '</div>';
    });
    body.innerHTML = html;
  }

  function open() {
    if (!PAGE) {
      PAGE = document.createElement('div');
      PAGE.id = 'egxPastPlans';
      PAGE.innerHTML = '<div class="pp-h"><button type="button" class="pp-back">← رجوع</button><b>خطط الأيام اللي فاتت</b></div><div class="pp-body"></div>';
      document.body.appendChild(PAGE);
      PAGE.querySelector('.pp-back').addEventListener('click', function (e) {
        e.stopPropagation();
        PAGE.classList.remove('on');
      });
    }
    render();
    PAGE.classList.add('on');
    try { PAGE.scrollTop = 0; } catch (e) {}
  }

  function mount() {
    injectCSS();
    var states = document.getElementById('egx-states');
    if (!states || !states.parentNode) return;
    if (document.getElementById('egxPastPlansBtn')) { MOUNTED = true; return; }
    if (!DATA) return;
    var b = document.createElement('button');
    b.type = 'button';
    b.id = 'egxPastPlansBtn';
    b.innerHTML = '<span>خطط الأيام اللي فاتت</span><em>آخر ٥ جلسات ›</em>';
    b.addEventListener('click', function (e) { e.stopPropagation(); open(); });
    states.parentNode.insertBefore(b, states);
    MOUNTED = true;
  }

  function load() {
    try {
      fetch('../past-plans.json?t=' + Date.now(), { cache: 'no-store' })
        .then(function (r) { return r.json(); })
        .then(function (d) { DATA = d; mount(); })
        .catch(function () {});
    } catch (e) {}
  }

  function boot() { injectCSS(); load(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
  var iv = setInterval(function () { if (DATA) { mount(); } }, 1500);
  setTimeout(function () { clearInterval(iv); }, 90000);
})();
