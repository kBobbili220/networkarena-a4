from pathlib import Path
import sys,json,re,subprocess,os,concurrent.futures
sys.path.insert(0,str(Path('tools/a4').resolve()));import experiment as e
out=e.ART/'cheap-auction-r2'
def run(cable):
 text=(e.ART/'auction-r2/w1-baseline/world.toml').read_text();program=e.ART/'switch.wasm'
 block=next(t for t in e.tables(text,'a4.as') if e.scalar(t,'id')==5)
 text=text.replace(block,re.sub(r'(?m)^program\s*=.*$','program = '+json.dumps(str(program)),block),1)
 text+=e.agreement('backup',5,7,'backup','fee = 10, price = 0.15',75)
 if cable:
  block=next(t for t in e.tables(text,'link') if {e.scalar(t,'a'),e.scalar(t,'b')}=={71,72})
  text=text.replace(block,re.sub(r'(?m)^capacity_mbps\s*=.*$','capacity_mbps = 20',block),1)
 folder=out/('sell-backup-cable' if cable else 'sell-backup-base');folder.mkdir(exist_ok=True);world=folder/'world.toml';world.write_text(text)
 failure=folder/'failures.toml';failure.write_text('[schedule]\nworld = "full"\nseed = 100\nrecovery_budget_ms = 500\nduration_ms = 10000\n\n[[failure]]\nlink = [51,52]\ndown_ms = 3000\nup_ms = 7000\n\n[[failure]]\nlink = [61,62]\ndown_ms = 3000\nup_ms = 7000\n')
 cmd=[str(e.SIM),'run-a4',str(world),'--program',str(program),'--as','7','--failures',str(failure),'--json',str(folder/'statement.json'),'--team-log',str(folder/'switches.log')]
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=180,env=dict(os.environ,NETWORKARENA_COMPILE_CACHE='1',RAYON_NUM_THREADS='1'));(folder/'stdout.txt').write_text(p.stdout+p.stderr)
 assert p.returncode==0,p.stderr
 stmts=json.loads((folder/'statement.json').read_text());assert '0 programs stopped' in p.stdout and all(not s['failed'] and not s['policy_failed'] and not s['routes_unsettled'] for s in stmts)
 row=dict(cable=cable,seller=next(s for s in stmts if s['as_id']==7),buyer=next(s for s in stmts if s['as_id']==5),command=cmd)
 (folder/'result.json').write_text(json.dumps(row,indent=2)+'\n');print('selling backup; cable',cable,'seller utility',round(row['seller']['utility'],2),'payments',row['seller']['paid_by'],'buyer utility',round(row['buyer']['utility'],2),flush=True);return row
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(run,[False,True]))
(out/'backup-capacity.json').write_text(json.dumps(rows,indent=2)+'\n')
print('Cable delta seller utility',round(rows[1]['seller']['utility']-rows[0]['seller']['utility'],2),flush=True)
