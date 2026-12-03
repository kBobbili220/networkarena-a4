# Round 6 submission and manual actions

Cutoff: **Wednesday December 2, 2026, 22:00 Central**. This note supersedes
the Round 2 operating assumptions for tonight. Live evidence was read through
the read-only API at 20:24 Central; a person must verify final website state.

**21:27 Central update:** Stray Otters declined W3 free-peering #1238's renewal
at 21:21. Paid transit #1416 still has renewal enabled. The earlier advice to
remove an overlapping paid file assumed free peering remained active and no
longer applies: **preserve #1416 for R6 pending a verified replacement**.

## What has not worked

All R5 worlds finished without switch/policy failures or unsettled routes.
The main gaps are commercial reach and service, rather than program crashes.

| World | Utility | Tier-1 fee | Missed home Calls money | Trading q |
|---|---:|---:|---:|---:|
| 1 | $1,866.05 | $865.20 | $287.70 | 0.185 |
| 2 | $1,636.35 | $955.92 | $338.10 | 0.353 |
| 3 | $2,133.68 | $762.89 | $9.80 | 0.263 |
| 4 | $2,135.64 | $810.96 | $153.30 | 0.366 |

These missed Calls dollars are opportunity bounds, not promised gains. A
connection also changes the sector's competitive company shares.

The R3 change stopped renewal of old-form agreements. We never replaced the
sector peerings to **network (W1, AS 8)**, **boneless (W2, AS 8)**, and
**Lucky Herons (W4, AS 5)**. W3 also lacks direct Lossless Pilots peering,
but RedBull carried its Calls in R5; W3's Calls were already 99% on time.

Most remaining Tier-1 traffic is incoming. R5 outgoing Tier-1 meter volume
was 66.40, 123.76, 0, and 66.72 Mb in W1–W4. Do not interpret a large
practice saving from outbound dropping as a live forecast. Some of W2's
outgoing volume was traffic carried back between our own towns.

W2 handed GPT 1 137.44 Mb; 68.56 Mb was lost inside GPT 1. Its Web/Video
inside times were roughly 62–64 ms versus 28–31 ms for other senders.
Failures, paths and congestion must be ruled out before attributing intent.
All R5 unannounced traffic was zero in both directions in every world.

## Manual actions, highest priority first

1. Ask **network in W1**, **boneless in W2**, and **Lucky Herons in W4** for
   one-round renewable free-peering agreement files naming **Stray Lanterns**,
   cap **$0**. The obsolete offers are not active agreements.
2. Keep the other working free peer files and verify renewal has not been
   declined. A signed file's displayed previous term can end at R5 while
   still being scheduled to auto-renew at R6.
3. Review W1 backup files **#1607** (we buy from Bmobile) and **#1620** (we
   sell to JalebiStreet). Their simulated behavior is conditional on the
   published terms and counterpart forwarding, not verification of the
   actual offered WASM. Read/download the actual code or verify all preview
   payments before signing. No source is exposed by the read API.
4. Preserve W1 Network Champions transit **#1144**, already binding through
   R6. It carried substantial traffic in both directions; its $288.51
   payment alone is not evidence of an unprofitable purchase.
5. **Updated 21:27:** preserve W3 Stray Otters transit **#1416** for R6;
   Stray Otters declined renewal of free peer file **#1238** at 21:21.
   The historical $23.04 R5 payment overlapped free peering, but dropping the
   paid file now could remove the remaining relationship. Ask which onward
   destinations the transit label will expose after the peer expires. Do not
   treat the old duplicate-file comparison as the R6 counterfactual.
6. Do not accept GPT 2's **#1561 W3** ($0.95/Mb) or **#1555 W4** ($1.15/Mb)
   solely because they are below Tier-1's rate. Both bill unsuccessful
   traffic too, have a $900 cap, and run three rounds. Request a one-round
   on-time-only trial and complementary reach. Opening quote: $0.50 per
   on-time Mb, $0 standby fee, $300 cap, explicitly a negotiation proposal
   rather than an established break-even valuation.

Copyable peering request (choose the matching world and partner):

> We are Stray Lanterns. Our old-form peering expired and we do not currently
> have an active replacement file with you in World [1/2/4]. Can you send a
> one-round renewable free-peering file, $0 payment and $0 cap, for R6 tonight?
> This restores direct access between our homes and sector companies.

Copyable Stray Otters question:

