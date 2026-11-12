# Round 1 decisions — Stray Lanterns

Current correction: the user reports there is no quiet routers in World 4.
Historical references to that name below are stale. The Round 1 log has no peer
port to inferred AS 6; the current occupant of sector 1, slot 1 needs confirmation.
Do not send an offer using the stale name.

Based on the pasted 14 offers, auction snapshot, and AGENTS.md Round 1 map.
Kit numbering implies AS 7 in Worlds 1, 2 and 4, and AS 31 in World 3.
Verify the World 1 map's “12345” is the offer sender “123455.”

## Before the Round 1 cutoff

1. Accept the 14 offers if their details confirm standard, zero-payment peering
   for Round 1 only, renewing for one round. Review renewals after results.
2. Send the missing free, one-round sector peering offers:

| World | Missing sector peers | Opposite-pass backup candidates |
|---|---|---|
| 1 | Bmobile; network (sector 1, not networkarena) | JalebiStreet; Bmobile |
| 2 | boneless | Toyotathon; LAN Lords |
| 3 | team 21 | Jumbo Comets; Rapid Otters |
| 4 | quiet routers | Lucky Herons; quiet routers |

3. Fill missing neighbouring-sector coverage: World 3, approach boneless in
   sector 6; World 4, approach bmobile in sector 2. Then seek further free
   peerings with remaining eligible neighbours as time permits.
4. Seek separate backup offers from opposite-pass candidates. Peering alone does
   not provide backup carriage between our towns. Verify the seller can deliver
   to the destination-near town; do not pay simply because the seller shares an IXP.
   Slot 3 shares our pass and cannot protect us against that pass's landslide.

The current program automatically uses routes from agreements active at cutoff;
no program change is needed for these peerings. The website practice dry run may
not include live-world agreements. All signing, offers, messages, and bids are manual.

## Focused evidence

Sixteen local models passed. Completing the sector peerings added approximately
$1,196 / $591 / $571 / $578 over the pending-offer portfolios in Worlds 1–4.
Adding the suggested missing-side neighbour added about $116 in World 3 and
$114 in World 4. These are one-seed kit-model comparisons, not live-round forecasts:
other teams' programs, agreements, and the actual round's traffic are unknown.

In the World 1 pass-failure comparison, illustrative backup terms cost $11.13.
They reduced buyer utility by $8.43 with a starter seller but increased it by
$304.11 with a working seller, comparing the same seller program with/without
backup in each case. The fee/price/cap were test inputs, not approved live terms.
Do not share our switch program; the working seller was only a private simulation.

Full inputs, statements, logs, and comparisons: artifacts/a4/round1/report.md.

## Auctions after results

Auctions are already open; the copied listings close Wednesday at 20:00 CT.
Hardware won then cannot improve Round 1. Wait for Round 1 evidence to set bids.
At the copied prices, microwave is worth investigating (34 cr in World 1,
28 elsewhere); it still needs far-IXP partners and a complete timely path.
Ordinary's 101 cr minimum exceeds a 100 cr initial solo balance if that is still
our balance. Do not chase it without a justified joint arrangement.

