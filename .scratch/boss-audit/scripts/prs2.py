import json,glob,re,collections,statistics as st,datetime as dt
ts=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
HEAD=re.compile(r'(codex|opus|fable|sonnet|matt|gpt)[^\n]{0,60}(review|round|pass|gate)|review\s*(round\s*)?\d|round\s*\d',re.I)
NOGO=re.compile(r'NO[- ]?GO|REJECT|INCOMPLETE',re.I); GO=re.compile(r'\bGO\b|APPROVE')
rows=[]
for f in glob.glob('prs/*.json.1'):
    repo=f.split('/')[1][:-7]
    try: data=json.load(open(f))
    except Exception: print('skip',f); continue
    for p in data:
        if p['mergedAt']<'2026-09-25': continue
        rev=[]
        for c in p['comments']:
            b=c['body']
            h=b[:300]
            if not HEAD.search(h): continue
            sev=collections.Counter(re.findall(r'(?<![Nn]o )(?<![Nn]o \[)(?<!0 )(?<!0×)(?<!\d×)\[?\bP([0-3])\b',b))
            high=len(re.findall(r'security|lost data|data loss|leak|bypass|exposes?|unauth',b,re.I))
            model='codex' if re.search('codex',h,re.I) else ('opus' if re.search('opus',h,re.I) else ('matt' if re.search('matt|standards',h,re.I) else ('sonnet' if re.search('sonnet',h,re.I) else ('fable' if re.search('fable',h,re.I) else 'other'))))
            verdict='nogo' if NOGO.search(h) or NOGO.search(b[:1500]) else ('go' if GO.search(b[:1500]) else '?')
            rev.append(dict(t=c['createdAt'],model=model,v=verdict,P0=sev['0'],P1=sev['1'],P2=sev['2'],P3=sev['3'],sec=high,len=len(b),head=re.sub(r'\s+',' ',h[:140])))
        rows.append(dict(repo=repo,n=p['number'],title=p['title'][:80],created=p['createdAt'],merged=p['mergedAt'],hours=(ts(p['mergedAt'])-ts(p['createdAt']))/3600,add=p['additions'],dele=p['deletions'],files=p['changedFiles'],rev=rev))
json.dump(rows,open('prs_rev.json','w'))
print('merged PRs since 09-25',len(rows),'with review comments',sum(1 for r in rows if r['rev']))
c=collections.Counter(r['repo'] for r in rows);print(c.most_common(14))
R=[r for r in rows if r['rev']]
print('rounds dist',sorted(collections.Counter(min(len(r['rev']),8) for r in R).items()))
print('model',collections.Counter(x['model'] for r in R for x in r['rev']).most_common())
yr=collections.defaultdict(list)
for r in R:
    for i,x in enumerate(sorted(r['rev'],key=lambda y:y['t'])): yr[min(i+1,6)].append(x)
print('round n nogo% go% ?%  P0-1/round P2/round P3/round')
for k in sorted(yr):
    v=yr[k];n=len(v)
    print(k,n,round(100*sum(x['v']=='nogo' for x in v)/n),round(100*sum(x['v']=='go' for x in v)/n),round(100*sum(x['v']=='?' for x in v)/n),round(sum(x['P0']+x['P1'] for x in v)/n,2),round(sum(x['P2'] for x in v)/n,2),round(sum(x['P3'] for x in v)/n,2))
def med(l): return round(st.median(l),1) if l else None
print('PR hours open->merge median: no review',med([r['hours'] for r in rows if not r['rev']]),'with',med([r['hours'] for r in R]))
for lo,hi in((1,1),(2,3),(4,6),(7,99)):
    v=[r for r in R if lo<=len(r['rev'])<=hi]
    print('rounds',lo,hi,'n',len(v),'med hours',med([r['hours'] for r in v]),'med add',med([r['add'] for r in v]))
for lo,hi in((0,100),(100,500),(500,2000),(2000,10**7)):
    v=[r for r in R if lo<=r['add']<hi]
    print('add',lo,hi,'n',len(v),'med rounds',med([len(r['rev']) for r in v]),'med h',med([r['hours'] for r in v]),'P01/PR',round(sum(x['P0']+x['P1'] for r in v for x in r['rev'])/max(1,len(v)),2))
# gaps between rounds
g=[]
for r in R:
    t=sorted(ts(x['t']) for x in r['rev'])
    g+= [(b-a)/3600 for a,b in zip(t,t[1:])]
print('gap between rounds h median',med(g),'p90',round(sorted(g)[int(.9*len(g))],1),'n',len(g))
print(sum(r['hours'] for r in R), 'sample heads:')
for r in R[:6]:
    for x in r['rev'][:2]: print(r['repo'],r['n'],x['v'],x['model'],x['head'])
