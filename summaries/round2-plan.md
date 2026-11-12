# Round 2 plan: profitable reach and selective paid carriage

Based on the four actual Round 1 statements/logs and the team's newer auction
snapshot, assumed to list Worlds 1–4 in order. All offers, signatures and bids
remain manual. No website actions or new simulations were performed for this plan.

## Objective and decision rule

Maximize our utility: timely home/company value plus settlements received, less
settlements paid and Tier-1 charges. Reduce avoidable Tier-1 use while retaining
profitable service and content that only Tier-1 reaches. Minimizing Tier-1 bytes
alone could reduce our score by discarding valuable traffic.

For each proposed change, evaluate:

    incremental utility = change in home/company value
                        + change in net settlements
                        - change in Tier-1 fees

Include congestion imposed on our existing service. Credits are a separate
resource: spend them on the best expected utility gain over the remaining season,
not as if credits converted directly into dollars. Never interpret auction prices
as proof that an item is valuable to our network.

Peering count is not an objective. Free peering is appropriate when reciprocal
direct access benefits us; paid transit is appropriate when we provide useful
onward reach or purchase it from someone else. Demanding money for every direct
connection can drive a partner away and increase our own transit costs. Conversely,
do not give away onward carriage just to accumulate connections.

## 1. Repair the clearest revenue gap

Secure active Round 2 sector connections to **Lossless Pilots, AS 32 in World 3**,
and **the verified occupant of sector 1, slot 1 in World 4** (inferred AS 6).
The prior name quiet routers was incorrect; confirm the current identity before
making an offer. Free direct peering is the preferred first
offer because both parties need timely access to the other's homes and companies.
If they refuse, request a paid option and compare its total cost with the likely
recovery. Do not pay above the incremental benefit merely to complete the map.

These worlds delivered 74.08% and 75.06% of home Calls, with Zoom q around 0.745;
the missing sector peer is the leading explanation. Their missed home Calls were
worth $272.30 and $271.60 in total, respectively, before any Zoom effect. Not all
missed Calls are proven recoverable by these agreements. Worlds 1 and 2 delivered
99.23% and 99.49%; retain their working sector arrangements.

Company payments are competitive. Improving a sector rival's delivery can lower
our fraction of the contract even as it improves our home revenue. Evaluate our
combined utility, not just the Calls count or one company's payout. Do not cancel
a working agreement mid-term unilaterally; review renewals at permitted cutoffs.

## 2. Purchase reach that actually replaces expensive transit

Our Round 1 Tier-1 bill was $7,629 across the worlds. Seek quotes from neighbours
that can advertise destinations we currently reach through Tier-1, especially
far-sector routes. Ask each prospective provider:

- Which destination networks will its transit agreement actually announce?
- Does it have working onward agreements or hardware for those destinations?
- What are the price per Mb, fixed fees, payment cap, term and refund conditions?
- Can both directions meet our important classes' deadlines during normal
  operation and a relevant outage?

Prioritize complementary coverage. Two providers announcing the same routes may
add resilience but not twice the savings. Peering with a neighbour does not
automatically buy its peers' routes. A provider that forwards everything through
Tier-1 may offer little latency improvement and may have unsustainable pricing.

At the provisional Tier-1 rate, replacing 100 billed Mb saves $150 before
settlements and delivery effects. For illustration, a provider charging $0.50/Mb
for exactly those 100 Mb would cost $50, leaving $100 savings if service is
unchanged and no other traffic becomes billable. This is an arithmetic example,
not a verified market quote. Transit templates charge traffic in both directions;
compare the entire agreement's expected bill, not only the displaced bytes.
Buy at prices below the measured incremental benefit with room for uncertainty.

Use one-round terms initially. Review the automatic renewal after results.
Prefer understandable templates with useful refunds. Custom settlements are
available from Round 2, but do not sign one without checking test payouts and
failure behavior. We currently lack live meters needed for precise price caps.

## 3. Sell a service with a real margin

Our most credible paid product requires a route advantage: reliable backup
across a different pass, or low-delay onward transit through a cross-ring link.
Do not assume other teams will buy access they can already peer for freely.

If we acquire a cross-ring link, first secure far-IXP agreements, then offer
**paid transit** to reachable adjacent-sector teams outside our own company
competition sector. They are initial prospects, not guaranteed customers.
Charging for onward reach can monetize the scarce link without immediately
improving the q of our three direct company-share competitors. Helping an
outside-sector team can still help it on the season leaderboard, so insist on
positive margin and protect our own high-value service.

