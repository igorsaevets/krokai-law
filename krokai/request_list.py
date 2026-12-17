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
LETTERS_MIN = 20                                  # fewer letters than this: no judgement on the script
CAP = 20
DOCS_HEAD = "Documents krokai's data names for it - which of them the filing uses is the attorney's decision:"
_WORD =re.compile(r"^(none|unavailable|not-needed)\b[\s:.,;-]*(.*)$", re.I)
_BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s+")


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
    from .slots import slots_of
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
                     "rule": d.get("rule"), "shows": shows.get(d["id"], []), "gatherer": None})
    out = [x for x in docs if x["lead"]] + [x for x in docs if not x["lead"]]
    for c in (cat or {}).get("criteria") or ():
        if not isinstance(c, dict) or not c.get("id"):
            continue
        sl = slots_of(cat, c["id"])
        for s in sl:
            if not s.get("question") or s["kind"] != "anchor":
                continue
            qid = "crit-%s-%s" % (c["id"], s["id"])
            named = _named_docs(kit, s, sl)
            label = "%s - %s" % (c.get("label") or c["id"], s.get("label") or s["id"])
            out.append({"id": qid, "label": label if named else "%s: the documents the answer to %s names"
                                                                   % (label, qid),
                        "kind": "criterion", "form": None, "when": None, "lead": False, "from": "team",
                        "rule": None, "shows": [qid], "gatherer": s.get("gatherer"), "docs": named})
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
        per = (b.get("noun") or b["id"]) if b else anchor["id"]
        out += [one(x, per) for x in o["proof"]]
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
    """(word, reason, paths) of one block's text: a word that closes the line, or the paths written there."""
    rows = []
    for ln in text.split("\n"):
        s = _BULLET.sub("", ln.strip()).strip().strip("`\"'<>").strip()
        if s:
            rows.append(s)
    if not rows:
        return None, "", []
    m = _WORD.match(rows[0])
    if m:
        return m.group(1).lower(), " ".join([m.group(2).strip()] + rows[1:]).strip(), []
    return None, "", rows


def _non_latin(text):
    """True when the text holds at least LETTERS_MIN letters and fewer than half are Latin."""
    letters = [c for c in text if c.isalpha()]
    if len(letters) < LETTERS_MIN:
        return False
    return sum(1 for c in letters if ord(c) < 0x250) * 2 < len(letters)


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
    from .readers import IMAGE_EXT, pdf_text_verdict, picture_pages, picture_pages_cell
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
    return out


def _text_of(p, cache):
    from .readers import IMAGE_EXT, read_any
    if os.path.splitext(p)[1].lower() in IMAGE_EXT:
        return ""
    try:
        return read_any(p, cache) or ""
    except Exception:                                                                # noqa: BLE001
        return ""


