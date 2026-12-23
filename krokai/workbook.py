"""Workbook cells read from their own bytes - the .xlsx package, stdlib zip + XML only.

🔴 K382e (2026-12-22, design K382b D4): wage publishers ship their tables as workbooks (BLS's «XLSX» link, Rosstat's
survey, OHSS's tables) and krokai read no cell: `facts add` sliced text only, so on a workbook exhibit it answered
«no text a fact can be sliced from» and advised OCR (measured on main 7e8519f). A person could only paste a row into a
text file - krokai's own rendering of the table, which an exhibit never is. A cell is now a slice: the characters the
cell STORES - a shared or inline string, the stored text of a number («132270», never «$132,270») - never a row krokai
joined and never a display-formatted figure. What a cell cannot say is refused by `facts add`, not guessed: a formula
(its cached result is the program's figure, not the publisher's typed one), an error value, an empty cell, a cell
inside a merged range (its text is stored in the range's first cell only, and the merge hides which column a figure
heads). The reader moved here from `facts_import` (its table reader for `facts import` is `read_grid`) - one reader,
two uses. A legacy .xls (Excel 97-2003) is no zip of XML: not read, said so.
"""
from __future__ import annotations

import os
import re
import zipfile

XML_CAP = 64 * 1024 * 1024
_X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"
WORKBOOK_EXT = (".xlsx", ".xlsm")
LEGACY_EXT = (".xls",)
_REF_RE = re.compile(r"^\$?([A-Za-z]{1,3})\$?([1-9]\d{0,6})$")
_CELL_RE = re.compile(r"^([A-Za-z]{1,3})(\d+)$")


class WorkbookError(Exception):
    """A workbook (or one of its cells) krokai cannot read - the message says which and why."""


def is_workbook(path):
    return path.lower().endswith(WORKBOOK_EXT)


def is_legacy(path):
    return path.lower().endswith(LEGACY_EXT)


def col_index(letters):
    """«A» -> 0, «AB» -> 27."""
    n = 0
    for ch in letters:
        if not ch.isalpha():
            break
        n = n * 26 + ord(ch.upper()) - 64
    return n - 1


def col_letters(n):
    """0 -> «A», 27 -> «AB»."""
    s, n = "", n + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def split_ref(s):
    """«<sheet>!<A1>» -> (sheet, «A1», column index, row number), the sheet as Excel writes it («'Table 8'!C5» or
    «Table 8!C5» - split at the LAST «!»); None when it is not that shape."""
    s = (s or "").strip()
    if "!" not in s:
        return None
    sheet, ref = s.rsplit("!", 1)
    sheet = sheet.strip()
    if len(sheet) >= 2 and sheet[0] == sheet[-1] == "'":
        sheet = sheet[1:-1].replace("''", "'")
    m = _REF_RE.match(ref.strip())
    if not sheet or not m:
        return None
    return sheet, "%s%s" % (m.group(1).upper(), m.group(2)), col_index(m.group(1)), int(m.group(2))


def fold(text):
    """A cell's stored characters as a slice: whitespace runs (a line break typed inside a cell) read as one space,
    as krokai reads every slice - the bank keeps a slice on one line."""
    return " ".join((text or "").split())


def _num(v):
    try:
        f = float(v)
    except ValueError:
        return v
    return str(int(f)) if f.is_integer() else v


class Cell(object):
    """One cell as stored: `kind` s (shared string) | inline | n (number) | b | e (error) | str (a formula's text
    result) | empty; `text` the stored characters; `formula` True when it carries an <f>."""
    __slots__ = ("ref", "kind", "text", "formula")

    def __init__(self, ref, kind, text, formula):
        self.ref, self.kind, self.text, self.formula = ref, kind, text, formula


class Book(object):
    """An open .xlsx: its sheet names, shared strings and - parsed on first use - each sheet's cells and merges."""

    def __init__(self, path):
        import xml.etree.ElementTree as ET
        self._ET = ET
        self.path = path
        self.base = os.path.basename(path)
        try:
            self._z = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as exc:
            raise WorkbookError("%s is not an .xlsx workbook krokai can open (%s)" % (self.base, exc))
        self._names = set(self._z.namelist())
        self.shared = []
        if "xl/sharedStrings.xml" in self._names:
            for si in self._xml("xl/sharedStrings.xml").findall(_X + "si"):
                self.shared.append(_si_text(si))
        rels = {r.get("Id"): r.get("Target") or ""
                for r in self._xml("xl/_rels/workbook.xml.rels").findall(_PR + "Relationship")}
        self.sheets = []
        for s in self._xml("xl/workbook.xml").iter(_X + "sheet"):
            tgt = rels.get(s.get(_R + "id"), "")
            self.sheets.append((s.get("name") or "?", tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt))
        if not self.sheets:
            raise WorkbookError("%s: the workbook lists no sheet" % self.base)
        self._parsed = {}

    def close(self):
        self._z.close()

    def _xml(self, name):
        if name not in self._names:
            raise WorkbookError("%s: the workbook has no %s" % (self.base, name))
        if self._z.getinfo(name).file_size > XML_CAP:
            raise WorkbookError("%s: %s is larger than krokai reads (%d MB)" % (self.base, name, XML_CAP >> 20))
        return self._ET.fromstring(self._z.read(name))

    @property
    def names(self):
        return [n for n, _p in self.sheets]

    def index(self, sheet):
        """The sheet's position: by its name, or a 1-based number given as digits; WorkbookError when it has none."""
        labels = self.names
        if sheet in labels:
            return labels.index(sheet)
        if str(sheet).isdigit() and 1 <= int(sheet) <= len(labels):
            return int(sheet) - 1
        raise WorkbookError("%s has no sheet «%s» - its sheets: %s" % (self.base, sheet, ", ".join(labels)))

    def parsed(self, k):
        """({(row, column): Cell}, [(row1, col1, row2, col2) merged ranges]) of sheet k, read once."""
        if k not in self._parsed:
            root = self._xml(self.sheets[k][1])
            cells, nrow = {}, 0
            for row in root.iter(_X + "row"):
                nrow = int(row.get("r") or nrow + 1)
                ncol = -1
                for c in row.findall(_X + "c"):
                    ref = c.get("r")
                    m = _CELL_RE.match(ref or "")
                    ncol = col_index(m.group(1)) if m else ncol + 1
                    cells[(nrow, ncol)] = _cell(c, "%s%d" % (col_letters(ncol), nrow), self.shared)
            merges = []
            mc = root.find(_X + "mergeCells")
            for m in (mc.findall(_X + "mergeCell") if mc is not None else ()):
                a, _sep, b = (m.get("ref") or "").partition(":")
                ma, mb = _CELL_RE.match(a), _CELL_RE.match(b or a)
                if ma and mb:
                    merges.append((int(ma.group(2)), col_index(ma.group(1)), int(mb.group(2)), col_index(mb.group(1))))
            self._parsed[k] = (cells, merges)
        return self._parsed[k]

    def cell(self, k, col, row):
        """The Cell at (column index, row number) of sheet k - kind «empty» when the sheet stores none there."""
        return self.parsed(k)[0].get((row, col)) or Cell("%s%d" % (col_letters(col), row), "empty", "", False)

    def merge_of(self, k, col, row):
        """The merged range holding the cell, as «C2:D2», with whether the cell is its first (top-left) - or None."""
        for r1, c1, r2, c2 in self.parsed(k)[1]:
            if r1 <= row <= r2 and c1 <= col <= c2:
                return ("%s%d:%s%d" % (col_letters(c1), r1, col_letters(c2), r2), (row, col) == (r1, c1),
                        c2 - c1 + 1, r2 - r1 + 1)
        return None


