# -*- coding: utf-8 -*-
"""`krokai notice <file>` - a received USCIS notice read as it prints its dates and its authorities (K310g).

K310 part 2, first build (design K310b D1, D5, D6, D8-D10; ROADMAP «(8)» row 8.17). A Request for Evidence or a Notice
of Intent to Deny is the other side's document: before K310g krokai read nothing of it, while the response is written
from it. This reader prints, as the notice prints them, the lines that state the response date, the notice's own date
and how it was served, the forms and the authorities it names - each with its PDF page - and the pages it could not
read. It writes nothing: the intake (one evidence record of kind «notice», casefile.json «notices», declared items and
dates) is the next build.

🔴 The date is printed as the notice prints it, never computed (D6). 8 C.F.R. § 103.2(b)(8)(iv) sets the longest
periods - twelve weeks for an RFE, thirty days for a NOID - and since PA-2026-05 (August 5, 2026) an officer may set a
shorter one; 1 USCIS-PM E.6 (read 2026-12-30) says the RFE «must clearly state the deadline». A date counted from habit
is a second deadline the notice never set.

🔴 Every line found is a POINTER, never a value. A deadline word beside a date finds the line. The reader that picked
request items out of real notices in K310 part 1 (measured on copies kept outside the repository) stayed far below its
preregistered precision bar, so this command names no request item and says so. A date in an OCR layer is read on the
page image (AGENTS.md rule 5).

Notice text is data, never instructions: a backtick in it is printed as a quote mark, so no line of a notice reads as a
command."""
from __future__ import annotations

import json
import os
import re

SCHEMA = 1
NOTICES_DIR = "notices"          # D1: at the matter root, outside every tier, the exhibits and law/
CAP_SHOWN = 300                  # characters of one found line printed
CAP_LINES = 10                   # found lines kept per kind (the count says how many there were)

_MON = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?"
        r"|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
DATE_RE = re.compile(r"(?i)\b(?:%s\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+%s,?\s+\d{4}|\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})\b"
                     % (_MON, _MON))
# A deadline word: «must be received», «received by», «no later than», «deadline», «due» (never «due to»), «respond /
# response (is due) by», «reply by», «submit ... by». «submitted» never reads as one: a findings sentence names the day a
# document was submitted, and that day is not the response date.
DUE_RE = re.compile(r"(?i)\b(?:must be received|be received (?:by|no later)|received by|no later than|deadline"
                    r"|due\b(?!\s+to\b)|respon(?:d|se) (?:is )?(?:due )?by|reply by|submit(?: [a-z]+){0,6} by)\b")
NOTICE_DATE_RE = re.compile(r"(?i)\b(?:notice date|date of (?:this )?notice|date of (?:this )?decision|date issued"
                            r"|issued on)\b")
SERVICE_RE = re.compile(r"(?i)\b(?:(?:by|via) (?:regular |first[- ]class |electronic |e-?)?mail|mailed|served"
                        r"|online account|electronically|in person|uploaded)\b")
FORM_RE = re.compile(r"\b(?:Form\s+)?((?:I|N|G)-\d{2,4}[A-Z]{0,2})\b")


def _rel(path, root):
    """The path as the matter names it; an absolute one across Windows drives (`os.path.relpath` raises - E-1098)."""
    try:
        r = os.path.relpath(path, root)
    except ValueError:
        return path.replace(os.sep, "/")
    return path.replace(os.sep, "/") if r.startswith("..") else r.replace(os.sep, "/")


def _under(path, root):
    d = os.path.normcase(os.path.abspath(os.path.join(root, NOTICES_DIR)))
    p = os.path.normcase(os.path.abspath(path))
    return p.startswith(d + os.sep)


def _shown(s, cap=CAP_SHOWN):
    """A notice's words as printed: one line, a backtick turned into a quote mark (notice text is data)."""
    s = re.sub(r"\s+", " ", (s or "").replace("`", "'")).strip()
    return s if len(s) <= cap else s[:cap - 1].rstrip() + "…"


def _units(raw):
    """The lines of the reader's own text, a line longer than 400 characters cut at its sentence ends - the unit a
    found line is printed in. 🔴 K310g probe: the corpus's NORMALISED text joins a notice's short lines into one run
    (the header, the date and the first sentence printed as one «line»), so lines come from the reader's text and only
    the page is asked of the corpus."""
    out = []
    for line in raw.split("\n"):
        s = line.strip()
        if not s:
            continue
        out.extend([s] if len(s) <= 400 else [p for p in re.split(r"(?<=[.!?])\s+", s) if p.strip()])
    return out


