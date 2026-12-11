# -*- coding: utf-8 -*-
"""`krokai facts import <table>` (K119b) - an outside extractor's table of facts, each row located in its exhibit and
SLICED by krokai before anything reaches the fact bank.

THE PROBLEM (K119 part 1, measured 2026-12-11 on a synthetic matter of 19 exhibits)
---------------------------------------------------------------------------------
An extractor - a notebook tool's report exported to a spreadsheet, a chat model's table, a JSON list - turns a pile of
exhibits into rows: a fact, the words quoted for it, the file, the page. Until now each fact reached the bank only
through a hand-typed `facts add`. Measured on a real export of such a tool: ONE sheet whose column headers were the
user's own request words, file names as uploaded, PDF pages; 26 of 28 quotations stood verbatim on the cited page and
krokai sliced them from its own copy; 2 quoted a scanned page krokai cannot read. A second extractor, graded against
a design frozen before its rows were read: 39 of 42 sliced, 2 not compared, 1 where the EXTRACTOR read the page image
right and krokai's OCR copy is wrong. What no single «found» shows - and what this command therefore prints beside
the rows: a year an OCR engine misread, kept with confidence (the OCR label); a value merged in from the NEXT sentence
(the fact's own values against its slice); a conflicting date that no row quotes at all (the omission list - the only
view that showed it). Pairing «one event, two values» by shared words found 0 real pairs of 7: not built.

So, per row: the source cell names an exhibit (its file name, as `facts add` reads names, else an id in text); the
quotation is asked of that exhibit's own file(s) (`verify.check`, the most favourable file, as `check` asks an
exhibit); only words held CLEAN are sliced - by `bank add`'s slicer, from the exhibit's own text, between anchors cut
from the exhibit's own words that never overlap - and the slice's letters must equal the quotation's. The row's words
never enter the bank (AGENTS: «slice, never type»), and neither does its fact: that is the extractor's prose. A row
whose words differ, stand in another exhibit, are not found, or could not be compared (no file, no text layer, a
picture page) is named and not imported. Dry run by default; `--apply` writes only the rows krokai sliced, re-reads
each, and never writes one twice. Stdlib only: krokai's core has no dependencies, so the .xlsx reader is zip + XML.

THE UNDATED LIST (K297, K297b - 2026-12-11). The dated list never named what a drafter most often restates as fact: a
recommendation letter's opinion («In my opinion, Dr. X's method is among the most significant advances ...») carries no
date, and most extractor runs of a benchmark left it out without a trace. Listing every undated sentence drowns it - a
long letter holds dozens. Views frozen before any grade, graded on a synthetic matter and on real exhibits: the
undated sentences that name the beneficiary or say he / she showed every such miss at about one line per long
exhibit; widened by the ones in the first person or with an opinion marker, the view still passed on a held-out real
package and holds the opinions about the person's WORK that name no one. The name comes from casefile.json
«beneficiary»; without it the undated sentences are counted, not listed. Both lists cut sentences with the draft
check's splitter (`facts.split_sentences`): the first build cut after «Dr.» and printed an opinion apart from its holder.
"""
from __future__ import annotations

import collections
import csv
import io
import json
import os
import re
import unicodedata

from .facts import (NAME, SliceIndex, _ABBR, _rel, _sha, add_command, bank_body, entry_block, exhibit_id,
                    layer_of, missing, read_bank, sentence_tokens, split_sentences, FACT_HEADER)

ROLES = ("quote", "source", "page", "fact")
# A column is found by the words of its header - the measured export's headers were the user's own request words
# («Exact quote (copied word for word from the source)», «Source file name», «Page number in that file»). The role is
# the LAST keyword of the header's head phrase (before its first preposition, parentheses removed): «Page number in
# that file» is a page, «Source quote» a quotation, «Fact source» a source.
_KEYS = (
    ("quote", ("quote", "quotation", "excerpt", "verbatim", "passage", "snippet", "exact words", "exact text",
               "цитат", "дословн", "выдержк", "фрагмент")),
    ("source", ("source", "exhibit", "file", "document", "attachment", "источник", "файл", "документ", "экспонат",
                "приложени")),
    ("page", ("page", "pg", "pp", "p.", "страниц", "стр")),
    ("fact", ("fact", "claim", "statement", "assertion", "finding", "факт", "утвержд")),
)
_SHORT = {"pg", "pp", "p.", "стр"}
_KEY_RES = [(role, re.compile(r"(?<!\w)" + re.escape(w) + (r"(?!\w)" if w in _SHORT else ""), re.I))
            for role, words in _KEYS for w in words]
_PREP_RE = re.compile(r"\s(?:in|of|from|for|on|at|to|with|within|by|в|во|из|на|по|для|от)\s", re.I)
_PAREN_RE = re.compile(r"\([^)]*\)|\[[^\]]*\]")
_PAGE_RE = re.compile(r"(\d+)(?:\s*[-–]\s*(\d+))?")
_XML_CAP = 64 * 1024 * 1024
_X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"
OMIT_CAP = 5

# the outcome of a row
NEW, ALREADY, REPEAT = "new", "already in the bank", "repeated"
DIFFER, ELSEWHERE, NOTFOUND, PIECES, NOTCUT = ("the words differ", "in another exhibit", "not found", "in pieces",
                                               "not cut")
