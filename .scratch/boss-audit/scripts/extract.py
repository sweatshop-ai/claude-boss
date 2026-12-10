#!/usr/bin/env python3
"""One JSON line per session: dispatches, tracks, time by category, tokens by phase."""
import json,re,sys,os,glob,datetime as dt
W=dict(i=1.0,cw=1.25,cr=0.1,o=5.0)
def ts(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
REV_AGENT=re.compile(r'review|audit|second opinion|verif|adversar|lens|standards|spec check|critic|finding',re.I)
def cat_bash(c):
    if re.search(r'\bcodex\b.*\b(exec|review)\b|codex-review|run-codex|codex_review|\.codex-',c): return 'review_codex'
    if re.search(r'gh (run (watch|view|list|rerun|cancel)|pr checks)|check-runs|check-suites|ci_state|actions/runs|statusCheckRollup',c): return 'ci_wait'
    if re.search(r'pytest|npm (run )?test|vitest|playwright|jest\b|go test|cargo test|tox\b|bun test|node --test|make test',c): return 'test_local'
    if re.search(r'\bssh\b|\bscp\b|\brsync\b|apply\.sh|preflight',c): return 'remote_ops'
    if re.search(r'gh pr (merge|create|edit|comment|ready|review)|gh api .*(comments|reviews|merge)|git push|gh issue',c): return 'pr_git_ops'
    if re.search(r'\bgit\b|\bgh\b',c): return 'git_read'
    if re.search(r'npm (run|i\b|install|ci)|docker|\bmake\b|uv (sync|pip|run)|pip install|tsc\b|ruff|mypy|eslint',c): return 'build_lint'
    if re.search(r'^\s*(sleep|until|while)\b|;\s*sleep\b',c): return 'sleep_poll'
    if re.search(r'boss-|frontier\.py|team-line|paste ',c): return 'boss_tools'
    return 'bash_other'
def cat_tool(name,inp):
    if name=='Bash': return cat_bash(inp.get('command','') or '')
    if name in('Agent','Task'):
        t=(inp.get('description','') or '')+' '+(inp.get('subagent_type','') or '')
        return 'subagent_review' if REV_AGENT.search(t) else 'subagent_other'
    if name=='Skill':
        s=inp.get('skill','') or ''
        return 'review_skill' if 'review' in s else 'skill_other'
    if name=='Monitor':
        t=(inp.get('description','') or '')+' '+(inp.get('command','') or '')
        k=cat_bash(t)
        return k if k in('review_codex','ci_wait','test_local') else ('review_codex' if 'codex' in t.lower() else ('ci_wait' if re.search(r'\bCI\b|checks?|runner',t) else 'monitor_other'))
    if name=='AskUserQuestion': return 'ask_owner'
    if name=='SendMessage': return 'messaging'
    if name in('ListAgents',): return 'messaging'
    if name in('Read','Grep','Glob','ToolSearch','LS'): return 'file_read'
    if name in('Edit','Write','NotebookEdit','MultiEdit'): return 'file_edit'
    if name.startswith('mcp__'): return 'mcp'
    return 'tool_other'
BOSSREG=re.compile(r'boss-marker\s+register(?:\s+([a-z0-9._-]+))?')
DISP=re.compile(r'Boss dispatch from ([^,\n]+), track [`\'"]?([A-Za-z0-9._-]+)')
# The track list names clients, so it is not kept here: pass it comma-separated in BOSS_AUDIT_TRACKS.
TRACKS=[t for t in os.environ.get('BOSS_AUDIT_TRACKS','').split(',') if t]
_alt='|'.join(re.escape(t) for t in sorted(TRACKS,key=len,reverse=True))
DISP2=re.compile(r'(?:^|\n)\s*([^\n,(:]{1,30}?)\s*\(?\s*(?:the )?boss\b[^\n]{0,40}?track[ `\'":]*('+_alt+r')\b',re.I)
DISP3=re.compile(r'pm/('+_alt+r')\.(?:dispatch|md|goal)')
NOTIF=re.compile(r'<tool-use-id>(toolu_\w+)</tool-use-id>')
def usage(u): return dict(i=u.get('input_tokens',0) or 0,cw=u.get('cache_creation_input_tokens',0) or 0,cr=u.get('cache_read_input_tokens',0) or 0,o=u.get('output_tokens',0) or 0)
def cost(u): return sum(u[k]*W[k] for k in W)
def text_of(m):
    c=m.get('content') if isinstance(m,dict) else None
    if isinstance(c,str): return c
    if isinstance(c,list): return '\n'.join(b.get('text','') for b in c if isinstance(b,dict) and b.get('type')=='text')
    return ''
def scan(path):
    recs=[];tools={};notif={};msgs={}
    out=dict(path=path,sid=os.path.basename(path)[:-6],dispatches=[],boss_regs=[],human=0,pulses=0,asks=0,sendmsg=0,model={},errs=0,restart_cmds=0,spawn_cmds=0)
    for line in open(path,errors='replace'):
        try: d=json.loads(line)
        except Exception: continue
        t=d.get('timestamp')
        if '<task-notification>' in line and t:
            for m in NOTIF.findall(line): notif.setdefault(m,ts(t))
        if d.get('type') not in('user','assistant') or not t: continue
        if d.get('isSidechain'): continue
        T=ts(t);m=d.get('message') or {}
        content=m.get('content')
        if d['type']=='assistant':
            if m.get('id'): msgs[m['id']]=(T,usage(m.get('usage') or {}),m.get('model'))
            kinds=[]
            if isinstance(content,list):
                for b in content:
                    if b.get('type')=='tool_use':
                        tid=b['id'];inp=b.get('input') or {}
                        cat=cat_tool(b['name'],inp)
                        bg=bool(inp.get('run_in_background')) or b['name']=='Monitor'
                        tools[tid]=dict(s=T,e=None,cat=cat,bg=bg,name=b['name'],desc=(inp.get('description') or '')[:80],cmd=(inp.get('command') or '')[:260])
                        if b['name']=='Bash':
                            c=inp.get('command','') or ''
                            r=BOSSREG.search(c)
                            if r and not c.lstrip().startswith(('grep','rg','cat','sed')): out['boss_regs'].append((T,r.group(1)))
                            if re.search(r'boss-lifecycle\.sh\s+restart',c): out['restart_cmds']+=1
                            if re.search(r'boss-lifecycle\.sh\s+spawn',c): out['spawn_cmds']+=1
                        if b['name']=='AskUserQuestion': out['asks']+=1
                        if b['name']=='SendMessage': out['sendmsg']+=1
                        kinds.append('tool')
            recs.append((T,'a'))
        else:
            is_result=False
            if isinstance(content,list):
                for b in content:
                    if isinstance(b,dict) and b.get('type')=='tool_result':
                        is_result=True
                        tid=b.get('tool_use_id')
                        if tid in tools and tools[tid]['e'] is None:
                            tools[tid]['e']=T
                            tx=json.dumps(b.get('content'))[:300]
                            if 'Async agent launched' in tx or 'running in background' in tx or 'Monitor started' in tx: tools[tid]['bg']=True
            tx=text_of(m)
            if not is_result:
                head=tx[:600]
                g=DISP.search(head)
                if g and ('cross-session-message' in tx[:400] or tx.lstrip().startswith('Boss dispatch')):
                    out['dispatches'].append((T,g.group(1).strip(),g.group(2).rstrip('.`'),re.sub(r'\s+',' ',tx[g.end():g.end()+220])))
                elif 'cross-session-message' in tx[:400]:
                    body=tx[tx.find('>')+1:tx.find('>')+900]
                    g2=DISP2.search(body)
                    g3=None if g2 else DISP3.search(body)
                    if g2 or g3:
                        trk=g2.group(2) if g2 else g3.group(1)
                        if not out['dispatches'] or out['dispatches'][-1][2]!=trk:
                            out['dispatches'].append((T,(g2.group(1).strip() if g2 else '?'),trk,re.sub(r'\s+',' ',body[:220])))
                ok=d.get('origin') or {}
                if ok.get('kind')=='human' and not tx.startswith('<'): out['human']+=1
                if 'cross-session-message' not in tx[:200] and ('Objective' in tx[:400] and 'idle' in tx[:800] and d.get('isMeta')): out['pulses']+=1
            recs.append((T,'r' if is_result else 'u'))
    if not recs: return None
    recs.sort(key=lambda r:r[0])
    out['start'],out['end']=recs[0][0],recs[-1][0]
    last=recs[-1][0]
    # intervals
    fg=[];bg=[]
    for tid,x in tools.items():
        if x['bg']:
            e=notif.get(tid)
            if e is None: e=min(x['s']+1800,last)   # no completion notice: cap at 30 min
            bg.append((x['s'],max(e,x['s']),x['cat']))
        else:
            e=x['e'] if x['e'] else min(x['s']+600,last)
            fg.append((x['s'],max(e,x['s']),x['cat']))
    # sweep over record gaps + interval boundaries
    bounds=sorted(set([r[0] for r in recs]+[a for i in fg+bg for a in i[:2]]))
    import bisect
    rt=[r[0] for r in recs]
    prio=['ask_owner','review_codex','review_skill','subagent_review','ci_wait','test_local','remote_ops','build_lint','subagent_other','pr_git_ops','monitor_other','sleep_poll','skill_other','bash_other','mcp','git_read','file_edit','file_read','messaging','boss_tools','tool_other']
    pr={c:i for i,c in enumerate(prio)}
    fg.sort();bg.sort()
    segs=[]
    fi=bi=0;afg=[];abg=[]
    for a,b in zip(bounds,bounds[1:]):
        while fi<len(fg) and fg[fi][0]<=a: afg.append(fg[fi]);fi+=1
        while bi<len(bg) and bg[bi][0]<=a: abg.append(bg[bi]);bi+=1
        afg=[x for x in afg if x[1]>a]; abg=[x for x in abg if x[1]>a]
        if afg: c=min((x[2] for x in afg),key=lambda k:pr.get(k,99))
        else:
            j=bisect.bisect_right(rt,a)
            nxt=recs[j][1] if j<len(recs) else None
            if nxt=='a':
                c='llm' 
            elif abg: c='bg:'+min((x[2] for x in abg),key=lambda k:pr.get(k,99))
            else: c='idle'
        if segs and segs[-1][2]==c and segs[-1][1]==a: segs[-1][1]=b
        else: segs.append([a,b,c])
    # long llm gaps = stalls
    final=[]
    for a,b,c in segs:
        if c=='llm' and b-a>600: c='llm_stall'
        final.append((round(a,1),round(b,1),c))
    out['segs']=final
    # tokens with first-review boundary
    rev_times=[x['s'] for x in tools.values() if x['cat'] in('review_codex','review_skill','subagent_review')]
    [x['s'] for x in tools.values() if x['cat']=='pr_git_ops']
    out['first_review']=min(rev_times) if rev_times else None
    out['n_review_codex']=sum(1 for x in tools.values() if x['cat']=='review_codex' )
    out['n_review_sub']=sum(1 for x in tools.values() if x['cat'] in('subagent_review','review_skill'))
    out['n_tools']=len(tools)
    def first(f):
        v=[x['s'] for x in tools.values() if f(x)]
        return min(v) if v else None
    out['first_edit']=first(lambda x:x['name'] in('Edit','Write','MultiEdit'))
    out['first_commit']=first(lambda x:x['name']=='Bash' and 'git commit' in x['cmd'])
    out['first_pr']=first(lambda x:x['name']=='Bash' and 'gh pr create' in x['cmd'])
    out['n_push']=sum(1 for x in tools.values() if x['name']=='Bash' and 'git push' in x['cmd'])
    lt=[]
    for tid,x in tools.items():
        e=notif.get(tid) if x['bg'] else x['e']
        if e is None: e=min(x['s']+(1800 if x['bg'] else 600),last); noted=0
        else: noted=1
        if e-x['s']>=60: lt.append((round(x['s']),round(e),x['cat'],int(x['bg']),noted,x['name'],x['desc'],x['cmd']))
    out['long']=lt
    ms=[]
    for mid,(T,u,model) in msgs.items():
        ms.append((round(T,1),round(cost(u)),u['cr'],u['i']+u['cw'],u['o'],(model or '?')))
    ms.sort()
    out['msgs']=ms
    # subagents
    base=path[:-6]+'/subagents'
    subs=[]
    if os.path.isdir(base):
        for j in glob.glob(base+'/*.jsonl'):
            meta={}
            mp=j[:-6]+'.meta.json'
            if os.path.exists(mp):
                try: meta=json.load(open(mp))
                except Exception: pass
            seen={};s=e=None;mod=None
            for line in open(j,errors='replace'):
                try:d=json.loads(line)
                except Exception: continue
                if d.get('type')=='assistant':
                    m=d.get('message') or {}
                    if m.get('id'): seen[m['id']]=usage(m.get('usage') or {});mod=m.get('model')
                    t=d.get('timestamp')
                    if t:
                        T=ts(t);s=s or T;e=T
            subs.append(dict(desc=meta.get('description','')[:90],type=meta.get('agentType',''),model=mod,cost=round(sum(cost(u) for u in seen.values())),s=s,e=e,n=len(seen),review=bool(REV_AGENT.search(meta.get('description','') or ''))))
    out['subs']=subs
    return out
if __name__=='__main__':
    root=os.path.expanduser('~/.claude/projects/')
    o=open(sys.argv[2],'w')
    for rel in open(sys.argv[1]):
        p=root+rel.strip().lstrip('./') if False else os.path.join(root,rel.strip()[2:])
        try:
            r=scan(p)
        except Exception as ex:
            print('ERR',p,ex,file=sys.stderr);continue
        if r: o.write(json.dumps(r)+'\n');o.flush()
