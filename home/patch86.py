import io,hashlib,sys
src='app.d96783bdd6.js'
d=io.open(src,encoding='utf-8').read()
def esc(s): return ''.join(c if ord(c)<128 else '\\u%04x'%ord(c) for c in s)
def rep(old,new,label):
    global d
    o,n=esc(old),esc(new)
    c=d.count(o)
    if c!=1: sys.exit('anchor %s count %d'%(label,c))
    d=d.replace(o,n,1)

# A) sniper card small line: literal contains a middle dot written as \xb7 in the bundle
pre=esc("فرص النهارده")
if d.count(pre)!=1: sys.exit('A prefix count %d'%d.count(pre))
i=d.find(pre)
q1=d.rfind('"',0,i); q2=d.find('"',i)
oldlit=d[q1:q2+1]
d=d[:q1]+'"'+esc("فرص جلسة ")+'",egxDrillLabel(egxDrillSession())," \\u00b7 "'+d[q2+1:]
print('A replaced:',oldlit[:40])

# B) zone header
rep('"دخول النهاردة"','"دخول جلسة ",egxDrillLabel(egxDrillSession())','zone header')
# C) zone empty line
rep('"مفيش أسهم من غير دخول النهاردة."','"مفيش أسهم من غير دخول في جلسة "+egxDrillLabel(egxDrillSession())+"."','zone empty')
# D) accumulation card
rep('en.length===1?"سهم دخل منطقة التجميع النهاردة":en.length+" أسهم دخلوا منطقة التجميع النهاردة"',
    'en.length===1?"سهم دخل منطقة التجميع في جلسة "+egxDrillLabel(egxDrillSession()):en.length+" أسهم دخلوا منطقة التجميع في جلسة "+egxDrillLabel(egxDrillSession())','accum card')

if d.count('"4.7.85"')!=1: sys.exit('version anchor')
d=d.replace('"4.7.85"','"4.7.86"',1)
h=hashlib.sha1(d.encode('utf-8')).hexdigest()[:10]
fn='app.%s.js'%h
io.open(fn,'w',encoding='utf-8').write(d)
h1=io.open('index.html',encoding='utf-8').read()
if h1.count('app.d96783bdd6.js')!=1: sys.exit('index ref')
io.open('index.html','w',encoding='utf-8').write(h1.replace('app.d96783bdd6.js',fn))
sw=io.open('sw.js',encoding='utf-8').read()
sw=sw.replace("'egxlens-pwa-v356'","'egxlens-pwa-v357'").replace("'app.d96783bdd6.js'","'%s'"%fn)
io.open('sw.js','w',encoding='utf-8').write(sw)
io.open('version.json','w',encoding='utf-8').write('{"v": "4.7.86", "code": 354}\n')
print('BUNDLE',fn,len(d))
