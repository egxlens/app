/* 31 Dec 2026 2:21am (أحمد): صفحة البداية الصغيرة اتشالت. «السجل العلني» و«خطة خروج من
   الأسهم الخاسرة» كانوا بيتحطوا فيها — بننقلهم تحت في الرئيسية نفسها، في مكان واضح
   ومش مزاحم. مفيش أي كتابة إلا لو العنصر مش في مكانه، ومفيش أي حساب بيانات هنا. */
;(function () {
  'use strict';
  function css() {
    if (document.getElementById('egx-hdock-css')) return;
    var c = document.createElement('style'); c.id = 'egx-hdock-css';
    c.textContent =
      '#egx-home-dock{display:block;margin:16px 10px 26px;direction:rtl}' +
      '#egx-home-dock>div{display:flex;align-items:center;gap:10px;width:100%;box-sizing:border-box;' +
      'padding:12px 14px;margin-top:8px;border-radius:16px;cursor:pointer;text-align:right;' +
      'background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.13)}' +
      '#egx-home-dock>div b{display:block;font-size:13.5px;font-weight:900;color:#EAF0FF}' +
      '#egx-home-dock>div small{display:block;font-size:11px;line-height:1.6;color:#CFC4DD;opacity:.9}' +
      '#egx-home-dock>div .ic{flex:0 0 auto;font-size:16px;color:#FFD84A}';
    (document.head || document.documentElement).appendChild(c);
  }
  function view() { try { return JSON.parse(sessionStorage.getItem('egx_view_v1') || '{}') || {}; } catch (e) { return {}; } }
  function build() {
    var root = document.getElementById('root');
    if (!root) return;
    var dock = document.getElementById('egx-home-dock');
    var a = document.getElementById('egxrc-ent');   /* السجل العلني (record.js) */
    var b = document.getElementById('egxex-ent');   /* خطة خروج (exit.js) */
    if (!a && !b) { if (dock && dock.parentNode) dock.parentNode.removeChild(dock); return; }
    if (!dock) { dock = document.createElement('div'); dock.id = 'egx-home-dock'; }
    if (a && a.parentNode !== dock) { css(); dock.appendChild(a); }
    if (b && b.parentNode !== dock) { css(); dock.appendChild(b); }
    var tab = String(view().tab || 'home');
    var want = (tab === 'home');
    /* 31 Dec 2026 3:12am (أحمد): السجل وخطة الخروج تحت خالص — جوّه .egx-home بـorder 200
       عشان مايطلعوش فوق اللوجو (اللوجو order -10 … النشاط 100). */
    /* 31 Dec 2026 3:12am (أحمد): السجل العلني وخطة الخروج **مش في الرئيسية خالص**.
       البلوك بيتقفل (display:none) والكود والبيانات بتفضل زي ما هي — يتفتح بس لو أحمد طلب. */
    if (dock.style.display !== 'none') dock.style.display = 'none';
    if (dock.parentNode !== root) root.appendChild(dock);
    want = false;
    var disp = 'none';
    if (dock.style.display !== disp) dock.style.display = disp;
  }
  setInterval(build, 1200);
  if (document.readyState !== 'loading') setTimeout(build, 900);
  else document.addEventListener('DOMContentLoaded', function () { setTimeout(build, 900); });
})();
