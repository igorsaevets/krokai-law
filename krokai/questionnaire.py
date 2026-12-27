# -*- coding: utf-8 -*-
"""K390 (2026-12-16): the client questionnaire - a Markdown file with a fixed pair of lines around every answer.

WHY. A new matter started empty: `krokai init` made the folders and `evidence add` recorded each file's bytes, but
nothing told the team - or the AI agent working as its paralegal - what to ask the client. Every practice the K389
agents read starts with a questionnaire, and its typical failures are the ones this module is built against: dates
that differ from the CV, the native spelling of the name recorded nowhere, the client's Russian answer replaced by an
agent's English paraphrase, and no record of who said what (report `private/reports/K389`, §5 (в), §11.5).

THE FILE. Markdown, because an agent edits it, a client reads it in any note app, git shows every change and Russian
needs nothing. Every answer stands between two lines krokai writes and never changes:

    [answer name-latin]
    IVANOV IVAN
    [end name-latin]
    by: S1

Plain text on purpose, not HTML comments: editors and converters strip comments (15-voice panel, K389b). The ids use
hyphens, never dots - «contact.email» or «birth.date» end in a top-level domain and an editor turns them into links.
The «by:» line under each answer names the sessions it came from; each session is one line - who spoke, who typed, the
channel, the day and the language - because one «answered-by» conflates the speaker with the typist (panel). A
repeated block (a job, a passport) is copied whole and renumbered: «work-2-start».

THE DATA. The questions live in krokai's own data, never in the matter (a copy there drifts from the tool's): the base
parts in `petitions/_intake-kit.json` (a leading «_» keeps it out of the category list), the criterion questions in
each category's evidence slots (`petitions/<category>.json`, K376). A slot with a «question» and no «per» becomes a
question here with no code change - K377 adds questions for the other criteria by data alone (the rule both halves
of the panel accepted, report §11.3). One schema for every question: id, type, required, the card field it feeds
(K391), the documents that prove it (the request list, K390 part 2), the slot it comes from.

WHAT IT NEVER DOES. It writes no answer (P5: the client's words are the client's). It says nothing about whether a
person qualifies: the attorney decides; the questions ask facts. The questions the attorney answers are marked so,
and an answer there that a session gives to anyone else is named. The admissibility questions of a Form I-485 are not
asked here at all: the attorney asks them from the form. The file holds the client's personal data - it stays in the
matter, and `krokai gate` reads it before any part of it leaves.

`check` names: a broken pair of lines, an id twice, an unknown id, a date krokai cannot read (YYYY, YYYY-MM or
YYYY-MM-DD; «present» where the question allows it; «unknown» anywhere), an end before its start, a date to come where
only the past fits, a choice outside its list, an answer whose «by:» names no session, a session line it cannot read,
and every required answer still empty. It lists (🟡, never the exit code) a verbatim answer with no Cyrillic letter
where every session says the client spoke a Cyrillic-script language: the client's words, or a translation?"""
from __future__ import annotations

import datetime
import io
import json
import os
import re

from . import __version__

__all__ = ["KIT", "DEFAULT_FILE", "load_kit", "kit_problems", "build", "render", "parse", "validate", "make",
           "check", "criterion_items", "letter_writers"]

KIT = "_intake-kit.json"
SCHEMA = 1
DEFAULT_FILE = "client/QUESTIONNAIRE.md"
TYPES = ("text", "date", "choice")
SPOKE = ("client", "attorney", "staff", "agent", "document", "other")
TYPED = ("client", "attorney", "staff", "agent", "other")
CHANNELS = ("in-person", "phone", "video", "chat", "email", "this-file", "paper", "other")
CYRILLIC = ("ru", "uk", "be", "bg", "sr", "mk", "kk", "ky", "tg", "mn")
ASK_CAP = 400
HEAD = "krokai client questionnaire"
_ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z][a-z0-9]*)*\Z")       # no all-digit part: those number a group's entries
_MARK = re.compile(r"^\s*\[\s*(answer|end)\s+([A-Za-z0-9-]+)\s*\]\s*$", re.I)
_BY = re.compile(r"^\s*by\s*:(.*)$", re.I)
_SESSION = re.compile(r"^\s*\[\s*session\s+([A-Za-z0-9]+)\s*\](.*)$", re.I)
_KEY = re.compile(r"\b(spoke|typed|channel|on|language|note)\s*:", re.I)
_ENTRY = re.compile(r"^(.+?)-(\d+)-(.+)$")
_DATE = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")
_KITLINE = re.compile(r"intake kit revision (\d+)")
_CATLINE = re.compile(r"category ([a-z0-9-]+)")
_CYR = re.compile(u"[Ѐ-ӿ]")
_LATWORD = re.compile(r"[A-Za-z]{2,}")
TOKENS = ("unknown",)


# ============================================================================================ the data
def kit_path(folder=None):
    from .petitions import directory
    return os.path.join(folder or directory(), KIT)


def load_kit(folder=None):
    """The intake kit's data. ValueError when the file is missing or `kit_problems` rejects it."""
    p = kit_path(folder)
    if not os.path.isfile(p):
        raise ValueError("no intake kit at %s" % p)
    with io.open(p, encoding="utf-8") as fh:
        kit = json.load(fh)
    bad = kit_problems(kit)
    if bad:
        raise ValueError("the intake kit %s is malformed: %s" % (KIT, "; ".join(bad)))
    return kit


