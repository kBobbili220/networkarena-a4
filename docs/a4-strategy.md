# A4 operating strategy

For R8, read [`../summaries/round8-submission.md`](../summaries/round8-submission.md)
first: the live rules supersede the original schedule and expired legacy offers.
Round 1 was practice; R2–R9 count, for 32 normalized world-round scores. Optimize measured
utility and preserve service during failures; record evidence for the five-page
report (25% of the grade). Practice utility is not an official leaderboard score:
the actual round's floor, par, neighbours, and traffic are unavailable locally.

## Submission and manual game setup

1. Check the current website rules and Ed announcements manually. The repository's
   `rules.json` is marked provisional. Obtain the separate hardware handout;
   hardware experiments here are conditional models based on the kit API.
2. Record each world's AS seat, sector, pass, opposite-pass neighbours, credit
   balance, installed hardware, agreements, and renewal cutoff in the team notes.
3. Upload `artifacts/a4/switch.wasm` manually and check its website dry run.
   Preserve `artifacts/a4/submission.json`, which identifies the exact bytes.
   A successful local run does not establish website acceptance.
4. Seek one-round peering with all three sector-mates, then neighbours on both
   sides. Initial peering terms: template peering, no payments, maximum $0.
   Each world is a separate signature. Decline unwanted auto-renewals in time.
5. Arrange a separately tested backup with an opposite-pass sector-mate.
   A same-pass second cable or pass-mate is not independent landslide protection.
6. Before each cutoff, verify the accepted program, signed terms, effective
   rounds, renewals, hardware installation, and any rule changes manually.

RD-09 permits the read-only API described in `Website-read-API.md`, using the
`NA4_KEY` environment variable. Never use the team's login token or script
website pages/forms. A person makes every bid, signature, upload and message.
Do not share our switch program with other teams. Partners implement and test their own
forwarding; cooperative local fixtures use our program only inside our simulator.

## Program behavior

`examples/a4_reliable` is separate from the untouched starter. It reads topology,
routes, buffers, and installed hardware from the SDK. The usual Gao–Rexford
ranking/export policy remains unchanged: peering chains do not provide arbitrary
far-side transit. Policy calls are stateless and cannot use live switch state.

- Calls and Trading share a strict-priority queue; Web/Video use the bulk queue.
  Bulk admission is capped to leave shared-buffer headroom for urgent traffic.
  Trading assigned to the Tier-1 default is dropped before enqueueing: two
  32 ms Tier-1 links cannot meet its 30 ms target, so carrying it costs money
  and capacity without improving its company delivery quality. Trading retains
  priority on local and agreement routes. This assumes the verified rules keep
  those latency values; reassess if a rule change makes Tier-1 Trading viable.
  The retained v7 demotes Calls on Tier-1 ports below 5 Mb/s. R6/R7 live
  readings show that some of these Calls do arrive on time: port capacity
  alone does not establish the full path's latency. The opt-in
  `tier1-calls-priority` feature removes this demotion at every capacity;
  the R8 candidate has that feature plus `economic-bulk,r8-release`.
  Use the R8 release decision to determine which exact binary to submit.
- Exits minimize internal hops plus destination MED, preferring lower MED on a
  distance tie so a backup seller delivers through the buyer's nearer town.
  A `nearest` ablation ignores
  MED; `fifo` disables priority; `split` puts Trading before Calls. Use experiments
  to choose between these, not assumptions about their superiority.
- Internal switches exchange validated full link-state snapshots every 50 ms.
  Three missed intervals declare a link down; two received hellos restore it.
  Table updates remove unreachable own routes so backup prefixes or the Tier-1
  default can take over. Remote link state is propagated within connected halves.
- Agreement borders receive small probes every 100 ms. The probe bounces once
  through a live internal neighbour, is trace-marked on its originating switch,
  and expires by TTL at the direct border neighbour. SDK trace replies establish
  link liveness without any special neighbour program or downstream probing.
  A 300 ms timeout withdraws the failed exit; two replies restore it. Probes use
  only destinations already offered on that border. Tier-1 links are never probed.
- Protocols 89 and 90 are internal control traffic. Customer packets continue in
  the data plane; synthetic probes have no customer identity or settlement value.
  No link-event notification or hard-coded failure time drives routing.
- A forwarding guard prevents immediate border U-turns. If a broken backup or
  other neighbour returns traffic whose selected exit is that same border, it
  uses the Tier-1 fallback (or drops if none is reachable). More-specific local
  delivery remains preferred. This contains a partner's broken failover without
  requiring the partner to run our code.
