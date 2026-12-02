# -*- coding: utf-8 -*-
"""EOIR's own list of published I&N decisions, offline: name, volume, first page, tribunal, year, PDF.

WHY THIS MODULE EXISTS
----------------------
A filed letter cited an AAO precedent as the Board's - «(BIA <year>)» where EOIR's volume list and the decision's own
PDF say AAO - and no krokai check could see it: `check` knows only the files on disk, and that decision was not on
disk (K043, 2026-11-30); the drafter was told «Download it» and nothing about where the official text lives. EOIR
publishes every precedent's caption and PDF on its list pages, so a citation's tribunal, year and existence can be
checked without a network call.

WHAT IT READS - AND WHAT IT DOES NOT CLAIM
-------------------------------------------
Two kinds of EOIR page (read 2026-12-01): one page per volume (8-30) - a table row per decision, «NAME, <volume> I&N
Dec. <page> (<tribunal> <year>)» beside its PDF link, then its headnote - and the DHS/AAO/INS page, where a NEW
volume's AAO precedent is listed and the volume page does not carry it (30 I&N Dec. 67, AAO 2026: K043's panel). The
two share one volume / page space, so they are merged before any lookup. The rows are not clean - measured on all 24
pages (K043b census): the link reads «ID nnnn», «ID&nbsp;4003», a bare «1090» or nothing; «Dec.108», «(BIA1990)», «C-A-,
as 23 I&N Dec. 951», «AZURIN; 23 …», «Matter of KHAN» in a caption; and the two lists spell one decision two ways
(«MONASTRA» / «Monsatra», «MaD.D.alla») or give it two tribunals (IZUMMI, 22 I&N Dec. 169: «BIA» on the volume page,
«Assoc. Comm.» on the other). A dirty row is KEPT with its flags, never dropped; where the lists disagree both
readings are kept, and a draft that follows EITHER is not called wrong. EOIR's own note after a caption («, Overruled
by , 23 I&N Dec. 207 (BIA 2002)», «appeal sustained») is carried verbatim - this module never judges whether a
decision is good law, and a row without a note is NOT a statement that it is.
Absence is not evidence: a volume whose page was not read says «not checked», a decision newer than the build says
«newer than this index», a volume before EOIR's online lists (1-7) says so - never «does not exist».

🔴 No language model stands between EOIR and the data file (hard rule: bytes in, bytes out). `build` is plain
parsing; the shipped file names every page it was built from, with its sha256, so anyone can rebuild and compare.
"""
from __future__ import annotations

import bisect
import difflib
import html
import os
import re
import unicodedata

__all__ = ["parse_page", "build", "write_tsv", "read_tsv", "Index", "load", "use", "tribunal", "names_agree",
           "cite_check", "caption", "pdf_url", "DATA_FILE", "scan", "groups", "say", "print_block", "report_md",
           "suggestion"]

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "eoir-decisions.tsv")
BASE = "https://www.justice.gov"
COLUMNS = ("vol", "page", "name", "tribunal", "year", "id", "pdf", "note", "lists", "other", "flags")

# ------------------------------------------------------------------------------------------------ parsing
# Block boundaries. Inside a table row only </tr> ends the block: volume 25 puts the «ID nnnn» link in a <p> inside
# the row's second cell, so a </p> boundary there would split a caption from its own link (both rows lost).
_BOUND = re.compile(r"(?i)<tr\b[^>]*>|</tr\s*>|</p\s*>|<hr\b[^>]*>|</li\s*>|</h[1-6]\s*>|<br\s*/?>")
_INLINE = re.compile(r"(?i)</?(?:strong|b|em|i|span|a|u|sup|sub)\b[^>]*>")
_TAG = re.compile(r"<[^>]+>")
_A = re.compile(r'(?is)<a\b[^>]*?\bhref\s*=\s*"([^"]*)"[^>]*>(.*?)</a\s*>')
# The link EOIR puts on a decision: «ID nnnn», «ID&nbsp;4003» (vol. 28), a bare «1090» (vols. 9-14), the page
# number itself (the DHS/AAO/INS page) - or no text at all (vol. 28, twice). A PDF-shaped href is the test.
_NUM_LINK = re.compile(r"(?i)^\s*(?:ID)?\s*(\d{1,5})\s*$")
_PDFISH = re.compile(r"(?i)\.pdf\b|/dl\b|/media/\d")
_VOL_HEAD = re.compile(r"(?i)\bVolume\s*0?(\d{1,2})\b")
_TITLE = re.compile(r"(?is)<title[^>]*>(.*?)</title>")
# The caption as EOIR prints it. Loose on purpose (the dirty rows above): «Dec» optional, any spacing, a «;» for the
# comma, a stray short word before the volume, «(1ST VER)» inside a name. `name` is lazy and capped, so «TEXPERTS,
# INC., 29 I&N Dec. 491» keeps «, INC.» and a headnote sentence is never a name.
_NAME = (r"(?P<name>[^\s(](?:[^()]|\([^()]{0,24}\)){0,110}?)\s*[,;]\s*(?P<stray>[a-z]{1,3}\s+)?"
         r"(?P<vol>\d{1,2})\s*(?P<inn>I\s*&\s*N|I\s*N|&\s*N)\s*(?P<dec>Dec\b\.?)?")       # «27 IN Dec.», «10 &N Dec.»
