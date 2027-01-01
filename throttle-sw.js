/* Temporary test helper: emulates a slow 3G connection (400 ms latency, ~50 KB/s). */
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
var LAT = 400, RATE = 50 * 1024;
self.addEventListener('fetch', function (ev) {
  var u = new URL(ev.request.url);
  if (u.origin !== location.origin) return;
  if (ev.request.method !== 'GET') return;
  ev.respondWith((async function () {
    await new Promise(function (r) { setTimeout(r, LAT); });
    var res;
    try { res = await fetch(ev.request.url, { cache: 'reload' }); }
    catch (e) { return new Response('', { status: 504 }); }
    var buf;
    try { buf = await res.arrayBuffer(); } catch (e) { return res; }
    var total = buf.byteLength, step = Math.max(1024, Math.round(RATE / 20)), sent = 0;
    var stream = new ReadableStream({
      async pull(ctrl) {
        if (sent >= total) { ctrl.close(); return; }
        var end = Math.min(total, sent + step);
        ctrl.enqueue(new Uint8Array(buf.slice(sent, end)));
        sent = end;
        await new Promise(function (r) { setTimeout(r, 50); });
      }
    });
    var hd = new Headers();
    try { res.headers.forEach(function (v, k) { hd.set(k, v); }); } catch (e) {}
    /* the body is already decompressed here, so the encoding and length headers must go */
    hd.delete('content-encoding'); hd.delete('content-length'); hd.delete('transfer-encoding');
    return new Response(stream, { status: res.status, statusText: res.statusText, headers: hd });
  })());
});
