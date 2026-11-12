#!/usr/bin/env python3
"""Offline A4 paired experiments; Python 3.10+, no third-party packages.

Never contacts the game website. Generated TOML is copied from the supplied kit;
the small reader below only recognizes the kit's scalar/table conventions.
"""
import argparse
import concurrent.futures
import csv
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "artifacts/a4"
SIM = ROOT / "target/release/competitive_net_sim"
SCENARIOS = ["tier1", "sector", "neighbours", "backup", "crossing", "pass", "border", "ixp", "access",
             "transit", "sell-transit", "microwave", "ordinary", "second-cable", "repair", "buffer", "private"]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(variants):
    def cargo(manifest, extra=()):
        subprocess.run(["cargo", "build", "--offline", "--release", "--manifest-path", str(manifest), *extra],
                       cwd=ROOT, check=True)
    cargo(ROOT / "Cargo.toml")
    for name in ["a4_starter", "a4_tier1", "settlements/peering", "settlements/transit", "settlements/backup", "settlements/paid_peering"]:
        cargo(ROOT / "examples" / name / "Cargo.toml", ["--target", "wasm32-unknown-unknown"])
    ART.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(wasm("a4_starter"), ART / "starter.wasm")
    for variant in variants:
        if variant == "starter":
            continue
        feature = {"reliable": None, "nearest": "nearest-exit", "split": "split-priority", "fifo": "fifo"}[variant]
        extra = ["--target", "wasm32-unknown-unknown"]
        if feature:
            extra += ["--features", feature]
        cargo(ROOT / "examples/a4_reliable/Cargo.toml", extra)
        shutil.copyfile(wasm("a4_reliable"), ART / f"{variant}.wasm")
    rules = json.loads((ROOT / "rules.json").read_text())
    manifest = {}
    for name in variants:
        path = ART / f"{name}.wasm"
        if path.stat().st_size > rules["switch_program"]["max_wasm_bytes"]:
            raise ValueError(f"{path} exceeds max_wasm_bytes")
        manifest[name] = {"path": str(path.relative_to(ROOT)), "sha256": digest(path), "bytes": path.stat().st_size}
    (ART / "programs.json").write_text(json.dumps(manifest, indent=2) + "\n")


def wasm(name):
    crate = name.rsplit("/", 1)[-1]
    crate = "settle_" + crate if name.startswith("settlements/") else crate
    return ROOT / "examples" / name / "target/wasm32-unknown-unknown/release" / (crate + ".wasm")


def tables(text, name):
    return re.findall(r"(?ms)^\[\[" + re.escape(name) + r"\]\]\s*\n(.*?)(?=^\[|\Z)", text)


def scalar(text, key, cast=int):
    match = re.search(r"(?m)^" + re.escape(key) + r"\s*=\s*([^\n#]+)", text)
    if not match:
        raise ValueError(f"Missing {key}")
    value = match[1].strip()
    return value.strip('"') if cast is str else cast(value)


def agreement(kind, a, b, template="peering", terms="", maximum=1000):
    return (f'\n[[a4.agreement]]\nkind = "{kind}"\na = {a}\nb = {b}\n'
            f'program = "{wasm("settlements/" + template)}"\nterms = {{ {terms} }}\nmax = {maximum}\n')


