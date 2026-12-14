"""K111b - the draft's pincite against the page the source prints.

🔴 K111 (2026-12-06): `quote` and `check` named the printed page of every match («PDF page 2 of 5, printed page 297»),
and nothing compared it with the pincite the draft writes beside the quotation («21 I&N Dec. 296, 299»): the right
words under a pincite to another page read VERIFIED. Measured on six filed papers (private record K111): 14 I&N Dec.
citations stood beside quotations, every one pinned; 4 could be compared (the citation names the file the words were
found in, and that file names its printed pages) - 3 held, 1 did not: a filed petition quoted a decision's HEADNOTE,
printed on the decision's first page, under the page of the opinion it cited. EOIR's citation rule (Policy Manual,
Part VII, Appendix G): «Citations to a specific point should include the precise page number(s) on which the point
appears.» An adjudicator who follows a wrong pincite finds other words; the tool held both numbers and said nothing.

What is compared: a citation of a PAGE reporter - I&N Dec. and the Federal Register (`PAGE_KINDS`) - standing in a
quotation's near ring (`extract.citation_sites`, the address's own ring), whose own address names the file the words
were found in (`KeyMap.resolve`), against the printed page(s) of each place the words stand there (`verify.page_of`).
Per SITE - the draft file: the same quotation filed in two documents with two pincites gets two answers. The short
form «21 I&N Dec. at 299» counts only when its volume is the volume of a full citation bound to that file AND its page
lies inside the pages the file prints; «Id. at 299» is not read (its antecedent is another task). A section citation
(CFR, U.S.C., the Policy Manual) names no page and is outside this; so are Statutes at Large (their marker labels
collide with the span grammar - 0 beside a quotation in the papers) and federal reporters (no address in the packs).

🔴 NEVER a verdict, never the exit code - K023's rule: a gate here would reward deleting the pincite, the one thing that
makes the point checkable (the address layer and the K043b / K043c passes stand on the same line). A wrong pincite is
its own fact, printed beside the verdict: one console line, a REPORT.md section for EVERY verdict (a VERIFIED row is
detailed nowhere else), the «Found in» line of a flagged row, the reading list's `pin` fact.
"""

import re

PAGE_KINDS = ("indec", "fr")
LOUD = ("mismatch",)
SOFT = ("runs on", "no pin", "below first page")
QUIET = ("holds", "not compared")

# 🔴 THE GRAMMAR, measured on 534 law files (private record K111): 2 773 I&N Dec. citations, 659 pinned - one page 428,
# a hyphen span with dropped digits («375-76») 97, a footnote 93, an en dash span with dropped digits 18, a full span
# 16 + 2, several pins 4; 2 773 FR citations, 761 pinned, the pages running to SIX digits (89 FR 103054). Bluebook drops
# the leading digits a span's end shares («1012-15»), EOIR keeps them («109-110»): both are read. A pin must END at a
# terminator - «24 FR 9565, 3 CFR, 1959-1963 Comp.» and «, 26 I&N Dec. 1» are not pins, nor is a PDF's split «4 70».
# `eoir._AFTER` consumes a subset of this grammar (the pins before a parenthetical); every pin it reads is read here.
_DASHES = "-" + "".join(chr(c) for c in (0x2010, 0x2011, 0x2013, 0x2014))
# K111b's own run of this reader over the same 534 files (`private` k111b_grammar_diff) added two shapes: a span broken
# at a PDF line end («375-» + line break + «76») and two pages joined by «and» / «&» («72934 and 72936»).
_ITEM = re.compile(r"(?P<star>\*)?(?P<a>\d{1,6})(?!\d)"
                   r"(?:\s{0,2}[" + _DASHES + r"]\s{0,2}(?P<b>\d{1,6})(?!\d))?"
                   r"(?:\s*(?:&\s*)?(?:nn?|fns?)\.\s*\d{1,4}(?:\s*[" + _DASHES + r"]\s*\d{1,4})?)?")
