# -*- coding: utf-8 -*-
"""The single text normaliser. There is exactly one, on purpose.

WHY ONE
-------
In the project this toolkit was extracted from, the normaliser was retyped by hand three separate
times in a single day - once in a probe script, once in a hook, once in an end-of-round checker -
and **each copy forgot a different transform**. The result was three false alarms in one session:
a quotation that was perfectly correct was reported missing, because the copy doing the checking
did not know to strip a markdown blockquote marker, or bold-inside-a-quote, or a line wrap.

A false alarm in a verification tool is not a cosmetic defect. It is the failure mode that kills
the tool: a check that cries wolf gets ignored within a week, and then it catches nothing at all.
So: one implementation, imported everywhere, never re-typed.

THE CONTRACT
------------
Normalisation may change **whitespace, hyphenation and typography**. It may never change
**letters, digits, or word order**. That line is what keeps the tool honest: everything it forgives
is a rendering difference, and everything it refuses to forgive is a difference in the text.

Every transform below is traceable to one measured incident, cited in place. None of them is here
because it seemed sensible.
"""
from __future__ import annotations

import re
import unicodedata

__all__ = [
    "normalise", "alnum", "dehyph", "strip_markdown", "strip_scrape_artifacts",
    "prepare_quote", "ellipsis_parts", "latin_share", "is_mostly_cyrillic",
    "compose_accent", "compose_spacing_accents",
    "strip_invisibles", "editorial_marks", "source_marks", "strip_all_marks",
]

# Typography a model re-types differently from the source while meaning the identical thing.
# A byte comparison fails on these while every word is perfect, so they are folded - and nothing
# else is.
_TYPOGRAPHY = (
    ("“", '"'), ("”", '"'),        # " "
    ("‘", "'"), ("’", "'"),        # ' '
    ("«", '"'), ("»", '"'),        # « »
    ("„", '"'), ("‚", "'"),        # „ ‚
    ("–", "-"), ("—", "-"),        # – —
    ("−", "-"),                          # −  (minus sign, not a hyphen)
    ("…", "..."),                        # …
    (" ", " "), (" ", " "),        # nbsp, thin space
    (" ", " "), (" ", " "),        # narrow nbsp, figure space
    ("﻿", ""),                           # BOM in the middle of a scraped file
    ("​", ""), ("‌", ""), ("‍", ""),   # zero-width space, ZWNJ, ZWJ
)

# 🔴 K099 (2026-11-27): A TYPESET PDF STORES «fi» AS ONE CHARACTER, AND THE QUOTATION HAS TWO.
#
# A font draws fi, fl, ff, ffi, ffl as one ligature glyph, and a PDF whose text layer maps that glyph to its
# Unicode ligature character extracts «certi\ufb01ed» - with BOTH engines: PyMuPDF keeps ligatures in `get_text()`
# by default (TEXT_PRESERVE_LIGATURES; only its own search expands them), pypdf leaves it to post-processing.
# `alnum` keeps the ligature as ONE letter, so no index could match the drafter's «certified». Measured on a copy
# of a real matter's law shelf: 103 ligature characters in 3 of 302 indexed files (a U.S. Reports opinion and two
# 2026 USCIS policy alerts; «specified» x25, «filed» x12), the same 103 from either engine. Of 82 correct
# quotations of those passages typed with plain letters, 4 verified (another file prints the same words plain) and
# 1 read NOT_FOUND; the other 77 read PARTIAL 39, FRAGMENTS 18, ALTERED 11, OPERATOR 7 («the rule may be
# inverted»), SCATTERED 2 - loud accusations against quotations that were right. None of 105 quotations pasted
# WITH a ligature (a PDF viewer's copy) came back clean against a plain source. K046 had folded these seven for
# facts alone; this is now their one home.
#
# The fold is the Unicode compatibility decomposition of exactly these seven characters (U+FB05, long s + t, is
# «st», not «ft» as pypdf's post-processing recipe has it): the same letters, so the contract above holds. 🔴 NOT
# NFKC. The K forms «must not be blindly applied to arbitrary text» (UAX #15): they turn a footnote's «³» into a «3»
# glued to the word, «½» into digits, «™» into letters. The same census found 7 such characters on the shelf (a
# footnote «³», «½», inch marks, a non-breaking hyphen, an OCR's «µ») and folds none of them. Folded HERE, so the
# three indexes, the page / page-marker / zone tables (K018 / K018b / K018c add up letters and digits of
# `normalise`d pieces) and the quotation see the same letters; a pages file written before this fold no longer adds
# up for a PDF with ligatures and is re-measured once (`readers.page_table_facts`).
_LIGATURES = (
    ("\ufb00", "ff"), ("\ufb01", "fi"), ("\ufb02", "fl"), ("\ufb03", "ffi"), ("\ufb04", "ffl"),
    ("\ufb05", "st"), ("\ufb06", "st"),
)