- The R6 border filter uses the routing policy's export permissions to reject
  unannounced transit, including traffic arriving on physical ports without an
  agreement. Own destinations and valid customer/backup traffic remain usable.
  The compact probe pipeline leaves the combined program at eight stages.
- The optional `economic-bulk` feature drops our own outgoing Web/Video over
  the Tier-1 to destinations outside our sector, where the verified $1/Mb
  home payment is below the $1.50/Mb fee. It does not drop incoming traffic or
  local-sector company deliveries. Enable only the feature set in the tested
  release manifest; practice gains are not live forecasts.

The program can change exits to the neighbour selected before the round, or use
its Tier-1 default. It cannot dynamically ask the policy for an unselected peer's
route. Border probing needs a working internal bounce path; an entirely isolated
switch cannot infer border failure this way. Probe timeout measures link liveness,
not the neighbour's end-to-end quality or fulfilment of a paid contract.

## Diagnostic logs

The handout does not mandate `log_write`. Its Section 9 requires a five-page
report grounded in replays and statements; logs help explain those observations.
The R6 build identifies itself as `a4-r6-filter-v1` in each switch's BOOT
line. A4 accepts writes from every switch; the SDK's single elected logger
comments describe A3, so this program does not elect a logging switch.

Logs include startup connectivity and capacities, locally detected and remotely
reported link-state changes, forwarding-table updates with up to six changed
prefixes per event, and one-second health/queue-loss summaries. Route counts are
not traffic measurements. `new_exact_port=None` means that exact prefix was
removed; a covering route or an unreachable-prefix guard then determines its fate.
Queue losses count admission refusals, not all late traffic or data-plane guard
drops. Financial utility, company q, and end-to-end delivery come from statements.
The practice dry run's offered routes need not reflect live-world agreements.

Routine, route-detail, and critical-event messages have separate budgets totaling
48 KiB per AS, conservatively charging 96 extra bytes per line for host framing.
There are no per-packet writes. A LOG_LIMIT line identifies a suppressed category;
routine suppression does not consume the separate critical-event budget.

Local commands matching the normal and landslide dry runs:

```sh
./target/release/competitive_net_sim run-a4 worlds/practice/practice.toml --as 1 --program artifacts/a4/switch.wasm --team-log /tmp/a4-normal.log
./target/release/competitive_net_sim run-a4 worlds/practice/practice.toml --as 1 --program artifacts/a4/switch.wasm --failures worlds/practice/failures/landslide.toml --team-log /tmp/a4-landslide.log
```

For logging-only releases, compare normal and landslide statements against the
previous build, check the log budgets and event content, and retain the pipeline
regressions. No exhaustive matrix is needed for this diagnostic-only change.

## Agreements and hardware decisions

Evaluate the full counterfactual `utility with agreement - utility without` on
paired traffic and failure seeds. Include home revenue, company shares, both
settlement directions, Tier-1 fees, and congestion on existing customers.

For a linear transit purchase, measure the gross utility gain at price zero and
the template's total billed Mb. Their ratio is the break-even price per Mb when
routing is held fixed. Require a margin below this price and test adverse loads;
being cheaper than the Tier-1's $1.50/Mb is not sufficient. A transit seller must
similarly cover incremental upstream charges and damage to existing customers.
Experiment prices (e.g. $0.50/Mb) are test inputs, not approved live offers.

Backups must carry traffic to the buyer's destination-near town. A seller that
simply returns it through the nearest IXP can loop with the buyer. Compare both
starter-seller and explicitly cooperating-seller fixtures before a live purchase.
The backup template's delivery refund does not apply when no traffic is returned;
never infer an availability guarantee from that refund. Check downloaded programs
on zero, normal, overloaded, and outage readings and check signed maximums. Keep
templates until a measured issue justifies custom settlement code from Round 2.

Calls pay homes $35/Mb and have a $1,600 sector contract. Trading has no home
payment but an $800 contract and a 30 ms deadline. Web/Video pay $1/Mb; carrying
them through the Tier-1 during an outage may improve delivery but reduce utility.
Company shares depend on squared relative delivery quality, so do not optimize
home throughput alone. This implementation retains delivery-oriented failover;
measure that tradeoff before adopting selective dropping.

