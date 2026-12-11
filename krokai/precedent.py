# -*- coding: utf-8 -*-
"""fetch-precedent: download a court decision AND prove the download is the one you meant.

WHAT THIS ANSWERS
-----------------
An assistant asked to save the ``Matter of Smith`` decision saves ``another Smith`` from the same
reporter volume - same name, different party, different subject, different court. Every step of
the pipeline said VERIFIED, because the pipeline was answering the wrong question. Measured in
the sister project (AOS 2026, R79 study §5): the downloaded precedent was a case with the same
family name and a different disposition. Nothing in the URL, the anchor text or the file name
carried enough to distinguish them.

The fix is not to trust any of those, it is to READ THE DOWNLOADED TEXT and require three
distinctive tokens to appear in it BEFORE the file is kept:

* ``--party``    the applicant or petitioner's name as the decision's own caption prints it - a
                 distinctive fragment of a longer name beats a bare surname, which collides between
                 cases; never the citation: a decision prints its caption and its citation apart,
                 and I&N Dec. volumes 8-22 print no citation of their own at all (K100)
* ``--subject``  the legal issue ("adjustment of status", "removal proceedings", "hardship
                 waiver") - a word the opinion body itself uses
* ``--court``    the deciding body as the decision prints it ("Decided by Board" - the line I&N
                 Dec. volumes 8-22 name it in -, "BIA" in a later volume's «Cite as» line, "AAO",
                 "Ninth Circuit", "Supreme Court")

If any of the three is missing from the extracted body, the download is deleted from the inbox
and the command exits non-zero with the list of missing criteria. Nothing is kept unless every
criterion is satisfied. There is no ``--force`` flag: a file that lands in your sources becomes a
primary source, and forcing a wrong one in is the failure this module exists to catch.

🔴 K232 (2026-12-09): A VERIFIED DECISION IS FILED INTO THE MATTER'S SOURCES
-----------------------------------------------------------------------------
Until K232 it went into ``<matter>/precedents/``, a folder no matter's «sources» named: K230's demo
verified and saved Matter of Dhanasar, and the next ``check`` read one file and called the decision
«not in your sources» (a fresh matter with nothing else: «The corpus is EMPTY»). It now goes into
the first «sources» folder (``law/`` on every ``init`` matter - the folder ``init`` tells you to put
decisions in, and the one ``intake`` files into), with its row in the library index (a law file
without one is «unindexed», and ``close`` stays red). A file with the same bytes already there is
not copied again. A decision an older version left in ``precedents/`` is named by ``check`` with
the command that files it (``saved_outside``).

🔴 CASE-INSENSITIVE, WHITESPACE-COLLAPSED, MATCH IN THE FIRST 200 KB
--------------------------------------------------------------------
* CI so ``BIA`` and ``bia`` and ``Bia`` all match. Legal PDFs vary.
* Whitespace collapsed so a line break between two words of the party name does not defeat the
  match. The check is *is this string present*, not *is this string a token*.
* Only the first 200 KB of extracted text are searched. A precedent's caption, court and issue
  live in the head of the document; a match past 200 KB has a much higher rate of coincidence
  (a footnote citing another case, a later case citing this one). Measured in the sister
  project: two false positives out of the six precedents in the R32 delivery both matched on
  footnote citations 30 pages in. 200 KB is roughly 40 typed pages.

🔴 THE FILE IS DELETED FROM THE INBOX ON FAILURE
-------------------------------------------------
A wrong-file precedent sitting in the inbox becomes an ``intake`` candidate at the next round,
and a wrong file in ``intake`` is a wrong file in the library. The correct state after a failed
verification is *nothing on disk*: the caller sees the failure, decides whether to widen the
criteria or try a different URL, and re-runs. Not deleting would preserve a wrong file for a
"you can look at it manually" that never happens.

🔴 A SUCCESSFUL SAVE WRITES ``verified_criteria`` INTO THE META
----------------------------------------------------------------
So a later reader can see what the file was checked against - and so the tests that assert this
mechanism has run can look at a file, not a log line. Same discipline as ``model_in_path:
False``: the record lives beside the file, not in a docstring.
"""
from __future__ import annotations

