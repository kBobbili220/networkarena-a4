#!/usr/bin/env python3
"""R8 evidence, paired tests and fail-closed release packaging. No website actions.

Own topology and failures come from actual R7 exports. Opponent routing and the
unobserved portions of cross-ring links remain assumptions, checked against the
real statements. A failed calibration prevents promotion, regardless of gains.
"""
import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess

import experiment as ex

ROOT = ex.ROOT
OUT = ROOT / 'artifacts/a4/r8'
FEATURES = 'economic-bulk,tier1-calls-priority,r8-release'
SEEDS = (100, 101, 102)
REQUIRED_CHECKS = ['native_default', 'native_candidate', 'wasm_baseline', 'wasm_candidate', 'release_gates']
ASSUMPTIONS = [
    'Opponent forwarding uses starter code. Shadow customer relationships reproduce the selected exports observed in our R7 FIB; they are route abstractions, not claims about real contracts.',
    'Unobserved nearby and cross-ring far-side relationships assume free peering; private alternative paths remain unknown.',
    'Only the observed portion of remote links is known; their hidden upstream leg is assumed 12 ms, 5 Mbps scaled.',
    'Actual opponent blackholing/throttling and R7 private traffic seed are unavailable.',
    'Legacy on-time settlement fixture models published terms; it does not execute modern agreement WASM.',
    'Replay packet snapshots omit DSCP; class-level delivery calibration uses official statements.',
]


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + '\n')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_checked(cmd, log, env=None):
    p = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, env=env)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(p.stdout + p.stderr)
    if p.returncode:
        raise RuntimeError(f'command failed ({p.returncode}); see {log}')
    return p.stdout


def prepare(downloads, evidence):
    OUT.mkdir(parents=True, exist_ok=True)
    state = json.loads((evidence / 'a4-r8-state').read_text())
    if state['next_round']['n'] != 8:
        raise ValueError('R8 workflow requires a Round 8 API snapshot')
    if {x['world'] for x in state['statements'] if x['round']==7} != {1,2,3,4}:
        raise ValueError('all four official R7 statements are required')
    for src, dest in [('a4-r8-state', 'state.json'), ('a4-r8-rules', 'rules.json'), ('a4-r8-rd', 'rd.json')]:
        shutil.copyfile(evidence / src, OUT / dest)
    inputs = {}
    for w in range(1, 5):
        inputs[w] = {}
        for kind, suffix in [('log', 'log'), ('replay', 'simlog')]:
            src = downloads / f'{kind}-w{w}-r7.{suffix}'
            if not src.is_file() or not src.stat().st_size:
                raise ValueError(f'missing or empty R7 export: {src}')
            dst = OUT / 'evidence' / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            inputs[w][kind] = {'path': str(dst.relative_to(ROOT)), 'sha256': sha(dst), 'bytes': dst.stat().st_size}
        for kind in ['border', 'readings']:
            shutil.copyfile(evidence / f'a4-r8-{kind}-w{w}-r7', OUT / 'evidence' / f'{kind}-w{w}-r7.csv')
        audit = json.loads(run_checked([str(ROOT / 'target/debug/a4_audit'),
            str(OUT / 'evidence' / f'replay-w{w}-r7.simlog'), str(31 if w == 3 else 7)],
            OUT / f'actual-r7-w{w}-audit.json'))
        dump(OUT / f'actual-r7-w{w}-audit.json', audit)
    shutil.copyfile(ROOT / 'artifacts/a4/r7/switch.wasm', OUT / 'rollback-v7.wasm')
    dump(OUT / 'inputs.json', {'exports': inputs, 'state_sha256': sha(OUT / 'state.json'),
        'rules_sha256': sha(OUT / 'rules.json'), 'assumptions': ASSUMPTIONS})


