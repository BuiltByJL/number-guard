# Walkthrough: the number guard, line by line (for Jayden)

Drafted with Claude (AI), Oct 16, 2026; directed by Jayden Ling. Source: Verbaline `src/TextCleaner.swift`, `LLMGuard.check` and `numberSequence` (read Oct 16, 2026). Our Python port is `src/checkers.py`, function `verbaline_guard`. This note covers only the **number part** of the guard.

## The idea in one paragraph
Verbaline sends your dictated text to a small AI model to tidy it up. The model might quietly change "6.5" to "6.75" or drop "30" from "30 years". The guard is a cheap safety net. It pulls every number written in digits out of what you said and out of what the model returned, then checks the model did not invent, drop or shuffle any of them. If the check fails, Verbaline throws the model's answer away and uses its plain rule-based cleanup instead.

## Step 1: find the numbers (`numberSequence`, Python `digit_numbers`)
1. Ignore list markers at the start of a line ("1. ", "2) ", "- "), because turning a spoken list into "1. 2. 3." adds digits that were not numbers you said.
2. Find every run of digits that may include decimals or commas: `6.75`, `1,000`, `555`. A trailing `k`, `m` or `b` is part of the number if no letter follows ("$450k", "2.5M") but not in "3 months".
3. Remove commas and lowercase, so "1,000" becomes "1000" and "450K" becomes "450k".
Result: an ordered list, for example "rate 6.5 to 6.75 over 30 years" gives `["6.5", "6.75", "30"]`.

What this misses on purpose or by accident: numbers spelled as words ("six point five"), and times like 3:30 count as two numbers (3 and 30).

## Step 2: compare (`LLMGuard.check`, Python `_guard_logic`)
Let `spoken` be the list from your text and `written` the list from the model's answer.
1. **Subsequence rule.** Every number in `written` must appear in `spoken`, in the same order (gaps allowed). This catches new numbers ("7" appears from nowhere), changed numbers (6.75 becomes 6.57), reordered numbers, and "450k" becoming "450" (a different token).
2. **Drop rule.** If `written` is shorter than `spoken`, some number vanished. That is allowed only if (a) your text contains a spoken-correction cue anywhere ("actually", "no wait", "I mean", "make that"...), and (b) the **last** number you spoke is still in the answer. So "meet at 2, actually 3" can become "meet at 3", but "meet at 2, actually 3" becoming "meet at 2" is rejected.
3. Otherwise accept.

## Where it can be fooled (these are our hypotheses, tested in the study)
- **Cue anywhere.** The cue only has to appear *somewhere*. "the rate is actually 6.5 percent and the fee is 2 points" has no correction, but a model that drops "2" passes, as long as the last number survives.
- **Spelled-out numbers** are invisible, so "six point five" turning into "six point seven five" passes.
- **Right number, wrong place.** The guard checks the numbers, not what they are attached to. "$450k" moving next to a different noun passes.
- **Format changes look like errors.** "6.5 percent" to "6.5%" is fine, but "three" to "3" or "$450k" to "$450,000" is rejected (a false alarm).

## Questions you should be able to answer after reading this
1. Why does the guard ignore list markers?
2. Why must the *last* number survive a correction?
3. Give an example of a model error the guard catches, one it misses, and one harmless change it wrongly rejects.
4. Why is "3 months" not treated as the number "3m"?
(Answers are in the code comments and in the study results once we have them.)
