# -*- coding: utf-8 -*-
"""Getting text out of a file without silently losing part of it.

Every reader here exists because the obvious one-liner **loses text without telling you**, and a
verification tool that reads 90% of a document reports the other 10% as fabricated.
"""
from __future__ import annotations

import bisect
import builtins
import codecs
import collections
import contextlib
import functools
import hashlib
import html
import importlib.util
import io
import json
import logging
import os
import re
import tempfile

from .normalize import alnum, normalise, strip_scrape_artifacts, _PAGE_MARK_RE, SPACING_ACCENTS, compose_accent
from . import _pdfengine
from . import held
from .repair import is_broken_type3


class MissingReader(RuntimeError):
    """Raised when a file's FORMAT needs an engine that is not installed.

    🔴 It exists so that "nothing was read" can never be mistaken for "nothing was found". Every
    third-party import in this package is optional on purpose - the audience includes machines
    where `pip install` is not allowed - but optional must mean *degraded loudly*, not *silent*.
    Before this, a bare install handed a PDF back as "", the checker saw an empty document, and the
    report said zero quotations with nothing wrong. Both external reviewers caught it in the same
    round; they were right and the packaging note that called `dependencies = []` safe was wrong.
    """


class UnreadableDocument(MissingReader):
    """K109: a file in a format this package reads whose text could not be read - damaged, not what its name says,
    password-protected, empty, or not openable. Raised only when the caller asks (`read_any(..., strict=True)`: the
    drafts `check` examines); a law file keeps its old path. A subclass, so every `except MissingReader` stays loud -
    exhibit_check has raised MissingReader for a corrupt .docx since R77 F-D."""


# 🔴 K109 (2026-11-28; the outside audit's F-05, measured on a scratch matter): `read_docx` swallowed both of its
# passes and returned «», so a damaged .docx, a text file named .docx and a password-protected one all read «0
# quotations examined · nothing skipped» in `check`, and `check --strict` exited 0 - nothing had been read. A
# password-protected Word file is not a ZIP package at all: [MS-OFFCRYPTO] 1.3.3.4 keeps an encrypted ECMA-376
# document «as a single stream in an OLE compound file», whose header ([MS-CFB] 2.2) opens with these eight bytes -
# «damaged, re-save it» would be the wrong advice for it.
_CFB_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")


def _looks_like_text(head):
    """True when the first bytes read as UTF-8 text: no NUL byte and almost every character printable."""
    if 0 in head:
        return False
    s = head.decode("utf-8", "ignore")
    return bool(s) and sum(1 for ch in s if ch.isprintable() or ch.isspace()) >= 0.95 * len(s)


# 🔴 K113b (2026-11-30; the K103 panel, 8 of 10 voices): a filed draft Word saved as .docm (macro-enabled), .dotx or
# .dotm (a template) was walked by nobody - `check --strict` exit 0 and `close` ALL CLEAR over a document never read,
# measured on files Word 16 itself saved. They are the same Office Open XML package as a .docx (only the main part's
# content type differs) and mammoth read all three (`private\reports\K113b\probe-before.log`); `read_any` decoded
# them as UTF-8 text before, so `intake` filed a .docm as ZIP soup.
WORD_XML_EXT = (".docx", ".docm", ".dotx", ".dotm")

# 🔴 K280 + K348 (2026-12-13): A PICTURE WAS READ AS TEXT - ITS BYTES DECODED. A phone photo placed as an exhibit went
# through `read_any`'s plain-text reader and came back as tens of thousands of characters of decoded JPEG; the exhibit
# advisories then compared quotations and figures with that noise - «NOT in its text» of a .jpg, a figure «not in its
# exhibit» of a photo, and under the filing profile a «to fix» resting on it (measured on a real petition's exhibits,
# private record K316f2; first seen on a .png by the K222c probe and fixed then in one advisory only). The K113b NUL
# guard did not stop it: it runs only for the drafts `check` examines (`strict`) - a saved web page can hold a few stray
# NUL bytes (K146), so a NUL proves nothing. A picture's extension and its own first bytes do. ONE rule for every reader
# of a file: `text_kind`. `read_any` returns no text for such a file («» - `strict`: NotText), `corpus_text` refuses it
# (the corpus names it unread, with the reason), and the exhibit advisories never hand it to a corpus.
IMAGE_EXT = (".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".gif", ".tif", ".tiff", ".bmp", ".webp", ".heic", ".heif",
             ".avif")
OTHER_FORMAT_EXT = (".xlsx", ".xlsm", ".xls", ".pptx", ".ppt", ".rtf", ".odt", ".ods", ".odp", ".numbers", ".pages",
                    ".key")
IMAGE, OTHER_FORMAT = "image file", "other format"
# A file's own first bytes, for a name that says text: (prefix, offset, kind, what it is)
_SIGNATURES = ((b"\xff\xd8\xff", 0, IMAGE, "a JPEG image"), (b"\x89PNG\r\n\x1a\n", 0, IMAGE, "a PNG image"),
               (b"GIF87a", 0, IMAGE, "a GIF image"), (b"GIF89a", 0, IMAGE, "a GIF image"),
               (b"II*\x00", 0, IMAGE, "a TIFF image"), (b"MM\x00*", 0, IMAGE, "a TIFF image"),
               (b"WEBP", 8, IMAGE, "a WebP image"), (b"PK\x03\x04", 0, OTHER_FORMAT, "a ZIP package (a spreadsheet, "
               "a presentation, an archive)"), (_CFB_SIGNATURE, 0, OTHER_FORMAT, "an OLE compound file (an old Office "
               "file)"), (b"%PDF-", 0, OTHER_FORMAT, "a PDF"))
