import json,re,collections,statistics as st,datetime as dt,sys,random
S=sys.argv[1]
ss=[json.loads(l) for l in open(S+'/sessions.jsonl')]
boss=[s for s in ss if [r for r in s['boss_regs'] if r[1]]]
ts=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
# boss cost anatomy
tc=cr=n=0;ctxs=[]
for s in boss:
    for m in s['msgs']:
        tc+=m[1];cr+=m[2]*.1;n+=1;ctxs.append(m[2])
print('boss msgs',n,'cost M',round(tc/1e6),'cache read part %',round(100*cr/tc),'median cost/turn k',round(st.median([m[1] for s in boss for m in s['msgs']])/1e3),'median ctx k',round(st.median(ctxs)/1e3),'p90 ctx k',round(sorted(ctxs)[int(.9*len(ctxs))]/1e3))
b=collections.Counter();c=collections.Counter()
for s in boss:
    for m in s['msgs']:
        k=min(m[2]//100000,5);b[k]+=m[1];c[k]+=1
print('boss by ctx band (100k):',{k*100:(c[k],round(b[k]/1e6)) for k in sorted(b)})
wk=[s for s in ss if s['dispatches'] and not s['boss_regs']]
ctx=[max((m[2] for m in s['msgs']),default=0) for s in wk]
print('worker peak ctx median k',round(st.median(ctx)/1e3),'>150k %',round(100*sum(x>150000 for x in ctx)/len(ctx)),'>250k %',round(100*sum(x>250000 for x in ctx)/len(ctx)))
mw=collections.Counter()
for s in wk:
    for m in s['msgs']: mw[m[5]]+=m[1]
print('worker model cost M',{k:round(v/1e6) for k,v in mw.items()})
# concurrency: hourly active tracks from dispatch windows
hours=collections.defaultdict(set)
for s in ss:
    ds=s['dispatches']
    for i,d in enumerate(ds):
        e=ds[i+1][0] if i+1<len(ds) else s['end']
        for x,y,c in s['segs']:
            if c=='idle': continue
            x2,y2=max(x,d[0]),min(y,e)
            if y2>x2 and x2>1790000000-0:
                for h in range(int(x2//3600),int(y2//3600)+1): hours[h].add(d[2])
v=[len(x) for h,x in hours.items() if h*3600>=dt.datetime(2026,9,29,tzinfo=dt.timezone.utc).timestamp()]
print('active hours since 09-29',len(v),'mean tracks',round(sum(v)/len(v),2),'>=2 %',round(100*sum(x>=2 for x in v)/len(v)),'>=3 %',round(100*sum(x>=3 for x in v)/len(v)))
# ask blocked examples
A=json.load(open(S+'/asks.json'))
big=sorted([a for a in A if a.get('nin')],key=lambda a:-a['b'])
print('blocked dist h: <0.25',sum(a['b']<900 for a in big),'0.25-2',sum(900<=a['b']<7200 for a in big),'>2',sum(a['b']>=7200 for a in big),'sum<=2h part',round(sum(min(a['b'],7200) for a in big)/3600))
for a in big[:3]: print(a['tr'],round(a['b']/3600,1),'h',a['nin'],'msgs |',a['q'][:90])
# gap sampling for action-list and sheaf-v2: what precedes 5m-2h nobody
random.seed(5)
samples=[]
for s in boss:
    tr=[r[1] for r in s['boss_regs'] if r[1]][-1]
    if tr not in('action-list','sheaf-v2','sheaf-v1') + tuple(t for t in __import__('os').environ.get('BOSS_AUDIT_EXTRA_TRACKS','').split(',') if t): continue  # two client tracks pass in BOSS_AUDIT_EXTRA_TRACKS
    idle=[(x,y) for x,y,c in s['segs'] if c=='idle' and 300<=y-x<7200]
    samples+=[(s['path'],tr,x,y) for x,y in idle]
print('boss idle segs 5m-2h',len(samples),'hours',round(sum(y-x for _,_,x,y in samples)/3600))
for p,tr,x,y in random.sample(samples,12):
    last='';nxt=''
    for l in open(p,errors='replace'):
        try:d=json.loads(l)
        except: continue
        t=d.get('timestamp')
        if not t: continue
        T=ts(t)
        if d.get('type')=='assistant' and T<=x+2:
            for b in (d['message'].get('content') or []):
                if isinstance(b,dict) and b.get('type')=='text' and b['text'].strip(): last=b['text']
        if d.get('type') in('user',) and T>=y-2 and not nxt:
            c=d['message'].get('content')
            nxt=c if isinstance(c,str) else json.dumps(c)
    print('--',tr,round((y-x)/60),'m\n  BOSS:',re.sub(r'\s+',' ',last)[-260:],'\n  THEN:',re.sub(r'\s+',' ',nxt)[:170])
