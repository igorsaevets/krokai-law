# -*- coding: utf-8 -*-
"""K405d (design K405b D1-D3, D5-D8, D16, D19, D20): the decision register - what a PERSON told krokai about the
matter, kept in `.krokai/decisions.jsonl`: in v1 which criteria the petition letter argues (`krokai decide criteria`) and
the withdrawal of such a line (`krokai decide --withdraw`).

🔴 K405 (2026-12-22): on the K405 probe an agent ran `petition choose` for three EB-1A criteria with no word from anyone,
and every output read the same as if the attorney had chosen them (K415 had measured one fresh agent of six choosing
five). Which criteria a letter argues is the attorney's decision, and nothing recorded who made it. Nine architecture
opinions (private record K405b) agreed on a record krokai is TOLD and keeps - never verifies, never gates on, never lets
clear a red: a register an agent can fill with a forged name in seconds must buy nothing, so no exit code of `check`,
`close`, `next` or `petition status` reads it (D7).

A line holds the category, the criteria stated to argue and - only when stated - not to argue, who stated it (a name or
initials, never a role word: «by attorney» is what a forged line would say), who typed the command (client, attorney,
team, agent), the day stated (optional, never in the future), krokai's clock and version, and `after`: the seconds since
each named criterion's section file was last written (krokai computes it; no word says what it means). A reason
(`--why`) is kept and printed by `krokai decide --history` only - it is strategy, the attorney's work product.

The fold: per (category, criterion) the last line not withdrawn holds, so a later line adds or drops one without
restating the set; a withdrawn line counts nowhere and the line before it holds again. The sections are compared LIVE on
every call, never bound to a line. A line for another category than the workspace's is listed, never applied. A line
krokai cannot read is named with its number, and `krokai decide` exits 1 until a person repairs it.

It imports nothing above it: the callers (`criteria.workspace_view`) pass the workspace in as a «view» - {category,
known (the category's ids in reading order), choosable (the ids a letter may argue or not: criteria, the one-time
achievement, comparable evidence - the base, the prongs and the final merits are argued in every petition of the
category), argued {id: [section files]}, written {id: the newest section file's mtime}}.

🔴 K405e (design K405b D4, D12): `krokai decide read <entry ids>` - a person read a part-2 entry of READING-LIST.md (does
the passage support the sentence?). Every round listed every entry again: measured in K405 part 1, the entry's number
moves (4 -> 5) when a quotation is added above it, and result.json's rows had no id - a read kept by a number rots in two
rounds. So a read is bound to the WORDS of the pair: the reading key (`reading_key`) is a sha256 over the quotation, the
draft sentences that use it, the source passage as the list shows it and the source file, each folded as `check` folds
text. A read STANDS while the last check's part 2 holds an entry with its key - an edit of any of those words makes the
key new and lists the entry again - and the next check leaves a standing read's entry out of part 2, saying how many were
left out and by whom. A judge's doubt lists a read entry again. No exit code reads a read either (D7)."""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import re
import time

from . import __version__
from .normalize import normalise

REGISTER = os.path.join(".krokai", "decisions.jsonl")
HEADER = {"_doc": "krokai decision register (K405d): one line per decision a person stated - appended, never rewritten; "
                  "per category and criterion the last line not withdrawn holds, and the earlier ones stay as its "
                  "history. Read it with `krokai decide`; write it with `krokai decide criteria` and `krokai decide "
                  "--withdraw`. krokai was told: it verifies no one, and no exit code of check, close or next reads it.",
          "version": 1}
EVENTS = ("criteria", "read", "withdraw")
# K405e (D4): the reading key's recipe - a new recipe makes every key new on purpose (every read lapses and its entry is
# listed again), never two recipes matching one key
KEY_RECIPE = 1
_KEY = re.compile(r"[0-9a-f]{64}")
_ID = re.compile(r"(?i)^(?:r-)?([0-9a-f]{8,64})$")
TYPED_BY = ("client", "attorney", "team", "agent")          # = matter.WHO_IDS - a selftest holds the two equal
# D5: a role is no name - a line «by attorney» is the line an agent would forge; an agent's own name is accepted
ROLE_WORDS = frozenset(("attorney", "lawyer", "counsel", "agent", "ai", "ai agent", "assistant", "ai assistant", "team",
                        "staff", "client", "paralegal", "firm", "law firm", "user", "beneficiary", "petitioner"))
_ARTICLE = re.compile(r"^(the|a|an|our|my|your|their)\s+")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_SPLIT = re.compile(r"[,\s]+")
TOLD = "stated by a person - krokai was told; it verifies no one, and no exit code reads it"
SHORT = "stated by a person; krokai verifies no one"
WHOSE = "which criteria the letter argues is the attorney's decision"


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def register_path(root):
    return os.path.join(root, REGISTER)


def role_word(by):
    """The role word `by` is, "" when it is a name or initials."""
    s = re.sub(r"[.,;:!?\"'«»()]+", " ", (by or "").lower())
    s = _ARTICLE.sub("", " ".join(s.split()))
    return s if s in ROLE_WORDS else ""


def _ids(ev, k):
    v = ev.get(k)
    return list(v) if isinstance(v, list) else []