# 🔴 K099b (2026-12-05): THE LAW'S OWN TEXT FILES PRINT QUOTATION MARKS AND DASHES IN ASCII, AND A DRAFTER TYPES THEM
# THE ORDINARY WAY.
#
# GPO's text renditions (the Federal Register's and a Public Law's .htm, the U.S. Code's text) print a double quotation
# as two backticks ... two apostrophes, a quotation inside it as one backtick ... one apostrophe, and an em dash as
# «--»; a Federal Register PDF prints a double quotation as two single curly marks. Measured on two law shelves (a copy
# of a real matter's, 309 indexed files, and 437 files fetched from their publishers): 6 687 / 27 114 «''», 9 885 /
# 6 332 «``», 765 / 450 lone backticks and 14 030 / 5 434 «--» in the indexed text. A correct quotation typed with
# ordinary quotation marks read PUNCTUATION 15-19 times in 20 sampled sentences per class - and a VERBATIM copy of a
# GPO sentence did too (18 of 20), because `strip_markdown` deleted every backtick from the quotation while the corpus
# kept them (see `_CODE_SPAN_RE`). The same demotion hit the marks a PDF or a web page prints where a drafter types
# «-», «"» or «/»: U+2010 HYPHEN, U+2011 NON-BREAKING HYPHEN, U+2015 HORIZONTAL BAR, U+2033 DOUBLE PRIME (an inch
# mark), U+2044 FRACTION SLASH; and the other way round, a quotation pasted with U+2032 PRIME or U+02BC MODIFIER LETTER
# APOSTROPHE (the apostrophe of the Ukrainian keyboard layouts) where the source prints «'». The targets are CLDR's
# Latin-ASCII transform's. Every entry was found on a shelf or in a pasted quotation; none is here because it seemed
# sensible, so the marks the same census found and left are NOT folded: «×» (typed as the LETTER «x»), «›» (a
# breadcrumb), one PDF's U+201F used as an apostrophe, «´» (a PDF's detached accent - a letter is missing, not a mark).
#
# 🔴 U+02BC is a LETTER for `str.isalnum` (category Lm): the one fold here that changes the `alnum` projection. Both
# sides change alike, and the page / page-marker / zone tables add up `alnum(normalise(piece))`, so a pages file
# written before the fold no longer adds up for a text that carries one and is measured again
# (`readers.page_table_facts`), as after K099's ligatures. Neither shelf's sources carry one; 24 of 24 quotations
# pasted with one read PARTIAL, ALTERED, OPERATOR or NOT FOUND.
#
# 🔴 ORDER. A run of three marks is two quotation marks, and which one is outer sets their order. GPO opens with
# backticks and closes with apostrophes, so «```» is an opening (outer double, inner single) and «'''» a closing
# (inner single, outer double); three opening curly marks open and three closing ones close. Measured on both
# shelves: every run of three sits where its direction says (12 + 7 curly runs, 9 ASCII «'''», all closings). So the
# curly runs fold BEFORE `_TYPOGRAPHY` makes every single curly mark one «'», and «'''» before «''».
#
# 🔴 A run of hyphens becomes ONE hyphen AFTER the line-end rule, never before. GPO ends a lead-in with «--» at the end
# of its line and opens the next line with the paragraph («is amended--» / «(1) by striking ...»): of 2 112 such line
# ends on a real matter's shelf 2 076 open the next line with «(», a quotation mark or a capital (1 378 of 1 388 on the
# publishers' shelf). Folded first, the line-end rule read «amended-» as a broken word and glued «amended-(1)»: in the
# first after-run 18 of 154 sampled VERBATIM copies (the line break re-flowed to a space, as a paste does) went from
# PUNCTUATION / VERIFIED to ALTERED or OPERATOR - «same letters, different word boundaries». So the break after «--»
# stays a space, as it always did. (K136: a space between any dash and the punctuation mark after it now goes - see
# the note above ``_DASH_GAP_RE``.)
_QUOTE_RUNS = (
    ("\u2018\u2018\u2018", "\"'"), ("\u2019\u2019\u2019", "'\""),   # three curly marks: two quotations
    ("\u2018\u2018", '"'), ("\u2019\u2019", '"'),                         # a Federal Register PDF's double mark
)
_LOOKALIKES = (
    ("\u2010", "-"), ("\u2011", "-"), ("\u2015", "-"),     # hyphen, non-breaking hyphen, horizontal bar
    ("\u2032", "'"), ("\u2033", '"'),                        # prime, double prime (feet, inches)
    ("\u02bc", "'"),                                          # modifier letter apostrophe
    ("\u2044", "/"),                                          # fraction slash
)
_GPO_RUNS = (("'''", "'\""), ("``", '"'), ("''", '"'), ("`", "'"))
_DASH_RUN_RE = re.compile(r"-{2,}")

# 🔴 K136 (2026-12-05): A LINE THAT ENDS WITH A DASH BEFORE A PARAGRAPH - THE BREAK IS NEITHER A SPACE NOR NO SPACE.
# A statute's lead-in ends its line with a dash and the next line opens the paragraph: «is amended—» / «(1) by
# striking», GPO's «means--» / «"(C) …», and the U.S. Code's text and XML print the same dash as ONE hyphen («each agency
# shall-» / «(A) establish»). The line-end rule above glued a hyphen after a word to the next line («amended-(1)»), GPO's
# «--» kept a space (K099b), and a drafter who copies the sentence either re-flows the break into a space («amended—
# (1)») or types it closed («amended—(1)»): whichever the source's spelling disagreed with read ALTERED or OPERATOR -
# «same letters, different word boundaries» on a correct quotation. On two law shelves (a real matter's and the
# publishers') this shape - a dash after a word, the next line opening with «(», a quotation mark or «§» - stands 2 008 /
# 1 813 times (em dash 238 / 966, GPO's «--» 1 224 / 812, the U.S. Code's hyphen 546 / 35), a word broken at a line end
# 4 560 / 15 229 times. So: a space between a dash and the punctuation mark after it never counts - removed on BOTH
# sides, wherever it stands, because the quotation has no line ends to tell a re-flowed break from a typed space. Not
# before a letter or a digit: a hyphen that ends a word is followed by a word («pre- and post-production», «inadmis-» /
# «sibility»), and those keep the rules above.
_DASH_GAP_RE = re.compile(r"-\s+(?=[^\w\s])")

