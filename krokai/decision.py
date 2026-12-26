# -*- coding: utf-8 -*-
"""K226b: which facts block a filing - ONE home for `check`'s exit code, the decision at the head of its REPORT.md and
result.json, the record `close` reads, and `close` [9].

🔴 K226 (measured, private record K226 part 1, 2026-12-11): every surface decided alone which facts count, and on real
petitions the one gate that existed was red by construction. Six filed papers (three documents - one petition, one
letter in three formats, one cover letter in two) run with their exhibit packages: `check --strict` exited 1 on 6 of 6,
and the exit code was decided by EVIDENCE quotations - words of letters and articles that «a corpus of statutes was
never going to contain» (the product's own words): 680 of the 725 rows it counted. No petition that quotes its evidence
could reach green, whatever its law quotations held. Meanwhile the facts `check` computes and keeps out of its exit code
held three real defects on those papers - a headnote quoted under the opinion's pincite, a decision cited under the
wrong tribunal, an unfilled «[filing date]» - and none of them moved an exit code. `close` left every flagged quotation
«not gated», deferring to this one decision.

TWO PROFILES, one function (`decide`):

- `compat` (the default) = today's `check --strict` codes, byte for byte: 1 = a DANGEROUS verdict or a red fact in tiers
  A+B, 3 = a tier A+B document not read (a format `check` does not read is named, never gated - K109), 4 = a quotation
  citing a source not on disk. Every «never in the exit code» rule stands for it.
- `filing` (opt-in: `check --filing`, `close --filing`, or casefile.json «decision_profile»: «filing») reads the same
  rows, but an EVIDENCE quotation goes by its own exhibit (K183's answer on the row): held clean there -> it passes;
  flagged where the exhibit has a text layer -> a human; no answer (nothing attached, no file, no text) or flagged where
  the file has picture pages or an OCR layer -> NOT CHECKED (attach the exhibit, read the page image). To the law's
  blockers it adds the facts that were real on the measured papers, each already printed red or gated by `close`: a
  pincite to a page the words are not on (`pincite.LOUD`), words that stand only in a headnote or a separate opinion
  (`verify.not_own_words`, the two structural kinds), an I&N Dec. citation whose name, year or tribunal differs from
  EOIR's list, an unfilled placeholder `close` [8] refuses, an open gap marker in a filed document.

🔴 REMOVED EVIDENCE NEVER PASSES. The risk each kept-out rule was written against is a gate that deleting evidence turns
green. Here an evidence quotation whose exhibit reference or file is deleted gets NO answer - NOT CHECKED, never a pass;
a pincite deleted from a bound citation reads «no pin» (`pincite.judge`) - NOT CHECKED under filing, never a pass.

KEPT OUT of both profiles, each with its measured reason: an address not standing beside the quotation (on the measured
petition all but one of such clean law quotations were attributed within 400 characters before or 200 after - by the
law file's own number, a word naming it, its URL), a recital (`verify.not_own_words` kind «recital»: 74 % false on
majority sentences, K018e), the meaning of a cited subsection (34 fires, 0 real, K198b), the exhibit figures, stages
and shared letters (measured false fires, K180c / K222e / K268c), the network advisories (a publisher's list is not
validity or applicability, and a filing check must not need the network), the reading aids (OCR layers, copies,
pictures, left-out files: «a clean one may rest on a misread digit, a flagged one may BE the misread»), the sentence
parts cited only to the client's own words (K379c, `facts.client_words_lines`: a record of what the client said, and
some claims are properly shown by it; a red would push agents to re-file the statement or drop the sentence, and under
compat every matter with a client statement would turn red - 10 of 10 reviewers, design K379b D5).

🔴 K332 - NOTHING CHECKED IS NEVER A PASS under filing (Codex's audit of 2026-12-11, F-01 / F-04 / F-05 / F13, each
re-measured by K331 on `2ea0fc4` and again on `e333128`: `check --filing` 0 and `close --filing` «ALL CLEAR» on an empty
petition workspace, on a letter kept only in tier C, on a filed letter in PDF - damaged, valid with an invented
quotation, scanned - and on a letter citing an exhibit no file holds). The filing decision quantifies over the filed
documents' quotations; over an empty set it decided nothing, and «0 to fix» read as a pass. Three facts now count
under filing, never under compat (whose codes stay byte for byte):
- `nothing_filed` (not checked): no quotation of 45+ characters in a tier A document - krokai's own bank, queue and
  fabrication register aside (`init` puts them in tier A; a banked quotation is not a filed one) - and no tier A+B
  document left unread (that one says more). The K316 field study saw a real agent keep its deliverable in tier C.
- a file in a format `check` does not read (a .pdf ...) in tiers A+B is a document NOT READ (exit 3), unless a document
  `check` read stands beside it under the same name (`letter.pdf` beside `letter.docx`): K109 kept such files out of
  the exit code because a printed copy sits beside its checked source, and with no twin there is no checked source -
  the PDF is the only copy of that document (K331: a valid PDF letter holding an invented quotation passed).
- `exhibit_no_file` (not checked): an exhibit id a tier A document cites with no file under «exhibits» - read by
  `check-exhibits`' own engine (`exhibit_check.reconcile`), the deleted-evidence rule above for a reference with no
  quotation beside it. Measured on two real-matter copies (K332): every cited id read «no file» on both - one package
  whose exhibit file names the reader does not take, one copy made without its exhibits - and under filing both were
  red already for the same reader's reason (their evidence quotations had no answer): a reason more, not a verdict.
`--strict-address` stays its own exit code (5) and its own record (`strict_address`, written before the report and the
record now): an optional policy is never folded into the decision of a run that did not ask for it.

🔴 K388 - UNRECORDED EVIDENCE NEVER PASSES under filing (K397's reviewer, reproduced on `2b754d3`: one text file put
under «exhibits» with an invented sentence and no intake line turned `check --filing` from «1 to fix» to «0 to fix, 2
evidence quotation(s) passed»; the only trace was an advisory line). An exhibit's clean answer passes only when a file
the evidence record (`.krokai/evidence.jsonl`, `krokai evidence add | derive`) holds with the bytes it took in holds the
words (`evidence.scan` «intact»). Held clean only by a file with no line -> NOT CHECKED, `evidence_unrecorded`; only by a
file whose bytes differ from its line -> NOT CHECKED, `evidence_changed`. A matter with no record (made before 0.33.0)
gets the same answer, never today's pass: the panel's «keep the old behaviour without a record» would leave the hole
open on every matter whose operator never ran `evidence add` - one command takes a whole folder in, of the origin the
user can state («unknown» when nobody knows). Recording a file is a statement of who brought it, and the record keeps
it; krokai never records a file by itself to make a count pass.

🔴 K444 - WHAT IS NEVER COMPARED IS NEVER EXAMINED under filing (the K439x6 audit's leads F-22 / F-17, reproduced on
`2b9726c`, private record K444 §1). (1) A filed sentence attributing law words to Exhibit B-1 passed the moment a law
file held them: only NOT_FOUND rows were asked of their exhibits, so B-1 was never opened. Now a row the law corpus
holds clean is asked of the exhibits its filed places cite as their own source (`exhibit_quote.asked_ids`); a row
whose every filed place does so is an evidence row (`row_class`) - judged by its exhibits alone, a pass counted as one;
a row with law places too stays a law row, and each exhibit place adds its answer. The answer «the exhibit's text does
not hold them» is its own reason, `law_cited_to_exhibit`, to fix: `evidence_flagged`'s «correct the quotation» would
send an agent to change a correct quotation of the law; a picture, an OCR layer or no file stays NOT CHECKED as for
any evidence quotation (in the filed petition counted, §2, the exhibits ARE the law documents quoted). (2) A letter
whose only reference was «a great commercial success [F-001]» - no date, amount or number, so nothing was held to a
slice (`facts.NOTHING`) - counted as examined, exit 0 instead of `nothing_filed`'s 4: `_filed`'s «facts» now counts
only references held to something («facts_nothing» the others), never each such one NOT CHECKED (every qualitative
sentence of a real petition would read 4).

Not here: acknowledgments of a false alarm (BACKLOG K295 - no false block a user could not pass honestly was measured).
The inputs a decision stood on - sources, exhibits, the evidence record, the settings, each draft's tier - are bound in
`.krokai/last_check.json` since K388 (`checkrecord.inputs_of`): `close` asks for a new check when one changed.
"""
from __future__ import annotations

