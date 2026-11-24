# "No No, $95": Small On-Device AI Models Often Fail to Apply a Spoken Number Correction

You say "the flights cost $2,750, no no, $95." The small AI model that tidies up your dictation often fails to apply that correction. Usually it keeps both numbers and leaves your "no no" in the text, so a careful reader can still see it. Sometimes it quietly hands back "$2,750" alone (a real output from this study: gemma4:e4b, item ng-0154).

This study tested four small on-device models on 600 invented dictation-style sentences, with its predictions locked before any study run (only a 12-call smoke test of the Apple model on 6 non-study sentences came first). The models rarely mangled a number on their own (1.8% of outputs where the speaker had not corrected a number). But they often failed to apply a spoken correction. Of 832 number errors, 667 kept both the old and the new number (at least 587 of them with the correction words still in the text), and 83 kept the old number while losing a number that should have stayed. A simple number-checking rule caught only some of them.

Drafted with Claude (AI); directed by Jayden Ling. Status: public (Nov 14, 2026); read and approved by Jayden Ling, Nov 14, 2026.
Draft dated Oct 17, 2026.

AI tools used: Claude (Anthropic), Opus and Sonnet models. Claude designed the study, wrote the code, ran the models and the analysis, and drafted this text; separate Claude (Sonnet) helpers built the dataset generator and the Apple test harness and did the blind label checks. The exact Claude version numbers were not recorded (UNVERIFIED). A private work log records each step. The models under test are not helpers: Apple's on-device model (macOS 26.6.2; its model version is not exposed), and through Ollama qwen3:8b (500a1f067a9f), gemma4:e2b (45d11505b91d), gemma4:e4b (eb2177adf764), gemma4:12b (c7597fc90b86) and qwen3:14b (bdbd181c33f2). Ollama reports the Apache License 2.0 for all five Ollama models (`ollama show --license`, checked offline Nov 15, 2026). The upstream model cards and Apple's terms for publishing its model's outputs were not checked (UNVERIFIED).

No teacher, mentor or other adult helped with this work; all help came from the AI tools named above.

The cleanup prompt and the number rule tested here were taken from Verbaline, Jayden Ling's public dictation app.

## Abstract
**Objective.** Small AI models that run on the device itself now tidy up dictated text. We asked whether they change, drop, add or reorder numbers, and how many of those errors the number part of the Verbaline dictation app's "number guard" catches.
**Data and methods.** 720 invented dictation sentences (600 used for results), each with its right numbers known in advance (`data/processed/dataset.jsonl`, 357 KB, MIT licence). Four core models (Apple's on-device model on macOS 26.6.2; qwen3:8b, gemma4:e2b and gemma4:e4b through Ollama), two prompts, temperature 0, 4,800 calls. The predictions were locked before any study run; only a 12-call smoke test on 6 non-study sentences came first.
**Findings.** When the speaker did not correct a number, 64 of 3,600 outputs (1.8%) had a number error. When the speaker did correct one, the models often failed to apply it: of 832 number errors, 667 kept both the old and the new number, and 83 kept the old number while losing a number that should have stayed. The error rate on corrected-number sentences depended on the correction words: 32% to 91% by cue phrase, 46% for the cues Verbaline's prompt names and 70% for the others. The guard caught 71% (95% CI 61 to 79) of corrupted numbers in digits and 41% (31 to 53) in words, let 604 of the 667 both-kept outputs through, and wrongly rejected 389 of 3,968 good outputs (9.8%).
**What is new.** The closest work we read measures disfluency removal by language models (Teleki et al., 2025, arXiv 2509.20321) or number normalization inside speech systems (Antonova et al., 2022, arXiv 2208.00064). Neither measures whether an AI cleanup keeps the number the speaker meant. Our search was short, so "new" is UNVERIFIED (`writeup/LITERATURE.md`).
**Practical use.** For developers of dictation apps with an on-device cleanup model: keep a digit guard for changed numbers, but it does not stop un-applied corrections. An exploratory rule change caught 655 of 667 at a cost of 2.0% good outputs rejected (16.9% in sentences with a corrected number), tested only on invented text.

## Who this is for
Developers of dictation apps that send the user's words to a small on-device AI model for cleanup (Verbaline's developer first). The decision it informs: whether a number check is enough, and which check to use. To use it you need the app's cleanup prompt, its guard code and a few hours of model calls on one Mac; rerun it when the prompt or the model changes.

