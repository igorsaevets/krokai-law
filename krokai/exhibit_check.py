# -*- coding: utf-8 -*-
"""Cross-check exhibits and forms between petition documents and the filing folder.

Before printing, you need to know: does every exhibit the petition promises actually exist as
a file, and does every file in the exhibit folder actually get mentioned somewhere? The first
class (cited, no file) is the one that costs a filing — the adjudicator follows the reference
and finds nothing. The second class (file, no citation) is either a forgotten argument or dead
weight; a human decides.

Forms get the same treatment: the petition says "Form I-485 (Exhibit A-1)" and the forms folder
should contain a file whose name starts with "I-485" or "i-485".

The tool reads petition documents (.md, .txt, .docx, and .pdf where a PDF engine is installed)
and scans exhibit/form directories. Exhibit FILES are matched by filename only. 🔴 R77 (#334,
spark12cont + 3) SUPERSEDES the older "does NOT read PDF content" line: a petition saved as PDF
in a mixed folder used to contribute zero references, silently — the reconciliation then reported
its exhibits as FILE-NO-CITE and missed its broken references entirely. A petition file that
cannot be read is now a LOUD report row, never a quiet zero.
"""
from __future__ import annotations

import bisect
import collections
import io
import itertools
import os
import re
import unicodedata

from .citations import rendered_view
from .corpus import walk_error
from .readers import MissingReader
# 🔴 R77 (F-C minor): sentinel imports moved inside `_is_tool_output` so module load does not
# eagerly import `.run` - a fork-cycle magnet (R76 F5 lesson: an undocumented near-twin is a
# fork ageing in silence, and eager cross-module imports are what make a future cycle silent).


def _is_tool_output(path):
    """A file stamped as this toolkit's own output (sidecars, dumps, reports). Content, not name:
    the sentinel doctrine from `run.py`, applied to the scanners here so a `X.text.md` sidecar
    sitting beside its PDF is not counted as an exhibit file or a petition (R77, #347 class).

    🔴 Deliberate near-twin of `run._is_tool_output`: same window (SENTINEL_HEAD), different
    admission gate. This one gates to .md/.txt so binaries are never opened; run.py's version
    classifies ANY draft file. Unify the WINDOW only, never the functions - R76 F5."""
    if not path.lower().endswith((".md", ".txt")):
        return False
    from .sentinel import SENTINELS, SENTINEL_HEAD     # F-C minor: lazy; K194: from the leaf `sentinel`, not `.run`
    try:
        with io.open(path, encoding="utf-8", errors="replace") as fh:
            head = fh.read(SENTINEL_HEAD)
        return any(s in head for s in SENTINELS)
    except OSError:
        return False


# ------------------------------------------------------------------------------- exhibit IDs
# K194b (2026-12-10): the exhibit-id grammar - the series, the codes that are no exhibit, the id and file-name
# patterns, the list chain, the range pattern and `text_ids` - lives in `exhibit_ids` (the text model), moved
# verbatim; imported back here, the same objects.
from .exhibit_ids import (ACTION_RE, _ANCH, ANCHORED_ID_RE, _build_file_re, _build_id_re, canon, _canon_m, _chain,  # noqa: E402,F401
                          _CHAIN_GAP, CHAIN_GAP_MAX, _CHAIN_RE, _DASH, DEFAULT_SERIES, DOC_EXTS, DOC_SERIES,
                          _END_NODASH, FACT_MARKER_RE, _fold, _FORM_NAME, _FORM_SHAPED, _ID_TEXT_RE, _K_RE,
                          _letter_class, _LOOK, LOOKALIKE, _NAME_RE, NOT_EXHIBIT, _NUM, PART_RE, RANGE_MAX,
                          RANGE_RE, _range_spans, _SEP_ANCH, _SERIES_DIR, text_ids, TRANSLATION_RE,
                          canon_num, id_key, is_num_id, num_ranges, NUM_FLAG_RE, NUM_ID_RE, NUM_NAME_RE)


def ids_in_text(text, series=None):
    """Extract all exhibit IDs from document text. Returns a set of canonical IDs."""
    return {eid for eid, _m in text_ids(text, series)}


def id_of(s):
    """The first exhibit id in `s` with ANY series letter - a user who types `--exhibit Y-3` has named an exhibit, and
    so has one who types `--exhibit O2` the way the I-140 letter writes it (K045d: the flag is the context word)."""
    m = _ID_TEXT_RE.search(s or "")
    if m:
        return _canon_m(m)
    m = _K_RE.search(s or "")
    if m:
        return canon("K", m.group(1), m.group(2))
    m = _NAME_RE.fullmatch((s or "").strip())
    if m:
        return _canon_m(m)
    # K347: a numbered exhibit - «Exhibit 12» anywhere, a name opening with the word, or the bare number the flag names
    m = NUM_ID_RE.search(s or "") or NUM_NAME_RE.match((s or "").strip()) or NUM_FLAG_RE.fullmatch((s or "").strip())
    return canon_num(m.group("num"), m.group("sub"), m.group("suf")) if m else None


def name_id(fn, series=None):
    """(canonical id, the letter as typed, match) read from a file NAME, or None: at the start («Exhibit O1 …», «Y-12
    …», the dash optional), else the first id of `series` - or any id right after the word Exhibit - in its first 50
    characters («Cross Exhibit V-67-1 …»). `series` None = any letter."""
    act = None if series is None else {s.upper() for s in series}
    m = _NAME_RE.match(fn)
    # K324: a name that opens with the word - «Exhibit Q1 …», «Exhibit-Q1-…», «Exhibit_Q1_…» - names an id of any series
    if m and (act is None or m.group("word") or _fold(m.group("let")) in act):
        return _canon_m(m), m.group("let"), m
    m = NUM_NAME_RE.match(fn)                               # K347: «Exhibit 12 - …», «exhibit_12.pdf»
    if m:
        return canon_num(m.group("num"), m.group("sub"), m.group("suf")), "", m
    for m in _ID_TEXT_RE.finditer(fn[:50]):
        if act is None or m.group("anch") or _fold(m.group("let")) in act:
            return _canon_m(m), m.group("let"), m
    # «Copy of Exhibit 12.pdf» - the word decides; the stem, as «12.pdf» would end like a dotted word («2.E.a»)
    m = NUM_ID_RE.search(os.path.splitext(fn)[0][:50])
    if m:
        return canon_num(m.group("num"), m.group("sub"), m.group("suf")), "", m
    return None


def declared_series(root):
    """The series a package declares itself (🔴 K092): a folder named «Exhibit Y» / «Exhibits Y», or a letter that
    starts the names of 2+ files with different numbers. A form-shaped name (I-485, G-1450, N-400) never teaches a
    series - a forms folder would declare I, G and N. Measured on the AOS copy: the I-140 package declares
    ABCDEFGHKNOQVXY (its folders «Exhibit N» … «Exhibit Y»), the I-485 package BCDEGHJKLPX, the forms folder nothing."""
    nums = {}
    found = set()
    if not os.path.isdir(root):
        return found
    for dp, dirs, fns in os.walk(root, onerror=walk_error):
        m = _SERIES_DIR.match(os.path.basename(os.path.normpath(dp)))
        if m:
            found.add(_fold(m.group(1)))
        for fn in fns:
            if os.path.splitext(fn)[1].lower() not in DOC_EXTS:
                continue
            m = _NAME_RE.match(fn)
            if not m or _FORM_NAME.match(_canon_m(m)):
                continue
            nums.setdefault(_fold(m.group("let")), set()).add(int(m.group("num")))
    return found | {s for s, v in nums.items() if len(v) >= 2}


# ------------------------------------------------------------------------------- the exhibit LIST (K045)

# 🔴 K045: a petition prints an exhibit LIST - table rows whose id column is headed «Exhibit» / «Ex.» / «No.», or lines
# that open with an id and a description («Exhibit K28 - Letter from …») - and its ARGUMENT cites exhibits in sentences.
# Before K045 every id counted as «cited», so an exhibit the list promises and no sentence ever uses, a citation the
# list forgot and a file the list never names were all invisible. Measured on the AOS copy (the filed petition, 11
# documents): 43 of 76 tables carry such a column and list 274 ids; a bare «J-1» / «H-2» under an «Exhibit» header is an
# exhibit (the header is the context word - E-1099); «X-13 (= P-07)» names one exhibit twice (an alias: a file under
# either id serves both); «(K60-K66)» cites K-60 … K-66 - the product read only K-66 (`_K_RE` refuses an id followed
# by a dash), so every range start and middle read as «never cited».
_ID_HEADER = re.compile(r"^\s*(?:exhibits?|exh\.?|ex\.?|tabs?|id|no\.?|#|№)\s*(?:no\.?|#|id)?\s*$", re.I)
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{3,}")
_LIST_MARK = re.compile(r"^\s*(?:[-*+•]\s+|\d{1,3}[.)]\s+)?")
_DESC_SEP = re.compile(r"^\s*[—–:\-.)]\s*\S.{4,}")
_ALIAS_SEP = re.compile(r"=|\bsame\s+as\b", re.I)
INDEX_LINE_MAX = 300        # a list line is short; a paragraph that opens with «Exhibit B-3 - …» is an argument
# 🔴 K045d (2026-11-28): a list whose description follows the id after a SPACE - «Exhibit G12 Letter from …» (two more
# documents of the same matter: 90 and 37 such lines, none read). A space alone is no separator in prose («Exhibit Y12
# shows that …»), so such a line is a list row only when the word Exhibit stands before the id, its description opens
# like a title (a capital, a digit, a quote) and it stands among LIST_RUN_MIN+ lines that open with an id (a blank
# line does not break the run; any other line does - E-1100, a list is a line structure). Measured first: the filed
# I-485 petition, 179 drafts and the packages' own text documents hold no such line in such a run.
LIST_RUN_MIN = 3
# 🔴 K045e (2026-12-04): a list may print the id ALONE on its line - «Exhibit Y12», nothing after it (a .txt: 711
# lines; a .md with a hard line break, two trailing spaces: 505 lines - two more documents of the same matter,
# `private/reports/K045e/lines.log`). The reader took 9 % and 47 % of those lists, so «CITED IN A SENTENCE, NOT IN THE
# EXHIBIT LIST» named 446 and 235 ids the list does name. Such a line is a list row under the same terms as a spaced
# title: the word Exhibit before the id and a run of LIST_RUN_MIN+ id lines - a heading «**Exhibit V-12**» over its
# paragraph stands alone and stays an argument (5 in the I-140 letter). What may trail the id: spaces, emphasis marks
# and CommonMark's hard line break (two spaces, or a backslash - spec 0.31.2 §6.7, §2.4 example 16).
_ALONE_TAIL = " \t*_" + chr(92)
# 🔴 K045e: a list that names under half the package's exhibit ids is PARTIAL - an enclosure list of five in a letter,
# the list of one stage - and «FILE NOT IN THE EXHIBIT LIST» itemised nearly the whole package again (492 of 497 ids
# beside a 5-line enclosure list, 458 beside one stage's 76-row list), every id of it already in FILE-NO-CITE or in
# «CITED IN A SENTENCE, NOT IN THE EXHIBIT LIST». Measured on a copy of the matter: the lists that are a package's own
# cover 76-100 % of its ids, the partial ones 1-8 %. The section keeps its count and says why it lists nothing.
LIST_COVER_MIN = 0.5
# 🔴 K394f2 (design K394f F8): a list row whose description still reads the draft's placeholder - a dash, a colon or a
# pipe, then «(pending)», then only an optional pipe and spaces to the line's end. `krokai petition index` writes every
# row so, and a fresh draft agrees with the sections' blocks BY CONSTRUCTION: measured on the draft, step [17] and the
# signer's page would read «nothing differs» while no description was written yet (and K052's placeholder reader reads
# «(pending)» as nothing). `reconcile` counts such rows per document; `exhibit_index.section` names them as a line to read.
PENDING_ROW = re.compile(r"[\-‐-―−:|]\s*\(pending\)\s*\|?\s*$", re.I)


