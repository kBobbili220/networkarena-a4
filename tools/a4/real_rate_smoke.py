#!/usr/bin/env python3
"""Check the unscaled port-capacity branch. Short run, not an economic benchmark."""
import json
import os
from pathlib import Path
import re
import subprocess
import experiment

ROOT = experiment.ROOT


def main():
    out = ROOT/'artifacts/a4/real-rate-smoke'
    out.mkdir(parents=True,exist_ok=True)
    text,_ = experiment.make_world('full','tier1',100,1)
    scale = experiment.scalar(text,'mb_scale',float)
    text = re.sub(r'(?m)^((?:link_)?capacity_mbps\s*=\s*)([\d.]+)',
                  lambda m:m[1]+f'{float(m[2])/scale:g}',text)
    text = re.sub(r'(?m)^(rate_mbps\s*=\s*)([\d.]+)',
                  lambda m:m[1]+f'{float(m[2])/scale:g}',text)
    text = re.sub(r'(?m)^mb_scale\s*=.*$','mb_scale = 1',text)
    world = out/'world.toml'; world.write_text(text)
    statements = {}
    for variant in ['starter','reliable']:
        cmd = [str(experiment.SIM),'run-a4',str(world),'--program',str(experiment.ART/(variant+'.wasm')),
               '--as','1','--until-ms','1000','--json',str(out/(variant+'.json'))]
        p = subprocess.run(cmd,capture_output=True,text=True,check=True,
                           env=dict(os.environ,NETWORKARENA_COMPILE_CACHE='1',RAYON_NUM_THREADS='1'))
        (out/(variant+'.txt')).write_text(p.stdout+p.stderr)
        assert '0 programs stopped' in p.stdout and 'program failed' not in p.stdout+p.stderr
        all_rows = json.loads((out/(variant+'.json')).read_text())
        assert all(not s['failed'] and not s['policy_failed'] and not s['routes_unsettled'] for s in all_rows)
        statements[variant] = next(s for s in all_rows if s['as_id']==1)
        assert statements[variant]['q']['Jane Street']==0
    report = {'note':'Unscaled 40 Mb/s Tier-1, seed 100, 1-second functional smoke test; startup and short duration prevent interpreting utility as a season forecast.',
              'program_sha256':experiment.digest(experiment.ART/'reliable.wasm'),
              'all_programs_healthy':True,'calls_q':{k:v['q']['Zoom'] for k,v in statements.items()},
              'trading_q':{k:v['q']['Jane Street'] for k,v in statements.items()}}
    (out/'check.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