_CLOSERS = "(\\[\\]),;.:!?\"'" + "".join(chr(c) for c in (0x201C, 0x201D, 0x2018, 0x2019, 0xAB, 0xBB, 0x2013, 0x2014))
_TERM = re.compile(r"\s*(?:[" + _CLOSERS + r"]|$)|[ \t]*\r?\n[ \t]*\r?\n|\s+(?:and|&)\s+(?=\d)")
_SEP = re.compile(r"\s*,\s*(?:(?:at|pp?\.)\s*)?", re.I)
_SEP_NEXT = re.compile(r"\s*(?:,|and\b|&)\s*(?:(?:at|pp?\.)\s*)?", re.I)      # «and» / «&» only BETWEEN two pins
_PASSIM = re.compile(r"\s*,\s*passim\b", re.I)
_SHORT = re.compile(r"\b(\d{1,3})\s*I\s?&\s?N\s*Dec\.?\s*at\s*(\d{1,6})$", re.I)


def read_pins(after, at_item=False):
    """The pincite written right after a citation: `(pins, raw)` - `pins` a list of `(first, last)` printed pages, or
    the strings «*» (a star page) / «passim» / «?» (a span whose end falls before its start); `raw` the pincite as
    written. `([], "")` when none is written. `at_item`: `after` starts AT the first item - a short form's «at P»."""
    s, i, pins, start, stop = after or "", 0, [], None, None
    while True:
        if at_item and not pins:
            j = i
        else:
            if _PASSIM.match(s, i):
                m = _PASSIM.match(s, i)
                pins.append("passim")
                start = m.end() - len("passim") if start is None else start
                stop = m.end()
                break
            m = (_SEP_NEXT if pins else _SEP).match(s, i)
            if not m:
                break
            j = m.end()
        it = _ITEM.match(s, j)
        if not it or not _TERM.match(s, it.end()):
            break
        a, b = it.group("a"), it.group("b")
        if it.group("star"):
            pins.append("*")
        elif b is None:
            pins.append((int(a), int(a)))
        else:
            if len(b) < len(a):
                b = a[:len(a) - len(b)] + b          # Bluebook: «805-06» is 805-806, «1012-15» 1012-1015
            pins.append((int(a), int(b)) if int(b) >= int(a) else "?")
        start = j if start is None else start
        stop = i = it.end()
    return pins, (s[start:stop].strip() if pins else "")


def read_site(after, packs):
    """`[(citation, after)]` of one site's near ring -> its page-reporter citations, each with its pincite:
    `{"cite", "key", "first", "pins", "raw"}` for a full citation, `{"cite", "vol", "pins", "raw"}` for a short form."""
    out = []
    for cite, rest in after or ():
        m = _SHORT.search(cite)
        if m:
            pins, raw = read_pins(m.group(2) + rest, at_item=True)
            out.append({"cite": cite, "vol": int(m.group(1)), "pins": pins, "raw": raw})
            continue
        for k in sorted(packs.keys([cite])):
            if k[0] in PAGE_KINDS and len(k) == 3 and str(k[2]).isdigit():
                pins, raw = read_pins(rest)
                out.append({"cite": cite, "key": list(k), "first": int(k[2]), "pins": pins, "raw": raw})
    return out


def _spans(page):
    """The printed `(first, last)` of each place the words stand (None where unknown or not a plain number)."""
    out = []
    for p in (page or {}).get("printed") or ():
        if not p:
            out.append(None)
            continue
        a, b = (str(x) for x in p)
        out.append((int(a), int(b)) if a.isdigit() and b.isdigit() else None)
    return out


def file_run(where, corpus):
    """`(first, last)` - the printed pages the file `where` itself prints, or None."""
    if where.lower().endswith(".pdf"):
        run = corpus.printed_run(where) if hasattr(corpus, "printed_run") else None
        if not run or run.get("offset") is None:
            return None
        idx = [i for i, k in enumerate(run.get("kinds") or "", 1) if k != "n"]
        return (idx[0] + run["offset"], idx[-1] + run["offset"]) if idx else None
    if not hasattr(corpus, "marker_ends"):
        return None
    _ends, labels, _why = corpus.marker_ends(where)
    nums = [int(x) for x in labels or () if x and str(x).isdigit()]
    return (min(nums), max(nums)) if nums else None


def _pw(span):
    a, b = span
    return "printed page %d" % a if a == b else "printed pages %d-%d" % (a, b)


