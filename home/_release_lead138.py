# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE, OLDSW, NEWSW = "4.7.137", "4.7.138", 406, "v408", "v409"

NEWJS = r'''function EgxLeadersScreen({onBack:e,onOpen:t}){
 let rd=()=>{try{let j=JSON.parse(localStorage.getItem(Nh)||"null");return j&&j.LEADERS?j.LEADERS:null}catch(x){return null}};
 let[a,sa]=l.default.useState(rd);
 let[op,so]=l.default.useState({});
 l.default.useEffect(()=>{let ok=!0;fetch(e4+"?t="+Date.now()).then(r=>r.json()).then(j=>{ok&&j&&j.LEADERS&&sa(j.LEADERS)}).catch(()=>{});return()=>{ok=!1}},[]);
 let ar=x=>String(x).replace(/[0-9]/g,d=>"\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"[d]);
 let dt="";try{dt=a&&a.date?new Date(a.date+"T00:00:00Z").toLocaleDateString("ar-EG",{day:"numeric",month:"long",timeZone:"UTC"}):""}catch(x){}
 let nz=v=>(v===null||v===undefined||v===""||isNaN(Number(v)));
 let dzOf=r=>nz(r.dz)?999:Math.abs(Number(r.dz));
 let cmp=(x,y)=>{
  let tx=nz(x.t)?-1:Number(x.t),ty=nz(y.t)?-1:Number(y.t);if(tx!==ty)return ty-tx;
  let dx=dzOf(x),dy=dzOf(y);if(dx!==dy)return dx-dy;
  let lx=nz(x.turn20)?-1:Number(x.turn20),ly=nz(y.turn20)?-1:Number(y.turn20);if(lx!==ly)return ly-lx;
  let rx=nz(x.rr)?-1:Number(x.rr),ry=nz(y.rr)?-1:Number(y.rr);if(rx!==ry)return ry-rx;
  return Number(y.mcap_bn||0)-Number(x.mcap_bn||0);
 };
 let comp=r=>{
  let tt=nz(r.t)?"—":ar(r.t);
  let dz=nz(r.dz)?"—":(Math.abs(Number(r.dz))<0.05?"جوه المنطقة":ar(Math.abs(Number(r.dz)).toFixed(1))+"٪");
  let lq=nz(r.turn20)?"—":ar((Number(r.turn20)/1e6).toFixed(1))+"م";
  let rr=nz(r.rr)?"—":ar(Number(r.rr).toFixed(1));
  return "اتجاه "+tt+" · قرب "+dz+" · سيولة "+lq+" · ر/م "+rr;
 };
 let row=(r,i,top)=>l.default.createElement("button",{key:r.sym,type:"button",className:"egx-ld-r "+(top?"top":"rest"),onClick:()=>t&&t(r.sym)},
  l.default.createElement("span",{className:"egx-ld-1"},
   l.default.createElement("i",{className:"egx-ld-rk"},ar(i+1)),
   l.default.createElement("span",{className:"egx-ld-sym",dir:"ltr"},r.sym),
   l.default.createElement("b",{className:"egx-ld-nm"},r.name),
   l.default.createElement("span",{className:"egx-ld-mc"},String(r.mcap_bn)+" مليار")),
  l.default.createElement("span",{className:"egx-ld-2"},comp(r)));
 let toggle=n=>so(o=>{let c={};for(let k in o)c[k]=o[k];c[n]=!o[n];return c});
 let sec=g=>{
  let rows=(g.list||[]).slice().sort(cmp);
  let leaders=rows.slice(0,3),rest=rows.slice(3),open=!!op[g.name],kids=[];
  leaders.forEach((r,i)=>kids.push(row(r,i,true)));
  if(rest.length){
   kids.push(l.default.createElement("div",{key:"sep",className:"egx-ld-sep"},l.default.createElement("span",null,"باقي أسهم القطاع")));
   rest.forEach((r,i)=>kids.push(row(r,i+leaders.length,false)));
  }
  if(g.dropped_n)kids.push(l.default.createElement("div",{key:"drop",className:"egx-ld-drop"},"مستبعد: "+ar(g.dropped_n)+" أسهم تحت فلتر السيولة/المخاطرة"));
  return l.default.createElement(l.default.Fragment,{key:g.name},
   l.default.createElement("button",{type:"button",className:"egx-ld-h"+(open?" on":""),"aria-expanded":open?"true":"false",onClick:()=>toggle(g.name)},
    l.default.createElement("b",null,g.name),
    l.default.createElement("span",{className:"egx-ld-n"},ar(rows.length)),
    l.default.createElement("i",{className:"egx-ld-chev"},"‹")),
   open?l.default.createElement("div",{className:"egx-ld-body"},kids):null);
 };
 return l.default.createElement("div",{className:"egx-ty"},
  l.default.createElement("div",{className:"egx-al-top"},l.default.createElement("b",null,"أسهم قيادية")),
  l.default.createElement("div",{className:"egx-al-note"},dt?"آخر تحديث "+dt+" · تعليمي، مش توصية.":"تعليمي، مش توصية."),
  l.default.createElement("div",{className:"egx-ld-sort"},"الترتيب: الاتجاه، ثم القرب من منطقة الدخول، ثم السيولة، ثم العائد/المخاطرة"),
  !a||!a.sectors||!a.sectors.length?l.default.createElement("div",{className:"egx-acc-empty"},"مفيش بيانات."):a.sectors.map(sec));
}
'''

