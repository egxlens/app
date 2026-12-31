# -*- coding: utf-8 -*-
"""4.7.174: الكارت بيقرّب المستويات لرقمين عشريين زي باقي الشاشة، و«الهدف اتحقق» بيتفعّل
لو السعر وصل الهدف أو كان قريب منه بفارق تقريب (٠.٠٥٪) — عشان ميقعدش يدعو لدخول عند الهدف."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

old = """      var _head='';
      if(entry!=null) _head+='الدخول '+L(entry);
      if(stop!=null) _head+=(_head?' · ':'')+'الوقف '+L(stop);
      if(target!=null) _head+=(_head?' · ':'')+'الهدف '+L(target);"""
assert s.count(old) == 1
new = """      var _fmt=function(x){ if(x==null||!isFinite(Number(x))) return '—'; var n=Number(x);
        return String(n>=1?(Math.round(n*100)/100):(Math.round(n*1000)/1000)); };
      var _head='';
      if(entry!=null) _head+='الدخول '+L(_fmt(entry));
      if(stop!=null) _head+=(_head?' · ':'')+'الوقف '+L(_fmt(stop));
      if(target!=null) _head+=(_head?' · ':'')+'الهدف '+L(_fmt(target));"""
s = s.replace(old, new, 1)

old2 = "        if(target!=null&&p>=target){"
assert s.count(old2) == 1
new2 = "        if(target!=null&&p>=target-target*0.0005){"
s = s.replace(old2, new2, 1)

old3 = "          el.textContent='الهدف اتحقق — '+pxTxt+' وصل الهدف '+L(target)+' · مفيش دخول جديد على السعر ده';"
assert s.count(old3) == 1
new3 = "          el.textContent='الهدف اتحقق — '+pxTxt+' · الهدف '+L(_fmt(target))+' · مفيش دخول جديد على السعر ده';"
s = s.replace(old3, new3, 1)

old4 = "        if(stop!=null&&p<stop){"
assert s.count(old4) == 1
s = s.replace(old4, "        if(stop!=null&&p<=stop){", 1)
old5 = "          el.textContent='الوقف اتضرب — '+pxTxt+' تحت الوقف '+L(stop)+' · مفيش دخول جديد على السعر ده';"
assert s.count(old5) == 1
s = s.replace(old5, "          el.textContent='الوقف اتضرب — '+pxTxt+' · الوقف '+L(_fmt(stop))+' · مفيش دخول جديد على السعر ده';", 1)
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.173') == 1 and h.count("window.EGX_VER='4.7.173'") == 1
h = h.replace('app.js?v=4.7.173', 'app.js?v=4.7.174').replace("window.EGX_VER='4.7.173'", "window.EGX_VER='4.7.174'")
io.open('index.html', 'w', encoding='utf-8').write(h)
v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.174'; v['code'] = 274
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
