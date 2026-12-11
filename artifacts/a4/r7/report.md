# R7 release decision

Selected: retained accepted v7 (`switch.wasm`), SHA-256 `a981db24a1ba6411ba8f965fafe1e12a13f832b415fc15b866a3734593e0a689`.

Candidate code is implemented and compiled at `candidate.wasm`; 13 program tests and 7 compiled-WASM tests passed. It keeps Calls prioritized on scaled Tier-1 ports. It is not promoted because the W1/W3 replay exports are empty and four-world calibrated economic comparisons are incomplete.

Actual W2/W4 replay audits show zero false link declarations, persistent customer revisits and customer TTL drops after excluding ID-0 synthetic packets. W4 failure detection was about 152 ms and restoration detection about 62 ms.

Hardware: installed second cables in W2/W3/W4; W4 repair crew scheduled from R7. The existing program uses these automatically through host capacities and observed restoration.

See [manual decisions](../../../summaries/round7-submission.md) and [release evidence](release.json). No website action was automated.
