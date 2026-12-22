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

The register is the team's work-product record: nothing in it is filed, and nothing in it decides anything. It holds
third parties' names as the letters print them - local, like the evidence record. It cannot see: what a letter's words
are worth, whether its writer has ties to the beneficiary (a later part sets the team's stated ties beside it), who
drafted a letter or how it came (a later part records what a person states), a picture page (no slice possible)."""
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
EVENTS = ("letter", "signer", "relation", "cv", "date", "exclude", "include")
CV_WORDS = ("none-expected", "in-letter")
PRESENCE = ("presence, never adequacy - krokai lists what a person recorded; what a letter shows is the attorney's "
            "decision")
STANDING = ("Each line is a person's statement or the letter's own words, sliced from its file; krokai never contacts a "
            "signer and never decides who wrote a letter or what it shows.")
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
    if kind in ("signer", "relation", "cv") and not (isinstance(ev.get("signer"), int) and ev["signer"] >= 1):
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
                                 "lines": []})
        if kind in ("signer", "relation", "cv", "date") and e["kind"] is None:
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
    entries, problems, _exists = load(cfg.root)
    for n, why in problems[:5]:
        printer("🟡 the register's line %d cannot be read (%s) - `krokai letters` names every such line." % (n, why))
    known = entries.get(eid)
    if not (known and known["kind"]) and not kind:
        printer("🔴 %s is not registered yet: give --kind (%s) - what a person reads the document to be."
                % (eid, " | ".join(KINDS)))
        return 2
    wants_slice = any(fr for fr, _to in asked.values())
    if not (kind or wants_slice or nosig or nodate or day or cv):
        printer("🔴 nothing to record: give --kind, a slice (--name-from, --position-from, --relation-from, "
                "--date-from), --no-signature-found, --cv, --no-date-found or --date.")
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
    if not events:
        printer("nothing new: the register already holds %s as %s." % (eid, kind))
        return 0
    for ln in shown:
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


def _cv_line(cfg, s, files_of):
    ev = s.get("cv")
    if not ev:
        return "CV: no CV recorded"
    v = ev["cv"]
    if v == "none-expected":
        return "CV: none expected, as stated by %s" % _stated(ev)
    if v == "in-letter":
        return "CV: bound into the letter's own exhibit, as stated by %s" % _stated(ev)
    first = ""
    for p in files_of.get(v) or ():
        text, _w = _text_of(cfg, p)
        first = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")
        if first:
            break
    return "CV: %s%s - stated by %s" % (v, " «%s»" % first[:80] if first else " (no file with text found)", _stated(ev))


def listing(cfg, docs, printer=print):
    """`krokai letters` - the register: the presence banner, the counts, one block per entry, the candidates no person
    registered, the exclusions (and a caption that still names one), the lines krokai could not read. Exit 0 once it
    ran, 1 when the register holds a line it cannot read or a slice whose file is gone."""
    entries, problems, exists = load(cfg.root)
    cands = candidates(cfg, docs)
    regs = registered(entries)
    excl = sorted((e for e, v in entries.items() if v["excluded"]), key=_idkey)
    open_ = sorted((e for e in cands if e not in regs and e not in excl), key=_idkey)
    printer("krokai letters - the support-letters register (%s)" % REGISTER.replace(os.sep, "/"))
    printer(PRESENCE)
    printer("registered %d · candidates not registered %d · excluded %d%s" % (
        len(regs), len(open_), len(excl), "" if exists else " - no register yet"))
    from .exhibit_quote import exhibit_files
    ids = sorted(set(regs) | {s["cv"]["cv"] for v in entries.values() for s in v["signers"].values()
                              if s.get("cv") and s["cv"]["cv"] not in CV_WORDS}, key=_idkey)
    files_of = exhibit_files(cfg, ids) if ids else {}
    gone = []
    for eid in regs[:CAP]:
        v = entries[eid]
        printer("")
        printer("%s · %s · registered by %s" % (eid, v["kind"]["kind"], _stated(v["kind"])))
        if not v["signers"]:
            printer("  signer: not recorded")
        for n in sorted(v["signers"]):
            s = v["signers"][n]
            sig = s.get("signature")
            if sig is None:
                name = "name not recorded"
            elif sig.get("no_signature"):
                name = "no signature block found, as stated by %s" % _stated(sig)
            else:
                name = "name %s" % _say_slice(sig["name"]["text"])
            pos = " · position %s" % _say_slice(s["position"]["position"]["text"]) if s.get("position") else ""
            printer("  signer %d · %s%s" % (n, name, pos))
            if s.get("relation"):
                printer("    the letter's words on its writer's relation: %s" % _say_slice(s["relation"]["words"]["text"]))
            else:
                printer("    the letter's words on its writer's relation: not recorded")
            printer("    " + _cv_line(cfg, s, files_of))
        d = v["date"]
        if d is None:
            printer("  date: not recorded")
        elif "date" in d:
            printer("  date: %s - the date the letter prints" % _say_slice(d["date"]["text"]))
        elif d.get("no_date"):
            printer("  date: no date found, as stated by %s" % _stated(d))
        else:
            printer("  date: %s - typed by %s, resting on that person's word (no slice)" % (d["day"], _stated(d)))
        sliced = sorted({sl["file"] for sl in _slices(v)})
        for f in sliced:
            if not os.path.isfile(cfg.abs(f)):
                gone.append((eid, f))
                printer("  🔴 sliced from %s - the file is gone" % f)
        if sliced:
            printer("  sliced from %s" % ", ".join(sliced))
        for ln in placeholder_lines(cfg, files_of.get(eid) or []):
            printer(ln)
    if len(regs) > CAP:
        printer("… and %d more registered (the register holds all)" % (len(regs) - CAP))
    if open_:
        printer("")
        printer("Candidates not registered - named as letters, nothing recorded about them; a person registers each "
                "(`krokai letters add <id> --kind <kind> --by <who>`) or excludes it (`krokai letters exclude <id> "
                "--why \"...\" --by <who>`):")
        for eid in open_[:CAP]:
            printer("  %s - %s" % (eid, "; ".join(cands[eid][:3])))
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
    printer("")
    printer(STANDING)
    return 1 if problems or gone else 0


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
