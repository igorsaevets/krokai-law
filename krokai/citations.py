# -*- coding: utf-8 -*-
"""Citation packs: how this toolkit recognises "the address of a rule".

WHY ADDRESSES ARE A SEPARATE PROBLEM FROM TEXT
----------------------------------------------
A string search answers *"do these words exist somewhere in the law?"*. It cannot answer *"do
these words exist in the provision we said they came from?"* - and those are different questions
with different failure modes.

Measured in the project this was extracted from: a quotation of a signature statute was compared
against a completely unrelated regulation and came back flagged for a changed operative word. The
quotation was perfect. The file holding the real provision was sitting on the same disk. The tool
had simply found *a* match, somewhere, and reported on the wrong document.

Worse in the other direction, and this one reaches a filing: the right words under the wrong
address. A published checklist attributed a Board decision to a footnote belonging to a different
decision entirely. Every character of the quotation was correct, so a substring test says
VERIFIED - and an opposing reader who follows the pincite finds nothing there.

So the address is checked separately, and it needs to know what an address *looks like* in the body
of law you work in. That is what a pack is.

DELIBERATELY LAZY MATCHING
--------------------------
Address matching is soft by construction. A policy manual chapter that reprints a regulation
contains that regulation's number, so it passes as an acceptable home for a quotation of it - same
words, same agency. What gets caught is the opposite and only the provable case: a file in which
the cited provision is **not mentioned at all**. An accusation is made only where it can be
demonstrated. K228b: for a CFR part or a U.S.C. section the softness ends where a file that IS the
rule is on disk - `address.KeyMap.strict` / `homes` (a document that only cites the rule is its home
only while none is).

ADDING YOUR OWN BODY OF LAW
---------------------------
A pack is a JSON file in ``packs/``. Nothing here is immigration-specific except the pack named
``us-immigration``. Copy ``us-federal.json``, add your citation shapes, point ``casefile.json`` at
it. There is no Python to write - field reference in ``FEATURES.md``, section "Citation packs".
"""
from __future__ import annotations

import json
import os
import re
import unicodedata

from ._datadir import data_dir

# Was `<pkg>/../packs`, which resolves to `site-packages/packs` once installed and therefore
# never exists. `available_packs()` returns [] for a missing directory, so the tool would have
# run and silently verified nothing. See `_datadir.py`.
PACKS_DIR = data_dir("packs")

__all__ = ["Pack", "PackSet", "load_packs", "available_packs"]


def available_packs():
    d = os.path.abspath(PACKS_DIR)
    if not os.path.isdir(d):
        return []
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json"))


def _fmt(pattern, groups):
    """`"{g1}cfr"` + ("8", "214") -> `"8cfr"`. Deliberately not str.format: real regexes are full
    of braces (`\\d{1,3}`) and str.format would choke on every one of them."""
    out = pattern
    for i, g in enumerate(groups, 1):
        out = out.replace("{g%d}" % i, str(g))
    return out


# 🔴 K104c part 2 (D1 / D2): THE FINDER READS A MARKDOWN DRAFT THE WAY ITS PAGE RENDERS, NOT ITS RAW CHARACTERS.
#
# Measured on two real filed papers (K043, 2026-11-30): one puts every case name in italics - «*Alpha v. Gamma*, 701
# F.3d 101» - so no reporter followed the name the shapes saw and not one of its federal citations was a full (primary)
# citation; the other, a letter Google Docs exported to Markdown, writes «26 I\&N Dec. 884» (CommonMark lets any ASCII
# punctuation be escaped, and Google escapes `&`, `-`, `.`, `:`, `$` …) and not one of its decisions existed for the
# finder: a quotation beside them was checked against no address. The reader of the page sees «Alpha v. Gamma, 701
# F.3d 101» and «26 I&N Dec. 884». So the shapes run over this VIEW and every match maps back to the RAW offset the
# callers measure distances in; the strings come from the view, so `keys`, `is_primary` and `label` need no change.
# The view is for the FINDER only - a quotation is compared through its own `strip_markdown`, never through this.
#
# CommonMark 0.31.2 (read 2026-12-01): a backslash before ASCII punctuation is that character, which then means no
# markup, and a backslash at a line end is a hard break (§2.4); code spans, autolinks and bare URLs stay verbatim -
# escapes do not work there; a `*` run that can open or close emphasis is markup, a `_` run only when it is not
# intraword (§6.2's flanking rules; «Unicode punctuation» = the P and S categories, §2.1). Deliberately NO pairing: a
# caller may hand the finder a window of raw text that cuts an opener off, and an unpaired `*` dropped before a citation
# hides nothing a reader would not see. Measured on six real papers (K104c part 2): the view's keys and primary
# citations equal markdown-it-py's CommonMark page on every .md, and a .docx's text is its own view. A raw window that
# STARTS inside a code span reads it as prose up to the next backtick - no paper had a code span (and since K104d
# `extract.citation_window` cuts its rings from the whole draft's view, never from raw text); HTML entities and tags
# are not read (none in any paper).
_BACKSLASH = chr(92)
_ASCII_PUNCT = frozenset(chr(c) for c in range(33, 127) if not chr(c).isalnum())
_MARKUP_RE = re.compile(r"[\\*_`]")
_VERBATIM_RE = re.compile(r"<[A-Za-z][A-Za-z0-9+.\-]{1,31}:[^\s<>]*>|(?:https?://|www\.)[^\s<>()]+")


