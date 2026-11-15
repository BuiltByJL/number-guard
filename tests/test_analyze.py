import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import analyze


def test_wilson_and_mcnemar():
    lo, hi = analyze.wilson(0, 100)
    assert lo == 0.0 and 0.03 < hi < 0.05
    assert analyze.mcnemar_exact(0, 0) == 1.0
    assert analyze.mcnemar_exact(10, 0) < 0.01
    assert analyze.mcnemar_exact(5, 5) == 1.0


def test_score_rows_and_summary():
    items = {
        "a": {"id": "a", "raw": "rate 6.5 actually 6.75 percent", "gold": "Rate 6.75 percent.", "gold_values": ["6.75"],
              "category": "rate", "correction": "number_corrected", "spelled": False, "split": "test"},
        "b": {"id": "b", "raw": "pay 30 dollars", "gold": "Pay 30 dollars.", "gold_values": ["30"],
              "category": "money", "correction": "none", "spelled": False, "split": "test"},
    }
    runs = [
        {"id": "a", "model": "m", "condition": "full", "output": "Rate 6.75 percent.", "error": ""},
        {"id": "b", "model": "m", "condition": "full", "output": "Pay 40 dollars.", "error": ""},
        {"id": "b", "model": "m2", "condition": "full", "output": "", "error": "boom"},
    ]
    rows = analyze.score_rows(items, runs)
    assert rows[0]["is_error"] is False and rows[1]["is_error"] is True and rows[2]["usable"] is False
    assert rows[0]["B1_strict_accept"] is False      # strict baseline rejects a legitimate correction
    assert rows[0]["G_verbaline_accept"] is True
    assert rows[1]["G_verbaline_accept"] is False
    summ = analyze.summarize(rows, ("model", "condition"))
    m = [s for s in summ if s["model"] == "m"][0]
    assert m["err_k"] == 1 and m["err_n"] == 2 and m["G_verbaline_caught"] == 1 and m["B1_strict_false_alarms"] == 1
