"""أثر فلتر اتجاه السوق: دخول عشوائي وارتداد، مقسومين على حالة السوق (مؤشر متساوي الأوزان فوق/تحت متوسطه 50)."""
import json, os, statistics as st
repo='/downloads/rc2'
ATR_N=14
series={}
for fn in sorted(os.listdir(repo+'/hist')):
    if not fn.endswith('.json') or fn=='index.json': continue
    d=json.load(open(repo+'/hist/'+fn,encoding='utf-8'))
    b=d.get('sessions') or []
    if len(b)>=300: series[d.get('symbol') or fn[:-5]]=b
dates=[x['date'] for x in list(series.values())[0]]
idx={d:i for i,d in enumerate(dates)}
maps={s:{x['date']:float(x['close']) for x in b} for s,b in series.items()}
eq=[]
for d in dates:
    vals=[m[d]/m[dates[0]] for m in maps.values() if d in m and m.get(dates[0])]
    eq.append(sum(vals)/len(vals) if vals else None)
ma50=[None]*len(eq)
for i in range(49,len(eq)):
    seg=[x for x in eq[i-49:i+1] if x]
    if len(seg)==50: ma50[i]=sum(seg)/50
def atr_at(b,i):
    seg=b[i-ATR_N:i]
    return sum(float(x['high'])-float(x['low']) for x in seg)/ATR_N if len(seg)==ATR_N else None
def sim(b,i,e,stop,tgt):
    risk=e-stop
    for j in range(i+1,len(b)):
        if float(b[j]['low'])<=stop: return (stop-e)/e*100,(stop-e)/risk
        if float(b[j]['high'])>=tgt: return (tgt-e)/e*100,(tgt-e)/risk
    last=float(b[-1]['close']); return (last-e)/e*100,(last-e)/risk
def stats(rows):
    if not rows: return None
    half=len(rows)//2
    return dict(n=len(rows), win=round(100*sum(1 for x in rows if x[1]>0)/len(rows),1),
                avgR=round(sum(x[1] for x in rows)/len(rows),2), net=round(sum(x[0] for x in rows)/len(rows),2),
                h1=round(sum(x[1] for x in rows[:half])/max(len(rows[:half]),1),2),
                h2=round(sum(x[1] for x in rows[half:])/max(len(rows[half:]),1),2))
buckets={'base_up':[], 'base_dn':[], 'bounce_up':[], 'bounce_dn':[]}
for sym,b in series.items():
    for i in range(ATR_N+25,len(b)):
        d=b[i]['date']
        if d not in idx: continue
        k=idx[d]
        if ma50[k] is None or eq[k] is None: continue
        up = eq[k] > ma50[k]
        e=float(b[i]['close']); atr=atr_at(b,i)
        if not atr or e<=0: continue
        stop=max(e-1.5*atr, e*0.92)
        if stop<e:
            r=sim(b,i,e,stop,e+2*(e-stop))
            if r: buckets['base_up' if up else 'base_dn'].append(r)
        cl=[float(x['close']) for x in b[:i]]; lo=[float(x['low']) for x in b[:i]]
        ma20=sum(cl[-20:])/20
        if (cl[-1]<cl[-2]<cl[-3]<cl[-4] or e<ma20-2*atr) and e>cl[-1]:
            stop=max(min(lo[-5:])-atr, e-1.5*atr, e*0.92)
            if stop<e:
                r=sim(b,i,e,stop,e+2*(e-stop))
                if r: buckets['bounce_up' if up else 'bounce_dn'].append(r)
out={k:stats(v) for k,v in buckets.items()}
for k,v in out.items(): print(k, v)
json.dump(out, open('/downloads/regime_study.json','w'), ensure_ascii=False, indent=1)
