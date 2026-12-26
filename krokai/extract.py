# -*- coding: utf-8 -*-
"""Pulling the quoted spans out of a document you wrote.

This is the half nobody expects to be hard. It is, and every simplification below was tried first
and produced false alarms - which is the failure that kills a checker, because a tool that cries
wolf stops being read inside a week.
"""
from __future__ import annotations

import bisect
import functools
import re
import unicodedata

from .citations import rendered_view
from .normalize import (normalise, strip_markdown, is_mostly_cyrillic, alnum)

__all__ = ["extract_quotes", "quote_places", "blocks", "not_examined", "DEFAULT_MIN_LEN"]

# Below this length every ordinary phrase in the prose becomes a "quotation", the report fills with
# noise, and a report nobody reads catches nothing.
DEFAULT_MIN_LEN = 45

_NEW_BLOCK = re.compile(r"^(#{1,6}\s|[-*+]\s|\d+[.)]\s|\||>)")


def blocks(text):
    """Split into PARAGRAPHS, not lines.

    🔴 Markdown wraps a quotation across lines, and a line-based extractor sees the wreckage:

        > "Family ties to the United States
        > and the closeness of the underlying relationships" - "Length of lawful residence...

    Line two on its own looks exactly like a mangled quotation. The first run of the original tool
    duly reported four of these as ALTERED. Every one of them was verbatim correct in the source.

    So a block is consecutive lines of the same kind, joined. **Table rows stay separate** - joining
    them would let a quotation match across two cells, inventing the opposite error.

    Yields `(kind, text)` where kind is `q` blockquote, `t` table row, `p` prose.
    """
    return [(k, b) for k, b, _o in _blocks_at(text)]


def _blocks_at(text):
    """`blocks` with, third, each block's offsets in `text`: `offs[i]` is where `block[i]` stands (the space that joins
    two lines stands where the first line's text ends). K277: so the extractor can say WHERE it found a quotation."""
    out, cur = [], []                   # cur: [(a line's text as the block keeps it, where its first character stands)]
    kind = None

    def flush():
        if cur:
            offs = []
            for j, (s, o) in enumerate(cur):
                if j:
                    offs.append(cur[j - 1][1] + len(cur[j - 1][0]))
                offs.extend(range(o, o + len(s)))
            out.append((kind, " ".join(s for s, _o in cur), offs))
        del cur[:]

    text = text or ""
    pos = 0
    for raw, piece in zip(text.splitlines(), text.splitlines(True)):
        at, pos = pos, pos + len(piece)
        s = raw.strip()
        if not s:
            flush()
            kind = None
            continue
        k = "q" if s.startswith(">") else ("t" if s.startswith("|") else "p")
        if k == "t" or kind != k or (k == "p" and _NEW_BLOCK.match(s)):
            flush()
            kind = k
        o = at + len(raw) - len(raw.lstrip())
        if k == "q":
            t = s.lstrip("> ")
            cur.append((t.strip(), o + len(s) - len(t) + len(t) - len(t.lstrip())))
        else:
            cur.append((s, o))
    flush()
    return out


# 🔴 K049 (2026-11-28, the re-rank after K045d). Quoted spans were found by a regex per quote style,
# `"([^"]{45,})"` run left to right. A short quoted term before a long quotation broke it: the term
# is under 45 characters, so the scan moved on and RESTARTED AT THE TERM'S CLOSING MARK - the
# drafter's prose up to the long quotation's OPENING mark became a «quotation» (NOT FOUND: a false
# alarm), and the long quotation, its opening mark already spent, was never examined. Nothing said
# so. Measured on a copy of the matter: the filed petition carried 2 long quotations never examined
# and 9 rows of its own prose; the I-140 letter 14 and 92. A language model writes straight quotes,
# so the commonest drafting style was the one read wrong.
#
# So the marks are PAIRED first and the length filter runs after. An opening mark waits on a stack;
# a closing mark takes the nearest one waiting. Curly quotes and guillemets say which they are; a
# straight quote is told by its neighbours - CommonMark's smart-quote test (spec 0.31.2,
# «left-flanking delimiter run»; commonmark.js `scanDelims`: a quote opens when it is left-flanking
# and not right-flanking, and closes when it is right-flanking). The test and not a 1-2 / 3-4
# count: on the same copy 54 paragraphs hold an odd number of straight marks - mostly a quotation
# opened in one paragraph and closed in a later one - and a count shifts every pair after the first
# unpaired mark. A mark that pairs with nothing is listed by `not_examined` (`unpaired`), never
# guessed into a quotation.
#
# 🔴 K049c (2026-11-29, K049's outside panel read by K103 pass 1). The flanking test alone lost
# quotations that 0.26.0 had examined, on ordinary legal typography: a straight mark with
# punctuation on BOTH sides is both left- and right-flanking, and K049 read every such mark as a
# closer - a Bluebook parenthetical («("[T]he …")», «("§ …")»), an em dash or bold before «"§»;
# a closing mark glued to a footnote number («."1») was read as an opener, so the quotation was
# lost and, with a later mark, our prose was examined instead; a stray «„» was closed by the next
# «“» of an English quotation; a long quotation inside another was dropped with the inner span. 6
# of 10 reviewers found these by running the code; K049's own pins and the matter's copy never
# held the shapes (`private\reports\K103\K049-panel-triage.md`). So a straight mark the
# neighbours cannot decide is «either»: it CLOSES a quotation waiting for one, else it opens.
# Decided by the neighbours: after «(» or «[» a mark opens (cmark `src/inlines.c` 478-482 - its
# reference smart-quote rule; commonmark.js lacks it), and so after a dash; before «)» or «]» it
# closes. «“» closes a waiting «„» only where it can close (no space before it). Every pair of
# `min_len` or more is examined, an inner quotation too (0.26.0 examined it).
def _punct(c):
    return unicodedata.category(c)[0] in "PS"


_OPEN_AFTER = "([—–-"         # a straight mark right after these, before a non-space, opens
_CLOSE_BEFORE = ")]"           # ... and right before these, after a non-space, closes
_CLAUSE_END = ".,;:!?"         # «."1» - a closing mark glued to the footnote number after it


def _straight_role(s, i):
    """'open', 'close' or 'either' for the straight quote at `s[i]`; the text's edges count as
    spaces. 'either' closes a quotation that waits for a mark and otherwise opens one."""
    a = s[i - 1] if i > 0 else " "
    b = s[i + 1] if i + 1 < len(s) else " "
    left = not b.isspace() and (not _punct(b) or a.isspace() or _punct(a))
    right = not a.isspace() and (not _punct(a) or b.isspace() or _punct(b))
    if left and a in _OPEN_AFTER:
        return "open"
    if right and b in _CLOSE_BEFORE:
        return "close"
    if left and not right:
        return "either" if a in _CLAUSE_END and not b.isalpha() else "open"
    if right and not left:
        return "close"
    if right:
        return "either"             # both-flanking: «**"§», «5"an», «term"shall"to»
    return "either"                 # spaces on both sides: a padded quotation