# 🔴 K135 (2026-12-05): A PDF CAN DRAW AN ACCENT AS A MARK OF ITS OWN - AND ITS TEXT THEN READS «fiance´», NOT «fiancé».
#
# The Federal Register's PDFs (govinfo, iText) draw «é» as the letter «e» plus a separate acute accent glyph placed over
# it, and both PDF engines - and PDFium, the engine of Chrome's and Edge's PDF viewer, which is what a drafter copies
# from - read the pair as «e» + U+00B4 ACUTE ACCENT. Measured on two law shelves (a copy of a real matter's, 100 indexed
# PDFs, and 238 PDFs fetched from their publishers): 54 acute accents in 8 Federal Register files («fiance´(e)» x24,
# «Fiance´» x12, «naivete´» x9, «Medellı´n» x3 - a DOTLESS i under the accent - «fiance´s», «Attache´»), 3 small tildes
# («Pen˜ a» = Peña) and 2 graves («vis-a`-vis»), every one of them drawn over the letter BEFORE it. A drafter writes
# «fiancé», and the letters then differ in a letter («fiance» against «fiancé»): a correct quotation of the K-1 rules
# read as altered or not found. So the composing is not a fold: «´» is not punctuation to drop (a fold to «'» would
# invent «fiance'») - it is the half of a letter the extraction split in two. `readers` joins the halves where the page's
# geometry proves the mark sits on the letter (a PDF also prints «´» as an apostrophe, a backtick as a quotation mark, a
# cedilla glyph as a comma - «New York¸ 588 U.S.» - and an OCR layer «ali~n»); a quotation pasted from such a PDF
# carries the same «fiance´», and `verify.check` gives it a second reading with the accent composed.
#
# The table is poppler's (TextOutputDev.cc `combiningTable`, the text extractor behind pdftotext, Evince and Okular,
# read 2026-12-05): the twelve spacing accents and the combining mark each one stands for.
SPACING_ACCENTS = {
    0x0060: 0x0300, 0x00A8: 0x0308, 0x00AF: 0x0304, 0x00B4: 0x0301, 0x00B8: 0x0327, 0x02C6: 0x0302,
    0x02C7: 0x030C, 0x02D8: 0x0306, 0x02D9: 0x0307, 0x02DA: 0x030A, 0x02DC: 0x0303, 0x02DD: 0x030B,
}
_DOTLESS = {0x0131: "i", 0x0237: "j"}       # a typesetter draws «í» as a dotless i under «´»
_MARKS_BELOW = (0x0327, 0x0328)             # a cedilla / an ogonek keeps the letter's dot


def compose_accent(base: str, acc: str) -> str:
    """The letter `base` with the spacing accent `acc` (a key of ``SPACING_ACCENTS``) on it, in NFC: «e» + «´» -> «é».
    A dotless «ı» / «ȷ» under a mark above becomes «i» / «j» first - «ı» + «´» is «í», not «ı́» (no composed letter
    exists for that). Where Unicode has no composed letter the letter and its combining mark stay two characters."""
    mark = SPACING_ACCENTS[ord(acc)]
    if mark not in _MARKS_BELOW:
        base = _DOTLESS.get(ord(base), base)
    return unicodedata.normalize("NFC", base + chr(mark))


def compose_spacing_accents(s: str) -> str:
    """Text only: each spacing accent of ``SPACING_ACCENTS`` with a letter before it (else after it) composed onto that
    letter - «fiance´(e)» -> «fiancé(e)». For a QUOTATION's second reading only (`verify.check`): without the page's
    geometry a «´» may be an apostrophe («employee´s») and a backtick a quotation mark, so this never runs on a source
    and never replaces the first reading - it is asked only when the first one is not clean."""
    if not s or not any(ord(c) in SPACING_ACCENTS for c in s):
        return s
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if ord(c) in SPACING_ACCENTS:
            if out and out[-1][:1].isalpha() and ord(out[-1][0]) not in SPACING_ACCENTS:
                out[-1] = compose_accent(out[-1][0], c) + out[-1][1:]
                i += 1
                continue
            if i + 1 < n and s[i + 1].isalpha() and ord(s[i + 1]) not in SPACING_ACCENTS:
                out.append(compose_accent(s[i + 1], c))
                i += 2
                continue
        out.append(c)
        i += 1
    return "".join(out)

# 🔴 THE SOFT HYPHEN, U+00AD, IS INVISIBLE - AND THAT IS WHAT MAKES IT EXPENSIVE.
#
# A discretionary hyphen renders as a hyphen only where the renderer chooses to break the
# line, and as nothing everywhere else. It is never part of the text. What makes it dangerous
# rather than untidy is that you cannot see it: the source reads `application`, the quotation
# reads `application`, and they do not match.
#
# The sister project measured 709 of them in one library, every one at a line end,
# concentrated in three Supreme Court opinions - and its indexer had been deleting the
# character as invisible rubbish BEFORE joining the line, so there was nothing left to join
# and the fragments `immigra`, `applica` and `tion` entered its word list as words.
#
# Measured here 2026-08-05, before this existed: a correct quotation of a soft-hyphenated
# provision came back PUNCTUATION rather than VERIFIED, and a plain text search for
# `application` in the sidecar missed it entirely. A demoted verdict is quiet, which is
# exactly what makes it costly - it is the bin where "must be an extraction artefact" hides
# real errors.
#
# 🔴 ORDER IS THE WHOLE FIX. At a line end the soft hyphen and the line break have to go
# together; strip the character first and the whitespace collapse below turns
# `applica<SHY>\ntion` into `applica tion` - a space welded into the middle of a word, which
# is a worse corruption than the one being repaired.
_SOFT_BREAK_RE = re.compile(u"\u00ad[ \t]*\r?\n[ \t]*")
_SOFT_RE = re.compile(u"\u00ad")

