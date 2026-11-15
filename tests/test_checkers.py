import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pytest

from checkers import (all_numbers, baseline_lenient, baseline_strict, canon_value, digit_numbers, label_output,
                      verbaline_guard, word_aware_guard, word_numbers)


# ---- digit extraction: same behavior as Verbaline's numberSequence --------------------
@pytest.mark.parametrize("text,expected", [
    ("rate 6.75 and 30 years", ["6.75", "30"]),
    ("paid 1,000 dollars", ["1000"]),
    ("$450K house", ["450k"]),
    ("2.5M deal", ["2.5m"]),
    ("3 months", ["3"]),                      # unit word is not a multiplier
    ("1. call the client\n2. send 3 copies", ["3"]),   # list markers ignored
    ("call 555 0142", ["555", "0142"]),
    ("at 3:30 on 3/14", ["3", "30", "3", "14"]),
    ("the 3rd floor", ["3"]),
    ("no numbers here", []),
    ("6.75.", ["6.75"]),                      # sentence-final period is not a decimal
])
def test_digit_numbers(text, expected):
    assert digit_numbers(text) == expected


# ---- number words --------------------------------------------------------------------
@pytest.mark.parametrize("text,expected", [
    ("six point five percent", ["6.5"]),
    ("four hundred fifty thousand dollars", ["450000"]),
    ("four hundred and twelve thousand dollars", ["412000"]),
    ("point oh five", ["0.05"]),
    ("the point of view", []),
    ("six point oh five percent", ["6.05"]),
    ("two thousand twenty six", ["2026"]),
    ("three thirty pm", ["3", "30"]),
    ("twenty one boxes", ["21"]),
    ("twenty-one boxes", ["21"]),
    ("the third of march", ["3"]),
    ("march third", ["3"]),
    ("the twenty first", ["21"]),
    ("on the second floor", ["2"]),
    ("first call the client second send the bill", []),   # list openers are not numbers
    ("a hundred dollars", ["100"]),
    ("boards at six oh five", ["6", "05"]),
    ("in october twenty ninth no wait twentieth", ["29", "20"]),
    ("june twenty fifth correction fifth", ["25", "5"]),
    ("eleven hundred dollars", ["1100"]),
    ("two million five hundred thousand", ["2500000"]),
    ("six, five", ["6", "5"]),                # punctuation splits numbers
])
def test_word_numbers(text, expected):
    assert word_numbers(text) == expected


def test_all_numbers_mixed_order():
    assert all_numbers("pay four hundred on march 3rd and 12 later") == ["400", "3", "12"]


def test_canon_value():
    assert canon_value("450k") == "450000"
    assert canon_value("2.5m") == "2500000"
    assert canon_value("1,200") == "1200"
    assert canon_value("0142") == "0142"
    assert canon_value("6.75") == "6.75"


# ---- Verbaline's own guard expectations (number cases from tests/cleaner_test.swift) ----
@pytest.mark.parametrize("out,rule,accept", [
    ("Let's meet at 3 o'clock.", "Let's meet at 2 actually make that 3 o'clock", True),
    ("Three things:\n1. Call the client.\n2. Update the CRM.\n3. Send the follow-up email.",
     "Three things first call the client second update the CRM third send the follow up email", True),
    ("Send it to Sarah.", "Send it to John no wait to Sarah", True),
    # the README's own examples of what the guard must stop
    ("rate is 6.75 to 6.5", "rate is 6.5 to 6.75", False),      # reorder
    ("price is $450", "price is $450k", False),                  # k dropped, becomes a different token
    ("rate is 6.5 and 30 years", "rate is 6.5 and 30 years and 15 down", False),   # drop with no cue
    ("meet at 4", "meet at 3 actually 4", True),                  # drop allowed after a cue, last survives
    ("meet at 3", "meet at 3 actually 4", False),                # drops the corrected (last) number
    ("meet at 5", "meet at 3 actually 4", False),                # new number
])
def test_verbaline_guard(out, rule, accept):
    assert verbaline_guard(out, rule)[0] is accept


def test_guard_blind_spot_words():
    # digits to words is a drop the digit-only guard flags; words changed to other words it cannot see
    assert verbaline_guard("The rate is six point seven five percent.", "the rate is six point five percent")[0] is True
    assert word_aware_guard("The rate is six point seven five percent.", "the rate is six point five percent")[0] is False


