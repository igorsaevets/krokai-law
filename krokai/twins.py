# -*- coding: utf-8 -*-
"""The text of the client's documents as krokai reads it (K392): three lists, and a text copy of each document.

`krokai evidence text` walks every file under the exhibits folders (casefile.json «exhibits») and prints:
- PICTURES - an image file, a PDF with no text layer, the picture pages of a PDF (K096): words krokai cannot read;
- LATIN LOOK-ALIKES - a page whose text layer reads as another script's letters in Latin shapes
  (`readers.lookalike_pages`): what a Latin-only OCR engine makes of a Cyrillic page (K316d3);
- NEEDS A TRANSLATION - an original in a non-Latin script, or read as look-alikes, with no translation of it in the
  evidence record (8 C.F.R. § 103.2(b)(3));
and the state of the TEXT COPIES, which `--build` writes: `.krokai/twins/<the file's path>.md`, the document's own text
layer under a header that names the original's sha256 and the copy's. Each list says what it saw and who looks next -
never that a document is bad. Exit: 0 once it ran, 1 when a copy reads red, 3 when a file could not be read.

🔴 THE COPY IS KROKAI'S - NEVER EVIDENCE, NEVER A SOURCE (K389c2, the decision on Rule 5). The owner asked (2026-12-15)
for each client document's text in Markdown, in a layer nobody edits; Rule 5 forbids a loose .txt / .md beside an
exhibit, because a model's transcription then becomes «the source» (K316c4, measured: a translation read 2025 where the
handwritten original reads 2026). So the copy is made only from the document's own text layer - OCR goes INTO the PDF,
by an engine a person runs - never by a language model; it lives in krokai's own folder, never in an exhibits folder
(it would count as an exhibit) or beside a file (a search would meet it first); it names the original's sha256 and its
own, so a changed original or an edited copy reads red; it is rebuilt by command; and it is never a citation target: a
quotation is checked against the exhibit, a fact [F-xxx] is sliced from the exhibit's own layer. The decision's words
«in krokai's cache, as `sidecar` keeps law text» were half right: `sidecar` writes its copy BESIDE the law PDF, and the
text cache (casefile «cache_dir», TEMP by default) is emptied by the system - so the copies live in `.krokai/twins/`,
beside the evidence record, inside the matter, each one stamped as krokai's output (`sentinel.SENTINEL`).

A language krokai does not tell: a document in Spanish, French or another Latin-script language is on no list - its
words are Latin. A person reads its language (the list's last line says so).
"""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import re

from . import evidence as E
from . import readers as R
from .held import replace as _replace
from .normalize import strip_invisibles
from .sentinel import SENTINEL, SENTINEL_HEAD

__all__ = ["TWINS", "SCHEMA", "report", "build", "run", "twin_path"]

TWINS = os.path.join(".krokai", "twins")
SCHEMA = "krokai-evidence-text/1"
SUFFIX = ".md"
from .translations import TRANSLATION_RULE   # noqa: E402 - K378c (K378b V4): the rule's own words, one home


def _certified_state(how, tr, root, cfg):
    """🔴 K378c (D9): an original whose translations all carry a certificate - (state, what) when none of them reads
    clean (the certificate's bytes as recorded, both statements found in its words, no machine-translation marker), else
    (None, None). One list with the others, never a new block."""
    from . import translations as T
    bits = []
    for t in tr:
        got = T.reading(t, root, getattr(cfg, "cache", None))
        fl = T.flags(dict(got, certificate=t.get("certificate")))
        if not fl:
            return None, None
        words = {"certificate_changed": "its certificate %s CHANGED since recorded" % t["certificate"],
                 "certificate_gone": "its certificate %s is GONE" % t["certificate"],
                 "accuracy_not_found": "a statement not found - «%s»" % T.ACCURACY,
                 "competence_not_found": "a statement not found - «%s»" % T.COMPETENCE,
                 "not_read": "certificate not read", "marker": "a machine-translation marker"}
        bits.append("its translation %s: %s" % (t["path"], ", ".join(words.get(f, f) for f in fl)))
    state = ("certificate not as recorded" if any("CHANGED" in b or "GONE" in b for b in bits) else
             "a statement not found" if any("statement not found" in b for b in bits) else
             "certificate not read" if any("not read" in b for b in bits) else "a machine-translation marker")
    return state, "%s; %s - a person reads the certificate (`krokai evidence` names it)" % (how, "; ".join(bits))
