from pathlib import Path
import sys,json,re,subprocess,os,concurrent.futures
sys.path.insert(0,str(Path('tools/a4').resolve()))
import experiment as e
out=e.ART/'auction-r2';out.mkdir(parents=True,exist_ok=True)
portfolios={1:(7,[3,5,6,8,10]),2:(7,[3,4,5,6,8,12]),3:(31,[3,4,28,29,30]),4:(7,[3,5,8,10,12])}
program=e.ART/'switch.wasm'
def run(job):
 w,micro=job;seat,peers=portfolios[w];key=f'w{w}-'+('microwave-two-partners' if micro else 'baseline');folder=out/key;folder.mkdir(exist_ok=True)
 text,_=e.make_world('full','microwave' if micro else 'tier1',100,seat)
 text=re.sub(r'(?ms)^\[\[a4\.agreement\]\].*?(?=^\[|\Z)','',text)
 far=(((seat-1)//4)+4)%8
 new=[4*((far-1)%8)+1,4*far+1] if micro else []
 for p in peers+new:text+=e.agreement('peer',seat,p,maximum=0)
 world=folder/'world.toml';world.write_text(text)
 cmd=[str(e.SIM),'run-a4',str(world),'--program',str(program),'--as',str(seat),'--json',str(folder/'statement.json')]
 result=subprocess.run(cmd,capture_output=True,text=True,timeout=180,env=dict(os.environ,NETWORKARENA_COMPILE_CACHE='1',RAYON_NUM_THREADS='1'))
 (folder/'stdout.txt').write_text(result.stdout+result.stderr)
 if result.returncode:raise RuntimeError(key+': '+result.stderr[-1000:])
 allst=json.loads((folder/'statement.json').read_text());st=next(s for s in allst if s['as_id']==seat)
 assert '0 programs stopped' in result.stdout and all(not s['failed'] and not s['policy_failed'] and not s['routes_unsettled'] for s in allst)
 row=dict(world=w,microwave=micro,seat=seat,far_partners=new,statement=st,program_sha256=e.digest(program),command=cmd)
 (folder/'result.json').write_text(json.dumps(row,indent=2)+'\n');print(key,'utility',round(st['utility'],2),'tier1_mb',round(st['tier1_mb'],2),flush=True);return row
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool: rows=list(pool.map(run,[(w,m) for w in portfolios for m in [False,True]]))
(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
for w in portfolios:
 b=next(r['statement'] for r in rows if r['world']==w and not r['microwave']);a=next(r['statement'] for r in rows if r['world']==w and r['microwave'])
 print('W',w,'delta utility',round(a['utility']-b['utility'],2),'delta T1mb',round(a['tier1_mb']-b['tier1_mb'],2),'Jane q',round(b['q']['Jane Street'],3),'->',round(a['q']['Jane Street'],3),flush=True)
