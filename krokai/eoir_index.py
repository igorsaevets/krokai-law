# -*- coding: utf-8 -*-
"""EOIR's list of published I&N decisions as data: the index, the comparison of names, and a decision's own number.

Moved out of `eoir` by K359 (2026-12-14): `citations` - a primitive every module imports - binds a corpus file to the
decision a citation names by the «Interim Decision #N» the decision prints at the top of its own page, read through
this list (pack rule `where: eoir_id`), and the import ratchet (selftest K194) lets a primitive import only its own
layer or a lower one. Nothing here reads a draft or the network: `eoir` builds the list, checks a draft's citations
against it and re-exports every name below, so `eoir.load`, `eoir.Index`, `eoir.names_agree` ... are these.
"""
from __future__ import annotations

import bisect
import difflib
import os
import re
import unicodedata

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "eoir-decisions.tsv")


# ------------------------------------------------------------------------------------------------ names
_HYPHENS = {ord(c): "-" for c in (chr(0x2010), chr(0x2011))}     # EOIR's volume 27-28 pages: «R‑A‑F‑» (U+2011)


def _fold(s):
    s = unicodedata.normalize("NFKD", s or "").translate(_HYPHENS)
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


_STOP = {"matter", "of", "in", "re", "the", "inc", "llc", "ltd", "corp", "corporation", "co", "company", "and",
         "petitioner", "respondent", "applicant", "beneficiary", "et", "al",
         "superseded", "overruled", "vacated", "modified", "reversed", "withdrawn"}     # K043f: a status is no name
_INITIALS = re.compile(r"^(?:[a-z]{1,3}-)+[a-z]{0,3}-?$")


def _tokens(name):
    t = re.sub(r"^\s*(?:matter\s+of|in\s+re)\s+", "", _fold(name))
    return [w for w in re.findall(r"[a-z0-9][a-z0-9'\-]*", t) if w not in _STOP]


def _initials(name):
    words = _tokens(name)
    return bool(words) and all(_INITIALS.match(w) for w in words)


def _close(x, y):
    """One word against another: equal, one the start of the other («SOFFIC» / «Soffici»), or a misspelling of it
    («MOGARRABI» on EOIR's list for Matter of Mogharrabi; «GHUNAM» / Ghunaim) - ratio 0.8 on words of 5+ letters."""
    if x == y:
        return True
    if min(len(x), len(y)) < 5:
        return False
    return x.startswith(y) or y.startswith(x) or difflib.SequenceMatcher(None, x, y).ratio() >= 0.8


def _parties(name):
    """A name of initials as its parties' letters: «Y-L-, A-G- & R-S-R-» -> ['yl', 'ag', 'rsr']."""
    t = re.sub(r"^\s*(?:matter\s+of|in\s+re)\s+", "", _fold(name))
    out = []
    for chunk in re.split(r"[,;&]|\band\b", t):
        letters = "".join(w for w in re.findall(r"[a-z]+", chunk) if w not in _STOP)
        if letters:
            out.append(letters)
    return out


def names_agree(draft, listed):
    """Is the drafter's «Matter of X» plausibly EOIR's caption at that address? -> True, False, or None when there is
    nothing to compare (a name with no word; initials against a full name). Lenient on purpose: a short name
    («Matter of Alpha» for «ALPHA GAMMA CENTER») agrees; a name with no word in common does not. Initials compare
    PARTY by party («D-R-» is not «C-R-»; «Y-L-» for «Y-L-, A-G- & R-S-R-» agrees - the draft names the first party).
    K043f (the K043b panel): «S-C-Y-» agreed with «S-» (a letter prefix) and «Wu» with «LI» - a name with no word of 3+
    letters was waved through unread (48 of EOIR's rows have none: NG, KO, WU, LI, HO …); now such a name is compared
    word for word."""
    if not _tokens(draft) or not _tokens(listed):
        return None
    di, li = _initials(draft), _initials(listed)
    if di or li:
        if di != li:
            return None
        a, b = _parties(listed), _parties(draft)
        n = min(len(a), len(b))
        return bool(n) and a[:n] == b[:n]
    parts = lambda ws: ws | {p for w in ws for p in w.split("-") if len(p) >= 3}       # noqa: E731
    da = parts({w for w in _tokens(draft) if len(w) >= 3})
    lb = parts({w for w in _tokens(listed) if len(w) >= 3})
    if da and lb:
        return any(_close(x, y) for x in da for y in lb)
    return bool(set(_tokens(draft)) & set(_tokens(listed)))


# ------------------------------------------------------------------------------------------------ the data file
def read_tsv(path):
    meta, rows, header = [], [], None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")                  # a checkout that wrote CRLF keeps no «\r» in the last column
            if line.startswith("# "):
                meta.append(line[2:])
            elif header is None:
                header = line.split("\t")
            elif line:
                cells = line.split("\t")
                r = dict(zip(header, cells + [""] * (len(header) - len(cells))))
                r["vol"], r["page"] = int(r["vol"]), int(r["page"])
                rows.append(r)
    return rows, meta


