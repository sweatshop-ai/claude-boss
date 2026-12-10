import json,collections,sys,datetime as dt,statistics as st
S=sys.argv[1]
ss=[json.loads(l) for l in open(S+'/sessions.jsonl')]
T=collections.defaultdict(lambda:dict(w=[],b=[]))
for s in ss:
    regs=[r for r in s['boss_regs'] if r[1]]
    for i,(t,tr) in enumerate(regs):
        T[tr]['b'].append((s,s['start'] if i==0 else t,regs[i+1][0] if i+1<len(regs) else s['end']))
    ds=s['dispatches']
    for i,d in enumerate(ds):
        T[d[2]]['w'].append((s,d[0],ds[i+1][0] if i+1<len(ds) else s['end'],d))
def clip(segs,a,b):
    for x,y,c in segs:
        x2,y2=max(x,a),min(y,b)
        if y2>x2: yield x2,y2,c
def grp(c,dur):
    bg=c.startswith('bg:');k=c.replace('bg:','')
    if bg and dur>4*3600: return 'parked'
    if k in('review_codex','review_skill','subagent_review'): return 'review'
    if k=='ci_wait': return 'ci'
    if k=='test_local': return 'test'
    if k=='llm': return 'llm'
    if k=='llm_stall': return 'stall'
    if k=='idle': return 'idle'
    if k=='ask_owner': return 'ask'
    if k=='remote_ops': return 'remote'
    if k=='subagent_other': return 'sub_other'
    if bg: return 'bg_other'
    return 'tools'
ORDER=['work','fix','test','review','ci','bg_other','ask','bossact','parked']
def bound(s):
    fe=s.get('first_edit')
    rv=[x[0] for x in s['long'] if x[2] in('review_codex','review_skill','subagent_review') and (fe is None or x[0]>fe)]
    fr=s['first_review']
    if fr and fe and fr>fe: return fr
    if fe is None: return fr
    return min(rv) if rv else None
out=[];G=collections.Counter();GW=collections.Counter();GT=collections.Counter();orient=[];oc=[]
rows=[]
names=sorted(T,key=lambda k:-max([x[2] for x in T[k]['w']]+[x[2] for x in T[k]['b']]+[0]))
names=[n for n in names if T[n]['w']][:30]
for tr in names:
    v=T[tr]
    starts=[x[1] for x in v['w']+v['b']];ends=[x[2] for x in v['w']+v['b']]
    ev=[];wh=collections.Counter();tok=collections.Counter()
    for s,a,b,d in v['w']:
        bd=bound(s)
        for x,y,c in clip(s['segs'],a,b):
            g=grp(c,y-x);wh[g]+=y-x
            if g=='idle': continue
            k=g
            if g in('llm','tools','remote','sub_other','stall'):
                if bd and x>=bd: k='fix'
                else: k='work'
            ev.append((x,y,k))
        for m in s['msgs']:
            if a<=m[0]<b:
                tok['fix' if bd and m[0]>=bd else 'build']+=m[1]
        for sa in s['subs']:
            if sa['s'] and a<=sa['s']<b: tok['sub_rev' if sa['review'] else 'sub_oth']+=sa['cost']
        if s.get('first_edit') and a<=s['first_edit']<b:
            orient.append((s['first_edit']-a)/60)
            oc.append(sum(m[1] for m in s['msgs'] if a<=m[0]<=s['first_edit']))
    asks=0
    for s,a,b in v['b']:
        for x,y,c in clip(s['segs'],a,b):
            g=grp(c,y-x)
            if g=='ask': ev.append((x,y,'ask'))
            elif g in('llm','tools'): ev.append((x,y,'bossact'))
        for m in s['msgs']:
            if a<=m[0]<b: tok['boss']+=m[1]
        asks+=s['asks']
    pts=sorted(set(p for e in ev for p in e[:2]));ev.sort();i=0;act=[];st8=collections.Counter()
    for a,b in zip(pts,pts[1:]):
        while i<len(ev) and ev[i][0]<=a: act.append(ev[i]);i+=1
        act=[e for e in act if e[1]>a]
        if not act: continue
        g={e[2] for e in act}
        for k in ORDER:
            if k in g: st8[k]+=b-a;break
    wall=max(ends)-min(starts);cov=sum(st8.values());st8['nobody']=max(0,wall-cov)
    G.update(st8);GW.update(wh);GT.update(tok)
    rows.append((tr,min(starts),max(ends),wall,len(v['w']),asks,dict(st8),dict(wh),dict(tok)))
