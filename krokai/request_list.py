# -*- coding: utf-8 -*-
"""K390b2 (2026-12-16): the document request list - which documents the team asks for, and which have arrived.

WHY. A matter had its questionnaire (K390): what to ask the client, each answer with who said it. Nothing said which
documents the team asks for, in what form, and which have come in. Practices run that list as a checklist kept
received / missing, and the K389 agents saw the same failures at this step every time: a phone photo of part of a
document, a missing back side, a foreign document with no certified translation, a request that sat for weeks
unseen. The questionnaire's questions already name the documents that show them («shown by», `proof` in the kit) -
one data model, two answers: the questionnaire asks the facts, this list asks for the papers.

THE FILE. `client/REQUESTS.md` (casefile.json «requests» overrides), in the questionnaire's grammar: one block per
document between two lines krokai writes and never changes. Between them a PERSON writes the path of each file
received for it, one per line, relative to the matter - or one word: `none` (no such document exists), `unavailable`
(it cannot be had - the attorney decides what stands in its place) or `not-needed` (the attorney's decision for this
filing). «by:» says who wrote the lines: attorney, staff, client or agent.

    [answer passport]
    exhibits/client-documents/passport.pdf
    [end passport]
    by: staff

A link is never made by krokai: guessing it from a file's name or folder is the failure a list exists to stop, and
the evidence record (`.krokai/evidence.jsonl`, K374) is an append-only record of BYTES - a wrong link written there
could never be corrected. So the link lives here, where a person can fix it, and krokai checks it against the record.

THE STATES are derived on every run, never stored (a typed status rots). A line is missing; linked but not taken in
(no `evidence add` line for the file); received; received with something to finish (a text of mostly non-Latin letters
with no translation in the record, a translation recorded with no certificate file - 8 C.F.R. § 103.2(b)(3) asks for
the translator's certification, re-read 2026-12-16); waiting for a person (an agent wrote the lines); or closed by a
person's word. A defect - a link to no file, bytes changed since their record, a broken pair of lines - is red. Facts
about a received file are listed for a person, never graded: an image file (krokai reads no words in it), a PDF with
no text layer, picture pages. Accepting a document as good is a person's act: no state here says «accepted».

NO «REQUIRED». Which documents a filing needs is the attorney's decision: advising on «the correct documents and
evidence to submit» is what USCIS lists among the acts of attorneys and accredited representatives (USCIS, «Become an
Authorized Provider», re-read 2026-12-16). The list is the team's working material under the attorney, never text for
the client, and it says so in its header. A line is closed by a received file or by a person's word; nothing is
hidden because a questionnaire answer seems to make it unneeded (a wrong or empty answer would hide it in silence).

TWO MORE ROWS (K411, 2026-12-17). `instead: <path>` under `unavailable` (or `none`) names a file that stands in the
document's place, and is checked like a path. 8 C.F.R. § 103.2(b)(2) names what may stand there (secondary evidence;
where that cannot be had either, two or more affidavits; a record's absence shown by the authority's statement) - read
on eCFR's /current/ page 2026-12-17 (up to date as of 2026-12-15) and equal, word for word, to the K101b shelf's copy
of 2026-11-24 - and `krokai requests` prints it beside every `unavailable` line, with the Department of State's
civil-documents page by its address only: krokai never reads that page (on 2026-12-17 it answered jina, Page2AI and a
curl-like client with a Cloudflare challenge, Playwright with a proxy failure; a copy stored here would go stale, and a
page read at each run would need a «not read» state of its own). `returned: <path> - <reason>` keeps a file a person
sent back (a cut page, a missing side) with its reason: it counts as nothing and the line's state comes from its other
rows - a send-back is a record with its reason, never a state (the K390b practice report B02: tools record it as a
comment). Before K411 a path written under a word was read as the word's reason, and the file was never checked.

THE TEAM'S OWN CHECKS (K411b, 2026-12-17). A team weighs what came in against numbers of its own - a passport still
valid on a day the attorney names, five or six expert letters. Neither number is krokai's to set: 8 C.F.R. § 214.1(a)(3)
asks a passport valid six months past the period of stay of an admission, and only a valid one for an extension of stay
(eCFR /current/, read 2026-12-17) - which day a matter needs is the attorney's reading; the counts practices name differ
(five, six: the K390b practice report). So the team writes its numbers in casefile.json «request_checks» - {"passport":
{"valid_through": "2027-06-30", "note": "<why>"}, "niw-letters": {"at_least": 5}} - and krokai compares: a day with the
questionnaire answers that give the document's own last day (the kit's «ends»: every passport the client listed, each
before / on / after the team's day - answers, not the page: krokai reads no date off a passport), a number with the
received files under the line (files, not documents: a letter and its writer's CV may be two). Each comparison is a line
under «to look at» - never a state, never the exit code: a state from a count of files, or from an answer typed from
memory, would open or close a line wrongly. A setting krokai cannot read is red: a typo would switch a check off unseen.

THE CLIENT'S LANGUAGE (K411b). casefile.json «client_language» («ru») prints under each open line the kit's words for
its documents in that language (the kit's «client_text» block) - what the team sends the client - with the block's
note: who made the text, and whether a person who reads both languages has checked it. The file stays English and
unchanged: a text written into an append-only list would keep a corrected translation from ever reaching it.

THE DATA. The documents and their request data live in `petitions/_intake-kit.json` (revision 2): «form» (how the
team wants it), «for» (categories), «when» (printed, never evaluated), «lead» (gathered early, listed first), «from»
(client or team), «rule» (an address, only where the source was re-read). The criterion lines come from each
category's evidence slots by the questionnaire's own rule (a slot with a «question» and no «per»): a slot or a
document added to the data becomes a line with no code change. K377 part 2 (P3): a slot's «proof» names the kit's
criterion documents («criterion»: true) - listed under its criterion line (the anchor's, then each companion's «for
each <name>»), never lines of their own: one award's certificate per award, and the attorney decides the criteria.

The module is `request_list`, never `requests`: `currency.py` and `refresh.py` import the HTTP library `requests`,
and running the package folder as a script (the form AGENTS.md prescribes) puts that folder first on `sys.path` - a
module of that name would be imported instead of the library (K390b design record, decision 2; pinned)."""
from __future__ import annotations

import datetime
import io
import json
import os
import re

from . import __version__
from . import evidence as E
from . import questionnaire as Q

__all__ = ["DEFAULT_FILE", "HEAD", "lines_for", "render", "report", "make", "check", "report_lines"]

DEFAULT_FILE = "client/REQUESTS.md"
HEAD = "krokai document request list"
LINKERS = ("attorney", "staff", "client", "agent")
WORDS = ("none", "unavailable", "not-needed")
DECIDERS = ("attorney", "staff")                  # `not-needed` is the attorney's decision, written by the team
RESOLVED = ("received",) + WORDS
CAP = 20
DOCS_HEAD = "Documents krokai's data names for it - which of them the filing uses is the attorney's decision:"
_WORD =re.compile(r"^(none|unavailable|not-needed)\b[\s:.,;-]*(.*)$", re.I)
_BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
# K411: a row that names a file with its role - read wherever it stands in a block, before the word or the paths
_ROW = re.compile(r"^(instead|returned)\s*:\s*(.*)$", re.I)
_SEP = re.compile(r"\s+[-–—]\s+")                 # «<path> - <words>»: a dash with a space on each side
_EXT = re.compile(r"\.[A-Za-z0-9]{1,6}$")
IN_PLACE = ("none", "unavailable")                         # the words an `instead:` row may follow
STATE_PAGE = ("https://travel.state.gov/content/travel/en/us-visas/"
              "Visa-Reciprocity-and-Civil-Documents-by-Country.html")
# K411: 8 C.F.R. § 103.2(b)(2)(i) and (ii) in close paraphrase, read on eCFR 2026-12-17 (the docstring says how). The
# attorney decides; a line never says which step a matter takes, and the State page's address is all krokai knows of it.
LADDER = ("%s: 8 C.F.R. § 103.2(b)(2) (eCFR, up to date as of 2026-12-15) names what may stand in the place of a "
          "document that does not exist or cannot be obtained - secondary evidence, such as church or school records; "
          "where that cannot be had either, two or more sworn or affirmed affidavits by persons who are not parties to "
          "the petition and have direct personal knowledge of the event and circumstances. Which of them the filing "
          "uses is the attorney's decision; each file goes under its line as `instead: <path>`.")
