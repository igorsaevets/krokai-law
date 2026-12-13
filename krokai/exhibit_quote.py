# -*- coding: utf-8 -*-
"""K183: a NOT_FOUND quotation ATTACHED to an exhibit is asked of that exhibit's own file(s) - an advisory beside its
kind of miss, never its verdict, never the exit code, never the law corpus, never its address.

🔴 K183 (2026-12-07): since K179b `check` knows which reference a drafter attached to a quotation it cannot find in the
law (`extract._attachment`), and says «evidentiary - attached to Exhibit X» - but it compared the words with nothing.
Measured on real filed papers (private record K183, `verify.check` on sha256-equal copies of the cited exhibits):
their own exhibits held the words clean for some quotations and not for others - an operator word changed in a filed
letter's three copies, a quotation altered, one assembled from pieces - while the tool printed the same calm
«evidentiary» for all of them. Listing the exhibits among the SOURCES does compare them, but it mixes evidence into the
law's corpus (FOUND_ELSEWHERE, addresses) - so the exhibits are read here, apart, and only the ones attached to a
NOT_FOUND row.
How an exhibit id becomes files, measured on the same matter: the product's own reader of exhibit file NAMES
(`exhibit_check.scan_exhibit_dir`, as `facts add` uses it) under casefile.json «exhibits»; most ids of one package had
TWO files that differ (two folders of the package). Each file is asked on its own and the most favourable answer is
the row's, with the file named - on the measured papers that equalled asking all of an id's files as one corpus on
every compared quotation, and file by file a quotation can never be pieced together across two different documents.
A file with no text layer is «not compared», never «not in it»; a picture page or an OCR layer is named beside a
difference (cause 3 of the NOT_FOUND ladder: the copy, not the drafter, may be what differs)."""
from __future__ import annotations

import os

from .readers import OCR_CHECK
from .verdicts import CLEAN, ORDER

_RANK = {v: i for i, v in enumerate(ORDER)}
STATES = ("compared", "no file", "no text", "not read")


def attached_ids(row):
    """The exhibit ids the row's sites are attached to (K179b `sites[].attached`), in site order."""
    ids = []
    for s in row.get("sites") or ():
        att = s.get("attached") or {}
        if att.get("to") == "exhibit" and att.get("exhibit") and att["exhibit"] not in ids:
            ids.append(att["exhibit"])
    return ids


def best(answers):
    """The most favourable of `[(verdict, path, detail)]`, one per file: words held clean first, then words found with
    a difference before words not found, then the verdict latest in ORDER (the least costly to be wrong about)."""
    return max(answers, key=lambda a: (a[0] in CLEAN, a[0] != "NOT_FOUND", _RANK.get(a[0], -1)))


def _rel(path, root):
    from .facts import _rel as rel                 # cross-drive safe (K046)
    return rel(path, root).replace(os.sep, "/")


def exhibit_files(cfg, ids):
    """{id: [paths]} - the files under casefile.json «exhibits» whose NAMES carry each of `ids`, read as `facts add`
    reads them: the series a reader of names knows, plus each id's own letter (K092). An id no file carries is absent.
    The one home of «an exhibit id becomes files» for `check` (K183's quotations, K180b's figures)."""
    from .exhibit_check import DEFAULT_SERIES, scan_exhibit_dir
    series = list(DEFAULT_SERIES) + sorted({e.split("-")[0] for e in ids})
    files = {}
    for d in cfg["exhibits"] or ():
        if not os.path.isdir(cfg.abs(d)):
            continue
        got, _probs = scan_exhibit_dir(cfg.abs(d), series=series)
        for e in ids:
            for p in got.get(e, ()):
                if p not in files.setdefault(e, []):
                    files[e].append(p)
    return files


def text_split(paths):
    """K280 + K348: ``(text, other)`` of an exhibit's files - `text` the ones krokai reads as text, `other` {path:
    (kind, why)} for pictures and other formats (`readers.text_kind`, the one rule): their bytes never reach a corpus.
    Every reader of exhibit files splits them here - quotations, figures, stages, letters."""
    from .readers import text_kind
    text, other = [], {}
    for p in paths:
        kind, why = text_kind(p)
        if kind:
            other[p] = (kind, why)
        else:
            text.append(p)
    return text, other


def other_note(other):
    """«, N image file(s) ... not read as text» for a progress line; «» when there is none."""
    from .readers import IMAGE
    n_img = sum(1 for k, _w in other.values() if k == IMAGE)
    n_fmt = len(other) - n_img
    parts = (["%d image file(s)" % n_img] if n_img else []) + (["%d file(s) of another format" % n_fmt] if n_fmt else [])
    return (" (%s: no text krokai reads)" % " and ".join(parts)) if parts else ""


