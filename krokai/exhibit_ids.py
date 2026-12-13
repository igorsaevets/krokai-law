# -*- coding: utf-8 -*-
"""The exhibit-id grammar: which words of a text cite an exhibit, which «X-123» shapes are codes and form numbers, how
an id is written canonically, how a list of ids continues - and `text_ids`, which reads them all.

K194b (2026-12-10): moved here VERBATIM from `exhibit_check`, nothing in it changed (each rule keeps its incident
beside it). `extract` (the text model) marks the exhibit references of a page with `text_ids`, and imported
`exhibit_check` - the module that reads exhibit folders and judges them - for that one name: an import pointing up a
layer. The grammar needs only the standard library; `exhibit_check` imports every name back, the same objects, so
`facts`, `exhibit_figures`, `exhibit_stages`, `criteria` and the self-test keep reading them there."""
from __future__ import annotations

import bisect
import itertools
import re

from .readers import IMAGE_EXT, OTHER_FORMAT_EXT


# ------------------------------------------------------------------------------- exhibit IDs

# Series letters allowed in exhibit IDs. Anything else that looks like "X-123" is noise
# (form numbers like G-1450, visa classes like H-1B, filing numbers like I-485).
# This default covers the conventions seen in real filings; callers can override.
DEFAULT_SERIES = "A B C D E F G H J K L M P V W X".split()

# Form numbers that LOOK like exhibit IDs but are not. Without this, "Form G-1145" in the
# petition text would register as exhibit G-1145 and then be reported missing from the exhibit
# folder — a false alarm on every run.
NOT_EXHIBIT = frozenset({
    "G-28", "G-325", "G-884", "G-1055", "G-1145", "G-1450",
    "F-1", "F-2", "F-3", "H-1", "H-1b", "H-2",
    "J-1", "J-2", "L-1", "L-1a", "L-1b",
})

# Series whose "exhibits" are the documents themselves (memoranda, legal-base appendices),
# not files in the exhibit tree. They live in the petition folder, not the exhibit folder.
DOC_SERIES = frozenset({"M", "W"})

# 🔴 K092 (2026-11-26): 23 files of the I-140 package carried a CYRILLIC letter where the Latin one is meant (21 «О»
# U+041E in series O, 2 «С» U+0421 in series C) - the eye cannot tell, a Russian keyboard types them, and every id
# reader saw no id. The table is Unicode's own: UTS #39 confusables.txt (version 18.0.0, 2026-08-06), the Cyrillic and
# Greek CAPITAL letters it maps to ONE Latin capital (a small letter folds through `.upper()`; reading is case-blind).
# A folded letter is read AND named in the report: the name still sorts, searches and prints as another letter.
LOOKALIKE = dict(zip(
    "АВСЕԌНЈКМОРԚЅТѴԜХУҮ"
    "ΑΒϹΕϜΗͿΚΜϺΝΟΡΤΧΥϒΖ",
    "ABCEGHJKMOPQSTVWXYY" "ABCEFHJKMMNOPTXYYZ"))
_LOOK = "".join(sorted(LOOKALIKE))


def _fold(ch):
    """The Latin capital a typed series letter stands for («О» U+041E -> «O», «k» -> «K»)."""
    up = ch.upper()
    return LOOKALIKE.get(up, up)


