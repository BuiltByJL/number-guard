"""EXPLORATORY improved guards (post-lock; not part of the pre-registered predictions).

Code drafted with Claude (AI); directed by Jayden Ling. Oct 18, 2026.

Three variants, each a small change to the number guard G in checkers.py. All compare numbers at value level.
  G2  normalize:      read number words too, accept harmless rewrites ("3" to "three", "5" to "5:00",
                      "June 5th" for 6/5). Keeps G's rule that a number may vanish if a cue word appears ANYWHERE.
  G3  per-number cue: G2, but a number may vanish only if it sits right before a correction cue and the number
                      right after the cue survives ("6.5 no wait 6.75": 6.5 may go, 6.75 must stay).
  G4  expected fix:   G3, plus the old number must actually be gone: after "a cue b", the output must hold b and
                      not a. This is the only variant that can see an ignored correction.
"right before / right after" means within `window` words (tuned on the dev split only).

None of this changes Verbaline. Any change to the real app would be Jayden's decision.
"""
from __future__ import annotations

import re
from collections import Counter
from itertools import combinations

import checkers

_WORD_RX = re.compile(r"\S+")


def source_structure(source: str, window: int):
    """Numbers in the source (value level) and the (old, new) pairs around correction cues."""
    spans = checkers.number_spans(source)
    words = [(m.start(), m.end()) for m in _WORD_RX.finditer(source)]
    between = lambda lo, hi: sum(1 for ws, we in words if ws >= lo and we <= hi)
    pairs, used = [], set()
    for m in checkers.CORRECTION_CUE_RX.finditer(source):
        cs, ce = m.start(), m.end()
        a = None
        for i in range(len(spans) - 1, -1, -1):
            if spans[i][1] <= cs and i not in used:
                if between(spans[i][1], cs) <= window:
                    a = i
                break
        b = None
        for i, sp in enumerate(spans):
            if sp[0] >= ce:
                if between(ce, sp[0]) <= window:
                    b = i
                break
        if a is not None and b is not None:
            pairs.append((a, b)); used.add(a)
    return [s[2] for s in spans], pairs


def output_variants(output: str):
    """Value lists for an output, plus value-preserving rewrites: ':00' removed, month names read as numbers."""
    base = checkers.strip_inline_list_markers(output)
    seen, out = set(), []
    for t0 in (base, checkers._TIME_ZERO_RX.sub(r"\1", base)):
        for t, _ in checkers._month_variants(t0):
            v = tuple(checkers.all_numbers(t))
            if v not in seen:
                seen.add(v); out.append(list(v))
    return out


def _subseq(a, b):
    return checkers._is_subsequence(a, b)


def g2(output: str, source: str) -> bool:
    spoken = checkers.all_numbers(source)
    return any(checkers._guard_logic(v, spoken, source)[0] for v in output_variants(output))


def _g3_ok(written, vals, pairs, enforce_fix):
    if not _subseq(written, vals):
        return False
    cw, cs = Counter(written), Counter(vals)
    old = Counter(vals[a] for a, b in pairs)
    if enforce_fix:
        expected = cs - old
        return cw == expected
    dropped = cs - cw
    # a drop is allowed only if it is an old number whose replacement survived
    allowed = Counter(vals[a] for a, b in pairs if cw[vals[b]] > 0)
    return all(dropped[v] <= allowed[v] for v in dropped)


def make_g3(window: int):
    def g3(output: str, source: str) -> bool:
        vals, pairs = source_structure(source, window)
        return any(_g3_ok(v, vals, pairs, False) for v in output_variants(output))
    return g3


def make_g4(window: int):
    def g4(output: str, source: str) -> bool:
        vals, pairs = source_structure(source, window)
        return any(_g3_ok(v, vals, pairs, True) for v in output_variants(output))
    return g4