_ROWISH = re.compile(r"(?i)I\s*&(?:amp;)?\s*N|(?<![A-Za-z])(?:IN|&(?:amp;)?N)\s*Dec\b")
CAPTION = re.compile(r"^" + _NAME + r"\s*(?P<page>\d{1,4})\s*\((?P<inner>[^()]*\d{4}[^()]*)\)(?P<rest>.*)$", re.S)
# The row whose caption has no «(tribunal year)» still names a volume and a page - kept, flagged.
_LOOSE = re.compile(r"^" + _NAME + r"\s*(?P<page>\d{1,4})(?P<rest>.*)$", re.S)
_YEAR = re.compile(r"(?<!\d)(1[89]\d\d|20\d\d)(?!\d)")          # «(BIA1982)»: no word boundary between A and 1


def _blocks(t):
    """(offset, block) pairs: a whole <tr>…</tr>, or text up to the next </p> / <hr> / </li> / </hN> / <br>."""
    pos, depth = 0, 0
    for m in _BOUND.finditer(t):
        tok = m.group(0).lower()
        if tok.startswith("<tr"):
            if depth == 0 and m.start() > pos:
                yield pos, t[pos:m.start()]
                pos = m.start()
            depth += 1
        elif tok.startswith("</tr"):
            depth = max(0, depth - 1)
            if depth == 0:
                yield pos, t[pos:m.end()]
                pos = m.end()
        elif depth == 0:
            yield pos, t[pos:m.end()]
            pos = m.end()
    if pos < len(t):
        yield pos, t[pos:]


def _text(fragment):
    """Inline tags vanish (EOIR writes «<strong>H-G-G</strong>-,»), block tags become a space; then entities."""
    t = _TAG.sub(" ", _INLINE.sub("", fragment))
    t = html.unescape(t).replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()


def pdf_url(r):
    """The row's PDF as an absolute URL (the file keeps EOIR's href as printed - most are site-relative)."""
    h = (r.get("pdf") or "").strip()
    return BASE + h if h.startswith("/") else h


def page_volume(html_text):
    """The volume a volume page is about, from its <title> («… | Volume 08»); None for the DHS/AAO/INS page."""
    m = _TITLE.search(html_text or "")
    if not m:
        return None
    t = _text(m.group(1))
    if "DHS" in t or "AAO" in t:
        return None
    v = _VOL_HEAD.search(t)
    return int(v.group(1)) if v else None