_CLOSER_OF = {"”": "“", "»": "«"}


def _pairs(blk, nested=False):
    """`(spans, loose)`: the text of every OUTERMOST quoted span of `blk` (with `nested`, every
    span, an inner quotation too), in reading order, and the offsets of the quotation marks that
    pair with nothing. «„…“» (German / Russian) pairs too, so its closing mark is not read as an
    opening one."""
    pairs, loose = _pair_offsets(blk, nested)
    return [blk[a + 1:b] for a, b in pairs], loose


def _pair_offsets(blk, nested=False):
    """`_pairs` as offsets: `([(opening mark, closing mark)], loose)` in `blk` (K277)."""
    waiting = {'"': [], "“": [], "«": [], "„": []}
    pairs, loose = [], []
    for i, ch in enumerate(blk):
        if ch == '"':
            role = _straight_role(blk, i)
            if role == "open" or (role == "either" and not waiting['"']):
                waiting['"'].append(i)
            elif waiting['"']:
                pairs.append((waiting['"'].pop(), i))
            else:
                loose.append(i)
        elif ch == "“" and waiting["„"] and i > 0 and not blk[i - 1].isspace():
            pairs.append((waiting["„"].pop(), i))
        elif ch in waiting:
            waiting[ch].append(i)
        elif ch in _CLOSER_OF:
            st = waiting[_CLOSER_OF[ch]]
            if st:
                pairs.append((st.pop(), i))
            else:
                loose.append(i)
    loose += [i for st in waiting.values() for i in st]
    spans, end = [], -1
    for a, b in sorted(pairs):
        if nested or b > end:           # without `nested`: not inside the outer span before it
            spans.append((a, b))
            end = max(end, b)
    return spans, sorted(loose)


def _split_blockquote(line):
    """A blockquote line is frequently NOT one quotation. Three shapes measured on a real corpus:

        «A» · «B»                              two separate quotations joined by our own bullet
        "text." Matter of Blas, 15 I&N Dec.    a quotation followed by the citation for it
        > «text» - and our own commentary      a quotation plus a gloss on the same line

    Treating the whole line as one quotation makes all three fail against a real source, and that
    failure is **indistinguishable from fabrication**. If the line contains complete quoted spans,
    those spans ARE the quotations and everything around them is ours.
    """
    return [line[a:b] for a, b in _split_blockquote_at(line)]


def _split_blockquote_at(line):
    """`_split_blockquote` as `[(start, end)]` in `line` (K277)."""
    inner = [(a + 1, b) for a, b in _pair_offsets(line)[0] if b - a - 1 >= 20]
    return inner if inner else [(0, len(line))]


# A blockquote containing a markdown HEADING is a callout box, not a quotation of law.
#
# 🔴 Measured on the first real run: this toolkit's own quote-bank template puts its house rules
# inside a `>` block for emphasis, and the whole block was extracted as a quotation and reported
# NOT FOUND - a false alarm manufactured by the tool's own template. Callout blocks are common in
# real memoranda too.
#
# The test is deliberately narrow. `## ` inside quoted statutory text essentially never happens,
# whereas numbered lists inside quoted statutes happen constantly - so a heading marker is the
# signal and a numbered list is NOT. Quoted spans *inside* the callout are still extracted by the
# pattern pass below, so a genuine quotation inside a warning box is not lost.
_CALLOUT_RE = re.compile(r"(?:^|\s)#{1,6}\s")


def extract_quotes(text, min_len=DEFAULT_MIN_LEN, drop_cyrillic=True):
    """Quoted spans plus markdown blockquote blocks. Deduplicated, original order preserved.

    `drop_cyrillic` filters out the drafter's own commentary when the working language differs from
    the language of the law. Turn it off if you quote sources in Cyrillic.
    """
    return [q for q, _p in quote_places(text, min_len, drop_cyrillic)]


def quote_places(text, min_len=DEFAULT_MIN_LEN, drop_cyrillic=True):
    """`extract_quotes` with WHERE the extractor found each quotation: `[(quote, [(start, end), ...])]` - the same
    quotations in the same order, each with every place it stands quoted in `text` (between its quotation marks, or the
    blockquote), in text order. K277: the rings are read there, never where its first words stand first."""
    found = []
    for kind, blk, offs in _blocks_at(text):
        for a, b in _pair_offsets(blk, nested=True)[0]:              # K049 / K049c
            if b - a - 1 >= min_len:
                found.append((blk[a + 1:b], offs[a + 1], max(offs[a + 1], offs[b - 1] + 1)))
        if kind == "q" and len(blk) >= min_len and not _CALLOUT_RE.search(blk):
            found += [(blk[a:b], offs[a], offs[b - 1] + 1) for a, b in _split_blockquote_at(blk)]

    out, places = [], {}
    for q, s, e in found:
        q = strip_markdown(q).strip()
        if drop_cyrillic and is_mostly_cyrillic(q):
            continue
        if len(q) < min_len:
            continue
        key = normalise(q).lower()
        if key not in places:
            places[key] = []
            out.append((q, places[key]))
        if (s, e) not in places[key]:
            places[key].append((s, e))
    for _q, p in out:
        p.sort()
    return out


def citation_window(body, quote, packs, near=140, far=400):
    """The citations standing next to a quotation, in two rings, and the difference matters.

    * **near** (±140 characters of the span, and NOT inside it) is the quotation's *address*. A
      reference inside the quoted text is part of the quoted text - it is what the source cites,
      not where the source lives. Measured: `"...limits stated in 8 C.F.R. § 214.2(f)(6)"` inside a
      quotation from an agency newsletter bound that quotation to part 214, and the resulting
      mismatch was an accusation against an innocent document.

    * **far** (±400) is used only to classify a MISS. A citation in the same paragraph tells you
      whether the corpus ought to have contained the source at all; it does not tell you the
      address.

    Returns `(near_cites, far_cites)`.

    🔴 R76 (F1, execution-proven; kimik3/lunapro/agy37flash converged): the raw `body.find`
    fails for any quotation that `blocks()` re-joined across line breaks or that
    `strip_markdown` cleaned - i.e. most wrapped blockquotes - and the miss was SILENT:
    empty rings, the address layer off, and a NOT_FOUND misclassified «evidentiary». The
    fallback below maps the probe into the raw body through the alphanumeric projection,
    the same walk `_punctuation_detail` uses. K277: a place known to the caller first (`at`), else the first place
    the quotation stands QUOTED; this walk only for a quotation the text never quotes.

    🔴 K104d: both rings are counted in the characters the PAGE shows - see `_page`.
    """
    return citation_sites(body, quote, packs, near, far)[:2]


