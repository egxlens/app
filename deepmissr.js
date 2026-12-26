/* 4.7.280 — «ديب مصر» في الرئيسية: فقاعة بتفتح موقع ديب مصر الكامل جوه التطبيق
   (النطاقات السعرية، صفحة كل سهم وتحليلها، السجل)، وزرار رجوع يرجّع للتطبيق.
   واتشالت لستة النطاقات اللي كانت مدمجة في شاشة «السوق» (zones-page.js). */
(function(){
  'use strict';
  if(window.__egxDeepApp) return; window.__egxDeepApp=1;
  var SITE='https://egxlens.github.io/deepmissr/';
  var host=null, frame=null, pushed=false;

  function css(){
    if(document.getElementById('egxdeep-css')) return;
    var st=document.createElement('style'); st.id='egxdeep-css';
    st.textContent=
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

  function tile(){
    try{
      var grid=document.querySelector('.egx-bubbles');
      if(!grid||document.getElementById('egxDeepTile')) return;
      var b=document.createElement('button'); b.type='button'; b.id='egxDeepTile'; b.className='egx-bubble';
      b.innerHTML='<i><svg viewBox="0 0 24 24" width="40" height="40" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        +'<path d="M3.6 5.6h16.8"/><path d="M3.6 18.4h16.8"/>'
        +'<rect x="7.2" y="10.1" width="9.6" height="3.8" rx="1.3"/>'
        +'<circle cx="12" cy="12" r="1.05" fill="currentColor" stroke="none"/>'
        +'</svg></i><b>ديب مصر</b>';
      b.addEventListener('click',open);
      grid.appendChild(b);
    }catch(_){}
  }

  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',tile); else tile();
  setTimeout(tile,1500); setTimeout(tile,3500); setTimeout(tile,7000);
  window.addEventListener('load',tile);
  try{ new MutationObserver(tile).observe(document.body,{childList:true,subtree:true}); }catch(_){}
})();