import io
import json
import os
import re
import time

from . import held

__all__ = ["fetch_precedent", "verify_criteria", "SEARCH_HEAD_BYTES", "saved_outside", "print_saved_outside"]

# The head of the extracted text that carries the caption, court and issue. See docstring.
SEARCH_HEAD_BYTES = 200_000


def _normalise_for_search(text):
    """Lower-case, whitespace-collapsed, read as `quote` reads a page. Case matters nowhere in a
    legal caption, and line wrapping is a rendering choice this check must not be sensitive to.

    K100: typography too (`normalize.normalise` - curly quotes and apostrophes, dashes, no-break
    spaces, a line-break hyphen). A company's name printed with a curly apostrophe in an EOIR PDF
    and typed with a straight one from the list was «not the precedent you asked for»."""
    if not text:
        return ""
    from .normalize import normalise
    return re.sub(r"\s+", " ", normalise(text).lower())


# 🔴 K100: A REFUSAL SAYS WHAT THE TEXT PRINTS INSTEAD - «NOT THE PRECEDENT» ONLY WHEN NOTHING EXPLAINS IT.
#
# A 1970 BIA decision fetched from justice.gov was refused «THIS IS NOT THE PRECEDENT YOU ASKED FOR - 1
# criterion missing: --court» and the cause was taken for a scan. A census of EOIR's own PDFs through this
# command (2026-12-05; volumes 8-30, the old ones first) found no scan - every file carried text, typeset or
# an OCR layer - and found what does send a user off to look for another file:
# * «BIA», the court as a citation names it, stands in a decision of I&N Dec. volumes 8-22 only inside
#   OTHER decisions' citations «(BIA 1975)» or inside a word («Arabian», «Columbia»): those volumes name
#   the deciding body in a line of their own, «Decided by Board <date>». The right decision was refused
#   whenever it cited no «(BIA …)» case - and the same coincidence passed «BIA» on a decision of another
#   body (the citation's tribunal is `check`'s to compare, against EOIR's own list - K043b);
# * the party in the form this command's help advised, «Smith, 12 I&N Dec. 205», stood in none of them:
#   a decision prints its caption and its citation apart, and volumes 8-22 print no citation at all;
# * a curly apostrophe on the page, a straight one typed (fixed in `_normalise_for_search`).
# So a refusal names, for each criterion it did not find, what the text prints instead - the decision's
# own deciding-body line, the name standing without the citation - and keeps the strong line for the case
# it was written for (AOS R79 §5, «another Smith»): a criterion missing with nothing to explain it.
_CITED_AT = re.compile(
    r"[,\s]*\b\d{1,4}\s+(?:I\.?\s*&\s*N\.?\s*Dec\.?|U\.\s*S\.|S\.\s*Ct\.|F\.\s*(?:2d|3d|4th)|"
    r"F\.\s*Supp\.(?:\s*[23]d)?)\s*\d+\b.*$", re.I)
_DECIDED_BY = re.compile(r"(?i)\bdecided\s+by\s+[^\n]{2,80}")
_DECIDED_BODY = re.compile(
    r"(?i)^decided\s+by\s+((?:the\s+)?[a-z][a-z.\- ]*?)\s*(?=\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|"
    r"nov|dec)[a-z]*\.?[\s,]|\d|[,;(]|$)")
_CITE_AS = re.compile(r"(?i)\bcite\s+as\s+\d+\s+I\s*&\s*N\s+Dec\.?\s+\d+\s*\(([^)\n]{2,40})\)")
_HEAD_LINES = 6000           # the deciding-body line stands in a decision's first page


