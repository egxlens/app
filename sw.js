/* 31 Dec 2026 (أحمد): عامل الخدمة القديم بيتقتل نفسه.
   أول ما يتركّب ويتنشّط: يمسح كل الكاش اللي تحت إيده، يلغي تسجيل نفسه،
   ويعيد تحميل أي تاب مفتوح عشان يشوف الصفحة الجديدة. مفيش أي كاش جديد. */
self.addEventListener('install', function(e){ self.skipWaiting(); });

self.addEventListener('activate', function(e){
  e.waitUntil((async function(){
    try{
      var ks = await caches.keys();
      await Promise.all(ks.map(function(k){ return caches.delete(k); }));
    }catch(err){}
    try{ await self.registration.unregister(); }catch(err){}
    try{
      var cs = await self.clients.matchAll({type:'window', includeUncontrolled:true});
      cs.forEach(function(c){ try{ c.navigate(c.url); }catch(err){} });
    }catch(err){}
  })());
});

/* مفيش اعتراض لأي طلب — الصفحة تروح للشبكة على طول */
self.addEventListener('fetch', function(){});