_HEIF_BRANDS = (b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1", b"avif", b"avis")


def text_kind(path):
    """K280: ``("", "")`` when krokai reads `path` as text (its reader decides the rest: a scan, a damaged file, a
    .doc); else ``(IMAGE | OTHER_FORMAT, why)`` - a picture or a format whose bytes are not text, never decoded."""
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXT:
        return IMAGE, "an image file (%s) - krokai reads no text from a picture" % ext
    if ext in OTHER_FORMAT_EXT:
        return OTHER_FORMAT, "a %s file - a format krokai does not read as text" % ext
    if ext == ".pdf" or ext == ".doc" or ext in WORD_XML_EXT:
        return "", ""
    try:
        with open(path, "rb") as fh:
            head = fh.read(4096)            # never under 2000: the R77b F-C pin greps every short `.read(N)`
    except OSError:
        return "", ""                       # its reader says why it cannot be opened
    if head[4:8] == b"ftyp" and head[8:12] in _HEIF_BRANDS:
        sig = (IMAGE, "a HEIF image")
    elif head.startswith(b"BM") and head[6:10] == b"\x00\x00\x00\x00":
        sig = (IMAGE, "a BMP image")
    else:
        sig = next(((k, what) for pre, at, k, what in _SIGNATURES
                    if head[at:at + len(pre)] == pre and (at == 0 or head[:4] == b"RIFF")), None)
    if not sig:
        return "", ""
    return sig[0], ("a file whose bytes are %s though its name ends «%s» - krokai reads no text from it"
                    % (sig[1], ext or "-"))


class NotText(MissingReader):
    """K280: a picture or another format whose bytes are not text (`text_kind`) - its words were never compared. A
    subclass of MissingReader, so every `except MissingReader` names it."""

    def __init__(self, path, kind, why):
        self.kind, self.why = kind, why
        super().__init__("%s is %s, so its words were never compared.\nThis is NOT the same as 'the words are not in "
                         "it' - nothing was examined.\nConvert it once: read a picture by eye, or put it into a PDF with "
                         "an OCR text layer; export a spreadsheet or a presentation to PDF." % (os.path.basename(path),
                                                                                                  why))


def _docx_shape_problem(path):
    """Why `path` cannot be a readable .docx package, or «». Stdlib only, so the answer does not wait for an engine:
    a damaged file is named as damaged on a bare install too."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(4096)            # never under 2000: the R77b F-C pin greps every short `.read(N)`
    except OSError as exc:
        return "it could not be opened (%s)" % (exc.strerror or type(exc).__name__)
    if not head:
        return "an empty file (0 bytes)"
    if head.startswith(_CFB_SIGNATURE):
        return ("an OLE compound file, not a .docx package - a password-protected Word document, or a .doc renamed "
                ".docx: open it in Word, remove the password (or Save As .docx) and run again")
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
    except Exception as exc:                                # noqa: BLE001 - every failure here is the file's own
        if head.startswith(b"PK"):
            return "a damaged ZIP package (%s): re-save it from Word as .docx and run again" % type(exc).__name__
        if _looks_like_text(head):
            return "plain text, not a .docx package - a text file named .docx? Give it a .md or .txt name"
        return "not a .docx package (%s): re-save it from Word as .docx and run again" % type(exc).__name__
    if not any(n.endswith(".xml") and "document" in n for n in names):
        return "a ZIP package with no Word document part - not a Word file (a renamed .xlsx, .pptx or .zip?)"
    return ""


def unread_reason(exc):
    """K109: one line saying why a draft was not read, from what its reader raised - the reader's own first line, and
    the line that says what to do («Install it», «Convert it») when the message carries one."""
    lines = [" ".join(ln.split()) for ln in str(exc).splitlines() if ln.strip()]
    if not isinstance(exc, MissingReader) or not lines:
        return "the reader failed (%s%s)" % (type(exc).__name__, (": " + lines[0][:160]) if lines else "")
    fix = [ln for ln in lines[1:] if ln.lower().startswith(("install", "convert"))]
    return lines[0] + ((" " + fix[0]) if fix else "")


__all__ = ["MissingReader", "UnreadableDocument", "NotText", "text_kind", "IMAGE_EXT", "OTHER_FORMAT_EXT", "IMAGE",
           "OTHER_FORMAT", "unread_reason", "read_any", "read_pdf", "read_docx", "no_text_layer", "engines_available",
           "_choose_extraction", "_form_values", "EXTRACTOR_VERSION", "MIN_CHARS_PER_PAGE",
           "is_broken_type3", "text_layer", "ocr_label", "ocr_pages_cell", "OCR_PAGE_SHARE",
           "OCR_CHECK", "LAYER_VERSION", "page_table", "page_check", "PAGES_VERSION",
           "page_table_facts", "printed_span", "marker_table", "MARK_LEAD", "MARK_BROKEN",
           "zone_table", "ZONE_NONE", "ZONE_BROKEN",
           "pdf_text_verdict", "STAMP_BAND", "PICTURE_COVER", "picture_pages", "picture_pages_cell",
           "PICTURE_ADVICE", "OCR_HOW", "BODY_TEXT_MIN", "SHAPES_MIN"]

_PAGE_MARK = _PAGE_MARK_RE          # one home: normalize (K018b widened it to the Statutes at Large)
_MD_FOOTNOTE = re.compile(r"\[\\?\[[^\]]*\\?\]\]\([^)]*\)")
_MD_LINK = re.compile(r"\[([^\]\n]*)\]\([^)\n]*\)")

MIN_TEXT_LAYER = 200          # fewer characters than this means "no usable text layer"

# 🔴 A DOCUMENT-WIDE FLOOR CANNOT SEE A LONG SCAN, and the markers added to make a hole visible are
# what hide it. Measured in the sister project on a real filing: a 41-page index, every page a
# scanned image, carried a ~124-character empty-page marker per page. One page of that is 124 < 200
# and lands in the OCR queue; forty-one pages is 5 084 >= 200 and reads as a document with a text
# layer. **The biggest scan in the matter was the one the manifest did not list.**
#
# Reproduced here on 2026-08-05: a 40-page PDF holding 7.8 characters a page - 310 in total - passed
# `no_text_layer` as readable. So the per-page rate is tested as well as the total, and only from
# three pages up, because a genuinely short one-page proclamation is not a scan.
MIN_CHARS_PER_PAGE = 40
PAGES_BEFORE_RATE_APPLIES = 3

# 🔴 K093: A SHORT PDF IS NOT A SCAN BECAUSE IT IS SHORT - AND A SHORT TYPESET TEXT IS NOT A
# DOCUMENT BECAUSE IT IS TYPESET.
#
# Until 0.26.0 every PDF under MIN_TEXT_LAYER was excluded as «a scan or a stub» and the user was
# told to OCR it, while a text file of the same length is indexed with a warning (corpus.py: «it may
# equally be a real short provision») - a one-paragraph typeset notice could never verify. The census
# that raised it (11 of 325 filed exhibit PDFs of a real matter: one page each, under 200 characters,
# typeset by render mode) was then read with a second instrument - Tesseract on each page rendered
# WITH its text, minus the words its text layer holds - and all 11 are PICTURES carrying a typeset
# label: each page shows 13 to 562 words its text layer lacks (typeset pages with no picture: 0-20
# on hundreds of words). Their 2-4 label lines stand in the outer tenth of the page on 10 of 11, and
# a picture covers 22-100 % of the page on 10 of 11 (the 11th draws its words as vector shapes, its
# label lines all in the margin). That is exactly the trap: a Bates stamp or an exhibit label over a
# scan is short TYPESET text, and so is a bot wall saved as a PDF. So a short PDF is indexed - as a
# short source, with the warning - only when it reads as a typeset document on every count:
#   * its text layer is typeset (K024's class): an OCR layer that thin is a scan the engine misread;
#   * no picture covers PICTURE_COVER of any page: a picture can hold the page's words;
#   * some text line stands inside the page body: a stamp, an exhibit label, a running header or a
#     browser's print header and footer sit in the outer STAMP_BAND of the page by construction.
# Anything else stays excluded, now with its reason. The geometry needs PyMuPDF; without it a short
# PDF is excluded as before and the reason says why. A bot wall that passes all three is still
# caught after this, by `corpus.looks_like_placeholder` - with «re-fetch it», not «OCR it».
STAMP_BAND = 0.10
PICTURE_COVER = 0.10

# 🔴 K096: THE SAME LABELLED PICTURE ABOVE THE FLOOR WAS INDEXED SILENTLY - AND ITS WORDS NEVER WERE.
#
# K093 kept a scan, a photo or a screenshot of a document under a typeset exhibit label out of the
# corpus while its file stayed under MIN_TEXT_LAYER. The same page passed as soon as its file
# carried 200 characters - a multi-page exhibit, a longer label, a typeset page in front - and a
# quotation of the picture's words came back NOT FOUND, the fabrication signal, with nothing to say
# that those words were never in the text. Census of a real matter's copy (2026-11-26; Tesseract on
# each page rendered WITH its text, minus the words its text layer holds): 747 of the 2 071 pages
# of its 314 indexed exhibit PDFs that are not an OCR layer show 30 or more words their layer lacks.
# So every page of an indexed PDF is asked K093's question: fewer than BODY_TEXT_MIN characters
# stand in the page body (inside STAMP_BAND) while pictures cover PICTURE_COVER of the page, or the
# page draws SHAPES_MIN vector paths (words drawn as shapes). Measured there: 632 exhibit pages in
# 122 files flagged - 564 hold 30+ words the layer lacks, 68 are pictures with almost no readable
# words (photos: under 10 confident words on 61, read upright and turned); the flagged pages carry
# at most 43 layer words, so no typeset page is among them; and 0 of the law library's 1 498 pages.
# A floor of body characters rather than «no body line»: a one-line caption in the body over a
# scan is still a label (+12 pages, +2 photos). A page an OCR engine already read (K024's OCR page)
# is left to the OCR label: its engine looked at the picture (8 such pages, all wordless).
# NOT seen - stated so it is not mistaken for coverage (183 of the 747): a picture under 50+
# characters of body text (an embedded screenshot, a caption block over a scan - 143), a font that
# maps its glyphs to the wrong letters, a picture under a tenth of the page holding words (a
# letterhead, a seal). Docling's «picture not backed by text» test (base_ocr_model.py,
# TEXT_BACKED_MIN_COVERAGE) would have flagged 70 typeset pages of that copy - a warning that fires
# on a letterhead or a background picture teaches users to ignore it.
# 🔴 ONE COORDINATE SPACE. PyMuPDF returns text and image boxes for the UNROTATED page, while
# `page.rect` is the rotated one (docs, Page: «except Page.rect ... all coordinates returned by
# methods and attributes pertain to the unrotated page»). K093 compared them directly: on a
# /Rotate 90 or 270 page a body line could read as margin and a page-sized picture as 77 % (3
# exhibit pages of that copy). Every box goes through `rotation_matrix` first (_page_geometry).
BODY_TEXT_MIN = 50
SHAPES_MIN = 50
PICTURES_VERSION = "1"
_PICTURES_MEMO = {}
# 🔴 K098c: THE OCR ADVICE NAMES THE LANGUAGE - AND THE MODE THAT READS A PAGE CARRYING A LABEL.
#
# OCRmyPDF and Tesseract read English unless told («English is assumed by default unless other
# language(s) are specified» - OCRmyPDF's docs, languages.html). On a copy of a real matter (K098c
# census, 2026-12-04): of the pages `picture_pages` names, 70 hold Russian words (EXH 38 of 635, I-140
# sample 32 of 182) and of the first pages of files left out for no usable text layer, 116 of 224;
# Tesseract with `eng` read about a tenth of the confident words `eng+rus` read there (725 against
# 6 892 on the named pages, 1 195 against 14 558 on the left-out ones). Worse than nothing: a page
# re-OCRed in English only becomes an OCR page with junk words, so it is no longer named here - the
# warning goes away and the words still are not in the corpus (one real page: 0 of 497 words; with
# `-l eng+rus`, 487 and its three quotations VERIFIED).
# The language cannot be read off the file: the page's own label was Latin over 63 of the 70 Russian
# pictures, the FILE's layer Cyrillic on 27 of them and on none of the left-out ones - so the advice
# names the flag for the reader, who sees the page, and its example reads both languages this tool's
# users file in. Adding `rus` cost 0.3-0.8 % of the confident words on English pictures, and three
# quotations of an English picture still VERIFIED.
# The mode, each command RUN on copies of real pages (E-1201): a plain run stopped at a page carrying a
# typeset label («page already has text», exit 6) and --skip-text passed it over; --redo-ocr kept the
# label and read the picture, OCRed a page with no text layer at all like a plain run, and left the
# typeset pages of a whole file without one lost word; --force-ocr turned every typeset page into an
# OCR reading of itself (each match there then carries the OCR caveat, K024). A language pack that is
# not installed stops OCRmyPDF loudly (exit 3, «does not have language data»). ABBYY FineReader: its
# guide - «Use Only Text from PDF» is the default for a PDF with a text layer, «Use OCR» makes a new
# text layer (since 16 Release 3 the default is «Automatically choose …», ABBYY's blog); not run here.
OCR_HOW = ("Run OCR in EVERY language the pages show - OCRmyPDF and Tesseract read English only unless "
           "told: «ocrmypdf -l eng+rus --redo-ocr in.pdf out.pdf» reads English and Russian and keeps a "
           "typeset label (a plain run or --skip-text can stop at the label); ABBYY FineReader: PDF "
           "recognition mode «Use OCR» (Tools > Options > OCR), OCR languages English and Russian - never "
           "a language model")
PICTURE_ADVICE = ("their words are in a picture (a scan, a photo or a screenshot of a document) or "
                  "drawn as shapes, and the text layer holds little more than a label there - a "
                  "quotation of those words comes back NOT FOUND. " + OCR_HOW)

# 🔴 Bumped whenever extraction changes what it puts on disk. It is part of the sidecar freshness
# key, because a downloaded statute never changes and `mtime` alone therefore cannot notice that
# the reader got better - the fix would ship, the suite would pass, and every sidecar already on
# disk would stay exactly as wrong as before.
EXTRACTOR_VERSION = "6"            # 4: K135 - a detached accent joined to its letter; 5: K448 - pypdf's space inside a word
#                                    6: K449b - no K448 join after an OCR run stretched against the next

# 🔴 K024: AN OCR TEXT LAYER IS NOT TYPESET TEXT - AND UNTIL 0.22.0 NOTHING SAID SO.
#
# 38 of the 100 text PDFs in a real matter's law library are a scan with an invisible text layer
# drawn over it (504 pages; census of a copy, 2026-11-25). The words krokai compares there are what
# an OCR engine READ, not what the page says: two OCR copies of one decision disagreed on 11.7-13.8 %
# of their number tokens (audit 2026-11-23). A misread digit makes a wrong quotation verify and a
# right one fail - and the verdict looked exactly like a verdict on typeset text.
#
# How it is told apart, measured on that copy: OCR engines draw their text in render mode 3
# (neither filled nor stroked). Every OCR page there was 100 % invisible characters and every
# typeset page under 8 %, nothing in between, so OCR_PAGE_SHARE sits in an empty gap. pypdf (`Tr`
# tracked through q / Q on the operands of the text-showing operators) and PyMuPDF (get_texttrace
# span type 3) agreed on 1 539 of 1 539 pages. The pypdf count rides on the extraction that runs
# anyway: +3 % of its time, and the text came out byte-identical on 101 of 101 files.
#
# NOT seen by this test - stated so it is not mistaken for coverage: an OCR engine that draws its
# text VISIBLY (ABBYY «text over the page image», Acrobat ClearScan) makes a page that looks typeset;
# a typeset page carrying a small OCR'd image (a seal, a letterhead) stays under the page share by
# design. The Producer field is no substitute: «Paper Capture» named 3 typeset files and was absent
# from 30 of the 38 OCR files.
LAYER_VERSION = "1"
OCR_PAGE_SHARE = 0.5          # a page whose characters are at least half invisible is an OCR page
_LAYER_MIN_CHARS = 20         # fewer counted characters: a page with no text to judge
_INVISIBLE_TR = (3, 7)        # render modes that paint no glyph (7 only adds it to the clip path)
OCR_CHECK = "check every number, date and name against the page image"
_LAYER_MEMO = {}
_OCR_SAID = set()       # K007: broken-font files whose «OCR cannot run» line this run already printed
# 🔴 K089b: a broken-font PDF whose cipher was KEPT (OCR cannot run here, or its repair failed) - (why, do) per file, set
# by every read of it, so the corpus can name the file beside each verdict it can change. The text stays indexed (the
# file's other pages may read fine); measured on a bare-OCR install, a true quotation of such a file read «the cited
# source IS on disk … and these words are not in it» - the loudest fabrication sentence the tool prints.
_CIPHER = {}

# 🔴 K351 (2026-12-16): a PDF library's own log goes to a file beside REPORT.md, never to the console. pypdf reports a
# font's broken character map it worked around («Got invalid hex string», «Skipping broken line») through Python's
# logging; with no handler configured, Python prints every record to stderr. A real petition's `check` (a field study,
# 2026-12) printed over a thousand such lines before its decision - a library's notes, not a krokai finding, enough to push
# the decision out of what an agent's harness shows of a long output. krokai names a file it could not read itself
# (NOT READ - K109 / K089b); what a library logged while reading is counted per file and kept in ENGINE_LOG_FILE.
ENGINE_LOGGERS = ("pypdf",)
ENGINE_LOG_FILE = "pdf-library-messages.log"
_READING = []           # K351: the file a reader below is reading now - names the file of each library message


class EngineMessages(logging.Handler):
    """K351: the PDF libraries' log records (ENGINE_LOGGERS) while krokai reads - a count, the count per file, and the
    lines themselves (file, logger, message) up to KEEP."""
    KEEP = 20000

    def __init__(self):
        super().__init__(logging.WARNING)
        self.count, self.by_file, self.lines = 0, collections.Counter(), []

    def emit(self, record):
        try:
            msg = record.getMessage()
        except Exception:                       # noqa: BLE001 - a malformed record must never stop a read
            msg = str(record.msg)
        f = _READING[-1] if _READING else ""
        self.count += 1
        self.by_file[f] += 1
        if len(self.lines) < self.KEEP:
            self.lines.append((f, record.name, " ".join(str(msg).split())))

    def summary(self):
        """{count, by_file: {path or "": n}, lines: [(path or "", logger, message)]} - most messages first."""
        return {"count": self.count, "by_file": dict(self.by_file.most_common()), "lines": list(self.lines)}


@contextlib.contextmanager
def engine_messages():
    """K351: the PDF libraries' log records go into an EngineMessages for the duration - off the console, where Python's
    last-resort handler prints each one to stderr. Each logger's handlers and `propagate` come back as they were."""
    h = EngineMessages()
    saved = []
    for name in ENGINE_LOGGERS:
        lg = logging.getLogger(name)
        saved.append((lg, lg.propagate))
        lg.addHandler(h)
        lg.propagate = False
    try:
        yield h
    finally:
        for lg, prop in saved:
            lg.removeHandler(h)
            lg.propagate = prop


def _names_file(fn):
    """K351: while `fn(path, ...)` reads, a PDF library's message names `path` (EngineMessages)."""
    @functools.wraps(fn)
    def wrapper(path, *args, **kwargs):
        _READING.append(path)
        try:
            return fn(path, *args, **kwargs)
        finally:
            _READING.pop()
    return wrapper


def cipher_kept(path):
    """K089b: (why, do) when the last read of `path` kept a broken font's cipher; None otherwise."""
    return _CIPHER.get(os.path.normcase(os.path.abspath(path)))

# 🔴 K018: A PINCITE NAMES A PAGE, AND THE EXTRACTED TEXT HAD NONE.
#
# `read_pdf` joins the pages into one string, so a quotation standing verbatim on one page of a
# decision verified exactly like the same words cited to another page, and nothing could say where
# they stand. The boundaries survive in letters-and-digits space with the cleaning unchanged: on a
# copy of a real matter's law library `alnum(clean(pages joined)) == concat(alnum(clean(page)))`
# held for 100 of 100 text PDFs with both engines (audit 2026-11-23). So a page is a COUNT of
# letters and digits, kept beside the text cache with a hash of the pages' concatenation, and the
# corpus re-checks that hash against the text it actually indexed before it names a page: when the
# two disagree it says «page unknown», because a wrong page is worse than none. The number is the
# page INDEX in the PDF file (1 = its first page), not the printed page a citation names - the two
# differ wherever a decision starts in the middle of a volume.
#
# 🔴 K018b: THE PRINTED PAGE IS WHAT A PAGE PRINTS - PROVEN BY THE FILE'S OWN SEQUENCE.
#
# A pincite names the page the reporter printed («21 I&N Dec. 296, 299»), and a reprint prints it on
# a line of its own: on a copy of a real matter's law library 238 of 264 pages of 30 I&N Dec. PDFs
# print P+i-1 that way. The other 26 print a number the OCR misread (996 for 496 - six pages) or no
# number in their text at all (first and last pages; every second page of one file). So a page's
# printed number is a number standing alone on one of its lines, accepted only when it fits the ONE
# offset (printed - file page) that most numbered pages of the file share; a page that prints no
# number of that run is counted only when pages that do stand on BOTH sides of it (a page cannot be
# missing between two pages whose numbers differ by their distance), and one outside the run's ends -
# a cover sheet, a last page - stays «printed page unknown», because a wrong page is worse than none.
# Two runs of similar strength (two parts numbered apart) name no printed page; a table of numbers on
# a few pages makes a plateau of weak offsets, not a peak, so it cannot outvote a real run. Never
# parsed from the file name: names are the user's.
PAGES_VERSION = "2"
_PAGES_MEMO = {}
PRINTED_LINE_RE = re.compile(r"(?m)^[ \t]*\[?(\d{1,5})\]?[ \t]*$")
PRINTED_MIN_RUN = 2
PRINTED_NONE = "its pages print no number on a line of their own"
PRINTED_FEW = "fewer than two of its pages print a number in one sequence"
PRINTED_TWO = "its pages print numbers in more than one sequence"
PRINTED_OUTSIDE = ("that page prints no number of the file's sequence and stands outside the "
                   "numbered pages")
PRINTED_BETWEEN = "counted - that page prints no number of its own, the pages around it do"


def _printed_pages(pages, also=None):
    """K018b: the number each page prints, by the pages' own text (see the note above).

    `{"offset": d, "kinds": "ppbn…", "why": ""}` - page i (1-based) printed i+d when kinds[i-1] is
    "p" (it prints that number on a line of its own) or "b" (it prints none of the run, and pages of
    the run stand before and after it); "n" - unknown. `{"offset": None, "kinds": "", "why": …}` when
    the file shows no single run.

    `also`: the OTHER engine's texts of the same pages. A number either engine reads alone on a line
    counts: pypdf - the engine the corpus indexes in 67 of 68 law PDFs of a real matter - glues the
    page number to a neighbouring line in 20 of the 101 that PyMuPDF reads cleanly (K018b census), and
    a page is the same page whichever engine read it. The vote below still has to agree."""
    cands = [{int(x) for x in PRINTED_LINE_RE.findall(t or "")} for t in pages]
    if also is not None and len(also) == len(pages):
        for c, t in zip(cands, also):
            c.update(int(x) for x in PRINTED_LINE_RE.findall(t or ""))
    votes = {}
    for i, c in enumerate(cands, 1):
        for d in {x - i for x in c}:
            votes[d] = votes.get(d, 0) + 1
    if not votes:
        return {"offset": None, "kinds": "", "why": PRINTED_NONE}
    ranked = sorted(votes.items(), key=lambda kv: (-kv[1], kv[0]))
    d, k1 = ranked[0]
    k2 = ranked[1][1] if len(ranked) > 1 else 0
    if k1 < PRINTED_MIN_RUN:
        return {"offset": None, "kinds": "", "why": PRINTED_FEW}
    if k2 >= PRINTED_MIN_RUN and 2 * k2 >= k1:
        return {"offset": None, "kinds": "", "why": PRINTED_TWO}
    proven = [(i + d) in c for i, c in enumerate(cands, 1)]
    first = proven.index(True)
    last = len(proven) - 1 - proven[::-1].index(True)
    kinds = "".join("p" if p else ("b" if first < k < last else "n") for k, p in enumerate(proven))
    return {"offset": d, "kinds": kinds, "why": ""}


def printed_span(printed, a, b):
    """K018b: `([first, last], how)` - the printed pages of PDF pages a..b (1-based), `how` "page"
    when each page prints its own number, "between" when one of them is counted from its neighbours;
    `(None, why)` when they cannot be named."""
    if not printed or printed.get("offset") is None:
        return None, (printed or {}).get("why") or "its printed pages were not measured"
    ks = (printed.get("kinds") or "")[a - 1:b]
    if a < 1 or len(ks) != b - a + 1:
        return None, "its printed pages were not measured"
    if "n" in ks:
        return None, PRINTED_OUTSIDE
    d = printed["offset"]
    return [a + d, b + d], ("between" if "b" in ks else "page")


class _TrCounter(object):
    """Characters a page draws visible / invisible, counted on the operands of the text-showing
    operators while the text render mode is tracked through `q` / `Q` and a form XObject (`Do`).

    🔴 It rides on the pypdf extraction that produces the corpus text, so it never raises: an
    exception inside pypdf's visitor would cost that page its text."""

    def __init__(self):
        self.pages = []
        self.start()

    def start(self):
        self.tr, self.stack, self.vis, self.inv = 0, [], 0, 0

    def stop(self):
        self.pages.append((self.vis, self.inv))

    def before(self, op, args, cm, tm):
        try:
            if op in (b"q", b"Do"):
                self.stack.append(self.tr)
            elif op == b"Q":
                if self.stack:
                    self.tr = self.stack.pop()
            elif op == b"Tr":
                self.tr = int(args[0])
            elif op == b"TJ":
                self._add(sum(len(x) for x in (args[0] if args else ())
                              if isinstance(x, (str, bytes))))
            elif op in (b"Tj", b"'", b'"'):
                s = args[-1] if args else ""
                self._add(len(s) if isinstance(s, (str, bytes)) else 0)
        except Exception:                                   # noqa: BLE001 - see the docstring
            pass

    def after(self, op, args, cm, tm):
        try:
            if op == b"Do" and self.stack:
                self.tr = self.stack.pop()
        except Exception:                                   # noqa: BLE001
            pass

    def _add(self, n):
        if self.tr in _INVISIBLE_TR:
            self.inv += n
        else:
            self.vis += n


def _trace_counts(page):
    """The same count from PyMuPDF: a `get_texttrace()` span of type 3 is invisible text."""
    vis = inv = 0
    for sp in page.get_texttrace():
        n = len(sp.get("chars") or ())
        if sp.get("type") == 3:
            inv += n
        else:
            vis += n
    return vis, inv


def _ranges(nums):
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else "%d-%d" % (nums[i], nums[j]))
        i = j + 1
    return ", ".join(out)


def _classify(counts, engine):
    text = [k + 1 for k, (v, i) in enumerate(counts) if v + i >= _LAYER_MIN_CHARS]
    ocr = [k + 1 for k, (v, i) in enumerate(counts)
           if v + i >= _LAYER_MIN_CHARS and i >= OCR_PAGE_SHARE * (v + i)]
    cls = ("none" if not text else "typeset" if not ocr else
           "ocr" if len(ocr) == len(text) else "mixed")
    return {"v": LAYER_VERSION, "class": cls, "pages": len(counts), "text_pages": len(text),
            "ocr_pages": _ranges(ocr), "engine": engine,
            "source": "invisible text (render mode 3)" if ocr else ""}


def _repaired(pages):
    # The in-memory repair below replaces a broken Type 3 file's cipher with RapidOCR's reading:
    # the text the corpus then holds is OCR text whatever the original file's render modes say.
    return {"v": LAYER_VERSION, "class": "ocr", "pages": pages, "text_pages": pages,
            "ocr_pages": _ranges(list(range(1, pages + 1))), "engine": "RapidOCR",
            "source": "krokai's own OCR repair of a broken Type 3 file"}


def _layer_key(path):
    return "%s|%s" % (_stat_key(path), _engines_id())        # K190b: the same identity as the text cache's key


def _layer_file(path, cache_dir):
    return _cache_path(path, cache_dir)[:-4] + ".layer.json"


def _write_layer(lp, facts):
    _atomic_write(lp, json.dumps(facts).encode("utf-8"))   # K190b: never half a file (json.dumps: ASCII only)


def _page_facts(pages, engine, fields, also=None):
    """K018: letters and digits per page of the extraction the text came from, plus a hash of
    them all. `fields`: form-field values were appended after the last page (they have no page).
    K018b: `printed` - the printed-page run of those pages, `also` the other engine's texts."""
    al = [alnum(normalise(strip_scrape_artifacts(t or ""))) for t in pages]
    return {"v": PAGES_VERSION, "engine": engine, "alnum": [len(a) for a in al],
            "sha1": hashlib.sha1("".join(al).encode("utf-8")).hexdigest(), "fields": bool(fields),
            "printed": _printed_pages(pages, also)}


def _pages_file(path, cache_dir):
    return _cache_path(path, cache_dir)[:-4] + ".pages.json"


def page_check(facts, at):
    """K018: `(ends, "")` when the per-page counts in `facts` add up to `at` - the letters-and-digits
    text the corpus INDEXED for that file - where `ends[i]` is the offset in `at` at which page i+1
    ends; `(None, why)` otherwise. Only form-field values may stand after the last page."""
    if not facts or not facts.get("alnum"):
        return None, (facts or {}).get("why") or "the pages were not measured"
    ends, n = [], 0
    for k in facts["alnum"]:
        n += k
        ends.append(n)
    if n > len(at) or (n < len(at) and not facts.get("fields")):
        return None, ("its pages hold %d letters and digits, the indexed text %d - the clean-up "
                      "joined something across a page break" % (n, len(at)))
    if hashlib.sha1(at[:n].encode("utf-8")).hexdigest() != facts.get("sha1"):
        return None, "its pages do not add up to the indexed text"
    return ends, ""


