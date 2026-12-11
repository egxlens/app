# -*- coding: utf-8 -*-
import hashlib, json, os, re

OLDV, NEWV, NEWCODE = "4.7.150", "4.7.151", 419
h = open("index.html", encoding="utf-8").read()
old_js = re.search(r'app\.[0-9a-f]{10}\.js', h).group(0)
js = open(old_js, encoding="utf-8").read()

PANEL = '''function EgxWatchPanel({onOpen}){
 let rd=()=>{try{let s=window.__egxSnap||JSON.parse(localStorage.getItem("egx_snap_v1")||"null");return s||null}catch(e){return null}};
 let[s,ss]=l.default.useState(rd);
 l.default.useEffect(()=>{let ok=!0;fetch("snap.json?t="+Date.now(),{cache:"no-store"}).then(r=>r.json()).then(j=>{ok&&j&&ss(j)}).catch(()=>{});return()=>{ok=!1}},[]);
 let ar=x=>String(x).replace(/[0-9]/g,d=>"\\u0660\\u0661\\u0662\\u0663\\u0664\\u0665\\u0666\\u0667\\u0668\\u0669"[d]);
 let px=(s&&s.EGX_SNAPSHOT_PRICES)||{},W=(s&&s.WATCH)||{},items=W.items||[];
 let dt="";try{dt=W.date?new Date(W.date+"T00:00:00Z").toLocaleDateString("ar-EG",{day:"numeric",month:"long",timeZone:"UTC"}):""}catch(e){}
 let row=it=>{
  let nm=(px[it.sym]||{}).nameA||"";
  let st=it.state==="confirm"?{t:"اتأكد",c:"ok"}:{t:"مستني",c:"wt"};
  let d=Number(it.dist)||0;
  return l.default.createElement("button",{key:it.sym,type:"button",className:"egx-wp-r",onClick:()=>onOpen&&onOpen(it.sym)},
   l.default.createElement("span",{className:"egx-wp-1"},
    l.default.createElement("span",{className:"egx-wp-sym",dir:"ltr"},it.sym),
    l.default.createElement("b",{className:"egx-wp-nm"},nm),
    l.default.createElement("span",{className:"egx-wp-st "+st.c},st.t)),
   l.default.createElement("span",{className:"egx-wp-2"},
    l.default.createElement("span",null,"السعر ",l.default.createElement("b",{dir:"ltr"},String(it.close))),
    l.default.createElement("span",null,"المستوى ",l.default.createElement("b",{dir:"ltr"},String(it.level))),
    l.default.createElement("span",null,"البعد ",l.default.createElement("b",{dir:"ltr"},(d<0?"−":"+")+ar(Math.abs(d).toFixed(1))+"٪"))));
 };
 return l.default.createElement("div",{className:"egx-wp"},
  l.default.createElement("div",{className:"egx-wp-h"},
   l.default.createElement("b",null,"أسهم تحت المراقبة"),
   l.default.createElement("span",{className:"egx-wp-n"},ar(items.length))),
  l.default.createElement("div",{className:"egx-wp-note"},dt?("لقطة "+dt+" · كل سهم على مستوى سعر، والبعد بالمئة عن المستوى. تعليمي، مش توصية."):"تعليمي، مش توصية."),
  items.length?items.map(row):l.default.createElement("div",{className:"egx-wp-empty"},
   l.default.createElement("b",null,"مفيش أسهم تحت المراقبة دلوقتي"),
   l.default.createElement("span",null,"لما سهم يقرّب من مستواه هيظهر هنا.")));
}
'''
anchor_fn = 'function EgxMoreScreen('
assert js.count(anchor_fn) == 1
js = js.replace(anchor_fn, PANEL + anchor_fn, 1)

old_v0 = 'l.default.createElement(V0,{picks:yn,onExplain:S=>{window.__egxTY=(document.querySelector(".egx-menu")||{}).scrollTop||0;window.__egxTB=S.bucket;pt(),m1(S),window.__egxTF=1}})'
assert js.count(old_v0) == 1, js.count(old_v0)
js = js.replace(old_v0, 'l.default.createElement(EgxWatchPanel,{onOpen:S=>{pt();Sr(S)}})', 1)

assert js.count('var B="%s"' % OLDV) == 1
js = js.replace('var B="%s"' % OLDV, 'var B="%s"' % NEWV)
data = js.encode("utf-8")
new_js = "app.%s.js" % hashlib.md5(data).hexdigest()[:10]
open(new_js, "wb").write(data)
os.remove(old_js)
h = h.replace(old_js, new_js)

CSS = """
.egx-wp{padding:0 12px 18px}
.egx-wp-h{display:flex;align-items:center;gap:8px;margin:6px 2px 4px}
.egx-wp-h b{font-size:16px;color:#efe9ff}
.egx-wp-n{background:#2a1a52;border:1px solid #6a4fb0;color:#d9cffa;border-radius:999px;padding:1px 9px;font-size:11.5px;font-weight:800}
.egx-wp-note{font-size:10.5px;color:#b9a8e8;line-height:1.7;margin:0 2px 10px}
.egx-wp-r{display:flex;flex-direction:column;gap:5px;width:100%;box-sizing:border-box;text-align:right;font:inherit;cursor:pointer;border-radius:13px;padding:10px 12px;margin:0 0 8px;color:#e9e2ff;background:#190b2a;border:1px solid #3e1a67}
.egx-wp-1{display:flex;align-items:center;gap:8px;min-width:0}
.egx-wp-sym{font-size:13px;font-weight:800;letter-spacing:.4px;flex:none}
.egx-wp-nm{font-size:11.5px;color:#c3b6de;font-weight:600;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.egx-wp-st{font-size:10.5px;font-weight:800;border-radius:999px;padding:2px 8px;flex:none}
.egx-wp-st.ok{background:#1f9d72;color:#04180f}
.egx-wp-st.wt{background:#7d5f14;border:1px solid #a8811f;color:#ffeec2}
.egx-wp-2{display:flex;gap:12px;font-size:11px;color:#a99bd0;flex-wrap:wrap}
.egx-wp-2 b{color:#efe9ff;font-weight:800}
.egx-wp-empty{display:flex;flex-direction:column;gap:6px;padding:14px;border-radius:13px;background:#190b2a;border:1px dashed #3e1a67;color:#c9bfdc}
.egx-wp-empty b{color:#efe9ff;font-size:14px}
.egx-wp-empty span{font-size:11.5px;color:#a99bd0}
"""
anchor_css = ".egx-safara-link{font:inherit;font-size:11.5px;padding:6px 12px;border-radius:999px;border:1px solid #5a4a86;background:#241a3d;color:#d9cffa;cursor:pointer}"
assert h.count(anchor_css) == 1
h = h.replace(anchor_css, anchor_css + "\n" + CSS.strip())

sw = open("sw.js", encoding="utf-8").read()
sw = re.sub(r'egxlens-pwa-v\d+', 'egxlens-pwa-v423', sw, count=1)
open("sw.js", "w", encoding="utf-8").write(sw)
json.dump({"v": NEWV, "code": NEWCODE}, open("version.json", "w"), separators=(",", ":"))
open("index.html", "w", encoding="utf-8").write(h)
print("bundle", new_js)