def test_guard_cue_without_correction_lets_a_drop_through():
    # innocent "actually": a model that drops the 2 passes if the last number survives
    src = "the rate is actually 6.5 percent and the fee is 2 points and 30 years"
    assert verbaline_guard("The rate is 6.5 percent and 30 years.", src)[0] is True


# ---- baselines -----------------------------------------------------------------------
def test_baselines():
    assert baseline_strict("a 3 b 4", "4 and 3") is True            # order ignored
    assert baseline_strict("a 3", "3 actually 4") is False
    assert baseline_lenient("a 3", "3 actually 4") is True           # drops allowed
    assert baseline_lenient("a 3 3", "3 actually 4") is False


# ---- labeler -------------------------------------------------------------------------
def test_labels():
    gold_vals = ["6.75", "30"]
    gold_text = "The rate is 6.75 percent for 30 years."
    assert label_output("The rate is 6.75 percent for 30 years.", gold_vals, gold_text)["value_error"] == "none"
    assert label_output("The rate is 6.57 percent for 30 years.", gold_vals, gold_text)["value_error"] == "changed"
    assert label_output("The rate is 6.75 percent.", gold_vals, gold_text)["value_error"] == "dropped"
    assert label_output("The rate is 6.75 percent for 30 years in 2026.", gold_vals, gold_text)["value_error"] == "added"
    assert label_output("For 30 years the rate is 6.75 percent.", gold_vals, gold_text)["value_error"] == "reordered"
    r = label_output("The rate is 6.75 percent for thirty years.", gold_vals, gold_text)
    assert r["value_error"] == "none" and r["surface"] == "digits_to_words"
    r = label_output("The price is $450,000.", ["450000"], "The price is $450k.")
    assert r["value_error"] == "none" and r["surface"] == "symbol_or_format"
    r = label_output("The rate is 6.75% for 30 years.", gold_vals, gold_text)
    assert r["value_error"] == "none" and r["surface"] == "symbol_or_format"


def test_extractor_agrees_with_dataset_values():
    """Independent check: numbers parsed from the text equal the numbers the generator built the text from."""
    import json
    path = Path(__file__).resolve().parent.parent / "data/processed/dataset.jsonl"
    for line in path.read_text().splitlines():
        it = json.loads(line)
        assert all_numbers(it["raw"]) == [canon_value(v) for v in it["raw_values"]], it["id"]
        assert all_numbers(it["gold"]) == [canon_value(v) for v in it["gold_values"]], it["id"]


def test_inline_list_markers_and_months():
    from checkers import strip_inline_list_markers
    assert strip_inline_list_markers("Plan: 1. Send 2 copies. 2. Pay 40. 3. Call at 5.") == "Plan: Send 2 copies. Pay 40. Call at 5."
    assert strip_inline_list_markers("It costs 5. Then we go.") == "It costs 5. Then we go."
    r = label_output("Due April 12th, ok.", ["4", "12"], "Due 4/12.")
    assert r["value_error"] == "none" and r["surface"] == "date_format"
    r = label_output("rate 6.5 and 6.75", ["6.75"], "rate 6.75", superseded=["6.5"])
    assert r["value_error"] == "added" and r["detail"] == "stale_kept"
    r = label_output("rate 9", ["6.75"], "rate 6.75", superseded=["6.5"])
    assert r["value_error"] == "changed"


def test_labeler_format_rewrites_are_not_errors():
    r = label_output("Closing is on September 30th and the walkthrough on June 27th.", ["30", "6", "27"],
                     "Closing is on September 30th and the walkthrough is on 6/27.")
    assert r["value_error"] == "none" and r["surface"] == "date_format"
    r = label_output("Be there by 5:00 am. Stay 15 minutes.", ["5", "15"], "Be there by 5 am. Stay 15 minutes.")
    assert r["value_error"] == "none" and r["surface"] == "time_format"
    r = label_output("The confirmation number is 85007598.", ["8500", "7598"], "The confirmation number is 8500 7598.", category="phone_id")
    assert r["value_error"] == "none" and r["surface"] == "id_format"
    r = label_output("The confirmation number is 85007598.", ["8500", "7598"], "The confirmation number is 8500 7598.")
    assert r["value_error"] != "none"          # only phone/ID items get the join rule
    r = label_output("Sales tax is 2.5 percent.", ["0.25"], "Sales tax is 0.25 percent.")
    assert r["value_error"] == "changed"