WHO_PICTURE = ("a person reads these words on the image; if they matter, OCR goes INTO the PDF, by an OCR engine a "
               "person runs in every language the page shows - never a language model")
WHO_LOOKALIKE = ("a person compares the page image with its text; if the page is in another script, the OCR is run again "
                 "in the page's language (Tesseract `-l rus+eng`, ABBYY FineReader) - never a language model")
LATIN_NOTE = ("krokai tells a non-Latin script only: a document in Spanish, French or another Latin-script language is "
              "on no list here - a person reads its language")
HEAD = ("---\nderived: true\ntool: krokai evidence text\nsource: {src}\nsource_sha256: {sha}\ntext_sha256: {tsha}\n"
        "made: {when}\nextractor: {extractor}\n---\n\n"
        "<!-- " + SENTINEL + " : the text layer of {name}, copied by `krokai evidence text --build`. NOT evidence and "
        "NOT a source: quote and cite the document itself. -->\n\n"
        "> THE TEXT LAYER OF `{src}` - a copy for search, NOT the document. Quote and cite the document; a fact [F-xxx] "
        "is sliced from its own layer. Pictures, seals and handwriting exist only there.{warn}\n\n---\n\n")
_FIELD = re.compile(r"^(source|source_sha256|text_sha256):[ \t]*(.*)$", re.M)
_TEXT_EXT = (".pdf",) + R.WORD_XML_EXT


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def twin_path(root, rel):
    """Where the copy of the evidence file `rel` (relative to the matter, «/» between folders) lives."""
    return os.path.join(root, TWINS, *(rel.split("/"))) + SUFFIX


def _sha_text(text):
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def _read_twin(p):
    """(fields, body) of a copy on disk; fields {} when its header is not krokai's."""
    with io.open(p, encoding="utf-8", errors="surrogateescape", newline="") as fh:
        whole = fh.read()
    if SENTINEL not in whole[:SENTINEL_HEAD] or "\n---\n\n" not in whole:
        return {}, whole
    head = whole.split("\n---\n\n", 1)[0]
    fields = dict(_FIELD.findall(head))
    body = whole.split("\n\n---\n\n", 1)[1] if "\n\n---\n\n" in whole else ""
    return fields, body


def _text(p, cache):
    """(text, why-not): the document's own text as krokai's readers give it."""
    kind, why = R.text_kind(p)
    if kind:
        return None, why
    try:
        return R.read_any(p, cache, strict=True) or "", ""
    except Exception as exc:                                          # noqa: BLE001 - named, never a crash
        return None, "could not be read (%s)" % R.unread_reason(exc)