def _q_problems(q, where, docs, sibling_dates=None):
    out = []
    if not isinstance(q, dict) or not isinstance(q.get("id"), str) or not _ID.match(q["id"]):
        return ["%s: a question needs an id of lower-case letters, digits and dashes (no all-digit part)" % where]
    w = "%s %s" % (where, q["id"])
    if q.get("type") not in TYPES:
        out.append("%s: type is one of %s" % (w, ", ".join(TYPES)))
    if q.get("type") == "choice" and (not isinstance(q.get("choices"), list) or not q["choices"]):
        out.append("%s: a choice lists its choices" % w)
    if not isinstance(q.get("ask"), str) or not q["ask"].strip():
        out.append("%s: no «ask»" % w)
    elif len(q["ask"]) > ASK_CAP:
        out.append("%s: «ask» is %d characters (cap %d)" % (w, len(q["ask"]), ASK_CAP))
    for d in q.get("proof") or ():
        if d not in docs:
            out.append("%s: proof «%s» is no document of the kit" % (w, d))
    if q.get("after") and q["after"] not in (sibling_dates or ()):
        out.append("%s: «after» names %s, no date field of its group" % (w, q["after"]))
    if q.get("for") is not None and (not isinstance(q["for"], list) or not all(isinstance(c, str) for c in q["for"])):
        out.append("%s: «for» is a list of category ids" % w)
    if "card" in q:                                    # K391c: a field of the client data card's closed registry
        from .cardfields import KIND
        if q["card"] not in KIND:
            out.append("%s: «card» «%s» is no field of the client data card (krokai/cardfields.py; hyphens, never a "
                       "dot)" % (w, q["card"]))
    return out


def kit_problems(kit):
    """What is wrong with the kit's data - [] when nothing."""
    if not isinstance(kit, dict):
        return ["not a JSON object"]
    out = []
    if kit.get("schema") != SCHEMA:
        out.append("schema is %r, this krokai reads %d" % (kit.get("schema"), SCHEMA))
    if not isinstance(kit.get("revision"), int):
        out.append("revision: a whole number, raised whenever a question is added")
    docs = {d.get("id") for d in kit.get("documents") or () if isinstance(d, dict) and d.get("id") and d.get("label")}
    out += document_problems(kit)
    seen = set()
    secs = kit.get("sections")
    if not isinstance(secs, list) or not secs:
        return out + ["sections: none"]
    for s in secs:
        if not isinstance(s, dict) or not s.get("id") or not s.get("title") or not isinstance(s.get("items"), list):
            out.append("a section needs id, title and items")
            continue
        for it in s["items"]:
            if isinstance(it, dict) and "note" in it:
                continue
            if isinstance(it, dict) and "since" in it:          # K380f: the revision that added an optional block
                out += _since_problems(it, kit, "%s %s" % (s["id"], it.get("group") or it.get("id")))
            if isinstance(it, dict) and "group" in it:
                g = it["group"]
                if not isinstance(g, str) or not _ID.match(g) or not it.get("entry") or not isinstance(it.get("fields"), list):
                    out.append("%s: a group needs an id, an «entry» name and fields" % s["id"])
                    continue
                dates = [f.get("id") for f in it["fields"] if isinstance(f, dict) and f.get("type") == "date"]
                for f in it["fields"]:
                    out += _q_problems(f, "%s group %s" % (s["id"], g), docs, dates)
                    if isinstance(f, dict) and "since" in f:     # K396d: a question added to every entry of the block
                        out += _since_problems(f, kit, "%s group %s field %s" % (s["id"], g, f.get("id")))
                if "person" in it:          # K396c: a block whose entries are numbered persons (child -> child-<n>)
                    from .cardfields import NUMBERED
                    if it["person"] not in NUMBERED:
                        out.append("%s group %s: «person» «%s» is none of %s - the client data card's numbered persons"
                                   % (s["id"], g, it["person"], ", ".join(NUMBERED)))
                ids = [g] + ["%s-1-%s" % (g, f.get("id")) for f in it["fields"] if isinstance(f, dict)]
            else:
                out += _q_problems(it, s["id"], docs)
                if isinstance(it, dict) and "person" in it:      # K396c: whose card the answer joins (default client)
                    from .cardfields import PERSONS
                    if it["person"] not in PERSONS or "card" not in it:
                        out.append("%s %s: «person» «%s» - a single answer's person is one of %s, beside its «card»"
                                   % (s["id"], it.get("id"), it["person"], ", ".join(PERSONS)))
                ids = [it.get("id")] if isinstance(it, dict) else []
            for i in ids:
                if i in seen:
                    out.append("id %s twice" % i)
                seen.add(i)
    return out


FROM = ("client", "team")


def _since_problems(it, kit, what, optional=True):
    """K380f / K396d: «since» - the kit revision that added the block, the field or the document: a whole number from 1
    to the kit's revision; on a question, an optional one only (a required answer is missing from an older file whatever
    the reason)."""
    sv, rv = it.get("since"), kit.get("revision")
    if not (isinstance(sv, int) and not isinstance(sv, bool) and isinstance(rv, int) and 1 <= sv <= rv):
        return ["%s: «since» is the kit revision that added it - a whole number up to the kit's revision" % what]
    if optional and it.get("required"):
        return ["%s: «since» goes on an optional block only - a required answer is missing from an older file "
                "whatever the reason" % what]
    return []