# Exhibit-ID extraction from document TEXT. The pattern must be strict: in prose, "I-485",
# "H-1B", "F-1" are visa/form codes, not exhibit numbers. Only the declared series match.
# Sub-exhibit suffixes (D-19a, D-19c) are captured. Leading zeros are stripped in canon().
#
# 🔴 K092 (2026-11-26), measured on a names copy of the AOS matter (`private\reports\K092\probe*.log`):
#  - the WORD decides. «(Exhibit J-1)», «(Exhibit F-1)», «(Exhibit L-1)» stood in the drafts 16-46 times each and were
#    dropped, because NOT_EXHIBIT (codes standing bare) was applied after the word «Exhibit» too - and the filed I-485
#    package HAS J-1, J-2, L-1, H-1 and 12 parts of H-2. After «Exhibit / Exhibits / Ex. / Exh.» any letter is an
#    exhibit id; a BARE token must still be a series letter and not a code (`text_ids`). Only the token right after
#    the word: «Exhibit D-1 - I-20» would chain the dash to a form number - 209 times in the drafts.
#  - «V-67-1» is part 1 of V-67: the old `(?![-–—\d])` refused the whole id - 3 filed copies «Cross Exhibit V-67-1 …»
#    had no id and 56 mentions in the drafts were not read. A date «A-12-2024» stays refused (a digit after the part).
#  - a letter of another script that looks Latin (LOOKALIKE) is read as the Latin one, and named.
# 🔴 K045d (2026-11-28): after the word the dash is optional - «Exhibit O2», the letter and the number touching. Every
# reader here had been measured on the filed I-485 petition alone (dashes; K without - `_K_RE`); the same matter's
# I-140 letter writes «Exhibit O2» 926 times and two more of its documents 975 and 1 335 times (a copy of the matter,
# `private/reports/K045d/census.log`): krokai read none of them but the K series, so `check-exhibits` called nearly
# every I-140 file «not cited». A BARE token still needs its dash («O2», «B12», «Q4», «W2» stand for visas, quarters and tax forms - the
# K092 rule, E-1099), a space is no separator («Exhibit A 2019 tax return» is exhibit A), and a dashless id that a dash
# and a letter follow is the start of a range («EXHIBITS K1-K102»), read by `range_ids` or not at all - as `_K_RE` does.
_ANCH = r"(?P<anch>Exhibits?\s+|Exh\.\s*|Ex\.\s*)"
_DASH = r"\s*[-–—]\s*"
_NUM = r"0*(?P<num>\d{1,4})(?P<suf>[a-zA-Z]?\d?)(?:[-–—](?P<part>\d{1,2}))?(?![-–—]?\d)"
_SEP_ANCH = r"(?:" + _DASH + r"|(?P<nodash>))"           # after the word: a dash, or nothing between letter and number
_END_NODASH = r"(?(nodash)(?![-–—][^\W\d_]))"            # «K1-K102»: a range start, never an id of its own


def _letter_class(series):
    """The Latin letters of `series` and every look-alike of them; `series` None = any letter."""
    if series is None:
        return "[A-Z%s]" % _LOOK
    lat = "".join(sorted({s.upper() for s in series if len(s) == 1}))
    return "[%s%s]" % (lat, "".join(c for c in sorted(LOOKALIKE) if LOOKALIKE[c] in lat))


def _build_id_re(series):
    """Ids of `series` in text, after the word Exhibit or bare; `series` None = any letter. Groups: anch, let, num,
    suf, part, nodash - canonical id = canon(_fold(let), num, suf). The dash is optional only after the word (K045d)."""
    return re.compile(r"(?<![^\W\d_])" + _ANCH + "?(?P<let>" + _letter_class(series) + ")(?(anch)" + _SEP_ANCH + "|"
                      + _DASH + ")" + _NUM + _END_NODASH, re.I)


_ID_TEXT_RE = _build_id_re(None)
# Right after the word Exhibit, any letter - `facts._masked` blanks these like series ids (their digits are no fact).
ANCHORED_ID_RE = re.compile(r"(?<![^\W\d_])" + _ANCH + "(?P<let>" + _letter_class(None) + ")" + _SEP_ANCH + _NUM
                            + _END_NODASH, re.I)

# K-series: often written WITHOUT hyphen ("K1", "K12") in some briefs.
_K_RE = re.compile(r"(?<![A-Za-z])\bK\s*[-–—]?\s*0*(\d{1,4})([a-zA-Z]?)(?![-–—\d])")

# Exhibit-ID extraction from FILENAMES. More lenient: the hyphen between letter and number
# is optional because some files are named "Exhibit P01 - ..." without the hyphen.
def _build_file_re(series):
    """Ids of `series` at the START of a file name; `series` None = any letter. Groups: let, num, suf."""
    return re.compile(r"^(?:Exhibit\s+)?(?P<let>" + _letter_class(series) + r")\s*[-–—]?\s*0*(?P<num>\d{1,4})"
                      r"(?P<suf>[a-zA-Z]?\d?)(?![0-9])", re.I)