import functools
import os
import subprocess

from . import __version__
from . import pincite as pin_mod
from .verdicts import CLEAN, DANGEROUS, UNCHECKABLE

__all__ = ["PROFILES", "EVIDENCE", "DO", "LOOK", "tier_of", "exhibit_answer", "profile_of", "decide", "both", "do_of",
           "record", "console_lines", "do_lines", "report_md", "build", "row_class", "row_decides", "to_do", "rests_on"]

PROFILES = ("compat", "filing")
# `run.miss_kind`'s two evidence kinds begin so (K179b: attached to an exhibit / no legal citation anywhere near it) -
# one home: run.py builds them from this constant, a selftest pins every other kind to NOT begin with it.
EVIDENCE = "evidentiary - "
STRUCTURAL = ("headnote", "separate")         # `verify.SPEAKER_KINDS` minus the recital (74 % false - K018e)

# Why a row or a document fact needs a human, and why one is NOT CHECKED - the order a row takes its first reason in.
FIX = ("law", "evidence", "evidence_flagged", "law_cited_to_exhibit", "pincite", "zone", "fact", "eoir", "placeholder",
       "marker")
NOT = ("no_source", "evidence_unanswered", "evidence_pictures", "evidence_unrecorded", "evidence_changed", "no_pin",
       "exhibit_no_file", "nothing_filed", "law_unrecorded")