def document_problems(kit):
    """K390b2: the documents' own data - they are the lines of the request list (krokai/request_list.py) as well as the
    «shown by» of the questions. [] when nothing is wrong."""
    out, seen = [], set()
    docs = kit.get("documents")
    if not isinstance(docs, list) or not docs:
        return ["documents: none"]
    for d in docs:
        if not isinstance(d, dict) or not isinstance(d.get("id"), str) or not _ID.match(d["id"]):
            out.append("a document needs an id of lower-case letters, digits and dashes (no all-digit part)")
            continue
        w = "document %s" % d["id"]
        if d["id"] in seen:
            out.append("%s twice" % w)
        seen.add(d["id"])
        if not isinstance(d.get("label"), str) or not d["label"].strip():
            out.append("%s: no «label»" % w)
        for key in ("form", "when", "rule"):
            if key in d and (not isinstance(d[key], str) or not d[key].strip() or len(d[key]) > ASK_CAP):
                out.append("%s: «%s» is words, at most %d characters" % (w, key, ASK_CAP))
        if "for" in d and (not isinstance(d["for"], list) or not d["for"] or not all(isinstance(c, str) for c in d["for"])):
            out.append("%s: «for» is a list of category ids" % w)
        if "lead" in d and not isinstance(d["lead"], bool):
            out.append("%s: «lead» is true or false" % w)
        if "since" in d:            # K396d: a request list made before this revision lacks the line - 🟡, never red
            out += _since_problems(d, kit, w, optional=False)
        if "from" in d and d["from"] not in FROM:
            out.append("%s: «from» is one of %s" % (w, ", ".join(FROM)))
        # K377 part 2: a criterion's document is named by the slots whose «proof» lists it - never a line of its own,
        # so «for» (which categories) and «lead» (listed first) would be dead words on it
        if "criterion" in d and not isinstance(d["criterion"], bool):
            out.append("%s: «criterion» is true or false" % w)
        elif d.get("criterion") and ("for" in d or "lead" in d):
            out.append("%s: a criterion's document takes no «for» or «lead» - the slots that name it decide where it "
                       "stands" % w)
        # K440i3 (K440h D7): «same_as» - the criterion's document is the one another document's own line asks (one
        # employer's letter answers the work section's line and the criterion lines that name it); the request list
        # names the files one such line links on the others' empty lines, so it names a document with a line of its own
        if "same_as" in d:
            tgt = next((x for x in docs if isinstance(x, dict) and x.get("id") == d["same_as"]), None)
            if not d.get("criterion") or not isinstance(tgt, dict) or tgt.get("criterion") or tgt is d:
                out.append("%s: «same_as» stands on a criterion's document and names a document of the kit with a "
                           "line of its own" % w)
        # K411b: «ends» - the questionnaire answer that gives the document's own last day, every entry of its group
        if "ends" in d:
            m = ENDS.match(d["ends"]) if isinstance(d["ends"], str) else None
            if not m or m.group(2) not in _group_dates(kit).get(m.group(1), ()):
                out.append("%s: «ends» names a date field of a questionnaire group, as «passport-N-expires»" % w)
    return out + client_text_problems(kit, seen)


ENDS = re.compile(r"^([a-z][a-z0-9]*(?:-[a-z][a-z0-9]*)*)-N-([a-z][a-z0-9]*(?:-[a-z][a-z0-9]*)*)$")
LANG = re.compile(r"[a-z]{2,3}\Z")


def _group_dates(kit):
    """{group id: {its date field ids}} - a document's «ends» must name one (K411b)."""
    out = {}
    for s in kit.get("sections") or ():
        for it in (s.get("items") or ()) if isinstance(s, dict) else ():
            if isinstance(it, dict) and isinstance(it.get("group"), str) and isinstance(it.get("fields"), list):
                out[it["group"]] = {f.get("id") for f in it["fields"] if isinstance(f, dict) and f.get("type") == "date"}
    return out


def client_text_problems(kit, docs):
    """K411b: the kit's «client_text» - {"<language>": {"note": "...", "documents": {"<document id>": {"label": ...,
    "form": ...}}}}: the documents' words in a language the client reads, printed beside the request list's open lines.
    A language with no «note» is refused, so the text never reaches a client without saying who made it and whether a
    person who reads both languages has checked it. [] when nothing is wrong (or there is no block)."""
    ct = kit.get("client_text")
    if ct is None:
        return []
    if not isinstance(ct, dict):
        return ["client_text: an object - {\"<language>\": {\"note\": ..., \"documents\": {...}}}"]
    out = []
    for lang, v in ct.items():
        if lang.startswith("_"):
            continue
        w = "client_text %s" % lang
        if not LANG.match(lang):
            out.append("%s: a language code of 2 or 3 lower-case letters (ru, uk, es)" % w)
            continue
        if not isinstance(v, dict) or not isinstance(v.get("note"), str) or not v["note"].strip():
            out.append("%s: a «note» - who made the text, and whether a person who reads both languages checked it" % w)
            continue
        dd = v.get("documents")
        if not isinstance(dd, dict) or not dd:
            out.append("%s: «documents» - {\"<document id>\": {\"label\": ..., \"form\": ...}}" % w)
            continue
        for did, x in dd.items():
            if did not in docs:
                out.append("%s: %s is no document of the kit" % (w, did))
            elif (not isinstance(x, dict) or not isinstance(x.get("label"), str) or not x["label"].strip()
                  or any(k not in ("label", "form") for k in x)
                  or any(not isinstance(x[k], str) or len(x[k]) > ASK_CAP for k in x)):
                out.append("%s %s: «label» and «form» are words, at most %d characters" % (w, did, ASK_CAP))
    return out


def criterion_items(cat):
    """(questions, labels): one question per ANCHOR slot that carries a «question» (a companion is asked once its
    anchor is banked - K376, K377), and the labels of the criteria with no such slot."""
    from .slots import holders, slots_of
    out, none = [], []
    for cid, c in holders(cat):                       # K439c6: the criteria, then the one-time route's own slots
        qs = [s for s in slots_of(cat, cid) if s.get("question") and s["kind"] == "anchor"]
        if not qs:
            none.append(c.get("label") or cid)
        for s in qs:
            q = {"id": "crit-%s-%s" % (cid, s["id"]), "type": "text", "ask": s["question"],
                 "criterion": cid, "slot": s["id"], "title": "%s - %s" % (c.get("label") or cid,
                                                                         s.get("label") or s["id"]),
                 "why": s.get("pm")}
            if s.get("proof"):
                q["proof"] = list(s["proof"])          # K377 part 2: «shown by» - the kit's documents the slot names
            if s.get("since"):                         # K439c6: added after older files were made - 🟡, never missing
                q["since"] = s["since"]
            if s.get("reworded"):                      # K440f2: reworded after older files were made - 🟡 in `check`
                q["reworded"] = s["reworded"]
            out.append(q)
    return out, none


def build(kit, cat):
    """The sections of one category's questionnaire: the kit's base parts (an item with «for» only in its categories)
    and «Achievements by criterion» from the category's slots."""
    cid = (cat or {}).get("id")
    secs = []
    for s in kit["sections"]:
        items = [dict(it) for it in s["items"] if not (isinstance(it, dict) and it.get("for") is not None
                                                       and cid not in it["for"])]
        if [it for it in items if "note" not in it]:
            secs.append({"id": s["id"], "title": s["title"], "who": s.get("who") or "client", "items": items})
    qs, none = criterion_items(cat)
    note = ("The questions below come from krokai's category data - one per evidence slot. Which criteria the "
            "petition argues is the attorney's decision.")
    items = [{"note": note}] + qs
    if none:
        items.append({"note": "No questions in krokai's data yet for: %s - the attorney asks about them."
                              % ", ".join(none)})
    secs.append({"id": "criteria", "title": "Achievements by criterion", "who": "client", "items": items})
    return secs