LADDER_ABSENT = ("8 C.F.R. § 103.2(b)(2)(ii): a record that does not exist is shown by an original written statement "
                 "on government letterhead from the relevant authority, giving the reason and whether similar records "
                 "of the time and place are available (or by evidence of repeated good-faith attempts to get it); no "
                 "such statement is asked where the Department of State's Foreign Affairs Manual says that kind of "
                 "document generally does not exist. The Department of State's «U.S. Visa: Reciprocity and Civil "
                 "Documents by Country» (krokai did not read it): " + STATE_PAGE)
UNREAD_ROW = ("%s: the row «%s» under «%s» names a file on disk and is read as the word's reason - a file that stands "
              "in the document's place is written `instead: <path>`")
# K411b: the team's own checks and the client's language, both in casefile.json (the docstring says why there)
CHECKS = "request_checks"
CLIENT_LANGUAGE = "client_language"
CHECK_KEYS = ("valid_through", "at_least", "note")
CHECKS_SHAPE = ('{"<line id>": {"valid_through": "YYYY-MM-DD", "at_least": <a whole number>, "note": "<why, in the '
                'team\'s words>"}}')
FILES_NOT_DOCS = ("krokai counts files, not documents (one document may be several files, one file several documents): "
                  "a person counts")


# ============================================================================================ the lines
def _shows(kit, cat):
    """{document id: [question ids whose «proof» names it]} for this category's questions."""
    singles, groups = Q.expected(Q.build(kit, cat))
    out = {}
    for qid, q in singles.items():
        for d in q.get("proof") or ():
            out.setdefault(d, []).append(qid)
    for g, (_gq, fields) in groups.items():
        for fid, f in fields.items():
            for d in f.get("proof") or ():
                out.setdefault(d, []).append("%s-N-%s" % (g, fid))
    return out


def lines_for(kit, cat):
    """The request lines of one category, in file order: the kit's documents asked in this category (lead ones
    first), then one line per evidence slot that the questionnaire asks about (a «question» and no «per»)."""
    from .slots import holders, slots_of
    cid = (cat or {}).get("id")
    shows = _shows(kit, cat)
    docs = []
    for d in kit.get("documents") or ():
        if d.get("criterion"):
            continue                    # K377 part 2: named on the criterion line of each slot whose «proof» lists it
        if d.get("for") is not None and cid not in d["for"]:
            continue
        docs.append({"id": d["id"], "label": d["label"], "kind": "document", "form": d.get("form"),
                     "when": d.get("when"), "lead": bool(d.get("lead")), "from": d.get("from") or "client",
                     "rule": d.get("rule"), "shows": shows.get(d["id"], []), "gatherer": None,
                     "since": d.get("since")})
    out = [x for x in docs if x["lead"]] + [x for x in docs if not x["lead"]]
    for crid, c in holders(cat):                      # K439c6: the criteria, then the one-time route's own slots
        sl = slots_of(cat, crid)
        for s in sl:
            if not s.get("question") or s["kind"] != "anchor":
                continue
            qid = "crit-%s-%s" % (crid, s["id"])
            named = _named_docs(kit, s, sl)
            label = "%s - %s" % (c.get("label") or crid, s.get("label") or s["id"])
            out.append({"id": qid, "label": label if named else "%s: the documents the answer to %s names"
                                                                   % (label, qid),
                        "kind": "criterion", "form": None, "when": None, "lead": False, "from": "team",
                        "rule": None, "shows": [qid], "gatherer": s.get("gatherer"), "docs": named,
                        "doc_ids": _named_ids(s, sl),           # K411b: their words in the client's language
                        "doc_joined": _named_joined(s, sl)})    # K440r2: documents a companion brought later
            if s.get("since"):                         # K439c6: a line added after older lists were made - 🟡
                out[-1]["since"] = s["since"]
    return out


ONE_DOC_DO = ("%s: a file that is also this line's record - write its path here too (one document, read for two "
              "questions; krokai links no file itself); the other records: the team obtains each, `krokai evidence "
              "add` it and writes its path here")


def _one_document_partners(cat):
    """K440f2 (K440e D10): {criterion line id: [the earlier such lines' ids]} for the lines whose anchor carries the
    `one-document` check (K440f: one diploma answers the base's degree and the academic record)."""
    from .slots import holders, slots_of
    seen, out = [], {}
    for crid, _c in holders(cat):
        for s in slots_of(cat, crid):
            if s.get("question") and s["kind"] == "anchor" and "one-document" in (s.get("checks") or ()):
                qid = "crit-%s-%s" % (crid, s["id"])
                out[qid] = list(seen)
                seen.append(qid)
    return out


MISSING_DO = {"client": "ask the client for it; once a file comes, `krokai evidence add` it and write its path here",
              "team": "the team obtains it; once it is on disk, `krokai evidence add` it and write its path here"}
SAME_DOC_DO = ("%s: a file there that is also this line's document - write its path here too (one document, read for "
               "each line that asks it; what each line reads in it is the attorney's reading; krokai links no file "
               "itself); the other records: %s")
SAME_DOC_REST = {"client": "ask the client for each; once a file comes, `krokai evidence add` it and write its path here",
                 "team": "the team obtains each, `krokai evidence add` it and writes its path here"}


def _same_document_groups(kit, lines):
    """K440i3 (K440h D7): [[line ids in file order]] - a kit document's own line and every criterion line that names a
    document declared «same_as» it (one employer's letter answers the work section's line, the NIW base's job and the
    ten years); only groups of two lines or more."""
    out = []
    for d in kit.get("documents") or ():
        if not isinstance(d, dict) or not d.get("same_as"):
            continue
        grp = [ln["id"] for ln in lines if (ln["kind"] == "document" and ln["id"] == d["same_as"])
               or (ln["kind"] == "criterion" and d["id"] in (ln.get("doc_ids") or ()))]
        if len(grp) > 1:
            out.append(grp)
    return out


def _named_ids(anchor, slots):
    """K411b: the kit document ids a criterion line names - `_named_docs`' order, each once."""
    out = list(anchor.get("proof") or ())
    for o in slots:
        if o["kind"] == "companion":
            out += list(o.get("proof") or ())
    return list(dict.fromkeys(out))


def _named_joined(anchor, slots):
    """K440r2 (K440q D13): {kit document id: the kit revision a companion's «joined» names} for the documents a
    criterion line names only through companions that joined the category's line later - the anchor's own documents
    and those of a companion with no «joined» are no newcomers. Measured by K440r on K440p's NIW sample: a revision-31
    request list read byte-identical after NIW's membership gained the association's rules and its own pages; both kit
    documents are older than 31 (EB-1A asked them first), so their own «since» said nothing."""
    old = set(anchor.get("proof") or ())
    for o in slots:
        if o["kind"] == "companion" and not isinstance(o.get("joined"), int):
            old.update(o.get("proof") or ())
    out = {}
    for o in slots:
        if o["kind"] == "companion" and isinstance(o.get("joined"), int) and not isinstance(o["joined"], bool):
            for d in o.get("proof") or ():
                if d not in old:
                    out[d] = min(out.get(d, o["joined"]), o["joined"])
    return out


def _named_docs(kit, anchor, slots):
    """K377 part 2 (P3): the documents a criterion line names - its anchor's «proof», then each companion's, «for each
    <the name it binds by>» or «for each <anchor>» - as «label - form» from the kit. An id the kit lacks is printed as
    it stands, named, never dropped. One line per anchor: the documents are listed, not given lines of their own (an
    award's certificate is one per award; the attorney decides which criteria the filing argues)."""
    kd = {d.get("id"): d for d in kit.get("documents") or () if isinstance(d, dict)}

    def one(did, per=None):
        d = kd.get(did)
        what = ("%s - %s" % (d["label"], d["form"]) if d.get("form") else d["label"]) if d else (
            "%s (not a document of the intake kit)" % did)
        if d and d.get("rule"):
            what += " (rule: %s)" % d["rule"]     # K377c: an NIW experience letter's contents rest on 204.5(g)(1)
        return "for each %s: %s" % (per, what) if per else what
    out = [one(x) for x in anchor.get("proof") or ()]
    for o in slots:
        if o["kind"] != "companion" or not o.get("proof"):
            continue
        b = next((a for a in anchor.get("attrs") or () if a.get("id") == o.get("per")), None)
        # K440c5: a companion bound to nothing (per: matter) is asked once - never «for each <anchor>»
        per = (b.get("noun") or b["id"]) if b else None if o.get("per") == "matter" else anchor["id"]
        # K439g: a published item's passage is shown by the item's own copy - a document the anchor names already is
        # not named again «for each <anchor>»
        out += [one(x, per) for x in o["proof"] if x not in (anchor.get("proof") or ())]
    return out


