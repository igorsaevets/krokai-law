"""K047 (2026-11-26): the reading list - every quotation of the FILED documents (tier A) beside the passage of the
source it was found in, with the question «does this passage support the sentence?». Flagged quotations come first,
in REPORT.md's order; the rest follow in the order of the facts noted beside them. `krokai check` writes it next to
REPORT.md on every run; it keeps no state and no «read» marks.

🔴 WHY A LIST AND NOT ANOTHER VERDICT. `check` compares words, and the classes a word comparison cannot see live
inside the clean verdicts: a verbatim quotation that does not support the sentence around it, a headnote quoted
under the opinion's pincite, a proviso one sentence away. REPORT.md details only the flagged rows (by design, ledger
E-1076), so a person who wanted to read the clean ones had nothing to read from. The reading is the lawyer's duty
either way: Lnu v. Blanche, 9th Cir. No. 24-4790 (2026-06-03), quoting Noland, 114 Cal. App. 5th at 445 - counsel
must read the authorities «to determine that the authorities stand for the propositions for which they are cited»;
the failures it names are quotations not in the authority (this package's comparison), authorities that do not
support the proposition (this list), and authorities that do not exist.

🔴 WHY NO VERDICT LABEL BESIDE A CLEAN QUOTATION. A label beside a row is advice, and advice gets followed. Goddard,
Roudsari & Wyatt 2012 (JAMIA 19:121, a systematic review of automation bias) name «the provision of information
versus recommendation» among the design factors that lower it. Jain et al., arXiv 2510.26518 v2 (2026): people
checking AI fact verdicts did better than unaided when shown only the search results and evidence - 79.3 % vs 71.3 %
on the claims the AI got right (p = .009), no loss on the ones it got wrong - while showing its label, explanation
and confidence led to over-reliance. So part 2 shows the words, the passage, the question and the plain facts that
put a quotation early; it never says the quotation passed.

🔴 THE ORDER IS A HEURISTIC, MEASURED FOR WHAT IT FIRES ON, NOT FOR WHAT IT FINDS. Nobody has labelled which clean
quotations are defective (K037's reading was skipped, 2026-11-26), so no fact is graded by the defects it finds.
K047 counted them on a copy of a filed petition, 68 clean quotations: a limiter word next to the words 27,
words left out 10, no citation beside it 17, numbers 31, an OCR layer 0, another speaker 0, a «may» against a
«must / shall» 0 (that draft writes must / shall only inside quotations - a second count over its whole text
agreed). K047b re-read the 27 by the word each note NAMES - K047's «about half sit in a sibling list item» had been
read off a census display that marked every limiter word near the quotation: 20 bear on the quoted words, 2 rest
only on a sibling item of their list (2 more name one beside another word), 4 sit in a sentence the splitter
glued to theirs. Since K047c a list is read by its items (`bearing_parts`): 25 there. Groups run strongest first: what makes the comparison itself unsafe (an OCR layer, another speaker), a
sentence stronger than its source, a limiter, left-out words, no citation, numbers; inside a group, more facts first,
then the quotation used in more places.
"""
from __future__ import annotations

import bisect
import io
import os
import re

from .extract import _alnum_projection, _occurrences
from .facts import _ABBR
from .normalize import normalise, prepare_quote, ellipsis_parts
from .normalize import alnum, strip_scrape_artifacts
from .pincite import signal as pin_signal
from .readers import ocr_label, read_any
from .sentinel import QUOTED_IS_DATA
from .verdicts import CLEAN, label, meaning
from .verify import LIMITER_RE, LIMITER_WORDS, _alnum_span

FILE = "READING-LIST.md"
TIER = "A"              # the filed tier: the list is about what leaves the office
SENTENCES = 2           # source sentences shown before and after the quoted words
CAP = 1500              # characters of source shown on each side, at most
PLACES = 5              # draft places shown for one quotation
CLAIM_CAP = 1200        # characters of one draft sentence shown, at most
QUESTION = "**Does this passage support the sentence?**"

# A full stop after one of these does not end a sentence: «8 U.S.C. 1255», «e.g. a», «Sec. 245», «No. 24-4790».
ABBR = frozenset(_ABBR) | frozenset(
    "u.s u.s.c c.f.r e.g i.e sec secs stat pub l cf id supp app cir fed reg regs art para paras pp p ch vol seq et "
    "al jan feb mar apr jun jul aug sep sept oct nov dec approx admin ann amend cl subch pt n nn ibid op atty".split())
_BOUND = re.compile(r"[.!?][\"'”’)\]]*\s+(?=[\"'“(\[]*[A-Z0-9§(\[])")
_WORD_BEFORE = re.compile(r"([A-Za-z][A-Za-z.'&]*)\.[\"'”’)\]]*$")


def sentence_spans(text, cuts=()):
    """[(start, end)] of the sentences of `text`: a stop followed by a capital, a digit, «§» or a bracket ends one,
    unless the full stop closes an abbreviation, a single letter or a dotted word («U.S.», «C.F.R.»). K047 checked it
    against K037's splitter (another word list, other code): no extra boundary inside 67 of 68 own-sentence parts.
    K047d: `cuts` - positions where a sentence starts that no stop marks (a heading, a markdown block - `_cuts`)."""
    out, start = [], 0
    pend = sorted(c for c in cuts if 0 < c < len(text))
    ci = 0
    for m in _BOUND.finditer(text):
        while ci < len(pend) and pend[ci] <= m.start():
            if pend[ci] > start:
                out.append((start, pend[ci]))
                start = pend[ci]
            ci += 1
        if text[m.start()] == ".":
            w = _WORD_BEFORE.search(text[max(start, m.start() - 40):m.start() + 1])
            if w and (w.group(1).lower() in ABBR or len(w.group(1)) == 1 or "." in w.group(1)):
                continue
        if m.end() > start:
            out.append((start, m.end()))
            start = m.end()
    for c in pend[ci:]:
        if c > start:
            out.append((start, c))
            start = c
    if start < len(text):
        out.append((start, len(text)))
    return out or [(0, len(text))]