def parse_page(html_text, list_kind):
    """One EOIR list page -> `(rows, stats)`.

    `list_kind` is "V" for a volume page, "A" for the DHS/AAO/INS page. A row is a block whose text OPENS with a
    caption and that carries a PDF link; EOIR's headnotes cite other decisions in the same shape but link none, so a
    caption without a link is not a row (the census counts bold captions separately to show what this leaves out).
    """
    rows, stats = [], {"blocks": 0, "id_links": 0, "rows": 0, "dirty": 0, "unparsed": [], "vol_mismatch": 0}
    page_vol = page_volume(html_text) if list_kind == "V" else None
    heads = []                                          # the DHS/AAO/INS page: (offset, volume) of each «Volume N» head
    if list_kind == "A":
        for h in re.finditer(r"(?is)<h2\b[^>]*>(.*?)</h2\s*>", html_text or ""):
            v = _VOL_HEAD.search(_text(h.group(1)))
            if v:
                heads.append((h.start(), int(v.group(1))))
    starts = [h[0] for h in heads]
    for at, block in _blocks(html_text or ""):
        if not _ROWISH.search(block):
            continue
        stats["blocks"] += 1
        # 🔴 The ID link sits in the row's SECOND cell. A caption that carries a status cites the other decision with a
        # link on ITS page («COMPEAN …, 24 I&N Dec. 710 (A.G. 2009), vacated, 25 I&N Dec. <a>1</a>»): read from the
        # whole row, that «1» became COMPEAN's ID and its PDF the vacating decision's (3 rows, caught by the census's
        # count of links no row used).
        cells = re.split(r"(?i)</td\s*>", block, maxsplit=1)
        first, later = (cells[0], cells[1]) if len(cells) == 2 else (block, "")
        pick = lambda frag: [(html.unescape(h.strip()), _text(t)) for h, t in _A.findall(frag)    # noqa: E731
                             if _PDFISH.search(h)]
        p_first, p_later = pick(first), pick(later)
        pdfs = p_first + p_later
        text = _text(block)
        cap = CAPTION.match(text)
        flags = []
        if not cap:
            cap = _LOOSE.match(text)
            flags.append("no (tribunal year)")
        if not cap:
            if pdfs:                                    # a PDF link with no readable caption: counted, never guessed
                stats["unparsed"].append(text[:120])
            continue
        if not pdfs:
            continue                                    # a headnote's citation, not a row
        g = cap.groupdict()
        vol, pg = int(g["vol"]), int(g["page"])
        idl = [(not re.match(r"(?i)\s*ID", t), h, m.group(1)) for h, t in p_later for m in [_NUM_LINK.match(t)] if m]
        idl = [(h, n) for _bare, h, n in sorted(idl, key=lambda x: x[0])]   # «ID nnnn» before a bare number
        pagel = [h for h, t in p_first if t.strip() == g["page"]]
        stats["id_links"] += len(idl[:1])
        pdf, eid = idl[0] if idl else ((pagel or [(p_later or pdfs)[0][0]])[0], "")
        if not idl and not pagel:
            flags.append("a PDF link with no ID text")
        if g.get("inn") and "&" not in g["inn"] or g.get("inn") and not g["inn"].startswith("I"):
            flags.append("«%s Dec.»" % re.sub(r"\s+", "", g["inn"]))
        if g.get("stray"):
            flags.append("«%s» before the volume" % g["stray"].strip())
        if g.get("dec") is None:
            flags.append("no «Dec.»")
        elif re.search(r"Dec\.?\d", text):
            flags.append("no space after «Dec.»")
        inner = (g.get("inner") or "").strip()
        if inner and re.search(r"[A-Za-z.]\d{4}", inner):
            flags.append("no space before the year")
        rest = g.get("rest") or ""
        for _h, t in pdfs:                              # the link texts are not EOIR's note
            if t and _NUM_LINK.match(t):
                rest = re.sub(r"(?<!\d)%s(?!\d)" % re.escape(t.strip()), " ", rest, count=1)
        note = re.sub(r"\s+", " ", re.sub(r"\(\s*PDF\s*\)", " ", rest)).strip(" ,;")
        name = re.sub(r"(?i)^matter\s+of\s+", "", g["name"].strip(" ,;"))   # «Matter of KHAN» (vol. 28)
        y = _YEAR.search(inner)
        listed = page_vol
        if list_kind == "A" and starts:
            i = bisect.bisect_right(starts, at) - 1
            listed = heads[i][1] if i >= 0 else None
        if listed is not None and listed != vol:
            flags.append("listed under volume %d" % listed)
            stats["vol_mismatch"] += 1
        if flags:
            stats["dirty"] += 1
        rows.append({"vol": vol, "page": pg, "name": name,
                     "tribunal": (inner[:y.start()] if y else inner).strip(" ,;"), "year": y.group(1) if y else "",
                     "inner": inner, "id": eid, "pdf": pdf, "note": note, "lists": list_kind, "other": "",
                     "flags": "; ".join(flags)})
    stats["rows"] = len(rows)
    return rows, stats


# ------------------------------------------------------------------------------------------------ names, tribunals
def _fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


_STOP = {"matter", "of", "in", "re", "the", "inc", "llc", "ltd", "corp", "corporation", "co", "company", "and",
         "petitioner", "respondent", "applicant", "beneficiary", "et", "al"}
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


def names_agree(draft, listed):
    """Is the drafter's «Matter of X» plausibly EOIR's caption at that address? Lenient on purpose: a short name
    («Matter of Alpha» for «ALPHA GAMMA CENTER») agrees; a name with no word in common does not. Initials compare
    letter by letter («D-R-» is not «C-R-»; «DEF-» is «De F-»); «Y-L-» for «Y-L-, A-G- & R-S-R-» agrees (a prefix)."""
    if _initials(listed) or _initials(draft):
        a, b = (re.sub(r"[^a-z]", "", "".join(_tokens(x))) for x in (listed, draft))
        return bool(a and b) and (a.startswith(b) or b.startswith(a))
    parts = lambda ws: ws | {p for w in ws for p in w.split("-") if len(p) >= 3}       # noqa: E731
    da = parts({w for w in _tokens(draft) if len(w) >= 3})
    lb = parts({w for w in _tokens(listed) if len(w) >= 3})
    if not (da and lb):
        return True
    return any(_close(x, y) for x in da for y in lb)


