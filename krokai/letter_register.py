# -*- coding: utf-8 -*-
"""K380c (design K380b D1-D4, D6, D9, D12-D13): the support-letters register - what a PERSON states about each support
letter, each statement sliced from the letter's own file, kept in `.krokai/letters.jsonl` beside the evidence record.

🔴 K380 (2026-12-22): a matter's support letters carried nothing beyond their text - no signer, no relation the letter
states, no CV, no signed date - and an AAO decision (FEB042026_01B2203, 2026) gave no weight to a letter its named writer
disowned, because nothing showed what had been asked of her. Four architecture opinions (private record K380b) agreed that
a person's statement must be the record and that krokai may only set statements beside the matter's own files.

What it is: one ENTRY per exhibit id a person registered as a support statement (`krokai letters add <id> --kind ...`):
its kind, and per signer (1, 2 ...) the printed name and position SLICED from the file between the person's anchors (a
typed name has no option: the words come from the file, the way `facts add` slices), «no signature block found», the
letter's own words on its writer's relation (a slice - there is no relation vocabulary, and no word of krokai's says what a
relation means), the CV (an exhibit the evidence record holds, «none-expected», or «in-letter»), and the date the letter
prints (a slice, «no date found», or a day typed by the person and printed as resting on that person's word). The file
is append-only: the last statement per letter, signer and field holds; the earlier lines stay as its history. A line
krokai cannot read is named with its number and `krokai letters` exits 1 until a person repairs it.

Candidates, never entries: exhibits a tier A / B draft's exhibit list captions as a letter (`letters.letters_named`) and
exhibits of banked facts whose «Doc kind» is letter. Nothing registers itself; `krokai letters exclude <id> --why` records
that a candidate is not a support statement, and a caption that still names it stays in view.

In `check` (K380c2): the wording comparison (`letters.scan`) compares the captioned letters ∪ the registered exhibits −
the excluded ones, the two id lists handed over by `compare_sets`; one advisory line, REPORT.md «## Letters register» and
result.json «letters_register» (`check_scan`) name the candidates nobody registered, the exclusions a caption still
names, the lines krokai cannot read and the registered letters still holding a placeholder - never the exit code.

Ties and leads (K380d, design D5): a TIE is what a person states about how a signer is tied to the client
(`krokai letters tie <id> --fact F-002 --kind co-author`), each anchored to a fact of the fact bank - the fact carries the
slice, so a tie is never typed prose. A LEAD is what krokai finds and never calls a tie: the signer's sliced name standing
in a banked fact's slice, in another registered letter's name, and the casefile «beneficiary» standing in the CV recorded
for that signer - each lead names what was searched, so «none» reads against its search, and ends «a name match - read
both». A signer with no tie stated reads «no tie stated» - never a word about what that means.

Staleness and history (K380d2, design D2, D9): each CURRENT statement - the folded one, never the history - is compared
with the disk: a slice whose file's bytes differ from the sha256 it stored reads «the file changed since this statement
(line N) - re-check the slice», with whether its words still stand in the file's text now; a tie whose fact's words (or
exhibit) in the bank differ from those it stored reads «F-002 changed since this tie (line N) - re-check the tie». A
changed file is still held, so neither moves the exit code (D9: 1 only for a broken register). `krokai letters <id>`
(`show <id>`) prints one entry - its block, ties, leads and changed files, no candidate list; `--history` prints every
line of the register (or of one entry) with its number, who stated it and when, and whether it still holds or which line
superseded it - a line krokai cannot read is named with its reason.

The register is the team's work-product record: nothing in it is filed, and nothing in it decides anything. It holds
third parties' names as the letters print them - local, like the evidence record. It cannot see: what a letter's words
are worth, whether a tie or a lead matters (krokai sets them side by side; a person decides what they mean), a name
spelled another way (another script, a transliteration), who drafted a letter or how it came (a later part records what
a person states), a picture page (no slice possible)."""
from __future__ import annotations

import datetime
import io
import json
import os
import re

from . import __version__

REGISTER = os.path.join(".krokai", "letters.jsonl")
HEADER = {"_doc": "krokai letters register (K380c): one line per statement a person made about a support letter - "
                  "appended, never rewritten; the last statement per letter, signer and field holds and the earlier ones "
                  "stay as its history. Read it with `krokai letters`; write it with `krokai letters add | exclude | "
                  "include`. Nothing in it is filed and nothing in it decides anything.",
          "version": 1}
KINDS = ("letter", "expert-opinion", "declaration", "affidavit", "employer-letter", "other")
EVENTS = ("letter", "signer", "relation", "cv", "date", "exclude", "include", "tie", "came", "link")
CV_WORDS = ("none-expected", "in-letter")
# K380d (design D5): what a person may state a tie to be - a kind of connection, never a characterization of the signer
TIE_KINDS = ("co-author", "collaborator", "supervisor", "supervisee", "colleague", "employer", "same-employer", "client",
             "customer", "funder", "co-inventor", "family", "other")
# typed tie words refused beside `slots.STOP_WORDS`: an agent typing «independent reviewer» into --words would put the
# word into krokai's own output (the K316 study measured agents writing text to clear a line)
TIE_REFUSED = re.compile(r"(?<![a-z])(independen[a-z]*|impartial[a-z]*|unbiased|disinterested)")
NO_TIE = "no tie stated"
LEAD_END = "a name match - read both"
SIDE_BY_SIDE = ("Ties are what a person stated, each on a banked fact; leads are name matches krokai found - krokai sets "
                "them side by side, and a person decides what they mean.")
PRESENCE = ("presence, never adequacy - krokai lists what a person recorded; what a letter shows is the attorney's "
            "decision")
STANDING = ("How a letter came is recorded as stated, and each line is a person's statement or the letter's own words, "
            "sliced from its file; krokai never contacts a signer and never decides who wrote a letter or what it shows.")
# K380e (design D7): how a letter came and who drafted it - a person's statements, printed beside the evidence record's
# origin and source of the letter's file and never merged with them; files linked to a letter (the request sent to the
# signer, the signer's own reply, an e-signature certificate) are listed, never interpreted. The AAO gave no weight to a
# letter its named writer disowned and found no record of what had been asked of him (FEB042026_01B2203).
VIA = ("signer", "client", "team", "e-signature", "unknown")
DRAFTED = ("signer", "team", "client", "unknown")
LINK_ROLES = ("request", "reply", "e-signature-certificate")
STALE_LINK = "the file changed since this link (line %d)"
# K380d2 (design D2): a current statement whose file - or a tie whose fact - changed after it was made, named on its own
# line; never the exit code (D9: a changed file is still held)
STALE = "the file changed since this statement (line %d) - re-check the slice"
STALE_TIE = "%s changed since this tie (line %d) - re-check the tie"
SLICE_WARN = {"name": 80, "position": 240, "relation": 600, "date": 40}
_SHA = re.compile(r"[0-9a-f]{64}")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
CAP = 40


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def register_path(root):
    return os.path.join(root, REGISTER)


# ------------------------------------------------------------------------------------------------- reading the record
def _slice_ok(s):
    return (isinstance(s, dict) and isinstance(s.get("file"), str) and s["file"].strip()
            and _SHA.fullmatch(str(s.get("sha256") or "")) and isinstance(s.get("text"), str) and s["text"].strip())


def _invalid(ev):
    """Why a line is no statement this register holds - "" when it is one."""
    kind = ev.get("event")
    if kind not in EVENTS:
        if isinstance(kind, str) and kind.replace("_", "").isalpha():
            return ("event «%s» is not one this krokai reads (written by %s) - update krokai before relying on this "
                    "register; never edit the line" % (kind, ev.get("by") or "?"))
        return "no event of %s" % "/".join(EVENTS)
    if not isinstance(ev.get("exhibit"), str) or not ev["exhibit"].strip():
        return "%s: no exhibit id" % kind
    if not isinstance(ev.get("by"), str) or not ev["by"].strip():
        return "%s %s: no «by» - who stated it" % (kind, ev["exhibit"])
    if kind in ("signer", "relation", "cv", "tie") and not (isinstance(ev.get("signer"), int) and ev["signer"] >= 1):
        return "%s %s: no signer number (1, 2 ...)" % (kind, ev["exhibit"])
    if kind == "letter" and ev.get("kind") not in KINDS:
        return "letter %s: kind «%s» is none of %s" % (ev["exhibit"], ev.get("kind"), ", ".join(KINDS))
    if kind == "signer":
        if ev.get("no_signature") is not True and "name" not in ev and "position" not in ev:
            return "signer %s: no name, position or «no signature found»" % ev["exhibit"]
        for f in ("name", "position"):
            if f in ev and not _slice_ok(ev[f]):
                return "signer %s: its %s is no slice (file, sha256, text)" % (ev["exhibit"], f)
    if kind == "relation" and not _slice_ok(ev.get("words")):
        return "relation %s: its words are no slice (file, sha256, text)" % ev["exhibit"]
    if kind == "cv" and (not isinstance(ev.get("cv"), str) or not ev["cv"].strip()):
        return "cv %s: no CV id or word" % ev["exhibit"]
    if kind == "date":
        n = sum(1 for k in ("date", "no_date", "day") if k in ev)
        if n != 1 or ("date" in ev and not _slice_ok(ev["date"])) or ("no_date" in ev and ev["no_date"] is not True) \
                or ("day" in ev and not _DAY.fullmatch(str(ev["day"]))):
            return "date %s: not one of a slice, «no date found» or a day YYYY-MM-DD" % ev["exhibit"]
    if kind == "exclude" and (not isinstance(ev.get("why"), str) or not ev["why"].strip()):
        return "exclude %s: no «why»" % ev["exhibit"]
    if kind == "tie":
        if not re.fullmatch(r"F-\d{3,}", str(ev.get("fact") or "")):
            return "tie %s: no fact id (F-001)" % ev["exhibit"]
        if ev.get("kind") not in TIE_KINDS:
            return "tie %s: kind «%s» is none of %s" % (ev["exhibit"], ev.get("kind"), ", ".join(TIE_KINDS))
        for f in ("words", "when", "why", "fact_exhibit", "fact_words"):
            if f in ev and not isinstance(ev[f], str):
                return "tie %s: its %s is no text" % (ev["exhibit"], f)
        if ev["kind"] == "other" and not (ev.get("words") or "").strip() and ev.get("withdrawn") is not True:
            return "tie %s: kind other with no words" % ev["exhibit"]
        if "withdrawn" in ev and (ev["withdrawn"] is not True or not (ev.get("why") or "").strip()):
            return "tie %s: a withdrawal with no «why»" % ev["exhibit"]
    if kind == "came":
        if "via" not in ev and "drafted_by" not in ev:
            return "came %s: neither «via» nor «drafted_by»" % ev["exhibit"]
        for f, words in (("via", VIA), ("drafted_by", DRAFTED)):
            if f in ev and ev[f] not in words:
                return "came %s: %s «%s» is none of %s" % (ev["exhibit"], f, ev[f], ", ".join(words))
    if kind == "link":
        if ev.get("role") not in LINK_ROLES:
            return "link %s: role «%s» is none of %s" % (ev["exhibit"], ev.get("role"), ", ".join(LINK_ROLES))
        if not (isinstance(ev.get("file"), str) and ev["file"].strip() and _SHA.fullmatch(str(ev.get("sha256") or ""))):
            return "link %s: no file and sha256" % ev["exhibit"]
        if "signer" in ev and not (isinstance(ev["signer"], int) and ev["signer"] >= 1):
            return "link %s: its signer is no number (1, 2 ...)" % ev["exhibit"]
        if "withdrawn" in ev and (ev["withdrawn"] is not True or not (ev.get("why") or "").strip()):
            return "link %s: a withdrawal with no «why»" % ev["exhibit"]
    return ""