def _punct(ch):
    return unicodedata.category(ch)[:1] in ("P", "S")


def rendered_view(text):
    """``(view, offsets)``: `text` as a CommonMark page shows it to a reader, for the citation FINDER only, and the
    raw offset of every view character - a match ``[a, b)`` of the view is ``[offsets[a], offsets[b - 1] + 1)`` of
    the text. ``offsets`` is None when the text is its own view (no markup in it: a Word draft, a plain note)."""
    if not text or not _MARKUP_RE.search(text):
        return text, None
    chars, raw, lit = [], [], []          # lit: the character can never be markup (escaped, in code, in a URL)
    n, i = len(text), 0
    while i < n:
        c = text[i]
        if c == "`":                      # a code span: verbatim up to a closing run of the same length, if any
            j = i
            while j < n and text[j] == "`":
                j += 1
            run, k, close = j - i, j, -1
            while k < n:
                k = text.find("`" * run, k)
                if k < 0:
                    break
                e = k
                while e < n and text[e] == "`":
                    e += 1
                if e - k == run:
                    close = k
                    break
                k = e
            end = j if close < 0 else close + run
            for t in range(i, end):
                chars.append(text[t])
                raw.append(t)
                lit.append(True)
            i = end
            continue
        if c in "<hHwW" and (c == "<" or i == 0 or not text[i - 1].isalnum()):
            m = _VERBATIM_RE.match(text, i)
            if m:                         # an autolink or a bare URL: «foo_bar_baz» in a path is no emphasis
                for t in range(i, m.end()):
                    chars.append(text[t])
                    raw.append(t)
                    lit.append(True)
                i = m.end()
                continue
        if c == _BACKSLASH and i + 1 < n:
            d = text[i + 1]
            if d in _ASCII_PUNCT:         # «I\&N» -> «I&N»; an escaped `*` stays a literal asterisk
                chars.append(d)
                raw.append(i + 1)
                lit.append(True)
                i += 2
                continue
            if d == "\n":                 # a hard line break: the backslash is no text
                i += 1
                continue
        chars.append(c)
        raw.append(i)
        lit.append(False)
        i += 1
    drop = [False] * len(chars)
    i, m = 0, len(chars)
    while i < m:
        c = chars[i]
        if c not in "*_" or lit[i]:
            i += 1
            continue
        j = i
        while j < m and chars[j] == c and not lit[j]:
            j += 1
        before = chars[i - 1] if i > 0 else None
        after = chars[j] if j < m else None
        bws = before is None or before.isspace()
        aws = after is None or after.isspace()
        bp = before is not None and _punct(before)
        ap = after is not None and _punct(after)
        left = not aws and (not ap or bws or bp)
        right = not bws and (not bp or aws or ap)
        if c == "*":
            gone = left or right
        else:                             # `_` opens / closes only where it is not intraword (§6.2, rules 2 and 4)
            gone = (left and (not right or bp)) or (right and (not left or ap))
        if gone:
            for t in range(i, j):
                drop[t] = True
        i = j
    view = "".join(chars[t] for t in range(m) if not drop[t])
    if view == text:                      # nothing rendered away («5 * 3», «file_name»): the text is its own view
        return text, None
    return view, [raw[t] for t in range(m) if not drop[t]]