Sell only routes we can announce and carry legitimately under the agreement.
Customer relationships ordinarily export our own/customer/peer/provider routes
to the customer. Code inspection confirms that the kit excludes Tier-1-selected
routes before calling our export policy: we do not automatically advertise
Tier-1 reach to customers. This corrects the earlier warning. Other paid upstream
routes, congestion and failure-triggered Tier-1 fallback can still create costs.
Model the actual export set and those costs before accepting a customer. Never
advertise broad reach and then rely on dropping the customer's packets to make
the deal profitable.

For a candidate customer, estimate:

    margin = settlement revenue - incremental upstream fees
           + change in our customer value - congestion/service costs

Model current routing behavior too: customer routes outrank peers under our
policy, so a new customer relationship can change our own selected paths. Do
not assume every agreement merely adds income without changing routing.

Backup is the lower-capital product to investigate first. We are on the south
pass; an opposite-pass buyer may benefit from our crossing. Offer a genuine
fixed-fee plus usage backup only after testing our ability to carry it, including
protection of our own traffic. Ask for reciprocal quotes as well. Avoid same-pass
backup as protection against a whole-pass failure. Payments must reflect actual
service, never a money-transfer arrangement.

## 4. Auction allocation from the newer snapshot

The old Round 1 document's 28/34 cr microwave figures are superseded by this
snapshot. Minimum next bids below are temporary auction quotes, not guaranteed
winning prices or valuations.

| World | Microwave minimum | Repair crew minimum | Cable minimum | Conditional crew + microwave spend |
|---|---:|---:|---:|---:|
| 1 | 55 cr | 11 cr | 11 cr | 66 cr |
| 2 | 67 cr | 10 cr | 10 cr | 77 cr |
| 3 | 66 cr | 9 cr | 10 cr | 75 cr |
| 4 | 55 cr | 9 cr | 10 cr | 64 cr |

These are separate world budgets, not one combined balance. If each balance is
still 100 cr, each listed combination fits. Confirm actual balances and held bids.
Joint bid ownership, installation and failure rules are specified in the
[hardware handout](../docs/reference/CS356-A4-Hardware-Handout-2026-11-07.pdf),
now supplied and reviewed. Wins go to inventory and must be installed before
cutoff. Bids cannot be withdrawn. A joint lead initially needs the entire bid
available; partner shares reimburse it only after confirmation.

**Microwave: conditional growth purchase, not an automatic bid.** It is the most
promising listed item for both earning paid transit and improving Trading's
30 ms delivery. Require (a) the far IXP and useful partners identified, (b) a
credible agreement there, (c) timely complete paths in a focused model, and
(d) sufficient expected traffic or paying customers. Start investigation in
Worlds 1 and 4 at 55 cr; higher prices in Worlds 2 and 3 need stronger evidence,
but price alone does not rank the opportunities. Do not enter a bidding war
without a tested valuation. Even four far partners would not reach every far
AS; a 12 ms link is not an end-to-end latency guarantee. Keep it private if the
joint bidder's access would erase the commercial advantage; consider joint
bidding only after comparing the actual rights and cost split.

**Ordinary cross-ring: bulk-transit alternative.** Its 100 Mb/s may be preferable
to microwave's 50 Mb/s for a profitable bulk-transit business; it is not inherently
inferior just because its delay is 22 ms. At a 101 cr minimum it does not fit a
100 cr solo balance. We also cannot lead a 101 cr joint bid with only 100 cr:
the lead must initially fund the full bid, so a joint purchase requires a lead
with sufficient available credits. Seek a joint arrangement only with concrete
demand and clear ownership terms, and test deadline feasibility. Do not buy it solely for
Trading or because a competitor is bidding 92 cr.

**Repair crew: best low-cost resilience candidate to evaluate.** Its 9–11 cr
next bids leave most of a 100 cr budget available. Model its 50% shorter outage
against buying a working opposite-pass backup, including lost high-value Calls
and fees caused by fallback. Round 1 did not fail any of our own crossings, so
it supplies no direct estimate of the crew's benefit. If the full handout and
focused comparison support it, these minimum bids are sensible starting bids;
the minimum is not a justified ceiling and escalation requires re-evaluation.