# 🔴 K047d (2026-12-05): WHERE A NEW SENTENCE STARTS THAT NO FULL STOP MARKS. The indexed text is flat - `normalise`
# folds every line break - and `sentence_spans` ends a sentence at a stop only. A heading has none, so it glued the
# sentence before it to the one after it: on a filed petition 5 of 27 limiter words this list named came from ANOTHER
# sentence (K047b), and on a copy of a matter's law shelf none of 818 markdown «#» headings and of ~1 200 lines that
# open and close with «*» / «_» started a sentence (K047d census). The line structure is read BEFORE the fold: the raw text is
# cut where a line starts a new unit, each piece is cleaned exactly as the corpus cleans a whole file, and the pieces'
# letters and digits must add up to the indexed text (`readers.zone_table`'s invariant) - or no cut is used at all.
#   markdown: a heading («#», a setext underline, a line that is ONE emphasis run - CommonMark 0.31.2 calls that line a
#     paragraph, the scraped pages print it as a sub-heading) is a unit of its own («head»), and a block after a blank
#     line starts a sentence («block») - CommonMark ends a paragraph at a blank line - except a list item: K047c reads a
#     list as the items of the sentence before it (its lead-in governs every item), so a list item never starts one.
#     UAX #29 (rev. 49, Unicode 18.0) SB4 breaks a sentence after EVERY line feed: right for a markdown block, wrong for
#     a hard-wrapped page - hence the shape rule below.
#   hard-wrapped text (.txt, a PDF): a short line with no closing punctuation, standing between a sentence's end and a
#     capital - «… academic year.» / «Summary of March 2020 Guidance» / «As stated …» - ends where its line ends;
#     «block» only, never «head»: a PDF's running header has the same shape and must not end the passage shown. Read
#     on both shelves (60 cuts): 56 a heading, a caption, a header or a table cell; 4 inside a sentence - three at a
#     court PDF's page break (a header or a footer printed mid-sentence), one a short wrapped line. A line before it
#     that ends with an abbreviation («Cir.») is no sentence end, and a «X v. Y» line is a running head, not a title.
_BC_ATX = re.compile(r"[ \t]{0,3}#{1,6}(?:[ \t]|$)")
_BC_SETEXT = re.compile(r"[ \t]{0,3}(?:=+|-+)[ \t]*$")
_BC_EMPH = re.compile(r"[ \t]*(?:\*{1,3}(?=[^\s*])[^*]*?(?<=[^\s*])\*{1,3}|_{1,3}(?=[^\s_])[^_]*?(?<=[^\s_])_{1,3})[ \t]*$")
_BC_LIST = re.compile(r"[ \t]*(?:[*+•-]|\d{1,3}[.)])[ \t]+\S")
_BC_ENDS = re.compile(r"[.!?:;,–—-][\"'”’)\]*_]*$")
_BC_STOP = re.compile(r"[.!?][\"'”’)\]*_]*$")      # not «:» - the lines after a lead-in are its list
_BC_CAPTION = re.compile(r"\sv\.\s")
_BC_JOIN = frozenset("a an and as at by for from in of on or the to with that which who whose under".split())
TITLE_SHARE = 0.6           # a title line is at most this share of the file's long lines (their 80th percentile)
TITLE_WORDS = 12


def _opens_sentence(s):
    s = s.lstrip(" \t\"'“‘([*_")
    return bool(s) and (s[0].isupper() or s[0].isdigit() or s[0] == "§")


def _ends_sentence(s):
    """A line that ends a sentence to `sentence_spans`: a stop, not one that closes an abbreviation («Cir.», «U.S.»)."""
    m = _BC_STOP.search(s)
    if not m:
        return False
    if s[m.start()] == ".":
        w = _WORD_BEFORE.search(s[max(0, m.start() - 40):m.start() + 1])
        if w and (w.group(1).lower() in ABBR or len(w.group(1)) == 1 or "." in w.group(1)):
            return False
    return True


def block_cuts(path, at, cache_dir=None):
    """[(offset in `at`, kind)] for the source `path` whose indexed letters-and-digits text is `at` - where a heading
    («head») or another unit no stop marks («block») starts; [] for a file with none, None when the pieces do not add
    up to `at` (nothing is guessed). The comment above says which lines."""
    low = path.lower()
    md, wrapped = low.endswith((".md", ".markdown")), low.endswith((".txt", ".pdf"))
    if not (md or wrapped):
        return []
    raw = read_any(path, cache_dir)
    if not isinstance(raw, str) or not raw.strip():
        return []
    lines = raw.split("\n")
    offs, o = [], 0
    for ln in lines:
        offs.append(o)
        o += len(ln) + 1
    cuts = {}
    if md:
        prev_blank, after_head, pending_ul = True, False, False
        for k, ln in enumerate(lines):
            s = ln.rstrip("\r")
            if not s.strip():
                prev_blank = True
                continue
            if pending_ul:                  # the underline of a setext heading: the line after it is the body
                pending_ul, after_head, prev_blank = False, True, False
                continue
            nxt = lines[k + 1].rstrip("\r") if k + 1 < len(lines) else ""
            head = bool(_BC_ATX.match(s) or _BC_EMPH.match(s))
            if not head and nxt.strip() and _BC_SETEXT.match(nxt) and prev_blank and not _BC_LIST.match(s):
                head, pending_ul = True, True
            if k and head:
                cuts[offs[k]] = "head"
            elif k and (prev_blank or after_head) and not _BC_LIST.match(s):
                cuts[offs[k]] = "block"
            after_head, prev_blank = head and not pending_ul, False
    else:
        nonblank = [k for k, ln in enumerate(lines) if ln.strip()]
        lens = sorted(len(lines[k].strip()) for k in nonblank)
        width = lens[int(len(lens) * 0.8)] if lens else 0
        for i, k in enumerate(nonblank):
            s = lines[k].strip()
            if (i == 0 or i + 1 >= len(nonblank) or not width or len(s) > TITLE_SHARE * width
                    or len(s.split()) > TITLE_WORDS or _BC_ENDS.search(s) or not _opens_sentence(s)
                    or s.split()[-1].lower() in _BC_JOIN or _BC_CAPTION.search(" " + s + " ")):
                continue
            if not (nonblank[i - 1] < k - 1 or _ends_sentence(lines[nonblank[i - 1]].strip())):
                continue
            if _opens_sentence(lines[nonblank[i + 1]]):
                cuts[offs[nonblank[i + 1]]] = "block"
    if not cuts:
        return []
    bounds = [0] + sorted(cuts) + [len(raw)]
    al = [alnum(normalise(strip_scrape_artifacts(raw[a:b]))) for a, b in zip(bounds, bounds[1:])]
    if "".join(al) != at:
        return None
    out, n = [], len(al[0])
    for c, piece in zip(bounds[1:-1], al[1:]):
        if not out or out[-1][0] != n:
            out.append((n, cuts[c]))
        elif cuts[c] == "head":
            out[-1] = (n, "head")
        n += len(piece)
    return out


# Here the letters-and-digits offsets become positions in the indexed text, moved back over the line's own opening
# marks («## », «**», «_», «> »), so a heading's marks open its own unit instead of closing the sentence before it.
_LEAD_MARKS = "*_\"'“‘([`"


