/* ===== 4.7.81: سؤال اليوم (daily drill) + السيناريوهات التلاتة ===== */
function egxDrillCss(){
  try{
    if(document.getElementById("egx-drill-css"))return;
    var s=document.createElement("style");s.id="egx-drill-css";
    s.textContent=".egx-dr-c{background:#1f142b;border:1px solid #412c5a;border-radius:12px;padding:12px;margin:10px 0;display:flex;flex-direction:column;gap:8px}"+
      ".egx-dr-t{display:flex;align-items:center;justify-content:space-between;gap:8px}"+
      ".egx-dr-t>b{font-size:14.5px;color:#f6f3f9;display:flex;align-items:center;gap:6px}"+
      ".egx-dr-sc{font-size:11.5px;color:#beaed0;border:1px solid #ffffff1f;border-radius:99px;padding:2px 8px;white-space:nowrap}"+
      ".egx-dr-s{font-size:12.5px;line-height:1.65;color:#d5cbe1;margin:0}"+
      ".egx-dr-b{background:var(--acc);color:#1a1124;font-weight:800;border:0;border-radius:10px;padding:9px 12px;font:inherit;font-size:13px;cursor:pointer}"+
      ".egx-dr-b.alt{background:#2a1d3a;color:#f6f3f9;border:1px solid #412c5a}"+
      ".egx-dr-ov{position:fixed;inset:0;z-index:9999;background:#0b0905;overflow:auto;padding:14px 12px 26px;direction:rtl}"+
      ".egx-dr-ov-in{max-width:520px;margin:0 auto;display:flex;flex-direction:column;gap:10px}"+
      ".egx-dr-hd{display:flex;align-items:center;justify-content:space-between;gap:8px}"+
      ".egx-dr-hd>b{font-size:15px;color:#fff}"+
      ".egx-dr-x{background:none;border:0;color:#beaed0;font:inherit;font-size:20px;line-height:1;cursor:pointer;padding:4px 8px}"+
      ".egx-dr-ch{background:#150e1f;border:1px solid #412c5a;border-radius:12px;padding:6px 4px 2px}"+
      ".egx-dr-q{font-size:13.5px;color:#f6f3f9;line-height:1.6;margin:0}"+
      ".egx-dr-qs{font-size:11.5px;color:#beaed0;margin:0}"+
      ".egx-dr-btns{display:flex;gap:8px}"+
      ".egx-dr-btns button{flex:1;font:inherit;font-size:14px;font-weight:800;padding:12px 0;border-radius:12px;cursor:pointer;border:1px solid #412c5a;background:#2a1d3a;color:#f6f3f9}"+
      ".egx-dr-btns button.up{border-color:#2fbf8f88;color:#8ef0c8}"+
      ".egx-dr-btns button.dn{border-color:#f08a8a88;color:#ffc0c0}"+
      ".egx-dr-res{background:#1f142b;border:1px solid #412c5a;border-radius:12px;padding:11px;display:flex;flex-direction:column;gap:7px}"+
      ".egx-dr-res b{color:#f6f3f9}"+
      ".egx-dr-row{font-size:12.5px;color:#d5cbe1;line-height:1.65;margin:0}"+
      ".egx-dr-row em{font-style:normal;color:#f6f3f9;font-weight:700}"+
      ".egx-dr-up{color:#2fbf8f}.egx-dr-dn{color:#f08a8a}"+
      ".egx-dr-foot{font-size:11px;color:#8d7fa3;text-align:center;line-height:1.6}"+
      ".egx-dr-scn{margin:8px 0 4px;background:#1f142b;border:1px solid #412c5a;border-radius:12px;padding:11px;display:flex;flex-direction:column;gap:7px}"+
      ".egx-dr-scn>b{font-size:13.5px;color:#f6f3f9}"+
      ".egx-dr-scn-row{display:flex;gap:8px;align-items:flex-start;font-size:12.5px;line-height:1.6;color:#d5cbe1}"+
      ".egx-dr-scn-row i{font-style:normal;flex:0 0 auto;font-size:11px;font-weight:800;padding:1px 7px;border-radius:99px;border:1px solid #ffffff26;color:#f6f3f9}"+
      ".egx-dr-scn-row i.k{color:#ffc0c0;border-color:#f08a8a66}.egx-dr-scn-row i.b{color:#8ef0c8;border-color:#2fbf8f66}.egx-dr-scn-row i.s{color:#f5c842;border-color:#f5c84266}";
    document.head.appendChild(s);
  }catch(e){}
}
function egxDrillToday(){try{return new Date().toLocaleDateString("en-CA",{timeZone:"Africa/Cairo"})}catch(e){return new Date().toISOString().slice(0,10)}}
function egxDrillIso(ms){try{return new Date(ms).toLocaleDateString("en-CA",{timeZone:"Africa/Cairo"})}catch(e){return new Date(ms).toISOString().slice(0,10)}}
function egxDrillMins(){try{var p=new Intl.DateTimeFormat("en-GB",{timeZone:"Africa/Cairo",hour:"2-digit",minute:"2-digit",hour12:false}).format(new Date()).split(":");return (+p[0])*60+(+p[1])}catch(e){return 960}}
function egxDrillCalClosed(){var t=egxDrillToday();if(egxDrillMins()>=960)return t;var d=new Date(t+"T00:00:00Z");d.setUTCDate(d.getUTCDate()-1);return d.toISOString().slice(0,10)}
function egxDrillSession(){var cal=egxDrillCalClosed();try{if(typeof mt!=="undefined"&&mt&&/^\d{4}-\d{2}-\d{2}$/.test(mt)){if(mt<=cal)return ((Date.parse(cal)-Date.parse(mt))/864e5>5)?cal:mt;return cal}}catch(e){}return cal}
function egxDrillLabel(d){try{return new Date(d+"T12:00:00Z").toLocaleDateString("ar-EG",{day:"numeric",month:"long"})}catch(e){return d}}
function egxSessionLong(){try{var d=egxDrillSession();return new Date(d+"T12:00:00Z").toLocaleDateString("ar-EG",{weekday:"long",day:"numeric",month:"long",year:"numeric"})}catch(e){return ""}}
var EGX_DRILL_KEY="egx_drill_v1";
function egxDrillStore(){try{var o=JSON.parse(localStorage.getItem(EGX_DRILL_KEY)||"{}");return o&&typeof o==="object"?o:{}}catch(e){return{}}}
function egxDrillSave(o){try{localStorage.setItem(EGX_DRILL_KEY,JSON.stringify(o))}catch(e){}}
function egxDrillOrder(day){
  try{
    var arr=(typeof jh!=="undefined"&&jh&&jh.length)?jh.slice():[];
    if(!arr.length)return [];
    arr.sort();
    var h=2166136261;
    for(var i=0;i<day.length;i++){h^=day.charCodeAt(i);h=(h*16777619)>>>0}
    var s=h%arr.length,out=[];
    for(var k=0;k<5;k++)out.push(arr[(s+k*7)%arr.length]);
    return out;
  }catch(e){return[]}
}
function egxDrillRule(bars,cut){
  try{
    var b=bars[cut],p=bars[cut-1];
    if(!b||!p)return null;
    var win=bars.slice(Math.max(0,cut-20),cut);
    if(win.length<10)return null;
    var lo=Infinity,hi=0,i;
    for(i=0;i<win.length;i++){if(win[i].l<lo)lo=win[i].l;if(win[i].h>hi)hi=win[i].h}
    var body=Math.abs(b.c-b.o),rng=(b.h-b.l)||1e-9,lowW=Math.min(b.o,b.c)-b.l,upW=b.h-Math.max(b.o,b.c);
    if(b.c<lo)return{id:"brkd",name:"إغلاق تحت أقل سعر في ٢٠ جلسة",dir:"dn",chap:"خطوط الاتجاه والنماذج",act:"القرار: مفيش شرا تحت المستوى ده. لو إنت جوّه، الخروج عند الإغلاق."};
    if(b.c>hi)return{id:"brk",name:"إغلاق فوق أعلى سعر في ٢٠ جلسة",dir:"up",chap:"خطوط الاتجاه والنماذج",act:"القرار: الدخول مع الإغلاق فوق المستوى، والوقف تحت آخر قاع قبله."};
    if(lowW>=2*body&&b.c>=b.l+.66*rng&&b.l<=lo*1.02)return{id:"ham",name:"شمعة مطرقة عند دعم",dir:"up",chap:"الشموع",act:"القرار: الدخول بعد إغلاق المطرقة، والوقف تحت ذيلها."};
    if(b.c>b.o&&p.c<p.o&&b.c>=p.o&&b.o<=p.c&&b.l<=lo*1.02)return{id:"eng",name:"شمعة ابتلاع شرا عند دعم",dir:"up",chap:"الشموع",act:"القرار: الدخول مع الإغلاق، والوقف تحت قاع شمعة الابتلاع."};
    if(b.c<b.o&&p.c>p.o&&b.c<=p.o&&b.o>=p.c&&upW>=1.5*body&&b.h>=hi*.98)return{id:"enge",name:"شمعة ابتلاع بيع عند مقاومة",dir:"dn",chap:"الشموع",act:"القرار: مفيش دخول عند المقاومة دي، والوقف لأي صفقة جوّه تحت قاع الشمعة."};
    return null;
  }catch(e){return null}
}
function EgxDrillChart({bars}){
  if(!bars||!bars.length)return null;
  var W=330,H=150,pad=7,n=bars.length,lo=Infinity,hi=0,i;
  for(i=0;i<n;i++){if(bars[i].l<lo)lo=bars[i].l;if(bars[i].h>hi)hi=bars[i].h}
  var sp=(hi-lo)||1,iw=W-pad*2,bw=Math.max(1.6,iw/n*.6);
  var X0=function(i){return pad+(i+.5)*iw/n};
  var Y0=function(v){return pad+(1-(v-lo)/sp)*(H-pad*2)};
  var out=[];
  for(i=0;i<n;i++){
    var b=bars[i],up=b.c>=b.o,col=up?"#2fbf8f":"#f08a8a";
    var y1=Y0(Math.max(b.o,b.c)),y2=Y0(Math.min(b.o,b.c));
    out.push(X.default.createElement("line",{key:"w"+i,x1:X0(i),x2:X0(i),y1:Y0(b.h),y2:Y0(b.l),stroke:col,strokeWidth:1,opacity:.85}));
    out.push(X.default.createElement("rect",{key:"b"+i,x:X0(i)-bw/2,y:y1,width:bw,height:Math.max(1,y2-y1),fill:col,rx:.6}));
  }
  out.push(X.default.createElement("line",{key:"cut",x1:X0(n-1)+bw/2+1,x2:X0(n-1)+bw/2+1,y1:pad-3,y2:H-pad+3,stroke:"#f5c842",strokeWidth:1,strokeDasharray:"3 3",opacity:.9}));
  return X.default.createElement("svg",{viewBox:"0 0 "+W+" "+H,width:"100%",height:H,role:"img","aria-label":"شارت سؤال الجلسة"},out);
}
function EgxDailyDrill(){
  var day=egxDrillSession();var dLabel=egxDrillLabel(day);
  var [op,setOp]=X.default.useState(false);
  var [st,setSt]=X.default.useState(null);
  var [busy,setBusy]=X.default.useState(false);
  var [err,setErr]=X.default.useState(false);
  var ref=X.default.useRef(null);
  if(ref.current===null)ref.current=egxDrillStore();
  var sc=(ref.current&&ref.current.score)||{r:0,w:0};
  X.default.useEffect(function(){egxDrillCss()},[]);
  X.default.useEffect(function(){
    if(!op||st||busy)return;
    var s=ref.current||{},cands;
    if(s.day===day&&s.sym){
      cands=[s.sym];
      var rest=egxDrillOrder(day);
      for(var i=0;i<rest.length;i++)if(rest[i]!==s.sym)cands.push(rest[i]);
    }else cands=egxDrillOrder(day);
    if(!cands.length){setErr(true);return}
    setBusy(true);setErr(false);
    (function(){
      var idx=0;
      var step=function(){
        if(idx>=cands.length){setBusy(false);setErr(true);return}
        var sym=cands[idx++];
        var p;
        try{p=ss(sym)}catch(e){p=null}
        if(!p||typeof p.then!=="function"){setBusy(false);setErr(true);return}
        p.then(function(r){
          var b=r&&r.data&&r.data.bars;
          if(!b||b.length<60){step();return}
          var last=-1;
          for(var q=b.length-1;q>=0;q--){if(egxDrillIso(b[q].t)<=day){last=q;break}}
          if(last<48){step();return}
          var cut=last-3;
          if(s.day===day&&s.cutT){
            for(var j2=last;j2>=0;j2--)if(b[j2].t===s.cutT){cut=j2;break}
          }
          if(cut<45||cut>=b.length){step();return}
          var rec=Object.assign({},s,{day:day,sym:sym,cutT:b[cut].t});
          if(s.day!==day){rec.guess=null;rec.right=null}
          ref.current=rec;egxDrillSave(rec);
          setSt({sym:sym,bars:b,cut:cut,guess:rec.guess||null,right:(rec.right===true||rec.right===false)?rec.right:null});
          setBusy(false);
        }).catch(function(){step()});
      };
      step();
    })();
  },[op]);
  var answer=function(g){
    if(!st||st.guess)return;
    var fut=st.bars.slice(st.cut+1,st.cut+4);
    if(!fut.length)return;
    var p0=st.bars[st.cut].c,p1=fut[fut.length-1].c,pct=(p1/p0-1)*100;
    var dir=pct>0.6?"up":(pct<-0.6?"dn":"flat");
    var right=dir==="flat"?null:(g===dir);
    var s=ref.current||{},sc2=s.score||{r:0,w:0};
    if(right===true)sc2.r++;else if(right===false)sc2.w++;
    var rec=Object.assign({},s,{day:day,guess:g,right:right,score:sc2});
    ref.current=rec;egxDrillSave(rec);
    setSt(Object.assign({},st,{guess:g,right:right}));
  };
  var close=function(){setOp(false)};
  var card=X.default.createElement("div",{className:"egx-dr-c"},
    X.default.createElement("div",{className:"egx-dr-t"},
      X.default.createElement("b",null,X.default.createElement(D,{n:"target"})," سؤال جلسة ",dLabel),
      X.default.createElement("span",{className:"egx-dr-sc"},"صح ",sc.r," · غلط ",sc.w)
    ),
    X.default.createElement("p",{className:"egx-dr-s"},"شارت سهم من غير اسمه، واقف قبل ٣ جلسات. اختار: طالع ولا نازل؟ وبعدين نكشف اللي حصل فعلًا."),
    X.default.createElement("button",{type:"button",className:"egx-dr-b",onClick:function(){setOp(true)}},(ref.current&&ref.current.day===day&&ref.current.guess)?"شوف اللي حصل":"ابدأ السؤال")
  );
  if(!op)return card;
  var body=[];
  body.push(X.default.createElement("div",{key:"hd",className:"egx-dr-hd"},
    X.default.createElement("b",null,"سؤال جلسة ",dLabel),
    X.default.createElement("button",{type:"button",className:"egx-dr-x",onClick:close,"aria-label":"قفل"},"×")
  ));
  if(busy)body.push(X.default.createElement("p",{key:"ld",className:"egx-dr-q"},"بنجهز السؤال…"));
  if(err&&!busy)body.push(X.default.createElement("p",{key:"er",className:"egx-dr-q"},"مقدرناش نجهز سؤال الجلسة. جرّب تاني بعد شوية."));
  if(st){
    var cut=st.cut,bars=st.bars,vis=bars.slice(Math.max(0,cut-59),cut+1);
    var fut=bars.slice(cut+1,cut+4);
    var cutDate=new Date(bars[cut].t).toLocaleDateString("ar-EG",{day:"numeric",month:"long"});
    body.push(X.default.createElement("div",{key:"ch",className:"egx-dr-ch"},X.default.createElement(EgxDrillChart,{bars:vis})));
    if(!st.guess){
      var hid=fut.length;
      body.push(X.default.createElement("p",{key:"q",className:"egx-dr-q"},"الشارت واقف عند إغلاق ",cutDate,". الـ",hid," جلسات اللي بعده: طالع ولا نازل؟"));
      body.push(X.default.createElement("p",{key:"qs",className:"egx-dr-qs"},"مفيش اسم سهم ولا مستويات، عشان القرار يبقى من الشارت لوحده."));
      body.push(X.default.createElement("div",{key:"bt",className:"egx-dr-btns"},
        X.default.createElement("button",{type:"button",className:"up",onClick:function(){answer("up")}},"طالع"),
        X.default.createElement("button",{type:"button",className:"dn",onClick:function(){answer("dn")}},"نازل")
      ));
    }else{
      var p0=bars[cut].c,p1=fut.length?fut[fut.length-1].c:null;
      var pct=p1!=null?(p1/p0-1)*100:null;
      var dir=pct==null?"flat":(pct>0.6?"up":(pct<-0.6?"dn":"flat"));
      var rule=egxDrillRule(bars,cut);
      var nm=egxArName(st.sym)||st.sym;
      var res=[];
      var d1=fut.length?new Date(fut[fut.length-1].t).toLocaleDateString("ar-EG",{day:"numeric",month:"long"}):"";
      res.push(X.default.createElement("div",{key:"r1",className:"egx-dr-row"},
        "اللي حصل: ",X.default.createElement("em",null,dir==="up"?"طلع":(dir==="dn"?"نزل":"اتعادل")),
        " — من ",X.default.createElement("em",{dir:"ltr"},Et(p0))," (إغلاق ",cutDate,") لـ ",X.default.createElement("em",{dir:"ltr"},Et(p1))," (إغلاق ",d1,") في ",fut.length," جلسات (",X.default.createElement("span",{className:pct>=0?"egx-dr-up":"egx-dr-dn",dir:"ltr"},(pct>=0?"+":"−")+Et(Math.abs(pct),1)+"%"),")."
      ));
      res.push(X.default.createElement("div",{key:"r2",className:"egx-dr-row"},
        "جوابك: ",X.default.createElement("em",null,st.guess==="up"?"طالع":"نازل")," — ",
        st.right===true?X.default.createElement("span",{className:"egx-dr-up"},"صح"):(st.right===false?X.default.createElement("span",{className:"egx-dr-dn"},"غلط"):"تعادل، محدش كسب")
      ));
      if(rule){
        var matched=(rule.dir===dir);
        res.push(X.default.createElement("div",{key:"r3",className:"egx-dr-row"},
          matched?"القاعدة اللي جابت الحركة: ":"القاعدة اللي كانت على الشارت: ",
          X.default.createElement("em",null,rule.name)," — فصل ",X.default.createElement("em",null,rule.chap),
          matched?".":"، والحركة راحت عكسها."
        ));
        res.push(X.default.createElement("div",{key:"r3b",className:"egx-dr-row"},X.default.createElement("em",null,rule.act)));
      }else{
        res.push(X.default.createElement("div",{key:"r3",className:"egx-dr-row"},"مفيش قاعدة في دفترنا جابت الحركة دي. الحركة دي حصلت من غير إشارة من اللي بنقيسه، وده بنقوله صريح مش هنلفّق قاعدة."));
      }
      res.push(X.default.createElement("div",{key:"r4",className:"egx-dr-row"},"السهم: ",X.default.createElement("em",null,nm)," (",X.default.createElement("span",{dir:"ltr"},st.sym),")"));
      body.push(X.default.createElement("div",{key:"res",className:"egx-dr-res"},res));
      var sc3=(ref.current&&ref.current.score)||{r:0,w:0};
      body.push(X.default.createElement("div",{key:"sc",className:"egx-dr-res"},
        X.default.createElement("div",{className:"egx-dr-row"},"نتيجتك على الجهاز: صح ",X.default.createElement("b",null,sc3.r)," · غلط ",X.default.createElement("b",null,sc3.w)),
        X.default.createElement("div",{key:"nx",className:"egx-dr-row"},"سؤال جديد بعد ما الجلسة الجاية تقفل. الأسئلة اللي فاتت مش محفوظة عشان تفضل تجرّب من غير مقارنة.")
      ));
      body.push(X.default.createElement("div",{key:"cl",className:"egx-dr-btns"},X.default.createElement("button",{type:"button",className:"alt",onClick:close},"قفل")));
    }
  }
  body.push(X.default.createElement("div",{key:"ft",className:"egx-dr-foot"},"تمرين قراءة شارت من دفتر الكورس. كل رقم هنا من الشارت نفسه، والسؤال بيتغير مع كل جلسة بعد ما تقفل."));
  return X.default.createElement("div",{className:"egx-dr-ov",role:"dialog","aria-label":"سؤال الجلسة"},X.default.createElement("div",{className:"egx-dr-ov-in"},body));
}
function EgxScen({trade:e}){
  try{
    if(!e)return null;
    var en=e.entry,sp=e.stop,t1=e.t1;
    if(en==null||sp==null||t1==null)return null;
    if(!isFinite(en)||!isFinite(sp)||!isFinite(t1))return null;
    if(!(en>sp)||!(t1>en))return null;
    egxDrillCss();
    var rows=[
      {k:"k",t:"لو كسر",c:"لو السعر قفل تحت الوقف ("+Et(sp)+")",a:"الخطة بتخلص هنا: تخرج، ومتزوّدش، ومتحاولش تعوّض في نفس اليوم."},
      {k:"b",t:"لو ارتد",c:"لو نزل ناحية الوقف ("+Et(sp)+") ورجع قفل فوق الدخول ("+Et(en)+")",a:"الدخول بيتفعّل من جديد، والهدف ("+Et(t1)+") زي ما هو."},
      {k:"s",t:"لو ثبت",c:"لو فضل بين الوقف ("+Et(sp)+") والدخول ("+Et(en)+")",a:"مفيش صفقة لسه: الدخول ما اتفعّلش، استنى الإغلاق."}
    ];
    var risk=(en-sp)/en*100,rew=(t1-en)/en*100;
    return X.default.createElement("div",{className:"egx-dr-scn"},
      X.default.createElement("b",null,"السيناريوهات التلاتة"),
      X.default.createElement("div",{className:"egx-dr-row"},"الدخول ",X.default.createElement("em",{dir:"ltr"},Et(en))," · الوقف ",X.default.createElement("em",{dir:"ltr"},Et(sp))," (مخاطرة ",X.default.createElement("span",{className:"egx-dr-dn",dir:"ltr"},Et(risk,1)+"%"),") · الهدف ",X.default.createElement("em",{dir:"ltr"},Et(t1))," (",X.default.createElement("span",{className:"egx-dr-up",dir:"ltr"},"+"+Et(rew,1)+"%"),")"),
      rows.map(function(r){
        return X.default.createElement("div",{key:r.k,className:"egx-dr-scn-row"},
          X.default.createElement("i",{className:r.k},r.t),
          X.default.createElement("span",null,r.c," — ",r.a)
        );
      }),
      X.default.createElement("div",{className:"egx-dr-foot",style:{textAlign:"right"}},"التلات حالات دي من نفس أرقام الخطة اللي فوق، وكل حالة وليها قرارها."),
      X.default.createElement("div",{className:"egx-dr-foot",style:{textAlign:"right"}},"أرقام الخطة من ",(typeof fu!=="undefined"&&fu)?fu:"آخر لقطة منشورة",".")
    );
  }catch(e2){return null}
}
