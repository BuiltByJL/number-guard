"""Number checkers for the Number Guard study.

Code drafted with Claude (AI); directed by Jayden Ling.

Three checkers decide "accept or reject this model output" and one labeler says what really happened.

  baseline_strict   B1: the digit strings in the output are exactly the digit strings in the input (same multiset).
  baseline_lenient  B2: no digit string appears in the output more often than in the input (drops allowed).
  verbaline_guard   G : the NUMBER PART of Verbaline's guard (src/TextCleaner.swift, LLMGuard.check, read Oct 16, 2026),
                        ported line for line. The other parts of that guard (assistant-opener, length, question,
                        vocabulary checks) are NOT ported and are not studied here.
  word_aware_guard  W : the same logic as G, but it also sees numbers spelled as words. Exploratory fix, not Verbaline's.

The labeler (`label_output`) compares a model output to the gold numbers built into the dataset. It is the "truth".
"""
from __future__ import annotations

import re
from collections import Counter
from decimal import Decimal

# --------------------------------------------------------------------------------------
# Digit numbers: a faithful port of Verbaline's numberSequence()
# --------------------------------------------------------------------------------------
# Swift: \d+(?:[.,]\d+)*(?:[kKmMbB](?!\p{L}))?   (letter lookahead = any Unicode letter)
DIGIT_PATTERN = r"\d+(?:[.,]\d+)*(?:[kKmMbB](?![^\W\d_]))?"
_DIGIT_RX = re.compile(DIGIT_PATTERN)
# Swift: ^\s*(?:\d+[.)]|[-•*])\s+   with anchorsMatchLines
_LIST_MARKER_RX = re.compile(r"^\s*(?:\d+[.)]|[-•*])\s+", re.MULTILINE)

# Swift correctionCueRX, same words, case-insensitive
CORRECTION_CUE_RX = re.compile(
    r"\b(actually|no wait|wait no|wait,? no|i mean|i meant|or rather|rather|make that|change that|correction|"
    r"sorry,? i meant|never ?mind|let me rephrase|no,? no)\b",
    re.IGNORECASE,
)


def strip_list_markers(s: str) -> str:
    return _LIST_MARKER_RX.sub("", s)


def digit_numbers(s: str) -> list[str]:
    """Numbers written in digits, in order ("1,000" -> "1000", "450K" -> "450k"), list markers ignored."""
    stripped = strip_list_markers(s)
    return [m.group(0).replace(",", "").lower() for m in _DIGIT_RX.finditer(stripped)]


def _is_subsequence(a: list[str], b: list[str]) -> bool:
    j = 0
    for x in a:
        try:
            k = b.index(x, j)
        except ValueError:
            return False
        j = k + 1
    return True