_NAME_RE = _build_file_re(None)
# A USCIS form number standing bare - never an exhibit of a series learned from a folder (`text_ids`), and never a
# name that teaches a series (`declared_series`): a forms folder holds I-485, G-1450, N-400.
_FORM_SHAPED = re.compile(r"^(?:I-\d{2,4}|N-\d{3})(?![0-9])")
_FORM_NAME = re.compile(r"^(?:I-\d{2,4}|G-\d{2,4}|N-\d{3})(?![0-9])")
_SERIES_DIR = re.compile(r"^Exhibits?\s+(" + _letter_class(None) + r")\s*$", re.I)

# Multi-part file suffix: B-03_1, B-03_2 are parts of the same exhibit, not duplicates.
PART_RE = re.compile(r"[-_](\d{1,2})(?:\D|$)")

# Document file extensions. Sidecar files (.evidence.json, .unconfirmed.json, .progress.json,
# .txt sidecars) are auxiliary data, not exhibits. Including them inflates duplicate counts.
# 🔴 K280 + K348: a phone's own photo format (.heic) and an Apple spreadsheet (.numbers) were walked by nobody - their
# exhibits read «no file named with the id» while the file stood in the folder (a real petition's exhibits, private
# record K316f2). Every picture and other format `readers.text_kind` names is an exhibit file: krokai reads no text from
# it and says so beside each quotation or figure it touches.
DOC_EXTS = frozenset({
    ".pdf", ".docx", ".doc", ".md", ".txt", ".html", ".htm",
}) | frozenset(IMAGE_EXT) | frozenset(OTHER_FORMAT_EXT)

# Action markers left in filenames by humans — an unclosed task.
ACTION_RE = re.compile(
    r"(FIXME|TODO|ИСПРАВИТЬ|ОБНОВИТЬ|СДЕЛАТЬ|ПРОВЕРИТЬ|DRAFT|ЧЕРНОВИК)", re.I)


def canon(series, num, suf):
    """Canonicalize an exhibit ID: uppercase letter, stripped leading zeros, lowercase suffix."""
    return "%s-%s%s" % (series.upper(), num.lstrip("0") or "0", suf.lower())


def _canon_m(m):
    return canon(_fold(m.group("let")), m.group("num"), m.group("suf"))


# 🔴 K045d: the word governs a LIST - «(Exhibits Y42, Y43, Exhibit Y45-1, Y46)». A dashless id right after an id this
# reader took, joined to it by «,» «;» «and» «&» «or» «/» and nothing else, is the next exhibit of that list (a dashed
# one is read bare anyway): a capital letter of a series in play, neither a code nor a form - the bare-token rule. On
# the I-140 letter 6 of the 15 files still «not cited» once the word was read were cited only so («Exhibits Y81, Y82»).
_CHAIN_GAP = re.compile(r"\s*(?:[,;&/]|\band\b|\bor\b)(?:\s*(?:[,;&/]|\band\b|\bor\b))*\s*", re.I)
_CHAIN_RE = re.compile(r"(?<![^\W\d_])(?P<let>[A-Z" + _LOOK + r"])(?P<dash>[-–—])?0*(?P<num>\d{1,4})(?P<suf>[a-z]?\d?)"
                       r"(?:[-–—](?P<part>\d{1,2}))?(?![-–—]?\d)(?![-–—][^\W\d_])(?![^\W_])")
CHAIN_GAP_MAX = 40          # «, and » - a list joint is short; a longer stretch is prose, not the next item