# ------------------------------------------------------------------------------------------------- reading the record
def _invalid(ev):
    """Why a line is no statement this register holds - "" when it is one (D20)."""
    kind = ev.get("event")
    if kind not in EVENTS:
        if isinstance(kind, str) and kind.replace("_", "").isalpha():
            return ("event «%s» is not one this krokai reads (written by %s) - update krokai before relying on this "
                    "register; never edit the line" % (kind, ev.get("krokai") or "?"))
        return "no event of %s" % "/".join(EVENTS)
    if not isinstance(ev.get("by"), str) or not ev["by"].strip():
        return "%s: no «by» - who stated it" % kind
    if role_word(ev["by"]):
        return "%s: «by» is the role «%s», not a name" % (kind, ev["by"].strip())
    if ev.get("typed_by") not in TYPED_BY:
        return "%s: «typed_by» «%s» is none of %s" % (kind, ev.get("typed_by"), ", ".join(TYPED_BY))
    for f in ("at", "krokai"):
        if not isinstance(ev.get(f), str) or not ev[f].strip():
            return "%s: no «%s»" % (kind, f)
    if "why" in ev and not isinstance(ev["why"], str):
        return "%s: its «why» is no text" % kind
    if kind == "withdraw":
        if not (isinstance(ev.get("of"), int) and ev["of"] >= 1):
            return "withdraw: «of» is no line number"
        if not (ev.get("why") or "").strip():
            return "withdraw: no «why»"
        return ""
    if kind == "read":
        if not (isinstance(ev.get("key"), str) and _KEY.fullmatch(ev["key"])):
            return "read: «key» is no reading key (64 hex digits)"
        s = ev.get("after_check_s")
        if "after_check_s" in ev and not (isinstance(s, int) and not isinstance(s, bool) and s >= 0):
            return "read: «after_check_s» is no count of seconds"
        if "check" in ev and not isinstance(ev["check"], str):
            return "read: «check» is no report folder"
        return ""
    if not isinstance(ev.get("category"), str) or not ev["category"].strip():
        return "criteria: no category"
    for f in ("argue", "not"):
        if f in ev and not (isinstance(ev[f], list) and all(isinstance(x, str) and x.strip() for x in ev[f])):
            return "criteria: «%s» is no list of ids" % f
    a, n = _ids(ev, "argue"), _ids(ev, "not")
    if not a and not n:
        return "criteria: no id to argue or not"
    if set(a) & set(n):
        return "criteria: %s stands in «argue» and «not»" % ", ".join(sorted(set(a) & set(n)))
    if "on" in ev and not _DAY.fullmatch(str(ev["on"])):
        return "criteria: «on» is no day YYYY-MM-DD"
    if "after" in ev and not (isinstance(ev["after"], dict)
                              and all(isinstance(v, int) for v in ev["after"].values())):
        return "criteria: «after» is no {id: seconds}"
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
    """(state, problems): state {"holders": {(category, id): (line event, argue?)}, "withdrawn": {line: withdraw
    event}, "by_line": {line: event}, "reads": {key: [read events not withdrawn, in file order]}} - per (category, id)
    the last criteria line not withdrawn; (line, reason) for a withdrawal that names no earlier criteria or read line,
    or one withdrawn already."""
    by_line = {ev["_line"]: ev for ev in events or ()}
    withdrawn, problems = {}, []
    for ev in events or ():
        if ev["event"] != "withdraw":
            continue
        t = by_line.get(ev["of"])
        if t is None or t["event"] not in ("criteria", "read") or ev["of"] >= ev["_line"]:
            problems.append((ev["_line"], "withdraw: line %d is no criteria or read line before it" % ev["of"]))
        elif ev["of"] in withdrawn:
            problems.append((ev["_line"], "withdraw: line %d was withdrawn by line %d already"
                             % (ev["of"], withdrawn[ev["of"]]["_line"])))
        else:
            withdrawn[ev["of"]] = ev
    holders = {}
    for ev in events or ():
        if ev["event"] == "criteria" and ev["_line"] not in withdrawn:
            for c in _ids(ev, "argue"):
                holders[(ev["category"], c)] = (ev, True)
            for c in _ids(ev, "not"):
                holders[(ev["category"], c)] = (ev, False)
    reads = {}
    for ev in events or ():
        if ev["event"] == "read" and ev["_line"] not in withdrawn:
            reads.setdefault(ev["key"], []).append(ev)
    return {"holders": holders, "withdrawn": withdrawn, "by_line": by_line, "reads": reads}, problems


def load(root):
    """(state, problems, exists) - the folded register and every line krokai could not take."""
    events, problems = read(root)
    state, more = fold(events)
    return state, problems + more, events is not None


def held_by(state, line):
    """[(category, id, argue?)] a criteria line holds now - [] when it is withdrawn or superseded for every id."""
    return [(k, c, a) for (k, c), (ev, a) in sorted(state["holders"].items()) if ev["_line"] == line]


# ------------------------------------------------------------------------------------------------------------ writing
def append(root, events):
    """Append `events` (the header first, when the file is new) - one JSON line each, synced before it returns; a last
    line a crash left without its line end gets one first (the letters register's writer, K374 / K380)."""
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


def _last_line(root):
    with io.open(register_path(root), encoding="utf-8-sig", errors="replace") as fh:
        return sum(1 for _ln in fh)


# ------------------------------------------------------------------------------------------------- the comparison
def compare(state, view):
    """What the sections argue beside what a person stated, for the workspace's category (D8) - the lists every surface
    prints from. `state` may be None (no register)."""
    cat = view["category"]
    holders = (state or {}).get("holders") or {}
    per = {c: {"line": ev["_line"], "argue": a, "by": ev["by"], "typed_by": ev["typed_by"], "on": ev.get("on")}
           for (k, c), (ev, a) in holders.items() if k == cat}
    argued = view.get("argued") or {}
    known = list(view.get("known") or ())
    choose = set(view.get("choosable") or ())
    gone = {}
    for ln, w in sorted(((state or {}).get("withdrawn") or {}).items()):
        ev = state["by_line"][ln]
        if ev["event"] == "criteria" and ev["category"] == cat:       # K405e: a withdrawn read names no category
            for c in _ids(ev, "argue") + _ids(ev, "not"):
                gone[c] = (ln, w["_line"])
    return {"category": cat, "per": per,
            "argued": [c for c in known if c in choose and c in argued],
            "no_decision": [c for c in known if c in choose and c in argued and c not in per],
            "ahead": [c for c in known if c in per and per[c]["argue"] and c not in argued],
            "against": [c for c in known if c in per and not per[c]["argue"] and c in argued],
            "withdrawn": {c: gone[c] for c in gone if c in argued and c not in per},
            "other": sorted({ev["_line"]: k for (k, _c), (ev, _a) in holders.items() if k != cat}.items()),
            "unknown": sorted({(ev["_line"], c) for (k, c), (ev, _a) in holders.items() if k == cat and c not in known})}


def decision_bit(d):
    """«decision: argue, line 2, stated by J. Doe (typed: team) on 2026-12-20» - one criterion's holder."""
    return "decision: %s, line %d, stated by %s (typed: %s)%s" % (
        "argue" if d["argue"] else "not", d["line"], d["by"], d["typed_by"], " on %s" % d["on"] if d.get("on") else "")


def _nd(c, cmp):
    w = cmp["withdrawn"].get(c)
    return "%s (its line %d was withdrawn by line %d)" % (c, w[0], w[1]) if w else c