d=lambda t:dt.datetime.fromtimestamp(t).strftime('%m-%d')
h=lambda v:round(v/3600,1)
print('track|from|to|wall|disp|asks|work|fix|test|review|ci|bg|ask|bossact|parked|nobody|Mbuild|Mfix|Msubrev|Msuboth|Mboss')
for r in rows:
    s=r[6];k=r[8]
    print('|'.join(map(str,[r[0][:24],d(r[1]),d(r[2]),h(r[3]),r[4],r[5]]+[h(s.get(x,0)) for x in ORDER+['nobody']]+[round(k.get(x,0)/1e6,1) for x in('build','fix','sub_rev','sub_oth','boss')])))
print('WALL TOTAL h',{k:h(v) for k,v in G.items()},h(sum(G.values())))
A=sum(G.values())
print('WALL %',{k:round(100*v/A,1) for k,v in G.most_common()})
print('WORKER HOURS',{k:h(v) for k,v in GW.most_common()})
W=sum(v for k,v in GW.items() if k!='idle');print('active wh',h(W),{k:round(100*v/W,1) for k,v in GW.most_common() if k!='idle'})
C=sum(GT.values());print('COST M',{k:round(v/1e6,1) for k,v in GT.items()},round(C/1e6),{k:round(100*v/C,1) for k,v in GT.items()})
print('orient: n',len(orient),'median min to first edit',round(st.median(orient),1),'p90',round(sorted(orient)[int(.9*len(orient))],1),'median cost units k',round(st.median(oc)/1e3))
sumo=sum(oc);print('orient share of worker cost',round(100*sumo/(GT['build']+GT['fix'])))
# asks
wa=[]
for s in ss:
    if not s['boss_regs']: continue
    for x in s['long']:
        if x[2]=='ask_owner': wa.append((x[1]-x[0])/60)
print('asks>60s n',len(wa),'median min',round(st.median(wa),1),'p90',round(sorted(wa)[int(.9*len(wa))]),'total h',round(sum(wa)/60))
print('boss total asks',sum(s['asks'] for s in ss if s['boss_regs']))
# humans in worker panes
wk=[s for s in ss if s['dispatches'] and not s['boss_regs']]
print('worker sessions',len(wk),'with human typed',sum(1 for s in wk if s['human']>1),'human msgs',sum(s['human'] for s in wk))
print('sessions median msgs',st.median(len(s['msgs']) for s in wk))
pv=[s['n_push'] for s in wk if s.get('first_pr')]
print('pushes per pr session med',st.median(pv) if pv else None, 'mean',round(sum(pv)/max(1,len(pv)),1))
# gap analysis across tracks
gaps=collections.Counter();gapn=collections.Counter()
night=0
for tr in names:
    v=T[tr];ev=[]
    for s,a,b,d in v['w']:
        for x,y,c in clip(s['segs'],a,b):
            if grp(c,y-x)!='idle': ev.append((x,y))
    for s,a,b in v['b']:
        for x,y,c in clip(s['segs'],a,b):
            if grp(c,y-x) in('ask','llm','tools'): ev.append((x,y))
    ev.sort();cur=None
    for x,y in ev:
        if cur is None: cur=y;continue
        if x>cur:
            g=x-cur
            k='<5m' if g<300 else '5-30m' if g<1800 else '30m-2h' if g<7200 else '2-8h' if g<28800 else '>8h'
            gaps[k]+=g;gapn[k]+=1
        cur=max(cur,y)
print('NOBODY gaps h',{k:round(v/3600) for k,v in gaps.items()},dict(gapn))
tot=collections.Counter()
for tr in names:
    v=T[tr]
print('tracks',names)