**Defer cable, interconnect, buffer and memory on current evidence.** The logs
show no crossing or peer-port queue losses; a second cable also fails with our
crossing. A private interconnect at 3 cr becomes useful only if a new customer
or provider would saturate that specific neighbour link and confirms it. Buffers
at 5 cr do not increase service capacity and can increase deadline misses.
Memory at 3 cr has no demonstrated return: no program/policy failures occurred.
Reconsider these items when a concrete new business creates the bottleneck.

Hardware can preserve or increase utility over multiple rounds; unspent credits
have no terminal value. Deferring an unsupported upgrade now is not a plan to
hoard all credits for the season.

## 5. Essential checks before commitments

1. Confirm the two missing sector signatures, all active agreement terms, actual
   balances, far-IXP seats and current rules. The hardware handout is now archived
   and reviewed; apply its installation, failure and bidding rules.
2. Obtain meters/replays when released. Separate unavoidable external content,
   avoidable outgoing transit and already-billed incoming traffic. Dropping a
   packet after its border meter cannot undo that charge.
3. Compare the actual Round 1 portfolio with completed sector coverage. Then
   test one concrete transit quote or cross-ring business case at a time.
4. For a hardware/service candidate, use a normal run and one relevant failure
   run with the same traffic for before/after comparison. Include actual observed
   scaled capacities: Tier-1 was 4 Mb/s in the live logs, triggering our slow-link
   Calls queue branch. Account for the simulator's money scaling; do not price
   raw packet bytes as if they were necessarily statement Mb.
5. Record incremental utility, settlements, Tier-1 billed Mb/fees, home Calls
   delivery, Zoom/Jane Street q and whether our promises remain deliverable.
   Include a conservative demand or partner-performance sensitivity where the
   purchase depends on uncertain revenue. No exhaustive matrix is required.

The auction snapshot lists Wednesday 20:00 CT, with the provisional schedule
placing Auction 1 on November 11 and Round 2 on November 12 at 10:00 CT. Verify
website notices, including any auction extensions. If partner commitments or
tests cannot be completed in time, do not present a speculative cross-ring
purchase as a proven optimization; retain the working build and prioritize
signed, profitable agreements that can actually start at cutoff.

## Recommended direction

Finish the two sector gaps, negotiate cheaper complementary transit, and develop
a paid backup or cross-ring transit product. Prefer agreements that improve our
own combined margin over indiscriminate free onward carriage. Consider microwave
only with the far-side agreements and a demonstrated business case; evaluate a
low-cost crew for resilience. Neither a particular auction win nor fewer peers
guarantees beating opponents whose settings and future traffic are hidden.

## Concrete Round 2 opening offers

These numbers are negotiation starting points, not measured optimal prices or
known acceptable quotes. Use standard templates, **Round 2 only, one-round
renewal**, and review renewal after results. Dollar caps are settlement caps,
not credit bids or traffic limits. Verify the template preview and counterparty
identity before sending. Offers contain no free text; discuss scope separately
through manual chat. A signed offer binds, so complete the stated checks first.

### Direct peering

- World 3: offer **Lossless Pilots** standard peering, **$0, maximum $0**.
- World 4: identify **sector 1, slot 1**, then offer that seat the same terms.
  Do not search for or offer to the stale name quiet routers. Confirm the seat
  against the current map before assuming the inferred AS number is right.
- Retain the other working sector peerings unless a measured replacement is
  better. Do not replace free direct access with a payment merely for its label.

### Buy one opposite-pass backup per world

Opening buyer terms: **$5 fixed per round + $0.10/Mb of our traffic carried
between our towns; maximum we pay $50 per round**. Confirm that the fee is
charged even when unused. Seek a refund for failed promised carriage, but only
enable refund settings whose preview and failure conditions we have checked.

| World | First provider to approach | Our role |
|---|---|---|
| 1 | Bmobile | Backup buyer |
| 2 | LAN Lords | Backup buyer |
| 3 | Rapid Otters | Backup buyer |
| 4 | Lucky Herons | Backup buyer |

Ask whether they have tested backup between both our towns. Our prior private
model found a bad provider could lose us utility even at cheap terms. Send one
initial offer per world after checking service; do not sign several fixed-fee
backups without a separate resilience justification. These are distinct backup
agreements, not changes to existing direct peering.

