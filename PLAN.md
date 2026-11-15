# PLAN: Number Guard

Drafted with Claude (AI); directed by Jayden Ling. Status: public (Nov 14, 2026); read and approved by Jayden Ling, Nov 14, 2026. Drafted Oct 16, 2026 (Jayden's decision: start now, finish in October).
This replaces an earlier draft plan that proposed starting on Nov 2. The research calls are made by the Claude session doing the work and were logged in a private work log (not in this public copy); who did what is summed up in the credit line at the end of `PREREG.md`.

## 1. Question
How often do small on-device language models **change, drop, add or reorder numbers** when they clean up dictated text, and how many of those errors does a simple digit rule catch?
The useful part is *which errors get through the rule*, more than the headline error rate.

## 2. Honest limits up front
- The rule being tested is the number part of the "number guard" in Jayden's public app Verbaline. We test a port of it, not the app.
- The test sentences are **invented** (synthetic) text that imitates dictation. They are not real speech, and the speech-recognition step is skipped. Jayden's real dictation log is never used (hard privacy rule).
- I expect the guard to catch most digit errors, since that is what it was built for. A short, honest result ("rare errors, the guard catches most, here is exactly what slips through") is fine.
- Literature check (`writeup/LITERATURE.md`): I found nothing that measures this exactly. UNVERIFIED that nothing exists.

## 3. Four parts
**A. Checkers (no model needed).** Two baselines, a port of Verbaline's number guard (G), and a word-aware version of G (W) that also sees numbers spelled as words. `src/checkers.py`, 45 tests.
- B1 strict: output has exactly the same digit strings as the input. B2 lenient: output has no digit string that is not in the input (drops allowed).
- G: nothing new, same order, a number may vanish only if a spoken-correction cue ("actually", "no wait", "I mean"...) appears anywhere, and then the last number spoken must survive.
- G is **frozen** (code and tests) before any model run. Any change after that is a logged deviation.

**B. Injected-error test (no model needed).** Take the gold cleaned text of each test item and corrupt its numbers in known ways (change one digit, swap two digits, drop one number, add one, reorder two, replace a number with its spelled form, drop the "k" in "450k", etc.). Run every checker. This measures each checker's catch rate by error type on a fixed, known error mix, so the result does not depend on how often real models slip.

**C. Model runs.** Each model cleans each item twice: with Verbaline's real prompt (instructions plus 9 worked examples) and with the instructions only. Settings: temperature 0, seed 1, thinking off, Ollama defaults, Verbaline's output cap. Models on the Mac (free now):
| Model | How | Note |
|---|---|---|
| Apple on-device model | `apple/apple_cleanup` (Swift, FoundationModels) | the model Verbaline really uses |
| qwen3:8b | Ollama, Mac | |
| gemma4:e2b | Ollama, Mac | smallest |
| gemma4:e4b | Ollama, Mac | |
Secondary, only if time: gemma4:12b, qwen3:14b (not "small"; for a size comparison); llama3.2 on the PC after Oct 18.
Calls: pilot = 120 dev items x 4 models x 2 conditions = 960. Main = 600 test items x 4 x 2 = 4,800. Estimated 3 to 5 hours on the Mac (UNVERIFIED speeds; the Apple model took about 1.1 s per call in a 12-call smoke test on invented sentences).

**D. Blind hand check.** A separate Claude sub-agent, shown only the input and the model output (never the gold or any automatic label), labels about 150 outputs for "did any number change". We report agreement with the automatic labeler and read every disagreement. **Deviation from the draft plan:** the draft had Jayden label 100 by hand; Jayden may still spot-check a few (his call). Logged.

## 4. Data
Synthetic generator `src/make_dataset.py` (seeded). 720 items: 120 dev (used to debug the harness and the labeler) and 600 test. Nine categories (rate, money, date, time, phone/ID, quantity, percent, ordinal, list) crossed with: spoken correction (none / number corrected / other word corrected / a cue word with no correction), spelled-out numbers or digits, with or without fillers. The correct numbers are known by construction, and a second, independent number extractor is checked against them in the tests.

## 5. Labels and metrics
- **Truth label** (per output): compare the numbers in the output (digits and number words, value level) with the gold numbers: none / changed / dropped / added / reordered. Format-only changes ("$450k" to "$450,000", "6.5%" to "6.5 percent", digits to words) are recorded separately and are not value errors.
- **Primary outcome 1:** value-error rate per model x condition, with 95% Wilson intervals.
- **Primary outcome 2:** for each checker, caught errors, missed errors (corrupted output delivered) and false alarms (good output rejected), overall and by stratum.
- **Secondary:** by category, spelled vs digits, correction type; format-only changes; unusable outputs (error or empty); paired comparison of G vs B1/B2 and W vs G on the same outputs (exact McNemar test). Everything is exploratory beyond the predictions in `PREREG.md`.

## 6. Steps and dates (today Fri Oct 16)
| When | What | Needs |
|---|---|---|
| Oct 16 | repo, literature check, checkers, Apple harness, dataset generator | done or in progress |
| Oct 17 | injected-error test (Part B); `PREREG.md` drafted and locked **before any model run** | nothing gated |
| Oct 17 to 18 | pilot: dev items, 4 models x 2 conditions (Mac) | PREREG locked, run approved |
| Oct 19 to 24 | main runs (test split), analysis on the fly | GO per run |
| Oct 24 to 26 | blind hand check, error analysis | |
| Oct 26 to 28 | draft write-up (private); one Opus pass on public text only if Jayden says to publish | |
Going public, any post and any message to a person stay Jayden's own decision. No one is contacted until there is a result.

## 7. What "done" means
1. Every number in the write-up traces to a file in the repo and a command that regenerates it.
2. Jayden can explain the guard line by line (a walkthrough, about 30 minutes, is part of done; I write the script for it).
3. Repo has an honest README with the AI-use line.

## 8. Risks
- Models may almost never corrupt numbers on easy invented sentences, leaving few errors to evaluate. Part B (injected errors) and the hard strata (corrections, spelled numbers, cue words) are there for this reason.
- Synthetic text is cleaner than real dictation. State it.
- Spelled-number reading ("one" as a pronoun, "second" as a list word) is a heuristic; the blind hand check tests it.
- Authorship: Verbaline and its guard were written with Claude. The project's claim is about *measuring* it, with Jayden directing and verifying.