LABEL = {
    "law": "law quotations flagged",
    "evidence": "evidence quotations flagged (a law corpus was never going to hold them)",
    "evidence_flagged": "evidence quotations their own exhibit does not hold as quoted",
    "law_cited_to_exhibit": "quotations a law file holds, cited to an exhibit whose text does not hold them as quoted",
    "pincite": "pincites naming a printed page the words are not on",
    "zone": "quotations whose words stand only in a headnote or a separate opinion",
    "fact": "sentences whose banked fact reads red",
    "eoir": "I&N Dec. citations whose name, year or tribunal differs from EOIR's list",
    "placeholder": "unfilled placeholders in filed documents",
    "marker": "open gap / conflict markers in filed documents",
    "no_source": "quotations citing a source not on disk",
    "evidence_unanswered": "evidence quotations no exhibit answered for (none attached, no file, no text, another "
                           "script, or the exhibit beside them is not their own source)",
    "evidence_pictures": "evidence quotations whose exhibit's words may be in a picture (a picture page, an OCR layer, "
                         "an image file krokai reads no text from)",
    "evidence_unrecorded": "evidence quotations held clean only by an exhibit file the evidence record has no line for",
    "evidence_changed": "evidence quotations held clean only by an exhibit file whose bytes differ from its line in the "
                        "evidence record",
    "no_pin": "quotations under a bound citation with no pincite, their words not on its first page",
    "exhibit_no_file": "exhibit ids the filed documents cite with no file under «exhibits»",
    "nothing_filed": "filing with nothing krokai examined: no quotation of 45+ characters in a tier A document (its "
                     "own bank, queue and register aside) and no fact reference that held a date, amount or number to "
                     "its slice",
    "unread": "documents in tiers A+B not read",                  # K400: do_lines and result.json «to_do» share it
    "passed_agent": "evidence quotations that passed only on a file an agent saved",
    "passed_unknown": "evidence quotations that passed only on a file of unknown origin",
    "law_unrecorded": "clean law verdicts on a law file with no record - no krokai download, no statement of how its "
                      "text got here",
    "law_stated": "clean law verdicts on a law file krokai never downloaded - its origin is only stated",
}
WHERE = {                                     # the REPORT.md section that lists each one
    "law": "the verdict sections below", "evidence": "«Asked of its exhibit»",
    "evidence_flagged": "«Asked of its exhibit»", "law_cited_to_exhibit": "«Asked of its exhibit»",
    "pincite": "«Pincite and printed page disagree»",
    "zone": "the «Found in» line of each quotation", "fact": "the fact references",
    "eoir": "«Decisions cited (I&N Dec.)»", "placeholder": "«Unfilled placeholders»", "marker": "the markers section",
    "no_source": "the verdict sections below", "evidence_unanswered": "«Asked of its exhibit»",
    "evidence_pictures": "«Asked of its exhibit»", "no_pin": "«Pincite and printed page disagree»",
    "evidence_unrecorded": "this section, below", "evidence_changed": "this section, below",
    "exhibit_no_file": "this section, below", "nothing_filed": "this section, below",
    "unread": "«NOT READ», above the verdict table",
    "passed_agent": "this section, below", "passed_unknown": "this section, below", "law_unrecorded": "this section, below",
    "law_stated": "this section, below",
}
# 🔴 K346: what to do about each count - ONE home for every surface that shows the count: the console's «what to do»
# lines (`do_lines`), result.json's decision («do» beside each profile's counts, `record`) and REPORT.md's «Decision».
# Measured in a field study (2026-12-10/11, two real petition checks by AI agents): one agent read result.json by its own
# code dozens of times and the console only through `tail`; the reasons and actions behind «0 to fix, N not checked»
# stood on neither - the default profile printed the filing counts alone, result.json kept counts only - and the agent
# copied the counts into its review without acting on them. Every reason in FIX and NOT, and «unread», has a sentence.
DO = {
    "law": "read each at its source - REPORT.md names the difference beside it, READING-LIST.md lists them first - and "
           "correct the quotation or its citation; never drop the quotation marks or the citation to move a count",
    "evidence": "this profile asks an evidence quotation of the law corpus, which was never going to hold it - "
                "`check --filing` asks each of its own exhibit (casefile.json «exhibits»)",
    "evidence_flagged": "compare the quotation with its exhibit's words (REPORT.md «Asked of its exhibit») and correct "
                        "the quotation - never the filed exhibit",
    # K444: a law file holds the words - advice that never sends an agent to change a correct quotation of the law
    "law_cited_to_exhibit": "the words stand in a law file, not in the text of the exhibit cited as their source "
                            "(REPORT.md «Asked of its exhibit» names both): when the sentence states the rule, cite "
                            "the law right after the words and the exhibit after the facts it shows; when it quotes "
                            "the exhibit, read the exhibit - its text does not hold the words as quoted - and cite the "
                            "document that holds them",
    "pincite": "correct the pincite to the printed page the words stand on - never delete it",
    "zone": "quote the opinion's own words, not the headnote's or a separate opinion's",
    "fact": "read the sentence against its banked fact and correct the sentence, or bank the fact again with "
            "`krokai facts add`",
    "eoir": "correct the decision's name, year or tribunal from EOIR's list (REPORT.md «Decisions cited (I&N Dec.)»)",
    "placeholder": "fill the placeholder before filing",
    "marker": "settle the open gap or conflict, then remove its marker",
    "unread": "fix the reason printed for each document and run again - a .pdf counts as read only when a .docx, .md "
              "or .txt of its name stands beside it",
    "evidence_unanswered": "put the exhibit reference right after the quotation, the exhibit's file under «exhibits» - "
                           "one krokai reads as text (a PDF with a text layer, .docx, .md, .txt); REPORT.md «Asked of "
                           "its exhibit» says what each one lacks",
    "evidence_pictures": "read the image itself - the page or the image file: words in a picture are not in its text "
                         "and an OCR layer can misread them; correct the quotation only after reading it there",
    "evidence_unrecorded": "take the file in, saying who handed you the file («client» for anything the client sent, "
                           "whatever its folder): `krokai evidence add <file> --origin "
                           "client|third-party|agent|unknown --apply` (a translation, OCR text or labelled copy: `krokai "
                           "evidence derive <file> --from <original> --kind ... --apply`; a matter with no record: `krokai "
                           "evidence add exhibits --origin unknown --apply`) - a file that is no evidence (a summary, a "
                           "note) leaves the exhibits folder instead",
    "evidence_changed": "the file's bytes are not the bytes taken in (`krokai evidence` names it): put the received "
                        "file back - or, replaced on purpose, record it (`krokai evidence delete <file> --why ... "
                        "--apply`, then `krokai evidence add`)",
    "no_pin": "add the page the words stand on to the citation",
    "no_source": "download the cited source (`krokai library --suggest-fetches`)",
    "exhibit_no_file": "put the exhibit's file under «exhibits» (its id in the file name, or given once: `krokai "
                       "evidence add <file> --exhibit <id> --apply`) or correct the reference - `krokai check-exhibits` "
                       "lists every reference",
    "nothing_filed": "keep the letter you file in tier A (the «case» folder) as .docx, .md or .txt - a filing that "
                     "quotes nothing gets no verdict from krokai; a fact marker ([F-001]) holds the sentence's dates, "
                     "amounts and numbers to its slice, so a sentence that states none was compared with nothing",
    "passed_agent": "a pass proves the words are in a file an agent (a model or an assistant) saved, not that this file "
                    "is the document filed as the exhibit - compare it with that document, or take the document itself "
                    "in (`krokai evidence add <file> --origin client|third-party --apply`) and check again",
    "passed_unknown": "a pass proves the words are in the file, not where the file came from - when you know who "
                      "brought it, record that: `krokai evidence delete <file> --why \"origin known\" --apply`, then "
                      "`krokai evidence add <file> --origin client|third-party|agent --apply`",
    "law_unrecorded": "nothing records where these law files came from (`krokai dates`: «no record») - a verdict proves "
                      "the words are in the file, not that the file is the law as published: download each through "
                      "krokai (`krokai library --suggest-fetches`; `krokai fetch <url>`, then `krokai intake`; an AAO "
                      "decision: `krokai fetch-aao <id>`), or - when you know how its text got here - state it: `krokai "
                      "intake --existing <file or folder> --how download|ocr|excerpt|typed --apply` (`--source <url>` "
                      "when the file does not name it); a file nobody can account for leaves «law»",
    "law_stated": "a statement is not a download: krokai recorded the file's bytes and what someone said about them "
                  "(`krokai dates` shows each) - an «ocr», «excerpt» or «typed» file can differ from the published "
                  "words; for a quotation the argument rests on, download the law through krokai and check again",
}
# 🔴 K414 (K397's reviewer f52, item 1 (b) and (c)): what the filing decision's passes and clean law verdicts REST ON -
# counted and named on every surface, never in the exit code. Since K388 an evidence quotation passes under filing only
# on a file the evidence record holds with its bytes - of any origin: an assistant's own text taken in with `--origin
# agent` passed exactly like a client's original, and no line said which (measured on main: «2 evidence quotation(s)
# passed», one of them on an agent's note). A law file typed into «law» by hand gave VERIFIED while `krokai dates` said
# «no record». Why never gated: a pass on an agent's file can be right (a page it saved IS the exhibit), and the two
# real-matter copies measured hold no law file a krokai download recorded - 293 of 293 clean law verdicts on each
# (private record K414) - while no command takes an existing law file into the register: a gate would be a wall of
# NOT CHECKED with one way out, downloading the whole library again. Each count carries what to do (`DO`).
# 🔴 K417: that way out exists now - `krokai intake --existing` states how a law file's text got here (`dates.HOW`) -
# so a clean law verdict on a file with NO record is NOT CHECKED under filing (`law_unrecorded` moved to NOT), and one
# on a file whose origin is only stated is named (`law_stated`), never gated. Measured on copies of the two real
# matters (private record K417): the gate turned 293 of 293 clean law verdicts on each NOT CHECKED; one statement per
# law folder, read from the files' own first lines, cleared them.
LOOK = ("passed_agent", "passed_unknown", "law_stated")


def tier_of(row):
    """The row's tier: the highest one any of its sites stands in (A before B before C before D); «?» for none."""
    ts = {s["tier"][0] for s in row.get("sites") or ()}
    for t in "ABCD":
        if t in ts:
            return t
    return "?"


def exhibit_answer(row, held=None):
    """K183's answers on an evidence row, as one word: «clean» (an exhibit holds the words clean), «text» (flagged by an
    exhibit read from its text layer), «pictures» (flagged by one with picture pages or an OCR layer - the words may be
    the picture's), «none» (no exhibit attached, no file, no text, not read).
    🔴 K280 + K348: an exhibit file that is a picture (`readers.text_kind`, «images») is never read as text, so a row
    it touches is a picture question - «pictures» - unless a file krokai read holds the words clean. Its decoded bytes
    had made a .jpg's «NOT in its text» the filing profile's only «to fix» on a real petition (private record K316f2).
    🔴 K388: `held` (the filing decision passes `_held(res)`) answers «ok», «changed» or «unrecorded» for an exhibit
    file. A clean answer is «clean» only when a file the evidence record holds with its bytes holds the words; held only
    by files with other bytes - «changed»; only by files with no line - «unrecorded» (the module docstring says why).
    🔴 K328: one word per filed place (`place_words`), the row's the worst of them - each place that attributes the
    words to an exhibit is answered by its own exhibit; a clean answer for another place's exhibit, or a research note's,
    no longer clears it (the module docstring of `exhibit_quote.site_answers` gives the measurement)."""
    words = place_words(row, held)
    return min(words, key=_WORST.index) if words else "none"