# 🔴 K342b + K328 (2026-12-14, 2026-12-26): WHICH PLACES SPEAK FOR A QUOTATION. `check` keeps one row per distinct
# quotation and a site per place it stands (K278). K342b let a FOUND quotation's address be made by its tier A / B places
# only - a research note's citation had addressed the filed text. Every other reading still pooled every place, every
# tier: measured on fresh matters (private record K328 §1), a research/ note quoting the same words under the right
# exhibit turned a filed sentence citing the WRONG exhibit from exit 1 into exit 0 under `--filing` (K439x6's C21), a
# note naming an exhibit passed a filed quotation that names none (4 -> 0), and a note citing a regulation for a
# correctly attributed exhibit quotation made it red (0 -> 1). Tier C is never graded as filed (AGENTS.md rule 1): it
# neither vouches for the filed text nor alarms it. The one home of the rule - `run` (address, kind, a miss's attached
# citations) and `exhibit_quote` (which exhibits a row asks) read it here.
def speaking_places(sites):
    """The places that speak for a quotation: its tier A / B places when it stands there, else all of them."""
    filed = [s for s in sites or () if (s.get("tier") or "")[:1] in ("A", "B")]
    return filed or list(sites or ())


def citation_sites(body, quote, packs, near=140, far=400, at=None):
    """`citation_window`'s two rings and, third, K111b's reading of the near ring: `[(citation, after)]` - each near
    citation in page order with the page text written right after it (where a pincite stands: «21 I&N Dec. 296, 299»);
    fourth, K179b's ATTACHMENT - which reference the drafter attached to the quotation (`_attachment`). ONE walk for
    all - the R76 lesson: a second locate-and-ring for the pincite would drift from the address's. `at` - the place
    `(start, end)` in `body` the quotation stands (`quote_places`); without it, its first quoted place (K277)."""
    ring = _ring(body, quote, packs, far, at)
    if ring is None:
        return [], [], [], _nothing_attached()
    page, a, b, hits = ring
    near_c, far_c, after = [], [], []
    for text, pos, end in hits:
        if text not in far_c:
            far_c.append(text)
        inside = a <= pos < b
        if not inside and (a - near <= pos < b + near):
            if text not in near_c:
                near_c.append(text)
            # K111b: a pincite in ANOTHER paragraph belongs to another sentence - the ring is 140 characters wide and
            # crosses a paragraph break, so the next paragraph's «21 I&N Dec. 296, 299» would pin this quotation too.
            if _PARA_BREAK.search(page[end:a] if end <= a else page[b:pos] if pos >= b else ""):
                continue
            cut = page[end: end + _AFTER_LEN]
            if end + _AFTER_LEN >= len(page):
                cut += "\n\n"                       # the page ends here: the end of the text ends a pincite too
            after.append((text, cut))
    att = _attachment(page, a, b, hits, packs, near, far)
    # K342b: the legal references on the quotation's own LINE, outside its words - «line_refs» all of them inside the
    # wide ring, «line_refs_near» those inside the near ring. Not what the drafter attached: `run.scan_matter` moves both
    # to the site (`run._found_near`, `address._unbound`; private record K342 §4-§5). K278: named apart from a site's
    # «line», the line number every other `file:line` of krokai prints.
    ls = page.rfind("\n", 0, a) + 1
    le = page.find("\n", b)
    le = len(page) if le < 0 else le
    own = sorted((pos, text) for text, pos, _e in hits if ls <= pos < le and not a <= pos < b and packs.is_primary(text))
    att["line_refs"] = list(dict.fromkeys(t for _p, t in own))
    att["line_refs_near"] = list(dict.fromkeys(t for p, t in own if a - near <= p < b + near))
    att["near_unit"] = _unit_near(page, a, b, hits, near)                  # K362: read by `run._fold_unit`
    att["adjacent"] = _adjacent(page, a, b, hits, packs)                   # K020b: read by `run._place_disagrees`
    return near_c, far_c, after, att


# 🔴 K020 / K020b (2026-12-26): THE CITATION RIGHT BESIDE A QUOTATION. A quotation filed at two places is one row, and its
# address is folded over the citations of every place it stands (K342b): one place citing the right rule lent its
# address to a place citing the wrong one - a letter quoting the same sentence of a regulation under its own section
# and, later, under another section read VERIFIED, and `check --filing` exited 0 (private record K328 §1). Folding each
# place on its own near ring was measured on copies of real matters (private record K020 §3): two thirds of the rows it
# would change took a NEIGHBOUR's citation - another table cell, the next table row, the next bracket of a long line,
# the next line, two paragraphs below - two of them in a guide, none in a filed letter. What told a place's own citation
# from a neighbour's was its distance: on the quotation's own line, its nearer edge a few characters from the words (3,
# 5 and 7 on the rows read as the place's own citation), no other quotation between; the nearest neighbours stood 58
# characters away and more, or on the next line. So a place disagrees only through the legal citations printed right beside its quotation: within ADJACENT
# characters, on its line, no double quotation mark between once the quotation's own marks are stripped. Not «the same
# sentence»: the citation sentence after a quotation («"…." 8 C.F.R. § 214.2(o)(3)(iv).») is its source (K362 above).
ADJACENT = 20
_DQ = "\"“”«»„"


def _adjacent(page, a, b, hits, packs, width=ADJACENT):
    """K020b: the legal citations printed right beside the quotation `[a, b)` on its page (see above), in page order."""
    out = []
    for text, pos, end in sorted(hits, key=lambda h: h[1]):
        if a <= pos < b or not packs.is_primary(text):
            continue
        if end <= a:
            gap, btw = a - end, page[end:a].rstrip(_DQ + " \t")
        elif pos >= b:
            gap, btw = pos - b, page[b:pos].lstrip(_DQ + " \t")
        else:
            gap, btw = 0, ""
        if gap <= width and "\n" not in btw and not any(c in btw for c in _DQ):
            out.append(text)
    return list(dict.fromkeys(out))


# 🔴 K362 (2026-12-14): A NEAR CITATION OF ANOTHER UNIT. The near ring is 140 characters each way, so it also holds the
# citation of the unit next door: the heading of the NEXT section after the quotation («## 8. <citation>» under the
# words of the section before it), and the citation that CLOSES the previous paragraph («… in the field." (8 CFR
# 996.1).» right before a quotation that opens its own paragraph). Measured on a real EB-1A audit and its notes
# (private record K362): every FOUND_ELSEWHERE such a citation made was false - the drafter named the source in words,
# in the section's own heading, or not at all. Kept, measured: a heading ABOVE the words (it addresses its section), a
# previous paragraph that ends «…:» (a lead-in), the next line when it is not a heading. The rules that would also cut
# the next SENTENCE's citation were rejected by the same measurement - legal writing puts a quotation's source in the
# citation sentence after it, notes put it in the next table cell, and dozens of right answers lost their address.
_HEAD_LINE = re.compile(r"[ \t]*(?:#{1,6}[ \t]|\*\*[^*\n]+\*\*[ \t]*$)")
_LEAD_IN_END = re.compile(r":[\s»\"'”’\])*]*$")