@_names_file
def _measure_pages(path, at):
    """K018: the pages of a PDF whose text cache was written before the pages file existed:
    re-read it page by page and keep the first engine whose pages add up to `at`. PyMuPDF first -
    the faster one; the cached text may have come from either."""
    fields, tried, fp, plans = bool(_form_values(path)), [], None, None
    try:
        fitz = _pdfengine.load()
    except ImportError:
        fitz = None
    if fitz is not None:
        try:
            d = fitz.open(path)
            try:
                fp, plans = _fitz_pages(fitz, d)        # K135: the same joins `read_pdf` made
            finally:
                d.close()
            got = _page_facts(fp, "PyMuPDF", fields)
            if page_check(got, at)[0] is not None:
                return got
            tried.append("PyMuPDF")
        except Exception:                                   # noqa: BLE001 - advisory
            pass
    try:
        import pypdf
        got = _page_facts(_pypdf_joined([(pg.extract_text() or "") for pg in pypdf.PdfReader(path).pages], plans),
                          "pypdf", fields, also=fp)
        if page_check(got, at)[0] is not None:
            return got
        tried.append("pypdf")
    except Exception:                                       # noqa: BLE001 - advisory
        pass
    return {"v": PAGES_VERSION, "alnum": None,
            "why": ("re-read with %s, its pages do not add up to the indexed text - the clean-up "
                    "joined something across a page break" % " and ".join(tried)) if tried
            else "no PDF engine could re-read its pages"}


def page_table(path, at, cache_dir=None):
    """K018: `(ends, why)` for the PDF `path` whose indexed letters-and-digits text is `at`
    (see `page_check`); `(None, why)` when the page of a match there cannot be told."""
    ends, why, _facts = page_table_facts(path, at, cache_dir)
    return ends, why


def page_table_facts(path, at, cache_dir=None):
    """`page_table` plus the accepted page facts (K018b: their "printed" run), `{}` with no ends.

    The counts come from this run's extraction, else from the pages file beside the text cache,
    else from a re-read - and whichever it is, they are CHECKED against `at` before they are used:
    counts that do not add up to the text name no page. Only counts that add up are kept."""
    try:
        key = _layer_key(path)
    except OSError:
        return None, "the file is gone", {}
    lp = _pages_file(path, cache_dir) if cache_dir else None
    facts = _PAGES_MEMO.get(key)
    if facts is None and lp and os.path.exists(lp):
        try:
            with io.open(lp, encoding="utf-8") as fh:
                got = json.load(fh)
            if isinstance(got, dict) and got.get("v") == PAGES_VERSION:
                facts = got
        except (OSError, ValueError):
            facts = None
    if facts is not None:
        ends, _why = page_check(facts, at)
        if ends is not None:
            return ends, "", facts
    got = _measure_pages(path, at)
    ends, why = page_check(got, at)
    if ends is None:
        return None, got.get("why") or why, {}
    _PAGES_MEMO[key] = got
    if lp:
        _write_layer(lp, got)
    return ends, "", got


@_names_file
def _measure_layer(path):
    """The count for a file whose text came from the cache (written by an older version) or was
    never read in this run. PyMuPDF first - 4.7 s against pypdf's 30 s on the measured 101 files."""
    facts = None
    try:
        fitz = _pdfengine.load()
    except ImportError:
        fitz = None
    if fitz is not None:
        try:
            d = fitz.open(path)
            try:
                facts = _classify([_trace_counts(pg) for pg in d], "PyMuPDF")
            finally:
                d.close()
        except Exception:                                   # noqa: BLE001
            facts = None
    if facts is None:
        try:
            import pypdf
            trc = _TrCounter()
            for pg in pypdf.PdfReader(path).pages:
                trc.start()
                pg.extract_text(visitor_operand_before=trc.before,
                                visitor_operand_after=trc.after)
                trc.stop()
            facts = _classify(trc.pages, "pypdf")
        except Exception:                                   # noqa: BLE001
            return None
    # A cached text of a broken Type 3 file can only be the repair's output: `read_pdf` never
    # caches the cipher (a failed repair skips the write).
    if facts["class"] in ("typeset", "none") and is_broken_type3(path):
        facts = _repaired(facts["pages"])
    return facts


def text_layer(path, cache_dir=None):
    """What drew a PDF's text: typeset glyphs, an OCR layer, or a mix - and which pages.

    Returns a dict (`class` typeset / ocr / mixed / none, `pages`, `text_pages`, `ocr_pages`,
    `engine`, `source`), or None for a non-PDF, an unreadable file or a machine with no PDF
    engine. Kept beside the text cache under the same key, and in memory for the run; `read_pdf`
    fills both as a side effect of the extraction it does anyway (K024)."""
    if not path.lower().endswith(".pdf"):
        return None
    try:
        key = _layer_key(path)
    except OSError:
        return None
    got = _LAYER_MEMO.get(key)
    if got is not None:
        return got
    lp = _layer_file(path, cache_dir) if cache_dir else None
    if lp and os.path.exists(lp):
        try:
            with io.open(lp, encoding="utf-8") as fh:
                got = json.load(fh)
        except (OSError, ValueError):
            got = None
        if isinstance(got, dict) and got.get("v") == LAYER_VERSION:
            _LAYER_MEMO[key] = got
            return got
    got = _measure_layer(path)
    if got is None:
        return None
    _LAYER_MEMO[key] = got
    if lp:
        _write_layer(lp, got)
    return got


def ocr_pages_cell(facts):
    """`all 41 pages` / `pages 2-3 of 3` - the short form for lists."""
    if facts.get("class") == "mixed":
        return "pages %s of %d" % (facts.get("ocr_pages"), facts.get("pages") or 0)
    return "all %d pages" % (facts.get("pages") or 0)


def ocr_label(facts):
    """The one wording every surface prints beside a match in an OCR text layer; None otherwise."""
    if not facts or facts.get("class") not in ("ocr", "mixed"):
        return None
    who = ("krokai's own OCR repair" if "repair" in (facts.get("source") or "")
           else "an OCR engine")
    if facts["class"] == "mixed":
        return ("OCR TEXT LAYER on %s: a match there is what %s read from a scanned image, not "
                "typeset text - %s" % (ocr_pages_cell(facts), who, OCR_CHECK))
    return ("OCR TEXT LAYER (%s): the words matched what %s read from a scanned image, not "
            "typeset text - %s" % (ocr_pages_cell(facts), who, OCR_CHECK))


def engines_available():
    """What is actually installed, for the doctor command. Reported, never assumed."""
    out = {}
    for label, load in (("pypdf", lambda: __import__("pypdf")), ("PyMuPDF", _pdfengine.load),
                        ("mammoth", lambda: __import__("mammoth"))):
        try:
            load()
            out[label] = True
        except Exception:
            out[label] = False
    try:
        from rapidocr import RapidOCR  # noqa: F401
        out["RapidOCR"] = True
    except Exception:
        out["RapidOCR"] = False
    return out


def _cache_path(path, cache_dir):
    # 🔴 R76 (F3; grokbuild, kimik3, spark12cont converged): EXTRACTOR_VERSION was in the
    # SIDECAR key and not in this one - so a reader improvement shipped, the sidecar noticed
    # its stamp was stale, rebuilt - and `build()` read the poisoned cache below and re-wrote
    # the OLD text under the NEW stamp. A downloaded statute's mtime never changes; without
    # the version in this key a bad extraction was cached forever. Old-version cache files
    # become unreferenced and are left to the cache dir's own lifetime.
    key = "%s|v%s|f%s|%s" % (_stat_key(path), EXTRACTOR_VERSION, CACHE_FORMAT, _engines_id())
    return os.path.join(cache_dir, hashlib.sha1(key.encode("utf-8")).hexdigest() + ".txt")


# 🔴 K190b (2026-12-08): THE TEXT CACHE MUST NEVER SERVE A TEXT THAT A FRESH READ OF THE FILE WOULD NOT GIVE.
#
# A quotation is compared with the CACHED text of a PDF, so a cache entry is an input to every verdict: a stale or cut
# entry reads a real quotation NOT_FOUND - this tool's word for an invented one - or a changed rule VERIFIED. K190's
# panel named five ways the cache could do that, and each was reproduced on 1b4fd31 before this fix
# (`k190b_repro.py`): (1) the entry was written in place, so an interrupted write left half the text, served for ever
# (S1); (2) the key held WHOLE seconds, so a same-size edit inside one second served the old text (S2 - and on POSIX a
# copy that keeps the timestamp, cp -p / rsync -t, needs the inode-change time below); (3) the key lowercased the path,
# so A.pdf and a.pdf of a case-sensitive file system shared one entry (S3, Linux only); (4) nothing in the key said
# which engines extracted the text, so a text cached by PyMuPDF alone was served after pypdf came back - which also
# split the cached text from the live form-field and page-count facts (S4); (5) the read used errors="replace", so a
# damaged entry was served with U+FFFD in it (S5). And one more, found by GLM 5.3 Flash: a lone surrogate in an
# extraction made the UTF-8 write raise UnicodeEncodeError past `except OSError` - the file was filed unreadable, and the
# EMPTY entry the failed write left behind read as a source with no text from the next run on (S6).
#
# So: the key is the normalised path (normcase: case folded only where the file system folds it), the size, the
# modification time in nanoseconds (+ the inode-change time on POSIX), the extractor version, this format and the
# engines installed (name + version); an entry is a header (format, byte count, sha256) + the text in UTF-8 with
# surrogatepass, written to a temp file and moved into place with one replace; a read checks all of it, and anything
# that does not check out is a MISS, never a text. Left: a same-size edit within a FAT (2 s) or exFAT (10 ms) timestamp
# on Windows, where no change time is exposed - only a hash of the bytes could see it, and hashing every file of a
# synced library downloads it (K190 panel, Grok Build); BACKLOG K204.
CACHE_FORMAT = "2"
_CACHE_HEAD = "krokai text cache %s %d %s\n"         # format, bytes of the text, sha256 of those bytes
_ENGINES_MEMO = {}


def _stat_key(path):
    st = os.stat(path)
    key = "%s|%d|%d" % (os.path.normcase(os.path.abspath(path)), st.st_size, st.st_mtime_ns)
    if os.name != "nt":
        key += "|%d" % st.st_ctime_ns       # POSIX: the inode-change time - no copy tool can set it back
    return key


_REAL_IMPORT = builtins.__import__
_ENGINE_MODULES = (("pypdf", ("pypdf",)), ("PyMuPDF", ("pymupdf", "fitz")))


def _engines_present():
    """`(pypdf, PyMuPDF)`: the engines this run would read with, found WITHOUT importing them. 🔴 K190b: importing
    PyMuPDF 2.0 takes ~1.1 s and loads onnxruntime, whose ~95 threads then share the CPU with the build - measured, a
    warm build pinned to one core ran 55 s instead of 28 s on main, which never imports it on a warm build. Asked of the
    import hook instead when one replaced `__import__` (a test hiding an engine)."""
    hook = builtins.__import__
    got = _ENGINES_MEMO.get(("present", hook))
    if got is None:
        out = []
        for _label, names in _ENGINE_MODULES:
            found = False
            for n in names:
                try:
                    if hook is not _REAL_IMPORT:
                        hook(n)
                        found = True
                    else:
                        found = importlib.util.find_spec(n) is not None
                except Exception:                               # noqa: BLE001 - not importable here: not an engine
                    found = False
                if found:
                    break
            out.append(found)
        got = _ENGINES_MEMO[("present", hook)] = tuple(out)
    return got


def _engines_id():
    """`pypdf=<version>,PyMuPDF=<version>` with `-` for an engine this run cannot read with - part of every cache key.
    The versions come from the installed distributions' metadata; nothing is imported (see `_engines_present`)."""
    hook = builtins.__import__
    got = _ENGINES_MEMO.get(("id", hook))
    if got is None:
        from importlib import metadata
        out = []
        for (label, _names), present in zip(_ENGINE_MODULES, _engines_present()):
            version = "-"
            if present:
                version = "?"
                for dist in (label, label.lower()):
                    try:
                        version = metadata.version(dist)
                        break
                    except Exception:                           # noqa: BLE001
                        pass
            out.append("%s=%s" % (label, version))
        got = _ENGINES_MEMO[("id", hook)] = ",".join(out)
    return got


def _engines_loaded():
    """`(pypdf, PyMuPDF)` as an import finds them now - asked only where a read has just imported them anyway, so that
    nothing is cached under a key whose engines did not do the reading (an installed but broken engine)."""
    out = []
    for load in (lambda: __import__("pypdf"), _pdfengine.load):
        try:
            load()
            out.append(True)
        except Exception:                                       # noqa: BLE001
            out.append(False)
    return tuple(out)


def _atomic_write(dst, data):
    """Write the bytes `data` to `dst` through a temp file beside it and ONE replace: a reader sees the old entry or the
    new one, never half of one. Best effort, as a cache is: any failure leaves no temp file and returns False."""
    tmp = None
    try:
        folder = os.path.dirname(dst)
        os.makedirs(folder, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".part", dir=folder)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        held.replace(tmp, dst, temp=True, wait=0)     # a held entry (another run reading it): skipped, not waited for
        return True
    except OSError:
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
        return False


def _cache_write(cp, text):
    body = text.encode("utf-8", "surrogatepass")            # a lone surrogate round-trips; it no longer raises (S6)
    head = (_CACHE_HEAD % (CACHE_FORMAT, len(body), hashlib.sha256(body).hexdigest())).encode("ascii")
    return _atomic_write(cp, head + body)


