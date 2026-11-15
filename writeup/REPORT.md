# Do small AI models change your numbers when they clean up dictation? A test of Verbaline's number guard

Drafted with Claude (AI); directed by Jayden Ling. Status: public (Nov 14, 2026); read and approved by Jayden Ling, Nov 14, 2026.
Oct 17, 2026. Every number below comes from a file in this repo (see "Reproduce"). Made public Nov 14, 2026.

AI tools used: Claude (Anthropic), Opus and Sonnet models. Claude designed the study, wrote the code, ran the models and the analysis, and drafted this text; separate Claude (Sonnet) helpers built the dataset generator and the Apple test harness and did the blind label checks. The exact Claude version numbers were not recorded (UNVERIFIED). A private work log records each step. The models under test are not helpers: Apple's on-device model (macOS 26.6.2; its model version is not exposed), and through Ollama qwen3:8b (500a1f067a9f), gemma4:e2b (45d11505b91d), gemma4:e4b (eb2177adf764), gemma4:12b (c7597fc90b86) and qwen3:14b (bdbd181c33f2). Ollama reports the Apache License 2.0 for all five Ollama models (`ollama show --license`, checked offline Nov 15, 2026). The upstream model cards and Apple's terms for publishing its model's outputs were not checked (UNVERIFIED).

No teacher, mentor or other adult helped with this work; all help came from the AI tools named above.

## Abstract
**Objective.** Small AI models that run on the device itself now tidy up dictated text. We asked whether they change, drop, add or reorder numbers, and how many of those errors the number part of the Verbaline dictation app's "number guard" catches.
**Data and methods.** 720 invented dictation sentences (600 used for results), each with its right numbers known in advance (`data/processed/dataset.jsonl`, 357 KB, MIT licence). Four core models (Apple's on-device model on macOS 26.6.2; qwen3:8b, gemma4:e2b and gemma4:e4b through Ollama), two prompts, temperature 0, 4,800 calls. The predictions were locked before any study run; only a 12-call smoke test on 6 non-study sentences came first.
**Findings.** When the speaker did not correct a number, 64 of 3,600 outputs (1.8%) had a number error. When the speaker did correct one, the models often failed to apply it: of 832 number errors, 667 kept both the old and the new number, and 83 kept the old number while losing a number that should have stayed. The error rate on corrected-number sentences depended on the correction words: 32% to 91% by cue phrase, 46% for the cues Verbaline's prompt names and 70% for the others. The guard caught 71% (95% CI 61 to 79) of corrupted numbers in digits and 41% (31 to 53) in words, let 604 of the 667 both-kept outputs through, and wrongly rejected 389 of 3,968 good outputs (9.8%).
**What is new.** The closest work we read measures disfluency removal by language models (Teleki et al., 2025, arXiv 2509.20321) or number normalization inside speech systems (Antonova et al., 2022, arXiv 2208.00064). Neither measures whether an AI cleanup keeps the number the speaker meant. Our search was short, so "new" is UNVERIFIED (`writeup/LITERATURE.md`).
**Practical use.** For developers of dictation apps with an on-device cleanup model: keep a digit guard for changed numbers, but it does not stop un-applied corrections. An exploratory rule change caught 655 of 667 at a cost of 2.0% good outputs rejected (16.9% in sentences with a corrected number), tested only on invented text.

## Who this is for
Developers of dictation apps that send the user's words to a small on-device AI model for cleanup (Verbaline's developer first). The decision it informs: whether a number check is enough, and which check to use. To use it you need the app's cleanup prompt, its guard code and a few hours of model calls on one Mac; rerun it when the prompt or the model changes.