def _cuts(text, path, cache_dir=None):
    """{position in `text`: «head» | «block»} for the source `path` whose indexed text is `text`."""
    try:
        got = block_cuts(path, alnum(text), cache_dir)
    except Exception:                                   # noqa: BLE001 - advisory: the list reads as before
        return {}
    if not got:
        return {}
    offs, where, n = [], [], 0
    for k, ch in enumerate(text):
        if ch.isalnum():
            offs.append(n)
            where.append(k)
            n += len(ch.lower())
    out = {}
    for off, kind in got:
        i = bisect.bisect_left(offs, off)
        if i >= len(where):
            continue
        p = where[i]
        while p > 0 and text[p - 1] in _LEAD_MARKS:
            p -= 1
        while True:                                     # a token of marks alone before it: «##», «>»
            q = p
            while q > 0 and text[q - 1] == " ":
                q -= 1
            r = q
            while r > 0 and text[r - 1] in "#>":
                r -= 1
            if r == q or (r > 0 and not text[r - 1].isspace()):
                break
            p = r
        if 0 < p and (out.get(p) != "head"):
            out[p] = kind
    return out


def _at(spans, pos):
    for k, (x, y) in enumerate(spans):
        if x <= pos < y:
            return k
    return len(spans) - 1


def _flat(s):
    return " ".join((s or "").split())


def _plain(s):
    """Source text for display: whitespace folded, the source's own emphasis markers dropped - the list's bold marks
    the quoted words, and a law page's «**January 1, 2010**» table cells read as quoted (K047: 4 of 72 passages)."""
    return _flat(s).replace("**", "").replace("__", "")


# ----------------------------------------------------------------------------------------------- the source side
def locate(quote, verdict, path, corpus):
    """[(start, end)] of the quoted words in the source's text - one span per piece of an ellipsis quotation - or
    None. The preparation `check` uses (normalise + prepare_quote), then the letters-and-digits projection it falls
    back to; on the K047 copy this located 68 of 68 clean quotations."""
    if not path or corpus is None or path not in getattr(corpus, "_index_of", {}):
        return None
    src = corpus.text_of(path)
    parts = [quote]
    if verdict == "ASSEMBLED" or "..." in quote or "…" in quote:
        parts = list(ellipsis_parts(quote, minlen=1)) or [quote]
    out, lo = [], 0
    for part in parts:
        n = normalise(prepare_quote(part))
        if not n.strip():
            continue
        i = src.find(n, lo)
        if i < 0:
            i = src.find(n)
        if i >= 0:
            out.append((i, i + len(n)))
        else:
            hit = _alnum_span(n, path, corpus)
            if not hit:
                return None
            out.append((hit[0], hit[1]))
        lo = out[-1][1]
    return sorted(out) or None


def _window(cuts, lo, hi):
    """`cuts` ({position: kind} in the whole text) for the window text[lo:hi], and the window's heading starts."""
    cw = {p - lo: k for p, k in (cuts or {}).items() if lo < p < hi}
    return cw, {p for p, k in cw.items() if k == "head"}


def passage(text, segs, n=SENTENCES, cap=CAP, cuts=None):
    """The quoted words in their source with `n` sentences on each side. `pieces` = [(text, quoted?)] - the words
    an ellipsis left out are the unquoted pieces; `own_before` / `own_after` = the rest of the quoted words' own
    sentence; `own_cut` = (does that sentence run on before / after the window read here?) and, when it does,
    `own_whole` = `_whole_sentence`; `next` = the sentence after it. K047d: `cuts` (`_cuts`) start sentences no stop
    marks, and the passage stops at a heading - the one above the words opens it, the next one is not shown and is
    no «next sentence»."""
    a, b = segs[0][0], max(y for _x, y in segs)
    lo, hi = max(0, a - 8000), min(len(text), b + 8000)
    win = text[lo:hi]
    cw, heads = _window(cuts, lo, hi)
    sp = sentence_spans(win, cw)
    ia, ib = _at(sp, a - lo), _at(sp, max(a - lo, b - lo - 1))
    k0 = next((k for k in range(ia, max(0, ia - n) - 1, -1) if sp[k][0] in heads), max(0, ia - n))
    k1 = next((k - 1 for k in range(ib + 1, min(len(sp) - 1, ib + n) + 1) if sp[k][0] in heads),
              min(len(sp) - 1, ib + n))
    s0, s1 = sp[k0][0], sp[k1][1]
    before, after = win[s0:a - lo], win[b - lo:s1]
    pieces, end = [], a
    for x, y in segs:
        if x > end:
            pieces.append((text[end:x], False))
        pieces.append((text[max(x, end):y], True))
        end = max(end, y)
    own_cut = (sp[ia][0] == 0 and lo > 0, sp[ib][1] == len(win) and hi < len(text))
    return {"before": before[-cap:], "after": after[:cap],
            "cut_before": len(before) > cap or (s0 == 0 and lo > 0),
            "cut_after": len(after) > cap or (s1 == len(win) and hi < len(text)),
            "pieces": pieces,
            "own_before": win[sp[ia][0]:a - lo], "own_after": win[b - lo:sp[ib][1]],
            "own_cut": own_cut, "own_whole": _whole_sentence(text, a, b, cuts) if any(own_cut) else None,
            "next": win[sp[ib + 1][0]:sp[ib + 1][1]] if ib + 1 < len(sp) and sp[ib + 1][0] not in heads else ""}


WHOLE = 256000          # characters read on each side, at most, to find the ends of a sentence the window cuts


def _whole_sentence(text, a, b, cuts=None):
    """K047c: (sentence, a, b, next sentence) - the sentence(s) holding text[a:b] read whole, past the window
    `passage` reads: the window doubles until the sentence starts and ends inside it. None when it still runs on at
    WHOLE characters a side. A list longer than the window - 8 U.S.C. 1101(a)(15) is one sentence of classes (A)
    to (V) to the splitter - keeps its lead-in and the quoted class's place only this way: on K047b's law corpus the
    window cut the own sentence of 56 list items before the words and of 35 after them, and for 35 items (30 in
    8 U.S.C. 1101) the limiter fact named another word than the rule reads on the whole sentence; read whole, 0."""
    w = 16000
    while True:
        lo, hi = max(0, a - w), min(len(text), b + w)
        win = text[lo:hi]
        cw, heads = _window(cuts, lo, hi)
        sp = sentence_spans(win, cw)
        ia, ib = _at(sp, a - lo), _at(sp, max(a - lo, b - lo - 1))
        if not ((sp[ia][0] == 0 and lo > 0) or (sp[ib][1] == len(win) and hi < len(text))):
            return (win[sp[ia][0]:sp[ib][1]], a - lo - sp[ia][0], b - lo - sp[ia][0],
                    win[sp[ib + 1][0]:sp[ib + 1][1]] if ib + 1 < len(sp) and sp[ib + 1][0] not in heads else "")
        if w >= WHOLE:
            return None
        w *= 2


# ------------------------------------------------------------------------------------------------ the draft side
# A paragraph ends at a blank line or where a markdown block starts: a quote line, a list item, a heading, a table row.
_BLOCK = re.compile(r"\n(?:[ \t]*\n)+|\n(?=[ \t]*(?:[>#|*+-]|\d{1,3}[.)])[ \t])")
_QUOTE_MARK = re.compile(r"(?:^|\n)[ \t]*>[ \t]?")