def compare(rows, cfg, printer=print, quiet=False):
    """Ask each NOT_FOUND row attached to an exhibit of that exhibit's file(s): `row["exhibit"]` = one entry per
    attached id. Returns the summary result.json carries as «exhibit_quotes»."""
    want = [r for r in rows if r.get("verdict") == "NOT_FOUND" and attached_ids(r)]
    folders = list(cfg["exhibits"] or ())
    on_disk = [d for d in folders if os.path.isdir(cfg.abs(d))]
    out = {"rows": len(want), "folders": folders, "folders_on_disk": on_disk, "files_read": 0,
           "states": {}, "verdicts": {}}
    if not want or not on_disk:
        return out
    ids = sorted({e for r in want for e in attached_ids(r)})
    files = exhibit_files(cfg, ids)
    paths, other = text_split(sorted({p for ps in files.values() for p in ps}))
    corp = None
    if paths or other:
        if not quiet:
            printer("exhibits: reading %d file(s) of the %d exhibit(s) attached to NOT FOUND quotations%s"
                    % (len(paths), len(ids), other_note(other)))
    if paths:
        from .corpus import Corpus
        # every file of the exhibit is evidence, whatever its name - `facts add` reads one the same way (no
        # derived-name rule: an exhibit «… Review article.pdf» is the article, not our review - K181)
        corp = Corpus([], files=paths, derived_re=None, cache_dir=cfg.cache, quiet=True)
    out["files_read"] = len(paths)
    nr = {d["path"]: d for d in (corp.not_read() if corp is not None and hasattr(corp, "not_read") else ())}
    from .verify import check
    indexed = set(corp.paths) if corp is not None else set()
    for r in want:
        r["exhibit"] = [_ask(r["quote"], e, files.get(e) or [], corp, indexed, nr, cfg, check, other)
                        for e in attached_ids(r)]
        for x in r["exhibit"]:
            out["states"][x["state"]] = out["states"].get(x["state"], 0) + 1
            if x["state"] == "compared":
                out["verdicts"][x["verdict"]] = out["verdicts"].get(x["verdict"], 0) + 1
    return out


def _ask(quote, eid, paths, corp, indexed, nr, cfg, check, other=None):
    # K280: «images» - the exhibit's image files, never read as text: the words may stand in one of them, so the
    # decision reads a row they touch as a picture question (`decision.exhibit_answer`), never «not in its text».
    from .readers import IMAGE
    other = other or {}
    x = {"id": eid, "state": "", "verdict": "", "file": "", "files": len(paths), "detail": "",
         "ocr": False, "pictures": False, "images": sum(1 for p in paths if other.get(p, ("",))[0] == IMAGE)}
    if not paths:
        x["state"] = "no file"
        return x
    rd = [p for p in paths if p in indexed]
    if not rd:
        p = next((q for q in paths if q not in other), paths[0])
        x["file"] = _rel(p, cfg.root)
        if p in other:
            x["state"], x["kind"], x["detail"] = "no text", other[p][0], other[p][1]
        elif p in nr:
            x["state"], x["detail"] = "not read", nr[p].get("why") or ""
        else:
            x["state"] = "no text"
            x["detail"] = (getattr(corp, "stub_why", {}) or {}).get(p, "") if corp is not None else ""
        return x
    answers = []
    for p in rd:
        v, _w, d = check(quote, corp.only([p]))
        answers.append((v, p, d or ""))
    v, p, d = best(answers)
    x.update(state="compared", verdict=v, file=_rel(p, cfg.root), detail="" if v in CLEAN else d,
             ocr=bool(corp.ocr_layer(p)), pictures=bool(corp.picture_pages(p)))
    return x


def entry_text(x):
    """What one attached exhibit says of the quotation, in one line."""
    head = "Exhibit %s" % x["id"]
    st = x.get("state")
    if st == "no file":
        return "🟡 %s: no file under the exhibit folder carries this id in its name - not compared" % head
    if st == "not read":
        return "🟡 %s (`%s`): this install could not read it (%s) - not compared" % (head, x["file"], x["detail"])
    if st == "no text" and x.get("kind") == "image file":           # K280: rule 5 - by eye, or OCR into a PDF
        return ("🟡 %s (`%s`): %s; not compared (never «not in it»): read it by eye, or put it into a PDF with an OCR "
                "text layer and run `check` again" % (head, x["file"], x.get("detail") or "an image file"))
    if st == "no text" and x.get("kind"):
        return ("🟡 %s (`%s`): %s; not compared (never «not in it»): export it to PDF or text, or read it yourself"
                % (head, x["file"], x.get("detail") or "a format krokai does not read as text"))
    if st == "no text":
        return ("🟡 %s (`%s`): no text layer - a scan or a stub; not compared (never «not in it»): OCR it, then run "
                "`check` again" % (head, x["file"]))
    where = "`%s`%s" % (x["file"], " - the most favourable of its %d files" % x["files"] if x["files"] > 1 else "")
    caveat = ""
    if x.get("images") and x.get("verdict") not in CLEAN:
        caveat += (" · 🟡 %d image file(s) of this exhibit krokai reads no text from - the words may stand there: look "
                   "at it before changing the quotation" % x["images"])
    if x.get("pictures"):
        caveat += (" · 🟡 a page of that file is a PICTURE: words in a picture are not in its text - look at the page "
                   "before changing the quotation")
    if x.get("ocr"):
        caveat += " · 🟡 its text is an OCR layer: %s" % OCR_CHECK
    v = x.get("verdict")
    if v in CLEAN:
        return "✓ %s (%s): the words stand in it - %s%s" % (head, where, v, caveat)
    if v == "NOT_FOUND":
        return ("🟡 %s (%s): these words are NOT in its text - if they quote another exhibit, cite that one%s"
                % (head, where, caveat))
    return "🟡 %s (%s): the words DIFFER from it - %s%s%s" % (head, where, v, ": %s" % x["detail"] if x.get("detail")
                                                                else "", caveat)


