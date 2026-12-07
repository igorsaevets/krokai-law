# -*- coding: utf-8 -*-
"""What a file hands the outbound gate: its text by what the bytes ARE, every part of a package, never ZIP bytes.

🔴 K146 (2026-12-06). `krokai gate <file>` opened every file as UTF-8 text, so a Word file was read as the bytes of
its ZIP package. Measured on one note holding an AWS-shaped access key id (`private` record K146): saved as .md it was
BLOCKED, saved as .docx «outbound gate: clean», exit 0 - and so were the same note as .xlsx, .pptx, .odt, a PDF's
text, UTF-16 text (Notepad's «Unicode», PowerShell 5.1's `>`), a picture, a scan and a damaged .docx. A chat app takes
all of these as attachments. A Word file also keeps text its page does not show - a comment, a deleted tracked change,
a link's target, the document's properties, a document variable, a text box, alt text (Word's own Document Inspector
lists these places) - and every byte of it leaves with the file: 0 of 11 such places was read.

So the gate asks a different question from `check`: not «what does the reader see» (`readers.read_any`, mammoth's
body as Word shows it) but «what leaves this machine». Hence:

* a ZIP package (.docx .docm .xlsx .pptx .odt .ods .odp, an embedded workbook inside one, any .zip) is read PART BY
  PART with the standard library - so a bare install reads a Word file too (`read_any` needs mammoth). Text runs of
  one paragraph are joined (Word splits a word into runs at any formatting change or spell-check mark, so a key typed
  in one go can sit in two runs); every attribute value is read on its own line (a link's target, a document
  variable, alt text live in attributes);
* personal identifiers are looked for in the parts a reader sees as the document (body, notes, headers, footers,
  comments, deleted text, cells, slides) - the same reach as the text saved as .md; secrets everywhere, the document's
  properties, link targets and settings included. Hard rule 5 (Igor 2026-08-03): keys and passwords are the critical
  class and identifier detection is not widened without a real leak;
* a file whose text cannot be read - a picture, a scan, a damaged or encrypted package, a legacy .doc / .xls / .msg,
  a format the gate does not read, a missing engine for a PDF - is NOT READ: the gate never says «clean» about bytes
  it did not read. Its raw bytes are still searched for secrets, so nothing the old byte read caught is lost (a .doc
  stores its text uncompressed; a PDF's metadata often sits uncompressed);
* text is decoded the way `readers._decode_text` decodes it (a byte-order mark, UTF-8, the declared single-byte
  encoding) and UTF-16 without a mark is recognised - and is NEVER stripped of markup: a key in a Markdown link's
  target or an HTML attribute leaves with the file (`read_any` drops both, which is right for a quotation, not here).

`read_for_gate(path)` -> `(parts, unread, notes)`: parts `(name, text, scope)` with scope «all» (secrets and personal
identifiers), «secrets» (secrets only) or «raw» (secrets only, and only a kind no other part of the file found);
unread `(name, why)`; notes `(name, what inside it was not read)` - pictures, embedded objects, macros.
"""
from __future__ import annotations

import html
import io
import os
import re
import zipfile

__all__ = ["read_for_gate", "xml_text", "sniff", "MAX_PART", "MAX_TOTAL", "MAX_DEPTH"]

MAX_PART = 64 * 1024 * 1024        # bytes read from one part; past it the part is named, not read
MAX_TOTAL = 256 * 1024 * 1024      # bytes read from one package, nested ones included (a ZIP bomb stops here)
MAX_DEPTH = 3                      # a package inside a package inside a package
MAX_PARTS = 10000

_CFB = bytes.fromhex("D0CF11E0A1B11AE1")
_PICTURE_MAGIC = ((b"\x89PNG\r\n\x1a\n", "PNG"), (b"\xff\xd8\xff", "JPEG"), (b"GIF87a", "GIF"), (b"GIF89a", "GIF"),
                  (b"BM", "BMP"), (b"II*\x00", "TIFF"), (b"MM\x00*", "TIFF"), (b"\x00\x00\x01\x00", "ICO"))
