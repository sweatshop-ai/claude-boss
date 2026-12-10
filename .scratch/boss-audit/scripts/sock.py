import json,re,os,sys,collections,datetime as dt,importlib.util
S=sys.argv[1];root=os.path.expanduser('~/.claude/projects/')
ts=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
spec=importlib.util.spec_from_file_location('ex',S+'/x/extract.py');ex=importlib.util.module_from_spec(spec);spec.loader.exec_module(ex)
FROM=re.compile(r'<cross-session-message from="([^"]+)"')
files=[l.strip() for l in open(S+'/cs.txt') if l.strip()]
msgs=collections.defaultdict(list) # file -> (T,sock,track or None)
for rel in files:
    p=os.path.join(root,rel[2:])
    try: fh=open(p,errors='replace')
    except OSError: continue
    for line in fh:
        if 'cross-session-message' not in line[:1500] : continue
        try:d=json.loads(line)
        except: continue
        if d.get('type')!='user' or d.get('isSidechain') or not d.get('timestamp'): continue
        c=d['message'].get('content')
        tx=c if isinstance(c,str) else ' '.join(b.get('text','') for b in c if isinstance(b,dict) and b.get('type')=='text')
        f=FROM.search(tx[:400])
        if not f: continue
        body=tx[tx.find('>')+1:tx.find('>')+900]
        g=ex.DISP.search(body);g2=ex.DISP2.search(body);g3=ex.DISP3.search(body)
        tr=(g.group(2).rstrip('.`') if g else g2.group(2) if g2 else g3.group(1) if g3 else None)
        if tr and tr not in ex.TRACKS: tr=None
        msgs[rel].append((ts(d['timestamp']),f.group(1),tr))
# sock -> track votes per sock, only explicit g/g2 count strongly
vote=collections.defaultdict(collections.Counter);win={}
for rel,l in msgs.items():
    for T,s,tr in l:
        if tr:
            vote[s][tr]+=1
            a,b=win.get((s,tr),(T,T));win[(s,tr)]=(min(a,T),max(b,T))
boss={}
for s,c in vote.items():
    tr,n=c.most_common(1)[0]
    if n>=2 and n/sum(c.values())>=.6: boss[s]=tr
print('boss socks',len(boss),collections.Counter(boss.values()).most_common(12))
json.dump({rel:[(T,boss[s]) for T,s,_ in l if s in boss and win[(s,boss[s])][0]-7200<=T<=win[(s,boss[s])][1]+14400] for rel,l in msgs.items()},open(S+'/sockmap.json','w'))
m=json.load(open(S+'/sockmap.json'))
print('sessions with boss-sock msgs',sum(1 for v in m.values() if v))
known=set(l.strip() for l in open(S+'/all2.txt'))
new=[r for r,v in m.items() if v and r not in known]
print('new',len(new))
open(S+'/new.txt','w').write('\n'.join(new)+'\n')