def expected(secs):
    """({single id: question}, {group id: (group, {field id: question})}) of the built sections."""
    singles, groups = {}, {}
    for s in secs:
        for it in s["items"]:
            if "note" in it:
                continue
            q = dict(it, who=s["who"])
            if "group" in it:
                groups[it["group"]] = (q, {f["id"]: dict(f, who=s["who"]) for f in it["fields"]})
            else:
                singles[it["id"]] = q
    return singles, groups


# ============================================================================================ the file
def _meta(q, docs):
    bits = []
    if q.get("who") == "attorney":
        bits.append("the attorney answers")
    bits.append("required" if q.get("required") else "optional")
    t = q.get("type", "text")
    if t == "date":
        bits.append("date: YYYY-MM-DD, YYYY-MM or YYYY%s" % (" or «present»" if q.get("ongoing") else ""))
    elif t == "choice":
        bits.append("one of: %s" % " | ".join(q["choices"]))
    if q.get("verbatim"):
        bits.append("in the client's own words and language")
    if q.get("proof"):
        bits.append("shown by: %s" % ", ".join(docs.get(d, d) for d in q["proof"]))
    if q.get("why"):
        bits.append("asked for: %s" % q["why"])
    return "(%s)" % " · ".join(bits)


def _block(qid, q, docs):
    return ["%s · %s" % (qid, q["ask"]), _meta(q, docs), "[answer %s]" % qid, "", "[end %s]" % qid, "by:", ""]


def _group_lines(g, fields, n, docs):
    out = ["#### %s %d" % (g["entry"], n), ""]
    for f in fields:
        out += _block("%s-%d-%s" % (g["group"], n, f["id"]), dict(f, who=g.get("who")), docs)
    return out


def render(kit, cat, secs, today=None, only=None, heading=None, entries=None):
    """The questionnaire's text (LF line ends). `only`: the ids to write (an update); `heading`: the update's heading;
    `entries` (an update, K396d): {group: {entry n: [field ids]}} - fields written under their entry's number."""
    docs = {d["id"]: d["label"] for d in kit.get("documents") or ()}
    rev = kit["revision"]
    day = today or datetime.date.today().isoformat()
    out = []
    if only is None:
        out += ["# Client questionnaire", "",
                "%s · intake kit revision %d · category %s (%s) · made %s by krokai %s"
                % (HEAD, rev, cat["id"], cat.get("title") or cat["id"], day, __version__), "",
                "How to fill it in:",
                "- Write each answer on the lines between its [answer ...] line and its [end ...] line. Never change "
                "those two lines.",
                "- Keep the client's words as the client said them, in the client's language. An English version, if "
                "one is needed, goes into a separate file - never into an answer.",
                "- Dates: YYYY-MM-DD, or YYYY-MM / YYYY when that is all that is known; «present» for an end that has "
                "not come; «unknown» when the client does not know.",
                "- Under each answer, «by:» names the session it came from (S1, or S1, S2). Each session is one line "
                "under «Sessions».",
                "- A repeated block (a job, a passport): copy it whole, from its heading to its last «by:» line, and "
                "write the next number in the heading and in every [answer] and [end] line of the copy. Where there "
                "is none, write none as the first answer of block 1.",
                "- An answer marked «the attorney answers» is the attorney's. An agent writes nothing there.",
                "- This file holds the client's personal data. It stays in the matter: run `krokai gate` on any part "
                "of it before it goes to another tool or AI.",
                "- `krokai questionnaire check` names every empty required answer, broken line and date it cannot "
                "read.", "",
                "## Sessions", "",
                "One line per conversation or exchange that gave answers, for example: [session S1] spoke: client · "
                "typed: agent · channel: video · on: 2026-12-20 · language: ru",
                "spoke: %s · typed: %s · channel: %s" % (" | ".join(SPOKE), " | ".join(TYPED), " | ".join(CHANNELS)),
                ""]
    else:
        out += ["", "## %s" % (heading or "Added by krokai"), "",
                "%s · intake kit revision %d · category %s · added %s by krokai %s"
                % (HEAD, rev, cat["id"], day, __version__), ""]
    for s in secs:
        body = []
        for it in s["items"]:
            if "note" in it:
                if only is None:
                    body += [it["note"], ""]
            elif "group" in it:
                if only is not None and it["group"] not in only:
                    fmap = {f["id"]: f for f in it["fields"]}
                    for n in sorted((entries or {}).get(it["group"]) or ()):
                        body += ["#### %s %d" % (it["entry"], n), ""]
                        for fid in entries[it["group"]][n]:
                            body += _block("%s-%d-%s" % (it["group"], n, fid), dict(fmap[fid], who=s["who"]), docs)
                    continue
                g = dict(it, who=s["who"])
                body += ["### %s" % it["entry"], it["ask"] + (" (at least one)" if it.get("required") else ""), ""]
                body += _group_lines(g, it["fields"], 1, docs)
            else:
                if only is not None and it["id"] not in only:
                    continue
                q = dict(it, who=s["who"])
                if it.get("title"):
                    body += ["### %s" % it["title"], ""]
                body += _block(it["id"], q, docs)
        if body and [b for b in body if b.startswith("[answer ")]:
            out += ["## %s%s" % (s["title"], " - the attorney answers" if s["who"] == "attorney" else ""), ""] + body
        elif body and only is None:
            out += ["## %s" % s["title"], ""] + body
    return "\n".join(out).rstrip("\n") + "\n"


# ============================================================================================ reading it
def _by_ids(s):
    return [x.strip().upper() for x in re.split(r"[,;\s]+", s.strip()) if x.strip()]


