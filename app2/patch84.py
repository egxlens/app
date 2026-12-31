import io,hashlib,sys,re
src='app.d2155787b7.js'
d=io.open(src,encoding='utf-8').read()
def esc(s): return ''.join(c if ord(c)<128 else '\\u%04x'%ord(c) for c in s)
old_plain="ممكن تجني جزء من الربح عند ٣–٥٪ وتأمّن فلوسك."
new_plain="ممكن تبيع جزء من أسهمك لما تكون كاسب ٣–٥٪، وتأمّن الباقي."
o,n=esc(old_plain),esc(new_plain)
if d.count(o)!=1: sys.exit('anchor count %d'%d.count(o))
d=d.replace(o,n,1)
if d.count('"4.7.83"')!=1: sys.exit('version anchor')
d=d.replace('"4.7.83"','"4.7.84"',1)
h=hashlib.sha1(d.encode('utf-8')).hexdigest()[:10]
fn='app.%s.js'%h
io.open(fn,'w',encoding='utf-8').write(d)
h1=io.open('index.html',encoding='utf-8').read()
if h1.count('app.d2155787b7.js')!=1: sys.exit('index ref')
io.open('index.html','w',encoding='utf-8').write(h1.replace('app.d2155787b7.js',fn))
sw=io.open('sw.js',encoding='utf-8').read()
sw=sw.replace("'egxlens-pwa-v354'","'egxlens-pwa-v355'").replace("'app.d2155787b7.js'","'%s'"%fn)
io.open('sw.js','w',encoding='utf-8').write(sw)
io.open('version.json','w',encoding='utf-8').write('{"v": "4.7.84", "code": 352}\n')
print('BUNDLE',fn,len(d))
