import hashlib, json, os, re, subprocess
os.chdir('/downloads/rc2')

old = re.search(r'src="(app\.[a-f0-9]+\.js)"', open('index.html', encoding='utf-8').read()).group(1)
print('current bundle', old)
src = open(old, encoding='utf-8').read()

# 1) toggle state
a = 'var _l=(0,Eo.useState)(null),lv=_l[0],setLv=_l[1];'
assert src.count(a) == 1
b = (a + '\n var _sr=(0,Eo.useState)(function(){try{return localStorage.getItem("egx_sr_v1")==="1"}catch(e){return false}}),'
        'sron=_sr[0],setSron=_sr[1];')
src = src.replace(a, b, 1)

# 2) compute the nearest 3 supports / 3 resistances and fold them into the drawn lines
a = 'var lines=[];'
assert src.count(a) == 1
b = ('var lines=[];\n'
     ' if(sron){try{'
     'var bb2=bars.slice(Math.max(0,bars.length-130)),sw=[];'
     'for(var q=2;q<bb2.length-2;q++){var x0=bb2[q];'
     'if(x0.h>bb2[q-1].h&&x0.h>bb2[q-2].h&&x0.h>bb2[q+1].h&&x0.h>bb2[q+2].h)sw.push(x0.h);'
     'if(x0.l<bb2[q-1].l&&x0.l<bb2[q-2].l&&x0.l<bb2[q+1].l&&x0.l<bb2[q+2].l)sw.push(x0.l);}'
     'var lev=[];sw.sort(function(p1,p2){return p2-p1}).forEach(function(v){var hit=-1;'
     'for(var z=0;z<lev.length;z++){if(Math.abs(lev[z]-v)/lev[z]<=0.012){hit=z;break}}'
     'if(hit>=0)lev[hit]=(lev[hit]+v)/2;else lev.push(v)});'
     'var lastc=sl[sl.length-1].c;'
     'var supL=lev.filter(function(v){return v<lastc*0.999}).sort(function(p1,p2){return p2-p1}).slice(0,3);'
     'var resL=lev.filter(function(v){return v>lastc*1.001}).sort(function(p1,p2){return p1-p2}).slice(0,3);'
     'resL.concat(supL).forEach(function(v){lines.push({v:v,c:"#8f82bb",t:"",dash:"2 4",faint:1})});'
     '}catch(e){}}')
src = src.replace(a, b, 1)

# 3) faint styling for the S/R lines, normal styling for the plan lines
a = 'kids.push(Te.default.createElement("line",{key:"l"+j,x1:0,y1:yv(L.v),x2:W-46,y2:yv(L.v),stroke:L.c,strokeWidth:1.3,strokeDasharray:"5 4"}));'
assert src.count(a) == 1
b = ('kids.push(Te.default.createElement("line",{key:"l"+j,x1:0,y1:yv(L.v),x2:W-46,y2:yv(L.v),stroke:L.c,'
     'strokeWidth:L.faint?1:1.3,strokeDasharray:L.dash||"5 4",opacity:L.faint?0.55:1}));')
src = src.replace(a, b, 1)
a = 'kids.push(Te.default.createElement("text",{key:"t"+j,x:W-50,y:yv(L.v)-3,fill:L.c,fontSize:9.5,fontWeight:700,textAnchor:"end"},L.t+" "+R(L.v)));'
assert src.count(a) == 1
b = ('kids.push(Te.default.createElement("text",{key:"t"+j,x:W-50,y:yv(L.v)-3,fill:L.c,'
     'fontSize:L.faint?8.5:9.5,fontWeight:700,textAnchor:"end",opacity:L.faint?0.8:1},(L.t?L.t+" ":"")+R(L.v)));')
src = src.replace(a, b, 1)

# 4) the toggle button above the chart
a = 'Te.default.createElement("div",{className:"egx-own-chart"},\n  Te.default.createElement("svg",'
assert src.count(a) == 1, src.count(a)
b = ('Te.default.createElement("div",{className:"egx-own-chart"},\n'
     '  Te.default.createElement("div",{className:"egx-sr-tog"},'
     'Te.default.createElement("button",{type:"button",className:"egx-sr-btn"+(sron?" on":""),'
     'onClick:function(){var nx=!sron;setSron(nx);try{localStorage.setItem("egx_sr_v1",nx?"1":"0")}catch(e){}}},'
     'sron?"إخفاء الدعوم والمقاومة":"اعرض الدعوم والمقاومة")),\n'
     '  Te.default.createElement("svg",')
src = src.replace(a, b, 1)

assert 'var B="4.7.126"' in src
src = src.replace('var B="4.7.126"', 'var B="4.7.127"')
open(old, 'w', encoding='utf-8').write(src)
new = 'app.%s.js' % hashlib.md5(src.encode('utf-8')).hexdigest()[:10]
os.rename(old, new)

ih = open('index.html', encoding='utf-8').read()
assert ih.count(old) == 1
ih = ih.replace(old, new)
anchor_css = '.egx-oc-note{font-size:10.5px;color:#b9a8e8;margin:4px 4px 2px;text-align:center}'
assert ih.count(anchor_css) == 1
ih = ih.replace(anchor_css, anchor_css +
  '\n.egx-sr-tog{display:flex;justify-content:flex-start;margin:2px 2px 6px}'
  '\n.egx-sr-btn{font-family:inherit;font-size:11px;padding:5px 10px;border-radius:9px;border:1px solid rgba(255,255,255,.14);background:#1d1433;color:#cfc6ea}'
  '\n.egx-sr-btn.on{background:#2b1f4a;color:#efe9ff;border-color:#5a4a86}', 1)
open('index.html', 'w', encoding='utf-8').write(ih)

sw = open('sw.js', encoding='utf-8').read()
assert sw.count(old) == 1 and sw.count("'egxlens-pwa-v397'") == 1
open('sw.js', 'w', encoding='utf-8').write(sw.replace(old, new).replace("'egxlens-pwa-v397'", "'egxlens-pwa-v398'"))
json.dump({"v": "4.7.127", "code": 395}, open('version.json', 'w', encoding='utf-8'))
r = subprocess.run(['node', '--check', new], capture_output=True, text=True)
print('node --check', r.returncode, (r.stderr[-300:] if r.returncode else ''))
print('built', new, hashlib.md5(src.encode('utf-8')).hexdigest())