# Provenance tags that a review brief REQUIRES a channel to emit, plus the editorial marks a
# careful drafter puts next to a government typo. They land inside the quoted span and then make a
# byte-exact quotation fail to match.
#
# Measured: the first run of the original tool flagged four verbatim regulatory passages as ALTERED
# for this reason alone. Both editorial conventions are stripped before comparison, so a project can
# use Bluebook "[sic]" inside the quotation marks for filings AND a bracketed note outside them for
# internal files, without either convention breaking verification.
#
# 🔴 TWO CLASSES, AND THE SPLIT IS LOAD-BEARING (R78 panel, three independent findings). A
# PROVENANCE tag ([OPENED], [MEMORY], ...) is the reviewer's own metadata and is NEVER the
# source's text - so it may never justify a marks-kept comparison, or a contaminated corpus
# that contains one gets promoted as "the source's own text". An EDITORIAL mark ([sic], [so in
# original]) legitimately appears IN sources - a court reciting a typo prints it on the page -
# so only this class earns the checker's second, marks-kept pass. The union is built from the
# two parts so the three regexes cannot drift apart.
_EDITORIAL_PAT = r"sic|so in original|так в источнике"
_PROVENANCE_PAT = (r"OPENED|SNIPPET|MEMORY|RETRIEVED|UNVERIFIED"
                   r"|ОТКРЫЛ|СНИППЕТ|ПАМЯТЬ")
_EDITORIAL_RE = re.compile(r"\s*\[(?:%s)\]" % _EDITORIAL_PAT, re.I)
_PROVENANCE_RE = re.compile(r"\s*\[(?:%s)\]" % _PROVENANCE_PAT, re.I)
_TAG_RE = re.compile(r"\s*\[(?:%s|%s)\]" % (_PROVENANCE_PAT, _EDITORIAL_PAT), re.I)

# `[text](url)` -> `text`.  A model turns a citation into a link; the link is not part of the text.
_MD_LINK_RE = re.compile(r"\[([^\]\n]{1,200})\]\((?:https?:|/|#)[^)\n]*\)")

# 🔴 K099b (2026-12-05): A BACKTICK IN A QUOTATION IS USUALLY GPO'S QUOTATION MARK, NOT CODE. `strip_markdown` deleted
# every backtick from the quotation while the corpus kept them, so a VERBATIM copy of a GPO sentence read PUNCTUATION
# (18 of 20 sampled). CommonMark's own rule - a code span is a backtick string closed by one of the SAME length - is
# not enough: GPO's «the terms ``A'' and ``B''» holds two double-backtick strings and CommonMark reads «A'' and » as
# code; 6 236 of the 10 147 sentences with a backtick on a real matter's shelf hold two such strings (4 463 of 6 427 on
# the publishers' shelf). So only a SINGLE-backtick pair whose content has no GPO closing apostrophe comes off as code
# formatting (an apostrophe inside a word, «don't», is not one); every other backtick stays in the quotation, and
# `normalise` folds it on both sides alike.
_CODE_SPAN_RE = re.compile(r"(?<!`)`(?!`)((?:[^`']|(?<=\w)'(?=\w))+?)`(?!`)")

# Footnote markers left behind by a web scraper, MID-SENTENCE.
#
# Two scrape vintages exist in the wild and they are NOT the same string: one writes
# `[\[14\]](https://…#footnote-14)`, a later one writes `[**[14]**](#footnote-14)`. Matching only
# the first leaves the second in the corpus, which turns a corrected quotation into a WORSE verdict
# after a real fix - the most confusing possible signal.
#
# NB: the anchor text itself contains `]` in BOTH vintages, so a `[^\]]` character class can never
# match it. A bounded non-greedy `.` is required. Measured: the class form left the marker in place
# and the fix looked like it had done nothing at all.
_FOOT_ANCHOR_RE = re.compile(r"\s*\[.{0,24}?\]\([^)]*#footnote[^)]*\)", re.I)
_FOOT_NUM_RE = re.compile(r"\s*\[(?:\*\*|\\)*\[?\d{1,3}\]?(?:\*\*|\\)*\]\([^)]*\)")
_SCRAPE_LINK_RE = re.compile(r"\s*\[link\]\([^)]*\)", re.I)

# Printing artefacts that sit INSIDE a sentence in official text dumps: GPO's page markers - the
# Federal Register's `[[Page 41300]]` and the Statutes at Large's `[[Page 110 STAT. 3009-547]]`.
# 🔴 K018b: the second shape has spaces in it, and the first pattern (`[\w.-]+`) never matched it. On
# a real matter's law shelf 937 markers in two Public Laws (IIRIRA, the Homeland Security Act) stayed
# in the indexed text, 495 of them mid-sentence, so a quotation that crosses one of those page breaks
# could not verify as written. The group is the page's own label (`readers.marker_table`).
_PAGE_MARK_RE = re.compile(r"\[\[Page\s+((?:\d+\s+STAT\.\s+)?[\w.-]+)\]\]")

