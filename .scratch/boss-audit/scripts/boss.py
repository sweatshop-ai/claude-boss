import json,re,sys,os,collections,statistics as st,datetime as dt
S=sys.argv[1];root=os.path.expanduser('~/.claude/projects/')
ts=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
sess=[json.loads(l) for l in open(S+'/sessions.jsonl')]
boss=[s for s in sess if [r for r in s['boss_regs'] if r[1]]]
asks=[];lat=[];blocked=collections.Counter();pulse=collections.Counter();models=collections.Counter()
for s in boss:
    for m in s['msgs']: models[m[5]]+=m[1]
    tr=[r[1] for r in s['boss_regs'] if r[1]][-1]
    Q={};enq=[];sends=[];
    for line in open(s['path'],errors='replace'):
        try:d=json.loads(line)
        except: continue
        t=d.get('timestamp')
        if not t: continue
        T=ts(t)
        if d.get('type')=='queue-operation' and d.get('operation')=='enqueue' and 'cross-session-message' in str(d.get('content'))[:300]:
            enq.append(T)
        if d.get('type')=='system' and d.get('subtype')=='stop_hook_summary' and d.get('preventedContinuation'): pulse[tr]+=1
        if d.get('type')=='user':
            c=(d.get('message') or {}).get('content')
            if isinstance(c,str) and 'cross-session-message' in c[:200]: enq.append(T)
            if isinstance(c,list):
                for b in c:
                    if isinstance(b,dict) and b.get('type')=='tool_result' and b.get('tool_use_id') in Q:
                        q=Q.pop(b['tool_use_id']);q['e']=T;q['ans']=str(b.get('content'))[:160];asks.append(q)
        if d.get('type')=='assistant':
            c=(d.get('message') or {}).get('content')
            if isinstance(c,list):
                for b in c:
                    if b.get('type')=='tool_use':
                        if b['name']=='AskUserQuestion':
                            qs=(b.get('input') or {}).get('questions') or [{}]
                            Q[b['id']]=dict(s=T,tr=tr,q=(qs[0].get('question') or '')[:230],h=qs[0].get('header'),nq=len(qs))
                        if b['name']=='SendMessage': sends.append(T)
    enq=sorted(set(enq));sends.sort()
    import bisect
    for e in enq:
        j=bisect.bisect_right(sends,e)
        if j<len(sends): lat.append((sends[j]-e)/60)
    for q in asks:
        if q['tr']==tr and 'b' not in q:
            ins=[e for e in enq if q['s']<e<q['e']]
            q['b']=(q['e']-ins[0]) if ins else 0; q['nin']=len(ins)
print('boss sessions',len(boss),'asks with results',len(asks),'cost by model Mu',{k:round(v/1e6) for k,v in models.items()})
print('prevented continuation (pulse) total',sum(pulse.values()),pulse.most_common(8))
w=[(a['e']-a['s'])/60 for a in asks]
print('ask wait min: med',round(st.median(w),1),'p75',round(sorted(w)[int(.75*len(w))],1),'p90',round(sorted(w)[int(.9*len(w))],1),'sum h',round(sum(w)/60),'under 5m',sum(x<5 for x in w),'5-60',sum(5<=x<60 for x in w),'1-4h',sum(60<=x<240 for x in w),'>4h',sum(x>=240 for x in w))
print('asks with worker message arriving while open',sum(1 for a in asks if a.get('nin')),'total blocked h',round(sum(a.get('b',0) for a in asks)/3600),'msgs',sum(a.get('nin',0) for a in asks))
print('latency worker msg -> next boss SendMessage: med',round(st.median(lat),1),'p90',round(sorted(lat)[int(.9*len(lat))],1),'n',len(lat))
rej=sum(1 for a in asks if re.search('rejected|interrupted|declined|doesn.t want',a['ans'],re.I));print('rejected',rej)
day=collections.Counter(dt.datetime.fromtimestamp(a['s']).strftime('%m-%d') for a in asks);print('busiest days',day.most_common(8))
json.dump(asks,open(S+'/asks.json','w'))
import random;random.seed(3)
for a in random.sample(asks,38): print(a['tr'][:12],round((a['e']-a['s'])/60),'m|',a['h'],'|',a['q'][:210].replace('\n',' '))
# gaps in nobody