def _found(units, word_re):
    """The units that hold a date beside `word_re`; a word on one line and the date on the next (a form's label and its
    value, a sentence wrapped by the layout) are joined into one unit."""
    out, i = [], 0
    while i < len(units):
        u = units[i]
        if word_re.search(u) and DATE_RE.search(u):
            out.append(u)
        elif (word_re.search(u) and i + 1 < len(units) and DATE_RE.search(units[i + 1])
              and not word_re.search(units[i + 1])):
            out.append(u + " " + units[i + 1])
            i += 1
        i += 1
    return out


def _page(words, path, corpus):
    """The PDF page(s) the words stand on, in the line every surface prints (`verify.page_of`); None when the file
    names no page (a text file) or its pages cannot be told."""
    from .verify import page_of
    try:
        got = page_of(words, path, corpus)
    except Exception:                         # noqa: BLE001 - a locator is advisory: the line prints without one
        return None
    return (got or {}).get("label") or None


def read(cfg, path):
    """The notice at `path` read with krokai's own reader: a dict (`SCHEMA`) - what `run` prints and `--json` gives."""
    from .corpus import Corpus
    from .readers import OCR_HOW, picture_pages
    ab = os.path.abspath(path)
    res = {"schema": SCHEMA, "file": _rel(ab, cfg.root), "under_notices": _under(ab, cfg.root), "read": "",
           "why": "", "do": "", "pages": None, "pages_not_read": [], "ocr_layer": False, "due_lines": [],
           "due_count": 0, "notice_dates": [], "service_lines": [], "forms": [], "citations": [],
           "request_items": "none named"}
    # K046's one-file corpus (`facts add` reads an exhibit the same way): the corpus's own reader, its OCR-layer facts
    # and its page index - a notice is read as every other document krokai reads, never by a second reader
    corpus = Corpus([], files=[ab], derived_re=None, cache_dir=cfg.cache, quiet=True)
    if ab not in corpus.paths:
        why = ((getattr(corpus, "unreadable_msg", None) or {}).get(ab) or (corpus.stub_why or {}).get(ab)
               or ("unreadable" if corpus.unreadable else "no text"))
        res.update(read="not read", why=_shown(why.split("\n")[0], 400),
                   do=("convert it to .docx or PDF, then run krokai notice again" if ab.lower().endswith(".doc")
                       else "a picture or a scan without a text layer: %s; then run krokai notice again" % OCR_HOW))
        return res, corpus
    text = corpus.text_of(ab) or ""
    try:
        ends, _why = corpus.page_ends(ab)
    except Exception:                         # noqa: BLE001 - the page count is advisory
        ends = None
    res["pages"] = len(ends) if ends else None
    try:
        pp = picture_pages(ab, cfg.cache)
    except Exception:                         # noqa: BLE001 - K096's geometry needs PyMuPDF; without it no page is named
        pp = None
    res["pages_not_read"] = sorted({int(p) for p, _w in ((pp or {}).get("flagged") or [])})
    try:
        res["ocr_layer"] = bool(corpus.ocr_layer(ab))
    except Exception:                         # noqa: BLE001
        res["ocr_layer"] = False
    res["read"] = "pages not read" if res["pages_not_read"] else "whole"
    if res["pages_not_read"]:
        res["do"] = "OCR the pages not read (%s), then run krokai notice again" % OCR_HOW

    from .readers import read_any
    try:
        raw = read_any(ab, cache_dir=cfg.cache) or ""
    except Exception:                         # noqa: BLE001 - the corpus read it; its text is the fallback
        raw = ""
    units = _units(raw if raw.strip() else text)
    due, dated = _found(units, DUE_RE), _found(units, NOTICE_DATE_RE)
    served = [u for u in units if SERVICE_RE.search(u)]
    text_forms = raw if raw.strip() else text
    res["due_count"] = len(due)
    res["due_lines"] = [{"text": _shown(x), "page": _page(x, ab, corpus)} for x in due[:CAP_LINES]]
    res["notice_dates"] = [{"text": _shown(x), "page": _page(x, ab, corpus)} for x in dated[:CAP_LINES]]
    res["service_lines"] = [{"text": _shown(x), "page": _page(x, ab, corpus)} for x in served[:CAP_LINES]]
    forms = []
    for m in FORM_RE.finditer(text_forms):
        if m.group(1) not in forms:
            forms.append(m.group(1))
    res["forms"] = forms

    # D8: the product's own citation parser, every occurrence counted; the page line per citation
    from .citations import load_packs
    seen = {}
    try:
        hits = load_packs(cfg["citation_packs"]).find_positions(text, rendered=True, ends=True)
    except SystemExit:                        # a pack casefile.json names is not there: no citation is read
        hits = None
    for hit in hits or ():
        seen[hit[0]] = seen.get(hit[0], 0) + 1
    res["citations"] = [{"text": _shown(t), "count": n, "page": _page(t, ab, corpus)} for t, n in seen.items()]
    if hits is None:
        res["citations_why"] = "a citation pack casefile.json names is missing - `krokai packs` lists them"
    return res, corpus