def _spaced_desc(rest):
    """`rest` (the line after its id) is « Letter from …»: a space, then a description that opens like a title."""
    m = re.match(r"[ \t]+(\S.{4,})$", rest)
    return bool(m) and (m.group(1)[0].isupper() or m.group(1)[0].isdigit() or m.group(1)[0] in "\"'«“‘([")


# 🔴 K262 (2026-12-09): A LIST LINE OR CELL IS READ AS ITS PAGE SHOWS IT - CommonMark's backslash escapes undone and its
# emphasis runs dropped - through the citation finder's own view (`citations.rendered_view`, K104c part 2: §2.4 escapes,
# §6.2 flanking rules), never a second markdown reader of our own. The old strip took `**`, `__` and backticks only.
# Measured on six filed papers (private record K262), main's `check-exhibits`: the filed cover letter's Google Docs .md
# writes its second exhibit list in single-asterisk italics («*C-3 - Certificate of completion*»), so 82 rows its .docx reads
# were no rows there and 19 of their ids counted as «cited in a sentence» that the .docx does not; and on the text
# `check` reads (escapes kept - only `_read_text` below undoes them, K045d), the I-140 letter's list «Exhibit A-1 \- …»
# gave 24 rows of the 912 the same reader takes once the escapes are undone. A run that can neither open nor close
# emphasis stays («5 * 3», «report_2020_final», a «* » bullet), and an italic SENTENCE that cites an exhibit stays a
# citation: a row is still a line that OPENS with its id. The text `_read_text` already unescaped is rendered once more
# here - harmless but for an escaped backslash before punctuation («\\-»), which then reads as the punctuation alone.
def _plain(s):
    """A markdown cell or line as its page shows it, without link targets: «**K28**» -> «K28», «[A-1](a.pdf)» -> «A-1»,
    «*C-3 - Letter*» -> «C-3 - Letter», an escaped dash -> the dash (K262)."""
    s = re.sub(r"\[([^\]\n]*)\]\([^)\n]*\)", r"\1", s or "")
    return rendered_view(s)[0].replace("`", "").replace(" ", " ")


def _cell_entries(cell, series, anchored):
    """[(id, [aliases])] for an id cell: «B-3» -> one entry; «X-13 (= P-07)» -> X-13 with the alias P-7; «B-1, B-2» ->
    two entries. Under an id-column header the cell reads as if «Exhibit» stood before it; the cell must OPEN with an
    id - a description that mentions an exhibit is not an id cell."""
    c = _plain(cell).strip()
    if not c:
        return []
    probe = c if (not anchored or re.match(r"(?i)ex", c)) else "Exhibit " + c
    found = sorted(text_ids(probe, series), key=lambda t: t[1].start())
    # K347: a number under a «No.» / «#» / «ID» column is a row number - only a column the word Exhibit heads makes it one
    numbered = probe == c or anchored == "exhibit"
    if not numbered:
        found = [t for t in found if not is_num_id(t[0])]
    if not found or re.sub(r"(?i)\b(?:exhibits?|exh|ex|tabs?|no)\b\.?|[#\s.:(]", "", probe[:found[0][1].start()]):
        return []
    out = [(found[0][0], [])]
    for k in range(1, len(found)):
        if _ALIAS_SEP.search(probe[found[k - 1][1].end():found[k][1].start()]):
            out[-1][1].append(found[k][0])
        else:
            out.append((found[k][0], []))
    have = {e for e, _a in out} | {a for _e, al in out for a in al}
    out.extend((e, []) for e in sorted(range_ids(probe, series) - have, key=id_key)    # «B-1 – B-5» lists B-2 … B-4
               if numbered or not is_num_id(e))
    return out


def _runs(ids):
    """«K-1, K-2, K-3, K-5» -> «**K-1…K-3**, **K-5**»: a list of 100+ ids stays readable; a part («H-10a») stands
    alone. `ids` sorted by series and number."""
    out, i = [], 0
    while i < len(ids):
        m = re.match(r"^(?:([A-Z])-)?(\d+)$", ids[i])          # K347: «12, 13, 14» runs like «K-1, K-2»
        j = i
        while m and j + 1 < len(ids):
            n = re.match(r"^(?:([A-Z])-)?(\d+)$", ids[j + 1])
            if not (n and n.group(1) == m.group(1) and int(n.group(2)) == int(m.group(2)) + j + 1 - i):
                break
            j += 1
        out.extend([ids[i]] if j == i else [ids[i], ids[j]] if j == i + 1 else ["%s…%s" % (ids[i], ids[j])])
        i = j + 1
    return ", ".join("**%s**" % x for x in out)


def _fam(e):
    """An exhibit's family key: «H-10a» and «H-10» are one exhibit's part and whole."""
    return re.sub(r"(?<=\d)[a-z]\d?$", "", e)


def _covered(e, pool):
    """`e` is in `pool` itself, as its whole («H-10» covers «H-10a») or as a part («X-23a» answers «X-23»)."""
    return e in pool or _fam(e) in pool or any(_fam(x) == e for x in pool)


def _table_entries(rows, series):
    """[(line number, id, aliases)] of one table: the column headed «Exhibit» / «Ex.» / «No.» (any letter there is an
    id), else column 0 when most rows open with an id. A .docx table arrives as «| a | b |» rows with no separator."""
    cells = [r.strip().strip("|").split("|") for _n, r in rows]
    col, anchored, start = None, False, 0
    if cells and any(_ID_HEADER.match(_plain(c)) for c in cells[0]):
        col = next(k for k, c in enumerate(cells[0]) if _ID_HEADER.match(_plain(c)))
        anchored, start = ("exhibit" if re.match(r"(?i)\s*ex", _plain(cells[0][col])) else "column"), 1
    data = [(n, c) for (n, r), c in list(zip(rows, cells))[start:] if not _TABLE_SEP.match(r)]
    if col is None:
        if cells and len(rows) > 1 and _TABLE_SEP.match(rows[1][1]):
            data = data[1:] if data and data[0][0] == rows[0][0] else data      # a markdown header with no id word
        firsts = sum(1 for _n, c in data if c and _cell_entries(c[0], series, False))
        if len(data) < 2 or firsts < 0.6 * len(data):
            return []
        col = 0
    out = []
    for n, c in data:
        if col < len(c):
            for eid, al in _cell_entries(c[col], series, anchored):
                out.append((n, eid, al))
    return out


def exhibit_list(text, series=None):
    """The exhibit LIST a document prints (🔴 K045): ([(line number, id, aliases)], {line numbers of the list}). A list
    entry is a row of a table with an id column (`_table_entries`) or a line (<= INDEX_LINE_MAX characters, after a
    bullet) that opens with an id followed by a dash / colon and a description - or, in a run of such lines, by a space
    and a title-like description (K045d, `LIST_RUN_MIN`) or by nothing at all (K045e, `_ALONE_TAIL`). Every other
    mention is a citation."""
    act = DEFAULT_SERIES if series is None else series
    lines = (text or "").splitlines()
    entries, used = [], set()
    shaped = {}                 # line index -> (id, "mark" | "space" | None): a line that opens with an id
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            got = _table_entries([(n + 1, lines[n]) for n in range(i, j)], act)
            entries.extend(got)
            used.update(n for n, _e, _a in got)
            i = j
            continue
        s = _plain(lines[i])
        if len(s.strip()) <= INDEX_LINE_MAX:
            pos = _LIST_MARK.match(s).end()
            found = sorted(text_ids(s, act), key=lambda t: t[1].start())
            pos += re.match(r"(?:Exhibits?\s+|Exh\.\s*|Ex\.\s*)?", s[pos:], re.I).end()      # «Exhibit K28 - …»
            if found and found[0][1].start() <= pos:
                rest = s[found[0][1].end():]
                anch = found[0][1].groupdict().get("anch")
                shaped[i] = (found[0][0], "mark" if _DESC_SEP.match(rest) else
                             "space" if anch and _spaced_desc(rest) else
                             "alone" if anch and not rest.strip(_ALONE_TAIL) else None)
        i += 1
    run = []
    for k in range(len(lines) + 1):
        if k < len(lines) and k in shaped:
            run.append(k)
            continue
        if k < len(lines) and not lines[k].strip():
            continue                                         # a blank line does not break a run
        for n in run:
            eid, kind = shaped[n]
            if kind == "mark" or (kind in ("space", "alone") and len(run) >= LIST_RUN_MIN):
                entries.append((n + 1, eid, []))
                used.add(n + 1)
        run = []
    entries.sort(key=lambda t: t[0])                         # stable: one table row keeps its own order
    return entries, used