def build():
    run_checked(['cargo', 'build', '--offline', '--locked', '--release', '--target',
        'wasm32-unknown-unknown', '--manifest-path', 'examples/a4_reliable/Cargo.toml',
        '--features', FEATURES], OUT / 'checks/build.log')
    shutil.copyfile(ex.wasm('a4_reliable'), OUT / 'candidate.wasm')
    max_bytes = json.loads((OUT / 'rules.json').read_text())['switch_program']['max_wasm_bytes']
    if (OUT / 'candidate.wasm').stat().st_size > max_bytes:
        raise ValueError('candidate exceeds current WASM size limit')
    # The host project and settlement fixture are separate from the submission.
    # Pin fixture bytes rather than treating them as real modern agreements.
    for name in ['settlement', 'dump', 'throttle']:
        shutil.copyfile(ROOT / f'artifacts/a4/r6/{name}.wasm', OUT / f'{name}.wasm')
    checks = {}
    for name, features in [('default', ''), ('candidate', FEATURES)]:
        cmd = ['cargo', 'test', '--offline', '--locked', '--manifest-path', 'examples/a4_reliable/Cargo.toml']
        if features:
            cmd += ['--features', features]
        run_checked(cmd, OUT / f'checks/native-{name}.log')
        checks[f'native_{name}'] = True
    for name, flags in [('baseline', {}), ('candidate', {'A4_TEST_CALLS_PRIORITY': '1', 'A4_TEST_BUILD': 'a4-r8-calls-v1'})]:
        env = dict(os.environ, A4_TEST_WASM=str(OUT / ('rollback-v7.wasm' if name == 'baseline' else 'candidate.wasm')),
            A4_TEST_ECONOMIC='1', **flags)
        # Do not inherit a previous profile's feature expectations.
        if name == 'baseline':
            env.pop('A4_TEST_CALLS_PRIORITY', None)
            env['A4_TEST_BUILD'] = 'a4-r6-filter-v1'
        run_checked(['cargo', 'test', '--offline', '--locked', '--test', 'a4_reliable'],
            OUT / f'checks/wasm-{name}.log', env)
        checks[f'wasm_{name}'] = True
    run_checked(['python3', '-m', 'unittest', 'discover', '-s', 'tools/a4', '-p', 'test_round8.py', '-v'],
        OUT / 'checks/release-gates.log')
    checks['release_gates'] = True
    checks['program_sha256'] = {name:sha(OUT / file) for name,file in
        [('baseline','rollback-v7.wasm'),('candidate','candidate.wasm')]}
    dump(OUT / 'checks.json', checks)


def replace_link(text, a, b, config):
    for block in ex.tables(text, 'link'):
        if {ex.scalar(block, 'a'), ex.scalar(block, 'b')} == {a, b}:
            replacement = re.sub(r'(?m)^capacity_mbps\s*=.*$',
                f'capacity_mbps = {config["bandwidth_bps"] / 1e6:g}', block)
            replacement = re.sub(r'(?m)^latency_us\s*=.*$',
                f'latency_us = {config["latency_ns"] / 1000:g}', replacement)
            return text.replace(block, replacement, 1)
    raise ValueError(f'expected existing link {a}-{b}')