class Pack(object):
    """One body of law: what a citation to it looks like, and how to tell which file holds it."""

    def __init__(self, data):
        self.id = data["id"]
        self.name = data.get("name", data["id"])
        self.shapes = data.get("shapes", [])
        self.aliases = data.get("aliases", {})
        # A citation shape that promises a PRIMARY SOURCE - used to split a miss into "the source
        # must be on this disk" and "this was never going to be on this disk". See verify.py.
        self.primary_hint = data.get("primary_hint", "")
        # The official domains of the bodies this pack describes. The pack is the right home for
        # them: `channels.json` deliberately keeps its `grounding.primary` to short generic
        # suffixes (".gov"), and a generic suffix cannot teach the lookalike detector that `uscis`
        # is a name worth impersonating. Measured in a sister project: `uscis.com` - the exact
        # agency name in a foreign zone, not a typo - walked straight past a detector that only
        # knew the `gov`/`mil` labels. `krokai review` merges these into the grounding it uses.
        self.official_domains = [str(d).lower().strip().lstrip(".")
                                 for d in (data.get("official_domains") or []) if d]
        self._rx = []
        for sh in self.shapes:
            self._rx.append((sh, re.compile(sh["regex"], 0 if sh.get("case_sensitive") else re.I)))
        self._by_kind = {}
        for sh in self.shapes:
            a = sh.get("address")
            if a:
                self._by_kind.setdefault(a["kind"], a)

    # -- finding citations in prose ------------------------------------------------------------
    def find(self, text):
        """Every citation string in `text`, whitespace-collapsed, order preserved, deduplicated."""
        out, seen = [], set()
        for s, _pos in self.find_positions(text):
            if s not in seen:
                seen.add(s)
                out.append(s)
        return out

    def find_positions(self, text, rendered=False, ends=False):
        """`(citation_string, start_offset)` for each hit. The offset is what lets a caller tell
        an address standing NEXT TO a quotation from a cross-reference standing INSIDE it.

        K104c: the shapes read `rendered_view(text)` - the string is the citation as the page shows it, the offset is
        the RAW text's (markup such as an escaping backslash may sit inside the raw span). K104d: ``rendered=True`` -
        `text` is already the page (a slice of a view): it is read as it stands, never rendered a second time (an
        escaped asterisk, a literal one on the page, would read as emphasis again), and the offsets are its own."""
        view, offs = (text or "", None) if rendered else rendered_view(text or "")
        return self._positions(view, offs, ends)

    def _positions(self, view, offs, ends=False):
        """K111b: ``ends`` - each hit also carries where it ENDS (`(string, start, end)`), so a caller can read the
        pincite written right after it; the string is whitespace-collapsed and its length is no measure of that."""
        out = []
        for _sh, rx in self._rx:
            for m in rx.finditer(view):
                s = " ".join(m.group(0).split())
                if offs is None:
                    st, en = m.start(), m.end()
                else:
                    st, en = offs[m.start()], offs[max(m.start(), m.end() - 1)] + 1
                out.append((s, st, en) if ends else (s, st))
        return sorted(out, key=lambda t: t[1])

    # -- turning a citation string into a comparable key ---------------------------------------
    def keys(self, cite_strings):
        """`"8 CFR 214.2(f)(6)"` -> `("cfr", "8", "214")`. Structure, not spelling.

        The alias table is why this is not a pure regex exercise. Two citation systems routinely
        name the same provision - an act section number and a code section number - and without the
        mapping they are simply different addresses, so a correct pincite reads as a mismatch. In
        the original project exactly one reviewer out of four contributed that table; nobody else
        noticed it was missing.
        """
        keys = set()
        for s in cite_strings or []:
            for sh, rx in self._rx:
                addr = sh.get("address")
                if not addr:
                    continue
                for m in rx.finditer(s):
                    try:
                        parts = [m.group(g) for g in addr["groups"]]
                    except (IndexError, error_group):
                        continue
                    if any(p is None for p in parts):
                        continue
                    parts = [str(p).strip().lower() for p in parts]
                    keys.add(self._alias(addr["kind"], parts))
        return keys

    def _alias(self, kind, parts):
        al = self.aliases.get(kind)
        if not al:
            return tuple([kind] + parts)
        idx = int(al.get("on", 0))
        table = al.get("map")
        value = parts[idx]
        if table is not None:
            mapped = table.get(value)
            if mapped is None:
                return tuple([kind] + parts)     # known system, unknown member: keep it literal
            value = mapped
        rest = parts[:idx] + parts[idx + 1:]
        return tuple([al["to_kind"]] + list(al.get("to_prefix", [])) + [value] + rest)

    def label(self, key):
        a = self._by_kind.get(key[0])
        if a and a.get("label"):
            try:
                # K042b: a key is lower-cased (`keys`); an AAO file id is printed as uscis.gov names the file.
                return a["label"] % tuple(str(x).upper() if a.get("label_upper") else x for x in key[1:])
            except TypeError:
                pass
        return " ".join(str(x) for x in key)

    # -- deciding whether a corpus file is a plausible home for that address --------------------
    def file_matches(self, key, filename, body):
        """Soft test: could the provision at `key` live in this file?

        `filename` is compared in a *flattened* form - lowercase, with `-`, `_` and spaces
        removed - because real downloads are named `8CFR-part-214-ecfr-2026-07-29.xml`,
        `8cfr_214.xml` and `8 CFR 214.xml` interchangeably, and a naming convention is not a fact
        about the law.
        """
        a = self._by_kind.get(key[0])
        if not a:
            return False
        groups = list(key[1:])
        base = os.path.basename(filename).lower()
        flat = re.sub(r"[-_ ]", "", base)
        # The SECOND form of the same name, with every separator - including the dot - turned into
        # a space. Two forms, not one, is the ported lesson: the flattened form is needed because
        # `602-0199` glues while filenames split, and the separator form is needed because
        # flattening welds `245a` to the next word (`245aecfr`) and destroys the very boundary
        # that tells part 245 from part 245a. Each form covers the other's blind side.
        sep = re.sub(r"[^0-9a-zа-яё]+", " ", base).strip()
        head = (body or "")[:8000].lower()
        for rule in a.get("file_match", []):
            if _rule_holds(rule, flat, sep, body or "", head, groups):
                return True
        return False

    def own_titles(self, filename, body):
        """K132: ``[(key, title)]`` - the official title a file's own page prints for the document it IS.

        Read by a shape's ``self_title`` patterns (the publisher's page layout, never a mention; named groups
        ``g1``, ``g2`` … are the address, ``title`` the title), and kept only where the shape's own identity rules
        agree that the file IS that address (`file_matches`). The corpus asks it of a file whose NAME carries a word
        of our own working files («Chapter 6 - Adjudicative Review»): see `corpus.DERIVED_DEFAULT`."""
        out, body = [], body or ""
        for kind, a in self._by_kind.items():
            for st in a.get("self_title", []):
                hay = body[:int(st.get("chars", 12000))]
                for n, m in enumerate(re.finditer(st["pattern"], hay, re.I)):
                    if n >= 5:
                        break
                    gd = m.groupdict()
                    parts = [gd[g] for g in sorted(g for g in gd if re.match(r"g\d+$", g))]
                    if any(x is None for x in parts) or not gd.get("title"):
                        continue
                    key = tuple([kind] + [str(int(x)) if x.isdigit() else x.strip().lower() for x in parts])
                    title = re.sub(r"\s+", " ", gd["title"]).strip()
                    if title and (key, title) not in out and self.file_matches(key, filename, body):
                        out.append((key, title))
        return out


