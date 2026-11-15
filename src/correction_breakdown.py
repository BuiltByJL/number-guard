"""Break down what happened when the speaker corrected a number (saved outputs only, no model calls).

Exploratory, added Nov 15, 2026 after an outside review; not pre-registered. Code drafted with Claude (AI); directed by Jayden Ling.
  python3 src/correction_breakdown.py   -> data/processed/results_exploratory/correction_breakdown.md

Reads data/processed/dataset.jsonl, data/processed/results/rows_test.csv (the labels) and the raw outputs in
data/processed/runs/. Four core models, both prompts, test split.

1. All 832 value errors split three ways:
   - both kept: the old (taken-back) number AND the new number are in the output (label "stale kept");
   - old only: the old number is in the output and a number the speaker meant to keep is missing (labeled
     "changed"). Other wrong numbers may also be present. A stricter rule (the new number itself missing, as read
     from the item's notes) gives 75; this looser rule gives 83.
   - other: every other value error.
2. For "both kept": how many outputs still contain the cue words themselves (plain text match, lower case,
   punctuation removed). A text match can miss a cue the model reworded, so read it as "at least".
3. Error rate on corrected-number items by cue phrase. The cue comes from the item's `notes` field ("cue=...").
"""
import csv
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from checkers import _canon_list, numbers_for_labeling  # noqa: E402

# Cues that Verbaline's prompt names (src/prompts.py, rule 2): "no actually", "no wait", "I mean", "sorry".
# A dataset cue counts as "named in the prompt" if it contains one of those as whole words.
PROMPT_CUES = ("no actually", "no wait", "i mean", "sorry")


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def norm(s):
    return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s.lower())).strip() + " "


def named_in_prompt(cue):
    return any(f" {p} " in norm(cue) for p in PROMPT_CUES)


items = {}
for line in (ROOT / "data/processed/dataset.jsonl").open():
    it = json.loads(line)
    items[it["id"]] = it

outputs = {}
for f in sorted((ROOT / "data/processed/runs").glob("*_test.jsonl")):
    for line in f.open():
        r = json.loads(line)
        outputs[(r["id"], r["model"], r["condition"])] = r["output"]

rows = [r for r in csv.DictReader((ROOT / "data/processed/results/rows_test.csv").open()) if r["usable"] == "True"]

groups = Counter()
group_by_model = defaultdict(Counter)
cue_left = 0
passed_g = passed_g_cue = old_only_passed = 0
by_cue = defaultdict(lambda: [0, 0])
examples = {}
for r in rows:
    it = items[r["id"]]
    cue = None
    if it["correction"] == "number_corrected":
        cue = re.search(r"cue=([^;]+)", it["notes"]).group(1).strip()
        by_cue[cue][1] += 1
        if r["is_error"] == "True":
            by_cue[cue][0] += 1
    if r["is_error"] != "True":
        continue
    out = outputs[(r["id"], r["model"], r["condition"])]
    if r["detail"] == "stale_kept":
        g = "both kept"
        has_cue = bool(cue) and f" {norm(cue).strip()} " in norm(out)
        cue_left += has_cue
        if r["G_verbaline_accept"] == "True":
            passed_g += 1
            passed_g_cue += has_cue
    else:
        gold, sup = Counter(_canon_list(it["gold_values"])), Counter(_canon_list(it["superseded_values"]))
        got = Counter(numbers_for_labeling(out))
        missing = gold - got
        if sup and missing and any(v in got for v in sup):
            g = "old only"
            old_only_passed += r["G_verbaline_accept"] == "True"
            examples.setdefault(r["model"], (r["id"], r["condition"], it["raw"], out))
        else:
            g = "other"
    groups[g] += 1
    group_by_model[r["model"]][g] += 1

total = sum(groups.values())
L = ["# What happened when the speaker corrected a number (exploratory, Nov 15, 2026)", "",
     "Made by `src/correction_breakdown.py` from saved outputs only (no model calls). Four core models, both prompts, "
     "test split. Not pre-registered.", "",
     f"## All {total} value errors, three groups", "",
     "| group | meaning | outputs |", "|---|---|---|",
     f"| both kept | old number and new number both in the output (label \"stale kept\") | {groups['both kept']} |",
     f"| old only | old number in the output, a right number missing (labeled \"changed\") | {groups['old only']} |",
     f"| other | every other value error | {groups['other']} |", "",
     f"Of the {groups['both kept']} \"both kept\" outputs, at least {cue_left} still contain the cue words themselves "
     "(plain text match), so a reader can see the correction in the text.", "",
     f"The ported guard G let {passed_g} of the {groups['both kept']} through; at least {passed_g_cue} of those still "
     "contain the cue words. "
     f"It let {old_only_passed} of the {groups['old only']} \"old only\" outputs through.", "",
     "By model (both prompts):", "", "| model | both kept | old only | other |", "|---|---|---|---|"]
for m in sorted(group_by_model):
    c = group_by_model[m]
    L.append(f"| {m} | {c['both kept']} | {c['old only']} | {c['other']} |")
L += ["", "## Error rate on corrected-number items, by cue phrase", "",
      "Cues named in Verbaline's prompt: \"no actually\", \"no wait\", \"I mean\", \"sorry\" (`src/prompts.py`, rule 2). "
      "A dataset cue is marked \"yes\" if it contains one of those as whole words. Each item is counted 8 times "
      "(4 models x 2 prompts), so the intervals (Wilson, 95%) are too narrow.", "",
      "| cue | named in prompt | items | outputs | wrong number | rate (95% CI) |", "|---|---|---|---|---|---|"]
named, unnamed = [0, 0], [0, 0]
for cue, (k, n) in sorted(by_cue.items(), key=lambda kv: -kv[1][0] / kv[1][1]):
    lo, hi = wilson(k, n)
    yes = named_in_prompt(cue)
    acc = named if yes else unnamed
    acc[0] += k; acc[1] += n
    L.append(f"| {cue} | {'yes' if yes else 'no'} | {n // 8} | {n} | {k} | {100*k/n:.0f}% ({100*lo:.0f} to {100*hi:.0f}) |")
for label, (k, n) in (("named in prompt", named), ("not named in prompt", unnamed)):
    lo, hi = wilson(k, n)
    L.append(f"| **{label}, together** | | {n // 8} | {n} | {k} | {100*k/n:.0f}% ({100*lo:.0f} to {100*hi:.0f}) |")
L += ["", "## One real \"old only\" example per model", ""]
for m, (i, cond, raw, out) in sorted(examples.items()):
    L.append(f"- {m}, {cond} prompt, {i}. Said: \"{raw}\". Output: \"{out}\"")
out_path = ROOT / "data/processed/results_exploratory/correction_breakdown.md"
out_path.write_text("\n".join(L) + "\n")
print("\n".join(L))
