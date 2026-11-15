import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import guard_v2 as g

G3, G4 = g.make_g3(1), g.make_g4(1)
SRC = "the rate is 6.5 no wait 6.75 percent"


def test_applied_correction_passes_all():
    out = "The rate is 6.75 percent."
    assert g.g2(out, SRC) and G3(out, SRC) and G4(out, SRC)


def test_wrong_number_kept_fails_all():
    out = "The rate is 6.5 percent."
    assert not g.g2(out, SRC) and not G3(out, SRC) and not G4(out, SRC)


def test_ignored_correction_only_g4_sees_it():
    out = "The rate is 6.5, no wait, 6.75 percent."
    assert g.g2(out, SRC) and G3(out, SRC) and not G4(out, SRC)


def test_cue_anywhere_blind_spot_closed_by_g3():
    src = "the rate is actually 6.5 percent and the fee is 2 points and 30 years"
    out = "The rate is 6.5 percent and 30 years."
    assert g.g2(out, src) and not G3(out, src)


def test_harmless_rewrite_accepted_by_v2_variants():
    src, out = "meet at 3 then pay 2 hours", "Meet at three then pay two hours."
    assert g.g2(out, src) and G3(out, src) and G4(out, src)


def test_window_matters():
    src = "set it to 6.5 no wait uh really 6.75"          # two words between the cue and the new number
    out = "Set it to 6.75."
    assert not g.make_g4(1)(out, src)                     # too narrow: no pair is seen, so the drop looks wrong
    assert g.make_g4(3)(out, src)