PICTURE, NOTEXT, NOFILE, NOID, NOQUOTE = ("a picture page", "no text layer", "no file", "no exhibit named",
                                          "no quotation")
IMPORTED = (NEW, ALREADY, REPEAT)
NOT_COMPARED = (PICTURE, NOTEXT, NOFILE)


class TableError(Exception):
    """A table krokai cannot read as rows - said once, before any row is read."""


# ----------------------------------------------------------------------------------------------- the readers
def _bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def _cell(v):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return "; ".join(_cell(x) for x in v)
    return str(v)


def _csv(path, delim=None):
    try:
        text = _bytes(path).decode("utf-8-sig")
    except UnicodeDecodeError:
        raise TableError("%s is not UTF-8 text. Excel's plain «CSV» is written in the Windows code page: save it as "
                         "«CSV UTF-8», or give krokai the .xlsx itself (Google Sheets: File > Download > .csv or "
                         ".xlsx)" % os.path.basename(path))
    if delim is None:
        if path.lower().endswith((".tsv", ".tab")):
            delim = "\t"
        else:
            head = text.split("\n", 1)[0]
            delim = max((",", ";", "\t"), key=lambda d: (head.count(d), d == ","))
    rows = [("row %d" % (k + 1), r) for k, r in enumerate(csv.reader(io.StringIO(text, newline=""), delimiter=delim))]
    rows = [(lab, r) for lab, r in rows if any(c.strip() for c in r)]
    if not rows:
        raise TableError("%s holds no rows" % os.path.basename(path))
    how = "TSV" if delim == "\t" else "CSV, separator «%s»" % delim
    return [(rows[0][1], rows[1:], how)]


def _json(path):
    try:
        data = json.loads(_bytes(path).decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise TableError("%s is not JSON krokai can read (%s)" % (os.path.basename(path), exc))
    how = "JSON list"
    if isinstance(data, dict):
        lists = [(k, v) for k, v in data.items() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v)]
        if len(lists) != 1:
            raise TableError("%s: a JSON list of objects, or an object holding exactly ONE such list, is a table - "
                             "this object holds %d" % (os.path.basename(path), len(lists)))
        how, data = "JSON list «%s»" % lists[0][0], lists[0][1]
    if not isinstance(data, list) or not data or not all(isinstance(x, dict) for x in data):
        raise TableError("%s: a JSON table is a list of objects, one per row" % os.path.basename(path))
    heads = []
    for x in data:
        for k in x:
            if k not in heads:
                heads.append(k)
    return [(heads, [("item %d" % (i + 1), [_cell(x.get(h)) for h in heads]) for i, x in enumerate(data)], how)]


_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")


def _md_cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [re.sub(r"(?i)<br\s*/?>", " ", c.replace("\\|", "|")).strip() for c in re.split(r"(?<!\\)\|", s)]


def _markdown(path):
    try:
        lines = _bytes(path).decode("utf-8-sig").split("\n")
    except UnicodeDecodeError:
        raise TableError("%s is not UTF-8 text" % os.path.basename(path))
    tables, k = [], 0
    while k < len(lines) - 1:
        nxt = lines[k + 1]
        if "|" in lines[k] and _SEP_RE.match(nxt) and ("|" in nxt or lines[k].strip().startswith("|")):
            body, m = [], k + 2
            while m < len(lines) and "|" in lines[m] and lines[m].strip():
                body.append(("line %d" % (m + 1), _md_cells(lines[m])))
                m += 1
            tables.append((_md_cells(lines[k]), body, "markdown table at line %d" % (k + 1)))
            k = m
        else:
            k += 1
    if not tables:
        raise TableError("%s holds no markdown table (a header row, a |---| row, then the rows)"
                         % os.path.basename(path))
    return tables


def _col(ref):
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + ord(ch.upper()) - 64
    return n - 1


def _num(v):
    try:
        f = float(v)
    except ValueError:
        return v
    return str(int(f)) if f.is_integer() else v


