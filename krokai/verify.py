# -*- coding: utf-8 -*-
"""The checker. One quotation in, one verdict out — the vocabulary is ``verdicts.ORDER``, and the
count is deliberately not written here: two modules carried two different stale counts for a
release while the list held a third (R76).

Reading order for this file: ``check()`` at the bottom is the decision tree; everything above it is
one test each. Every test carries the incident that produced it, because a rule whose reason is
lost gets "simplified" back out six months later by someone who cannot see what it was for.
"""
from __future__ import annotations

import bisect
import difflib
import os
import re
import unicodedata

from .normalize import (normalise, alnum, dehyph, editorial_marks, ellipsis_parts,
                        prepare_quote, source_marks, strip_all_marks, ELLIPSIS_RE, SPACING_ACCENTS,
                        compose_spacing_accents)
from .verdicts import CLEAN
from .readers import printed_span, PRINTED_BETWEEN, MARK_LEAD

__all__ = ["check", "word_diff", "neighbours", "OPERATORS", "copies_check", "left_out"]

# ------------------------------------------------------------------------------------------------
# Words whose loss or substitution inverts a legal sentence.
# ------------------------------------------------------------------------------------------------
OPERATORS = {
    "not", "no", "never", "unless", "except", "only", "may", "shall", "must", "and", "or",
    "any", "all", "before", "after", "without", "solely", "primarily", "less", "more", "least",
    "cannot",
    # Added after a measured miss: a conditional inverts a sentence exactly as "unless" does, and
    # every one of these was absent from the list while "and" was in it.
    "if", "when", "where", "while", "until",
    # Status words. Dropping the prefix is a one-character edit that reverses the holding.
    "unauthorized", "authorized", "ineligible", "eligible", "inadmissible", "admissible",
    "unlawful", "lawful", "undocumented",
}

# Multi-word limiters. `changed` holds single tokens, so these are matched against the JOINED
# changed span instead.
# 🔴 An earlier version listed the two-word entry "shall not" in the single-token set. Tokens are
# compared one at a time, so it could never match anything: dead code that read like a safety net.
# "shall" and "not" each fire on their own, which is what actually protects the sentence.
SCOPING = ["for purposes of", "within the meaning of", "as defined in", "subject to",
           "provided that", "except as", "in the case of", "pursuant to", "under this paragraph",
           "under this section", "other than", "not later than", "no later than"]

# A clause that NARROWS what precedes it. A quotation stopping immediately before one of these has
# kept the words and dropped the rule.
# 🔴 K094 (2026-11-26): «if» was missing - the one condition word a statute uses most. Measured on a
# real filed petition: a quotation cut before «, if the student has completed the equivalent of an
# academic year …» read VERIFIED, while the same cut before «, except that …» was caught. Measured
# before it shipped, on a copy of a law library (four folders, 302 files): 1 613 distinct places
# where a quotation could stop right before «, if» / «; if»; in a seeded sample of 12, all 7 that a
# drafter could end a quotation at drop a real condition («if such legitimation … takes place before
# the child reaches the age of 16», «if otherwise approvable», «if- (1) the alien …»), the other 5
# stop after a dangling «and» or a form label. Bare «if», not NARROWER_RE's «if the / an / a»: 4 of
# those 7 continue «if such», «if each», «if otherwise», «if-». Cost on the filed petition's 67
# clean quotations: 1 new alarm, a quotation whose condition the draft quotes separately right after.
LIMITER_WORDS = (r"but|however|unless|except|provided|notwithstanding|although|though|nor|only|"
                 r"other than|subject to|does not|do not|shall not|may not|cannot|is not|are not|"
                 r"absent|save|to the extent|if")
# 🔴 K182 (2026-12-08): the tail list lacked every condition that is not a conjunction. The Policy Manual's judging
# example «Peer reviewing for a scholarly journal, as evidenced by a request from the journal to the person to do the
# review, accompanied by proof that the review was actually completed» quoted up to «review» read VERIFIED - an
# INVITATION to review laundered into evidence of judging. Measured before it shipped, on 437 law files fetched from
# their publishers: 145 009 unique «, » / «; » boundaries, LIMITER_RE covered 6 201; every candidate's fires sampled
# (12 each) and read - R narrows the quoted rule, F does not, X no drafter ends a quotation there: «accompanied by»
# 32 fires, 11 R / 1 F; «as evidenced by» 44, 12 R; «supported by» 7, 6 R / 1 X; «together with» 36, 7 R / 5 X; «so
# long as» 58 and «as long as» 56, 11 R / 1 X each; «until» 59, 10 R / 1 F / 1 X; «assuming» 13, 9 R / 3 X; «not to
# exceed» 108, 12 R; «with the exception of» 9, 9 R; «excluding» 10, 7 R / 3 X; «solely» 17, 7 R / 1 F / 4 X; «in the
# event» 17, 5 R / 7 X; «no / not later than» 16, 4 R / 8 X; «, and must / shall» 65, 12 R (a requirement conjoined to
# the quoted one); «must not» 11, all X (the modal negations' family: «shall not», «may not» were here). NOT added,
# each read: «along with» 1 R / 4 F, «in addition to» 1 R / 3 F, «as demonstrated by» 5 R / 5 F (a decision's own
# description of a record), «given that» 0 R / 6 F (a reason, not a condition), «in the absence of» / «in the case of»
# (they open the NEXT clause: «X, in the absence of Y, Z»), «upon» 2 R / 10 X, «within», «once», «at least», «without»,
# «providing» (titles), «where / when / while» (K094: half F). On the six filed papers the added words change 0 rows.
# The reading list (`reading._LIMITS`, K047e) keeps reading LIMITER_WORDS only: it searches a whole sentence, where
# «as long as» also measures time and «not to exceed» is the numbers fact's - unmeasured there.
TAIL_LIMITER_WORDS = (r"accompanied (?:by|with)|as evidenced by|supported by|together with|so long as|as long as|"
                      r"until|assuming|not to exceed|with the exception of|excluding|solely|in the event|"
                      r"(?:no|not) later than|and (?:must|shall)|must not")
LIMITER_RE = re.compile(r"^(" + LIMITER_WORDS + "|" + TAIL_LIMITER_WORDS + r")\b", re.I)

# 🔴 K182: a carve-out the source PARENTHESISES - «may perform the medical examination (except for limited exceptions
# …)», «a graduate credential (other than a professional degree)» - was never read: the tail is stripped of « ,;:-»
# (`normalise` folds a dash to «-»), never of «(». On the same shelf 610 unique «(» + a LIMITER_RE word: «other than»
# 140 (7 read: 5 R / 2 X), «except» 59 (5 R / 1 F / 1 X), «unless» 28 (7 R), «but» 37 (4 R / 2 F / 1 X), «only» 43
# (fee tables, R); «if» 258, mostly a form's «(if any)» / «(if applicable)» - 1 R / 6 F. So a two-word parenthesis is
# an aside, never a limiter.
_PAREN_ASIDE = re.compile(r"\(\s*[A-Za-z]+\s+[A-Za-z]+\s*\)")

# 🔴 K361b (2026-12-14): «NOR» + AN AUXILIARY OPENS A PARALLEL NEGATIVE, NOT A LIMIT - WHEN ITS SENTENCE ENDS IN SIGHT.
# `LIMITER_RE` opens a tail with «nor», so a quotation of an AAO finding or a manual sentence stopped before «, nor did
# the petitioner establish …» / «, nor does it require …» read TRUNCATED_CONDITION - a second negative that leaves the
# quoted one true; on real runs every such row read was a separate statement (private record K361 §1). The word alone
# is not safe: in a sample of 40 «nor» places from statutes, regulations and Federal Register rules, 5 were real cuts -
# a penalty range «not less than … nor more than …», a numeric cap that follows the «nor» clause («may not cancel …,
# nor suspend …, of a total of more than …» - read alone, an absolute bar), a proviso some 300 characters on, a trailing
# qualifier that governs both clauses, a definition narrowed by a second exclusion. So a tail is cleared only when
# (1) «nor» is followed by an auxiliary - a clause of its own, inverted («nor shall», «nor does», «nor has» …); (2) the
# sentence ends INSIDE the tail krokai reads (a full stop after two lower-case letters, a digit or a closer, then a
# capital - «sec. 212» and «U.S.» end nothing); (3) no other limiter word stands before that end. Graded before it
# shipped on law text it was not drawn from - AAO decisions, statutes, regulations, Federal Register rules: 0 real cuts
# among the 94 places it clears that were read (every one of three seeded samples). Each R place of the first sample
# stays red: no auxiliary (the range, the cap, the definition, the qualifier) or no sentence end in sight (the
# proviso). Accepted residual, seen only in fragments no drafter ends a quotation at: words both clauses share after
# the «nor» clause («The letters do not claim, nor do they show, that …»). Measured and NOT built: clearing every
# «nor», and clearing «but that» (3 real cuts in 20). The reading list keeps «nor» (`reading._LIMIT_WORDS`).
_NOR_CLAUSE = re.compile(r"nor\s+(?:shall|may|must|will|would|should|can|could|does|do|did|is|are|was|were|has|have|"
                         r"had)\b", re.I)
_SENT_END = re.compile(r"(?:(?<=[a-z]{2})|(?<=[0-9)\]\"'”’]))[.?!](?=\s+[A-Z(\[\"“])")
_ANY_LIMIT = re.compile(r"\b(?:%s|%s)\b" % (LIMITER_WORDS, TAIL_LIMITER_WORDS), re.I)


def _parallel_negative(nxt):
    """K361b: does `nxt` (a tail as `limiter_opens` takes it) open «nor» + an auxiliary whose sentence ends inside `nxt`
    with no other limiter word before that end?"""
    if not _NOR_CLAUSE.match(nxt):
        return False
    end = _SENT_END.search(nxt)
    if not end:
        return False
    return not any(m.group(0).lower() != "nor" for m in _ANY_LIMIT.finditer(nxt[3:end.start()]))


def limiter_opens(nxt):
    """The LIMITER_RE match that opens `nxt` (a tail already stripped of marks and « ,;:-»), or None. A tail that opens
    with «(» is asked about the words inside it, unless the parenthesis is a two-word aside («(if any)»). A parallel
    negative clause (K361b, `_parallel_negative`) opens no limit."""
    m = LIMITER_RE.match(nxt)
    if m:
        return None if _parallel_negative(nxt) else m
    if nxt[:1] != "(" or _PAREN_ASIDE.match(nxt):
        return m
    return LIMITER_RE.match(nxt[1:].lstrip())

# Same idea for what an ellipsis swallows. Not every elision matters; these do.
# 🔴 R76: this list drifted BELOW `LIMITER_RE` — «although/though/nor/absent/save/to the
# extent/does not/do not/is not/are not» narrowed a tail but not a gap (grokbuild), and the
# article variants were half-covered: «if the» matched while «if an applicant» did not
# (lunapro). The condition words now take any of the three articles.
# K094: LIMITER_RE now takes a bare «if» and this list keeps «if the / an / a» ON PURPOSE - a tail is
# asked about the word that OPENS the continuation, a gap is searched ANYWHERE («as if», «even if»,
# «determine if» inside an elided span). The bare word was measured for tails only.
NARROWER_RE = re.compile(
    r"\b(but|however|unless|except|provided|notwithstanding|only|other than|subject to|"
    r"certain|specific|solely|for purposes of|does not include|do not include|shall not|"
    r"may not|although|though|nor|absent|save|to the extent|does not|do not|is not|are not|"
    r"(?:if|where|when)\s+(?:the|an?)\b)", re.I)

# 🔴 Words that REVERSE what follows them. A strict subset of OPERATORS, and the subsetting is the
# fix: "and"/"or"/"any" reverse nothing, and treating them as if they did buried the words that do
# under 254 false alarms in one run.
NEGATION = {"not", "no", "never", "unless", "except", "cannot", "without", "neither", "nor",
            "fails", "failed", "absent"}

# The source is RECITING someone - a commenter, a petitioner, a dissent. The words are real and the
# attribution is false. Advisory only: a well-drafted document may quote a commenter's objection on
# purpose and label it as such, and a blocking verdict there would be a false alarm.
SPEAKER_RE = re.compile(
    r"(Comment:|Commenters?\b|commenters? (stated|said|argued|asserted|suggested|requested|"
    r"expressed|noted|claimed|recommended|opposed)|[Pp]etitioner (contends|argues|stated)|"
    r"[Pp]laintiff (contends|argues|alleges)|dissent(ing)?\b|we reject|overruled by|"
    r"vacated by|superseded by|abrogated by)")
