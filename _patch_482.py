# -*- coding: utf-8 -*-
"""4.7.166: سهم من غير شموع (TWSA/UEGC وأمثالهم) — الحالة الواضحة تاخد مكان الشارت
بحجم مناسب بدل ما تسيب صندوق ٣٠٠ بكسل فاضي، والنص ميقولش حاجة مش موجودة."""
import io, json, os
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

old = """  function say(sk,t){
    if(msg===t) return;
    msg=t;
    sk.innerHTML='<span>'+t+'</span>';
    sk.style.opacity='1';
  }"""
new = """  function say(sk,t){
    if(msg===t) return;
    msg=t;
    sk.innerHTML='<span>'+t+'</span>';
    sk.style.opacity='1';
    sk.style.height='auto';
    sk.style.minHeight='0';
    sk.style.padding='20px 14px';
    sk.style.background='rgba(255,255,255,.045)';
    sk.style.animation='none';
  }"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

assert s.count("'مفيش شموع محفوظة للسهم ده — المستويات والخطة تحت متاحة عادي.'") == 1
s = s.replace("'مفيش شموع محفوظة للسهم ده — المستويات والخطة تحت متاحة عادي.'",
              "'مفيش شموع محفوظة للسهم ده — الشارت مش متاح.'", 1)
assert s.count("'الشارت بيتأخر في التحميل — المستويات والخطة تحت متاحة عادي.'") == 1
s = s.replace("'الشارت بيتأخر في التحميل — المستويات والخطة تحت متاحة عادي.'",
              "'الشارت بيتأخر في التحميل — جرّب تحديث الصفحة بعد شوية.'", 1)
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.165') == 1 and h.count("window.EGX_VER='4.7.165'") == 1
h = h.replace('app.js?v=4.7.165', 'app.js?v=4.7.166').replace("window.EGX_VER='4.7.165'", "window.EGX_VER='4.7.166'")
io.open('index.html', 'w', encoding='utf-8').write(h)

v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.166'; v['code'] = 266
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
import hashlib
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
