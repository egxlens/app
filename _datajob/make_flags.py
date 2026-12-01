"""Builds flags.json: recent official disclosures per stock that can pressure price/support (headline-level only).
Kinds: halt, listing, rights, offer, lawsuit, auditor, acq. Nothing is inferred beyond the headline; direction of impact is never claimed."""
import json, re, sys, urllib.request, datetime
H = {'x-egx-bff-request': '1', 'x-egx-bff-client': 'web', 'Accept': 'application/json', 'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
DAYS = 30
today = datetime.date.today() if len(sys.argv) < 2 else datetime.date.fromisoformat(sys.argv[1])
frm = today - datetime.timedelta(days=DAYS + 3)
KINDS = [
    ('halt', r'Suspension of Trading|Trading Suspension|إيقاف التداول|ايقاف التداول'),
    ('listing', r'Listing Committee Decision|قرار لجنة القيد'),
    ('rights', r'Right[s]? Issue|Capital Increase|Increase (in|of) (the )?(Issued )?Capital|زيادة رأس المال|حقوق الاكتتاب'),
    ('offer', r'Offering|\bIPO\b|Placement|طرح'),
    ('lawsuit', r'Lawsuit|Litigation|دعوى'),
    ('auditor', r"Auditor.{0,3}s? (Reserv|Qualif)|Qualified Opinion|تحفظ"),
    ('acq', r'Acquisition|Merger|Tender Offer|استحواذ|اندماج'),
]
rows = []; pg = 1
while pg <= 30:
    body = {"marketSessionNews": False, "secIds": [3, 4, 5, 6, 7, 8, 16], "interval": 50, "pageNumber": pg, "pageSize": 100,
            "dateFrom": frm.isoformat(), "dateTo": today.isoformat(), "count": 50}
    req = urllib.request.Request('https://beta.egx.com.eg/api/bff/egx/news-search', json.dumps(body).encode(), H)
    d = json.load(urllib.request.urlopen(req, timeout=40))
    rows += d['data']
    if len(d['data']) < 100: break
    pg += 1
flags = {}
for x in rows:
    head = (x.get('heading') or '') + ' ' + (x.get('headingArabic') or '')
    kind = next((k for k, p in KINDS if re.search(p, head, re.I)), None)
    if not kind: continue
    syms = set(re.findall(r'\(([A-Z0-9]{2,6})\.CA', x.get('heading') or ''))
    for m in re.findall(r'\(([A-Z0-9]{2,6}\.CA(?:\s*-\s*[A-Z0-9]{2,6}\.CA)*)\)', x.get('heading') or ''):
        syms |= set(re.findall(r'([A-Z0-9]{2,6})\.CA', m))
    for s in syms:
        e = {'d': x['dateStamp'][:10], 'k': kind}
        L = flags.setdefault(s, [])
        if e not in L: L.append(e)
for s in flags: flags[s].sort(key=lambda e: e['d'], reverse=True)
out = {'v': 1, 'at': datetime.datetime.now().strftime('%Y-%m-%dT%H:%M:%S'), 'from': frm.isoformat(), 'to': today.isoformat(), 'days': DAYS, 'flags': dict(sorted(flags.items()))}
json.dump(out, open('flags.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(rows), 'rows;', len(flags), 'symbols;', sum(len(v) for v in flags.values()), 'flags')