def _fields(s):
    """A session line's «key: value» pairs, whatever stands between them («·», «;», «|», «,»)."""
    ks = list(_KEY.finditer(s))
    out = {}
    for i, k in enumerate(ks):
        end = ks[i + 1].start() if i + 1 < len(ks) else len(s)
        out[k.group(1).lower()] = s[k.end():end].strip().strip("·;|,").strip()
    return out


def parse(text, head=None):
    """{"answers": {id: {"text", "line", "by", "by_line"}}, "sessions": {id: {...}}, "problems": [(line, reason)],
    "revision": the highest kit revision the file names, "category"} - never raises. `head`: the words of the header
    line that names the revision and the category (default this module's HEAD; the request list has its own, K390b2)."""
    head = head or HEAD
    lines = text.split("\n")
    lines = [ln[:-1] if ln.endswith("\r") else ln for ln in lines]
    answers, sessions, probs = {}, {}, []
    rev, cat = None, None
    cur, start, buf = None, 0, []
    i = 0
    while i < len(lines):
        ln, n = lines[i], i + 1
        m = _MARK.match(ln)
        if cur is not None:
            if m and m.group(1).lower() == "end":
                eid = m.group(2).lower()
                if eid != cur:
                    probs.append((n, "[end %s] closes [answer %s] of line %d - one of the two ids is wrong"
                                  % (eid, cur, start)))
                by, by_line = None, None
                if i + 1 < len(lines) and _BY.match(lines[i + 1]):
                    by, by_line = _by_ids(_BY.match(lines[i + 1]).group(1)), i + 2
                    i += 1
                else:
                    probs.append((n, "no «by:» line under [end %s]" % eid))
                if cur in answers:
                    probs.append((start, "%s: answered twice (lines %d and %d) - a copied block not renumbered?"
                                  % (cur, answers[cur]["line"], start)))
                else:
                    answers[cur] = {"text": "\n".join(buf).strip(), "line": start, "by": by or [], "by_line": by_line}
                cur = None
            elif m:
                probs.append((n, "[answer %s] opens before [end %s] (line %d) - an [end] line is missing"
                              % (m.group(2).lower(), cur, start)))
                cur, start, buf = m.group(2).lower(), n, []
            else:
                buf.append(ln)
        elif m and m.group(1).lower() == "answer":
            cur, start, buf = m.group(2).lower(), n, []
        elif m:
            probs.append((n, "[end %s] with no [answer %s] before it" % (m.group(2).lower(), m.group(2).lower())))
        else:
            sm = _SESSION.match(ln)
            if sm:
                sid = sm.group(1).upper()
                f = _fields(sm.group(2))
                if sid in sessions:
                    probs.append((n, "session %s twice (lines %d and %d)" % (sid, sessions[sid]["line"], n)))
                else:
                    sessions[sid] = dict(f, line=n)
            elif head in ln:
                km, cm = _KITLINE.search(ln), _CATLINE.search(ln)
                if km:
                    rev = max(rev or 0, int(km.group(1)))
                if cm and cat is None:
                    cat = cm.group(1)
        i += 1
    if cur is not None:
        probs.append((start, "[answer %s] has no [end %s] line" % (cur, cur)))
    return {"answers": answers, "sessions": sessions, "problems": probs, "revision": rev, "category": cat}


def _word(v):
    return (v or "").strip().split("(")[0].strip().split(" ")[0].lower()


def _date(v):
    """(precision tuple, None) or (None, reason) for a date answer that is not a token."""
    m = _DATE.match(v)
    if not m:
        return None, "«%s» is no date krokai reads: write YYYY-MM-DD, YYYY-MM or YYYY" % v
    y, mo, d = int(m.group(1)), m.group(2), m.group(3)
    try:
        if d:
            datetime.date(y, int(mo), int(d))
        elif mo and not 1 <= int(mo) <= 12:
            raise ValueError
    except ValueError:
        return None, "«%s» is no calendar date" % v
    return tuple(int(x) for x in (y, mo, d) if x), None


def _today():
    return datetime.date.today()


def _future(t):
    td = _today()
    return t > (td.year, td.month, td.day)[:len(t)]


def _session_problems(sessions):
    out = []
    for sid, f in sorted(sessions.items()):
        n = f["line"]
        for key, vocab in (("spoke", SPOKE), ("typed", TYPED), ("channel", CHANNELS)):
            if _word(f.get(key)) not in vocab:
                out.append((n, "session %s: «%s:» is one of %s" % (sid, key, " | ".join(vocab))))
        d = (f.get("on") or "").strip()[:10]
        t, why = _date(d) if d else (None, "no «on:» day")
        if why or (t and len(t) < 3):
            out.append((n, "session %s: «on:» takes the day as YYYY-MM-DD" % sid))
        elif _future(t):
            out.append((n, "session %s: «on:» %s is a day to come" % (sid, d)))
        if not re.fullmatch(r"[a-z]{2,3}", _word(f.get("language"))):
            out.append((n, "session %s: «language:» takes the language the speaker used, e.g. ru or en" % sid))
    return out


