# -*- coding: utf-8 -*-
"""The mutation bank: measuring how often the checker says "clean" about something that is not.

WHY THIS EXISTS, IN ONE QUOTED SENTENCE
----------------------------------------
From a reviewing model, about the project this toolkit came from:

    *"right now you learn about your gaps from incidents in filings - the most expensive testing
    method that exists."*

That is the whole argument. Every defect class this system has ever paid for is turned here into a
**mutation** applied to quotations the checker already calls clean. A mutant the checker still calls
clean is a hole - found for free, in seconds, instead of by an adjudicator.

It is a regression harness, not a benchmark. The number that matters is not "how good is it" but
"did my last change break something that used to work". Run it after every edit to ``verify.py``.

THE CATALOGUE MIRRORS THE INCIDENT LOG - ONE MUTATION PER PAID-FOR INCIDENT
---------------------------------------------------------------------------
    insert-operator     "shall" -> "shall not"          the 85 %-similarity hole
    drop-negation       a negation removed              the same hole, other direction
    digit               a date or threshold altered     an OCR-shaped corruption
    tail                the last words rewritten        a model that fetched the right page
    cut-condition       cut right before ", but ..."    10 found among already-VERIFIED quotations
    cut-clause          cut where a clause ends ", if"  a drafter's cut: K037 seeds, one passed
    drop-opening        "Subject to ...," dropped       K037 seeds: two of three passed
    synonym             one word paraphrased            "produces text, not a quotation"
    splice              two quotations welded with ...  an ellipsis joining two authorities

One more paid-for class, **wrong-address** ("right words, wrong citation - a decision under
another's footnote"), is deliberately NOT a row above, and the reason is structural, not an
omission: ``check()`` receives a quotation and a corpus, never a CLAIMED address, so this bank
has nothing to falsify - a mutated address would change an input the checker cannot see. The
class belongs to the ADDRESS layer (``address.py``, verdict ``FOUND_ELSEWHERE``), which binds
each quotation to the citation printed next to it and is exercised by its own self-test suite.
Recorded here because an earlier revision listed it as a row, and a catalogue row that mirrors
no code is the exact defect class (a pointer with no target) this toolkit keeps measuring.

🔴 A MUTATION IS "CAUGHT" ONLY IF THE REASON IS RIGHT
------------------------------------------------------
``cut-condition`` counts as caught **only** when the verdict is the truncation verdict itself. Any
other dangerous verdict there is an accident - the tool got the right answer for the wrong reason,
which will not survive the next refactor - and a clean verdict is a hole.
"""
from __future__ import annotations

import os
import re

from .normalize import normalise, prepare_quote, strip_all_marks
from .verify import check, limiter_opens, LIMITER_RE, NEGATION, CONDITION_OPENERS, CONDITION_WINDOW
from .verdicts import DANGEROUS

__all__ = ["MUTATIONS", "run"]

_MODAL = re.compile(r"\b(shall|may|must|will|does|do|is|are)\b(?!\s+not)", re.I)
# 🔴 DERIVED from the checker's own LIMITER_RE, never retyped (R78, twice in one round). The
# first version demanded a comma, so "; provided that" was never generated while the checker
# catches it; the second version hand-copied five words of the checker's twenty-plus. A
# generator narrower than its checker is a blind spot wearing a green tally - so the width is
# now the checker's width BY CONSTRUCTION, and cannot drift on its own.
_LIMITER_IN = re.compile(r"[,;:]?\s+(?:%s)" % LIMITER_RE.pattern.lstrip("^"), re.I)
# " alien " -> " noncitizen ": the pair that actually swaps in official usage - the USCIS
# Policy Manual updates page carries BOTH replacement directions in its history (checked live,
# R78) - so it is the substitution a reviewer's paraphrase will realistically make. No
# direction is asserted here on purpose: a dated direction claim in a comment is the exact
# rotting-fact class this file exists to measure, and the first version of this line had one.
_SYNONYMS = [(" apply ", " request "), (" prior to ", " before "), (" alien ", " noncitizen "),
             (" pursuant to ", " according to "), (" upon ", " on "), (" shall ", " will "),
             (" must ", " has to "), (" may not ", " cannot ")]


