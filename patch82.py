import io,hashlib,sys
src='app.9dca65cbad.js'
d=io.open(src,encoding='utf-8').read()
def esc(s): return ''.join(c if ord(c)<128 else '\\u%04x'%ord(c) for c in s)
anchor=','+esc('j.default.createElement("div",{className:"egx-cmp-part"},') if False else ',j.default.createElement("div",{className:"egx-cmp-part"},"'+esc('السهم مش لازم يوصل للهدف كامل')[0:]
# build anchor exactly as it appears (escaped arabic inside a quoted js string)
anchor=',j.default.createElement("div",{className:"egx-cmp-part"},"'+esc('السهم مش لازم يوصل للهدف كامل')
c=d.count(anchor)
print('anchor count',c)
if c!=1: sys.exit('anchor not unique')
d2=d.replace(anchor, ',j.default.createElement(EgxScen,{trade:o})'+anchor,1)
if d2.count('"4.7.81"')!=1: sys.exit('version anchor')
d2=d2.replace('"4.7.81"','"4.7.82"',1)
h=hashlib.sha1(d2.encode('utf-8')).hexdigest()[:10]
fn='app.%s.js'%h
io.open(fn,'w',encoding='utf-8').write(d2)
h1=io.open('index.html',encoding='utf-8').read()
if h1.count('app.9dca65cbad.js')!=1: sys.exit('index ref')
h1=h1.replace('app.9dca65cbad.js',fn)
io.open('index.html','w',encoding='utf-8').write(h1)
sw=io.open('sw.js',encoding='utf-8').read()
sw=sw.replace("'egxlens-pwa-v352'","'egxlens-pwa-v353'")
sw=sw.replace("'app.9dca65cbad.js'","'%s'"%fn)
io.open('sw.js','w',encoding='utf-8').write(sw)
io.open('version.json','w',encoding='utf-8').write('{"v": "4.7.82", "code": 350}\n')
print('BUNDLE',fn,len(d2))