## The short version
- We tested whether small language models that run on the device itself (on-device models) damage numbers when they clean up dictated text, and how well the "number guard" from the Verbaline dictation app catches it. The test set is 720 invented dictation sentences (600 used for results), each with its right numbers known in advance.
- **Models rarely corrupted a number on their own.** In outputs where the speaker did not correct a number, 64 of 3,600 (1.8%) had a number error (four core models, both prompts). In sentences with no correction and no cue word at all, it was 13 of 1,920 (0.7%), and 2 of 1,536 (0.1%) for plain digits. "Number error" here has a narrow meaning; see "Labels" below for what it cannot see.
- **The big problem is a different one: models often ignore a spoken correction.** In 667 of the 832 number errors across four small models, the output kept both the old and the new number, usually with the correction words still in the text; in 83 more it kept the old number and lost a number that should have stayed (see "What an un-applied correction looked like" below). In sentences where a number was corrected, the small models got the number wrong 44% to 91% of the time. The guard was not built to catch this: it rejected only 63 of the 667, as a side effect, and let the other 604 through.
- **The guard partly does what it was built to do.** It caught about 71% of truly corrupted numbers written in digits. It caught 41% of corrupted numbers written as words, because it only reads digits. It also rejected about 95% of harmless rewrites such as "3" to "three", so it throws away a lot of good output.
- **The two secondary models made fewer errors.** gemma4:12b had a number error in 3.0% of outputs (full prompt), versus 21.7% for gemma4:e2b. We did not verify the models' sizes, designs or settings, so this does not show that size is the cause.
- Biggest limit: the sentences are invented and typed, not real speech, and a quarter of them contain a corrected number. So the headline error rates are not the rates a real user would see; real-world rates are unknown.

## What was tested
**Verbaline** is a Mac dictation app. It sends the text to an on-device AI to remove "um"s, apply spoken corrections and format lists. Its **number guard** reads the numbers written in digits in both the original and the AI's answer. It rejects the answer if a number was added, changed, reordered, or dropped without a spoken correction, and then falls back to plain cleanup. The cleanup prompt and the number rule tested here were both taken from Verbaline. This study ports (rewrites by hand) only the number part of that guard, from code read in the public repo on Oct 16, 2026.

**Data.** 720 synthetic (invented) sentences made by `src/make_dataset.py`, which is seeded (its random choices are fixed, so it makes the same sentences every time). There are nine kinds: rates, money, dates, times, phone and ID numbers, quantities, percents, ordinals (first, second, and so on) and spoken lists. Some have a spoken correction of a number, some a correction of a different word, some a cue word like "actually" that is not a correction, and some have numbers spelled out. The correct numbers come from how each sentence was built. A separate number reader agrees with them on all 720, but only after we fixed 12 mismatches, so that agreement is not an independent test. 120 items were used only for debugging; results use the other 600. The file is `data/processed/dataset.jsonl` (720 lines, 357 KB), public at https://github.com/JLFinance25/number-guard/blob/main/data/processed/dataset.jsonl under this repo's MIT licence. No outside data was used.

**Models and prompts.** Four core models: Apple's on-device model (the one Verbaline uses) and three models run through Ollama, a tool for running open models on your own computer (qwen3:8b, gemma4:e2b, gemma4:e4b). Each got two prompts: Verbaline's real one (instructions plus 9 worked examples) and the instructions alone. Temperature was 0, a setting that makes the model pick its most likely word every time instead of varying. 4,800 calls. Secondary, outside our predictions: gemma4:12b and qwen3:14b (2,400 calls). All ran on one Mac.

**Checkers compared.** B1: the same digit strings go in and come out. B2: no digit string appears that was not said. G: the port of Verbaline's number guard. W: G plus number words (our idea, not Verbaline's).

**Labels.** An output has a "value error" if its numbers (digits and words, compared by value) differ from the right ones. Rewrites that keep the value ("6/5" to "June 5th", "$450k" to "$450,000", "3" to "three") count as format changes, not errors. Errors are split into "stale kept" (the old number from a correction survived) and "corrupted" (a number was changed, dropped or added).

