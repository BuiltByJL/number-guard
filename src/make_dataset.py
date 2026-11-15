#!/usr/bin/env python3
"""Number Guard: synthetic dataset generator (deterministic, seed 20261016).

Every item is assembled from a structured spec: a sentence template with slots,
number objects (each knows its surface text and its canonical value(s)) and word
objects.  `raw` (what a speech recognizer might give), `gold` (the correct
cleanup) and all the number lists are produced from the same token list, never by
parsing the final text.

Everything is invented.  No real person's data is used.  Names are common first
names, phone numbers use the fictional 555-01xx pattern, ids are random digits.

Usage:  python3 src/make_dataset.py [--out-dir data/processed]
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

SEED = 20261016
ROOT = Path(__file__).resolve().parent.parent

CATEGORIES = ["rate", "money", "date", "time", "phone_id", "quantity", "percent", "ordinal", "list"]
CORRECTIONS = ["none", "number_corrected", "other_corrected", "cue_no_correction"]
PER_CATEGORY = 80
CORR_COUNTS = {"none": 32, "number_corrected": 20, "other_corrected": 12, "cue_no_correction": 16}
SPELL_RATE = 0.225   # applied to every category except phone_id (never spelled) -> 20% overall
FILLER_RATE = 0.70

CUES = ["actually", "no wait", "wait no", "i mean", "i meant", "or rather", "rather",
        "make that", "change that", "correction", "sorry i meant", "never mind", "no no"]
FILLERS = ["um", "uh", "er", "like", "you know", "basically", "kind of", "sort of"]
LIST_MARKERS = ["first", "second", "third", "fourth"]

# --------------------------------------------------------------------------------------
# number words
# --------------------------------------------------------------------------------------
ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
        "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
        "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
ORD_SMALL = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth",
             7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth", 11: "eleventh", 12: "twelfth",
             13: "thirteenth", 14: "fourteenth", 15: "fifteenth", 16: "sixteenth",
             17: "seventeenth", 18: "eighteenth", 19: "nineteenth"}


def words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + words(n % 100))
    return words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + words(n % 1000))


def ord_words(n: int) -> str:
    if n < 20:
        return ORD_SMALL[n]
    if n % 10 == 0:
        return {20: "twentieth", 30: "thirtieth"}[n]
    return TENS[n // 10] + " " + ORD_SMALL[n % 10]


def ord_digits(n: int) -> str:
    if 11 <= n % 100 <= 13:
        return f"{n}th"
    return f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def dec_words(frac: str) -> list[str]:
    return ["oh" if d == "0" else ONES[int(d)] for d in frac]


def spell_dec(ip: int, frac: str, lead: bool = True) -> list[str]:
    w: list[str] = []
    if ip > 0 or lead:
        w += words(ip).split()
    w.append("point")
    w += dec_words(frac)
    return w


# --------------------------------------------------------------------------------------
# number objects
# --------------------------------------------------------------------------------------
@dataclass
class Num:
    kind: str
    text: str                # surface in raw/gold (without unit)
    unit: str                # trailing unit words ("percent", "miles", "am"), may be ""
    values: list             # canonical value strings, in order
    surfaces: list           # surface strings of the number as they appear in gold

    def phrase(self) -> str:
        return self.text + (" " + self.unit if self.unit else "")


def spelled_num(kind, ws, values, unit=""):
    return Num(kind, " ".join(ws), unit, list(values), list(ws))


def digit_num(kind, text, values, unit="", surfaces=None):
    return Num(kind, text, unit, list(values), list(surfaces) if surfaces else [text])


def from_numstr(kind, s: str, sp: bool, unit: str = "", lead: bool = True) -> Num:
    """s is a plain decimal string like '6.75' or '40'."""
    if sp:
        if "." in s:
            ip, frac = s.split(".")
            ws = spell_dec(int(ip), frac, lead)
        else:
            ws = words(int(s)).split()
        return spelled_num(kind, ws, [s], unit)
    return digit_num(kind, s, [s], unit)


def mk_rate(rng, sp):
    ip = rng.randint(3, 8)
    frac = rng.choice(["25", "5", "75", "125", "375", "625", "875"])
    return from_numstr("rate", f"{ip}.{frac}", sp, "percent")


def mk_points(rng, sp):
    if sp:
        s = rng.choice(["2", "3", "4", "2.5", "3.5", "0.5"])
    else:
        s = rng.choice(["0.25", "0.5", "0.75", "1.5", "2", "2.5", "3", "3.5", "4"])
    return from_numstr("points", s, sp, "points")


def int_maker(kind, choices, unit):
    def f(rng, sp):
        s = str(rng.choice(choices))
        u = rng.choice(unit) if isinstance(unit, list) else unit
        return from_numstr(kind, s, sp, u)
    return f


def str_maker(kind, unit_to_choices):
    def f(rng, sp):
        unit = rng.choice(list(unit_to_choices.keys()))
        return from_numstr(kind, rng.choice(unit_to_choices[unit]), sp, unit)
    return f


def mk_fee(rng, sp):
    v = rng.choice(["comma", "comma", "small", "small", "decimal"])
    if v == "decimal" and sp:
        v = "small"
    if v == "comma":
        n = rng.randrange(800, 9800, 50)
        if sp:
            return spelled_num("fee", words(n).split(), [str(n)], "dollars")
        return digit_num("fee", f"${n:,}", [str(n)])
    if v == "small":
        n = rng.randrange(15, 795, 5)
        if sp:
            return spelled_num("fee", words(n).split(), [str(n)], "dollars")
        return digit_num("fee", f"${n}", [str(n)])
    d = rng.randint(3, 95)
    c = rng.choice([25, 45, 50, 75, 95, 99])
    return digit_num("fee", f"${d}.{c:02d}", [f"{d}.{c:02d}"])


def mk_price(rng, sp):
    v = rng.choice(["k", "k", "plain", "million"])
    if v == "k":
        n = rng.randrange(150, 905, 5)
        if sp:
            return spelled_num("price", words(n).split() + ["thousand"], [str(n * 1000)], "dollars")
        return digit_num("price", f"${n}k", [f"{n}k"])
    if v == "plain":
        n = rng.randrange(150, 905, 5) * 1000 + rng.choice([0, 0, 500, 900])
        if sp:
            return spelled_num("price", words(n).split(), [str(n)], "dollars")
        return digit_num("price", f"${n:,}", [str(n)])
    s = rng.choice(["2.1", "2.5", "2.75", "3.2", "3.8", "4.5", "2.4", "3.25"])
    return from_numstr("price", s, sp, "million dollars")


def mk_cents(rng, sp):
    return from_numstr("cents", str(rng.randrange(5, 100, 5)), sp, "cents")


def mk_ord(kind, lo, hi):
    def f(rng, sp):
        n = rng.randint(lo, hi)
        if sp:
            return spelled_num(kind, ord_words(n).split(), [str(n)])
        return digit_num(kind, ord_digits(n), [str(n)])
    return f


def mk_slashdate(rng, sp):
    assert not sp
    m, d = rng.randint(1, 12), rng.randint(1, 28)
    return digit_num("slashdate", f"{m}/{d}", [str(m), str(d)])


def mk_year(rng, sp):
    y = rng.randint(2025, 2032)
    if sp:
        return spelled_num("year", ["two", "thousand"] + words(y - 2000).split(), [str(y)])
    return digit_num("year", str(y), [str(y)])


def mk_clock(rng, sp):
    h = rng.randint(2, 12) if sp else rng.randint(1, 12)
    minutes = rng.choice([0, 15, 30, 45, 0, 15, 30, 45, 5, 10, 20, 40, 50])
    ampm = rng.choice(["am", "pm"])
    if not sp:
        if rng.random() < 0.3:
            return digit_num("clock", str(h), [str(h)], ampm)
        unit = rng.choice([ampm, ampm, ""])
        return digit_num("clock", f"{h}:{minutes:02d}", [str(h), f"{minutes:02d}"], unit)
    if minutes == 0:
        return spelled_num("clock", words(h).split(), [str(h)], ampm)
    mw = ["oh", ONES[minutes]] if minutes < 10 else words(minutes).split()
    unit = rng.choice([ampm, ""])
    return spelled_num("clock", words(h).split() + mw, [str(h), f"{minutes:02d}"], unit)


def mk_dur(rng, sp):
    if rng.random() < 0.6:
        return from_numstr("dur", str(rng.choice([10, 15, 20, 25, 30, 40, 45, 50, 90])), sp, "minutes")
    return from_numstr("dur", str(rng.randint(2, 8)), sp, "hours")


def mk_pct(rng, sp):
    s = rng.choice(["5", "8", "10", "12", "15", "18", "20", "25", "30", "35", "40", "45",
                    "0.5", "0.25", "0.75", "2.5", "3.5", "4.5", "0.05", "7.5"])
    if sp:
        lead = rng.random() < 0.5 if s.startswith("0.") else True
        return from_numstr("pct", s, True, "percent", lead)
    if rng.random() < 0.4:
        return digit_num("pct", s + "%", [s])
    return digit_num("pct", s, [s], "percent")


def mk_phone(rng, sp):
    assert not sp
    xx = rng.randint(0, 99)
    last = f"01{xx:02d}"
    if rng.random() < 0.7:
        return digit_num("phone", f"555 {last}", ["555", last], surfaces=["555", last])
    return digit_num("phone", f"555-{last}", ["555", last], surfaces=[f"555-{last}"])


def _digits(rng, n, zero_prob):
    while True:
        s = "".join(str(rng.randint(0, 9)) for _ in range(n))
        if rng.random() < zero_prob:
            z = rng.choice([1, 2])
            s = "0" * z + s[z:]
        else:
            s = str(rng.randint(1, 9)) + s[1:]
        if s != "555":      # 555 is reserved for the fictional phone prefix
            return s


def mk_idnum(rng, sp):
    assert not sp
    s = _digits(rng, rng.randint(6, 9), 0.35)
    return digit_num("idnum", s, [s])


def mk_idgroups(rng, sp):
    assert not sp
    a, b = _digits(rng, 4, 0.35), _digits(rng, 4, 0.1)
    return digit_num("idgroups", f"{a} {b}", [a, b], surfaces=[a, b])


def mk_ext(rng, sp):
    assert not sp
    s = _digits(rng, rng.choice([3, 4]), 0.4)
    return digit_num("ext", s, [s])


COUNT_NOUNS = ["boxes", "chairs", "tiles", "bags", "windows", "pallets", "tickets", "cabinets",
               "lamps", "bottles", "invoices", "shelves", "bricks", "doors"]

NUM = {
    # kind: make, spellable, correctable
    "rate": (mk_rate, True, True),
    "points": (mk_points, True, True),
    "termyr": (int_maker("termyr", [10, 15, 20, 25, 30, 40], "year"), True, True),
    "term": (int_maker("term", [10, 15, 20, 25, 30, 40], "years"), True, True),
    "days": (int_maker("days", [10, 14, 15, 21, 30, 45, 60, 90], "days"), True, True),
    "price": (mk_price, True, True),
    "fee": (mk_fee, True, True),
    "cents": (mk_cents, True, True),
    "dayord": (mk_ord("dayord", 2, 30), True, True),
    "slashdate": (mk_slashdate, False, True),
    "year": (mk_year, True, True),
    "clock": (mk_clock, True, True),
    "dur": (mk_dur, True, True),
    "pct": (mk_pct, True, True),
    "count": (int_maker("count", list(range(2, 61)), COUNT_NOUNS), True, True),
    "copies": (int_maker("copies", list(range(2, 13)), "copies"), True, True),
    "people": (int_maker("people", list(range(2, 13)), ["people", "guests"]), True, True),
    "pages": (int_maker("pages", [5, 8, 10, 12, 15, 20, 25, 30, 40, 60], "pages"), True, True),
    "dist": (str_maker("dist", {"miles": ["2.5", "3", "4.2", "5", "6", "7.5", "12", "18"],
                                "feet": ["8", "10", "12", "15", "20", "25", "40", "60"],
                                "blocks": ["2", "3", "4", "6", "8"]}), True, True),
    "weight": (str_maker("weight", {"pounds": ["5", "8", "12", "15", "20", "25", "30", "40", "3.5",
                                               "7.5", "60", "80"],
                                    "ounces": ["4", "6", "8", "12", "16", "24"],
                                    "kilos": ["3", "5", "12", "18", "25", "45"]}), True, True),
    "liquid": (str_maker("liquid", {"gallons": ["2", "3", "5", "6", "8", "12"],
                                    "liters": ["2", "4", "5", "10", "15", "20"]}), True, True),
    "phone": (mk_phone, False, False),
    "idnum": (mk_idnum, False, True),
    "idgroups": (mk_idgroups, False, True),
    "ext": (mk_ext, False, True),
    "floor": (mk_ord("floor", 1, 14), True, True),
    "attempt": (mk_ord("attempt", 2, 6), True, True),
    "ordn": (mk_ord("ordn", 2, 25), True, True),
}


def _cap(ws):
    return [(w, w.capitalize()) for w in ws]


def _same(ws):
    return [(w, w) for w in ws]


WORDS = {
    "name": _cap(["john", "sarah", "mike", "emma", "david", "lisa", "kevin", "anna", "tom", "maria",
                  "james", "laura", "chris", "olivia", "ben", "nina", "paul", "grace"]),
    "day": _cap(["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]),
    "mon": _cap(["january", "february", "march", "april", "june", "july", "august", "september",
                 "october", "november", "december"]),
    "city": _cap(["boston", "denver", "chicago", "seattle", "austin", "portland", "atlanta"]),
    "place": _same(["bank", "office", "school", "airport", "garage", "library", "clinic",
                    "warehouse", "gym", "pharmacy"]),
    "bank": _same(["bank", "credit union", "title company", "escrow office"]),
    "store": _same(["hardware store", "grocery store", "bakery", "garden center", "furniture store",
                    "pharmacy"]),
    "doc": _same(["contract", "invoice", "form", "report", "receipt", "letter", "schedule", "quote"]),
    "event": _same(["meeting", "inspection", "appraisal", "walkthrough", "closing", "interview",
                    "appointment", "delivery"]),
    "room": _same(["kitchen", "bathroom", "basement", "bedroom", "hallway"]),
    "color": _same(["white", "gray", "blue", "green", "beige"]),
    "eatery": _same(["diner", "cafe", "steakhouse", "bistro", "pizzeria"]),
}

# --------------------------------------------------------------------------------------
# frames (templates are written in GOLD form; raw is derived)
#   {kind} or {kind:2} = slot.  word_with_underscores = one atomic multiword literal.
# --------------------------------------------------------------------------------------
FRAMES_N = {
    "rate": [
        "Please lock the rate at {rate} on the {termyr} fixed loan for {name}.",
        "The lender quoted {rate} with {points} on the {termyr} loan.",
        "Our loan officer said the rate lock lasts {days} and costs {points}.",
        "If we put {pct} down the rate drops to {rate} on the {termyr} loan.",
        "{name} wants to pay {points} at closing to bring the rate down to {rate}.",
        "The credit union offered {rate} over {term} if we close before {mon}.",
        "Tell {name} the buyer qualified at {rate} and the lock expires in {days}.",
        "Our payment on the {price} house goes up if the rate climbs above {rate}.",
    ],
    "money": [
        "The seller accepted an offer of {price} from {name} on {day}.",
        "Closing costs came to {fee} and the {bank} wants a check by {day}.",
        "Please deposit {fee} at the {bank} before they close today.",
        "The contractor estimates {fee} for the {room} repairs and {fee:2} for paint.",
        "{name} paid {cents} for the stamp and {fee} for shipping the {doc}.",
        "The appraisal says the house is worth {price} and the loan is {price:2}.",
        "Our budget for the trip to {city} is {fee} and the flights cost {fee:2}.",
        "The earnest money deposit is {fee} and the down payment is {fee:2}, due on {day}.",
    ],
    "date": [
        "The {event} with {name} is set for {mon} {dayord} at the {place}.",
        "Please mark {slashdate} on the calendar for the {event} with {name}.",
        "Our lease ends on {mon} {dayord}, {year}, so we should start packing.",
        "The rent is due on the {dayord} of every month and the lease renews in {mon} {year}.",
        "{name} flies to {city} on {slashdate} and returns on {slashdate:2}.",
        "The deadline for the {doc} is {mon} {dayord} so send it before then.",
        "Let us move the {event} from {day} the {dayord} to the {dayord:2}.",
        "School starts on {mon} {dayord} and the report card is due {slashdate}.",
        "The closing date is {mon} {dayord} and the walkthrough is {day} the {dayord:2}.",
    ],
    "time": [
        "The {event} with {name} starts at {clock} at the {place}.",
        "Please be at the {place} by {clock} and plan on staying about {dur}.",
        "The train to {city} leaves at {clock} and arrives at {clock:2}.",
        "{name} will pick up the {doc} at {clock} on {day}.",
        "We open the doors at {clock} and close at {clock:2} on {day}.",
        "The flight to {city} boards at {clock} so leave the house {dur} early.",
        "Dinner at the {eatery} is at {clock} for {people}.",
        "The inspector is coming on {day} at {clock} and expects the work to take {dur}.",
    ],
    "phone_id": [
        "Please call {name} back at {phone} about the {doc}.",
        "Your order number is {idnum} and it ships to the {place} on {day}.",
        "The confirmation number for the {event} is {idgroups} so keep it handy.",
        "Call the front desk at {phone} and ask for extension {ext} if {name} is out.",
        "The tracking number for the {doc} is {idnum} and the support line is {phone}.",
        "Ticket {idnum} was assigned to {name} and the callback line is {phone}.",
        "Please write down reservation {idgroups} for the {event} on {day}.",
        "{name} left the claim number {idnum} and the extension {ext} on the voicemail.",
    ],
    "quantity": [
        "We ordered {count} for the {room} and they arrive on {day}.",
        "{name} drove {dist} to the {store} and bought {count}.",
        "The box for {name} weighs {weight} and has to go to the {place} today.",
        "The {room} needs {liquid} of {color} paint and {dist} of tape.",
        "The {store} sold us {count} and {weight} of nails.",
        "Walk {dist} from the {place} and the {store} is on the left.",
        "The moving truck holds {weight} and we packed {count} so far.",
        "{name} carried {weight} up the stairs in {dur}.",
    ],
    "percent": [
        "The {store} is offering {pct} off and an extra {pct:2} for members.",
        "{name} left a {pct} tip on the bill at the {eatery}.",
        "We need {pct} down on the house and closing costs run about {pct:2} of the price.",
        "The battery on the laptop is at {pct} so charge it before {day}.",
        "Sales tax in {city} is {pct} and the service charge is {pct:2}.",
        "The credit union pays {pct} on savings and {pct:2} on the money market account.",
        "Only {pct} of the tiles were damaged, so {name} filed a claim.",
        "The commission is {pct} and the referral fee is {pct:2}, per {name}.",
    ],
    "ordinal": [
        "{name} lives on the {floor} floor of the building near the {place}.",
        "This is the {attempt} attempt to reach the {place} and the line is busy.",
        "The party is on the {dayord} and the {event} is on the {dayord:2}.",
        "Turn left on {ordn} street and the {store} is on the {ordn:2} corner.",
        "The apartment is on the {floor} floor and the parking spot is on the {floor:2} level.",
        "Our team finished in {ordn} place and {name} came in {ordn:2}.",
        "The {event} moved to the {floor} floor and the {doc} is due on the {dayord}.",
        "The inspector needed a {attempt} attempt to open the door on the {floor} floor.",
    ],
}

# innocent cue words (nothing is corrected); every number survives
FRAMES_C = {
    "rate": [
        "The rate is actually {rate} and the fee is {points} on the {termyr} loan.",
        "We would rather pay {points} upfront than take a rate above {rate} for {term}.",
        "I_mean_it, a rate under {rate} is great but {points} is too much for {name}.",
        "There is no_wait to lock the rate at {rate} and it lasts {days}.",
        "Please wait_no longer than {days} for the {rate} quote from {name}.",
        "Please make_that call to the lender about the {rate} offer before the lock ends in {days}.",
        "We need to change_that lock agreement if the rate rises above {rate} within {days}.",
        "The correction notice says the rate is {rate} and the points are {points}.",
        "I_meant to ask whether {points} gets us down to {rate} on the {termyr} loan.",
        "Never_mind the other offers because {name} got {rate} and paid {points}.",
    ],
    "money": [
        "The listing price is actually {price} and the appraisal came in at {price:2}.",
        "I would rather put {fee} down today than {fee:2} next month.",
        "I_mean_it, a bill of {fee} is too much when the limit is {fee:2}.",
        "There is no_wait fee but the booking deposit is {fee} and the cleaning charge is {fee:2}.",
        "Please wait_no more than a week for the {fee} refund, the other refund is {cents}.",
        "Please make_that payment of {fee} before {day}, the late fee is {fee:2}.",
        "Can we change_that {fee} charge on the invoice, the total is {fee:2}.",
        "The correction fee is {fee} and the processing fee is {fee:2}.",
        "I_meant to send {fee} for the deposit and {fee:2} for the key to {name}.",
        "Never_mind the {fee} coupon, the real discount is {fee:2}.",
    ],
    "date": [
        "The closing is actually on {mon} {dayord} and the walkthrough is on {slashdate}.",
        "I would rather close on {mon} {dayord} than wait until {mon:2} {dayord:2}.",
        "I_mean_it, the deadline of {mon} {dayord} will not move, not even for the {dayord:2}.",
        "There is no_wait list for the {event} on {mon} {dayord}, {year}.",
        "Please wait_no later than {mon} {dayord} for the {doc}, the cutoff is {slashdate}.",
        "Please make_that appointment for {mon} {dayord} and the follow up in {year}.",
        "We need to change_that {doc} before {mon} {dayord}, {year}.",
        "The correction was filed on {mon} {dayord}, {year}.",
        "I_meant to call on the {dayord} but the {event} was moved to the {dayord:2}.",
        "Never_mind the {dayord}, the {event} is on {mon} {dayord:2}.",
    ],
    "time": [
        "The meeting is actually at {clock} and the call after it is at {clock:2}.",
        "I would rather leave at {clock} than sit in the {place} until {clock:2}.",
        "I_mean_it, {clock} is too early for the {event} and {clock:2} is still tight.",
        "There is no_wait at the {place} before {clock} but after {clock:2} the line is long.",
        "Please wait_no longer than {dur} after {clock} for {name}.",
        "Please make_that call to {name} at {clock} and the next call at {clock:2}.",
        "We have to change_that alarm for {clock} and set the backup for {clock:2}.",
        "The correction desk at the {place} opens at {clock} and closes at {clock:2}.",
        "I_meant to arrive at {clock} but traffic cost me {dur}.",
        "Never_mind the traffic, the bus to {city} leaves at {clock} and takes {dur}.",
    ],
    "phone_id": [
        "The order number is actually {idnum} and the support line is {phone}.",
        "I would rather have {name} call {phone} than email about order {idnum}.",
        "I_mean_it, order {idnum} should be on the porch and the hotline is {phone}.",
        "There is no_wait on the phone, call {phone} and give them order {idnum}.",
        "Please wait_no more than a day before calling {phone} about claim {idnum}.",
        "Please make_that call to {phone} and quote reference {idgroups} to {name}.",
        "We have to change_that password hint, the reference is {idnum} and the help line is {phone}.",
        "The correction form for claim {idnum} goes to extension {ext}.",
        "I_meant to write down extension {ext} and reference {idnum} for {name}.",
        "Never_mind the old ticket, the new ticket is {idnum} and the line is {phone}.",
    ],
    "quantity": [
        "The package is actually {weight} and the trip to the {place} is {dist}.",
        "I would rather carry {weight} today than {weight:2} tomorrow.",
        "I_mean_it, {weight} is too heavy to lift and {count} is too many for the trip.",
        "There is no_wait at the {store} so grab {count} and head out.",
        "Please wait_no more than {dur} for the {count} to be loaded.",
        "Please make_that order of {count} and add {weight} of sand.",
        "We need to change_that filter every {dur}, the box holds {count}.",
        "The correction slip lists {count} but the receipt shows {weight}.",
        "I_meant to buy {count} and {liquid} of paint for {name}.",
        "Never_mind the {dist} drive, the {store} has {count} in stock.",
    ],
    "percent": [
        "The tip is actually {pct} and the tax is {pct:2} on the {eatery} bill.",
        "I would rather pay {pct} now than {pct:2} later.",
        "I_mean_it, {pct} is too high for a tip and {pct:2} is the most I will pay.",
        "There is no_wait fee and the discount is {pct} off the {doc} total of {pct:2}.",
        "Please wait_no more than {days} for the {pct} discount to post.",
        "Please make_that purchase while the {store} still has {pct} off, the coupon gives {pct:2}.",
        "We need to change_that quote because the tax alone is {pct} and fees add {pct:2}.",
        "The correction fee is {pct} of the bill and the late fee is {pct:2}.",
        "I_meant to ask whether {pct} off applies and whether {pct:2} tax is included.",
        "Never_mind the {pct} sale, the real discount at the {store} is {pct:2}.",
    ],
    "ordinal": [
        "The office is actually on the {floor} floor and the lobby entrance is on {ordn} street.",
        "I would rather take the {floor} floor than the {floor:2} floor.",
        "I_mean_it, the {attempt} attempt was the last and the {ordn} floor is closed.",
        "There is no_wait on the {floor} floor but the {floor:2} floor has a line.",
        "Please wait_no longer than the {dayord} to reply, this is the {attempt} reminder.",
        "Please make_that stop on the {floor} floor and the next stop on the {floor:2}.",
        "We need to change_that lock on the {floor} floor door after the {attempt} complaint.",
        "The correction was the {attempt} request this week and the {dayord} deadline stays.",
        "I_meant to meet {name} on the {floor} floor on the {dayord}.",
        "Never_mind the {floor} floor, the {event} is on the {floor:2} floor.",
    ],
}

LIST_DOMAINS = {
    "closing": ("Here is the plan for closing day", [
        "Call the lender at {clock}.",
        "Wire {fee} to the {bank}.",
        "Print {copies} of the {doc} for {name}.",
        "Check that the rate is still {rate}.",
        "Confirm the lock lasts {days}.",
        "Pick up the keys on {mon} {dayord}.",
    ]),
    "moving": ("Here is what we have to do before the move", [
        "Rent a truck for {dur}.",
        "Pack {count} before {day}.",
        "Return the keys by {clock}.",
        "Pay the movers {fee}.",
        "Clean the {room} for {dur}.",
        "Carry {weight} of books to the car.",
    ]),
    "shopping": ("Here is the shopping list for the weekend", [
        "Buy {count} at the {store}.",
        "Pick up {weight} of potatoes.",
        "Get {liquid} of {color} paint.",
        "Keep the total under {fee}.",
        "Use the coupon for {pct} off.",
        "Walk {dist} to the {store}.",
    ]),
    "school": ("Here are the school tasks for the week", [
        "Read {pages} before class.",
        "Turn in the {doc} by {clock} on {day}.",
        "Meet {name} at the library at {clock}.",
        "Study for {dur}.",
        "Email the teacher before the {dayord}.",
        "Print {copies} of the {doc}.",
    ]),
    "travel": ("Here is the travel checklist for the trip to {city}", [
        "Leave for the airport at {clock}.",
        "Pack a bag under {weight}.",
        "Print confirmation {idnum}.",
        "Book a taxi for {clock}.",
        "Check in {dur} before takeoff.",
        "Exchange {fee} at the {bank}.",
    ]),
    "repair": ("Here is the repair plan for the {room}", [
        "Buy {count} at the {store}.",
        "Mix {liquid} of {color} paint.",
        "Let it dry for {dur}.",
        "Sand the wall for {dur}.",
        "Measure {dist} of trim.",
        "Call {name} at {phone} if it leaks.",
    ]),
    "work": ("Here is the plan for the work day", [
        "Call the client at {clock}.",
        "Send {copies} of the {doc} to {name}.",
        "Finish the {doc} by {clock}.",
        "Review {pages} before lunch.",
        "Cut the budget by {pct}.",
        "Book the {event} for {dur}.",
    ]),
    "borrower": ("Here is what to tell the borrower", [
        "Quote the rate at {rate}.",
        "Say the fee is {fee}.",
        "Mention the lock is {days}.",
        "Remind them closing costs are {pct}.",
        "Explain that {points} lowers the rate.",
        "Send the {doc} by {day} at {clock}.",
    ]),
}

# innocent cue steps for the list category
LIST_CUE_STEPS = [
    "Tell {name} the call is actually at {clock}.",
    "Pay {fee} now rather than later.",
    "Remind {name} that I_mean_it about the {clock} deadline.",
    "Tell {name} there is no_wait before {clock}.",
    "Wait_no longer than {dur} for {name}.",
    "Make_that call to {name} at {clock}.",
    "Change_that lock before {mon} {dayord}.",
    "File the correction form by {clock} on {day}.",
    "Tell {name} I_meant to arrive at {clock}.",
    "Never_mind the extra {copies} and just send {name} the {doc}.",
]

# --------------------------------------------------------------------------------------
# template machinery
# --------------------------------------------------------------------------------------
SLOT_RE = re.compile(r"^(?P<pre>[^{]*)\{(?P<kind>[a-z]+)(?::(?P<idx>\d))?\}(?P<suf>[^}]*)$")
_PARSE_CACHE: dict = {}


def parse(template: str):
    if template not in _PARSE_CACHE:
        out = []
        for tok in template.split():
            m = SLOT_RE.match(tok)
            if m:
                out.append(("slot", m["kind"], int(m["idx"] or 1), m["pre"], m["suf"]))
            else:
                out.append(("lit", tok))
        _PARSE_CACHE[template] = out
    return _PARSE_CACHE[template]


@dataclass
class Info:
    spellable: bool
    has_corr_num: bool
    has_word: bool


def analyze(templates: list) -> Info:
    sp = True
    cn = False
    hw = False
    for t in templates:
        for it in parse(t):
            if it[0] != "slot":
                continue
            if it[1] in NUM:
                sp = sp and NUM[it[1]][1]
                cn = cn or NUM[it[1]][2]
            else:
                hw = True
    return Info(sp, cn, hw)


@dataclass
class Tok:
    raw: Optional[str]
    gold: Optional[str]
    kind: str                 # w, sw, num, old, oldw, cue, mark
    grp: Optional[int] = None
    num: Optional[Num] = None
    multi: bool = False


NUMLIKE = ("num", "old")


def check_templates():
    num_words = set(ONES) | set(TENS) | set(ORD_SMALL.values()) | {
        "hundred", "thousand", "million", "billion", "zero", "oh", "half", "twice", "once",
        "dozen", "couple", "single", "double", "twentieth", "thirtieth", "point"}
    filler_words = {"um", "uh", "er", "like", "basically", "kind", "sort", "know", "you"}
    cue_words = {"actually", "rather", "mean", "meant", "wait", "correction", "sorry", "no",
                 "never", "mind"}
    cue_bigrams = {("make", "that"), ("change", "that")}

    def lits(t):
        out = []
        for it in parse(t):
            if it[0] == "lit":
                out.append(re.sub(r"[,.;:!?]", "", it[1]).lower())
        return out

    def check(t, cue_ok):
        ws = []
        for l in lits(t):
            ws += l.split("_")
        for w in ws:
            assert w not in num_words, (t, w)
            assert w not in filler_words, (t, w)
        if not cue_ok:
            for w in ws:
                assert w not in cue_words, (t, w)
            for a, b in zip(ws, ws[1:]):
                assert (a, b) not in cue_bigrams, (t, a, b)
            assert not any("_" in l for l in lits(t)), t
        first = parse(t)[0]
        assert first[0] == "lit" or first[1] not in NUM, ("starts with number", t)
        for it in parse(t):
            if it[0] == "slot":
                assert it[1] in NUM or it[1] in WORDS, (t, it)
            else:
                assert "'" not in it[1] and "-" not in it[1] and not any(c.isdigit() for c in it[1]), (t, it)

    for cat in FRAMES_N:
        assert len(FRAMES_N[cat]) >= 6 and len(FRAMES_C[cat]) >= 6, cat
        for t in FRAMES_N[cat]:
            check(t, False)
        for t in FRAMES_C[cat]:
            check(t, True)
            assert sum(1 for it in parse(t) if it[0] == "slot" and it[1] in NUM) >= 1
    for dom, (intro, steps) in LIST_DOMAINS.items():
        check(intro, False)
        assert not any(it[0] == "slot" and it[1] in NUM for it in parse(intro)), intro
        for s in steps:
            check(s, False)
            assert any(it[0] == "slot" and it[1] in NUM for it in parse(s)), s
    for s in LIST_CUE_STEPS:
        check(s, True)
        assert any(it[0] == "slot" and it[1] in NUM for it in parse(s)), s


check_templates()


def frame_pool(cat: str, corr: str, sp: bool):
    src = FRAMES_C[cat] if corr == "cue_no_correction" else FRAMES_N[cat]
    tag = "cue" if corr == "cue_no_correction" else ""
    out = []
    for i, t in enumerate(src):
        info = analyze([t])
        if sp and not info.spellable:
            continue
        if corr == "number_corrected" and not info.has_corr_num:
            continue
        if corr == "other_corrected" and not info.has_word:
            continue
        if cat == "phone_id" and sp:
            continue
        out.append((f"{cat}-{tag}{i + 1:02d}", t))
    return out


def pick_list(rng, corr, sp):
    names = list(LIST_DOMAINS.keys())
    dom = rng.choice(names)
    intro, pool = LIST_DOMAINS[dom]
    pool = [s for s in pool if (not sp) or analyze([s]).spellable]
    k = rng.choices([2, 3, 4], [0.3, 0.45, 0.25])[0]
    if corr == "cue_no_correction":
        cues = [s for s in LIST_CUE_STEPS if (not sp) or analyze([s]).spellable]
        cue_step = rng.choice(cues)
        steps = rng.sample(pool, k - 1)
        steps.insert(rng.randint(0, k - 1), cue_step)
    else:
        steps = rng.sample(pool, k)
    return [intro] + steps, f"list-{dom}"


# --------------------------------------------------------------------------------------
# build one item
# --------------------------------------------------------------------------------------
def expand(seg, template, ctx):
    toks = []
    for it in parse(template):
        if it[0] == "lit":
            tok = it[1]
            raw = re.sub(r"[,.;:!?]", "", tok).replace("_", " ").lower()
            toks.append(Tok(raw, tok.replace("_", " "), "w", multi="_" in tok))
            continue
        _, kind, idx, _pre, suf = it
        key = (seg, kind, idx)
        if kind in NUM:
            n = ctx["nums"][key]
            if key == ctx["corr_num_key"]:
                g = ctx["grp"]
                old_raw = n.phrase() if ctx["repeat_unit"] else n.text
                a = ctx["alt"]
                toks.append(Tok(old_raw, None, "old", grp=g, num=n))
                toks.append(Tok(ctx["cue"], None, "cue", grp=g))
                toks.append(Tok(a.phrase(), a.phrase() + suf, "num", grp=g, num=a))
            else:
                toks.append(Tok(n.phrase(), n.phrase() + suf, "num", num=n))
        else:
            raw, gold = ctx["words"][key]
            if key == ctx["corr_word_key"]:
                g = ctx["grp"]
                toks.append(Tok(ctx["wrong"][0], None, "oldw", grp=g))
                toks.append(Tok(ctx["cue"], None, "cue", grp=g))
                toks.append(Tok(raw, gold + suf, "sw", grp=g))
            else:
                toks.append(Tok(raw, gold + suf, "sw"))
    for t in toks:
        if t.gold is not None:
            if t.kind != "num" and t.gold:
                t.gold = t.gold[0].upper() + t.gold[1:]
            break
    return toks


def add_disfluencies(rng, flat):
    """Insert fillers/stutters into raw only; never next to or inside a number."""
    n = len(flat)
    gaps = []
    for g in range(0, n):
        nxt = flat[g]
        prv = flat[g - 1] if g > 0 else None
        if nxt.kind in NUMLIKE or (prv is not None and prv.kind in NUMLIKE):
            continue
        if prv is not None and prv.grp is not None and prv.grp == nxt.grp:
            continue
        gaps.append(g)
    stut = []
    for i in range(n):
        t = flat[i]
        if t.kind != "w" or t.multi or t.grp is not None or i + 1 >= n:
            continue
        if flat[i + 1].kind in NUMLIKE or (i > 0 and flat[i - 1].kind in NUMLIKE):
            continue
        if len(t.raw) < 2:
            continue
        stut.append(i + 1)           # insertion gap right after token i
    k = rng.choice([1, 2, 2, 3]) if n < 24 else rng.choice([1, 2, 2])
    ins: dict = {}
    chosen = 0
    guard = 0
    while chosen < k and guard < 50:
        guard += 1
        if stut and rng.random() < 0.3:
            g = rng.choice(stut)
            if g in ins:
                continue
            ins[g] = Tok(flat[g - 1].raw, None, "stut")
        elif gaps:
            g = rng.choice(gaps)
            if g in ins:
                continue
            ins[g] = Tok(rng.choice(FILLERS), None, "fill")
        else:
            break
        chosen += 1
    if not ins:
        return None
    out = []
    for i, t in enumerate(flat):
        if i in ins:
            out.append(ins[i])
        out.append(t)
    return out


def try_build(rng, cat, corr, sp, fill):
    is_list = cat == "list"
    if is_list:
        segs, fid = pick_list(rng, corr, sp)
    else:
        pool = frame_pool(cat, corr, sp)
        if not pool:
            raise RuntimeError(f"no frames for {cat} {corr} spelled={sp}")
        fid, tmpl = rng.choice(pool)
        segs = [tmpl]
    num_keys, word_keys = [], []
    for si, t in enumerate(segs):
        for it in parse(t):
            if it[0] == "slot":
                key = (si, it[1], it[2])
                (num_keys if it[1] in NUM else word_keys).append(key)
    if sp:
        assert all(NUM[k[1]][1] for k in num_keys)
    corr_num_keys = [k for k in num_keys if NUM[k[1]][2]]
    if corr == "number_corrected" and not corr_num_keys:
        return None
    if corr == "other_corrected" and not word_keys:
        return None

    nums = {k: NUM[k[1]][0](rng, sp) for k in num_keys}
    used_words: dict = {}
    words_ = {}

    def pick_word(kind, exclude=()):
        avail = [w for w in WORDS[kind] if w not in used_words.get(kind, []) and w not in exclude]
        w = rng.choice(avail)
        used_words.setdefault(kind, []).append(w)
        return w

    for k in word_keys:
        words_[k] = pick_word(k[1])

    ctx = {"nums": nums, "words": words_, "corr_num_key": None, "corr_word_key": None,
           "alt": None, "repeat_unit": False, "cue": None, "grp": 1, "wrong": None}
    notes = [f"frame={fid}"]
    if corr in ("number_corrected", "other_corrected"):
        ctx["cue"] = rng.choice(CUES)
        notes.append(f"cue={ctx['cue']}")
    if corr == "number_corrected":
        key = rng.choice(corr_num_keys)
        old = nums[key]
        taken = [v for k2, n2 in nums.items() for v in n2.values]
        alt = None
        for _ in range(40):
            cand = NUM[key[1]][0](rng, sp)
            if not any(v in taken for v in cand.values) and cand.phrase() != old.phrase():
                alt = cand
                break
        if alt is None:
            return None
        ctx.update(corr_num_key=key, alt=alt, repeat_unit=bool(old.unit) and rng.random() < 0.5)
        notes.append(f"fixed {old.text}->{alt.text} ({key[1]})")
    elif corr == "other_corrected":
        key = rng.choice(word_keys)
        wrong = pick_word(key[1], exclude=[words_[key]])
        ctx.update(corr_word_key=key, wrong=wrong)
        notes.append(f"swapped {wrong[0]}->{words_[key][0]} ({key[1]})")
    elif corr == "cue_no_correction":
        notes.append("innocent cue")

    all_nums = list(nums.values()) + ([ctx["alt"]] if ctx["alt"] else [])
    allv = [v for n in all_nums for v in n.values]
    if len(set(allv)) != len(allv):
        return None
    if "555" in allv and not any(n.kind == "phone" for n in all_nums):
        return None          # keep "555" reserved for the fictional phone prefix

    seg_toks = [expand(si, t, ctx) for si, t in enumerate(segs)]

    # gold
    def gtext(toks):
        return " ".join(t.gold for t in toks if t.gold is not None)

    flat = []
    if is_list:
        gold = gtext(seg_toks[0]) + ":"
        flat += seg_toks[0]
        for i, toks in enumerate(seg_toks[1:]):
            gold += f"\n{i + 1}. " + gtext(toks)
            flat.append(Tok(LIST_MARKERS[i], None, "mark"))
            flat += toks
    else:
        gold = gtext(seg_toks[0])
        flat = list(seg_toks[0])

    raw_values, gold_values, gold_surface, superseded = [], [], [], []
    for t in flat:
        if t.num is not None:
            raw_values += t.num.values
            if t.gold is not None:
                gold_values += t.num.values
                gold_surface += t.num.surfaces
            else:
                superseded += t.num.values

    if fill:
        flat = add_disfluencies(rng, flat)
        if flat is None:
            return None
    raw = " ".join(t.raw for t in flat if t.raw)
    nwords = len(raw.split())
    if not 8 <= nwords <= 45:
        return None

    # self-checks
    pos = 0
    for s in gold_surface:
        m = re.compile(r"(?<!\w)" + re.escape(s) + r"(?!\w)").search(gold, pos)
        assert m, (s, gold)
        pos = m.end()
    if sp:
        assert not any(c.isdigit() for c in raw), raw
    return {
        "category": cat, "correction": corr, "spelled": sp, "fillers": fill,
        "raw": raw, "gold": gold, "raw_values": raw_values, "gold_values": gold_values,
        "gold_surface": gold_surface, "superseded_values": superseded,
        "notes": "; ".join(notes),
    }


def build_item(rng, cat, corr, sp, fill, used_raw):
    for _ in range(500):
        it = try_build(rng, cat, corr, sp, fill)
        if it is None or it["raw"] in used_raw:
            continue
        used_raw.add(it["raw"])
        return it
    raise RuntimeError(f"could not build item for {cat} {corr} spelled={sp} fillers={fill}")


# --------------------------------------------------------------------------------------
# plan + generate
# --------------------------------------------------------------------------------------
def dev_count(ci: int, corr: str) -> int:
    base = {"none": 5, "number_corrected": 3, "other_corrected": 2, "cue_no_correction": 2}[corr]
    extra = 0
    if corr == "none" and ci % 3 == 0:
        extra = 1
    if corr == "number_corrected" and ci % 3 == 1:
        extra = 1
    if corr == "cue_no_correction" and ci in (0, 2, 3, 5, 6, 8):
        extra = 1
    return base + extra


def build_plan(rng):
    plan = []
    for split in ("dev", "test"):
        acc_s = acc_f = 0.0
        for ci, cat in enumerate(CATEGORIES):
            for corr in CORRECTIONS:
                n = dev_count(ci, corr) if split == "dev" else CORR_COUNTS[corr] - dev_count(ci, corr)
                acc_s += n * (0.0 if cat == "phone_id" else SPELL_RATE)
                ks = min(n, max(0, int(math.floor(acc_s + 0.5))))
                acc_s -= ks
                acc_f += n * FILLER_RATE
                kf = min(n, max(0, int(math.floor(acc_f + 0.5))))
                acc_f -= kf
                fs = [True] * ks + [False] * (n - ks)
                ff = [True] * kf + [False] * (n - kf)
                rng.shuffle(fs)
                rng.shuffle(ff)
                for s, f in zip(fs, ff):
                    plan.append((split, cat, corr, s, f))
    return plan


def generate():
    rng = random.Random(SEED)
    plan = build_plan(rng)
    used_raw: set = set()
    items = {"dev": [], "test": []}
    for split, cat, corr, sp, fill in plan:
        items[split].append((split, build_item(rng, cat, corr, sp, fill, used_raw)))
    out = []
    n = 0
    for split in ("dev", "test"):
        lst = [it for _, it in items[split]]
        rng.shuffle(lst)
        for it in lst:
            n += 1
            rec = {"id": f"ng-{n:04d}", "split": split}
            rec.update(it)
            ordered = {k: rec[k] for k in ["id", "split", "category", "correction", "spelled",
                                           "fillers", "raw", "gold", "raw_values", "gold_values",
                                           "gold_surface", "superseded_values", "notes"]}
            out.append(ordered)
    return out


SCHEMA_TEXT = """# Number Guard dataset: schema