error_group = KeyError

# A needle ENDING in a number, possibly with a single-letter part suffix: "245", "245a" - and
# also "part245", "91fr45324". The trailing number is where the collision lives, so the boundary
# test applies to every needle that has one, not only to bare numbers: the first version gated on
# bare numbers and the pack's own second rule ("part{g2}") walked the substring match straight
# back in - caught by this round's verification suite, not by reasoning.
_NUM_TAIL_RE = re.compile(r"\d+[a-z]?$")


def _num_token(needle, hay):
    """A pure-number needle must match as a NUMBER TOKEN of the flattened filename, never as a
    substring.

    🔴 Measured by probe, 2026-08-03, three cases at once - and it is the same defect twice over,
    once in a sister project and once here:

        key ("cfr","8","245")  matched  `8CFR-1245.2-EOIR.xml`   - "245" sits inside "1245"
        key ("usc","8","255")  matched  `8USC-1255-uscode.xml`   - same shape
        key ("cfr","8","245")  matched  `8cfr-part-245a-ecfr.xml` - part 245a is a DIFFERENT part

    The first is the expensive direction: the address layer BLESSES the wrong file, so a quotation
    found in the EOIR twin under a part-245 pincite reads as MATCHED. In the sister project the
    equivalent bug showed a seven-kilobyte EOIR twin as the primary source for the most-cited
    provision of the whole filing while the real 205 KB file sat in the same folder.

    Three boundaries, each earning its keep:
      * no digit on either side       - "245" never matches inside "1245" or "2450";
      * no SINGLE trailing letter     - "245" does not match "245a" (a different part), while
        "245ecfr" still matches, because "ecfr" is a glued separator word, not a part suffix;
      * letters BEFORE the number are fine - "part245", "8cfr214" are how real files are named.

    Known residual, stated rather than hidden: a name like `8CFR-214-f-16.xml` flattens to
    `8cfr214f16`, where "f" looks like a part suffix and the match is refused. Real downloads keep
    the dot (`214.2-f-16`), and the pack's other rules (body match, `part{g2}`) still apply.

    🔴 K231 (2026-12-09): the digit-lookbehind guards a needle that STARTS with a digit («245» inside «1245»). A
    needle that starts with a LETTER is bounded by that letter - a digit before it is the tail of ANOTHER token, never
    a longer number: `krokai fetch` names an eCFR download «title-8-part-204-section-204.5.xml», flattened
    «title8part204…», and the «8» of the title stood before «part204», so every file `fetch` saves from eCFR failed the
    name rule (44 of 44 on the K101b shelf). A part file still bound by its body (three «204.x» mentions); a SECTION file
    mentions its own number once or twice and bound to nothing (11 of 26) - a verbatim 8 CFR 204.5(k)(2) quotation
    read «address not in the corpus», and FOUND_ELSEWHERE once a decision that cites § 204.5 was on disk.
    """
    lead = r"(?<![0-9])" if needle[:1].isdigit() else ""
    rx = re.compile(lead + r"%s(?![0-9])(?![a-z](?![a-z]))" % re.escape(needle))
    return rx.search(hay) is not None