# EOIR's labels (census 2026-12-01: BIA 2 742, Reg. Comm. 155, D.D. 114, A.G. 89, R.C. 63, A.C. 54, Comm. 49 …, AAO
# 12) and a drafter's spellings, to one word each. The legacy INS officers are ONE family: EOIR's two lists disagree
# INSIDE it («A.C.» on one, «Acting R.C.» on the other), so a drafter's exact officer title is never called wrong -
# only a different FAMILY is (the Board, the AAO, the Attorney General). A label not recognised is compared as
# written (dots, spaces and case dropped), never guessed into a family.
_TRIB = {"bia": "BIA", "board": "BIA", "aao": "AAO", "ag": "A.G.", "attygen": "A.G.", "attorneygeneral": "A.G.",
         "attorneygen": "A.G."}
_INS = re.compile(r"^(?:act(?:ing)?|dep(?:uty)?|asst|assit)?(?:ac|rc|dd|dc|c|oic|ins|dir|regcomm|reg|assoccomm)"
                  r"|comm|director|officer|regional|district")


def tribunal(label):
    """A tribunal label -> its canonical word ('' when the label is empty)."""
    t = re.sub(r"[\s.'’]", "", _fold(label or ""))
    if not t:
        return ""
    if t in _TRIB:
        return _TRIB[t]
    if _INS.search(t):
        return "INS"
    return t


def _pairs(inner):
    """«BIA 1966; A.G. 1967» -> {(BIA, 1966), (A.G., 1967)}; «BIA, A.G. 1959» -> {(BIA, ''), (A.G., 1959)};
    «BIA l982» -> {(BIA, '')} (the letter l for a one: the tribunal is still read, the year is not)."""
    out = []
    for part in re.split(r"[;,]", inner or ""):
        y = _YEAR.search(part)
        lab = part[:y.start()] if y else part
        lab = re.split(r"\s+(?=\S*\d)", lab.strip(), maxsplit=1)[0].strip(" ,;")
        lab = "" if not re.search(r"[A-Za-z]", lab) else lab
        if lab or y:
            out.append((tribunal(lab), y.group(1) if y else ""))
    return out


def _sets(*inners):
    ps = [p for i in inners for p in _pairs(i)]
    return {t for t, _y in ps if t}, {y for _t, y in ps if y}


def compare(draft_inner, row):
    """Which of tribunal / year differ between a draft's «(…)» and the row (both lists' readings count)."""
    dt, dy = _sets(draft_inner)
    it, iy = _sets(row.get("inner") or "%s %s" % (row.get("tribunal", ""), row.get("year", "")),
                   _other_inner(row))
    why = []
    if dt and it and not dt & it:
        why.append("tribunal")
    if dy and iy and not dy & iy:
        why.append("year")
    return why


def _other_inner(row):
    m = CAPTION.match(row.get("other") or "")
    return m.group("inner") if m else ""


def _other_name(row):
    m = CAPTION.match(row.get("other") or "")
    return re.sub(r"(?i)^matter\s+of\s+", "", m.group("name").strip()) if m else ""


# ------------------------------------------------------------------------------------------------ build, TSV
def caption(r):
    inner = r.get("inner") or " ".join(x for x in (r.get("tribunal", ""), r.get("year", "")) if x)
    return "%s, %d I&N Dec. %d (%s)" % (r["name"], r["vol"], r["page"], inner)


def _same_decision(a, b):
    """Two rows at one (volume, page): the same decision? Names that agree - or, across EOIR's TWO lists, one tribunal
    family and years at most one apart: 25 of the 29 cross-list pairs whose names disagree are one decision spelled
    two ways («MONASTRA» / «Monsatra», «HSUEH» / «Hseuh»), measured on the census."""
    if names_agree(a["name"], b["name"]):
        return True
    if a["lists"] == b["lists"]:
        return False
    at, ay = _sets(a["inner"])
    bt, by = _sets(b["inner"])
    years_close = bool(ay and by) and min(abs(int(x) - int(y)) for x in ay for y in by) <= 1
    return bool(at & bt) and years_close