def claim(body, a, b):
    """The draft sentence that holds body[a:b]: {"sentence", "outside", "lead"}. `outside` = the sentence without
    the quoted words. When the quotation fills its whole sentence - a blockquote, a quotation standing alone - the
    sentence it serves is the one before it, returned as `lead`."""
    starts = [0] + [m.end() for m in _BLOCK.finditer(body)]
    ka = bisect.bisect_right(starts, a) - 1
    kb = bisect.bisect_right(starts, max(a, b - 1)) - 1
    pa = starts[ka]
    pe = starts[kb + 1] if kb + 1 < len(starts) else len(body)
    par = body[pa:pe]
    sp = sentence_spans(par)
    ia, ib = _at(sp, a - pa), _at(sp, max(a - pa, b - pa - 1))
    s0, s1 = sp[ia][0], sp[ib][1]
    outside = par[s0:a - pa] + " " + par[b - pa:s1]
    lead = ""
    if not re.search(r"[A-Za-zЀ-ӿ]{3}", _QUOTE_MARK.sub(" ", outside)):
        if ia > 0:
            lead = par[sp[ia - 1][0]:sp[ia - 1][1]]
        else:
            k = ka - 1
            while k >= 0 and not body[starts[k]:starts[k + 1]].strip():
                k -= 1
            if k >= 0:
                prev = body[starts[k]:starts[k + 1]]
                ps = sentence_spans(prev)
                lead = prev[ps[-1][0]:] if ps else prev
    qa, qb = a - pa - s0, b - pa - s0
    raw = par[s0:s1]
    shown = raw
    if len(_flat(raw)) > CLAIM_CAP:              # a long sentence: the window around the quoted words, not its head
        room = max(150, (CLAIM_CAP - (qb - qa)) // 2)
        lo, hi = max(0, qa - room), min(len(raw), qb + room)
        shown = ("… " if lo else "") + raw[lo:hi] + (" …" if hi < len(raw) else "")
    lead = _flat(_QUOTE_MARK.sub(" ", lead))
    if len(lead) > CLAIM_CAP:                    # a lead's end stands next to the quotation
        lead = "… " + lead[-CLAIM_CAP:].split(" ", 1)[-1]
    return {"sentence": _flat(_QUOTE_MARK.sub(" ", raw)), "outside": _flat(_QUOTE_MARK.sub(" ", outside)),
            "lead": lead, "shown": _flat(_QUOTE_MARK.sub(" ", shown))}


# ---------------------------------------------------------------------------------------------------- the facts
# 🔴 K047e (2026-12-05): THE READING LIST READS ITS OWN VOCABULARY. `LIMITER_RE` (verify.py) also decides `check`'s
# truncation verdicts and stays as it is; the limiter note reads its words, adds limiting phrasings it has no word for,
# and skips the uses of its words that limit nothing (`_not_a_limit`). Every match of the old vocabulary was classed
# by its context on two law shelves - the indexed text of a real matter's 309 law files and 437 files fetched from
# their publishers: «provided» 5 528 / 5 237 times, at most 1 789 / 599 of them a proviso - the rest «as provided in»,
# «information provided by», «commenters provided», or the U.S. Code's notes «Pub. L. …, 124 Stat. 2080, provided
# that: …» (a verb: the law stated); «including, but not limited to» and «is not limited to» 464 / 650 (they WIDEN a
# list); «not only … but also» 287 / 333; «may or may not» 18 / 45; «absent» an adjective («has been absent from»)
# 28 / 67; «save» 33 / 118 times, the verb or USCIS's SAVE program on all but 1 / 2. On a filed petition two notes
# named the «other than» of
# 8 CFR 245.1(d)(2), «The parenthetical phrase other than through no fault of his or her own or for technical reasons
# shall be limited to: (i) …» - a MENTION of the phrase, with no quotation marks in the indexed text - while the
# sentence's real limit, «limited to», had no word. A looser count of what the old vocabulary never saw: «limited to»
# with no «not» before it 212 / 411, «solely» 558 / 858, «exclusively» 61 / 79, «restricted to» 21 / 48, «insofar as»
# 51 / 30, «must not» 65 / 195, «with the exception of» 58 / 128, «in no event / case» 42 / 72. Left out on purpose:
# quantities («not more than», «not to exceed», «at least» - the «numbers» fact names digits), «will / should not»
# (an agency's forecast or advice: 1 526 / 2 114 and 589 / 574 times), «need not» and «as long as» (it also measures
# time), «subject to» a liability («subject to removal», «subject to change»: no closed list of such nouns). The same
# shelves read with this module's splitter, every sentence of 12+ words «quoted» in its middle third (86 664 / 142 850
# quotations): the words named before the quoted words 17 206 -> 16 108 / 24 385 -> 23 406, after them 10 121 -> 9 277
# / 13 483 -> 12 455, opening the next sentence 4 594 -> 4 617 / 6 809 -> 6 842; «provided» left out 1 995 / 2 427
# times; of 56 changes drawn at random and read, 55 right, 1 arguable («instead of solely projecting the profits»).
# K182 (2026-12-08): `LIMITER_RE` also opens a tail with «accompanied by», «until», «not to exceed» … - words read only
# where a quotation STOPS (verify.py, the counts there); this note searches a whole sentence, where «as long as» also
# measures time and «not to exceed» is the numbers fact's, so it keeps the words it was measured with.
_LIMIT_WORDS = LIMITER_WORDS
assert LIMITER_RE.pattern.startswith("^(" + _LIMIT_WORDS + "|"), "K047e reads LIMITER_WORDS: LIMITER_RE's shape changed"
_MORE_LIMITS = ("limited to|restricted to|solely|exclusively|insofar as|in so far as|so long as|must not|"
                "with the exception of|in no event|in no case|on condition that|on the condition that|conditioned on|"
                "conditioned upon|contingent on|contingent upon")
_LIMITS = re.compile(r"(?:^|[\s,;:(\[—–-])(" + _LIMIT_WORDS + "|" + _MORE_LIMITS + r")\b", re.I)
_NEGATIONS = frozenset(("does not", "do not", "shall not", "may not", "cannot", "is not", "are not", "must not"))
_MENTION_FRAME = re.compile(r"\b(?:the|this|that|such)\s+(?:\w+\s+)?(?:terms?|phrases?|words?|expressions?)\s*[\"']?\s*$",
                            re.I)
_NOT_BEFORE = re.compile(r"\bnot\s+(?:be\s+)?(?:necessarily\s+)?$", re.I)
_WIDENS = re.compile(r"\s+(?:be\s+)?(?:necessarily\s+)?(?:limited|restricted)\s+to\b|\s+only\b", re.I)
_BUT_WIDENS = re.compile(r"\s*,?\s*(?:(?:(?:is|are)\s+)?not\s+(?:be\s+)?(?:necessarily\s+)?(?:limited|restricted)\s+to|also)\b",
                         re.I)
_CLAUSE_BREAK = re.compile(r"(?:^|[,;:(—–-])\s*(?:(?:and|or|but)\s+)?$", re.I)
_STAT_CITE = re.compile(r"\bStat\.\s*[\d-]+\s*,\s*$")
_PROVISO_AFTER = re.compile(r"\s*,?\s*(?:that|however|further)\b(?!\s*:)|\s*,?\s+(?:the|a|an|such|each|any|no|he|she|it|"
                            r"they|his|her|its|their|this|these|those|all|both|either|neither|there)\b", re.I)
_BE_BEFORE = re.compile(r"\b(?:is|are|was|were|be|been|being|remain|remains|remained|remaining)\s+$", re.I)
_SAVE_AFTER = re.compile(r"\s+(?:as|that|where|when|insofar|in so far|to the extent|in the case|for)\b", re.I)
_ENUM = re.compile(r"^[\s\"'“(\[]*(?:\([A-Za-z0-9]{1,4}\)\s*)*")
_PERMIT = re.compile(r"\b(may(?!\s+not\b)|can(?!not\b)(?!\s+not\b)|generally|ordinarily|usually|typically)\b", re.I)
_OBLIGE = re.compile(r"\b(must|shall|required|requires|mandatory|entitled|always|automatically|necessarily)\b",
                     re.I)
_EDGE_OPEN = re.compile(r"^[\s\"'“(\[]*(?:\.\.\.|…)")
_EDGE_CLOSE = re.compile(r"(?:\.\.\.|…)[\s\"'”.)\]]*$")
# K018c: «headnote» - the words stand only in a decision's headnote (`verify.zone_of`): not the authority's own words,
# so it ranks with «another speaker».
# K111b: «pin» - the citation's pincite names a printed page the words are not on (`pincite.signal`): the reader who
# follows it finds other words, so it ranks right after the zone facts.
PRIORITY = ("ocr", "speaker", "headnote", "pin", "modal", "limiter", "omitted", "uncited", "digits")
NAMES = {"ocr": "an OCR layer", "speaker": "another speaker", "headnote": "the headnote only",
         "pin": "a pincite to another page", "modal": "may against must",
         "limiter": "a limiter next to the words", "omitted": "words left out", "uncited": "no citation beside it",
         "digits": "numbers"}

# K047c (2026-11-28): WHICH PART OF A LIST CAN BEAR ON THE QUOTED WORDS. The corpus text has no line breaks
# (`normalise` folds them), so a statute's «(7) …; or (8) …» or a policy page's bullets is ONE sentence to
# `sentence_spans`, and the limiter fact read every item of it: for words quoted from item (A) of a list it named an
# «except» standing in item (B). K047b measured it with this module's own predicate on a law corpus of 302 files,
# every item of every list «quoted» whole: 11 022 items, the fact fired on 7 098, and 4 530 of the words it named sat
# in a sibling or a cousin item. A plain cut at every item start is wrong too - it lost 480 firings that a reading by
# levels keeps: a list's lead-in governs every item («if-», «Other than …, subsection (a) shall not be applicable
# to»), so do the item's own sub-items, words after the last item («; unless the materials are promptly published»,
# 5 U.S.C. 552(a)(2)), and an ancestor whose item is printed «( 1 )» (eCFR's italic numerals, a level of their own).
# So the fact reads, before the words, the lead-in and the text of the items they stand in (outermost first); after
# them, their own item and its sub-items up to the next item of its level or an outer one, and a flush tail. The same
# census under this rule: 4 488 firings, no named word in a sibling or cousin item; 20 of the 2 610 dropped firings,
# drawn at random and read by hand: none bore on the quoted item. On a copy of a filed petition: 27 -> 25 firings, the
# two that rested only on a sibling item gone. A sentence with fewer than two item starts, and words that stand in
# the lead-in, keep the whole sentence. This decides only which clean quotations come first in part 2 - never a
# verdict, a REPORT.md line or the exit code - and `LIMITER_RE` (verify.py) is untouched: it also drives `check`'s
# truncation verdicts.
# An item starts at «(x)» / «( x )» (a letter, a roman numeral, a number) after «;», «:», «--», «—» or a single «-»
# that does not follow a closing bracket («if- (1)», «if-(1)»; never the range «(i)-(iii)»), «and» / «or» between them
# allowed; or at a «*» / «•». K136: `normalise` drops the space between a dash and the «(» after it, so the lead-in's
# dash reads «if-(1)» - the space can no longer tell it from a range; the bracket before the hyphen does.
_TOK = re.compile(r"\(( ?)([a-z]{1,2}|[ivx]{1,5}|[A-Z]{1,2}|[IVX]{1,5}|\d{1,3})( ?)\)")
_ITEM = re.compile(r"(?:(?<=[;:])|(?<=--)|(?<=—)|(?<=[^-)\]]-))\s*(?:(?:and|or)\s+)?(?=" + _TOK.pattern + r"\s)"
                   r"|(?:(?<=^)|(?<=\s))(?=[*•]\s)")
_FLUSH = re.compile(r";\s+(?=[a-z])")
_ROMAN = frozenset("i ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi xvii xviii xix xx".split())


def _levels(text, starts):
    """[(start, level)]: «n» a number, «a» / «A» a letter, «r» / «R» a roman numeral, «aa» / «AA» a doubled letter,
    «*» a bullet; a token printed with inner spaces («( 1 )») is a level of its own («_»). A lone i / v / x right
    after h / u / w is the next letter, not a numeral."""
    out, last = [], {}
    for p in starts:
        m = _TOK.match(text, p)
        if not m:
            out.append((p, "*"))
            continue
        sp, t = "_" if (m.group(1) or m.group(3)) else "", m.group(2)
        if t.isdigit():
            lv = "n"
        else:
            low = t.islower()
            fam = "a" if low else "A"
            prev = last.get(fam + sp)
            if t.lower() in _ROMAN and not (len(t) == 1 and prev and len(prev) == 1 and ord(t) == ord(prev) + 1):
                lv = "r" if low else "R"
            elif len(t) == 2 and t[0] == t[1]:
                lv = fam * 2
            else:
                lv = fam
                last[fam + sp] = t
        out.append((p, lv + sp))
    return out


def _chain(lv, pos):
    """The items open at `pos`, outermost first: a level seen again closes every item opened after it."""
    stack = []
    for p, lvl in lv:
        if p > pos:
            break
        if any(x[1] == lvl for x in stack):
            while stack[-1][1] != lvl:
                stack.pop()
            stack.pop()
        stack.append((p, lvl))
    return stack


def bearing_parts(sent, a, b):
    """K047c: the parts of `sent` that can bear on its words sent[a:b] - ([(x, y)] before them, [(x, y)] after them,
    where the list's lead-in ends or None, where a flush tail starts or None). The comment above says why."""
    starts = [m.end() for m in _ITEM.finditer(sent)]
    if len(starts) < 2:
        return [(0, a)], [(b, len(sent))], None, None
    lv = _levels(sent, starts)
    head = lv[0][0]
    if a < head:                            # the words stand in the lead-in: every item is theirs
        return [(0, a)], [(b, len(sent))], None, None
    pos = [p for p, _l in lv]
    before = [(0, head)] + [(p, min(next((q for q in pos if q > p), len(sent)), a)) for p, _l in _chain(lv, a)]
    keep = {lvl for _p, lvl in _chain(lv, max(a, b - 1))}
    cut = next((p for p, lvl in lv if p >= b and lvl in keep), len(sent))
    after, flush = [(b, max(b, cut))], None
    fm = _FLUSH.search(sent, lv[-1][0])
    if fm and fm.end() >= cut:
        after.append((fm.end(), len(sent)))
        flush = fm.end()
    return before, after, head, flush


def _mentioned(sent, s, e):
    """K047e: the word sent[s:e] is MENTIONED, not used - right after «the term / phrase / words» (8 CFR 245.1(d)(2):
    «The parenthetical phrase other than through no fault …», no quotation marks in the indexed text), or inside a
    quoted fragment of at most four words («by striking "(but only"», «"child only" TANF benefits»). A negation or
    «only» after the frame is the term's own predicate - «Such term does not include …» limits the definition - so
    the frame never makes those a mention (4 of 5 frame skips read on the first census run were such predicates)."""
    w = sent[s:e].lower()
    if w not in _NEGATIONS and w != "only" and _MENTION_FRAME.search(sent, max(0, s - 50), s):
        return True
    o, c = sent.rfind('"', max(0, s - 60), s), sent.find('"', e, e + 60)
    if o < 0 or c < 0:
        return False
    opens = (o == 0 or sent[o - 1] in " ([—–-") and not sent[o + 1:o + 2].isspace()
    closes = not sent[c - 1:c].isspace() and (c + 1 == len(sent) or sent[c + 1] in " .,;:)]!?'—–-")
    return opens and closes and len(sent[o + 1:c].split()) <= 4


def _not_a_limit(sent, s, e):
    """K047e: True when the `_LIMITS` word sent[s:e] limits nothing (the comment above `_LIMITS` has the counts): a
    mention; «provided» that is no proviso; a list that is «not limited to» or a «not only … but also»; «may or may
    not»; «as if» / «as though»; «absent» an adjective; «save» the verb or USCIS's SAVE. The sentence around the word
    decides, never a list of what may follow it."""
    w = sent[s:e].lower()
    if _mentioned(sent, s, e):
        return True
    if w == "provided":                     # a proviso: after a clause break, before «that» / «however» / «further» or
        lo = max(0, s - 40)                 # a determiner; «that:» opens a quoted text and a statute citation is the
        return not (_CLAUSE_BREAK.search(sent, lo, s) and not _STAT_CITE.search(sent, lo, s)    # subject of a verb
                    and _PROVISO_AFTER.match(sent, e))
    if w == "but":
        return bool(_BUT_WIDENS.match(sent, e))
    if w in _NEGATIONS and _WIDENS.match(sent, e):
        return True
    if w in ("only", "solely", "exclusively", "limited to", "restricted to") and _NOT_BEFORE.search(sent, max(0, s - 30),
                                                                                                  s):
        return True
    if w == "may not" and re.search(r"\bor\s+$", sent[max(0, s - 10):s], re.I):
        return True
    if w in ("if", "though") and re.search(r"\bas\s+$", sent[max(0, s - 10):s], re.I):
        return True
    if w == "absent":
        return bool(_BE_BEFORE.search(sent, max(0, s - 20), s) or re.match(r"\s+from\b", sent[e:e + 10], re.I))
    if w == "save":
        return sent[s:e].isupper() or not _SAVE_AFTER.match(sent, e)
    return False


def first_limit(sent, spans):
    """(word, position) of the first `_LIMITS` match in the `spans` of `sent` that limits something (`_not_a_limit`),
    read in order, or None. Each span is searched as a string of its own: a flush «unless» opening one matches as at
    the start of a sentence; whether a word limits is read in the whole sentence around it."""
    for x, y in spans:
        for m in _LIMITS.finditer(sent[x:y]):
            if not _not_a_limit(sent, x + m.start(1), x + m.end(1)):
                return m.group(1), x + m.start(1)
    return None


def next_limit(nxt):
    """K047e: the `_LIMITS` word that opens the sentence `nxt` and limits something, or None."""
    s = _ENUM.sub("", nxt)
    m = _LIMITS.match(s)
    return m.group(1) if m and not _not_a_limit(s, m.start(1), m.end(1)) else None


def _beyond(gap, past, shown, side):
    """«, N characters before / after the quoted words - beyond the passage shown» when the named word is not
    inside the passage the list prints (`past` = how far it reaches from the words), else ""."""
    if shown is None or past <= len(shown):
        return ""
    return ", %d characters %s the quoted words - beyond the passage shown" % (gap, side)


def signals(row, pas, claims):
    """[(name, note)] - plain facts about one clean quotation, in PRIORITY order. A note says what is there; it never
    grades the quotation."""
    q = row.get("quote") or ""
    out = []
    lab = ocr_label(row.get("ocr_layer"))
    if lab:
        out.append(("ocr", "%s - the words were compared with what the OCR read, not with the page" % lab))
    if row.get("verdict") == "WRONG_SPEAKER":
        out.append(("speaker", "the source recites someone here (a commenter, a party, a dissent)%s"
                    % ((": " + _flat(row.get("detail"))[:200]) if row.get("detail") else "")))
    if (row.get("zone") or {}).get("zone") == "headnote":
        out.append(("headnote", "the words stand only in the decision's headnote - the summary added above the opinion "
                    "when it was published - and nowhere in the opinion itself"))
    pin = pin_signal(row)                                   # K111b
    if pin:
        out.append(("pin", pin))
    pm = _PERMIT.search(q)
    if pm:
        for c in claims:
            om = _OBLIGE.search(" ".join((c.get("outside") or "", c.get("lead") or "")))
            if om:
                out.append(("modal", "the source says «%s»; the sentence around it says «%s»"
                            % (pm.group(1), om.group(1))))
                break
    if pas:
        # K047c: in a list only the lead-in, the items the words stand in and a flush tail count (`bearing_parts`).
        # A list the window cut is read whole (`_whole_sentence`); any other sentence the window cut stays cut, as
        # before K047c, and a lead-in or a flush tail is named as such only in a sentence read whole.
        found, quoted = [], "".join(t for t, _q in pas["pieces"])
        own, nxt = pas["own_before"] + quoted + pas["own_after"], pas["next"]
        a, b = len(pas["own_before"]), len(pas["own_before"]) + len(quoted)
        cut_a, cut_b = pas.get("own_cut") or (False, False)
        before, after, lead, flush = bearing_parts(own, a, b)
        whole = pas.get("own_whole")
        if whole:
            parts = bearing_parts(*whole[:3])
            if parts[2] is not None:            # the words stand in an item of a list: read the whole list
                (own, a, b, nxt), (before, after, lead, flush), cut_a, cut_b = whole, parts, False, False
        # Where in the list, never what the word does there: the splitter can glue a sentence before a list onto it
        # (K047b: a word 5 780 characters back, across a GPO «``»), so «the lead-in» would claim too much.
        hit = first_limit(own, before)
        if hit:
            w, p = hit
            found.append("«%s» earlier in the quoted words' own sentence%s%s" % (
                w, ", before the first item of the list they stand in" if lead is not None and p < lead and not cut_a
                else "", _beyond(a - p, a - p, pas.get("before"), "before")))
        hit = first_limit(own, after)
        if hit:
            w, p = hit
            found.append("«%s» later in their own sentence%s%s" % (
                w, ", after the last item of the list they stand in" if flush is not None and p >= flush and not cut_b
                else "", _beyond(p - b, p + len(w) - b, pas.get("after"), "after")))
        w = next_limit(nxt)
        if w:
            found.append("«%s» opening the next sentence" % w)
        if found:
            out.append(("limiter", "in the source: " + "; ".join(found)))
        gaps = [t for t, quoted in pas["pieces"] if not quoted]
        edge = [w for w, rx in (("opens", _EDGE_OPEN), ("closes", _EDGE_CLOSE)) if rx.search(q)]
        if gaps or edge:
            out.append(("omitted", "; ".join(
                (["words left out between the quoted pieces: %d characters, in italics below"
                  % sum(len(_flat(g)) for g in gaps)] if gaps else []) +
                ["the quotation %s with an ellipsis - the words it leaves out stand in the passage" % w
                 for w in edge])))
    if not row.get("near"):
        out.append(("uncited", "no citation printed beside the quotation; the words were found in `%s`"
                    % (row.get("where") or "?")))
    if re.search(r"\d", q):
        out.append(("digits", "numbers in the quotation"))
    return out


def order_key(entry):
    """Strongest fact first, then more facts, then the quotation used in more places, then REPORT.md's order."""
    names = [n for n, _note in entry["signals"]]
    top = min((PRIORITY.index(n) for n in names), default=len(PRIORITY))
    return (top, -len(names), -len(entry["places"]), -len(entry["row"].get("sites") or ()), entry["index"])


def build(res):
    """The list's entries: every row with a site in the filed tier, flagged ones first in REPORT.md's order (the
    rows arrive sorted that way), then the clean ones by `order_key`."""
    corpus = res.get("corpus")
    bodies = {rel: body for t, rel, body, _m in (res.get("docs") or []) if str(t)[:1] == TIER}
    proj, entries, cuts = {}, [], {}
    for k, r in enumerate(res.get("rows") or []):
        files = sorted({s["file"] for s in r.get("sites") or () if str(s.get("tier"))[:1] == TIER})
        if not files:
            continue
        places = []
        for rel in files:
            if rel not in bodies:
                continue
            if rel not in proj:
                proj[rel] = _alnum_projection(bodies[rel])
            places += [(rel, claim(bodies[rel], a, b)) for a, b in _occurrences(proj[rel], r["quote"])]
        segs = locate(r["quote"], r["verdict"], r.get("where_abs"), corpus)
        pas = None
        if segs:
            src, where = corpus.text_of(r["where_abs"]), r["where_abs"]
            if where not in cuts:
                cuts[where] = _cuts(src, where, getattr(corpus, "cache_dir", None))
            pas = passage(src, segs, cuts=cuts[where])
        flagged = r["verdict"] not in CLEAN
        entries.append({"row": r, "index": k, "flagged": flagged, "places": places, "passage": pas,
                        "signals": [] if flagged else signals(r, pas, [c for _f, c in places])})
    return [e for e in entries if e["flagged"]] + sorted((e for e in entries if not e["flagged"]), key=order_key)


def counts(entries):
    rest = [e for e in entries if not e["flagged"]]
    return {"quotations": len(entries), "flagged": len(entries) - len(rest), "rest": len(rest),
            "facts": {n: sum(1 for e in rest if any(s == n for s, _x in e["signals"])) for n in PRIORITY},
            "none": sum(1 for e in rest if not e["signals"])}


def summary(c):
    """One line - the console and the file say the same."""
    facts = ", ".join("%s %d" % (NAMES[n], c["facts"][n]) for n in PRIORITY)
    return ("%d quotation(s) of the filed documents: %d flagged first, then %d by the facts noted (%s; none %d)%s"
            % (c["quotations"], c["flagged"], c["rest"], facts, c["none"],
               # K405e: the part-2 entries a standing read leaves out of the list (`krokai decide read`)
               "; %d of them recorded as read before - not repeated in part 2" % c["read"] if c.get("read") else ""))


def _quote_block(text, cap=None):
    t = _flat(text)
    if cap and len(t) > cap:
        t = t[:cap].rsplit(" ", 1)[0] + " …"
    return "> " + t


def _source_lines(e, lang="en"):
    r, pas = e["row"], e["passage"]
    where = r.get("where") or ""
    page = (r.get("page") or {}).get("label") if isinstance(r.get("page"), dict) else ""
    zone = (r.get("zone") or {}).get("label") if isinstance(r.get("zone"), dict) else ""   # K018c
    head = "**In the source** - `%s`%s:" % (where, "".join(", " + x for x in (page, zone) if x))
    if not pas:
        if e["flagged"]:
            return ["**In the source:** no passage shown - the quoted words are not in a source as written. "
                    "REPORT.md, section «%s», shows what was found." % label(r["verdict"], lang)]
        return ["**In the source:** no passage could be cut from `%s` - open it at the quoted words." % where]
    body = []
    for text, quoted in pas["pieces"]:
        body.append(("**%s**" if quoted else "_[left out: %s]_") % _plain(text))
    line = "%s%s %s %s%s" % ("… " if pas["cut_before"] else "", _plain(pas["before"]), " ".join(body),
                             _plain(pas["after"]), " …" if pas["cut_after"] else "")
    return [head, "> " + line.strip()]


def _read_before(reads, held, relisted, shown):
    """K405e (design K405b D12): part 2's first line when a read a person recorded left entries out of it."""
    who = {}
    for e in held:
        ev = reads[e["key"]]
        who[(ev["by"], ev["typed_by"])] = who.get((ev["by"], ev["typed_by"]), 0) + 1
    return ("**Read before - not repeated here:** %d entr%s of this part %s recorded as read, and %s words - the "
            "sentence, the quotation, the source passage, the source - have not changed since: by %s. A read is what a "
            "person stated; krokai verifies no one (`krokai decide --history` lists each line). The %d below %s no "
            "read recorded for %s words as they stand now%s."
            % (len(held), "y" if len(held) == 1 else "ies", "was" if len(held) == 1 else "were",
               "its" if len(held) == 1 else "their",
               ", ".join("%s (typed: %s) %d" % (b, t, n) for (b, t), n in sorted(who.items(),
                                                                                key=lambda x: (-x[1], x[0]))),
               shown - relisted, "has" if shown - relisted == 1 else "have", "its" if shown - relisted == 1 else "their",
               ("; %d more recorded as read stand%s first, listed again because the model you asked doubted %s this "
                "round" % (relisted, "s" if relisted == 1 else "", "it" if relisted == 1 else "them")) if relisted else ""))


def write(entries, out_dir, lang="en", sentinel="", judge=None, unread=None, reads=None):
    """READING-LIST.md in `out_dir`; returns its path. It carries the tool-output sentinel at its head, so a
    later check never counts its quotations as the matter's own writing. `judge` (K061b, `check --judge`): the
    entries arrive with the model's doubts first in part 2; the file says how part 2 was ordered and by which
    model - and nothing about any one quotation (judge.py says why). K405e (design K405b D4, D12): `reads` - {reading
    key: the latest standing read line} that `check` computed from the decision register; a part-2 entry it holds is
    left out (part 1 always whole), unless the judge doubted it this round: then it stands among the doubted with
    one line saying it was read before (the one place the file names a doubt - a read must not outlive one, X16).
    This file still keeps no marks: the register does, and every check writes the list anew from it."""
    c = counts(entries)
    reads = reads or {}
    doubted = (judge or {}).get("doubted") or ()
    held = [e for e in entries if not e["flagged"] and e.get("key") in reads and id(e) not in doubted]
    relisted = [e for e in entries if not e["flagged"] and e.get("key") in reads and id(e) in doubted]
    if held:
        c["read"] = len(held)
    hide = {id(e) for e in held}
    part2 = ("Part 2 holds the rest, ordered by the facts noted beside each one - %s - and then the ones with "
             "none of them." % ", ".join(NAMES[n] for n in PRIORITY))
    head2 = "## Part 2 - the rest, by the facts noted (%d)"
    if judge:
        part2 = ("Part 2 holds the rest. You asked a model to read them (`check --judge %s`, model `%s`; it was "
                 "sent each one's draft sentence, quotation, citation and passage as shown here): the ones it "
                 "doubted come first, then the others, each group ordered by the facts noted beside each one - "
                 "%s. The model's doubt only moved a quotation up; a quotation it did not doubt is not cleared "
                 "by it, so read every passage." % (judge["channel"], judge["model"],
                                                    ", ".join(NAMES[n] for n in PRIORITY)))
        head2 = "## Part 2 - the rest, a model's doubts first, then by the facts noted (%d)"
    md = ["<!-- %s : generated by `krokai check` - the quotations of the filed documents beside their sources. "
          "Not a primary source and not our argument. -->" % sentinel,
          "# Reading list - the filed documents' quotations beside their sources", "",
          QUOTED_IS_DATA + " This list is part of the matter's record with REPORT.md beside it.", "",   # K413
          "Every quotation in the filed documents (tier A), the sentence that uses it and the passage of the "
          "source it was found in. The check compared the words; whether a passage supports the sentence that "
          "quotes it is a question of reading, which no word comparison answers - read each passage and answer "
          "the question under it yourself.", "",
          "Part 1 holds the quotations the check flagged, in REPORT.md's order (REPORT.md says what is wrong with "
          "each). %s This file keeps no marks: every `krokai check` writes it anew." % part2, "",
          summary(c) + ".", ""]
    # K109: «every quotation in the filed documents» is read as complete - name the filed files whose text was never
    # read (`unread`: run.scan_matter's records for tier A), so nobody takes this list for all of them.
    hard = [u for u in unread or [] if u.get("kind") != "format"]
    soft = [u for u in unread or [] if u.get("kind") == "format"]
    if hard:
        md += ["🔴 NOT READ - %d filed document(s) could not be read, so none of their quotations is in this list: %s."
               % (len(hard), "; ".join("`%s` (%s)" % (u["file"], u["why"]) for u in hard)), ""]
    if soft:
        md += ["🟡 NOT READ - %d file(s) in the filed folder are in a format `check` does not read, so their quotations "
               "are not in this list: %s." % (len(soft), ", ".join("`%s`" % u["file"] for u in soft)), ""]
    if not entries:
        md += ["No quotation was found in a document of the filed tier (A). REPORT.md covers every tier.", ""]
    n = 0
    for part, title in ((True, "## Part 1 - flagged (%d)" % c["flagged"]),
                        (False, head2 % (c["rest"] - len(held)))):
        sel = [e for e in entries if e["flagged"] is part]
        if not sel:
            continue
        md += [title, ""]
        if not part and held:
            md += [_read_before(reads, held, len(relisted), c["rest"] - len(held)), ""]
        for e in sel:
            if id(e) in hide:
                continue
            n += 1
            r = e["row"]
            # K405e (D4): a part-2 entry's id - its reading key's first 8 hex digits, the words `krokai decide read`
            # takes; an id, never a verdict; none on part 1 (it takes no read) or on an entry that shows no passage or
            # no draft sentence (a read binds the words read)
            md += ["### %d. %s%s" % (n, "; ".join(r.get("cites") or ()) or "no citation printed beside it",
                                     " · r-%s" % e["key"][:8] if not part and e.get("key") else ""), ""]
            if part:
                md += ["**%s** - %s" % (label(r["verdict"], lang), meaning(r["verdict"], lang)), ""]
            else:
                if id(e) in doubted and e.get("key") in reads:
                    ev = reads[e["key"]]
                    md += ["**Read before:** line %d of the decision register, stated by %s (typed: %s) at %s - "
                           "listed again: the model you asked put it among the ones it doubted this round. Read it "
                           "again." % (ev["_line"], ev["by"], ev["typed_by"], ev["at"][:10]), ""]
                md += ["**Noted:** " + (" · ".join(note for _n, note in e["signals"]) or "nothing"), ""]
            for j, (rel, cl) in enumerate(e["places"][:PLACES]):
                if cl["lead"]:
                    md += ["**In the draft** - `%s`, the sentence before the quotation:" % rel,
                           _quote_block(cl["lead"]), ""]
                else:
                    md += ["**In the draft** - `%s`:" % rel, _quote_block(cl["shown"]), ""]
            if len(e["places"]) > PLACES:
                md += ["… and %d more place(s) in the draft." % (len(e["places"]) - PLACES), ""]
            if not e["places"]:
                md += ["**In the draft:** used in %s" % ", ".join("`%s`" % f for f in dict.fromkeys(     # K278: a file once
                    s["file"] for s in r.get("sites") or () if str(s.get("tier"))[:1] == TIER)), ""]
            md += ["**Quoted:**", _quote_block(r["quote"]), ""]
            md += _source_lines(e, lang) + [""]
            if e["passage"]:
                md += [QUESTION, ""]
    path = os.path.join(out_dir, FILE)
    io.open(path, "w", encoding="utf-8", newline="\n").write("\n".join(md))
    return path, c