# The omitted-text marker of CFR and the Federal Register: asterisks SEPARATED BY WHITESPACE, and
# not glued to a word or to another asterisk. Both conditions are load-bearing - see the comment in
# `strip_markdown`, where a version without them ate the formatting it was meant to leave alone.
#
# 🔴 The boundary is `[*\w]`, not `\s`. The first version required WHITESPACE on both sides, and a
# reviewer found what that costs: `(* * *)`, `"* * *"` and `* * *.` all failed the lookahead on the
# closing bracket, quote or full stop, and the marker was stripped - `prescribe (* * *) and then`
# became `prescribe (  ) and then`. Measured, not argued. Punctuation around a marker is ordinary
# in a quotation, and it is exactly what distinguishes a quotation from raw source text.
#
# What the boundary must still exclude is an adjacent asterisk (`**bold** **bold**`, where the
# `* *` between the two spans is formatting) and a word character (`x*y`). Those are the two the
# control tests assert, in both directions.
# 🔴 The SEPARATOR class is as load-bearing as the boundary, and it was too narrow.
# A reviewer found `*\xa0*\xa0*` - the marker copied out of a scraped page, whose spaces are
# non-breaking - and `*\n*\n*`, the same marker across a line wrap. Both were eaten, and this
# module already reasons elsewhere that NBSP is what a scrape actually delivers. Newline is
# admitted too: `strip_markdown` runs before whitespace is folded, so the marker legitimately
# arrives wrapped. A bullet list (`* item\n* item`) is unaffected - the character after the
# asterisk is a space followed by a word, not another asterisk.
_OMIT_RE = re.compile(u"(?<![*\\w])\\*(?:[ \\t\u00a0\u2007\u202f\\r\\n]+\\*){1,8}(?![*\\w])")


def normalise(s: str) -> str:
    """Fold whitespace, line-break hyphenation and typography. Nothing else, ever.

    Three traps, each already paid for by a wrong conclusion:

    1. **Line wrapping.** `"on March\\n9, 2020"` made a true quotation return zero hits and very
       nearly inverted a finding. Fixed by collapsing all runs of whitespace.

    2. **Line-break hyphenation in official text.** The raw Federal Register carries `on-\\nline`,
       not `on-line`. A verification script produced a false NOT FOUND on a correct quotation
       because of it.

       🔴 The fix is anchored to an actual line end, and that anchor is the whole point. The naive
       version was a blanket ``s.replace("- ", "-")`` and it silently corrupted the corpus: real
       English contains ``pre- and post-production`` - hyphen, space, same line - which the blanket
       rule welded into ``pre-and post-production``. Four independent reviewers flagged it; checking
       against the actual corpus proved them right. Anchoring to ``\\n`` fixes the first case and
       cannot touch the second.

    3. **Typography.** Smart quotes, en/em dashes, non-breaking spaces. These are rendering, not
       substance.

    4. **The soft hyphen and the zero-width characters.** Invisible by definition, so a
       byte comparison fails while both sides look identical on screen. See the note above
       ``_SOFT_BREAK_RE`` for why the line-end case has to be handled before the character
       is removed, and not after.

    5. **Ligatures** (K099). A PDF's «fi» drawn as one glyph is one character in its text; the
       letters are the same, so they are spelled out. See the note above ``_LIGATURES``.

    6. **The law's ASCII and look-alike typography** (K099b). GPO's backtick-and-apostrophe quotation marks and
       «--», a PDF's doubled curly marks, the hyphens, primes and fraction slash a drafter types plainly. See the
       note above ``_QUOTE_RUNS``.

    7. **A dash before a paragraph** (K136). «is amended—» at a line end, «(1) by striking» on the next: the space
       between a dash and a punctuation mark after it never counts. See the note above ``_DASH_GAP_RE``.
    """
    if not s:
        return ""
    for a, b in _QUOTE_RUNS:            # K099b: before `_TYPOGRAPHY` folds a single curly mark to «'»
        s = s.replace(a, b)
    for a, b in _TYPOGRAPHY:
        s = s.replace(a, b)
    for a, b in _LIGATURES:
        s = s.replace(a, b)
    for a, b in _LOOKALIKES + _GPO_RUNS:
        s = s.replace(a, b)
    s = _PAGE_MARK_RE.sub(" ", s)
    # Trap 4 - the soft hyphen, both together and then alone. Before the whitespace collapse,
    # and before the ASCII-hyphen rule, which cannot see U+00AD at all.
    s = strip_invisibles(s)
    # Trap 2 - ONLY at a physical line end.
    s = re.sub(r"(\w)-[ \t]*\r?\n[ \t]*", r"\1-", s)
    # K136: no space between a dash and a punctuation mark after it (see the note above ``_DASH_GAP_RE``) - before
    # the run fold, so «--» + a line end + «(1)» and «- -» end as one hyphen.
    s = _DASH_GAP_RE.sub("-", s)
    # K099b: GPO's «--» becomes one hyphen only now - AFTER the line-end rule (see the note above ``_QUOTE_RUNS``).
    s = _DASH_RUN_RE.sub("-", s)
    # Trap 1 - line wrapping and double spaces.
    return " ".join(s.split())