# 🔴 K305 (2026-12-14): A FEDERAL REGISTER DOCUMENT'S OWN PAGES. «91 FR 22952» is the document that begins on page 22952
# of volume 91 - federalregister.gov's own record of FR Doc. 2026-08333 reads citation «91 FR 22952», start_page 22952,
# end_page 22973 - and a pincite is any page between. The pack bound such a citation by the file NAME or by a body that
# PRINTS «91 FR 22952» - and the second is every later document that cites it: on an agent's matter (private record
# K316 F-9) a quotation of the April rule read FOUND_ELSEWHERE because its «91 FR 22952» bound only a May rule citing it
# twice, while the April rule itself - named by its FR Doc number, as govinfo and federalregister.gov name it - bound
# nothing; on the K101b shelf none of 37 Federal Register documents bound its own citation (private record K305). The
# pack's `[[Page N]]` alternative never fired: the corpus strips the markers before indexing (K018b, `readers`). So the
# document now names itself: GPO's text header «[Federal Register Volume 91, Number 82 (...)] ... [Pages 22952-22973]»
# (its first page carries no marker), or a PDF page's running head «22954 Federal Register / Vol. 91, No. 82 / ...» with
# the page number beside it. One page can hold two documents - 2026-08358 ends on 22952, where 2026-08333 begins - so a
# page binds every document on disk whose own pages hold it.
_FR_GPO_HEAD = re.compile(r"\[\s*Federal\s+Register\s+Volume\s+(\d{1,3}),\s*Number\s+\d{1,4}[^\]]{0,80}\]\s*"
                          r"(?:\[[^\]\n]{1,80}\]\s*){0,3}?\[\s*Pages?\s+(\d{1,6})(?:\s*-\s*(\d{1,6}))?\s*\]", re.I)
_FR_RUN_HEAD = re.compile(r"Federal\s+Register\s*/\s*Vol\.\s*(\d{1,3}),\s*No\.\s*\d{1,4}\s*/\s*[A-Za-z]+day,\s+"
                          r"[A-Za-z]+\.?\s+\d{1,2},\s+\d{4}(?:\s*/\s*(Rules\s+and\s+Regulations|Proposed\s+Rules|"
                          r"Notices|Presidential\s+Documents))?", re.I)
# The page that OPENS a section of the issue prints its head another way - «Proposed Rules Federal Register 57807 Vol. 91,
# No. 175 Friday, September 11, 2026» (govinfo's PDF of a proposed rule, K101b shelf): without it the document's first
# page - the page its citation names - was missing from 3 of 31 PDF ranges graded against the shelf's manifest.
_FR_FIRST_HEAD = re.compile(r"Federal\s+Register\s+(\d{1,6})\s+Vol\.\s*(\d{1,3}),\s*No\.\s*\d{1,4}\s+[A-Za-z]+day,\s+"
                            r"[A-Za-z]+\.?\s+\d{1,2},\s+\d{4}", re.I)
_FR_PAGES_CACHE = {}


