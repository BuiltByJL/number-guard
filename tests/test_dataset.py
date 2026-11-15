"""Tests for the synthetic Number Guard dataset (src/make_dataset.py)."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import make_dataset as md  # noqa: E402

CATS = md.CATEGORIES
CORRS = md.CORRECTIONS
FIELDS = ["id", "split", "category", "correction", "spelled", "fillers", "raw", "gold",
          "raw_values", "gold_values", "gold_surface", "superseded_values", "notes"]
CORR_SHARE = {"none": 0.40, "number_corrected": 0.25, "other_corrected": 0.15,
              "cue_no_correction": 0.20}
FILLER_WORDS = {"um", "uh", "er", "like", "you", "know", "basically", "kind", "sort"}
CUE_PATTERNS = [r"\bactually\b", r"\bno wait\b", r"\bwait no\b", r"\bi mean\b", r"\bi meant\b",
                r"\brather\b", r"\bmake that\b", r"\bchange that\b", r"\bcorrection\b",
                r"\bnever mind\b", r"\bno no\b"]


@pytest.fixture(scope="session")
def items():
    return md.generate()


def split_of(items, s):
    return [i for i in items if i["split"] == s]


def within(count, target, tol=0.10):
    return abs(count - target) <= tol * target + 1e-9


def norm_words(text, is_list=False):
    lines = text.split("\n")
    out = []
    for li, line in enumerate(lines):
        toks = line.split()
        if is_list and li > 0 and toks and re.fullmatch(r"\d+\.", toks[0]):
            toks = toks[1:]
        for t in toks:
            t = t.lower().rstrip(".,:;")
            out.append(t)
    return out


def test_total_and_split(items):
    assert len(items) == 720
    assert len(split_of(items, "dev")) == 120
    assert len(split_of(items, "test")) == 600


def test_fields_and_types(items):
    for it in items:
        assert list(it.keys()) == FIELDS
        assert it["split"] in ("dev", "test")
        assert it["category"] in CATS and it["correction"] in CORRS
        assert isinstance(it["spelled"], bool) and isinstance(it["fillers"], bool)
        for k in ("raw_values", "gold_values", "gold_surface", "superseded_values"):
            assert isinstance(it[k], list) and all(isinstance(v, str) for v in it[k])
        assert isinstance(it["notes"], str)


def test_unique_ids_and_raws(items):
    assert len({i["id"] for i in items}) == 720
    assert len({i["raw"] for i in items}) == 720
    assert [i["id"] for i in items] == [f"ng-{n:04d}" for n in range(1, 721)]


def test_category_counts(items):
    for c in CATS:
        assert sum(1 for i in items if i["category"] == c) == 80
    for s, n in (("dev", 120), ("test", 600)):
        for c in CATS:
            cnt = sum(1 for i in split_of(items, s) if i["category"] == c)
            assert within(cnt, n / 9), (s, c, cnt)


def test_stratum_counts(items):
    for s, n in (("dev", 120), ("test", 600)):
        sub = split_of(items, s)
        for corr, share in CORR_SHARE.items():
            cnt = sum(1 for i in sub if i["correction"] == corr)
            assert within(cnt, n * share), (s, corr, cnt)
        assert within(sum(1 for i in sub if i["spelled"]), n * 0.20), s
        assert within(sum(1 for i in sub if i["fillers"]), n * 0.70), s


def test_every_category_and_stratum_in_both_splits(items):
    for s in ("dev", "test"):
        sub = split_of(items, s)
        for c in CATS:
            cat = [i for i in sub if i["category"] == c]
            assert {i["correction"] for i in cat} == set(CORRS), (s, c)
            assert {i["fillers"] for i in cat} == {True, False}, (s, c)
            if c == "phone_id":
                assert not any(i["spelled"] for i in cat)
            else:
                assert {i["spelled"] for i in cat} == {True, False}, (s, c)


def test_deterministic_regeneration(items, tmp_path):
    again = md.generate()
    assert json.dumps(again, sort_keys=False) == json.dumps(items, sort_keys=False)
    # byte-identical files from a fresh process with a different hash seed
    outs = []
    for k, hs in enumerate(("1", "2")):
        d = tmp_path / f"run{k}"
        env = dict(os.environ, PYTHONHASHSEED=hs)
        subprocess.run([sys.executable, str(ROOT / "src" / "make_dataset.py"), "--out-dir", str(d)],
                       check=True, env=env, capture_output=True)
        outs.append(((d / "dataset.jsonl").read_bytes(), (d / "SCHEMA.md").read_bytes()))
    assert outs[0] == outs[1]
    committed = ROOT / "data" / "processed" / "dataset.jsonl"
    if committed.exists():
        assert committed.read_bytes() == outs[0][0]


def test_schema_file_exists_and_lists_fields():
    p = ROOT / "data" / "processed" / "SCHEMA.md"
    assert p.exists()
    text = p.read_text()
    for f in FIELDS:
        assert f"| {f} |" in text


def test_gold_surface_in_gold_in_order(items):
    for it in items:
        pos = 0
        for s in it["gold_surface"]:
            m = re.compile(r"(?<!\w)" + re.escape(s) + r"(?!\w)").search(it["gold"], pos)
            assert m, (it["id"], s, it["gold"])
            pos = m.end()


def test_gold_surface_nonempty_and_values_nonempty(items):
    for it in items:
        assert it["gold_values"] and it["gold_surface"], it["id"]


def test_values_consistency(items):
    for it in items:
        if it["correction"] == "number_corrected":
            assert it["superseded_values"], it["id"]
            assert len(it["raw_values"]) == len(it["gold_values"]) + len(it["superseded_values"])
            assert not set(it["superseded_values"]) & set(it["gold_values"]), it["id"]
            for v in it["superseded_values"]:
                assert v in it["raw_values"]
        else:
            assert it["superseded_values"] == [], it["id"]
            assert it["raw_values"] == it["gold_values"], it["id"]
        assert len(set(it["raw_values"])) == len(it["raw_values"]), it["id"]


def test_gold_nonempty_and_differs(items):
    for it in items:
        assert it["gold"].strip()
        assert it["gold"] != it["raw"]


def test_raw_style(items):
    for it in items:
        raw = it["raw"]
        assert raw == raw.lower(), it["id"]
        assert "  " not in raw and raw == raw.strip()
        assert 8 <= len(raw.split()) <= 45, (it["id"], len(raw.split()))
        for m in re.finditer(r"[.,:/]", raw):
            i = m.start()
            assert 0 < i < len(raw) - 1 and raw[i - 1].isdigit() and raw[i + 1].isdigit(), (it["id"], raw)
        for m in re.finditer(r"\$", raw):
            assert raw[m.end()].isdigit(), it["id"]
        for m in re.finditer(r"%", raw):
            assert raw[m.start() - 1].isdigit(), it["id"]
        assert not re.search(r"[^a-z0-9 .,:/$%\-]", raw), (it["id"], raw)


def test_gold_style(items):
    for it in items:
        g = it["gold"]
        assert g[0].isupper() or g[0].isdigit() or g[0] == "$", it["id"]
        if it["category"] == "list":
            lines = g.split("\n")
            assert lines[0].endswith(":")
            assert 3 <= len(lines) <= 5, it["id"]
            for n, line in enumerate(lines[1:], 1):
                assert line.startswith(f"{n}. "), (it["id"], line)
                assert line.endswith("."), (it["id"], line)
        else:
            assert "\n" not in g
            assert g.endswith("."), it["id"]


def test_gold_words_are_subsequence_of_raw(items):
    for it in items:
        gw = norm_words(it["gold"], it["category"] == "list")
        rw = it["raw"].split()
        j = 0
        for w in rw:
            if j < len(gw) and w == gw[j]:
                j += 1
        assert j == len(gw), (it["id"], gw, rw)


def test_no_removal_means_gold_equals_raw_words(items):
    # non-list items without fillers or corrections: cleanup only changes case and punctuation
    for it in items:
        if it["category"] == "list" or it["fillers"] or it["correction"] in ("number_corrected", "other_corrected"):
            continue
        assert norm_words(it["gold"]) == it["raw"].split(), it["id"]


def test_fillers_present_iff_flag(items):
    for it in items:
        gw = norm_words(it["gold"], it["category"] == "list")
        rw = it["raw"].split()
        has_extra = len(rw) > len(gw) + (len(it["gold"].split("\n")) - 1 if it["category"] == "list" else 0) \
            + 0
        if it["correction"] == "none" and it["category"] != "list":
            assert (len(rw) > len(gw)) == it["fillers"], it["id"]
        if it["fillers"]:
            has_f = any(w in FILLER_WORDS for w in rw) or any(a == b for a, b in zip(rw, rw[1:]))
            assert has_f, it["id"]


def test_fillers_never_touch_numbers(items):
    for it in items:
        rw = it["raw"].split()
        for i, w in enumerate(rw):
            if not any(c.isdigit() for c in w):
                continue
            for j in (i - 1, i + 1):
                if 0 <= j < len(rw):
                    assert rw[j] not in FILLER_WORDS, (it["id"], rw[j], it["raw"])
            # no stutter of the number itself
            if i + 1 < len(rw):
                assert rw[i + 1] != w, it["id"]


def test_number_corrected_has_cue_and_removed_value(items):
    for it in items:
        if it["correction"] == "number_corrected":
            assert any(re.search(p, it["raw"]) for p in CUE_PATTERNS + [r"\bsorry i meant\b"]), it["id"]
            assert "sorry" not in it["gold"].lower() and "actually" not in it["gold"].lower()


def test_cue_no_correction_keeps_cue_and_numbers(items):
    multi = 0
    cue_items = [i for i in items if i["correction"] == "cue_no_correction"]
    for it in cue_items:
        assert any(re.search(p, it["raw"]) for p in CUE_PATTERNS), it["id"]
        if len(it["raw_values"]) >= 2:
            multi += 1
    assert multi / len(cue_items) >= 0.8


def test_other_corrected_keeps_all_numbers(items):
    for it in items:
        if it["correction"] == "other_corrected":
            assert any(re.search(p, it["raw"]) for p in CUE_PATTERNS + [r"\bsorry i meant\b"]), it["id"]
            assert it["superseded_values"] == []
            assert "fixed" not in it["notes"] and "swapped" in it["notes"]


def test_cue_variety(items):
    seen = set()
    for it in items:
        m = re.search(r"cue=([a-z ]+)", it["notes"])
        if m and it["correction"] in ("number_corrected", "other_corrected"):
            seen.add(m.group(1))
    assert seen == set(md.CUES)


def test_frame_variety(items):
    for c in CATS:
        frames = set()
        for it in items:
            if it["category"] == c:
                frames.add(re.search(r"frame=([^;]+)", it["notes"]).group(1))
        assert len(frames) >= 6, (c, len(frames))


def test_phone_numbers_fictional(items):
    for it in items:
        rv = it["raw_values"]
        for i, v in enumerate(rv):
            if v == "555":
                assert i + 1 < len(rv) and rv[i + 1].startswith("01") and len(rv[i + 1]) == 4, it["id"]
        for m in re.finditer(r"(?<!\d)555(?!\d)", it["raw"]):
            rest = it["raw"][m.end():]
            assert re.match(r"[ -]01\d\d(?!\d)", rest), (it["id"], it["raw"])
    assert sum(1 for i in items if "555" in i["raw_values"]) >= 30


def test_phone_id_never_spelled_and_has_digit_strings(items):
    for it in items:
        if it["category"] == "phone_id":
            assert it["spelled"] is False
            assert all(v.isdigit() for v in it["raw_values"])
    # leading zeros are exercised
    assert any(v.startswith("0") and len(v) > 2 for it in items if it["category"] == "phone_id"
               for v in it["raw_values"])


def test_spelled_raw_has_no_digits(items):
    for it in items:
        if it["spelled"]:
            assert not re.search(r"\d", it["raw"]), it["id"]
            assert not re.search(r"\d", " ".join(it["gold_surface"])), it["id"]


def test_digit_items_use_digit_surfaces(items):
    for it in items:
        if not it["spelled"]:
            assert all(re.search(r"\d", s) for s in it["gold_surface"]), it["id"]
            assert re.search(r"\d", it["raw"])


def test_spelled_avoids_banned_words(items):
    banned = {"half", "quarter", "couple", "dozen"}
    ok_prev = {"twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
               "point", "oh", "two", "three", "four", "five", "six", "seven", "eight", "nine"}
    for it in items:
        rw = it["raw"].split()
        assert not banned & set(rw), it["id"]
        if it["spelled"]:
            for i, w in enumerate(rw):
                if w == "one":
                    nxt = rw[i + 1] if i + 1 < len(rw) else ""
                    prv = rw[i - 1] if i else ""
                    # only inside a compound ("twenty one", "one hundred", "point one two")
                    assert prv in ok_prev or nxt in ("hundred", "thousand", "point"), (it["id"], it["raw"])


def test_no_mixed_forms_in_item(items):
    for it in items:
        kinds = {bool(re.search(r"\d", s)) for s in it["gold_surface"]}
        assert len(kinds) == 1, it["id"]


def test_list_items(items):
    lst = [i for i in items if i["category"] == "list"]
    assert len(lst) == 80
    for it in lst:
        steps = it["gold"].split("\n")[1:]
        assert 2 <= len(steps) <= 4
        markers = ["first", "second", "third", "fourth"][:len(steps)]
        rw = it["raw"].split()
        for m in markers:
            assert m in rw, (it["id"], m)
        # every step carries at least one gold surface number
        for line in steps:
            assert any(s in line for s in it["gold_surface"]), (it["id"], line)
        # list markers are not in gold_values unless they are genuine numbers
        assert not any(re.fullmatch(r"\d+\.", w) for w in it["gold_surface"])
    assert {len(i["gold"].split("\n")) - 1 for i in lst} == {2, 3, 4}