# ------------------------------------------------------------------------------------------------ the index
class Index(object):
    """Lookups by (volume, first page). `volumes` = the volume numbers whose list was READ when this was built - a
    volume outside it is «not checked», never «not found»."""

    def __init__(self, rows, meta=(), volumes=None, built=""):
        self.rows, self.meta = rows, list(meta)
        self.by, self.by_id, self.firsts, self.unpaged, self.ids, self.by_pdf = {}, {}, {}, {}, {}, {}
        for r in rows:
            if (r.get("id") or "").isdigit():
                self.by_id[(r["vol"], int(r["id"]))] = r
            if not r["page"]:                           # K043f: EOIR printed no first page of its own (A4)
                self.unpaged.setdefault(r["vol"], []).append(r)
                continue
            self.by.setdefault((r["vol"], r["page"]), []).append(r)
            if (r.get("id") or "").isdigit():
                self.ids.setdefault(r["vol"], []).append((int(r["id"]), r["page"]))
            if r.get("pdf"):
                self.by_pdf.setdefault(r["pdf"], []).append(r)
        for (v, p) in self.by:
            self.firsts.setdefault(v, []).append(p)
        for d in (self.firsts, self.ids):
            for v in d:
                d[v].sort()
        vols = volumes
        if vols is None:
            for m in self.meta:
                if m.startswith("volumes read: "):
                    vols = _parse_vols(m[len("volumes read: "):])
        self.volumes = set(vols if vols is not None else self.firsts)
        self.built = built or next((m[len("built: "):] for m in self.meta if m.startswith("built: ")), "")

    def rows_for_id(self, n):
        """K359: the rows EOIR lists under the ID number `n` («Interim Decision #n»), whatever the volume."""
        if getattr(self, "_by_num", None) is None:
            self._by_num = {}
            for r in self.rows:
                if str(r.get("id") or "").isdigit():
                    self._by_num.setdefault(int(r["id"]), []).append(r)
        return self._by_num.get(int(n), [])

    def lookup(self, vol, page):
        """-> (status, rows, neighbour). status: «listed» · «ambiguous» · «id as page» · «not a first page» ·
        «newer» · «before the lists» · «unread»."""
        if vol not in self.volumes:
            if self.volumes and vol > max(self.volumes):
                return "newer", [], None
            if self.volumes and vol < min(self.volumes):
                return "before the lists", [], None
            return "unread", [], None
        hit = self.by.get((vol, page))
        if hit:
            return ("ambiguous" if len(hit) > 1 else "listed"), hit, None
        if (vol, page) in self.by_id:                   # «20 I&N Dec. 3117»: EOIR's own headnotes cite ID numbers so
            return "id as page", [self.by_id[(vol, page)]], None
        cand = self.unpaged_at(vol, page)
        if cand:
            return "unpaged", cand, None
        firsts = self.firsts.get(vol, [])
        if vol == max(self.volumes) and (not firsts or page > firsts[-1]):
            return "newer", [], (self.by[(vol, firsts[-1])][0] if firsts else None)
        i = bisect.bisect_left(firsts, page) - 1
        return "not a first page", [], (self.by[(vol, firsts[i])][0] if i >= 0 else None)

    def unpaged_at(self, vol, page):
        """K043f (A4): the decisions of `vol` EOIR prints with no first page whose place by ID - between the listed
        decisions with the nearest IDs below and above - holds `page`; each a copy with `between` = (low, high page)."""
        out, ids = [], self.ids.get(vol, [])
        for u in self.unpaged.get(vol, []):
            if not (u.get("id") or "").isdigit():
                continue
            i = bisect.bisect_left(ids, (int(u["id"]), 0))
            lo, hi = (ids[i - 1][1] if i > 0 else 0), (ids[i][1] if i < len(ids) else None)
            if lo < page and (hi is None or page < hi):
                out.append(dict(u, between=(lo, hi)))
        return out

    def twin_pages(self, r):
        """K043f (A11): the other addresses EOIR's lists give the same PDF."""
        return [x for x in self.by_pdf.get(r.get("pdf") or "", []) if (x["vol"], x["page"]) != (r["vol"], r["page"])
                and names_agree(x["name"], r["name"]) is not False]


def _parse_vols(s):
    out = set()
    for part in re.split(r"[,\s]+", s.strip()):
        if "-" in part:
            a, b = part.split("-", 1)
            out |= set(range(int(a), int(b) + 1))
        elif part.isdigit():
            out.add(int(part))
    return out


_LOADED = {}