def validate(parsed, secs):
    """The questionnaire against its questions: a report dict (see `check`)."""
    singles, groups = expected(secs)
    ans, sessions = parsed["answers"], parsed["sessions"]
    defects = list(parsed["problems"]) + _session_problems(sessions)
    empty, unknown, look, attorney_open, missing, later = [], [], [], [], [], []
    rev = parsed.get("revision")

    def lacks(qid, q):
        # 🔴 K380f: an optional block krokai's kit added after this file was made («since» newer than the revision the
        # file names) was never asked here - a 🟡 line, never a block the file lacks (exit 1, and `close --filing`'s
        # [13] gate on every matter made before the kit grew). A file naming no revision keeps today's reading.
        sv = q.get("since")
        (later if isinstance(sv, int) and not q.get("required") and isinstance(rev, int) and rev < sv
         else missing).append(qid)
    entries = {}
    for aid in ans:
        if aid in singles:
            continue
        m = _ENTRY.match(aid)
        if m and m.group(1) in groups and m.group(3) in groups[m.group(1)][1]:
            entries.setdefault(m.group(1), {}).setdefault(int(m.group(2)), set()).add(m.group(3))
        else:
            defects.append((ans[aid]["line"], "%s: no question of this questionnaire has this id" % aid))
    checks = []                                            # (id, question, answer or None, group entry)
    for qid, q in singles.items():
        if qid not in ans:
            lacks(qid, q)
        checks.append((qid, q, ans.get(qid), None))
    firsts = {g: "%s-1-%s" % (g, next(iter(fields))) for g, (gq, fields) in groups.items()}
    none_groups = {g for g, a in firsts.items() if (ans.get(a) or {}).get("text", "").lower() == "none"}
    for g, (gq, fields) in groups.items():
        got = entries.get(g) or {}
        if not got:
            lacks(g, gq)
            continue
        for n in sorted(got):
            for fid, f in fields.items():
                aid = "%s-%d-%s" % (g, n, fid)
                if aid not in ans:
                    # 🔴 K396d: a question krokai's kit added to every entry of a block after this file was made («since»
                    # on the field) - the entry was written before it was asked: 🟡, never «a copied block lost a field»
                    # (exit 1 on every older file holding a child); a «none» block asks nothing more
                    sv = f.get("since")
                    if isinstance(sv, int) and not f.get("required") and isinstance(rev, int) and rev < sv:
                        if g not in none_groups:
                            later.append(aid)
                        continue
                    defects.append((min(ans["%s-%d-%s" % (g, n, x)]["line"] for x in got[n]),
                                    "%s %d: no [answer %s] - a copied block lost a field (`krokai questionnaire make "
                                    "--update` adds it at the end)" % (gq["entry"], n, aid)))
                else:
                    checks.append((aid, f, ans[aid], (g, n)))
    filled = {ent for _i, _q, a, ent in checks if ent and a and a.get("text")}
    values = {}
    for aid, q, a, ent in checks:
        txt = (a or {}).get("text", "")
        if ent and ent[0] in none_groups:
            if txt and aid != firsts[ent[0]] and ent[1] == 1:
                defects.append((a["line"], "%s: «none» stands in this block's first answer - this one stays empty"
                                % aid))
            continue
        if not txt:
            # a group's required field counts in a block that holds an answer, and in block 1 of a required group
            counts = ent is None or ent in filled or (ent[1] == 1 and groups[ent[0]][0].get("required"))
            if q.get("required") and a is not None and counts:
                (attorney_open if q.get("who") == "attorney" else empty).append((aid, a["line"]))
            continue
        line = a["line"]
        low = txt.lower()
        if low in TOKENS:
            unknown.append((aid, line))
        elif q.get("type") == "date":
            if q.get("ongoing") and low == "present":
                values[aid] = "present"
            else:
                t, why = _date(txt)
                if why:
                    defects.append((line, "%s: %s" % (aid, why)))
                elif q.get("past") and _future(t):
                    defects.append((line, "%s: %s is a day to come - this question asks for one that has passed"
                                    % (aid, txt)))
                else:
                    values[aid] = t
        elif q.get("type") == "choice" and low not in [c.lower() for c in q["choices"]]:
            defects.append((line, "%s: «%s» is not one of: %s" % (aid, txt, " | ".join(q["choices"]))))
        by = a["by"]
        undefined = [s for s in by if s not in sessions]
        if not by:
            defects.append((a["by_line"] or line, "%s: answered, and «by:» names no session - who said it is "
                                                  "unknown" % aid))
        elif undefined:
            defects.append((a["by_line"] or line, "%s: «by:» names %s - no [session] line defines it"
                            % (aid, ", ".join(undefined))))
        ss = [sessions[s] for s in by if s in sessions]
        if q.get("who") == "attorney" and ss and any(_word(s.get("spoke")) != "attorney" for s in ss):
            defects.append((line, "%s: the attorney's answer, and a session of «by:» says someone else spoke" % aid))
        if (q.get("verbatim") and ss and all(_word(s.get("spoke")) == "client" and _word(s.get("language")) in CYRILLIC
                                             for s in ss)
                and not _CYR.search(txt) and len(_LATWORD.findall(txt)) >= 3):
            look.append((line, "%s: every session says the client spoke %s, and this answer holds no Cyrillic letter - "
                               "the client's words, or a translation?" % (aid, "/".join(sorted({_word(s.get(
                                   "language")) for s in ss})))))
    for aid, q, a, ent in checks:
        if not (a and q.get("after") and ent and ent[0] not in none_groups):
            continue
        prev = "%s-%d-%s" % (ent[0], ent[1], q["after"])
        v, w = values.get(aid), values.get(prev)
        if isinstance(v, tuple) and isinstance(w, tuple):
            k = min(len(v), len(w))
            if v[:k] < w[:k]:
                defects.append((a["line"], "%s: %s is before %s (%s)" % (aid, a["text"], prev, ans[prev]["text"])))
    nq =len(singles) + sum(len(f) for _g, f in groups.values())
    req = sum(1 for q in singles.values() if q.get("required")) + sum(           # an optional group's fields count
        1 for gq, f in groups.values() if gq.get("required") for q in f.values() if q.get("required"))  # once filled
    answered = sum(1 for _i, _q, a, _e in checks if a and a.get("text"))
    return {"questions": nq, "required": req, "answered": answered, "defects": sorted(set(defects)),
            "empty_required": sorted(set(empty), key=lambda x: x[1]), "attorney_open": attorney_open,
            "unknown": unknown, "look": look, "missing": sorted(missing), "later": sorted(later),
            # K440f2: a block this file holds whose question krokai's kit reworded after the file was made - the
            # client read the older words (`make --update` changes no line it holds); 🟡, never the exit code
            "reworded": sorted(qid for qid, q in singles.items() if qid in ans and isinstance(q.get("reworded"), int)
                               and isinstance(rev, int) and rev < q["reworded"]),
            "sessions": {k: {x: v for x, v in s.items()} for k, s in sorted(sessions.items())},
            "answers": {k: {"text": v["text"], "by": v["by"], "line": v["line"]} for k, v in ans.items()}}


# ============================================================================================ the commands
def _path(cfg, path):
    return os.path.abspath(path) if path else cfg.abs(cfg.get("questionnaire") or DEFAULT_FILE)