# 🔴 K350 (2026-12-13): A ROW INSIDE THE ARGUMENT INTRODUCES ITS EXHIBIT. A petition drafted the way AI assistants
# draft them introduces each exhibit inside its argument - a row «**Exhibit 12** – title» right after the paragraph (or
# its «Link: https://…» line) that relies on it - and repeats every row in a final list. `exhibit_list` read all those
# rows as the list, so «LISTED, NEVER CITED IN A SENTENCE» named the very exhibits the argument introduces - nearly the
# whole list of such a petition, an I-140 letter and filed I-485 briefs (private record K350 part 1, four populations).
# Yet a cover letter prints two REAL lists - index tables and a sectioned «LIST OF EXHIBITS» whose headings a .docx
# gives as plain short lines - and its true «never cited» findings must survive: «every row outside the biggest list
# is a citation» lost some of them, and walking back over every short line lost the .docx's. The rule kept: a run of
# list rows (blank lines inside) INTRODUCES its exhibits when the nearest line before it - past blank lines, lines that
# open like a row (the reader refused them: over INDEX_LINE_MAX, a visa name «H-1 - …»), table lines and lead-ins
# ending «:» - is argument prose: over INTRO_PROSE_MIN characters, ending a sentence (. ! ? … ; - closing quotes,
# brackets, emphasis and footnote marks aside) or holding a web address. A heading (markdown #, a bold-only line), a
# short line of any other shape or the document's start keeps it a list, and the document's MAIN list never
# introduces: the region (runs joined across every line that is not prose) naming the most ids - at least half of the
# document's listed ids, in LIST_RUN_MIN rows or more. An introduced id counts as cited in a sentence AND stays
# listed, so «cited, not listed» and «file not listed» read as before. Still read as a list: rows under a criterion
# heading inside the argument (as before K350). Read wrong: a list section, outside the main list, whose own heading
# ends a sentence («A. Identity documents.») - it introduces, and its true «never cited» are lost.
INTRO_PROSE_MIN = 120
# a line that opens like a row - the capital word (K347) or a bare id with its dash or colon («H-1 - …», «W7 – …»)
_ROWLIKE = re.compile(r"^\s*(?:[-*+•]\s+|\d{1,3}[.)]\s+)?(?:"
                      r"(?:(?:Exhibits?|EXHIBITS?)\s*|(?:Exh|EXH|Ex|EX)\.\s*)(?:(?:Nos?|NOS?)\.?\s*|#\s*)?"
                      r"(?:[A-Z]{1,3}-?)?\d{1,4}[A-Za-z]?(?:[-.]\d{1,3})?\s*[—–:\-.)]"
                      r"|[A-Z]{1,3}-?\d{1,4}[A-Za-z]?(?:[-.]\d{1,3})?\s*[—–:\-])\s*\S")
_URL = re.compile(r"https?://|www\.", re.I)
_BOLD_ONLY = re.compile(r"(\*\*|__)[^*_]+(\*\*|__)[:.]?")
_PROSE_END = re.compile(r"[.!?…;](?:[\"'”’»)\]*_\s]|\[\^[^\]]*\])*$")
_SKIP_BACK = ("blank", "row", "table", "lead")       # a group's own lines: look past them


def _line_role(line, n, used):
    """K350: what line `n` is to the rows after it - «blank», «row» (a list row, or a line that opens like one),
    «table», «head» (markdown #, a bold-only line), «prose» (the argument), «lead» (a short line ending in «:») or
    «short» (any other line)."""
    s = line.strip()
    if not s:
        return "blank"
    t = _plain(line).strip()
    if n in used or _ROWLIKE.match(t):
        return "row"
    if s.startswith("|"):
        return "table"
    if s.startswith("#") or _BOLD_ONLY.fullmatch(s):
        return "head"
    if len(t) > INTRO_PROSE_MIN or _URL.search(t):
        return "prose"
    if _PROSE_END.search(t):
        return "head" if _titled(t) else "prose"
    if t.rstrip(" *_").endswith(":"):
        return "lead"
    return "short"


def _titled(t):
    """K350: every word of four letters or more opens with a capital - a heading set as a sentence («A. Identity
    Documents.»), never the argument's own short sentence («This is shown below.»). On the measured populations every
    short line that decided an introduction by its ending was such a sentence; the guard keeps a list section whose
    heading ends in a period a list."""
    words = [w for w in t.split() if sum(ch.isalpha() for ch in w) >= 4]
    return bool(words) and all(w.lstrip("\"'“‘«(*_[")[:1].isupper() for w in words)


def introductions(text, series=None, listing=None):
    """K350: {line numbers} of the list rows that introduce their exhibit inside the argument - a run of the rows
    `exhibit_list` reads (blank lines inside) whose nearest line before it, past blank lines, row-like lines, tables and
    «…:» lead-ins, is argument prose; never a run of the document's main list. `listing`: `exhibit_list`'s answer for
    `text`, when the caller has it."""
    entries, used = listing if listing is not None else exhibit_list(text, series)
    if not used:
        return set()
    lines = (text or "").splitlines()
    role = [_line_role(ln, k + 1, used) for k, ln in enumerate(lines)]
    runs, cur = [], []
    for k in range(len(lines) + 1):
        if k < len(lines) and k + 1 in used:
            cur.append(k + 1)
        elif not (k < len(lines) and cur and role[k] == "blank"):
            if cur:
                runs.append(cur)
            cur = []
    regions = []
    for r in runs:
        if regions and all(role[k] != "prose" for k in range(regions[-1][-1], r[0] - 1)):
            regions[-1] = regions[-1] + r
        else:
            regions.append(list(r))
    ids = collections.defaultdict(set)
    for n, eid, _al in entries:
        ids[n].add(eid)
    named = [set().union(*(ids[n] for n in g)) for g in regions]
    every = set().union(*named) if named else set()
    main = set()
    if regions:
        top = max(range(len(regions)), key=lambda j: len(named[j]))
        if 2 * len(named[top]) >= len(every) and len(regions[top]) >= LIST_RUN_MIN:
            main = set(regions[top])
    decides, last = [], "start"          # decides[k]: the nearest line before k that is not a group's own line
    for k in range(len(lines)):
        decides.append(last)
        if role[k] not in _SKIP_BACK:
            last = role[k]
    out = set()
    for r in runs:
        if r[0] not in main and decides[r[0] - 1] == "prose":
            out.update(r)
    return out


# 🔴 K394d2 (design K394d §3 G): THE GROUPS OF A LIST - which heading, bold row or table column each list row stands
# under, so `check-exhibits` can set a petition's index beside its sections' evidence blocks (krokai/exhibit_index.py).
# Pure text: what a group's title names (a criterion or none) is decided there, with the matter's category. Measured
# on the real NIW letter's index (K394d §1): its groups are BOLD rows - «**Exhibit Z1 \- Published Material About ...**»
# over plain rows «Exhibit G1 \- ...» - and `exhibit_list` reads such a line as a row (Z-1 stood in CITED-NO-FILE «in the
# exhibit list»). So a bold-only row whose next row (blank lines skipped) is not bold-only is a group HEADING here - a
# member of no group - and stays a row in every older section; a list whose rows are all bold stays rows.
_GROUP_COL = re.compile(r"(?i)^\s*(?:criteri(?:on|a)|categor(?:y|ies)|section|tab|group|regulatory)\b")


def _group_title(line):
    t = re.sub(r"^#{1,6}\s*", "", _plain(line).strip()).strip()
    return t.rstrip(" :").strip() or t


def list_groups(text, series=None, listing=None, intro=None):
    """K394d2 (G-1..G-3): `([(line, id, group title or None, group line or None)], {heading-row line: its id},
    {group line: the group's raw text})` for the list rows `exhibit_list` reads in `text` (heading-rows left out). A
    row's group is the last line above it that is a heading (markdown #, bold-only), a lead-in ending «:», a short line
    or a heading-row - prose, blank, table and row lines leave it as it is (G-1); a table whose header has a «Criterion»
    / «Category» / «Section» / «Tab» / «Group» / «Regulatory» column (never its id column) gives each row that cell's
    text, an empty cell the row above's (G-2). A row K350 reads as an INTRODUCTION (right after argument prose -
    `introductions`) takes no group: it is the argument citing its exhibit, not the index. Measured on the real NIW
    letter read under eb1a (K394d2 arm A4): argument headings over one or two introduced rows («5. Judging the work of
    others ...», 1 id) became criterion groups - the only group of a criterion would have made every other exhibit its
    section declares «certain». `listing` / `intro`: `exhibit_list`'s and `introductions`' answers, when the caller has
    them."""
    entries, used = listing if listing is not None else exhibit_list(text, series)
    if not entries:
        return [], {}, {}
    if intro is None:
        intro = introductions(text, series, (entries, used))
    lines = (text or "").splitlines()
    role = [_line_role(ln, k + 1, used) for k, ln in enumerate(lines)]
    bold = [bool(_BOLD_ONLY.fullmatch(ln.strip())) for ln in lines]
    first = {}
    for n, eid, _al in entries:
        first.setdefault(n, eid)
    heads = {}
    for k in range(len(lines)):
        if k + 1 in used and bold[k]:
            j = k + 1
            while j < len(lines) and role[j] == "blank":
                j += 1
            if j < len(lines) and j + 1 in used and not bold[j]:
                heads[k + 1] = first.get(k + 1)
    col = {}                                     # a table row's line -> (title, group line, raw cell)  (G-2)
    k = 0
    while k < len(lines):
        if not lines[k].lstrip().startswith("|"):
            k += 1
            continue
        j = k
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            j += 1
        cells = [lines[n].strip().strip("|").split("|") for n in range(k, j)]
        hdr = [_plain(c).strip() for c in cells[0]]
        idc = next((c for c, h in enumerate(hdr) if _ID_HEADER.match(h)), None)
        gc = next((c for c, h in enumerate(hdr) if c != idc and _GROUP_COL.match(h)), None)
        if gc is not None:
            cur = None
            for n in range(k + 1, j):
                if _TABLE_SEP.match(lines[n]):
                    continue
                raw = cells[n - k][gc].strip() if gc < len(cells[n - k]) else ""
                t = _plain(raw).strip()
                if t and (cur is None or cur[0] != t):
                    cur = (t, n + 1, raw)
                if cur is not None:
                    col[n + 1] = cur
        k = j
    raws, at, cur = {}, {}, None
    for k, ln in enumerate(lines):
        if k + 1 in heads or role[k] in ("head", "lead", "short"):
            cur = (_group_title(ln), k + 1)
            raws[k + 1] = ln.strip()
        at[k + 1] = cur
    for t, gl, raw in col.values():
        raws[gl] = raw
    out = []
    for n, eid, _al in entries:
        if n in heads:
            continue
        g = (col[n][0], col[n][1]) if n in col else None if n in intro else at.get(n)
        out.append((n, eid, g[0] if g else None, g[1] if g else None))
    return out, heads, raws


def range_ids(text, series=None):
    """Every id a range names, both ends included: «Exhibits B-1 through B-5», «B-1 – B-5», «(K60-K66)» (🔴 K045 - the
    same letter on both ends, rising, at most RANGE_MAX apart; a part «V-67-1» or a date «A-12-2024» is not a range)."""
    act = {s.upper() for s in (DEFAULT_SERIES if series is None else series)}
    out = set()
    for _m, let, a, b, _w in _range_spans(text, act):
        out.update("%s-%d" % (let, k) for k in range(a, b + 1))
    return out | num_ranges(text)                           # K347: «Exhibits 61-64» -> 61 … 64


def id_spans(text, series=None):
    """[(start, end)] of every exhibit id and range this reader takes in `text` - list continuations included (K045e:
    `facts._masked` blanks exactly what `check-exhibits` reads, so «Exhibits Y42, Y43» leaves no fact digit behind)."""
    act = {s.upper() for s in (DEFAULT_SERIES if series is None else series)}
    return [(m.start(), m.end()) for _e, m in text_ids(text, series)] + \
        [(m.start(), m.end()) for m, _l, _a, _b, _w in _range_spans(text, act)]