def _unit_near(page, a, b, hits, near):
    """K362: the near citations that are not another unit's (see above) - a citation kept at any place stays."""
    keep, other = [], []
    for text, pos, end in hits:
        if a <= pos < b or not (a - near <= pos < b + near):
            continue
        ls = page.rfind("\n", 0, pos) + 1
        le = page.find("\n", end)
        own_head = bool(_HEAD_LINE.match(page[ls:len(page) if le < 0 else le]))
        if pos >= b:
            elsewhere = own_head or any(_HEAD_LINE.match(x) for x in page[b:pos].split("\n")[1:])
        else:
            seg = page[end:a]
            brk = _PARA_BREAK.search(seg)
            elsewhere = bool(brk) and not own_head and not _LEAD_IN_END.search(seg[:brk.start()])
            if elsewhere and page[ls:pos].rstrip(" \t([").endswith(":"):     # «The rule provides: (8 CFR …)» leads in
                elsewhere = False
        (other if elsewhere else keep).append(text)
    return list(dict.fromkeys(keep))


_AFTER_LEN = 160    # K111b: «, 1012-15 & n.3, 1020 n.4» and more fit; a pincite never runs that far


# 🔴 K179 / K179b (2026-12-07): A MISS'S KIND AND A QUOTATION'S ADDRESS ARE ASKED OF THE REFERENCES ATTACHED TO IT.
# Until K179b any legal citation within ±400 characters made a NOT_FOUND «🔴 legal, and the source IS on this disk», and
# any within ±140 was its address. Measured on six real filed papers (private record K179), most of the quotations that
# carried the label were quotations of EVIDENCE - an article, an agency web page, a certificate - each named by an
# exhibit id on its own line; the law citation that condemned them stood in the next exhibit-list entry or in another
# paragraph, and most of them stand word for word in their exhibits. The worst label the tool prints was false on most
# of the rows it got. Citation practice attaches a citation to what it identifies: «directly following the sentence they
# support or the quotation they identify» (Cornell LII, Basic Legal Citation § 6-200, Principle 2); an introductory
# clause («Under 8 C.F.R. …, the petitioner must:») puts it before; a block quotation's citation stands under the block.
# So the references are searched in steps - the quotation's own LINE; if none, its PARAGRAPH; if none, a lead-in
# paragraph ending in «:» right before a quotation that opens its paragraph, and the paragraph under it when it STARTS
# with a reference - and the NEAREST attached reference decides; a tie goes to the legal citation. A reference inside the
# quoted words never attaches (it is what the source cites - the near ring's own rule). An exhibit whose own entry line
# carries a legal citation is a printout of that law and counts as it. Everything is cut inside the ±400 ring, so a miss
# can leave 🔴 this way, never enter it. Rejected, measured on the same rows: «an exhibit reference nearer than the law»
# (a list header's citations stand nearer than the exhibit's own id), «a paragraph break cuts the ring» (an exhibit list
# with no blank lines is one paragraph), «the first citation after it» (the authority a sentence is about stands before).
_OPENS = re.compile(r"[\s>*_\"'`" + chr(0x201C) + chr(0x201D) + chr(0x2018) + chr(0x2019) + chr(0xAB) + chr(0xBB)
                    + r"\-]*")                       # what may stand between a paragraph's start and the quotation it opens
_HEADS = re.compile(r"[\s(\[*_" + chr(0x2014) + r"\-]*")   # ... and before the reference that heads the paragraph under it
_ENTRY = re.compile(r"[\s>*+|#\-]*(?:\d+[.)]\s*)?[(\[]?")  # a list's entry line: markup, then the id
# 🔴 K184 (2026-12-07): the paragraph right under a quotation also attaches when it is a SOURCE LINE - it opens with a
# label naming where the words come from («Source:», «Link:», «URL:», «Citation:», «Available at», «Retrieved from»),
# whatever reference it holds: a citation, a URL that prints one, an exhibit entry printing a law under the link.
# Measured with found quotations as the oracle (a near citation whose document holds the words is their own; private
# record K184): on six real papers the rule above found the own citation at most sites; of the quotations it missed,
# some had a «Link: <URL>» paragraph under the words holding it - in the URL itself or in the exhibit entry under the
# link. A signal before a citation under the block («See …», «Accord …», «Cf. …») is NOT a source line: a quotation's own
# source takes no signal, «accord» introduces the sources NOT quoted, «See» one that does not state it directly (The
# Indigo Book 2.0, R4.6.1 / R4.6.3 / R4.6.4) - on the same papers the one «Accord …» under a block cited a document that
# does not hold the words.
_SOURCE = re.compile(r"[\s(\[*_]*(?:(?:sources?|links?|url|citation)[\s*_]*:|available\s+at\b|retrieved\s+from\b)",
                     re.I)


def _nothing_attached():
    return {"unit": "", "to": "", "exhibit": "", "cites": [], "near": []}


def _para_start(page, pos):
    """Where the paragraph holding `pos` starts: right after the last `_PARA_BREAK` that ends at or before `pos` -
    walked back line by line from `pos`, never from the top of a long draft."""
    j = page.rfind("\n", 0, pos)
    while j >= 0:
        k = page.rfind("\n", 0, j)
        if k < 0:
            return 0
        if not page[k + 1: j].strip(" \t\r\f\v"):
            return j + 1
        j = k
    return 0


def _caption(page, s, e, refs):
    """K179b: a paragraph that is nothing but legal citations and list numbering («## 9. 7 USCIS-PM B.8») is the
    caption of the quotation opening the paragraph under it. Measured on a real filed petition: its law quotations are
    listed that way, a heading per citation and the quoted block under it - read as no lead-in, a fabricated one there
    would have read «not attached». A word or an exhibit id makes it no caption (an exhibit list's header has both)."""
    if not refs or any(r[2] != "legal" for r in refs):
        return False
    rest, i = [], s
    for r in sorted(refs):
        rest.append(page[i:r[0]])
        i = max(i, r[1])
    rest.append(page[i:e])
    return not re.search(r"[^\W\d_]{2,}", "".join(rest))


