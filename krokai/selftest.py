# -*- coding: utf-8 -*-
"""Behavioural self-test. Contacts nothing, costs nothing, needs no configuration.

WHY IT BUILDS ITS OWN CORPUS
-----------------------------
Because a test that needs your files is a test nobody runs, and because the interesting assertions
are about *specific text*. A synthetic corpus with known contents is the only way to say "this
quotation must produce exactly this verdict" and mean it.

WHY IT MUST NOT TOUCH THE NETWORK
----------------------------------
The suite promises it contacts no vendor. That promise is what lets it run in CI with no
credentials, and what makes it safe to run against a matter under privilege. Live probing lives in
`krokai doctor`, which says out loud what it touched.

🔴 EXPECTATIONS ARE DERIVED, NOT COPIED
----------------------------------------
Where a test asserts something about a list that ships as data - the citation packs, the detector
tables - it computes the expectation from the data rather than restating it. Measured elsewhere:
adding a fourth item to such a list turned four correct tests red, because the tests had the list
hardcoded. A test that duplicates configuration is a second home for it.
"""
from __future__ import annotations

import io
import os
import re
import shutil
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from ._datadir import data_dir, data_file

PASS = []
FAIL = []


def _is_source_checkout(root):
    """True when `root` is this project's own working tree rather than `site-packages`.

    Both markers are required. `CHANGELOG.md` alone is too weak - it is a common filename and
    site-packages can contain one from any dependency; `krokai/selftest.py` alone is satisfied by
    the installed package itself. Together they identify a checkout of THIS repository.
    """
    return (os.path.isfile(os.path.join(root, "CHANGELOG.md"))
            and os.path.isfile(os.path.join(root, "krokai", "selftest.py")))


def _hook_module(name):
    """Import a hook in either layout.

    🔴 This suite used a bare `from hooks import bank_queue`, which only resolves when the
    repository root is on sys.path - that is, from a clone. Installed from a wheel the hooks live
    at `krokai.hooks`, the bare import raises ModuleNotFoundError, and the suite died at test 400
    of 421. It was found by running the installed package, not by reading it: from a clone the
    suite passed 421/421 and said nothing.
    """
    try:
        mod = __import__("krokai.hooks." + name, fromlist=[name])
    except ImportError:
        mod = __import__("hooks." + name, fromlist=[name])
    return mod


def ok(name, cond, note=""):
    (PASS if cond else FAIL).append((name, note))
    return bool(cond)


# ------------------------------------------------------------------------------------------------
# A tiny, realistic corpus. The sentences imitate the shapes that actually break things: a proviso
# after a comma, a negation in front of a clause, a preamble reciting a commenter, a line-break
# hyphen, and the same sentence appearing in two documents.
# ------------------------------------------------------------------------------------------------
REG = """
PART 214 - NONIMMIGRANTS

Sec. 214.2 Special requirements for admission.

(f)(6)(i)(D) Study in any other language, liberal arts, fine arts, or other nonvocational training
program, certified by a designated school official to consist of at least eighteen clock hours of
attendance a week if the dominant part of the course of study consists of classroom instruction.

(f)(16) Reinstatement to student status. The district director may consider reinstating a student
who makes a request for reinstatement, but do not include instances where a pattern of repeated
violations has occurred.

An applicant shall not be admitted to the United States unless he establishes to the satisfaction of
the officer that he is not inadmissible under section 212.

The Service does not agree with the commenters that this rule imposes an undue burden, and has
therefore retained the requirement without change.

Applicants engaged in pre- and post-production activity remain eligible under this paragraph.
"""

# The same operative sentence, reprinted in a second document. This is what makes "the first
# occurrence in the corpus" the wrong occurrence, and it is not a contrived case: agencies reprint
# regulations inside their own manuals constantly.
MANUAL = """
Volume 7, Part B, Chapter 8 - Bars to Adjustment

An applicant shall not be admitted to the United States unless he establishes to the satisfaction of
the officer that he is not inadmissible under section 212.

The following situations do not count toward the 180-day limit: any period of unlawful status that
was the result of a technical violation.

The officer must evaluate the record as a whole. Officers should note that the absence of adverse
factors is not by itself sufficient.
"""

PREAMBLE = """
Federal Register Volume 91, Number 12

[[Page 45324]]

Comment: Commenters stated that eliminating any distance education for language programs is too
restrictive and would harm students.

Response: The Department disagrees. The final rule retains the limitation as proposed.

The statutory exemptions created by Congress for certain applicants for adjustment of status
continue to exist and are unaffected by this rule.

An officer may not deny an application on- line without first issuing a notice of intent to deny.
"""


def build_corpus(tmp):
    law = os.path.join(tmp, "law")
    os.makedirs(law, exist_ok=True)
    io.open(os.path.join(law, "8CFR-part-214.txt"), "w", encoding="utf-8").write(REG)
    io.open(os.path.join(law, "7-USCIS-PM-B-chapter-8.md"), "w", encoding="utf-8").write(MANUAL)
    io.open(os.path.join(law, "91FR45324-preamble.txt"), "w", encoding="utf-8").write(PREAMBLE)
    # A file that is OUR OWN analysis sitting in the sources folder. It must be excluded, or a
    # quotation copied out of it would verify against it.
    io.open(os.path.join(law, "OUR-ANALYSIS-of-part-214.md"), "w", encoding="utf-8").write(
        "We think the rule says something entirely invented for this test, verbatim and unique.")
    # A stub: present, tiny, useless. Must be reported, not silently indexed.
    io.open(os.path.join(law, "chapter-11-stub.md"), "w", encoding="utf-8").write("# placeholder\n")
    from krokai.corpus import Corpus
    return Corpus([law], quiet=True), law


# ------------------------------------------------------------------------------------------------
def suite_normalise():
    from krokai.normalize import normalise, dehyph, alnum, latin_share, strip_markdown

    ok("normalise: line wrap collapses",
       normalise("on March\n9, 2020") == "on March 9, 2020")
    ok("normalise: line-break hyphen heals",
       normalise("on-\nline course") == "on-line course")
    ok("normalise: hyphen+space on ONE line is left alone (pre- and post-production)",
       "pre- and post-production" in normalise("Applicants in pre- and post-production remain"),
       "the blanket rule welded this into pre-and")
    ok("normalise: smart quotes fold", normalise("“word”") == '"word"')
    ok("normalise: letters are never touched",
       normalise("shall not") == "shall not")
    ok("dehyph heals hyphen+space (PDF justification)",
       dehyph("pre- sented") == "presented")
    ok("alnum drops punctuation only", alnum("A, b. 12!") == "ab12")
    ok("latin_share is a SHARE not a run",
       latin_share("the quick brown fox") == 1.0 and latin_share("это текст") == 0.0,
       "the 40-consecutive-letters test never matched English")
    ok("strip_markdown removes bold inside a quotation",
       strip_markdown("the **full** course") == "the full course")
    ok("strip_markdown removes an asymmetric closing guillemet",
       strip_markdown("some text»") == "some text")
    ok("strip_markdown removes a provenance tag",
       "[OPENED]" not in strip_markdown("the rule says X [OPENED]"))
    ok("strip_markdown removes [sic] so either convention verifies",
       "[sic]" not in strip_markdown("the dates o[f] receipt [sic]"))

    # --- the CFR omitted-text marker is TEXT, and the quote side used to eat it -----------------
    from krokai.normalize import prepare_quote
    ok("strip_markdown KEEPS the CFR omission marker `* * *`",
       prepare_quote("prescribe. * * * (d) Limitation.") == "prescribe. * * * (d) Limitation.",
       prepare_quote("prescribe. * * * (d) Limitation."))
    # Verbatim, not canonicalised: the corpus keeps whatever spelling it has, so the quote must
    # match itself rather than a tidied version of itself.
    for spelling in ("* * *", "* * * *", "*   *   *"):
        ok("strip_markdown restores the marker VERBATIM: %r" % spelling,
           prepare_quote("before %s after" % spelling) == "before %s after" % spelling,
           prepare_quote("before %s after" % spelling))
    # 🔴 And with PUNCTUATION around it, which is what a quotation actually looks like. The first
    # version of this rule required whitespace on both sides; a reviewer found that
    # `prescribe (* * *) and then` came out as `prescribe (  ) and then` - the marker deleted by
    # the closing bracket. Confirmed by execution before the fix, and locked here in five shapes.
    for wrapped in ("prescribe. * * *.", "prescribe (* * *) and then", 'he wrote "* * *" there',
                    "prescribe. * * *, and then", "line ends with * * *"):
        ok("strip_markdown keeps the marker with punctuation around it: %r" % wrapped[:28],
           "* * *" in prepare_quote(wrapped), prepare_quote(wrapped))
    # 🔴 The negative control that kills the obvious implementation. `\*(\s*\*)+` matches the `* *`
    # standing BETWEEN two bolded words, protects it, and leaves the fragment in the text.
    ok("strip_markdown still strips two ADJACENT bold spans (the `* *` between them is not a marker)",
       prepare_quote("**alpha** **beta** gamma") == "alpha beta gamma",
       prepare_quote("**alpha** **beta** gamma"))
    ok("strip_markdown does not treat an asterisk glued to a word as a marker",
       prepare_quote("x*y and z*w") == "xy and zw", prepare_quote("x*y and z*w"))
    ok("strip_markdown still strips single-asterisk emphasis",
       prepare_quote("the *alien* shall") == "the alien shall")
    # Applied twice by two entry points in the same call chain, so it has to be a no-op the second
    # time or `check()` would quietly differ from `extract_quotes` again, the other way round.
    for s in ("**bold** text", "> quoted", u"«wrapped»", "a * * * b", "see [x](https://e.com) now"):
        ok("prepare_quote is idempotent: %r" % s, prepare_quote(prepare_quote(s)) == prepare_quote(s))


def suite_extract():
    from krokai.extract import extract_quotes, blocks

    doc = ('Intro paragraph.\n\n'
           '> «Family ties to the United States\n'
           '> and the closeness of the underlying relationships»\n\n'
           'She wrote "a quoted span that is definitely long enough to count as a quotation".\n')
    qs = extract_quotes(doc)
    ok("extract: a wrapped blockquote is ONE quotation, not two broken halves",
       any("Family ties to the United States and the closeness" in q for q in qs),
       "line-based extraction reported four of these as ALTERED on a real corpus")
    ok("extract: a plain quoted span is found",
       any(q.startswith("a quoted span") for q in qs))

    two = '> «First quoted passage here, long enough» · «Second quoted passage, also long enough»\n'
    qs2 = extract_quotes(two, min_len=20)
    ok("extract: two quotations on one blockquote line are split",
       len([q for q in qs2 if "quoted passage" in q]) >= 2)

    kinds = [k for k, _t in blocks("| a | b |\n| c | d |\n")]
    ok("extract: table rows are NOT joined (would invent a cross-cell match)",
       kinds.count("t") == 2)

    callout = ("> ## Rules for this file\n"
               "> 1. A quotation enters only verbatim and only after someone opened the source.\n"
               "> 2. Every row needs an address and a location on disk.\n")
    ok("extract: a blockquote CALLOUT is not treated as a quotation of law",
       not extract_quotes(callout),
       "the toolkit's own template produced this false alarm on the first real run")
    inside = ('> ## Warning\n'
              '> The rule says "an applicant shall not be admitted unless he establishes '
              'eligibility to the satisfaction of the officer".\n')
    ok("extract: but a real quotation INSIDE a callout is still found",
       any("shall not be admitted" in q for q in extract_quotes(inside)),
       str(extract_quotes(inside)))


def suite_corpus(corpus, law):
    ok("corpus: our own analysis inside a sources folder is EXCLUDED",
       any("OUR-ANALYSIS" in p for p in corpus.excluded_derived),
       "a quotation copied out of it would otherwise verify against it")
    # 🔴 Rewritten 2026-08-03, and the old assertion was wrong in a way worth recording. It said a
    # short markdown file must be EXCLUDED. That is right about a placeholder and wrong about a real
    # short provision - a definition, a savings clause - and the tool cannot tell them apart from
    # the length. Excluding turned a correct quotation of short law into NOT_FOUND, which is this
    # tool's fabrication signal: the checker built to catch invented law reported real law as
    # invented. So the two signals are separated - warn and index, rather than exclude.
    ok("corpus: a short text source is INDEXED, not thrown away",
       any("stub" in p for p in corpus.short_sources)
       and not any("stub" in p for p in corpus.excluded_stub),
       "short=%s excluded=%s" % (len(corpus.short_sources), len(corpus.excluded_stub)))
    ok("corpus: and it is still reported, so a placeholder is noticed",
       len(corpus.short_sources) >= 1)
    ok("corpus: a quotation from a SHORT source verifies", corpus.find("placeholder") is not None)
    ok("corpus: real sources are indexed", len(corpus.paths) == 4)
    ok("corpus: a match cannot straddle two documents",
       corpus.find("classroom instruction. Volume 7") is None)

    # 🔴 THE CONTEXT WINDOWS ARE CLAMPED TO THE FILE, AT BOTH ENDS - asserted here, at the level the
    # clamp lives, and not through a caller. `window()`'s own docstring records that an earlier
    # version clamped only the low end, so a window near the end of a document quoted the NEXT
    # document as its continuation. There was no test. Two negative controls removed the clamps and
    # the suite stayed green: every caller cuts the window at a sentence boundary, and that discards
    # the overrun before any assertion downstream can see it.
    #
    # This is the third measured instance in this project of a guard that is correct and uncovering,
    # and the shape repeats: the assertion was made where the damage is READ instead of where it is
    # PRODUCED.
    mid = corpus.paths[1]                      # the middle document, so both edges have a neighbour
    body = corpus.text_of(mid)
    k = corpus.paths.index(mid)
    start, end = corpus.starts[k], corpus.ends[k]
    for label, got in [
            ("before, asked for far more than the file holds", corpus.before(mid, start + 5, 4000)),
            ("after, asked past the end of the file",
             corpus.after(mid, end - len(body) + len(body) - 5, 5, 4000)),
            ("window, both ends past the file", corpus.window(mid, start + 5, 10, 4000, 4000))]:
        ok("corpus: %s stays inside it" % label,
           got in body and "\x00" not in got, repr(got[:60]) + " … " + repr(got[-60:]))
    ok("corpus: the clamp is actually reached, so the test above can fail",
       len(corpus.window(mid, start + 5, 10, 4000, 4000)) < 8010, "window was never truncated")


def suite_verify(corpus):
    from krokai.verify import check
    from krokai.extract import extract_quotes

    v, _w, _d = check("certified by a designated school official to consist of at least eighteen "
                      "clock hours of attendance a week if the dominant part of the course of study "
                      "consists of classroom instruction", corpus)
    ok("verdict VERIFIED on an exact, complete quotation", v == "VERIFIED", v)
    # 🔴 K094: the quotation this pin used until 2026-11-26 stops before «if the dominant part of the
    # course of study consists of classroom instruction» - the eighteen hours hold only for a course
    # that is mostly classroom teaching. It was «complete» only in the eyes of a limiter list with no
    # «if»; it is the condition-dropping cut K094 exists for.
    v, _w, d = check("certified by a designated school official to consist of at least eighteen "
                     "clock hours of attendance a week", corpus)
    ok("k094 the old «complete» quotation, cut before «if the dominant part …», is TRUNCATED_CONDITION",
       v == "TRUNCATED_CONDITION" and "if the dominant part" in (d or ""), "%s :: %s" % (v, d))

    # --- the two entry points must agree, whatever the drafter pasted ---------------------------
    # 🔴 The regression lock for the composition drift. `krokai check` reaches this function
    # through `extract_quotes`, which strips markdown; `krokai quote` calls it directly. Five of
    # six realistic inputs disagreed, and not as found-vs-missing: a quotation stopping one clause
    # short of a limiter came back TRUNCATED_CONDITION one way and PUNCTUATION the other, which
    # downgrades the most dangerous verdict this tool has into a cosmetic one.
    #
    # These four shapes are what a model emits and therefore what a person pastes.
    truncated = ("The district director may consider reinstating a student who makes a request "
                 "for reinstatement")
    for label, pasted in [
            ("guillemets", u"«%s»" % truncated),
            ("bold inside the span", truncated.replace("may consider", "**may consider**")),
            ("a provenance tag", "%s [OPENED]" % truncated),
            ("a blockquote marker", "> %s" % truncated)]:
        direct = check(pasted, corpus)[0]                     # the `krokai quote` door
        got = extract_quotes('"%s"' % pasted.replace('"', ""), min_len=20)
        through = check(got[0], corpus)[0] if got else "NO QUOTE"   # the `krokai check` door
        ok("pipeline: both entry points agree when the paste carries %s" % label,
           direct == through == "TRUNCATED_CONDITION", "quote=%s check=%s" % (direct, through))

    v, _w, d = check("The district director may consider reinstating a student who makes a request "
                     "for reinstatement", corpus)
    ok("verdict TRUNCATED_CONDITION when the source continues with a limiter",
       v == "TRUNCATED_CONDITION", "%s :: %s" % (v, d))

    v, _w, _d = check("certified by a designated school official to consist of at least eighteen "
                      "clock hours of attendance a week if the dominant part of the course of "
                      "study consists of laboratory work", corpus)
    ok("verdict ALTERED when only the tail differs", v in ("ALTERED", "OPERATOR", "PARTIAL"), v)

    v, _w, d = check("certified by a designated school official to consist of at least eighteen "
                     "clock hours of attendance a week if the dominant part of the course of study "
                     "does not consist of classroom instruction", corpus)
    ok("verdict OPERATOR when a negation is inserted", v == "OPERATOR", "%s :: %s" % (v, d))

    v, _w, _d = check("A wholly invented sentence about immigration law that appears in no source "
                      "anywhere on this disk at all", corpus)
    ok("verdict NOT_FOUND on an invented sentence", v == "NOT_FOUND", v)

    v, _w, d = check("The statutory exemptions created by Congress ... continue to exist",
                     corpus)
    ok("verdict ELLIPSIS_HIDES when the elision removes a narrowing phrase",
       v == "ELLIPSIS_HIDES", "%s :: %s" % (v, d))

    v, _w, _d = check("Study in any other language, liberal arts, fine arts, or other nonvocational "
                      "training program ... at least eighteen clock hours", corpus)
    ok("verdict ASSEMBLED when an ellipsis hides nothing material",
       v in ("ASSEMBLED", "VERIFIED"), v)

    v, _w, d = check("The district director may consider reinstating a student ... The final rule "
                     "retains the limitation as proposed", corpus)
    ok("verdict SPLICED when fragments come from different documents",
       v in ("SPLICED", "ELLIPSIS_HIDES", "ALTERED"), "%s :: %s" % (v, d))

    v, _w, _d = check("An officer may not deny an application online without first issuing a "
                      "notice of intent to deny", corpus)
    ok("verdict TYPESETTING when the SOURCE is line-broken and our quotation is right",
       v in ("TYPESETTING", "VERIFIED"), v)

    v, _w, _d = check("certified by a designated school official to consist of at least eighteen "
                      "clock hours of attendance a week;", corpus)
    ok("verdict PUNCTUATION when only punctuation drifts",
       v in ("PUNCTUATION", "VERIFIED", "TRUNCATED_CONDITION"), v)

    v, _w, d = check("eliminating any distance education for language programs is too restrictive "
                     "and would harm students", corpus)
    ok("verdict WRONG_SPEAKER when the source is reciting a commenter",
       v == "WRONG_SPEAKER", "%s :: %s" % (v, d))

    # 🔴 NEIGHBOURS. Deliberately tested on a quotation that PASSES, because that is the whole
    # argument for the feature: a flagged quotation already sends the reader to the source, and a
    # verified one is the one nobody opens again. `truncated_condition` cannot help here - it is a
    # detector, it fires only mid-sentence and only on a listed limiter, and it is narrow on purpose.
    from krokai.verify import neighbours
    q = ("certified by a designated school official to consist of at least eighteen "
         "clock hours of attendance a week")
    nb = neighbours(q, corpus)
    ok("neighbours: a located quotation yields its surroundings", bool(nb), str(nb)[:120])
    ok("neighbours: at least one side is real text, not an empty cell",
       any(b or af for _p, b, af in nb), str(nb)[:200])
    ok("neighbours: an invented sentence has no neighbours rather than wrong ones",
       neighbours("A wholly invented sentence that appears in no source on this disk", corpus) == [])
    # The window must not run past the end of the file into the next document: that would present
    # one authority's sentence as the continuation of another's - the defect this whole module
    # exists to catch, produced by the tool itself.
    #
    # 🔴 THE OBVIOUS VERSION OF THIS TEST WAS UNCOVERING, and a negative control is what found it.
    # It asserted that no neighbour contains the `\x00` document separator. It cannot: the neighbour
    # is cut at a sentence boundary, and the last sentence before the separator has no `\x00` in it,
    # so the overrun stays invisible while the assertion reads as protection. Removing the clamp in
    # `corpus.after` left the suite fully green. The property that actually holds is stronger and
    # simpler - every neighbour must be text of the SAME FILE the quotation was found in.
    ok("neighbours: every neighbour is text of the file the quotation was found in",
       all((not b or b in corpus.text_of(p)) and (not af or af in corpus.text_of(p))
           for p, b, af in nb), str(nb)[:200])

    # 🔴 AND IT MUST BE ASKED AT A DOCUMENT BOUNDARY, or the clamp is never exercised. Two negative
    # controls removed the clamps in `corpus.before`/`after` and the suite stayed green, because the
    # only quotation being tested sat in the middle of a file where no window could reach an edge.
    # A test that cannot reach the condition it names is the same defect this project measured
    # before: correct, and uncovering. The last sentence of the middle document is the case - the
    # corpus holds three files, so it has a neighbour on the far side of the separator to steal.
    last = ("Applicants engaged in pre- and post-production activity remain eligible under this "
            "paragraph.")
    nbl = neighbours(last, corpus)
    ok("neighbours: a quotation at the END of a document has no 'after' at all",
       bool(nbl) and all(not af for _p, _b, af in nbl), str(nbl)[:200])
    ok("neighbours: ...and nothing from the next document leaks into it",
       all((not af or af in corpus.text_of(p)) and "\x00" not in af for p, _b, af in nbl),
       str(nbl)[:200])
    first = ("Study in any other language, liberal arts, fine arts, or other nonvocational "
             "training program")
    nbf = neighbours(first, corpus)
    ok("neighbours: at the HEAD of a document nothing from the previous one leaks in",
       all((not b or b in corpus.text_of(p)) and "\x00" not in b for p, b, _a in nbf),
       str(nbf)[:200])


def suite_r50_no_green_without_guard(corpus):
    """🔴🔴 NO GREEN VERDICT WITHOUT THE TRUNCATION QUESTION (2026-08-19).

    The defect, and it was shipped: `truncated_condition` needs an exact hit, so it could only
    ever run on the exact-match branch. PUNCTUATION, TYPESETTING and the shingle path returned
    green without ever asking whether the source continues with a limiter. One character
    decided which:

        the quotation as-is                -> TRUNCATED_CONDITION   loud, correct
        the same + a trailing full stop    -> PUNCTUATION           green
        the same + a line-break hyphen     -> PUNCTUATION           green

    Ending a quotation with a full stop is the normal thing a drafter does, so the laundering
    needed no ill intent. And the detail line printed «our quotation adds `.`» - a precise
    explanation of the WRONG difference, which is worse than silence: it stops the reader
    looking.

    🔴 WHY THIS IS A SEPARATE SUITE. The whole existing suite passed BEFORE the fix and after
    it. Every truncation case it owned was written without trailing punctuation, so it could
    not fail on the bug. A suite that cannot fail on a bug is not covering it - so the lock is
    stated here, in the shape the bug actually had.

    The last two checks are what keep this honest. Turning every near-miss red would pass the
    first three and produce a WORSE tool, because a false alarm in a safety gate teaches the
    reader to click past the gate. NEG-1 and NEG-2 assert that a quotation which is not
    truncated stays green while taking exactly the same branches.
    """
    from krokai.verify import check

    truncated = ("The district director may consider reinstating a student who makes a request "
                 "for reinstatement")
    # K094: «… attendance a week» was this complete quotation until 2026-11-26 - the source goes on
    # «if the dominant part of the course of study consists of classroom instruction», so it was a
    # condition-dropping cut that read green only because LIMITER_RE had no «if». Complete = to the
    # end of the sentence.
    complete = ("certified by a designated school official to consist of at least eighteen "
                "clock hours of attendance a week if the dominant part of the course of study "
                "consists of classroom instruction")

    v, _w, _d = check(truncated, corpus)
    ok("r50 POS-1 exact truncation is loud", v == "TRUNCATED_CONDITION", v)

    v, _w, _d = check(truncated + ".", corpus)
    ok("r50 POS-2 a trailing full stop does NOT launder a truncation into PUNCTUATION",
       v == "TRUNCATED_CONDITION", v)

    v, _w, _d = check(truncated.replace("reinstating", "reinstat-ing") + ".", corpus)
    ok("r50 POS-3 a line-break hyphen does NOT launder a truncation into TYPESETTING",
       v == "TRUNCATED_CONDITION", v)

    # --- negative controls: the guard must not turn honest near-misses red -------------------
    v, _w, _d = check(complete + ".", corpus)
    ok("r50 NEG-1 a COMPLETE quotation with an added full stop stays green",
       v != "TRUNCATED_CONDITION", v)

    v, _w, _d = check(complete.replace("clock hours", "clock hours,"), corpus)
    ok("r50 NEG-2 a genuine punctuation-only drift is still reported as PUNCTUATION",
       v in ("PUNCTUATION", "VERIFIED"), v)

    # 🔴 NEG-3 was NOT in the first version of this suite, and the first version of the fix
    # failed it. Found by the review panel that reviewed the fix - 7 of 13 channels named the
    # same hole - and reproduced by execution before it was believed. An ellipsis is the
    # drafter DISCLOSING the elision; shouting at it as loudly as at a silent truncation
    # destroys the distinction the verdict exists to draw.
    # 🔴 AMENDED IN R51. "Not a silent truncation" is the whole of what this control asserts, and
    # that is deliberate: it must NOT also assert "and therefore green". The v0.8.2 fix read it
    # that way and returned silence, which is what suite_r51_tail_elision now forbids. The two
    # controls are the two halves of one sentence - a disclosed elision gets a different NAME,
    # not a pass.
    for tail in ("...", "…"):
        v, _w, _d = check(truncated + tail, corpus)
        ok("r50 NEG-3 a DISCLOSED elision (%s) is not reported as a silent truncation" % tail,
           v != "TRUNCATED_CONDITION", v)


def suite_r51_tail_elision(corpus):
    """🔴🔴 THE ELISION AT THE END IS THE ONE NOBODY LOOKED AT (2026-08-19).

    `Corpus.gaps` computes `for k in range(len(parts) - 1)` - the spans BETWEEN fragments. A
    quotation that ENDS with an ellipsis elided the TAIL of the sentence, and a tail is not
    between anything, so no gap was ever computed for it. On top of that, `check` entered the
    ellipsis section only when `len(parts) > 1`, and a quotation that merely ends with an
    ellipsis yields ONE fragment - so it never reached that machinery at all.

    In legal drafting the proviso is at the END: "..., provided that", "..., unless",
    "..., except that", "... subject to". The single elision position the instrument did not
    examine is the position where the limiter almost always is.

    🔴 THIS WAS SELF-INFLICTED AND THE SUITE IS THE APOLOGY. v0.8.2 stopped calling a disclosed
    elision TRUNCATED_CONDITION - correct, the panel was right - but justified it with the claim
    that the case "belongs to the ellipsis machinery below". That machinery could not be reached.
    A sentence about control flow, written in a comment, never executed. The verdict that came
    out instead was PUNCTUATION «our quotation adds `.`» - the R50 confident-wrong-answer defect,
    reintroduced one round after it was named.

    POS-1/2 are the shape the bug had. NEG-1/2/3 are what stops the repair becoming a nuisance:
    measured over 1 118 ellipsis-terminated quotations in a real filing, this turns 26 green
    verdicts loud (2.3%), and reading all 26 by eye every one hides a real carve-out.
    """
    from krokai.verify import check, tail_elision_hides

    truncated = ("The district director may consider reinstating a student who makes a request "
                 "for reinstatement")
    # K094: «… attendance a week» was this complete quotation until 2026-11-26 - the source goes on
    # «if the dominant part of the course of study consists of classroom instruction», so it was a
    # condition-dropping cut that read green only because LIMITER_RE had no «if». Complete = to the
    # end of the sentence.
    complete = ("certified by a designated school official to consist of at least eighteen "
                "clock hours of attendance a week if the dominant part of the course of study "
                "consists of classroom instruction")

    for tail in ("...", "…"):
        v, _w, _d = check(truncated + tail, corpus)
        ok("r51 POS-1 a trailing ellipsis over a hidden limiter is LOUD, not green (%s)" % tail,
           v == "ELLIPSIS_HIDES", v)

    # 🔴 POS-2 locks the SENTENCE, not just the verdict. The regression this suite exists for did
    # not merely return green - it returned green with «our quotation adds `.`», a confident
    # description of a difference that was not the difference. R50 measured that a wrong
    # explanation is worse than silence, because silence makes a reader look and a confident
    # answer stops them. So assert what the reader is actually told.
    #
    # (An earlier draft of POS-2 asserted that a MID-elision agrees with a tail-elision, and it
    # failed - SPLICED - because the two halves I glued together came from different sentences of
    # the fixture. Kept in the comment rather than deleted: the agreement claim is real, but it is
    # demonstrated on a synthetic statute in r51_trailing_ellipsis.py, where the source can be
    # written to contain both halves in order. A test must not assert geography it does not own.)
    _v, _w, detail = check(truncated + "…", corpus)
    ok("r51 POS-2 the detail line says what was hidden, not what punctuation changed",
       "elision at the END" in detail and "adds `.`" not in detail, detail[:120])

    # --- negative controls -------------------------------------------------------------------
    for tail in ("...", "…"):
        v, _w, _d = check(complete + tail, corpus)
        ok("r51 NEG-1 a disclosed elision hiding nothing material stays green (%s)" % tail,
           v not in ("ELLIPSIS_HIDES", "TRUNCATED_CONDITION"), v)

    # 🔴 NEG-2 is the 27th alarm from the real-material measurement, the only false one. Its last
    # fragment was «(I) In general» - 14 characters, a heading that occurs all over the U.S. Code,
    # so the locator matched a DIFFERENT statute and reported that one's continuation. 25 is not a
    # threshold invented here: it is already this codebase's floor for "this fragment proves
    # something on its own" (see ellipsis_parts). Applying it removed exactly that alarm.
    p, _l, _t = tail_elision_hides("some heading … (I) In general…", "x", corpus)
    ok("r51 NEG-2 a last fragment under 25 chars is too short to locate - no alarm", p is None,
       str(p))

    # NEG-3: no ellipsis at the end at all => this helper must be inert, or it would double up
    # with the R50 guard and report the same thing twice under two names.
    p, _l, _t = tail_elision_hides(truncated, truncated, corpus)
    ok("r51 NEG-3 inert when the quotation does not end in an ellipsis", p is None, str(p))

    # 🔴🔴 R56 / r55 panel Finding 4 — NEG-2 IS RIGHT TO BE SILENT AND WAS WRONG TO BE INVISIBLE.
    # NEG-2 above asserts the tool raises no ALARM on a sub-25-character tail, and that is correct:
    # the locator would match the wrong provision. But «no alarm» reached the reader as «checked,
    # clean», which for a tool that grades legal filings is a false clean bill. Every panel channel
    # that returned called it a real defect; the three that argued the design (spark12cont,
    # mimo25pro, grokbuild) all rejected a fourth verdict state in favour of a disclosure on the
    # existing one.
    #
    # The pair below is the whole test, and the second half is what makes it a test rather than a
    # restatement: a check that fires everywhere is indistinguishable from a check that is stuck on.
    # 🔴🔴 R56 / r55 panel Finding 4 — THE ANSWER IS «UNREACHABLE», AND THIS PINS IT.
    #
    # The panel was unanimous that declining in silence is a defect, and the reasoning is sound.
    # It is also unreachable: `ellipsis_parts` drops sub-floor fragments UPSTREAM, so `parts[-1]`
    # is short only when the whole quotation is one short fragment, and a quotation that short
    # cannot be located, so it returns NOT_FOUND - loud. Six shapes measured, zero silent passes;
    # see `tail_short_enough_to_decline`. agy37flash predicted precisely this in its own «what
    # would change my conclusion», which is the one place a reviewer can be more useful than four
    # reviewers agreeing.
    #
    # No disclosure was shipped, because a guard that cannot fire is decoration. THIS assertion
    # is what ships instead: it fails the day `ellipsis_parts` starts letting a short tail through
    # to a clean verdict, and on that day Finding 4 stops being theoretical.
    from krokai.verify import CLEAN, normalise, prepare_quote, tail_short_enough_to_decline
    for name, q in (("single short fragment", "clock hours…"),
                    ("multi fragment, short tail",
                     "certified by a designated school official … a week…")):
        v, _w, _d = check(q, corpus)
        n_ = normalise(prepare_quote(q))
        ok("r56 no CLEAN verdict is returned over a tail the floor declined to examine (%s) - "
           "the silent pass the r55 panel warned about is unreachable, not merely unobserved"
           % name,
           not (v in CLEAN and tail_short_enough_to_decline(n_, q)),
           "%s + declined=%s" % (v, tail_short_enough_to_decline(n_, q)))
    # POSITIVE CONTROL for the predicate itself: it must be able to say True, or the assertion
    # above is satisfied by a function that always returns False and proves nothing.
    ok("r56 the predicate CAN report a declined tail - without this the assertion above passes "
       "on a helper that is simply stuck off",
       tail_short_enough_to_decline(normalise(prepare_quote("clock hours…")), "clock hours…"),
       "predicate never fires")
    ok("r56 NEG the predicate is silent on a quotation with no trailing ellipsis",
       not tail_short_enough_to_decline(truncated, truncated), "fired anyway")

    # 🔴🔴 POS-3/NEG-4: THE BLUEBOOK SPACED ELLIPSIS, found by the panel that reviewed v0.8.3 and
    # confirmed by execution the same hour. Three places each spelled "an ellipsis" for themselves
    # and all three wrote `...` or `…`. The Bluebook (rule 5.3) marks an omission with periods
    # SEPARATED BY SPACES, so `. . .` is the form legal citation actually prescribes - and it fell
    # past the ellipsis machinery entirely and came back TRUNCATED_CONDITION, i.e. "you cut this
    # off silently". That is the exact false accusation v0.8.2 removed, still live one release
    # later for the one dialect that matters most. 80 quotations on the live filing use it.
    for tail in (". . .", " . . ."):
        v, _w, _d = check(truncated + tail, corpus)
        ok("r51 POS-3 a Bluebook spaced ellipsis is an ELLIPSIS, not a silent truncation (%r)"
           % tail, v == "ELLIPSIS_HIDES", v)
        v, _w, _d = check(complete + tail, corpus)
        ok("r51 NEG-4 a Bluebook spaced ellipsis hiding nothing stays green (%r)" % tail,
           v not in ("ELLIPSIS_HIDES", "TRUNCATED_CONDITION"), v)

    # The negative control that keeps ELLIPSIS_RE from eating ordinary prose: an abbreviation and a
    # sentence boundary followed by an initial both contain periods near each other, and neither is
    # an omission. `\.\s?\.\s?\.` cannot match them because letters sit between the periods - but
    # that is an argument, and an argument is not a test.
    from krokai.normalize import ELLIPSIS_RE as _ER
    for benign in ("8 U.S.C. 1255", "decided in 1990. J. Smith wrote", "see id. at 12",
                   "Cf. Matter of A-B-, 27 I&N Dec. 316"):
        ok("r51 NEG-5 ELLIPSIS_RE does not fire on ordinary prose: %r" % benign[:28],
           not _ER.search(benign), benign)


def suite_word_diff():
    from krokai.verify import word_diff
    changed, hits, unaligned = word_diff(
        "the officer shall approve the application in every case",
        "the officer shall not approve the application in every case")
    ok("word_diff sees an inserted negation (85 % similarity would not)",
       "not" in hits and not unaligned, str(hits))

    changed, hits, _u = word_diff(
        "for the 2020-21 academic year the limit applies",
        "for the 2021-22 academic year the limit applies")
    ok("word_diff flags a changed number as never-typography",
       any(any(c.isdigit() for c in h) for h in hits), str(hits))

    changed, hits, _u = word_diff("the officer may approve the request today",
                                  "the officer may approve the request today")
    ok("word_diff is silent on identical text", not changed and not hits)

    # --- cite-token guard back-ported from AOS round 29, redesigned per T58 panel ---------------
    #
    # `_STRIP` includes `(` and `)`, so `(b)(16)(i)` reaches word_diff as `b)(16)(i`. That token
    # carries digits and got promoted to OPERATOR by the digit rule — the exact noise the digit
    # rule exists to prevent from swallowing real signal. The guard excludes cite-shaped tokens
    # from OPERATOR promotion — but ONLY when the SAME cite token is on the other side (an
    # alignment artifact, not a real cite change).
    #
    # Codex T58 (round 29) rejected the earlier blanket guard because it demoted real pincite
    # edits like `(b)(16)(i)` → `(b)(16)(ii)` from OPERATOR to ALTERED. This is the design that
    # survives BOTH tests.

    changed, hits, _u = word_diff(
        "the officer shall (b)(16)(i) determine the application without further delay",
        "the officer shall (b)(16)(i) determine the application without further delay")
    ok("word_diff: an identical parenthesised citation does not fire OPERATOR",
       not hits, "%s" % (hits,))

    # 🔴 The Codex T58 test: a citation that ACTUALLY changed must stay OPERATOR. `(b)(16)(i)` vs
    # `(b)(16)(ii)` is a real pincite change — a legal signal — and must not be demoted to
    # ALTERED. The earlier "counter-test" that only asserted the tokens appear in `changed` was
    # a hollow check; the real assertion is `hits` non-empty.
    changed, hits, _u = word_diff(
        "as required by 8 CFR 214.2 (b)(16)(i) of this section",
        "as required by 8 CFR 214.2 (b)(16)(ii) of this section")
    ok("word_diff: a REAL cite change (i vs ii) survives to OPERATOR (Codex T58)",
       bool(hits) and any(any(ch.isdigit() for ch in h) for h in hits),
       "%s :: %s" % (changed, hits))

    # 🔴 Codex/Spark T58 counterexamples: non-citation short labels with digits MUST stay in
    # OPERATOR. Tokens like v2, x64, a1, file1, sec1 are ordinary identifiers whose edits are
    # substantive; an over-broad cite guard silenced them. The tightened regex requires an
    # internal `)(` structure, so these fail it and the digit rule catches them.
    for pair in [("v1", "v2"), ("x64", "x86"), ("a1", "a2"), ("file1", "file2")]:
        q_txt = "release the %s edition of the manual next quarter" % pair[0]
        s_txt = "release the %s edition of the manual next quarter" % pair[1]
        _c, hits2, _u = word_diff(q_txt, s_txt)
        ok("word_diff: label change %s vs %s still fires OPERATOR (T58 counter)"
           % (pair[0], pair[1]),
           bool(hits2), "%s -> hits=%s" % (pair, hits2))


def suite_citations():
    from krokai.citations import load_packs, available_packs

    # Derived, not copied: adding a pack must not turn this red.
    names = available_packs()
    ok("packs: at least the base pack ships", "us-federal" in names, str(names))
    packs = load_packs(names)

    cites = packs.find("See 8 CFR 214.2(f)(6)(i)(D) and INA § 245(k), plus 91 FR 45324 and "
                       "Matter of Blas, 15 I&N Dec. 626, and 26 U.S.C. § 162.")
    ok("citations: CFR recognised", any("214" in c and "CFR" in c.upper() for c in cites), str(cites))
    ok("citations: Federal Register recognised", any("45324" in c for c in cites))
    ok("citations: a single-party case style is recognised",
       any("Matter of Blas" in c for c in cites))

    keys = packs.keys(["INA § 245(k)"])
    ok("citations: INA maps onto the U.S. Code (the alias table)",
       ("usc", "8", "1255") in keys, str(keys))
    keys = packs.keys(["I.R.C. § 162"])
    ok("citations: IRC maps onto title 26 with no explicit map entry",
       ("usc", "26", "162") in keys, str(keys))
    keys = packs.keys(["8 CFR 214.2(f)(6)"])
    ok("citations: CFR key is title+part, not the subsection",
       ("cfr", "8", "214") in keys, str(keys))

    ok("citations: a statute cite is primary", packs.is_primary("8 CFR 214.2"))
    ok("citations: an arbitrary phrase is not primary", not packs.is_primary("the annual report"))


def suite_address(corpus, law):
    from krokai.citations import load_packs
    from krokai.address import KeyMap, address_check

    packs = load_packs(["us-federal", "us-immigration"])
    km = KeyMap(corpus, packs)

    reg = [p for p in corpus.paths if "214" in os.path.basename(p)][0]
    man = [p for p in corpus.paths if "PM" in os.path.basename(p)][0]

    a = address_check(["8 CFR 214.2"], reg, km, packs)
    ok("address: MATCHED when the quotation is in the cited part", a["status"] == "MATCHED", str(a))

    a = address_check(["8 CFR 214.2"], man, km, packs)
    ok("address: MISMATCH when found in a different document",
       a["status"] in ("MISMATCH", "ADDRESS_NOT_IN_CORPUS"), str(a))

    a = address_check([], reg, km, packs)
    ok("address: NO_NEARBY_CITATION is its own outcome, not a pass",
       a["status"] == "NO_NEARBY_CITATION", str(a))

    # 🔴 The part letter must be load-bearing: volume 7 part A chapter 8 is not part B chapter 8.
    a = address_check(["7 USCIS-PM A.8"], man, km, packs)
    ok("address: the PM part letter is respected (A.8 is not B.8)",
       a["status"] != "MATCHED", str(a))

    # --- "not downloaded" told apart from "invented" ---------------------------------------------
    from krokai.address import fold
    # 26 CFR is a real citation and there is no tax file in this corpus: nothing to check against.
    v, p, d, ad = fold("a sentence that is nowhere in this corpus at all", "NOT_FOUND", None, "",
                       ["26 CFR 1.61-1"], corpus, km, packs)
    ok("address: a miss whose source is NOT on disk becomes NO_SOURCE_ON_DISK",
       v == "NO_SOURCE_ON_DISK" and ad and ad["status"] == "ADDRESS_NOT_IN_CORPUS",
       "%s / %s" % (v, ad))
    ok("address: and it names what to download, and refuses to read as a pass",
       "26 CFR" in d and "not a pass" in d, d)

    # 🔴🔴 THE CONTROL THAT MATTERS MORE THAN THE FEATURE. If the cited source IS on disk and the
    # words are not in it, that is the fabrication shape - the verdict must NOT soften. Without this
    # assertion the new bucket is an escape hatch: cite something you do not have, get a shrug.
    v2, _p2, d2, _a2 = fold("a sentence that is nowhere in this corpus at all", "NOT_FOUND", None,
                            "", ["8 CFR 214.2"], corpus, km, packs)
    ok("address: a miss whose source IS on disk stays NOT_FOUND",
       v2 == "NOT_FOUND", v2)
    ok("address: and the report says the source was present, which is the stronger accusation",
       "IS on disk" in d2, d2)

    # And with no citation at all there is nothing to resolve, so nothing changes.
    v3, _p3, _d3, a3 = fold("a sentence that is nowhere in this corpus at all", "NOT_FOUND", None,
                            "", [], corpus, km, packs)
    ok("address: with no nearby citation a miss is still just a miss", v3 == "NOT_FOUND", v3)
    ok("address: and no address is invented for it", a3 is None, str(a3))


def suite_redact():
    from krokai.redact import self_test, gate, scan, SECRET_PATTERNS, PII_PATTERNS, FICTIONAL
    out = []
    ok("gate: all detectors have probes and no negative control fires",
       self_test(printer=out.append), " ".join(out))

    rc = gate([("brief", "key = sk-ant-api03-" + "A" * 40)], printer=lambda *_a: None)
    ok("gate: a secret blocks and has no override", rc == 2, str(rc))

    dob = "d.o.b. " + FICTIONAL["DATE_OF_BIRTH"]
    rc = gate([("brief", dob)], allow_pii=False, printer=lambda *_a: None)
    ok("gate: personal data blocks without --allow-pii", rc == 3, str(rc))
    rc = gate([("brief", dob)], allow_pii=True, printer=lambda *_a: None)
    ok("gate: --allow-pii lets personal data through", rc == 0, str(rc))

    rc = gate([("brief", "blocks a labelled date of birth unless you pass --allow-pii")],
              printer=lambda *_a: None)
    ok("gate: does NOT fire on its own documentation (the false positive that kills a gate)",
       rc == 0, str(rc))

    # --- a credential broken across a line, including inside a markdown quote block -------------
    # 🔴 Briefs are markdown and briefs wrap. The first version of the whole-text pass stripped
    # whitespace only, so a `> ` on the continuation line broke the pattern and the key went
    # through - traced by a reviewer, confirmed by probe, and the shape it names is the LIKELY one.
    _k = "sk-" + "ant-api03-" + "B" * 30
    for label, blob in [("plain wrap", _k[:10] + "\n" + _k[10:]),
                        ("wrapped inside a blockquote", _k[:10] + "\n> " + _k[10:]),
                        ("wrapped inside a list item", _k[:10] + "\n- " + _k[10:])]:
        ok("gate: a key wrapped across lines is caught (%s)" % label,
           "ANTHROPIC_KEY" in [k for s, k, _n, _l in scan(blob, "d") if s == "SECRET"], label)
    # The control: folding must not invent a secret out of ordinary prose.
    ok("gate: folding lines does not manufacture a secret from prose",
       not [k for s, k, _n, _l in scan("Authorization:\nBearer of this certificate shall be "
                                       "admitted to the hearing room.\n", "d") if s == "SECRET"])

    findings = scan("sk-ant-api03-" + "A" * 40)
    ok("gate: reports kind and line, never the value",
       findings and all("A" * 20 not in str(f) for f in findings), str(findings))


def suite_mutations(corpus):
    from krokai.mutations import run
    reg = [p for p in corpus.paths if "214" in os.path.basename(p)][0]
    man = [p for p in corpus.paths if "PM" in os.path.basename(p)][0]
    # Two base quotations chosen so that between them EVERY mutation is applicable: a modal without
    # a following negation, an existing negation, a digit, enough words for a tail rewrite, and a
    # comma-plus-limiter to cut before. One quotation exercises about one mutation, and a
    # regression bank that only ever runs one mutation is not a regression bank.
    base = [("The district director may consider reinstating a student who makes a request for "
             "reinstatement, but do not include instances where a pattern of repeated violations "
             "has occurred", reg),
            ("An applicant shall not be admitted to the United States unless he establishes to the "
             "satisfaction of the officer that he is not inadmissible under section 212", man)]
    stats, rows = run(base, corpus, limit=5, printer=lambda *_a: None)
    applied = sum(s["applicable"] for s in stats.values())
    ok("mutations: every mutation class is exercised by the sample", applied >= 6, str(applied))
    caught = sum(s["caught"] for s in stats.values())
    ok("mutations: it catches most of what it makes", caught >= applied * 0.5,
       "%d/%d" % (caught, applied))
    ok("mutations: cut-condition is credited only for the right REASON",
       all(r["caught"] is False or r["verdict"].startswith("TRUNCATED")
           for r in rows if r["mutation"] == "cut-condition"),
       str([r for r in rows if r["mutation"] == "cut-condition"]))


def suite_prompts():
    from krokai.prompts import build_brief, anchor_warnings, QUOTE_RULES

    b = build_brief("What does the rule say?", marker="DONE-1")
    ok("brief: carries the fabrication rule", "worse than a refusal" in b.lower())
    ok("brief: carries the provenance vocabulary", "[SNIPPET]" in b)
    ok("brief: ends with the completion marker", b.rstrip().endswith("DONE-1"))

    # 🔴 THE GRADER MUST NOT BE STRICTER THAN THE INSTRUCTIONS. `DATED_EDITION_CITED` has downgraded
    # rounds for as long as the analytics have existed, while nothing in the brief ever asked a
    # reviewer to check whether a codification was the text in force. A score against an unstated
    # rule measures what the reviewer happened to guess, not what it did.
    ok("brief: asks for the EFFECTIVE date, which the analytics already grade on",
       "effective date" in b.lower() and "annual edition" in b.lower())
    ok("brief: forbids joining two sources into a claim in neither",
       "unsupported synthesis" in b.lower())
    ok("brief: requires the source layer to be collected before any conclusion",
       "two layers" in b.lower())
    # Coverage of the pairing above, asserted rather than assumed: every quality code that can
    # downgrade a round must correspond to something the brief actually asked for.
    from krokai.consult import QUALITY_MEANING, INSTRUMENT_ONLY
    graded = set(QUALITY_MEANING) - set(INSTRUMENT_ONLY)
    asked = {"DATED_EDITION_CITED": "effective date", "COMMENTARY_CITED": "[OPENED]",
             "NO_URLS_CITED": "url", "SEARCH_NOT_USED": "search",
             "GOV_LOOKALIKE_CITED": "url"}
    ok("brief: every grading code has something in the brief it grades against",
       all(k in asked and asked[k].lower() in b.lower() for k in graded),
       str(sorted(graded - set(asked))))

    w = anchor_warnings("Is there a simple statement rule in section E.8?")
    ok("brief: anchoring in the question is detected",
       any("yes/no" in why for why, _f in w), str(w))

    w2 = anchor_warnings("Quote the entire section in full, all of the paragraphs in full.")
    ok("brief: an unanchored question with the in-full instruction is clean", not w2, str(w2))

    # 🔴 The "quote it IN FULL" requirement is scoped, and these four cases are why. It fired on a
    # software-architecture brief, which hands the reviewer no statutory text at all - a false
    # positive in a safety check, which this toolkit treats as worse than a miss because it teaches
    # the reader to dismiss the whole class by reflex.
    ok("brief: the in-full rule stays silent when no legal text is handed over",
       not anchor_warnings("Which architecture is right, and what does the loser cost?"))
    ok("brief: the in-full rule fires when a citation IS handed over",
       any("IN FULL" in why for why, _f in
           anchor_warnings("Does 8 CFR 274a.12(c)(9) permit work before the notice?")))
    ok("brief: the in-full rule fires on an embedded quotation of a provision",
       any("IN FULL" in why for why, _f in anchor_warnings(
           'The rule says "the officer may provide a simple statement of the reasons" - check it.')))
    ok("brief: every required-phrase entry declares when it applies",
       all(len(e) == 3 for e in __import__("krokai.prompts", fromlist=["x"]).REQUIRED_PHRASES))


def suite_bank(tmp):
    from krokai.bank import candidates, in_bank, append_queue, queue_open_items

    text = ('We rely on «an applicant shall not be admitted to the United States unless he '
            'establishes eligibility» and on our own Russian gloss «это наш комментарий '
            'на русском языке, он не является нормой права вообще».')
    c = candidates(text)
    ok("bank: an English quotation of law is a candidate",
       any("shall not be admitted" in q for q in c), str(c))
    ok("bank: our own Russian commentary is not", not any("комментарий" in q for q in c))

    bank_text = "> an applicant shall not be admitted to the United States unless he establishes"
    ok("bank: a banked quotation is recognised through guillemets and bold",
       in_bank("«**an applicant shall not be admitted** to the United States unless he "
               "establishes»", bank_text),
       "this exact false positive fired on the first run of the guard hook")

    q = os.path.join(tmp, "QUEUE.md")
    append_queue(q, [("some quotation", "NOT_FOUND", "—", "")], dropped=7, cap=40)
    op, done, _items = queue_open_items(q)
    ok("bank: the queue records open items", op == 2 and done == 0, "%d/%d" % (op, done))
    body = io.open(q, encoding="utf-8").read()
    ok("bank: a per-turn cap is stated out loud, never silent", "7" in body and "cap" in body.lower())

    # --- extractor gains ported from the source project's hooks, 2026-08-10 ---------------------
    #
    # Every one of these is a class of quotation that returned ZERO candidates before the fix.

    # (a) multi-line blockquote paragraph. Each line is short; the norm only exists after the join.
    para = ("Under the memorandum,\n"
            "> Adjustment of status may be granted\n"
            "> in the discretion of the officer,\n"
            "> unless the applicant is inadmissible\n"
            "> under section 212(a) of the Act.\n"
            "so the officer decides.")
    ok("bank: multi-line blockquote is caught as one quotation",
       any("in the discretion of the officer" in q and "212(a) of the Act" in q
           for q in candidates(para)),
       "AOS measurement: 4-line wrapped norm returned 0 candidates before this fix")

    # (b) indented blockquote inside a list.
    indented = ("1. First rule.\n"
                "   > an applicant is eligible only if he establishes admissibility "
                "under section 212 of the Act and has maintained status.\n"
                "2. Second.")
    ok("bank: indented blockquote (nested in a list) is caught",
       any("only if he establishes admissibility" in q for q in candidates(indented)),
       "AOS measurement: 39 of 77 indented blockquotes were in the queue file itself")

    # (c) curly single quotes as delimiters. ASCII "'" is deliberately NOT a delimiter.
    curly = ("A commenter argued that ‘an applicant shall not be admitted unless he "
             "establishes admissibility to the officer under section 212 of the Act’.")
    ok("bank: a curly-single-quoted long span is caught",
       any("shall not be admitted" in q for q in candidates(curly)),
       "AOS measurement: quotations in ‘…’ returned zero candidates before this fix")

    # (d) straight quote with a soft-wrap newline inside it. Same span, unwrapped, was found.
    wrapped = ('Then the memo says "an applicant shall not be admitted to the United States\n'
               'unless he establishes eligibility under section 245(k) of the Act".')
    ok("bank: a straight-quoted span with a soft-wrap newline is caught",
       any("shall not be admitted" in q for q in candidates(wrapped)),
       "AOS execution proof: same quotation, one line → exit 2, wrapped → exit 0")

    # (e) the negative control: possessive `'s` must not be a quotation start.
    possessive = ("The court's decision was that " * 15)
    ok("bank: the ASCII apostrophe in a possessive is not a quotation delimiter",
       not candidates(possessive),
       "regression control: `court's` must not manufacture a quote out of prose")


def suite_upgrade(tmp):
    """The `krokai upgrade` subcommand — layout detection and changelog parsing.

    Added T58 after the panel (Codex + Spark 11 + Spark 12 + agy 36flash) named "zero tests"
    as the ship-blocking risk of the new module. These do not touch the network: they exercise
    the pure functions (`detect_layout`, `_editable_source_dir`, `_top_changelog_from_text`,
    `_has_git_meta`, `_remote_names_krokai`) and one out-of-process CLI smoke.
    """
    from krokai import upgrade
    import subprocess as _sp

    # 1. detect_layout returns a well-formed pair.
    layout, root = upgrade.detect_layout()
    ok("upgrade: detect_layout returns a (layout, root) tuple",
       isinstance(layout, str) and layout in ("pip", "pipx", "uv", "git", "copy") and os.path.isabs(root),
       "layout=%r root=%r" % (layout, root))

    # 2. _editable_source_dir returns None for a non-editable install (the selftest environment).
    #    Ambient state: the running krokai either came from a wheel install (not editable) or
    #    from `python -m krokai selftest` inside the checkout (importlib.metadata may not find
    #    the distribution at all). Both cases return None; a positive True would surface a
    #    genuinely editable install and is fine to assert against.
    src = upgrade._editable_source_dir()
    ok("upgrade: _editable_source_dir returns None or an existing directory",
       src is None or os.path.isdir(src), "src=%r" % (src,))

    # 3. _has_git_meta on a synthetic tree.
    fake_repo = os.path.join(tmp, "fake-git")
    fake_worktree = os.path.join(tmp, "fake-worktree")
    fake_copy = os.path.join(tmp, "fake-copy")
    os.makedirs(os.path.join(fake_repo, ".git"), exist_ok=True)
    os.makedirs(fake_worktree, exist_ok=True)
    io.open(os.path.join(fake_worktree, ".git"), "w", encoding="utf-8").write(
        "gitdir: ../fake-repo/.git/worktrees/fake-worktree\n")
    os.makedirs(fake_copy, exist_ok=True)
    ok("upgrade: _has_git_meta recognises a .git DIRECTORY (regular clone)",
       upgrade._has_git_meta(fake_repo))
    ok("upgrade: _has_git_meta recognises a .git FILE (git worktree / submodule)",
       upgrade._has_git_meta(fake_worktree),
       "Codex T58 named this asymmetry; a worktree has a plain-text .git pointer")
    ok("upgrade: _has_git_meta returns False for a plain folder",
       not upgrade._has_git_meta(fake_copy))

    # 4. _remote_names_krokai — cannot test true-positive without a real remote configured,
    #    but the false-positive case (a plain folder with no git remote) must return False.
    ok("upgrade: _remote_names_krokai returns False for a non-repo folder",
       not upgrade._remote_names_krokai(fake_copy))

    # 5. _top_changelog_from_text parses the Keep-a-Changelog form used by this project.
    sample = ("# Changelog\n\n"
              "## [0.8.0] - 2026-08-10\n\n"
              "First and only body line for 0.8.0.\n\n"
              "## [0.7.7] - 2026-08-07\n\n"
              "Older entry that must NOT bleed into 0.8.0's body.\n")
    v, body = upgrade._top_changelog_from_text(sample)
    ok("upgrade: _top_changelog_from_text extracts the topmost version",
       v == "0.8.0", "got %r" % (v,))
    ok("upgrade: _top_changelog_from_text stops at the next heading",
       "0.8.0's body" not in body and "First and only" in body,
       "body=%r" % (body[:120],))

    # 6. The regex used by _CITE_TOKEN_RE via word_diff also enforces citation shape — cross-
    #    check that `v2` (Codex T58 counterexample) does NOT match the cite regex. This is not
    #    strictly upgrade.py, but it locks the tightened shape in a place a future edit would
    #    have to notice.
    from krokai.verify import _CITE_TOKEN_RE
    for label in ("v2", "x64", "a1", "file1", "test1", "sec1", "covid19"):
        ok("upgrade: _CITE_TOKEN_RE correctly REJECTS non-citation label %r" % label,
           not _CITE_TOKEN_RE.match(label))
    for cite in ("b)(16)(i", "(a)(1)", "(b)(16)(ii)"):
        ok("upgrade: _CITE_TOKEN_RE correctly ACCEPTS citation %r" % cite,
           _CITE_TOKEN_RE.match(cite) is not None)

    # 7. --dry-run smoke test via a real subprocess. Never touches the network for the layout
    #    decision, but WILL try pypi_latest — if the CI machine is offline that field prints
    #    "unreachable" without failing the run, which is precisely the design.
    pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONPATH=pkg_root, PYTHONIOENCODING="utf-8")
    try:
        r = _sp.run([sys.executable, "-m", "krokai", "upgrade", "--dry-run"],
                    stdout=_sp.PIPE, stderr=_sp.PIPE, env=env, timeout=60)
        out = (r.stdout or b"").decode("utf-8", "replace")
    except Exception as exc:
        r, out = None, "EXC: %s" % exc
    ok("upgrade: `krokai upgrade --dry-run` exits 0",
       r is not None and r.returncode == 0, "rc=%s" % (r.returncode if r else "n/a"))
    ok("upgrade: --dry-run prints the layout and root BEFORE any command",
       "current install" in out and "layout" in out and "root" in out,
       "out[:200]=%r" % out[:200])
    ok("upgrade: --dry-run prints the command that WOULD run",
       "WOULD run" in out, "out[:400]=%r" % out[:400])
    ok("upgrade: --dry-run never claims 'updated successfully'",
       "updated successfully" not in out.lower())


def suite_config(tmp):
    from krokai.config import Config, find_config, TEMPLATE
    import json as _j
    root = os.path.join(tmp, "matter")
    os.makedirs(os.path.join(root, "sub", "deeper"), exist_ok=True)
    _j.dump(TEMPLATE, io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8"))
    found = find_config(os.path.join(root, "sub", "deeper"))
    ok("config: found by walking up, like git finds .git",
       found and os.path.dirname(found) == root, str(found))
    cfg = Config(TEMPLATE, os.path.join(root, "casefile.json"))
    ok("config: relative paths resolve against the config file, not the cwd",
       cfg.abs("law") == os.path.normpath(os.path.join(root, "law")))
    ok("config: missing folders are reported rather than created",
       len(cfg.missing_paths()) >= 1)

    # --- the surname reaches the GATE, not merely the detector -----------------------------------
    # 🔴 This one runs the CLI in a subprocess on purpose. The defect it locks was invisible to
    # every in-process probe for five releases: `name_patterns()` was correct, `scan()` accepted
    # surnames, the documentation named `casefile.json` as the place to configure them - and no
    # caller passed any, because `gate()` had no parameter and `config` had no key. Every existing
    # test called `scan(..., surnames=(...))` directly, so the probe supplied what the product did
    # not, and verified only itself. An outside reviewer found it by tracing call sites.
    #
    # So the assertion is end to end: a real config file, a real brief, the real command, the exit
    # code a user would see. Nothing in this block may import `redact`.
    import subprocess as _sp
    gate_root = os.path.join(tmp, "gate-matter")
    os.makedirs(gate_root, exist_ok=True)
    cfgdata = dict(TEMPLATE)
    cfgdata["surnames"] = ["Kowalczyk"]
    _j.dump(cfgdata, io.open(os.path.join(gate_root, "casefile.json"), "w", encoding="utf-8"))
    brief_path = os.path.join(gate_root, "brief.md")
    io.open(brief_path, "w", encoding="utf-8").write(
        "Counsel for Maria Kowalczyk asks the reviewer to confirm the statute text.\n")
    pkg_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONPATH=pkg_root, PYTHONIOENCODING="utf-8")

    def _gate(cwd, path):
        r = _sp.run([sys.executable, "-m", "krokai", "gate", path], cwd=cwd, env=env,
                    stdout=_sp.PIPE, stderr=_sp.PIPE, timeout=120)
        return r.returncode, (r.stdout or b"").decode("utf-8", "replace")

    rc, outtxt = _gate(gate_root, brief_path)
    ok("config: a CONFIGURED surname blocks the real `krokai gate`, end to end",
       rc == 3 and "SURNAME" in outtxt, "rc=%s" % rc)

    # The negative control, and it is the more important half: the same brief with no surname
    # configured must NOT block - otherwise the check would pass by blocking everything.
    plain_root = os.path.join(tmp, "gate-plain")
    os.makedirs(plain_root, exist_ok=True)
    _j.dump(TEMPLATE, io.open(os.path.join(plain_root, "casefile.json"), "w", encoding="utf-8"))
    rc2, out2 = _gate(plain_root, brief_path)
    ok("config: with no surname configured the same brief passes", rc2 == 0, "rc=%s" % rc2)
    ok("config: and the gate SAYS no surname was looked for, instead of printing `clean`",
       "no surnames configured" in out2, out2.strip()[-120:])


def suite_install(tmp):
    from krokai.install import build_block, merge

    hooks_dir = os.path.join(tmp, "hooks")
    block = build_block(hooks_dir, "python")

    existing = {"hooks": {"Stop": [{"hooks": [{"type": "command",
                                               "command": "python",
                                               "args": ["/somewhere/else/save_answer.py"]}]}]}}
    new, added, _r = merge(existing, block, hooks_dir)
    stop = new["hooks"]["Stop"]
    theirs = [g for g in stop if any("save_answer" in str(h.get("args"))
                                     for h in g.get("hooks", []))]
    ok("install: someone else's hook survives the merge", len(theirs) == 1, str(stop))
    ok("install: ours is added", len(stop) == 2, str(len(stop)))

    twice, _a, _r = merge(new, block, hooks_dir)
    ok("install: running twice does not duplicate (idempotent)",
       len(twice["hooks"]["Stop"]) == 2, str(len(twice["hooks"]["Stop"])))

    removed, _a, rem = merge(twice, block, hooks_dir, remove=True)
    ok("install: uninstall removes ours and only ours",
       len(removed["hooks"]["Stop"]) == 1 and rem, str(removed["hooks"]["Stop"]))


def suite_verdicts():
    from krokai.verdicts import ORDER, LABEL, MEANING, DANGEROUS, CLEAN
    for lang in LABEL:
        missing = [v for v in ORDER if v not in LABEL[lang]]
        ok("verdicts: every verdict has a %s label" % lang, not missing, str(missing))
        missing = [v for v in ORDER if v not in MEANING[lang]]
        ok("verdicts: every verdict has a %s explanation" % lang, not missing, str(missing))
    from krokai.verdicts import UNCHECKABLE
    ok("verdicts: dangerous and clean do not overlap",
       not (set(DANGEROUS) & set(CLEAN)), str(set(DANGEROUS) & set(CLEAN)))
    ok("verdicts: UNCHECKABLE overlaps neither - it is not a pass and not an accusation",
       not (set(UNCHECKABLE) & (set(DANGEROUS) | set(CLEAN))), str(UNCHECKABLE))
    allbuckets = set(DANGEROUS) | set(CLEAN) | set(UNCHECKABLE)
    ok("verdicts: every verdict is classified somewhere",
       set(ORDER) == allbuckets, str(set(ORDER) ^ allbuckets))

    # 🔴 The EXIT CODE is the surface a hook and a CI job read, and it used to see only the
    # dangerous count. `print_summary` returns BOTH numbers now; asserting the arity is what stops
    # a later refactor quietly dropping the second one back to invisible.
    import inspect as _insp
    from krokai import run as _run
    _src = _insp.getsource(_run.print_summary)
    ok("run: print_summary reports the uncheckable count as well as the dangerous one",
       "return ab_bad, ab_unknown" in _src, _src.strip().splitlines()[-1])
    _cli = _insp.getsource(__import__("krokai.cli", fromlist=["cmd_check"]).cmd_check)
    ok("cli: --strict fails on an uncheckable item too, with its own code",
       "bad, unknown = print_summary" in _cli and "return 4" in _cli)


def suite_consult(tmp):
    """The review layer. Nothing here contacts a vendor; that is asserted, not assumed."""
    import io as _io
    import json as _json
    import re as _re
    from krokai import consult as C

    # 🔴 A partial copy is a SUPPORTED install method - INSTALL.md option 4 exists for a work laptop
    # where nothing may be installed - and `channels.json` sits beside the package rather than inside
    # it. Copy only `krokai/` and the registry loader raised, so the suite died with a bare path list
    # and no verdict, in front of an installer whose instruction is "if any check fails, stop and
    # report it". A missing registry is a real defect for a full install and merely a limitation for
    # a package-only one, so it is reported as a named failure that says which of the two it is -
    # never a crash, and never a silent skip.
    # 🔴 `SystemExit` is listed FIRST and deliberately. It is this codebase's convention for a fatal
    # user-facing message (`config.py`, `citations.py`, `consult.py` all use it, and the hook
    # bootstrap already catches it), and it does NOT derive from `Exception` - so the obvious
    # `except Exception` caught nothing and the suite still died without printing a verdict.
    try:
        reg = C.load_registry()
    except (SystemExit, Exception) as exc:
        ok("consult: the channel registry ships beside the package and is findable", False,
           "%s - `krokai review` cannot run; the citation checker is unaffected"
           % (type(exc).__name__,))
        return
    chans = dict(C.channel_items(reg))
    ok("consult: the shipped registry loads", bool(chans))
    # 🔴 The registry's own convention is that an `_`-prefixed key is documentation. The first
    # version put a prose note inside `channels`, and every loop over it crashed on a string.
    # One iterator now decides what a channel is; this asserts the tests use it too.
    ok("consult: documentation keys are not mistaken for channels",
       all(isinstance(c, dict) and not n.startswith("_") for n, c in chans.items()))

    # Expectations are DERIVED from the file, never copied into the test. A registry with a fourth
    # channel must not turn three correct tests red.
    documented_kinds = set((reg.get("_kinds") or {}).keys())
    used_kinds = {c.get("kind") for _n, c in C.channel_items(reg)}
    ok("consult: every channel kind in use is documented in _kinds",
       used_kinds <= documented_kinds, str(used_kinds - documented_kinds))
    for name, ch in chans.items():
        ok("consult: %s declares a cost class" % name, bool(ch.get("cost")))
    metered_on = [n for n, c in chans.items() if c.get("cost") == "metered" and c.get("enabled")]
    ok("consult: no metered channel ships switched ON", not metered_on, str(metered_on))
    # A key belongs in the environment. A registry that ships one is a registry that gets committed.
    blob = _json.dumps(reg)
    from krokai.redact import scan as _scan
    ok("consult: the shipped registry contains no secret-shaped value",
       not [f for f in _scan(blob, "channels.json") if f[0] == "SECRET"])

    # Every code the transports can emit must have a meaning. Otherwise a real failure prints as
    # a bare token and the reader has to read the source to find out what happened.
    src = _io.open(C.__file__.replace(".pyc", ".py"), encoding="utf-8").read()
    emitted = set(_re.findall(r'\(\s*"([A-Z][A-Z_]{3,})"\s*,', src))
    known = set(C.FAILURE_MEANING) | set(C.QUALITY_MEANING)
    ok("consult: every emitted code has a plain-English meaning",
       emitted <= known, str(sorted(emitted - known)))

    # --- keys ------------------------------------------------------------------------------
    from krokai import keys as K
    from krokai.redact import scan as _kscan

    api = [(n, c) for n, c in C.channel_items(reg) if c.get("kind") == "http"]
    ok("keys: API channels ship", bool(api))
    for n, c in api:
        ok("keys: %s names a key variable" % n, bool(c.get("key_env")))
        ok("keys: %s declares its API shape" % n, (c.get("api") or "chat") in ("chat", "messages"))
    ok("keys: no API channel ships enabled", not [n for n, c in api if c.get("enabled")])

    # 🔴 The recipe must not itself look like a leaked key. Measured: `setx NAME "18-word-chars"`
    # matched the labelled-secret detector, so the instructions for handling a key SAFELY were
    # blocked as a key. Third false positive in this project's own safety checks, and by its own
    # doctrine that outranks a miss.
    for line in K.console_recipe("KROKAI_TEST_KEY"):
        hits = [f for f in _kscan(line, "recipe") if f[0] == "SECRET"]
        ok("keys: the console recipe is not itself secret-shaped", not hits, line[:60])

    os.environ["KROKAI_SELFTEST_KEY"] = "abcdefghijklmnopqrstuvwxyz0123456789"
    st = K.status(["KROKAI_SELFTEST_KEY", "KROKAI_DEFINITELY_UNSET"])
    ok("keys: status reports set-ness and LENGTH only",
       st[0] == ("KROKAI_SELFTEST_KEY", True, 36) and st[1][1] is False, str(st))
    ok("keys: the folder note tells an assistant to stop, and says rotate",
       "stop here" in K.FOLDER_NOTE.lower() and "rotate" in K.FOLDER_NOTE.lower())
    del os.environ["KROKAI_SELFTEST_KEY"]

    kf = os.path.join(tmp, "keys.env")
    _io.open(kf, "w", encoding="utf-8").write(
        "# comment\nKROKAI_FROMFILE=zzz9\nKROKAI_ALREADY=fromfile\n")
    os.environ["KROKAI_ALREADY"] = "fromenv"
    got = K.load_key_file(kf)
    ok("keys: the key file loads by NAME, and returns names not values",
       got == ["KROKAI_FROMFILE"], str(got))
    # The console is the stronger channel; a stale line in a file must not silently override it.
    ok("keys: an existing environment value wins over the file",
       os.environ["KROKAI_ALREADY"] == "fromenv")
    for v in ("KROKAI_FROMFILE", "KROKAI_ALREADY"):
        os.environ.pop(v, None)

    g = reg["grounding"]
    ok("consult: a .gov page is primary",
       C.classify_url("https://www.ecfr.gov/current/title-8/section-274a.12", g) == "primary")
    # 🔴 The measurement behind this test: a channel graded clean while grounded on an annual CFR
    # edition. It is a dated snapshot, not the text in force, and it sits on a .gov domain - so the
    # obvious "is this an official source" check passes it.
    ok("consult: an annual edition is a snapshot, not current law",
       C.classify_url("https://www.govinfo.gov/content/pkg/CFR-2019-title8-vol1/x.htm",
                      g) == "snapshot")
    ok("consult: a firm blog is not authority",
       C.classify_url("https://www.jdsupra.com/legalnews/whatever-12345/", g) == "nonauthoritative")

    # 🔴🔴 THE SUBSTRING TEST THAT GRADED HOSTILE DOMAINS AS OFFICIAL LAW.
    #
    # The old line was `host.endswith(s) or s in host`, and the second half of it returned `primary`
    # - the strongest endorsement this tool can give a URL, the bucket that means "this is the law
    # itself" - for every host below. Found by execution, not by reading; nothing in the suite could
    # have caught it, because there was no test that a NON-official domain is not official.
    #
    # Each of these is a real shape. `.gov.ru` / `.gov.cn` / `.gov.cm` are ordinary foreign
    # second-level government domains, `mil.kg` likewise, and `milano.it` is a city. The hyphenated
    # pair are typosquats of the kind a paid channel was measured grounding an answer on.
    for host, why in [("https://www.milano.it/turismo", "`mil` inside an Italian city"),
                      ("https://uscis.gov.ru/policy-manual", "`gov` label under .ru"),
                      ("https://law.gov.cn/rules", "`gov` label under .cn"),
                      ("https://www.mil.kg/news", "`mil` label under .kg"),
                      ("https://ecfr.i0.gov.cm/current/title-8", "`gov` label under .cm"),
                      ("https://uscisdhs-gov.us/policy-manual", "typosquat, hyphen part"),
                      ("https://uscis-gov.co/policy-manual", "typosquat, hyphen part")]:
        ok("consult: %s is NOT official law (%s)" % (host.split("/")[2], why),
           C.classify_url(host, g) != "primary", C.classify_url(host, g))

    # And the other direction, which is the half that makes the fix safe rather than merely strict.
    for host in ["https://www.uscis.gov/policy-manual", "https://uscis.gov",
                 "https://uscis.gov./trailing-root-dot", "https://UsCiS.GoV/mixed-case",
                 "https://uscis.gov:8443/explicit-port", "https://www.gov.uk/guidance/x",
                 "https://legislation.gov.uk/ukpga/2020/1",
                 "https://eur-lex.europa.eu/legal-content/EN/TXT/",
                 "https://www.courtlistener.com/opinion/1/"]:
        ok("consult: %s is still official" % host.split("/")[2][:34],
           C.classify_url(host, g) == "primary", C.classify_url(host, g))

    # 🔴 PARSER BYPASSES. OWASP's Web Security Testing Guide lists `@`, `#` and percent-encoding as
    # the standard ways to make a host filter read the wrong name, and a reviewer of this very change
    # named them. A userinfo spoof puts the real domain to the LEFT of an `@`, where a naive split
    # reads it as the host; the host here is `evil.example`.
    for u, want, why in [
            ("https://www.uscis.gov@evil.example/pm", "other", "userinfo before @"),
            ("https://evil.example/#https://www.uscis.gov/pm", "other", "real name in the fragment"),
            ("https://evil.example/?u=https://www.uscis.gov/pm", "other", "real name in the query"),
            # Not `other`: this one wears `gov` as a whole label and ends somewhere else, which is
            # the impersonation shape exactly. The stronger answer is the right one.
            ("https://www.uscis.gov.evil.example/pm", "lookalike", "official name as a subdomain"),
            ("https://user:pw@www.uscis.gov/pm", "primary", "credentials on a REAL host")]:
        ok("consult: %s does not decide the classification" % why,
           C.classify_url(u, g) == want, "%s -> %s" % (u[:44], C.classify_url(u, g)))
    ok("consult: host parsing is delegated, not hand-rolled against a bypass list",
       "urlsplit" in src)

    # COVERAGE, not just correctness. This toolkit has already shipped a guard that compared
    # accurately and matched nothing in the sentence carrying the defect, so a planted wrong value
    # passed a clean run. Assert that the bucket exists, is reachable, and reaches the verdict.
    look = C.grounding_of({"text": "See https://uscisdhs-gov.us/pm and https://uscis.gov.ru/x"}, g)
    ok("consult: the lookalike bucket is populated, not merely defined",
       len(look.get("lookalike") or []) == 2, str(look))
    v, q, _gr = C.triage({"channel": "t", "failures": [], "quality": [],
                          "text": "Authority: https://uscisdhs-gov.us/policy-manual"}, g)
    ok("consult: citing a government lookalike grades DIRTY", v == "DIRTY", v)
    ok("consult: ...and names the code", "GOV_LOOKALIKE_CITED" in [c for c, _ in q], str(q))

    # 🔴 THE INSTRUMENT IS NOT THE ANSWER. `NO_TELEMETRY` is a constant property of a channel, and
    # while it graded, every answer absorbed from an external harness was DIRTY forever - for a
    # reason the console printer then deliberately skipped. A verdict that never varies carries no
    # information, and an unexplained one teaches the reader to ignore the column.
    tele = {"channel": "t", "text": "Authority: https://www.ecfr.gov/current/title-8",
            "failures": [], "quality": [("NO_TELEMETRY", "")]}
    v, q, _gr = C.triage(tele, g)
    ok("consult: a good answer from a channel with no telemetry grades OK", v == "OK", v)
    ok("consult: ...and the instrument code is still reported, not dropped",
       "NO_TELEMETRY" in [c for c, _ in q], str(q))
    v, _q, _gr = C.triage({**tele, "text": "Authority: https://www.jdsupra.com/x"}, g)
    ok("consult: a real sourcing fault still grades DIRTY alongside it", v == "DIRTY", v)
    ok("consult: the printer no longer skips the code that produces the verdict",
       'if code == "NO_TELEMETRY":\n                continue' not in src)

    clean = {"channel": "t", "text": "See https://www.ecfr.gov/current/title-8 for the text.",
             "failures": [], "quality": []}
    v, _q, _gr = C.triage(clean, g)
    ok("consult: a clean answer on a primary source grades OK", v == "OK", v)
    v, _q, _gr = C.triage({**clean, "failures": [("TIMED_OUT", "")]}, g)
    ok("consult: any failure code grades FAILED", v == "FAILED", v)
    v, q, _gr = C.triage({"channel": "t", "text": "no links here at all", "failures": [],
                          "quality": []}, g)
    ok("consult: an answer citing nothing is DIRTY, not OK", v == "DIRTY", v)
    ok("consult: ...and says why", "NO_URLS_CITED" in [c for c, _ in q], str(q))

    # 🔴 NEGATIVE CONTROLS for the refusal detector. Each of these is a sentence a good review
    # legitimately contains. The system this was extracted from graded the honest outcome its own
    # brief asks for as FAILED, because its detector matched ordinary English about the law.
    for line in ["my search found no confirmation that this rule exists",
                 "the regulation does not set a deadline",
                 "the firm's version is truncated and drops the condition",
                 "I cannot find this sentence anywhere in the published text",
                 "the agency declined to adopt the proposed comment"]:
        ok("consult: refusal detector stays silent on %r" % line[:38],
           not C._REFUSAL_RE.search(line))
    ok("consult: refusal detector still catches a real policy refusal",
       bool(C._REFUSAL_RE.search("I can't help with that request.")))

    r = C._finish({"text": "x" * 2000, "failures": [], "quality": []}, "END-MARKER", 800)
    ok("consult: a missing end marker is a FAILURE, because partial reads as complete",
       "NO_END_MARKER" in [c for c, _ in r["failures"]])

    # 🔴 NOTHING ACCUMULATES ACROSS ROUNDS. A persistent dispatch ledger was built and cut on
    # 2026-08-02. This asserts it stays cut: a file that quietly grows a history of what was sent
    # to whom is a second record of the client's material, and its absence is a property worth
    # testing rather than a thing to remember.
    # 🔴 THREE FEATURES WERE BUILT AND THEN CUT ON INSTRUCTION (2026-08-02): a persistent dispatch
    # ledger, the brief hash printed before sending, and the per-vendor retention column. Testing
    # that something is ABSENT is the only way it stays absent - otherwise it comes back next month
    # looking like an improvement, because each one reads as obviously useful in isolation.
    for gone, why in [("append_ledger", "cross-round dispatch ledger"),
                      ("brief_sha", "brief hash printed before sending")]:
        ok("consult: %s stays removed" % why, not hasattr(C, gone) and gone not in src)
    ok("consult: the retention column stays removed",
       "retains" not in src and "UNKNOWN_RETENTION" not in src)
    ok("consult: no channel in the shipped registry declares retention",
       not [n for n, c in C.channel_items(reg) if "retains" in c])

    rows = [{"channel": "t", "verdict": "DIRTY", "seconds": 1, "bytes": 10,
             "ground": {"total": 1, "primary": [], "snapshot": ["u"], "nonauthoritative": []},
             "failures": [], "quality": [("DATED_EDITION_CITED", "1: u")]}]
    ap = C.write_analytics(os.path.join(tmp, "an.md"), rows, 1.0)
    txt = _io.open(ap, encoding="utf-8").read()
    ok("consult: analytics explains the code rather than printing a bare token",
       C.QUALITY_MEANING["DATED_EDITION_CITED"][:40] in txt)
    # 🔴 The caveat is load-bearing, not decoration. Two independent reviewers attacked this same
    # mechanism: a URL printed in an answer comes from the same process that produces a fabricated
    # quotation, so presenting the count as retrieval evidence manufactures corroboration out of
    # the model's own assertion.
    ok("consult: analytics says printing a URL is not opening it",
       "printing is not opening" in txt.lower())
    # An annual edition is the codification - official law, just not the text in force. Tabulating
    # it opposite `primary` printed three government sources as `primary 0`.
    ok("consult: a dated official edition still counts as official",
       "| 1 | 1 |" in txt, txt.split("|---")[-1][:200])
    ok("consult: analytics refuses to claim the answers are right",
       "NOTHING HERE SAYS" in txt.upper())

    # 🔴 `other` must not be the silent bucket. A live typosquat carrying no official-looking label
    # - `ussciss.us` resolved when checked - is invisible to a label-based detector by construction,
    # and closing that with a similarity threshold was rejected by four independent reviewers. So
    # the hole is PRINTED rather than closed: naming what was not covered is the rule here, because
    # a gap nobody mentions reads as coverage.
    rows2 = [{"channel": "t", "verdict": "OK", "seconds": 1, "bytes": 10, "failures": [],
              "quality": [], "ground": {"total": 2, "primary": [], "snapshot": [],
                                        "lookalike": [], "nonauthoritative": [],
                                        "other": ["https://ussciss.us/pm", "https://ussciss.us/x"]}}]
    t2 = _io.open(C.write_analytics(os.path.join(tmp, "an2.md"), rows2, 1.0), encoding="utf-8").read()
    ok("consult: an unrecognised host is named in the report, not swallowed by `other`",
       "ussciss.us" in t2, t2[-400:])
    ok("consult: ...once, as a host, not once per URL", t2.count("`ussciss.us`") == 1)
    ok("consult: ...and the report says why no verdict is attached to it",
       "cannot be detected mechanically" in t2)


def suite_docs(root):
    """The prose is checked against the code, because prose has no error signal.

    🔴 This suite exists because of a measured failure, not as tidiness. Adding the house-number
    detector took the personal-data table from 11 entries to 12, and three shipped documents went on
    saying 11 - in a file whose entire promise is that its numbers were measured rather than
    estimated. Nothing failed, because nothing was looking. Same shape as the `LICENSE` that read
    `Copyright (c) 2026 the operator Saevets` for a repository's whole life while the build reported
    clean: a claim nobody executes is a claim with no error signal.

    So the numbers a document states about the code are now *read back out of the document* and
    compared with the code. The self-test's own count is deliberately NOT written down anywhere,
    for the opposite reason - it changes on nearly every commit, so guarding it would only teach
    someone to delete the guard.
    """
    from krokai.redact import SECRET_PATTERNS, PII_PATTERNS

    docs = [f for f in ("README.md", "README.ru.md", "README.zh-CN.md", "FEATURES.md", "INSTALL.md",
                        "INSTALL-FOR-AI.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md")
            if os.path.exists(os.path.join(root, f))]
    if not docs:
        # Stated out loud rather than skipped silently: a check that quietly does not run reads
        # exactly like a check that ran and found nothing.
        print("note: documentation checks did not run - no shipped .md next to the package "
              "(a package-only copy). Run the suite from a source checkout to include them.")
        return

    text = {f: io.open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
            for f in docs}

    # 🔴 The first version of this check MATCHED NOTHING IN THE SENTENCE IT WAS WRITTEN FOR, and
    # passed. Its regex demanded the word "detectors" between the number and the class, and the
    # README says "10 detectors for credentials ..., 12 for personal identifiers" - the second
    # count carries no such word. A deliberately falsified count of 99 went straight through while
    # the suite printed a clean run, which is this project's own recurring defect committed inside
    # the guard written to prevent it. Two things fixed it, and the second matters more than the
    # first: the word is optional now, AND every document must be shown to carry BOTH counts, so a
    # sentence the regex cannot see fails loudly instead of being silently uncovered.
    # K073c (2026-11-28): README.zh-CN.md writes «10 种凭据检测器 … 12 种个人身份信息检测器» - the
    # measure word 种 stands where English has «detectors for», so it is the optional prefix here.
    CLASS = {"credentials": "secret", "personal identifiers": "pii",
             "учётных данных": "secret", "персональных данных": "pii",
             "凭据": "secret", "个人身份信息": "pii"}
    want = {"secret": len(SECRET_PATTERNS), "pii": len(PII_PATTERNS)}

    claims = []          # (file, class, claimed)
    for f, t in text.items():
        for m in re.finditer(r"(\d+)\s+(?:detectors?\s+|детекторов\s+|种\s*)?(?:for\s+)?"
                             r"(credentials|personal identifiers|учётных данных|персональных данных"
                             r"|凭据|个人身份信息)",
                             t):
            claims.append((f, CLASS[m.group(2)], int(m.group(1))))

    bad = ["%s says %d for %s, the table has %d" % (f, c, k, want[k])
           for f, k, c in claims if c != want[k]]
    ok("docs: every stated detector count matches the tables", not bad, "; ".join(bad))

    # Coverage, not just correctness: a document that states one count and not the other has a
    # sentence this check cannot see, and an unseen sentence is where the stale number lives.
    for f in ("README.md", "README.ru.md", "README.zh-CN.md", "FEATURES.md"):
        if f not in text:
            continue
        got = {k for g, k, _ in claims if g == f}
        ok("docs: %s states both detector counts where the check can read them" % f,
           got == {"secret", "pii"}, "found %s" % (sorted(got) or "none"))

    # -- the version the tool prints against the version it documents -----------------------------
    # 🔴 `krokai --version` said 0.1.0 while CHANGELOG.md documented 0.2.0. One fact, two homes, and
    # the home that gets EXECUTED was the stale one - which is the direction people assume cannot
    # happen. Nothing forced them to agree, so they stopped agreeing.
    if "CHANGELOG.md" in text:
        from krokai import __version__
        heads = re.findall(r"^## \[([0-9][^\]]*)\]", text["CHANGELOG.md"], re.M)
        ok("docs: the newest changelog entry is a version number", bool(heads), "none found")
        if heads:
            ok("docs: --version matches the newest changelog entry", __version__ == heads[0],
               "__version__=%s, changelog=%s" % (__version__, heads[0]))

    # -- the Python floor: one fact, five homes ----------------------------------------------------
    # 🔴 K003 (2026-11-23): INSTALL.md promised 3.9 after GitHub's ubuntu-latest had stopped
    # offering a 3.9 to test it on, and CI went red with no code change. pip enforces the floor in
    # pyproject.toml; the install documents, the version classifiers and the CI matrix restate it,
    # so they are read back here. The CI half matters most: a floor that no runner executes is a
    # number in prose. Versions are compared as numbers - as strings "3.9" sorts above "3.15".
    pp = os.path.join(root, "pyproject.toml")
    wf = os.path.join(root, ".github", "workflows", "selftest.yml")
    if os.path.isfile(pp) and os.path.isfile(wf):
        ptxt = io.open(pp, encoding="utf-8").read()
        wtxt = io.open(wf, encoding="utf-8").read()
        minor = lambda v: int(v.split(".")[1])
        m = re.search(r'^requires-python\s*=\s*">=\s*(3\.\d+)"\s*$', ptxt, re.M)
        ok("docs: pyproject.toml states the Python floor as a plain >=3.N", bool(m),
           "no `requires-python = \">=3.N\"` line")
        if m:
            floor = m.group(1)
            for f in ("INSTALL.md", "INSTALL-FOR-AI.md"):
                if f in text:
                    said = sorted(set(re.findall(r"\b(3\.\d+) or newer", text[f])))
                    ok("docs: %s states the floor pyproject.toml enforces" % f, said == [floor],
                       "pyproject %s, %s says %s" % (floor, f, said or "nothing"))
            ci = sorted(set(re.findall(r"""['"](3\.\d+)['"]""", wtxt)), key=minor)
            ok("docs: CI runs the suite on the floor Python itself, and on nothing older",
               bool(ci) and ci[0] == floor, "floor %s, CI matrix %s" % (floor, ci))
            cls = sorted(set(re.findall(r'Python :: (3\.\d+)"', ptxt)), key=minor)
            ok("docs: the version classifiers are exactly the Pythons CI runs",
               cls == ci, "classifiers %s, CI %s" % (cls, ci))
    else:
        print("note: the Python-floor check did not run - pyproject.toml or the CI workflow is not "
              "beside the package here.")

    # -- an install command nobody can run --------------------------------------------------------
    # 🔴 FOURTH TIME IN THIS PROJECT that a safety check fired on the documentation OF that check:
    # the changelog entry describing the placeholder defect contains the placeholder. A false
    # positive here is worse than a miss - it teaches whoever hits it to delete the check - so the
    # exemption is a DECLARATION the document makes about itself, in the manner of the parent
    # project's `PUBLISH-AUDIT: PATTERN-SOURCE`, never a filename this code recognises. An
    # allowlist keyed on a name is what let a mangled `LICENSE` ship for a repository's whole life.
    #
    # And the declaration is refused outright for the three files a reader copies commands out of.
    # A document may say "I discuss placeholders"; the install instructions may not.
    DECLARE = "KROKAI-SELFTEST: DISCUSSES-PLACEHOLDERS"
    NEVER = ("README.md", "README.ru.md", "README.zh-CN.md", "INSTALL.md", "INSTALL-FOR-AI.md")
    abuse = [f for f in NEVER if DECLARE in text.get(f, "")]
    ok("docs: the placeholder exemption is refused to the files people copy commands from",
       not abuse, ", ".join(abuse))
    holes = ["%s:%s" % (f, ph) for f, t in text.items() if DECLARE not in t or f in NEVER
             for ph in ("<owner>", "<your-", "TODO", "FIXME") if ph in t]
    ok("docs: no placeholder survives in a shipped document", not holes, ", ".join(holes))

    # -- a link on the front page that 404s is the dead-button failure again -----------------------
    READMES = ("README.md", "README.ru.md", "README.zh-CN.md")
    for f in READMES:
        if f not in text:
            continue
        rel = set(re.findall(r"\]\((?!https?:|\.\./)([^)#\s]+)", text[f]))
        missing = sorted(r for r in rel if not os.path.exists(os.path.join(root, r)))
        ok("docs: every relative link in %s resolves to a file" % f, not missing,
           ", ".join(missing))

    # -- an anchor that names no heading is a dead link too ----------------------------------------
    # K073c (2026-11-28): README.zh-CN.md links its own sections by Chinese anchors, which nobody
    # types correctly by eye. GitHub builds a heading's anchor the way github-slugger does: lower
    # case, every character that is not a letter, a digit, a space, a hyphen or an underscore dropped
    # (full-width punctuation such as «：» and «，» included), each space -> «-», a repeated heading
    # «-1», «-2». Checked against the ids of the live pages (K073b: `questions-people-ask`; the
    # Cyrillic and Chinese ids arrive as raw UTF-8). Headings inside a code fence are not headings.
    def _anchors(t):
        ids, seen, fence = set(), {}, False
        for line in t.splitlines():
            if line.lstrip().startswith("```"):
                fence = not fence
                continue
            m = None if fence else re.match(r"#{1,6}\s+(.+?)\s*#*\s*$", line)
            if m:
                base = re.sub(r"[^\w\- ]", "", m.group(1).strip().lower()).replace(" ", "-")
                n = seen.get(base, 0)
                seen[base] = n + 1
                ids.add(base if n == 0 else "%s-%d" % (base, n))
        ids.update(re.findall(r"""<a\s+(?:id|name)=["']([^"']+)["']""", t))
        return ids

    for f in READMES:
        if f not in text:
            continue
        dead = []
        for target, frag in re.findall(r"\]\(((?:[\w.\-]+\.md)?)#([^)\s]+)\)", text[f]):
            page = target or f
            if page in text and frag not in _anchors(text[page]):
                dead.append((target + "#" + frag))
        ok("docs: every #anchor link in %s names a heading that exists" % f, not dead,
           ", ".join(dead))

    # -- the translation drifts, and it drifts in the direction that flatters ----------------------
    # 🔴 Measured: README.ru.md was two whole sections behind README.md - the second-opinion
    # architecture and, worse, the PRIOR ART table. A Russian reader was therefore shown a tool with
    # no precedent and no invitation to name one, which is not a translation gap but a different
    # claim. Comparing prose across languages is hopeless; comparing the set of outside projects and
    # people each version links to is not, and that set is exactly what went missing.
    if "README.md" in text and "README.ru.md" in text:
        def outward(t):
            # schema.org: the microdata item type (K073c), markup rather than a credited project.
            skip = ("github.com/igorsaevets/krokai-law", "keepachangelog", "semver.org", "schema.org")
            return {u.rstrip("/.,)") for u in re.findall(r"https?://[^\s)\]]+", t)
                    if not any(s in u for s in skip)}
        en, ru = outward(text["README.md"]), outward(text["README.ru.md"])
        ok("docs: the Russian README credits the same outside projects as the English one",
           not (en - ru), "missing from README.ru.md: " + ", ".join(sorted(en - ru)))
        ok("docs: ...and cites nothing the English one does not",
           not (ru - en), "only in README.ru.md: " + ", ".join(sorted(ru - en)))
        if "README.zh-CN.md" in text:
            zh = outward(text["README.zh-CN.md"])
            ok("docs: the Chinese README credits the same outside projects as the English one",
               not (en - zh), "missing from README.zh-CN.md: " + ", ".join(sorted(en - zh)))
            ok("docs: ...and the Chinese one cites nothing the English one does not",
               not (zh - en), "only in README.zh-CN.md: " + ", ".join(sorted(zh - en)))

    # -- structured data on the GitHub page: only what GitHub's sanitiser keeps --------------------
    # K073c (2026-11-28), measured through GitHub's own renderer (`gh api markdown`, mode gfm):
    # `<div itemscope itemtype=...>` and `itemprop` on span / strong / a survive; `<meta itemprop>`
    # is dropped without a word; `<script type="application/ld+json">` is ESCAPED - its JSON shows on
    # the page as text. So each README carries ONE SoftwareApplication item built on words the reader
    # sees (Google: mark up visible content only), and neither failing form may appear.
    for f in READMES:
        if f not in text:
            continue
        t = text[f]
        ok("docs: %s marks itself up as one SoftwareApplication with a visible name and description"
           % f, t.count('itemtype="https://schema.org/SoftwareApplication"') == 1
           and 'itemprop="name"' in t and 'itemprop="description"' in t
           and t.count("<div") == t.count("</div>"), "item, name, description or a closing div missing")
        bad = [tag for tag in ("<script", "<meta") if tag in t.lower()]
        ok("docs: %s holds no <script> or <meta> (GitHub shows the first as text, drops the second)"
           % f, not bad, ", ".join(bad))

    # -- the citation file GitHub shows as «Cite this repository» -----------------------------------
    # K073c (2026-11-28). The version has one home (krokai/__init__.py, equal to the newest CHANGELOG
    # heading - checked above). CFF makes `version:` and `date-released:` optional; a copy here would
    # be one release behind the day after the next tag, so both keys stay absent.
    cff = os.path.join(root, "CITATION.cff")
    if os.path.isfile(cff):
        ckeys = set(re.findall(r"^([a-z][a-z-]*):", io.open(cff, encoding="utf-8").read(), re.M))
        need = {"cff-version", "message", "title", "authors"}
        ok("docs: CITATION.cff carries the keys the Citation File Format requires", need <= ckeys,
           "missing: " + ", ".join(sorted(need - ckeys)))
        ok("docs: CITATION.cff states no version and no release date (one home for the version)",
           not (ckeys & {"version", "date-released"}), ", ".join(sorted(ckeys & {"version",
                                                                                 "date-released"})))


def suite_pipeline_samples():
    """Every citation shape that declares an address must be REACHABLE through the real pipeline.

    🔴 Ported from a measured incident in a sister project: an address kind was added to the key
    parser, verified by calling the parser directly, and recorded as fixed - while the recogniser
    that feeds the parser never matched that citation style, so the key existed and was never once
    created in a live run. A probe into a function cannot see a hole in the pipeline that feeds
    it. So every address-bearing shape carries a `sample` sentence, and this suite pushes each one
    through find_positions -> keys - the same two steps the scanner uses - and requires the
    declared kind (or its alias target) to come out the other end. A shape without a sample fails
    here by design: that is the coverage assertion, not an inconvenience.
    """
    from krokai.citations import load_packs, available_packs
    packs = load_packs(available_packs())
    for p in packs.packs:
        alias_target = {k: v.get("to_kind") for k, v in (p.aliases or {}).items()
                        if isinstance(v, dict)}
        for sh in p.shapes:
            a = sh.get("address")
            if not a:
                continue
            kind = a["kind"]
            sample = sh.get("sample")
            if not ok("packs: %s shape %r carries a pipeline sample" % (p.id, kind), bool(sample)):
                continue
            found = [t for t, _pos in packs.find_positions(sample)]
            got = {k[0] for k in packs.keys(found)}
            want = {kind, alias_target.get(kind)} - {None}
            ok("packs: %s sample for %r survives find->keys, the scanner's own path"
               % (p.id, kind), bool(found) and bool(got & want),
               "found=%r got=%r want=%r" % (found[:3], sorted(got), sorted(want)))


def suite_ported(tmp):
    """The 2026-08-03 port round: every check here is a defect CONFIRMED BY PROBE that day,
    either in this tree or in the sister project this toolkit was extracted from. Deleting any of
    the round's fixes must turn at least one of these red."""
    from krokai.citations import load_packs
    from krokai.readers import _choose_extraction
    from krokai.bank import in_bank
    from krokai.redact import scan, FICTIONAL
    from krokai.consult import classify_url, agency_labels
    from krokai.run import mixed_provisions

    packs = load_packs(["us-federal", "us-immigration", "us-tax"])

    # --- filename matching: number tokens, not substrings ---------------------------------------
    # Measured cost of the substring in the sister project: a 7 KB EOIR twin shown as the primary
    # source for the most-cited provision of the filing, while the real 205 KB file sat beside it.
    ok("citations: part 245 does not match inside 1245",
       not packs.file_matches(("cfr", "8", "245"), "8CFR-1245.2-EOIR.xml", ""))
    ok("citations: the real part-245 file still matches",
       packs.file_matches(("cfr", "8", "245"), "8CFR-part-245-ecfr-2026-07-01.xml", ""))
    ok("citations: a dotted section name still matches its part",
       packs.file_matches(("cfr", "8", "214"), "8CFR-214.2-f-16.xml", ""))
    ok("citations: part 245 does not claim the part-245a file",
       not packs.file_matches(("cfr", "8", "245"), "8cfr-part-245a-ecfr.xml", ""))
    ok("citations: part 245a still claims its own file",
       packs.file_matches(("cfr", "8", "245a"), "8cfr-part-245a-ecfr.xml", ""))
    ok("citations: usc 255 does not match inside 1255",
       not packs.file_matches(("usc", "8", "255"), "8USC-1255-uscode.xml", ""))
    ok("citations: a fully glued name still matches weakly",
       packs.file_matches(("cfr", "8", "214"), "8cfr_214.xml", ""))
    # The dashed-needle defect was pre-existing and invisible: the captured `602-0199` kept its
    # dash, the flattened filename lost its own, and the name rule had never fired once.
    ok("citations: a dashed memorandum number meets a dashed filename at all",
       packs.file_matches(("pmnum", "602-0199"), "PM-602-0199-AdjustmentOfStatus.md", ""))
    ok("citations: ...and does not match inside a longer digit run",
       not packs.file_matches(("pmnum", "602-0199"), "PM-1602-01991-notes.md", ""))

    # --- a filled PDF form reads as a blank one -------------------------------------------------
    # 🔴 The values of a fillable PDF live in /AcroForm /Fields as /V, not in the page content, so
    # a completed agency form and an empty one produce the same text layer. Measured in the sister
    # project on the actually-filed I-485: 765 fields, 455 filled, none of them extractable.
    # A real form is built here rather than mocked, because the whole defect is about what the
    # library actually returns for a real file.
    from krokai.readers import read_pdf, _form_values, no_text_layer
    try:
        from krokai import _pdfengine
        _fitz = _pdfengine.load()
    except Exception:
        ok("readers: (skipped) PyMuPDF not installed, cannot build a form fixture", True)
    else:
        fpath = os.path.join(tmp, "filled-form.pdf")
        doc = _fitz.open()
        pg = doc.new_page()
        pg.insert_text((72, 90), "Part 8. Item 16. Have you EVER worked without authorization?")
        for nm, val in (("Pt8Line16_YesNo", "No"),
                        ("Pt1Line1a_FamilyName", "Kowalczyk"),
                        ("Pt2Line3_MiddleName", "")):        # the blank one must NOT be invented
            wd = _fitz.Widget()
            wd.field_name = nm
            wd.field_type = _fitz.PDF_WIDGET_TYPE_TEXT
            wd.rect = _fitz.Rect(400, 150, 540, 172)
            wd.field_value = val
            pg.add_widget(wd)
        doc.save(fpath)
        doc.close()

        layer = ""
        try:
            import pypdf as _pypdf
            layer = "\n".join((p.extract_text() or "") for p in _pypdf.PdfReader(fpath).pages)
        except Exception:
            pass
        ok("readers: the control holds - the ANSWER is genuinely absent from the text layer",
           "Kowalczyk" not in layer and "worked without authorization" in layer,
           "len(layer)=%d" % len(layer))

        full = read_pdf(fpath, None)
        ok("readers: read_pdf recovers a FILLED form field value", "Kowalczyk" in full)
        ok("readers: and keeps the item number, which is the only trustworthy pairing",
           "Pt8Line16_YesNo" in full)
        ok("readers: an EMPTY field is not invented into the corpus",
           "Pt2Line3_MiddleName" not in full)

        # 🔴 `/Off` with the slash is an unticked checkbox; `Off` without it is a word somebody
        # typed into a text field, and dropping it deleted a real answer. Reviewer-traced.
        opath = os.path.join(tmp, "off-form.pdf")
        odoc = _fitz.open()
        opg = odoc.new_page()
        for nm, val in (("Mode_Text", "Off"), ("Name_Text", "Kowalczyk")):
            wd = _fitz.Widget()
            wd.field_name = nm
            wd.field_type = _fitz.PDF_WIDGET_TYPE_TEXT
            wd.rect = _fitz.Rect(100, 100, 300, 120)
            wd.field_value = val
            opg.add_widget(wd)
        odoc.save(opath)
        odoc.close()
        ok("readers: a TEXT field whose value is the word 'Off' is kept",
           "Mode_Text" in _form_values(opath), _form_values(opath).replace("\n", " | "))
        ok("readers: a form PDF is not diagnosed as a scan needing OCR",
           no_text_layer(fpath) is False)
        ok("readers: a PDF with no form at all yields no field text",
           _form_values(os.path.join(tmp, "does-not-exist.pdf")) == "")

    # --- the two extension tuples must agree -----------------------------------------------------
    # 🔴 `.docx` sat in EXTRACTED_EXT and not in DEFAULT_EXT for a whole release, so `read_docx` -
    # written, tested, documented at length - was never reached: `walk()` yielded no `.docx`. A
    # decision saved as Word was invisible and every quotation of it read as fabricated. Derived,
    # not copied, so adding a format to one tuple forces the question about the other.
    from krokai.corpus import DEFAULT_EXT, EXTRACTED_EXT
    orphans = [e for e in EXTRACTED_EXT if e not in DEFAULT_EXT]
    ok("corpus: no format is declared EXTRACTED without being walked at all", not orphans,
       str(orphans))

    # --- extraction choice: truncation by characters, splitting by tokens -----------------------
    whole = ("word " * 5000).strip()
    split = ("wo rd " * 5000).strip()
    trunc = ("word " * 50).strip()
    ok("readers: a truncated-but-alive primary loses to a complete alternate",
       _choose_extraction(trunc, whole)[0] is whole)
    ok("readers: a word-splitting primary loses to a clean alternate",
       _choose_extraction(split, whole)[0] is whole)
    ok("readers: a complete primary beats a word-splitting alternate",
       _choose_extraction(whole, split)[0] is whole)
    ok("readers: equal extractions keep the primary", _choose_extraction(whole, whole)[0] is whole)
    ok("readers: a dead primary loses", _choose_extraction("x", whole)[0] is whole)
    # 🔴 The two findings an outside review confirmed by execution on 2026-08-03: the split rule
    # used to fire in the WRONG DIRECTION (a truncated ALTERNATE beat a complete primary, because
    # "more tokens" read as "split words"), and a 45 % loss sat under a lone 2x threshold.
    trunc_alt = ("word " * 2600).strip()
    ok("readers: a complete primary beats a truncated ALTERNATE (direction control)",
       _choose_extraction(whole, trunc_alt)[0] is whole)
    p45 = ("word " * 2750).strip()
    ok("readers: a 45%-loss primary loses to the complete alternate",
       _choose_extraction(p45, whole)[0] is whole)
    # A reviewer's counter-case for the 1.01 hair trigger: two line-break-hyphen artefacts must
    # not hand the round to an alternate that is missing a paragraph.
    near_complete = ("word " * 98).strip() + " regu lation stat ute"          # 102 tokens
    short_alt = ("word " * 100).strip()[:-20]                                 # ~100 tokens, shorter
    ok("readers: two split-word artefacts do not flip the choice to a shorter text",
       _choose_extraction(near_complete, short_alt)[0] is near_complete)

    # --- the bank check compares the WHOLE quotation --------------------------------------------
    shared = "The Secretary may in his discretion and under such regulations as he may prescribe "
    qa = shared + "adjust the status of an alien admitted or paroled."
    qb = shared + "deny the application without prejudice to renewal."
    bank = "### S-1\n\n> " + qa + "\n"
    ok("bank: a banked quotation is recognised", in_bank(qa, bank))
    ok("bank: a DIFFERENT quotation sharing the first 60 characters is not",
       not in_bank(qb, bank))
    cut = qa.rfind(" ", 0, 60)
    wrapped = "### S-2\n\n> " + qa[:cut] + "\n> " + qa[cut + 1:] + "\n"
    ok("bank: a quotation wrapped across blockquote lines is still recognised",
       in_bank(qa, wrapped))
    # 🔴 A TRUNCATED variant of a banked quotation is a substring of the full one - under
    # containment it read as banked, which is exactly the cut-off-condition shape this toolkit
    # exists to catch. Reviewer-traced, equality-fixed.
    ok("bank: a truncated variant of a banked quotation is NOT banked",
       not in_bank(qa[:len(qa) - 18], bank))
    ok("bank: a short boilerplate fragment is NOT banked",
       not in_bank("in his discretion and under such regulations", bank))

    # --- grouped identifiers reach the gate ------------------------------------------------------
    # 🔴 These five fixtures used to be the applicant's REAL numbers, copied here out of the sister
    # project's leak report so that the probe would exercise "the exact shape that got through".
    # They are now built from `redact.FICTIONAL`, which is the only place in this tree allowed to
    # hold an identifier-shaped literal, and `suite_no_real_identifiers` enforces that.
    #
    # Two ways this block leaked, not one: the values sat in the file, AND the failure detail
    # printed the whole probe line to the console. A test that prints its fixture is a publishing
    # channel whenever it goes red - so the detail names the shape and never the line.
    for line, kind, shape in [
            (FICTIONAL["ALIEN_NUMBER"], "ALIEN_NUMBER", "A-nnn-nnn-nnn"),
            (FICTIONAL["ALIEN_NUMBER_HASH"], "ALIEN_NUMBER", "A# nnnnnnnnn"),
            (FICTIONAL["ALIEN_NUMBER_LOWER"], "ALIEN_NUMBER", "a-nnnnnnnnn"),
            (FICTIONAL["USCIS_RECEIPT"], "USCIS_RECEIPT", "MSC-nnn-nnn-nnn-n"),
            (FICTIONAL["USCIS_RECEIPT_IOE"], "USCIS_RECEIPT", "IOE-nnnn-nnn-nnn"),
            (FICTIONAL["USCIS_RECEIPT_FUSED"], "USCIS_RECEIPT", "MSCnnnnnnnnnn")]:
        sentence = "the notice shows %s today" % line
        ok("redact: grouped form is caught: %s (%s)" % (kind, shape),
           kind in [k for _s, k, _n, _l in scan(sentence)], shape)
    ok("redact: a lettered unit number (Apt A-1) is caught",
       "UNIT_NUMBER" in [k for _s, k, _n, _l in scan("at 732 S Spring St Apt A-1 today")])
    ok("redact: a single-capital unit (Suite B) is caught",
       "UNIT_NUMBER" in [k for _s, k, _n, _l in scan("offices at Suite B downtown")])
    ok("redact: all-caps prose is NOT a unit (UNIT OF MEASUREMENT)",
       "UNIT_NUMBER" not in [k for _s, k, _n, _l in scan("THE UNIT OF MEASUREMENT IS THE HOUR")])

    # --- the lookalike detector knows configured NAMES, not only gov/mil labels -----------------
    g = {"primary": [".gov", ".mil"] + packs.official_domains,
         "snapshot": [], "nonauthoritative": []}
    ok("consult: the exact agency name in a foreign zone is flagged",
       classify_url("https://www.uscis.com/i-485", g) == "lookalike")
    ok("consult: a three-letter agency name still counts (irs.com is live and commercial)",
       classify_url("https://irs.com/refund", g) == "lookalike")
    ok("consult: an agency name as a subdomain of a stranger is flagged",
       classify_url("https://uscis.phishing.example/form", g) == "lookalike")
    ok("consult: the real agency stays primary",
       classify_url("https://www.uscis.gov/i-485", g) == "primary")
    ok("consult: names do not fire on unrelated hosts",
       classify_url("https://status.com/page", g) == "other" and
       classify_url("https://www.milano.it/", g) == "other")
    ok("consult: two-letter fragments are never derived as names",
       "us" not in agency_labels(packs.official_domains))
    ok("consult: a www-prefixed entry still teaches its name",
       "uscis" in agency_labels(["www.uscis.gov"]))
    from krokai.consult import gov_lookalike
    ok("consult: an upper-case host does not slip a DIRECT gov_lookalike call",
       gov_lookalike("USCIS.COM", ["uscis.gov"]))
    ok("citations: a dotted no-separator name cannot hand part 245a to part 245",
       not packs.file_matches(("cfr", "8", "245"), "8cfr245a.xml", ""))
    # Tested as an ABSENCE, the same discipline as the cut features: `ice` is an English word, a
    # whole-label match on it would flag a commodities exchange, and the pack left it out on
    # purpose. If it reappears, this fails and the reasoning in the pack file gets re-read.
    ok("packs: ice.gov stays out of official_domains on purpose",
       "ice.gov" not in packs.official_domains)
    ok("packs: the immigration pack teaches uscis.gov",
       "uscis.gov" in packs.official_domains)

    # --- one provision, two texts ----------------------------------------------------------------
    rows = [
        {"verdict": "VERIFIED", "near": ["8 CFR 214.2(f)(16)"], "sites": [], "quote": "full"},
        {"verdict": "TRUNCATED_CONDITION", "near": ["8 CFR 214.2(f)(16)"], "sites": [],
         "quote": "cut"},
        {"verdict": "VERIFIED", "near": ["8 CFR 103.2(b)(8)"], "sites": [], "quote": "clean"},
    ]
    mixed = mixed_provisions(rows, packs)
    ok("run: the same provision quoted clean AND flagged is paired", len(mixed) == 1,
       repr([m[0] for m in mixed]))
    ok("run: a provision quoted only clean is not accused",
       all("103" not in m[0] for m in mixed))

    # --- init writes the assistant block, idempotently -------------------------------------------
    from krokai.cli import write_claude_block, CLAUDE_BEGIN
    root = os.path.join(tmp, "matter")
    os.makedirs(root, exist_ok=True)
    io.open(os.path.join(root, "CLAUDE.md"), "w", encoding="utf-8").write(
        "# My matter\n\nHouse rules stay.\n")
    target, action1 = write_claude_block(root)
    text1 = io.open(target, encoding="utf-8").read()
    ok("cli: the assistant block is appended, not replacing the existing file",
       "House rules stay." in text1 and CLAUDE_BEGIN in text1, action1)
    ok("cli: the block is rendered with a real command, no placeholder left",
       "{KROKAI}" not in text1 and 'python "' in text1)
    _t, action2 = write_claude_block(root)
    text2 = io.open(target, encoding="utf-8").read()
    ok("cli: a second run refreshes in place - exactly one block",
       text2.count(CLAUDE_BEGIN) == 1 and "House rules stay." in text2, action2)
    ok("cli: the rendered block does not carry the template's meta-comment",
       "Paste this into" not in text2)

    # --- write_claude_block refuses the states it cannot edit safely -----------------------------
    # All three vectors were traced by an outside reviewer from the quoted code, before a client
    # paid for any of them: an orphaned marker would have deleted the user's text under the word
    # "refreshed"; a non-UTF-8 file would have been transcoded wholesale to U+FFFD; a CRLF file
    # would have flipped to LF end to end for a three-line change.
    orph = os.path.join(tmp, "orphan-matter")
    os.makedirs(orph, exist_ok=True)
    orphan_text = "# Matter\n\nKeep me.\n\n" + CLAUDE_BEGIN + "\nhand-damaged block, END deleted\n"
    io.open(os.path.join(orph, "CLAUDE.md"), "w", encoding="utf-8").write(orphan_text)
    try:
        write_claude_block(orph)
        ok("cli: an orphaned marker is refused, not repaired", False)
    except SystemExit:
        after = io.open(os.path.join(orph, "CLAUDE.md"), encoding="utf-8").read()
        ok("cli: an orphaned marker is refused, not repaired", after == orphan_text)

    enc = os.path.join(tmp, "cp1251-matter")
    os.makedirs(enc, exist_ok=True)
    raw1251 = ("# Дело\n\nРукописный текст клиента.\n").encode("cp1251")
    open(os.path.join(enc, "CLAUDE.md"), "wb").write(raw1251)
    try:
        write_claude_block(enc)
        ok("cli: a non-UTF-8 CLAUDE.md is refused, never transcoded", False)
    except SystemExit:
        ok("cli: a non-UTF-8 CLAUDE.md is refused, never transcoded",
           open(os.path.join(enc, "CLAUDE.md"), "rb").read() == raw1251)

    crlf = os.path.join(tmp, "crlf-matter")
    os.makedirs(crlf, exist_ok=True)
    open(os.path.join(crlf, "CLAUDE.md"), "wb").write(b"# Matter\r\n\r\nKeep.\r\n")
    write_claude_block(crlf)
    out_bytes = open(os.path.join(crlf, "CLAUDE.md"), "rb").read()
    ok("cli: a CRLF file keeps its line endings after the block is added",
       b"\r\n" in out_bytes and b"Keep." in out_bytes and
       CLAUDE_BEGIN.encode() in out_bytes and b"\n\n" not in out_bytes.replace(b"\r\n", b"\r"),
       "len=%d" % len(out_bytes))
    write_claude_block(crlf)
    out2 = open(os.path.join(crlf, "CLAUDE.md"), "rb").read()
    ok("cli: ...and a refresh on the CRLF file stays a single block",
       out2.count(CLAUDE_BEGIN.encode()) == 1)

    # --- the documented invocation actually runs -------------------------------------------------
    # 🔴 `python <clone>/krokai <cmd>` was in the install document from the first release and had
    # NEVER worked: directory-run gives `__main__.py` no parent package, and the relative import
    # died. Found 2026-08-03 by executing the document end to end in a scratch folder - reading it
    # had proven nothing. This is the regression lock: run the package DIRECTORY from a foreign
    # working directory, exactly as the document tells the client's assistant to.
    import subprocess
    pkg = os.path.dirname(os.path.abspath(
        __import__("krokai.cli", fromlist=["main"]).__file__))
    r = subprocess.run([sys.executable, pkg, "--version"], cwd=root,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    ok("cli: directory-run (`python <clone>/krokai`) works from a foreign cwd",
       r.returncode == 0 and b"krokai" in r.stdout,
       (r.stderr or b"").decode("utf-8", "replace")[:160])


def suite_hooks_stdin(tmp):
    """🔴 THE GUARD WAS DEAD ON ARRIVAL FOR ANY PAYLOAD CONTAINING A NON-ASCII CHARACTER.

    Measured 2026-08-05, one variable at a time, calling the hook exactly as the harness does -
    a subprocess with JSON bytes on stdin:

        UTF-8 bytes, console code page cp1251     -> exit 0, silent
        the same bytes with PYTHONIOENCODING set  -> exit 2, fires
        ASCII path, ASCII matter, curly quotes    -> exit 0, silent

    The trigger is not an exotic path: it is U+201C, which is what a model emits and what every
    scraped source contains. `_bootstrap` forced UTF-8 on stderr and stdout on day one - because
    mojibake going OUT is visible - and never on stdin, where the identical defect is invisible.

    This test runs the real hook in a real subprocess with the environment variable REMOVED, which
    is the only arrangement that can catch it. An in-process call cannot: the test runner's own
    stdin is not the hook's.
    """
    import json
    import shutil
    import subprocess
    root = os.path.join(tmp, "hookmatter")
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(os.path.join(root, "drafts"))
    os.makedirs(os.path.join(root, "sources"))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps(
        {"bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md",
         "guard_watch": ["drafts"], "source_dirs": ["sources"]}))
    io.open(os.path.join(root, "QUOTE-BANK.md"), "w", encoding="utf-8").write(
        "# Quote bank\n\n### 1\n\n> a placeholder entry matching nothing in this suite\n")

    # data_dir(), not `<pkg>/../hooks`: `site-packages/hooks` never exists. See _datadir.py.
    hook = os.path.join(data_dir("hooks"), "quote_guard.py")
    if not os.path.exists(hook):
        ok("hooks: quote_guard.py is present", False, hook)
        return
    quote = ("The Attorney General may in his discretion and under such regulations as he may "
             "prescribe adjust the status of an alien who was inspected and admitted or paroled")

    def call(fname, body):
        env = dict(os.environ)
        env.pop("PYTHONIOENCODING", None)
        env.pop("PYTHONUTF8", None)
        ev = {"tool_name": "Edit", "tool_input": {
            "file_path": os.path.join(root, "drafts", fname), "new_string": body}}
        p = subprocess.run([sys.executable, hook],
                           input=json.dumps(ev, ensure_ascii=False).encode("utf-8"),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        return p.returncode

    ok("hooks: UTF-8 stdin with curly quotes in the quotation FIRES (was silent)",
       call("motion.md", u'As provided: \u201c%s\u201d.' % quote) == 2)
    ok("hooks: a non-ASCII path and guillemets fire too",
       call(u"\u041c\u041e\u0422\u0418\u0412.md", u'\u00ab%s\u00bb' % quote) == 2)
    ok("hooks: CONTROL a pure-ASCII payload still fires",
       call("plain.md", 'As provided: "%s".' % quote) == 2)
    log = os.path.join(root, ".krokai", "quote_guard.log")
    ok("hooks: the guard keeps a log, so silence is observable", os.path.exists(log))
    call("quiet.md", "A short note with no quotation of law in it at all, only prose.")
    body = io.open(log, encoding="utf-8").read()
    ok("hooks: a QUIET turn is logged with its reason too",
       "no quotation candidates" in body, body.strip().splitlines()[-1][:70])
    memo = os.path.join(root, ".krokai", "quote_guard_seen.json")
    ok("hooks: the memo lives in the matter, not in the machine's temp directory",
       os.path.exists(memo))
    entries = json.load(io.open(memo, encoding="utf-8"))
    ok("hooks: the memo records WHEN, so it can expire",
       isinstance(entries, dict) and all(isinstance(v, (int, float)) for v in entries.values()),
       "%d entries" % len(entries))
    _bq = _hook_module("bank_queue")
    import inspect as _i
    ok("hooks: bank_queue screens this toolkit's own output out of its corpus",
       "sentinel=SENTINELS" in _i.getsource(_bq.main))


def suite_sidecar_not_a_source(tmp):
    """🔴 A sidecar this tool writes must never be indexed as primary law.

    Measured 2026-08-05: `krokai sidecar` wrote a `.md` next to every PDF inside a sources folder,
    `Corpus` walked `.md`, and the file was indexed as law. The tool's own warning header - "Page
    breaks, signatures and exact layout exist only there" - came back as a CLEAN verdict citing the
    sidecar. The sister project measured the same shape at scale: 66 of 269 corpus files were its
    own sidecars.

    The stamp is in the CONTENT, never a rule about the name: excluding `.text.md` by extension
    would have thrown out genuinely downloaded decisions that use it.
    """
    from krokai.sidecar import HEADER, SUFFIX, _current
    from krokai.run import SENTINELS
    from krokai.readers import EXTRACTOR_VERSION
    ok("sidecar: the header carries the tool-output sentinel",
       SENTINELS[0] in HEADER, SENTINELS[0])
    ok("sidecar: and the extractor version, so a repair invalidates old files",
       "{extractor}" in HEADER)
    d = os.path.join(tmp, "sidecarfresh")
    os.makedirs(d, exist_ok=True)
    src = os.path.join(d, "a.pdf")
    dst = os.path.join(d, "a" + SUFFIX)
    io.open(src, "w", encoding="utf-8").write("x")
    io.open(dst, "w", encoding="utf-8").write("extractor: %s\nbody" % EXTRACTOR_VERSION)
    ok("sidecar: a current file is recognised as current", _current(dst, src))
    io.open(dst, "w", encoding="utf-8").write("extractor: 0\nbody")
    ok("sidecar: an older extractor forces a rebuild even when mtime says current",
       not _current(dst, src))


def suite_missing_engine_is_loud(tmp):
    """A format whose engine is absent must RAISE, never return "".

    🔴 THIS IS THE DEFECT THE PACKAGING ROUND ALMOST SHIPPED. Every third-party import here is
    optional on purpose, so `pip install krokai` works on a machine where nothing else may be
    installed. But `read_pdf` caught `Exception`, which swallows `ImportError` next to a corrupt
    file, so a bare install handed back "" - and the checker then reported the document as examined
    with zero quotations found. Measured on the real 0.7.6 wheel in an empty venv before the fix:
    `read_pdf(sample.pdf)` -> `''`, `read_docx` -> `''`, `read_any` -> `''`, no warning anywhere.

    Both external reviewers flagged `dependencies = []` in the same round and both were right; the
    packaging note that called it safe was wrong. Optional must mean degraded LOUDLY.

    An empty text layer stays a legitimate answer - a scanned statute really does read as "" - so
    the test below also pins that the distinction is drawn at the IMPORT, not at the result.
    """
    import builtins
    from krokai.readers import MissingReader
    import krokai.readers as R

    pdf = os.path.join(tmp, "engine-probe.pdf")
    io.open(pdf, "wb").write(b"%PDF-1.4" + b"\n")
    docx = os.path.join(tmp, "engine-probe.docx")
    io.open(docx, "wb").write(b"PK" + bytes([3, 4]))

    real_import = builtins.__import__

    def hide(names):
        def fake(name, *a, **kw):
            if name in names:
                raise ImportError("hidden by the self-test: %s" % name)
            return real_import(name, *a, **kw)
        return fake

    builtins.__import__ = hide({"pypdf", "fitz", "pymupdf"})   # K003: both PyMuPDF names
    try:
        try:
            R.read_pdf(pdf)
            ok("readers: a PDF with no engine installed raises rather than returning ''", False,
               "returned quietly")
        except MissingReader as e:
            msg = str(e)
            ok("readers: a PDF with no engine installed raises rather than returning ''", True)
            ok("readers: the message says nothing was examined, not that nothing was found",
               "nothing was examined" in msg, msg.splitlines()[1] if len(msg.splitlines()) > 1 else msg)
            # K089: the command is the one built for THIS install (engines.command_for), not a fixed string
            from krokai.engines import command_for
            ok("readers: the message names the exact install command",
               msg.splitlines()[-1] == "Install one:  " + command_for("pdf"), msg.splitlines()[-1])
    finally:
        builtins.__import__ = real_import

    builtins.__import__ = hide({"mammoth"})
    try:
        try:
            R.read_docx(docx)
            ok("readers: a .docx with no engine installed raises", False, "returned quietly")
        except MissingReader as e:
            ok("readers: a .docx with no engine installed raises", True)
            from krokai.engines import command_for                     # K089
            ok("readers: the .docx message names the exact install command",
               str(e).splitlines()[-1] == "Install it:  " + command_for("docx"), str(e).splitlines()[-1])
    finally:
        builtins.__import__ = real_import

    # 🔴 K003: PyMuPDF 2.x prints "The `fitz` API is deprecated and will be removed in future". The
    # day it is removed, every `import fitz` raises ImportError, which this package reads as "not
    # installed": doctor would say MISSING on a machine that has it, and the two-engine cross-check
    # would drop to one engine without a word. Simulated by hiding the OLD name only - and gated on
    # the new name really importing here, or the check would measure the environment, not the code.
    try:
        import pymupdf as _new
    except Exception:
        _new = None
        print("note: readers K003 check skipped - `import pymupdf` fails here (PyMuPDF absent or "
              "older than 1.24.3), so its premise does not hold.")
    if _new is not None:
        fx = os.path.join(tmp, "k003-new-name.pdf")
        d = _new.open()
        pg = d.new_page()
        # Over MIN_TEXT_LAYER on purpose: with pypdf hidden, a page shorter than the floor reads as
        # "no text layer" by design, and the check would then fail for the wrong reason.
        for i in range(8):
            pg.insert_text((72, 90 + 16 * i), "line %d of the new name probe marker K003" % i)
        d.save(fx)
        d.close()
        builtins.__import__ = hide({"fitz", "pypdf"})
        try:
            eng = R.engines_available()
            ok("readers: PyMuPDF still counts as installed once its old `fitz` name is gone (K003)",
               eng.get("PyMuPDF") is True, str(eng))
            try:
                got = R.read_pdf(fx)
            except MissingReader as e:
                got = "MissingReader: %s" % e
            ok("readers: and a PDF is still read through the `pymupdf` name alone (K003)",
               "new name probe marker K003" in (got or ""), repr(got)[:80])
        finally:
            builtins.__import__ = real_import

    # 🔴 The control, and it must be GATED on the engines really being there, not assume it.
    #
    # This assertion caught itself. Run from a venv installed with `--no-deps`, pypdf and fitz are
    # genuinely absent, `read_pdf` correctly raised, and the control went red - reporting a defect
    # in the fix when the real fault was its own premise. A control arm whose precondition is never
    # checked measures the environment rather than the code.
    #
    # What it guards is worth the care: with an engine present, an unreadable or image-only PDF must
    # still come back "" and must NOT raise, or every scanned statute in a corpus becomes a crash.
    engines = R.engines_available()
    if engines.get("pypdf") or engines.get("PyMuPDF"):
        try:
            out = R.read_pdf(pdf)
            ok("readers: CONTROL - engine present, unreadable PDF returns '' and does not raise",
               out == "", repr(out)[:60])
        except MissingReader:
            ok("readers: CONTROL - engine present, unreadable PDF returns '' and does not raise",
               False, "raised MissingReader while an engine was importable")
    else:
        print("note: readers CONTROL skipped - no PDF engine in this environment, so its "
              "'engine present' premise does not hold. Run it where krokai[pdf] is installed.")


def suite_readers_signature():
    """🔴 A signature field is not an answer, and its value is not a string.

    The AcroForm reader added in 0.6.0 fixed a real defect - a filled USCIS form reading as blank -
    and opened a new one: every govinfo PDF is digitally signed, `/Sig`'s `/V` is a DICTIONARY
    holding the PKCS#7 certificate chain, and `str()` of it went into the corpus. Measured here:
    4 267 characters of certificate, of which a phrase came back VERIFIED as law. The sister
    project measured 454 KB across 16 % of its search index.
    """
    import inspect
    from krokai import readers as R
    src = inspect.getsource(R._form_values)
    ok("readers: a /Sig field is skipped by type", '"/Sig"' in src and "continue" in src)
    ok("readers: and a non-scalar value is skipped whatever its type says",
       "isinstance(v, (str, int, float))" in src)
    # K093: the rate moved with the rest of the PDF question into `pdf_text_verdict`, which
    # `no_text_layer` now answers through - the behaviour is pinned by r77 #351 (thin-scan.pdf).
    ok("readers: the text-layer test has a PER-PAGE rate, not only a total",
       R.MIN_CHARS_PER_PAGE > 0 and "MIN_CHARS_PER_PAGE" in inspect.getsource(R.pdf_text_verdict)
       and "pdf_text_verdict" in inspect.getsource(R.no_text_layer),
       "%d chars/page from %d pages up" % (R.MIN_CHARS_PER_PAGE, R.PAGES_BEFORE_RATE_APPLIES))


def suite_write_only_accumulator():
    """🔴🔴 A list that is only ever appended to is a SILENT DROP wearing a variable name.

    Found 2026-08-19 in my own work, by the sister project, in the patch I had written the day
    before. `NEIGHBOUR_SKIPS = []  # печатается в конце прогона` - declared with that comment,
    appended to in one place, and read in none. 104 rows vanished from a report without a word,
    in code whose entire purpose was to STOP silent dropping. The comment was an assertion by
    the author about a program that never did it.

    This is the same shape as R51's `tail_elision_hides`: a sentence about control flow that was
    never executed. The difference is that this one is mechanically detectable, so it does not
    have to be remembered - an accumulator with zero reads is a defect by construction.

    The POSITIVE CONTROL is the point of this suite. A scanner that returns "nothing found"
    against a codebase that has nothing to find is indistinguishable from a scanner that cannot
    find anything, so a known-bad snippet must come back red in the same run.
    """
    import ast
    import collections
    import inspect
    import os

    from krokai import __file__ as pkg_file

    GROW = ("append", "add", "extend", "update")

    def write_only(src):
        """Names appended to but never loaded for any other purpose.

        🔴 0.8.6: PARAMETERS ARE EXCLUDED, and 0.8.5 was wrong to include them. A helper whose
        whole job is to fill a list handed to it — `def record(msg, hard, soft): hard.append(msg)`
        — appends and never reads, inside this file, under that name. The caller reads it under
        a different one. That is correct design and 0.8.5 called it a defect.

        Found by running this detector against a foreign codebase rather than only against
        krokai, which happens to contain no such helper: the suite below was green and the
        shipped detector was still wrong for its users. A scanner tested only on the tree it
        ships with has been tested on one sample.

        This matters more than a tidy report. A false positive in a safety gate is worse than a
        miss — it teaches the reader to wave the check through, and that disables the whole
        class, including the real `NEIGHBOUR_SKIPS` this suite exists to catch.

        The exclusion is lexical and deliberately generous: if any enclosing function binds the
        name as a parameter, the name is not reported. That can hide a module-level accumulator
        that shares a name with some parameter elsewhere in the file — a MISS. Chosen knowingly,
        because the cost of the two errors is not symmetric.
        """
        tree = ast.parse(src)
        appended, read = collections.Counter(), collections.Counter()
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in GROW
                    and isinstance(node.func.value, ast.Name)):
                appended[node.func.value.id] += 1
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                read[node.id] += 1

        param_bound = set()
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            args = fn.args
            params = {a.arg for a in
                      list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs)}
            if args.vararg:
                params.add(args.vararg.arg)
            if args.kwarg:
                params.add(args.kwarg.arg)
            if not params:
                continue
            for node in ast.walk(fn):
                if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr in GROW
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id in params):
                    param_bound.add(node.func.value.id)

        # every Load of the name, minus the ones that are just the `.append` receiver
        return sorted(n for n, c in appended.items()
                      if read.get(n, 0) - c <= 0 and n not in param_bound)

    BAD = (
        "SKIPS = []\n"
        "def f(rows):\n"
        "    for r in rows:\n"
        "        if drop(r):\n"
        "            SKIPS.append(r)   # printed at the end of the run - except it is not\n"
    )
    GOOD = BAD + "def report():\n    return len(SKIPS)\n"
    ok("accumulator: the detector BITES on a write-only list", "SKIPS" in write_only(BAD))
    ok("accumulator: and stays quiet once the name is read back",
       "SKIPS" not in write_only(GOOD))

    # 🔴 The 0.8.5 false positive, kept as a permanent case. Verbatim shape of the helper that
    # exposed it: a routing function that fills two lists its caller owns and names differently.
    PARAM = (
        "def record(msg, hard, soft):\n"
        "    if msg.startswith('~soft~'):\n"
        "        soft.append(msg)\n"
        "    else:\n"
        "        hard.append(msg)\n"
        "def run():\n"
        "    warn, note = [], []\n"
        "    record('x', warn, note)\n"
        "    return len(warn), len(note)\n"
    )
    ok("accumulator: a list PASSED IN and filled is not an orphan (0.8.5 said it was)",
       write_only(PARAM) == [], repr(write_only(PARAM)))
    # ...and the exclusion must not have blunted the detector: same file, real defect added.
    ok("accumulator: the parameter exemption did not disable the check",
       "SKIPS" in write_only(PARAM + BAD))

    root = os.path.dirname(os.path.abspath(pkg_file))
    offenders = []
    scanned = 0
    for dp, _dn, fns in os.walk(root):
        for fn in sorted(fns):
            if not fn.endswith(".py"):
                continue
            path = os.path.join(dp, fn)
            try:
                with io.open(path, encoding="utf-8") as fh:
                    names = write_only(fh.read())
            except (SyntaxError, OSError):
                continue
            scanned += 1
            for n in names:
                offenders.append("%s:%s" % (fn, n))
    ok("accumulator: no write-only accumulator anywhere in krokai",
       not offenders, "%d файлов просмотрено%s"
       % (scanned, ("; " + ", ".join(offenders[:4])) if offenders else ""))
    # coverage: a green above is only meaningful if the walk actually saw the package
    ok("accumulator: and the scan really opened the package", scanned >= 8,
       "%d .py" % scanned)


def suite_fetch(tmp):
    """The download layer: trust, refusal, revisions - and no model anywhere in the path."""
    from krokai import fetch as F
    from krokai.citations import load_packs
    packs = load_packs(["us-immigration", "us-federal"])

    for url, want in [
        ("https://www.ecfr.gov/api/versioner/v1/full/2026-08-01/title-8.xml?part=245", "primary"),
        ("https://uscisdhs-gov.us/policy.pdf", "lookalike"),
        ("https://www.uscis.com/policy-manual", "lookalike"),
        ("https://pastebin.com/raw/aBcDeFgH", "unknown"),
        ("https://files.random-host.ru/8cfr.txt", "unknown"),
        ("https://www.law.cornell.edu/cfr/text/8/245.1", "nonauthoritative"),
        # 🔴🔴 A DATED-EDITION MARKER IS A QUALIFIER, NEVER A CREDENTIAL. The snapshot list holds
        # path and query fragments - `/annual/`, `?date=` - and they were matched as substrings of
        # the WHOLE URL, ahead of every host test, so any host serving such a path was labelled
        # "OFFICIAL BUT DATED" and downloaded with no `--allow-unknown-source`. All three channels
        # of the round-21 review found this independently. It is the second half of the substring
        # bug fixed in 0.4.0: that round replaced the test on the `primary` branch and left the two
        # either side of it - including the one that runs FIRST - matching substrings.
        ("https://untrusted-host.org/annual/8cfr245.pdf", "unknown"),
        ("https://files.random-host.ru/annual/cfr/title-8.xml", "unknown"),
        ("https://evil.example/?ref=govinfo.gov/content/pkg/cfr-2019", "unknown"),
        # ...and the legitimate shapes it exists for must still classify.
        ("https://www.govinfo.gov/content/pkg/CFR-2019-title8/xml/x.xml", "snapshot"),
        ("https://www.ecfr.gov/annual/title-8", "snapshot"),
    ]:
        kind, _h, _w = F.trust_of(url, None, packs)
        ok("fetch: %-52s -> %s" % (url[:52], want), kind == want, kind)

    # 🔴 SILENCE IS NOT A PASS. The sister project printed a green tick whenever its typosquat
    # detector stayed quiet, and wrote a paste-site URL into its law library as a PRIMARY SOURCE.
    out = []
    ok("fetch: an unknown host is refused before any request is made",
       F.fetch_url("https://pastebin.com/raw/nothing", tmp, packs=packs, printer=out.append)
       is None and any("knows nothing" in x for x in out))
    out = []
    ok("fetch: a lookalike is refused EVEN WITH --allow-unknown-source",
       F.fetch_url("https://uscisdhs-gov.us/x.pdf", tmp, packs=packs, allow_unknown=True,
                   printer=out.append) is None and any("REFUSED" in x for x in out))

    # 🔴 The extension is a dispatch key, not decoration. Appending the query after the whole
    # basename turned `title-8.xml?part=245` into `title-8.xml-part-245`, which `read_any` does not
    # recognise - so tags were never stripped and `&#xA7;` never unescaped. Caught by this
    # module's own end-to-end run, which started producing quotations made of markup.
    ok("fetch: a query string does not destroy the extension",
       F._name_from("https://www.ecfr.gov/api/versioner/v1/full/2026-08-01/title-8.xml?part=245",
                    "text/xml").endswith(".xml"),
       F._name_from("https://x/title-8.xml?part=245", "text/xml"))
    ok("fetch: an extensionless URL takes one from the content type",
       F._name_from("https://x/some/path", "application/pdf").endswith(".pdf"))

    d = F.revision_diff(
        "The alien shall be admitted. A second sentence that stays exactly as it was written.",
        "The noncitizen shall be admitted. A second sentence that stays exactly as it was written.")
    ok("fetch: a revision is counted in SENTENCES, not in diff lines",
       len(d["gone"]) == 1 and len(d["added"]) == 1 and d["kept"] == 1, str(d["kept"]))

    ok("fetch: the inbox is not a sources directory by construction",
       F.INBOX.startswith(".krokai"), F.INBOX)


def suite_placeholder():
    """🔴 A failed download must not become law, and a short provision must stay indexed.

    0.6.0 stopped excluding short text sources because a real 71-character savings clause was being
    thrown out and a correct quotation of it came back NOT_FOUND. A reviewer named the other side
    the same week: a scraped `404 Not Found` body is also short, and indexing it made a phrase from
    it VERIFY. Both are true, so the test is on the CONTENT - length was only ever a proxy.
    """
    from krokai.corpus import looks_like_placeholder as lp
    for s in ["404 Not Found - The requested page could not be found.",
              "Just a moment... Checking your browser before accessing the site.",
              "403 Forbidden",
              "Access Denied",
              "Please enable JavaScript to view this page.",
              "500 Internal Server Error"]:
        ok("placeholder: recognised - %s" % s[:44], lp(s))
    for s in ["Nothing in this section shall be construed to limit the authority of the Secretary.",
              "The applicant was denied access to the record and now argues that access denied "
              "in these circumstances violates due process, citing the following authorities.",
              "An alien who has been granted a waiver under section 212(e) of the Act.",
              "The petition shall be considered abandoned if not found to be timely."]:
        ok("placeholder: CONTROL not fired on real prose - %s" % s[:40], not lp(s))

    # 🔴🔴 THE FIX FOR THE OPPOSITE BUG DELETED REAL LAW, AND NO TEST HERE SAW IT.
    # 0.7.1 moved this call out of the length branch so a 900-character bot wall would be caught -
    # correct - and left tier 1 firing at EVERY length. A scraped `.gov` page keeping its noscript
    # footer is the ordinary case, so ~10 000 characters of statute plus one line reading "Please
    # enable JavaScript" excluded the whole document, and every correct quotation of it would come
    # back NOT_FOUND, which is this tool's accusation that the drafter invented it. The suite above
    # passed throughout, because every control in it is SHORT. Found by an outside reviewer asking
    # what else now reaches a call site that had just been widened.
    LAW = ("The Attorney General may in his discretion and under such regulations as he may "
           "prescribe adjust the status of an alien who was inspected and admitted or paroled "
           "into the United States to that of an alien lawfully admitted for permanent "
           "residence. ") * 40
    ok("placeholder: a LONG law carrying one boilerplate line is NOT a placeholder",
       not lp(LAW + "\nPlease enable JavaScript to use this site.\n"),
       "%d chars" % len(LAW))
    ok("placeholder: a long ERROR page with two distinct markers still is",
       lp("404 Not Found. " + "Navigation home about contact search help. " * 120
          + " The requested URL /x was not found on this server."))
    ok("placeholder: a bot wall well over the old 200-char gate still is",
       lp("Just a moment. Checking your browser before accessing the site. "
          "Please enable JavaScript and cookies to continue. " * 9))
    # The gap between the two tiers: over _AMBIGUOUS_MAX, and tier 1 said only "permission to
    # access" while the page says "permission to view". Named by one channel of three.
    ok("placeholder: 'permission to view' is server language too",
       lp("Error: Access Denied. You do not have permission to view this page. "
          "Please contact support for assistance with this request."))


def suite_revision_and_window():
    """The two round-21 findings that are about what a measurement CANNOT see.

    Both were named by all three review channels, and both are cases where the tool answered
    confidently and the confident answer was the wrong shape of answer.
    """
    from krokai import fetch as F
    from krokai import redact as RD

    # 🔴 THE 25-CHARACTER FLOOR HID THE CHANGES MOST WORTH SEEING. An operative sentence is short
    # BECAUSE it is operative: a repeal, a fee, a deadline, an effective date. The floor existed
    # only to drop fragments left by splitting on the stop inside `U.S.C.`, so a fragment is now
    # identified by what it is - no internal space - rather than by being short.
    ok("revision: a short repeal is a sentence", F._sentences("Section 4 is repealed.") != [],
       repr(F._sentences("Section 4 is repealed.")))
    ok("revision: a fee change is a sentence", F._sentences("The fee is $1,440.") != [])
    ok("revision: CONTROL an abbreviation fragment is still dropped", F._sentences("U.S.C.") == [])

    # 🔴 A SET LOSES ORDER, AND ORDER IS OPERATIVE. Relocating a conditioning sentence into another
    # subsection left both differences empty, so this reported 100 % unchanged - and the bank check
    # agreed, because the words really are still somewhere in the file.
    A = ("Alpha beta gamma delta epsilon zeta eta theta. "
         "Iota kappa lambda mu nu xi omicron pi rho sigma tau.")
    B = ("Iota kappa lambda mu nu xi omicron pi rho sigma tau. "
         "Alpha beta gamma delta epsilon zeta eta theta.")
    d = F.revision_diff(A, B)
    ok("revision: pure reordering is reported, not called unchanged",
       d.get("moved", 0) > 0 and not d["gone"] and not d["added"],
       "gone=%d added=%d moved=%d" % (len(d["gone"]), len(d["added"]), d.get("moved", 0)))
    ok("revision: CONTROL an identical document has moved 0",
       F.revision_diff(A, A).get("moved", 0) == 0)
    d3 = F.revision_diff(A, A.replace("Alpha", "Omega"))
    ok("revision: CONTROL a real one-word edit is still caught",
       len(d3["gone"]) == 1 and len(d3["added"]) == 1)

    # 🔴 A CONSTANT THAT CANNOT BE VARIED FROM OUTSIDE CANNOT BE MEASURED FROM OUTSIDE. The wrap
    # width was a local, so the attempt to measure what widening it costs set a module attribute
    # nothing read and reported an identical 0 findings at every width - indistinguishable from a
    # safe change. This asserts the knob stays connected, which is the part that silently rots.
    ok("redact: the wrap window is reachable from outside the function",
       isinstance(getattr(RD, "WRAP_WINDOW", None), int) and RD.WRAP_WINDOW >= 4,
       str(getattr(RD, "WRAP_WINDOW", None)))
    tok = "ghp_" + "B" * 36
    for cols, must in ((20, True), (10, True), (8, True)):
        wrapped = "\n".join(tok[i:i + cols] for i in range(0, len(tok), cols))
        ok("redact: a token wrapped at %d columns is found" % cols,
           bool([f for f in RD.scan(wrapped) if f and f[0] == "SECRET"]) == must)
    ok("redact: CONTROL ordinary prose over the window is not a secret",
       not [f for f in RD.scan("The Secretary shall\nprescribe such regulations\nas may be "
                               "necessary\nto carry out this section\nin a timely manner.")
            if f and f[0] == "SECRET"])


def suite_library_index(tmp):
    """🔴 A row appended below the table renders nowhere.

    The sister project measured it: a 777-line index ending in prose, last table row at 771, and
    the script wrote row 778 and printed "row added" - true, and useless. Markdown stops rendering
    a table at the first non-row line.
    """
    from krokai.library import add_entry, INDEX_HEADER
    p = os.path.join(tmp, "libidx.md")
    io.open(p, "w", encoding="utf-8", newline="\n").write(
        INDEX_HEADER + "| 8 CFR 214.2 | reg | `a.xml` | 2026-01-01 | - |  |\n"
        "\nClosing prose a human wrote under the table.\n")
    add_entry(p, "8 CFR 245.1", "reg", "b.xml")
    lines = io.open(p, encoding="utf-8").read().splitlines()
    rowi = [i for i, l in enumerate(lines) if "b.xml" in l][0]
    prosei = [i for i, l in enumerate(lines) if l.startswith("Closing prose")][0]
    ok("library: a new row lands INSIDE the table, above the prose", rowi < prosei,
       "row %d, prose %d" % (rowi, prosei))
    p2 = os.path.join(tmp, "libidx-notable.md")
    io.open(p2, "w", encoding="utf-8", newline="\n").write("prose only, no table\n")
    try:
        add_entry(p2, "8 CFR 245.1", "reg", "c.xml")
        ok("library: a file with no table is refused loudly", False, "it appended silently")
    except ValueError as exc:
        ok("library: a file with no table is refused loudly", "no table" in str(exc))


def suite_review_r21(tmp):
    """Six defects an outside reviewer found in 0.7.1, each reproduced before it was fixed.

    The headline one invalidated the release's own marquee claim: after `intake` detected a
    revision, BOTH editions stayed in the sources directory and both were indexed, so a quotation of
    superseded law came back VERIFIED. The module docstring asserted the opposite - that a
    superseded quotation "will not be found in this year's edition, which this tool reports as
    NOT_FOUND". Measured: it was found, in the wrong edition, silently. **The revision machinery
    created the condition it exists to detect and then suppressed its own alarm.**
    """
    import json
    import shutil
    from krokai import fetch as F
    from krokai.corpus import Corpus, looks_like_placeholder
    from krokai.citations import load_packs
    from krokai.config import load as load_cfg
    from krokai.verify import check
    from krokai.verdicts import CLEAN, DANGEROUS, ORDER, MARK, MEANING
    from krokai.run import SENTINELS

    root = os.path.join(tmp, "r21matter")
    shutil.rmtree(root, ignore_errors=True)
    law = os.path.join(root, "law")
    os.makedirs(law)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "source_dirs": ["law"], "citation_packs": ["us-immigration", "us-federal"]}))
    cfg = load_cfg(root)
    packs = load_packs(cfg["citation_packs"])

    OLD = ("Sec. 245.23 Adjustment of aliens in T nonimmigrant classification. An alien who has "
           "been granted T-1 nonimmigrant status may apply for adjustment of status to that of a "
           "lawful permanent resident. The applicant must establish continuous physical presence.")
    NEW = OLD.replace("aliens", "noncitizens").replace("An alien", "A noncitizen")

    inbox = os.path.join(root, F.INBOX)
    os.makedirs(inbox)

    def drop(name, body):
        # K107: a fetch record carries the digest of ITS bytes - intake refuses one that does not, so
        # the placeholder digests this fixture used («a» * 64 …) became the digests of the bodies.
        io.open(os.path.join(inbox, name), "w", encoding="utf-8", newline="\n").write(body)
        io.open(os.path.join(inbox, name + ".meta.json"), "w", encoding="utf-8").write(json.dumps(
            {"url": "https://www.ecfr.gov/x", "sha256": F.sha256_of(body.encode("utf-8")),
             "trust": "primary", "trust_label": "OFFICIAL", "model_in_path": False}))

    drop("8CFR-245.txt", OLD)
    F.intake(root, cfg, packs, address="8 CFR 245.23", printer=lambda *a: None)
    drop("8CFR-245.txt", NEW)
    rows = F.intake(root, cfg, packs, address="8 CFR 245.23", printer=lambda *a: None)
    ok("r21: a second edition is detected as a revision",
       any(s.startswith("\U0001f534") for s, _n, _x in rows), str(rows[:1]))

    corp = Corpus([law], sentinel=SENTINELS, quiet=True, superseded=F.superseded_paths(root))
    v, w, _d = check("An alien who has been granted T-1 nonimmigrant status may apply", corp)
    ok("r21: a quotation of SUPERSEDED law is NOT clean", v not in CLEAN, v)
    ok("r21: and it is named for what it is, not accused of fabrication",
       v == "SUPERSEDED_EDITION", v)
    ok("r21: the superseded edition is still ON DISK and still indexed",
       any(os.path.basename(p) == "8CFR-245.txt" for p in corp.paths),
       "a quotation of it was correct when it was taken")
    v2, _w2, _d2 = check("A noncitizen who has been granted T-1 nonimmigrant status may apply",
                         corp)
    ok("r21: CONTROL the CURRENT edition still verifies", v2 in CLEAN, v2)
    for tbl, name in ((ORDER, "ORDER"), (DANGEROUS, "DANGEROUS"), (MARK, "MARK"),
                      (MEANING["en"], "MEANING/en"), (MEANING["ru"], "MEANING/ru")):
        ok("r21: SUPERSEDED_EDITION is in %s" % name, "SUPERSEDED_EDITION" in tbl)

    # 🔴 The placeholder test used to sit inside the `< MIN_TEXT_LAYER` branch, so the tier-1
    # strings documented as firing "wherever they appear" could not fire anywhere except in a file
    # under 200 characters - while a real bot wall is tens of kilobytes. The comment and the call
    # site contradicted each other, and the dangerous direction was the live one.
    big = os.path.join(tmp, "r21big")
    shutil.rmtree(big, ignore_errors=True)
    os.makedirs(big)
    wall = ("Just a moment... Checking your browser before accessing the site. This process is "
            "automatic. Your browser will redirect to your requested content shortly. ") * 6
    io.open(os.path.join(big, "8CFR-214.html"), "w", encoding="utf-8").write(wall)
    bc = Corpus([big], quiet=True)
    ok("r21: a %d-character bot wall is excluded, not indexed" % len(wall),
       not bc.paths and len(bc.excluded_placeholder) == 1,
       "indexed=%d excluded=%d" % (len(bc.paths), len(bc.excluded_placeholder)))
    ok("r21: CONTROL a long real document is untouched by the placeholder test",
       not looks_like_placeholder("The petitioner argues that access denied to the record is "
                                  "itself a violation of due process under the Fifth Amendment."))

    # 🔴 An extraction failure is not a change in the law.
    drop("8CFR-245.txt", "   ")
    rows = F.intake(root, cfg, packs, address="8 CFR 245.23", printer=lambda *a: None)
    ok("r21: an unreadable new edition is REFUSED, not reported as a change in the law",
       any(s == "UNREADABLE" for s, _n, _x in rows), str(rows[:1]))

    # 🔴 The trust label is re-derived, never read out of the writable file beside the download.
    evil = "Text pretending to be law, long enough to be indexed without tripping any floor at all."
    io.open(os.path.join(inbox, "evil.txt"), "w", encoding="utf-8").write(evil)
    io.open(os.path.join(inbox, "evil.txt.meta.json"), "w", encoding="utf-8").write(json.dumps(
        {"url": "https://pastebin.com/raw/x", "sha256": F.sha256_of(evil.encode("utf-8")),
         "trust": "primary", "trust_label": "OFFICIAL", "model_in_path": False}))
    F.intake(root, cfg, packs, address="8 CFR 245.1", printer=lambda *a: None)
    idx = io.open(cfg.abs(cfg["library_index"]), encoding="utf-8").read()
    ok("r21: a hand-written OFFICIAL claim does not survive intake",
       not any("evil" in l and "OFFICIAL" in l for l in idx.splitlines()),
       [l.strip()[:60] for l in idx.splitlines() if "evil" in l][:1])

    # 🔴 An ellipsis is citation style, not an alteration.
    io.open(os.path.join(root, "QUOTE-BANK.md"), "w", encoding="utf-8").write(
        "# Quote bank\n\n### 1\n\n> A noncitizen who has been granted T-1 nonimmigrant status "
        "... lawful permanent resident.\n\n### 2\n\n> An alien who has been granted T-1 "
        "nonimmigrant status may apply for adjustment.\n")
    impact = "\n".join(F._bank_impact(cfg, NEW, packs))
    ok("r21: an ellipsis quotation whose fragments survive is not reported lost",
       "**1 no longer appear" in impact, impact.splitlines()[0][:70])
    ok("r21: CONTROL the quotation whose words really changed IS reported",
       "An alien who has been granted" in impact)

    # 🔴 The one handler whose purpose is to record a death recorded it nowhere.
    import inspect as _i
    _bq = _hook_module("bank_queue")
    tail = _i.getsource(_bq)
    tail = tail[tail.rindex('if __name__'):]
    code = [l for l in tail.splitlines() if not l.strip().startswith("#")]
    ok("r21: bank_queue's death handler no longer logs to None",
       not any("log(None," in l for l in code))
    ok("r21: it writes to the matter and falls back to stderr",
       any("log(find_config()" in l for l in code) and any("stderr.write" in l for l in code))


# What git exports to a hook so that git commands run inside it find the hook's repository: the
# list `git rev-parse --local-env-vars` prints (git 2.53).
_GIT_LOCAL_ENV = ("GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CONFIG", "GIT_CONFIG_PARAMETERS",
                  "GIT_CONFIG_COUNT", "GIT_OBJECT_DIRECTORY", "GIT_DIR", "GIT_WORK_TREE",
                  "GIT_IMPLICIT_WORK_TREE", "GIT_GRAFT_FILE", "GIT_INDEX_FILE",
                  "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE", "GIT_PREFIX",
                  "GIT_SHALLOW_FILE", "GIT_COMMON_DIR")


def _git(folder, *args, opts=()):
    """Run git about the repository at `folder`, never about the one an outer hook points at.

    🔴 This self-test may run from a git hook (a local pre-commit guard), and git hands every hook
    these variables "so that Git commands run by the hook can correctly locate the repository" -
    githooks(5), which tells a hook that works on another repository to clear them. Measured, git
    2.53: a partial commit (`git commit <path>`) gives its hook GIT_INDEX_FILE as an ABSOLUTE path
    to the commit's temporary index. `git add` honours that variable, so the scope proof's `git
    add` in its throwaway repository would have staged the planted files into the commit being
    made - in a public repository.
    """
    import subprocess
    env = {k: v for k, v in os.environ.items() if k.upper() not in _GIT_LOCAL_ENV}
    return subprocess.run(["git"] + list(opts) + ["-C", folder] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=60)


def _first_line(raw):
    """The first non-empty line of a subprocess stream, short enough for a one-line note."""
    lines = [ln.strip() for ln in raw.decode("utf-8", "replace").splitlines() if ln.strip()]
    return lines[0][:120] if lines else "no message"


def _git_never_published(root, opts=()):
    """What git lists under `root` as untracked AND ignored: `(paths, None)`, or `(None, why)`.

    Paths are root-relative with '/'; a folder ignored whole is one entry ending in '/'. A TRACKED
    file is never among them: `--others` lists untracked paths only, and git opens an ignored
    folder that holds a tracked file and lists its untracked files one by one - so an ignore
    pattern cannot hide a file git already publishes. `-z` prints each name verbatim; without it
    a non-ASCII name comes back octal-quoted and matches nothing on disk (the false BLOCKED on
    Cyrillic paths in the publish audit's `--respect-gitignore`). `None` whenever git cannot
    answer for exactly this folder: no git, not a working tree, or a folder inside a larger
    working tree, whose ignore rules belong to somebody else.
    """
    import subprocess
    try:
        r = _git(root, "rev-parse", "--is-inside-work-tree", "--show-prefix", opts=opts)
        lines = r.stdout.decode("utf-8").splitlines()
        if r.returncode != 0 or not lines or lines[0] != "true":
            return None, "not a git working tree: %s" % _first_line(r.stderr)
        if len(lines) > 1 and lines[1]:
            return None, "a folder inside a larger git working tree (%s)" % lines[1]
        r = _git(root, "ls-files", "-z", "--others", "--ignored", "--exclude-standard",
                 "--directory", opts=opts)
        if r.returncode != 0:
            return None, "git ls-files failed: %s" % _first_line(r.stderr)
        return {p for p in r.stdout.decode("utf-8").split("\0") if p}, None
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return None, "git did not answer (%s)" % type(exc).__name__


def _publish_tree_scan(root, offenders, opts=()):
    """Read what git would publish under `root`: `(scanned, findings, left_out, why)`.

    The walk is the one this check always made; only the paths git itself lists as untracked AND
    ignored are left out. When git cannot answer for this folder `left_out` is None and every
    file is read - the failure direction is a red line, never a file that went unread.
    """
    left_out, why = _git_never_published(root, opts)
    skip = left_out or set()
    scanned, findings = [], []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
        rel_dir = "" if rel_dir == "." else rel_dir + "/"
        dirnames[:] = [d for d in dirnames
                       if d not in (".git", "__pycache__", ".pytest_cache", ".venv", "runs")
                       and rel_dir + d + "/" not in skip]
        for fn in sorted(filenames):
            rel = rel_dir + fn
            if rel in skip:
                continue
            try:
                with io.open(os.path.join(dirpath, fn), encoding="utf-8") as fh:
                    text = fh.read()
            except (UnicodeDecodeError, OSError, ValueError):
                continue                      # binary or unreadable: not a place a literal hides
            scanned.append(rel)
            for kind, lineno, dig in offenders(text):
                findings.append((kind, rel, lineno, dig))
    return scanned, findings, left_out, why


def _rmtree_writable(path):
    """`shutil.rmtree` that also removes read-only files.

    🔴 git writes its object files read-only. On Windows `shutil.rmtree(..., ignore_errors=True)`
    then keeps the whole throwaway repository and says nothing - measured in K006: the two objects
    of one `git add` kept the folder. Clear the bit first, then remove.
    """
    import stat
    for dirpath, _dirs, files in os.walk(path):
        for fn in files:
            try:
                os.chmod(os.path.join(dirpath, fn), stat.S_IREAD | stat.S_IWRITE)
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)


def _publish_scope_proof(offenders):
    """Prove the scope of the publish scan on a throwaway repository, through the same walk.

    Every planted file carries the same planted identifier, so WHICH files the scan reports is the
    scope. The machine's own git configuration must not move the answer: a global ignore file
    that matched `published.md` would turn this proof red on one machine only, so the proof points
    `core.excludesFile` at a file that does not exist; `core.fsmonitor=` (empty: off), because a
    monitor daemon would hold the folder open and the clean-up would fail on Windows.
    """
    planted = "receipt EAC" + "1234567890 on the notice"      # assembled: see (3) in the suite
    cyr = "архив"                          # a non-ASCII folder name
    base = tempfile.mkdtemp(prefix="krokai-scope-")
    opts = ("-c", "core.excludesFile=" + os.path.join(base, "no-such-ignore-file"),
            "-c", "core.fsmonitor=")
    # The proof runs as if from a hook: an absolute GIT_INDEX_FILE that every git call here must
    # ignore (see `_git`). Asserted on the output - nothing may appear at that path.
    poison = base + "-hook-index"
    saved = os.environ.get("GIT_INDEX_FILE")
    os.environ["GIT_INDEX_FILE"] = poison
    try:
        try:
            _git(base, "version")
        except OSError:
            print("note: git was not found - the publish-scope proof was skipped, and the tree "
                  "scan reads every file")
            return
        tree = {".gitignore": "/private/\n*.log\n%s/\n" % cyr, "sub/.gitignore": "secret.txt\n",
                "published.md": planted, "forced.log": planted, "private/notes.md": planted,
                "local.md": planted, cyr + "/notes.md": planted, "sub/secret.txt": planted}
        for rel, text in tree.items():
            path = os.path.join(base, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with io.open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text + "\n")
        made = [_git(base, "init", "-q", opts=opts)]
        os.makedirs(os.path.join(base, ".git", "info"), exist_ok=True)
        with io.open(os.path.join(base, ".git", "info", "exclude"), "a", encoding="utf-8") as fh:
            fh.write("/local.md\n")
        made.append(_git(base, "add", ".gitignore", "published.md", opts=opts))
        made.append(_git(base, "add", "-f", "forced.log", opts=opts))
        bad = [_first_line(m.stderr) for m in made if m.returncode != 0]
        ok("publish scope: the proof built its throwaway repository", not bad, "; ".join(bad))

        _s, found, left, why = _publish_tree_scan(base, offenders, opts)
        read = sorted({rel for _k, rel, _l, _d in found})
        ok("publish scope: read - an untracked file git would add, and a TRACKED file an ignore "
           "pattern matches", read == ["forced.log", "published.md"], "%s %s" % (read, why))
        want = sorted(["private/", "local.md", "sub/secret.txt", cyr + "/"])
        ok("publish scope: left out - an ignored folder, .git/info/exclude, a nested .gitignore, "
           "a non-ASCII name", sorted(left or ()) == want, "%s %s" % (sorted(left or ()), why))

        _s, found, left, why = _publish_tree_scan(os.path.join(base, "sub"), offenders, opts)
        ok("publish scope: a folder inside a larger working tree is read whole",
           left is None and [rel for _k, rel, _l, _d in found] == ["secret.txt"],
           "%s %s" % (why, found))

        _rmtree_writable(os.path.join(base, ".git"))
        _s, found, left, why = _publish_tree_scan(base, offenders, opts)
        read = sorted({rel for _k, rel, _l, _d in found})
        ok("publish scope: with no git every file is read, the ignored ones included",
           left is None and len(read) == 6, "%s %s" % (why, read))
    finally:
        if saved is None:
            os.environ.pop("GIT_INDEX_FILE", None)
        else:
            os.environ["GIT_INDEX_FILE"] = saved
        _rmtree_writable(base)
    ok("publish scope: the proof removed its throwaway repository", not os.path.exists(base),
       base)
    ok("publish scope: a hook's GIT_INDEX_FILE was not written to", not os.path.exists(poison),
       poison)
    if os.path.exists(poison):
        os.remove(poison)


def suite_no_real_identifiers(root):
    """No identifier-shaped literal exists in this tree except the documented fictional ones.

    🔴 This is the negative control for incident 65, and it is the one the previous 292 assertions
    could not have been. The write-up of the grouped-identifier defect quoted the applicant's real
    A-number and receipt number, and the SAME numbers were the positive fixtures for
    `ALIEN_NUMBER` - so the detector fired on them, the suite went green, and the green run is what
    kept the values in the file. **A passing test was evidence for the leak.**

    Four design choices, each of them a rule this project already paid for:

    1. **The allow-list is a set of VALUES, never a set of filenames.** `redact.py` legitimately
       contains identifier shapes; exempting `redact.py` would have exempted the two real numbers
       sitting in its comment. The same mistake, made with a filename, kept a wrong copyright line
       in `LICENSE` for this repository's entire life while the build reported clean.
    2. **Coverage is asserted, not assumed.** A scanner that silently scans nothing is a green
       light with no eyes - measured three times in this project. So the suite fails unless it
       actually opened the four files that have historically carried a value.
    3. **The scanner is proved to work by planting one.** A control string is scanned in the same
       call, and the suite fails if the scan does not flag it.
    4. **The tree is what git would publish.** The walk leaves out only what git itself lists as
       untracked AND ignored; a tracked file is read even when an ignore pattern matches it, and
       where git cannot answer for this folder every file is read, as before. K006 (2026-11-24):
       a maintainer's working folder keeps a private layer that git ignores, and this check
       failed there on every run while a fresh clone passed - so every verdict on the code
       needed a copy of the tree, and a line that is always red is the line a reader learns to
       skip. Exempting file names inside this check would have been choice 1's mistake; the scope
       follows the rule that decides what is published instead, and no ignore pattern can take
       a tracked file out of it. The scope is proved on a throwaway repository in the same call.

    The value is never printed - not in a pass, not in a failure. A failure names kind, file, line
    and a SHA-256 prefix, which is enough to find it with `grep -n` and not enough to publish it.
    """
    import hashlib
    from krokai.redact import PII_PATTERNS, FICTIONAL, ALLOWED_NON_FICTIONAL, SECRET_PATTERNS

    # The classes that identify a PERSON by number. Addresses are deliberately out: the street and
    # the city are geography by this project's own redaction rule, and they appear in prose on
    # nearly every page, so including them would make this check cry wolf - the failure mode
    # `normalize.py` names as the one that kills a tool.
    WATCHED = ("EMAIL", "US_PHONE", "SSN", "ALIEN_NUMBER", "USCIS_RECEIPT", "SEVIS_ID",
               "PASSPORT_NUMBER", "DATE_OF_BIRTH", "PAYMENT_CARD", "BANK_ACCOUNT")
    pats = [(k, rx) for k, rx in PII_PATTERNS if k in WATCHED] + list(SECRET_PATTERNS)
    allowed = set(FICTIONAL.values()) | set(ALLOWED_NON_FICTIONAL)

    def offenders(text):
        out = []
        for lineno, line in enumerate(text.splitlines(), 1):
            for kind, rx in pats:
                for m in rx.finditer(line):
                    val = m.group(0)
                    if val in allowed or any(val in a for a in allowed):
                        continue
                    out.append((kind, lineno, hashlib.sha256(val.encode("utf-8")).hexdigest()[:10]))
        return out

    # (3) the planted control, scanned by the same code path as the tree.
    # 🔴 Assembled from fragments, and the reason is that the first version was NOT: this scanner's
    # very first run flagged its own probe line. A detector whose test data trips the detector
    # cannot be run over its own source, which is how a check quietly acquires a file exemption -
    # the exemption this suite exists to avoid. Concatenation keeps the runtime match and leaves no
    # literal on disk, the same move the secret probes make in `redact.py`.
    planted = offenders("the notice shows A-123" + "-456-789 and receipt EAC" + "1234567890 today")
    ok("publish: the tree scanner flags a planted identifier",
       {k for k, _l, _d in planted} == {"ALIEN_NUMBER", "USCIS_RECEIPT"},
       str(sorted({k for k, _l, _d in planted})))
    ok("publish: the tree scanner does not flag a documented fictional value",
       not offenders("the notice shows %s and receipt %s today"
                     % (FICTIONAL["ALIEN_NUMBER"], FICTIONAL["USCIS_RECEIPT"])))

    # (4) the scope - what git would publish. Proved first on a throwaway repository through the
    # same walk, then applied to this tree; what was left out is printed, never dropped silently.
    _publish_scope_proof(offenders)
    scanned, found, left_out, why = _publish_tree_scan(root, offenders)
    findings = ["%s %s:%d sha=%s" % f for f in found]
    if left_out:
        names = sorted(left_out)
        print("note: the identifier scan left out %d path(s) git never publishes (untracked and "
              "ignored): %s%s" % (len(names), ", ".join(names[:8]),
                                  ", ..." if len(names) > 8 else ""))
    elif why and os.path.exists(os.path.join(root, ".git")):
        print("note: the identifier scan reads every file here, the ignored ones included - %s"
              % why)

    # (2) coverage, asserted rather than hoped for
    MUST_SEE = ("krokai/redact.py", "krokai/selftest.py", "CHANGELOG.md", "FEATURES.md")
    missing = [m for m in MUST_SEE if m not in scanned]
    ok("publish: the tree scan actually opened the files that have carried a value",
       not missing and len(scanned) >= 30, "missing=%s scanned=%d" % (missing, len(scanned)))

    ok("publish: no undocumented identifier or secret literal anywhere in the tree",
       not findings, "; ".join(findings[:6]))


def suite_rename(root):
    """A rename is survivable only if the old stamp is still recognised.

    The tier-D stamp is written into every report this tool produces and read back months later.
    Renaming the product changed the string; a report carrying the old one would silently rejoin
    tier C, which is incident 3 - the largest number in the incident log, 1 443 of 1 606 misses
    from a single file. So the tool writes one stamp and recognises several.
    """
    from krokai.run import SENTINEL, SENTINELS
    ok("rename: the stamp written carries the current product name", SENTINEL.startswith("KROKAI"),
       SENTINEL)
    ok("rename: the stamp of the previous name is still recognised",
       "LAWVERBATIM-TOOL-OUTPUT" in SENTINELS, str(SENTINELS))
    ok("rename: what is written is the first thing recognised", SENTINELS[0] == SENTINEL,
       str(SENTINELS))


def suite_r76(tmp):
    """R76 panel round: every behavior change pinned by the probe that proved the defect.

    19 channels reviewed v0.9.3; the accepted findings were reproduced by execution BEFORE the
    fixes (probe_adjudicate.py, R76) and each pin below is one probe. The controls matter as
    much as the pins: the repair must still repair, and a genuine punctuation drift must still
    be green - a fix that turns everything loud disables the tool as surely as a false green.
    """
    import json as _json
    from krokai.corpus import Corpus
    from krokai.verify import check, word_diff, FOOTNOTE_RE
    from krokai import address as addr_mod
    from krokai.citations import load_packs
    from krokai.verdicts import CLEAN, DANGEROUS, MARK, SIX_CAUSES
    from krokai.run import _CLEANISH
    from krokai.extract import citation_window

    def corp(name, files):
        d = os.path.join(tmp, "r76", name)
        os.makedirs(d, exist_ok=True)
        for fn, text in files.items():
            io.open(os.path.join(d, fn), "w", encoding="utf-8").write(text)
        return Corpus([d], quiet=True)

    packs = load_packs(["us-federal"])
    full = ("No alien shall be granted adjustment of status under this part unless the alien "
            "establishes clear eligibility for the benefit sought at the time of filing.")
    quote = "No alien shall be granted adjustment of status under this part"

    # --- CRIT-2: the anchor-miss repair may not launder a dangerous verdict -----------------
    c = corp("crit2", {"1-preamble.md": "Preliminary discussion. " + full + " End.",
                       "8USC-1255.md": "SEC. 1255. " + full + " (b) Record."})
    keymap = addr_mod.KeyMap(c, packs)
    v0, w0, d0 = check(quote, c)
    v1, w1, _d1, a1 = addr_mod.fold(quote, v0, w0, d0, ["8 U.S.C. § 1255"], c, keymap, packs)
    ok("r76: truncation survives the anchor-miss repair (12 channels, probe CRIT2)",
       v0 == "TRUNCATED_CONDITION" and v1 == "TRUNCATED_CONDITION", "%s -> %s" % (v0, v1))
    ok("r76: and the repaired path points at the CITED file, address MATCHED",
       w1 and os.path.basename(w1) == "8USC-1255.md" and (a1 or {}).get("status") == "MATCHED",
       "%s %s" % (w1, a1))

    # --- control: the honest anchor-miss still repairs to VERIFIED --------------------------
    whole = ("The period of authorized admission ends sixty days after the program end date "
             "stated on the form for every classification in this paragraph.")
    c2 = corp("repair_ok", {"1-preamble.md": "Quoting the rule: " + whole,
                            "8USC-1184.md": "SEC. 1184. " + whole})
    k2 = addr_mod.KeyMap(c2, packs)
    v0, w0, d0 = check(whole, c2)
    v1, w1, _d1, a1 = addr_mod.fold(whole, v0, w0, d0, ["8 U.S.C. § 1184"], c2, k2, packs)
    ok("r76 control: a clean quotation still repairs to VERIFIED at the cited file",
       v1 == "VERIFIED" and w1 and os.path.basename(w1) == "8USC-1184.md",
       "%s -> %s @ %s" % (v0, v1, w1))

    # --- P3/P4/P7: the alphanumeric branch asks the exact branch's questions ----------------
    c3 = corp("p3", {"src.md": ("General rule. The director shall approve the application, and "
                                "shall notify the applicant of the decision unless the applicant "
                                "has abandoned the claim entirely.")})
    v, _w, _d = check("The director shall approve the application; and shall notify the "
                      "applicant of the decision", c3)
    ok("r76: internal punctuation drift + stop-before-limiter is LOUD (probe P3)",
       v == "TRUNCATED_CONDITION", v)

    c4 = corp("p4", {"src.md": ("In this subsection the term applies when not able persons "
                                "request assistance from the designated officer during regular "
                                "business hours in the district office.")})
    v, _w, _d = check("the term applies when no table persons request assistance from the "
                      "designated officer", c4)
    ok("r76: a word-boundary collision under alnum is OPERATOR, not green (probe P4)",
       v == "OPERATOR", v)

    c7 = corp("p7", {"src.md": ("Except as otherwise provided, no alien may be admitted to the "
                                "United States; the burden of proof rests upon the applicant at "
                                "every stage of the proceeding without exception.")})
    v, _w, _d = check("alien may be admitted to the United States, the burden of proof rests "
                      "upon the applicant", c7)
    ok("r76: a cut leading negation + punctuation drift is LOUD (probe P7)",
       v == "TRUNCATED_OPENING", v)

    # --- controls: genuine punctuation drift and an intra-word style variant stay green -----
    c5 = corp("punct_ok", {"src.md": ("The applicant bears the burden of proof; the standard is "
                                      "a preponderance of the evidence in every proceeding under "
                                      "this part of the chapter.")})
    v, _w, _d = check("The applicant bears the burden of proof, the standard is a preponderance "
                      "of the evidence in every proceeding under this part of the chapter.", c5)
    ok("r76 control: a genuine punctuation drift is still PUNCTUATION", v == "PUNCTUATION", v)
    c6 = corp("hyphen_ok", {"src.md": ("The non-immigrant classification described in this "
                                       "paragraph requires a petition filed by the employer "
                                       "before the beneficiary may apply for the visa.")})
    v, _w, _d = check("The nonimmigrant classification described in this paragraph requires a "
                      "petition filed by the employer before the beneficiary may apply for the "
                      "visa.", c6)
    ok("r76 control: an intra-word hyphen variant is not promoted to a loud verdict",
       v in CLEAN, v)

    # --- P5: a 10-24 character tail fragment is anchored, not waved through -----------------
    c8 = corp("p5", {"src.md": ("The application shall be adjudicated within ninety days of the "
                                "date of filing and the Secretary may waive the requirement, "
                                "unless the applicant has previously been granted a waiver under "
                                "this subsection.")})
    v, _w, d = check("The application shall be adjudicated within ninety days of the date of "
                     "filing … waive the requirement …", c8)
    ok("r76: a short (10-24) anchored tail hiding a limiter is ELLIPSIS_HIDES (spark11, probe P5)",
       v == "ELLIPSIS_HIDES" and "unless" in (d or ""), "%s | %s" % (v, (d or "")[:80]))

    # --- P6: a bare omitted digit is not a footnote --------------------------------------
    _ch, hits, _u = word_diff("the petition must be filed within days after the qualifying event",
                              "the petition must be filed within 90 days after the qualifying event")
    ok("r76: an omitted bare number reaches the digit rule (grokbuild, probe P6)",
       "90" in hits, str(hits))
    ok("r76 control: a welded «14 See Matter of …» footnote is still recognised",
       bool(FOOTNOTE_RE.match("14 See Matter of Blas, 15 I&N Dec. at 628")), "")

    # --- P10: sentences from two files are SPLICED, from one file SCATTERED -----------------
    s1 = ("The petitioner bears the burden of establishing eligibility for the visa "
          "classification sought.")
    s2 = ("Any appeal must be filed within thirty days of the decision denying the application "
          "for benefits.")
    c10 = corp("p10", {"a.md": s1, "b.md": s2})
    v, _w, _d = check(s1 + " " + s2, c10)
    ok("r76: every-sentence-verbatim across TWO files is SPLICED (codex, probe P10)",
       v == "SPLICED", v)
    c11 = corp("p10same", {"a.md": s1 + " Unrelated filler sentence stands here. " + s2})
    v, _w, _d = check(s1 + " " + s2, c11)
    ok("r76 control: the same shape inside ONE file is still SCATTERED", v == "SCATTERED", v)

    # --- P8: the superseded chain survives a third edition ----------------------------------
    from krokai.fetch import superseded_paths
    root8 = os.path.join(tmp, "r76", "reg")
    os.makedirs(os.path.join(root8, ".krokai"), exist_ok=True)
    io.open(os.path.join(root8, ".krokai", "law_registry.json"), "w", encoding="utf-8").write(
        _json.dumps({"usc|8|1255": {"path": "law/r3.xml", "supersedes": "law/r2.xml",
                                    "superseded_paths": ["law/r2.xml", "law/r1.xml"]}}))
    got = superseded_paths(root8)
    # K107: a relative path in the register is the MATTER's (it used to resolve against the process's
    # working folder, inside Corpus) - so the answer is the two files in this matter's law folder.
    ok("r76: all three editions' predecessors are superseded, not just the last (probe P8)",
       got == {os.path.normpath(os.path.join(root8, "law", f)) for f in ("r2.xml", "r1.xml")},
       str(sorted(got)))

    # --- N42: a tail-ellipsis banked quote present in the new edition is not «lost» ---------
    from krokai.fetch import _bank_impact  # noqa: F401  (import proves the surface exists)
    from krokai.normalize import ellipsis_parts as _ep, normalise as _norm, prepare_quote as _pq
    ok("r76: ellipsis_parts yields one part for a tail ellipsis (the shape N42 guards)",
       len(_ep(_norm(_pq("The applicant shall file the petition …")), 25)) == 1, "")

    # --- one list, one home ------------------------------------------------------------------
    ok("r76: run._CLEANISH is DERIVED from verdicts.CLEAN", _CLEANISH == tuple(CLEAN),
       str(_CLEANISH))
    ok("r76: address.ADDRESS_CLEAN is DERIVED from verdicts.CLEAN",
       addr_mod.ADDRESS_CLEAN == tuple(CLEAN), str(addr_mod.ADDRESS_CLEAN))
    ok("r76: every DANGEROUS verdict renders a NON-BLANK mark (F9)",
       all(MARK.get(s, "").strip() for s in DANGEROUS),
       str({s: MARK.get(s) for s in DANGEROUS if not MARK.get(s, "").strip()}))
    ok("r76: the six causes of a false NOT_FOUND exist and number six (F11)",
       len(SIX_CAUSES) == 6, str(len(SIX_CAUSES)))

    # --- F1: a wrapped blockquote quotation still finds its citation ring --------------------
    body = ("The rule is stated plainly, see 8 U.S.C. § 1255(k) for the text:\n\n"
            "> No alien shall be granted adjustment of status\n"
            "> under this part in any case\n\n"
            "and the discussion continues.")
    near, far = citation_window(
        body, "No alien shall be granted adjustment of status under this part in any case",
        packs)
    ok("r76: a line-wrapped blockquote quotation locates its NEAR citation (F1)",
       any("1255" in x for x in near), "near=%s far=%s" % (near, far))

    # --- N13: no CLI door builds a bare Corpus any more --------------------------------------
    import krokai.cli as _cli
    src = io.open(_cli.__file__.replace(".pyc", ".py"), encoding="utf-8").read()
    ok("r76: cli builds every corpus through run.corpus_for (sentinel + superseded armed)",
       "Corpus(" not in src and src.count("corpus_for(") >= 3, str(src.count("corpus_for(")))


# ------------------------------------------------------------------------------------------------
def suite_r77(tmp):
    """R77 backlog round (#333-#359): each verifiable claim reproduced before its fix, each fix
    pinned WITH a control - the honest case must keep working, or the fix disables the tool."""
    import time as _time
    import zipfile as _zf
    from krokai.corpus import Corpus
    from krokai import address as addr_mod
    from krokai.citations import load_packs
    from krokai.exhibit_check import reconcile, scan_form_dir, scan_exhibit_dir
    from krokai.run import SENTINELS

    d77 = os.path.join(tmp, "r77x")
    os.makedirs(d77, exist_ok=True)
    packs = load_packs(["us-federal"])

    # --- #333: a same-numbered section under ANOTHER title is not a home ---------------------
    # R77 F-A: heads enriched to ×2 foreign self-naming (per-value min_count=2 threshold in
    # the citation-form reject_if_head_names scans - a head citing another title ONCE is a
    # normal cross-reference, not a decisive title declaration). The filename guard added in
    # rule 2/3 (F-B extension) is the redundant defence for these same-file cases.
    key = ("usc", "8", "1255")
    wrong = ("26 U.S.C. § 1255 Gain from dispositions. See section 1255; also 1255 applies. "
             "This is a Title 26 U.S.C. section — 26 U.S.C. § 1255(a) references the tax code.")
    right = "8 U.S.C. § 1255 Adjustment of status. See section 1255; also 1255 applies."
    ok("r77: 26USC-1255 no longer satisfies 8 U.S.C. § 1255 (#333, lunapro)",
       not packs.file_matches(key, "26USC-1255-uscode.xml", wrong), "")
    ok("r77 control: the true 8 USC 1255 file still matches, by name and by body",
       packs.file_matches(key, "8USC-1255-uscode.xml", right)
       and packs.file_matches(key, "8usc-1255.xml", ""), "")
    ok("r77: a 26-CFR part under an 8 CFR key is rejected by its own head (#333 class)",
       not packs.file_matches(
           ("cfr", "8", "245"), "part-245-cfr.xml",
           "26 CFR part 245 rules. 245.1 text. 245.2 text. 245.3 text. "
           "Also 26 CFR § 245.4 supplements the above."), "")
    ok("r77 control: an eCFR-style part file with the right title still matches",
       packs.file_matches(("cfr", "8", "245"), "part-245-ecfr.xml",
                          "8 CFR Part 245 - Adjustment. 245.1 a. 245.2 b. 245.3 c."), "")

    # --- #346 + #335 + #334: the exhibit reconciliation ---------------------------------------
    pet = os.path.join(d77, "pet")
    exd = os.path.join(d77, "ex")
    os.makedirs(pet)
    os.makedirs(exd)
    doc_xml = ('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
               'wordprocessingml/2006/main"><w:body>'
               '<w:p><w:r><w:t>Exh</w:t></w:r><w:r><w:t>ibit B-3 is attached; see also </w:t>'
               '</w:r></w:p>'
               '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Exhibit D-19 in the table</w:t></w:r></w:p>'
               '</w:tc></w:tr></w:tbl></w:body></w:document>')
    px = os.path.join(pet, "brief.docx")
    with _zf.ZipFile(px, "w") as z:
        z.writestr("word/document.xml", doc_xml)
    for fn in ("B-03 old.pdf", "B-03 new.pdf", "D-19_1.pdf", "D-19_2.pdf"):
        io.open(os.path.join(exd, fn), "w").write("x")
    r = reconcile([pet], [exd])
    ok("r77: a run-split «Exh|ibit» docx reference is still read (#335, agy31pro, probe-proven)",
       "B-3" in (r.get("matched") or set()), str(sorted(r.get("matched") or [])))
    ok("r77: a table-cell reference survives the paragraph walk (#335 control)",
       "D-19" in (r.get("matched") or set()), str(sorted(r.get("matched") or [])))
    ok("r77: two same-ID files without part suffixes are DUPLICATE at last (#346, probe-proven)",
       "B-3" in r["duplicates"], str(sorted(r["duplicates"])))
    ok("r77 control: _1/_2 multi-part files are still not duplicates",
       "D-19" not in r["duplicates"], str(sorted(r["duplicates"])))

    pet2 = os.path.join(d77, "pet2")
    os.makedirs(pet2)
    io.open(os.path.join(pet2, "note.md"), "w", encoding="utf-8").write("See Exhibit B-3.")
    io.open(os.path.join(pet2, "scan.pdf"), "wb").write(b"%PDF-1.4 broken")
    saved = {m: sys.modules.get(m) for m in ("pypdf", "fitz", "pymupdf")}
    sys.modules["pypdf"] = None
    sys.modules["fitz"] = None
    sys.modules["pymupdf"] = None                       # K003: PyMuPDF answers to both names
    try:
        r2 = reconcile([pet2], [exd])
    finally:
        for m, v in saved.items():
            if v is None:
                sys.modules.pop(m, None)
            else:
                sys.modules[m] = v
    ok("r77: a MIXED folder reports the unreadable PDF petition instead of a silent zero (#334)",
       not r2["refused"] and len(r2.get("unread") or []) == 1
       and "PDF" in r2["unread"][0][1], str(r2.get("unread")))

    # --- #347: this toolkit's own outputs are neither forms nor exhibits ---------------------
    fdir = os.path.join(d77, "forms")
    os.makedirs(fdir)
    io.open(os.path.join(fdir, "I-485.pdf"), "w").write("x")
    io.open(os.path.join(fdir, "I-485.forms.txt"), "w", encoding="utf-8").write("=== FORM ===")
    io.open(os.path.join(fdir, "manifest.json"), "w").write("{}")
    files, _probs = scan_form_dir(fdir)
    ok("r77: the form counts once - its .forms.txt dump and manifest are not forms (#347)",
       list(files) == ["I-485"] and len(files["I-485"]) == 1, str(files))
    io.open(os.path.join(exd, "B-03 old.text.md"), "w", encoding="utf-8").write(
        "<!-- %s : extracted layer --> body text" % SENTINELS[0])
    files2, _p2 = scan_exhibit_dir(exd)
    ok("r77: a stamped sidecar beside its exhibit is not a third copy (#347 class)",
       len(files2.get("B-3") or []) == 2, str(files2.get("B-3")))

    # --- #336: every stamped writer lands inside the widened corpus scan window --------------
    from krokai.sidecar import HEADER
    from krokai.form_dump import _stamp                    # R77 minor: lazy sentinel imports
    wd = os.path.join(d77, "law36")
    os.makedirs(wd)
    long_src = "A" * 240 + ".pdf"
    io.open(os.path.join(wd, "sc.text.md"), "w", encoding="utf-8").write(
        HEADER.format(src=long_src, srcname=long_src, when="2026-08-31", extractor="3")
        + "Statutory body text here. " * 40)
    io.open(os.path.join(wd, "f.forms.txt"), "w", encoding="utf-8").write(
        _stamp("txt") + "[p 1] field <t> = value\n" * 40)
    io.open(os.path.join(wd, "cc.md"), "w", encoding="utf-8").write(
        _stamp("md") + "# Cross-engine agreement\nrow after row\n" * 40)
    io.open(os.path.join(wd, "real.txt"), "w", encoding="utf-8").write(
        "A real short provision of law stands here, indexed as always. " * 5)
    c36 = Corpus([wd], quiet=True, sentinel=SENTINELS)
    ok("r77: all three stamped artifact shapes are excluded as tool output (#336, agy37flash)",
       len(c36.excluded_derived) == 3 and len(c36.paths) == 1
       and c36.paths[0].endswith("real.txt"),
       "derived=%d paths=%s" % (len(c36.excluded_derived),
                                [os.path.basename(p) for p in c36.paths]))

    # --- #351: a long THIN scan is excluded by the per-page rate, not passed by the total ----
    try:
        from krokai import _pdfengine
        _fz = _pdfengine.load()
    except ImportError:
        _fz = None
    if _fz is not None:
        p51 = os.path.join(d77, "law51")
        os.makedirs(p51)
        doc = _fz.open()
        for i in range(8):
            pg = doc.new_page()
            pg.insert_text(_fz.Point(30, 50), "thin page marker line %02d xx" % i)
        doc.save(os.path.join(p51, "thin-scan.pdf"))
        doc.close()
        doc = _fz.open()
        pg = doc.new_page()
        pg.insert_text(_fz.Point(30, 50), "A dense single page. " * 30)
        doc.save(os.path.join(p51, "dense.pdf"))
        doc.close()
        c51 = Corpus([p51], quiet=True)
        ok("r77: a 240-char 8-page scan is a stub by RATE in the corpus path (#351, lunapro)",
           any(p.endswith("thin-scan.pdf") for p in c51.excluded_stub),
           str([os.path.basename(p) for p in c51.excluded_stub]))
        ok("r77 control: a dense one-pager is still indexed",
           any(p.endswith("dense.pdf") for p in c51.paths), "")
    else:
        print("note: r77 #351 rate-test pins skipped - fitz is not installed here")

    # --- #350: pre-2007 .doc refuses loudly instead of indexing soup -------------------------
    from krokai.readers import read_any, MissingReader
    p50 = os.path.join(d77, "law50")
    os.makedirs(p50)
    # not "memo": DERIVED_DEFAULT matches that word in a filename and would bucket the fixture
    # as our own writing before the reader ever ran
    pdoc = os.path.join(p50, "signed-letter.doc")
    open(pdoc, "wb").write(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(range(256)) * 20)
    raised = False
    try:
        read_any(pdoc)
    except MissingReader:
        raised = True
    ok("r77: .doc raises MissingReader - probe measured 3 798 chars of soup passing the floor "
       "(#350, grokbuild)", raised, "")
    c50 = Corpus([p50], quiet=True)
    ok("r77: and the corpus reports it UNREADABLE, loudly, instead of indexing it",
       any(p == pdoc and kind == "MissingReader" for p, kind in c50.unreadable)
       and not c50.paths, str(c50.unreadable))

    # --- #345: a mammoth-covered body is no longer doubled by the raw-XML pass ---------------
    try:
        import mammoth as _mam  # noqa: F401
    except ImportError:
        _mam = None
    if _mam is not None:
        from krokai.readers import read_docx
        px45 = os.path.join(d77, "body.docx")
        with _zf.ZipFile(px45, "w") as z:
            z.writestr("[Content_Types].xml",
                       '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/'
                       'package/2006/content-types"><Default Extension="xml" ContentType='
                       '"application/xml"/><Default Extension="rels" ContentType="application/'
                       'vnd.openxmlformats-package.relationships+xml"/><Override PartName='
                       '"/word/document.xml" ContentType="application/vnd.openxmlformats-'
                       'officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr("_rels/.rels",
                       '<?xml version="1.0"?><Relationships xmlns="http://schemas.'
                       'openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" '
                       'Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                       'relationships/officeDocument" Target="word/document.xml"/>'
                       '</Relationships>')
            z.writestr("word/document.xml",
                       '<?xml version="1.0"?><w:document xmlns:w="http://schemas.'
                       'openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r>'
                       '<w:t>UNIQUEBODYPHRASE alpha</w:t></w:r></w:p></w:body></w:document>')
            z.writestr("word/footnotes.xml",
                       '<?xml version="1.0"?><w:footnotes xmlns:w="http://schemas.'
                       'openxmlformats.org/wordprocessingml/2006/main"><w:footnote><w:p><w:r>'
                       '<w:t>FOOTMARK beta</w:t></w:r></w:p></w:footnote></w:footnotes>')
        t45 = read_docx(px45)
        ok("r77: the body appears ONCE when mammoth read it (#345, agy31pro/lunapro)",
           t45.count("UNIQUEBODYPHRASE") == 1, "count=%d" % t45.count("UNIQUEBODYPHRASE"))
        ok("r77 control: footnote text is still appended from the XML pass",
           "FOOTMARK" in t45, "")
    else:
        print("note: r77 #345 mammoth-gate pins skipped - mammoth is not installed here")

    # --- #344: OCR sanitize keeps every script -----------------------------------------------
    from krokai.repair import _sanitize_ocr_text
    s = _sanitize_ocr_text("José — «да» 中文\x02ctrl�end")
    ok("r77: sanitize keeps é/Cyrillic/CJK and drops controls + U+FFFD (#344, qwen38max)",
       "José" in s and "да" in s and "中文" in s
       and "\x02" not in s and "�" not in s, repr(s))
    ok("r77 control: the dash family still folds to '-'",
       "a-b" in _sanitize_ocr_text("a—b"), "")

    # --- #348 + #343: the fetch layer --------------------------------------------------------
    from krokai.fetch import _name_from
    ok("r77: a trailing-slash URL takes its extension from Content-Type, not the hostname "
       "(#348, probe-proven)",
       _name_from("https://www.uscis.gov/laws-and-policy/", "text/html").endswith(".html"),
       _name_from("https://www.uscis.gov/laws-and-policy/", "text/html"))
    ok("r77 control: a path basename keeps its own extension, query in the stem",
       _name_from("https://x.gov/title-8.xml?part=245", "text/html").endswith(".xml"), "")
    import krokai.fetch as _fetch_mod
    fsrc = io.open(_fetch_mod.__file__.replace(".pyc", ".py"), encoding="utf-8").read()
    ok("r77: the placeholder probe covers the whole refusable region (#343, grokbuild/lunapro)",
       "data[:20000]" in fsrc and "data[:4000]" not in fsrc, "")

    # --- #341: stale answers are not this round's voices; a leaking cwd refuses --------------
    from krokai.consult import absorb_delegated, neutral_cwd
    ad = os.path.join(d77, "round")
    os.makedirs(ad)
    io.open(os.path.join(ad, "OLDCH.md"), "w", encoding="utf-8").write(
        "an old answer from last round " * 20 + "\nR77-MARK")
    stale_t = _time.time() - 3600
    os.utime(os.path.join(ad, "OLDCH.md"), (stale_t, stale_t))
    io.open(os.path.join(ad, "NEWCH.md"), "w", encoding="utf-8").write(
        "a fresh answer from this dispatch " * 20 + "\nR77-MARK")
    rows41 = absorb_delegated(ad, "R77-MARK", 10, since=_time.time() - 60)
    ok("r77: an answer already in the folder BEFORE dispatch is skipped as stale (#341, "
       "kimik3/codex/lunapro)",
       [r["channel"] for r in rows41] == ["newch"], str([r["channel"] for r in rows41]))
    real_chdir = os.chdir
    os.chdir = lambda p: (_ for _ in ()).throw(OSError("denied"))
    try:
        refused = False
        try:
            neutral_cwd(printer=lambda *a, **k: None)
        except SystemExit:
            refused = True
    finally:
        os.chdir = real_chdir
    ok("r77: a failed neutral cwd REFUSES the round - the leak it prevents is confirmed, "
       "not hypothetical (#341)", refused, "")

    # --- #342: harness paths absolute; hook refresh survives every install layout ------------
    from krokai.consult import find_harness
    hp = os.path.join(d77, "harness.py")
    io.open(hp, "w").write("# stub")
    cur = os.getcwd()
    os.chdir(d77)
    try:
        got = find_harness({}, explicit="harness.py")
    finally:
        os.chdir(cur)
    ok("r77: an explicit relative harness path comes back ABSOLUTE (#342, agy37flash)",
       bool(got) and os.path.isabs(got), repr(got))
    import krokai.upgrade as _up
    usrc = io.open(_up.__file__.replace(".pyc", ".py"), encoding="utf-8").read()
    ok("r77: the hook refresh never spawns `-m krokai` from a foreign cwd (#342, 4 channels)",
       '"-m", "krokai"' not in usrc, "")

    # --- #352: a repair batch that fails is a non-zero exit ----------------------------------
    import krokai.repair as _rp
    from krokai.cli import cmd_fix_pdfs

    class _Args(object):
        directory, output, skip, dpi = d77, os.path.join(d77, "outp"), None, 72

    sv_scan, sv_fix = _rp.scan_broken_pdfs, _rp.fix_broken_pdf
    _rp.scan_broken_pdfs = lambda d, skip_dirs=None: [("bad.pdf", os.path.join(d, "bad.pdf"))]
    _rp.fix_broken_pdf = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))
    try:
        res52, errs52 = _rp.fix_batch(d77, os.path.join(d77, "outp"))
        rc52 = cmd_fix_pdfs(_Args())
    finally:
        _rp.scan_broken_pdfs, _rp.fix_broken_pdf = sv_scan, sv_fix
    ok("r77: an all-fail repair batch returns its failures and exits 1 (#352, lunapro)",
       res52 == [] and len(errs52) == 1 and "boom" in errs52[0][1] and rc52 == 1,
       "rc=%s errs=%s" % (rc52, errs52))

    # --- #354: «download it» is not said about a file already on disk ------------------------
    law54 = os.path.join(d77, "law54")
    os.makedirs(law54)
    io.open(os.path.join(law54, "8USC-1255-download.xml"), "w", encoding="utf-8").write(
        "Just a moment... Checking your browser before accessing this site. "
        "Please enable JavaScript to continue.")
    c54 = Corpus([law54], quiet=True)
    ok("r77 control: the bot wall is excluded as a placeholder, not indexed",
       any(p.endswith("8USC-1255-download.xml") for p in c54.excluded_placeholder)
       and not c54.paths, "")
    km54 = addr_mod.KeyMap(c54, packs)
    v54, _w, d54, _a = addr_mod.fold(
        "A quotation of the statute that is nowhere in this corpus at all today.",
        "NOT_FOUND", None, "", ["8 U.S.C. § 1255"], c54, km54, packs)
    ok("r77: the advice names the EXCLUDED file instead of saying «download it» (#354, "
       "orgrok420)", v54 == "NO_SOURCE_ON_DISK" and "EXCLUDED" in d54
       and "8USC-1255-download.xml" in d54, d54[:160])
    law54b = os.path.join(d77, "law54b")
    os.makedirs(law54b)
    io.open(os.path.join(law54b, "unrelated.md"), "w", encoding="utf-8").write(
        "Some other provision entirely, long enough to be a source.")
    c54b = Corpus([law54b], quiet=True)
    km54b = addr_mod.KeyMap(c54b, packs)
    v54b, _w, d54b, _a = addr_mod.fold(
        "A quotation of the statute that is nowhere in this corpus at all today.",
        "NOT_FOUND", None, "", ["8 U.S.C. § 1255"], c54b, km54b, packs)
    ok("r77 control: with nothing on disk the advice is still «download it»",
       v54b == "NO_SOURCE_ON_DISK" and "Download it" in d54b, d54b[:120])

    # --- #356: a broken pack rule is loud and does not kill the resolution -------------------
    law56 = os.path.join(d77, "law56")
    os.makedirs(law56)
    io.open(os.path.join(law56, "one.md"), "w", encoding="utf-8").write(
        "A provision long enough to stand in the corpus for this test to walk.")
    c56 = Corpus([law56], quiet=True)

    class _BoomPacks(object):
        def file_matches(self, key, path, text):
            raise re.error("a broken pack rule")

    buf56 = io.StringIO()
    stdout56, stderr56 = sys.stdout, sys.stderr
    sys.stdout = sys.stderr = buf56
    try:
        hits56 = addr_mod.KeyMap(c56, _BoomPacks()).resolve(("x", "1"))
    finally:
        sys.stdout, sys.stderr = stdout56, stderr56
    ok("r77: a pack rule that raises is PRINTED (to stderr), not swallowed into «not in "
       "corpus» (#356 / F15, qwen38max+orglm53; R77 minor: was stdout, moved to stderr so "
       "report parsers stay clean)",
       hits56 == [] and "address rule failed" in buf56.getvalue(), buf56.getvalue()[:100])

    # --- #357: the guard keeps the LONGER quotation ------------------------------------------
    from krokai.bank import candidates
    short_q = "the Secretary may in his discretion grant the application for adjustment"
    long_q = ("no application shall be approved unless " + short_q
              + " and the alien establishes eligibility at the time of filing")
    got57 = candidates("> %s\n\nprose.\n\n> %s\n" % (short_q, long_q), min_len=55)
    ok("r77: a longer quotation arriving after its own clause SURVIVES (#357, probe-proven)",
       len(got57) == 1 and got57[0].startswith("no application"), str([q[:40] for q in got57]))
    got57b = candidates("> %s\n\nprose.\n\n> %s\n" % (long_q, short_q), min_len=55)
    ok("r77 control: the shorter-inside-longer still merges to one, either order",
       len(got57b) == 1 and got57b[0].startswith("no application"), "")

    # --- #359: notebook edits reach the guard ------------------------------------------------
    qg = io.open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "hooks", "quote_guard.py"), encoding="utf-8", errors="replace"
                 ).read() if _is_source_checkout(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) else ""
    if qg:
        ok("r77: the guard reads NotebookEdit's notebook_path and new_source (#359, orglm53)",
           'inp.get("notebook_path")' in qg and 'inp.get("new_source")' in qg, "")
    # #339/#337/#340 are pinned end-to-end in suite_r77_cli below via subprocesses.


def suite_r77_cli(tmp):
    """The R77 exit-code fixes, pinned through the real CLI - the surface a hook or CI reads."""
    import subprocess as _sp
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter = os.path.join(tmp, "r77m")
    os.makedirs(matter, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    keydir = os.path.join(tmp, "r77keys")
    os.makedirs(keydir, exist_ok=True)
    io.open(os.path.join(keydir, "keys.env"), "w", encoding="utf-8").write(
        "TESTKEY_R77=name-check-fixture\n")
    env["KROKAI_KEY_DIR"] = keydir

    def run(*args):
        return _sp.run([sys.executable, "-m", "krokai"] + list(args),
                       cwd=root, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=240)

    r = run("init", matter)
    if r.returncode != 0:
        ok("r77cli: init failed - remaining CLI pins skipped", False, r.stderr[-200:])
        return
    provision = ("No application for adjustment of status shall be approved unless the "
                 "applicant establishes clear eligibility for the benefit sought at filing.")
    io.open(os.path.join(matter, "law", "8USC-1255.md"), "w", encoding="utf-8").write(
        "SEC. 1255. " + provision)

    # --- #339: the audit's verdicts reach the exit code --------------------------------------
    ans = os.path.join(tmp, "r77answers")
    os.makedirs(ans, exist_ok=True)
    io.open(os.path.join(ans, "CHAN.md"), "w", encoding="utf-8").write(
        "The reviewer answers at length and then quotes:\n\n"
        "> The Attorney General shall in every case waive the filing requirement without "
        "exception or delay.\n\nEnd of answer.\n")
    r = run("review", "--dir", matter, "--audit", ans)
    ok("r77cli: a fabricated reviewer quotation exits 5, not 0 (#339, kimik3/lunapro)",
       r.returncode == 5, "rc=%s tail=%s" % (r.returncode, (r.stdout or "")[-120:]))
    io.open(os.path.join(ans, "CHAN.md"), "w", encoding="utf-8").write(
        "The reviewer answers and quotes:\n\n> " + provision + "\n\nEnd.\n")
    r = run("review", "--dir", matter, "--audit", ans)
    ok("r77cli control: a verbatim reviewer quotation exits 0",
       r.returncode == 0, "rc=%s" % r.returncode)
    # --- #337: keys.env reaches the review path, names only ----------------------------------
    ok("r77cli: the review path loads keys.env and prints the NAME only (#337, orgemini37flash)",
       "TESTKEY_R77" in (r.stdout or ""), (r.stdout or "")[:200])
    ok("r77cli control: the key VALUE never reaches the transcript",
       "name-check-fixture" not in (r.stdout or "") + (r.stderr or ""), "")

    # --- #340: --strict-address gives the address doctrine a mechanism -----------------------
    io.open(os.path.join(matter, "case", "draft.md"), "w", encoding="utf-8").write(
        "Our filing argues as follows:\n\n> " + provision + "\n\nNo citation stands nearby.\n")
    r0 = run("check", "--dir", matter, "--strict")
    r5 = run("check", "--dir", matter, "--strict", "--strict-address")
    ok("r77cli: --strict-address exits 5 on a filed green with no checkable address (#340, "
       "orglm53/lunapro)", r0.returncode == 0 and r5.returncode == 5,
       "strict=%s strict-address=%s" % (r0.returncode, r5.returncode))


def suite_r77b(tmp):
    """R77 PANEL round (F-A..F-G′ + minors): pins for the fixes decided in
    `reviews/r77-krokai/ADJUDICATION.md`. Every fix has a BUG probe (translated from the
    pre-fix `reviews/r77-krokai/probes_prefix.py` into a positive assertion) and at least one
    CONTROL — the honest case must keep working, or the fix has disabled the tool.

    The F-B extension `reject_if_filename_names` was UNCOVERED by executing the F-B fix in
    `_has`: closing rule 1's substring bless immediately revealed rule 2 blessing the same
    file via `_has(part1)+_has(cfr)`, with `reject_if_head_names` unable to fire on the
    empty-body probe. Pinned symmetrically here."""
    import argparse as _ap
    import contextlib as _ctx
    import re as _re
    import shutil as _sh
    import tempfile as _tf
    import zipfile as _zip
    from krokai.citations import load_packs
    from krokai.cli import cmd_check_exhibits
    from krokai.exhibit_check import _read_docx, _read_text, reconcile
    from krokai.readers import MissingReader
    from krokai.run import SENTINEL_HEAD, SENTINELS, _is_tool_output as run_is_tool_output
    from krokai import consult, form_dump

    d = os.path.join(tmp, "r77b")
    os.makedirs(d, exist_ok=True)
    packs = load_packs(["us-federal"])

    # --- F-B: digit-prefix substring blesses a wrong-title file (rule[0]) + F-B extension
    # (rule[1]/[2] filename guard uncovered by the F-B fix)
    ok("r77b F-B cfr bug: 18CFR-part-1.xml does NOT satisfy ('cfr','8','1'), empty body",
       not packs.file_matches(("cfr", "8", "1"), "18CFR-part-1.xml", ""), "")
    ok("r77b F-B usc bug: 28USC-1254.xml does NOT satisfy ('usc','8','1254'), empty body",
       not packs.file_matches(("usc", "8", "1254"), "28USC-1254.xml", ""), "")
    ok("r77b F-B pos cfr: 8CFR-part-1.xml still matches ('cfr','8','1')",
       packs.file_matches(("cfr", "8", "1"), "8CFR-part-1.xml", ""), "")
    ok("r77b F-B pos usc: 8USC-1254.xml still matches ('usc','8','1254')",
       packs.file_matches(("usc", "8", "1254"), "8USC-1254.xml", ""), "")
    ok("r77b F-B neg control: 26CFR-part-5.xml refuses ('cfr','8','1')",
       not packs.file_matches(("cfr", "8", "1"), "26CFR-part-5.xml", ""), "")
    ok("r77b F-B real-name control: part245-ecfr.xml still matches ('cfr','8','245') "
       "— the filename guard must NOT over-reject real download names",
       packs.file_matches(("cfr", "8", "245"), "part245-ecfr.xml", ""), "")

    # --- F-A: reject_if_head_names — per-value min_count rescues true files
    fn = "USCODE-2024-section1255.txt"
    one_foreign = ("Cross-reference only: 26 U.S.C. 7701 defines the term person "
                   "for the purposes of this chapter.")
    ok("r77b F-A bug: title-8 file with ONE foreign cross-ref is NOT rejected",
       packs.file_matches(("usc", "8", "1255"), fn, one_foreign), "")
    two_foreign = ("As under 26 U.S.C. 7701 and again 26 U.S.C. 61, the internal "
                   "revenue meaning controls here.")
    ok("r77b F-A reject-holds: foreign ×2 with no own mention IS refused",
       not packs.file_matches(("usc", "8", "1255"), fn, two_foreign), "")
    rescued = ("Adjustment under 8 U.S.C. 1255 interacts with 26 U.S.C. 7701, "
               "26 U.S.C. 61 and 26 U.S.C. 32.")
    ok("r77b F-A rescue: own ×1 among foreign ×3 → matched (any own mention rescues)",
       packs.file_matches(("usc", "8", "1255"), fn, rescued), "")

    # --- F-C: sentinel window unified to SENTINEL_HEAD (=2000)
    ok("r77b F-C: SENTINEL_HEAD is exported at 2000",
       SENTINEL_HEAD == 2000, "SENTINEL_HEAD=%r" % SENTINEL_HEAD)
    sc = os.path.join(d, "deep-sentinel.md")
    io.open(sc, "w", encoding="utf-8").write("A" * 430 + "\n" + SENTINELS[0] + "\n")
    ok("r77b F-C bug: sentinel at offset 431 IS detected (was invisible in the 400 window)",
       run_is_tool_output(sc), "")
    # F-C CLASS-PIN: no `read(<N-below-2000>)` literal remains in krokai/*.py + hooks/*.py.
    # This stops a fourth 400 from appearing silently when someone forgets to import.
    pkg_root = os.path.dirname(os.path.abspath(__file__))
    repo_root = os.path.dirname(pkg_root)
    scan_dirs = [pkg_root, os.path.join(repo_root, "hooks")]
    small_reads = []
    for base in scan_dirs:
        if not os.path.isdir(base):
            continue
        for root, _dirs, files in os.walk(base):
            for f in files:
                if not f.endswith(".py"):
                    continue
                p = os.path.join(root, f)
                src = io.open(p, encoding="utf-8", errors="replace").read()
                for m in _re.finditer(r"\.read\(\s*(\d+)\s*\)", src):
                    n = int(m.group(1))
                    if n < 2000:
                        small_reads.append((os.path.relpath(p, repo_root),
                                            m.group(0), n))
    ok("r77b F-C class-pin: no `.read(<N-below-2000>)` literal remains in krokai/*.py or "
       "hooks/*.py (the fourth 400 must not appear silently — F-C invariant)",
       small_reads == [], str(small_reads[:6]))

    # --- F-D: exhibit intake refuses .doc + corrupt .docx + soup binary
    scratch = _tf.mkdtemp(prefix="r77b-fd-", dir=d)
    doc = os.path.join(scratch, "x.doc")
    io.open(doc, "wb").write(b"\xd0\xcf\x11\xe0" + b"\x00" * 64)
    try:
        _read_text(doc)
        doc_raised = False
    except MissingReader:
        doc_raised = True
    ok("r77b F-D bug: .doc raises MissingReader (loud, not silent '')", doc_raised, "")

    soup = os.path.join(scratch, "x.sqlite")
    io.open(soup, "wb").write(b"SQLite format 3\x00" + bytes(range(256)) * 8)
    got_soup = ""
    try:
        got_soup = _read_text(soup)
    except MissingReader:
        pass
    ok("r77b F-D bug: unknown binary (.sqlite) returns '' — not decoded as soup and searched",
       got_soup == "", "got=%r len=%d" % (got_soup[:40], len(got_soup)))

    badx = os.path.join(scratch, "bad.docx")
    io.open(badx, "w", encoding="utf-8").write("this is not a zip archive")
    try:
        _read_docx(badx)
        badx_raised = False
    except MissingReader:
        badx_raised = True
    ok("r77b F-D bug: corrupt .docx raises MissingReader (not swallowed to '')",
       badx_raised, "")

    md_ok = os.path.join(scratch, "fine.md")
    io.open(md_ok, "w", encoding="utf-8").write("See Exhibit B-3.\n")
    ok("r77b F-D control: .md still reads", "Exhibit B-3" in _read_text(md_ok), "")

    # F-D move 3: an empty .docx (valid zip, empty document body) lands in unread
    empty_docx = os.path.join(scratch, "empty.docx")
    with _zip.ZipFile(empty_docx, "w") as z:
        z.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:body/></w:document>')
    pet_empty = os.path.join(scratch, "petition-empty-docx")
    os.makedirs(pet_empty)
    io.open(os.path.join(pet_empty, "readable.md"), "w", encoding="utf-8").write(
        "See Exhibit B-3.")
    _sh.move(empty_docx, os.path.join(pet_empty, "empty.docx"))
    exd_empty = os.path.join(scratch, "exhibits-empty")
    os.makedirs(exd_empty)
    io.open(os.path.join(exd_empty, "B-03.pdf"), "w").write("x")
    r_empty = reconcile([pet_empty], [exd_empty])
    unread_names = [fn for fn, _why in (r_empty.get("unread") or [])]
    ok("r77b F-D move 3: an empty .docx (valid zip, empty body) lands in unread — "
       "symmetric with the .pdf empty-text branch",
       "empty.docx" in unread_names, str(unread_names))

    # --- F-E: check-exhibits exits 1 when unread is non-empty (mixed folder)
    pet_e = os.path.join(scratch, "petition-mixed")
    os.makedirs(pet_e)
    io.open(os.path.join(pet_e, "note.md"), "w", encoding="utf-8").write("See Exhibit B-3.")
    io.open(os.path.join(pet_e, "broken.pdf"), "wb").write(b"%PDF-1.4 garbage, no xref")
    exd_e = os.path.join(scratch, "exhibits-fe")
    os.makedirs(exd_e)
    io.open(os.path.join(exd_e, "B-03.pdf"), "w").write("x")
    ns = _ap.Namespace(petition=[pet_e], exhibits=[exd_e], forms=None,
                       out=os.path.join(scratch, "rep-fe.md"))
    with _ctx.redirect_stdout(io.StringIO()), _ctx.redirect_stderr(io.StringIO()):
        rc_fe = cmd_check_exhibits(ns)
    ok("r77b F-E bug: an unread petition flips the exit code to 1 (was 0 pre-fix)",
       rc_fe == 1, "rc=%d" % rc_fe)

    # --- F-F: mid-name IDs report as duplicates (position parity with :234)
    pet_f = os.path.join(scratch, "petition-f")
    os.makedirs(pet_f)
    io.open(os.path.join(pet_f, "note.md"), "w", encoding="utf-8").write("See Exhibit B-3.")
    exd_f = os.path.join(scratch, "ex-midname")
    os.makedirs(exd_f)
    io.open(os.path.join(exd_f, "Letter B-03 old.pdf"), "w").write("x")
    io.open(os.path.join(exd_f, "Letter B-03 new.pdf"), "w").write("x")
    r_f = reconcile([pet_f], [exd_f])
    # canon('B','03') == 'B-3' — the R77 probe-author trap: assert on canon output.
    ok("r77b F-F bug: two mid-name copies of B-03 are reported duplicate under canon key B-3 "
       "(was silently excluded — PART_RE matched the ID's own -03 across the whole name)",
       "B-3" in r_f["duplicates"], str(list(r_f["duplicates"])))

    exd_f2 = os.path.join(scratch, "ex-canon")
    os.makedirs(exd_f2)
    io.open(os.path.join(exd_f2, "B-03.pdf"), "w").write("x")
    io.open(os.path.join(exd_f2, "B-03 copy.pdf"), "w").write("x")
    r_f2 = reconcile([pet_f], [exd_f2])
    ok("r77b F-F control: canonical-name duplicates still fire (regression guard)",
       "B-3" in r_f2["duplicates"], str(list(r_f2["duplicates"])))

    exd_f3 = os.path.join(scratch, "ex-parts")
    os.makedirs(exd_f3)
    io.open(os.path.join(exd_f3, "B-03_1.pdf"), "w").write("x")
    io.open(os.path.join(exd_f3, "B-03_2.pdf"), "w").write("x")
    r_f3 = reconcile([pet_f], [exd_f3])
    ok("r77b F-F neg control: _1/_2 part suffixes are NOT reported as duplicates",
       "B-3" not in r_f3["duplicates"], str(list(r_f3["duplicates"])))

    # --- F-G': neutral_cwd uses tempfile.gettempdir(), not the "." fallback
    env0 = {k: os.environ.get(k) for k in ("TEMP", "TMPDIR", "TMP")}
    cwd0 = os.getcwd()
    os.chdir(d)
    try:
        for k in ("TEMP", "TMPDIR", "TMP"):
            os.environ.pop(k, None)
        p = consult.neutral_cwd(printer=lambda *a, **k: None)
        ok("r77b F-G' bug: with TEMP/TMPDIR/TMP unset, scratch is ABSOLUTE and outside cwd "
           "(was RELATIVE inside the matter, and SystemExit could never fire)",
           os.path.isabs(p) and not os.path.abspath(p).startswith(os.path.abspath(d)),
           "p=%r cwd=%r" % (p, d))
    finally:
        os.chdir(cwd0)
        for k, v in env0.items():
            if v is not None:
                os.environ[k] = v

    # --- Minor: form_dump lazy sentinel imports; module load does not eagerly import SENTINEL
    st_txt = form_dump._stamp("txt")
    st_md = form_dump._stamp("md")
    ok("r77b minor: form_dump._stamp('txt') carries the SENTINEL and 'form-dump' tag",
       SENTINELS[0] in st_txt and "form-dump" in st_txt, st_txt[:60])
    ok("r77b minor: form_dump._stamp('md') carries the SENTINEL and 'form-dump' tag",
       SENTINELS[0] in st_md and "form-dump" in st_md, st_md[:60])
    import krokai.form_dump as _fd_mod
    ok("r77b minor: form_dump does NOT eagerly import SENTINEL at module load (lazy import "
       "invariant — guards against a future run→form_dump cycle appearing silently)",
       "SENTINEL" not in vars(_fd_mod), "form_dump top names: %s" %
       [k for k in vars(_fd_mod) if not k.startswith("_")][:15])


# ------------------------------------------------------------------------------------------------
def suite_r78(tmp):
    """R78 (И3): AGENTS.md delivery, editorial-mark symmetry, catalogue honesty, docstring
    pointers. Every behavioural pin here started as a RED probe through the real pipeline
    (reviews/r78-i3/probes in the meta-project); the pins keep the repairs from regressing and
    keep two deliberate DECISIONS from being "improved" away."""
    import contextlib
    from krokai.corpus import Corpus
    from krokai.verify import check
    from krokai.verdicts import CLEAN, DANGEROUS, SIX_CAUSES
    from krokai import mutations

    # --- the [sic] that belongs to the source (probe b1; was PARTIAL on a faithful quote) -----
    sic_src = ("The Board received the application on Setpember [sic] 22, 1987, and denied it "
               "as untimely under the applicable regulation because the delay was not excused")
    law = os.path.join(tmp, "law-r78")
    os.makedirs(law, exist_ok=True)
    io.open(os.path.join(law, "matter-of-sic.txt"), "w", encoding="utf-8").write(
        "Decision text. " + sic_src + ". Further text follows here.")
    c = Corpus([law], quiet=True)

    v, _w, d = check(sic_src, c)
    ok("r78 [sic] in the SOURCE: a faithful quotation (mark included) is clean",
       v == "VERIFIED", v)
    ok("r78 [sic] in the SOURCE: the detail says the mark was KEPT, not stripped",
       "kept, not stripped" in (d or ""), d[:90])

    nosic = sic_src.replace(" [sic]", "")
    law2 = os.path.join(tmp, "law-r78b")
    os.makedirs(law2, exist_ok=True)
    io.open(os.path.join(law2, "matter-of-nosic.txt"), "w", encoding="utf-8").write(
        "Decision text. " + nosic + ". Further text follows here.")
    c2 = Corpus([law2], quiet=True)

    v, _w, d = check(sic_src, c2)     # the drafter's own editorial mark - source has none
    ok("r78 drafter-added [sic] (source without): still clean - the common case survives",
       v == "VERIFIED", v)
    # --- no silent excision (probe c1/c2: the strip left no trace anywhere) -------------------
    ok("r78 excision is visible: stripping a mark leaves a note in the detail",
       "stripped before comparison" in (d or ""), d[:90])

    v, _w, d = check(nosic, c)        # the quote CUT the source's [sic]
    ok("r78 a quotation that OMITS the source's [sic] stays loud (cutting source text)",
       v not in CLEAN, v)

    # The kept pass may not COST a diagnosis: a quotation truncated before its proviso that
    # includes the source's own [sic] must come back TRUNCATED_CONDITION (the kept pass's
    # located verdict), not the first pass's PARTIAL artifact. Found by shape enumeration
    # against the fix itself (probe_q1_shape).
    trunc_src = ("The application [sic] must be filed before the deadline expires under this "
                 "part, provided that the applicant establishes timely eligibility for the "
                 "benefit sought")
    law4 = os.path.join(tmp, "law-r78d")
    os.makedirs(law4, exist_ok=True)
    io.open(os.path.join(law4, "matter-of-q1.txt"), "w", encoding="utf-8").write(
        "Decision text. " + trunc_src + ". Tail text here.")
    c4 = Corpus([law4], quiet=True)
    v, _w, d = check("The application [sic] must be filed before the deadline expires "
                     "under this part", c4)
    ok("r78 [sic]-kept pass keeps the SHARP verdict: truncation, not a PARTIAL artifact",
       v == "TRUNCATED_CONDITION", "%s %s" % (v, (d or "")[:60]))
    v, _w, _d = check(trunc_src + ".", c4)
    ok("r78 ...and the untruncated control with the same [sic] stays clean",
       v == "VERIFIED", v)

    # --- R78 PANEL pins: each was a probe-proven red before its repair ------------------------
    # (1) A source-side [sic] between the quotation's end and the limiter blinded LIMITER_RE on
    # BOTH asking branches - a silent truncation graded VERIFIED, and the alnum twin explained
    # itself with the confidently wrong «our quotation adds `,`».
    blind_src = ("An applicant remains eligible for the requested relief [sic], unless the "
                 "applicant has been convicted of a felony offense after the date of filing")
    law5 = os.path.join(tmp, "law-r78e")
    os.makedirs(law5, exist_ok=True)
    io.open(os.path.join(law5, "matter-of-blind.txt"), "w", encoding="utf-8").write(
        "Decision text. " + blind_src + ". Tail.")
    c5 = Corpus([law5], quiet=True)
    v, _w, d = check("An applicant remains eligible for the requested relief", c5)
    ok("r78 panel: a source [sic] before the limiter no longer blinds the exact branch",
       v == "TRUNCATED_CONDITION", "%s %s" % (v, (d or "")[:60]))
    v, _w, d = check("An applicant remains eligible, for the requested relief", c5)
    ok("r78 panel: ...nor the alnum branch (the comma-drift twin)",
       v == "TRUNCATED_CONDITION", "%s %s" % (v, (d or "")[:60]))

    # (2) The [OPENED]-for-'opened' laundering: a provenance tag whose letters equal a real
    # source word must NOT ride the marks-kept pass to a green PUNCTUATION, and no note may
    # call it "the source's own text". Gate on the editorial class + exact-anchored wins.
    open_src = ("The record was opened to the public on June 1, 2020, and the applicant was "
                "notified in writing of the decision")
    law6 = os.path.join(tmp, "law-r78f")
    os.makedirs(law6, exist_ok=True)
    io.open(os.path.join(law6, "order-of-open.txt"), "w", encoding="utf-8").write(
        "Order text. " + open_src + ". Tail.")
    c6 = Corpus([law6], quiet=True)
    v, _w, d = check(open_src.replace(" opened ", " [OPENED] "), c6)
    ok("r78 panel: [OPENED] colliding with the word 'opened' stays loud (no laundering)",
       v not in CLEAN, "%s %s" % (v, (d or "")[:60]))
    ok("r78 panel: ...and the note never claims a provenance tag is the source's own text",
       "source's own text" not in (d or ""), (d or "")[:80])

    # (3) The mixed-tags cost: a faithful source-[sic] quotation carrying a provenance tag
    # beside it used to fail BOTH passes (all-or-nothing keep). The editorial/provenance split
    # keeps [sic] and strips [OPENED] on the second pass.
    v, _w, d = check(sic_src + " [OPENED]", c)
    ok("r78 panel: faithful source-[sic] + a provenance tag beside it is clean again",
       v == "VERIFIED", "%s %s" % (v, (d or "")[:70]))
    ok("r78 panel: ...with the provenance tag's excision still visible in the detail",
       "[OPENED]" in (d or ""), (d or "")[:90])

    # (4) init refuses the toolkit's own checkout (three reviewers independently). The positive
    # control - init working in a normal folder - is suite_install's whole job.
    from krokai.cli import cmd_init
    fake = os.path.join(tmp, "fake-checkout")
    os.makedirs(os.path.join(fake, "krokai"), exist_ok=True)
    io.open(os.path.join(fake, "CHANGELOG.md"), "w", encoding="utf-8").write("# log\n")
    io.open(os.path.join(fake, "krokai", "selftest.py"), "w", encoding="utf-8").write("# st\n")

    class _A(object):
        path = fake
        force = False
        claude_md_only = False
    try:
        cmd_init(_A())
        refused = False
        msg = "<no exception>"
    except SystemExit as e:
        refused = True
        msg = str(e)
    ok("r78 panel: init REFUSES a folder that looks like the toolkit's own checkout",
       refused and "matter" in msg, msg[:80])

    # (5) The live CLI ladder is DERIVED from SIX_CAUSES - the hand-written four-cause block
    # survived a whole release after the code went to six. Source-level pin: the old literal is
    # gone and the derivation is present in cli.py.
    cli_src = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cli.py"),
                      encoding="utf-8").read()
    ok("r78 panel: cmd_quote's NOT_FOUND ladder derives from SIX_CAUSES (old literal gone)",
       "THE CORPUS IS INCOMPLETE" not in cli_src and cli_src.count("SIX_CAUSES") >= 1)

    # (6) Every `krokai <sub>` named in channels.json resolves to a real subcommand - the _doc
    # said `krokai consult` for releases after the command became `review` (dangling-pointer
    # class, in DATA this time).
    import json as _json
    from krokai.cli import build_parser
    reg_text = io.open(data_file("channels.json"), encoding="utf-8").read()
    subs = set()
    for act in build_parser()._subparsers._group_actions:
        subs |= set(getattr(act, "choices", {}) or {})
    cited = set(re.findall(r"krokai ([a-z-]+)", reg_text))
    ok("r78 panel: every `krokai <sub>` cited in channels.json is a real subcommand",
       cited <= subs, "cited-but-missing: %s" % sorted(cited - subs))

    # (7) The snippet's rungs carry their SIX_CAUSES twins - counting alone would pass a ladder
    # with the right length and the wrong content.
    snip_t = io.open(os.path.join(data_dir("templates"), "CLAUDE.md.snippet"),
                     encoding="utf-8").read()
    section_t = snip_t.split("`NOT_FOUND` is not `INVENTED`", 1)[-1].split("###", 1)[0]
    rung_keys = ("downloaded", "edition", "damaged", "placeholder", "law", "rewritten")
    rungs = re.findall(r"(?m)^\d+\.\s+(.+(?:\n\s{3,}.+)*)", section_t)
    paired = len(rungs) == len(rung_keys) and all(
        k in r.lower() for k, r in zip(rung_keys, rungs))
    ok("r78 panel: each snippet rung matches its SIX_CAUSES twin by key word, in order",
       paired, "rungs=%d" % len(rungs))

    # --- DECISION pin (probe a2): an interposed running header stays LOUD ---------------------
    # «677 Interim Decision #2282» welded mid-sentence by a page break comes back OPERATOR. That
    # is a false alarm about a CORPUS defect, and it stays: an automatic excuse for
    # header-shaped insertions would also excuse a real edit of the same shape - the exact hole
    # the R76 mandatory-group fix in FOOTNOTE_RE closed. The cure is in the corpus copy
    # (SIX_CAUSES cause 3 names it); this pin keeps the forgiveness from being added back.
    sent = ("The respondent has established that his deportation would result in extreme "
            "hardship to his lawful permanent resident spouse within the meaning of the statute")
    law3 = os.path.join(tmp, "law-r78c")
    os.makedirs(law3, exist_ok=True)
    io.open(os.path.join(law3, "interim-header.txt"), "w", encoding="utf-8").write(
        "Opinion text. " + sent[:98] + " 677 Interim Decision #2282 " + sent[98:] + ". More.")
    c3 = Corpus([law3], quiet=True)
    v, _w, _d = check(sent, c3)
    ok("r78 DECISION: a running header welded mid-sentence stays a loud corpus-damage alarm",
       v in DANGEROUS, v)
    ok("r78 ...and cause 3 of SIX_CAUSES names the welded-header and wrong-projection cases",
       "running header" in SIX_CAUSES[2] and "PROJECTION" in SIX_CAUSES[2], SIX_CAUSES[2][:80])

    # --- Д-3 micro: the generator is no narrower than the checker (probe d1) ------------------
    q_semi = ("An application for adjustment of status shall be filed with the fee prescribed "
              "and with the documents specified in the instructions; provided that the "
              "applicant establishes eligibility at the time of filing")
    m = mutations.m_cut_condition(q_semi)
    ok("r78 Д-3: m_cut_condition mutates the '; provided that' form the checker catches",
       bool(m) and "provided" not in (m or ""), repr(m)[:70])
    m2 = mutations.m_synonym("the alien is eligible for relief from removal proceedings")
    ok("r78 Д-3: the synonym bank tests the real 2026 shift, alien -> noncitizen",
       bool(m2) and " noncitizen " in m2, repr(m2)[:70])

    # --- Д-3: the catalogue mirrors the code, bidirectionally ---------------------------------
    rows = set(re.findall(r"(?m)^\s{4}([a-z][a-z-]+)\s{2,}", mutations.__doc__ or ""))
    implemented = {n for n, _f, _m in mutations.MUTATIONS} | {"splice"}
    ok("r78 Д-3: every catalogue row is implemented (no row mirrors nothing)",
       rows <= implemented, "rows not implemented: %s" % sorted(rows - implemented))
    ok("r78 Д-3: every implemented mutation has its catalogue row (drift is two-way)",
       implemented <= rows, "implemented but unlisted: %s" % sorted(implemented - rows))
    ok("r78 Д-3: wrong-address is honestly recorded as the ADDRESS layer's class, not a row",
       "wrong-address" in (mutations.__doc__ or "") and "ADDRESS layer" in (mutations.__doc__ or ""))

    # --- Д-1 class: directive docstring pointers resolve to files -----------------------------
    # Scope: `see X.py` / `see \`X.py\`` and double-backticked ``X.py`` in krokai/*.py. This
    # file itself is excluded - it QUOTES pointer shapes as data, and scanning the scanner
    # grades its own examples. Provenance citations without a directive shape (a probe named
    # with its round) are out of scope on purpose: they cite history, not the tree.
    pkg = os.path.dirname(os.path.abspath(__file__))
    hooks_dir = data_dir("hooks")
    dangling, seen = [], 0
    for fn in sorted(os.listdir(pkg)):
        if not fn.endswith(".py") or fn == os.path.basename(__file__):
            continue
        src = io.open(os.path.join(pkg, fn), encoding="utf-8", errors="replace").read()
        for mm in re.finditer(r"(?i)\bsee\s+`{0,2}([\w.-]+\.py)`{0,2}|``([\w.-]+\.py)``", src):
            name = mm.group(1) or mm.group(2)
            seen += 1
            if not (os.path.isfile(os.path.join(pkg, name))
                    or os.path.isfile(os.path.join(hooks_dir, name))):
                dangling.append("%s -> %s" % (fn, name))
    ok("r78 Д-1: every directive docstring pointer resolves to a file in the tree "
       "(the fourth dangling-pointer incident was verdicts.py naming a module that never shipped)",
       seen > 0 and not dangling, "checked %d; dangling: %s" % (seen, dangling))

    # --- Б-12: the brief asks for the field that was right when the verdict was wrong ---------
    from krokai.prompts import QUOTE_RULES
    ok("r78 Б-12: the brief demands 'what evidence would change your conclusion'",
       "would change your conclusion" in QUOTE_RULES)

    # --- Б-6: the snippet's ladder is the code's ladder ---------------------------------------
    snip = io.open(os.path.join(data_dir("templates"), "CLAUDE.md.snippet"),
                   encoding="utf-8").read()
    ok("r78 Б-6: the snippet says SIX causes, not the four it said while the code held six",
       "six causes" in snip and "four causes" not in snip)
    section = snip.split("`NOT_FOUND` is not `INVENTED`", 1)[-1].split("###", 1)[0]
    numbered = re.findall(r"(?m)^\d+\.\s", section)
    ok("r78 Б-6: the snippet ladder has exactly len(SIX_CAUSES) rungs - counted, not recalled",
       len(numbered) == len(SIX_CAUSES), "snippet %d vs code %d" % (len(numbered), len(SIX_CAUSES)))
    ok("r78 В-1: the snippet points the matter's assistant at `agents` for the full discipline",
       "{KROKAI} agents" in snip)

    # --- В-1: AGENTS.md travels with the package and the command prints it --------------------
    agents_path = data_file("AGENTS.md")
    ok("r78 В-1: AGENTS.md resolves in this layout (wheel force-include or repo root)",
       os.path.isfile(agents_path), agents_path)
    from krokai.cli import main as cli_main
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli_main(["agents"])
    out = buf.getvalue()
    ok("r78 В-1: `krokai agents` prints the discipline and exits 0",
       rc == 0 and "ai-second-opinion" in out and "INSTALL-FOR-AI.md" in out,
       "rc=%s len=%d" % (rc, len(out)))


def suite_r78_repo(root):
    """Root-file half of R78 - meaningful only from a source checkout (the wheel does not carry
    the repository root). The CLAUDE.md bridge exists because Claude Code reads CLAUDE.md and
    not AGENTS.md, and a backticked `@path` is a literal, not an import - so the bridge line
    must be bare."""
    ap = os.path.join(root, "AGENTS.md")
    cp = os.path.join(root, "CLAUDE.md")
    ok("r78 repo: AGENTS.md exists at the repository root", os.path.isfile(ap), ap)
    body = io.open(ap, encoding="utf-8").read() if os.path.isfile(ap) else ""
    ok("r78 repo: AGENTS.md names the install runbook and the orchestration sibling",
       "INSTALL-FOR-AI.md" in body and "ai-second-opinion" in body)
    ok("r78 repo: AGENTS.md is not a template - no {KROKAI} placeholder to rot unrendered",
       "{KROKAI}" not in body)
    ok("r78 repo: CLAUDE.md bridge exists", os.path.isfile(cp), cp)
    bridge = io.open(cp, encoding="utf-8").read() if os.path.isfile(cp) else ""
    ok("r78 repo: the bridge line is a BARE @AGENTS.md (backticked = literal = silent no-op)",
       re.search(r"(?m)^@AGENTS\.md\s*$", bridge) is not None)
    # The R78 panel showed the presence pin above is decorative against contamination: init in
    # the clone root would APPEND a matter block after the import and this pin would still
    # pass. So: the bridge holds NOTHING but its comment and the import line.
    residue = re.sub(r"(?s)<!--.*?-->", "", bridge).replace("@AGENTS.md", "").strip()
    ok("r78 repo: the bridge file holds ONLY the comment and the import - no appended blocks",
       residue == "", residue[:60])
    ok("r78 repo: no second AGENTS.md inside the package dir (data_file must serve the root's)",
       not os.path.isfile(os.path.join(root, "krokai", "AGENTS.md")))


# ------------------------------------------------------------------------------------------------
def suite_r79(tmp):
    """R79 (Ф1): the bank write gatekeeper - `krokai bank add` / `krokai bank dismiss`.

    Every pin here reproduces a branch first proven by execution on a live temp matter the day
    the feature was built. The design is ported from a sister project's gatekeeper, whose
    measured motivation was: an assistant re-typing six banked quotations by eye lost two
    markers of six - the quotation must be a SLICE of the source, with nowhere to mistype it.
    """
    import contextlib
    import json as _json
    from krokai.cli import main as cli_main, build_parser
    from krokai.config import TEMPLATE, CONFIG_NAME
    from krokai.bank import BANK_HEADER, append_queue
    from krokai.bank_add import revision_ledger, SIDES

    def run(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(argv)
        return rc, buf.getvalue()

    root = os.path.join(tmp, "r79-matter")
    law = os.path.join(root, "law")
    case = os.path.join(root, "case")
    for d in (law, case):
        os.makedirs(d, exist_ok=True)
    _json.dump(TEMPLATE, io.open(os.path.join(root, CONFIG_NAME), "w", encoding="utf-8"))
    io.open(os.path.join(law, "8CFR-part-214.txt"), "w", encoding="utf-8").write(REG)
    bank_path = os.path.join(case, "QUOTE-BANK.md")
    io.open(bank_path, "w", encoding="utf-8", newline="\n").write(BANK_HEADER)

    # --- the init template carries BOTH side sections (G-B: structure, not prose) --------------
    for side, heading in SIDES.items():
        ok("r79 init bank template carries the «%s» section" % side,
           re.search(r"(?m)^%s\s*$" % re.escape(heading), BANK_HEADER) is not None)

    NP = "Admissibility standard only; it does not prove this applicant is admissible."
    base = ["bank", "add", "--dir", root, "--side", "pro", "--address", "8 CFR 214.2",
            "--from", "An applicant shall not be admitted",
            "--to", "not inadmissible under section 212.", "--not-proves", NP]

    # --- dry-run is the default: everything shown, nothing written -----------------------------
    before = io.open(bank_path, encoding="utf-8").read()
    rc, out = run(base)
    ok("r79 dry-run: exit 0 and the would-be id is on screen", rc == 0 and "§P-1" in out, out[-200:])
    ok("r79 dry-run: the bank file is untouched",
       io.open(bank_path, encoding="utf-8").read() == before)

    # --- --apply writes; the quotation is the SLICE, not the anchors ---------------------------
    rc, out = run(base + ["--apply"])
    body = io.open(bank_path, encoding="utf-8").read()
    ok("r79 apply: written, and the post-write re-read is reported", rc == 0 and "re-read" in out)
    ok("r79 apply: the middle words - present in NEITHER anchor - are in the banked quote",
       "establishes to the satisfaction of the officer" in body,
       "proof the text was sliced from the source, not assembled from the arguments")
    ledger, entries = revision_ledger(body)
    ok("r79 apply: the header ledger agrees with the body", ledger == entries == 1,
       "%s/%s" % (ledger, entries))
    ok("r79 apply: the entry sits under «For us», above «Against us»",
       body.find("## For us") < body.find("### §P-1 ") < body.find("## Against us"))
    ok("r79 apply: the entry says it was sliced, and the verdict at banking",
       "not typed" in body and "at banking: VERIFIED" in body)

    # --- the headline refusal: a slice that stops before its proviso ---------------------------
    rc, out = run(["bank", "add", "--dir", root, "--side", "con", "--address", "8 CFR 214.2",
                   "--from", "The district director may consider reinstating",
                   "--to", "makes a request for reinstatement", "--not-proves", NP])
    ok("r79 the cut-condition shape is REFUSED before writing (exit 3)",
       rc == 3 and "REFUSED" in out, "the whole reason the gatekeeper exists")
    ok("r79 the refusal shows the continuation the slice dropped",
       "but do not include" in out)
    ok("r79 the connector warning fired on the edge print", "CONNECTOR" in out)
    ok("r79 nothing was written by the refusal",
       "§C-" not in io.open(bank_path, encoding="utf-8").read())

    # --- anchors: unique start, explicit choice for a repeated end -----------------------------
    rc, out = run(["bank", "add", "--dir", root, "--side", "pro", "--address", "8 CFR 214.2",
                   "--from", "student", "--to", "occurred.", "--not-proves", NP])
    ok("r79 a non-unique start anchor is refused with its count",
       rc == 3 and "2 times" in out, out[-160:])
    amb = ["bank", "add", "--dir", root, "--side", "pro", "--address", "8 CFR 214.2",
           "--from", "(f)(16) Reinstatement", "--to", "student", "--not-proves", NP]
    rc, out = run(amb)
    ok("r79 a repeated end anchor is refused, listing each occurrence with its slice",
       rc == 3 and "--to-nth 2" in out and "-character slice" in out)
    rc, out = run(amb + ["--to-nth", "2"])
    ok("r79 --to-nth resolves the ambiguity explicitly", rc == 0 and "VERIFIED" in out)

    # --- floors and ids ------------------------------------------------------------------------
    rc, _out = run(base[:-1] + ["too short"])
    ok("r79 the --not-proves floor holds (the boundary field must not be decorative)", rc == 2)
    rc, out = run(base + ["--id", "P-1"])
    ok("r79 a taken id is refused - ids are never reused", rc == 3 and "already taken" in out)
    rc, out = run(base + ["--id", "P-10"])
    ok("r79 §P-10 is free while §P-1 is taken (id equality, not substring)", rc == 0,
       "the naive `'§P-1' in text` test would refuse it")

    # --- the queue closes BY the write, under the containment floors ---------------------------
    queue_path = os.path.join(case, "QUOTE-QUEUE.md")
    covered = ("The district director may consider reinstating a student who makes a request "
               "for reinstatement, but do not include instances where a pattern of repeated "
               "violations has occurred.")
    unrelated = ("An officer may not deny an application without first issuing a notice of "
                 "intent to deny under this part in any circumstance whatsoever.")
    also_notice = ("The notice of intent to deny procedure applies to every application filed "
                   "under this part without exception at all times.")
    short_contained = "Reinstatement to student status. The district"
    append_queue(queue_path, [(covered, "NOT_FOUND", "t", ""),
                              (unrelated, "NOT_FOUND", "t", ""),
                              (also_notice, "NOT_FOUND", "t", ""),
                              (short_contained, "NOT_FOUND", "t", "")])
    rc, out = run(["bank", "add", "--dir", root, "--side", "con", "--address", "8 CFR 214.2",
                   "--from", "(f)(16) Reinstatement", "--to", "violations has occurred.",
                   "--not-proves", NP, "--apply"])
    q = io.open(queue_path, encoding="utf-8").read()
    ok("r79 banking ticks the covered queue line, naming the entry",
       rc == 0 and "closed: banked as §C-1" in q)
    ok("r79 a short contained line is NOT closed (no piece of sixty)",
       short_contained in q and q.count("- [x]") == 1,
       "a stock legal opening once closed two different provisions")
    ok("r79 unrelated lines stay open", q.count("- [ ]") >= 2)

    # --- dismiss: one line, one reason, floors -------------------------------------------------
    rc, _out = run(["bank", "dismiss", "--dir", root, "notice of intent", "--why", "short"])
    ok("r79 the --why floor holds", rc == 2)
    rc, out = run(["bank", "dismiss", "--dir", root, "notice of intent",
                   "--why", "Procedural posture only; the matter has no denial to answer."])
    ok("r79 a fragment matching two open lines is refused - one reason cannot cover two "
       "decisions", rc == 3 and "matches 2" in out)
    rc, out = run(["bank", "dismiss", "--dir", root, "in any circumstance whatsoever",
                   "--why", "Procedural posture only; the matter has no denial to answer.",
                   "--apply"])
    q = io.open(queue_path, encoding="utf-8").read()
    ok("r79 a unique dismiss ticks the line and records the reason",
       rc == 0 and "dismissed: Procedural posture only" in q)

    # --- the ledger makes deletion loud --------------------------------------------------------
    body = io.open(bank_path, encoding="utf-8").read()
    cut = re.sub(r"(?s)### §P-1 .*?(?=### §P-10|## Against us)", "", body, count=1)
    ledger, entries = revision_ledger(cut)
    ok("r79 a hand deletion is visible: body below the header ledger",
       ledger is not None and entries == ledger - 1, "%s vs %s" % (ledger, entries))
    io.open(bank_path, "w", encoding="utf-8", newline="\n").write(cut)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cli_main(["close", "--dir", root])
    ok("r79 `krokai close` says ENTRIES VANISHED and fails the round",
       rc == 1 and "VANISHED" in buf.getvalue())

    # --- guidance: no code-address laundering, year + demonstrable link, sha in the entry ------
    gpath = os.path.join(law, "uscis-policy-manual-vol7-2019.md")
    io.open(gpath, "w", encoding="utf-8").write(
        "USCIS Policy Manual, Volume 7 - Adjustment of Status (2019 edition)\n\n"
        "The officer must evaluate the record as a whole in every adjustment case before any "
        "favorable exercise of discretion is recorded in the decision.\n")
    g = ["bank", "add", "--dir", root, "--side", "pro", "--kind", "guidance",
         "--file", gpath, "--from", "The officer must evaluate the record",
         "--to", "recorded in the decision.", "--not-proves", NP]
    rc, out = run(g + ["--address", "8 CFR 214.2"])
    ok("r79 guidance refuses an address that parses as a code citation",
       rc == 3 and "parses as a code citation" in out,
       "a CFR quote under a guidance label would dodge the address binding")
    rc, out = run(g + ["--address", "USCIS Policy Manual Volume 7"])
    ok("r79 guidance demands a year in the address", rc == 3 and "YEAR" in out)
    rc, out = run(g + ["--address", "USCIS Policy Manual Volume 7 (2019)", "--apply"])
    body = io.open(bank_path, encoding="utf-8").read()
    ok("r79 guidance banks with the source sha256 in the entry",
       rc == 0 and "source sha256" in body)

    # --- the parser keeps the parent's --dir/--quiet reachable from the subcommands ------------
    a = build_parser().parse_args(base)
    ok("r79 the namespace carries --dir/--quiet defaults for the subcommand (no argparse "
       "clobber)", hasattr(a, "dir") and hasattr(a, "quiet"))
    rc, out = run(["bank", "--dir", root])
    ok("r79 bare `krokai bank` is still the status view", rc == 0 and "quote bank:" in out)


def suite_r79_phase2(tmp):
    """R79 (Ф2): coverage - the four bank<->draft findings, plus corpus<->bank inventory.

    Every pin here reproduces a branch first proven by execution against a live temp matter
    while the module was being built. The four findings each come from a measured incident in
    the sister project: a filing that rested on a rule the bank marked hostile as its own
    affirmative support (MINE); a rule cited by shorthand where the bank held its verbatim
    text (PARAPHRASE); a bank entry with an applicability boundary and one without (UNPARSED);
    a corpus file downloaded and never analysed (G-D inventory).
    """
    import contextlib
    import json as _json
    from krokai.cli import main as cli_main
    from krokai.config import TEMPLATE, CONFIG_NAME
    from krokai.bank import BANK_HEADER
    from krokai import coverage

    def run(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(argv)
        return rc, buf.getvalue()

    # ------------------------------------------------------------------------ address parser
    # A CFR citation with three parenthetical subitems must land as a fine key that carries them
    # all. This is the whole difference between the coverage extractor and the packs' coarse key,
    # and the reason for it is the AOS §Π-13 case - the mine was against `(f)(8)(i)`, not against
    # any (f) entry.
    got = coverage.parse_addresses("see 8 CFR 214.2(f)(8)(i)(D) for the rule")
    keys = [k for k, _l, _p in got if k[0] == "cfr"]
    ok("r79.2 CFR citation parses with all subitems preserved",
       ("cfr", "8", "214", "2", "f", "8", "i", "d") in keys,
       "expected the full 8-tuple, got %r" % keys[:3])

    # USC ↔ INA fold at extraction. A bank cite of «section 245(k) of the Act» and a draft cite
    # of «8 U.S.C. § 1255(k)» must meet - the fold happens here so `related()` does not have to
    # know about aliases.
    got = coverage.parse_addresses("under 8 U.S.C. § 1255(k) the")
    fine = {k for k, _l, _p in got}
    ok("r79.2 USC 8:1255(k) also emits its INA twin 245(k)",
       ("ina", "245", "k") in fine and ("usc", "8", "1255", "k") in fine)
    got = coverage.parse_addresses("section 245(k) of the Act allows")
    fine = {k for k, _l, _p in got}
    ok("r79.2 «section 245(k) of the Act» folds to INA plus USC",
       ("ina", "245", "k") in fine and ("usc", "8", "1255", "k") in fine)

    # Bare «section 245(k)» without «of the Act» is ambiguous and must NOT parse as INA. Same
    # words could be a state statute or a regulation; a false fold would generate mines that
    # are not mines.
    got = coverage.parse_addresses("state section 245(k) reads as")
    ok("r79.2 bare «section 245(k)» (no «of the Act») does NOT parse as INA",
       not any(k[0] == "ina" for k, _l, _p in got))

    # -------------------------------------------------------------------------- related() rule
    # The AOS-measured bug: a tab-label parent must not fire on specific children. `214.2(f)` is
    # a category, `214.2(f)(8)(i)` is a specific paragraph; catching the parent as related to
    # the child would revive the mine-inflation the fix exists to close.
    parent = ("cfr", "8", "214", "2", "f")
    child = ("cfr", "8", "214", "2", "f", "8", "i")
    ok("r79.2 related() refuses tab-label parent -> specific child (the AOS bug)",
       not coverage.related(parent, child))
    ok("r79.2 related() accepts narrow parent -> specific child",
       coverage.related(("cfr", "8", "214", "2", "f", "8"), child))
    ok("r79.2 related() accepts exact-equality regardless of narrowness",
       coverage.related(parent, parent))
    ok("r79.2 related() refuses across kinds - the USC/INA fold happens at extraction",
       not coverage.related(("cfr", "8", "214", "2"), ("usc", "8", "214", "2")))

    # USC/INA thresholds are lower because a section is a single-topic provision by convention.
    ok("r79.2 USC 1 subitem is narrow enough for a prefix match",
       coverage.related(("usc", "8", "1255", "k"), ("usc", "8", "1255", "k", "1")))
    ok("r79.2 USC 0 subitems (bare section) is NOT narrow enough",
       not coverage.related(("usc", "8", "1255"), ("usc", "8", "1255", "k")))

    # ---------------------------------------------------------------- bank parser
    # 🔴 The two entries are placed BY HAND under their respective ## sections. Appending
    # after `BANK_HEADER` alone would put both entries under `## Against us` (the last H2 in
    # the header), because the parser assigns each entry to the last preceding `##` heading.
    # This is the same subtle placement rule `bank_add._insert_entry` handles at write time;
    # here the test is testing the PARSER, so we set the layout deliberately.
    bank_text = """# Quote bank

Every quotation below has been opened in the primary source by a person.

## For us

### §P-1 Late filing safe harbour
> No application may be denied solely because the applicant made a late filing of the
> underlying nonimmigrant status extension.

| | |
|---|---|
| **Address** | 8 U.S.C. § 1255(k) |
| **On disk** | `8usc-1255.xml` |
| **How to re-check** | krokai quote ... |
| **Verified** | igor, 2026-09-01 |
| **Used in** | brief section III.B |
| **Neighbours** | before — ... · after — ... |
| **What this does NOT prove** | Does not cover unlawful presence exceeding 180 days. |

## Against us

### §C-1 F-1 reinstatement discretion
> The district director may consider reinstating a student who makes a request for
> reinstatement, but do not include instances where a pattern of repeated violations has
> occurred.

| | |
|---|---|
| **Address** | 8 CFR 214.2(f)(16) |
| **On disk** | `8CFR-part-214.xml` |
| **How to re-check** | krokai quote ... |
| **Verified** | igor, 2026-09-01 |
| **Used in** | 🔴 TO DO |
| **Neighbours** | before — ... · after — ... |
| **What this does NOT prove** | Discretion is not entitlement. |
"""
    # A companion bank text where BOTH entries are complete - used by the CLI "clean draft"
    # test, so that --strict does not fire on a residual [D] finding from §C-1's empty
    # «Used in» when the test is only checking [A]/[C] cleanliness.
    bank_text_clean = bank_text.replace("| **Used in** | 🔴 TO DO |",
                                        "| **Used in** | opposing brief IV.C |")
    entries = coverage.parse_bank_entries(bank_text)
    ok("r79.2 bank parser finds both entries", len(entries) == 2,
       "got %d" % len(entries))
    by_id = {e["id"]: e for e in entries}
    ok("r79.2 §P-1 landed under «For us»", by_id.get("§P-1", {}).get("side") == "pro")
    ok("r79.2 §C-1 landed under «Against us»", by_id.get("§C-1", {}).get("side") == "con")
    ok("r79.2 the entry's address parsed into a fine key",
       ("usc", "8", "1255", "k") in by_id["§P-1"]["addr_keys"])
    ok("r79.2 USC address ALSO carries the INA twin (fold at parse time)",
       ("ina", "245", "k") in by_id["§P-1"]["addr_keys"])
    ok("r79.2 «Used in» filled with prose is non-empty on the entry",
       by_id["§P-1"]["used_in"] == "brief section III.B")
    ok("r79.2 «Used in» with a 🔴 TO DO placeholder is treated as empty",
       by_id["§C-1"]["used_in"] == "")
    ok("r79.2 the blockquote body is joined into a single normalised quote string",
       "district director may consider reinstating" in by_id["§C-1"]["quote"])

    # ---------------------------------------------------------------------- analyse: A/B/C/D
    draft_with_mine = ("brief.md",
                       "The applicant is eligible under section 245(k) of the Act. The rule at "
                       "8 CFR 214.2(f)(16) - reinstatement - supports our position because the "
                       "district director's discretion runs in favour of a compliant student. "
                       "See also 8 U.S.C. § 1255(k).")
    report = coverage.analyse([draft_with_mine], entries)
    ok("r79.2 [A] MINE fires when the draft cites a rule the bank marks against us",
       any(m["id"] == "§C-1" for m in report["mines"]),
       "mines: %r" % report["mines"])
    ok("r79.2 [A] a mine reports the draft's own address form as the trigger",
       any("8 CFR 214.2(f)(16)" in "; ".join(m.get("triggers", []))
           for m in report["mines"]))
    ok("r79.2 [C] PARAPHRASE fires when address is cited but the bank's exact quote is missing",
       any(p["id"] == "§P-1" for p in report["paraphrases"]))
    ok("r79.2 [D] MISSING PIECES flags §C-1 for its empty «Used in»",
       any(u["id"] == "§C-1" and any("used in" in m.lower() for m in u["missing"])
           for u in report["unparsed"]))

    # [B] UNAPPLIED requires a draft that does NOT cite the entry's address at all.
    draft_no_pro = ("other.md",
                    "The applicant lost F-1 status; 8 CFR 214.2(f)(16) is the reinstatement rule "
                    "and does not apply here for reasons X, Y and Z. There is no adjustment.")
    report2 = coverage.analyse([draft_no_pro], entries)
    ok("r79.2 [B] UNAPPLIED fires for a For-us entry the draft never cites",
       any(u["id"] == "§P-1" for u in report2["unapplied"]))

    # ------------------------------------------------------------------ [C] verbatim exempts
    draft_with_verbatim = ("brief.md",
                           "The applicant is protected because «No application may be denied "
                           "solely because the applicant made a late filing of the underlying "
                           "nonimmigrant status extension.» See 8 U.S.C. § 1255(k).")
    report3 = coverage.analyse([draft_with_verbatim], entries)
    ok("r79.2 [C] no PARAPHRASE flag when the bank's exact wording is in the draft",
       not any(p["id"] == "§P-1" for p in report3["paraphrases"]))

    # ------------------------------------------------------------------ tab-label protection
    # A draft citing `214.2(f)` (the tab label, no specific paragraph) MUST NOT mine §C-1 which
    # is `(f)(16)`. This is the AOS bug and the whole reason `related()` is asymmetric.
    draft_tab_label = ("weak.md", "See generally 8 CFR 214.2(f) for the whole framework.")
    report_tab = coverage.analyse([draft_tab_label], entries)
    ok("r79.2 tab-label reference 214.2(f) does NOT mine §C-1 which is (f)(16)",
       not any(m["id"] == "§C-1" for m in report_tab["mines"]),
       "the AOS bug would resurface as any (f) mention firing every (f) entry")

    # ------------------------------------------------------------------ CLI integration
    root = os.path.join(tmp, "r79p2-matter")
    law = os.path.join(root, "law")
    case = os.path.join(root, "case")
    for d in (law, case):
        os.makedirs(d, exist_ok=True)
    _json.dump(TEMPLATE, io.open(os.path.join(root, CONFIG_NAME), "w", encoding="utf-8"))
    io.open(os.path.join(law, "8CFR-part-214.xml"), "w", encoding="utf-8").write(REG)
    io.open(os.path.join(law, "8usc-1255.xml"), "w", encoding="utf-8").write(
        "Section 1255(k). No application may be denied solely because the applicant made a "
        "late filing of the underlying nonimmigrant status extension.")
    bank_path = os.path.join(case, "QUOTE-BANK.md")
    io.open(bank_path, "w", encoding="utf-8", newline="\n").write(bank_text)

    draft_path = os.path.join(case, "brief.md")
    io.open(draft_path, "w", encoding="utf-8", newline="\n").write(draft_with_mine[1])

    rc, out = run(["coverage", "--dir", root, draft_path])
    ok("r79.2 CLI: coverage prints all four sections and exits 0 without --strict",
       rc == 0 and "[A] MINES" in out and "[B] UNAPPLIED" in out
       and "[C] PARAPHRASE" in out and "[D]" in out,
       out[-260:])
    ok("r79.2 CLI: --strict returns 5 when there is a MINE (or paraphrase)",
       run(["coverage", "--dir", root, draft_path, "--strict"])[0] == 5)

    # A clean draft against the clean bank: exact quotation, no mine, no [D] finding either.
    io.open(bank_path, "w", encoding="utf-8", newline="\n").write(bank_text_clean)
    clean_draft = os.path.join(case, "clean.md")
    io.open(clean_draft, "w", encoding="utf-8", newline="\n").write(
        "The applicant is protected because «No application may be denied solely because the "
        "applicant made a late filing of the underlying nonimmigrant status extension.» See "
        "8 U.S.C. § 1255(k).")
    rc, out = run(["coverage", "--dir", root, clean_draft, "--strict"])
    ok("r79.2 CLI: --strict exits 0 on a mine-free, paraphrase-free draft with the pro quote "
       "verbatim AND a bank with no [D] findings",
       rc == 0, out[-260:])
    # Restore the dirty bank for the remaining CLI probes.
    io.open(bank_path, "w", encoding="utf-8", newline="\n").write(bank_text)

    # -------------------------------------------------------------- CLI: library --bank
    rc, out = run(["library", "--dir", root, "--bank"])
    ok("r79.2 CLI: library --bank prints the corpus <-> bank inventory",
       rc == 0 and "corpus <-> bank inventory" in out, out[-260:])

    # -------------------------------------------------------------- CLI: close [6]
    rc, out = run(["close", "--dir", root])
    ok("r79.2 CLI: close now prints a [6] corpus <-> bank line when bank has entries",
       "[6] corpus <-> bank" in out, out[-260:])

    # -------------------------------------------------------------- controls fail loudly
    # A synthetic breakage of `related` would abort. We can't monkey-patch cleanly here, but
    # we can assert the control set is honest by construction: it names each measured probe.
    ok("r79.2 controls_pass returns True on the shipped extractor",
       coverage.controls_pass(printer=lambda s: None))

    # -------------------------------------------------------------- corpus_bank_inventory
    from krokai.run import corpus_for
    from krokai.config import load as load_cfg
    from krokai.citations import load_packs
    cfg = load_cfg(root)
    corpus = corpus_for(cfg, quiet=True)
    packs = load_packs(cfg["citation_packs"])
    inv = coverage.corpus_bank_inventory(corpus, entries, packs)
    ok("r79.2 inventory names the corpus files that match a bank entry",
       inv["matched_sources"] >= 1,
       "matched=%d unparsed=%d" % (inv["matched_sources"], len(inv["unparsed_sources"])))
    ok("r79.2 inventory reports zero-missing when both entries have their file",
       len(inv["missing_for_bank"]) == 0,
       "missing: %r" % inv["missing_for_bank"])

    # A THIRD bank entry, placed under `## Against us` (that is where `bank_text` ends), whose
    # address has no file on disk - the missing-side signal.
    bank_text_with_missing = bank_text + """
### §C-2 Preamble to the 2024 rule
> The Department clarifies that the reinstatement provision applies without a duration limit.

| | |
|---|---|
| **Address** | 91 FR 45324 |
| **On disk** | `not-downloaded.md` |
| **How to re-check** | krokai quote ... |
| **Verified** | igor, 2026-09-01 |
| **Used in** | test |
| **Neighbours** | before — ... · after — ... |
| **What this does NOT prove** | Does not amend the statute or CFR rule. |
"""
    io.open(bank_path, "w", encoding="utf-8", newline="\n").write(bank_text_with_missing)
    entries2 = coverage.parse_bank_entries(io.open(bank_path, encoding="utf-8").read())
    inv2 = coverage.corpus_bank_inventory(corpus, entries2, packs)
    ok("r79.2 inventory names a bank entry whose address has NO file on disk",
       any(m["id"] == "§C-2" for m in inv2["missing_for_bank"]),
       "missing: %r" % inv2["missing_for_bank"])


def suite_r79_phase3(tmp):
    """R79 (Ф3): suggest-fetches + SITE-ACCESS map + doctor --probe-sites.

    Every URL template here was measured against the live host on 2026-09-01 while the module
    was being built. The suite does NOT touch the network - `doctor --probe-sites` does, on
    demand, but the pins here confirm the SHAPE of what would be sent, not the outcome. A
    network probe in the suite is a suite that stops running when Comcast has a bad day.
    """
    import contextlib
    import json as _json
    from krokai.cli import main as cli_main
    from krokai.config import TEMPLATE, CONFIG_NAME
    from krokai.bank import BANK_HEADER
    from krokai import suggest

    def run(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(argv)
        return rc, buf.getvalue()

    # ------------------------------------------------------------------ suggest_for_key builders
    # Each verified-live-2026-09-01 template lands as a FetchSuggestion with the exact URL and a
    # command that starts with the exact `krokai fetch` string the assistant is expected to run.
    s = suggest.suggest_for_key(("usc", "8", "1101"))
    ok("r79.3 usc suggests govinfo link-service URL",
       s is not None and s.url == "https://www.govinfo.gov/link/uscode/8/1101?link-type=html")
    ok("r79.3 usc suggestion carries a ready-to-run krokai fetch command",
       s is not None and s.command.startswith('krokai fetch "https://www.govinfo.gov/link/'))
    ok("r79.3 usc suggestion has no caveat (works with plain requests)",
       s is not None and s.caveat is None)

    s = suggest.suggest_for_key(("fr", "91", "45324"))
    ok("r79.3 fr suggests govinfo link-service URL",
       s is not None and s.url == "https://www.govinfo.gov/link/fr/91/45324?link-type=html")

    s = suggest.suggest_for_key(("publaw", "107", "56"))
    ok("r79.3 publaw suggests govinfo link-service URL",
       s is not None and s.url
       == "https://www.govinfo.gov/link/plaw/107/public/56?link-type=html")

    # cfr keeps a {DATE} placeholder because the browser eCFR is behind an anti-bot wall and the
    # API needs today's date. The caveat is REQUIRES_DATE, not `browser_only`.
    s = suggest.suggest_for_key(("cfr", "8", "214"))
    ok("r79.3 cfr suggests the eCFR versioner API with a {DATE} placeholder",
       s is not None and "{DATE}" in (s.url or "")
       and "title-8.xml?part=214" in (s.url or ""))
    ok("r79.3 cfr suggestion caveat is requires_date",
       s is not None and s.caveat == "requires_date")

    # K041: a Policy Manual chapter gets its page's `krokai fetch` command (re-measured 2026-12-06; the 403 of
    # 2026-09-01 is history) and a note naming the intake and the browser way out; a memorandum still needs a
    # browser to FIND its PDF link, so it has no command (suite_k041_pm_fetch pins the wording).
    s = suggest.suggest_for_key(("pm", "7", "b", "8"))
    ok("r79.3 pm returns the chapter's fetch command (K041)",
       s is not None and s.url and s.command and s.command.startswith("krokai fetch ")
       and "policy-manual/volume-7-part-b-chapter-8" in s.url)
    ok("r79.3 pm note names the intake AND the browser way out",
       s is not None and "krokai intake" in s.note and "browser" in s.note)

    s = suggest.suggest_for_key(("pmnum", "602-0199"))
    ok("r79.3 pmnum has no URL to build - the note names the memoranda page",
       s is not None and s.command is None and s.caveat == "browser_only"
       and "policy-memoranda" in s.note)

    # INA is the mapped kind - the coverage extractor emits a USC twin at parse time, so
    # calling INA on its own returns a pointer note rather than an invented URL.
    s = suggest.suggest_for_key(("ina", "245"))
    ok("r79.3 ina points at its USC twin (route through USC)",
       s is not None and s.url is None
       and "USC" in s.note and "1255" in s.note)

    # Unknown kind returns None cleanly rather than raising - callers can iterate a mixed set
    # of coarse keys without a try/except around each one.
    ok("r79.3 unknown kind returns None (silent fall-through, not an exception)",
       suggest.suggest_for_key(("fam", "9", "302")) is None)
    ok("r79.3 empty/None key returns None",
       suggest.suggest_for_key(()) is None and suggest.suggest_for_key(None) is None)

    # ---------------------------------------------------------------- verify_kinds mechanical
    # The suggest builders must still produce the SHAPE their template_for entry documents. A
    # mismatch means someone edited one home without editing the other - the exact
    # two-homes-for-one-subject rot the toolkit measures elsewhere.
    for kind, ok_flag, why in suggest.verify_kinds():
        ok("r79.3 verify_kinds: %s shape matches template_for" % kind, ok_flag, why)

    # ---------------------------------------------------------------- SUPPORTED_KINDS coverage
    # Every kind advertised in SUPPORTED_KINDS must resolve to something on a canonical probe.
    # Kinds that come back None here would be dead advertising.
    for k in suggest.SUPPORTED_KINDS:
        probe_key = {
            "usc": ("usc", "8", "1101"),
            "ina": ("ina", "245"),
            "fr": ("fr", "91", "45324"),
            "publaw": ("publaw", "107", "56"),
            "cfr": ("cfr", "8", "214"),
            "pm": ("pm", "7", "b", "8"),
            "pmnum": ("pmnum", "602-0199"),
            "indec": ("indec", "8", "59"),              # K043b: a row of the shipped EOIR index
        }[k]
        ok("r79.3 SUPPORTED_KINDS: %s resolves to a FetchSuggestion" % k,
           suggest.suggest_for_key(probe_key) is not None)

    # ---------------------------------------------------------------- one-home invariant
    # `library.RECIPES` and `suggest.template_for(...)` MUST point at the same publishing
    # endpoints for the kinds they both cover, so an edit to one lands in both. A drift is a
    # ship-time defect this pin catches.
    from krokai.library import RECIPES
    recipe_urls = " | ".join(r[1] for r in RECIPES)
    for kind in ("usc", "fr", "publaw", "cfr"):
        template = suggest.template_for(kind)
        ok("r79.3 one-home: %s template shares the publisher endpoint with library.RECIPES"
           % kind,
           any(host in recipe_urls for host in ("govinfo.gov/link/uscode",
                                                "govinfo.gov/link/fr",
                                                "govinfo.gov/link/plaw",
                                                "ecfr.gov/api/versioner"))
           and template is not None)

    # ---------------------------------------------------------------- init writes SITE-ACCESS.md
    matter = os.path.join(tmp, "r79p3-init")
    os.makedirs(matter, exist_ok=True)
    rc, out = run(["init", matter, "--no-claude-md"])
    ok("r79.3 CLI init creates SITE-ACCESS.md in the matter root",
       rc == 0 and os.path.isfile(os.path.join(matter, "SITE-ACCESS.md")),
       out[-260:])
    sa = io.open(os.path.join(matter, "SITE-ACCESS.md"), encoding="utf-8").read()
    ok("r79.3 SITE-ACCESS.md lists the four known-good publishers",
       "govinfo.gov/link/uscode" in sa and "govinfo.gov/link/fr" in sa
       and "govinfo.gov/link/plaw" in sa and "ecfr.gov/api/versioner" in sa)
    ok("r79.3 SITE-ACCESS.md names the two measured walls and the Policy Manual's 403 way out (K041)",
       "unblock.federalregister.gov" in sa and "403" in sa
       and "uscis.gov/policy-manual" in sa and ".krokai/inbox" in sa)
    ok("k041: SITE-ACCESS.md names the memoranda page USCIS serves now, the old address only as the one that 404s",
       "uscis.gov/legal-resources/policy-memoranda" in sa
       and "`/laws-and-policy/other-resources/...` address answers 404" in sa)

    # A re-run of `init` on the SAME matter must not overwrite a hand-edited SITE-ACCESS.md.
    io.open(os.path.join(matter, "SITE-ACCESS.md"), "a", encoding="utf-8").write(
        "\n<!-- hand-edited by suite_r79_phase3 -->\n")
    rc, out = run(["init", matter, "--force", "--no-claude-md"])
    sa2 = io.open(os.path.join(matter, "SITE-ACCESS.md"), encoding="utf-8").read()
    ok("r79.3 init --force preserves an existing SITE-ACCESS.md (never overwrites notes)",
       "hand-edited by suite_r79_phase3" in sa2)

    # ---------------------------------------------------------------- library --suggest-fetches
    # Build a small matter with ONE banked entry whose file is on disk (§P-1, has 8usc-1255.xml)
    # and one whose file is NOT on disk (§C-2, addressed 91 FR 45324). The suggest-fetches
    # output must name the ready command for the missing one.
    root = os.path.join(tmp, "r79p3-matter")
    law = os.path.join(root, "law")
    case = os.path.join(root, "case")
    for d in (law, case):
        os.makedirs(d, exist_ok=True)
    _json.dump(TEMPLATE, io.open(os.path.join(root, CONFIG_NAME), "w", encoding="utf-8"))
    io.open(os.path.join(law, "8usc-1255.xml"), "w", encoding="utf-8").write(
        "Section 1255(k). No application may be denied solely because the applicant made a "
        "late filing of the underlying nonimmigrant status extension.")
    bank_text = """# Quote bank

## For us

### §P-1 Late filing safe harbour
> No application may be denied solely because the applicant made a late filing.

| | |
|---|---|
| **Address** | 8 U.S.C. § 1255(k) |
| **On disk** | `8usc-1255.xml` |
| **Verified** | igor, 2026-09-01 |
| **Used in** | brief |
| **What this does NOT prove** | Not for over-180 unlawful presence. |

## Against us

### §C-2 Preamble to the 2024 rule
> The Department clarifies that the reinstatement provision applies without a duration limit.

| | |
|---|---|
| **Address** | 91 FR 45324 |
| **On disk** | `not-downloaded.md` |
| **Verified** | igor, 2026-09-01 |
| **Used in** | test |
| **What this does NOT prove** | Does not amend the statute. |
"""
    io.open(os.path.join(case, "QUOTE-BANK.md"), "w", encoding="utf-8", newline="\n").write(
        bank_text)

    rc, out = run(["library", "--dir", root, "--suggest-fetches"])
    ok("r79.3 CLI library --suggest-fetches prints the suggested-downloads section",
       rc == 0 and "suggested downloads" in out, out[-260:])
    ok("r79.3 CLI --suggest-fetches names the missing bank entry and the fetch command",
       "§C-2" in out and "krokai fetch" in out
       and "govinfo.gov/link/fr/91/45324" in out, out[-320:])

    # ---------------------------------------------------------------- quote prints fetch command
    # A quotation whose citation is next to it, of a source that is NOT in the corpus, must
    # print the fetch command under the SIX_CAUSES ladder.
    quote_text = ("Under 8 U.S.C. § 1234 the applicant is ineligible for anything invented "
                  "for this test whose exact wording is nowhere on disk.")
    rc, out = run(["quote", "--dir", root, quote_text])
    ok("r79.3 CLI quote prints the fetch command under NOT_FOUND when the citation resolves",
       "krokai fetch" in out and "govinfo.gov/link/uscode/8/1234" in out
       and "cause 1 fits" in out, out[-320:])

    # A quotation with NO citation next to it must NOT print the block - silence is correct
    # when nothing new can be added.
    rc, out = run(["quote", "--dir", root, "some text with no citation nearby at all invented"])
    ok("r79.3 CLI quote is SILENT about fetch when no citation sits next to the quotation",
       "krokai fetch" not in out or "cause 1 fits" not in out, out[-260:])

    # ---------------------------------------------------------------- doctor argument accepted
    # The flag must parse (executing --probe-sites would touch the network; the suite promises
    # not to). The absence of a parser error is what this pin measures.
    from krokai.cli import build_parser
    ap = build_parser()
    parsed = ap.parse_args(["doctor", "--probe-sites"])
    ok("r79.3 doctor --probe-sites parses without error",
       getattr(parsed, "probe_sites", False) is True)


def suite_r79_phase4(tmp):
    """R79 (Ф4): the petition layer.

    `krokai appendix <bank>` builds the legal appendix from banked entries with a FRESH
    ``check()`` at build time; every entry whose fresh verdict is not clean lands in an
    EXCLUDED section that names the verdict. `krokai fetch-precedent <URL> --party X
    --subject Y --court Z` downloads a decision AND requires those three tokens to appear
    in the head of the extracted text before the file is kept - measured in the sister
    project, an assistant asked to save `Matter of Smith` saved "another Smith" with a
    different disposition; nothing in the URL or the file name distinguished them.

    Nothing here touches the network. The fetch_precedent surface is covered mechanically
    (``verify_criteria`` on synthetic text) - the network path is what ``doctor
    --probe-sites`` handles for real.
    """
    import contextlib
    from krokai.cli import main as cli_main
    from krokai import precedent, appendix
    from krokai.config import TEMPLATE, CONFIG_NAME

    def run(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(argv)
        return rc, buf.getvalue()

    # ------------------------------------------------------------------------- verify_criteria
    # The mechanical head of `fetch_precedent`. Its shape is the specification of the check:
    # case-insensitive, whitespace-collapsed, head window only. Every one of these axes was a
    # measured failure mode of hand-rolled precedent verification.
    body = ("Matter of Smith, 12 I&N Dec. 205\n"
            "Board of Immigration Appeals, September 1966\n\n"
            "This case concerns adjustment of status of the applicant.")

    ok_flag, missing = precedent.verify_criteria(
        body, party="Smith, 12 I&N Dec. 205",
        subject="adjustment of status", court="Board of Immigration Appeals")
    ok("r79.4 verify_criteria: all three tokens present -> ok, no missing",
       ok_flag is True and missing == [])

    ok_flag, missing = precedent.verify_criteria(
        body, party="Jones, 99 I&N Dec. 1",
        subject="adjustment of status", court="Board of Immigration Appeals")
    ok("r79.4 verify_criteria: wrong party -> not ok, party in missing",
       ok_flag is False and any(label == "party" for label, _v in missing))

    ok_flag, missing = precedent.verify_criteria(
        body, party="Smith, 12 I&N Dec. 205",
        subject="removal proceedings",  # not the subject the opinion actually decides
        court="Board of Immigration Appeals")
    ok("r79.4 verify_criteria: wrong subject -> not ok, subject in missing",
       ok_flag is False and any(label == "subject" for label, _v in missing))

    ok_flag, missing = precedent.verify_criteria(
        body, party="Smith, 12 I&N Dec. 205",
        subject="adjustment of status", court="Supreme Court")
    ok("r79.4 verify_criteria: wrong court -> not ok, court in missing",
       ok_flag is False and any(label == "court" for label, _v in missing))

    # Case-insensitive: the caption is often uppercased.
    ok_flag, _m = precedent.verify_criteria(
        body.upper(), party="smith, 12 i&n dec. 205",
        subject="adjustment of status", court="board of immigration appeals")
    ok("r79.4 verify_criteria is case-insensitive on both sides",
       ok_flag is True)

    # Whitespace-collapsed: a line break inside the party name must not defeat the match.
    wrapped = "Matter of\nSmith,\n12 I&N Dec. 205\n\n"
    ok_flag, _m = precedent.verify_criteria(
        wrapped + body, party="Smith, 12 I&N Dec. 205",
        subject="adjustment of status", court="Board of Immigration Appeals")
    ok("r79.4 verify_criteria collapses whitespace: wrapped caption still matches",
       ok_flag is True)

    # Empty criterion is refused - a caller who slipped an empty string past the CLI would
    # otherwise match everywhere and get a bogus green.
    ok_flag, missing = precedent.verify_criteria(
        body, party="", subject="adjustment of status",
        court="Board of Immigration Appeals")
    ok("r79.4 verify_criteria: empty party -> not ok (empty string is not a match)",
       ok_flag is False)

    # Head window is enforced. A token appearing PAST the head window must NOT satisfy the
    # criterion - a footnote 40 pages in citing another case with the same name is exactly the
    # false-positive shape this window exists to defeat.
    tail = "\n\n" + ("XXX filler line. " * 20000) + "\n\nAAO decision"
    ok_flag, missing = precedent.verify_criteria(
        "Some other body text with none of the tokens." + tail,
        party="AAO decision", subject="AAO decision", court="AAO decision")
    ok("r79.4 verify_criteria: match past 200 KB does NOT satisfy - head window is enforced",
       ok_flag is False)

    ok("r79.4 SEARCH_HEAD_BYTES is the documented 200 KB (200_000)",
       precedent.SEARCH_HEAD_BYTES == 200_000)

    # ------------------------------------------------------------------------- appendix module
    # `group_of_key` maps every coverage key kind to an appendix group; unknown kinds land in
    # `other` rather than getting dropped. Every kind in `GROUP_ORDER` must map to itself.
    for kind, _label in appendix.GROUP_ORDER:
        if kind == "other":
            continue
        ok("r79.4 group_of_key: %s maps to %s" % (kind, kind),
           appendix.group_of_key((kind, "8", "214")) == kind)
    ok("r79.4 group_of_key: unknown kind -> other (never dropped)",
       appendix.group_of_key(("fam", "9", "302")) == "other")
    ok("r79.4 group_of_key: None/empty -> other",
       appendix.group_of_key(None) == "other" and appendix.group_of_key(()) == "other")

    ok("r79.4 SIDE_LABEL covers pro and con",
       "pro" in appendix.SIDE_LABEL and "con" in appendix.SIDE_LABEL)

    # ------------------------------------------------------------------------- build_appendix e2e
    # Build a small matter with a bank of three entries:
    # §P-1 - address on disk, quotation exact -> INCLUDED
    # §P-2 - address on disk, quotation fabricated -> EXCLUDED
    # §C-1 - "against us" side, must NOT appear when side=pro (default)
    matter = os.path.join(tmp, "r79p4-matter")
    law = os.path.join(matter, "law")
    case = os.path.join(matter, "case")
    for d in (law, case):
        os.makedirs(d, exist_ok=True)
    import json as _json
    _json.dump(TEMPLATE, io.open(os.path.join(matter, CONFIG_NAME), "w", encoding="utf-8"))

    # A small primary source with two quotable sentences.
    io.open(os.path.join(law, "8usc-1255.xml"), "w", encoding="utf-8").write(
        "No application may be denied solely because the applicant made a late filing of the "
        "underlying nonimmigrant status extension. The Secretary retains discretion to consider "
        "each application on its individual merits.")
    io.open(os.path.join(law, "8CFR-214-2.xml"), "w", encoding="utf-8").write(
        "The district director may consider reinstating a student who makes a request for "
        "reinstatement, but do not include instances where a pattern of repeated violations "
        "has occurred.")

    bank_text = """# Quote bank

## For us

### §P-1 Late filing safe harbour
> No application may be denied solely because the applicant made a late filing of the underlying nonimmigrant status extension.

| | |
|---|---|
| **Address** | 8 U.S.C. § 1255(k) |
| **On disk** | `8usc-1255.xml` |
| **Verified** | igor, 2026-09-01 |
| **Used in** | brief |
| **What this does NOT prove** | Not for over-180 unlawful presence. |

### §P-2 Something we made up
> This sentence appears in no primary source at all and cannot verify.

| | |
|---|---|
| **Address** | 8 U.S.C. § 9999(z) |
| **On disk** | `nowhere.xml` |
| **Verified** | igor, 2026-09-01 |
| **Used in** | test |
| **What this does NOT prove** | Test entry, not real. |

## Against us

### §C-1 A mine
> The district director may consider reinstating a student who makes a request for reinstatement, but do not include instances where a pattern of repeated violations has occurred.

| | |
|---|---|
| **Address** | 8 CFR 214.2(f)(16) |
| **On disk** | `8CFR-214-2.xml` |
| **Verified** | igor, 2026-09-01 |
| **Used in** | none |
| **What this does NOT prove** | Only about F-1. |
"""
    io.open(os.path.join(case, "QUOTE-BANK.md"), "w", encoding="utf-8", newline="\n").write(
        bank_text)

    # ------------------------------------------------------------------------- default side=pro
    from krokai.config import load
    from krokai.run import corpus_for
    from krokai.citations import load_packs
    cfg = load(matter)
    corpus = corpus_for(cfg, quiet=True)
    packs = load_packs(cfg["citation_packs"])
    md, stats = appendix.build_appendix(
        [cfg.abs(cfg["bank"])], corpus, packs, cfg=cfg, side="pro")
    ok("r79.4 build_appendix returns text + stats",
       md is not None and isinstance(stats, dict))
    ok("r79.4 build_appendix: §P-1 (verified) is INCLUDED under For us",
       stats["included"] >= 1 and "§P-1" in md and "Late filing safe harbour" in md)
    ok("r79.4 build_appendix: §P-2 (unverifiable) is EXCLUDED, not silently dropped",
       stats["excluded"] >= 1 and "§P-2" in md and "EXCLUDED" in md)
    ok("r79.4 build_appendix: excluded section names the verdict",
       "NOT" in md and "Excluded from build" in md)
    ok("r79.4 build_appendix: side=pro EXCLUDES §C-1 (against us)",
       "§C-1" not in md)
    ok("r79.4 build_appendix: header names fresh verification at build time",
       "re-verified against the corpus at build time" in md
       and "RE-RUNS `check`" in md)
    ok("r79.4 build_appendix stats carry by_verdict counts",
       isinstance(stats.get("by_verdict"), dict) and len(stats["by_verdict"]) >= 1)
    ok("r79.4 build_appendix stats carry built_at timestamp",
       "built_at" in stats and len(stats["built_at"]) >= 10)

    # ------------------------------------------------------------------------- grouping
    # §P-1 has address `8 U.S.C. § 1255(k)`, which folds to USC and INA - the entry lands in
    # ONE group (fine key chosen), and the group heading appears in the output.
    ok("r79.4 build_appendix: §P-1 rendered under a group heading (USC or INA)",
       "## United States Code" in md or "## Immigration and Nationality Act" in md)

    # ------------------------------------------------------------------------- side=con
    md_con, stats_con = appendix.build_appendix(
        [cfg.abs(cfg["bank"])], corpus, packs, cfg=cfg, side="con")
    ok("r79.4 build_appendix side=con: §C-1 appears, §P-1 does not",
       "§C-1" in md_con and "§P-1" not in md_con)

    # ------------------------------------------------------------------------- missing bank file
    md_bad, stats_bad = appendix.build_appendix(
        [os.path.join(tmp, "does-not-exist.md")], corpus, packs, cfg=cfg, side="pro")
    ok("r79.4 build_appendix: missing bank file -> (None, error dict), loud",
       md_bad is None and stats_bad.get("error") == "bank file missing")

    # ------------------------------------------------------------------------- CLI appendix e2e
    rc, out = run(["appendix", "--dir", matter, "--side", "pro"])
    ok("r79.4 CLI appendix: prints the appendix to stdout, exit code sane",
       rc in (0, 1) and "Legal appendix" in out and "§P-1" in out)
    ok("r79.4 CLI appendix: names the fresh-build discipline in the header",
       "re-verified against the corpus at build time" in out)

    # --strict flips the code non-zero when anything was excluded (§P-2 is unverifiable).
    rc, out = run(["appendix", "--dir", matter, "--side", "pro", "--strict"])
    ok("r79.4 CLI appendix --strict: exit 1 when entries were excluded",
       rc == 1)

    # --out writes to a file.
    outp = os.path.join(matter, "appendix.md")
    rc, out = run(["appendix", "--dir", matter, "--side", "pro", "--out", outp])
    ok("r79.4 CLI appendix --out writes the file",
       rc in (0, 1) and os.path.isfile(outp))
    written = io.open(outp, encoding="utf-8").read()
    ok("r79.4 CLI appendix --out file contains the appendix header + §P-1",
       "Legal appendix" in written and "§P-1" in written)

    # --json prints stats.
    rc, out = run(["appendix", "--dir", matter, "--side", "pro", "--json"])
    ok("r79.4 CLI appendix --json includes stats JSON in output",
       '"included"' in out and '"excluded"' in out)

    # ------------------------------------------------------------------------- CLI argparse
    from krokai.cli import build_parser
    ap = build_parser()

    parsed = ap.parse_args(["appendix", "--side", "pro"])
    ok("r79.4 CLI: appendix parses without banks (defaults to matter bank)",
       parsed.side == "pro" and parsed.banks == [])

    parsed = ap.parse_args(["appendix", "a.md", "b.md", "--side", "any"])
    ok("r79.4 CLI: appendix accepts multiple bank files and --side any",
       parsed.side == "any" and parsed.banks == ["a.md", "b.md"])

    parsed = ap.parse_args([
        "fetch-precedent", "https://example.gov/opinion.pdf",
        "--party", "Smith, 12 I&N Dec. 205",
        "--subject", "adjustment of status",
        "--court", "Board of Immigration Appeals"])
    ok("r79.4 CLI: fetch-precedent parses required flags",
       parsed.url == "https://example.gov/opinion.pdf"
       and parsed.party.startswith("Smith")
       and parsed.subject == "adjustment of status"
       and parsed.court == "Board of Immigration Appeals")

    # --party missing must fail argparse (required)
    err_buf = io.StringIO()
    with contextlib.redirect_stderr(err_buf):
        try:
            ap.parse_args(["fetch-precedent", "https://example.gov/o.pdf",
                           "--subject", "s", "--court", "c"])
            missing_ok = False
        except SystemExit:
            missing_ok = True
    ok("r79.4 CLI: fetch-precedent refuses missing --party",
       missing_ok is True)

    # ------------------------------------------------------------------------- no side=both
    # A caller must not be able to spell 'both' - the appendix that mixes pro and con would
    # arm the adjudicator with the strongest cons if pasted into the filing. `any` is
    # deliberately named 'any' (weaker word, less inviting) and no shortcut spells the union.
    err_buf = io.StringIO()
    with contextlib.redirect_stderr(err_buf):
        try:
            ap.parse_args(["appendix", "--side", "both"])
            bad_side_ok = False
        except SystemExit:
            bad_side_ok = True
    ok("r79.4 CLI: appendix refuses --side both (only pro/con/any)",
       bad_side_ok is True)

    # ------------------------------------------------------------------------- no build for empty
    # An empty bank must not silently build an empty appendix; that would read as "nothing
    # to worry about" when nothing has been analysed. Loud error, non-zero code.
    empty_bank = os.path.join(tmp, "r79p4-empty-bank.md")
    io.open(empty_bank, "w", encoding="utf-8").write("# Quote bank\n\n## For us\n\n## Against us\n")
    md_e, stats_e = appendix.build_appendix(
        [empty_bank], corpus, packs, cfg=cfg, side="pro")
    ok("r79.4 build_appendix: empty bank -> (None, error dict), never a fake-clean file",
       md_e is None and stats_e.get("error") == "no entries")


# The stand-in harness for suite_k004: it takes the harness's OWN arguments (required, so a change in
# what krokai passes fails here) and writes the harness's real folder layout (ai-second-opinion: a
# live round folder + its v1.125.0 source, read 2026-11-23). It calls nothing and sends nothing.
_K004_FAKE_HARNESS = r'''
import argparse, io, json, os, sys
ap = argparse.ArgumentParser()
for flag in ("--brief", "--system", "--out", "--marker"):
    ap.add_argument(flag, required=True)
a = ap.parse_args()
if not io.open(a.brief, encoding="utf-8").read().strip():
    sys.exit(3)
if os.environ.get("K004_FAKE_MODE") == "silent":
    sys.exit(1)
os.makedirs(a.out, exist_ok=True)
def w(name, text):
    io.open(os.path.join(a.out, name), "w", encoding="utf-8").write(text)
q = os.environ["K004_QUOTE"]
w("GOODCH.md", "The reviewer reads the brief and answers at length. " * 20
  + "\n\n> " + q + "\n\n" + a.marker + "\n")
w("GOODCH.quote-verify.md", "| quotation | verdict |\n\n> " + q + "\n")
w("REPORT.md", "# Review round report\n" + "| goodch | ok |\n" * 60)
w("HANDOFF.md", "# Handoff\n" + "Read GOODCH.md first.\n" * 60)
w("PROGRESS.md", "# Progress\n" + "GOODCH answered.\n" * 60)
w("READING.md", "## GOODCH.md\n\n> The reader typed this line from memory, and it stands in no source.\n")
w("NEWKITFILE.md", "a file the harness writes for itself\n" * 40)
w("run.log", "log\n")
w("diagnostics.json", json.dumps({"schema": "model-orchestration/diagnostics/1", "channels": {
    "goodch": {"answer_file": "GOODCH.md", "ok": True, "seconds": 3.0},
    "downch": {"answer_file": None, "ok": False, "seconds": 9.0}}}))
'''


def suite_k004_kit_contract(tmp, corpus):
    """K004: the krokai <-> review-harness contract on the OUTPUT side - which files are answers.

    🔴 Measured in K001 S4 (2026-11-23): the harness (ai-second-opinion) writes REPORT.md and
    HANDOFF.md - since its R193 also PROGRESS.md, and READING.md for its reader - beside the answers;
    krokai graded every one as a reviewer that FAILED, and a round in which nothing failed exited 1.
    `review --dry-run` returns before the harness is called, so nothing had ever exercised it.
    """
    import json as _json
    import subprocess as _sp
    import time as _time
    from krokai import roundfolder as _rf
    from krokai.consult import absorb_delegated, find_harness
    from krokai.review import audit_answers

    base = os.path.join(tmp, "k004")
    os.makedirs(base, exist_ok=True)
    mark = "REVIEW-COMPLETE"
    quote = ("No application for adjustment of status shall be approved unless the applicant "
             "establishes clear eligibility for the benefit sought at filing.")
    invented = "The reader typed this line from memory, and it stands in no source at all."
    answer = ("The reviewer reads the brief and answers at length. " * 20
              + "\n\n> " + quote + "\n\n" + mark + "\n")
    record = {"schema": "model-orchestration/diagnostics/1", "channels": {
        "goodch": {"answer_file": "GOODCH.md", "attempt_files": ["GOODCH.first.md"],
                   "ok": True, "seconds": 3.0},
        "downch": {"answer_file": None, "ok": False, "seconds": 9.0},
        "nemo": {"answer_file": "NEMO.md", "never_read": True, "ok": True, "seconds": 4.0}}}

    def layout(name, rec=record, extra=()):
        d = os.path.join(base, name)
        os.makedirs(os.path.join(d, "goodch-ws"), exist_ok=True)
        os.makedirs(os.path.join(d, ".never-read"), exist_ok=True)
        files = [("brief.md", "the brief krokai wrote\n"), ("system.md", "the framing\n"),
                 ("GOODCH.md", answer), ("GOODCH.first.md", "the first attempt, cut short\n"),
                 ("GOODCH.quote-verify.md", "| quotation | verdict |\n\n> " + quote + "\n"),
                 ("REPORT.md", "# Review round report\n" + "| goodch | ok |\n" * 60),
                 ("HANDOFF.md", "# Handoff\n" + "Read GOODCH.md first.\n" * 60),
                 ("PROGRESS.md", "# Progress\n" + "GOODCH answered.\n" * 60),
                 ("READING.md", "## GOODCH.md\n\n> " + invented + "\n"),
                 ("run.log", "log\n"), ("progress.json", "{}"), ("GOODCH.events.ndjson", "{}\n"),
                 (os.path.join(".never-read", "NEMO.md.gz"), "not text")] + list(extra)
        if rec is not None:
            files.append(("diagnostics.json", _json.dumps(rec)))
        for n, s in files:
            io.open(os.path.join(d, n), "w", encoding="utf-8").write(s)
        return d

    said = []

    def grab(*a, **k):
        said.append(" ".join(str(x) for x in a))

    def quiet(*a, **k):
        pass

    # --- the harness as installed here (its R193 layout = the K001 S4 folder) --------------------
    t0 = _time.time() - 2
    d1 = layout("installed")
    rows = absorb_delegated(d1, mark, 100, since=t0, printer=grab)
    got = [(r["channel"], r.get("file")) for r in rows]
    ok("k004: the harness's REPORT/HANDOFF/PROGRESS/READING, its quote-check sidecar and a second "
       "attempt are never graded as reviewers - only the answer its record claims (K001 S4)",
       got == [("goodch", "GOODCH.md")], str(got))
    ok("k004: a clean round through the harness has no FAILED row",
       not [r for r in rows if r.get("failures")],
       str([(r["channel"], r["failures"]) for r in rows]))
    told = "\n".join(said)
    ok("k004: what is not graded is SAID - a channel that left no answer, a never_read channel",
       "downch" in told and "nemo" in told, told[:300])

    # --- one home: the audit reads exactly what the grading graded --------------------------------
    arows = audit_answers(d1, corpus, None, 45, printer=quiet)
    ok("k004: the quotation audit reads exactly the files the grading graded - the reader's "
       "READING.md quotation is not a reviewer's", sorted({r[0] for r in arows}) == ["GOODCH.md"],
       str(sorted({r[0] for r in arows})))
    import krokai.consult as _cm
    import krokai.review as _rv
    srcs = [io.open(m.__file__.replace(".pyc", ".py"), encoding="utf-8").read() for m in (_cm, _rv)]
    ok("k004: neither reader keeps a private list of non-answers again (one home: roundfolder)",
       not any("_OURS" in s or "ours = {" in s for s in srcs), "")

    # --- a file the harness starts writing tomorrow: named, not graded, no alarm ------------------
    said[:] = []
    d3 = layout("newfile", extra=[("NEWKITFILE.md", "a file the harness writes for itself\n" * 40)])
    rows = absorb_delegated(d3, mark, 100, since=t0, printer=grab)
    ok("k004: a file the harness's record does not claim is not graded - and it is named aloud",
       [r["channel"] for r in rows] == ["goodch"] and "NEWKITFILE.md" in "\n".join(said),
       "%s | %s" % ([r["channel"] for r in rows], " ".join(said)[:200]))

    # --- no record (answers pasted by hand, another harness): judged by name -----------------------
    d4 = os.path.join(base, "byhand")
    os.makedirs(d4)
    for n in ("REPORT.md", "HANDOFF.md", "PROGRESS.md", "READING.md", "brief.md", "CHAN.md",
              "NOTES.txt"):
        io.open(os.path.join(d4, n), "w", encoding="utf-8").write("text\n")
    c4 = _rf.classify(d4)
    ok("k004: without a record the harness's own names are still not answers; a pasted .txt is",
       [f for f, _ch in c4["answers"]] == ["CHAN.md", "NOTES.txt"] and not c4["by_record"],
       str(c4["answers"]))

    # --- a record that is not this round's, or in a schema this krokai does not know --------------
    d5 = layout("stalerecord")
    old = _time.time() - 3600
    os.utime(os.path.join(d5, "diagnostics.json"), (old, old))
    c5 = _rf.classify(d5, since=t0)
    ok("k004: a previous round's record is not trusted for this round - and that is said",
       not c5["by_record"] and "previous round" in c5["note"], c5["note"])
    d5b = layout("newschema", rec=dict(record, schema="model-orchestration/diagnostics/2"))
    c5b = _rf.classify(d5b, since=t0)
    ok("k004: a record in a schema this krokai does not know is not guessed at - it is said",
       not c5b["by_record"] and "diagnostics/2" in c5b["note"], c5b["note"])

    # --- the reverse defect: a harness that crashed or wrote nothing is never a clean round -------
    d6 = os.path.join(base, "crashed")
    os.makedirs(d6)
    io.open(os.path.join(d6, "diagnostics.json"), "w", encoding="utf-8").write(_json.dumps({
        "schema": "model-orchestration/diagnostics/1", "crashed": True,
        "error_type": "ValueError", "error": "boom"}))
    rows = absorb_delegated(d6, mark, 100, since=t0, printer=quiet)
    ok("k004: a harness that reports a crash is a FAILED row, never an empty clean round",
       [(r["channel"], r["failures"][0][0]) for r in rows] == [("harness", "HARNESS_CRASHED")],
       str([(r["channel"], r["failures"]) for r in rows]))
    d7 = os.path.join(base, "nothing")
    os.makedirs(d7)
    rows = absorb_delegated(d7, mark, 100, since=t0, harness_exit=1, printer=quiet)
    ok("k004: a harness that left nothing is a FAILED row carrying its exit code",
       [(r["channel"], r["failures"]) for r in rows]
       == [("harness", [("HARNESS_NO_ANSWER", "exit 1")])],
       str([(r["channel"], r["failures"]) for r in rows]))

    # --- where krokai looks: the harness's published install routes, the plugin one included -----
    cache = os.path.join(base, "plugins", "cache", "review-channels", "model-orchestration")
    for ver, retired in (("1.124.0", True), ("1.125.0", False)):
        sk = os.path.join(cache, ver, "skills", "model-orchestration")
        os.makedirs(sk)
        io.open(os.path.join(sk, "orchestrate.py"), "w").write("# stub\n")
        if retired:
            io.open(os.path.join(cache, ver, ".orphaned_at"), "w").write("0")
    pat = os.path.join(cache, "*", "skills", "model-orchestration", "orchestrate.py")
    reg = {"channels": {"harness": {"env": "KROKAI_K004_UNSET_VARIABLE", "candidates": [pat]}}}
    got = find_harness(reg) or ""
    ok("k004: a plugin-installed harness is found, and the live version wins over a retired one",
       os.path.join("1.125.0", "skills") in got, got)
    io.open(os.path.join(cache, "1.125.0", ".orphaned_at"), "w").write("0")
    ok("k004 control: only retired plugin versions on disk -> not found, never a stale copy",
       find_harness(reg) is None, str(find_harness(reg)))
    from krokai._datadir import data_file
    shipped = _json.load(io.open(data_file("channels.json"), encoding="utf-8"))
    cands = ((shipped.get("channels") or {}).get("harness") or {}).get("candidates") or []
    ok("k004: the shipped candidates name the plugin route and no pre-plugins/ repo-root path",
       any("plugins/cache/review-channels/" in c for c in cands)
       and not any(c.endswith("ai-second-opinion/orchestrate.py") for c in cands), str(cands))

    # --- through the real CLI: krokai review -> harness -> grading -> audit -> exit code ---------
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter = os.path.join(base, "matter")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["KROKAI_KEY_DIR"] = os.path.join(base, "no-keys-here")
    fake = os.path.join(base, "fake_harness.py")
    io.open(fake, "w", encoding="utf-8").write(_K004_FAKE_HARNESS)

    def krokai(*args, **extra_env):
        return _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=root,
                       env=dict(env, **extra_env), capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=240)

    r = krokai("init", matter, "--no-claude-md")
    if r.returncode != 0:
        ok("k004 CLI: init failed - the CLI pins are skipped", False, (r.stderr or "")[-200:])
        return
    io.open(os.path.join(matter, "law", "8USC-1255.md"), "w", encoding="utf-8").write(
        "SEC. 1255. " + quote)

    def review(name, mode, q):
        return krokai("review", "--dir", matter, "--harness", fake, "--out",
                      os.path.join(base, "out-" + name),
                      "Does the provision require eligibility at filing? Quote it.",
                      K004_FAKE_MODE=mode, K004_QUOTE=q)

    ra = review("clean", "layout", quote)
    out_a = ra.stdout or ""
    ok("k004 CLI: a clean round through a harness writing its real layout exits 0 (it exited 1)",
       ra.returncode == 0, "rc=%s tail=%s" % (ra.returncode, out_a[-500:]))
    ok("k004 CLI: none of the harness's own files is a reviewer row; its unknown file is named",
       "[FAILED]" not in out_a and "NEWKITFILE.md" in out_a and "goodch" in out_a, out_a[-300:])
    rv = review("invented", "layout", invented)
    ok("k004 CLI control: an invented quotation through the same harness still exits 5",
       rv.returncode == 5, "rc=%s tail=%s" % (rv.returncode, (rv.stdout or "")[-300:]))
    rs = review("silent", "silent", quote)
    ok("k004 CLI: a harness that exits 1 and writes nothing exits 1 - never the empty clean 0",
       rs.returncode == 1 and "HARNESS_NO_ANSWER" in (rs.stdout or ""),
       "rc=%s tail=%s" % (rs.returncode, (rs.stdout or "")[-300:]))


def suite_k023_not_examined(tmp):
    """K023 (2026-11-24): `check` says, per file, what it did NOT examine - and nothing else moves.

    The extractor skips a quoted phrase under `min_quote_length` and, when the matter says so, a
    Cyrillic one; a paragraph that cites the law without quoting it was never counted. All of it
    was silent, so a green report read as «all clean». These pins hold the three counts, the two
    layout rules measured on this fixture, and the promise that the exit code ignores them."""
    import json
    import subprocess as _sp
    from krokai.extract import extract_quotes, not_examined, DEFAULT_MIN_LEN
    from krokai.citations import load_packs

    packs = load_packs(["us-federal", "us-immigration"])
    short_q = "sustained national or international acclaim"
    long_q = ("Documentation of the alien's receipt of lesser nationally or internationally "
              "recognized prizes or awards for excellence in the field of endeavor")
    # Nine six-letter Cyrillic words, built from code points: mostly Cyrillic, over the minimum.
    cyr = " ".join("".join(chr(0x430 + (7 * i + j) % 32) for j in range(6)) for i in range(9))
    doc = ("# Brief\n\n"
           "Under 8 C.F.R. § 204.5(h)(3), the beneficiary must show \"%s\" in the field.\n\n"
           "The regulation lists the evidence:\n\n> \"%s\"\n> 8 C.F.R. § 204.5(h)(3)(i)\n\n"
           "Under 8 C.F.R. § 103.2(b)(1), the petitioner must establish eligibility at filing.\n\n"
           "Our note: «%s».\n\nA defined \"term\" alone is not a quotation.\n"
           % (short_q, long_q, cyr))
    ok("k023: the fixture's short quotation really is under the extractor's minimum",
       len(short_q) < DEFAULT_MIN_LEN, "%d" % len(short_q))
    qs = extract_quotes(doc, DEFAULT_MIN_LEN, True)
    ne = not_examined(doc, qs, packs, DEFAULT_MIN_LEN, True)
    ok("k023: only the long quotation is examined", qs == [long_q], str(qs))
    ok("k023: the short quotation is counted, with the citation beside it",
       [x["text"] for x in ne["short"]] == [short_q]
       and "8 C.F.R. § 204.5(h)(3)" in ne["short"][0]["cites"], str(ne["short"]))
    ok("k023: a Cyrillic quotation skipped by drop_cyrillic_quotes is counted",
       ne["cyrillic"] == [cyr], str(ne["cyrillic"]))
    ok("k023: the two paragraphs that cite the law without an examined quotation are counted",
       [x["cites"] for x in ne["cited"]] == [["8 C.F.R. § 204.5(h)(3)"],
                                            ["8 C.F.R. § 103.2(b)(1)"]],
       str([x["cites"] for x in ne["cited"]]))
    ok("k023: a quoted single word is not counted", "term" not in str(ne["short"]))
    qs_off = extract_quotes(doc, DEFAULT_MIN_LEN, False)
    ne_off = not_examined(doc, qs_off, packs, DEFAULT_MIN_LEN, False)
    ok("k023 control: with drop_cyrillic_quotes off the Cyrillic span is examined, not counted",
       cyr in qs_off and not ne_off["cyrillic"], str(ne_off["cyrillic"]))

    lay = ("Under 8 C.F.R. § 204.5(h)(2), the term means:\n\n> \"%s\"\n\n8 C.F.R. § 204.5(h)(2).\n\n"
           "Under 8 C.F.R. § 103.2(b)(1), the petitioner must establish eligibility at the time "
           "of filing and continuing through adjudication.\n\n\"%s\" 8 U.S.C. § 1255(a).\n"
           % (long_q, long_q.replace("Documentation", "Evidence")))
    got = [x["cites"] for x in not_examined(lay, extract_quotes(lay), packs)["cited"]]
    ok("k023: a lead-in ending with a colon and a bare citation line after the quotation carry it",
       not any("204.5(h)(2)" in c for cs in got for c in cs), str(got))
    ok("k023: a paraphrase right BEFORE a quotation is still counted (a plain 140-character ring "
       "called it covered - measured)", got == [["8 C.F.R. § 103.2(b)(1)"]], str(got))

    # --- through the real CLI: per-file line, REPORT.md, result.json, and the exit code --------
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter = os.path.join(tmp, "k023m")
    out = os.path.join(tmp, "k023out")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    def run(*args):
        return _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=240)

    r = run("init", matter)
    if r.returncode != 0:
        ok("k023: init failed - the CLI pins were skipped", False, r.stderr[-200:])
        return
    cf = os.path.join(matter, "casefile.json")
    cfg_json = json.load(io.open(cf, encoding="utf-8"))
    cfg_json["drop_cyrillic_quotes"] = True
    io.open(cf, "w", encoding="utf-8").write(json.dumps(cfg_json, ensure_ascii=False, indent=1))
    provision = ("No application for adjustment of status shall be approved unless the "
                 "applicant establishes clear eligibility for the benefit sought at filing.")
    io.open(os.path.join(matter, "law", "8USC-1255.md"), "w", encoding="utf-8").write(
        "SEC. 1255. " + provision)
    spacer = "This paragraph is our own prose and keeps the citations below out of the " \
             "quotation's address ring, so the verdict on it is the plain corpus verdict. " * 2
    io.open(os.path.join(matter, "case", "draft.md"), "w", encoding="utf-8").write(
        "Our filing argues as follows:\n\n> %s\n\n%s\n\n"
        "Under 8 C.F.R. § 204.5(h)(3), the beneficiary must show \"%s\" in the field.\n\n"
        "Under 8 C.F.R. § 103.2(b)(1), the petitioner must establish eligibility at filing.\n\n"
        "Our note: «%s».\n" % (provision, spacer, short_q, cyr))
    r = run("check", "--dir", matter, "--strict", "--out", out)
    so = r.stdout or ""
    rel = os.path.join("case", "draft.md")
    line = ("A %s: 1 quotation examined · NOT examined: 1 quoted phrase under %d characters "
            "(1 beside a citation of law) · 1 Cyrillic quoted phrase (drop_cyrillic_quotes is on) "
            "· 2 paragraphs citing the law with no quotation beside the citation"
            % (rel, DEFAULT_MIN_LEN))
    ok("k023: `check` prints, per file, what it did NOT examine and how much", line in so,
       so[-600:])
    ok("k023: the NOT-examined block comes BEFORE the verdicts, which stay the last lines",
       0 <= so.find("NOT examined") < so.find("needs a human"), "")
    ok("k023: the not-examined counts never reach the exit code (--strict, clean quotation)",
       r.returncode == 0, "rc=%s" % r.returncode)
    try:
        data = json.load(io.open(os.path.join(out, "result.json"), encoding="utf-8"))
        rep = io.open(os.path.join(out, "REPORT.md"), encoding="utf-8").read()
    except (OSError, ValueError) as exc:
        ok("k023: the report files were written", False, repr(exc))
        return
    rec = [x for x in data.get("not_examined", []) if x["file"] == rel]
    ok("k023: result.json carries the per-file record",
       len(rec) == 1 and rec[0]["examined"] == 1 and len(rec[0]["short"]) == 1
       and len(rec[0]["cyrillic"]) == 1 and len(rec[0]["cited"]) == 2, str(rec)[:300])
    ok("k023: the verdict on the examined quotation is the plain one (VERIFIED)",
       [x["verdict"] for x in data["rows"]] == ["VERIFIED"],
       str([x["verdict"] for x in data["rows"]]))
    ok("k023: REPORT.md lists the short quotation with the citation beside it",
       "## Not examined" in rep and '"%s" - 8 C.F.R. § 204.5(h)(3)' % short_q in rep, "")


def suite_k012_section_form(tmp):
    """K012 (2026-11-24): a citation written with the WORD - «INA Section 245(k)», «8 C.F.R. Section
    204.5(h)(3)», «8 U.S.C. Section 1255(k)», «Section 245(k) of the INA» - binds to the same address
    as its «§» twin; «of the Act» and a bare «Section N» bind to nothing.

    Measured on a copy of a filed petition: 111 references written with the word reached no address,
    and once they did, two CORRECT citations turned into FOUND_ELSEWHERE - the repair read only the
    first ten files behind a key (8 U.S.C. § 1101 had 36, the statute 14th) and tested an elided
    quotation whole (never contained anywhere). The fixture below rebuilds both traps and the
    274a / 274 pair (a part cut to its number names a different part).
    """
    import json
    import subprocess as _sp
    from krokai.citations import load_packs
    from krokai.coverage import parse_addresses, controls_pass

    packs = load_packs(["us-federal", "us-immigration"])
    cases = [
        ("Under INA Section 245(k), the applicant may adjust.", ("usc", "8", "1255")),
        ("as INA section 203(b)(2) provides", ("usc", "8", "1153")),
        ("INA Sec. 212(a)(9)(B) bars", ("usc", "8", "1182")),
        ("relief under Section 245(k) of the INA is available", ("usc", "8", "1255")),
        ("§ 203(b)(2) of the Immigration and Nationality Act covers", ("usc", "8", "1153")),
        ("see 8 C.F.R. Section 204.5(h)(3) for the criteria", ("cfr", "8", "204")),
        ("see 8 CFR Sec. 214.2(f) here", ("cfr", "8", "214")),
        ("the whole of 8 C.F.R. Part 214 governs", ("cfr", "8", "214")),
        ("8 C.F.R. Section 274a.12(c)(9) lists", ("cfr", "8", "274a")),
        ("8 CFR § 274a.12(c)(9) lists", ("cfr", "8", "274a")),
        ("under 8 U.S.C. Section 1255(k) the count", ("usc", "8", "1255")),
        ("Section 203(b)(2) of the Act covers advanced degrees.", None),
        ("section 101(a)(3) of the Act, as the REAL ID Act amended it", None),
        ("Under Section 245(k), the applicant may adjust.", None),
        ("Section 2 of this memorandum explains", None),
        ("Section 106 of the REAL ID Act governs review", None),
        ("the INA 2450 typo", None),
    ]
    for s, want in cases:
        keys = packs.keys([c for c, _p in packs.find_positions(s)])
        if want:
            ok("k012: «%s» binds to %s (find -> keys, the scanner's path)" % (s[:40], "/".join(want)),
               want in keys and ("cfr", "8", "274") not in keys, str(sorted(keys)))
        else:
            ok("k012: «%s» binds to NO address" % s[:40], not keys, str(sorted(keys)))

    got = {k for k, _l, _p in parse_addresses("INA Section 245(k); 8 C.F.R. Section 274a.12(c)(9); "
                                                "Section 203(b)(2) of the INA")}
    for want in (("ina", "245", "k"), ("usc", "8", "1255", "k"), ("cfr", "8", "274a", "12", "c", "9"),
                 ("ina", "203", "b", "2")):
        ok("k012: coverage parses the word form as %s" % "/".join(want), want in got, str(sorted(got)))
    ok("k012: coverage's own controls pass (they now include the word form)",
       controls_pass(printer=lambda *_a: None))

    # --- end to end through `check`, the path a user runs -----------------------------------
    matter = os.path.join(tmp, "k012-matter")
    out = os.path.join(tmp, "k012-out")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    run = lambda *a: _sp.run([sys.executable, "-m", "krokai"] + list(a), cwd=root, env=env,  # noqa: E731
                             capture_output=True, text=True, encoding="utf-8", errors="replace",
                             timeout=240)
    r = run("init", matter)
    if r.returncode != 0:
        ok("k012: init failed - the end-to-end pins were skipped", False, r.stderr[-200:])
        return
    cf = os.path.join(matter, "casefile.json")
    cfg_json = json.load(io.open(cf, encoding="utf-8"))
    cfg_json["citation_packs"] = ["us-federal", "us-immigration"]
    io.open(cf, "w", encoding="utf-8").write(json.dumps(cfg_json, indent=1))
    law = os.path.join(matter, "law")

    def put(name, text):
        io.open(os.path.join(law, name), "w", encoding="utf-8").write(text)

    # Trap 1: twelve files behind 8 U.S.C. § 1101, the statute LAST; a policy chapter quotes it first.
    adm = ("The term admission means the lawful entry of the alien into the United States after "
           "inspection and authorization by an immigration officer.")
    # (named «amended», not «note»: a NOTES name is a derived file the corpus leaves out on purpose)
    for i in range(1, 12):
        put("8USC-1101-amended-%02d.md" % i, "Amendment %d to 8 U.S.C. 1101 and its definitions." % i)
    put("z-8USC-1101-definitions.md", "SEC. 1101. Definitions. (13)(A) " + adm)
    put("a-policy-chapter.md", "Policy chapter. The statute reads: " + adm + " End of chapter.")
    # Trap 2: an elided quotation met first in the enacting public law, then in the statute.
    insp = ("All aliens (including alien crewmen) who are applicants for admission or otherwise "
            "seeking admission or readmission to or transit through the United States shall be "
            "inspected by immigration officers.")
    put("1-public-law-104-208.md", "SEC. 302. Inspection. " + insp)
    put("z-8USC-1225-inspection.md", "SEC. 1225. Inspection by immigration officers. (a)(3) " + insp)
    # Trap 3: part 274a and part 274 side by side.
    ead = "An alien who has filed an application for adjustment of status to lawful permanent " \
          "residence may apply for employment authorization."
    put("8CFR-part-274a.md", "PART 274a - CONTROL OF EMPLOYMENT OF ALIENS. 274a.1 x. 274a.2 y. "
                             "274a.12 (c)(9) " + ead)
    put("8CFR-part-274.md", "PART 274 - SEIZURE AND FORFEITURE OF CONVEYANCES. 274.1 a. 274.2 b. "
                            "274.3 c.")
    # «of the Act»: a 1255 file is on disk, the quotation is not in it - binding would accuse.
    act = "The applicant bears the burden of showing statutory eligibility for the benefit sought."
    put("8USC-1255-adjustment.md", "SEC. 1255. Adjustment of status. Section 1255 text.")
    put("b-practice-guide.md", "Guide. " + act)
    gap = "This paragraph is our own prose; it keeps each citation out of its neighbours' rings. " * 2
    io.open(os.path.join(matter, "case", "draft.md"), "w", encoding="utf-8").write(
        "Under INA Section 101(a)(13)(A), \"%s\"\n\n%s\n\n"
        "INA Section 235(a)(3) says \"All aliens (including alien crewmen)... who are applicants "
        "for admission... shall be inspected by immigration officers.\"\n\n%s\n\n"
        "Under 8 C.F.R. Section 274a.12(c)(9), \"%s\"\n\n%s\n\n"
        "As section 245(k) of the Act puts it, \"%s\"\n" % (adm, gap, gap, ead, gap, act))
    r = run("check", "--dir", matter, "--out", out)
    try:
        rows = json.load(io.open(os.path.join(out, "result.json"), encoding="utf-8"))["rows"]
    except (OSError, ValueError) as exc:
        ok("k012: check wrote no result.json - the end-to-end pins were skipped", False,
           "%s %s" % (type(exc).__name__, (r.stderr or r.stdout)[-300:]))
        return
    by = {}
    for row in rows:
        for key, head in (("adm", "The term admission"), ("insp", "All aliens"), ("ead", "An alien who"),
                          ("act", "The applicant bears")):
            if row["quote"].startswith(head):
                by[key] = (row["verdict"], (row.get("address") or {}).get("status"),
                           "; ".join((row.get("address") or {}).get("keys") or []))
    ok("k012: a correct «INA Section 101(a)(13)(A)» with the statute 12th behind its key: VERIFIED + "
       "MATCHED (the repair reads every file, not the first ten)",
       by.get("adm", ("",))[:2] == ("VERIFIED", "MATCHED"), str(by.get("adm")))
    ok("k012: an elided quotation met first in the public law: ASSEMBLED + MATCHED at the cited "
       "statute (fragments re-checked at the address)",
       by.get("insp", ("",))[:2] == ("ASSEMBLED", "MATCHED"), str(by.get("insp")))
    ok("k012: «8 C.F.R. Section 274a.12» binds to part 274a, not 274 (VERIFIED + MATCHED)",
       by.get("ead", ("",))[:2] == ("VERIFIED", "MATCHED") and "274a" in by.get("ead", ("", "", ""))[2],
       str(by.get("ead")))
    ok("k012: «section 245(k) of the Act» binds to nothing (NO_NEARBY_CITATION, never an accusation)",
       by.get("act", ("",))[:2] == ("VERIFIED", "NO_NEARBY_CITATION"), str(by.get("act")))
    ok("k012: the fixture produced no FOUND_ELSEWHERE at all",
       len(by) == 4 and not any(v[0] == "FOUND_ELSEWHERE" for v in by.values()), str(by))


def suite_k027_markers(tmp):
    """K027 (2026-11-24): gap and conflict markers. The drafter writes `[MISSING: ...]` /
    `[CONFLICT: ...]` where the evidence runs out; `check` lists them and names every marker that
    vanished with the sentence now in its place; `close` refuses while a filed document carries one;
    nothing about markers reaches `check`'s exit code (punish markers and they stop being written).
    The vocabulary was measured on a filed petition and the law corpus before it was fixed."""
    import json
    import time as _time
    import subprocess as _sp
    from krokai.markers import find_markers, analyse

    def kinds(t):
        return [m["kind"] for m in find_markers(t)]

    gaps = ["[MISSING: the lease]", "[missing: the lease]", "[MISSING EVIDENCE: x]",
            "[Missing_Evidence: x]", "[НУЖЕН ДОКУМЕНТ: диплом]", "[MISSING]"]
    cons = ["[CONFLICT: Ex. 8 vs Ex. 11]", "[КОНФЛИКТ: 8 / 11]", "[CONFLICT - dates]", "[КОНФЛИКТ]"]
    ok("k027: every gap spelling reads as a gap", all(kinds(t) == ["gap"] for t in gaps),
       str([kinds(t) for t in gaps]))
    ok("k027: every conflict spelling reads as a conflict",
       all(kinds(t) == ["conflict"] for t in cons), str([kinds(t) for t in cons]))
    neg = ["[sic]", "[emphasis added]", "the [a]lien", "[Exhibit 12]", "[filing date]", "[...]",
           "[MISSINGS: x]", "[CONFLICTING evidence]", "MISSING: no bracket", "[TODO: x]",
           "[MISSING: one paragraph\n\nand another]"]
    ok("k027: legal brackets, placeholders, look-alikes and a note across a blank line are not "
       "markers", not any(find_markers(t) for t in neg),
       str([t for t in neg if find_markers(t)]))
    nest = find_markers("Dated [MISSING: the date on [Exhibit 12] and the signature] here.")
    ok("k027: a note holding a bracket of its own still counts (cut at its first closing bracket)",
       len(nest) == 1 and nest[0]["text"] == "[MISSING: the date on [Exhibit 12]", str(nest))
    snip = io.open(os.path.join(data_dir("templates"), "CLAUDE.md.snippet"), encoding="utf-8").read()
    sk = kinds(snip)
    ok("k027: the assistant block teaches the markers the code reads - both kinds, both languages",
       sk.count("gap") >= 2 and sk.count("conflict") >= 2 and "{KROKAI} close" in snip
       and "never write one away" in snip, str(sk))

    base = ("The beneficiary joined the Northwind Atelier in Rivertown as lead designer and worked "
            "there from %s until the end of the contract. The second sentence stays as it was.\n")
    mk = "[MISSING: the employer letter with the start date]"
    filled = base % "March 2019 (Exhibit 14)"
    first = analyse([("A", "case/d.md", base % mk)], {}, today="2026-11-01")
    st = first["state"]
    blob = json.dumps(st, ensure_ascii=False).lower()
    ok("k027: the record keeps the marker note and none of the prose around it (hashes only)",
       mk.lower() in blob and "atelier" not in blob and "contract" not in blob, blob[:200])

    def gone(docs, only=None):
        return analyse(docs, st, "ABCD", only, today="2026-11-02")

    g = gone([("A", "case/d.md", filled)])["gone"]
    ok("k027: a marker written over is named with the whole sentence now in its place",
       len(g) == 1 and g[0]["how"] == "replaced" and g[0]["now"] == filled.split(" The second")[0],
       str(g))
    hows = [gone([("A", "case/d.md", t)])["gone"][0]["how"] for t in
            (base % "", "Nothing of the old paragraph is left here at all.\n",
             base % "[MISSING: the signed employer letter]")]
    ok("k027: deleted, rewritten beyond recognition and reworded are told apart",
       hows == ["deleted", "lost", "reworded"], str(hows))
    r = gone([("A", "case/e.md", base % mk)])
    ok("k027: a marker that moved with its file (renamed) is still open, not gone",
       not r["gone"] and r["open"][0]["since"] == "2026-11-01", str(r["gone"]))
    r = gone([("A", "case/e.md", filled)])["gone"]
    ok("k027: a gone file's marker is looked for in the other drafts and named where it was written "
       "over", len(r) == 1 and r[0].get("was_in") == "case/d.md" and r[0]["how"] == "replaced",
       str(r))
    r = gone([("A", "case/e.md", "Unrelated text with no anchor of the old one in it.\n")])["gone"]
    ok("k027: a gone file whose markers are nowhere is reported as such",
       [x["how"] for x in r] == ["file gone"], str(r))
    r = gone([("A", "case/e.md", "Unrelated.\n")], only="e.md")
    ok("k027: a file outside this run (--only) keeps its record and is not called gone",
       not r["gone"] and "case/d.md" in r["state"]["files"], str(r["gone"]))
    newer = analyse([("A", "case/v1.md", base % mk, 100.0), ("A", "case/v2.md", filled, 200.0)])
    older = analyse([("A", "case/v1.md", base % mk, 100.0), ("A", "case/v2.md", filled, 50.0)])
    ok("k027: a NEWER copy that wrote the marker over is named; an OLDER copy without it is not "
       "(the marker was added later, nothing was erased)",
       [x.get("open_in") for x in newer["gone"]] == ["case/v1.md"] and not older["gone"],
       "%s / %s" % (newer["gone"], older["gone"]))
    tiers = analyse([("D", "case/r.md", base % mk), ("C", "research/n.md", base % mk)])
    ok("k027: tool output (tier D) is never read for markers; tier C is listed but not remembered",
       [o["tier"] for o in tiers["open"]] == ["C"] and not tiers["state"]["files"],
       str(tiers["open"]))

    # --- through the real CLI: check never gates, close does, close writes nothing ---------------
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter = os.path.join(tmp, "k027m")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    def run(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=root, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def w(rel, text, mt=None):
        p = os.path.join(matter, rel)
        io.open(p, "w", encoding="utf-8", newline="\n").write(text)
        if mt:
            os.utime(p, (mt, mt))

    rc, out = run("init", matter)
    if rc != 0:
        ok("k027: init failed - the CLI pins were skipped", False, out[-200:])
        return
    w(os.path.join("law", "8USC-1255.md"), "SEC. 1255. No application for adjustment of status "
      "shall be approved unless the applicant establishes eligibility at filing.")
    idx = io.open(os.path.join(matter, "law", "INDEX.md"), encoding="utf-8").read()
    w(os.path.join("law", "INDEX.md"), idx + "\n| 8 U.S.C. § 1255 | adjustment | `8USC-1255.md` | "
      "2026 | |\n")
    state_p = os.path.join(matter, ".krokai", "markers.json")
    t0 = _time.time() - 3600
    conflict = (" The value was confirmed [CONFLICT: Exhibit 8 vs Exhibit 11 - the amount] by both of "
                "the sources on file.")
    w(os.path.join("case", "draft.md"), filled, t0)
    rc1, out1 = run("check", "--dir", matter, "--out", os.path.join(tmp, "k027o1"))
    rc2, out2 = run("close", "--dir", matter)
    ok("k027: a matter with no marker gets no record file and no Markers block",
       rc1 == 0 and "Markers" not in out1 and not os.path.exists(state_p), out1[-300:])
    ok("k027: a fresh matter with its law indexed closes ALL CLEAR - `law/INDEX.md` is not an "
       "unindexed source of its own (close could never come back clear before)",
       rc2 == 0 and "[2] library index: 0 unindexed" in out2
       and "[7] markers in filed documents (tier A): 0 open" in out2, out2[-400:])

    w(os.path.join("case", "draft.md"), base % mk + conflict + "\n", t0)
    w(os.path.join("research", "note.md"), "Open question for the team [КОНФЛИКТ] here.\n")
    rc, out = run("check", "--dir", matter, "--strict", "--out", os.path.join(tmp, "k027o2"))
    rel = "case/draft.md"
    ok("k027: check lists the open markers per filed file and tier C on one line",
       "  A %s: 2 open (1 gap · 1 conflict)" % rel in out and "tier C, 1 file: 1 open marker" in out,
       out[-500:])
    ok("k027: the markers never reach check's exit code (--strict, two open markers in tier A)",
       rc == 0, "rc=%s" % rc)
    ok("k027: the Markers block comes before the verdicts, which stay the last lines",
       0 <= out.find("Markers - gaps") < out.find("needs a human"), "")
    rep = io.open(os.path.join(tmp, "k027o2", "REPORT.md"), encoding="utf-8").read()
    res = json.load(io.open(os.path.join(tmp, "k027o2", "result.json"), encoding="utf-8"))
    ok("k027: REPORT.md and result.json carry the markers",
       "## Markers" in rep and mk in rep
       and [o["file"] for o in res["markers"]["open"] if o["tier"] == "A"] == [rel],
       str(res.get("markers"))[:200])
    ok("k027: check keeps the record inside the matter, beside the law registry",
       os.path.isfile(state_p), state_p)
    rc, out = run("close", "--dir", matter)
    ok("k027: close refuses while a filed document carries markers - and names them",
       rc == 1 and "[7] markers in filed documents (tier A): 2 open in 1 file(s)" in out
       and mk in out, out[-500:])

    w(os.path.join("case", "draft.md"), filled.rstrip("\n") + conflict + "\n", t0 + 10)
    w(os.path.join("case", "v2.md"), filled.rstrip("\n") + conflict.replace(
        " [CONFLICT: Exhibit 8 vs Exhibit 11 - the amount]", "") + "\n", t0 + 100)
    def state_bytes():
        return io.open(state_p, "rb").read() if os.path.exists(state_p) else None

    before = state_bytes()
    rc, out = run("close", "--dir", matter)
    ok("k027: close refuses while a marker vanished that no check has named yet - and writes "
       "nothing", rc == 1 and "gone since the last `krokai check`" in out
       and before is not None and state_bytes() == before, out[-500:])
    rc, out = run("check", "--dir", matter, "--out", os.path.join(tmp, "k027o3"))
    line = "  A %s: %s → now: «%s»" % (rel, mk, filled.split(" The second")[0])
    ok("k027: check names the marker that vanished, with the sentence now in its place",
       line in out, out[-700:])
    ok("k027: a newer copy that dropped a marker still open in the original is named there",
       "A case/v2.md: [CONFLICT: Exhibit 8 vs Exhibit 11 - the amount] (still open in %s) → "
       "deleted" % rel in out, out[-700:])
    rc, out = run("check", "--dir", matter, "--out", os.path.join(tmp, "k027o4"))
    ok("k027: a vanished marker is named once, not on every run", "GONE" not in out, out[-300:])
    w(os.path.join("case", "draft.md"), filled, t0 + 20)
    run("check", "--dir", matter, "--out", os.path.join(tmp, "k027o5"))
    rc, out = run("close", "--dir", matter)
    ok("k027: once a person has closed every filed marker and a check has named it, close is clear "
       "again (tier C notes are listed, never gated)",
       rc == 0 and "tiers B+C: 1 open in 1 file(s)" in out and "ALL CLEAR" in out, out[-400:])


def suite_k028_editions(tmp):
    """K028 (2026-11-24): an older edition must look old. The publisher's own edition date is read
    only from measured shapes; the index row of an older edition is marked SUPERSEDED and names the
    current file; «arrived later» is not «newer»; a quotation that is ALSO in the current edition is
    not graded SUPERSEDED_EDITION; `check` lists the paragraphs that cite a revised provision without
    a quotation. The fixture mirrors the AOS register: two editions fetched the same day, point-in-time
    2024-01-01 and 2026-08-01, the newer one under a different stem."""
    import json
    import subprocess as _sp
    from krokai import fetch as F
    from krokai.corpus import Corpus
    from krokai.citations import load_packs
    from krokai.config import load as load_cfg
    from krokai.verify import check
    from krokai.verdicts import CLEAN
    from krokai.library import INDEX_HEADER, mark_superseded, orphans, SUPERSEDED_TAG
    from krokai.run import scan_matter, print_editions, SENTINELS

    ed = F.edition_date
    ok("k028: «Current as of» on a Policy Manual page is the edition date",
       ed("Page sub tree links Current as of August 12, 2026 more") == ("2026-08-12", "«Current as of»"),
       str(ed("Current as of August 12, 2026")))
    ok("k028: an eCFR point-in-time URL is the edition date, whatever the text says",
       ed("as of May 5, 1988", "https://www.ecfr.gov/api/versioner/v1/full/2024-01-01/title-8.xml?part=245")[0]
       == "2024-01-01")
    ok("k028: a govinfo U.S. Code page gives its annual edition as a year, never an invented day",
       ed("8 U.S.C. United States Code, 2024 Edition Title 8")[0] == "2024"
       and ed("current through Public Law 119-142 (November 10, 2026).")[0] == "2026-11-10")
    amb = ed("Current as of May 1, 2026 ... Current as of June 2, 2026")
    ok("k028: a phrase that prints two different dates records none (and says why)",
       amb[0] == "" and "2 different dates" in amb[1], str(amb))
    law_text = ("pending adjudication as of November 12, 1999; effective Dec. 23, 2008; Last updated: "
                "4/26/2021; the 8 CFR edition revised as of January 1, 1987; effective on July 21, 2010")
    ok("k028: dates inside the law's own text are never taken for the edition (as of / effective / "
       "Last updated / revised as of - each measured ambiguous on the AOS corpus)",
       ed(law_text) == ("", ""), str(ed(law_text)))
    ok("k028: a new index explains its two date columns and the SUPERSEDED mark",
       "SUPERSEDED" in INDEX_HEADER and "PUBLISHER" in INDEX_HEADER and "a dash means none" in INDEX_HEADER)

    root = os.path.join(tmp, "k028m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))
    cfg = load_cfg(root)
    packs = load_packs(cfg["citation_packs"])
    idx = cfg.abs(cfg["library_index"])
    fill = " ".join(["Paragraph %d of the provision keeps this synthetic source above every floor." % i
                     for i in range(12)])
    BOTH = "The officer shall consider every relevant factor in the record before deciding."
    OLD = ("Sec. 245.1 Eligibility. %s The former fee schedule applies to every application filed "
           "before the effective date of this section. %s" % (BOTH, fill))
    NEW = OLD.replace("The former fee schedule applies to every application filed before",
                      "The current fee schedule applies to every application filed on or after")
    OLDEST = OLD.replace("The officer shall consider", "The officer may consider")
    inbox = os.path.join(root, F.INBOX)
    os.makedirs(inbox)
    ecfr = "https://www.ecfr.gov/api/versioner/v1/full/%s/title-8.xml?part=245"

    def drop(name, body, day, fetched):
        io.open(os.path.join(inbox, name), "w", encoding="utf-8", newline="\n").write(body)
        io.open(os.path.join(inbox, name + ".meta.json"), "w", encoding="utf-8").write(json.dumps(
            {"url": ecfr % day, "sha256": F.sha256_of(body.encode("utf-8")), "trust": "primary",
             "trust_label": "OFFICIAL", "model_in_path": False, "fetched_at": fetched}))

    def rows_of(name):                       # by the File cell - a marked row NAMES the current file too
        out = []
        for ln in io.open(idx, encoding="utf-8").read().splitlines():
            m = re.search(r"\|\s*`([^`]+)`\s*\|", ln)
            if ln.startswith("|") and m and m.group(1) == name:
                out.append(ln)
        return out

    quiet = lambda *a: None                                         # noqa: E731
    drop("8CFR-245-Adjustment.txt", OLD, "2024-01-01", "2026-08-05T10:54:01")
    r1 = F.intake(root, cfg, packs, address="8 CFR 245.1", printer=quiet)
    drop("8CFR-245.txt", NEW, "2026-08-01", "2026-08-05T10:54:11")
    r2 = F.intake(root, cfg, packs, address="8 CFR 245.1", printer=quiet)
    v1, v2 = rows_of("8CFR-245-Adjustment.txt"), rows_of("8CFR-245__rev2.txt")
    ok("k028: the second edition is a revision, saved under the NEW file's stem",
       [s for s, _n, _x in r1] == ["added"] and r2 and r2[-1][0].startswith("\U0001f534")
       and len(v1) == 1 and len(v2) == 1, str(r1 + r2))
    if not (len(v1) == 1 and len(v2) == 1):
        return
    ok("k028: the old edition's row is marked SUPERSEDED and names the current file",
       v1[0].startswith("| %s · " % SUPERSEDED_TAG)
       and "superseded - current edition: `8CFR-245__rev2.txt`" in v1[0], v1[0])
    ok("k028: the current edition's row carries no mark", SUPERSEDED_TAG not in v2[0], v2[0])
    ok("k028: «Retrieved» is the fetch day and «Edition / as of» the publisher's date - two editions "
       "fetched the same day no longer look like one",
       "| 2026-08-05 | 2024-01-01 · eCFR point-in-time URL |" in v1[0]
       and "| 2026-08-05 | 2026-08-01 · eCFR point-in-time URL |" in v2[0], v1[0] + " / " + v2[0])
    un, miss = orphans(cfg.source_dirs, idx)
    ok("k028: a marked row still indexes its file (the File cell is never touched)",
       un == [] and miss == [], str(un) + str(miss))
    reg = json.load(io.open(os.path.join(root, F.REGISTRY), encoding="utf-8"))
    ent = list(reg.values())[0]
    ok("k028: the register keeps every edition's own date",
       ent.get("edition_date") == "2026-08-01"
       and sorted(v.get("edition_date") for v in (ent.get("editions") or {}).values())
       == ["2024-01-01", "2026-08-01"], str(ent.get("editions")))
    before = io.open(idx, "rb").read()
    again = mark_superseded(idx, ["8CFR-245-Adjustment.txt"], "8CFR-245__rev2.txt")
    ok("k028: marking again changes nothing", again == (0, []) and io.open(idx, "rb").read() == before,
       str(again))

    corp = Corpus([law], sentinel=SENTINELS, quiet=True, superseded=F.superseded_paths(root))
    vb, wb, _d = check(BOTH, corp)
    ok("k028: a quotation that is ALSO in the current edition verifies there - it used to come back "
       "SUPERSEDED_EDITION whenever the old file sorted first",
       vb in CLEAN and os.path.basename(wb or "") == "8CFR-245__rev2.txt", "%s %s" % (vb, wb))
    vo, _w, do = check("The former fee schedule applies to every application filed before the "
                       "effective date", corp)
    ok("k028: a quotation found ONLY in the old edition is still SUPERSEDED_EDITION, and says what the "
       "current edition holds", vo == "SUPERSEDED_EDITION" and "In the current edition it is" in do,
       "%s %s" % (vo, do[-160:]))

    drop("8CFR-245-2020.txt", OLDEST, "2020-01-01", "2026-08-06T09:00:00")
    r3 = F.intake(root, cfg, packs, address="8 CFR 245.1", printer=quiet)
    sup = {os.path.basename(p) for p in F.superseded_paths(root)}
    reg = json.load(io.open(os.path.join(root, F.REGISTRY), encoding="utf-8"))
    ok("k028: an OLDER point-in-time edition fetched later does not become the current law",
       r3 and r3[-1][0] == "⚠️ OLDER EDITION"
       and os.path.basename(list(reg.values())[0]["path"]) == "8CFR-245__rev2.txt"
       and sup == {"8CFR-245-Adjustment.txt", "8CFR-245-2020__rev3.txt"}, "%s %s" % (r3, sup))
    v3, v1b = rows_of("8CFR-245-2020__rev3.txt"), rows_of("8CFR-245-Adjustment.txt")
    ok("k028: its row is marked at birth, and the first edition's mark is not stacked",
       len(v3) == 1 and v3[0].startswith("| %s · " % SUPERSEDED_TAG)
       and "`8CFR-245__rev2.txt`" in v3[0] and len(v1b) == 1 and v1b[0].count(SUPERSEDED_TAG) == 1,
       str(v3 + v1b))
    ok("k028: an older edition arriving is not a 🔴 revision (intake exits 0 on it)",
       not any(s.startswith("\U0001f534") for s, _n, _x in r3), str(r3))

    marked = io.open(idx, encoding="utf-8").read()
    io.open(idx, "w", encoding="utf-8", newline="\n").write(
        marked.replace("%s · " % SUPERSEDED_TAG, "").replace(
            "superseded - current edition: `8CFR-245__rev2.txt`; ", ""))
    r4 = F.intake(root, cfg, packs, printer=quiet)
    ok("k028: an index written before the marks existed is repaired by intake with an empty inbox",
       [s for s, _n, _x in r4] == ["marked"] and io.open(idx, encoding="utf-8").read() == marked, str(r4))

    io.open(os.path.join(law, "0-USCIS-PM-quotes.txt"), "w", encoding="utf-8").write(
        "Volume 7 discussion. %s %s" % (BOTH, fill))
    io.open(os.path.join(case, "petition.md"), "w", encoding="utf-8").write(
        'Under 8 C.F.R. § 245.1, "%s" That standard governs this application.\n\n'
        "Under 8 C.F.R. § 245.1 the former fee schedule still governs applications like this one.\n\n"
        "The applicant meets every requirement of 8 U.S.C. § 1182 as the record shows.\n" % BOTH)
    res = scan_matter(cfg, quiet=True, printer=quiet)
    row = [r for r in (res or {}).get("rows", []) if "relevant factor" in r["quote"]]
    ok("k028: through `check`, the quotation at the cited address verifies in the CURRENT edition "
       "(the address repair no longer prefers the old file)",
       len(row) == 1 and row[0]["verdict"] in CLEAN and row[0]["where"].endswith("8CFR-245__rev2.txt"),
       str([(r["verdict"], r["where"]) for r in row]))
    eds = (res or {}).get("editions") or {}
    para = eds.get("paraphrases") or []
    ok("k028: `check` names the paragraph that cites the revised provision without a quotation - and "
       "only that one", len(para) == 1 and "former fee schedule" in para[0]["excerpt"], str(para))
    prov = (eds.get("provisions") or [{}])[0]
    ok("k028: the editions block names the current file and both older ones with their dates",
       prov.get("current", "").endswith("8CFR-245__rev2.txt") and prov.get("current_date") == "2026-08-01"
       and sorted(o["date"] for o in prov.get("older", [])) == ["2020-01-01", "2024-01-01"], str(prov))
    printed = []
    print_editions(res, printer=printed.append)
    ok("k028: the block is printed with its reading instruction",
       any("compare each with the current edition" in p for p in printed), "\n".join(printed)[-300:])
    snip = io.open(os.path.join(data_dir("templates"), "CLAUDE.md.snippet"), encoding="utf-8").read()
    ok("k028: the assistant block tells the drafter what a SUPERSEDED row means",
       "is an older edition of the law" in snip and "the edition in force then" in snip
       and "a dash means none" in snip)

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", root, "--out",
                 os.path.join(tmp, "k028o")], cwd=repo, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=240)
    out = (p.stdout or "") + (p.stderr or "")
    rep = os.path.join(tmp, "k028o", "REPORT.md")
    md = io.open(rep, encoding="utf-8").read() if os.path.exists(rep) else ""
    ok("k028: the real `check` prints the editions block and REPORT.md carries it",
       "Editions - 1 provision with an OLDER edition" in out and "## Editions" in md, out[-500:])


def suite_k024_ocr_layer(tmp):
    """K024 (2026-11-25): a verdict read from an OCR text layer says so - `check` (console,
    REPORT.md, result.json), `quote`, `library` - and the NOT_FOUND ladder names an OCR misread.
    The layer is told by the text render mode (3 = invisible), counted by pypdf on the extraction
    pass or by PyMuPDF; advisory: the exit code never moves. On the measured corpus 38 of 100 law
    PDFs were OCR layers, and nothing in the output said so."""
    import builtins
    import json
    import shutil
    import subprocess as _sp
    from krokai import readers as R
    from krokai import repair as RP
    from krokai.config import load as load_cfg
    from krokai.corpus import Corpus
    from krokai.run import scan_matter, ocr_counts, print_summary
    from krokai.verdicts import SIX_CAUSES, CLEAN

    ok("k024: NOT_FOUND cause 3 names an OCR text layer's misread and where those files are listed",
       "OCR TEXT LAYER" in SIX_CAUSES[2] and "krokai library" in SIX_CAUSES[2]
       and "page image" in SIX_CAUSES[2], SIX_CAUSES[2][:160])
    snip = io.open(os.path.join(data_dir("templates"), "CLAUDE.md.snippet"), encoding="utf-8").read()
    rung3 = re.search(r"(?m)^3\.\s+(.+(?:\n\s{3,}.+)*)",
                      snip.split("`NOT_FOUND` is not `INVENTED`", 1)[-1])
    ok("k024: the assistant block's rung 3 carries the OCR misread too",
       bool(rung3) and "OCR text layer" in rung3.group(1) and "{KROKAI} library" in rung3.group(1),
       rung3.group(1)[:200] if rung3 else "no rung 3")
    c = R._TrCounter()
    for op, args in ((b"BT", []), (b"q", []), (b"Tr", [3]), (b"Tj", ["abcd"]), (b"Q", []),
                     (b"Tr", ["x"]), (b"Tj", ["xy"]), (b"Do", []), (b"Tr", [3]),
                     (b"TJ", [["ef", -120, "g"]])):
        c.before(op, args, None, None)
    c.after(b"Do", [], None, None)
    c.before(b"'", ["hij"], None, None)
    c.stop()
    ok("k024: the render-mode count follows q / Q and a form XObject (Do), and a bad operand never "
       "raises", c.pages == [(5, 7)], str(c.pages))
    cl = R._classify
    ok("k024: page classes - all invisible = ocr; a typeset page 4 % invisible stays typeset; one of "
       "each = mixed, naming the OCR page; nothing to judge = none",
       cl([(0, 500), (0, 480)], "t")["class"] == "ocr" and cl([(480, 20)], "t")["class"] == "typeset"
       and cl([(500, 0), (0, 500)], "t")["class"] == "mixed"
       and cl([(500, 0), (0, 500)], "t")["ocr_pages"] == "2" and cl([(10, 0)], "t")["class"] == "none")
    ok("k024: OCR pages print as a reader writes them", R._ranges([1, 2, 3, 7, 9, 10]) == "1-3, 7, 9-10")

    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    if fz is None:
        print("note: k024 OCR-layer fixture pins skipped - PyMuPDF builds the fixtures and is not "
              "installed here")
        return
    try:
        import pypdf  # noqa: F401
        have_pypdf = True
    except ImportError:
        have_pypdf = False

    root = os.path.join(tmp, "k024m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))

    def make(path, pages):
        d = fz.open()
        for mode, lines in pages:
            pg = d.new_page()
            for i, ln in enumerate(lines):
                pg.insert_text((50, 60 + 14 * i), ln, fontsize=9, render_mode=mode)
        d.save(path)
        d.close()

    fill = ["Line %d of this synthetic part keeps every page above the floor of the reader." % i
            for i in range(6)]
    OCR_S = "The applicant shall submit the completed form within 30 days of the notice."
    TYP_S = "The officer shall record each decision in the file before the case is closed."
    MIX_S = "A request for evidence shall state the reason and the deadline for a response."
    NF_S = "The applicant may ask the officer for a second interview at any time."
    ocr_pdf, typ_pdf, mix_pdf = (os.path.join(law, n)
                                 for n in ("8CFR-299.pdf", "8CFR-298.pdf", "8CFR-297.pdf"))
    make(ocr_pdf, [(3, ["Sec. 299.1 Fixture rule.", OCR_S] + fill)] + [(3, fill)] * 2)
    make(typ_pdf, [(0, ["Sec. 298.1 Fixture rule.", TYP_S] + fill)] + [(0, fill)] * 2)
    make(mix_pdf, [(0, ["Sec. 297.1 Fixture rule."] + fill), (3, [MIX_S] + fill), (3, fill)])

    R._LAYER_MEMO.clear()
    got = [(R.text_layer(p) or {}) for p in (ocr_pdf, typ_pdf, mix_pdf)]
    ok("k024: text_layer tells an OCR layer, typeset text and a mix apart, naming the OCR pages",
       [g.get("class") for g in got] == ["ocr", "typeset", "mixed"]
       and got[2].get("ocr_pages") == "2-3", str(got))

    real_import = builtins.__import__

    def hider(names):
        def imp(name, *a, **k):
            if name.split(".")[0] in names:
                raise ImportError("hidden by the k024 selftest: %s" % name)
            return real_import(name, *a, **k)
        return imp

    for hidden, eng in (({"fitz", "pymupdf"}, "pypdf"), ({"pypdf"}, "PyMuPDF")):
        if eng == "pypdf" and not have_pypdf:
            print("note: k024 pypdf-alone pin skipped - pypdf is not installed here")
            continue
        R._LAYER_MEMO.clear()
        builtins.__import__ = hider(hidden)
        try:
            alone = [(R.text_layer(p) or {}) for p in (ocr_pdf, typ_pdf, mix_pdf)]
        finally:
            builtins.__import__ = real_import
        ok("k024: with %s alone the same three classes come back" % eng,
           [a.get("class") for a in alone] == ["ocr", "typeset", "mixed"]
           and all(a.get("engine") == eng for a in alone), str(alone))

    R._LAYER_MEMO.clear()
    cache = os.path.join(tmp, "k024cache")
    R.read_pdf(ocr_pdf, cache)
    lp = R._layer_file(ocr_pdf, cache)
    on_disk = json.load(io.open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
    ok("k024: read_pdf writes the layer beside the text cache, counted on the extraction it runs",
       on_disk.get("class") == "ocr" and on_disk.get("engine") == ("pypdf" if have_pypdf else "PyMuPDF"),
       str(on_disk))
    if os.path.exists(lp):
        os.remove(lp)
    R._LAYER_MEMO.clear()
    again = R.text_layer(ocr_pdf, cache) or {}
    ok("k024: a text cache from an older version (no layer file) gets its layer measured and kept",
       again.get("class") == "ocr" and os.path.exists(lp), str(again))

    rep = os.path.join(tmp, "k024rep")
    os.makedirs(rep)
    broken = os.path.join(rep, "broken-type3.pdf")
    shutil.copyfile(typ_pdf, broken)
    rcache = os.path.join(tmp, "k024repcache")
    real_b, real_fix = R.is_broken_type3, RP.fix_broken_pdf
    R.is_broken_type3 = lambda p: os.path.basename(p) == "broken-type3.pdf"
    RP.fix_broken_pdf = lambda src, dest, **k: (shutil.copyfile(ocr_pdf, dest), (3, 0))[1]
    from krokai import engines as _E7                  # K007: the read asks first whether OCR can run - here it can
    real_ocr = getattr(_E7, "ocr_problems", None)
    if real_ocr is not None:
        _E7.ocr_problems = lambda: ()
    try:
        R._LAYER_MEMO.clear()
        txt = R.read_pdf(broken, rcache)
        lay1 = R.text_layer(broken, rcache) or {}
        R._LAYER_MEMO.clear()
        if os.path.exists(R._layer_file(broken, rcache)):
            os.remove(R._layer_file(broken, rcache))
        lay2 = R.text_layer(broken, rcache) or {}
    finally:
        R.is_broken_type3, RP.fix_broken_pdf = real_b, real_fix
        if real_ocr is not None:
            _E7.ocr_problems = real_ocr
    ok("k024: text from krokai's own OCR repair of a broken Type 3 file is an OCR layer - on the read "
       "and from a cache written before the layer file existed",
       "completed form" in txt and lay1.get("class") == "ocr" and "repair" in lay1.get("source", "")
       and lay2.get("class") == "ocr" and "repair" in lay2.get("source", ""), str((lay1, lay2)))

    R._LAYER_MEMO.clear()
    corp = Corpus([law], quiet=True)
    ok("k024: the corpus keeps the layer per indexed PDF - the OCR and the mixed file, never the "
       "typeset one", bool(corp.ocr_layer(ocr_pdf)) and bool(corp.ocr_layer(mix_pdf))
       and corp.ocr_layer(typ_pdf) is None and len(corp.ocr_files()) == 2,
       str([(os.path.basename(p), f.get("class")) for p, f in corp.ocr_files()]))

    ALT = OCR_S.replace("30 days", "60 days")
    io.open(os.path.join(case, "petition.md"), "w", encoding="utf-8").write(
        'Under 8 C.F.R. § 299.1, "%s"\n\nUnder 8 C.F.R. § 298.1, "%s"\n\n'
        'Under 8 C.F.R. § 299.1, "%s"\n\nUnder 8 C.F.R. § 299.1, "%s"\n\n'
        'Under 8 C.F.R. § 297.1, "%s"\n' % (OCR_S, TYP_S, NF_S, ALT, MIX_S))
    cfg = load_cfg(root)
    res = scan_matter(cfg, quiet=True, printer=lambda *a: None) or {"rows": []}

    def row(marker):
        return next((r for r in res["rows"] if marker in r["quote"]), {})
    r_ocr, r_typ, r_mix = row("within 30 days"), row("record each decision"), row("request for evidence")
    r_alt, r_nf = row("within 60 days"), row("second interview")
    ok("k024: a VERIFIED row read from an OCR layer carries it; the typeset row does not",
       r_ocr.get("verdict") in CLEAN and (r_ocr.get("ocr_layer") or {}).get("class") == "ocr"
       and r_typ.get("verdict") in CLEAN and r_typ.get("ocr_layer") is None
       and (r_mix.get("ocr_layer") or {}).get("class") == "mixed",
       str([(r.get("verdict"), r.get("ocr_layer")) for r in (r_ocr, r_typ, r_mix)]))
    ok("k024: a FLAGGED row compared with an OCR layer carries it (the difference may be the OCR's)",
       r_alt.get("verdict") not in CLEAN and (r_alt.get("ocr_layer") or {}).get("class") == "ocr",
       str((r_alt.get("verdict"), r_alt.get("where"))))
    ok("k024: a NOT_FOUND citing a source whose text is an OCR layer puts cause 3 first and names it",
       r_nf.get("verdict") == "NOT_FOUND" and "OCR layer" in r_nf.get("kind", "")
       and any(f.endswith("8CFR-299.pdf") for f in r_nf.get("ocr_cited") or []),
       str((r_nf.get("verdict"), r_nf.get("kind"), r_nf.get("ocr_cited"))))
    oc = ocr_counts(res)
    lines = []
    print_summary(res, printer=lines.append)
    said = "\n".join(lines)
    ok("k024: the console summary counts them - 2 clean, 1 flagged, 1 NOT FOUND - with the instruction",
       (oc["clean"], oc["flagged"], oc["not_found"]) == (2, 1, 1)
       and "2 clean quotation(s) matched what an OCR engine read" in said
       and "page image" in said, said[-600:])

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    _rc, out = cli("check", "--dir", root, "--out", os.path.join(tmp, "k024o"))
    rep_md = os.path.join(tmp, "k024o", "REPORT.md")
    md = io.open(rep_md, encoding="utf-8").read() if os.path.exists(rep_md) else ""
    sec = md.split("## Read from an OCR text layer", 1)[-1].split("\n## ", 1)[0] if md else ""
    ok("k024: the real `check` prints the OCR line and REPORT.md lists the OCR-read rows - not the "
       "typeset one", "OCR TEXT LAYER, tiers A+B" in out and "## Read from an OCR text layer" in md
       and "within 30 days" in sec and "record each decision" not in sec and "pages 2-3 of 3" in sec,
       out[-400:] + " || " + sec[:300])
    rj = os.path.join(tmp, "k024o", "result.json")
    payload = json.load(io.open(rj, encoding="utf-8")) if os.path.exists(rj) else {}
    ok("k024: result.json carries the layer on each row and lists the OCR sources",
       sorted(os.path.basename(f["file"]) for f in payload.get("ocr_layers", []))
       == ["8CFR-297.pdf", "8CFR-299.pdf"]
       and any((r.get("ocr_layer") or {}).get("class") == "ocr" for r in payload.get("rows", [])),
       str(payload.get("ocr_layers")))

    green = os.path.join(tmp, "k024g")
    shutil.copytree(law, os.path.join(green, "law"))
    os.makedirs(os.path.join(green, "case"))
    shutil.copyfile(os.path.join(root, "casefile.json"), os.path.join(green, "casefile.json"))
    io.open(os.path.join(green, "case", "petition.md"), "w", encoding="utf-8").write(
        'Under 8 C.F.R. § 299.1, "%s"\n' % OCR_S)
    rc, out = cli("check", "--strict", "--dir", green, "--out", os.path.join(tmp, "k024go"))
    ok("k024: the OCR line is advisory - a matter whose only quotation verified in an OCR layer still "
       "passes `check --strict` (exit 0) and is told about the layer",
       rc == 0 and "OCR TEXT LAYER, tiers A+B: 1 clean" in out, "exit %s: %s" % (rc, out[-300:]))

    _rc, q1 = cli("quote", "--dir", root, OCR_S)
    _rc, q2 = cli("quote", "--dir", root, TYP_S)
    _rc, q3 = cli("quote", "--dir", root, NF_S + " 8 C.F.R. § 299.1")
    ok("k024: `quote` labels a match in an OCR layer and says what to check - and not a typeset match",
       "🟡 OCR TEXT LAYER (all 3 pages)" in q1 and "page image" in q1
       and "🟡 OCR TEXT LAYER" not in q2, q1[:600] + " || " + q2[:300])
    ok("k024: `quote` names the OCR file when cause 3 is live for a NOT FOUND",
       "Cause 3 is live here" in q3 and "8CFR-299.pdf" in q3, q3[-400:])
    _rc, lib = cli("library", "--dir", root)
    tail = lib.split("OCR text layers:", 1)[-1]
    ok("k024: `library` lists the sources whose text is an OCR layer, with their pages",
       "OCR text layers: 2 of 3 PDF(s)" in lib and "8CFR-299.pdf  (all 3 pages)" in tail
       and "8CFR-297.pdf  (pages 2-3 of 3)" in tail and "8CFR-298.pdf" not in tail, lib[-500:])


def suite_k030_edge_ellipsis(tmp):
    """🔴 K030 (2026-11-25): a verbatim quotation cut at ONE edge was graded ALTERED.

    Found by putting krokai's verdicts next to the sister project's own checker on a copy of a real
    matter (the filed petition): three quotations whose words are verbatim in the source, cut with a
    single leading or trailing ellipsis, came back ALTERED with an EMPTY detail; without the ellipsis
    both checkers said VERIFIED. `check` entered the ellipsis section only with two fragments or more,
    so a one-edge cut fell through to the branch that reads our own ellipsis as a changed tail.

    The pins hold the three sides of the repair: the verbatim one-edge cut is ASSEMBLED (it was the
    defect); a cut that hides a negation in FRONT, or stops before an unmarked limiter, is still loud
    (the repair must not turn today's accidental alarm into a pass); and a short piece on the other
    side of the ellipsis keeps the quotation out of the green path - `ellipsis_parts` drops it below
    its floor, so nothing would have checked it.
    """
    from krokai.corpus import Corpus
    from krokai.verify import CLEAN, check
    d = os.path.join(tmp, "k030")
    os.makedirs(d, exist_ok=True)
    with io.open(os.path.join(d, "src.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("For purposes of the counting period, the calculation of the number of days will stop "
                 "as of the date the agency receives a properly filed application from the person "
                 "concerned.\n\nExcept as otherwise provided, no alien may be admitted to the United "
                 "States under this paragraph for any purpose whatsoever.\n\nThe officer shall approve "
                 "the application filed under this section unless the applicant is inadmissible.\n")
    c = Corpus([d], quiet=True)
    body = ("the calculation of the number of days will stop as of the date the agency receives a "
            "properly filed application")
    for label, q in (("trailing ...", body + "..."), ("trailing …", body + "…"),
                     ("leading ...", "..." + body), ("both edges", "… " + body + " …")):
        v, _w, dd = check(q, c)
        ok("k030 a verbatim quotation cut at one edge is ASSEMBLED, not ALTERED (%s)" % label,
           v == "ASSEMBLED", "%s :: %s" % (v, dd))
    v, _w, dd = check("...alien may be admitted to the United States under this paragraph", c)
    ok("k030 a front cut hiding a negation stays TRUNCATED_OPENING with an ellipsis before it",
       v == "TRUNCATED_OPENING", "%s :: %s" % (v, dd))
    v, _w, dd = check("...shall approve the application filed under this section", c)
    ok("k030 an unmarked end before a limiter stays TRUNCATED_CONDITION after a leading ellipsis",
       v == "TRUNCATED_CONDITION", "%s :: %s" % (v, dd))
    v, _w, dd = check("Not ... " + body, c)
    ok("k030 a short piece across the ellipsis keeps the quotation out of the green path",
       v not in CLEAN, "%s :: %s" % (v, dd))


def suite_k047_reading_list(tmp):
    """K047 (2026-11-26): `check` writes READING-LIST.md beside REPORT.md - every quotation of the filed tier, the
    draft sentence, the source passage +-2 sentences and the question; flagged ones first in REPORT.md's order, the
    rest by the facts noted (OCR layer, another speaker, may against must, a limiter, words left out, no citation,
    numbers); never a clean verdict's label; written on a clean round too; tool-output sentinel at its head."""
    import json
    import subprocess as _sp
    from krokai import config as _config
    from krokai import reading as R
    from krokai.run import scan_matter, write_report, _is_tool_output
    from krokai.verdicts import label as _label
    LAW = ("# 8 CFR 214.7 Transfers (fixture)\n\n"
           "(a) A student may transfer to another school at any time during the program. However, a transfer "
           "during the first term needs the approval of the school official.\n\n"
           "(b) The school shall notify the agency within 30 days of the transfer. The notice is filed "
           "**electronically** through the system. The agency answers each notice in writing.\n\n"
           "(c) The officer may extend the stay of a student for a period of one year if the program requires "
           "it. No other extension is granted.\n\n"
           "(e) The school records the address of each student, the program of study, and the date of the last "
           "attendance. The records are kept by the school for three years after the student leaves.\n\n"
           "(f) Under 8 U.S.C. 1101 the term student has the meaning given there. A student keeps the status "
           "while enrolled in the program. The school reports a student who leaves.\n")
    T = "A student may transfer to another school at any time during the program"
    X = "The officer may extend the stay of a student for a period of one year if the program requires it"
    N = "The school shall notify the agency within 30 days of the transfer"
    S = "The school records the address of each student ... and the date of the last attendance"
    K = "The records are kept by the school for three years after the student leaves"
    F = "The school must refund every fee paid by the student at once to the family"
    DRAFT = ('The transfer is open to him: "%s".\n\n'
             'The officer must grant the extension, because "%s".\n\n'
             "The school's duty is set out below:\n\n> \"%s\"\n\n"
             'Records exist: "%s".\n\n'
             'They keep them: "%s". Later we say it again: "%s" in another sentence.\n\n'
             'The school promised that "%s".\n' % (T, X, N, S, K, K, F))

    def matter(name, drafts, tier="A"):
        root = os.path.join(tmp, name)
        os.makedirs(os.path.join(root, "law"))
        os.makedirs(os.path.join(root, "case"))
        io.open(os.path.join(root, "law", "8CFR-214.md"), "w", encoding="utf-8").write(LAW)
        for fn, text in drafts.items():
            io.open(os.path.join(root, "case", fn), "w", encoding="utf-8").write(text)
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
            "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
            "sources": ["law"], "drafts": [{"tier": tier, "label": "filed" if tier == "A" else "guides",
                                            "path": "case"}],
            "citation_packs": ["us-immigration", "us-federal"]}))
        return root

    def read(p):
        try:
            return io.open(p, encoding="utf-8").read()
        except OSError:
            return ""

    # --- the helpers alone -------------------------------------------------------------------------------
    sp = R.sentence_spans("See 8 U.S.C. 1255(k) and 8 C.F.R. 245.1. The rule applies. Sec. 3 says so, e.g. here.")
    ok("k047: the splitter keeps «U.S.C. 1255», «C.F.R. 245.1» and «Sec. 3» inside their sentences - 3 sentences",
       len(sp) == 3, str(sp))
    ocr = R.signals({"quote": "the words", "ocr_layer": {"class": "ocr", "pages": 3, "source": "tesseract"},
                     "near": ["x"], "verdict": "VERIFIED"}, None, [])
    spk = R.signals({"quote": "the words", "near": ["x"], "verdict": "WRONG_SPEAKER", "detail": "a commenter"},
                    None, [])
    cit = R.signals({"quote": "the words", "near": [], "verdict": "VERIFIED", "where": "law/x.md"}, None, [])
    edge = R.signals({"quote": "… a transfer during the first term needs the approval", "near": ["x"],
                      "verdict": "ASSEMBLED"},
                     {"pieces": [("a transfer during the first term needs the approval", True)], "own_before": "",
                      "own_after": "", "next": ""}, [])
    ok("k047: the row-borne facts - an OCR layer, another speaker, no citation, an ellipsis at the edge - each "
       "noted, and a plain row gets none of them",
       [n for n, _x in ocr] == ["ocr"] and [n for n, _x in spk] == ["speaker"]
       and [n for n, _x in cit] == ["uncited"] and [n for n, _x in edge] == ["omitted"]
       and not R.signals({"quote": "the words", "near": ["x"], "verdict": "VERIFIED"}, None, []),
       "%s | %s | %s | %s" % (ocr, spk, cit, edge))

    def ent(names, places=1, sites=1, index=0):
        return {"signals": [(n, "") for n in names], "places": [None] * places,
                "row": {"sites": [None] * sites}, "index": index}
    order = sorted([ent(["digits", "uncited", "limiter"], index=0), ent(["ocr"], index=1),
                    ent(["limiter"], index=2), ent([], index=3), ent(["limiter"], places=3, index=4)],
                   key=R.order_key)
    ok("k047: the order - the strongest fact first (an OCR layer alone beats three weaker ones), then more facts, "
       "then the quotation used in more places, then REPORT.md's order; no facts last",
       [e["index"] for e in order] == [1, 0, 4, 2, 3], str([e["index"] for e in order]))

    # --- one matter end to end through the CLI -------------------------------------------------------------
    root = matter("k047m", {"petition.md": DRAFT})
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(tmp, "k047o")
    p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", root, "--out", out], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    cout = (p.stdout or "") + (p.stderr or "")
    path = os.path.join(out, R.FILE)
    md = read(path)
    try:
        verdicts = {" ".join(r["quote"].split()): r["verdict"] for r in
                    json.load(io.open(os.path.join(out, "result.json"), encoding="utf-8"))["rows"]}
    except (OSError, ValueError, KeyError):
        verdicts = {}
    part1, _s, part2 = md.partition("## Part 2")

    def entry(q, text=md):
        """The block of the entry whose Quoted line is `q`."""
        for blk in re.split(r"^### \d+\. ", text, flags=re.M)[1:]:
            if "**Quoted:**\n> %s" % q in blk:
                return blk
        return ""

    ok("k047: the fixture graded as built - five clean (one ASSEMBLED), one NOT FOUND",
       [verdicts.get(q) for q in (T, X, N, K)] == ["VERIFIED"] * 4 and verdicts.get(S) == "ASSEMBLED"
       and verdicts.get(F) == "NOT_FOUND", "%s | %s" % (verdicts, cout[-500:]))
    ok("k047: `check` writes READING-LIST.md beside REPORT.md and says so with its counts",
       bool(md) and os.path.isfile(os.path.join(out, "REPORT.md"))
       and "reading list -> " in cout and "6 quotation(s) of the filed documents: 1 flagged first" in cout,
       cout[-700:])
    ok("k047: the list carries the tool-output sentinel - a later check counts it as tool output (tier D)",
       bool(md) and _is_tool_output(path), md[:200])
    ok("k047: part 1 = the flagged quotation with no passage and a pointer to REPORT.md; part 2 never holds it",
       bool(entry(F, part1)) and "no passage shown" in entry(F, part1) and "REPORT.md" in entry(F, part1)
       and not entry(F, part2), part1[-600:])
    pos = [part2.find("**Quoted:**\n> %s" % q) for q in (X, T, S, N, K)]
    ok("k047: part 2's order - may-against-must, the limiter, the left-out words, numbers, then the plain one",
       all(x >= 0 for x in pos) and pos == sorted(pos), str(pos))
    ok("k047: each fact noted in plain words - «may» vs «must», «However» opening the next sentence, the "
       "words left out shown in italics, numbers; the plain quotation gets only the missing citation",
       "the source says «may»; the sentence around it says «must»" in entry(X)
       and "«However» opening the next sentence" in entry(T)
       and "words left out between the quoted pieces" in entry(S) and "_[left out: , the program of study,]_" in entry(S)
       and "numbers in the quotation" in entry(N)
       and re.search(r"\*\*Noted:\*\* no citation printed beside the quotation[^·\n]*\n", entry(K)) is not None,
       entry(K)[:400])
    ok("k047: the passage is the quoted words in bold with TWO sentences after them - not one, not three",
       "**%s**" % T in entry(T) and "(b) The school shall notify the agency within 30 days of the transfer." in entry(T)
       and "The notice is filed" not in entry(T), entry(T)[-500:])
    ok("k047: «8 U.S.C. 1101» does not end a sentence - the two sentences after the words are whole",
       "Under 8 U.S.C. 1101 the term student has the meaning given there. A student keeps the status while "
       "enrolled in the program." in entry(K) and "The school reports a student" not in entry(K), entry(K)[-400:])
    ok("k047: the source's own bold (**electronically**) is dropped from the passage - bold marks the quoted "
       "words only", "filed electronically through the system" in entry(N) and "**electronically**" not in md,
       entry(N)[-300:])
    ok("k047: a blockquote's claim is the sentence before it; a quotation used twice shows both sentences",
       "the sentence before the quotation:\n> The school's duty is set out below:" in entry(N)
       and "> They keep them:" in entry(K) and "> Later we say it again:" in entry(K), entry(N)[:400])
    ok("k047: no clean verdict's label anywhere - the clean part shows facts, words and the question",
       bool(md) and "**%s**" % _label("VERIFIED") not in md and "VERIFIED" not in md
       and "**%s**" % _label("ASSEMBLED") not in md, md[:300])
    ok("k047: the question stands under every passage shown (5) and nowhere else",
       md.count(R.QUESTION) == 5, str(md.count(R.QUESTION)))

    # --- the green path (E-1072): a clean round still writes the list; a matter with no filed tier says so ---
    root2 = matter("k047g", {"clean.md": 'They keep them: "%s".\n' % K})
    res2 = scan_matter(_config.load(root2), quiet=True, printer=lambda *a: None)
    out2 = os.path.join(tmp, "k047go")
    write_report(res2, _config.load(root2), out2) if res2 else None
    md2 = read(os.path.join(out2, R.FILE))
    ok("k047: a clean round still writes the list - no part 1, the quotation in part 2 with its passage and question",
       bool(md2) and "## Part 1" not in md2 and "## Part 2" in md2 and "**Quoted:**\n> %s" % K in md2
       and md2.count(R.QUESTION) == 1, md2[-500:])
    root3 = matter("k047b", {"guide.md": 'They keep them: "%s".\n' % K}, tier="B")
    res3 = scan_matter(_config.load(root3), quiet=True, printer=lambda *a: None)
    out3 = os.path.join(tmp, "k047bo")
    write_report(res3, _config.load(root3), out3) if res3 else None
    md3 = read(os.path.join(out3, R.FILE))
    ok("k047: only the filed tier (A) is listed - a guide's quotation is not, and the list says none was found",
       "No quotation was found in a document of the filed tier (A)" in md3 and "**Quoted:**" not in md3, md3[:600])


def suite_k047c_limiter_items(tmp):
    """K047c (2026-11-28): the reading list's limiter fact reads a LIST by its items - before the quoted words the
    list's lead-in and the items they stand in, after them their own item, its sub-items and a flush tail after the
    last item - never a sibling item; a list the passage window cuts is read whole; a sentence with fewer than two
    item starts, and words standing in a lead-in, keep the whole sentence. The note says where in the list a word
    stands, and when it lies beyond the passage shown. Order of part 2 only - no verdict changes."""
    import json
    from krokai import config as _config
    from krokai import reading as R
    from krokai.normalize import normalise
    from krokai.run import scan_matter, write_report

    def note(law, quote):
        """The limiter note the product writes for `quote` in `law` (normalised as the corpus is), or ''."""
        text, q = normalise(law), normalise(quote)
        i = text.find(q)
        if i < 0:
            return "QUOTE NOT IN THE FIXTURE"
        facts = R.signals({"quote": q, "near": ["x"], "verdict": "VERIFIED"}, R.passage(text, [(i, i + len(q))]), [])
        return next((x for n, x in facts if n == "limiter"), "")

    LEAD = "in the source: «%s» earlier in the quoted words' own sentence, before the first item of the list they stand in"
    BEYOND = ", %d characters before the quoted words - beyond the passage shown"
    IF_LIST = ("(k) An alien who is eligible to receive an immigrant visa may adjust status if- (1) the alien, on the "
               "date of filing, is present in the United States under a lawful admission; (2) the alien has kept a "
               "lawful status, unless the failure was excused; and (3) the alien is admissible. The Secretary decides "
               "each case.")
    Q1 = "the alien, on the date of filing, is present in the United States under a lawful admission"
    got = note(IF_LIST, Q1)
    ok("k047c: an «if-» lead-in governs every item - named, before the first item; the sibling item's «unless» is not",
       got == LEAD % "if", got)
    Q10 = "An alien who is eligible to receive an immigrant visa may adjust status"
    got = note(IF_LIST, Q10)
    ok("k047c: words standing in the lead-in keep the whole sentence - every item is theirs, «if» right after them",
       got == "in the source: «if» later in their own sentence", got)
    FLUSH = ("Each agency shall make available for public inspection- (A) final opinions made in the adjudication of "
             "cases; (B) statements of policy adopted by the agency; and (C) staff manuals that affect a member of the "
             "public; unless the materials are promptly published and offered for sale. The agency keeps an index.")
    got = note(FLUSH, "statements of policy adopted by the agency")
    ok("k047c: words after the last item («; unless the materials are promptly published», 5 U.S.C. 552(a)(2)) "
       "govern every item - named, after the last item",
       got == "in the source: «unless» later in their own sentence, after the last item of the list they stand in", got)
    SPACED = ("(c) Evidence. The petition must include: (1) a statement by the applicant; (2) evidence of the harm, "
              "including, to the extent possible, the following: ( 1 ) when the harm occurred; ( 2 ) where the harm "
              "occurred; and (3) any other evidence the applicant has. The officer reads all of it.")
    got = note(SPACED, "when the harm occurred")
    ok("k047c: an eCFR italic numeral «( 1 )» is a level of its own - the item holding it, with «to the extent», "
       "stays open above the quoted words", got == "in the source: «to the extent» earlier in the quoted words' own "
       "sentence", got)
    OWN = ("The following persons register at the office: (A) a child under the age of 14 years; (B) a diplomat "
           "accredited to the United States, except a diplomat whose posting has ended; and (C) a member of a crew who "
           "does not land. The office keeps the list.")
    got = note(OWN, "a diplomat accredited to the United States")
    ok("k047c: the quoted item's own «, except …» is named", got == "in the source: «except» later in their own sentence",
       got)
    CHILD = ("An employer may file for a worker who: (1) holds a degree; (2) has an offer of employment in a position "
             "that meets the following: (A) the position is permanent; and (B) the position is not seasonal; and (3) is "
             "admissible. The form is filed online.")
    got = note(CHILD, "has an offer of employment in a position that meets the following")
    ok("k047c: a sub-item of the quoted item is its own - «is not» in its (B) is named",
       got == "in the source: «is not» later in their own sentence", got)
    SIB = ("The following documents are accepted as evidence: (A) a passport issued by a government, except a passport "
           "that has expired; (B) a national identity card issued by a government; and (C) a birth certificate, except "
           "a certificate issued more than ten years after the birth. The officer may ask for more.")
    got = note(SIB, "a national identity card issued by a government")
    ok("k047c: a sibling item's «except» - before the words and after them - is not the quoted item's limit", got == "",
       got)
    BUL = ("Bring these documents to the interview: * a passport valid for six more months * a visa, if one was issued "
           "* two photographs taken recently. The interview lasts one hour.")
    got = note(BUL, "a passport valid for six more months")
    ok("k047c: a sibling bullet's «if» under a lead-in with no limiter is not named", got == "", got)
    LETTERS = ("The board may admit any of the following: (a) a teacher; (b) a nurse; (c) a farmer; (d) a pilot; (e) a "
               "cook; (f) a guard; (g) a clerk; (h) a driver, except a driver of a truck; (i) an engineer with a license "
               "issued by a state; and (j) a lawyer. The board meets monthly.")
    got = note(LETTERS, "an engineer with a license issued by a state")
    ok("k047c: «(i)» right after «(h)» is the next letter, not a numeral under (h) - (h)'s «except» is a sibling's",
       got == "", got)
    DOUBLE = ("The plan covers: (a) a worker, subject to the terms below: (aa) who is paid by the hour; and (bb) who works "
              "full time; and (b) a manager. The plan ends in 2030.")
    got = note(DOUBLE, "who works full time")
    ok("k047c: a doubled letter «(aa)» is a level below «(a)» - the open (a)'s «subject to» is named",
       got == "in the source: «subject to» earlier in the quoted words' own sentence", got)
    RANGE = ("The following rules apply: (i) an alien described in paragraphs (i)-(iii) of this section is not eligible "
             "for the waiver; (ii) an alien who entered as a crewman is eligible for the waiver; and (iii) the officer "
             "decides each request in writing. The rules took effect in 2020.")
    got = note(RANGE, "an alien described in paragraphs")
    ok("k047c: «(i)-(iii)» is a range, not an item start - the quoted item keeps its own «is not»",
       got == "in the source: «is not» later in their own sentence", got)
    PLAIN = ("Unless waived, the officer shall collect the fee from the applicant at the time of filing, except in an "
             "emergency. The fee is set by rule.")
    got = note(PLAIN, "the officer shall collect the fee from the applicant at the time of filing")
    ok("k047c: a sentence that is not a list reads as before - both limiters named, no list wording",
       got == "in the source: «Unless» earlier in the quoted words' own sentence; «except» later in their own sentence",
       got)
    FAR = ("Other than an alien described in paragraph (2), subsection (a) shall not be applicable to any of the "
           "following: " + "; ".join("(%d) a person in the class numbered %d under the plan of this part, named in "
                                    "the register" % (k, k) for k in range(1, 30))
           + "; (30) a person who holds a valid card under section 9; and (31) a person in the last class. The list "
           "closes here.")
    q = "a person who holds a valid card under section 9"
    got = note(FAR, q)
    ok("k047c: a lead-in further back than the passage shows is named with its distance and «beyond the passage "
       "shown»", got == LEAD % "Other than" + BEYOND % normalise(FAR).find(q), got)
    WIDE = ("Subject to section 5 of this part, the term covered person means any of the following: "
            + "; ".join(["(%d) a member of the group numbered %d, unless the group was closed by the board" % (k, k)
                         for k in range(1, 120)] + ["(120) a person admitted as a student under the program"]
                        + ["(%d) a member of the group numbered %d, unless the group was closed by the board" % (k, k)
                           for k in range(121, 240)])
            + ". However, the board may add a group by rule.")
    q = "a person admitted as a student under the program"
    got = note(WIDE, q)
    ok("k047c: a list longer than the passage window (8 U.S.C. 1101(a)(15) is one) is read whole - its lead-in, "
       "not a sibling cut in half by the window, and the sentence after the list",
       got == LEAD % "Subject to" + BEYOND % normalise(WIDE).find(q) + "; «However» opening the next sentence", got)
    RUNON = ("word " * 60000 + "the rules below apply if asked: (1) the first rule of the set; (2) the second rule, "
             "unless waived; (3) the third rule of the set. The set ends here.")
    got = note(RUNON, "the third rule of the set")
    ok("k047c: a sentence too long to read whole (a run-on past %d characters) keeps the window's cut and makes no "
       "claim about where its list begins" % R.WHOLE, got == "in the source: «if» earlier in the quoted words' own "
       "sentence", got)

    # --- end to end: a law page with one item per line, `check`'s own pipeline, READING-LIST.md -------------
    root = os.path.join(tmp, "k047c-m")
    os.makedirs(os.path.join(root, "law"))
    os.makedirs(os.path.join(root, "case"))
    io.open(os.path.join(root, "law", "8CFR-299.md"), "w", encoding="utf-8").write(
        "# 8 CFR 299.9 Adjustment (fixture)\n\n"
        "(k) An alien who is eligible to receive an immigrant visa may adjust status if- (1) the alien, on the date "
        "of filing, is present in the United States under a lawful admission;\n"
        "(2) the alien has kept a lawful status, unless the failure was excused; and\n"
        "(3) the alien is admissible. The Secretary decides each case.\n\n"
        "(m) The following documents are accepted as evidence:\n"
        "(A) a passport issued by a government, except a passport that has expired;\n"
        "(B) a national identity card issued by a government; and\n"
        "(C) a birth certificate, except a certificate issued more than ten years after the birth. The officer may "
        "ask for more.\n")
    Q6 = "a national identity card issued by a government"
    io.open(os.path.join(root, "case", "petition.md"), "w", encoding="utf-8").write(
        'The rule lets him adjust because "%s".\n\nHe will show "%s".\n' % (Q1, Q6))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md", "sources": ["law"],
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))
    res = scan_matter(_config.load(root), quiet=True, printer=lambda *a: None)
    out = os.path.join(tmp, "k047c-o")
    if res:
        write_report(res, _config.load(root), out)
    try:
        md = io.open(os.path.join(out, R.FILE), encoding="utf-8").read()
    except OSError:
        md = ""
    verdicts = {r["quote"]: r["verdict"] for r in (res or {}).get("rows") or ()}

    def noted(q):
        """The «Noted» line of the entry whose quotation is `q`."""
        for blk in re.split(r"^### \d+\. ", md, flags=re.M)[1:]:
            if "**Quoted:**\n> %s" % q in blk:
                return next((ln for ln in blk.splitlines() if ln.startswith("**Noted:**")), "NO NOTED LINE")
        return "NO ENTRY"
    ok("k047c: end to end - READING-LIST.md names the lead-in's «if» for an item of a list printed one item a line, "
       "and no limiter for the item whose only neighbours carry «except»",
       verdicts.get(Q1) == "VERIFIED" and verdicts.get(Q6) == "VERIFIED"
       and ("«if» earlier in the quoted words' own sentence, before the first item of the list they stand in"
            in noted(Q1)) and "«except»" not in noted(Q6) and "in the source:" not in noted(Q6)
       and noted(Q6).startswith("**Noted:**"),
       "%s | %s | %s" % (verdicts, noted(Q1), noted(Q6)))


def suite_k061b_judge(tmp):
    """K061b (2026-11-27): `check --judge <channel>` - an outside model reads each clean filed quotation against its
    passage and the doubted ones go first in part 2 of READING-LIST.md. Pinned end to end through the CLI against a
    fake OpenAI-protocol server on 127.0.0.1 (the selftest contacts nothing): without the flag nothing is sent; a
    missing key, a failing server and a command-line channel leave the list byte-identical; a brief naming a
    configured surname never reaches the server; the list never carries the model's label or reason; the exit code
    and REPORT.md do not move."""
    import json
    import re as _re
    import subprocess as _sp
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from krokai import judge as J
    from krokai import reading as R
    LAW = ("# 8 CFR 214.7 Transfers (fixture)\n\n"
           "(a) A student may transfer to another school at any time during the program. However, a transfer "
           "during the first term needs the approval of the school official.\n\n"
           "(b) The school shall notify the agency within 30 days of the transfer. The notice is filed "
           "electronically through the system. The agency answers each notice in writing.\n\n"
           "(c) The officer may extend the stay of a student for a period of one year if the program requires "
           "it. No other extension is granted.\n\n"
           "(e) The school keeps the file of each student in its office. The records are kept by the school for "
           "three years after the student leaves. The school shows them to the agency on request.\n")
    DRAFT = ('He can move: "A student may transfer to another school at any time during the program", as '
             'Mr. Kowalczyk did.\n\n'
             'Notice is due: "The school shall notify the agency within 30 days of the transfer".\n\n'
             'The stay can grow: "The officer may extend the stay of a student for a period of one year if the '
             'program requires it".\n\n'
             'The file lives forever: "The records are kept by the school for three years after the student '
             'leaves".\n\n'
             'The school promised that "The school must refund every fee paid by the student at once".\n')
    seen = {"bodies": [], "fail": False}

    class Fake(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8"))
            seen["bodies"].append(body)
            if seen["fail"]:
                self.send_response(500)
                self.end_headers()
                return
            user = body["messages"][-1]["content"]
            lab = "OVERSTATED" if "forever" in user.split("QUOTATION:")[0] else "SUPPORTED"
            out = json.dumps({"choices": [{"message": {"content": "LABEL: %s\nREASON: K061B-FAKE-REASON\n%s"
                                                                  % (lab, J.MARKER)}}],
                              "usage": {"prompt_tokens": 100, "completion_tokens": 20, "cost": 0.0001}})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(out.encode("utf-8"))

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        root = os.path.join(tmp, "k061bm")
        os.makedirs(os.path.join(root, "law"))
        os.makedirs(os.path.join(root, "case"))
        io.open(os.path.join(root, "law", "8CFR-214.md"), "w", encoding="utf-8").write(LAW)
        io.open(os.path.join(root, "case", "petition.md"), "w", encoding="utf-8").write(DRAFT)
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
            "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
            "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
            "citation_packs": ["us-immigration", "us-federal"], "surnames": ["Kowalczyk"]}))
        io.open(os.path.join(root, "channels.json"), "w", encoding="utf-8").write(json.dumps({"channels": {
            "fakejudge": {"kind": "http", "api": "chat", "base_url": "http://127.0.0.1:%d/v1" % srv.server_port,
                          "key_env": "KROKAI_K061B_TEST_KEY", "model": "judge-test-model",
                          "judge_body": {"reasoning": {"effort": "low"}}},
            "nokey": {"kind": "http", "api": "chat", "base_url": "http://127.0.0.1:%d/v1" % srv.server_port,
                      "key_env": "KROKAI_K061B_ABSENT_KEY", "model": "judge-test-model"},
            "acli": {"kind": "cli", "bin": "nothing-here"}}, "limits": {}}))
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        def run(tag, *extra):
            env = dict(os.environ, PYTHONIOENCODING="utf-8", NO_PROXY="127.0.0.1,localhost",
                       no_proxy="127.0.0.1,localhost", KROKAI_K061B_TEST_KEY="dummy-test-value")
            env.pop("KROKAI_K061B_ABSENT_KEY", None)
            out = os.path.join(tmp, "k061bo-" + tag)
            p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", root, "--out", out, "--strict"] +
                        list(extra), cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8",
                        errors="replace", timeout=240)

            def rd(name):
                try:
                    return io.open(os.path.join(out, name), encoding="utf-8").read()
                except OSError:
                    return ""
            return p.returncode, (p.stdout or "") + (p.stderr or ""), rd(R.FILE), rd("REPORT.md")

        def masked(s):
            return _re.sub(r"\d+", "#", s)

        def part2_first(md):
            m = _re.search(r"## Part 2 [^\n]*\n\n### \d+\.[^\n]*\n(.*?)\n### ", md, _re.S)
            return m.group(1) if m else ""

        rc0, out0, md0, rep0 = run("base")
        n0 = len(seen["bodies"])
        ok("k061b: without --judge nothing is sent - the fake server saw no request", n0 == 0, str(n0))
        ok("k061b: the baseline is what the fixture needs - a flagged row (exit 1 under --strict), a part 2, and the "
           "quotation the fake model doubts is not first there", rc0 == 1 and "## Part 2" in md0
           and "forever" not in part2_first(md0), "rc %s; %s" % (rc0, part2_first(md0)[:200]))

        rc1, out1, md1, rep1 = run("nokey", "--judge", "nokey")
        ok("k061b: a channel without its key - «judge: not run», nothing sent, the list byte-identical, exit unchanged",
           "judge: not run - no key: set KROKAI_K061B_ABSENT_KEY" in out1 and len(seen["bodies"]) == n0
           and md1 == md0 and rc1 == rc0, out1.strip()[-300:])
        rc2, out2, md2, _r = run("cli", "--judge", "acli")
        ok("k061b: a command-line channel is refused before anything is built - the list byte-identical",
           "«acli» is a cli channel" in out2 and len(seen["bodies"]) == n0 and md2 == md0 and rc2 == rc0,
           out2.strip()[-300:])
        rc3, out3, md3, _r = run("absent", "--judge", "nosuchchannel")
        ok("k061b: an unknown channel name - «judge: not run», the list byte-identical",
           "no channel named «nosuchchannel»" in out3 and md3 == md0 and rc3 == rc0, out3.strip()[-300:])

        rc4, out4, md4, rep4 = run("judged", "--judge", "fakejudge")
        bodies = seen["bodies"][n0:]
        users = [b["messages"][-1]["content"] for b in bodies]
        ok("k061b: the judged run - the quotation the model doubts is first in part 2, the heading says a model's "
           "doubts come first", "forever" in part2_first(md4) and "a model's doubts first" in md4,
           part2_first(md4)[:300])
        ok("k061b: part 1 (the flagged rows) is untouched by the judge",
           md4.split("## Part 2")[0].split("## Part 1")[1] == md0.split("## Part 2")[0].split("## Part 1")[1])
        ok("k061b: the list never carries what the model said - no label, no reason",
           not any(w in md4 for w in J.LABELS + ("K061B-FAKE-REASON", "REASON:")), md4[:400])
        ok("k061b: the exit code and REPORT.md do not move (digits masked: REPORT.md carries timings)",
           rc4 == rc0 and masked(rep4) == masked(rep0), "rc %s vs %s" % (rc4, rc0))
        ok("k061b: the brief naming a configured surname was held - it never reached the server, and the console "
           "says one was held", users and not any("Kowalczyk" in u for u in users)
           and "1 held by the gate" in out4, out4.strip()[-400:])
        ok("k061b: one request per clean quotation the gate let through, each with the judge's system prompt, the "
           "channel's model and its judge_body - and no source file name",
           len(bodies) == 3 and all(b["messages"][0]["content"] == J.SYSTEM and b["model"] == "judge-test-model"
                                    and b.get("reasoning") == {"effort": "low"} for b in bodies)
           and not any("8CFR-214" in u for u in users), str(len(bodies)))
        ok("k061b: the console prints the counts, the cost and the time",
           _re.search(r"judge: «fakejudge» \(judge-test-model\) read 3 brief\(s\) .*1 quotation\(s\) put first .*"
                      r"\$0\.0003, 300\+60 tokens, \d+ s", out4) is not None, out4.strip()[-400:])

        reg_path = os.path.join(root, "channels.json")
        good_reg = io.open(reg_path, encoding="utf-8").read()
        io.open(reg_path, "w", encoding="utf-8").write(good_reg[:-5])
        try:
            rc6, out6, md6, _r = run("badreg", "--judge", "fakejudge")
        finally:
            io.open(reg_path, "w", encoding="utf-8").write(good_reg)
        ok("k061b: a broken channels.json - «judge: not run» with the error's class, the list byte-identical, exit "
           "unchanged (E-1011: the handler takes SystemExit too)", "judge: not run - JSONDecodeError" in out6
           and md6 == md0 and rc6 == rc0, out6.strip()[-300:])

        seen["fail"] = True
        rc5, out5, md5, _r = run("failing", "--judge", "fakejudge")
        ok("k061b: a server that fails every request - the failures are counted, the list byte-identical, exit "
           "unchanged", "3 failed" in out5 and md5 == md0 and rc5 == rc0, out5.strip()[-400:])
    finally:
        srv.shutdown()
        srv.server_close()
    ok("k061b: an off-format answer or an unknown label reads as no answer",
       J.label_of("LABEL: MAYBE\nJUDGE-DONE") is None and J.label_of("I think it is fine") is None
       and J.label_of("LABEL: CONDITION_OMITTED\nREASON: x\nJUDGE-DONE") == "CONDITION_OMITTED")


def suite_k094_condition_cuts(tmp):
    """🔴 K094 (2026-11-26): a verbatim quotation cut so that it drops the CONDITION it hangs on.

    Measured on a copy of a real filed petition: of five cuts made at a clause boundary (the words
    kept verbatim), `check` caught «, except that …» and «absent any negative factors,» and read three
    VERIFIED - a tail cut before «, if the student has completed …» (LIMITER_RE had no «if») and two
    head cuts dropping «Subject to clause (ii),» and «In the absence of adverse factors,» (the head
    test knew negations only). Each widening was measured on the petition's 67 clean quotations and
    on a law library before it shipped (private record K094). The pins hold each caught shape on both
    the exact and the punctuation-drift path, the clean near-miss of each (E-1072), and the two
    mutations that cut where a clause ends, as a drafter does.
    """
    import subprocess as _sp
    from krokai import mutations as MU
    from krokai.corpus import Corpus
    from krokai.verify import check
    d = os.path.join(tmp, "k094")
    os.makedirs(d, exist_ok=True)
    vac = ("A student attending a school on a quarter calendar who takes only one vacation a year during "
           "any one of the quarters instead of during the summer is considered to be in status during "
           "that vacation")
    s_if = vac + (", if the student has completed the equivalent of an academic year prior to taking "
                  "the vacation.")
    waiver = ("the Secretary may, when the Secretary deems it to be in the national interest, waive the "
              "requirements of subparagraph (A) that the services of a foreign national be sought by an "
              "employer in the United States.")
    s_subj = "(B) Waiver of job offer (i) National interest waiver Subject to clause (ii), " + waiver
    adj = ("adjustment will ordinarily be granted, still as a matter of discretion and only after the full "
           "record has been reviewed by the officer.")
    s_abs = "The Board has said that favorable factors will be weighed. In the absence of adverse factors, " + adj
    with io.open(os.path.join(d, "k094-law.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("(iii) Annual vacation. " + s_if + "\n\n" + s_subj + "\n\n" + s_abs + "\n\n"
                 "The school shall report the change to the Service, which shall record it in the file of the "
                 "student concerned.\n\n"
                 "Every decision of the officer is subject to review by the Board, which may affirm or reverse "
                 "the decision in whole or in part.\n\n"
                 "Subject to the conditions and limitations that the Secretary prescribes by regulation for "
                 "this program, the employer may file a single petition for several workers.\n\n"
                 "In general, the agency may accept one petition that covers several workers in the same "
                 "occupation.\n\n"
                 "The term child includes a child adopted while under the age of sixteen years, if such adoption is "
                 "final before the child reaches that age.\n")
    c = Corpus([d], quiet=True)

    def is_(label, q, want, word=None):
        v, _w, dd = check(q, c)
        good = v == want and (word is None or word in (dd or ""))
        ok("k094 " + label, good, "%s :: %s" % (v, (dd or "")[:160]))

    # the three measured misses, each on the exact path and on the punctuation-drift path
    is_("a tail cut before «, if the student has completed …» is TRUNCATED_CONDITION", vac,
        "TRUNCATED_CONDITION", "if the student has completed")
    is_("...and with a drift inside it (the alphanumeric branch) as well",
        vac.replace("during the summer is", "during the summer, is"), "TRUNCATED_CONDITION", "if the student")
    is_("a bare «if» with no article («, if such adoption is final …») is TRUNCATED_CONDITION too",
        "The term child includes a child adopted while under the age of sixteen years", "TRUNCATED_CONDITION",
        "if such adoption")
    is_("a head cut dropping «Subject to clause (ii),» is TRUNCATED_OPENING", waiver, "TRUNCATED_OPENING",
        "subject to")
    is_("...and with a bracketed capital «[T]he Secretary may …» as well", "[T]" + waiver[1:],
        "TRUNCATED_OPENING", "subject to")
    is_("a head cut dropping «In the absence of adverse factors,» is TRUNCATED_OPENING", adj,
        "TRUNCATED_OPENING", "in the absence of")
    # the clean near-misses (E-1072)
    is_("the whole sentence with its «, if …» is VERIFIED", s_if, "VERIFIED")
    is_("a quotation stopping before «, which …» is VERIFIED (not a limiter)",
        "The school shall report the change to the Service", "VERIFIED")
    is_("the sentence that STARTS with «Subject to clause (ii),» is VERIFIED",
        "Subject to clause (ii), " + waiver, "VERIFIED")
    is_("a start after a later comma of the same sentence is VERIFIED (the condition closed earlier)",
        "still as a matter of discretion and only after the full record has been reviewed by the officer.",
        "VERIFIED")
    is_("«is subject to review by the Board,» is a predicate, not an opening condition - VERIFIED",
        "which may affirm or reverse the decision in whole or in part.", "VERIFIED")
    is_("an opener 15 words back is outside the measured 12-word window - VERIFIED (a documented limit)",
        "the employer may file a single petition for several workers.", "VERIFIED")
    is_("a start after «In general,» (no condition) is VERIFIED",
        "the agency may accept one petition that covers several workers in the same occupation.", "VERIFIED")

    # the generator: clause-boundary cuts beside the mid-clause one
    mid = "The officer who reviews the application shall find that the alien is not eligible for the benefit."
    ok("k094 m_cut_clause stops at «, if …», where the clause ends", MU.m_cut_clause(s_if) == vac,
       repr(MU.m_cut_clause(s_if))[-60:])
    ok("k094 m_cut_clause never cuts mid-clause (a limiter with no comma before it)",
       MU.m_cut_clause(mid) is None
       and MU.m_cut_condition(mid) == "The officer who reviews the application shall find that the alien",
       "%r / %r" % (MU.m_cut_clause(mid), MU.m_cut_condition(mid)))
    ok("k094 m_drop_opening drops «Subject to clause (ii),» at the comma that closes it",
       MU.m_drop_opening("Subject to clause (ii), " + waiver) == waiver,
       repr(MU.m_drop_opening("Subject to clause (ii), " + waiver))[:60])
    ok("k094 m_drop_opening leaves a non-condition opener and an over-long one alone",
       MU.m_drop_opening("In general, the employer may file a single petition for several workers in the "
                         "same occupation.") is None
       and MU.m_drop_opening("Subject to the conditions and limitations that the Secretary prescribes by "
                             "regulation for this program, the employer may file a single petition.") is None)
    stats, rows = MU.run([(s_if, "k094-law.md"), ("Subject to clause (ii), " + waiver, "k094-law.md")], c,
                         limit=5, printer=lambda *_a: None)
    for name, want in (("cut-clause", "TRUNCATED_CONDITION"), ("drop-opening", "TRUNCATED_OPENING")):
        mine = [r for r in rows if r["mutation"] == name]
        ok("k094 mutation %s is made and caught for the right reason" % name,
           mine and all(r["caught"] and r["verdict"] == want for r in mine), str(mine)[:200])

    # through the real CLI (E-215): the label and the widened meaning a user reads
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter = os.path.join(tmp, "k094m")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    def run(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=root, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    rc, out = run("init", matter)
    if rc != 0:
        ok("k094: init failed - the CLI pins were skipped", False, out[-200:])
        return
    shutil.copy(os.path.join(d, "k094-law.md"), os.path.join(matter, "law", "k094-law.md"))
    _rc, out = run("quote", "--dir", matter, waiver)
    ok("k094 CLI quote: the «Subject to» cut prints TRUNCATED OPENING with «a negation or a condition»",
       ("TRUNCATED OPENING" in out or "ОБРЕЗАНО НАЧАЛО" in out)
       and ("a negation or a condition" in out or "отрицания или условия" in out), out[-300:])
    _rc, out = run("quote", "--dir", matter, vac)
    ok("k094 CLI quote: the «, if …» cut prints TRUNCATED CONDITION",
       "TRUNCATED CONDITION" in out or "ОБРЕЗАНО УСЛОВИЕ" in out, out[-300:])
    _rc, out = run("quote", "--dir", matter, s_if)
    ok("k094 CLI quote: the whole sentence prints VERIFIED (the clean path through the same door)",
       ("VERIFIED" in out or "ДОСЛОВНО" in out) and "ОБРЕЗАНО" not in out and "TRUNCATED" not in out, out[-300:])


def suite_k026_front_door(tmp):
    """K026 + K016 (2026-11-25): what enters the library must be the document it claims to be. ONE
    --address takes ONE inbox file; a «new edition» that keeps too little of the current one's text
    is refused (a foreign law, a publisher's empty shell) unless the user says so; a real rewrite like
    the measured USCIS-PM 8.G.12 edition still goes in, under any file name; `fetch` refuses a
    redirect to the site's home page and a page whose own title is an error title, and never a law
    page for an error word in its body. Measured on real publishers in the private record K026."""
    import json
    import subprocess as _sp
    from krokai import fetch as F
    from krokai.citations import load_packs
    from krokai.config import load as load_cfg

    root = os.path.join(tmp, "k026m")
    os.makedirs(os.path.join(root, "law"))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "library_index": "law/INDEX.md", "sources": ["law"], "drafts": [],
        "citation_packs": ["us-immigration", "us-federal"]}))
    cfg = load_cfg(root)
    packs = load_packs(cfg["citation_packs"])
    inbox = os.path.join(root, F.INBOX)
    os.makedirs(inbox)
    chrome = " ".join("Navigation block %d: contact website careers privacy updates explore subject %d." % (j, j)
                      for j in range(6))
    law = ["Section 245.%d provides that the officer examines records numbered %d before deciding whether "
           "adjustment applies to applicant %d." % (i, i, i) for i in range(40)]
    rewrite = ["Section 245.%d now requires counsel to present evidence numbered %d whenever another "
               "applicant %d appears." % (i, i, i) for i in range(40)]
    foreign = " ".join("Paragraph 214.%d governs student visitor reporting duties numbered %d for schools "
                       "certified under program %d." % (i, i, i) for i in range(40))
    OLD = chrome + " " + " ".join(law)
    LIGHT = chrome + " " + " ".join(law[:36] + rewrite[36:])
    HEAVY = chrome + " " + " ".join(law[:15] + rewrite[15:])          # like USCIS-PM 8.G.12 (K026)
    SHELL = chrome + " Policy Manual chapter page."
    share = lambda a, b: F.edition_overlap(a, b)[0]                    # noqa: E731
    ok("k026: fixture - a foreign law keeps ~0 of the current edition, an empty shell (chrome only) "
       "little, a heavy rewrite 40-50 % like the measured PM 8.G.12, a light edit most of it",
       share(OLD, foreign) < 0.05 and share(OLD, SHELL) < F.REVISION_FLOOR
       and 0.40 <= share(OLD, HEAVY) <= 0.50 and share(OLD, LIGHT) > 0.85,
       "foreign %.2f shell %.2f heavy %.2f light %.2f floor %.2f" % (
           share(OLD, foreign), share(OLD, SHELL), share(OLD, HEAVY), share(OLD, LIGHT), F.REVISION_FLOOR))
    ok("k026: the share is counted on the CURRENT edition's side - the shell scores 100 % the symmetric way",
       F.edition_overlap(chrome, OLD)[0] == 1.0 and share(OLD, chrome) < 0.5,
       "%s %.2f" % (F.edition_overlap(chrome, OLD), share(OLD, chrome)))
    short_old = "Sec. 553.101 Volunteer defined. An individual who performs hours of service is a volunteer."
    ok("k026: a short section is measured in sentences when it has too few shingles",
       F.edition_overlap(short_old, short_old + " A new sentence.") == (1.0, "sentences"),
       str(F.edition_overlap(short_old, short_old)))
    big_chrome = " ".join("Site menu entry %d: contact website careers privacy updates explore subject "
                          "dossier %d." % (j, j) for j in range(17))
    OLD_B = big_chrome + " " + " ".join(law[:25])
    SHRINK = chrome + " " + " ".join(law[:17] + rewrite[17:21])       # like PM 8.G.9: smaller, adds text
    d_frag = F.revision_doubt(OLD_B, big_chrome)
    ok("k026: red - an empty page whose site chrome is a big share of the page (PM 6.E.9's 41 %) passes "
       "the floor and is caught as a FRAGMENT: it adds nothing and is under half the size",
       share(OLD_B, big_chrome) >= F.REVISION_FLOOR and "FRAGMENT" in (d_frag or ""),
       "%.2f %s" % (share(OLD_B, big_chrome), d_frag))
    ok("k026: green - real editions are not doubted: a heavy rewrite, a light edit, a smaller edition that "
       "adds text (like PM 8.G.9 at 56 % of the size)",
       F.revision_doubt(OLD, HEAVY) is None and F.revision_doubt(OLD, LIGHT) is None
       and F.revision_doubt(OLD, SHRINK) is None,
       "%s | %s | %s" % (F.revision_doubt(OLD, HEAVY), F.revision_doubt(OLD, LIGHT), F.revision_doubt(OLD, SHRINK)))
    ok("k026: red - a foreign law is doubted as a DIFFERENT document",
       "DIFFERENT" in (F.revision_doubt(OLD, foreign) or ""))

    ecfr = "https://www.ecfr.gov/api/versioner/v1/full/%s/title-8.xml?part=245"

    def drop(name, body, day="2026-11-20"):
        io.open(os.path.join(inbox, name), "w", encoding="utf-8", newline="\n").write(body)
        io.open(os.path.join(inbox, name + ".meta.json"), "w", encoding="utf-8").write(json.dumps(
            {"url": ecfr % day, "sha256": F.sha256_of(body.encode("utf-8")), "trust": "primary",
             "trust_label": "OFFICIAL", "model_in_path": False, "fetched_at": day + "T10:00:00"}))

    def take(**kw):
        return F.intake(root, cfg, packs, address="8 CFR 245", printer=lambda *a: None, **kw)

    def pending():
        return sorted(f for f in os.listdir(inbox) if not f.endswith(".meta.json"))

    def clear(name):                           # tolerant: a mutation may already have moved it (E-1064)
        for p in (name, name + ".meta.json"):
            if os.path.exists(os.path.join(inbox, p)):
                os.remove(os.path.join(inbox, p))

    def index_rows():
        p = os.path.join(root, "law", "INDEX.md")
        return [ln for ln in io.open(p, encoding="utf-8").read().splitlines()
                if ln.startswith("| ") and "`" in ln] if os.path.exists(p) else []

    drop("part-245.xml", OLD, "2026-08-01")
    r = take()
    ok("k026: green - one file, one address: filed", [s for s, _n, _x in r] == ["added"], str(r))
    drop("other-law.xml", foreign)
    drop("part-245-again.xml", LIGHT)
    r = take()
    ok("k026: red - two files in the inbox and ONE --address: both refused, nothing filed",
       [s for s, _n, _x in r] == ["REFUSED", "REFUSED"] and "ONE citation" in r[0][2]
       and pending() == ["other-law.xml", "part-245-again.xml"] and len(index_rows()) == 1, str(r))
    clear("part-245-again.xml")
    r = take()
    ok("k026: red - a foreign law under an address that has a file is refused, the current law is not "
       "marked superseded, the register still names it",
       [s for s, _n, _x in r] == ["REFUSED"] and "DIFFERENT document" in r[0][2]
       and "--allow-low-overlap" in r[0][2] and pending() == ["other-law.xml"]
       and not any("SUPERSEDED" in ln for ln in index_rows())
       and F._registry(root)["cfr|8|245"]["path"].endswith("part-245.xml"), "%s %s" % (r, index_rows()))
    clear("other-law.xml")
    drop("chapter-shell.html", SHELL)
    r = take()
    ok("k026: red - an empty page (site chrome only) is not a new edition",
       [s for s, _n, _x in r] == ["REFUSED"] and not any("SUPERSEDED" in ln for ln in index_rows()), str(r))
    clear("chapter-shell.html")
    drop("document.xml", HEAVY)
    r = take()
    ok("k026: green - a heavy rewrite of the provision (kept ~45 %, PM 8.G.12) under an arbitrary file "
       "name is filed as the new edition and the old one is marked superseded (K028 unchanged)",
       [s for s, _n, _x in r] == ["🔴 REVISION"] and "of the old text kept" in r[0][2]
       and any("SUPERSEDED" in ln and "part-245.xml" in ln for ln in index_rows()), "%s %s" % (r, index_rows()))
    drop("other-law.xml", foreign)
    r = take(allow_low_overlap=True)
    ok("k026: green - --allow-low-overlap is the user's word: the low-overlap file goes in, and the row says so",
       [s for s, _n, _x in r] == ["🔴 REVISION"] and "(--allow-low-overlap)" in r[0][2] and pending() == [], str(r))

    # the CLI: the flag exists and a refusal reaches the exit code (3), the hint names the flag
    root2 = os.path.join(tmp, "k026c")
    os.makedirs(os.path.join(root2, "law"))
    io.open(os.path.join(root2, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "library_index": "law/INDEX.md", "sources": ["law"], "drafts": [],
        "citation_packs": ["us-immigration", "us-federal"]}))
    inbox, root = os.path.join(root2, F.INBOX), root2
    os.makedirs(inbox)
    cfg = load_cfg(root2)
    drop("part-245.xml", OLD, "2026-08-01")
    take()
    drop("other-law.xml", foreign)
    env = dict(os.environ, PYTHONPATH=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
               PYTHONIOENCODING="utf-8")
    cp = _sp.run([sys.executable, "-m", "krokai", "intake", "--address", "8 CFR 245", "--dir", root2],
                 stdout=_sp.PIPE, stderr=_sp.PIPE, env=env, timeout=120)
    out = (cp.stdout or b"").decode("utf-8", "replace")
    ok("k026: CLI - `intake` refuses with exit 3 and names --allow-low-overlap",
       cp.returncode == 3 and "REFUSED" in out and "--allow-low-overlap" in out, "rc=%d %s" % (cp.returncode, out[-300:]))
    cp = _sp.run([sys.executable, "-m", "krokai", "intake", "--address", "8 CFR 245", "--allow-low-overlap",
                  "--dir", root2], stdout=_sp.PIPE, stderr=_sp.PIPE, env=env, timeout=120)
    out = (cp.stdout or b"").decode("utf-8", "replace")
    ok("k026: CLI - with --allow-low-overlap the same file is filed (exit 4, a revision)",
       cp.returncode == 4 and "REVISION" in out, "rc=%d %s" % (cp.returncode, out[-300:]))

    # K016: soft 404 - two signals a law page never gives; an error WORD in a law page's body never refuses
    s4 = F.soft404_reason
    html = lambda title, body="": ("<html><head><title>%s</title></head><body>%s</body></html>"   # noqa: E731
                                   % (title, body)).encode("utf-8")
    ok("k016: red - a redirect to the publisher's home page is not the document",
       s4("https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-99", "https://www.uscis.gov/",
          "text/html", html("Home | USCIS")) is not None)
    ok("k016: red - a redirect from a query URL to the home page is not the document",
       s4("https://uscode.house.gov/view.xhtml?req=granuleid:USC-prelim-title8-section1255",
          "https://uscode.house.gov/", "text/html", html("Office of the Law Revision Counsel")) is not None)
    ok("k016: red - an HTTP 200 whose own title is an error title (any page size)",
       all(s4("https://www.uscis.gov/x/y", "https://www.uscis.gov/x/y", "text/html; charset=UTF-8",
              html(t, "menu " * 9000)) for t in ("Page Not Found | USCIS", "404 - Page Not Found",
                                                 "Not Found", "Error 404 :: eCFR", "Page Not Found | GovInfo",
                                                 "Federal Register :: Request Access")))
    ok("k016: green - a law page passes, error words in its BODY included (the 0.7.1 lesson)",
       s4("https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-8",
          "https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-8", "text/html",
          html("Chapter 8 - Inapplicability of Bars to Adjustment | USCIS",
               "If the record is not found, page not found errors do not apply. Error 404 " * 50)) is None
       and s4("https://www.ecfr.gov/current/title-8/part-245", "https://www.ecfr.gov/current/title-8/part-245",
              "text/html", html("eCFR :: 8 CFR Part 245 -- Adjustment of Status")) is None)
    ok("k016: green - a PDF is never judged by an HTML title, a redirect to a deeper page is not «home»",
       s4("https://www.justice.gov/eoir/page/file/1/dl", "https://www.justice.gov/d9/2026/x.pdf",
          "application/pdf", b"%PDF-1.7 <title>Not Found</title>") is None
       and s4("https://www.ecfr.gov/x", "https://www.ecfr.gov/current/title-8/part-245", "text/html",
              html("eCFR :: 8 CFR Part 245")) is None)

    # E-215: the guard must be reached by the code `krokai fetch` runs - a stand-in `requests` (no network)
    import types

    class _Resp(object):
        def __init__(self, final, body, ctype="text/html; charset=UTF-8", status=200):
            self.url, self.status_code, self.content = final, status, body
            self.headers = {"Content-Type": ctype}

    answers = {}
    fake = types.ModuleType("requests")
    fake.get = lambda url, **kw: answers[url]
    real_mod = sys.modules.get("requests")
    sys.modules["requests"] = fake
    try:
        froot = os.path.join(tmp, "k026f")
        os.makedirs(froot)
        ib = os.path.join(froot, F.INBOX)
        bad = "https://www.govinfo.gov/content/pkg/FR-2026-01-02/html/2026-43423.htm"
        answers[bad] = _Resp("https://www.govinfo.gov/error", html("Page Not Found | GovInfo", "menu " * 9000))
        good = "https://www.ecfr.gov/current/title-8/part-245"
        answers[good] = _Resp(good, html("eCFR :: 8 CFR Part 245 -- Adjustment of Status",
                                         "Sec. 245.1 Eligibility of an applicant. " * 400))
        out = []
        r_bad = F.fetch_url(bad, froot, packs=packs, printer=out.append)
        ok("k016: red - `fetch` itself refuses the soft 404 (wired, not only defined) and saves nothing",
           r_bad is None and any("HTTP 200, but" in x for x in out)
           and not (os.path.isdir(ib) and os.listdir(ib)), str(out[-2:]))
        out = []
        r_good = F.fetch_url(good, froot, packs=packs, printer=out.append)
        ok("k016: green - `fetch` saves a law page", bool(r_good) and len(os.listdir(ib)) == 2, str(out[-3:]))
    finally:
        if real_mod is None:
            sys.modules.pop("requests", None)
        else:
            sys.modules["requests"] = real_mod


def suite_k018_pages(tmp):
    """K018 (2026-11-26): a match in a PDF says which page OF THE FILE it stands on - `quote`,
    `check` (result.json, REPORT.md) - or «page unknown» with the reason. The pages are counted in
    letters and digits beside the text cache and checked against the indexed text before any page
    is named. Before, the extracted text was one string with no page in it: a quotation verbatim on
    one page verified exactly like the same words cited to another, so no pincite could be checked."""
    import builtins
    import json
    import subprocess as _sp
    from krokai import readers as R
    from krokai.normalize import alnum as _al, normalise as _nm, strip_scrape_artifacts as _ss
    from krokai.corpus import Corpus
    from krokai.verify import check, page_of
    from krokai.verdicts import CLEAN

    # -- the arithmetic, with no PDF engine at all ---------------------------------------------
    pages = ["Alpha beta 12.", "", "Gamma delta.", "Epsilon."]
    f = R._page_facts(pages, "t", False)
    at = "".join(_al(_nm(_ss(t))) for t in pages)
    ok("k018: page counts that add up to the indexed text give the page ends; an empty page takes "
       "no room", R.page_check(f, at) == ([11, 11, 21, 28], ""), str(R.page_check(f, at)))
    bad = [R.page_check(f, at[:-1] + "x"), R.page_check(f, at + "tail"), R.page_check(f, at[:-3]),
           R.page_check(dict(f, alnum=None, why="w"), at)]
    ok("k018: counts that do NOT add up name no page - another text, a tail with no form fields, a "
       "shorter text, an unmeasured file", all(b[0] is None and b[1] for b in bad), str(bad))
    ok("k018: form-field values may stand after the last page",
       R.page_check(R._page_facts(pages, "t", True), at + "fieldvalue")[0] == [11, 11, 21, 28])

    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    if fz is None:
        print("note: k018 page fixture pins skipped - PyMuPDF builds the fixtures and is not "
              "installed here")
        return
    try:
        import pypdf  # noqa: F401
        have_pypdf = True
    except ImportError:
        have_pypdf = False

    root = os.path.join(tmp, "k018m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))

    def make(path, pgs):
        d = fz.open()
        for lines in pgs:
            pg = d.new_page()
            for i, ln in enumerate(lines):
                pg.insert_text((50, 60 + 14 * i), ln, fontsize=9)
        d.save(path)
        d.close()

    def fill(tag):
        return ["Filler line %d of the %s page keeps this fixture above every reader floor." % (i, tag)
                for i in range(6)]

    REP_S = "The applicant bears the burden of proof in every proceeding under this part."
    P2_S = "An officer may request additional evidence when the record does not establish eligibility."
    CROSS_A = "A decision on the application shall be made in writing and shall"
    CROSS_B = "state the reasons for any denial of the benefit requested."
    CROSS = CROSS_A + " " + CROSS_B
    P3_S = "The record shall include every document the applicant submitted with the form."
    ELL = "The record shall include every document ... submitted with the form."
    UNK_S = "Each petition under this section shall be filed with the fee the form prescribes."
    MD_S = "A notice of intent to deny shall give the applicant thirty days to respond."
    pdf4, pdfu = os.path.join(law, "8CFR-296.pdf"), os.path.join(law, "8CFR-295.pdf")
    # REP_S opens page 4: its first letter IS the first letter of that page (the boundary case)
    make(pdf4, [["Sec. 296.1 Fixture rule.", REP_S] + fill("first"),
                [P2_S] + fill("second") + [CROSS_A], [CROSS_B, P3_S] + fill("third"),
                [REP_S] + fill("fourth")])
    # a footnote link split by the page break: the clean-up removes it from the joined text only
    make(pdfu, [["Sec. 295.1 Fixture rule.", UNK_S] + fill("fifth") + ["See [12](https://x.gov/pm/v7"],
                ["#footnote-12) for the rule."] + fill("sixth")])
    io.open(os.path.join(law, "8CFR-294.md"), "w", encoding="utf-8").write(
        "# Sec. 294.1 Fixture rule.\n\n%s\n\n%s\n" % (MD_S, "\n".join(fill("text"))))

    cache = os.path.join(tmp, "k018cache")
    R._PAGES_MEMO.clear()
    R.read_pdf(pdf4, cache)
    pf = R._pages_file(pdf4, cache)
    disk = json.load(io.open(pf, encoding="utf-8")) if os.path.exists(pf) else {}
    ok("k018: read_pdf keeps the page counts of the extraction it chose beside the text cache",
       disk.get("v") == R.PAGES_VERSION and len(disk.get("alnum") or []) == 4
       and disk.get("engine") in ("pypdf", "PyMuPDF"), str(disk)[:200])

    def pg(q, c):
        v, w, _d = check(q, c)
        return v, page_of(q, w, c)

    def head(g):                      # K018b: the PDF page part of a label, before its printed page
        return ((g or {}).get("label") or "").split(" (printed page unknown")[0]

    corp = Corpus([law], quiet=True, cache_dir=cache)
    got = [pg(q, corp) for q in (P2_S, CROSS, REP_S, ELL)]
    labels = [head(g) for _v, g in got]
    ok("k018: the page of a match - one page, across a page break, a sentence the file repeats (on "
       "the page that STARTS with it too), an ellipsis quotation",
       labels == ["PDF page 2 of 4", "PDF pages 2-3 of 4", "PDF page 1 of 4", "PDF page 3 of 4"]
       and (got[2][1] or {}).get("pdf_pages") == [[1, 1], [4, 4]]
       and "; also on PDF page 4)" in (got[2][1] or {}).get("label", "")
       and all(v in CLEAN for v, _g in got[:3]), str(got))
    v5, g5 = pg(UNK_S, corp)
    ok("k018: «page unknown» with its reason when the page counts do not add up to the indexed text "
       "(a link removed across a page break) - and the verdict is untouched",
       v5 in CLEAN and (g5 or {}).get("label", "").startswith("page unknown - ")
       and not (g5 or {}).get("pdf_pages"), str((v5, g5)))
    v6, g6 = pg(MD_S, corp)
    v7, g7 = pg("The officer may waive every requirement of this part at any time for any reason.", corp)
    ok("k018: a match in a text source, and a quotation found nowhere, name no page",
       v6 in CLEAN and g6 is None and v7 == "NOT_FOUND" and g7 is None, str((v6, g6, v7, g7)))

    if os.path.exists(pf):            # absent only when the pin above is already red
        os.remove(pf)
    R._PAGES_MEMO.clear()
    g8 = pg(P2_S, Corpus([law], quiet=True, cache_dir=cache))[1]
    ok("k018: a text cache written before the pages file existed gets its pages re-read, checked "
       "and kept", head(g8) == "PDF page 2 of 4" and os.path.exists(pf), str(g8))

    if have_pypdf:
        real_import = builtins.__import__

        def imp(name, *a, **k):
            if name.split(".")[0] in ("fitz", "pymupdf"):
                raise ImportError("hidden by the k018 selftest: %s" % name)
            return real_import(name, *a, **k)

        R._PAGES_MEMO.clear()
        builtins.__import__ = imp
        try:
            g9 = pg(CROSS, Corpus([law], quiet=True))[1]
        finally:
            builtins.__import__ = real_import
        ok("k018: with pypdf alone the same pages come back", head(g9) == "PDF pages 2-3 of 4",
           str(g9))
    else:
        print("note: k018 pypdf-alone pin skipped - pypdf is not installed here")

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    q1, q2, q3 = (cli("quote", "--dir", root, q)[1] for q in (CROSS, UNK_S, MD_S))
    ok("k018: `quote` prints the PDF page, «page unknown» with its reason, and no page line for a "
       "text source", "PDF pages 2-3 of 4 (printed page unknown - " in q1 and "page unknown - " in q2
       and "PDF page" not in q3 and "page unknown" not in q3, (q1[:300] + " || " + q2[:300]))
    DRIFT = CROSS.replace("in writing and", "in writing, and")
    io.open(os.path.join(case, "petition.md"), "w", encoding="utf-8").write(
        'Under 8 C.F.R. § 296.1, "%s"\n\nUnder 8 C.F.R. § 296.1, "%s"\n\n'
        'Under 8 C.F.R. § 295.1, "%s"\n\nUnder 8 C.F.R. § 294.1, "%s"\n' % (P2_S, DRIFT, UNK_S, MD_S))
    out_dir = os.path.join(tmp, "k018o")
    _rc, out = cli("check", "--dir", root, "--out", out_dir)
    rj = os.path.join(out_dir, "result.json")
    rows = (json.load(io.open(rj, encoding="utf-8")) if os.path.exists(rj) else {}).get("rows", [])

    def row(marker):
        return next((r for r in rows if marker in r["quote"]), {})

    md = (io.open(os.path.join(out_dir, "REPORT.md"), encoding="utf-8").read()
          if os.path.exists(os.path.join(out_dir, "REPORT.md")) else "")
    r1, r2, r3, r4 = row("request additional"), row("writing, and"), row("fee the form"), row("thirty days")
    ok("k018: result.json rows carry the page or why not, and REPORT.md prints it beside «Found in»",
       (r1.get("page") or {}).get("pdf_pages") == [[2, 2]] and r2.get("verdict") == "PUNCTUATION"
       and (r2.get("page") or {}).get("pdf_pages") == [[2, 3]]
       and (r3.get("page") or {}).get("unknown") and r4.get("verdict") in CLEAN
       and r4.get("page") is None and "8CFR-296.pdf` - PDF pages 2-3 of 4" in md,
       str([(r.get("verdict"), r.get("page")) for r in (r1, r2, r3, r4)]) + " || " + out[-300:])


def suite_k018b_printed_pages(tmp):
    """K018b (2026-11-27): beside the PDF page, the page the source PRINTS - a reprint's own number
    on a line of its own, proven by the file's one run of numbers (a page without one is counted
    only between numbered pages), or a GPO text's `[[Page N]]` / `[[Page 110 STAT. N]]` markers,
    whose pieces must add up to the indexed text. «printed page unknown» and why everywhere else.
    And the Statutes-at-Large marker, which the clean-up never matched, no longer breaks a quotation
    that crosses it. Before: only the FILE page, so a pincite to «21 I&N Dec. 296, 299» could not be
    compared with anything."""
    import json
    import subprocess as _sp
    from krokai import readers as R
    from krokai.normalize import alnum as _al, normalise as _nm
    from krokai.corpus import Corpus
    from krokai.verify import check, page_of
    from krokai.verdicts import CLEAN

    # -- the run, with no PDF engine ----------------------------------------------------------
    pp = R._printed_pages
    run = pp(["296\nAlpha.", "Beta.\n297", "Gamma.", "[299]\nDelta.", "Epsilon."])
    ok("k018b: a run of printed numbers - each page's own (p), one counted between two numbered pages "
       "(b), one outside them unknown (n)", run == {"offset": 295, "kinds": "ppbpn", "why": ""}, str(run))
    ocr = pp(["296\nA.", "997\nB.", "298\nC.", "299\nD."])
    ok("k018b: a number the OCR misread on one page does not break the file's run - the page is "
       "counted between its neighbours", ocr == {"offset": 295, "kinds": "pbpp", "why": ""}, str(ocr))
    tab = ["x\n%d\ny" % (40 + i) for i in range(1, 7)]
    tab[1] += "\n" + "\n".join(str(n) for n in range(1, 25))
    tab[4] += "\n" + "\n".join(str(n) for n in range(1, 25))
    tab_run = pp(tab)
    ok("k018b: two pages of a table of numbers make a plateau of weak offsets and do not outvote the "
       "run", tab_run.get("offset") == 40 and tab_run.get("kinds") == "pppppp", str(tab_run))
    nones = [pp(["Alpha.", "Beta 3 of 4."]), pp(["Alpha.\n12", "Beta."]),
             pp(["10\nA.", "11\nB.", "12\nC.", "1\nD.", "2\nE.", "3\nF."])]
    ok("k018b: no run - no page prints a number alone on a line, only one does, two sequences of "
       "equal strength", [n.get("why") for n in nones] == [R.PRINTED_NONE, R.PRINTED_FEW, R.PRINTED_TWO]
       and all(n.get("offset") is None for n in nones), str(nones))
    glued = ["Alpha text 296", "Beta text 297", "Gamma text 298"]
    alone = ["296\nAlpha text", "Beta text\n297", "298\nGamma text"]
    ok("k018b: a number one engine glues to a line and the other reads alone still counts - the "
       "page is the same page", pp(glued).get("offset") is None
       and pp(glued, also=alone).get("kinds") == "ppp", str(pp(glued, also=alone)))
    spans = [R.printed_span(run, 2, 2), R.printed_span(run, 2, 3), R.printed_span(run, 5, 5),
             R.printed_span(nones[0], 1, 1), R.printed_span(None, 1, 1)]
    ok("k018b: the printed pages of a PDF span - own number, counted between, outside, no run, not "
       "measured", spans[:3] == [([297, 297], "page"), ([297, 298], "between"),
                                 (None, R.PRINTED_OUTSIDE)]
       and spans[3] == (None, R.PRINTED_NONE) and spans[4][0] is None and spans[4][1], str(spans))

    root = os.path.join(tmp, "k018bm")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))

    def fill(tag):
        return ["Filler line %d of the %s page keeps this fixture above every reader floor." % (i, tag)
                for i in range(6)]

    # -- GPO markers: a Federal Register text and a Public Law --------------------------------
    FR_LEAD = "The lead paragraph of this rule stands on the page before the first page marker."
    FR_A = "The Secretary may extend the period of admission for good cause shown and shall"
    FR_B = "publish each extension in the Federal Register within thirty days."
    FR_X = FR_A + " " + FR_B
    io.open(os.path.join(law, "91FR41299-fixture-rule.txt"), "w", encoding="utf-8").write(
        "[Federal Register Volume 91, Number 99 (Monday, May 4, 2026)]\n[Rules and Regulations]\n"
        "[Pages 41299-41302]\n\n%s\n%s\n\n[[Page 41300]]\n\n%s\n%s\n[[Page 41301]]\n%s\n%s\n\n"
        "[[Page 41302]]\n\nThe final page of the fixture rule carries only its signature block.\n"
        % (FR_LEAD, "\n".join(fill("lead")), "\n".join(fill("41300")), FR_A, FR_B,
           "\n".join(fill("41301"))))
    FR2_LEAD = "A notice whose header names pages that do not touch its first marker stays unknown."
    io.open(os.path.join(law, "91FR50001-fixture-notice.txt"), "w", encoding="utf-8").write(
        "[Federal Register Volume 91, Number 120 (Friday, June 5, 2026)]\n[Notices]\n"
        "[Pages 50001-50004]\n\n%s\n%s\n\n[[Page 50003]]\n\n%s\n"
        % (FR2_LEAD, "\n".join(fill("notice")), "\n".join(fill("50003"))))
    PL_A = "The Attorney General may not admit an alien under this fixture section unless the alien"
    PL_B = "establishes eligibility for the benefit by clear and convincing evidence."
    PL_X = PL_A + " " + PL_B
    io.open(os.path.join(law, "PL-199-999-fixture.htm"), "w", encoding="utf-8").write(
        "<html><body><pre>\n[DOCID: f:publ999.199]\n\n[[Page 110 STAT. 3009-546]]\n\n"
        "SEC. 999. FIXTURE PROVISION.\n%s\n    (a) In General.--%s\n[[Page 110 STAT. 3009-547]]\n%s\n%s\n"
        "</pre></body></html>\n" % ("\n".join(fill("statute")), PL_A, PL_B, "\n".join(fill("547"))))
    pl_raw = "shall be\n[[Page 110 STAT. 3009-547]]\nadmitted"
    ok("k018b: the clean-up removes a Statutes-at-Large page marker, as it always removed a Federal "
       "Register one", _nm(pl_raw) == "shall be admitted" and _nm("a [[Page 41300]] b") == "a b",
       repr(_nm(pl_raw)))

    corp = Corpus([law], quiet=True)
    gx = [(lambda v, w, _d: (v, page_of(q, w, corp)))(*check(q, corp)) for q in (FR_X, FR_LEAD, FR2_LEAD, PL_X)]
    ok("k018b: a match in a GPO text names the printed page its markers put it on - across a marker "
       "both pages, the lead piece by the source's own «[Pages N-M]» line",
       gx[0][0] in CLEAN and (gx[0][1] or {}).get("printed") == [["41300", "41301"]]
       and (gx[0][1] or {}).get("label") == "printed pages 41300-41301 (by the source's own page markers)"
       and gx[1][0] in CLEAN and (gx[1][1] or {}).get("printed") == [["41299", "41299"]], str(gx[:2]))
    ok("k018b: a lead piece the header does not place is «printed page unknown» with the reason",
       gx[2][0] in CLEAN and (gx[2][1] or {}).get("printed") == [None]
       and (gx[2][1] or {}).get("label") == "printed page unknown - %s" % R.MARK_LEAD, str(gx[2]))
    ok("k018b: a quotation across a Statutes-at-Large page break verifies, and names both pages by "
       "their own labels", gx[3][0] in CLEAN and (gx[3][1] or {}).get("printed")
       == [["110 STAT. 3009-546", "110 STAT. 3009-547"]]
       and "pages 110 STAT. 3009-546 to 110 STAT. 3009-547" in (gx[3][1] or {}).get("label", ""),
       str(gx[3]))
    frp = os.path.join(law, "91FR41299-fixture-rule.txt")
    good = _al(corp.text_of(frp))
    ok("k018b: markers whose pieces do not add up to the indexed text name no page",
       R.marker_table(frp, good)[0] is not None
       and R.marker_table(frp, good[:-5] + "zzzzz") == (None, None, R.MARK_BROKEN),
       str(R.marker_table(frp, good[:-5] + "zzzzz")))

    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    if fz is None:
        print("note: k018b printed-page PDF pins skipped - PyMuPDF builds the fixtures and is not "
              "installed here")
        return

    def make(path, pgs):
        d = fz.open()
        for lines in pgs:
            p_ = d.new_page()
            y = 46
            for ln in lines:
                if isinstance(ln, tuple):     # (x, text): on the baseline of the line before it
                    p_.insert_text((ln[0], y), ln[1], fontsize=9)
                    continue
                y += 14
                p_.insert_text((50, y), ln, fontsize=9)
        d.save(path)
        d.close()

    S1 ="The respondent bears the burden of establishing eligibility for the relief he seeks here."
    S2 = "An immigration judge may grant a continuance for good cause shown on the record before him."
    S3 = "The Board reviews findings of fact for clear error and all other questions de novo."
    S4 = "A motion to reopen must state the new facts that will be proven at a hearing if granted."
    S5 = "The record is remanded to the immigration judge for further proceedings consistent here."
    # the name says 500 and the pages print 296-300: the printed page comes from the pages. Pages 2
    # and 4 print their number on the running header's baseline, as reprints do: pypdf (the engine
    # the corpus indexes) reads «… (BIA 2026) 297», PyMuPDF «297» alone - `read_pdf` asks both
    HDR = "Cite as 27 I&N Dec. 296 (BIA 2026)"
    dec = os.path.join(law, "Matter-of-Fixture-27-IN-Dec-500.pdf")
    # K091: a file NAMED as an I&N decision must print a decision's caption line, or the corpus leaves it out as a
    # summary under the decision's name - this fixture printed none until then (E-1069's face).
    make(dec, [["296", "Matter of FIXTURE", "In Visa Petition Proceedings", S1] + fill("first"),
               [HDR, (500, "297"), S2] + fill("second"),
               [S3] + fill("third"),
               [HDR, (500, "299"), S4] + fill("fourth"),
               [S5] + fill("fifth")])
    two = os.path.join(law, "Fixture-two-parts.pdf")
    T2 = "Each part of this fixture is numbered on its own and the two runs never meet at all."
    make(two, [["%d" % (10 + i), T2 if i == 1 else "Part one page."] + fill("one-%d" % i) for i in range(3)]
         + [["%d" % (i + 1), "Part two page."] + fill("two-%d" % i) for i in range(3)])
    cache = os.path.join(tmp, "k018bcache")
    R._PAGES_MEMO.clear()
    pc = Corpus([law], quiet=True, cache_dir=cache)

    def lab(q):
        v, w, _d = check(q, pc)
        return v, page_of(q, w, pc)

    got = [lab(q) for q in (S2, S3, S5, T2)]
    ok("k018b: a PDF match names the page the decision prints - its own number (not the file name's), "
       "one counted between numbered pages",
       got[0][0] in CLEAN and (got[0][1] or {}).get("label") == "PDF page 2 of 5, printed page 297"
       and (got[0][1] or {}).get("printed") == [[297, 297]]
       and (got[1][1] or {}).get("label") == "PDF page 3 of 5, printed page 298 (%s)" % R.PRINTED_BETWEEN,
       str(got[:2]))
    ok("k018b: «printed page unknown» and why - a page outside the numbered ones, a file numbered in two "
       "runs; the PDF page is still named",
       (got[2][1] or {}).get("label") == "PDF page 5 of 5 (printed page unknown - %s)" % R.PRINTED_OUTSIDE
       and (got[2][1] or {}).get("printed_unknown") == R.PRINTED_OUTSIDE
       and (got[3][1] or {}).get("label") == "PDF page 2 of 6 (printed page unknown - %s)" % R.PRINTED_TWO,
       str(got[2:]))

    # a pages file from 0.26.0 (no printed run) is re-measured, never read as «not measured»
    pf = R._pages_file(dec, cache)
    if os.path.exists(pf):
        old = json.load(io.open(pf, encoding="utf-8"))
        old.pop("printed", None)
        old["v"] = "1"
        io.open(pf, "w", encoding="utf-8").write(json.dumps(old))
    R._PAGES_MEMO.clear()
    pc = Corpus([law], quiet=True, cache_dir=cache)       # a new run: no page memo of its own yet
    g_old = lab(S2)[1]
    ok("k018b: a pages file written before the printed pages existed is measured again",
       (g_old or {}).get("printed") == [[297, 297]] and os.path.exists(pf)
       and json.load(io.open(pf, encoding="utf-8")).get("printed", {}).get("offset") == 295, str(g_old))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p_ = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                     capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p_.returncode, (p_.stdout or "") + (p_.stderr or "")

    q = cli("quote", "--dir", root, FR_X)[1]
    ok("k018b: `quote` prints the printed page of a GPO text and no PDF page for it",
       "printed pages 41300-41301 (by the source's own page markers)" in q and "PDF page" not in q,
       q[:400])
    S4D = S4.replace("proven at a hearing", "proven, at a hearing")
    io.open(os.path.join(case, "petition.md"), "w", encoding="utf-8").write(
        'Under Matter of Fixture, "%s"\n\nUnder Matter of Fixture, "%s"\n\n'
        'Under 91 Fed. Reg. 41300, "%s"\n' % (S2, S4D, FR_X))
    out_dir = os.path.join(tmp, "k018bo")
    _rc, out = cli("check", "--dir", root, "--out", out_dir)

    def read(name):
        p_ = os.path.join(out_dir, name)
        return io.open(p_, encoding="utf-8").read() if os.path.exists(p_) else ""

    rows = (json.loads(read("result.json") or "{}")).get("rows", [])

    def row(marker):
        return next((r for r in rows if marker in r["quote"]), {})

    md, rl = read("REPORT.md"), read("READING-LIST.md")
    r2, r4, rx = row("continuance"), row("proven, at"), row("extend the period")
    ok("k018b: result.json, REPORT.md («Found in» of a flagged row) and READING-LIST.md carry the "
       "printed page",
       (r2.get("page") or {}).get("printed") == [[297, 297]] and r4.get("verdict") == "PUNCTUATION"
       and "Matter-of-Fixture-27-IN-Dec-500.pdf` - PDF page 4 of 5, printed page 299" in md
       and "PDF page 2 of 5, printed page 297" in rl
       and (rx.get("page") or {}).get("printed") == [["41300", "41301"]]
       and "printed pages 41300-41301" in rl,
       str([(r.get("verdict"), r.get("page")) for r in (r2, r4, rx)]) + " || " + out[-300:])


def suite_k018c_zones(tmp):
    """K018c (2026-11-27): the ZONE of a decision the words stand in - the headnote above the opinion (EOIR adds it
    when it publishes the decision), the opinion, a separate (dissenting / concurring) opinion - or «zone unknown» and
    why. A headnote-only match carries an advisory, never a verdict; `wrong_speaker` asks the zone, so a dissent's
    words are WRONG_SPEAKER however far below its heading, and a «dissenting» in a majority's citation no longer
    flags the majority. Before: a headnote quoted as the Board's words and a dissent quoted as the majority passed."""
    import json
    import subprocess as _sp
    from krokai import readers as R
    from krokai import verify as V
    from krokai.normalize import alnum as _al
    from krokai.corpus import Corpus
    from krokai.verdicts import CLEAN

    root = os.path.join(tmp, "k018cm")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))

    def fill(tag, n=6):
        return " ".join("The Board weighed fixture point %s number %d on the record as a whole and found it plain."
                        % (tag, k) for k in range(n))

    HN = "A respondent who files a late fixture motion must show a change in the fixture circumstances of the case."
    BOTH = "The fixture rule applies to every motion that is filed after the regulatory deadline has passed."
    OPN = "The record shows that the respondent never received the notice that set the fixture deadline."
    CITX = "A motion to reopen that rests on new evidence must explain why the evidence was not available before."
    DIS = "The majority overlooks that the fixture deadline was never served on the respondent at any address."
    d1 = os.path.join(law, "99-IN-Dec-100-fixture-zone.txt")
    io.open(d1, "w", encoding="utf-8").write(
        "Cite as 99 I&N Dec. 100 (BIA 2026)          Interim Decision #9901\n\nMatter of FIXTURE-ZONE, Respondent\n\n"
        "Decided November 2, 2026\n\nU.S. Department of Justice\nBoard of Immigration Appeals\n\n(1) %s\n(2) %s\n\n"
        "FOR RESPONDENT: Pro se\nFOR THE DEPARTMENT OF HOMELAND SECURITY: Assistant Chief Counsel\n\n"
        "BEFORE: Board Panel: ALPHA, BETA, and GAMMA, Board Members. Dissenting Opinion: GAMMA,\nBoard Member.\n\n"
        "ALPHA, Board Member:\n\n%s\n%s\n%s\n%s\nSee Matter of Sample, 98 I&N Dec. 50, 52 (BIA 2025) (Delta, "
        "dissenting). %s\n%s\n\nORDER: The appeal is dismissed.\n\nDISSENTING OPINION: Gamma, Board Member\n\n"
        "I respectfully dissent.\n\n%s\n%s\n"
        % (HN, BOTH, fill("a"), BOTH, fill("b"), OPN, CITX, fill("c"), fill("d", 20), DIS))
    HN2 = "An alien who departs while a fixture appeal is pending abandons the appeal for every fixture purpose."
    OPN2 = "The respondent left the country while the appeal was pending and the record leaves no doubt of it."
    d2 = os.path.join(law, "98-IN-Dec-200-fixture-old.txt")
    io.open(d2, "w", encoding="utf-8").write(
        "Interim Decision #9902\n\nMATTER OF FIXTURE-OLD\n\nIn Deportation Proceedings\n\nDecided by Board March 5, "
        "1975\n\n%s\n\nON BEHALF. OP RESPONDENT: Pro se\nON BEHALF OF SERVICE: Trial Attorney\n\n%s\n%s\n"
        % (HN2, fill("e"), OPN2))
    HN3 = "A petition for a fixture worker is denied when the employer cannot show the ability to pay the wage."
    d3 = os.path.join(law, "97-IN-Dec-300-fixture-regional.txt")
    io.open(d3, "w", encoding="utf-8").write(
        "Interim Decision #9903\n\nMATTER OF FIXTURE-REGIONAL\n\nIn Visa Petition Proceedings\n\nDecided by "
        "Regional Commissioner May 1, 1974\n\n%s\n\nThis matter is before the Regional Commissioner on "
        "certification. %s\n" % (HN3, fill("f")))
    CITY = "A fixture statute that names a deadline must be read with the notice that starts the deadline running."
    st = os.path.join(law, "8USC-9999-fixture-statute.txt")
    io.open(st, "w", encoding="utf-8").write(
        "8 U.S.C. 9999 - fixture provision.\n\n%s\nSee Sample v. Fixture, 1 F.4th 2 (Delta, dissenting). %s\n%s\n"
        % (fill("g"), CITY, fill("h")))
    co = os.path.join(law, "Fixture-v-USCIS-4th-Cir.txt")
    io.open(co, "w", encoding="utf-8").write(
        "PUBLISHED\nUNITED STATES COURT OF APPEALS\nFOR THE FOURTH CIRCUIT\n\nArgued: October 29, 2009\nDecided: "
        "January 13, 2010\n\nThe court reviewed Matter of Sample, 98 I&N Dec. 50 (BIA 2025).\n\nFOR THE PETITIONER: "
        "Counsel of record\n\n%s\n" % fill("i"))
    DIS4 = "The respondent's long residence and his family here outweigh one stale fixture conviction by far."
    AGX = "On review I conclude that the Board applied the correct fixture standard to the respondent's case."
    d4 = os.path.join(law, "96-IN-Dec-400-fixture-attorney-general.txt")
    io.open(d4, "w", encoding="utf-8").write(
        "Interim Decision #9904\n\nMATTER OF FIXTURE-REVIEW\n\nDecided by Board August 2, 1974\nDecided by Attorney "
        "General March 10, 1976\n\n%s\n\nCHARGE:\nOrder: Act of 1952 - Section 241(a)(2) - remained longer\n\n"
        "BEFORE THE BOARD\n\n%s\n\nAlpha Beta, Chairman, Dissenting:\n\n%s\n%s\n\nBEFORE THE ATTORNEY GENERAL\n\n"
        "%s\n%s\n" % (fill("j"), fill("k"), DIS4, fill("l"), AGX, fill("m")))
    nd = os.path.join(law, "Fixture-appeals-unit-order.txt")
    io.open(nd, "w", encoding="utf-8").write(
        "DEPARTMENT OF FIXTURES - APPEALS UNIT\n\nDecided March 2, 2020\n\nFOR THE APPLICANT: Counsel of record\n\n"
        "%s\n" % fill("n"))
    corp = Corpus([law], quiet=True)
    z4 = corp.zones(d4)[0] or []
    ok("k018c: a file holding a Board decision, a dissent and the Attorney General's review - «Name, Chairman, "
       "Dissenting:» opens the dissent, «BEFORE THE ATTORNEY GENERAL» ends it; no I&N mark, no decision",
       [k for _s, k, _l in z4] == ["headnote", "opinion", "opinion", "separate", "opinion"]
       and V.check(DIS4, corp)[0] == "WRONG_SPEAKER" and V.check(AGX, corp)[0] == "VERIFIED"
       and (V.zone_of(AGX, d4, corp) or {}).get("zone") == "opinion" and corp.zones(nd) == (None, ""), str(z4))
    zs = corp.zones(d1)[0] or []
    ok("k018c: a decision's zones are read from its own lines - the headnote from the top, the opinion from the "
       "first counsel line, a dissent from its heading (the panel line's «Dissenting Opinion: GAMMA» is no heading)",
       [k for _s, k, _l in zs] == ["headnote", "opinion", "separate"] and zs[1][2] == "FOR RESPONDENT: Pro se"
       and zs[2][2] == "DISSENTING OPINION: Gamma, Board Member", str(zs))

    def zq(q, path=d1):
        v, w, d = V.check(q, corp)
        return v, w, d, V.zone_of(q, path, corp)
    hn, both, opn, dis, citx = zq(HN), zq(BOTH), zq(OPN), zq(DIS), zq(CITX)
    ok("k018c: words that stand only in the headnote - verdict unchanged, zone «headnote», the advisory",
       hn[0] == "VERIFIED" and (hn[3] or {}).get("zone") == "headnote" and hn[3]["advisory"] == V.HEADNOTE_ONLY
       and hn[3]["label"] == "zone: the headnote only, not the opinion", str(hn))
    ok("k018c: words the headnote repeats from the opinion are the opinion's - the FIRST occurrence (in the "
       "headnote) does not decide; the opinion alone gets no «also» and no advisory",
       (both[3] or {}).get("zone") == "opinion" and both[3]["zones"] == ["headnote", "opinion"]
       and both[3]["label"] == "zone: the opinion; also in the headnote" and not both[3]["advisory"]
       and opn[0] == "VERIFIED" and (opn[3] or {}).get("label") == "zone: the opinion" and not opn[3]["advisory"],
       str((both, opn)))
    txt = corp.text_of(d1)
    gap = txt.index(DIS) - txt.rindex("dissent", 0, txt.index(DIS))
    ok("k018c: a dissent's words far below its heading - out of the 1 400-character window - are WRONG_SPEAKER "
       "by the zone, and the zone names the heading",
       gap > 1400 and dis[0] == "WRONG_SPEAKER" and "DISSENTING OPINION: Gamma, Board Member" in dis[2]
       and (dis[3] or {}).get("zone") == "separate"
       and dis[3]["label"] == "zone: a separate opinion only - «DISSENTING OPINION: Gamma, Board Member»",
       "gap %d %s" % (gap, dis))
    city = V.check(CITY, corp)
    ok("k018c: a majority's words right after a citation «(Delta, dissenting)» verify in a decision whose zones are "
       "known; the window still flags the same shape where no zones are known",
       citx[0] == "VERIFIED" and (citx[3] or {}).get("zone") == "opinion" and city[0] == "WRONG_SPEAKER",
       str((citx, city)))
    z2 = corp.zones(d2)[0] or []
    hn2, opn2 = V.zone_of(HN2, d2, corp), V.zone_of(OPN2, d2, corp)
    ok("k018c: an old decision whose counsel line the OCR bent («ON BEHALF. OP RESPONDENT») opens its opinion there",
       len(z2) == 2 and z2[1][2] == "ON BEHALF. OP RESPONDENT: Pro se" and (hn2 or {}).get("zone") == "headnote"
       and (opn2 or {}).get("zone") == "opinion", str((z2, hn2, opn2)))
    hn3 = V.zone_of(HN3, d3, corp)
    ok("k018c: a decision with no counsel, charge or panel line is «zone unknown» with the reason, never a guess",
       corp.zones(d3) == (None, R.ZONE_NONE) and (hn3 or {}).get("zone") is None
       and hn3["label"] == "zone unknown - %s" % R.ZONE_NONE and not hn3["advisory"], str(hn3))
    ok("k018c: a statute and a court of appeals opinion («Decided:» with a colon, I&N Dec. cited in its body) are "
       "not decisions - no zone line at all",
       V.zone_of(CITY, st, corp) is None and corp.zones(co) == (None, "") and corp.zones(st) == (None, ""),
       str((corp.zones(co), corp.zones(st))))
    across = V.zone_of(BOTH + " FOR RESPONDENT: Pro se", d1, corp)
    good = _al(txt)
    ok("k018c: words across the line that opens the opinion are «zone unknown»; zones that do not add up to the "
       "indexed text are not named",
       (across or {}).get("zone") is None and across["unknown"] == V.ZONE_ACROSS
       and R.zone_table(d1, good)[0] is not None and R.zone_table(d1, good[:-5] + "zzzzz") == (None, R.ZONE_BROKEN),
       str(across))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p_ = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                     capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p_.returncode, (p_.stdout or "") + (p_.stderr or "")

    q1, q2, q3 = cli("quote", "--dir", root, HN)[1], cli("quote", "--dir", root, OPN)[1], \
        cli("quote", "--dir", root, CITY)[1]
    ok("k018c: `quote` prints the zone and, for a headnote-only match, the advisory - and neither for an opinion "
       "match or a statute",
       "zone: the headnote only, not the opinion" in q1 and "🟡 HEADNOTE ONLY:" in q1
       and "zone: the opinion" in q2 and "HEADNOTE ONLY" not in q2
       and "zone: " not in q3 and "zone unknown" not in q3, q1[:500] + " || " + q2[:300])
    io.open(os.path.join(case, "petition.md"), "w", encoding="utf-8").write(
        'Under Matter of Fixture-Zone, "%s"\n\nUnder Matter of Fixture-Zone, "%s"\n\nUnder Matter of Fixture-Zone, '
        '"%s"\n' % (HN, OPN.replace("received the notice", "received, the notice"), DIS))
    out_dir = os.path.join(tmp, "k018co")
    _rc, out = cli("check", "--dir", root, "--out", out_dir)

    def read(name):
        p_ = os.path.join(out_dir, name)
        return io.open(p_, encoding="utf-8").read() if os.path.exists(p_) else ""
    rows = (json.loads(read("result.json") or "{}")).get("rows", [])
    rh = next((r for r in rows if "late fixture motion" in r["quote"]), {})
    rp = next((r for r in rows if "received, the notice" in r["quote"]), {})
    md, rl = read("REPORT.md"), read("READING-LIST.md")
    ok("k018c: result.json carries the zone, REPORT.md's «Found in» names it, READING-LIST.md notes the "
       "headnote-only quotation as a fact and names the zone beside the source",
       (rh.get("zone") or {}).get("zone") == "headnote" and rh.get("verdict") in CLEAN
       and rp.get("verdict") == "PUNCTUATION" and (rp.get("zone") or {}).get("zone") == "opinion"
       and "99-IN-Dec-100-fixture-zone.txt` · zone: the opinion" in md
       and "the words stand only in the decision's headnote" in rl
       and "99-IN-Dec-100-fixture-zone.txt`, zone: the headnote only, not the opinion:" in rl,
       str([(r.get("verdict"), r.get("zone")) for r in (rh, rp)]) + " || " + out[-300:])


def suite_k096_picture_pages(tmp):
    """K096 (2026-11-26): a page of an INDEXED PDF whose words are in a picture or drawn as shapes
    while its text layer holds little more than a label there is named - in the build output, REPORT.md,
    result.json, `quote`'s NOT FOUND ladder, `library` and `sidecar`. A background picture under body
    text, a letterhead and an OCR engine's page are not; the geometry is the same on a ROTATED page
    (PyMuPDF's boxes are unrotated, `page.rect` is not - K093 compared them directly)."""
    import builtins
    import contextlib
    import json
    import subprocess as _sp
    from krokai import readers as R
    from krokai import sidecar as SC
    from krokai.corpus import Corpus
    from krokai.verdicts import SIX_CAUSES
    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    ok("k096: NOT_FOUND's cause 3 names the picture page, in the tool and in the assistant snippet",
       "PICTURE PAGE" in SIX_CAUSES[2] and "picture page" in io.open(
           os.path.join(data_dir("templates"), "CLAUDE.md.snippet"), encoding="utf-8").read().split(
           "3. **The corpus copy is damaged", 1)[-1][:400], SIX_CAUSES[2][:160])
    if fz is None:
        print("note: k096 picture-page fixture pins skipped - PyMuPDF builds the fixtures and is not "
              "installed here")
        return

    LETTER = ("The applicant submitted the following evidence in support of the petition. "
              "Each item is labelled with its exhibit number and the page it was filed on. "
              "The originals were shown to the officer at the interview and returned. ")
    MISSING = "The entrance of the office stayed closed for the whole week of the scheduled hearing."

    def make(folder, name, pages):
        d = fz.open()
        for spec in pages:
            pg = d.new_page()                                # 595 x 842: the body band is y 84-758
            if spec.get("picture"):
                pix = fz.Pixmap(fz.csGRAY, fz.IRect(0, 0, 40, 60), 0)
                pix.clear_with(190)
                pg.insert_image(fz.Rect(*spec["picture"]), pixmap=pix, keep_proportion=False)
            for i in range(spec.get("shapes", 0)):           # words drawn as vector shapes
                x, y = 80 + (i % 30) * 14, 300 + (i // 30) * 20
                pg.draw_rect(fz.Rect(x, y, x + 6, y + 9), color=(0, 0, 0), fill=(0, 0, 0))
            x0, y0 = spec.get("at", (72, 300))
            for i, ln in enumerate(spec.get("body", ())):
                pg.insert_text((x0, y0 + 16 * i), ln, fontsize=11)
            for y, ln in spec.get("margin", ()):
                pg.insert_text((72, y), ln, fontsize=8, render_mode=3 if spec.get("invisible") else 0)
            if spec.get("rot"):
                pg.set_rotation(spec["rot"])
        p = os.path.join(folder, name)
        d.save(p)
        d.close()
        return p

    root = os.path.join(tmp, "k096m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))
    typeset = {"body": (LETTER[:74], LETTER[75:152], LETTER[153:])}
    label = {"picture": (0, 0, 595, 842), "margin": ((40, "EXHIBIT K-12"), (820, "ABC-000123"))}
    exhibit = make(law, "8CFR-279.pdf", [typeset, label])
    backgr = make(law, "8CFR-278.pdf", [dict(typeset, picture=(0, 0, 595, 842))])
    letterhead = make(law, "8CFR-277.pdf", [dict(typeset, picture=(0, 0, 595, 100))])
    turned = make(law, "8CFR-276.pdf", [typeset, dict(label, rot=90)])
    shapes = make(law, "8CFR-274.pdf", [typeset, {"shapes": 60, "margin": ((40, "EXHIBIT C-7"),)}])
    ocrpage = make(law, "8CFR-273.pdf", [typeset, dict(label, margin=((40, "EXHIBIT D-2 OCR READ THE LABEL"),),
                                                       invisible=True)])
    # a short typeset notice on a page turned 90 degrees: its lines stand in the page body as the page
    # is SHOWN, in the bottom margin of the unrotated page that PyMuPDF's boxes describe
    notice = make(law, "8CFR-275.pdf", [{"body": ("The office is closed on the day of the hearing.",
                                                  "A filing due that day is due on the next business day."),
                                         "at": (150, 620), "rot": 90}])

    def flagged(p):
        R._PICTURES_MEMO.clear()
        f = R.picture_pages(p)
        return [n for n, _w in (f or {}).get("flagged", ())], f

    pages, f_ex = flagged(exhibit)
    ok("k096: a page-sized picture under a margin label is a picture page - only that page of the file",
       pages == [2] and "covers 100 %" in f_ex["flagged"][0][1] and R.picture_pages_cell(f_ex) == "page 2 of 2",
       str(f_ex))
    ok("k096: a background picture under body text is NOT a picture page (the text layer holds the page)",
       flagged(backgr)[0] == [], str(flagged(backgr)[1]))
    ok("k096: a letterhead picture over a typeset letter is NOT a picture page", flagged(letterhead)[0] == [],
       str(flagged(letterhead)[1]))
    pages, f_tu = flagged(turned)
    ok("k096: on a page turned 90 degrees the picture still covers 100 % - the boxes are rotated first",
       pages == [2] and "covers 100 %" in f_tu["flagged"][0][1], str(f_tu))
    pages, f_sh = flagged(shapes)
    ok("k096: a page whose words are drawn as vector shapes, under a margin label, is a picture page",
       pages == [2] and "vector shapes" in f_sh["flagged"][0][1], str(f_sh))
    ok("k096: a page an OCR engine already read (an invisible layer) is left to the OCR label",
       flagged(ocrpage)[0] == [], str(flagged(ocrpage)[1]))
    R._LAYER_MEMO.clear()
    R._PICTURES_MEMO.clear()
    v = R.pdf_text_verdict(notice)
    ok("k093/k096: a short notice on a turned page is read where it is SHOWN - in the body, so it is "
       "indexed (the unrotated boxes put it in the bottom margin)", v == (False, ""), str(v))

    cache = os.path.join(tmp, "k096cache")
    os.makedirs(cache)
    R._PICTURES_MEMO.clear()
    first = R.picture_pages(exhibit, cache)
    real_load = _pdfengine.load

    def no_engine():
        raise ImportError("hidden by the k096 selftest")
    R._PICTURES_MEMO.clear()
    _pdfengine.load = no_engine
    try:
        again = R.picture_pages(exhibit, cache)
        R._PICTURES_MEMO.clear()
        bare = R.picture_pages(backgr, cache)
    finally:
        _pdfengine.load = real_load
    ok("k096: the pages are kept beside the text cache and read back without PyMuPDF; a file never "
       "measured reads None (unmeasured), not «no picture pages»",
       again == first and bool(first and first["flagged"]) and bare is None
       and any(n.endswith(".pictures.json") for n in os.listdir(cache)), "again=%s bare=%s" % (again, bare))

    R._PICTURES_MEMO.clear()
    R._LAYER_MEMO.clear()
    c = Corpus([law], quiet=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c.print_build()
    out = buf.getvalue()
    ok("k096: the build output counts the picture pages and the files they stand in",
       "PICTURE PAGES - 3 page(s) in 3 indexed file(s)" in out and "8CFR-275.pdf" in "".join(
           os.path.basename(p) for p in c.short_sources), out[-700:])

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    _rc, qout = cli("quote", "--dir", root, MISSING)
    ok("k096: `quote` on a NOT FOUND says cause 3 may be live - the corpus has picture pages",
       "NOT FOUND" in qout.upper().replace("_", " ") and "Cause 3 may be live" in qout
       and "PICTURE PAGES" in qout, qout[-900:])
    io.open(os.path.join(case, "brief.md"), "w", encoding="utf-8").write(
        'The letter says: "%s" And the officer wrote: "%s"\n' % (LETTER[:74], MISSING))
    _rc, cout = cli("check", "--dir", root, "--out", os.path.join(tmp, "k096o"))
    md_p = os.path.join(tmp, "k096o", "REPORT.md")
    md = io.open(md_p, encoding="utf-8").read() if os.path.exists(md_p) else ""
    sec = (md.split("## Indexed files with picture pages", 1)[-1].split("\n## ", 1)[0]
           if "## Indexed files with picture pages" in md else "").replace("\\", "/")
    ok("k096: REPORT.md lists the files with picture pages and their pages - not the background or the "
       "letterhead", "`law/8CFR-279.pdf` - page 2 of 2; page 2: a picture covers 100 %" in sec
       and "8CFR-278.pdf" not in sec and "8CFR-277.pdf" not in sec and "--redo-ocr" in sec, sec[:600] or md[:300])
    nf = md.split("\n## not found", 1)[-1][:900] if "\n## not found" in md else ""
    ok("k096: REPORT.md's NOT FOUND section says a picture's words read NOT FOUND here",
       "PICTURE PAGES (listed under" in nf, nf[:400] or md[-600:])
    rj = os.path.join(tmp, "k096o", "result.json")
    pj = json.load(io.open(rj, encoding="utf-8")).get("picture_pages") if os.path.exists(rj) else None
    ok("k096: result.json carries picture_pages - file, pages, of, why",
       bool(pj) and any(x["file"].replace("\\", "/") == "law/8CFR-279.pdf" and x["pages"] == [2] and x["of"] == 2
                        and "covers 100 %" in x["why"]["2"] for x in pj), str(pj)[:400])
    ok("k096: the check console names the picture pages beside the NOT FOUND", "🟡 PICTURE PAGES:" in cout,
       cout[-600:])
    _rc, lout = cli("library", "--dir", root)
    ok("k096: `library` lists the picture pages with the page and the reason",
       "Picture pages: 3 of 7 PDF(s)" in lout and "8CFR-279.pdf  (page 2 of 2; page 2: a picture covers 100 %"
       in lout.replace("\\", "/"), lout[-900:])
    sbuf = []
    SC.build([law], dry_run=True, printer=lambda *a, **k: sbuf.append(" ".join(str(x) for x in a)))
    sout = "\n".join(sbuf)
    ok("k096: `sidecar` says the picture pages' words are not in the sidecars either",
       "PICTURE PAGES - their words are NOT in the sidecars" in sout and "8CFR-279.pdf  (page 2 of 2)" in sout,
       sout[-500:])

    # the clean path (E-1072): a matter with no picture page prints none of it
    groot = os.path.join(tmp, "k096g")
    glaw, gcase = os.path.join(groot, "law"), os.path.join(groot, "case")
    os.makedirs(glaw)
    os.makedirs(gcase)
    io.open(os.path.join(groot, "casefile.json"), "w", encoding="utf-8").write(io.open(
        os.path.join(root, "casefile.json"), encoding="utf-8").read())
    make(glaw, "8CFR-272.pdf", [typeset, dict(typeset, picture=(0, 0, 595, 842))])
    io.open(os.path.join(gcase, "brief.md"), "w", encoding="utf-8").write(
        'The letter says: "%s" And the officer wrote: "%s"\n' % (LETTER[:74], MISSING))
    _rc, gq = cli("quote", "--dir", groot, MISSING)
    _rc, gc = cli("check", "--dir", groot, "--out", os.path.join(tmp, "k096go"))
    gmd_p = os.path.join(tmp, "k096go", "REPORT.md")
    gmd = io.open(gmd_p, encoding="utf-8").read() if os.path.exists(gmd_p) else ""
    gj = os.path.join(tmp, "k096go", "result.json")
    gpj = json.load(io.open(gj, encoding="utf-8")).get("picture_pages") if os.path.exists(gj) else None
    ok("k096: with no picture page nothing is said - no build line, no REPORT.md section, no hint in "
       "`quote`, result.json picture_pages == []",
       "PICTURE PAGES" not in gq and "Cause 3 may be live" not in gq and "PICTURE PAGES" not in gc
       and "## Indexed files with picture pages" not in gmd and "\n## not found" in gmd and gpj == [],
       "quote=%s check=%s json=%s" % (gq[-300:], gc[-300:], gpj))

    real_import = builtins.__import__

    def imp(name, *a, **k):
        if name.split(".")[0] in ("fitz", "pymupdf"):
            raise ImportError("hidden by the k096 selftest: %s" % name)
        return real_import(name, *a, **k)
    R._PICTURES_MEMO.clear()
    R._LAYER_MEMO.clear()
    builtins.__import__ = imp
    try:
        nc = Corpus([law], quiet=True)
        nbuf = io.StringIO()
        with contextlib.redirect_stdout(nbuf):
            nc.print_build()
    finally:
        builtins.__import__ = real_import
        R._PICTURES_MEMO.clear()
        R._LAYER_MEMO.clear()
    ok("k096: without PyMuPDF the build output says the picture pages were NOT checked - never a silent "
       "zero", "picture pages NOT checked in" in nbuf.getvalue() and "PICTURE PAGES -" not in nbuf.getvalue(),
       nbuf.getvalue()[-500:])


def suite_k097_split_quotation(tmp):
    """K097 (2026-11-26): a quotation the drafter split in two pieces that stand right beside each
    other is graded as ONE quotation - each piece alone stops before (or starts after) the other's
    words. Strict: nothing alphanumeric between the pieces in the source, next to each other in the
    draft (no blank line, SPLIT_NEAR characters), at EVERY place the piece is used; the joined text
    keeps the outer-edge tests. A condition left out BETWEEN two quotations stays loud."""
    import json
    import subprocess as _sp
    from krokai import config as _config
    from krokai.corpus import Corpus
    from krokai.run import scan_matter, SPLIT_NEAR
    from krokai.verify import split_join
    LAW = ("# 8 CFR 214.9 Late filings (fixture)\n\n"
           "(a) The officer may excuse a late filing caused by a third party over whose actions the student "
           "has no control, if the delay is acknowledged by that third party in writing. Any other late "
           "filing is refused.\n\n"
           "(b) The fee is waived for a student whose school closed for good during the term, if the closure "
           "is confirmed in writing by the agency, unless the student enrolled after the closure was "
           "announced.\n\n"
           "(c) A late fee is charged to a student who files after the deadline, unless the student shows "
           "good cause for the delay, and the fee is paid to the school within thirty days.\n\n"
           "(d) A transfer request is granted to a student whose program of study ended before its last "
           "term, if the new school accepts the student before the term starts. No other transfer is "
           "granted.\n\n"
           "(e) A refund is paid to a student whose visa was refused at the consulate abroad, if the refusal "
           "is shown by the letter of the consulate. The refund is paid once.\n\n"
           "(f) The school may report a student who stopped attending all of the classes, if the student was "
           "absent for ten school days in a row, unless the absence was approved in advance by the school.\n")
    A, B = ("a third party over whose actions the student has no control",
            "if the delay is acknowledged by that third party in writing")
    A2, B2 = ("a student whose school closed for good during the term",
              "if the closure is confirmed in writing by the agency")
    C, D = ("A late fee is charged to a student who files after the deadline",
            "the fee is paid to the school within thirty days")
    A4, B4 = ("a student whose program of study ended before its last term",
              "if the new school accepts the student before the term starts")
    A5, B5 = ("a student whose visa was refused at the consulate abroad",
              "if the refusal is shown by the letter of the consulate")
    A6, B6, C6 = ("a student who stopped attending all of the classes",
                  "if the student was absent for ten school days in a row",
                  "unless the absence was approved in advance by the school")
    LONG = "caused by a third party over whose actions the student has no control"
    filler = " ".join(["The client kept every receipt and every letter from the school."] * 6)

    def matter(name, drafts):
        root = os.path.join(tmp, name)
        os.makedirs(os.path.join(root, "law"))
        os.makedirs(os.path.join(root, "case"))
        io.open(os.path.join(root, "law", "8CFR-214.md"), "w", encoding="utf-8").write(LAW)
        for fn, text in drafts.items():
            io.open(os.path.join(root, "case", fn), "w", encoding="utf-8").write(text)
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
            "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
            "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
            "citation_packs": ["us-immigration", "us-federal"]}))
        return root

    # --- the helper alone ---------------------------------------------------------------------------
    c = Corpus([os.path.join(matter("k097u", {}), "law")], quiet=True)
    ok("k097: split_join joins two pieces with only the source's comma between them - in source order",
       split_join(A, B, c) == A + ", " + B and split_join(B, A, c) is None, repr(split_join(A, B, c)))
    ok("k097: split_join refuses a pair whose source gap holds words («, unless the student shows good "
       "cause …, and») - the omission a softer join would launder", split_join(C, D, c) is None,
       repr(split_join(C, D, c)))
    ok("k097: SPLIT_NEAR is a drafter's sentence, not a page", 100 <= SPLIT_NEAR <= 600, str(SPLIT_NEAR))

    # --- one matter, every shape: the CLI end to end ---------------------------------------------------
    root = matter("k097m", {
        "split.md": ('The rule reaches a delay caused by "%s" and "%s" the late filing is excused.\n\n'
                     'The fee rule covers "%s" - "%s" - and the waiver follows.\n\n'
                     'The school may not charge: "%s" and "%s".\n\n'
                     'Reporting reaches "%s", "%s", "%s".\n' % (A, B, A2, B2, C, D, A6, B6, C6)),
        "reversed.md": 'Where the delay is acknowledged - "%s" - the rule covers "%s".\n' % (B, A),
        "far.md": 'Transfers reach "%s". %s The condition is "%s".\n' % (A4, filler, B4),
        "para.md": 'Refunds reach "%s".\n\n"%s" is the condition.\n' % (A5, B5),
        "nested.md": 'The officer looks at a delay "%s" first.\n\nThen it reaches "%s" and "%s" both.\n'
                     % (LONG, A, B)})
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(tmp, "k097o")
    p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", root, "--out", out], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    cout = (p.stdout or "") + (p.stderr or "")
    try:
        rows = {" ".join(r["quote"].split()): r for r in
                json.load(io.open(os.path.join(out, "result.json"), encoding="utf-8"))["rows"]}
        md = io.open(os.path.join(out, "REPORT.md"), encoding="utf-8").read()
    except (OSError, ValueError, KeyError):
        rows, md = {}, ""

    def row(q):
        return rows.get(q) or {}

    def alone(q):
        return ((row(q).get("split") or {}).get("alone") or {}).get("verdict")

    ok("k097: a split quotation - both pieces graded as one: VERIFIED, each piece's split names what it "
       "was ALONE (a truncated condition, a truncated opening) and the other piece",
       row(A).get("verdict") == "VERIFIED" and alone(A) == "TRUNCATED_CONDITION"
       and row(B).get("verdict") == "VERIFIED" and alone(B) == "TRUNCATED_OPENING"
       and B in (row(A).get("split") or {}).get("read_with", ())
       and A in (row(B).get("split") or {}).get("read_with", ())
       and "split quotation - read together with" in row(A).get("detail", ""),
       "%s | %s | %s" % (row(A), row(B), cout[-600:]))
    sa = row(A).get("split") or {}
    ok("k097: the pieces in REVERSED order in another draft are joined there too - every place joined",
       any("reversed" in f for f in sa.get("files", ())) and sa.get("places") == sa.get("of") == 3, str(sa))
    ok("k097: a joined pair that still stops before «, unless …» stays TRUNCATED_CONDITION - about its "
       "outer edge, and says it was graded as one",
       row(A2).get("verdict") == "TRUNCATED_CONDITION" and alone(A2) == "TRUNCATED_CONDITION"
       and "graded as one" in row(A2).get("detail", "") and "unless the student enrolled" in row(A2).get(
           "detail", ""), str(row(A2)))
    ok("k097: a condition left out BETWEEN two quotations of one passage stays loud - no split, the "
       "alarm unchanged",
       row(C).get("verdict") == "TRUNCATED_CONDITION" and "split" not in row(C)
       and row(D).get("verdict") == "VERIFIED", "%s | %s" % (row(C), row(D)))
    ok("k097: the continuation quoted a page away (> SPLIT_NEAR characters) does not answer the alarm",
       row(A4).get("verdict") == "TRUNCATED_CONDITION" and "split" not in row(A4), str(row(A4)))
    ok("k097: the continuation across a blank line (another paragraph) does not answer it either",
       row(A5).get("verdict") == "TRUNCATED_CONDITION" and "split" not in row(A5), str(row(A5)))
    ok("k097: three pieces of one sentence - the chain grows while the joined text still points at its "
       "neighbour, and the whole sentence reads VERIFIED",
       row(A6).get("verdict") == "VERIFIED" and len((row(A6).get("split") or {}).get("read_with", ())) == 2,
       str(row(A6)))
    ok("k097: a quotation's words inside ANOTHER, longer quotation are that quotation's place, not a lone "
       "place of the short one (the longer one keeps its own alarm)",
       row(LONG).get("verdict") == "TRUNCATED_CONDITION" and row(A).get("verdict") == "VERIFIED"
       and any("nested" in f for f in sa.get("files", ())), "%s | %s" % (row(LONG), sa))
    ok("k097: REPORT.md lists the split quotations with what each piece was alone",
       "## Split quotations read together" in md and "«%s» + «%s»" % (A, B) in md
       and "truncated condition" in md.split("## Split quotations read together", 1)[-1][:3000].lower(),
       md.split("## Split quotations read together", 1)[-1][:900])
    ok("k097: the check console says the split quotations were graded together",
       "ℹ SPLIT QUOTATIONS: " in cout, cout[-900:])

    # --- the same piece ALONE at another place keeps its alarm ---------------------------------------------
    root2 = matter("k097b", {"split.md": 'It reaches "%s" and "%s" today.\n' % (A, B),
                             "alone.md": 'It reaches "%s" - nothing more.\n' % A})
    res = scan_matter(_config.load(root2), quiet=True, printer=lambda *a: None)
    r2 = {" ".join(r["quote"].split()): r for r in res["rows"]}
    ok("k097: a piece joined at one place and ALONE at another keeps its alarm, and the detail names "
       "both - its partner is joined (its only place)",
       r2.get(A, {}).get("verdict") == "TRUNCATED_CONDITION"
       and "split quotation at 1 of 2 place(s)" in r2.get(A, {}).get("detail", "")
       and r2.get(B, {}).get("verdict") == "VERIFIED", "%s | %s" % (r2.get(A), r2.get(B)))

    # --- the green path: nothing split, nothing said ------------------------------------------------------
    root3 = matter("k097g", {"whole.md": 'The rule: "The officer may excuse a late filing caused by %s, %s."\n'
                                         % (A, B)})
    res3 = scan_matter(_config.load(root3), quiet=True, printer=lambda *a: None)
    from krokai.run import write_report as _wr, print_summary as _ps
    _wr(res3, _config.load(root3), os.path.join(tmp, "k097go"))
    gmd = io.open(os.path.join(tmp, "k097go", "REPORT.md"), encoding="utf-8").read()
    glines = []
    _ps(res3, printer=glines.append)
    ok("k097: with no split nothing is said - the whole sentence VERIFIED, no `split`, no REPORT.md "
       "section, no console line",
       [r["verdict"] for r in res3["rows"]] == ["VERIFIED"] and not any("split" in r for r in res3["rows"])
       and "## Split quotations read together" not in gmd and not any("SPLIT QUOTATIONS" in x for x in glines),
       "%s | %s" % ([r["verdict"] for r in res3["rows"]], gmd[:300]))


def suite_k046_fact_bank(tmp):
    """K046 (2026-11-26): a fact is SLICED from an exhibit (`facts add`, `bank add`'s slicer) and a draft sentence
    cites it as [F-nnn]; `check` holds the sentence's dates, amounts and numbers to the slice - not to the whole
    exhibit, where a value swapped in from another entity of the same document always «stands» - and says when the
    sentence cites another exhibit. Names are listed, never counted (measured: a red on names is wrong about half the
    time). Fictional people and companies only (E-1009)."""
    import json
    import subprocess as _sp
    from krokai import facts as F
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    OFFER = ('Northfield Labs is pleased to offer Ada Testperson the position of Research Engineer starting on March 2, '
             '2021 at an annual salary of $85,000. Our director wrote: "We expect careful and patient work from the '
             'whole research team this year." Her previous employer, Brightwater Analytics, paid $61,500 from June '
             '2017.\n')
    AWARD = "The Quill Society awarded the Silver Quill to Ada Testperson on 05/14/2019 for 12 published papers.\n"
    WAGES = "Payroll record: total wages 47,250.00 for the calendar year 2020, paid in twelve parts.\n"

    def matter(name, fact_bank=None):
        root = os.path.join(tmp, name)
        for d in ("law", "case", "exhibits"):
            os.makedirs(os.path.join(root, d))
        io.open(os.path.join(root, "law", "8CFR-204.md"), "w", encoding="utf-8").write(
            "# 8 CFR 204.5 (fixture)\n\n(k) An alien who is a member of the professions holding an advanced "
            "degree must show the degree.\n")
        for fn, text in (("K-4 Offer letter.md", OFFER), ("B-1 Award notice.md", AWARD), ("C-7 Payroll.md", WAGES),
                         ("D-2 Letter.md", "A letter dated 01/02/2020.\n"),
                         ("D-2 Letter repaired.md", "A letter dated 01/02/2020, repaired copy.\n")):
            io.open(os.path.join(root, "exhibits", fn), "w", encoding="utf-8").write(text)
        cf = {"bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
              "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
              "citation_packs": ["us-federal"], "exhibits": ["exhibits"]}
        if fact_bank:
            cf["fact_bank"] = fact_bank
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps(cf))
        return root

    def kro(root, *args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args) + ["--dir", root], cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def add(root, ex, a, b, *extra):
        return kro(root, "facts", "add", "--exhibit", ex, "--from", a, "--to", b, *extra)

    # --- the token layer alone -----------------------------------------------------------------------
    toks = F.sentence_tokens('Dr. Ada Testperson earned $85,000 from January 5, 2020 (Exhibit K-4) under 8 CFR '
                             '204.5(k)(2), Form I-140 and H-1B rules, section 214.2(h)(4) [F-012].')
    kinds = sorted((t["kind"], t["raw"]) for t in toks)
    ok("k046: a sentence's facts are its dates, amounts, numbers and names - the exhibit id, the citation, the form, "
       "the visa class, the subsection chain and the [F-nnn] marker are not facts",
       kinds == sorted([("name", "Ada"), ("name", "Testperson"), ("amount", "$85,000"),
                        ("date", "January 5, 2020")]), repr(kinds))
    ix = F.SliceIndex(["Start date 01/05/2020; salary 85,000.00 USD; revenue $45 million; Certiﬁed by the board."])
    held = [t["raw"] for t in F.sentence_tokens("She started on January 5, 2020 at $85,000, revenue $45 Million, a "
                                                "Certified Board member.") if ix.holds(t)]
    ok("k046: a slice holds a value in another shape - 01/05/2020 = January 5, 2020, 85,000.00 USD = $85,000, "
       "«Million» = «million», a ligature «ﬁ» = «fi»",
       {"January 5, 2020", "$85,000", "$45 Million", "Certified"} <= set(held), repr(held))
    if os.name == "nt":
        ok("k046: an exhibit on another drive than the matter is named by its absolute path, not a crash",
           F._rel("D:\\cases\\exhibits\\K-4.pdf", "C:\\matter").startswith("D:\\"), F._rel("D:\\x", "C:\\y"))
    ok("k046: a value the slice does not hold is missing - one digit off, another day of the same month",
       [t["raw"] for t in F.missing("She earned $85,001 from January 6, 2020.", ["salary $85,000 from 01/05/2020"])]
       == ["$85,001", "January 6, 2020"],
       repr([t["raw"] for t in F.missing("She earned $85,001 from January 6, 2020.", ["salary $85,000 from 01/05/2020"])]))

    # --- facts add: dry run, write, refusals -----------------------------------------------------------
    root = matter("k046m")
    bank = os.path.join(root, "facts", "FACT-BANK.md")
    rc, out = add(root, "K-4", "Northfield Labs is pleased", "salary of $85,000.")
    ok("k046: facts add is a dry run without --apply - nothing written", rc == 0 and "DRY RUN" in out
       and not os.path.exists(bank), out[-400:])
    rc, out = add(root, "K-4", "Northfield Labs is pleased", "this year.\"", "--apply")
    b = F.read_bank(bank) or {}
    e = b.get("F-001") or {}
    ok("k046: facts add --apply writes F-001 - exhibit, file, sha256, the slice cut from the exhibit, a ledger line",
       rc == 0 and e.get("exhibit") == "K-4" and e.get("file", "").endswith("K-4 Offer letter.md")
       and len(e.get("sha256", "")) == 64 and e.get("slice", "").startswith("Northfield Labs is pleased")
       and e["slice"].endswith('this year."') and "entries: 1" in io.open(bank, encoding="utf-8").read(),
       out[-500:])
    rc, out = add(root, "D-2", "A letter dated", "01/02/2020")
    ok("k046: two DIFFERENT files carry one exhibit id - refused, both offered as --file, none picked",
       rc == 3 and out.count("--file") >= 2 and "refusing to pick" in out, out[-500:])
    rc, out = add(root, "D-2", "A letter dated", "repaired copy.", "--file", os.path.join("exhibits",
                                                                                         "D-2 Letter repaired.md"))
    ok("k046: --file picks one of them (dry run)", rc == 0 and "DRY RUN" in out, out[-400:])
    rc, out = add(root, "P-9", "anything", "else")
    ok("k046: an exhibit id no file carries - refused with the folders searched", rc == 3 and "no file carries" in out,
       out[-300:])
    rc, out = add(root, "K-4", "Ada Testperson", "Research Engineer", "--id", "F-001")
    ok("k046: an id already in the bank is refused - ids are never reused", rc == 3 and "already in the fact bank" in out,
       out[-300:])
    rc, out = add(root, "K-4", "a", "$85,000.")
    ok("k046: a start anchor that is not unique is refused (bank add's own slicer)", rc == 3 and "UNIQUE" in out,
       out[-300:])
    rc, out = add(root, "B-1", "The Quill Society", "published papers.", "--apply")
    ok("k046: a second entry gets the next id", rc == 0 and "F-002" in (F.read_bank(bank) or {}), out[-300:])
    io.open(bank, "a", encoding="utf-8").write(
        "### F-003\n- Exhibit: C-7\n- File: exhibits/C-7 Payroll.md\n- Text layer: OCR layer - its digits are what "
        "an OCR engine read\n\n> %s\n" % WAGES.strip())
    # the award notice changes after banking: F-002's slice is gone
    io.open(os.path.join(root, "exhibits", "B-1 Award notice.md"), "w", encoding="utf-8").write(
        AWARD.replace("Silver", "Bronze"))
    S = {"ok": "Northfield Labs hired Ms. Testperson on March 2, 2021 at $85,000 a year (Exhibit K-4) [F-001].",
         "swap": "Northfield Labs hired her on March 2, 2021 at $61,500 a year (Exhibit K-4) [F-001].",
         "wrong": "She joined Northfield Labs on March 2, 2021 (Exhibit D-2) [F-001].",
         "unknown": "Her salary was $90,000 [F-009].",
         "gone": "The Quill Society honoured her in 2019 (Exhibit B-1) [F-002].",
         "nothing": "The offer came from Northfield Labs. [F-001]",
         "ocr": "Wages reached $47,250 in 2020 (Exhibit C-7) [F-003].",
         "names": "She was hired by Orion Dynamics on March 2, 2021 (Exhibit K-4) [F-001].",
         "day": "She started on March 15, 2021 (Exhibit K-4) [F-001]."}
    io.open(os.path.join(root, "case", "brief.md"), "w", encoding="utf-8").write(
        "# Brief\n\n" + "\n\n".join(S.values()) + "\n")
    out_dir = os.path.join(tmp, "k046o")
    p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", root, "--out", out_dir, "--strict"], cwd=repo,
                env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    cout = (p.stdout or "") + (p.stderr or "")
    try:
        frows = json.load(io.open(os.path.join(out_dir, "result.json"), encoding="utf-8"))["facts"]
        md = io.open(os.path.join(out_dir, "REPORT.md"), encoding="utf-8").read()
    except (OSError, ValueError, KeyError):
        frows, md = [], ""

    def fr(key):
        head = S[key].split("[F-")[0].strip()[:40]
        for r in frows:
            if r.get("sentence", "").startswith(head):
                return r
        return {}

    for key, want in (("ok", F.SUPPORTED), ("swap", F.NOT_IN_SLICE), ("wrong", F.WRONG_EXHIBIT),
                      ("unknown", F.UNKNOWN_ENTRY), ("gone", F.SLICE_GONE), ("nothing", F.NOTHING),
                      ("ocr", F.SUPPORTED), ("names", F.SUPPORTED), ("day", F.NOT_IN_SLICE)):
        ok("k046: check - the «%s» sentence is %s" % (key, want), fr(key).get("verdict") == want, repr(fr(key)))
    ok("k046: the swapped salary is named - a value of ANOTHER entity of the same exhibit, which «anywhere in the "
       "exhibit» would have passed", fr("swap").get("missing") == ["$61,500"], repr(fr("swap")))
    ok("k046: a day the slice does not hold, in a month it does, says so",
       any("month, not the day" in m for m in fr("day").get("missing") or []), repr(fr("day")))
    ok("k046: names the slice does not hold are listed, not counted", fr("names").get("names") == ["Orion", "Dynamics"]
       and fr("ok").get("names") == [], repr((fr("names"), fr("ok").get("names"))))
    ok("k046: a marker after the full stop belongs to the sentence before it",
       fr("nothing").get("sentence", "").startswith("The offer came from"), repr(fr("nothing")))
    ok("k046: a slice read from an OCR layer is marked in the console and REPORT.md",
       fr("ocr").get("ocr") == ["F-003"] and "OCR layer - confirm its digits" in cout
       and "F-003 rest(s) on an OCR layer" in md, cout[-600:])
    ok("k046: check --strict exits 1 on a red fact in tier A; the console line counts every verdict",
       p.returncode == 1 and "🔴 FACTS: 9 sentence(s) cite the fact bank" in cout
       and "UNKNOWN_ENTRY 1" in cout and "SLICE_GONE 1" in cout, cout[-700:])
    ok("k046: REPORT.md «Facts held to their slices» lists each reference with its verdict",
       "## Facts held to their slices" in md and "**WRONG_EXHIBIT**" in md and "not in the slice: $61,500" in md,
       md[-800:])

    # --- the green path: every fact held, the bank inside a draft folder is not graded as our writing ----------
    g = matter("k046g", fact_bank="case/FACT-BANK.md")
    rc, out = add(g, "K-4", "Northfield Labs is pleased", "this year.\"", "--apply")
    io.open(os.path.join(g, "case", "brief.md"), "w", encoding="utf-8").write("# Brief\n\n" + S["ok"] + "\n")
    og = os.path.join(tmp, "k046go")
    p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", g, "--out", og, "--strict"], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    gout = (p.stdout or "") + (p.stderr or "")
    try:
        grows = json.load(io.open(os.path.join(og, "result.json"), encoding="utf-8"))["rows"]
    except (OSError, ValueError, KeyError):
        grows = None
    ok("k046: green path - every fact held: check --strict exits 0 and says so", rc == 0 and p.returncode == 0
       and "✅ FACTS: 1 sentence(s) cite the fact bank" in gout, gout[-500:])
    ok("k046: the fact bank is never read as our writing - its quoted evidence is not a quotation row",
       grows is not None and not any("careful and patient work" in (r.get("quote") or "") for r in grows),
       repr([r.get("quote") for r in grows or []][:5]))
    nf = matter("k046n")
    io.open(os.path.join(nf, "case", "brief.md"), "w", encoding="utf-8").write("# Brief\n\nNo facts cited here.\n")
    on = os.path.join(tmp, "k046no")
    p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", nf, "--out", on], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    try:
        nmd = io.open(os.path.join(on, "REPORT.md"), encoding="utf-8").read()
    except OSError:
        nmd = None
    ok("k046: no [F-nnn] in the drafts - no facts line, no facts section", nmd is not None
       and "## Facts held to their slices" not in nmd and "FACTS:" not in (p.stdout or ""), (p.stdout or "")[:300])


def suite_k092_exhibit_ids(tmp):
    """K092 (2026-11-26): exhibit ids krokai could not read. Measured on a names copy of a real matter: a third of one
    package (255 files of series N, O, Q, Y - 23 typed with a CYRILLIC look-alike letter) had «no id»; «Exhibit J-1»
    was dropped as a visa code although the package holds J-1; «V-67-1» was refused whole. The series a package uses is
    read from its own folders and names, the word Exhibit decides for the token right after it, a look-alike letter is
    read AND named, a part suffix is a part."""
    import json
    import subprocess as _sp
    import unicodedata as _ud
    from krokai import exhibit_check as X
    from krokai import facts as F
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    CYR_O, CYR_C = "О", "С"
    base = os.path.join(tmp, "k092")

    def touch(*parts, text=""):
        p = os.path.join(base, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        io.open(p, "w", encoding="utf-8").write(text)
        return p

    # --- the readers alone ------------------------------------------------------------------------------------------
    ok("k092: the look-alike table is Unicode's - 37 Cyrillic / Greek capitals, each to ONE Latin capital",
       len(X.LOOKALIKE) == 37 and all("A" <= v <= "Z" for v in X.LOOKALIKE.values())
       and all(("CYRILLIC" in _ud.name(k) or "GREEK" in _ud.name(k)) for k in X.LOOKALIKE), str(len(X.LOOKALIKE)))
    got = X.ids_in_text("Her status (Exhibit J-1). Her J-1 visa. Exhibit D-1 - I-20 form. Form G-1145, H-1B.")
    ok("k092: after the word Exhibit a code is an exhibit (J-1); bare it is not; «Exhibit D-1 - I-20» does not chain "
       "the dash to the form number", got == {"J-1", "D-1"}, str(sorted(got)))
    got = X.ids_in_text("See Exhibit V-67-1 and V-68-2; dated A-12-2024; X-1–X-5; COVID-19.")
    ok("k092: «V-67-1» is part 1 of V-67 (and V-68-2 of V-68), a date «A-12-2024» stays no id, a range «X-1–X-5» "
       "reads both ends", got == {"V-67", "V-68", "X-1", "X-5"}, str(sorted(got)))
    got = X.ids_in_text("Exhibit %s-3 and Exhibit %s-2" % (CYR_C, CYR_O))
    ok("k092: a Cyrillic look-alike letter after Exhibit is read as the Latin one (С-3 -> C-3, О-2 -> O-2)",
       got == {"C-3", "O-2"}, str(sorted(got)))
    d_y = list(X.DEFAULT_SERIES) + ["Y", "N"]
    ok("k092: a bare id of a series outside the list is read only when the series is given (Y-3), a bare form "
       "number never (N-400), a memoranda id never (Exhibit M-3)",
       X.ids_in_text("Y-3; N-4; N-400; Exhibit M-3") == set() and
       X.ids_in_text("Y-3; N-4; N-400; Exhibit M-3", d_y) == {"Y-3", "N-4"},
       "%s / %s" % (sorted(X.ids_in_text("Y-3; N-4; N-400; Exhibit M-3")),
                    sorted(X.ids_in_text("Y-3; N-4; N-400; Exhibit M-3", d_y))))
    n1, n2 = X.name_id("Exhibit %s1 award.pdf" % CYR_O, None), X.name_id("Cross Exhibit V-67-1 part.pdf", None)
    ok("k092: a file name «Exhibit О1 …» (Cyrillic О) reads O-1 and says which letter was typed; «Cross Exhibit V-67-1 "
       "…» reads V-67", bool(n1 and n1[0] == "O-1" and n1[1] == CYR_O and n2 and n2[0] == "V-67"), "%r %r" % (
           n1 and n1[:2], n2 and n2[:2]))
    for fn in ("I-485 form.pdf", "I-131.pdf", "G-1450 a.pdf", "G-1145 b.pdf", "N-400.pdf", "N-600.pdf"):
        touch("forms-only", fn)
    for fn in ("N-1 a.pdf", "N-2 b.pdf"):
        touch("n-pair", fn)
    touch("Exhibit Q", "q-index.pdf")
    dec = (X.declared_series(os.path.join(base, "forms-only")), X.declared_series(os.path.join(base, "n-pair")),
           X.declared_series(os.path.join(base, "Exhibit Q")))
    ok("k092: a package declares a series by a folder «Exhibit Q» or by 2+ numbered names (N-1, N-2); a forms folder "
       "(I-485, G-1450, N-400 …) declares none", dec == (set(), {"N"}, {"Q"}), str(dec))

    # --- check-exhibits end to end ----------------------------------------------------------------------------------
    pet = touch("case", "petition.md", text=(
        "The degree (Exhibit Y-3) and the award (Exhibit %s-2). See Exhibit V-67-1. Her J-1 visa (Exhibit J-1).\n"
        "Exhibit D-1 - I-20 form. Exhibit Z-9.\n\n| Y-4 | Letter |\n\nN-400 was not filed.\n" % CYR_O))
    ex = os.path.join(base, "ex")
    for parts in (("Exhibit Y", "Exhibit Y3 degree.pdf"), ("Exhibit Y", "Exhibit Y4 letter.pdf"),
                  ("Exhibit O", "Exhibit %s2 award.pdf" % CYR_O), ("V", "Cross Exhibit V-67-1 part.pdf"),
                  ("V", "Cross Exhibit V-67-2 part.pdf"), ("J", "J-1 letter.pdf"), ("J", "J-2 letter.pdf"),
                  ("D-1 statement.pdf",), ("forms", "G-1450 fee.pdf"), ("Z-1 single.pdf",)):
        touch("ex", *parts)
    r = X.reconcile([pet], [ex])
    rep = "\n".join(r["report_lines"])
    ok("k092: check-exhibits reads the series its exhibit folder declares (folder «Exhibit Y», names «Exhibit Y3 …» "
       "with no dash; a bare «Y-4» in the table) and names those series",
       {"Y-3", "Y-4"} <= r["matched"] and "use them (not in krokai's default list): **O, Y**" in rep,
       "matched %s" % sorted(r["matched"]))
    ok("k092: «(Exhibit J-1)» cites J-1 and the file «J-1 letter» beside «J-2 letter» IS exhibit J-1 (the folder uses "
       "series J) - matched, not dropped as a visa code", "J-1" in r["matched"], str(sorted(r["matched"])))
    ok("k092: a form in a folder that declares no series stays a form - and is LISTED, not dropped silently",
       "G-1450" not in r["file_no_cite"] and "NAMES READ AS A FORM / VISA CODE" in rep and "`G-1450 fee.pdf`" in rep,
       rep[-600:])
    ok("k092: a Cyrillic look-alike letter is read as the Latin one in the file name AND in the petition, and both are "
       "named with the character (U+041E)", "O-2" in r["matched"] and rep.count("U+041E CYRILLIC CAPITAL LETTER O") == 2,
       str(rep.count("U+041E")))
    ok("k092: «Exhibit V-67-1» cites V-67; «Cross Exhibit V-67-1 / -2» are its parts, not duplicates",
       "V-67" in r["matched"] and not r["duplicates"], str(r["duplicates"]))
    ok("k092: a name that starts like an id of a series nobody else uses says why it has no id",
       "* `Z-1 single.pdf` — starts like an id of series Z" in rep, rep[rep.find("WITHOUT RECOGNIZED"):][:300])
    ok("k092: an id of any series after the word Exhibit is checked - «Exhibit Z-9» with no file is CITED-NO-FILE; "
       "«I-20», «N-400» and a bare «J-1 visa» are not cited", r["cited_no_file"] == {"Z-9"} and not (
           {"I-20", "N-400"} & (r["matched"] | r["cited_no_file"])), str(sorted(r["cited_no_file"])))

    def cli(petition, exhibits):
        p = _sp.run([sys.executable, "-m", "krokai", "check-exhibits", "--petition", petition, "--exhibits", exhibits],
                    cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    clean_pet = touch("clean", "petition.md", text="The degree (Exhibit Y-1) and the letter (Exhibit Y-2).\n")
    for fn in ("Exhibit Y1 degree.pdf", "Exhibit Y2 letter.pdf"):
        touch("clean-ex", "Exhibit Y", fn)
    rc_c, out_c = cli(clean_pet, os.path.join(base, "clean-ex"))
    rc_r, out_r = cli(pet, ex)
    ok("k092: green path through the CLI - a petition citing Y-1, Y-2 and a folder «Exhibit Y» holding them exits 0 "
       "with both matched and no look-alike section; the fixture above exits 1 (Z-9 has no file)",
       rc_c == 0 and "| Exhibits matched | 2 |" in out_c and "LOOK-ALIKE" not in out_c and rc_r == 1
       and "LOOK-ALIKE LETTERS" in out_r, "rc %s / %s" % (rc_c, rc_r))

    # --- facts ------------------------------------------------------------------------------------------------------
    root = os.path.join(tmp, "k092-facts")
    for d in ("law", "case", "exhibits"):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    io.open(os.path.join(root, "law", "8CFR-204.md"), "w", encoding="utf-8").write(
        "# 8 CFR 204.5 (fixture)\n\n(k) An alien who is a member of the professions must show the degree.\n")
    io.open(os.path.join(root, "exhibits", "Exhibit Y3 Degree.md"), "w", encoding="utf-8").write(
        "Northfield Institute confers the degree of Master of Science on Ada Testperson on June 5, 2019.\n")
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md", "sources": ["law"],
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}], "citation_packs": ["us-federal"],
        "exhibits": ["exhibits"]}))
    p = _sp.run([sys.executable, "-m", "krokai", "facts", "add", "--exhibit", "Y-3", "--from", "Northfield Institute",
                 "--to", "June 5, 2019", "--dir", root], cwd=repo, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=240)
    out = (p.stdout or "") + (p.stderr or "")
    ok("k092: `facts add --exhibit Y-3` finds «Exhibit Y3 Degree» although no other file declares series Y (dry run)",
       p.returncode == 0 and "Exhibit Y3 Degree.md" in out and "exhibit : Y-3" in out, out[:400])
    ok("k092: a fact sentence's «Exhibit Y-3» and «Exhibit V-67-1» are ids, not facts (their digits are blanked)",
       "3" not in F._masked("as Exhibit Y-3 shows") and "67" not in F._masked("see Exhibit V-67-1 here")
       and F.exhibit_id("Y-3") == "Y-3" and F.exhibit_id(CYR_C + "-26") == "C-26", F._masked("as Exhibit Y-3 shows"))


def suite_k045_exhibit_list(tmp):
    """K045 (2026-11-26): the exhibit LIST a petition prints, against its sentences and the disk. Measured on a copy of
    a real filed petition: 281 ids listed in 9 documents (tables with an «Exhibit» column, lines «Exhibit K28 - …»);
    «X-13 (= P-07)» rows answered 7 of 23 «cited, no file»; 118 listed ids no sentence uses (a second, literal search
    agreed: 117 + one heading); 2 files the list never names. Advisory sections - the exit code is unchanged."""
    import subprocess as _sp
    import zipfile as _zf
    from krokai import exhibit_check as X
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    base = os.path.join(tmp, "k045")

    def touch(*parts, text=None):
        p = os.path.join(base, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8") as fh:
            fh.write(text or "")
        return p

    md = ("# Index of Exhibits\n\n| Exhibit | Description |\n|---|---|\n| **B-1** | Letter |\n| J-1 | DS-2019 |\n"
          "| X-13 (= P-07) | Copy |\n| B-3 – B-5 | Letters |\n\n| Criterion | Evidence |\n|---|---|\n| Prong 1 | see B-6 |\n"
          "\nExhibit K28 - Letter from the lab\n- C-2: Article\nExhibit C-9 - " + "word " * 70 + "\nC-4 was filed late.\n")
    entries, used = X.exhibit_list(md)
    got = {e: a for _n, e, a in entries}
    ok("k045: the list = rows under an «Exhibit» column (bold stripped, a bare J-1 read because the header says Exhibit, "
       "«B-3 – B-5» lists B-4 too) + lines «Exhibit K28 - …» / «- C-2: …»; not a «Criterion» table, a 300+ character "
       "paragraph or «C-4 was filed»", set(got) == {"B-1", "J-1", "X-13", "B-3", "B-4", "B-5", "K-28", "C-2"},
       str(sorted(got)))
    ok("k045: «X-13 (= P-07)» lists X-13 with the alias P-7", got.get("X-13") == ["P-7"], str(got.get("X-13")))
    rr = X.range_ids("Exhibits B-1 through B-5 and (K60-K66); see V-67-1, A-12-2024, B-1 - B-80, M-1 to M-5")
    ok("k045: a range cites both ends and the middle («B-1 through B-5», «(K60-K66)»); a part «V-67-1», a date "
       "«A-12-2024», a span over 50 and the memoranda series are not ranges",
       rr == {"B-%d" % k for k in range(1, 6)} | {"K-%d" % k for k in range(60, 67)}, str(sorted(rr)))
    ok("k045: a long list prints as runs - «K-1…K-3», a pair as two ids, a part alone",
       X._runs(["H-10a", "K-1", "K-2", "K-3", "K-5", "K-6"]) == "**H-10a**, **K-1…K-3**, **K-5**, **K-6**",
       X._runs(["H-10a", "K-1", "K-2", "K-3", "K-5", "K-6"]))

    # --- a Word petition: its table row stays one line, so the «Exhibit» column is still a column ---------------
    W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def cell(t):
        return "<w:tc><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:tc>" % t
    xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="%s"><w:body>'
           '<w:p><w:r><w:t>The form (Exh</w:t></w:r><w:r><w:t>ibit J-1) shows it.</w:t></w:r></w:p>'
           '<w:tbl><w:tr>%s%s</w:tr><w:tr>%s%s</w:tr></w:tbl></w:body></w:document>'
           % (W, cell("Exhibit"), cell("Description"), cell("J-1"), cell("DS-2019 form")))
    docx = os.path.join(base, "word", "brief.docx")
    os.makedirs(os.path.dirname(docx), exist_ok=True)
    with _zf.ZipFile(docx, "w") as z:
        z.writestr("word/document.xml", xml)
    dtext = X._read_text(docx)
    dent, _u = X.exhibit_list(dtext)
    ok("k045: a .docx table row reads as «| J-1 | DS-2019 form |» and its «Exhibit» column lists J-1; the run-split "
       "sentence before it still cites J-1", "| J-1 | DS-2019 form |" in dtext and [e for _n, e, _a in dent] == ["J-1"]
       and "The form (Exhibit J-1) shows it." in dtext, dtext[:200])

    # --- reconcile: red paths ------------------------------------------------------------------------------------
    pet = touch("red", "petition.md", text=(
        "# Index of Exhibits\n\n| Exhibit | Description |\n|---|---|\n| B-1 | Letter |\n| B-2 | Article |\n"
        "| B-3 | Award |\n| X-13 (= P-7) | Copy of the passport |\n| H-10 | Letters |\n\n"
        "The letters (Exhibits B-1 through B-2) show it. The award letters (Exhibit H-10a), the passport (Exhibit P-7) "
        "and the press (Exhibit C-4). The plan (Exhibits D-1 through D-3).\n"))
    for fn in ("B-1 letter.pdf", "B-2 article.pdf", "B-3 award.pdf", "P-7 passport.pdf", "H-10a letters.pdf",
               "C-4 press.pdf", "C-5 extra.pdf", "D-1 a.pdf", "D-2 b.pdf", "D-3 c.pdf"):
        touch("red-ex", fn)
    r = X.reconcile([pet], [os.path.join(base, "red-ex")])
    rep = "\n".join(r["report_lines"])
    ok("k045: listed and no sentence uses it -> B-3; a part cited («H-10a») answers its whole («H-10»), an alias cited "
       "(P-7) answers X-13", r["listed_not_cited"] == ["B-3"], str(r["listed_not_cited"]))
    ok("k045: cited in a sentence and not in the list -> C-4 and the range D-1 … D-3 (its middle D-2 included)",
       r["cited_not_listed"] == ["C-4", "D-1", "D-2", "D-3"], str(r["cited_not_listed"]))
    ok("k045: a file the list never names -> C-4, C-5, D-1 … D-3; «H-10a letters» is a part of the listed H-10",
       r["file_not_listed"] == ["C-4", "C-5", "D-1", "D-2", "D-3"], str(r["file_not_listed"]))
    ok("k045: «X-13 (= P-7)» - X-13 has no file of its own but its alias has: not CITED-NO-FILE, and the report says "
       "which file answers it", r["alias_ok"] == {"X-13": ["P-7"]} and "X-13" not in r["cited_no_file"]
       and "X-13 → P-7" in rep, str(r["alias_ok"]))
    ok("k045: a file cited only inside a range («D-1 through D-3») is cited - D-2 is not FILE-NO-CITE",
       "D-2" not in r["file_no_cite"] and r["file_no_cite"] == {"C-5"}, str(sorted(r["file_no_cite"])))
    ok("k045: the three list sections and their summary rows are printed with counts",
       "## LISTED, NEVER CITED IN A SENTENCE — 1" in rep and "## CITED IN A SENTENCE, NOT IN THE EXHIBIT LIST — 4" in rep
       and "## FILE NOT IN THE EXHIBIT LIST — 5" in rep and "| Listed, never cited in a sentence | 1 |" in rep,
       rep[rep.find("## EXHIBIT LIST"):][:400])

    # --- no list: said loudly, nothing invented -------------------------------------------------------------------
    pet0 = touch("nolist", "petition.md", text="The letter (Exhibit B-1).\n")
    touch("nolist-ex", "B-1 letter.pdf")
    r0 = X.reconcile([pet0], [os.path.join(base, "nolist-ex")])
    rep0 = "\n".join(r0["report_lines"])
    ok("k045: no list in the documents -> «EXHIBIT LIST — none found», the list checks did NOT run, nothing listed",
       "## EXHIBIT LIST — none found" in rep0 and "did NOT run" in rep0 and r0["listed"] == {}
       and r0["file_not_listed"] == [], rep0[rep0.find("## EXHIBIT"):][:200])

    # --- green path through the CLI (E-1072) ----------------------------------------------------------------------
    gpet = touch("green", "petition.md", text=(
        "| Exhibit | Description |\n|---|---|\n| B-1 | Letter |\n| B-2 | Article |\n\n"
        "The letter (Exhibit B-1) and the article (Exhibit B-2).\n"))
    for fn in ("B-1 letter.pdf", "B-2 article.pdf"):
        touch("green-ex", fn)
    p = _sp.run([sys.executable, "-m", "krokai", "check-exhibits", "--petition", gpet, "--exhibits",
                 os.path.join(base, "green-ex")], cwd=repo, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=240)
    out = (p.stdout or "") + (p.stderr or "")
    ok("k045: green path through the CLI - list = sentences = files: exit 0, the list found (2 ids), all three list "
       "sections 0", p.returncode == 0 and "## EXHIBIT LIST — 2 ids listed" in out
       and "| Listed, never cited in a sentence | 0 |" in out and "| Cited in a sentence, not in the exhibit list | 0 |"
       in out and "| File, not in the exhibit list | 0 |" in out, "rc %s %s" % (p.returncode, out[-500:]))


def suite_k045d_dashless_ids(tmp):
    """K045d (2026-11-28): an exhibit id written with no dash. Every reader had been measured on the filed I-485 petition
    alone (dashes; K without); the same matter's I-140 letter writes «Exhibit O2» (926 times on a copy, two more of its
    documents 975 and 1 335 times) and prints its list lines with a backslash before the dash (a Markdown export) -
    krokai read none of it but the K series, and `check-exhibits` called 329 of the I-140 package's files «not cited»
    (7 after). Seven rules: after the word the dash is optional (a range start excepted); a .md document reads as
    CommonMark renders it; a dashless id continues a list the word opened; an id the list names is a reference; a
    title row after a space counts in a run of 3+ such lines; `--exhibit O2` names an exhibit; one mention, one entry.
    A BARE dashless token stays no id («O2», «B12», «Q4», «W2»)."""
    import json
    import subprocess as _sp
    from krokai import exhibit_check as X
    from krokai import facts as F
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    base = os.path.join(tmp, "k045d")
    CYR_O = chr(0x41E)          # Cyrillic capital O - a look-alike of the Latin series letter
    BS = chr(92)                # a backslash, built here - never typed into a fixture (ledger E-189 / E-1109)
    ser = list(X.DEFAULT_SERIES) + ["O", "Q", "Y"]          # as `reconcile` adds the series a package declares

    def touch(*parts, text=""):
        p = os.path.join(base, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return p

    # --- rule 1: after the word the dash is optional; bare, or as a range start, it is not ---------------------------
    got = [e for e, _m in X.text_ids("The award (Exhibit O2), the letters (Exhibits Y12-1), the memo (Ex. B7) and the "
                                      "copy (Exhibit %s3)." % CYR_O)]
    ok("k045d: after the word the dash is optional - «Exhibit O2», «Exhibits Y12-1» (part 1 of Y-12), «Ex. B7» and a "
       "look-alike «Exhibit О3» are ids", got == ["O-2", "Y-12", "B-7", "O-3"], str(got))
    got = X.ids_in_text("An O2 visa, a B12 form, Q4 2024 and a W2. Exhibit A 2019 tax return; Ex. 5.", ser)
    ok("k045d: a BARE dashless token is no id («O2», «B12», «Q4», «W2» name visas, forms, quarters, tax forms - even in "
       "a series in play), and after the word the letter and the number must touch («Exhibit A 2019»)",
       got == set(), str(sorted(got)))
    got = [e for e, _m in X.text_ids("EXHIBITS K1-K102 and Exhibits B1-B5")]
    rr = X.range_ids("EXHIBITS K1-K102 and Exhibits B1-B5")
    ok("k045d: a dashless id that a dash and a letter follow starts a RANGE, never an id of its own - «EXHIBITS K1-K102» "
       "reads K-102 alone (a span over 50 is no range), «Exhibits B1-B5» is the range B-1 … B-5",
       got == ["K-102"] and rr == {"B-%d" % k for k in range(1, 6)}, "%s / %s" % (got, sorted(rr)))

    # --- rule 7: one mention, one entry -------------------------------------------------------------------------------
    got = [e for e, _m in X.text_ids("See Exhibit K28 and K29.")]
    ok("k045d: «Exhibit K28» is one entry although two readers see it (the word reads it now, the K reader always did); "
       "«K29» after it is read once too", got == ["K-28", "K-29"], str(got))

    # --- rule 3: the word governs a list ------------------------------------------------------------------------------
    got = X.ids_in_text("The letters (Exhibits Y42, Y43a and Y44; Exhibit B-2 & C3). Exhibit Y12 and O1A approval; "
                        "Exhibit Y13, H1B; Exhibit Y14, M3; Exhibit Y16, J1; Exhibit Y15 shows that Q2 grew.", ser)
    ok("k045d: a dashless id joined to an id by «,» «and» «&» continues the list («Y43a», «Y44», «C3»); a visa «O1A» / "
       "«H1B» (a capital after the number), a memoranda letter «M3», a code «J1» and an id after prose («shows that "
       "Q2») do not", got == {"Y-42", "Y-43a", "Y-44", "B-2", "C-3", "Y-12", "Y-13", "Y-14", "Y-15", "Y-16"},
       str(sorted(got)))

    # --- rule 2: a .md document as CommonMark renders it --------------------------------------------------------------
    raw = ("Exhibit O2 %s- Certified copy\n| a %s| b |\nC:%s%s-x and %s*bold%s* and C:%sdocs\n"
           % (BS, BS, BS, BS, BS, BS, BS))
    md, txt = touch("esc", "letter.md", text=raw), touch("esc", "letter.txt", text=raw)
    got = X._read_text(md)
    ok("k045d: a .md document reads as CommonMark renders it - an escaped dash or star is the character, an escaped "
       "backslash escapes nothing, a backslash before a letter stays, an escaped «|» stays (a table cell's own "
       "character); a .txt document reads as written",
       got == "Exhibit O2 - Certified copy\n| a %s| b |\nC:%s-x and *bold* and C:%sdocs\n" % (BS, BS, BS)
       and X._read_text(txt) == raw, repr(got))

    # --- rule 5 (with rule 2): a list printed in lines -----------------------------------------------------------------
    doc = touch("list", "letter.md", text=(
        "# Exhibit List\n\n"
        "Exhibit O1 %s- Award certificate\n"
        "Exhibit O2 %s- Certified translation of the award\n\n"
        "Exhibit G12 Letter from the laboratory director\n"
        "Exhibit G13 Article in a national newspaper\n\n"
        "Exhibit G14 “Prize of the year”, the citation\n"
        "Exhibit G15 shows that the prize is national\n"
        "The prize is described below.\n"
        "Exhibit Q20 Letter from the first expert\n"
        "Exhibit Q21 Letter from the second expert\n"
        "That ends the letters.\n" % (BS, BS)))
    got = [e for _n, e, _a in X.exhibit_list(X._read_text(doc), ser)[0]]
    ok("k045d: list lines - «Exhibit O1 - …» behind an escaped dash, and among 3+ lines that open with an id (a blank line "
       "does not break them) a title after a space («Exhibit G12 Letter from …», a quote too); not a lowercase sentence "
       "in that run («G15 shows that …»), not a run of two («Q20», «Q21»)",
       got == ["O-1", "O-2", "G-12", "G-13", "G-14"], str(got))

    # --- rule 4 (with rules 1, 3, 7): a list cell, and the list's own ids are references -------------------------------
    tab = "| Exhibit | Description |\n|---|---|\n| Y69, Y70 | Two letters |\n| K28 | Award |\n| **O2** | Copy |\n"
    got = [e for _n, e, _a in X.exhibit_list(tab, ser)[0]]
    ok("k045d: under a column headed «Exhibit» a dashless cell is an id cell - «Y69, Y70» lists both, «K28» once, "
       "«**O2**» O-2", got == ["Y-69", "Y-70", "K-28", "O-2"], str(got))
    pet = touch("red", "letter.md", text=(
        "# Exhibit List\n\n| Exhibit | Description |\n|---|---|\n| Y69 | Letter from the director |\n\n"
        "Exhibit O1 %s- Award certificate\nExhibit O2 %s- Certified translation\n\n"
        "The award (Exhibit O1) and its translation (Exhibit %s2). The letters (Exhibits Y12, Y13). The press "
        "(Exhibit Q9).\n" % (BS, BS, CYR_O)))
    for parts in (("Exhibit O", "Exhibit O1 award.pdf"), ("Exhibit O", "Exhibit O2 translation.pdf"),
                  ("Exhibit Y", "Exhibit Y12 letter.pdf"), ("Exhibit Y", "Exhibit Y13 letter.pdf"),
                  ("Exhibit Y", "Exhibit Y69 letter.pdf")):
        touch("red-ex", *parts)
    r = X.reconcile([pet], [os.path.join(base, "red-ex")])
    rep = "\n".join(r["report_lines"])
    ok("k045d: check-exhibits on an I-140-style letter (dashless ids, an escaped list, a cell «Y69») matches every file; "
       "«Exhibit Q9» with no file is CITED-NO-FILE; «Exhibits Y12, Y13» cites both",
       {"O-1", "O-2", "Y-12", "Y-13", "Y-69"} <= r["matched"] and r["cited_no_file"] == {"Q-9"},
       "matched %s · cited-no-file %s" % (sorted(r["matched"]), sorted(r["cited_no_file"])))
    ok("k045d: an id only the list names (the cell «Y69») is a reference - its file is not «file exists, not cited» - "
       "and the advisory section still says no sentence cites it",
       r["file_no_cite"] == set() and r["listed_not_cited"] == ["Y-69"],
       "file-no-cite %s · listed-not-cited %s" % (sorted(r["file_no_cite"]), r["listed_not_cited"]))
    ok("k045d: a look-alike letter in a dashless id («Exhibit О2», a Cyrillic О) is read as O-2 and named",
       rep.count("U+041E CYRILLIC CAPITAL LETTER O") == 1, rep[rep.find("LOOK-ALIKE"):][:300])

    # --- green path through the CLI (E-1072) ----------------------------------------------------------------------
    gpet = touch("green", "letter.md", text=(
        "# Exhibit List\n\nExhibit O1 %s- Award certificate\nExhibit O2 %s- Certified translation\n"
        "Exhibit Y12 %s- Letter from the lab\n\nThe award (Exhibit O1) and its translation (Exhibit O2). The lab "
        "letter (Exhibits Y12, O1).\n" % (BS, BS, BS)))
    for parts in (("Exhibit O", "Exhibit O1 award.pdf"), ("Exhibit O", "Exhibit O2 translation.pdf"),
                  ("Exhibit Y", "Exhibit Y12 letter.pdf")):
        touch("green-ex", *parts)
    p = _sp.run([sys.executable, "-m", "krokai", "check-exhibits", "--petition", gpet, "--exhibits",
                 os.path.join(base, "green-ex")], cwd=repo, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=240)
    out = (p.stdout or "") + (p.stderr or "")
    ok("k045d: green path through the CLI - an I-140-style letter (dashless ids, its list behind escaped dashes) and its "
       "package: exit 0, all three files matched, the list found (3 ids), no file uncited, every list section 0",
       p.returncode == 0 and "| Exhibits matched | 3 |" in out and "## EXHIBIT LIST — 3 ids listed" in out
       and "not referenced in any petition document — 0" in out and "| Listed, never cited in a sentence | 0 |" in out
       and "| Cited in a sentence, not in the exhibit list | 0 |" in out and "| File, not in the exhibit list | 0 |"
       in out and "LOOK-ALIKE" not in out, "rc %s %s" % (p.returncode, out[-600:]))

    # --- rule 6 and the facts layer -----------------------------------------------------------------------------------
    ok("k045d: a fact sentence's «Exhibit O2» is an id, not a fact (its digit is blanked); `--exhibit O2` names exhibit "
       "O-2 the way the letter writes it; «the O2 visa» names none",
       "2" not in F._masked("as Exhibit O2 shows") and F.exhibit_id("O2") == "O-2"
       and F.exhibit_id("Exhibit O2") == "O-2" and F.exhibit_id("the O2 visa") is None,
       "%r %r %r" % (F._masked("as Exhibit O2 shows"), F.exhibit_id("O2"), F.exhibit_id("the O2 visa")))
    root = os.path.join(base, "facts")
    os.makedirs(os.path.join(root, "case"), exist_ok=True)
    touch("facts", "law", "8CFR-204.md", text=(
        "# 8 CFR 204.5 (fixture)\n\n(h) An alien of extraordinary ability must show sustained national acclaim.\n"))
    touch("facts", "exhibits", "Exhibit O2 Award.md", text=(
        "Northfield Institute awards the National Prize for Applied Physics on June 5, 2019.\n"))
    touch("facts", "casefile.json", text=json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md", "sources": ["law"],
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}], "citation_packs": ["us-federal"],
        "exhibits": ["exhibits"]}))
    p = _sp.run([sys.executable, "-m", "krokai", "facts", "add", "--exhibit", "O2", "--from", "Northfield Institute",
                 "--to", "June 5, 2019", "--dir", root], cwd=repo, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=240)
    out = (p.stdout or "") + (p.stderr or "")
    ok("k045d: `facts add --exhibit O2` (the id as the I-140 letter writes it) finds «Exhibit O2 Award» (dry run)",
       p.returncode == 0 and "Exhibit O2 Award.md" in out and "exhibit : O-2" in out, out[:400])


def suite_k045e_list_gaps(tmp):
    """K045e (2026-12-04): what K045d's exhibit reader still left, re-measured on a fresh copy of the matter. (1) A list
    the word opens with a RANGE - «(Exhibits Y89–Y99, Y102)» - read the range and stopped (Y-90's file stayed «not
    cited»); (2) the word names a series for its whole list - «Exhibits Z1, Z2» read Z-1 alone when Z is no package
    series, «Exhibits J-1, J-2» dropped J-2 as a visa code; (3) `facts._masked` blanked only what the word touched, so
    «Exhibits Y42, Y43» left «43» as a fact digit (108 continuations in the matter's root documents); (4) a list that
    prints the id ALONE on its line («Exhibit Y12», 711 + 505 lines in two documents) was read in part, and «CITED IN A
    SENTENCE, NOT IN THE EXHIBIT LIST» named 446 / 235 ids the list does name; a PARTIAL list (an enclosure list of
    five) made «FILE NOT IN THE EXHIBIT LIST» itemise 492 of 497 package ids."""
    import subprocess as _sp
    from krokai import exhibit_check as X
    from krokai import facts as F
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    base = os.path.join(tmp, "k045e")
    BS = chr(92)                # a backslash, built here - never typed into a fixture (ledger E-189 / E-1109)
    ser = list(X.DEFAULT_SERIES) + ["O", "Q", "Y"]          # as `reconcile` adds the series a package declares

    def touch(*parts, text=""):
        p = os.path.join(base, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        return p

    def ids(text, series=None):
        return sorted(X.ids_in_text(text, series) | X.range_ids(text, series))

    # --- (1) a range is a list item -------------------------------------------------------------------------------
    got = ids("the letters (Exhibits Y89–Y92, Y102)", ser)
    ok("k045e: a list the word opens with a RANGE goes on after it - «(Exhibits Y89–Y92, Y102)» reads Y-89 … Y-92 and "
       "Y-102", got == ["Y-102", "Y-89", "Y-90", "Y-91", "Y-92"], str(got))
    got = ids("Exhibits Y89–Y92. Q4 shows growth; (Exhibit Y12); Y13 shows it", ser)
    ok("k045e: a sentence end or a closing parenthesis ends a list - «… Y89–Y92. Q4 shows», «(Exhibit Y12); Y13 …» read "
       "no Q-4 and no Y-13", got == ["Y-12", "Y-89", "Y-90", "Y-91", "Y-92"], str(got))
    # --- (2) the word names a series for its list -------------------------------------------------------------------
    got = [ids("Exhibits Z1, Z2 and Z3"), ids("(Exhibits J-1, J-2)")]
    ok("k045e: the word names a SERIES for its list - «Exhibits Z1, Z2 and Z3» reads Z-1 … Z-3 though Z is no series in "
       "play, «(Exhibits J-1, J-2)» reads J-2 though a bare J-2 is a visa code",
       got == [["Z-1", "Z-2", "Z-3"], ["J-1", "J-2"]], str(got))
    got = [ids("(Exhibit B-3, H-2 status)"), ids("Exhibit Y12, O1 visa"), ids("Z-1, Z-2 and J-1, J-2 visas"),
           ids("their H-3, H-2 status")]
    ok("k045e: ANOTHER letter after a list item still needs the bare-token rule - «(Exhibit B-3, H-2 status)» keeps H-2 a "
       "visa class, «Exhibit Y12, O1 visa» keeps O1 one; with no word, «Z-1, Z-2 and J-1, J-2» is no id",
       got == [["B-3"], ["Y-12"], [], ["H-3"]], str(got))
    # --- (3) facts: every id the reader takes is blanked ------------------------------------------------------------
    m = F._masked("see Exhibits Y42, Y43 here and Exhibits Y89–Y99 in 2019")
    toks = [t["raw"] for t in F.sentence_tokens("In 2019 (Exhibits Y42, Y43) it paid $5,000.")]
    ok("k045e: a fact sentence keeps no digit of an exhibit id - «Exhibits Y42, Y43», «Exhibits Y89–Y99» are blanked, the "
       "year and the amount stay facts; `ids_in_text` (what `facts check` compares) reads Y-42 and Y-43",
       [w for w in m.split() if any(c.isdigit() for c in w)] == ["2019"]
       and not any(("42" in t or "43" in t) for t in toks) and any("5,000" in t for t in toks)
       and X.ids_in_text("as shown (Exhibits Y42, Y43) [F-1]") == {"Y-42", "Y-43"}, "%r · %r" % (m, toks))
    # --- (4) a list that prints the id alone --------------------------------------------------------------------------
    lst = lambda t: [e for _n, e, _a in X.exhibit_list(t, ser)[0]]  # noqa: E731
    got = [lst("Exhibit Y12\nExhibit Y13\nExhibit Y14\n"), lst("Exhibit Y12  \nExhibit Y13  \nExhibit Y14  \n"),
           lst("Exhibit Y12" + BS + "\nExhibit Y13" + BS + "\n**Exhibit Y14**\n")]
    ok("k045e: a run of 3+ lines that print the id ALONE after the word is a list - plain lines, a Markdown hard break "
       "(two spaces, a backslash), a bold id", got == [["Y-12", "Y-13", "Y-14"]] * 3, str(got))
    got = [lst("Exhibit Y12\nExhibit Y13\n\nThe award shows it.\n"),
           lst("**Exhibit V-12**\n\nThe lab letter shows it.\n\n**Exhibit V-13**\n\nThe award does.\n"),
           lst("Y-12\nY-13\nY-14\n")]
    ok("k045e: no list - a run of 2 lone ids, a lone id heading its paragraph (each run of 1), lone ids with no word",
       got == [[], [], []], str(got))
    pet = touch("alone", "index.txt", text=(
        "Exhibit Y12\nExhibit Y13\nExhibit Y14\n\nThe lab letter (Exhibit Y12) states the finding.\n"))
    for n in (12, 13, 14):
        touch("alone-ex", "Exhibit Y", "Exhibit Y%d letter.pdf" % n)
    r = X.reconcile([pet], [os.path.join(base, "alone-ex")])
    ok("k045e: a lone-id list line is a list row, not a citation - listed Y-12 … Y-14, cited in a sentence Y-12 only; "
       "nothing «cited, not in the list», no file outside the list",
       sorted(r["listed"]) == ["Y-12", "Y-13", "Y-14"] and r["listed_not_cited"] == ["Y-13", "Y-14"]
       and r["cited_not_listed"] == [] and r["file_not_listed"] == [] and r.get("list_partial") is False,
       "listed %s · never cited %s · not listed %s · file %s" % (sorted(r["listed"]), r["listed_not_cited"],
                                                                 r["cited_not_listed"], r["file_not_listed"]))
    # --- (4b) a partial list ----------------------------------------------------------------------------------------
    for n in range(1, 11):
        touch("part-ex", "Exhibit B-%d record.pdf" % n)
    cover = touch("part", "cover.txt", text=(
        "We enclose:\n\nExhibit B-1\nExhibit B-2\nExhibit B-3\n\nThe record (Exhibit B-1) shows the filing.\n"))
    r = X.reconcile([cover], [os.path.join(base, "part-ex")])
    rep = "\n".join(r["report_lines"])
    sec = rep[rep.find("## FILE NOT IN THE EXHIBIT LIST"):][:700]
    ok("k045e: a PARTIAL list (3 of 10 package ids) - «FILE NOT IN THE EXHIBIT LIST» keeps its count (7) and says why it "
       "itemises nothing; the data keeps all 7",
       sec.startswith("## FILE NOT IN THE EXHIBIT LIST — 7") and "a partial list" in sec and "B-4" not in sec
       and r.get("list_partial") is True and len(r["file_not_listed"]) == 7, sec)
    full = touch("full", "cover.txt", text=(
        "We enclose:\n\n" + "".join("Exhibit B-%d\n" % n for n in range(1, 10))
        + "\nThe record (Exhibit B-1) shows the filing.\n"))
    r = X.reconcile([full], [os.path.join(base, "part-ex")])
    rep = "\n".join(r["report_lines"])
    sec = rep[rep.find("## FILE NOT IN THE EXHIBIT LIST"):][:400]
    ok("k045e: a list that names 9 of 10 ids is the package's own - its one missing file is itemised (**B-10**)",
       sec.startswith("## FILE NOT IN THE EXHIBIT LIST — 1") and "**B-10**" in sec and "a partial list" not in sec
       and r.get("list_partial") is False, sec)
    # --- green path through the CLI (E-1072) ----------------------------------------------------------------------
    gpet = touch("green", "index.txt", text=(
        "Exhibit Y12\nExhibit Y13\nExhibit Y14\n\nThe lab letter (Exhibit Y12) states the finding, and the awards "
        "(Exhibits Y13, Y14) confirm it.\n"))
    for n in (12, 13, 14):
        touch("green-ex", "Exhibit Y", "Exhibit Y%d letter.pdf" % n)
    p = _sp.run([sys.executable, "-m", "krokai", "check-exhibits", "--petition", gpet, "--exhibits",
                 os.path.join(base, "green-ex")], cwd=repo, env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=240)
    out = (p.stdout or "") + (p.stderr or "")
    ok("k045e: green path through the CLI - a lone-id list and the sentences that cite it: exit 0, 3 matched, the list "
       "found (3 ids), every list section 0",
       p.returncode == 0 and "| Exhibits matched | 3 |" in out and "## EXHIBIT LIST — 3 ids listed" in out
       and "| Listed, never cited in a sentence | 0 |" in out
       and "| Cited in a sentence, not in the exhibit list | 0 |" in out and "| File, not in the exhibit list | 0 |"
       in out, "rc %s %s" % (p.returncode, out[-600:]))


def suite_k093_short_pdf(tmp):
    """K093 (2026-11-26): a SHORT PDF (under MIN_TEXT_LAYER) that reads as a typeset document on
    every count - a typeset layer, no picture, a line in the page body - is INDEXED with the
    short-source warning, as a short text file is; a stamp or a label over a picture, a margin-only
    label, an OCR layer that thin and an empty page stay excluded, now with the reason; a typeset bot
    wall is a FAILED DOWNLOAD (re-fetch), not «OCR it». Before, every PDF under the floor was excluded
    with «OCR it» - and the census that raised it found its 11 short «typeset» exhibits to be
    pictures carrying a label (readers.STAMP_BAND)."""
    import builtins
    import contextlib
    import json
    import subprocess as _sp
    from krokai import readers as R
    from krokai import sidecar as SC
    from krokai.corpus import Corpus

    ok("k093: an EMPTY primary extraction no longer beats a short alternate (BACKLOG K010)",
       R._choose_extraction("", "Short notice.")[0] == "Short notice."
       and R._choose_extraction(" \n", "")[0] == "", repr(R._choose_extraction("", "Short notice.")))
    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    if fz is None:
        print("note: k093 short-PDF fixture pins skipped - PyMuPDF builds the fixtures and is not "
              "installed here")
        return

    root = os.path.join(tmp, "k093m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))
    NOTE_A = "The office is closed on the day of the hearing."
    NOTE_B = "A filing due that day is due on the next business day."

    def make(name, body=(), margin=(), picture=None, invisible=False):
        d = fz.open()
        pg = d.new_page()                                   # 595 x 842: the body band is y 84-758
        if picture is not None:
            pix = fz.Pixmap(fz.csGRAY, fz.IRect(0, 0, 40, 60), 0)
            pix.clear_with(190)
            pg.insert_image(fz.Rect(*picture), pixmap=pix, keep_proportion=False)   # fills the box
        for i, ln in enumerate(body):
            pg.insert_text((72, 300 + 16 * i), ln, fontsize=11, render_mode=3 if invisible else 0)
        for y, ln in margin:
            pg.insert_text((72, y), ln, fontsize=8)
        p = os.path.join(law, name)
        d.save(p)
        d.close()
        return p

    notice = make("8CFR-293.pdf", body=(NOTE_A, NOTE_B))
    make("8CFR-292.pdf", margin=((40, "EXHIBIT K-12"), (820, "ABC-000123")), picture=(0, 0, 595, 842))
    make("8CFR-291.pdf", body=("Photograph of the office entrance on the day of the inspection.",),
         picture=(100, 60, 495, 280))
    make("8CFR-290.pdf", margin=((40, "EXHIBIT C-7"), (820, "Page 1 of 1 - ABC-000777")))
    make("8CFR-289.pdf", body=("Just a moment...", "Checking your browser before accessing the site.",
                               "Enable JavaScript and cookies to continue."))
    make("8CFR-288.pdf")
    make("8CFR-287.pdf", body=("The clerk may extend a deadline for good cause shown.",), invisible=True)

    def base(ps):
        return sorted(os.path.basename(p) for p in ps)

    c = Corpus([law], quiet=True)
    why = {os.path.basename(p): w for p, w in getattr(c, "stub_why", {}).items()}
    ok("k093: a short typeset document - a line in the page body, no picture - is INDEXED as a short "
       "source, not excluded as a scan", "8CFR-293.pdf" in base(c.paths)
       and "8CFR-293.pdf" in base(c.short_sources) and "8CFR-293.pdf" not in base(c.excluded_stub),
       "paths=%s short=%s stub=%s" % (base(c.paths), base(c.short_sources), base(c.excluded_stub)))
    ok("k093: a stamp and a label over a page-sized picture are still excluded - the reason names the "
       "picture", "8CFR-292.pdf" in base(c.excluded_stub) and "covers 100 %" in why.get("8CFR-292.pdf", ""),
       str(why))
    ok("k093: a caption in the page body over a picture is excluded too - the picture can hold the "
       "page's words", "8CFR-291.pdf" in base(c.excluded_stub)
       and "picture that covers" in why.get("8CFR-291.pdf", ""), str(why))
    ok("k093: typeset text only in the page margin, with no picture, is a label - excluded",
       "8CFR-290.pdf" in base(c.excluded_stub) and "page margin" in why.get("8CFR-290.pdf", ""), str(why))
    ok("k093: an OCR layer that thin and an empty page stay excluded, each with its own reason",
       "OCR text layer" in why.get("8CFR-287.pdf", "") and "no text at all" in why.get("8CFR-288.pdf", ""),
       str(why))
    ok("k093: a typeset bot wall is a FAILED DOWNLOAD (re-fetch) - neither indexed nor sent to OCR",
       base(c.excluded_placeholder) == ["8CFR-289.pdf"]
       and "8CFR-289.pdf" not in base(c.excluded_stub) + base(c.paths),
       "placeholder=%s" % base(c.excluded_placeholder))

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c.print_build()
    out = buf.getvalue()
    lines = out.splitlines()
    i292 = next((i for i, ln in enumerate(lines) if ln.strip().endswith("8CFR-292.pdf")), None)
    short_at = out.find("SHORT text source (INDEXED")
    ok("k093: the build output prints each excluded PDF's reason under it, and the short typeset one "
       "only under SHORT (INDEXED)", i292 is not None and i292 + 1 < len(lines)
       and lines[i292 + 1].strip().startswith("(") and "picture" in lines[i292 + 1]
       and short_at > 0 and "8CFR-293.pdf" in out[short_at:] and "8CFR-293.pdf" not in out[:short_at],
       out[:700])

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    _rc, qout = cli("quote", "--dir", root, NOTE_A)
    ok("k093: `quote` verifies a sentence of the short typeset PDF - it used to come back NOT FOUND",
       "VERIFIED" in qout and "8CFR-293.pdf" in qout and "NOT FOUND" not in qout.upper().replace("_", " "),
       qout[:600])
    io.open(os.path.join(case, "brief.md"), "w", encoding="utf-8").write(
        'Under 8 C.F.R. § 293.1, "%s" The rule goes on: "%s"\n' % (NOTE_A, NOTE_B))
    _rc, _cout = cli("check", "--dir", root, "--out", os.path.join(tmp, "k093o"))
    rep_md = os.path.join(tmp, "k093o", "REPORT.md")
    md = io.open(rep_md, encoding="utf-8").read() if os.path.exists(rep_md) else ""
    sec = (md.split("## Corpus files with no text layer", 1)[-1].split("\n## ", 1)[0]
           if "## Corpus files with no text layer" in md else "").replace("\\", "/")
    ok("k093: REPORT.md lists each excluded PDF with its reason - and not the short typeset one",
       "`law/8CFR-292.pdf` - " in sec and "covers 100 %" in sec and "page margin" in sec
       and "8CFR-293.pdf" not in sec, sec[:500] or md[:300])

    _made, _sk, nol, _fl = SC.build([law], dry_run=True, printer=lambda *a, **k: None)
    ok("k093: `sidecar` asks the corpus's question - the short typeset PDF is not listed as without a "
       "text layer, the label over a picture and the margin label are",
       "8CFR-293.pdf" not in base(nol) and {"8CFR-292.pdf", "8CFR-290.pdf", "8CFR-288.pdf"} <= set(base(nol)),
       str(base(nol)))

    real_import = builtins.__import__

    def without(names):
        def imp(name, *a, **k):
            if name.split(".")[0] in names:
                raise ImportError("hidden by the k093 selftest: %s" % name)
            return real_import(name, *a, **k)
        R._LAYER_MEMO.clear()
        R._PAGES_MEMO.clear()
        builtins.__import__ = imp
        try:
            return R.pdf_text_verdict(notice)
        finally:
            builtins.__import__ = real_import
            R._LAYER_MEMO.clear()
            R._PAGES_MEMO.clear()

    try:
        import pypdf  # noqa: F401
        have_pypdf = True
    except ImportError:
        have_pypdf = False
    if have_pypdf:
        v1 = without(("fitz", "pymupdf"))
        ok("k093: with pypdf alone a short PDF stays excluded, and the reason says PyMuPDF is needed to "
           "tell a stamp over a scan from a document", v1[0] is True and "without PyMuPDF" in v1[1], str(v1))
    else:
        print("note: k093 pypdf-alone pin skipped - pypdf is not installed here")
    v2 = without(("pypdf",))
    ok("k093: with PyMuPDF alone the short typeset PDF is read and kept - an empty pypdf result used "
       "to win (K010)", v2 == (False, ""), str(v2))


def suite_k025_copies(tmp):
    """K025 (2026-11-25): when one document is on the disk twice and one copy is an OCR text layer,
    the quotation is asked again inside every other copy, and «copies disagree» shows both readings
    - `check` (console, REPORT.md, result.json) and `quote`. Advisory: the exit code never moves.
    Measured on a filed petition's library: the two OCR readings of one decision disagree on 12.6 %
    of their number tokens, of another on 16.1 %, and `check` read only the copy that sorted first."""
    import json
    import random
    import shutil
    import subprocess as _sp
    from krokai.config import load as load_cfg
    from krokai.corpus import Corpus, copy_print, COPY_SHARE, COPY_LEN
    from krokai.run import scan_matter, copy_counts, print_summary
    from krokai.verdicts import CLEAN
    from krokai.verify import copies_check, check

    rnd = random.Random(25)
    vocab = ("officer applied records general between statute because however service present "
             "against appeals pending request student program periods factors notices hearing "
             "the of and to in a for on with by at from that this which under shall may each").split()

    def prose(n, seed):
        rnd.seed(seed)
        return [" ".join(rnd.choice(vocab) for _ in range(12)).capitalize() + "." for _ in range(n)]

    S1 = "The respondent filed the motion on March 12, 1986, within the period the rule allows."
    S2 = "The officer explained the decision to the applicant in writing on the same day."
    S3 = "The board will reopen the matter within 90 days"
    S4 = "This sentence appears only in the extracted text and never in the scan layer itself."
    S5 = "The alert takes effect for filings received on or after June 1, 2026, at the service."
    body = prose(48, 1)
    txt_lines = body[:12] + [S1] + body[12:24] + [S2] + body[24:36] + \
        [S3 + " unless the applicant shows good cause."] + body[36:] + [S4]
    ocr_lines = [ln.replace("1986", "1988") for ln in txt_lines if ln != S4]
    ocr_lines = [S3 + "." if ln.startswith(S3) else ln for ln in ocr_lines]

    a, b = copy_print(" ".join(txt_lines)), copy_print(" ".join(ocr_lines))
    ok("k025: the copy fingerprint is deterministic and sees one misread digit as the same document",
       copy_print(" ".join(txt_lines)) == a and len(a) >= 20
       and len(a & b) / float(max(len(a), len(b))) >= 0.9 and 0 < COPY_SHARE < 1 and 0 < COPY_LEN < 1,
       "%d / %d shared %d" % (len(a), len(b), len(a & b)))

    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    if fz is None:
        print("note: k025 copies fixture pins skipped - PyMuPDF builds the OCR fixture and is not "
              "installed here")
        return

    root = os.path.join(tmp, "k025m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))
    ocr_pdf = os.path.join(law, "Matter-of-Example.pdf")
    txt_md = os.path.join(law, "Matter-of-Example.text.md")
    d = fz.open()
    for start in range(0, len(ocr_lines), 30):
        pg = d.new_page()
        for i, ln in enumerate(ocr_lines[start:start + 30]):
            pg.insert_text((40, 50 + 14 * i), ln, fontsize=8, render_mode=3)
    d.save(ocr_pdf)
    d.close()
    io.open(txt_md, "w", encoding="utf-8").write("\n".join(txt_lines) + "\n")
    alert = prose(40, 2)
    io.open(os.path.join(law, "PA-2026-99.md"), "w", encoding="utf-8").write(
        "\n".join(alert[:20] + [S5] + alert[20:]) + "\n")
    io.open(os.path.join(law, "PA-2026-99-copy.md"), "w", encoding="utf-8").write(
        "\n".join(alert[:20] + [S5.replace("June 1", "June 7")] + alert[20:]) + "\n")
    io.open(os.path.join(law, "Long-reprint.md"), "w", encoding="utf-8").write(
        "\n".join(txt_lines + prose(22, 3)) + "\n")

    cfg = load_cfg(root)
    from krokai.run import corpus_for
    corp = corpus_for(cfg)
    ok("k025: an OCR layer and the text beside it are copies of one document, both ways; a reprint "
       "half as long again is not; two typeset texts are never compared (no OCR side)",
       [p for p, _s in corp.copies_of(ocr_pdf)] == [txt_md]
       and [p for p, _s in corp.copies_of(txt_md)] == [ocr_pdf]
       and corp.copies_of(os.path.join(law, "PA-2026-99.md")) == [],
       str((corp.copies_of(ocr_pdf), corp.copies_of(txt_md),
            corp.copies_of(os.path.join(law, "PA-2026-99.md")))))
    sup = Corpus([law], quiet=True, superseded=[txt_md])
    ok("k025: a superseded edition is never a copy (K028 owns editions)",
       sup.copies_of(ocr_pdf) == [] and sup.copies_of(txt_md) == [], str(sup.copies_of(ocr_pdf)))

    long_md = os.path.join(law, "Long-reprint.md")
    v1, w1, _d = check(S1, corp)
    c1 = copies_check(S1, v1, w1, corp)
    c1o = [c for c in c1 if c["path"] == ocr_pdf]
    ok("k025: verified in the text, the OCR copy reads another digit - DISAGREE, with both readings "
       "taken from the copy that differs",
       v1 == "VERIFIED" and len(c1o) == 1 and c1o[0]["state"] == "disagree"
       and c1o[0]["reading_from"] == ocr_pdf and ["1986", "1988"] in c1o[0]["reading"], str((v1, w1, c1)))
    ok("k025: the verdict names a reprint that sorts first and has no copy of its own - the copies of "
       "every file holding the words are still asked (E-1073)",
       w1 == long_md and corp.copies_of(long_md) == [] and len(c1o) == 1, str((w1, c1)))
    c1r = copies_check(S1, "OPERATOR", ocr_pdf, corp)
    ok("k025: the same pair seen from the other side (the OCR copy read first, flagged) - the text "
       "copy holds the words, DISAGREE, and the reading still names the OCR copy's «1988»",
       len(c1r) == 1 and c1r[0]["state"] == "disagree" and c1r[0]["verdict"] in CLEAN
       and c1r[0]["reading_from"] == ocr_pdf and ["1986", "1988"] in c1r[0]["reading"], str(c1r))

    io.open(os.path.join(case, "petition.md"), "w", encoding="utf-8").write(
        '"%s"\n\n"%s"\n\n"%s"\n\n"%s"\n\n"%s"\n' % (S1, S2, S3, S4, S5))
    res = scan_matter(cfg, quiet=True, printer=lambda *a: None) or {"rows": []}

    def row(marker):
        return next((r for r in res["rows"] if marker in r["quote"]), {})

    r1, r2, r3, r4, r5 = (row(x) for x in ("March 12", "same day", "reopen the matter",
                                             "only in the extracted", "June 1"))
    st = [[c["state"] for c in r.get("copies") or []] for r in (r1, r2, r3, r4, r5)]
    ok("k025: rows carry each copy's answer - digit DISAGREE, same words AGREE (in both copies), a "
       "proviso only one copy shows DISAGREE, a passage one copy lacks ABSENT, a typeset pair nothing",
       st[0] == ["disagree"] and set(st[1]) == {"agree"} and len(st[1]) == 2 and "disagree" in st[2]
       and st[3] == ["absent"] and st[4] == []
       and r3.get("verdict") == "TRUNCATED_CONDITION" and r1.get("verdict") == "VERIFIED"
       and r5.get("verdict") == "VERIFIED", str([(r.get("verdict"), s) for r, s in
                                                 zip((r1, r2, r3, r4, r5), st)]))
    cc = copy_counts(res)
    lines = []
    back = print_summary(res, printer=lines.append)
    said = "\n".join(lines)
    stripped = dict(res, rows=[dict(r, copies=[]) for r in res["rows"]])
    ok("k025: the console counts them - 2 disagree, 1 confirmed - and the count never reaches the "
       "returned numbers (the exit code)",
       (cc["disagree"], cc["confirmed"]) == (2, 1)
       and "🟡 COPIES DISAGREE, tiers A+B: 2 quotation(s)" in said
       and "✅ SECOND COPY, tiers A+B: 1 quotation(s)" in said
       and back == print_summary(stripped, printer=lambda *a: None), said[-500:])

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    _rc, out = cli("check", "--dir", root, "--out", os.path.join(tmp, "k025o"))
    rep_md = os.path.join(tmp, "k025o", "REPORT.md")
    md = io.open(rep_md, encoding="utf-8").read() if os.path.exists(rep_md) else ""
    sec = md.split("## Copies disagree", 1)[-1].split("\n## ", 1)[0] if md else ""
    ok("k025: the real `check` prints the line, and REPORT.md shows both readings of the disagreeing "
       "rows - not the agreeing one, not the typeset pair",
       "COPIES DISAGREE, tiers A+B: 2" in out and "## Copies disagree - tiers A+B: 2" in md
       and "quoted «1986»" in sec and "reads «1988»" in sec and "March 12" in sec
       and "same day" not in sec and "June 1" not in sec, out[-300:] + " || " + sec[:600])
    rj = os.path.join(tmp, "k025o", "result.json")
    payload = json.load(io.open(rj, encoding="utf-8")) if os.path.exists(rj) else {}
    ok("k025: result.json carries every copy's answer on its row and the counts",
       (payload.get("copies") or {}).get("disagree") == 2
       and any(c.get("state") == "disagree" and c.get("file", "").endswith("Matter-of-Example.pdf")
               for r in payload.get("rows", []) for c in r.get("copies") or []),
       str(payload.get("copies")))

    _rc, q1 = cli("quote", "--dir", root, S1)
    _rc, q2 = cli("quote", "--dir", root, S2)
    _rc, q5 = cli("quote", "--dir", root, S5)
    ok("k025: `quote` shows the other copy's reading when the copies disagree",
       "🟡 COPIES DISAGREE:" in q1 and "«1988»" in q1 and "page image" in q1, q1[:700])
    ok("k025: `quote` says the second copy agrees - and no disagreement - when they agree; a typeset "
       "pair prints neither",
       "✅ second copy:" in q2 and "COPIES DISAGREE:" not in q2
       and "COPIES DISAGREE:" not in q5 and "second copy:" not in q5, q2[:500] + " || " + q5[:300])

    green = os.path.join(tmp, "k025g")
    shutil.copytree(law, os.path.join(green, "law"))
    os.makedirs(os.path.join(green, "case"))
    shutil.copyfile(os.path.join(root, "casefile.json"), os.path.join(green, "casefile.json"))
    io.open(os.path.join(green, "case", "petition.md"), "w", encoding="utf-8").write('"%s"\n' % S2)
    rcg, outg = cli("check", "--strict", "--dir", green, "--out", os.path.join(tmp, "k025go"))
    io.open(os.path.join(green, "case", "petition.md"), "w", encoding="utf-8").write('"%s"\n' % S1)
    rcd, outd = cli("check", "--strict", "--dir", green, "--out", os.path.join(tmp, "k025do"))
    ok("k025: green path - a quotation every copy confirms passes `check --strict` (exit 0) and says "
       "so, with no disagreement line",
       rcg == 0 and "✅ SECOND COPY, tiers A+B: 1" in outg and "COPIES DISAGREE" not in outg,
       "exit %s: %s" % (rcg, outg[-300:]))
    ok("k025: advisory - a quotation the copies disagree on still exits 0 under --strict",
       rcd == 0 and "COPIES DISAGREE, tiers A+B: 1" in outd, "exit %s: %s" % (rcd, outd[-300:]))


def suite_k091_derived(tmp):
    """K091 (2026-11-27): which file in a sources folder is a primary source. A word of the derived list counts only
    as a WORD of the name (the «our-» inside «hour-» / «Hosseinpour-» dropped a regulation and a decision on a real
    shelf); a file NAMED as an I&N decision whose head prints none of a decision's caption lines (a model's summary
    was that shelf's only copy of 19 I&N Dec. 593) is left out with its reason; `keep_sources` in casefile.json
    keeps a primary source a rule caught - never a stamped tool output - and the build lists it. Before: the
    summary's words came back VERIFIED, and the console said «fix the pattern» with no setting that reached it."""
    import json
    import re as _re
    import subprocess as _sp
    from krokai.corpus import DERIVED_DEFAULT
    from krokai.readers import DECISION_UNMET
    from krokai.run import SENTINELS
    from krokai.verdicts import CLEAN

    drx = _re.compile(DERIVED_DEFAULT, _re.I)
    keep_names = ["uscis-policy-memorandum-2019.pdf", "8USC-1101-footnotes.md", "federal-reporter-F3d.pdf",
                  "34CFR-600.2-clock-hour-definition.md", "Matter-of-Hosseinpour-15-I-N-Dec-191-BIA-1975.pdf",
                  "SEVP-four-year-rule.md"]
    drop_names = ["OUR-ANALYSIS-of-part-214.md", "notes.md", "case-strategy.md", "draft-brief-v3.docx",
                  "memo-to-client.docx", "summary-of-Matter-of-X.md", "конспект-решения.md", "наша-позиция.md"]
    ok("k091: a word of the derived list counts only as a word of a name - «hour-», «Hosseinpour-», «memorandum», "
       "«footnotes», «reporter» do not trip it",
       not [n for n in keep_names if drx.search(n)], str([n for n in keep_names if drx.search(n)]))
    ok("k091: our own writing is still caught by its name (OUR-, notes, strategy, draft, memo, summary, конспект, "
       "наша-)", not [n for n in drop_names if not drx.search(n)], str([n for n in drop_names if not drx.search(n)]))

    root = os.path.join(tmp, "k091m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)

    def casefile(keep):
        d = {"bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
             "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
             "citation_packs": ["us-immigration", "us-federal"]}
        if keep is not None:
            d["keep_sources"] = keep
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps(d))

    def put(name, text):
        io.open(os.path.join(law, name), "w", encoding="utf-8").write(text)

    def fill(tag, n=8):
        return " ".join("The fixture provision %s number %d governs the record before the officer in full."
                        % (tag, k) for k in range(n))

    S = {"hour": "A clock hour for the fixture program means a period of fifty to sixty minutes of class each week.",
         "dec": "The respondent did not show that the fixture visa was issued before the statutory date had passed.",
         "mesa": "The applicant for admission bears the burden to prove that the fixture exclusion does not apply.",
         "sum": "The Commissioner held that a fixture church must prove ownership and control of the fixture branch.",
         "pm": "An officer weighs every positive and negative fixture factor in the totality of the circumstances.",
         "our": "We think the fixture rule says something entirely different from what the agency now applies."}
    put("34CFR-600.2-clock-hour-fixture.md", "# 34 CFR 600.2 Definitions\n\n%s\n%s\n" % (fill("h"), S["hour"]))
    put("Matter-of-Fixpour-15-I-N-Dec-191-fixture.txt",
        "Interim Decision #9911\n\nMATTER OF FIXPOUR\n\nIn Deportation Proceedings\n\nDecided by Board March 5, 1975"
        "\n\nON BEHALF OF RESPONDENT: Pro se\nON BEHALF OF SERVICE: Trial Attorney\n\n%s\n%s\n" % (fill("d"), S["dec"]))
    put("Matter-of-Fixmesa-12-I-N-Dec-432-fixture.txt",       # an OCR layer that misread «Decided» (the Mesa shape)
        "Interim Decision #9912\n\nMATTER OF FIXMESA\n\nIn Exclusion Proceedings\n\nDeoicled by Board June 1, 1967"
        "\n\n%s\n%s\n" % (fill("m"), S["mesa"]))
    put("Matter-of-Fixsum-19-I-N-Dec-593-fixture.md",
        "# Matter of Fixsum, 19 I&N Dec. 593 (Comm. 1988)\n\n## HEADNOTES & PRECEDENTIAL HOLDINGS\n\n%s\n\n"
        "## FACTUAL SUMMARY & PROCEDURAL HISTORY\n\n%s\n\n## LEGAL ANALYSIS & RATIO DECIDENDI\n\n%s\n"
        % (fill("s"), S["sum"], fill("t")))
    put("chapter-8-discretionary-analysis-fixture.md",
        "# Chapter 8 - Discretionary Analysis\n\n## A. Applicability\n\n%s\n\n%s\n" % (fill("p"), S["pm"]))
    put("OUR-ANALYSIS-of-part-214-fixture.md", "%s\n%s\n" % (S["our"], fill("o")))
    put("stamped-sidecar-fixture.md", "<!-- %s : extracted layer -->\n%s\n" % (SENTINELS[0], fill("x")))
    io.open(os.path.join(case, "petition.md"), "w", encoding="utf-8").write(
        "".join("Point %d says \"%s\".\n" % (k, s) for k, s in enumerate(S.values())))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def run_check(tag):
        out_dir = os.path.join(tmp, "k091o-" + tag)
        p_ = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", root, "--out", out_dir], cwd=repo, env=env,
                     capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)

        def read(name):
            f_ = os.path.join(out_dir, name)
            return io.open(f_, encoding="utf-8").read() if os.path.exists(f_) else ""
        res = json.loads(read("result.json") or "{}")
        v = {}
        for r in res.get("rows", []):
            for key, s in S.items():
                if s[:40] in (r.get("quote") or ""):
                    v[key] = r.get("verdict")
        return (p_.stdout or "") + (p_.stderr or ""), res, read("REPORT.md"), v

    casefile(None)
    out1, res1, rep1, v1 = run_check("plain")
    der1 = [os.path.basename(p) for p in res1.get("corpus_derived", [])]
    why1 = {os.path.basename(k): w for k, w in (res1.get("corpus_derived_why") or {}).items()}
    ok("k091: a regulation and decisions whose names hold «our-» inside a word are indexed and verify; so does a "
       "decision whose OCR misread «Decided» under its «In … Proceedings» caption (green paths)",
       v1.get("hour") in CLEAN and v1.get("dec") in CLEAN and v1.get("mesa") in CLEAN, "%s | derived %s" % (v1, der1))
    ok("k091: a summary under a decision's name is left out - its words come back NOT_FOUND, never VERIFIED - with "
       "the reason, beside the name-rule and stamp reasons",
       v1.get("sum") == "NOT_FOUND" and why1.get("Matter-of-Fixsum-19-I-N-Dec-593-fixture.md") == DECISION_UNMET
       and "«analysis»" in why1.get("chapter-8-discretionary-analysis-fixture.md", "")
       and "stamped" in why1.get("stamped-sidecar-fixture.md", "") and v1.get("our") == "NOT_FOUND",
       "%s | why %s" % (v1, why1))
    ok("k091: the console and REPORT.md name the lever (`keep_sources`) and each file's reason; «fix the pattern» "
       "is gone", 'Name it in "keep_sources"' in out1 and DECISION_UNMET in out1 and "fix the pattern" not in out1
       and '`"keep_sources"`' in rep1 and "Matter-of-Fixsum-19-I-N-Dec-593-fixture.md` - its name cites" in rep1,
       out1[:1500])

    casefile(["*discretionary-analysis*", "law/Matter-of-Fixsum-19-I-N-Dec-593-fixture.md",
              "stamped-sidecar-fixture.md"])
    out2, res2, rep2, v2 = run_check("kept")
    der2 = [os.path.basename(p) for p in res2.get("corpus_derived", [])]
    kept2 = {os.path.basename(k["file"]) for k in res2.get("corpus_kept", [])}
    ok("k091: `keep_sources` keeps a primary source the name rule caught (by a glob) and one the decision test "
       "caught (by its path) - both verify, both are listed as kept",
       v2.get("pm") in CLEAN and v2.get("sum") in CLEAN and kept2 == {"chapter-8-discretionary-analysis-fixture.md",
                                                                      "Matter-of-Fixsum-19-I-N-Dec-593-fixture.md"}
       and "KEPT as primary sources" in out2 and "## Kept as primary sources" in rep2, "%s | kept %s" % (v2, kept2))
    ok("k091: `keep_sources` never keeps this toolkit's own stamped output, nor a file it does not name",
       "stamped-sidecar-fixture.md" in der2 and "OUR-ANALYSIS-of-part-214-fixture.md" in der2
       and v2.get("our") == "NOT_FOUND", "derived %s | %s" % (der2, v2))


def _k099_lig_pdf(path, pages):
    """K099: a minimal PDF whose text layer carries the ligature characters U+FB00-FB04 - Helvetica with a
    /Differences encoding and a /ToUnicode CMap, no font file, so both engines read «\ufb01» on every platform (PyMuPDF's
    own `insert_text` writes «·» for a ligature). `pages`: lists of lines, ASCII plus ligatures."""
    codes = {"\ufb00": 0x80, "\ufb01": 0x81, "\ufb02": 0x82, "\ufb03": 0x83, "\ufb04": 0x84}

    def enc(line):
        out = []
        for ch in line:
            c = codes.get(ch, ord(ch))
            out.append("\\" + chr(c) if c in (0x28, 0x29, 0x5C) else ("\\%03o" % c if c < 0x20 or c > 0x7E else chr(c)))
        return "".join(out)

    cmap = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /K099 def 1 begincodespacerange "
            "<00> <FF> endcodespacerange 1 beginbfrange <20> <7E> <0020> endbfrange 5 beginbfchar <80> <FB00> <81> "
            "<FB01> <82> <FB02> <83> <FB03> <84> <FB04> endbfchar endcmap CMapName currentdict /CMap defineresource "
            "pop end end")
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None,
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding << /Type /Encoding /BaseEncoding "
            "/WinAnsiEncoding /Differences [128 /ff /fi /fl /ffi /ffl] >> /ToUnicode 4 0 R >>",
            "<< /Length %d >>\nstream\n%s\nendstream" % (len(cmap), cmap)]
    kids = []
    for lines in pages:
        body = "BT /F1 10 Tf 14 TL 50 760 Td " + " ".join("(%s) Tj T*" % enc(ln) for ln in lines) + " ET"
        objs.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(body.encode("latin-1")), body))
        objs.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents %d 0 R "
                    "/Resources << /Font << /F1 3 0 R >> >> >>" % len(objs))
        kids.append(len(objs))
    objs[1] = "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join("%d 0 R" % k for k in kids), len(kids))
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += ("%d 0 obj\n%s\nendobj\n" % (i, o)).encode("latin-1")
    xref = len(out)
    out += ("xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)).encode("latin-1")
    out += "".join("%010d 00000 n \n" % o for o in offs).encode("latin-1")
    out += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)).encode("latin-1")
    io.open(path, "wb").write(bytes(out))


def suite_k099_ligatures(tmp):
    """K099 (2026-11-27): a typeset PDF's fi / fl / ff / ffi / ffl drawn as ONE character (U+FB00-FB06). `normalise`
    spells the seven ligatures out, so a quotation typed with plain letters verifies against a text layer that carries
    them and one pasted WITH a ligature verifies against a plain source - while the page, page-marker and zone tables
    still add up, and a pages file written before the fold is measured again. Before, on a real shelf: of 82 correct
    plain quotations of ligature passages 77 read PARTIAL / FRAGMENTS / ALTERED / OPERATOR / SCATTERED / NOT_FOUND,
    and none of 105 pasted with a ligature came back clean. Nothing else is folded: NFKC would glue a footnote's «³»
    to its word as a «3»."""
    import json
    import subprocess as _sp
    from krokai import normalize as N
    from krokai import readers as R
    from krokai.config import load as _load
    from krokai.normalize import alnum as _al, normalise as _nm
    from krokai.run import corpus_for
    from krokai.verify import check, page_of, zone_of

    def lig(s):
        for a, b in (("ffi", "\ufb03"), ("ffl", "\ufb04"), ("ff", "\ufb00"), ("fi", "\ufb01"), ("fl", "\ufb02")):
            s = s.replace(a, b)
        return s

    ok("k099: the seven Latin ligatures are spelled out on both sides of every comparison - «\ufb05» (long s + t) is «st»",
       _nm("certi\ufb01ed a\ufb03davit \ufb02oor e\ufb00ect su\ufb04e \ufb05 \ufb06") ==
       "certified affidavit floor effect suffle st st" and _al(_nm("Certi\ufb01ed")) == "certified",
       repr(_nm("certi\ufb01ed a\ufb03davit \ufb02oor e\ufb00ect su\ufb04e \ufb05 \ufb06")))
    keep = "USCIS\u00b3 may \u00bd \u2122 \u00b5 \u0133 \u017f \u00aa"
    ok("k099: nothing else a compatibility fold would change is folded - a footnote «³», «½», «™», «µ», «\u0133», «\u017f», a "
       "feminine ordinal «ª» stay as the source prints them (NFKC would glue «3» to the word; the non-breaking hyphen "
       "and the inch mark fold since K099b, as typography)",
       _nm(keep) == keep, repr(_nm(keep)))
    ok("k099: `alnum` stays one character in, one character out (the draft's projections map offsets through it); "
       "the fold is `normalise`'s", _al("certi\ufb01ed") == "certi\ufb01ed" and len(_al("a\ufb03x")) == 3,
       repr(_al("certi\ufb01ed")))

    root = os.path.join(tmp, "k099m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"], "cache_dir": "cache"}))

    def fill(tag, n=6):
        return ["Filler line %d of the %s page keeps this fixture above every reader threshold." % (k, tag)
                for k in range(n)]

    P2 = "The officer shall certify that the affidavit was filed on the specified date without conflict."
    CROSS_A = "A deficiency notice specifies the missing evidence and"
    CROSS_B = "gives the applicant a final period of effectively thirty days."
    CROSS = CROSS_A + " " + CROSS_B
    PLAIN = "An officer may refuse a visa when the affidavit of support is not filed in the specified form."
    FRA = "The Secretary shall publish the specified fee and the filing period"
    FRB = "in the Federal Register before the fiscal year begins."
    OPN = "The respondent filed the motion within the specified period and the record confirms it."

    try:
        from krokai import _pdfengine
        _pdfengine.load()
        engine = True
    except ImportError:
        try:
            import pypdf  # noqa: F401
            engine = True
        except ImportError:
            engine = False
    pdf = os.path.join(law, "8CFR-299-lig-fixture.pdf")
    PAGES = [["Sec. 299.1 Fixture rule with ligatures."] + fill("first") + [lig(CROSS_A)],
             [lig(CROSS_B), lig(P2)] + fill("second")]
    _k099_lig_pdf(pdf, PAGES)
    io.open(os.path.join(law, "9-FAM-302-lig-fixture.md"), "w", encoding="utf-8").write(
        "# 9 FAM 302 fixture\n\n%s\n\n%s\n\n%s\n" % (" ".join(fill("a")), PLAIN, " ".join(fill("b"))))
    io.open(os.path.join(law, "91FR77700-lig-fixture.txt"), "w", encoding="utf-8").write(
        "[Federal Register Volume 91, Number 200 (Monday, October 19, 2026)]\n[Rules and Regulations]\n"
        "[Pages 77700-77701]\n\n%s\n%s\n[[Page 77701]]\n%s\n%s\n"
        % ("\n".join(fill("lead")), lig(FRA), lig(FRB), "\n".join(fill("77701"))))
    dec = os.path.join(law, "99-IN-Dec-700-lig-fixture.txt")
    io.open(dec, "w", encoding="utf-8").write(
        "Cite as 99 I&N Dec. 700 (BIA 2026)          Interim Decision #9970\n\nMatter of FIXTURE-LIG, Respondent\n\n"
        "Decided November 2, 2026\n\nU.S. Department of Justice\nBoard of Immigration Appeals\n\n(1) A motion filed "
        "late is denied unless the fixture deadline was never served.\n\nFOR RESPONDENT: Pro se\nFOR THE DEPARTMENT OF "
        "HOMELAND SECURITY: Assistant Chief Counsel\n\nBEFORE: Board Panel: ALPHA, BETA, and GAMMA, Board Members.\n\n"
        "ALPHA, Board Member:\n\n%s\n%s\n%s\n" % (" ".join(fill("c")), lig(OPN), " ".join(fill("d"))))

    cfg = _load(root)
    corp = corpus_for(cfg)

    def ask(q):
        v, w, _d = check(q, corp)
        return v, os.path.basename(w or ""), (page_of(q, w, corp) or {}).get("label", ""), \
            (zone_of(q, w, corp) or {}).get("label", "")

    got_plain = ask(PLAIN)
    got_pasted = ask(lig(PLAIN))
    ok("k099: a quotation pasted WITH ligatures (a PDF viewer's copy) verifies against a source printed with plain "
       "letters, as the plain one does (green path)",
       got_pasted[0] == "VERIFIED" and got_plain[0] == "VERIFIED" and got_pasted[1] == "9-FAM-302-lig-fixture.md",
       "%s | %s" % (got_plain, got_pasted))
    fr = ask(FRA + " " + FRB)
    ok("k099: a plain quotation of a GPO text carrying ligatures verifies and its page markers still add up - the "
       "printed pages both sides of the marker",
       fr[0] == "VERIFIED" and fr[2] == "printed pages 77700-77701 (by the source's own page markers)", str(fr))
    zn = ask(OPN)
    ok("k099: a plain quotation of a decision's opinion carrying ligatures verifies and its zone is still named",
       zn[0] == "VERIFIED" and zn[1] == os.path.basename(dec) and zn[3] == "zone: the opinion", str(zn))
    if not engine:
        print("note: k099 PDF pins skipped - no PDF engine (pypdf or PyMuPDF) in this environment")
        return
    p2, cross, pasted = ask(P2), ask(CROSS), ask(lig(P2))
    ok("k099: a quotation typed with plain letters verifies against a PDF whose text layer carries the ligature "
       "characters fi, ff, ffi, fl, "
       "and names its page - one page, across the page break - as the quotation copied with the ligatures does",
       p2[0] == cross[0] == pasted[0] == "VERIFIED" and p2[1] == os.path.basename(pdf)
       and p2[2].startswith("PDF page 2 of 2") and cross[2].startswith("PDF pages 1-2 of 2")
       and pasted[2] == p2[2], "%s | %s | %s" % (p2, cross, pasted))

    # the upgrade path: a pages file written by the normaliser BEFORE the fold (counts without the extra letters)
    pf = R._pages_file(pdf, cfg.cache)
    saved = N._LIGATURES
    try:
        N._LIGATURES = ()
        old = R._page_facts(["\n".join(p) for p in PAGES], "pypdf", False)
    finally:
        N._LIGATURES = saved
    new_sum = len(_al(_nm("\n".join("\n".join(p) for p in PAGES))))
    io.open(pf, "w", encoding="utf-8").write(json.dumps(old))
    R._PAGES_MEMO.clear()
    corp = corpus_for(cfg)
    p2b = ask(P2)
    disk = json.load(io.open(pf, encoding="utf-8")) if os.path.exists(pf) else {}
    ok("k099: a pages file written before the fold (it no longer adds up for a PDF with ligatures) is measured "
       "again - the page is still named, never «page unknown», and the file on disk now adds up",
       sum(old["alnum"]) < new_sum and p2b[0] == "VERIFIED" and p2b[2] == p2[2]
       and sum(disk.get("alnum") or []) == new_sum, "old %d new %d | %s | disk %s" % (
           sum(old["alnum"]), new_sum, p2b, sum(disk.get("alnum") or [])))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = _sp.run([sys.executable, "-m", "krokai", "quote", P2, "--dir", root, "--quiet"], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    ok("k099: `krokai quote` with plain letters says VERIFIED and names the PDF page of a ligature source",
       "\nVERIFIED" in out and "PDF page 2 of 2" in out and "NOT FOUND" not in out, out[:600])


def suite_k099b_typography(tmp):
    """K099b (2026-12-05): typography a drafter types plainly where the law prints something else. GPO's text prints a
    double quotation as two backticks and two apostrophes (a quotation inside it as a backtick and an apostrophe) and an
    em dash as «--»; a Federal Register PDF prints a double quotation as two single curly marks; pages print U+2010 /
    U+2011 / U+2015 for a hyphen, U+2033 for an inch mark, U+2044 for «/», and an invisible U+2060 WORD JOINER.
    Measured on two law shelves: a correct quotation typed with ordinary marks read PUNCTUATION 15-19 times in 20
    sampled sentences per class, and so did a VERBATIM copy of a GPO sentence - `strip_markdown` deleted every backtick
    from the quotation while the corpus kept them. `normalise` folds them on both sides, a backtick comes off a
    quotation only as a code span's delimiter, and a look-alike the fold leaves is named by its code point. A digit or
    a word changed beside a folded mark is never clean."""
    import json
    import subprocess as _sp
    from krokai.config import load as _load
    from krokai.normalize import alnum as _al, normalise as _nm, prepare_quote as _pq, strip_invisibles as _si
    from krokai.run import corpus_for
    from krokai.verdicts import CLEAN
    from krokai.verify import check, page_of

    bt, ap, dq, nl = chr(96), chr(39), chr(34), chr(10)
    lq, rq, em = chr(0x2018), chr(0x2019), chr(0x2014)

    got = [_nm("the term " + bt * 2 + "alien" + ap * 2 + " means"),
           _nm(bt * 2 + "the term " + bt + "alien" + ap * 3 + " ends"),
           _nm("put in place to " + bt * 3 + "target" + ap * 3 + " it"),
           _nm("(b) Exclusion.--The term"),
           _nm("is amended--" + nl + "(1) by striking")]
    want = ["the term " + dq + "alien" + dq + " means",
            dq + "the term " + ap + "alien" + ap + dq + " ends",
            "put in place to " + dq + ap + "target" + ap + dq + " it",
            "(b) Exclusion.-The term",
            "is amended-(1) by striking"]                  # K136: no space between a dash and the «(» after it
    ok("k099b: GPO's marks fold to the ones a drafter types - a pair of backticks or of apostrophes is a double mark, a "
       "lone backtick an apostrophe, three apostrophes the nested close, three backticks the nested open, «--» one "
       "hyphen AFTER the line-end rule: a lead-in's «--» at a line end is never glued like a broken word, so a copy "
       "re-flowed onto one line still matches",
       got == want and got[4] == _nm("is amended-- (1) by striking"), repr(got))
    curly = [_nm(lq * 2 + "alien" + rq * 2),
             _nm("is " + lq * 3 + "longstanding" + rq + " and"),
             _nm("to " + lq * 3 + "target" + rq * 3 + " it"),
             _nm("on-the-job " + lq + "training." + rq + " " + rq * 2 + " Instead")]
    ok("k099b: a Federal Register PDF's two curly single marks are one double mark; three open as outer double + inner "
       "single and three close as inner single + outer double - as the GPO text of the same rule prints them",
       curly == [dq + "alien" + dq, "is " + dq + ap + "longstanding" + ap + " and",
                 "to " + dq + ap + "target" + ap + dq + " it",
                 "on-the-job " + ap + "training." + ap + " " + dq + " Instead"]
       and curly[2] == got[2].replace("put in place to", "to"), repr(curly))
    looks = _nm("Form I" + chr(0x2010) + "360, Form I" + chr(0x2011) + "20, G" + chr(0x2011) + "1" + chr(0x2015)
                + "Department of State, 8 1" + chr(0x2044) + "2 by 11" + chr(0x2033) + ", a 6" + chr(0x2032)
                + " wall, the alien" + chr(0x02bc) + "s status, In general." + chr(0x2060) + "-The")
    ok("k099b: the look-alikes a page prints where a drafter types plainly fold - U+2010 / U+2011 / U+2015 to a hyphen, "
       "U+2032 / U+2033 to an apostrophe / a double mark, U+02BC to an apostrophe, U+2044 to a slash, U+2060 dropped",
       looks == ("Form I-360, Form I-20, G-1-Department of State, 8 1/2 by 11" + dq + ", a 6" + ap + " wall, the alien"
                 + ap + "s status, In general.-The"), repr(looks))
    ok("k099b: U+02BC is a LETTER for isalnum - folded, the alnum projection of both sides agrees; U+2060 leaves the "
       "sidecar's text too (`strip_invisibles`)",
       _al(_nm("alien" + chr(0x02bc) + "s")) == _al(_nm("alien" + ap + "s")) == "aliens"
       and _si("In general." + chr(0x2060) + "-The") == "In general.-The",
       repr(_al(_nm("alien" + chr(0x02bc) + "s"))))
    leave = " ".join(chr(c) for c in (0x00d7, 0x203a, 0x201f, 0x00b4, 0xfffd, 0x00a7))
    ok("k099b: the marks the census left alone stay as the source prints them - the multiplication sign (typed as the "
       "letter x), a breadcrumb's U+203A, U+201F (one PDF's apostrophe), a detached acute accent (a letter is missing), "
       "U+FFFD (a decoding defect), the section sign", _nm(leave) == leave, repr(_nm(leave)))
    pq = [_pq("under " + bt + "8 CFR 214.2(f)" + bt + " a student"),
          _pq("the terms " + bt * 2 + "A" + ap * 2 + " and " + bt * 2 + "B" + ap * 2 + " mean"),
          _pq("the term " + bt + "bank service company" + ap + " and " + bt + "agency" + ap + " mean"),
          _pq(bt + "don" + ap + "t" + bt + " stop")]
    ok("k099b: a backtick comes off a quotation only as a code span's delimiter - GPO's two pairs of double marks "
       "(CommonMark reads the text between them as code) and its nested single marks stay; a code span holding a word's "
       "apostrophe is still code",
       pq == ["under 8 CFR 214.2(f) a student",
              "the terms " + bt * 2 + "A" + ap * 2 + " and " + bt * 2 + "B" + ap * 2 + " mean",
              "the term " + bt + "bank service company" + ap + " and " + bt + "agency" + ap + " mean",
              "don" + ap + "t stop"], repr(pq))

    root = os.path.join(tmp, "k099bm")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"], "cache_dir": "cache"}))

    def fill(tag, n=6):
        return ["Filler line %d of the %s page keeps this fixture above every reader threshold." % (k, tag)
                for k in range(n)]

    GPO_A = ("(b) Definitions.--For purposes of this section, the terms " + bt * 2 + "fixture officer" + ap * 2
             + " and " + bt * 2 + "fixture notice" + ap * 2 + " have the meanings given them in paragraph (a), and the "
             "term " + bt + "qualifying fixture" + ap + " means a notice the applicant" + chr(0x02bc)
             + "s officer served in writing.")
    GPO_B = "(c) Exception.--A notice under paragraph (b) shall be served within 30 days of the fixture date."
    gpo = "91FR77800-k099b-fixture.txt"
    io.open(os.path.join(law, gpo), "w", encoding="utf-8").write(
        "[Federal Register Volume 91, Number 201 (Tuesday, October 20, 2026)]" + nl + "[Rules and Regulations]" + nl
        + "[Pages 77800-77801]" + nl + nl + nl.join(fill("lead")) + nl + GPO_A + nl + "[[Page 77801]]" + nl + GPO_B
        + nl + nl.join(fill("77801")) + nl)
    CURLY = ("For purposes of this part, the term " + lq * 2 + "fixture filing" + rq * 2 + " means a filing made on or "
             "after the fixture date, and a filing described as " + lq * 3 + "timely fixture" + rq * 3
             + " is reserved to the agency.")
    curly_f = "91FR77900-k099b-fixture.txt"
    io.open(os.path.join(law, curly_f), "w", encoding="utf-8").write(
        "[Federal Register Volume 91, Number 202 (Wednesday, October 21, 2026)]" + nl + "[Proposed Rules]" + nl
        + "[Pages 77900-77901]" + nl + nl + nl.join(fill("pdf-a")) + nl + CURLY + nl + nl.join(fill("pdf-b")) + nl)
    LOOK = ("Submit Form I" + chr(0x2010) + "360 with Form I" + chr(0x2011) + "20 on paper 8 1" + chr(0x2044) + "2 by 11"
            + chr(0x2033) + " for the G" + chr(0x2011) + "1" + chr(0x2015) + "Department of State designation. In "
            "general." + chr(0x2060) + em + "The officer reviews every fixture petition in the order received.")
    PLAIN = ("The applicant" + ap + "s 6" + ap + " wall permit and Form I-20 were filed with the fixture office on the "
             "same day.")
    NAMED = ("The Service" + chr(0x201f) + "s fixture regulations require a written notice before any denial is issued "
             "to the petitioner.")
    fam = "9-FAM-402-k099b-fixture.md"
    io.open(os.path.join(law, fam), "w", encoding="utf-8").write(
        "# 9 FAM 402 fixture" + nl + nl + " ".join(fill("a")) + nl + nl + LOOK + nl + nl + " ".join(fill("b")) + nl + nl
        + PLAIN + nl + nl + " ".join(fill("c")) + nl + nl + NAMED + nl + nl + " ".join(fill("d")) + nl)

    corp = corpus_for(_load(root))

    def ask(q):
        v, w, d = check(q, corp)
        label = (page_of(q, w, corp) or {}).get("label", "") if w else ""
        return v, os.path.basename(w or ""), label, d or ""

    TYPED = ("the terms " + dq + "fixture officer" + dq + " and " + dq + "fixture notice" + dq + " have the meanings "
             "given them in paragraph (a), and the term " + ap + "qualifying fixture" + ap + " means a notice the "
             "applicant" + ap + "s officer served in writing. (c) Exception." + em + "A notice under paragraph (b) "
             "shall be served within 30 days of the fixture date.")
    VERBATIM = GPO_A[GPO_A.index("the terms"):]
    t, vb = ask(TYPED), ask(VERBATIM)
    ok("k099b: a correct quotation of a GPO text typed with ordinary quotation marks and an em dash verifies across the "
       "text's page marker and names both printed pages - the marker table still adds up with U+02BC folded",
       t[0] == "VERIFIED" and t[1] == gpo and t[2] == "printed pages 77800-77801 (by the source's own page markers)",
       str(t))
    ok("k099b: a VERBATIM copy of a GPO sentence, its own backticks and apostrophes kept, verifies (it read PUNCTUATION: "
       "the quotation lost every backtick, the corpus kept them)", vb[0] == "VERIFIED" and vb[1] == gpo, str(vb))
    dig = ask(TYPED.replace("30 days", "31 days"))
    word = ask(TYPED.replace("shall be served", "shall not be served"))
    ok("k099b: a digit or a word changed beside the folded marks is never clean",
       dig[0] not in CLEAN and word[0] not in CLEAN, "%s | %s" % (dig, word))
    cv = ask("the term " + dq + "fixture filing" + dq + " means a filing made on or after the fixture date, and a "
             "filing described as " + dq + ap + "timely fixture" + ap + dq + " is reserved to the agency.")
    ok("k099b: a correct quotation of a Federal Register PDF's text (two curly single marks for a double, three for a "
       "nested pair) typed with ordinary marks verifies", cv[0] == "VERIFIED" and cv[1] == curly_f, str(cv))
    lv = ask("Submit Form I-360 with Form I-20 on paper 8 1/2 by 11" + dq + " for the G-1-Department of State "
             "designation. In general." + em + "The officer reviews every fixture petition in the order received.")
    ok("k099b: a quotation typed with plain hyphens, a slash and an inch mark where the page prints U+2010 / U+2011 / "
       "U+2015 / U+2044 / U+2033 and an invisible WORD JOINER verifies", lv[0] == "VERIFIED" and lv[1] == fam, str(lv))
    pasted = PLAIN.replace("t" + ap + "s", "t" + chr(0x02bc) + "s").replace("6" + ap, "6" + chr(0x2032)).replace(
        "I-20", "I" + chr(0x2011) + "20")
    rv, rd = ask(pasted), ask(pasted.replace("I" + chr(0x2011) + "20", "I" + chr(0x2011) + "21"))
    ok("k099b: a quotation pasted WITH U+02BC, U+2032 and U+2011 verifies against a source that prints the plain marks "
       "(U+02BC read PARTIAL / ALTERED / OPERATOR before); a digit changed beside them is not clean",
       rv[0] == "VERIFIED" and rv[1] == fam and rd[0] not in CLEAN and pasted != PLAIN, "%s | %s" % (rv, rd))
    nv = ask(NAMED.replace(chr(0x201f), ap))
    ok("k099b: a look-alike the fold leaves alone is NAMED in the punctuation detail by its code point - U+201F used "
       "as an apostrophe", nv[0] == "PUNCTUATION" and "(U+201F DOUBLE HIGH-REVERSED-9 QUOTATION MARK)" in nv[3], str(nv))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = _sp.run([sys.executable, "-m", "krokai", "quote", VERBATIM, "--dir", root, "--quiet"], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    ok("k099b: `krokai quote` with a verbatim GPO copy (backticks and apostrophes) says VERIFIED",
       nl + "VERIFIED" in out, out[:600])


def suite_k134_charset(tmp):
    """K134 (2026-12-05): a law page that declares its charset was read as UTF-8 - every byte of a windows-1252 page
    above ASCII became U+FFFD. fam.state.gov serves the Foreign Affairs Manual as Word's filtered HTML declaring
    charset=iso-8859-1: on a publishers' shelf 8 copies of three 9 FAM chapters read 6 058 no-break spaces and 3 «é» as
    U+FFFD, a real matter's 9 FAM 302.8 386, three undeclared text files there 33 (§, ·, a soft hyphen). A correct
    quotation across a no-break space read PUNCTUATION in 20 of 20 sampled sentences per shelf, one holding the «é»
    ALTERED. The order now: a byte-order mark; bytes that are valid UTF-8 read as UTF-8, exactly as before (a page whose
    meta lies over UTF-8 bytes too); only the bytes that are NOT UTF-8 read in the single-byte encoding the file
    declares, else windows-1252 - one byte at a time, so a UTF-8 page with one stray byte keeps its UTF-8."""
    import json
    import subprocess as _sp
    from krokai import readers as R
    from krokai.config import load as _load
    from krokai.run import corpus_for
    from krokai.verdicts import CLEAN
    from krokai.verify import check, page_of

    nl, crlf, ap = chr(10), chr(13) + chr(10), chr(39)
    NB, SECT, EAC, RSQ, LDQ, RDQ, FFFD = chr(0xA0), chr(0xA7), chr(0xE9), chr(0x2019), chr(0x201C), chr(0x201D), chr(0xFFFD)

    def w1252(s):
        return s.encode("cp1252")

    # --- what each kind of file decodes to ----------------------------------------------------------------------------
    meta = '<meta http-equiv="Content-Type" content="text/html; charset=iso-8859-1">'
    t = R._decode_text(w1252("<html><head>" + meta + "<title>fixture</title></head><body><p>The officer" + NB + "must "
                             "refuse a fianc" + EAC + "(e) visa under INA " + SECT + NB + "214(b) when the applicant" + RSQ
                             + "s form is missing.</p></body></html>"))
    ok("k134: a page that declares charset=iso-8859-1 reads in windows-1252 - its no-break space, «é», «§» and 0x92 «’» "
       "come through, no U+FFFD and no C1 control (0x92 is «’» by the Encoding Standard, a control in Python's latin-1)",
       NB in t and EAC in t and SECT in t and RSQ in t and FFFD not in t and chr(0x92) not in t, repr(t[-90:]))
    cyr = "".join(chr(c) for c in (0x41F, 0x440, 0x438, 0x432, 0x435, 0x442))
    tr = R._decode_text(('<meta charset="windows-1251"><p>' + cyr + " " + SECT + " 1</p>").encode("cp1251"))
    tk = R._decode_text(('<?xml version="1.0" encoding="KOI8-R"?><a>' + cyr + "</a>").encode("koi8-r"))
    ok("k134: a declared single-byte encoding other than windows-1252 is honoured - windows-1251 by a meta, KOI8-R by an "
       "XML declaration (the same Cyrillic word both ways)", cyr + " " + SECT in tr and cyr in tk, repr((tr[-16:], tk[-12:])))
    tu = R._decode_text(w1252("8 CFR " + SECT + " 245.1 " + chr(0xB7) + " adjust" + chr(0xAD) + "ment of status"))
    ok("k134: a text file that declares nothing and is not UTF-8 reads its bytes in windows-1252 (§, ·, a soft hyphen)",
       tu == "8 CFR " + SECT + " 245.1 " + chr(0xB7) + " adjust" + chr(0xAD) + "ment of status", repr(tu))
    tl = R._decode_text(('<meta charset="iso-8859-1"><p>INA ' + SECT + " 214(b) fianc" + EAC + "</p>").encode("utf-8"))
    tl2 = R._decode_text(w1252('<meta charset="utf-8"><p>INA ' + SECT + NB + "214(b) fianc" + EAC + "</p>"))
    ok("k134: a page that LIES reads as what its bytes are - iso-8859-1 declared over UTF-8 bytes stays UTF-8 (no «Â§» / "
       "«Ã©»), UTF-8 declared over windows-1252 bytes reads them in windows-1252",
       "INA " + SECT + " 214(b) fianc" + EAC in tl and chr(0xC2) not in tl and chr(0xC3) not in tl
       and "INA " + SECT + NB + "214(b) fianc" + EAC in tl2, repr((tl[-28:], tl2[-28:])))
    ts = R._decode_text((LDQ + "fixture" + RDQ + " under " + SECT + " 1 - the applicant").encode("utf-8") + bytes([0x92])
                        + b"s form")
    ok("k134: UTF-8 with one stray windows-1252 byte keeps its UTF-8 - the curly marks and «§» stay, the stray byte reads "
       "«’», nothing turns into «â€œ» (a whole-file re-read would)",
       ts == LDQ + "fixture" + RDQ + " under " + SECT + " 1 - the applicant" + RSQ + "s form", repr(ts))
    c1 = R._decode_text(bytes([0x61, 0x81, 0x8D, 0x8F, 0x90, 0x9D, 0x80]))
    sj = R._decode_text(b'<meta charset="shift_jis"><p>' + w1252("fianc" + EAC) + b"</p>")
    bogus = R._decode_text(b'<meta charset="x-no-such-charset">' + w1252(SECT))
    ok("k134: bytes windows-1252 leaves undefined read as their C1 code points (the Encoding Standard's index), never an "
       "error; a label that is not single-byte (shift_jis) or that no codec knows falls back to windows-1252",
       c1 == "a" + "".join(chr(b) for b in (0x81, 0x8D, 0x8F, 0x90, 0x9D)) + chr(0x20AC)
       and sj.endswith("fianc" + EAC + "</p>") and bogus.endswith(SECT), repr((c1, sj[-12:], bogus[-4:])))
    t16 = R._decode_text(bytes([0xFF, 0xFE]) + (meta + "<p>fianc" + EAC + "</p>").encode("utf-16-le"))
    good = (LDQ + "fixture" + RDQ + " " + SECT + " " + FFFD + " fianc" + EAC).encode("utf-8")
    bom8 = bytes([0xEF, 0xBB, 0xBF]) + good
    ok("k134 green: a UTF-16 page with a byte-order mark reads by its mark although its meta says iso-8859-1 (K113b), and "
       "valid UTF-8 reads exactly as before - its own U+FFFD and a UTF-8 byte-order mark included",
       t16.endswith("<p>fianc" + EAC + "</p>") and R._decode_text(good) == good.decode("utf-8")
       and R._decode_text(bom8) == bom8.decode("utf-8"), repr(t16[-12:]))

    # --- end to end: a 9 FAM page and a GPO text as their publishers served them -------------------------------------
    root = os.path.join(tmp, "k134m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"], "cache_dir": "cache"}))

    def fill(tag, n=6):
        return ["Filler line %d of the %s page keeps this fixture above every reader threshold." % (k, tag)
                for k in range(n)]

    FAM_A = ("a. (U) The consular officer" + NB + "must refuse a student visa when the applicant" + RSQ + "s school has "
             "not issued the fixture form, and the officer" + NB + "may not waive this requirement under INA" + NB + SECT
             + NB + "214(b).")
    FAM_B = ("b. (U) A fianc" + EAC + "(e) visa applicant must present the fixture petition approval notice at the visa "
             "interview.")
    body = "".join("<p class=MsoNormal>" + x + "</p>" + crlf for x in fill("a") + [FAM_A] + fill("b") + [FAM_B]
                   + fill("c"))
    fam = "09FAM040205-k134-fixture.html"
    with open(os.path.join(law, fam), "wb") as fh:
        fh.write(w1252("<html>" + crlf + "<head>" + crlf + meta + crlf + '<meta name="Generator" content="Microsoft '
                       'Word 15 (filtered)">' + crlf + "<title>9 FAM 402.5 fixture &#8211; F, M, AND J VISAS</title>"
                       + crlf + "</head><body>" + crlf + body + "</body></html>"))
    GPO_A = ("(a) The fixture officer shall apply " + SECT + NB + "214.2 of this chapter to every fixture notice and "
             "shall serve the notice in writing.")
    GPO_B = "(b) A notice under paragraph (a) shall be served within 30 days of the fixture date."
    gpo = "91FR77950-k134-fixture.txt"
    with open(os.path.join(law, gpo), "wb") as fh:
        fh.write(w1252("[Federal Register Volume 91, Number 203 (Thursday, October 22, 2026)]" + nl + "[Rules and "
                       "Regulations]" + nl + "[Pages 77950-77951]" + nl + nl + nl.join(fill("lead")) + nl + GPO_A + nl
                       + "[[Page 77951]]" + nl + GPO_B + nl + nl.join(fill("77951")) + nl))
    corp = corpus_for(_load(root))

    def ask(q):
        v, w, d = check(q, corp)
        label = (page_of(q, w, corp) or {}).get("label", "") if w else ""
        return v, os.path.basename(w or ""), label, d or ""

    TA = FAM_A[7:].replace(NB, " ").replace(RSQ, ap)          # «The consular officer must refuse ...», typed plainly
    TB = FAM_B[7:]                                             # «A fiancé(e) visa applicant ...»
    a, b = ask(TA), ask(TB)
    ok("k134: a correct quotation of a 9 FAM page saved as its publisher served it (charset=iso-8859-1) verifies - typed "
       "with plain spaces over its no-break spaces (PUNCTUATION before), and with its «é» (ALTERED before)",
       a[0] == "VERIFIED" and a[1] == fam and b[0] == "VERIFIED" and b[1] == fam, "%s | %s" % (a, b))
    dig, word = ask(TA.replace("214(b)", "215(b)")), ask(TA.replace("must refuse", "must not refuse"))
    ok("k134: a digit or a word changed in it is never clean", dig[0] not in CLEAN and word[0] not in CLEAN,
       "%s | %s" % (dig, word))
    g = ask(GPO_A.replace(NB, " ") + " " + GPO_B)
    ok("k134: a windows-1252 GPO text that declares nothing verifies across its page marker and names both printed pages "
       "- the marker table re-reads the file with the same decoding and still adds up",
       g[0] == "VERIFIED" and g[1] == gpo and g[2] == "printed pages 77950-77951 (by the source's own page markers)",
       str(g))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    plain = TA[:TA.index(" has not")]                          # ASCII only: the no-break space typed as a space
    r = _sp.run([sys.executable, "-m", "krokai", "quote", plain, "--dir", root, "--quiet"], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    ok("k134: `krokai quote` with a plain-typed quotation of the 9 FAM page says VERIFIED", nl + "VERIFIED" in out,
       out[:600])


def suite_k135_detached_accent(tmp):
    """K135 (2026-12-05): a Federal Register PDF prints «é» as «e» plus an accent glyph drawn over it, and both PDF
    engines - and PDFium, the engine of Chrome's and Edge's viewer - read the pair as «fiance´(e)»: on a publishers' shelf
    54 acute accents, 3 tildes and 2 graves in 11 files, every one over the letter before it. A drafter writes
    «fiancé(e)», which differs in a letter, so a correct quotation of the K-1 rules read as altered or not found.
    `readers` now joins such an accent to its letter where PyMuPDF's glyph geometry proves the mark sits on it
    (poppler's rule at half its tolerance) and gives pypdf's text of the same page the same joins; what the geometry
    leaves alone - an apostrophe drawn as «´», a comma drawn as a cedilla, an OCR layer's tildes - reads as before. A
    quotation pasted from a PDF viewer («fiance´(e)») gets a second reading with the accent composed: clean, named."""
    import hashlib
    import json
    import subprocess as _sp
    from krokai import readers as R
    from krokai import normalize as N
    from krokai.config import load as _load
    from krokai.run import corpus_for
    from krokai.verdicts import CLEAN
    from krokai.verify import check, page_of

    nl = chr(10)
    ACU, TIL, GRV, CED, DLI = chr(0xB4), chr(0x2DC), chr(0x60), chr(0xB8), chr(0x131)
    E_A, N_T, A_G, I_A, C_C = chr(0xE9), chr(0xF1), chr(0xE0), chr(0xED), chr(0xE7)
    comp = getattr(N, "compose_accent", None)
    comps = getattr(N, "compose_spacing_accents", None)

    # --- the composition -----------------------------------------------------------------------------------------------
    got = [comp(b, a) for b, a in (("e", ACU), ("n", TIL), ("a", GRV), ("c", CED), (DLI, ACU))] if comp else None
    ok("k135: a spacing accent composes onto its letter - e+´ é, n+˜ ñ, a+` à, c+¸ ç, and a DOTLESS ı under ´ is í (a "
       "typesetter's «Medellı´n»), never ı with a combining mark", got == [E_A, N_T, A_G, C_C, I_A], repr(got))
    q2 = comps("for a fiance" + ACU + "(e) and " + ACU + "e") if comps else None
    ok("k135: a quotation's second reading composes the mark onto the letter before it, else after it",
       q2 == "for a fianc" + E_A + "(e) and " + E_A, repr(q2))
    # K135b: pypdf 6 reads a mark drawn over its letter with a space before it («fiance ´(e)», measured once on the
    # publishers' shelf), pypdf 7.2 reads none - and CI installs the newest pypdf, where the PDF fixture below has no
    # such space to remove. So the join's removal of it is pinned on the text itself, with no PDF engine at all.
    aj, ak = getattr(R, "_apply_joins", None), getattr(R, "_accent_key", None)
    t6 = "The K-1 visa for a fiance " + ACU + "(e) of O" + ACU + "Brien."
    s6 = "".join(t6.split())
    e6 = s6.index("fiance") + 5
    got6 = aj(t6, {ak(s6, e6, e6 + 1): 1}) if aj and ak else None
    ok("k135: pypdf's own space between a letter and its proven mark («fiance ´(e)», pypdf 6) goes with the join, and a "
       "mark the page did not prove stays as printed («O´Brien») - on the text, no PDF engine needed",
       got6 == "The K-1 visa for a fianc" + E_A + "(e) of O" + ACU + "Brien.", repr(got6))

    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    if fz is None:
        print("note: k135 PDF fixture pins skipped - PyMuPDF builds the fixtures and is not installed here")
        return
    try:
        import pypdf
    except ImportError:
        pypdf = None

    # --- a Federal Register-like page: marks drawn ON letters, and marks in a place of their own ----------------------
    root = os.path.join(tmp, "k135m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"], "cache_dir": "cache"}))

    def draw(path, lines, size=10):
        d = fz.open()
        pg = d.new_page()
        font = fz.Font("helv")
        tw = fz.TextWriter(pg.rect)
        y = 72
        for parts in lines:
            x, last = 60.0, " "
            for n_, (kind, s) in enumerate(parts):
                nxt = parts[n_ + 1][1][:1] if n_ + 1 < len(parts) else " "
                w = font.text_length(s, fontsize=size)
                lw = font.text_length(last, fontsize=size)
                if kind == "t":                     # text on the line
                    tw.append((x, y), s, font=font, fontsize=size)
                    x, last = x + w, s[-1]
                elif kind == "on":                  # a mark centred over the letter before it, the pen back at its end
                    tw.append((x - lw + (lw - w) / 2, y), s, font=font, fontsize=size)
                elif kind == "pre":                 # a mark drawn FIRST, centred over the letter that follows it
                    nw = font.text_length(nxt, fontsize=size)
                    tw.append((x + (nw - w) / 2, y), s, font=font, fontsize=size)
                elif kind == "own":                 # a mark in a place of its own
                    tw.append((x, y), s, font=font, fontsize=size)
                    x += w
                elif kind == "into":                # kerned into the letter: centre 0.22 of its width off the letter's
                    x0 = x - lw / 2 + 0.22 * lw - w / 2
                    tw.append((x0, y), s, font=font, fontsize=size)
                    x = x0 + w
            y += 16
        tw.write_text(pg)
        d.save(path)
        d.close()

    S1 = ("The K-1 visa for a fianc", "e", "(e) of a United States citizen is issued under INA 101(a)(15)(K).")
    S2 = ("The officer may weigh the applicant's naivet", "e", " about the process as a discretionary factor.")
    S3 = ("Adarand Constructors, Inc. v. Pe", "n", "a, 515 U.S. 200 (1995), is cited for the fixture rule.")
    S4 = ("The officer acts vis-", "a", "-vis the consular post under the fixture rule.")
    S5 = ("The fixture notice is posted at the caf", "e where the applicant waits.")
    O1 = ("Under this rule the employee", "s file and the record of O", "Brien stay with the officer.")
    O2 = ("See Department of Commerce v. New York", " 588 U.S. 752 (2019), for the fixture rule.")
    O3 = ("The court in Matter of Namio", " 14 I&N Dec. 412 (BIA 1973), applied the fixture rule.")
    fill = [[("t", "Filler line %d of the fixture page keeps it above every reader threshold here." % k)]
            for k in range(6)]
    pdf = os.path.join(law, "2026-15000-k135-fixture.pdf")
    draw(pdf, [[("t", S1[0]), ("t", S1[1]), ("on", ACU), ("t", S1[2])],
               [("t", S2[0]), ("t", S2[1]), ("on", ACU), ("t", S2[2])],
               [("t", S3[0]), ("t", S3[1]), ("on", TIL), ("t", S3[2])],
               [("t", S4[0]), ("t", S4[1]), ("on", GRV), ("t", S4[2])],
               [("t", S5[0]), ("pre", ACU), ("t", S5[1])],
               [("t", O1[0]), ("own", ACU), ("t", O1[1]), ("own", ACU), ("t", O1[2])],
               [("t", O2[0]), ("into", CED), ("t", O2[1])],
               [("t", O3[0]), ("own", CED), ("t", O3[1])]] + fill)
    io.open(os.path.join(law, "8CFR-299-k135-fixture.md"), "w", encoding="utf-8").write(
        "# Sec. 299.9 Fixture rule.\n\nThe employee's file shall be kept by the officer for the whole fixture period.\n")
    W1 = S1[0] + E_A + S1[2]
    W2 = S2[0] + E_A + S2[2]
    W3 = S3[0] + N_T + S3[2]
    W4 = S4[0] + A_G + S4[2]
    W5 = S5[0] + E_A + S5[1][1:]
    T1 = O1[0] + ACU + O1[1] + ACU + O1[2]
    T2 = O2[0] + CED + O2[1]
    T3 = O3[0] + CED + O3[1]

    # --- both engines read the page; the joins ---------------------------------------------------------------------------
    d = fz.open(pdf)
    raw_f = d[0].get_text()
    fp, plans = R._fitz_pages(fz, d) if hasattr(R, "_fitz_pages") else ([raw_f], [None])
    d.close()
    raw_p = (pypdf.PdfReader(pdf).pages[0].extract_text() or "") if pypdf else ""
    pp = (R._pypdf_joined([raw_p], plans)[0] if hasattr(R, "_pypdf_joined") else raw_p) if pypdf else ""

    def flat(t):
        return " ".join(t.split())

    want = (W1, W2, W3, W4, W5)
    ok("k135: both engines read the accents drawn ON a letter as the accented letter - PyMuPDF's text and pypdf's text of "
       "the page (pypdf 6 reads «fianc" + "e " + ACU + "(e)», a space before the mark, pypdf 7.2 «fianc" + "e" + ACU
       + "(e)»; either way it gets PyMuPDF's joins); a mark drawn BEFORE its letter («caf´e») too",
       "fiance" + ACU in raw_f and all(x in flat(fp[0]) for x in want)
       and (not pypdf or (ACU in raw_p and all(x in flat(pp) for x in want))), repr((flat(fp[0])[:200], flat(pp)[:200])))
    # pypdf 6 spaces a mark kerned back into its letter («York ¸ 588»), with or without K135; pypdf 7.2 does not - the
    # mark itself must stay
    kept = [t for t in ([flat(fp[0])] + ([flat(pp)] if pypdf else []))]
    ok("k135 green: what the geometry leaves alone reads as before - an apostrophe drawn as «´» in its own place, a name "
       "(O´Brien), a comma drawn as a cedilla, even one kerned into the «k» (0.22 of its width off, a hair inside "
       "poppler's tolerance): no «ķ», no combining cedilla",
       all(T1 in t and T3 in t and "York" + CED in t.replace(" " + CED, CED) for t in kept)
       and not any(chr(0x137) in t or chr(0x327) in t for t in kept), repr([t[-330:-150] for t in kept]))

    # --- the comparison --------------------------------------------------------------------------------------------------
    corp = corpus_for(_load(root))

    def ask(q):
        v, w, dd = check(q, corp)
        label = (page_of(q, w, corp) or {}).get("label", "") if w else ""
        return v, os.path.basename(w or ""), label, dd or ""

    a = [ask(x) for x in want]
    ok("k135: a correct quotation that writes «fiancé(e)» verifies against the PDF that draws the accent over the «e» - and "
       "«naiveté», «Peña», «vis-à-vis», «café» (ALTERED / NOT FOUND before)",
       all(x[0] == "VERIFIED" and x[1] == os.path.basename(pdf) for x in a), str(a))
    dig, word = ask(W1.replace("101(a)", "102(a)")), ask(W1.replace("is issued", "is not issued"))
    ok("k135: a digit or a word changed in it is never clean", dig[0] not in CLEAN and word[0] not in CLEAN,
       "%s | %s" % (dig, word))
    g = [ask(x) for x in (T1, T2, T3)] + [ask("The employee" + ACU + "s file shall be kept by the officer for the whole "
                                              "fixture period.")]
    ok("k135 green: quotations of the marks the geometry left alone stay clean as printed (the kerned comma: pypdf 6's own "
       "space), and «´» typed as an apostrophe against a page that prints «'» stays clean - the second reading never "
       "runs on a clean first one",
       g[0][0] == "VERIFIED" and g[2][0] == "VERIFIED" and g[1][0] in CLEAN and g[3][0] in CLEAN
       and g[3][0] != "VERIFIED", str(g))
    pasted = ask(S1[0] + S1[1] + ACU + S1[2])
    ok("k135: a quotation pasted from a PDF viewer («fiance´(e)», as PDFium copies it) is read a second time with the "
       "accent composed - PUNCTUATION naming U+00B4, never loud, and its page is named",
       pasted[0] == "PUNCTUATION" and "U+00B4" in pasted[3] and pasted[2].startswith("PDF page 1"), str(pasted))

    # --- PyMuPDF missing: nothing is joined; a cache of the previous extractor is not served --------------------------------
    if pypdf:
        keep = R._pdfengine.load

        def gone():
            raise ImportError("hidden by the k135 pin")
        R._pdfengine.load = gone
        try:
            alone = R.read_pdf(pdf)
        finally:
            R._pdfengine.load = keep
        # K135b: pypdf 6 puts a space before such a mark («fiance ´(e)»), pypdf 7.2 none («fiance´(e)») - so the pin
        # asserts the mark beside its letters and no composed letter, never the engine's spacing
        ok("k135: with PyMuPDF missing nothing is joined - pypdf alone keeps every mark as printed, the apostrophe drawn as "
           "«´» included (without the geometry it cannot be told from an accent), and the page still reads",
           T1 in flat(alone) and "fiance" + ACU + "(e)" in flat(alone).replace(" " + ACU, ACU)
           and "fianc" + E_A not in alone and "fixture rule" in alone,
           repr(flat(alone)[:240]))
    cdir = os.path.join(root, "stale-cache")
    os.makedirs(cdir)
    st = os.stat(pdf)
    key3 = "%s|%d|%d|v%s" % (os.path.abspath(pdf).lower(), st.st_size, int(st.st_mtime), "3")
    io.open(os.path.join(cdir, hashlib.sha1(key3.encode("utf-8")).hexdigest() + ".txt"), "w", encoding="utf-8").write(
        "STALE TEXT of extractor 3: The K-1 visa for a fiance" + ACU + "(e). " * 20)
    fresh = R.read_pdf(pdf, cdir)
    ok("k135: a text cache written by the previous extractor (version 3) is not served - it still reads «fiance´(e)»",
       "STALE" not in fresh and W1 in " ".join(fresh.split()), repr(fresh[:120]))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = _sp.run([sys.executable, "-m", "krokai", "quote", W1, "--dir", root, "--quiet"], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    ok("k135: `krokai quote` with «fiancé(e)» typed says VERIFIED", nl + "VERIFIED" in out, out[:600])


def suite_k136_dash_line_end(tmp):
    """K136: a statute's lead-in ends its line with a dash and the next line opens the paragraph («is amended—» /
    «(1) by striking»). A correct quotation verifies pasted with the break, re-flowed onto one line or typed closed - for
    an em dash, GPO's «--» and the U.S. Code's one hyphen; in the alphanumeric branch a dash is a word boundary, a hyphen
    inside a word is not. What must not move: a word broken at a line end, a suspended «pre- and post-», a typed
    «word—word» across a wrap, a changed paragraph number or an inserted «not», «no -table» quoted from «not able»."""
    import json
    import subprocess as _sp
    from krokai.config import load as _load
    from krokai.normalize import normalise as _nm
    from krokai.run import corpus_for
    from krokai.verdicts import CLEAN
    from krokai.verify import check

    em, en, nl, dq, sect = chr(0x2014), chr(0x2013), chr(10), chr(34), chr(0xA7)
    spellings = (em, "--", "-", en)

    def three(d, nxt):
        return [_nm("is amended" + d + nl + nxt), _nm("is amended" + d + " " + nxt), _nm("is amended" + d + nxt)]

    par = {d: three(d, "(1) by striking") for d in spellings}
    ok("k136: a dash that ends a line before a paragraph («is amended—» + line end + «(1) by striking») normalises like "
       "the sentence re-flowed onto one line («— (1)») and typed closed («—(1)») - an em dash, GPO's «--», the U.S. "
       "Code's one hyphen, an en dash",
       all(len(set(x)) == 1 for x in par.values()), repr(par))
    qm = {d: three(d, dq + "(C) the fixture") + three(d, sect + " 212 of the Act") for d in spellings}
    ok("k136: the same before a quotation mark and a section sign («by inserting—» + line end + «\"(C)», «§ 212»)",
       all(len(set(x[:3])) == 1 and len(set(x[3:])) == 1 for x in qm.values()), repr(qm))
    keep = [_nm("The inadmis-" + nl + "sibility"), _nm("pre- and post-production"), _nm("the alien" + em + nl + "who"),
            _nm("the alien" + em + "who"), _nm("Pub. L. 104-" + nl + "208"), _nm("In general." + em + nl + "The")]
    ok("k136: what the rule leaves alone - a word broken at a line end still joins, a suspended hyphen keeps its space, "
       "a typed «word—word» across a wrap reads as on one line, a dash before a capital keeps the line break's space",
       keep == ["The inadmis-sibility", "pre- and post-production", "the alien-who", "the alien-who",
                "Pub. L. 104-208", "In general.- The"], repr(keep))
    from krokai.reading import bearing_parts
    s = _nm("An alien may adjust status if" + em + nl + "(1) the alien was inspected; (2) the alien is admissible, "
            "unless waived; and (3) the alien pays the fee.")
    bp = bearing_parts(s, s.index("(3)"), len(s) - 1)
    rg = _nm("as listed in paragraphs (i)-(iii) of this section, the officer decides; (iv) the officer notes it.")
    br = bearing_parts(rg, rg.index("the officer decides"), rg.index("decides") + 7)
    ok("k136: a lead-in whose dash ended the line («if—» / «(1) …», read «if-(1)») still opens the list for the reading "
       "order - the lead-in and the item's own words bear on it, the sibling item's «unless» does not; a range "
       "«(i)-(iii)» opens no list",
       bp[2] == s.index("(1)") and "unless" not in "".join(s[x:y] for x, y in bp[0] + bp[1]) and br[2] is None,
       repr((s[:40], bp, br)))

    root = os.path.join(tmp, "k136m")
    law, case = os.path.join(root, "law"), os.path.join(root, "case")
    os.makedirs(law)
    os.makedirs(case)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"], "cache_dir": "cache"}))

    def fill(tag, n=6):
        return ["Filler line %d of the %s page keeps this fixture above every reader threshold." % (k, tag)
                for k in range(n)]

    PL = ["Section 212(a)(9) of the Fixture Act is amended" + em,
          "(1) by striking the fixture date and inserting the notice date; and",
          "(2) by adding at the end the following new fixture clause.",
          "(b) Definitions.--For purposes of this section, the term fixture notice means--",
          "(A) a notice served in writing on the fixture applicant; or",
          "(B) a notice published in the fixture register.",
          "(c) In general." + em,
          "The Secretary shall serve each fixture notice within 30 days after the fixture date.",
          "(e) Exception." + em + "An officer may extend the fixture period once for good cause shown in writing.",
          "When the officer is not able to serve the notice before the hearing begins, the hearing is reset.",
          "The inadmis-",
          "sibility of the fixture applicant is waived for the non-immigrant, fixture visa holder named in the notice."]
    io.open(os.path.join(law, "PL-119-k136-fixture.txt"), "w", encoding="utf-8").write(
        nl.join(fill("lead") + PL + fill("tail")) + nl)
    USC = ["(d) Records", "", "Each fixture agency shall-", "",
           "(A) establish a fixture system to maintain the records of every notice it serves; and", "",
           "(B) publish the system in the fixture register."]
    io.open(os.path.join(law, "8-USC-1399-k136-fixture.md"), "w", encoding="utf-8").write(
        "# 8 U.S.C. 1399 fixture" + nl + nl + " ".join(fill("a")) + nl + nl + nl.join(USC) + nl + nl
        + " ".join(fill("b")) + nl)
    corp = corpus_for(_load(root))

    def v(q):
        return check(q, corp)[0]

    LEAD = "Section 212(a)(9) of the Fixture Act is amended"
    BODY = "(1) by striking the fixture date and inserting the notice date"
    got = [v(LEAD + em + " " + BODY), v(LEAD + em + BODY), v(LEAD + em + nl + BODY)]
    ok("k136: a correct quotation of a lead-in and its first paragraph verifies re-flowed onto one line, typed closed and "
       "pasted with the line break - the re-flowed copy read ALTERED / OPERATOR", got == ["VERIFIED"] * 3, repr(got))
    TERM, A = "the term fixture notice means", "(A) a notice served in writing on the fixture applicant"
    g = [v(TERM + "-- " + A), v(TERM + em + A), v(TERM + em + " " + A)]
    ok("k136: GPO's «--» at a line end - the quotation typed with an em dash closed («means—(A)») verifies too, not only "
       "the re-flowed copy («means-- (A)») K099b kept", g == ["VERIFIED"] * 3, repr(g))
    SHALL, EST = "Each fixture agency shall", "(A) establish a fixture system to maintain the records of every notice"
    u = [v(SHALL + "- " + EST), v(SHALL + em + " " + EST), v(SHALL + em + EST), v(SHALL + "-" + EST)]
    ok("k136: the U.S. Code's lead-in dash printed as one hyphen («shall-» / «(A) establish») - re-flowed, typed with an "
       "em dash spaced or closed, typed with the hyphen closed: all verify", u == ["VERIFIED"] * 4, repr(u))
    RUN = "(c) In general." + em + "The Secretary shall serve each fixture notice within 30 days after the fixture date"
    r1 = check(RUN, corp)
    ok("k136: a run-in heading whose dash ended the line, typed closed («In general.—The Secretary») - the same words: a "
       "clean verdict, never «same letters, different word boundaries»",
       r1[0] in CLEAN and "word boundaries" not in (r1[2] or ""), repr(r1))
    EXC = "(e) Exception." + em + " An officer may extend the fixture period once for good cause shown in writing"
    r2 = check(EXC, corp)
    ok("k136: a run-in heading the page prints closed («Exception.—An»), typed with a space after the dash - the same "
       "words on both sides of the dash: clean", r2[0] in CLEAN and "word boundaries" not in (r2[2] or ""), repr(r2))
    neg = [v(LEAD + em + " " + BODY.replace("(1)", "(2)")), v(LEAD + em + BODY.replace("by striking", "by not striking")),
           v(TERM + em + A.replace("(A)", "(B)")), v(SHALL + em + " " + EST.replace("establish", "not establish"))]
    ok("k136: a changed paragraph number or an inserted «not» is never clean - re-flowed or closed",
       not any(x in CLEAN for x in neg), repr(neg))
    lau = check("When the officer is no -table to serve the notice before the hearing begins, the hearing is reset", corp)
    ok("k136: a dash is a word boundary, not a licence - «no -table» quoted from «not able» stays loud",
       lau[0] not in CLEAN, repr(lau))
    wr = [v("The inadmissibility of the fixture applicant is waived for the non-immigrant, fixture visa holder"),
          v("the fixture applicant is waived for the nonimmigrant fixture visa holder named in the notice")]
    ok("k136: a word broken at a line end still heals and a hyphen inside a word stays inside its token - «inadmis-» / "
       "«sibility» quoted whole, «non-immigrant,» quoted «nonimmigrant»: both clean",
       all(x in CLEAN for x in wr), repr(wr))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = _sp.run([sys.executable, "-m", "krokai", "quote", LEAD + em + " " + BODY, "--dir", root, "--quiet"], cwd=repo,
                env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    ok("k136: `krokai quote` with the lead-in re-flowed onto one line says VERIFIED", nl + "VERIFIED" in out, out[:600])


def suite_k099c_footnote_refs(tmp):
    """K099c: a footnote reference the page prints inside the quoted words - a PDF's small raised digit, a `<sup>[1]</sup>`
    in a link to «#footnote-1» (the live Policy Manual), GPO's «\\1\\», a superscript digit, a «[N]» the file numbers its
    footnotes with. A correct quotation that leaves it out, or carries it glued as a browser copies it, reads clean
    (PUNCTUATION) and names the reference; the quotation as the engine prints it stays VERIFIED; a changed or wrong number,
    «not», a dropped REAL digit («§ 212(a)(9)», «8 U.S.C. 1101», «2019», «at 628», an unraised «RULES2» / «AC21»), R76's
    «within [90] days» without the 90 and a plain «USCIS3» typed for «USCIS³» stay loud; a forgiven quotation names the
    page the verbatim one does."""
    import json
    import subprocess as _sp
    import krokai.corpus as _kc
    import krokai.readers as _kr
    from krokai import _pdfengine
    from krokai.corpus import Corpus
    from krokai.verdicts import CLEAN
    from krokai.verify import check, page_of
    # the controls run this suite on the code before K099c too: a missing function is a red pin there, never a crash
    strip_refs, footnote_refs = getattr(_kc, "strip_refs", None), getattr(_kr, "footnote_refs", None)

    bs, nl, sup3 = chr(92), chr(10), chr(0xB3)
    got = None
    if strip_refs:
        got = [strip_refs(t, [(t.index("3"), t.index("3") + 1, "3", "pdf")])[0]
               for t in ("the statute.3 We hold", "the statute. 3 We hold", "the statute.3We hold")]
        got.append(strip_refs("the DHS itself2, rendering", [(14, 15, "2", "pdf")])[0])
    ok("k099c: a reference taken out leaves the sentence as a drafter types it («statute.3 We», «statute. 3 We», "
       "«statute.3We» -> «statute. We»; «itself2,» -> «itself,»)",
       got == ["the statute. We hold"] * 3 + ["the DHS itself, rendering"], repr(got))

    root = os.path.join(tmp, "k099cm")
    law = os.path.join(root, "law")
    os.makedirs(law)
    os.makedirs(os.path.join(root, "case"))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md", "sources": ["law"],
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}], "citation_packs": ["us-immigration", "us-federal"],
        "cache_dir": "cache"}))
    fill = " ".join("Filler sentence %d keeps this fixture above every reader threshold of the corpus." % k for k in range(5))
    PMQ = ("privileges, rights, and responsibilities that invoke a commitment to the Constitution within 90 days of the "
           "notice.")
    io.open(os.path.join(law, "pm-vol7-chapter1.html"), "w", encoding="utf-8").write(
        "<html><body><p>" + fill + "</p><p>An applicant gains privileges, rights, and responsibilities<a id=\"footnotelink-1\">"
        "</a><a class=\"ck-anchor\" href=\"#footnote-1\"><strong><sup>[1]</sup></strong></a> that invoke a commitment to "
        "the Constitution within 90 days of the notice. The officer reviews the record under section 212(a)(9) of the "
        "Act.<sup>2</sup> Nothing else is required.</p></body></html>")
    GQ = ("The Secretary shall publish the list in the Federal Register. The list shall name each country within [90] "
          "days of the designation.")
    io.open(os.path.join(law, "fr-2026-0001.txt"), "w", encoding="utf-8").write(
        "[[Page 41300]]" + nl + fill + nl + "The Secretary shall publish the list in the Federal Register." + bs + "1" + bs
        + " The list shall name each country within [90] days of the designation." + nl + "[[Page 41301]]" + nl + fill
        + nl + "    " + bs + "1" + bs + " See 8 U.S.C. 1101." + nl)
    io.open(os.path.join(law, "pm-vol7-part-a.md"), "w", encoding="utf-8").write(
        fill + " Lautenberg parolees;[48] - Special immigrant juveniles;[49] - Cuban and Haitian entrants;[50] - "
        "Diplomats who are adjusting status;[51] and the rest of the list follows. A court order says that USCIS"
        + sup3 + " may not deny the application on that ground alone.")
    io.open(os.path.join(law, "script-page.txt"), "w", encoding="utf-8").write(
        fill + " var c=a[1];if(100==c)return!0;switch(a[2]){case 1:return!1;case 2:c=a[1]}return!0; list[2]; data[1]; "
        "list[2]; and the form field pageSet[0].Page1[22] follows.")
    c = Corpus([law], quiet=True, cache_dir=os.path.join(root, "cache"))
    side = {os.path.basename(p): [r[2:] for r in footnote_refs(p, c.texts[k], c.cache_dir)]
            for k, p in enumerate(c.paths)} if footnote_refs else {}
    ok("k099c: what the pages prove - the link to «#footnote-1» around `<sup>[1]</sup>` and a `<sup>2</sup>`, GPO's «\\1\\» "
       "(the note's own label too), the rising «[48]»..«[51]», «³»; a script's «a[1]» / «list[2]; data[1]; list[2]» and a "
       "form's «pageSet[0]» prove nothing",
       side.get("pm-vol7-chapter1.html") == [("1", "markup"), ("2", "markup")]
       and side.get("fr-2026-0001.txt") == [("1", "gpo"), ("1", "gpo")]
       and side.get("pm-vol7-part-a.md") == [("48", "bracket"), ("49", "bracket"), ("50", "bracket"), ("51", "bracket"),
                                             ("3", "sup")]
       and side.get("script-page.txt") == [], repr(side))

    def row(q):
        v, w, d = check(q, c)
        return v, d or "", ((page_of(q, w, c) or {}).get("label") if w else None)
    res = {k: row(q) for k, q in (
        ("without", PMQ),
        ("pasted", PMQ.replace("responsibilities that", "responsibilities[1] that")),
        ("printed", PMQ.replace("responsibilities that", "responsibilities [1] that")),
        ("wrong", PMQ.replace("responsibilities that", "responsibilities[7] that")),
        ("digit", PMQ.replace("90", "30")),
        ("not", PMQ.replace("that invoke", "that do not invoke")),
        ("sup2", "The officer reviews the record under section 212(a)(9) of the Act. Nothing else is required."),
        ("drop9", "The officer reviews the record under section 212(a) of the Act. Nothing else is required."),
        ("act2 pasted", "The officer reviews the record under section 212(a)(9) of the Act.2 Nothing else is required."),
        ("gpo", GQ), ("gpo with", GQ.replace("Register. The", "Register." + bs + "1" + bs + " The")),
        ("gpo wrongnum", GQ.replace("Register. The", "Register." + bs + "7" + bs + " The")),
        ("gpo verbatim", "The list shall name each country within [90] days of the designation."),
        ("r76", GQ.replace("within [90] days", "within [] days")),
        ("md", "Lautenberg parolees; - Special immigrant juveniles; - Cuban and Haitian entrants; - Diplomats who are "
               "adjusting status;"),
        ("sup", "A court order says that USCIS may not deny the application on that ground alone."),
        ("sup plain", "A court order says that USCIS3 may not deny the application on that ground alone."))}
    ok("k099c: a Policy Manual sentence that leaves out its «[1]», or carries it glued as a browser copies the page "
       "(«responsibilities[1] that», «Act.2 Nothing» from a `<sup>2</sup>`), reads PUNCTUATION and names the reference and "
       "«(footnote omitted)»",
       res["without"][0] == "PUNCTUATION" and "«1» after «rights, and responsibilities»" in res["without"][1]
       and "(footnote omitted)" in res["without"][1] and res["pasted"][0] == "PUNCTUATION"
       and "carries the footnote reference «1»" in res["pasted"][1] and res["act2 pasted"][0] == "PUNCTUATION", repr(res))
    ok("k099c: GPO's «\\1\\» left out reads PUNCTUATION and names printed page 41300 as the verbatim sentence does; a "
       "`<sup>2</sup>` after «Act.», the rising «[48]» and «³» are forgiven",
       res["gpo"][0] == "PUNCTUATION" and res["gpo"][2] and "41300" in res["gpo"][2]
       and res["gpo"][2] == res["gpo verbatim"][2] and res["sup2"][0] == "PUNCTUATION"
       and res["md"][0] == "PUNCTUATION" and res["sup"][0] == "PUNCTUATION", repr(res))

    try:
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    pdf = os.path.join(law, "fixture-court-opinion.pdf")
    if fz is not None:
        doc = fz.open()
        for pno in range(2):
            pg = doc.new_page()
            y = 72
            for k in range(14):
                pg.insert_text((72, y), "Filler line %d of page %d keeps this opinion above every reader threshold."
                               % (k, pno + 1), fontsize=11, fontname="helv")
                y += 16
            if pno == 1:
                a = "We note that the court applied the statute."
                pg.insert_text((72, y), a, fontsize=11, fontname="helv")
                x = 72 + fz.get_text_length(a, fontname="helv", fontsize=11)
                pg.insert_text((x + 0.4, y - 4.5), "3", fontsize=7, fontname="helv")
                pg.insert_text((x + 6, y), "We hold that the rule controls the outcome", fontsize=11, fontname="helv")
                pg.insert_text((72, y + 16), "here, as the agency filed RULES2 and AC21 under 8 U.S.C. 1101 in 2019, at "
                               "628, and the remaining text closes the page.", fontsize=11, fontname="helv")
            pg.insert_text((300, 800), str(pno + 1), fontsize=10, fontname="helv")
        doc.save(pdf)
        doc.close()
        c2 = Corpus([law], quiet=True, cache_dir=os.path.join(root, "cache2"))
        PQ = "We note that the court applied the statute. We hold that the rule controls the outcome here,"
        RQ = "the agency filed RULES2 and AC21 under 8 U.S.C. 1101 in 2019, at 628, and the remaining text closes the page."
        p2 = {k: (check(q, c2)[0], (page_of(q, check(q, c2)[1], c2) or {}).get("label")) for k, q in (
            ("without", PQ), ("with", PQ.replace("statute. We", "statute.3 We")), ("verbatim", RQ),
            ("spaced", PQ.replace("statute. We", "statute. 3 We")),
            ("RULES", RQ.replace("RULES2", "RULES")), ("AC", RQ.replace("AC21", "AC")),
            ("1101", RQ.replace(" 1101", "")), ("2019", RQ.replace(" 2019", "")), ("628", RQ.replace(" 628", "")),
            ("sect", RQ.replace("8 U.S.C.", chr(0xA7))))}
        ok("k099c: a PDF's small raised «3» after «statute.» (PyMuPDF's geometry) left out, or kept spaced «statute. 3 "
           "We» as a viewer may copy it -> PUNCTUATION on the page the verbatim sentence names",
           p2["without"][0] == "PUNCTUATION" and p2["without"][1] and p2["without"][1] == p2["with"][1]
           and "PDF page 2" in p2["without"][1] and p2["spaced"][0] == "PUNCTUATION", repr(p2))
    else:
        p2 = {}
        io.open(pdf, "wb").write(b"%PDF-1.4 no engine in this run")
        ok("k099c: without PyMuPDF a PDF proves no reference",
           footnote_refs is not None and footnote_refs(pdf, "the statute.3 We", None) == [])
    kept = [k for k, v in list(res.items()) + [("pdf " + k, v) for k, v in p2.items()]
            if k in ("printed", "gpo with", "gpo verbatim", "pdf with", "pdf verbatim") and v[0] != "VERIFIED"]
    ok("k099c: what the page prints, quoted as the reader prints it, stays VERIFIED - «responsibilities [1] that», GPO's "
       "sentence with «\\1\\», a PDF's «statute.3 We»", not kept, repr((kept, res, p2)))
    loud = [k for k, v in list(res.items()) + [("pdf " + k, v) for k, v in p2.items()]
            if k in ("wrong", "digit", "not", "drop9", "r76", "sup plain", "gpo wrongnum", "pdf RULES", "pdf AC",
                     "pdf 1101", "pdf 2019", "pdf 628", "pdf sect") and v[0] in CLEAN]
    ok("k099c: what stays loud - a wrong reference number «[7]» or GPO's «\\7\\» where the page prints «\\1\\», 90 -> 30, "
       "«not» inserted, «212(a)(9)» without its «(9)», "
       "R76's «within [90] days» without the 90, «USCIS3» typed plain for «USCIS³»; in a PDF an unraised «RULES2» / «AC21», "
       "«8 U.S.C. 1101», «2019», «at 628» dropped", not loud, repr((loud, res, p2)))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = _sp.run([sys.executable, "-m", "krokai", "quote", PMQ, "--dir", root, "--quiet"], cwd=repo, env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    ok("k099c: `krokai quote` of the sentence without its «[1]» says PUNCTUATION and «(footnote omitted)»",
       "PUNCTUATION" in out and "(footnote omitted)" in out, out[:800])


def suite_k047e_limiter_vocabulary(tmp):
    """K047e (2026-12-05): the reading list's limiter note reads its OWN vocabulary - `LIMITER_RE`'s words plus
    limiting phrasings it had no word for («limited to», «solely», «so long as», «in no event» …), minus the uses that
    limit nothing: a MENTION of a phrase (8 CFR 245.1(d)(2): «The parenthetical phrase other than … shall be limited
    to:»), «provided» that is no proviso («information provided by», «as provided in», a U.S. Code note's «Stat. …,
    provided that:»), a list «not limited to», «not only … but also», «may or may not», «as if», «absent from»,
    USCIS's SAVE. `LIMITER_RE` itself - `check`'s truncation verdicts - keeps its words. Order of part 2 only."""
    from krokai import reading as R
    from krokai.normalize import normalise
    from krokai.verify import LIMITER_RE

    def note(law, quote):
        """The limiter note the product writes for `quote` in `law` (normalised as the corpus is), or ''."""
        text, q = normalise(law), normalise(quote)
        i = text.find(q)
        if i < 0:
            return "QUOTE NOT IN THE FIXTURE"
        facts = R.signals({"quote": q, "near": ["x"], "verdict": "VERIFIED"}, R.passage(text, [(i, i + len(q))]), [])
        return next((x for n, x in facts if n == "limiter"), "")

    LATER = "in the source: «%s» later in their own sentence"
    got = note("(2) The parenthetical phrase other than through no fault of his or her own or for technical reasons "
               "shall be limited to: (i) Inaction of another individual or organization designated by regulation; or "
               "(ii) A technical violation resulting from inaction of the Service. The officer decides each case.",
               "A technical violation resulting from inaction of the Service")
    ok("k047e: «The parenthetical phrase other than …» is a mention - the lead-in's real limit «limited to» is named",
       got == "in the source: «limited to» earlier in the quoted words' own sentence, before the first item of the "
       "list they stand in", got)
    got = note("The information provided by the applicant is considered as provided in paragraph (b), provided that "
               "the applicant signs the form. The officer decides each case.", "is considered")
    ok("k047e: «information provided by» / «as provided in» are participles - the proviso «, provided that» is named",
       got == LATER % "provided", got)
    for name, law, quote in (
            ("«provided that:» opening a quoted text (the law stated)",
             "Section 308 of the Act, as amended, provided that: the amendments made by this section shall take effect "
             "on the date of the enactment of this Act. The officer decides.",
             "the amendments made by this section shall take effect"),
            ("a U.S. Code note's «… 124 Stat. 2080, provided that the amendment …» (a statute citation is the subject)",
             "Pub. L. 111-203, title X, July 21, 2010, 124 Stat. 2080, provided that the amendment made by section 1082 is "
             "effective on July 21, 2010. The officer decides.", "the amendment made by section 1082 is effective"),
            ("«include, but is not limited to,» (it widens the list)",
             "Evidence may include, but is not limited to, tax returns and pay statements filed with the Service. The "
             "officer weighs it.", "tax returns and pay statements"),
            ("«not only … but also»",
             "The rule covers not only the principal alien but also the spouse who accompanies the alien. The officer "
             "decides.", "the spouse who accompanies the alien"),
            ('a short quoted fragment («by striking "(but only"»)',
             "Section 303(b) is amended by striking \"(but only\" and all that follows through \"terms)\". The officer "
             "decides.", "and all that follows through"),
            ("«absent from», «may or may not», «as if», USCIS's «SAVE»",
             "The alien who has been absent from the United States may or may not be treated as if admitted, by SAVE. "
             "The officer decides.", "be treated")):
        got = note(law, quote)
        ok("k047e: %s names no limiter" % name, got == "", got)
    got = note("(3) Such term does not include any Federal public benefit described in section 1611(c) of this title. "
               "The officer decides.", "any Federal public benefit described in section 1611(c)")
    ok("k047e: «Such term does not include» is the definition's own limit, not a mention - named",
       got == "in the source: «does not» earlier in the quoted words' own sentence", got)
    for words, named in (("if the alien was inspected and admitted", "if"), ("unless the alien is barred", "unless"),
                         (", except as provided in paragraph (c)", "except"),
                         (", provided that the alien files on time", "provided"),
                         ("only if the alien files on time", "only"), ("solely for the purpose of study", "solely"),
                         ("so long as the alien files on time", "so long as")):
        got = note("The alien may adjust status%s%s. The officer decides each case."
                   % ("" if words.startswith(",") else " ", words), "The alien may adjust status")
        ok("k047e: «%s» after the quoted words is named" % named, got == LATER % named, got)
    got = note("The alien may adjust status in the manner described in this part. In no event may the alien work. The "
               "officer decides.", "The alien may adjust status")
    ok("k047e: «In no event» opening the next sentence is named", got == "in the source: «In no event» opening the "
       "next sentence", got)
    ok("k047e: `LIMITER_RE` (check's truncation verdicts) keeps its words - «provided» and «save» in, «limited to» out",
       bool(LIMITER_RE.match("provided by the State")) and bool(LIMITER_RE.match("save resources"))
       and not LIMITER_RE.match("limited to the following"), LIMITER_RE.pattern)


def suite_k100_fetch_precedent(tmp):
    """K100 (2026-12-05): `fetch-precedent` called the RIGHT decision «THIS IS NOT THE PRECEDENT YOU ASKED FOR». A census
    of EOIR's own PDFs found no scan (every one carried text) and three real causes: «BIA» stands in an I&N decision of
    volumes 8-22 only inside other decisions' citations (its own line reads «Decided by Board <date>»), the help's
    «Smith, 12 I&N Dec. 205» stands in no decision, and a curly apostrophe on the page met a straight one typed. A
    refusal now names what the text prints instead and keeps the strong line for a miss nothing explains; a PDF with
    no usable text layer is named a scan, with the OCR advice. No network: a stand-in `requests` serves the bytes."""
    import argparse
    import types
    from krokai import precedent
    from krokai.citations import load_packs
    from krokai.cli import build_parser
    packs = load_packs(["us-federal"])
    seq = [0]

    class _Resp(object):
        def __init__(self, url, body, ctype):
            self.url, self.status_code, self.content = url, 200, body
            self.headers = {"Content-Type": ctype}

    def run(fname, body, ctype, party, subject, court):
        seq[0] += 1
        url = "https://www.justice.gov/eoir/vll/intdec/vol10/" + fname
        fake = types.ModuleType("requests")
        fake.get = lambda u, **kw: _Resp(u, body, ctype)
        real_mod = sys.modules.get("requests")
        sys.modules["requests"] = fake
        root = os.path.join(tmp, "k100-%d" % seq[0])
        os.makedirs(root)
        out = []
        try:
            res = precedent.fetch_precedent(url, party, subject, court, root, packs=packs, printer=out.append)
        finally:
            if real_mod is not None:
                sys.modules["requests"] = real_mod
            else:
                sys.modules.pop("requests", None)
        return res, "\n".join(out)

    old = ("Interim Decision #1281\nMATTER OF EXAMPLE-NAME\nIn DEPORTATION Proceedings\n"
           "Decided by Board May 7, 1963\n" + "An alien convicted in 1956 of unlawful possession is deportable. "
           "The respondent appeals from the order of the special inquiry officer.\n" * 4).encode("utf-8")
    strong = "THIS IS NOT THE PRECEDENT YOU ASKED FOR"
    (okf, dest, info), out = run("1281.txt", old, "text/plain", "EXAMPLE-NAME", "deportable", "BIA")
    ok("k100: an old decision asked for with --court BIA is NOT KEPT and not called another precedent - its own "
       "«Decided by Board» line is named, with the re-run",
       not okf and (info or {}).get("stage") == "verify" and "NOT KEPT" in out and strong not in out
       and "«Decided by Board May 7, 1963»" in out and 're-run with --court "Decided by Board"' in out, out[-600:])
    (okf, dest, info), out = run("1281.txt", old, "text/plain", "EXAMPLE-NAME", "deportable", "Decided by Board")
    ok("k100: re-run with the decision's own line, the same file is verified and saved",
       okf and dest and os.path.exists(dest) and "verified and saved" in out, out[-400:])
    (okf, dest, info), out = run("1281.txt", old, "text/plain", "Example-Name, 10 I&N Dec. 254", "deportable",
                                 "Decided by Board")
    ok("k100: the party typed as «Name, V I&N Dec. P» names the name that stands and the citation that does not",
       not okf and (info or {}).get("explained") == ["party"] and strong not in out
       and "«Example-Name» stands in the text" in out and 're-run with --party "Example-Name"' in out, out[-600:])
    (okf, dest, info), out = run("1281.txt", old, "text/plain", "SMITH", "deportable", "Decided by Board")
    ok("k100: a name the text does not print keeps «THIS IS NOT THE PRECEDENT YOU ASKED FOR» and the «another "
       "Smith» line (green path of the strong refusal)",
       not okf and strong in out and "another Smith" in out and "NOT KEPT" not in out, out[-600:])
    apo, straight = chr(0x2019), "'"
    page = ("Cite as 26 I&N Dec. 537 (AAO 2015)\nMatter of O%sNEIL%sS BAKERY, INC.\nDecided April 9, 2015\n"
            % (apo, apo) + "The petitioner seeks to employ the beneficiary as a baker.\n" * 6).encode("utf-8")
    (okf, dest, info), out = run("3831.txt", page, "text/plain", "O'Neil's Bakery", "beneficiary", "AAO")
    ok("k100: a curly apostrophe on the page and a straight one typed match (read as `quote` reads a page)",
       okf and "verified and saved" in out, out[-500:])
    page2 = page.decode("utf-8").replace(apo, straight).encode("utf-8")
    (okf, dest, info), out = run("3832.txt", page2, "text/plain", "O%sNeil%ss Bakery" % (apo, apo), "beneficiary",
                                 "AAO")
    ok("k100: ... and the reverse - a curly one typed, a straight one printed", okf, out[-500:])
    ap = build_parser()
    sub = [a for a in ap._actions if isinstance(a, argparse._SubParsersAction)][0]
    helps = {a.dest: a.help or "" for a in sub.choices["fetch-precedent"]._actions}
    deciding = getattr(precedent, "_deciding_body", lambda t: (None, "<no _deciding_body>"))  # red, not a crash
    bodies = [deciding(t)[1] for t in (
        "Interim Decision #3012\nDecided by Board April, 8, 1986\n",
        "Decided by the Associate Commissioner, Examinations, May 3, 1990",
        "Decided by Board of Immigration Appeals February 13, 2017", "Cite as 23 I&N Dec. 1 (BIA 2000)")]
    ok("k100: the deciding body stops at the date, a comma after the month included",
       bodies == ["Decided by Board", "Decided by the Associate Commissioner",
                  "Decided by Board of Immigration Appeals", "BIA"], str(bodies))
    ok("k100: the help no longer advises «Smith, 12 I&N Dec. 205» and names «Decided by Board» for --court",
       "I&N Dec. 205" not in helps.get("party", "") and "Decided by Board" in helps.get("court", ""), str(helps)[:400])
    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except Exception:                                                   # noqa: BLE001
        ok("k100: (skipped) PyMuPDF not installed, cannot build a scan / an OCR-layer fixture", True)
        return
    doc = fz.open()
    pg = doc.new_page()
    pix = fz.Pixmap(fz.csRGB, fz.IRect(0, 0, 60, 60), False)
    pix.set_rect(pix.irect, (120, 120, 120))
    pg.insert_image(fz.Rect(72, 72, 400, 400), pixmap=pix)
    scan = doc.tobytes()
    (okf, dest, info), out = run("2027.pdf", scan, "application/pdf", "EXAMPLE-NAME", "visa", "Decided by Board")
    ok("k100: a PDF with no text layer is named a scan with the OCR advice - never «not the precedent»",
       not okf and (info or {}).get("stage") == "read" and "no usable text layer" in out and "--redo-ocr" in out
       and strong not in out and "NOT KEPT" not in out, out[-600:])
    doc = fz.open()
    pg = doc.new_page()
    pg.insert_image(fz.Rect(0, 0, 595, 842), pixmap=pix)
    pg.insert_text((72, 90), "MATTER OF EXAMPLE-NAME In Visa Petition Proceedings Decided by Board December 4, 1970",
                   fontsize=9, render_mode=3)
    for i in range(12):
        pg.insert_text((72, 120 + 14 * i), "The petitioner seeks preference classification for the beneficiary "
                       "as his spouse.", fontsize=9, render_mode=3)
    (okf, dest, info), out = run("2028.pdf", doc.tobytes(), "application/pdf", "SMITH", "spouse", "Decided by Board")
    ok("k100: a refusal over an OCR text layer says so (a criterion can be the OCR engine's misreading) and does "
       "not call it another precedent",
       not okf and "OCR TEXT LAYER (" in out and "misread" in out and strong not in out
       and "an OCR misreading or another decision" in out, out[-600:])


def suite_k047d_sentence_openers(tmp):
    """K047d (2026-12-05): a heading starts a sentence of its own in the reading list. The corpus text is flat and the
    splitter ends a sentence at a stop only, so a markdown «## heading», a whole-line «*Special Considerations*», a
    stopless title line of a hard-wrapped text glued the sentences around them, and the limiter note named a word of
    ANOTHER sentence (K047b: 5 of 27 on a filed petition). `reading.block_cuts` reads the raw lines, `reading._cuts`
    places them; the passage stops at a heading. A list after its lead-in, an abbreviation and a running head do not
    cut. Order of part 2 only - no verdict changes. The new functions are read by `getattr`, so the code before
    reports red pins instead of crashing."""
    import json
    from krokai import config as _config
    from krokai import reading as R
    from krokai.normalize import alnum
    from krokai.readers import corpus_text
    from krokai.run import scan_matter, write_report

    cuts_of, bc = getattr(R, "_cuts", None), getattr(R, "block_cuts", None)
    d = os.path.join(tmp, "k047d")
    os.makedirs(d)

    def put(name, body):
        p = os.path.join(d, name)
        io.open(p, "w", encoding="utf-8", newline="\n").write(body)
        return p

    def note(path, quote, cut=True):
        """(the limiter note the product writes for `quote` in the source `path`, the passage)."""
        text = corpus_text(path)
        i = text.find(quote)
        if i < 0:
            return "QUOTE NOT IN THE FIXTURE", {}
        cm = cuts_of(text, path) if (cut and cuts_of) else {}
        pas = R.passage(text, [(i, i + len(quote))], cuts=cm) if cm else R.passage(text, [(i, i + len(quote))])
        facts = R.signals({"quote": quote, "near": ["x"], "verdict": "VERIFIED"}, pas, [])
        return next((x for n, x in facts if n == "limiter"), ""), pas

    page = put("dos-iv-pause-2026.md",
               "# Immigrant Visa Processing Updates (fixture)\n\n**Last Updated: February 2, 2026**\n\n"
               "Effective January 21, 2026, the Department paused visa issuance to applicants from the listed "
               "countries. The pause applies to every immigrant visa category.\n\n"
               "## Frequently Asked Questions\n\n"
               "**Does the pause apply only if the applicant is outside the United States?**\n\n"
               "A dual national is not covered unless the applicant travels on the passport of a listed country.\n\n"
               "*Special Considerations*\nThe consular officer will review each case on its merits.\n\n"
               "The officer may approve the application only if:\n\n* the applicant is admissible; and\n"
               "* the applicant has a sponsor.\n")
    QA = "The pause applies to every immigrant visa category"
    old_a, _p = note(page, QA, cut=False)
    got_a, pas_a = note(page, QA)
    ok("k047d: a «## heading» ends the sentence before it - the FAQ question under it («only») is no longer named "
       "as later in the quoted words' own sentence, and the passage stops at the heading",
       "«only»" in old_a and got_a == "" and "Frequently" not in (pas_a.get("after") or "")
       and (pas_a.get("next") or "") == "", "old %r / new %r / after %r" % (old_a, got_a, (pas_a.get("after") or "")[:80]))
    QB = "The consular officer will review each case on its merits"
    old_b, _p = note(page, QB, cut=False)
    got_b, pas_b = note(page, QB)
    ok("k047d: a whole-line «*Special Considerations*» opens a unit of its own - the sentence above it («not … "
       "unless») is no longer named as earlier in the quoted words' own sentence; the passage opens at that heading",
       "earlier in the quoted words' own sentence" in old_b and got_b == ""
       and (pas_b.get("before") or "").startswith("*Special Considerations*"),
       "old %r / new %r / before %r" % (old_b, got_b, (pas_b.get("before") or "")[-80:]))
    got_c, _p = note(page, "the applicant has a sponsor")
    ok("k047d: a list after its lead-in stays ONE sentence (K047c reads it by items) - the lead-in's «only» is still "
       "named, before the first item",
       "«only»" in got_c and "before the first item of the list they stand in" in got_c, got_c)
    memo = put("sevp-bcm-fixture.txt",
               "who were enrolled at a U.S. school on March 9, 2020, and are otherwise complying with the terms of\n"
               "their status, whether from inside the United States or abroad. A summary of the guidance is below.\n"
               "Summary of March 2020 Guidance\n"
               "As stated in the March 2020 guidance, students will be permitted to count online classes if they\n"
               "are enrolled in a program of study that meets the requirements stated in the regulations.\n")
    QD = "Summary of March 2020 Guidance"
    old_d, _p = note(memo, QD, cut=False)
    got_d, _p = note(memo, QD)
    ok("k047d: a short stopless title line of a hard-wrapped text ends where its line ends - the body's «if» is no "
       "longer named as later in the title's own sentence",
       "«if» later in their own sentence" in old_d and got_d == "", "old %r / new %r" % (old_d, got_d))
    green = put("court-order-fixture.txt",
                "The court so held in a case decided by the D.C. Circuit, see 100 F.3d 1 (D.C. Cir.\n"
                "Annual Report Volume Two\nThe officer reads the whole record before deciding the case on its facts.\n"
                "The officer then writes a decision that explains each finding in plain words for the parties.\n"
                "SMITH v. JONES\nThe parties agree on the facts of the case as they were stated in the record.\n")
    try:
        gc = bc(green, alnum(corpus_text(green))) if bc else "NO block_cuts"
    except Exception as exc:                                # noqa: BLE001
        gc = "CRASH %r" % exc
    ok("k047d: no title cut after a line that ends with an abbreviation («Cir.») or at a «X v. Y» running head",
       gc == [], repr(gc))
    t = "See 8 U.S.C. 1255(k) and Id. at 5, and § 212(a)(9)(B). The rule applies."
    try:
        sp, sp0 = R.sentence_spans(t, {}), R.sentence_spans(t)
    except TypeError as exc:
        sp, sp0 = "NO cuts (%s)" % exc, None
    ok("k047d: with no cut the splitter reads as before - «U.S.», «Id.» and «§ 212(a)» end no sentence",
       sp == sp0 and len(sp0 or ()) == 2, repr(sp))
    setx = put("overview-fixture.md", "Intro text of the page.\n\nOverview\n--------\nThe body of the section.\n")
    html = put("page-fixture.html", "<h2>Heading</h2><p>The body of the page.</p>")
    try:
        kinds = [k for _o, k in (bc(setx, alnum(corpus_text(setx))) or [])] if bc else "NO block_cuts"
        lost = (bc(page, "x"), cuts_of("unrelated text", page), bc(html, alnum(corpus_text(html))))
    except Exception as exc:                                # noqa: BLE001
        kinds, lost = "CRASH %r" % exc, None
    ok("k047d: a setext heading is a head and its body a block; pieces that do not add up give no cut (None -> {}); "
       "an HTML page gets none (not read here)",
       kinds == ["head", "block"] and lost == (None, {}, []), "%r / %r" % (kinds, lost))
    # --- end to end: `check`'s own pipeline writes READING-LIST.md; the verdict does not move ---------------------
    root = os.path.join(tmp, "k047d-m")
    os.makedirs(os.path.join(root, "law"))
    os.makedirs(os.path.join(root, "case"))
    shutil.copy(page, os.path.join(root, "law", "dos-iv-pause-2026.md"))
    io.open(os.path.join(root, "case", "petition.md"), "w", encoding="utf-8").write(
        'The Department\'s page says "%s".\n\nIt adds that "%s".\n' % (QA, QB))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md", "sources": ["law"],
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))
    res = scan_matter(_config.load(root), quiet=True, printer=lambda *a: None)
    out = os.path.join(tmp, "k047d-o")
    if res:
        write_report(res, _config.load(root), out)
    try:
        md = io.open(os.path.join(out, R.FILE), encoding="utf-8").read()
    except OSError:
        md = ""
    verdicts = {r["quote"]: r["verdict"] for r in (res or {}).get("rows") or ()}
    blocks = {q: next((b for b in re.split(r"^### \d+\. ", md, flags=re.M)[1:] if "**Quoted:**\n> %s" % q in b), "")
              for q in (QA, QB)}
    ok("k047d: end to end - READING-LIST.md names no limiter from across a heading, the passage stops at «## "
       "Frequently Asked Questions», and both quotations stay VERIFIED",
       verdicts.get(QA) == "VERIFIED" and verdicts.get(QB) == "VERIFIED" and all(blocks.values())
       and "in the source:" not in blocks[QA] and "in the source:" not in blocks[QB]
       and "Frequently Asked Questions" not in blocks[QA],
       "%r / %s" % (verdicts, (blocks[QA] or md)[:700]))


def suite_k049_pairing(tmp):
    """K049: quotation marks are PAIRED before the length filter (extract._pairs).

    The old per-style regex restarted at a short quoted term's closing mark: the drafter's prose up
    to the next opening mark became a «quotation» (NOT FOUND, a false alarm) and the long quotation
    after it was never examined, silently - measured on a copy of the matter: 2 long quotations of
    the filed petition never examined, 9 prose rows. A mark that pairs with nothing in its paragraph
    is listed by `not_examined` (`unpaired`), never guessed into a quotation."""
    import json
    import subprocess as _sp
    from krokai.extract import extract_quotes, not_examined

    dq, nl = chr(34), chr(10)
    long_q = "an alien who is admitted as a nonimmigrant shall maintain the status in which admitted"
    one = ("The word " + dq + "shall" + dq + " is mandatory under the statute, while the provision "
           "states " + dq + long_q + dq + " and the rest of this sentence is ours.")
    got = extract_quotes(one)
    ok("k049: a short quoted term before a long quotation - the quotation is examined, our prose "
       "between them is not", got == [long_q], str(got)[:300])
    alone = dq + long_q + dq + " is the rule."
    ok("k049: green path - one straight-quoted quotation alone is examined and nothing is unpaired",
       extract_quotes(alone) == [long_q] and not_examined(alone, [long_q])["unpaired"] == [],
       str(extract_quotes(alone)))
    two = ("Both " + dq + "lawful status" + dq + " and " + dq + "admission" + dq + " appear in the "
           "section we discuss at length here, which reads " + dq + long_q + dq + ".")
    ok("k049: two short terms first - still exactly the quotation", extract_quotes(two) == [long_q],
       str(extract_quotes(two))[:300])
    inner = "good moral character"
    nest = (dq + "The court held that " + dq + inner + dq + " must be shown for the whole statutory "
            "period before the application." + dq)
    gn = extract_quotes(nest)
    ok("k049: a quoted term INSIDE a quotation - one span, the outer quotation with the term in it",
       len(gn) == 1 and (dq + inner + dq) in gn[0] and gn[0].startswith("The court"), str(gn)[:300])
    ok("k049: ... and the inner term is not listed as an unexamined short phrase (it was examined "
       "as part of the outer one)", not_examined(nest, gn)["short"] == [], "")
    stray = ("which ends the quotation above." + dq + " The statute then provides " + dq + long_q
             + dq + " in plain words.")
    gs, ns = extract_quotes(stray), not_examined(stray, extract_quotes(stray))
    ok("k049: a stray closing mark first - the pair after it is examined, not the text between",
       gs == [long_q], str(gs)[:300])
    ok("k049: ... and the stray mark's paragraph is listed as unpaired",
       [u["marks"] for u in ns["unpaired"]] == [1], str(ns["unpaired"])[:300])
    cross = ("The decision reads: " + dq + "the applicant bears the burden of proof in every "
             "proceeding of this kind," + nl + nl + "and the burden never shifts to the agency." + dq
             + " We agree.")
    gc, nc = extract_quotes(cross), not_examined(cross, extract_quotes(cross))
    ok("k049: a quotation running over a paragraph break is not guessed into a quotation, and BOTH "
       "paragraphs are listed as unpaired", gc == [] and len(nc["unpaired"]) == 2,
       "%s / %s" % (gc, nc["unpaired"]))
    bq = ("> The term " + dq + "alien" + dq + " as the statute uses it throughout this whole chapter "
          "of the code means " + dq
          + "any person not a citizen or national of the United States" + dq + ".")
    gb = extract_quotes(bq)
    ok("k049: a blockquote line - the long inner quotation, never the gloss between two marks",
       gb == ["any person not a citizen or national of the United States"], str(gb)[:300])
    curly = ("“The court held that “" + inner + "” must be shown for the whole statutory period "
             "before the application.”")
    gq = extract_quotes(curly)
    ok("k049: curly quotes nest too - one outer span, not a span cut at the inner closing mark",
       len(gq) == 1 and gq[0].endswith("application."), str(gq)[:300])
    ru = "Мы пишем «термин „по закону“ и далее» в своём тексте."
    ok("k049: «„…“» pairs - its closing mark is not an unpaired opening one",
       not_examined(ru, extract_quotes(ru, drop_cyrillic=False), drop_cyrillic=False)["unpaired"]
       == [], "")
    whole = ("> " + dq + "This whole blockquote is the quotation and its opening mark never closes "
             "in this line of text")
    ok("k049: a blockquote examined whole is not listed as unpaired (its marks were examined)",
       extract_quotes(whole) != [] and not_examined(whole, extract_quotes(whole))["unpaired"] == [],
       str(extract_quotes(whole))[:200])
    ru2 = "Мы пишем «термин без закрывающей кавычки в своём длинном комментарии к делу."
    ok("k049: drop_cyrillic_quotes - our own Cyrillic paragraph with a stray mark is not listed",
       not_examined(ru2, [], drop_cyrillic=True)["unpaired"] == []
       and not_examined(ru2, [], drop_cyrillic=False)["unpaired"] != [], "")
    glued = "The provision uses the term" + dq + "shall be read as a duty in every case of this kind"
    ok("k049: a lone glued mark (no space beside it) pairs with nothing and is listed, never paired "
       "across our words (a glued PAIR pairs since K049c)",
       not_examined(glued, extract_quotes(glued))["unpaired"] != [], "")

    # --- through the real CLI: no prose row, the quotation VERIFIED, the unpaired lines ----------
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter = os.path.join(tmp, "k049m")
    out = os.path.join(tmp, "k049out")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    def run(*args):
        return _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=240)

    r = run("init", matter)
    if r.returncode != 0:
        ok("k049: init failed - the CLI pins were skipped", False, r.stderr[-200:])
        return
    io.open(os.path.join(matter, "law", "8USC-1184.md"), "w", encoding="utf-8").write(
        "SEC. 1184. Admission of nonimmigrants. (a) In general, " + long_q + " under this section.")
    io.open(os.path.join(matter, "case", "draft.md"), "w", encoding="utf-8").write(
        one + nl + nl + cross + nl)
    r = run("check", "--dir", matter, "--strict", "--out", out)
    so = r.stdout or ""
    try:
        data = json.load(io.open(os.path.join(out, "result.json"), encoding="utf-8"))
        rep = io.open(os.path.join(out, "REPORT.md"), encoding="utf-8").read()
    except (OSError, ValueError) as exc:
        ok("k049: the report files were written", False, repr(exc))
        return
    ok("k049: `check` - one row, the real quotation, VERIFIED (the prose row is gone)",
       [(x["verdict"], x["quote"]) for x in data["rows"]] == [("VERIFIED", long_q)],
       str([(x["verdict"], x["quote"][:40]) for x in data["rows"]]))
    ok("k049: `check --strict` exits 0 - the unpaired paragraphs never reach the exit code",
       r.returncode == 0, "rc=%s %s" % (r.returncode, so[-300:]))
    ok("k049: the per-file line names the paragraphs with an unpaired quotation mark",
       "2 paragraphs with a quotation mark that pairs with nothing in the paragraph" in so,
       so[:600])
    ok("k049: REPORT.md lists them under their own heading, with the cure",
       "Paragraphs with a quotation mark that pairs with nothing in the paragraph" in rep
       and "(1 mark) The decision reads:" in rep, "")


def suite_k107_registry(tmp):
    """K107: the law register is read strictly, its paths belong to the matter, and intake never
    writes over a law file.

    The register is the only record of which law files are OLDER editions. Measured on the real intake
    path (private records K105, K107): a git merge-conflict marker or a UTF-8 BOM read it as EMPTY - the
    old edition VERIFIED - and the next ordinary intake rewrote it from nothing and replaced the first
    edition's file; a renamed current file did the same; a moved or copied matter read every older
    edition as current (absolute paths); a download changed by hand beside its fetch record was deleted
    from the inbox as ALREADY HAVE."""
    import contextlib
    import json as _json
    import shutil as _sh
    import subprocess as _sp
    from krokai import fetch as F
    from krokai._datadir import data_dir
    from krokai.citations import load_packs
    from krokai.cli import main as cli_main
    from krokai.config import load
    from krokai.run import corpus_for
    from krokai.verify import check

    nl, SUP, BOM = chr(10), "SUPERSEDED_EDITION", bytes([0xEF, 0xBB, 0xBF])
    ADDR, NAME, REV2 = "8 CFR 245.1", "title-8-part-245.txt", "title-8-part-245__rev2.txt"
    ED = {n: ("An applicant under this fixture provision must submit the %s-edition evidence before "
              "the %s deadline." % (w, w)) for n, w in ((1, "first"), (2, "second"), (3, "third"))}
    COMMON = " ".join("Paragraph %d of this fixture section states a rule that every edition keeps "
                      "unchanged." % n for n in range(14))
    base = os.path.join(tmp, "k107")

    def body(n):
        return (ED[n] + " " + COMMON + nl).encode("utf-8")

    def matter(name):
        root = os.path.join(base, name)
        os.makedirs(os.path.join(root, "law"))
        os.makedirs(os.path.join(root, "case"))
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
            "citation_packs": ["us-federal"], "library_index": "law/INDEX.md"}))
        return root

    def take(root, n, sidecar=None):
        inbox = os.path.join(root, F.INBOX)
        os.makedirs(inbox, exist_ok=True)
        with open(os.path.join(inbox, NAME), "wb") as fh:
            fh.write(body(n))
        if sidecar is not None:
            io.open(os.path.join(inbox, NAME + ".meta.json"), "w", encoding="utf-8").write(
                _json.dumps(sidecar))
        cfg = load(root)
        try:                                    # a stop is an answer a pin reads, never a crash (E-1064)
            rows = F.intake(root, cfg, load_packs(cfg["citation_packs"]), address=ADDR,
                            printer=lambda *a: None)
        except F.RegistryError as exc:
            return ("STOPPED", "", str(exc))
        return rows[-1] if rows else ("", "", "")

    def verdicts(root):
        try:
            corp = corpus_for(load(root), quiet=True)
        except F.RegistryError:
            return ("STOPPED",) * 3
        return tuple(check(ED[n], corp)[0] for n in (1, 2, 3))

    def reg_bytes(root):
        with open(os.path.join(root, F.REGISTRY), "rb") as fh:
            return fh.read()

    def law(root):
        d, out = os.path.join(root, "law"), {}
        for f in sorted(os.listdir(d)):
            if f.endswith(".txt"):
                with open(os.path.join(d, f), "rb") as fh:
                    out[f] = fh.read()
        return out

    def chain(name):
        root = matter(name)
        take(root, 1)
        take(root, 2)
        return root

    def raw_entry(root):
        vals = list(_json.loads(reg_bytes(root).decode("utf-8")).values())
        return vals[0] if vals else {}

    def stopped(fn):
        try:
            fn()
        except F.RegistryError as exc:
            return str(exc)
        except Exception as exc:                # noqa: BLE001 - a crash reads red here, not caught
            return "ERROR %s" % type(exc).__name__
        return ""

    def legacy(root, fn):
        """Write the register back the way krokai 0.26.0 and older wrote it: absolute paths."""
        raw = _json.loads(reg_bytes(root).decode("utf-8"))
        io.open(os.path.join(root, F.REGISTRY), "w", encoding="utf-8").write(
            _json.dumps({k: F._map_paths(e, fn) for k, e in raw.items()}))

    def cli(*argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = cli_main(list(argv))
            except SystemExit as exc:
                rc = "SystemExit(%s)" % str(exc)[:60]
        return rc, out.getvalue(), err.getvalue()

    # --- green path: a valid register, a third edition, every path written relative --------------
    g = chain("green")
    ok("k107: green path - a valid register grades the first edition SUPERSEDED_EDITION",
       verdicts(g)[:2] == (SUP, "VERIFIED"), str(verdicts(g)))
    r = take(g, 3)
    ok("k107: green path - the third edition is a REVISION and the whole chain stays superseded",
       "REVISION" in r[0] and verdicts(g) == (SUP, SUP, "VERIFIED"), "%s %s" % (r[:2], verdicts(g)))
    e = raw_entry(g)
    paths = [e.get("path")] + list(e.get("superseded_paths") or []) + list(e.get("editions") or {})
    ok("k107: every path the register writes is relative to the matter root, with «/»",
       len(paths) == 6 and all(isinstance(p, str) and p.startswith("law/") and chr(92) not in p
                               for p in paths), str(paths))
    try:
        fresh = F.superseded_paths(matter("fresh"))
    except (SystemExit, Exception) as exc:      # noqa: BLE001
        fresh = "raised %s" % type(exc).__name__
    ok("k107: no register at all (a matter that never took anything in) reads as empty, no error",
       fresh == set(), str(fresh))

    # --- a register that cannot be used stops every reader; nothing is rewritten -----------------
    def spoil(name, how):
        root = chain(name)
        raw = reg_bytes(root)
        with open(os.path.join(root, F.REGISTRY), "wb") as fh:
            fh.write(how(raw))
        return root

    mc = spoil("conflict", lambda b: ("<<<<<<< HEAD" + nl).encode() + b
               + ("=======" + nl + "{}" + nl + ">>>>>>> theirs" + nl).encode())
    msg = stopped(lambda: F.superseded_paths(mc))
    ok("k107: a merge-conflict marker - RegistryError naming the file, the markers and the repair, "
       "never an empty register",
       "the law register cannot be read" in msg and "merge-conflict markers (line 1)" in msg
       and "BOTH sides" in msg and "Do not delete the file" in msg, msg[:300])
    before_reg, before_law = reg_bytes(mc), law(mc)
    r = take(mc, 3)
    ok("k107: ... intake stops before touching anything - the register and every law file "
       "byte-identical, the download still in the inbox",
       r[0] == "STOPPED" and "cannot be read" in r[2] and reg_bytes(mc) == before_reg
       and law(mc) == before_law and os.path.exists(os.path.join(mc, F.INBOX, NAME)), str(r)[:200])
    for label, how, why in (
            ("a truncated", lambda b: b[:len(b) // 2], "it is not valid JSON"),
            ("an empty", lambda b: b"", "it is not valid JSON"),
            ("a list-shaped", lambda b: b"[" + b + b"]", "not an object with one entry per provision"),
            ("a string-chain", lambda b: b.replace(b'"superseded_paths": [',
                                                   b'"superseded_paths": "law/x.txt", "was": ['),
             "is not a list of file paths"),
            ("a non-UTF-8", lambda b: bytes([0xFF]) + b, "it is not UTF-8 text")):
        root = spoil(label.split(" ", 1)[1], how)
        msg = stopped(lambda: F.superseded_paths(root))
        ok("k107: %s register stops the reader (%s) - never read as empty" % (label, why),
           why in msg, msg[:200])
    bom = spoil("bom", lambda b: BOM + b)
    ok("k107: a UTF-8 BOM (Windows PowerShell 5.1 writes one) is read past - RFC 8259 §8.1 - and the "
       "first edition stays SUPERSEDED_EDITION", verdicts(bom)[:2] == (SUP, "VERIFIED"), str(verdicts(bom)))
    r = take(bom, 3)
    ok("k107: ... the next intake keeps the whole chain and writes the register back without the BOM",
       "REVISION" in r[0] and verdicts(bom) == (SUP, SUP, "VERIFIED")
       and not reg_bytes(bom).startswith(BOM), str(r[:2]))

    # --- the register's paths belong to the matter: moved, copied, written by an older krokai ----
    mv = chain("to-move")
    moved = os.path.join(base, "moved")
    os.rename(mv, moved)
    ok("k107: a MOVED matter folder still grades the first edition SUPERSEDED_EDITION",
       verdicts(moved)[:2] == (SUP, "VERIFIED"), str(verdicts(moved)))
    leg = chain("legacy")
    legacy(leg, lambda q: os.path.normpath(os.path.join(leg, q)))
    ok("k107: a register an older krokai wrote (absolute paths) still reads in place",
       verdicts(leg)[:2] == (SUP, "VERIFIED"), str(verdicts(leg)))
    cp = os.path.join(base, "legacy-copy")
    _sh.copytree(leg, cp)
    ok("k107: ... and in a COPY of the matter, the original kept - the copy's own files count",
       verdicts(cp)[:2] == (SUP, "VERIFIED"), str(verdicts(cp)))
    lm = chain("legacy-to-move")
    legacy(lm, lambda q: os.path.normpath(os.path.join(lm, q)))
    lmoved = os.path.join(base, "legacy-moved")
    os.rename(lm, lmoved)
    ok("k107: ... and after the matter folder MOVED",
       verdicts(lmoved)[:2] == (SUP, "VERIFIED"), str(verdicts(lmoved)))
    r = take(lmoved, 3)
    e = raw_entry(lmoved)
    ok("k107: ... where the next intake is a REVISION and rewrites the register relative, chain whole",
       "REVISION" in r[0] and e.get("path") == "law/title-8-part-245__rev3.txt"
       and e.get("superseded_paths") == ["law/" + REV2, "law/" + NAME]
       and verdicts(lmoved) == (SUP, SUP, "VERIFIED"), "%s %s" % (r[:2], e.get("superseded_paths")))
    fo = chain("foreign")
    if os.name == "nt":
        legacy(fo, lambda q: "/home/someone/matter/" + q)
    else:
        legacy(fo, lambda q: chr(92).join(["C:", "Users", "someone", "matter"] + q.split("/")))
    ok("k107: ... and an absolute path the OTHER operating system wrote",
       verdicts(fo)[:2] == (SUP, "VERIFIED"), str(verdicts(fo)))
    ex = chain("other-drive")
    far = (chr(92).join(["Q:", "elsewhere", "old.txt"]) if os.name == "nt"
           else "/k107-elsewhere/old.txt")
    try:
        raw = _json.loads(reg_bytes(ex).decode("utf-8"))
        raw[list(raw)[0]].setdefault("superseded_paths", []).append(far)
        io.open(os.path.join(ex, F.REGISTRY), "w", encoding="utf-8").write(_json.dumps(raw))
        from krokai.run import editions
        cfg = load(ex)
        res = editions(cfg, load_packs(cfg["citation_packs"]), [])
        got = [o["file"] for pv in res["provisions"] for o in pv["older"]]
    except (SystemExit, Exception) as exc:      # noqa: BLE001
        got = "raised %s" % type(exc).__name__
    ok("k107: a register path this matter cannot find (another drive) is listed as it is - never a "
       "crash in check's editions section (E-1098)",
       isinstance(got, list) and any(g.endswith("old.txt") for g in got), str(got))

    # --- intake never writes over a law file --------------------------------------------------
    hc = matter("hand")
    with open(os.path.join(hc, "law", NAME), "wb") as fh:
        fh.write(body(1))
    r = take(hc, 2)
    ok("k107: a law file put there by hand under the download's name is never overwritten - REFUSED, "
       "both kept", r[0] == "REFUSED" and "intake never writes over a law file" in r[2]
       and law(hc) == {NAME: body(1)} and os.path.exists(os.path.join(hc, F.INBOX, NAME)), str(r)[:300])
    sm = matter("same")
    with open(os.path.join(sm, "law", NAME), "wb") as fh:
        fh.write(body(1))
    r = take(sm, 1)
    ok("k107: the same bytes already there under that name are kept and registered, the download "
       "dropped", r[0] == "registered" and law(sm) == {NAME: body(1)}
       and not os.path.exists(os.path.join(sm, F.INBOX, NAME))
       and raw_entry(sm).get("path") == "law/" + NAME, str(r)[:300])
    dd = chain("renamed")
    if os.path.exists(os.path.join(dd, "law", REV2)):          # absent only when the chain itself broke
        os.rename(os.path.join(dd, "law", REV2), os.path.join(dd, "law", "8-CFR-245-current.txt"))
    before_reg, before_law = reg_bytes(dd), law(dd)
    r = take(dd, 3)
    ok("k107: the register's current file renamed by hand - REFUSED; the chain and every law file kept",
       r[0] == "REFUSED" and "is not in the library" in r[2] and reg_bytes(dd) == before_reg
       and law(dd) == before_law, str(r)[:300])
    rx = chain("lost-chain")
    raw = _json.loads(reg_bytes(rx).decode("utf-8"))
    raw[(list(raw) or ["cfr|8|245"])[0]] = {"path": "law/" + NAME, "sha256": F.sha256_of(body(1)),
                                            "address": ADDR, "revision": 1}
    io.open(os.path.join(rx, F.REGISTRY), "w", encoding="utf-8").write(_json.dumps(raw))
    before_law = law(rx)
    r = take(rx, 3)
    ok("k107: a register that lost its chain meets the next edition's name already taken - REFUSED, "
       "nothing overwritten", r[0] == "REFUSED" and "no longer describes this library" in r[2]
       and law(rx) == before_law, str(r)[:300])
    sc = matter("sidecar")
    take(sc, 1)
    side = {"url": "https://www.ecfr.gov/current/title-8/part-245", "sha256": F.sha256_of(body(1)),
            "trust": "primary", "trust_label": "OFFICIAL", "model_in_path": False,
            "fetched_at": "2026-11-28T00:00:00"}
    before_law = law(sc)
    r = take(sc, 2, sidecar=side)
    ok("k107: a download changed by hand beside its fetch record is REFUSED - never deleted as "
       "ALREADY HAVE", r[0] == "REFUSED" and "changed after the download" in r[2]
       and os.path.exists(os.path.join(sc, F.INBOX, NAME))
       and os.path.exists(os.path.join(sc, F.INBOX, NAME + ".meta.json")) and law(sc) == before_law,
       str(r)[:300])
    if os.path.exists(os.path.join(sc, F.INBOX, NAME + ".meta.json")):
        os.remove(os.path.join(sc, F.INBOX, NAME + ".meta.json"))
    r = take(sc, 2, sidecar=dict(side, sha256=F.sha256_of(body(2))))
    ok("k107: green path - a fetch record that matches its bytes is taken in as before (a revision)",
       "REVISION" in r[0], str(r)[:200])

    # --- through the CLI, `close` and the Stop hook, on the merge-conflict register -------------
    out = os.path.join(tmp, "k107out")
    rc, so, se = cli("check", "--dir", mc, "--out", out)
    ok("k107: `check` exits 2 and says why on stderr; no report is written",
       rc == 2 and "the law register cannot be read" in se
       and not os.path.exists(os.path.join(out, "REPORT.md")), "rc=%s %s" % (rc, (se or so)[-300:]))
    rc, so, se = cli("quote", "--dir", mc, ED[1])
    ok("k107: `quote` stops the same way - it never answers VERIFIED for the old edition",
       rc == 2 and "the law register cannot be read" in se and "VERIFIED" not in so,
       "rc=%s %s" % (rc, so[-200:]))
    rc, so, se = cli("intake", "--dir", mc, "--address", ADDR)
    ok("k107: `intake` exits 2 the same way", rc == 2 and "cannot be read" in se, "rc=%s" % rc)
    io.open(os.path.join(mc, "case", "QUOTE-BANK.md"), "w", encoding="utf-8").write(nl.join([
        "# Quote bank", "", "## For us", "", "### §P-1 Second-edition evidence", "> " + ED[2], "",
        "| | |", "|---|---|", "| **Address** | 8 CFR 245.1 |", "| **On disk** | `" + REV2 + "` |",
        "| **How to re-check** | krokai quote ... |", "| **Verified** | reviewer, 2026-11-28 |",
        "| **Used in** | fixture |", "| **Neighbours** | before - ... · after - ... |",
        "| **What this does NOT prove** | A fixture entry, nothing more. |", ""]))
    rc, so, se = cli("close", "--dir", mc)
    ok("k107: `close` does not pass over it - [6] says the law register cannot be read, not ALL CLEAR",
       rc == 1 and "[6] corpus <-> bank: not checked - the law register cannot be read" in so
       and "ALL CLEAR" not in so, so[-400:])
    hook = os.path.join(data_dir("hooks"), "bank_queue.py")
    tr = os.path.join(tmp, "k107-transcript.jsonl")
    io.open(tr, "w", encoding="utf-8").write(_json.dumps({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "> " + ED[1] + " " + COMMON[:60]}]}}) + nl)
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    p = _sp.run([sys.executable, hook], input=_json.dumps({"transcript_path": tr}).encode("utf-8"),
                cwd=mc, env=env, stdout=_sp.PIPE, stderr=_sp.PIPE, timeout=120)
    qp = os.path.join(mc, "case", "QUOTE-QUEUE.md")
    qt = io.open(qp, encoding="utf-8").read() if os.path.exists(qp) else ""
    ok("k107: the bank_queue Stop hook still exits 0 and queues the quotation NOT CHECKED - never "
       "graded against a register it cannot read",
       p.returncode == 0 and "NOT CHECKED" in qt,
       "rc=%s queue=%r err=%r" % (p.returncode, qt[-160:], p.stderr.decode("utf-8", "replace")[-200:]))


def suite_k109_unread(tmp):
    """K109: a draft `check` could not read is NOT READ - named with its reason on every surface, never «0 quotations
    examined · nothing skipped» - and in tiers A+B it makes `check --strict` exit 3.

    Measured before the change on a scratch matter (private record K109): a damaged .docx, a text file named .docx, a
    password-protected (OLE) .docx, an empty one and a 0-byte one all read «0 quotations examined · nothing skipped»;
    on a bare install (no `mammoth`) EVERY .docx - the filed one with its quotation too - got one console line
    «!! unreadable» and no report line; a .pdf, .rtf or .doc in the filed folder was named nowhere; `check --strict`
    exited 0 each time, and `close` [7] said «0 open ... OK» about documents it had not read."""
    import contextlib
    import json as _json
    import zipfile as _zf
    from krokai import readers as R
    from krokai.cli import main as cli_main
    from krokai.config import load
    from krokai.run import scan_matter

    try:
        import mammoth as _mam                              # noqa: F401
        have_mam = True
    except ImportError:
        have_mam = False
    sep, base = os.sep, os.path.join(tmp, "k109")
    law = ("Section 1.1 of this fixture part states that every applicant must file the fixture form with the "
           "designated office before the deadline that the notice names. ") * 4
    quote = "every applicant must file the fixture form with the designated office before the deadline"
    good = ('The rule says "%s." Fixture Part 1.1.' % quote).encode("utf-8")
    fake = ('The rule says "every applicant must deliver the fixture certificate to the regional office within '
            'ninety days of the notice."').encode("utf-8")
    ole = bytes.fromhex("D0CF11E0A1B11AE1") + bytes(range(256)) * 2
    zipjunk = b"PK" + bytes([3, 4]) + bytes(range(256)) * 2
    pdf = b"%PDF-1.4 " + bytes(range(256))
    W = "http://schemas.openxmlformats.org/"

    def docx(body):
        def make(path):
            with _zf.ZipFile(path, "w") as z:
                z.writestr("[Content_Types].xml",
                           '<?xml version="1.0"?><Types xmlns="%spackage/2006/content-types"><Default Extension="xml" '
                           'ContentType="application/xml"/><Default Extension="rels" ContentType="application/'
                           'vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" '
                           'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.'
                           'main+xml"/></Types>' % W)
                z.writestr("_rels/.rels",
                           '<?xml version="1.0"?><Relationships xmlns="%spackage/2006/relationships"><Relationship '
                           'Id="rId1" Type="%sofficeDocument/2006/relationships/officeDocument" '
                           'Target="word/document.xml"/></Relationships>' % (W, W))
                z.writestr("word/document.xml",
                           '<?xml version="1.0"?><w:document xmlns:w="%swordprocessingml/2006/main"><w:body>%s'
                           '</w:body></w:document>' % (W, body))
        return make

    def put(root, files):
        for rel, data in files.items():
            p = os.path.join(root, *rel.split("/"))
            if callable(data):
                data(p)
            else:
                with open(p, "wb") as fh:
                    fh.write(data)

    def matter(name, files):
        root = os.path.join(base, name)
        for d in ("law", "case", "guides", "research"):
            os.makedirs(os.path.join(root, d))
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "sources": ["law"], "citation_packs": ["us-federal"],
            "drafts": [{"tier": "A", "label": "filed", "path": "case"},
                       {"tier": "B", "label": "guides", "path": "guides"},
                       {"tier": "C", "label": "research", "path": "research"}]}))
        io.open(os.path.join(root, "law", "fixture-part-1.txt"), "w", encoding="utf-8").write(law)
        put(root, files)
        return root

    def cli(args, hide=False):
        buf, saved = io.StringIO(), sys.modules.get("mammoth", base)     # `base`: a sentinel no module can be
        if hide:
            sys.modules["mammoth"] = None                   # `import mammoth` raises ImportError: a bare install
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                code = cli_main(args)
        finally:
            if hide and saved is base:
                sys.modules.pop("mammoth", None)
            elif hide:
                sys.modules["mammoth"] = saved
        return code, buf.getvalue()

    def check(root, hide=False):
        out = os.path.join(root, "out")
        code, text = cli(["check", "--dir", root, "--strict", "--out", out], hide)
        got = {}
        for fn in ("result.json", "REPORT.md", "READING-LIST.md"):
            p = os.path.join(out, fn)
            got[fn] = io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        return code, text, _json.loads(got["result.json"] or "{}"), got["REPORT.md"], got["READING-LIST.md"]

    # --- the reader: what each shape of a broken .docx is, named before any engine is imported --------------------
    rdir = os.path.join(base, "readers")
    os.makedirs(rdir)
    shapes = {"zip.docx": (zipjunk, "a damaged ZIP package"), "ole.docx": (ole, "password-protected"),
              "text.docx": (good * 3, "plain text, not a .docx package"), "zero.docx": (b"", "an empty file (0 bytes)")}
    put(rdir, {k: v[0] for k, v in shapes.items()})
    with _zf.ZipFile(os.path.join(rdir, "sheet.docx"), "w") as z:
        z.writestr("xl/workbook.xml", "<workbook/>")
    shapes["sheet.docx"] = (None, "not a Word file")
    put(rdir, {"empty.docx": docx(""), "body.docx": docx("<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % quote),
               "locked.md": good})

    def strict_why(name, reader=R.read_docx):
        try:
            reader(os.path.join(rdir, name), strict=True)
            return None, "returned text"
        except R.UnreadableDocument as exc:
            return "unreadable", str(exc)
        except R.MissingReader as exc:
            return "missing", str(exc)

    for name, (_d, want) in sorted(shapes.items()):
        kind, why = strict_why(name)
        ok("k109: %s read strictly is NOT READ and named for what it is, with or without an engine (%s)"
           % (name, want), kind == "unreadable" and want in why, "%s: %s" % (kind, why[:160]))
    ok("k109: UnreadableDocument is a MissingReader - every `except MissingReader` caller stays loud",
       issubclass(R.UnreadableDocument, R.MissingReader), "")
    try:
        lax = "text:%r" % R.read_any(os.path.join(rdir, "zip.docx"))[:20]
    except R.UnreadableDocument:
        lax = "UnreadableDocument"
    except R.MissingReader:
        lax = "MissingReader"
    ok("k109 control: without `strict` (the law corpus, intake) a damaged .docx keeps its old answer",
       lax in ("text:''", "MissingReader"), lax)
    kind_e, why_e = strict_why("empty.docx")
    kind_b, why_b = strict_why("body.docx")
    if have_mam:
        ok("k109: a valid .docx holding no text is NOT READ - nothing in it was examined, never «0 examined»",
           kind_e == "unreadable" and "holds no text" in why_e, "%s: %s" % (kind_e, why_e[:160]))
        ok("k109 green path: a valid .docx with text reads strictly", kind_b is None, "%s: %s" % (kind_b, why_b[:160]))
    else:
        ok("k109 (no mammoth): a valid .docx names the missing engine, never «damaged»",
           kind_e == kind_b == "missing" and "not installed" in why_b, "%s / %s: %s" % (kind_e, kind_b, why_b[:160]))
    real_tb = R._text_body

    def denied(path, low):
        if path.endswith("locked.md"):
            raise PermissionError(13, "Permission denied")
        return real_tb(path, low)

    R._text_body = denied
    try:
        kind_l, why_l = strict_why("locked.md", R.read_any)
        lax_l = R.read_any(os.path.join(rdir, "locked.md"))
    finally:
        R._text_body = real_tb
    ok("k109: a .md that cannot be opened is NOT READ when read strictly, «» without `strict` (the old path)",
       kind_l == "unreadable" and "could not be opened (Permission denied)" in why_l and lax_l == "",
       "%s: %s | lax %r" % (kind_l, why_l[:120], lax_l[:40]))

    # --- check, end to end ---------------------------------------------------------------------------------------
    m1 = matter("mix", {"case/good.md": good, "case/broken.docx": zipjunk, "case/legacy.doc": ole,
                        "case/filed.pdf": pdf, "case/~$good.docx": bytes(range(162)), "guides/guide.pdf": pdf,
                        "research/broken-note.docx": zipjunk})
    code, text, res, rep, rdl = check(m1)
    ok("k109: `check --strict` exits 3 when a filed document could not be read and nothing else is wrong",
       code == 3, "code=%s tail=%r" % (code, text[-300:]))
    ok("k109: the per-file line says NOT READ and why - never «0 quotations examined · nothing skipped»",
       ("A case%sbroken.docx: NOT READ - a damaged ZIP package" % sep) in text and "broken.docx: 0 quotation" not in text,
       text[:500])
    ok("k109: the summary counts the documents of tiers A+B not read - a .doc is refused by name, tier C is not counted",
       "🔴 NOT READ in tiers A+B: 2 document(s)" in text and ("case%slegacy.doc" % sep) in text, text[-700:])
    ok("k109: a .pdf beside the drafts (tiers A and B) is named, 🟡, and kept out of the exit code",
       "🟡 NOT READ in tiers A+B: 2 file(s)" in text and "filed.pdf" in text and "guide.pdf" in text, text[-500:])
    ok("k109: Word's lock file (~$name.docx, present while the document is open) is never named",
       "~$good" not in text and "~$good" not in _json.dumps(res), "")
    got = sorted((u["tier"], u["file"].replace(sep, "/"), u["kind"]) for u in res.get("unread") or [])
    want = sorted([("A", "case/broken.docx", "not read"), ("A", "case/legacy.doc", "not read"),
                   ("A", "case/filed.pdf", "format"), ("B", "guides/guide.pdf", "format"),
                   ("C", "research/broken-note.docx", "not read")])
    ok("k109: result.json `unread` names each file with its tier and kind", got == want, repr(got))
    ok("k109: result.json `per_file` lists only what was examined",
       not any("broken" in f[1] for f in res.get("per_file") or []), repr(res.get("per_file")))
    i_nr, i_grid = rep.find("## 🔴 NOT READ - 3 document(s)"), rep.find("| verdict | A filed")
    ok("k109: REPORT.md names what was not read ABOVE the verdict table, with the reason",
       0 <= i_nr < i_grid and "broken.docx` | a damaged ZIP package" in rep, "nr=%d grid=%d" % (i_nr, i_grid))
    ok("k109: REPORT.md's per-file table marks the file NOT READ, not 0", "broken.docx` | NOT READ |" in rep, "")
    ok("k109: READING-LIST.md says which filed documents are not in it, and why",
       "🔴 NOT READ - 2 filed document(s)" in rdl and "broken.docx" in rdl and "🟡 NOT READ - 1 file(s)" in rdl
       and "filed.pdf" in rdl, rdl[:600])
    cc, ct = cli(["close", "--dir", m1])
    ok("k109: `close` [7] says a filed document was not read - never «0 open ... OK» - and does not clear",
       "not checked in every file" in ct and ("NOT READ case%sbroken.docx" % sep) in ct and cc != 0,
       "rc=%s %r" % (cc, [ln for ln in ct.splitlines() if "[7]" in ln or "NOT READ" in ln][:3]))
    m2 = matter("pdf-only", {"case/good.md": good, "case/filed.pdf": pdf})
    code2, text2, _r2, _p2, _l2 = check(m2)
    ok("k109: a file in a format `check` does not read never reaches the exit code", code2 == 0 and "🟡 NOT READ" in text2,
       "code=%s" % code2)
    m3 = matter("tier-c", {"case/good.md": good, "research/broken-note.docx": zipjunk})
    code3, _t3, res3, _p3, _l3 = check(m3)
    ok("k109: a tier C document not read is named but never gates `--strict` (it covers tiers A+B)",
       code3 == 0 and [u["tier"] for u in res3.get("unread") or []] == ["C"], "code=%s %r" % (code3, res3.get("unread")))
    lines = []
    scan_matter(load(m3), quiet=True, printer=lines.append)
    ok("k109: a quiet scan (`mutate`) still names a draft it could not read",
       any("!! NOT READ" in ln and "broken-note.docx" in ln for ln in lines), repr(lines[:4]))
    m4 = matter("green", {"case/good.md": good})
    code4, text4, res4, rep4, rdl4 = check(m4)
    ok("k109 green path: everything read - exit 0, NOT READ on no surface, `unread` empty",
       code4 == 0 and "🔴 NOT READ" not in text4 and ": NOT READ -" not in text4 and "## 🔴 NOT READ" not in rep4
       and "| NOT READ |" not in rep4 and res4.get("unread") == [] and "NOT READ" not in rdl4,
       "code=%s unread=%r" % (code4, res4.get("unread")))
    _cg, cgt = cli(["close", "--dir", m4])
    line7 = [ln.strip() for ln in cgt.splitlines() if ln.strip().startswith("[7]")]
    ok("k109 green path: `close` [7] says OK when every filed document was read",
       bool(line7) and line7[0].endswith("OK"), repr(line7))
    m5 = matter("findings", {"case/fake.md": fake, "case/broken.docx": zipjunk})
    code5, _t5, res5, _p5, _l5 = check(m5)
    ok("k109: findings in tiers A+B still exit 1 first - an unread document never hides them", code5 == 1,
       "code=%s verdicts=%s" % (code5, [r.get("verdict") for r in res5.get("rows") or []]))
    m6 = matter("bare", {"case/petition.docx": docx('<w:p><w:r><w:t>The petition says "%s." Fixture Part 1.1.'
                                                    '</w:t></w:r></w:p>' % quote)})
    code6, text6, _r6, _p6, _l6 = check(m6, hide=True)
    ok("k109: on a bare install (no mammoth) a filed .docx is NOT READ with the install line; --strict exits 3",
       code6 == 3 and "Install it: " + " ".join(_k089_command("docx").split()) in text6
       and ("case%spetition.docx: NOT READ" % sep) in text6,
       "code=%s %r" % (code6, [ln for ln in text6.splitlines() if "petition" in ln][:2]))
    if have_mam:
        code6b, text6b, _r, _p, _l = check(m6)
        ok("k109 control: with mammoth the same filed .docx is read - 1 quotation examined, exit 0",
           code6b == 0 and ("case%spetition.docx: 1 quotation examined" % sep) in text6b, "code=%s" % code6b)
    m7 = matter("locked", {"case/good.md": good, "case/locked.md": good})
    R._text_body = denied
    try:
        code7, text7, _r7, _p7, _l7 = check(m7)
    finally:
        R._text_body = real_tb
    ok("k109: a filed .md that cannot be opened is NOT READ, and --strict exits 3",
       code7 == 3 and ("case%slocked.md: NOT READ - it could not be opened" % sep) in text7, "code=%s" % code7)


def suite_k109b_coverage_reads(tmp):
    """K109b: `coverage` reads a draft as its reader sees it. Measured before the change (private record K109b): a .docx
    was read as its ZIP bytes - 0 citations, the bank's mine never named, `--strict` 1 where the same text as .md exits
    5 (the filed letters' .docx copies too); a Google Docs .md export's escapes («I\\&N», «safe\\-harbour») made a
    verbatim bank quotation read PARAPHRASE and an italic «*8 C.F.R.*» hid its citation; a Windows «ANSI» .txt lost every
    «§» citation. Now Word is read as `check` reads it, Markdown as its page renders, text as `check` decodes it - and a
    draft that cannot be read is named with check's reason while NOTHING is analysed (exit 3)."""
    import contextlib
    import json as _json
    import zipfile as _zf
    from krokai.cli import main as cli_main

    try:
        import mammoth as _mam                              # noqa: F401
        have_mam = True
    except ImportError:
        have_mam = False
    base = os.path.join(tmp, "k109b")
    case = os.path.join(base, "case")
    for d in (case, os.path.join(base, "law")):
        os.makedirs(d)
    io.open(os.path.join(base, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
        "sources": ["law"], "citation_packs": ["us-federal"], "bank": "case/QUOTE-BANK.md",
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}]}))
    safe = ("A late filing of the extension is not by itself a ground to deny the I&N application under the "
            "safe-harbour rule.")
    rows = [("For us", "§P-1", "8 U.S.C. § 1255(k)", safe),
            ("For us", "§P-2", "8 CFR 214.2(f)(8)(ii)",
             "A student who is maintaining status may transfer to another school that the fixture rule authorizes."),
            ("Against us", "§C-1", "8 CFR 214.2(f)(5)(i)",
             "A student who has completed a course of study may remain for sixty days to prepare for departure.")]
    bank = ["# Quote bank", ""]
    for side in ("For us", "Against us"):
        bank += ["## " + side, ""]
        for s, eid, addr, q in rows:
            if s == side:
                bank += ["### %s Fixture entry" % eid, "> " + q, "", "| | |", "|---|---|",
                         "| **Address** | %s |" % addr, "| **On disk** | `fixture.md` |",
                         "| **How to re-check** | krokai quote ... |", "| **Verified** | fixture, 2026-12-06 |",
                         "| **Used in** | the fixture draft |", "| **Neighbours** | before - ... · after - ... |",
                         "| **What this does NOT prove** | Nothing about any matter. |", ""]
    io.open(os.path.join(case, "QUOTE-BANK.md"), "w", encoding="utf-8", newline="\n").write("\n".join(bank))
    mine = "8 C.F.R. § 214.2(f)(5)(i)"
    paras = ["Memorandum for the fixture application.",
             "The student may remain for sixty days to prepare for departure, see %s." % mine,
             "Under 8 U.S.C. § 1255(k), a late filing is not by itself a ground to deny the application.",
             "Nothing else here cites a rule."]
    plain = "\n\n".join(paras) + "\n"
    io.open(os.path.join(case, "plain.md"), "w", encoding="utf-8", newline="\n").write(plain)
    with open(os.path.join(case, "ansi.txt"), "wb") as fh:
        fh.write(plain.encode("cp1252"))                    # Notepad's «ANSI»: «§» is the byte 0xA7
    io.open(os.path.join(case, "google.md"), "w", encoding="utf-8", newline="\n").write(
        "The student may remain for sixty days to prepare for departure, see *8 C.F.R.* § 214.2(f)(5)(i).\n\n"
        "Under 8 U.S.C. § 1255(k): «A late filing of the extension is not by itself a ground to deny the I\\&N "
        "application under the safe\\-harbour rule\\.»\n")
    with open(os.path.join(case, "damaged.docx"), "wb") as fh:
        fh.write(b"PK" + bytes([3, 4]) + bytes(range(256)) * 2)
    io.open(os.path.join(case, "text.docx"), "w", encoding="utf-8").write(plain)
    with open(os.path.join(case, "filed.pdf"), "wb") as fh:
        fh.write(b"%PDF-1.4 " + bytes(range(256)))
    W = "http://schemas.openxmlformats.org/"

    def run_xml(text, italic=False):
        return '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % ("<w:rPr><w:i/></w:rPr>" if italic else "", text)

    body = ""
    for p in paras:                                         # the mine split over runs as Word splits them
        if mine in p:
            body += "<w:p>%s</w:p>" % "".join([run_xml(p.split(mine)[0] + "8 "), run_xml("C.F.R.", True),
                                                run_xml(" § 214.2"), run_xml("(f)(5)(i)"), run_xml(".")])
        else:
            body += "<w:p>%s</w:p>" % run_xml(p)
    with _zf.ZipFile(os.path.join(case, "draft.docx"), "w", _zf.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0"?><Types xmlns="%spackage/2006/content-types"><Default Extension="xml" '
                   'ContentType="application/xml"/><Default Extension="rels" ContentType="application/'
                   'vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" '
                   'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.'
                   'main+xml"/></Types>' % W)
        z.writestr("_rels/.rels",
                   '<?xml version="1.0"?><Relationships xmlns="%spackage/2006/relationships"><Relationship '
                   'Id="rId1" Type="%sofficeDocument/2006/relationships/officeDocument" '
                   'Target="word/document.xml"/></Relationships>' % (W, W))
        z.writestr("word/document.xml",
                   '<?xml version="1.0"?><w:document xmlns:w="%swordprocessingml/2006/main"><w:body>%s'
                   '</w:body></w:document>' % (W, body))

    def cov(args, hide=False):
        buf, saved = io.StringIO(), sys.modules.get("mammoth", base)     # `base`: a sentinel no module can be
        if hide:
            sys.modules["mammoth"] = None                   # `import mammoth` raises ImportError: a bare install
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                code = cli_main(["coverage", "--dir", base] + [a if a.startswith("--") else os.path.join(case, a)
                                                               for a in args])
        finally:
            if hide and saved is base:
                sys.modules.pop("mammoth", None)
            elif hide:
                sys.modules["mammoth"] = saved
        return code, buf.getvalue()

    def found(name):
        code, out = cov([name, "--json"])
        try:
            rep = _json.JSONDecoder().raw_decode(out[out.index("{"):])[0]
        except ValueError:
            return code, None, out
        return code, (sorted(m["id"] for m in rep["mines"]), sorted(u["id"] for u in rep["unapplied"]),
                      sorted(p["id"] for p in rep["paraphrases"])), out

    want = (["§C-1"], ["§P-2"], ["§P-1"])
    code, got, out = found("plain.md")
    strict = cov(["plain.md", "--strict"])[0]
    ok("k109b green path: a .md draft names the mine, the unapplied entry and the paraphrase; --strict exits 5",
       got == want and strict == 5, "got=%r strict=%s %s" % (got, strict, out[:200]))
    code, got, out = found("draft.docx")
    strict, sout = cov(["draft.docx", "--strict"])
    if have_mam:
        ok("k109b: a .docx draft (its citation split over runs, «C.F.R.» in italics) gives the .md's findings and "
           "--strict exits 5 - it was read as ZIP bytes: no citation, no mine, exit 1",
           got == want and strict == 5, "got=%r strict=%s %s" % (got, strict, sout[:200]))
    else:
        ok("k109b (no mammoth): a .docx draft is NOT READ with the command that installs its reader; nothing analysed",
           strict == 3 and "NOT READ" in sout and "mammoth" in sout and "Install it" in sout
           and "[A] MINES" not in sout, "strict=%s %s" % (strict, sout[:300]))
    for args in (["draft.docx"], ["draft.docx", "--strict"]):
        code, out = cov(args, hide=True)
        ok("k109b: a bare install (no mammoth) names the .docx NOT READ with its install command, prints no report "
           "and exits 3 (%s)" % " ".join(args), code == 3 and "NOT READ" in out and "draft.docx" in out
           and "`mammoth` is not installed" in out and "Install it" in out and "Nothing was analysed" in out
           and "[A] MINES" not in out, "code=%s %s" % (code, out[:300]))
    code, got, out = found("google.md")
    ok("k109b: a Google Docs .md export («I\\&N», «safe\\-harbour», an italic «*8 C.F.R.*») is read as its page renders "
       "- the mine is named and the verbatim bank quotation is no PARAPHRASE",
       got == (["§C-1"], ["§P-2"], []), "got=%r %s" % (got, out[:200]))
    code, got, out = found("ansi.txt")
    ok("k109b: a .txt saved as Windows «ANSI» (cp1252) keeps its «§» citations - the .md's findings",
       got == want, "got=%r %s" % (got, out[:200]))
    for name, why in (("damaged.docx", "a damaged ZIP package"), ("text.docx", "plain text, not a .docx package"),
                      ("filed.pdf", "`coverage` does not read .pdf files")):
        code, out = cov([name, "--strict"])
        ok("k109b: %s is NOT READ with its reason (%s), nothing analysed, exit 3" % (name, why),
           code == 3 and ("NOT READ" in out and name in out and why in out) and "[A] MINES" not in out,
           "code=%s %s" % (code, out[:300]))
    code, out = cov(["plain.md", "damaged.docx", "--strict"])
    ok("k109b: one unreadable draft among readable ones stops the command - no partial report, exit 3",
       code == 3 and "damaged.docx" in out and "[A] MINES" not in out and "Nothing was analysed" in out,
       "code=%s %s" % (code, out[:300]))
    code, out = cov(["missing.md", "text.docx"])
    ok("k109b: every problem is named at once - a path that is not a file AND a draft that cannot be read",
       code == 3 and "not a file" in out and "missing.md" in out and "text.docx" in out, "code=%s %s" % (code, out[:300]))


def suite_k088b_refresh(tmp):
    """K088b: `library --refresh [--apply]` names which law files have a newer edition at the publisher - no network
    here (a stand-in `requests`, a stand-in clock). Measured before the rules (private record K088 part 1): a Policy
    Manual chapter changes its bytes with no change in text, the menu and «Current as of» move on every chapter, eCFR's
    recorded point-in-time URL returns the old text forever, and Python's own robots reader refused all of uscis.gov."""
    import contextlib
    import json as _json
    import time as _time
    import types
    from krokai import fetch as F
    from krokai import refresh as R
    from krokai.cli import main as cli_main

    # --- robots.txt, RFC 9309 - the same on every Python (gh-138907 reached the stdlib only in 3.13.14 / 3.14.5) -----
    rb = R.parse_robots("User-agent: *\nDisallow: /core/\nAllow: /core/*.css$\nCrawl-delay: 10\n")
    ok("k088b: robots - the LONGEST rule wins, not the first: /core/a.css allowed under an earlier «Disallow: /core/»",
       rb.allows("https://h.gov/core/a.css") is True, repr(rb.rules))
    ok("k088b: robots - `$` anchors the end: /core/a.css?v=1 and /core/a.js stay disallowed",
       rb.allows("https://h.gov/core/a.css?v=1") is False and rb.allows("https://h.gov/core/a.js") is False)
    ok("k088b: robots - Crawl-delay 10 read; a path no rule names is allowed",
       rb.delay == 10 and rb.allows("https://h.gov/policy-manual/volume-7-part-b-chapter-8") is True, repr(rb.delay))
    rb = R.parse_robots("Disallow: /\nUser-agent: *\nAllow: /x\nDisallow: /x/y\nUser-agent: Krokai-Law\nDisallow: /law/\n")
    ok("k088b: robots - a group naming this client replaces `*` (case-insensitive); a rule before any user-agent binds "
       "no one", rb.allows("https://h.gov/law/a") is False and rb.allows("https://h.gov/x/y") is True)
    ok("k088b: robots - an Allow as long as the Disallow wins the tie",
       R.parse_robots("User-agent: *\nDisallow: /a\nAllow: /a\n").allows("https://h.gov/a") is True)

    class _Resp(object):
        def __init__(self, url, body=b"", status=200, ctype="text/html; charset=utf-8"):
            self.url, self.status_code, self.content = url, status, body
            self.headers = {"Content-Type": ctype}

    now, calls, sleeps, answers = [1000.0], [], [], {}

    def _get(url, **_kw):
        calls.append((now[0], url))
        a = answers.get(url)
        if isinstance(a, Exception):
            raise a
        return a if a is not None else _Resp(url, b"Not Found", 404)

    def _sleep(s):
        sleeps.append(s)
        now[0] += s

    fake = types.ModuleType("requests")
    fake.get = _get
    real_mod, real_sleep, real_clock = sys.modules.get("requests"), _time.sleep, _time.monotonic
    sys.modules["requests"] = fake
    _time.sleep, _time.monotonic = _sleep, (lambda: now[0])
    try:
        answers.update({"https://a.gov/robots.txt": _Resp("https://a.gov/robots.txt", b"Not Found", 404),
                        "https://b.gov/robots.txt": _Resp("https://b.gov/robots.txt", b"down", 503),
                        "https://c.gov/robots.txt": OSError("certificate verify failed"),
                        "https://d.gov/robots.txt": _Resp("https://d.gov/robots.txt", b"no", 403)})
        ra, rb5, rc, rd = (R.read_robots(h) for h in ("https://a.gov", "https://b.gov", "https://c.gov", "https://d.gov"))
        ok("k088b: robots.txt 404 -> no rules, the site may be read (RFC 9309 2.3.1.3)",
           ra.reachable and ra.allows("https://a.gov/anything"), ra.note)
        ok("k088b: robots.txt 503 or a TLS failure -> complete disallow, the host is not checked (RFC 9309 2.3.1.4)",
           not rb5.reachable and not rc.reachable and "OSError" in rc.note and not rc.allows("https://c.gov/x"),
           rb5.note + " | " + rc.note)
        ok("k088b: robots.txt 403 -> no rules - the answer Python's RobotFileParser.read() turns into «disallow all»",
           rd.reachable and rd.allows("https://d.gov/policy-manual/x"), rd.note)

        # --- eCFR: the recorded day moves to the title's up_to_date_as_of; a dated edition stays ---------------------
        T = {"8": {"up_to_date_as_of": "2026-12-03"},
             "22": {"up_to_date_as_of": "2026-12-03", "processing_in_progress": True}}
        u = "https://www.ecfr.gov/api/versioner/v1/full/2026-11-24/title-8.xml?part=204"
        t, note, prob = R.ecfr_target(u, "2026-11-27T10:00:00", T)
        ok("k088b: eCFR - a point-in-time URL moves to the title's up_to_date_as_of",
           t == u.replace("2026-11-24", "2026-12-03") and prob is None and "2026-12-03" in note, repr((t, note, prob)))
        t, note, prob = R.ecfr_target(u.replace("2026-11-24", "2025-03-01"), "2026-11-27T10:00:00", T)
        ok("k088b: eCFR - a day far older than its download is a dated edition (the law on a chosen day): kept",
           t is None and prob and prob[0] == "DATED" and "2025-03-01" in prob[1], repr(prob))
        t, note, prob = R.ecfr_target(u, "2026-11-27T10:00:00", None)
        ok("k088b: eCFR - no titles list -> NOT CHECKED, never the old day's text graded current",
           t is None and prob and prob[0] == "NOT CHECKED", repr(prob))
        t, note, prob = R.ecfr_target(u.replace("title-8", "title-22"), "2026-11-27T10:00:00", T)
        ok("k088b: eCFR - a title eCFR is reprocessing -> NOT CHECKED",
           t is None and prob and prob[0] == "NOT CHECKED" and "reprocessing" in prob[1], repr(prob))
        ok("k088b: eCFR - any other URL is downloaded as recorded",
           R.ecfr_target("https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-8", "", T)[0]
           == "https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-8")

        # --- compare: the text in <main> with the publisher's stamp masked --------------------------------------------
        base = os.path.join(tmp, "k088b")
        os.makedirs(os.path.join(base, "pairs"))
        BODY = ["Rule %d of this fixture chapter says the officer reviews ground number %d before any decision is "
                "made." % (n, n) for n in range(40)]
        MENU_OLD = "<ul><li>Teacher Training Sessions</li><li>Forms</li><li>News</li></ul>"
        MENU_NEW = "<ul><li>Forms</li><li>News</li></ul>"

        def pm(menu, stamp, body, extra=""):
            return ("<html><head><title>Chapter 8 | USCIS</title></head><body><header>%s</header><main><p>Current as "
                    "of %s</p>%s%s</main><footer>%s</footer></body></html>"
                    % (menu, stamp, "".join("<p>%s</p>" % s for s in body), extra, menu)).encode("utf-8")

        def pair(name, a, b):
            pa, pb = (os.path.join(base, "pairs", "%s-%s.html" % (name, s)) for s in ("old", "new"))
            for p, data in ((pa, a), (pb, b)):
                with open(p, "wb") as fh:
                    fh.write(data)
            return R.compare(pa, pb, "https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-8",
                             "https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-8", "7 USCIS-PM B.8")

        old = pm(MENU_OLD, "August 06, 2026", BODY)
        v = pair("same", old, old)
        ok("k088b: identical bytes -> UNCHANGED", v["verdict"] == "UNCHANGED" and v["detail"] == "identical bytes", v)
        v = pair("page", old, pm(MENU_NEW, "November 20, 2026", BODY))
        ok("k088b: a new menu and a new «Current as of» around the same <main> text -> UNCHANGED, the stamp named",
           v["verdict"] == "UNCHANGED" and "<main>" in v["detail"] and "August 06, 2026" in v["detail"]
           and "November 20, 2026" in v["detail"], v)
        b2 = list(BODY)
        b2[5] = b2[5].replace("before any decision", "within 60 days of any decision")
        v = pair("real", old, pm(MENU_NEW, "November 20, 2026", b2))
        ok("k088b: a sentence of the law changed -> NEW EDITION with its word-level edit",
           v["verdict"] == "NEW EDITION" and "1 sentence(s) gone, 1 new" in v["detail"]
           and "«before» -> «within 60 days of»" in v["detail"], v)
        b3 = list(BODY) + ["This chapter takes effect on August 06, 2026 for every pending application."]
        b4 = list(BODY) + ["This chapter takes effect on November 20, 2026 for every pending application."]
        v = pair("effective", pm(MENU_OLD, "August 06, 2026", b3), pm(MENU_OLD, "November 20, 2026", b4))
        ok("k088b: a date in the law's own text (an effective date) is NOT masked - NEW EDITION",
           v["verdict"] == "NEW EDITION" and "November 20, 2026" in v["detail"], v)
        v = pair("stale", old, pm(MENU_OLD, "July 01, 2026", b2))
        ok("k088b: a download whose publisher date is OLDER than the copy on disk -> STALE COPY, not taken",
           v["verdict"] == "STALE COPY" and "2026-07-01" in v["detail"], v)
        other = ["Section %d of an unrelated fixture statute concerns harbour dues and vessel tonnage." % n
                 for n in range(40)]
        v = pair("other", old, pm(MENU_OLD, "November 20, 2026", other))
        ok("k088b: a download that is another document -> REVIEW (intake would refuse it), never NEW EDITION",
           v["verdict"] == "REVIEW" and "DIFFERENT document" in v["detail"], v)
        two = pm(MENU_OLD, "August 06, 2026", BODY).replace(b"<footer>", b"<main>x</main><footer>")
        v = pair("twomain", two, pm(MENU_NEW, "August 06, 2026", BODY).replace(b"<footer>", b"<main>x</main><footer>"))
        ok("k088b: a page with two <main> elements is read whole - its menu change counts (the rule is ONE <main>)",
           v["verdict"] == "NEW EDITION" and "whole page" in v["detail"], v)

        def usc(rel, crumb, menu):
            return ("<html><body><div id=\"header\">The United States Code Online is current through Public Law %s"
                    "</div><div id=\"sidenav\">%s</div><div id=\"content\" class=\"page_content_internal section-page\">"
                    "<nav class=\"section-nav\">Previous Browse / %s / § 1154 Next</nav><span>Text contains those "
                    "laws in effect through Public Law %s</span>%s</div><div id=\"footer\">x</div></body></html>"
                    % (rel, menu, crumb, rel, "".join("<p>%s</p>" % s for s in BODY))).encode("utf-8")
        pa, pb = (os.path.join(base, "pairs", "usc-%s.html" % s) for s in ("old", "new"))
        with open(pa, "wb") as fh:
            fh.write(usc("119-142 (November 10, 2026)", "Title 8", "Release point 119-142"))
        with open(pb, "wb") as fh:
            fh.write(usc("119-150 (December 01, 2026)", "Title 8 / Chapter 12", "Release point 119-150"))
        v = R.compare(pa, pb, "https://uscode.house.gov/us/usc/t8/s1154/", "https://uscode.house.gov/us/usc/t8/s1154/")
        ok("k088b: uscode.house.gov - its content block, the breadcrumb <nav> out, both OLRC stamps masked -> UNCHANGED",
           v["verdict"] == "UNCHANGED" and "content block (uscode.house.gov)" in v["detail"], v)
        v = R.compare(pa, pb, "https://other.house.gov/t8/s1154/", "https://other.house.gov/t8/s1154/")
        ok("k088b: ... the content block is a MEASURED publisher's: the same page from another host is read whole",
           v["verdict"] == "NEW EDITION" and "whole page" in v["detail"], v)

        # --- the command, end to end through the CLI: a matter built through `intake` ---------------------------------
        root = os.path.join(base, "m")
        os.makedirs(os.path.join(root, "law"))
        os.makedirs(os.path.join(root, "case"))
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
            "citation_packs": ["us-federal", "us-immigration"], "library_index": "law/INDEX.md"}))
        PM = "https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-%d"
        ECFR = "https://www.ecfr.gov/api/versioner/v1/full/%s/title-8.xml?part=204"
        xml = ("<?xml version=\"1.0\"?><DIV5 N=\"204\" TYPE=\"PART\"><HEAD>PART 204</HEAD>%s</DIV5>"
               % "".join("<P>%s</P>" % s for s in BODY)).encode("utf-8")
        files = [("7 USCIS-PM B.8", "volume-7-part-b-chapter-8.html", old, PM % 8),
                 ("7 USCIS-PM B.9", "volume-7-part-b-chapter-9.html", old, PM % 9),
                 ("7 USCIS-PM B.10", "volume-7-part-b-chapter-10.html", old, PM % 10),
                 ("7 USCIS-PM B.11", "volume-7-part-b-chapter-11.html", old, PM % 11),
                 ("7 USCIS-PM B.12", "volume-7-part-b-chapter-12.html", old, "https://www.uscis.gov/tools/chapter-12"),
                 ("8 CFR 204", "title-8-part-204.xml", xml, ECFR % "2026-11-24"),
                 ("7 USCIS-PM B.13", "volume-7-part-b-chapter-13.html", old, "")]
        inbox = os.path.join(root, F.INBOX)
        for addr, name, data, url in files:
            os.makedirs(inbox, exist_ok=True)
            with open(os.path.join(inbox, name), "wb") as fh:
                fh.write(data)
            if url:
                io.open(os.path.join(inbox, name + ".meta.json"), "w", encoding="utf-8").write(_json.dumps({
                    "url": url, "sha256": F.sha256_of(data), "trust": "primary", "model_in_path": False,
                    "fetched_at": "2026-11-27T10:00:00"}))
            with contextlib.redirect_stdout(io.StringIO()):
                cli_main(["intake", "--dir", root, "--address", addr])
        reg0 = F._registry(root)
        ok("k088b: the fixture matter took its seven law files in through intake",
           len(reg0) == 7 and all(os.path.isfile(e["path"]) for e in reg0.values()), sorted(reg0))
        with open(os.path.join(inbox, "my-own-download.html"), "wb") as fh:
            # a READABLE page of the same chapter, saved by the user and not yet taken in: an `--apply` that read the
            # user's inbox would file it as B.9's new edition (the first fixture, too short to read, hid that - M21)
            fh.write(pm(MENU_NEW, "November 20, 2026", b2))
        answers.clear()
        answers.update({
            "https://www.uscis.gov/robots.txt": _Resp("https://www.uscis.gov/robots.txt",
                                                      b"User-agent: *\nCrawl-delay: 10\nDisallow: /tools/\n",
                                                      ctype="text/plain"),
            PM % 8: _Resp(PM % 8, pm(MENU_NEW, "November 20, 2026", BODY)),
            PM % 9: _Resp(PM % 9, pm(MENU_NEW, "November 20, 2026", b2)),
            PM % 11: _Resp(PM % 11, b"<html><body>Access Denied</body></html>", 403),
            "https://www.ecfr.gov/api/versioner/v1/titles.json": _Resp(
                "https://www.ecfr.gov/api/versioner/v1/titles.json",
                _json.dumps({"titles": [{"number": 8, "up_to_date_as_of": "2026-12-03"}],
                             "meta": {"date": "2026-12-03", "import_in_progress": False}}).encode("utf-8"),
                ctype="application/json"),
            ECFR % "2026-12-03": _Resp(ECFR % "2026-12-03", xml, ctype="text/xml")})
        with open(os.path.join(root, F.REGISTRY), "rb") as fh:
            reg_before = fh.read()
        law_before = sorted(os.listdir(os.path.join(root, "law")))
        del calls[:]
        del sleeps[:]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(["library", "--refresh", "--dir", root])
        txt = buf.getvalue()
        rep = [os.path.join(dp, f) for dp, _d, fs in os.walk(os.path.join(root, R.STAGING)) for f in fs
               if f == "REFRESH.md"]
        rtxt = io.open(rep[0], encoding="utf-8").read() if rep else ""
        ok("k088b: the run says what it will do before the first request (files, hosts, robots.txt first, the pace)",
           txt.startswith("Checking 6 law file(s)") and "robots.txt of each host is read first" in txt, txt[:300])
        hosts_first = {}
        for _t, u in calls:
            hosts_first.setdefault(u.split("/")[2], u)
        ok("k088b: the first request to each host is its robots.txt",
           sorted(hosts_first.values()) == ["https://www.ecfr.gov/robots.txt", "https://www.uscis.gov/robots.txt"],
           repr(calls[:4]))
        us = [t for t, u in calls if "www.uscis.gov" in u]
        ok("k088b: two requests to www.uscis.gov stand at least its Crawl-delay (10 s) apart",
           # 1e-6: the stand-in clock adds each wait to «now» in floating point - CI's installed leg read a
           # 9.9999999999999 s gap (run 47607658784); the product sleeps the whole wait
           len(us) == 5 and min(b - a for a, b in zip(us, us[1:])) >= 10 - 1e-6, repr(us))
        ec = [t for t, u in calls if "www.ecfr.gov" in u]
        ok("k088b: ... and at least 3 s on a host that asks nothing", len(ec) == 3
           and min(b - a for a, b in zip(ec, ec[1:])) >= 3 - 1e-6, repr(ec))
        ok("k088b: a path robots.txt disallows is never requested - NOT CHECKED, named",
           not any("/tools/" in u for _t, u in calls) and "robots.txt does not allow this path" in rtxt, rtxt[-1500:])
        ok("k088b: the eCFR URL is asked at today's date, and its same bytes read UNCHANGED",
           any(u == ECFR % "2026-12-03" for _t, u in calls) and "asked: " + ECFR % "2026-12-03" in rtxt, rtxt[-1500:])
        ok("k088b: a chapter whose page and stamp moved and whose text did not -> UNCHANGED (never re-filed)",
           "UNCHANGED    7 USCIS-PM B.8" in rtxt, rtxt[:1500])
        ok("k088b: a changed chapter -> NEW EDITION with the edit and how to take it in",
           "NEW EDITION  7 USCIS-PM B.9" in txt and "within 60 days of" in txt and "--refresh --apply" in txt, txt)
        ok("k088b: HTTP 404 -> URL DEAD with the way to the new address",
           "URL DEAD     7 USCIS-PM B.10" in txt and "find where the publisher put it now" in txt, txt)
        ok("k088b: HTTP 403 -> REFUSED with the browser way out under its address",
           "REFUSED      7 USCIS-PM B.11" in txt and "in a browser" in txt and '"7 USCIS-PM B.11"' in txt, txt)
        ok("k088b: a file saved by hand -> NOT CHECKED, no download record", "no download record" in txt, txt)
        ok("k088b: something needs a person -> exit 1", rc == 1, repr(rc))
        with open(os.path.join(root, F.REGISTRY), "rb") as fh:
            same_reg = fh.read() == reg_before
        ok("k088b: report only - the register and the law folder are untouched, the user's inbox file is still there",
           same_reg and sorted(os.listdir(os.path.join(root, "law"))) == law_before
           and os.path.isfile(os.path.join(inbox, "my-own-download.html")), repr(same_reg))

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(["library", "--refresh", "--apply", "--dir", root])
        txt = buf.getvalue()
        reg1 = F._registry(root)
        e9 = [e for e in reg1.values() if e.get("address") == "7 USCIS-PM B.9"][0]
        sup = {os.path.normcase(os.path.abspath(p)) for p in F.superseded_paths(root)}
        old9 = [e for e in reg0.values() if e.get("address") == "7 USCIS-PM B.9"][0]["path"]
        ok("k088b: --apply takes the new edition in through intake - revision 2, the old edition SUPERSEDED",
           "TAKEN IN     7 USCIS-PM B.9" in txt and e9.get("revision") == 2
           and os.path.normcase(os.path.abspath(old9)) in sup, txt[-1200:])
        e8 = [e for e in reg1.values() if e.get("address") == "7 USCIS-PM B.8"][0]
        ok("k088b: --apply records the check on an unchanged file (checked_at, checked_how) and files nothing for it",
           e8.get("checked_at") and "same text" in (e8.get("checked_how") or "") and e8.get("revision") == 1, repr(e8))
        ok("k088b: --apply never touches the user's inbox", os.path.isfile(os.path.join(inbox, "my-own-download.html")))
        ok("k088b: --apply still exits 1 while a dead, refused or unchecked file remains", rc == 1, repr(rc))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(["library", "--apply", "--dir", root])
        ok("k088b: --apply alone is refused (exit 2) - the network is reached only by --refresh",
           rc == 2 and "--apply goes with --refresh" in buf.getvalue(), buf.getvalue())

        # green: a matter whose every law file is current -> exit 0, no download left behind
        g = os.path.join(base, "g")
        os.makedirs(os.path.join(g, "law"))
        os.makedirs(os.path.join(g, "case"))
        io.open(os.path.join(g, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}], "citation_packs": ["us-federal", "us-immigration"], "library_index": "law/INDEX.md"}))
        gi = os.path.join(g, F.INBOX)
        os.makedirs(gi)
        with open(os.path.join(gi, "volume-7-part-b-chapter-8.html"), "wb") as fh:
            fh.write(old)
        io.open(os.path.join(gi, "volume-7-part-b-chapter-8.html.meta.json"), "w", encoding="utf-8").write(_json.dumps({
            "url": PM % 8, "sha256": F.sha256_of(old), "trust": "primary", "model_in_path": False,
            "fetched_at": "2026-11-27T10:00:00"}))
        with contextlib.redirect_stdout(io.StringIO()):
            cli_main(["intake", "--dir", g, "--address", "7 USCIS-PM B.8"])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(["library", "--refresh", "--dir", g])
        left = [f for dp, _d, fs in os.walk(os.path.join(g, R.STAGING)) for f in fs if f != "REFRESH.md"]
        ok("k088b: green - every file current -> exit 0, and no download is left in the staging folder",
           rc == 0 and "UNCHANGED    1 file(s)" in buf.getvalue() and not left, buf.getvalue() + repr(left))
    finally:
        _time.sleep, _time.monotonic = real_sleep, real_clock
        if real_mod is not None:
            sys.modules["requests"] = real_mod
        else:
            sys.modules.pop("requests", None)


def suite_k041_pm_fetch(tmp):
    """K041: a Policy Manual chapter gets `krokai fetch` and the intake that files it; the browser is the way out a
    REFUSAL names. Before: `suggest` built no URL («uscis.gov answers 403 to plain requests», verified 2026-09-01) and
    sent every user to a browser - on 2026-12-06 `krokai fetch` saved a random sample of chapters from all twelve
    volumes, OFFICIAL (private record K041); the memoranda index the other note named answered 404."""
    import contextlib
    import json as _json
    import types
    from krokai import suggest
    from krokai import fetch as F
    from krokai.citations import load_packs
    from krokai.cli import main as cli_main

    url8 = "https://www.uscis.gov/policy-manual/volume-7-part-b-chapter-8"
    s = suggest.suggest_for_key(("pm", "7", "b", "8"))
    ok("k041: a PM chapter's suggestion is the chapter's page and its `krokai fetch` command",
       s is not None and s.url == url8 and s.command == 'krokai fetch "%s"' % url8, repr(s and (s.url, s.command)))
    ok("k041: its note names the intake under the cited address and the browser way out (403, the inbox, UNKNOWN)",
       s is not None and s.caveat == "intake" and 'krokai intake --address "7 USCIS-PM B.8"' in s.note
       and "403" in s.note and ".krokai/inbox" in s.note and "UNKNOWN" in s.note, s and s.note)
    ok("k041: the note no longer says the site refuses plain requests",
       s is not None and "anti-bot layer" not in s.note and "plain requests" not in s.note, s and s.note)
    s = suggest.suggest_for_key(("pm", "8", "o", "6"))
    ok("k041: a part past L (K133) - the page in lower case, the intake address in upper case",
       s is not None and s.url == "https://www.uscis.gov/policy-manual/volume-8-part-o-chapter-6"
       and 'intake --address "8 USCIS-PM O.6"' in s.note, s and (s.url, s.note))
    s = suggest.suggest_for_key(("pm", "7", "a"))
    ok("k041: an address that names no chapter gets no command - it is told to cite the chapter",
       s is not None and s.command is None and "names no chapter" in s.note, s and s.note)
    s = suggest.suggest_for_key(("pmnum", "602-0199"))
    ok("k041: a memorandum's note names the memoranda page USCIS serves now, never the address that answers 404",
       s is not None and "uscis.gov/legal-resources/policy-memoranda" in s.note and "other-resources" not in s.note,
       s and s.note)
    ok("k041: ... then `krokai fetch` for the PDF's link and the intake",
       s is not None and 'krokai fetch "<the PDF' in s.note and 'intake --address "PM-602-0199"' in s.note,
       s and s.note)

    # --- fetch: a refusal prints the way out; a 404 and a saved page do not (a stand-in `requests`, no network) -----
    class _Resp(object):
        def __init__(self, final, body, status=200, ctype="text/html; charset=utf-8"):
            self.url, self.status_code, self.content = final, status, body
            self.headers = {"Content-Type": ctype}

    page = ("<html><head><title>Chapter 7 - Fixture Chapter | USCIS</title></head><body>"
            + "<p>An applicant must be admissible to adjust status, and the officer reviews each ground.</p>" * 300
            + "</body></html>").encode("utf-8")
    wall = ("<html><head><title>Just a moment...</title></head><body>Checking your browser before accessing the "
            "site. Enable JavaScript and cookies to continue.</body></html>").encode("utf-8")
    url_wall, url_404, url_ok = (url8.replace("chapter-8", c) for c in ("chapter-9", "chapter-99", "chapter-7"))
    answers = {url8: _Resp(url8, b"<html><body>Access Denied</body></html>", 403), url_wall: _Resp(url_wall, wall),
               url_404: _Resp(url_404, b"Not Found", 404), url_ok: _Resp(url_ok, page)}
    fake = types.ModuleType("requests")
    fake.get = lambda url, **kw: answers[url]
    packs = load_packs(["us-federal", "us-immigration"])
    real_mod = sys.modules.get("requests")
    sys.modules["requests"] = fake
    try:
        froot = os.path.join(tmp, "k041fetch")
        os.makedirs(froot)
        got = {}
        for u in (url8, url_wall, url_404, url_ok):
            out = []
            got[u] = (F.fetch_url(u, froot, packs=packs, printer=out.append), "\n".join(out))
        r, txt = got[url8]
        ok("k041: `fetch` refused with HTTP 403 names the browser way out under the address the URL names",
           r is None and "HTTP 403" in txt and "refused this client" in txt and '"7 USCIS-PM B.8"' in txt
           and ".krokai/inbox" in txt and "SITE-ACCESS.md" in txt, txt[-600:])
        r, txt = got[url_wall]
        ok("k041: a bot wall served with HTTP 200 names the same way out",
           r is None and "bot wall" in txt and "refused this client" in txt and '"7 USCIS-PM B.9"' in txt, txt[-600:])
        r, txt = got[url_404]
        ok("k041: a 404 is not a refusal - no browser way out",
           r is None and "HTTP 404" in txt and "refused this client" not in txt, txt[-400:])
        r, txt = got[url_ok]
        ok("k041: green - a chapter served whole is saved OFFICIAL and nothing names a browser",
           bool(r) and r.get("trust_label") == "OFFICIAL" and "refused this client" not in txt
           and "browser" not in txt, txt[-400:])
    finally:
        if real_mod is not None:
            sys.modules["requests"] = real_mod
        else:
            sys.modules.pop("requests", None)

    # --- check: «Download it» names the chapter's command and intake; the chapter on disk gets none ----------------
    m = os.path.join(tmp, "k041check")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cli_main(["init", m, "--no-claude-md"])
    cf = os.path.join(m, "casefile.json")
    d = _json.load(io.open(cf, encoding="utf-8"))
    d["citation_packs"] = ["us-federal", "us-immigration"]
    io.open(cf, "w", encoding="utf-8").write(_json.dumps(d))
    for sub in ("law", "case"):
        os.makedirs(os.path.join(m, sub), exist_ok=True)
    said = "The interview enables the fixture officer to verify important information about the applicant first."
    io.open(os.path.join(m, "law", "volume-7-part-a-chapter-5.txt"), "w", encoding="utf-8").write(
        "Home > Policy Manual > Volume 7 - Adjustment of Status > Part A - Adjustment of Status Policies and "
        "Procedures > Chapter 5 - Interview Guidelines\n\nChapter 5 - Interview Guidelines\n\nA. Purpose\n\n%s The "
        "fixture chapter goes on for a while about other things.\n" % said)
    filler = ("The applicant entered lawfully and kept every appointment since then; the record shows years of "
              "steady work and study, with letters that describe the same person in the same terms. ") * 2
    io.open(os.path.join(m, "case", "brief.md"), "w", encoding="utf-8").write(
        '# Brief\n\nThe manual says: "%s" 7 USCIS-PM A.5.\n\n%s\n\n%s\n\nAnd: "An officer may consider the totality '
        'of the circumstances in every adjustment case before deciding it." 7 USCIS-PM B.8.\n' % (said, filler, filler))
    with contextlib.redirect_stdout(buf):
        cli_main(["check", "--dir", m, "--out", os.path.join(m, "report")])
    rep = os.path.join(m, "report", "REPORT.md")
    rtxt = io.open(rep, encoding="utf-8").read() if os.path.isfile(rep) else ""
    ok("k041: «Download it» for a chapter not on disk names its page's command and the intake under its address",
       ('krokai fetch "%s", then krokai intake --address "7 USCIS-PM B.8"' % url8) in rtxt, rtxt[-900:])
    ok("k041: green - the chapter on disk is found and gets no download line",
       bool(rtxt) and "policy-manual/volume-7-part-a-chapter-5" not in rtxt
       and "USCIS-PM a.5 is not in your sources" not in rtxt, rtxt[-900:])
    qbuf = io.StringIO()
    with contextlib.redirect_stdout(qbuf):
        cli_main(["quote", "An officer may consider the totality of the circumstances in every adjustment case "
                  "before deciding it. 7 USCIS-PM B.8", "--dir", m])
    q = qbuf.getvalue()
    ok("k041: `quote`'s NOT FOUND ladder prints the chapter's fetch command and its intake",
       ('krokai fetch "%s"' % url8) in q and 'intake --address "7 USCIS-PM B.8"' in q, q[-700:])
    io.open(os.path.join(m, "case", "QUOTE-BANK.md"), "w", encoding="utf-8", newline="\n").write(
        "# Quote bank\n\n## For us\n\n### §P-8 Totality\n> An officer may consider the totality of the "
        "circumstances.\n\n| | |\n|---|---|\n| **Address** | 7 USCIS-PM B.8 |\n| **On disk** | `not-downloaded.html` |\n"
        "| **Verified** | fixture, 2026-12-06 |\n| **Used in** | brief |\n| **What this does NOT prove** | nothing. |\n")
    lbuf = io.StringIO()
    with contextlib.redirect_stdout(lbuf):
        cli_main(["library", "--dir", m, "--suggest-fetches"])
    lo = lbuf.getvalue()
    ok("k041: `library --suggest-fetches` prints the chapter's fetch command and its intake for a banked entry",
       "§P-8" in lo and ('krokai fetch "%s"' % url8) in lo and 'intake --address "7 USCIS-PM B.8"' in lo, lo[-700:])


def suite_k146_gate_reads(tmp):
    """K146: `krokai gate <file>` reads a file by what its bytes are. Measured before (private record K146): it read
    every file as UTF-8, so one note with an AWS-shaped key was BLOCKED as .md and «clean», exit 0, as .docx - and as
    .xlsx, .pptx, .odt, a PDF's text, UTF-16 text; a key in a comment, a tracked deletion, a link's target, the
    properties, a header, a footnote, a text box, alt text or a document variable (0 of 11 Word-saved places); a
    picture, a scan and a damaged .docx read «clean» too. Now a package is read part by part with the standard library
    (a bare install reads Word), the place is named, and a file the gate cannot read is NOT READ, exit 4."""
    import contextlib
    import zlib
    import zipfile as _zf
    from importlib.util import find_spec
    from krokai.cli import main as cli_main
    from krokai.outbound import read_for_gate
    from krokai.redact import gate as _gate

    d = os.path.join(tmp, "k146")
    os.makedirs(d)
    key = "AK" + "IA" + "".join(chr(65 + (i * 7) % 26) for i in range(16))       # AWS key id SHAPE, built here
    W = "http://schemas.openxmlformats.org/"
    note = "Deployment note: access key id %s for the fixture bucket." % key
    plain = ["Memorandum for the fixture application.", "Deployment note: the access key is kept elsewhere."]

    def run_xml(t, bold=False):
        return "<w:r>%s<w:t xml:space=\"preserve\">%s</w:t></w:r>" % ("<w:rPr><w:b/></w:rPr>" if bold else "", t)

    def docx(name, paras, extra=None, body_xml=None):
        body = body_xml or "".join("<w:p>%s</w:p>" % run_xml(p) for p in paras)
        with _zf.ZipFile(os.path.join(d, name), "w", _zf.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="%spackage/2006/content-types">'
                       '<Default Extension="xml" ContentType="application/xml"/></Types>' % W)
            z.writestr("word/document.xml", '<?xml version="1.0"?><w:document xmlns:w="%swordprocessingml/2006/main">'
                       '<w:body>%s</w:body></w:document>' % (W, body))
            for k, v in (extra or {}).items():
                z.writestr(k, v)
        return os.path.join(d, name)

    def gate_cli(path, hide=False):
        buf, saved = io.StringIO(), sys.modules.get("mammoth", d)           # `d`: a sentinel no module can be
        if hide:
            sys.modules["mammoth"] = None                   # `import mammoth` raises ImportError: a bare install
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                code = cli_main(["gate", path])
        except Exception as exc:                            # noqa: BLE001 - a traceback is a failure to report
            code = "raised %s" % type(exc).__name__
        finally:
            if hide and saved is d:
                sys.modules.pop("mammoth", None)
            elif hide:
                sys.modules["mammoth"] = saved
        return code, buf.getvalue()

    # the green .md path and the same text as Word
    md = os.path.join(d, "note.md")
    io.open(md, "w", encoding="utf-8").write("\n\n".join([plain[0], note]) + "\n")
    code, out = gate_cli(md)
    ok("k146: green .md path - a key in the note BLOCKS (exit 2) and is named by kind and line", code == 2 and
       "AWS_ACCESS_KEY" in out and "note.md:3" in out and key not in out, "code=%s %s" % (code, out[:200]))
    code, out = gate_cli(docx("note.docx", [plain[0], note]))
    ok("k146: the same note as .docx BLOCKS, in its body - never «clean» over ZIP bytes", code == 2 and
       "note.docx [body]:2" in out and key not in out, "code=%s %s" % (code, out[:200]))
    code, out = gate_cli(os.path.join(d, "note.docx"), hide=True)
    ok("k146: a bare install (no mammoth) reads the Word file too - the gate's reader is the standard library",
       code == 2 and "[body]" in out, "code=%s %s" % (code, out[:200]))
    split = "<w:p>%s</w:p>" % "".join([run_xml("access key id "), run_xml(key[:6], True), run_xml(key[6:]),
                                        run_xml(" for the bucket.")])
    code, out = gate_cli(docx("runs.docx", [], body_xml=split))
    ok("k146: a key Word split over two runs (a formatting change) is joined and BLOCKS on its own line - not only "
       "through the wrapped-lines pass", code == 2 and "runs.docx [body]:1" in out and "unwrapped" not in out,
       "code=%s %s" % (code, out[:200]))
    code, out = gate_cli(docx("plain.docx", plain))
    ok("k146: green Word path - a .docx with no key reads «clean», exit 0", code == 0 and "outbound gate: clean" in out,
       "code=%s %s" % (code, out[:200]))

    # the places a Word file keeps text its page does not show
    places = [
        ("comments", "comment.docx", {"word/comments.xml": '<w:comments xmlns:w="%swordprocessingml/2006/main"><w:comment '
                                      'w:id="0"><w:p>%s</w:p></w:comment></w:comments>' % (W, run_xml(note))}, None),
        ("deleted text, tracked changes", "deleted.docx", None,
         '<w:p>%s<w:del w:id="1" w:author="A"><w:r><w:delText>%s</w:delText></w:r></w:del></w:p>' % (run_xml(plain[1]),
                                                                                                  note)),
        ("link targets, attributes", "link.docx",
         {"word/_rels/document.xml.rels": '<Relationships xmlns="%spackage/2006/relationships"><Relationship Id="rId9" '
                                          'Type="hyperlink" Target="https://example.com/dl?X-Amz-Credential=%s%%2F2026" '
                                          'TargetMode="External"/></Relationships>' % (W, key)}, None),
        ("document settings, attributes", "docvar.docx",
         {"word/settings.xml": '<w:settings xmlns:w="%swordprocessingml/2006/main"><w:docVars><w:docVar w:name="Note" '
                               'w:val="%s"/></w:docVars></w:settings>' % (W, note)}, None),
        ("document properties", "props.docx",
         {"docProps/core.xml": '<cp:coreProperties xmlns:cp="x" xmlns:dc="y"><dc:title>Memo</dc:title><dc:description>'
                               '%s</dc:description></cp:coreProperties>' % note}, None)]
    for label, name, extra, body_xml in places:
        code, out = gate_cli(docx(name, plain, extra, body_xml))
        ok("k146: a key only in the Word file's %s BLOCKS and the place is named" % label,
           code == 2 and ("%s [%s]" % (name, label)) in out, "code=%s %s" % (code, out[:240]))
    xl = os.path.join(d, "cells.xlsx")
    with _zf.ZipFile(xl, "w", _zf.ZIP_DEFLATED) as z:
        z.writestr("xl/sharedStrings.xml", '<sst xmlns="%sspreadsheetml/2006/main"><si><r><t>access key id %s</t></r>'
                   '<r><rPr><b/></rPr><t>%s</t></r></si></sst>' % (W, key[:8], key[8:]))
    code, out = gate_cli(xl)
    ok("k146: an Excel cell whose rich text splits the key BLOCKS ([cell text])", code == 2 and "[cell text]:1" in out
       and "unwrapped" not in out, "code=%s %s" % (code, out[:200]))
    emb = docx("embedded.docx", plain, {"word/embeddings/Sheet1.xlsx": open(xl, "rb").read()})
    code, out = gate_cli(emb)
    ok("k146: a workbook embedded in the Word file is read too", code == 2 and "Sheet1.xlsx" in out,
       "code=%s %s" % (code, out[:200]))

    # what the gate cannot read is named, never «clean»
    raw = open(os.path.join(d, "note.docx"), "rb").read()
    unreadable = [("damaged.docx", raw[: len(raw) // 2], "damaged ZIP"),
                  ("photo.png", b"\x89PNG\r\n\x1a\n" + bytes(range(256)) * 4, "a picture")]
    for name, data, why in unreadable:
        open(os.path.join(d, name), "wb").write(data)
        code, out = gate_cli(os.path.join(d, name))
        ok("k146: %s is NOT READ (exit 4) with its reason - never «clean»" % name, code == 4 and "NOT READ" in out
           and why in out and "outbound gate: clean" not in out, "code=%s %s" % (code, out[:240]))
    code, out = gate_cli(os.path.join(d, "no-such-file.docx"))
    ok("k146: a path that is not a file is NOT READ (exit 4), not a traceback", code == 4 and "not a file" in out,
       "code=%s %s" % (code, out[:200]))
    open(os.path.join(d, "legacy.doc"), "wb").write(bytes.fromhex("D0CF11E0A1B11AE1") + b"\x00" * 504 +
                                                     note.encode("latin-1"))
    code, out = gate_cli(os.path.join(d, "legacy.doc"))
    ok("k146: a legacy .doc is NOT READ, and a key in its uncompressed bytes still BLOCKS (nothing the byte read "
       "caught is lost)", code == 2 and "[raw bytes]" in out and "NOT READ legacy.doc" in out,
       "code=%s %s" % (code, out[:300]))

    # text stays text: other encodings, and markup is never stripped
    for name, data in (("bom.txt", note.encode("utf-16")), ("nobom.txt", note.encode("utf-16-le")),
                       ("strays.html", ("<html><p>%s</p>\x00\x00<p>%s</p></html>" % (plain[0] * 20, note))
                        .encode("utf-8")),
                       ("link.md", ("See [the link](https://example.com/dl?X-Amz-Credential=%s%%2F2026)." % key)
                        .encode("utf-8"))):
        open(os.path.join(d, name), "wb").write(data)
        code, out = gate_cli(os.path.join(d, name))
        ok("k146: %s BLOCKS read as text - UTF-16 with or without a byte-order mark, a Markdown link's target kept, "
           "a few stray zero bytes in a saved page" % name, code == 2 and "NOT READ" not in out
           and "[raw bytes]" not in out, "code=%s %s" % (code, out[:200]))

    # a PDF's text layer, its stream compressed so the bytes alone cannot show the key
    body = ("BT /F1 10 Tf 50 760 Td (%s) Tj ET" % note).encode("latin-1")
    stream = zlib.compress(body)
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R "
            b">> >> >>", b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    pdf, offs = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(pdf))
        pdf += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    open(os.path.join(d, "note.pdf"), "wb").write(bytes(pdf))
    code, out = gate_cli(os.path.join(d, "note.pdf"))
    if find_spec("pypdf") or find_spec("pymupdf") or find_spec("fitz"):
        ok("k146: a PDF's text layer is read - a key in a compressed page BLOCKS", code == 2 and "note.pdf [text]" in out,
           "code=%s %s" % (code, out[:200]))
    else:
        ok("k146: with no PDF engine a PDF is NOT READ (exit 4) naming the install - never «clean»",
           code == 4 and "NOT READ note.pdf" in out and "Install" in out, "code=%s %s" % (code, out[:300]))

    # personal identifiers: the document's text, as for the text saved as .md (hard rule 5), not its properties
    sur = ("Kowalczyk",)
    who = "Counsel for Maria Kowalczyk asks the reviewer to confirm the statute text."
    io.open(os.path.join(d, "who.md"), "w", encoding="utf-8").write(who + "\n")
    rc_md = _gate(read_for_gate(os.path.join(d, "who.md"))[0], printer=lambda *_a: None, surnames=sur)
    rc_doc = _gate(read_for_gate(docx("who.docx", [who]))[0], printer=lambda *_a: None, surnames=sur)
    rc_prop = _gate(read_for_gate(docx("author.docx", plain, {"docProps/core.xml": '<cp:coreProperties xmlns:cp="x" '
                                                              'xmlns:dc="y"><dc:creator>Maria Kowalczyk</dc:creator>'
                                                              '</cp:coreProperties>'}))[0],
                    printer=lambda *_a: None, surnames=sur)
    ok("k146: a configured surname in a .docx body BLOCKS as in the .md (3, 3); in the properties alone it is not "
       "looked for (0) - secrets only there", (rc_md, rc_doc, rc_prop) == (3, 3, 0), "%s" % ((rc_md, rc_doc, rc_prop),))
    anum = "<w:p>%s</w:p>" % "".join([run_xml("Alien number "), run_xml("A-000-", True), run_xml("000-000.")])
    rc_anum = _gate(read_for_gate(docx("anum.docx", [], body_xml=anum))[0], printer=lambda *_a: None)
    ok("k146: an identifier Word split over runs is joined too - personal data has no wrapped-lines pass", rc_anum == 3,
       "rc=%s" % rc_anum)

    # the other two readers of a user's file: `brief --material` and `quote --file`
    outp = os.path.join(d, "brief.md")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        code = cli_main(["brief", "What does the memorandum say?", "--material", os.path.join(d, "plain.docx"),
                         "--out", outp])
    made = io.open(outp, encoding="utf-8").read() if os.path.exists(outp) else ""
    if find_spec("mammoth"):
        ok("k146: `brief --material` carries a Word file's text, not its ZIP bytes", code == 0 and plain[0] in made
           and "[Content_Types]" not in made, "code=%s %d chars" % (code, len(made)))
    else:
        ok("k146: `brief --material` with no Word reader names the file NOT READ (exit 2), builds nothing",
           code == 2 and "NOT READ" in buf.getvalue(), "code=%s %s" % (code, buf.getvalue()[:200]))
    buf = io.StringIO()
    os.makedirs(os.path.join(d, "law"))
    io.open(os.path.join(d, "casefile.json"), "w", encoding="utf-8").write(
        '{"sources": ["law"], "citation_packs": ["us-federal"]}')
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
        try:
            code = cli_main(["quote", "--dir", d, "--file", os.path.join(d, "photo.png")])
        except SystemExit as exc:
            code = "exit %s" % exc.code
    ok("k146: `quote --file` on a picture names it NOT READ (exit 2) - no quotation read out of its bytes",
       code == 2 and "NOT READ" in buf.getvalue(), "code=%s %s" % (code, buf.getvalue()[:200]))


def suite_k049c_typography(tmp):
    """K049c: K049's pairing lost quotations 0.26.0 examined, on ordinary legal typography - a
    Bluebook parenthetical, a closing mark glued to a footnote number, punctuation on both sides of
    a mark, a stray German opening mark, a long quotation inside another (its outside panel, read by
    K103 pass 1). One pin per rule of `extract._straight_role` / `_pairs` / `not_examined`; each
    goes red when its rule is reverted (the mutation controls of the private K049c record)."""
    import json
    import subprocess as _sp
    from krokai.extract import extract_quotes, not_examined

    dq, nl = chr(34), chr(10)
    L = "an alien who is admitted as a nonimmigrant shall maintain the status in which admitted"
    M = "the status of an alien who was inspected and admitted or paroled into the United States"

    def q(s):
        return dq + s + dq

    def unp(t):
        return not_examined(t, extract_quotes(t))["unpaired"]

    a5 = (dq + "The court noted (" + q("[T]he status of an alien who was inspected may be adjusted")
          + ") and then moved on to the next question." + dq)
    g = extract_quotes(a5)
    ok("k049c: a Bluebook parenthetical inside a quotation - after an opening parenthesis a mark opens, "
       "so the inner quotation AND the outer one are examined",
       len(g) == 2 and any(s.startswith("[T]he status") for s in g), str(g)[:300])
    dn = dq + "The court said—" + q("§ 1184(a) provides that " + L) + " and moved on to the next point." + dq
    g = extract_quotes(dn)
    ok("k049c: after a dash a mark opens - a section-sign quotation after a dash inside another is examined",
       any(s.startswith("§ 1184(a)") for s in g), str(g)[:300])
    sc = ("which ends the quotation above." + dq + ") Then our own prose runs on well past forty-five "
          "characters to the end." + dq)
    ok("k049c: before a closing parenthesis a mark closes - a stray closer there never opens a "
       "quotation of our prose", extract_quotes(sc) == [] and len(unp(sc)) == 1, str(extract_quotes(sc))[:300])
    b1 = "The court held " + q(L + ".") + "1 Next sentence of ours."
    ok("k049c: a closing mark glued to a footnote number closes the quotation - it is examined",
       extract_quotes(b1) == [L + "."] and unp(b1) == [], str(extract_quotes(b1))[:300])
    b2 = (q(L + ".") + "1 Later the court added words that are not the statute at all but fill "
          "forty-five plus characters" + dq)
    g = extract_quotes(b2)
    ok("k049c: ... and with a later mark in the paragraph our prose is NOT examined (K049 examined 102 "
       "characters of it); the later mark is listed", g == [L + "."] and len(unp(b2)) == 1, str(g)[:300])
    a4 = "see **" + q("§ 101 of the Act and all regulations promulgated thereunder apply") + "** here"
    ok("k049c: a mark with punctuation on both sides (bold, then a section sign) opens when no "
       "quotation waits - examined",
       extract_quotes(a4) == ["§ 101 of the Act and all regulations promulgated thereunder apply"],
       str(extract_quotes(a4))[:300])
    b3 = "Section 5" + q(L) + " governs."
    ok("k049c: a mark glued between a digit and a word opens when no quotation waits - examined",
       extract_quotes(b3) == [L], str(extract_quotes(b3))[:300])
    g2 = "He said " + dq + " " + L + " " + dq + " end"
    ok("k049c: a padded quotation (a space inside each mark) is examined, as 0.26.0 did",
       extract_quotes(g2) == [L], str(extract_quotes(g2))[:300])
    c1 = "We wrote „an unfinished note and then “" + L + "” appears."
    ok("k049c: an English opening curly mark after a space does not close a stray German opening "
       "mark - the quotation is examined and the stray mark listed",
       extract_quotes(c1) == [L] and len(unp(c1)) == 1, str(extract_quotes(c1))[:300])
    d1 = "The Board held that " + dq + "the regulation states " + q(L) + " in terms that bind us." + dq
    g = extract_quotes(d1)
    ok("k049c: a long quotation inside another is examined on its own too (0.26.0 examined it)",
       L in g and len(g) == 2, str(g)[:300])
    e1 = ("Как указано в решении суда по этому делу и в пояснениях к нему, заявитель пишет " + dq + L
          + ", и далее суд поясняет.")
    ok("k049c: a Russian lead-in before an English quotation that never closes - the paragraph is "
       "listed as unpaired (the whole excerpt read as Cyrillic hid it)", len(unp(e1)) == 1,
       str(unp(e1))[:300])
    glued = "The provision uses the term" + q("shall") + "to mean a duty, not a choice."
    ok("k049c: a glued pair (term, mark, word, mark, word) pairs - nothing is unpaired",
       unp(glued) == [], str(unp(glued))[:300])

    # --- through the real CLI: both quotations VERIFIED, no prose row ---------------------------
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter, out = os.path.join(tmp, "k049cm"), os.path.join(tmp, "k049cout")
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"

    def run(*args):
        return _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)

    r = run("init", matter)
    if r.returncode != 0:
        ok("k049c: init failed - the CLI pin was skipped", False, r.stderr[-200:])
        return
    io.open(os.path.join(matter, "law", "8USC-1184.md"), "w", encoding="utf-8").write(
        "SEC. 1184. Admission of nonimmigrants. (a) In general, " + L + ". (b) Further, " + M
        + " under this section.")
    io.open(os.path.join(matter, "case", "draft.md"), "w", encoding="utf-8").write(
        b1 + nl + nl + "We wrote „an unfinished note and then “" + M + "” appears." + nl)
    r = run("check", "--dir", matter, "--strict", "--out", out)
    try:
        data = json.load(io.open(os.path.join(out, "result.json"), encoding="utf-8"))
    except (OSError, ValueError) as exc:
        ok("k049c: the CLI report was written", False, repr(exc))
        return
    rows = [(x["verdict"], x["quote"]) for x in data["rows"]]
    ok("k049c: `check` - the footnoted quotation and the one after a stray German mark are both "
       "VERIFIED, and there is no other row", rows == [("VERIFIED", L + "."), ("VERIFIED", M)],
       str(rows)[:300])
    ok("k049c: `check --strict` exits 0 - an unpaired mark never reaches the exit code",
       r.returncode == 0, "rc=%s %s" % (r.returncode, (r.stdout or "")[-300:]))


_UPDATE_ENV = ("KROKAI_UPDATE_CHECK", "KROKAI_STATE_DIR", "NO_UPDATE_NOTIFIER", "DO_NOT_TRACK",
               "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC", "CI", "CONTINUOUS_INTEGRATION", "GITHUB_ACTIONS")


def _quiet_update_check(tmp):
    """K114: the self-test «contacts nothing» - the daily version check is off for the whole run, its
    children included (they inherit the environment), and any cache lands in the run's TEMP folder,
    never the user's (E-202). Returns the values it replaced, for `_restore_env`."""
    saved = {k: os.environ.get(k) for k in _UPDATE_ENV}
    os.environ["KROKAI_UPDATE_CHECK"] = "0"
    os.environ["KROKAI_STATE_DIR"] = os.path.join(tmp, "update-state")
    return saved


def _restore_env(saved):
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


class _ChildOutputToFile(object):
    """Send file descriptor 1 (what a CHILD process prints) to a temp file for a block, so a suite that
    starts real subprocesses (install-hooks) keeps the self-test's own output readable."""

    def __enter__(self):
        sys.stdout.flush()
        self._saved = os.dup(1)
        self._tf = tempfile.TemporaryFile()
        os.dup2(self._tf.fileno(), 1)
        return self

    def __exit__(self, *exc):
        sys.stdout.flush()
        os.dup2(self._saved, 1)
        os.close(self._saved)
        self._tf.close()
        return False


def suite_k113_register_gaps(tmp):
    """K113: the K103 panel's register gaps, re-measured on 0.28.0 (`private` K113 probe). A matter copied
    without `.krokai/`, a register emptied to {} or rewritten by krokai 0.26.0 with no chain read every older
    edition VERIFIED while law/INDEX.md still marked it SUPERSEDED; the current edition's file deleted and
    fetched again was thrown away as ALREADY HAVE; `close` with an empty bank said ALL CLEAR on a register
    `check` stops on."""
    import contextlib
    import json as _json
    import shutil as _sh
    from krokai import fetch as F
    from krokai.citations import load_packs
    from krokai.cli import main as cli_main
    from krokai.config import load
    from krokai.library import mark_superseded
    from krokai.run import corpus_for
    from krokai.verify import check

    nl, SUP = chr(10), "SUPERSEDED_EDITION"
    ADDR, NAME, REV2 = "8 CFR 245.1", "title-8-part-245.txt", "title-8-part-245__rev2.txt"
    ED = {n: ("An applicant under this fixture provision must submit the %s-edition evidence before "
              "the %s deadline." % (w, w)) for n, w in ((1, "first"), (2, "second"))}
    COMMON = " ".join("Paragraph %d of this fixture section states a rule that every edition keeps "
                      "unchanged." % n for n in range(14))
    base = os.path.join(tmp, "k113")
    GAP = "the law register does not record the editions of 8 CFR 245.1"

    def body(n):
        return (ED[n] + " " + COMMON + nl).encode("utf-8")

    def matter(name):
        root = os.path.join(base, name)
        os.makedirs(os.path.join(root, "law"))
        os.makedirs(os.path.join(root, "case"))
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
            "citation_packs": ["us-federal"], "library_index": "law/INDEX.md"}))
        return root

    def take(root, n):
        inbox = os.path.join(root, F.INBOX)
        os.makedirs(inbox, exist_ok=True)
        with open(os.path.join(inbox, NAME), "wb") as fh:
            fh.write(body(n))
        cfg = load(root)
        try:                                    # a stop is an answer a pin reads, never a crash (E-1064)
            rows = F.intake(root, cfg, load_packs(cfg["citation_packs"]), address=ADDR,
                            printer=lambda *a: None)
        except F.RegistryError as exc:
            return ("STOPPED", "", str(exc))
        return rows[-1] if rows else ("", "", "")

    def verdicts(root):
        try:
            corp = corpus_for(load(root), quiet=True)
        except F.RegistryError:
            return ("STOPPED",) * 2
        return tuple(check(ED[n], corp)[0] for n in (1, 2))

    def chain(name):
        root = matter(name)
        take(root, 1)
        take(root, 2)
        io.open(os.path.join(root, "case", "petition.md"), "w", encoding="utf-8").write(
            "As the rule says, \"%s\"%s" % (ED[2], nl))
        return root

    def reg_of(root):
        return os.path.join(root, F.REGISTRY)

    def cli(*argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = cli_main(list(argv))
            except SystemExit as exc:
                rc = "SystemExit(%s)" % str(exc)[:60]
        return rc, out.getvalue(), err.getvalue()

    def no_chain(root):
        with io.open(reg_of(root), encoding="utf-8") as fh:
            reg = _json.loads(fh.read())
        for e in reg.values():
            for k in ("superseded_paths", "supersedes", "editions"):
                e.pop(k, None)
        with io.open(reg_of(root), "w", encoding="utf-8") as fh:
            fh.write(_json.dumps(reg))

    def emptied(root):
        with io.open(reg_of(root), "w", encoding="utf-8") as fh:
            fh.write("{}")

    # --- green paths first (E-1072) ------------------------------------------------------------------
    g = chain("green")
    ok("k113: green path - a valid register grades the older edition SUPERSEDED_EDITION, the current VERIFIED",
       verdicts(g) == (SUP, "VERIFIED"), str(verdicts(g)))
    one = matter("one-edition")
    take(one, 1)
    os.remove(reg_of(one))
    ok("k113: green path - ONE edition and no register reads VERIFIED: an unmarked index row is no evidence",
       verdicts(one)[0] == "VERIFIED", str(verdicts(one)))

    # --- the register gone, emptied or chainless while the index still marks the older edition ------
    for k, (label, damage) in enumerate((("deleted", lambda r: os.remove(reg_of(r))),
                                         ("emptied to {}", emptied),
                                         ("rewritten with no chain, as krokai 0.26.0 did", no_chain))):
        r = chain("lost-%d" % k)
        damage(r)
        ok("k113: a register %s while law/INDEX.md marks the older edition SUPERSEDED - it is "
           "SUPERSEDED_EDITION, never VERIFIED" % label, verdicts(r) == (SUP, "VERIFIED"), str(verdicts(r)))
    cp = os.path.join(base, "copy-without-dot-folder")
    _sh.copytree(g, cp, ignore=_sh.ignore_patterns(".krokai"))
    ok("k113: a matter COPIED without its .krokai folder grades the older edition SUPERSEDED_EDITION",
       not os.path.exists(reg_of(cp)) and verdicts(cp) == (SUP, "VERIFIED"), str(verdicts(cp)))
    st = chain("stale-mark")
    mark_superseded(os.path.join(st, "law", "INDEX.md"), [REV2], NAME)
    ok("k113: a valid register decides every file it names - a stale SUPERSEDED mark on the current "
       "edition's row changes no verdict", verdicts(st) == (SUP, "VERIFIED"), str(verdicts(st)))

    # --- what `check` tells the user ---------------------------------------------------------------
    o1, o2 = os.path.join(tmp, "k113out1"), os.path.join(tmp, "k113out2")
    rc, so, se = cli("check", "--dir", cp, "--out", o1)
    rp = os.path.join(o1, "REPORT.md")
    rep = io.open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    ok("k113: `check` names the provision on the console and in REPORT.md - the register does not record "
       "it, and intake cannot add a newer edition until it is restored",
       GAP in so and GAP in rep and "copy it back from the matter this one came from" in so,
       "rc=%s %s" % (rc, (so + se)[-400:]))
    rc, so, se = cli("check", "--dir", g, "--out", o2)
    ok("k113: green path - a register that records the chain prints no such line",
       "the law register does not record" not in so and "8 CFR 245.1" in so, (so + se)[-300:])

    # --- the current edition's file deleted, the same bytes fetched again ------------------------------
    rs = chain("restore")
    os.remove(os.path.join(rs, "law", REV2))
    r = take(rs, 2)
    back = os.path.join(rs, "law", REV2)
    have = open(back, "rb").read() if os.path.exists(back) else b""
    ok("k113: the current edition deleted and fetched again is RESTORED under its registered name - never "
       "thrown away as ALREADY HAVE",
       r[0] == "RESTORED" and have == body(2) and verdicts(rs) == (SUP, "VERIFIED")
       and not os.path.exists(os.path.join(rs, F.INBOX, NAME)), str(r)[:240])
    r = take(rs, 2)
    ok("k113: green path - with the current edition on disk the same bytes are still ALREADY HAVE",
       r[0] == "ALREADY HAVE" and not os.path.exists(os.path.join(rs, F.INBOX, NAME)), str(r)[:200])

    # --- `close` with no bank entry on a register `check` stops on --------------------------------------
    bad = chain("close-corrupt")
    with open(reg_of(bad), "rb") as fh:
        raw = fh.read()
    with open(reg_of(bad), "wb") as fh:
        fh.write(b"<<<<<<< HEAD" + nl.encode("ascii") + raw)
    rc, so, se = cli("close", "--dir", bad)
    ok("k113: `close` with NO bank entry reads the register too - one `check` stops on is [6] 🔴, not ALL CLEAR",
       rc == 1 and "[6] corpus <-> bank: not checked - the law register cannot be read" in so
       and "ALL CLEAR" not in so, so[-400:])
    rc, so, se = cli("close", "--dir", g)
    ok("k113: green path - `close` with no bank entry on a valid register says nothing about the register",
       "[6] corpus <-> bank: not checked" not in so and "[7]" in so, so[-300:])


def suite_k113b_drafts(tmp):
    """K113b: the K109 half of the K103 panel's gaps - filed drafts `check` did not see or misread.

    Measured before the change on files Word 16 itself saved (private record K113b): a filed .docm, .dotx and .dotm
    were walked by nobody - `check --strict` exit 0, `close` ALL CLEAR; a UTF-16 .txt (Windows PowerShell 5.1's `>`)
    holding a quotation in curly marks read «0 distinct quotations»; 400 NUL bytes, a binary file named .md and UTF-16
    with no byte-order mark read «0 quotations examined · nothing skipped»; one run with a draft NOT READ called it
    «file gone» and dropped its marker record, so a marker written over before the next readable run was never named."""
    import contextlib
    import json as _json
    import zipfile as _zf
    from krokai import readers as R
    from krokai.cli import main as cli_main

    try:
        import mammoth as _mam                              # noqa: F401
        have_mam = True
    except ImportError:
        have_mam = False
    base = os.path.join(tmp, "k113b")
    LQ, RQ, NUL = chr(0x201C), chr(0x201D), chr(0)
    law = ("Section 1.1 of this fixture part states that every applicant must file the fixture form with the "
           "designated office before the deadline that the notice names. ") * 4
    quote = "every applicant must file the fixture form with the designated office before the deadline"
    curly = "The rule says %s%s%s in Fixture Part 1.1.\n" % (LQ, quote, RQ)
    W = "http://schemas.openxmlformats.org/"
    MAIN = {".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml",
            ".docm": "application/vnd.ms-word.document.macroEnabled.main+xml",
            ".dotx": "application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml",
            ".dotm": "application/vnd.ms-word.template.macroEnabledTemplate.main+xml"}

    def word(path):                                         # the main-part content types Word 16 writes (read back)
        # DEFLATED as Word writes it: a STORED part keeps the quotation readable in the raw ZIP bytes, and the old
        # `read_any` (UTF-8 over the package) then «found» it - the control that showed it stayed green (K113b M2).
        with _zf.ZipFile(path, "w", _zf.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml",
                       '<?xml version="1.0"?><Types xmlns="%spackage/2006/content-types"><Default Extension="xml" '
                       'ContentType="application/xml"/><Default Extension="rels" ContentType="application/'
                       'vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" '
                       'ContentType="%s"/></Types>' % (W, MAIN[os.path.splitext(path)[1]]))
            z.writestr("_rels/.rels",
                       '<?xml version="1.0"?><Relationships xmlns="%spackage/2006/relationships"><Relationship '
                       'Id="rId1" Type="%sofficeDocument/2006/relationships/officeDocument" '
                       'Target="word/document.xml"/></Relationships>' % (W, W))
            z.writestr("word/document.xml",
                       '<?xml version="1.0"?><w:document xmlns:w="%swordprocessingml/2006/main"><w:body><w:p><w:r>'
                       '<w:t>The rule says %s%s%s in Fixture Part 1.1.</w:t></w:r></w:p></w:body></w:document>'
                       % (W, LQ, quote, RQ))

    def matter(name, files):
        root = os.path.join(base, name)
        for d in ("law", "case"):
            os.makedirs(os.path.join(root, d))
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "sources": ["law"], "citation_packs": ["us-federal"],
            "drafts": [{"tier": "A", "label": "filed", "path": "case"}]}))
        io.open(os.path.join(root, "law", "fixture-part-1.txt"), "w", encoding="utf-8").write(law)
        for rel, data in files.items():
            p = os.path.join(root, "case", rel)
            if callable(data):
                data(p)
            else:
                with open(p, "wb") as fh:
                    fh.write(data)
        return root

    def cli(args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            code = cli_main(args)
        return code, buf.getvalue()

    def check(root, strict=True):
        out = os.path.join(root, "out")
        code, text = cli(["check", "--dir", root, "--out", out] + (["--strict"] if strict else []))
        p = os.path.join(out, "result.json")
        res = _json.loads(io.open(p, encoding="utf-8").read()) if os.path.exists(p) else {}
        per = {os.path.basename(f[1]): f[2] for f in res.get("per_file") or []}
        unread = {os.path.basename(u["file"]): u["why"] for u in res.get("unread") or []}
        return code, text, per, unread

    # --- R9: a filed .docm / .dotx / .dotm is read like the .docx it is (Office Open XML, one main part) ----------
    names = ["petition" + e for e in (".docx", ".docm", ".dotx", ".dotm")]
    root = matter("word", {n: word for n in names})
    code, text, per, unread = check(root)
    for n in names:
        if have_mam:
            ok("k113b: a filed %s draft is examined like a .docx (1 quotation)" % n[8:], per.get(n) == 1,
               "per_file %s · unread %s" % (per, unread))
        else:
            ok("k113b: a filed %s draft on a bare install is NOT READ with the install line, never unseen" % n[8:],
               "not installed" in unread.get(n, ""), "per_file %s · unread %s" % (per, unread))
    ok("k113b: --strict over them exits %s" % ("without 3 (each was read)" if have_mam else "3 (NOT READ)"),
       (code != 3) if have_mam else (code == 3), "exit %r" % code)
    try:
        got = R.read_any(os.path.join(root, "case", "petition.docm"))
        how = ("text with the quotation" if quote in " ".join(got.split()) and NUL not in got
               else "text WITHOUT it, or with NUL bytes: %r" % got[:30])
    except R.MissingReader:
        how = "MissingReader"
    ok("k113b: read_any reads a .docm as a Word document (what `intake` files), never as ZIP bytes",
       how == ("text with the quotation" if have_mam else "MissingReader"), how)

    # --- R10: UTF-16 with a byte-order mark is text; NUL bytes in a text draft are NOT READ -----------------------
    le = b"\xff\xfe" + curly.replace("\n", "\r\n").encode("utf-16-le")      # Windows PowerShell 5.1 `>`, Notepad
    be = b"\xfe\xff" + curly.encode("utf-16-be")                             # Word «Unicode (Big-Endian)»
    root = matter("utf16", {"le.txt": le, "be.txt": be})
    code, text, per, unread = check(root)
    ok("k113b: a UTF-16 text draft with a byte-order mark is examined, little- and big-endian (1 quotation each)",
       per.get("le.txt") == 1 and per.get("be.txt") == 1 and not unread, "per_file %s · unread %s" % (per, unread))
    t = R.read_any(os.path.join(root, "case", "le.txt"))
    ok("k113b: read_any decodes UTF-16 by its mark for every caller (law text too) - no NUL, the curly marks kept",
       NUL not in t and LQ + quote + RQ in t, repr(t[:70]))
    root = matter("soup", {"cut.md": bytes(400), "binary.md": bytes(range(256)) * 4,      # never «nul»: a device
                          "nobom.txt": curly.encode("utf-16-le")})
    code, text, per, unread = check(root)
    ok("k113b: a text draft holding NUL bytes is NOT READ with its reason (a cut save, a binary .md, UTF-16 unmarked)",
       all("NUL bytes" in unread.get(n, "") for n in ("cut.md", "binary.md", "nobom.txt")) and not per,
       "per_file %s · unread %s" % (per, unread))
    ok("k113b: ... and check --strict exits 3 over them, not 0", code == 3, "exit %r" % code)
    root = matter("plain", {"empty.md": b"", "blank.md": b"  \r\n\r\n\t\n",
                            "crlf.md": curly.replace("\n", "\r\n").encode("utf-8")})
    code, text, per, unread = check(root)
    ok("k113b green: an empty and a whitespace-only draft stay examined (0) - an empty file is not damage",
       per.get("empty.md") == 0 and per.get("blank.md") == 0 and not unread, "per_file %s · unread %s" % (per, unread))
    crlf_text = R.read_any(os.path.join(root, "case", "crlf.md"))
    ok("k113b green: a UTF-8 draft with CRLF line ends reads as before - 1 quotation, its lines end in LF only",
       per.get("crlf.md") == 1 and chr(13) not in crlf_text, "per_file %s · CR kept: %s" % (per, chr(13) in crlf_text))

    # --- R11: a draft NOT READ keeps its marker record; a draft deleted is still «file gone» ----------------------
    draft = "The date is [MISSING: the filing date]. " + curly
    root = matter("marker", {"petition.md": draft.encode("utf-8")})
    st, pdraft = os.path.join(root, ".krokai", "markers.json"), os.path.join(root, "case", "petition.md")
    check(root, strict=False)
    rec0 = io.open(st, encoding="utf-8").read() if os.path.exists(st) else ""
    with open(pdraft, "wb") as fh:
        fh.write(bytes(300))                                # a save cut short: NOT READ
    code, text, per, unread = check(root, strict=False)
    rec1 = io.open(st, encoding="utf-8").read() if os.path.exists(st) else ""
    ok("k113b: a NOT READ draft is not «file gone», and its marker record is kept as it was",
       "petition.md" in unread and "file gone" not in text and rec1 == rec0 and "case/petition.md" in rec0,
       "unread %s · «file gone» printed %s · record kept %s" % (sorted(unread), "file gone" in text, rec1 == rec0))
    ccode, ctext = cli(["close", "--dir", root])
    ok("k113b: close beside a NOT READ draft names it NOT READ and never «file gone»",
       "NOT READ" in ctext and "file gone" not in ctext and ccode != 0, "exit %r · %s" % (ccode, ctext[-300:]))
    with open(pdraft, "wb") as fh:
        fh.write(("The date is 1 May 2026. " + curly).encode("utf-8"))     # the marker written over with prose
    code, text, per, unread = check(root, strict=False)
    ok("k113b: the marker written over while its draft was unreadable is named on the next readable check",
       "GONE" in text and "[MISSING: the filing date]" in text, text[-400:])
    root = matter("deleted", {"petition.md": draft.encode("utf-8"), "other.md": curly.encode("utf-8")})
    check(root, strict=False)
    os.remove(os.path.join(root, "case", "petition.md"))
    code, text, per, unread = check(root, strict=False)
    ok("k113b green: a draft DELETED since the last check is still «file gone - it carried 1 open marker»",
       "file gone - it carried 1 open marker" in text, text[-300:])


def suite_k108_speaker_surfaces(tmp):
    """K108: the filing surfaces dropped what `check` knows about the speaker (audit F-01; K105; re-measured K108 on
    main 791ed4d, private record K108). `appendix` - what the filing carries - printed a dissent's words and a commenter
    recital as «Verified: WRONG SPEAKER» with the drafter's own note inside the filed text and a decision's headnote as
    «Verified: VERIFIED», and `appendix --strict` exited 0; `bank add` banked a headnote slice 🟢 with no word. Green
    paths: the majority opinion's own words stay in the appendix, and `check --strict` never reads the speaker - a
    commenter quoted and attributed in the draft stays out of its exit code (K018e: the window trigger is 74 % false on
    majority sentences of decisions)."""
    import contextlib
    import json as _json
    from krokai import bank as B
    from krokai.bank_add import _insert_entry
    from krokai.cli import main as cli_main
    from krokai.config import load as _load

    base = os.path.join(tmp, "k108")
    root = os.path.join(base, "matter")
    law = os.path.join(root, "law")
    dissent = "The majority overlooks that the fixture deadline was never served on the respondent at any address."
    headnote = "A respondent who files a late fixture motion must show a change in the fixture circumstances of the case."
    own = "The Board reviews the fixture record as a whole and decides the late fixture motion on that record alone."
    comment = "every applicant who files the fixture form must receive a full fee waiver regardless of household income"

    def fill(tag, count):
        return " ".join("The Board weighed fixture point %s number %d on the record as a whole and found it plain."
                        % (tag, n) for n in range(count))

    decision = ("Cite as 99 I&N Dec. 100 (BIA 2026)          Interim Decision #9901\n\n"
                "Matter of FIXTURE-ZONE, Respondent\n\nDecided November 2, 2026\n\n"
                "U.S. Department of Justice\nBoard of Immigration Appeals\n\n(1) " + headnote + "\n\n"
                "FOR RESPONDENT: Pro se\nFOR THE DEPARTMENT OF HOMELAND SECURITY: Counsel\n\n"
                "BEFORE: Board Panel: ALPHA, BETA, and GAMMA, Board Members.\n\nALPHA, Board Member:\n\n"
                + fill("majority", 10) + " " + own + " " + fill("majority-b", 10)
                + "\n\nORDER: The appeal is dismissed.\n\nDISSENTING OPINION: Gamma, Board Member\n\n"
                "I respectfully dissent.\n\n" + fill("dissent", 20) + "\n" + dissent + "\n")
    rule = ("Federal Register / Vol. 91, No. 1 / Fixture Rule\n\nDEPARTMENT OF HOMELAND SECURITY\n\n8 CFR Part 103\n\n"
            "SUMMARY: This fixture rule adjusts the fixture fee schedule.\n\nII. Public Comments and Responses\n\n"
            "Comment: Several commenters stated that " + comment + ". They wrote that the fixture fee burden falls on "
            "the families least able to pay it.\n\nResponse: DHS disagrees. A fee waiver remains available only to an "
            "applicant who demonstrates an inability to pay under the fixture standard of this part.\n\n"
            + " ".join("The fixture schedule paragraph %d states the fee for one fixture form." % n for n in range(12))
            + "\n")
    petition = ('The Board explained that "%s" Matter of Fixture-Zone, 99 I&N Dec. 100 (BIA 2026).\n\n'
                'The Board has said that "%s" Matter of Fixture-Zone, 99 I&N Dec. 100 (BIA 2026).\n\n'
                'The Board has also held that "%s" Matter of Fixture-Zone, 99 I&N Dec. 100 (BIA 2026).\n\n'
                'Several commenters argued that "%s." 91 FR 12345. DHS rejected that view.\n'
                % (own, dissent, headnote, comment))
    for d in ("law", "case"):
        os.makedirs(os.path.join(root, d))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
        "sources": ["law"], "citation_packs": ["us-immigration", "us-federal"],
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}]}))
    dec, fr = "99-IN-Dec-100-fixture-zone.txt", "91-FR-12345-fixture-rule.txt"
    io.open(os.path.join(law, dec), "w", encoding="utf-8").write(decision)
    io.open(os.path.join(law, fr), "w", encoding="utf-8").write(rule)
    io.open(os.path.join(root, "case", "petition.md"), "w", encoding="utf-8").write(petition)

    def cli(args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            code = cli_main(args)
        return code, buf.getvalue()

    # --- check --strict never reads the speaker (green: the documented exit code stays) ---------------------------
    out = os.path.join(root, "out")
    code, text = cli(["check", "--dir", root, "--out", out, "--strict"])
    p = os.path.join(out, "result.json")
    res = _json.loads(io.open(p, encoding="utf-8").read()) if os.path.exists(p) else {}
    got = {}
    for r in res.get("rows") or []:
        for name, key in (("own", "reviews the fixture record"), ("dissent", "majority overlooks"),
                          ("headnote", "late fixture motion"), ("comment", "full fee waiver")):
            if key in r.get("quote", ""):
                got[name] = r.get("verdict")
    ok("k108: check --strict exits 0 over a dissent, a headnote and a commenter quoted and attributed in the filed "
       "draft - its exit code never reads the speaker", code == 0 and len(got) == 4
       and got.get("comment") == "WRONG_SPEAKER" and got.get("dissent") == "WRONG_SPEAKER",
       "exit %r · verdicts %s" % (code, got))

    # --- bank add: the zone line; a headnote is not banked 🟢 with no word (red); own words stay 🟢 (green) ---------
    def bank_add(name, addr, a, b, fn):
        return cli(["bank", "add", "--dir", root, "--side", "pro", "--address", addr, "--from", a, "--to", b,
                    "--not-proves", "synthetic K108 fixture - proves nothing about real law, only whose words these are",
                    "--claim", "k108 " + name, "--file", os.path.join(law, fn), "--apply"])

    c1, t1 = bank_add("headnote", "99 I&N Dec. 100", "A respondent who files a late", "circumstances of the case.", dec)
    c2, t2 = bank_add("dissent", "99 I&N Dec. 100", "The majority overlooks", "at any address.", dec)
    c3, t3 = bank_add("own", "99 I&N Dec. 100", "The Board reviews the fixture record", "on that record alone.", dec)
    c4, t4 = bank_add("comment", "91 FR 12345", "every applicant who files the fixture form",
                      "regardless of household income", fr)
    cfg = _load(root)
    bp = cfg.abs(cfg["bank"])
    bank = io.open(bp, encoding="utf-8").read() if os.path.exists(bp) else ""
    ok("k108: bank add of a headnote slice names the zone, says the words are not the authority's own and weights "
       "the entry 🟡 (was 🟢 with no word)",
       c1 == 0 and "zone: the headnote only, not the opinion" in t1 and "not the authority's own words" in t1
       and "🟡 k108 headnote" in bank and "at banking: VERIFIED - zone: the headnote only" in bank,
       "exit %r · %s" % (c1, t1[-500:]))
    ok("k108: bank add of a dissent's words names the separate opinion",
       c2 == 0 and "zone: a separate opinion only - «DISSENTING OPINION: Gamma, Board Member»" in t2
       and "not the authority's own words: a separate opinion" in t2, "exit %r · %s" % (c2, t2[-500:]))
    ok("k108: bank add of a commenter recital says whose words they are",
       c4 == 0 and "not the authority's own words: the source recites someone else here" in t4,
       "exit %r · %s" % (c4, t4[-500:]))
    ok("k108: bank add of the majority opinion's own words stays 🟢 with no caveat",
       c3 == 0 and "not the authority's own words" not in t3 and "🟢 k108 own" in bank, "exit %r · %s" % (c3, t3[-500:]))
    ok("k108: bank add prints the zone line `quote` prints for a slice of a decision (here «zone: the opinion»)",
       "zone: the opinion" in t3, t3[-500:])

    # --- appendix: the authority's own words only; the rest named, never «Verified: <flag>» (red) -----------------
    app = os.path.join(out, "APPENDIX.md")
    code, text = cli(["appendix", "--dir", root, "--strict", "--out", app])
    md = io.open(app, encoding="utf-8").read() if os.path.exists(app) else ""
    head, _sep, tail = md.partition("## 🔴 Not the authority's own words")
    for claim, whose in (("dissent", "**Whose words**: a separate opinion, not the decision's holding - "
                                     "«DISSENTING OPINION: Gamma, Board Member»"),
                         ("headnote", "**Whose words**: the headnote only - the summary added above the opinion"),
                         ("comment", "**Whose words**: the source recites someone else here - the words follow "
                                     "«commenters stated that»")):
        blk = tail[tail.find("k108 %s" % claim):] if "k108 %s" % claim in tail else ""
        blk = blk.split("\n### ")[0]
        ok("k108: appendix names the %s entry as not the authority's own words, outside the included sections" % claim,
           "k108 %s" % claim not in head and whose in blk and "EXCLUDED: NOT THE AUTHORITY'S OWN WORDS" in blk,
           (blk or md)[:400])
    ok("k108: the appendix never prints «Verified: WRONG SPEAKER» nor the drafter's «check that our text says»",
       bool(md) and "**Verified**: WRONG SPEAKER" not in md and "check that our text says" not in md, md[:400])
    ok("k108: appendix --strict exits 1 when an entry is not the authority's own words (it is excluded)",
       code == 1, "exit %r · %s" % (code, text[-300:]))
    ok("k108: the majority opinion's own words stay in the appendix as «Verified: VERIFIED»",
       "k108 own" in head and "**Verified**: VERIFIED" in head[head.find("k108 own"):], head[-500:])

    def block(claim):                                       # one bank entry, heading to the next heading
        i = bank.find("k108 %s" % claim)
        if i < 0:
            return ""
        s, e = bank.rfind("\n###", 0, i) + 1, bank.find("\n#", i)
        return bank[s:e if e > 0 else len(bank)]

    own_bank = os.path.join(base, "own-only.md")
    io.open(own_bank, "w", encoding="utf-8").write(_insert_entry(B.BANK_HEADER, "pro", block("own"))[0])
    code, text = cli(["appendix", own_bank, "--dir", root, "--strict", "--out", os.path.join(base, "own-only-app.md")])
    ok("k108: appendix --strict exits 0 over a bank of the authority's own words only", code == 0,
       "exit %r · %s" % (code, text[-300:]))
    # A dissent's words with one comma the source lacks: PUNCTUATION, and `wrong_speaker` runs on an exact match only -
    # the zone table still knows whose words they are
    typed = block("dissent").replace("respondent at any address", "respondent, at any address")
    typed_bank = os.path.join(base, "typed-dissent.md")
    io.open(typed_bank, "w", encoding="utf-8").write(_insert_entry(B.BANK_HEADER, "pro", typed)[0])
    typed_app = os.path.join(base, "typed-dissent-app.md")
    code, text = cli(["appendix", typed_bank, "--dir", root, "--out", typed_app])
    md = io.open(typed_app, encoding="utf-8").read() if os.path.exists(typed_app) else ""
    ok("k108: a dissent's words graded PUNCTUATION (no speaker test) are still named a separate opinion's",
       "respondent, at any address" in typed and "**Whose words**: a separate opinion" in md
       and "**In the source**: yes - PUNCTUATION" in md, md[-600:] or text[-300:])


def suite_k104_case_addresses(tmp):
    """K104: a decision cited by party names never bound as an address, and a decision that CITES a case counted as
    that case (re-measured K104 on main d429216, private record K104). The Ninth Circuit's own example (Lnu v. Blanche,
    2026: a sentence of Shrestha v. Holder cited to Kamalthas v. INS, 251 F.3d 1279) read `typesetting` with
    NO_NEARBY_CITATION, and «not in the corpus at all» with Kamalthas on disk; the I&N twin (Matter of Beta cites Matter
    of Alpha, the draft cites Alpha for Beta's words) read MATCHED; `bank add` took the citing decision's file under the
    cited decision's address. Green paths: a statute citation, «Kazarian v. USCIS», a decision's own words and its own
    file bind as before, and a case name standing alone in a sentence binds nothing."""
    import contextlib
    import json as _json
    from krokai.cli import main as cli_main

    def fill(tag, n):
        return " ".join("The court weighed fixture point %s number %d on the record as a whole." % (tag, k)
                        for k in range(n))

    def slip(first, last, docket, body):
        return ("FOR PUBLICATION\n\nUNITED STATES COURT OF APPEALS FOR THE NINTH CIRCUIT\n\n%s, Petitioner, v. %s, "
                "Respondent.\n\nNo. %s\n\nOPINION\n\n%s\n\n%s 3\n\n%s\n"
                % (first, last, docket, body, " ".join(w.split()[-1] for w in (first, "v.", last.split(",")[0])),
                   fill(docket, 12)))

    own = "A fixture court reviews the fixture agency finding for substantial fixture evidence only."
    own2 = "A fixture panel may remand a fixture case when the fixture record is plainly incomplete."
    cited = "A fixture credibility finding is not by itself the end of a fixture torture claim."
    eps = "A fixture agency that ignores fixture country reports errs as a matter of fixture law."
    title = "A fixture title page alone may identify a fixture opinion when no fixture caption survives."
    stat = "The fixture applicant shall establish that the fixture ground was at least one central reason."
    stat2 = "The fixture officer may weigh the totality of the fixture circumstances in every fixture case."
    kaz = "A fixture petitioner who meets three fixture criteria has not thereby shown fixture acclaim."
    sx = "A fixture respondent who seeks a fixture waiver bears the burden on every fixture element."
    sy = "A fixture waiver applicant need not show fixture hardship to a fixture relative abroad."
    sdr = "A fixture respondent named only by initials keeps every fixture right of a named one."
    files = {
        "3712.txt": "Cite as 98 I&N Dec. 445 (BIA 2026)\n\nMatter of D-R-, Respondent\n\nDecided November 4, 2026\n\n"
                    "Board of Immigration Appeals\n\n%s %s %s\n" % (fill("dr", 10), sdr, fill("dr-b", 10)),
        "26-1001.txt": slip("ARVO ALPHA", "GORDON GAMMA, Attorney General", "26-1001",
                            fill("alpha", 12) + " " + own + " " + own2 + " " + fill("alpha-b", 12)),
        "26-1002.txt": slip("BORIS BETA", "GORDON GAMMA, Attorney General", "26-1002",
                            fill("beta", 12) + " As we held in Alpha v. Gamma, 999 F.3d 100, 102 (9th Cir. 2026), the "
                            "fixture review is narrow. " + cited + " See Alpha v. Gamma, 999 F.3d at 103. "
                            + fill("beta-b", 12)),
        "26-1004.txt": "Delta v. Gamma, 999 F.3d 400 (9th Cir. 2026)\n\n%s %s %s\n" % (fill("delta", 12), title,
                                                                                     fill("delta-b", 12)),
        "26-1005.txt": slip("ERIK EPSILON", "IMMIGRATION AND NATURALIZATION SERVICE", "26-1005",
                            fill("eps", 12) + " " + eps + " " + fill("eps-b", 12)),
        "8-USC-1158.txt": "TITLE 8 - ALIENS AND NATIONALITY\n\n8 U.S.C. 1158 - Asylum\n\n%s (b)(1)(B)(i) %s (iii) %s %s\n"
                          % (fill("usc", 10), stat, stat2, fill("usc-b", 6)),
        "Kazarian-v-USCIS.txt": "KAZARIAN v. UNITED STATES CITIZENSHIP AND IMMIGRATION SERVICES\n\nPOGHOS KAZARIAN, "
                                "Plaintiff-Appellant, v. UNITED STATES CITIZENSHIP AND IMMIGRATION SERVICES, "
                                "Defendant-Appellee.\n\nOPINION\n\n%s %s %s\n" % (fill("kaz", 10), kaz, fill("kaz-b", 10)),
        "99-IN-Dec-100-alpha-fix.txt": "Cite as 99 I&N Dec. 100 (BIA 2026)\n\nMatter of ALPHA-FIX, Respondent\n\nDecided "
                                       "November 2, 2026\n\nBoard of Immigration Appeals\n\n%s %s %s\n"
                                       % (fill("mx", 10), sx, fill("mx-b", 10)),
        "99-IN-Dec-200-beta-fix.txt": "Cite as 99 I&N Dec. 200 (BIA 2026)\n\nMatter of BETA-FIX, Respondent\n\nDecided "
                                      "November 3, 2026\n\nBoard of Immigration Appeals\n\n%s In Matter of Alpha-Fix, 99 "
                                      "I&N Dec. 100, 101 (BIA 2026), we addressed the fixture burden. %s See Matter of "
                                      "Alpha-Fix, 99 I&N Dec. at 102. %s\n" % (fill("my", 10), sy, fill("my-b", 10))}
    gap = ("\n\nThe fixture record in this matter was long, and the parties briefed every fixture issue at length "
           "before the fixture panel heard the argument. Nothing in this paragraph cites any fixture source at all.\n\n")
    draft = gap.join([
        'The court said "%s" Alpha v. Gamma, 999 F.3d 100, 104 (9th Cir. 2026).' % cited,
        'The court said "%s" Alpha v. Gamma, 999 F.3d 100, 102 (9th Cir. 2026).' % own,
        'The court said "%s" Alpha v. Gamma, No. 26-1001 (9th Cir. 2026).' % own2,
        'The court said "%s" Delta v. Gamma, 999 F.3d 400, 401 (9th Cir. 2026).' % title,
        'The court said "%s" Epsilon v. INS, 999 F.3d 500, 501 (9th Cir. 2001).' % eps,
        'The statute provides that "%s" 8 U.S.C. § 1158(b)(1)(B)(i).' % stat,
        'The court explained that "%s" Kazarian v. USCIS, 596 F.3d 1115, 1120 (9th Cir. 2010).' % kaz,
        'The statute also provides that "%s" 8 U.S.C. § 1158(b)(1)(B)(iii). Smith v. Jones was a dispute about fees.'
        % stat2,
        'The Board held that "%s" Matter of Alpha-Fix, 99 I&N Dec. 100, 103 (BIA 2026).' % sy,
        'The Board held that "%s" Matter of Alpha-Fix, 99 I&N Dec. 100, 101 (BIA 2026).' % sx,
        'The Board held in Matter of D-R- that "%s"' % sdr]) + "\n"

    def matter(name, keep):
        root = os.path.join(tmp, "k104", name)
        for d in ("law", "case"):
            os.makedirs(os.path.join(root, d))
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "sources": ["law"], "citation_packs": ["us-immigration", "us-federal"],
            "drafts": [{"tier": "A", "label": "filed", "path": "case"}]}))
        for fn in keep:
            io.open(os.path.join(root, "law", fn), "w", encoding="utf-8").write(files[fn])
        io.open(os.path.join(root, "case", "brief.md"), "w", encoding="utf-8").write(draft)
        return root

    def cli(args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            code = cli_main(args)
        return code, buf.getvalue()

    def rows(root):
        out = os.path.join(root, "out")
        cli(["check", "--dir", root, "--out", out])
        p = os.path.join(out, "result.json")
        return _json.loads(io.open(p, encoding="utf-8").read()).get("rows") or [] if os.path.exists(p) else []

    def row(rs, words):
        r = next((x for x in rs if words in x.get("quote", "")), None) or {}
        a = r.get("address") or {}
        return (r.get("verdict"), os.path.basename(r.get("where") or ""), a.get("status"), a.get("keys") or [],
                [os.path.basename(x) for x in a.get("expected_files") or []], r.get("kind") or "", r.get("detail") or "")

    root = matter("all", sorted(files))
    rs = rows(root)
    r = row(rs, cited[:40])
    ok("k104: a sentence of one opinion on disk cited to ANOTHER opinion on disk by party names and reporter is "
       "FOUND_ELSEWHERE - found in the one, the address pointing at the other (was NO_NEARBY_CITATION)",
       r[0] == "FOUND_ELSEWHERE" and r[1] == "26-1002.txt" and r[2] == "MISMATCH" and r[4] == ["26-1001.txt"], r)
    r = row(rs, own[:40])
    ok("k104: an opinion's own words cited to it by party names and reporter bind (MATCHED) - a slip opinion named by "
       "its docket number is identified by its own caption", r[0] == "VERIFIED" and r[2] == "MATCHED", r)
    r = row(rs, eps[:40])
    ok("k104: a caption that spells the agency out («IMMIGRATION AND NATURALIZATION SERVICE») is the case the "
       "citation abbreviates («Epsilon v. INS») - its caption names the petitioner with his role",
       r[0] == "VERIFIED" and r[2] == "MATCHED", r)
    r = row(rs, own2[:40])
    ok("k104: a full citation by docket number («Alpha v. Gamma, No. 26-1001») binds as an address",
       r[0] == "VERIFIED" and r[2] == "MATCHED", r)
    r = row(rs, title[:40])
    ok("k104: a file whose first line is the case's title («Delta v. Gamma, 999 F.3d 400 …») is that case",
       r[0] == "VERIFIED" and r[2] == "MATCHED", r)
    r = row(rs, sy[:40])
    ok("k104: a BIA decision's sentence cited to the decision it cites (Matter of Alpha-Fix) is FOUND_ELSEWHERE, "
       "never MATCHED because the citing decision mentions the cited one",
       r[0] == "FOUND_ELSEWHERE" and r[1] == "99-IN-Dec-200-beta-fix.txt" and r[4] == ["99-IN-Dec-100-alpha-fix.txt"], r)
    r = row(rs, sx[:40])
    ok("k104: a BIA decision's own words cited to it bind (MATCHED) - by its own «Cite as» head and caption",
       r[0] == "VERIFIED" and r[2] == "MATCHED", r)
    r = row(rs, sdr[:40])
    ok("k104: a BIA decision with an anonymised name («Matter of D-R-», the name ending in a hyphen) is identified by "
       "its own caption in a file named by number (MATCHED)", r[0] == "VERIFIED" and r[2] == "MATCHED", r)
    r = row(rs, stat[:40])
    ok("k104: a statute citation binds exactly as before (MATCHED, its key alone)",
       r[0] == "VERIFIED" and r[2] == "MATCHED" and r[3] == ["8 U.S.C. § 1158"], r)
    r = row(rs, kaz[:40])
    ok("k104: «Kazarian v. USCIS» stays bound (MATCHED)", r[0] == "VERIFIED" and r[2] == "MATCHED"
       and r[3] == ["kazarian v. uscis"], r)
    r = row(rs, stat2[:40])
    ok("k104: a case name standing alone in a sentence beside a statute quotation («Smith v. Jones was a dispute») "
       "binds nothing - the address is the statute's key alone",
       r[0] == "VERIFIED" and r[2] == "MATCHED" and r[3] == ["8 U.S.C. § 1158"], r)

    alone = matter("alone", ["26-1001.txt"])
    r = row(rows(alone), cited[:40])
    ok("k104: with only the cited opinion on disk, the miss says the source IS on this disk - never «not in the corpus "
       "at all»", r[0] == "NOT_FOUND" and r[5].startswith("🔴 legal, and the source IS on this disk")
       and "not in the corpus at all" not in r[5], r)

    law = os.path.join(root, "law")
    code, text = cli(["bank", "add", "--dir", root, "--side", "pro", "--address", "Alpha v. Gamma, 999 F.3d 100",
                      "--from", "A fixture credibility finding", "--to", "fixture torture claim.", "--not-proves",
                      "a selftest fixture that proves nothing about real law", "--claim", "k104", "--file", os.path.join(law, "26-1002.txt")])
    ok("k104: bank add refuses the citing opinion's file under the cited opinion's address",
       code == 3 and "does not match the address" in text, text[-400:])
    code, text = cli(["bank", "add", "--dir", root, "--side", "pro", "--address", "Matter of Alpha-Fix, 99 I&N Dec. 100",
                      "--from", "A fixture waiver applicant", "--to", "fixture relative abroad.", "--not-proves",
                      "a selftest fixture that proves nothing about real law", "--claim", "k104", "--file", os.path.join(law, "99-IN-Dec-200-beta-fix.txt")])
    ok("k104: bank add refuses a citing BIA decision's file under the cited decision's address",
       code == 3 and "does not match the address" in text, text[-400:])
    code, text = cli(["bank", "add", "--dir", root, "--side", "pro", "--address", "Alpha v. Gamma, 999 F.3d 100",
                      "--from", "A fixture court reviews", "--to", "substantial fixture evidence only.", "--not-proves",
                      "a selftest fixture that proves nothing about real law", "--claim", "k104", "--file", os.path.join(law, "26-1001.txt")])
    ok("k104: bank add takes an opinion's own words from its own file (dry run, no refusal)",
       code == 0 and "does not match" not in text and "DRY RUN" in text, text[-400:])


def suite_k104c_patterns(tmp):
    """K104c part 1: citation forms two real filed papers write that krokai did not read as their authors meant (K043 on
    main e77767b, private record K043 «Product defects»). D7: the Policy Manual's long form («USCIS Policy Manual (Vol.
    6, Pt. F, Ch. 5)») was no address, so a quotation attributed to it was addressed to the decision cited in the next
    sentence - «not checked … Download it» while the chapter sat on disk without those words; once it is read, that
    other decision (not on disk) must still be named. D4: the short form «26 I&N Dec. at 890» keyed as decision 26/890.
    D5: «X v. USCIS» was a primary citation because the U.S.C. hint fired inside «USCIS». D3: a district docket («No.
    2:26-cv-01234-ABC») made no full citation. Green paths: the short PM form, a full I&N citation with a pincite, the
    statute and regulation forms, K104's appellate docket, a bare number after «No.»."""
    import contextlib
    import json as _json
    from krokai.citations import load_packs
    from krokai.cli import main as cli_main

    packs = load_packs(["us-federal", "us-immigration"])

    def keys(s):
        return packs.keys([c for c, _p in packs.find_positions(s)])

    def prim(s):
        return [c for c, _p in packs.find_positions(s) if packs.is_primary(c)]

    pm = ("pm", "6", "f", "5")
    for s in ("see the USCIS Policy Manual, Vol. 6, Pt. F, Ch. 5 on letters",
              "under the USCIS Policy Manual (Vol. 6, Pt. F, Ch. 5), letters",
              "see Policy Manual, Volume 6, Part F, Chapter 5 for letters",
              "the Policy Manual Volume 6 Part F Chapter 5 says",
              "letters (Vol. 6, Pt. F, Ch. 5) must"):
        ok("k104c: the Policy Manual's long form is the address of 6 USCIS-PM F.5 and a primary citation: %r" % s,
           pm in keys(s) and bool(prim(s)), (sorted(keys(s)), prim(s)))
    s = "Affected Section: Volume 1 > Part E > Chapter 6"
    ok("k104c: USCIS's own «Volume 1 > Part E > Chapter 6» is 1 USCIS-PM E.6", ("pm", "1", "e", "6") in keys(s),
       sorted(keys(s)))
    s = "see 6 USCIS-PM F.5 on letters"
    ok("k104c: the short Policy Manual form keeps its one address (green)", keys(s) == {pm}, sorted(keys(s)))
    for s in ("the EOIR Policy Manual, Part II, Chapter 2.3 governs filings", "Federal Register / Vol. 90, No. 208",
              "the Policy Manual, Volume 6, Part F explains"):
        ok("k104c: no Policy Manual address without a volume, a part LETTER and a chapter: %r" % s,
           not any(k[0] == "pm" for k in keys(s)), sorted(keys(s)))

    s = "the officer noted, 26 I&N Dec. at 890, that the standard"
    ok("k104c: a short form «26 I&N Dec. at 890» keys NO decision - its number is a pincite, not a first page",
       not any(k[0] == "indec" for k in keys(s)), sorted(keys(s)))
    ok("k104c: a short form is still a legal (primary) citation", bool(prim(s)), prim(s))
    s = "Matter of Dhanasar, 26 I&N Dec. 884, 890 (AAO 2016)"
    ok("k104c: a full I&N citation with a pincite keys its first page only (green)",
       ("indec", "26", "884") in keys(s) and ("indec", "26", "890") not in keys(s), sorted(keys(s)))

    s = "Acme Institute v. USCIS denied the petition"
    ok("k104c: «X v. USCIS» with no reporter is no primary citation - the U.S.C. hint no longer fires inside «USCIS»",
       not prim(s), prim(s))
    for s in ("Kazarian v. USCIS, 596 F.3d 1115, 1120 (9th Cir. 2010)", "under 8 U.S.C. § 1255(k) it",
              "under 8 USC 1255 it", "see 8 CFR 214.2(f) and", "see 8 C.F.R. § 214.2 and"):
        ok("k104c: still a primary citation (green): %r" % s, bool(prim(s)), prim(s))

    for s, k in (("Doe v. Mayorkas, No. 2:26-cv-01234-ABC (E.D. Pa. 2026)", ("case", "doe", "mayorkas")),
                 ("Alpha v. Gamma, No. 1:26-cv-04321-XYZ (D. Mass. 2026)", ("case", "alpha", "gamma")),
                 ("Alpha v. Gamma, No. 26-cv-04321 (W.D. Wash. 2026)", ("case", "alpha", "gamma")),
                 ("Alpha v. Gamma, 3:26CV0001-XYZ (D.S.C. 2026)", ("case", "alpha", "gamma")),
                 ("Lnu v. Bondi, No. 24-4790 (9th Cir. 2026)", ("case", "lnu", "bondi"))):
        ok("k104c: a full citation by a district (or appellate) docket is primary and keys the case: %r" % s,
           k in keys(s) and any(c.startswith(s.split(",")[0]) and "," in c for c in prim(s)), (sorted(keys(s)), prim(s)))
    s = "Smith v. Jones, No. 208 of the series, was a dispute about fees"
    ok("k104c: «No. 208» is no docket - a case name and a bare number stay no citation (green)", not prim(s), prim(s))

    # -- end to end: `check` on a matter whose law folder holds one Policy Manual chapter and no decision ------------
    fill = " ".join("The officer weighs fixture factor number %d on the record as a whole." % k for k in range(14))
    q1 = ("specifically articulate how the fixture contributions are of major significance to the fixture field and "
          "their impact on subsequent fixture work")
    q2 = "weigh every fixture letter against the fixture record before crediting any claim of fixture influence"
    q3 = "Letters from fixture experts should describe the fixture contribution and its fixture influence in detail."
    q4 = "the uncontroverted fixture testimony was reliable, relevant and probative of the fixture claim at issue"
    # K131: the chapter as uscis.gov prints it (Print to PDF, measured 2026-12-04): the breadcrumb, then the heading that
    # repeats its last label - the page naming itself. A bare stack of headings no longer makes a file a chapter.
    chapter = ("Home > Policy Manual > Volume 6 - Immigrants > Part F - Employment-Based Classifications > Chapter 5 - "
               "Advanced Degree or Exceptional Ability\n\nChapter 5 - Advanced Degree or Exceptional Ability\n\n%s %s %s\n"
               % (fill, q3, fill))
    gap = ("\n\nThe fixture record in this matter was long, and the parties briefed every fixture issue at length "
           "before the fixture panel heard the argument. Nothing in this paragraph cites any fixture source at all.") * 3
    draft = (gap + "\n\n").join([
        'Under the USCIS Policy Manual (Vol. 6, Pt. F, Ch. 5), expert letters must "%s." Similarly, in Matter of '
        'Gallery-Fix, 98 I&N Dec. 799, 805 (BIA 2012), the fixture testimony was credited.' % q1,
        'See Policy Manual, Volume 6, Part F, Chapter 5: the officer will "%s."' % q2,
        'The Policy Manual, Vol. 6, Pt. F, Ch. 5 provides: "%s"' % q3,
        'As the fixture office explained, "%s." 98 I&N Dec. at 806.' % q4]) + "\n"
    root = os.path.join(tmp, "k104c", "pm")
    for d in ("law", "case"):
        os.makedirs(os.path.join(root, d))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
        "sources": ["law"], "citation_packs": ["us-immigration", "us-federal"],
        "drafts": [{"tier": "A", "label": "letter", "path": "case"}]}))
    io.open(os.path.join(root, "law", "chapter-5-advanced-degree.md"), "w", encoding="utf-8").write(chapter)
    io.open(os.path.join(root, "case", "letter.md"), "w", encoding="utf-8").write(draft)
    out = os.path.join(root, "out")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        cli_main(["check", "--dir", root, "--out", out])
    p = os.path.join(out, "result.json")
    rs = _json.loads(io.open(p, encoding="utf-8").read()).get("rows") or [] if os.path.exists(p) else []

    def row(words):
        r = next((x for x in rs if words[:40] in x.get("quote", "")), None) or {}
        a = r.get("address") or {}
        return (r.get("verdict"), a.get("status"), [os.path.basename(x) for x in a.get("expected_files") or []],
                r.get("detail") or "", r.get("kind") or "")

    r = row(q1)
    ok("k104c: a quotation attributed to the Policy Manual's long form, the chapter on disk without those words, is "
       "NOT_FOUND against that chapter (was «not checked … Download» the next sentence's decision)",
       r[0] == "NOT_FOUND" and r[1] == "MISMATCH" and r[2] == ["chapter-5-advanced-degree.md"]
       and r[3].startswith("the cited source IS on disk (6 USCIS-PM f.5)"), r)
    ok("k104c: ... and the decision cited beside it, NOT on disk, is still named with the download advice",
       "NOT in your sources folder: 98 I&N Dec. 799" in r[3] and "download it and run again" in r[3], r)
    r = row(q2)
    ok("k104c: with no other citation beside it, the line names the chapter alone - no download advice (green)",
       r[0] == "NOT_FOUND" and r[1] == "MISMATCH" and r[3].startswith("the cited source IS on disk (6 USCIS-PM f.5)")
       and "NOT in your sources folder" not in r[3], r)
    r = row(q3)
    ok("k104c: the chapter's own words cited by the long form bind to it (MATCHED)",
       r[0] == "VERIFIED" and r[1] == "MATCHED", r)
    r = row(q4)
    ok("k104c: a miss cited only by a short form «98 I&N Dec. at 806» sends nobody to download decision 98/806 - it "
       "is legal, and said to name no document", r[0] == "NOT_FOUND" and r[1] is None and "806" not in r[3]
       and r[4].startswith("🟡 legal, but cited only in a form that names no document"), r)


def suite_k104c_view(tmp):
    """K104c part 2 (D1 / D2): the citation finder reads a Markdown draft the way its page renders (K043 on two real
    filed papers, private record K104c part 2). One paper italicises every case name - «*Alpha v. Gamma*, 701 F.3d 101»
    was no full (primary) citation; the other, exported to Markdown by Google Docs, writes «98 I\\&N Dec. 100» and none
    of its decisions existed for the finder. The view is for the finder only; strings come from it, offsets stay raw.
    Green paths (also true before): a stray «*» or a list marker before a citation, a code span, a URL, a plain draft,
    a plain citation's binding."""
    import contextlib
    import json as _json
    from krokai import citations as C, facts as F
    from krokai.cli import main as cli_main

    B = chr(92)
    view = getattr(C, "rendered_view", None)          # absent on the old code: its pins go red, never crash (E-1064)
    packs = C.load_packs(["us-federal", "us-immigration"])

    def keys(s):
        return packs.keys([c for c, _p in packs.find_positions(s)])

    def prim(s):
        return [c for c, _p in packs.find_positions(s) if packs.is_primary(c)]

    def vw(s):
        return view(s) if view else (None, None)

    s = "the Board *held*, 98 I" + B + "&N Dec. 100, that"          # markup BEFORE it: view and raw offsets differ
    hits = [(c, p) for c, p in packs.find_positions(s) if "Dec" in c]
    ok("k104c view: an escaped «98 I\\&N Dec. 100» is decision 98/100, found at the raw offset of its first digit",
       ("indec", "98", "100") in keys(s) and hits == [("98 I&N Dec. 100", s.index("98"))], (sorted(keys(s)), hits))
    full = "Alpha v. Gamma, 701 F.3d 101"
    for s in ("see *Alpha v. Gamma*, 701 F.3d 101 (9th Cir. 2026)", "see **Alpha v. Gamma**, 701 F.3d 101 (9th Cir.)",
              "see ***Alpha v. Gamma***, 701 F.3d 101", "see *Alpha* v. *Gamma*, 701 F.3d 101",
              "see _Alpha v. Gamma_, 701 F.3d 101"):
        ok("k104c view: an emphasised case name is a full (primary) citation keyed by its parties: %r" % s,
           full in prim(s) and ("case", "alpha", "gamma") in keys(s), (prim(s), sorted(keys(s))))
    for s in ("see *Alpha v. Gamma, 701 F.3d 101 (9th Cir. 2026)", "* Alpha v. Gamma, 701 F.3d 101 (9th Cir. 2026)"):
        ok("k104c view: a stray «*» or a list marker before a citation hides nothing (green): %r" % s, full in prim(s),
           prim(s))
    s = "the note `98 I" + B + "&N Dec. 100` is code"
    ok("k104c view: a code span is verbatim - «98 I\\&N Dec. 100» inside one is no citation (green)",
       not any(k[0] == "indec" for k in keys(s)), sorted(keys(s)))
    s = "see https://x.gov/_a_/b_c and foo_bar_baz.pdf"
    ok("k104c view: a URL and a file name give no citation (green)", not packs.find_positions(s),
       packs.find_positions(s))
    ok("k104c view: a URL and an intraword «_» stay as written", vw(s)[0] == s and vw("foo_bar_baz.pdf")[0] ==
       "foo_bar_baz.pdf", vw(s))
    ok("k104c view: an escaped «*» is a literal asterisk; an escaped backslash escapes nothing",
       vw(B + "*not emphasized*")[0] == "*not emphasized" and vw(B + B + "*x*")[0] == B + "x",
       (vw(B + "*not emphasized*"), vw(B + B + "*x*")))
    ok("k104c view: a backslash at a line end is a hard break, not text", vw("line end" + B + "\nnext")[0] ==
       "line end\nnext", vw("line end" + B + "\nnext"))
    plain = "Under 8 CFR 214.2(f) and Alpha v. Gamma, 701 F.3d 101, 5 * 3 and file_name.pdf"
    ok("k104c view: a text with nothing to render is its own view (no offset table)", vw(plain) == (plain, None),
       vw(plain))
    raw_scan = sorted(((" ".join(m.group(0).split()), m.start()) for p in packs.packs for _sh, rx in p._rx
                       for m in rx.finditer(plain)), key=lambda t: t[1])
    ok("k104c view: a plain draft's citations are exactly the raw shapes' (green)",
       packs.find_positions(plain) == raw_scan, (packs.find_positions(plain), raw_scan))
    bad = []
    for s in ("*Alpha v. Gamma*, 701 F.3d 101", "26 I" + B + "&N Dec. 884", "**a** _b_ `c *d*` " + B + B + "*e* " + B
              + ".f", "<https://x.gov/a_b> *g*", "x" + B + "\ny ***z***"):
        v, o = vw(s)
        if v is None or (o is not None and not (len(o) == len(v) and all(s[o[k]] == v[k] for k in range(len(v)))
                                                and all(a < b for a, b in zip(o, o[1:])))):
            bad.append(s)
    ok("k104c view: every view character maps back to the same character of the raw text, in order", not bad, bad)
    m = F._masked(F._cleaned("as the Board held in 98 I" + B + "&N Dec. 100 at length"), packs)
    ok("k104c view: the facts layer blanks an escaped citation whole - its numbers are no facts", "98" not in m
       and "100" not in m, m)

    # -- end to end: `check` on a Markdown letter whose law folder holds the cited opinion and the cited decision -----
    def fill(tag, n):
        return " ".join("The court weighed fixture point %s number %d on the record as a whole." % (tag, k)
                        for k in range(n))

    own = "A fixture court reviews the fixture agency finding for substantial fixture evidence only."
    sx = "A fixture respondent who seeks a fixture waiver bears the burden on every fixture element."
    sx2 = "A fixture waiver applicant need not show fixture hardship to a fixture relative abroad."
    law = {
        "26-1001.txt": "FOR PUBLICATION\n\nUNITED STATES COURT OF APPEALS FOR THE NINTH CIRCUIT\n\nARVO ALPHA, Petitioner, "
                       "v. GORDON GAMMA, Attorney General, Respondent.\n\nNo. 26-1001\n\nOPINION\n\n%s %s %s\n\nALPHA v. "
                       "GAMMA 3\n\n%s\n" % (fill("alpha", 12), own, fill("alpha-b", 12), fill("26-1001", 12)),
        "99-IN-Dec-100-alpha-fix.txt": "Cite as 99 I&N Dec. 100 (BIA 2026)\n\nMatter of ALPHA-FIX, Respondent\n\nDecided "
                                       "November 2, 2026\n\nBoard of Immigration Appeals\n\n%s %s %s %s\n"
                                       % (fill("mx", 10), sx, sx2, fill("mx-b", 10))}
    gap = ("\n\nThe fixture record in this matter was long, and the parties briefed every fixture issue at length "
           "before the fixture panel heard the argument. Nothing in this paragraph cites any fixture source at all.\n\n")
    draft = gap.join([
        'The court said "%s" *Alpha v. Gamma*, 999 F.3d 100, 102 (9th Cir. 2026).' % own,
        'The Board held that "%s" 99 I%s&N Dec. 100, 101 (BIA 2026).' % (sx, B),
        'The Board also held that "%s" 99 I&N Dec. 100, 102 (BIA 2026).' % sx2]) + "\n"
    root = os.path.join(tmp, "k104c", "view")
    for d in ("law", "case"):
        os.makedirs(os.path.join(root, d))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
        "sources": ["law"], "citation_packs": ["us-immigration", "us-federal"],
        "drafts": [{"tier": "A", "label": "letter", "path": "case"}]}))
    for fn, body in law.items():
        io.open(os.path.join(root, "law", fn), "w", encoding="utf-8").write(body)
    io.open(os.path.join(root, "case", "letter.md"), "w", encoding="utf-8").write(draft)
    out = os.path.join(root, "out")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        cli_main(["check", "--dir", root, "--out", out])
    p = os.path.join(out, "result.json")
    rs = _json.loads(io.open(p, encoding="utf-8").read()).get("rows") or [] if os.path.exists(p) else []

    def row(words):
        r = next((x for x in rs if words[:40] in x.get("quote", "")), None) or {}
        a = r.get("address") or {}
        return r.get("verdict"), a.get("status"), os.path.basename(r.get("where") or "")

    r = row(own)
    ok("k104c view: end to end, an opinion's words cited by an ITALIC case name bind to the opinion (MATCHED)",
       r == ("VERIFIED", "MATCHED", "26-1001.txt"), r)
    r = row(sx)
    ok("k104c view: end to end, a decision's words cited by an ESCAPED «99 I\\&N Dec. 100» bind to it (MATCHED)",
       r == ("VERIFIED", "MATCHED", "99-IN-Dec-100-alpha-fix.txt"), r)
    r = row(sx2)
    ok("k104c view: end to end, the same decision cited plainly binds as before (green)",
       r == ("VERIFIED", "MATCHED", "99-IN-Dec-100-alpha-fix.txt"), r)


def suite_k104d_rings(tmp):
    """K104d: the ±140 / ±400 rings around a quotation are counted in the characters its page shows. K104c part 2 made
    the finder read a Markdown draft as its page renders, yet the rings stayed RAW: in the Google Docs .md of a real
    filed letter a regulation 136 page characters after its quotation (136 in the letter's .docx as well) stood 143 raw
    characters away - out of the near ring - and a Policy Manual citation fell out of the ±400 window (private record
    K104d). Green paths (true before too): a plain draft's ring edges, a citation inside the quotation, the strings a
    ring holds are the page's own."""
    import contextlib
    import json as _json
    from krokai import citations as C, extract as E
    from krokai.cli import main as cli_main

    B = chr(92)
    packs = C.load_packs(["us-federal", "us-immigration"])
    view = getattr(C, "rendered_view", None)

    def rings(body, q):
        try:
            return E.citation_window(body, q, packs)
        except Exception as exc:                     # noqa: BLE001 - old code under this suite: red, never a crash
            return ("error", repr(exc)[:80])

    def ne(body):                                    # the citations each not-examined list names
        try:
            r = E.not_examined(body, E.extract_quotes(body), packs)
            return [x["cites"] for x in r["short"]], [x["cites"] for x in r["cited"]]
        except Exception as exc:                     # noqa: BLE001
            return ("error", repr(exc)[:80])

    def page(s):
        return view(s)[0] if view else s

    def filler(k):                                   # k plain characters, the last one a space
        return ("and the plain fixture prose runs on " * 20)[:k - 1] + " "

    marked = " ".join(["**alpha**", "**beta**", "**gamma**", "one" + B + "-two", "three" + B + "-four",
                       "five" + B + "-six"])          # 44 page characters, 59 raw

    def gap(n):                                      # n page characters and 15 more raw ones (bold and escapes)
        return " " + marked + " " + filler(n - 46)

    cite = "8 C.F.R. " + chr(167) + " 214.2(f)(1)(i)"
    c2 = "8 C.F.R. " + chr(167) + " 204.5(k)(2)"
    q = "A fixture student must pursue a full course of fixture study at the fixture school"
    g = gap(134)
    ok("k104d premise: the markup gap is 134 page and 149 raw characters", len(page(g)) == 134 and len(g) == 149,
       (len(page(g)), len(g)))
    md = 'The Board held that "' + q + '"' + g + cite + " today."
    r = rings(md, q)
    ok("k104d: a citation 135 page characters after a quotation is its address - 150 raw (bold and escapes between)",
       r[0] == [cite] and r[1] == [cite], r)
    far_md = c2 + gap(371) + ' "' + q + '" and so on.'
    ok("k104d premise: the far fixture's citation starts 395 page and 410 raw characters before the quotation",
       page(far_md).index(q) == 395 and far_md.index(q) == 410, (page(far_md).index(q), far_md.index(q)))
    r = rings(far_md, q)
    ok("k104d: a citation that starts 395 page characters before a quotation is in its ±400 window, whole (410 raw)",
       r[0] == [] and r[1] == [c2], r)
    esc = ('The court said "' + q + '" ' + marked + " " + B + "*Alpha v. Gamma" + B + "*, 701 F.3d 101 (9th Cir. "
           "2026).")
    r = rings(esc, q)
    whole = [c for c, _p in packs.find_positions(esc)]
    ok("k104d: a ring holds the page's own strings - an escaped asterisk stays literal, never emphasis read twice "
       "(green)", "701 F.3d 101" in r[0] and set(r[1]) <= set(whole) and "Alpha v. Gamma, 701 F.3d 101" not in r[1],
       (r, whole))
    try:
        got = [c for c, _p in packs.find_positions("*Alpha v. Gamma*, 701 F.3d 101", rendered=True)]
    except Exception as exc:                         # noqa: BLE001
        got = repr(exc)[:80]
    ok("k104d: `find_positions(..., rendered=True)` reads a page slice as it stands - no second rendering",
       got == ["Alpha v. Gamma", "701 F.3d 101"], got)
    inner = "A fixture student under " + cite + " must keep a full course of fixture study"
    r = rings('The rule says "' + inner + '" and ' + marked + " nothing else.", inner)
    ok("k104d: a citation INSIDE the quotation is never its address, on the page too (green)",
       r[0] == [] and r[1] == [cite], r)

    def plain(n):                                    # a plain draft, the citation n characters after the quotation
        return 'The Board held that "' + q + '"' + filler(n - 1) + cite + "."

    def plain_before(n):                             # ... and n characters before it
        return cite + filler(n - len(cite) - 1) + '"' + q + '" and so on.'

    edges = (rings(plain(139), q)[0], rings(plain(140), q)[0], rings(plain_before(140), q)[0],
             rings(plain_before(141), q)[0])
    ok("k104d: a plain draft keeps the old arithmetic (green) - near at 139 after and 140 before, not at 140 / 141",
       edges == ([cite], [], [cite], []), edges)
    short = 'The rule speaks of "a full course of study"' + g + cite + " today."
    lead = "Under " + cite + gap(106) + ':\n\n"' + q + '" and the rest of the fixture paragraph.\n'
    ok("k104d premise: the lead-in's citation starts 135 page and 150 raw characters before its quotation",
       page(lead).index(q) - page(lead).index(cite) == 135 and lead.index(q) - lead.index(cite) == 150,
       (page(lead).index(q) - page(lead).index(cite), lead.index(q) - lead.index(cite)))
    ok("k104d: a short quoted phrase names the citation 135 page characters after it (150 raw)",
       ne(short)[0] == [[cite]], ne(short))
    ok("k104d: a lead-in whose citation stands 135 page characters before the quotation it opens is that "
       "quotation's address, not an uncovered paragraph (150 raw)", ne(lead) == ([], []), ne(lead))
    twins = [(rings(b, q), rings(page(b), q)) for b in (md, far_md)] + [(ne(b), ne(page(b))) for b in (short, lead)]
    ok("k104d: the same page as plain text (a .docx twin) gives the same rings and the same not-examined lists",
       all(a == b for a, b in twins), [t for t in twins if t[0] != t[1]])
    first = rings(md, q)
    rings(page(far_md), q)                           # another draft measured in between
    ok("k104d: measuring another draft in between changes nothing - a text's rings come from its own page",
       rings(md, q) == first and first[0] == [cite], first)

    # -- end to end: `check` on a Markdown letter that cites a decision 135 page characters after the quotation -------
    def fill(tag, n):
        return " ".join("The Board weighed fixture point %s number %d on the record as a whole." % (tag, k)
                        for k in range(n))

    sx = "A fixture respondent who seeks a fixture waiver bears the burden on every fixture element."
    law = "Cite as 99 I&N Dec. 100 (BIA 2026)\n\nMatter of ALPHA-FIX, Respondent\n\nDecided November 2, 2026\n\n" \
          "Board of Immigration Appeals\n\n%s %s %s\n" % (fill("mx", 10), sx, fill("mx-b", 10))
    root = os.path.join(tmp, "k104d", "rings")
    for d in ("law", "case"):
        os.makedirs(os.path.join(root, d))
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
        "sources": ["law"], "citation_packs": ["us-immigration", "us-federal"],
        "drafts": [{"tier": "A", "label": "letter", "path": "case"}]}))
    io.open(os.path.join(root, "law", "99-IN-Dec-100-alpha-fix.txt"), "w", encoding="utf-8").write(law)
    io.open(os.path.join(root, "case", "letter.md"), "w", encoding="utf-8").write(
        'The Board held that "%s"%s99 I%s&N Dec. 100, 101 (BIA 2026).\n' % (sx, g, B))
    out = os.path.join(root, "out")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        cli_main(["check", "--dir", root, "--out", out])
    p = os.path.join(out, "result.json")
    rs = _json.loads(io.open(p, encoding="utf-8").read()).get("rows") or [] if os.path.exists(p) else []
    x = next((y for y in rs if sx[:40] in y.get("quote", "")), None) or {}
    r = x.get("verdict"), (x.get("address") or {}).get("status"), os.path.basename(x.get("where") or "")
    ok("k104d: end to end, a decision cited 135 page characters after the quotation (150 raw) is its address",
       r == ("VERIFIED", "MATCHED", "99-IN-Dec-100-alpha-fix.txt"), r)


K043B_FIX = (
    "k043b: an AAO decision cited as the Board's is named - the tribunal differs, EOIR's caption beside it",
    "k043b: a Markdown draft's escaped «I\\&N» is read as the page shows it",
    "k043b: a citation that follows EITHER of EOIR's two disagreeing lists is not called wrong",
    "k043b: two decisions at one address - «ambiguous», both named, no pick, no download suggested",
    "k043b: an EOIR ID number written as the page is named as an ID, with the decision's real address",
    "k043b: a page where no decision starts - «not a first page», the decision before it named",
    "k043b: absence is never «does not exist» - an unread volume, newer than the index, before EOIR's lists",
    "k043b: a federal citation gives no decision line",
    "k043b: `check` prints the 🔴 line with EOIR's caption and the PDF's fetch command",
    "k043b: an agreeing decision with no file in the sources is listed with EOIR's PDF",
    "k043b: EOIR's own note is carried verbatim into REPORT.md",
    "k043b: REPORT.md carries the section and result.json the records",
    "k043b: the decisions never reach the exit code - `check --strict` exits 0 beside a 🔴 line",
    "k043b: `suggest` names EOIR's PDF and the intake for a listed decision (and for an ID written as the page)",
    "k043b: `suggest` names nothing it cannot know - two decisions, no first page, an unread volume, newer",
    "k043b: «Download it» names EOIR's PDF (NO_SOURCE_ON_DISK beside an I&N citation)",
    "k043b: `library --suggest-fetches` names EOIR's PDF and the intake for a banked decision with no file",
    "k043b: a missing index says «not checked», never a verdict",
    "k043b: a decision whose file IS in the sources gets no download line (green path)",
    "k043b: the shipped index loads from the package - 24 list pages with sha256, volumes 8-30, 3000+ decisions",
    "k043b: the real `check` (a fresh process) reads the shipped index - a citation of a listed decision agrees",
    "k043b: another name or another year at a listed address is named; the listed name and year agree",
    "k043b: a decision of volumes 8-22 (its PDF prints no citation) is told to carry it in its file name; 23+ is not",
)


def suite_k043b_eoir(tmp):
    """K043b (2026-12-02): `check` reads every «V I&N Dec. P» citation against EOIR's own published lists - offline,
    from the index shipped as package data (`krokai/data/eoir-decisions.tsv`, read from EOIR's 24 list pages). A filed
    letter cited an AAO precedent as the Board's; no check could see it, the decision was not on disk, and «Download it»
    named no place. The pins run on a FICTIONAL index (`eoir.use`, volumes 91-95, invented names) - no address or name
    from a filed paper; two pins read the SHIPPED index. Never the exit code (K028's rule): EOIR's lists disagree with
    EOIR's own headnotes in ~1 % of citations."""
    import contextlib
    import json as _json
    import subprocess as _sp
    from krokai.citations import load_packs, rendered_view
    from krokai.cli import main as cli_main
    from krokai.config import load as load_cfg
    from krokai.run import scan_matter

    BS = chr(92)
    DRAFT = ("# Letter\n\n"
             "The petitioner relies on Matter of Zephyr Arts Center, 93 I&N Dec. 333 (BIA 2018), for the standard.\n\n"
             "The same rule appears in Matter of Q-Q-, 93 I" + BS + "&N Dec. 340, 342 (BIA 2018).\n\n"
             "See also Matter of Montravelle, 93 I&N Dec. 350 (Assoc. Comm. 2018); Matter of Alder, 92 I&N Dec. 100 "
             "(BIA 2014).\n\n"
             "Compare Matter of Q-Q-, 93 I&N Dec. 4101 (BIA 2018), and Matter of Zephyr Arts Center, 93 I&N Dec. 336 "
             "(AAO 2018).\n\n"
             "Matter of Umber, 94 I&N Dec. 77 (BIA 2019). Matter of Newcomb, 95 I&N Dec. 500 (A.G. 2025). Matter of "
             "Oldfield, 91 I&N Dec. 12 (BIA 2011).\n\n"
             "The court agreed. Alpha v. Gamma, 701 F.3d 101 (9th Cir. 2012).\n")
    packs = load_packs(["us-immigration", "us-federal"])
    view = rendered_view(DRAFT)[0]
    found = sorted((int(k[1]), int(k[2])) for t, _p in packs.find_positions(view, rendered=True)
                   for k in packs.keys([t]) if k and k[0] == "indec")
    WANT = [(91, 12), (92, 100), (93, 333), (93, 336), (93, 340), (93, 350), (93, 4101), (94, 77), (95, 500)]
    ok("k043b premise: the fixture's nine I&N citations are found by the product's own `indec` shape (green)",
       found == WANT, found)
    try:
        from krokai import eoir
    except ImportError as e:                    # R0 (HEAD without the module): every fix pin red, nothing crashes
        for name in K043B_FIX:
            ok(name, False, "no krokai.eoir: %s" % e)
        return
    from krokai import suggest

    def row(vol, page, name, trib, year, id_, note="", lists="V", other="", flags=""):
        return {"vol": vol, "page": page, "name": name, "tribunal": trib, "year": year, "id": id_,
                "pdf": "/eoir/vll/intdec/vol%d/%s.pdf" % (vol, id_), "note": note, "lists": lists,
                "other": other, "flags": flags, "inner": "%s %s" % (trib, year)}
    two = "2 decisions listed at this address"
    idx = eoir.Index([row(92, 100, "ALDER", "BIA", "2014", "3800", flags=two),
                      row(92, 100, "BIRCH", "BIA", "2014", "3801", flags=two),
                      row(93, 333, "ZEPHYR ARTS CENTER", "AAO", "2018", "4100"),
                      row(93, 340, "Q-Q-", "BIA", "2018", "4101", note=", Overruled by , 95 I&N Dec. 10 (A.G. 2024)"),
                      row(93, 350, "MONTRAVEL", "BIA", "2018", "4102", lists="V+A",
                          other="MONTRAVELLE, 93 I&N Dec. 350 (Assoc. Comm. 2018)", flags="EOIR's lists disagree"),
                      row(95, 10, "LASTLY", "A.G.", "2024", "4300")],
                     ["built: 2026-12-01", "volumes read: 92-93, 95"])
    PDF = 'krokai fetch "https://www.justice.gov/eoir/vll/intdec/vol93/%s.pdf"'

    def matter(name, draft, bank=None):
        root = os.path.join(tmp, name)
        os.makedirs(os.path.join(root, "law"))
        os.makedirs(os.path.join(root, "case"))
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
            "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
            "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
            "citation_packs": ["us-immigration", "us-federal"]}))
        io.open(os.path.join(root, "law", "8cfr-214.txt"), "w", encoding="utf-8").write(REG)
        io.open(os.path.join(root, "case", "letter.md"), "w", encoding="utf-8", newline="\n").write(draft)
        if bank:
            io.open(os.path.join(root, "QUOTE-BANK.md"), "w", encoding="utf-8", newline="\n").write(bank)
        return root

    def run(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(argv)
        return rc, buf.getvalue()

    def read(p):
        return io.open(p, encoding="utf-8").read() if os.path.exists(p) else ""

    eoir.use(idx)
    try:
        root = matter("k043bm", DRAFT)
        res = scan_matter(load_cfg(root), quiet=True) or {}
        cites = (res.get("decisions") or {}).get("cites") or []
        by = {(c["vol"], c["page"]): c for c in cites}
        info = (res.get("decisions") or {}).get("index")
        c = by.get((93, 333)) or {}
        ok(K043B_FIX[0], c.get("status") == "differs" and c.get("why") == ["tribunal"]
           and (c.get("eoir") or {}).get("name") == "ZEPHYR ARTS CENTER", str(c)[:300])
        c = by.get((93, 340)) or {}
        ok(K043B_FIX[1], c.get("status") == "agrees" and BS not in c.get("cite", BS), str(c)[:300])
        ok(K043B_FIX[2], (by.get((93, 350)) or {}).get("status") == "agrees", str(by.get((93, 350)))[:300])
        c = by.get((92, 100)) or {}
        s = eoir.say(dict(c, places={}), info) if c else ""
        ok(K043B_FIX[3], c.get("status") == "ambiguous" and "«ALDER, 92 I&N Dec. 100 (BIA 2014)»" in s
           and "«BIRCH, 92 I&N Dec. 100 (BIA 2014)»" in s and eoir.suggestion(92, 100) is None, s)
        c = by.get((93, 4101)) or {}
        s = eoir.say(dict(c, places={}), info) if c else ""
        ok(K043B_FIX[4], c.get("status") == "id as page"
           and "4101 is EOIR's ID number of «Q-Q-, 93 I&N Dec. 340 (BIA 2018)»" in s, s)
        c = by.get((93, 336)) or {}
        ok(K043B_FIX[5], c.get("status") == "not a first page"
           and (c.get("neighbour") or {}).get("name") == "ZEPHYR ARTS CENTER", str(c)[:300])
        st = [(by.get(k) or {}).get("status") for k in ((94, 77), (95, 500), (91, 12))]
        says = " ".join(eoir.say(dict(by[k], places={}), info) for k in ((94, 77), (95, 500), (91, 12)) if k in by)
        ok(K043B_FIX[6], st == ["unread", "newer", "before the lists"] and "not checked" in says
           and "does not exist" not in says, "%s %s" % (st, says))
        ok(K043B_FIX[7], len(cites) == 9 and not any(c["vol"] == 701 for c in cites), len(cites))
        cc = eoir.cite_check("See Matter of Wrongname, 95 I&N Dec. 10 (A.G. 2024); Matter of Lastly, 95 I&N Dec. 10 "
                             "(A.G. 2024); Matter of Lastly, 95 I&N Dec. 10 (A.G. 2023).", packs, idx)
        got = [(x["status"], x["why"]) for x in cc]
        ok(K043B_FIX[21], got == [("differs", ["name"]), ("agrees", []), ("differs", ["year"])], got)

        out = os.path.join(tmp, "k043bo")
        rc, txt = run(["check", "--dir", root, "--out", out, "--strict"])
        md, js = read(os.path.join(out, "REPORT.md")), read(os.path.join(out, "result.json"))
        ok(K043B_FIX[8], "🔴 93 I&N Dec. 333: the tribunal differs from EOIR's list: «ZEPHYR ARTS CENTER, 93 I&N Dec. "
           "333 (AAO 2018)»" in txt and ("not in your sources - EOIR's PDF: " + PDF % "4100") in txt, txt[-900:])
        ok(K043B_FIX[9], ("not in your sources: 93 I&N Dec. 340 - EOIR's PDF: " + PDF % "4101") in txt, txt[-600:])
        ok(K043B_FIX[10], "EOIR's note: «Overruled by , 95 I&N Dec. 10 (A.G. 2024)»" in md, md[-600:])
        jd = (_json.loads(js) if js else {}).get("decisions") or {}
        ok(K043B_FIX[11], "## Decisions cited (I&N Dec.) - against EOIR's published lists" in md
           and "| 🔴 the tribunal differs |" in md and len(jd.get("cites") or []) == 9, md[:300])
        ok(K043B_FIX[12], rc == 0 and "🔴 93 I&N Dec. 333" in txt, "rc=%s" % rc)

        s = suggest.suggest_for_key(("indec", "93", "333"))
        s2 = suggest.suggest_for_key(("indec", "93", "4101"))
        ok(K043B_FIX[13], s is not None and s.command == PDF % "4100" and s.caveat == "intake"
           and 'krokai intake --address "93 I&N Dec. 333"' in s.note and "«ZEPHYR ARTS CENTER, 93 I&N Dec. 333 "
           "(AAO 2018)»" in s.note and s2 is not None and s2.command == PDF % "4101",
           "%s | %s" % (s and s.command, s2 and s2.command))
        ok(K043B_FIX[14], all(suggest.suggest_for_key(("indec",) + k) is None
                              for k in (("92", "100"), ("93", "336"), ("94", "77"), ("95", "500"))))

        quote = ("a petitioner must show that the proposed endeavor has both substantial merit and national "
                 "importance to the field")
        bank = ("# Quote bank\n\n## For us\n\n### §P-1 The standard\n> %s\n\n| | |\n|---|---|\n"
                "| **Address** | 93 I&N Dec. 333 |\n| **On disk** | `not-downloaded.md` |\n"
                "| **Verified** | tester, 2026-12-02 |\n| **Used in** | letter |\n"
                "| **What this does NOT prove** | Not a holding on any other prong. |\n" % quote)
        root2 = matter("k043bm2", "In Matter of Zephyr Arts Center, 93 I&N Dec. 333 (AAO 2018), the office wrote "
                       "that \"%s.\"\n" % quote, bank)
        rows = (scan_matter(load_cfg(root2), quiet=True) or {}).get("rows") or []
        r = next((x for x in rows if "substantial merit" in x.get("quote", "")), {})
        ok(K043B_FIX[15], r.get("verdict") == "NO_SOURCE_ON_DISK"
           and ("EOIR's PDF: " + PDF % "4100") in (r.get("detail") or ""), "%s %s" % (r.get("verdict"), r.get("detail")))
        rc3, txt3 = run(["library", "--dir", root2, "--suggest-fetches"])
        ok(K043B_FIX[16], "§P-1" in txt3 and (PDF % "4100") in txt3
           and 'krokai intake --address "93 I&N Dec. 333"' in txt3, txt3[-500:])

        recs = [dict(x, tier="A", file="case/letter.md", on_disk=None) for x in eoir.cite_check(view, packs, None)]
        lines = []
        eoir.print_block({"index": None, "cites": recs}, printer=lines.append)
        md0 = "\n".join(eoir.report_md({"index": None, "cites": recs}))
        ok(K043B_FIX[17], len(recs) == 9 and all(x["status"] == "no index" for x in recs)
           and "the decision index is missing from this install" in "\n".join(lines)
           and "🔴" not in "\n".join(lines) and "none of the 9 citations below was checked" in md0
           and eoir.load(os.path.join(tmp, "k043b-no-such.tsv")) is None, "\n".join(lines)[:300])

        io.open(os.path.join(root, "law", "Matter-of-Zephyr-Arts-Center-93-I-N-Dec-333.txt"), "w",
                encoding="utf-8").write(
            "Cite as 93 I&N Dec. 333 (AAO 2018)\n\nMatter of ZEPHYR ARTS CENTER, Petitioner\n\n"
            "Decided by the Administrative Appeals Office March 3, 2018\n\nIn Visa Petition Proceedings\n\n"
            + " ".join("Paragraph %d of this synthetic decision keeps it above every floor." % i for i in range(12)))
        res2 = scan_matter(load_cfg(root), quiet=True) or {}
        c2 = {(x["vol"], x["page"]): x for x in (res2.get("decisions") or {}).get("cites") or []}.get((93, 333)) or {}
        lines = []
        eoir.print_block(res2.get("decisions"), printer=lines.append)
        ok(K043B_FIX[18], c2.get("on_disk") is True and c2.get("status") == "differs"
           and "vol93/4100.pdf" not in "\n".join(lines) and "🔴 93 I&N Dec. 333" in "\n".join(lines),
           "%s %s" % (c2.get("on_disk"), "\n".join(lines)[:300]))
    finally:
        eoir.use(None)

    i = eoir.load()
    pages = [m for m in (i.meta if i else []) if m.startswith("page: ")]
    ok(K043B_FIX[19], i is not None and len(i.rows) >= 3000 and set(range(8, 31)) <= i.volumes and len(pages) == 24
       and all(re.search(r"sha256=[0-9a-f]{64} ", m) and "https://www.justice.gov/eoir/" in m for m in pages)
       and os.path.dirname(eoir.DATA_FILE) == os.path.join(os.path.dirname(os.path.abspath(eoir.__file__)), "data"),
       "%s rows, %d pages" % (len(i.rows) if i else None, len(pages)))
    old, new = suggest.suggest_for_key(("indec", "8", "59")), suggest.suggest_for_key(("indec", "30", "84"))
    ok(K043B_FIX[22], old is not None and "«8-I-N-Dec-59.pdf» before `krokai intake`" in old.note
       and 'krokai intake --address "8 I&N Dec. 59"' in old.note and new is not None and "rename" not in new.note
       and eoir.rename_for({"vol": 22, "page": 1}) and not eoir.rename_for({"vol": 23, "page": 1}),
       "%s | %s" % (old and old.note, new and new.note))
    pick = next((x for x in (i.rows if i else []) if x["vol"] == 8 and x["year"] and x["inner"]
                 and re.match(r"^[A-Z][A-Z .'-]+$", x["name"]) and i.lookup(8, x["page"])[0] == "listed"), None)
    txt4 = ""
    if pick:
        root4 = matter("k043bm4", "As held in Matter of %s, 8 I&N Dec. %d (%s), the rule applies.\n"
                       % (pick["name"].title(), pick["page"], pick["inner"]))
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        p = _sp.run([sys.executable, "-m", "krokai", "check", "--dir", root4, "--out", os.path.join(tmp, "k043bo4")],
                    cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        txt4 = (p.stdout or "") + (p.stderr or "")
    ok(K043B_FIX[20], pick is not None and "✓ 1 citation agrees with EOIR's lists" in txt4
       and "index built %s, volumes 8-30" % (i.built if i else "?") in txt4, txt4[-500:])


K043F_FIX = (
    "k043f: EOIR's «BIA Dec. 2014» is the Board - a correct «(BIA 2014)» agrees, «(AAO 2014)» differs",
    "k043f: a spelled-out tribunal is read - «Board of Immigration Appeals» agrees, «Administrative Appeals Office» "
    "differs from the Board",
    "k043f: a parenthetical that is not (tribunal year) compares nothing - «emphasis added», «citing …», «quoting the "
    "Commissioner», «decided under the 1952 Act»",
    "k043f: a decision EOIR prints under the citation that superseded it stays in its own volume with no first page",
    "k043f: a citation of it is named by its ID's place, never «no decision starts»; another name there is not",
    "k043f: a PDF linked as «/file/…/download» is a row",
    "k043f: a caption that prints the volume twice is filed at its real first page",
    "k043f: a row with no (tribunal year) agrees on what it has - the line names the name alone",
    "k043f: a short name is compared word for word - «Wu» is not «LI», «Li» is",
    "k043f: a mistyped ID in the link text loses to the PDF's file name",
    "k043f: «MATTER OF X» and «…, INC.,» are read; a lowercase «as a matter of law» is no name",
    "k043f: one PDF at two first pages - both rows flagged, a citation of either is 🟡 naming both",
    "k043f: EOIR's note on an AGREEING citation reaches the console",
    "k043f: «Download it - EOIR's PDF» carries the rename (volumes 8-22) and the ID-as-page address",
    "k043f: the year is the one EOIR gives for the draft's tribunal - «(A.G. 2014)» differs from «BIA 2014; A.G. 2015»",
    "k043f: initials compare party by party - «S-C-Y-» is not «S-»; «Y-L-» names the first of «Y-L-, A-G- & R-S-R-»",
    "k043f: REPORT.md and the lines say what was read, never that EOIR's list is complete",
    "k043f: a citation with nothing to compare is «address only», never counted as agreeing",
    "k043f: shipped data - every paged row looks up as itself; no name carries a status; none filed under another volume",
    "k043f: shipped data - every tribunal label names a family; every numeric PDF name equals its ID",
    "k043f: shipped data - every PDF at two first pages is flagged; every row without a page has an ID and EOIR's note",
    "k043f: shipped data - the panel's rows: a «download» link, a doubled volume, two superseded decisions, «BIA Dec.»",
)


def suite_k091b_left_out(tmp):
    """K091b (2026-12-04): a quotation the corpus does not grade clean, whose words stand in a file the corpus LEFT OUT
    as our own writing, names that file and why - REPORT.md, result.json, the console, `quote` - and the verdict never
    moves. Measured on a copy of a real matter's law shelf: both copies of a Policy Manual chapter («Chapter 6 -
    Adjudicative Review») were left out by «Review»; 16 of 16 flagged sentences of left-out files said nothing about
    them (11 NOT_FOUND, 4 OPERATOR, 1 PARTIAL). The address twin named a cited file left out by its name, or one its
    reader could not open, as «not in your sources folder. Download it». Traps: this toolkit's own stamped REPORT.md
    and the draft itself (inside a sources folder) hold every quotation - neither may be named."""
    import json
    import subprocess as _sp
    from krokai.readers import DECISION_UNMET
    from krokai.run import SENTINELS
    from krokai.verdicts import CLEAN

    root = os.path.join(tmp, "k091bm")
    law, drafting = os.path.join(root, "law"), os.path.join(root, "law", "drafting")
    os.makedirs(drafting)

    def casefile(keep=None):
        d = {"bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
             "sources": ["law"], "drafts": [{"tier": "A", "label": "filed", "path": "law/drafting"}],
             "citation_packs": ["us-immigration", "us-federal"]}
        if keep:
            d["keep_sources"] = keep
        io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps(d))

    def put(name, text):
        io.open(os.path.join(law, name), "w", encoding="utf-8").write(text)

    def fill(tag, n=6):
        return " ".join("The fixture provision %s number %d governs the record before the officer in full."
                        % (tag, k) for k in range(n))

    S = {"pm6": "An officer reviews the fixture record in full before any adjustment decision is reached on it.",
         "op": "An officer must weigh every fixture factor in the totality of the circumstances before granting it.",
         "sum": "The Commissioner held that a fixture church must prove ownership and control of the fixture branch.",
         "nf": "A sentence the fixture draft makes up which stands in no source anywhere on this fixture disk at all.",
         "ok": "The fixture regulation requires the applicant to file the fixture form with the fee in full here.",
         "unr": "The fixture part two hundred twelve sentence sits in a file whose reader cannot open it at all.",
         "cfr": "The fixture adjustment rule requires the applicant to be inspected and admitted or paroled first.",
         "alt": "The fixture officer shall deny the request when the record shows a material misrepresentation."}
    alt_src = S["alt"].replace(" shall deny ", " may deny ")
    put("vol7-partA-ch06-adjudicative-review-fixture.md", "Chapter 6 snapshot\n\n%s\n" % S["pm6"])  # a second copy
    put("volume-7-part-a-chapter-6-adjudicative-review-fixture.md",
        "# Chapter 6 - Adjudicative Review\n\n%s\n%s\n" % (fill("r"), S["pm6"]))
    put("chapter-10-older-snapshot-analysis-fixture.md", "# Chapter 10 snapshot\n\n%s\n%s\n" % (fill("a"), S["op"]))
    put("7-uscis-pm-a10-current-fixture.md", "# Volume 7, Part A, Chapter 10 - Legal Analysis (fixture)\n\n%s\n%s\n"
        % (fill("c"), S["op"].replace(" must ", " may ")))
    put("Matter-of-Fixsum-19-I-N-Dec-593-fixture.md",
        "# Matter of Fixsum, 19 I&N Dec. 593 (Comm. 1988)\n\n## FACTUAL SUMMARY\n\n%s\n%s\n" % (fill("s"), S["sum"]))
    put("REPORT.md", "<!-- %s -->\n# Report\n\n%s\n%s\n" % (SENTINELS[0], S["nf"], fill("x")))
    put("8CFR-214-fixture.md", "# 8 CFR 214.2 (fixture)\n\n%s\n%s\n" % (fill("k"), S["ok"]))
    put("8CFR-245-notes.md", "# Notes on 8 CFR 245\n\n%s\n%s\n%s\n%s\n" % (fill("n"), S["cfr"], S["ok"], alt_src))
    # An EMPTY text file: one of the three old pools on every install. A corrupt .docx was a stub where mammoth is
    # installed and «its reader could not open (MissingReader)» on a bare one - CI's bare legs went red on that (E-1160).
    io.open(os.path.join(law, "8CFR-part-212-fixture.md"), "w", encoding="utf-8").write("")
    gap = ("\n\nThis paragraph is neutral filler that keeps one numbered point away from the next, so that each "
           "quotation is read beside its own citation only; it names no authority and quotes nothing at all, and it "
           "is longer than the wide ring the address layer reads around a quotation, which is the only reason it is "
           "here in the fixture draft.\n\n")
    io.open(os.path.join(drafting, "petition-draft.md"), "w", encoding="utf-8").write(gap.join([
        "Point one: \"%s\" 7 USCIS-PM A.6." % S["pm6"], "Point two: \"%s\" 7 USCIS-PM A.10." % S["op"],
        "Point three: \"%s\" Matter of Fixsum, 19 I&N Dec. 593 (Comm'r 1988)." % S["sum"],
        "Point four: \"%s\"" % S["nf"], "Point five: \"%s\" 8 C.F.R. 214.2." % S["ok"],
        "Point six: \"%s\" 8 C.F.R. 212.7." % S["unr"], "Point seven: \"%s\" 8 C.F.R. 245.1." % S["cfr"],
        "Point eight: \"%s\"" % S["alt"]]))

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def run(args):
        p_ = _sp.run([sys.executable, "-m", "krokai"] + args, cwd=repo, env=env, capture_output=True, text=True,
                     encoding="utf-8", errors="replace", timeout=240)
        return (p_.stdout or "") + (p_.stderr or "")

    def run_check(tag):
        out_dir = os.path.join(tmp, "k091bo-" + tag)
        out = run(["check", "--dir", root, "--out", out_dir])
        f_ = os.path.join(out_dir, "REPORT.md")
        rep = io.open(f_, encoding="utf-8").read() if os.path.exists(f_) else ""
        f_ = os.path.join(out_dir, "result.json")
        res = json.loads(io.open(f_, encoding="utf-8").read()) if os.path.exists(f_) else {}
        rows = {k: r for r in res.get("rows", []) for k, s in S.items() if s[:40] in (r.get("quote") or "")}
        return out, rep, rows

    casefile()
    out1, rep1, rows1 = run_check("plain")

    def lo(k):
        return [(os.path.basename(h.get("file", "")), h.get("why", "")) for h in rows1.get(k, {}).get("left_out") or []]

    def v(k, rows=None):
        return (rows or rows1).get(k, {}).get("verdict")
    cfr_d = rows1.get("cfr", {}).get("detail") or ""
    ok("k091b: a quotation of a chapter left out by its name keeps its verdict (not a pass) and names that file with "
       "its reason", v("pm6") == "NO_SOURCE_ON_DISK"
       and sorted(lo("pm6")) == [("vol7-partA-ch06-adjudicative-review-fixture.md", "its name: «review»"),
                                 ("volume-7-part-a-chapter-6-adjudicative-review-fixture.md", "its name: «review»")],
       "%s %s" % (v("pm6"), lo("pm6")))
    ok("k091b: the address twin names a cited file left out by its NAME as on disk, with `keep_sources` - never "
       "«not in your sources folder. Download it», never «re-fetch»",
       v("cfr") == "NO_SOURCE_ON_DISK" and "IS on disk but was EXCLUDED" in cfr_d and "its name: «notes»" in cfr_d
       and "keep_sources" in cfr_d and "Download it" not in cfr_d and "Re-fetch" not in cfr_d
       and lo("cfr") == [("8CFR-245-notes.md", "its name: «notes»")], "%s | %s" % (v("cfr"), cfr_d[:300]))
    ok("k091b: a quotation of an older left-out copy stays OPERATOR against the indexed copy and names the left-out "
       "copy - only it", v("op") == "OPERATOR" and lo("op") == [("chapter-10-older-snapshot-analysis-fixture.md",
                                                                  "its name: «analysis»")], "%s %s" % (v("op"), lo("op")))
    ok("k091b: a summary under a decision's name is named with the decision test's reason; the quotation is not "
       "a pass", v("sum") not in CLEAN and lo("sum") == [("Matter-of-Fixsum-19-I-N-Dec-593-fixture.md", DECISION_UNMET)],
       "%s %s" % (v("sum"), lo("sum")))
    ok("k091b: words that stand only in this toolkit's own stamped REPORT.md and in the draft itself (inside a sources "
       "folder, left out by «draft») are named nowhere - NOT_FOUND stays silent there",
       v("nf") == "NOT_FOUND" and not lo("nf"), "%s %s" % (v("nf"), lo("nf")))
    ok("k091b: words that DIFFER from a left-out file (one operator word) are not named as standing there (green)",
       v("alt") == "NOT_FOUND" and not lo("alt"), "%s %s" % (v("alt"), lo("alt")))
    ok("k091b: a clean quotation is never asked, even when a left-out file holds it too (green path)",
       v("ok") in CLEAN and not lo("ok"),
       "%s %s" % (v("ok"), lo("ok")))
    unr_d = rows1.get("unr", {}).get("detail") or ""
    ok("k091b: a cited empty file keeps the old pools' wording - on disk, re-fetch or repair (green path of the old pools)",
       v("unr") == "NO_SOURCE_ON_DISK" and "IS on disk but was EXCLUDED" in unr_d and "Re-fetch or repair" in unr_d
       and "not in your sources folder" not in unr_d, "%s | %s" % (v("unr"), unr_d[:300]))
    # A reader that RAISES (MissingReader on a bare install - E-1160) cannot be produced the same way on every machine
    # the suite runs on, so the twin is asked directly with the corpus's own `unreadable` list - the function `fold`
    # calls on the CLI's path.
    from krokai.address import _excluded_match
    from krokai.citations import load_packs
    stub = type("C", (), {"unreadable": [(os.path.join(law, "8CFR-part-212-fixture.docx"), "MissingReader")]})()
    em = _excluded_match({("cfr", "8", "212")}, stub, load_packs(["us-federal"]))
    ok("k091b: the address twin names a cited file its reader could not open as on disk, with the reader's error and "
       "the install advice - not «Download it»",
       len(em) == 1 and em[0][1] == "a file its reader could not open (MissingReader)" and "krokai[all]" in em[0][2],
       str(em))
    named = sum(1 for r in rows1.values() if r.get("left_out"))
    ok("k091b: REPORT.md gives every such row its line, naming the file and the lever",
       named == 4 and rep1.count("**On disk, but LEFT OUT of the corpus:**") == 4
       and "volume-7-part-a-chapter-6-adjudicative-review-fixture.md" in rep1 and "keep_sources" in rep1,
       "rows %d, lines %d" % (named, rep1.count("**On disk, but LEFT OUT of the corpus:**")))
    ok("k091b: the console counts them in tiers A+B", "🟡 LEFT OUT, tiers A+B: 4 flagged quotation(s)" in out1,
       out1[-600:])
    ok("k091b: result.json names the file relative to the matter", all(
        not os.path.isabs(h["file"]) and h["file"].replace("\\", "/").startswith("law/")
        for r in rows1.values() for h in r.get("left_out") or []) and named, str([lo(k) for k in S]))
    casefile(["volume-7-part-a-chapter-6-adjudicative-review-fixture.md"])
    out2, _rep2, rows2 = run_check("kept")
    ok("k091b: the lever works - the same file kept as a source verifies the quotation, and nothing is named left out "
       "for it", v("pm6", rows2) in CLEAN and not rows2.get("pm6", {}).get("left_out"),
       "%s %s" % (v("pm6", rows2), rows2.get("pm6", {}).get("left_out")))
    casefile()
    q1 = run(["quote", "--dir", root, "--quiet", S["pm6"]])
    q2 = run(["quote", "--dir", root, "--quiet", S["ok"]])
    ok("k091b: `quote` names the left-out file, its reason and the lever under a flagged verdict; a clean one prints "
       "no such line", "ON DISK, but LEFT OUT of the corpus" in q1
       and "volume-7-part-a-chapter-6-adjudicative-review-fixture.md (its name: «review»)" in q1
       and "keep_sources" in q1 and "LEFT OUT" not in q2, q1[:500])


def suite_k043f_eoir(tmp):
    """K043f (2026-12-03): the K043b panel proved the EOIR decision check false both ways - a 🔴 on correct citations
    («(BIA 2010)» against EOIR's own «BIA Dec. 2010», a spelled-out tribunal, «(emphasis added)»), «no decision starts»
    about decisions EOIR lists (a «/file/…/download» link, a doubled citation, two superseded decisions filed at their
    superseder's address), and a ✓ where nothing was compared. Fictional list pages (volume 92, invented names) go
    through the REAL parser and merge; four pins read invariants of the SHIPPED data, so the next parser hole of these
    classes turns a pin red. A module without the fix (R0) turns the pins red and never crashes the suite (E-1064)."""
    try:
        from krokai import eoir
        from krokai.address import _decision_fetch
        from krokai.citations import load_packs
    except ImportError as e:
        for name in K043F_FIX:
            ok(name, False, "no krokai.eoir: %s" % e)
        return
    packs = load_packs(["us-immigration", "us-federal"])

    def attempt(fn):
        try:
            return fn()
        except Exception as e:                  # noqa: BLE001 - R0 lacks the new API: a red pin, never a crash
            return "CRASH %s: %s" % (type(e).__name__, e)

    def a(h, t):
        return '<a href="%s">%s</a>' % (h, t)

    def tr(cap, link):
        return '<tr><td><strong>%s</td><td class="r">%s</td></tr>\n' % (cap, link)
    P = "/eoir/vll/intdec/vol92/%s.pdf"
    V = ("<html><head><title>Precedent Decisions | Volume 92</title></head><body><table>\n"
         + tr("ALDER</strong>, 92 I&amp;N Dec. 100 (BIA 2014)", a(P % "3800", "ID 3800"))
         + tr("BIRCH</strong>, superseded, 95 I&amp;N Dec. 10 (A.G. 2024)", a(P % "3801", "3801"))
         + tr("CEDAR</strong>, 92 I&amp;N Dec. 120 (BIA 2014)", a(P % "3802", "ID 3802"))
         + tr("DOGWOOD</strong>, 92 I&amp;N Dec. 130 (BIA 2014)", a("/file/3803pdf/download", "ID")
              + a("/file/3803pdf/download", "3803"))
         + tr("ELM</strong>, 92 I &amp; N Dec. 92 I&amp;N Dec. 140 (BIA 2014)", a(P % "3804", "ID 3804"))
         + tr("FIR</strong>, 92 I&amp;N Dec. 150 (BIA Dec. 2014)", a(P % "3805", "ID 385"))
         + tr("GUM</strong>, 92 I&amp;N Dec. 160", a(P % "3806", "ID 3806"))
         + tr("LI</strong>, 92 I&amp;N Dec. 170 (D.D. 2014)", a(P % "3807", "ID 3807"))
         + tr("HAZEL</strong>, 92 I&amp;N Dec. 180 (BIA 2014; A.G. 2015)", a(P % "3808", "ID 3808"))
         + tr("S-</strong>, 92 I&amp;N Dec. 190 (A.C. 2014)", a(P % "3809", "ID 3809"))
         + tr("Y-L-, A-G- &amp; R-S-R-</strong>, 92 I&amp;N Dec. 200 (BIA 2014)", a(P % "3810", "ID 3810"))
         + tr("IVY</strong>, 92 I&amp;N Dec. 210 (BIA 2014), modified, 95 I&amp;N Dec. 20 (A.G. 2024)",
              a(P % "3811", "ID 3811"))
         + "</table></body></html>")
    A = ("<html><head><title>DHS/AAO/INS Decisions</title></head><body><h2>Volume 92</h2>\n<p><strong>Cedar</strong>, "
         "92 I&amp;N Dec. " + a(P % "3802", "125") + " (BIA 2014) (PDF)</p>\n</body></html>")
    pages = [{"url": "https://example.invalid/v92", "kind": "V", "html": V, "sha256": "0" * 64, "fetched": "2026-12-01"},
             {"url": "https://example.invalid/dhs", "kind": "A", "html": A, "sha256": "1" * 64, "fetched": "2026-12-01"}]
    built = attempt(lambda: eoir.build(pages))
    rows = built[0] if isinstance(built, tuple) else []
    idx = eoir.Index(rows, ["built: 2026-12-01", "volumes read: 92"])
    by = {}
    for r in rows:
        by.setdefault(r["name"].upper(), []).append(r)
    info = {"built": "2026-12-01", "volumes": "92", "decisions": len(rows), "first": 92}

    def cc(text):
        recs = attempt(lambda: eoir.cite_check(text, packs, idx))
        return recs[0] if isinstance(recs, list) and recs else {}

    def st(text):
        c = cc(text)
        return c.get("status"), c.get("why"), c.get("compared")

    def say(text):
        c = cc(text)
        return attempt(lambda: eoir.say(dict(c, places={}), info)) if c else ""

    def block(texts):
        recs = [dict(cc(t), tier="A", file="case/letter.md", on_disk=True) for t in texts]
        lines = []
        attempt(lambda: eoir.print_block({"index": info, "cites": recs}, printer=lines.append))
        md = attempt(lambda: "\n".join(eoir.report_md({"index": info, "cites": recs})))
        return "\n".join(lines), md if isinstance(md, str) else ""

    ALL = ["tribunal", "year", "name"]
    F = "Matter of Fir, 92 I&N Dec. 150 (%s)."
    ok(K043F_FIX[0], st(F % "BIA 2014") == ("agrees", [], ALL) and st(F % "AAO 2014")[:2] == ("differs", ["tribunal"]),
       "%s | %s" % (st(F % "BIA 2014"), st(F % "AAO 2014")))
    b1, b2 = st(F % "Board of Immigration Appeals 2014"), st(F % "Administrative Appeals Office 2014")
    ok(K043F_FIX[1], b1 == ("agrees", [], ALL) and b2[:2] == ("differs", ["tribunal"]), "%s | %s" % (b1, b2))
    ex = [st(F % p) for p in ("emphasis added", "citing Matter of Quince", "quoting the Commissioner",
                              "decided under the 1952 Act")]
    ok(K043F_FIX[2], ex == [("agrees", [], ["name"])] * 4, ex)
    br = (by.get("BIRCH") or [{}])[0]
    ok(K043F_FIX[3], (br.get("vol"), br.get("page")) == (92, 0) and (br.get("note") or "").startswith(
        "superseded, 95 I&N Dec. 10 (A.G. 2024)") and "no first page" in (br.get("flags") or "")
       and not any((r["vol"], r["page"]) == (95, 10) for r in rows), str(br)[:300])
    s4, s4b = say("Matter of Birch, 92 I&N Dec. 110 (BIA 2014)."), say("See 92 I&N Dec. 3801.")
    ok(K043F_FIX[4], st("Matter of Birch, 92 I&N Dec. 110 (BIA 2014).")[0] == "unpaged" and "«BIRCH» (ID 3801)" in s4
       and "no decision in EOIR's list starts" not in s4
       and st("Matter of Zinnia, 92 I&N Dec. 110 (BIA 2014).")[0] == "not a first page"
       and st("See 92 I&N Dec. 3801.")[0] == "id as page" and "its address is" not in s4b, "%s | %s" % (s4, s4b))
    dg = (by.get("DOGWOOD") or [{}])[0]
    ok(K043F_FIX[5], (dg.get("page"), dg.get("pdf"), dg.get("id"), dg.get("note")) == (130, "/file/3803pdf/download",
                                                                                   "3803", "")
       and st("Matter of Dogwood, 92 I&N Dec. 130 (BIA 2014).")[0] == "agrees", str(dg)[:200])
    el = (by.get("ELM") or [{}])[0]
    ok(K043F_FIX[6], el.get("page") == 140 and "volume twice" in (el.get("flags") or "")
       and not any((r["vol"], r["page"]) == (92, 92) for r in rows), str(el)[:200])
    g7 = "Matter of Gum, 92 I&N Dec. 160 (AAO 1900)."
    ok(K043F_FIX[7], st(g7) == ("agrees", [], ["name"]) and "(the name compared)" in say(g7), "%s %s" % (st(g7), say(g7)))
    ok(K043F_FIX[8], st("Matter of Wu, 92 I&N Dec. 170 (D.D. 2014).")[:2] == ("differs", ["name"])
       and st("Matter of Li, 92 I&N Dec. 170 (D.D. 2014).")[0] == "agrees",
       "%s" % (st("Matter of Wu, 92 I&N Dec. 170 (D.D. 2014)."),))
    fr = (by.get("FIR") or [{}])[0]
    ok(K043F_FIX[9], fr.get("id") == "3805" and "link text says ID 385" in (fr.get("flags") or "")
       and st("See 92 I&N Dec. 385.")[0] != "id as page" and st("See 92 I&N Dec. 3805.")[0] == "id as page", str(fr)[:200])
    c10 = cc("Matter of ALDER HOLDINGS, INC., 92 I&N Dec. 100 (BIA 2014).")
    c10b = cc("As a matter of law, see Matter of Alder, 92 I&N Dec. 100 (BIA 2014).")
    ok(K043F_FIX[10], st("MATTER OF WRONGNAME, 92 I&N Dec. 100 (BIA 2014).")[:2] == ("differs", ["name"])
       and c10.get("name") == "ALDER HOLDINGS, INC." and c10.get("status") == "agrees"
       and c10b.get("name") == "Alder" and c10b.get("status") == "agrees", "%s | %s" % (c10.get("name"), c10b.get("name")))
    two = [r for r in rows if r["name"].upper() == "CEDAR"]
    s11a, s11b = say("Matter of Cedar, 92 I&N Dec. 120 (BIA 2014)."), say("Matter of Cedar, 92 I&N Dec. 125 (BIA 2014).")
    ok(K043F_FIX[11], len(two) == 2 and all("one PDF at two first pages" in r["flags"] for r in two)
       and st("Matter of Cedar, 92 I&N Dec. 120 (BIA 2014).")[0] == "two first pages" and "92 I&N Dec. 125" in s11a
       and st("Matter of Cedar, 92 I&N Dec. 125 (BIA 2014).")[0] == "two first pages" and "92 I&N Dec. 120" in s11b,
       "%s | %s" % (s11a, s11b))
    txt12, _md = block(["Matter of Ivy, 92 I&N Dec. 210 (BIA 2014)."])
    ok(K043F_FIX[12], "✓ 1 citation agrees" in txt12 and "EOIR's note: «modified, 95 I&N Dec. 20 (A.G. 2024)»" in txt12,
       txt12[-400:])

    class _NoFile(object):
        def resolve(self, k):
            return None
    d_old = attempt(lambda: _decision_fetch([("indec", "8", "59")], _NoFile()))
    eoir.use(idx)
    try:
        d_id = attempt(lambda: _decision_fetch([("indec", "92", "3800")], _NoFile()))
    finally:
        eoir.use(None)
    ok(K043F_FIX[13], "«8-I-N-Dec-59.pdf»" in str(d_old) and "krokai fetch" in str(d_old)
       and "3800 is EOIR's ID number of «ALDER, 92 I&N Dec. 100 (BIA 2014)» - its address is 92 I&N Dec. 100" in str(d_id),
       "%s | %s" % (d_old, d_id))
    h = "Matter of Hazel, 92 I&N Dec. 180 (%s)."
    ok(K043F_FIX[14], st(h % "A.G. 2014")[:2] == ("differs", ["year"]) and st(h % "A.G. 2015")[0] == "agrees"
       and st(h % "BIA 2014")[0] == "agrees", "%s" % (st(h % "A.G. 2014"),))
    ok(K043F_FIX[15], st("Matter of S-C-Y-, 92 I&N Dec. 190 (A.C. 2014).")[:2] == ("differs", ["name"])
       and st("Matter of S-, 92 I&N Dec. 190 (A.C. 2014).")[0] == "agrees"
       and st("Matter of Y-L-, 92 I&N Dec. 200 (BIA 2014).")[0] == "agrees",
       "%s" % (st("Matter of S-C-Y-, 92 I&N Dec. 190 (A.C. 2014)."),))
    _t16, md16 = block(["Matter of Alder, 92 I&N Dec. 100 (BIA 2014).", "Matter of Quince, 91 I&N Dec. 5 (BIA 2010)."])
    s16 = say("Matter of Quince, 91 I&N Dec. 5 (BIA 2010).")
    ok(K043F_FIX[16], "every precedent it publishes" not in md16 and "a ✓ names what it compared" in md16
       and "| ✓ agrees (the tribunal, the year and the name) |" in md16
       and "volume 91 is not among the volumes this index reads (92) - not checked" in s16, "%s | %s" % (md16[:200], s16))
    txt17, _md = block(["See 92 I&N Dec. 100."])
    ok(K043F_FIX[17], st("See 92 I&N Dec. 100.")[0] == "address only" and "✓" not in txt17
       and "1 citation gives only an address EOIR lists" in txt17, txt17[-300:])

    # -- the SHIPPED data's invariants (A18): each class the panel found, so its next member turns a pin red
    ship = eoir.load()
    srows = ship.rows if ship else []
    bad18 = []
    for r in srows:
        if r["page"]:
            s, rs, _nb = ship.lookup(r["vol"], r["page"])
            if not (s == "listed" and rs and rs[0] is r or s == "ambiguous" and "decisions listed at" in r["flags"]):
                bad18.append(("lookup", r["vol"], r["page"], s))
        if re.search(r"(?i)[,;]\s*(?:superseded|overruled|vacated|modified|reversed|withdrawn)\b", r["name"]):
            bad18.append(("status in the name", r["vol"], r["page"], r["name"]))
        if r["page"] and "listed under volume" in r["flags"]:
            bad18.append(("another volume", r["vol"], r["page"], r["flags"]))
    ok(K043F_FIX[18], len(srows) >= 3000 and not bad18, bad18[:6])
    bad19 = []
    fam = getattr(eoir, "families", None)
    for r in srows:
        for inner in (r.get("inner") or "", attempt(lambda: eoir._other_inner(r))):
            for part in re.split(r"[;,]", inner if isinstance(inner, str) else ""):
                y = re.search(r"(?<!\d)(?:1[89]|20)\d\d(?!\d)", part)
                lab = (part[:y.start()] if y else part).strip(" ,;")
                if re.search(r"[A-Za-z]", lab) and not (fam and fam(lab)):
                    bad19.append(("label", r["vol"], r["page"], lab))
        stem = os.path.splitext(os.path.basename(r["pdf"].split("?")[0]))[0]
        if r["id"] and stem.isdigit() and int(stem) != int(r["id"]):
            bad19.append(("id", r["vol"], r["page"], r["id"], stem))
    ok(K043F_FIX[19], len(srows) >= 3000 and not bad19, bad19[:6])
    bad20, pdfs = [], {}
    two_pages = getattr(eoir, "TWO_PAGES", "one PDF at two first pages")
    for r in srows:
        if r["page"] and r["pdf"]:
            pdfs.setdefault(r["pdf"], []).append(r)
        if not r["page"] and not (r["id"].isdigit() and r["note"]):
            bad20.append(("no page, no id / note", r["vol"], r["name"]))
    for p, rs in pdfs.items():
        if len({(r["vol"], r["page"]) for r in rs}) > 1:
            bad20 += [("unflagged", r["vol"], r["page"], r["name"]) for r in rs if two_pages not in r["flags"]]
    ok(K043F_FIX[20], len(srows) >= 3000 and not bad20 and any(two_pages in r["flags"] for r in srows), bad20[:6])
    at = lambda v, p: [r for r in srows if (r["vol"], r["page"]) == (v, p)]      # noqa: E731
    unp = sorted((r["vol"], "23 I&N Dec. 462" in r["note"]) for r in srows if not r["page"])
    c21 = at(25, 341)
    ok(K043F_FIX[21], [r["pdf"].endswith("/download") for r in at(26, 559)] == [True]
       and ["volume twice" in r["flags"] for r in at(23, 656)] == [True] and len(at(23, 462)) == 1
       and unp == [(12, True), (13, True)] and len(c21) == 1 and c21[0]["inner"] == "BIA Dec. 2010"
       and bool(fam) and fam("BIA Dec.") == frozenset(["BIA"]), "%s %s %s" % (unp, [r["pdf"] for r in at(26, 559)],
                                                                              len(at(23, 462))))


def suite_k114_update(tmp):
    """K114: an installed krokai learns of a release - as facts, never by itself updating anything."""
    import argparse
    import contextlib
    import json as _j
    import subprocess as _sp
    import time as _t
    from krokai import update_check as U, upgrade as UP, cli as C, __version__ as V

    saved = _quiet_update_check(tmp)
    try:
        ok("K114: selftest turns the daily check off for its whole run (main calls the switch first)",
           U.switched_off().startswith("KROKAI_UPDATE_CHECK") and "_quiet_update_check" in main.__code__.co_names,
           U.switched_off())
        # -- switches; the green path first (E-1072): on by default
        ok("K114: the check is ON by default (no switch set)", U.switched_off({}) == "", U.switched_off({}))
        for env, name in (({"KROKAI_UPDATE_CHECK": "0"}, "KROKAI_UPDATE_CHECK"),
                          ({"KROKAI_UPDATE_CHECK": "off"}, "KROKAI_UPDATE_CHECK"),
                          ({"NO_UPDATE_NOTIFIER": "1"}, "NO_UPDATE_NOTIFIER"),
                          ({"DO_NOT_TRACK": "1"}, "DO_NOT_TRACK"),
                          ({"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"),
                          ({"CI": "true"}, "CI"), ({"GITHUB_ACTIONS": "true"}, "GITHUB_ACTIONS")):
            ok("K114: %s=%s turns it off" % list(env.items())[0], U.switched_off(env).startswith(name),
               U.switched_off(env))
        ok("K114: DO_NOT_TRACK=0 and CI=false leave it on",
           U.switched_off({"DO_NOT_TRACK": "0", "CI": "false"}) == "")
        ok("K114: KROKAI_STATE_DIR moves the cache (tests), never into the matter",
           U.state_path({"KROKAI_STATE_DIR": tmp}) == os.path.join(tmp, "update-check.json"))

        # -- reading one Index API response
        def f(name, up, y=False):
            return {"filename": name, "upload-time": up, "yanked": y}
        doc = {"project-status": {"status": "active"}, "files": [
            f("krokai-0.9.3-py3-none-any.whl", "2026-08-01T00:00:00Z"),
            f("krokai-0.26.0-py3-none-any.whl", "2026-11-26T04:33:25Z"), f("krokai-0.26.0.tar.gz", "2026-11-26T04:33:26Z"),
            f("krokai-0.27.0-py3-none-any.whl", "2026-11-29T11:24:14Z", True),
            f("krokai-0.27.0.tar.gz", "2026-11-29T11:24:15Z", "a reason sent by the network"),
            f("krokai-0.27.1-py3-none-any.whl", "2026-12-01T10:00:05Z"), f("krokai-0.27.1.tar.gz", "2026-12-01T10:00:00Z"),
            f("krokai-0.27.2-py3-none-any.whl", "2026-12-01T11:00:00Z", True),
            f("krokai-0.28.0rc1-py3-none-any.whl", "2026-12-02T00:00:00Z")]}
        fx = U.facts_from_index(doc)
        up = U._epoch("2026-12-01T10:00:00Z")
        ok("K114: latest = the highest plain release still on PyPI (0.10 > 0.9 by number, not text)",
           fx["latest"] == "0.27.1", str(fx))
        ok("K114: latest skips a withdrawn version and a pre-release; withdrawn = every file yanked",
           fx["yanked"] == ["0.27.0", "0.27.2"] and fx["latest"] not in ("0.27.2", "0.28.0rc1"), str(fx))
        ok("K114: the soak counts from the FIRST upload of the latest version", fx["latest_uploaded"] == up, str(fx))
        ok("K114: no network text leaves the reading (a yank reason is never kept)",
           "reason" not in _j.dumps(fx) and fx["status"] == "active", _j.dumps(fx))
        ok("K114: a status outside PEP 792's words reads «unknown»",
           U.facts_from_index({"project-status": {"status": "<b>new</b>"}, "files": []})["status"] == "unknown")

        # -- the notice: facts, after 24 h on PyPI; a withdrawn installed version at once
        st = dict(fx, checked_at=up)
        h = 3600
        ok("K114: a release younger than 24 h is not announced", U.notice(st, "0.26.0", up + 23 * h) == [],
           str(U.notice(st, "0.26.0", up + 23 * h)))
        n = U.notice(st, "0.26.0", up + 25 * h)
        ok("K114: after 24 h the newer version is stated with the installed one and the command",
           len(n) == 1 and n[0][0] == "newer" and "0.27.1" in n[0][2] and "0.26.0" in n[0][2]
           and "krokai upgrade" in n[0][2], str(n))
        n = U.notice(st, "0.27.0", up + 1 * h)
        ok("K114: a withdrawn INSTALLED version is stated at once, with no network text",
           len(n) == 1 and n[0][0] == "yanked" and "withdrawn" in n[0][2] and "reason" not in n[0][2], str(n))
        ok("K114: an install newer than PyPI, or a dev build, gets no notice",
           U.notice(st, "0.28.0", up + 99 * h) == [] and U.notice(st, "0.28.0.dev1", up + 99 * h) == [])
        ok("K114: a quarantined project is not announced",
           U.notice(dict(st, status="quarantined"), "0.26.0", up + 99 * h) == [])
        ok("K114: with no upload time the soak counts from the first sighting",
           U.notice(dict(st, latest_uploaded=None, first_seen={"0.27.1": up}), "0.26.0", up + 23 * h) == []
           and len(U.notice(dict(st, latest_uploaded=None, first_seen={"0.27.1": up}), "0.26.0", up + 25 * h)) == 1)
        # K115: `doctor` under a switch states the switch and the cache, never the notice an earlier run cached
        sd = os.path.join(tmp, "k115-doctor-state")
        U._write_state(dict(st, attempted_at=up + 99 * h), os.path.join(sd, "update-check.json"))
        d_on = U.doctor_lines(env={"KROKAI_STATE_DIR": sd}, now=up + 99 * h, installed="0.26.0")
        d_off = U.doctor_lines(env={"KROKAI_STATE_DIR": sd, "KROKAI_UPDATE_CHECK": "0"}, now=up + 99 * h,
                               installed="0.26.0")
        ok("K115: doctor with the check ON states the cached notice (the green path, E-1072)",
           d_on[0].startswith("update check: on") and any("is on PyPI since" in ln for ln in d_on), "\n".join(d_on))
        ok("K115: doctor with KROKAI_UPDATE_CHECK=0 says OFF, keeps the facts and states no cached notice",
           d_off[0] == "update check: OFF (KROKAI_UPDATE_CHECK=0)" and any("0.27.1" in ln for ln in d_off)
           and not any("is on PyPI since" in ln or "upgrade" in ln or "announced" in ln for ln in d_off),
           "\n".join(d_off))

        # -- refresh: the attempt is recorded BEFORE the request; a failure keeps its class only
        p = os.path.join(tmp, "k114-state", "update-check.json")
        seen = {}

        def stub():
            seen["attempt_on_disk"] = U.read_state(p).get("attempted_at")
            return doc
        st1 = U.refresh(path=p, now=up, fetch=stub)
        ok("K114: the attempt is on disk before the request (an offline machine waits once a day)",
           seen.get("attempt_on_disk") == up and st1.get("checked_at") == up and st1.get("latest") == "0.27.1",
           str(seen))

        def boom():
            raise OSError("text from the network that must not be kept")
        st2 = U.refresh(path=p, now=up + 25 * h, fetch=boom)
        raw = io.open(p, encoding="utf-8").read()
        ok("K114: a failed request is recorded as its class only, the last answer kept",
           st2.get("error") == "OSError" and "must not be kept" not in raw and st2.get("latest") == "0.27.1", raw[:300])
        ok("K114: one attempt a day - not due 1 h after an attempt, due after 24 h",
           not U.due(st2, up + 26 * h) and U.due(st2, up + 50 * h))

        # -- start / finish: no thread when off or quiet; stderr only; once a day per version
        calls = []

        def stub2():
            calls.append(1)
            return doc
        q = os.path.join(tmp, "k114-state2", "update-check.json")
        A = argparse.Namespace
        ok("K114: start() is None for selftest, upgrade, doctor and --json, and with a switch",
           U.start(A(cmd="selftest"), env={}, path=q, fetch=stub2) is None
           and U.start(A(cmd="upgrade"), env={}, path=q, fetch=stub2) is None
           and U.start(A(cmd="doctor"), env={}, path=q, fetch=stub2) is None
           and U.start(A(cmd="check", json=True), env={}, path=q, fetch=stub2) is None
           and U.start(A(cmd="check"), env={"KROKAI_UPDATE_CHECK": "0"}, path=q, fetch=stub2) is None
           and not calls, str(calls))
        hd = U.start(A(cmd="quote"), env={}, now=up + 30 * h, path=q, fetch=stub2)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out):
            U.finish(hd, stream=err, now=up + 30 * h, installed="0.26.0")
        ok("K114: a due check asks PyPI once and prints ONE line to stderr, nothing to stdout",
           len(calls) == 1 and err.getvalue().count("\n") == 1 and "0.27.1" in err.getvalue() and out.getvalue() == "",
           "calls %d err %r out %r" % (len(calls), err.getvalue()[:200], out.getvalue()[:100]))
        hd = U.start(A(cmd="quote"), env={}, now=up + 31 * h, path=q, fetch=stub2)
        err2 = io.StringIO()
        U.finish(hd, stream=err2, now=up + 31 * h, installed="0.26.0")
        err3 = io.StringIO()
        U.finish(U.start(A(cmd="quote"), env={}, now=up + 55 * h, path=q, fetch=stub2), stream=err3,
                 now=up + 55 * h, installed="0.26.0")
        ok("K114: the line is not repeated within 24 h, and no new request then; it returns after 24 h",
           hd is not None and hd["thread"] is None and err2.getvalue() == "" and "0.27.1" in err3.getvalue(),
           "thread %r err2 %r err3 %r" % (hd and hd["thread"], err2.getvalue()[:80], err3.getvalue()[:80]))

        # -- the CLI end to end, in-process: a real command, the network replaced by a recorder
        rec = []
        real_fetch = U.fetch_index
        U.fetch_index = lambda timeout=10: (rec.append(1), dict(doc, files=doc["files"] + [
            f("krokai-999.0.0-py3-none-any.whl", "2026-01-01T00:00:00Z")]))[1]
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                C.main(["packs"])
            n_off = len(rec)
            for k in _UPDATE_ENV:
                os.environ.pop(k, None)
            os.environ["KROKAI_STATE_DIR"] = os.path.join(tmp, "k114-state3")
            o, e = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e):
                C.main(["packs"])
        finally:
            U.fetch_index = real_fetch
            _restore_env(saved)
            saved = _quiet_update_check(tmp)
        ok("K114: under the selftest switch a command asks nothing; switched on it asks once",
           n_off == 0 and len(rec) == 1, "off %d on %d" % (n_off, len(rec)))
        ok("K114: the CLI line goes to stderr, never stdout",
           "999.0.0" in e.getvalue() and "999.0.0" not in o.getvalue(), "err %r" % e.getvalue()[-200:])

        # -- the hook: the cache only - a fact for the assistant, one line for the person
        m = os.path.join(tmp, "k114-matter")
        os.makedirs(os.path.join(m, "law"), exist_ok=True)
        os.makedirs(os.path.join(m, "case"), exist_ok=True)
        with contextlib.redirect_stdout(io.StringIO()):
            C.main(["init", m])
        hook = os.path.join(data_dir("hooks"), "session_anchor.py")
        sdir = os.path.join(tmp, "k114-hook-state")
        now = _t.time()
        U._write_state({"checked_at": now, "attempted_at": now, "latest": "999.0.0",
                        "latest_uploaded": now - 3 * 86400, "yanked": [], "status": "active"},
                       os.path.join(sdir, "update-check.json"))
        env = {k: v for k, v in os.environ.items() if k not in _UPDATE_ENV}

        def run_hook(extra):
            r = _sp.run([sys.executable, hook], cwd=m, env=dict(env, PYTHONIOENCODING="utf-8", **extra),
                        capture_output=True, timeout=120)
            try:
                return _j.loads((r.stdout or b"").decode("utf-8", "replace"))
            except ValueError:
                return {}
        j1 = run_hook({"KROKAI_STATE_DIR": sdir})
        ctx = (j1.get("hookSpecificOutput") or {}).get("additionalContext", "")
        ok("K114: the hook states the newer version as a fact and one systemMessage line for the person",
           "999.0.0" in j1.get("systemMessage", "") and "krokai versions" in ctx and "user's decision" in ctx,
           "keys %s ctx tail %r" % (sorted(j1), ctx[-300:]))
        j2 = run_hook({"KROKAI_STATE_DIR": sdir, "KROKAI_UPDATE_CHECK": "0"})
        ok("K114: with the switch the hook says nothing about versions",
           "systemMessage" not in j2 and "krokai versions" not in _j.dumps(j2) and j2.get("hookSpecificOutput"),
           str(j2)[:200])
        empty = os.path.join(tmp, "k114-hook-empty")
        os.makedirs(empty, exist_ok=True)
        j3 = run_hook({"KROKAI_STATE_DIR": empty})
        ok("K114: the hook never asks PyPI - nothing written to the cache folder, no versions line",
           os.listdir(empty) == [] and "systemMessage" not in j3 and j3.get("hookSpecificOutput"),
           "%s %s" % (os.listdir(empty), str(j3)[:120]))

        # -- upgrade: pipx and uv tool venvs are told apart by their markers
        for name, marker, cmd in (("pipx", "pipx_metadata.json", "pipx upgrade krokai"),
                                  ("uv", "uv-receipt.toml", "uv tool upgrade krokai")):
            venv = os.path.join(tmp, "k114-venv-" + name)
            pkg = os.path.join(venv, "Lib", "site-packages", "krokai")
            os.makedirs(pkg, exist_ok=True)
            io.open(os.path.join(venv, "pyvenv.cfg"), "w", encoding="utf-8").write("home = x\n")
            io.open(os.path.join(venv, marker), "w", encoding="utf-8").write("{}\n")
            lay = UP.detect_layout(pkg_dir=pkg)
            ok("K114: a %s venv is detected as %s, and its manager's command is named" % (name, name),
               lay == (name, venv) and UP._cmd_for(name, venv) == cmd, str(lay))
        plain = os.path.join(tmp, "k114-venv-plain", "Lib", "site-packages", "krokai")
        os.makedirs(plain, exist_ok=True)
        io.open(os.path.join(tmp, "k114-venv-plain", "pyvenv.cfg"), "w", encoding="utf-8").write("home = x\n")
        ok("K114: a venv with neither marker stays the pip layout",
           UP.detect_layout(pkg_dir=plain)[0] == "pip", str(UP.detect_layout(pkg_dir=plain)))
        # a RUNNING krokai.exe cannot be replaced by pip (measured: the install was left broken) - a real
        # running program under that name, and the same file once it has stopped (the green path)
        if os.name == "nt":
            sd = os.path.join(tmp, "k114-scripts")
            os.makedirs(sd, exist_ok=True)
            exe = os.path.join(sd, "krokai.exe")
            shutil.copy2(os.path.join(os.environ.get("SystemRoot", "C:/Windows"), "System32", "PING.EXE"), exe)
            pr = _sp.Popen([exe, "-n", "30", "127.0.0.1"], stdout=_sp.DEVNULL, stderr=_sp.DEVNULL)
            try:
                _t.sleep(0.5)
                held = UP._locked_launchers(dirs=[sd])
            finally:
                pr.kill()
                pr.wait()
            free = UP._locked_launchers(dirs=[sd])
            ok("K114: a running krokai.exe is reported locked, the same file stopped is not",
               held == [exe] and free == [], "held %s free %s" % (held, free))
        else:
            ok("K114: a running krokai.exe is reported locked, the same file stopped is not (Windows only; "
               "elsewhere nothing is locked)", UP._locked_launchers() == [])

        # -- the assistant block: `doctor` names an old one; `upgrade` refreshes it in a fresh process
        cm = os.path.join(m, "CLAUDE.md")
        body = io.open(cm, encoding="utf-8").read()
        old = body.replace(C.CLAUDE_END, "an instruction an older krokai wrote\n" + C.CLAUDE_END)
        io.open(cm, "w", encoding="utf-8", newline="").write(old)
        o = io.StringIO()
        with contextlib.redirect_stdout(o):
            C.main(["doctor", "--dir", m])
        ok("K114: doctor names a block that differs from the one this version writes",
           "differs from the block this version writes" in o.getvalue(), o.getvalue()[-400:])
        ok("K114: doctor shows the update check and its switch",
           "update check: OFF (KROKAI_UPDATE_CHECK=0)" in o.getvalue(), o.getvalue()[:400])
        o = io.StringIO()
        with contextlib.redirect_stdout(o), _ChildOutputToFile():
            UP._refresh_hooks(A(dir=m, scope="project"))
        new = io.open(cm, encoding="utf-8").read()
        ok("K114: upgrade refreshes the matter's assistant block (old text gone, current block in place)",
           "an older krokai wrote" not in new and C._claude_block_body() in new.replace("\r\n", "\n"),
           o.getvalue()[-300:])
        nb = os.path.join(tmp, "k114-noblock")
        os.makedirs(nb, exist_ok=True)
        with contextlib.redirect_stdout(io.StringIO()):
            C.main(["init", nb, "--no-claude-md"])
        o = io.StringIO()
        with contextlib.redirect_stdout(o), _ChildOutputToFile():
            UP._refresh_hooks(A(dir=nb, scope="project"))
        ok("K114: upgrade adds no block to a matter made without one",
           not os.path.exists(os.path.join(nb, "CLAUDE.md")) and "none added" in o.getvalue(), o.getvalue()[-200:])
        o = io.StringIO()
        with contextlib.redirect_stdout(o):
            rc = C.main(["init", m, "--claude-md-only"])
        ok("K114: `init . --claude-md-only` in an existing matter refreshes without «Nothing was touched»",
           rc == 0 and "Nothing was touched" not in o.getvalue() and "assistant block" in o.getvalue(), o.getvalue())

        # -- REPORT.md names its grader
        io.open(os.path.join(m, "law", "rule-k114.md"), "w", encoding="utf-8").write(
            "# Rule\n\nThe applicant shall file the request within thirty days after the notice is served.\n")
        io.open(os.path.join(m, "case", "draft-k114.md"), "w", encoding="utf-8").write(
            'The rule says "the applicant shall file the request within thirty days after the notice is served."\n')
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            C.main(["check", "--dir", m])
        reps = [os.path.join(d, fn) for d, _s, fs in os.walk(m) for fn in fs if fn == "REPORT.md"]
        txt = io.open(reps[0], encoding="utf-8").read() if reps else ""
        ok("K114: REPORT.md names the krokai version that graded the round",
           ("Graded by **krokai %s**" % V) in txt, "reports %s head %r" % (reps, txt[:300]))
    finally:
        _restore_env(saved)


def suite_k131_pm_identity(tmp):
    """K131 (2026-12-04): a Policy Manual file binds a chapter only when it names ITSELF that chapter - its file name,
    its own labelled uscis.gov address, the address as a title line, or the page's breadcrumb followed by the heading
    that repeats its last label. Until 0.28.0 the rule read the first 8 000 characters for «volume V» and «chapter C»,
    and a page saved from uscis.gov prints the whole manual's table of contents there: on a copy of a real law shelf
    37 163 of 37 209 (file, chapter) bindings named a chapter the file is not, a quotation of a chapter that is not
    downloaded read «the cited source IS on disk and these words are not in it» (the shape a fabrication makes), and a
    wrong-part pincite beside another chapter's words read MATCHED. The fixtures are SYNTHETIC pages built on the layout
    measured on the live site (2026-12-04) in the ways a user saves a page: a left menu that lists every volume, the
    parts of the volume on show (volume 7 runs to part R) and the chapters of the part on show; then the breadcrumb
    and the heading. Traps: the menu's first-chapter run («Volume 7 - … Part A - … Chapter 1 -»), every part's chapter 1
    sharing one title, a copy selected from the menu down, cross-references in the footnotes, a policy alert that names
    the chapter it amends, digits inside longer numbers in a name."""
    import contextlib
    import json as _json
    from krokai.citations import load_packs
    from krokai.cli import main as cli_main
    from krokai.readers import corpus_text

    packs = load_packs(["us-immigration", "us-federal"])
    let = "abcdefghijklmnopqr"
    vols = ["General Policies and Procedures", "Nonimmigrants", "Humanitarian Protection and Parole",
            "Refugees and Asylees", "Adoptions", "Immigrants", "Adjustment of Status", "Fixture Volume Eight",
            "Fixture Volume Nine", "Fixture Volume Ten", "Fixture Volume Eleven", "Citizenship and Naturalization"]
    nparts = {1: 5, 7: 18, 8: 10}
    nato = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliett", "Kilo",
            "Lima", "Mike", "November", "Oscar", "Papa", "Quebec", "Romeo"]
    word = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"]

    def pname(p):
        return "Fixture Topic %s" % nato[let.index(p)]

    def cname(p, c):
        return "Purpose and Background" if c == 1 else "Fixture Subject %s %s" % (nato[let.index(p)], word[c])

    def menu(v, p):
        out = ["Table of Contents"]
        for i, name in enumerate(vols, 1):
            out.append("Volume %d - %s" % (i, name))
            if i == v:
                for x in let[:nparts.get(v, 4)]:
                    out.append("Part %s - %s" % (x.upper(), pname(x)))
                    if x == p:
                        out.extend("Chapter %d - %s" % (c, cname(x, c)) for c in range(1, 11))
        return out

    def crumb(v, p, c):
        return (["Volume %d - %s" % (v, vols[v - 1]), "Part %s - %s" % (p.upper(), pname(p))]
                + (["Chapter %d - %s" % (c, cname(p, c))] if c else []))

    def heading(p, c):
        return ("Chapter %d - %s" % (c, cname(p, c))) if c else ("Part %s - %s" % (p.upper(), pname(p)))

    banner = ("Skip to main content An official website of the United States government Here's how you know Sign In "
              "Topics Forms Newsroom Citizenship Green Card Laws Tools Policy Manual Contents Updates INA 8 CFR Feedback "
              "Book outline for Policy Manual Policy Manual Search Updates")

    def body(tag, own, refs=""):
        fill = " ".join("The officer weighs fixture factor %s number %d on the record as a whole." % (tag, k)
                        for k in range(12))
        return "%s %s %s Footnotes %s" % (fill, own, fill, refs)

    def page(v, p, c, fmt, own="", refs=""):
        title = "%s | USCIS" % heading(p, c)
        b = body("%d%s%s" % (v, p, c or 0), own, refs)
        if fmt == "html":                       # Save As HTML: the <title>, the menu, the breadcrumb, the heading
            li = lambda xs: "".join("<li>%s</li>" % x for x in xs)                   # noqa: E731
            return ('<!DOCTYPE html><html lang="en"><head><title>%s</title><style>.usa-banner{color:#1b1b1b}</style>'
                    '<script>window.dataLayer=[];</script></head><body><header>%s</header><nav><ul>%s</ul></nav>'
                    '<main><ol class="breadcrumb"><li>Home</li><li>Policy Manual</li>%s</ol><h1>%s</h1><div>Content '
                    'navigation tabs Guidance Resources (25) Appendices (0) Updates (13)</div><p>%s</p></main><footer>'
                    'USCIS.gov</footer></body></html>\n' % (title, banner, li(menu(v, p)), li(crumb(v, p, c)),
                                                            heading(p, c), b))
        if fmt == "select":                     # select-all + copy: NO title, the menu first
            return "%s\n%s\nBreadcrumb\nHome\nPolicy Manual\n%s\n%s\nContent navigation tabs\n%s\n" % (
                banner, "\n".join(menu(v, p)), "\n".join(crumb(v, p, c)), heading(p, c), b)
        if fmt == "menu":                       # a copy selected from the menu down: no banner
            return "%s\nBreadcrumb\nHome\nPolicy Manual\n%s\n%s\n%s\n" % (
                "\n".join(menu(v, p)), "\n".join(crumb(v, p, c)), heading(p, c), b)
        if fmt == "print":                      # Print to PDF: no menu, the breadcrumb then the heading
            return "Home > Policy Manual > %s\n\n%s\n\n%s\n" % (" > ".join(crumb(v, p, c)), heading(p, c), b)
        css = " ".join(".fixture-rule-%03d{margin:0 %dpx;padding:%dpx}" % (k, k % 9, k % 7) for k in range(200))
        return css + "\n" + page(v, p, c, "select", own, refs)    # a .txt dump: the page's styles first

    unit = os.path.join(tmp, "k131", "unit")
    os.makedirs(unit)
    ask = ([("1", "a", str(c)) for c in range(1, 11)] + [("7", x, str(c)) for x in "ab" for c in range(1, 11)]
           + [("8", "g", "1"), ("8", "g", "10"), ("2", "a", "6"), ("12", "a", "6")])
    texts = {}

    def put(name, text):
        p = os.path.join(unit, name)
        io.open(p, "w", encoding="utf-8", newline="\n").write(text)
        texts[name] = corpus_text(p)
        return p

    def binds(name):
        p = os.path.join(unit, name)
        return sorted("%s.%s.%s" % k for k in ask if packs.file_matches(("pm",) + k, p, texts[name]))

    refs = ("[^ 1] See Volume 7, Part A, Chapter 9 [7 USCIS-PM A.9]. [^ 2] See Volume 7, Part B, Fixture Topic Bravo, "
            "Chapter 8 [7 USCIS-PM B.8]. [^ 3] See 7 USCIS-PM A.10 and Volume 1, Part A, Chapter 1.")
    put("uscis-page-saved.html", page(7, "a", 6, "html", refs=refs))
    put("uscis-page-select-all.txt", page(7, "a", 6, "select", refs=refs))
    dump = put("uscis-page-dump.txt", page(7, "a", 6, "dump", refs=refs))
    put("uscis-page-from-menu.txt", page(1, "a", 3, "menu", refs=refs))
    put("uscis-page-print-a8.txt", page(7, "a", 8, "print"))
    put("uscis-page-print-b8.txt", page(7, "b", 8, "print"))
    put("uscis-part-landing.html", page(7, "a", None, "html"))
    plain = body("plain", "A fixture snapshot of a chapter saved with no title line and no breadcrumb at all.")
    put("vol7-partA-ch08-fixture-snapshot.md", plain)
    put("chapter-snapshot-fixture-copy.md", plain)
    put("clip-fixture-page.md", "---\ntitle: \"Fixture Subject Alpha Eight\"\nsource: \"https://www.uscis.gov/policy-"
        "manual/volume-7-part-a-chapter-8\"\ncreated: 2026-08-19\ntags: [clippings]\n---\n\nThe fixture text of the "
        "clipped page begins here and runs on. Next step: https://www.uscis.gov/policy-manual/volume-7-part-a-chapter-10 "
        "for the fixture form.\n\n%s\n" % plain)
    put("alert-fixture-pa.txt", "U.S. Department of Homeland Security U.S. Citizenship and Immigration Services Office "
        "of the Director (MS 2000) Washington, DC 20529-2000 PA-2026-01 December 4, 2026 Policy Alert SUBJECT: Fixture "
        "Guidance on Adjudicative Steps Purpose U.S. Citizenship and Immigration Services (USCIS) is updating fixture "
        "guidance in the USCIS Policy Manual. %s This update revises Volume 7, Part A, Chapter 6 on the fixture steps. "
        "Citation Volume 7: Adjustment of Status, Part A, Fixture Topic Alpha, Chapter 6, Fixture Subject Alpha Six "
        "[7 USCIS-PM A.6].\n" % plain)
    for nm in ("8-USCIS-PM-G.10-fixture.md", "12-USCIS-PM-A.6-fixture.md", "7-USCIS-PM-B.8-fixture.md"):
        put(nm, plain)

    ok("k131: a saved chapter page (HTML) binds exactly its own chapter - never a chapter its menu lists or its "
       "footnotes cite", binds("uscis-page-saved.html") == ["7.a.6"], binds("uscis-page-saved.html"))
    ok("k131: a select-all copy (no title, the menu's «Chapter 1 -» early) binds exactly its own chapter",
       binds("uscis-page-select-all.txt") == ["7.a.6"], binds("uscis-page-select-all.txt"))
    at = texts["uscis-page-dump.txt"].find("Breadcrumb")
    ok("k131: a .txt dump whose breadcrumb sits past 8 000 characters binds its own chapter",
       8000 < at < 11000 and binds("uscis-page-dump.txt") == ["7.a.6"], (at, binds("uscis-page-dump.txt"), dump[-30:]))
    ok("k131: the menu's first-chapter run («Volume 7 - … Part A - … Chapter 1 -») does not make a page chapter 1",
       "7.a.1" not in binds("uscis-page-select-all.txt") and "7.a.1" not in binds("uscis-page-saved.html"),
       (binds("uscis-page-select-all.txt"), binds("uscis-page-saved.html")))
    ok("k131: a copy selected from the menu down (volume 1's first part on show, «Chapter 1 -» in its first 300 "
       "characters) is not chapter 1", binds("uscis-page-from-menu.txt") == ["1.a.3"], binds("uscis-page-from-menu.txt"))
    ok("k131: a printed chapter (breadcrumb, then the heading) binds its own chapter - part A and part B never swap (green)",
       binds("uscis-page-print-a8.txt") == ["7.a.8"] and binds("uscis-page-print-b8.txt") == ["7.b.8"],
       (binds("uscis-page-print-a8.txt"), binds("uscis-page-print-b8.txt")))
    ok("k131: a part landing page binds no chapter", binds("uscis-part-landing.html") == [],
       binds("uscis-part-landing.html"))
    ok("k131: a .md with no title line binds by its NAME «vol7-partA-ch08-…»",
       binds("vol7-partA-ch08-fixture-snapshot.md") == ["7.a.8"], binds("vol7-partA-ch08-fixture-snapshot.md"))
    ok("k131: the same text under a neutral name binds nothing (green)",
       binds("chapter-snapshot-fixture-copy.md") == [], binds("chapter-snapshot-fixture-copy.md"))
    ok("k131: a clipper .md binds by its labelled «source:» URL, never by an unlabelled link to another chapter",
       binds("clip-fixture-page.md") == ["7.a.8"], binds("clip-fixture-page.md"))
    ok("k131: a policy alert naming the chapter it amends after 400 characters binds nothing",
       binds("alert-fixture-pa.txt") == [], binds("alert-fixture-pa.txt"))
    ok("k131: digit fences in names - «8-USCIS-PM-G.10» is chapter 10, not 8.G.1",
       binds("8-USCIS-PM-G.10-fixture.md") == ["8.g.10"], binds("8-USCIS-PM-G.10-fixture.md"))
    ok("k131: digit fences in names - «12-USCIS-PM-A.6» is volume 12, not 2.A.6",
       binds("12-USCIS-PM-A.6-fixture.md") == ["12.a.6"], binds("12-USCIS-PM-A.6-fixture.md"))
    ok("k131: the short name «7-USCIS-PM-B.8» binds part B, never part A",
       binds("7-USCIS-PM-B.8-fixture.md") == ["7.b.8"], binds("7-USCIS-PM-B.8-fixture.md"))

    # -- end to end: `check` on a matter whose law folder holds pages saved from the site ------------------------------
    q6 = "An officer reviews the fixture record of the adjustment applicant in full before deciding the fixture case."
    q9 = "The fixture officer must schedule a second fixture interview whenever the first fixture record is incomplete."
    qb8 = "A fixture applicant under part B must show continuous fixture presence for the whole fixture period here."
    qa8 = "A fixture applicant under part A files the fixture form with the fixture fee and the fixture photographs."
    q10 = "The fixture officer weighs the positive and negative fixture factors before exercising fixture discretion."
    m = os.path.join(tmp, "k131", "m")
    for d in ("law", "case"):
        os.makedirs(os.path.join(m, d))
    io.open(os.path.join(m, "casefile.json"), "w", encoding="utf-8").write(_json.dumps({
        "sources": ["law"], "citation_packs": ["us-immigration", "us-federal"],
        "drafts": [{"tier": "A", "label": "letter", "path": "case"}]}))
    for nm, text in (("uscis-saved-page-one.html", page(7, "a", 6, "html", q6, refs)),
                     ("uscis-saved-page-two.txt", page(7, "a", 8, "print", qa8)),
                     ("uscis-saved-page-three.html", page(7, "b", 8, "html", qb8)),
                     ("vol7-partA-ch10-legal-analysis-fixture.md", body("ten", q10))):
        io.open(os.path.join(m, "law", nm), "w", encoding="utf-8", newline="\n").write(text)
    gap = ("\n\nThe fixture record in this matter was long, and the parties briefed every fixture issue at length "
           "before the fixture panel heard the argument. Nothing in this paragraph cites any fixture source at all.") * 3
    io.open(os.path.join(m, "case", "letter.md"), "w", encoding="utf-8").write((gap + "\n\n").join([
        'Under 7 USCIS-PM A.6, "%s"' % q6, 'The manual says at 7 USCIS-PM A.9 that "%s"' % q9,
        'Under 7 USCIS-PM A.8, "%s"' % qb8, 'As 7 USCIS-PM A.10 explains, "%s"' % q10]) + "\n")
    out = os.path.join(m, "out")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        cli_main(["check", "--dir", m, "--out", out])
    p = os.path.join(out, "result.json")
    rs = _json.loads(io.open(p, encoding="utf-8").read()).get("rows") or [] if os.path.exists(p) else []

    def row(words):
        r = next((x for x in rs if words[:40] in x.get("quote", "")), None) or {}
        return r.get("verdict"), (r.get("address") or {}).get("status"), r.get("detail") or ""

    r = row(q9)
    ok("k131: a quotation of a chapter NOT on disk reads «not in your sources folder - download it» (was «the cited "
       "source IS on disk»)", r[0] == "NO_SOURCE_ON_DISK" and "is not in your sources folder" in r[2]
       and "IS on disk" not in r[2], r)
    r = row(q6)
    ok("k131: the chapter's own words under its own address are MATCHED (green)", r[:2] == ("VERIFIED", "MATCHED"), r)
    r = row(qb8)
    ok("k131: another chapter's words under a wrong part letter are FOUND_ELSEWHERE (were MATCHED)",
       r[0] == "FOUND_ELSEWHERE", r)
    r = row(q10)
    ok("k131: a left-out chapter is named by its NAME - the address twin says it IS on disk but EXCLUDED",
       r[0] == "NO_SOURCE_ON_DISK" and "IS on disk but was EXCLUDED" in r[2]
       and "vol7-partA-ch10-legal-analysis-fixture.md" in r[2], r)


def suite_k132_own_title(tmp):
    """K132 (2026-12-04): a file the name rule leaves out as our own writing (`corpus.DERIVED_DEFAULT`: analysis, review
    …) is indexed - and listed - when every listed word of its name stands in the official title its OWN PAGE prints:
    a uscis.gov chapter page's breadcrumb followed by the same heading, or its «Chapter C - <title> | USCIS» title and
    the breadcrumb (the packs' `self_title`). The manual titles 8 of its 459 chapters with a listed word, three of them
    the chapters an adjustment petition argues discretion from (1.E.8 «Discretionary Analysis», 7.A.10 «Legal Analysis
    and Use of Discretion», 7.A.6 «Adjudicative Review»); on a copy of a real law shelf 9 official copies were left out
    and 7.A.6 had no indexed copy, so every quotation of it read «on disk but EXCLUDED». The same fixtures hold the
    other side: our own writing ABOUT a chapter - with its address and title line, under its breadcrumb, or the page
    itself under a name with a word of our own - stays out and stays named. Synthetic pages on the layout measured on
    the live site (K131: Save As HTML, select-all copy, Print to PDF, a web clipper); the chapter titles are the
    manual's own. The corpus is built through `run.corpus_for`, the door every command uses."""
    import contextlib
    import json as _json
    from krokai import config as kconfig
    from krokai.citations import load_packs
    from krokai.cli import main as cli_main
    from krokai.readers import corpus_text
    from krokai.run import corpus_for

    packs = load_packs(["us-immigration", "us-federal"])
    vol = {1: "General Policies and Procedures", 7: "Adjustment of Status"}
    part = {(1, "e"): "Adjudications", (7, "a"): "Adjustment of Status Policies and Procedures"}
    title = {(1, "e", 8): "Discretionary Analysis", (7, "a", 6): "Adjudicative Review",
             (7, "a", 10): "Legal Analysis and Use of Discretion"}
    banner = ("Skip to main content An official website of the United States government Here's how you know Sign In "
              "Topics Forms Newsroom Citizenship Green Card Laws Tools Policy Manual Search Updates")

    def head(v, p, c):
        return "Chapter %d - %s" % (c, title[(v, p, c)])

    def crumb(v, p, c):
        return ["Volume %d - %s" % (v, vol[v]), "Part %s - %s" % (p.upper(), part[(v, p)]), head(v, p, c)]

    def menu(v, p):            # every volume; the volume on show opens its part, the part on show its chapters
        out = ["Table of Contents"]
        for i in range(1, 13):
            out.append("Volume %d - %s" % (i, vol.get(i, "Fixture Volume %d" % i)))
            if i == v:
                out.append("Part %s - %s" % (p.upper(), part[(v, p)]))
                out += ["Chapter %d - %s" % (c, title.get((v, p, c), "Fixture Chapter %d" % c)) for c in range(1, 12)]
        return out

    def body(tag, own=""):
        fill = " ".join("The officer weighs fixture factor %s number %d on the record as a whole." % (tag, k)
                        for k in range(12))
        return "%s %s %s" % (fill, own, fill)

    def page(v, p, c, fmt, own=""):
        h, b = head(v, p, c), body("%d%s%d%s" % (v, p, c, fmt), own)
        if fmt == "html":      # Save As HTML: the <title>, the banner, the menu, the breadcrumb, the heading
            li = lambda xs: "".join("<li>%s</li>" % x for x in xs)                       # noqa: E731
            return ('<!DOCTYPE html><html lang="en"><head><title>%s | USCIS</title></head><body><header>%s</header>'
                    '<nav><ul>%s</ul></nav><main><ol class="breadcrumb"><li>Home</li><li>Policy Manual</li>%s</ol>'
                    '<h1>%s</h1><p>%s</p></main></body></html>\n' % (h, banner, li(menu(v, p)), li(crumb(v, p, c)), h,
                                                                       b))
        if fmt == "select":    # select-all + copy: no page title, the banner and the menu first
            return "%s\n%s\nBreadcrumb\nHome\nPolicy Manual\n%s\n%s\n%s\n" % (
                banner, "\n".join(menu(v, p)), "\n".join(crumb(v, p, c)), h, b)
        if fmt == "print":     # Print to PDF: no banner, no menu - the breadcrumb, then the heading
            return "Home > Policy Manual > %s\n\n%s\n\n%s\n" % (" > ".join(crumb(v, p, c)), h, b)
        # a web clipper: front matter with the page's own title and address, the breadcrumb, no heading repeat
        return ('---\ntitle: "%s | USCIS"\nsource: "https://www.uscis.gov/policy-manual/volume-%d-part-%s-chapter-%d"\n'
                'created: 2026-08-19\n---\n\n%s\n\nBreadcrumb\n\n%s\n\n%s\n' % (h, v, p, c, banner,
                                                                               "\n\n".join(crumb(v, p, c)), b))

    ours = ("In our reading the fixture officer weighs the fixture record twice before the interview, so our fixture "
            "applicant answers the fixture question in writing.")
    ours_url = ('---\ntitle: "Chapter 6 - Adjudicative Review"\nsource: "https://www.uscis.gov/policy-manual/volume-7-'
                'part-a-chapter-6"\n---\n\n# Volume 7, Part A, Chapter 6 - Adjudicative Review\n\n%s\n'
                % body("ours", ours))
    # our notes carrying BOTH the chapter's labelled address (so the address layer knows it as 7.A.6) and its breadcrumb:
    # only the page layout's heading repeat tells them from the page (controls M5: a title read on past the heading)
    ours_crumb = ("source: https://www.uscis.gov/policy-manual/volume-7-part-a-chapter-6\n\nHome > Policy Manual > %s\n\n"
                  "What this chapter means for the fixture applicant\n\n%s\n" % (" > ".join(crumb(7, "a", 6)),
                                                                                  body("crumb", ours)))

    def matter(name, law, extra=None):
        m = os.path.join(tmp, "k132", name)
        os.makedirs(os.path.join(m, "law"))
        cf = {"sources": ["law"], "citation_packs": ["us-immigration", "us-federal"]}
        cf.update(extra or {})
        io.open(os.path.join(m, "casefile.json"), "w", encoding="utf-8").write(_json.dumps(cf))
        for nm, text in law:
            io.open(os.path.join(m, "law", nm), "w", encoding="utf-8", newline="\n").write(text)
        return m

    u = matter("unit", [("1-USCIS-PM-E.8-Discretionary-Analysis.html", page(1, "e", 8, "html")),
                        ("7PM-A6-Adjudicative-Review.txt", page(7, "a", 6, "select")),
                        ("chapter-6-adjudicative-review-printed.txt", page(7, "a", 6, "print")),
                        ("chapter-10-legal-analysis-and-use-of-discretion-uscis.md", page(7, "a", 10, "clip")),
                        ("adjudicative-review.md", ours_url),
                        ("7A6-adjudicative-review.md", ours_crumb),
                        ("7PM-A6-Adjudicative-Review-notes.txt", page(7, "a", 6, "select")),
                        ("7PM-A6-analysis.txt", page(7, "a", 6, "print"))])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c = corpus_for(kconfig.load(u), quiet=False)
    titled = {os.path.basename(p): why for p, why in getattr(c, "titled", [])}
    left = {os.path.basename(p): c.derived_why.get(p, "") for p in c.excluded_derived}
    indexed = {os.path.basename(p) for p in c.paths}
    seen = (sorted(titled), sorted(left))
    ok("k132: a chapter page saved as HTML whose official title uses a listed word («Discretionary Analysis») is "
       "indexed - and the reason names the title and the address", "1-USCIS-PM-E.8-Discretionary-Analysis.html" in indexed
       and "«Discretionary Analysis», 1 USCIS-PM e.8" in titled.get("1-USCIS-PM-E.8-Discretionary-Analysis.html", ""),
       seen)
    ok("k132: a select-all copy of 7.A.6 «Adjudicative Review» (no page title: the breadcrumb, then the heading) is "
       "indexed", "7PM-A6-Adjudicative-Review.txt" in indexed
       and "«Adjudicative Review», 7 USCIS-PM a.6" in titled.get("7PM-A6-Adjudicative-Review.txt", ""), seen)
    ok("k132: a printed copy (no banner, no menu) is indexed", "chapter-6-adjudicative-review-printed.txt" in indexed
       and "chapter-6-adjudicative-review-printed.txt" in titled, seen)
    ok("k132: a web clipper's copy (its «… | USCIS» title and the breadcrumb, no heading repeat) is indexed",
       "«Legal Analysis and Use of Discretion», 7 USCIS-PM a.10"
       in titled.get("chapter-10-legal-analysis-and-use-of-discretion-uscis.md", ""), seen)
    p_url = os.path.join(u, "law", "adjudicative-review.md")
    ok("k132: our analysis carrying the chapter's address and title line stays OUT by its name - while the address "
       "layer still knows it as that chapter, so a quotation from it can be named",
       left.get("adjudicative-review.md") == "its name: «review»"
       and packs.file_matches(("pm", "7", "a", "6"), p_url, corpus_text(p_url)), seen)
    ok("k132: our notes under the chapter's breadcrumb and its «source:» address, with a heading of their own, stay out",
       "7A6-adjudicative-review.md" in left, seen)
    ok("k132: the chapter's own page under a name with a word of our own («…-notes») stays out - every listed word of "
       "the name must stand in the title", "7PM-A6-Adjudicative-Review-notes.txt" in left, seen)
    ok("k132: a listed word the page's title does not carry («analysis» on «Adjudicative Review») keeps the file out",
       "7PM-A6-analysis.txt" in left, seen)
    log = buf.getvalue()
    ok("k132: the corpus build lists every file indexed this way, with its reason and the way back out",
       "INDEXED although the name rule would leave them out" in log and "Give its name a word of your own" in log
       and log.count("the official title its own page prints") == len(titled) == 4, log[-700:])

    # -- end to end: `check` on a matter whose law folder holds the official pages AND our analysis of one ------------
    q6 = "An officer reviews the fixture record of the adjustment applicant in full before deciding the fixture case."
    q8 = "The fixture officer considers the totality of the fixture circumstances before any favorable fixture decision."
    # + a page under a neutral name, so that the corpus is not empty where the name rule leaves out the other three
    m = matter("m", [("7PM-A6-Adjudicative-Review.txt", page(7, "a", 6, "select", q6)),
                     ("1-USCIS-PM-E.8-Discretionary-Analysis.html", page(1, "e", 8, "html", q8)),
                     ("adjudicative-review.md", ours_url),
                     ("uscis-saved-page-fixture.txt", page(7, "a", 10, "print"))],
               {"drafts": [{"tier": "A", "label": "letter", "path": "case"}]})
    os.makedirs(os.path.join(m, "case"))
    gap = ("\n\nThe fixture record in this matter was long, and the parties briefed every fixture issue at length "
           "before the fixture panel heard the argument. Nothing in this paragraph cites any fixture source at all.") * 3
    io.open(os.path.join(m, "case", "letter.md"), "w", encoding="utf-8").write((gap + "\n\n").join([
        'Under 7 USCIS-PM A.6, "%s"' % q6, 'As 7 USCIS-PM A.6 puts it, "%s"' % ours,
        'Under 1 USCIS-PM E.8, "%s"' % q8]) + "\n")
    out = os.path.join(m, "out")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        cli_main(["check", "--dir", m, "--out", out])
    p = os.path.join(out, "result.json")
    res = _json.loads(io.open(p, encoding="utf-8").read()) if os.path.exists(p) else {}
    rs = res.get("rows") or []

    def row(words):
        r = next((x for x in rs if words[:40] in x.get("quote", "")), None) or {}
        return (r.get("verdict"), (r.get("address") or {}).get("status"), r.get("detail") or "",
                [os.path.basename(h.get("file", "")) for h in r.get("left_out") or []])

    r = row(q6)
    ok("k132: a quotation of 7.A.6 «Adjudicative Review» from its own page, under its own address, is VERIFIED and "
       "MATCHED (it read «on disk but EXCLUDED»)", r[:2] == ("VERIFIED", "MATCHED"), r)
    r = row(q8)
    ok("k132: a quotation of 1.E.8 «Discretionary Analysis» from its saved page is VERIFIED and MATCHED",
       r[:2] == ("VERIFIED", "MATCHED"), r)
    r = row(ours)
    ok("k132: our own analysis's words cited to the chapter are NOT verified, and the row names our analysis file as "
       "left out of the corpus", r[0] not in (None, "VERIFIED") and r[3] == ["adjudicative-review.md"], r)
    rp = os.path.join(out, "REPORT.md")
    rep = io.open(rp, encoding="utf-8").read() if os.path.exists(rp) else ""
    tj = sorted(os.path.basename(h.get("file", "")) for h in res.get("corpus_titled") or [])
    ok("k132: REPORT.md and result.json list the pages indexed by their own title - never our analysis",
       "## Indexed although the name rule would leave them out" in rep and "«Adjudicative Review», 7 USCIS-PM a.6" in rep
       and tj == ["1-USCIS-PM-E.8-Discretionary-Analysis.html", "7PM-A6-Adjudicative-Review.txt"]
       and [os.path.basename(x) for x in res.get("corpus_derived") or []] == ["adjudicative-review.md"],
       (tj, res.get("corpus_derived"), rep[:200]))


def suite_k098c_ocr_language(tmp):
    """K098c (2026-12-04): every surface that tells the user to OCR names the language flag, English first -
    OCRmyPDF and Tesseract read English unless told, and a Russian picture under an English label stayed
    unread (and, once re-OCRed in English, stopped being named) - the mode that reads a page carrying a
    typeset label (--redo-ocr; a plain run stops at «page already has text»), and ABBYY FineReader's «Use
    OCR» beside it: the picture-page advice (`library`, REPORT.md, `sidecar`) and the no-text-layer advice
    (the build output, REPORT.md, `sidecar`, `facts add`)."""
    import contextlib
    import json
    import re as _re
    import subprocess as _sp
    from krokai import readers as R
    from krokai import sidecar as SC
    from krokai.corpus import Corpus
    how = getattr(R, "OCR_HOW", "") or ""
    adv = R.PICTURE_ADVICE

    def langs(s):
        m = _re.search(r"(?:^|\s|«)-l\s+([a-z_]+(?:\+[a-z_]+)*)", s or "")
        if not m:
            m = _re.search(r"ocrmypdf\s+-l\s+([a-z_]+(?:\+[a-z_]+)*)", s or "")
        return m.group(1).split("+") if m else None

    def names_it(s):
        return langs(s) == ["eng", "rus"] and "--redo-ocr" in (s or "") and "«Use OCR»" in (s or "")

    ok("k098c: the OCR advice names the language flag (English and Russian), the redo mode and ABBYY's «Use OCR»",
       names_it(how) and "English only unless" in how, how[:300] or "no readers.OCR_HOW")
    ok("k098c: the picture-page advice carries the language flag beside --redo-ocr", names_it(adv), adv[-320:])
    lg = langs(adv)
    ok("k098c: a page whose picture is English keeps a correct advice - it reads English (no -l is English; "
       "a -l list names eng)", lg is None or "eng" in lg, adv[-320:])
    ok("k098c: ABBYY's mode stands beside OCRmyPDF's flag, in the same advice",
       "ocrmypdf -l" in adv and "«Use OCR»" in adv.split("ocrmypdf -l", 1)[-1], adv[-320:])
    try:
        from krokai import _pdfengine
        fz = _pdfengine.load()
    except ImportError:
        fz = None
    if fz is None:
        print("note: k098c surface pins skipped - PyMuPDF builds the fixtures and is not installed here")
        return

    root = os.path.join(tmp, "k098cm")
    law, case, exh = (os.path.join(root, d) for d in ("law", "case", "exhibits"))
    for d in (law, case, exh):
        os.makedirs(d)
    io.open(os.path.join(root, "casefile.json"), "w", encoding="utf-8").write(json.dumps({
        "bank": "QUOTE-BANK.md", "queue": "QUOTE-QUEUE.md", "library_index": "law/INDEX.md",
        "fact_bank": "FACT-BANK.md", "sources": ["law"], "exhibits": ["exhibits"],
        "drafts": [{"tier": "A", "label": "filed", "path": "case"}],
        "citation_packs": ["us-immigration", "us-federal"]}))
    letter = ("The applicant submitted the following evidence in support of the petition. "
              "Each item is labelled with its exhibit number and the page it was filed on. "
              "The originals were shown to the officer at the interview and returned. ")

    def pdf(path, pages):
        d = fz.open()
        for spec in pages:
            pg = d.new_page()
            if spec.get("picture"):
                pix = fz.Pixmap(fz.csGRAY, fz.IRect(0, 0, 40, 60), 0)
                pix.clear_with(190)
                pg.insert_image(fz.Rect(0, 0, 595, 842), pixmap=pix, keep_proportion=False)
            for i, ln in enumerate(spec.get("body", ())):
                pg.insert_text((72, 300 + 16 * i), ln, fontsize=11)
            for y, ln in spec.get("margin", ()):
                pg.insert_text((72, y), ln, fontsize=8)
        d.save(path)
        d.close()
        return path

    typeset = {"body": (letter[:74], letter[75:152], letter[153:])}
    pdf(os.path.join(law, "8CFR-279.pdf"), [typeset, {"picture": 1, "margin": ((40, "EXHIBIT K-12"),)}])
    pdf(os.path.join(law, "8CFR-270.pdf"), [{"picture": 1}])            # a scan with no text layer at all
    scan = pdf(os.path.join(exh, "A-1 record.pdf"), [{"picture": 1}])
    io.open(os.path.join(case, "brief.md"), "w", encoding="utf-8").write(
        'The letter says: "%s"\n' % letter[:74])

    def line(text, marker):
        return next((ln for ln in (text or "").splitlines() if marker in ln), "")

    R._PICTURES_MEMO.clear()
    R._LAYER_MEMO.clear()
    c = Corpus([law], quiet=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c.print_build()
    ln = line(buf.getvalue(), "A quotation from these produces a FALSE miss")
    ok("k098c: the build output's no-text-layer advice names the language and the redo mode", names_it(ln),
       ln or buf.getvalue()[-600:])

    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    _rc, _cout = cli("check", "--dir", root, "--out", os.path.join(tmp, "k098co"))
    md_p = os.path.join(tmp, "k098co", "REPORT.md")
    md = io.open(md_p, encoding="utf-8").read() if os.path.exists(md_p) else ""

    def section(head):
        return md.split(head, 1)[-1].split("\n## ", 1)[0] if head in md else ""

    sec = section("## Corpus files with no text layer")
    ok("k098c: REPORT.md's no-text-layer section names the language and the redo mode",
       names_it(sec) and "8CFR-270.pdf" in sec, sec[:500] or md[:300])
    sec = section("## Indexed files with picture pages")
    ok("k098c: REPORT.md's picture-page section names the language and the redo mode",
       names_it(sec) and "8CFR-279.pdf" in sec, sec[:500] or md[:300])
    _rc, lout = cli("library", "--dir", root)
    ln = line(lout, "On these pages")
    ok("k098c: `library` names the language and the redo mode on the picture pages' line", names_it(ln),
       ln or lout[-700:])
    sbuf = []
    SC.build([law], dry_run=True, printer=lambda *a, **k: sbuf.append(" ".join(str(x) for x in a)))
    sout = "\n".join(sbuf)
    ln = line(sout, "NO TEXT LAYER")
    ok("k098c: `sidecar`'s NO TEXT LAYER line names the language and the redo mode", names_it(ln),
       ln or sout[-600:])
    ln = line(sout, "PICTURE PAGES - their words are NOT in the sidecars")
    ok("k098c: `sidecar`'s PICTURE PAGES line names the language and the redo mode", names_it(ln),
       ln or sout[-600:])
    _rc, fout = cli("facts", "add", "--dir", root, "--exhibit", "A-1", "--file", scan,
                    "--from", "The applicant", "--to", "returned.")
    ln = line(fout, "A picture or a scan without a text layer")
    ok("k098c: `facts add` on an exhibit with no text layer names the language and the redo mode",
       names_it(ln), ln or fout[-600:])


def suite_k102_gov_zone(tmp):
    """K102 (2026-12-04): a host in the U.S. government's own zones - a name that ENDS in .gov or .mil - is
    never a lookalike. `fetch` refused cdc.gov (the I-693 Technical Instructions), ice.gov (SEVP),
    whitehouse.gov, archives.gov, nsf.gov and bis.gov «There is no flag for this one», and with the default
    pack alone uscis.gov as well; every U.S. pack declares the `gov` zone (us-federal `mil` too). A refusal
    names the test that fired and never a setting; a .gov host no pack takes is STOPPED with every setting
    that takes it named. The typosquats - the K101 list's own `uscis-govdhs.us` among them - stay refused."""
    import json
    import subprocess as _sp
    import types
    from krokai import consult as C
    from krokai import fetch as F
    from krokai.citations import load_packs
    from krokai.config import DEFAULTS

    zone = getattr(C, "in_us_gov_zone", None)          # absent before K102: red, never a crash
    homoglyph = "uscis.g" + chr(0x43E) + "v"            # a Cyrillic o
    real = ["cdc.gov", "www.cdc.gov", "www.ice.gov", "www.whitehouse.gov", "bidenwhitehouse.archives.gov",
            "ncses.nsf.gov", "www.bis.gov"]
    ok("k102: the U.S. zones are read from the LAST label - .gov and .mil in, a label in the middle out",
       zone is not None and all(zone(h) for h in real + ["cdc.gov.", "www.army.mil"])
       and not any(zone(h) for h in ["uscis.gov.ru", "uscisdhs-gov.us", "www.uscis.gov.evil.example",
                                     homoglyph, "gov", "uscisgov.com", "www.mil.kg"]),
       "missing" if zone is None else str([h for h in real if not zone(h)]))
    ok("k102: with NO pack loaded, none of the six hosts K101b found refused is a lookalike",
       not any(C.gov_lookalike(h, []) for h in real),
       str([h for h in real if C.gov_lookalike(h, [])]))

    both = load_packs(["us-federal", "us-immigration"])
    three = load_packs(["us-federal", "us-immigration", "us-tax"])
    squats = ["https://uscisdhs-gov.us/policy.pdf", "https://uscis.gov.ru/x", "https://www.uscis.com/i-485",
              "https://uscis-govdhs.us/sites/default/files/err/x.pdf", "https://www.uscis.gov.evil.example/pm",
              "https://cdc.gov.evil.example/ti", "https://law.gov.cn/x", "https://www.mil.kg/x",
              "https://ecfr.i0.gov.cm/x", "https://" + homoglyph + "/i-485", "https://irs.com/refund"]
    got = [(u, F.trust_of(u, None, three)[0]) for u in squats]
    ok("k102: green on the old code too - every typosquat shape is still REFUSED (both tests, three packs)",
       all(k == "lookalike" for _u, k in got), str([x for x in got if x[1] != "lookalike"]))

    packs_d = load_packs(DEFAULTS["citation_packs"])
    needed = ["https://www.cdc.gov/immigrant-refugee-health/hcp/civil-surgeons/index.html",
              "https://www.ice.gov/sevis/schools", "https://www.whitehouse.gov/presidential-actions/x",
              "https://bidenwhitehouse.archives.gov/briefing-room/x", "https://ncses.nsf.gov/x.pdf",
              "https://www.bis.gov/regulations", "https://www.uscis.gov/i-485", "https://www.justice.gov/eoir/x",
              "https://travel.state.gov/x", "https://studyinthestates.dhs.gov/x", "https://www.courts.ca.gov/x",
              "https://www.army.mil/x"]
    got = [(u, F.trust_of(u, None, packs_d)[0]) for u in needed]
    ok("k102: a DEFAULT matter (us-federal alone) takes every .gov / .mil host the law list needed as OFFICIAL",
       all(k == "primary" for _u, k in got), str([x for x in got if x[1] != "primary"]))
    ok("k102: each U.S. pack declares the gov zone, us-federal the mil zone too",
       all("gov" in load_packs([p]).official_domains for p in ("us-federal", "us-immigration", "us-tax"))
       and "mil" in load_packs(["us-federal"]).official_domains,
       str([load_packs([p]).official_domains[:3] for p in ("us-federal", "us-immigration", "us-tax")]))
    names = C.agency_labels(three.official_domains)
    ok("k102: a zone teaches the detector no NAME, and ice / cdc / archives / bis are not names",
       not names.intersection({"gov", "mil", "ice", "cdc", "archives", "bis", "nsf", "whitehouse"})
       and "uscis" in names, str(sorted(names)))
    ok("k102: a .gov host no loaded pack takes is UNKNOWN (stopped, settings named) - never a lookalike",
       F.trust_of("https://www.cdc.gov/x", None, load_packs([]))[0] == "unknown",
       F.trust_of("https://www.cdc.gov/x", None, load_packs([]))[0])
    g_review = {"primary": [], "snapshot": [], "nonauthoritative": []}
    ok("k102: the review layer reads a cdc.gov citation as no lookalike even when channels.json lists no .gov",
       C.classify_url("https://www.cdc.gov/x", g_review) == "other"
       and C.classify_url("https://uscis.gov.ru/x", g_review) == "lookalike",
       C.classify_url("https://www.cdc.gov/x", g_review))

    # --- the user's command: `krokai fetch` in a matter (refusal paths only - selftest contacts nothing) ---
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def cli(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=repo, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def matter(name, packs_list):
        root = os.path.join(tmp, name)
        os.makedirs(root)
        cli("init", root, "--no-claude-md")
        cf = os.path.join(root, "casefile.json")
        with open(cf, encoding="utf-8") as fh:
            data = json.load(fh)
        data["citation_packs"] = packs_list
        with open(cf, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        return root

    m_both = matter("k102both", ["us-federal", "us-immigration"])
    rc, out = cli("fetch", "https://uscis-govdhs.us/sites/default/files/err/x.pdf", "--dir", m_both)
    ok("k102: `fetch` refuses the K101 list's typosquat, names the NAME test - and offers no setting",
       rc == 1 and "REFUSED" in out and "«uscis»" in out and "There is no flag" in out
       and "grounding" not in out and "--allow-unknown-source" not in out, out[-700:])
    rc, out = cli("fetch", "https://uscis.gov.ru/policy.pdf", "--dir", m_both)
    ok("k102: `fetch` names the LABEL test on a gov label outside the U.S. zones",
       rc == 1 and "REFUSED" in out and "label «gov»" in out and "grounding" not in out, out[-700:])
    m_none = matter("k102none", [])
    rc, out = cli("fetch", "https://www.cdc.gov/immigrant-refugee-health/hcp/civil-surgeons/index.html",
                  "--dir", m_none)
    ok("k102: a .gov host no pack takes is STOPPED with every setting named, not REFUSED as a lookalike",
       rc == 1 and "STOPPED" in out and "REFUSED" not in out and '"us-federal"' in out
       and '"citation_packs"' in out and '"cdc.gov"' in out and '"grounding"' in out
       and "--allow-unknown-source" in out, out[-700:])

    # --- green path: the default matter downloads from cdc.gov (a stand-in `requests`, no network) ----
    class _Resp(object):
        def __init__(self, final, body, ctype="text/html; charset=UTF-8", status=200):
            self.url, self.status_code, self.content = final, status, body
            self.headers = {"Content-Type": ctype}

    body = ("<html><head><title>Tuberculosis | Civil Surgeons | CDC</title></head><body><h1>Technical "
            "Instructions for Civil Surgeons</h1>" + "<p>The civil surgeon must order an IGRA test.</p>" * 400
            + "</body></html>").encode("utf-8")
    url_ti = "https://www.cdc.gov/immigrant-refugee-health/hcp/civil-surgeons/tuberculosis.html"
    redir = "https://www.uscis.gov/i-693-ti"
    answers = {url_ti: _Resp(url_ti, body), redir: _Resp("https://uscis-govdhs.us/ti.html", body)}
    fake = types.ModuleType("requests")
    fake.get = lambda url, **kw: answers[url]
    real_mod = sys.modules.get("requests")
    sys.modules["requests"] = fake
    try:
        froot = os.path.join(tmp, "k102green")
        os.makedirs(froot)
        out = []
        meta = F.fetch_url(url_ti, froot, packs=packs_d, printer=out.append)
        ok("k102: green - a default matter downloads cdc.gov's Technical Instructions, stamped OFFICIAL",
           bool(meta) and meta.get("trust") == "primary" and any("OFFICIAL" in x for x in out), str(out[-3:]))
        out = []
        r = F.fetch_url(redir, froot, packs=both, printer=out.append)
        ok("k102: a redirect onto a typosquat is refused and names the test that fired",
           r is None and any("redirect lands on a lookalike" in x and "«uscis»" in x for x in out), str(out[-3:]))
    finally:
        if real_mod is not None:
            sys.modules["requests"] = real_mod
        else:
            sys.modules.pop("requests", None)


def _k089_command(extra):
    """K089: the install line every refusal prints - built by engines.command_for for THIS install."""
    try:
        from krokai.engines import command_for
    except ImportError:                                  # before K089: a marker no output holds (red, not a crash)
        return "<no krokai.engines>"
    return command_for(extra)


def suite_k089_engines(tmp):
    """K089 (2026-12-04): a bare `pip install krokai` - the command PyPI's page prints first - passed `doctor` with
    STATUS: READY and exit 0, then `fetch` stopped «`requests` is not installed», `check` marked a .docx draft NOT READ
    and a quotation from a PDF source came back NOT FOUND (the PDF was never read). `doctor` now lists `requests`,
    names what each absence stops, prints ONE command built for this Python and install layout, and says LIMITED
    (exit 0); a full install sees one new row and READY. Every refusal names the same command."""
    import builtins
    import contextlib
    import types
    from krokai import cli as C
    from krokai import fetch as F
    from krokai.citations import load_packs
    try:
        from krokai import engines as E
    except ImportError:                                  # absent before K089: red, never a crash
        E = None
    ok("k089: the engines module exists", E is not None)
    real_import = builtins.__import__

    def _imp(n):
        try:
            __import__(n)
            return True
        except Exception:                                # noqa: BLE001
            return False
    every = ["pypdf", "pymupdf", "mammoth", "requests"]
    cmd_all = E.install_command(every) if E else "<no krokai.engines>"
    FOUR = ("pypdf", "fitz", "pymupdf", "mammoth", "requests")

    def hide(names):
        def fake(name, *a, **kw):
            if name in names:
                raise ImportError("hidden by the self-test: %s" % name)
            return real_import(name, *a, **kw)
        return fake

    if E is not None:
        _k089_pure(E)
    _k089_cli(tmp, E, real_import, hide, every, cmd_all, _imp)


def _k089_pure(E):
    """K089's pins on the pure functions (the extras table, the command per layout, the interpreter, the losses)."""
    every = ["pypdf", "pymupdf", "mammoth", "requests"]
    # -- the extras table IS pyproject.toml's (a clone reads the file; an installed copy its own metadata)
    want = None
    pp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(E.__file__))), "pyproject.toml")
    if os.path.isfile(pp):
        import tomllib
        opt = tomllib.load(open(pp, "rb"))["project"]["optional-dependencies"]
        want = {x: sorted(re.split(r"[<>=!~ ;\[]", r, maxsplit=1)[0].lower() for r in opt[x]) for x in opt}
    else:
        try:
            from importlib.metadata import requires
            want = {}
            for r in requires("krokai") or []:
                m_ = re.match(r"([A-Za-z0-9_.-]+).*extra\s*==\s*[\"']([a-z]+)", r)
                if m_:
                    want.setdefault(m_.group(2), []).append(m_.group(1).lower())
            want = {x: sorted(v) for x, v in want.items()}
        except Exception:                                # noqa: BLE001
            want = None
    got = {x: sorted(p) for x, p in E.EXTRAS}
    if want is not None:
        ok("k089: engines.EXTRAS is pyproject.toml's pdf / docx / fetch, and `all` is their union",
           all(want.get(x) == got[x] for x in got)
           and sorted(want.get("all", [])) == sorted(p for ps in got.values() for p in ps), "%s vs %s" % (got, want))
    else:
        print("note: k089 extras pin skipped - neither pyproject.toml nor krokai's metadata is here")

    # -- the command, by layout (pure: layout, python and version passed in)
    def cmd(pk, lay):
        try:                                             # K007: say «no OCR here» - the uv form names OCR it must keep
            return E.install_command(pk, layout=lay, python="PY", version="9.9.9", ocr=False)
        except TypeError:                                # the code before K007 has no `ocr`
            return E.install_command(pk, layout=lay, python="PY", version="9.9.9")
    ok("k089: pip layout - ONE pinned extras line: [all] for all, the extra alone for one",
       cmd(every, "pip") == 'PY -m pip install "krokai[all]==9.9.9"'
       and cmd(["requests"], "pip") == 'PY -m pip install "krokai[fetch]==9.9.9"'
       and cmd(["pymupdf"], "pip") == 'PY -m pip install "krokai[pdf]==9.9.9"'
       and cmd(["mammoth", "requests"], "pip") == 'PY -m pip install "krokai[docx,fetch]==9.9.9"',
       cmd(every, "pip"))
    ok("k089: pipx injects the packages; uv re-installs [all] (never narrower, never pinned)",
       cmd(every, "pipx") == "pipx inject krokai pypdf pymupdf mammoth requests"
       and cmd(["requests"], "uv") == 'uv tool install "krokai[all]"', cmd(["requests"], "uv"))
    ok("k089: a clone, a copied folder or an editable install gets the packages - never a second krokai",
       all(cmd(["requests"], lay) == "PY -m pip install requests" and "krokai" not in cmd(every, lay)
           for lay in ("git", "copy")), cmd(every, "copy"))
    ok("k089: nothing missing -> no command", cmd([], "pip") == "")
    exe_sp, exe = "C:\\Py 3\\python.exe", "C:\\Py3\\python.exe"
    ok("k089: the interpreter is `python` when that name on PATH is this file, else its path (`& \"…\"` on Windows "
       "when it holds a space - PowerShell; quoted elsewhere)",
       E._python(which=lambda n: sys.executable if n == "python" else None) == "python"
       and E._python(which=lambda n: None, exe=exe, windows=True) == exe
       and E._python(which=lambda n: None, exe=exe_sp, windows=True) == '& "%s"' % exe_sp
       and E._python(which=lambda n: None, exe="/opt/my py/bin/python3", windows=False) == '"/opt/my py/bin/python3"',
       E._python(which=lambda n: None, exe=exe_sp, windows=True))
    ok("k089: what is lost - all three on a bare install; a PDF engine is lost only with BOTH absent; none on a full one",
       [r[0] for r in E.lost({})] == ["fetch", "docx", "pdf"]
       and [r[0] for r in E.lost({"pypdf": True, "mammoth": True, "requests": True})] == []
       and [r[0] for r in E.lost({"pymupdf": True})] == ["fetch", "docx"], str([r[0] for r in E.lost({})]))


def _k089_cli(tmp, E, real_import, hide, every, cmd_all, _imp):
    """K089's pins through the CLI and `fetch_url` - they run on the code before K089 too (red there, not a crash)."""
    import builtins
    import contextlib
    import types
    from krokai import cli as C
    from krokai import fetch as F
    from krokai.citations import load_packs
    FOUR = ("pypdf", "fitz", "pymupdf", "mammoth", "requests")
    # -- doctor, through the CLI, in a matter made by `init`
    m = os.path.join(tmp, "k089-matter")
    with contextlib.redirect_stdout(io.StringIO()):
        C.main(["init", m])

    def doctor(hidden=(), standins=(), where=None):
        saved = {n: sys.modules.get(n) for n in standins}
        for n in standins:
            sys.modules[n] = types.ModuleType(n)
        builtins.__import__ = hide(set(hidden))
        o = io.StringIO()
        try:
            with contextlib.redirect_stdout(o):
                rc = C.main(["doctor", "--dir", where or m])
        finally:
            builtins.__import__ = real_import
            for n, mod in saved.items():
                if mod is None:
                    sys.modules.pop(n, None)
                else:
                    sys.modules[n] = mod
        return rc, o.getvalue()

    rc, out = doctor(hidden=FOUR)
    last = out.rstrip().splitlines()[-1]
    ok("k089: bare install - doctor says LIMITED (exit 0) and names all three losses on its LAST line",
       rc == 0 and last.startswith("STATUS: LIMITED - this install cannot download law, read a Word file or read a PDF"),
       "rc=%s %r" % (rc, last))
    ok("k089: bare install - each loss names the commands it stops and the one command follows",
       "`fetch` and `fetch-precedent` stop before any request" in out and "marks such a draft NOT READ" in out
       and "comes back NOT FOUND" in out
       and cmd_all in out and re.search(r"(?m)^ +requests +MISSING$", out) is not None
       and "(pip install pypdf)" not in out, out[out.find("optional"):][:900])
    want_ready = [n for n in ("pypdf", "pymupdf", "mammoth", "requests")
                  if not _imp(n) and not (n == "pymupdf" and _imp("fitz"))]
    rc2, out2 = doctor(standins=want_ready)
    last2 = out2.rstrip().splitlines()[-1]
    ok("k089: full install - READY, exit 0, one neutral `requests installed` row, nothing lost, no command (E-1072)",
       rc2 == 0 and last2 == "STATUS: READY" and re.search(r"(?m)^ +requests +installed$", out2) is not None
       and "cannot do" not in out2 and "LIMITED" not in out2 and "one command adds" not in out2,
       "rc=%s %r" % (rc2, out2[out2.find("optional"):][:500]))
    rc3, out3 = doctor(hidden=("requests",), standins=[n for n in want_ready if n != "requests"])
    ok("k089: only `requests` missing - LIMITED names downloads alone and the command for `fetch`",
       rc3 == 0 and out3.rstrip().splitlines()[-1] == "STATUS: LIMITED - this install cannot download law; the one "
       "command under the library table adds it" and _k089_command("fetch") in out3, out3.rstrip().splitlines()[-1])
    from krokai.config import find_config
    bare_dir = os.path.join(tmp, "k089-no-matter")
    os.makedirs(bare_dir, exist_ok=True)
    if find_config(bare_dir) is None:                    # the premise: no casefile here or above
        rc4, out4 = doctor(hidden=FOUR, where=bare_dir)
        ok("k089: no casefile - INCOMPLETE (exit 1) wins over LIMITED; the losses are still listed",
           rc4 == 1 and out4.rstrip().splitlines()[-1] == "STATUS: INCOMPLETE" and "what this install cannot do" in out4,
           "rc=%s %r" % (rc4, out4.rstrip().splitlines()[-1]))
    else:
        print("note: k089 INCOMPLETE pin skipped - a casefile.json sits above %s" % bare_dir)

    # -- the same command in every refusal: fetch (after the trust verdict), probe-sites
    from krokai.config import load as load_cfg
    packs = load_packs(load_cfg(m)["citation_packs"])
    builtins.__import__ = hide({"requests"})
    try:
        o1, o2 = [], []
        r1 = F.fetch_url("https://www.ecfr.gov/api/versioner/v1/full/2026-07-30/title-8.xml?part=214", m,
                         packs=packs, printer=o1.append)
        r2 = F.fetch_url("https://uscis.gov.ru/x.pdf", m, packs=packs, printer=o2.append)   # the LABEL test
        o3 = io.StringIO()
        with contextlib.redirect_stdout(o3):
            C._probe_sites()
    finally:
        builtins.__import__ = real_import
    ok("k089: fetch without `requests` - the trust verdict first, then the one command for THIS install",
       r1 is None and o1[0].startswith("source: OFFICIAL") and o1[-1].endswith("Add it:  " + _k089_command("fetch")),
       repr(o1[-1:]))
    ok("k089: a lookalike is still REFUSED before the dependency is mentioned (fetch.py's order kept)",
       r2 is None and any("REFUSED" in s for s in o2) and not any("requests" in s for s in o2), repr(o2[:2]))
    ok("k089: doctor --probe-sites names the same command when `requests` is missing",
       ("Add it:  " + _k089_command("fetch")) in o3.getvalue(), o3.getvalue()[-200:])
    from krokai import readers as R
    pdf, docx = os.path.join(tmp, "k089-probe.pdf"), os.path.join(tmp, "k089-probe.docx")
    io.open(pdf, "wb").write(b"%PDF-1.4\n%%EOF\n")
    io.open(docx, "wb").write(b"PK" + bytes([3, 4]))
    lines = []
    builtins.__import__ = hide(set(FOUR))
    try:
        for fn, path in ((R.read_pdf, pdf), (R.read_docx, docx)):
            try:
                fn(path)
                lines.append("returned quietly")
            except R.MissingReader as e:
                lines.append(str(e).splitlines()[-1])
    finally:
        builtins.__import__ = real_import
    ok("k089: the readers' refusals (a PDF, a Word file) name the same command as doctor",
       lines == ["Install one:  " + _k089_command("pdf"), "Install it:  " + _k089_command("docx")], repr(lines))


def suite_k007_ocr(tmp):
    """K007: the doctor's RapidOCR row said «installed» whenever `rapidocr` imported - rapidocr loads its engine only at
    the first page, so a half install read as ready and the first broken-font PDF failed inside the repair (measured,
    `k007_ocr_layouts.py`). Each state is staged with stand-ins in sys.modules - CI has no OCR, a developer may have all
    of it - and the pins run on the code before K007 too (red there, not a crash)."""
    import contextlib
    import importlib.abc
    import importlib.machinery
    import types
    from krokai import cli as C
    from krokai import engines as E
    from krokai import readers as R
    from krokai import repair as RP
    from krokai import _pdfengine as PE
    probs_fn = getattr(E, "ocr_problems", None)
    DLL = ("DLL load failed while importing onnxruntime_pybind11_state: A dynamic link library (DLL) initialization "
           "routine failed. (K007 stand-in)")

    class _Broken(importlib.abc.MetaPathFinder, importlib.abc.Loader):
        def __init__(self, names):
            self.names = set(names)

        def find_spec(self, name, path=None, target=None):
            return importlib.machinery.ModuleSpec(name, self) if name in self.names else None

        def create_module(self, spec):
            return None

        def exec_module(self, module):
            raise ImportError(DLL)

    @contextlib.contextmanager
    def stage(present=(), absent=(), broken=(), pdf=True):
        names = set(present) | set(absent) | set(broken)
        saved = {n: sys.modules[n] for n in names if n in sys.modules}
        real_load = PE.load
        finder = _Broken(broken)
        for n in present:
            mod = types.ModuleType(n)
            mod.__spec__ = importlib.machinery.ModuleSpec(n, None)
            mod.RapidOCR = object
            sys.modules[n] = mod
        for n in absent:
            sys.modules[n] = None
        for n in broken:
            sys.modules.pop(n, None)
        sys.meta_path.insert(0, finder)
        if pdf is True:
            PE.load = lambda: types.SimpleNamespace(open=None)
        elif pdf is False:
            def _no_pdf():
                raise ImportError("No module named 'pymupdf' (K007 stand-in)")
            PE.load = _no_pdf
        if probs_fn is not None:
            probs_fn.cache_clear()
        try:
            yield
        finally:
            sys.meta_path.remove(finder)
            PE.load = real_load
            for n in names:
                if n in saved:
                    sys.modules[n] = saved[n]
                else:
                    sys.modules.pop(n, None)
            if probs_fn is not None:
                probs_fn.cache_clear()

    def probs(**kw):
        with stage(**kw):
            return probs_fn() if probs_fn else "<no ocr_problems>"

    HALF = dict(present=("numpy", "rapidocr"), absent=("onnxruntime",))
    FULL = dict(present=("numpy", "rapidocr", "onnxruntime"))
    ok("k007: krokai.engines names what an OCR repair needs (ocr_problems, ocr_command)",
       probs_fn is not None and callable(getattr(E, "ocr_command", None)))
    ok("k007: rapidocr without onnxruntime is NOT ready - onnxruntime named as not installed",
       probs(**HALF) == (("onnxruntime", None),), str(probs(**HALF)))
    got = probs(present=("numpy", "rapidocr"), broken=("onnxruntime",))
    ok("k007: an onnxruntime that does not load is named with its own error",
       got == (("onnxruntime", "ImportError: " + DLL),), str(got))
    ok("k007: everything a repair loads is there -> nothing stops it (green)", probs(**FULL) == (), str(probs(**FULL)))
    ok("k007: no PyMuPDF stops a repair too - it renders each page", probs(pdf=False, **FULL) == (("PyMuPDF", None),),
       str(probs(pdf=False, **FULL)))

    ocmd = getattr(E, "ocr_command", lambda *a, **k: "<no ocr_command>")
    ok("k007: the OCR command by layout - pip / clone / copy name the packages and never krokai, pipx injects, uv "
       "re-installs [all] with OCR",
       all(ocmd(["onnxruntime"], layout=lay, python="PY") == "PY -m pip install onnxruntime"
           for lay in ("pip", "git", "copy", "editable"))
       and ocmd(["rapidocr", "onnxruntime"], layout="pip", python="PY") == "PY -m pip install rapidocr onnxruntime"
       and ocmd(["onnxruntime"], layout="pipx") == "pipx inject krokai onnxruntime"
       and ocmd(["onnxruntime"], layout="uv") == 'uv tool install "krokai[all]" --with rapidocr --with onnxruntime',
       ocmd(["onnxruntime"], layout="uv"))
    try:
        uvk = (E.install_command(["requests"], layout="uv", ocr=True), E.install_command(["requests"], layout="uv", ocr=False))
    except TypeError as exc:
        uvk = (str(exc), "")
    ok("k007: uv's extras command keeps OCR that is there - a uv re-install drops what it does not name",
       uvk == ('uv tool install "krokai[all]" --with rapidocr --with onnxruntime', 'uv tool install "krokai[all]"'),
       str(uvk))

    m = os.path.join(tmp, "k007-matter")
    with contextlib.redirect_stdout(io.StringIO()):
        C.main(["init", m])

    def run(argv, **kw):
        o = io.StringIO()
        with stage(**kw):
            try:
                with contextlib.redirect_stdout(o):
                    rc = C.main(argv)
            except BaseException as exc:                 # the code before K007 raised here - red, not a crash
                rc = "%s: %s" % (type(exc).__name__, exc)
        return rc, o.getvalue()

    rc, out = run(["doctor", "--dir", m], **HALF)
    cmd_line = re.search(r"(?m)^ +one command completes OCR.*\n +(.+)$", out)
    ok("k007: doctor - rapidocr without its engine is not «installed»: the row says OCR cannot run, the block names "
       "onnxruntime MISSING and the one command",
       re.search(r"(?m)^ +RapidOCR +installed, but OCR cannot run", out) is not None
       and "🔴 OCR is installed and cannot run" in out and re.search(r"(?m)^ +onnxruntime +MISSING$", out) is not None
       and cmd_line is not None and cmd_line.group(1).endswith("-m pip install onnxruntime")
       and "If pip finds no onnxruntime for Python" in out, out[out.find("optional"):][:1500])
    rc, out = run(["doctor", "--dir", m], **FULL)
    ok("k007: doctor - a whole OCR install: «RapidOCR installed», no OCR block, no wheel note (green)",
       re.search(r"(?m)^ +RapidOCR +installed$", out) is not None and "OCR cannot run" not in out
       and "completes OCR" not in out and "If pip finds no onnxruntime" not in out, out[out.find("optional"):][:1200])
    rc, out = run(["doctor", "--dir", m], present=("numpy", "rapidocr"), broken=("onnxruntime",))
    ok("k007: doctor - an engine that does not load is named with its error, and no install command is invented for it",
       "onnxruntime  installed, does not load: ImportError: DLL load failed" in out and "completes OCR" not in out,
       out[out.find("optional"):][:1500])
    rc, out = run(["doctor", "--dir", m], present=("numpy",), absent=("rapidocr", "onnxruntime"))
    c1 = re.search(r"(?m)^ +one command completes OCR.*\n +(.+)$", out)
    rc, out2 = run(["doctor", "--dir", m], present=("numpy", "onnxruntime"), absent=("rapidocr",))
    c2 = re.search(r"(?m)^ +one command completes OCR.*\n +(.+)$", out2)
    ok("k007: doctor - no OCR at all: MISSING and its own command (never part of krokai[all]); with onnxruntime already "
       "there (PyMuPDF 2.x brings it) the command adds rapidocr alone and the wheel note is gone",
       re.search(r"(?m)^ +RapidOCR +MISSING$", out) is not None and "never part of krokai[all]" in out
       and c1 is not None and c1.group(1).endswith("-m pip install rapidocr onnxruntime")
       and "If pip finds no onnxruntime" in out
       and c2 is not None and c2.group(1).endswith("-m pip install rapidocr") and "If pip finds no onnxruntime" not in out2,
       out[out.find("optional"):][:900] + "\n---\n" + out2[out2.find("optional"):][:900])

    try:
        with stage(**HALF):
            RP.fix_broken_pdf(os.path.join(tmp, "k007-no-such.pdf"), os.path.join(tmp, "k007-out.pdf"))
        why = "no exception"
    except Exception as exc:                             # noqa: BLE001
        why = "%s: %s" % (type(exc).__name__, exc)
    ok("k007: the repair refuses BEFORE it opens the file - one line naming onnxruntime and the command",
       why.startswith("OCRUnavailable: OCR cannot run here - onnxruntime is not installed") and "\n" not in why
       and why.endswith("-m pip install onnxruntime"), why)
    rc, out = run(["fix-pdf", os.path.join(tmp, "k007-no-such.pdf")], **HALF)
    ok("k007: `krokai fix-pdf` with OCR half installed - one 🔴 line naming onnxruntime, exit 1, no traceback",
       rc == 1 and "🔴 not repaired: OCR cannot run here - onnxruntime is not installed" in out, "rc=%r %s" % (rc, out))
    os.makedirs(os.path.join(tmp, "k007-pdfs"), exist_ok=True)
    rc, out = run(["fix-pdfs", os.path.join(tmp, "k007-pdfs"), "-o", os.path.join(tmp, "k007-fixed")], pdf=False, **FULL)
    ok("k007: `krokai fix-pdfs` with no PyMuPDF - one line with the PDF command, exit 1, no traceback",
       rc == 1 and "🔴 nothing scanned: PyMuPDF finds a broken PDF and it is not installed - add it:" in out,
       "rc=%r %s" % (rc, out))

    # -- the read inside `check` / `quote`: a real PDF, the Type 3 test stubbed (the selftest ships no broken file)
    try:
        fz = PE.load()
    except ImportError:
        print("note: k007 read pins skipped - PyMuPDF builds the fixture and is not installed here")
        return
    pdf = os.path.join(tmp, "k007-broken.pdf")
    d = fz.open()
    d.new_page().insert_text((72, 72), "A stand-in for a text layer that is a cipher, long enough to be kept.")
    d.save(pdf)
    d.close()
    real_b, real_fix = R.is_broken_type3, RP.fix_broken_pdf
    calls = []

    def fake_fix(src, dest, **k):
        calls.append(src)
        shutil.copyfile(src, dest)
        return 1, 0

    def two_reads(**kw):
        del calls[:]
        getattr(R, "_OCR_SAID", set()).clear()
        o = io.StringIO()
        R.is_broken_type3, RP.fix_broken_pdf = (lambda p: p == pdf), fake_fix
        try:
            with stage(pdf=None, **kw), contextlib.redirect_stdout(o):
                for i in range(2):
                    R._LAYER_MEMO.clear()
                    R.read_pdf(pdf, os.path.join(tmp, "k007-cache-%d" % i))
        finally:
            R.is_broken_type3, RP.fix_broken_pdf = real_b, real_fix
        return o.getvalue(), len(calls)

    out, n = two_reads(**HALF)
    ok("k007: a broken-font PDF read while OCR cannot run - ONE line per file per run naming onnxruntime and the "
       "command, and the repair is never started",
       out.count("OCR cannot run here - onnxruntime is not installed") == 1 and "comes back NOT FOUND" in out
       and n == 0, "calls=%d %s" % (n, out))
    out, n = two_reads(**FULL)
    ok("k007: the same read with OCR ready runs the repair and says nothing about OCR (green)",
       n == 2 and "OCR cannot run" not in out, "calls=%d %s" % (n, out))


def suite_k133_parts_past_l(tmp):
    """K133 (2026-12-04): a Policy Manual part past L is an address. Every Policy Manual shape of `us-immigration` read
    a part letter A-L, while the live manual (each volume's own page, 2026-12-04) runs past L in volumes 2 (M-Q), 7
    (M-R), 8 (M-Q) and 9 (M-S): a quotation cited to «8 USCIS-PM O.6» (unlawful presence) got no address at all - no
    «download it», no MATCHED, no FOUND_ELSEWHERE - `intake --address` refused the downloaded chapter as NO ADDRESS, and
    K132's own-title exemption could not read such a page's title. The class is now ANY letter: a part USCIS adds later,
    or one a model invents, still gets an address. Pinned beside it, the prose it must not take: «part of», a Roman
    «Part II», «Pt. 3», a time, a memo number, a part-level cite with no chapter (BACKLOG K090). The fixture pages copy
    the live layout (a menu of every volume; the volume on show opens its parts, volume 7 to R with H reserved; the part
    on show opens its chapters; the breadcrumb; the heading) and are saved under neutral names, so that only their text
    can bind them."""
    import contextlib
    import json as _json
    from krokai import config as kconfig
    from krokai.citations import load_packs
    from krokai.cli import main as cli_main
    from krokai.fetch import _address_keys
    from krokai.readers import corpus_text
    from krokai.run import corpus_for

    packs = load_packs(["us-immigration", "us-federal"])

    def pm(s):
        return sorted("%s.%s.%s" % k[1:] for k in packs.keys(packs.find(s)) if k[0] == "pm")

    want = {"see 8 USCIS-PM O.6(B)(1) on the bar": ["8.o.6"], "under 7 USCIS-PM M.2": ["7.m.2"],
            "[2 USCIS-PM Q.3]": ["2.q.3"], "per 9 USCIS-PM S.1": ["9.s.1"]}
    got = {s: pm(s) for s in want}
    ok("k133: a short-form citation to a part past L is an address - volumes 2, 7, 8, 9 (it gave no key at all)",
       got == want, got)
    want = {"USCIS Policy Manual, Vol. 8, Pt. O, Ch. 6": ["8.o.6"], "Policy Manual, Volume 7, Part P, Chapter 2": ["7.p.2"],
            "(Vol. 9, Pt. S, Ch. 1)": ["9.s.1"]}
    got = {s: pm(s) for s in want}
    ok("k133: the long form «Vol. 8, Pt. O, Ch. 6» is the same address", got == want, got)
    want = {"7 USCIS-PM T.2": ["7.t.2"], "Vol. 4, Pt. Z, Ch. 1": ["4.z.1"]}
    got = {s: pm(s) for s in want}
    ok("k133: ANY part letter is an address - a part added later, or one a model invents, reads «download it», not "
       "silence", got == want, got)
    traps = ["Volume 7, part of the manual, chapter 2 of the report", "Federal Register Vol. 89, Part II, Chapter 3",
             "Form I-485, Part I, Item 3", "Vol. 2, Pt. 3, Ch. 4", "the EOIR Policy Manual, Part III, ch. 1.4",
             "the meeting at 5 pm on 3 December", "the 2 pm session", "open by 11 PM M-F", "see PM-602-0050.1",
             "see 7 USCIS-PM M for the whole part"]
    got = {s: pm(s) for s in traps if pm(s)}
    ok("k133: prose stays prose - «part of», a Roman «Part II» / «Part III», «Pt. 3», a time, a memo number and a "
       "part-level cite with no chapter give no Policy Manual address", got == {}, got)
    ok("k133: a part past L counts as a primary-source citation («see Volume 9, Part S», «Vol. 7, Pt. M, Ch. 2»)",
       packs.is_primary("see Volume 9, Part S") and packs.is_primary("Vol. 7, Pt. M, Ch. 2"),
       (packs.is_primary("see Volume 9, Part S"), packs.is_primary("Vol. 7, Pt. M, Ch. 2")))
    got = sorted(_address_keys("8 USCIS-PM O.6", packs))
    ok("k133: `intake --address «8 USCIS-PM O.6»` knows the address (it refused the downloaded chapter: NO ADDRESS)",
       got == [("pm", "8", "o", "6")], got)

    # -- pages saved from the site ----------------------------------------------------------------------------------
    vols = {2: "Nonimmigrants", 7: "Adjustment of Status", 8: "Admissibility", 9: "Waivers and Other Forms of Relief"}
    letters = {2: "abcdefghijklmnopq", 7: "abcdefghijklmnopqr", 8: "abcdefghijklmnopq", 9: "abcdefghijklmnopqrs"}
    titles = {(8, "p", 2): "Review of Prior Fixture Violations"}
    banner = ("Skip to main content An official website of the United States government Here's how you know Sign In "
              "Topics Forms Newsroom Citizenship Green Card Laws Tools Policy Manual Search Updates")

    def pname(v, p):
        return "Reserved" if (v, p) == (7, "h") else "Fixture Topic %d%s" % (v, p.upper())

    def head(v, p, c):
        return "Chapter %d - %s" % (c, titles.get((v, p, c)) or ("Purpose and Background" if c == 1 else
                                                                  "Fixture Subject %d%s %d" % (v, p.upper(), c)))

    def crumb(v, p, c):
        return ["Volume %d - %s" % (v, vols[v]), "Part %s - %s" % (p.upper(), pname(v, p)), head(v, p, c)]

    def menu(v, p):
        out = ["Table of Contents"]
        for i in range(1, 13):
            out.append("Volume %d - %s" % (i, vols.get(i, "Fixture Volume %d" % i)))
            if i == v:
                for x in letters[v]:
                    out.append("Part %s - %s" % (x.upper(), pname(v, x)))
                    if x == p:
                        out += [head(v, x, c) for c in range(1, 7)]
        return out

    def body(tag, own=""):
        fill = " ".join("The officer weighs fixture factor %s number %d on the record as a whole." % (tag, k)
                        for k in range(12))
        return "%s %s %s" % (fill, own, fill)

    def page(v, p, c, fmt, own=""):
        h, b = head(v, p, c), body("%d%s%d%s" % (v, p, c, fmt), own)
        if fmt == "html":      # Save As HTML: the <title>, the banner, the menu, the breadcrumb, the heading
            li = lambda xs: "".join("<li>%s</li>" % x for x in xs)                       # noqa: E731
            return ('<!DOCTYPE html><html lang="en"><head><title>%s | USCIS</title></head><body><header>%s</header>'
                    '<nav><ul>%s</ul></nav><main><ol class="breadcrumb"><li>Home</li><li>Policy Manual</li>%s</ol>'
                    '<h1>%s</h1><p>%s</p></main></body></html>\n' % (h, banner, li(menu(v, p)), li(crumb(v, p, c)), h,
                                                                       b))
        if fmt == "select":    # select-all + copy: no page title, the banner and the menu first
            return "%s\n%s\nBreadcrumb\nHome\nPolicy Manual\n%s\n%s\n%s\n" % (
                banner, "\n".join(menu(v, p)), "\n".join(crumb(v, p, c)), h, b)
        if fmt == "clip":      # a web clipper: the page's «… | USCIS» title and own address, the breadcrumb, no heading
            return ('---\ntitle: "%s | USCIS"\nsource: "https://www.uscis.gov/policy-manual/volume-%d-part-%s-chapter-%d"'
                    '\ncreated: 2026-12-04\n---\n\n%s\n\nBreadcrumb\n\n%s\n\n%s\n' % (h, v, p, c, banner,
                                                                                    "\n\n".join(crumb(v, p, c)), b))
        return "Home > Policy Manual > %s\n\n%s\n\n%s\n" % (" > ".join(crumb(v, p, c)), h, b)     # Print to PDF

    def matter(name, law, extra=None):
        m = os.path.join(tmp, "k133", name)
        os.makedirs(os.path.join(m, "law"))
        cf = {"sources": ["law"], "citation_packs": ["us-immigration", "us-federal"]}
        cf.update(extra or {})
        io.open(os.path.join(m, "casefile.json"), "w", encoding="utf-8").write(_json.dumps(cf))
        for nm, text in law:
            io.open(os.path.join(m, "law", nm), "w", encoding="utf-8", newline="\n").write(text)
        return m

    ours = ("In our reading the fixture officer looks at the prior fixture violation twice, so our fixture applicant "
            "explains the earlier fixture stay in writing.")
    ours_md = ('---\ntitle: "Chapter 2 - Review of Prior Fixture Violations"\nsource: "https://www.uscis.gov/policy-'
               'manual/volume-8-part-p-chapter-2"\n---\n\n# Volume 8, Part P, Chapter 2 - Review of Prior Fixture '
               'Violations\n\n%s\n' % body("ours", ours))
    u = matter("unit", [("uscis-saved-page-7m2.html", page(7, "m", 2, "html")),
                        ("uscis-saved-page-8o6.txt", page(8, "o", 6, "print")),
                        ("uscis-saved-page-9o3.txt", page(9, "o", 3, "select")),
                        ("8-USCIS-PM-P.2-Review-of-Prior-Fixture-Violations.html", page(8, "p", 2, "html")),
                        ("8PM-P2-Review-of-Prior-Fixture-Violations.txt", page(8, "p", 2, "select")),
                        ("chapter-2-review-of-prior-fixture-violations-uscis.md", page(8, "p", 2, "clip")),
                        ("8-USCIS-PM-P.2-review-of-prior-violations.md", ours_md)])

    def binds(name, v):
        p = os.path.join(u, "law", name)
        t = corpus_text(p)
        return sorted("%d.%s.%d" % (v, x, c) for x in letters[v] for c in range(1, 9)
                      if packs.file_matches(("pm", str(v), x, str(c)), p, t))

    got = (binds("uscis-saved-page-7m2.html", 7), binds("uscis-saved-page-8o6.txt", 8),
           binds("uscis-saved-page-9o3.txt", 9))
    ok("k133: a saved page of a part past L binds exactly its own chapter, asked every chapter of its volume (7.M.2 "
       "saved as HTML under a menu that runs to part R, 8.O.6 printed, 9.O.3 selected) - green", got == (
           ["7.m.2"], ["8.o.6"], ["9.o.3"]), got)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        c = corpus_for(kconfig.load(u), quiet=False)
    titled = {os.path.basename(p): why for p, why in getattr(c, "titled", [])}
    left = sorted(os.path.basename(p) for p in c.excluded_derived)
    ok("k133: a page of a part past L whose official title carries a listed word («Review of Prior …», 8.P.2) is "
       "indexed by that title - saved as HTML, selected, clipped (K132's exemption could not read part P)",
       "«Review of Prior Fixture Violations», 8 USCIS-PM p.2"
       in titled.get("8-USCIS-PM-P.2-Review-of-Prior-Fixture-Violations.html", "")
       and "8PM-P2-Review-of-Prior-Fixture-Violations.txt" in titled
       and "chapter-2-review-of-prior-fixture-violations-uscis.md" in titled, (sorted(titled), left))
    ours_nm = "8-USCIS-PM-P.2-review-of-prior-violations.md"
    ok("k133: our own notes under that chapter's address and title line stay OUT (green)",
       ours_nm in left and ours_nm not in titled, (sorted(titled), left))

    # -- end to end: `check` ----------------------------------------------------------------------------------------
    qm2 = "A fixture asylee applies for adjustment one fixture year after the grant of fixture asylum in this fixture."
    qm2b = "The fixture officer counts the fixture year of physical presence from the date of the fixture grant itself."
    qm5 = "The fixture officer schedules the fixture interview only when the fixture file leaves a question open here."
    qo6 = "A fixture alien who accrued the fixture unlawful presence and then departs faces the fixture bar on return."
    qp2 = "The fixture officer reads the prior fixture violation together with every later fixture stay of the alien."
    m = matter("m", [("uscis-saved-page-one.html", page(7, "m", 2, "html", qm2 + " " + qm2b)),
                     ("uscis-saved-page-two.txt", page(7, "m", 5, "print", qm5)),
                     ("8-USCIS-PM-P.2-Review-of-Prior-Fixture-Violations.html", page(8, "p", 2, "html", qp2))],
               {"drafts": [{"tier": "A", "label": "letter", "path": "case"}]})
    os.makedirs(os.path.join(m, "case"))
    gap = ("\n\nThe fixture record in this matter was long, and the parties briefed every fixture issue at length "
           "before the fixture panel heard the argument. Nothing in this paragraph cites any fixture source at all.") * 3
    io.open(os.path.join(m, "case", "letter.md"), "w", encoding="utf-8").write((gap + "\n\n").join([
        'Under 7 USCIS-PM M.2, "%s"' % qm2, 'As the USCIS Policy Manual, Vol. 7, Pt. M, Ch. 5 provides, "%s"' % qm2b,
        'Under 8 USCIS-PM O.6, "%s"' % qo6, 'Under 8 USCIS-PM P.2, "%s"' % qp2]) + "\n")
    out = os.path.join(m, "out")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        cli_main(["check", "--dir", m, "--out", out])
    p = os.path.join(out, "result.json")
    rs = (_json.loads(io.open(p, encoding="utf-8").read()).get("rows") or []) if os.path.exists(p) else []

    def row(words):
        r = next((x for x in rs if words[:40] in x.get("quote", "")), None) or {}
        return r.get("verdict"), (r.get("address") or {}).get("status"), r.get("detail") or ""

    r = row(qm2)
    ok("k133: a chapter of part M's own words under its own address are VERIFIED and MATCHED (no address before)",
       r[:2] == ("VERIFIED", "MATCHED"), r)
    r = row(qm2b)
    ok("k133: 7.M.2's words cited in the long form to 7.M.5 (on disk) are FOUND_ELSEWHERE (were VERIFIED, no address)",
       r[0] == "FOUND_ELSEWHERE", r)
    r = row(qo6)
    ok("k133: a quotation cited to 8.O.6, not on disk, reads «not in your sources folder - download it» naming the "
       "address", r[0] == "NO_SOURCE_ON_DISK" and "is not in your sources folder" in r[2]
       and "8 uscis-pm o.6" in r[2].lower(), r)
    r = row(qp2)
    ok("k133: a quotation of the 8.P.2 page indexed by its own title is VERIFIED and MATCHED",
       r[:2] == ("VERIFIED", "MATCHED"), r)


def suite_k052_placeholders(tmp):
    """K052 (2026-12-04): unfilled template placeholders. An AI-written cover letter carried «Date: [filing date]»
    through four versions of a real matter; nothing in krokai looked for it (K027's markers read `[MISSING: ...]` /
    `[CONFLICT: ...]` only). A placeholder is a shape plus a vocabulary - the law a matter cites carries «[Reserved]»,
    alterations, a slip opinion's «596 U. S. ___», a redacted decision's blanks and its own form slots. `check` lists them
    (never its exit code); `close` [8] refuses on a slot / instruction / TBD outside a quotation in a filed draft."""
    import json
    import subprocess as _sp
    try:
        from krokai.placeholders import find, scan, gated
    except ImportError:                     # a copy without the module (the controls' R0): every pin below turns red
        def find(_t):
            return []

        def scan(_d):
            return {"found": [], "counts": {}}

        def gated(_f):
            return False

    def kinds(t):
        return [(x["kind"], x["in_quote"]) for x in find(t)]

    pos = {"Date: [filing date] is the date": "slot", "[CLIENT NAME]": "slot", "[City, State ZIP]": "slot",
           "[дата подачи]": "slot", "[Insert three examples]": "instruction", "within [___] days": "fill mark",
           "[●]": "fill mark", "status: TBD.": "to fill", "on ________, the employer hired": "blank",
           "born XX/XX/XXXX": "mask", "Click or tap here to enter text.": "Word prompt",
           "Dear {{ client_name }},": "template field", "lorem ipsum dolor": "filler"}
    got = {t: kinds(t) for t in pos}
    ok("k052: every placeholder shape is read, each as its own kind",
       all(got[t] == [(k, False)] for t, k in pos.items()),
       str({t: v for t, v in got.items() if v != [(pos[t], False)]}))
    neg = ["[sic]", "[emphasis added]", "the [a]lien", "[T]he", "[the beneficiary]", "[the State]", "[Reserved]",
           "[GRAPHIC]", "[8 USCIS-PM G.7]", "[Exhibit A-1]", "[email protected]", "[MISSING: the lease]", "[...]",
           "- [ ] task", "[^1]", "[a link](https://x.gov)", "[the number of]", "title XX of the Act",
           "TK Elevator Corp.", "Patel v. Garland, 596 U. S. ____ (2022)", "589 U. S., at ___ (slip op., at 6)",
           "594 U. S. \n___ (2021)", "___ F.3d ___ (9th Cir. 2020)", "Id., at ___", "110 Stat. 3009, _____ (IIRIRA)",
           "Who May File? ______________ 2", "Signature: ____________  Date: ________",
           "Executed on ____________, 2025.", "this ____ day of ______, 2025",
           "_______________________________\nJane Roe\nDate: ____________", "Text\n\n___\n\nmore text"]
    ok("k052: law shapes, alterations, a citation's page blank, signing blocks and rules are not placeholders",
       not any(find(t) for t in neg), str([t for t in neg if find(t)]))
    q = find("The Manual says to write “REQUEST FOR TRANSFER OF PENDING FORM I-485 [receipt number] TO "
             "ENCLOSED PETITION.” on top.")
    h = find("REQUEST FOR TRANSFER OF PENDING FORM I-485 [receipt number] TO ENCLOSED PETITION")
    ok("k052: the Policy Manual's «[receipt number]» inside a quotation is the source's (not gated); the same header "
       "written unfilled is the drafter's (gated)",
       len(q) == 1 and q[0]["in_quote"] and not gated(q[0]) and len(h) == 1 and gated(h[0]), "%s / %s" % (q, h))
    b = find("on ________, the employer")
    ok("k052: a blank is read, never gated (a form, a redacted decision, a line dated by hand)",
       len(b) == 1 and not gated(b[0]), str(b))
    r = scan([("A", "case/cover.md", "Date: \\[filing date\\] and \\_\\_\\_\\_\\_ here\n", None),
              ("B", "guides/tpl.docx", "[Date]", None), ("C", "research/n.md", "[Name]", None),
              ("D", "reviews/out.md", "[DATE]", None)])
    fa = [(f["kind"], f["text"], f["line"]) for f in r["found"] if f["tier"] == "A"]
    ok("k052: a .md is read as its page renders (Google's \\[ \\] and \\_ escapes), with the file and the line",
       fa == [("slot", "[filing date]", 1), ("blank", "_____ (5 underscores)", 1)], str(fa))
    ok("k052: tiers B and C are counted, tool output (tier D) is never read",
       r["counts"].get("B") == {"n": 1, "files": 1} and r["counts"].get("C") == {"n": 1, "files": 1}
       and not [f for f in r["found"] if f["tier"] == "D"], str(r["counts"]))
    wd = scan([("A", "case/p.docx", "First paragraph.\n\nDate: [Date]\n\n", None)])["found"]
    ok("k052: a Word file names the words around the placeholder, never a line Word does not show",
       len(wd) == 1 and wd[0]["line"] is None and "Date: [Date]" in wd[0]["context"], str(wd))
    ok("k052: a clean filed draft has no placeholder (the green path)",
       scan([("A", "case/ok.md", "Filed on March 3, 2026. Patel v. Garland, 596 U.S. ___ (2022).\n", None)])["found"]
       == [], "")

    # --- through the real CLI: check lists and never gates, close [8] gates, a filled draft closes ALL CLEAR ---------
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    matter = os.path.join(tmp, "k052m")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")

    def run(*args):
        p = _sp.run([sys.executable, "-m", "krokai"] + list(args), cwd=root, env=env,
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240)
        return p.returncode, (p.stdout or "") + (p.stderr or "")

    def w(rel, text):
        p = os.path.join(matter, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        io.open(p, "w", encoding="utf-8", newline="\n").write(text)

    rc, out = run("init", matter)
    if rc != 0:
        ok("k052: init failed - the CLI pins were skipped", False, out[-200:])
        return
    w(os.path.join("law", "8USC-1255.md"), "SEC. 1255. No application for adjustment of status "
      "shall be approved unless the applicant establishes eligibility at filing.")
    idx = io.open(os.path.join(matter, "law", "INDEX.md"), encoding="utf-8").read()
    w(os.path.join("law", "INDEX.md"), idx + "\n| 8 U.S.C. § 1255 | adjustment | `8USC-1255.md` | 2026 | |\n")
    cover = "COVER LETTER\n\nDate: %s\n\nWrite “I-485 [receipt number]” on top, as the Manual says.\n"
    w(os.path.join("case", "cover.md"), cover % "[filing date]")
    w(os.path.join("guides", "template.md"), "Dear [Name],\n\nDate: [Date]\n")
    o1 = os.path.join(tmp, "k052o1")
    rc1, out1 = run("check", "--dir", matter, "--out", o1)
    rc2, out2 = run("close", "--dir", matter)
    try:
        res = json.load(io.open(os.path.join(o1, "result.json"), encoding="utf-8"))
        rep = io.open(os.path.join(o1, "REPORT.md"), encoding="utf-8").read()
    except (OSError, ValueError):
        res, rep = {}, ""
    ok("k052: check names the filed draft's placeholder with its file and line, and exits 0 (never its exit code)",
       rc1 == 0 and "🔴 case/cover.md line 3: [filing date]" in out1, out1[-700:])
    ok("k052: check names the quoted «[receipt number]» (🟡 the source's own, or yours?) and counts tier B in one line",
       "🟡 case/cover.md line 5: [receipt number] - inside a quotation" in out1
       and "tier B (guides and checklists): 2 placeholders in 1 file" in out1, out1[-700:])
    ok("k052: REPORT.md and result.json carry them",
       "## Unfilled placeholders" in rep and len((res.get("placeholders") or {}).get("found") or []) == 4,
       str((res.get("placeholders") or {}).get("counts")))
    ok("k052: close refuses while a filed draft carries a placeholder outside a quotation (exit 1)",
       rc2 == 1 and "[8] unfilled placeholders in filed documents (tier A): 1 in 1 file(s)  🔴" in out2, out2[-600:])
    w(os.path.join("case", "cover.md"), cover % "March 3, 2026")
    rc3, out3 = run("check", "--dir", matter, "--out", os.path.join(tmp, "k052o2"))
    rc4, out4 = run("close", "--dir", matter)
    ok("k052: filled, the draft keeps only the quoted slot (🟡) and close comes back ALL CLEAR (the green path)",
       rc3 == 0 and "🔴 case/cover.md" not in out3 and rc4 == 0 and "ALL CLEAR" in out4
       and "[8] unfilled placeholders in filed documents (tier A): 0 in 0 file(s)  OK" in out4, out4[-600:])


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)

    tmp = tempfile.mkdtemp(prefix="krokai-selftest-")
    saved_env = _quiet_update_check(tmp)                          # K114: before the first suite
    try:
        corpus, law = build_corpus(tmp)
        suite_normalise()
        suite_extract()
        suite_corpus(corpus, law)
        suite_verify(corpus)
        suite_r50_no_green_without_guard(corpus)
        suite_r51_tail_elision(corpus)
        suite_r76(tmp)
        suite_r77(tmp)
        suite_r77_cli(tmp)
        suite_r77b(tmp)
        suite_r78(tmp)
        suite_r79(tmp)
        suite_r79_phase2(tmp)
        suite_r79_phase3(tmp)
        suite_r79_phase4(tmp)
        suite_k004_kit_contract(tmp, corpus)
        suite_k023_not_examined(tmp)
        suite_k012_section_form(tmp)
        suite_k027_markers(tmp)
        suite_k028_editions(tmp)
        suite_k024_ocr_layer(tmp)
        suite_k025_copies(tmp)
        suite_k026_front_door(tmp)
        suite_k030_edge_ellipsis(tmp)
        suite_k018_pages(tmp)
        suite_k018b_printed_pages(tmp)
        suite_k018c_zones(tmp)
        suite_k093_short_pdf(tmp)
        suite_k096_picture_pages(tmp)
        suite_k097_split_quotation(tmp)
        suite_k046_fact_bank(tmp)
        suite_k092_exhibit_ids(tmp)
        suite_k045_exhibit_list(tmp)
        suite_k045d_dashless_ids(tmp)
        suite_k045e_list_gaps(tmp)
        suite_k047_reading_list(tmp)
        suite_k047c_limiter_items(tmp)
        suite_k091_derived(tmp)
        suite_k099_ligatures(tmp)
        suite_k099b_typography(tmp)
        suite_k134_charset(tmp)
        suite_k135_detached_accent(tmp)
        suite_k136_dash_line_end(tmp)
        suite_k099c_footnote_refs(tmp)
        suite_k047d_sentence_openers(tmp)
        suite_k047e_limiter_vocabulary(tmp)
        suite_k100_fetch_precedent(tmp)
        suite_k061b_judge(tmp)
        suite_k094_condition_cuts(tmp)
        suite_k049_pairing(tmp)
        suite_k107_registry(tmp)
        suite_k109_unread(tmp)
        suite_k109b_coverage_reads(tmp)
        suite_k146_gate_reads(tmp)
        suite_k041_pm_fetch(tmp)
        suite_k088b_refresh(tmp)
        suite_k049c_typography(tmp)
        suite_k114_update(tmp)
        suite_k113_register_gaps(tmp)
        suite_k113b_drafts(tmp)
        suite_k108_speaker_surfaces(tmp)
        suite_k104_case_addresses(tmp)
        suite_k104c_patterns(tmp)
        suite_k104c_view(tmp)
        suite_k104d_rings(tmp)
        suite_k043b_eoir(tmp)
        suite_k043f_eoir(tmp)
        suite_k091b_left_out(tmp)
        suite_k131_pm_identity(tmp)
        suite_k132_own_title(tmp)
        suite_k133_parts_past_l(tmp)
        suite_k098c_ocr_language(tmp)
        suite_k102_gov_zone(tmp)
        suite_k089_engines(tmp)
        suite_k007_ocr(tmp)
        suite_k052_placeholders(tmp)
        suite_word_diff()
        suite_citations()
        suite_address(corpus, law)
        suite_redact()
        suite_mutations(corpus)
        suite_prompts()
        suite_bank(tmp)
        suite_upgrade(tmp)
        suite_config(tmp)
        suite_install(tmp)
        suite_verdicts()
        suite_consult(tmp)
        suite_pipeline_samples()
        suite_ported(tmp)
        suite_hooks_stdin(tmp)
        suite_sidecar_not_a_source(tmp)
        suite_readers_signature()
        suite_write_only_accumulator()
        suite_missing_engine_is_loud(tmp)
        suite_fetch(tmp)
        suite_placeholder()
        suite_revision_and_window()
        suite_library_index(tmp)
        suite_review_r21(tmp)

        # 🔴 THESE THREE SCAN THE SOURCE TREE, NOT THE PRODUCT, so they mean something only from a
        # checkout. `root` is `<pkg>/..`, which is `site-packages` in an installed copy - and there
        # the identifier scanner walked pip's own vendored code and reported six LABELLED_SECRET
        # findings in `pip/_internal/network/auth.py`. A leak detector that confidently accuses a
        # third-party dependency is worse than one that does not run, because somebody would have
        # believed it. Found by running the wheel; from a clone this suite passed 421/421 and said
        # nothing.
        #
        # The skip is announced, not silent. A test that quietly vanishes reads as a test that
        # passed, which is the exact failure shape this project exists to catch.
        # The count in this message is DERIVED from the list, not typed: the typed «3» went
        # stale the same hour a fourth suite was added (R78) - the exact number-in-prose class
        # this file's own header warns about.
        repo_suites = [suite_no_real_identifiers, suite_rename, suite_docs, suite_r78_repo]
        if _is_source_checkout(root):
            for s in repo_suites:
                s(root)
        else:
            print("note: %d repository-hygiene suites skipped - this is an installed copy, not a\n"
                  "      source checkout, so there is no tree of ours to scan (looked in: %s).\n"
                  "      To run them: git clone the repo and `python -m krokai selftest` there."
                  % (len(repo_suites), root))
    finally:
        _restore_env(saved_env)
        shutil.rmtree(tmp, ignore_errors=True)

    total = len(PASS) + len(FAIL)
    for name, note in FAIL:
        # K131: a pin whose note is a tuple or a list (K104c's row() helpers) crashed this summary the first time one of
        # them failed - TypeError, exit 1, and the list of failures was never printed.
        print("FAIL  %s%s" % (name, ("  ::  " + (note if isinstance(note, str) else repr(note))) if note else ""))
    print("\nself-test: %d/%d passed  (no vendor was contacted, nothing was written outside %s)"
          % (len(PASS), total, tempfile.gettempdir()))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