_WORST = ("text", "pictures", "changed", "unrecorded", "none", "clean")      # K328: a row reads its worst place's word
_REASON = {"text": "evidence_flagged", "pictures": "evidence_pictures", "changed": "evidence_changed",
           "unrecorded": "evidence_unrecorded", "none": "evidence_unanswered"}
# K444 (D2): a quotation the law corpus holds - its exhibit's «not in its text» is no misquotation of the exhibit
_LAW_REASON = dict(_REASON, text="law_cited_to_exhibit")


def _place_reasons(words, reasons, why_fix, why_not):
    """K328 / K444: each word but «clean» adds its reason once - «text» to fix, the others not checked."""
    for a in sorted(set(words), key=_WORST.index):
        if a != "clean":
            (why_fix if a == "text" else why_not).append(reasons[a])


def place_words(row, held=None):
    """K328: the word of each place `exhibit_quote.site_answers` lists - [] when no filed place names its own exhibit."""
    from .exhibit_quote import site_answers
    return [_one_word(x, held) for _s, x in site_answers(row)]


def _one_word(x, held):
    """One exhibit's answer for one place, as `exhibit_answer` reads it (K183, K280, K341, K388)."""
    if not x:
        return "none"
    if x.get("state") == "compared" and x.get("verdict") in CLEAN:
        if held is None:
            return "clean"
        st = {held(f) for f in (x.get("held_by") or [x.get("file")])}
        return "clean" if "ok" in st else "changed" if "changed" in st else "unrecorded"
    # 🔴 K341: an exhibit that is not the quotation's own source (`exhibit_quote.whose`) answers nothing for it - its
    # «not in its text» on an AI audit's links made «to fix» lines of quotations their exhibits were never asked about.
    if x.get("not_own"):
        return "none"
    if x.get("images"):
        return "pictures"
    if x.get("state") != "compared":
        return "none"
    return "pictures" if x.get("pictures") or x.get("ocr") else "text"


def profile_of(cfg, filing=False):
    """(profile, problem): «filing» when asked by flag, else casefile.json «decision_profile» («compat» by default).
    `problem` is the line to print when the casefile names a profile krokai does not know - never a silent compat."""
    if filing:
        return "filing", None
    try:
        p = cfg["decision_profile"]
    except KeyError:
        p = None
    if p is None:
        return "compat", None
    if p not in PROFILES:
        return None, ("casefile.json «decision_profile» is %r - krokai knows %s; nothing was checked"
                      % (p, " and ".join("«%s»" % x for x in PROFILES)))
    return p, None


def _facts_red(res):
    """`facts.red_count` - the count `check --strict` has always added - over the in-memory result or a result.json
    read back (which keeps the refs list itself)."""
    from .facts import red_count
    refs = res.get("facts")
    return red_count(refs if isinstance(refs, dict) else {"refs": refs or []})


def _eoir_differs(res):
    from .eoir import groups
    return sum(1 for g in groups(res.get("decisions")) if g["status"] == "differs"
               and any((t or "")[:1] in ("A", "B") for t, _f in g["places"]))


def _placeholders(res):
    from .placeholders import gated
    return sum(1 for f in (res.get("placeholders") or {}).get("found") or () if f.get("tier") == "A" and gated(f))


def _markers(res):
    return sum(int(o.get("gap") or 0) + int(o.get("conflict") or 0)
               for o in (res.get("markers") or {}).get("open") or () if o.get("tier") == "A")


def _code(to_fix, unread, not_checked):
    """The order `check --strict` has always tested them in: 1 read these, 3 a document was not read, 4 get a source."""
    return 1 if to_fix else 3 if unread else 4 if not_checked else 0


def decide(res, profile="compat"):
    """The decision of one profile over `scan_matter`'s result (or a result.json read back): {profile, code, to_fix,
    not_checked, unread, passed, fix: {reason: n}, not: {reason: n}}. A row counts once, under its first reason (FIX
    before NOT); a document fact is one each. `code` is the exit code this profile gives where it gates."""
    if profile not in PROFILES:
        raise ValueError("unknown decision profile %r" % (profile,))
    from .verify import not_own_words
    fix = {k: 0 for k in FIX}
    nc = {k: 0 for k in NOT}
    passed = 0
    held = _held(res) if profile == "filing" else None             # K388
    origin_of = _origin_of(res) if profile == "filing" else None   # K414: None for a scan written before it
    named = {"unrecorded": [], "changed": []}
    by, look, look_files, law_rec = {}, {}, {k: [] for k in LOOK + ("law_unrecorded",)}, {}
    tr_of = _tr_flags(res) if origin_of else None                  # K378c (D7): what a pass in a translation shows
    trc = {}
    unl_set, unl = (_unlinked(res) if origin_of else set()), {}    # K378e (D11): counted as originals, named
    for r in res.get("rows") or ():
        if tier_of(r) not in ("A", "B"):
            continue
        if profile == "filing" and row_class(r) == "law" and r.get("verdict") in CLEAN and r.get("law_record"):
            law_rec[r["law_record"]] = law_rec.get(r["law_record"], 0) + 1          # K414 (c)
            k = {"none": "law_unrecorded", "stated": "law_stated"}.get(r["law_record"])      # K417: «none» gates
            if k:
                if k in LOOK:
                    look[k] = look.get(k, 0) + 1
                wf = (r.get("where") or "").replace(os.sep, "/")
                if wf and wf not in look_files[k]:
                    look_files[k].append(wf)
        why_fix, why_not, ok = _judge(r, profile, held, not_own_words)
        for a in ("unrecorded", "changed"):                          # K388: the files are named beside the count
            if "evidence_" + a in why_not:
                from .exhibit_quote import site_answers
                for _s, x in site_answers(r):                        # K328: the filed places' own exhibits
                    if x and x.get("state") == "compared" and x.get("verdict") in CLEAN:
                        for fp in x.get("held_by") or [x.get("file")]:
                            fp = (fp or "").replace(os.sep, "/")
                            if held(fp) == a and fp not in named[a]:
                                named[a].append(fp)
        if why_fix:
            fix[why_fix[0]] += 1
        elif why_not:
            nc[why_not[0]] += 1
        elif ok:
            passed += 1
            if origin_of:                                            # K414 (b): what the pass rests on, never gated
                code, files = rests_on(r, held, origin_of)
                if code:
                    by[code] = by.get(code, 0) + 1
                    k = {"agent": "passed_agent", "unknown": "passed_unknown"}.get(code)
                    if k:
                        look[k] = look.get(k, 0) + 1
                        look_files[k] += [f for f in files if f not in look_files[k]]
                if code == "translation" and tr_of:                  # K378c: counted, never gated here (D7)
                    for f in _row_tr(files, tr_of):
                        trc[f] = trc.get(f, 0) + 1
                if code and unl_set and files and all(_pkey(f) in unl_set for f in files):
                    unl[code] = unl.get(code, 0) + 1                 # K378e: the count stays, the reason beside it
    fix["fact"] = _facts_red(res)
    if profile == "filing":
        fix["eoir"], fix["placeholder"], fix["marker"] = _eoir_differs(res), _placeholders(res), _markers(res)
    # K332: under filing a format file counts as NOT READ unless a document `check` read has its name in its folder.
    read = {_stem(e[1]) for e in res.get("per_file") or () if (e[0] or "")[:1] in ("A", "B")}
    unread_files = [u.get("file") for u in res.get("unread") or () if u.get("tier") in ("A", "B") and (
        u.get("kind") != "format" or (profile == "filing" and _stem(u.get("file")) not in read))]
    unread = len(unread_files)
    filed = _filed(res)
    missing = sorted((res.get("exhibit_refs") or {}).get("cited_no_file") or ())
    if profile == "filing":
        nc["exhibit_no_file"] = len(missing)
        nc["nothing_filed"] = int(not filed["quotations"] and not filed["facts"] and not unread)
    to_fix, not_checked = sum(fix.values()), sum(nc.values())
    out = {"profile": profile, "code": _code(to_fix, unread, not_checked), "to_fix": to_fix,
           "not_checked": not_checked, "unread": unread, "passed": passed,
           "fix": {k: n for k, n in fix.items() if n}, "not": {k: n for k, n in nc.items() if n}, "filed": filed}
    if profile == "filing":
        out["unread_files"] = unread_files[:SHOWN]
        out["exhibits_no_file"] = missing[:SHOWN]
        out["evidence_files"] = {k: sorted(v)[:SHOWN] for k, v in named.items() if v}       # K388
        out["passed_by"] = by                                                                # K414
        if trc:
            out["translations"] = trc                                                        # K378c (D7, D8)
        if unl:
            out["unlinked"] = unl                                                            # K378e (D11)
        out["look"] = {k: look[k] for k in LOOK if look.get(k)}
        out["look_files"] = {k: sorted(v)[:SHOWN] for k, v in look_files.items() if v}
        out["law_records"] = law_rec
    return out


