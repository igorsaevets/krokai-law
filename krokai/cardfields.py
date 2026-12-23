# -*- coding: utf-8 -*-
"""The client data card's field registry and the sub-span a bank entry binds to a field (K391c, 2026-12-17).

A primitive, below both of its readers: `facts add --card` (the judgement layer) writes a binding, `krokai card` (the
command layer) reads it - with the registry inside `card`, `facts` would import a command module and the K194 ratchet
says no. Nothing here reads a file.

THE REGISTRY is closed (K391b D3, MI-3): a field krokai does not list here is a defect of the bank or of the kit, never
a new field. Ids use hyphens, never dots (questionnaire.py: an editor turns «birth.date» into a link). A repeated block
of the questionnaire (a passport, a job) is compared PER ENTRY - its card id names the entry, «work-1-start» - so the
second job's start is never held against the first's (K391b D3: the CV's 2015 and the letter's 2016 are one job's).

THE BINDING (K391b D2): the fact's slice stays the passage a draft cites; the card value is a span INSIDE it, located
by its own anchors and stored as character offsets of the slice - the words are re-read from the slice every time, so
a value is never typed, and an edited slice moves the span off its words (`krokai card` reads that red)."""
from __future__ import annotations

import re

# (id, kind, group, what it is). kind: name - a person's name, compared as written (case named, never folded); date -
# an interval by precision; number - its characters compared exactly; text - raw, side by side. group: None for a
# single answer, else the questionnaire block whose entries it belongs to.
FIELDS = (
    ("name-latin", "name", None, "the full name in Latin letters"),
    ("name-native", "name", None, "the full name in the native script"),
    ("name-other", "name", None, "other names the client has used - one answer, never split"),
    ("name-family", "name", None, "the family name, where a document labels it"),
    ("name-given", "name", None, "the given name(s), where a document labels them"),
    ("name-middle", "name", None, "the middle name or patronymic, where a document labels it"),
    ("birth-date", "date", None, "the date of birth"),
    ("birth-place", "text", None, "the place of birth"),
    ("citizenship", "text", None, "the citizenship"),
    ("a-number", "number", None, "the A-number"),
    ("address-now", "text", None, "the current address"),
    ("passport-name", "name", "passport", "the name as one passport prints it"),
    ("passport-number", "number", "passport", "one passport's number"),
    ("passport-expires", "date", "passport", "one passport's last day"),
    ("work-employer", "text", "work", "one job's employer"),
    ("work-start", "date", "work", "when one job started"),
    ("work-end", "date", "work", "when one job ended"),
)
KIND = {f: k for f, k, _g, _w in FIELDS}
GROUP = {f: g for f, _k, g, _w in FIELDS}
WHAT = {f: w for f, _k, _g, w in FIELDS}
ZONES = ("viz", "mrz")          # a passport's visual zone and its machine-readable zone - one document (K391b D7)
_ENTRY = re.compile(r"^([a-z]+)-(\d{1,3})-([a-z]+)$")

# THE PERSONS (K396c, design K396b D2): whose value an occurrence is - a closed vocabulary, like the fields. «client» is
# the matter's own person; «spouse» the questionnaire's spouse items; «child-<n>» the n-th entry of its child block (n
# 1-99, as the questionnaire numbers its entries). A key says only which block, bank line or form folder a value came
# from: krokai never states who is a derivative, a «child» under the law or who files (D0). A concurrent EB filing puts
# the spouse's and the children's names and dates of birth on their own I-485s AND on the principal's forms; with one
# person per card the spouse's date of birth would have sat on the CLIENT's row (K396b2 check 6) - a pair across two
# persons is impossible because the card groups by (person, field), never by the field alone.
PERSONS = ("client", "spouse")  # one of each per matter
NUMBERED = ("child",)           # one per questionnaire entry: child-1, child-2 ...
_PERSON = re.compile(r"^(child)-([1-9]\d?)$")


def parse_person(key):
    """The person key «client», «spouse» or «child-<n>» (n 1-99, no leading zero), lower-cased - else None."""
    s = (key or "").strip().lower()
    return s if s in PERSONS or _PERSON.match(s) else None


def person_order(key):
    """client, spouse, child-1, child-2 ... - the order of the card's persons; an unknown key last."""
    if key in PERSONS:
        return (PERSONS.index(key), 0)
    m = _PERSON.match(key or "")
    return (len(PERSONS), int(m.group(2))) if m else (len(PERSONS) + 1, 0)


def parse_id(card_id):
    """(base field, group, entry number) for a card id the registry knows - «name-family» -> ("name-family", None,
    None), «work-2-start» -> ("work-start", "work", 2) - else None. A group field without its entry («work-start») is
    None: the entry says which job."""
    s = (card_id or "").strip().lower()
    if s in KIND and GROUP[s] is None:
        return s, None, None
    m = _ENTRY.match(s)
    if m:
        base = "%s-%s" % (m.group(1), m.group(3))
        if GROUP.get(base) == m.group(1) and int(m.group(2)) >= 1:
            return base, m.group(1), int(m.group(2))
    return None


def listing():
    """The registry as one line per field, for a refusal: «name-family - the family name, ...»."""
    return ["%s%s - %s" % (f, "" if g is None else " (as %s-N-%s, N = the entry)" % (g, f[len(g) + 1:]), w)
            for f, _k, g, w in FIELDS]


def locate(text, start, end=None, end_nth=None):
    """((a, b), None) - the span of `text` from `start`'s first character to `end`'s last - or (None, why). `end`
    absent or equal to `start`: the span is `start` itself, which must stand ONCE in `text` (K391c: `bank add`'s
    slicer searches the end AFTER the start, so the same word as both anchors is refused there). Otherwise `start`
    must stand once, `end` is searched after it, and a repeated `end` needs `end_nth` - `bank add`'s rules, in the
    words of a span inside a slice."""
    if not start:
        return None, "--card-from must carry the value's words, as the slice prints them"
    starts = _all(text, start)
    if not starts:
        return None, "--card-from «%s» is not in the slice - copy the value's words from the slice above" % start
    if len(starts) > 1:
        return None, ("--card-from «%s» stands %d times in the slice - make it longer, or give --card-to, so one "
                      "occurrence is meant" % (start, len(starts)))
    i = starts[0]
    if not end or end == start:
        if end_nth:
            return None, "--card-to-nth goes with a --card-to other than --card-from"
        return (i, i + len(start)), None
    ends = [i + len(start) + k for k in _all(text[i + len(start):], end)]
    if not ends:
        return None, "--card-to «%s» is not in the slice after --card-from" % end
    if len(ends) > 1 and not end_nth:
        return None, ("--card-to «%s» stands %d times after --card-from - pick one with --card-to-nth N"
                      % (end, len(ends)))
    n = end_nth or 1
    if not 1 <= n <= len(ends):
        return None, "--card-to-nth %d, but --card-to stands %d time(s) after --card-from" % (n, len(ends))
    return (i, ends[n - 1] + len(end)), None


def _all(hay, needle):
    out, k = [], hay.find(needle)
    while k >= 0:
        out.append(k)
        k = hay.find(needle, k + 1)
    return out


def span_of(entry):
    """(a, b) from a bank entry's «Card span» line, or None when it is missing or no «a-b» of whole numbers."""
    m = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", entry.get("card span") or "")
    return (int(m.group(1)), int(m.group(2))) if m else None
