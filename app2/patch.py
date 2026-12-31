import io,hashlib,sys,json
b=io.open('app.950d793150.js',encoding='utf-8').read()
drill=io.open('egx_drill.js',encoding='utf-8').read()
def esc(s):
    out=[]
    for ch in s:
        out.append(ch if ord(ch)<128 else '\\u%04x'%ord(ch))
    return ''.join(out)
drill_esc=esc(drill)
A='function W0({sym:e,bars:t,trade:r,warn:n,onClose:o}){'
B='ae.default.createElement(EgxAccumToday,{onOpen:()=>i("accum")}),'
C='X.default.createElement(M8,{trade:r}),'
for name,anc in [('A',A),('B',B),('C',C)]:
    c=b.count(anc)
    if c!=1: sys.exit('anchor %s count %d'%(name,c))
b2=b.replace(A, drill_esc+'\n'+A,1)
b2=b2.replace(B, 'ae.default.createElement(EgxDailyDrill,null),'+B,1)
b2=b2.replace(C, C+'X.default.createElement(EgxScen,{trade:r}),',1)
if b2.count('"4.7.80"')!=1: sys.exit('version anchor')
b2=b2.replace('"4.7.80"','"4.7.81"',1)
h=hashlib.sha1(b2.encode('utf-8')).hexdigest()[:10]
fn='app.%s.js'%h
io.open(fn,'w',encoding='utf-8').write(b2)
h1=io.open('index.html',encoding='utf-8').read()
if h1.count('app.950d793150.js')!=1: sys.exit('index ref')
h1=h1.replace('app.950d793150.js',fn)
io.open('index.html','w',encoding='utf-8').write(h1)
io.open('test.html','w',encoding='utf-8').write(h1)
sw=io.open('sw.js',encoding='utf-8').read()
sw=sw.replace("'egxlens-pwa-v351'","'egxlens-pwa-v352'")
sw=sw.replace("'app.322a27b288.js'","'%s'"%fn)
io.open('sw.js','w',encoding='utf-8').write(sw)
io.open('version.json','w',encoding='utf-8').write('{"v": "4.7.81", "code": 349}\n')
print('BUNDLE',fn,'bytes',len(b2))