# 🔴 K045e (2026-12-04), measured on a fresh copy of the matter (`private/reports/K045e/census-g123.log`,
# `g1-skeleton.log`): a list the word opens goes on past what the K045d chain took.
#  - a RANGE is a list item: «(Exhibits Y89–Y99, Y102)» - the range is read by `range_ids`, but the chain started only
#    after an id `text_ids` took, so Y-102 stood alone, unread; on the I-140 letter that left Y-90's file «not cited»;
#  - the word names a SERIES for the whole list: «Exhibits Z1, Z2, Z3» read Z-1 only when Z is no series of the package
#    (R12 cites Z-1 … Z-8 so, in runs), and «Exhibits J-1, J-2» dropped J-2 as a visa code (the K092 rule - E-1099 -
#    stopped one token after the word). An id that continues the list in the SAME letter as the item before it is the
#    next exhibit of that series when the word opened the list; another letter still needs the bare-token rule
#    («Exhibit B-3, H-2 status» keeps H-2 a visa class, «Exhibit Y12, O1 visa» keeps O1 one).
def _range_spans(text, act):
    """[(match, letter, first, last, worded)] for every range `range_ids` reads: the same letter on both ends, rising,
    at most RANGE_MAX apart, a series in play or the word before it; never a memoranda series."""
    out = []
    for m in RANGE_RE.finditer(text or ""):
        let, a, b = _fold(m.group("let")), int(m.group("a")), int(m.group("b"))
        worded = bool(re.match(r"(?i)ex", m.group(0)))
        if let in DOC_SERIES or (let not in act and not worded) or not a < b <= a + RANGE_MAX:
            continue
        out.append((m, let, a, b, worded))
    return out


def _chain(text, out, act):
    """The ids that continue a list after the ids in `out` and the ranges of `text` (K045d dashless ids of a series in
    play; K045e the same series continued in a list the word opened) - appended to `out`, in text order."""
    items = []                                               # (start, end, letter, the word opened the list)
    for _e, m in out:
        let = _fold(m.group("let")) if "let" in m.re.groupindex else "K"
        items.append((m.start(), m.end(), let, bool(m.groupdict().get("anch"))))
    items += [(m.start(), m.end(), let, worded) for m, let, _a, _b, worded in _range_spans(text, act)]
    items.sort()
    ends, info = [], {}
    for a, b, let, worded in items:                          # a bare id that continues a worded list is worded too
        k = bisect.bisect_right(ends, a)
        prev = info.get(ends[k - 1]) if k and a - ends[k - 1] <= CHAIN_GAP_MAX and \
            _CHAIN_GAP.fullmatch(text[ends[k - 1]:a]) else None
        same_end = info.get(b)                               # «Exhibits K60-K66»: the range and `_K_RE`'s «K66» end together
        info[b] = (let, worded or bool(prev and prev[1]) or bool(same_end and same_end[1]))
        if same_end is None:
            bisect.insort(ends, b)
    spans = [(a, b) for a, b, _l, _w in items]
    reach = list(itertools.accumulate((b for _a, b in spans), max))
    starts = [a for a, _b in spans]
    for c in _CHAIN_RE.finditer(text):
        i = bisect.bisect_right(starts, c.start()) - 1
        if i >= 0 and reach[i] > c.start():
            continue                                         # inside an id or a range already taken («Exhibit Y42»)
        k = bisect.bisect_right(ends, c.start())
        if not k or c.start() - ends[k - 1] > CHAIN_GAP_MAX or not _CHAIN_GAP.fullmatch(text[ends[k - 1]:c.start()]):
            continue
        prev_let, worded = info[ends[k - 1]]
        letter = _fold(c.group("let"))
        eid = canon(letter, c.group("num"), c.group("suf"))
        if letter in DOC_SERIES or _FORM_SHAPED.match(eid):
            continue
        plain = not c.group("dash") and letter in act and eid not in NOT_EXHIBIT        # K045d
        if not (plain or (worded and letter == prev_let)):                                # K045e
            continue
        out.append((eid, c))
        info[c.end()] = (letter, worded)
        bisect.insort(ends, c.end())


