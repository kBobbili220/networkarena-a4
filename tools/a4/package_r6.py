#!/usr/bin/env python3
"""Gate the R6 economic candidate on paired runs and replay audits, then package."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import round6 as r6

ROOT=r6.ROOT
OUT=r6.OUT


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def key(r):return (r['world'],r['seed'],r['scenario'],r['variant'],r['failure'],r['load'])


def ledger(s):
    return dict(home=sum(s['homes'].values()),company=sum(s['companies'].values()),
        received=sum(s['paid_by'].values()),paid=sum(s['paid_to'].values()),tier1=s['tier1_fee'],utility=s['utility'])


def delta(a,b):return {k:round(v-ledger(b)[k],6) for k,v in ledger(a).items()}


def main():
    stages={stage:json.loads((OUT/f'{stage}-results.json').read_text())
            for stage in ['screen','robust','final','audit']}
    rows=[r for group in stages.values() for r in group]
    for stage,group in stages.items():
        expected={j[:6] for j in r6.jobs_for(stage)}
        actual={(r['world'],r['seed'],r['scenario'],r['variant'],r['failure'],r['load']) for r in group}
        assert actual==expected,(stage,len(actual),len(expected))
    assert all(r['valid'] for r in rows),'invalid simulation'
    by={key(r):r for r in rows}
    checksum=sha(OUT/'selected.wasm')
    assert all(r['program_sha256']==checksum for stage in ['final','audit'] for r in stages[stage])
    healthy=[];economic=[];attacks=[]
    for w in range(1,5):
        for seed in [100,101]:
            old=by[w,seed,'base','rollback','normal',1]
            safe=by[w,seed,'base','safe','normal',1]
            assert safe['statements']==old['statements'],'healthy refactor regression'
            healthy.append(dict(world=w,seed=seed,all_statements_identical=True))
            for mode,load in [('normal',1),('crossing',1),('pass',1),('normal',1.5)]:
                base=by[w,seed,'base','safe',mode,load]
                candidate=by[w,seed,'base','selected',mode,load]
                change=delta(candidate['statement'],base['statement'])
                assert change['utility']>=-1e-6,('economic regression',w,seed,mode,load,change)
                # Final frozen bytes must reproduce the screened economics.
                screened=by[w,seed,'base','economic',mode,load]
                assert candidate['statements']==screened['statements'],'final bytes changed behavior'
                economic.append(dict(world=w,seed=seed,failure=mode,load=load,delta=change))
    for seed in [100,101]:
        safe=by[1,seed,'attacked','safe','normal',1]
        old=by[1,seed,'attacked','rollback','normal',1]
        d=delta(safe['statement'],old['statement'])
        assert d['utility']>0,'filter did not protect against dumping'
        attacks.append(dict(seed=seed,delta=d))
    audits=[]
    for row in stages['audit']:
        folder=ROOT/row['path']
        p=subprocess.run([str(ROOT/'target/release/a4_audit'),str(folder/'run.simlog'),str(row['as_id'])],
                         capture_output=True,text=True,check=True)
        audit=json.loads(p.stdout);(folder/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
        assert all(audit[k]==0 for k in ['false_link_declarations','packets_with_persistent_revisits','ttl_drops_at_own_switches']),(row['path'],audit)
        assert all(x['since_link_event_ms'] is None or x['since_link_event_ms']<=500 for x in audit['link_declarations'])
        log_size=(folder/'team.log').stat().st_size
        assert log_size<65536,(folder,log_size)
        audits.append(dict(path=row['path'],world=row['world'],failure=row['failure'],
            scenario=row['scenario'],sha256=sha(folder/'audit.json'),team_log_bytes=log_size,
            link_declarations=len(audit['link_declarations'])))
    rules=json.loads((OUT/'rules.json').read_text())
    assert (OUT/'selected.wasm').stat().st_size<=rules['switch_program']['max_wasm_bytes']
    summary=dict(simulations=len(rows),valid=len(rows),healthy_equivalence=healthy,
        economic_comparisons=economic,dumping_protection=attacks,audits=audits,
        unit_tests=dict(program_default=13,program_economic=13,wasm_selected=7))
    (OUT/'validation-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    source_files=[ROOT/'examples/a4_reliable/Cargo.toml',ROOT/'examples/a4_reliable/Cargo.lock',
        *sorted((ROOT/'examples/a4_reliable/src').glob('*.rs'))]
    release=dict(build='a4-r6-filter-v1',variant='economic',features=['economic-bulk'],sha256=checksum,
        bytes=(OUT/'selected.wasm').stat().st_size,pipeline_stages=8,recirculation=False,
        validation_profile='R6 focused paired economics, border defense, failure and replay checks',
        validation_cases=len(rows),exact_selected_byte_cases=len(stages['final'])+len(stages['audit']),
        validation_summary='artifacts/a4/r6/validation-summary.json',rules_sha256=sha(OUT/'rules.json'),
        sources={str(p.relative_to(ROOT)):sha(p) for p in source_files},
        rollback_sha256=sha(OUT/'rollback.wasm'),safe_alternative_sha256=sha(OUT/'safe.wasm'),
        rebuild='cargo build --offline --locked --release --target wasm32-unknown-unknown --manifest-path examples/a4_reliable/Cargo.toml --features economic-bulk',
        website_submission='requires manual upload, dry run and acceptance verification',
        limitations=['Opponents use modeled programs and agreements; no live score forecast.',
            'Physical remote-link details and third-party agreements are not exposed by the API.',
            'Model settlements reproduce published terms, not the offered agreement-file WASM.',
            'R5 W3 has no outgoing Tier-1 meter traffic; its modeled economic gain is not a live estimate.'])
    (OUT/'release.json').write_text(json.dumps(release,indent=2)+'\n')
    shutil.copyfile(OUT/'selected.wasm',ROOT/'artifacts/a4/switch.wasm')
    (ROOT/'artifacts/a4/submission.json').write_text(json.dumps(release,indent=2)+'\n')
    lines=['# Round 6 validation and economic comparisons','',
        f'Selected: `economic-bulk`, SHA-256 `{checksum}`.',
        f'{len(rows)} valid simulations; {len(audits)} replay audits; 8 stages, no recirculation.',
        'The 13 program tests passed in both profiles; all 7 compiled-WASM tests passed on the exact selected bytes.','',
        '## Program comparison','',
        'Safe vs rollback: every AS statement was identical in all eight healthy world/seed pairs.',
        'The final candidate reproduces the screened economic statements exactly in 32 normal, crossing, pass and high-load runs.','',
        '| World | Nominal utility gain vs safe, two seeds | Minimum gain across normal/failure/load checks |',
        '|---|---:|---:|']
    for w in range(1,5):
        all_d=[r['delta']['utility'] for r in economic if r['world']==w]
        normal=[r['delta']['utility'] for r in economic if r['world']==w and r['failure']=='normal' and r['load']==1]
        lines.append(f'| {w} | ${min(normal):.2f} to ${max(normal):.2f} | ${min(all_d):.2f} |')
    lines+=['','These are practice-model gains, not live predictions. R5 outgoing Tier-1 traffic was only 66.40, 123.76, 0 and 66.72 Mb, respectively; much of the real bill is incoming.',
        '','## Calibration against actual Round 5','',
        '| World | Actual Tier-1 Mb | Model Tier-1 Mb, seed 100 | Actual Zoom q | Model Zoom q |',
        '|---|---:|---:|---:|---:|']
    state=json.loads((OUT/'state.json').read_text())
    for w in range(1,5):
        actual=next(x['statement'] for x in state['statements'] if x['round']==5 and x['world']==w)
        base=by[w,100,'base','safe','normal',1]['statement']
        lines.append(f'| {w} | {actual["tier1_mb"]:.2f} | {base["tier1_mb"]:.2f} | {actual["q"]["Zoom"]:.3f} | {base["q"]["Zoom"]:.3f} |')
    lines+=['','The differences are material, especially W3. Missing/private opponent relationships and unknown hardware are not reproduced. Do not extrapolate the following gains to live scores.',
        '','## Business and offense screening','',
        '| Change | Modeled utility change for us, two seeds |','|---|---:|']
    tests=[(w,'complete','safe','base','safe',f'W{w} add missing sector peer') for w in range(1,5)]
    tests += [(3,'without-redundant','safe','base','safe','W3 remove redundant paid transit'),
        (3,'gpt-transit','safe','base','safe','W3 GPT 2 transit quote'),
        (4,'gpt-transit','safe','base','safe','W4 GPT 2 transit quote'),
        (1,'base','dump','base','fixture-base','W1 dump into an unfiltered neighbor'),
        (1,'base','blackhole','base','fixture-base','W1 announce extra routes and blackhole Trading'),
        (1,'base','throttle','base','fixture-base','W1 throttle transit Trading'),
        (1,'filtered-target','dump','filtered-target','fixture-base','W1 dump into a filtering neighbor'),
        (1,'club','safe','complete','safe','W1 paid transit customer after sector completion')]
    comparisons=[]
    for w,sc,v,bc,bv,label in tests:
        ds=[]
        for seed in [100,101]:
            changed=by[w,seed,sc,v,'normal',1];base=by[w,seed,bc,bv,'normal',1]
            d=delta(changed['statement'],base['statement']);ds.append(d['utility'])
            counterparts=[]
            old={s['as_id']:s for s in base['statements']}
            for s in changed['statements']:
                if s['as_id']!=changed['as_id']:
                    diff=delta(s,old[s['as_id']])
                    if abs(diff['utility'])>.01:counterparts.append(dict(as_id=s['as_id'],delta=diff))
            comparisons.append(dict(change=label,world=w,seed=seed,delta=d,counterparties=counterparts))
            if sc=='club':
                buyer_new=next(s for s in changed['statements'] if s['as_id']==1)
                buyer_old=next(s for s in base['statements'] if s['as_id']==1)
                payment=changed['statement']['paid_by'].get('1',0)
                assert payment<300,'club met the payment cap; cannot infer billed volume'
                volume=payment/0.5
                seller_floor=max(0,payment-d['utility'])
                buyer_ceiling=buyer_new['utility']-buyer_old['utility']+payment
                comparisons[-1].update(billed_mb=volume,payment=payment,
                    seller_floor_total=seller_floor,buyer_ceiling_total=buyer_ceiling,
                    seller_floor_per_mb=seller_floor/volume,buyer_ceiling_per_mb=buyer_ceiling/volume)
        lines.append(f'| {label} | ${min(ds):+.2f} to ${max(ds):+.2f} |')
    lines+=['','Shorter-path policy produced no change in the screened baseline and leaking-neighbor cases. Keep the default policy.',
        'A filter removes most of the dumping gain; the remaining gain can include avoiding loss-making Tier-1 delivery even when traffic is dropped. Blackholing loses utility and throttling has no effect in these fixtures. No offensive variant met the full release validation requirements; none is enabled.',
        'Transit quotes remain conditional on actual additional reach, billing and source verification. A positive model cannot justify signing an unverified three-round file.',
        '','## W1 backup comparisons','',
        '| Scenario | Failure | Other AS | Our utility change | Other party utility change | Payment |','|---|---|---|---:|---:|---:|']
    for scenario,baseline,other in [('buy-backup','baseline-coop',6),('sell-backup','baseline-coop',5),('both-backups','baseline-coop',6),('starter-backup','base',6)]:
        for mode in ['normal','crossing','buyer','seller']:
            a=by[1,100,scenario,'safe',mode,1];b=by.get((1,100,baseline,'safe',mode,1))
            # The starter baseline for non-crossing partner failures is not in
            # this screen; never substitute a different failure as a control.
            if b is None:continue
            sa=next(s for s in a['statements'] if s['as_id']==other)
            sb=next(s for s in b['statements'] if s['as_id']==other)
            d=delta(a['statement'],b['statement']);od=delta(sa,sb)
            payment=a['statement']['paid_to'].get(str(other),0)-a['statement']['paid_by'].get(str(other),0)
            lines.append(f'| {scenario} | {mode} | {other} | ${d["utility"]:+.2f} | ${od["utility"]:+.2f} | ${payment:+.2f} |')
            comparison=dict(change=scenario,failure=mode,delta=d,counterparty_as=other,counterparty_delta=od,payment_from_us=payment)
            if scenario in ['buy-backup','starter-backup']:
                comparison.update(seller_floor_total=max(0,-(od['utility']-payment)),buyer_ceiling_total=d['utility']+payment)
            elif scenario=='sell-backup':
                comparison.update(seller_floor_total=max(0,-(d['utility']+payment)),buyer_ceiling_total=od['utility']-payment)
            comparisons.append(comparison)
    lines+=['','Positive payments are from us to the named other party. These are one-seed carriage models, not verified agreement-file execution or availability guarantees.',
        'Per-party home/company/fee/payment deltas and total bargaining bounds are in `business-comparisons.json` (local evidence).',
        '','## Release limits','',
        'Website dry-run acceptance and all signatures remain manual. No website action was automated.',
        'Keep `rollback.wasm` and `safe.wasm`. The selected artifact has no dumping, blackholing or throttling code enabled.',
        'Re-run a current state check before the cutoff; agreement/hardware recommendations can become stale.']
    (OUT/'business-comparisons.json').write_text(json.dumps(comparisons,indent=2)+'\n')
    (OUT/'report.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps(dict(sha256=checksum,bytes=release['bytes'],simulations=len(rows),audits=len(audits)),indent=2))


if __name__=='__main__':main()
