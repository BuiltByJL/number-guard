"""Extra breakdowns for the write-up (exploratory unless PREREG says otherwise). Drafted with Claude (AI).
  python3 src/key_tables.py   -> data/processed/results/key_tables.md
"""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data/processed/results"
items = {j["id"]: j for j in (json.loads(l) for l in (ROOT / "data/processed/dataset.jsonl").read_text().splitlines())}
rows = [r for r in csv.DictReader((D / "rows_test.csv").open()) if r["usable"] == "True"]
for r in rows:
    r["never_mind"] = "never mind" in items[r["id"]]["raw"]
err = lambda r: r["is_error"] == "True"
pct = lambda a, b: f"{100*a/b:.1f}%" if b else "n/a"
L = []

def table(title, header, body):
    L.append(f"\n### {title}\n\n| " + " | ".join(header) + " |\n|" + "---|" * len(header))
    for b in body:
        L.append("| " + " | ".join(str(x) for x in b) + " |")

models = sorted({r["model"] for r in rows})

# 0. headline table (core models; secondary models if scored into results_secondary/)
def headline(csv_path, title):
    if not csv_path.exists():
        return
    body = []
    for r in csv.DictReader(csv_path.open()):
        n, k = int(r["err_n"]), int(r["err_k"])
        body.append([r["model"], r["condition"], f"{k}/{n}", f"{100*k/n:.1f}% ({100*float(r['err_ci_lo']):.1f} to {100*float(r['err_ci_hi']):.1f})",
                     r["stale_kept"], k - int(r["stale_kept"]), r["G_verbaline_caught"], r["G_verbaline_missed"],
                     f"{r['G_verbaline_false_alarms']} ({100*float(r['G_verbaline_false_alarm_rate']):.1f}%)", r["surface_only_changes"]])
    table(title, ["model", "prompt", "value errors", "rate (95% CI)", "stale kept", "corrupted", "G caught", "G missed", "G false alarms", "format-only rewrites"], body)

headline(D / "by_model_test.csv", "Headline: value errors and the guard (core models, test split, 600 items each)")
headline(ROOT / "data/processed/results_secondary/by_model_test.csv", "Secondary models (not in the locked predictions)")

# 1. error rate by correction stratum, full prompt
body = []
for m in models:
    for c in ("full", "instr"):
        row = [m, c]
        for s in ("none", "cue_no_correction", "other_corrected", "number_corrected"):
            rs = [r for r in rows if r["model"] == m and r["condition"] == c and r["correction"] == s]
            row.append(f"{sum(map(err, rs))}/{len(rs)} ({pct(sum(map(err, rs)), len(rs))})")
        body.append(row)
table("Value-error rate by what the speaker did (test split, usable outputs)", ["model", "prompt", "no correction", "cue word, no correction", "other word corrected", "number corrected"], body)

# 2. error kinds and who catches what
def kinds(r):
    return "stale number kept" if r["detail"] == "stale_kept" else "corrupted: " + r["value_error"]
body = []
for k in sorted({kinds(r) for r in rows if err(r)}):
    rs = [r for r in rows if err(r) and kinds(r) == k]
    body.append([k, len(rs)] + [f"{sum(1 for r in rs if r[c+'_accept']=='False')} caught" for c in ("B1_strict", "B2_lenient", "G_verbaline", "W_wordaware")])
table("Every value error, by kind, and how many each checker rejects (all models, both prompts)", ["kind", "n", "B1 strict", "B2 lenient", "G (Verbaline)", "W (word-aware)"], body)

# 3. corrupted-only catch rate, digits vs spelled
body = []
for sp in ("False", "True"):
    rs = [r for r in rows if err(r) and r["detail"] != "stale_kept" and r["spelled"] == sp]
    body.append(["spelled" if sp == "True" else "digits", len(rs)] + [pct(sum(1 for r in rs if r[c+'_accept']=='False'), len(rs)) for c in ("B1_strict", "B2_lenient", "G_verbaline", "W_wordaware")])
table("Catch rate on corrupted numbers only (stale-kept excluded)", ["numbers written as", "n errors", "B1", "B2", "G", "W"], body)

# 4. G false alarms by what the model did to a right-valued output
ok = [r for r in rows if not err(r)]
c = Counter(r["surface"] for r in ok if r["G_verbaline_accept"] == "False")
t = Counter(r["surface"] for r in ok)
table("Outputs with correct values that G rejects (false alarms), by what changed", ["surface change", "outputs", "rejected by G", "rate"], [[k, t[k], c[k], pct(c[k], t[k])] for k in t])

# 5. cue_no_correction with and without "never mind"
body = []
for label, f in (("all", lambda r: True), ("without 'never mind' items", lambda r: not r["never_mind"])):
    rs = [r for r in rows if r["correction"] == "cue_no_correction" and f(r)]
    body.append([label, len(rs), sum(map(err, rs)), sum(1 for r in rs if err(r) and r["G_verbaline_accept"] == "True")])
table("Items with a cue word but no correction", ["subset", "outputs", "value errors", "errors G accepted"], body)

# 6. exploratory "cue but nothing dropped" rule K (not Verbaline's, not pre-registered)
sys.path.insert(0, str(ROOT / "src"))
import checkers
outs = {}
for p in list((ROOT / "data/processed/runs").glob("*.jsonl")):
    for l in p.read_text().splitlines():
        j = json.loads(l)
        if "model" in j:
            outs[(j["id"], j["model"], j["condition"])] = j["output"]
def K_reject(r):
    src = items[r["id"]]["raw"]
    out = outs[(r["id"], r["model"], r["condition"])]
    return checkers.CORRECTION_CUE_RX.search(src) is not None and \
        len(checkers.all_numbers(checkers.strip_inline_list_markers(out))) >= len(checkers.all_numbers(src))
stale = [r for r in rows if r["detail"] == "stale_kept"]
good_cue = [r for r in rows if not err(r) and r["correction"] in ("cue_no_correction", "other_corrected")]
good_all = [r for r in rows if not err(r)]
table("Exploratory rule K: 'a correction cue is present but no number was removed'", ["measure", "value"], [
    ["stale-kept errors rejected by K", f"{sum(map(K_reject, stale))} of {len(stale)} ({pct(sum(map(K_reject, stale)), len(stale))})"],
    ["good outputs rejected by K, items with a cue but no number correction", f"{sum(map(K_reject, good_cue))} of {len(good_cue)} ({pct(sum(map(K_reject, good_cue)), len(good_cue))})"],
    ["good outputs rejected by K, all items", f"{sum(map(K_reject, good_all))} of {len(good_all)} ({pct(sum(map(K_reject, good_all)), len(good_all))})"],
])
# 7. timing
(D / "key_tables.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