def load(path=None):
    """The shipped index (cached), or the one `use()` put in place. None when the file is missing or unreadable -
    callers then print «not checked», never a verdict."""
    if path is None and "override" in _LOADED:     # an explicit path reads that file, whatever `use()` put in place
        return _LOADED["override"]
    p = path or DATA_FILE
    if p not in _LOADED:
        try:
            rows, meta = read_tsv(p)
            _LOADED[p] = Index(rows, meta)
        except (OSError, ValueError, KeyError):
            _LOADED[p] = None
    return _LOADED[p]


def use(index):
    """Put `index` in place of the shipped one; `use(None)` restores the shipped one."""
    if index is None:
        _LOADED.pop("override", None)
    else:
        _LOADED["override"] = index


# ------------------------------------------------------------------------------------------------ a decision's own number
# 🔴 K359 + K043e (2026-12-14): A DECISION IS KNOWN BY THE NUMBER EOIR PRINTS AT THE TOP OF ITS OWN PAGE. `check` knew a
# decision's file only by its name, a «Cite as V I&N Dec. P» running head or a title line in its first 120 characters
# (K104), so a decision kept under EOIR's own name («NNNN.pdf», «dl.pdf» - what `fetch` saves) stayed «not in your
# sources». Measured on a shelf of 29 EOIR decisions `fetch` downloaded: 16 unknown to their I&N citation (volumes
# 8-22 print none) and 11 to «Matter of X» - a footnote or a headnote before the caption, «In re X», a given name before
# the surname; on a real agent's matter whose copies open with a provenance line, decisions on disk read «not in your
# sources - EOIR's PDF: krokai fetch ...» and «Matter of X ... Download it ... this is not a pass» (private record
# K359). EOIR prints «Interim Decision #N» at the top of every page. A text that CITES a decision writes «Interim
# Decision N», «Matter of X, Interim Decision #N» or the reporter: measured on the shelf and on agents' matters, every
# «#N» that was not the file's own stood AFTER its own (a page-1 citation of an older decision, an OCR misread of the
# own number on a later page), and a hand-made list of decisions carried its first «#N» thousands of characters in. So
# a file IS the decision when its FIRST «Interim Decision #N» starts in its first OWN_ID_HEAD characters (page 1's
# running head, after any provenance line a copy carries), no «Matter of» / «In re» stands in the 80 characters before
# it (the citation's form), EOIR's list names ONE decision for N, and a caption after it in the first
# OWN_CAPTION_HEAD characters names EOIR's party for N - the number alone may be misread (K043e). A page 1 without the
# running head (5 of 31 EOIR PDFs, K043b), a number OCR garbled or a caption it lost is not known this way:
# `eoir.rename_for` stays the way for those.
OWN_ID_HEAD = 600
OWN_CAPTION_HEAD = 1500
_OWN_ID = re.compile(r"Interim\s+Decision\s*#\s*(\d{3,5})(?!\d)", re.I)
_CAPTION_WORDS = re.compile(r"\b(?:Matter\s+of|In\s+re)\b", re.I)
_OWN_CAPTION = re.compile(r"\b(?:Matter\s+of|In\s+re)\s+([^\n,()]{1,60})", re.I)


def _caption_names(cap, name):
    """K359: does a page's caption text («Ada ZORVATH, Respondent», «K-S-In Exclusion …» where the reader glued the
    next line) name EOIR's party `name`? `names_agree`, or - for a name of initials, which that test reads word by word
    - the caption starting with it."""
    if names_agree(cap, name) is True:
        return True
    return _initials(name) and _fold(cap).startswith(_fold(name).strip())


def own_row(body, index=None):
    """K359: the row of EOIR's list for the decision a file's own page names (see above), or None."""
    head = (body or "")[:OWN_ID_HEAD + 32]
    m = _OWN_ID.search(head)
    if not m or m.start() >= OWN_ID_HEAD or _CAPTION_WORDS.search(head[max(0, m.start() - 80):m.start()]):
        return None
    idx = index if index is not None else load()
    if idx is None:
        return None
    rows = idx.rows_for_id(int(m.group(1)))
    if len({(r["vol"], r["page"]) for r in rows}) != 1:
        return None
    for c in _OWN_CAPTION.finditer((body or "")[:OWN_CAPTION_HEAD], m.end()):
        if _caption_names(c.group(1), rows[0]["name"]):
            return rows[0]
    return None


def file_is(groups, body, compare):
    """K359: is the file whose indexed text is `body` the decision a key names - by `own_row`? `compare` «vol_page»: the
    key's groups are an I&N Dec. volume and first page; «name»: the name of a «Matter of X» key."""
    r = own_row(body) if body else None
    if r is None:
        return False
    if compare == "vol_page":
        try:
            return (int(groups[0]), int(groups[1])) == (int(r["vol"]), int(r["page"]))
        except (TypeError, ValueError, IndexError):
            return False
    if compare == "name":
        return bool(groups) and names_agree(str(groups[0]), r["name"]) is True
    return False
