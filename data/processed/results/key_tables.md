
### Headline: value errors and the guard (core models, test split, 600 items each)

| model | prompt | value errors | rate (95% CI) | stale kept | corrupted | G caught | G missed | G false alarms | format-only rewrites |
|---|---|---|---|---|---|---|---|---|---|
| apple-on-device | full | 97/600 | 16.2% (13.4 to 19.3) | 70 | 27 | 32 | 65 | 50 (9.9%) | 73 |
| apple-on-device | instr | 115/600 | 19.2% (16.2 to 22.5) | 51 | 64 | 47 | 68 | 52 (10.7%) | 85 |
| gemma4:e2b | full | 130/600 | 21.7% (18.6 to 25.1) | 113 | 17 | 21 | 109 | 88 (18.7%) | 97 |
| gemma4:e2b | instr | 143/600 | 23.8% (20.6 to 27.4) | 130 | 13 | 29 | 114 | 92 (20.1%) | 102 |
| gemma4:e4b | full | 76/600 | 12.7% (10.2 to 15.6) | 61 | 15 | 9 | 67 | 41 (7.8%) | 47 |
| gemma4:e4b | instr | 102/600 | 17.0% (14.2 to 20.2) | 90 | 12 | 10 | 92 | 48 (9.6%) | 50 |
| qwen3:8b | full | 71/600 | 11.8% (9.5 to 14.7) | 65 | 6 | 4 | 67 | 10 (1.9%) | 12 |
| qwen3:8b | instr | 98/600 | 16.3% (13.6 to 19.5) | 87 | 11 | 6 | 92 | 8 (1.6%) | 8 |

### Secondary models (not in the locked predictions)

| model | prompt | value errors | rate (95% CI) | stale kept | corrupted | G caught | G missed | G false alarms | format-only rewrites |
|---|---|---|---|---|---|---|---|---|---|
| gemma4:12b | full | 18/600 | 3.0% (1.9 to 4.7) | 4 | 14 | 10 | 8 | 68 (11.7%) | 69 |
| gemma4:12b | instr | 31/600 | 5.2% (3.7 to 7.2) | 8 | 23 | 20 | 11 | 78 (13.7%) | 86 |
| qwen3:14b | full | 47/600 | 7.8% (5.9 to 10.3) | 35 | 12 | 7 | 40 | 18 (3.3%) | 22 |
| qwen3:14b | instr | 57/600 | 9.5% (7.4 to 12.1) | 39 | 18 | 10 | 47 | 17 (3.1%) | 22 |

### Value-error rate by what the speaker did (test split, usable outputs)

| model | prompt | no correction | cue word, no correction | other word corrected | number corrected |
|---|---|---|---|---|---|
| apple-on-device | full | 3/240 (1.2%) | 3/120 (2.5%) | 5/90 (5.6%) | 86/150 (57.3%) |
| apple-on-device | instr | 4/240 (1.7%) | 12/120 (10.0%) | 5/90 (5.6%) | 94/150 (62.7%) |
| gemma4:e2b | full | 2/240 (0.8%) | 2/120 (1.7%) | 2/90 (2.2%) | 124/150 (82.7%) |
| gemma4:e2b | instr | 2/240 (0.8%) | 2/120 (1.7%) | 2/90 (2.2%) | 137/150 (91.3%) |
| gemma4:e4b | full | 1/240 (0.4%) | 5/120 (4.2%) | 4/90 (4.4%) | 66/150 (44.0%) |
| gemma4:e4b | instr | 1/240 (0.4%) | 2/120 (1.7%) | 3/90 (3.3%) | 96/150 (64.0%) |
| qwen3:8b | full | 0/240 (0.0%) | 2/120 (1.7%) | 0/90 (0.0%) | 69/150 (46.0%) |
| qwen3:8b | instr | 0/240 (0.0%) | 2/120 (1.7%) | 0/90 (0.0%) | 96/150 (64.0%) |

### Every value error, by kind, and how many each checker rejects (all models, both prompts)

| kind | n | B1 strict | B2 lenient | G (Verbaline) | W (word-aware) |
|---|---|---|---|---|---|
| corrupted: added | 9 | 7 caught | 6 caught | 7 caught | 9 caught |
| corrupted: changed | 129 | 97 caught | 35 caught | 80 caught | 109 caught |
| corrupted: dropped | 27 | 18 caught | 4 caught | 8 caught | 8 caught |
| stale number kept | 667 | 66 caught | 27 caught | 63 caught | 2 caught |

### Catch rate on corrupted numbers only (stale-kept excluded)

| numbers written as | n errors | B1 | B2 | G | W |
|---|---|---|---|---|---|
| digits | 92 | 100.0% | 16.3% | 70.7% | 71.7% |
| spelled | 73 | 41.1% | 41.1% | 41.1% | 82.2% |

### Outputs with correct values that G rejects (false alarms), by what changed

| surface change | outputs | rejected by G | rate |
|---|---|---|---|
| same | 3494 | 6 | 0.2% |
| symbol_or_format | 76 | 13 | 17.1% |
| date_format | 31 | 17 | 54.8% |
| words_to_digits | 96 | 96 | 100.0% |
| digits_to_words | 262 | 248 | 94.7% |
| id_format | 6 | 6 | 100.0% |
| time_format | 3 | 3 | 100.0% |

### Items with a cue word but no correction

| subset | outputs | value errors | errors G accepted |
|---|---|---|---|
| all | 960 | 30 | 23 |
| without 'never mind' items | 856 | 6 | 3 |

### Exploratory rule K: 'a correction cue is present but no number was removed'

| measure | value |
|---|---|
| stale-kept errors rejected by K | 667 of 667 (100.0%) |
| good outputs rejected by K, items with a cue but no number correction | 1614 of 1629 (99.1%) |
| good outputs rejected by K, all items | 1614 of 3968 (40.7%) |