def report(cfg):
    """The three lists and the copies' state - a dict (`SCHEMA`)."""
    root = cfg.root
    dirs = [cfg.abs(d) for d in cfg["exhibits"]]
    files = E.list_files(dirs, tuple(cfg.get("skip_dirs") or ()))
    events, _bad = E.read(root)
    live = E.fold(events, root)[0] if events is not None else {}
    trans = {}
    for e in live.values():
        if e["event"] == "derive" and e.get("kind") == "translation":
            trans.setdefault(e.get("of"), []).append(e)
    out = {"schema": SCHEMA, "files": len(files), "exhibit_dirs": [E.rel(d, root) for d in dirs],
           "twins_dir": TWINS.replace(os.sep, "/"), "pictures": [], "lookalike": [], "translation": [], "unread": [],
           "twins": {"current": [], "missing": [], "red": [], "orphans": [], "none": []}}
    expected = set()
    for p in files:
        r = E.rel(p, root)
        k = os.path.normcase(os.path.abspath(p))
        e = live.get(k)
        kind, why = R.text_kind(p)
        if kind == R.IMAGE:
            out["pictures"].append({"path": r, "what": "an image file - all of it is a picture"})
            continue
        if kind:
            out["unread"].append({"path": r, "why": why})
            continue
        text, why = _text(p, cfg.cache)
        if text is None:
            out["unread"].append({"path": r, "why": why})
            continue
        dead, look = False, None
        if p.lower().endswith(".pdf"):
            dead, dwhy = R.pdf_text_verdict(p, cfg.cache)
            if dead:
                out["pictures"].append({"path": r, "what": "no text layer: %s" % dwhy})
            else:
                pics = R.picture_pages(p, cfg.cache)
                if pics and pics.get("flagged"):
                    out["pictures"].append({"path": r, "what": "picture pages - %s: %s" % (
                        R.picture_pages_cell(pics), pics["flagged"][0][1])})
                look = R.lookalike_pages(p, cfg.cache)
                if look and look.get("flagged"):
                    out["lookalike"].append({"path": r, "pages": [x[0] for x in look["flagged"]],
                                             "what": "%s - %s" % (R.picture_pages_cell(look), look["flagged"][0][1])})
        elif text:
            st = R.lookalike_stats(text)
            if st["flagged"]:
                look = {"flagged": [[0, R.lookalike_why(st)]]}
                out["lookalike"].append({"path": r, "pages": [], "what": "its text - %s" % R.lookalike_why(st)})
        derived = e is not None and e["event"] == "derive"
        if not derived and (R.non_latin(text) or (look and look.get("flagged"))):
            how = ("its letters are mostly not Latin" if R.non_latin(text) else
                   "its text layer reads as look-alikes - the page is probably in another script")
            if e is None:
                state, what = "not taken in", "%s; not in the evidence record - `krokai evidence add` first" % how
            else:
                tr = trans.get(e["sha256"]) or []
                if not tr:
                    state, what = "no translation", (
                        "%s; no translation of it in the record: `krokai evidence derive <the translation> --from %s "
                        "--kind translation --language <xx> --certificate <its certificate> --apply`" % (how, r))
                elif not [t for t in tr if t.get("certificate")]:
                    state, what = "no certificate", "%s; its translation %s is recorded with no certificate file" % (
                        how, ", ".join(t["path"] for t in tr))
                else:
                    state, what = _certified_state(how, [t for t in tr if t.get("certificate")], root, cfg)
            if state:
                out["translation"].append({"path": r, "state": state, "what": what})
        if dead or not p.lower().endswith(_TEXT_EXT) or not text.strip():
            out["twins"]["none"].append(r)
            continue
        tp = twin_path(root, r)
        expected.add(os.path.normcase(os.path.abspath(tp)))
        if not os.path.isfile(tp):
            out["twins"]["missing"].append(r)
            continue
        try:
            fields, body = _read_twin(tp)
        except OSError as exc:
            out["twins"]["red"].append({"path": r, "why": "its copy cannot be read (%s)" % type(exc).__name__})
            continue
        st = os.stat(p)
        sha = (e["sha256"] if e is not None and e.get("size") == st.st_size and e.get("mtime_ns") == st.st_mtime_ns
               else E.sha256_file(p))                     # the record's bytes when size and time agree, as `check` does
        if not fields.get("source_sha256"):
            out["twins"]["red"].append({"path": r, "why": "its copy has no krokai header - something else wrote it"})
        elif fields["source_sha256"] != sha:
            out["twins"]["red"].append({"path": r, "why": "its copy was made from other bytes (sha256 %s…, the file "
                                        "now %s…): the document changed since" % (fields["source_sha256"][:12],
                                                                                  sha[:12])})
        elif fields.get("text_sha256") != _sha_text(body):
            out["twins"]["red"].append({"path": r, "why": "its copy was edited after krokai wrote it - its text is not "
                                                          "the text krokai copied"})
        else:
            out["twins"]["current"].append(r)
    tdir = os.path.join(root, TWINS)
    if os.path.isdir(tdir):
        for dp, dns, fns in os.walk(tdir):
            dns.sort()
            for fn in sorted(fns):
                tp = os.path.join(dp, fn)
                if os.path.normcase(os.path.abspath(tp)) not in expected:
                    out["twins"]["orphans"].append(E.rel(tp, root))
    return out


def _write_twin(root, r, p, sha, text, look):
    body = strip_invisibles(text)                        # searched text: a soft hyphen hides a word (sidecar's rule)
    warn = ""
    if look and look.get("flagged"):
        warn = ("\n>\n> 🔴 LATIN LOOK-ALIKES on %s: this text is what a Latin-only OCR engine read - not the page's "
                "words. Do not search or quote it; the OCR is run again in the page's language." % (
                    R.picture_pages_cell(look) if look.get("pages") else "its text"))
    head = HEAD.format(src=r, sha=sha, tsha=_sha_text(body), when=_now(), extractor=R.EXTRACTOR_VERSION,
                       name=os.path.basename(p), warn=warn)
    tp = twin_path(root, r)
    os.makedirs(os.path.dirname(tp), exist_ok=True)
    tmp = tp + ".krokai-tmp"
    with io.open(tmp, "w", encoding="utf-8", errors="surrogatepass", newline="\n") as fh:
        fh.write(head + body)
    _replace(tmp, tp)