**What the label cannot see.** The label compares only the numbers themselves: the list of number values in the output against the right list. Words around a number are not part of it (`data/processed/SCHEMA.md`). So a changed month ("March 5" to "April 5"), AM changed to PM ("9 AM" to "9 PM") and a lost scale word ("2.5 million dollars" to "2.5 dollars") all count as no error. We confirmed this by running the labeler on those three examples (Nov 14, 2026). It also does not check which thing a number belongs to. Nobody checked these cases separately in the model outputs, so the real rate of meaning-changing errors may be higher than the rates below.

**Checks on the labels.** A second Claude read outputs blind: it saw only the sentence and the output. First, 150 outputs: 145 agree on four classes and 148 on error vs no error (kappa 0.97; kappa is an agreement score that discounts matches that could happen by luck). Then 70 Apple outputs: 70 of 70 agree on error vs no error. Most disagreements were about naming ("changed" vs "stale kept") or the ambiguous cue "never mind". This is an AI checking an AI, not a human check.

## Results
Test split, 600 items per model and prompt. G = the ported number guard. "False alarm" = an output with correct numbers that G rejects. "95% CI" is the confidence interval: the range the true rate likely falls in, given this sample size. It is a Wilson score interval (`src/analyze.py`, `wilson`), over n = 600 outputs per row; it covers sampling of items only, not other prompts or settings.

| model | prompt | value errors | rate (95% CI) | stale kept | corrupted | G caught | G missed | G false alarms |
|---|---|---|---|---|---|---|---|---|
| Apple on-device | full | 97/600 | 16.2% (13.4 to 19.3) | 70 | 27 | 32 | 65 | 50 (9.9%) |
| Apple on-device | instructions | 115/600 | 19.2% (16.2 to 22.5) | 51 | 64 | 47 | 68 | 52 (10.7%) |
| gemma4:e2b | full | 130/600 | 21.7% (18.6 to 25.1) | 113 | 17 | 21 | 109 | 88 (18.7%) |
| gemma4:e2b | instructions | 143/600 | 23.8% (20.6 to 27.4) | 130 | 13 | 29 | 114 | 92 (20.1%) |
| gemma4:e4b | full | 76/600 | 12.7% (10.2 to 15.6) | 61 | 15 | 9 | 67 | 41 (7.8%) |
| gemma4:e4b | instructions | 102/600 | 17.0% (14.2 to 20.2) | 90 | 12 | 10 | 92 | 48 (9.6%) |
| qwen3:8b | full | 71/600 | 11.8% (9.5 to 14.7) | 65 | 6 | 4 | 67 | 10 (1.9%) |
| qwen3:8b | instructions | 98/600 | 16.3% (13.6 to 19.5) | 87 | 11 | 6 | 92 | 8 (1.6%) |
| *secondary* gemma4:12b | full | 18/600 | 3.0% (1.9 to 4.7) | 4 | 14 | 10 | 8 | 68 (11.7%) |
| *secondary* gemma4:12b | instructions | 31/600 | 5.2% (3.7 to 7.2) | 8 | 23 | 20 | 11 | 78 (13.7%) |
| *secondary* qwen3:14b | full | 47/600 | 7.8% (5.9 to 10.3) | 35 | 12 | 7 | 40 | 18 (3.3%) |
| *secondary* qwen3:14b | instructions | 57/600 | 9.5% (7.4 to 12.1) | 39 | 18 | 10 | 47 | 17 (3.1%) |

These rates are for this dataset, where 25% of items contain a corrected number. They are not real-world error rates.

![Bar chart. For each model, the share of outputs with a wrong number when the speaker corrected a number (44% to 83% for the four core models, 5% and 29% for the two larger secondary models) versus everything else (0.4% to 2.4%).](../figures/fig1_where_errors_are.png)

![Stacked bars for each model and prompt: most wrong outputs are an old number kept after a correction (orange); only a smaller part are numbers changed, dropped or added (blue). Apple with instructions only is the exception.](../figures/fig2_error_kinds.png)