def _meta(ln):
    bits = ["from the client" if ln["from"] == "client" else "the team obtains it"]
    if ln.get("gatherer"):
        bits.append("collected by: %s" % ln["gatherer"])
    if ln.get("when"):
        bits.append("when: %s" % ln["when"])
    if ln.get("form"):
        bits.append("wanted as: %s" % ln["form"])
    if ln.get("rule"):
        bits.append("rests on: %s" % ln["rule"])
    if ln.get("shows"):
        bits.append("shows: %s" % ", ".join(ln["shows"]))
    return "(%s)" % " · ".join(bits)


def _block(ln):
    head = ["### %s · %s" % (ln["id"], ln["label"]), _meta(ln)]
    if ln.get("docs"):
        head += [DOCS_HEAD] + ["- %s" % x for x in ln["docs"]]
    return head + ["[answer %s]" % ln["id"], "", "[end %s]" % ln["id"], "by:", ""]


def render(kit, cat, lines, today=None, only=None, heading=None):
    """The request list's text (LF line ends). `only`: the ids to write (an update); `heading`: the update's heading."""
    day = today or datetime.date.today().isoformat()
    out = []
    if only is None:
        out += ["# Document request list", "",
                "%s · intake kit revision %d · category %s (%s) · made %s by krokai %s"
                % (HEAD, kit["revision"], cat["id"], cat.get("title") or cat["id"], day, __version__), "",
                "This list is the team's working material under the attorney. Which documents the matter asks for is "
                "the attorney's decision: the list is neither advice to the client nor a list of USCIS's rules.", "",
                "How to fill it in:",
                "- Between a document's [answer ...] line and its [end ...] line, write the path of each file received "
                "for it, one per line, relative to the matter folder (for example "
                "exhibits/client-documents/passport.pdf). Never change those two lines.",
                "- A file counts once `krokai evidence add` has recorded it. krokai links no file to a line by itself: "
                "a person writes the link.",
                "- Instead of paths, one word: none (no such document exists), unavailable (it cannot be had - the "
                "attorney decides what stands in its place) or not-needed (the attorney's decision for this filing). "
                "A reason may follow it.",
                "- A file that stands in a document's place, under none or unavailable: one row per file, "
                "`instead: <path>` - 8 C.F.R. § 103.2(b)(2) names what may stand there, and `krokai requests` prints it "
                "beside each unavailable line.",
                "- A file a person sends back (a cut page, a missing side): change its row to "
                "`returned: <path> - <what was wrong>` instead of deleting it. The line stays open and keeps the reason.",
                "- Under each block, «by:» names who wrote the lines: attorney, staff, client or agent. Lines an agent "
                "wrote wait until a person confirms them.",
                "- Every document is wanted as %s, unless its line says more." % kit.get(
                    "request_form", "a readable copy of the whole document"),
                "- This file names the client's documents. It stays in the matter: run `krokai gate` on any part of "
                "it before it goes to another tool or AI.",
                "- `krokai requests` prints each line's state, read from the evidence record and the files on disk.",
                ""]
    else:
        out += ["", "## %s" % (heading or "Added by krokai"), "",
                "%s · intake kit revision %d · category %s · added %s by krokai %s"
                % (HEAD, kit["revision"], cat["id"], day, __version__), ""]
    parts = (("Gather early", [x for x in lines if x["kind"] == "document" and x["lead"]], None),
             ("Documents", [x for x in lines if x["kind"] == "document" and not x["lead"]], None),
             ("Documents for the criteria", [x for x in lines if x["kind"] == "criterion"],
              "One line per evidence slot of krokai's category data that the questionnaire asks about. Which criteria "
              "the petition argues is the attorney's decision."))
    for title, items, note in parts:
        items = [x for x in items if only is None or x["id"] in only]
        if not items:
            continue
        out += ["## %s" % title, ""]
        if note and only is None:
            out += [note, ""]
        for ln in items:
            out += _block(ln)
    return "\n".join(out).rstrip("\n") + "\n"


# ============================================================================================ reading a block
def _entries(text):
    """One block's rows: {word, reason, paths, instead, returned, under_word}. K411: an `instead:` or a `returned:` row
    is taken out wherever it stands (the text after its colon, split against the disk later); the rest reads as before
    - a word on the first row closes the line and its reason runs on over the next rows, or else each row is a path."""
    rows, instead, returned = [], [], []
    for ln in text.split("\n"):
        s = _BULLET.sub("", ln.strip()).strip().strip("`\"'<>").strip()
        if not s:
            continue
        m = _ROW.match(s)
        if m:
            (instead if m.group(1).lower() == "instead" else returned).append(m.group(2).strip())
            continue
        rows.append(s)
    out = {"word": None, "reason": "", "paths": [], "instead": instead, "returned": returned, "under_word": []}
    if not rows:
        return out
    m = _WORD.match(rows[0])
    if m:
        out.update(word=m.group(1).lower(), reason=" ".join([m.group(2).strip()] + rows[1:]).strip(),
                   under_word=[x for x in [m.group(2).strip()] + rows[1:] if x])
    else:
        out["paths"] = rows
    return out


def _on_disk(p, root):
    return bool(p) and os.path.isfile(E.absp(p.replace("\\", "/"), root))


def _split_row(raw, root):
    """K411: the text of an `instead:` / `returned:` row -> (path, words). A text that names a file on disk whole is a
    path; else the first « - » whose left part names a file on disk, else the first whose left part ends in a file
    extension, else the first « - » - a returned file is often gone from disk, and Windows names a copy «<name> - Copy»."""
    s = raw.strip().strip("`\"'<>").strip()
    cands = [(s[:m.start()].strip().strip("`\"'<>").strip(), s[m.end():].strip()) for m in _SEP.finditer(s)]
    if not cands or _on_disk(s, root):
        return s, ""
    for p, w in cands:
        if _on_disk(p, root):
            return p, w
    for p, w in cands:
        if _EXT.search(p):
            return p, w
    return cands[0]