### Sell one backup where our service is verified

Opening seller terms: **buyer pays us $10 fixed per round + $0.15/Mb carried
between its towns; maximum buyer pays $75 per round**.

| World | First prospective buyer | Our role |
|---|---|---|
| 1 | JalebiStreet | Backup seller |
| 2 | Toyotathon | Backup seller |
| 3 | Jumbo Comets | Backup seller |
| 4 | Wait for the other opposite-pass seat's identity | No seller offer yet |

These buyers occupy the opposite pass in the supplied map. Check a local model
of the exact portfolio, buyer crossing outage, our crossing outage and resulting
load before making a promise. Existing implementation supports selling backup;
that does not establish capacity for unlimited buyers. If both sides want
reciprocal backup with the same partner, verify current host handling first:
the local kit chooses the first matching backup agreement, so do not assume
stacking opposite-direction contracts with one AS creates two usable services.

### Buy transit only after confirming additional advertised reach

Approach these eligible neighbours that lacked a peer port in our Round 1 logs:

| World | First transit prospect |
|---|---|
| 1 | networkarena, sector 2 (not network in our sector) |
| 2 | net_doesn't_work, sector 2 |
| 3 | LAN Lords, sector 0 |
| 4 | Network Champions, sector 2 |

These names select prospects, not proven providers. First ask manually:
“Which additional AS destinations would you advertise to us under customer
transit, and how are those reached? Can you show timely delivery and outage
behavior? We are considering one round at $0.50/Mb.”

If coverage and a focused comparison justify purchase, the opening template is
**we are the customer; $0 fixed + $0.50/Mb in either direction; maximum we pay
$500 per round**. At that rate the cap is reached at 1,000 billed Mb; it is not
a capacity limit. The provider must knowingly accept this exposure, and we must
budget the entire possible payment. Do not sign based only on “cheaper than
Tier-1”: traffic already carried cheaply or freely might become billable.
Start with at most one validated provider per world.

Do not overlay paid transit on an existing peer agreement without checking the
effective label and replacing it deliberately. The local kit uses the first
matching peer/transit agreement to determine that relationship; another paid
settlement does not necessarily create the intended extra routes. The prospects
above avoid existing Round 1 peer relationships, subject to current UI status.

### Code decision

**No code change is required merely to add these standard agreement types.**
The program consumes the host's offered routes and already handles buyer/seller
backup. The existing build reported no switch/policy failures in any world.
Run a focused check for a concrete changed portfolio; a new upload is needed
only if we change the program.

Before making a broad paid-transit business or using several priced providers,
evaluate a policy change: current ranking uses relationship class, AS-path length
and deterministic ties, not settlement prices or end-to-end delay. A peer can
therefore outrank a faster paid provider, and a costly provider can beat a cheaper
one through a shorter path. Stateless policy inputs do not magically supply
agreement prices or live measurements; an improvement needs verified inputs or
explicit per-world neighbour preferences and focused validation. Preserve export
discipline and route convergence.

Bounded per-port/class byte summaries and explicit policy-drop counters would
improve diagnosis, but are not prerequisites for signing the basic agreements.
Keep the live scaled-link Calls branch under targeted review rather than
changing it blindly. None of these code changes has been implemented here.

## Revised bid instruction: prioritize reducing paid transit

The crew-only recommendation was too conservative for the team's objective of
actively reducing Tier-1 use. With 100 cr available separately in each world,
recommend these opening bids from the latest supplied snapshot:

| World | Microwave | Repair crew | Total initially held | Remaining credits |
|---|---:|---:|---:|---:|
| 1 | 55 cr | 11 cr | 66 cr | 34 cr |
| 2 | 67 cr | 10 cr | 77 cr | 23 cr |
| 3 | 66 cr | 9 cr | 75 cr | 25 cr |
| 4 | 55 cr | 9 cr | 64 cr | 36 cr |

Use the live minimum if it has changed. Set budget ceilings of **85 cr for
microwave and 15 cr for crew**, maximum 100 cr combined in each world. These
are allocation limits, not experimentally derived dollar-to-credit valuations.
Bid the minimum and raise only when outbid; stop when the next minimum exceeds
the item's ceiling. Keep an existing winning crew bid rather than duplicating
it. Do not fill the remaining budget with unsupported upgrades. Do not switch
to the 101 cr ordinary link when microwave is outbid.