def _cache_read(cp):
    """The text of the cache entry `cp`, or None: a missing, cut, damaged or foreign entry is a miss, never a text."""
    try:
        with io.open(cp, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    nl = data.find(b"\n")
    head = data[:nl].decode("ascii", "replace").split(" ") if nl > 0 else []
    body = data[nl + 1:]
    if len(head) != 6 or head[:4] != ["krokai", "text", "cache", CACHE_FORMAT] or head[4] != str(len(body)):
        return None
    if hashlib.sha256(body).hexdigest() != head[5]:
        return None
    try:
        return body.decode("utf-8", "surrogatepass")
    except UnicodeDecodeError:
        return None


def _alpha_tokens(s):
    return len(re.findall(r"[A-Za-z]+", s))


def _form_values_fitz(path):
    """The same question answered through PyMuPDF widgets, for installs that have fitz but not
    pypdf (R77, #355 / F5 - the field reader was single-engine while the text reader was dual).

    The `/Off` discipline is kept by TYPE here rather than by the slash: fitz strips the name-
    object slash, so an unticked checkbox reports the bare word `Off` - exactly the string a text
    field may legitimately contain. `field_type` says which is which; only checkbox/radio `Off`
    is the absence of an answer.
    """
    try:
        fitz = _pdfengine.load()
    except Exception:
        return ""
    try:
        doc = fitz.open(path)
    except Exception:
        return ""
    out = []
    try:
        boxes = {getattr(fitz, "PDF_WIDGET_TYPE_CHECKBOX", 2),
                 getattr(fitz, "PDF_WIDGET_TYPE_RADIOBUTTON", 5)}
        sig = getattr(fitz, "PDF_WIDGET_TYPE_SIGNATURE", 7)
        for page in doc:
            for w in (page.widgets() or []):
                try:
                    if w.field_type == sig:
                        continue
                    v = w.field_value
                except Exception:
                    continue
                if v is None or not isinstance(v, (str, int, float)):
                    continue
                v = str(v).strip()
                if not v or (w.field_type in boxes and v == "Off"):
                    continue
                out.append("%s = %s" % (w.field_name, v.lstrip("/")))
    finally:
        doc.close()
    if not out:
        return ""
    return "[FORM FIELDS: %d filled]\n" % len(out) + "\n".join(out)


@_names_file
def _form_values(path):
    """`field name = value` for every FILLED field of an AcroForm PDF. Empty string if none.

    🔴 The name, not the position. A reviewer of the sister project's equivalent left one warning
    worth carrying: the field NAME contains the item number (`Pt8Line16_YesNo`) and can be trusted;
    the on-page reading order cannot. On page 10 of an I-485 a naive text read shifts items 14-17 by
    one, which is the difference between *"have you worked without authorization"* and *"have you
    violated the terms of your status"*. So the pairing here is name-to-value and never
    position-to-value, and the name is emitted with the value so a human can see which is which.

    Checkboxes whose value is `/Off` are dropped: an unticked box is the absence of an answer, and
    writing "Off" into the corpus invents a word the document does not contain - the same class as
    a scraper artefact, which is why this reader exists.
    """
    try:
        import pypdf
    except Exception:
        return _form_values_fitz(path)
    try:
        fields = pypdf.PdfReader(path).get_fields() or {}
    except Exception:
        # Not a form, encrypted, or malformed FOR THIS ENGINE - the other engine still gets to
        # answer before the silence. Silent stays right when both say nothing.
        return _form_values_fitz(path)
    out = []
    for name, f in fields.items():
        try:
            v = f.get("/V")
            ftype = str(f.get("/FT") or "")
        except Exception:
            continue
        if v is None:
            continue
        # 🔴🔴 A SIGNATURE FIELD IS NOT AN ANSWER, AND ITS VALUE IS NOT A STRING.
        #
        # This reader was added in 0.6.0 to fix a real defect - a filled USCIS form reading as
        # blank - and it opened a new one, which is the shape worth remembering: fixing a false
        # negative by widening what gets indexed will widen it too far unless something says stop.
        #
        # A digitally signed PDF - every govinfo download is one - carries a `/Sig` field whose
        # `/V` is a DICTIONARY holding the PKCS#7 certificate chain. `str()` of it is kilobytes of
        # hex, and it went straight into the corpus. Measured here on a signed fixture: 4 267
        # characters of certificate, of which the phrase "U.S. Government Printing Office,
        # Washington" came back **VERIFIED as law**. The sister project measured the scale on a
        # real library: 9 files of 73, 454 KB, 16 % of its search index, with `Washington`
        # appearing 14 times and `Government` 22 times inside blobs whose documents contain
        # neither word.
        #
        # Both tests are needed, and they fail independently. `/FT` names the field type where the
        # writer set it; the scalar test catches a signature dictionary reached through a widget
        # annotation that did not. A real answer is always a string or a number - never a
        # container - so refusing containers cannot drop one.
        if ftype == "/Sig":
            continue
        if not isinstance(v, (str, int, float)):
            continue
        v = str(v).strip()
        # 🔴 `/Off` with the slash, and nothing else. A reviewer found the earlier form dropping
        # `"Off"` too - and `Off` is a legitimate value for a TEXT field ("Mode: Off"), so a real
        # answer disappeared from the corpus with no warning. The slash is what makes it a PDF name
        # object, i.e. the unticked state of a checkbox rather than a word somebody typed.
        if not v or v == "/Off":
            continue
        out.append("%s = %s" % (name, v.lstrip("/")))
    if not out:
        return ""
    return "[FORM FIELDS: %d filled]\n" % len(out) + "\n".join(out)


# 🔴 K135 (2026-12-05): A DETACHED ACCENT IS JOINED TO ITS LETTER ONLY WHERE THE PAGE'S GEOMETRY PROVES IT SITS ON IT.
#
# A Federal Register PDF prints «é» as «e» plus an acute accent glyph drawn over it, and the text of the page then reads
# «fiance´(e)» (the measurement is in the note above `normalize.SPACING_ACCENTS`). Only the page knows whether a «´» is
# half of a letter: PDFs also print it as an apostrophe, a backtick as a quotation mark, a cedilla glyph as a comma, and
# an OCR layer reads specks as «~». PyMuPDF gives each glyph's box (`rawdict`, read with the plain text's own flags: its
# glyph sequence equals the plain text's on all 213 pages of the two shelves that carry one of these marks); pypdf
# gives none. The rule is poppler's (TextWord::addCombining): a spacing accent is the half of the letter next to it when
# the centres of the two glyphs stand closer than a share of the letter's width and their baselines closer than 0.4 of
# the size. poppler's share is 0.3. Measured: all 59 detached accents on the two shelves within 0.001 of the letter's
# width; everything else at least 0.323 away - a comma that a court opinion's font prints as a cedilla glyph («New
# York¸ 588 U.S.», its glyph widths inflated) one hair over 0.3, every OCR tilde and backtick quotation mark 0.73 or
# more. A wrong join changes a letter («Yorķ»); a missed one keeps today's text. So the share here is half poppler's.
# pypdf's text gets the joins PyMuPDF's geometry proved on the SAME page, each found by the letters around it (spaces
# aside, the engines space a line differently); with PyMuPDF missing nothing is joined - the text then reads as before.
# Bumped EXTRACTOR_VERSION: a cache written before this keeps «fiance´».
_ACCENT_MID = 0.15
_ACCENT_BASE = 0.4
_ACCENT_CTX = 8


def _accent_key(seq, lo, hi):
    """The letters around a letter-and-accent pair at `seq[lo:hi + 1]` (a page's characters without spaces)."""
    return seq[max(0, lo - _ACCENT_CTX):lo], seq[lo:hi + 1], seq[hi + 1:hi + 1 + _ACCENT_CTX]


def _accent_joins(fitz, pg, text):
    """K135: `(text, plan)` - PyMuPDF's text of the page `pg` with every accent its geometry proves composed onto its
    letter, and `plan` (each joined pair's `_accent_key` with its count, None when nothing was joined) for
    `_apply_joins`."""
    if not any(ord(c) in SPACING_ACCENTS for c in text):
        return text, None
    try:
        raw = pg.get_text("rawdict", flags=fitz.TEXTFLAGS_TEXT)
    except Exception:                                   # noqa: BLE001 - the plain text stands
        return text, None
    glyphs = [(ch.get("c", ""), ch["bbox"], ch["origin"], sp.get("size") or 0.0)
              for b in raw.get("blocks", ()) for ln in b.get("lines", ()) for sp in ln.get("spans", ())
              for ch in sp.get("chars", ())]
    gk = [k for k, g in enumerate(glyphs) if g[0] and not g[0].isspace()]
    tk = [i for i, c in enumerate(text) if not c.isspace()]
    if len(gk) != len(tk) or any(glyphs[k][0] != text[i] for k, i in zip(gk, tk)):
        return text, None                               # the two views of the page disagree: join nothing
    at = {k: n for n, k in enumerate(gk)}               # glyph index -> its place among the page's non-space characters
    seq = "".join(text[i] for i in tk)
    joins = {}                                          # place of the accent -> place of its letter
    for k, (c, bb, org, size) in enumerate(glyphs):
        if ord(c) not in SPACING_ACCENTS:
            continue
        for j in (k - 1, k + 1):                        # the letter drawn before it first - every measured accent's
            if not 0 <= j < len(glyphs) or j not in at:
                continue
            c2, bb2, org2, size2 = glyphs[j]
            w2 = bb2[2] - bb2[0]
            if (c2.isalpha() and ord(c2) not in SPACING_ACCENTS and w2 > 0
                    and abs((bb[0] + bb[2]) / 2 - (bb2[0] + bb2[2]) / 2) < _ACCENT_MID * w2
                    and abs(org[1] - org2[1]) < _ACCENT_BASE * max(size, size2, 1e-6)):
                joins[at[k]] = at[j]
                break
    if not joins:
        return text, None
    chars, plan = list(text), {}
    for a, l in joins.items():
        chars[tk[l]] = compose_accent(text[tk[l]], text[tk[a]])
        chars[tk[a]] = ""
        key = _accent_key(seq, min(a, l), max(a, l))
        plan[key] = plan.get(key, 0) + 1
    return "".join(chars), plan


def _apply_joins(text, plan):
    """K135: pypdf's text of a page with the joins PyMuPDF's geometry proved on the same page (`_accent_joins`): an
    accent next to a letter is composed onto it only where the letters around the pair match a proven one."""
    if not plan or not any(ord(c) in SPACING_ACCENTS for c in text):
        return text
    tk = [i for i, c in enumerate(text) if not c.isspace()]
    seq = "".join(text[i] for i in tk)
    left = dict(plan)
    chars = list(text)
    for a, c in enumerate(seq):
        if ord(c) not in SPACING_ACCENTS:
            continue
        for l in (a - 1, a + 1):
            if (not 0 <= l < len(seq) or not seq[l].isalpha() or ord(seq[l]) in SPACING_ACCENTS
                    or not chars[tk[l]]):
                continue
            key = _accent_key(seq, min(a, l), max(a, l))
            if left.get(key):
                left[key] -= 1
                chars[tk[l]] = compose_accent(chars[tk[l]], c)
                chars[tk[a]] = ""
                # the geometry proved the mark sits ON the letter (no glyph between them in PyMuPDF's view), so a space
                # pypdf puts between the two («Fiance ´(e)», once on the publishers' shelf) is its own artifact
                for i in range(min(tk[a], tk[l]) + 1, max(tk[a], tk[l])):
                    chars[i] = ""
                break
    return "".join(chars)


def _fitz_pages(fitz, d):
    """K135: PyMuPDF's page texts of the open document `d`, the accents its geometry proves composed, and per page
    the plan for pypdf's text of the same page (`_apply_joins`)."""
    pages, plans = [], []
    for pg in d:
        t, plan = _accent_joins(fitz, pg, pg.get_text())
        pages.append(t)
        plans.append(plan)
    return pages, plans


def _pypdf_joined(pparts, plans):
    """K135: pypdf's page texts with PyMuPDF's proven joins, when both engines read the same number of pages."""
    if not plans or not any(plans) or len(plans) != len(pparts):
        return pparts
    return [_apply_joins(t, p) for t, p in zip(pparts, plans)]


# 🔴 K448 (2026-12-27): A SPACE PYPDF PUTS BETWEEN TWO GLYPHS THAT TOUCH IS ITS OWN - PYMUPDF'S GEOMETRY DECIDES.
#
# pypdf decides a word space from the operators (a TJ offset, a new text object, a font change), and that rule moves
# between its releases (its own tracker, late 2026: a space after a mid-word font change since 7.1.0, closed unfixed; spaces
# inside Type 3 words since 7.3.0). Matter of Dhanasar, the decision every EB-2 NIW petition quotes: EOIR's PDF draws «cons»
# and «ider» as two text objects on one baseline, pypdf 6.21.4 printed «we cons ider its potential prospective impact», and
# the decision's own sentence read ALTERED while the broken form read VERIFIED. pypdf 7.4.2 prints that page whole but splits
# words elsewhere on the same shelves («indi vidual's», «th ese types of evid ence» in AAO decisions): measured over 366 law
# PDFs, 449 such spaces between letters in 20 files under 7.4.2, and more under 6.21.4. The chooser cannot see it - a few
# spaces in thousands of words move no count. PyMuPDF gives every glyph's box, so a whitespace run pypdf prints between two
# letters or marks is taken out where PyMuPDF prints no space there and draws the two glyphs one right after the other: one
# baseline, one size, one direction, and a gap under poppler's word break (minWordBreakSpace, 0.1 of the size; an overlap
# past its minDupBreakOverlap, 0.2, breaks too). The same census: spaces both engines print stand at 0.105 of the size or
# more at their thousandth percentile, letters inside a word at 0.056 or less; where PyMuPDF glued words pypdf spaced (two
# BIA decisions, «andImmigrationServices») every gap stood at 0.1 or more and nothing is joined. A raised footnote digit is
# on another baseline and keeps its space. Only a page whose two readings hold the same letters, and whose glyph list
# matches PyMuPDF's text, is touched; PyMuPDF missing, a page it composed an accent on (K135), or any doubt - pypdf's text
# stands as it was. The checker forgives nothing new: the corpus copy is repaired (AGENTS.md).
_JOIN_GAP = 0.1
_JOIN_OVERLAP = 0.2
_JOIN_BASE = 0.1
_JOIN_SIZE = 0.1

# 🔴 K449b (2026-12-28): ON AN OCR LAYER THE BOXES ARE THE OCR ENGINE'S, NOT THE PRESS'S - A RUN STRETCHED AGAINST THE
# NEXT HIDES ITS BLANK.
#
# K448's proof is typographic: a typeset glyph's box is where the press put the letter. An OCR layer (the AAO's decisions:
# Adobe Paper Capture, invisible text in render mode 3, each word its own run positioned by its own text matrix) draws
# each run stretched to the box the engine found in the scan. «Matter of Dhanasar»: «of» is drawn 1.195 times wider than
# high, without its trailing space, and its stretched letters end 0.097 of the size before «Dhanasar» - under K448's
# 0.1, so the space pypdf 6.x printed went, and a correct quotation of the decision read ALTERED (`check --filing`: «to
# fix»). Measured on 166 law PDFs under pypdf 6.21.4: K448 took out 395 real word spaces in 133 AAO decisions, and every
# one sat after a run larger than the next (PyMuPDF's size grows with the stretch: 12.79 against 11.70 here; the smallest
# difference 1.8 %); of the 352 joins it made right there (a possessive, a comma, a word the OCR split in two), 342 did
# not. So on a page krokai counts as OCR (`OCR_PAGE_SHARE` of its characters invisible, `_classify`'s rule) a space is
# taken out only where the first glyph is not larger than the second by more than half a percent: a squeezed or equal
# run's box is no wider than its letters, a stretched one's is. Under pypdf 7.4.2 this changes nothing measured (all 99
# OCR joins had the first run equal or smaller). pypdf 7.1.0 and later print no space there at all («ofDhanasar», 1 771
# function-word glues after a stretched run on the same shelf): that reading stands, because neither the layer's boxes
# nor the scan's own blank between the two letters (0.08 - 0.20 of the size between words, up to 0.15 inside a word the
# OCR split into runs) separates a lost space from a split word - the OCR advisory names it to the drafter.
_JOIN_OCR_WIDER = 0.005


def _nonspace(text):
    """K448: `(seq, ws, at)` - the non-space characters of `text`, whether whitespace stands before each, and where each
    stands in `text`."""
    seq, ws, at, prev = [], [], [], False
    for i, c in enumerate(text):
        if c.isspace():
            prev = True
            continue
        seq.append(c)
        ws.append(prev)
        at.append(i)
        prev = False
    return "".join(seq), ws, at


def _touching(glyphs, seq, cand, ocr=False):
    """K448: of the places `cand` (n: between non-space characters n - 1 and n of `seq`, PyMuPDF's text of a page), those
    whose two glyphs touch - `glyphs` is PyMuPDF's glyph list of the page, `(char, bbox, origin, size, dir)` each. Nothing
    when the glyph list's characters are not the text's (spaces aside). K449b: on an OCR page (`ocr`), never after a
    glyph larger than the next (its run stretched against the next: its box is wider than its letters)."""
    gk = [k for k, g in enumerate(glyphs) if g[0] and not g[0].isspace()]
    if len(gk) != len(seq) or any(glyphs[k][0] != c for k, c in zip(gk, seq)):
        return []
    out = []
    for n in cand:
        k1, k2 = gk[n - 1], gk[n]
        if k2 != k1 + 1:                                    # a glyph between the two - a space PyMuPDF drew, a mark
            continue
        _c1, b1, o1, s1, d1 = glyphs[k1]
        _c2, b2, o2, s2, d2 = glyphs[k2]
        size = max(s1, s2)
        if size <= 0 or abs(s1 - s2) > _JOIN_SIZE * size or abs(o1[1] - o2[1]) > _JOIN_BASE * size:
            continue                                        # another size or baseline: a footnote digit, a new line
        if min(d1[0], d2[0]) < 0.99 or max(abs(d1[1]), abs(d2[1])) > 0.01:
            continue                                        # a turned line: its boxes do not run left to right
        if ocr and s1 - s2 > _JOIN_OCR_WIDER * size:
            continue                                        # K449b: an OCR run stretched against the next - its blank hides
        if -_JOIN_OVERLAP <= (b2[0] - b1[2]) / size < _JOIN_GAP:
            out.append(n)
    return out


def _unsplit_page(fitz, pg, ptext, ftext, ocr=False):
    """K448: pypdf's text `ptext` of the page `pg` with each whitespace run inside a word taken out, where PyMuPDF's text
    `ftext` of the same page holds the same letters and its geometry proves the two glyphs touch (K449b: `ocr` - the page
    is an OCR layer, `_touching`)."""
    ps, pw, pat = _nonspace(ptext)
    fs, fw, _fat = _nonspace(ftext)
    if not ps or ps != fs:
        return ptext
    cand = [n for n in range(1, len(ps)) if pw[n] and not fw[n]]
    if not cand:
        return ptext
    try:
        raw = pg.get_text("rawdict", flags=fitz.TEXTFLAGS_TEXT)
    except Exception:                                       # noqa: BLE001 - pypdf's text stands
        return ptext
    glyphs = [(ch.get("c", ""), ch["bbox"], ch["origin"], sp.get("size") or 0.0, ln.get("dir", (1.0, 0.0)))
              for b in raw.get("blocks", ()) for ln in b.get("lines", ()) for sp in ln.get("spans", ())
              for ch in sp.get("chars", ())]
    join = _touching(glyphs, fs, cand, ocr)
    if not join:
        return ptext
    out, last = [], 0
    for n in join:
        out.append(ptext[last:pat[n - 1] + 1])
        last = pat[n]
    out.append(ptext[last:])
    return "".join(out)


def _ocr_page(vis, inv):
    """K449b: a page krokai counts as an OCR layer - `OCR_PAGE_SHARE` of its characters invisible (`_classify`'s rule)."""
    return inv > 0 and inv >= OCR_PAGE_SHARE * (vis + inv)


def _pypdf_unsplit(fitz, d, pparts, fpages, plans, counts=None):
    """K448: pypdf's page texts with the spaces inside words PyMuPDF's geometry proves taken out (`_unsplit_page`) - only
    when both engines read the same pages, never on a page PyMuPDF composed an accent on (its text is no longer its
    glyphs'). K449b: `counts` - the pypdf pass's (visible, invisible) characters per page; an OCR page joins less."""
    if len(pparts) != len(fpages) or len(fpages) != d.page_count:
        return pparts
    ocr = [_ocr_page(*c) for c in counts] if counts and len(counts) == len(pparts) else [False] * len(pparts)
    out, hit = list(pparts), False
    for i, (pt, ft) in enumerate(zip(pparts, fpages)):
        if plans and plans[i] is not None:
            continue
        try:
            t = _unsplit_page(fitz, d[i], pt, ft, ocr[i])
        except Exception:                                   # noqa: BLE001 - pypdf's text of the page stands
            continue
        if t is not pt:
            out[i], hit = t, True
    return out if hit else pparts


# 🔴 K099c (2026-12-05): A FOOTNOTE REFERENCE IS NAMED BY THE PAGE THAT PRINTS IT - ITS TYPOGRAPHY OR ITS MARKUP, NEVER
# ITS SHAPE.
#
# A decision's PDF prints a small raised «3» after «statute.», a Policy Manual page `<sup>[1]</sup>`, a GPO text «\1\».
# A drafter who quotes the passage leaves the reference out, as legal style does, and the comparison read the missing
# digit as a changed word: OPERATOR («the rule may be inverted») or SCATTERED in about 98 % of 130-150 sampled places per
# law shelf and engine set (a census of two shelves). The text alone cannot tell a reference from the law's own digits:
# on a publishers' shelf 5 326 digits stand glued to a word exactly like a reference and are NOT raised («RULES2»,
# «AC21» - the Federal Register's running furniture), and «within [90] days» is the law's own bracket (R76). So a
# reference counts only where the page proves it (`footnote_refs`; `verify.check` asks a second reading with them out):
#   * a PDF: a 1-3 digit span PyMuPDF measures smaller (<= 0.85 of the size of the text just before it), raised (its
#     baseline 0.15-0.8 of that size higher) and glued (it starts -0.5..0.6 of that size from that text's end) - 1 231
#     and 5 376 such references on the two shelves, all but one also carrying PyMuPDF's superscript flag, which nothing
#     here requires (MuPDF's flag catches «many, not all»). The text before it is looked for on the whole page, not in
#     its block: a 6 pt «2» after «itself,» stood in a block of its own and a per-block census missed it;
#   * an HTML / XML page: a `<sup>`, `<SU>` (the Federal Register's and eCFR's XML), a USLM `footnoteRef` or a link to
#     a footnote anchor (`#footnote-N`, `#fnN`, Word's `#_ftnN`) whose text is 1-3 digits, bare or bracketed;
#   * GPO's plain-text notation «\N\»; a Unicode superscript digit glued to a word or a mark;
#   * a bracketed «[N]» glued to a word or a mark, only in a file whose bracketed numbers rise the way footnotes are
#     numbered - Policy Manual text saved as Markdown or printed to PDF (389 in 18 files of one shelf), never a script's
#     «a[1]» or a form's field name «pageSet[0]».
# PyMuPDF's measurement is kept beside the extraction (FOOTNOTES_VERSION); without PyMuPDF a PDF proves nothing.
FOOTNOTES_VERSION = "1"
_FN_MEMO = {}
_FN_SMALL = 0.85
_FN_RISE = (0.15, 0.8)
_FN_GAP = (-0.5, 0.6)
_FN_CTX = 12
_FN_MIN_CTX = 6
_FN_DIGITS_RE = re.compile(r"\d{1,3}")
_FN_INNER_RE = re.compile(r"\[?\s*\d{1,3}\s*\]?")
_FN_PUA = (chr(0xE000), chr(0xE001))
_FN_LINK_RE = re.compile(r"<a\b[^>]*\bhref\s*=\s*[\"']#(?:footnote|fn|_ftn)[^\"']*[\"'][^>]*>(.*?)</a\s*>", re.S | re.I)
_FN_SUP_RE = re.compile(r"<(sup|su)\b[^>]*>(.*?)</\1\s*>", re.S | re.I)
_FN_REF_RE = re.compile(r"<ref\b[^>]*footnoteRef[^>]*>(.*?)</ref\s*>", re.S | re.I)
SUPERSCRIPT_DIGITS = chr(0x2070) + chr(0xB9) + chr(0xB2) + chr(0xB3) + "".join(chr(c) for c in range(0x2074, 0x207A))
_SUP_REF_RE = re.compile("(?<=[^\\s])([" + SUPERSCRIPT_DIGITS + "]{1,3})")
_GPO_REF_RE = re.compile(r"\\(\d{1,3})\\")
_BRACKET_REF_RE = re.compile("(?:(?<=[A-Za-z][A-Za-z])|(?<=[.,;:)\"'" + chr(0x2019) + chr(0x201D) + "]))"
                             r"\[([1-9]\d{0,2})\](?=\s|$|[.,;:)])")


def sup_digits(s):
    """K099c: «³» -> «3» - the digits a run of Unicode superscript digits stands for."""
    return "".join(str(SUPERSCRIPT_DIGITS.index(c)) for c in s if c in SUPERSCRIPT_DIGITS)


def _pdf_footnote_keys(path):
    """K099c: `[(before, digits)]` - every footnote reference PyMuPDF's geometry proves in the PDF `path` (the note
    above), with up to 12 non-space characters of the text just before it; None when PyMuPDF is missing."""
    try:
        fitz = _pdfengine.load()
    except ImportError:
        return None
    out = []
    try:
        d = fitz.open(path)
    except Exception:                                   # noqa: BLE001 - an unreadable PDF proves nothing
        return out
    try:
        for pg in d:
            try:
                dd = pg.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)
            except Exception:                           # noqa: BLE001
                continue
            spans = []
            for bi, b in enumerate(dd.get("blocks", ())):
                for ln in b.get("lines", ()):
                    dx, dy = ln.get("dir", (1.0, 0.0))
                    if dx < 0.99 or abs(dy) > 0.01:
                        continue                        # a turned line: its boxes do not run left to right
                    for sp in ln.get("spans", ()):
                        if sp.get("text", "").strip() and (sp.get("size") or 0) > 0:
                            spans.append((bi, sp))
            if not spans:
                continue
            top = max(sp["size"] for _b, sp in spans)
            ends = sorted((sp["bbox"][2], j) for j, (_b, sp) in enumerate(spans))
            xs = [e for e, _j in ends]
            for k, (_bk, sp) in enumerate(spans):
                dg = sp["text"].strip()
                if not _FN_DIGITS_RE.fullmatch(dg) or sp["size"] > _FN_SMALL * top:
                    continue
                x0, best = sp["bbox"][0], None
                for _e, j in ends[bisect.bisect_left(xs, x0 - _FN_GAP[1] * top):
                                  bisect.bisect_right(xs, x0 - _FN_GAP[0] * top)]:
                    pv = spans[j][1]
                    ps = pv["size"]
                    if j == k or sp["size"] > _FN_SMALL * ps:
                        continue
                    gap = (x0 - pv["bbox"][2]) / ps
                    rise = (pv["origin"][1] - sp["origin"][1]) / ps
                    if (_FN_RISE[0] <= rise <= _FN_RISE[1] and _FN_GAP[0] <= gap <= _FN_GAP[1]
                            and (best is None or abs(gap) < best[0])):
                        best = (abs(gap), j)
                if best is None:
                    continue
                j = best[1]
                run = "".join(s["text"] for b2, s in spans[max(0, j - 8):j + 1] if b2 == spans[j][0])
                before = "".join(normalise(run).split())[-_FN_CTX:]
                if len(before) >= _FN_MIN_CTX:
                    out.append((before, dg))
    finally:
        d.close()
    return out


