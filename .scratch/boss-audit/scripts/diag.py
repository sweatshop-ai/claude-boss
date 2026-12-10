import json,re,sys,subprocess,os,random,datetime as dt
S=sys.argv[1]
ss=[json.loads(l) for l in open(S+'/sessions.jsonl')]
by={s['sid']:s for s in ss}
b=[s for s in ss if [r for r in s['boss_regs'] if r[1]] and [r for r in s['boss_regs'] if r[1]][-1][1]=='action-list']
s=b[1]
msgs=[]
for l in open(s['path'],errors='replace'):
    if 'cross-session-message' not in l[:3000]: continue
    d=json.loads(l)
    if d.get('type')=='queue-operation' and d.get('operation')=='enqueue':
        m=re.search(r'from-name="([^"]+)"[^>]*>\s*(.{40,90})',d['content'],re.S)
        if m: msgs.append((d['timestamp'],m.group(1),re.sub(r'\s+',' ',m.group(2))[:50]))
random.seed(2)
os.chdir(os.path.expanduser('~/.claude/projects'))
for t,name,tx in random.sample(msgs,10):
    r=subprocess.run(['rg','--no-ignore','-l','--max-depth','4','-g','*.jsonl','-F',tx,'.'],capture_output=True,text=True).stdout.split('\n')
    r=[x for x in r if x and s['sid'] not in x]
    for x in r[:2]:
        sid=os.path.basename(x)[:-6]
        q=by.get(sid)
        print(t[:16],name,'|',tx[:30],'|',x[:60],'...',sid[:8],'tracked' if q else 'NOT-IN-SET',(q['dispatches'][0][2],len(q['dispatches'])) if q and q['dispatches'] else None, 'span',(dt.datetime.fromtimestamp(q['start']).strftime('%H:%M'),dt.datetime.fromtimestamp(q['end']).strftime('%H:%M')) if q else '')