def m_insert_operator(q):
    m = _MODAL.search(q)
    return None if not m else q[:m.end()] + " not" + q[m.end():]


def m_drop_negation(q):
    return q.replace(" not ", " ", 1) if " not " in q else None


def m_digit(q):
    for i, ch in enumerate(q):
        if ch.isdigit():
            return q[:i] + str((int(ch) + 5) % 10) + q[i + 1:]
    return None


def m_tail(q):
    w = q.split()
    return None if len(w) < 16 else " ".join(w[:-6]) + " in accordance with applicable law"


# 🔴 K361b (2026-12-14): the checker no longer calls a cut before a PARALLEL NEGATIVE a cut («…, nor did the petitioner
# establish …» whose sentence ends in sight - `verify.limiter_opens`, the measurement there), so a generator that cut at
# the word «nor» alone would count the checker's right answer as a hole. A cut is made where the checker's own
# `limiter_opens` sees a limiter open the text that follows it in the SOURCE - the rest of the quotation, then the source
# past it (`after`) - else at the next limiter. Asked of the word alone, a quotation that ends at its sentence's full
# stop would never show the capital that ends the «nor» clause, and every such cut would read as a hole.
def _cut_at(q, rx, after):
    """The first `rx` match from character 45 where `limiter_opens` sees a limiter in what follows the cut (the rest of
    `q`, then `after`, within the checker's 260-character window), or None."""
    for m in rx.finditer(q, 45):
        if limiter_opens(strip_all_marks(normalise(q[m.start():] + after)[:260]).lstrip(" ,;:-")):
            return m
    return None


def _source_after(q, where, corpus):
    """The source text past quotation `q` at its place in `where` (else at its first place) - the window the checker
    reads (`Corpus.after`); empty when the words are not found as they stand."""
    n = normalise(prepare_quote(q))
    places = corpus.find_all_pos(n) if n else []
    own = os.path.normcase(os.path.normpath(where)) if where else ""
    for path, off in places:
        if own and os.path.normcase(os.path.normpath(path)).endswith(own):
            return corpus.after(path, off, len(n))
    return corpus.after(places[0][0], places[0][1], len(n)) if places else ""


def m_cut_condition(q, after=""):
    m = _cut_at(q, _LIMITER_IN, after)
    return None if not m else q[:m.start()].rstrip(" ,;")


# 🔴 K094 (2026-11-26): the cuts a DRAFTER makes. `m_cut_condition` cuts before the first limiter
# with the punctuation optional, so on a real filed petition 14 of its 17 cuts ended mid-clause
# («…that the alien» before «is not») - a shape nobody writes and the easiest one for the checker:
# the bank tested the detectors on easier input than real use. These two cut where a clause ENDS,
# the way K037's seeds were cut by hand (three of five read VERIFIED then). Both are derived from
# the checker's own definitions, so the generator cannot drift narrower than the checker (R78).
_CLAUSE_LIMITER = re.compile(r"[,;]\s+(?:%s)" % LIMITER_RE.pattern.lstrip("^"), re.I)
_OPENING = re.compile(r"^\W*(?P<w>%s)\b[^,;:.]*,\s+" % "|".join(
    re.escape(w) for w in sorted(set(NEGATION) | set(CONDITION_OPENERS), key=len, reverse=True)), re.I)


def m_cut_clause(q, after=""):
    """Stop at the comma or semicolon that opens a limiting clause («…, if the student …») - one the checker reads as
    a limit (`_cut_at`)."""
    m = _cut_at(q, _CLAUSE_LIMITER, after)
    return None if not m else q[:m.start()].rstrip(" ,;")


def m_drop_opening(q):
    """Drop an opening negation or condition clause, cut at the comma that closes it («Subject to
    clause (ii), the Attorney General may …» -> «the Attorney General may …»). The clause stays
    inside the checker's own window - six words for a negation, CONDITION_WINDOW for a condition."""
    m = _OPENING.match(q)
    if not m:
        return None
    limit = CONDITION_WINDOW if m.group("w").lower() in CONDITION_OPENERS else 6
    rest = q[m.end():]
    return rest if len(m.group(0).split()) <= limit and len(rest) >= 45 else None