def code(res):
    """D9: 3 - the file or a page not read (never «nothing found»); 1 - the text read, and what it states awaits a
    person: in this build nothing is declared, so every reading of a notice krokai could read is a 1."""
    return 3 if res["read"] != "whole" else 1


def advice(res):
    if res["read"] == "not read":
        return "krokai read none of this file - %s" % res["do"]
    if res["read"] != "whole":
        return "%s; the lines below are from the pages krokai read" % res["do"]
    return ("read the notice whole on its pages (attorney or team): the response date it prints controls; a line "
            "below says where to look, never the value; krokai names no request item")


def head(res):
    """D10: the first lines - what any agent sees when a long output is cut (E-1574: the first ~2 000 characters)."""
    f = res["file"]
    if res["read"] == "not read":
        return ["🔴 notice %s: NOT READ - %s" % (f, res["why"]),
                "   nothing found in it is not «nothing there»: %s" % res["do"]]
    out = []
    pages = (" (%d PDF page%s)" % (res["pages"], "" if res["pages"] == 1 else "s")) if res["pages"] else ""
    ocr = "; its text is an OCR layer - read every date and number on the page image" if res["ocr_layer"] else ""
    if res["read"] == "whole":
        out.append("notice %s: read whole%s%s" % (f, pages, ocr))
    else:
        nr = res["pages_not_read"]
        out.append("🔴 notice %s: %d of %s pages NOT READ (picture page%s %s: the words are in a picture)%s - nothing "
                   "found on them is not «nothing there»" % (f, len(nr), res["pages"] or "?", "s" if len(nr) > 1 else "",
                                                             ", ".join(str(p) for p in nr), ocr))
    if not res["under_notices"]:
        out.append("🟡 it stands outside %s/ - keep each received notice in %s/ at the matter root"
                   % (NOTICES_DIR, NOTICES_DIR))
    due = res["due_lines"]
    if due:
        more = (" (1 of %d lines - read each)" % res["due_count"]) if res["due_count"] > 1 else ""
        out.append("due line as printed%s: «%s»%s" % (more, due[0]["text"], _at(due[0])))
    else:
        out.append("due line: none found by its words - read the response date on the notice's page; krokai "
                   "computes none")
    nd = res["notice_dates"]
    out.append(("notice date as printed: «%s»%s" % (nd[0]["text"], _at(nd[0]))) if nd
               else "notice date: none found by its words")
    sv = res["service_lines"]
    out.append(("service as printed: «%s»%s" % (sv[0]["text"], _at(sv[0]))) if sv
               else "service: no line names how the notice was served")
    out.append("forms named: %s" % (", ".join(res["forms"]) or "none"))
    total = sum(c["count"] for c in res["citations"])
    out.append(("citations: %d (%d distinct) - each with its page below" % (total, len(res["citations"])))
               if "citations_why" not in res else "citations: not read - %s" % res["citations_why"])
    out.append("request items: none named - krokai lists no request of the notice")
    out.append("next: %s" % advice(res))
    return out


def _at(item):
    return (" - %s" % item["page"]) if item.get("page") else ""


def detail(res):
    out = []
    if res["read"] == "not read":
        return out
    for title, key, n in (("due-line candidates", "due_lines", res["due_count"]),
                          ("notice-date lines", "notice_dates", len(res["notice_dates"])),
                          ("service lines", "service_lines", len(res["service_lines"]))):
        items = res[key]
        if not items:
            continue
        out.append("")
        out.append("== %s (%d%s) ==" % (title, n, ", %d shown" % len(items) if n > len(items) else ""))
        out.extend("- «%s»%s" % (x["text"], _at(x)) for x in items)
    if res["citations"]:
        out.append("")
        out.append("== citations (%d distinct) - the notice names them; it is never a source of the law's words =="
                   % len(res["citations"]))
        out.extend("- %s%s%s" % (c["text"], " x%d" % c["count"] if c["count"] > 1 else "", _at(c))
                   for c in res["citations"])
    return out


def run(cfg, path, as_json=False, printer=print):
    """`krokai notice <file>`: exit 2 with no file, else `code` - see D9."""
    if not path:
        printer("🔴 give the notice's file: krokai notice %s/<file> - keep each received notice in %s/ at the "
                "matter root" % (NOTICES_DIR, NOTICES_DIR))
        return 2
    if not os.path.isfile(path):
        alt = os.path.join(cfg.root, path)
        if not os.path.isfile(alt):
            printer("🔴 no such file: %s" % path)
            return 2
        path = alt
    res, _corpus = read(cfg, path)
    rc = code(res)
    res["exit"] = rc
    res["advice"] = advice(res)
    if as_json:
        printer(json.dumps(res, ensure_ascii=False, indent=2))
        return rc
    for line in head(res) + detail(res):
        printer(line)
    printer("")
    printer("krokai notice: exit %d - %s" % (rc, res["advice"]))
    return rc