Evaluate cable for sustained crossing congestion (it shares the crossing's failure),
buffer for bursts with acceptable latency, and crew for costly outages after
accounting for backup. Private interconnect needs a bottleneck and neighbour
confirmation. Program memory has no demonstrated need in our tests.
Use statements and replays alongside logs: logs cannot measure final utility,
company q, all upstream losses, or on-time delivery. Obtain the full hardware
handout, current credit balances, and far-IXP maps before final hardware commitments.

## Round 1 actual results and Round 2 decisions — November 11

This section records the actual results, superseding the model estimates above
for assessing Round 1. Sources: the four result panels supplied by the team and
the complete downloaded logs and statement JSONs, preserved in
[`artifacts/a4/round1-live`](../artifacts/a4/round1-live/).
The four statement JSONs were supplied after the initial review and now confirm
the results below. Meter readings and replays are still pending. Dollar amounts
come from the statements and result panels, not from our diagnostic counters.

### What happened

| World | Score / place | Utility | Tier-1 fee | Calls on time | Zoom q | Jane Street q |
|---|---|---|---|---|---|---|
| 1 | 47 / 15th of 28 | $1,523.48 | $1,918.20 | 30.9/31.1 Mb, about 99% | 0.99 | 0.08 |
| 2 | 53 / 12th of 28 | $1,674.77 | $1,784.64 | 31.0/31.1 Mb, about 100% | 1.00 | 0.11 |
| 3 | 45 / 14th of 28 | $1,403.66 | $1,973.40 | 22.2/30.0 Mb, 74% | 0.75 | 0.10 |
| 4 | 44 / 13th of 28 | $1,395.17 | $1,952.76 | 23.4/31.1 Mb, about 75% | 0.74 | 0.12 |

Across all worlds we earned **$13,626.08 in value**, paid **$7,629.00 in
Tier-1 fees**, and retained **$5,997.08 utility**. Tier-1 consumed about 56% of
the value earned. All four statements have empty `paid_by` and `paid_to` maps:
there were no settlement payments recorded, not merely a zero net balance.
Combined utility was $6,498.90 below combined par. Par is a reference
portfolio on the actual traffic, not a guaranteed outcome from any single fix.

### What went right, and why

1. **Free peering established useful direct routes.** The startup port maps show
   five distinct peer ASes in Worlds 1, 3 and 4, and six in World 2. Our usual
   routing policy preferred these routes over Tier-1 without requiring a new
   program for each agreement. This supports retaining the basic Round 1 design:
   useful agreements first, ordinary export rules, and no unpaid route leaks.
   The logs alone cannot put a dollar figure on the gain over an alternative
   agreement portfolio.
2. **Complete sector coverage coincided with excellent Calls service.** Worlds
   1 and 2 had all three sector peers, almost all home Calls arrived on time,
   and Zoom q was approximately 1. This matches the decision to prioritize
   sector peerings for the 80 ms class, worth $35 per timely home Mb.
3. **Most ordinary customer traffic arrived on time.** Video delivery was about
   89–91%; Web was about 87–90%. Amazon and Netflix q were 0.94–1.00. We have a
   functioning service to improve, rather than evidence of a network-wide
   routing collapse.
4. **Logging was sufficient to expose agreement gaps.** All four switches in
   each world identify build `a4-reliable-log-v2`; periodic health records reach
   roughly 9 seconds. No logged health summary reports a known-down endpoint
   or a no-route/data punt. There are no logged link-state changes. This is
   evidence of locally stable operation during the observed intervals, not proof
   that every remote route delivered its traffic or that failover was tested.

### What went wrong, and why

**We sent offers but did not finish securing all sector signatures.** World 3
has peer ASes 3, 4, 28, 29 and 30, but no peer port to **AS 32, Lossless Pilots**
(called “team 21” in the earlier notes). World 4 has peer ASes 3, 5, 8, 10 and
12, but no peer port to **AS 6, quiet routers**. Unlike Worlds 1 and 2, each is
missing one of its three sector partners. The logs establish the missing peer
ports; the website agreement page is needed to establish whether the offer was
unsigned, declined, or otherwise absent at cutoff.

The resulting roughly 25% shortfall in Calls and Zoom q in Worlds 3 and 4 is
strongly consistent with losing timely access to one of the four sector ASes.
The rules distribute company Calls across the sector's homes. Traffic to the
unconnected member must use another available route, typically Tier-1, whose
delay leaves little room under the Calls deadline. The replay is needed to
attribute every late or lost packet, but this is the strongest explanation
supported by both the configuration and results. The missed home Calls alone
represent $272.30 in World 3 and $271.60 in World 4 at $35/Mb, using the exact
statement volumes; these are opportunities, not guaranteed recoveries.

**Our agreement coverage still left substantial paid transit.** Worlds 1–4
used about 1,279 / 1,190 / 1,316 / 1,302 Mb of Tier-1 traffic. World 2's best
utility reflects both the highest value and lowest Tier-1 bill. Our five or six
peer ASes do not cover the whole Internet, and ordinary peering does not provide
arbitrary onward transit through other peers. Some external content is reachable
only through Tier-1, so zero Tier-1 use is not the goal. The opportunity is to
replace avoidable paid traffic with timely, cheaper routes.

**Trading had too few usable destinations.** Jane Street q was only 0.08–0.12.
Our program deliberately drops Trading assigned to the Tier-1 default, since the
documented Tier-1 delay cannot meet its 30 ms deadline. This saves futile
transmission but cannot create revenue without alternative routes. The peer sets
contain only two out-of-sector partners in World 1 and three in each other
world. Trading is spread across 28 outside-sector ASes under the kit's rules;
those small partner sets are consistent with the observed low q. Additional
timely reach, rather than queue tuning alone, is needed to improve Jane Street.

**Company payouts can conceal worse delivery.** World 3's Zoom q was 0.75 but
its payment was $507.75, above World 1's $416.41 at q 0.99. This is not evidence
that worse delivery helps us: payouts depend on our q squared relative to the
other three ASes. Competitors' performance changes the division. Compare q and
home delivery alongside dollars; a repaired peer may also strengthen a rival.

**The actual run used scaled capacities.** Every hub reports Tier-1 capacity
4,000,000 bps and `calls_queue=bulk_scaled_link`; crossings report 10,000,000
bps and peer links 20,000,000 bps. These are one tenth of the provisional
nominal capacities. Our code's slow-Tier-1 branch therefore ran in the actual
round, placing Tier-1 Calls in the bulk queue. The earlier assumption that this
branch would apply only to practice was wrong. Verify current website rules and
the simulation's scaling before making capacity or serialization assumptions.
Any queue-policy comparison for Round 2 must include these observed capacities.
The logs do not establish that this branch caused the missing quarter of Calls;
the missing sector peer is the more direct explanation.

**Local buffer loss was small in the records, and own outages were absent.**
Worlds 1 and 2 log no queue loss. World 3 logs 14 dropped packets at switch 311,
port 2; World 4 logs 9 at switch 71, port 2. Both are Tier-1 ports, all in queue
1. These are interval summaries through roughly 9 seconds, not guaranteed
whole-run loss totals; queue 1 can include Calls on these scaled links. There
are no reported crossing/peer-port queue drops. None of our own crossings
(71–72 in Worlds 1, 2 and 4; 311–312 in World 3) appears in the supplied failure
lists. We cannot blame the World 3/4 Calls deficit on our own landslide, nor
claim our failover succeeded in a live own-pass failure. Remote failures may
still have affected traffic beyond our monitored direct links.

### What to optimize and which agreements to pursue

**Priority 1: finish sector peering.** Obtain signed, active, zero-payment
peerings with Lossless Pilots in World 3 and quiet routers in World 4 for Round
2. Confirm all three sector partners in every world remain active at its cutoff.
Sending an offer is only the first step; inspect the signed agreement and its
round coverage. Preserve the successful sector coverage in Worlds 1 and 2.

**Priority 2: expand timely free reach and reduce avoidable Tier-1 fees.**
These eligible neighbours have no peer port in the Round 1 logs:

| World | Remaining sector partner | Other eligible neighbours to approach |
|---|---|---|
| 1 | None | AI1; Team 27; boneless; AI2; Team 6; networkarena |
| 2 | None | AI1 in sector 0; PacketLanterns; AI seat in sector 2; net_doesn't_work; Network Champions |
| 3 | Lossless Pilots | AI4; Team 22; Team 6; AI3; LAN Lords |
| 4 | quiet routers | AI2; net_doesnt_work; network; AI3; Network Champions |

Use the map's seat identity when names are ambiguous, especially duplicate AI
labels. Start with standard free one-round peer offers and check acceptance.
AI seats act through offers, not chat. More peering is a candidate improvement;
measure its delivery and company-share effect rather than assuming every extra
route is profitable.

For the remaining far destinations, request **transit quotes with actual route
coverage and service expectations**. A peer's route to itself is not a promise
to carry traffic to every other AS. Compare expected incremental home/company
value and Tier-1 savings against settlement costs and congestion. At the
provisional $1.50/Mb Tier-1 price, each 100 Mb actually displaced saves $150
before those other effects; that is a valuation aid, not an acceptable blanket
transit price. Check template prices, caps, refunds and auto-renewal explicitly.

**Priority 3: establish useful backup protection for future failures.** Seek
quotes from opposite-pass sector partners: JalebiStreet/Bmobile in World 1,
Toyotathon/LAN Lords in World 2, Jumbo Comets/Rapid Otters in World 3, and
Lucky Herons/quiet routers in World 4. Require demonstrated carriage between
our towns, price it against its outage benefit, and prefer appropriate refunds.
Ordinary peering alone is not backup service. Our slot-3 pass-mate shares our
pass failure and cannot provide independent pass protection.

### Auction decisions from this evidence

Do not turn the old November 10 bid snapshot into automatic bids. The listed
first auction closes **November 11 at 20:00 CT**, with Round 2 at **November 12
at 10:00 CT**, subject to current website announcements. Obtain the separate
hardware handout before committing bids, as required by our standing context,
and verify current prices, balances, installation and failure behavior manually.

| Item | Decision / condition |
|---|---|
| Microwave across the ring | Best hardware candidate to investigate for new low-delay reach, especially Trading. First identify the far IXP, secure useful partner agreements, and test complete paths against 30 ms. A 12 ms link alone does not establish timely end-to-end delivery. Old minimums were 34 cr in World 1 and 28 cr elsewhere; these are not current bid recommendations. |
| Ordinary across the ring | Consider for profitable reach/capacity only with committed partners. Its 22 ms link delay is not a Trading guarantee. Old minimum was 101 cr, above a 100 cr initial solo balance if that remains our balance; no evidence justifies chasing that price yet. |
| Repair crew | A resilience candidate if its full failure coverage and price beat alternatives. Round 1 did not expose our own crossing, so these results do not measure its benefit. Compare against a working opposite-pass backup before deciding. |
| Second cable | Defer unless subsequent measurements or a focused model show crossing saturation. No logged crossing queue drops support it here, and it fails with the crossing rather than protecting the pass. |
| Private interconnect | Defer unless an important peer link is actually capacity-limited and its neighbour confirms. The logs show no peer-port queue loss. |
| Buffer upgrade | Low priority on current evidence. The small observed losses are on Tier-1; extra buffering cannot buy Tier-1 capacity and may turn drops into packets that miss deadlines. Test only if burst loss is material and added delay is acceptable. |
| Program memory | No observed need. There is no logged memory/fuel failure; extra memory does not create routes or reduce transit fees. |

### Focused validation and next evidence

Keep the current stable build as the baseline. Before changing code, compare
the current portfolio against completed sector peerings, then additional adjacent
peerings; test a transit or cross-ring option only once its real terms are known.
Use observed scaled capacities and one relevant pass failure for a proposed
backup. Evaluate utility, Calls/Zoom q, Jane Street q and Tier-1 charges together.
The exhaustive matrix remains optional. No new build or website action was
performed for this postmortem.

The four statement JSONs are now archived. Obtain meters/replays when available;
these are needed to separate paid unavoidable external traffic from replaceable transit,
locate upstream losses, and measure each partner's service. The existing bounded
logs already reveal ports, active route coverage, local health and queue loss;
the assignment supplies authoritative payment and end-to-end delivery results.
A future logging improvement should summarize local bytes by port/class and
explicit policy/guard drops, within the existing cap, rather than add more
per-second health lines. Those counters would still not replace end-to-end
measurements. The immediate action is to secure the missing signatures and
better routes; the current evidence does not justify a broad queueing rewrite.

### Statement verification update

All four authoritative statements report `program_failed: null`,
`policy_failed: null` and `routes_unsettled: false`. Our switch program and
routing policy completed without reported failure, and routes settled in every
world. This strengthens the case for improving agreement coverage before a
major implementation change; it does not prove that every forwarding choice
was optimal. The empty `failed` map should not be interpreted as an absence of
physical failures: the website separately lists the round's link outages.

Exact home Calls delivery was 99.23%, 99.49%, 74.08% and 75.06% in Worlds 1–4.
The statements confirm the World 3/4 deficit and low Trading quality, but contain
no destination-level or per-partner breakdown. Missing sector peering remains
the leading explanation, rather than a packet-by-packet attribution established
by these JSONs. Agreement, auction and focused testing priorities above stand.

### Updated auction and commercial plan

The subsequent auction snapshot raises microwave minimum next bids to
55 / 67 / 66 / 55 cr in Worlds 1–4. See
[`round2-plan.md`](round2-plan.md) for the updated utility-first plan, conditional
hardware allocation, buying transit, and selling legitimate paid carriage.
That plan refines the earlier broad peering recommendation: evaluate each
connection's combined utility and protect valuable onward reach rather than
maximize the number of agreements.