def _pdf_footnote_keys_cached(path, cache_dir):
    """K099c: `_pdf_footnote_keys`, measured once per file version and kept beside the extraction."""
    try:
        key = _layer_key(path)
    except OSError:
        return None
    if key in _FN_MEMO:
        return _FN_MEMO[key]
    fp = (_cache_path(path, cache_dir)[:-4] + ".footnotes.json") if cache_dir else None
    if fp and os.path.exists(fp):
        try:
            with io.open(fp, encoding="utf-8") as fh:
                got = json.load(fh)
            if got.get("v") == FOOTNOTES_VERSION:
                _FN_MEMO[key] = [tuple(x) for x in got["keys"]]
                return _FN_MEMO[key]
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
    keys = _pdf_footnote_keys(path)
    if keys is not None:                                # PyMuPDF missing: nothing measured, nothing kept
        _FN_MEMO[key] = keys
        if fp:
            _write_layer(fp, {"v": FOOTNOTES_VERSION, "keys": [list(k) for k in keys]})
    return keys


def _locate_refs(text, keys):
    """K099c: the spans of `text` holding the PDF references `keys`, each found by the non-space characters before it
    and its digits (the engines space a line differently); a key found more often than the page printed it is dropped -
    an ambiguous place is never named."""
    if not keys:
        return []
    tk = [i for i, c in enumerate(text) if not c.isspace()]
    seq = "".join(text[i] for i in tk)
    out = []
    for (before, dg), n in collections.Counter(keys).items():
        hits, i = [], seq.find(before + dg)
        while i >= 0 and len(hits) <= n:
            a = i + len(before)
            if not seq[a + len(dg):a + len(dg) + 1].isdigit():     # «…itself,2», never the «2» of «…itself,25»
                hits.append(a)
            i = seq.find(before + dg, i + 1)
        if len(hits) == n:
            out += [(tk[a], tk[a + len(dg) - 1] + 1, dg, "pdf") for a in hits]
    return out


def _markup_refs(path, text):
    """K099c: the spans of `text` (the page's `corpus_text`) its HTML / XML marks as footnote references - the page is
    read again with each such element's text between two private-use characters, and used only when, without them, that
    reading equals `text` exactly (nothing is guessed)."""
    a, b = _FN_PUA
    try:
        with open(path, "rb") as fh:
            raw = _decode_text(fh.read())
    except OSError:
        return []
    if a in raw or b in raw:
        return []
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)

    def wrap(m):
        g = m.lastindex
        if not _FN_INNER_RE.fullmatch(re.sub(r"<[^>]+>", "", m.group(g)).strip()):
            return m.group(0)
        s0 = m.start()
        return m.group(0)[:m.start(g) - s0] + a + m.group(g) + b + m.group(0)[m.end(g) - s0:]
    # The element around the number first: the live Policy Manual nests `<sup>[1]</sup>` in a link to «#footnote-1»,
    # the Federal Register's page a link holding the bare «1» in `<sup>[ … ] </sup>` (both read 2026-12-05); a pair
    # inside a pair counts once, as the outer one.
    for rx in (_FN_SUP_RE, _FN_REF_RE, _FN_LINK_RE):
        raw = rx.sub(wrap, raw)
    if a not in raw:
        return []
    raw = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    s = normalise(strip_scrape_artifacts(_text_finish(raw, path.lower())))
    out, spans, opened, depth, i = [], [], None, 0, 0
    while i < len(s):
        c = s[i]
        i += 1
        if c != a and c != b:
            out.append(c)
            continue
        if out and out[-1] == " " and s[i:i + 1] == " ":
            i += 1                                      # « x » around a mark -> the one space the plain reading has
        if c == a:
            depth += 1
            if depth == 1:
                opened = len(out)
            continue
        depth = max(0, depth - 1)
        if depth == 0 and opened is not None:
            lo, hi = opened, len(out)
            while lo < hi and out[lo] == " ":
                lo += 1
            while hi > lo and out[hi - 1] == " ":
                hi -= 1
            if hi > lo:
                spans.append((lo, hi))
            opened = None
    if "".join(out) != text:
        return []
    return [(lo, hi, "".join(ch for ch in text[lo:hi] if ch.isdigit()), "markup") for lo, hi in spans]


def _text_refs(text, pdf):
    """K099c: the references a text proves by its own notation - GPO's «\\N\\» (not in a PDF's text), a superscript
    digit glued to a word or a mark, and a glued «[N]» where the file's bracketed numbers rise as footnotes do."""
    out = [] if pdf else [(m.start(), m.end(), m.group(1), "gpo") for m in _GPO_REF_RE.finditer(text)]
    out += [(m.start(1), m.end(1), sup_digits(m.group(1)), "sup") for m in _SUP_REF_RE.finditer(text)]
    br = list(_BRACKET_REF_RE.finditer(text))
    nums = [int(m.group(1)) for m in br]
    if len(nums) >= 2 and sum(1 for x, y in zip(nums, nums[1:]) if y > x) >= 0.75 * (len(nums) - 1):
        out += [(m.start(), m.end(), m.group(1), "bracket") for m in br]
    return out


def footnote_refs(path, text, cache_dir=None):
    """K099c: `[(start, end, digits, kind)]` - every footnote reference the file `path` PROVES (the note above) as a span
    of `text`, its `corpus_text`; sorted, never overlapping. kind: «pdf» (typography), «markup», «gpo», «sup»,
    «bracket»."""
    low = path.lower()
    pdf = low.endswith(".pdf")
    out = []
    if pdf:
        out += _locate_refs(text, _pdf_footnote_keys_cached(path, cache_dir))
    elif low.endswith((".html", ".htm", ".xml")):
        out += _markup_refs(path, text)
    out += _text_refs(text, pdf)
    keep, last = [], -1
    for r in sorted(out):
        if r[0] >= last and r[3]:
            keep.append(r)
            last = r[1]
    return keep


def _choose_extraction(primary, alt):
    """Which of two extractions of the SAME pages to keep, and why. Returns `(text, reason)`.

    Two opposite failure modes share this decision, and a rule tuned for one silently hands wins to
    the other:

    * **splitting** - the engine breaks words apart (`resu lt`), which INFLATES its token count.
      Measured on a real 66-PDF corpus: worst case +51 %, on a controlling opinion.
    * **truncation** - the engine returns a fragment that is still long enough to look alive.
      Measured in a sister project: a 50-word extraction beat a 5 000-word one, because the rule
      only knew "fewer tokens means fewer split words".

    🔴 Confirmed by probe against THIS file, 2026-08-03: a 50-token primary above the dead-text
    floor was kept over a 5 000-token alternate. The two failure modes are told apart on two
    DIFFERENT axes: truncation by character count (splitting only inserts spaces, so it cannot
    double the length; losing pages can), splitting by token count. A single shared threshold was
    tried first and a control sat exactly on it - the axes, not the number, are the fix.
    """
    p, a = primary.strip(), alt.strip()
    if len(p) < MIN_TEXT_LAYER <= len(a):
        return alt, "primary extraction dead"
    # 🔴 K093: an EMPTY primary used to win here whenever the alternate was under the floor too - so
    # with pypdf absent (or failing on the file) a short PyMuPDF text came back '' and a real short
    # document read as «no text at all», while pypdf alone kept the same text (BACKLOG K010, found by
    # K003's fixture). Some text beats none; the length rules below are for two texts.
    if not p:
        return alt, ("primary extraction empty" if a else "")
    if not a:
        return primary, ""
    tp, ta = _alpha_tokens(primary), _alpha_tokens(alt)
    # 🔴 Truncation needs BOTH axes to agree, and it is tested in BOTH directions. Two findings
    # from one outside review, each confirmed by execution before it was believed:
    #   * an alternate 1.8x longer (primary lost ~45 %) sat under a lone 2x character threshold;
    #   * worse, the split rule fired in the WRONG DIRECTION: with a complete primary and a
    #     truncated ALTERNATE, "more tokens than the other side" read as "primary split words"
    #     and the truncated copy won. "More tokens" means MORE TEXT unless the characters say
    #     otherwise - so the split diagnosis only stands when the character counts are close.
    # Splitting inserts separators: tokens rise, characters barely move. Losing text moves both.
    if len(a) > len(p) * 1.3 and ta > tp * 1.3:
        return alt, "primary truncated: %d chars against %d" % (len(p), len(a))
    if len(p) > len(a) * 1.3 and tp > ta * 1.3:
        return primary, ""                    # the ALTERNATE is the truncated one
    # 1.15, not 1.01. A reviewer built the counter-case for the hair trigger: a complete primary
    # with TWO line-break-hyphen splits (+2 tokens) lost to an alternate missing a whole
    # paragraph, because 102 > 101.0. Real word-splitting inflates tokens by half (measured
    # +51 %); a couple of artefacts is ~2 % and must never flip the choice to a shorter text.
    if tp > ta * 1.15:
        return alt, "primary split words: %d tokens against %d" % (tp, ta)
    return primary, ""


