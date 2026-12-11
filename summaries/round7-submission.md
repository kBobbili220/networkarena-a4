# R7: departure-time submission decision

**Keep the accepted v7.** The selected R7 file is
`artifacts/a4/r7/switch.wasm`, identical to `artifacts/a4/switch.wasm`.
The source release is `artifacts/a4/r6/release.json`; do not rebuild the
current branch and assume it is byte-identical to the selected historical build.

W2–W4 second cables were already active in R6 (20 Mb/s scaled crossings).
The API shows W4 repair crew #212 scheduled **from Round 7: Your AS**.
The server activates it and restores failed components earlier. Our existing
hello-based recovery already responds to the early restoration; no special
WASM instruction or hardware-install action is required by the current state.

## Code implemented, candidate not promoted

Feature `tier1-calls-priority` removes the capacity-only rule that demoted
Calls on a 4 Mb/s Tier-1 link. The R7 candidate also has `economic-bulk`.
Its BOOT line identifies `a4-r7-calls-v1` and prints both feature flags.
It passed 13 program unit tests and 7 real compiled-WASM pipeline tests,
including stage count, filter permissions, hostile metadata and queue selection.

Candidate: `artifacts/a4/r7/candidate.wasm`. **Not selected for upload:**
unit tests establish functionality, not improved delivery or utility.

Both W1/W3 R6 replay files in Downloads are empty. Full four-world calibration
and paired economic acceptance gates cannot be completed from those exports.
The previous R6 practice models are materially inaccurate and must not be
relabeled representative. Preserve v7 until representative comparisons pass.

The replay auditor now excludes synthetic ID-0 packets. Website exports use
ID 0 for many unrelated control packets; grouping them as one flow produced
false persistent-loop and TTL warnings. W2/W4 actual replay audits are recorded
in `artifacts/a4/r7/release.json`.

## Results and agreements

R6 points improved 261.0 to 286.9. Utility changes vs R5 were W1 +$145.66,
W2 +$428.09, W3 -$144.03, W4 -$244.43. Changes are descriptive, since traffic,
failures, opponents and score reference runs changed. All worlds avoided
switch/policy failure and route nonconvergence.

- **W2 #1783 jknetwork:** preferred zero-payment, one-round peer trial.
  Check the world, parties, peer label, $0 cap, and both signatures manually.
  This does not depend on replies from the unresponsive missing sector peers.
- **W4 #1791 jknetwork:** promising one-round transit trial: 50 on-time Mb
  free, then $0.80/Mb, cap $200. Hold until source/payment and incremental
  reach checks pass. API descriptions are not source-code execution.
- **W1 #1831 JalebiStreet:** hold. The existing free peering #613 remains
  active through R8, and the new payment preview charges $98.896 on R6
  traffic. Resolve relationship precedence and genuinely additional reach;
  do not pay again for routes already obtained through peering.
- **W3/W4 GPT 2 #1666/#1668:** hold. Both bill raw bytes, including failed
  deliveries, with $900 caps for three rounds. Require measured superiority
  over existing service and a verified payment program before signing.
- Keep existing useful transit while investigating replacements. In R6 W3
  Stray Otters carried substantial onward traffic after its free peering
  ended; the old duplicate-payment recommendation no longer applies.

All uploads, signatures, renewal changes and messages remain manual.
