"""K198b - the subsection path a law citation names, read against the cited section's own text on disk.

🔴 K198 (2026-12-09): the address key of a law citation stops at the CFR part, the U.S.C. / INA section and the Policy
Manual chapter (`citations.Pack.keys`), so the path a drafter writes after it - the part a model most often invents -
was never read: a quotation under an invented paragraph «(h)(99)», or under an existing but wrong one, read VERIFIED
and its address MATCHED, and a bare citation of an invented paragraph was listed only among «paragraphs citing the law
with no quotation». Measured on six filed papers (private record K198): 146 subsection paths cited, every one real.
A plain walk over the markers of the corpus text called 12 of 118 real ones of a filed petition absent - a table of
contents printed inside the section, eCFR's italic markers extracted as «( 1 )», «(i)» read as the numeral after
«(h)», a stray «(b)» quoted in running text - so the reader below is the one that measurement settled on: every
structural occurrence of each marker is tried, «(i)» is a letter only when «(j)» comes before «(ii)», a sibling
boundary must open like a heading or a sentence, and an irregular statutory level takes the marker's own type. It
named none of the 146 absent and refused every invented path it was given. K274 (2026-12-10) cited every criterion of
five petition categories off copies downloaded that day and found three ways a reading still ran past its paragraph -
an italic fifth-level «( 4 )» taken for a second-level sibling, a cross-reference in a severability clause read as a
paragraph, a statutory list item that opens lower-case refused as a sibling: 13 real O-1 criteria read absent and 2
invented paths present. The three rules stand beside `_OPENS`. K276b (2026-12-11): a copy WITHOUT eCFR's italics (a
govinfo PDF, LII's page, a text export) prints the fifth level «(4)» like the second, and 25 real O-1 criteria read
absent; `_Reader._continues` reads the levels from the lists themselves there. K307 (2026-12-11): on eCFR's OWN copy
the last plain item of a list ended at an italic «( n+1 )» of a deeper list inside it (214.2(f)(10)(ii)(D) and (E),
213a.2(c)(2)) - the any-form search asks each candidate in its own form now.

What is read, for tiers A and B:
* S1 - every law citation the packs find (CFR, U.S.C., INA, the Policy Manual) whose string carries a path, quoted or
  not. A short form («§ 245(k)(2)», «Section 214.2(f)») inherits the body of the last full citation of the same
  section in the same draft; with none before it, it is not resolved (counted, never named). The cited section is
  found by its OWN heading in the files `KeyMap.resolve` offers - «§ 204.5 Title. (a)» in a CFR part, «§1255. Title»
  with its «(a)» close behind in a U.S.C. page - never by a decision or a memo that quotes it. No copy of the section
  on disk: «not checked», never «absent». A Policy Manual path is read through the chapter's own headings («B.
  Title», then «2. Title» before the next letter), two levels deep.
* S2 - every quotation the corpus holds, at every place a filed draft writes it, against the paths of the citations
  attached to that place (the same paragraph, within K023's near ring, and the product's own attachment of the first
  place): when the cited section holds the words but none of the cited paths does - no occurrence of the words in any
  copy overlaps the path or a descendant - the words' own subsection is named. Words outside the cited section are no
  finding here: the source they come from is often named beside it (the address layer reads that).

🔴 NEVER a verdict, never the exit code - K111's rule for the pincite: a gate here would reward deleting the path, the
one thing that makes the point checkable. One console line, a REPORT.md section «Subsection not in the cited
section», result.json `subsections`. And meaning stays a human's: «none of the sentence's words stand in the cited
subsection» fired 34 times on the papers with 0 real errors (the drafter's own vocabulary, a parent's lead-in) and is
not built, as a flag or as an ordering key.
"""

import bisect
import os
import re

from .extract import _alnum_projection, _occurrences, _PARA_BREAK

LOUD = ("absent", "elsewhere")
TIERS = "AB"
NEAR = 140                                   # K023's near ring: the citations a quotation's place is addressed by
READINGS = 8                                 # readings of one path a quotation's place is held against (`_Reader`)

# ----------------------------------------------------------------------------------------- the citation as written
_P = r"((?:\([^()\s]{1,8}\))*)"
_RX = (
    ("cfr", re.compile(r"\b(\d{1,2})\s*C\.?\s?F\.?\s?R\.?\s*(?:§+\s*|Sections?\s+|Secs?\.\s*|Parts?\s+)?"
                       r"(\d{1,4}[a-z]?)\.(\d{1,4}[a-z]?)" + _P, re.I)),
    ("usc", re.compile(r"\b(\d{1,2})\s*U\.?\s?S\.?\s?C\.?\s*(?:§+\s*|Sections?\s+|Secs?\.\s*)?(\d{1,5}[A-Za-z]?)" + _P,
                       re.I)),
    ("ina", re.compile(r"\bINA\b\s*(?:§+\s*|Sections?\s+|Secs?\.\s*)?(\d{3}[A-Ca-c]?)(?![0-9])" + _P)),
    ("ina", re.compile(r"(?:\bSections?\s+|\bSecs?\.\s*|§+\s*)(\d{3}[A-Ca-c]?)(?![0-9.])" + _P +
                       r",?\s+of\s+the\s+(?:INA\b|Immigration\s+and\s+Nationality\s+Act\b)", re.I)),
    ("pm", re.compile(r"\b(\d{1,2})\s*(?:USCIS[-\s]?)?PM\s*([A-Z])\.?\s?(\d{1,2})" + _P)),
    ("bare", re.compile(r"(?:§+\s*|\bSections?\s+|\bSecs?\.\s*)(\d{1,4}[A-Za-z]?(?:\.\d{1,4}[a-z]?)?)(?![0-9])" + _P)),
)
# A path token is a marker («(a)», «(12)», «(iv)», «(B)», «(aa)»); «(2025)» or «(cleaned)» after a citation is not.
_PATH_ITEM = re.compile(r"(?:[a-z]{1,2}|[0-9]{1,3}|[A-Z]{1,2}|[ivxlc]{1,7}|[IVXLC]{1,7})$")


def _path(raw):
    out = []
    for t in re.findall(r"\(([^()\s]{1,8})\)", raw or ""):
        if not _PATH_ITEM.match(t):
            break
        out.append(t)
    return tuple(out)


def parse(cite):
    """`(body, section, path)` of one citation string the packs found - body «cfr» / «usc» / «ina» / «pm» / «bare»,
    `section` as written («204.5», «1255», «245», «A.10»), `path` its markers; None when it names no section."""
    for body, rx in _RX:
        m = rx.search(cite)
        if not m:
            continue
        g = m.groups()
        if body == "cfr":
            return body, "%s.%s" % (g[1], g[2]), _path(g[3])
        if body == "usc":
            return body, g[1], _path(g[2])
        if body == "ina":
            return body, g[0].lower(), _path(g[1])
        if body == "pm":
            return body, "%s.%s" % (g[1].upper(), g[2]), _path(g[3])
        return body, g[0], _path(g[1])
    return None


