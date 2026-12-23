# -*- coding: utf-8 -*-
"""Exhibit labels on PDF pages, written so that the original cannot change - and an audit of a
package someone else labelled (K330b).

WHY THIS EXISTS. K330 (2026-12-12) measured a real EB-1A package whose exhibits an AI agent had
labelled «at the end» with stamping scripts it wrote itself and ran several times over the same
files. The labelling step kept every page's content - the owner's first diagnosis, «the text layer
was deleted», was wrong for both files he named. The damage was what the later passes PAINTED: each
one laid a white band over the previous label and over the browser's printed date, title and
address before writing its own, so 295 text spans in 22 of 203 files stayed in the text layer while
the page no longer showed them - a reader of the text (krokai included) sees a different document
than the officer does. Web pages had been captured as full-page screenshots, so 47 files showed no
text but the label. An agent handed a file-transforming chore builds a tool and iterates in place;
prose telling it not to is overridden (K316). So the safe way is a command, and the command proves
what it changed instead of promising it.

HOW `add` PROVES IT. The original file is copied byte for byte and ONE revision is appended to the
copy (a PDF incremental update, ISO 32000-1 §7.5.6): the label's text in a new content stream, the
font it names, and a record of the revision in the document's page-piece dictionary (/PieceInfo,
§14.5). Then five instruments, each independent of the others, must agree before the copy is kept:
  1. bytes - the copy's first N bytes hash to the original's SHA-256 (the original is recoverable
     by cutting the file there; any PDF reader that shows revisions shows it);
  2. structure - each content stream of the original page is still on the page, in order, byte for
     byte;
  3. paint order - MuPDF's paint log of the labelled page begins with the original page's log, item
     for item, and adds nothing but text inside the label's box;
  4. text - the page's text is the original's plus the label, nothing lost, nothing moved;
  5. pixels - a render differs from the original's only inside the label's box, and does differ
     there (a label nobody can see is refused too).
A failure deletes the copy. The label goes where the original page SHOWS nothing (a render of the
spot is one LIGHT colour), holds no text, visible or an invisible OCR layer, no annotation or form
field (they paint after the content; a print-only one shows on paper alone) and no drawn line,
picture or shape smaller than a quarter of the page (a light rule passed the pixels) - never over
content, never on a white box of its own; `verify` re-proves that spot on the original page. Also
refused (K330c, the K330b panel, each reproduced on a synthetic PDF): a file that already carries a
label (label the original, once), an owner-password file (it opens without asking - MuPDF reads it
unencrypted - and the copy kept the encryption USCIS asks to leave out), a digitally signed one
(readers report the copy «changed since signing»), one with layers hidden by default (a label could
cover what they show). `verify` also names a revision appended after krokai's (its /Prev must point
at the original's cross-reference) and any catalog entry the revision changed (MuPDF's writer turns
/PageMode to /UseAttachments in a file with attachments); another tool's /PieceInfo entry is kept.

WHY AN APPENDED REVISION AND NOT A REWRITE. A rewritten file can keep every stream and still prove
nothing byte-level - the original's bytes would exist only in a backup the reader of the copy never
sees. An appended revision carries its own proof: `audit` re-proves a krokai-labelled file with no
original beside it, because the original is the file's own first N bytes (the /PieceInfo record
names N and the hash). A PDF that cannot take an appended revision (damaged and repaired on open,
encrypted) is refused with that reason, not rewritten.

THE AUDIT of a package labelled by another tool names three things K330 measured, each by a
signature precise enough not to accuse a page's own design: text under a later opaque WHITE band
that spans the page's full width and touches its top or bottom edge (the stamping tool's own
signature - a web page's modal panel over its list and a clipped half-page read «hidden» to any
wider test, and are the page's design, K330 part 1); pages that carry more than one exhibit label
(stacked passes); pages whose only text is a label (a picture - nothing to check a quotation
against). A krokai-labelled file is re-proved AND read the same way - its original may hide text
already (K330c). PyMuPDF does the reading and the writing
(the optional `krokai[pdf]`); without it the command refuses in one line.
"""
from __future__ import print_function

import hashlib
import io
import json
import os
import re
import shutil
import time

from . import __version__, _pdfengine, held, readers, uploads

DPI = 100                   # render resolution of the pixel instrument and the free-spot test
MARGIN = 18.0               # points between the label and the page edge (a quarter inch)
SIZE = 10.0                 # the label's font size in points
PAD = 3.0                   # points of free space the label keeps around its text
FONT = "helv"               # the built-in Helvetica: no font file is embedded, WinAnsi characters only
BLANK_TOL = 40              # a pixel this far (0-255, any channel) from the spot's median colour is ink
BLANK_SHARE = 0.995         # the share of pixels that must be paper for the spot to count as blank
BAND = 0.12                 # audit: an edge band is thinner than 12 % of the page height
EDGE_TOL = 1.5              # audit: points within which a band «touches» the page edge / spans its width
WHITE = 0.97                # audit: a fill this close to white in every channel
EDGE_ZONE = 0.12            # a label at a page edge: its centre within 12 % of the top or bottom
LIGHT = 160                 # the spot's colour must be at least this light (0-255 luma) for a black label
SMALL = 0.25                # a painted item under this share of the page is tested by its box, not by pixels
PAINT = ("fill-path", "stroke-path", "fill-image", "fill-imagemask", "fill-shade")
POSITIONS = ("bottom-right", "bottom-left", "bottom-center", "top-right", "top-left", "top-center")
KEY = "Krokai"              # our entry in /PieceInfo
MANIFEST = "krokai-labels.json"