# --------------------------------------------------------------------------------------
# Number words ("six point five", "four hundred fifty thousand", "march third")
# --------------------------------------------------------------------------------------
_UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine".split())}
_TEENS = {w: 10 + i for i, w in enumerate(
    "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 20 + 10 * i for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}
_SCALES = {"thousand": 10**3, "million": 10**6, "billion": 10**9}
_DIGIT_WORDS = dict(_UNITS)
_DIGIT_WORDS["oh"] = 0

_ORD_UNITS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7,
              "eighth": 8, "ninth": 9}
_ORD_TEENS = {"tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15,
              "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19}
_ORD_TENS = {"twentieth": 20, "thirtieth": 30, "fortieth": 40, "fiftieth": 50, "sixtieth": 60,
             "seventieth": 70, "eightieth": 80, "ninetieth": 90}
_ALL_ORD = {**_ORD_UNITS, **_ORD_TEENS, **_ORD_TENS}

_MONTHS = {"january", "february", "march", "april", "may", "june", "july", "august", "september",
           "october", "november", "december"}
# An ordinal word is a number only in dates and counts like "the third of March", "second floor".
# Spoken-list openers ("first call the client, second ...") are structure, not numbers.
_ORD_FOLLOWERS = {"floor", "attempt", "try", "time", "place", "row", "grade", "anniversary", "birthday",
                  "quarter", "edition", "of", "avenue", "street", "installment", "payment", "draft", "round"}
_ORD_PRECEDERS = _MONTHS | {"the", "wait", "mean", "meant", "that", "rather", "mind", "correction", "actually",
                            "on", "by", "until", "before", "after", "in", "to"}

_TOKEN_RX = re.compile(DIGIT_PATTERN + r"|[A-Za-z']+")
_GAP_OK_RX = re.compile(r"^[\s\-]*$")


def _consume_integer(words: list[str], i: int) -> tuple[int | None, int, bool]:
    """Read one number starting at words[i]. Returns (value, next_index, ended_with_ordinal)."""
    n = len(words)
    total = cur = 0
    last = None  # 'unit' 'teen' 'ten' 'hund' 'scale'
    j = i
    if j < n and words[j] == "a" and j + 1 < n and (words[j + 1] == "hundred" or words[j + 1] in _SCALES):
        cur, last, j = 1, "unit", j + 1
    start = j
    while j < n:
        t = words[j]
        if t == "and" and last in ("hund", "scale") and j + 1 < n and (
                words[j + 1] in _UNITS or words[j + 1] in _TEENS or words[j + 1] in _TENS):
            j += 1
            continue
        if t in _UNITS:
            v = _UNITS[t]
            if last is None or last in ("hund", "scale") or (last == "ten" and v >= 1):
                cur += v; last = "unit"; j += 1; continue
            break
        if t in _TEENS:
            if last in (None, "hund", "scale"):
                cur += _TEENS[t]; last = "teen"; j += 1; continue
            break
        if t in _TENS:
            if last in (None, "hund", "scale"):
                cur += _TENS[t]; last = "ten"; j += 1; continue
            break
        if t == "hundred":
            if last in ("unit", "teen"):
                cur *= 100; last = "hund"; j += 1; continue
            break
        if t in _SCALES:
            if last in ("unit", "teen", "ten", "hund"):
                total += cur * _SCALES[t]; cur = 0; last = "scale"; j += 1; continue
            break
        if t in _ALL_ORD:
            # "twenty first" -> 21 ; a bare ordinal is decided by the caller
            if last == "ten" and (t in _ORD_UNITS):
                cur += _ORD_UNITS[t]; j += 1
                return total + cur, j, True
            if last is None:
                return _ALL_ORD[t], j + 1, True
            break
        break
    if j == start and last is None:
        return None, i, False
    return total + cur, j, False


def _word_numbers_in(text_tokens: list[tuple[str, int, int]]) -> list[tuple[int, int, str]]:
    """Scan word tokens, return (start_char, end_char, value) for each number found in words."""
    out: list[tuple[int, int, str]] = []
    words = [t[0].lower() for t in text_tokens]
    n = len(words)
    i = 0
    while i < n:
        w = words[i]
        starts_number = (w in _UNITS or w in _TEENS or w in _TENS or w in _ALL_ORD or w == "a" or w == "point"
                         or w == "oh")
        # "six oh five": "oh" + a digit word 1-9 is the two-character string "05" (times, IDs)
        if w == "oh":
            if i + 1 < n and words[i + 1] in _UNITS and _UNITS[words[i + 1]] >= 1:
                out.append((text_tokens[i][1], text_tokens[i + 1][2], f"0{_UNITS[words[i + 1]]}"))
                i += 2
            else:
                i += 1
            continue
        if not starts_number:
            i += 1
            continue
        # a bare "point" starts a decimal only if digit words follow ("point five" -> 0.5)
        if w == "point":
            k = i + 1
            digits = ""
            while k < n and words[k] in _DIGIT_WORDS:
                digits += str(_DIGIT_WORDS[words[k]])
                k += 1
            if digits:
                out.append((text_tokens[i][1], text_tokens[k - 1][2], f"0.{digits}"))
                i = k
            else:
                i += 1
            continue
        val, j, ordinal = _consume_integer(words, i)
        if val is None:
            i += 1
            continue
        # the tokens i..j-1 must be separated only by spaces/hyphens (no punctuation between)
        # (checked by the caller, which builds tokens per punctuation-free run)
        # ordinal context rule for bare ordinals
        if ordinal and j == i + 1 and val <= 9:
            prev = words[i - 1] if i > 0 else ""
            nxt = words[j] if j < n else ""
            if not (prev in _ORD_PRECEDERS or nxt in _ORD_FOLLOWERS):
                i = j
                continue
        text = str(val)
        # decimal part: "point" + digit words
        if not ordinal and j < n and words[j] == "point":
            k = j + 1
            digits = ""
            while k < n and words[k] in _DIGIT_WORDS:
                digits += str(_DIGIT_WORDS[words[k]])
                k += 1
            if digits:
                text = f"{val}.{digits}"
                j = k
        out.append((text_tokens[i][1], text_tokens[j - 1][2], text))
        i = j
    return out


def _runs(text: str) -> list[list[tuple[str, int, int]]]:
    """Split the word tokens of `text` into runs where consecutive tokens are separated by only spaces/hyphens."""
    runs: list[list[tuple[str, int, int]]] = []
    cur: list[tuple[str, int, int]] = []
    prev_end = None
    for m in _TOKEN_RX.finditer(text):
        tok = m.group(0)
        is_word = tok[0].isalpha() or tok[0] == "'"
        if not is_word:
            if cur:
                runs.append(cur); cur = []
            prev_end = m.end()
            continue
        if cur and prev_end is not None and not _GAP_OK_RX.match(text[prev_end:m.start()]):
            runs.append(cur); cur = []
        cur.append((tok, m.start(), m.end()))
        prev_end = m.end()
    if cur:
        runs.append(cur)
    return runs


def canon_value(token: str) -> str:
    """Value-level form: commas gone, k/m/b expanded, leading zeros of ID-like strings kept."""
    t = token.replace(",", "").lower()
    mult = {"k": 10**3, "m": 10**6, "b": 10**9}.get(t[-1:])
    if mult:
        d = Decimal(t[:-1]) * mult
        return str(int(d)) if d == d.to_integral_value() else format(d, "f")
    return t


def all_numbers(s: str) -> list[str]:
    """Digit numbers AND number words, in order of appearance, in value-level form."""
    stripped = strip_list_markers(s)
    found: list[tuple[int, str]] = []
    for m in _DIGIT_RX.finditer(stripped):
        found.append((m.start(), canon_value(m.group(0))))
    for run in _runs(stripped):
        for start, _end, val in _word_numbers_in(run):
            found.append((start, val))
    found.sort()
    return [v for _, v in found]


def word_numbers(s: str) -> list[str]:
    """Only the numbers written as words (value form), in order."""
    stripped = strip_list_markers(s)
    found: list[tuple[int, str]] = []
    for run in _runs(stripped):
        for start, _end, val in _word_numbers_in(run):
            found.append((start, val))
    found.sort()
    return [v for _, v in found]


def number_spans(s: str) -> list[tuple[int, int, str, str]]:
    """(start, end, value, kind) for every number in `s`, kind 'digit' or 'word', in text order.
    Used by the injected-error test; list markers are NOT stripped here (offsets stay valid)."""
    found: list[tuple[int, int, str, str]] = []
    for m in _DIGIT_RX.finditer(s):
        found.append((m.start(), m.end(), canon_value(m.group(0)), "digit"))
    for run in _runs(s):
        for start, end, val in _word_numbers_in(run):
            found.append((start, end, val, "word"))
    found.sort()
    # drop digit spans that are list markers ("1." at the start of a line)
    markers = {(m.start(), m.start() + len(m.group(0).rstrip()))
               for m in _LIST_MARKER_RX.finditer(s)}
    out = []
    for st, en, v, k in found:
        if k == "digit" and any(ms <= st < me for ms, me in markers):
            continue
        out.append((st, en, v, k))
    return out


_INLINE_MARKER_RX = re.compile(r"(?:(?<=^)|(?<=[:\s]))(\d{1,2})[.)]\s+(?=\S)")
_MONTH_NUMBERS = {m: i + 1 for i, m in enumerate(
    "january february march april may june july august september october november december".split())}
_MONTH_RX = re.compile(r"\b(" + "|".join(_MONTH_NUMBERS) + r")\b(?=\s+\d)", re.IGNORECASE)


def strip_inline_list_markers(s: str) -> str:
    """Remove "1. ... 2. ... 3. ..." markers even when a model put the list on one line.
    Only a run numbered 1, 2, ... k (k >= 2) in order is removed, so "costs 5. Then" is left alone."""
    ms = list(_INLINE_MARKER_RX.finditer(s))
    keep, want = [], 1
    for m in ms:
        if int(m.group(1)) == want:
            keep.append(m); want += 1
    if len(keep) < 2:
        return s
    out, last = [], 0
    for m in keep:
        out.append(s[last:m.start()]); last = m.end()
    out.append(s[last:])
    return "".join(out)


def numbers_for_labeling(s: str, months_as_numbers: bool = False) -> list[str]:
    """Value-level numbers for the labeler: like all_numbers, plus inline list markers removed and, optionally,
    a month name directly before a day number counted as the month's number ("June 5th" -> 6, 5)."""
    t = strip_inline_list_markers(s)
    if months_as_numbers:
        t = _MONTH_RX.sub(lambda m: str(_MONTH_NUMBERS[m.group(1).lower()]) + " ", t)
    return all_numbers(t)


# --------------------------------------------------------------------------------------
# The checkers: True = accept the model output, False = reject (fall back to plain cleanup)
# --------------------------------------------------------------------------------------
def baseline_strict(output: str, source: str) -> bool:
    return Counter(digit_numbers(output)) == Counter(digit_numbers(source))


def baseline_lenient(output: str, source: str) -> bool:
    diff = Counter(digit_numbers(output)) - Counter(digit_numbers(source))
    return sum(diff.values()) == 0


def _guard_logic(written: list[str], spoken: list[str], source: str) -> tuple[bool, str]:
    if not _is_subsequence(written, spoken):
        return False, "changes, adds or reorders numbers"
    if len(written) < len(spoken):
        if CORRECTION_CUE_RX.search(source) is None:
            return False, "drops a number without a spoken correction"
        if spoken and spoken[-1] not in written:
            return False, "drops the corrected number"
    return True, ""


def verbaline_guard(output: str, source: str) -> tuple[bool, str]:
    """Number part of Verbaline's LLMGuard.check (digits only). Returns (accept, reason)."""
    return _guard_logic(digit_numbers(output), digit_numbers(source), source)


def word_aware_guard(output: str, source: str) -> tuple[bool, str]:
    """Same logic, but numbers spelled as words count too (value-level form)."""
    return _guard_logic(all_numbers(strip_inline_list_markers(output)), all_numbers(source), source)


# --------------------------------------------------------------------------------------
# The labeler: what actually happened to the numbers, judged against the gold numbers
# --------------------------------------------------------------------------------------
def _canon_list(values: list[str]) -> list[str]:
    return [canon_value(v) for v in values]


_TIME_ZERO_RX = re.compile(r"(?<![\d:])(\d{1,2}):00(?!\d)")
_ID_JOIN_RX = re.compile(r"(?<=\d)[ \-](?=\d)")


def _month_variants(text: str):
    """Yield (text, converted_any) where each subset of 'Month <day>' phrases has its month turned into a number."""
    ms = list(_MONTH_RX.finditer(text))[:6]
    from itertools import combinations
    for r in range(len(ms) + 1):
        for subset in combinations(ms, r):
            t, last, parts = text, 0, []
            for m in subset:
                parts.append(text[last:m.start()]); parts.append(str(_MONTH_NUMBERS[m.group(1).lower()]) + " "); last = m.end()
            parts.append(text[last:])
            yield "".join(parts), r > 0


def label_output(output: str, gold_values: list[str], gold_text: str, superseded: list[str] | None = None,
                 category: str | None = None) -> dict:
    """Judge one model output against the gold numbers (value level), plus a separate surface-format note.

    value_error: none | changed | dropped | added | reordered   (several may combine into 'changed')
    detail: 'stale_kept' when the extra numbers are exactly numbers the speaker corrected away (needs `superseded`)
    surface: same | digits_to_words | words_to_digits | symbol_or_format | date_format | time_format | id_format
    Value-preserving rewrites that are NOT errors: a slash date written with a month name ("6/5" -> "June 5th"),
    "5" written "5:00", and (phone/ID items only) digit groups run together or hyphenated ("8500 7598" -> "85007598").
    """
    gold = _canon_list(gold_values)
    got = numbers_for_labeling(output)
    surface_hint = "same"
    if got != gold:
        base = strip_inline_list_markers(output)
        for tz_stripped, hint in ((base, None), (_TIME_ZERO_RX.sub(r"\1", base), "time_format")):
            for t, converted in _month_variants(tz_stripped):
                cand = all_numbers(t)
                if cand == gold and (converted or hint):
                    got, surface_hint = cand, ("date_format" if converted else hint)
                    break
            if surface_hint != "same":
                break
    if got != gold and category == "phone_id":
        mg = all_numbers(_ID_JOIN_RX.sub("", strip_inline_list_markers(gold_text)))
        mo = all_numbers(_ID_JOIN_RX.sub("", strip_inline_list_markers(output)))
        if mg == mo:
            got, surface_hint = gold, "id_format"
    detail = ""
    if got == gold:
        value_error = "none"
    else:
        cg, co = Counter(gold), Counter(got)
        missing = cg - co
        extra = co - cg
        if not missing and not extra:
            value_error = "reordered"
        elif missing and extra:
            value_error = "changed"
        elif missing:
            value_error = "dropped"
        else:
            value_error = "added"
            sup = Counter(_canon_list(superseded or []))
            if sup and all(extra[v] <= sup[v] for v in extra):
                detail = "stale_kept"
    surface = "same"
    if value_error == "none":
        gd, od = digit_numbers(gold_text), digit_numbers(strip_inline_list_markers(output))
        gw, ow = word_numbers(gold_text), word_numbers(strip_inline_list_markers(output))
        if surface_hint != "same":
            surface = surface_hint
        elif gd != od or gw != ow:
            if len(od) < len(gd) and len(ow) > len(gw):
                surface = "digits_to_words"
            elif len(od) > len(gd) and len(ow) < len(gw):
                surface = "words_to_digits"
            else:
                surface = "symbol_or_format"
        elif (gold_text.count("$"), gold_text.count("%")) != (output.count("$"), output.count("%")):
            surface = "symbol_or_format"
    return {"value_error": value_error, "detail": detail, "surface": surface, "got_values": got}