@_names_file
def read_pdf(path, cache_dir=None):
    """Extract with **both** available engines and keep the one that did not break words apart.

    Two separate defects live here, and the second hid behind the first for a long time.

    1. **A dead extraction.** Some engines return almost nothing on a PDF another engine reads
       fine. Easy to detect: near-zero characters.

    2. 🔴 **A COMPLETE but word-broken extraction** - `resu lt`, `unauthor ized`, `per iod`. This
       passes a "did we get any text" gate and gets cached. Measured across a real 66-PDF corpus:
       four files where the first engine reports MORE alphabetic tokens than the second, i.e. it
       split words. The worst was a controlling court of appeals opinion at 3 295 tokens against
       2 179 - **51 % inflation** - and that case was one of three the whole argument rested on.

       Why it matters beyond tidiness: a verbatim quotation crossing such a break degrades to a
       punctuation-level verdict rather than a false miss, so it is not loud. But a degraded verdict
       is exactly what invites *"must be an extraction artefact"* - and that phrase is a
       **conclusion, not an explanation**. It is the bin where real errors hide.

       Fewer tokens over the same pages means fewer split words - UNLESS the shortfall is so large
       that it means lost text instead. Both readings of "fewer" are real and they point at
       opposite choices, so the decision lives in ``_choose_extraction`` with the arithmetic that
       separates them; the measured split inflation tops out near +51 %, while truncation loses
       text by multiples.

    🔴 A near-empty result is **never cached**. An earlier version wrote the empty result and keyed
    the cache on (path, size, mtime) alone, so installing the second engine tomorrow would change
    nothing: the poisoned entry would be served until the FILE changed, which for a downloaded
    statute is never.
    """
    ckey = os.path.normcase(os.path.abspath(path))
    _CIPHER.pop(ckey, None)                     # K089b: every read decides again (a cipher is never cached)
    cp = None
    if cache_dir:
        cp = _cache_path(path, cache_dir)       # K190b: the key BEFORE the read - see the write below
        got = _cache_read(cp)
        if got is not None:
            return got

    # 🔴 "NO ENGINE IS INSTALLED" AND "THIS PDF HAS NO TEXT" MUST NOT LOOK THE SAME.
    #
    # These blocks used to catch `Exception`, which swallows `ImportError` alongside a corrupt file.
    # So a plain `pip install krokai` with neither reader present returned "" from a PDF, silently,
    # and the document was then reported as checked with zero quotations found. That is the same
    # shape as the packs defect fixed in 0.7.5, one layer up: a tool that succeeds at nothing is
    # worse than one that fails, because nobody investigates a clean report.
    #
    # An empty text layer is a REAL and common answer here - a scanned statute - so it cannot be
    # turned into an error. The distinction has to be drawn at the import, not at the result.
    have_engine = False
    used = [False, False]                       # K190b: (pypdf, PyMuPDF) that really read this file

    primary, pparts, fpages = "", [], []          # K018: the pages each engine's text came from
    counts = engine = None
    try:
        import pypdf
    except ImportError:
        pass
    else:
        have_engine = used[0] = True
        try:
            r = pypdf.PdfReader(path)
            # K024: the render-mode count rides on this pass (see _TrCounter).
            trc = _TrCounter()
            parts = []
            for p in r.pages:
                trc.start()
                parts.append(p.extract_text(visitor_operand_before=trc.before,
                                            visitor_operand_after=trc.after) or "")
                trc.stop()
            primary, pparts = "\n".join(parts), parts
            counts, engine = trc.pages, "pypdf"
        except Exception:
            primary = ""

    alt, plans = "", None
    try:
        fitz = _pdfengine.load()
    except ImportError:
        pass
    else:
        have_engine = used[1] = True
        try:
            d = fitz.open(path)
            fpages, plans = _fitz_pages(fitz, d)        # K135: a detached accent joined where the geometry proves it
            alt = "\n".join(fpages)
            if pparts:                                  # K448: pypdf's space inside a word, where the geometry proves it
                un = _pypdf_unsplit(fitz, d, pparts, fpages, plans, counts)
                if un is not pparts:
                    primary, pparts = "\n".join(un), un
            if counts is None:              # K024: no pypdf count - the same one from PyMuPDF
                try:
                    counts, engine = [_trace_counts(pg) for pg in d], "PyMuPDF"
                except Exception:           # noqa: BLE001
                    counts = None
            d.close()
        except Exception:
            alt = ""

    if pparts and plans:                            # K135: pypdf's text gets the joins PyMuPDF's geometry proved
        joined = _pypdf_joined(pparts, plans)
        if joined is not pparts:
            primary, pparts = "\n".join(joined), joined

    if not have_engine:
        from .engines import command_for       # K089: the command for THIS Python and install layout
        raise MissingReader(
            "%s is a PDF and no PDF engine is installed, so its text was never read.\n"
            "This is NOT the same as 'the document contains no quotations' - nothing was examined.\n"
            "Install one:  %s" % (os.path.basename(path), command_for("pdf")))

    text, _why = _choose_extraction(primary, alt)
    # K018: `_choose_extraction` hands back one of the two objects it was given
    pages, pengine = (fpages, "PyMuPDF") if text is alt and text is not primary else (pparts, "pypdf")

    # 🔴 A BROKEN PSCRIPT5 PDF RETURNS TEXT THAT LOOKS ALIVE BUT IS A SUBSTITUTION CIPHER.
    #
    # Type 3 fonts from Windows virtual printers carry glyphs with no ToUnicode mapping. Both
    # engines extract *something* — often hundreds of characters — but the bytes bear no
    # relationship to what the page displays. The signature is Type 3 fonts plus a high ratio
    # of control characters (ord < 32). When detected, the repair module renders the page as an
    # image, runs OCR, and overlays a clean text layer. The repaired copy is cached so the next
    # read is fast.
    repair_failed = False
    repaired_pages = None
    ocr_gone = None
    if text and is_broken_type3(path):
        # 🔴 K007: with OCR half installed the repair died inside rapidocr («ImportError: onnxruntime is not installed»),
        # its line said «until the PDF is repaired (`krokai fix-pdf`)» - a command that stops the same way - and it
        # printed twice per `quote` (the file is read twice). What OCR lacks is now named once per file per run, with
        # the command that adds it; the cipher is still not cached, so the first run after the install repairs it.
        from .engines import ocr_problems, ocr_line
        ocr_gone = ocr_problems()
    if ocr_gone:
        repair_failed = True
        from .engines import ocr_fix
        _why, _do = ocr_fix(ocr_gone)
        _CIPHER[ckey] = ("has a broken font (Type 3 with no Unicode map): its text is a cipher this install could not "
                         "repair (%s)." % _why, _do)
        if path not in _OCR_SAID:
            _OCR_SAID.add(path)
            print("  !! %s has a broken font (Type 3 with no Unicode map): its text is a cipher, so a quotation from it "
                  "comes back NOT FOUND until OCR repairs it. %s" % (os.path.basename(path), ocr_line(ocr_gone)))
    elif ocr_gone is not None:
        try:
            from .repair import fix_broken_pdf
            import tempfile
            fd, tmp = tempfile.mkstemp(suffix=".pdf")
            os.close(fd)
            try:
                fix_broken_pdf(path, tmp)
                d2 = _pdfengine.load().open(tmp)
                pages, pengine = [pg.get_text() for pg in d2], "krokai's OCR repair"
                text = "\n".join(pages)
                repaired_pages = d2.page_count
                d2.close()
            finally:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
        except Exception as exc:
            # 🔴 R76 (F4; codex, orglm53, qwen38max, spark11 converged): this failure used to
            # be `pass` - silent - and the substitution-cipher text then passed the length
            # floor and was CACHED, so every later read served garbage without retrying, and
            # every quotation from the file read NOT_FOUND (the fabrication signal) for a
            # cause that was the corpus's. The failure is now printed and the cache write is
            # skipped so the next read retries the repair.
            repair_failed = True
            _CIPHER[ckey] = ("has a broken font (Type 3 with no Unicode map): its text is a cipher, and its OCR repair "
                             "failed (%s)." % type(exc).__name__,
                             "Repair it with `krokai fix-pdf`, put the repaired copy in its place, and run again.")
            print("  !! Type 3 repair FAILED for %s (%s: %s) - broken text kept for this run, "
                  "NOT cached; quotations from this file will misread until the PDF is repaired "
                  "(`krokai fix-pdf`)"
                  % (os.path.basename(path), type(exc).__name__, exc))

    # 🔴 A FILLED FORM IS NOT A BLANK ONE, AND THE TEXT LAYER CANNOT TELL THEM APART.
    #
    # In a fillable PDF - which is what every USCIS form is - the labels are in the page content and
    # the ANSWERS are not: they live in `/AcroForm /Fields` as `/V`. Extract the text layer alone
    # and a completed I-485 reads exactly like a blank one. Measured in the sister project on the
    # actually-filed form: **765 fields, 455 of them filled, none in the text layer.**
    #
    # Two consequences, and the second is the one that made this worth doing here. The obvious one
    # is that the content is missing. The quieter one is that a form PDF has a *thin* text layer, so
    # `no_text_layer()` calls it a scan and the tool advises OCR - advice that cannot work, for a
    # cause that is not the user's, on a file that has no image in it at all. That is the same
    # wrong-diagnosis shape as the short-source bug fixed the same day, in a different reader.
    fields = _form_values(path)
    if fields:
        text = (text or "") + "\n\n" + fields

    facts = (_repaired(repaired_pages) if repaired_pages is not None and not repair_failed
             else _classify(counts, engine) if counts is not None else None)
    if facts is not None:
        try:
            _LAYER_MEMO[_layer_key(path)] = facts
        except OSError:
            pass
    # K018: the pages of the extraction just chosen - counted here, checked where they are used
    pfacts = None if repair_failed else _page_facts(
        pages, pengine, fields,
        also=(None if repaired_pages is not None else fpages if pages is pparts else pparts))
    if pfacts is not None:
        try:
            _PAGES_MEMO[_layer_key(path)] = pfacts
        except OSError:
            pass
    if cache_dir and not repair_failed and len(text.strip()) >= MIN_TEXT_LAYER:
        # K190b: kept only when the file's key is the one read before the extraction - a file changed while it was
        # read may have given either version's text, so neither key may hold it (the next read extracts again).
        try:
            same = _cache_path(path, cache_dir) == cp and tuple(used) == _engines_present()
        except OSError:
            same = False
        if same:
            _cache_write(cp, text)
            if facts is not None:
                _write_layer(cp[:-4] + ".layer.json", facts)
            if pfacts is not None:
                _write_layer(cp[:-4] + ".pages.json", pfacts)
    return text


# 🔴 K128 (2026-12-07): mammoth's raw text keeps text, tabs and paragraphs only (its `raw_text.py`, the same in 1.6.0 and
# 1.13.1): a line break typed with Shift+Enter (<w:br/>), a page or column break, a carriage return (<w:cr/>, which
# mammoth does not read at all) and an absolute-position tab (<w:ptab/>) vanished, and the words on either side were
# glued («Title» + a line break + «Location» read «TitleLocation») - a filed petition letter glued two words at 7 of its
# 19 line breaks, so a quotation across one could not match its source and a citation right after one lost its word
# boundary. Measured 2026-12-07 on 260 Word files (a real matter's own and four libraries' test documents): 262 of 645
# break sites (a run of breaks counted once) glued two words. Upstream will not fix it
# (python-mammoth #159 closed, mammoth.js #252 open since 2020, no pull requests taken), so before mammoth reads the
# package each such element becomes what its raw text keeps: a run text holding a line end, or a tab. Everything else
# mammoth reads exactly as before - the new reading minus its new line ends equalled mammoth's own on all 260 files,
# and equalled a walk over mammoth's own document tree that renders its Break as a line end.
_WORD_NS = (b"http://schemas.openxmlformats.org/wordprocessingml/2006/main",
            b"http://purl.oclc.org/ooxml/wordprocessingml/main")
_XMLNS_RE = re.compile(r"""xmlns(?::([A-Za-z_][\w.\-]*))?\s*=\s*["']([^"']*)["']""")


def _word_breaks(data):
    """`(bytes, n)`: one WordprocessingML part with each <w:br> (any type), <w:cr> and <w:ptab> rewritten as what
    mammoth's raw text keeps - a run text holding a line end, or a <w:tab/>. Every prefix bound to the Word namespace
    (transitional or strict) and the default namespace; nothing else in the part changes."""
    s = data.decode("utf-8")
    uris = {u.decode("ascii") for u in _WORD_NS}
    n = 0
    for pfx in sorted({p for p, u in _XMLNS_RE.findall(s) if u in uris}):
        tag = (pfx + ":") if pfx else ""
        t = re.escape(tag)
        rx = re.compile(r"<%s(br|cr|ptab)\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*?(?:/>|>\s*</%s\1\s*>)" % (t, t))
        s, k = rx.subn(lambda m: ("<%stab/>" % tag) if m.group(1) == "ptab"
                       else '<%st xml:space="preserve">&#10;</%st>' % (tag, tag), s)
        n += k
    return s.encode("utf-8"), n


def _with_breaks(path):
    """The package at `path` with its breaks kept (`_word_breaks`), as an in-memory ZIP - or None when no part holds
    one, and the file is read as it is."""
    import zipfile
    import warnings
    with zipfile.ZipFile(path) as zin:
        infos = zin.infolist()
        new = {}
        for info in infos:
            if info.filename.lower().endswith(".xml"):
                data = zin.read(info)
                if any(u in data for u in _WORD_NS):
                    data, k = _word_breaks(data)
                    if k:
                        new[info.filename] = data
        if not new:
            return None
        buf = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")              # a package that repeats a part name: copied as it stands
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zout:
                for info in infos:
                    zout.writestr(info.filename, new[info.filename] if info.filename in new else zin.read(info))
    buf.seek(0)
    return buf


def _mammoth_text(mammoth, path):
    """mammoth's raw text of the .docx at `path`, its in-paragraph breaks kept (K128). The rewrite is ours: if it, or
    mammoth on the rewritten package, fails, the file is read as it is - it never costs the document its text."""
    try:
        pkg = _with_breaks(path)
    except Exception:                                    # noqa: BLE001 - a damaged package is mammoth's to judge
        pkg = None
    if pkg is not None:
        try:
            return mammoth.extract_raw_text(pkg).value
        except Exception:                                # noqa: BLE001
            pass
    with open(path, "rb") as fh:
        return mammoth.extract_raw_text(fh).value


def read_docx(path, strict=False):
    """Body text **plus** a raw-XML pass over the package.

    `strict` (K109, the drafts `check` examines): a file that is no readable .docx package, or one that holds no
    text, raises `UnreadableDocument` naming why instead of returning «» - «0 quotations examined» must mean examined.

    The popular one-liner drops **tables silently** - measured at -10 % of the text on a real set of
    case files - and also headers, footers, footnotes and unaccepted revisions. Those are precisely
    where a citation likes to sit: a footnote *is* the pincite.

    🔴 R77 (#345, agy31pro/lunapro) SUPERSEDES the old "duplication is harmless" note that stood
    here: the XML pass re-read `document.xml` even when mammoth had already returned the body -
    including its tables, probe-confirmed - so every body phrase existed twice in the corpus and
    every count over it measured the reader, not the document. The XML pass now takes the body
    only when mammoth produced nothing; footnotes, endnotes, headers and footers stay
    unconditional, because they are what the mammoth pass genuinely lacks and a pincite lives
    there.
    """
    if strict:
        why = _docx_shape_problem(path)
        if why:
            raise UnreadableDocument(why)
    out = []
    # Same distinction as read_pdf: a missing engine is not an empty document. See MissingReader.
    try:
        import mammoth
    except ImportError:
        from .engines import command_for       # K089: the command for THIS Python and install layout
        raise MissingReader(
            "%s is a %s and `mammoth` is not installed, so its text was never read.\n"
            "This is NOT the same as 'the document contains no quotations' - nothing was "
            "examined.\n"
            "Install it:  %s"
            % (os.path.basename(path), os.path.splitext(path)[1].lower() or ".docx", command_for("docx")))
    try:
        out.append(_mammoth_text(mammoth, path))         # K128: a line break no longer glues two words
    except Exception:
        pass
    body_covered = bool(out and out[0].strip())
    xml_keys = ("footnote", "endnote", "header", "footer") + (() if body_covered else ("document",))
    try:
        import zipfile
        with zipfile.ZipFile(path) as z:
            for n in z.namelist():
                if n.endswith(".xml") and any(k in n for k in xml_keys):
                    out.append(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "replace")))
    except Exception:
        pass
    text = "\n".join(out)
    if strict and not text.strip():
        raise UnreadableDocument("the document holds no text - an empty document, or its pages are pictures: "
                                 "nothing in it was examined")
    return text


def read_any(path, cache_dir=None, strict=False):
    """One entry point. Format-specific damage is repaired here and nowhere else. `strict` (K109, the drafts `check`
    examines): a reader's failure raises - `UnreadableDocument` - instead of reading as an empty document."""
    low = path.lower()
    if low.endswith(".pdf"):
        return read_pdf(path, cache_dir)
    if low.endswith(WORD_XML_EXT):                         # K113b: .docm / .dotx / .dotm are the same package
        return read_docx(path, strict=strict)
    if low.endswith(".doc"):
        # 🔴 R77 (#350, grokbuild): pre-2007 binary Word fell through to the plain-text reader,
        # which decoded the OLE container with errors="replace" - probe-measured 3 798 characters
        # of soup from a 4 KB file, comfortably past every floor, indexed as a primary source.
        # Every honest quotation of the document then read NOT_FOUND, the fabrication signal.
        # No pure-Python .doc engine exists to install, so the honest answer is the loud one.
        raise MissingReader(
            "%s is a pre-2007 binary .doc and no reader for that format exists here, so its "
            "text was never read.\nThis is NOT the same as 'the document contains no "
            "quotations' - nothing was examined.\nConvert it once:  open in Word/LibreOffice "
            "and save as .docx (or export to PDF)." % os.path.basename(path))
    kind, why = text_kind(path)
    if kind:                                # K280: a picture's bytes are never text - «» as a reader's failure (K109)
        if strict:
            raise NotText(path, kind, why)
        return ""
    try:
        raw = _text_body(path, low)
    except OSError as exc:
        if strict:
            raise UnreadableDocument("it could not be opened (%s)" % (exc.strerror or type(exc).__name__))
        return ""
    if strict and "\x00" in raw:
        # 🔴 K113b: no text file a drafter writes holds a NUL. 400 NUL bytes (a save cut short), a binary file named
        # .md and UTF-16 text with no byte-order mark each read «0 quotations examined · nothing skipped», exit 0.
        # An EMPTY file stays examined - nothing is in it, which is what the count says.
        raise UnreadableDocument("it holds NUL bytes, so it is not plain text - a save cut short, a binary file with "
                                 "a text name, or UTF-16 text without a byte-order mark: save it again as UTF-8 text")
    return _text_finish(raw, low)


# 🔴 K134 (2026-12-05): A LAW PAGE IN WINDOWS-1252 WAS READ AS UTF-8 - every byte of it above ASCII became «�».
#
# fam.state.gov serves the Foreign Affairs Manual as Word's «filtered» HTML with `<meta http-equiv="Content-Type"
# content="text/html; charset=iso-8859-1">`: on a publishers' shelf 8 copies of three 9 FAM chapters read 6 058 no-break
# spaces and 3 «é» as U+FFFD, 9 FAM 302.8 on a real matter's shelf 386, and three text files there that declare nothing
# 33 more (§, ·, a soft hyphen). A quotation across one of them read PUNCTUATION at best, one holding the «é» or the
# «§» could not verify, and nobody saw it - a browser shows the page right. Census of both shelves (private record
# K134): those 12 files are windows-1252 throughout (not one valid multi-byte UTF-8 sequence in any of them); the other
# 392 text files are valid UTF-8.
#
# The order (HTML Standard, «Determining the character encoding»; Encoding Standard, the labels): a byte-order mark
# decides (K113b). Bytes that are valid UTF-8 ARE UTF-8 - «Files from the local file system that contain bytes with
# values greater than 0x7F which match the UTF-8 pattern are very likely to be UTF-8, while documents with byte
# sequences that do not match it are very likely not» - so every file that read right before reads exactly the same,
# and a page whose meta still says iso-8859-1 over UTF-8 bytes reads right too (a browser would show that one as
# mojibake). Only the bytes that are NOT UTF-8 are read in the single-byte encoding the file declares - its XML
# declaration, else the first `<meta charset>` / http-equiv Content-Type in its first 1024 bytes (the Standard's
# prescan window) - and in windows-1252 when it declares none, declares UTF-8, or declares an encoding that is not
# single-byte. «iso-8859-1», «latin1» and «ascii» are LABELS of windows-1252: 0x92 is «’», where Python's own latin-1
# gives a C1 control. Such bytes are read one at a time, never the whole file over again: a UTF-8 page with one pasted
# windows-1252 byte keeps its UTF-8 (a whole-file re-read would turn each of its «§» into «Â§»).
_W1252_LABELS = frozenset((        # https://encoding.spec.whatwg.org/encodings.json, every label of windows-1252
    "ansi_x3.4-1968", "ascii", "cp1252", "cp819", "csisolatin1", "ibm819", "iso-8859-1", "iso-ir-100", "iso8859-1",
    "iso88591", "iso_8859-1", "iso_8859-1:1987", "l1", "latin1", "us-ascii", "windows-1252", "x-cp1252"))