## What we found
- We ran 720 invented dictation sentences (600 used for results) through four small models: Apple's on-device model, qwen3:8b, gemma4:e2b and gemma4:e4b. On their own, the models rarely damaged a number: 64 of 3,600 outputs (1.8%) when the speaker had not corrected a number, and 13 of 1,920 (0.7%) with no correction or cue word at all. "Number error" means a changed number value; it does not see a changed month, AM to PM, or a lost word like "million" (see `writeup/REPORT.md`, "What the label cannot see").
- The common failure was a different one: the model **did not apply a spoken correction**. In 667 of 832 number errors the output kept both the old and the new number, and in at least 587 of those the correction words ("no no", "change that") were still in the text. In 83 more, the output kept the old number and lost a number that should have stayed: the silent swap, which is harder for a reader to spot (50 of the 83 were Apple's model). The other 82 errors were other changes. (`data/processed/results_exploratory/correction_breakdown.md`, added Nov 15, 2026.)
- It depends on the correction words. Verbaline's prompt names four cues ("no actually", "no wait", "I mean", "sorry"). On corrected-number sentences, the error rate was 46% (135 of 296) for the dataset's cues that contain one of those, and 70% (633 of 904) for the other ten, from 32% for "sorry i meant" to 91% for "or rather". So the headline rate depends partly on which cue words we chose.
- Verbaline's guard caught about 71% of truly corrupted numbers written in digits and 41% of those written as words. It was not built to catch a number that was kept when it should have been replaced: it missed 604 of those 667. It also wrongly rejects about 81% of harmless rewrites overall (95% for digit-to-word rewrites like "3" to "three"; see `writeup/REPORT.md`, "Results", Figure 3 and item 4 "False alarms").
- An exploratory follow-up (not pre-registered, saved outputs only) shows a small rule change could catch 655 of the 667 ignored corrections, but it wrongly rejects 2% of good outputs (16.9% of good outputs in sentences where a number was corrected) and was tested only on invented text.
- Two secondary models had fewer errors (gemma4:12b: 3% of outputs wrong; gemma4:e2b: 22%). We did not verify model sizes or settings, so this does not show that size is the cause.
- The sentences are invented and typed, not real speech, and a quarter of them contain a corrected number. So these are not real-world error rates, and real-world rates are unknown.

Read `writeup/REPORT.md` for the full write-up (with four charts in `figures/`), `PREREG.md` for the predictions written down before any study run (5 of 8 hit), and the credit line near the top for who did what.

## How it was done
- `src/make_dataset.py` makes the test sentences, so the correct numbers are known in advance. The result is `data/processed/dataset.jsonl`.
- `src/checkers.py` holds the number checkers: two simple baselines, a hand-made port (a rewritten copy) of the number part of Verbaline's guard, and a version that also reads spelled-out numbers.
- `src/run_ollama.py` and `apple/apple_cleanup.swift` run the models with Verbaline's own cleanup prompt. `src/analyze.py`, `src/inject.py`, `src/key_tables.py` and `src/score_predictions.py` score the results.
- A second AI did two blind checks (`handcheck/`, `handcheck_apple/`), and its labels were compared with the automatic ones. On four classes of outcome, 145 of 150 and 60 of 70 agree. On the yes/no call of whether a number is wrong, 148 of 150 and 70 of 70 agree. This is an AI checking an AI, not a human check.
- Tests: `python3 -m pytest tests`.

## Data
The only dataset is `data/processed/dataset.jsonl`: 720 invented sentences (120 debugging, 600 test), 357 KB, made by `src/make_dataset.py` (seeded, so it is the same every run). Public at https://github.com/JLFinance25/number-guard/blob/main/data/processed/dataset.jsonl under this repo's MIT licence. No outside data was downloaded (`data/raw/SOURCES.md`). Field list: `data/processed/SCHEMA.md`.

## Privacy
No real dictation or personal data is used. Every sentence is invented, and phone numbers use the fictional 555-01xx range.

## Limits
The text is invented, not speech. Only the number part of the guard was tested, as ported by hand. Everything ran on one Mac. One AI labeler did the hand checks. The literature search was short, so "has not been measured before" is unproven (`writeup/LITERATURE.md`).

## History note

This public repo started with a single commit, so its history cannot show when `PREREG.md` was written. The private
working repo records it (times from the author's own computer clock, US Eastern, no outside timestamp): draft
pre-registration committed 8:03 pm, pre-registration locked 8:11 pm, pilot results (development set) committed 8:18 pm,
all on October 16, 2026. A 12-call smoke test of the Apple model on 6 invented non-study sentences ran before the lock
(`PREREG.md`, line 6). To check that the predictions were not changed afterward, run
`sed -n 8,40p PREREG.md | shasum -a 256`; it should print a hash starting `30d0a1df`. That hash matches the locked file
in the private repo.

## Related papers

More pre-registered studies by Jayden Ling are on Zenodo: [all papers](https://zenodo.org/search?q=creators.name%3A%22Ling%2C%20Jayden%22). Flagship: *When do operations-research models beat simple baselines on public data? 38 pre-specified tests*, [doi:10.5281/zenodo.24280952](https://doi.org/10.5281/zenodo.24280952). This repo has no Zenodo record of its own yet. Sibling repos: [number-guard](https://github.com/JLFinance25/number-guard), [phantom-answers](https://github.com/JLFinance25/phantom-answers), [date-label-leak](https://github.com/JLFinance25/date-label-leak), [february-cliff](https://github.com/JLFinance25/february-cliff), [chronology-pairs](https://github.com/JLFinance25/chronology-pairs).