def _check_link(raw, ln, ctx):
    """One linked file - a path row, or the path of an `instead:` row - against the evidence record and the disk
    (K411: factored out of `report`, word for word). Returns (its path relative to the matter, "defect" | "open" |
    "finish" | "ok", the words for it); the facts a person weighs go to ctx["look"]."""
    root = ctx["root"]
    p = E.absp(raw.replace("\\", "/"), root)
    r = E.rel(p, root)
    k = os.path.normcase(p)
    ctx["linked_at"].setdefault(k, []).append(ln["id"])
    if not os.path.isfile(p):
        g = ctx["gone"].get(k)
        return r, "defect", "%s - no such file%s" % (r, (" (the record says it was removed: %s)" % g.get("why"))
                                                       if g else "")
    e = ctx["live"].get(k)
    named = (ctx.get("certs") or {}).get(k) if e is None else None
    if named:
        # 🔴 K378c (finding (f)): a certificate is an attribute of its translation's derive line, never a file of its
        # own - before, this line asked to take in a certificate the record already held («linked, not taken in»)
        from .translations import certificate_state
        t = named[0]
        if certificate_state(t, root) != "ok":
            return r, "defect", ("%s - the translator's certificate of %s CHANGED since its derive line (line %d) "
                                 "recorded it: restore its bytes, or record the translation again with this "
                                 "certificate" % (r, t["path"], t["_first"]))
        ctx["look"].append("%s: %s - the translator's certificate of %s (recorded on its derive line, line %d)"
                           % (ln["id"], r, ", ".join(x["path"] for x in named), t["_first"]))
        return r, "ok", ""
    if e is None:
        where = "" if E._inside(p, ctx["dirs"]) else (" - it stands outside every exhibits folder; evidence is "
                                                      "recorded only there")
        return r, "open", "%s - linked, not taken in%s: %s" % (r, where, _evidence_add(r, ln))
    how = _bytes_changed(e, p)
    if how:
        return r, "defect", ("%s - CHANGED since its record (line %d: %s): restore the bytes received, or record the "
                             "removal (`krokai evidence delete`) and take the new file in" % (r, e["_first"], how))
    for f in _file_facts(p, ctx["cache"]):
        ctx["look"].append("%s: %s - %s" % (ln["id"], r, f))
    if (ctx.get("ids") or {}).get(k):
        # K403: the join - this request's document is the exhibit the record names (`evidence add --exhibit`)
        ctx["look"].append("%s: %s - exhibit %s in the evidence record" % (ln["id"], r, ctx["ids"][k]))
    if e["event"] == "derive" and e.get("kind") == "translation":
        if not e.get("certificate"):
            return r, "finish", ("%s - a translation recorded with no certificate file (8 C.F.R. § 103.2(b)(3) asks "
                                 "for the translator's certification)" % r)
        # 🔴 K378c (K378b V2): the certificate's file state from the one function `evidence` reads - a certificate
        # changed or gone read «ok» here while `evidence` named it
        from .translations import reading, look_lines
        got = reading(e, root, ctx.get("cache"))
        if got["certificate_state"] != "ok":
            return r, "defect", ("%s - its translator's certificate %s %s since its derive line (line %d) recorded it: "
                                 "restore its bytes, or record the translation again with the certificate" % (
                                     r, e["certificate"], "is GONE" if got["certificate_state"] == "missing"
                                     else "CHANGED", e["_first"]))
        for x in look_lines(got):
            ctx["look"].append("%s: %s - %s" % (ln["id"], r, x))
        return r, "ok", ""
    if e["event"] == "derive":
        return r, "ok", ""
    from .translations import stated, need, unlinked_text
    u = (ctx.get("unlinked") or {}).get(k)
    if u is not None:
        # 🔴 K378e (D11): a translation taken in as an original - its passes count as the client's own document and no
        # certificate is asked of it until a person records it as derived (the words `krokai evidence` prints)
        return r, "finish", "%s - %s" % (r, unlinked_text(u))
    # 🔴 K378d (D10): a person's statement of the original's language and its letters - the one rule `krokai evidence
    # text` reads (`translations.need`); a statement its letters contradict is named and closes nothing
    codes, sline, _sat = stated(e)
    needs, _how, doubt = need(codes, _text_of(p, ctx["cache"]))
    if doubt:
        ctx["look"].append("%s: %s - %s (line %s)" % (ln["id"], r, doubt, sline))
    if needs:
        tr = ctx["translations"].get(e["sha256"]) or []
        us = (ctx.get("unlinked_of") or {}).get(k) or []
        if not tr and us:
            return r, "finish", "%s - %s, and no translation of it is in the record - %s reads as one, %s" % (
                r, "a text of mostly non-Latin letters" if not codes or doubt else "its language is stated as %s (line "
                "%d)" % (",".join(codes), sline), us[0]["path"], unlinked_text(us[0]))
        if not tr:
            return r, "finish", ("%s - %s, and no translation of it is in the record: `krokai evidence derive <the "
                                 "translation> --from %s --kind translation --language <xx> --certificate <its "
                                 "certificate> --apply`" % (r, "a text of mostly non-Latin letters" if not codes or doubt
                                                            else "its language is stated as %s (line %d)"
                                                            % (",".join(codes), sline), r))
        if not [t for t in tr if t.get("certificate")]:
            return r, "finish", "%s - its translation %s is recorded with no certificate file" % (
                r, ", ".join(t["path"] for t in tr))
    return r, "ok", ""


def _non_latin(text):
    """True when the text holds at least `readers.NON_LATIN_MIN` letters and fewer than half are Latin - one home since
    K392 (`readers.non_latin`, which `krokai evidence text` reads too)."""
    from .readers import non_latin
    return non_latin(text)


def _bytes_changed(e, p):
    """How the file at `p` differs from its record entry `e`, or None when it is as recorded (the size and the time
    first, the sha256 only when the time moved - as `krokai check` does, evidence.py says why)."""
    st = os.stat(p)
    if e.get("size") is not None and st.st_size != e["size"]:
        return "size %d, recorded %d" % (st.st_size, e["size"])
    if e.get("size") is None or st.st_mtime_ns != e.get("mtime_ns"):
        now = E.sha256_file(p)
        if now != e["sha256"]:
            return "sha256 %s…, recorded %s…" % (now[:12], e["sha256"][:12])
    return None


def _file_facts(p, cache):
    """Facts about a received file a person weighs - never a verdict, never the exit code."""
    from .readers import IMAGE_EXT, pdf_text_verdict, picture_pages, picture_pages_cell, lookalike_pages
    out = []
    ext = os.path.splitext(p)[1].lower()
    if ext in IMAGE_EXT:
        out.append("an image file: krokai reads no words in it - a person looks at it (the whole page, every side, "
                   "readable)")
    elif ext == ".pdf":
        try:
            dead, why = pdf_text_verdict(p, cache)
        except Exception:                                                            # noqa: BLE001
            dead, why = False, ""
        if dead:
            out.append("a PDF with no text layer (%s): krokai reads no words in it - a person looks at it" % why)
        try:
            pics = picture_pages(p, cache)
        except Exception:                                                            # noqa: BLE001
            pics = None
        if pics and pics.get("flagged") and not dead:
            out.append("picture pages: %s - krokai reads no words there" % picture_pages_cell(pics))
        try:
            look = lookalike_pages(p, cache)
        except Exception:                                                            # noqa: BLE001
            look = None
        if look and look.get("flagged") and not dead:                   # K392: a Cyrillic page OCRed in Latin shapes
            out.append("Latin look-alikes on %s - its text layer reads as another script's letters in Latin shapes (%s): "
                       "a person compares the page image with that text and has the OCR run again in the page's "
                       "language" % (picture_pages_cell(look), look["flagged"][0][1]))
    return out


def _text_of(p, cache):
    from .readers import IMAGE_EXT, read_any
    if os.path.splitext(p)[1].lower() in IMAGE_EXT:
        return ""
    try:
        return read_any(p, cache) or ""
    except Exception:                                                                # noqa: BLE001
        return ""


# ============================================================================================ the team's checks (K411b)
def settings(cfg, lines):
    """K411b: (the team's checks {line id: {valid_through, at_least, note}}, the client's language or None, problems)
    from casefile.json. Nothing set reads as before: ({}, None, [])."""
    probs, checks = [], {}
    raw = cfg.get(CHECKS)
    ids = {ln["id"] for ln in lines}
    if raw not in (None, {}):
        if not isinstance(raw, dict):
            probs.append("casefile.json «%s» is an object: %s" % (CHECKS, CHECKS_SHAPE))
            raw = {}
        for lid, spec in raw.items():
            if lid.startswith("_"):
                continue
            w = "casefile.json «%s» %s" % (CHECKS, lid)
            if lid not in ids:
                probs.append("%s: no line of this list has this id - the check would never run" % w)
                continue
            if not isinstance(spec, dict):
                probs.append("%s: an object - %s" % (w, CHECKS_SHAPE))
                continue
            one = {}
            for k, v in spec.items():
                if k.startswith("_"):
                    continue
                if k not in CHECK_KEYS:
                    probs.append("%s: «%s» is no key it reads - %s" % (w, k, ", ".join(CHECK_KEYS)))
                elif k == "valid_through":
                    t, why = Q._date(v.strip()) if isinstance(v, str) else (None, "not words")
                    if why or len(t) < 3:
                        probs.append("%s: «valid_through» takes a day, YYYY-MM-DD" % w)
                    else:
                        one[k] = v.strip()
                elif k == "at_least":
                    if isinstance(v, bool) or not isinstance(v, int) or v < 1:
                        probs.append("%s: «at_least» is a whole number, 1 or more" % w)
                    else:
                        one[k] = v
                elif not isinstance(v, str) or not v.strip() or len(v) > Q.ASK_CAP:
                    probs.append("%s: «note» is words, at most %d characters" % (w, Q.ASK_CAP))
                else:
                    one[k] = v.strip()
            if "valid_through" not in spec and "at_least" not in spec:
                probs.append("%s: it sets neither valid_through nor at_least" % w)
            elif "valid_through" in one or "at_least" in one:
                checks[lid] = one
    lang, code = cfg.get(CLIENT_LANGUAGE), None
    if lang not in (None, ""):
        if isinstance(lang, str) and Q.LANG.match(lang.strip().lower()):
            code = lang.strip().lower()
        else:
            probs.append("casefile.json «%s» takes the code of the language the client reads - ru, uk, es"
                         % CLIENT_LANGUAGE)
    return checks, code, probs


def _compare(v, day):
    """One questionnaire date answer against the team's day (y, m, d): (word, words) - before / on / after it, the
    same year or month (the answer gives no day), unknown, or no date krokai reads."""
    s = (v or "").strip()
    if s.lower() in Q.TOKENS:
        return "unknown", s
    t, why = Q._date(s)
    if why:
        return "unread", "«%s» (no date krokai reads)" % s
    k = len(t)
    if t != day[:k]:
        return ("before", "%s (before it)" % s) if t < day[:k] else ("after", "%s (after it)" % s)
    if k == 3:
        return "on", "%s (the day itself)" % s
    return "same", "%s (the same %s - a person reads the day)" % (s, "year" if k == 1 else "month")


