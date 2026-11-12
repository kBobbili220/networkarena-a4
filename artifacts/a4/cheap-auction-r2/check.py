from pathlib import Path
import sys,json,re,subprocess,os,concurrent.futures
sys.path.insert(0,str(Path('tools/a4').resolve()))
import experiment as e
out=e.ART/'cheap-auction-r2';out.mkdir(parents=True,exist_ok=True)
source=e.ART/'auction-r2'
def run(job):
 w,kind=job;seat=31 if w==3 else 7;west=seat*10+1;east=west+1
 text=(source/f'w{w}-baseline/world.toml').read_text();scale=e.scalar(text,'mb_scale',float)
 if kind.startswith('buffer'):
  sw=west if kind=='buffer-west' else east
  block=next(t for t in e.tables(text,'switch') if e.scalar(t,'id')==sw)
  text=text.replace(block,block.rstrip()+'\nqueue_capacity_bytes = 25000\n\n',1)
 else:
  partner=29 if w==3 else 5
  pair={west,east} if kind=='cable' else {west,partner*10+1}
  block=next(t for t in e.tables(text,'link') if {e.scalar(t,'a'),e.scalar(t,'b')}==pair)
  text=text.replace(block,re.sub(r'(?m)^capacity_mbps\s*=.*$',f"capacity_mbps = {e.scalar(block,'capacity_mbps',float)+(100 if kind=='cable' else 200)*scale:g}",block),1)
 folder=out/f'w{w}-{kind}';folder.mkdir(exist_ok=True);world=folder/'world.toml';world.write_text(text)
 cmd=[str(e.SIM),'run-a4',str(world),'--program',str(e.ART/'switch.wasm'),'--as',str(seat),'--json',str(folder/'statement.json'),'--team-log',str(folder/'switches.log')]
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=180,env=dict(os.environ,NETWORKARENA_COMPILE_CACHE='1',RAYON_NUM_THREADS='1'));(folder/'stdout.txt').write_text(p.stdout+p.stderr)
 assert p.returncode==0,p.stderr
 stmts=json.loads((folder/'statement.json').read_text());st=next(s for s in stmts if s['as_id']==seat)
 assert '0 programs stopped' in p.stdout and all(not s['failed'] and not s['policy_failed'] and not s['routes_unsettled'] for s in stmts)
 base=json.loads((source/f'w{w}-baseline/result.json').read_text())['statement']
 row=dict(world=w,kind=kind,statement=st,delta_utility=st['utility']-base['utility'],tier1_mb_reduction=base['tier1_mb']-st['tier1_mb'],command=cmd,program_sha256=e.digest(e.ART/'switch.wasm'))
 (folder/'result.json').write_text(json.dumps(row,indent=2)+'\n');print('W',w,kind,'utility delta',round(row['delta_utility'],3),'T1mb reduction',round(row['tier1_mb_reduction'],3),flush=True);return row
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(run,[(w,k) for w in [1,3] for k in ['cable','buffer-west','buffer-east','private']]))
(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