def build(cfg, printer=print):
    """Write the copies `report` lists as missing or red, and remove the orphans (krokai's own files, in its own folder).
    Returns (written, removed)."""
    root = cfg.root
    rep = report(cfg)
    redo = list(rep["twins"]["missing"]) + [x["path"] for x in rep["twins"]["red"]]
    written = 0
    for r in redo:
        p = E.absp(r, root)
        text, _why = _text(p, cfg.cache)
        if not text:
            continue
        look = R.lookalike_pages(p, cfg.cache) if p.lower().endswith(".pdf") else None
        _write_twin(root, r, p, E.sha256_file(p), text, look)
        written += 1
    removed = 0
    for r in rep["twins"]["orphans"]:
        p = E.absp(r, root)
        if os.path.isfile(p) and os.path.normcase(os.path.abspath(p)).startswith(
                os.path.normcase(os.path.abspath(os.path.join(root, TWINS))) + os.sep):
            os.remove(p)
            removed += 1
    printer("text copies: %d written, %d removed (their document is gone from the exhibits folders) - in %s"
            % (written, removed, rep["twins_dir"]))
    return written, removed


def _lines(rep):
    out = []
    n = rep["files"]
    tw = rep["twins"]
    red = len(tw["red"])
    out.append("krokai evidence text - %d file(s) under %s: %d picture, %d look-alike, %d to translate, %d not read; "
               "text copies %d current, %d missing, %d RED (K392)" % (
                   n, ", ".join(rep["exhibit_dirs"]) or "no exhibits folder", len(rep["pictures"]),
                   len(rep["lookalike"]), len(rep["translation"]), len(rep["unread"]), len(tw["current"]),
                   len(tw["missing"]), red))
    if rep["pictures"]:
        out.append("")
        out.append("PICTURES - words krokai cannot read; %s:" % WHO_PICTURE)
        out += ["  %s - %s" % (x["path"], x["what"]) for x in rep["pictures"]]
    if rep["lookalike"]:
        out.append("")
        out.append("LATIN LOOK-ALIKES - a text layer that reads as another script's letters in Latin shapes (what a "
                   "Latin-only OCR engine makes of a Cyrillic page); %s:" % WHO_LOOKALIKE)
        out += ["  %s - %s" % (x["path"], x["what"]) for x in rep["lookalike"]]
    if rep["translation"]:
        out.append("")
        out.append("NEEDS A TRANSLATION - %s; who translates and certifies is the team's call:" % TRANSLATION_RULE)
        out += ["  %s - %s" % (x["path"], x["what"]) for x in rep["translation"]]
    out.append("  (%s)" % LATIN_NOTE)
    if rep["unread"]:
        out.append("")
        out.append("NOT READ - krokai read no text in these, so they are on no list above; a person looks at them:")
        out += ["  %s - %s" % (x["path"], x["why"]) for x in rep["unread"]]
    out.append("")
    out.append("TEXT COPIES in %s - krokai's own: never evidence, never a source; quote and cite the document:"
               % rep["twins_dir"])
    out += ["  RED %s - %s" % (x["path"], x["why"]) for x in tw["red"]]
    if tw["missing"]:
        out.append("  %d document(s) with no copy yet: `krokai evidence text --build` writes them" % len(tw["missing"]))
    if tw["orphans"]:
        out.append("  %d copy(ies) whose document is gone from the exhibits folders: `--build` removes them" %
                   len(tw["orphans"]))
    if not (tw["red"] or tw["missing"] or tw["orphans"]):
        out.append("  %d current" % len(tw["current"]))
    if rep["pictures"] or rep["lookalike"] or rep["translation"] or red:
        out.append("")
    if rep["pictures"] or rep["lookalike"] or rep["translation"]:
        out.append("To do: the lists above are for a person - each line says who looks next; krokai judged no document.")
    if red:
        out.append("To do: %d text copy(ies) read red - `krokai evidence text --build` writes them again from the "
                   "documents as they are now." % red)
    return out


def run(cfg, build_copies=False, as_json=False, printer=print):
    """`krokai evidence text [--build] [--json]`."""
    if build_copies:
        build(cfg, printer=(lambda *a: None) if as_json else printer)
    rep = report(cfg)
    if as_json:
        printer(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        for ln in _lines(rep):
            printer(ln)
    if rep["twins"]["red"]:
        return 1
    if rep["unread"] and any("could not be read" in x["why"] for x in rep["unread"]):
        return 3
    return 0
