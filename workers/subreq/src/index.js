// egx-subreq: stores subscription requests and tells Ahmed about them.
const CORS = {
  'access-control-allow-origin': 'https://egxlens.github.io',
  'access-control-allow-headers': 'content-type',
  'access-control-allow-methods': 'POST, OPTIONS, GET, DELETE'
};
const json = (o, s) => new Response(JSON.stringify(o), {status: s || 200, headers: Object.assign({'content-type': 'application/json; charset=utf-8'}, CORS)});

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === 'OPTIONS') return new Response(null, {headers: CORS});

    if (request.method === 'POST' && url.pathname === '/req') {
      let b;
      try { b = await request.json(); } catch (e) { return json({ok: false, err: 'bad-json'}, 400); }
      const phone = String(b.phone || '').replace(/\D/g, '').slice(0, 15);
      if (!/^01\d{9}$/.test(phone)) return json({ok: false, err: 'bad-phone'}, 400);
      const rec = {
        name: String(b.name || '').slice(0, 60),
        phone: phone,
        pkg: String(b.pkg || '').slice(0, 30),
        price: String(b.price || '').slice(0, 10),
        code: String(b.code || '').slice(0, 12),
        ts: new Date().toISOString(),
        ua: (request.headers.get('user-agent') || '').slice(0, 90)
      };
      const id = 'r' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
      await env.SUBREQ.put('req:' + id, JSON.stringify(rec));
      await env.SUBREQ.put('last', JSON.stringify(Object.assign({id: id}, rec)));
      if (env.TG_TOKEN && env.TG_CHAT) {
        const text = 'طلب اشتراك جديد\n' + rec.name + '\n' + rec.phone + '\n' + rec.pkg + ' — ' + rec.price + ' ج\nكود: ' + rec.code + '\n' + rec.ts;
        try {
          await fetch('https://api.telegram.org/bot' + env.TG_TOKEN + '/sendMessage', {
            method: 'POST',
            headers: {'content-type': 'application/json'},
            body: JSON.stringify({chat_id: env.TG_CHAT, text: text})
          });
        } catch (e) {}
      }
      return json({ok: true, id: id});
    }

    if (request.method === 'GET' && url.pathname === '/list') {
      if (!env.ADMIN_KEY || url.searchParams.get('k') !== env.ADMIN_KEY) return json({ok: false, err: 'no'}, 403);
      const out = [];
      let cursor;
      do {
        const page = await env.SUBREQ.list({prefix: 'req:', cursor: cursor, limit: 100});
        for (const k of page.keys) {
          const v = await env.SUBREQ.get(k.name);
          if (v) out.push(JSON.parse(v));
        }
        cursor = page.list_complete ? null : page.cursor;
      } while (cursor);
      out.sort((a, b) => (a.ts < b.ts ? 1 : -1));
      return json({ok: true, count: out.length, requests: out});
    }

    if (request.method === 'GET' && url.pathname === '/last') {
      if (!env.ADMIN_KEY || url.searchParams.get('k') !== env.ADMIN_KEY) return json({ok: false, err: 'no'}, 403);
      const v = await env.SUBREQ.get('last');
      return json({ok: true, last: v ? JSON.parse(v) : null});
    }


    if (request.method === 'DELETE' && url.pathname === '/del') {
      if (!env.ADMIN_KEY || url.searchParams.get('k') !== env.ADMIN_KEY) return json({ok: false, err: 'no'}, 403);
      const id = url.searchParams.get('id');
      if (!id) return json({ok: false, err: 'no-id'}, 400);
      await env.SUBREQ.delete('req:' + id);
      const lastRaw = await env.SUBREQ.get('last');
      if (lastRaw) {
        try { if (JSON.parse(lastRaw).id === id) await env.SUBREQ.delete('last'); } catch (e) {}
      }
      return json({ok: true, deleted: id});
    }

    return json({ok: false, err: 'not-found'}, 404);
  }
};