def fr_pages(text):
    """K305: ``(volume, first, last)`` - the Federal Register pages this text IS, read from its own furniture: GPO's
    text header in the first 3 000 characters, else the running heads of a PDF's pages (the page number stands before
    the head on an even page, after its section name on an odd one; the pages kept are those within 2 000 of their
    median, so a stray number cannot stretch the range). None for a text that is no Federal Register document."""
    if not text:
        return None
    key = (len(text), hash(text))
    if key in _FR_PAGES_CACHE:
        return _FR_PAGES_CACHE[key]
    out = None
    g = _FR_GPO_HEAD.search(text[:3000])
    if g:
        first = int(g.group(2))
        out = (str(int(g.group(1))), first, max(first, int(g.group(3) or first)))
    else:
        vols, pages = {}, {}
        for m in _FR_RUN_HEAD.finditer(text):
            v = str(int(m.group(1)))
            vols[v] = vols.get(v, 0) + 1
            before = re.search(r"(?<![\d.,])(\d{1,6})\s*$", text[max(0, m.start() - 12):m.start()])
            after = re.match(r"\s*(\d{1,6})(?![\d.,])", text[m.end():m.end() + 12]) if m.group(2) else None
            for n in (before, after):
                if n:
                    pages.setdefault(v, []).append(int(n.group(1)))
        for m in _FR_FIRST_HEAD.finditer(text):
            v = str(int(m.group(2)))
            vols[v] = vols.get(v, 0) + 1
            pages.setdefault(v, []).append(int(m.group(1)))
        if vols:
            v = max(vols, key=lambda x: (vols[x], x))
            ps = sorted(pages.get(v) or ())
            if ps:
                med = ps[len(ps) // 2]
                ps = [p for p in ps if abs(p - med) <= 2000]
                out = (v, ps[0], ps[-1])
    if len(_FR_PAGES_CACHE) > 4096:
        _FR_PAGES_CACHE.clear()
    _FR_PAGES_CACHE[key] = out
    return out


def fr_own(groups, body):
    """K305: does `body` print the Federal Register pages of the address `groups` (volume, page) as its own?"""
    own = fr_pages(body)
    try:
        return bool(own) and own[0] == str(int(groups[0])) and own[1] <= int(groups[1]) <= own[2]
    except (TypeError, ValueError, IndexError):
        return False


def _rule_holds(rule, flat, sep, body, head, groups):
    where = rule.get("where", "filename_flat")
    if where == "own_pages":                        # K305: a Federal Register document's own pages (`fr_pages`)
        return fr_own(groups, body)
    if where == "eoir_id":                          # K359: a decision by the number its own page prints (`own_row`)
        from .eoir_index import file_is
        return file_is(groups, body, rule.get("compare"))
    hay = {"filename_flat": flat, "body": body, "body_head": head}.get(where, flat)
    # 🔴 K104 (2026-11-30): `body_top` - the first `chars` characters of the text (300 by default), where a decision
    # names ITSELF (a slip opinion's caption, a reporter page's title). `body_head` (8 000) is too wide for that: an
    # opinion cites other cases within its first pages, and a decision that CITES «Kamalthas v. INS» is not Kamalthas.
    if where == "body_top":
        hay = (body or "")[:int(rule.get("chars", 300))]

    # A negative guard runs first: if the file's own header names a DIFFERENT subdivision, reject
    # outright. Measured on agency policy manuals, where volume 7 *part A* chapter 8 and volume 7
    # *part B* chapter 8 are different chapters that share a number - and one of them was the whole
    # argument. Three independent reviewers named this on the same day.
    # 🔴 R77 (#F-A, spark12cont CRIT + agy37flash CRIT + agy31pro HIGH, probe-proven): ONE stray
    # foreign cross-reference used to reject a genuine title-8 file - the expensive symmetric
    # failure (the correct law becomes UNVERIFIABLE). Two changes: (1) ANY own mention rescues,
    # counted against the whole list of matches (so `expect` in `found` is decisive); (2) per-scan
    # optional `min_count` — the citation-form scans require at least 2 occurrences of the SAME
    # foreign title before rejecting (a head citing 26 once as a cross-ref is normal, a head
    # naming 26 twice is a document that IS title 26). Heading-form scans keep default 1: an
    # em-dash title banner is a file naming itself; one occurrence is decisive.
    for neg in rule.get("reject_if_head_names", []):
        rx = re.compile(_fmt(neg["scan"], groups), re.I)
        found = [m.group(1).lower() for m in rx.finditer(head)]
        if not found:
            continue
        if _fmt(neg["expect"], groups).lower() in found:
            continue                              # any own mention rescues
        need = int(neg.get("min_count", 1))
        if any(found.count(v) >= need for v in set(found)):
            return False
    # 🔴 R77 (#F-B extension, uncovered by executing the F-B fix): the head guard reads the
    # BODY head, so an empty-body call cannot see the file's own title declaration. But the
    # flat FILENAME may name a wrong title explicitly (`18cfr…`, `28usc…`) — the same
    # information, in a place the head guard never looked. Symmetric clause, same shape:
    # `reject_if_filename_names` scans the flat filename. Discovered when the F-B fix in
    # `_has` closed rule[0]'s substring bless (`8cfr` inside `18cfr…`) — and immediately
    # uncovered rule[1] doing the same thing via `_has("cfr") + _has("part1")`, since
    # `reject_if_head_names` had no head to read. Probe-proven: 18CFR-part-1.xml + body=""
    # was True after the _has fix, is False with this clause.
    for neg in rule.get("reject_if_filename_names", []):
        rx = re.compile(_fmt(neg["scan"], groups), re.I)
        found = [m.group(1).lower() for m in rx.finditer(flat)]
        if not found:
            continue
        if _fmt(neg["expect"], groups).lower() in found:
            continue
        need = int(neg.get("min_count", 1))
        if any(found.count(v) >= need for v in set(found)):
            return False

    low = hay.lower()

    def _has(needle):
        n = _fmt(needle, groups).lower()
        if where != "filename_flat":
            # Body matching stays a substring on purpose - "deliberately lazy" softness catches
            # reprints, and the cost asymmetry is different there: a mention in a body is a weak
            # yes, a number inside a longer number in a FILENAME is a wrong file presented as the
            # source.
            return n in low
        # 1. STRICT: the separator form, boundaries at any alphanumeric. This is where a dashed
        #    needle (`602-0199` -> `602 0199`) meets a dashed name, and where `245` refuses
        #    `245a` because the file's own separators are still standing.
        n_sep = re.sub(r"[^0-9a-zа-яё]+", " ", n).strip()
        # 🔴 K231: a needle that glues a WORD to its number («part{g2}» -> «part204») never met a name that separates
        #    them («title-8-part-204-1.xml» -> «part 204»), so this form - the one built for separated names - failed
        #    on every eCFR download `fetch` names. The word / number seam becomes a separator too; only letter -> digit:
        #    a number's own letter suffix («245a») stays glued - part 245a is a different part from 245.
        for form in dict.fromkeys((n_sep, re.sub(r"(?<=[a-zа-яё])(?=[0-9])", " ", n_sep))):
            if form and re.search(r"(?<![0-9a-zа-яё])%s(?![0-9a-zа-яё])" % re.escape(form), sep):
                return True
        # 2. WEAK: the flattened form, for names whose separators are simply gone (`8cfr214.xml`,
        #    `PM6020199…`). The NEEDLE is flattened the same way the filename was, or the two can
        #    never meet: a captured `602-0199` keeps its dash while the flattened name lost all of
        #    its own, so the name rule for numbered policy memoranda had never once fired - found
        #    by the verification suite for a DIFFERENT fix, which is the usual way.
        nf = re.sub(r"[-_ .]", "", n)
        if _NUM_TAIL_RE.search(nf):
            tail = _NUM_TAIL_RE.search(nf).group(0)
            # 🔴 The veto that flattening cannot see: if the separator form of the NAME carries
            #    this very number WITH a one-letter part suffix (`… 245a …`, or glued as
            #    `part245a`), the file is a DIFFERENT part and the weak path must not bless it.
            #    Flattening welds `245a-ecfr` into `245aecfr`, where the suffix is
            #    indistinguishable from a glued word - the separator form still knows.
            #    The lookbehind is DIGIT-only, not alphanumeric: an outside reviewer traced
            #    `part245a` (no separator between the word and the number) walking past a
            #    token-initial veto, because `245a` there is preceded by the letter `t`. Letters
            #    before the number are unit words; only a digit before it means a different
            #    number, which the boundary in `_num_token` already refuses.
            if tail.isdigit() and re.search(r"(?<![0-9])%s[a-z](?![0-9a-zа-яё])"
                                            % re.escape(tail), sep):
                return False
            return _num_token(nf, low)
        # 🔴 R77 (#F-B, grokbuild CRIT, probe-proven): the weak substring branch used to bless
        # `18CFR-part-1.xml` for a key of ("cfr","8","1") because "8cfr" sits inside "18cfr…".
        # A digit-BOUNDARY guard when the needle starts (symmetrically: ends) with a digit
        # closes the whole class. The symmetric ENDS-with-digit branch is defensive - today's
        # `_NUM_TAIL_RE` routes such needles to `_num_token`, but the guard survives a future
        # `_NUM_TAIL_RE` change (R51: tests must remain valid across shape changes).
        pre = r"(?<![0-9])" if nf[:1].isdigit() else ""
        post = r"(?![0-9])" if nf[-1:].isdigit() else ""
        if pre or post:
            return re.search(pre + re.escape(nf) + post, low) is not None
        return nf in low

    for needle in rule.get("all", []):
        if not _has(needle):
            return False
    anyv = rule.get("any", [])
    if anyv and not any(_has(n) for n in anyv):
        return False
    for probe in rule.get("regex_all", []):
        try:
            rx = re.compile(_fmt(probe["pattern"], groups), re.I)
        except re.error:
            return False
        if len(rx.findall(hay)) < int(probe.get("min_count", 1)):
            return False
    return True


class PackSet(object):
    """Several packs behaving as one."""

    def __init__(self, packs):
        self.packs = list(packs)

    @property
    def ids(self):
        return [p.id for p in self.packs]

    def find(self, text):
        view, offs = rendered_view(text or "")          # K104c: one view per call, each pack's own order kept
        out, seen = [], set()
        for p in self.packs:
            for c, _pos in p._positions(view, offs):
                if c not in seen:
                    seen.add(c)
                    out.append(c)
        return out

    def find_positions(self, text, rendered=False, ends=False):
        view, offs = (text or "", None) if rendered else rendered_view(text or "")       # K104d: see Pack's
        out = []
        for p in self.packs:
            out.extend(p._positions(view, offs, ends))                                   # K111b: ends - see Pack's
        return sorted(out, key=lambda t: t[1])

    def keys(self, cites):
        ks = set()
        for p in self.packs:
            ks |= p.keys(cites)
        return ks

    def label(self, key):
        for p in self.packs:
            if key[0] in p._by_kind:
                return p.label(key)
        return " ".join(str(x) for x in key)

    def file_matches(self, key, filename, body):
        return any(p.file_matches(key, filename, body) for p in self.packs)

    def own_titles(self, filename, body):
        """K132: every pack's `Pack.own_titles`, as ``[(label, title)]`` - what the corpus prints."""
        return [(p.label(k), t) for p in self.packs for k, t in p.own_titles(filename, body)]

    @property
    def official_domains(self):
        out, seen = [], set()
        for p in self.packs:
            for d in p.official_domains:
                if d not in seen:
                    seen.add(d)
                    out.append(d)
        return out

    def is_primary(self, cite):
        """Does this citation promise a document that OUGHT to be in a corpus of primary sources?

        The distinction pays for itself in the report. A missing quotation whose neighbour is a
        statute citation means *the statute is not downloaded, or the quotation is wrong*. A missing
        quotation with no legal citation anywhere near it is a reference letter, a news article, an
        exhibit - it was never going to be in a corpus of statutes. Filing both under one heading is
        how a real fabrication hides in a pile of shrugs. Measured on a real corpus: of 1 606
        misses, 625 were tool output, 479 legal, 502 evidentiary. One number, three meanings.
        """
        for p in self.packs:
            if p.primary_hint and re.search(p.primary_hint, cite, re.I):
                return True
        return False


def load_packs(names):
    d = os.path.abspath(PACKS_DIR)
    out = []
    for n in names or []:
        path = n if (os.path.isabs(n) or n.endswith(".json")) else os.path.join(d, n + ".json")
        if not os.path.exists(path):
            raise SystemExit(
                "citation pack not found: %s\navailable: %s\n"
                "A pack is a JSON file; see FEATURES.md, section 'Citation packs'."
                % (n, ", ".join(available_packs()) or "(none)"))
        with open(path, encoding="utf-8") as fh:
            out.append(Pack(json.load(fh)))
    return PackSet(out)


# ---------------------------------------------------------------------------------- USC -> INA
# Title 8 of the U.S. Code is the codification of the Immigration and Nationality Act. The two
# citation systems name the same provisions, and a document that cites `8 U.S.C. § 1255(k)` and a
# bank entry that cites «section 245(k) of the Act» are talking about the same law - but their
# fine keys are different tuples, and the coverage check will miss the mine unless one is folded
# into the other. Measured in the sister project: an empty MINES section under `USC_TO_INA=None`
# hid a hit the panel later caught by hand.
#
# The mapping is authoritative (USCIS publishes it under the same name it uses on the code) and
# is deliberately restricted to the sections a working immigration practice cites. Adding a row
# does not risk over-firing - the map is one-to-one - and a missing row degrades to "no INA fold"
# for that section, not to a wrong fold. If a section needed here is not in the table, add the
# row; do not paper over it with a heuristic.
USC_TO_INA = {
    "1101": "101", "1102": "102", "1103": "103", "1104": "104",
    "1151": "201", "1152": "202", "1153": "203", "1154": "204", "1155": "205",
    "1157": "207", "1158": "208", "1159": "209",
    "1181": "211", "1182": "212", "1183": "213", "1184": "214", "1185": "215",
    "1186a": "216", "1186b": "216A",
    "1187": "217", "1188": "218", "1189": "219",
    "1201": "221", "1202": "222", "1203": "223",
    "1225": "235", "1226": "236", "1227": "237", "1228": "238",
    "1229": "239", "1229a": "240", "1229b": "240A", "1229c": "240B",
    "1231": "241", "1232": "241A",
    "1252": "242", "1253": "243", "1254a": "244",
    "1255": "245", "1255a": "245A", "1256": "246", "1257": "247",
    "1258": "248", "1259": "249",
    "1281": "251", "1282": "252", "1283": "253", "1284": "254", "1285": "255",
    "1286": "256", "1287": "257", "1288": "258",
    "1301": "261", "1302": "262", "1303": "263", "1304": "264", "1305": "265",
    "1306": "266",
    "1321": "271", "1322": "272", "1323": "273", "1324": "274",
    "1324a": "274A", "1324b": "274B", "1324c": "274C",
    "1325": "275", "1326": "276", "1327": "277", "1328": "278", "1329": "279",
    "1330": "280",
    "1361": "291", "1362": "292", "1363": "293",
    "1401": "301", "1402": "302", "1403": "303", "1404": "304", "1405": "305",
    "1406": "306", "1407": "307", "1408": "308", "1409": "309",
    "1421": "310", "1422": "311", "1423": "312", "1424": "313",
    "1427": "316", "1428": "317", "1429": "318", "1430": "319",
    "1431": "320", "1432": "321", "1433": "322", "1434": "323", "1435": "324",
    "1436": "325", "1437": "326", "1438": "327", "1439": "328", "1440": "329",
    "1441": "330", "1442": "331", "1443": "332", "1444": "333", "1445": "334",
    "1446": "335", "1447": "336", "1448": "337", "1449": "338",
    "1451": "340", "1452": "341", "1453": "342", "1454": "343", "1455": "344",
    "1481": "349", "1482": "350", "1483": "351",
    "1501": "358", "1502": "359", "1503": "360", "1504": "361",
    "1521": "411",
    "1601": "501", "1602": "502",
}

# The reverse. Two names for one home, computed - not restated - so a fix on the source lands on
# the mirror at import.
INA_TO_USC = {v.lower(): k for k, v in USC_TO_INA.items()}
