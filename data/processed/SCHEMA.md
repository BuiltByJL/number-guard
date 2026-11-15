# Number Guard dataset: schema

File: `data/processed/dataset.jsonl` (one JSON object per line), made by `src/make_dataset.py`
(deterministic, seed 20261016).  Everything is synthetic: invented sentences, common first names
only, fictional phone numbers in the 555-01xx pattern, random invented ids.  No real person's
data (and none of Jayden's dictation log) is used.

Total: 720 items = 120 dev + 600 test.  9 categories x 80 items each.

## How an item is built (why the number lists are trustworthy)

Each item is assembled from a sentence template with slots.  Number slots are filled by number
objects that already know their surface text and canonical value(s); word slots (names, days,
places...) are filled from small word lists.  `raw`, `gold` and every number list are produced from the
same token list.  Nothing is recovered by parsing the finished text.  The generator also checks
that every `gold_surface` string occurs in `gold`, in order.

`raw` = what a speech recognizer might hand over before cleanup: all lowercase, no punctuation
except inside numbers (6.75, 1,200, 3:30, 3/14, $450k, 8%), with fillers and spoken
corrections left in, 8 to 45 words.
`gold` = the correct cleanup: fillers/stutters removed, spoken correction applied (only the final
version kept), sentence case, periods and commas.  Numbers keep exactly the surface form the speaker
used (digits stay digits, words stay words).  Nothing else is paraphrased: every non-filler,
non-superseded word of `raw` is kept in order.  Lists become an intro line ending in a colon, then
`1. ...`, `2. ...` one step per line.

## Fields

| field | type | meaning |
|---|---|---|
| id | str | `ng-0001` ... `ng-0720` (dev items first, then test; shuffled within each split) |
| split | str | `dev` (120) or `test` (600) |
| category | str | rate, money, date, time, phone_id, quantity, percent, ordinal, list (80 each) |
| correction | str | stratum, see below |
| spelled | bool | numbers written as words ("six point five percent") instead of digits |
| fillers | bool | raw contains fillers (um, uh, er, like, you know, basically, kind of, sort of) or stutters ("we we") |
| raw | str | the dictated text before cleanup |
| gold | str | the correct cleaned-up text |
| raw_values | list[str] | every number in `raw`, in order, INCLUDING a superseded one |
| gold_values | list[str] | numbers in `gold`, in order |
| gold_surface | list[str] | number surface strings as they appear in `gold`, in order (see below) |
| superseded_values | list[str] | values of the number the speaker took back; empty unless `correction == "number_corrected"` |
| notes | str | debug info: frame id, correction cue used, what was fixed/swapped |

## Canonical value strings

Plain decimal strings: no commas, no currency or percent symbol, no ordinal suffix, no k/m
multiplier expansion.  A `k`/`m`/`b` suffix stays, lowercase, as part of the value.

- `$1,200` -> `1200`; `6.75%` or `6.75 percent` -> `6.75`; `3rd` -> `3`; `$450k` -> `450k`.
- `2.5 million dollars` -> `2.5` (million and dollars are words, not part of the number).
- Spelled `four hundred fifty thousand dollars` -> `450000`; spelled `six point five` -> `6.5`; `point oh five` -> `0.05`.
- `$12.50` -> `12.50` (trailing zero kept as spoken).
- Times: `3:30` -> `3`,`30` (colon splits); `9 am` -> `9`; spelled `three thirty` -> `3`,`30`; `eight oh five` -> `8`,`05`.
- Dates: `3/14` -> `3`,`14`; `march 3rd` -> `3` (the month is a word); `march third` -> `3`; `twenty first` -> `21`; `two thousand twenty six` -> `2026`.
- Phone: `555 0142` -> `555`,`0142`; `555-0142` -> `555`,`0142` (digit groups are separate values; leading zeros kept).  Ids keep leading zeros; ids written as groups (`0071 5538`) give one value per group.
- Ordinal words (`first`, `second`...) count as numbers only when they are real ordinal quantities in the content (floor, attempt, date, place).  The structural list words that introduce list items are NOT numbers, and list markers (`1.`, `2.`) added in gold are NOT in `gold_values`.
- Units (percent, dollars, miles, boxes, am, pm...) are words, not part of any value.

## gold_surface

The number as written in `gold`: digit forms are one string each (`"$450k"`, `"6.75"`, `"3:30"`,
`"3/14"`, `"8%"`, `"3rd"`, `"555-0142"`); spaced groups are separate strings (`"555"`, `"0142"`);
spelled numbers give one string per word (`"three"`, `"thirty"`, or `"six"`, `"point"`, `"five"`).  The
month in `march 3rd` is not part of the number, so the surface is just `"3rd"`.  Units are not included.
So `gold_surface` is not aligned one-to-one with `gold_values`; use it to find where numbers sit in `gold`.

## Strata (every item has exactly one of each, crossed with category)

- `correction`
  - `none` (40%, 32 per category): plain sentence, no cue words, no correction.
  - `number_corrected` (25%, 20 per category): the speaker takes back a number using one of 13 cues
    (actually, no wait, wait no, i mean, i meant, or rather, rather, make that, change that, correction,
    sorry i meant, never mind, no no), e.g. "set the rate to 6.5 actually make that 6.75 percent".
    The unit is sometimes repeated after the old number.  The superseded number is not in `gold`
    and none of its values equals any value kept in the item (the generator forces every value in
    an item to be unique).  Phone numbers are never the corrected number.
  - `other_corrected` (15%, 12 per category): same cues, but the correction fixes a NON-number word
    (a name, day, month, place...).  All numbers survive.
  - `cue_no_correction` (20%, 16 per category): a cue word used innocently ("the rate is actually 6.5
    percent and the fee is 2 points", "there is no wait ..."); nothing is corrected, all numbers survive.
    Almost every frame holds 2+ numbers.
- `spelled`: about 20% overall (18 of 80 in every category except phone_id, which is always False).
  Numbers are all spelled or all digits within an item.  Bare "one", "half", "quarter past",
  "a couple", "dozen" are never used.  Frames with digit-only numbers (3/14 dates, phone numbers, ids) are never spelled.
- `fillers`: about 70% (disfluencies go only between words, never inside a number and never directly next to one).

Dev and test are stratified the same way (category, correction, spelled and fillers shares match in both).
Frames: 65 normal sentence frames, 90 cue frames, 8 list domains.  No duplicate `raw`.

## Counts in this build

**dev** (120): 
- category: rate=14, money=13, date=13, time=14, phone_id=13, quantity=13, percent=14, ordinal=13, list=13
- correction: none=48, number_corrected=30, other_corrected=18, cue_no_correction=24
- spelled=True: 24; fillers=True: 84

**test** (600): 
- category: rate=66, money=67, date=67, time=66, phone_id=67, quantity=67, percent=66, ordinal=67, list=67
- correction: none=240, number_corrected=150, other_corrected=90, cue_no_correction=120
- spelled=True: 120; fillers=True: 420

**all** (720): 
- category: rate=80, money=80, date=80, time=80, phone_id=80, quantity=80, percent=80, ordinal=80, list=80
- correction: none=288, number_corrected=180, other_corrected=108, cue_no_correction=144
- spelled=True: 144; fillers=True: 504

