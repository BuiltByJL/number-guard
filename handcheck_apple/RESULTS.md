# Second blind hand check (Apple outputs only): results

Oct 17, 2026. Drafted with Claude (AI); directed by Jayden Ling. The first sample (`handcheck/`) was drawn before the Apple arm ran, and Apple's output style differs, so I drew a second sample of 70 Apple outputs (`ONLY_MODEL=apple-on-device`, 30 labeled errors, 25 correct, 15 format-only, seed 20261019) and had a fresh Claude (Sonnet) sub-agent label it the same way, blind to the gold and the automatic labels.

| automatic (rows) vs blind (columns) | ok | format only | stale kept | corrupted |
|---|---|---|---|---|
| ok | 23 | 2 | 0 | 0 |
| format only | 0 | 15 | 0 | 0 |
| stale kept | 0 | 0 | 19 | 0 |
| corrupted | 0 | 0 | 8 | 3 |

- Value error vs no value error: **70 of 70 agree** (kappa 1.0 on this sample). Four-class: 60 of 70.
- The 10 four-class disagreements are all naming, not numbers:
  - 8 times the automatic label is "corrupted: changed" and the blind label is "stale kept": the output kept the OLD number and lost the corrected one (the correction applied to the wrong number). Both labelers say a wrong number survived. I will describe this as a separate pattern, "kept the old number, dropped the new one", in the report.
  - 2 times the automatic label is "ok" and the blind label is "format only": "pm" gained by a corrected time (hc-016) and "555 0165" written "555-0165" (hc-042). Values are right in both.
- Blind-labeler notes on ambiguity: "correction" and "I mean" can be plain words, not cues (hc-006, hc-048); "4/10" read as April 10th.
- No labeler change followed. Same limits as the first check: one AI labeler, stratified sample.
