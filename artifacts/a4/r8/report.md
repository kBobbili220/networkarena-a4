# Round 8 release and R7 review

Keep the accepted R7 v7. The R8 candidate is built and functionally tested, but it is NOT selected for upload.

Selected file: `artifacts/a4/r8/switch.wasm` (267667 bytes).
SHA-256: `a981db24a1ba6411ba8f965fafe1e12a13f832b415fc15b866a3734593e0a689`.

Experimental candidate: `artifacts/a4/r8/candidate.wasm` (267490 bytes).
SHA-256: `b2435c5b2f60f65a041fb4ebad8ce7f6c0864d86bec4762f5fc70cb564efdc4f`.
Build marker: `a4-r8-calls-v1`. Features: `economic-bulk,tier1-calls-priority,r8-release`.
Rollback: `artifacts/a4/r8/rollback-v7.wasm`.
Do not substitute the candidate simply because it is newer.

## R7 results

Total points: 327.829, versus 286.861 in R6 (+40.968).
Different traffic, failures, opponents and score references prevent causal attribution from totals alone.

| World | R7 score | R7 utility | Utility vs R6 | Tier-1 fee saved | Calls timely | Zoom q |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 81.67 | $2188.69 | $+176.98 | $76.44 | 95.7% | 95.6% |
| 2 | 86.86 | $2679.13 | $+614.69 | $229.68 | 99.7% | 98.8% |
| 3 | 77.78 | $2324.39 | $+334.74 | $192.48 | 99.5% | 99.5% |
| 4 | 81.51 | $2112.41 | $+221.20 | $94.68 | 92.0% | 92.1% |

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
Simulation runs: 44, valid: 44. Each run checks controller/policy health,
route convergence, false declarations, persistent revisits and customer TTL drops.
The 22 pairs comprise four worlds × three observed-pattern seeds, four additional crossing pairs,
four IXP-outage pairs, and targeted dumping/throttling pairs.

Overall real-R7 calibration: **failed**. Required thresholds:
Tier-1 Mb within 10%, home Calls delivery and Zoom q within 3 percentage points.
These are assumption-based tests. A failed calibration disqualifies their economic predictions;
even a passing calibration does not reveal private opponent programs or the next round's traffic.

| World | Actual / modeled Tier-1 Mb | Actual / modeled Calls timely | Actual / modeled Zoom q | Calibrated |
|---|---:|---:|---:|---|
| 1 | 499.44 / 556.96 | 95.7% / 91.1% | 95.6% / 88.9% | False |
| 2 | 377.29 / 478.64 | 99.7% / 100.3% | 98.8% / 99.3% | False |
| 3 | 425.88 / 398.24 | 99.5% / 99.3% | 99.5% / 99.1% | True |
| 4 | 623.92 / 732.48 | 92.0% / 71.8% | 92.1% / 70.9% | False |

Promotion requires complete paired tests, matching binary hashes, all checks passing, calibrated models,
median four-world utility gain >= $10, no negative aggregate seed, no world below -$5,
and no Calls/Zoom regression greater than one percentage point, including stress cases.

Decision reasons:
- R7 baseline calibration failed; simulation deltas are not a live utility forecast.
- Aggregate gain gate failed: require median >= $10 and every seed >= $0.

Assumptions and limits:
- Opponent forwarding uses starter code. Shadow customer relationships reproduce the selected exports observed in our R7 FIB; they are route abstractions, not claims about real contracts.
- Unobserved nearby and cross-ring far-side relationships assume free peering; private alternative paths remain unknown.
- Only the observed portion of remote links is known; their hidden upstream leg is assumed 12 ms, 5 Mbps scaled.
- Actual opponent blackholing/throttling and R7 private traffic seed are unavailable.
- Legacy on-time settlement fixture models published terms; it does not execute modern agreement WASM.
- Replay packet snapshots omit DSCP; class-level delivery calibration uses official statements.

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

1. Recheck the current website's rules, cutoff, signed renewals and installed hardware. Snapshot used here: 2026-12-06T21:30:19Z.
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

## Agreement download update

Both downloaded WASMs now match the full hashes of offers #1915 and #1917.
Their ABI-2 metadata agrees with the advertised worlds, parties, prices, caps and terms.
The Rust sources are still missing, and no ABI-correct payment execution has been claimed.
Hold signing pending source/payment review; the descriptions alone do not verify behavior.