def judge(pins, first, spans, run=None):
    """`(state, note)` for one citation's pincite against the printed spans of the places its words stand."""
    known = [s for s in spans if s]
    if not known:
        return "not compared", "the printed page of the words is unknown"
    there = "; ".join(_pw(s) for s in known)
    if not pins:
        if any(a <= first <= b for a, b in known):
            return "holds", "no pincite, and the words stand on the citation's first page"
        return "no pin", ("no pincite, and the words are not on the citation's first page %d - EOIR asks for the page "
                          "the point appears on: add «, %s» (%s)"
                          % (first, "-".join(str(x) for x in sorted(set(known[0]))), there))
    nums = [p for p in pins if isinstance(p, tuple)]
    valid = [p for p in nums if p[1] >= first]
    pinned = ", ".join("%d" % a if a == b else "%d-%d" % (a, b) for a, b in nums)
    if any(pa <= a and b <= pb for a, b in known for pa, pb in valid):
        return "holds", "the words stand on %s, inside the pincite" % there
    if any(a <= pb and pa <= b for a, b in known for pa, pb in valid):
        return "runs on", ("the words stand on %s and run past the pincite %s - a passage across two pages pins "
                           "both" % (there, pinned))
    if nums and not valid and len(nums) == len(pins):
        return "below first page", ("the pincite %s lies before the first page %d the citation names - a typo or a "
                                    "misread" % (pinned, first))
    if len(nums) < len(pins) or len(known) < len(spans):
        return "not compared", ("a star page, «passim» or a malformed span" if len(nums) < len(pins)
                                else "one place the words stand names no printed page")
    note = "the draft's pincite: page %s; the words stand on %s" % (pinned, there)
    if run and not any(run[0] <= a <= run[1] or run[0] <= b <= run[1] for a, b in valid):
        note += " - page %s is not a page of this file; it prints %d-%d" % (pinned, run[0], run[1])
    return "mismatch", note


def judge_row(sites, reads, where, page, keymap, corpus):
    """K111b: the per-site answers for one row - `[{"file", "tier", "cite", "pin", "state", "note", "printed", "pdf"}]`;
    [] when no page-reporter citation beside it names the file its words were found in. `reads` is aligned with
    `sites` (`read_site` per site); `where` the file the words were found in, `page` `verify.page_of`'s answer."""
    if not where or not any(reads or ()):
        return []
    firsts = {}                                     # volume -> first page of a full I&N citation bound to `where`
    bound = []
    for rs in reads:
        b = []
        for r in rs or ():
            if "key" in r and where in (keymap.resolve(tuple(r["key"])) or ()):
                b.append(r)
                if r["key"][0] == "indec":
                    firsts.setdefault(int(r["key"][1]), r["first"])
        bound.append(b)
    if not any(bound):
        return []
    spans, run = _spans(page), file_run(where, corpus)
    out = []
    for site, rs, b in zip(sites, reads, bound):
        mine = []
        for r in rs or ():
            if "vol" in r:                          # a short form: its volume bound, its page one this file prints
                nums = [p for p in r["pins"] if isinstance(p, tuple)]
                if r["vol"] not in firsts or not run or not nums or not all(
                        run[0] <= a and bb <= run[1] for a, bb in nums):
                    continue
                first = firsts[r["vol"]]
            elif r in b:
                first = r["first"]
            else:
                continue
            if not page:
                state, note = "not compared", "the file names no printed page (not a PDF with printed numbers, no " \
                                              "page markers)"
            else:
                state, note = judge(r["pins"], first, spans, run)
            e = {"file": site["file"], "tier": site["tier"], "cite": r["cite"], "pin": r["raw"], "state": state,
                 "note": note, "printed": (page or {}).get("printed") or [], "pdf": (page or {}).get("pdf_pages") or []}
            if site.get("line"):            # K278: a site is a quoted PLACE - two in one file print apart, `file:line`
                e["line"] = site["line"]
            if e not in mine:
                mine.append(e)
        if any(e["state"] not in ("no pin", "not compared") for e in mine):
            mine = [e for e in mine if e["state"] != "no pin"]     # another citation beside it carries the pincite
        if any(e["state"] in ("holds", "runs on") for e in mine):
            # a second pincite to the same file in the same paragraph is the next sentence's, not this quotation's: the
            # one that holds answers for it (a page-break-free paragraph quoting two passages of one decision)
            mine = [e for e in mine if e["state"] not in LOUD + ("below first page",)]
        out += mine
    return out


