"""EXPLORATORY analysis of improved guards (guard_v2.py) on SAVED model outputs. No model calls.
Code drafted with Claude (AI); directed by Jayden Ling.

  python3 src/explore_guard.py tune    # dev split only: pick the word window for G3 and G4, write frozen_windows.json
  python3 src/explore_guard.py score   # test split, once, with the frozen windows; also the injected-error texts
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checkers
import guard_v2
import inject

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/processed/results_exploratory"
ITEMS = {j["id"]: j for j in (json.loads(l) for l in (ROOT / "data/processed/dataset.jsonl").read_text().splitlines())}


def runs_for(split):
    if split == "dev":
        dirs = [ROOT / "data/processed/pilot", ROOT / "data/processed/pilot_apple"]
    else:
        dirs = [ROOT / "data/processed/runs", ROOT / "data/processed/runs_secondary"]
    out = []
    for d in dirs:
        for p in sorted(d.glob("*.jsonl")):
            for l in p.read_text().splitlines():
                j = json.loads(l)
                if "model" in j and j["id"] in ITEMS and ITEMS[j["id"]]["split"] == split and not j["error"] and j["output"].strip():
                    out.append(j)
    return out


def checkers_for(w3, w4):
    return {"G": lambda o, s: checkers.verbaline_guard(o, s)[0],
            "G2": guard_v2.g2, "G3": guard_v2.make_g3(w3), "G4": guard_v2.make_g4(w4)}


def evaluate(runs, chk):
    rows = []
    for r in runs:
        it = ITEMS[r["id"]]
        lab = checkers.label_output(r["output"], it["gold_values"], it["gold"], it.get("superseded_values"), it["category"])
        row = {"model": r["model"], "condition": r["condition"], "correction": it["correction"], "spelled": it["spelled"],
               "is_error": lab["value_error"] != "none", "stale": lab["detail"] == "stale_kept", "surface": lab["surface"]}
        for name, fn in chk.items():
            row[name] = bool(fn(r["output"], it["raw"]))        # True = accept
        rows.append(row)
    return rows


def summarize(rows, names):
    res = {}
    for n in names:
        bad = [r for r in rows if r["is_error"]]
        corrupted = [r for r in bad if not r["stale"]]
        stale = [r for r in bad if r["stale"]]
        good = [r for r in rows if not r["is_error"]]
        fmt = [r for r in good if r["surface"] != "same"]
        same = [r for r in good if r["surface"] == "same"]
        rej = lambda rs: sum(1 for r in rs if not r[n])
        res[n] = {"errors": len(bad), "caught": rej(bad), "corrupted_n": len(corrupted), "corrupted_caught": rej(corrupted),
                  "corrupted_digits_n": sum(1 for r in corrupted if not r["spelled"]),
                  "corrupted_digits_caught": rej([r for r in corrupted if not r["spelled"]]),
                  "corrupted_spelled_n": sum(1 for r in corrupted if r["spelled"]),
                  "corrupted_spelled_caught": rej([r for r in corrupted if r["spelled"]]),
                  "stale_n": len(stale), "stale_caught": rej(stale),
                  "good_n": len(good), "false_rejections": rej(good),
                  "false_rej_format_only": rej(fmt), "format_only_n": len(fmt),
                  "false_rej_untouched": rej(same), "untouched_n": len(same),
                  "wrong_decisions": (len(bad) - rej(bad)) + rej(good)}
    return res


def by_stratum(rows, names):
    out = []
    for s in ("none", "cue_no_correction", "other_corrected", "number_corrected"):
        rs = [r for r in rows if r["correction"] == s]
        for n in names:
            good = [r for r in rs if not r["is_error"]]
            bad = [r for r in rs if r["is_error"]]
            out.append({"stratum": s, "checker": n, "good": len(good), "false_rejections": sum(1 for r in good if not r[n]),
                        "errors": len(bad), "caught": sum(1 for r in bad if not r[n])})
    return out


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)


def tune():
    runs = runs_for("dev")
    print(len(runs), "dev outputs")
    best = {}
    table = []
    for w in range(1, 8):
        chk = {"G3": guard_v2.make_g3(w), "G4": guard_v2.make_g4(w)}
        rows = evaluate(runs, chk)
        s = summarize(rows, ["G3", "G4"])
        for n in ("G3", "G4"):
            table.append({"window": w, "checker": n, **{k: s[n][k] for k in ("errors", "caught", "stale_caught", "good_n", "false_rejections", "wrong_decisions")}})
            if n not in best or s[n]["wrong_decisions"] < best[n][1]:
                best[n] = (w, s[n]["wrong_decisions"])
    write_csv(OUT / "dev_tuning.csv", table)
    for t in table:
        print(t)
    frozen = {"G3_window": best["G3"][0], "G4_window": best["G4"][0],
              "rule": "window with the fewest wrong decisions (misses + false rejections) on dev outputs; ties go to the smaller window"}
    (OUT / "frozen_windows.json").write_text(json.dumps(frozen, indent=1))
    print("frozen:", frozen)


def score():
    fr = json.loads((OUT / "frozen_windows.json").read_text())
    chk = checkers_for(fr["G3_window"], fr["G4_window"])
    names = list(chk)
    for label, runs in (("core", [r for r in runs_for("test") if r["model"] in ("apple-on-device", "gemma4:e2b", "gemma4:e4b", "qwen3:8b")]),
                        ("secondary", [r for r in runs_for("test") if r["model"] in ("gemma4:12b", "qwen3:14b")])):
        rows = evaluate(runs, chk)
        s = summarize(rows, names)
        write_csv(OUT / f"test_{label}_summary.csv", [{"checker": n, **s[n]} for n in names])
        write_csv(OUT / f"test_{label}_by_stratum.csv", by_stratum(rows, names))
        print(label, len(rows))
        for n in names:
            print(" ", n, {k: s[n][k] for k in ("corrupted_caught", "corrupted_n", "stale_caught", "stale_n", "false_rejections", "good_n", "false_rej_format_only", "format_only_n", "wrong_decisions")})
    # injected-error texts (test split gold, corrupted in known ways), same frozen checkers
    import random
    rng = random.Random(20261017)
    inj = []
    for it in [i for i in ITEMS.values() if i["split"] == "test"]:
        for kind, nature in inject.KINDS.items():
            bad = inject.make(kind, it["gold"], rng)
            if bad is None:
                continue
            row = {"kind": kind, "nature": nature, "correction": it["correction"]}
            for n, fn in chk.items():
                row[n] = bool(fn(bad, it["raw"]))
            inj.append(row)
    summ = []
    for kind in inject.KINDS:
        rs = [r for r in inj if r["kind"] == kind]
        summ.append({"kind": kind, "nature": rs[0]["nature"], "n": len(rs), **{n + "_reject_rate": sum(1 for r in rs if not r[n]) / len(rs) for n in names}})
    write_csv(OUT / "test_injected_summary.csv", summ)
    for s_ in summ:
        print(" ", s_["kind"].ljust(17), s_["nature"], s_["n"], *[f"{n}={s_[n + '_reject_rate']:.2f}" for n in names])


if __name__ == "__main__":
    {"tune": tune, "score": score}[sys.argv[1]]()