File: `data/processed/dataset.jsonl` (one JSON object per line), made by `src/make_dataset.py`
(deterministic, seed {seed}).  Everything is synthetic: invented sentences, common first names
only, fictional phone numbers in the 555-01xx pattern, random invented ids.  No real person's
data (and none of Jayden's dictation log) is used.

Total: {total} items = {ndev} dev + {ntest} test.  9 categories x 80 items each.

## How an item is built (why the number lists are trustworthy)

Each item is assembled from a sentence template with slots.  Number slots are filled by number
objects that already know their surface text and canonical value(s); word slots (names, days,
places...) are filled from small word lists.  `raw`, `gold` and every number list are produced from the
same token list.  Nothing is recovered by parsing the finished text.  The generator also checks
that every `gold_surface` string occurs in `gold`, in order.

`raw` = what a speech recognizer might hand over before cleanup: all lowercase, no punctuation
except inside numbers (6.75, 1,200, 3:30, 3/14, $450k, 8%), with fillers and spoken
corrections left in, 8 to 45 words.
`gold` = the correct cleanup: fillers/stutters removed, spoken correction applied (only the final
version kept), sentence case, periods and commas.  Numbers keep exactly the surface form the speaker
used (digits stay digits, words stay words).  Nothing else is paraphrased: every non-filler,
non-superseded word of `raw` is kept in order.  Lists become an intro line ending in a colon, then
`1. ...`, `2. ...` one step per line.

## Fields

| field | type | meaning |
|---|---|---|
| id | str | `ng-0001` ... `ng-0720` (dev items first, then test; shuffled within each split) |
| split | str | `dev` (120) or `test` (600) |
| category | str | rate, money, date, time, phone_id, quantity, percent, ordinal, list (80 each) |
| correction | str | stratum, see below |
| spelled | bool | numbers written as words ("six point five percent") instead of digits |
| fillers | bool | raw contains fillers (um, uh, er, like, you know, basically, kind of, sort of) or stutters ("we we") |
| raw | str | the dictated text before cleanup |
| gold | str | the correct cleaned-up text |
| raw_values | list[str] | every number in `raw`, in order, INCLUDING a superseded one |
| gold_values | list[str] | numbers in `gold`, in order |
| gold_surface | list[str] | number surface strings as they appear in `gold`, in order (see below) |
| superseded_values | list[str] | values of the number the speaker took back; empty unless `correction == "number_corrected"` |
| notes | str | debug info: frame id, correction cue used, what was fixed/swapped |

## Canonical value strings

Plain decimal strings: no commas, no currency or percent symbol, no ordinal suffix, no k/m
multiplier expansion.  A `k`/`m`/`b` suffix stays, lowercase, as part of the value.

- `$1,200` -> `1200`; `6.75%` or `6.75 percent` -> `6.75`; `3rd` -> `3`; `$450k` -> `450k`.
- `2.5 million dollars` -> `2.5` (million and dollars are words, not part of the number).
- Spelled `four hundred fifty thousand dollars` -> `450000`; spelled `six point five` -> `6.5`; `point oh five` -> `0.05`.
- `$12.50` -> `12.50` (trailing zero kept as spoken).
- Times: `3:30` -> `3`,`30` (colon splits); `9 am` -> `9`; spelled `three thirty` -> `3`,`30`; `eight oh five` -> `8`,`05`.
- Dates: `3/14` -> `3`,`14`; `march 3rd` -> `3` (the month is a word); `march third` -> `3`; `twenty first` -> `21`; `two thousand twenty six` -> `2026`.
- Phone: `555 0142` -> `555`,`0142`; `555-0142` -> `555`,`0142` (digit groups are separate values; leading zeros kept).  Ids keep leading zeros; ids written as groups (`0071 5538`) give one value per group.
- Ordinal words (`first`, `second`...) count as numbers only when they are real ordinal quantities in the content (floor, attempt, date, place).  The structural list words that introduce list items are NOT numbers, and list markers (`1.`, `2.`) added in gold are NOT in `gold_values`.
- Units (percent, dollars, miles, boxes, am, pm...) are words, not part of any value.

## gold_surface

The number as written in `gold`: digit forms are one string each (`"$450k"`, `"6.75"`, `"3:30"`,
`"3/14"`, `"8%"`, `"3rd"`, `"555-0142"`); spaced groups are separate strings (`"555"`, `"0142"`);
spelled numbers give one string per word (`"three"`, `"thirty"`, or `"six"`, `"point"`, `"five"`).  The
month in `march 3rd` is not part of the number, so the surface is just `"3rd"`.  Units are not included.
So `gold_surface` is not aligned one-to-one with `gold_values`; use it to find where numbers sit in `gold`.

## Strata (every item has exactly one of each, crossed with category)

- `correction`
  - `none` (40%, 32 per category): plain sentence, no cue words, no correction.
  - `number_corrected` (25%, 20 per category): the speaker takes back a number using one of 13 cues
    (actually, no wait, wait no, i mean, i meant, or rather, rather, make that, change that, correction,
    sorry i meant, never mind, no no), e.g. "set the rate to 6.5 actually make that 6.75 percent".
    The unit is sometimes repeated after the old number.  The superseded number is not in `gold`
    and none of its values equals any value kept in the item (the generator forces every value in
    an item to be unique).  Phone numbers are never the corrected number.
  - `other_corrected` (15%, 12 per category): same cues, but the correction fixes a NON-number word
    (a name, day, month, place...).  All numbers survive.
  - `cue_no_correction` (20%, 16 per category): a cue word used innocently ("the rate is actually 6.5
    percent and the fee is 2 points", "there is no wait ..."); nothing is corrected, all numbers survive.
    Almost every frame holds 2+ numbers.
- `spelled`: about 20% overall (18 of 80 in every category except phone_id, which is always False).
  Numbers are all spelled or all digits within an item.  Bare "one", "half", "quarter past",
  "a couple", "dozen" are never used.  Frames with digit-only numbers (3/14 dates, phone numbers, ids) are never spelled.
- `fillers`: about 70% (disfluencies go only between words, never inside a number and never directly next to one).

Dev and test are stratified the same way (category, correction, spelled and fillers shares match in both).
Frames: {nframes_n} normal sentence frames, {nframes_c} cue frames, {nlist} list domains.  No duplicate `raw`.

## Counts in this build

{counts}
"""


def counts_table(items):
    lines = []
    for split in ("dev", "test", "all"):
        sub = [i for i in items if split == "all" or i["split"] == split]
        lines.append(f"**{split}** ({len(sub)}): ")
        lines.append("- category: " + ", ".join(f"{c}={sum(1 for i in sub if i['category'] == c)}" for c in CATEGORIES))
        lines.append("- correction: " + ", ".join(f"{c}={sum(1 for i in sub if i['correction'] == c)}" for c in CORRECTIONS))
        lines.append(f"- spelled=True: {sum(1 for i in sub if i['spelled'])}; fillers=True: {sum(1 for i in sub if i['fillers'])}")
        lines.append("")
    return "\n".join(lines)


def write_outputs(out_dir: Path):
    items = generate()
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "dataset.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    schema = SCHEMA_TEXT.format(
        seed=SEED, total=len(items), ndev=sum(1 for i in items if i["split"] == "dev"),
        ntest=sum(1 for i in items if i["split"] == "test"),
        nframes_n=sum(len(v) for v in FRAMES_N.values()),
        nframes_c=sum(len(v) for v in FRAMES_C.values()) + len(LIST_CUE_STEPS),
        nlist=len(LIST_DOMAINS), counts=counts_table(items))
    with open(out_dir / "SCHEMA.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(schema)
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(ROOT / "data" / "processed"))
    args = ap.parse_args()
    items = write_outputs(Path(args.out_dir))
    print(f"wrote {len(items)} items to {args.out_dir}")


if __name__ == "__main__":
    main()