def strip_invisibles(s: str) -> str:
    """Remove the characters that render as nothing, and only those.

    Split out of ``normalise`` so the PDF sidecar can use it. The sidecar exists for grep, an
    editor's search and an AI reading the folder - and it was written as raw extractor output,
    so the one artefact in this package whose entire purpose is being findable was the one
    still carrying characters that defeat finding. Measured 2026-08-05: a plain search for
    `application` misses in a soft-hyphenated sidecar.

    It may NOT simply call ``normalise``: that collapses every run of whitespace, and a sidecar
    with no line structure is unreadable to the human who opens it to check. This transform is
    safe on a file kept for reading, because deleting a character that renders as nothing
    cannot change what the page says.

    Line-end first, then the bare character - see the note above ``_SOFT_BREAK_RE``. Reversed,
    the line break survives on its own and `applica<SHY>\\ntion` becomes `applica tion`.
    """
    if not s:
        return ""
    s = _SOFT_BREAK_RE.sub("", s)
    s = _SOFT_RE.sub("", s)
    # K099b: U+2060 WORD JOINER renders as nothing too - uscode.house.gov's pages print it between a heading's full
    # stop and its dash (341 on the publishers' shelf), where no quotation and no hand search carries it.
    for z in ("\u200b", "\u200c", "\u200d", "\ufeff", "\u2060"):
        s = s.replace(z, "")
    return s


def strip_markdown(s: str, keep_tags: bool = False) -> str:
    """Remove formatting a drafter applied *inside* a quotation, plus provenance tags.

    A model bolds a word inside a quoted span for emphasis. That is presentation, and it makes the
    span unfindable in the source. So `**`, `__`, `*`, a code span's backticks and link syntax come off (K099b:
    never GPO's backtick quotation marks - see ``_CODE_SPAN_RE``).

    Then the wrappers. A blockquote line frequently already carries its own quotation marks
    (`> "text"`), so both extractors fire and the wrapped copy fails to match. Symmetric wrappers
    are stripped - and **asymmetric ones too**: a span cut out of a longer sentence keeps only its
    closing guillemet, and that single character was enough to report perfectly good quotations as
    ALTERED across an entire first run.

    ``keep_tags`` keeps the EDITORIAL class (``[sic]``-family) in place - and still strips the
    provenance tags, because a provenance tag is never the source's text by definition. It
    exists for one caller: the checker's second pass over a quotation whose ``[sic]`` may be
    the SOURCE'S own text rather than the drafter's annotation - a court reciting a typo prints
    the ``[sic]`` on the page, and a faithful quotation of that page must keep it to match.
    Stripping everything is still the right default: the common case is the drafter's own
    editorial mark, which is not in any source. The split also lets a faithful source-``[sic]``
    quotation carry a provenance tag beside it without the tag blocking the kept-marks match
    (R78 panel: the all-or-nothing version failed exactly that mix).
    """
    if not s:
        return ""
    # 🔴 THE OMISSION MARKER IS TEXT, NOT FORMATTING - and this is the half of the asymmetry that
    # shipped. `strip_scrape_artifacts` already reasons about it from the CORPUS side and refuses
    # to touch `*` there, because CFR and the Federal Register print `* * *` where text is left
    # out. But `strip_markdown` runs on the QUOTE and did strip it, so a drafter quoting a
    # provision *including* its omission marker had the marker deleted on one side of the
    # comparison and kept on the other.
    #
    # Two details, each of which a simpler version gets wrong:
    #   * the marker requires WHITESPACE between the asterisks. `\\*(\\s*\\*)+` also matches the
    #     `**` of bold, and worse, it matches the `* *` sitting between two bolded words
    #     (`**a** **b**`), which protects a fragment of the formatting and leaves it in the text.
    #   * the span is restored VERBATIM, not rewritten to a canonical `* * *`. A source that
    #     prints four asterisks, or two spaces between them, must still match itself: the corpus
    #     side keeps whatever it has, so the quote side may not normalise.
    held = []

    def _hold(m):
        held.append(m.group(0))
        return "\x00%d\x00" % (len(held) - 1)

    s = _OMIT_RE.sub(_hold, s)
    s = _MD_LINK_RE.sub(r"\1", s)
    s = re.sub(r"\*\*|__|\*", "", s)
    s = _CODE_SPAN_RE.sub(r"\1", s)       # K099b: a backtick comes off only as a code span's delimiter
    s = _PROVENANCE_RE.sub("", s) if keep_tags else _TAG_RE.sub("", s)
    s = re.sub(r"(?m)^\s*>\s?", "", s)
    s = s.strip()
    for _ in range(4):
        t = s.strip()
        if len(t) > 2 and t[0] in '"«“„' and t[-1] in '"»”':
            s = t[1:-1]
        elif len(t) > 2 and t[0] in '"«“„':
            s = t[1:]
        elif len(t) > 2 and t[-1] in '»”':
            s = t[:-1]
        else:
            break
    s = s.strip()
    for i, span in enumerate(held):
        s = s.replace("\x00%d\x00" % i, span)
    return s


def editorial_marks(s: str):
    """ALL marks - editorial and provenance - present in a RAW quotation, as written.

    Returns the matched marks (``["[sic]", "[OPENED]"]``-shaped, whitespace trimmed). Used by
    ``verify.check`` for VISIBILITY: this function only REPORTS what ``strip_markdown`` would
    remove, so an excision is never silent - the AOS measurement behind this is a pipeline that
    cut marks from quotations and logged nothing, and the reader could not tell "matched as
    written" from "matched after surgery".
    """
    return [m.strip() for m in _TAG_RE.findall(s or "")]