def loud_count(rows, tiers="AB"):
    """Quotations with a pincite to a page their words are not on, in the given tiers - the console line's number."""
    return sum(1 for r in rows if any(p["state"] in LOUD and p["tier"][:1] in tiers for p in r.get("pin") or ()))


def console_line(rows):
    n = loud_count(rows)
    if not n:
        return ""
    return ("🔴 PINCITE, tiers A+B: %d quotation(s) cite a printed page their words are not on - whatever the verdict, "
            "VERIFIED included; REPORT.md «Pincite and printed page disagree» names both pages. Not in the exit code: "
            "fix the pincite, never delete it." % n)


def at(p):
    """K278: where a pincite entry stands - `file:line`, or the file alone (an entry from before K278, the API)."""
    return "%s:%d" % (p["file"], p["line"]) if p.get("line") else p["file"]


def found_in(row):
    """The suffix of a flagged row's «Found in» line: its pincite states worth a word ("" when none)."""
    ps = [p for p in row.get("pin") or () if p["state"] in LOUD + SOFT]
    if not ps:
        return ""
    return " · pincite: " + "; ".join("%s%s - %s" % (p["cite"], ", " + p["pin"] if p["pin"] else "", p["state"])
                                      for p in ps[:3])


def signal(row):
    """The reading list's `pin` fact for a clean row (None when there is none)."""
    ps = [p for p in row.get("pin") or () if p["state"] in ("mismatch", "below first page")]
    if not ps:
        return None
    p = ps[0]
    return "the draft cites %s%s in `%s`: %s" % (p["cite"], ", " + p["pin"] if p["pin"] else "", at(p), p["note"])


def report_md(rows, zone_label=None):
    """REPORT.md: 🔴 every quotation, whatever its verdict, whose pincite names a page its words are not on; then 🟡
    the softer states of the filed tiers (a passage that runs past its pincite, no pincite, a pincite before the
    citation's first page)."""
    loud = [(r, p) for r in rows for p in r.get("pin") or () if p["state"] in LOUD]
    soft = [(r, p) for r in rows for p in r.get("pin") or () if p["state"] in SOFT and p["tier"][:1] in "AB"]
    md = []
    if loud:
        md += ["## 🔴 Pincite and printed page disagree - %d" % len(loud), "",
               "The citation beside the quotation names the file its words were found in, and its pincite names a "
               "printed page the words are not on. Listed for EVERY verdict - a VERIFIED quotation under a wrong "
               "pincite sends the reader to other words. EOIR (Policy Manual, Part VII, Appendix G): «Citations to a "
               "specific point should include the precise page number(s) on which the point appears.» Not in the exit "
               "code: fix the pincite, never delete it.", ""]
        for j, (r, p) in enumerate(loud, 1):
            md += ["### %d. [%s] %s, %s - %s" % (j, p["tier"][:1], p["cite"], p["pin"], r["verdict"]), "",
                   "> %s" % r["quote"][:300].replace("\n", " "), "",
                   "In `%s`: %s." % (at(p), p["note"]),
                   "Found in: `%s`%s%s" % (r.get("where") or "", " - %s" % r["page"]["label"] if r.get("page") else "",
                                          " · %s" % r["zone"]["label"] if r.get("zone") else ""), ""]
    if soft:
        md += ["## 🟡 Pincite to check, tiers A+B - %d" % len(soft), "",
               "A passage that runs past its pincite (pin both pages), a citation with no pincite whose words are not "
               "on its first page, a pincite before the citation's first page.", ""]
        for r, p in soft:
            md += ["* **%s** [%s] %s%s in `%s` - %s" % (p["state"], p["tier"][:1], p["cite"],
                                                       ", " + p["pin"] if p["pin"] else "", at(p), p["note"]),
                   "  > %s" % r["quote"][:160].replace("\n", " ")]
        md += [""]
    return md