def row_class(row):
    """K400: «evidence» when the decision treats the row as an evidence quotation - its `kind` begins `EVIDENCE` (the
    two evidence kinds of `run.miss_kind`) - else «law». `decide` asks it too: one home for the class.
    🔴 K444 (D3): also a filed row the law corpus holds clean whose EVERY speaking place cites an exhibit as the words'
    own source (`exhibit_quote.own_place`) - the filing rests on the exhibit, not on the law file that happens to hold
    the words; unless `site_answers` leaves it no place (K341: each is a note quoting the filed draft) - then no claim
    is left and it stays «law»."""
    if (row.get("kind") or "").startswith(EVIDENCE):
        return "evidence"
    if row.get("verdict") in CLEAN and tier_of(row) in ("A", "B"):
        from .exhibit_quote import own_place, site_answers
        from .extract import speaking_places
        ps = speaking_places(row.get("sites"))
        if ps and all(own_place(s) for s in ps) and site_answers(row):
            return "evidence"
    return "law"


def _judge(r, profile, held, not_own_words):
    """(why_fix, why_not, ok) of one tier A + B row under one profile, each list in the order the row takes its first
    reason - the per-row rule `decide` counts with and `row_decides` writes into result.json (K400: one home)."""
    v = r.get("verdict")
    ev = row_class(r) == "evidence"
    why_fix, why_not, ok = [], [], False
    if profile == "compat":
        if v in DANGEROUS:
            why_fix.append("evidence" if ev else "law")
        elif v in UNCHECKABLE:
            why_not.append("no_source")
        return why_fix, why_not, ok
    if ev and v in DANGEROUS + UNCHECKABLE:
        # K328: every filed place that names its exhibit must be held by it; the row counts under its worst place, the
        # other places' reasons follow in «also» (FIX before NOT, as every row's reasons)
        words = place_words(r, held) or ["none"]
        _place_reasons(words, _REASON, why_fix, why_not)                   # K388: changed / unrecorded
        ok = all(a == "clean" for a in words)
    elif v in DANGEROUS:
        why_fix.append("law")
    elif v in UNCHECKABLE:
        why_not.append("no_source")
    elif v in CLEAN:
        # 🔴 K444 (D2-D4): law words a filed place attributes to its own exhibit are answered by that exhibit - an
        # evidence row (every place so, `row_class`) by its exhibits alone, a law row by its law file AND each such
        # place; it passes only when every one is held clean
        if not ev and r.get("law_record") == "none":
            why_not.append("law_unrecorded")          # K417: no download, no statement - not a check of the law
        words = place_words(r, held)
        _place_reasons(words, _LAW_REASON, why_fix, why_not)
        ok = bool(words) and all(a == "clean" for a in words)
    pins = [p for p in r.get("pin") or () if (p.get("tier") or "")[:1] in ("A", "B")]
    if any(p.get("state") in pin_mod.LOUD for p in pins):
        why_fix.append("pincite")
    w = not_own_words(v, r.get("detail"), r.get("zone"))
    if w and w["kind"] in STRUCTURAL:
        why_fix.append("zone")
    if any(p.get("state") == "no pin" for p in pins):
        why_not.append("no_pin")
    return why_fix, why_not, ok


OUTSIDE = {"counts": "outside", "reason": None, "also": []}


def _decided(why_fix, why_not, ok):
    if why_fix:
        return {"counts": "to_fix", "reason": why_fix[0], "also": why_fix[1:] + why_not}
    if why_not:
        return {"counts": "not_checked", "reason": why_not[0], "also": why_not[1:]}
    return {"counts": "passed" if ok else "nothing", "reason": None, "also": []}


def row_decides(res):
    """🔴 K400: for each row of `res["rows"]`, in order, what each profile decided for it - {profile: {counts, reason,
    also}} - from the same `_judge` `decide` counts with, so the rows of one result.json add up to its decision (a
    selftest holds them to it). Before K400 a consumer re-implemented `decide` from a row's `kind` prose and verdict:
    the NIW agent's own code read result.json 42 times (K316e), and K388 had just added two reasons it would not know.
    «outside» - a tier C or D row, never decided."""
    from .verify import not_own_words
    held = _held(res)
    origin_of = _origin_of(res)
    tr_of = _tr_flags(res) if origin_of else None
    out = []
    for r in res.get("rows") or ():
        if tier_of(r) not in ("A", "B"):
            out.append({p: dict(OUTSIDE) for p in PROFILES})
            continue
        dd = {p: _decided(*_judge(r, p, held if p == "filing" else None, not_own_words)) for p in PROFILES}
        if origin_of and dd["filing"]["counts"] == "passed":                     # K414: what the pass rests on
            code, files = rests_on(r, held, origin_of)
            dd["filing"]["rests_on"] = code
            if code == "translation" and tr_of:                                    # K378c (D7): what it shows
                dd["filing"]["translation"] = {"files": files, "facts": _row_tr(files, tr_of)}
        out.append(dd)
    return out


def _origin_of(res):
    """🔴 K414: exhibit file -> its `evidence.PROVENANCE` word, from the evidence scan's «provenance»; None when the scan
    holds none - a result.json written before K414 claims no origin."""
    from .evidence import PROVENANCE
    ev = res.get("evidence")
    prov = ev.get("provenance") if isinstance(ev, dict) else None
    if not isinstance(prov, dict):
        return None
    m = {_pkey(p): (c if c in PROVENANCE else "unknown") for p, c in prov.items()}
    return lambda f: m.get(_pkey(f), "unknown")