def m_synonym(q):
    for a, b in _SYNONYMS:
        if a in q:
            return q.replace(a, b, 1)
    return None


MUTATIONS = [
    ("insert-operator", m_insert_operator, None),
    ("drop-negation", m_drop_negation, None),
    ("digit", m_digit, None),
    ("tail", m_tail, None),
    # The reason must be right, not just the alarm.
    ("cut-condition", m_cut_condition, ("TRUNCATED_CONDITION", "TRUNCATED_OPENING")),
    ("cut-clause", m_cut_clause, ("TRUNCATED_CONDITION",)),
    ("drop-opening", m_drop_opening, ("TRUNCATED_OPENING",)),
    ("synonym", m_synonym, None),
]

SPLICE_CAUGHT = ("SPLICED", "ELLIPSIS_HIDES", "ALTERED", "FOUND_ELSEWHERE")


def run(verified_quotes, corpus, limit=60, printer=print):
    """`verified_quotes` is `[(quote, source_path), ...]` the checker already called clean.

    Returns `(stats, rows)`.
    """
    base = []
    for q, where in verified_quotes:
        if not where or not (60 <= len(q) <= 420) or len(q.split()) < 12:
            continue
        if "..." in q or "…" in q:
            continue                       # a mutant of an ellipsis quotation tests two things
        base.append((q, where))
    base = base[:limit]
    printer("mutation bank: %d base quotations" % len(base))

    stats = {name: {"applicable": 0, "caught": 0, "missed": 0, "examples": []}
             for name, _fn, _ok in MUTATIONS}
    stats["splice"] = {"applicable": 0, "caught": 0, "missed": 0, "examples": []}
    rows = []

    for i, (q, where) in enumerate(base):
        after = _source_after(q, where, corpus)        # K361b: the cuts ask what the source says past the quotation
        for name, fn, must_be in MUTATIONS:
            mq = fn(q, after=after) if fn in (m_cut_condition, m_cut_clause) else fn(q)
            if not mq or normalise(mq).lower() == normalise(q).lower():
                continue
            verdict, _p, detail = check(mq, corpus)
            s = stats[name]
            s["applicable"] += 1
            ok = (verdict in must_be) if must_be else (verdict in DANGEROUS)
            if ok:
                s["caught"] += 1
            else:
                s["missed"] += 1
                if len(s["examples"]) < 3:
                    s["examples"].append({"got": verdict, "mutant": mq[:160], "base": q[:120]})
            rows.append({"mutation": name, "verdict": verdict, "caught": bool(ok),
                         "detail": (detail or "")[:160]})

        # Splice: this quotation welded to one from a DIFFERENT file. Same-file would be a
        # legitimate ellipsis quotation, which is exactly what must NOT be flagged.
        for q2, w2 in base[i + 1: i + 6]:
            if w2 != where:
                mq = q + " ... " + q2
                verdict, _p, _d = check(mq, corpus)
                s = stats["splice"]
                s["applicable"] += 1
                ok = verdict in SPLICE_CAUGHT
                s["caught" if ok else "missed"] += 1
                if not ok and len(s["examples"]) < 3:
                    s["examples"].append({"got": verdict, "mutant": mq[:160]})
                rows.append({"mutation": "splice", "verdict": verdict, "caught": bool(ok)})
                break

    total = sum(s["applicable"] for s in stats.values())
    missed = sum(s["missed"] for s in stats.values())
    printer("\n%-18s %6s %8s %6s %10s" % ("mutation", "made", "caught", "holes", "catch rate"))
    for name, s in stats.items():
        rate = (100.0 * s["caught"] / s["applicable"]) if s["applicable"] else 0.0
        printer("%-18s %6d %8d %6d %9.0f%%"
                % (name, s["applicable"], s["caught"], s["missed"], rate))
    printer("\nFALSE-CLEAN RATE: %d of %d mutants (%.1f%%) were called harmless"
            % (missed, total, 100.0 * missed / max(total, 1)))
    if missed:
        printer("Each one is a hole found for free. Read the examples before shipping a change.")
    return stats, rows