LABEL_RE = re.compile(r"^\s*(?:exhibit|exh\.|ex\.)\s+[#:]?\s*(?=\S*\d|[A-Za-z]\b)[A-Za-z0-9][A-Za-z0-9.\-_]{0,15}",
                      re.IGNORECASE)
PAGE_RE = re.compile(r"^\s*(?:page\s+\d+\s+of\s+\d+|\d+\s*/\s*\d+)\s*$", re.IGNORECASE)
URL_RE = re.compile(r"https?://", re.IGNORECASE)
DATE_RE = re.compile(r"\d{1,2}[./]\d{1,2}[./]\d{2,4}")


class LabelError(Exception):
    """A refusal or a failed proof - the message says which and what to do."""


def _fitz():
    try:
        return _pdfengine.load()
    except ImportError:
        raise LabelError('krokai labels needs PyMuPDF, which is not installed here: pip install "krokai[pdf]"')


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _text(span):
    return "".join(chr(c[0]) for c in span.get("chars") or ())


def _vis(fitz, page, bbox):
    """A box of the unrotated page in the coordinates of the page as shown (E-1091: PyMuPDF boxes are
    unrotated, `page.rect` is rotated)."""
    return fitz.Rect(bbox) * page.rotation_matrix


def _spans(fitz, page):
    """Every non-blank text span, visible or not: (text, box as shown)."""
    out = []
    for sp in page.get_texttrace():
        t = _text(sp)
        if t.strip():
            out.append((t, _vis(fitz, page, sp["bbox"])))
    return out


def is_label(text):
    return bool(LABEL_RE.match(text) or PAGE_RE.match(text))


def _at_edge(page, box):
    h = page.rect.height or 1.0
    cy = (box.y0 + box.y1) / 2.0
    return cy <= EDGE_ZONE * h or cy >= (1 - EDGE_ZONE) * h


def _render(page):
    return page.get_pixmap(dpi=DPI, alpha=False)


def _px(box, pix, page, grow=0):
    """A box as shown -> (x0, y0, x1, y1) pixel bounds in a render of the page, clipped to it."""
    k = pix.width / (page.rect.width or 1.0)
    return (max(0, int(box.x0 * k) - grow), max(0, int(box.y0 * k) - grow),
            min(pix.width, int(box.x1 * k + 0.999) + grow), min(pix.height, int(box.y1 * k + 0.999) + grow))


