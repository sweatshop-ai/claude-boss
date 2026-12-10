import json,glob,datetime as dt,subprocess,random,collections
ts=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
random.seed(1)
for f in sorted(glob.glob('ci/*.jsonl')):
    R=[json.loads(l) for l in open(f)]
    repo=f.split('/')[1][:-6].replace('_','/',1)
    dur=[(ts(r['updated_at'])-ts(r['created_at']))/60 for r in R if r['conclusion'] in('success','failure')]
    if not dur: print(repo,'none');continue
    c=collections.Counter(r['conclusion'] for r in R)
    samp=random.sample(R,min(60,len(R)))
    q=[];run=[]
    for r in samp:
        if r['conclusion'] not in('success','failure'): continue
        try:
            j=json.loads(subprocess.run(['gh','api',f"repos/{repo}/actions/runs/{r['id']}/jobs?per_page=50"],capture_output=True,text=True).stdout)['jobs']
        except Exception: continue
        st_=[ts(x['started_at']) for x in j if x.get('started_at')]
        en=[ts(x['completed_at']) for x in j if x.get('completed_at')]
        if not st_ or not en: continue
        q.append((max(st_)-ts(r['created_at']))/60); run.append(sum(e-s for e,s in zip(en,st_))/60)
    pct=lambda l,p:round(sorted(l)[int(p*len(l))],1)
    print(repo,'runs',len(R),dict(c.most_common(4)),'created->done med',pct(dur,.5),'p90',pct(dur,.9),'| sample',len(q),'last job start wait med',pct(q,.5),'p90',pct(q,.9),'job-minutes med',pct(run,.5))