def model(w, seed, scenario):
    me = 31 if w == 3 else 7
    text, _ = ex.make_world('full', 'tier1', seed, me)
    rules = json.loads((OUT / 'rules.json').read_text())
    for cls in rules['classes']:
        block = next(b for b in ex.tables(text,'a4.class') if ex.scalar(b,'id')==cls['id'])
        for field,rule in [('target_ms','target_ms'),('price','home_price_per_mb'),('contract','company_contract_per_sector')]:
            if ex.scalar(block,field,float) != cls[rule]:
                raise ValueError(f'practice class {cls["id"]} {field} differs from current rules')
    if ex.scalar(text,'tier1_price',float) != rules['tier1_fee_per_mb']:
        raise ValueError('practice Tier-1 price differs from current rules')
    profile = json.loads((OUT / f'actual-r7-w{w}-audit.json').read_text())['profile']
    log = (OUT / 'evidence' / f'log-w{w}-r7.log').read_text()
    borders = {(int(sw), int(port)): (kind, int(peer)) for sw, port, kind, peer in re.findall(
        r'\d+ (\d+) as=\d+ sw=\d+ PORT port=(\d+) kind=(peer|provider|customer) peer_as=(\d+)', log)}
    # Keep the measured local physical links, including currently unsigned ones.
    switches = {ex.scalar(b, 'id') for b in ex.tables(text, 'switch')}
    base_links = {tuple(sorted((ex.scalar(b,'a'),ex.scalar(b,'b')))) for b in ex.tables(text,'link')}
    remote = {}
    for link in profile['links']:
        a, b, cfg = link['a'], link['b'], link['config']
        if tuple(sorted((a,b))) in base_links:
            text = replace_link(text, a, b, cfg)
        elif (a not in switches) or (b not in switches) or a in remote or b in remote:
            far = a if a not in switches or a in remote else b
            owner = link['a_owner'] if far == a else link['b_owner']
            if far not in remote:
                # Hidden upstream topology is an explicit calibration risk.
                remote[far] = owner
                switches.add(far)
                text += (f'\n[[switch]]\nid={far}\nas_id={owner}\n'
                    f'\n[[link]]\na={owner * 10 + 1}\nb={far}\ncapacity_mbps=5\nlatency_us=12000\n')
            text += (f'\n[[link]]\na={a}\nb={b}\ncapacity_mbps={cfg["bandwidth_bps"]/1e6:g}'
                f'\nlatency_us={cfg["latency_ns"]/1000:g}\n')
    pairs = set()
    def peer(a, b):
        nonlocal text
        key = tuple(sorted((a, b)))
        if key not in pairs:
            pairs.add(key)
            text += ex.agreement('peer', a, b)
    # This opponent graph is assumed, never passed off as measured reality.
    for a in range(1, 33):
        for b in range(a + 1, 33):
            if me not in (a, b) and ((a - 1)//4 - (b - 1)//4) % 8 in (0, 1, 7):
                peer(a, b)
    for kind, partner in sorted(set(borders.values())):
        if kind == 'peer':
            peer(me, partner)
        else:
            a, b = (me, partner) if kind == 'provider' else (partner, me)
            if (w, partner) not in [(1, 27), (3, 16)]:
                raise ValueError(f'unmodeled paid relationship W{w} AS{partner}')
            text += (f'\n[[a4.agreement]]\nkind="transit"\na={a}\nb={b}\n'
                f'program="{OUT}/settlement.wasm"\nterms={{price=0.8}}\nmax={600 if w==1 else 400}\n')
    # A far switch is located at our IXP, not connected exclusively to us.
    # Include its possible other far-side members. Agreements on these hidden
    # attachments are assumptions, not evidence of actual signed peerings.
    physical = {tuple(sorted((ex.scalar(b,'a'),ex.scalar(b,'b')))) for b in ex.tables(text,'link')}
    def physical_link(a,b,latency_us=1000,capacity=20):
        nonlocal text
        pair = tuple(sorted((a,b)))
        if pair not in physical:
            physical.add(pair)
            text += f'\n[[link]]\na={a}\nb={b}\ncapacity_mbps={capacity}\nlatency_us={latency_us}\n'
    for far,owner in remote.items():
        local = next(x['b'] if x['a']==far else x['a'] for x in profile['links'] if far in (x['a'],x['b']))
        ixp = ((me-1)//4 + (1 if local%10==2 else 0)) % 8
        for dest in range(1,33):
            sector = (dest-1)//4
            if sector not in (ixp,(ixp-1)%8) or dest in (me,owner):
                continue
            hub = dest*10+(1 if sector==ixp else 2)
            physical_link(far,hub)
            peer(owner,dest)
    # A selected route proves the border neighbor advertised the destination.
    # Reproduce that reach, rather than silently dropping the observed exports
    # as the old all-starter model did. Hidden paths remain bounded proxies.
    observed = set()
    for switch,entries in profile['initial_fib'].items():
        for e in entries:
            port = e['action'].get('SetEgress',{}).get('port') if isinstance(e['action'],dict) else None
            border = borders.get((int(switch),port))
            if e['prefix_len'] in (16,17) and border:
                dest = (e['key']>>16)&255
                partner = border[1]
                if dest not in (me,partner):
                    observed.add((partner,dest))
    for index,(partner,dest) in enumerate(sorted(observed)):
        # Remove assumed peer labels before introducing a shadow customer:
        # legacy SDK relationship selection otherwise keeps the peer label.
        for a,b in [(partner,dest),(dest,partner)]:
            text = text.replace(ex.agreement('peer',a,b),'')
        pairs.discard(tuple(sorted((partner,dest))))
        if not any(tuple(sorted((x['a_owner'],x['b_owner'])))==tuple(sorted((partner,dest))) for x in profile['links']):
            # Nearby sectors have a physical IXP link already. Far destinations
            # may use the far attachment just added; only otherwise add a
            # synthetic hidden-path proxy, explicitly not purchased hardware.
            owners = {ex.scalar(b,'id'):ex.scalar(b,'as_id') for b in ex.tables(text,'switch')}
            adjacent = any({owners[a],owners[b]}=={partner,dest} for a,b in physical)
            if not adjacent:
                proxy = 10000+index
                text += f'\n[[switch]]\nid={proxy}\nas_id={partner}\n'
                switches.add(proxy)
                physical_link(partner*10+1,proxy,latency_us=12000,capacity=5)
                physical_link(proxy,dest*10+1)
        text += (f'\n[[a4.agreement]]\nkind="transit"\na={dest}\nb={partner}\n'
            f'program="{ex.wasm("settlements/peering")}"\nterms={{}}\nmax=0\n')
    if scenario in ('dump', 'throttle'):
        target = 1 if w == 2 else 6
        for block in ex.tables(text, 'a4.as'):
            if ex.scalar(block, 'id') == target:
                text = text.replace(block, re.sub(r'(?m)^program\s*=.*$',
                    f'program="{OUT}/{scenario}.wasm"', block), 1)
                break
    own_links = [x for x in profile['links'] if me in (x['a_owner'], x['b_owner'])]
    failure = '[schedule]\nworld="full"\nseed=100\nrecovery_budget_ms=500\nduration_ms=10000\n'
    events = []
    if scenario == 'observed':
        by_id = {x['id']: x for x in own_links}
        down = {}
        for event in profile['failures']:
            if not event['up']:
                down[event['id']] = event['at_ms']
            elif event['id'] in down:
                x = by_id[event['id']]
                events.append((x['a'], x['b'], down[event['id']], event['at_ms']))
    elif scenario == 'crossing':
        events.append((me*10+1, me*10+2, 3000, 4350 if w == 4 else 5700))
    elif scenario == 'ixp':
        for x in own_links:
            if me*10+1 in (x['a'], x['b']) and x['a_owner'] != x['b_owner'] and 100 not in (x['a_owner'], x['b_owner']):
                events.append((x['a'], x['b'], 3000, 4350 if w == 4 else 5700))
    for a, b, down, up in events:
        failure += f'\n[[failure]]\nlink=[{a},{b}]\ndown_ms={int(down)}\nup_ms={int(up)}\n'
    return text, failure if events else None, me


def simulation(job):
    w, seed, scenario, variant = job
    folder = OUT / 'runs' / f'w{w}-s{seed}-{scenario}-{variant}'
    folder.mkdir(parents=True, exist_ok=True)
    text, failure, me = model(w, seed, scenario)
    links = [tuple(sorted((ex.scalar(b,'a'),ex.scalar(b,'b')))) for b in ex.tables(text,'link')]
    if len(links) != len(set(links)):
        raise ValueError(f'duplicate physical link W{w}')
    own_pairs = [tuple(sorted((ex.scalar(b,'a'),ex.scalar(b,'b')))) for b in ex.tables(text,'a4.agreement')
        if me in (ex.scalar(b,'a'),ex.scalar(b,'b'))]
    if len(own_pairs) != len(set(own_pairs)):
        raise ValueError(f'conflicting own agreement labels W{w}')
    world = folder / 'world.toml'
    world.write_text(text)
    program = OUT / ('candidate.wasm' if variant == 'candidate' else 'rollback-v7.wasm')
    cmd = [str(ex.SIM), 'run-a4', str(world), '--program', str(program), '--as', str(me),
        '--json', str(folder / 'statements.json'), '--log', str(folder / 'run.simlog'),
        '--team-log', str(folder / 'team.log')]
    if failure:
        (folder / 'failures.toml').write_text(failure)
        cmd += ['--failures', str(folder / 'failures.toml')]
    deps = {p: sha(p) for p in sorted(set(re.findall(r'(?m)^(?:tier1_)?program\s*=\s*"([^"]+)"', text)))}
    signature = hashlib.sha256((text + (failure or '') + sha(program) + sha(ex.SIM) +
        json.dumps(deps, sort_keys=True) + sha(ROOT / 'target/debug/a4_audit')).encode()).hexdigest()
    result_path = folder / 'result.json'
    if result_path.exists():
        old = json.loads(result_path.read_text())
        if (old.get('signature') == signature and old['valid'] and
                old.get('simulator_sha256') == sha(ex.SIM) and
                old.get('auditor_sha256') == sha(ROOT / 'target/debug/a4_audit')):
            return old
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=300,
        env=dict(os.environ, NETWORKARENA_COMPILE_CACHE='1', RAYON_NUM_THREADS='1'))
    stdout = p.stdout + p.stderr
    (folder / 'stdout.txt').write_text(stdout)
    statements = json.loads((folder / 'statements.json').read_text()) if p.returncode == 0 else []
    healthy = bool(statements) and '0 programs stopped' in stdout and all(not any(s.get(k) for k in
        ['failed', 'program_failed', 'policy_failed', 'routes_unsettled']) for s in statements)
    audit = {}
    if healthy:
        audit = json.loads(run_checked([str(ROOT / 'target/debug/a4_audit'), str(folder / 'run.simlog'), str(me)], folder / 'audit.json'))
        healthy = all(audit[k] == 0 for k in ['false_link_declarations', 'packets_with_persistent_revisits', 'ttl_drops_at_own_switches'])
    row = dict(world=w, seed=seed, scenario=scenario, variant=variant, valid=healthy,
        signature=signature, program_sha256=sha(program), dependencies=deps, command=cmd,
        simulator_sha256=sha(ex.SIM), auditor_sha256=sha(ROOT / 'target/debug/a4_audit'),
        statement=next((s for s in statements if s['as_id'] == me), {}),
        audit={k:v for k,v in audit.items() if k != 'profile'}, path=str(folder.relative_to(ROOT)))
    dump(result_path, row)
    return row


def calls_fraction(statement):
    offered = statement.get('offered_mb', {}).get('Calls', 0)
    return statement.get('on_time_mb', {}).get('Calls', 0) / offered if offered else None


def conditions_digest(row):
    """Verify the saved run signature before pairing its experimental inputs."""
    cmd = row['command']
    text = Path(cmd[2]).read_text()
    failure = Path(cmd[cmd.index('--failures')+1]).read_text() if '--failures' in cmd else ''
    deps = json.dumps(row['dependencies'],sort_keys=True)
    signature = hashlib.sha256((text+failure+row['program_sha256']+row['simulator_sha256']+
        deps+row['auditor_sha256']).encode()).hexdigest()
    if signature != row['signature']:
        raise ValueError(f'saved experimental inputs changed for {row["path"]}')
    return hashlib.sha256((text+failure+row['simulator_sha256']+deps+row['auditor_sha256']).encode()).hexdigest()


def calibration(rows, state):
    comparisons = []
    for w in range(1, 5):
        actual = next(x['statement'] for x in state['statements'] if x['round'] == 7 and x['world'] == w)
        row = next((x for x in rows if x['world'] == w and x['seed'] == 100 and
            x['scenario'] == 'observed' and x['variant'] == 'baseline'), None)
        measured = row['statement'] if row else {}
        actual_calls, model_calls = calls_fraction(actual), calls_fraction(measured)
        errors = {
            'tier1_relative': abs(measured.get('tier1_mb', 0) - actual['tier1_mb']) / actual['tier1_mb'],
            'calls_fraction': abs(model_calls - actual_calls) if model_calls is not None else None,
            'zoom_q': abs(measured.get('q', {}).get('Zoom', 0) - actual['q']['Zoom']),
        }
        passed = bool(row and row['valid'] and errors['tier1_relative'] <= .10 and
            errors['calls_fraction'] is not None and errors['calls_fraction'] <= .03 and errors['zoom_q'] <= .03)
        comparisons.append(dict(world=w, passed=passed, errors=errors,
            actual={'tier1_mb': actual['tier1_mb'], 'calls_fraction':actual_calls, 'zoom_q':actual['q']['Zoom']},
            modeled={'tier1_mb': measured.get('tier1_mb'), 'calls_fraction':model_calls, 'zoom_q':measured.get('q',{}).get('Zoom')}))
    return {'passed': all(x['passed'] for x in comparisons), 'worlds': comparisons, 'assumptions': ASSUMPTIONS}


def promotion(rows, calibrated, checks):
    expected = [(w,s,'observed') for w in range(1,5) for s in SEEDS]
    expected += [(w,100,mode) for w in range(1,5) for mode in ['crossing','ixp']]
    expected += [(2,100,'dump'), (4,100,'throttle')]
    index = {(r['world'],r['seed'],r['scenario'],r['variant']):r for r in rows}
    reasons = []
    if not calibrated['passed']:
        reasons.append('R7 baseline calibration failed; simulation deltas are not a live utility forecast.')
    if not all(checks.get(k) for k in REQUIRED_CHECKS):
        reasons.append('Required native/compiled-WASM checks missing or failed.')
    aggregates = {s:0.0 for s in SEEDS}
    pairs = []
    for w,s,mode in expected:
        a, b = index.get((w,s,mode,'baseline')), index.get((w,s,mode,'candidate'))
        if not a or not b or not a['valid'] or not b['valid']:
            reasons.append(f'Missing/invalid paired run W{w} seed{s} {mode}.')
            continue
        if not a.get('conditions_sha256') or a.get('conditions_sha256') != b.get('conditions_sha256'):
            reasons.append(f'Mismatched experimental conditions W{w} seed{s} {mode}.')
            continue
        aa, bb = a['statement'], b['statement']
        delta = bb['utility'] - aa['utility']
        ca, cb = calls_fraction(aa), calls_fraction(bb)
        cq = cb-ca if ca is not None and cb is not None else None
        zq = bb['q']['Zoom']-aa['q']['Zoom']
        if delta < -5-1e-8 or cq is None or cq < -.01-1e-8 or zq < -.01-1e-8:
            reasons.append(f'Per-world regression W{w} seed{s} {mode}.')
        if mode == 'observed':
            aggregates[s] += delta
        pairs.append(dict(world=w,seed=s,scenario=mode,conditions_sha256=a['conditions_sha256'],
            utility_delta=delta,calls_fraction_delta=cq,zoom_q_delta=zq))
    if min(aggregates.values()) < -1e-8 or statistics.median(aggregates.values()) < 10:
        reasons.append('Aggregate gain gate failed: require median >= $10 and every seed >= $0.')
    return {'promote':not reasons,'reasons':reasons,'aggregate_deltas':aggregates,'pairs':pairs}


def package(rows):
    state = json.loads((OUT / 'state.json').read_text())
    cal = calibration(rows, state)
    checks = json.loads((OUT / 'checks.json').read_text())
    run_checked(['python3','-m','unittest','discover','-s','tools/a4','-p','test_round8.py','-v'],
        OUT / 'checks/release-gates.log')
    checks['release_gates'] = True
    checks['gate_test_sha256'] = sha(ROOT / 'tools/a4/test_round8.py')
    dump(OUT / 'checks.json', checks)
    # Do not reuse successful tests/runs after replacing a binary on disk.
    expected_hashes = {v:sha(OUT / f) for v,f in [('baseline','rollback-v7.wasm'),('candidate','candidate.wasm')]}
    if checks.get('program_sha256') != expected_hashes:
        raise ValueError('compiled-WASM check hashes do not match current binaries; rerun --build')
    for row in rows:
        if row.get('program_sha256') != expected_hashes[row['variant']] or row.get('simulator_sha256') != sha(ex.SIM) or row.get('auditor_sha256') != sha(ROOT / 'target/debug/a4_audit'):
            raise ValueError('simulation binary/auditor hashes changed; rerun --validate')
        if any(sha(path) != digest for path,digest in row['dependencies'].items()):
            raise ValueError('an opponent/settlement fixture changed; rerun --validate')
        row['conditions_sha256'] = conditions_digest(row)
    decision = promotion(rows, cal, checks)
    dump(OUT / 'calibration.json', cal)
    dump(OUT / 'validation-summary.json', {'runs':len(rows),'valid_runs':sum(r['valid'] for r in rows),
        'checks':checks,'promotion':decision})
    selected = OUT / ('candidate.wasm' if decision['promote'] else 'rollback-v7.wasm')
    shutil.copyfile(selected, OUT / 'switch.wasm')
    release = {'round':8,'selected':'R8 Calls-priority candidate' if decision['promote'] else 'R7 v7 retained',
        'sha256':sha(OUT / 'switch.wasm'),'bytes':(OUT / 'switch.wasm').stat().st_size,
        'candidate':{'sha256':sha(OUT / 'candidate.wasm'),'bytes':(OUT / 'candidate.wasm').stat().st_size,'features':FEATURES.split(','),'build':'a4-r8-calls-v1'},
        'rollback_sha256':sha(OUT / 'rollback-v7.wasm'),'calibration_passed':cal['passed'],
        'promotion':decision,'simulator_sha256':sha(ex.SIM),'as_of':state['as_of'],
        'cutoff':state['next_round'],'website_dry_run':'manual; not performed by this tool',
        'assumptions':ASSUMPTIONS}
    release['source_sha256'] = {str(p.relative_to(ROOT)):sha(p) for p in
        [ROOT / 'examples/a4_reliable/Cargo.toml', ROOT / 'examples/a4_reliable/Cargo.lock',
         *sorted((ROOT / 'examples/a4_reliable/src').glob('*.rs'))]}
    release['auditor_sha256'] = sha(ROOT / 'target/debug/a4_audit')
    release['tool_sha256'] = {str(p.relative_to(ROOT)):sha(p) for p in
        [ROOT/'tools/a4/round8.py',ROOT/'tools/a4/test_round8.py',ROOT/'tools/a4/experiment.py',ROOT/'src/bin/a4_audit.rs']}
    dump(OUT / 'release.json', release)
    inputs = json.loads((OUT / 'inputs.json').read_text())
    inputs['state_sha256'] = sha(OUT / 'state.json')
    inputs['rules_sha256'] = sha(OUT / 'rules.json')
    for w in range(1,5):
        for kind in ['border','readings']:
            path = OUT / 'evidence' / f'{kind}-w{w}-r7.csv'
            inputs['exports'][str(w)][kind] = {'path':str(path.relative_to(ROOT)),
                'sha256':sha(path),'bytes':path.stat().st_size}
    dump(OUT / 'inputs.json', inputs)
    write_report(state, release, cal, rows)
    print(json.dumps({'selected':release['selected'],'sha256':release['sha256'],
        'runs':len(rows),'valid_runs':sum(r['valid'] for r in rows),'calibration_passed':cal['passed'],
        'reasons':decision['reasons']},indent=2))


def write_report(state, release, cal, rows):
    statements = {(r['round'],r['world']):r for r in state['statements']}
    table = []
    for w in range(1,5):
        a,b = statements[6,w]['statement'],statements[7,w]['statement']
        table.append(f'| {w} | {statements[7,w]["score"]:.2f} | ${b["utility"]:.2f} | '
            f'${b["utility"]-a["utility"]:+.2f} | ${a["tier1_fee"]-b["tier1_fee"]:.2f} | '
            f'{calls_fraction(b):.1%} | {b["q"]["Zoom"]:.1%} |')
    calibration_table = []
    for r in cal['worlds']:
        a,m = r['actual'],r['modeled']
        calibration_table.append(f'| {r["world"]} | {a["tier1_mb"]:.2f} / {m["tier1_mb"]:.2f} | '
            f'{a["calls_fraction"]:.1%} / {m["calls_fraction"]:.1%} | '
            f'{a["zoom_q"]:.1%} / {m["zoom_q"]:.1%} | {r["passed"]} |')
    offers = [a for a in state['agreement_files'] if a['status']=='open']
    dump(OUT / 'agreement-review.json', {'as_of':state['as_of'],'decision':'Hold unsigned paid offers pending source, WASM and incremental-route verification.',
        'offers':[{'id':a['id'],'world':a['world'],'sha256':a.get('sha256'),'terms':a.get('reads'),
            'source_filename_only':a.get('source'),'source_reviewed':False,'wasm_executed':False,
            'decision':'hold'} for a in offers],
        'keep_renewing':[1783,1144,1416],
        'note':'Zero historical payment previews on previously unconnected links do not prove low future charges.'})
    totals = {r:sum(x['score'] for x in state['statements'] if x['round']==r) for r in [6,7]}
    decision_text = ('The candidate passed the promotion gates and is selected.' if release['promotion']['promote'] else
        'Keep the accepted R7 v7. The R8 candidate is built and functionally tested, but it is NOT selected for upload.')
    report = f'''# Round 8 release and R7 review

{decision_text}

Selected file: `artifacts/a4/r8/switch.wasm` ({release['bytes']} bytes).
SHA-256: `{release['sha256']}`.

Experimental candidate: `artifacts/a4/r8/candidate.wasm` ({release['candidate']['bytes']} bytes).
SHA-256: `{release['candidate']['sha256']}`.
Build marker: `a4-r8-calls-v1`. Features: `{FEATURES}`.
Rollback: `artifacts/a4/r8/rollback-v7.wasm`.
Do not substitute the candidate simply because it is newer.

## R7 results

Total points: {totals[7]:.3f}, versus {totals[6]:.3f} in R6 (+{totals[7]-totals[6]:.3f}).
Different traffic, failures, opponents and score references prevent causal attribution from totals alone.

| World | R7 score | R7 utility | Utility vs R6 | Tier-1 fee saved | Calls timely | Zoom q |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(table)}

- W2 jknetwork #1783 carried 7.44 outgoing and 7.52 incoming Calls Mb, all on time, for no settlement payment. Preserve renewal.
- W2 GPT 1 lost 41.04 of our 128.32 outgoing Mb inside its AS (32%). A blanket blacklist could replace free partial delivery with paid Tier-1 or drops. No blacklist is shipped.
- W3 Stray Otters earned $246.40 on 308 on-time bilateral Mb. Keep useful service while reviewing alternatives; it is not proven redundant.
- W4 Tier-1 delivered 6.72 of 8.88 outgoing Calls Mb on time. Slow-port capacity alone does not justify demoting Calls.
- R7 logs identify `a4-r6-filter-v1`, consistent with the saved R7 artifact, not the unselected R7 Calls candidate. Logs do not independently prove a SHA-256.
- No border report recorded unannounced traffic. The filter is defensive; its economic contribution was not established in R7.

## Replay evidence and hardware

All four R7 exports are nonempty and were decoded with the actual Rust schema.
All four audits report zero false declarations, persistent revisits and customer TTL drops.
Own nonzero-ID drop events contain Policy and, during crossings, LinkDrop; no QueueFull is recorded.
Synthetic ID-0 packets are excluded from loop tracking.

W1 crossing failure: 2500–5200 ms (2700 ms); down detection about 151 ms, restoration about 62 ms.
W4 crossing failure: 3900–5250 ms (1350 ms); down detection about 151 ms, restoration about 62 ms.
Those are local detection times, not proof all flows recovered at that moment.
The shorter W4 outage is consistent with its installed crew. W2/W3 had no own-link failure in their filtered R7 replays.
W4 Tier-1 ingress-to-wire delay reached 9.27 ms. This supports a queueing experiment, not a guaranteed utility gain.

Installed inventory: W1 none; W2 second cable #42; W3 second cable #67;
W4 second cable #46 and repair crew #212. Second cables appear as 20 Mbps scaled crossings, versus W1's 10 Mbps.
The same hardware and outage timing are used on both sides of every code comparison.
No additional auction lots are open. Existing hardware needs no new WASM instruction.

## Candidate implementation and validation

Calls use the urgent queue on 4 and 40 Mbps Tier-1 links. The existing filter, selective economic bulk admission,
usual policy, metadata initialization, queue structure, failover timers and eight-stage pipeline remain in place.
BOOT logs identify the R8 build and feature flags. No public SDK/settlement ABI changes were made.

Native tests: 13 default + 13 candidate. Compiled-WASM tests: 7 exact baseline + 7 exact candidate.
Release-gate tests: 10. Customer test packets now include protocol 0, matching the website replays.
Simulation runs: {len(rows)}, valid: {sum(r['valid'] for r in rows)}. Each run checks controller/policy health,
route convergence, false declarations, persistent revisits and customer TTL drops.
The 22 pairs comprise four worlds × three observed-pattern seeds, four additional crossing pairs,
four IXP-outage pairs, and targeted dumping/throttling pairs.

Overall real-R7 calibration: **{'passed' if cal['passed'] else 'failed'}**. Required thresholds:
Tier-1 Mb within 10%, home Calls delivery and Zoom q within 3 percentage points.
These are assumption-based tests. A failed calibration disqualifies their economic predictions;
even a passing calibration does not reveal private opponent programs or the next round's traffic.

| World | Actual / modeled Tier-1 Mb | Actual / modeled Calls timely | Actual / modeled Zoom q | Calibrated |
|---|---:|---:|---:|---|
{chr(10).join(calibration_table)}

Promotion requires complete paired tests, matching binary hashes, all checks passing, calibrated models,
median four-world utility gain >= $10, no negative aggregate seed, no world below -$5,
and no Calls/Zoom regression greater than one percentage point, including stress cases.

Decision reasons:
{chr(10).join('- '+x for x in release['promotion']['reasons']) or '- All gates passed.'}

Assumptions and limits:
{chr(10).join('- '+x for x in ASSUMPTIONS)}

Full results, commands, hashes, inputs and replay audits are retained locally. The website's required practice dry run
has NOT been performed by this tool; an agent may not upload through the website.

## Agreement decisions and manual checklist

Keep existing useful free peers and paid transit renewing, especially W2 #1783, W1 #1144 and W3 #1416.
Do not make the release depend on replies from missing sector peers.

- W4 GPT 2 #1917: published $0.75/on-time Mb, $600/round cap, two rounds. Review first because W4 has the largest Calls deficit and Tier-1 bill.
- W3 GPT 2 #1915: published $0.60/on-time Mb, $600/round cap, two rounds. At identical service and 308 on-time Mb, this would cost $184.80 versus Stray Otters' $246.40, a conditional $61.60 saving. Equivalent service and route selection are not established.
- HOLD both pending actual source and WASM review, correct parties/payment direction, late/lost/returned-byte tests, cap tests,
  incremental advertised reach and a route-overlap/failure comparison. Descriptions and zero historical previews are insufficient.
- Needed files: `r8_w3_sell_stray_lanterns.rs`, `r8_w4_sell_stray_lanterns.rs`, their agreement WASMs, and the modern SDK pack if needed to execute them. They are not exposed by the read API or present among the supplied files.

Round 8 cutoff: **Monday December 7, 2026, 22:00 America/Chicago** (2026-12-08 04:00 UTC).

1. Recheck the current website's rules, cutoff, signed renewals and installed hardware. Snapshot used here: {state['as_of']}.
2. Keep the accepted v7 if this release says retained. If uploading the selected file, use `artifacts/a4/r8/switch.wasm`, verify its hash, and allow time for the mandatory website dry run.
3. Confirm the website marks the intended program accepted/selected before cutoff. A local build does not establish server acceptance.
4. Review/sign any newly justified agreements manually. Do not cancel useful existing transit before replacement service is verified.
5. Export all four R8 statements, border/readings CSVs, logs and nonempty replays for the final round/report.

All uploads, signatures, renewal changes, messages, trades and installations are manual.

## Reproduce

Build `a4_audit` with `cargo build --offline --locked --bin a4_audit`.
With the private read-API snapshots named `a4-r8-state`, `a4-r8-rules`, `a4-r8-rd`,
`a4-r8-border-wW-r7` and `a4-r8-readings-wW-r7` in the evidence directory, run:

```sh
python3 tools/a4/round8.py --prepare --build --validate --package --jobs 3
```

The tool never contacts or acts on the website. Private exports and generated binaries/run traces are ignored by Git.
'''
    (OUT / 'report.md').write_text(report)
    summary = f'''# R8 submission decision

{decision_text}

- Selected upload: `artifacts/a4/r8/switch.wasm`.
- SHA-256: `{release['sha256']}`.
- Candidate, not automatically selected: `artifacts/a4/r8/candidate.wasm`.
- Deadline: Monday December 7 at 22:00 Central.
- Full evidence, test/calibration results and manual agreement checklist: [R8 report](../artifacts/a4/r8/report.md).

The R8 candidate enables Calls priority on slow Tier-1 links and identifies itself as `a4-r8-calls-v1`.
Functional checks alone do not establish better live utility. All four R7 replays are now available and audited;
baseline calibration {'passes' if cal['passed'] else 'fails'} the declared gates. Read the full calibration and
promotion decision before interpreting simulated utility changes.

Keep W2 jknetwork #1783 and existing useful transit renewing. Hold GPT 2 #1915/#1917 pending downloaded
source/WASM and incremental-route/payment review. Hardware is installed; no additional installation is needed.
All website actions must be performed manually.
'''
    (ROOT / 'summaries/round8-submission.md').write_text(summary)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare', action='store_true')
    p.add_argument('--build', action='store_true')
    p.add_argument('--validate', action='store_true')
    p.add_argument('--calibrate-only', action='store_true')
    p.add_argument('--package', action='store_true')
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--downloads', type=Path, default=Path('/mnt/c/Users/karth/Downloads'))
    p.add_argument('--evidence', type=Path, default=Path('/tmp'))
    args = p.parse_args()
    if args.prepare:
        prepare(args.downloads, args.evidence)
    if args.build:
        build()
    if args.validate or args.calibrate_only:
        jobs = [(w,s,'observed',v) for w in range(1,5) for s in SEEDS for v in ['baseline','candidate']]
        jobs += [(w,100,mode,v) for w in range(1,5) for mode in ['crossing','ixp'] for v in ['baseline','candidate']]
        jobs += [(w,100,mode,v) for w,mode in [(2,'dump'),(4,'throttle')] for v in ['baseline','candidate']]
        if args.calibrate_only:
            jobs = [(w,100,'observed','baseline') for w in range(1,5)]
        rows = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for row in pool.map(simulation, jobs):
                rows.append(row)
                print(f'{len(rows)}/{len(jobs)} W{row["world"]} {row["scenario"]} {row["variant"]} valid={row["valid"]} U={row["statement"].get("utility",0):.2f}',flush=True)
        dump(OUT / ('calibration-runs.json' if args.calibrate_only else 'results.json'), rows)
        dump(OUT / 'calibration.json', calibration(rows,json.loads((OUT / 'state.json').read_text())))
    if args.package:
        package(json.loads((OUT / 'results.json').read_text()))


if __name__ == '__main__':
    main()