def strip_all_marks(s: str) -> str:
    """Remove every ``_TAG_RE`` mark from a SOURCE-side span before a detector reads it.

    Exists for one measured hole (R78 panel, probe-proven on both branches): the source's own
    ``[sic]`` sitting between a quotation's end and the limiting clause blinded ``LIMITER_RE``
    - the tail began with ``[``, no limiter matched, and a silently truncated condition was
    graded VERIFIED with a confident wrong explanation. The detectors ask "does a limiter
    follow"; a bracketed mark between the two is typography of the page, not an answer.
    """
    return _TAG_RE.sub("", s or "")


def source_marks(s: str):
    """Only the EDITORIAL class (``[sic]``-family) - the marks that can be the source's own text.

    This is the gate for the checker's marks-kept second pass, and the narrowness is the fix:
    the first version gated on ALL marks, and the R78 panel showed what that buys - a corpus
    contaminated with a reviewer's ``[OPENED]`` promoted as "matched as the source's own text",
    and a ``[OPENED]`` colliding with the real word *opened* laundering a loud verdict through
    the punctuation branch. A provenance tag is never source text; it must never argue for one.
    """
    return [m.strip() for m in _EDITORIAL_RE.findall(s or "")]


def prepare_quote(s: str, keep_tags: bool = False) -> str:
    """Everything a QUOTATION passes through before it is compared with a source.

    🔴 There is exactly one normaliser in this package and there was still a drift, because the
    drift was never in the normaliser - it was in the COMPOSITION. Measured 2026-08-03 by an
    outside reviewer and reproduced here: `krokai check` reached `verify.check` through
    `extract_quotes`, which strips markdown; `krokai quote` handed the user's raw text straight to
    `verify.check`, which does not. Five of six realistic inputs got two different answers.

    And the answers were not "found" versus "not found", which would at least look like a bug. A
    quotation that stops one clause short of `except as provided in paragraph (k)` came back
    **TRUNCATED_CONDITION** through one entry point and **PUNCTUATION** through the other: the
    markdown residue turned the most dangerous verdict this tool has into a cosmetic one. Rows 1-4
    of that measurement are what a person actually pastes, because they are what a model emits -
    guillemets, bold for emphasis, the provenance tag the brief itself demands, a blockquote
    marker - and `krokai quote` is documented as the first command a new user runs.

    So the fix is not "remember to call `strip_markdown` in the other place too". `check()` calls
    this itself, and no caller can forget. Solving the retyped-function problem left the
    assembled-pipeline problem standing; they are the same defect wearing a different coat.
    """
    return strip_markdown(s or "", keep_tags=keep_tags)


def strip_scrape_artifacts(s: str) -> str:
    """Remove a scraper's leavings from a CORPUS file before indexing it.

    🔴 WHY THIS IS SEPARATE FROM ``strip_markdown``, and why the asymmetry was a real bug.

    ``strip_markdown`` runs on the QUOTE. For a long time the corpus went through ``normalise``
    alone, which does not touch link syntax. That asymmetry is the defect: agency policy manuals
    obtained by scraping carry ``[link](https://…)`` and ``[\\[14\\]](https://…#footnote-14)``
    sitting MID-SENTENCE, and such manuals footnote nearly every proposition. So a genuinely
    verbatim multi-sentence quotation **could not match**, and degraded to a partial verdict.

    It surfaced the right way round: the tool flagged two entries that had just been banked from an
    opened source. The flags were real; the cause was the corpus, not the quotations.

    🔴 Why NOT simply reuse ``strip_markdown`` here: it also strips ``*``, and Federal Register and
    CFR texts use ``* * *`` as the omitted-text marker. Deleting those would silently weld unrelated
    provisions together - a corpus corruption far worse than the false alarm being fixed. So this is
    link syntax only. Letters, digits and order are untouched: same contract as ``normalise``.
    """
    if not s:
        return ""
    if "](" not in s:
        return s            # K190b: every pattern of _SCRAPE_PATTERNS needs a literal «](» (a selftest proves it)
    s = _FOOT_ANCHOR_RE.sub("", s)
    s = _FOOT_NUM_RE.sub("", s)
    s = _SCRAPE_LINK_RE.sub("", s)
    return _MD_LINK_RE.sub(r"\1", s)


# K190b (2026-12-08): the four patterns above, each with a literal «](» in the sequence it must match - so a text with
# no «](» is returned as it came, without four scans of it (6.2 s of a warm 16.9 s build of the 437-file shelf, K190).
# A pattern added to `strip_scrape_artifacts` must be added here; the selftest fails while one there is missing here or
# one here can match without «](».
_SCRAPE_PATTERNS = (_FOOT_ANCHOR_RE, _FOOT_NUM_RE, _SCRAPE_LINK_RE, _MD_LINK_RE)
_NOT_ALNUM_RE = re.compile(r"[\W_]+")
_CAPITAL_SIGMA, _SMALL_SIGMA = chr(0x3A3), chr(0x3C3)