def _date_check(ln, spec, qa, kit):
    """K411b: the team's day for a line against the questionnaire answers that give its document's own last day (the
    kit's «ends», every entry of the group). (the item's record, the line «to look at» prints)."""
    day_s = spec["valid_through"]
    day = tuple(int(x) for x in day_s.split("-"))
    doc = next((d for d in kit.get("documents") or () if isinstance(d, dict) and d.get("id") == ln["id"]), None)
    ends = (doc or {}).get("ends") if ln["kind"] == "document" else None
    found, src = [], "no-data"
    if not ends:
        tail = ("krokai's data names no questionnaire answer that gives this document's own last day: a person reads it "
                "on the document")
    elif qa is None:
        src, tail = "no-questionnaire", "the matter has no questionnaire: a person reads the day on the document"
    else:
        g, f = Q.ENDS.match(ends).groups()
        rx = re.compile(r"^%s-(\d+)-%s$" % (re.escape(g), re.escape(f)))
        hits = sorted((int(m.group(1)), aid, (a.get("text") or "").strip()) for aid, a in qa.items()
                      for m in (rx.match(aid),) if m and (a.get("text") or "").strip())
        if not hits:
            src, tail = "no-answer", ("the questionnaire holds no answer for %s: a person reads the day on the document"
                                      % ends)
        else:
            src, bits = "questionnaire", []
            for _n, aid, v in hits:
                word, words = _compare(v, day)
                found.append({"answer": aid, "value": v, "says": word})
                bits.append("%s %s" % (aid, words))
            tail = ("the questionnaire: %s. Answers, not the document's page: a person reads the day on each one "
                    "received" % "; ".join(bits))
    note = "; the team's note: %s" % spec["note"] if spec.get("note") else ""
    return ({"kind": "date", "set": day_s, "note": spec.get("note") or "", "source": src, "found": found},
            "%s: the team's day %s (casefile.json «%s»%s) - %s" % (ln["id"], day_s, CHECKS, note, tail))


def _count_check(ln, spec, received, linked, word):
    """K411b: the team's number for a line against the received files under it (path rows, not `instead:`).
    (the item's record, the line «to look at» prints)."""
    note = "; the team's note: %s" % spec["note"] if spec.get("note") else ""
    return ({"kind": "count", "set": spec["at_least"], "note": spec.get("note") or "", "received": received,
             "linked": linked, "word": word or None},
            "%s: the team's number %d (casefile.json «%s»%s) - %d received file%s under the line%s%s; %s"
            % (ln["id"], spec["at_least"], CHECKS, note, received, "" if received == 1 else "s",
               " (%d linked)" % linked if linked != received else "",
               " · the line is closed by «%s»" % word if word else "", FILES_NOT_DOCS))


def _client_text(kit, ln, code):
    """K411b: the kit's words in the client's language for a line - its own document, or each kit document a criterion
    line names: [{doc, label, form}]; [] with no language set."""
    words = (((kit.get("client_text") or {}).get(code) or {}).get("documents") or {}) if code else {}
    ids = [ln["id"]] if ln["kind"] == "document" else (ln.get("doc_ids") or [])
    return [{"doc": d, "label": words[d]["label"], "form": words[d].get("form") or ""} for d in ids if d in words]


# ============================================================================================ the report
def _answers(cfg):
    """The questionnaire's answers {id: {"text", ...}} - None when the matter has no questionnaire."""
    p = Q._path(cfg, None)
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as fh:
        return Q.parse(fh.read().decode("utf-8-sig", errors="replace"))["answers"]


def _written(cfg, qa=False):
    """The questionnaire's answered ids, a group field as «g-N-f» - None when the matter has no questionnaire. `qa`:
    its answers, when the caller has read them (K411b)."""
    answers = _answers(cfg) if qa is False else qa
    if answers is None:
        return None
    out = set()
    for aid, a in answers.items():
        if not a.get("text"):
            continue
        out.add(aid)
        m = Q._ENTRY.match(aid)
        if m:
            out.add("%s-N-%s" % (m.group(1), m.group(3)))
    return out


def _evidence_add(rel_path, ln):
    origin = "client" if ln["from"] == "client" else "<client | third-party | agent>"
    return "`krokai evidence add %s --origin %s --received <YYYY-MM-DD> --apply`" % (rel_path, origin)


# 🔴 K380f (design K380b D11, 2026-12-22): a line's count said how many letter files came in - never how many of them
# anyone registered in the support-letters register (`krokai letters`), the record of who signed each and how it came.
# One count beside the line's own, where its files belong to letters the register knows (registered, or named as a
# letter and not registered) - silent elsewhere; never a state, never the exit code, never a block per letter.
def _letter_files(cfg):
    """({normcase path: (id, "registered" | "candidate")}, None), or ({}, why) when the register cannot be read."""
    try:
        from .run import draft_docs
        from .letter_register import file_letters
        return file_letters(cfg, draft_docs(cfg, unread=[])), None
    except Exception as exc:                                  # noqa: BLE001 - a reading list never stops the list
        return {}, type(exc).__name__


def _letters_words(d):
    """«of these N files, n are registered support statements (krokai letters)» - and the ones named as letters that
    nobody registered."""
    n, m, f = d["registered"], d["not_registered"], d["files"]
    s = "of these %d file%s, %d %s registered support statement%s" % (f, "" if f == 1 else "s", n,
                                                                       "is a" if n == 1 else "are", "" if n == 1 else "s")
    if m:
        s += "; %d belong%s to letters named as letters, not registered" % (m, "s" if m == 1 else "")
    return s + " (krokai letters)"