RESPONSE_RE = re.compile(r"(Response:|DHS responds|The (Service|Department) (agrees|disagrees)|"
                         r"We agree|We disagree|responds as follows)")

_STRIP = ".,;:()[]\"'`«»‘’“”"

# Projection used by the alphanumeric-branch boundary check: a token minus everything that is
# not a letter or digit. Distinct from `_STRIP`, which trims token EDGES only.
_ALNUM_ONLY = re.compile(r"[^0-9a-z]+")

# K136: a hyphen that does not stand between two letters or digits is a DASH, and a dash parts two words whether or not
# a space follows it - «In general.-The Secretary» typed closed and «In general.- The Secretary» (the dash ended the
# line on the page) hold the same words. One between two letters («non-immigrant») stays inside its token, as the
# boundary check below forgives it.
_DASH_EDGE_RE = re.compile(r"(?<!\w)-|-(?!\w)")

# 🔴 Cite-token guard. `_STRIP` includes `(` and `)`, so `(b)(16)(i)` reaches `word_diff` as
# `b)(16)(i` — every character is still correct, but the digit rule below would promote it to
# OPERATOR by shape. That is the exact noise the digit rule exists to prevent from swallowing
# real signal. Match on the post-strip form.
#
# 🔴 REGEX MUST REQUIRE INTERNAL `)(` STRUCTURE.  Named by the T58 panel (Codex + Spark 11 +
# Spark 12 + agy 36flash converged). An earlier version `^\(?[a-z]{1,4}\)?(?:\(?[0-9ivxlcdm]
# {1,5}\)?)+$` matched anything of shape "letters + digits", including `v2`, `x64`, `a1`,
# `file1`, `test1`, `covid19`, `sec1` — non-citation labels whose edits are genuine and must
# stay in OPERATOR. Requiring at least one internal `)(` (paren-stripped `x)(y)` or whole
# `(x)(y)`) narrows to real citation shapes: `(a)(1)`, `(b)(16)(i)`, `b)(16)(i`, `b)(16)(ii`.
# Everything Codex named as a false positive fails this regex.
_CITE_TOKEN_RE = re.compile(
    r"^\(?[a-z]{1,4}\)\(?[a-z0-9ivxlcdm]{1,5}(?:\)\(?[a-z0-9ivxlcdm]{1,5})*\)?$",
    re.I,
)

# An extractor drops a footnote INTO the sentence it annotates. Measured on an agency memorandum:
# "...the applicant may [14 See Matter of Blas, 15 I&N Dec. at 628 (...)] need to offset...".
# That is damage to the corpus copy, not a change in the quotation, and it must not read as one.
#
# 🔴 R76 (grokbuild, confirmed by probe): the citation group used to be OPTIONAL, so a BARE
# 1-3 digit insertion matched too — and «within [90] days» with the 90 omitted from the
# quotation was silently excused as a welded footnote, never reaching the digit→OPERATOR rule.
# The group is now mandatory: a bare welded footnote number will surface as OPERATOR, which is
# a loud false alarm about corpus damage — and a loud false alarm beats a silent false green.
FOOTNOTE_RE = re.compile(r"^\d{1,3}\s+(see|id\.?|ibid|supra|cf\.?|infra|accord)\b", re.I)


# ------------------------------------------------------------------------------------------------
def word_diff(quote, src):
    """Word-level difference instead of a similarity percentage.

    🔴 THE 85 % THRESHOLD WAS SELF-DECEPTION, AND IT WAS KILLED BY ARITHMETIC.

    A percentage cannot see negation. A 50-word quotation yields 45 overlapping 6-word shingles;
    inserting ONE word breaks at most 6 of them, so 39/45 = **86.6 %**, which clears an 85 %
    threshold. That is how ``shall`` -> ``shall not`` got filed under "typesetting artefact". All
    four independent reviewers flagged the same threshold, and the arithmetic settled it.

    Shingles now only **locate** a passage. Classification is this function's job.

    Returns `(changed_tokens, operator_hits, alignment_failed)`.

    🔴 The head/tail hole. An earlier version kept only the differences BETWEEN the first and last
    anchor, to ignore the deliberate overhang of the source window. That also hid every change in
    the QUOTATION's own tail - the single most valuable diagnosis this tool produces. All four
    reviewers stated the bug too broadly ("blind to changes at the start"); running the test showed
    the start is caught and only the **tail** is invisible. So: an out-of-span difference is kept
    when it consumes QUOTATION tokens, and dropped only when it is pure source overhang - and since K185 the
    quotation's words outside the anchors are compared with as many source words next to the anchor (the rest of the
    window is overhang).
    """
    a = [w.strip(_STRIP).lower() for w in quote.split()]
    b = [w.strip(_STRIP).lower() for w in src.split()]
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    anchors = [k for k, o in enumerate(ops) if o[0] == "equal" and o[2] - o[1] >= 2]
    if not anchors:
        return ["<did not align>"], [], True
    lo, hi = anchors[0], anchors[-1]

    changed = []
    for k, (tag, i1, i2, j1, j2) in enumerate(ops):
        if tag == "equal" or k < lo or k > hi:
            continue                       # outside the anchors: the edges, compared below
        ins = " ".join(b[j1:j2])
        if i2 == i1 and FOOTNOTE_RE.match(ins):
            continue                       # a footnote welded into the sentence by the extractor
        changed += [w for w in a[i1:i2] + b[j1:j2] if w and any(c.isalnum() for c in w)]

    # 🔴 K185 (2026-12-07): the quotation's EDGES - its words before the first anchor and after the last - are compared
    # with AS MANY source words next to the anchor, never with difflib's alignment of the whole window. `check` hands
    # this function a window that runs ~120 characters before and ~220 after the located passage, and difflib put a
    # changed first or last word in one op with ALL of that overhang: every «and», «or», «not» and section number of the
    # next (or previous) sentences was named as a changed operator word the quotation never held. Measured on 160
    # quotations of a law shelf, each with ONE word changed: the last word replaced read OPERATOR naming such words on
    # 148, a word added at the end 151, the first word replaced 139, a word added at the start 146 (after: 10 / 26 / 22 /
    # 46 - what remains is mostly a word ADDED at an edge, compared with the source word next to it). The mirror was
    # worse and silent: a first word replaced by a COMMON word aligned with that word in the previous sentence and the
    # source's own first word fell into a skipped insert - with «the» it read TYPESETTING (clean) on 71 of 155, and on 27
    # of the 42 whose first word was an operator («No alien shall …» quoted «The alien shall …», the rule reversed);
    # after: clean 0, and 40 of those 42 OPERATOR naming the word (a last operator word replaced by «the»: 6 of 38
    # before, 38 of 38 after). Not «the quotation's words only» at the edges: that lost every true edge change - an edge
    # word is still compared with the source word in its place.
    i_lo, j_lo = ops[lo][1], ops[lo][3]
    i_hi, j_hi = ops[hi][2], ops[hi][4]
    for qa, sb in ((a[:i_lo], b[max(0, j_lo - i_lo):j_lo]), (a[i_hi:], b[j_hi:j_hi + len(a) - i_hi])):
        for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, qa, sb, autojunk=False).get_opcodes():
            if tag != "equal":
                changed += [w for w in qa[i1:i2] + sb[j1:j2] if w and any(c.isalnum() for c in w)]

    hits = {w for w in changed if w in OPERATORS}
    span = " ".join(changed)
    hits |= {p for p in SCOPING if p in span}
    # 🔴 A changed token carrying a digit is a date, a threshold, or a paragraph number. Losing one
    # is never typography: "for the 2021-22 academic year" was once scored a minor difference.
    #
    # 🔴 EXCEPT when a citation-shaped token is IDENTICAL on both sides. The AOS observation was
    # that `(b)(16)(i)` in a span with other changes could end up in `changed` via alignment
    # cascade and get falsely promoted to OPERATOR. Sound guard: exclude a cite-shaped token
    # from OPERATOR only if the SAME token exists on the OTHER side (an alignment artifact,
    # not a real cite change). Codex T58 rejected the earlier blanket guard as a regression —
    # `(b)(16)(i)` → `(b)(16)(ii)` is a real pincite change and MUST stay OPERATOR-severity.
    q_cites = {w for w in a if _CITE_TOKEN_RE.match(w) and any(ch.isdigit() for ch in w)}
    s_cites = {w for w in b if _CITE_TOKEN_RE.match(w) and any(ch.isdigit() for ch in w)}
    identical_cites = q_cites & s_cites
    hits |= {w for w in changed
             if any(ch.isdigit() for ch in w)
             and not (_CITE_TOKEN_RE.match(w) and w in identical_cites)}
    return changed, sorted(hits), False


def _alnum_span(quote_n, path, corpus):
    """Map an alphanumeric-index hit back to the RAW source span that produced it.

    Returns ``(start, end, src)`` — offsets into ``src = corpus.text_of(path)`` — or ``None``.
    Extracted from ``_punctuation_detail`` in R76 because the located span is what lets the
    PUNCTUATION branch ask the questions the exact branch asks: what follows the span (a
    limiter?), what precedes it (a negation?), and whether the words inside it really are the
    same words (``word_diff``), rather than merely the same letters.
    """
    src = corpus.text_of(path)
    a = alnum(quote_n)
    i = alnum(src).find(a)
    if i < 0:
        return None
    # Walk the source, counting alphanumerics, to find the span that produced the match.
    seen, start, end = 0, None, None
    for k, ch in enumerate(src):
        if ch.isalnum():
            if seen == i:
                start = k
            seen += 1
            if seen == i + len(a):
                end = k + 1
                break
    if start is None or end is None:
        return None
    return start, end, src


def _mark(c):
    """One punctuation mark as `_punctuation_detail` names it. K099b: a non-ASCII mark also gets its code point and
    name. A high-reversed quotation mark beside a «"», or a multiplication sign beside an «x», looks like the same mark
    on a screen - and the look-alikes `normalise` leaves alone are exactly the ones this branch still reports."""
    if ord(c) < 128:
        return "`%s`" % c
    return "`%s` (U+%04X %s)" % (c, ord(c), unicodedata.name(c, "unnamed"))


def _punctuation_detail(quote_n, path, corpus):
    """Say WHAT the punctuation difference is.

    A bare "punctuation differs" is technically true and practically useless - the reader still has
    to diff it by hand, so they do not, and the finding is skipped. Measured on the first real run:
    a quotation spanning two bullets of a list in an agency manual, where the source has a `*` list
    marker between them that the drafter silently swallowed. Quoting across list items without
    marking the elision is a real (small) defect, and naming the character is what makes it fixable
    in five seconds.
    """
    span = _alnum_span(quote_n, path, corpus)
    if span is None:
        return ""
    start, end, src = span
    src_span = src[start:end]
    qp = [c for c in quote_n if not c.isalnum() and not c.isspace()]
    sp = [c for c in src_span if not c.isalnum() and not c.isspace()]
    extra = sorted(set(sp) - set(qp))
    missing = sorted(set(qp) - set(sp))
    bits = []
    if extra:
        bits.append("the source also has %s" % " ".join(_mark(c) for c in extra[:6]))
    if missing:
        bits.append("our quotation adds %s" % " ".join(_mark(c) for c in missing[:6]))
    if not bits:
        bits.append("spacing only")
    return "; ".join(bits)


