# -*- coding: utf-8 -*-
"""🔴 K394e (design K394b D5, the exhibit index's third build): the exhibit files an ONLINE filing's upload asks
otherwise of - over its size limit, of another type, or encrypted. USCIS's tips page for filing forms online asks, of
every file uploaded as evidence: «Files must not be larger than 12MB.» «Files generally must be PDFs, JPGs, or JPEGs.
For some forms, we also accept files in TIF or TIFF format.» «Do not encrypt or password-protect your files.» Measured
before this build on copies of two real filing packages: 70 of 1 359 files over 12 582 912 bytes (the largest over
800 MB), one between the two readings of «12MB», five exhibits held only as Word documents, one PDF encrypted with an
owner password alone - PyMuPDF opens such a file without asking and reads `is_encrypted` False; its trailer's /Encrypt
key says it (K394c). Nothing in krokai said any of it: a person met it at the upload, one file at a time.

The page does not say which megabyte. krokai names a file over 12 000 000 bytes and says whether it is over
12 582 912 (12 x 1 024 x 1 024) as well - a file between the two is a question for the person, never an answer.

A reading list, never an exit code (K394b D5 / D11): a filing sent by mail uploads nothing, and the filing route is not
recorded anywhere krokai reads (K336). krokai never splits, compresses or re-renders a file: a smaller or unprotected
copy is made outside krokai, recorded with `evidence derive`, and checked again.

This module is the ONE home of the page's words, its address and its dates, and of the two readings: `labels add`,
`check-exhibits` and `close` / `next` step [18] read them here. A file's type is read from its own first bytes, never
from its name (a download saved as «.jpg» can hold a PNG or a WebP image)."""
import os
import re

from . import _pdfengine
from . import readers

PAGE = {
    "url": "https://www.uscis.gov/file-online/tips-for-filing-forms-online",
    "page_date": "10/07/2026",          # the page's own «Last Reviewed/Updated»
    "read": "2026-12-23",               # the day krokai's maintainers read the three sentences below on it
    "size": "Files must not be larger than 12MB.",
    "types": "Files generally must be PDFs, JPGs, or JPEGs. For some forms, we also accept files in TIF or TIFF format.",
    "encrypt": "Do not encrypt or password-protect your files.",
}
DECIMAL = 12 * 1000 * 1000              # «12MB» read as 12 x 10^6 bytes
BINARY = 12 * 1024 * 1024               # «12MB» read as 12 x 2^20 bytes (12 MiB)

HEAD = 4096                             # the first bytes a file's type is read from
WINDOW = 1 << 16                        # each part of a PDF the byte test reads
_ENC = re.compile(rb"/Encrypt(?![A-Za-z0-9])\s*(?:\d+\s+\d+\s+R|<<)")
_STARTXREF = re.compile(rb"startxref\s+(\d+)")
_SIDE_EXT = (".md", ".txt", ".json")    # a reading aid named like the file beside it (an OCR text, a tool's notes)
_PACKAGES = {".docx": "a Word document", ".xlsx": "an Excel workbook", ".pptx": "a PowerPoint file",
             ".odt": "an OpenDocument text", ".zip": "a ZIP archive"}
_UPLOAD_EXT = (".pdf", ".jpg", ".jpeg", ".tif", ".tiff")

ENGINE = "PyMuPDF (the trailer's /Encrypt key too: an owner password alone opens without asking)"
BYTES = "a byte test of the file's trailer - PyMuPDF is not installed here (pip install \"krokai[pdf]\")"
BYTES_UNOPENED = "a byte test of the file's trailer - PyMuPDF could not open the file"


def grouped(n):
    """12722337 -> «12 722 337»."""
    return "{:,}".format(int(n)).replace(",", " ")


def size_reading(n):
    """None when `n` bytes is within both readings of «12MB»; «band» when over 12 000 000 and not over 12 582 912;
    «over» when over both."""
    if n > BINARY:
        return "over"
    if n > DECIMAL:
        return "band"
    return None