# ============================================================================================ the report
def _written(cfg):
    """The questionnaire's answered ids, a group field as «g-N-f» - None when the matter has no questionnaire."""
    p = Q._path(cfg, None)
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as fh:
        parsed = Q.parse(fh.read().decode("utf-8-sig", errors="replace"))
    out = set()
    for aid, a in parsed["answers"].items():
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
    for aid, a in sorted(ans.items(), key=lambda kv: kv[1]["line"]):
        if aid not in ids:
            defects.append((a["line"], "%s: no line of this list has this id" % aid))
    missing_blocks = [ln["id"] for ln in lines if ln["id"] not in ans]
    events, bad = E.read(root)
    live, deleted, fold_bad = E.fold(events or [], root)
    record_problems = ["line %d: %s" % (n, why) for n, why in sorted(bad + fold_bad)]
    gone = {E._key(x["path"], root): x for x in deleted}
    translations = {}
    for e in live.values():
        if e["event"] == "derive" and e.get("kind") == "translation":
            translations.setdefault(e.get("of"), []).append(e)
    written = _written(cfg)
    linked_at = {}
    items, look = [], []
    for ln in lines:
        a = ans.get(ln["id"])
        if a is None:
            continue
        n = a["line"]
        who_wrote = [b.lower() for b in a["by"]]
        word, reason, paths = _entries(a["text"])
        notes, dfx, files = [], [], []
        state, who, do = "missing", ("client" if ln["from"] == "client" else "team"), None
        strange = [b for b in who_wrote if b not in LINKERS]
        if (word or paths) and not who_wrote:
            dfx.append("lines written, and «by:» names nobody - who wrote them is unknown")
        if strange:
            dfx.append("«by:» names %s - it takes %s" % (", ".join(strange), ", ".join(LINKERS)))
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
        elif paths:
            open_paths, to_finish = [], []
            for raw in paths:
                p = E.absp(raw.replace("\\", "/"), root)
                r = E.rel(p, root)
                files.append(r)
                k = os.path.normcase(p)
                linked_at.setdefault(k, []).append(ln["id"])
                if not os.path.isfile(p):
                    g = gone.get(k)
                    dfx.append("%s - no such file%s" % (r, (" (the record says it was removed: %s)" % g.get("why"))
                                                         if g else ""))
                    continue
                e = live.get(k)
                if e is None:
                    where = "" if E._inside(p, dirs) else (" - it stands outside every exhibits folder; evidence is "
                                                           "recorded only there")
                    open_paths.append(r)
                    notes.append("%s - linked, not taken in%s: %s" % (r, where, _evidence_add(r, ln)))
                    continue
                how = _bytes_changed(e, p)
                if how:
                    dfx.append("%s - CHANGED since its record (line %d: %s): restore the bytes received, or record "
                               "the removal (`krokai evidence delete`) and take the new file in" % (r, e["_first"], how))
                    continue
                for f in _file_facts(p, cfg.cache):
                    look.append("%s: %s - %s" % (ln["id"], r, f))
                if e["event"] == "derive" and e.get("kind") == "translation":
                    if not e.get("certificate"):
                        to_finish.append("%s - a translation recorded with no certificate file (8 C.F.R. § 103.2(b)(3) "
                                         "asks for the translator's certification)" % r)
                    continue
                if e["event"] == "derive":
                    continue
                if _non_latin(_text_of(p, cfg.cache)):
                    tr = translations.get(e["sha256"]) or []
                    if not tr:
                        to_finish.append("%s - a text of mostly non-Latin letters, and no translation of it is in the "
                                         "record: `krokai evidence derive <the translation> --from %s --kind translation "
                                         "--language <xx> --certificate <its certificate> --apply`" % (r, r))
                    elif not [t for t in tr if t.get("certificate")]:
                        to_finish.append("%s - its translation %s is recorded with no certificate file" % (
                            r, ", ".join(t["path"] for t in tr)))
            notes += to_finish
            if dfx:
                state, who = "defect", "team"
            elif open_paths:
                state, who = "linked", "team"
                do = _evidence_add(open_paths[0], ln)
            elif to_finish:
                state, who = "incomplete", "team"
                do = "finish what the line names, then `krokai requests`"
            elif "agent" in who_wrote:
                state, who = "unconfirmed", "attorney or staff"
                notes.append("linked by an agent - a person reads the link and writes their role on «by:»")
            else:
                state, who = "received", "-"
        if dfx:
            state, who = "defect", "team"
            defects += [(n, "%s: %s" % (ln["id"], d)) for d in dfx]
        if do is None:
            do = {"missing": ("ask the client for it; once a file comes, `krokai evidence add` it and write its path "
                              "here" if ln["from"] == "client" else
                              "the team obtains it; once it is on disk, `krokai evidence add` it and write its path "
                              "here"),
                  "unconfirmed": "a person confirms the lines and writes attorney, staff or client on «by:»",
                  "defect": "fix what the line names, then `krokai requests`"}.get(state, "-")
        shows = ln["shows"]
        got = None if written is None else sum(1 for s in shows if s in written)
        items.append({"id": "request:%s" % ln["id"], "line_id": ln["id"], "stage": "intake", "state": state,
                      "blocks_filing": state not in RESOLVED, "who": who, "count": len(files), "what": ln["label"],
                      "do": do, "line": n, "lead": ln["lead"], "from": ln["from"], "files": files, "notes": notes,
                      "shows": shows, "written": got,
                      # K393: who wrote the line and a word's reason - `petition map` shows a «named empty» with both
                      "by": who_wrote, "reason": reason if word else ""})
    for k, where in sorted(linked_at.items()):
        if len(set(where)) > 1:
            look.append("%s stands under %d lines: %s" % (E.rel(k, root), len(set(where)), ", ".join(sorted(set(where)))))
    unlinked = sorted(e["path"] for k, e in live.items()
                      if e["event"] == "add" and e.get("origin") == "client" and k not in linked_at)
    counts = {s: sum(1 for it in items if it["state"] == s) for s in
              ("missing", "linked", "incomplete", "unconfirmed", "defect", "received") + WORDS}
    return {"category": cat["id"], "lines": items, "defects": sorted(set(defects)), "missing_blocks": missing_blocks,
            "look": look, "unlinked": unlinked, "record": events is not None, "record_problems": record_problems,
            "counts": counts, "questionnaire": written is not None}


# ============================================================================================ the commands
def _path(cfg, path):
    return os.path.abspath(path) if path else cfg.abs(cfg.get("requests") or DEFAULT_FILE)


def _questionnaire_category(cfg):
    p = Q._path(cfg, None)
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as fh:
        return Q.parse(fh.read().decode("utf-8-sig", errors="replace")).get("category")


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
        out += ["   line %d: %s" % (n, why) for n, why in fix]
    if rep["missing_blocks"]:
        out.append("🔴 lines this file lacks (deleted, or added to krokai's kit later): %s - `krokai requests make "
                   "--update` adds them at the end" % ", ".join(rep["missing_blocks"]))
    opened = [it for it in rep["lines"] if it["state"] in ("missing", "linked", "incomplete", "unconfirmed")]
    if opened:
        out.append("❗ %d open:" % len(opened))
        for it in opened:
            w = ""
            if it["written"]:
                w = " · the questionnaire has %d of its %d answer(s) written - the document is the next step" % (
                    it["written"], len(it["shows"]))
            out.append("   %s (line %d) - %s%s%s" % (it["line_id"], it["line"], _SAY[it["state"]],
                                                   " · gather early" if it["lead"] else "", w))
            out += ["      %s" % x for x in it["notes"]]
    look = list(rep["look"])
    if rep["unlinked"]:
        look.append("client files in the evidence record under no line (a person links each - krokai never does): %s%s"
                    % (", ".join(rep["unlinked"][:CAP]), " and %d more" % (len(rep["unlinked"]) - CAP)
                       if len(rep["unlinked"]) > CAP else ""))
    if look:
        out.append("🟡 to look at (krokai lists; a person decides):")
        out += ["   %s" % x for x in look]
    done = [it for it in rep["lines"] if it["state"] in RESOLVED]
    if done:
        out.append("✅ %s" % " · ".join(
            "%s (%s)" % (it["line_id"], it["state"] if it["state"] != "received" else "%d file%s" % (
                it["count"], "" if it["count"] == 1 else "s")) for it in done))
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
        for ln in lines:
            printer(ln)
    return code
