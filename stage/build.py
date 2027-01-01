#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild stage/index.html from snap.json + bars/*.json.

Rule (Ahmed, 1 Jan 2027): two or three consecutive green candles ending on the
last bar, plus either a break of the 10-bar high or a bounce off the 10-bar low
(within 1.5%). Ranked by green count, then move, then liquidity.
The page is a review preview only; it does not touch the live app.
"""
import json, os, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

GREEN_MIN, GREEN_MAX, BOUNCE = 2, 3, 1.015
names = json.load(open('names.json', encoding='utf-8'))
snap = json.load(open('snap.json', encoding='utf-8'))
px = snap.get('EGX_SNAPSHOT_PRICES') or {}

def load(sym):
    p = os.path.join('bars', sym + '.json')
    if not os.path.exists(p):
        return []
    d = json.load(open(p, encoding='utf-8'))
    return d.get('bars') or []

rows = []
for f in glob.glob('bars/*.json'):
    sym = os.path.basename(f)[:-5]
    b = load(sym)
    if len(b) < 14:
        continue
    green = 0
    for r in reversed(b):
        if float(r[4]) > float(r[1]):
            green += 1
        else:
            break
    last = b[-1]
    close = float(last[4])
    prev = b[-11:-1]
    hi10 = max(float(r[2]) for r in prev)
    lo10 = min(float(r[3]) for r in prev)
    kind = None
    level = None
    if close > hi10:
        kind, level = 'كسر مستوى', round(hi10, 2)
    elif float(last[3]) <= lo10 * BOUNCE:
        kind, level = 'ارتداد من دعم', round(lo10, 2)
    base = float(b[-1 - green][4]) if len(b) > green else close
    move = (close / base - 1) * 100 if base else 0
    liq = float(last[5] or 0) * close
    rows.append(dict(sym=sym, name=names.get(sym, sym), green=green, kind=kind, level=level,
                     close=close, move=move, liq=liq, date=str(last[0])))

def qualifies(r):
    return r['kind'] and GREEN_MIN <= r['green'] <= GREEN_MAX

picks = sorted([r for r in rows if qualifies(r)],
               key=lambda r: (-r['green'], -r['move'], -r['liq']))
by = {r['sym']: r for r in rows}
last_date = max((r['date'] for r in rows), default='')
def dmy(d):
    return '%s/%s/%s' % (d[6:8], d[4:6], d[0:4]) if len(d) == 8 else d
snap_date = (snap.get('STATES') or {}).get('date') or snap.get('SNIPER_LAST_DATE') or ''

def num(v):
    s = ('%.2f' % v).rstrip('0').rstrip('.')
    return s

def card(r, i):
    return f'''    <div class="pick">
      <div class="ptop"><span class="sym">{r["sym"]}</span><span class="nm">{r["name"]}</span><span class="rank">{i}</span></div>
      <div class="grid">
        <span><i>شموع خضرا</i><b class="g" dir="ltr">{r["green"]}</b></span>
        <span><i>{r["kind"]}</i><b dir="ltr">{num(r["level"])}</b></span>
        <span><i>الحركة</i><b class="{'g' if r['move'] >= 0 else 'r'}" dir="ltr">{r["move"]:+.2f}%</b></span>
      </div>
      <div class="pfoot"><span dir="ltr">إغلاق</span> {num(r["close"])} · {dmy(r["date"])[0:5]}</div>
    </div>
'''

def green_word(g):
    return {0: 'مفيش شمعة خضرا', 1: 'شمعة خضرا واحدة', 2: 'شمعتين خضرا'}.get(g, f'{g} شموع خضرا')

def four_row(sym):
    r = by.get(sym)
    if not r:
        return f'''      <div class="frow no"><span class="fsym">{sym}</span><span class="fnm">—</span><span class="fwhy">مفيش شموع متاحة</span><span class="fmark">⚠️</span></div>
'''
    ok = qualifies(r)
    if ok:
        why = f'{r["kind"]} · {green_word(r["green"])}'
    elif r['green'] == 0:
        why = 'آخر شمعة حمرا · مفيش شمعة خضرا'
    elif r['green'] == 1:
        why = 'شمعة خضرا واحدة بس · مفيش كسر ولا ارتداد'
    else:
        why = f'مفيش كسر ولا ارتداد · {green_word(r["green"])}'
    return f'''      <div class="frow {'ok' if ok else 'no'}">
        <span class="fsym">{sym}</span>
        <span class="fnm">{r["name"]}</span>
        <span class="fwhy">{why}</span>
        <span class="fmark">{'✅' if ok else '⚠️'}</span>
      </div>
'''

FOUR = ['CCAP', 'SVCE', 'ELEC', 'KABO']
head = open('stage/_head.html', encoding='utf-8').read() if os.path.exists('stage/_head.html') else None

body = [head]
body.append('<h2>فرص دخول</h2>\n')
body.append('<p class="note">الفلتر اتحسب على آخر شموع متاحة (<b>%s</b>)، والأسعار من لقطة %s. الترتيب: عدد الشموع الخضرا، بعدين قوة الحركة، بعدين السيولة.</p>\n'
            % (dmy(last_date), snap_date))
body.append('<div class="list">\n')
for i, r in enumerate(picks, 1):
    body.append(card(r, i))
body.append('</div>\n\n<h2>الأسهم الأربعة اللي أحمد قال عليها</h2>\n<div class="four">\n')
for s in FOUR:
    body.append(four_row(s))
body.append('</div>\n\n<p class="foot">معاينة داخلية — مش منشورة على الموقع ولا بتغيّر صفحة القناص الحالية.</p>\n</body>\n</html>\n')
open('stage/index.html', 'w', encoding='utf-8').write(''.join(body))
print(json.dumps({'bars_last': last_date, 'snap': snap_date, 'qualified': len(picks),
                  'top': [(r['sym'], r['green'], r['kind'], round(r['move'], 2)) for r in picks[:12]],
                  'four': [(s, (by.get(s) or {}).get('green'), (by.get(s) or {}).get('kind')) for s in FOUR]},
                 ensure_ascii=False, indent=1))
