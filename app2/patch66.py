import io, sys
P = '/tmp/rc/index.html'
d = io.open(P, encoding='utf-8').read()

def rep(old, new, label, n=1):
    global d
    c = d.count(old)
    if c != n:
        sys.exit('FAIL %s: found %d expected %d' % (label, c, n))
    d = d.replace(old, new, 1)
    print('ok', label)

CSS = (
 '.egx-learn{margin:12px 0 4px;padding:12px;border-radius:14px;border:1px solid #ffffff17;background:#ffffff08}'
 '.egx-learn-h{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;background:none;border:0;color:var(--ink);font:inherit;font-size:13.5px;font-weight:800;cursor:pointer;padding:0;text-align:right}'
 '.egx-learn-h small{font-size:10px;font-weight:700;color:#f5c842;border:1px solid #f5c84240;background:#f5c84214;border-radius:99px;padding:2px 7px}'
 '.egx-learn-sub{margin:6px 0 0;font-size:11.5px;color:var(--ink2);line-height:1.6}'
 '.egx-learn-chips{display:flex;gap:6px;margin:10px 0 8px}'
 '.egx-learn-chips button{flex:1;font:inherit;font-size:11.5px;padding:6px 0;border-radius:99px;border:1px solid #ffffff1f;background:#ffffff08;color:var(--ink2);cursor:pointer}'
 '.egx-learn-chips button.on{border-color:#f5c842;background:#f5c8421f;color:#f5c842;font-weight:800}'
 '.egx-learn-cv{position:relative;background:#0000002e;border:1px solid #ffffff14;border-radius:10px;padding:4px 0 0;overflow:hidden}'
 '.egx-learn-cv svg{display:block;width:100%;height:auto}'
 '.egx-learn-q{margin:10px 0 8px;font-size:12.5px;line-height:1.65}'
 '.egx-learn-btns{display:flex;gap:8px}'
 '.egx-learn-btns button{flex:1;font:inherit;font-size:12px;font-weight:800;padding:9px 0;border-radius:10px;cursor:pointer;border:1px solid #ffffff1f;background:#ffffff0a;color:var(--ink)}'
 '.egx-learn-btns button.ok{border-color:#2fe08a66;background:#2fe08a14;color:#2fe08a}'
 '.egx-learn-btns button.no{border-color:#ff7a9a66;background:#ff7a9a14;color:#ff7a9a}'
 '.egx-learn-v{display:flex;align-items:center;gap:8px;margin:10px 0 6px;font-size:12px}'
 '.egx-learn-v b{font-size:11px;font-weight:800;padding:2px 8px;border-radius:99px;background:#2fe08a1f;color:#2fe08a;border:1px solid #2fe08a55;white-space:nowrap}'
 '.egx-learn-w{margin:2px 0 8px;font-size:11.5px;line-height:1.7;color:var(--ink)}'
 '.egx-learn-note{display:block;margin-top:8px;font-size:10px;color:var(--ink2);line-height:1.55}'
 '.egx-learn-msg{margin:8px 0 0;font-size:11.5px;color:var(--ink2);line-height:1.6}'
)

rep('.egx-zl-f{display:block;margin-top:8px;font-size:11px;color:var(--ink2);line-height:1.5}',
    '.egx-zl-f{display:block;margin-top:8px;font-size:11px;color:var(--ink2);line-height:1.5}' + CSS,
    'css')

