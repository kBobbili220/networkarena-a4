#!/usr/bin/env python3
"""Offline R6 fixtures, paired checks and release evidence. No website access.

Inputs are the read API snapshot under artifacts/a4/r6. Foreign ASes' private
programs/agreements are unknown: the model explicitly assumes ordinary nearby
peering, starter forwarding, and 12 ms remote links. It is not a score forecast.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import experiment as ex

ROOT=ex.ROOT
OUT=ROOT/'artifacts/a4/r6'
PORTFOLIOS={1:[1,2,3,5,6,9,10],2:[1,2,3,4,5,6,9,11,12,24],
            3:[2,3,4,16,25,26,29,30],4:[1,3,6,8,10,11,12,21]}
REMOTE={1:27,2:24,3:16,4:21}
MISSING={1:8,2:8,3:32,4:5}


def build():
    OUT.mkdir(parents=True,exist_ok=True)
    for name,features in [('safe',[]),('economic',['economic-bulk']),('short',['short-paths'])]:
        subprocess.run(['cargo','build','--offline','--release','--manifest-path',
            str(ROOT/'examples/a4_reliable/Cargo.toml'),'--target','wasm32-unknown-unknown']+
            (['--features',','.join(features)] if features else []),check=True)
        shutil.copyfile(ex.wasm('a4_reliable'),OUT/f'{name}.wasm')
    crate=OUT/'fixtures'; (crate/'src').mkdir(parents=True,exist_ok=True)
    (crate/'Cargo.toml').write_text('''[workspace]
[package]
name="a4_r6_fixture"
version="0.1.0"
edition="2024"
[lib]
crate-type=["cdylib"]
[features]
dump=[]
leak=[]
blackhole=[]
throttle=[]
settlement=[]
[dependencies]
switch_program_sdk={path="'''+str(ROOT/'switch_program_sdk')+'''"}
[profile.release]
opt-level="s"
lto=true
strip=true
''')
    (crate/'src/lib.rs').write_text(
        f'#[path="{ROOT}/examples/a4_starter/src/router.rs"] mod router;\n'+
        f'#[path="{ROOT}/examples/a4_starter/src/policy.rs"] mod policy;\n'+
        f'#[cfg(not(feature="settlement"))] include!("{ROOT}/tools/a4/fixtures/r6_opponent.rs");\n'+
        f'#[cfg(feature="settlement")] include!("{ROOT}/tools/a4/fixtures/r6_settlement.rs");\n')
    for mode in ['fixture-base','dump','leak','blackhole','throttle','settlement']:
        subprocess.run(['cargo','build','--offline','--release','--manifest-path',str(crate/'Cargo.toml'),
                        '--target','wasm32-unknown-unknown']+
                        (['--features',mode] if mode!='fixture-base' else []),check=True)
        shutil.copyfile(crate/'target/wasm32-unknown-unknown/release/a4_r6_fixture.wasm',OUT/f'{mode}.wasm')


def model(w,seed,scenario):
    me=31 if w==3 else 7
    source=ROOT/'worlds/practice/full.toml'
    text=source.read_text()
    text=re.sub(r'(?m)^((?:tier1_)?program\s*=\s*)"([^"]+)"',
        lambda m:m[1]+json.dumps(str((source.parent/m[2]).resolve())),text)
    text=re.sub(r'(?m)^seed\s*=\s*\d+',f'seed = {seed}',text,count=1)
    scale=ex.scalar(text,'mb_scale',float)
    pairs=set()
    def peer(a,b):
        nonlocal text
        if tuple(sorted((a,b))) not in pairs:
            pairs.add(tuple(sorted((a,b))));text+=ex.agreement('peer',a,b)
    # Unknown inter-opponent relationships: explicit generic assumption only.
    for a in range(1,33):
        for b in range(a+1,33):
            if me in (a,b):continue
            sa,sb=(a-1)//4,(b-1)//4
            if (sa-sb)%8 in (0,1,7):peer(a,b)
    def agreement(kind,a,b,terms,cap):
        nonlocal text
        text+=(f'\n[[a4.agreement]]\nkind="{kind}"\na={a}\nb={b}\n'
               f'program="{OUT}/settlement.wasm"\nterms={{ {terms} }}\nmax={cap}\n')
    peers=PORTFOLIOS[w]
    for a in peers:peer(me,a)
    remote=REMOTE[w]; remote_switch=remote*10+5
    ixp=2 if w==1 else 7 if w==3 else 1
    local_hub=me*10+(1 if (me-1)//4==ixp else 2)
    text+=(f'\n[[switch]]\nid={remote_switch}\nas_id={remote}\n'
           f'\n[[link]]\na={remote*10+1}\nb={remote_switch}\ncapacity_mbps={50*scale:g}\nlatency_us=12000\n'
           f'\n[[link]]\na={remote_switch}\nb={local_hub}\ncapacity_mbps={200*scale:g}\nlatency_us=1000\n')
    if w==1: agreement('transit',me,27,'price=0.8',600)
    if w==3 and scenario!='without-redundant':agreement('transit',me,16,'price=0.8',400)
    if w!=1:
        for block in ex.tables(text,'link'):
            if {ex.scalar(block,'a'),ex.scalar(block,'b')}=={me*10+1,me*10+2}:
                text=text.replace(block,re.sub(r'(?m)^capacity_mbps\s*=.*$',f'capacity_mbps={200*scale:g}',block),1)
    if scenario in ['complete','club']:peer(me,MISSING[w])
    if scenario=='club':
        # A real onward service: a neighbouring-sector buyer becomes our
        # customer instead of our peer; free peering remains inside our sector.
        buyer=1 if w!=3 else 2
        old=ex.agreement('peer',me,buyer)
        text=text.replace(old,'')
        agreement('transit',buyer,me,'price=0.5',300)
    if scenario in ['buy-backup','both-backups','starter-backup']:
        agreement('backup',me,6,'backup=1, price=0.5',150)
    if scenario in ['sell-backup','both-backups']:
        agreement('backup',5,me,'backup=1, price_1=0.6, price_2=0.6, price_3=15, price_4=4',200)
    if scenario=='gpt-transit':
        provider=1 if w==3 else 9
        text+=ex.agreement('transit',me,provider,'transit',f'price={0.95 if w==3 else 1.15}, min_on_time=0.7, refund=40',900)
    if scenario in ['buy-backup','both-backups','seller-down','buyer-down','sell-backup','baseline-coop']:
        # Same tested local program in counterparts on both sides of a pair.
        for a in [5,6]:text=program_for(text,a,OUT/'safe.wasm')
    if scenario in ['attacked','attack-control']:
        text=program_for(text,1,OUT/'dump.wasm')
    if scenario=='filtered-target':text=program_for(text,1,OUT/'safe.wasm')
    if scenario in ['leaking','routing-control','blackhole','throttle']:
        text=program_for(text,1,OUT/f'{"leak" if scenario in ["leaking","routing-control"] else scenario}.wasm')
    # Deliberate omissions are recorded in every output row and report.
    return text,me


def program_for(text,seat,program):
    for block in ex.tables(text,'a4.as'):
        if ex.scalar(block,'id')==seat:
            return text.replace(block,re.sub(r'(?m)^program\s*=.*$',f'program="{program}"',block),1)
    raise ValueError(seat)


def failure(me,mode,world_text):
    if mode=='normal':return None
    end=me*10+2
    pair=(me*10+1,end)
    if mode=='buyer':pair=(51,52)
    if mode=='seller':pair=(61,62)
    if mode=='border':pair=(71,51)
    if mode=='access':pair=(me*10+1,me*10+3)
    text='[schedule]\nworld="full"\nseed=100\nrecovery_budget_ms=500\nduration_ms=10000\n'
    pairs=[pair]
    if mode=='ixp':
        owners={ex.scalar(b,'id'):ex.scalar(b,'as_id') for b in ex.tables(world_text,'switch')}
        west=me*10+1
        pairs=[(ex.scalar(b,'a'),ex.scalar(b,'b')) for b in ex.tables(world_text,'link')
            if west in (ex.scalar(b,'a'),ex.scalar(b,'b'))
            and any(owners.get(n) not in (me,100) for n in (ex.scalar(b,'a'),ex.scalar(b,'b')))]
    for a,b in pairs:text+=f'\n[[failure]]\nlink=[{a},{b}]\ndown_ms=3000\nup_ms=7000\n'
    if mode=='pass':
        mate=me+1 if (me-1)%2==0 else me-1
        text+=f'\n[[failure]]\nlink=[{mate*10+1},{mate*10+2}]\ndown_ms=3000\nup_ms=7000\n'
    return text


def run(job):
    w,seed,scenario,variant,mode,load,log=job
    folder=OUT/'runs'/f'w{w}-s{seed}-{scenario}-{variant}-{mode}-x{load:g}'
    folder.mkdir(parents=True,exist_ok=True)
    text,me=model(w,seed,scenario)
    program=OUT/f'{variant}.wasm'
    world=folder/'world.toml';world.write_text(text)
    cmd=[str(ex.SIM),'run-a4',str(world),'--program',str(program),'--as',str(me),
         '--load-scale',str(load),'--json',str(folder/'statements.json')]
    f=failure(me,mode,text)
    if f:
        (folder/'failures.toml').write_text(f);cmd+=['--failures',str(folder/'failures.toml')]
    if log:cmd+=['--log',str(folder/'run.simlog'),'--team-log',str(folder/'team.log')]
    dependencies={p:ex.digest(Path(p)) for p in sorted(set(re.findall(r'(?m)^program\s*=\s*"([^"]+)"',text)))}
    signature=hashlib.sha256((text+(f or '')+ex.digest(program)+ex.digest(ex.SIM)+
        json.dumps(dependencies,sort_keys=True)+str(load)+str(log)).encode()).hexdigest()
    dest=folder/'result.json'
    if dest.exists():
        old=json.loads(dest.read_text())
        if old.get('signature')==signature and old.get('valid'):return old
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=240,
        env=dict(os.environ,NETWORKARENA_COMPILE_CACHE='1',RAYON_NUM_THREADS='1'))
    stdout=p.stdout+p.stderr;(folder/'stdout.txt').write_text(stdout)
    statements=json.loads((folder/'statements.json').read_text()) if p.returncode==0 else []
    valid=p.returncode==0 and '0 programs stopped' in stdout and bool(statements)
    valid=valid and all(not a.get('failed') and not a.get('policy_failed') and
        not a.get('program_failed') and not a.get('routes_unsettled') for a in statements)
    row=dict(world=w,seed=seed,scenario=scenario,variant=variant,failure=mode,load=load,
        valid=valid,signature=signature,program_sha256=ex.digest(program),dependencies=dependencies,command=cmd,
        path=str(folder.relative_to(ROOT)),statements=statements,as_id=me,
        statement=next((s for s in statements if s['as_id']==me),{}))
    dest.write_text(json.dumps(row,indent=2)+'\n')
    return row


def jobs_for(stage):
    jobs=[]
    def add(w,s,v='safe',mode='normal',load=1,seeds=(100,101),log=False):
        jobs.extend((w,seed,s,v,mode,load,log) for seed in seeds)
    if stage=='screen':
        for w in range(1,5):
            for v in ['rollback','safe','economic','short']:add(w,'base',v)
            add(w,'complete')
        add(3,'without-redundant');add(3,'gpt-transit');add(4,'gpt-transit')
        for v in ['rollback','safe']:add(1,'attacked',v)
        for v in ['safe','short']:add(2,'leaking',v)
        for mode in ['fixture-base','dump','blackhole','throttle']:add(1,'base',mode)
        add(1,'club')
        for s in ['baseline-coop','buy-backup','sell-backup','both-backups','starter-backup']:
            for mode in ['normal','crossing','buyer','seller']:add(1,s,mode=mode,seeds=(100,))
    elif stage=='robust':
        for w in range(1,5):
            for mode in ['crossing','pass']:
                for v in ['safe','economic']:add(w,'base',v,mode)
            for v in ['safe','economic']:add(w,'base',v,load=1.5)
        for v in ['safe','short']:add(2,'leaking',v,mode='crossing')
        # A filtering neighbour reverses the dumping experiment.
        for v in ['fixture-base','dump']:
            add(1,'filtered-target',v)
    elif stage=='final':
        for w in range(1,5):
            for mode in ['normal','crossing','pass']:add(w,'base','selected',mode)
            add(w,'base','selected',load=1.5)
    elif stage=='audit':
        for w in range(1,5):
            for mode in ['normal','crossing','pass']:
                add(w,'base','selected',mode,seeds=(100,),log=True)
        add(1,'attacked','selected',log=True,seeds=(100,))
        add(1,'both-backups','selected',mode='crossing',log=True,seeds=(100,))
        for mode in ['border','ixp','access']:
            add(1,'base','selected',mode=mode,log=True,seeds=(100,))
    return jobs


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--build',action='store_true')
    p.add_argument('--stage',choices=['screen','robust','final','audit'])
    p.add_argument('--jobs',type=int,default=4)
    args=p.parse_args()
    if args.build:build()
    if args.stage:
        rows=[];jobs=jobs_for(args.stage);start=time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for f in concurrent.futures.as_completed([pool.submit(run,j) for j in jobs]):
                r=f.result();rows.append(r)
                print(f"{len(rows)}/{len(jobs)} W{r['world']} {r['scenario']} {r['variant']} {r['failure']} valid={r['valid']} utility={r['statement'].get('utility',0):.2f}",flush=True)
        (OUT/f'{args.stage}-results.json').write_text(json.dumps(rows,indent=2)+'\n')
        print(f'{len(rows)} runs, {sum(not r["valid"] for r in rows)} invalid, {time.time()-start:.1f}s')


if __name__=='__main__':main()
