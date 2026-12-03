# Round 6 selected switch program

Ready for manual upload: `switch.wasm` (267,667 bytes).
SHA-256: `a981db24a1ba6411ba8f965fafe1e12a13f832b415fc15b866a3734593e0a689`.

The selected build adds announcement-based border filtering and selective
admission of our own loss-making outgoing Tier-1 Web/Video traffic. It retains
the usual routing policy, failover, probes, priority queues and bounded logging.
It uses eight stages without recirculation. Dumping, blackholing and throttling
are not enabled.

Validation: 189 valid simulations, 17 passing replay audits, 13 program tests
in both profiles, and 7 compiled-WASM tests on the exact selected bytes.
The exact final bytes were used in 49 simulations. No false declarations,
persistent loops or customer TTL drops appeared in the audits; link recovery
checks remained within 500 ms. The largest team log was 19,416 bytes.

- [Detailed comparisons and model limitations](r6/report.md)
- [Release manifest and source hashes](r6/release.json)
- [Validation summary](r6/validation-summary.json)
- [Manual agreement actions and cutoff checklist](../../summaries/round6-submission.md)

Practice-world gains are not live score predictions. The real Round 5 incoming
traffic and opponent routes differ materially from the model. Restoring the
three missing sector peerings remains the highest-priority manual action.

Website upload, dry-run acceptance and agreement signatures are still required.
The previous packaged artifact is preserved locally as `r6/rollback.wasm`;
the filter-only alternative is `r6/safe.wasm`.