_PICTURE_EXT = (".png", ".jpg", ".jpeg", ".jfif", ".gif", ".bmp", ".tif", ".tiff", ".emf", ".wmf", ".emz", ".wmz",
                ".webp", ".ico", ".heic", ".heif", ".wdp", ".jxr", ".svgz")
_FONT_EXT = (".ttf", ".otf", ".odttf", ".fntdata", ".woff", ".woff2", ".eot")
PICTURE_WHY = "a picture: the gate reads text, not pictures - its words were not checked (OCR it, or look at it)"
SCAN_WHY = ("its pages hold no text layer - a scan, or pictures of pages: the gate reads text, not pictures (OCR it, "
            "or look at it)")
OLE_WHY = ("a legacy Office file (.doc, .xls, .ppt, .msg) or a password-protected one - an OLE container the gate does "
           "not read: save it as .docx / .xlsx / .pptx (removing the password) and run the gate again")
BINARY_WHY = "not text, and not a format the gate reads (Word, Excel, PowerPoint, OpenDocument, PDF, ZIP, text)"


def sniff(head, name=""):
    """What the first bytes say the file IS: «zip», «pdf», «ole», «picture», «text» or «binary» - never the name
    alone (a .docx renamed .txt is still a package; a text file named .docx is still text)."""
    if head[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return "zip"
    if head.lstrip()[:5] == b"%PDF-":           # at the start: a note ABOUT PDFs that quotes «%PDF-» is still text
        return "pdf"
    if head.startswith(_CFB):
        return "ole"
    if any(head.startswith(m) for m, _n in _PICTURE_MAGIC) or (head[:4] == b"RIFF" and head[8:12] == b"WEBP") \
            or head[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftypavif"):
        return "picture"
    if _as_text(head) is not None:
        return "text"
    return "binary"


def _as_text(data):
    """Bytes -> str when they ARE text, else None. A byte-order mark decides; UTF-16 without one is recognised by its
    zero bytes standing on one side (Word's «Unicode» .txt saved without a mark).

    🔴 A FEW zero bytes do not make a file binary. The first build said so, and the noise census on a real matter's
    copy (`private` record K146) turned 15 saved web pages and text files - 4 to 18 stray zero bytes in 26 KB-1.8 MB,
    personal identifiers the old byte read had found - into NOT READ. Up to 1 % of the bytes they read as spaces;
    more is binary (a picture or a package is named by its magic bytes before this is asked)."""
    from .readers import _decode_text
    if data[:2] in (b"\xff\xfe", b"\xfe\xff") or data[:3] == b"\xef\xbb\xbf":
        return _decode_text(data)
    if b"\x00" in data:
        even, odd = data[0::2], data[1::2]
        for zeros, enc in ((odd, "utf-16-le"), (even, "utf-16-be")):
            if len(data) >= 4 and zeros.count(0) >= 0.9 * len(zeros):
                try:
                    return data[: len(data) - len(data) % 2].decode(enc).replace("\r\n", "\n").replace("\r", "\n")
                except UnicodeDecodeError:
                    return None
        if data.count(0) > 0.01 * len(data):
            return None
        data = data.replace(b"\x00", b" ")
    text = _decode_text(data)
    printable = sum(1 for ch in text[:4096] if ch.isprintable() or ch in "\n\t\r\f\v")
    return text if printable >= 0.95 * len(text[:4096]) else None


# ------------------------------------------------------------------------------------------------ XML of a package
# A tolerant tokenizer, not a parser: a damaged part still reads, and no entity is ever expanded (a «billion laughs»
# part has nothing to expand here). CDATA is text; comments, processing instructions and DOCTYPE are skipped.
_PIECE = re.compile(r"<!\[CDATA\[(.*?)\]\]>|<!--.*?-->|<[?!][^>]*>"
                    r"|<(/?)(?:[A-Za-z_][\w.\-]*:)?([A-Za-z_][\w.\-]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)(/?)>"
                    r"|([^<]+)", re.S)
_ATTR = re.compile(r"""([\w.\-:]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
# The elements whose text reads as one line: a paragraph (WordprocessingML, DrawingML, OpenDocument), a heading
# (OpenDocument), a shared string and an inline string (SpreadsheetML: rich text splits a cell's string into runs).
_PARAGRAPHS = frozenset(("p", "h", "si", "is"))
_DELETED = frozenset(("delText", "delInstrText"))


def xml_text(s):
    """`(text, deleted, attrs)` of one XML part: its text with every paragraph's runs joined into one line (Word
    splits a typed word into runs at a formatting change, an edit or a spell-check mark), the text of tracked
    deletions the same way, and every attribute value on its own line (namespace declarations left out)."""
    lines, deleted, attrs = [], [], []
    stack = []                                   # [local name, frame id]
    cur = {"t": None, "d": None}                 # the frame the last emitted text belonged to, per buffer
    buf = {"t": lines, "d": deleted}
    counter = [0]

    def emit(kind, frame, piece):
        out = buf[kind]
        if cur[kind] == frame and out:
            out[-1] += piece
        else:
            out.append(piece)
            cur[kind] = frame

    def frame_of():
        for name, fid in reversed(stack):
            if name in _PARAGRAPHS:
                return fid
        return stack[-1][1] if stack else 0

    for m in _PIECE.finditer(s):
        cdata, close, local, attr_s, selfclose, text = m.group(1, 2, 3, 4, 5, 6)
        if local is not None:
            if attr_s:
                for a in _ATTR.finditer(attr_s):
                    if not a.group(1).startswith("xmlns"):
                        v = html.unescape(a.group(2) if a.group(2) is not None else a.group(3) or "")
                        if v.strip():
                            attrs.append(v)
            if close:
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i][0] == local:
                        del stack[i:]
                        break
                continue
            if local in ("tab", "ptab"):                 # K128: Word's absolute-position tab is a tab too
                emit("t", frame_of(), "\t")
            elif local in ("br", "cr", "line-break"):
                emit("t", frame_of(), "\n")
            elif local == "noBreakHyphen":               # K128: a word typed with no-break hyphens keeps them
                emit("t", frame_of(), "-")
            elif local == "s" and stack and stack[-1][0] in ("p", "h", "span", "a"):
                emit("t", frame_of(), " ")       # OpenDocument's <text:s/> is a space
            if not selfclose:
                counter[0] += 1
                stack.append([local, counter[0]])
            continue
        piece = cdata if cdata is not None else html.unescape(text or "")
        if not piece:
            continue
        parent = stack[-1][0] if stack else ""
        if not piece.strip() and parent not in ("t", "delText", "instrText", "span"):
            continue                              # the indentation of a pretty-printed part
        emit("d" if parent in _DELETED else "t", frame_of(), piece)
    return "\n".join(lines), "\n".join(deleted), "\n".join(attrs)


# The parts a reader sees as the document: personal identifiers are looked for here (hard rule 5: the same reach as
# the text saved as .md). Every other part - properties, settings, link targets, custom XML, styles - is searched
# for secrets only.
_CONTENT = re.compile(r"(?:^|/)(?:document|footnotes|endnotes|comments[\w]*|header\d*|footer\d*"
                      r"|sharedStrings|sheet\d+|threadedComment\w*|slide\d+|notesSlide\d+|comment\d*)\.xml$"
                      r"|^(?:content|styles)\.xml$", re.I)
_LABELS = ((r"(?:^|/)document\.xml$", "body"), (r"footnotes\.xml$", "footnotes"), (r"endnotes\.xml$", "endnotes"),
           (r"comments[\w]*\.xml$", "comments"), (r"header\d*\.xml$", "header"), (r"footer\d*\.xml$", "footer"),
           (r"^docProps/custom\.xml$", "custom properties"), (r"^docProps/", "document properties"),
           (r"^meta\.xml$", "document properties"), (r"\.rels$", "link targets"),
           (r"(?:^|/)settings\.xml$", "document settings"), (r"^customXml/", "custom XML data"),
           (r"sharedStrings\.xml$", "cell text"), (r"/sheet(\d+)\.xml$", "sheet \\1"), (r"/slide(\d+)\.xml$",
           "slide \\1"), (r"notesSlide(\d+)\.xml$", "speaker notes \\1"), (r"^content\.xml$", "body"),
           (r"^styles\.xml$", "styles, headers and footers"))


def _label(member):
    for rx, lab in _LABELS:
        m = re.search(rx, member, re.I)
        if m:
            return m.expand(lab)
    return member


def _package(data, name, depth, budget, parts, unread, notes):
    """Every part of the ZIP package `data` into `parts`; what it cannot read into `unread` / `notes`."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        infos = z.infolist()
    except Exception as exc:                                         # noqa: BLE001 - every failure is the file's own
        unread.append((name, "a damaged ZIP package (%s): re-save it and run the gate again" % type(exc).__name__))
        return
    pictures, other = 0, []
    if len(infos) > MAX_PARTS:
        unread.append((name, "a package of %d parts - more than the gate reads (%d)" % (len(infos), MAX_PARTS)))
        return
    for info in infos:
        member = info.filename
        if member.endswith("/"):
            continue
        low = member.lower()
        if info.flag_bits & 0x1:
            unread.append((name, "an encrypted ZIP package (%s): its parts cannot be read without the password"
                           % member))
            return
        if low.endswith(_FONT_EXT):
            continue                                         # glyphs, not the document's words
        if low.endswith(_PICTURE_EXT):
            pictures += 1
            continue
        try:
            with z.open(info) as fh:
                raw = fh.read(min(MAX_PART, max(budget[0], 0)) + 1)
        except Exception as exc:                                     # noqa: BLE001
            unread.append((name, "a damaged ZIP package: its part %s does not read (%s)" % (member, type(exc).__name__)))
            return
        if len(raw) > MAX_PART:
            unread.append((name, "its part %s is larger than the gate reads (%d MB)" % (member, MAX_PART >> 20)))
            return
        if len(raw) > budget[0]:
            unread.append((name, "the package unpacks to more than the gate reads (%d MB)" % (MAX_TOTAL >> 20)))
            return
        budget[0] -= len(raw)
        sub = "%s [%s]" % (name, _label(member))
        kind = sniff(raw[:4096], member)
        if kind == "zip":
            if depth >= MAX_DEPTH:
                unread.append((name, "a package nested deeper than %d (%s)" % (MAX_DEPTH, member)))
                return
            _package(raw, "%s [%s]" % (name, member), depth + 1, budget, parts, unread, notes)
            continue
        if kind == "picture":
            pictures += 1
            continue
        text = _as_text(raw) if kind == "text" else None
        if text is None:
            other.append(member)                             # an embedded OLE object, macros, printer settings
            parts.append((sub, raw.decode("latin-1"), "raw"))
            continue
        scope = "all" if (_CONTENT.search(member) or not member.lower().endswith((".xml", ".rels", ".vml"))) \
            else "secrets"
        if text.lstrip()[:1] == "<":
            body, deleted, attrs = xml_text(text)
            parts.append((sub, body, scope))
            if deleted.strip():
                parts.append(("%s [deleted text, tracked changes]" % name, deleted, scope))
            if attrs.strip():
                parts.append(("%s [%s, attributes]" % (name, _label(member)), attrs, "secrets"))
            parts.append((sub, text, "raw"))
        else:
            parts.append((sub, text, scope))
    if pictures:
        notes.append((name, "%d picture%s inside - their words were not checked" % (pictures, "" if pictures == 1 else "s")))
    if other:
        notes.append((name, "%d embedded binary part%s (an object, macros, printer settings) read only as raw bytes: %s"
                      % (len(other), "" if len(other) == 1 else "s", ", ".join(other[:3]) + (" ..." if len(other) > 3 else ""))))


def _pdf(path, name, data, parts, unread, notes):
    from .readers import read_pdf, MissingReader, unread_reason
    parts.append((name, data.decode("latin-1"), "raw"))      # an uncompressed dictionary: metadata, links, notes
    try:
        text = read_pdf(path)
    except MissingReader as exc:
        unread.append((name, unread_reason(exc)))
        return
    except Exception as exc:                                         # noqa: BLE001
        unread.append((name, "the PDF does not read (%s): re-save it and run the gate again" % type(exc).__name__))
        return
    if not (text or "").strip():
        unread.append((name, SCAN_WHY))
    else:
        parts.append(("%s [text]" % name, text, "all"))
    # 🔴 What a PDF keeps beside its pages - metadata, a link's target, an annotation's note, a form field's value,
    # an attached file's name - is read through PyMuPDF when it is installed; without it, only as raw bytes (above),
    # which misses the same dictionaries kept in a compressed object stream.
    try:
        from . import _pdfengine
        fitz = _pdfengine.load()
    except Exception:                                                # noqa: BLE001
        fitz = None
    if fitz is None:
        notes.append((name, "its metadata, links and annotations were read only as raw bytes (PyMuPDF is not "
                            "installed)"))
        return
    vals = []
    try:
        d = fitz.open(path)
        vals += [str(v) for v in (d.metadata or {}).values() if v]
        for pg in d:
            vals += [str(lk.get("uri") or "") for lk in pg.get_links()]
            for a in (pg.annots() or []):
                vals += [str(v) for v in (a.info or {}).values() if v]
            for wdg in (pg.widgets() or []):
                vals += [str(wdg.field_value or ""), str(wdg.field_name or "")]
        try:
            vals += [str(n) for n in d.embfile_names()]
            if d.embfile_count():
                notes.append((name, "%d attached file%s inside - not read" % (d.embfile_count(),
                                                                             "" if d.embfile_count() == 1 else "s")))
        except Exception:                                            # noqa: BLE001
            pass
        d.close()
    except Exception:                                                # noqa: BLE001
        pass
    vals = [v for v in vals if v.strip()]
    if vals:
        parts.append(("%s [metadata, links, annotations, form fields]" % name, "\n".join(vals), "secrets"))


def read_for_gate(path):
    """`(parts, unread, notes)` for one path the gate was given - see the module note."""
    name = os.path.basename(path) or path
    parts, unread, notes = [], [], []
    if not os.path.isfile(path):
        unread.append((name, "not a file (%s)" % ("no such path" if not os.path.exists(path) else "a folder")))
        return parts, unread, notes
    try:
        with open(path, "rb") as fh:
            data = fh.read(MAX_TOTAL + 1)
    except OSError as exc:
        unread.append((name, "it could not be opened (%s)" % (exc.strerror or type(exc).__name__)))
        return parts, unread, notes
    if len(data) > MAX_TOTAL:
        unread.append((name, "larger than the gate reads (%d MB)" % (MAX_TOTAL >> 20)))
        return parts, unread, notes
    if not data:
        parts.append((name, "", "all"))
        return parts, unread, notes
    kind = sniff(data[:4096], name)
    if kind == "text":
        text = _as_text(data)
        if text is not None:
            parts.append((name, text, "all"))
            return parts, unread, notes
        kind = "binary"
    if kind == "zip":
        _package(data, name, 1, [MAX_TOTAL], parts, unread, notes)
        parts.append((name, data.decode("latin-1"), "raw"))
    elif kind == "pdf":
        _pdf(path, name, data, parts, unread, notes)
    else:
        unread.append((name, {"ole": OLE_WHY, "picture": PICTURE_WHY}.get(kind, BINARY_WHY)))
        parts.append((name, data.decode("latin-1"), "raw"))
        if kind == "ole":
            parts.append((name, data.decode("utf-16-le", "replace"), "raw"))
    return parts, unread, notes
