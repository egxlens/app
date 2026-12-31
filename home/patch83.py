import io,hashlib,sys
src='app.59140cfd52.js'
d=io.open(src,encoding='utf-8').read()
def esc(s): return ''.join(c if ord(c)<128 else '\\u%04x'%ord(c) for c in s)
def rep(old,new):
    global d
    o,n=esc(old),esc(new)
    c=d.count(o)
    if c!=1: sys.exit('anchor count %d for %r'%(c,old[:50]))
    d=d.replace(o,n,1)

rep('''    var rows=[
      {k:"k",t:"لو كسر",c:"قفل تحت ",v:Et(sp),a:"الخطة بتخلص عند الوقف. متزوّدش، ومتحاولش تعوّض في نفس اليوم."},
      {k:"b",t:"لو ارتد",c:"نزل قرب الوقف ورجع قفل فوق ",v:Et(en),a:"الدخول بيتفعّل من جديد، والهدف "+Et(t1)+" زي ما هو."},
      {k:"s",t:"لو ثبت",c:"فضل بين الوقف والـ",v:Et(en),a:"مفيش صفقة. الدخول ما اتفعّلش، استنى الإغلاق."}
    ];''',
'''    var rows=[
      {k:"k",t:"لو كسر",c:"لو السعر قفل تحت الوقف ("+Et(sp)+")",a:"الخطة بتخلص هنا: تخرج، ومتزوّدش، ومتحاولش تعوّض في نفس اليوم."},
      {k:"b",t:"لو ارتد",c:"لو نزل ناحية الوقف ("+Et(sp)+") ورجع قفل فوق الدخول ("+Et(en)+")",a:"الدخول بيتفعّل من جديد، والهدف ("+Et(t1)+") زي ما هو."},
      {k:"s",t:"لو ثبت",c:"لو فضل بين الوقف ("+Et(sp)+") والدخول ("+Et(en)+")",a:"مفيش صفقة لسه: الدخول ما اتفعّلش، استنى الإغلاق."}
    ];''')

rep('''          X.default.createElement("span",null,r.c,X.default.createElement("b",{dir:"ltr"}," ",r.v)," — ",r.a)''',
'''          X.default.createElement("span",null,r.c," — ",r.a)''')

rep('"التلات سيناريوهات من مستويات الخطة نفسها اللي فوق — كل واحد وليه قراره."',
    '"التلات حالات دي من نفس أرقام الخطة اللي فوق، وكل حالة وليها قرارها."')

if d.count('"4.7.82"')!=1: sys.exit('version anchor')
d=d.replace('"4.7.82"','"4.7.83"',1)
h=hashlib.sha1(d.encode('utf-8')).hexdigest()[:10]
fn='app.%s.js'%h
io.open(fn,'w',encoding='utf-8').write(d)
h1=io.open('index.html',encoding='utf-8').read()
if h1.count('app.59140cfd52.js')!=1: sys.exit('index ref')
io.open('index.html','w',encoding='utf-8').write(h1.replace('app.59140cfd52.js',fn))
sw=io.open('sw.js',encoding='utf-8').read()
sw=sw.replace("'egxlens-pwa-v353'","'egxlens-pwa-v354'").replace("'app.59140cfd52.js'","'%s'"%fn)
io.open('sw.js','w',encoding='utf-8').write(sw)
io.open('version.json','w',encoding='utf-8').write('{"v": "4.7.83", "code": 351}\n')
print('BUNDLE',fn,len(d))