def gap_lines(cmp, problems=(), argued_in=None):
    """The 🟡 lines - what the sections argue beside what a person stated; [] when nothing differs (D8). Never a gate."""
    out = []
    if cmp["no_decision"]:
        # never in backticks: `next --json` lists a backticked command as a step's «do», and an agent runs «do» - the
        # line would hand it the attorney's decision to record (HY48)
        out.append("🟡 argued with no decision recorded: %s - %s; krokai decide criteria records what the attorney "
                   "states" % (", ".join(_nd(c, cmp) for c in cmp["no_decision"]), WHOSE))
    if cmp["against"]:
        out.append("🟡 recorded not to argue, a section argues it: %s" % ", ".join(
            "%s (line %d%s)" % (c, cmp["per"][c]["line"],
                                ", in %s" % ", ".join(argued_in[c]) if argued_in and argued_in.get(c) else "")
            for c in cmp["against"]))
    if cmp["ahead"]:
        out.append("🟡 recorded to argue, no section argues it yet: %s"
                   % ", ".join("%s (line %d)" % (c, cmp["per"][c]["line"]) for c in cmp["ahead"]))
    for ln, k in cmp["other"]:
        out.append("🟡 line %d records criteria for %s; the workspace is %s - never applied" % (ln, k, cmp["category"]))
    for ln, c in cmp["unknown"]:
        out.append("🟡 line %d names %s - no id of %s in this krokai" % (ln, c, cmp["category"]))
    if problems:
        out.append("🟡 the decision register holds %d line(s) krokai cannot read - `krokai decide --history` names each"
                   % len(problems))
    return out


def count_line(cmp):
    """The line beside the criteria count in `petition status`, never in it."""
    n = sum(1 for d in cmp["per"].values() if d["argue"])
    return ("decisions recorded (krokai decide): argue %d, not %d - each %s" % (n, len(cmp["per"]) - n, SHORT))


def told(view, state, problems, exists):
    """result.json «decision_register».«told».«criteria» (D13) - no «why» (D6); None when the matter has neither a
    petition workspace nor a register."""
    if view is None and not exists:
        return None
    out = {"register": REGISTER.replace(os.sep, "/"), "exists": bool(exists),
           "problems": [{"line": n, "reason": r} for n, r in problems]}
    if view is None:
        out.update(category=None, argued=[], decisions=[])
        return out
    cmp = compare(state, view)
    out.update(category=cmp["category"], argued=cmp["argued"],
               decisions=[dict(criterion=c, **d) for c, d in sorted(cmp["per"].items(),
                                                                     key=lambda x: (x[1]["line"], x[0]))],
               argued_no_decision=cmp["no_decision"], recorded_not_argued=cmp["ahead"],
               recorded_not_but_argued=cmp["against"],
               other_category=[{"line": ln, "category": k} for ln, k in cmp["other"]])
    return out


def check_lines(reg, profile):
    """`check --filing`'s one line in its decision block (D8) - [] under compat, with no workspace, or nothing to say."""
    t = (((reg or {}).get("told") or {}).get("criteria")) if isinstance(reg, dict) else None
    if profile != "filing" or not isinstance(t, dict) or not t.get("category"):
        return []
    rec = {d.get("criterion") for d in t.get("decisions") or () if isinstance(d, dict)}
    arg = t.get("argued") or []
    if not arg and not rec:
        return []
    return ["   criteria: %d argued, %d with a recorded decision - REPORT.md «Decision register» (%s)"
            % (len(arg), len([c for c in arg if c in rec]), SHORT)]


def report_body(reg):
    """REPORT.md's «Decision register», the part krokai was TOLD (D14): the criteria, then the reads (K405e) - [] when
    there is nothing to say."""
    return _criteria_body(reg) + _reads_body(reg)


def _criteria_body(reg):
    t = (((reg or {}).get("told") or {}).get("criteria")) if isinstance(reg, dict) else None
    if not isinstance(t, dict) or not (t.get("argued") or t.get("decisions") or t.get("problems")):
        return []
    md = ["### What krokai was told: the criteria (`%s`)" % t.get("register"), "",
          "%s. Each line below is what a person stated, by whom and who typed it; krokai verifies no one, and no "
          "record moves the decision or the exit code." % (WHOSE[0].upper() + WHOSE[1:]), ""]
    if t.get("category"):
        md.append("* category %s (the petition workspace): %d criteria argued by a section, %d with a recorded "
                  "decision" % (t["category"], len(t.get("argued") or []), len(
                      [c for c in t.get("argued") or [] if c in {d["criterion"] for d in t.get("decisions") or []}])))
    for d in t.get("decisions") or ():
        md.append("* %s: %s" % (d["criterion"], decision_bit(d)))
    for k, words in (("argued_no_decision", "🟡 argued with no decision recorded"),
                     ("recorded_not_but_argued", "🟡 recorded not to argue, a section argues it"),
                     ("recorded_not_argued", "🟡 recorded to argue, no section argues it yet")):
        if t.get(k):
            md.append("* %s: %s" % (words, ", ".join(t[k])))
    for o in t.get("other_category") or ():
        md.append("* 🟡 line %d records criteria for %s; the workspace is %s - never applied"
                  % (o["line"], o["category"], t.get("category")))
    if t.get("problems"):
        md.append("* 🟡 %d line(s) krokai cannot read - `krokai decide --history` names each" % len(t["problems"]))
    return md + [""]


# ------------------------------------------------------------------------------------- the reading key (K405e, D4, D12)
def reading_key(e):
    """The reading key of one READING-LIST.md entry (`reading.build`): sha256 over canonical JSON of the quotation, the
    draft sentences that use it (each place's sentence and the one before it, as the list shows them - sorted, so a
    renamed or reordered draft moves nothing; every place, the ones past the five shown included), the source passage
    as the list shows it (the sentences around, the quoted pieces and the words left out between them) and the source
    file - each folded as `check` folds text before it compares (`normalize.normalise`: whitespace, line-break hyphens,
    typography, ligatures, invisible characters; no case fold). Never the entry's number (it moves when a quotation is
    added above), never the citation alone (it stands in the sentence - X23), never a file's whole hash (an edit far
    from the passage would lapse every read). None for an entry that shows no passage or no draft sentence: a read is
    bound to the words read, and such an entry shows none of one side."""
    if not e.get("passage") or not e.get("places"):
        return None
    r, pas = e["row"], e["passage"]
    obj = {"v": KEY_RECIPE, "quote": normalise(r.get("quote") or ""),
           "sentences": sorted([normalise(cl.get("lead") or ""), normalise(cl.get("shown") or "")]
                               for _rel, cl in e["places"]),
           "passage": [normalise(pas.get("before") or ""),
                       [[normalise(t), bool(q)] for t, q in pas.get("pieces") or ()], normalise(pas.get("after") or "")],
           "source": (r.get("where") or "").replace("\\", "/")}
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                          .encode("utf-8")).hexdigest()