def _tally(entries):
    n = {"clean": 0, "differ": 0, "not in": 0, "not compared": 0}
    how = {}
    for x in entries:
        if x["state"] != "compared":
            n["not compared"] += 1
            how[x["state"]] = how.get(x["state"], 0) + 1
        elif x["verdict"] in CLEAN:
            n["clean"] += 1
        elif x["verdict"] == "NOT_FOUND":
            n["not in"] += 1
        else:
            n["differ"] += 1
            how[x["verdict"]] = how.get(x["verdict"], 0) + 1
    return n, how


def _how(how, keys):
    return ", ".join("%s %d" % (k, how[k]) for k in sorted(how, key=lambda k: (-how[k], k)) if k in keys)


def console_lines(summary, rows):
    """Advisory lines for the console summary - `rows` already cut to the tiers the summary speaks of."""
    att = [r for r in rows if r.get("verdict") == "NOT_FOUND" and attached_ids(r)]
    if not summary or not att:
        return []
    if not summary.get("folders_on_disk"):
        return ["🟡 ATTACHED EXHIBITS, tiers A+B: %d NOT FOUND quotation(s) are attached to an exhibit, but no exhibit "
                "folder is on disk (casefile.json «exhibits»: %s) - name it there and `check` asks each of them of "
                "its exhibit." % (len(att), ", ".join(summary.get("folders") or []) or "-")]
    ents = [x for r in att for x in r.get("exhibit") or ()]
    n, how = _tally(ents)
    diff = _how(how, set(ORDER) - {"NOT_FOUND"})
    nc = _how(how, STATES)
    return ["🟡 ATTACHED EXHIBITS, tiers A+B: %d NOT FOUND quotation(s) asked of the exhibit cited beside them - the "
            "words stand there %d · DIFFER %d%s · not in its text %d · not compared %d%s. Advisory, never the exit "
            "code; REPORT.md names each." % (len(att), n["clean"], n["differ"], " (%s)" % diff if diff else "",
                                             n["not in"], n["not compared"], " (%s)" % nc if nc else "")]


def report_md(summary, rows, cap=80):
    """REPORT.md section: the counts, then each entry that differs, is not in its exhibit or was not compared."""
    att = [r for r in rows if r.get("verdict") == "NOT_FOUND" and attached_ids(r)]
    if not summary or not att:
        return []
    md = ["## Quotations attached to an exhibit, asked of that exhibit", "",
          "Each NOT FOUND quotation whose reference is an exhibit (on its line, in its paragraph) is compared with "
          "that exhibit's own file(s) under casefile.json «exhibits»; the most favourable file answers and is named. "
          "Advisory: it never changes the verdict or the exit code. A difference may be the drafter's or the file's - "
          "a picture page, an OCR layer, a page read in another order - look at the page before changing the "
          "quotation.", ""]
    if not summary.get("folders_on_disk"):
        return md + ["🟡 %d quotation(s) are attached to an exhibit, but no exhibit folder is on disk (casefile.json "
                     "«exhibits»: %s) - nothing was compared." % (len(att), ", ".join(summary.get("folders") or [])
                                                                   or "-"), ""]
    ents = [(r, x) for r in att for x in r.get("exhibit") or ()]
    n, how = _tally([x for _r, x in ents])
    md += ["Asked: %d quotation(s), %d exhibit file(s) read - the words stand there %d · differ %d · not in its text "
           "%d · not compared %d." % (len(att), summary.get("files_read", 0), n["clean"], n["differ"], n["not in"],
                                      n["not compared"]), ""]
    bad = [(r, x) for r, x in ents if not (x["state"] == "compared" and x["verdict"] in CLEAN)]
    order = {"compared": 0, "not read": 1, "no text": 2, "no file": 3}
    bad.sort(key=lambda rx: (order.get(rx[1]["state"], 9), rx[1]["verdict"] == "NOT_FOUND",
                             _RANK.get(rx[1]["verdict"], 99)))
    for r, x in bad[:cap]:
        md += ["* %s" % entry_text(x), "  > %s" % r["quote"][:220].replace("\n", " ")]
    if len(bad) > cap:
        md += ["* … and %d more (result.json: each row's «exhibit»)" % (len(bad) - cap)]
    return md + [""]