def truncation_anywhere(quote_n, corpus):
    """Ask the truncation question about a quotation that is NOT an exact substring.

    🔴🔴 THE DEFECT THIS EXISTS FOR (measured 2026-08-19, present since the verdict tree was
    written). `truncated_condition` needs an exact hit, so it could only ever run on the
    exact-match branch. Every other route to a green verdict - PUNCTUATION, TYPESETTING, the
    shingle path - returned without ever asking whether the source continues with a limiter.
    That is not a guard on the verdict, it is a guard on one branch, and the difference
    between them is one character:

        the quotation as-is                -> TRUNCATED_CONDITION   loud, correct
        the same + a trailing full stop    -> PUNCTUATION           green
        the same + a line-break hyphen     -> PUNCTUATION           green

    The mechanism is that `alnum` drops ALL punctuation, so the alphanumeric index cannot
    tell "the same words with a comma moved" from "a PREFIX of the words, stopped before the
    proviso" - both are substrings of the same haystack. Ending a quotation with a full stop
    is the ordinary thing a drafter does, so the laundering needed no ill intent and left no
    trace.

    Worse than silence: `_punctuation_detail` then printed «our quotation adds `.`» - a
    precise, confident explanation of the WRONG difference, which is what makes a reader stop
    looking. A vaguer message would have done less damage.

    The repair introduces no new detector and no new class of alarm. It asks the EXISTING
    question on the projections that produced the match: strip the trailing punctuation the
    quoter added, heal a line-break hyphen, and if that lands on an exact span, the original
    guard applies unchanged.
    """
    # 🔴 FOUND BY THE REVIEW PANEL THAT REVIEWED THIS VERY FIX (7 of 13 channels converged,
    # reproduced by execution before it was believed). Stripping trailing punctuation also
    # eats a trailing ELLIPSIS - and an ellipsis is the drafter DISCLOSING the elision. The
    # first version of this helper reported «An applicant must file … the qualifying event…»
    # as TRUNCATED_CONDITION, i.e. it shouted equally loudly at honest citation practice and
    # at silent truncation, which destroys the distinction the verdict exists to draw.
    # A disclosed elision belongs to the ellipsis machinery below, which already asks what was
    # hidden (NARROWER_RE) - so hand it back rather than pre-empting it.
    # 🔴 v0.8.4: was `endswith(("...", "…"))`, which cannot see the Bluebook spaced form `. . .`.
    # Ends-with on a fixed pair of literals is the same class of mistake as the rest of this file:
    # a question about a CONCEPT answered by listing two of its spellings. ELLIPSIS_RE is the one
    # definition; `_TAIL_ELLIPSIS_RE` below anchors it to the end.
    if _TAIL_ELLIPSIS_RE.search(quote_n or ""):
        return None, None, None
    seen = set()
    for cand in (quote_n,
                 quote_n.rstrip(" .,;:!?»”\"'"),
                 dehyph(quote_n),
                 dehyph(quote_n).rstrip(" .,;:!?»”\"'")):
        cand = cand.strip()
        if len(cand) < 25 or cand in seen:
            continue
        seen.add(cand)
        p, limiter, tail = truncated_condition(cand, corpus)
        if p:
            return p, limiter, tail
    return None, None, None


def truncated_condition(quote_n, corpus, restrict_to=None):
    """Does an exactly-matching quotation stop right before the clause that limits it?

    Two independent signals, and **both** are required, because either alone cries wolf:

    1. the quotation does not end at a sentence boundary, and
    2. what follows it in the source opens with a limiter.

    Checked at EVERY occurrence: the same sentence lives in several preambles, and the first hit is
    not necessarily the copy that was quoted.

    ``restrict_to``: when given, only check occurrences in these paths. Used by
    ``tail_elision_hides`` to anchor the search to files where earlier fragments were found,
    preventing a short last fragment from matching in an unrelated statute (AOS R71, v2.8.5).
    """
    q = quote_n.rstrip()
    if q[-1:] in ".?!":
        return None, None, None                # a complete sentence: nothing was cut off
    for path, off in corpus.find_all_pos(quote_n):
        if restrict_to is not None and path not in restrict_to:
            continue
        tail = corpus.after(path, off, len(quote_n))
        if not tail:
            continue
        # 🔴 strip_all_marks BEFORE the limiter question (R78, probe-proven): a source-side
        # «[sic]» between the quotation's end and «, unless …» made the tail start with `[`,
        # LIMITER_RE saw no limiter, and a silent truncation was graded VERIFIED.
        nxt = strip_all_marks(tail).lstrip(" ,;:-")
        m = limiter_opens(nxt)
        if m:
            return path, m.group(0), " ".join(nxt.split()[:26])
    return None, None, None


_TAIL_ELLIPSIS_RE = re.compile(r"(?:%s)\s*[»\"'”)\]]*\s*$" % ELLIPSIS_RE.pattern)


def tail_elision_hides(quote_n, quote_raw, corpus):
    """The elision nobody looks at: the one at the END of the quotation.

    🔴🔴 THE DEFECT, and it is one I introduced myself. Measured 2026-08-19.

    ``Corpus.gaps`` computes ``for k in range(len(parts) - 1)`` - the spans BETWEEN fragments.
    A quotation that ENDS with an ellipsis has elided the TAIL of the sentence, and a tail is
    not between anything, so no gap is ever computed for it and ``NARROWER_RE`` never sees it.
    Worse, ``check`` only enters the ellipsis section when ``len(parts) > 1``, and a quotation
    that merely ends with an ellipsis yields ONE fragment - so it did not reach that machinery
    at all and fell through to PUNCTUATION, green.

    In legal drafting the proviso is at the END of the sentence: "..., provided that",
    "..., unless", "..., except that", "... subject to". The one elision position the
    instrument did not examine is the position where the limiter almost always is.

    Demonstrated with one variable - where the ellipsis sits, same hidden words, same source:

        «An applicant must file … and the Secretary may extend»  -> ELLIPSIS_HIDES   loud
        «An applicant must file …»                              -> PUNCTUATION      GREEN

    🔴 AND THE GREEN ONE EXPLAINED ITSELF WRONGLY: «our quotation adds `.`». That is the R50
    defect verbatim - a confident description of the WRONG difference, which is what stops a
    reader looking. It was reintroduced by the v0.8.2 fix: that fix correctly stopped calling a
    disclosed elision TRUNCATED_CONDITION (the review panel was right), but the comment
    justifying it said the case "belongs to the ellipsis machinery below", and the machinery
    below could not be reached. A claim about control flow that was never executed.

    The repair keeps BOTH findings. A disclosed elision is not silent truncation, so the verdict
    is not TRUNCATED_CONDITION; but what it hides can still narrow the rule, so it is not
    silence either. It is the ELLIPSIS verdict, which exists for exactly this.

    MEASURED ON A REAL FILING before it was believed - 1 118 quotations that end in an ellipsis:
    552 already loud, 539 stay green, and 26 turn loud (2.3% of the population). Read by eye,
    all 26 hide a real carve-out: "employee means an individual..." hiding "but does not mean
    independent contractors"; "No appeal lies from the denial..." hiding "but the applicant
    retains the right to renew"; "Applications that are rejected and returned..." hiding "do
    not retain a filing date".

    The 25-character floor is not a threshold invented for this check. A 27th alarm read
    «(ii) Physicians working in shortage areas ... (I) In general...», whose last fragment is a
    14-character heading that occurs all over the U.S. Code - so the locator matched a different
    statute and reported the continuation of the wrong place. That is the short-fragment problem
    ``ellipsis_parts`` already documents, and 25 is already this codebase's floor for "this
    fragment proves something on its own". Applying it removes exactly that one alarm and no
    other.
    """
    if not (_TAIL_ELLIPSIS_RE.search(quote_n or "")
            or _TAIL_ELLIPSIS_RE.search(quote_raw or "")):
        return None, None, None
    parts = ellipsis_parts(quote_n, 10)
    if not parts:
        return None, None, None
    last = parts[-1]
    # 🔴 AOS R71 (v2.8.5): anchor the search to files where EARLIER fragments were found.
    # Without this, a 25-character last fragment like "the Secretary may" matches in an unrelated
    # statute, the locator finds a limiter in the wrong place, and the verdict is a false
    # ELLIPSIS_HIDES. Proven by probe_d6_false_negative.py (AOS R70) and confirmed by a
    # 12-channel panel: grok420 + agy37flash found the same scenario independently.
    anchor_files = set()
    for p in parts[:-1]:
        if len(p) >= 10:
            for hit_path, _ in corpus.find_all_pos(p, cap=5):
                anchor_files.add(hit_path)
    if len(last) < 25:
        # 🔴 R76 (spark11, confirmed by probe P5): a last fragment of 10-24 characters is KEPT
        # by `ellipsis_parts` (floor 10) yet used to be DECLINED here (floor 25) - so a hidden
        # «, unless …» after a 21-character tail sailed through to ASSEMBLED, green. The R56
        # six-shape enumeration never tried that window. The 25-floor exists because a short
        # fragment matches everywhere; the ANCHOR removes that ambiguity, so a short tail is
        # checked when anchors exist and declined only when there is nothing to anchor to -
        # in which case the whole quotation is one short fragment and comes back NOT_FOUND.
        if not anchor_files:
            return None, None, None
        return truncated_condition(last, corpus, restrict_to=anchor_files)
    return truncated_condition(last, corpus,
                               restrict_to=anchor_files or None)


def tail_short_enough_to_decline(quote_n, quote_raw):
    """True when the last fragment of a tail-ellipsis quotation is under the 25-character floor.

    🔴🔴 SUPERSEDED IN R76 — THE R56 CLAIM «THE DECLINE CANNOT BE REACHED WITH A CLEAN VERDICT»
    WAS WRONG, AND THE ERROR WAS IN THE ENUMERATION, NOT THE REASONING. R56 ran six shapes and
    every one came back loud, so the floor was called belt-over-braces and no disclosure
    shipped. The six shapes never tried a last fragment of 10-24 characters: long enough for
    ``ellipsis_parts`` (floor 10) to KEEP it, short enough for the old tail check (floor 25) to
    DECLINE it. spark11 named that window in R76 and probe P5 confirmed it by execution — a
    21-character tail hiding «, unless …» came back ASSEMBLED, green, unexamined. R56's own
    hedge («a claim about six synthetic shapes, not about filings») was the honest sentence in
    the paragraph.

    The R76 repair changes what this predicate means: ``tail_elision_hides`` now ANCHORS a
    short last fragment to the files where the earlier fragments were found and asks
    ``truncated_condition`` there — the anchor removes the matches-everywhere ambiguity that
    justified the floor. The check declines only when there is nothing to anchor to, i.e. the
    whole quotation is one short fragment, which cannot be located and comes back NOT_FOUND
    (loud). This predicate still answers only «is the tail under the floor», which is now a
    precondition of the decline, not the decline itself; ``suite_r51_tail_elision`` pins the
    new behavior — a sub-25 anchored tail hiding a limiter must come back ELLIPSIS_HIDES.
    """
    if not (_TAIL_ELLIPSIS_RE.search(quote_n or "")
            or _TAIL_ELLIPSIS_RE.search(quote_raw or "")):
        return False
    parts = ellipsis_parts(quote_n, 10)
    return bool(parts) and len(parts[-1]) < 25


# 🔴 K094 (2026-11-26): an opening CONDITION governs what follows it as surely as a negation does,
# and the negation list cannot see one. Measured on a real filed petition: «Subject to clause (ii),
# the Attorney General may … waive» and «In the absence of adverse factors, adjustment will
# ordinarily be granted» both read VERIFIED with the opening clause cut off, while «absent any
# negative factors,» was caught - «absent» is a NEGATION token, «absence» and «subject» are not.
# Only these two openers, because only they were measured: on a copy of a law library (302 files),
# every comma a quotation could start after, seeded samples of 12 read by eye - «In the absence of»
# 12 of 12 real conditions, «Subject to» 7 of 9 where a quotation could start (the rest are rows
# of a visa-category table), while «if» opening a sentence was 5 of 12 (most false ones were a
# comma INSIDE a long condition: «If you are applying as a first preference, ‖ second preference,
# or …»), and «where» / «when» are as often a place or a time as a condition.
# Three limits, each from a measured false alarm (first pass: 6 of 12 for «in the absence of»):
#   * the comma right before the quotation must be the one that CLOSES the condition - no comma
#     between the opener and it (a later comma of the same sentence, a list comma);
#   * the opener starts a clause: after a stop, a comma, a bracket or a quote mark, or capitalised
#     after a run-in heading («(i) National interest waiver Subject to …») - «is subject to review,»
#     is a predicate, not an opening condition;
#   * at most 12 words from the opener to the quotation: every right alarm read sat within 12, the
#     two wrong or unclear ones at 16 and 17.
CONDITION_OPENERS = ("subject to", "in the absence of")
_CONDITION_OPENER_RE = re.compile(r"(?<![A-Za-z0-9])(%s)\b" % "|".join(CONDITION_OPENERS), re.I)
_CLAUSE_START = ",;:([\"'“‘—-"
CONDITION_WINDOW = 12


def _opening_condition(cut):
    """The K094 test on one sentence piece ``cut`` that ends where the quotation begins. Returns
    the governing words («subject to», «in the absence of») or None."""
    tail = cut.rstrip()
    if not tail.endswith(","):
        return None                            # the quotation does not start at a clause boundary
    found = None
    for m in _CONDITION_OPENER_RE.finditer(cut):
        before = cut[:m.start()].rstrip()
        if before and before[-1] not in _CLAUSE_START and not m.group(0)[:1].isupper():
            continue                           # mid-clause: «is subject to review by the Board,»
        clause = cut[m.start():].rstrip()
        if "," in clause[:-1] or len(clause.split()) > CONDITION_WINDOW:
            continue
        found = m.group(0).lower()
    return found