# 🔴 K341 (2026-12-14): THE EXHIBIT BESIDE A QUOTATION IS NOT ALWAYS THE ONE IT QUOTES. Measured (private record K341:
# the links read from this ring on an AI agent's audit of a filed petition and on two real filed petitions): on the
# petitions the exhibit reference on the quotation's line is its own citation - no «same sentence» or «another
# quotation between» rule told right from wrong there, each lost right answers; on the audit most «not in its text»
# answers were another source's quotations. Each quotation there carried its OWN label - «[LABEL: «…»]», «LABEL
# («…»)»: a line of the petition, a practice page, a file path, an exhibit id with a suffix krokai does not read - while
# the line or the table named an exhibit for another quotation, and a table row or a list item took the paragraph's
# reference from another row. So a plain exhibit attachment is marked, and nothing else moves - the unit, the exhibit,
# the kind of a miss, its address: «whose» = «label» when the quotation's own label names this exhibit (also in a form
# krokai does not read as an id, «Z4_EN»), «another source» (with «label») when it names a source and not this exhibit
# - a reference krokai reads, or a first token that mixes a letter and a digit, a path, a URL; a word («the letter»,
# «Forbes») names nothing krokai can weigh against an exhibit's title - and «another row» when the paragraph's reference
# stands on another table row or list item than the quotation's own, unless it is a lead-in ending in «:» above it or
# the list item it is nested under. A parenthetical AFTER the quotation is no label: a petition describes its source
# there (a journal, a date, a sum), and a rule on it lost right answers on both petitions. `exhibit_quote` asks every
# attached exhibit as before and counts an answer other than «the words stand there» on a link that is not the
# quotation's own apart, with its reason.
_Q_OPEN = "«\"“„‘'"
_Q_CLOSE = "»\"”“’'"
_LOOSE_ID_RE = re.compile(r"([A-Z]{1,3})-0*(\d{1,4})([A-Za-z]?)")
_LEAD_WORD_RE = re.compile(r"(?i)[\s*_`]*(?:exhibits?\b|exh\.|ex\.)?[\s*_`]*")
_PATHISH_RE = re.compile(r"(?i)https?://|www\.|\\|\.(?:md|txt|pdf|docx?|html?)\b")
_ORDINAL_RE = re.compile(r"(?i)\d+(?:st|nd|rd|th)")
_ROW_ITEM_RE = re.compile(r"\s*(?:[-*+]|\d+[.)])\s")


def _row_or_item(line):
    """K341: «row» (a table row), «item» (a list item) or «» for a line."""
    if line.lstrip().startswith("|"):
        return "row"
    return "item" if _ROW_ITEM_RE.match(line) else ""


def _names_loosely(text, eid):
    """K341: `text` names the lettered exhibit `eid` in some spelling - its letters and number joined by nothing, a
    dash, an underscore, a space or a dot, any suffix after but a digit or a one-letter one («Z4_EN», «Z4», «Z-4 EN»
    for «Z-4»; never «Z-40», «Z-4a», «BZ4»). A numbered id (K347) never: a bare number is a page as often."""
    m = _LOOSE_ID_RE.fullmatch(eid or "")
    if not m:
        return False
    let, num, suf = m.groups()
    tail = r"(?i:%s)(?![A-Za-z0-9])" % re.escape(suf) if suf else r"(?![0-9])(?![A-Za-z](?![A-Za-z]))"
    return re.search(r"(?<![A-Za-z0-9])%s[-_ .]?0*%s%s" % (let, num, tail), text) is not None


def _anchor_like(label):
    """K341: the label names a source by a token, not by words - a path or a URL in it, or a first token (after the
    word Exhibit) that mixes a digit with a letter, «:», «_» or «\\» - never a bare number, a year or an ordinal."""
    if _PATHISH_RE.search(label):
        return True
    rest = label[_LEAD_WORD_RE.match(label).end():].strip(" \t*_`:")
    tok = re.split(r"[\s,;]+", rest, maxsplit=1)[0].rstrip(":.") if rest else ""
    return (any(c.isdigit() for c in tok) and any(c.isalpha() or c in ":_\\" for c in tok)
            and not _ORDINAL_RE.fullmatch(tok))


def _own_label(page, a, b, ls, le, refs):
    """K341: `(start, end)` of the quotation's own label on its line, or None - the head of the innermost bracket that
    encloses the quotation («[LABEL: «…»]»), unless the bracket explains a reference right before it («Exhibit A-1
    (stating «…»)»); when the bracket holds the quotation alone, the token right before it («LABEL («…»)»)."""
    sa, sb = a, b
    while sa > ls and a - sa < 2 and page[sa - 1] in _Q_OPEN:
        sa -= 1
    while sb < le and sb - b < 2 and page[sb] in _Q_CLOSE:
        sb += 1
    stack, o = [], None
    for i in range(ls, le):
        ch = page[i]
        if ch in "([":
            stack.append(i)
        elif ch in ")]" and stack:
            j = stack.pop()
            if j < sa and i >= sb and (o is None or j > o):
                o = j
    if o is None:
        return None
    if re.search(r"\w", page[o + 1:sa]):
        pre = page[max(ls, o - 40):o].rstrip()
        # only blanks between a reference and the bracket: it explains the reference («Exhibit A-1 (stating …)») - a
        # table cell's «|» between them does not («| Exhibit A-1 | [LABEL: «…»] |» is a label in the next cell)
        if pre and (pre.endswith(")") or any(r[1] <= o and not page[r[1]:o].strip() for r in refs)) \
                and not any(o < r[0] < sa for r in refs):
            return None
        return o + 1, sa
    m = re.search(r"[^;,.()\[\]«»]{1,40}$", page[ls:o])
    if m and re.search(r"\w", m.group(0)):
        return ls + m.start(), o
    return None


def _nested_under(page, ref_start, ref_end, ls):
    """K341: the list item at [ref_start, ref_end) is the one the item at `ls` is nested under - less indented, and no
    item between them as little indented as it."""
    def ind(x):
        return len(x) - len(x.lstrip(" \t"))
    line = page[ls:page.find("\n", ls) if page.find("\n", ls) >= 0 else len(page)]
    top = ind(page[ref_start:ref_end])
    if ind(line) <= top:
        return False
    return not any(_row_or_item(x) == "item" and ind(x) <= top for x in page[ref_end + 1:ls].split("\n"))


def _whose(out, page, a, b, ls, le, refs, first):
    """K341: mark a plain exhibit attachment by whose quotation it is (see the K341 note above)."""
    lab = _own_label(page, a, b, ls, le, refs)
    if lab is not None:
        s, e = lab
        text = page[s:e]
        inl = [r for r in refs if s <= r[0] < e]
        if any(r[2] == "exhibit" and r[3] == first[3] for r in inl) or _names_loosely(text, first[3]):
            out["whose"] = "label"
            return
        if inl or _anchor_like(text):
            out["whose"], out["label"] = "another source", " ".join(text.split()).strip(" :")[:80]
            return
    if out["unit"] != "paragraph" or not _row_or_item(page[ls:le]):
        return
    rs = page.rfind("\n", 0, first[0]) + 1
    rend = page.find("\n", first[0])
    rend = len(page) if rend < 0 else rend
    ref = page[rs:rend]
    kind = _row_or_item(ref)
    if not kind or rs == ls:
        return
    if rs < ls and (ref.rstrip(" \t*_").endswith(":")
                    or (kind == "item" and _row_or_item(page[ls:le]) == "item" and _nested_under(page, rs, rend, ls))):
        return
    out["whose"] = "another row"