def kind_of(path):
    """(kind, what) from the file's own first bytes: kind «pdf», «jpeg», «tiff», «other» or «unread»."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(HEAD)
    except OSError as exc:
        return "unread", "the file could not be opened (%s)" % type(exc).__name__
    if b"%PDF-" in head[:1024]:
        return "pdf", "a PDF"
    if head[4:8] == b"ftyp" and head[8:12] in readers._HEIF_BRANDS:
        return "other", "a HEIF image"
    if head.startswith(b"BM") and head[6:10] == b"\x00\x00\x00\x00":
        return "other", "a BMP image"
    for pre, at, _k, what in readers._SIGNATURES:
        if head[at:at + len(pre)] == pre and (at == 0 or head[:4] == b"RIFF"):
            if what == "a JPEG image":
                return "jpeg", what
            if what == "a TIFF image":
                return "tiff", what
            if pre == b"PK\x03\x04":
                ext = os.path.splitext(path)[1].lower()
                return "other", "%s (a ZIP package)" % _PACKAGES.get(ext, "a file named «%s»" % (ext or "-"))
            return "other", what
    ext = os.path.splitext(path)[1].lower()
    return "other", "of no type krokai knows from their first bytes (%s)" % (
        "the name ends «%s»" % ext if ext else "the name has no extension")


def _bytes_test(path):
    """True when the PDF's trailer (or its cross-reference stream's dictionary) names an /Encrypt dictionary: the first
    and last WINDOW bytes, and WINDOW bytes at the last «startxref» offset - an /Encrypt key elsewhere in the file is
    not read (a whole-file scan took 7.4 s on the measured packages, these parts 0.3 s, and both found the same)."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            first = fh.read(WINDOW)
            last = b""
            if size > WINDOW:
                fh.seek(max(WINDOW, size - WINDOW))
                last = fh.read(WINDOW)
            parts = [first, last]
            m = None
            for m in _STARTXREF.finditer(last or first):
                pass
            if m is not None:
                off = int(m.group(1))
                if WINDOW <= off < size - WINDOW:
                    fh.seek(off)
                    parts.append(fh.read(WINDOW))
    except OSError:
        return None
    return any(_ENC.search(x) for x in parts)


def encrypted(path):
    """(True / False / None, how it was read) for a PDF: PyMuPDF where it is installed (as `labels add` reads it), else
    the byte test - the caller prints which."""
    try:
        engine = _pdfengine.load()
    except ImportError:
        return _bytes_test(path), BYTES
    try:
        doc = engine.open(path)
    except Exception:                                   # noqa: BLE001 - a damaged PDF: the bytes still say it
        return _bytes_test(path), BYTES_UNOPENED
    try:
        return bool(doc.needs_pass or doc.is_encrypted or doc.xref_get_key(-1, "Encrypt")[0] != "null"), ENGINE
    finally:
        doc.close()


def sidecars(paths):
    """The paths among `paths` that are a reading aid beside an uploadable file: a .md / .txt / .json file whose name,
    without its extension, is the name of a PDF / JPG / TIF file in the same folder («B-1 Passport.md» beside «B-1
    Passport.pdf»). They are not exhibit files a person uploads, and are counted, never named."""
    stems = {}
    for p in paths:
        d, fn = os.path.split(os.path.normcase(os.path.abspath(p)))
        stem, ext = os.path.splitext(fn)
        if ext.lower() in _UPLOAD_EXT:
            stems.setdefault(d, set()).add(stem)
    out = set()
    for p in paths:
        d, fn = os.path.split(os.path.normcase(os.path.abspath(p)))
        stem, ext = os.path.splitext(fn)
        if ext.lower() in _SIDE_EXT and stem in stems.get(d, ()):
            out.add(p)
    return out


def look(path):
    """What a person should look at in one file before an online filing - None when nothing; else {"bytes", "size"
    (None / band / over), "type" (None / tiff / other / unread), "what", "encrypted", "how"}."""
    try:
        n = os.path.getsize(path)
    except OSError as exc:
        return {"bytes": None, "size": None, "type": "unread", "what": "the file could not be read (%s)"
                % type(exc).__name__, "encrypted": None, "how": ""}
    kind, what = kind_of(path)
    enc, how = (None, "")
    if kind == "pdf":
        enc, how = encrypted(path)
    got = {"bytes": n, "size": size_reading(n), "type": None if kind in ("pdf", "jpeg") else kind, "what": what,
           "encrypted": enc, "how": how}
    if got["size"] is None and got["type"] is None and not enc:
        return None
    return got


def _why(f):
    bits = []
    if f["size"] == "over":
        bits.append("%s bytes: over 12 MB in both readings" % grouped(f["bytes"]))
    elif f["size"] == "band":
        bits.append("%s bytes: over 12 000 000, not over 12 582 912 - which «12MB» the page means it does not say"
                    % grouped(f["bytes"]))
    if f["type"] == "tiff":
        bits.append("a TIFF image - «For some forms, we also accept files in TIF or TIFF format.»")
    elif f["type"] == "unread":
        bits.append(f["what"])
    elif f["type"]:
        bits.append("its bytes are %s - not a PDF, JPG or JPEG" % f["what"])
    if f["encrypted"]:
        bits.append("encrypted or password-protected (read by %s)" % f["how"].split(" (")[0].split(" - ")[0])
    return "; ".join(bits)


