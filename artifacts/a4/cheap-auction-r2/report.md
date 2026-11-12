# Cheaper hardware: focused Round 2 checks

Twelve local models, seed 100, full-ring kit traffic at mb_scale=0.1, submitted switch.wasm. Normal comparisons preserve actual Round 1 peer sets in Worlds 1 and 3; other ASes use starter programs. These are scenario checks, not forecasts of hidden Round 2 traffic or opponents. No broad matrix or code changes.

| World | Upgrade | Utility change | Tier-1 Mb reduction |
|---|---|---:|---:|
| 1 | cable | $+0.00 | 0.00 |
| 1 | buffer-west | $+0.00 | 0.00 |
| 1 | buffer-east | $+0.00 | 0.00 |
| 1 | private | $+0.00 | 0.00 |
| 3 | cable | $+0.00 | 0.00 |
| 3 | buffer-west | $+0.00 | 0.00 |
| 3 | buffer-east | $+0.00 | 0.00 |
| 3 | private | $+0.00 | 0.00 |

Buffer means exactly one hub gets 25,000 bytes per port, not every switch. Cable adds 100 real Mb/s to our crossing. Private interconnect adds 200 real Mb/s on our west connection to AS 5 (World 1) or AS 29 (World 3). These partner links were already active. Hardware does not add advertisements in these comparisons.

A separate World 1 opposite-pass outage case (our crossing 71–72 and pass-mate 81–82 down 3–7 seconds) gained $230.74 utility when the crew restored only our crossing at 5 seconds. The neighbour remained down until 7 seconds. This measures that specific outage, not guaranteed next-round benefit.

A World 1 paid backup case has AS 5 buy from us (fee $10 + $0.15/Mb, cap $75), with AS 5 privately modeled using our program; AS 5 and 6 crossings fail 3–7 seconds. Increasing our crossing capacity with a cable changed our utility by $0.00. Both cases recorded the same $12.22 backup payment. One backup customer did not create a capacity bottleneck. This comparison alone does not establish the profit of selling backup versus not selling it; it establishes that this extra cable was unnecessary in that fixture.

All twelve runs completed without stopped programs, failed policies/settlements or unsettled routes. Broader provider coverage, additional paying customers and different traffic could change the result; no current evidence establishes profitable demand for the extra capacity.