def _si_text(si):
    """A shared or inline string's text: its <t>, or its rich-text runs joined - never a phonetic guide (<rPh>)."""
    t = si.find(_X + "t")
    if t is not None:
        return t.text or ""
    return "".join(x.text or "" for x in si.findall(_X + "r/" + _X + "t"))


def _cell(c, ref, shared):
    t = c.get("t")
    formula = c.find(_X + "f") is not None
    if t == "inlineStr":
        isel = c.find(_X + "is")
        return Cell(ref, "inline", _si_text(isel) if isel is not None else "", formula)
    ve = c.find(_X + "v")
    v = ve.text if ve is not None and ve.text is not None else ""
    if t == "s":
        return Cell(ref, "s", shared[int(v)] if v.isdigit() and int(v) < len(shared) else "", formula)
    if t in ("b", "e", "str"):
        return Cell(ref, t, v, formula)
    return Cell(ref, "n" if v else "empty", v, formula)


def read_grid(path, sheet=None):
    """(sheet name, its index, sheet count, [(«row N», [cell texts])]) - the rows of one sheet that hold any text, as
    `facts import` reads a table (a number's «.0» dropped, TRUE / FALSE for a boolean). WorkbookError when
    unreadable."""
    book = Book(path)
    try:
        k = book.index(sheet) if sheet else 0
        by_row = {}
        for (r, c), cl in book.parsed(k)[0].items():
            by_row.setdefault(r, {})[c] = cl
        grid = []
        for nrow in sorted(by_row):
            row = by_row[nrow]
            vals = {}
            for c, cl in row.items():
                v = cl.text
                if cl.kind == "b":
                    v = "TRUE" if v == "1" else "FALSE"
                elif cl.kind == "n" and v:
                    v = _num(v)
                vals[c] = v
            if any(str(v).strip() for v in vals.values()):
                grid.append(("row %d" % nrow, [vals.get(i, "") for i in range(max(vals) + 1)]))
        return book.sheets[k][0], k, len(book.sheets), grid
    finally:
        book.close()


def describe(cl):
    """What a refused cell stores, in a few words."""
    return {"empty": "nothing", "e": "an error value «%s»" % cl.text, "b": "a TRUE / FALSE value"}.get(
        cl.kind, "«%s»" % (cl.text[:60] + ("…" if len(cl.text) > 60 else "")))


def read_cell(book, spec, role, printer=None):
    """(sheet index, column, row, Cell) of one `--cell`-style spec, or raise WorkbookError saying why krokai banks no
    slice from it: no such sheet or cell address, an empty cell, an error value, a formula, a cell inside a merged
    range (not its first cell). `role` names the flag in the message."""
    got = split_ref(spec)
    if not got:
        raise WorkbookError("%s «%s»: a cell is <sheet>!<column><row> - e.g. \"%s!C4\" (quote a sheet name with "
                            "spaces: \"'Table 8'!C4\")" % (role, spec, book.names[0]))
    sheet, ref, col, row = got
    k = book.index(sheet)
    cl = book.cell(k, col, row)
    mg = book.merge_of(k, col, row)
    if mg and not mg[1]:
        raise WorkbookError("%s %s!%s lies inside the merged range %s - its text is stored in the range's first cell "
                            "only, and the merge hides which column or row it belongs to" % (role, sheet, ref, mg[0]))
    if cl.formula:
        raise WorkbookError("%s %s!%s holds a formula - its stored value is what a program computed when the file was "
                            "last saved, not a figure the publisher typed; krokai banks no formula cell" % (role, sheet,
                                                                                                         ref))
    if cl.kind in ("empty", "e", "b") or not fold(cl.text):
        raise WorkbookError("%s %s!%s stores %s - no slice to bank" % (role, sheet, ref, describe(cl)))
    return k, col, row, cl
