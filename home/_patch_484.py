# -*- coding: utf-8 -*-
"""4.7.168: هيرو السهم اللي مالهوش شموع — التاريخ في سطر لوحده زي باقي الأسهم،
ومبيظهرش إلا بعد ما نتأكد إن هيرو التطبيق مش جاي (مفيش وميض ولا هيرو مكرر)."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

# 1) wait for the app's own hero before injecting ours
old_wait = """      if(pane.querySelector('.egx-hero')){ kill(); return; }
      var ex=document.getElementById('egx-hero2');
      if(ex && ex.getAttribute('data-sym')===s && pane.contains(ex)) return;
      kill();"""
new_wait = """      if(pane.querySelector('.egx-hero')){ kill(); since=0; return; }
      var ex=document.getElementById('egx-hero2');
      if(ex && ex.getAttribute('data-sym')===s && pane.contains(ex)) return;
      if(!since) since=Date.now();
      if(Date.now()-since<1800) return;
      kill();"""
assert s.count(old_wait) == 1
s = s.replace(old_wait, new_wait, 1)

assert s.count("  var snap=null, busy=false;") == 1
s = s.replace("  var snap=null, busy=false;", "  var snap=null, busy=false, since=0;", 1)

# 2) date on its own line
old_date = """+'<div class="egx-hero-date">'+(d?('إغلاق '+adate(d)):'')+'</div>';"""
new_date = """+'<div class="egx-hero-date" style="flex:1 1 100%;margin-top:2px">'+(d?('إغلاق '+adate(d)):'')+'</div>';"""
assert s.count(old_date) == 1
s = s.replace(old_date, new_date, 1)
old_delay = """+'<div class="egx-delay">أسعار متأخرة ١٥ دقيقة</div>'"""
new_delay = """+'<div class="egx-delay" style="flex:1 1 100%">أسعار متأخرة ١٥ دقيقة</div>'"""
assert s.count(old_delay) == 1
s = s.replace(old_delay, new_delay, 1)

io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.167') == 1 and h.count("window.EGX_VER='4.7.167'") == 1
h = h.replace('app.js?v=4.7.167', 'app.js?v=4.7.168').replace("window.EGX_VER='4.7.167'", "window.EGX_VER='4.7.168'")
io.open('index.html', 'w', encoding='utf-8').write(h)
v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.168'; v['code'] = 268
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