def hits_of(body, packs):
    """Every law citation in a draft that names a section: `[{"cite", "start", "end", "kind", "key", "sec", "path",
    "how"}]` in page order - `kind` «cfr» / «usc» / «pm» (an INA section is its U.S.C. alias), `key` the address key,
    `sec` the section id the corpus prints («204.5», «1255», «A.10»), `how` «full» / «inherited» / «not resolved»."""
    found = packs.find_positions(body or "", ends=True)
    found = [h for h in found if not any(o[1] <= h[1] and h[2] <= o[2] and (o[2] - o[1]) > (h[2] - h[1])
                                         for o in found)]             # «§ 204.5(h)» inside «8 C.F.R. § 204.5(h)»
    out, memory = [], {}
    for cite, st, en in found:
        p = parse(cite)
        if p is None:
            continue
        body_k, sec, path = p
        h = {"cite": cite, "start": st, "end": en, "path": path, "how": "full"}
        if body_k == "bare":
            mem = memory.get(sec.lower())                              # K254: «§ 245A(b)» after «INA § 245A»
            if mem is None:
                if path:
                    h.update(kind="", key=None, sec=sec, how="not resolved")
                    out.append(h)
                continue
            h.update(kind=mem[0], key=mem[1], sec=mem[2], how="inherited")
            out.append(h)
            continue
        keys = sorted(k for k in packs.keys([cite]) if k and k[0] in ("cfr", "usc", "pm"))
        if not keys:
            continue
        key = keys[0]
        kind = key[0]
        sid = sec if kind in ("cfr", "pm") else str(key[2])
        h.update(kind=kind, key=key, sec=sid)
        memory[sec.lower()] = (kind, key, sid)                         # «INA § 245» -> «§ 245(k)» later
        out.append(h)
    return out


# --------------------------------------------------------------------------------------- the section's own text
_CFR_HEAD = re.compile(r"§\s?(\d{1,4}[a-z]?)\.(\d{1,4}[a-z]?)\s+[A-Z][^§]{2,400}?\.\s*(?=\(a\)|\[Reserved\]|[A-Z])")
_USC_HEAD = re.compile(r"§\s?(\d{1,5}[a-z]?)\s?[.\-–—]\s*[A-Z]")
_USC_END = re.compile(r"\(June 27, 1952|Editorial Notes|Statutory Notes|\bAmendments\s+\d{4}")
_CITED_HERE = re.compile(r"(?:\bof|\bunder|\bin|\bsee|\band|\bto|\btitle|C\.?\s?F\.?\s?R\.?|U\.?\s?S\.?\s?C\.?)\s*$", re.I)
# K306 (2026-12-12) - the CFR annual edition's PDF (govinfo) prints a running head on every page, and in the extracted
# text it stands right before the page's first words: «364 8 CFR Ch. I (1-1-25 Edition) § 214.2 Peer group means ...»
# on an even page, «357 Department of Homeland Security § 214.2 ...» on an odd one - whose head names the LAST section
# on the page, so «§ 103.6 ...» stands inside 103.5's text. `_CFR_HEAD` took such a head for the section's heading
# wherever the page opens with a capital, and of two headings of one section the longer span won: on govinfo's PDF of
# 8 CFR 214.2 the section ran from one page head to the next and 34 real O-1 paths read absent. Measured on 20 govinfo
# PDFs (the whole 2025 volume of title 8; parts, sections; the 2012-2025 editions; titles 20 and 22): 107 of 1 117
# sections began at a head or were cut by one; with the two shapes below none, the section's own text whole in each -
# and on 1 737 other copies on disk (eCFR, LII, govinfo's XML, publishers' pages, a petition matter's law and
# decisions) no section moved. Title 20's edition prints «(4-1-25)», no «Edition». The odd shape is TIGHT - letters
# only after the page number, two to ten words, «of / for / and / the / on / in / &» between, a comma closing a word:
# the looser one first tried (any word characters) also took the real heading after «... of 45 CFR. Subpart C-Duties
# of Agency Recipients» in govinfo's XML of title 22. Both shapes end where the heading begins: a real heading at the
# top of a page follows the head that names it («(1-1-25 Edition) § 214.2 § 214.2 Special ...») and stays a heading.
# An effective-date note's reprint of the heading still ends its section, as before: joining the two would read the
# note's reprinted paragraphs inside the section's last one.
_RUN_EVEN = re.compile(r"\bCFR\s+Ch\.\s+[IVXLC]+\s+\(\d{1,2}[-–]\d{1,2}[-–]\d{2,4}(?:\s+Edition)?\)\s*$")
_RUN_ODD = re.compile(r"(?:^|\s)\d{1,4}\s+[A-Z][A-Za-z']*,?(?:\s+(?:[A-Z][A-Za-z']*,?|of|for|and|the|on|in|&)){1,9}\s*$")


def _running_head(before):
    """True when the text just before a «§ 214.2 Title.» match ends in a GPO running head (K306)."""
    return bool(_RUN_EVEN.search(before) or _RUN_ODD.search(before))


# K314 (2026-12-14) - the CFR annual edition prints, after a section amended with a later effective date, «EFFECTIVE
# DATE NOTE: At 89 FR 101267, Dec. 13, 2024, § 274a.2 was amended by revising ... For the convenience of the user, the
# revised text is set forth as follows: § 274a.2 Verification of identity and employment authorization (b) * * * (1)
# * * * (vii) * * * ...» - the amended paragraphs, reprinted. The section ended at that reprint only where `_CFR_HEAD`
# took it for a heading; a reprint whose title has no period, or whose title's period is followed by «* * *» or «(b)
# * * *» (no «. Capital» within 400 characters), was none, and the section ran on over its note to the next section's
# heading - the walker read the note's reprinted paragraphs inside the section's own. Measured on the CFR copies on
# disk: 126 notes (eCFR's own reprint nothing - their amended paragraphs stand in the section), 27 reprints taken for a
# heading, 11 not - govinfo's 2025
# volume of title 8, PDF and XML: 208.30, 208.33, 274a.2, 1003.42, 1208.30 - where 228 paths read present only from a
# note: 274a.2(i)(1) and 1003.42(i)(1) under each section's last paragraph, and 1003.42(d)(1), whose (d) has no (1) in
# that edition (the (1) is a 2020 amendment's, its effective date delayed again and again). A note's reprint now ends
# the section the note stands in - the first «§» after its «follows:» (a running head's «§» aside), or a heading of the
# same section after the note - and a heading of the same section inside its note starts no span: of two spans the
# longer one never picks the note's (none did on disk). A section ADDED by a note keeps its heading - the note is its
# only text in the copy. A copy's text is its text as of the edition: words amended in after it (274a.2's, effective
# Jan. 13, 2025) read «outside» the section there, as a taken reprint's always did; eCFR prints them in the paragraph.
_EFF_NOTE = re.compile(r"\bEffective\s*Date\s*Notes?(?:\s*\d{1,2})?\s*:", re.I)
_SET_FORTH = re.compile(r"fol-?\s?lows\s*:", re.I)
_SECTION_SIGN = re.compile(r"§\s?\d{1,4}[a-z]?\.\d{1,4}[a-z]?")