def _blank(pix, page, box):
    """True when the render shows one LIGHT colour inside `box` - paper, or a light background of one colour.
    A dark one would take a black label nobody can read (K330c, panel: a navy page took one, every check
    green, because black on navy still changes pixels)."""
    x0, y0, x1, y1 = _px(box, pix, page)
    if x1 <= x0 or y1 <= y0:
        return False
    n, stride, s = pix.n, pix.stride, pix.samples
    vals = [[] for _ in range(n)]
    for y in range(y0, y1):
        row = s[y * stride + x0 * n:y * stride + x1 * n]
        for c in range(n):
            vals[c].extend(row[c::n])
    med = [sorted(v)[len(v) // 2] for v in vals]
    total = len(vals[0])
    ink = sum(1 for i in range(total) if any(abs(vals[c][i] - med[c]) > BLANK_TOL for c in range(n)))
    luma = (0.299 * med[0] + 0.587 * med[1] + 0.114 * med[2]) if n >= 3 else med[0]
    return ink <= (1 - BLANK_SHARE) * total and luma >= LIGHT


def _paint_boxes(fitz, page):
    """Boxes (as shown) of what the page paints besides text, each under SMALL of the page: a rule, a logo, a
    stamp image, an annotation's frame. Measured (K330c, panel): a 0.88-grey rule across the spot read as paper
    to the pixel test (within its 40 levels). A page-sized item - a scan, a background - is left to the pixels."""
    area = abs(page.rect) or 1.0
    out = []
    for t, r in page.get_bboxlog():
        if t in PAINT:
            b = _vis(fitz, page, r)
            if abs(b) < SMALL * area:
                out.append(b)
    return out


def _annot_boxes(fitz, page):
    """Every annotation's and form field's box (as shown), whatever its flags: they paint AFTER the page's
    content, so a label under one is covered (K330c, panel: a white FreeText hid half a label and a print-only
    one shows only on paper - both passed the five checks)."""
    return [_vis(fitz, page, a.rect) for a in page.annots()] + [_vis(fitz, page, w.rect) for w in page.widgets()]


def why_not_free(fitz, page, box, pix, spans, paints, annots):
    """'' when the label's box is free on this page, else why not. `add` chooses a spot with it and
    `verify` re-proves the recorded spot on the original page with it (K330c: the pixel instrument confines
    the change to the box, it never proved the box was empty)."""
    if not page.rect.contains(box):
        return "it is off the page"
    if any(box.intersects(b) for _, b in spans):
        return "it crosses text the page holds (visible or not)"
    if any(box.intersects(b) for b in annots):
        return "an annotation or a form field lies over it"
    if any(box.intersects(b) for b in paints):
        return "the page draws a line, a picture or a shape there"
    if not _blank(pix, page, box):
        return "it is not one light colour there"
    return ""


def _box_for(fitz, page, text, where):
    """The label's box (as shown) and its baseline start for one position."""
    w = fitz.get_text_length(text, fontname=FONT, fontsize=SIZE)
    W, H = page.rect.width, page.rect.height
    edge, _, side = where.partition("-")
    base = H - MARGIN if edge == "bottom" else MARGIN + 0.75 * SIZE
    x0 = {"left": MARGIN, "right": W - MARGIN - w, "center": (W - w) / 2.0}[side]
    box = fitz.Rect(x0 - PAD, base - 0.75 * SIZE - PAD, x0 + w + PAD, base + 0.25 * SIZE + PAD)
    return box, fitz.Point(x0, base)


def _order(where):
    edge = where.partition("-")[0]
    same = [p for p in POSITIONS if p.startswith(edge) and p != where]
    return [where] + same + [p for p in POSITIONS if not p.startswith(edge)]


def free_spot(fitz, page, text, where, pix=None, spans=None):
    """The first position (the asked one first, then its edge, then the other edge) where the label's
    box lies on the page, crosses no text span (an invisible OCR layer included: a label there would
    be read into that line) and covers only pixels of one colour. None when there is none."""
    pix = pix or _render(page)
    spans = _spans(fitz, page) if spans is None else spans
    paints, annots = _paint_boxes(fitz, page), _annot_boxes(fitz, page)
    for pos in _order(where):
        box, pt = _box_for(fitz, page, text, pos)
        if not why_not_free(fitz, page, box, pix, spans, paints, annots):
            return pos, box, pt
    return None


def edge_lines(fitz, page, spans=None):
    """The text at the page's top and bottom edge as LINES: a label set as two spans («Exhibit» + «B10»,
    measured on 10 translated exhibits of K330's package) is one label. Spans outside the page box are
    on no page (K330's H21 holds an invisible label above the top edge)."""
    rows = sorted(((t.strip(), b) for t, b in (_spans(fitz, page) if spans is None else spans)
                   if _at_edge(page, b) and b.intersects(page.rect)),
                  key=lambda r: (round((r[1].y0 + r[1].y1) / 6.0), r[1].x0))
    lines = []
    for t, b in rows:
        cy = (b.y0 + b.y1) / 2.0
        if lines and abs(lines[-1][2] - cy) <= 3 and -1 <= b.x0 - lines[-1][1].x1 <= 1.5 * SIZE:
            lines[-1] = (lines[-1][0] + " " + t, lines[-1][1] | b, lines[-1][2])
        else:
            lines.append((t, fitz.Rect(b), cy))
    return [(t, b) for t, b, _ in lines]


def existing_label(fitz, doc):
    """Why this file counts as labelled already, or ''."""
    if _record(doc):
        return "krokai labelled it already (its /PieceInfo records the revision)"
    for page in doc:
        for t, box in edge_lines(fitz, page):
            if LABEL_RE.match(t):
                return "page %d already carries a label at its edge («%s»)" % (page.number + 1, t[:40])
    return ""


def _record(doc):
    """The document-level record of a krokai label revision: {'bytes': N, 'sha256': hex} or None."""
    try:
        cat = doc.pdf_catalog()
        kind, n = doc.xref_get_key(cat, "PieceInfo/%s/Private/OriginalBytes" % KEY)
        kind2, h = doc.xref_get_key(cat, "PieceInfo/%s/Private/OriginalSHA256" % KEY)
    except Exception:                                    # noqa: BLE001 - no record
        return None
    if kind != "int" or kind2 != "string":
        return None
    return {"bytes": int(n), "sha256": h.strip("()<>")}


def _page_record(doc, page):
    """(label, box as shown) recorded for a labelled page, or None."""
    k, lab = doc.xref_get_key(page.xref, "PieceInfo/%s/Private/Label" % KEY)
    k2, box = doc.xref_get_key(page.xref, "PieceInfo/%s/Private/Box" % KEY)
    if k == "null" or k2 != "array":
        return None
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", box)]
    if len(nums) != 4:
        return None
    if lab.startswith("<") and lab.endswith(">"):
        lab = bytes.fromhex(lab[1:-1]).decode("cp1252")
    elif lab.startswith("(") and lab.endswith(")"):
        lab = lab[1:-1]
    return lab, nums


def _signed(fitz, doc):
    """True when a signature field holds a signature or the catalog certifies the file (/Perms)."""
    if doc.xref_get_key(doc.pdf_catalog(), "Perms")[0] != "null":
        return True
    return any(w.field_type == fitz.PDF_WIDGET_TYPE_SIGNATURE and doc.xref_get_key(w.xref, "V")[0] != "null"
               for page in doc for w in page.widgets())


def _put_piece(doc, xref, value):
    """Add our entry to an object's /PieceInfo, keeping every other product's entry (ISO 32000-1 §14.5; K330c,
    panel: the whole dictionary was replaced and another tool's private data lost)."""
    kind, v = doc.xref_get_key(xref, "PieceInfo")
    if kind == "xref":
        doc.xref_set_key(int(v.split()[0]), KEY, value)
    elif kind == "dict":
        doc.xref_set_key(xref, "PieceInfo/" + KEY, value)
    else:
        doc.xref_set_key(xref, "PieceInfo", "<</%s %s>>" % (KEY, value))


def _fill(text, page_no, pages):
    return text.replace("{page}", str(page_no)).replace("{pages}", str(pages))


def add(src, out_dir, text, where="bottom-right", first_only=False, over_existing=False):
    """Write a labelled copy of `src` into `out_dir` and prove it (module docstring). Returns the
    manifest entry; raises LabelError with the reason, leaving no copy behind."""
    fitz = _fitz()
    if where not in POSITIONS:
        raise LabelError("--where takes one of: %s" % ", ".join(POSITIONS))
    if not os.path.isfile(src) or not src.lower().endswith(".pdf"):
        raise LabelError("not a PDF file: %s" % src)
    if not text.strip():
        raise LabelError("the label text is empty")
    bad = sorted({c for c in text if not (" " <= c <= "~")})
    if bad:
        # measured (K330b): with «·» the glyphs ran 3.4 pt past the width PyMuPDF predicts for the
        # built-in Helvetica, so the label would cover margin nobody checked - the proof refused it
        raise LabelError("the label «%s» holds characters other than plain ASCII (%s) - write it with ASCII "
                         "letters, digits and punctuation, e.g. «Exhibit A-1, page {page} of {pages}»"
                         % (text, " ".join(bad)))
    os.makedirs(out_dir, exist_ok=True)
    if os.path.normcase(os.path.realpath(out_dir)) == os.path.normcase(os.path.realpath(os.path.dirname(os.path.abspath(src)))):
        raise LabelError("--out is the original's own folder - write the labelled copies to a NEW folder and keep "
                         "the originals untouched")
    dst = os.path.join(out_dir, os.path.basename(src))
    if os.path.exists(dst):
        raise LabelError("%s exists already - krokai never overwrites a labelled copy; delete it or choose "
                         "another --out folder" % dst)
    orig_bytes = io.open(src, "rb").read()
    doc = fitz.open(stream=orig_bytes, filetype="pdf")
    try:
        # an owner password alone opens without asking: MuPDF then reads is_encrypted False (K330c, panel) - the
        # trailer's /Encrypt says it, and an appended revision keeps the encryption USCIS asks to leave out
        if doc.needs_pass or doc.is_encrypted or doc.xref_get_key(-1, "Encrypt")[0] != "null":
            raise LabelError("the PDF is encrypted or password-protected (an owner password counts) - USCIS asks "
                             "for files that are not; ask the person for an unprotected copy, keep the original, "
                             "label the copy")
        if _signed(fitz, doc):
            raise LabelError("the PDF is digitally signed: a label appended after the signature makes PDF readers "
                             "report the document changed since signing (a certified one turns invalid) - keep "
                             "the signed original as it is; label a copy printed to PDF, or a cover page")
        off = sorted(v.get("name") or "?" for v in (doc.get_ocgs() or {}).values() if not v.get("on"))
        if off:
            raise LabelError("the PDF holds layers hidden by default (%s): a label could cover what they show when "
                             "switched on - print the file to PDF and label the printed copy" % ", ".join(off[:3]))
        if doc.is_repaired or not doc.can_save_incrementally():
            raise LabelError("the PDF is damaged (MuPDF had to repair its cross-reference table), so a label "
                             "cannot be appended without rewriting the whole file - and then nothing proves the "
                             "original is intact. Make a repaired copy (print it to PDF), keep this file beside "
                             "it, and label the repaired copy")
        why = existing_label(fitz, doc)
        if why and not over_existing:
            raise LabelError("%s - label the ORIGINAL file, once; a second label over the first is how a "
                             "package ends up with covered text (--over-existing-label only when a person says "
                             "that stamp belongs to the document itself)" % why)
        n = doc.page_count
        plan, skipped = [], []
        for page in doc:
            if first_only and page.number > 0:
                break
            label = _fill(text, page.number + 1, n)
            got = free_spot(fitz, page, label, where)
            if not got:
                if page.number == 0:
                    raise LabelError("page 1 has no free margin: every place for the label would cover something "
                                     "the page shows or its text layer holds")
                skipped.append(page.number + 1)
                continue
            plan.append((page.number, label) + got)
    finally:
        doc.close()

    shutil.copyfile(src, dst)
    try:
        doc = fitz.open(dst)
        try:
            stamp = time.strftime("D:%Y%m%d%H%M%SZ", time.gmtime())
            for pno, label, pos, box, pt in plan:
                page = doc[pno]
                before = set(page.get_contents())
                page.insert_text(pt * page.derotation_matrix, label, fontsize=SIZE, fontname=FONT,
                                 color=(0, 0, 0), rotate=page.rotation)
                for x in page.get_contents():
                    if x not in before:
                        data = doc.xref_stream(x) or b""
                        if b"BT" in data:
                            sub = b"Header" if pos.startswith("top") else b"Footer"
                            doc.update_stream(x, b"/Artifact <</Type /Pagination /Subtype /" + sub + b">> BDC\n"
                                              + data + b"\nEMC\n")
                doc.xref_set_key(page.xref, "LastModified", "(%s)" % stamp)
                _put_piece(doc, page.xref, "<</LastModified (%s) /Private <</Label <%s> /Box [%.2f %.2f %.2f %.2f]>> >>"
                           % (stamp, label.encode("cp1252").hex(), box.x0, box.y0, box.x1, box.y1))
            _put_piece(doc, doc.pdf_catalog(), "<</LastModified (%s) /Private <</OriginalBytes %d /OriginalSHA256 (%s) "
                       "/Tool (krokai %s)>> >>" % (stamp, len(orig_bytes), _sha(orig_bytes), __version__))
            doc.saveIncr()
        finally:
            doc.close()
        problems = verify(dst, expect_sha=_sha(orig_bytes))
        if problems is None:
            problems = ["the copy carries no krokai record after the write"]
        if problems:
            raise LabelError("the labelled copy failed its own proof and was deleted: " + "; ".join(problems[:6]))
    except BaseException:
        if os.path.exists(dst):
            held.remove(dst)
        raise
    lab_bytes = io.open(dst, "rb").read()
    return {"source": os.path.abspath(src), "output": os.path.abspath(dst), "label": text,
            "pages": n, "labelled": [p + 1 for p, *_ in plan], "skipped": skipped,
            "positions": sorted({pos for _, _, pos, _, _ in plan}),
            "original": {"bytes": len(orig_bytes), "sha256": _sha(orig_bytes)},
            "copy": {"bytes": len(lab_bytes), "sha256": _sha(lab_bytes)},
            "tool": "krokai %s" % __version__, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def _diff_outside(pa, pb, keep):
    """Pixels that differ outside the pixel boxes `keep`; and pixels that differ inside them."""
    if (pa.width, pa.height, pa.n) != (pb.width, pb.height, pb.n):
        return -1, 0
    n, st, sa, sb = pa.n, pa.stride, pa.samples, pb.samples
    out = inside = 0
    for y in range(pa.height):
        ra, rb = sa[y * st:y * st + pa.width * n], sb[y * st:y * st + pb.width * n]
        if ra == rb:
            continue
        cols = [(x0, x1) for x0, y0, x1, y1 in keep if y0 <= y < y1]
        for x in range(pa.width):
            if ra[x * n:x * n + n] != rb[x * n:x * n + n]:
                if any(x0 <= x < x1 for x0, x1 in cols):
                    inside += 1
                else:
                    out += 1
    return out, inside


def verify(path, expect_sha=None):
    """Re-prove a krokai-labelled file against its own first N bytes. None when the file carries no
    krokai record; else the list of problems ([] = the original is intact and every page shows it
    unchanged but for the label)."""
    fitz = _fitz()
    raw = io.open(path, "rb").read()
    lab = fitz.open(stream=raw, filetype="pdf")
    try:
        rec = _record(lab)
        if not rec:
            return None
        problems = []
        n = rec["bytes"]
        if not 0 < n < len(raw) or _sha(raw[:n]) != rec["sha256"]:
            return ["its first %d bytes are no longer the original (the SHA-256 the record names differs) - "
                    "the file was changed after krokai labelled it" % n]
        if expect_sha and rec["sha256"] != expect_sha:
            problems.append("the recorded original is not the file that was labelled")
        # krokai's revision must be the LAST one: its cross-reference section points back at the original's
        # (K330c, panel: a revision appended later - a catalog change, the label taken out - read clean)
        ends = re.findall(rb"startxref\s+(\d+)", raw[:n])
        k, prev = lab.xref_get_key(-1, "Prev")
        if not ends or k != "int" or int(prev) != int(ends[-1]):
            problems.append("a revision was appended after krokai's - the file was changed after krokai labelled it")
        org = fitz.open(stream=raw[:n], filetype="pdf")
        try:
            if org.page_count != lab.page_count:
                return problems + ["the page count changed (%d -> %d)" % (org.page_count, lab.page_count)]
            # the catalog keeps every entry but our /PieceInfo (K330c, panel: MuPDF's writer turns /PageMode to
            # /UseAttachments when the file carries attachments - a change no page shows)
            oc, lc = org.pdf_catalog(), lab.pdf_catalog()
            for key in sorted(set(org.xref_get_keys(oc)) | set(lab.xref_get_keys(lc))):
                if key != "PieceInfo" and org.xref_get_key(oc, key) != lab.xref_get_key(lc, key):
                    problems.append("the document's catalog changed (/%s)" % key)
            for po, pl in zip(org, lab):
                problems.extend("page %d: %s" % (po.number + 1, p) for p in _page_problems(fitz, lab, po, pl))
        finally:
            org.close()
        return problems
    finally:
        lab.close()


def _page_problems(fitz, lab, po, pl):
    out = []
    if po.rotation != pl.rotation or tuple(po.mediabox) != tuple(pl.mediabox) or tuple(po.cropbox) != tuple(pl.cropbox):
        out.append("its size, box or rotation changed")
        return out
    rec = _page_record(lab, pl)
    box = fitz.Rect(rec[1]) if rec else fitz.Rect()
    oc, lc = po.get_contents(), pl.get_contents()
    pos = [lc.index(x) if x in lc else -1 for x in oc]
    if -1 in pos or pos != sorted(pos):
        out.append("a content stream of the original is missing or out of order")
    elif any((lab.xref_stream(x) or b"") != (po.parent.xref_stream(x) or b"") for x in oc):
        out.append("a content stream of the original was rewritten")
    lo = [(t, tuple(round(v, 1) for v in r)) for t, r in po.get_bboxlog()]
    ll = [(t, tuple(round(v, 1) for v in r)) for t, r in pl.get_bboxlog()]
    # the label's stream ends the page's CONTENT; a form field's or an annotation's appearance is painted after
    # the content (measured on 17 of 60 law PDFs with a widget) - so the original's log must come back whole
    # once ONE block of new items is taken out, wherever that block stands
    m = len(ll) - len(lo)
    i = next((k for k, (a, b) in enumerate(zip(lo, ll)) if a != b), len(lo))
    if m < 0 or ll[:i] != lo[:i] or ll[i + m:] != lo[i:]:
        out.append("the page no longer paints what the original painted, in its order")
    extra = ll[i:i + m] if m >= 0 else []
    if any(t != "fill-text" or not box.contains(_vis(fitz, pl, r)) for t, r in extra):
        out.append("something besides the label's text was painted (%s)" % sorted({t for t, _ in extra}))
    if rec and not extra:
        out.append("the label recorded for the page is not on it")
    so = sorted((t, tuple(round(v, 1) for v in b)) for t, b in _spans(fitz, po))
    sl = sorted((t, tuple(round(v, 1) for v in b)) for t, b in _spans(fitz, pl)
                if not (rec and box.contains(b) and t.strip() == rec[0].strip()))
    if so != sl:
        out.append("the page's text differs from the original's beyond the label")
    if len(po.get_links()) != len(pl.get_links()) or len(list(po.annots())) != len(list(pl.annots())):
        out.append("a link or an annotation was lost or added")
    pa, pb = _render(po), _render(pl)
    if rec:
        why = why_not_free(fitz, po, box, pa, _spans(fitz, po), _paint_boxes(fitz, po), _annot_boxes(fitz, po))
        if why:
            out.append("the label's spot was not free on the original page: " + why)
    keep = [_px(box, pb, pl, grow=1)] if rec else []
    outside, inside = _diff_outside(pa, pb, keep)
    if outside:
        out.append("the page looks different outside the label (%s)" % (
            "a render of another size" if outside < 0 else "%d pixels" % outside))
    elif rec and not inside:
        out.append("the label cannot be seen (it changed no pixel)")
    return out


def _hidden_under_bands(fitz, page):
    """K330's signature of a stamping pass: spans painted BEFORE an opaque white fill that spans the
    page's full width, touches its top or bottom edge and is thinner than BAND - and contains them."""
    W, H = page.rect.width, page.rect.height
    bands = []
    for dr in page.get_drawings():
        f = dr.get("fill")
        if f is None or dr.get("type") not in ("f", "fs") or not all(v > WHITE for v in f):
            continue
        if (dr.get("fill_opacity") if dr.get("fill_opacity") is not None else 1) <= 0.99:
            continue
        r = _vis(fitz, page, dr["rect"])
        if (r.x0 <= EDGE_TOL and r.x1 >= W - EDGE_TOL and (r.y0 <= EDGE_TOL or r.y1 >= H - EDGE_TOL)
                and r.height < BAND * H):
            bands.append((dr["seqno"], r))
    if not bands:
        return []
    out = []
    for sp in page.get_texttrace():
        t = _text(sp).strip()
        if t:
            b = _vis(fitz, page, sp["bbox"])
            if any(s > sp["seqno"] and r.contains(b) for s, r in bands):
                out.append(t)
    return out


def kind_of(text):
    if PAGE_RE.match(text):
        return "a page number"                           # K330c, panel: «Page 1 of 5» was called an old label
    if LABEL_RE.match(text):
        return "an old label"
    if URL_RE.search(text):
        return "a URL"
    if DATE_RE.search(text):
        return "a date"
    return "other text (a page title, a header)"


def audit_file(path):
    """One PDF -> {'kind': 'krokai'|'other'|'unread', ...findings}."""
    fitz = _fitz()
    try:
        doc = fitz.open(path)
    except Exception as exc:                             # noqa: BLE001 - named, never a traceback
        return {"kind": "unread", "why": "%s: %s" % (type(exc).__name__, str(exc)[:120])}
    try:
        # a krokai copy is re-proved AND read like any other file: its original may hide text already (K330c,
        # panel: a band-damaged original labelled by krokai read ✅)
        kind = "krokai" if _record(doc) else "other"
        problems = (verify(path) or []) if kind == "krokai" else []
        hidden, stacked, only = {}, {}, []
        for page in doc:
            h = _hidden_under_bands(fitz, page)
            if h:
                hidden[page.number + 1] = h
            spans = _spans(fitz, page)
            # per edge: one pass may label the top AND the bottom (measured: 109 of 203 files read «more than
            # once» when both edges were counted together - one pass each)
            # ... and a label drawn twice at one spot is one label (a page shown as two clipped halves of a
            # labelled original, K330's R4), a label outside the page box is on no page (an invisible one above
            # the top edge, H21)
            h = page.rect.height or 1.0
            seen = {(t, tuple(round(v) for v in b)) for t, b in edge_lines(fitz, page, spans) if LABEL_RE.match(t)}
            top = sum(1 for _, b in seen if b[3] <= h / 2)
            bottom = sum(1 for _, b in seen if b[3] > h / 2)
            if max(top, bottom) > 1:
                stacked[page.number + 1] = max(top, bottom)
            # the product's own notion of a page whose only text stands in its margin (readers, K096)
            g = readers._page_geometry(fitz, page, text=True)
            if g["edge"] and not g["body"]:
                only.append(page.number + 1)
        return {"kind": kind, "problems": problems, "pages": doc.page_count, "hidden": hidden, "stacked": stacked,
                "label_only": only}
    except Exception as exc:                             # noqa: BLE001 - one bad file is named, the audit goes on
        return {"kind": "unread", "why": "%s: %s" % (type(exc).__name__, str(exc)[:120])}
    finally:
        if not doc.is_closed:
            doc.close()


def _pdfs(paths):
    for p in paths:
        if os.path.isdir(p):
            for base, dirs, files in os.walk(p):
                dirs.sort()
                for f in sorted(files):
                    if f.lower().endswith(".pdf"):
                        yield os.path.join(base, f)
        else:
            yield p


def _ranges(nums):
    nums, out, i = sorted(nums), [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append(str(nums[i]) if i == j else "%d-%d" % (nums[i], nums[j]))
        i = j + 1
    return ", ".join(out)


def cmd_audit(paths, printer=print):
    red = unread = 0
    tally = {"files": 0, "hidden_files": 0, "hidden_spans": 0, "stacked": 0, "label_only": 0, "krokai": 0}
    kinds = {}
    for path in _pdfs(paths):
        tally["files"] += 1
        r = audit_file(path)
        name = os.path.basename(path)
        if r["kind"] == "unread":
            unread += 1
            printer("⚪ NOT READ %s - %s" % (name, r["why"]))
            continue
        lines = []
        if r["kind"] == "krokai":
            tally["krokai"] += 1
            if r["problems"]:
                lines.append("🔴 labelled by krokai, and CHANGED since - %s" % "; ".join(r["problems"][:4]))
            else:
                lines.append("✅ labelled by krokai - the original is intact and every page shows it unchanged but "
                             "for the label")
        if r["hidden"]:
            spans = [t for v in r["hidden"].values() for t in v]
            tally["hidden_files"] += 1
            tally["hidden_spans"] += len(spans)
            by = {}
            for t in spans:
                by[kind_of(t)] = by.get(kind_of(t), 0) + 1
                kinds[kind_of(t)] = kinds.get(kind_of(t), 0) + 1
            lines.append("🔴 %d text span(s) hidden under a white band at the page's top / bottom edge, page(s) %s "
                         "(%s) - the text layer still reads them, the page no longer shows them"
                         % (len(spans), _ranges(r["hidden"]), ", ".join("%s x%d" % kv for kv in sorted(by.items()))))
        if r["stacked"]:
            tally["stacked"] += 1
            lines.append("🔴 labelled more than once: page(s) %s carry up to %d exhibit labels at one edge"
                         % (_ranges(r["stacked"]), max(r["stacked"].values())))
        if r["label_only"]:
            tally["label_only"] += 1
            lines.append("🟡 the only text stands in the page margin (a label, a header) on %s - the page's own words "
                         "are a picture: krokai can check no quotation against it (print web pages to PDF; OCR a "
                         "scan with an OCR engine)"
                         % ("every page" if len(r["label_only"]) == r["pages"] else "page(s) " + _ranges(r["label_only"])))
        red += any(x.startswith("🔴") for x in lines)
        if len(lines) == 1 and lines[0].startswith("✅"):
            printer("%s: %s" % (name, lines[0]))
        elif lines:
            printer("%s:" % name)
            for x in lines:
                printer("   " + x)
    printer("")
    printer("audit: %d PDF(s) - hidden under edge bands: %d file(s), %d span(s)%s; labelled more than once: %d; "
            "only margin text: %d; krokai-labelled: %d; not read: %d"
            % (tally["files"], tally["hidden_files"], tally["hidden_spans"],
               (" (" + ", ".join("%s x%d" % kv for kv in sorted(kinds.items())) + ")") if kinds else "",
               tally["stacked"], tally["label_only"], tally["krokai"], unread))
    return 1 if red else (4 if unread else 0)


def _write_manifest(out_dir, entries):
    path = os.path.join(out_dir, MANIFEST)
    old = []
    if os.path.exists(path):
        try:
            old = json.load(io.open(path, encoding="utf-8"))
        except ValueError:
            old = []
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(old + entries, fh, ensure_ascii=False, indent=2)
    held.replace(tmp, path)                              # K107c: a held file waits, never a traceback
    return path


def read_map(path):
    """`file<TAB>label` rows; blank lines and # comments skipped; a relative file is read from the
    map's own folder."""
    rows, base = [], os.path.dirname(os.path.abspath(path))
    for i, line in enumerate(io.open(path, encoding="utf-8-sig"), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        f, sep, lab = line.rstrip("\r\n").partition("\t")
        if not sep or not lab.strip():
            raise LabelError("%s line %d: write «file<TAB>label text»" % (path, i))
        rows.append((f if os.path.isabs(f) else os.path.join(base, f), lab.strip()))
    return rows


def cmd_add(jobs, out_dir, where, first_only, over_existing, printer=print, on_done=None):
    """`on_done(entries)` (K388): called with the copies written, before the summary line - `cli` records them in the
    matter's evidence record (`evidence.record_labelled`); this module reads no matter."""
    _fitz()                                              # no engine: one line, exit 2 - before any file
    done, refused = [], 0
    for src, text in jobs:
        try:
            e = add(src, out_dir, text, where=where, first_only=first_only, over_existing=over_existing)
        except LabelError as exc:
            refused += 1
            printer("🔴 not labelled: %s - %s" % (src, exc))
            continue
        except Exception as exc:                         # noqa: BLE001 - K330c: one bad file never ends the batch
            refused += 1
            printer("🔴 not labelled: %s - the PDF engine failed on it (%s: %s); no copy kept"
                    % (src, type(exc).__name__, str(exc)[:160]))
            continue
        done.append(e)
        printer("✅ %s «%s» - page(s) %s of %d; the original is its first %d bytes (SHA-256 %s...), every page "
                "unchanged but for the label" % (e["output"], text, _ranges(e["labelled"]), e["pages"],
                                                 e["original"]["bytes"], e["original"]["sha256"][:12]))
        if e["skipped"]:
            printer("   🟡 not labelled - no free margin: page(s) %s" % _ranges(e["skipped"]))
        big = uploads.copy_line(e)                       # K394e (K339's «12 MB warning», K394b D5): the copy is uploaded
        if big:
            printer(big)
    if done:
        printer("manifest: %s" % _write_manifest(out_dir, done))
        if on_done is not None:
            on_done(done)
    printer("labelled %d of %d file(s)%s" % (len(done), len(jobs), "; %d refused" % refused if refused else ""))
    return 1 if refused else 0


SKILL_NAME = "krokai-exhibit-labels"


def skill_text():
    from ._datadir import data_file
    p = data_file("templates/skills/%s/SKILL.md" % SKILL_NAME)
    return io.open(p, encoding="utf-8").read() if os.path.isfile(p) else ""


def write_skills(root):
    """Install the skill where agents look for project skills: `.claude/skills/` (Claude Code) and
    `.agents/skills/` (Codex and the open Agent Skills layout). Both copies are krokai's own files
    under a krokai-named folder, rewritten from the installed package on every `init` - one home (the
    package), two places an agent reads it. Returns [(path, action)]."""
    body = skill_text()
    if not body:
        return []
    out = []
    for base in (".claude", ".agents"):
        p = os.path.join(root, base, "skills", SKILL_NAME, "SKILL.md")
        cur = io.open(p, encoding="utf-8").read() if os.path.exists(p) else None
        if cur == body:
            out.append((p, "unchanged"))
            continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        out.append((p, "refreshed" if cur is not None else "installed"))
    return out