def _attachment(page, a, b, hits, packs, near, far):
    """The reference ATTACHED to the quotation `[a, b)` on its page (see the K179 note above): `{"unit": "line" |
    "paragraph" | "lead-in" | "under" | "source" (K184: the source line under it) | "", "to": "legal" | "exhibit" |
    "law exhibit" | "", "exhibit": its id, "cites": the attached legal citations (a law exhibit's: those on its entry
    line), "near": those of them inside the near ring - the quotation's address}`. Nothing attached: every field empty."""
    from .exhibit_ids import text_ids       # K194b: the grammar's own module, not exhibit_check
    lo, hi = max(0, a - far), min(len(page), b + far)
    refs = [(s, e, "legal", t) for t, s, e in hits if not (a <= s < b) and packs.is_primary(t)]
    exh = [(lo + m.start(), lo + m.end(), "exhibit", eid) for eid, m in text_ids(page[lo:hi])]
    exh = [r for r in exh if not (a <= r[0] < b)]
    refs += exh
    ls = page.rfind("\n", 0, a) + 1
    le = page.find("\n", b)
    le = len(page) if le < 0 else le
    unit, att = "line", [r for r in refs if ls <= r[0] < le]
    ps = _para_start(page, a)
    brk = _PARA_BREAK.search(page, b)
    if not att:
        unit, att = "paragraph", [r for r in refs if ps <= r[0] < (brk.start() if brk else len(page))]
    src = None                               # K184: the source line under it, when one attached
    if not att:
        unit = ""                            # a lead-in or the paragraph under it - named below by the nearest
        if _OPENS.fullmatch(page[ps:a]):     # the quotation opens its paragraph: a lead-in ending in «:» before it
            e = ps
            while e > 0 and page[e - 1] in " \t\r\f\v\n":
                e -= 1
            pps = _para_start(page, e)
            lead = [r for r in refs if pps <= r[0] < e]
            if page[pps:e].endswith(":") or _caption(page, pps, e, lead):
                att += lead
        if brk:                              # the paragraph under it, when a reference heads it
            ns = brk.end()
            nxt = _PARA_BREAK.search(page, ns)
            ne = nxt.start() if nxt else len(page)
            head = ns + len(_HEADS.match(page, ns).group(0))
            if _SOURCE.match(page, ns):      # K184: a source line under it - whatever reference it holds
                src = (ns, ne)
            if src or any(ns <= r[0] < ne and r[0] <= head + 1 for r in refs):
                att += [r for r in refs if ns <= r[0] < ne]
    if not att:
        return _nothing_attached()

    def gap(r):
        return a - r[1] if r[1] <= a else r[0] - b
    first = min(att, key=lambda r: (gap(r), r[2] != "legal"))
    if not unit:
        unit = "lead-in" if first[0] < a else "source" if src and src[0] <= first[0] < src[1] else "under"
    out = _nothing_attached()
    out["unit"] = unit
    if first[2] == "exhibit":
        out["exhibit"] = first[3]
        cites = []
        # Its entry line: a line of the ring that opens with this id - never the quotation's own line, where the
        # nearest reference has already been weighed against a citation standing on it («Exhibit Q-8: "…" - as the
        # board noted later under 8 C.F.R. …» quotes the exhibit).
        for s, _e, _k, eid in exh:
            els = page.rfind("\n", 0, s) + 1
            if eid != first[3] or ls <= s < le or not _ENTRY.fullmatch(page[els:s]):
                continue
            ele = page.find("\n", s)
            ele = len(page) if ele < 0 else ele
            cites += [r for r in refs if r[2] == "legal" and els <= r[0] < ele]
        if not cites:
            out["to"] = "exhibit"
            _whose(out, page, a, b, ls, le, refs, first)            # K341: whose quotation it is - a mark only
            return out
        out["to"] = "law exhibit"
    else:
        out["to"] = "legal"
        cites = [r for r in att if r[2] == "legal"]
    for s, _e, _k, t in sorted(cites):
        if t not in out["cites"]:
            out["cites"].append(t)
        if a - near <= s < b + near and t not in out["near"]:
            out["near"].append(t)
    return out


def _ring(body, quote, packs, far, at=None):
    """Locate the quotation in the raw draft and read the citations around it on its page: `(page, a, b, hits)` -
    `page` the text the offsets index (the rendered view, or the raw text when nothing renders away), `[a, b)` the
    quotation's span there, `hits` `[(citation, start, end)]` in page offsets; None when the quotation is not there.

    🔴 K277 (2026-12-10): the quotation was located by `body.find(quote[:60])` - the FIRST place its first 60 characters
    stand, quoted or not - and every ring, the attachment, the miss's kind, the address and the pincite were read
    there. Measured on a copy of a real NIW letter (private record K266 part 1, §3-§4): 6 of 224 quotations have an
    earlier UNQUOTED place of their opening words (the drafter paraphrases a source before quoting it) and others share
    their first 60 characters with an EARLIER, different quotation; one read «no legal citation anywhere near it» at the
    paraphrase while «(Exhibit …)» stood right before the quotation itself, and a section's own `check` and the whole
    letter's disagreed on those rows. The extractor knows where it found each quotation (`quote_places`), so the place
    is handed in; a caller without one gets the first place the text stands QUOTED, and only a quotation never quoted
    in `body` falls back to the first place its words stand."""
    if at is None:
        at = _first_quoted(body, quote)
    if at is not None:
        idx, qlen = at[0], at[1] - at[0]
    else:
        idx = body.find(quote[:60])
        qlen = len(quote)
        if idx < 0:
            idx, qlen = _alnum_locate(body, quote)
            if idx < 0:
                return None
    view, offs = _page(body)
    if offs is None:                    # nothing to render: the raw text IS the page - the old arithmetic, byte for byte
        a, b, lo = idx, idx + qlen, max(0, idx - far)
        hits = packs.find_positions(body[lo: b + far], ends=True)
        page = body
    else:                               # the quotation's span on the page; both rings cut and counted there
        a, b = bisect.bisect_left(offs, idx), bisect.bisect_left(offs, idx + qlen)
        lo = max(0, a - far)
        hits = packs.find_positions(view[lo: b + far], rendered=True, ends=True)
        page = view
    return page, a, b, [(t, lo + s, lo + e) for t, s, e in hits]