def rests_on(row, held, origin_of):
    """K414: (word, files) - what an evidence row's filing pass rests on: the best `evidence.PROVENANCE` word among the
    files that hold its words clean and that the record holds with their bytes (`held` «ok»), and the files with that
    word. (None, []) when there is no such file. K328: a pass rests on EVERY filed place's exhibit - the word is the
    weakest place's best one, so a place held only by an agent's file is named even when another place's is the
    client's (the files: that place's)."""
    from .evidence import PROVENANCE
    from .exhibit_quote import site_answers
    worst, wfiles = None, []
    for _s, x in site_answers(row):
        if not x or x.get("state") != "compared" or x.get("verdict") not in CLEAN:
            continue
        best, files = None, []
        for fp in x.get("held_by") or [x.get("file")]:
            fp = (fp or "").replace(os.sep, "/")
            if not fp or held(fp) != "ok":
                continue
            c = origin_of(fp)
            if best is None or PROVENANCE.index(c) < PROVENANCE.index(best):
                best, files = c, [fp]
            elif c == best and fp not in files:
                files.append(fp)
        if best is None:
            continue
        if worst is None or PROVENANCE.index(best) > PROVENANCE.index(worst):
            worst, wfiles = best, files
        elif best == worst:
            wfiles += [f for f in files if f not in wfiles]
    return worst, wfiles


def _filed_site(row):
    """The first place a quotation stands in a filed document (tier A, else B). K020b: a row FOUND_ELSEWHERE because one
    place's citation right beside it lacks the words names THAT place - the one to correct («place_disagrees»)."""
    for p in ((row.get("place_disagrees") or {}).get("places") or ())[:1]:
        for s in row.get("sites") or ():
            if s.get("file") == p.get("file") and (s.get("line") or 0) == p.get("line"):
                return s
    for t in "AB":
        for s in row.get("sites") or ():
            if (s.get("tier") or "")[:1] == t:
                return s
    return {}


def to_do(dec, decides, rows):
    """K400 (f52 3.3): the gating profile's work list, first in result.json - one item per reason it counted («to fix»
    in FIX order, then «not checked», then documents not read), each with its words (LABEL), its REPORT.md section
    (WHERE), what to do (DO) and the first SHOWN rows counted under it. Built from the decision and `row_decides` - a
    view, never a second home of a rule. An agent that reads the start of the file stops at the work list."""
    p = dec.get("profile") or "compat"
    d = dec.get(p) or {}
    items = []
    for k in list(FIX) + list(NOT) + ["unread"]:
        n = d.get("unread") if k == "unread" else (d.get("fix") or {}).get(k) or (d.get("not") or {}).get(k)
        if not n:
            continue
        hits = [i for i, x in enumerate(decides) if (x.get(p) or {}).get("reason") == k]
        refs = []
        for i in hits[:SHOWN]:
            s = _filed_site(rows[i])
            refs.append({"row": i, "file": s.get("file") or "", "line": s.get("line") or 0})
        names = (d.get("unread_files") if k == "unread" else d.get("exhibits_no_file") if k == "exhibit_no_file"
                 else (d.get("evidence_files") or {}).get(k[len("evidence_"):]) if k in ("evidence_unrecorded",
                                                                                         "evidence_changed")
                 else None) or []
        items.append({"reason": k, "counts": "not_read" if k == "unread" else "to_fix" if k in FIX else "not_checked",
                      "n": n, "label": LABEL[k], "report_section": WHERE[k], "do": DO[k], "rows": refs,
                      "more": max(0, len(hits) - SHOWN), "names": list(names)})
    return {"profile": p, "code": d.get("code"), "items": items}


SHOWN = 20                                   # names a decision keeps of a list; the counts above are whole


def _stem(rel):
    return os.path.normcase(os.path.splitext(rel or "")[0])


def _pkey(p):
    return os.path.normcase(os.path.normpath(p or ""))


def _held(res):
    """🔴 K388: exhibit file -> «ok» | «changed» | «unrecorded», from the evidence scan `check` ran («evidence» in its
    result and in result.json). «ok» only for a file on the scan's positive list «intact» (recorded, bytes as taken in);
    «changed» for a recorded file whose bytes differ. No scan, a failed one, or a matter with no record: no file is «ok».
    """
    ev = res.get("evidence")
    ev = ev if isinstance(ev, dict) else {}
    intact = {_pkey(p) for p in ev.get("intact") or ()}
    changed = {_pkey(r.get("path")) for r in ev.get("changed") or () if isinstance(r, dict)}

    def held(f):
        k = _pkey(f)
        return "ok" if k in intact else "changed" if k in changed else "unrecorded"
    return held


def _filed(res):
    """K332: {quotations, documents} of tier A outside krokai's own files (`res["own_files"]`: the bank, the queue, the
    fabrication register) - what the last line of `close` says the clean result covers."""
    own = {os.path.normcase(f) for f in res.get("own_files") or ()}

    def mine(s):
        return (s.get("tier") or "")[:1] == "A" and os.path.normcase(s.get("file") or "") not in own
    docs = {os.path.normcase(e[1]) for e in res.get("per_file") or () if (e[0] or "")[:1] == "A"
            and os.path.normcase(e[1]) not in own}
    refs = res.get("facts")
    refs = refs.get("refs") if isinstance(refs, dict) else refs
    from .facts import NOTHING
    fr = [f for f in refs or () if isinstance(f, dict) and mine(f)]
    return {"quotations": sum(1 for r in res.get("rows") or () if any(mine(s) for s in r.get("sites") or ())),
            # a sentence held to a banked fact ([F-001]) is examined too - a letter of such sentences is not «nothing»;
            # 🔴 K444 (D5): one whose sentence states no date, amount or number was held to nothing (`facts.NOTHING`)
            "facts": sum(1 for f in fr if f.get("verdict") != NOTHING),
            "facts_nothing": sum(1 for f in fr if f.get("verdict") == NOTHING),
            "documents": len(docs)}


def both(res, profile="compat", strict_address=None):
    """{profile, compat, filing, strict_address}: the decision of the profile that gates this run, and the other's
    beside it - every run prints the filing decision's line, and `close --filing` reads it from a compat run's record.
    `strict_address` (K332): {asked, missing} when the run asked `--strict-address`, else None - recorded, never folded
    into either decision."""
    return {"profile": profile, "compat": decide(res, "compat"), "filing": decide(res, "filing"),
            "strict_address": strict_address}


def do_of(d):
    """K346: {reason: what to do} for every reason one profile's decision counts (FIX, then NOT, then «unread») - the
    sentence that stands beside the count on every surface (`DO`)."""
    out = {k: DO[k] for k in FIX if (d.get("fix") or {}).get(k)}
    out.update((k, DO[k]) for k in NOT if (d.get("not") or {}).get(k))
    if d.get("unread"):
        out["unread"] = DO["unread"]
    out.update((k, DO[k]) for k in LOOK if (d.get("look") or {}).get(k))        # K414: never gated, still an action
    return out


def record(dec):
    """What result.json keeps: the decisions, the build that made them, and (K346) beside each profile's counts its
    «do» - what to do about each reason it counts. `.krokai/last_check.json` keeps the decisions alone
    (`checkrecord.write`)."""
    out = dict(dec)
    for p in PROFILES:
        if isinstance(out.get(p), dict):
            out[p] = dict(out[p], do=do_of(out[p]))
    out["krokai"], out["build"] = __version__, build()
    return out


