"""Make the report figures from the scored results (no model needed). Code drafted with Claude (AI); directed by Jayden Ling.
  python3 src/make_figures.py   -> figures/*.png
Colors: blue and orange from a validated categorical palette (slots 1 and 2), neutral gray for the rest.
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
BLUE, ORANGE, GRAY, INK, MUTED, GRID = "#2a78d6", "#eb6834", "#b8b7b0", "#0b0b0b", "#52514e", "#e6e5e0"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "text.color": INK, "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 140, "savefig.dpi": 200, "savefig.facecolor": "white"})


def load(path):
    return [r for r in csv.DictReader(path.open()) if r["usable"] == "True"]


core = load(ROOT / "data/processed/results/rows_test.csv")
sec = load(ROOT / "data/processed/results_secondary/rows_test.csv")
rows = core + sec
SHORT = {"apple-on-device": "Apple\non-device", "gemma4:e2b": "gemma4\ne2b", "gemma4:e4b": "gemma4\ne4b", "qwen3:8b": "qwen3\n8b",
         "gemma4:12b": "gemma4\n12b*", "qwen3:14b": "qwen3\n14b*"}
ORDER = ["apple-on-device", "gemma4:e2b", "gemma4:e4b", "qwen3:8b", "gemma4:12b", "qwen3:14b"]
err = lambda r: r["is_error"] == "True"


def wilson(k, n, z=1.96):
    if n == 0:
        return 0, 0
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def style(ax):
    ax.yaxis.grid(True, color=GRID, linewidth=0.8); ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT / name); plt.close(fig); print("wrote", name)


# ---- Figure 1: where the errors are (full prompt) ---------------------------------
fig, ax = plt.subplots(figsize=(8.2, 4.4)); style(ax)
w = 0.36
for i, m in enumerate(ORDER):
    rs = [r for r in rows if r["model"] == m and r["condition"] == "full"]
    a = [r for r in rs if r["correction"] == "number_corrected"]
    b = [r for r in rs if r["correction"] != "number_corrected"]
    for j, (grp, col, lab) in enumerate([(a, ORANGE, "speaker corrected a number"), (b, BLUE, "everything else")]):
        k, n = sum(map(err, grp)), len(grp); v = 100 * k / n
        ax.bar(i + (j - 0.5) * w, v, w - 0.04, color=col, label=lab if i == 0 else None)
        ax.text(i + (j - 0.5) * w, v + 1.5, f"{v:.0f}%" if v >= 10 else f"{v:.1f}%", ha="center", fontsize=8.5, color=INK)
ax.set_xticks(range(len(ORDER))); ax.set_xticklabels([SHORT[m] for m in ORDER])
ax.set_ylabel("outputs with a wrong number (%)"); ax.set_ylim(0, 100)
ax.set_title("Models fail when a spoken correction has to be applied, not otherwise", loc="left", fontsize=11, fontweight="bold")
ax.legend(frameon=False, loc="upper right")
fig.text(0.01, 0.005, "Verbaline's own prompt, 600 invented test sentences per model. * = secondary models run after the pre-registration.", fontsize=7.5, color=MUTED)
save(fig, "fig1_where_errors_are.png")

# ---- Figure 2: what kind of error --------------------------------------------------
fig, ax = plt.subplots(figsize=(8.2, 4.8)); style(ax); ax.yaxis.grid(False); ax.xaxis.grid(True, color=GRID, linewidth=0.8)
labels, stale, corr = [], [], []
for m in ORDER:
    for c, cl in (("full", "Verbaline prompt"), ("instr", "instructions only")):
        rs = [r for r in rows if r["model"] == m and r["condition"] == c and err(r)]
        s = sum(1 for r in rs if r["detail"] == "stale_kept")
        labels.append(f"{SHORT[m].replace(chr(10), ' ')} ({cl})"); stale.append(s); corr.append(len(rs) - s)
y = list(range(len(labels)))[::-1]
ax.barh(y, stale, 0.62, color=ORANGE, label="old number kept after a correction")
ax.barh(y, corr, 0.62, left=stale, color=BLUE, label="number changed, dropped or added", edgecolor="white", linewidth=1)
ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=8.5)
for yi, s, c in zip(y, stale, corr):
    ax.text(s + c + 2, yi, f"{s + c}", va="center", fontsize=8.5)
ax.set_xlabel("number of wrong outputs (out of 600)")
fig.suptitle("Most wrong numbers are an old number the model left in", x=0.02, ha="left", fontsize=11, fontweight="bold")
ax.legend(frameon=False, loc="lower right")
save(fig, "fig2_error_kinds.png")

# ---- Figure 3: what the guard catches and rejects ----------------------------------
core_rows = core
corr_dig = [r for r in core_rows if err(r) and r["detail"] != "stale_kept" and r["spelled"] == "False"]
corr_sp = [r for r in core_rows if err(r) and r["detail"] != "stale_kept" and r["spelled"] == "True"]
stale_r = [r for r in core_rows if err(r) and r["detail"] == "stale_kept"]
fmt_r = [r for r in core_rows if not err(r) and r["surface"] != "same"]
same_r = [r for r in core_rows if not err(r) and r["surface"] == "same"]
rej = lambda rs, k: 100 * sum(1 for r in rs if r[k + "_accept"] == "False") / len(rs)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.2, 4.7), gridspec_kw={"width_ratios": [3, 2]})
for ax in (a1, a2):
    style(ax)
cats = [("number changed,\nwritten in digits", corr_dig), ("number changed,\nwritten as words", corr_sp), ("old number kept\nafter a correction", stale_r)]
for j, (k, col, lab) in enumerate([("G_verbaline", BLUE, "Verbaline's guard (digits only)"), ("W_wordaware", ORANGE, "same rule, also reads number words")]):
    for i, (cn, rs) in enumerate(cats):
        v = rej(rs, k)
        a1.bar(i + (j - 0.5) * 0.36, v, 0.32, color=col, label=lab if i == 0 else None)
        a1.text(i + (j - 0.5) * 0.36, v + 1.5, f"{v:.0f}%", ha="center", fontsize=8.5)
    for i, (cn, rs) in enumerate([("harmless rewrites\n(all kinds)", fmt_r), ("untouched\nnumbers", same_r)]):
        v = rej(rs, k)
        a2.bar(i + (j - 0.5) * 0.36, v, 0.32, color=col)
        a2.text(i + (j - 0.5) * 0.36, v + 1.5, f"{v:.0f}%" if v >= 1 else f"{v:.1f}%", ha="center", fontsize=8.5)
a1.set_xticks(range(3)); a1.set_xticklabels([c[0] for c in cats], fontsize=8.5); a1.set_ylim(0, 105)
a1.set_ylabel("outputs the rule rejects (%)"); a1.set_title("Wrong outputs it should reject\n(higher is better)", loc="left", fontsize=10, fontweight="bold")
a1.legend(frameon=False, fontsize=8.5, loc="upper right")
a2.set_xticks(range(2)); a2.set_xticklabels(["harmless rewrites\n(all kinds)", "untouched\nnumbers"], fontsize=8.5); a2.set_ylim(0, 105)
a2.set_title("Good outputs it wrongly rejects\n(lower is better)", loc="left", fontsize=10, fontweight="bold")
dw = [r for r in fmt_r if r["surface"] == "digits_to_words"]
fig.text(0.01, 0.0, f"Four core models, both prompts, test split. Counts: digits {len(corr_dig)}, words {len(corr_sp)}, old number kept {len(stale_r)}, rewrites {len(fmt_r)}, untouched {len(same_r)}.\nDigit-to-word rewrites alone: Verbaline's rule rejects {rej(dw, 'G_verbaline'):.0f}%.", fontsize=7.5, color=MUTED)
fig.tight_layout(rect=(0, 0.075, 1, 1)); fig.savefig(OUT / "fig3_guard_catches.png"); plt.close(fig); print("wrote fig3_guard_catches.png")

# ---- Figure 4: error rate by named model variant (no size claim) -------------------------------------------------
fig, ax = plt.subplots(figsize=(6.4, 3.8)); style(ax)
fam = {"gemma4": ["gemma4:e2b", "gemma4:e4b", "gemma4:12b"], "qwen3": ["qwen3:8b", "qwen3:14b"]}
for (name, ms), col in zip(fam.items(), (BLUE, ORANGE)):
    xs, vs, los, his = [], [], [], []
    for i, m in enumerate(ms):
        rs = [r for r in rows if r["model"] == m and r["condition"] == "full"]
        k, n = sum(map(err, rs)), len(rs); lo, hi = wilson(k, n)
        xs.append(i); vs.append(100 * k / n); los.append(100 * k / n - 100 * lo); his.append(100 * hi - 100 * k / n)
    ax.errorbar(xs, vs, yerr=[los, his], color=col, marker="o", markersize=7, linewidth=2, capsize=3, label=name)
    for x, v, m in zip(xs, vs, ms):
        ax.annotate(f"{m.split(':')[1]}  {v:.1f}%", (x, v), textcoords="offset points", xytext=(12, 10 if name == "gemma4" else -16), fontsize=8.5)
ax.set_xticks([]); ax.set_xlabel("model variants within each family, in the order of their names (sizes not verified)"); ax.set_ylim(0, 30)
ax.set_ylabel("outputs with a wrong number (%)"); ax.set_xlim(-0.3, 2.6)
ax.set_title("Error rate by model variant (named order; not a size effect)", loc="left", fontsize=11, fontweight="bold")
ax.legend(frameon=False, loc="upper right")
fig.text(0.01, 0.005, "Verbaline's prompt, 600 test sentences per model, 95% intervals. Sizes, designs and settings were not checked.", fontsize=7.5, color=MUTED)
save(fig, "fig4_by_model_variant.png")
