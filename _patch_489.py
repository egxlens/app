# -*- coding: utf-8 -*-
"""4.7.173: كارت «السعر والدخول» يعرض الدخول والوقف والهدف، ويقول «الهدف اتحقق» أو «الوقف اتضرب»
بدل ما يدعو للدخول بعد ما الحالة اتغيّرت."""
import io, json, os, hashlib
os.chdir('/downloads/rc2')
s = io.open('app.js', encoding='utf-8').read()

start = s.find("var sym=vv.sym, entry=st.entry;")
assert start > 0
mark = "if(_LP) paint(_LP); else line.textContent="
j = s.find(mark, start)
assert j > start
end = s.find("\n", j)
assert end > j

new = """var sym=vv.sym, entry=st.entry, stop=st.stop, target=st.target;
      var _pl=st.pl||null;
      if(stop==null&&_pl&&_pl.stop!=null) stop=_pl.stop;
      if(target==null&&_pl&&_pl.t1!=null) target=_pl.t1;
      if(entry==null&&_pl) entry=(_pl.e1!=null?_pl.e1:_pl.e0);
      var _head='';
      if(entry!=null) _head+='الدخول '+L(entry);
      if(stop!=null) _head+=(_head?' · ':'')+'الوقف '+L(stop);
      if(target!=null) _head+=(_head?' · ':'')+'الهدف '+L(target);
      var paint=function(pr){
        var el=document.querySelector('.egx-entryline'); if(!el) return;
        var p=pr&&pr[sym+'.CA']&&pr[sym+'.CA'].p;
        el.className='f egx-entryline'; el.style.color='';
        if(p==null){ el.textContent=_head+' · السعر الحالي مش متاح'; return; }
        var d=(p/entry-1)*100; var sign=d>0?'+':'';
        var pxTxt='السعر '+L(p)+' ('+L(sign+d.toFixed(1)+'%')+')';
        if(target!=null&&p>=target){
          el.textContent='الهدف اتحقق — '+pxTxt+' وصل الهدف '+L(target)+' · مفيش دخول جديد على السعر ده';
          el.className='f egx-entryline hit'; el.style.color='#ffd84a';
          return;
        }
        if(stop!=null&&p<stop){
          el.textContent='الوقف اتضرب — '+pxTxt+' تحت الوقف '+L(stop)+' · مفيش دخول جديد على السعر ده';
          el.className='f egx-entryline stopped'; el.style.color='#ff7b7b';
          return;
        }
        el.textContent=_head+' · '+pxTxt;
      };
      if(_LP) paint(_LP); else line.textContent=_head+' · السعر الحالي …';"""
s = s[:start] + new + s[end:]
io.open('app.js', 'w', encoding='utf-8').write(s)

h = io.open('index.html', encoding='utf-8').read()
assert h.count('app.js?v=4.7.172') == 1 and h.count("window.EGX_VER='4.7.172'") == 1
h = h.replace('app.js?v=4.7.172', 'app.js?v=4.7.173').replace("window.EGX_VER='4.7.172'", "window.EGX_VER='4.7.173'")
io.open('index.html', 'w', encoding='utf-8').write(h)
v = json.load(io.open('version.json', encoding='utf-8'))
v['v'] = '4.7.173'; v['code'] = 273
io.open('version.json', 'w', encoding='utf-8').write(json.dumps(v, ensure_ascii=False))
print('app sha', hashlib.sha256(s.encode()).hexdigest())
print('index sha', hashlib.sha256(h.encode()).hexdigest())