_XML_DECL = re.compile(rb"""\s*<\?xml[^>]*?\sencoding\s*=\s*["']([^"']+)["']""")
_META_TAG = re.compile(rb"<meta\b([^>]*)>", re.I)
_META_ATTR = re.compile(rb"""([^\s=/>]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>]*))?""")
_CHARSET_IN = re.compile(rb"""charset\s*=\s*["']?([^\s"';]+)""", re.I)
_FALLBACK = {}                     # codec -> str.translate table for the bytes «surrogateescape» kept


def _declared_label(data):
    """The charset label a text file declares for itself, lower case, or «»: an XML declaration at its start, else the
    first `<meta charset>` / http-equiv Content-Type in its first 1024 bytes."""
    head = data[:1024]
    if head.startswith(b"\xef\xbb\xbf"):
        head = head[3:]
    m = _XML_DECL.match(head)
    if m:
        return m.group(1).decode("ascii", "replace").strip().lower()
    for tag in _META_TAG.finditer(head):
        attrs = {}
        for a in _META_ATTR.finditer(tag.group(1)):
            attrs.setdefault(a.group(1).lower(), (a.group(2) or b"").strip(b"\"'"))
        label = attrs.get(b"charset")
        if not label and attrs.get(b"http-equiv", b"").strip().lower() == b"content-type":
            c = _CHARSET_IN.search(attrs.get(b"content", b""))
            label = c.group(1) if c else None
        if label:
            return label.decode("ascii", "replace").strip().lower()
    return ""


def _fallback_codec(label):
    """The codec for the bytes of a text file that are not UTF-8: the single-byte encoding it declares, else
    windows-1252."""
    if not label or label in _W1252_LABELS:
        return "windows-1252"
    try:
        name = codecs.lookup(label).name
        whole = bytes(range(256)).decode(name, "replace")
    except (LookupError, TypeError, UnicodeError):
        return "windows-1252"
    if name in ("iso8859-1", "ascii") or name.startswith("utf"):
        return "windows-1252"
    if len(whole) != 256 or whole[:128] != "".join(map(chr, range(128))):
        return "windows-1252"          # a multi-byte or not ASCII-compatible encoding: no byte can be read alone
    return name


def _fallback_table(label):
    codec = _fallback_codec(label)
    table = _FALLBACK.get(codec)
    if table is None:
        table = {}
        for b in range(128, 256):
            try:
                table[0xDC00 + b] = bytes([b]).decode(codec)
            except UnicodeDecodeError:
                # the Encoding Standard's index-windows-1252 gives 0x81 0x8D 0x8F 0x90 0x9D their C1 code points;
                # Python's cp1252 leaves them undefined
                table[0xDC00 + b] = chr(b) if codec == "windows-1252" else chr(0xFFFD)
        _FALLBACK[codec] = table
    return table


def _decode_text(data):
    """Bytes of a text file -> str. 🔴 K113b: UTF-16 with a byte-order mark - what Windows PowerShell 5.1 writes for
    `>` and `Out-File`, and Word / Notepad under «Unicode» - was decoded as UTF-8: every letter kept beside a NUL, and
    a curly quotation mark became a control character, so a quotation in “ ” was never extracted («0 distinct
    quotations», exit 0; Word's own export happened to read because it writes straight quotes). The mark decides the
    byte order and is dropped. 🔴 K134: bytes that are valid UTF-8 read as UTF-8, exactly as before; the bytes of a
    file that are not UTF-8 read in the single-byte encoding it declares, else windows-1252 (the comment above).
    Universal newlines - the text mode `io.open` this replaced turned \\r\\n and a lone \\r into \\n, and every reader
    downstream expects that."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = data.decode("utf-16", "replace")
    else:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            # «surrogateescape» keeps each byte that is not UTF-8 as U+DC80..U+DCFF (valid UTF-8 never decodes to a
            # lone surrogate), and the table reads each one alone
            text = data.decode("utf-8", "surrogateescape").translate(_fallback_table(_declared_label(data)))
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _text_body(path, low):
    """A text source as `read_any` reads it, with its GPO page markers still in it (K018b)."""
    with open(path, "rb") as fh:
        raw = _decode_text(fh.read())
    if low.endswith((".xml", ".html", ".htm")):
        raw = markup_text(raw)
    return raw


def markup_text(raw):
    """The text of HTML / XML markup as `read_any` reads a .html, .htm or .xml file: scripts and styles out, tags
    out, character references decoded."""
    raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    # 🔴 Entities matter more than they look. Official XML stores the section sign as `&#xA7;`.
    # Without unescaping, `§ 103.2` in the corpus becomes `S 103.2` while the quotation still
    # says `§ 103.2`, and a provably correct quotation cannot be found. That single defect
    # depressed a whole verification run's numbers and inflated its "extraction artefact" bin.
    return html.unescape(raw)


def page_text(decoded):
    """K383e: a web page's text as `read_any` reads its saved .html, from markup the caller decoded itself. The filing
    copy's share of the page's words is counted on the page as the copy and the browser decoded it - by the charset
    its Content-Type names - where `read_any` sees only the saved file's own bytes (a K383 panel voice, MiMo)."""
    return _text_finish(markup_text(decoded.replace("\r\n", "\n").replace("\r", "\n")), ".html")


def _text_finish(raw, low):
    raw = _PAGE_MARK.sub(" ", raw)
    if low.endswith(".md"):
        raw = _MD_FOOTNOTE.sub(" ", raw)
        raw = _MD_LINK.sub(r"\1", raw)
        raw = raw.replace("\\[", "[").replace("\\]", "]")
    return raw


# 🔴 K018b: A GPO TEXT CARRIES ITS PRINTED PAGES AS MARKERS - AND `read_any` THROWS THEM AWAY.
#
# `[[Page 41300]]` (Federal Register) and `[[Page 110 STAT. 3009-547]]` (Statutes at Large) mark
# where a printed page begins; on a real matter's law shelf there are 1 999 of them in 23 files,
# 1 017 mid-sentence, so the clean-up must remove them. They are read here BEFORE that: the raw text
# is split at the markers, each piece is cleaned exactly as the corpus cleans a whole file, and the
# pieces' letters and digits must add up to the text the corpus indexed (K018's invariant,
# `page_check`) - or no page is named. The text before the first marker is GPO's header and, in an
# excerpt, the end of the page before it: it takes the page the source's own «[Pages N-M]» line
# names when N is the page just before the first marker's, and stays unknown otherwise.
_GPO_PAGES_RE = re.compile(r"\[Pages?\s+(\d+)(?:\s*-\s*\d+)?\]")
MARK_LEAD = "the words stand before the source's first page marker"
MARK_BROKEN = "its page markers do not add up to the indexed text"


def marker_table(path, at):
    """K018b: `(ends, labels, why)` for the text source `path` whose indexed letters-and-digits
    text is `at`: `ends[k]` - where its piece k ends (piece 0 is the text before the first marker),
    `labels[k]` - the printed page piece k stands on, as its marker writes it (None: unknown).
    `(None, None, "")` for a source with no page markers; `(None, None, why)` when they do not add
    up to `at`."""
    low = path.lower()
    if low.endswith((".pdf", ".docx", ".doc")):
        return None, None, ""
    try:
        raw = _text_body(path, low)
    except OSError:
        return None, None, "the file is gone"
    marks = list(_PAGE_MARK.finditer(raw))
    if not marks:
        return None, None, ""
    cuts = [0] + [m.end() for m in marks]
    stops = [m.start() for m in marks] + [len(raw)]
    al = [alnum(normalise(strip_scrape_artifacts(_text_finish(raw[s:e], low))))
          for s, e in zip(cuts, stops)]
    ends, _why = page_check({"alnum": [len(a) for a in al], "fields": False,
                             "sha1": hashlib.sha1("".join(al).encode("utf-8")).hexdigest()}, at)
    if ends is None:
        return None, None, MARK_BROKEN
    labels = [None] + [" ".join(m.group(1).split()) for m in marks]
    lead = _GPO_PAGES_RE.search(raw, 0, marks[0].start())
    if lead and labels[1].isdigit() and int(lead.group(1)) == int(labels[1]) - 1:
        labels[0] = lead.group(1)
    return ends, labels, ""


# 🔴 K018c (2026-11-27): THE ZONES OF A DECISION. A brief that quotes «Matter of X, 21 I&N Dec. 296, 299»
# may be quoting the HEADNOTE - the summary above the opinion, which EOIR adds when it prepares a decision
# for publication (EOIR Policy Manual, Part III, ch. 1.4: «Headnotes are added, and an I&N Decision
# citation is assigned») - or a DISSENT; both verify, because the words are in the file. Where they stand
# inside the decision is read from the lines the reporter prints between the parts. Measured on a copy of
# a real matter's law shelf (43 I&N Dec. files, `private` K018c census): the opinion opens at the first
# counsel / charge / panel line under the «Decided …» line - «FOR RESPONDENT:», «ON BEHALF OF SERVICE:»
# (and the OCR's «ON BEHALF* OF», «PNITHONER»), «CHARGE:», «BEFORE:», «BY:», an Attorney General's
# «BEFORE THE ATTORNEY GENERAL» - and a separate opinion at its own heading («DISSENTING OPINION: …»,
# «CONCURRING AND DISSENTING OPINION: …»). A Regional Commissioner's decision prints none of those
# lines: «zone unknown», never a guess. A file is read as a decision only by its own head («Interim
# Decision» or «I&N Dec.», and a «Decided … <year>» line) - never by its name, which is the user's.
# The boundaries are cut in the text `read_any` returns and must add up to the indexed text (K018's
# discipline): the letters and digits of the pieces, cleaned as the corpus cleans a file, joined, ARE
# the indexed text - or no zone is named.
# The census's own corrections, each a file of that shelf: the decision line also reads «Designated by Commissioner …»
# and «Decided October 20, 20101» (a footnote number on the year); a court of appeals writes «Decided: <date>» with
# a colon (and cites I&N Dec. in its body - the mark may not be required ABOVE the decision line: two Board reprints
# print «Interim Decision #…» below it); a file holding a Board
# decision and the Attorney General's review of it opens each part with «BEFORE THE BOARD» / «BEFORE THE ATTORNEY
# GENERAL», and a dissent printed between them ends there; a separate opinion is also headed «CONCURRING IN PART AND
# DISSENTING IN PART:» and «Maurice A. Roberts, Chairman, Dissenting:». The panel line's own «Dissenting Opinion:
# HEILMAN» (mixed case, mid-line) is not a heading.
ZONE_HEAD = 6000      # characters of a file's head that hold the marks of a decision and its opening line
_DEC_MARK_RE = re.compile(r"Interim\s+Decision|I\.?\s*&\s*N\.?\s+Dec\b", re.I)
_DECIDED_RE = re.compile(r"(?m)^[ \t>*_#]*(?:Decided|Designated)\b(?![ \t]*:)[^\n]{0,80}?(?:1[89]|20)\d\d")
_MAIN_RE = r"BEFORE[ \t]+THE[ \t]+(?:BOARD|ATTORNEY[ \t]+GENERAL)\b"
_OPENS_RE = re.compile(
    r"(?m)^[ \t>*_#]*(?:CHARGES?[ \t]*:|ON[ \t]+BEHALF\b|FOR[ \t]+[A-Z][A-Z .,'&/-]{2,90}:|BEFORE[ \t]*:|"
    r"B[Yy][ \t]*:|%s)" % _MAIN_RE)
_PARTS_RE = re.compile(
    r"(?m)^[ \t>*_#]*(?:(?P<main>%s)|(?:CONCURRING|DISSENTING)\b[A-Z ,]{0,60}?(?:OPINION\b|:)|"
    r"[A-Z][A-Za-z.' -]{1,60}(?:,[ \t]*[A-Z][A-Za-z .'-]{1,40})?,[ \t]*(?:Dissenting|Concurring)"
    r"(?:[ \t]+in[ \t]+[Pp]art)?[ \t]*:[ \t]*$)[^\n]*" % _MAIN_RE)
ZONE_NONE = "no counsel, charge or panel line under the decision's caption marks where the opinion begins"
ZONE_BROKEN = "its zones do not add up to the indexed text"


def zone_table(path, at, cache_dir=None):
    """K018c: `(zones, why)` for the file `path` whose indexed letters-and-digits text is `at`:
    `zones` - `[(start, kind, line)]` in `at`, kind «headnote» (from the top: caption and headnote),
    «opinion» (from the line that opens it) or «separate» (a dissenting or concurring opinion, from its
    heading), `line` the source's own line there. `(None, "")` for a file that is not a decision;
    `(None, why)` for a decision whose zones cannot be told."""
    raw = read_any(path, cache_dir)
    raw = raw if isinstance(raw, str) else ""
    head = raw[:ZONE_HEAD]
    dec = _DECIDED_RE.search(head)
    if not dec or not _DEC_MARK_RE.search(head):
        return None, ""
    opens = _OPENS_RE.search(head, dec.end())
    if not opens:
        return None, ZONE_NONE
    eol = raw.find("\n", opens.start())
    cuts = [(opens.start(), "opinion", raw[opens.start():eol if eol >= 0 else len(raw)])]
    cuts += [(m.start(), "opinion" if m.group("main") else "separate", m.group(0))
             for m in _PARTS_RE.finditer(raw, eol if eol >= 0 else len(raw))]
    bounds = [0] + [c for c, _k, _l in cuts] + [len(raw)]
    al = [alnum(normalise(strip_scrape_artifacts(raw[a:b]))) for a, b in zip(bounds, bounds[1:])]
    if "".join(al) != at:
        return None, ZONE_BROKEN
    zones, n = [(0, "headnote", "")], len(al[0])
    for (_c, kind, line), piece in zip(cuts, al[1:]):
        line = " ".join(line.replace("*", " ").split())
        zones.append((n, kind, line[:100]))
        n += len(piece)
    return zones, ""


# 🔴 K091 (2026-11-27): A FILE NAMED AS A DECISION THAT DOES NOT READ AS ONE. On a copy of a real matter's law
# shelf the only file under «…-19-I-N-Dec.-593-…» was a 6.4 KB summary a model wrote («FACTUAL SUMMARY &
# PROCEDURAL HISTORY», «LEGAL ANALYSIS & RATIO DECIDENDI»), indexed as the decision: a quotation of its words
# came back VERIFIED - the failure this tool exists to catch. The name is the user's CLAIM; the head is the
# evidence, read the way K018c reads it: a published I&N decision prints its caption - a «Decided … <year>»
# line, an «In … Proceedings» line, or a counsel / charge / panel line (EOIR's own copy of that decision opens
# «Interim Decision #3052 … In Visa Petition Proceedings … Decided by Commissioner March 15, 1988»). Of 44 files
# on that shelf named as an I&N decision, two printed none of the three - the summary and a saved catalogue
# page («NOT-A-FILE-Google-Books-…») - and all 42 real decisions printed one (an OCR layer that misread
# «Decided» still prints «In Exclusion Proceedings»). Not a test for summaries in general: «SUMMARY»,
# «ANALYSIS», «BACKGROUND» head sections of 14-19 official files each on the same shelf.
_NAME_INDEC_RE = re.compile(r"(?<![A-Za-z])I[-_ .&]*N[-_ .]*Dec(?![a-z])", re.I)
_PROCEEDINGS_RE = re.compile(r"(?im)^[ \t>*_#]*In[ \t]+[A-Za-z][A-Za-z \t]{0,40}?Proceedings\b")
DECISION_UNMET = ("its name cites an I&N decision and its text does not read as one - no «Decided … <year>» line, "
                  "no «In … Proceedings» caption, no counsel / charge / panel line in its head (a summary, or a "
                  "saved page, under the decision's name)")


def decision_claim_unmet(path, cache_dir=None):
    """K091: DECISION_UNMET when the file's NAME cites an I&N decision («…-19-I-N-Dec.-593-…») and its own head
    prints none of a published decision's caption lines; '' otherwise - and '' without reading the file when the
    name cites no I&N decision."""
    if not _NAME_INDEC_RE.search(os.path.basename(path)):
        return ""
    raw = read_any(path, cache_dir)
    head = (raw if isinstance(raw, str) else "")[:ZONE_HEAD]
    if _DECIDED_RE.search(head) or _PROCEEDINGS_RE.search(head) or _OPENS_RE.search(head):
        return ""
    return DECISION_UNMET


