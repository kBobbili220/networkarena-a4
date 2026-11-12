# A4 logging build — focused validation

Custom log_write calls are not mandatory. Handout Section 9 requires evidence from replays and statements for the five-page final report; these diagnostics support that work.

Artifact: `switch.wasm` (246,582 bytes), build `a4-reliable-log-v2`.
SHA-256: `6041bad71e6a4afafe71f439ccd2f096ba135f0437d6099e77eff14977a21678`.

Normal and landslide runs were compared with the previous release. Every AS’s complete statement was identical before and after adding logging. Four native WASM pipeline tests and twelve program unit tests passed, including logging content, queue-loss aggregation, and bounded budgets.

| Run | Utility before and after | Log size |
|---|---:|---:|
| normal | $-36.99 | 8,617 bytes |
| landslide | $-206.73 | 17,857 bytes |

Both runs logged from all four switches, remained under 64 KiB, and passed replay checks for false link declarations, persistent customer revisits, and customer TTL drops.

Log contents: BOOT/CONNECTIVITY/PORT configuration; LINK_STATE failures and recovery; FIB_UPDATE/FIB_CHANGE forwarding changes; HEALTH counters; and QUEUE_LOSS summaries. Actual utility, company delivery quality, and settlement payments must still be read from host statements.

Examples: [normal log](logging/normal-after.log), [landslide log](logging/landslide-after.log). The exhaustive matrix remains optional and was not run for this logging-only release.

Upload the new switch.wasm manually to see these logs in the website dry run. R34 prohibits website automation.
