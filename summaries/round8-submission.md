# R8 submission decision

Keep the accepted R7 v7. The R8 candidate is built and functionally tested, but it is NOT selected for upload.

- Selected upload: `artifacts/a4/r8/switch.wasm`.
- SHA-256: `a981db24a1ba6411ba8f965fafe1e12a13f832b415fc15b866a3734593e0a689`.
- Candidate, not automatically selected: `artifacts/a4/r8/candidate.wasm`.
- Deadline: Monday December 7 at 22:00 Central.
- Full evidence, test/calibration results and manual agreement checklist: [R8 report](../artifacts/a4/r8/report.md).

The R8 candidate enables Calls priority on slow Tier-1 links and identifies itself as `a4-r8-calls-v1`.
Functional checks alone do not establish better live utility. All four R7 replays are now available and audited;
baseline calibration fails the declared gates. Read the full calibration and
promotion decision before interpreting simulated utility changes.

Keep W2 jknetwork #1783 and existing useful transit renewing. Hold GPT 2 #1915/#1917 pending Rust source and incremental-route/payment review. Both agreement WASMs are now downloaded
and match the offer hashes; ABI-correct payment execution remains pending. Hardware is installed; no additional installation is needed.
All website actions must be performed manually.
