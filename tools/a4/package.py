#!/usr/bin/env python3
"""Package a validated switch; refuses incomplete matrices and unsafe replay audits."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import shutil
import statistics

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--variant",default="reliable",choices=["reliable","nearest","split","fifo"])
    p.add_argument("--validation",type=Path,default=ROOT/"artifacts/a4/validation")
    p.add_argument("--audits",type=Path,nargs="+",required=True)
    p.add_argument("--essential",action="store_true",help="Package after the focused safety suite; leave the exhaustive optimization matrix optional")
    a = p.parse_args()
    artifact = ROOT/"artifacts/a4"/(a.variant+".wasm")
    checksum = sha(artifact)
    rows = json.loads((a.validation/"results.json").read_text())
    key = lambda r:(r['world'],r['scenario'],r['seed'],r['load'],r['variant'])
    by_key = {key(r):r for r in rows}
    scenarios = ['sector','crossing','pass','backup','border','ixp','access'] if a.essential else ['tier1','sector','neighbours','crossing','pass','backup','border','ixp']
    expected = set(itertools.product(['practice','full'],scenarios,
                   [100] if a.essential else range(10),[1] if a.essential else [0.75,1,1.5,2],['starter',a.variant]))
    missing = expected-by_key.keys()
    if missing:
        raise SystemExit(f"Refusing package: {len(missing)} required paired cases missing")
    if any(not by_key[k]['valid'] for k in expected):
        raise SystemExit("Refusing package: invalid required simulation")
    selected = [by_key[k] for k in expected if k[-1] == a.variant]
    if any(r['program_sha256'] != checksum for r in selected):
        raise SystemExit("Refusing package: validation used different program bytes")
    nominal = [r for r in selected if r['load']==1 and r['scenario'] in {'tier1','sector','neighbours'}]
    deltas = [r['statement']['utility']-by_key[key(r)[:-1]+('starter',)]['statement']['utility'] for r in nominal]
    if not a.essential and statistics.mean(deltas) <= 0:
        raise SystemExit("Refusing package: average nominal utility did not improve")
    audits = []
    for path in a.audits:
        value = json.loads(path.read_text())
        if any(value.get(k,1) != 0 for k in ['false_link_declarations','packets_with_persistent_revisits','ttl_drops_at_own_switches']):
            raise SystemExit(f"Refusing package: unsafe replay audit {path}")
        if any(x['since_link_event_ms'] is not None and x['since_link_event_ms']>500 for x in value['link_declarations']):
            raise SystemExit(f"Refusing package: detection/restoration exceeds 500 ms in {path}")
        result_path = path.parent/'result.json'
        case = json.loads(result_path.read_text())
        if case['program_sha256'] != checksum or not case['valid']:
            raise SystemExit(f"Refusing package: audit program mismatch {path}")
        audits.append({'path':str(path.resolve().relative_to(ROOT)), 'sha256':sha(path),
                       'world':case['world'],'scenario':case['scenario']})
    required_audits = ['sector','crossing','border','ixp','backup','pass']+(['access'] if a.essential else [])
    if not {(w,s) for w in ['practice','full'] for s in required_audits}.issubset({(r['world'],r['scenario']) for r in audits}):
        raise SystemExit("Refusing package: need sector/crossing/border/IXP/backup/pass audits in both world sizes")
    limits = json.loads((ROOT/'rules.json').read_text())['switch_program']
    if artifact.stat().st_size > limits['max_wasm_bytes']:
        raise SystemExit("Refusing package: wasm too large")
    target = ROOT/'artifacts/a4/switch.wasm'
    shutil.copyfile(artifact,target)
    shutil.copyfile(ROOT/'artifacts/a4/starter.wasm',ROOT/'artifacts/a4/rollback-starter.wasm')
    manifest = {'variant':a.variant,'sha256':checksum,'bytes':target.stat().st_size,
                'validation_profile':'essential safety suite' if a.essential else 'exhaustive matrix',
                'exhaustive_matrix':'optional; not completed for this build' if a.essential else 'complete',
                'validation_cases':len(expected),'validation_summary':str(a.validation.resolve().relative_to(ROOT)/'summary.csv'),
                'mean_nominal_utility_gain':statistics.mean(deltas),'audits':audits,
                'rules_sha256':sha(ROOT/'rules.json'),'website_submission':'pending manual upload and website dry run',
                'limitations':['Practice comparisons are not official normalized scores.',
                               'Default Tier-1 failover can reduce utility for low-value bulk traffic.',
                               'Hardware bids require the separate handout and manual action.']}
    (target.parent/'submission.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))


if __name__ == '__main__':
    main()