def _note_reprints(text, heads):
    """K314: (`cuts`, `drop`) - the offset where each effective-date note's reprint begins (it ends the section the
    note stands in) and the starts of headings that reprint that section inside its note (they start no span)."""
    cuts, drop = [], set()
    starts = [st for _sid, st in heads]
    for m in _EFF_NOTE.finditer(text):
        i = bisect.bisect_left(starts, m.start()) - 1
        if i < 0:
            continue
        own = heads[i][0]
        end = next((st for sid, st in heads[i + 1:] if sid != own), len(text))
        mine = [st for _sid, st in heads[i + 1:] if st < end]                  # the note's reprint, taken for a heading
        drop.update(mine)
        cut = mine[0] if mine else None
        for f in _SET_FORTH.finditer(text, m.end(), end):
            sign = next((s.start() for s in _SECTION_SIGN.finditer(text, f.end(), min(end, f.end() + 400))
                         if not _running_head(text[max(0, s.start() - 120):s.start()])), None)
            if sign is not None:
                cut = sign if cut is None else min(cut, sign)
                break
        if cut is not None:
            cuts.append(cut)
    return sorted(cuts), drop


def sections_in(text, kind):
    """`{section id: (start, end)}` - each section whose OWN heading the text prints. A CFR heading is «§ 204.5 Title.»
    followed by «(a)», «[Reserved]» or a capital; a U.S.C. heading «§1255. Title» with its «(a)» within 500 characters.
    A heading cited in prose («under § 204.5», «8 U.S.C. § 1255. …» in a decision) is no heading, nor is a page's
    running head in a CFR annual-edition PDF (K306). Of two headings of one section the longer span is the section (a
    heading in a list of sections spans nothing). An effective-date note's reprint of a section ends it and is never
    the section (K314)."""
    out = {}
    if kind == "cfr":
        heads = [(m.group(1) + "." + m.group(2), m.start()) for m in _CFR_HEAD.finditer(text)
                 if "(a)" in text[m.end():m.end() + 40] or text[m.end():m.end() + 1].isupper()]
        heads = [h for h in heads if not _CITED_HERE.search(text[max(0, h[1] - 12):h[1]])
                 and not _running_head(text[max(0, h[1] - 120):h[1]])]
        cuts, drop = _note_reprints(text, heads)                                  # K314: a note's reprint is no section
        heads = [h for h in heads if h[1] not in drop]
        for i, (sid, st) in enumerate(heads):
            en = heads[i + 1][1] if i + 1 < len(heads) else len(text)
            j = bisect.bisect_right(cuts, st)
            if j < len(cuts) and cuts[j] < en:
                en = cuts[j]
            if sid not in out or (en - st) > (out[sid][1] - out[sid][0]):
                out[sid] = (st, en)
    elif kind == "usc":
        for m in _USC_HEAD.finditer(text):
            sid = m.group(1)
            if sid in out or _CITED_HERE.search(text[max(0, m.start() - 12):m.start()]):
                continue
            if "(a)" not in text[m.end():m.end() + 500]:
                continue
            em = _USC_END.search(text, m.end())
            out[sid] = (m.start(), em.start() if em else len(text))
    return out


# ------------------------------------------------------------------------------------------------ the marker chain
_GRAMMAR = {"cfr": ("lower", "digit", "rlower", "upper", "digit", "rlower"),
            "usc": ("lower", "digit", "upper", "rlower", "rupper", "dlower")}
_TYPES = ("lower", "digit", "upper", "rlower", "rupper", "dlower")
_ROM = {"i": 1, "v": 5, "x": 10, "l": 50, "c": 100}
_MARK = re.compile(r"\( ?([a-z]{1,2}|[0-9]{1,3}|[A-Z]{1,2}|[ivxlc]{1,7}|[IVXLC]{1,7}) ?\)")      # eCFR italic «( 1 )»
_STRONG = re.compile(r"(?:paragraphs?|subsections?|subparagraphs?|clauses?|subclauses?|items?|sections?|§+|through|"
                     r"under|of|see|in|by|at|to the|described|title|and/or)\s*$", re.I)
_OPENS = re.compile(r" ?(?:[A-Z\[]|\(\S{1,4}\) ?[A-Z])")
# K274 (2026-12-10) - three ways a reading ran past its paragraph, each measured on a CFR part and a U.S.C. section
# downloaded the same day (private record K274; 13 real O-1 criteria read absent, 2 invented paths read present):
# * a run followed by punctuation or «of this section» is a cross-reference, never a paragraph - «… (l)(14), (o)(11),
#   and (p)(13) of this section» in a severability clause was a paragraph (o) of 149 405 characters;
_XREF_AFTER = re.compile(r"(?:\( ?[^()\s]{1,8} ?\))*(?:[,;.)]|\s+of\s+(?:this|that|such|the|sections?|paragraphs?|"
                         r"subsections?|subparagraphs?|clauses?|parts?|chapters?|title)\b)")
# * a statutory list item opens lower-case after the item before it ends - «culturally unique; or (iv) is the spouse»;
#   `_OPENS` alone refused «(P) an alien having …» and 1101(a)(15)(O) ran on to (16);
_ITEM_END = re.compile(r"(?:[;:.]|[-–—])\s*(?:(?:or|and)\s+)?$")
# * a sibling has its elder sibling's form: eCFR prints a CFR path's fifth and sixth levels in italics (`(<I>4</I>)`,
#   read «( 4 )») and the grammar repeats their types at the second and third, so the real 214.2(o)(3) ended at
#   «( 4 )» under (o)(3)(iii)(B). A copy that lost the italics (a PDF, LII, a flat text): `_Reader._continues` (K276b).