def _deciding_body(text):
    """The decision's own words for who decided it: `(line, body)` from «Decided by <body> <date>», else from
    «Cite as N I&N Dec. P (<body> <year>)»; `(None, None)` when the text prints neither."""
    head = (text or "")[:_HEAD_LINES]
    m = _DECIDED_BY.search(head)
    if m:
        line = re.sub(r"\s+", " ", m.group(0)).strip()
        b = _DECIDED_BODY.match(line)
        body = b.group(1).strip() if b else ""
        return line, ("Decided by " + body if body else None)
    m = _CITE_AS.search(head)
    if m:
        body = re.sub(r"\s*\d{4}\s*$", "", m.group(1)).strip()
        return re.sub(r"\s+", " ", m.group(0)).strip(), (body or None)
    return None, None


def _explain(text, head, label, value):
    """Why a criterion the user typed is missing, from the text itself: `(why, retry)` or `(None, None)`."""
    if label == "party":
        m = _CITED_AT.search(value or "")
        name = (value or "")[:m.start()].strip(" ,") if m else ""
        if name and _normalise_for_search(name) in head:
            return ("«%s» stands in the text; the citation does not stand beside it - a decision prints its "
                    "caption and its citation apart (I&N Dec. volumes 8-22 print no citation at all)"
                    % name, name)
    if label == "court":
        line, body = _deciding_body(text)
        if line:
            return ("the decision names its deciding body in its own words: «%s»" % line[:100], body)
    return None, None


def verify_criteria(text, party, subject, court):
    """The mechanical check `fetch_precedent` runs after download.

    Returns `(ok, missing)`. `missing` is a list of `("party"|"subject"|"court", value)`
    tuples for the criteria that were not found. When all three are found, `ok` is True and
    `missing` is empty.

    Split out for the self-test: the shape of the function is the specification of the check,
    and pinning it in isolation is what stops a future edit widening the head window silently.
    """
    head = _normalise_for_search((text or "")[:SEARCH_HEAD_BYTES])
    missing = []
    for label, value in (("party", party), ("subject", subject), ("court", court)):
        needle = _normalise_for_search(value or "")
        if not needle:
            missing.append((label, value or ""))
            continue
        if needle not in head:
            missing.append((label, value or ""))
    return (not missing, missing)


def _scan_why(path, text):
    """K100: why a downloaded PDF's text layer is unusable (`readers.pdf_text_verdict`: no text at all, page
    furniture over scanned pages, an OCR layer that read almost nothing), or "" - any other file: ""."""
    if not path.lower().endswith(".pdf"):
        return ""
    from .readers import pdf_text_verdict
    try:
        bad, why = pdf_text_verdict(path)
    except Exception:                                                   # noqa: BLE001
        return "" if (text or "").strip() else "no text at all"
    return (why or "no usable text") if bad else ""


def _ocr_note(path):
    """K100 / K024: the line a refusal adds when the text it compared is an OCR layer, or ""."""
    from .readers import text_layer, ocr_pages_cell
    try:
        lay = text_layer(path)
    except Exception:                                                   # noqa: BLE001
        return ""
    if not lay or lay.get("class") not in ("ocr", "mixed"):
        return ""
    return ("OCR TEXT LAYER (%s): the text compared is what an OCR engine read from a scanned image - a "
            "name or a word can be missing because it was misread; compare the page image"
            % ocr_pages_cell(lay))


def _refuse_bad_criteria(party, subject, court, printer):
    """Empty or whitespace-only criteria arrive as programmer error - the CLI already requires
    the three flags. This exists so a caller of `fetch_precedent` from Python cannot bypass
    the guard by passing an empty string, which would match everywhere.
    """
    problems = []
    for name, value in (("--party", party), ("--subject", subject), ("--court", court)):
        if not (value or "").strip():
            problems.append(name)
    if problems:
        printer("🔴 REFUSED: empty criterion %s. An empty needle matches everywhere - a "
                "'verified' precedent under an empty criterion is a laundered wrong file."
                % ", ".join(problems))
        return True
    return False


def _delete_from_inbox(inbox_path, printer):
    """Best-effort delete of the file and its .meta.json. A precedent that failed verification
    must not sit in the inbox for the next `intake`. If the delete itself fails - permissions,
    a lock - the caller must know: the file is still on disk and it is the wrong file.
    """
    left = []
    for p in (inbox_path, inbox_path + ".meta.json"):
        try:
            if os.path.exists(p):
                os.remove(p)
        except OSError as exc:                                          # noqa: BLE001
            left.append((p, str(exc)))
    if left:
        printer("🔴 CLEANUP FAILED - the wrong file is still on disk:")
        for p, msg in left:
            printer("   %s   (%s)" % (p, msg[:120]))
        printer("   Delete it by hand BEFORE the next `krokai intake`.")