def _xlsx(path, sheet=None):
    import zipfile
    import xml.etree.ElementTree as ET
    base = os.path.basename(path)
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as exc:
        raise TableError("%s is not an .xlsx workbook krokai can open (%s)" % (base, exc))
    with z:
        names = set(z.namelist())

        def xml(name):
            if name not in names:
                raise TableError("%s: the workbook has no %s" % (base, name))
            if z.getinfo(name).file_size > _XML_CAP:
                raise TableError("%s: %s is larger than krokai reads (%d MB)" % (base, name, _XML_CAP >> 20))
            return ET.fromstring(z.read(name))
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in xml("xl/sharedStrings.xml").findall(_X + "si"):
                t = si.find(_X + "t")
                shared.append((t.text or "") if t is not None else
                              "".join(x.text or "" for x in si.findall(_X + "r/" + _X + "t")))
        rels = {r.get("Id"): r.get("Target") or "" for r in xml("xl/_rels/workbook.xml.rels").findall(_PR + "Relationship")}
        sheets = []
        for s in xml("xl/workbook.xml").iter(_X + "sheet"):
            tgt = rels.get(s.get(_R + "id"), "")
            sheets.append((s.get("name") or "?", tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt))
        if not sheets:
            raise TableError("%s: the workbook lists no sheet" % base)
        k = 0
        if sheet:
            labels = [n for n, _t in sheets]
            if str(sheet).isdigit() and 1 <= int(sheet) <= len(sheets):
                k = int(sheet) - 1
            elif sheet in labels:
                k = labels.index(sheet)
            else:
                raise TableError("%s has no sheet «%s» - its sheets: %s" % (base, sheet, ", ".join(labels)))
        grid, nrow = [], 0
        for row in xml(sheets[k][1]).iter(_X + "row"):
            nrow = int(row.get("r") or nrow + 1)
            cells, ncol = {}, -1
            for c in row.findall(_X + "c"):
                ncol = _col(c.get("r")) if c.get("r") else ncol + 1
                t = c.get("t")
                if t == "inlineStr":
                    v = "".join(x.text or "" for x in c.iter(_X + "t"))
                else:
                    ve = c.find(_X + "v")
                    v = ve.text if ve is not None and ve.text is not None else ""
                    if t == "s":
                        v = shared[int(v)] if v.isdigit() and int(v) < len(shared) else ""
                    elif t == "b":
                        v = "TRUE" if v == "1" else "FALSE"
                    elif t in (None, "n") and v:
                        v = _num(v)
                cells[ncol] = v
            if any(str(v).strip() for v in cells.values()):
                grid.append(("row %d" % nrow, [cells.get(i, "") for i in range(max(cells) + 1)]))
    if not grid:
        raise TableError("%s: sheet «%s» holds no rows" % (base, sheets[k][0]))
    how = "sheet «%s» (%d of %d%s)" % (sheets[k][0], k + 1, len(sheets),
                                       " - --sheet picks another" if len(sheets) > 1 else "")
    return [(grid[0][1], grid[1:], how)]


def read_table(path, sheet=None):
    """[(headers, [(label, cells)], how)] - one table, or every markdown table of a file."""
    if not os.path.isfile(path):
        raise TableError("no file %s" % path)
    low = path.lower()
    if low.endswith((".xlsx", ".xlsm")):
        return _xlsx(path, sheet)
    if low.endswith((".xls", ".ods", ".numbers")):
        raise TableError("%s: save the sheet as .xlsx or «CSV UTF-8» - krokai reads .csv, .tsv, .xlsx, .json and "
                         "markdown tables" % os.path.basename(path))
    if low.endswith(".json"):
        return _json(path)
    if low.endswith((".csv", ".tsv", ".tab")):
        return _csv(path)
    if low.endswith((".md", ".markdown", ".txt")):
        return _markdown(path)
    head = _bytes(path)[:4096].lstrip(b"\xef\xbb\xbf \t\r\n")
    if head[:1] in (b"[", b"{"):
        return _json(path)
    try:
        return _markdown(path)
    except TableError:
        return _csv(path)


# ------------------------------------------------------------------------------------------------ the columns
def role_of(header):
    """The role a header's words name («quote», «source», «page», «fact») or None."""
    h = _PAREN_RE.sub(" ", header or "")
    head = _PREP_RE.split(" %s " % h, 1)[0]
    for text, pick in ((head, max), (h, min), (header or "", min)):
        hits = [(m.start(), role) for role, rx in _KEY_RES for m in rx.finditer(text)]
        if hits:
            return pick(hits)[1]
    return None


def map_columns(headers, flags=None, need_source=True):
    """{role: column index}: a flag (a header's text or a 1-based number) first, then the header words. A role two
    columns claim, or no quotation column, stops the import - a guessed column banks the wrong words."""
    flags = flags or {}
    heads = [str(h or "").strip() for h in headers]
    low = [h.lower() for h in heads]
    out = {}
    for role in ROLES:
        f = (flags.get(role) or "").strip()
        if not f:
            continue
        if f.isdigit() and 1 <= int(f) <= len(heads):
            out[role] = int(f) - 1
        elif f.lower() in low:
            out[role] = low.index(f.lower())
        else:
            raise TableError("--%s-col «%s» is no column of the table - its headers: %s"
                             % (role, f, ", ".join("«%s»" % h for h in heads)))
    claims = collections.defaultdict(list)
    for i, h in enumerate(heads):
        r = role_of(h)
        if r and r not in out and i not in out.values():
            claims[r].append(i)
    for r, ix in claims.items():
        if len(ix) > 1:
            raise TableError("%d columns read as the %s - %s: name one with --%s-col"
                             % (len(ix), r, ", ".join("«%s»" % heads[i] for i in ix), r))
        out[r] = ix[0]
    if "quote" not in out:
        raise TableError("no column holds the quotation (a header with quote / excerpt / verbatim / passage) - its "
                         "headers: %s; name it with --quote-col" % ", ".join("«%s»" % h for h in heads))
    if need_source and "source" not in out:
        raise TableError("no column names the exhibit (source / exhibit / file / document) - its headers: %s; name "
                         "it with --source-col, or give every row one exhibit with --exhibit"
                         % ", ".join("«%s»" % h for h in heads))
    return out


def records(rows, cols, exhibit=None):
    out = []
    for label, cells in rows:
        def get(role):
            k = cols.get(role)
            return _cell(cells[k]).strip() if k is not None and k < len(cells) else ""
        if not any(_cell(c).strip() for c in cells):
            continue
        out.append({"label": label, "fact": get("fact"), "quote": get("quote"),
                    "source": exhibit or get("source"), "page": get("page")})
    return out