def report(cfg, parsed, kit, cat):
    """The request list against the evidence record and the disk: a dict (`check` prints it; `--json` gives it whole).
    Each line is an item in the shape `krokai next` will gather (K401): id, stage, state, blocks_filing, who, count,
    what, do."""
    root = cfg.root
    dirs = [cfg.abs(d) for d in cfg["exhibits"]]
    lines = lines_for(kit, cat)
    ids = {ln["id"] for ln in lines}
    ans = parsed["answers"]
    defects = list(parsed["problems"])
    checks, code, set_probs = settings(cfg, lines)           # K411b: casefile.json - line 0, printed without a line
    defects += [(0, p) for p in set_probs]
    for aid, a in sorted(ans.items(), key=lambda kv: kv[1]["line"]):
        if aid not in ids:
            defects.append((a["line"], "%s: no line of this list has this id" % aid))
    # 🔴 K396d: a line krokai's kit added after this file was made («since» newer than the revision its header names)
    # was never listed here - 🟡, never «lines this file lacks» (exit 1, and `close --filing` [14] gates it on every
    # request list made before the kit grew); a file naming no revision keeps the old reading (K380f's rule)
    rev = parsed.get("revision")
    absent = [ln for ln in lines if ln["id"] not in ans]
    later_blocks = [ln["id"] for ln in absent if isinstance(ln.get("since"), int) and isinstance(rev, int)
                    and rev < ln["since"]]
    missing_blocks = [ln["id"] for ln in absent if ln["id"] not in later_blocks]
    # 🔴 K439m2 (K439l2 D9): a criterion line names the kit's documents from its slots' «proof»; a document the kit added
    # to a line after this file was made stood nowhere in it - the line's id is the same, so no block was missing:
    # measured on sample 08's copy, a revision-15 list kept the scholarly articles' venue described through judging's
    # document and named no publisher's page. 🟡, never the exit code; a file naming no revision is not read for it
    kd = {d.get("id"): d for d in kit.get("documents") or () if isinstance(d, dict)}
    later_docs = []
    for ln in lines:
        if ln["kind"] != "criterion" or ln["id"] not in ans or not isinstance(rev, int):
            continue
        # K440r2: or a kit document older than the file that a companion brought to this line later («joined»)
        new = [kd[d]["label"] for d in ln.get("doc_ids") or ()
               if d in kd and ((isinstance(kd[d].get("since"), int) and rev < kd[d]["since"])
                               or rev < ((ln.get("doc_joined") or {}).get(d) or 0))]
        if new:
            later_docs.append((ln["id"], new))
    events, bad = E.read(root)
    live, deleted, fold_bad = E.fold(events or [], root)
    record_problems = ["line %d: %s" % (n, why) for n, why in sorted(bad + fold_bad)]
    gone = {E._key(x["path"], root): x for x in deleted}
    translations = {}
    for e in live.values():
        if e["event"] == "derive" and e.get("kind") == "translation":
            translations.setdefault(e.get("of"), []).append(e)
    qa = _answers(cfg)
    written = _written(cfg, qa)
    linked_at, returned_at = {}, set()
    items, look, ladder = [], [], []
    ctx = {"root": root, "dirs": dirs, "live": live, "gone": gone, "translations": translations, "cache": cfg.cache,
           "linked_at": linked_at, "look": look, "ids": E.exhibit_ids(live)}
    from .translations import certificates
    ctx["certs"] = certificates(live, root)              # K378c (D6): the record's certificates, one function
    # 🔴 K378e (D11): originals that read as translations - the rows and words `krokai evidence` / `evidence text` print
    unl = E.unlinked(live, root, dirs)
    ctx["unlinked"] = {E._key(u["path"], root): u for u in unl}
    ctx["unlinked_of"] = {}
    for u in unl:
        if u.get("original"):
            ctx["unlinked_of"].setdefault(E._key(u["original"], root), []).append(u)
    partners = _one_document_partners(cat)                              # K440f2 (K440e D10)
    same = _same_document_groups(kit, lines)                            # K440i3 (K440h D7)
    letter_files, letter_why = _letter_files(cfg)                       # K380f (D11)
    if letter_why:
        look.append("the letters register could not be read (%s) - no line counts its letters; `krokai letters` "
                    "names what it holds" % letter_why)
    for ln in lines:
        a = ans.get(ln["id"])
        if a is None:
            continue
        n = a["line"]
        who_wrote = [b.lower() for b in a["by"]]
        ent = _entries(a["text"])
        word, reason, paths = ent["word"], ent["reason"], ent["paths"]
        notes, dfx, files, open_paths, to_finish, instead, returned, mine = [], [], [], [], [], [], [], set()
        kinds, path_kinds = [], []                      # K411b: each linked file's kind - the team's number counts
        state, who, do = "missing", ("client" if ln["from"] == "client" else "team"), None
        strange = [b for b in who_wrote if b not in LINKERS]
        if (word or paths or ent["instead"] or ent["returned"]) and not who_wrote:
            dfx.append("lines written, and «by:» names nobody - who wrote them is unknown")
        if strange:
            dfx.append("«by:» names %s - it takes %s" % (", ".join(strange), ", ".join(LINKERS)))

        def link(raws):
            for raw in raws:
                r, kind, msg = _check_link(raw, ln, ctx)
                files.append(r)
                kinds.append(kind)
                mine.add(os.path.normcase(E.absp(raw.replace("\\", "/"), root)))
                if kind == "defect":
                    dfx.append(msg)
                elif kind == "open":
                    open_paths.append(r)
                    notes.append(msg)
                elif kind == "finish":
                    to_finish.append(msg)

        if word:
            state, who = word, "-"
            if "agent" in who_wrote:
                state, who = "unconfirmed", "attorney or staff"
                notes.append("an agent wrote «%s» - a person confirms it" % word)
            elif word == "not-needed" and who_wrote and not set(who_wrote) & set(DECIDERS):
                state, who = "unconfirmed", "attorney"
                notes.append("«not-needed» is the attorney's decision, and «by:» names %s" % ", ".join(who_wrote))
            if reason:
                notes.append("reason: %s" % reason)
            for row in ent["under_word"]:               # K411: a file written under a word is never checked as one
                if _on_disk(row, root):
                    look.append(UNREAD_ROW % (ln["id"], row, word))
        if ent["instead"]:                              # K411: what stands in the document's place
            if word in IN_PLACE:
                for raw in ent["instead"]:
                    pth, note = _split_row(raw, root)
                    if not pth:
                        dfx.append("an `instead:` row names no file")
                        continue
                    link([pth])
                    instead.append({"file": files[-1], "note": note})
            elif word:
                dfx.append("`instead:` rows follow none or unavailable - «%s» is the attorney's decision that the "
                           "filing does not use the document, so nothing stands in its place" % word)
            else:
                dfx.append("`instead:` names a file that stands in a document's place - write unavailable or none on "
                           "the line's first row")
        if paths:
            k0 = len(kinds)
            link(paths)
            path_kinds = kinds[k0:]
        if paths or instead:
            notes += to_finish
            if dfx:
                state, who = "defect", "team"
            elif open_paths:
                state, who = "linked", "team"
                do = _evidence_add(open_paths[0], ln)
            elif to_finish:
                state, who = "incomplete", "team"
                do = "finish what the line names, then `krokai requests`"
            elif word:
                pass                                    # every file in its place received: the word's state stands
            elif "agent" in who_wrote:
                state, who = "unconfirmed", "attorney or staff"
                notes.append("linked by an agent - a person reads the link and writes their role on «by:»")
            else:
                state, who = "received", "-"
        if word == "unavailable" or (word == "none" and instead):
            ladder.append(ln["id"])
        for raw in ent["returned"]:                     # K411: a file a person sent back - a record with its reason
            pth, why = _split_row(raw, root)
            if not pth:
                dfx.append("a `returned:` row names no file")
                continue
            p = E.absp(pth.replace("\\", "/"), root)
            r, k = E.rel(p, root), os.path.normcase(p)
            returned_at.add(k)
            returned.append({"file": r, "reason": why})
            if not why:
                dfx.append("returned %s names no reason - a send-back keeps what was wrong: `returned: <path> - "
                           "<reason>`" % r)
            elif k in mine:
                dfx.append("%s is both linked and sent back - keep one row for it" % r)
            else:
                notes.append("sent back: %s - %s" % (r, why))
        if dfx:
            state, who = "defect", "team"
            defects += [(n, "%s: %s" % (ln["id"], d)) for d in dfx]
        if do is None and state == "missing" and returned:
            do = (("ask the client for it again (sent back: %s); once a file comes, `krokai evidence add` it and "
                   "write its path here" if ln["from"] == "client" else
                   "the team obtains it again (sent back: %s); once it is on disk, `krokai evidence add` it and write "
                   "its path here") % returned[-1]["reason"])
        if do is None and state == "missing" and not word and partners.get(ln["id"]):
            # 🔴 K440f2 (K440e D10): the academic record's line asked the client for a diploma the degree's line already
            # links (one document, read for two questions - K440f's `one-document`); krokai never links a file itself,
            # so the line names those files and a person writes the path that answers it (the kit's form says so)
            got = [(it["line_id"], it["files"]) for it in items if it["line_id"] in partners[ln["id"]] and it["files"]]
            if got:
                do = ONE_DOC_DO % ("; ".join("%s links %s" % (lid, ", ".join(fs)) for lid, fs in got))
        if do is None:
            do = {"missing": MISSING_DO["client" if ln["from"] == "client" else "team"],
                  "unconfirmed": "a person confirms the lines and writes attorney, staff or client on «by:»",
                  "defect": "fix what the line names, then `krokai requests`"}.get(state, "-")
        shows = ln["shows"]
        got = None if written is None else sum(1 for s in shows if s in written)
        team = []                                       # K411b: the team's own day and number, read by a person
        spec = checks.get(ln["id"]) or {}
        if spec.get("valid_through"):
            rec, words = _date_check(ln, spec, qa, kit)
            team.append(rec)
            look.append(words)
        if spec.get("at_least"):
            rec, words = _count_check(ln, spec, sum(1 for k in path_kinds if k in ("ok", "finish")), len(path_kinds),
                                      word)
            team.append(rec)
            look.append(words)
        items.append({"id": "request:%s" % ln["id"], "line_id": ln["id"], "stage": "intake", "state": state,
                      "blocks_filing": state not in RESOLVED, "who": who, "count": len(files), "what": ln["label"],
                      "do": do, "line": n, "lead": ln["lead"], "from": ln["from"], "files": files, "notes": notes,
                      "shows": shows, "written": got,
                      # K393: who wrote the line and a word's reason - `petition map` shows a «named empty» with both
                      "by": who_wrote, "reason": reason if word else "",
                      # K411: the files that stand in the document's place, and the files a person sent back
                      "instead": instead, "returned": returned,
                      # K411b: the team's checks and the kit's words in the client's language ([] when not set)
                      "team_checks": team, "client_text": _client_text(kit, ln, code)})
        lt = [letter_files[k] for k in sorted(mine) if k in letter_files]
        if lt:                                          # K380f (D11): how many of the line's files anyone registered
            items[-1]["letters"] = {"files": len(files), "registered": sum(1 for _e, k in lt if k == "registered"),
                                    "not_registered": sum(1 for _e, k in lt if k == "candidate")}
            if state not in RESOLVED:
                notes.append(_letters_words(items[-1]["letters"]))
    # 🔴 K440i3 (K440h D7): one employer's letter was asked up to three times - the work section's line (the client's)
    # and the NIW base's and ten years' criterion lines (the team's). Measured on a copy of a matter: the letter linked
    # on the client's line left both criterion lines asking the team for it, and linked on the ten years' line it left
    # the client's line asking the client again. An empty line of a «same_as» group names the files each OTHER line
    # of the group links, earlier or later in the file (the client's line comes first, the team links its letter on a
    # later line); a person writes the path that answers it - krokai links no file itself
    byid = {it["line_id"]: it for it in items}
    for grp in same:
        for lid in grp:
            it = byid.get(lid)
            if it is None or it["state"] != "missing" or it["returned"] or it["do"] not in MISSING_DO.values():
                continue
            got = [(o, byid[o]["files"]) for o in grp if o != lid and o in byid and byid[o]["files"]]
            if got:
                it["do"] = SAME_DOC_DO % ("; ".join("%s links %s" % (o, ", ".join(fs)) for o, fs in got),
                                          SAME_DOC_REST["client" if it["from"] == "client" else "team"])
    for k, where in sorted(linked_at.items()):
        if len(set(where)) > 1:
            pair = sorted(set(where) & set(partners))               # K440f2: the lines that read one document twice
            tail = "" if len(pair) < 2 else " - one document, read for two questions" if len(pair) == len(set(
                where)) else " - %s: one document, read for two questions" % " and ".join(pair)
            for grp in same:                                        # K440i3: the lines of one «same_as» group
                sg = sorted(set(where) & set(grp))
                if len(sg) > 1:
                    tail += " - one document, read for each line that asks it" if len(sg) == len(set(
                        where)) else " - %s: one document, read for each line that asks it" % ", ".join(sg)
            look.append("%s stands under %d lines: %s%s" % (E.rel(k, root), len(set(where)), ", ".join(sorted(set(
                where))), tail))
    if ladder:
        look += [LADDER % ", ".join(ladder), LADDER_ABSENT]
    lang = None
    if code:                                            # K411b: the client's language and the kit's words in it
        block = (kit.get("client_text") or {}).get(code)
        lang = {"code": code, "note": (block or {}).get("note") or "", "text": bool(block)}
        if not block:
            look.append("casefile.json «%s» is %s: krokai's data holds no %s text - the lines stand in English"
                        % (CLIENT_LANGUAGE, code, code))
    unlinked = sorted(e["path"] for k, e in live.items()
                      if e["event"] == "add" and e.get("origin") == "client" and k not in linked_at
                      and k not in returned_at)
    counts = {s: sum(1 for it in items if it["state"] == s) for s in
              ("missing", "linked", "incomplete", "unconfirmed", "defect", "received") + WORDS}
    return {"category": cat["id"], "lines": items, "defects": sorted(set(defects)), "missing_blocks": missing_blocks,
            "later_blocks": later_blocks, "later_docs": later_docs,
            "look": look, "unlinked": unlinked, "record": events is not None, "record_problems": record_problems,
            "counts": counts, "questionnaire": written is not None, "ladder": ladder, "client_language": lang}


