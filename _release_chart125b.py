import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

CHART = r'''
function EgxOwnChart({sym}){
 var _s=(0,Eo.useState)({k:"load"}),st=_s[0],setSt=_s[1];
 var _b=(0,Eo.useState)(null),bars=_b[0],setBars=_b[1];
 var _l=(0,Eo.useState)(null),lv=_l[0],setLv=_l[1];
 (0,Eo.useEffect)(function(){
  var ok=true; setSt({k:"load"});
  try{
   var sn=JSON.parse(localStorage.getItem(Nh)||"null");
   var all=[].concat((sn&&sn.SNIPER_PICKS)||[],(sn&&sn.SNIPER_INV)||[]);
   var pk=null; for(var i=0;i<all.length;i++){if(all[i]&&all[i].sym===sym){pk=all[i];break}}
   setLv(pk?{entry:pk.entry,stop:pk.stop,t1:pk.t1}:null);
  }catch(e){setLv(null)}
  ss(sym).then(function(r){ if(!ok)return; var bb=(r&&r.data&&r.data.bars)||[]; if(bb.length<5){setSt({k:"err"});return} setBars(bb); setSt({k:"ok"}) }).catch(function(){ if(ok) setSt({k:"err"}) });
  return function(){ok=false};
 },[sym]);
 if(st.k==="load") return Te.default.createElement("div",{className:"egx-own-chart"},Te.default.createElement("p",{className:"egx-oc-note"},"بيحمّل الشموع…"));
 if(st.k==="err"||!bars) return Te.default.createElement("div",{className:"egx-own-chart"},Te.default.createElement("p",{className:"egx-oc-note"},"الشموع مش واصلة دلوقتي — جرّب تحديث الصفحة."));
 var N=Math.min(90,bars.length),sl=bars.slice(bars.length-N);
 var lo=Infinity,hi=-Infinity;
 for(var i1=0;i1<sl.length;i1++){if(sl[i1].l<lo)lo=sl[i1].l;if(sl[i1].h>hi)hi=sl[i1].h}
 var lines=[];
 if(lv&&lv.entry>0&&lv.stop>0&&lv.t1>0){
  lines.push({v:lv.entry,c:"#5eead4",t:"دخول"},{v:lv.stop,c:"#ff7b7b",t:"وقف"},{v:lv.t1,c:"#3ddc97",t:"هدف"});
  for(var k=0;k<lines.length;k++){if(lines[k].v<lo)lo=lines[k].v;if(lines[k].v>hi)hi=lines[k].v}
 }
 var pad=((hi-lo)*0.06)||1; lo-=pad; hi+=pad;
 var W=360,H=220,top=8,bot=H-8;
 var yv=function(v){return top+(hi-v)/(hi-lo)*(bot-top)};
 var cw=W/N, body=Math.max(1.6,cw*0.62), kids=[];
 for(var i2=0;i2<sl.length;i2++){
  var b=sl[i2],cx=i2*cw+cw/2,up=b.c>=b.o,col=up?"#2dd4a7":"#ff5c6c";
  kids.push(Te.default.createElement("line",{key:"w"+i2,x1:cx,y1:yv(b.h),x2:cx,y2:yv(b.l),stroke:col,strokeWidth:1}));
  var ya=yv(Math.max(b.o,b.c)),yb=yv(Math.min(b.o,b.c));
  kids.push(Te.default.createElement("rect",{key:"b"+i2,x:cx-body/2,y:ya,width:body,height:Math.max(1,yb-ya),fill:col,rx:0.6}));
 }
 for(var j=0;j<lines.length;j++){
  var L=lines[j];
  kids.push(Te.default.createElement("line",{key:"l"+j,x1:0,y1:yv(L.v),x2:W-46,y2:yv(L.v),stroke:L.c,strokeWidth:1.3,strokeDasharray:"5 4"}));
  kids.push(Te.default.createElement("text",{key:"t"+j,x:W-44,y:yv(L.v)+3.5,fill:L.c,fontSize:9.5,fontWeight:700},L.t+" "+R(L.v)));
 }
 kids.push(Te.default.createElement("text",{key:"px",x:W-44,y:yv(sl[sl.length-1].c)+3.5,fill:"#cfc6ea",fontSize:9.5,fontWeight:700},R(sl[sl.length-1].c)));
 return Te.default.createElement("div",{className:"egx-own-chart"},
  Te.default.createElement("svg",{viewBox:"0 0 "+W+" "+H,width:"100%",height:"220",role:"img","aria-label":"شارت "+sym},
   Te.default.createElement("rect",{x:0,y:0,width:W,height:H,fill:"#120c1e",rx:8}),kids),
  Te.default.createElement("p",{className:"egx-oc-note"},"شموع يومية — آخر "+N+" جلسة"+(lines.length?" · الخطوط من خطة السهم":"")));
}
'''

anchor = 'function Hu({popular:e,initial:t,isOpen:r,onOpenChart:n,levels:o,chartSym:a,status:i,onSym:s,get:c}){'
assert src.count(anchor) == 1
src = src.replace(anchor, CHART + '\n' + anchor, 1)

pat = re.compile(r'N&&Te\.default\.createElement\("div",\{className:"egx-live-frame"\},Te\.default\.createElement\("iframe",\{[^}]*\}\)\)')
found = pat.findall(src)
print('iframe matches', len(found))
assert len(found) == 1
src = pat.sub('Te.default.createElement(EgxOwnChart,{key:p+"own",sym:p})', src, count=1)

assert 'var B="4.7.124"' in src
src = src.replace('var B="4.7.124"', 'var B="4.7.125"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
ih = ih.replace(old, new)
anchor_css = '.egx-mrow-h b{font-size:15px;color:#efe9ff;letter-spacing:.6px}'
assert ih.count(anchor_css) == 1
ih = ih.replace(anchor_css, anchor_css +
  '\n.egx-own-chart{background:#120c1e;border:1px solid rgba(255,255,255,.10);border-radius:14px;padding:8px 6px 4px;margin:8px 0 10px}'
  '\n.egx-oc-note{font-size:10.5px;color:#b9a8e8;margin:4px 4px 2px;text-align:center}', 1)
open('index.html', 'w', encoding='utf-8').write(ih)

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v395'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v395'", "'egxlens-pwa-v396'"))
json.dump({"v": "4.7.125", "code": 393}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, r.stderr[-400:] if r.returncode else '')
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
