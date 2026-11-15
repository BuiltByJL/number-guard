"""Draw the blind hand-check sample (PREREG: 50 labeled errors, 70 labeled correct, 30 format-only; seed 20261018).
Writes handcheck/blind_input.jsonl (what the blind labeler sees: a sample id, the dictated text, the model output; nothing else)
and handcheck/key.jsonl (the automatic labels, kept away from the blind labeler). Drafted with Claude (AI).
  python3 src/handcheck_sample.py          (after the test scoring: data/processed/results/rows_test.csv)
"""
import csv
import json
import os
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
items = {j["id"]: j for j in (json.loads(l) for l in (ROOT / "data/processed/dataset.jsonl").read_text().splitlines())}
outs = {}
for p in (ROOT / "data/processed/runs").glob("*.jsonl"):
    for l in p.read_text().splitlines():
        j = json.loads(l)
        if "model" in j:
            outs[(j["id"], j["model"], j["condition"])] = j["output"]
ONLY = os.environ.get("ONLY_MODEL")           # second sample: e.g. ONLY_MODEL=apple-on-device
OUTDIR = ROOT / os.environ.get("HC_DIR", "handcheck")
N = [int(x) for x in os.environ.get("HC_N", "50,70,30").split(",")]
SEED = int(os.environ.get("HC_SEED", "20261018"))
rows = [r for r in csv.DictReader((ROOT / "data/processed/results/rows_test.csv").open()) if r["usable"] == "True" and (not ONLY or r["model"] == ONLY)]
err = [r for r in rows if r["is_error"] == "True"]
fmt = [r for r in rows if r["is_error"] == "False" and r["surface"] != "same"]
ok = [r for r in rows if r["is_error"] == "False" and r["surface"] == "same"]
rng = random.Random(SEED)
pick = lambda pool, n: rng.sample(pool, min(n, len(pool)))
sample = [("error", r) for r in pick(err, N[0])] + [("correct", r) for r in pick(ok, N[1])] + [("format_only", r) for r in pick(fmt, N[2])]
rng.shuffle(sample)
OUTDIR.mkdir(exist_ok=True)
with (OUTDIR / "blind_input.jsonl").open("w") as fb, Path(__import__("os").environ.get("KEY_OUT", str(OUTDIR / "key.jsonl"))).open("w") as fk:
    for k, (bucket, r) in enumerate(sample, 1):
        sid = f"hc-{k:03d}"
        fb.write(json.dumps({"sample_id": sid, "dictated_text": items[r["id"]]["raw"],
                             "model_output": outs[(r["id"], r["model"], r["condition"])]}, ensure_ascii=False) + "\n")
        fk.write(json.dumps({"sample_id": sid, "item_id": r["id"], "model": r["model"], "condition": r["condition"],
                             "bucket": bucket, "value_error": r["value_error"], "detail": r.get("detail", ""),
                             "surface": r["surface"]}) + "\n")
print(len(sample), "samples; errors available", len(err), "format-only", len(fmt), "correct", len(ok))