def alnum(s: str) -> str:
    """Letters and digits only, lowercased.

    Used for ONE purpose: telling *"the words are right and the punctuation drifted"* apart from
    *"the words are wrong"*. It never promotes a quotation to VERIFIED - a dropped comma is still a
    defect in a document that gets filed. It just is not fabrication, and the two need separate
    piles or the big pile buries the dangerous one.

    🔴 Known limitation, stated because a reviewer found it: this folding cannot distinguish
    ``no table`` from ``not able``. It is a locator of last resort, never a proof.

    K190b (2026-12-08): the same string as ``"".join(ch.lower() for ch in s if ch.isalnum())``, at C speed. A str
    pattern's ``\\w`` is defined as ``isalnum()`` plus «_» (the `re` docs; CPython tests both with the same Unicode
    tables), so the regex keeps exactly the characters the old test kept; and ``lower()`` of the whole string differs
    from lowering each character alone in one rule only - a capital sigma at the end of a word becomes the final
    «ς» - so the capital sigma is turned into «σ» first, as lowering it alone does. A selftest compares the two over
    every code point and in the sigma's contexts on each Python it runs on (the Unicode tables change with the version).
    """
    return _NOT_ALNUM_RE.sub("", s or "").replace(_CAPITAL_SIGMA, _SMALL_SIGMA).lower()


def dehyph(s: str) -> str:
    """Heal a hyphen used for line justification: ``inadmis-sibility`` -> ``inadmissibility``.

    Applied to BOTH sides of a comparison and never stored as the corpus.

    It also heals ``hyphen + whitespace``, which the strict ``normalise`` deliberately does not.
    That looks contradictory and is not: in prose, ``pre- and post-production`` is real English and
    must survive; in text extracted from a **PDF**, the space after a justification hyphen is the
    extractor's artefact. Measured on a published court reporter, which renders

        ...the social and humane considerations pre- sented in his behalf...

    and a byte-correct quotation of it was reported NOT FOUND.

    This is safe against false positives precisely because it runs on both sides: ``pre- and
    post-production`` becomes ``preand post-production`` in the quotation and in the corpus alike,
    so it still matches itself and nothing else. The error it removes - a false NOT FOUND that sends
    a drafter to "correct" a quotation that was already right - is the more expensive one.
    """
    s = re.sub(r"(\w)-\s+(\w)", r"\1\2", s or "")
    return re.sub(r"(\w)-(\w)", r"\1\2", s)


# 🔴🔴 ONE SPELLING OF "AN ELLIPSIS", FOR EVERY PLACE THAT ASKS THE QUESTION.
#
# Found by the review panel that reviewed the v0.8.3 repair, and confirmed by execution the same
# hour. Three separate places each spelled the ellipsis themselves, and all three spelled it
# `...` or `…` — omitting `. . .`, **the spaced form that legal citation actually prescribes**
# (The Bluebook, rule 5.3: an omission is marked by three periods separated by spaces). Measured
# on the live filing: 80 quotations carry the spaced form.
#
# The consequence was not silence, it was the opposite and worse. A quotation ending `. . .` fell
# past the ellipsis machinery entirely and was reported `TRUNCATED_CONDITION` — "you cut this off
# silently" — which is the exact false accusation against honest practice that v0.8.2 was written
# to remove. So the 0.8.1 defect was still live for the one dialect that matters most, one release
# after being fixed for the two that matter least.
#
# `\.\s?\.\s?\.` and not `\.\s*\.` : at most ONE space between periods. "U.S." cannot match (letters
# sit between the periods) and neither can a sentence boundary followed by an initial ("in 1990. J.
# Smith"), because that has a letter between them too.
ELLIPSIS_RE = re.compile(r"\.\s?\.\s?\.|…")


def ellipsis_parts(q: str, minlen: int = 25):
    """Split a quotation on its ellipses. Cutting with an ellipsis is legitimate citation style,
    not an alteration, so the fragments are checked one at a time; the ellipsis itself is ours and
    appears in no source.

    ``minlen`` is a parameter and not a constant for a measured reason. A fixed floor of 25
    **silently discarded** shorter fragments, and that is worse than it sounds: the discarded piece
    is not merely unverified - the surviving pieces are then checked "in order" ACROSS it, so a
    middle fragment could be absent from the source entirely while the quotation still reads clean.

    The batch checker therefore passes 10 for the ordering test and reports anything under 25 as
    *checked for position only*: short strings match everywhere, so their presence proves little on
    its own, but their POSITION still does.
    """
    parts = [p.strip(" .,;:-—") for p in ELLIPSIS_RE.split(q or "")]
    return [p for p in parts if len(p) >= minlen]


def latin_share(s: str) -> float:
    """Fraction of alphabetic characters that are ASCII letters.

    🔴 The obvious implementation is wrong, and it shipped once. The original test was
    ``[a-zA-Z]{40}`` - forty CONSECUTIVE latin letters - which never occurs in English text because
    words are separated by spaces. The check silently returned "0 quotations" on a file full of
    quotations. The correct signal for *"this is source text in the original language"* is the
    latin **share**, never a run.
    """
    letters = [c for c in (s or "") if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if c.isascii()) / float(len(letters))


def is_mostly_cyrillic(s: str, threshold: float = 0.4) -> bool:
    """True when the span is the drafter's own commentary rather than a source quotation.

    Only meaningful for a project whose working language differs from the language of the law. It is
    a cheap, high-precision filter: a quotation of a US statute is English, so a mostly-Cyrillic span
    inside quotation marks is a gloss, and checking it against a corpus of statutes would produce a
    guaranteed false NOT FOUND.
    """
    letters = [c for c in (s or "") if c.isalpha()]
    if not letters:
        return False
    cyr = sum(1 for c in letters if "Ѐ" <= c <= "ӿ")
    return cyr > len(letters) * threshold
