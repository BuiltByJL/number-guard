"""Score model runs against the gold numbers and compare the checkers. Drafted with Claude (AI).

  python3 src/analyze.py --runs data/processed/runs --split test --out data/processed/results

For every output: the labeler (truth) says value_error / surface; each checker says accept or reject.
Outputs with an API error or an empty output are counted separately and left out of the rates.
"""
import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checkers

ROOT = Path(__file__).resolve().parent.parent
CHECKERS = {
    "B1_strict": lambda out, src: checkers.baseline_strict(out, src),
    "B2_lenient": lambda out, src: checkers.baseline_lenient(out, src),
    "G_verbaline": lambda out, src: checkers.verbaline_guard(out, src)[0],
    "W_wordaware": lambda out, src: checkers.word_aware_guard(out, src)[0],
}


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact p for paired discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def score_rows(items: dict, runs: list[dict]) -> list[dict]:
    rows = []
    for r in runs:
        it = items.get(r["id"])
        if it is None:
            continue
        row = {"id": r["id"], "model": r["model"], "condition": r["condition"], "category": it["category"],
               "correction": it["correction"], "spelled": it["spelled"], "split": it["split"]}
        if r.get("error") or not r.get("output", "").strip():
            row["usable"] = False
            rows.append(row)
            continue
        lab = checkers.label_output(r["output"], it["gold_values"], it["gold"], it.get("superseded_values"), it["category"])
        row.update(usable=True, value_error=lab["value_error"], detail=lab["detail"], surface=lab["surface"],
                   is_error=lab["value_error"] != "none")
        for name, fn in CHECKERS.items():
            row[name + "_accept"] = bool(fn(r["output"], it["raw"]))
        rows.append(row)
    return rows


def rate_line(k, n):
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": (k / n if n else float("nan")), "ci_lo": lo, "ci_hi": hi}


def summarize(rows: list[dict], keys: tuple[str, ...]) -> list[dict]:
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    out = []
    for g, rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        use = [r for r in rs if r["usable"]]
        d = dict(zip(keys, g))
        d["n_total"], d["n_unusable"] = len(rs), len(rs) - len(use)
        errs = [r for r in use if r["is_error"]]
        d.update({f"err_{k}": v for k, v in rate_line(len(errs), len(use)).items()})
        d["stale_kept"] = sum(1 for r in errs if r.get("detail") == "stale_kept")
        d["surface_only_changes"] = sum(1 for r in use if not r["is_error"] and r["surface"] != "same")
        for name in CHECKERS:
            missed = sum(1 for r in errs if r[name + "_accept"])            # error got through
            flagged_ok = sum(1 for r in use if not r["is_error"] and not r[name + "_accept"])  # false alarm
            ok_n = len(use) - len(errs)
            d[f"{name}_missed"] = missed
            d[f"{name}_caught"] = len(errs) - missed
            d[f"{name}_false_alarms"] = flagged_ok
            d[f"{name}_false_alarm_rate"] = flagged_ok / ok_n if ok_n else float("nan")
            d[f"{name}_delivered_errors"] = missed          # erroneous model outputs accepted (fallback text after a rejection is not scored)
        out.append(d)
    return out


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def paired_checker_test(rows: list[dict], a: str, b: str) -> dict:
    """Among erroneous outputs: how often did checker a catch what b missed, and vice versa (McNemar exact)."""
    errs = [r for r in rows if r["usable"] and r["is_error"]]
    only_a = sum(1 for r in errs if (not r[a + "_accept"]) and r[b + "_accept"])
    only_b = sum(1 for r in errs if r[a + "_accept"] and (not r[b + "_accept"]))
    return {"a": a, "b": b, "n_errors": len(errs), "only_a_catches": only_a, "only_b_catches": only_b,
            "p_exact": mcnemar_exact(only_a, only_b)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", default=str(ROOT / "data/processed/dataset.jsonl"))
    ap.add_argument("--runs", default=str(ROOT / "data/processed/runs"))
    ap.add_argument("--split", choices=["dev", "test"], default="test")
    ap.add_argument("--out", default=str(ROOT / "data/processed/results"))
    a = ap.parse_args()
    items = {}
    for l in Path(a.items).read_text().splitlines():
        if l.strip():
            j = json.loads(l)
            if j["split"] == a.split:
                items[j["id"]] = j
    runs = []
    for p in sorted(Path(a.runs).glob("*.jsonl")):
        runs += [j for j in (json.loads(l) for l in p.read_text().splitlines() if l.strip()) if "model" in j]
    rows = score_rows(items, runs)
    out = Path(a.out)
    write_csv(out / f"rows_{a.split}.csv", rows)
    for name, keys in [("by_model", ("model", "condition")),
                       ("by_model_category", ("model", "condition", "category")),
                       ("by_model_correction", ("model", "condition", "correction")),
                       ("by_model_spelled", ("model", "condition", "spelled"))]:
        write_csv(out / f"{name}_{a.split}.csv", summarize(rows, keys))
    pairs = []
    for model, cond in sorted({(r["model"], r["condition"]) for r in rows}):
        sub = [r for r in rows if r["model"] == model and r["condition"] == cond]
        for x, y in [("G_verbaline", "B1_strict"), ("G_verbaline", "B2_lenient"), ("W_wordaware", "G_verbaline")]:
            pairs.append({"model": model, "condition": cond, **paired_checker_test(sub, x, y)})
    write_csv(out / f"paired_checkers_{a.split}.csv", pairs)
    kinds = Counter((r["model"], r["condition"], r["value_error"]) for r in rows if r["usable"])
    write_csv(out / f"error_kinds_{a.split}.csv",
              [{"model": m, "condition": c, "value_error": k, "count": n} for (m, c, k), n in sorted(kinds.items())])
    print(f"scored {len(rows)} outputs -> {out}")


if __name__ == "__main__":
    main()
