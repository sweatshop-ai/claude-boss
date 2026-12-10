import json,collections,sys,datetime as dt,pickle
S=sys.argv[1]
ss=[json.loads(l) for l in open(S+'/sessions.jsonl')]
print('sessions',len(ss),'with dispatch',sum(1 for s in ss if s['dispatches']),'boss regs',sum(1 for s in ss if s['boss_regs']))
# role/track timeline: slices (session,start,end,track,role)
T=collections.defaultdict(lambda:dict(w=[],b=[]))
for s in ss:
    if s['boss_regs']:
        regs=[r for r in s['boss_regs'] if r[1]]
        if regs:
            for i,(t,tr) in enumerate(regs):
                a=s['start'] if i==0 else t
                b=regs[i+1][0] if i+1<len(regs) else s['end']
                T[tr]['b'].append((s,a,b))
    if s['dispatches']:
        ds=s['dispatches']
        for i,d in enumerate(ds):
            b=ds[i+1][0] if i+1<len(ds) else s['end']
            T[d[2]]['w'].append((s,d[0],b,d))
def clip(segs,a,b):
    for x,y,c in segs:
        x2,y2=max(x,a),min(y,b)
        if y2>x2: yield x2,y2,c
def grp(c):
    c=c.replace('bg:','')
    if c in('review_codex','review_skill','subagent_review'): return 'review'
    if c=='ci_wait': return 'ci'
    if c=='test_local': return 'test'
    if c in('llm',): return 'llm'
    if c=='llm_stall': return 'stall'
    if c=='idle': return 'idle'
    if c=='ask_owner': return 'ask'
    if c=='remote_ops': return 'remote'
    if c=='subagent_other': return 'sub_other'
    return 'tools'
rows=[]
for tr,v in T.items():
    if not v['w'] and not v['b']: continue
    starts=[x[1] for x in v['w']]+[x[1] for x in v['b']]
    ends=[x[2] for x in v['w']]+[x[2] for x in v['b']]
    wh=collections.Counter();events=[]
    tok=collections.Counter();pre=post=0;phase_t=collections.Counter()
    subrev=subo=0
    sids=set();
    for s,a,b,d in v['w']:
        sids.add(s['sid'])
        for x,y,c in clip(s['segs'],a,b):
            wh[grp(c)]+=y-x
            if c!='idle': events.append((x,y,grp(c)))
            fr=s['first_review']
            if c!='idle' :
                if fr is None or y<=fr: phase_t['pre']+=y-x
                else: phase_t['post']+=y-max(x,fr); phase_t['pre']+=max(0,fr-x)
        for m in s['msgs']:
            if a<=m[0]<b:
                tok['w']+=m[1]
                if s['first_review'] and m[0]>=s['first_review']: post+=m[1]
                else: pre+=m[1]
        for sa in s['subs']:
            if sa['s'] and a<=sa['s']<b:
                tok['sub_rev' if sa['review'] else 'sub_oth']+=sa['cost']
    bh=collections.Counter()
    bsid=set()
    for s,a,b in v['b']:
        bsid.add(s['sid'])
        for x,y,c in clip(s['segs'],a,b):
            bh[grp(c)]+=y-x
        for m in s['msgs']:
            if a<=m[0]<b: tok['b']+=m[1]
    # sweep
    pts=sorted(set(p for e in events for p in e[:2]))
    ev=sorted(events);i=0;act=[];state=collections.Counter()
    for a,b in zip(pts,pts[1:]):
        while i<len(ev) and ev[i][0]<=a: act.append(ev[i]);i+=1
        act=[e for e in act if e[1]>a]
        if not act: continue
        g={e[2] for e in act}
        if g&{'llm','tools','test','remote','sub_other'}: k='working'
        elif 'review' in g: k='only_review'
        elif 'ci' in g: k='only_ci'
        else: k='other'
        state[k]+=b-a
    rows.append(dict(track=tr,first=min(starts),last=max(ends),disp=len(v['w']),sess=len(sids),boss=len(bsid),wh=dict(wh),bh=dict(bh),tok=dict(tok),pre=pre,post=post,phase=dict(phase_t),state=dict(state)))
rows.sort(key=lambda r:-r['last'])
pickle.dump(rows,open(S+'/tracks.pkl','wb'))
d=lambda t:dt.datetime.fromtimestamp(t).strftime('%m-%d')
h=lambda v:round(v/3600,1)
print('tracks',len(rows))
print('track|from|to|wall_h|disp|sess|boss|busyUnion_h|workH_active|review|ci|test|llm|tools|stall|Mcost_w|Mcost_b|sub_rev|sub_oth|post%')
for r in rows[:45]:
    wh=r['wh'];act=sum(v for k,v in wh.items() if k!='idle');st=r['state'];u=sum(st.values())
    tot=r['tok'].get('w',0)
    print('|'.join(map(str,[r['track'][:26],d(r['first']),d(r['last']),h(r['last']-r['first']),r['disp'],r['sess'],r['boss'],h(u),h(act),h(wh.get('review',0)),h(wh.get('ci',0)),h(wh.get('test',0)),h(wh.get('llm',0)),h(wh.get('tools',0)),h(wh.get('stall',0)),round(tot/1e6,1),round(r['tok'].get('b',0)/1e6,1),round(r['tok'].get('sub_rev',0)/1e6,1),round(r['tok'].get('sub_oth',0)/1e6,1),round(100*r['post']/max(1,r['post']+r['pre']))])))