![Two panels. Left: Verbaline's rule rejects 71% of changed digit numbers, 41% of changed number words, and 9% of outputs that kept an old number; the word-aware rule rejects 72%, 82% and 0%. Right: Verbaline's rule wrongly rejects 81% of harmless rewrites (95% for digit-to-word rewrites alone) and 0.2% of untouched outputs; the word-aware rule rejects 5% and 0%.](../figures/fig3_guard_catches.png)

![Lines of error rate for the named model variants, in the order of their names, within the gemma4 family (21.7%, 12.7%, 3.0%) and the qwen3 family (11.8%, 7.8%), with 95% intervals. Sizes were not verified, so this is not a size effect.](../figures/fig4_by_model_variant.png)

Figure 4 orders the models by their names only. Ollama's download sizes do not follow that order (gemma4:e2b 7.5 GB, gemma4:e4b 9.5 GB, gemma4:12b 7.7 GB; `data/processed/runs/MODEL_IDS.txt`, `data/processed/runs_secondary_MODEL_IDS.txt`), and download size is not parameter count either. So the chart shows differences between named variants, not an effect of size.

**In real units.** Per 100 dictated sentences in which the speaker corrected a number, the four core models had a number error in 44 to 83 (full prompt) and 63 to 91 (instructions only). Of the 667 outputs that kept both the old and the new number, 604 passed the guard and would reach the user; at least 539 of those 604 still show the correction words.

**1. Where the errors are.** By what the speaker did, for the four core models (full prompt): no correction 0% to 1.2%; a cue word but no correction 1.7% to 4.2% (2.5% for Apple); a different word corrected 0% to 5.6%; **a number corrected 44% to 83%**. With instructions only, the corrected-number rate was 63% to 91%. The instruction-only prompt was worse than the full prompt for all four core models (prediction C-3). Within the gemma4 family, the error rate went from 21.7% (gemma4:e2b) to 12.7% (gemma4:e4b) to 3.0% (gemma4:12b), full prompt. We did not check these models' parameter counts (a measure of their size), designs or settings, so we only compare them by name and do not claim that size causes the difference.

**2. What the guard catches.** For corrupted numbers (not stale kept), over all core outputs: G rejected 70.7% (65 of 92; 95% Wilson CI 60.7 to 79.0) of the errors in digit-form items and 41.1% (30 of 73; 30.5 to 52.6) of those in items with spelled numbers. Over all 3,968 good core outputs, G wrongly rejected 389 (9.8%; 8.9 to 10.8). These intervals treat outputs as independent; the same items appear under several models, so they are somewhat too narrow. W rejected 71.7% and 82.2%. Of the 667 stale-kept errors, G rejected only 63 and W only 2. When nothing is changed, dropped or reordered, a "did the numbers change" rule has nothing to see.