# 🔴 K104d (2026-12-01): THE RINGS AROUND A QUOTATION ARE COUNTED IN THE CHARACTERS ITS PAGE SHOWS, NOT RAW MARKDOWN.
# K104c part 2 let the finder read a Markdown draft as its page renders, and the Google Docs .md export of a filed
# letter gave the same citation keys as the letter's .docx - yet two quotations still got another address or kind: the
# ±140 ring that names a quotation's address and the ±400 window a miss is classified by were counted in RAW
# characters, and the .md spends characters on markup a reader never sees (2 292 escapes and 1 228 emphasis runs in
# that letter). A regulation that starts 136 characters after its quotation on the page - and in the .docx - stood 143
# raw characters away in the .md, outside the near ring; a Policy Manual citation ending 375 characters before its
# quotation in both stood 383 away raw, and the ±400 window kept too little of it to read. Measured on six real papers
# (private record K104d): with the rings on the page, every quotation of the filed pair has the same near and far keys
# in its .md as in its .docx (before: 1 + 1 differed) - on both rows that moved there the page distance IS the .docx
# distance - and every ring that moved agrees with markdown-it-py's rendering of the paragraph to within 9 characters
# (the view keeps the block markers - `#`, `>`, a list marker - that a rendered page drops). So the quotation is
# located as before (raw), its span is mapped onto the page through `rendered_view`'s offset table, and the rings are
# cut and counted there; the finder reads the page slice as it stands. A text with nothing to render keeps the raw
# arithmetic byte for byte. One view per draft: `run.scan_matter` hands the same body to `not_examined` and to every
# quotation's `citation_window` (0.11-0.16 s for a 400K paper, times 224 quotations without this cache). A pure
# function of the text, so a caller that passes another text gets that text's page - never a stale one.
@functools.lru_cache(maxsize=1)
def _page(text):
    """`rendered_view(text)` - computed once for the draft whose quotations are being measured."""
    return rendered_view(text)


@functools.lru_cache(maxsize=1)
def _quoted_at(text):
    """{a quotation's key: the places it stands quoted} for every quoted span of `text`, any length and any script -
    once per draft, for a caller of `citation_sites` that holds a quotation without its place (K277)."""
    return {normalise(q).lower(): p for q, p in quote_places(text, 1, False)}


def _first_quoted(body, quote):
    """The first place `quote` stands quoted in `body`, or None when it stands quoted nowhere there (K277)."""
    p = _quoted_at(body).get(normalise(quote).lower())
    return p[0] if p else None


def _alnum_locate(body, quote):
    """Locate `quote` in `body` through the alphanumeric projection.

    Returns ``(raw_start, raw_length)`` of the matching span, or ``(-1, 0)``. Letters and
    digits survive every difference `blocks()`/`strip_markdown` introduce (line wraps, `> `
    markers, bold, curly quotes), so this finds what the raw `find` cannot - at the cost of a
    single O(len(body)) walk, paid only on the raw miss.
    """
    aq = alnum(quote)
    if not aq:
        return -1, 0
    positions = []
    chars = []
    for k, ch in enumerate(body):
        if ch.isalnum():
            positions.append(k)
            chars.append(ch.lower())
    i = "".join(chars).find(aq)
    if i < 0:
        return -1, 0
    start = positions[i]
    end = positions[i + len(aq) - 1] + 1
    return start, end - start


# ------------------------------------------------------------------------ what was NOT examined
# 🔴 K023 (2026-11-24; audit 2026-11-23, A1 item 3 and A2 item 1). `extract_quotes` is right to
# skip a quoted phrase under `min_len` (noise, see DEFAULT_MIN_LEN) and, when the matter says so, a
# Cyrillic one (the drafter's own commentary) - but it skipped them SILENTLY, and a paragraph that
# cites a provision without quoting it was never counted at all. So a green `check` meant «what
# was examined is clean» and was read as «everything is clean»: «sustained national or
# international acclaim», quoted beside 8 C.F.R. § 204.5(h)(3), is 43 characters and was never
# looked at. The absence of a warning is read as an all-clear - in the mammography study reviewed
# by Parasuraman & Manzey (2010), readers' detection of the cancers the computer aid left
# unmarked fell from 46 % without the aid to 21 % with it. And a drafter, person or model, who
# drops the quotation marks keeps the report green while citing more and quoting less.
#
# This function only COUNTS what the extractor left out. It never changes what is examined, so
# every verdict stays what it was, and nothing it returns reaches the exit code: it is a reading
# list, not a finding. A short quoted term and a paraphrase are ordinary legal writing, and a gate
# on these numbers would reward deleting citations - the one thing that makes a claim checkable.
# One or more blank lines; \r so that a CRLF text read as bytes still splits into paragraphs.
_PARA_BREAK = re.compile(r"\n(?:[ \t\r\f\v]*\n)+")


def _alnum_projection(text):
    """Raw offsets and lowercased characters of every letter and digit in `text` - built once per
    document, then searched for every quotation (the per-call walk `_alnum_locate` pays each time).
    One character in, one character out, so an offset in the projection is an offset in `text`."""
    pos, chars = [], []
    for k, ch in enumerate(text):
        if ch.isalnum():
            pos.append(k)
            chars.append(ch.lower()[:1])
    return pos, "".join(chars)


def _occurrences(proj, quote):
    """Every raw `(start, end)` of `quote` in the projected text. Letters and digits survive what
    `blocks()` and `strip_markdown` change (line wraps, `> ` markers, emphasis, curly quotes), so
    this finds a wrapped blockquote that a raw `find` misses - and finds every occurrence, not the
    first, because `extract_quotes` deduplicates a quotation used twice in one file."""
    pos, joined = proj
    aq = "".join(ch.lower()[:1] for ch in quote if ch.isalnum())
    out, i = [], joined.find(aq) if aq else -1
    while i >= 0:
        out.append((pos[i], pos[i + len(aq) - 1] + 1))
        i = joined.find(aq, i + len(aq))
    return out


def _ours_cyrillic(before, after):
    """K049c: an unpaired mark in our own Cyrillic text - Cyrillic or no letters on both sides of
    it, Cyrillic on at least one. The whole excerpt was asked before, so a Russian lead-in hid the
    English quotation after it that never closed."""
    def side(s):
        return is_mostly_cyrillic(s) or not any(c.isalpha() for c in s)
    return side(before) and side(after) and (is_mostly_cyrillic(before) or is_mostly_cyrillic(after))