def _toroman(n):
    out = ""
    for v, s in ((100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        while n >= v:
            out += s
            n -= v
    return out


def _roman(t):
    if not t or any(ch not in _ROM for ch in t):
        return None
    tot, prev = 0, 0
    for ch in reversed(t):
        v = _ROM[ch]
        tot = tot - v if v < prev else tot + v
        prev = max(prev, v)
    return tot if tot > 0 and _toroman(tot) == t else None


def _val(tok, typ):
    if typ == "lower":
        return ord(tok) - 96 if len(tok) == 1 and "a" <= tok <= "z" else None
    if typ == "upper":
        return ord(tok) - 64 if len(tok) == 1 and "A" <= tok <= "Z" else None
    if typ == "digit":
        return int(tok) if tok.isdigit() else None
    if typ == "rlower":
        return _roman(tok) if tok.islower() else None
    if typ == "rupper":
        return _roman(tok.lower()) if tok.isupper() else None
    if typ == "dlower":
        return ord(tok[0]) - 96 if len(tok) == 2 and tok[0] == tok[1] and tok.islower() else None
    return None


def _tok(v, typ):
    if v is None or v < 1:
        return None
    if typ in ("lower", "upper", "dlower") and v > 26:
        return None
    return {"lower": lambda: chr(96 + v), "upper": lambda: chr(64 + v), "digit": lambda: str(v),
            "rlower": lambda: _toroman(v), "rupper": lambda: _toroman(v).upper(),
            "dlower": lambda: chr(96 + v) * 2}[typ]()


def _head(text, lo, s):
    """Where the marker run «(f)(6)(i)» that the marker at `s` belongs to begins."""
    k = s
    while k > lo and text[k - 1] == ")":
        j = text.rfind("(", max(lo, k - 12), k - 1)
        if j < 0:
            break
        k = j
    return k


def _structural(text, lo, s, e):
    """Is the marker at text[s:e] a paragraph's own marker? A run «(f)(6)(i)» is judged by what stands before its
    HEAD: a word, a digit («1255(k)(1)» - a citation) or a cross-reference word («paragraph (f)», «under (b)») is not;
    and by what follows the run: punctuation or «of this section» is a cross-reference too (K274)."""
    nx = text[e:e + 1]
    if nx and nx not in " (":
        return False
    if _XREF_AFTER.match(text, e):
        return False
    k = _head(text, lo, s)
    if k > lo and text[k - 1].isalnum():
        return False
    return not _STRONG.search(text[max(lo, k - 30):k])


class _Reader(object):
    """The loose chain search over one section of one file (memoised - S1 and S2 ask the same section many times)."""

    def __init__(self, text, lo, hi, gram):
        self.text, self.lo, self.hi, self.gram = text, lo, hi, gram
        self._occ, self._chain, self.proj = {}, {}, None
        self._marks, self._deep = None, {}                    # K276b: the section's markers, `_deeper`'s answers
        self._opk = None                                      # K304: the opening markers by token and form

    def occ(self, tok, a, b, spaced=None):
        """The structural occurrences of the marker `tok` in [a, b); `spaced` True / False keeps only the «( 4 )» /
        «(4)» form (K274: a sibling's form is its elder sibling's)."""
        k = (tok, a, b, spaced)
        if k not in self._occ:
            self._occ[k] = [(m.start(), m.end()) for m in _MARK.finditer(self.text, a, b)
                            if m.group(1) == tok and (spaced is None or self._spaced(m.start()) == spaced)
                            and _structural(self.text, self.lo, m.start(), m.end())]
        return self._occ[k]

    def _spaced(self, s):
        return self.text[s + 1:s + 2] == " "

    def _opens(self, x):
        """Can the marker at `x` begin a sibling? It opens like a heading or a sentence, or (K274) its run follows the
        end of a list item («…; or (iv) is the spouse») - a statutory item opens lower-case."""
        if _OPENS.match(self.text, x[1]):
            return True
        k = _head(self.text, self.lo, x[0])
        return bool(_ITEM_END.search(self.text, max(self.lo, k - 12), k))

    def numeral(self, x, tok, typ, b):
        """Is the marker `tok` at x = (start, end), read at a LETTER level (`typ` «lower» / «upper»), a roman numeral
        - an item of a list «(i) … (ii)» - rather than the letter of that level? Matched like brackets inside
        [end of x, b), in x's own form («(i)» / «( i )»): each later «(i)» opens a list of its own and each «(ii)»
        closes the nearest open one; x is a numeral when a «(ii)» closes x ITSELF before the letter after it, «(j)».
        🔴 K275 (2026-12-11), measured on every CFR / U.S.C. copy on disk (`k275_census.py`): the old test - «(ii)
        anywhere before (j)» - took the (ii) of a list INSIDE the letter (i) for x's own. 8 CFR 204.5(i) holds
        (i)(3)(i)-(iv): the (h) reading ran to the section's end (44 950 characters past (i)) and 204.5(i)(2) was read
        at (g)(2); the same shape in 204.2, 212.2, 214.15, 214.211, 245.24, 8 U.S.C. 1184(h), 1255(h) and the capital
        (I) of 1101(a)(27), 1153(b)(5), 1154(a)(1). A list's LAST item has no successor to close it (a «(v)» after
        «(iv)», no «(vi)»): what follows it decides (`_last_item`, K304)."""
        alt = {"lower": "rlower", "upper": "rupper"}.get(typ)
        r = _val(tok, alt) if alt else None
        n = _val(tok, typ)
        if r is None or n is None:
            return False
        sp = self._spaced(x[0])
        if sp and self.occ(_tok(1, typ), self.lo, self.hi, False):
            # eCFR prints only the fifth and sixth levels in italics («( x )», K274); where the section prints its
            # letters plain, an italic «( x )» is a numeral - an invented 214.2(x) read present from one, and a
            # cross-reference «(A)( 1 )( i ) through» was 204.3(i)'s first reading (K275 census)
            return True
        closer, stop = _tok(r + 1, alt), _tok(n + 1, typ)
        lim = b
        if stop:
            st = [s for s, _e in self.occ(stop, self.lo, self.hi, sp) if x[1] <= s < b]
            lim = st[0] if st else b
        ev = sorted([(s, 1) for s, _e in self.occ(tok, self.lo, self.hi, sp) if x[1] <= s < lim] +
                    [(s, -1) for s, _e in (self.occ(closer, self.lo, self.hi, sp) if closer else ()) if x[1] <= s < lim])
        depth = 0
        for _s, d in ev:
            if d > 0:
                depth += 1
            elif not depth:
                return True
            else:
                depth -= 1
        return self._last_item(x, tok, typ, b)

    def _last_item(self, x, tok, typ, b):
        """K304: is x - read at a letter level, no later numeral closing it - the LAST item of a list? What FOLLOWS it
        decides: the first marker after it that opens a paragraph, before `b`. The next letter («(y)» after «(x)»): a
        letter. The first child of a list item («(A)»; U.S.C. «(I)», «(aa)»), or a marker that CONTINUES a run open
        since the elder letter («(16)» after a «(15)», the letter «(r)» after a «(q)»): a list item. Nothing after it,
        or anything else - the letter's own first child «(1)» among them (a first child continues nothing): a letter,
        as before. A marker that does not open a paragraph (a cross-reference in running text) keeps the old answer."""
        # 🔴 K304 (2026-12-11), measured on every CFR / U.S.C. copy on disk (private record K304): a list's last item
        # with no successor read as the letter of the top level - an invented 8 CFR 214.2(x) read present from «(x) What
        # happens if a principal alien loses his/her job?», the last item of a list in (q), with (r) next. K275 built
        # and DROPPED the mirror test («(iv)» before it, no letter between): the real 245a.2(v) - childless, after (u)'s
        # list ending at (iv), (w) next - and the V visa paragraph 8 U.S.C. 1101(a)(15)(V) - after a list ending at
        # (IV), its own (i) next - both read «not printed». Neither is touched here: what follows each is a letter's.
        if not self._opens(x):
            return False
        alt = {"lower": "rlower", "upper": "rupper"}[typ]
        n = _val(tok, typ)
        f = self._open_after(x[1], b)
        if f is None:
            return False
        fs, ft = f
        if _val(ft, typ) == n + 1:
            return False
        rc = next((self.gram[lv + 1] for lv, t in enumerate(self.gram[:-1]) if t == alt), None)
        if rc and _val(ft, rc) == 1:
            return True
        el = _tok(n - 1, typ)
        q = self._open_before(el, self._spaced(x[0]), x[0]) if el else None
        for t in _TYPES:
            v = _val(ft, t)
            if v is not None and v > 1:
                p = self._open_before(_tok(v - 1, t), self._spaced(fs), x[0])
                if p is not None and (q is None or p > q):
                    return True
        return False

    def _open_after(self, e, b):
        """The first marker in [e, b) that opens a paragraph, `(start, token)`, or None (K304)."""
        self._all_marks()
        j = bisect.bisect_left(self._opos, e)
        return self._open[j] if j < len(self._open) and self._open[j][0] < b else None

    def _open_before(self, tok, spaced, s):
        """Where the last opening marker `tok` of the form `spaced` before `s` begins, or None (K304)."""
        if self._opk is None:
            self._all_marks()
            self._opk = {}
            for p, t in self._open:
                self._opk.setdefault((t, self._spaced(p)), []).append(p)
        lst = self._opk.get((tok, spaced), ())
        j = bisect.bisect_left(lst, s) - 1
        return lst[j] if j >= 0 else None

    def _sibling(self, tok, nxt, typ, e, b, spaced):
        """Where the next sibling «(n+1)» of the marker ending at `e` begins inside [e, b), or None: it opens a heading,
        a sentence or a list item, and an «(i)» after «(h)» that is a roman numeral is no sibling (`numeral`). `spaced`
        True / False asks in that form only, None in any form (`_search`'s second search, K274). A candidate that
        continues a deeper run of its own form is no sibling either (`_continues`); when every candidate does, the
        reading runs to `b` - never to the any-form search, which would take the first of them back."""
        o = [x for x in self.occ(nxt, e, b, spaced) if self._opens(x)]
        o = [x for x in o if not self.numeral(x, nxt, typ, b)]
        if not o or spaced or self.gram.count(typ) < 2:
            return o[0][0] if o else None
        # 🔴 K276b (2026-12-11), measured on main (private record K276): a copy without eCFR's italics - the same XML
        # flattened, LII's page (its «(3)» sits inside the tag), a govinfo PDF - reads the fifth level «(4)» like the
        # second, so 214.2(o)(3) ended at (o)(3)(iii)(B)(4) and 25 real O-1 criteria read «not in the cited section»;
        # on every CFR section on disk, flattened, 59 of 5 426 paragraph ends moved to a former italic marker. K274 had
        # dropped the plain «continues a deeper run» test because a parent read too wide made every later (4) follow its
        # own (3); `_deeper` and `_closed` narrow it: 59 -> 4 (an eCFR typo «(vi)» for «(iv)» in 274a.2, a plain «(1)»
        # beside an italic «( 2 )», and K304's last list item), none of the 5 426 read past its own end, and K275's
        # letter census on the flattened copies moved 32 rows, each to the right answer. Only a call in the PLAIN form
        # «(3)» asks: an italic call is told by its form (K274), and 101 of the 102 italic-copy calls an any-form version
        # changed were readings of a cross-reference «(A)( 1 ) or ( 2 ) of this section». Our own marker a stray (it does
        # not open) or a deeper item read at a shallow level: the old answer.
        # 🔴 K307 (2026-12-11), measured on main (private record K276 §9): the any-form search (spaced None) of a PLAIN
        # marker that is the LAST item of its list took the first italic «( n+1 )» of a deeper list INSIDE that item, on
        # eCFR's own copy - the default download: 8 CFR 214.2(f)(10)(ii) ended at an «( iii )» of (f)(10)(ii)(C), so the
        # OPT rules (D) and (E) read «not printed»; 212.19(c)(2)(ii)(B)(3) and (c)(2)(iii), and the affidavit of support's
        # income rules 213a.2(c)(2)(i)(C)(3) to (c)(2)(vi) the same (since K276b a flattened copy read them right). Each
        # candidate is asked in ITS OWN form: on every CFR section on disk 100 calls changed, 0 paths lost, the eCFR
        # copy's K275 letter census moved 4 rows, each to the right answer. An italic marker's any-form search keeps the
        # first candidate - K274's case, an italic run's last item read at a shallow level, ends at the plain next one.
        ms = self.text.rfind("(", max(self.lo, e - 12), e)
        if ms < 0 or self._spaced(ms) or not self._opens((ms, e)) or self._deeper(typ, ms, False):
            return o[0][0]
        for x in o:
            if not self._continues(tok, typ, e, x, self._spaced(x[0])):
                return x[0]
        return b

    def _all_marks(self):
        """The section's structural markers, `(start, token, opens)`, in order - built once (K276b)."""
        if self._marks is None:
            self._marks = [(m.start(), m.group(1), self._opens((m.start(), m.end())))
                           for m in _MARK.finditer(self.text, self.lo, self.hi)
                           if _structural(self.text, self.lo, m.start(), m.end())]
            self._mpos = [s for s, _t, _o in self._marks]
            self._open = [(s, t) for s, t, op in self._marks if op]
            self._opos = [s for s, _t in self._open]
        return self._marks

    def _deeper(self, typ, s, form, guard=0):
        """K276b: is the opening marker at `s` an item of a DEEPER run of its type (CFR: a digit at the fifth level, a
        roman at the sixth)? Its run is walked back item by item over markers of its own form - (k), (k-1) ... (1) - and
        the opening marker right before the run's first item must be of the deeper level's parent type: an upper letter
        before a digit run; before a roman run, a digit whose own run is deeper. A run that cannot be walked back to its
        first item, or with a marker of its type in the other form between two items (eCFR's plain «(1)» beside an
        italic «( 2 ) [Reserved]» in 274a.2), is not deeper. A heading's «(2), or (3) priority date» (8 CFR 204.5(e))
        and a list in a table read as a paragraph (214.6(c)) are runs of the SECOND level - the test the plain rule
        lacked."""
        lv = [i for i, t in enumerate(self.gram) if t == typ]
        if len(lv) < 2 or guard > 2:
            return False
        k = (typ, s, form)
        if k in self._deep:
            return self._deep[k]
        self._all_marks()
        mk, i = self._open, bisect.bisect_left(self._opos, s)
        ans = False
        if i < len(mk) and mk[i][0] == s:
            v = _val(mk[i][1], typ)
            while v is not None and v > 1:
                j, other = i - 1, False
                while j >= 0 and (_val(mk[j][1], typ) is None or self._spaced(mk[j][0]) != form):
                    other = other or _val(mk[j][1], typ) is not None      # the other form between: no clean run
                    j -= 1
                if other or j < 0 or _val(mk[j][1], typ) != v - 1:
                    v = None
                    break
                i, v = j, v - 1
            if v == 1 and i > 0:
                ps, pt = mk[i - 1]
                par = self.gram[lv[-1] - 1]
                ans = _val(pt, par) is not None and (self.gram.count(par) < 2 or
                                                    self._deeper(par, ps, self._spaced(ps), guard + 1))
        self._deep[k] = ans
        return ans

    def _closed(self, typ, d, x0):
        """K276b: is the deeper run of the marker at `d` closed before `x0`? A marker opens between them that the run
        cannot hold: one readable only above the deeper level (a letter for a digit run; a digit or a letter for a
        roman run), or one of the deeper item's child type that is not the next of ITS list «(i), (ii) …» (an outer
        «(vi)»). Measured: 8 of the plain rule's 12 left-overs were real siblings after such a closed run (214.2(l)(4)
        after (l)(3)(v)(C)(3), (vi)(A)-(C); 212.7, 214.3, 245.25, 103.3)."""
        lv = [i for i, t in enumerate(self.gram) if t == typ]
        above = set(self.gram[:lv[-1]]) - {typ}
        kid = self.gram[lv[-1] + 1] if lv[-1] + 1 < len(self.gram) else None
        self._all_marks()
        want = 1
        for _s, t in self._open[bisect.bisect_right(self._opos, d):bisect.bisect_left(self._opos, x0)]:
            if kid and _val(t, kid) == want:
                want += 1
                continue
            if any(_val(t, a) is not None for a in above):
                return True
        return False

    def _continues(self, tok, typ, e, x, spaced):
        """K276b: does the candidate «(n+1)» at x continue a DEEPER run «(1) … (n)» rather than follow our «(n)» ending
        at `e`? The last structural marker of its type and form before x is another «(n)», an item of a deeper run
        (`_deeper`) that no marker closed (`_closed`)."""
        n = _val(tok, typ)
        mk = self._all_marks()
        j = bisect.bisect_left(self._mpos, x[0]) - 1
        while j >= 0 and mk[j][0] >= e:
            s, t, _op = mk[j]
            if _val(t, typ) is not None and self._spaced(s) == spaced:
                return _val(t, typ) == n and self._deeper(typ, s, spaced) and not self._closed(typ, s, x[0])
            j -= 1
        return False

    def _typ(self, tok, level):
        if _val(tok, self.gram[level]) is not None:
            return self.gram[level]
        for t in _TYPES:                                          # an irregular level (INA «(H)(i)(b)»)
            if _val(tok, t) is not None:
                return t
        return None

    def spans(self, toks):
        """Every `(start, end)` the path `toks` can be read at - each marker structural, inside its parent; [] when
        none. Every occurrence is tried: a table of contents printed inside the section is one reading, the paragraph
        itself another, and only all of them together say where a quotation stands."""
        return self._readings(toks, READINGS)

    def chain(self, toks):
        """The first reading of `toks`, or None - enough to say the path stands (the search stops at it)."""
        sp = self._readings(toks, 1)
        return sp[0] if sp else None

    def _readings(self, toks, cap):
        # K198b: ALL readings of a path are a search tree with no bound of its own (a long statute prints a «(A)» or an
        # «(i)» at every depth, and each is tried). A guard, not a measured cost: the existence question stops at the
        # first reading, the location question takes at most READINGS (on the six filed papers a run took as long
        # either way, and as long as before this module).
        toks = tuple(toks)
        if not toks or len(toks) > len(self.gram):
            return []
        k = (toks, cap)
        if k not in self._chain:
            out = []
            self._search(toks, 0, self.lo, self.hi, out, cap)
            self._chain[k] = out
        return self._chain[k]

    def _search(self, toks, level, a, b, out, cap):
        tok = toks[level]
        typ = self._typ(tok, level)
        if typ is None:
            return
        nxt = _tok(_val(tok, typ) + 1, typ)
        for s, e in self.occ(tok, a, b):
            if len(out) >= cap:
                return
            if self.numeral((s, e), tok, typ, b):          # K275: a list's «(i)» is no reading of the letter (i)
                continue
            end = b
            if nxt:
                # K274: a sibling has its elder sibling's form; with none of that form, any form (the last item of an
                # italic run read at a shallow level - «( 3 )» ending a list in (o)(2) - ran to the end of (o)); for a
                # plain marker each candidate is asked in its own form (K307, `_sibling`)
                end = self._sibling(tok, nxt, typ, e, b, self._spaced(s))
                if end is None:
                    end = self._sibling(tok, nxt, typ, e, b, None)
                if end is None:
                    end = b
            if level == len(toks) - 1:
                if (s, end) not in out:
                    out.append((s, end))
                continue
            self._search(toks, level + 1, e, end, out, cap)

    def deepest(self, toks):
        """How many leading markers of `toks` stand (0: not even the first)."""
        n = 0
        while n < len(toks) and self.chain(toks[:n + 1]):
            n += 1
        return n

    def locate(self, o):
        """The deepest path whose span holds offset `o` (the words' own subsection), level by level."""
        path = ()
        for level in range(len(self.gram)):
            hit = None
            for n in range(1, 60):
                tok = _tok(n, self.gram[level])
                if tok is None:
                    break
                if any(a <= o < b for a, b in self.spans(path + (tok,))):
                    hit = tok
                    break
            if hit is None:
                break
            path += (hit,)
        return path


# -------------------------------------------------------------------------------------------- the Policy Manual
def _pm_heading(letter_or_num):
    return re.compile(r"(?<![A-Za-z0-9.,$/])" + re.escape(letter_or_num) + r"\.\s*(?=[A-Z])")


def _pm_deepest(text, path):
    """How many of a Policy Manual path's two levels stand in a chapter's text («B. Title», then «2. Title» before the
    next letter's heading); None when the path is not that shape. A boundary must follow a sentence end (an initial
    «C.» in a name does not end section B)."""
    if not path or len(path) > 2 or not (len(path[0]) == 1 and path[0].isupper()):
        return None
    if len(path) == 2 and not path[1].isdigit():
        return None
    heads = [m.start() for m in _pm_heading(path[0]).finditer(text)]
    if not heads:
        return 0
    if len(path) == 1:
        return 1
    nxt = re.compile(r"(?:(?<=[a-z0-9][.:;!?])|(?<=[\])\"”’]))\s*" + chr(ord(path[0]) + 1) + r"\.\s*(?=[A-Z])")
    sub = _pm_heading(path[1])
    for h in heads:
        m = nxt.search(text, h + 2)
        if sub.search(text, h + 2, m.start() if m else len(text)):
            return 2
    return 1


# ------------------------------------------------------------------------------------------------------ the scan
def _fmt(path):
    return "".join("(%s)" % t for t in path)


def _label(h):
    if h["kind"] == "cfr":
        return "%s CFR § %s" % (h["key"][1], h["sec"])
    if h["kind"] == "usc":
        return "%s U.S.C. § %s" % (h["key"][1], h["sec"])
    if h["kind"] == "pm":
        return "%s USCIS-PM %s" % (h["key"][1], h["sec"])
    return h["sec"]


class _Sections(object):
    """The copies of each cited section on disk, each with its reader - built on first use, once per scan."""

    def __init__(self, corpus, keymap):
        self.corpus, self.keymap = corpus, keymap
        self._files, self._held, self._readers = {}, {}, {}

    def _sections(self, path, kind):
        k = (path, kind)
        if k not in self._files:
            self._files[k] = sections_in(self.corpus.text_of(path), kind)
        return self._files[k]

    def holders(self, h):
        """`[(path, reader-or-text)]` - the files holding the section's own text (a PM chapter: the chapter's files).

        🔴 K254 (2026-12-12): a lettered CFR part is one part in either case - eCFR's own text of part 274a writes
        «pursuant to 274A.12(c)», a final rule «under 8 CFR 274A.12(c)(10)», govinfo's 2025 volume «245A.2», while
        every copy prints its headings in lower case («§ 274a.12»; measured: no upper-case heading in 491 files on
        disk that print a lettered part). The table was asked in the draft's case, so an upper-case citation read «not
        checked» with the part's copy beside it - an invented paragraph under it passed in silence - and `currency`
        read «no copy» whenever a draft's first spelling of the section was upper-case. The lookup is in the copies'
        case now; every line keeps the draft's spelling. `hits_of`'s short-form memory is keyed the same way."""
        sid = h["sec"].lower() if h["kind"] == "cfr" else h["sec"]
        k = (h["kind"], tuple(h["key"]), sid)
        if k in self._held:
            return self._held[k]
        out = []
        for p in sorted(self.keymap.resolve(tuple(h["key"])) or ()):
            if h["kind"] == "pm":
                out.append((p, self.corpus.text_of(p)))
                continue
            sp = self._sections(p, h["kind"]).get(sid)
            if sp:
                rk = (p, sid, h["kind"])
                if rk not in self._readers:
                    self._readers[rk] = _Reader(self.corpus.text_of(p), sp[0], sp[1], _GRAMMAR[h["kind"]])
                out.append((p, self._readers[rk]))
        self._held[k] = out
        return out


def _rel(p, root):
    try:
        return os.path.relpath(p, root) if root else p
    except ValueError:
        return p


def _existence(h, secs, root):
    """S1 for one citation: `{"state": "exists" | "absent" | "not checked", ...}`."""
    copies = secs.holders(h)
    if not copies:
        return {"state": "not checked", "why": "the cited section's own text is not in your corpus"}
    if h["kind"] == "pm":
        # K440c: a whole chapter cited (6 USCIS-PM E.9 has no lettered sections) - the copy bound to that chapter IS it;
        # «a path deeper than a section» was the answer for a path of no level at all
        if not h["path"]:
            return {"state": "exists"}
        ds = [_pm_deepest(t, h["path"]) for _p, t in copies]
        if any(d is None for d in ds):
            return {"state": "not checked", "why": "a Policy Manual path deeper than a section and its numbered part"}
        best = max(ds)
    else:
        best = max(r.deepest(h["path"]) for _p, r in copies)
    if best == len(h["path"]):
        return {"state": "exists"}
    return {"state": "absent", "deepest": _fmt(h["path"][:best]), "copies": [_rel(p, root) for p, _r in copies]}


def _words_at(r, quote):
    """Every `(start, end)` where ALL the quotation's letters and digits stand in a row inside the reader's section -
    punctuation, case and spacing aside, never a prefix. 🔴 K198b, measured on a filed petition: the first eight words
    of a short phrase quoted from ANOTHER section stood in the cited section's text as well, and the quotation read
    «stands in» a subsection it never came from - a phrase of the cited section is not the quotation."""
    if r.proj is None:
        r.proj = _alnum_projection(r.text[r.lo:r.hi])
    return [(r.lo + s, r.lo + e) for s, e in _occurrences(r.proj, quote)]


def _attached(hits, body, s, e):
    """The citations addressing the quotation written at body[s:e]: outside it, within the near ring, in its paragraph."""
    out = []
    for h in hits:
        if s <= h["start"] < e or not (s - NEAR <= h["start"] < e + NEAR):
            continue
        gap = body[h["end"]:s] if h["end"] <= s else body[e:h["start"]]
        if _PARA_BREAK.search(gap):
            continue
        out.append(h)
    return out


def _placement(row, h, secs, root):
    """S2 for one cited path: `("inside" | "elsewhere" | "outside" | "absent" | "not checked", detail)`."""
    copies = secs.holders(h)
    if not copies or h["kind"] == "pm":
        return "not checked", None
    where = row.get("where_abs") or ""
    copies = sorted(copies, key=lambda c: c[0] != where)                # the file the verdict was read from first
    seen, other = False, None
    for p, r in copies:
        sps = r.spans(h["path"])
        if not sps:
            continue
        seen = True
        for o, z in _words_at(r, row["quote"]):
            if any(o < b and a < z for a, b in sps):                 # overlap: a lead-in running into the path counts
                return "inside", None
            if other is None:
                other = (p, r.locate(o))
    if not seen:
        return "absent", None
    if other is None:
        return "outside", None
    return "elsewhere", {"stands": _fmt(other[1]), "in": _rel(other[0], root)}


def scan(docs, rows, packs, keymap, corpus, root=None, tiers=TIERS):
    """K198b over one run: `{"cited", "exists", "absent", "elsewhere", "not_checked", "not_resolved"}` - `absent` /
    `elsewhere` / `not_checked` are lists, grouped by draft file and citation. `docs` is `scan_matter`'s
    `[(tier, rel, body, mtime)]`, `rows` its checked quotations."""
    secs = _Sections(corpus, keymap)
    res = {"cited": 0, "exists": 0, "absent": [], "elsewhere": [], "not_checked": [], "not_resolved": 0}
    bodies, hits_by = {}, {}
    absent, nchk = {}, {}
    for t, rel, body, _m in docs:
        if t[:1] not in tiers:
            continue
        hs = hits_of(body, packs)
        bodies[rel], hits_by[rel] = body, hs
        for h in hs:
            if not h["path"]:
                # no path to read - but a section with no copy on disk is named «not checked» all the same (an
                # invented section number is the same class as an invented paragraph, and only a copy can answer)
                ex = {"state": "exists"} if h["how"] == "not resolved" or secs.holders(h) else \
                    {"state": "not checked", "why": "the cited section's own text is not in your corpus"}
            elif h["how"] == "not resolved":
                res["cited"] += 1
                res["not_resolved"] += 1
                continue
            else:
                res["cited"] += 1
                ex = _existence(h, secs, root)
            if not h["path"] and ex["state"] == "exists":
                continue
            if ex["state"] == "exists":
                res["exists"] += 1
            elif ex["state"] == "absent":
                k = (rel, h["cite"])
                if k not in absent:
                    absent[k] = {"file": rel, "tier": t[:1], "cite": h["cite"], "section": _label(h),
                                 "path": _fmt(h["path"]), "deepest": ex["deepest"], "copies": ex["copies"], "count": 0}
                absent[k]["count"] += 1
            else:
                k = _label(h)
                e = nchk.setdefault(k, {"section": k, "why": ex["why"], "cites": [], "count": 0})
                e["count"] += 1
                if h["cite"] not in e["cites"]:
                    e["cites"].append(h["cite"])
    res["absent"] = list(absent.values())
    res["not_checked"] = sorted(nchk.values(), key=lambda e: e["section"])
    for row in rows:
        if not row.get("where_abs"):
            continue
        by_file = {}                    # K278: a site is a quoted PLACE - a file's places are walked once, not per site
        for site in row.get("sites") or ():
            if site["tier"][:1] in tiers and site["file"] in bodies:
                by_file.setdefault(site["file"], []).append(site)
        for rel_f, fsites in by_file.items():
            site = fsites[0]
            body, hs = bodies[rel_f], hits_by[rel_f]
            places = _occurrences(_alnum_projection(body), row["quote"])
            first = min(places)[0] if places else None
            for s, e in places:
                cited = _attached(hs, body, s, e)
                # the product's attachment (a caption above, a list item) joins at the place it was read at - 🔴 K278:
                # each site's own place («at»); it had joined at the first place the words stand, quoted or not (the
                # K277 class). A site with no place (a row from before K278, the API) keeps the first place.
                for sx in fsites:
                    att = sx.get("attached") or {}
                    sat = sx.get("at")
                    if att.get("to") != "legal" or not ((sat[0] < e and s < sat[1]) if sat else s == first):
                        continue
                    for c in att.get("cites") or []:
                        cand = [h for h in hs if h["cite"] == c and h not in cited]
                        if cand:
                            cited.append(min(cand, key=lambda h: abs(h["start"] - s)))
                cited = [h for h in cited if h["path"] and h["how"] != "not resolved" and h["kind"] in ("cfr", "usc")]
                if not cited:
                    continue
                found = [(h, _placement(row, h, secs, root)) for h in cited]
                if any(st == "inside" for _h, (st, _d) in found):
                    continue
                for h, (st, d) in found:
                    if st != "elsewhere":
                        continue
                    item = {"file": site["file"], "tier": site["tier"][:1], "cite": h["cite"], "section": _label(h),
                            "path": _fmt(h["path"]), "stands": d["stands"], "in": d["in"],
                            "quote": row["quote"][:300], "verdict": row.get("verdict", "")}
                    if item not in res["elsewhere"]:
                        res["elsewhere"].append(item)
    return res


def loud_count(res):
    return len((res or {}).get("absent") or ()) + len((res or {}).get("elsewhere") or ())


def console_line(res):
    if not loud_count(res):
        return ""
    return ("🔴 SUBSECTION, tiers A+B: %d citation(s) name a subsection the cited section does not print, %d "
            "quotation(s) stand in another subsection than the one cited - whatever the verdict; REPORT.md «Subsection "
            "not in the cited section» names them. Not in the exit code: fix the path, never delete it."
            % (len(res["absent"]), len(res["elsewhere"])))


def report_md(res):
    """REPORT.md: 🔴 every citation whose path no copy of the cited section prints, and every quotation whose words
    stand in another subsection of the cited section than the one cited; then one line for the sections not on disk."""
    res = res or {}
    md = []
    n = loud_count(res)
    if n:
        md += ["## 🔴 Subsection not in the cited section - %d" % n, "",
               "The citation names a subsection path, and no copy of the cited section on disk prints it - or the "
               "quotation's words stand in another subsection of the section than the one cited. Listed whatever the "
               "verdict: a VERIFIED quotation under a path that is not there sends the reader to other words or to "
               "nothing. Read against your copy - an amendment can renumber a paragraph. Not in the exit code: fix the "
               "path, never delete it.", ""]
        j = 0
        for a in res.get("absent") or ():
            j += 1
            md += ["### %d. [%s] %s - no %s in %s" % (j, a["tier"], a["cite"], a["path"], a["section"]), "",
                   "In `%s` (%d time%s): %s as %s prints it has no %s; the deepest that stands: %s." % (
                       a["file"], a["count"], "" if a["count"] == 1 else "s", a["section"],
                       ", ".join("`%s`" % c for c in a["copies"][:3]), a["path"],
                       a["deepest"] or "none of it"), ""]
        for e in res.get("elsewhere") or ():
            j += 1
            md += ["### %d. [%s] %s - the words stand in %s - %s" % (j, e["tier"], e["cite"], e["stands"] or "the "
                                                                       "section's own lead-in", e["verdict"]), "",
                   "> %s" % e["quote"].replace("\n", " "), "",
                   "In `%s`: the words stand in %s%s of `%s`, not in the cited %s." % (
                       e["file"], e["section"], e["stands"], e["in"], e["path"]), ""]
    nc = res.get("not_checked") or []
    if nc:
        line = "; ".join("%s (%d)" % (e["section"], e["count"]) for e in nc[:12]) + (" …" if len(nc) > 12 else "")
        if not n:
            md += ["## Subsection paths not checked - %d" % sum(e["count"] for e in nc), ""]
        md += ["Not checked - the cited section's own text is not in your corpus (or a Policy Manual path runs deeper "
               "than its numbered part): %s." % line, ""]
    return md