This recommendation includes a commercial requirement: identify and line up
far-side partners before committing the nonwithdrawable microwave bid. Without
them the purchase does not reduce Tier-1 traffic. Seek at least two credible
partners, one in each sector at the far IXP, then expand coverage. These are
direct far-side peering agreements; onward transit can be sold separately.
If no far-side partner is willing, the microwave spending case is not established.

Install the microwave from our **west/company hub**: hub 71 to IXP 5 in Worlds
1, 2 and 4 (far ASes 17–24, sectors 4 and 5), and hub 311 to IXP 3 in World 3
(far ASes 9–16, sectors 2 and 3). Verify the game's current map against these
kit-derived IDs. Obtain the team names there manually; they have not been supplied.
After winning, install both hardware items before cutoff. The current program
discovers the added switch/link and uses active far-side routes; no code change
is required for this purchase.

A focused comparison now supports the direction. Across all four Round 1 peer
sets, a microwave with two modeled far-side partners increased utility by
$89.91–$93.39 and reduced billed Tier-1 traffic by 42.40–52.48 Mb per modeled
round. In additional coverage sensitivities, eight far partners increased World
1 utility by $379.06 and World 3 by $382.57, reducing Tier-1 traffic by 210.88
and 206.96 Mb. These are one-seed kit scenarios with starter opponents, not
live forecasts. The large gain requires broader signed coverage; owning the
link is not sufficient. All ten focused runs passed the runtime/policy/route
checks. See [the model report](../artifacts/a4/auction-r2/report.md), including
its assumptions and preserved statements. No exhaustive matrix was run.

## After losing all microwave auctions

The user reports all microwave bids have been outbid. Do not treat the previous
microwave allocation as a pending purchase. Outbid credits return; winning bids
on other items still hold credits. Ask for the live remaining bids and balances
before committing a new combined allocation.

Twelve focused cheaper-hardware scenarios now give a clearer basis:

- Under the current peer sets in representative Worlds 1 and 3, second cable,
  one west-hub buffer, one east-hub buffer, and a private interconnect each
  changed utility and Tier-1 use by exactly zero in the normal seed-100 models.
- Even adding one working backup customer to World 1 did not make the second
  cable improve seller utility. It was not needed for that modeled load.
- In a separate own-pass outage from 3–7 seconds, a crew restoring our crossing
  at 5 seconds improved World 1 utility by $230.74. This is a particular failure
  scenario, not a promised Round 2 gain; our own crossing was not hit in Round 1.

Evidence and fixtures: [cheap-item report](../artifacts/a4/cheap-auction-r2/report.md).
No new switch build or live website action was performed.

**Evidence-backed purchase:** crew at the current minimum up to the previously
set 15 cr budget ceiling. It protects dollar revenue even though it does not
create destinations. Confirm whether one is already held before bidding again.

**Optional low-cost growth purchase:** if the team wants additional hardware
despite no demonstrated present bottleneck, one second cable at the current
minimum **only if at most 12 cr**. The earlier snapshot was 11 cr in World 1
and 10 cr elsewhere, not a current price guarantee. This is inexpensive headroom
for a future portfolio with multiple paying backup/transit customers, not a
measured way to improve the present portfolio. It shares our pass failure.
Crew plus cable ceilings total 27 cr per world; do not chase a higher cable
price on this evidence. The evidence-backed alternative is to retain those
12 credits until profitable demand is established.

Do not buy a private interconnect, buffer or memory merely because it is cheap.
A 3 cr private interconnect is conditional on a specific valuable partner's
existing 200 Mb/s link being insufficient and its installation consent. It
does not buy the partner's cross-ring routes. A 5 cr buffer needs observed
burst loss at the chosen switch with acceptable added delay; do not install it
arbitrarily. Memory has no observed failure to repair. These minimum prices
are from the supplied snapshot and must be checked against the live auction.

To reduce Tier-1 use after losing microwave, spend effort on **buying additional
advertised reach from a reachable neighbour**, potentially one with a cross-ring
link, or with onward agreements to its owner. Confirm route coverage and both-
direction settlement costs. Pair genuine backup sales with our retained free
direct access, and add transit customers only when our full cost and export
behavior have been checked. Those agreements can earn points without requiring
us to own the scarce link. Extra capacity alone cannot do so.