def counts(found):
    """{"over", "band", "type", "encrypted"} over the findings."""
    return {"over": sum(1 for f in found if f["size"] == "over"),
            "band": sum(1 for f in found if f["size"] == "band"),
            "type": sum(1 for f in found if f["type"]),
            "encrypted": sum(1 for f in found if f["encrypted"])}


def method():
    """How this install reads a PDF's encryption: PyMuPDF, or the byte test where it is not installed."""
    try:
        _pdfengine.load()
    except ImportError:
        return BYTES
    return ENGINE


def section_lines(found, skipped=0, plain=0):
    """`check-exhibits`' section: nothing at all when no file is named (a package within the page's asks reads as
    before). `found` - findings with «shown», «id» and «of» (the original a derived file was made from) beside `look`'s
    keys; `skipped` - reading aids not looked at (`sidecars`); `plain` - files with no exhibit id that are no PDF or
    image, not looked at."""
    if not found:
        return []
    c = counts(found)
    L = ["## 🟡 FOR AN ONLINE FILING: exhibit files outside what USCIS's upload tips ask — %d" % len(found), "",
         "USCIS's tips page for filing forms online (%s, «Last Reviewed/Updated» %s, read %s): «%s» «%s» «%s» The page "
         "does not say which megabyte: krokai names a file over 12 000 000 bytes and says whether it is over 12 582 912 "
         "(12 x 1 024 x 1 024) too. A reading list for an online filing - it never moves the exit code, and krokai never "
         "splits, compresses or re-renders a file: make the smaller or unprotected copy outside krokai, record it "
         "(`krokai evidence derive <copy> --from <original> --kind other --apply`), and run again."
         % (PAGE["url"], PAGE["page_date"], PAGE["read"], PAGE["size"], PAGE["types"], PAGE["encrypt"]), "",
         "- over 12 MB in both readings: %d · between the readings: %d · not a PDF, JPG or JPEG by its bytes: %d · "
         "encrypted: %d" % (c["over"], c["band"], c["type"], c["encrypted"])]
    L.append("- encryption read by %s" % method())
    if skipped:
        L.append("- not looked at: %d reading aid(s) named like the PDF or image beside them (.md / .txt / .json)"
                 % skipped)
    if plain:
        L.append("- not looked at: %d file(s) with no exhibit id that are no PDF or image (their sections above list "
                 "them)" % plain)
    L.append("")
    for f in found:
        of = " — " + DERIVED.get(f.get("kind"), "a file derived (" + str(f.get("kind")) + ") from `%s`") % f["of"] \
            if f.get("of") else ""
        L.append("* `%s` (%s)%s — %s" % (f["shown"], f["id"], of, _why(f)))
    L.append("")
    return L


# how a derived file is named beside its original (the evidence record's derive kinds, `evidence.KINDS`)
DERIVED = {"label": "the labelled copy of `%s`", "translation": "the translation of `%s`",
           "ocr": "the OCR copy of `%s`", "redaction": "the redacted copy of `%s`", "excerpt": "an excerpt of `%s`",
           "unpacked": "a file unpacked from `%s`", "other": "a copy derived from `%s`",
           "certificate": "the translator's certificate of `%s`"}


def close_lines(found):
    """Step [18]'s lines (`close` / `next`), or None when no file is named."""
    if not found:
        return None
    c = counts(found)
    return ["[18] exhibit files for an online filing: %d outside what USCIS's upload tips ask (over 12 MB in both "
            "readings %d, between the readings %d, not a PDF / JPG / JPEG %d, encrypted %d) - a reading list, never the "
            "gate  🟡" % (len(found), c["over"], c["band"], c["type"], c["encrypted"]),
            "      every file: `krokai check-exhibits` (section «FOR AN ONLINE FILING»)"]


def copy_line(entry):
    """`labels add`: one line when the labelled copy - the file an online filing would upload - is over 12 000 000
    bytes (the copy is its original plus one appended revision); None otherwise."""
    n = (entry.get("copy") or {}).get("bytes")
    if n is None or size_reading(n) is None:
        return None
    o = (entry.get("original") or {}).get("bytes")
    return ("   🟡 for an online filing: the labelled copy is %s bytes (its original %s) - %s; USCIS's tips page (%s, "
            "«Last Reviewed/Updated» %s): «%s»" % (
                grouped(n), grouped(o) if o is not None else "?",
                "over 12 MB in both readings" if size_reading(n) == "over"
                else "over 12 000 000, not over 12 582 912 - which «12MB» the page means it does not say",
                PAGE["url"], PAGE["page_date"], PAGE["size"]))