def pages_of_cell(s):
    """The page(s) a cell names - its first number or range: «1», «p. 2», «pp. 3-4», «Page 2 of 5» -> 2."""
    m = _PAGE_RE.search(s or "")
    if not m:
        return set()
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else a
    return set(range(a, b + 1)) if a <= b <= a + 50 else {a}


# ------------------------------------------------------------------------------------------------ the slice
def cut(text, i, j):
    """Anchors for the span text[i:j] - (nfrom, nto, to_nth) or (None, why). Cut from the exhibit's OWN words at the
    span (the quotation's punctuation may differ from them): the opening grown until it stands once in the file, the
    closing words never overlapping it (K119 part 1: anchors of six words each overlapped on every quotation under
    twelve words and `_slice`, which seeks the closing words AFTER the opening ones, refused 9 of 26 honest rows), each
    at most the 60 characters an entry's command keeps; `bank add`'s slicer must then return exactly this span."""
    from .bank_add import _find_all, _norm_anchor, _slice
    words = text[i:j].split()
    n = len(words)
    if n < 2:
        return None, "the quotation is a single word - a fact is sliced from the sentence it stands in"
    nfrom = None
    for k in range(min(3, n - 1), n):
        cand = _norm_anchor(" ".join(words[:k]))
        if len(cand) > 60:
            break
        if text.startswith(cand, i) and len(_find_all(text, cand)) == 1:
            nfrom = cand
            break
    if nfrom is None:
        return None, ("no opening of at most 60 characters stands only once in the file - slice it with `facts add`, "
                      "starting a few words earlier")
    best = None
    for t in range(min(3, n - k), n - k + 1):
        nto = _norm_anchor(" ".join(words[-t:]))
        if len(nto) > 60:
            break
        if not text.startswith(nto, j - len(nto)):
            continue
        frm = i + len(nfrom)
        ends = [frm + e + len(nto) for e in _find_all(text[frm:], nto)]
        if j in ends:
            best = (nto, None if len(ends) == 1 else ends.index(j) + 1)
            if best[1] in (None, 1):
                break
    if best is None:
        return None, "no closing words of at most 60 characters end the quotation where it ends in the file"
    nto, nth = best
    said = []
    span, _rc = _slice(text, nfrom, nto, nth, said.append)
    if span != (i, j):
        return None, "bank add's slicer cut another span (%s)" % (said[0] if said else span)
    return (nfrom, nto, nth), ""


# ------------------------------------------------------------------------------- the undated omission list (K297b)
# A sentence no row covers that carries no date, amount or number is listed when it names the beneficiary
# (casefile.json «beneficiary»), says he / she, speaks in the first person or gives an opinion - the view K297b froze
# and graded on a synthetic matter and on a held-out real package. The first-person and opinion tests are K297's and
# K120's, verbatim.
_PRONOUN_RE = re.compile(r"\b(?:he|him|his|she|her|hers)\b", re.I)
_FP_WORDS_RE = re.compile(r"\b(?:[Mm]y|[Mm]e|[Mm]ine|[Mm]yself)\b")
_FP_I_RE = re.compile(r"(?<![A-Za-z])I(?![-.\w])")
# «Part I», «World War I», «Exhibit I», «Form I» - a Roman one, not the writer
_FP_BEFORE_RE = re.compile(r"(?:Part|Title|Volume|Vol|Chapter|Schedule|Phase|Type|Class|Level|Grade|Section|Article"
                           r"|Appendix|Annex|Tier|Stage|War|Form|Exhibit|No)\.?\s+$")
_OPINION_RE = re.compile(
    r"\b(?:in\s+my\s+(?:professional\s+|personal\s+|expert\s+|considered\s+)?(?:opinion|view|judge?ment|assessment"
    r"|estimation)|i\s+(?:strongly\s+|firmly\s+|sincerely\s+|truly\s+|honestly\s+|do\s+)?(?:believe|think|feel|consider"
    r"|trust|expect|anticipate|suppose|hope)|i\s+am\s+(?:fully\s+|absolutely\s+|very\s+)?(?:confident|convinced|certain"
    r"|sure|positive)|it\s+is\s+my\s+(?:opinion|belief|view|conviction|assessment)|i\s+have\s+no\s+doubt|from\s+my\s+"
    r"(?:perspective|point\s+of\s+view)|to\s+my\s+(?:knowledge|mind)|personally)\b")
# a word of a configured name that names no one: a title, a suffix, a degree
_NOT_A_NAME = _ABBR | frozenset("phd md dds esq jd llm mba ii iii iv".split())


def beneficiary_names(cfg):
    """casefile.json «beneficiary»: the person the petition is about, a string or a list of spellings."""
    v = cfg.get("beneficiary")
    v = [v] if isinstance(v, str) else (v if isinstance(v, (list, tuple)) else [])
    return [x.strip() for x in v if isinstance(x, str) and x.strip()]


def name_re(names):
    """Whole words of the names, any case, two letters or more - never a title or an initial: «Dr. Ada Testperson»
    matches «Ada» and «Testperson», not every «Dr.» of an exhibit. None when no word is left."""
    words = {w for n in names for w in re.findall(r"[^\W\d_]+", n) if len(w) >= 2 and w.lower() not in _NOT_A_NAME}
    if not words:
        return None
    return re.compile(r"\b(?:%s)\b" % "|".join(re.escape(w) for w in sorted(words, key=lambda w: (-len(w), w))),
                      re.I)