Evaluate cross-ring links together with actual far-IXP partner agreements.
Cross-ring fixtures default to two far partners, one in each sector at the far
IXP; `--far-peers 8` tests the more optimistic all-partner case.
Microwave's latency can help Trading; ordinary links supply more bandwidth.
Compare measured remaining-season gains against second cable, repair crew,
private interconnect, and buffer options. Memory upgrades need evidence of a
memory limit. Credits are a separate per-world hardware budget; do not invent a
dollar-to-credit exchange rate. Use current competing bids and the marginal gain
of the next affordable alternative to set a budget; no automatic bidding is used.

## Local experiments

Build every program and preserve all ablations:

```sh
python3 tools/a4/experiment.py --build-only --variants starter reliable nearest split fifo
```

The full paired matrix uses two worlds, ten seeds, four loads, eight agreement /
failure scenarios, and two variants (1,280 runs):

```sh
python3 tools/a4/experiment.py --exhaustive --jobs 8 --resume
```

Compare the hardware and business fixtures at nominal load:

```sh
python3 tools/a4/experiment.py --scenarios sector microwave ordinary second-cable repair buffer private transit sell-transit --seeds 0 1 --loads 1 --jobs 8 --output artifacts/a4/business
```

Use `--cooperative-backup` to model a sector peer with functioning MED-aware delivery;
leave it off to test the starter seller. Use `--seat` for different local seats,
and seeds 100–109 for holdout traffic. The failure and hardware generators derive
sector and slot relationships from the selected kit world's AS rows.

Only request replays for targeted cases: they are large.

```sh
python3 tools/a4/experiment.py --worlds practice --scenarios crossing border ixp --seeds 100 --loads 1 --jobs 2 --log --output artifacts/a4/replays
./target/release/a4_audit artifacts/a4/replays/practice-crossing-s100-x1-reliable/run.simlog 1
```

Each case saves the generated world, failure schedule, full statements, stdout,
command, and content hash. Programs are pinned for the duration of the run.
Results include paired utility changes and descriptive confidence intervals.
The runner enables an optional immutable compiled-WASM cache and one compiler
thread per process. Every switch retains fresh instance memory and its own fuel
and memory limits. Cached and uncached statements must match exactly; the cache
is disabled in ordinary simulator invocations unless explicitly enabled with
`NETWORKARENA_COMPILE_CACHE=1`.
Nonzero exit, stopped programs, failed settlements/policies, and nonconvergence
invalidate a case. A mean gain is not sufficient: audit replays for false link
declarations, loops, and failure/restoration timing. Detection delay is not an
end-to-end recovery measurement. Recheck holdout seeds before changing the live
submission. Do not claim the starter is the instructor's official scoring floor.

The default release workflow is the focused safety suite requested by the team.
It compares starter and candidate in both world sizes on healthy peering,
crossing, pass, backup, border, IXP, and isolated-access cases (28 runs):

```sh
python3 tools/a4/experiment.py --scenarios sector crossing pass backup border ixp access --seeds 100 --loads 1 --jobs 8 --log --output artifacts/a4/essential
# Write each candidate audit.json with a4_audit, then package:
python3 tools/a4/package.py --essential --validation artifacts/a4/essential --audits artifacts/a4/essential/*-reliable/audit.json
```

This verifies safety and basic behavior, not statistical optimization or a
season-score forecast. The exhaustive matrix is optional and incomplete for
the packaged build. To run it later, use the full matrix command above and
package only after that matrix and twelve holdout replay audits pass:

```sh
python3 tools/a4/package.py --audits artifacts/a4/replays/*-reliable/audit.json
```

Exhaustive packaging checks all 1,280 paired cases, positive average nominal utility change,
the exact candidate hash, zero false declarations or persistent customer loops,
and detection/restoration within 500 ms in the audited fixtures. It writes
`artifacts/a4/switch.wasm`, `submission.json`, and `rollback-starter.wasm`.

## After each round

Save statements, own replay, border meters, program hash, agreements, and hardware.
Use `tools/a4/review.py` to summarize a downloaded statement. Explain changes in
home revenue, company q/share, settlements, and Tier-1 fees. Compare partner
delivery by direction/class/epoch and examine failed payments or policy fallback.
Check renewals after results, then address the largest measured loss first.

Maintain one concise note per round with the template in `summaries/round-template.md`.
Retain Rounds 1–4 replays for Quiz 3 on December 1. The five-page report is due
December 11 at 23:59 Central and is graded on evidence and reasoning, not score.

Supplied cutoffs (all Central; verify current announcements): Nov 10 20:00;
Nov 12, 17, 19 and 30 at 10:00; Dec 2, 4, 7 and 9 at 10:00. Auctions close
Nov 11, Nov 18 and Dec 3 at 20:00. There are no Thanksgiving-week rounds.
