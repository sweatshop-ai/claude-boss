import json,sys,os
S=sys.argv[1];root=os.path.expanduser('~/.claude/projects/')
m=json.load(open(S+'/sockmap.json'))
bypath={os.path.join(root,k[2:]):v for k,v in m.items() if v}
o=open(S+'/sessions4.jsonl','w');n=0
for fn in ('sessions.jsonl','sessions_new.jsonl'):
    if not os.path.exists(S+'/'+fn): continue
    for l in open(S+'/'+fn):
        s=json.loads(l)
        v=bypath.get(s['path'])
        if v and not [r for r in s['boss_regs'] if r[1]]:
            have=s['dispatches']
            pts=sorted(v)
            # earliest boss-sock message per track run
            new=[];last=None
            for T,tr in pts:
                if tr!=last: new.append((T,'sock',tr,''));last=tr
            for d in have:
                if d[0] not in[x[0] for x in new] and not any(x[2]==d[2] for x in new): new.append(tuple(d))
            s['dispatches']=sorted(new,key=lambda x:x[0]);n+=1
        o.write(json.dumps(s)+'\n')
print('patched',n)