def _first_person(s):
    if _FP_WORDS_RE.search(s):
        return True
    return any(not _FP_BEFORE_RE.search(s[:m.start()]) for m in _FP_I_RE.finditer(s))


def _opinion(s):
    t = unicodedata.normalize("NFKC", s).replace(chr(0xAD), "")              # K120's norm: soft hyphen out,
    t = re.sub(r"-\s*\n\s*", "", t).replace(chr(0x2019), "'").replace(chr(0x2018), "'").lower()   # straight quotes
    return bool(_OPINION_RE.search(" ".join(t.split())))


def _hard(s):
    return [t for t in sentence_tokens(s) if t["kind"] != NAME]


def _short(s, n=160):
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n - 1] + "…"


# ------------------------------------------------------------------------------------------------ the run
def run_import(a, printer=print):
    from .bank_add import _write_atomic
    from .config import load
    from .corpus import Corpus
    from .exhibit_check import DEFAULT_SERIES, name_id, scan_exhibit_dir
    from .exhibit_quote import best, exhibit_files
    from .readers import OCR_CHECK, OCR_HOW
    from .verdicts import CLEAN
    from .verify import _alnum_span, _occurrences, alnum, check, not_own_words, page_of
    from .normalize import normalise, prepare_quote

    cfg = load(a.dir)
    flag_ex = None
    if a.exhibit:
        flag_ex = exhibit_id(a.exhibit)
        if not flag_ex:
            printer("🔴 --exhibit «%s» is not an exhibit id krokai reads (a series letter and a number: K-4, D-19a)."
                    % a.exhibit)
            return 2
    try:
        tables = read_table(a.table, a.sheet)
    except TableError as exc:
        printer("🔴 %s" % exc)
        return 2
    flags = {"quote": a.quote_col, "source": a.source_col, "page": a.page_col, "fact": a.fact_col}
    recs, last_map = [], None
    printer("facts import: %s" % a.table)
    for headers, rows, how in tables:
        try:
            cols = map_columns(headers, flags, need_source=not flag_ex)
        except TableError as exc:
            if len(tables) > 1:
                printer("   %s: not read - %s" % (how, exc))
                continue
            printer("🔴 %s" % exc)
            return 2
        got = records(rows, cols, flag_ex)
        mp = " · ".join("%s = «%s»" % (r, headers[cols[r]]) for r in ROLES if r in cols)
        if flag_ex:
            mp += " · source = --exhibit %s (every row)" % flag_ex
        rest = [str(h) for i, h in enumerate(headers) if i not in cols.values() and str(h).strip()]
        printer("   %s: %d row(s)" % (how, len(got)))
        if mp != last_map:
            printer("   columns: %s%s" % (mp, "; not read: %s" % ", ".join("«%s»" % h for h in rest) if rest else ""))
            if "fact" not in cols:
                printer("   🟡 no fact column - the rows' own claims are not held to their slices")
            last_map = mp
        recs += got
    if not recs:
        printer("🔴 no row to import.")
        return 2
    folders = [d for d in (cfg["exhibits"] or ()) if os.path.isdir(cfg.abs(d))]
    if not folders:
        printer("🔴 no exhibit folder on disk (casefile.json «exhibits»: %s) - the rows cannot be located."
                % (", ".join(cfg["exhibits"] or ()) or "-"))
        return 3
    by_name, every = {}, collections.OrderedDict()
    for d in folders:
        for dirpath, _dn, fns in os.walk(cfg.abs(d)):
            for fn in fns:
                key = fn.lower()
                by_name[key] = None if key in by_name else os.path.join(dirpath, fn)
        got, _probs = scan_exhibit_dir(cfg.abs(d), series=list(DEFAULT_SERIES))
        for e in got:
            every.setdefault(e, True)
    for r in recs:
        s = r["source"]
        base = os.path.basename(s.replace("\\", "/"))
        r["file"] = by_name.get(base.lower())
        g = name_id(base, None)
        r["eid"] = g[0] if g else (exhibit_id(s) or "")
    files = exhibit_files(cfg, sorted({r["eid"] for r in recs if r["eid"]} | set(every)))
    paths = sorted({p for ps in files.values() for p in ps} | {r["file"] for r in recs if r["file"]})
    corp = Corpus([], files=paths, derived_re=None, cache_dir=cfg.cache, quiet=True) if paths else None
    indexed = set(corp.paths) if corp is not None else set()
    id_of = {p: e for e, ps in files.items() for p in ps}
    nr = {d["path"]: d for d in (corp.not_read() if corp is not None and hasattr(corp, "not_read") else ())}
    groups = {}

    def distinct(eid):
        if eid not in groups:
            groups[eid] = len({_sha(p) for p in files.get(eid) or ()})
        return groups[eid]

    def flagged(p):
        pic = corp.picture_pages(p) or {}
        return {n for n, _w in pic.get("flagged") or ()}

    idx_memo = {}

    def holds_in(eid, tok):
        if eid not in idx_memo:
            idx_memo[eid] = SliceIndex([corp.text_of(p) for p in files.get(eid) or () if p in indexed])
        return idx_memo[eid].holds(tok)

    bank_path = cfg.abs(cfg["fact_bank"])
    bank = read_bank(bank_path) or {}
    banked = {(e.get("exhibit"), e.get("slice")): i for i, e in sorted(bank.items())}
    nxt = max([int(i[2:]) for i in bank] or [0]) + 1
    spans = collections.defaultdict(list)
    planned, names_off, values_off = {}, 0, 0
    for r in recs:
        r["notes"], q = [], r["quote"]
        cited = pages_of_cell(r["page"])
        if not q:
            r["kind"] = NOQUOTE
            continue
        if not r["eid"]:
            r["kind"] = NOID
            continue
        fs = [r["file"]] if r["file"] else list(files.get(r["eid"]) or ())
        if not fs:
            r["kind"] = NOFILE
            continue
        rd = [p for p in fs if p in indexed]
        if not rd:
            p = fs[0]
            r["kind"], r["path"] = NOTEXT, p
            r["why"] = (nr[p].get("why") if p in nr else (corp.stub_why.get(p) if corp is not None else "")) or ""
            continue
        answers = []
        for p in rd:
            v, _w, d = check(q, corp.only([p]))
            answers.append((v, p, d or ""))
        v, p, d = best(answers)
        r.update(verdict=v, path=p, detail=d)
        ocr, pics = corp.ocr_layer(p), flagged(p)
        if v in CLEAN and v != "ASSEMBLED":
            if len(_occurrences(q, p, corp)) > 1:
                r["kind"] = NOTCUT
                r["why"] = ("the quoted words stand %d times in the file - slice it with `facts add`, the opening "
                            "words taken from before the repeat" % len(_occurrences(q, p, corp)))
                continue
            hit = _alnum_span(normalise(prepare_quote(q)), p, corp)
            if not hit:
                r["kind"], r["why"] = NOTCUT, "its letters were not found in one piece"
                continue
            text, i, j = hit[2], hit[0], hit[1]
            # the located span ends at its last letter or digit: the quotation's own closing marks («.», «;») come
            # with it where the exhibit prints them too - never a quotation mark or a bracket, which an anchor drops
            tail = re.search(r"[.!?;:,]*$", re.sub(r"[\"'”’)\]\s]+$", "", q)).group(0)
            while j < len(text) and tail and text[j] == tail[0]:
                j, tail = j + 1, tail[1:]
            got, why = cut(text, i, j)
            if got is None:
                r["kind"], r["why"] = NOTCUT, why
                continue
            sl = text[i:j]
            if alnum(sl) != alnum(normalise(prepare_quote(q))):
                r["kind"], r["why"] = NOTCUT, "the slice's letters differ from the quotation's"
                continue
            pg = page_of(sl, p, corp)
            pages = {n for x, y in (pg or {}).get("pdf_pages") or () for n in range(x, y + 1)}
            r.update(slice=sl, pages=pages, page_label=pg["label"] if pg else "-",
                     layer=layer_of(corp, p, pages), pdf=bool(pg),
                     cmd=add_command(r["eid"], got[0], got[1], got[2],
                                     _rel(p, cfg.root).replace(os.sep, "/") if distinct(r["eid"]) > 1 else None))
            spans[p].append((i, j))
            key = (r["eid"], sl)
            if key in banked:
                r["kind"], r["fid"] = ALREADY, banked[key]
            elif key in planned:
                r["kind"], r["fid"], r["first"] = REPEAT, planned[key]["fid"], planned[key]["label"]
            else:
                r["kind"], r["fid"] = NEW, "F-%03d" % nxt
                nxt += 1
                planned[key] = r
            if v != "VERIFIED":
                who = not_own_words(v, d, None)
                r["notes"].append("%s%s - the slice keeps the exhibit's own words" % (v, ": " + who["whose"] if who
                                                                                      else ""))
            if r["layer"] != "typeset":
                r["notes"].append(r["layer"])
            if pages & pics:
                r["notes"].append("the slice stands on a page whose words are in a PICTURE: the text layer holds only "
                                  "a label there - the facts in the picture are not in this slice")
            held = [t for t in missing(r["fact"], [sl]) if t["kind"] != NAME] if r["fact"] else []
            names_off += sum(1 for t in missing(r["fact"], [sl]) if t["kind"] == NAME) if r["fact"] else 0
            for t in held:
                values_off += 1
                same = [text[x:y] for x, y in split_sentences(text) if SliceIndex([text[x:y]]).holds(t)]
                if same:
                    r["notes"].append("the fact states «%s» - not in the slice; the same exhibit holds it: «%s» - widen "
                                      "the slice or split the fact" % (t["raw"], _short(same[0], 140)))
                    continue
                other = [e for e in files if e != r["eid"] and holds_in(e, t)]
                r["notes"].append("the fact states «%s» - not in %s%s" % (
                    t["raw"], r["eid"], "; in %s" % ", ".join(other[:6]) if other else ", nor in any exhibit's text"))
            continue
        # not clean in the named exhibit
        caveat = []
        if pics:
            caveat.append("a page of that file is a PICTURE: words in a picture are not in its text")
        if ocr:
            caveat.append("its text is an OCR layer: %s - the copy, not the row, may be what differs" % OCR_CHECK)
        r["caveat"] = caveat
        if v == "ASSEMBLED":
            r["kind"] = PIECES
            continue
        if v == "NOT_FOUND" and cited and cited & pics:
            r["kind"] = PICTURE
            continue
        others = [x for x in sorted(indexed) if x not in fs]
        if others:
            v2, w2, _d2 = check(q, corp.only(others))
            if v2 != "NOT_FOUND" and w2:
                r["elsewhere"] = "%s (%s)" % (id_of.get(w2) or os.path.basename(w2), v2)
        r["kind"] = (ELSEWHERE if v == "NOT_FOUND" and r.get("elsewhere") else NOTFOUND if v == "NOT_FOUND"
                     else DIFFER)

    # ------------------------------------------------------------------------------------- the rows, one line each
    printer("   exhibits: %d id(s) under %s · fact bank %s (%d entr%s)" % (
        len(every), ", ".join(cfg["exhibits"] or ()), _rel(bank_path, cfg.root).replace(os.sep, "/"), len(bank),
        "y" if len(bank) == 1 else "ies"))
    printer("")
    for r in recs:
        head = "%-9s %-6s p.%-4s" % (r["label"], r["eid"] or "?", (r["page"] or "-")[:4])
        k = r["kind"]
        if k in IMPORTED:
            pdfp = "PDF page %s" % (",".join(str(x) for x in sorted(r["pages"])) or "unknown")
            if not r["pdf"]:
                where = "located (a file with no PDF pages)"
            elif r["pages"] and cited_ok(r):
                where = "located on the cited page (%s)" % pdfp
            elif pages_of_cell(r["page"]):
                where = "located on %s - the row says page %s; the entry keeps krokai's page" % (pdfp, r["page"])
            else:
                where = "located (%s; the row names no page)" % pdfp
            tail = ("-> %s" % r["fid"] if k == NEW else "already %s - not written again" % r["fid"] if k == ALREADY
                    else "the same slice as %s (%s) - written once" % (r.get("first"), r["fid"]))
            printer("%s ✓ %s %s" % (head, where, tail))
        elif k == DIFFER:
            printer("%s 🔴 the words DIFFER from %s - %s%s - not imported%s" % (
                head, r["eid"], r["verdict"], ": %s" % _short(r["detail"], 120) if r["detail"] else "",
                "; they stand in %s" % r["elsewhere"] if r.get("elsewhere") else ""))
        elif k == ELSEWHERE:
            printer("%s 🔴 not in %s - the words stand in %s: not imported under %s (cite that exhibit, or fix the "
                    "row)" % (head, r["eid"], r["elsewhere"], r["eid"]))
        elif k == NOTFOUND:
            printer("%s 🔴 not found in %s nor in any other exhibit's text - not imported" % (head, r["eid"]))
        elif k == PIECES:
            printer("%s 🟡 the words stand in %s only in pieces (ASSEMBLED: an ellipsis) - not imported: a slice would "
                    "hold the words the ellipsis leaves out; slice the whole passage with `facts add` if the fact "
                    "rests on it" % (head, r["eid"]))
        elif k == NOTCUT:
            printer("%s 🟡 located in %s, but not cut: %s - not imported" % (head, r["eid"], r["why"]))
        elif k == PICTURE:
            printer("%s ⚪ NOT COMPARED - the cited page of %s is a PICTURE page: its words are not in the text layer "
                    "- not imported" % (head, r["eid"]))
        elif k == NOTEXT:
            printer("%s ⚪ NOT COMPARED - %s (`%s`) has no text krokai reads%s: OCR it, then import again - not "
                    "imported" % (head, r["eid"], _rel(r["path"], cfg.root).replace(os.sep, "/"),
                                  " (%s)" % _short(r["why"], 110) if r.get("why") else ""))
        elif k == NOFILE:
            printer("%s ⚪ NOT COMPARED - no file under %s carries %s in its name - not imported"
                    % (head, ", ".join(cfg["exhibits"] or ()), r["eid"]))
        elif k == NOID:
            printer("%s ⚪ «%s» names no exhibit krokai reads (a file name with its id, «A-1 Résumé.pdf», or «Exhibit "
                    "A-1») - not imported" % (head, _short(r["source"], 60)))
        else:
            printer("%s ⚪ the row holds no quotation - nothing to slice" % head)
        for x in r.get("notes") or ():
            printer("%s🟡 %s" % (" " * 10, x))
        for x in r.get("caveat") or ():
            printer("%s🟡 %s" % (" " * 10, x))

    # ------------------------------------------------------------------------------------------------ the summary
    n = collections.Counter(r["kind"] for r in recs)
    imp = sum(n[k] for k in IMPORTED)
    printer("")
    printer("ROWS %d: imported %d (new %d · already in the bank %d · repeated %d) · not imported %d - the words differ "
            "%d · in another exhibit %d · not found %d · in pieces %d · not cut %d · not compared %d (no text %d, a "
            "picture page %d, no file %d) · no exhibit named %d · no quotation %d"
            % (len(recs), imp, n[NEW], n[ALREADY], n[REPEAT], len(recs) - imp, n[DIFFER], n[ELSEWHERE], n[NOTFOUND],
               n[PIECES], n[NOTCUT], sum(n[k] for k in NOT_COMPARED), n[NOTEXT], n[PICTURE], n[NOFILE], n[NOID],
               n[NOQUOTE]))
    if n[NOTEXT] or n[PICTURE]:
        printer("   A scan or a picture: %s." % OCR_HOW)
    printer("THE FACTS' OWN WORDS: %d date / amount / number value(s) of the rows' facts are not in their slice (named "
            "above); %d name(s) not in their slice - counted, never listed: a name the slice lacks is often the "
            "extractor's own word, and `check` lists them once a draft sentence cites the entry." % (values_off,
                                                                                                    names_off))
    # what no row shows: exhibits no row names, and the dated sentences no imported row covers
    cited_ids = {r["eid"] for r in recs if r["eid"]} | {r["elsewhere"].split(" ")[0] for r in recs
                                                         if r.get("elsewhere")}
    printer("WHAT NO ROW SHOWS - a listing to read, never the exit code:")
    left = [e for e in every if e not in cited_ids]
    printer("   exhibits no row cites (%d): %s" % (len(left), ", ".join(left) or "-"))
    # K297b: the undated sentences too - an opinion a letter gives is undated, and the dated list never named it
    nre = name_re(beneficiary_names(cfg))
    cited_eids = sorted({r["eid"] for r in recs if r["eid"]})
    omit, about, undated, n_und, rest = [], [], 0, 0, 0
    for e in cited_eids:
        rd = [p for p in files.get(e) or () if p in indexed]
        use = [p for p in rd if spans.get(p)] or rd[:1]
        found, named, voiced, und0 = [], [], [], undated
        for p in use:
            text = corp.text_of(p)
            for x, y in split_sentences(text):
                if any(x < b and a_ < y for a_, b in spans.get(p, ())):
                    continue
                s = text[x:y]
                if _hard(s):
                    found.append(s)
                    continue
                undated += 1
                if nre is None:
                    continue
                if nre.search(s) or _PRONOUN_RE.search(s):
                    named.append(s)
                elif _first_person(s) or _opinion(s):
                    voiced.append(s)
                else:
                    rest += 1
        if found:
            omit.append((e, found))
        n_und += undated > und0
        if named or voiced:
            # the sentences about the beneficiary FIRST: in document order a letter's introduction of its writer
            # («I am a professor of ...») pushed them past the fifth line in some real letters (K297b, post-hoc)
            about.append((e, named + voiced))

    def listing(groups):
        for e, lst in groups:
            for s in (lst if a.all_omissions else lst[:OMIT_CAP]):
                printer("     %-6s «%s»" % (e, _short(s)))
            if not a.all_omissions and len(lst) > OMIT_CAP:
                printer("     %-6s … and %d more (--all-omissions lists every one)" % (e, len(lst) - OMIT_CAP))

    total = sum(len(f) for _e, f in omit)
    printer("   %d sentence(s) carrying a date, amount or number that no imported row covers, in %d of %d cited "
            "exhibit(s)%s" % (total, len(omit), len(cited_eids), ":" if total else ""))
    listing(omit)
    if nre is None:
        printer("   %d sentence(s) with no date, amount or number that no imported row covers, in %d of %d cited "
                "exhibit(s) - not listed: name the beneficiary in casefile.json («beneficiary»: \"Given Family\"), and "
                "the ones that name them, say he / she, speak in the first person or give an opinion are listed - an "
                "opinion or a claim a row left out" % (undated, n_und, len(cited_eids)))
    else:
        shown = sum(len(x) for _e, x in about)
        printer("   %d sentence(s) with no date, amount or number that no imported row covers and that name the "
                "beneficiary, say he / she, speak in the first person or give an opinion, in %d of %d cited "
                "exhibit(s) - the ones naming the beneficiary or saying he / she first; %d other undated sentence(s) "
                "not listed%s" % (shown, len(about), len(cited_eids), rest, ":" if shown else ""))
        listing(about)

    # ------------------------------------------------------------------------------------------------ the write
    new = [r for r in recs if r["kind"] == NEW]
    code = 1 if (a.strict and imp < len(recs)) else 0
    if not new:
        printer("\nnothing new to write%s." % (" - the bank already holds every imported row" if imp else ""))
        return code
    span_ids = "%s .. %s" % (new[0]["fid"], new[-1]["fid"]) if len(new) > 1 else new[0]["fid"]
    if not a.apply:
        printer("\nDRY RUN - nothing was written. --apply writes the %d new entr%s (%s) to %s." % (
            len(new), "y" if len(new) == 1 else "ies", span_ids, _rel(bank_path, cfg.root).replace(os.sep, "/")))
        return code
    try:
        with io.open(bank_path, encoding="utf-8") as fh:
            bank_text = fh.read()
    except OSError:
        bank_text = FACT_HEADER
    blocks = [entry_block(r["fid"], r["eid"], _rel(r["path"], cfg.root), _sha(r["path"]), r["page_label"],
                          r["layer"], r["cmd"], r["slice"],
                          ["- Imported: %s, %s" % (os.path.basename(a.table), r["label"])]) for r in new]
    _write_atomic(bank_path, bank_body(bank_text, blocks))
    back = read_bank(bank_path) or {}
    bad = [r["fid"] for r in new if back.get(r["fid"], {}).get("slice") != r["slice"]
           or back.get(r["fid"], {}).get("exhibit") != r["eid"]]
    if bad:
        printer("🔴 post-write re-read FAILED for %s - inspect %s before writing again." % (", ".join(bad), bank_path))
        return 1
    printer("\nwritten : %d entr%s %s -> %s (re-read from disk: each holds its slice as sliced)" % (
        len(new), "y" if len(new) == 1 else "ies", span_ids, bank_path))
    printer("cite it : end a draft sentence with the entry's [F-nnn] (each row's id is above); `krokai check` holds the "
            "sentence to that slice.")
    return code


def cited_ok(r):
    return bool(pages_of_cell(r["page"]) & r["pages"])