def make_world(name, scenario, seed, seat, partner_program=None, far_peers=2):
    source = ROOT / "worlds/practice" / (name + ".toml")
    text = source.read_text()
    text = re.sub(r'(?m)^((?:tier1_)?program\s*=\s*)"([^"]+)"',
                  lambda m: m[1] + json.dumps(str((source.parent / m[2]).resolve())), text)
    text = re.sub(r"(?m)^seed\s*=\s*\d+", f"seed = {seed}", text, count=1)
    seats = {scalar(t,"id"): t for t in tables(text,"a4.as")}
    own = seats[seat]
    sector, slot = scalar(own,"sector"), scalar(own,"slot")
    sectors = max(scalar(t,"sector") for t in seats.values()) + 1
    hubs = {a: [int(n) for n in re.findall(r"switch\s*=\s*(\d+)", t)] for a,t in seats.items()}
    west, east = hubs[seat]
    mates = [a for a,t in seats.items() if a != seat and scalar(t,"sector") == sector]
    other_pass = next(a for a in mates if scalar(seats[a],"slot") // 2 != slot // 2)
    pass_mate = next(a for a in mates if scalar(seats[a],"slot") // 2 == slot // 2)
    near = [a for a,t in seats.items() if scalar(t,"sector") in {(sector-1)%sectors,(sector+1)%sectors}]
    if scenario != "tier1":
        for a in mates:
            text += agreement("peer",seat,a)
    if scenario in {"neighbours", "transit", "sell-transit"}:
        for a in near:
            text += agreement("peer",seat,a)
    if scenario in {"backup", "pass", "repair"}:
        text += agreement("backup",seat,other_pass,"backup",'fee = 5, price = 0.1',100)
    if partner_program:
        # Keep the same cooperating opposite-pass peer even in counterfactual
        # scenarios without a backup agreement; only the agreement should vary.
        old = seats[other_pass]
        new = re.sub(r'(?m)^program\s*=.*$', 'program = ' + json.dumps(str(partner_program)), old)
        text = text.replace(old,new,1)
    if scenario in {"transit", "sell-transit"}:
        provider, customer = near[0], seat
        # Remove this pair's peer agreement: relationship precedence is peer
        # before transit in the kit. Add the provider's own neighbours as peers.
        text = text.replace(agreement("peer",seat,provider), "")
        if scenario == "sell-transit":
            customer, provider = provider, seat
        text += agreement("transit",customer,provider,"transit",'price = 0.5',1000)
        psector = scalar(seats[provider],"sector")
        for a,t in seats.items():
            if a not in {provider,customer} and scalar(t,"sector") in {psector,(psector-1)%sectors,(psector+1)%sectors}:
                if f'a = {provider}\nb = {a}\n' not in text and f'a = {a}\nb = {provider}\n' not in text:
                    text += agreement("peer",provider,a)
    failures = []
    if scenario in {"crossing","backup","pass","repair"}:
        failures.append((west,east))
    if scenario in {"pass","repair"}:
        failures.append(tuple(hubs[pass_mate]))
    if scenario == "border":
        failures.append((west,hubs[mates[0]][0]))
    if scenario == "access":
        own_switches = {scalar(t,"id") for t in tables(text,"switch") if scalar(t,"as_id")==seat}
        access = next(s for s in sorted(own_switches) if s not in {west,east})
        failures.append((west,access))
    if scenario == "ixp":
        # Model loss of this AS's west IXP attachment as all its IXP links down.
        # Exact purchased-hardware failure coupling needs the hardware handout.
        failures += [(scalar(l,"a"),scalar(l,"b")) for l in tables(text,"link")
                     if west in (scalar(l,"a"),scalar(l,"b")) and
                     any(h in (scalar(l,"a"),scalar(l,"b")) for a,hs in hubs.items() if a != seat for h in hs)]
    scale = scalar(text,"mb_scale",float)
    if scenario in {"microwave","ordinary"}:
        far = (sector + sectors//2)%sectors
        remote = seat*10 + 5
        if remote in [scalar(t,"id") for t in tables(text,"switch")]:
            raise ValueError("Cross-ring switch ID already occupied")
        cap,delay = (50,12000) if scenario == "microwave" else (100,22000)
        text += f'\n[[switch]]\nid = {remote}\nas_id = {seat}\n'
        text += f'\n[[link]]\na = {west}\nb = {remote}\ncapacity_mbps = {cap*scale:g}\nlatency_us = {delay}\n'
        for a,t in seats.items():
            s = scalar(t,"sector")
            if s not in {far,(far-1)%sectors}:
                continue
            hub = hubs[a][0 if s == far else 1]
            text += f'\n[[link]]\na = {remote}\nb = {hub}\ncapacity_mbps = {200*scale:g}\nlatency_us = 1000\n'
            if far_peers == 8 or scalar(t,"slot") == 0:
                text += agreement("peer",seat,a)
    if scenario in {"second-cable","private"}:
        pair = {west,east} if scenario == "second-cable" else {west,hubs[mates[0]][0]}
        extra = 100 if scenario == "second-cable" else 200
        for block in tables(text,"link"):
            if {scalar(block,"a"),scalar(block,"b")} == pair:
                new = re.sub(r"(?m)^capacity_mbps\s*=.*$",f"capacity_mbps = {scalar(block,'capacity_mbps',float)+extra*scale:g}",block)
                text = text.replace(block,new,1)
                break
        else:
            raise ValueError("Hardware link not found")
    if scenario == "buffer":
        for block in tables(text,"switch"):
            if scalar(block,"as_id") == seat:
                text = text.replace(block,block.rstrip()+"\nqueue_capacity_bytes = 25000\n\n",1)
    schedule = f'[schedule]\nworld = "{name}"\nseed = {seed}\nrecovery_budget_ms = 500\nduration_ms = 10000\n'
    for a,b in failures:
        up = 5000 if scenario == "repair" and {a,b} == {west,east} else 7000
        schedule += f'\n[[failure]]\nlink = [{a}, {b}]\ndown_ms = 3000\nup_ms = {up}\n'
    return text, schedule if failures else None


def run_one(job):
    args,world,scenario,seed,load,variant = job
    folder = args.output / f"{world}-{scenario}-s{seed}-x{load:g}-{variant}"
    folder.mkdir(parents=True,exist_ok=True)
    text,fail = make_world(world,scenario,seed,args.seat,
                           args.programs / "reliable.wasm" if args.cooperative_backup else None,args.far_peers)
    worldpath = folder / "world.toml"
    worldpath.write_text(text)
    program = args.programs / f"{variant}.wasm"
    cmd = [str(SIM),"run-a4",str(worldpath),"--program",str(program),"--as",str(args.seat),
           "--load-scale",str(load),"--json",str(folder/"statement.json")]
    if fail:
        (folder/"failures.toml").write_text(fail)
        cmd += ["--failures",str(folder/"failures.toml")]
    if args.log:
        cmd += ["--log",str(folder/"run.simlog")]
    signature = hashlib.sha256((text+(fail or "")+digest(program)+args.sim_hash+str(load)+str(args.log)).encode()).hexdigest()
    if args.cooperative_backup:
        signature = hashlib.sha256((signature+digest(args.programs/"reliable.wasm")).encode()).hexdigest()
    if args.resume and (folder/"result.json").exists():
        old = json.loads((folder/"result.json").read_text())
        if old.get("signature") == signature:
            return old
    env = dict(os.environ,NETWORKARENA_COMPILE_CACHE="1",RAYON_NUM_THREADS="1")
    p = subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=300,env=env)
    stdout = p.stdout + p.stderr
    (folder/"stdout.txt").write_text(stdout)
    stopped = re.search(r"(\d+) programs stopped",stdout)
    valid = p.returncode == 0 and stopped is not None and stopped[1] == "0" and "program failed" not in stdout
    statements = json.loads((folder/"statement.json").read_text()) if p.returncode == 0 else []
    st = next((s for s in statements if s["as_id"] == args.seat),{})
    valid = valid and bool(st) and all(not s["failed"] and not s["policy_failed"] and not s["routes_unsettled"] for s in statements)
    row = dict(world=world,scenario=scenario,seed=seed,load=load,variant=variant,valid=valid,
               signature=signature,program_sha256=digest(program),simulator_sha256=args.sim_hash,
               compile_cache=True,command=cmd,statement=st,
               path=str(folder.relative_to(ROOT)) if folder.is_relative_to(ROOT) else str(folder))
    (folder/"result.json").write_text(json.dumps(row,indent=2)+"\n")
    return row


def summarize(rows,output):
    pairs = {(r['world'],r['scenario'],r['seed'],r['load'],r['variant']): r for r in rows}
    groups = {}
    for r in rows:
        key = (r['world'],r['scenario'],r['load'],r['variant'])
        groups.setdefault(key,[]).append(r)
    summaries = []
    for key,group in sorted(groups.items()):
        world,scenario,load,variant = key
        utilities = [r['statement']['utility'] for r in group if r['valid']]
        delta = []
        for r in group:
            base = pairs.get((world,scenario,r['seed'],load,'starter'))
            if r['valid'] and base and base['valid']:
                delta.append(r['statement']['utility']-base['statement']['utility'])
        mean = statistics.mean(delta) if delta else None
        # Descriptive normal interval only, not a formal multiple-comparison gate.
        se = statistics.stdev(delta)/math.sqrt(len(delta)) if len(delta)>1 else None
        summaries.append(dict(world=world,scenario=scenario,load=load,variant=variant,
                              runs=len(group),invalid=sum(not r['valid'] for r in group),
                              mean_utility=statistics.mean(utilities) if utilities else None,
                              mean_delta=mean,min_delta=min(delta) if delta else None,
                              delta_ci95_low=mean-1.96*se if se is not None else None,
                              delta_ci95_high=mean+1.96*se if se is not None else None))
    (output/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
    (output/"summary.json").write_text(json.dumps(summaries,indent=2)+"\n")
    with (output/"summary.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(summaries[0]) if summaries else [])
        writer.writeheader(); writer.writerows(summaries)
    lines = ["world scenario load variant runs invalid utility delta_vs_starter"]
    for s in summaries:
        fmt = lambda x: "n/a" if x is None else f"{x:.2f}"
        lines.append(f"{s['world']} {s['scenario']} {s['load']:g} {s['variant']} {s['runs']} {s['invalid']} {fmt(s['mean_utility'])} {fmt(s['mean_delta'])}")
    (output/"summary.txt").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--build",action="store_true")
    p.add_argument("--build-only",action="store_true")
    p.add_argument("--exhaustive",action="store_true",help="Opt into ten seeds, four loads, and the full optimization matrix")
    p.add_argument("--variants",nargs="+",choices=["starter","reliable","nearest","split","fifo"],default=["starter","reliable"])
    p.add_argument("--worlds",nargs="+",choices=["practice","full"],default=["practice","full"])
    p.add_argument("--scenarios",nargs="+",choices=SCENARIOS)
    p.add_argument("--seeds",nargs="+",type=int)
    p.add_argument("--loads",nargs="+",type=float)
    p.add_argument("--seat",type=int,default=1)
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--output",type=Path,default=ART/"experiments")
    p.add_argument("--resume",action="store_true")
    p.add_argument("--log",action="store_true",help="Save replays (large); use for targeted failure audits")
    p.add_argument("--cooperative-backup",action="store_true",help="Model an opposite-pass seller with working MED routing; compare against starter seller separately")
    p.add_argument("--far-peers",type=int,choices=[2,8],default=2,help="Two cross-ring partners by default, one from each far sector; eight models universal far-IXP peering")
    args = p.parse_args()
    if args.scenarios is None:
        args.scenarios = ["tier1","sector","neighbours","crossing","pass","backup","border","ixp"] if args.exhaustive else ["sector","crossing","pass","backup","border","ixp","access"]
    if args.seeds is None: args.seeds = list(range(10)) if args.exhaustive else [100]
    if args.loads is None: args.loads = [0.75,1,1.5,2] if args.exhaustive else [1]
    if args.build or args.build_only:
        build(list(dict.fromkeys(args.variants + (["reliable"] if args.cooperative_backup else []))))
    if args.build_only:
        return
    if args.jobs < 1 or any(x <= 0 or not math.isfinite(x) for x in args.loads):
        p.error("jobs and loads must be positive and finite")
    args.output = args.output.resolve(); args.output.mkdir(parents=True,exist_ok=True)
    # Pin immutable content-addressed copies for the whole run. Rebuilding a
    # candidate elsewhere cannot silently change half of a paired experiment.
    pinned = args.output / "programs"
    pinned.mkdir(exist_ok=True)
    paths = {}
    for variant in dict.fromkeys(args.variants + (["reliable"] if args.cooperative_backup else [])):
        source = ART / f"{variant}.wasm"
        destination = pinned / digest(source) / (variant + ".wasm")
        destination.parent.mkdir(exist_ok=True)
        if not destination.exists():
            shutil.copyfile(source,destination)
        paths[variant] = destination
    # Common view directory uses hashes from all selected programs.
    bundle_hash = hashlib.sha256(json.dumps({k:digest(v) for k,v in sorted(paths.items())}).encode()).hexdigest()
    args.programs = pinned / bundle_hash
    args.programs.mkdir(exist_ok=True)
    for variant,source in paths.items():
        destination = args.programs / (variant + ".wasm")
        if not destination.exists():
            shutil.copyfile(source,destination)
    args.sim_hash = digest(SIM)
    jobs = [(args,*values) for values in itertools.product(args.worlds,args.scenarios,args.seeds,args.loads,args.variants)]
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = [pool.submit(run_one,job) for job in jobs]
        for f in concurrent.futures.as_completed(futures):
            r = f.result(); rows.append(r)
            print(f"[{len(rows)}/{len(jobs)}] {r['world']} {r['scenario']} seed={r['seed']} load={r['load']:g} {r['variant']} valid={r['valid']}",flush=True)
    summarize(rows,args.output)
    if any(not r['valid'] for r in rows):
        sys.exit(1)


if __name__ == "__main__":
    main()