def build(pages):
    """`pages`: dicts {url, kind ("V"|"A"), html, sha256, fetched}. -> `(rows, census)`.

    Merge: the two lists share one volume / page space; rows at one address that are one decision (`_same_decision`)
    become one row (lists «V+A»), the volume page's reading first and the other list's caption in `other` whenever
    name, tribunal or year differ. Rows at one address that are NOT one decision stay apart - a lookup there
    answers «ambiguous», never a pick.
    """
    census, raw = [], []
    for pg in pages:
        rows, st = parse_page(pg["html"], pg["kind"])
        census.append(dict(st, url=pg["url"], kind=pg["kind"], sha256=pg.get("sha256", ""),
                           fetched=pg.get("fetched", ""), volume=page_volume(pg["html"]) if pg["kind"] == "V" else None))
        raw += rows
    by = {}
    for r in raw:
        by.setdefault((r["vol"], r["page"]), []).append(r)
    out = []
    for key in sorted(by):
        merged = []
        for r in sorted(by[key], key=lambda x: (x["lists"] != "V", x["id"] == "")):
            twin = next((m for m in merged if _same_decision(r, m)), None)
            if twin is None:
                merged.append(dict(r))
                continue
            if r["lists"] not in twin["lists"].split("+"):
                twin["lists"] = "+".join(sorted(set(twin["lists"].split("+")) | {r["lists"]}, key="VA".index))
            if (not names_agree(r["name"], twin["name"]) or compare(r["inner"], twin)) and not twin["other"]:
                twin["other"] = caption(r)
                twin["flags"] = "; ".join(x for x in (twin["flags"], "EOIR's lists disagree") if x)
            for f in ("id", "pdf", "note", "year"):
                if not twin[f] and r[f]:
                    twin[f] = r[f]
        if len(merged) > 1:
            for m in merged:
                m["flags"] = "; ".join(x for x in (m["flags"], "%d decisions listed at this address" % len(merged)) if x)
        out += merged
    return out, census


def _clean(v):
    return re.sub(r"[\t\r\n]+", " ", str(v if v is not None else ""))


