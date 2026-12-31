/* 4.7.281 — «ديب مصر» دايرة تالتة في شاشة البداية جنب مضاربة واستثمار:
   بتفتح موقع ديب مصر الكامل (https://egxlens.github.io/deepmissr/) جوّه التطبيق
   في إطار بشريط «رجوع» يرجّع للتطبيق. واتشالت لستة النطاقات من «السوق» (zones-page.js). */
(function(){
  'use strict';
  if(window.__egxDeepApp) return; window.__egxDeepApp=1;
  var SITE='https://egxlens.github.io/deepmissr/';
  var host=null, frame=null, pushed=false;

  function css(){
    if(document.getElementById('egxdeep-css')) return;
    var st=document.createElement('style'); st.id='egxdeep-css';
    st.textContent=
      '.egxd-btn.deep{background:linear-gradient(150deg,#123a63,#0c2745 55%,#061423);'+
        'box-shadow:0 14px 30px rgba(10,60,120,.45),inset 0 1px 0 rgba(255,255,255,.26),inset 0 -14px 26px rgba(0,0,0,.34)}'+
      '.egxd-btn.deep .tx{min-width:0;flex:1 1 auto}'+'\n'+
      '.egxd-btn.deep .tx small{color:#bcd6ea;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'+
      '#egxDeep{position:fixed;inset:0;z-index:2147483000;background:#07080B;display:none;flex-direction:column;direction:rtl}'+
      '#egxDeep.on{display:flex}'+
      '#egxDeep .hd{display:flex;align-items:center;gap:10px;padding:calc(9px + env(safe-area-inset-top)) 12px 9px;background:#0b1322;border-bottom:1px solid rgba(255,255,255,.10);flex:0 0 auto}'+
      '#egxDeep .hd button{display:inline-flex;align-items:center;gap:5px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);color:#f6f3f9;border-radius:999px;padding:7px 13px 7px 11px;font:inherit;font-size:13px;line-height:1;cursor:pointer;flex:0 0 auto}'+
      '#egxDeep .hd .tt{display:flex;flex-direction:column;gap:1px;min-width:0}'+
      '#egxDeep .hd b{font-size:14.5px;font-weight:900;color:#f6f3f9}'+
      '#egxDeep .hd small{font-size:11px;color:#9aa8bd;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'+
      '#egxDeep .fr{flex:1 1 auto;width:100%;border:0;display:block;background:#060E1B}';
    document.head.appendChild(st);
  }

  function build(){
    if(host) return;
    css();
    host=document.createElement('div'); host.id='egxDeep';
    host.innerHTML='<div class="hd"><button type="button" id="egxDeepBack" aria-label="رجوع للتطبيق">'
      +'<svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>رجوع</button>'
      +'<div class="tt"><b>ديب مصر</b><small>النطاقات وتحليل كل سهم والسجل</small></div></div>'
      +'<iframe class="fr" id="egxDeepFrame" title="ديب مصر" src="about:blank"></iframe>';
    document.body.appendChild(host);
    frame=host.querySelector('#egxDeepFrame');
    host.querySelector('#egxDeepBack').addEventListener('click',function(e){
      try{ e.preventDefault(); }catch(_){}
      close();
    });
    window.addEventListener('popstate',function(){
      if(host&&host.classList.contains('on')){ pushed=false; hide(); }
    });
  }

  function hide(){ if(host) host.classList.remove('on'); }

  function open(){
    try{
      build();
      if(!frame.getAttribute('data-loaded')){
        frame.src=SITE; frame.setAttribute('data-loaded','1');
      }
      host.classList.add('on');
      if(!pushed){ try{ history.pushState({egxDeep:1},''); pushed=true; }catch(_){ pushed=false; } }
    }catch(_){}
  }

  function close(){
    if(pushed){ pushed=false; try{ history.back(); return; }catch(_){} }
    hide();
  }

  var ICON='<svg viewBox="0 0 64 64" aria-hidden="true">'
    +'<defs><linearGradient id="dgdeep" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9cf2cf"/><stop offset="1" stop-color="#2fbf87"/></linearGradient>'
    +'<filter id="dsdeep" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#000" flood-opacity=".45"/></filter></defs>'
    +'<g filter="url(#dsdeep)">'
    +'<rect x="8" y="12" width="48" height="40" rx="9" fill="rgba(255,255,255,.10)" stroke="rgba(255,255,255,.55)" stroke-width="1.6"/>'
    +'<path d="M8 22.5h48" stroke="rgba(255,255,255,.45)" stroke-width="1.4"/>'
    +'<circle cx="14.6" cy="17.2" r="1.7" fill="#ffd60a"/><circle cx="20.2" cy="17.2" r="1.7" fill="rgba(255,255,255,.5)"/>'
    +'<path d="M15 45l8.5-9 6.5 5.6 8.5-11.4" fill="none" stroke="url(#dgdeep)" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
    +'<path d="M32.6 30.2h6.2v6.2" fill="none" stroke="#9cf2cf" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    +'</g></svg>';

  function door(){
    /* 31 Dec 2026 2:19am (أحمد): «ديب مصر تتشال من الموقع خالص» — المدخل والزرار والصفحة
       اللي جوه التطبيق اتقفلوا. الكود كله محفوظ هنا زي ما هو (مش متمسوح)، والموقع نفسه
       لسه موجود على /deepmissr/. لو احتجناه نرجّع السطر ده بس. */
    if (!window.__egxDeepOn) return;   /* مقفول افتراضياً — رجّعه بـ window.__egxDeepOn=true */
    try{
      css();
      if(document.getElementById('egxDeepDoor')) return;
      var fr=document.querySelector('.egxd-frame');
      if(!fr) return;
      var b=document.createElement('button');
      b.type='button'; b.id='egxDeepDoor'; b.className='egxd-btn deep';
      b.innerHTML=ICON+'<span class="tx"><b>ديب مصر</b><small>الموقع الكامل · النطاقات والتحليل</small></span><span class="go">‹</span>';
      b.addEventListener('click',function(e){
        try{ e.preventDefault(); e.stopPropagation(); }catch(_){}
        open();
      });
      var inv=fr.querySelector('.egxd-btn.inv');
      if(inv&&inv.parentNode) inv.parentNode.insertBefore(b,inv.nextSibling);
      else { var foot=fr.querySelector('.egxd-foot'); if(foot&&foot.parentNode) foot.parentNode.insertBefore(b,foot); else fr.appendChild(b); }
    }catch(_){}
  }

  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',door); else door();
  setTimeout(door,1200); setTimeout(door,3000); setTimeout(door,6000);
  window.addEventListener('load',door);
  try{ new MutationObserver(door).observe(document.body,{childList:true,subtree:true}); }catch(_){}
})();
