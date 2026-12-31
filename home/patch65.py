#!/usr/bin/env python3
"""4.6.65: whistle screen says what it is, and each row carries a trend tag."""
import io, sys

P = 'index.html'
d = io.open(P, encoding='utf-8').read()
orig = d

def rep(old, new, n=1, label=''):
    global d
    c = d.count(old)
    if c != n:
        sys.exit('PATCH FAIL %s: found %d, expected %d' % (label, c, n))
    d = d.replace(old, new)
    print('ok', label)

# 1) CSS: the tag keeps its own fixed slot so the price column never moves.
rep('.egx-zl-r small{color:#f5c842;font-size:12px}',
    '.egx-zl-r small{color:#f5c842;font-size:12px}'
    '.egx-zl-t{flex:0 0 44px;font-style:normal;font-size:10.5px;line-height:1;text-align:center;white-space:nowrap;opacity:.9}'
    '.egx-zl-t.up{color:var(--r-up,#3ddc97)}'
    '.egx-zl-t.dn{color:var(--r-dn,#f08a8a)}'
    '.egx-zl-t.fl{color:var(--ink2)}',
    1, 'css')

# 2) Header of the list.
rep('l.default.createElement("b",null,"أسهم جوه منطقة الدخول")',
    'l.default.createElement("b",null,"قريب من نطاق سعر")',
    1, 'header')

# 3) Empty state follows the same rename.
rep('"مفيش أسهم جوه منطقة الدخول دلوقتي."',
    '"مفيش أسهم قريبة من نطاق السعر دلوقتي."',
    1, 'empty')

# 4) Trend map state, read from the same snapshot the list already loads.
rep(',[z,sz]=l.default.useState(rd),[all,sa]=l.default.useState(!1);',
    ',rdT=()=>{try{let j=JSON.parse(localStorage.getItem(Nh)||"null");return j&&j.TREND&&j.TREND.t?j.TREND.t:null}catch{return null}},'
    '[tr,st]=l.default.useState(rdT),[all,sa]=l.default.useState(!1);',
    1, 'state')

rep('ok&&j&&j.ZONES&&j.ZONES.date===j.SNIPER_LAST_DATE&&sz(j.ZONES)}).catch',
    'ok&&j&&j.ZONES&&j.ZONES.date===j.SNIPER_LAST_DATE&&sz(j.ZONES),ok&&j&&j.TREND&&j.TREND.t&&st(j.TREND.t)}).catch',
    1, 'fetch')

# 5) The tag itself, between ticker and price.
rep('l.default.createElement("b",{dir:"ltr"},r.k),l.default.createElement("span",{dir:"ltr"},R(r.p))',
    'l.default.createElement("b",{dir:"ltr"},r.k),'
    'l.default.createElement("i",{className:"egx-zl-t "+(tr&&tr[r.k]===2?"up":tr&&tr[r.k]===0?"dn":"fl"),dir:"rtl"},'
    'tr&&tr[r.k]===2?"صاعد":tr&&tr[r.k]===0?"هابط":tr&&tr[r.k]===1?"متذبذب":""),'
    'l.default.createElement("span",{dir:"ltr"},R(r.p))',
    1, 'row')

# 6) Footnote: the zone description was wrong (the top of the zone is the 30-session low x1.03, not the 20-day average),
#    and the quiet warning line the screen needs goes in the same single footnote.
rep('". المنطقة من أدنى سعر في آخر ٣٠ جلسة لحد متوسط ٢٠ يوم. تعليمي، مش توصية."',
    '". المنطقة من أدنى سعر في آخر ٣٠ جلسة لحد أعلى منه بـ٣٪. '
    'القرب من نطاق السعر مش تأكيد دخول، شوف الترند والسيولة. تعليمي، مش توصية."',
    1, 'footnote')

io.open(P, 'w', encoding='utf-8').write(d)
print('written', len(orig), '->', len(d))