def _rel(p, root):
    try:
        return os.path.relpath(p, root).replace(os.sep, "/")
    except ValueError:                                             # another drive (E-1098)
        return p


def _workspace_category(cfg):
    from .workspace import MANIFEST, workspace_dir
    ws = workspace_dir(cfg)
    p = os.path.join(ws, MANIFEST) if ws else None
    if p and os.path.isfile(p):
        try:
            with io.open(p, encoding="utf-8") as fh:
                return (json.load(fh) or {}).get("category")
        except (OSError, ValueError):
            return None
    return None


def _category(cid, folder=None):
    from .petitions import load
    return load(cid, folder)


_NONE_NOTE = re.compile(r"(?m)^No questions in krokai's data yet for: (.+?) - the attorney asks about them\.\s*$")


def stale_notes(text, cat):
    """[(line, why)] - 🔴 K377 (C13): `make` writes «No questions in krokai's data yet for: ...» once, and `make
    --update` adds the new criteria's questions but changes no line it holds, so the note goes on naming criteria that
    have questions now. Named (🟡), never rewritten: the file is the client's."""
    now = set(criterion_items(cat)[1])
    out = []
    for m in _NONE_NOTE.finditer(text or ""):
        was = [x.strip() for x in m.group(1).split(",") if x.strip()]
        asked = [x for x in was if x not in now]
        if asked:
            out.append((text.count("\n", 0, m.start()) + 1, "the note «No questions in krokai's data yet for: ...» was "
                        "written by an older krokai - questions exist now for: %s (`krokai questionnaire make "
                        "--update` adds them; the note stays as written - delete it by hand)" % ", ".join(asked)))
    return out


def _entry_gaps(ans, groups, lack):
    """K396d: {group: {entry n: [field ids]}} - the fields an entry the file holds lacks (krokai's kit added a question
    to every entry of its block later, or a copy lost one); a block the file lacks whole (`lack`) or answered «none»
    adds nothing here."""
    out = {}
    for g, (_gq, fields) in groups.items():
        if g in lack:
            continue
        if ((ans.get("%s-1-%s" % (g, next(iter(fields)))) or {}).get("text") or "").strip().lower() == "none":
            continue
        nums = sorted({int(m.group(2)) for m in (_ENTRY.match(a) for a in ans) if m and m.group(1) == g})
        for n in nums:
            miss = [fid for fid in fields if "%s-%d-%s" % (g, n, fid) not in ans]
            if miss:
                out.setdefault(g, {})[n] = miss
    return out


def make(cfg, category=None, path=None, update=False, folder=None, printer=print, today=None):
    """`krokai questionnaire make`: write the questionnaire of the matter's category; `update` appends the blocks
    the file lacks and leaves every byte it holds as it is. Exit 0 written, 1 refused, 2 a usage error."""
    p = _path(cfg, path)
    rel = _rel(p, cfg.root)
    try:
        kit = load_kit(folder)
    except ValueError as exc:
        printer("🔴 %s" % exc)
        return 2
    old = None
    if os.path.exists(p):
        if not update:
            printer("🔴 %s exists - nothing written. `krokai questionnaire check` reads it; `krokai questionnaire make "
                    "--update` adds the questions it lacks and changes none of its lines." % rel)
            return 1
        with open(p, "rb") as fh:
            old = fh.read()
    elif update:
        printer("🔴 %s does not exist - `krokai questionnaire make` writes it" % rel)
        return 1
    parsed = parse(old.decode("utf-8-sig", errors="replace")) if old is not None else None
    cid = category or (parsed or {}).get("category") or _workspace_category(cfg)
    if not cid:
        printer("🔴 which category? `--category <id>` (`krokai library --category` lists them), or start the petition "
                "workspace first: `krokai petition init <category>`")
        return 2
    try:
        cat = _category(cid, folder)
    except ValueError as exc:
        printer("🔴 %s" % exc)
        return 2
    secs = build(kit, cat)
    if old is None:
        text = render(kit, cat, secs, today=today)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        singles, groups = expected(secs)
        printer("wrote %s - category %s, %d questions in %d parts (intake kit revision %d)"
                % (rel, cid, len(singles) + sum(len(f) for _g, f in groups.values()), len(secs), kit["revision"]))
    else:
        singles, groups = expected(secs)
        have = set(parsed["answers"])
        lack = [q for q in singles if q not in have] + [g for g in groups if not any(
            a.startswith(g + "-") and _ENTRY.match(a) and _ENTRY.match(a).group(1) == g for a in have)]
        fill = _entry_gaps(parsed["answers"], groups, lack)
        if not lack and not fill:
            printer("%s holds every question of intake kit revision %d for %s - nothing to add" % (rel, kit["revision"],
                                                                                                 cid))
            return 0
        add = render(kit, cat, secs, today=today, only=set(lack), heading="Added by krokai", entries=fill)
        lack = lack + ["%s-%d-%s" % (g, n, f) for g in fill for n in sorted(fill[g]) for f in fill[g][n]]
        nl = b"\r\n" if b"\r\n" in old else b"\n"
        data = add.replace("\n", "\r\n") if nl == b"\r\n" else add
        lead = b"" if old.endswith((b"\n", b"\r")) else nl
        with open(p, "ab") as fh:
            fh.write(lead + data.encode("utf-8"))
        printer("added %d question block(s) at the end of %s: %s - no line it held was changed"
                % (len(lack), rel, ", ".join(lack)))
        for n_, why in stale_notes(old.decode("utf-8-sig", errors="replace"), cat):
            printer("🟡 line %d: %s" % (n_, why))
    printer("This file holds the client's personal data: it stays in the matter, and `krokai gate` reads any part "
            "of it before it goes to another tool or AI.")
    printer("next: fill the answers between their lines (the client's own words), one [session] line per "
            "conversation, then `krokai questionnaire check`.")
    return 0


