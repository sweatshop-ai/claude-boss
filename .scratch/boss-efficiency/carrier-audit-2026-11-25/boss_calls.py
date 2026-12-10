import pickle,json,collections,re,os,sys,glob,statistics as st
sys.path.insert(0,"/home/tiroir/Projects/boss-plugin/routines")
import boss_efficiency_core as core
d=pickle.load(open('audit.pkl','rb'));B=d['boss']
paths={os.path.basename(p)[:-6]:p for p in glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl'))}
first=collections.Counter();wake=collections.Counter();calls_per_wake=[];cost_by_first=collections.Counter()
for b in B:
    p=paths.get(b['sid']);
    if not p: continue
    msgs={};seq=[]
    for line in open(p,errors='replace'):
        try:x=json.loads(line)
        except: continue
        t=x.get('timestamp')
        if not t or x.get('isSidechain'): continue
        T=core.ts(t)
        if not b['a']<=T<b['b']: continue
        m=x.get('message') or {}
        if x.get('type')=='assistant':
            u=core.usage(m.get('usage') or {});c=core.cost(u)
            mid=m.get('id')
            new=mid not in msgs
            if new: msgs[mid]=None
            k=None
            for bl in m.get('content') or []:
                if isinstance(bl,dict) and bl.get('type')=='tool_use':
                    if bl['name']=='Bash':
                        cmd=(bl['input'].get('command') or '').strip()
                        w=re.split(r'[\s;|&]+',re.sub(r'^(cd \S+ (&&|;) *|[A-Z_]+=\S+ )+','',cmd))[0]
                        w=os.path.basename(w)
                        if w in('python3','bash','uv'):
                            a=re.split(r'\s+',cmd);w=w+':'+(os.path.basename(a[1]) if len(a)>1 else '')
                        k='Bash:'+w
                    else: k=bl['name']
            if new:
                msgs[mid]=[k,c]; seq.append(('a',T))
            elif k and msgs[mid][0] is None: msgs[mid][0]=k
        elif x.get('type')=='user':
            c=m.get('content')
            s=c if isinstance(c,str) else ' '.join(bl.get('text','') if isinstance(bl,dict) else '' for bl in (c or []))
            isres=isinstance(c,list) and any(isinstance(bl,dict) and bl.get('type')=='tool_result' for bl in c)
            if isres: continue
            if 'cross-session-message' in s[:300]: w='worker/peer message'
            elif '<task-notification>' in s[:300]: w='task notification'
            elif 'Stop hook' in s or 'stop hook' in s[:500] or 'pulse' in s[:300].lower(): w='pulse/stop hook'
            elif s.startswith('<system-reminder>') or 'system-reminder' in s[:100]: w='system'
            else: w='owner/other'
            wake[w]+=1;seq.append(('u',T))
    for v in msgs.values():
        kk=v[0] or 'text-only'; first[kk]+=1; cost_by_first[kk]+=v[1]
    n=0
    for kind,T in seq:
        if kind=='u':
            if n: calls_per_wake.append(n)
            n=0
        else: n+=1
    if n: calls_per_wake.append(n)
tot=sum(cost_by_first.values())
print("calls",sum(first.values()),"cost",tot/1e6)
for k,v in first.most_common(30): print(f"  {k:40s} {v:6d} {cost_by_first[k]/tot:5.1%}")
print("wakes",wake.most_common())
print("calls per wake median",st.median(calls_per_wake),"mean",sum(calls_per_wake)/len(calls_per_wake),"n",len(calls_per_wake))
