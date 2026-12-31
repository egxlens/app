# -*- coding: utf-8 -*-
"""4.7.51: leaders become the fixed heavy names (market cap + liquidity gate),
grouped by sector, with a per-sector count and the strongest one or two names.
Zone wording and the fallback list come off that screen and its tile.
"""
import io

def esc(s):
    return ''.join(c if ord(c) < 128 else '\\u%04X' % ord(c) for c in s)

p = '_datajob/scan_sniper.py'
s = io.open(p, encoding='utf-8').read()
a = "('closePrice','prevClose','openPrice','high','low','volume','value','trades','lastTradeDate','writeTime','mc')"
b = "('closePrice','prevClose','openPrice','high','low','volume','value','trades','lastTradeDate','writeTime','mc','sectorA','nameA')"
assert s.count(a) == 1, ('fetch keys', s.count(a))
s = s.replace(a, b)
a2 = "for k in ('closePrice','prevClose','openPrice','high','low','volume','value','trades','lastTradeDate','writeTime')}"
b2 = "for k in ('closePrice','prevClose','openPrice','high','low','volume','value','trades','lastTradeDate','writeTime','mc','sectorA','nameA')}"
assert s.count(a2) == 1, ('snapshot keys', s.count(a2))
s = s.replace(a2, b2)
io.open(p, 'w', encoding='utf-8').write(s)

p = '_datajob/make_snap.py'
s = io.open(p, encoding='utf-8').read()
assert 'build_leaders' not in s
anchor = "json.dump(out, open(sys.argv[1], 'w')"
assert s.count(anchor) == 1
block = '''# Leaders: the fixed heavy names, gated on market cap and traded value only.
try:
    from leaders import build_leaders
    out['LEADERS'] = build_leaders(out.get('EGX_SNAPSHOT_PRICES'), out.get('SNIPER_LAST_DATE'),
                                    min_value=20000000, min_mcap=50000000000)
    print('leaders:', out['LEADERS']['stocks'], 'stocks in', len(out['LEADERS']['sectors']), 'sectors')
except Exception as _e:
    print('leaders skipped:', repr(_e)[:160])
'''
s = s.replace(anchor, block + anchor)
io.open(p, 'w', encoding='utf-8').write(s)

p = 'index.html'
h = io.open(p, encoding='utf-8').read()

start = 'let a=j?egxAccumRows(j):null;'
end = 'dt||"")}catch(e){return null}})()'
assert h.count(start) == 1 and h.count(end) == 1
i0 = h.index(start); i1 = h.index(end) + len(end)
new_tile = esc('let L=j&&j.LEADERS;if(!L||!L.sectors||!L.sectors.length)return null;'
               'let ar=x=>String(x).replace(/[0-9]/g,function(d){return "٠١٢٣٤٥٦٧٨٩"[d]});'
               'return l.default.createElement("small",null,ar(L.stocks)+" سهم · "+ar(L.sectors.length)+" قطاعات")'
               '}catch(e){return null}})()')
h = h[:i0] + new_tile + h[i1:]

js = '''function EgxLeadersScreen({onBack:e,onOpen:t}){
 let rd=()=>{try{let j=JSON.parse(localStorage.getItem(Nh)||"null");return j&&j.LEADERS?j.LEADERS:null}catch(x){return null}};
 let[a,sa]=l.default.useState(rd);
 l.default.useEffect(()=>{let ok=!0;fetch(e4+"?t="+Date.now()).then(r=>r.json()).then(j=>{ok&&j&&j.LEADERS&&sa(j.LEADERS)}).catch(()=>{});return()=>{ok=!1}},[]);
 let ar=x=>String(x).replace(/[0-9]/g,d=>"٠١٢٣٤٥٦٧٨٩"[d]);
 let dt="";try{dt=a&&a.date?new Date(a.date+"T00:00:00Z").toLocaleDateString("ar-EG",{day:"numeric",month:"long",timeZone:"UTC"}):""}catch(x){}
 return l.default.createElement("div",{className:"egx-ty"},
  l.default.createElement("div",{className:"egx-al-top"},l.default.createElement("b",null,"أسهم قيادية")),
  l.default.createElement("div",{className:"egx-al-note"},dt?"آخر تحديث "+dt+" · تعليمي، مش توصية.":"تعليمي، مش توصية."),
  !a||!a.sectors||!a.sectors.length?l.default.createElement("div",{className:"egx-acc-empty"},"مفيش بيانات."):
  a.sectors.map(g=>l.default.createElement(l.default.Fragment,{key:g.name},
   l.default.createElement("div",{className:"egx-acc-h"},l.default.createElement("b",null,g.name),l.default.createElement("span",null,ar(g.n))),
   (g.top||[]).map(r=>l.default.createElement("button",{key:r.sym,type:"button",className:"egx-acc-r",onClick:()=>t&&t(r.sym)},
    l.default.createElement("span",{className:"egx-acc-top"},egxSymChip(l.default,r.sym),egxSrcBadge(l.default,r.sym)),
    l.default.createElement("span",{className:"egx-acc-l"},l.default.createElement("i",null,"القيمة السوقية"),l.default.createElement("b",{dir:"ltr"},ar(r.mcap_bn)+" مليار ج")))
   )))
 )
}
'''
anchor2 = 'function EgxSafaraScreen('
assert h.count(anchor2) == 1
h = h.replace(anchor2, esc(js) + anchor2)

old_r = 'O==="accum"&&l.default.createElement(EgxAccumScreen,{onOpen:Sr})'
new_r = 'O==="accum"&&l.default.createElement(EgxLeadersScreen,{onBack:ot,onOpen:Sr})'
assert h.count(old_r) == 1
h = h.replace(old_r, new_r)
io.open(p, 'w', encoding='utf-8').write(h)

io.open('version.json', 'w', encoding='utf-8').write('{"v": "4.7.51", "code": 320}')
w = io.open('sw.js', encoding='utf-8').read()
assert w.count("egxlens-pwa-v324") == 1
io.open('sw.js', 'w', encoding='utf-8').write(w.replace("egxlens-pwa-v324", "egxlens-pwa-v325"))
print('patched ok')