def report_lines(rep, rel):
    out = ["questionnaire %s - category %s, intake kit revision %s: %d questions, %d required; answered %d"
           % (rel, rep.get("category") or "?", rep.get("revision") or "?", rep["questions"], rep["required"],
              rep["answered"])]
    if rep["defects"]:
        out.append("🔴 %d to fix - a line krokai cannot read, or a value it cannot use:" % len(rep["defects"]))
        out += ["   line %d: %s" % (n, why) for n, why in rep["defects"]]
    if rep["missing"]:
        out.append("🔴 question blocks this file lacks (deleted, or added to krokai's kit later): %s - `krokai "
                   "questionnaire make --update` adds them at the end" % ", ".join(rep["missing"]))
    if rep.get("later"):                                   # K380f: asked by krokai's kit after this file was made
        out.append("🟡 question blocks krokai's kit added after this file was made (intake kit revision %s): %s - `krokai "
                   "questionnaire make --update` adds them at the end; never the exit code"
                   % (rep.get("revision") or "?", ", ".join(rep["later"])))
    if rep.get("reworded"):                                # K440f2: reworded by krokai's kit after this file was made
        out.append("🟡 questions krokai's kit reworded after this file was made (intake kit revision %s): %s - the "
                   "client was asked in the older words, and `krokai questionnaire make --update` changes no line this "
                   "file holds: a new file holds the kit's words now (`krokai questionnaire make --file <a new path>`) - "
                   "ask again where the answer may differ; never the exit code"
                   % (rep.get("revision") or "?", ", ".join(rep["reworded"])))
    if rep["empty_required"]:
        out.append("❗ %d required, still empty:" % len(rep["empty_required"]))
        out += ["   %s (line %d)" % (i, n) for i, n in rep["empty_required"]]
    if rep["attorney_open"]:
        out.append("❗ the attorney's, still empty: %s" % ", ".join(i for i, _n in rep["attorney_open"]))
    if rep["unknown"]:
        out.append("   «unknown» - the client does not know: %s" % ", ".join(i for i, _n in rep["unknown"]))
    if rep["look"]:
        out.append("🟡 to read (krokai lists; a person decides):")
        out += ["   line %d: %s" % (n, why) for n, why in rep["look"]]
    if not (rep["defects"] or rep["missing"] or rep["empty_required"] or rep["attorney_open"]):
        out.append("every required answer is written and every line reads - what the answers say is for the team "
                   "and the attorney to weigh")
    return out


def state(cfg, path=None, category=None, folder=None):
    """`check`'s reading without its printing - `close` [13] and `krokai next` read the same (K401). Returns (exit
    code, the report or None, the file's path relative to the matter, the lines `check` prints)."""
    p = _path(cfg, path)
    rel = _rel(p, cfg.root)
    if not os.path.isfile(p):
        return 3, None, rel, ["no questionnaire at %s - `krokai questionnaire make --category <id>` writes it" % rel]
    with open(p, "rb") as fh:
        raw = fh.read()
    parsed = parse(raw.decode("utf-8-sig", errors="replace"))
    cid = category or parsed["category"] or _workspace_category(cfg)
    try:
        kit, cat = load_kit(folder), _category(cid or "", folder)
    except ValueError as exc:
        return 1, None, rel, ["🔴 %s - the file's header line names its category (or pass --category)" % exc]
    rep = validate(parsed, build(kit, cat))
    rep["look"] += stale_notes(raw.decode("utf-8-sig", errors="replace"), cat)
    rep.update(file=rel, category=cid, revision=parsed["revision"], kit_revision=kit["revision"])
    if rep["defects"] or rep["missing"]:
        code = 1
    elif rep["empty_required"] or rep["attorney_open"]:
        code = 4
    else:
        code = 0
    return code, rep, rel, report_lines(rep, rel)


def check(cfg, path=None, category=None, as_json=False, folder=None, printer=print):
    """`krokai questionnaire check`: the file against its questions. Exit 0 complete; 1 a line or a value to fix (or
    blocks missing); 3 no file; 4 readable, required answers still empty."""
    code, rep, _rel_path, lines = state(cfg, path, category, folder)
    if as_json and rep is not None:
        printer(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        for ln in lines:
            printer(ln)
    return code


# ============================================================================================ the letter writers
# 🔴 K380f (design K380b D11, 2026-12-22): the support-letters register (K380c-K380e3) showed what a person recorded about
# each letter wherever the team reads - and nothing at intake fed it: the questionnaire asked the client nothing about
# the people who would write the letters. The AAO decision behind the register (FEB042026_01B2203) turned on a letter
# whose writer disowned it; what the client said about that writer at intake is the first record of who the writer is.
# The kit's «letter-writer» block asks it; its answers are the client's words - `krokai letters` sets them beside the
# letters as LEADS a person reads and never writes them into the register (the layer rule: `letter_register` sits
# below this module and takes them as data from `cli`).
LETTER_GROUP = "letter-writer"


def letter_writers(cfg, path=None):
    """The letter writers the client named: {"file", "group", "revision", "block", "none", "writers": [{"n", "line",
    "fields": {field id: text}}], "problem"} - None when the matter has no questionnaire. «block»: the file holds the
    group; «none»: block 1's name says none. Never raises: a file krokai cannot read gives «problem»."""
    p = _path(cfg, path)
    if not os.path.isfile(p):
        return None
    rel = _rel(p, cfg.root)
    try:
        with open(p, "rb") as fh:
            parsed = parse(fh.read().decode("utf-8-sig", errors="replace"))
    except OSError as exc:
        return {"file": rel, "group": LETTER_GROUP, "problem": type(exc).__name__, "writers": []}
    by_n = {}
    for aid, a in parsed["answers"].items():
        m = _ENTRY.match(aid)
        if m and m.group(1) == LETTER_GROUP:
            by_n.setdefault(int(m.group(2)), {})[m.group(3)] = a
    writers, none = [], False
    for n in sorted(by_n):
        f = {k: " ".join((a.get("text") or "").split()) for k, a in by_n[n].items()}
        if n == 1 and f.get("name", "").lower() == "none":
            none = True
            continue
        if any(f.values()):
            writers.append({"n": n, "line": min(a["line"] for a in by_n[n].values()), "fields": f})
    return {"file": rel, "group": LETTER_GROUP, "revision": parsed["revision"], "block": bool(by_n), "none": none,
            "writers": writers, "problem": None}