# ============================================================================================ the commands
def _path(cfg, path):
    return os.path.abspath(path) if path else cfg.abs(cfg.get("requests") or DEFAULT_FILE)


def _questionnaire_category(cfg):
    p = Q._path(cfg, None)
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as fh:
        return Q.parse(fh.read().decode("utf-8-sig", errors="replace")).get("category")


MATTER_CATEGORY = "matter-category"     # the intake kit's question: the category the attorney chose, or «not decided»


def _alnum(s):
    return "".join(ch for ch in str(s or "").lower() if ch.isalnum())


def category_homes(cfg, folder=None):
    """🔴 K405c2 (design K405b D9): every place the matter names its category, side by side - the attorney's answer to
    the questionnaire's «matter-category» (its words, «by:», each session's spoke / typed), the petition workspace,
    the questionnaire's header, the request list's header. {"builds_with", "from", "homes": [{home, value, file, ...}]}
    - «builds_with» / «from» in `criteria_map.category_of`'s order (the workspace, the questionnaire, the request list),
    which it never changes (X12). The answer is read, never interpreted: its words match a category id letter for letter
    (case, spaces and hyphens aside - «EB-1A» is eb1a), or read «not decided», or neither («other»). Never raises: a file
    krokai cannot read is no home. Before K405c2 no code read the answer (K405 part 1, case C2: o1a answered by the
    attorney, eb1a built, 0 lines named o1a)."""
    from .petitions import available
    from .workspace import MANIFEST, workspace_dir
    homes = []
    try:
        ids = {_alnum(c): c for c in available(folder)}
    except OSError:                                                    # no ids: the words stand alone
        ids = {}
    ws_cat = Q._workspace_category(cfg)
    if ws_cat:
        ws = workspace_dir(cfg)
        homes.append({"home": "workspace", "value": ws_cat, "file": Q._rel(os.path.join(ws, MANIFEST), cfg.root)})
    qp = Q._path(cfg, None)
    q_cat = None
    if os.path.isfile(qp):
        try:
            with open(qp, "rb") as fh:
                parsed = Q.parse(fh.read().decode("utf-8-sig", errors="replace"))
        except OSError:
            parsed = None
        if parsed is not None:
            q_cat = parsed.get("category")
            a = (parsed.get("answers") or {}).get(MATTER_CATEGORY)
            words = " ".join(str((a or {}).get("text") or "").split())
            if words:
                key = _alnum(words)
                state = "id" if key in ids else "undecided" if key.startswith(("notdecided", "undecided")) else "other"
                sess = [(parsed.get("sessions") or {}).get(str(b).upper()) or {} for b in a.get("by") or ()]
                h = {"home": "answer", "value": ids.get(key) if state == "id" else None, "state": state,
                     "words": words, "file": Q._rel(qp, cfg.root), "line": a.get("line"),
                     "by": [str(b).upper() for b in a.get("by") or ()]}
                for k in ("spoke", "typed"):
                    got = [Q._word(x.get(k)) for x in sess if Q._word(x.get(k))]
                    if got:
                        h[k] = sorted(set(got), key=got.index)
                homes.insert(0, h)
            if q_cat:
                homes.append({"home": "questionnaire", "value": q_cat, "file": Q._rel(qp, cfg.root)})
    rp = _path(cfg, None)
    r_cat = None
    if os.path.isfile(rp):
        try:
            with open(rp, "rb") as fh:
                r_cat = Q.parse(fh.read().decode("utf-8-sig", errors="replace"), head=HEAD).get("category")
        except OSError:
            r_cat = None
        if r_cat:
            homes.append({"home": "requests", "value": r_cat, "file": Q._rel(rp, cfg.root)})
    built = next(((c, w) for c, w in ((ws_cat, "workspace"), (q_cat, "questionnaire"), (r_cat, "requests")) if c),
                 (None, None))
    return {"builds_with": built[0], "from": built[1], "homes": homes}


def category_line(cfg):
    """The 🟡 line of `seen.category_line` for this matter, or None - every surface prints the same words."""
    from . import seen
    try:
        return seen.category_line(category_homes(cfg))
    except Exception:                                                  # noqa: BLE001 - a view never costs its command
        return None


def make(cfg, category=None, path=None, update=False, folder=None, printer=print, today=None):
    """`krokai requests make`: write the request list of the matter's category; `update` appends the blocks the file
    lacks and leaves every byte it holds as it is. Exit 0 written, 1 refused, 2 a usage error."""
    p = _path(cfg, path)
    rel = Q._rel(p, cfg.root)
    try:
        kit = Q.load_kit(folder)
    except ValueError as exc:
        printer("🔴 %s" % exc)
        return 2
    old = None
    if os.path.exists(p):
        if not update:
            printer("🔴 %s exists - nothing written. `krokai requests` reads it; `krokai requests make --update` adds "
                    "the lines it lacks and changes none of its lines." % rel)
            return 1
        with open(p, "rb") as fh:
            old = fh.read()
    elif update:
        printer("🔴 %s does not exist - `krokai requests make` writes it" % rel)
        return 1
    parsed = Q.parse(old.decode("utf-8-sig", errors="replace"), head=HEAD) if old is not None else None
    cid = (category or (parsed or {}).get("category") or _questionnaire_category(cfg) or Q._workspace_category(cfg))
    if not cid:
        printer("🔴 which category? `--category <id>` (`krokai library --category` lists them), or write the "
                "questionnaire first (`krokai questionnaire make --category <id>`) - its header names it")
        return 2
    try:
        cat = Q._category(cid, folder)
    except ValueError as exc:
        printer("🔴 %s" % exc)
        return 2
    lines = lines_for(kit, cat)
    if old is None:
        text = render(kit, cat, lines, today=today)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        printer("wrote %s - category %s, %d document lines (%d gathered early, %d for the criteria; intake kit "
                "revision %d)" % (rel, cid, len(lines), sum(1 for x in lines if x["lead"]),
                                  sum(1 for x in lines if x["kind"] == "criterion"), kit["revision"]))
    else:
        lack = [x["id"] for x in lines if x["id"] not in parsed["answers"]]
        if not lack:
            printer("%s holds every line of intake kit revision %d for %s - nothing to add" % (rel, kit["revision"], cid))
            return 0
        add = render(kit, cat, lines, today=today, only=set(lack), heading="Added by krokai")
        nl = b"\r\n" if b"\r\n" in old else b"\n"
        data = add.replace("\n", "\r\n") if nl == b"\r\n" else add
        lead = b"" if old.endswith((b"\n", b"\r")) else nl
        with open(p, "ab") as fh:
            fh.write(lead + data.encode("utf-8"))
        printer("added %d line(s) at the end of %s: %s - no line it held was changed" % (len(lack), rel, ", ".join(lack)))
    printer("This file names the client's documents: it stays in the matter, and `krokai gate` reads any part of it "
            "before it goes to another tool or AI.")
    printer("next: when a file comes in, `krokai evidence add <file> --origin client --received <day> --apply`, write "
            "its path under its line with «by:», then `krokai requests`.")
    return 0


