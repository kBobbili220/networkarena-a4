#!/usr/bin/env python3
"""Focused Round 1 portfolio models from the user's map/offers. No website access."""
import concurrent.futures
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import experiment as e

WORLDS = {
    1: dict(sector=1,slot=2,seat=7,pending=[3,5,10],sector_peers=[5,6,8],
            names={3:'123455 (map says 12345; confirm identity)',5:'JalebiStreet',6:'Bmobile',8:'network',10:'LAN Lords'},backup_candidates=[5,6]),
    2: dict(sector=1,slot=2,seat=7,pending=[3,5,6,12],sector_peers=[5,6,8],
            names={3:'spatulameow',5:'Toyotathon',6:'LAN Lords',8:'boneless',12:'dinnyrob19'},backup_candidates=[5,6]),
    3: dict(sector=7,slot=2,seat=31,pending=[3,4,29,30],sector_peers=[29,30,32],balance=28,
            names={3:'123455',4:'bevo_baddies',28:'boneless',29:'Jumbo Comets',30:'Rapid Otters',32:'team 21'},backup_candidates=[29,30]),
    4: dict(sector=1,slot=2,seat=7,pending=[3,5,8],sector_peers=[5,6,8],balance=10,
            names={3:'spatulameow',5:'Lucky Herons',6:'quiet routers',8:'bevo_baddies',10:'bmobile'},backup_candidates=[5,6]),
}
OUT=e.ART/'round1'


def setup():
    OUT.mkdir(parents=True,exist_ok=True)
    program=OUT/'programs'/e.digest(e.ART/'switch.wasm')/'switch.wasm'
    program.parent.mkdir(parents=True,exist_ok=True)
    if not program.exists():shutil.copyfile(e.ART/'switch.wasm',program)
    metadata=dict(worlds=WORLDS,source='User-pasted offers/auction snapshot and AGENTS.md ROUND 1',
                  assumptions=['AS IDs inferred as 4*sector+slot+1 using kit numbering; verify in website.',
                               'World 1 map name 12345 is provisionally matched to offer 123455.',
                               'Full ring, seed 100, nominal load, kit mb_scale=0.1; NOT actual hidden Round 1 traffic.',
                               'Other ASes use the kit starter except the explicitly modeled working backup seller.',
                               'All listed offers modeled as standard zero-payment peering; no live offers were signed.',
                               'Backup fee=5, price=0.1/Mb, cap=100 are illustrative test terms, not an approved offer.'],
                  auction_snapshot=dict(microwave_min_cr={1:34,2:28,3:28,4:28},ordinary_min_cr=101,
                                        second_cable_min_cr=10,repair_min_cr=9,private_min_cr=3,
                                        buffer_min_cr=5,memory_min_cr=3),program_sha256=e.digest(program))
    (OUT/'inputs.json').write_text(json.dumps(metadata,indent=2)+'\n')
    return program


