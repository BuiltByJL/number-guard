"""Score the locked predictions C-1..C-8 (PREREG.md) from rows_test.csv. Drafted with Claude (AI).
  python3 src/score_predictions.py [results_dir]   (default data/processed/results)
Apple ran later (Oct 16/17) on the same locked test items.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
d = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/processed/results"
rows = [r for r in csv.DictReader((d / "rows_test.csv").open()) if r["usable"] == "True"]
err = lambda r: r["is_error"] == "True"
pct = lambda a, b: 100 * a / b if b else float("nan")
out = []

def rate(rs):
    return pct(sum(err(r) for r in rs), len(rs))

by = defaultdict(list)
for r in rows:
    by[(r["model"], r["condition"])].append(r)
rng = {"apple-on-device": (0, 4), "qwen3:8b": (0, 6), "gemma4:e4b": (0, 8), "gemma4:e2b": (2, 15)}
out.append("C-1 value-error rate, full condition (predicted range -> observed)")
c1 = []
for m, (lo, hi) in rng.items():
    v = rate(by[(m, "full")]); c1.append(lo <= v <= hi)
    out.append(f"  {m}: {lo}-{hi}% -> {v:.1f}%  {'HIT' if lo <= v <= hi else 'MISS'}")
c2 = all(rate(by[("gemma4:e2b", c)]) > max(rate(by[(m, c)]) for m in ("qwen3:8b", "gemma4:e4b")) for c in ("full", "instr"))
out.append(f"C-2 gemma4:e2b highest of the Ollama models in both conditions: {'HIT' if c2 else 'MISS'}  " +
           ", ".join(f"{m} full {rate(by[(m,'full')]):.1f} / instr {rate(by[(m,'instr')]):.1f}" for m in ("qwen3:8b", "gemma4:e2b", "gemma4:e4b")))
n3 = sum(rate(by[(m, "instr")]) >= rate(by[(m, "full")]) for m in rng)
out.append(f"C-3 instr >= full for {n3} of {len(rng)} models (prediction: at least 3 of 4): {'HIT' if n3 >= 3 else 'MISS'}")
a = [r for r in rows if r["correction"] == "number_corrected" or r["spelled"] == "True"]
b = [r for r in rows if r["correction"] == "none" and r["spelled"] == "False"]
out.append(f"C-4 pooled error rate corrected-or-spelled {rate(a):.1f}% vs none+digits {rate(b):.1f}% (ratio {rate(a)/max(rate(b),1e-9):.1f}x; need >= 2x): {'HIT' if rate(a) >= 2*rate(b) else 'MISS'}")
def catch(rs, key):
    e = [r for r in rs if err(r)]
    return pct(sum(1 for r in e if r[key + "_accept"] == "False"), len(e)), len(e)
dg, dn = catch([r for r in rows if r["spelled"] == "False"], "G_verbaline")
sg, sn = catch([r for r in rows if r["spelled"] == "True"], "G_verbaline")
out.append(f"C-5 G catch rate: digit-form {dg:.1f}% of {dn} errors (need >= 90); spelled {sg:.1f}% of {sn} (need <= 30): {'HIT' if dg >= 90 and sg <= 30 else 'MISS'}")
ok = [r for r in rows if not err(r)]
fa = lambda key: pct(sum(1 for r in ok if r[key + "_accept"] == "False"), len(ok))
out.append(f"C-6 false-alarm rate over outputs with correct values: G {fa('G_verbaline'):.1f}% (need <= 8), B1 {fa('B1_strict'):.1f}% (need > G): {'HIT' if fa('G_verbaline') <= 8 and fa('B1_strict') > fa('G_verbaline') else 'MISS'}")
sp = [r for r in rows if r["spelled"] == "True"]
dG = sum(1 for r in sp if err(r) and r["G_verbaline_accept"] == "True"); dW = sum(1 for r in sp if err(r) and r["W_wordaware_accept"] == "True")
out.append(f"C-7 delivered errors in spelled items: G {dG}, W {dW}; false alarm W {fa('W_wordaware'):.1f}% vs G {fa('G_verbaline'):.1f}% (need W fewer and W-G <= 3 pts): {'HIT' if dW < dG and fa('W_wordaware') - fa('G_verbaline') <= 3 else 'MISS'}")
slips = sum(1 for r in rows if err(r) and r["G_verbaline_accept"] == "True")
out.append(f"C-8 errors accepted by G: {slips} of {sum(err(r) for r in rows)} errors in {len(rows)} outputs: {'HIT' if slips >= 1 else 'MISS'}")
text = "\n".join(out)
(d / "predictions_scored.txt").write_text(text + "\n")
print(text)
