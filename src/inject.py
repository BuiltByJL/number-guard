"""Part B: injected-error test. Drafted with Claude (AI).

Corrupt the numbers in each item's GOLD cleaned text in known ways, then ask every checker whether it would accept
the corrupted text (source = the item's raw dictation). No model is involved.

  python3 src/inject.py --split test --out data/processed/results

Injection kinds (v = value error, f = format only, c = clean control):
  c  control            gold text unchanged
  v  change_digit       one digit of one number changed (not the leading digit of a multi-digit ID)
  v  transpose_digits   two neighbouring different digits swapped inside one number
  v  drop_last          the last number is removed
  v  drop_nonlast       a number other than the last is removed
  v  add_number         an extra number is inserted
  v  reorder            two different numbers swap places
  v  k_drop             "450k" loses its k (only items with a k/m number)
  v  word_change        a spelled-out number is replaced by a different number word (spelled items only)
  f  digits_to_words    one single-digit number is spelled as a word
  f  expand_k           "450k" written as "450,000"
  f  percent_symbol     "6.5 percent" written as "6.5%" (or the reverse)
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checkers
import analyze

ROOT = Path(__file__).resolve().parent.parent
WORDS = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
         "8": "eight", "9": "nine"}
SWAP_WORD = {"one": "two", "two": "three", "three": "four", "four": "five", "five": "six", "six": "seven",
             "seven": "eight", "eight": "nine", "nine": "ten", "ten": "twelve", "twelve": "fifteen",
             "fifteen": "fifty", "twenty": "thirty", "thirty": "forty", "forty": "fifty", "fifty": "sixty",
             "hundred": "thousand", "thousand": "million", "first": "second", "second": "third", "third": "fourth"}
KINDS = {"control": "c", "change_digit": "v", "transpose_digits": "v", "drop_last": "v", "drop_nonlast": "v",
         "add_number": "v", "reorder": "v", "k_drop": "v", "word_change": "v", "digits_to_words": "f",
         "expand_k": "f", "percent_symbol": "f"}


def _splice(text, spans_vals):
    """spans_vals: list of (start, end, replacement); applied right to left."""
    for st, en, rep in sorted(spans_vals, key=lambda x: -x[0]):
        text = text[:st] + rep + text[en:]
    return text


def _tidy(text):
    import re
    return re.sub(r" {2,}", " ", text).replace(" .", ".").replace(" ,", ",")


def make(kind, gold, rng):
    spans = checkers.number_spans(gold)
    digit = [s for s in spans if s[3] == "digit"]
    if kind == "control":
        return gold
    if kind == "change_digit":
        cands = [s for s in digit if any(c.isdigit() for c in gold[s[0]:s[1]])]
        if not cands:
            return None
        st, en, _, _ = rng.choice(cands)
        tok = gold[st:en]
        pos = [i for i, c in enumerate(tok) if c.isdigit() and not (i == 0 and len(tok) > 1)] or \
              [i for i, c in enumerate(tok) if c.isdigit()]
        i = rng.choice(pos)
        new = str((int(tok[i]) + rng.choice([1, 2, 3, 7])) % 10)
        return gold[:st] + tok[:i] + new + tok[i + 1:] + gold[en:]
    if kind == "transpose_digits":
        for st, en, _, _ in rng.sample(digit, len(digit)):
            tok = gold[st:en]
            js = [j for j in range(len(tok) - 1) if tok[j].isdigit() and tok[j + 1].isdigit() and tok[j] != tok[j + 1]]
            if js:
                j = rng.choice(js)
                return gold[:st] + tok[:j] + tok[j + 1] + tok[j] + tok[j + 2:] + gold[en:]
        return None
    if kind in ("drop_last", "drop_nonlast"):
        if len(spans) < 2:
            return None
        s = spans[-1] if kind == "drop_last" else rng.choice(spans[:-1])
        return _tidy(_splice(gold, [(s[0], s[1], "")]))
    if kind == "add_number":
        if not spans:
            return None
        st, en, _, _ = rng.choice(spans)
        return gold[:en] + " " + rng.choice(["12", "40", "7", "250"]) + gold[en:]
    if kind == "reorder":
        pairs = [(a, b) for a in range(len(spans)) for b in range(a + 1, len(spans))
                 if spans[a][2] != spans[b][2] and spans[a][3] == spans[b][3]]
        if not pairs:
            return None
        a, b = rng.choice(pairs)
        sa, sb = spans[a], spans[b]
        return _splice(gold, [(sa[0], sa[1], gold[sb[0]:sb[1]]), (sb[0], sb[1], gold[sa[0]:sa[1]])])
    if kind == "k_drop":
        for st, en, _, k in digit:
            if gold[en - 1].lower() in "kmb" and gold[en - 1].isalpha():
                return gold[:en - 1] + gold[en:]
        return None
    if kind == "word_change":
        for st, en, _, k in [s for s in spans if s[3] == "word"]:
            w = gold[st:en].lower()
            parts = w.replace("-", " ").split()
            for p in parts:
                if p in SWAP_WORD:
                    return gold[:st] + w.replace(p, SWAP_WORD[p], 1) + gold[en:]
        return None
    if kind == "digits_to_words":
        for st, en, v, k in digit:
            if k == "digit" and gold[st:en] in WORDS and not gold[en:en + 1].isalpha():
                return gold[:st] + WORDS[gold[st:en]] + gold[en:]
        return None
    if kind == "expand_k":
        for st, en, v, k in digit:
            if gold[en - 1] in "kK":
                return gold[:st] + format(int(v), ",") + gold[en:]
        return None
    if kind == "percent_symbol":
        if " percent" in gold:
            import re
            return re.sub(r"(\d(?:\.\d+)?) percent", r"\1%", gold, count=1) if re.search(r"\d percent", gold) else None
        if "%" in gold:
            return gold.replace("%", " percent", 1)
        return None
    raise ValueError(kind)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", default=str(ROOT / "data/processed/dataset.jsonl"))
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", default=str(ROOT / "data/processed/results"))
    a = ap.parse_args()
    items = [json.loads(l) for l in Path(a.items).read_text().splitlines() if l.strip()]
    items = [i for i in items if i["split"] == a.split]
    rng = random.Random(20261017)
    rows = []
    for it in items:
        for kind, nature in KINDS.items():
            bad = make(kind, it["gold"], rng)
            if bad is None:
                continue
            truth = checkers.label_output(bad, it["gold_values"], it["gold"])
            row = {"id": it["id"], "kind": kind, "nature": nature, "category": it["category"],
                   "correction": it["correction"], "spelled": it["spelled"], "text": bad,
                   "truth_value_error": truth["value_error"], "truth_surface": truth["surface"]}
            for name, fn in analyze.CHECKERS.items():
                row[name + "_accept"] = bool(fn(bad, it["raw"]))
            rows.append(row)
    out = Path(a.out)
    analyze.write_csv(out / f"injected_rows_{a.split}.csv", rows)
    # summary: reject rate per kind x checker (and by correction stratum for the drop kinds)
    summ = []
    for key in (("kind",), ("kind", "correction"), ("kind", "spelled")):
        groups = {}
        for r in rows:
            groups.setdefault(tuple(r[k] for k in key), []).append(r)
        for g, rs in sorted(groups.items()):
            d = dict(zip(key, g)); d["by"] = "+".join(key); d["n"] = len(rs)
            d["nature"] = rs[0]["nature"] if len(key) == 1 else ""
            d["truth_disagrees_with_intent"] = sum(1 for r in rs if (r["nature"] == "v") != (r["truth_value_error"] != "none"))
            for name in analyze.CHECKERS:
                d[name + "_reject_rate"] = sum(1 for r in rs if not r[name + "_accept"]) / len(rs)
            summ.append(d)
    keys = ["by", "kind", "correction", "spelled", "n", "nature", "truth_disagrees_with_intent"] + \
           [n + "_reject_rate" for n in analyze.CHECKERS]
    summ = [{k: s.get(k, "") for k in keys} for s in summ]
    analyze.write_csv(out / f"injected_summary_{a.split}.csv", summ)
    print(f"{len(rows)} injected texts -> {out}")


if __name__ == "__main__":
    main()