def run(job,program):
    key,seat,peers,failure,backup,working=job
    folder=OUT/key;folder.mkdir(exist_ok=True)
    text,_=e.make_world('full','tier1',100,seat)
    for peer in sorted(set(peers)):
        text+=e.agreement('peer',seat,peer,maximum=0)
    if working:
        old=next(t for t in e.tables(text,'a4.as') if e.scalar(t,'id')==5)
        text=text.replace(old,re.sub(r'(?m)^program\s*=.*$','program = '+json.dumps(str(program)),old),1)
    if backup:text+=e.agreement('backup',seat,5,'backup','fee = 5, price = 0.1',100)
    world=folder/'world.toml';world.write_text(text)
    command=[str(e.SIM),'run-a4',str(world),'--program',str(program),'--as',str(seat),
             '--json',str(folder/'statement.json'),'--team-log',str(folder/'switches.log')]
    if failure:
        schedule=folder/'failures.toml'
        schedule.write_text('[schedule]\nworld = "full"\nseed = 100\nrecovery_budget_ms = 500\nduration_ms = 10000\n'
                            '\n[[failure]]\nlink = [71,72]\ndown_ms = 3000\nup_ms = 7000\n'
                            '\n[[failure]]\nlink = [81,82]\ndown_ms = 3000\nup_ms = 7000\n')
        command+=['--failures',str(schedule)]
    p=subprocess.run(command,capture_output=True,text=True,check=True,timeout=180,
                     env=dict(os.environ,NETWORKARENA_COMPILE_CACHE='1',RAYON_NUM_THREADS='1'))
    (folder/'stdout.txt').write_text(p.stdout+p.stderr)
    statements=json.loads((folder/'statement.json').read_text())
    assert '0 programs stopped' in p.stdout and all(not s['failed'] and not s['policy_failed'] and not s['routes_unsettled'] for s in statements)
    own=next(s for s in statements if s['as_id']==seat)
    row=dict(case=key,seat=seat,peers=sorted(set(peers)),pass_failure=failure,backup=backup,
             working_seller=working,statement=own,program_sha256=e.digest(program),command=command)
    (folder/'result.json').write_text(json.dumps(row,indent=2)+'\n')
    print(key,'utility',round(own['utility'],2),flush=True)
    return row


def main():
    program=setup()
    jobs=[('baseline-as7',7,[],False,False,False),('baseline-as31',31,[],False,False,False)]
    for world,w in WORLDS.items():
        peers=sorted(set(w['pending']+w['sector_peers']))
        jobs += [(f'w{world}-pending',w['seat'],w['pending'],False,False,False),
                 (f'w{world}-complete-sector',w['seat'],peers,False,False,False)]
        if 'balance' in w:jobs.append((f'w{world}-balanced',w['seat'],peers+[w['balance']],False,False,False))
    for working in [False,True]:
        for backup in [False,True]:
            jobs.append((f'w1-pass-{"working" if working else "starter"}-{"backup" if backup else "control"}',7,
                         sorted(set(WORLDS[1]['pending']+WORLDS[1]['sector_peers'])),True,backup,working))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda job:run(job,program),jobs))
    (OUT/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
    by={r['case']:r['statement'] for r in rows}
    lines=['# Round 1 focused agreement models','',
           'Sixteen local models, one seed and nominal load. Other teams are represented by the starter, '
           'except the explicit working-seller sensitivity case. These are decision aids, not live score predictions.','',
           '| World | No agreements | Current offers | Add missing sector peers | Sector completion gain |',
           '|---|---:|---:|---:|---:|']
    for world,w in WORLDS.items():
        base=by[f'baseline-as{w["seat"]}']['utility'];pending=by[f'w{world}-pending']['utility'];complete=by[f'w{world}-complete-sector']['utility']
        lines.append(f'| {world} | ${base:.2f} | ${pending:.2f} | ${complete:.2f} | ${complete-pending:+.2f} |')
    lines+=['','## Cover both neighbouring sectors','']
    for world in [3,4]:
        name=WORLDS[world]['names'][WORLDS[world]['balance']]
        change=by[f'w{world}-balanced']['utility']-by[f'w{world}-complete-sector']['utility']
        lines.append(f'- World {world}: add {name} on the currently missing side: ${change:+.2f} in this model.')
    lines+=['','## Backup provider competence','']
    for kind in ['starter','working']:
        before=by[f'w1-pass-{kind}-control'];after=by[f'w1-pass-{kind}-backup']
        lines.append(f'- Same {kind} seller in both controls: buying the illustrative backup changed utility by ${after["utility"]-before["utility"]:+.2f}; backup payments ${sum(after["paid_to"].values()):.2f}.')
    lines+=['','All models completed without stopped programs, failed policies/settlements, or unsettled routes. '
            'Do not share our program with another team; the working seller is a private local sensitivity model. '
            'Nothing was signed or bid on. See inputs.json for names, inferred seats, assumptions and copied auction minimums.','']
    (OUT/'report.md').write_text('\n'.join(lines))
    print('\n'.join(lines))


if __name__=='__main__':main()
