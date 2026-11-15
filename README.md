# "6.5, No Wait, 6.75": AI Dictation Cleanup Keeps the Number You Took Back

You say "6.5, no wait, 6.75." The small AI model that tidies up your dictation hands back 6.5.

This study tested four small on-device models on 600 dictated sentences, with its predictions locked before the first run. The models rarely mangled a number on their own (1.8% of outputs where the speaker had not corrected a number). But they often ignored a spoken correction: that was 667 of 832 number errors. A simple number-checking rule caught only some of them.

Drafted with Claude (AI); directed by Jayden Ling. Status: public (Nov 14, 2026); read and approved by Jayden Ling, Nov 14, 2026.
Draft dated Oct 17, 2026.

The cleanup prompt and the number rule tested here were taken from Verbaline, Jayden Ling's public dictation app.

## What we found
- We ran 720 invented dictation sentences (600 used for results) through four small models: Apple's on-device model, qwen3:8b, gemma4:e2b and gemma4:e4b. On their own, the models rarely damaged a number: 64 of 3,600 outputs (1.8%) when the speaker had not corrected a number, and 13 of 1,920 (0.7%) with no correction or cue word at all. "Number error" means a changed number value; it does not see a changed month, AM to PM, or a lost word like "million" (see `writeup/REPORT.md`, "What the label cannot see").
- The common failure was a different one: the model **ignored a spoken correction**. "6.5, no wait, 6.75" came back with the old number still in it. That was 667 of 832 number errors.
- Verbaline's guard caught about 71% of truly corrupted numbers written in digits and 41% of those written as words. It was not built to catch a number that was kept when it should have been replaced: it missed 604 of those 667. It also wrongly rejects about 81% of harmless rewrites overall (95% for digit-to-word rewrites like "3" to "three"; see `writeup/REPORT.md`, "Results", Figure 3 and item 4 "False alarms").
- An exploratory follow-up (not pre-registered, saved outputs only) shows a small rule change could catch 655 of the 667 ignored corrections, but it wrongly rejects 2% of good outputs (16.9% of good outputs in sentences where a number was corrected) and was tested only on invented text.
- Two secondary models had fewer errors (gemma4:12b: 3% of outputs wrong; gemma4:e2b: 22%). We did not verify model sizes or settings, so this does not show that size is the cause.
- The sentences are invented and typed, not real speech, and a quarter of them contain a corrected number. So these are not real-world error rates, and real-world rates are unknown.

Read `writeup/REPORT.md` for the full write-up (with four charts in `figures/`), `PREREG.md` for the predictions written down before running any model (5 of 8 hit), and the credit line near the top for who did what.

## How it was done
- `src/make_dataset.py` makes the test sentences, so the correct numbers are known in advance. The result is `data/processed/dataset.jsonl`.
- `src/checkers.py` holds the number checkers: two simple baselines, a hand-made port (a rewritten copy) of the number part of Verbaline's guard, and a version that also reads spelled-out numbers.
- `src/run_ollama.py` and `apple/apple_cleanup.swift` run the models with Verbaline's own cleanup prompt. `src/analyze.py`, `src/inject.py`, `src/key_tables.py` and `src/score_predictions.py` score the results.
- A second AI did two blind checks (`handcheck/`, `handcheck_apple/`), and its labels were compared with the automatic ones. On four classes of outcome, 145 of 150 and 60 of 70 agree. On the yes/no call of whether a number is wrong, 148 of 150 and 70 of 70 agree. This is an AI checking an AI, not a human check.
- Tests: `python3 -m pytest tests`.

## Privacy
No real dictation or personal data is used. Every sentence is invented, and phone numbers use the fictional 555-01xx range.

## Limits
The text is invented, not speech. Only the number part of the guard was tested, as ported by hand. Everything ran on one Mac. One AI labeler did the hand checks. The literature search was short, so "has not been measured before" is unproven (`writeup/LITERATURE.md`).

## History note

This public repo starts with a single commit, so its history cannot show when `PREREG.md` was written. The private
working repo records it (times from the author's own computer clock, US Eastern, no outside timestamp): draft
pre-registration committed 8:03 pm, pre-registration locked 8:11 pm, first model run (development set) 8:18 pm, all on
October 16, 2026. To check that the predictions were not changed afterward, run
`sed -n 8,40p PREREG.md | shasum -a 256`; it should print a hash starting `30d0a1df`. That hash matches the locked file
in the private repo.
