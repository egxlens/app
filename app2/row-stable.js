/* 4.7.373 — تثبيت ارتفاع صف السعر فوق الكارت: سطر واحد مايتحركش لما الأرقام تتحدث (الرعشة).
   إضافة بس: ملف مستقل. */
(function () {
  'use strict';
  if (window.__egxRowStable) return; window.__egxRowStable = 1;
  var st = document.createElement('style'); st.id = 'egx-rowstable-css';
  st.textContent = 'body .egx-above{white-space:nowrap!important;overflow:hidden;text-overflow:ellipsis;min-height:17px;line-height:1.4}';
  document.head.appendChild(st);
  try{ setInterval(function(){ if(document.head.lastElementChild!==st) document.head.appendChild(st); },1500); }catch(e){}
})();
