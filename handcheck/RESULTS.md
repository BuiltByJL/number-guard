# Blind hand check: results

Oct 16, 2026. Drafted with Claude (AI); directed by Jayden Ling. Sample drawn by `src/handcheck_sample.py` (seed 20261018): 150 outputs across the three models and both prompts, 50 the automatic labeler calls errors, 70 correct, 30 format-only. A separate Claude (Sonnet) sub-agent saw only the dictated text and the model output (no gold, no automatic label, key kept outside the repo until it finished) and wrote `blind_labels.jsonl`. Deviation from the draft plan, which had Jayden label by hand; logged in PREREG. This is a second AI reading, not a human check. The sample is stratified, so the agreement numbers do not describe the whole run.

| automatic label (rows) vs blind label (columns) | ok | format only | stale kept | corrupted |
|---|---|---|---|---|
| ok | 69 | 0 | 1 | 0 |
| format only | 0 | 30 | 0 | 0 |
| stale kept | 0 | 0 | 45 | 0 |
| corrupted (changed, dropped, added) | 1 | 0 | 3 | 1 |

- Four-class agreement 145 of 150. Value error vs no value error: 148 of 150, Cohen's kappa 0.97 (computed on this stratified sample).
- All 5 disagreements read:
  - hc-045, hc-051: the output kept the old number and lost the corrected one. Automatic: "changed"; blind: "stale kept". Both mean a wrong number survived; this is a naming convention, not a disagreement about the numbers.
  - hc-046, hc-120, hc-139: all contain the cue "never mind" in an item built as "cue word, no correction". The blind labeler itself found these ambiguous ("never mind the fifteenth" reads as a retraction). This confirms the dataset flaw logged in PREREG; it is not a labeler bug.
- No labeler bug found in this sample; no labeler change made after the hand check.
- Limits: one AI labeler, same model family as the drafter; a human check of a few items (Jayden's choice) would be stronger.
