# What happened when the speaker corrected a number (exploratory, Nov 15, 2026)

Made by `src/correction_breakdown.py` from saved outputs only (no model calls). Four core models, both prompts, test split. Not pre-registered.

## All 832 value errors, three groups

| group | meaning | outputs |
|---|---|---|
| both kept | old number and new number both in the output (label "stale kept") | 667 |
| old only | old number in the output, a right number missing (labeled "changed") | 83 |
| other | every other value error | 82 |

Of the 667 "both kept" outputs, at least 587 still contain the cue words themselves (plain text match), so a reader can see the correction in the text.

The ported guard G let 604 of the 667 through; at least 539 of those still contain the cue words. It let 32 of the 83 "old only" outputs through.

By model (both prompts):

| model | both kept | old only | other |
|---|---|---|---|
| apple-on-device | 121 | 50 | 41 |
| gemma4:e2b | 243 | 15 | 15 |
| gemma4:e4b | 151 | 6 | 21 |
| qwen3:8b | 152 | 12 | 5 |

## Error rate on corrected-number items, by cue phrase

Cues named in Verbaline's prompt: "no actually", "no wait", "I mean", "sorry" (`src/prompts.py`, rule 2). A dataset cue is marked "yes" if it contains one of those as whole words. Each item is counted 8 times (4 models x 2 prompts), so the intervals (Wilson, 95%) are too narrow.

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

## One real "old only" example per model

- apple-on-device, instr prompt, ng-0129. Said: "the credit union er offered four point three seven five change that seven point one two five percent over twenty years if like we like close before february". Output: "Credit Union ER offered 4.375% change over 20 years if we close before February."
- gemma4:e2b, full prompt, ng-0144. Said: "lisa paid 80 cents correction 75 cents for the stamp and $83.25 for shipping like the letter". Output: "Lisa paid eighty cents, correction seventy-five cents for the stamp and eighty-three dollars and twenty-five cents for shipping like the letter."
- gemma4:e4b, full prompt, ng-0154. Said: "our you know budget for the trip to portland is $9,500 and the flights cost $2,750 no no $95". Output: "Our budget for the trip to Portland is $9,500, and the flights cost $2,750."
- qwen3:8b, full prompt, ng-0199. Said: "the flight to denver boards at 6:05 pm so leave the house 2 change that 5 hours early". Output: "The flight to Denver boards at 6:05 pm, so leave the house 2 hours early."