# ------------------------------------------------------------------------------- form IDs

# Form references in text: "Form I-485", "Forms I-20", "Form G-1450", "Form ETA-9089"
FORM_TEXT_RE = re.compile(
    r"Forms?\s+((?:I|G|N|ETA)[-–—]?\d{2,5}[A-Z]?)", re.I)

# Form ID from filename: starts with form number pattern (case-insensitive)
FORM_FILE_RE = re.compile(
    r"^((?:I|G|N|ETA)[-–—]?\d{2,5}[A-Z]?)", re.I)


def canon_form(raw):
    """Canonicalize a form ID: uppercase, ensure hyphen after letter prefix."""
    s = raw.upper().replace("–", "-").replace("—", "-")
    if re.match(r"^[A-Z]{1,3}\d", s):
        m = re.match(r"^([A-Z]{1,3})(\d.*)$", s)
        if m:
            s = m.group(1) + "-" + m.group(2)
    return s


def forms_in_text(text):
    """Extract all form IDs from document text."""
    out = set()
    for m in FORM_TEXT_RE.finditer(text):
        out.add(canon_form(m.group(1)))
    return out


# ------------------------------------------------------------------------------- file reading

def _read_docx(path):
    """Extract text from a .docx file using only stdlib (zipfile + xml.etree).

    🔴 R77 (#335, agy31pro): runs are concatenated WITHOUT an invented separator, paragraphs
    with a newline. The old form space-joined every `<w:t>` piece, and Word freely splits a
    word across runs at a spell-check or formatting boundary - probe-proven: «Exhibit D-19»
    stored as `Exh` + `ibit D-19` came out as «Exh ibit D-19», so the ID regex never saw it
    and the reference silently vanished from the reconciliation. Word keeps real spaces
    INSIDE the runs; inventing one at every boundary breaks words instead of separating them.
    (grok420's «tables are dropped» half was wrong - `iter()` is recursive and reaches table
    cells; the paragraph walk below keeps that property, since `w:p` inside `w:tc` is found.)
    """
    try:
        import zipfile
        import xml.etree.ElementTree as ET
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        with zipfile.ZipFile(path) as z:
            with z.open("word/document.xml") as f:
                tree = ET.parse(f)
        paras = []

        def ptext(p):
            pieces = []
            for el in p.iter():
                if el.tag == ns + "t" and el.text:
                    pieces.append(el.text)
                elif el.tag in (ns + "tab", ns + "br", ns + "cr", ns + "ptab"):
                    # K128: a carriage return and an absolute-position tab separate words as a break and a tab do
                    pieces.append(" ")
                elif el.tag == ns + "noBreakHyphen":
                    pieces.append("-")           # K128: «Exhibit D‑19» typed with Ctrl+Shift+- is still D-19
            return "".join(pieces)

        # 🔴 K045: a table row is ONE line «| a | b |» - the exhibit list of a Word petition is a table, and a row read
        # as one line per cell lost which id stands in the «Exhibit» column (`exhibit_list`). Paragraphs keep their
        # order; content controls and other wrappers are walked into.
        def walk(node):
            for ch in node:
                if ch.tag == ns + "p":
                    t = ptext(ch)
                    if t:
                        paras.append(t)
                elif ch.tag == ns + "tbl":
                    for tr in ch.findall(ns + "tr"):
                        cells = [" ".join(t for t in (ptext(p) for p in tc.iter(ns + "p")) if t)
                                 for tc in tr.findall(ns + "tc")]
                        paras.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
                else:
                    walk(ch)
        walk(tree.getroot())
        return "\n".join(paras)
    except Exception as exc:
        # 🔴 R77 (#F-D, agy37flash MAJOR, probe-proven): a parse failure used to be swallowed to
        # "" and the petition's references vanished silently. zipfile and ElementTree are stdlib,
        # so any exception here is a parse problem (corrupt file, not-actually-a-.docx), not a
        # missing engine. Raise MissingReader with conversion advice so the caller lands it in
        # the loud "PETITION FILES NOT READ" section (F-D reconcile move below).
        raise MissingReader("corrupt or not a .docx (%s) - re-save it from Word "
                            "('Save As' .docx) and re-run" % type(exc).__name__)


# 🔴 R77 (F-D): text formats we read from directly; anything else is either sent to a reader
# (.docx/.pdf), refused loudly (.doc), or silently skipped by design (images, archives,
# spreadsheets — not petition text, do not open as soup and search).
_TEXT_EXTS = (".md", ".txt", ".markdown", ".htm", ".html")
# 🔴 K045d (2026-11-28): a Markdown export escapes punctuation - the I-140 letter's list lines read «Exhibit O2 \- Certified
# …» (858 of them; 369 in another document), its bullets «\- Exhibit …», its ranges «C12 \- C15». CommonMark 0.31.2 §2.4:
# any ASCII punctuation may be backslash-escaped and renders as itself; a backslash before anything else is a backslash,
# and an escaped backslash escapes nothing. A .md document is read as it renders - but «\|» stays: inside a table row
# it is the cell's own character, and the row splitter here is no GFM parser. (Code spans keep their backslashes in
# CommonMark; an exhibit id does not stand in code.) The filed I-485 petition holds no escape at all.
_MD_ESCAPE = re.compile(r"\\([!-/:-@\[-`{}~])")


def _read_text(path):
    """Text of a petition document. Empty string only for formats this tool does not handle;
    a HANDLED format that cannot be read raises `MissingReader` so the caller reports it loudly
    (R77 #334 - a silent "" here is how a PDF petition's references vanished; R77 F-D - a .doc
    silently returned "" and unknown binaries were decoded as soup and searched for IDs)."""
    low = path.lower()
    if low.endswith(".docx"):
        return _read_docx(path)                # raises MissingReader on a corrupt/not-a-docx file
    if low.endswith(".pdf"):
        from .readers import read_pdf
        return read_pdf(path)                  # raises MissingReader when no engine is installed
    if low.endswith(".doc"):
        # 🔴 R77 (#F-D, grokbuild + probe-proven): a binary Word file has no stdlib reader; the
        # old code silently returned "" and the references inside vanished from every count.
        # Loud beats lucky. The advice is one step: save as .docx once. Optional python-docx or
        # mammoth would not help — .doc needs antiword or a COM automation call, not those.
        raise MissingReader("legacy .doc has no stdlib reader - open in Word and 'Save As' "
                            ".docx once, then re-run.")
    if low.endswith(_TEXT_EXTS):
        try:
            text = io.open(path, encoding="utf-8", errors="replace").read()
        except Exception:
            return ""
        return _MD_ESCAPE.sub(r"\1", text) if low.endswith((".md", ".markdown")) else text
    # Everything else — images (.jpg/.png/.tif/…), archives (.zip/.7z/.rar), spreadsheets
    # (.xls/.xlsx/.pptx/…), unknown binaries — is not petition text and stays silently
    # skipped BY DESIGN. Do NOT open with errors="replace" and search: probe-proven with a
    # .sqlite file, an unknown binary decoded that way hit an exhibit ID by luck and blessed
    # a wrong file (R77 F-D, agy31pro finding on the soup-search shape).
    return ""


# ------------------------------------------------------------------------------- scanning

def scan_exhibit_dir(root, series=None):
    """Walk an exhibit directory tree and extract exhibit IDs from filenames.

    Returns:
        files: dict mapping canonical exhibit ID to list of full file paths
        problems: list of (kind, path) tuples for files with issues
    """
    if series is None:
        series = DEFAULT_SERIES
    files = {}
    problems = []
    if not os.path.isdir(root):
        return files, problems
    declared = declared_series(root)
    active = {s.upper() for s in series} | declared
    for dp, dirs, fns in os.walk(root, onerror=walk_error):
        dirs.sort()
        for fn in sorted(fns):
            full = os.path.join(dp, fn)
            ext = os.path.splitext(fn)[1].lower()
            if ext not in DOC_EXTS:
                continue
            if _is_tool_output(full):
                continue                     # a sidecar beside its PDF is not a second exhibit
            got = name_id(fn, active)
            if not got:
                problems.append(("NO-ID", full))
                continue
            eid, typed = got[0], got[1]
            letter = eid.split("-")[0]
            # 🔴 K092: a code-shaped NAME (H-1, J-1, L-1, F-2, G-28) is an exhibit when the package itself uses the
            # series. The filed I-485 package holds 18 such files (J-1, J-2, L-1, H-1, 12 parts of H-2), the I-140
            # package 10 (F-2, F-3, G-28, H-1, H-2) - all 28 were dropped as NOT-EXHIBIT with no line in the report.
            # A forms folder declares no series, so «G-1450.pdf» there stays a form (and is listed).
            if letter in DOC_SERIES or (eid in NOT_EXHIBIT and letter not in declared):
                problems.append(("NOT-EXHIBIT", full))
                continue
            files.setdefault(eid, []).append(full)
            if typed.upper() in LOOKALIKE:
                problems.append(("LOOKALIKE", full))
            if ACTION_RE.search(fn):
                problems.append(("ACTION-MARKER", full))
    return files, problems


def with_recorded(files, problems, recorded, root):
    """K403: `scan_exhibit_dir`'s (files, problems) for the folder `root` with the exhibit ids the evidence record gives
    its files (`evidence.recorded_ids`: {absolute path: id}). A recorded file answers for its recorded id
    whatever its name - a NO-ID or NOT-EXHIBIT name included. A file whose NAME reads another id than its record
    answers for NEITHER and is returned in `conflicts` [(path, recorded id, the name's id)]: one of the two is stale
    (a renumbering by rename, an id given to the wrong file), and an exhibit read under the wrong id passes a quotation
    against the wrong document - krokai says so instead of choosing. Returns (files, problems, conflicts)."""
    if not recorded:
        return files, problems, []
    top = os.path.normcase(os.path.abspath(root))
    mine, real = {}, {}
    for p, e in recorded.items():
        k = os.path.normcase(os.path.abspath(p))
        if k == top or k.startswith(top.rstrip(os.sep) + os.sep):
            mine[k], real[k] = e, p
    if not mine:
        return files, problems, []
    named = {}
    for eid, ps in files.items():
        for p in ps:
            named[os.path.normcase(os.path.abspath(p))] = eid
    out = {eid: list(ps) for eid, ps in files.items()}
    probs, conflicts = [], []
    for kind, p in problems:
        k = os.path.normcase(os.path.abspath(p))
        if kind in ("NO-ID", "NOT-EXHIBIT") and k in mine:
            continue                                   # the record names it: an exhibit now (added below)
        probs.append((kind, p))
    paths = {os.path.normcase(os.path.abspath(p)): p for ps in files.values() for p in ps}
    paths.update({os.path.normcase(os.path.abspath(p)): p for _kind, p in problems})
    for k, rid in sorted(mine.items()):
        nid = named.get(k)
        p = paths.get(k) or real[k]                    # the walk's spelling of the path, else the record's
        if nid is None:
            out.setdefault(rid, []).append(p)
        elif nid != rid:
            out[nid] = [q for q in out.get(nid, []) if os.path.normcase(os.path.abspath(q)) != k]
            if not out[nid]:
                del out[nid]
            conflicts.append((p, rid, nid))
            probs.append(("ID-CONFLICT", p))
    return out, probs, conflicts