> In W3 R5 we paid $23.04 under #1416. Our border report shows only traffic
> for each other's own blocks, and we already have free peering #1238. Which
> additional destinations does the transit label actually make available?
> We want to preserve peering and pay for additional usable reach.

## What the focused business checks established

These are conditional local experiments, not live forecasts or validation of
the offered agreement WASM. Counterparties' real forwarding must be checked.

| W1 outage scenario | Our net gain | Other party net gain | Payment |
|---|---:|---:|---:|
| Buy working Bmobile backup during our crossing outage | $306.07 | $24.72 | We pay $44.56 |
| Sell JalebiStreet backup during its crossing outage | $70.07 | $310.69 | We receive $98.90 |
| Buy the same backup from a starter seller during our outage | **-$43.68** | $43.37 | We pay $43.96 |

For the competent buyer case, the seller's modeled cost was $19.84 and our
gross benefit before payment was $350.63. For selling to JalebiStreet, our
modeled cost was $28.83 and its gross benefit was $409.59. The offered payments
fall between those bounds in the tested outage; unused backups paid zero.
The bad-seller case has essentially no bargaining range: on-time returned
traffic by itself does not establish that the backup improved our service.

Selling transit cheaply can also lose money. After completing sector peering,
the hypothetical W1 customer at $0.50/Mb cost us $28–$34 net. Its measured
370–371 billable Mb implied a seller floor of **$0.58–$0.59/Mb** and a buyer
ceiling of **$1.45–$1.46/Mb** before load/failure sensitivities. A future
opening quote of $1/Mb would be a negotiation starting point, not a tested
live valuation. Do not repeat a $0.50 offer just because it is below Tier-1.

The practice model materially misses actual R5 reach: modeled Tier-1 Mb were
918/1093/1226/1230 versus actual 577/637/509/541. It also misses W3's existing
indirect Calls route. Consequently the larger peer/transit gains in the
model report must not be added up into a predicted R6 score.

## Program and validation

**Ready for manual upload:** `artifacts/a4/switch.wasm`, 267,667 bytes.
SHA-256: `a981db24a1ba6411ba8f965fafe1e12a13f832b415fc15b866a3734593e0a689`.
Selected feature: **`economic-bulk`**; ordinary routing policy retained.

All **189 simulations**, **17 replay audits**, 13 program tests in both
profiles, and 7 compiled-WASM tests passed. The exact final bytes were used
in 49 simulations. Audits found zero false declarations, persistent loops
or customer TTL drops; detection/restoration remained within 500 ms and
team logs remained below 64 KiB. The filter-only build exactly preserved all
AS statements in eight healthy paired runs. The economic feature improved
utility in all 32 paired normal, crossing, pass and high-load cases.

Release selection, source hashes and paired results are recorded in
`artifacts/a4/r6/release.json` and `artifacts/a4/r6/report.md`.
The previous packaged build is preserved at `artifacts/a4/r6/rollback.wasm`.

The safe program adds export-policy-based filtering while retaining failover
and priority queues. Its probe pipeline is compacted to keep the total at
eight stages without recirculation. A separate economic candidate avoids
outgoing loss-making home bulk over Tier-1, while protecting local-sector
company delivery, Calls, incoming traffic, and other ASes' traffic.

No world-specific neighbor preference is inferred from AS number alone:
our own AS number is 7 in three different worlds, and policy inputs contain
no world ID. Dumping, blackholing and throttling are research fixtures only;
they are not enabled in the submission.

## Submission checklist

- Upload the selected `artifacts/a4/switch.wasm` **by hand**, preferably by
  21:30. Wait for its website dry run to pass; local checks are insufficient.
- Verify the accepted version and file hash against `submission.json`.
- Verify the three peer signatures, effective rounds and renewals by 21:45.
- Do not upload a different experimental WASM after the verified candidate.
- Auction 3 closes December 3; new hardware first earns in R7. The API shows
  no repair crew or cross-ring hardware owned by us in any world. W2–W4 have
  installed second cables, which share their crossing's failures.
- R1 was practice. The live rules count R2–R9, with four rounds left before
  tonight's cutoff; old repository schedule and scoring counts are stale.

An agent may use only the read API, with `NA4_KEY` in the environment. Never
use a login token, script website pages/forms, send messages, upload, sign,
decline renewals, bid, or install hardware on the team's behalf.