def no_text_layer(path, cache_dir=None):
    """True when a PDF is a scan with no OCR, or a stub page.

    🔴 This is reported to the human and **never** solved by asking a language model to read the
    scan. That prohibition is not squeamishness: a model transcribing an image produces plausible
    text, the plausible text goes into a quotation, and the quotation is then treated as the
    primary source. The failure is silent and it contaminates the one artefact the whole system
    exists to keep clean. OCR belongs to an OCR engine, run by a person who can see the page.

    🔴 A stub is more dangerous than a missing file. A 1.8 KB placeholder where a 60 KB chapter
    should be still *looks* downloaded: the index counts the topic as covered, and every quotation
    from that chapter comes back NOT FOUND with no hint that the library, not the quotation, is at
    fault.
    """
    if not path.lower().endswith(".pdf"):
        try:
            return len(io.open(path, encoding="utf-8", errors="replace").read().strip()) < MIN_TEXT_LAYER
        except OSError:
            return True
    # 🔴 A FILLED FORM IS NOT A SCAN. A blank fillable PDF carries only its labels, so its text
    # layer is thin - and this function used to answer "OCR it", which is advice that cannot be
    # followed: there is no image. Since `read_pdf` now appends the field values, the length test
    # below already sees them; the explicit check is here so the answer is right even when only the
    # labels are short and the fields carry everything.
    return pdf_text_verdict(path, cache_dir)[0]


def pdf_text_verdict(path, cache_dir=None):
    """`(True, why)` when the PDF `path` has no usable text layer - a scan without OCR, a stamp or a
    label over a picture, a stub - and `(False, "")` when its text can be indexed; a short one is then
    indexed WITH the short-source warning, as a short text file is (K093 - see STAMP_BAND)."""
    form, pages = _pdf_facts(path, cache_dir)
    if form:
        return False, ""
    text = read_pdf(path, cache_dir).strip()
    # 🔴 THE RATE, NOT ONLY THE TOTAL - see MIN_CHARS_PER_PAGE. A document-wide floor is passed by
    # any scan long enough, because per-page furniture accumulates: page numbers, a running header,
    # an OCR engine's empty-page marker. The longer the scan, the safer it looks.
    if pages >= PAGES_BEFORE_RATE_APPLIES and len(text) / float(pages) < MIN_CHARS_PER_PAGE:
        return True, ("%d characters over %d pages - fewer than %d a page: page furniture over "
                      "scanned pages" % (len(text), pages, MIN_CHARS_PER_PAGE))
    if len(text) < MIN_TEXT_LAYER:
        why = _short_pdf_why(path, len(text), cache_dir)
        return (True, why) if why else (False, "")
    return False, ""


def _short_pdf_why(path, n, cache_dir):
    """K093: "" when a PDF whose text is `n` (< MIN_TEXT_LAYER) characters reads as a real short
    typeset document; otherwise why it does not."""
    if not n:
        return "no text at all - a scan without OCR, or an empty page"
    cls = (text_layer(path, cache_dir) or {}).get("class")
    if cls in ("ocr", "mixed"):
        return ("an OCR text layer of %d characters - the words of a scan, and the OCR engine read "
                "almost none of them" % n)
    if cls != "typeset":
        return "%d characters - too few on any page to be a text layer" % n
    try:
        fitz = _pdfengine.load()
    except ImportError:
        return ("%d characters of typeset text - without PyMuPDF a stamp over a scan cannot be told "
                "from a short document" % n)
    body = False
    try:
        d = fitz.open(path)
        try:
            for pg in d:
                g = _page_geometry(fitz, pg, text=True)
                if g["cover"] >= PICTURE_COVER:
                    return ("%d characters of typeset text over a picture that covers %d %% of page "
                            "%d - the picture can hold the page's words" % (n, min(100, round(100 * g["cover"])),
                                                                         pg.number + 1))
                body = body or g["body"] > 0
        finally:
            d.close()
    except Exception as exc:                                # noqa: BLE001 - the answer stays «excluded»
        return "%d characters - its pages could not be measured (%s)" % (n, type(exc).__name__)
    if not body:
        return ("its only text (%d characters) stands in the page margin - a stamp, an exhibit label "
                "or a header; the page's own words are in a picture, drawn as shapes, or missing" % n)
    return ""


def _page_geometry(fitz, pg, text=False):
    """K093 / K096: what one PDF page draws that its text layer may not hold, in ONE coordinate space
    (every box through `rotation_matrix` - see BODY_TEXT_MIN): `cover` - the page's share under
    pictures (placements summed and clipped; overlapping ones can pass 1.0); `paths` - vector paths
    drawn, counted only while `cover` is under PICTURE_COVER; `body` / `edge` - characters whose
    centre stands inside / outside the page body (STAMP_BAND), read only when `text` is set or the
    page is a candidate (a picture or SHAPES_MIN paths) - the per-character trace is the costly part."""
    R, M = pg.rect, pg.rotation_matrix
    area = abs(R) or 1.0
    cover = sum(abs((fitz.Rect(im["bbox"]) * M) & R) for im in pg.get_image_info()) / area
    paths = 0
    if cover < PICTURE_COVER:
        paths = sum(1 for b in pg.get_bboxlog() if b[0] in ("fill-path", "stroke-path"))
    g = {"cover": cover, "paths": paths, "body": 0, "edge": 0}
    if not (text or cover >= PICTURE_COVER or paths >= SHAPES_MIN):
        return g
    w, h = R.width or 1.0, R.height or 1.0
    for sp in pg.get_texttrace():
        for ch in sp.get("chars") or ():
            if ch[0] in (9, 10, 13, 32):
                continue
            b = fitz.Rect(ch[3]) * M
            cx, cy = (b.x0 + b.x1) / 2.0 - R.x0, (b.y0 + b.y1) / 2.0 - R.y0
            if STAMP_BAND * w <= cx <= (1 - STAMP_BAND) * w and STAMP_BAND * h <= cy <= (1 - STAMP_BAND) * h:
                g["body"] += 1
            else:
                g["edge"] += 1
    return g


def _page_set(ranges):
    """`1-3, 5` -> {1, 2, 3, 5} (the inverse of `_ranges`)."""
    out = set()
    for part in (ranges or "").split(","):
        a, _, b = part.strip().partition("-")
        if a.isdigit():
            out.update(range(int(a), int(b) + 1) if b.isdigit() else (int(a),))
    return out


def picture_pages(path, cache_dir=None):
    """K096: the pages of the PDF `path` whose words are in a picture or drawn as shapes while its
    text layer holds next to nothing there (see BODY_TEXT_MIN). A dict - `pages` (the count),
    `flagged` ([[page, why], ...], page = the file's own page index from 1), `engine` - or None for a
    non-PDF, an unreadable file, or a machine without PyMuPDF (the geometry is PyMuPDF's). Kept
    beside the text cache under the same key, and in memory for the run."""
    if not path.lower().endswith(".pdf"):
        return None
    try:
        key = _layer_key(path)
    except OSError:
        return None
    got = _PICTURES_MEMO.get(key)
    if got is not None:
        return got
    lp = _cache_path(path, cache_dir)[:-4] + ".pictures.json" if cache_dir else None
    if lp and os.path.exists(lp):
        try:
            with io.open(lp, encoding="utf-8") as fh:
                got = json.load(fh)
        except (OSError, ValueError):
            got = None
        if isinstance(got, dict) and got.get("v") == PICTURES_VERSION:
            _PICTURES_MEMO[key] = got
            return got
    try:
        fitz = _pdfengine.load()
    except ImportError:
        return None
    ocr = _page_set((text_layer(path, cache_dir) or {}).get("ocr_pages"))
    flagged = []
    try:
        d = fitz.open(path)
        try:
            n = d.page_count
            for pg in d:
                if pg.number + 1 in ocr:                    # an OCR engine read it (K024's label)
                    continue
                g = _page_geometry(fitz, pg)
                if g["body"] >= BODY_TEXT_MIN:
                    continue
                held = ("no text" if not g["body"] + g["edge"] else
                        "only %d characters, at the page's edges" % g["edge"] if not g["body"] else
                        "only %d characters" % (g["body"] + g["edge"]))
                if g["cover"] >= PICTURE_COVER:
                    flagged.append([pg.number + 1, "a picture covers %d %% of the page; its text layer holds "
                                    "%s" % (min(100, round(100 * g["cover"])), held)])
                elif g["paths"] >= SHAPES_MIN:
                    flagged.append([pg.number + 1, "the page draws %d vector shapes; its text layer holds "
                                    "%s" % (g["paths"], held)])
        finally:
            d.close()
    except Exception:                                       # noqa: BLE001 - advisory
        return None
    got = {"v": PICTURES_VERSION, "engine": "PyMuPDF", "pages": n, "flagged": flagged}
    _PICTURES_MEMO[key] = got
    if lp:
        _write_layer(lp, got)
    return got


def picture_pages_cell(facts):
    """`all 3 pages` / `pages 2-3 of 5` - the short form for lists (K096)."""
    nums = [p for p, _ in facts.get("flagged") or ()]
    if len(nums) > 1 and len(nums) == facts.get("pages"):
        return "all %d pages" % len(nums)
    return "page%s %s of %d" % ("s" if len(nums) > 1 else "", _ranges(nums), facts.get("pages") or 0)


# 🔴 K392 (2026-12-17): A TEXT LAYER CAN READ AND STILL SAY SOMETHING ELSE. A Latin-only OCR engine (Tesseract `-l eng`,
# or every voter of a quorum tool that reads no Cyrillic - K316d3) reads a Cyrillic page as LATIN LOOK-ALIKES: «MecTo»
# for «Место», «4To» for «что», «OBPA3IIOBA» for a surname in capitals. The layer is there, `pdf_text_verdict` is
# satisfied, a search reads it - and K316d3 measured three OCR voters CONFIRMING one such word (a 3 / 3 false quorum).
# Two counts tell it, no language model: the share of words that mix capital and small letters, or letters and digits,
# INSIDE the word, and the share that are common English words. Measured by K392: Tesseract 5 `-l eng` reads of
# synthetic Russian pages (two fonts, a certificate in capitals and a letter) - 38-79 % mixed, 0-3 % English; 241 law PDFs
# of the K101b shelf (85 with an OCR layer, old scans among them) - at most 5.3 % mixed (a statistics table's codes), at
# least 12.9 % English; a Spanish page - at most 5.3 % mixed. The thresholds below stand far from both sides. A page, not
# the file: one Cyrillic page OCRed inside an English letter vanishes in the whole file's counts.
LOOKALIKE_VERSION = "1"
LOOKALIKE_MIN_WORDS = 20        # fewer words on a page than this: no judgement
LOOKALIKE_MIXED = 0.20          # at least this share of the words mix cases, or letters and digits, inside the word
LOOKALIKE_ENGLISH = 0.05        # and at most this share are common English words
_LA_WORD = re.compile(r"[A-Za-z0-9]+")
_LA_ORDINAL = re.compile(r"\d+(?:st|nd|rd|th|s|d)", re.I)          # 21st, 1990s, 2nd: not a mix
# the shapes a Latin-only engine gives Cyrillic letters: JI for Л, bI / bl for Ы, III / LLI for Ш, 3 4 6 for З Ч Б
_LA_CYRILLIC = re.compile(r"JI|Jl|bI|bl(?![a-z])|III|LLI|(?<![0-9])[346](?=[A-Za-z])|(?<=[A-Za-z])[346](?![0-9])")
_LA_ENGLISH = frozenset(
    "the of and to in a is that for on with by as this be are or from at it an was which not have has were their his her "
    "its been any such may shall will no all he she they we our you your these those than other upon into who would also "
    "under".split())
_LOOKALIKE_MEMO = {}
NON_LATIN_MIN = 20              # fewer letters than this: no judgement on the script (K390b2's LETTERS_MIN)


def non_latin(text):
    """True when `text` holds at least NON_LATIN_MIN letters and fewer than half are Latin (K390b2 wrote it for the
    request list; one home since K392)."""
    letters = [c for c in text or "" if c.isalpha()]
    if len(letters) < NON_LATIN_MIN:
        return False
    return sum(1 for c in letters if ord(c) < 0x250) * 2 < len(letters)


def lookalike_stats(text):
    """K392: the words of `text` - `words` (Latin letters and digits, two or more characters, not a bare number),
    `mixed` (those that mix capital and small letters past the first, or letters and digits - an ordinal or a decade is
    no mix), `english` (common English words), `cyrillic` (Cyrillic shapes, see `_LA_CYRILLIC`), `samples` (three mixed
    words) and `flagged` (see LOOKALIKE_MIXED)."""
    words = [w for w in _LA_WORD.findall(text or "") if len(w) >= 2 and not w.isdigit()]
    mixed = [w for w in words if (w.isalpha() and not (w.islower() or w.isupper() or w.istitle()))
             or (not w.isalpha() and not _LA_ORDINAL.fullmatch(w))]
    n = len(words)
    english = sum(1 for w in words if w.lower() in _LA_ENGLISH)
    samples = []
    for w in mixed:
        if w not in samples:
            samples.append(w)
        if len(samples) == 3:
            break
    return {"words": n, "mixed": len(mixed), "english": english,
            "cyrillic": sum(1 for w in words if _LA_CYRILLIC.search(w)), "samples": samples,
            "flagged": n >= LOOKALIKE_MIN_WORDS and len(mixed) >= LOOKALIKE_MIXED * n and english <= LOOKALIKE_ENGLISH * n}


def lookalike_why(st):
    """What `lookalike_stats` saw, in one clause."""
    why = "%d of %d words mix capital and small letters, or letters and digits, inside the word (%s); %d %s common " \
          "English" % (st["mixed"], st["words"], ", ".join("«%s»" % s for s in st["samples"]), st["english"],
                       "is" if st["english"] == 1 else "are")
    if st["cyrillic"] >= 2:
        why += ("; %d hold the shapes a Latin-only OCR engine gives Cyrillic letters (JI for Л, bI for Ы, 3 for З, 4 "
                "for Ч)" % st["cyrillic"])
    return why


def lookalike_pages(path, cache_dir=None):
    """K392: the pages of the PDF `path` whose text reads as Latin look-alikes (`lookalike_stats`), page by page. A dict -
    `pages`, `flagged` ([[page, why], ...], page = the file's own index from 1), `engine` - or None for a non-PDF, an
    unreadable file, or a machine without PyMuPDF (the pages are PyMuPDF's). Kept beside the text cache under the same
    key, and in memory for the run, as `picture_pages` is."""
    if not path.lower().endswith(".pdf"):
        return None
    try:
        key = _layer_key(path)
    except OSError:
        return None
    got = _LOOKALIKE_MEMO.get(key)
    if got is not None:
        return got
    lp = _cache_path(path, cache_dir)[:-4] + ".lookalike.json" if cache_dir else None
    if lp and os.path.exists(lp):
        try:
            with io.open(lp, encoding="utf-8") as fh:
                got = json.load(fh)
        except (OSError, ValueError):
            got = None
        if isinstance(got, dict) and got.get("v") == LOOKALIKE_VERSION:
            _LOOKALIKE_MEMO[key] = got
            return got
    try:
        fitz = _pdfengine.load()
    except ImportError:
        return None
    flagged = []
    try:
        d = fitz.open(path)
        try:
            n = d.page_count
            for pg in d:
                st = lookalike_stats(pg.get_text())
                if st["flagged"]:
                    flagged.append([pg.number + 1, lookalike_why(st)])
        finally:
            d.close()
    except Exception:                                       # noqa: BLE001 - advisory
        return None
    got = {"v": LOOKALIKE_VERSION, "engine": "PyMuPDF", "pages": n, "flagged": flagged}
    _LOOKALIKE_MEMO[key] = got
    if lp:
        _write_layer(lp, got)
    return got


FACTS_VERSION = "1"         # K190b: bump when `_form_values` or `_page_count` change what they answer


def _pdf_facts(path, cache_dir):
    """K190b: `(form-field text, page count)` of the PDF `path`. `_form_values` and `_page_count` re-opened every PDF on
    every build - 3.0 s of a warm 16.9 s on the 437-file shelf (K190). Kept beside the text cache under the SAME key
    (the file's stat, the extractor version, the engines): a key stricter or looser than the text's would let the facts
    and the text disagree (K190 panel, Grok Build: the split-brain)."""
    fp = None
    if cache_dir:
        try:
            fp = _cache_path(path, cache_dir)[:-4] + ".facts.json"
        except OSError:
            fp = None
    if fp:
        try:
            with io.open(fp, encoding="utf-8") as fh:
                got = json.load(fh)
        except (OSError, ValueError):
            got = None
        if (isinstance(got, dict) and got.get("v") == FACTS_VERSION and isinstance(got.get("form"), str)
                and type(got.get("pages")) is int):
            return got["form"], got["pages"]
    form, pages = _form_values(path), _page_count(path)
    if fp:
        try:
            same = (_cache_path(path, cache_dir)[:-4] + ".facts.json" == fp     # unchanged while it was read,
                    and _engines_loaded() == _engines_present())               # read by the engines the key names
        except OSError:
            same = False
        if same:
            _write_layer(fp, {"v": FACTS_VERSION, "form": form, "pages": pages})
    return form, pages


@_names_file
def _page_count(path):
    """Page count from whichever engine answers. 0 when neither does, which disables the rate test
    rather than inventing a denominator."""
    try:
        import pypdf
        return len(pypdf.PdfReader(path).pages)
    except Exception:
        pass
    try:
        fitz = _pdfengine.load()
        d = fitz.open(path)
        n = d.page_count
        d.close()
        return n
    except Exception:
        return 0


def corpus_text(path, cache_dir=None):
    """Read a PRIMARY SOURCE and prepare it for indexing.

    The scrape-artefact strip runs here and not on the quotation side, and the asymmetry is the
    whole point - see ``normalize.strip_scrape_artifacts`` for the measurement that produced it.
    K280: a picture or another format that is not text raises NotText - the corpus lists it unread, with the reason.
    """
    kind, why = text_kind(path)
    if kind:
        raise NotText(path, kind, why)
    return normalise(strip_scrape_artifacts(read_any(path, cache_dir)))
