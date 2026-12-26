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
difference (cause 3 of the NOT_FOUND ladder: the copy, not the drafter, may be what differs).

🔴 K341 (2026-12-14): an exhibit was asked about every quotation its link reached, and a link is not always the
quotation's own. Measured on an AI agent's audit of a filed petition (private record K341, joined with a study's
reading of each quotation at the source its line names): most «not in its text» answers were another source's
quotations - the quotation's own label named a line of the petition, a practice page or a file path while the line
named an exhibit for another quotation; a table row had taken another row's exhibit; the audit quoted the filed
petition's own words - and Russian words were asked of an exhibit's English translation, the only file of the id with
a text layer. On two real petitions no rule changed one answer. So every attached exhibit is still asked (a link that
is not the quotation's own loses no clean answer), but an answer other than «the words stand there» on such a link -
`extract` marks it «another source» / «another row»; a site outside tier A whose words stand in a tier A draft quotes
«the filed draft» - is counted apart with its reason, never as «not in its text» or a difference; and a file that holds
fewer letters of the quotation's script than the quotation itself is «another script», not compared: `normalise` folds
no letter across scripts, so such a file cannot hold the words - the id's original with no text layer is named."""
from __future__ import annotations

import os
import re

from .extract import speaking_places
from .readers import OCR_CHECK
from .verdicts import CLEAN, ORDER

_RANK = {v: i for i, v in enumerate(ORDER)}
STATES = ("compared", "no file", "no text", "not read", "another script")
WHY = {"another source": "its own label names another source",                 # K341: why a link is not its own
       "another row": "the exhibit stands on another table row or list item",
       "the filed draft": "its words stand in the filed draft (tier A)"}
_CYR = re.compile("[Ѐ-ӿ]")
_LAT = re.compile("[A-Za-zÀ-ɏ]")


def attached_ids(row):
    """The exhibit ids the row's sites are attached to (K179b `sites[].attached`), in site order. K328: the sites that
    speak for it (`extract.speaking_places`) - a research note's exhibit is not asked for the filed text."""
    ids = []
    for s in speaking_places(row.get("sites")):
        att = s.get("attached") or {}
        if att.get("to") == "exhibit" and att.get("exhibit") and att["exhibit"] not in ids:
            ids.append(att["exhibit"])
    return ids


# 🔴 K328 (2026-12-26): EACH FILED PLACE IS ANSWERED BY ITS OWN EXHIBIT. The row's exhibits were one pool: the most
# favourable answer of ANY attached id was the row's, so a quotation cited to the wrong exhibit at one filed place
# passed `--filing` when another place - a guide, a second letter, the same letter further down - cited the right one
# (private record K328 §1: four such matters, each exit 0 on main). The filing decision now asks this list.
def site_answers(row):
    """[(site, answer)] - each place that speaks for the quotation and attributes its words to an exhibit, with THAT
    exhibit's answer (`row["exhibit"]`, one per id; None when it was not asked). A place whose link is not its own
    (K341: its label names another source, the exhibit stands on another row, a guide quoting the filed draft) adds
    no claim and is left out."""
    by_id = {}
    for x in row.get("exhibit") or ():          # one answer per id; were there two, the most favourable (K183)
        k = x.get("id")
        if k not in by_id or _favour(x) > _favour(by_id[k]):
            by_id[k] = x
    out = []
    for s in speaking_places(row.get("sites")):
        att = s.get("attached") or {}
        if att.get("to") != "exhibit" or not att.get("exhibit"):
            continue
        if str(att.get("whose") or "").startswith("another"):
            continue
        x = by_id.get(att["exhibit"])
        if x is not None and x.get("not_own") and (s.get("tier") or "")[:1] != "A":
            continue
        out.append((s, x))
    return out


def _favour(x):
    """`best`'s order on one answer dict: held clean, then found with a difference, then the verdict latest in ORDER."""
    c = x.get("state") == "compared"
    return (c and x.get("verdict") in CLEAN, c and x.get("verdict") != "NOT_FOUND", _RANK.get(x.get("verdict"), -1))


def places_of(row, eid):
    """«case/letter.md:9» for each place in `site_answers` that cites `eid` - REPORT.md says which use to correct."""
    return ["%s:%s" % (str(s.get("file") or "").replace(os.sep, "/"), s.get("line")) for s, x in site_answers(row)
            if (s.get("attached") or {}).get("exhibit") == eid]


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
    The one home of «an exhibit id becomes files» for `check` (K183's quotations, K180b's figures). K403: and the
    files the evidence record gives each id, whatever their names (`exhibit_check.with_recorded`)."""
    from .evidence import recorded_ids
    from .exhibit_check import DEFAULT_SERIES, scan_exhibit_dir, with_recorded
    series = list(DEFAULT_SERIES) + sorted({e.split("-")[0] for e in ids})
    files = {}
    recorded = recorded_ids(cfg)
    for d in cfg["exhibits"] or ():
        if not os.path.isdir(cfg.abs(d)):
            continue
        got, _probs = scan_exhibit_dir(cfg.abs(d), series=series)
        got, _probs, _clash = with_recorded(got, _probs, recorded, cfg.abs(d))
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


def whose(row, eid, in_draft=False):
    """K341: «» when the row's link to `eid` is the quotation's own, else the reason (a key of WHY) and the label's
    words. Own when any site attaching `eid` is: a site whose own label names it, else one `extract` did not mark -
    unless every such site stands outside tier A and the words stand in a tier A draft (`in_draft`)."""
    sites = [s for s in speaking_places(row.get("sites")) if (s.get("attached") or {}).get("to") == "exhibit"
             and s["attached"].get("exhibit") == eid]                                       # K328: D-tier
    free = [s for s in sites if not str(s["attached"].get("whose") or "").startswith("another")]
    if any(s["attached"].get("whose") == "label" for s in free):
        return "", ""
    if free:
        if in_draft and all((s.get("tier") or "")[:1] != "A" for s in free):
            return "the filed draft", ""
        return "", ""
    att = sites[0]["attached"] if sites else {}
    return att.get("whose") or "", att.get("label") or ""


def _drafts_text(docs):
    """The letters and digits of every tier A draft, one draft per line (`normalize.alnum`, as the locator reads)."""
    from .normalize import alnum, normalise
    return "\n".join(alnum(normalise(body or "")) for t, _rel, body, _m in docs or () if (t or "")[:1] == "A")


def compare(rows, cfg, printer=print, quiet=False, docs=None):
    """Ask each NOT_FOUND row attached to an exhibit of that exhibit's file(s): `row["exhibit"]` = one entry per
    attached id. Returns the summary result.json carries as «exhibit_quotes». `docs` - the drafts as read (`scan_matter`),
    for K341's «the filed draft»."""
    want = [r for r in rows if r.get("verdict") == "NOT_FOUND" and attached_ids(r)]
    folders = list(cfg["exhibits"] or ())
    on_disk = [d for d in folders if os.path.isdir(cfg.abs(d))]
    out = {"rows": len(want), "folders": folders, "folders_on_disk": on_disk, "files_read": 0,
           "states": {}, "verdicts": {}, "not_own": {}}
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
    from .normalize import alnum, normalise, prepare_quote
    indexed = set(corp.paths) if corp is not None else set()
    drafts, counts = None, {}
    for r in want:
        r["exhibit"] = [_ask(r["quote"], e, files.get(e) or [], corp, indexed, nr, cfg, check, other, counts)
                        for e in attached_ids(r)]
        for x in r["exhibit"]:
            if not (x["state"] == "compared" and x["verdict"] in CLEAN):
                why, label = whose(r, x["id"])
                if not why and any(not (s.get("tier") or "").startswith("A") for s in r.get("sites") or ()):
                    if drafts is None:
                        drafts = _drafts_text(docs)
                    needle = alnum(normalise(prepare_quote(r["quote"])))
                    why, label = whose(r, x["id"], bool(needle) and needle in drafts)
                if why:                     # K341: asked all the same; the answer is counted apart, with its reason
                    x["not_own"] = why
                    if label:
                        x["label"] = label
                    out["not_own"][why] = out["not_own"].get(why, 0) + 1
                    continue
            out["states"][x["state"]] = out["states"].get(x["state"], 0) + 1
            if x["state"] == "compared":
                out["verdicts"][x["verdict"]] = out["verdicts"].get(x["verdict"], 0) + 1
    return out


def _letters(text):
    """(Cyrillic letters, Latin letters) in `text`."""
    return len(_CYR.findall(text)), len(_LAT.findall(text))


def _other_script(quote, path, text, counts):
    """K341: True when the file's text cannot hold the quotation for want of letters of its script - it holds fewer of
    them than the quotation itself, and more of the other script than of that one (`counts` caches a file's)."""
    qc, ql = _letters(quote)
    if path not in counts:
        counts[path] = _letters(text)
    fc, fl = counts[path]
    need, have, rest = (qc, fc, fl) if qc >= ql else (ql, fl, fc)
    return have < need and rest > have


def _ask(quote, eid, paths, corp, indexed, nr, cfg, check, other=None, counts=None):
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
    answers, alien = [], []
    for p in rd:
        sub = corp.only([p])
        if _other_script(quote, p, sub.texts[0] if sub.texts else "", {} if counts is None else counts):
            alien.append(p)                 # K341: it cannot hold the words - never «not in it»
            continue
        v, _w, d = check(quote, sub)
        answers.append((v, p, d or ""))
    if not answers:
        orig = [q for q in paths if q not in indexed]
        x.update(state="another script", file=_rel(alien[0], cfg.root),
                 original=_rel(orig[0], cfg.root) if orig else "")
        return x
    v, p, d = best(answers)
    x.update(state="compared", verdict=v, file=_rel(p, cfg.root), detail="" if v in CLEAN else d,
             ocr=bool(corp.ocr_layer(p)), pictures=bool(corp.picture_pages(p)))
    if v in CLEAN:      # K388: every file that holds the words clean - the filing decision asks which the record holds
        x["held_by"] = [_rel(q, cfg.root) for vq, q, _dq in answers if vq in CLEAN]
    return x


def _answered(x):
    """K341: what the exhibit answered, in a few words."""
    if x.get("state") != "compared":
        return "not compared - %s" % x.get("state")
    return "the words are not in it" if x.get("verdict") == "NOT_FOUND" else "they differ - %s" % x.get("verdict")


def entry_text(x):
    """What one attached exhibit says of the quotation, in one line."""
    head = "Exhibit %s" % x["id"]
    st = x.get("state")
    why = x.get("not_own")
    if why == "another source":                                         # K341
        return ("⚪ %s: the quotation's own label names %s - not counted as this exhibit's quotation (asked all the "
                "same: %s); if it quotes an exhibit, write that exhibit's id in its label"
                % (head, "«%s»" % x["label"] if x.get("label") else "another source", _answered(x)))
    if why == "another row":
        return ("⚪ %s stands on another table row or list item than the quotation - not counted as its quotation "
                "(asked all the same: %s); put the exhibit it quotes on the quotation's own line" % (head, _answered(x)))
    if why:
        return ("⚪ %s: the words stand in the filed draft (tier A) - this note quotes the draft, not the exhibit; not "
                "counted as the exhibit's quotation (asked all the same: %s)" % (head, _answered(x)))
    if st == "another script":
        orig = x.get("original")
        return ("🟡 %s (`%s`): its text is in another script than the quotation's words - not compared (never «not in "
                "it»); %s" % (head, x["file"], "the original `%s` has no text krokai reads: read it by eye, or OCR it "
                              "into its PDF and run `check` again" % orig if orig else "compare the words with a copy "
                              "of the exhibit in their own language"))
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
    n = {"clean": 0, "differ": 0, "not in": 0, "not compared": 0, "not its own": 0}
    how = {}
    for x in entries:
        if x.get("not_own"):                                            # K341: counted apart, with its reason
            n["not its own"] += 1
            how[x["not_own"]] = how.get(x["not_own"], 0) + 1
        elif x["state"] != "compared":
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
    own = (" · not its own quotation %d (%s) - the exhibit beside it is not the source it quotes, counted apart"
           % (n["not its own"], _how(how, set(WHY)))) if n["not its own"] else ""
    return ["🟡 ATTACHED EXHIBITS, tiers A+B: %d NOT FOUND quotation(s) asked of the exhibit cited beside them - the "
            "words stand there %d · DIFFER %d%s · not in its text %d · not compared %d%s%s. Advisory, never the exit "
            "code; REPORT.md names each." % (len(att), n["clean"], n["differ"], " (%s)" % diff if diff else "",
                                             n["not in"], n["not compared"], " (%s)" % nc if nc else "", own)]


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
           "%d · not compared %d%s." % (len(att), summary.get("files_read", 0), n["clean"], n["differ"], n["not in"],
                                        n["not compared"], " · not its own quotation %d" % n["not its own"]
                                        if n["not its own"] else ""), ""]
    bad = [(r, x) for r, x in ents if not x.get("not_own") and not (x["state"] == "compared" and x["verdict"] in CLEAN)]
    order = {"compared": 0, "not read": 1, "another script": 2, "no text": 2, "no file": 3}
    bad.sort(key=lambda rx: (order.get(rx[1]["state"], 9), rx[1]["verdict"] == "NOT_FOUND",
                             _RANK.get(rx[1]["verdict"], 99)))
    for r, x in bad[:cap]:
        at = places_of(r, x["id"])                                      # K328: which use cites it
        md += ["* %s%s" % (entry_text(x), " - cited at %s" % ", ".join(at[:4]) if at else ""),
               "  > %s" % r["quote"][:220].replace("\n", " ")]
    if len(bad) > cap:
        md += ["* … and %d more (result.json: each row's «exhibit»)" % (len(bad) - cap)]
    mine = [(r, x) for r, x in ents if x.get("not_own")]
    if mine:                                                            # K341
        md += ["", "Not its own quotation: %d - the exhibit beside the quotation is not the source it quotes (%s). "
               "Each was asked all the same - a clean answer counts above - and its words were not there; it is "
               "counted here, never as «not in its text»." % (len(mine), "; ".join(
                   "%s %d" % (WHY[k], how[k]) for k in WHY if how.get(k))), ""]
        for r, x in mine[:cap // 2]:
            md += ["* %s" % entry_text(x), "  > %s" % r["quote"][:160].replace("\n", " ")]
        if len(mine) > cap // 2:
            md += ["* … and %d more (result.json: each row's «exhibit», «not_own»)" % (len(mine) - cap // 2)]
    return md + [""]