def _pl(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


# K414: what a pass rests on, in words (singular, plural) - one per `evidence.PROVENANCE` word
PASSED_IN = {"client": ("a client original", "client originals"),
             "third-party": ("a third-party original", "third-party originals"),
             "capture": ("a page krokai captured", "pages krokai captured"),
             "label": ("a labelled copy", "labelled copies"),
             "filing-copy": ("a capture's filing copy", "captures' filing copies"),
             "redaction": ("a redacted copy", "redacted copies"),
             "translation": ("a translation", "translations"),
             "excerpt": ("an excerpt", "excerpts"),
             "ocr": ("an OCR text", "OCR texts"),
             # K382e2: only a file said to come out of a RAR or a 7z - a zip member checked by its bytes reads as its zip
             "unpacked": ("a file said to be unpacked from an archive, its bytes not checked",
                          "files said to be unpacked from an archive, their bytes not checked"),
             "other": ("another file made from an original", "other files made from an original"),
             "agent": ("a file an agent saved", "files an agent saved"),
             "unknown": ("a file of unknown origin", "files of unknown origin")}


def passed_words(n, by=None, tr=None, unl=None):
    """One wording for every surface (`check`, `close` [9]): the evidence quotations the filing profile let pass - and
    (K414) what they rest on, best first, when the decision counted it (`passed_by`); (K378c, D7) after «N in
    translations», what the record and the certificates' words show of those passes (`translations`); (K378e, D11)
    after an original's count, how many of them rest on a file that reads as a translation (`unlinked`)."""
    from .evidence import PROVENANCE
    from .translations import filing_words, unlinked_words
    s = "%d evidence quotation(s) passed - their own exhibit holds them" % n
    by = {k: v for k, v in (by or {}).items() if isinstance(v, int) and v > 0}
    unl = unl if isinstance(unl, dict) else {}
    if n and by:
        s += ": " + ", ".join("%d in %s%s%s" % (by[c], PASSED_IN.get(c, (c, c))[by[c] != 1],
                                                filing_words(tr) if c == "translation" else "",
                                                unlinked_words(unl.get(c)) if isinstance(unl.get(c), int) else "")
                              for c in PROVENANCE if c in by)
    return s


def _unlinked(res):
    """K378e: the files of the evidence scan's «unlinked» rows (`evidence.unlinked`), as `_pkey` keys; an empty set
    for a scan written before K378e."""
    ev = res.get("evidence")
    rows = ev.get("unlinked") if isinstance(ev, dict) else None
    return {_pkey(u.get("path")) for u in rows or () if isinstance(u, dict) and u.get("path")}


def _tr_flags(res):
    """K378c: translation file -> the facts `translations.flags` reads on its row of the evidence scan; None when the
    scan holds no translation (a result.json written before K378c claims nothing)."""
    from .translations import flags
    ev = res.get("evidence")
    rows = ev.get("translations") if isinstance(ev, dict) else None
    if not rows:
        return None
    m = {_pkey(t.get("path")): flags(t) for t in rows if isinstance(t, dict) and t.get("path")}
    return lambda f: m.get(_pkey(f))


def _row_tr(files, tr_of):
    """The facts of a pass resting on translations `files`: a fact counts only when every one of them shows it."""
    sets = [set(x) for x in (tr_of(f) for f in files) if x is not None]
    if not sets:
        return []
    common = set.intersection(*sets)
    order = ["no_certificate", "certificate_changed", "certificate_gone", "scope_partial", "method_machine",   # K378f
             "accuracy_not_found", "competence_not_found", "not_read", "marker"]
    return [k for k in order if k in common]


def _parts(d, which):
    return " · ".join("%d %s" % (n, LABEL[k]) for k, n in sorted(d[which].items(), key=lambda kv: (
        (FIX if which == "fix" else NOT).index(kv[0]))))


def console_lines(dec):
    """The block `check` prints after its summary: the gating profile's decision, then the other's one line."""
    p = dec["profile"]
    c, f = dec["compat"], dec["filing"]
    if p == "compat":
        lines = ["\ndecision - profile compat (`--strict` makes it the exit code): %d for a human, %d not checked, %s "
                 "not read" % (c["to_fix"], c["not_checked"], _pl(c["unread"], "document"))]
        if c["to_fix"]:
            lines.append("   for a human: " + _parts(c, "fix"))
        lines.append("filing profile (`check --filing` makes it the exit code): %d to fix, %d not checked, %s not "
                     "read; %s - REPORT.md «Decision»"
                     % (f["to_fix"], f["not_checked"], _pl(f["unread"], "document"),
                        passed_words(f["passed"], f.get("passed_by"), f.get("translations"), f.get("unlinked"))))
        return lines + strict_lines(dec.get("strict_address"))
    mark = "✅" if not f["code"] else "🔴"
    lines = ["\n%s decision - profile filing (the exit code): %d to fix, %d not checked, %s not read; %s"
             % (mark, f["to_fix"], f["not_checked"], _pl(f["unread"], "document"),
                passed_words(f["passed"], f.get("passed_by"), f.get("translations"), f.get("unlinked")))]
    if f["to_fix"]:
        lines.append("   to fix: " + _parts(f, "fix"))
    if f["not_checked"]:
        lines.append("   not checked: " + _parts(f, "not"))       # K346: what to do follows in `do_lines`, once

    lines += _named(f, "   ", short=True)
    if any(k in f["fix"] for k in ("pincite", "zone", "eoir", "placeholder", "marker")):
        lines.append("   (a line above that says «never in the exit code» describes the default profile - under filing "
                     "what this block lists counts)")
    lines.append("compat profile (`--strict`): %d for a human, %d not checked" % (c["to_fix"], c["not_checked"]))
    return lines + strict_lines(dec.get("strict_address"))


DO_HEAD = "what to do - one line per count above that needs an action (result.json «decision» «do», REPORT.md «Decision»):"


def do_lines(dec):
    """K346: the console's «what to do» block, printed right after the decision lines - K351: first in `check`'s output,
    right after the reading lines, and again in its last lines (`run.decision_block`; `run.CHECK_START` says why both):
    one line per reason a profile counts, with each
    profile's count, and the sentence `DO` holds for it (the same words result.json's «do» and REPORT.md carry). Under
    the default profile both profiles' reasons (the filing counts are printed on every run); under filing its own only -
    compat's «run `check --filing`» would tell a filing run to do what it did."""
    c, f = dec.get("compat") or {}, dec.get("filing") or {}
    shown = (("compat", c), ("filing", f)) if dec.get("profile") != "filing" else (("filing", f),)
    rows = []
    for k in list(FIX) + list(NOT) + ["unread"] + list(LOOK):
        n = [(name, (d.get("unread") if k == "unread" else (d.get("fix") or {}).get(k) or (d.get("not") or {}).get(k)
                     or (d.get("look") or {}).get(k)) or 0) for name, d in shown]
        n = [(name, x) for name, x in n if x]
        if n:
            what = LABEL[k]
            rows.append("   %s (%s%s): %s" % (what, " · ".join("%s %d" % nx for nx in n),
                                              ", never in the exit code" if k in LOOK else "", DO[k]))
    return [DO_HEAD] + rows if rows else []


def _named(f, ind, short=False):
    """K332: the files and exhibit ids behind the filing decision's counts, by name (the counts are whole, the names
    stop at SHOWN; `short` - the console - names the first five of a K414 list)."""
    out = []
    if f.get("unread_files"):
        out.append(ind + "not read: %s - a document of tiers A+B `check` did not read is never a pass under filing; "
                   "a .docx, .md or .txt of the same name beside it is read instead" % ", ".join(f["unread_files"]))
    if f.get("exhibits_no_file"):
        out.append(ind + "exhibit ids cited with no file: %s" % ", ".join(f["exhibits_no_file"]))
    ef = f.get("evidence_files") or {}                                  # K388
    if ef.get("unrecorded"):
        out.append(ind + "held clean only by a file with no line in the evidence record: %s - never a pass until "
                   "someone states who brought it" % ", ".join(ef["unrecorded"]))
    if ef.get("changed"):
        out.append(ind + "held clean only by a file whose bytes differ from its line in the evidence record: %s"
                   % ", ".join(ef["changed"]))
    lf = f.get("look_files") or {}
    for k in ("law_unrecorded",) + LOOK:               # K414: what the passes and the clean law verdicts rest on
        n = ((f.get("not") or {}) if k == "law_unrecorded" else (f.get("look") or {})).get(k)   # K417: the gate's too
        if n:
            names = list(lf.get(k) or [])
            more = (" ... (the first %d named in REPORT.md «Decision»)" % len(names) if short and len(names) > 5
                    else " ..." if len(names) >= SHOWN else "")
            out.append(ind + "%s: %d - %s%s" % (LABEL[k], n, ", ".join(names[:5] if short else names), more))
    if (f.get("not") or {}).get("nothing_filed"):
        fd = f.get("filed") or {}
        nf = int(fd.get("facts_nothing") or 0)                          # K444 (D5)
        out.append(ind + "tier A holds %s other than krokai's own bank, queue and register, and no quotation krokai "
                   "examined%s" % (_pl(int(fd.get("documents") or 0), "document"),
                                  "; its %s state%s no date, amount or number - nothing was held to a slice"
                                  % (_pl(nf, "fact reference"), "s" if nf == 1 else "") if nf else ""))
    return out


def strict_lines(sa):
    """K332: what a `--strict-address` run found, on every surface that shows the decision (the exit code stays 5)."""
    if not sa or not sa.get("asked"):
        return []
    n = int(sa.get("missing") or 0)
    return ["--strict-address (asked for this run): %s" % (
        "%d filed-tier quotation(s) have no checkable address - exit 5; `close` reads it from the record" % n if n
        else "every filed-tier quotation has a checkable address")]


def report_md(dec):
    """REPORT.md's «Decision» section, at its head: both profiles side by side, which one this run gated with, and what
    each reason counts, with the section that lists it."""
    p = dec["profile"]
    c, f = dec["compat"], dec["filing"]
    md = ["## Decision", "",
          "This run's profile: **%s**%s." % (p, " - it decided the exit code" if p == "filing" else
                                              " - `--strict` makes it the exit code"), "",
          "| | filing (`check --filing`) | compat (`check --strict`) |", "|---|---|---|",
          "| to fix - a human reads these | %d | %d |" % (f["to_fix"], c["to_fix"]),
          "| not checked | %d | %d |" % (f["not_checked"], c["not_checked"]),
          "| documents in tiers A+B not read | %d | %d |" % (f["unread"], c["unread"]),
          "| evidence quotations their own exhibit holds clean - pass | %d | - |" % f["passed"],
          "| exit code where the profile gates | %d | %d |" % (f["code"], c["code"]), ""]
    if f.get("passed") and f.get("passed_by"):                                  # K414: what the passes rest on
        md += ["Under filing, %s." % passed_words(f["passed"], f["passed_by"], f.get("translations"), f.get("unlinked")), ""]
    if f.get("look"):
        md.append("Under filing, to read - never in the exit code:")
        md += ["* %s: %d - listed in %s - what to do: %s" % (LABEL[k], f["look"][k], WHERE[k], DO[k])
               for k in LOOK if f["look"].get(k)]
        md.append("")
    for name, d in (("filing", f), ("compat", c)):
        for which, head in (("fix", "to fix"), ("not", "not checked")):
            if d[which]:
                md.append("Under %s, %s:" % (name, head))
                order = FIX if which == "fix" else NOT
                md += ["* %s: %d - listed in %s - what to do: %s" % (LABEL[k], n, WHERE[k], DO[k])   # K346: `DO`
                       for k, n in sorted(d[which].items(), key=lambda kv: order.index(kv[0]))]
                md.append("")
        if d.get("unread"):
            md += ["Under %s, %d document(s) in tiers A+B not read - what to do: %s" % (name, d["unread"], DO["unread"]),
                   ""]
    named = _named(f, "* ") + ["* " + s for s in strict_lines(dec.get("strict_address"))]
    if named:
        md += named + [""]
    md += ["Under filing an evidence quotation is asked of its own exhibit, not of the law: held clean there - by a "
           "file the evidence record (`.krokai/evidence.jsonl`) holds with the bytes it took in - it passes; held clean "
           "only by a file with no line there, or with other bytes, it is NOT CHECKED; with no answer, or flagged where the file has picture pages or an OCR layer, or touched by an image "
           "file krokai reads no text from, it is NOT CHECKED - "
           "never a pass. Kept out of both profiles: an address not beside the quotation, a recital, the meaning of a cited "
           "subsection, the exhibit figures / stages / shared letters, the network advisories and the reading aids "
           "(`krokai/decision.py` names the measured reason for each).", ""]
    return md


def _git_describe(root):
    try:
        p = subprocess.run(["git", "-C", root, "describe", "--tags", "--always", "--dirty"], capture_output=True,
                           text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    out = (p.stdout or "").strip()
    return out if p.returncode == 0 and out else None


def _build_at(pkg_dir):
    """The build of the krokai package in `pkg_dir`: «git <describe>» from a clone (an editable install included),
    «installed <version>» when an installed distribution owns this very package, «unknown» otherwise - a copy of the
    files with no git prints the version of its `__init__`, which an unreleased copy shares with the release before
    it."""
    root = os.path.dirname(os.path.abspath(pkg_dir))
    if os.path.exists(os.path.join(root, ".git")):
        d = _git_describe(root)
        return "git " + d if d else "a git clone (git describe failed)"
    try:
        from importlib import metadata
        dist = metadata.distribution("krokai")
        own = os.path.normcase(os.path.abspath(str(dist.locate_file(os.path.join("krokai", "__init__.py")))))
        if own == os.path.normcase(os.path.join(os.path.abspath(pkg_dir), "__init__.py")):
            return "installed %s" % dist.version
    except Exception:                                                     # noqa: BLE001 - no metadata is an answer
        pass
    return "unknown (not a git clone, no installed distribution owns it)"


@functools.lru_cache(maxsize=1)
def build():
    """`_build_at` this package - asked once per process (a `git describe` per check would cost every selftest run)."""
    return _build_at(os.path.dirname(os.path.abspath(__file__)))