COMP = r'''function EgxLearnCard({sym:e,get:t}){
 let[o,a]=l.default.useState(!1),[per,sp]=l.default.useState(21),[st,ss]=l.default.useState("idle"),[bb,sb]=l.default.useState(null),[pk,sk]=l.default.useState(null),[an,sa]=l.default.useState(null),[nx,sn]=l.default.useState(0);
 l.default.useEffect(()=>{if(!o||bb||st==="load")return;let k=!0;ss("load");
  let run=async()=>{let b=null;try{b=Fv(e)}catch(x){}
   if(!b){try{let tx=await t("https://query1.finance.yahoo.com/v8/finance/chart/"+e+".CA?range=1y&interval=1d"),ix=tx.indexOf("{");if(ix>=0){let w=g4(JSON.parse(tx.slice(ix)),e);if(w){b={name:w.name,bars:w.bars};try{R8(e,b)}catch(x){}}}}catch(x){}}
   if(!k)return;if(!b||!b.bars||b.bars.length<60){ss("none");return}sb(b);ss("ok")};
  run();return()=>{k=!1}},[o,e]);
 let picks=l.default.useMemo(()=>{if(!bb)return[];let B=bb.bars,n=B.length,st0=Math.max(10,n-per),out=[];
  for(let i=st0+6;i<n-5;i++){let lo=B[i].l;
   if(lo!==Math.min(B[i-2].l,B[i-1].l,lo,B[i+1].l,B[i+2].l))continue;
   let tc=0;for(let j=st0;j<=i;j++){let b=B[j];if(Math.abs(b.l-lo)/lo<=0.008||(b.l<=lo&&lo<=b.h))tc++}
   if(tc<3)continue;
   let A=B.slice(i+1,i+6);if(A.length<5)continue;
   let ho=A.every(b=>b.c>lo*1.005),br=A[4].c<lo*0.98;
   if(!ho&&!br)continue;
   out.push({i:i,lo:lo,tc:tc,kind:ho?"hold":"break",a1:A[0].c,a5:A[4].c,n0:st0})}
  out.sort((x,y)=>(y.tc-x.tc)||(y.i-x.i));return out},[bb,per]);
 l.default.useEffect(()=>{sk(picks.length?picks[nx%picks.length]:null);sa(null)},[picks,nx]);
 let perBtns=[[21,"آخر شهر"],[63,"٣ شهور"],[126,"٦ شهور"]];
 let hdr=l.default.createElement("button",{type:"button",className:"egx-learn-h",onClick:()=>{a(v=>!v);sn(0)}},
   l.default.createElement("span",null,"تعلّم على الشارت"),
   l.default.createElement("small",null,o?"اقفل":"ابدأ"));
 if(!o)return l.default.createElement("div",{className:"egx-learn"},hdr,
   l.default.createElement("p",{className:"egx-learn-sub"},"تمرين على تاريخ السهم ده: مستوى اتلمس قبل كده، وتقولنا هيمسك ولا هيتكسر، وبعدها نشوف اللي حصل فعلًا."));
 let chips=l.default.createElement("div",{className:"egx-learn-chips"},perBtns.map(p=>l.default.createElement("button",{key:p[0],type:"button",className:per===p[0]?"on":"",onClick:()=>{sp(p[0]);sn(0)}},p[1])));
 let body=null;
 if(st==="load")body=l.default.createElement("p",{className:"egx-learn-msg"},"بنجهّز الشموع...");
 else if(st==="none")body=l.default.createElement("p",{className:"egx-learn-msg"},"مفيش شموع يومية كفاية للسهم ده عندنا، فمفيش تمرين عليه دلوقتي.");
 else if(!pk)body=l.default.createElement("p",{className:"egx-learn-msg"},"مفيش لحظة واضحة في الفترة دي، جرّب فترة أطول.");
 else{
  let B=bb.bars,from=pk.n0,to=pk.i,vis=B.slice(from,to+1),hid=B.slice(to+1,to+6),all=vis.concat(hid);
  let lo=Math.min(...all.map(b=>b.l)),hi=Math.max(...all.map(b=>b.h)),spn=(hi-lo)||1,W=320,H=150,PL=4,PR=34,PT=8,PB=10;
  let N=all.length,step=(W-PL-PR)/N,bw=Math.max(2.6,Math.min(6,step*0.55));
  let X=i=>PL+step*(i+0.5),Y=p=>PT+(H-PT-PB)*(1-(p-lo)/spn);
  let cv=[];
  all.forEach((b,i)=>{let dim=i>=vis.length,col=(b.c>=b.o?(dim?"#2fe08a55":"#2fe08a"):(dim?"#ff7a9a55":"#ff7a9a"));let y1=Y(b.h),y2=Y(b.l),yo=Y(b.o),yc=Y(b.c),tp=Math.min(yo,yc),bt=Math.max(yo,yc);
   cv.push(l.default.createElement("line",{key:"l"+i,x1:X(i),y1:y1,x2:X(i),y2:y2,stroke:col,strokeWidth:1}));
   cv.push(l.default.createElement("rect",{key:"r"+i,x:X(i)-bw/2,y:tp,width:bw,height:Math.max(1.4,bt-tp),fill:col,rx:0.8}))});
  let lvY=Y(pk.lo);
  let chart=l.default.createElement("div",{className:"egx-learn-cv"},
    l.default.createElement("svg",{viewBox:"0 0 "+W+" "+H},
      cv,
      l.default.createElement("line",{x1:PL,y1:lvY,x2:W-PR,y2:lvY,stroke:"#f5c842",strokeWidth:1,strokeDasharray:"4 4",opacity:0.9}),
      an!=null?l.default.createElement("line",{x1:X(vis.length)-step/2,y1:PT,x2:X(vis.length)-step/2,y2:H-PB,stroke:"#f5c842",strokeWidth:1,strokeDasharray:"2 3",opacity:0.45}):null),
    l.default.createElement("span",{className:"egx-learn-lv",dir:"ltr"},R(pk.lo)));
  if(an==null){
   body=l.default.createElement(l.default.Fragment,null,chart,
     l.default.createElement("div",{className:"egx-learn-q"},"السعر لمس الخط ده "+pk.tc+" مرة في الفترة. المرة الجاية هيمسك السعر ولا هيتكسر؟"),
     l.default.createElement("div",{className:"egx-learn-btns"},
       l.default.createElement("button",{type:"button",className:"ok",onClick:()=>sa("hold")},"هيمسك السعر"),
       l.default.createElement("button",{type:"button",className:"no",onClick:()=>sa("break")},"هيتكسر")));
  }else{
   let okk=an===pk.kind,vw=pk.kind==="hold"?"الجواب: مسك":"الجواب: اتكسر";
   let sub=pk.kind==="hold"?"السعر ارتد من الخط وطلع":"السعر قفل تحت الخط وكمل تحته";
   let why=pk.kind==="hold"?"الخط كان دعم اترد منه السعر "+pk.tc+" مرة، والمرة اللي بعدهم ارتد تاني وطلع، فالدعم فضل شغال.":"الخط كان دعم اترد منه السعر "+pk.tc+" مرة، ولما اتقفل تحته بقى مقاومة فوق السعر، ودور المستوى بيتغيّر لما يتكسر.";
   body=l.default.createElement(l.default.Fragment,null,chart,
     l.default.createElement("div",{className:"egx-learn-v"},l.default.createElement("b",null,vw),l.default.createElement("span",null,sub)),
     l.default.createElement("div",{className:"egx-learn-q"},"قراءتك: "+(an==="hold"?"هيمسك":"هيتكسر")+" · "+(okk?"صح":"الإجابة كانت غير كده")+" · بعد جلسة "+R(pk.a1)+" وبعد ٥ جلسات "+R(pk.a5)),
     l.default.createElement("div",{className:"egx-learn-w"},why),
     l.default.createElement("div",{className:"egx-learn-btns"},
       l.default.createElement("button",{type:"button",className:"ok",onClick:()=>sn(v=>v+1)},"جرّب لحظة تانية"),
       l.default.createElement("button",{type:"button",onClick:()=>{a(!1);sn(0)}},"خلصت")));
  }
 }
 return l.default.createElement("div",{className:"egx-learn"},hdr,chips,body,
   l.default.createElement("small",{className:"egx-learn-note"},"تمرين على تاريخ السهم نفسه، والجواب موجود في البيانات. مش توقع، ومش معناه إن نفس الحركة هتتكرر."));
}'''

rep('function w4({sym:e,levels:t,loading:r,copied:n,setCopied:o,onOpenChart:a,get:i}){',
    COMP + 'function w4({sym:e,levels:t,loading:r,copied:n,setCopied:o,onOpenChart:a,get:i}){',
    'component')

rep('get:c}),Te.default.createElement("div",{className:"egx-live-foot"}',
    'get:c}),Te.default.createElement(EgxLearnCard,{sym:p,get:c}),Te.default.createElement("div",{className:"egx-live-foot"}',
    'mount')

io.open(P, 'w', encoding='utf-8').write(d)
print('written')
