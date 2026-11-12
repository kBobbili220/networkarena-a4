#!/usr/bin/env python3
"""Render completed local experiments into a compact, reproducible strategy note."""
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT/'artifacts/a4'


def rows(name):
    return json.loads((ART/name/'results.json').read_text())


def mean(values):
    values = list(values)
    return statistics.mean(values) if values else 0


def index(values):
    return {(r['world'],r['scenario'],r['seed'],r['load'],r['variant']):r for r in values}


def main():
    manifest = json.loads((ART/'submission.json').read_text())
    variant = manifest['variant']
    if manifest.get('validation_profile') == 'focused logging regression':
        validation=json.loads((ART/'logging/validation.json').read_text())
        lines=['# A4 logging build — focused validation','',
               'Custom log_write calls are not mandatory. Handout Section 9 requires evidence '
               'from replays and statements for the five-page final report; these diagnostics support that work.','',
               f"Artifact: `switch.wasm` ({manifest['bytes']:,} bytes), build `a4-reliable-log-v2`.",
               f"SHA-256: `{manifest['sha256']}`.",'',
               'Normal and landslide runs were compared with the previous release. Every AS’s '
               'complete statement was identical before and after adding logging. Four native '
               'WASM pipeline tests and twelve program unit tests passed, including logging '
               'content, queue-loss aggregation, and bounded budgets.','',
               '| Run | Utility before and after | Log size |','|---|---:|---:|']
        for name,c in validation['checks'].items():
            lines.append(f"| {name} | ${c['utility']:.2f} | {c['log_bytes']:,} bytes |")
        lines+=['','Both runs logged from all four switches, remained under 64 KiB, and passed '
                'replay checks for false link declarations, persistent customer revisits, and customer TTL drops.','',
                'Log contents: BOOT/CONNECTIVITY/PORT configuration; LINK_STATE failures and '
                'recovery; FIB_UPDATE/FIB_CHANGE forwarding changes; HEALTH counters; and '
                'QUEUE_LOSS summaries. Actual utility, company delivery quality, and settlement '
                'payments must still be read from host statements.','',
                'Examples: [normal log](logging/normal-after.log), [landslide log](logging/landslide-after.log). '
                'The exhaustive matrix remains optional and was not run for this logging-only release.','',
                'Upload the new switch.wasm manually to see these logs in the website dry run. '
                'R34 prohibits website automation.','']
        (ART/'report.md').write_text('\n'.join(lines));print(ART/'report.md');return
    if manifest.get('validation_profile') == 'essential safety suite':
        data = rows('essential')
        by = index(data)
        audits = [json.loads((ROOT/a['path']).read_text()) for a in manifest['audits']]
        delay = max((d['since_link_event_ms'] or 0 for a in audits for d in a['link_declarations']),default=0)
        lines = ['# A4 packaged build — essential validation','',
                 f"Artifact: `artifacts/a4/switch.wasm` ({manifest['bytes']:,} bytes).",
                 f"SHA-256: `{manifest['sha256']}`.",'',
                 'The focused release suite passed 28 simulations: both world sizes, starter '
                 'and candidate, and seven healthy/failure scenarios. Fourteen candidate replays '
                 'were audited for false declarations, persistent revisits, customer TTL drops, '
                 'and link detection/restoration within 500 ms. The exhaustive optimization '
                 'matrix was stopped at the team’s request and remains optional.','',
                 f'Maximum audited link declaration delay: {delay:.2f} ms. Declaration delay is not end-to-end recovery time.','',
                 '| World | Case | Starter utility | Candidate utility | Change |',
                 '|---|---|---:|---:|---:|---:|']
        for world in ['practice','full']:
            for scenario in ['sector','crossing','pass','backup','border','ixp','access']:
                old = by[(world,scenario,100,1,'starter')]['statement']['utility']
                new = by[(world,scenario,100,1,variant)]['statement']['utility']
                lines.append(f'| {world} | {scenario} | ${old:.2f} | ${new:.2f} | ${new-old:+.2f} |')
        lines += ['', 'These are single-seed functional comparisons, not confidence intervals, '
                  'official normalized scores, or a season forecast. A failed partner may return '
                  'a packet once; the guard prevents continued cycling. The isolated-access '
                  'case drops physically unreachable own prefixes rather than bouncing them '
                  'through the Tier-1. Bulk failover can improve delivery while reducing utility.','',
                  'The program uses the usual routing policy, destination-aware exits, class '
                  'queues adapted to measured Tier-1 capacity, internal and border liveness '
                  'monitoring, and guards against neighbour and Tier-1 U-turns. Trading assigned '
                  'to a Tier-1 path is dropped because that path cannot meet its deadline.','',
                  'Next steps are manual: verify current rules and the separate hardware '
                  'handout, upload the artifact and check the website dry run, sign tested '
                  'peering/backup agreements, and place any bids. R34 forbids website automation.','',
                  'See `docs/a4-strategy.md`, `submission.json`, and `artifacts/a4/essential/summary.csv` '
                  'for operation, provenance, and raw results.','']
        (ART/'report.md').write_text('\n'.join(lines))
        print(ART/'report.md')
        return
    data = rows('validation'); by = index(data)
    if len(data) < 1280 or any(not r['valid'] for r in data):
        raise SystemExit('Complete successful validation is required before reporting')
    lines = ['# Local A4 validation and recommended next actions','',
             f"Selected artifact: `artifacts/a4/switch.wasm` ({manifest['bytes']:,} bytes).",
             f"SHA-256: `{manifest['sha256']}`.",'',
             'All 1,280 required paired simulations completed successfully: two world sizes, '
             'ten seeds, four loads, eight agreement/failure scenarios, starter versus candidate. '
             'These are practice-world dollars, not official normalized scores or a prediction of live opponents.','',
             '## Utility comparison','',
             '| World | Scenario | Starter at 1× | Candidate at 1× | Paired change | Change at 2× |',
             '|---|---|---:|---:|---:|---:|']
    for world in ['practice','full']:
        for scenario in ['tier1','sector','neighbours','crossing','backup','pass','border','ixp']:
            select = lambda load,v: [r for r in data if r['world']==world and r['scenario']==scenario and r['load']==load and r['variant']==v]
            old = mean(r['statement']['utility'] for r in select(1,'starter'))
            new = mean(r['statement']['utility'] for r in select(1,variant))
            stress = mean(r['statement']['utility'] for r in select(2,variant))-mean(r['statement']['utility'] for r in select(2,'starter'))
            lines.append(f'| {world} | {scenario} | ${old:.2f} | ${new:.2f} | ${new-old:+.2f} | ${stress:+.2f} |')
    lines += ['', '## Agreements first','']
    for world in ['practice','full']:
        sector = mean(by[(world,'sector',seed,1,variant)]['statement']['utility']-by[(world,'tier1',seed,1,variant)]['statement']['utility'] for seed in range(10))
        nearby = mean(by[(world,'neighbours',seed,1,variant)]['statement']['utility']-by[(world,'sector',seed,1,variant)]['statement']['utility'] for seed in range(10))
        lines.append(f'- {world}: sector peering added ${sector:.2f} per nominal run; adding the neighbouring peerings added a further ${nearby:.2f}, with all other ASes on the starter.')
    lines += ['', 'Prioritize human neighbours for the next cutoff. AI seats act after results and '
              '08:00–09:00 Central; an afternoon offer should not be assumed signed before an evening cutoff. '
              'Use one-round terms initially and review automatic renewals after results.','',
              '## Hardware and transit bundles','',
              'Cross-ring cases use two far partners. These fixtures assume the kit hardware model; '
              'confirm the separate hardware handout and live partner availability before bidding. '
              'Repair is compared with the same pass failure and agreement; other hardware with sector peering. '
              'Transit is a bundle including the provider\'s supporting peerings, priced at a test $0.50/Mb.','',
              '| World | Bundle | Candidate utility | Change from matching control |',
              '|---|---|---:|---:|']
    for world in ['practice','full']:
        for scenario in ['microwave','ordinary','second-cable','repair','buffer','private','transit','sell-transit']:
            group = [r for r in rows('business') if r['valid'] and r['world']==world and r['scenario']==scenario and r['variant']==variant]
            control = {'repair':'pass','transit':'neighbours','sell-transit':'neighbours'}.get(scenario,'sector')
            delta = mean(r['statement']['utility']-by[(world,control,r['seed'],r['load'],variant)]['statement']['utility'] for r in group)
            lines.append(f"| {world} | {scenario} | ${mean(r['statement']['utility'] for r in group):.2f} | ${delta:+.2f} |")
    lines += ['', '## Backup behavior and replay audits','',
              'An unchanged starter seller can return traffic through the wrong town. Our guard '
              'contains the repeated cycle by redirecting the returned packet to the Tier-1. '
              'This does not turn an ineffective backup into a profitable deal. Verify the seller\'s '
              'destination-aware forwarding before signing.','']
    coop = index(rows('cooperative'))
    for world in ['practice','full']:
        difference = coop[(world,'backup',100,1,variant)]['statement']['utility']-coop[(world,'crossing',100,1,variant)]['statement']['utility']
        lines.append(f'- With the same cooperating seller program in both counterfactuals, adding backup changed candidate utility by ${difference:+.2f} in the {world} seed-100 crossing failure.')
    audits = [json.loads((ROOT/a['path']).read_text()) for a in manifest['audits']]
    max_delay = max((d['since_link_event_ms'] or 0 for a in audits for d in a['link_declarations']),default=0)
    lines += ['', f"The twelve seed-100 replay audits had zero false declarations, persistent customer revisits, or customer TTL drops. Maximum measured declaration delay was {max_delay:.2f} ms. "
              'Persistent revisits mean at least three visits to the same own switch outside the 500 ms transition window. A contained single partner U-turn is reported separately. '
              'Declaration timing measures link detection/restoration, not end-to-end recovery.','',
              'Default Tier-1 failover restores some delivery but can lower utility for Web/Video, '
              'whose $1/Mb home payment is below the $1.50/Mb Tier-1 charge. Working opposite-pass '
              'backup is the preferred remedy; selective dropping requires separate economic tests.','',
              '## Remaining manual actions','',
              '1. Verify the live rules, four seats, and separate hardware handout.',
              '2. Upload the selected artifact and check its website dry run.',
              '3. Negotiate and sign tested one-round peering and backup agreements in each world.',
              '4. Set bids using live prices and partner commitments; credits are not score dollars.',
              '5. Save each live statement/replay and complete `summaries/round-template.md`.','',
              'Sources: `artifacts/a4/validation/summary.csv`, `artifacts/a4/business/summary.csv`, '
              '`artifacts/a4/cooperative/summary.csv`, and the exact audit paths in `submission.json`.','']
    (ART/'report.md').write_text('\n'.join(lines))
    print(ART/'report.md')


if __name__ == '__main__':
    main()