def write_tsv(rows, meta_lines, path):
    """The data file: `# ` provenance lines, a header row, one decision per line (tab-separated, UTF-8, LF)."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for m in meta_lines:
            f.write("# %s\n" % _clean(m))
        f.write("\t".join(COLUMNS + ("inner",)) + "\n")
        for r in rows:
            f.write("\t".join(_clean(r.get(c, "")) for c in COLUMNS + ("inner",)) + "\n")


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
        self.by, self.by_id, self.firsts = {}, {}, {}
        for r in rows:
            self.by.setdefault((r["vol"], r["page"]), []).append(r)
            if (r.get("id") or "").isdigit():
                self.by_id[(r["vol"], int(r["id"]))] = r
        for (v, p) in self.by:
            self.firsts.setdefault(v, []).append(p)
        for v in self.firsts:
            self.firsts[v].sort()
        vols = volumes
        if vols is None:
            for m in self.meta:
                if m.startswith("volumes read: "):
                    vols = _parse_vols(m[len("volumes read: "):])
        self.volumes = set(vols if vols is not None else self.firsts)
        self.built = built or next((m[len("built: "):] for m in self.meta if m.startswith("built: ")), "")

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
        firsts = self.firsts.get(vol, [])
        if vol == max(self.volumes) and (not firsts or page > firsts[-1]):
            return "newer", [], (self.by[(vol, firsts[-1])][0] if firsts else None)
        i = bisect.bisect_left(firsts, page) - 1
        return "not a first page", [], (self.by[(vol, firsts[i])][0] if i >= 0 else None)


def _parse_vols(s):
    out = set()
    for part in re.split(r"[,\s]+", s.strip()):
        if "-" in part:
            a, b = part.split("-", 1)
            out |= set(range(int(a), int(b) + 1))
        elif part.isdigit():
            out.add(int(part))
    return out


def vol_ranges(vols):
    vols, out = sorted(vols), []
    for v in vols:
        if out and v == out[-1][1] + 1:
            out[-1][1] = v
        else:
            out.append([v, v])
    return ", ".join("%d-%d" % (a, b) if a != b else str(a) for a, b in out)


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


# ------------------------------------------------------------------------------------------------ a draft's citations
# Before the volume: «Matter of NAME,» / «In re NAME,» (a «, Inc.» kept). After the page: pincites, then «(…)».
_BEFORE = re.compile(r"(?:Matter\s+of|In\s+re)\s+(?P<name>[^,;()\n]{1,90}?(?:,\s*(?:Inc|LLC|L\.L\.C|Ltd|Corp|Co|P\.C)\.?)?)"
                     r"\s*,\s*$")
_AFTER = re.compile(r"^(?:\s*,\s*(?:at\s+)?\d{1,4}(?:\s*[-–—]\s*\d{1,4})?(?:\s*n\.\s*\d+)?)*\s*"
                    r"\((?P<inner>[^()]{0,60})\)")


def cite_check(view, packs, index):
    """Every full «V I&N Dec. P» citation in a draft's rendered view -> one dict each, in reading order.

    The citation is found by the PRODUCT's own shape (the pack's `indec` key), so this sees exactly the citations
    `check` binds - an escaped «I\\&N» included, since the view is what the page renders. `status`: «agrees» ·
    «differs» (`why`: tribunal, year, name) · «ambiguous» · «id as page» · «not a first page» · «newer» ·
    «before the lists» · «unread» · «no index».
    """
    out = []
    for text, rel in packs.find_positions(view, rendered=True):
        keys = sorted(k for k in packs.keys([text]) if k and k[0] == "indec")      # sorted: a set's order (E-1191)
        if not keys:
            continue
        vol, page = int(keys[0][1]), int(keys[0][2])
        b = _BEFORE.search(view[max(0, rel - 160): rel])
        a = _AFTER.match(view[rel + len(text): rel + len(text) + 120])
        start = rel - (len(b.group(0)) if b else 0)
        end = rel + len(text) + (len(a.group(0)) if a else 0)
        rec = {"at": rel, "cite": view[start:end], "vol": vol, "page": page, "key": keys[0],
               "name": b.group("name").strip() if b else "", "inner": a.group("inner").strip() if a else "",
               "status": "no index", "why": [], "eoir": None, "neighbour": None}
        if index is not None:
            status, rows, nb = index.lookup(vol, page)
            rec["neighbour"], rec["status"] = nb, status
            if rows:
                rec["eoir"] = rows[0]
                rec["candidates"] = rows
            if status == "listed":
                r = rows[0]
                rec["why"] = compare(rec["inner"], r)
                if rec["name"] and not names_agree(rec["name"], r["name"]) \
                        and not (_other_name(r) and names_agree(rec["name"], _other_name(r))):
                    rec["why"].append("name")
                rec["status"] = "differs" if rec["why"] else "agrees"
        out.append(rec)
    return out


# ------------------------------------------------------------------------------------------------ `check`'s pass
# K043b part 2. Every draft's «V I&N Dec. P» citations against the index: a console block and a REPORT.md section,
# NEVER the exit code - EOIR's own lists disagree with EOIR's own headnotes in about 1 % of the citations the index
# can look up (5 of 460, K043b's calibration), and a gate that a publisher's slip can turn red teaches people to pass
# it by reflex (the rule K028 set for its editions block). Each line answers a narrow question: does EOIR's list carry
# a decision at this volume and FIRST page, under this tribunal, year and name - and is a file in the sources that
# decision.
STATUS_ORDER = ("differs", "ambiguous", "id as page", "not a first page", "newer", "before the lists", "unread",
                "no index", "agrees")
_WHAT = {"tribunal": "the tribunal", "year": "the year", "name": "the name"}
_SHORT = {"ambiguous": "two decisions at this address", "id as page": "an ID number, not a page",
          "not a first page": "not a first page", "newer": "newer than the index", "before the lists":
          "before EOIR's lists", "unread": "volume not read", "no index": "no index"}


def _n(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def scan(docs, packs, keymap=None, index=None):
    """`run.scan_matter`'s decisions pass. `docs`: its [(tier, file, body, mtime)]. -> {"index": {built, volumes,
    decisions, first} | None, "cites": [cite_check's records + tier, file, on_disk]}. `on_disk`: a file in the
    sources IS that decision (`KeyMap.resolve`: its name, its caption or «Cite as» head - K104); for «an ID number,
    not a page» the decision the ID names is asked. None when no keymap was given."""
    from .extract import _page                                # one rendered view per draft (K104d)
    idx = index if index is not None else load()
    cites = []
    for d in docs:
        for rec in cite_check(_page(d[2] or "")[0], packs, idx):
            rec["tier"], rec["file"] = d[0], d[1]
            key, r = rec["key"], rec.get("eoir")
            if rec["status"] == "id as page" and r:
                key = (key[0], str(r["vol"]), str(r["page"]))
            rec["on_disk"] = bool(keymap.resolve(key)) if keymap is not None else None
            cites.append(rec)
    info = None
    if idx is not None:
        info = {"built": idx.built, "volumes": vol_ranges(idx.volumes), "decisions": len(idx.rows),
                "first": min(idx.volumes) if idx.volumes else 0}
    return {"index": info, "cites": cites}


def groups(dec):
    """The citations, one group per decision AS CITED (address, status, what differs, the draft's «(…)» and name),
    each with the drafts it stands in and how often - in STATUS_ORDER, then by address."""
    out = {}
    for c in (dec or {}).get("cites") or []:
        k = (c["vol"], c["page"], c["status"], tuple(c["why"]), _fold(c["inner"]), _fold(c["name"]))
        g = out.get(k)
        if g is None:
            g = out[k] = dict(c, places={})
        g["places"][(c["tier"], c["file"])] = g["places"].get((c["tier"], c["file"]), 0) + 1
    rank = {s: i for i, s in enumerate(STATUS_ORDER)}
    return sorted(out.values(), key=lambda g: (rank.get(g["status"], 99), g["vol"], g["page"], g["cite"]))


def _places(g):
    return "; ".join("%s %s%s" % (t, f, " ×%d" % n if n > 1 else "") for (t, f), n in sorted(g["places"].items()))


def say(g, info):
    """What EOIR's list says about one group's citation - one sentence."""
    s, r, nb = g["status"], g.get("eoir"), g.get("neighbour")
    addr = "%d I&N Dec. %d" % (g["vol"], g["page"])
    if s == "agrees":
        return "agrees with EOIR's list: «%s»" % caption(r)
    if s == "differs":
        what = [_WHAT[w] for w in g["why"]]
        return "%s %s from EOIR's list: «%s»" % (" and ".join(what), "differs" if len(what) == 1 else "differ",
                                                 caption(r))
    if s == "ambiguous":
        cands = g.get("candidates") or []
        return ("EOIR's list has %d decisions at %s - %s; this tool does not pick one"
                % (len(cands), addr, "; ".join("«%s»" % caption(x) for x in cands)))
    if s == "id as page":
        return ("%d is EOIR's ID number of «%s», not a page - its address is %d I&N Dec. %d"
                % (g["page"], caption(r), r["vol"], r["page"]))
    if s == "not a first page":
        return ("no decision starts at %s in EOIR's list%s - a pincite or a wrong page in the first page's place"
                % (addr, "; the one that starts before it: «%s»" % caption(nb) if nb else ""))
    if s == "newer":
        return ("after the last decision this index lists (built %s) - not checked; EOIR may have published it since"
                % (info or {}).get("built", "?"))
    if s == "before the lists":
        return ("volume %d is before EOIR's online lists (they start at volume %d) - not checked"
                % (g["vol"], (info or {}).get("first") or 0))
    if s == "unread":
        return "volume %d's list was not read when this index was built - not checked" % g["vol"]
    return "the decision index is missing from this install - not checked"


def _extra(g):
    """EOIR's other list's reading and EOIR's own note, verbatim, when the row carries them."""
    r = g.get("eoir") or {}
    out = []
    if r.get("other"):
        out.append("EOIR's other list: «%s»" % r["other"])
    if r.get("note"):
        out.append("EOIR's note: «%s»" % r["note"].strip(" ,;"))
    return out


# Measured 2026-12-02 on 31 of EOIR's PDFs (one or two per volume): volumes 8-22 print their own citation nowhere in
# the text (0 of 23); 23-30 print «Cite as V I&N Dec. P» on every page (8 of 8). `check` knows a decision's file by
# its name or that running head (K104), so a downloaded «Pg59.pdf» of volume 8 stayed «not in your sources» after
# fetch + intake - found by running the suggested commands end to end. A name carrying the citation: 31 of 31 known.
NO_RUNNING_HEAD = 22


def rename_for(r):
    """The file name that makes a downloaded decision known to `check` - only where EOIR's PDF does not name itself."""
    return "%d-I-N-Dec-%d.pdf" % (r["vol"], r["page"]) if r and r["vol"] <= NO_RUNNING_HEAD else ""


def _rename_hint(r):
    return ("rename the download in .krokai/inbox to «%s» before `krokai intake` (EOIR's PDFs of volumes 8-%d do not "
            "print their own citation)" % (rename_for(r), NO_RUNNING_HEAD)) if rename_for(r) else ""


def _fetch(g):
    """The download command for a decision EOIR lists ONCE at this address that no file in the sources is."""
    r = g.get("eoir")
    if g.get("on_disk") is not False or not r or g["status"] in ("ambiguous", "not a first page") or not r.get("pdf"):
        return ""
    return 'krokai fetch "%s"' % pdf_url(r)


def print_block(dec, printer=print, limit=20):
    gs = groups(dec)
    if not gs:
        return
    info = dec.get("index")
    cites = dec["cites"]
    printer("\nDecisions cited (I&N Dec.) - %s of %s, against EOIR's published lists%s; never in the exit code:"
            % (_n(len(cites), "citation"), _n(len({(c["vol"], c["page"]) for c in cites}), "decision"),
               " (index built %s, volumes %s)" % (info["built"], info["volumes"]) if info else ""))
    if info is None:
        printer("  🟡 the decision index is missing from this install - none of them was checked (reinstall krokai)")
        return
    bad = [g for g in gs if g["status"] != "agrees"]
    for g in bad[:limit]:
        printer("  %s %d I&N Dec. %d: %s" % ("🔴" if g["status"] == "differs" else "🟡", g["vol"], g["page"],
                                            say(g, info)))
        printer("       the draft: «%s» - %s" % (g["cite"][:160], _places(g)))
        for x in _extra(g):
            printer("       %s" % x)
        if _fetch(g):
            printer("       not in your sources - EOIR's PDF: %s" % _fetch(g))
            if _rename_hint(g.get("eoir")):
                printer("       then %s" % _rename_hint(g.get("eoir")))
    if len(bad) > limit:
        printer("  ... and %d more (REPORT.md)" % (len(bad) - limit))
    good = [g for g in gs if g["status"] == "agrees"]
    if good:
        printer("  ✓ %s agree%s with EOIR's lists" % (_n(sum(sum(g["places"].values()) for g in good), "citation"),
                                                     "s" if sum(sum(g["places"].values()) for g in good) == 1 else ""))
        miss = sorted({(g["vol"], g["page"]): (_fetch(g), _rename_hint(g.get("eoir"))) for g in good if _fetch(g)}.items())
        for (v, p), (cmd, hint) in miss[:limit]:
            printer("     not in your sources: %d I&N Dec. %d - EOIR's PDF: %s%s" % (v, p, cmd, "; then " + hint if hint else ""))


def _cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def report_md(dec):
    gs = groups(dec)
    if not gs:
        return []
    info = dec.get("index")
    md = ["## Decisions cited (I&N Dec.) - against EOIR's published lists", ""]
    if info is None:
        return md + ["The decision index is missing from this install, so none of the %s below was checked against "
                     "EOIR's lists (reinstall krokai)." % _n(len(dec["cites"]), "citation"), ""] + \
            ["* %s - %s" % (_cell(g["cite"]), _cell(_places(g))) for g in gs] + [""]
    md += ["EOIR lists every precedent it publishes - one page per volume and its DHS/AAO/INS page. This index was read "
           "from those pages (built %s, volumes %s, %s; the data file names each page and its sha256). Each citation "
           "is looked up by volume and FIRST page, then compared: the tribunal (by family - the Board, the AAO, the "
           "Attorney General, the legacy INS officers), the year, the name. These lines never change the exit code: "
           "EOIR's lists disagree with EOIR's own headnotes in about 1 %% of citations. Where EOIR's two lists "
           "disagree with each other, a citation that follows either is not called wrong. Absence is not evidence: "
           "a decision newer than this index, a volume before EOIR's online lists and an unread volume are named "
           "so, never «does not exist». EOIR's notes («Overruled by …», «vacated») are copied as EOIR prints them; "
           "a decision without one is not thereby good law."
           % (info["built"], info["volumes"], _n(info["decisions"], "decision")), "",
           "| | the draft cites | EOIR's list | where | a file in your sources |", "|---|---|---|---|---|"]
    for g in gs:
        s, r = g["status"], g.get("eoir")
        if s == "differs":
            label = "🔴 " + " and ".join(_WHAT[w] for w in g["why"]) + (" differs" if len(g["why"]) == 1 else " differ")
        elif s == "agrees":
            label = "✓ agrees"
        else:
            label = "🟡 " + _SHORT.get(s, s)
        if s in ("differs", "agrees", "id as page") and r:
            eo = "«%s»" % caption(r) + (" · [PDF](%s)" % pdf_url(r) if r.get("pdf") else "")
            if s == "id as page":
                eo = say(g, info)
        else:
            eo = say(g, info)
        eo = " · ".join([eo] + _extra(g))
        disk = {True: "yes", None: "-"}.get(g.get("on_disk"), "no")
        if _fetch(g):
            disk = "no - `%s`" % _fetch(g) + ("; then " + _rename_hint(r) if _rename_hint(r) else "")
        md.append("| %s | %s | %s | %s | %s |" % (label, _cell(g["cite"][:200]), _cell(eo), _cell(_places(g)), _cell(disk)))
    return md + [""]


def suggestion(vol, page, index=None):
    """`suggest`'s `indec` builder: (url, note, caveat) for EOIR's own PDF of the ONE decision the index lists at this
    address - None when there is no index, two decisions there, no decision starting there, or a volume / page the
    index does not cover. A URL is never built from the address: EOIR's PDF names follow the volume, not the address
    («vol08/Pg59.pdf» in volume 8, the decision's ID in volume 25), and a guessed one is the fabrication shape `fetch`
    exists to keep out. No «old volumes are scans» caveat: 31 of 31
    EOIR PDFs probed on 2026-12-02 (volumes 8-30, 1958-2026, the 1970 one K061 had read as 0 characters included)
    carry a text layer - an OCR layer on the scanned ones, which `quote` / `check` already mark (K024)."""
    idx = index if index is not None else load()
    if idx is None:
        return None
    status, rows, _nb = idx.lookup(vol, page)
    if status not in ("listed", "id as page") or len(rows) != 1 or not rows[0].get("pdf"):
        return None
    r = rows[0]
    note = ("EOIR's own PDF of «%s» (EOIR's decision list, read %s); after the download: %s`krokai intake --address "
            "\"%d I&N Dec. %d\"`" % (caption(r), idx.built, (_rename_hint(r) + ", then ") if rename_for(r) else "",
                                     r["vol"], r["page"]))
    return pdf_url(r), note, "intake"