def read(root):
    """(events, problems): the statements in file order and (line, reason) for each line that is none; events is None
    when the matter has no register. A byte-order mark (an editor's save) is read past."""
    p = register_path(root)
    if not os.path.isfile(p):
        return None, []
    events, problems = [], []
    with io.open(p, encoding="utf-8-sig", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            s = line.strip()
            if not s:
                continue
            try:
                ev = json.loads(s)
            except ValueError as exc:
                problems.append((n, "not a JSON line (%s)" % exc))
                continue
            if not isinstance(ev, dict):
                problems.append((n, "not a JSON object"))
                continue
            if "_doc" in ev and "event" not in ev:
                continue                                             # the header
            why = _invalid(ev)
            if why:
                problems.append((n, why))
                continue
            ev["_line"] = n
            events.append(ev)
    return events, problems


def fold(events):
    """(entries, problems): {exhibit: entry} - the last statement per (exhibit, signer, field), every line kept in
    «lines»; (line, reason) for a statement about an exhibit no `letter` line registered before it."""
    out, problems = {}, []
    for ev in events or ():
        eid, kind = ev["exhibit"], ev["event"]
        e = out.setdefault(eid, {"exhibit": eid, "kind": None, "signers": {}, "date": None, "excluded": None,
                                 "lines": [], "ties": {}, "came": {}, "links": {}})
        if kind in ("signer", "relation", "cv", "date", "tie", "came", "link") and e["kind"] is None:
            problems.append((ev["_line"], "%s %s: no `letter` line registers %s before it" % (kind, eid, eid)))
            continue
        e["lines"].append(ev["_line"])
        if kind == "letter":
            e["kind"] = ev
        elif kind == "signer":
            s = e["signers"].setdefault(ev["signer"], {})
            if ev.get("no_signature") is True:
                s["signature"] = ev
            elif "name" in ev:
                s["signature"] = ev
            if "position" in ev:
                s["position"] = ev
        elif kind == "relation":
            e["signers"].setdefault(ev["signer"], {})["relation"] = ev
        elif kind == "cv":
            e["signers"].setdefault(ev["signer"], {})["cv"] = ev
        elif kind == "date":
            e["date"] = ev
        elif kind == "exclude":
            e["excluded"] = ev
        elif kind == "include":
            e["excluded"] = None
        elif kind == "tie":
            # K380d: kept beside the signers, never inside them - `check`'s count of signers recorded stays what the
            # signer statements made it; the last statement per (signer, fact, kind) holds, a withdrawal included
            e["ties"][(ev["signer"], ev["fact"], ev["kind"])] = ev
        elif kind == "came":
            # K380e: how it came and who drafted it fold apart - stating one leaves the other standing
            for f in ("via", "drafted_by"):
                if f in ev:
                    e["came"][f] = ev
        elif kind == "link":
            # K380e: the last statement per (signer - 0 for the letter as a whole -, role, file) holds, a withdrawal too
            e["links"][(ev.get("signer") or 0, ev["role"], ev["file"])] = ev
    return out, problems


def load(root):
    """(entries, problems, exists) - the folded register and every line krokai could not take."""
    events, problems = read(root)
    entries, more = fold(events)
    return entries, problems + more, events is not None


def registered(entries):
    """The ids a person registered and did not exclude."""
    return sorted((e for e, v in entries.items() if v["kind"] and not v["excluded"]), key=_idkey)


def _idkey(e):
    m = re.match(r"([A-Za-z]*)-?(\d+)(.*)$", e or "")
    return (m.group(1).upper(), int(m.group(2)), m.group(3)) if m else ((e or "").upper(), 0, "")


# --------------------------------------------------------------------------------------------------------- candidates
def candidate_sources(cfg, docs):
    """({id: [draft files]}, {id: [fact ids]}) - exhibits a tier A / B draft's exhibit list captions as a letter, and
    exhibits of banked facts whose «Doc kind» is letter (the slot value `agents --petition` names for a letter about the
    work)."""
    from .letters import letters_named
    named = letters_named(docs or [], cfg)
    from .factbank import read_bank
    bank = read_bank(cfg.abs(cfg["fact_bank"])) if cfg["fact_bank"] else None
    facts = {}
    for fid, e in sorted((bank or {}).items()):
        if (e.get("doc kind") or "").strip().lower() == "letter" and (e.get("exhibit") or "").strip():
            facts.setdefault(e["exhibit"].strip(), []).append(fid)
    return named, facts


def file_letters(cfg, docs):
    """K380f (design D11): {normcase absolute path: (id, "registered" | "candidate")} - the files of the letters a
    person registered and of the candidates nobody registered or excluded, found as every other reader finds an
    exhibit's files (`exhibit_files`). The request list counts them under its lines; {} when there is none."""
    entries, _problems, _exists = load(cfg.root)
    regs = registered(entries)
    excl = {e for e, v in entries.items() if v["excluded"]}
    ids = sorted(set(regs) | {e for e in candidates(cfg, docs) if e not in excl}, key=_idkey)
    if not ids:
        return {}
    from .exhibit_quote import exhibit_files
    return {os.path.normcase(os.path.abspath(p)): (eid, "registered" if eid in regs else "candidate")
            for eid, paths in exhibit_files(cfg, ids).items() for p in paths}


def _where(files, fids):
    return ["captioned as a letter in %s" % f for f in files] + ["fact %s says doc-kind letter" % f for f in fids]


def candidates(cfg, docs):
    """{id: [where]} - the candidates of `candidate_sources`, each with where it is named."""
    named, facts = candidate_sources(cfg, docs)
    out = {}
    for eid, files in named.items():
        out.setdefault(eid, []).extend(_where(files, ()))
    for eid, fids in facts.items():
        out.setdefault(eid, []).extend(_where((), fids))
    return out


# ------------------------------------------------------------------------------------------------------------ writing
def append(root, events):
    """Append `events` (the header first, when the file is new) - one JSON line each, synced before it returns; a last
    line a crash left without its line end gets one first (the evidence record's writer, K374)."""
    p = register_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    lead, lines = "", []
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        lines.append(json.dumps(HEADER, ensure_ascii=False))
    else:
        with open(p, "rb") as fh:
            fh.seek(-1, os.SEEK_END)
            if fh.read() != b"\n":
                lead = "\n"
    lines += [json.dumps({k: v for k, v in e.items() if not k.startswith("_") and v is not None}, ensure_ascii=False)
              for e in events]
    with io.open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(lead + "".join(ln + "\n" for ln in lines))
        fh.flush()
        os.fsync(fh.fileno())


def _rel(path, root):
    from .evidence import rel
    return rel(path, root)


def _exhibit_file(cfg, eid, file_arg, printer):
    """(path, rc): the ONE file a statement about exhibit `eid` is sliced from - --file when given, else the file the
    exhibit's id names (its name, or the evidence record - K403); several different files are refused, each named."""
    from .exhibit_quote import exhibit_files
    from .facts import _sha
    if file_arg:
        path = cfg.abs(file_arg)
        if not os.path.isfile(path):
            printer("🔴 --file %s does not exist." % file_arg)
            return None, 3
        return path, 0
    found = exhibit_files(cfg, [eid]).get(eid) or []
    if not found:
        printer("🔴 no file carries exhibit %s in its name or in the evidence record under %s." % (
            eid, ", ".join(str(d) for d in cfg["exhibits"] or ()) or "-"))
        printer("   Give the file its id once: `krokai evidence add <file> --exhibit %s --apply`, or name it with "
                "--file <path>." % eid)
        return None, 3
    groups = {}
    for p in found:
        groups.setdefault(_sha(p), []).append(p)
    if len(groups) > 1:
        printer("🔴 exhibit %s has %d different files (an original and its translation?) - refusing to pick one; "
                "name the one you slice from:" % (eid, len(groups)))
        for h, ps in groups.items():
            printer("     --file \"%s\"   (sha256 %s)" % (_rel(ps[0], cfg.root), h[:12]))
        return None, 3
    return found[0], 0


def _text_of(cfg, path):
    """(text, why): the file's text as krokai's corpus reads it (the text `facts add` slices), or the reason it has
    none (a picture, a scan without a text layer)."""
    from .corpus import Corpus
    corpus = Corpus([], files=[path], derived_re=None, cache_dir=cfg.cache, quiet=True)
    if path not in corpus.paths:
        return None, corpus.stub_why.get(path) or ("unreadable" if corpus.unreadable else "no text")
    return corpus.text_of(path), ""


def _cut(text, a_from, a_to, what, printer):
    """(slice text, from, to) or None after a loud refusal: the words between the anchors (`bank add`'s slicing and
    its refusals), or - with no --*-to - the one place the start anchor's own words stand."""
    from .bank_add import _find_all, _norm_anchor, _slice
    nfrom, nto = _norm_anchor(a_from), _norm_anchor(a_to) if a_to else ""
    if not nfrom:
        printer("🔴 --%s-from must carry words of the letter." % what)
        return None
    if not nto:
        hits = _find_all(text, nfrom)
        if len(hits) != 1:
            printer("🔴 --%s-from: its words stand %d time(s) in the file - give words that stand once, or add "
                    "--%s-to." % (what, len(hits), what))
            return None
        return text[hits[0]:hits[0] + len(nfrom)], nfrom, ""
    said = []
    span, _rc = _slice(text, nfrom, nto, None, said.append)
    if not span:
        printer("🔴 --%s-from / --%s-to:" % (what, what))
        for s in said:
            printer("   " + s)
        return None
    return text[span[0]:span[1]], nfrom, nto


def _say_slice(s):
    return "«%s»" % " ".join((s or "").split())


def add(cfg, a, printer=print):
    """`krokai letters add <id>` - register a support letter or add statements about it. Dry-run unless --apply."""
    from .evidence import recorded_ids
    from .exhibit_check import id_of
    eid = id_of(a.exhibit or "")
    if not eid:
        printer("🔴 «%s» is not an exhibit id krokai reads (a series letter and a number: A-4, B-12)." % a.exhibit)
        return 2
    by = (getattr(a, "by", None) or "").strip()
    if not by:
        printer("🔴 --by is required: who states this (a name or initials) - krokai keeps no identity of its own, and an "
                "unsigned statement is no record.")
        return 2
    sn = getattr(a, "signer", None) or 1
    if sn < 1:
        printer("🔴 --signer counts from 1.")
        return 2
    asked = {f: (getattr(a, "%s_from" % f, None), getattr(a, "%s_to" % f, None))
             for f in ("name", "position", "relation", "date")}
    for f, (fr, to) in asked.items():
        if to and not fr:
            printer("🔴 --%s-to goes with --%s-from." % (f, f))
            return 2
    nosig, nodate, day = bool(getattr(a, "no_signature_found", False)), bool(getattr(a, "no_date_found", False)), \
        (getattr(a, "date", None) or "").strip()
    if nosig and (asked["name"][0] or asked["position"][0]):
        printer("🔴 --no-signature-found says the letter has no signature block: give it alone, or slice the name and "
                "the position.")
        return 2
    if sum(bool(x) for x in (asked["date"][0], nodate, day)) > 1:
        printer("🔴 the letter's date: give ONE of --date-from (a slice), --no-date-found, --date YYYY-MM-DD.")
        return 2
    if day:
        try:
            datetime.date.fromisoformat(day)
        except ValueError:
            printer("🔴 --date %s is not a day YYYY-MM-DD." % day)
            return 2
    kind = getattr(a, "kind", None)
    cv = (getattr(a, "cv", None) or "").strip()
    via, drafted = (getattr(a, "via", None) or "").strip(), (getattr(a, "drafted_by", None) or "").strip()
    entries, problems, _exists = load(cfg.root)
    for n, why in problems[:5]:
        printer("🟡 the register's line %d cannot be read (%s) - `krokai letters` names every such line." % (n, why))
    known = entries.get(eid)
    if not (known and known["kind"]) and not kind:
        printer("🔴 %s is not registered yet: give --kind (%s) - what a person reads the document to be."
                % (eid, " | ".join(KINDS)))
        return 2
    wants_slice = any(fr for fr, _to in asked.values())
    if not (kind or wants_slice or nosig or nodate or day or cv or via or drafted):
        printer("🔴 nothing to record: give --kind, a slice (--name-from, --position-from, --relation-from, "
                "--date-from), --no-signature-found, --cv, --no-date-found, --date, --via or --drafted-by.")
        return 2
    if cv and cv not in CV_WORDS:
        cid = id_of(cv)
        held = {e for e in recorded_ids(cfg).values()}
        if not cid or cid not in held:
            printer("🔴 --cv %s: not an exhibit the evidence record holds - take the CV in first (`krokai evidence add "
                    "<file> --exhibit <id> --origin ... --apply`), or give %s." % (cv, " | ".join(CV_WORDS)))
            return 3
        if cid == eid:
            printer("🔴 --cv %s is the letter itself - a CV bound into the letter's own exhibit is --cv in-letter." % cv)
            return 2
        cv = cid
    base = {"exhibit": eid, "by": by, "at": _now(), "krokai": __version__}
    events, shown = [], []
    path = rel = sha = None
    if wants_slice:
        path, rc = _exhibit_file(cfg, eid, getattr(a, "file", None), printer)
        if not path:
            return rc
        text, why = _text_of(cfg, path)
        rel = _rel(path, cfg.root)
        if text is None:
            printer("🔴 %s has no text a statement can be sliced from (%s) - read the page by eye (a picture holds no "
                    "text krokai checked); record --no-signature-found / --no-date-found or --date only if you read "
                    "them there." % (rel, why))
            return 3
        from .facts import _sha
        sha = _sha(path)
        printer("exhibit : %s -> %s (sha256 %s)" % (eid, rel, sha[:12]))
    else:
        printer("exhibit : %s" % eid)
    cut = {}
    for f, (fr, to) in asked.items():
        if not fr:
            continue
        got = _cut(text, fr, to, f, printer)
        if got is None:
            return 3
        sl, nfrom, nto = got
        if len(sl) > SLICE_WARN[f]:
            printer("   🟡 a %d-character %s slice - slice the %s only." % (len(sl), f, {
                "name": "printed name", "position": "position and organisation", "relation": "sentence that says it",
                "date": "date the letter prints"}[f]))
        cut[f] = {"file": rel, "sha256": sha, "text": sl, "from": nfrom, "to": nto or None}
    if kind and (not known or not known["kind"] or known["kind"].get("kind") != kind):
        events.append(dict(base, event="letter", kind=kind))
        shown.append("kind    : %s%s" % (kind, " (was %s)" % known["kind"]["kind"] if known and known["kind"] else ""))
    sig = {}
    if nosig:
        sig["no_signature"] = True
        shown.append("signer %d: no signature block found - as %s read the letter" % (sn, by))
    for f in ("name", "position"):
        if f in cut:
            sig[f] = cut[f]
            shown.append("signer %d %-8s: %s" % (sn, f, _say_slice(cut[f]["text"])))
    if sig:
        events.append(dict(base, event="signer", signer=sn, **sig))
    if "relation" in cut:
        events.append(dict(base, event="relation", signer=sn, words=cut["relation"]))
        shown.append("signer %d: the letter's words on its writer's relation: %s" % (sn, _say_slice(cut["relation"]["text"])))
    if cv:
        events.append(dict(base, event="cv", signer=sn, cv=cv))
        shown.append("signer %d CV: %s" % (sn, cv))
    if "date" in cut:
        events.append(dict(base, event="date", date=cut["date"]))
        shown.append("date    : %s - the date the letter prints" % _say_slice(cut["date"]["text"]))
    elif nodate:
        events.append(dict(base, event="date", no_date=True))
        shown.append("date    : no date found - as %s read the letter" % by)
    elif day:
        events.append(dict(base, event="date", day=day))
        shown.append("date    : %s - typed by %s, resting on that person's word (no slice)" % (day, by))
    # K380e (design D7): how it came / who drafted it - only what differs from the statement that holds now
    cur = (known or {}).get("came") or {}
    came = {f: w for f, w in (("via", via), ("drafted_by", drafted)) if w and (cur.get(f) or {}).get(f) != w}
    if came:
        events.append(dict(base, event="came", **came))
        shown.append("came    : %s - as %s states it" % (_came_words(came), by))
    if not events:
        printer("nothing new: the register already holds %s as %s." % (eid, kind))
        return 0
    for ln in shown:
        printer(ln)
    if came:
        from .exhibit_quote import exhibit_files
        merged = dict({f: (cur.get(f) or {}).get(f) for f in ("via", "drafted_by")}, **came)
        for ln in _record_lines(cfg, {"now": {}}, exhibit_files(cfg, [eid]).get(eid) or [], merged):
            printer(ln)
    if path:
        for ln in placeholder_lines(cfg, [path]):
            printer(ln)
    if not getattr(a, "apply", False):
        printer("dry-run - nothing written; add --apply to write %d line(s) to %s." % (len(events),
                                                                                      REGISTER.replace(os.sep, "/")))
        return 0
    append(cfg.root, events)
    printer("written: %d line(s) to %s." % (len(events), REGISTER.replace(os.sep, "/")))
    return 0


def exclude(cfg, exhibit, why, by, apply, printer=print, include=False):
    """`krokai letters exclude <id> --why` (or `include <id>`) - a person states that a candidate is not a support
    statement (or takes that back). Dry-run unless --apply."""
    from .exhibit_check import id_of
    eid = id_of(exhibit or "")
    if not eid:
        printer("🔴 «%s» is not an exhibit id krokai reads (a series letter and a number: A-4, B-12)." % exhibit)
        return 2
    if not (by or "").strip():
        printer("🔴 --by is required: who states this (a name or initials).")
        return 2
    entries, _probs, _ex = load(cfg.root)
    e = entries.get(eid)
    if include:
        if not (e and e["excluded"]):
            printer("🔴 %s is not excluded - nothing to take back." % eid)
            return 2
        ev = {"event": "include", "exhibit": eid, "by": by.strip(), "at": _now(), "krokai": __version__}
        printer("include : %s - the exclusion of line %d taken back" % (eid, e["excluded"]["_line"]))
    else:
        if not (why or "").strip():
            printer("🔴 --why is required: what the document is, in your words - it stays beside every line that still "
                    "names %s." % eid)
            return 2
        ev = {"event": "exclude", "exhibit": eid, "why": why.strip(), "by": by.strip(), "at": _now(),
              "krokai": __version__}
        printer("exclude : %s - not a support statement: «%s»" % (eid, why.strip()))
    if not apply:
        printer("dry-run - nothing written; add --apply to write 1 line to %s." % REGISTER.replace(os.sep, "/"))
        return 0
    append(cfg.root, [ev])
    printer("written: 1 line to %s." % REGISTER.replace(os.sep, "/"))
    return 0


# --------------------------------------------------------------------------------------------------------------- ties
# 🔴 K380d (design K380b D5, 2026-12-22): the register recorded what a letter says about its writer, and nothing beside it
# showed what the matter's own files say about the same person - on the probe matter A-2 calls its signer «an independent
# expert» while the signer co-authored the article C-1 with the beneficiary (a banked fact; the signer's own CV lists
# it). PM 6 F.2: «The relationship or affiliation between the beneficiary and the witness is also a factor the officer
# should consider». A tie is a person's statement anchored to a banked fact - the fact carries the slice, so no tie rests
# on typed prose; `facts add --tie` was rejected (a tie found after its fact was banked would need an amend the bank does
# not have). Its typed words (--words, --when, --why) are refused on `slots.STOP_WORDS` and on «independent» and its
# kin: krokai prints them, and the word would stand in krokai's own output.
def _refused(text):
    """The word `text` may not carry - `slots.STOP_WORDS`, «independent» and its kin - or ""."""
    from .slots import _STOP_RX
    t = (text or "").lower()
    m = TIE_REFUSED.search(t) or _STOP_RX.search(t)
    return m.group(1) if m else ""


def _fact_id(s):
    m = re.fullmatch(r"\s*[Ff]-0*(\d{1,6})\s*", s or "")
    return "F-%03d" % int(m.group(1)) if m else ""


def _short(s, n=120):
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[:n - 1] + "…"


def _tie_note(ev):
    return "".join(" - %s «%s»" % (k, ev[f]) for f, k in (("words", "in the team's words"), ("when", "when"))
                   if (ev.get(f) or "").strip())


def tie(cfg, a, printer=print):
    """`krokai letters tie <id> --fact F-nnn --kind <kind>` - a person states how a signer is tied to the client, the tie
    anchored to a banked fact; `--withdraw --why` takes a standing tie back. Dry-run unless --apply."""
    from .exhibit_check import id_of
    from .factbank import read_bank
    eid = id_of(a.exhibit or "")
    if not eid:
        printer("🔴 «%s» is not an exhibit id krokai reads (a series letter and a number: A-4, B-12)." % a.exhibit)
        return 2
    by = (getattr(a, "by", None) or "").strip()
    if not by:
        printer("🔴 --by is required: who states this tie (a name or initials).")
        return 2
    sn = getattr(a, "signer", None) or 1
    if sn < 1:
        printer("🔴 --signer counts from 1.")
        return 2
    fid = _fact_id(getattr(a, "fact", None))
    if not fid:
        printer("🔴 --fact «%s» is not a fact id (F-002): a tie stands on a passage the fact bank holds."
                % getattr(a, "fact", None))
        return 2
    kind = getattr(a, "kind", None)
    words, when = (getattr(a, "words", None) or "").strip(), (getattr(a, "when", None) or "").strip()
    withdraw, why = bool(getattr(a, "withdraw", False)), (getattr(a, "why", None) or "").strip()
    if withdraw and (not why or words or when):
        printer("🔴 --withdraw takes a tie back: give --why (why it no longer stands, in your words) and no --words or "
                "--when.")
        return 2
    if kind == "other" and not words and not withdraw:
        printer("🔴 --kind other needs --words: what the tie is, in your words (served on the thesis committee).")
        return 2
    for opt, t in (("--words", words), ("--when", when), ("--why", why)):
        bad = _refused(t)
        if bad:
            printer("🔴 %s carries «%s» - a tie states what happened (co-authored the 2021 article, supervised the "
                    "thesis), never what it means for the signer: that is the attorney's decision." % (opt, bad))
            return 2
    entries, problems, _exists = load(cfg.root)
    for n, w in problems[:5]:
        printer("🟡 the register's line %d cannot be read (%s) - `krokai letters` names every such line." % (n, w))
    e = entries.get(eid)
    if not (e and e["kind"]):
        printer("🔴 %s is not registered - register it first: `krokai letters add %s --kind <kind> --by <who>`."
                % (eid, eid))
        return 2
    if e["excluded"]:
        printer("🔴 %s is excluded (line %d) - a tie belongs to a registered letter; `krokai letters include %s` first."
                % (eid, e["excluded"]["_line"], eid))
        return 2
    cur = e["ties"].get((sn, fid, kind))
    standing = cur is not None and cur.get("withdrawn") is not True
    base = {"event": "tie", "exhibit": eid, "signer": sn, "fact": fid, "kind": kind, "by": by, "at": _now(),
            "krokai": __version__}
    if withdraw:
        if not standing:
            printer("🔴 no standing tie «%s» on %s for signer %d of %s - nothing to withdraw." % (kind, fid, sn, eid))
            return 2
        ev = dict(base, withdrawn=True, why=why)
        printer("tie     : %s signer %d - %s on %s, stated on line %d, withdrawn: «%s»"
                % (eid, sn, kind, fid, cur["_line"], why))
    else:
        bank = (read_bank(cfg.abs(cfg["fact_bank"])) if cfg["fact_bank"] else None) or {}
        f = bank.get(fid)
        if not f:
            printer("🔴 %s is not in the fact bank - bank the passage that shows the tie first (`krokai facts add "
                    "--exhibit <id> --from <words> --to <words> --apply`), then name its id here." % fid)
            return 3
        ev = dict(base, words=words or None, when=when or None, fact_exhibit=(f.get("exhibit") or "").strip(),
                  fact_words=f.get("slice") or "")
        if standing and all((cur.get(k) or "") == (ev.get(k) or "") for k in ("words", "when", "fact_words")):
            printer("nothing new: the register already holds this tie (line %d)." % cur["_line"])
            return 0
        printer("tie     : %s signer %d - %s%s · %s (%s) %s · as stated by %s%s" % (
            eid, sn, kind, _tie_note(ev), fid, ev["fact_exhibit"] or "?", _say_slice(_short(ev["fact_words"])), by,
            " (restates line %d)" % cur["_line"] if standing else ""))
    if not getattr(a, "apply", False):
        printer("dry-run - nothing written; add --apply to write 1 line to %s." % REGISTER.replace(os.sep, "/"))
        return 0
    append(cfg.root, [ev])
    printer("written: 1 line to %s." % REGISTER.replace(os.sep, "/"))
    return 0


# -------------------------------------------------------------------------------------------------------------- leads
# K380d (design D5): what krokai finds and never calls a tie. A NAME MATCH: every word of the signer's sliced name
# (two letters or more, never a title, a degree or a suffix - `facts_import._NOT_A_NAME`) stands within a few words of a
# whole word of it, each other word whole or as its initial («Two, S.» and «S. Two» for «Signer Two» - an author list
# prints initials); a one-letter token is never a whole word, so «two samples» is no match. Each lead names what was
# searched, so «none» reads against the search (ledger E-49), and ends «a name match - read both»: a common surname or
# a namesake matches as well, and a name spelled another way (another script, a transliteration) does not.
def link(cfg, a, printer=print):
    """`krokai letters link <id> --role request|reply|e-signature-certificate --file <path>` (K380e, design D7) - a
    person links a file the evidence record holds to a registered letter: the request sent to the signer, the signer's
    own reply, an e-signature certificate. `krokai letters` lists it beside the letter and never reads what it says.
    Dry-run unless --apply; --withdraw --why takes a standing link back."""
    from .exhibit_check import id_of
    from .facts import _sha
    eid = id_of(a.exhibit or "")
    if not eid:
        printer("🔴 «%s» is not an exhibit id krokai reads (a series letter and a number: A-4, B-12)." % a.exhibit)
        return 2
    by = (getattr(a, "by", None) or "").strip()
    if not by:
        printer("🔴 --by is required: who states this (a name or initials) - krokai keeps no identity of its own.")
        return 2
    sn = getattr(a, "signer", None)
    if sn is not None and sn < 1:
        printer("🔴 --signer counts from 1.")
        return 2
    withdraw, why = bool(getattr(a, "withdraw", False)), (getattr(a, "why", None) or "").strip()
    if withdraw != bool(why):
        printer("🔴 --withdraw and --why go together: a link taken back says why.")
        return 2
    entries, problems, _exists = load(cfg.root)
    for n, w in problems[:5]:
        printer("🟡 the register's line %d cannot be read (%s) - `krokai letters` names every such line." % (n, w))
    v = entries.get(eid)
    if not (v and v["kind"]):
        printer("🔴 %s is not registered - register it first (`krokai letters add %s --kind <kind> --by <who> --apply`)."
                % (eid, eid))
        return 2
    path = cfg.abs(a.file)
    if not os.path.isfile(path):
        printer("🔴 --file %s does not exist." % a.file)
        return 3
    rel, ctx = _rel(path, cfg.root), {"now": {}}
    got = _origin_of(cfg, ctx, path)
    if got is None:
        printer("🔴 %s is not in the evidence record - a link points at a file the record holds: take it in first "
                "(`krokai evidence add \"%s\" --origin client|third-party|agent|unknown --apply`)." % (rel, rel))
        return 3
    sha = _sha(path)
    cur = v["links"].get((sn or 0, a.role, rel))
    standing = cur is not None and cur.get("withdrawn") is not True
    base = {"exhibit": eid, "by": by, "at": _now(), "krokai": __version__, "event": "link", "role": a.role,
            "file": rel, "sha256": sha, "signer": sn}
    what = "%s · %s%s -> %s (sha256 %s)" % (eid, a.role, " of signer %d" % sn if sn else "", rel, sha[:12])
    if withdraw:
        if not standing:
            printer("🔴 no standing %s link of %s to %s - nothing to withdraw." % (a.role, eid, rel))
            return 2
        ev = dict(base, withdrawn=True, why=why)
        printer("link    : %s - withdrawn: «%s»" % (what, why))
    else:
        if standing and cur["sha256"] == sha:
            printer("nothing new: %s is linked to %s as %s already (line %d)." % (rel, eid, a.role, cur["_line"]))
            return 0
        ev = base
        printer("link    : %s%s" % (what, " (the file changed since line %d)" % cur["_line"] if standing else ""))
    for ln in _record_lines(cfg, ctx, [path], {}):
        printer(ln)
    if not getattr(a, "apply", False):
        printer("dry-run - nothing written; add --apply to write 1 line to %s." % REGISTER.replace(os.sep, "/"))
        return 0
    append(cfg.root, [ev])
    printer("written: 1 line to %s." % REGISTER.replace(os.sep, "/"))
    return 0


def _name_words(name):
    from .facts_import import _NOT_A_NAME
    out = []
    for w in re.findall(r"[^\W\d_]+", name or ""):
        f = w.casefold()
        if len(f) >= 2 and f not in _NOT_A_NAME and f not in out:
            out.append(f)
    return out


_NOT_INITIAL = re.compile(r"/s/|['’]s\b", re.I)


def _tokens(text):
    # 🔴 K380f: «/s/» (an electronic signature's mark) and a possessive «'s» read as the initial S - the client's «Signer
    # Six» became a lead in a letter signed «/s/ Signer Four» (the suite's fixture). Blanked to the same length, so a
    # match keeps its place in the text.
    t = _NOT_INITIAL.sub(lambda m: " " * len(m.group(0)), text or "")
    return [(m.group(0).casefold(), m.start(), m.end()) for m in re.finditer(r"[^\W\d_]+", t)]


def _name_hit(words, toks):
    """(start, end) of the first place every word of the name stands - one whole, the others whole or as an initial,
    within len(words) words of it; None when they do not."""
    if not words:
        return None
    win = max(2, len(words))
    for i, (t, a, b) in enumerate(toks):
        if t not in words:
            continue
        near = [j for j in range(max(0, i - win), min(len(toks), i + win + 1)) if j != i]
        used, spans = {i}, [(a, b)]
        rest = [w for w in words if w != t]
        for w in list(rest):
            j = next((j for j in near if j not in used and toks[j][0] == w), None)
            if j is not None:
                used.add(j)
                spans.append(toks[j][1:])
                rest.remove(w)
        for w in rest:
            j = next((j for j in near if j not in used and len(toks[j][0]) == 1 and toks[j][0] == w[0]), None)
            if j is None:
                break
            used.add(j)
            spans.append(toks[j][1:])
        else:
            return min(s[0] for s in spans), max(s[1] for s in spans)
    return None


def _around(text, a, b, n=40):
    """The match with up to n characters each side, cut at a space - never inside a word."""
    lo, hi = max(0, a - n), min(len(text), b + n)
    if lo:
        sp = text.find(" ", lo, a)
        lo = sp + 1 if sp != -1 else lo
    if hi < len(text):
        sp = text.rfind(" ", b, hi)
        hi = sp if sp != -1 else hi
    return "«%s%s%s»" % ("…" if lo else "", " ".join(text[lo:hi].split()), "…" if hi < len(text) else "")


def _lead_ctx(cfg, entries, regs, files_of):
    """What every signer's leads are searched in - read once per listing."""
    from .factbank import read_bank
    from .facts_import import beneficiary_names
    bank = (read_bank(cfg.abs(cfg["fact_bank"])) if cfg["fact_bank"] else None) or {}
    names = {}
    for eid in regs:
        for n, s in entries[eid]["signers"].items():
            sig = s.get("signature") or {}
            if isinstance(sig.get("name"), dict):
                names[(eid, n)] = sig["name"]["text"]
    return {"bank": bank, "ftoks": {f: _tokens(e.get("slice")) for f, e in bank.items()},
            "bene": beneficiary_names(cfg), "names": names, "files_of": files_of, "texts": {}, "now": {}}


def _cv_texts(cfg, ctx, cvid):
    out = []
    for p in ctx["files_of"].get(cvid) or ():
        if p not in ctx["texts"]:
            ctx["texts"][p] = _text_of(cfg, p)[0] or ""
        if ctx["texts"][p].strip():
            out.append((_rel(p, cfg.root), ctx["texts"][p]))
    return out


def _signer_name(s):
    sig = s.get("signature") or {}
    return sig["name"]["text"] if isinstance(sig.get("name"), dict) else ""


def _ws(s):
    return " ".join((s or "").split())


def _fact_changed(ev, f):
    """What of a tie's fact differs from what the tie stored when it was stated (K380d2) - "" when nothing does, or when
    the line stored nothing to compare (a line written by hand)."""
    what = []
    if "fact_words" in ev and _ws(ev["fact_words"]) != _ws(f.get("slice")):
        what.append("its words then %s, now as above" % _say_slice(_short(ev["fact_words"])))
    then = (ev.get("fact_exhibit") or "").strip()
    if then and then != (f.get("exhibit") or "").strip():
        what.append("its exhibit then %s, now %s" % (then, (f.get("exhibit") or "?").strip()))
    return "; ".join(what)


def _tie_lines(v, n, ctx):
    """(lines, broken, stale): the ties a person stated for signer n - each with its fact as the bank holds it now;
    withdrawn ones named; a tie whose fact changed since it was stated named with its line (K380d2)."""
    out, broken, stale = [], 0, 0
    for (sn, fid, kind), ev in sorted(v["ties"].items(), key=lambda kv: kv[1]["_line"]):
        if sn != n:
            continue
        if ev.get("withdrawn") is True:
            out.append("    tie withdrawn: %s on %s, by %s: «%s»" % (kind, fid, _stated(ev), ev["why"]))
            continue
        f = ctx["bank"].get(fid)
        if not f:
            broken += 1
            out.append("    🔴 tie stated: %s on %s - %s is no longer in the fact bank; restate the tie on a fact the "
                       "bank holds or withdraw it (stated by %s)" % (kind, fid, fid, _stated(ev)))
            continue
        out.append("    tie stated by the team: %s%s · %s (%s) %s - stated by %s" % (
            kind, _tie_note(ev), fid, (f.get("exhibit") or "?").strip(), _say_slice(_short(f.get("slice"))),
            _stated(ev)))
        what = _fact_changed(ev, f)
        if what:
            stale += 1
            out.append("    🟡 %s: %s; restate it (`krokai letters tie %s --signer %d --fact %s --kind %s%s --by <who> "
                       "--apply`) or withdraw it (--withdraw --why)" % (
                           STALE_TIE % (fid, ev["_line"]), what, v["exhibit"], sn, fid, kind,
                           "".join(' --%s "%s"' % (k, ev[k]) for k in ("words", "when") if (ev.get(k) or "").strip())))
    if not any(not ln.startswith("    tie withdrawn") for ln in out):
        out.insert(0, "    ties: %s" % NO_TIE)
    return out, broken, stale


def _lead_lines(cfg, eid, n, s, ctx, cap=10):
    """The name matches for signer n, after one line saying what was searched."""
    name = _signer_name(s)
    words = _name_words(name)
    if not words:
        return ["    leads: not searched - %s for signer %d" % (
            "no name recorded" if not name else "the name «%s» has no word of two letters or more" % name, n)]
    cv = (s.get("cv") or {}).get("cv") or ""
    own = {eid} | ({cv} if cv and cv not in CV_WORDS else set())
    leads, nfacts = [], 0
    for fid in sorted(ctx["bank"]):
        f = ctx["bank"][fid]
        if (f.get("exhibit") or "").strip() in own or not (f.get("slice") or "").strip():
            continue
        nfacts += 1
        hit = _name_hit(words, ctx["ftoks"][fid])
        if hit:
            leads.append("the name stands in %s (%s): %s" % (fid, (f.get("exhibit") or "?").strip(),
                                                            _around(f["slice"], *hit)))
    others = sorted(((e, m), nm) for (e, m), nm in ctx["names"].items() if e != eid)
    for (e2, m2), nm in others:
        if _name_hit(words, _tokens(nm)) and _name_hit(_name_words(nm), _tokens(name)):
            leads.append("the same name signs %s (signer %d): %s" % (e2, m2, _say_slice(nm)))
    searched = ["%d banked fact slice(s) outside %s%s" % (nfacts, eid, " and its CV" if len(own) > 1 else ""),
                "%d other registered letter name(s)" % len(others)]
    if cv and cv not in CV_WORDS:
        texts = _cv_texts(cfg, ctx, cv)
        if not texts:
            searched.append("the CV %s: no file with text to search" % cv)
        elif not ctx["bene"]:
            searched.append("the CV %s not searched for the beneficiary: casefile.json «beneficiary» is empty" % cv)
        else:
            searched.append("the CV %s for the beneficiary (%s)" % (cv, ", ".join("«%s»" % b for b in ctx["bene"])))
            for b in ctx["bene"]:
                bw = _name_words(b)
                for rel_, text in texts:
                    hit = _name_hit(bw, _tokens(text))
                    if hit:
                        leads.append("the beneficiary's name stands in %s, the CV recorded for signer %d (%s): %s"
                                     % (cv, n, rel_, _around(text, *hit)))
                        break
    else:
        searched.append("no CV file recorded to search for the beneficiary")
    head = "    leads (searched %s)" % "; ".join(searched)
    if not leads:
        return [head + ": none"]
    out = [head + ":"] + ["      %s - %s" % (ld, LEAD_END) for ld in leads[:cap]]
    if len(leads) > cap:
        out.append("      … and %d more name match(es)" % (len(leads) - cap))
    return out


# ------------------------------------------------------------------------------------------------------- client leads
# 🔴 K380f (design K380b D11, 2026-12-22): the questionnaire's «letter-writer» block - who the client says may write,
# their position and organization, how the client knows them and how they know the work - reached nothing: a person
# registered a signer with no lead beside it. The answers are LEADS: the client's words, set beside the registered
# signer whose sliced name matches the name both ways, else beside each letter (registered or a candidate) whose file's
# text holds it - never written into the register, never a register statement, never beside an excluded letter (D11,
# 9 of 9). `cli` reads them (`questionnaire.letter_writers` - a layer above this module) and passes them in as data.
CLIENT_NOTE = ("Client leads are the client's words from the questionnaire - never a register statement and never "
               "written into the register; a person registers a letter from the letter's own words (`krokai letters "
               "add`)")
CLIENT_LABELS = (("knows-you", "how the client knows them"), ("knows-work", "how they know the work"),
                 ("together", "worked, published or funded together"))
NO_LETTER = "no letter registered yet"


def _client_lines(client, w, ind, tail):
    """One lead: the name, position and organization the client gave, then each answer on how they know each other."""
    f = w["fields"]
    bits = ["«%s»" % _short(f["name"], 80) if f.get("name") else "name not given"]
    bits += ["%s «%s»" % (k, _short(f[k], 120)) for k in ("position", "organization") if f.get(k)]
    out = ["%sclient lead %s-%d (%s line %d): %s - %s" % (ind, client.get("group") or "letter-writer", w["n"],
                                                          client["file"], w["line"], " · ".join(bits), tail)]
    return out + ["%s  %s: «%s»" % (ind, lab, _short(f[k], 240)) for k, lab in CLIENT_LABELS if f.get(k)]


def _client_homes(cfg, client, entries, regs, letters, files_of, ctx):
    """({id: {signer n or None: [lines]}}, [writers no letter matches], (signer names searched, letter files
    searched)) - the leads of `client` placed beside the letters (`letters`: registered ids and candidates)."""
    sig = [(eid, n, _signer_name(s)) for eid in regs for n, s in sorted(entries[eid]["signers"].items())
           if _signer_name(s)]
    homes, loose = {}, []
    for w in (client or {}).get("writers") or ():
        name = w["fields"].get("name") or ""
        words = _name_words(name)
        own = [(eid, n, nm) for eid, n, nm in sig if words
               and _name_hit(words, _tokens(nm)) and _name_hit(_name_words(nm), _tokens(name))]
        for eid, n, nm in own:
            homes.setdefault(eid, {}).setdefault(n, []).extend(_client_lines(
                client, w, "    ", "beside signer %d's name %s: %s" % (n, _say_slice(nm), LEAD_END)))
        found = bool(own)
        for eid in (letters if words and not own else ()):
            for p in files_of.get(eid) or ():
                if p not in ctx["texts"]:
                    ctx["texts"][p] = _text_of(cfg, p)[0] or ""
                hit = _name_hit(words, _tokens(ctx["texts"][p]))
                if hit:
                    found = True
                    homes.setdefault(eid, {}).setdefault(None, []).extend(_client_lines(
                        client, w, "    ", "the name stands in %s: %s - %s%s" % (
                            _rel(p, cfg.root), _around(ctx["texts"][p], *hit), LEAD_END,
                            "" if eid in regs else "; " + NO_LETTER)))
                    break
        if not found:
            loose.append(w)
    return homes, loose, (len(sig), sum(len(files_of.get(e) or ()) for e in letters))


def _client_state(client, any_letter):
    """The one line about the questionnaire when it gives no lead - printed only where a letter exists, so a matter
    with no letter and no register prints as before (design D13)."""
    if not client or not any_letter or client.get("writers"):
        return []
    if client.get("problem"):
        return ["🟡 client leads: the questionnaire (%s) could not be read (%s)" % (client["file"], client["problem"])]
    if not client.get("block"):
        return ["client leads: the questionnaire (%s) holds no %s block - it was made before krokai asked about letter "
                "writers; `krokai questionnaire make --update` adds it" % (client["file"], client["group"])]
    if client.get("none"):
        return ["client leads: none - the questionnaire (%s) says none in %s-1-name" % (client["file"], client["group"])]
    return ["client leads: the questionnaire's %s block (%s) holds no answer yet" % (client["group"], client["file"])]


# ------------------------------------------------------------------------------------------------------------- listing
def _placeholder_hits(cfg, paths):
    """[(file, [texts])] - each file holding text a person was to fill (K052's detector: «[Name, title]», a blank line
    to sign), outside quotation marks."""
    from .placeholders import find
    out = []
    for p in paths:
        text, _why = _text_of(cfg, p)
        hits = [h["text"] for h in find(text or "") if not h.get("in_quote")]
        if hits:
            out.append((_rel(p, cfg.root), hits))
    return out


def _held(hits):
    return ", ".join("«%s»" % t for t in hits[:3]) + (" and %d more" % (len(hits) - 3) if len(hits) > 3 else "")


def placeholder_lines(cfg, paths):
    """🟡 one line per file holding text a person was to fill."""
    return ["   🟡 %s holds %s - text a person was to fill, still in the file; read the letter." % (f, _held(hits))
            for f, hits in _placeholder_hits(cfg, paths)]


def _stated(ev):
    return "%s, %s (line %d)" % (ev.get("by"), (ev.get("at") or "")[:10], ev["_line"])


def _cv_line(cfg, s, ctx):
    ev = s.get("cv")
    if not ev:
        return "CV: no CV recorded"
    v = ev["cv"]
    if v == "none-expected":
        return "CV: none expected, as stated by %s" % _stated(ev)
    if v == "in-letter":
        return "CV: bound into the letter's own exhibit, as stated by %s" % _stated(ev)
    texts = _cv_texts(cfg, ctx, v)
    first = next((ln.strip() for _r, t in texts for ln in t.splitlines() if ln.strip()), "")
    # K380d: the signer's sliced name in the CV recorded for that signer - a CV recorded for another person shows here
    words, own = _name_words(_signer_name(s)), ""
    if words and texts:
        own = " · the signer's name %s" % ("stands in it" if any(_name_hit(words, _tokens(t)) for _r, t in texts)
                                           else "does not stand in it - read both")
    return "CV: %s%s - stated by %s%s" % (v, " «%s»" % first[:80] if first else " (no file with text found)",
                                         _stated(ev), own)


# ------------------------------------------------------------------------------------- how a letter came (K380e, D7)
def _came_words(came):
    """«via signer · drafted by team» - the words of a `came` statement ({field: word})."""
    return " · ".join(w for w in ("via %s" % came["via"] if came.get("via") else "",
                                  "drafted by %s" % came["drafted_by"] if came.get("drafted_by") else "") if w)


def _came_line(v):
    """«how it came: via signer, as stated by IS, 2026-12-22 (line 9) · drafted by: not recorded»."""
    c = v["came"]
    if not c:
        return "  how it came: not recorded"
    return "  how it came: " + " · ".join(
        "%s %s, as stated by %s" % (label, c[f][f], _stated(c[f])) if c.get(f) else "%s: not recorded" % label
        for f, label in (("via", "via"), ("drafted_by", "drafted by")))


def _origins(cfg, ctx):
    """{normcase(absolute path): (provenance word, the line that took the file in)} of every file the evidence record
    holds now, read once per run. The word is `evidence.provenance_codes`': an original's origin; a derived file's kind -
    or `agent` / `unknown` when the original it derives from is an agent's or of unknown origin."""
    if ctx.get("origins") is None:
        from .evidence import absp, fold as ev_fold, provenance_codes, read as ev_read
        events, _bad = ev_read(cfg.root)
        out = {}
        if events:
            live, _gone, _probs = ev_fold(events, cfg.root)
            codes = provenance_codes(live)
            for k, e in live.items():
                out[os.path.normcase(os.path.abspath(absp(e["path"], cfg.root)))] = (codes.get(k) or "unknown", e)
        ctx["origins"] = out
    return ctx["origins"]


def _origin_of(cfg, ctx, path):
    return _origins(cfg, ctx).get(os.path.normcase(os.path.abspath(path)))


def _record_lines(cfg, ctx, files, came, agent=None):
    """K380e (design D7): each file of the letter as the evidence record holds it - its origin (or what it derives from),
    the day received, the source text - and one 🟡 line when a person stated that the letter came via the signer or that
    the signer drafted it while the record says an agent saved the file (`krokai capture` is an agent's tool too).
    `came` = {field: word}. The statements and the record stand side by side, never merged. `agent` (K380e2): a list
    that gets (file, origin) of each such file - the filing lines count them from this one test."""
    from .evidence import CAPTURE
    out = []
    signer = [f for f in ("via", "drafted_by") if came.get(f) == "signer"]
    for p in files[:3]:
        rel = _rel(p, cfg.root)
        got = _origin_of(cfg, ctx, p)
        if got is None:
            out.append("  the evidence record: %s - not in the record (`krokai evidence add <file> --origin ... --apply` "
                       "takes it in)" % rel)
            continue
        code, e = got
        kind = e.get("kind") or "copy"
        bits = ["origin %s" % code] if e["event"] == "add" else \
            ["a %s of a recorded file%s" % (kind, "" if code == kind else " (provenance %s)" % code)]
        if e.get("received"):
            bits.append("received %s" % e["received"])
        if e.get("source"):
            bits.append("source %s" % _say_slice(_short(e["source"], 100)))
        out.append("  the evidence record: %s - %s" % (rel, " · ".join(bits)))
        if signer and code in ("agent", CAPTURE):
            out.append("  🟡 %s is stated, and the evidence record says an agent saved %s (origin %s) - read both" % (
                " and ".join({"via": "came via the signer", "drafted_by": "drafted by the signer"}[f] for f in signer),
                rel, code))
            if agent is not None:
                agent.append((rel, code))
    if len(files) > 3:
        out.append("  … and %d more file(s) of this exhibit" % (len(files) - 3))
    return out


def _contact_line(cfg, ctx, files):
    """K380e (design D7): «contact lines in the letter: n» - the contact lines (an e-mail, a web address, a phone number,
    an address line: `letters._contact`) that the wording comparison sets aside, counted by `letters.body` over the
    file's own lines (the corpus text joins lines, so it cannot count them), in the first file of the letter that holds
    text. A count, never a value."""
    from .letters import body
    from .readers import read_any
    cache, tried = ctx.setdefault("contacts", {}), []
    for p in files[:3]:
        if p not in cache:
            try:
                raw = read_any(p, cfg.cache)
            except Exception:                    # a reader's failure is the file's state here, named below
                raw = ""
            cache[p] = body(raw)["set_aside"]["contact"] if (raw or "").strip() else None
        if cache[p] is not None:
            return "  contact lines in the letter: %d (%s) - counted, never printed" % (cache[p], _rel(p, cfg.root))
        tried.append("%s holds no text krokai reads" % _rel(p, cfg.root))
    return "  contact lines in the letter: not counted - %s" % ("; ".join(tried) or "no file carries its id")


def _link_lines(cfg, ctx, eid, v):
    """K380e (design D7): the files a person linked to the letter, per signer (0 = the letter as a whole) - «request to
    the signer: on file … | not recorded · the signer's reply: …», an e-signature certificate when one is linked or the
    letter came via e-signature. Listed, never read for what they say. (lines, gone files, links whose file changed)."""
    live = sorted(((k, ev) for k, ev in v["links"].items() if ev.get("withdrawn") is not True),
                  key=lambda kv: kv[1]["_line"])
    esig = (v["came"].get("via") or {}).get("via") == "e-signature"
    out, gone, changed = [], [], 0
    for n in sorted({k[0] for k, _ev in live}) or [0]:
        who = "the signer" if n == 0 else "signer %d" % n
        roles = [("request", "request to %s" % who), ("reply", "%s's reply" % who)]
        if esig or any(k[0] == n and k[1] == "e-signature-certificate" for k, _ev in live):
            roles.append(("e-signature-certificate", "e-signature certificate" + ("" if n == 0 else " of signer %d" % n)))
        parts = []
        for role, label in roles:
            evs = [ev for k, ev in live if k[0] == n and k[1] == role]
            parts.append("%s: %s" % (label, "; ".join("on file %s - linked by %s" % (ev["file"], _stated(ev))
                                                      for ev in evs) or "not recorded"))
        out.append("  " + " · ".join(parts))
    for _k, ev in live:
        if not os.path.isfile(cfg.abs(ev["file"])):
            gone.append((eid, ev["file"]))
            out.append("  🔴 linked %s (line %d) - the file is gone" % (ev["file"], ev["_line"]))
            continue
        now = _file_now(cfg, ctx, ev["file"])
        if now and now["sha"] != ev["sha256"]:
            changed += 1
            out.append("  🟡 %s: %s (sha256 %s then, %s now) - link it again (`krokai letters link %s --role %s --file "
                       "\"%s\" --by <who> --apply`) or withdraw it (--withdraw --why)" % (
                           STALE_LINK % ev["_line"], ev["file"], ev["sha256"][:12], now["sha"][:12], eid, ev["role"],
                           ev["file"]))
    return out, gone, changed


def _file_now(cfg, ctx, rel):
    """{sha, path, text, why} of a sliced file as it is now - read once per run; None when the file is gone."""
    cache = ctx["now"]
    if rel not in cache:
        p = cfg.abs(rel)
        if os.path.isfile(p):
            from .facts import _sha
            cache[rel] = {"sha": _sha(p), "path": p, "text": None, "why": ""}
        else:
            cache[rel] = None
    return cache[rel]


def _stale_lines(cfg, ctx, held):
    """held: [(label, statement, slice)] of CURRENT statements - one 🟡 line per statement whose file's bytes differ
    from the sha256 it stored (K380d2): its line, the file, the two hashes, and whether the words sliced still stand in
    the file's text now (mechanical: the same text krokai slices from). A file that is gone is the block's own 🔴 line."""
    groups = {}
    for label, ev, sl in held:
        if ev and isinstance(sl, dict) and isinstance(sl.get("file"), str):
            groups.setdefault((ev["_line"], sl["file"], sl.get("sha256") or ""), []).append((label, sl))
    out = []
    for (line, rel, sha), items in sorted(groups.items()):
        now = _file_now(cfg, ctx, rel)
        if now is None or now["sha"] == sha:
            continue
        if now["text"] is None:
            text, why = _text_of(cfg, now["path"])
            now["text"], now["why"] = _ws(text), why or "no text"
        if not now["text"]:
            words = "it holds no text krokai reads now (%s)" % now["why"]
        else:
            stand = [lb for lb, sl in items if _ws(sl.get("text")) in now["text"]]
            if len(items) == 1:
                words = "its words %s in it" % ("still stand" if stand else "no longer stand")
            elif len(stand) == len(items):
                words = "their words still stand in it"
            elif not stand:
                words = "their words no longer stand in it"
            else:
                words = "%s still stand in it, %s no longer" % (
                    " and ".join("the %s's words" % lb for lb in stand),
                    " and ".join("the %s's" % lb for lb, _sl in items if lb not in stand))
        out.append("    🟡 %s: %s, from %s (sha256 %s then, %s now) - %s" % (
            STALE % line, " and ".join("the %s" % lb for lb, _sl in items), rel, sha[:12], now["sha"][:12], words))
    return out


def _view_ctx(cfg, entries, regs, also=()):
    """(files of each exhibit, the leads' context) - what an entry's block reads, once per run."""
    from .exhibit_quote import exhibit_files
    ids = sorted(set(regs) | set(also) | {s["cv"]["cv"] for v in entries.values() for s in v["signers"].values()
                                          if s.get("cv") and s["cv"]["cv"] not in CV_WORDS}, key=_idkey)
    files_of = exhibit_files(cfg, ids) if ids else {}
    return files_of, _lead_ctx(cfg, entries, regs, files_of)


def _entry_block(cfg, eid, v, ctx, files_of, printer, client_of=None):
    """One entry's block - the list's and the one-entry view's (K380d2) and the counts `check_scan` takes from it
    (K380e2): {gone, broken, stale, stale_ties, stale_links, agent}. `client_of`: the client leads placed beside it
    ({signer n or None: [lines]}, K380f) - `krokai letters` only."""
    client_of = client_of or {}
    res = {"gone": [], "broken": 0, "stale": 0, "stale_ties": 0, "stale_links": 0, "agent": []}

    def stale(held):
        for ln in _stale_lines(cfg, ctx, held):
            res["stale"] += 1
            printer(ln)

    printer("")
    printer("%s · %s · registered by %s" % (eid, v["kind"]["kind"], _stated(v["kind"])))
    nums = sorted(set(v["signers"]) | {k[0] for k in v["ties"]})
    if not nums:
        printer("  signer: not recorded")
    for n in nums:
        s = v["signers"].get(n) or {}
        sig = s.get("signature")
        if sig is None:
            name = "name not recorded"
        elif sig.get("no_signature"):
            name = "no signature block found, as stated by %s" % _stated(sig)
        else:
            name = "name %s" % _say_slice(sig["name"]["text"])
        pos = " · position %s" % _say_slice(s["position"]["position"]["text"]) if s.get("position") else ""
        printer("  signer %d · %s%s" % (n, name, pos))
        stale([("name", sig, (sig or {}).get("name")),
               ("position", s.get("position"), (s.get("position") or {}).get("position"))])
        if s.get("relation"):
            printer("    the letter's words on its writer's relation: %s" % _say_slice(s["relation"]["words"]["text"]))
        else:
            printer("    the letter's words on its writer's relation: not recorded")
        stale([("relation", s.get("relation"), (s.get("relation") or {}).get("words"))])
        printer("    " + _cv_line(cfg, s, ctx))
        tl, nb, ns = _tie_lines(v, n, ctx)
        res["broken"] += nb
        res["stale_ties"] += ns
        for ln in tl + _lead_lines(cfg, eid, n, s, ctx) + client_of.get(n, []):
            printer(ln)
    for ln in client_of.get(None, []):                     # K380f: a lead whose name stands in the letter's file
        printer(ln)
    d = v["date"]
    if d is None:
        printer("  date: not recorded")
    elif "date" in d:
        printer("  date: %s - the date the letter prints" % _say_slice(d["date"]["text"]))
        stale([("date", d, d["date"])])
    elif d.get("no_date"):
        printer("  date: no date found, as stated by %s" % _stated(d))
    else:
        printer("  date: %s - typed by %s, resting on that person's word (no slice)" % (d["day"], _stated(d)))
    # K380e (design D7): how it came, the evidence record of its file(s), the linked files, the contact lines
    files = files_of.get(eid) or []
    for ln in [_came_line(v)] + _record_lines(cfg, ctx, files, {f: ev[f] for f, ev in v["came"].items()},
                                              agent=res["agent"]):
        printer(ln)
    ll, lgone, lchanged = _link_lines(cfg, ctx, eid, v)
    for ln in ll:
        printer(ln)
    res["gone"] += lgone
    res["stale_links"] += lchanged
    printer(_contact_line(cfg, ctx, files))
    if res["stale"]:
        printer("  🟡 a person re-reads each changed file and slices the statement again (`krokai letters add %s --signer "
                "N --name-from <words> ... --by <who> --apply`); the earlier line stays as its history (`krokai letters "
                "%s --history`)" % (eid, eid))
    sliced = sorted({sl["file"] for sl in _slices(v)})
    for f in sliced:
        if not os.path.isfile(cfg.abs(f)):
            res["gone"].append((eid, f))
            printer("  🔴 sliced from %s - the file is gone" % f)
    if sliced:
        printer("  sliced from %s" % ", ".join(sliced))
    for ln in placeholder_lines(cfg, files_of.get(eid) or []):
        printer(ln)
    return res


def _stale_summary(stale, ties, links=0):
    """One line after the entries when anything changed since it was stated (K380d2; links K380e) - never the exit
    code."""
    return ("🟡 changed since stated: %d statement(s) whose file changed, %d tie(s) whose fact changed%s - each named in "
            "its entry; re-check them (a changed file is still held: never the exit code)" % (
                stale, ties, ", %d link(s) whose file changed" % links if links else ""))


def listing(cfg, docs, printer=print, client=None):
    """`krokai letters` - the register: the presence banner, the counts, one block per entry, the candidates no person
    registered, the exclusions (and a caption that still names one), the lines krokai could not read; per signer the
    ties a person stated and the name leads krokai found (K380d); a statement whose file - or a tie whose fact - changed
    since it was stated (K380d2); the client's leads from the questionnaire (`client`, K380f). Exit 0 once it ran, 1
    when the register holds a line it cannot read, a slice whose file is gone or a tie whose fact the bank no longer
    holds - a changed file is no such line, and a lead never moves it."""
    entries, problems, exists = load(cfg.root)
    cands = candidates(cfg, docs)
    regs = registered(entries)
    excl = sorted((e for e, v in entries.items() if v["excluded"]), key=_idkey)
    open_ = sorted((e for e in cands if e not in regs and e not in excl), key=_idkey)
    printer("krokai letters - the support-letters register (%s)" % REGISTER.replace(os.sep, "/"))
    printer(PRESENCE)
    printer("registered %d · candidates not registered %d · excluded %d%s" % (
        len(regs), len(open_), len(excl), "" if exists else " - no register yet"))
    leads = bool((client or {}).get("writers"))
    files_of, ctx = _view_ctx(cfg, entries, regs, open_ if leads else ())
    homes, loose, searched = (_client_homes(cfg, client, entries, regs, list(regs) + list(open_), files_of, ctx)
                              if leads else ({}, [], (0, 0)))
    gone, broken, stale, stale_ties, stale_links = [], 0, 0, 0, 0
    for eid in regs[:CAP]:
        res = _entry_block(cfg, eid, entries[eid], ctx, files_of, printer, client_of=homes.get(eid))
        gone += res["gone"]
        broken += res["broken"]
        stale += res["stale"]
        stale_ties += res["stale_ties"]
        stale_links += res["stale_links"]
    if len(regs) > CAP:
        printer("… and %d more registered (the register holds all)" % (len(regs) - CAP))
    if open_:
        printer("")
        printer("Candidates not registered - named as letters, nothing recorded about them; a person registers each "
                "(`krokai letters add <id> --kind <kind> --by <who>`) or excludes it (`krokai letters exclude <id> "
                "--why \"...\" --by <who>`):")
        for eid in open_[:CAP]:
            printer("  %s - %s" % (eid, "; ".join(cands[eid][:3])))
            for ln in (homes.get(eid) or {}).get(None, []):
                printer(ln)
    if loose:                                               # K380f: the client named them; no letter holds the name
        printer("")
        printer("Client leads no letter matches - the client named them in the questionnaire (%s); krokai found the "
                "name in no registered signer's name (%d searched) and in no letter file it read (%d searched):"
                % (client["file"], searched[0], searched[1]))
        for w in loose[:CAP]:
            for ln in _client_lines(client, w, "  ", NO_LETTER):
                printer(ln)
        if len(loose) > CAP:
            printer("… and %d more client lead(s) (the questionnaire holds all)" % (len(loose) - CAP))
    for ln in _client_state(client, bool(regs or open_)):
        printer("")
        printer(ln)
    if excl:
        printer("")
        printer("Excluded - not a support statement, as stated:")
        for eid in excl[:CAP]:
            ev = entries[eid]["excluded"]
            printer("  %s - %s: «%s»" % (eid, _stated(ev), ev["why"]))
            if eid in cands:
                printer("    🟡 still named: %s - the exclusion stands; read both" % "; ".join(cands[eid][:3]))
    if problems:
        printer("")
        printer("🔴 Lines krokai cannot read - repair each (the statements around them stay readable):")
        for n, why in problems[:CAP]:
            printer("  line %d: %s" % (n, why))
    if stale or stale_ties or stale_links:
        printer("")
        printer(_stale_summary(stale, stale_ties, stale_links))
    printer("")
    printer(STANDING)
    if regs:
        printer(SIDE_BY_SIDE)
    if homes or loose:
        printer(CLIENT_NOTE)
    return 1 if problems or gone or broken else 0


# ---------------------------------------------------------------------------------------------- one entry, the history
# 🔴 K380d2 (design K380b D2, D9, 2026-12-22): the list showed every letter and the register kept every statement, but
# one letter could not be read alone (D9 «without tier A prose» - LX-U5: a signer may ask to see what was recorded about
# the letter they sign), and who stated what, when and in which order existed only as raw JSON lines.
def _raw_lines(root):
    """[(line number, text)] of the register file, blank lines left out - numbered as `read` numbers them."""
    with io.open(register_path(root), encoding="utf-8-sig", errors="replace") as fh:
        return [(n, ln.rstrip("\r\n")) for n, ln in enumerate(fh, 1) if ln.strip()]


def _raw_exhibit(raw):
    """The exhibit a raw line names, read as JSON when it can be - "" otherwise."""
    try:
        d = json.loads(raw)
    except ValueError:
        return ""
    return d["exhibit"] if isinstance(d, dict) and isinstance(d.get("exhibit"), str) else ""


def _keys(ev):
    """What a statement states, in `fold`'s own keys - --history's «holds» / «superseded by line N»."""
    k, n = ev["event"], ev.get("signer")
    if k == "letter":
        return [("kind",)]
    if k == "signer":
        return ([("signature", n)] if ev.get("no_signature") is True or "name" in ev else []) + \
            ([("position", n)] if "position" in ev else [])
    if k in ("relation", "cv"):
        return [(k, n)]
    if k == "date":
        return [("date",)]
    if k in ("exclude", "include"):
        return [("excluded",)]
    if k == "tie":
        return [("tie", n, ev["fact"], ev["kind"])]
    if k == "came":
        return [(f,) for f in ("via", "drafted_by") if f in ev]
    if k == "link":
        return [("link", ev.get("signer") or 0, ev["role"], ev["file"])]
    return []


KEY_WORDS = {"kind": "the kind", "signature": "the name", "position": "the position", "relation": "the relation",
             "cv": "the CV", "date": "the date", "excluded": "the exclusion", "tie": "the tie",
             "via": "how it came", "drafted_by": "who drafted it", "link": "the link"}


def _holders(v, by_line):
    """{(exhibit, key): the line that holds it now} - read off the folded entry, so --history says what `fold` holds."""
    eid, out = v["exhibit"], {}

    def put(key, ev):
        if ev:
            out[(eid,) + key] = ev["_line"]

    put(("kind",), v["kind"])
    for n, s in v["signers"].items():
        for f in ("signature", "position", "relation", "cv"):
            put((f, n), s.get(f))
    put(("date",), v["date"])
    if v["excluded"]:
        put(("excluded",), v["excluded"])
    else:
        inc = [ln for ln in v["lines"] if by_line[ln]["event"] == "include"]
        if inc:
            out[(eid, "excluded")] = max(inc)
    for (n, f, k), ev in v["ties"].items():
        put(("tie", n, f, k), ev)
    for f in ("via", "drafted_by"):
        put((f,), v["came"].get(f))
    for (n, r, f), ev in v["links"].items():
        put(("link", n, r, f), ev)
    return out


def _from(ev, fields):
    seen = []
    for f in fields:
        sl = ev.get(f)
        if isinstance(sl, dict) and (sl.get("file"), (sl.get("sha256") or "")[:12]) not in seen:
            seen.append((sl.get("file"), (sl.get("sha256") or "")[:12]))
    return "".join(" · from %s (sha256 %s)" % fs for fs in seen)


def _summary(ev):
    """One statement in words - the history's line body."""
    k, n = ev["event"], ev.get("signer")

    def sl(x):
        return _say_slice(_short((x or {}).get("text"), 80))

    if k == "letter":
        return "registered as %s" % ev["kind"]
    if k == "signer":
        parts = (["no signature block found"] if ev.get("no_signature") is True else []) + \
            ["%s %s" % (f, sl(ev[f])) for f in ("name", "position") if isinstance(ev.get(f), dict)]
        return "signer %d: %s%s" % (n, " · ".join(parts), _from(ev, ("name", "position")))
    if k == "relation":
        return "signer %d: the letter's words on its writer's relation %s%s" % (n, sl(ev["words"]), _from(ev, ("words",)))
    if k == "cv":
        return "signer %d: CV %s" % (n, ev["cv"])
    if k == "date":
        if "date" in ev:
            return "date: %s - the date the letter prints%s" % (sl(ev["date"]), _from(ev, ("date",)))
        if ev.get("no_date") is True:
            return "date: no date found"
        return "date: %s typed (no slice)" % ev["day"]
    if k == "exclude":
        return "excluded - not a support statement: «%s»" % ev["why"]
    if k == "include":
        return "the exclusion taken back"
    if k == "came":
        return "came: %s" % _came_words(ev)
    if k == "link":
        who = " of signer %d" % ev["signer"] if ev.get("signer") else ""
        if ev.get("withdrawn") is True:
            return "link %s%s withdrawn: %s - «%s»" % (ev["role"], who, ev["file"], ev["why"])
        return "link %s%s: %s (sha256 %s)" % (ev["role"], who, ev["file"], ev["sha256"][:12])
    if ev.get("withdrawn") is True:
        return "signer %d: tie %s on %s withdrawn: «%s»" % (n, ev["kind"], ev["fact"], ev["why"])
    fw = ev.get("fact_words")
    return "signer %d: tie %s%s on %s (%s)%s" % (n, ev["kind"], _tie_note(ev), ev["fact"], ev.get("fact_exhibit") or "?",
                                                " " + _say_slice(_short(fw)) if fw else "")


def _status(ev, holders):
    """«holds», «superseded by line N», or - a signer line that stated two things - which part holds."""
    keys = _keys(ev)
    held = [k for k in keys if holders.get((ev["exhibit"],) + k) == ev["_line"]]
    later = sorted({holders[(ev["exhibit"],) + k] for k in keys if k not in held and (ev["exhibit"],) + k in holders})
    by = ("superseded by line %s" % ", ".join(str(x) for x in later)) if later else "superseded"
    if len(held) == len(keys):
        return "holds"
    if not held:
        return by
    return "%s holds; %s is %s" % (" and ".join(KEY_WORDS[k[0]] for k in held),
                                " and ".join(KEY_WORDS[k[0]] for k in keys if k not in held), by)


def _history_lines(root, events, rproblems, fproblems, entries, eid=None):
    """(lines, unread lines left out): every line of the register - or of exhibit `eid` - in file order: its number,
    the exhibit, what it states, who stated it and when, and whether it holds now or which line superseded it; a line
    krokai cannot read with its reason and its first characters."""
    from .exhibit_check import id_of
    by_line = {ev["_line"]: ev for ev in events or ()}
    bad, untaken = dict(rproblems), dict(fproblems)
    holders = {}
    for v in entries.values():
        holders.update(_holders(v, by_line))
    out, left = [], 0
    for n, raw in _raw_lines(root):
        ev = by_line.get(n)
        if eid is not None:
            ex = ev["exhibit"] if ev else _raw_exhibit(raw)
            if not ex or id_of(ex) != eid:
                left += 1 if n in bad else 0
                continue
        if n in bad:
            out.append("  line %d · 🔴 cannot be read: %s - %s" % (n, bad[n], _say_slice(_short(raw, 100))))
        elif ev is None:
            out.append("  line %d · the register's header" % n)
        else:
            out.append("  line %d · %s · %s · by %s at %s · %s" % (
                n, ev["exhibit"], _summary(ev), ev["by"], ev.get("at") or "?",
                ("not taken: %s" % untaken[n]) if n in untaken else _status(ev, holders)))
    return out, left


def _broken(cfg, entries):
    """(files gone, ties on a fact the bank lost) over the registered entries - `history`'s exit, as `listing`'s."""
    from .factbank import read_bank
    bank = (read_bank(cfg.abs(cfg["fact_bank"])) if cfg["fact_bank"] else None) or {}
    regs = registered(entries)
    gone = {sl["file"] for e in regs for sl in _slices(entries[e]) if not os.path.isfile(cfg.abs(sl["file"]))}
    gone |= {ev["file"] for e in regs for ev in entries[e]["links"].values()          # K380e: a linked file too
             if ev.get("withdrawn") is not True and not os.path.isfile(cfg.abs(ev["file"]))}
    ties = sum(1 for e in regs for (_n, f, _k), ev in entries[e]["ties"].items()
               if ev.get("withdrawn") is not True and f not in bank)
    return len(gone), ties


def history(cfg, printer=print):
    """`krokai letters --history` (K380d2) - every line of the register in the order written, numbered, with who stated
    it, when, and whether it holds now. Exit 1 when a line cannot be read, a sliced file is gone or a tie's fact left the
    bank (`krokai letters` names each), else 0."""
    events, rproblems = read(cfg.root)
    printer("krokai letters --history - every line of the support-letters register (%s)" % REGISTER.replace(os.sep, "/"))
    printer(PRESENCE)
    if events is None:
        printer("no register yet - nothing to show.")
        return 0
    entries, fproblems = fold(events)
    printer("")
    printer("History - every line in the order written; the last statement per letter, signer and field holds:")
    lines, _left = _history_lines(cfg.root, events, rproblems, fproblems, entries)
    for ln in lines:
        printer(ln)
    gone, ties = _broken(cfg, entries)
    if gone or ties:
        printer("")
        printer("🔴 %d sliced or linked file(s) gone, %d tie(s) on a fact the bank no longer holds - `krokai letters` "
                "names each"
                % (gone, ties))
    printer("")
    printer(STANDING)
    return 1 if rproblems or fproblems or gone or ties else 0


def show(cfg, docs, exhibit, with_history=False, printer=print, client=None):
    """`krokai letters <id>` / `krokai letters show <id>` (K380d2) - one entry: its block with its ties, leads and
    changed files, never the candidate list; --history adds every line about it. Exit 0 once it ran; 1 when the register
    holds a line krokai cannot read, or this entry a slice whose file is gone or a tie whose fact the bank lost; 2 for an
    id krokai cannot read, or one the register does not hold and nothing names as a letter."""
    from .exhibit_check import id_of
    eid = id_of(exhibit or "")
    if not eid:
        printer("🔴 «%s» is not an exhibit id krokai reads (a series letter and a number: A-4, B-12)." % exhibit)
        return 2
    events, rproblems = read(cfg.root)
    entries, fproblems = fold(events)
    problems = rproblems + fproblems
    v = entries.get(eid)
    cands = candidates(cfg, docs)
    if not v and eid not in cands:
        printer("🔴 no entry %s: the register does not hold it%s and no draft or fact names it as a letter - `krokai "
                "letters` lists the entries." % (eid, "" if events is not None else " (no register yet)"))
        return 2
    printer("krokai letters %s - one entry of the support-letters register (%s)" % (eid, REGISTER.replace(os.sep, "/")))
    printer(PRESENCE)
    rc = 1 if problems else 0
    registered_ = bool(v and v["kind"])
    homes = {}
    if (client or {}).get("writers") and not (v and v["excluded"]):   # K380f: the client's leads beside this letter
        files_of, ctx = _view_ctx(cfg, entries, registered(entries), (eid,))
        homes = _client_homes(cfg, client, entries, registered(entries), [eid], files_of, ctx)[0]
    if registered_:
        files_of, ctx = _view_ctx(cfg, entries, registered(entries), (eid,))
        res = _entry_block(cfg, eid, v, ctx, files_of, printer, client_of=homes.get(eid))
        if res["gone"] or res["broken"]:
            rc = 1
        if v["excluded"]:
            printer("  excluded - not a support statement, as stated by %s: «%s»" % (
                _stated(v["excluded"]), v["excluded"]["why"]))
            if eid in cands:
                printer("    🟡 still named: %s - the exclusion stands; read both" % "; ".join(cands[eid][:3]))
        if res["stale"] or res["stale_ties"] or res["stale_links"]:
            printer("")
            printer(_stale_summary(res["stale"], res["stale_ties"], res["stale_links"]))
    elif v:
        printer("")
        printer("%s · not registered - the register holds line(s) about it that no `letter` line registers (named "
                "below)" % eid)
    else:
        printer("")
        printer("%s · not registered - %s; a person registers it (`krokai letters add %s --kind <kind> --by <who>`) or "
                "excludes it (`krokai letters exclude %s --why \"...\" --by <who>`)" % (
                    eid, "; ".join(cands[eid][:3]), eid, eid))
        for ln in (homes.get(eid) or {}).get(None, []):
            printer(ln)
    if problems:
        raw = dict(_raw_lines(cfg.root))
        mine = [(n, why) for n, why in problems if id_of(_raw_exhibit(raw.get(n, "")) or "") == eid]
        if mine:
            printer("")
            printer("🔴 Lines about %s krokai cannot read - repair each (the statements around them stay readable):"
                    % eid)
            for n, why in mine[:CAP]:
                printer("  line %d: %s" % (n, why))
        if len(problems) > len(mine):
            printer("")
            printer("🔴 %d other line(s) of the register cannot be read - `krokai letters --history` names each"
                    % (len(problems) - len(mine)))
    if with_history and events is not None:
        printer("")
        printer("History - every line about %s in the order written; the last statement per signer and field holds:"
                % eid)
        lines, _left = _history_lines(cfg.root, events, rproblems, fproblems, entries, eid)
        for ln in lines:
            printer(ln)
    printer("")
    printer(STANDING)
    if registered_:
        printer(SIDE_BY_SIDE)
    if homes.get(eid):
        printer(CLIENT_NOTE)
    return rc


def _slices(v):
    out = []
    for s in v["signers"].values():
        for k, f in (("signature", "name"), ("position", "position"), ("relation", "words")):
            ev = s.get(k)
            if ev and isinstance(ev.get(f), dict):
                out.append(ev[f])
    if v["date"] and isinstance(v["date"].get("date"), dict):
        out.append(v["date"]["date"])
    return out


# ------------------------------------------------------------------------------------------------- `check` (K380c2)
# 🔴 K380c2 (design K380b D9, D10, D13, 2026-12-22): part 1a gave a person a place to record what each letter states, but
# `check` - the command agents run - said nothing about letters nobody registered, and the wording comparison still took
# its letters from the captions alone. Now: `compare_sets` hands `letters.scan` the registered and excluded ids (it never
# reads this file itself), and ONE advisory line (`run.ADVISORY_TABLE` «letters_register»), REPORT.md «## Letters
# register» and result.json «letters_register» carry the register's counts. A reading list - never a verdict on a
# letter, never the exit code of check / check --filing / close --filing (9 of 9 opinions). Silent when the matter has no
# register and nothing names a letter, so a matter without letters prints what it printed before. Registering takes a
# typed --by, so «not registered» is a count an agent CAN clear by typing: the line names who registered each letter,
# and a registered letter still holding a placeholder stays named.
CHECK_IDS = 5           # ids per list on the console line; REPORT.md and result.json hold all
LINE_MAX = 400          # characters: the console line (design D9)


def compare_sets(cfg):
    """{} with no register - the letters comparison keeps its caption set - else {"registered": ids, "excluded": ids},
    the two lists `letters.scan` takes from its caller (design D10)."""
    entries, _problems, exists = load(cfg.root)
    if not exists:
        return {}
    return {"registered": registered(entries),
            "excluded": sorted((e for e, v in entries.items() if v["excluded"]), key=_idkey)}


def check_scan(cfg, docs):
    """`check`'s view of the register - {} when the matter has no register and no draft or fact names a letter (the line
    is silent); else the candidates and where each is named, the letters registered (kind, who, signers recorded), the
    candidates nobody registered, the exclusions (a caption or a fact still naming one), the lines krokai cannot read,
    and the registered letters' files still holding text a person was to fill."""
    entries, problems, exists = load(cfg.root)
    named, facts = candidate_sources(cfg, docs)
    cands = sorted(set(named) | set(facts), key=_idkey)
    if not exists and not cands:
        return {}
    regs = registered(entries)
    excl = sorted((e for e, v in entries.items() if v["excluded"]), key=_idkey)
    out = {"register": REGISTER.replace(os.sep, "/"), "exists": exists,
           "candidates": [{"id": e, "captioned_in": named.get(e, []), "facts": facts.get(e, [])} for e in cands],
           "registered": [{"id": e, "kind": entries[e]["kind"]["kind"], "by": entries[e]["kind"].get("by"),
                           "line": entries[e]["kind"]["_line"], "signers": len(entries[e]["signers"])} for e in regs],
           "not_registered": [e for e in cands if e not in regs and e not in excl],
           "excluded": [{"id": e, "why": entries[e]["excluded"]["why"], "by": entries[e]["excluded"].get("by"),
                         "line": entries[e]["excluded"]["_line"], "still_named": e in named or e in facts}
                        for e in excl],
           "problems": [{"line": n, "why": why} for n, why in problems],
           "placeholders": []}
    if regs:
        from .exhibit_quote import exhibit_files
        files_of = exhibit_files(cfg, regs)
        for e in regs:
            for f, hits in _placeholder_hits(cfg, files_of.get(e) or ()):
                out["placeholders"].append({"id": e, "file": f, "text": hits})
    # K380e2 (design D9): what the filing lines name - from the very block `krokai letters` prints for each entry
    # (`_entry_block`), so the counts are the list's own, never a second reading of the register
    out.update(unsigned=[e for e in regs if not entries[e]["signers"]], agent=[], changed=[], gone=[], broken=[])
    if regs:
        vfiles, ctx = _view_ctx(cfg, entries, regs)
        for e in regs:
            r = _entry_block(cfg, e, entries[e], ctx, vfiles, lambda *_a: None)
            out["agent"] += [{"id": e, "file": f, "origin": code} for f, code in r["agent"]]
            if r["stale"] or r["stale_ties"] or r["stale_links"]:
                out["changed"].append({"id": e, "statements": r["stale"], "ties": r["stale_ties"],
                                       "links": r["stale_links"]})
            out["gone"] += [{"id": i, "file": f} for i, f in r["gone"]]
            if r["broken"]:
                out["broken"].append({"id": e, "ties": r["broken"]})
    return out


def _ids(ids, cap):
    ids = list(ids)
    return ", ".join(ids[:cap]) + (" and %d more" % (len(ids) - cap) if len(ids) > cap else "")


def _by(regs, cap=3):
    n = {}
    for r in regs:
        n[r.get("by") or "?"] = n.get(r.get("by") or "?", 0) + 1
    names = ["%s %d" % (k, v) for k, v in sorted(n.items(), key=lambda kv: (-kv[1], kv[0]))]
    return ", ".join(names[:cap]) + (" ..." if len(names) > cap else "")


def console_lines(summary):
    """The one advisory line of `check` (none when `check_scan` returned {})."""
    if not summary:
        return []
    cands = summary.get("candidates") or []
    if not summary.get("exists"):
        return ["🟡 LETTERS REGISTER: %d candidate letter exhibit(s) - %d captioned as letters in the drafts' exhibit "
                "lists, %d fact(s) of doc-kind letter - none registered: nothing about a signer, a relation, a CV or a "
                "signed date is recorded. `krokai letters` lists them; a person registers each (`krokai letters add <id> "
                "--kind <kind> --by <who>`) or excludes it - advisory, never the exit code."
                % (len(cands), sum(1 for c in cands if c.get("captioned_in")),
                   sum(len(c.get("facts") or ()) for c in cands))]
    regs, open_ = summary.get("registered") or [], summary.get("not_registered") or []
    excl = summary.get("excluded") or []
    named = [x["id"] for x in excl if x.get("still_named")]
    plc = sorted({p["id"] for p in summary.get("placeholders") or ()}, key=_idkey)
    bad = summary.get("problems") or []
    line = ""
    for cap, by in ((CHECK_IDS, True), (2, False), (0, False)):
        parts = ["%d registered%s" % (len(regs), " (by %s)" % _by(regs) if regs and by else ""),
                 "%d candidate(s) not registered%s" % (len(open_), ": " + _ids(open_, cap) if open_ and cap else ""),
                 "%d excluded%s" % (len(excl), " (%d still named by a caption or a fact%s)"
                                    % (len(named), ": " + _ids(named, cap) if cap else "") if named else "")]
        if plc:
            parts.append("%d registered letter(s) still holding text a person was to fill%s"
                         % (len(plc), ": " + _ids(plc, cap) if cap else ""))
        if bad:
            parts.append("%d register line(s) krokai cannot read (`krokai letters` names each)" % len(bad))
        line = ("%sLETTERS REGISTER: %s - presence, never adequacy; advisory, never the exit code; `krokai letters` "
                "and REPORT.md list each." % ("🔴 " if bad else "🟡 " if open_ or named or plc else "",
                                              " · ".join(parts)))
        if len(line) <= LINE_MAX:
            break
    return [line]


# 🔴 K380e2 (design K380b D9, 2026-12-22): the register recorded who signed, the relation a letter states, ties, how it
# came and what changed since - and only `krokai letters` showed any of it. The one advisory line of `check` stands in
# its details: measured on K380e's probe matter, `check --filing` printed it at character 5 590 of 8 730, the decision
# at 637 - and with a nonzero exit (every filing-profile check that gates) Claude Code shows the first ~5 000
# characters (E-1574). So under the filing profile the open items print in the decision block, after «what to do» and
# before the advisory index (head and end), in REPORT.md «Decision», and as `close` step [16], which `next` lists as
# open, not blocking. A reading list: never the decision line, never an exit code (9 of 9 opinions); team-drafted
# letters stay in `krokai letters` (common practice). The AAO case behind the register (FEB042026_01B2203) turned on a
# letter whose named writer disowned it - what nobody looked at before filing.
FILING_HEAD = ("letters register - to read before filing, never in the exit code (`krokai letters` lists each; a person "
               "states, krokai decides nothing about a letter):")


def filing_lines(summary, cap=CHECK_IDS, ind="   "):
    """The register's open items as lines to read, one per kind with its ids and what to do - [] when `check_scan`
    returned {} (no register, no letter named), when the scan could not run (its own line says so) or when nothing is
    open. `check`'s decision block (filing profile), REPORT.md «Decision» and `close` step [16] print them."""
    if not summary or summary.get("error"):
        return []
    items = []
    bad = summary.get("problems") or []
    if bad:
        items.append("🔴 %d register line(s) krokai cannot read - `krokai letters` names each and exits 1 until a person "
                     "repairs it" % len(bad))
    lost = sorted({x["id"] for x in summary.get("gone") or ()} | {x["id"] for x in summary.get("broken") or ()},
                  key=_idkey)
    if lost:
        items.append("🔴 %d letter(s) whose sliced or linked file is gone, or with a tie on a fact the bank no longer "
                     "holds: %s - `krokai letters <id>` names each" % (len(lost), _ids(lost, cap)))
    open_ = summary.get("not_registered") or []
    if open_:
        items.append("🟡 %d support letter(s) nobody registered: %s - nothing recorded about the signer, the relation the "
                     "letter states or how it came; a person registers each (`krokai letters add <id> --kind <kind> --by "
                     "<who>`) or excludes it (`krokai letters exclude <id> --why \"...\" --by <who>`)"
                     % (len(open_), _ids(open_, cap)))
    uns = summary.get("unsigned") or []
    if uns:
        items.append("🟡 %d registered letter(s) with no signer recorded: %s - slice the printed name from the letter "
                     "(`krokai letters add <id> --name-from <words> --by <who>`) or state that it prints none "
                     "(--no-signature-found)" % (len(uns), _ids(uns, cap)))
    plc = sorted({p["id"] for p in summary.get("placeholders") or ()}, key=_idkey)
    if plc:
        items.append("🟡 %d registered letter(s) still holding text a person was to fill: %s - read each letter"
                     % (len(plc), _ids(plc, cap)))
    ag = sorted({a["id"] for a in summary.get("agent") or ()}, key=_idkey)
    if ag:
        items.append("🟡 %d letter(s) stated to have come via the signer or been drafted by the signer, on a file the "
                     "evidence record says an agent saved: %s - read both, the file and what the signer sent"
                     % (len(ag), _ids(ag, cap)))
    ch = [c["id"] for c in summary.get("changed") or ()]
    if ch:
        items.append("🟡 %d letter(s) with a statement, tie or link made before its file or fact changed: %s - re-check "
                     "each (`krokai letters <id>`)" % (len(ch), _ids(ch, cap)))
    return [FILING_HEAD] + [ind + x for x in items] if items else []


def open_ids(summary):
    """The letters `filing_lines` names, each once (the count `close` step [16] gives `next`)."""
    if not summary or summary.get("error"):
        return []
    ids = set(summary.get("not_registered") or ()) | set(summary.get("unsigned") or ())
    for k in ("placeholders", "agent", "changed", "gone", "broken"):
        ids |= {x["id"] for x in summary.get(k) or ()}
    return sorted(ids, key=_idkey)


def report_md(summary, cap=CAP):
    """REPORT.md «## Letters register» (none when `check_scan` returned {})."""
    if not summary:
        return []
    cands = summary.get("candidates") or []
    md = ["## Letters register", "", PRESENCE + ".", "",
          "The register (`%s`, `krokai letters`) holds what a person states about each support letter - its kind, per "
          "signer the printed name and position, the letter's own words on its writer's relation, the CV, the date - "
          "each statement sliced from the letter's file. Candidates are the exhibits a tier A / B draft's exhibit list "
          "captions as a letter and the exhibits of banked facts whose «Doc kind» is letter; nothing registers itself. "
          "Advisory: it never changes a verdict or the exit code." % summary.get("register"), ""]
    add = ("a person registers each (`krokai letters add <id> --kind <kind> --by <who>`) or excludes it (`krokai letters "
           "exclude <id> --why \"...\" --by <who>`)")
    if not summary.get("exists"):
        md += ["No register yet: %d candidate letter exhibit(s), none registered - nothing about a signer, a relation, "
               "a CV or a signed date is recorded; %s:" % (len(cands), add), ""]
        md += ["* %s - %s" % (c["id"], "; ".join(_where(c.get("captioned_in") or (), c.get("facts") or ())))
               for c in cands[:cap]]
        if len(cands) > cap:
            md += ["* … and %d more (result.json: «letters_register»)" % (len(cands) - cap)]
        return md + ["", STANDING, ""]
    regs, open_ = summary.get("registered") or [], summary.get("not_registered") or []
    md += ["Registered: %d%s." % (len(regs), " (by %s)" % _by(regs, cap=10) if regs else ""), ""]
    md += ["* %s · %s · registered by %s (line %d) · signer(s) recorded: %d" % (r["id"], r["kind"], r.get("by"),
                                                                              r["line"], r["signers"])
           for r in regs[:cap]]
    if len(regs) > cap:
        md += ["* … and %d more" % (len(regs) - cap)]
    where = {c["id"]: _where(c.get("captioned_in") or (), c.get("facts") or ()) for c in cands}
    if open_:
        md += ["", "Candidates not registered: %d - named as letters, nothing recorded about them; %s:" % (len(open_),
                                                                                                        add), ""]
        md += ["* %s - %s" % (e, "; ".join(where.get(e, [])[:3])) for e in open_[:cap]]
        if len(open_) > cap:
            md += ["* … and %d more" % (len(open_) - cap)]
    excl = summary.get("excluded") or []
    if excl:
        md += ["", "Excluded - not a support statement, as stated:", ""]
        for x in excl[:cap]:
            md += ["* %s - %s (line %d): «%s»%s" % (x["id"], x.get("by"), x["line"], x["why"],
                                                   " - 🟡 still named: %s; read both" % "; ".join(where.get(x["id"], [])[:3])
                                                   if x.get("still_named") else "")]
    plc = summary.get("placeholders") or []
    if plc:
        md += ["", "Registered letters still holding text a person was to fill - read each letter:", ""]
        md += ["* 🟡 %s (%s) holds %s" % (p["file"], p["id"], _held(p["text"])) for p in plc[:cap]]
    bad = summary.get("problems") or []
    if bad:
        md += ["", "🔴 Register lines krokai cannot read - `krokai letters` names each and exits 1 until a person repairs "
               "it (the statements around them stay readable):", ""]
        md += ["* line %d: %s" % (b["line"], b["why"]) for b in bad[:cap]]
    return md + ["", STANDING, ""]


# ------------------------------------------------------------------------- the slot note (K380e3, design K380b D9)
# 🔴 K380e3 (2026-12-22): since K380e2 `check --filing`, `close` and `next` named what the register leaves open, but the
# view an attorney reads to decide whether a criterion is argued - `petition status <criterion>`, `petition map` - still
# showed a support letter in a slot as bare evidence (measured on main 1f9aa9a: «F-001 ← F-002 B-2 · doc-kind letter»,
# nothing about who signed it). The AAO decision behind the register (FEB042026_01B2203) gave a letter no weight once its
# named writer disowned it: the moment to see that nobody recorded a letter's signer is when the criterion is chosen.
# So a fact sliced from a letter carries one note - what a person recorded (signer, CV, ties, a change since), «excluded
# ...», or «no register line» - from the very block `krokai letters` prints (`_entry_block`), never a second reading of
# the register. A line to read: never a verdict, a count toward the threshold or an exit code; nothing at all for an
# exhibit no register line names and no draft or fact calls a letter, so a matter without letters prints as before.
NO_LINE = "no register line"
SLOT_FOOT = ("letters register - beside each fact sliced from a letter, what a person recorded about it: `krokai letters "
             "<id>` shows one; one with no register line: `krokai letters add <id> --kind <kind> --by <who>` - a line "
             "to read, never a verdict")
SLOT_ERROR = "🟡 letters register: could not be read (%s) - `krokai letters` names what it holds"


def _signers_note(v):
    said = []
    for n in sorted(v["signers"]):
        sig = v["signers"][n].get("signature")
        said.append("recorded" if sig and not sig.get("no_signature") else
                    "no signature block found" if sig else "name not recorded")
    if not said:
        return "no signer recorded"
    if len(said) == 1:
        return {"recorded": "signer recorded", "name not recorded": "signer's name not recorded"}.get(said[0], said[0])
    if all(w == "recorded" for w in said):
        return "%d signers recorded" % len(said)
    return "%d signers - %s" % (len(said), ", ".join("%d %s" % (said.count(w), w) for w in (
        "recorded", "no signature block found", "name not recorded") if w in said))


def _cv_note(v):
    out = []
    for n in sorted(v["signers"]):
        cv = (v["signers"][n].get("cv") or {}).get("cv")
        out.append("no CV recorded" if not cv else "CV none expected" if cv == "none-expected" else
                   "CV in the letter" if cv == "in-letter" else "CV %s" % cv)
    return " / ".join(out)


def _slot_note(v, r, placeholder):
    ties = sum(1 for ev in v["ties"].values() if ev.get("withdrawn") is not True)
    bits = [_signers_note(v)] + ([_cv_note(v)] if v["signers"] else []) + [
        ("%d tie%s" % (ties, "" if ties == 1 else "s")) if ties else NO_TIE]
    if r["gone"]:
        bits.append("🔴 a sliced or linked file is gone")
    if r["broken"]:
        bits.append("🔴 a tie on a fact the bank no longer holds")
    if r["stale"] or r["stale_ties"] or r["stale_links"]:
        bits.append("🟡 changed since stated")
    if r["agent"]:
        bits.append("🟡 via the signer, on a file an agent saved")
    if placeholder:
        bits.append("🟡 text a person was to fill")
    return "register: " + " · ".join(bits)


def slot_notes(cfg, ids, docs=None):
    """({exhibit id: note}, None) for the exhibits of `ids` the register holds, or that a draft's exhibit list captions
    or a banked fact calls a letter (`candidate_sources`, the candidates of `check`); ({}, the exception's name) when it
    could not be read - the caller prints one line. `docs` is `run.draft_docs`' list (None: captions are not read)."""
    ids = sorted({i for i in ids or () if i}, key=_idkey)
    if not ids:
        return {}, None
    try:
        entries, _problems, exists = load(cfg.root)
        named, facts = candidate_sources(cfg, docs)
        cands = set(named) | set(facts)
        if not exists and not cands.intersection(ids):
            return {}, None
        out = {}
        regs = [e for e in registered(entries) if e in ids]
        if regs:
            vfiles, ctx = _view_ctx(cfg, entries, regs)
            for e in regs:
                r = _entry_block(cfg, e, entries[e], ctx, vfiles, lambda *_a: None)
                out[e] = _slot_note(entries[e], r, bool(_placeholder_hits(cfg, vfiles.get(e) or ())))
        for e in ids:
            v = entries.get(e)
            if e in out:
                continue
            if v and v["excluded"]:
                out[e] = "register: excluded as not a support statement - %s (line %d)" % (
                    v["excluded"].get("by"), v["excluded"]["_line"])
            elif e in cands:
                out[e] = NO_LINE
        return out, None
    except Exception as exc:                                          # noqa: BLE001 - a view's note; the caller names it
        return {}, type(exc).__name__
