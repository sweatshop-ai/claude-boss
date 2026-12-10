import json,collections,datetime as dt,sys,bisect
S=sys.argv[1]
ss=[json.loads(l) for l in open(S+'/sessions.jsonl')]
ts=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
# validity: worker msgs reaching boss vs tracked activity
act=collections.defaultdict(list)
for s in ss:
    ds=s['dispatches']
    for i,d in enumerate(ds):
        e=ds[i+1][0] if i+1<len(ds) else s['end']
        for x,y,c in s['segs']:
            if c=='idle': continue
            x2,y2=max(x,d[0]),min(y,e)
            if y2>x2: act[d[2]].append((x2,y2))
def merged(l):
    l=sorted(l);o=[]
    for a,b in l:
        if o and a<=o[-1][1]+120: o[-1][1]=max(o[-1][1],b)
        else: o.append([a,b])
    return o
R=collections.Counter();N=collections.Counter()
for s in ss:
    regs=[r for r in s['boss_regs'] if r[1]]
    if not regs: continue
    tr=regs[-1][1]
    if tr not in act: continue
    m=merged(act[tr]);st_=[x[0] for x in m]
    for l in open(s['path'],errors='replace'):
        if 'cross-session-message' not in l[:3000]: continue
        try:d=json.loads(l)
        except: continue
        t=d.get('timestamp')
        if d.get('type')!='queue-operation' or d.get('operation')!='enqueue' or not t: continue
        T=ts(t);j=bisect.bisect_right(st_,T)-1
        N[tr]+=1
        if j<0 or T>m[j][1]+180: R[tr]+=1
print('worker msg arriving outside tracked worker activity (untracked sender):')
for k,v in N.most_common(10): print(k,v,R[k],str(round(100*R[k]/v))+'%')
print('all',sum(N.values()),sum(R.values()))
# context cost
wk=[s for s in ss if s['dispatches'] and not s['boss_regs']]
B=collections.Counter();C=collections.Counter()
for s in wk:
    for m in s['msgs']:
        k='<100k' if m[2]<1e5 else '100-150k' if m[2]<1.5e5 else '150-250k' if m[2]<2.5e5 else '250-400k' if m[2]<4e5 else '>400k'
        B[k]+=m[1];C[k]+=1
T_=sum(B.values())
for k in ['<100k','100-150k','150-250k','250-400k','>400k']: print(k,'turns',C[k],'cost%',round(100*B[k]/T_),'mean/turn k',round(B[k]/max(1,C[k])/1e3))
pre=[];post=[]
for s in wk:
    fr=s['first_review'];fe=s.get('first_edit')
    if not(fr and fe and fr>fe): continue
    for m in s['msgs']: (post if m[0]>=fr else pre).append(m[1])
print('per-turn cost k: before review mean',round(sum(pre)/len(pre)/1e3,1),'after',round(sum(post)/len(post)/1e3,1),'turns',len(pre),len(post))
b=[s for s in ss if [r for r in s['boss_regs'] if r[1]]]
for s in sorted(b,key=lambda s:s['start'])[-12:]:
    c=collections.Counter(m[5] for m in s['msgs'])
    print(dt.datetime.fromtimestamp(s['start']).strftime('%m-%d'),[r[1] for r in s['boss_regs'] if r[1]][-1][:18],dict(c.most_common(2)))