_SAY = {"missing": "missing", "linked": "linked, not taken in", "incomplete": "received, something to finish",
        "unconfirmed": "waiting for a person", "defect": "to fix", "received": "received"}


def report_lines(rep):
    c = rep["counts"]
    open_n = c["missing"] + c["linked"] + c["incomplete"] + c["unconfirmed"]
    closed = sum(c[w] for w in WORDS)
    out = ["request list %s - category %s, intake kit revision %s: %d lines - received %d, closed by a word %d, open "
           "%d, to fix %d" % (rep["file"], rep["category"], rep.get("revision") or "?", len(rep["lines"]),
                              c["received"], closed, open_n, c["defect"])]
    if not rep["record"]:
        out.append("   the matter has no evidence record yet: no linked file counts as received until `krokai evidence "
                   "add` records it")
    if rep["record_problems"]:
        out.append("🔴 the evidence record has %d damaged line(s) - `krokai evidence` names them" % len(rep["record_problems"]))
    fix = list(rep["defects"])
    if fix:
        out.append("🔴 %d to fix - a line krokai cannot read, or a link that points at no recorded bytes:" % len(fix))
        out += ["   line %d: %s" % (n, why) if n else "   %s" % why for n, why in fix]     # K411b: 0 = casefile.json
    if rep["missing_blocks"]:
        out.append("🔴 lines this file lacks (deleted, or added to krokai's kit later): %s - `krokai requests make "
                   "--update` adds them at the end" % ", ".join(rep["missing_blocks"]))
    if rep.get("later_blocks"):                            # K396d: listed by krokai's kit after this file was made
        out.append("🟡 lines krokai's kit added after this file was made (intake kit revision %s): %s - `krokai requests "
                   "make --update` adds them at the end; never the exit code"
                   % (rep.get("revision") or "?", ", ".join(rep["later_blocks"])))
    if rep.get("later_docs"):                              # K439m2: documents the kit added to a line since
        out.append("🟡 documents krokai's kit added to a line after this file was made (intake kit revision %s) - the "
                   "file does not name them; `krokai requests make --file <a new file>` lists every line as the kit "
                   "has it now; never the exit code:" % (rep.get("revision") or "?"))
        out += ["   %s: %s" % (lid, "; ".join(labels)) for lid, labels in rep["later_docs"]]
    opened =[it for it in rep["lines"] if it["state"] in ("missing", "linked", "incomplete", "unconfirmed")]
    lang = rep.get("client_language") or {}
    if opened:
        out.append("❗ %d open:" % len(opened))
        if lang.get("text") and any(it["state"] == "missing" and it.get("client_text") for it in opened):
            out.append("   %s - krokai's words for a missing line's documents in the client's language (casefile.json "
                       "«%s»): %s. The English line is the one the team works from."
                       % (lang["code"], CLIENT_LANGUAGE, lang["note"]))
        for it in opened:
            w = ""
            if it["written"]:
                w = " · the questionnaire has %d of its %d answer(s) written - the document is the next step" % (
                    it["written"], len(it["shows"]))
            out.append("   %s (line %d) - %s%s%s" % (it["line_id"], it["line"], _SAY[it["state"]],
                                                   " · gather early" if it["lead"] else "", w))
            out += ["      %s" % x for x in it["notes"]]
            if it["state"] == "missing":                # K411b: what the team sends the client, in the client's words
                out += ["      %s: %s%s" % (lang.get("code"), t["label"], ": " + t["form"] if t["form"] else "")
                        for t in it.get("client_text") or ()]
    look = list(rep["look"])
    if rep["unlinked"]:
        look.append("client files in the evidence record under no line (a person links each - krokai never does): %s%s"
                    % (", ".join(rep["unlinked"][:CAP]), " and %d more" % (len(rep["unlinked"]) - CAP)
                       if len(rep["unlinked"]) > CAP else ""))
    if look:
        out.append("🟡 to look at (krokai lists; a person decides):")
        out += ["   %s" % x for x in look]
    def closed(it):
        if it["state"] == "received":
            s = "%d file%s" % (it["count"], "" if it["count"] == 1 else "s")
        else:
            s = it["state"]
            k = len(it.get("instead") or ())
            if k:                                       # K411: what stands in the document's place
                s += ", %d file%s in its place" % (k, "" if k == 1 else "s")
        if it.get("returned"):                          # K411: a send-back stays on the record
            s += ", %d sent back" % len(it["returned"])
        return "%s (%s)" % (it["line_id"], s)
    done = [it for it in rep["lines"] if it["state"] in RESOLVED]
    if done:
        out.append("✅ %s" % " · ".join(closed(it) for it in done))
        out += ["   %s - %s" % (it["line_id"], _letters_words(it["letters"])) for it in done if it.get("letters")]
    if not (fix or rep["missing_blocks"] or opened):
        out.append("every line is closed - a received file or a person's word. Whether each document says what the "
                   "matter needs is for the team and the attorney to read.")
    else:
        nxt = next((it for it in rep["lines"] if it["state"] == "defect"), None) or (opened[0] if opened else None)
        if nxt is not None:
            out.append("next: %s - %s" % (nxt["line_id"], nxt["do"]))
    return out


def state(cfg, path=None, category=None, folder=None):
    """`check`'s reading without its printing - `close` [14] and `krokai next` read the same (K401). Returns (exit
    code, the report or None, the file's path relative to the matter, the lines `check` prints)."""
    p = _path(cfg, path)
    rel = Q._rel(p, cfg.root)
    if not os.path.isfile(p):
        return 3, None, rel, ["no request list at %s - `krokai requests make --category <id>` writes it" % rel]
    with open(p, "rb") as fh:
        parsed = Q.parse(fh.read().decode("utf-8-sig", errors="replace"), head=HEAD)
    cid = category or parsed["category"] or _questionnaire_category(cfg) or Q._workspace_category(cfg)
    try:
        kit, cat = Q.load_kit(folder), Q._category(cid or "", folder)
    except ValueError as exc:
        return 1, None, rel, ["🔴 %s - the file's header line names its category (or pass --category)" % exc]
    rep = report(cfg, parsed, kit, cat)
    rep.update(file=rel, revision=parsed["revision"], kit_revision=kit["revision"])
    if rep["defects"] or rep["missing_blocks"] or rep["record_problems"]:
        code = 1
    elif any(it["state"] not in RESOLVED for it in rep["lines"]):
        code = 4
    else:
        code = 0
    return code, rep, rel, report_lines(rep)


def check(cfg, path=None, category=None, as_json=False, folder=None, printer=print):
    """`krokai requests`: the list against the evidence record and the disk. Exit 0 every line closed; 1 a line or a
    link to fix (or lines missing from the file); 3 no file; 4 lines still open."""
    code, rep, _rel_path, lines = state(cfg, path, category, folder)
    if as_json and rep is not None:
        printer(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        # K405c2 (D9): the list asks for the documents of the category its header names - when another home of the
        # category says otherwise, the line stands under the list's first line (never its exit code)
        cl = category_line(cfg) if path is None and category is None else None
        for k, ln in enumerate(lines):
            printer(ln)
            if k == 0 and cl:
                printer(cl)
    return code
