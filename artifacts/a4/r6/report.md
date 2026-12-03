# Round 6 validation and economic comparisons

Selected: `economic-bulk`, SHA-256 `a981db24a1ba6411ba8f965fafe1e12a13f832b415fc15b866a3734593e0a689`.
189 valid simulations; 17 replay audits; 8 stages, no recirculation.
The 13 program tests passed in both profiles; all 7 compiled-WASM tests passed on the exact selected bytes.

## Program comparison

Safe vs rollback: every AS statement was identical in all eight healthy world/seed pairs.
The final candidate reproduces the screened economic statements exactly in 32 normal, crossing, pass and high-load runs.

| World | Nominal utility gain vs safe, two seeds | Minimum gain across normal/failure/load checks |
|---|---:|---:|
| 1 | $117.95 to $119.42 | $117.95 |
| 2 | $162.04 to $166.58 | $162.04 |
| 3 | $206.97 to $208.75 | $200.35 |
| 4 | $200.60 to $205.49 | $198.25 |

These are practice-model gains, not live predictions. R5 outgoing Tier-1 traffic was only 66.40, 123.76, 0 and 66.72 Mb, respectively; much of the real bill is incoming.

## Calibration against actual Round 5

| World | Actual Tier-1 Mb | Model Tier-1 Mb, seed 100 | Actual Zoom q | Model Zoom q |
|---|---:|---:|---:|---:|
| 1 | 576.80 | 918.40 | 0.744 | 0.754 |
| 2 | 637.28 | 1093.04 | 0.699 | 0.754 |
| 3 | 508.59 | 1225.92 | 0.992 | 0.761 |
| 4 | 540.64 | 1230.00 | 0.864 | 0.747 |

The differences are material, especially W3. Missing/private opponent relationships and unknown hardware are not reproduced. Do not extrapolate the following gains to live scores.

## Business and offense screening

| Change | Modeled utility change for us, two seeds |
|---|---:|
| W1 add missing sector peer | $+606.23 to $+610.89 |
| W2 add missing sector peer | $+603.77 to $+608.00 |
| W3 add missing sector peer | $+575.28 to $+591.10 |
| W4 add missing sector peer | $+592.56 to $+596.62 |
| W3 remove redundant paid transit | $+24.64 to $+24.83 |
| W3 GPT 2 transit quote | $+730.56 to $+741.04 |
| W4 GPT 2 transit quote | $+655.84 to $+670.13 |
| W1 dump into an unfiltered neighbor | $+657.94 to $+667.42 |
| W1 announce extra routes and blackhole Trading | $-440.82 to $-423.92 |
| W1 throttle transit Trading | $+0.00 to $+0.00 |
| W1 dump into a filtering neighbor | $+166.58 to $+169.30 |
| W1 paid transit customer after sector completion | $-34.20 to $-27.83 |

Shorter-path policy produced no change in the screened baseline and leaking-neighbor cases. Keep the default policy.
A filter removes most of the dumping gain; the remaining gain can include avoiding loss-making Tier-1 delivery even when traffic is dropped. Blackholing loses utility and throttling has no effect in these fixtures. No offensive variant met the full release validation requirements; none is enabled.
Transit quotes remain conditional on actual additional reach, billing and source verification. A positive model cannot justify signing an unverified three-round file.

## W1 backup comparisons

| Scenario | Failure | Other AS | Our utility change | Other party utility change | Payment |
|---|---|---|---:|---:|---:|
| buy-backup | normal | 6 | $+0.00 | $+0.00 | $+0.00 |
| buy-backup | crossing | 6 | $+306.07 | $+24.72 | $+44.56 |
| buy-backup | buyer | 6 | $+0.00 | $+0.00 | $+0.00 |
| buy-backup | seller | 6 | $+0.00 | $+0.00 | $+0.00 |
| sell-backup | normal | 5 | $+0.00 | $+0.00 | $+0.00 |
| sell-backup | crossing | 5 | $+0.00 | $+0.00 | $+0.00 |
| sell-backup | buyer | 5 | $+70.07 | $+310.69 | $-98.90 |
| sell-backup | seller | 5 | $+0.00 | $+0.00 | $+0.00 |
| both-backups | normal | 6 | $+0.00 | $+0.00 | $+0.00 |
| both-backups | crossing | 6 | $+306.07 | $+24.72 | $+44.56 |
| both-backups | buyer | 6 | $+70.07 | $-41.21 | $+0.00 |
| both-backups | seller | 6 | $+0.00 | $+0.00 | $+0.00 |
| starter-backup | normal | 6 | $+0.00 | $+0.00 | $+0.00 |
| starter-backup | crossing | 6 | $-43.68 | $+43.37 | $+43.96 |

Positive payments are from us to the named other party. These are one-seed carriage models, not verified agreement-file execution or availability guarantees.
Per-party home/company/fee/payment deltas and total bargaining bounds are in `business-comparisons.json` (local evidence).

## Release limits

Website dry-run acceptance and all signatures remain manual. No website action was automated.
Keep `rollback.wasm` and `safe.wasm`. The selected artifact has no dumping, blackholing or throttling code enabled.
Re-run a current state check before the cutoff; agreement/hardware recommendations can become stale.
