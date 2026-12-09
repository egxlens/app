import io,hashlib,sys
src='app.4688e3771e.js'
d=io.open(src,encoding='utf-8').read()
def esc(s): return ''.join(c if ord(c)<128 else '\\u%04x'%ord(c) for c in s)
def rep(old,new,label):
    global d
    o,n=esc(old),esc(new)
    c=d.count(o)
    if c!=1: sys.exit('anchor %s count %d'%(label,c))
    d=d.replace(o,n,1)

# 1) session anchoring helpers
rep('function egxDrillDay(){try{return new Date().toLocaleDateString("en-CA",{timeZone:"Africa/Cairo"})}catch(e){return new Date().toISOString().slice(0,10)}}',
'''function egxDrillToday(){try{return new Date().toLocaleDateString("en-CA",{timeZone:"Africa/Cairo"})}catch(e){return new Date().toISOString().slice(0,10)}}
function egxDrillIso(ms){try{return new Date(ms).toLocaleDateString("en-CA",{timeZone:"Africa/Cairo"})}catch(e){return new Date(ms).toISOString().slice(0,10)}}
function egxDrillMins(){try{var p=new Intl.DateTimeFormat("en-GB",{timeZone:"Africa/Cairo",hour:"2-digit",minute:"2-digit",hour12:false}).format(new Date()).split(":");return (+p[0])*60+(+p[1])}catch(e){return 960}}
function egxDrillCalClosed(){var t=egxDrillToday();if(egxDrillMins()>=960)return t;var d=new Date(t+"T00:00:00Z");d.setUTCDate(d.getUTCDate()-1);return d.toISOString().slice(0,10)}
function egxDrillSession(){var cal=egxDrillCalClosed();try{if(typeof mt!=="undefined"&&mt&&/^\\d{4}-\\d{2}-\\d{2}$/.test(mt)){if(mt<=cal)return ((Date.parse(cal)-Date.parse(mt))/864e5>5)?cal:mt;return cal}}catch(e){}return cal}
function egxDrillLabel(d){try{return new Date(d+"T12:00:00Z").toLocaleDateString("ar-EG",{day:"numeric",month:"long"})}catch(e){return d}}''','helpers')

# 2) day label in the component
rep('var day=egxDrillDay();','var day=egxDrillSession();var dLabel=egxDrillLabel(day);','day')

# 3) only closed sessions feed the question
i=d.find('var cut=b.length-4;')
endmark='if(cut<45||cut>=b.length){step();return}'
j=d.find(endmark,i)
if i<0 or j<0: sys.exit('cut block not found')
old_seg=d[i:j+len(endmark)]
new_seg=('var last=-1;\n'
         '          for(var q=b.length-1;q>=0;q--){if(egxDrillIso(b[q].t)<=day){last=q;break}}\n'
         '          if(last<48){step();return}\n'
         '          var cut=last-3;\n'
         '          if(s.day===day&&s.cutT){\n'
         '            for(var j2=last;j2>=0;j2--)if(b[j2].t===s.cutT){cut=j2;break}\n'
         '          }\n'
         '          '+endmark)
d=d[:i]+new_seg+d[j+len(endmark):]

# 4) copy: the label names the session, not "today"
rep('"شارت سؤال اليوم"','"شارت سؤال الجلسة"','chart aria')
rep('" سؤال اليوم"),','" سؤال جلسة ",dLabel),','card title')
rep('"سؤال اليوم · ",new Date().toLocaleDateString("ar-EG",{day:"numeric",month:"long"})','"سؤال جلسة ",dLabel','overlay title')
rep('"aria-label":"سؤال اليوم"','"aria-label":"سؤال الجلسة"','dialog aria')
rep('"مقدرناش نجهز سؤال النهاردة. جرّب تاني بعد شوية."','"مقدرناش نجهز سؤال الجلسة. جرّب تاني بعد شوية."','error')
rep('"تمرين قراءة شارت من دفتر الكورس. كل رقم هنا من الشارت نفسه، والسؤال بيتغير كل يوم."','"تمرين قراءة شارت من دفتر الكورس. كل رقم هنا من الشارت نفسه، والسؤال بيتغير مع كل جلسة بعد ما تقفل."','footer')
rep('"سؤال جديد بكرة. الأسئلة اللي فاتت مش محفوظة عشان تفضل تجرّب من غير مقارنة."','"سؤال جديد بعد ما الجلسة الجاية تقفل. الأسئلة اللي فاتت مش محفوظة عشان تفضل تجرّب من غير مقارنة."','next line')
rep('var hid=bars.length-1-cut;','var hid=fut.length;','hidden count')

# 5) version
if d.count('"4.7.84"')!=1: sys.exit('version anchor')
d=d.replace('"4.7.84"','"4.7.85"',1)
h=hashlib.sha1(d.encode('utf-8')).hexdigest()[:10]
fn='app.%s.js'%h
io.open(fn,'w',encoding='utf-8').write(d)
h1=io.open('index.html',encoding='utf-8').read()
if h1.count('app.4688e3771e.js')!=1: sys.exit('index ref')
io.open('index.html','w',encoding='utf-8').write(h1.replace('app.4688e3771e.js',fn))
sw=io.open('sw.js',encoding='utf-8').read()
sw=sw.replace("'egxlens-pwa-v355'","'egxlens-pwa-v356'").replace("'app.4688e3771e.js'","'%s'"%fn)
io.open('sw.js','w',encoding='utf-8').write(sw)
io.open('version.json','w',encoding='utf-8').write('{"v": "4.7.85", "code": 353}\n')
print('BUNDLE',fn,len(d))