def scan_form_dir(root):
    """Walk a forms directory and extract form IDs from filenames.

    Returns:
        files: dict mapping canonical form ID to list of full file paths
        problems: list of (kind, path) tuples
    """
    files = {}
    problems = []
    if not os.path.isdir(root):
        return files, problems
    for dp, dirs, fns in os.walk(root, onerror=walk_error):
        dirs.sort()
        for fn in sorted(fns):
            full = os.path.join(dp, fn)
            # 🔴 R77 (#347, goog37flash): this walker had NO extension filter, so
            # `I-485.forms.txt` - this toolkit's own field dump, named after the form it dumps -
            # registered as a second copy of the form, and so did every sidecar JSON. Same
            # DOC_EXTS gate as the exhibit walker, the sentinel test for stamped output, and a
            # name-suffix skip for dumps written before the stamp existed.
            ext = os.path.splitext(fn)[1].lower()
            if ext not in DOC_EXTS:
                continue
            if fn.lower().endswith(".forms.txt") or _is_tool_output(full):
                continue
            m = FORM_FILE_RE.match(fn)
            if not m:
                problems.append(("NO-FORM-ID", full))
                continue
            fid = canon_form(m.group(1))
            files.setdefault(fid, []).append(full)
    return files, problems


def _companions(on_disk, problems, derived):
    """🔴 K394c2 (K394b D4, «M3»): which files of each exhibit id the evidence record derives from an original - the
    map `evidence.companions` builds, passed in by the caller: `evidence` imports this module, so this module never
    imports `evidence` (E-1526, the K194 ratchet). Returns a dict:
    rows {id: [{path, kind, of, root, certificate, certificate_pages}]} - each companion, in the record's spelling;
    members {id: normcased paths} - out of the DUPLICATE grouping, which reads the rest as before;
    groups {id: [(kind, [paths])]} - derived files of one original and one kind: two versions of one document;
    translations {id: [paths]} - the record's translations, read beside a file only its NAME calls a translation;
    drop - normcased paths of certificates that leave FILES WITHOUT RECOGNIZED EXHIBIT ID (each stands under its
    translation's exhibit); elsewhere [(certificate, translation, the translation's id, the id the certificate's name
    reads)] - a certificate named with another id stays where its name puts it, and is named."""
    out = {"rows": {}, "members": {}, "groups": {}, "translations": {}, "drop": set(), "elsewhere": []}
    if not derived or not derived.get("derived"):
        return out

    def nk(p):
        return os.path.normcase(os.path.abspath(p))
    ders = {nk(p): r for p, r in derived["derived"].items()}
    shown = {nk(p): s for p, s in (derived.get("shown") or {}).items()}
    inside = {nk(p): pg for p, pg in (derived.get("inside") or {}).items()}
    idof, at = {}, {}
    for eid, paths in on_disk.items():
        for x in paths:
            idof.setdefault(nk(x), eid)
            at.setdefault(nk(x), x)
    noid = {nk(p) for k, p in problems if k == "NO-ID"}
    cert_of = {}
    for c, t in sorted((nk(c), nk(t)) for c, t in (derived.get("certificates") or {}).items()):
        teid = idof.get(t)
        if teid is None or t not in ders:
            continue                                   # its translation is read under no id here: as before
        ceid = idof.get(c)
        if ceid is None and c in noid:
            out["drop"].add(c)
        elif ceid == teid:
            out["members"].setdefault(teid, set()).add(c)
        else:
            if ceid is not None:
                out["elsewhere"].append((shown.get(c, at.get(c, c)), shown.get(t, at[t]), teid, ceid))
            continue
        cert_of[t] = shown.get(c, c)
    groups = {}
    for x, eid in sorted(idof.items()):
        r = ders.get(x)
        if r is None:
            continue
        out["members"].setdefault(eid, set()).add(x)
        out["rows"].setdefault(eid, []).append({
            "path": shown.get(x, at[x]), "kind": r["kind"], "of": shown.get(nk(r["parent"]), r["parent"]),
            "root": shown.get(nk(r["root"]), r["root"]), "certificate": cert_of.get(x, ""),
            "certificate_pages": inside.get(x)})
        if r.get("group"):
            groups.setdefault((eid, r["group"]), (r["kind"], []))[1].append(at[x])
        if r["kind"] == "translation":
            out["translations"].setdefault(eid, []).append(at[x])
    for (eid, _g), (kind, paths) in sorted(groups.items()):
        if len(paths) > 1:
            out["groups"].setdefault(eid, []).append((kind, paths))
    return out


_NO_ID = {"NO-ID": "no exhibit id", "NOT-EXHIBIT": "a form or visa code, no exhibit id",
          "ID-CONFLICT": "the record and the name read different ids"}


def _upload_rows(exhibit_dirs, on_disk, derived, drop=(), others=()):
    """🔴 K394e (K394b D5): the exhibit files `uploads.look` names for an online filing - each with its id, its path
    inside its exhibit folder («shown») and, for a file the evidence record derives from an original (a labelled copy,
    the file actually uploaded: +1 013 bytes on the copy measured by K394), that original («of», «kind»). A reading aid
    named like the PDF beside it is counted, never named (`uploads.sidecars`). `others` - (kind, path) of the files
    krokai reads no exhibit id for (NO-ID, NOT-EXHIBIT, ID-CONFLICT): on the real packages measured, 23 of the 70 files
    over 12 582 912 bytes were such PDFs (a portfolio, a file named without its id), so a PDF or an image of them is
    looked at too; any other file of them is counted (a note beside the package is no upload). Returns (rows,
    reading aids skipped, files with no id that are no PDF or image)."""
    from . import uploads as UP

    def nk(p):
        return os.path.normcase(os.path.abspath(p))
    tops = sorted(((nk(d), d) for d in exhibit_dirs if os.path.isdir(d)), key=lambda t: -len(t[0]))

    def shown(p):
        k = nk(p)
        for t, d in tops:
            if k == t or k.startswith(t.rstrip(os.sep) + os.sep):
                return (os.path.basename(os.path.normpath(d)) + "/" + os.path.relpath(p, d)).replace(os.sep, "/")
        return os.path.basename(p)
    ders, idof = {}, {}
    for eid, ps in on_disk.items():
        for p in ps:
            idof.setdefault(nk(p), eid)
    for p, r in ((derived or {}).get("derived") or {}).items():
        ders[nk(p)] = (r["kind"], r["parent"])
    paths = [(eid, p) for eid, ps in on_disk.items() for p in ps]
    for c, t in sorted(((derived or {}).get("certificates") or {}).items()):
        ders.setdefault(nk(c), ("certificate", t))
        if nk(c) in drop and nk(t) in idof:
            paths.append((idof[nk(t)], c))                 # a certificate with no id of its own: its translation's
    aids = UP.sidecars([p for _e, p in paths])

    def order(row):
        eid, p = row
        up = ders.get(nk(p))
        return (id_key(eid), shown(up[1]) if up else shown(p), 1 if up else 0, shown(p))
    rows, seen, skipped = [], set(), 0
    for eid, p in sorted(paths, key=order):
        if nk(p) in seen:
            continue
        seen.add(nk(p))
        if p in aids:
            skipped += 1
            continue
        f = UP.look(p)
        if f is None:
            continue
        up = ders.get(nk(p))
        f.update({"path": p, "shown": shown(p), "id": eid, "kind": up[0] if up else None,
                  "of": shown(up[1]) if up else None})
        rows.append(f)
    plain = 0
    for kind, p in sorted(others, key=lambda kp: shown(kp[1])):
        if kind not in _NO_ID or nk(p) in seen or nk(p) in drop:
            continue
        seen.add(nk(p))
        if UP.kind_of(p)[0] not in ("pdf", "jpeg", "tiff"):
            plain += 1
            continue
        f = UP.look(p)
        if f is None:
            continue
        up = ders.get(nk(p))
        f.update({"path": p, "shown": shown(p), "id": _NO_ID[kind], "kind": up[0] if up else None,
                  "of": shown(up[1]) if up else None})
        rows.append(f)
    return rows, skipped, plain


def exhibits_on_disk(exhibit_dirs, series=None, recorded=None):
    """({exhibit id: [paths]}, [problems]) of exhibit folders alone, no petition read - the evidence record's ids beside
    the file names (K403). One home for step [18] (`upload_findings`) and K439z4's list of the exhibits no section
    declares (`criteria._undeclared_lines`)."""
    on_disk, problems = {}, []
    for d in exhibit_dirs:
        if not os.path.isdir(d):
            continue
        files, probs = scan_exhibit_dir(d, series if series is not None else DEFAULT_SERIES)
        files, probs, _clash = with_recorded(files, probs, recorded, d)
        for eid, paths in files.items():
            on_disk.setdefault(eid, []).extend(paths)
        problems.extend(probs)
    return on_disk, problems


def upload_findings(exhibit_dirs, series=None, recorded=None, derived=None):
    """K394e: `_upload_rows` over exhibit folders alone, no petition read - `close` / `next` step [18] (`matter.py`)."""
    on_disk, problems = exhibits_on_disk(exhibit_dirs, series, recorded)
    comp = _companions(on_disk, problems, derived)
    return _upload_rows(exhibit_dirs, on_disk, derived, comp["drop"], problems)


# ------------------------------------------------------------------------------- reconcile