def fetch_precedent(url, party, subject, court, root, cfg=None, packs=None,
                    dest_dir=None, allow_unknown=False, timeout=45, printer=print, identity=None, outcome=None):
    """Download a precedent and keep it only if it names the party, subject and court.

    Returns `(True, dest_path, meta)` on success, `(False, None, reason_dict)` on failure.
    `reason_dict` holds `stage` (``fetch``|``read``|``verify``) and the details for that
    stage - the shape a hook or CI job needs to gate on which failure happened.

    ``dest_dir`` defaults to the matter's first «sources» folder (``law/``), K232. It used to be
    ``<root>/precedents/``, kept apart from ``law/`` because a mixed folder had turned a scraped
    headnote into a "verified" statute quotation in the sister project - but the corpus reads
    every sources folder as one pool, so the separate folder kept only the verified decision out
    of ``check``. What keeps a wrong text out is the identity check above (and ``check``'s own
    zones and address binding - a headnote is named, a statute quotation found only in a decision
    reads FOUND_ELSEWHERE), never the folder.
    """
    if _refuse_bad_criteria(party, subject, court, printer):
        return False, None, {"stage": "refuse", "reason": "empty criterion"}

    from .fetch import fetch_url, INBOX
    from .readers import read_any

    # K042e: `outcome` - `fetch_url`'s record of WHY nothing was saved (an HTTP 404 among them), so `fetch-aao` can
    # ask uscis.gov's other file name without reading the printed words.
    meta = fetch_url(url, root, cfg=cfg, packs=packs, allow_unknown=allow_unknown,
                     timeout=timeout, printer=printer, hint=False, outcome=outcome)
    if not meta:
        return False, None, {"stage": "fetch", "reason": "download refused or failed"}

    # `fetch_url` names the file it wrote via `saved ... -> <relpath>` but does not return the
    # path. Re-derive from the inbox: the most recently written non-.meta file is ours, and
    # the meta contents match. A more robust route (having fetch_url return the path) would be
    # nicer but out of scope here.
    inbox_dir = os.path.join(root, INBOX)
    inbox_path = None
    for name in sorted(os.listdir(inbox_dir), reverse=True):
        if name.endswith(".meta.json"):
            continue
        cand = os.path.join(inbox_dir, name)
        try:
            m = json.load(io.open(cand + ".meta.json", encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if m.get("sha256") == meta.get("sha256"):
            inbox_path = cand
            break
    if not inbox_path:
        printer("🔴 could not locate the freshly downloaded file in the inbox - refusing to "
                "verify anything")
        return False, None, {"stage": "read", "reason": "download not found in inbox"}

    try:
        text = read_any(inbox_path)
    except Exception as exc:                                            # noqa: BLE001
        printer("🔴 could not extract text from %s: %s: %s"
                % (os.path.basename(inbox_path), type(exc).__name__, exc))
        _delete_from_inbox(inbox_path, printer)
        return False, None, {"stage": "read", "reason": "extraction failed",
                             "error": type(exc).__name__}

    scan_why = _scan_why(inbox_path, text)
    if scan_why:
        # K100: a scan is no wrong decision - nothing was compared. Said so, with the OCR advice (K098c).
        from .readers import OCR_HOW
        printer("🔴 the downloaded PDF has no usable text layer - %s. Its words are pictures, so the party, "
                "the subject and the court were never compared: this says nothing about whether it is the "
                "decision you asked for. Nothing kept (`krokai fetch <URL>` saves the same bytes in the inbox)."
                % scan_why)
        printer("   %s." % OCR_HOW)
        _delete_from_inbox(inbox_path, printer)
        return False, None, {"stage": "read", "reason": "no usable text layer", "why": scan_why}
    if not (text or "").strip():
        printer("🔴 the downloaded file has NO extractable text - a page its scripts fill in, or an "
                "empty body. Nothing kept.")
        _delete_from_inbox(inbox_path, printer)
        return False, None, {"stage": "read", "reason": "no extractable text"}

    # 🔴 K042b: an AAO non-precedent decision proves itself on PAGE 1 (`aao.identity`: the non-precedent title, the
    # file id's date, the folder's category words) - three free-text criteria anywhere in 200 KB cannot say «the day
    # padded or not» or «one of these category words», and «Form I-140» reads «1-140» in 4 of 10 OCR layers.
    # K042e: the hook gets the file too (page 1 of each PDF engine - the older AAO page) and may answer a third item,
    # ``{"proved": <what page 1 proved>, "notes": [🟡 lines]}``: what it could NOT prove is printed beside the keep.
    proved, notes = "", []
    if identity is not None:
        res = identity(text, inbox_path)
        ok, rows = res[0], res[1]
        if len(res) > 2 and res[2]:
            proved, notes = res[2].get("proved") or "", list(res[2].get("notes") or ())
        if not ok:
            printer("")
            printer("🔴 NOT KEPT - page 1 does not prove this is the decision asked for:")
            for what, expected, instead in rows:
                printer("   %-9s expected «%s» - %s" % (what, expected, instead))
            if _ocr_note(inbox_path):
                printer("   🟡 %s" % _ocr_note(inbox_path))
            printer("   Nothing kept.")
            _delete_from_inbox(inbox_path, printer)
            return False, None, {"stage": "verify", "reason": "identity not proven",
                                 "missing": [(w, e) for w, e, _i in rows]}
        missing = []
    else:
        ok, missing = verify_criteria(text, party, subject, court)
    if not ok:
        head = _normalise_for_search(text[:SEARCH_HEAD_BYTES])
        rows = [(label, value) + _explain(text, head, label, value) for label, value in missing]
        explained = all(why for _l, _v, why, _r in rows)
        ocr_note = _ocr_note(inbox_path)
        printer("")
        if explained:
            printer("🔴 NOT KEPT - %d criteri%s not in the first %d KB of extracted text the way you "
                    "typed %s; what the text prints instead:"
                    % (len(missing), "on" if len(missing) == 1 else "a", SEARCH_HEAD_BYTES // 1000,
                       "it" if len(missing) == 1 else "them"))
        elif ocr_note:
            # K100: 26 of 26 such refusals of the RIGHT decision in the census stood in an OCR layer - the name
            # misread by the OCR engine: there a miss is no evidence of another decision.
            printer("🔴 NOT KEPT - %d criteri%s not found in the first %d KB of an OCR text layer - an OCR "
                    "misreading or another decision; compare the page image:"
                    % (len(missing), "on" if len(missing) == 1 else "a", SEARCH_HEAD_BYTES // 1000))
        else:
            printer("🔴 THIS IS NOT THE PRECEDENT YOU ASKED FOR - %d criteri%s missing from the "
                    "first %d KB of extracted text:"
                    % (len(missing), "on" if len(missing) == 1 else "a",
                       SEARCH_HEAD_BYTES // 1000))
        for label, value, why, retry in rows:
            printer("   --%-8s %s" % (label, value))
            if why:
                printer("              %s" % why)
            if retry:
                printer('              if that is the %s you meant, re-run with --%s "%s"'
                        % ("name" if label == "party" else "body", label, retry))
        if ocr_note:
            printer("   🟡 %s" % ocr_note)
        printer("")
        if explained:
            printer("   Nothing kept.")
        else:
            printer("   AOS measured: an assistant saved 'another Smith' from the same volume; the "
                    "'wrong file' shape lives in exactly this window. Nothing kept.")
        _delete_from_inbox(inbox_path, printer)
        return False, None, {"stage": "verify", "reason": "criteria not found",
                             "missing": missing,
                             "explained": [label for label, _v, why, _r in rows if why]}

    # ---- everything passed: file it into the matter's sources (K232), stamp the meta --------
    meta_out = dict(meta)
    meta_out["verified_criteria"] = {
        "party": party,
        "subject": subject,
        "court": court,
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "search_head_bytes": SEARCH_HEAD_BYTES,
    }
    if identity is not None:                       # K042b: proved on page 1, not by the three strings above
        meta_out["verified_criteria"]["identity"] = proved or "page 1: the non-precedent title, the id's date, the " \
                                                              "category"
        if notes:                                  # K042e: what page 1 could not prove travels with the file
            meta_out["verified_criteria"]["not_proven"] = notes
    dest_root, searched = _destination(root, cfg, dest_dir)
    if searched:
        # K232: the same bytes already in the sources (`fetch` + `intake` took this decision in, or a copy by hand)
        # are not copied again - a second copy in the corpus is a second «source» for every quotation of it.
        same = _same_bytes_in_sources(root, cfg, meta.get("sha256"), inbox_path)
        if same:
            _delete_from_inbox(inbox_path, printer)
            printer("")
            printer("✅ %s - these exact bytes are already in your sources: %s. Nothing new kept."
                    % ("kept, page 1 does not prove all of it (🟡 below)" if notes else "verified",
                       os.path.relpath(same, root)))
            _print_notes(notes, printer)
            _print_criteria(party, subject, court, printer)
            return True, same, meta_out
    os.makedirs(dest_root, exist_ok=True)
    base = os.path.basename(inbox_path)
    dest = os.path.join(dest_root, base)
    n = 1
    while os.path.exists(dest):
        stem, ext = os.path.splitext(base)
        dest = os.path.join(dest_root, "%s-%d%s" % (stem, n, ext))
        n += 1
    # K107c: a decision just downloaded is what an antivirus scans, and a user may have it open to read.
    held.replace(inbox_path, dest)

    # `.json` is no corpus extension: the record beside the decision is never read as a source.
    io.open(dest + ".meta.json", "w", encoding="utf-8", newline="\n").write(
        json.dumps(meta_out, ensure_ascii=False, indent=2))
    try:
        os.remove(inbox_path + ".meta.json")
    except OSError:
        pass
    printer("")
    printer("✅ %s -> %s" % ("saved, page 1 does not prove all of it (🟡 below)" if notes else "verified and saved",
                             os.path.relpath(dest, root)))
    _print_notes(notes, printer)
    _print_criteria(party, subject, court, printer)
    if searched:
        _index_row(cfg, dest, meta_out, party, printer)
        printer("   in your sources: `krokai check` compares quotations with it")
    else:
        printer("🔴 saved OUTSIDE your sources (casefile.json «sources»: %s) - `krokai check` does NOT compare it. "
                "Move it into one of them, or add its folder to «sources»."
                % (", ".join(_source_names(root, cfg)) or "none"))
    return True, dest, meta_out


def _print_notes(notes, printer):
    """K042e: what the identity hook could not prove about a kept file - printed, never hidden."""
    for n in notes:
        printer("   🟡 %s" % n)


def _print_criteria(party, subject, court, printer):
    printer("   party:   %s" % party)
    printer("   subject: %s" % subject)
    printer("   court:   %s" % court)


def _source_dirs(root, cfg):
    """The folders `check` reads. No config (a library caller) -> `law/`, the folder `init` writes."""
    if cfg is not None:
        return list(cfg.source_dirs)
    return [os.path.join(root, "law")]


def _source_names(root, cfg):
    return [os.path.relpath(d, root) if _inside(root, d) else d for d in _source_dirs(root, cfg)]


def _inside(parent, p):
    from .fetch import _inside as inside
    return inside(parent, p)


def _destination(root, cfg, dest_dir):
    """K232: `(folder, searched)` - `--into` wins, else the first sources folder; `searched` = `check` reads it."""
    srcs = _source_dirs(root, cfg)
    dest_root = dest_dir or (srcs[0] if srcs else os.path.join(root, "law"))
    return dest_root, any(_inside(s, dest_root) for s in srcs)


def _same_bytes_in_sources(root, cfg, sha, path):
    """A file in the sources with these bytes, or None. Only a file of the same size is hashed."""
    from .corpus import walk, DEFAULT_EXT
    from .fetch import sha256_of
    try:
        size = os.path.getsize(path)
    except OSError:
        return None
    skip = set(cfg["skip_dirs"]) if cfg is not None else set()
    for p in walk(_source_dirs(root, cfg), DEFAULT_EXT, skip):
        try:
            if os.path.getsize(p) != size or _inside(p, path):
                continue
            with open(p, "rb") as fh:
                if sha256_of(fh.read()) == sha:
                    return p
        except OSError:
            continue
    return None


def _index_row(cfg, dest, meta, party, printer):
    """K232: the library index row - a law file without one is «unindexed» (`library`, `close` [2])."""
    if cfg is None or not cfg.get("library_index"):
        return None
    from .library import add_entry, index_entries
    idx = cfg.abs(cfg["library_index"])
    if os.path.normcase(os.path.basename(dest)) in index_entries(idx):
        return None
    try:
        return add_entry(idx, citation=("«%s» - a decision" % party).replace("|", "/"),
                         what=meta.get("trust_label", "UNKNOWN"), filename=os.path.basename(dest),
                         notes=("from %s · fetch-precedent verified party, subject, court"
                                % meta.get("url", "")).replace("|", "/")[:160],
                         when=(meta.get("fetched_at") or "")[:10] or None)
    except (OSError, ValueError) as exc:
        printer("🟡 no row written to the library index (%s) - `krokai library` will list this file as unindexed"
                % str(exc)[:160])
        return None


def saved_outside(cfg):
    """K232: files an older `fetch-precedent` left in `<matter>/precedents/`, a folder «sources» does not name.

    `[(path, meta or None, same_bytes_path or None)]` - `meta` only when it carries the verification record
    (`verified_criteria`); a file without one was never verified here."""
    old = os.path.join(cfg.root, "precedents")
    if not os.path.isdir(old) or any(_inside(s, old) for s in cfg.source_dirs):
        return []
    out = []
    for fn in sorted(os.listdir(old)):
        p = os.path.join(old, fn)
        if fn.endswith(".meta.json") or not os.path.isfile(p):
            continue
        try:
            m = json.load(io.open(p + ".meta.json", encoding="utf-8"))
        except (OSError, ValueError):
            m = None
        m = m if isinstance(m, dict) and isinstance(m.get("verified_criteria"), dict) else None
        out.append((p, m, _same_bytes_in_sources(cfg.root, cfg, (m or {}).get("sha256"), p) if m else None))
    return out


def print_saved_outside(cfg, printer=print, limit=10):
    """K232: `check` names the decisions an older version saved outside «sources» - never in the exit code."""
    rows = saved_outside(cfg)
    if not rows:
        return 0
    first = (_source_names(cfg.root, cfg) or ["law"])[0].rstrip("/" + os.sep) + os.sep
    printer("🔴 precedents%s holds %d file%s OUTSIDE your sources - `check` does NOT compare %s. An earlier krokai "
            "saved each decision `fetch-precedent` verified there; it now files them into %s. Fetch each again, "
            "then delete the old copy:" % (os.sep, len(rows), "" if len(rows) == 1 else "s",
                                         "it" if len(rows) == 1 else "them", first))
    for p, m, same in rows[:limit]:
        rel = os.path.relpath(p, cfg.root)
        if same:
            printer("   %s - the same bytes are already in your sources as %s: delete this copy"
                    % (rel, os.path.relpath(same, cfg.root)))
        elif m:
            vc = m["verified_criteria"]
            printer('   krokai fetch-precedent "%s" --party "%s" --subject "%s" --court "%s"'
                    % (m.get("url", ""), vc.get("party", ""), vc.get("subject", ""), vc.get("court", "")))
        else:
            printer("   %s - no fetch-precedent record beside it: never verified here; read it before it goes "
                    "into your sources" % rel)
    if len(rows) > limit:
        printer("   ... and %d more" % (len(rows) - limit))
    return len(rows)