# 🔴 K178 (2026-12-08): the fact bank's MARKER is no exhibit citation. A draft sentence cites a banked fact as «[F-004]»
# or «[F-001, F-002]» (K046: `facts add` numbers its entries F-001, F-002 …), and the bare-token rule read «F-004» as
# exhibit F-4 - F is a default series. Measured on main through the CLI, on a copy of the K123 benchmark matter (series
# A-H, its letters F-1 and F-2): markers made CITED-NO-FILE ids and a «CITED IN A SENTENCE, NOT IN THE EXHIBIT LIST»
# range, a file F-4 that no sentence cites left FILE-NO-CITE, `check` graded a sentence carrying a marker and no exhibit
# WRONG_EXHIBIT («F-010 is a slice of H-1, the sentence cites F-10»), and a quotation with a marker on its line read
# «attached to Exhibit F-5». F-1 … F-3 were never read (NOT_EXHIBIT, visa codes). The syntax has ONE home, here: this
# reader must refuse it, and `facts` - which already reads exhibit ids through this module - grades the spans it finds.
# Still an exhibit: the word before the id («(Exhibit F-4) [F-004]», «[Exhibit F-4]»), a bare «(F-4)», another letter
# in brackets («[B-4]»), a range («[F-4 - F-8]»), a lowercase «[f-004]» (no marker to `facts` either).
FACT_MARKER_RE = re.compile(r"\[\s*(F-\d{1,4}(?:\s*[,;]\s*F-\d{1,4})*)\s*\]")


def text_ids(text, series=None):
    """(canonical id, match) for every exhibit id `text` cites. After the word Exhibit / Exhibits / Ex. / Exh. any
    letter is an id (the word says so, codes included: «Exhibit J-1»), its dash optional («Exhibit O2» - K045d); a
    BARE token needs its dash and a letter of `series`, and must be neither a code (NOT_EXHIBIT) nor a bare form number
    - or continue a list of ids (`_chain`). The memoranda series (DOC_SERIES) never count, nor an id inside a fact-bank
    marker (FACT_MARKER_RE - K178; a list continuation never reaches one: a marker opens with «[», and the list joint
    `_CHAIN_GAP` holds separators only)."""
    text = text or ""
    act = {s.upper() for s in (DEFAULT_SERIES if series is None else series)}
    marks = [m.span() for m in FACT_MARKER_RE.finditer(text)] if "[" in text else []
    mark_starts = [a for a, _b in marks]
    out = []
    for m in _ID_TEXT_RE.finditer(text):
        if marks:
            k = bisect.bisect_right(mark_starts, m.start()) - 1
            if k >= 0 and m.start() < marks[k][1]:
                continue                                     # K178: «[F-004]» cites a banked fact, not exhibit F-4
        letter = _fold(m.group("let"))
        eid = canon(letter, m.group("num"), m.group("suf"))
        if letter in DOC_SERIES:
            continue
        if not m.group("anch") and (letter not in act or eid in NOT_EXHIBIT or _FORM_SHAPED.match(eid)):
            continue
        out.append((eid, m))
    if "K" in act:
        taken = [(m.start(), m.end()) for _e, m in out]
        for m in _K_RE.finditer(text or ""):
            # K045d: «Exhibit K28» is read after the word now as well - one mention, one entry (a list cell «K28» gave
            # two rows otherwise)
            if not any(a < m.end() and m.start() < b for a, b in taken):
                out.append((canon("K", m.group(1), m.group(2)), m))
    _chain(text or "", out, act)                             # K045e: a list may open with a range and no id at all
    return out


# The range pattern and its cap - read by `_range_spans` above; `exhibit_check`'s list reader imports both back.
RANGE_MAX = 50              # «B-1 through B-50» at most; a wider «range» is two unrelated ids
RANGE_RE = re.compile(
    r"(?<![^\W\d_])(?:Exhibits?\s+|Exh\.\s*|Ex\.\s*)?(?P<let>[A-Z])\s*[-–—]?\s*0*(?P<a>\d{1,4})"
    r"\s*(?:[-–—]|(?i:to|through|thru)\b)\s*(?:(?i:exhibits?)\s+)?(?P=let)\s*[-–—]?\s*0*(?P<b>\d{1,4})(?![-–—]?[\d\w])")