def reconcile(petition_paths, exhibit_dirs, form_dirs=None, series=None, out=None, recorded=None, derived=None,
              index=None, uploads=False):
    """Cross-check petition references against exhibit/form directories.

    Args:
        petition_paths: list of paths to petition documents (.md, .txt, .docx)
        exhibit_dirs: list of paths to exhibit directories
        form_dirs: optional list of paths to form directories
        series: exhibit series letters (default: DEFAULT_SERIES)
        out: optional path to write the report
        recorded: K403 - the exhibit ids the matter's evidence record gives its files (`evidence.recorded_ids`); the
            caller in a matter passes them, so a file named by a camera answers for its recorded id
        derived: K394c2 - the files the evidence record derives from an original (`evidence.companions`); passed by
            `check-exhibits` alone: a labelled copy, a translation and its certificate are companions of their
            original's exhibit, out of DUPLICATE and of FILES WITHOUT RECOGNIZED EXHIBIT ID; without it (or with no
            derive line) every section reads as before
        index: K394d2 - a callable `index(ctx) -> (lines, data)` (`exhibit_index.section`, injected by
            `check-exhibits` and step [17]: this module knows no category, no section and no evidence record); called
            after the EXHIBIT LIST section only when the documents print a list, its lines into the report, its data
            into «criterion_index». Without it (`check`'s own exhibit pass) no key and no line changes
        uploads: K394e - `check-exhibits` passes True: the section «FOR AN ONLINE FILING» names each exhibit file
            outside what USCIS's upload tips ask (`uploads.py`: size, type by its bytes, encryption) and the result
            gains «uploads»; nothing is printed when no file is named. `check`'s own pass leaves it False

    Returns:
        dict with keys: cited_no_file, file_no_cite, duplicates, matched,
                        form_cited_no_file, form_file_no_cite, form_matched,
                        problems, report_lines
    """
    if series is None:
        series = DEFAULT_SERIES
    L = []

    def say(s=""):
        L.append(s)

    say("# Exhibit / Form reconciliation: documents vs. disk")
    say("")
    # 🔴 K092: the series the exhibit folders declare themselves (`declared_series`) are read in the petition's text
    # too - a bare «Y-3» in an exhibit table cites the I-140 package's series Y.
    declared = set()
    for d in exhibit_dirs:
        declared |= declared_series(d)
    active = {s.upper() for s in series} | declared
    looks = collections.Counter()

    # --- read petition documents ---
    cited = set()
    cited_forms = set()
    per_doc = {}
    per_doc_forms = {}
    docs_read = 0
    # 🔴 R77 (#334): a petition file this tool SHOULD read but could not is a report row, never
    # a silent zero. The mixed-folder case is the dangerous one: with one readable .md beside
    # three unreadable PDFs, `docs_read` was 1, the REFUSED guard below stayed quiet, and every
    # reference living only in the PDFs was simply absent from the reconciliation.
    unread = []
    listed, argued, aliases = {}, {}, {}
    introduced = {}                     # K350: document -> list rows that introduce their exhibit in the argument
    grouped = {}                        # K394d2: document -> `list_groups`, read only when an index callable is given
    list_rows, pending = {}, {}         # K394f2: document -> list rows (introductions aside) / of them still «(pending)»

    def _take(fp, fn):
        nonlocal docs_read
        if _is_tool_output(fp):
            return
        try:
            text = _read_text(fp)
        except MissingReader as exc:
            unread.append((fn, str(exc).splitlines()[0]))
            return
        if not text:
            low = fp.lower()
            if low.endswith(".pdf"):
                unread.append((fn, "the PDF has no usable text layer (a scan?) - OCR it, "
                                   "or supply the petition as .docx/.md"))
            elif low.endswith(".docx"):
                # 🔴 R77 (F-D move 3): mirror the .pdf branch. The old code only rowed the
                # .pdf side of empty-text; a valid-but-empty .docx (empty document.xml) fell
                # through as a silent zero, so its supposed refs simply were not counted.
                unread.append((fn, "the .docx produced no text - empty document or extraction "
                                   "failure; re-save it from Word and re-run"))
            return
        found = text_ids(text, active)
        # 🔴 K045: the exhibit LIST this document prints, and the ids its sentences cite (the list lines blanked)
        entries, list_lines = exhibit_list(text, active)
        # 🔴 K350: a run of rows right after a paragraph of the argument introduces its exhibits there - cited AND listed
        intro = introductions(text, active, (entries, list_lines))
        if index is not None and entries:
            grouped[fn] = list_groups(text, active, (entries, list_lines), intro)
        # 🔴 K394f2 (design K394f F3 / F8): the rows that read as an index - `petition index` drafts none beside them, a
        # free-title list included ([17] reads such a list «absent») - and those whose description is still «(pending)»
        rows_n = {n for n, _e, _a in entries if n not in intro}
        if rows_n:
            list_rows[fn] = len(rows_n)
            lns = text.splitlines()
            wait = sum(1 for n in rows_n if 0 < n <= len(lns) and PENDING_ROW.search(lns[n - 1]))
            if wait:
                pending[fn] = wait
        # 🔴 K045d: an id the list names is a reference too - a cell «Y69» under a column headed «Exhibit» is read by
        # the list alone (the header is its context word), and its file was «listed» and «not cited» at once
        refs = {eid for eid, _m in found} | range_ids(text, active) | {e for _n, e, _a in entries}
        for n, eid, al in entries:
            listed.setdefault(eid, set()).add(fn)
            for a in al:
                aliases.setdefault(eid, set()).add(a)
                aliases.setdefault(a, set()).add(eid)
            if n in intro:
                for e in [eid] + list(al):
                    argued.setdefault(e, set()).add(fn)
        if intro:
            introduced[fn] = len(intro)
        body = "\n".join("" if k + 1 in list_lines and k + 1 not in intro else ln
                         for k, ln in enumerate(text.splitlines()))
        for eid in {e for e, _m in text_ids(body, active)} | range_ids(body, active):
            argued.setdefault(eid, set()).add(fn)
        for eid, m in found:
            typed = m.groupdict().get("let") or ""
            if typed.upper() in LOOKALIKE:
                looks[(fn, typed, eid)] += 1
        frefs = forms_in_text(text)
        per_doc[fn] = refs
        per_doc_forms[fn] = frefs
        cited.update(refs)
        cited_forms.update(frefs)
        docs_read += 1

    for p in petition_paths:
        if os.path.isdir(p):
            for fn in sorted(os.listdir(p)):
                fp = os.path.join(p, fn)
                if os.path.isfile(fp):
                    _take(fp, fn)
        elif os.path.isfile(p):
            _take(p, os.path.basename(p))

    say("petition documents read: **%d**" % docs_read)
    if per_doc:
        for fn in sorted(per_doc):
            say("  - `%s` — %d exhibit refs, %d form refs"
                % (fn, len(per_doc[fn]), len(per_doc_forms.get(fn, set()))))
    say("")

    if unread:
        say("## 🔴 PETITION FILES NOT READ — %d" % len(unread))
        say("")
        say("References inside these files are INVISIBLE to every count below. A zero here is "
            "an artifact of the reader, not a fact about the filing.")
        say("")
        for fn, why in unread:
            say("* `%s` — %s" % (fn, why))
        say("")

    if docs_read == 0:
        say("## REFUSED: no petition documents read")
        say("")
        say("Zero documents read means zero references found, which means zero defects — ")
        say("but that is an artifact of empty input, not a measurement. Check the paths.")
        return {"report_lines": L, "refused": True, "unread": unread}

    say("exhibit IDs cited in petitions: **%d**" % len(cited))
    say("form IDs cited in petitions: **%d** — %s" % (
        len(cited_forms), ", ".join(sorted(cited_forms)) or "none"))
    say("")

    # --- scan exhibit directories ---
    on_disk = {}
    all_problems = []
    conflicts = []
    for d in exhibit_dirs:
        say("exhibit directory: `%s`" % d)
        if not os.path.isdir(d):
            say("  (does not exist)")
            continue
        files, problems = scan_exhibit_dir(d, series)
        files, problems, clash = with_recorded(files, problems, recorded, d)     # K403: the record's ids
        conflicts.extend(clash)
        for eid, paths in files.items():
            on_disk.setdefault(eid, []).extend(paths)
        all_problems.extend(problems)
    total_exhibit_files = sum(len(v) for v in on_disk.values())
    say("exhibit files on disk: **%d** files in **%d** exhibit IDs" % (
        total_exhibit_files, len(on_disk)))
    if recorded:
        say("exhibit ids the evidence record gives its files: **%d** (`krokai evidence add <file> --exhibit <id>`)"
            % len(recorded))
    if conflicts:
        say("")
        say("## 🟡 EXHIBIT ID: THE RECORD AND THE FILE NAME DISAGREE — %d" % len(conflicts))
        say("")
        say("Each file below answers for NEITHER id until one of them changes: an exhibit read under a stale id would "
            "be compared with the wrong document. Give the file its id again (`krokai evidence add <file> --exhibit "
            "<id> --apply`), or rename the file.")
        say("")
        for p, rid, nid in conflicts:
            say("* `%s` — the record: %s · its name: %s" % (os.path.basename(p), rid, nid))
    extra = sorted(declared - {s.upper() for s in series})
    if extra:
        say("series read because the exhibit folders use them (not in krokai's default list): **%s**"
            % ", ".join(extra))
    say("")

    # --- scan form directories ---
    form_on_disk = {}
    if form_dirs:
        for d in form_dirs:
            say("form directory: `%s`" % d)
            if not os.path.isdir(d):
                say("  (does not exist)")
                continue
            files, problems = scan_form_dir(d)
            for fid, paths in files.items():
                form_on_disk.setdefault(fid, []).extend(paths)
            all_problems.extend(problems)
        say("form files on disk: **%d** files in **%d** form IDs" % (
            sum(len(v) for v in form_on_disk.values()), len(form_on_disk)))
        say("")

    # --- K394c2 (M3): the files the evidence record derives from an original are its exhibit's companions ---
    comp = _companions(on_disk, all_problems, derived)
    if comp["drop"]:
        all_problems = [(k, p) for k, p in all_problems
                        if not (k == "NO-ID" and os.path.normcase(os.path.abspath(p)) in comp["drop"])]

    # --- K324: most exhibit files carry no id - said FIRST ---
    # 🔴 K324 (2026-12-14): on a real EB-1A package no file name carried an id this reader takes, and the report opened
    # with a «cited, no file - the class that costs a filing» line for every exhibit the petition cites; the cause stood
    # far below, under FILES WITHOUT RECOGNIZED EXHIBIT ID. On a real EB-2 NIW package (files named
    # by a camera and a scanner) the agent's own file -> exhibit map was the only place the truth stood, and krokai's
    # advice «name the exhibit folder» had nothing to read (private records K316d, K316e, K324). When the files without
    # an id are as many as the files with one, the reader is blind to the package: that is said before any list.
    no_id = [p for k, p in all_problems if k == "NO-ID"]
    if no_id and len(no_id) >= total_exhibit_files:
        say("## 🔴 EXHIBIT FILES WITHOUT AN ID KROKAI READS — %d of %d" % (len(no_id), len(no_id) + total_exhibit_files))
        say("")
        say("krokai cannot tell which exhibit these files are, so a «cited, no file» line below may be one of them, and "
            "no exhibit they hold was compared. Name COPIES of the files the way the petition cites them - «Exhibit "
            "A-1 - title.pdf», «Exhibit 12 - title.pdf» - from your own file -> exhibit map if you made one (krokai "
            "reads ids from file names and from the evidence record, never from a table), or record each file's id "
            "without renaming it: `krokai evidence add <file> --exhibit A-1 --apply`; then run again. The files: FILES "
            "WITHOUT RECOGNIZED EXHIBIT ID, below.")
        say("")

    # --- exhibits: cited but no file ---
    _idkey = id_key                                          # K347: numbered ids after the lettered, in number order

    cited_no_file = cited - set(on_disk)
    # 🔴 K045: «X-13 (= P-07)» in an exhibit list - a file under either id serves both
    alias_ok = {e: sorted(a for a in aliases.get(e, ()) if a in on_disk) for e in cited_no_file}
    alias_ok = {e: v for e, v in alias_ok.items() if v}
    cited_no_file -= set(alias_ok)
    say("## CITED-NO-FILE: referenced in petition, no file on disk — %d" % len(cited_no_file))
    say("")
    if cited_no_file:
        say("The adjudicator follows the reference and finds nothing. This is the class that "
            "costs a filing.")
        say("")
        for eid in sorted(cited_no_file, key=_idkey):
            who = sorted(d for d, ss in per_doc.items() if eid in ss)
            # K347: a number cited where the package's files carry a series letter - «Exhibit Q12-1, Exhibit 12-2»
            twins = sorted(e for e in on_disk if is_num_id(eid) and re.fullmatch(r"[A-Z]-" + re.escape(eid), e))
            say("* **%s** — cited in: %s%s%s" % (eid, ", ".join(who),
                                                " · in the exhibit list" if eid in listed else "",
                                                " · on disk as %s: a series letter left out?" % ", ".join(twins)
                                                if twins else ""))
    else:
        say("*(none)*")
    if alias_ok:
        say("")
        say("Answered by an alias the exhibit list names («X-13 (= P-07)»): %s"
            % ", ".join("%s → %s" % (e, "/".join(v)) for e, v in sorted(alias_ok.items(), key=lambda t: _idkey(t[0]))))
    say("")

    # --- exhibits: file exists but not cited ---
    file_no_cite = {e for e in set(on_disk) - cited if not any(a in cited for a in aliases.get(e, ()))}
    say("## FILE-NO-CITE: file exists, not referenced in any petition document — %d"
        % len(file_no_cite))
    say("")
    if file_no_cite:
        say("Not a defect by itself — may be a supporting document or a forgotten argument. "
            "A human decides.")
        say("")
        for eid in sorted(file_no_cite, key=lambda s: (s[0], int(re.sub(r"\D", "", s[2:]) or "0"), s)):
            paths = on_disk[eid]
            say("* **%s** — %s" % (eid, os.path.basename(paths[0])))
    else:
        say("*(none)*")
    say("")

    # --- the exhibit LIST against the sentences and the disk (K045) ---
    listed_pool = set(listed) | {a for e in listed for a in aliases.get(e, ())}
    argued_pool = set(argued) | {a for e in argued for a in aliases.get(e, ())}
    listed_not_cited, cited_not_listed, file_not_listed = [], [], []
    cover, partial = 0, False
    crit_index = None
    if listed:
        listed_not_cited = sorted((e for e in listed if not _covered(e, argued_pool)
                                   and not any(_covered(a, argued_pool) for a in aliases.get(e, ()))), key=_idkey)
        cited_not_listed = sorted((e for e in argued if not _covered(e, listed_pool)), key=_idkey)
        file_not_listed = sorted((e for e in on_disk if not _covered(e, listed_pool)), key=_idkey)
        cover = len(on_disk) - len(file_not_listed)
        partial = bool(on_disk) and cover < LIST_COVER_MIN * len(on_disk)
        docs_l = collections.Counter(d for v in listed.values() for d in v)
        say("## EXHIBIT LIST — %d ids listed (a table column headed «Exhibit» / «Ex.» / «No.», or lines "
            "«Exhibit B-3 - …»)" % len(listed))
        say("")
        say("in: %s" % ", ".join("`%s` (%d)" % (d, n) for d, n in sorted(docs_l.items())))
        say("A part and its whole count as one exhibit here («H-10a» / «H-10»), and so do two ids the list "
            "joins with «=».")
        if introduced:
            say("%d row(s) «Exhibit B-3 - …» stand right after a paragraph of the argument (%s): each introduces its "
                "exhibit where the argument relies on it, so its id counts as cited in a sentence - and stays in the "
                "list. A row under a heading, and every row of a document's main list, reads as the list."
                % (sum(introduced.values()), ", ".join("`%s` %d" % kv for kv in sorted(introduced.items()))))
        say("")
        for title, ids, why in (
                ("LISTED, NEVER CITED IN A SENTENCE", listed_not_cited,
                 "The list promises the exhibit and no sentence of the argument uses it: supporting material, dead "
                 "weight, or an argument that lost its exhibit (a renumbering slip lands here). A human decides."),
                ("CITED IN A SENTENCE, NOT IN THE EXHIBIT LIST", cited_not_listed,
                 "The officer looks the exhibit up in the list and does not find it."),
                ("FILE NOT IN THE EXHIBIT LIST", file_not_listed,
                 "A file in the package that the list never announces.")):
            say("## %s — %d" % (title, len(ids)))
            say("")
            if ids and partial and ids is file_not_listed:
                say("The list names %d of the %d exhibit ids on disk (%d %%): a partial list - an enclosure list, one "
                    "stage of a larger package. Its gaps are the package's, not the list's, so they are not itemised "
                    "here: FILE-NO-CITE above names every file no document cites, and the section before this one "
                    "every cited id the list leaves out." % (cover, len(on_disk), 100 * cover // len(on_disk)))
            elif ids:
                say(why)
                say("")
                say(_runs(ids))
            else:
                say("*(none)*")
            say("")
        # K394d2: the list's groups against the petition's sections - lines only where a group names a criterion
        if index is not None:
            got = index({"groups": grouped, "series": active, "aliases": aliases, "on_disk": set(on_disk),
                         "cover": cover, "partial": partial, "pending": dict(sorted(pending.items()))})
            if got:
                for ln in got[0]:
                    say(ln)
                crit_index = got[1]
    else:
        say("## EXHIBIT LIST — none found")
        say("")
        say("No table column headed «Exhibit» / «Ex.» / «No.» and no line «Exhibit B-3 - …» in the documents: the "
            "list checks (listed but never cited, cited but not listed, file not listed) did NOT run.")
        say("")

    # --- duplicates (multiple files, no part suffix) ---
    # 🔴 R77 (#346, kimik3/grokbuild, probe-proven): the part suffix is searched AFTER the
    # exhibit ID, never across the whole name. `PART_RE` on the full basename matched the
    # exhibit's OWN number - `B-03 old.pdf` "has a part suffix" via `-03` - so `all(...)` was
    # true for every set of files that spell their ID with a hyphen, and this class had never
    # once fired. Position is the key, the R51 lesson: the same characters mean a part suffix
    # after the ID and the ID itself before it.
    def _part_after_id(x):
        b = os.path.basename(x)
        # 🔴 R77 (#F-F, grokbuild MINOR, probe-proven): the file was ADMITTED via
        # `id_re.search(fn[:50])` at :234 (ID mid-name), but here `dup_re.match` fails on the
        # same name and the WHOLE basename is scanned - so «B-03 old.pdf»'s own «-03» matched
        # `PART_RE` and duplicates were silently excluded. Mirror the admission logic: locate
        # the ID the same way, search AFTER its end. Whole-name only when no ID is found at
        # all. Position is the invariant (R51: same characters mean a part suffix AFTER the ID
        # and the ID itself BEFORE it).
        # 🔴 K092: the id reader now takes «V-67-1» whole (part 1 of V-67) - its part group IS the part suffix.
        got = name_id(b, active)
        m = got[2] if got else None
        if m is not None and m.groupdict().get("part"):
            return True
        return bool(PART_RE.search(b[m.end():] if m else b))

    # 🔴 K324 (2026-12-14): a document in a foreign language is filed with its English translation - «Any document
    # containing foreign language submitted to USCIS shall be accompanied by a full English language translation which
    # the translator has certified as complete and accurate» (8 CFR 103.2(b)(3), eCFR, read 2026-12-14) - and packages
    # name the pair «Exhibit T12.pdf» + «Exhibit T12 EN.pdf» (or «…_EN (1).pdf»). Measured on two real packages (private
    # census K324), nearly every DUPLICATE group was such a pair: one exhibit, two documents, never two versions. A
    # file whose name after the id carries a translation marker (TRANSLATION_RE) is counted apart from the originals; a
    # duplicate is two originals - or two translations - without part suffixes.
    def _translated(x):
        b = os.path.splitext(os.path.basename(x))[0]
        got = name_id(b, active)
        return bool(TRANSLATION_RE.search(b[got[2].end():] if got else b))

    # 🔴 K394c2 (K394b D4, «M3»): a file the evidence record DERIVES from an original - a labelled copy, a
    # translation, its certificate - is a companion of the exhibit, never a second version of it: K394's probe read 7
    # of 7 ids «DUPLICATE», each original beside the copy `labels add` had made and the record had linked. The name
    # rule below reads the REST as before; two derived files of one original and one kind are still two versions, and
    # so is a recorded translation beside a file only its name calls a translation. No record: the rest is every file.
    def _nk(x):
        return os.path.normcase(os.path.abspath(x))

    def _rest(k, paths):
        mem = comp["members"].get(k, ())
        return [x for x in paths if _nk(x) not in mem]

    def _sides(k, paths):
        rest = _rest(k, paths)
        right = [x for x in rest if _translated(x)]
        sides = [[x for x in rest if not _translated(x)], right] + [g for _kd, g in comp["groups"].get(k, ())]
        if right and comp["translations"].get(k):
            sides.append(right + comp["translations"][k])
        return [s for s in sides if len(s) > 1 and not all(_part_after_id(x) for x in s)]

    duplicates = {}
    for k, v in on_disk.items():
        hit = _sides(k, v) if len(v) > 1 else []
        if hit:
            mine = {_nk(x) for s in hit for x in s}
            mem = comp["members"].get(k, ())
            duplicates[k] = [x for x in v if _nk(x) not in mem or _nk(x) in mine]
    pairs = sorted((k for k, v in on_disk.items() if k not in duplicates and len(_rest(k, v)) > 1 and
                    any(_translated(x) for x in _rest(k, v)) and not all(_translated(x) for x in _rest(k, v))),
                   key=_idkey)
    say("## DUPLICATE: one ID, multiple files without part suffix (_1, _2) — %d" % len(duplicates))
    say("")
    if comp["rows"]:
        say("%d exhibit(s) hold files the evidence record derives from an original (`krokai evidence derive`: a "
            "labelled copy, a translation and its certificate, an excerpt ...) - companions of that original, one "
            "exhibit, not counted here:" % len(comp["rows"]))
        for k in sorted(comp["rows"], key=_idkey):
            rows = comp["rows"][k]
            parts = []
            for top in sorted({r["root"] for r in rows}):
                bits = []
                for r in sorted((r for r in rows if r["root"] == top), key=lambda r: r["path"]):
                    s = "%s `%s`" % (r["kind"], r["path"])
                    if r["of"] != top:
                        s += " (of `%s`)" % r["of"]
                    if r["certificate"]:
                        s += ", its certificate `%s`" % r["certificate"]
                    elif r["certificate_pages"] is not None:
                        s += ", its certificate %s" % ("on pages %s of it" % r["certificate_pages"]
                                                       if r["certificate_pages"] else "inside it")
                    bits.append(s)
                parts.append("of `%s`: %s" % (top, " · ".join(bits)))
            say("* **%s** — %s" % (k, "; ".join(parts)))
        for c, t, te, ce in comp["elsewhere"]:
            say("* `%s` — the evidence record names it the translator's certificate of `%s` (exhibit %s); its name "
                "reads exhibit %s, so it is counted there" % (c, t, te, ce))
        say("")
    if pairs:
        say("%d exhibit(s) hold an original and its translation (a name marked «EN» / «translation» after the id): "
            "one exhibit, two documents - not counted here: %s" % (len(pairs), _runs(pairs)))
        say("")
    if duplicates:
        say("Multi-part exhibits with `_1`, `_2` suffixes are legitimate and excluded. "
            "These may be two versions of the same document.")
        say("")
        for k in sorted(duplicates):
            why = ["the evidence record derives %d «%s» files from one original" % (len(g), kd)
                   for kd, g in comp["groups"].get(k, ()) if not all(_part_after_id(x) for x in g)]
            right = [x for x in _rest(k, on_disk[k]) if _translated(x)]
            if right and comp["translations"].get(k) and not all(
                    _part_after_id(x) for x in right + comp["translations"][k]):
                why.append("a translation the evidence record derives, beside a file only its name calls a translation")
            say("* **%s**%s" % (k, " — " + "; ".join(why) if why else ""))
            for f in duplicates[k]:
                try:
                    sz = os.path.getsize(f)
                except OSError:
                    sz = 0
                say("    * `%s` (%d bytes)" % (os.path.basename(f), sz))
    else:
        say("*(none)*")
    say("")

    # --- forms: cited but no file ---
    form_cited_no_file = set()
    form_file_no_cite = set()
    form_matched = set()
    if form_dirs:
        form_cited_no_file = cited_forms - set(form_on_disk)
        form_file_no_cite = set(form_on_disk) - cited_forms
        form_matched = cited_forms & set(form_on_disk)

        say("## FORM-CITED-NO-FILE: form referenced in petition, no file on disk — %d"
            % len(form_cited_no_file))
        say("")
        if form_cited_no_file:
            for fid in sorted(form_cited_no_file):
                who = sorted(d for d, ss in per_doc_forms.items() if fid in ss)
                say("* **%s** — cited in: %s" % (fid, ", ".join(who)))
        else:
            say("*(none)*")
        say("")

        say("## FORM-FILE-NO-CITE: form file exists, not referenced — %d" % len(form_file_no_cite))
        say("")
        if form_file_no_cite:
            for fid in sorted(form_file_no_cite):
                paths = form_on_disk[fid]
                say("* **%s** — %s" % (fid, os.path.basename(paths[0])))
        else:
            say("*(none)*")
        say("")

    # --- action markers in filenames ---
    acts = [p for k, p in all_problems if k == "ACTION-MARKER"]
    if acts:
        say("## ACTION MARKERS in filenames (FIXME/TODO/DRAFT) — %d" % len(acts))
        say("")
        say("A marker in the filename is an unclosed task left by a human.")
        say("")
        for p in acts:
            say("* `%s`" % os.path.basename(p))
        say("")

    # --- look-alike letters (K092) ---
    look_files = [p for k, p in all_problems if k == "LOOKALIKE"]
    if look_files or looks:
        say("## LOOK-ALIKE LETTERS: another script typed for a Latin series letter — %d"
            % (len(look_files) + len(looks)))
        say("")
        say("A Cyrillic or Greek letter that looks Latin (a Russian keyboard types «С», «О», «Р», «Х»). krokai reads "
            "the id as the Latin letter; a search, a sort and other tools do not - retype the letter.")
        say("")
        for p in look_files:
            b = os.path.basename(p)
            got = name_id(b, None)
            ch = got[1] if got else "?"
            say("* file `%s` — «%s» is U+%04X %s, read as **%s**" % (
                b, ch, ord(ch[0]), unicodedata.name(ch[0], "?"), got[0] if got else "?"))
        for (fn, ch, eid), n in sorted(looks.items()):
            say("* petition `%s` — «%s» is U+%04X %s, read as **%s** (%d×)" % (
                fn, ch, ord(ch), unicodedata.name(ch, "?"), eid, n))
        say("")

    # --- names read as codes (K092: they were dropped with no line) ---
    notex = [p for k, p in all_problems if k == "NOT-EXHIBIT"]
    if notex:
        say("## NAMES READ AS A FORM / VISA CODE OR A MEMORANDA SERIES, NOT AN EXHIBIT — %d" % len(notex))
        say("")
        say("Not counted as exhibits: the name starts with a code (G-1450, H-1, J-1 ...) of a series no other file of "
            "this folder uses, or with the memoranda series (%s). If one IS an exhibit, a folder named «Exhibit "
            "<letter>» around it declares the series." % ", ".join(sorted(DOC_SERIES)))
        say("")
        for p in notex:
            say("* `%s`" % os.path.basename(p))
        say("")

    # --- files without recognized ID ---
    noname = [p for k, p in all_problems if k == "NO-ID"]
    if noname:
        say("## FILES WITHOUT RECOGNIZED EXHIBIT ID — %d" % len(noname))
        say("")
        for p in noname:
            b = os.path.basename(p)
            m = _NAME_RE.match(b)
            hint = ""
            if m and _fold(m.group("let")) not in active:
                hint = (" — starts like an id of series %s, which krokai's list lacks and no other file here uses; a "
                        "folder «Exhibit %s» declares it" % (_fold(m.group("let")), _fold(m.group("let"))))
            elif re.match(r"0*\d{1,3}(?:[\s._-]|$)", b):
                hint = (" — opens with a number: a NUMBERED exhibit's file opens with the word, «Exhibit %d - …» "
                        "(K347: a bare number is read nowhere)" % int(re.match(r"\d+", b).group(0)))
            say("* `%s`%s" % (b, hint))
        say("")

    # --- K394e: the files an online filing's upload asks otherwise of (a reading list, never the exit code) ---
    up_rows = None
    if uploads:
        from . import uploads as UP
        up_rows, up_skipped, up_plain = _upload_rows(exhibit_dirs, on_disk, derived, comp["drop"], all_problems)
        for ln in UP.section_lines(up_rows, up_skipped, up_plain):
            say(ln)

    # --- numbering gaps ---
    say("## Numbering gaps by series")
    say("")
    say("A gap is not a defect — a number may have been retired. This is a map for humans.")
    say("")
    by_s = {}
    for eid in on_disk:
        if is_num_id(eid):                                   # K347: a numbered package's own row
            by_s.setdefault("numbered", set()).add(int(re.match(r"\d+", eid).group(0)))
            continue
        parts = eid.split("-", 1)
        if len(parts) == 2:
            try:
                n = int(re.sub(r"[^0-9]", "", parts[1]) or "0")
            except ValueError:
                continue
            by_s.setdefault(parts[0], set()).add(n)
    for s in sorted(by_s):
        nums = sorted(by_s[s])
        if not nums:
            continue
        holes = [i for i in range(1, max(nums) + 1) if i not in nums]
        say("* **%s**: %d IDs, max %d, gaps: %s"
            % (s, len(nums), max(nums), ", ".join(map(str, holes)) or "none"))
    say("")

    # --- summary ---
    say("## Summary")
    say("")
    matched = cited & set(on_disk)
    say("| Category | Count |")
    say("|---|---|")
    say("| Exhibits matched | %d |" % len(matched))
    say("| Cited, no file | %d |" % len(cited_no_file))
    say("| File, no citation | %d |" % len(file_no_cite))
    say("| Duplicates | %d |" % len(duplicates))
    if listed:
        say("| Listed, never cited in a sentence | %d |" % len(listed_not_cited))
        say("| Cited in a sentence, not in the exhibit list | %d |" % len(cited_not_listed))
        say("| File, not in the exhibit list | %d |" % len(file_not_listed))
    if form_dirs:
        say("| Forms matched | %d |" % len(form_matched))
        say("| Form cited, no file | %d |" % len(form_cited_no_file))
        say("| Form file, no citation | %d |" % len(form_file_no_cite))
    if up_rows:
        say("| Files outside the online upload's asks (a reading list) | %d |" % len(up_rows))
    say("")

    # --- write report ---
    report_text = "\n".join(L) + "\n"
    if out:
        os.makedirs(os.path.dirname(out) if os.path.dirname(out) else ".", exist_ok=True)
        io.open(out, "w", encoding="utf-8", newline="\n").write(report_text)

    res = {
        "cited_no_file": cited_no_file,
        "file_no_cite": file_no_cite,
        "duplicates": duplicates,
        "matched": matched,
        "form_cited_no_file": form_cited_no_file,
        "form_file_no_cite": form_file_no_cite,
        "form_matched": form_matched,
        "problems": all_problems,
        "id_conflicts": [{"path": p, "recorded": r, "name": n} for p, r, n in conflicts],     # K403
        "report_lines": L,
        "refused": False,
        "unread": unread,
        "declared": sorted(declared),
        "lookalikes": look_files + [k for k in sorted(looks)],
        "not_exhibit": notex,
        "listed": {e: sorted(v) for e, v in listed.items()},
        "argued": sorted(argued),
        "introductions": dict(sorted(introduced.items())),   # K350: document -> list rows read as introductions
        "translations": pairs,                               # K324: ids holding an original and its translation
        "companions": comp["rows"],                          # K394c2: id -> the files the evidence record derives
        "companion_conflicts": [{"path": c, "of": t, "exhibit": te, "name": ce} for c, t, te, ce in comp["elsewhere"]],
        "blind": bool(no_id and len(no_id) >= total_exhibit_files),   # K324: as many files without an id as with
        "aliases": {e: sorted(v) for e, v in aliases.items()},
        "alias_ok": alias_ok,
        "listed_not_cited": listed_not_cited,
        "cited_not_listed": cited_not_listed,
        "file_not_listed": file_not_listed,
        "list_partial": partial,                 # K045e: the list names under LIST_COVER_MIN of the ids on disk
        "list_rows": dict(sorted(list_rows.items())),   # K394f2: document -> list rows not read as introductions
        "on_disk": sorted(on_disk, key=_idkey),         # K394f2: the exhibit ids the folders' files carry
    }
    if index is not None:
        res["criterion_index"] = crit_index      # K394d2: what the index callable returned (None: no list)
    if uploads:
        res["uploads"] = up_rows                 # K394e: the files the online-filing section names ([] - none)
    return res