def key_entries(entries):
    """Set each entry's «key» (None when it can take no read) - {"part1": [...], "part2": [...]}, the keys in the
    list's order: what `check` keeps in its record (.krokai/last_check.json «reading») for `krokai decide read`."""
    out = {"part1": [], "part2": []}
    for e in entries:
        e["key"] = reading_key(e)
        if e["key"]:
            out["part1" if e["flagged"] else "part2"].append(e["key"])
    return out


def who_counts(evs):
    """[(by, typed_by, n)] - who recorded these reads, most first (D19: counted, never read as anything)."""
    n = {}
    for ev in evs:
        n[(ev["by"], ev["typed_by"])] = n.get((ev["by"], ev["typed_by"]), 0) + 1
    return [(b, t, c) for (b, t), c in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def reads_now(root, entries):
    """`check`'s view (D12): (reads, told) - reads {key: the latest standing read line} for the part-2 entries of THIS
    check a read line holds; told = result.json «told».«reads» (D13), None when the matter has no register."""
    events, _problems = read(root)
    if events is None:
        return {}, None
    state, _more = fold(events)
    part2 = [e for e in entries if e.get("key") and not e["flagged"]]
    keys2 = {e["key"] for e in part2}
    reads = {k: evs[-1] for k, evs in state["reads"].items() if k in keys2}
    held = [reads[e["key"]] for e in part2 if e["key"] in reads]
    return reads, {"standing": sum(len(evs) for k, evs in state["reads"].items() if k in keys2),
                   "lapsed": sum(len(evs) for k, evs in state["reads"].items() if k not in keys2),
                   "entries_read": len(held), "entries_not_read": len(part2) - len(held),
                   "by": [{"by": b, "typed_by": t, "entries": c} for b, t, c in who_counts(held)]}


def _reads_body(reg):
    r = (((reg or {}).get("told") or {}).get("reads")) if isinstance(reg, dict) else None
    if not isinstance(r, dict) or not (r.get("standing") or r.get("lapsed")):
        return []
    md = ["### What krokai was told: the reading list", "",
          "Part-2 entries of READING-LIST.md a person stated they read (`krokai decide read`). A read stands only while "
          "the entry's words stand - the sentence, the quotation, the source passage and the source; krokai keeps each "
          "statement and verifies no one, and no record moves the decision or the exit code.", "",
          "* %d entr%s recorded as read and unchanged since - left out of READING-LIST.md part 2; %d with no read "
          "recorded" % (r.get("entries_read") or 0, "y" if r.get("entries_read") == 1 else "ies",
                        r.get("entries_not_read") or 0)]
    if r.get("by"):
        md.append("* recorded as read by: %s" % ", ".join("%s (typed: %s) %d" % (x["by"], x["typed_by"], x["entries"])
                                                           for x in r["by"]))
    if r.get("lapsed"):
        md.append("* %d read line(s) lapsed - no entry of this check holds their words (`krokai decide --history` lists "
                  "each)" % r["lapsed"])
    return md + [""]


def _last_reading(root):
    """(record, part-1 keys, part-2 keys, why) - the last check's reading list as its record keeps it; `why` says why
    there is none."""
    from .checkrecord import load as last_check
    rec, problem = last_check(root)
    if problem:
        return rec, [], [], "the record of the last check could not be read (%s)" % problem
    if not rec:
        return rec, [], [], "no check recorded in this matter - run krokai check"
    if rec.get("state") != "done":
        return rec, [], [], "the last check stopped before it wrote a reading list - run krokai check"
    rd = rec.get("reading")
    if not isinstance(rd, dict):
        return rec, [], [], "the last check was made by a krokai without reading keys - run krokai check again"
    return rec, [k for k in rd.get("part1") or () if isinstance(k, str)], \
        [k for k in rd.get("part2") or () if isinstance(k, str)], None


def _folder(rec):
    return os.path.dirname(str(rec.get("report") or "")).replace("\\", "/") or "?"


def _seen_lines(root, rec):
    """How many lines of the decision register the last check read (K405f2), counted as `read` numbers them - 0 when
    the matter had no register then; None when its record keeps no figures (a check by an older krokai, or one that
    stopped) or the register's first bytes are no longer the ones that check read."""
    if "register" not in rec:
        return None
    then = rec.get("register")
    if then is None:
        return 0
    if not isinstance(then, dict) or then.get("error"):
        return None
    size = then.get("bytes")
    p = register_path(root)
    data = b""
    if os.path.isfile(p):
        with io.open(p, "rb") as fh:
            data = fh.read()
    if (not isinstance(size, int) or len(data) < size
            or hashlib.sha256(data[:size]).hexdigest() != then.get("sha256")):
        return None
    with io.TextIOWrapper(io.BytesIO(data[:size]), encoding="utf-8-sig", errors="replace") as fh:
        return sum(1 for _ln in fh)


def close_reading_line(root):
    """`close` / `next` [9] (D12): the last check's part-2 entries with no read recorded - a plain line: no 🟡, so the
    step's state and `who` never move with it (with one, every matter's [9] would read open until someone records reads,
    and a read nobody made would turn it back), never the gate or ALL CLEAR; no backticks (HY48: `next --json` lists a
    backticked command as a step's «do»). None when the last check listed no part-2 entry that takes a read."""
    rec, _p1, p2, why = _last_reading(root)
    if why or not p2:
        return None
    events, problems = read(root)
    state, more = fold(events)
    rd = state["reads"]
    done = [k for k in p2 if k in rd]
    # 🔴 K405f2: «after the last check» = no read of the key stood in the register's lines the check READ (its record's
    # «register» bytes and sha256) - never by the clock: K405e compared time stamps to the second, and the after-
    # measurement's arm C (a read, then a check in the same second) read «1 of them after the last check (it still lists
    # them)» while that check had left the entry out. No figures, or first bytes no longer those the check read: no
    # count (`after_check_line` names the change).
    seen = _seen_lines(root, rec)
    late = 0 if seen is None else len([k for k in done if k not in fold([ev for ev in events or ()
                                                                         if ev["_line"] <= seen])[0]["reads"]])
    tail = ", %d of them after the last check (it still lists them)" % late if late else ""
    bad = "; the decision register holds %d line(s) krokai cannot read" % len(problems + more) if problems or more else ""
    if not done:
        return ("reading list: %d part-2 entr%s with no read recorded - READING-LIST.md part 2; whether each passage "
                "supports its sentence is a person's reading (krokai decide read records who read it)%s"
                % (len(p2), "y" if len(p2) == 1 else "ies", bad))
    if len(done) == len(p2):
        return ("reading list: all %d part-2 entr%s recorded as read%s - %s (krokai decide --history lists who and "
                "when)%s" % (len(p2), "y" if len(p2) == 1 else "ies", tail, SHORT, bad))
    return ("reading list: %d of %d part-2 entries with no read recorded; %d recorded as read%s - %s%s"
            % (len(p2) - len(done), len(p2), len(done), tail, SHORT, bad))


def after_check_line(root):
    """`close` / `next` [9] (K405f, design K405b D15): the statements appended to the register after the last check
    read it - its REPORT.md and (under filing) its SIGNER.md do not hold them. Counted by BYTES, never by the clock: the
    check record keeps the register's size and sha256 as the check read it («register», `signer.seen_of`), and a line
    past that prefix is «after» - an agent that records a read and runs a quick check in the same second would read
    «after» by its time stamp. The register is never an input the record's own check compares (`checkrecord._stale`):
    that would ask for a new check after every statement, and the new check would read it again (CX42). A plain line,
    as `close_reading_line` (no 🟡, no backticks: never the gate, ALL CLEAR, the step's state or `who`); None when
    nothing was appended, or the record keeps no figures (a check by an older krokai, or one that stopped)."""
    from .checkrecord import load as last_check
    rec, problem = last_check(root)
    if problem or rec.get("state") != "done" or "register" not in rec:
        return None
    then = rec.get("register")
    if isinstance(then, dict) and then.get("error"):
        return None
    p = register_path(root)
    data = b""
    if os.path.isfile(p):
        with io.open(p, "rb") as fh:
            data = fh.read()
    page = (rec.get("decision") or {}).get("profile") == "filing"
    held = "its REPORT.md%s %s not hold them" % (" and SIGNER.md" if page else "", "do" if page else "does")
    again = "run krokai check for a %s that holds them" % ("page" if page else "report")
    if isinstance(then, dict):
        size = then.get("bytes")
        if (not isinstance(size, int) or len(data) < size
                or hashlib.sha256(data[:size]).hexdigest() != then.get("sha256")):
            return ("decision register: its lines are not the %s the last check read (%s) - lines were changed or "
                    "removed, not only added; %s; krokai decide --history reads every line"
                    % (then.get("lines"), rec.get("at"), again))
        data = data[size:]
    late = 0
    for raw in data.decode("utf-8", "replace").splitlines():
        s = raw.strip().lstrip("﻿")
        if not s:
            continue
        try:
            ev = json.loads(s)
        except ValueError:
            ev = None
        if isinstance(ev, dict) and "_doc" in ev and "event" not in ev:
            continue                                                 # the header a first statement writes
        late += 1
    if not late:
        return None
    return ("decision register: %d line(s) recorded after the last check (%s) - %s; %s"
            % (late, rec.get("at"), held, again))


# --------------------------------------------------------------------------------------------------------- commands
def _who(a, printer, did="decided"):
    """2 after naming what is wrong with --by / --typed-by, else 0."""
    by = (getattr(a, "by", None) or "").strip()
    if not by or not re.search(r"[^\W\d_]", by):
        printer("🔴 --by is required: the name or initials of the person who %s - krokai keeps it as stated" % did)
        return 2
    if role_word(by):
        printer("🔴 --by «%s» is a role, not a name: write the name or initials of the person who %s (an agent "
                "writes its own name - krokai keeps what it was told, and a role reads as a record of no one)"
                % (by, did))
        return 2
    if getattr(a, "typed_by", None) not in TYPED_BY:
        printer("🔴 --typed-by %s is required: who typed this command" % "|".join(TYPED_BY))
        return 2
    return 0


def _base(a):
    return {"by": a.by.strip(), "typed_by": a.typed_by, "at": _now(), "krokai": __version__}


def _say(ev):
    parts = []
    if _ids(ev, "argue"):
        parts.append("argue %s" % ", ".join(ev["argue"]))
    if _ids(ev, "not"):
        parts.append("not %s" % ", ".join(ev["not"]))
    return "criteria %s · %s · stated by %s (typed: %s)%s" % (ev["category"], " · ".join(parts), ev["by"],
                                                             ev["typed_by"], " on %s" % ev["on"] if ev.get("on") else "")


def _list_arg(vals):
    out = []
    for v in vals or ():
        for t in (v if isinstance(v, (list, tuple)) else [v]):
            for x in _SPLIT.split(t or ""):
                if x and x not in out:
                    out.append(x)
    return out


def decide_criteria(root, view, a, printer=print):
    """`krokai decide criteria <ids> [--not <ids>] --by <name> --typed-by <who> [--on <day>] [--why <text>] [--apply]`
    - one line; a dry run unless --apply. 0 written / shown, 1 written beside a line krokai cannot read, 2 usage."""
    rc = _who(a, printer)
    if rc:
        return rc
    if view is None:
        printer("🔴 no readable petition workspace in this matter - the criteria are its category's (`krokai petition "
                "init <category>` makes one; `krokai petition status` says what is wrong with one); nothing written")
        return 2
    argue, nots = _list_arg(getattr(a, "ids", None)), _list_arg(getattr(a, "not_ids", None))
    known = list(view["known"])
    bad = [c for c in argue + nots if c not in known]
    if bad or not (argue or nots):
        printer("🔴 %s - the ids of %s: %s; nothing written" % (
            ("%s: not an id of %s" % (", ".join(bad), view["category"])) if bad else "no criterion named",
            view["category"], ", ".join(known)))
        return 2
    both = [c for c in argue if c in nots]
    if both:
        printer("🔴 %s stands both to argue and --not; nothing written" % ", ".join(both))
        return 2
    ev = {"event": "criteria", "category": view["category"]}
    if argue:
        ev["argue"] = argue
    if nots:
        ev["not"] = nots
    on = getattr(a, "on", None)
    if on:
        try:
            day = datetime.date.fromisoformat(on)
        except ValueError:
            day = None
        if day is None or not _DAY.fullmatch(on):
            printer("🔴 --on %s is no day YYYY-MM-DD; nothing written" % on)
            return 2
        if day > datetime.date.today():
            printer("🔴 --on %s is after today - a decision is stated for a day it was made; nothing written" % on)
            return 2
        ev["on"] = on
    ev.update(_base(a))
    now = time.time()
    after = {c: max(0, int(now - view["written"][c])) for c in argue + nots if c in (view.get("written") or {})}
    if after:
        ev["after"] = after
    why = (getattr(a, "why", None) or "").strip()
    if why:
        ev["why"] = why
    state, problems, _exists = load(root)
    cur = compare(state, view)["per"]
    printer("krokai decide criteria - %s" % TOLD)
    for c in argue + nots:
        was = ("%s, line %d" % ("argue" if cur[c]["argue"] else "not", cur[c]["line"])) if c in cur \
            else "no decision recorded"
        printer("  %-22s %s -> %s" % (c, was, "argue" if c in argue else "not"))
    if not getattr(a, "apply", False):
        printer("Dry run - nothing written. With --apply this line goes to %s:" % REGISTER.replace(os.sep, "/"))
        printer("  %s" % _say(ev))
        return 0
    append(root, [ev])
    printer("line %d written to %s: %s" % (_last_line(root), REGISTER.replace(os.sep, "/"), _say(ev)))
    printer("`krokai petition status` sets it beside what the sections argue; `krokai decide --history` lists every line.")
    if problems:
        printer("🔴 the register holds %d line(s) krokai cannot read - `krokai decide --history` names each" % len(problems))
        return 1
    return 0


def _row_words(rec, root):
    """{key: «Probe Rule, Section 2 · "participation, either ..."»} from the last check's result.json - what a person
    is told they record; {} when it cannot be read (the ids alone are then shown)."""
    try:
        with io.open(os.path.join(root, str(rec.get("result") or "")), encoding="utf-8") as fh:
            rows = json.load(fh).get("rows") or []
    except (OSError, ValueError, AttributeError):
        return {}
    out = {}
    for r in rows:
        if isinstance(r, dict) and r.get("key"):
            q = " ".join(str(r.get("quote") or "").split())
            out[r["key"]] = "%s · «%s»" % ("; ".join(r.get("cites") or ()) or "no citation printed beside it",
                                         q[:80] + (" …" if len(q) > 80 else ""))
    return out


def decide_read(root, a, printer=print):
    """`krokai decide read <entry ids ...> --by <name> --typed-by <who> [--why <text>] [--apply]` (D4, D16) - one line
    per entry of the LAST check's READING-LIST.md part 2: a person read its passage against its sentence. Several
    explicit ids, never a pattern or «all». 0 written / shown, 1 written beside a line krokai cannot read, 2 usage,
    3 refused (no reading list in the last check, a part-1 entry, an id the last check's part 2 does not hold)."""
    rc = _who(a, printer, did="read them")
    if rc:
        return rc
    ids = _list_arg(getattr(a, "entry_ids", None))
    bad = [x for x in ids if not _ID.match(x)]
    if not ids or bad:
        printer("🔴 %s - an entry id is «r-» and 8 or more hex digits, as READING-LIST.md part 2 prints it beside each "
                "entry; nothing written" % ("%s: not an entry id" % ", ".join(bad) if bad else "no entry id given"))
        return 2
    rec, p1, p2, why = _last_reading(root)
    if why:
        printer("🔴 %s; nothing written" % why)
        return 3
    keys, refused = [], []
    for x in ids:
        h = _ID.match(x).group(1).lower()
        hit = sorted({k for k in p2 if k.startswith(h)})
        if len(hit) > 1:
            printer("🔴 %s matches %d entries of the last check - give more of its key; nothing written" % (x, len(hit)))
            return 2
        if hit:
            if hit[0] not in keys:
                keys.append(hit[0])
        elif any(k.startswith(h) for k in p1):
            refused.append("%s: flagged - part 1 takes no read (REPORT.md says what is wrong with it)" % x)
        else:
            refused.append("%s: no entry of the last check's part 2 holds it (%s) - its words changed since, or the id "
                           "is from another check" % (x, _folder(rec)))
    if refused:
        for ln in refused:
            printer("🔴 " + ln)
        printer("nothing written - each id must be an entry of the last check's READING-LIST.md part 2")
        return 3
    state, problems, _exists = load(root)
    words = _row_words(rec, root)
    try:
        then = datetime.datetime.strptime(str(rec.get("at")), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
        after = max(0, int((datetime.datetime.now(datetime.timezone.utc) - then).total_seconds()))   # D19
    except ValueError:
        after = None
    why_ = (getattr(a, "why", None) or "").strip()
    evs = []
    for k in keys:
        ev = dict({"event": "read", "key": k}, **_base(a))
        ev.update(check=_folder(rec), after_check_s=after, why=why_ or None)
        evs.append(ev)
    printer("krokai decide read - %s" % TOLD)
    for k in keys:
        was = state["reads"].get(k) or []
        printer("  r-%s %s%s" % (k[:8], words.get(k, ""), ("  (line %s records a read of it already)"
                                                            % ", ".join(str(ev["_line"]) for ev in was)) if was else ""))
    if not getattr(a, "apply", False):
        printer("Dry run - nothing written. With --apply %d line(s) go to %s, each stated by %s (typed: %s)."
                % (len(evs), REGISTER.replace(os.sep, "/"), a.by.strip(), a.typed_by))
        return 0
    append(root, evs)
    last = _last_line(root)
    printer("line(s) %s written to %s" % (", ".join(str(n) for n in range(last - len(evs) + 1, last + 1)),
                                        REGISTER.replace(os.sep, "/")))
    printer("The next `krokai check` leaves these entries out of READING-LIST.md part 2 while their words stand - an "
            "edit of the sentence, the quotation or the source passage lists one again.")
    if problems:
        printer("🔴 the register holds %d line(s) krokai cannot read - `krokai decide --history` names each" % len(problems))
        return 1
    return 0


def withdraw(root, view, a, printer=print):
    """`krokai decide --withdraw <line> --why <20+> --by <name> --typed-by <who> [--apply]` - a standing criteria line
    counts nowhere after it; the line before it holds again. A read line (K405e) counts nowhere after it either: its
    entry is listed again unless another read line holds its words. 0 written / shown, 1 beside an unreadable line,
    2 usage, 3 refused (withdrawn already, or it holds nothing now)."""
    from .bank_add import MIN_WHY
    rc = _who(a, printer)
    if rc:
        return rc
    why = (getattr(a, "why", None) or "").strip()
    if len(why) < MIN_WHY:
        printer("🔴 --why needs at least %d characters: why the line no longer stands; nothing written" % MIN_WHY)
        return 2
    state, problems, exists = load(root)
    n = a.withdraw
    ev = state["by_line"].get(n) if exists else None
    if ev is None or ev["event"] not in ("criteria", "read"):
        printer("🔴 line %d is no criteria or read line of %s (`krokai decide --history` numbers them); nothing written"
                % (n, REGISTER.replace(os.sep, "/")))
        return 2
    if n in state["withdrawn"]:
        printer("🔴 line %d was withdrawn by line %d already; nothing written" % (n, state["withdrawn"][n]["_line"]))
        return 3
    if ev["event"] == "read":
        w = dict({"event": "withdraw", "of": n, "why": why}, **_base(a))
        others = [x["_line"] for x in state["reads"].get(ev["key"]) or () if x["_line"] != n]
        printer("krokai decide --withdraw %d - %s" % (n, TOLD))
        printer("  read r-%s, line %d -> withdrawn; %s" % (
            ev["key"][:8], n, ("line(s) %s still record a read of the same words" % ", ".join(str(x) for x in others))
            if others else "the next check lists its entry again while its words stand"))
        if not getattr(a, "apply", False):
            printer("Dry run - nothing written. With --apply the withdrawal goes to %s." % REGISTER.replace(os.sep, "/"))
            return 0
        append(root, [w])
        printer("line %d written: line %d withdrawn, stated by %s (typed: %s)" % (_last_line(root), n, w["by"],
                                                                                w["typed_by"]))
        if problems:
            printer("🔴 the register holds %d line(s) krokai cannot read - `krokai decide --history` names each"
                    % len(problems))
            return 1
        return 0
    held = held_by(state, n)
    if not held:
        printer("🔴 line %d holds nothing now - later lines state each of its criteria; nothing written" % n)
        return 3
    w = dict({"event": "withdraw", "of": n, "why": why}, **_base(a))
    probe = dict(w, _line=10 ** 9)
    after, _p = fold([e for e in state["by_line"].values()] + [probe])
    printer("krokai decide --withdraw %d - %s" % (n, TOLD))
    for k, c, arg in held:
        h = after["holders"].get((k, c))
        printer("  %-22s %s, line %d -> %s" % (c, "argue" if arg else "not", n,
                                               ("%s, line %d holds again" % ("argue" if h[1] else "not", h[0]["_line"]))
                                               if h else "no decision recorded"))
    if not getattr(a, "apply", False):
        printer("Dry run - nothing written. With --apply the withdrawal goes to %s." % REGISTER.replace(os.sep, "/"))
        return 0
    append(root, [w])
    printer("line %d written: line %d withdrawn, stated by %s (typed: %s)" % (_last_line(root), n, w["by"],
                                                                            w["typed_by"]))
    if problems:
        printer("🔴 the register holds %d line(s) krokai cannot read - `krokai decide --history` names each" % len(problems))
        return 1
    return 0


def _raw_lines(root):
    with io.open(register_path(root), encoding="utf-8-sig", errors="replace") as fh:
        return [(n, ln.rstrip("\r\n")) for n, ln in enumerate(fh, 1) if ln.strip()]


def _status(ev, state, view):
    if ev["_line"] in state["withdrawn"]:
        return "withdrawn by line %d" % state["withdrawn"][ev["_line"]]["_line"]
    names = _ids(ev, "argue") + _ids(ev, "not")
    held = [c for c in names if state["holders"].get((ev["category"], c), (None,))[0] is ev]
    later = {}
    for c in names:
        if c not in held:
            later.setdefault(state["holders"][(ev["category"], c)][0]["_line"], []).append(c)
    sup = "; ".join("%s superseded by line %d" % (", ".join(cs), ln) for ln, cs in sorted(later.items()))
    out = "holds" if not later else ("superseded by line %s" % ", ".join(str(x) for x in sorted(later))
                                     if not held else "holds %s; %s" % (", ".join(held), sup))
    if view is not None and ev["category"] != view["category"]:
        out += " - for %s; the workspace is %s, never applied" % (ev["category"], view["category"])
    return out


def _clusters(events):
    """D19: lines grouped by (by, typed by, day) - counts and the shortest interval, computed, never read."""
    groups = {}
    for ev in events:
        groups.setdefault((ev["by"], ev["typed_by"], ev["at"][:10]), []).append(ev["at"])
    out = []
    for (by, typ, day), ats in sorted(groups.items(), key=lambda x: (x[0][2], x[0][0])):
        secs = []
        for at in sorted(ats):
            try:
                secs.append(datetime.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ"))
            except ValueError:
                pass
        gaps = [int((b - a).total_seconds()) for a, b in zip(secs, secs[1:])]
        out.append("  %s · typed by %s · %s: %d line(s)%s" % (by, typ, day, len(ats),
                                                              ", %d s apart at the shortest" % min(gaps) if gaps else ""))
    return out


def _read_status(ev, state, last):
    """D4: a read line stands while the last check's part 2 holds an entry with its key; else it has lapsed - kept,
    never counted, never deleted."""
    if ev["_line"] in state["withdrawn"]:
        return "withdrawn by line %d" % state["withdrawn"][ev["_line"]]["_line"]
    rec, p1, p2, why = last
    if why:
        return "not known - %s" % why
    if ev["key"] in p2:
        return "stands - the last check (%s) lists its words in part 2" % _folder(rec)
    if ev["key"] in p1:
        return "lapsed - the last check (%s) lists its words in part 1 (flagged)" % _folder(rec)
    return "lapsed - no entry of the last check (%s) holds its words; kept, never counted" % _folder(rec)


def history(root, view, event=None, printer=print):
    """`krokai decide --history [--event criteria|read|withdraw]` - every line in the order written, numbered: what it
    states, who stated it and typed it, when, its reason, and whether it holds now. Exit 1 while a line cannot be
    read."""
    events, rproblems = read(root)
    printer("krokai decide --history - every line of the decision register (%s)" % REGISTER.replace(os.sep, "/"))
    printer("Each line: %s. The reasons (why) are printed here only." % TOLD)
    if events is None:
        printer("no register yet - nothing to show.")
        return 0
    state, fproblems = fold(events)
    bad, untaken = dict(rproblems), dict(fproblems)
    last = _last_reading(root) if any(e["event"] == "read" for e in events) else None
    printer("")
    printer("History - every line in the order written; per category and criterion the last line not withdrawn holds:")
    for n, raw in _raw_lines(root):
        ev = state["by_line"].get(n)
        if event and (ev is None or ev["event"] != event) and n not in bad:
            continue
        if n in bad:
            printer("  line %d · 🔴 cannot be read: %s - «%s»" % (n, bad[n], raw[:100]))
        elif ev is None:
            printer("  line %d · the register's header" % n)
        elif ev["event"] == "withdraw":
            printer("  line %d · withdraw line %d · stated by %s (typed: %s) at %s · why: «%s»%s" % (
                n, ev["of"], ev["by"], ev["typed_by"], ev["at"], ev["why"],
                (" · not taken: %s" % untaken[n]) if n in untaken else ""))
        elif ev["event"] == "read":
            printer("  line %d · read r-%s · stated by %s (typed: %s) at %s · krokai %s%s%s · %s" % (
                n, ev["key"][:8], ev["by"], ev["typed_by"], ev["at"], ev["krokai"],
                (" · %d s after the check %s" % (ev["after_check_s"], ev.get("check") or "?"))
                if isinstance(ev.get("after_check_s"), int) else "",
                (" · why: «%s»" % ev["why"]) if ev.get("why") else "", _read_status(ev, state, last)))
        else:
            aft = ev.get("after") or {}
            printer("  line %d · %s · at %s · krokai %s%s%s · %s" % (
                n, _say(ev), ev["at"], ev["krokai"],
                (" · after its section was written: %s" % ", ".join("%s %d s" % (c, s) for c, s in sorted(aft.items())))
                if aft else "", (" · why: «%s»" % ev["why"]) if ev.get("why") else "", _status(ev, state, view)))
    cl = _clusters(list(state["by_line"].values()))
    if cl:
        printer("")
        printer("Who stated and typed them, by day (counted by krokai; no word here says what it means):")
        for ln in cl:
            printer(ln)
    if rproblems or fproblems:
        printer("")
        printer("🔴 %d line(s) krokai cannot read or take - repair the line from the person's own statement; never "
                "delete a line" % (len(rproblems) + len(fproblems)))
    return 1 if rproblems or fproblems else 0


def listing(root, view, printer=print):
    """`krokai decide` - what stands beside what the sections argue. Exit 1 while a line cannot be read, else 0."""
    state, problems, exists = load(root)
    printer("krokai decide - the decisions a person stated (%s)" % REGISTER.replace(os.sep, "/"))
    printer("Each line: %s." % TOLD)
    if not exists:
        printer("Nothing recorded yet. `krokai decide criteria <ids> [--not <ids>] --by <name> --typed-by <who>` records "
                "which criteria the letter argues (a dry run; --apply writes) - %s; `krokai decide read <entry ids> "
                "--by <name> --typed-by <who>` that a person read entries of READING-LIST.md part 2." % WHOSE)
    if view is None:
        printer("No readable petition workspace - nothing to compare with.")
        for (k, c), (ev, arg) in sorted(state["holders"].items()):
            printer("  %s %-22s %s" % (k, c, decision_bit({"line": ev["_line"], "argue": arg, "by": ev["by"],
                                                           "typed_by": ev["typed_by"], "on": ev.get("on")})))
    else:
        cmp = compare(state, view)
        printer("category %s (the petition workspace) - %d criteria argued by a section, %d with a recorded decision"
                % (view["category"], len(cmp["argued"]), len([c for c in cmp["argued"] if c in cmp["per"]])))
        quiet = []
        for c in view["known"]:
            argued = (view.get("argued") or {}).get(c)
            if c not in cmp["per"] and (not argued or c not in set(view.get("choosable") or ())):
                if not argued and c in set(view.get("choosable") or ()):
                    quiet.append(c)
                continue
            # K335b: «argued in» stood beside a section holding only its block - the view's «where» says it as
            # `petition status` does («declared in ... - no text yet»)
            where = (view.get("where") or {}).get(c)
            bits = [where or ("argued in %s" % ", ".join(argued) if argued else "candidate"),
                    decision_bit(cmp["per"][c]) if c in cmp["per"] else "no decision recorded"]
            printer("  %-22s %s" % (c, " · ".join(bits)))
        if quiet:
            printer("  argued nowhere, no decision recorded: %s" % ", ".join(quiet))
        for ln in gap_lines(cmp, argued_in=view.get("argued")):
            printer(ln)
    rd = state["reads"]
    rec, _p1, p2, why = _last_reading(root)
    if p2:
        n_read = sum(1 for k in p2 if k in rd)
        printer("reading list of the last check (%s): %d part-2 entr%s - %d recorded as read, %d with no read recorded"
                % (_folder(rec), len(p2), "y" if len(p2) == 1 else "ies", n_read, len(p2) - n_read))
    elif rd and why:
        printer("reading list: %s" % why)
    lapsed = sum(len(v) for k, v in rd.items() if k not in set(p2))
    if lapsed:
        printer("  %d read line(s) lapsed - no entry of the last check holds their words (`krokai decide --history` "
                "lists each)" % lapsed)
    for n, why in problems:
        printer("🔴 line %d cannot be read: %s" % (n, why))
    return 1 if problems else 0