**3. A built-in blind spot (no model needed).** On injected errors (each test sentence's right answer, corrupted in known ways), G rejected 480 of 480 changed digits, 412 of 413 swapped digits, 599 of 600 added numbers and 11 of 11 dropped "k"s. In both misses the injected number happened to equal the number the speaker had corrected away, so it was in the spoken text (`injected_rows_test.csv`, items ng-0530 and ng-0159). But if the speaker's text contains a correction cue word anywhere ("actually", "I mean", "make that"), G accepted 100% of injected drops of a number other than the last one. In the model runs this showed up as 23 accepted errors in 960 outputs on items with a cue but no real correction. Dropping the ambiguous "never mind" items leaves 3 of those 23.

**4. False alarms.** G rejects 95% of outputs where a model wrote a digit as a word ("3" to "three") and 100% where it wrote a word as a digit. Apple and the two gemma4 models do this a lot, which is why their false-alarm rates are 8% to 20%. qwen3:8b does it rarely (under 2%). In Verbaline a rejection means falling back to plain cleanup, so these are lost AI cleanups, not wrong text. We did not score that fallback text. For an ignored correction, the plain cleanup may still hold the old number, so a rejection does not prove the user got the right number. G also rejected 6 outputs with no format change, because a model wrote a list on one line ("1. ... 2. ...") and the guard counts those markers as numbers.

**5. A simple fix does not work.** We tried the rule "a correction cue is in the text but no number was removed". It rejects all 667 stale-kept errors, but it also rejects 99% of good outputs on items that have a cue and no corrected number. Telling a real correction apart from the word "actually" takes understanding the sentence, which is the thing the models are failing at.

## Added Nov 15, 2026 after an outside review (exploratory, saved outputs only)
These two breakdowns were made after the results above, from the saved outputs, by `src/correction_breakdown.py` (output: `data/processed/results_exploratory/correction_breakdown.md`). They were not pre-registered and no model was called.

**What an un-applied correction looked like.** The 832 value errors (four core models, both prompts) fall into three groups:
- **Both kept, 667.** The old number and the new number are both in the output (the "stale kept" label). In at least 587 of them the correction words are still in the text too (plain text match, so this may undercount). Example, qwen3:8b, full prompt, item ng-0125: said "contractor estimates $6,750 no no $495 for the kitchen"; output "...estimates $6,750. No, no, $495 for the kitchen...". The model left the correction in instead of applying it.
- **Old only, 83.** The old number is in the output and a number that should have stayed is missing (labeled "changed"; 50 of the 83 are Apple's model). This is the silent swap. Example, gemma4:e4b, full prompt, item ng-0154: said "the flights cost $2,750 no no $95"; output "...the flights cost $2,750." The guard let 32 of these 83 through. A stricter rule (the new number itself missing) gives 75 instead of 83.
- **Other, 82.** All other value errors.

**Which correction words.** Verbaline's prompt names four cues: "no actually", "no wait", "I mean", "sorry" (`src/prompts.py`, rule 2). The dataset uses 13 (`data/processed/SCHEMA.md`). Error rate on corrected-number items, four core models, both prompts. A cue is "named in prompt" if it contains one of the prompt's four as whole words. Each item counts 8 times (4 models x 2 prompts), so the intervals are too narrow.

| cue | named in prompt | items | outputs | wrong number | rate (95% CI) |
|---|---|---|---|---|---|
| or rather | no | 11 | 88 | 80 | 91% (83 to 95) |
| rather | no | 7 | 56 | 47 | 84% (72 to 91) |
| correction | no | 16 | 128 | 106 | 83% (75 to 88) |
| change that | no | 14 | 112 | 89 | 79% (71 to 86) |
| make that | no | 8 | 64 | 46 | 72% (60 to 81) |
| i mean | yes | 14 | 112 | 71 | 63% (54 to 72) |
| actually | no | 9 | 72 | 44 | 61% (50 to 72) |
| wait no | no | 7 | 56 | 34 | 61% (48 to 72) |
| no no | no | 13 | 104 | 62 | 60% (50 to 69) |
| never mind | no | 13 | 104 | 60 | 58% (48 to 67) |
| i meant | no | 15 | 120 | 65 | 54% (45 to 63) |
| no wait | yes | 11 | 88 | 33 | 38% (28 to 48) |
| sorry i meant | yes | 12 | 96 | 31 | 32% (24 to 42) |
| **named in prompt, together** | | 37 | 296 | 135 | 46% (40 to 51) |
| **not named in prompt, together** | | 113 | 904 | 633 | 70% (67 to 73) |

The rate is lowest for cues the prompt names (46%) and highest for cues it does not, such as "or rather" (91%). So the headline error rate depends partly on which cue words the dataset uses. Some items are also odd sentences (for example "25 tiles or rather 52 cabinets").

## Exploratory follow-up: three small changes to the guard (not pre-registered)
After the main results, we asked: what if the guard were changed a little? This used only the saved outputs (no new model calls). It is exploratory, written after the locked predictions, and the original results above are unchanged. Three versions, each a small change to the ported guard (G):
- **G2, read words and allow harmless rewrites.** It reads numbers spelled as words and accepts rewrites that keep the value ("3" to "three", "5" to "5:00", "June 5th" for 6/5).
- **G3, check the cue next to the number.** G lets any number vanish if a correction cue ("no wait", "I mean") appears anywhere in the text. G3 lets a number vanish only if it sits right before a cue and the number right after the cue survives.
- **G4, also require the old number to be gone.** After "old, cue, new", the output must contain the new number and must not contain the old one. This is the only version built to check that a correction was applied. (G and G3 rejected a few ignored corrections as a side effect: 63 and 2 of 667.)

"Right before" and "right after" mean within a number of words. We picked that number (1 word) using the 120 debugging sentences only, and wrote it down (`data/processed/results_exploratory/frozen_windows.json`, committed before the test outputs were scored). Then we scored the test outputs once.

Four core models, both prompts (4,800 outputs):

| rule | changed digits caught | changed words caught | old number kept: caught | good outputs wrongly rejected |
|---|---|---|---|---|
| G (original) | 65 of 92 | 30 of 73 | 63 of 667 | 389 of 3,968 (9.8%) |
| G2 | 66 of 92 | 60 of 73 | 2 of 667 | 6 of 3,968 (0.2%) |
| G3 | 92 of 92 | 73 of 73 | 2 of 667 | 79 of 3,968 (2.0%) |
| G4 | 92 of 92 | 73 of 73 | 655 of 667 | 79 of 3,968 (2.0%) |

The two larger secondary models point the same way: G4 caught 38 of 38, 29 of 29 and 84 of 86, and wrongly rejected 80 of 2,247 good outputs (3.6%), against 181 (8.1%) for G. On the injected errors (no model), G3 and G4 caught every changed digit, dropped number and reordering.

What to make of it, plainly:
- Reading words and allowing harmless rewrites (G2) removes almost all of the wasted rejections (389 down to 6), but does not help with ignored corrections.
- Checking the cue next to the number (G3) fixes the "cue anywhere" blind spot.
- Requiring the old number to be gone (G4) catches nearly every ignored correction (655 of 667). That is the failure the original guard was not built to catch.
- The cost: 79 good outputs wrongly rejected. 73 come from sentences where a number was corrected. That is 73 of the 432 good outputs in that situation (16.9%), far more than the pooled 2.0% suggests. In a recount on Nov 14, 2026 (exploratory), 71 of those 73 involve a number in several parts (42 times like 3:40, 12 dates, 10 phone and ID numbers, 7 lists) and 2 are money. The rule removes only the last part as the "old number", so a correct output that removes the whole old number is rejected. The other 6 come from other situations (all phone and ID numbers). A natural next fix is to treat a multi-part number as one unit. We have not tested that.

Wrongly rejected good outputs, by situation (four core models, both prompts; from `data/processed/results_exploratory/test_core_by_stratum.csv`):

| situation | good outputs | G | G2 | G3 | G4 |
|---|---|---|---|---|---|
| no correction | 1,907 | 232 (12.2%) | 4 (0.2%) | 4 (0.2%) | 4 (0.2%) |
| cue word, no correction | 930 | 79 (8.5%) | 1 (0.1%) | 1 (0.1%) | 1 (0.1%) |
| other word corrected | 699 | 45 (6.4%) | 1 (0.1%) | 1 (0.1%) | 1 (0.1%) |
| number corrected | 432 | 33 (7.6%) | 0 (0%) | 73 (16.9%) | 73 (16.9%) |

**Why not to oversell this.**
1. It is not a fresh test. We had read many test outputs before designing the rules; only the window size was tuned on the debugging sentences.
2. In our invented sentences the correction cue always sits right between the old and the new number. Real speech has more words in between ("6.5, no wait, I meant 6.75 percent"), so 98% is probably optimistic.
3. It was measured on invented text with a hand-made copy of the guard, not on the real app.
4. Changing Verbaline would be Jayden Ling's decision; nothing here changes it.

## Predictions locked before any study run (PREREG.md, Oct 16)
These were written down and saved before any study run. Two things came before the lock: a 12-call smoke test of the Apple model on 6 invented non-study sentences, and the injected-error test, which needs no model (`PREREG.md`, lines 6 and 26). 5 of the 8 predictions (C-1 to C-8) hit and 3 missed.
- **Hit:** C-2 (gemma4:e2b worst of the Ollama models), C-3 (instruction-only prompt worse), C-4 (errors concentrate in corrected and spelled items), C-7 (the word-aware version accepts fewer erroneous model outputs, 175 vs 186 in spelled items, with far fewer false alarms; the pre-registration calls this "delivered errors", but it does not score the fallback text the user would get after a rejection), C-8 (the guard lets some errors through; it let through 674).
- **Missed C-1,** for all four models. The predicted error rates were up to 4%, 6%, 8% and 15%; the real ones were 16%, 12%, 13% and 22% with the full prompt. We did not expect models to ignore corrections so often.
- **Missed C-5.** The prediction was that the guard would catch at least 90% of digit errors. It caught 18% of all value errors in digit items, or 71% counting only corrupted numbers.
- **Missed C-6.** False alarms were 9.8%, not at most 8%.

## What this means for Verbaline (recommendations only)
Nothing here has been changed in the public app, and any change needs Jayden Ling's own yes.
1. The guard is worth keeping for what it targets: changed, added, reordered and dropped digits.
2. It does not protect against the more common failure: a corrected number whose old value the model kept. A different safeguard would be needed; a cheap counting rule does not work (result 5).
3. Counting number words (W) would raise the catch rate for spelled numbers from 41% to 82% and cut false alarms.
4. Treat rewrites like "3" to "three" as safe (convert both sides before comparing), so good cleanups are not thrown away.
5. The guard should ignore inline list markers ("1. ... 2. ...") on any line, not only at line starts.

## Limits and honest caveats
- The sentences are invented and typed, not real speech, so the speech recognizer's own mistakes are not included. Corrections use a limited set of patterns (13 cue phrases), and the error rate differs a lot by cue (32% to 91%; see "Which correction words").
- A quarter of items contain a corrected number, so overall rates are not real-world rates, and real-world rates are unknown (we do not know how often real speakers correct a number). Use the per-situation rates.
- The error label sees only number values, not dates' months, AM/PM, scale words like "million" or which thing a number belongs to (see "What the label cannot see").
- "Errors accepted" counts erroneous model outputs the guard let through. We did not score the full guarded result (model output, or the fallback after a rejection) against plain cleanup, so this study does not show what the user finally sees.
- Only the number part of the guard is tested, as ported by hand. We did not test the real app.
- The Apple model run was stopped by a model-service error on the first try (cause not found) and was run again. The Apple model version is not recorded. The secondary models ran on the Mac, not on the PC that the pre-registration listed.
- The labeler (the code that assigns the labels) had three bugs, which we found after the test run and fixed. They are logged, results from before and after are both kept, and no prediction outcome changed. The cue "never mind" was ambiguous in the items meant to have no correction.
- Literature: We found no study that measures exactly this, but our search was short (about six searches), so "new" is unproven (`LITERATURE.md`).
- Verbaline and its guard were written with Claude's help. Jayden Ling directed this study (who did what: the credit line at the end of `PREREG.md`). Claude (AI) designed the study, wrote the code, ran the analysis and drafted the text.

## Reproduce
`python3 src/make_dataset.py`, `python3 src/run_ollama.py ...` (needs Ollama and the model versions in `data/processed/runs/MODEL_IDS.txt`), `apple/apple_cleanup` (macOS 26), `python3 src/analyze.py`, `python3 src/inject.py`, `python3 src/key_tables.py`, `python3 src/score_predictions.py`. Tests: `python3 -m pytest tests`. Full tables: `data/processed/results/key_tables.md`.