CSS = """
.egx-ld-sort{margin:4px 2px 2px;font-size:11px;color:#b9a8e8;line-height:1.8}
.egx-ld-h{display:flex;align-items:center;gap:8px;width:100%;box-sizing:border-box;text-align:right;font:inherit;color:#efe9ff;cursor:pointer;background:#241a3d;border:1px solid #3a2b5e;border-radius:13px;padding:11px 12px;margin:12px 0 8px}
.egx-ld-h b{font-size:14.5px;font-weight:800;color:#efe9ff}
.egx-ld-n{background:#2a1a52;border:1px solid #6a4fb0;color:#d9cffa;border-radius:999px;padding:1px 9px;font-size:11.5px;font-weight:800}
.egx-ld-chev{margin-inline-start:auto;font-style:normal;font-size:16px;color:#b9a8e8;transition:transform .15s;display:inline-block}
.egx-ld-h.on .egx-ld-chev{transform:rotate(-90deg)}
.egx-ld-r{display:flex;flex-direction:column;gap:4px;width:100%;box-sizing:border-box;text-align:right;font:inherit;cursor:pointer;border-radius:13px;padding:10px 12px;margin:0 0 7px;color:#e9e2ff;background:#190b2a;border:1px solid #3e1a67}
.egx-ld-r.top{background:#241442;border-color:#7b5cf0;box-shadow:inset 0 0 0 1px rgba(123,92,240,.35)}
.egx-ld-r.rest{opacity:.66;background:#150922}
.egx-ld-1{display:flex;align-items:center;gap:7px;min-width:0}
.egx-ld-rk{display:inline-flex;align-items:center;justify-content:center;flex:none;width:19px;height:19px;border-radius:50%;font-style:normal;font-size:10.5px;font-weight:800;background:#33245c;color:#cbbcf5}
.egx-ld-r.top .egx-ld-rk{background:#7b5cf0;color:#fff}
.egx-ld-sym{font-size:13px;font-weight:800;letter-spacing:.4px;flex:none}
.egx-ld-nm{font-size:11.5px;font-weight:600;color:#c3b6de;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.egx-ld-mc{font-size:10.5px;color:#b9a8e8;flex:none;white-space:nowrap}
.egx-ld-2{font-size:10.5px;color:#a99bd0;line-height:1.6;font-variant-numeric:tabular-nums}
.egx-ld-r.top .egx-ld-2{color:#cfc2f5}
.egx-ld-sep{display:flex;align-items:center;gap:9px;margin:12px 2px 10px;font-size:11px;color:#c3b6de}
.egx-ld-sep:before,.egx-ld-sep:after{content:"";height:2px;flex:1;border-radius:2px;background:linear-gradient(90deg,rgba(123,92,240,0),#7b5cf0,rgba(123,92,240,0))}
.egx-ld-drop{margin:8px 2px 12px;font-size:10.5px;color:#9d8fc4}
"""

h = open("index.html", encoding="utf-8").read()
m = re.search(r'app\.[0-9a-f]{10}\.js', h)
old_js = m.group(0)
js = open(old_js, encoding="utf-8").read()
assert js.count('var B="%s"' % OLDV) == 1, "version literal"
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)

i = js.find("function EgxLeadersScreen(")
j = js.find("function EgxSafaraScreen(")
assert i > 0 and j > i, (i, j)
old_len = j - i
js = js[:i] + NEWJS + js[j:]
assert js.count("function EgxLeadersScreen(") == 1
assert js.count("egx-ld-sep") >= 1

data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

anchor = ".egx-st.fr{background:#b3261e;border-color:#d43b31;color:#fff5f4}"
assert h.count(anchor) == 1
h = h.replace(anchor, anchor + "\n" + CSS.strip())

sw = open("sw.js", encoding="utf-8").read()
assert sw.count("egxlens-pwa-" + OLDSW) == 1
open("sw.js", "w", encoding="utf-8").write(sw.replace("egxlens-pwa-" + OLDSW, "egxlens-pwa-" + NEWSW))
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("old function bytes", old_len, "-> new", len(NEWJS))
print("bundle", new_js, hashlib.md5(data).hexdigest())