# 🔴 K342b (2026-12-14): «including, but not limited to:» OPENS A LIST - the words after it are one of the things the
# list includes, never what the source denies. Measured on a real EB-1A audit and a filed petition letter (private
# record K342 §2): every «cut before a negation» row this idiom's «not» produced was false. Its words are masked, one
# placeholder per word, so the six-token window stays six tokens: a real negation standing beside the idiom («may not,
# and is not limited to») is still read.
_LIST_OPENER_RE = re.compile(r"(?<![A-Za-z])not\s+(?:necessarily\s+)?limited\s+to(?![A-Za-z])", re.I)

# 🔴 K369 (2026-12-15): A SENTENCE ALSO ENDS BEFORE A FOOTNOTE DIGIT OR A CLOSING QUOTATION MARK. The test below
# asked for the stop as the head's LAST character and split sentences only right after a stop, so «… has not shown that
# it meets this criterion.5 The Director found …» (a decision's footnote digit glued to the period) and «… the Director
# wrote "the evidence does not meet this criterion." The Director did …» (a closing mark) read the previous sentence's
# «not» as governing a new one - every such row of a real EB-1A audit was false (private record K369). Graded by eye on
# law text the rule was not drawn from, before any code: after a closing mark the sentence ended at every place read; a
# glued digit once did not - «do not include the H.R.1 Form … fee», the period of a dotted abbreviation with a bill's
# number after it, the «not» governing what follows. So the digit counts only after a word of three or more lowercase
# letters (it then ended the sentence at every fresh place read), and only before a capital: «H.R.1», «U.S.5», «n.5» (a
# footnote cited inside a citation, «540 n.5 (AAO …»), «No.5», «F.5», «so.5» and a digit before the stop («§ 204.5»,
# «3.5») stay inside the sentence, as before.
_SENTENCE_END_MARK = r"(?:(?<![.A-Za-z])[a-z]{3,}\.\d{1,3}|[.!?]['\"»]{1,2}\d{0,3})"
_HEAD_ENDS_SENTENCE = re.compile(_SENTENCE_END_MARK + r"\s+['\"(\[]?$")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|" + _SENTENCE_END_MARK + r"\s+(?=['\"(\[]?[A-Z])")


def _negation_in_head(quote_n, head):
    """The core of ``leading_cut``, on an already-located head. Returns ``(bad, cut)`` or
    ``(None, None)``. Split out in R76 so the alphanumeric branch can ask the same question
    about the span it located - the detector logic exists once.

    K094: it also answers for an opening CONDITION (``_opening_condition``) - the name stays,
    because every caller asks this one function «does what stands before the quotation govern
    it», and a second function would be a second place to forget."""
    if not head:
        return None, None
    if quote_n[:1].isupper() and (head.rstrip().endswith((".", "!", "?", ":")) or _HEAD_ENDS_SENTENCE.search(head)):
        return None, None                      # our quotation starts a sentence: nothing precedes (K369: «rule.5»)
    cut = _SENTENCE_SPLIT.split(head)[-1]
    masked = _LIST_OPENER_RE.sub(lambda m: " ".join("_" for _w in m.group(0).split()), cut)    # K342b: a list opener
    toks = [w.strip(_STRIP).lower() for w in masked.split()][-6:]
    bad = sorted({w for w in toks if w in NEGATION})
    if bad:
        return ", ".join(bad), " ".join(cut.split())[-140:]
    cond = _opening_condition(cut)
    if cond:
        return cond, " ".join(cut.split())[-140:]
    return None, None


def leading_cut(quote_n, corpus, restrict_to=None):
    """The mirror image. An exact substring can invert its own meaning by starting one word too
    late: the negation stands in FRONT of it, not behind.

    🔴 Two calibrations, both measured. Accepting any operator (including "and" and "or") produced
    **254 hits** - noise, not findings; only a NEGATION reverses what follows it. And it has to be
    NEAR: six tokens, not fourteen, or a "not" at the head of a long clause claims a span it does
    not govern.

    ``restrict_to``: only consider occurrences in these paths - used by ``address.fold`` (R76) to
    ask the question at the CITED file before an anchor-miss repair may upgrade a verdict.
    """
    for path, off in corpus.find_all_pos(quote_n):
        if restrict_to is not None and path not in restrict_to:
            continue
        bad, cut = _negation_in_head(quote_n, corpus.before(path, off, 220))
        if bad:
            return path, bad, cut
    return None, None, None


# 🔴 K342b (2026-12-14): A CUT NO CITATION BINDS IS JUDGED BY ITS PLACES, NOT BY THE FIRST ONE. `truncated_condition` and
# `leading_cut` return the FIRST of up to 40 places where a limiter follows the words or a negation precedes them - the
# right question once the drafter's citation names the file (`address.fold` re-asks it there, R76). With no citation krokai
# can bind, «the first place» is any of them: on a real EB-1A audit (private record K342 §2-§3) phrases standing in a
# great many decisions read «cut» because a few of those decisions use them in a negative finding - every such row false.
# So such a quotation is cut when the file its own line cites cuts it, or - no such file holds the words - when at least
# HALF of its places do. Rejected, measured: «the most favourable place» (one clean place clears) would have cleared a
# filed petition's regulation quoted up to «, but …» - most of its places cut it, and so does the section its line cites.
def cut_by_places(quote, verdict, corpus, homes=()):
    """K342b: `(verdict, path, detail)` when the places clear a TRUNCATED_* verdict of a quotation no citation binds,
    else None - the verdict stands. `homes`: the files the quotation's own line cites (`address._unbound`)."""
    if verdict not in ("TRUNCATED_CONDITION", "TRUNCATED_OPENING"):
        return None
    n = normalise(prepare_quote(quote))
    places = corpus.find_all_pos(n) if n else []
    at = [pl for pl in places if pl[0] in homes]
    if at:
        places = at                            # the line's own source holds the words: it alone decides

    def tail_cut(path, off):
        if n.rstrip()[-1:] in ".?!":
            return False
        tail = corpus.after(path, off, len(n))
        return bool(tail and limiter_opens(strip_all_marks(tail).lstrip(" ,;:-")))

    def head_cut(path, off):
        return bool(_negation_in_head(n, corpus.before(path, off, 220))[0])

    cuts = 0
    for test in (tail_cut, head_cut):
        k = sum(1 for path, off in places if test(path, off))
        if k and (at or 2 * k >= len(places)):
            return None
        cuts = max(cuts, k)
    if not places:
        return None
    p3, who = wrong_speaker(n, corpus)
    if p3:
        return ("WRONG_SPEAKER", p3, "advisory: the span follows «%s» - check that our text says this is not the "
                                     "authority's own position" % who)
    clean = next(path for path, off in places if not tail_cut(path, off) and not head_cut(path, off))
    return ("VERIFIED", clean,
            "no citation beside it binds a source: %s - read the one you quote"
            % ("the file its own line cites holds it whole" if at else
               # the places krokai READ (`find_all_pos` stops at its cap) - never «the places the words stand»
               "of the %d places krokai read the words at, %d cut them and the rest hold them whole"
               % (len(places), cuts)))


def neighbours(quote, corpus, cap=3, window=420):
    """The sentence before and the sentence after a located quotation, in the source's own words.

    Returns `[(path, before, after), ...]`, one entry per occurrence, `cap` at most.

    🔴 WHY THIS IS NOT THE SAME THING AS ``truncated_condition``, WHICH ALREADY EXISTS.
    That function decides, and it decides conservatively: it fires only when the quotation stops
    mid-sentence AND the next words open with one of a listed set of limiters. It is a **detector**,
    so it must not cry wolf, so it is deliberately narrow. This is not a detector. It hands a person
    the two sentences and lets them read - which catches the whole class the detector's word list
    does not contain, at the cost of catching nothing on its own.

    Both are needed and neither replaces the other. Measured in a sister project the day the
    equivalent was built: the very first entry it was pointed at was a regulation quoted up to
    ``...before the decision is rendered``, immediately followed in the source by
    ``, except as provided in paragraphs (b)(16)(ii), (iii), and (iv) of this section``. Reading the
    exceptions showed the conclusion survived - but "the conclusion survives" was a guess until
    somebody opened them, and nothing in the pipeline had ever asked.

    🔴 It is offered for a VERIFIED quotation, which is the counter-intuitive part and the point. A
    flagged quotation already sends you to the source. A verified one is the one you stop looking at.

    Same preparation as `check`, and for the same reason: `krokai quote` calls both with the user's
    raw text, so a difference between them shows up as "the checker found it and the neighbours are
    blank" - which reads as "there is nothing after it" and is the opposite of the truth.

    🔴 Which is exactly what happened when `check` learned the marks-kept second pass and this
    function did not (R78 panel): a source-``[sic]`` quotation verified through the kept pass,
    then neighbours searched the STRIPPED string, found nothing, and printed nothing - for the
    verdict whose whole reason to show neighbours is that nobody re-opens it. Same fallback,
    same gate.
    """
    n = normalise(prepare_quote(quote))
    if not corpus.find_all_pos(n, cap=1) and source_marks(quote):
        n = normalise(prepare_quote(quote, keep_tags=True))
    out = []
    for path, off in corpus.find_all_pos(n, cap=cap):
        head = corpus.before(path, off, window)
        tail = corpus.after(path, off, len(n), window)
        # Last complete sentence before; first complete sentence after. A leading fragment is dropped
        # rather than shown, because half a sentence out of context is how a reader is misled by a
        # tool that was trying to help.
        prev = [s for s in re.split(r"(?<=[.!?;:])\s+", head) if s.strip()]
        nxt = re.split(r"(?<=[.!?])\s+", tail.lstrip(" ,;:-"))
        before = " ".join(prev[-1].split()) if len(prev) > 1 else ""
        after = " ".join(nxt[0].split()) if nxt else ""
        out.append((path, before, after))
    return out


def wrong_speaker(quote_n, corpus):
    """Is the span sitting inside a recital rather than in the source's own voice?

    A rulemaking preamble quotes objections it then rejects. A decision recites the losing party's
    argument. Quoting those as the authority's holding is a real and common error - and it is
    advisory here, not blocking, because quoting a commenter *and saying so* is legitimate.

    🔴 K018c: in a decision whose zones are known (`Corpus.zone_at`), a span inside a dissenting or
    concurring opinion is that opinion's, however far below its heading it stands. The 1 400-character
    window saw only its first lines: on a copy of a real matter's law shelf it reached 50 of the 345
    sentences of the 6 separate opinions in 4 decisions.
    """
    hits = corpus.find_all_pos(quote_n, cap=8)
    zones = [corpus.zone_at(p, o) if hasattr(corpus, "zone_at") else None for p, o in hits]
    # the words of a majority opinion that a dissent quotes back are the majority's (as in `zone_of`)
    own = any(z and z[0] == "opinion" for z in zones)
    for (path, off), z in zip(hits, zones):
        if z and z[0] == "separate" and not own:
            # ... also when the majority prints them with a line-break hyphen the dissent's quotation lacks (Blas:
            # «neces- sity»): the exact search sees only the dissent, the letters-and-digits search both - ask it
            zo = zone_of(quote_n, path, corpus)
            if not (zo and "opinion" in zo["zones"]):
                return path, z[1]
        head = corpus.before(path, off, 1400)
        last_speaker = last_response = None
        for m in SPEAKER_RE.finditer(head):
            # K018c: where the zones are known, the zone - not a nearby «dissent» word - says whose words these
            # are. In the opinions of that shelf every such word was a citation «(Pauley, dissenting)», the panel
            # line or a reference to the dissent: 44 sentences of the majorities flagged for it.
            if z is not None and m.group(0).startswith("dissent"):
                continue
            last_speaker = m.start()
        for m in RESPONSE_RE.finditer(head):
            last_response = m.start()
        if last_speaker is not None and (last_response is None or last_speaker > last_response):
            return path, " ".join(head[last_speaker:last_speaker + 120].split())
    return None, None


# ------------------------------------------------------------------------------------------------
# 🔴 K097 (2026-11-26): A QUOTATION THE DRAFTER SPLIT IN TWO. `check` grades every quotation alone,
# and a filed petition quotes «over whose actions the individual has no control» and, four
# characters later, «if the inaction is acknowledged by that individual or organization …» - one
# sentence of 8 CFR cut at its comma. Alone, the first piece stops before «, if …»
# (TRUNCATED_CONDITION since K094) and the second starts after «no control,» (TRUNCATED_OPENING):
# two loud alarms, each about words the draft quotes right beside it - and a reader who learns that
# these alarms are noise skips the real ones. Measured on a copy of the matter before this was
# built: 2 of the petition's 5 truncation alarms were that one split, at both places it is used,
# and no two of its quotations hold a limiter between them; in the law library's own writing
# (policy manual, precedents and memoranda quoting the statutes and regulations, 16 513 pairs of
# quotations within 2 000 characters) 3 pairs were contiguous splits and 10 pairs left a NARROWING
# word between two quotations of one passage - the omission a softer rule («the same passage,
# nearby») would launder. So the join is STRICT: nothing alphanumeric may stand between the two
# pieces in the source (its own comma, dash or bracket only), and the joined quotation is graded
# again as a whole by the caller, so its outer edges keep every test. This helper decides only
# whether the pieces meet; `run.split_pass` decides which pieces of a draft stand next to each other.
_EDGE_TAIL = re.compile(r"(?:[\s.,;:\-—]|%s)+$" % ELLIPSIS_RE.pattern)
_EDGE_HEAD = re.compile(r"^(?:[\s.,;:\-—]|%s)+" % ELLIPSIS_RE.pattern)
SPLIT_JUNCTION = 12          # characters of the source's own punctuation allowed between two pieces


def _split_pieces(quote):
    """The prepared, normalised quotation and its fragments - or (None, None) when a fragment is too
    short to place (the floor of `ellipsis_parts` would drop it and the join would be asked about
    the wrong edge)."""
    n = normalise(prepare_quote(quote))
    frags = [p for p in (x.strip(" .,;:-—") for x in ELLIPSIS_RE.split(n)) if p]
    if not frags or any(len(p) < 10 for p in frags):
        return None, None
    return n, frags


def split_join(first, second, corpus):
    """K097: does ``second`` continue ``first`` in one source file - its first words standing right
    after ``first``'s last words, with nothing alphanumeric between them? Returns the joined quotation
    (``first`` + the source's own punctuation + ``second``, the inner edges' ellipses and punctuation
    dropped) or None. It grades nothing: the caller hands the joined text to `check`."""
    na, fa = _split_pieces(first)
    nb, fb = _split_pieces(second)
    if not fa or not fb:
        return None
    last, head = fa[-1], fb[0]
    for path, off in corpus.find_all_pos(last):
        tail = corpus.after(path, off, len(last), len(head) + SPLIT_JUNCTION + 4)
        k = 0
        while k < len(tail) and not tail[k].isalnum():
            k += 1
        if k > SPLIT_JUNCTION or not tail[k:].startswith(head):
            continue
        return _EDGE_TAIL.sub("", na) + tail[:k] + _EDGE_HEAD.sub("", nb)
    return None


def elision_verdict(one, parts, offs, corpus, short=()):
    """The verdict once ONE file holds every fragment of an elided quotation, in order: ELLIPSIS_HIDES
    when a gap carries a narrowing word or is too wide to be shortening a phrase, else ASSEMBLED
    with what the gaps hide. Returns ``(verdict, detail)``.

    🔴 One definition for two callers: ``_check_inner`` (the global search) and ``address.fold``,
    which re-asks the question inside the files at the CITED address (K012). Two copies of a
    threshold drift apart; this one moved out of ``_check_inner`` unchanged.
    """
    gaps = corpus.gaps(one, parts, offs)
    material = [g for g in gaps if g and NARROWER_RE.search(g)]
    widest = max([len(g) for g in gaps] or [0])
    if material or widest > 800:
        why = ("the ellipsis hides: «%s»"
               % " ⟂ ".join(g[:160] for g in material[:2]) if material else "")
        if widest > 800:
            why = (why + "; " if why else "") + (
                "%d characters elided - that is not shortening a phrase" % widest)
        return "ELLIPSIS_HIDES", why
    note = ("; %d short fragment(s) checked for position only" % len(short)) if short else ""
    if gaps:
        return "ASSEMBLED", ("hidden: «%s»" % " ⟂ ".join(g[:90] for g in gaps[:2])) + note
    return "ASSEMBLED", note.lstrip("; ")


def _check_inner(quote, corpus, keep_tags=False):
    """Return `(verdict, path_or_None, detail)`.

    The order of the tree is the design. An exact match is tested first and then **immediately
    interrogated for completeness**, because "it is an exact substring" is the answer that hides the
    two most expensive defects. Only after that do the near-miss classifiers run, cheapest first.

    🔴 `prepare_quote` is called HERE rather than trusted to the callers. It used to be applied by
    `extract_quotes` and by `bank`, and simply not applied by `krokai quote` - so the same text got
    different verdicts depending on which door it came through. A rule that every caller must
    remember is a rule that one caller will forget, and this one had.

    ``keep_tags`` is `check()`'s second pass: the ``[sic]`` a court prints on its own page must
    stay in the quotation to match. See the note in `check()` below.
    """
    quote = prepare_quote(quote, keep_tags=keep_tags)
    n = normalise(quote)
    if not n:
        return "NOT_FOUND", None, ""

    # --- exact hit: now prove it is also COMPLETE and IN ITS OWN VOICE ---------------------------
    hit = corpus.find(n)
    if hit:
        p, limiter, tail = truncated_condition(n, corpus)
        if p:
            return "TRUNCATED_CONDITION", p, "the source continues: «%s…»" % tail
        p2, bad, head = leading_cut(n, corpus)
        if p2:
            return ("TRUNCATED_OPENING", p2,
                    "immediately before it in the source: «…%s» (governing words: %s)"
                    % (head, bad))
        p3, who = wrong_speaker(n, corpus)
        if p3:
            return ("WRONG_SPEAKER", p3,
                    "advisory: the span follows «%s» - check that our text says this is "
                    "not the authority's own position" % who)
        return "VERIFIED", hit, ""

    # --- ellipsis quotation ----------------------------------------------------------------------
    parts = ellipsis_parts(n, 10)
    short = [p for p in parts if len(p) < 25]
    # 🔴🔴 R51. Stands BEFORE the `len(parts) > 1` gate on purpose, because the case it exists for
    # is the case that gate excludes: a quotation ending in an ellipsis has ONE fragment. It also
    # covers a MULTI-fragment quotation that ends in an ellipsis, whose tail no gap reaches either.
    tp, _tlim, ttail = tail_elision_hides(n, quote, corpus)
    if tp:
        return "ELLIPSIS_HIDES", tp, ("the elision at the END hides: «%s…»"
                                      % " ".join(ttail.split())[:200])
    # 🔴 K030 (2026-11-25): ONE fragment enters too - when nothing stands on the other side of the
    # ellipsis. Measured on a copy of a real matter against the sister project's own checker: three
    # verbatim quotations of a filed petition, cut at ONE edge («...for purposes of the 180-day
    # counting period, ...», «Where consular processing is available to an alien...»), came back
    # ALTERED with an EMPTY detail; without the ellipsis both checkers said VERIFIED. With the gate at
    # `len(parts) > 1` such a quotation fell through to «opening present, whole absent» below, which
    # read our own ellipsis as a changed tail. The sister checker had moved its gate to «one
    # fragment or more» after krokai was extracted from it - one rule, two implementations, drifted.
    # Two limits keep the repair from becoming a pass nobody checked:
    #   * a short piece on the other side ("Not ... shall be admitted") is dropped by the floor of
    #     `ellipsis_parts`, so such a quotation stays OUT of this path (`pieces`);
    #   * the fragment is interrogated like an exact quotation: an UNMARKED end gets the limiter test
    #     (a marked end already had R51's above), and the front gets the negation test - «...may be
    #     admitted» hiding «no alien» is a truncated opening whether or not an ellipsis announces it;
    #   * a marked end whose fragment is under the tail check's floor was NOT examined by R51's test
    #     (`tail_short_enough_to_decline`), and no clean verdict may stand over a declined tail
    #     (the r56 pin, R76 probe P5) - such a quotation keeps its old, loud path.
    pieces = [x for x in (y.strip(" .,;:-—") for y in ELLIPSIS_RE.split(n)) if x]
    edge_only = (len(parts) == 1 and len(pieces) == 1 and bool(ELLIPSIS_RE.search(n))
                 and not (_TAIL_ELLIPSIS_RE.search(n) and tail_short_enough_to_decline(n, quote)))
    if (ELLIPSIS_RE.search(n) or ELLIPSIS_RE.search(quote or "")) and (len(parts) > 1 or edge_only):
        one, offs = corpus.all_in_order(parts)
        if one:
            if edge_only:
                if not _TAIL_ELLIPSIS_RE.search(n):
                    p, _limiter, tail = truncated_condition(parts[0], corpus)
                    if p:
                        return "TRUNCATED_CONDITION", p, "the source continues: «%s…»" % tail
                p2, bad, head = leading_cut(parts[0], corpus)
                if p2:
                    return ("TRUNCATED_OPENING", p2,
                            "immediately before it in the source: «…%s» (governing words: %s)"
                            % (head, bad))
            v, why = elision_verdict(one, parts, offs, corpus, short)
            return v, one, why
        hits = [corpus.find(p) for p in parts]
        if all(hits):
            return "SPLICED", hits[0], "the fragments exist, but no one document holds them in order"
        if any(hits):
            miss = [i + 1 for i, h in enumerate(hits) if not h]
            return "ALTERED", next(h for h in hits if h), (
                "fragment(s) %s of %d not present verbatim" % (", ".join(map(str, miss)), len(parts)))

    # --- the SOURCE is line-broken, our quotation is fine -----------------------------------------
    # A line-break hyphen in the source ("inadmis-\nsibility") makes a perfect quotation fail. That
    # is damage to the corpus copy; calling it "fix before filing" would be a false alarm.
    #
    # 🔴 This runs BEFORE the punctuation test, and the order is deliberate. Folding hyphens is a
    # strict subset of what the alphanumeric index forgives, so a hyphen-only difference matches
    # both - and if the looser test runs first it wins, and the user is told "punctuation drifted"
    # (your problem) instead of "the source is line-broken" (the corpus's problem). Same evidence,
    # opposite instruction. Narrower diagnosis first.
    hh = corpus.find_hyph(dehyph(n))
    if hh:
        # 🔴 Guard first, THEN diagnose. A word broken across a line is the corpus copy's
        # problem; a clause cut off before its proviso is ours, and ours outranks.
        tp, _lim, ttail = truncation_anywhere(n, corpus)
        if tp:
            return "TRUNCATED_CONDITION", tp, "the source continues: «%s…»" % ttail
        return "TYPESETTING", hh, "word broken across a line in the source"

    # --- same words, drifted punctuation ----------------------------------------------------------
    # 🔴 AOS R66-D4 (panel 5/11 HIGH): an ellipsis quotation must NOT enter this branch.
    # `alnum()` strips ALL punctuation including the ellipsis, so "A ... B" becomes "AB" and
    # falsely matches as PUNCTUATION — a green verdict on a quotation that silently skipped text.
    a = alnum(n)
    if len(a) >= 30 and not ELLIPSIS_RE.search(n):
        hit = corpus.find_alnum(a)
        if hit:
            # 🔴 See truncation_anywhere(). The alphanumeric index cannot distinguish a
            # punctuation drift from a PREFIX that stops before the limiting clause, so the
            # truncation question must be asked before this branch may call itself green.
            tp, _lim, ttail = truncation_anywhere(n, corpus)
            if tp:
                return "TRUNCATED_CONDITION", tp, "the source continues: «%s…»" % ttail
            # 🔴 R76 (probes P3/P4/P7): `truncation_anywhere` needs one of its four projections
            # to be an EXACT substring, so an INTERNAL punctuation drift defeated it - and this
            # branch also never asked about a leading negation or about word boundaries. Three
            # measured launderings through one door: drift+truncation -> green; a cut leading
            # «no» + drift -> green; «no table» quoted from «not able» -> green «spacing only».
            # The located span lets the branch ask the exact branch's questions at the exact
            # branch's cost. First occurrence only - the same limitation `_punctuation_detail`
            # always had.
            span = _alnum_span(n, hit, corpus)
            if span:
                start, end, src = span
                # Same strip_all_marks guard as truncated_condition - this is the second of the
                # two call sites that ask "does a limiter follow", and the R78 probe reddened
                # both (the branch-counting lesson: a guard on one branch of two is half a guard).
                nxt = strip_all_marks(src[end:end + 220]).lstrip(" ,;:-")
                m = limiter_opens(nxt)
                if m:
                    return ("TRUNCATED_CONDITION", hit,
                            "the source continues: «%s…»" % " ".join(nxt.split()[:26]))
                bad, cut = _negation_in_head(n, src[max(0, start - 220):start])
                if bad:
                    return ("TRUNCATED_OPENING", hit,
                            "immediately before it in the source: «…%s» (governing words: %s)"
                            % (cut, bad))
                # Word-BOUNDARY check, not a word check: the span's letters equal the
                # quotation's by construction, so the only real question is whether the
                # SPACES moved. Intra-token punctuation («non-immigrant» vs «nonimmigrant»)
                # is forgiven - both project to one token - or the common style variant
                # would come back as a loud false alarm.
                # K136: a dash is a word boundary on both sides (`_DASH_EDGE_RE`).
                qtoks = [t for t in (_ALNUM_ONLY.sub("", w.lower()) for w in _DASH_EDGE_RE.sub(" ", n).split()) if t]
                stoks = [t for t in (_ALNUM_ONLY.sub("", w.lower())
                                     for w in _DASH_EDGE_RE.sub(" ", src[start:end]).split()) if t]
                if qtoks != stoks:
                    changed, hitwords, unaligned = word_diff(n, src[start:end])
                    if not unaligned:
                        if hitwords:
                            return "OPERATOR", hit, ", ".join(hitwords)
                        if changed:
                            return ("ALTERED", hit,
                                    "same letters, different word boundaries: %s"
                                    % ", ".join(sorted(set(changed))[:8]))
            return "PUNCTUATION", hit, _punctuation_detail(n, hit, corpus)

    # --- every sentence verbatim, but not adjacent -------------------------------------------------
    sents = [x.strip() for x in re.split(r"(?<=[.;:])\s+(?=[A-Z(])", n)]
    sents = [x for x in sents if len(x) >= 40]
    if len(sents) >= 2:
        where = [corpus.find(s) or corpus.find_alnum(alnum(s)) for s in sents]
        if all(where):
            # 🔴 R76 (codex + goog37flash, confirmed by probe P10): SCATTERED's meaning says
            # «not adjacent in the source», singular - but nothing required one source. Two
            # sentences from two DIFFERENT files read as an intra-document rearrangement when
            # they are a cross-document splice, which is SPLICED's own definition.
            if len(set(where)) > 1:
                return ("SPLICED", where[0],
                        "each sentence is verbatim in a DIFFERENT document: %s"
                        % ", ".join(sorted({os.path.basename(w) for w in where})))
            return "SCATTERED", where[0], ""

    # --- the opening is present and the whole is not => the TAIL was changed -----------------------
    #
    # 🔴 IMPROVEMENT OVER THE ORIGINAL. The original returned ALTERED here and stopped, and ALTERED
    # is true but nearly useless: "something after the halfway mark differs". If the thing that
    # differs is `not`, the reader needs to be told *that*, not sent to diff it by hand. So the
    # word-level comparison runs at the anchor and upgrades the verdict when a load-bearing word was
    # touched. Caught by the self-test: an inserted negation was being reported as ALTERED.
    words = n.split()
    half = " ".join(words[: max(6, len(words) // 2)])
    if len(half) >= 30:
        hit, hpos = corpus.find_pos(half)
        if not hit:
            hit = corpus.find_alnum(alnum(half))
            hpos = -1
        if hit:
            if hpos >= 0:
                changed, hitwords, unaligned = word_diff(
                    n, corpus.window(hit, hpos, len(n)))
                if hitwords and not unaligned:
                    return "OPERATOR", hit, ", ".join(hitwords)
            return "ALTERED", hit, ""

    # --- locate by shingles, then CLASSIFY by word diff --------------------------------------------
    if len(words) >= 12:
        sh = [" ".join(words[i:i + 6]) for i in range(len(words) - 5)]
        step = max(1, len(sh) // 9)
        sample = sh[::step][:9]
        hits = [corpus.find_pos(s) for s in sample]
        frac = sum(1 for p, _ in hits if p) / float(len(sample))
        if not frac:
            frac = sum(1 for s in sample if corpus.find_alnum(alnum(s))) / float(len(sample))
        anchor = next(((p, o) for p, o in hits if p), (None, -1))
        if frac >= 0.5 and anchor[0]:
            changed, hitwords, unaligned = word_diff(
                n, corpus.window(anchor[0], anchor[1], len(n)))
            if unaligned:
                # 🔴 An earlier version returned PARTIAL here, which reads as "mostly fine". It is
                # the opposite: half the shingles are present and the words will not line up at all.
                return "PARTIAL", anchor[0], "did not align - read it with your own eyes"
            if hitwords:
                return "OPERATOR", anchor[0], ", ".join(hitwords)
            if not changed:
                # The last route by which a green verdict can be issued without the
                # truncation question. Expected to fire rarely - reaching here means no
                # exact, alnum or dehyph span matched, so truncation_anywhere usually finds
                # nothing. It is here so the rule reads "no green without the guard", with no
                # exception a future reader has to rediscover the hard way.
                tp, _lim, ttail = truncation_anywhere(n, corpus)
                if tp:
                    return "TRUNCATED_CONDITION", tp, "the source continues: «%s…»" % ttail
                return "TYPESETTING", anchor[0], ""
            return "PARTIAL", anchor[0], ", ".join(sorted(set(changed))[:8])
        if frac >= 0.5:
            return "PARTIAL", None, ""

    # 🔴 AOS R66-O4: large shingle search BEFORE declaring NOT_FOUND. A long quotation whose
    # full text is absent may still have 8-16 word chunks present verbatim — an outdated edition
    # of a regulation, a corpus gap, or a silent splice without ellipsis. Declaring NOT_FOUND —
    # this tool's fabrication signal — without checking costs a public accusation that may be
    # wrong. Five of eight NOT_FOUND entries in the sister project were later found to be
    # "source not downloaded", not fabrications.
    hits = _fragment_hits(n, corpus)
    if hits:
        hosts = sorted({p for _, p in hits})
        return "FRAGMENTS", hits[0][1], (
            "%d large shingle(s) (>=%d words) found in the corpus, full quotation not. "
            "Documents with fragments: %d. Read the six causes of a false NOT_FOUND before "
            "concluding fabrication; found: %s"
            % (len(hits), 8, len(hosts),
               " | ".join("'%s'" % s[:80].replace("\n", " ")
                          for s, _ in hits[:3])))

    return "NOT_FOUND", None, ""


def _fragment_hits(text, corpus, min_words=8, min_chars=40, max_hits=5):
    """Large shingles that exist verbatim in the corpus, searched before NOT_FOUND.

    Sizes 16, 12, 10, 8 — largest first. A 16-word hit covers several 8-word windows, so
    ``used_ranges`` prevents double counting. ``max_hits=5`` caps the report: five places
    already show whether the quotation is fragmentary or absent.
    """
    if not text:
        return []
    words = text.split()
    if len(words) < min_words:
        return []
    hits = []
    used_ranges = []
    for size in (16, 12, 10, min_words):
        if size < min_words:
            continue
        for i in range(len(words) - size + 1):
            j = i + size
            if any(a < j and i < b for a, b in used_ranges):
                continue
            shingle = " ".join(words[i:j])
            if len(shingle) < min_chars:
                continue
            p = corpus.find(shingle) or corpus.find_alnum(alnum(shingle))
            if p:
                hits.append((shingle, p))
                used_ranges.append((i, j))
                if len(hits) >= max_hits:
                    return hits
    return hits


_FN_KIND = {"pdf": "a small raised number on the page", "markup": "a footnote reference in the page's markup",
            "gpo": "GPO's footnote notation", "sup": "a superscript digit",
            "bracket": "the file numbers its footnotes that way"}
FOOTNOTE_STYLE = ("legal style leaves a footnote reference out of a quotation without an ellipsis and adds «(footnote "
                  "omitted)» after the citation (the Indigo Book R8.3.6)")


def _carried_refs_out(quote, corpus, view, hint):
    """K099c: `(quotation, digits)` - the quotation with the footnote references it CARRIES taken out, each only where the
    page proves a reference at that very place: the quotation's letters and digits must stand in a file of the footnote
    view exactly as the page prints them, the reference's digits included - «responsibilities[1] that» as a browser
    copies the live Policy Manual, «Act.2 Nothing» copied from a `<sup>2</sup>`, «statute. 3 We». None otherwise: a
    changed number («\\57\\» where the page prints «\\56\\», measured on a GPO rule) never matches, and a digit no page
    proves is never touched. `hint`: the file the first reading named, asked first."""
    gone_by = getattr(view, "footnotes", {})
    qn = normalise(prepare_quote(quote))
    needle = alnum(qn)
    apos = [i for i, ch in enumerate(qn) if ch.isalnum()]
    if len(needle) < 20 or len(apos) != len(needle) or ELLIPSIS_RE.search(qn):
        return None
    cands = [hint] if hint in gone_by else []
    i = corpus.ajoined.find(needle)
    while i >= 0 and len(cands) < 6:
        p = corpus.paths[bisect.bisect_right(corpus.astarts, i) - 1]
        if p in gone_by and p not in cands:
            cands.append(p)
        i = corpus.ajoined.find(needle, i + 1)
    from .corpus import strip_refs
    for p in cands:
        lo, hi = corpus.aspan(p)
        s = corpus.ajoined.find(needle, lo, hi)
        if s < 0:
            continue
        s -= lo
        cuts, cum = [], 0
        for g in gone_by[p]:
            o = g["aat"] + cum                              # the reference's first digit in the file's own letters
            cum += g["n"]
            if not g["n"] or o < s or o + g["n"] > s + len(needle):
                continue
            a, b = apos[o - s], apos[o - s + g["n"] - 1] + 1
            if not "".join(ch for ch in qn[a:b] if ch.isalnum()).isdigit():
                continue
            if 0 < a and b < len(qn) and (qn[a - 1], qn[b]) in (("[", "]"), (chr(92), chr(92))):
                a, b = a - 1, b + 1
            cuts.append((a, b, g["digits"], g["kind"]))
        if cuts:
            return strip_refs(qn, cuts)[0], [c[2] for c in cuts]
    return None


def _refs_inside(quote, where, view):
    """K099c: the references the footnote view took out of `where` strictly INSIDE an occurrence of the quotation's
    words - one before the first word or after the last is not part of the quotation."""
    gone = getattr(view, "footnotes", {}).get(where) or []
    for s, e in _occurrences(quote, where, view):
        inside = [g for g in gone if s < g["aat"] < e]
        if inside:
            return inside
    return []


def _footnote_detail(inside, mine):
    """K099c: the PUNCTUATION detail - each reference, the words before it and what proves it, and the convention."""
    named = "; ".join("«%s» after «%s» (%s)" % (g["digits"], g["before"], _FN_KIND.get(g["kind"], g["kind"]))
                      for g in inside[:4]) + (" and %d more" % (len(inside) - 4) if len(inside) > 4 else "")
    if mine:
        return ("our quotation carries the footnote reference%s %s where the page prints %s, as a copy from the page "
                "gives it - the source prints %s as a footnote reference, not as the passage's words: %s; %s"
                % ("s" if len(mine) > 1 else "", ", ".join("«%s»" % d for d in mine),
                   "them" if len(mine) > 1 else "it", "them" if len(mine) > 1 else "it", named, FOOTNOTE_STYLE))
    return ("the source prints a footnote reference inside the quoted words and our quotation leaves it out: %s; %s"
            % (named, FOOTNOTE_STYLE))


def check(quote, corpus, *a, **kw):
    """`_check_inner`, plus the two questions the text comparison cannot ask: did an editorial
    mark belong to the source, and is the file it found still the edition in force?

    🔴 This wraps rather than edits the comparison on purpose. The words really ARE in that file -
    that part of the answer is correct and must not be thrown away - and the superseded fact lives
    in the law register, which is not the corpus's business to parse. Wrapping keeps one place where
    the text question is answered and one place where the edition question is.

    It is applied HERE and not in the report, because a check that runs outside the path it protects
    is decorative: the hooks and the reviewer-answer audit call `check()` directly and would
    otherwise keep grading superseded law as clean.

    🔴 THE ``[sic]`` THAT IS THE SOURCE'S OWN TEXT (R78, probe-proven). ``strip_markdown`` cuts
    the editorial marks from the quotation because the common case is the drafter's annotation,
    which is in no source. But a court reciting a government typo prints ``[sic]`` on its own
    page, and a FAITHFUL quotation of that page came back PARTIAL - the tool punished exactly
    the practice it exists to protect. So: when EDITORIAL-class marks were present and the
    stripped comparison is not clean, one more pass runs with those marks kept. A quotation
    that OMITS the source's ``[sic]`` has no marks to keep, retries nothing, and stays loud -
    cutting a character of the source is still a report-worthy difference.

    🔴 THREE CONSTRAINTS ON THE SECOND PASS, each one a refuted laundering (R78 panel,
    probe-proven before repair):
      * gate on ``source_marks`` (the ``[sic]`` family), never on provenance tags - a
        ``[OPENED]`` colliding with the real word *opened* laundered a missing-word PARTIAL
        into a green PUNCTUATION whose note then claimed the tag was "the source's own text";
      * the win set is the EXACT-ANCHORED verdicts only (VERIFIED, WRONG_SPEAKER, and the two
        truncations) - a promotion through the forgiving alnum branch is what made that
        laundering possible, and a truncation found by the kept pass is the sharper diagnosis,
        not a defeat (a source-``[sic]`` quotation cut before its proviso must say
        TRUNCATED_CONDITION, not the stripping artifact PARTIAL);
      * the kept pass may land in a DIFFERENT file than the first (nothing constrains ``w2``):
        which file the citation *names* is the address layer's question, not this function's.

    🔴 AND NO EXCISION IS SILENT. Whatever branch decided the verdict, if marks were stripped on
    the way in, the detail says so - here, once, above ALL of `_check_inner`'s returns, because a
    note added on one branch of twenty is the R50 defect by construction.
    """
    verdict, where, detail = _check_inner(quote, corpus, *a, **kw)
    marks = editorial_marks(quote)
    kept = source_marks(quote)
    if kept and verdict not in CLEAN:
        v2, w2, d2 = _check_inner(quote, corpus, keep_tags=True)
        if v2 in ("VERIFIED", "WRONG_SPEAKER", "TRUNCATED_CONDITION", "TRUNCATED_OPENING"):
            verdict, where = v2, w2
            detail = ((d2 + " - " if d2 else "")
                      + "%s matched as the source's own text (kept, not stripped)"
                      % ", ".join(kept[:4]))
            # Provenance tags were still stripped on the winning pass; only they get the note.
            marks = [m for m in marks if m not in kept]
    # 🔴 K135: A QUOTATION PASTED FROM A PDF VIEWER CARRIES THE PDF'S DETACHED ACCENT. A Federal Register PDF prints «é»
    # as «e» plus an accent glyph of its own, and PDFium (Chrome's and Edge's viewer) copies «fiance´(e)» exactly as
    # pypdf and PyMuPDF read it. `readers` now joins such an accent to its letter where the page's geometry proves it, so
    # the corpus reads «fiancé(e)» - and a pasted «fiance´(e)», which matched the old text verbatim, would differ in a
    # letter. It gets a second reading with the accent composed; the win set is the clean verdicts and the two
    # truncations, a VERIFIED becomes PUNCTUATION (the quotation's own text still carries a stray mark the page does not
    # print), and the detail names the mark. Never a first reading: «´» typed as an apostrophe («employee´s») composes
    # into «employeés», so it is asked only of a quotation the first reading did not find clean.
    if verdict not in CLEAN:
        q2 = compose_spacing_accents(quote)
        if q2 != quote:
            v2, w2, d2 = _check_inner(q2, corpus, *a, **kw)
            if v2 in CLEAN or v2 in ("TRUNCATED_CONDITION", "TRUNCATED_OPENING"):
                mk = next(c for i, c in enumerate(quote) if ord(c) in SPACING_ACCENTS
                          and (quote[i - 1:i].isalpha() or quote[i + 1:i + 2].isalpha()))
                verdict, where = ("PUNCTUATION" if v2 == "VERIFIED" else v2), w2
                detail = ("our quotation writes the accent as a mark of its own («%s» U+%04X %s, as a PDF viewer "
                          "copies a Federal Register PDF) where the source prints the accented letter"
                          % (mk, ord(mk), unicodedata.name(mk, "")) + (" - " + d2 if d2 else ""))
    # 🔴 K099c: A FOOTNOTE REFERENCE THE PAGE PRINTS INSIDE THE QUOTED WORDS. A decision's PDF prints «statute.3 We» with
    # the «3» small and raised, a Policy Manual page `<sup>[1]</sup>`, a GPO text «\1\»; the drafter leaves it out, as
    # legal style does, and the first reading saw a missing digit - OPERATOR («the rule may be inverted») or SCATTERED in
    # about 98 % of sampled places. A second reading asks the corpus's footnote view (`Corpus.footnote_view`: only the
    # references a page PROVES by typography or markup are taken out - never a digit by its shape, R76's «within [90]
    # days» and the publishers' 5 326 unraised «RULES2» stay text). Then, for a quotation that CARRIES a reference spaced
    # otherwise than the reader prints it - a browser copies the live Policy Manual as «responsibilities[1] that» - once
    # more with the references it carries taken out, each only at the very place the page proves one (`_carried_refs_out`:
    # a tie by number alone forgave «\57\» typed where a GPO rule prints «\56\»). The win set is the clean verdicts and
    # the two truncations, VERIFIED becomes PUNCTUATION (listed, never silent), the detail names every reference; the
    # first reading is untouched, so a quotation pasted as the reader prints the reference reads as before.
    if verdict not in CLEAN:
        fv = getattr(corpus, "footnote_view", None)
        view = fv() if fv else None
        if view is not None:
            tries = [(quote, [])]
            carried = _carried_refs_out(quote, corpus, view, where)
            if carried:
                tries.append(carried)
            for q, mine in tries:
                v2, w2, d2 = _check_inner(q, view, *a, **kw)
                if not w2 or not (v2 in CLEAN or v2 in ("TRUNCATED_CONDITION", "TRUNCATED_OPENING")):
                    continue
                inside = _refs_inside(q, w2, view)
                if not inside:
                    continue
                verdict, where = ("PUNCTUATION" if v2 == "VERIFIED" else v2), w2
                detail = _footnote_detail(inside, mine) + (" - " + d2 if d2 else "")
                break
    if marks:
        detail = ((detail + "; " if detail else "")
                  + "editorial/provenance mark(s) stripped before comparison: %s"
                  % ", ".join(marks[:4]))
    if where and verdict in CLEAN and getattr(corpus, "is_superseded", None) \
            and corpus.is_superseded(where):
        # 🔴 K028: the first hit is the OLD edition whenever its name sorts first, and most of a
        # revised provision is unchanged. Ask the whole question again with the superseded files
        # blanked: clean there means the quotation IS the current law (see Corpus.current_view).
        now = ""
        view = corpus.current_view() if hasattr(corpus, "current_view") else corpus
        if view is not corpus:
            v2, w2, d2 = check(quote, view, *a, **kw)
            if v2 in CLEAN and w2:
                return v2, w2, d2
            now = (" In the current edition it is %s%s." % (v2, " (%s)" % d2[:160] if d2 else ""))
        extra = ("the words are in `%s`, which the law register marks as SUPERSEDED by a newer "
                 "edition of the same provision. This is not an accusation - the quotation was "
                 "correct when it was taken. Decide whether the filing should cite the edition in "
                 "force at the time or the current text, and see the revision report.%s"
                 % (os.path.basename(where), now))
        return "SUPERSEDED_EDITION", where, (detail + " - " if detail else "") + extra
    return verdict, where, detail


def left_out(quote, corpus, skip=()):
    """K091b: ``[(path, why), ...]`` - the files the corpus LEFT OUT as our own writing (see
    `Corpus.left_out_view`) whose text holds this quotation CLEANLY, the file `check` names first, then
    every other one holding the same letters and digits; ``[]`` when none does.

    Asked by the caller only of a quotation the corpus does NOT grade clean, and it never changes that
    verdict: a left-out file is not a source - a summary, our notes or a model's text there is exactly
    what must never verify a quotation - until the user keeps it (`keep_sources`). What changes is that
    the drafter is told where the words are, instead of a silent «not found» that sends them hunting for
    a fabrication that is not one. The question goes through `check` itself, so the left-out files are
    read by the same ladder as the corpus (normalisation, hyphens, ellipses), never by a weaker test.
    """
    view = getattr(corpus, "left_out_view", None)
    side = view(skip) if view else None
    if side is None or not side.paths:
        return []
    verdict, where, _d = check(quote, side)
    if verdict not in CLEAN or not where:
        return []
    paths, needle = [where], alnum(normalise(prepare_quote(quote)))
    i = side.ajoined.find(needle) if len(needle) >= 20 else -1
    while i >= 0 and len(paths) < 6:
        p = side.paths[bisect.bisect_right(side.astarts, i) - 1]
        if p not in paths:
            paths.append(p)
        i = side.ajoined.find(needle, i + 1)
    why = getattr(corpus, "derived_why", {})
    return [(p, why.get(p, "")) for p in paths]


# ------------------------------------------------------------------------------------------------
def _page_ranges(pairs):
    return ", ".join(("%d" % a) if a == b else ("%d-%d" % (a, b)) for a, b in pairs)


def _occurrences(quote, where, corpus, cap=6):
    """`[(start, end)]` - each occurrence of the quotation's words in the letters-and-digits text of
    the file `where` (an ellipsis quotation from its first piece to its last), at most `cap`; [] when
    they are not all in it. K018's search, moved out of `page_of` unchanged by K018c so the zone of a
    match is read at the same places as its page."""
    span = corpus.aspan(where)
    if span is None:
        return []
    lo, hi = span
    aj = corpus.ajoined
    found = []
    q2 = compose_spacing_accents(quote)                 # K135: a pasted detached accent - see `check`
    for q, keep in ((quote, False), (quote, True)) + (((q2, False),) if q2 != quote else ()):
        n = normalise(prepare_quote(q, keep_tags=keep))
        pieces = [alnum(p) for p in (ellipsis_parts(n, 10) if ELLIPSIS_RE.search(n) else [n])]
        pieces = [p for p in pieces if p]
        if not pieces:
            continue
        i = aj.find(pieces[0], lo, hi)
        while i >= 0 and len(found) < cap:
            end = i + len(pieces[0])
            for p in pieces[1:]:
                j = aj.find(p, end, hi)
                end = -1 if j < 0 else j + len(p)
                if end < 0:
                    break
            if end < 0:
                break                 # not after this start - so not after any later start either
            found.append((i - lo, end - lo))
            i = aj.find(pieces[0], i + 1, hi)
        if found:
            break
    # K099c: a quotation that leaves out a footnote reference the page prints stands in the footnote view's text of the
    # file (built by `check`'s second reading); its offsets are mapped back, so the page and the zone are the verbatim's.
    fv = getattr(corpus, "__dict__", {}).get("_footnote_view")
    if not found and fv is not None and where in getattr(fv, "footnotes", {}):
        return [(fv.footnote_source(where, s), fv.footnote_source(where, e - 1) + 1)
                for s, e in _occurrences(quote, where, fv, cap)]
    return found


# 🔴 K018c: the zone answer every surface prints (`readers.zone_table` reads the zones). One label per
# match: «the opinion» wins whenever ANY occurrence stands there - a holding the headnote repeats is the
# opinion's; «the headnote only» and «a separate opinion only» are said only when NO occurrence is in
# the opinion. Advisory: the verdict and the exit code never move (a dissent's words already get
# WRONG_SPEAKER from `wrong_speaker`, which asks the same zones).
ZONE_ACROSS = "the words run across a line where one part of the decision ends and the next begins"
HEADNOTE_ONLY = ("HEADNOTE ONLY: the words stand in the headnote - the summary added above the opinion when the "
                 "decision was published - and nowhere in the opinion itself; a pincite to the decision should "
                 "rest on the opinion's own words")


def zone_of(quote, where, corpus, cap=6):
    """K018c - in which zone of a decision the quotation's words stand. None when `where` is not a
    decision (no zone line at all) or the words are not all in it; otherwise a dict: `zone` -
    «opinion» / «headnote» / «separate» / None (unknown), `zones` - the zone of each occurrence,
    `line` - the separate opinion's heading, `unknown` - why no zone is named, `label` - the line every
    surface prints, `advisory` - the headnote line (`HEADNOTE_ONLY`) or ""."""
    if not where or not hasattr(corpus, "zones"):
        return None
    zs, why = corpus.zones(where)
    if zs is None and not why:
        return None
    found = _occurrences(quote, where, corpus, cap)
    if not found:
        return None
    out = {"zone": None, "zones": [], "line": "", "unknown": why, "label": "zone unknown - %s" % why,
           "advisory": ""}
    if zs is None:
        return out
    starts = [s for s, _k, _l in zs]
    per = []
    for s, e in found:
        a = bisect.bisect_right(starts, s) - 1
        b = bisect.bisect_right(starts, max(s, e - 1)) - 1
        per.append(zs[a] if a == b else None)
    out["zones"] = [z[1] if z else "across" for z in per]
    kinds = set(out["zones"])
    if "opinion" in kinds:
        out.update(zone="opinion", unknown="", label="zone: the opinion%s"
                   % ("; also in the headnote" if "headnote" in kinds else ""))
    elif kinds == {"headnote"}:
        out.update(zone="headnote", unknown="", advisory=HEADNOTE_ONLY,
                   label="zone: the headnote only, not the opinion")
    elif "separate" in kinds and "across" not in kinds:
        line = next(z[2] for z in per if z and z[1] == "separate")
        out.update(zone="separate", unknown="", line=line,
                   label="zone: a separate opinion only - «%s»" % line)
    else:
        out.update(unknown=ZONE_ACROSS, label="zone unknown - %s" % ZONE_ACROSS)
    return out


# 🔴 K108: WHOSE WORDS a clean verdict carries, for the surfaces a filing is built from. `check` knew - its
# WRONG_SPEAKER section, the zone line, READING-LIST's «another speaker» / «the headnote only» - and the surfaces
# dropped it (audit F-01, re-measured K105 and K108 on the same main): `appendix`, «what the filing carries», printed
# a dissent's words as «Verified: WRONG SPEAKER» with the drafter's own note inside the filed text and a decision's
# headnote as «Verified: VERIFIED»; `bank add` banked a headnote-only slice 🟢 with no word. Two kinds are
# STRUCTURAL - the decision's zone table says so whatever the verdict: a separate opinion (a dissent or a
# concurrence) and the headnote (the summary added when a decision is published; the real filed petition quotes one,
# Matter of Chawathe, 25 I&N Dec. 369, headnote (3), under the decision's name). The third is `wrong_speaker`'s
# 1 400-character window - a recital of a commenter or a party - which K018e measured 74 % false on majority
# sentences of decisions: a surface may say it, no exit code of `check` reads it. One home for the wording.
SPEAKER_KINDS = ("separate", "headnote", "recital")


def not_own_words(verdict, detail, zone):
    """K108 - None when nothing says the words are not the authority's own; else a dict: `kind` (one of
    SPEAKER_KINDS) and `whose` - the line a surface prints. `zone` is `zone_of`'s answer for the file the words were
    found in, or None. A dissent's words reach here as zone «separate» even when the verdict is PUNCTUATION or
    ASSEMBLED: `wrong_speaker` runs on an exact match only, the zone table on every located one."""
    z = (zone or {}).get("zone")
    if z == "separate":
        return {"kind": "separate",
                "whose": "a separate opinion, not the decision's holding - «%s»" % (zone.get("line") or "")}
    if z == "headnote":
        return {"kind": "headnote",
                "whose": "the headnote only - the summary added above the opinion when the decision was published, "
                         "not the opinion's words"}
    if verdict == "WRONG_SPEAKER":
        m = re.search(r"the span follows «(.*)» - check", detail or "")
        return {"kind": "recital", "whose": "the source recites someone else here - the words follow «%s»"
                % (m.group(1) if m else (detail or "").strip())}
    return None


def page_of(quote, where, corpus, cap=6):
    """K018 - which page(s) of the PDF `where` the quotation's words stand on.

    None when `where` is not an indexed PDF or the words are not all in it (a verdict that found
    them elsewhere or in pieces names no page). Otherwise a dict: `pdf_pages` - `[first, last]` per
    occurrence in the file (last > first: the words cross a page break; an ellipsis quotation spans
    from its first piece to its last), `of` - the file's page count, `unknown` - why no page can be
    named ("" when one can), and `label` - the line every surface prints.

    🔴 Every occurrence, not the first. A sentence a decision repeats stands on two pages, and a
    pincite to the SECOND is right; naming only the first page would call it wrong. The numbers are
    the PDF's own page index: `label` says «PDF page», never a bare «page», because the printed page
    a citation names differs from it wherever a decision starts in the middle of a volume.

    The words are found by their letters and digits (the alnum index), so the page is the same for
    a punctuation drift, a hyphen healed across a line, a ``[sic]`` kept and an exact match.

    🔴 K018b - the PRINTED page beside it: `printed` - `[first, last]` per occurrence (None where it
    cannot be named), `printed_unknown` - why the first occurrence's cannot ("" when it can). A PDF's
    comes from the numbers its pages print (`readers._printed_pages`); a text source's - .txt / .md /
    .htm from GPO - from its own `[[Page 41300]]` / `[[Page 110 STAT. 3009-547]]` markers
    (`readers.marker_table`), and such a source gets a page line at all only when it has markers.
    PDF values are numbers, marker values the marker's own label (strings)."""
    if not where or not hasattr(corpus, "page_ends"):
        return None
    pdf = where.lower().endswith(".pdf")
    if not pdf:
        if not hasattr(corpus, "marker_ends"):
            return None
        mends, mlabels, mwhy = corpus.marker_ends(where)
        if mends is None and not mwhy:
            return None                       # a text source without page markers names no page
    found = _occurrences(quote, where, corpus, cap)
    if not found:
        return None
    if not pdf:
        return _marker_page(found, mends, mlabels, mwhy)
    ends, why = corpus.page_ends(where)
    if not ends:
        why = why or "its pages could not be measured"
        return {"pdf_pages": [], "of": None, "unknown": why, "label": "page unknown - %s" % why,
                "printed": [], "printed_unknown": why}
    pairs = []
    for s, e in found:
        if s >= ends[-1]:
            continue                  # in the form-field values appended after the last page
        a = bisect.bisect_right(ends, s) + 1
        b = min(bisect.bisect_right(ends, e - 1) + 1, len(ends))
        if [a, b] not in pairs:
            pairs.append([a, b])
    if not pairs:
        why = "the words are in the form-field values, which stand after the last page"
        return {"pdf_pages": [], "of": len(ends), "unknown": why, "label": "page unknown - %s" % why,
                "printed": [], "printed_unknown": why}
    run = corpus.printed_run(where) if hasattr(corpus, "printed_run") else None
    spans = [printed_span(run, a_, b_) for a_, b_ in pairs]
    a, b = pairs[0]
    label = ("PDF page %d of %d" % (a, len(ends)) if a == b
             else "PDF pages %d-%d of %d" % (a, b, len(ends)))
    p0, how0 = spans[0]
    also = ["PDF %s%s" % (_pages_word(p_), ", printed %s" % _pages_word(q_) if q_ else "")
            for p_, (q_, _h) in zip(pairs[1:], spans[1:])]
    if p0:
        label += ", printed %s%s" % (_pages_word(p0), " (%s)" % PRINTED_BETWEEN if how0 == "between"
                                     else "")
        if also:
            label += " (also on %s)" % "; ".join(also)
    else:
        label += " (printed page unknown - %s%s)" % (how0, "; also on %s" % "; ".join(also)
                                                      if also else "")
    return {"pdf_pages": pairs, "of": len(ends), "unknown": "", "label": label,
            "printed": [q_ for q_, _h in spans], "printed_unknown": "" if p0 else how0}


def _pages_word(pair):
    """`[3, 3]` -> «page 3», `[3, 4]` -> «pages 3-4»; marker labels that hold a hyphen of their own
    («110 STAT. 3009-547») are joined with «to»."""
    a, b = pair
    if a == b:
        return "page %s" % a
    sep = "-" if all(str(x).isdigit() for x in (a, b)) else " to "
    return "pages %s%s%s" % (a, sep, b)


def _marker_page(found, ends, labels, why):
    """K018b: the page line of a match in a text source with GPO page markers."""
    if not ends:
        return {"pdf_pages": [], "of": None, "unknown": "", "printed": [], "printed_unknown": why,
                "label": "printed page unknown - %s" % why}
    spans = []
    for s, e in found:
        a = min(bisect.bisect_right(ends, s), len(ends) - 1)
        b = min(bisect.bisect_right(ends, e - 1), len(ends) - 1)
        span = [labels[a], labels[b]] if None not in labels[a:b + 1] else None
        if span not in spans:
            spans.append(span)
    head = spans[0]
    also = ["printed %s" % _pages_word(p_) for p_ in spans[1:] if p_]
    if head:
        label = "printed %s (by the source's own page markers)" % _pages_word(head)
        if also:
            label = label[:-1] + "; also on %s)" % "; ".join(also)
    else:
        label = "printed page unknown - %s%s" % (MARK_LEAD, " (also on %s)" % "; ".join(also)
                                                  if also else "")
    return {"pdf_pages": [], "of": None, "unknown": "", "printed": spans,
            "printed_unknown": "" if head else MARK_LEAD, "label": label}


def copies_check(quote, verdict, where, corpus):
    """K025 - COPIES DISAGREE: the same question asked of every other COPY of the file a verdict
    names, each copy alone (`Corpus.copies_of`, `Corpus.only`).

    🔴 `check()` answers from the first file whose text holds the words. When one document sits on
    the disk twice - two OCR runs of one scan, the text extracted beside its PDF - the copy that
    happens to be read decides, and the other is never consulted: in a filed petition's library the
    two OCR readings of one decision disagree on 12.6 % of their number tokens, of another on 16.1 %
    (`private` K025 census), so whether a quotation with a date verifies depended on which copy was
    read. A second copy on
    the disk is the cheapest second signature there is (AGENTS.md).

    One dict per copy: ``path``, ``share``, ``verdict`` (that copy alone), ``state`` - ``agree``
    (both clean, or both flagged), ``disagree`` (one clean, the other not, and the copy holds the
    passage), ``absent`` (the copy does not hold it at all) - and, for a disagreement, ``reading``:
    ``[[quoted, read there], ...]`` from ``reading_from``, the side that does NOT match the
    quotation. Advisory: the verdict is untouched, so the exit code cannot move."""
    if not where or not hasattr(corpus, "copies_of"):
        return []
    out, clean = [], verdict in CLEAN
    # 🔴 E-1073 again: the verdict names the FIRST file that holds the words, and that can be a third
    # document - a reprint, a preamble - with no copy of its own, while the decision and its OCR copy
    # sit further down the list (the K025 fixture's first run: a reprint sorting first hid both
    # readings). So the copies of EVERY file holding the exact words are asked, not only `where`'s.
    holders = [where]
    if verdict in ("VERIFIED", "WRONG_SPEAKER", "TRUNCATED_CONDITION", "TRUNCATED_OPENING"):
        n = normalise(prepare_quote(quote))
        holders += [p for p, _o in corpus.find_all_pos(n) if p != where] if n else []
    seen, todo = {where}, []
    for h in holders:
        for other, share in corpus.copies_of(h):
            if other not in seen:
                seen.add(other)
                todo.append((other, share))
    for other, share in todo:
        view = corpus.only([other])
        v2, w2, _d2 = check(quote, view)
        if v2 in ("NOT_FOUND", "FRAGMENTS") or not w2:
            state = "absent"
        else:
            state = "agree" if (v2 in CLEAN) == clean else "disagree"
        rec = {"path": other, "share": share, "verdict": v2, "state": state, "reading": [],
               "reading_from": ""}
        if state == "disagree":
            side = other if clean else where
            rec["reading_from"] = side
            rec["reading"] = _reading(quote, view if clean else corpus.only([where]))
        out.append(rec)
    return out


def _reading(quote, view, cap=6):
    """K025: where the one document in `view` reads differently from the quotation,
    ``[[quoted, read there], ...]`` - located by the quotation's own 5-word shingles, compared
    word by word. [] when no shingle lands (nothing to show is better than a wrong pair)."""
    n = normalise(prepare_quote(quote))
    words = n.split()
    if len(words) < 5 or not view.paths:
        return []
    starts, pos = [], 0
    for w in words:
        pos = n.find(w, pos)
        starts.append(pos)
        pos += len(w)
    src = None
    for i in range(0, len(words) - 4, max(1, (len(words) - 5) // 8)):
        p, off = view.find_pos(" ".join(words[i:i + 5]))
        if p:
            src = view.window(p, off - starts[i], len(n), before=80, after=80)
            break
    if src is None:
        return []
    a = [w.strip(_STRIP) for w in words]
    b = [w.strip(_STRIP) for w in src.split()]
    ops = difflib.SequenceMatcher(None, [x.lower() for x in a], [x.lower() for x in b],
                                  autojunk=False).get_opcodes()
    anchors = [k for k, o in enumerate(ops) if o[0] == "equal" and o[2] - o[1] >= 2]
    if not anchors:
        return []
    out = []
    for k, (tag, i1, i2, j1, j2) in enumerate(ops):
        # outside the aligned span only a REPLACED quotation word is ours; the rest is window edge
        if tag == "equal" or ((k < anchors[0] or k > anchors[-1]) and tag != "replace"):
            continue
        out.append([" ".join(a[i1:i2]), " ".join(b[j1:j2])])
    return out[:cap]