def not_examined(text, examined, packs=None, min_len=DEFAULT_MIN_LEN, drop_cyrillic=True,
                 near=140):
    """What `extract_quotes(text, min_len, drop_cyrillic)` did NOT examine, in four buckets.

    * ``short`` - quoted phrases of two or more words under `min_len` characters, each as
      ``{"text", "cites"}``: `cites` are the primary citations within `near` characters of the
      phrase. A short phrase beside a citation of law is the one worth checking by hand.
    * ``cyrillic`` - quoted phrases skipped because `drop_cyrillic` is on and they are mostly
      Cyrillic. The extractor applies that test before the length test, and so does this.
    * ``cited`` - paragraphs holding a primary citation and carrying no examined quotation, each
      as ``{"excerpt", "cites"}``: the draft cites the law there and the check had nothing to
      compare. A lead-in (a heading, a line ending with a colon, a bare citation) right before a
      quotation and a bare citation line right after one carry it (see below); `near` is the
      address ring of `citation_window`.
    * ``unpaired`` - paragraphs holding a quotation mark that pairs with nothing in the paragraph
      (K049), each as ``{"excerpt", "marks"}``: the excerpt starts 80 characters before the first
      such mark. Measured: a quotation opened in one paragraph and closed in a later one - neither
      part was examined. A typo or an inch mark lands here too; a glued pair («term"shall"») pairs
      (K049c). With `drop_cyrillic`, a mark with Cyrillic or no letters on both sides is our own
      text's; a mark with English on either side is listed - a Russian lead-in before an English
      quotation that never closes is the case it exists for (K049c).

    A quoted single word is in no bucket: a defined term or a scare quote, and a one-word match
    proves nothing. `examined` is what `extract_quotes` returned for the same text with the same
    settings; `packs=None` skips the citation work (``cites`` and ``cited`` come back empty).
    """
    text = text or ""
    seen = {normalise(q).lower() for q in examined}
    short, cyrillic, unpaired = [], [], []
    for kind, blk in blocks(text):
        spans, loose = _pairs(blk)                  # K049: the extractor's own pairing
        if kind == "q" and not _CALLOUT_RE.search(blk):
            whole = _split_blockquote(blk)
            spans += whole
            if whole == [blk] and len(blk) >= min_len:
                loose = []                          # the whole blockquote was examined
        if drop_cyrillic:                           # K049c: by the mark's own two sides
            loose = [k for k in loose if not _ours_cyrillic(blk[max(0, k - 80):k], blk[k + 1:k + 121])]
        if loose:
            k = loose[0]
            ex = " ".join(blk[max(0, k - 80):k + 120].split())
            unpaired.append({"excerpt": ex, "marks": len(loose)})
        for s in spans:
            s = strip_markdown(s).strip()
            if len(s.split()) < 2:
                continue
            key = normalise(s).lower()
            if key in seen:
                continue
            if drop_cyrillic and is_mostly_cyrillic(s):
                seen.add(key)
                cyrillic.append(s)
            elif len(s) < min_len:
                seen.add(key)
                short.append(s)

    if packs is None:
        return {"short": [{"text": s, "cites": []} for s in short], "cyrillic": cyrillic,
                "cited": [], "unpaired": unpaired}

    cites = [(c, p) for c, p in packs.find_positions(text) if packs.is_primary(c)]
    proj = _alnum_projection(text)
    _view, offs = _page(text)           # K104d: `near` is counted on the page, as in `citation_window`

    def at(p):                          # the page position of raw offset `p`
        return p if offs is None else bisect.bisect_left(offs, p)

    paged = [(c, at(p)) for c, p in cites]

    def beside(lo, hi):
        a, b = at(lo), at(hi)
        return [c for c, v in paged if a - near <= v < b + near and not a <= v < b]

    short_out = []
    for s in short:
        # The quoted occurrence first: a short phrase often recurs unquoted in the prose, and the
        # citation that matters is the one beside the quotation marks.
        hit = None
        for op, cl in (('"', '"'), ("“", "”"), ("«", "»")):
            k = text.find(op + s + cl)
            if k >= 0:
                hit = (k + 1, k + 1 + len(s))
                break
        if hit is None:
            occ = _occurrences(proj, s)
            hit = occ[0] if occ else None
        near_c = []
        if hit:
            for c in beside(*hit):
                if c not in near_c:
                    near_c.append(c)
        short_out.append({"text": s, "cites": near_c})

    # A paragraph CARRIES a quotation when an examined quotation overlaps it. Two neighbours count
    # as carrying one too, or the commonest layout of a brief reads as a paraphrase: a LEAD-IN - a
    # heading, a line ending with a colon, or a bare citation - whose citation stands within `near`
    # characters before a quotation that opens the next paragraph («Under 8 C.F.R. § 204.5(h)(3)
    # the petitioner must show:» + a blockquote), and a BARE CITATION LINE right after a paragraph
    # that ends with one. A plain ring would be simpler and is wrong both ways, measured on the
    # K023 fixture: it counted a paraphrase as covered because the quotation ABOVE it was within
    # 140 characters, and another because the quotation BELOW it was - hence the shape test.
    occ = sorted(span for q in examined for span in _occurrences(proj, q))
    pos = proj[0]
    starts = [0] + [m.end() for m in _PARA_BREAK.finditer(text)]
    bounds = [(starts[i], starts[i + 1] if i + 1 < len(starts) else len(text))
              for i in range(len(starts))]

    def edge(lo, hi, last):
        j = bisect.bisect_left(pos, hi) - 1 if last else bisect.bisect_left(pos, lo)
        return pos[j] if 0 <= j < len(pos) and lo <= pos[j] < hi else None

    def opener(i):                      # the examined quotation this paragraph OPENS with
        first = edge(bounds[i][0], bounds[i][1], False)
        return next((a for a, _b in occ if a == first), None) if first is not None else None

    def closes(i):                      # does this paragraph END with an examined quotation?
        last = edge(bounds[i][0], bounds[i][1], True)
        return last is not None and any(b - 1 == last for _a, b in occ)

    def carries(i):
        lo, hi = bounds[i]
        return any(a < hi and b > lo for a, b in occ)

    by_para = {}
    for c, p in cites:
        by_para.setdefault(bisect.bisect_right(starts, p) - 1, []).append((c, p))
    cited = []
    for i in sorted(by_para):
        if carries(i):
            continue
        lo, hi = bounds[i]
        para = text[lo:hi].strip()
        nxt = opener(i + 1) if i + 1 < len(bounds) else None
        cite_letters = sum(1 for c, _p in by_para[i] for ch in c if ch.isalpha())
        bare_line = sum(1 for ch in para if ch.isalpha()) - cite_letters < 25
        lead_in = nxt is not None and (para.rstrip("*_ ").endswith(":") or para.startswith("#")
                                       or bare_line)
        left = []
        for c, p in by_para[i]:
            if lead_in and at(nxt) - near <= at(p):
                continue                                    # a lead-in: the address of the next
            if bare_line and i > 0 and closes(i - 1):
                continue                                    # the citation of the line above
            if c not in left:
                left.append(c)
        if left:
            cited.append({"excerpt": " ".join(text[lo:hi].split())[:200], "cites": left})
    return {"short": short_out, "cyrillic": cyrillic, "cited": cited, "unpaired": unpaired}
