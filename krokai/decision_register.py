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
category), argued {id: [section files]}, written {id: the newest section file's mtime}}."""
from __future__ import annotations

import datetime
import io
import json
import os
import re
import time

from . import __version__

REGISTER = os.path.join(".krokai", "decisions.jsonl")
HEADER = {"_doc": "krokai decision register (K405d): one line per decision a person stated - appended, never rewritten; "
                  "per category and criterion the last line not withdrawn holds, and the earlier ones stay as its "
                  "history. Read it with `krokai decide`; write it with `krokai decide criteria` and `krokai decide "
                  "--withdraw`. krokai was told: it verifies no one, and no exit code of check, close or next reads it.",
          "version": 1}
EVENTS = ("criteria", "withdraw")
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
    event}, "by_line": {line: event}} - per (category, id) the last criteria line not withdrawn; (line, reason) for a
    withdrawal that names no earlier criteria line, or one withdrawn already."""
    by_line = {ev["_line"]: ev for ev in events or ()}
    withdrawn, problems = {}, []
    for ev in events or ():
        if ev["event"] != "withdraw":
            continue
        t = by_line.get(ev["of"])
        if t is None or t["event"] != "criteria" or ev["of"] >= ev["_line"]:
            problems.append((ev["_line"], "withdraw: line %d is no criteria line before it" % ev["of"]))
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
    return {"holders": holders, "withdrawn": withdrawn, "by_line": by_line}, problems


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
        if ev["category"] == cat:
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
    """REPORT.md's «Decision register», the part krokai was TOLD (D14) - [] when there is nothing to say."""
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


# --------------------------------------------------------------------------------------------------------- commands
def _who(a, printer):
    """2 after naming what is wrong with --by / --typed-by, else 0."""
    by = (getattr(a, "by", None) or "").strip()
    if not by or not re.search(r"[^\W\d_]", by):
        printer("🔴 --by is required: the name or initials of the person who decided - krokai keeps it as stated")
        return 2
    if role_word(by):
        printer("🔴 --by «%s» is a role, not a name: write the name or initials of the person who decided (an agent "
                "writes its own name - krokai keeps what it was told, and a role reads as a record of no one)" % by)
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


def withdraw(root, view, a, printer=print):
    """`krokai decide --withdraw <line> --why <20+> --by <name> --typed-by <who> [--apply]` - a standing criteria line
    counts nowhere after it; the line before it holds again. 0 written / shown, 1 beside an unreadable line, 2 usage,
    3 refused (withdrawn already, or it holds nothing now)."""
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
    if ev is None or ev["event"] != "criteria":
        printer("🔴 line %d is no criteria line of %s (`krokai decide --history` numbers them); nothing written"
                % (n, REGISTER.replace(os.sep, "/")))
        return 2
    if n in state["withdrawn"]:
        printer("🔴 line %d was withdrawn by line %d already; nothing written" % (n, state["withdrawn"][n]["_line"]))
        return 3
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


def history(root, view, event=None, printer=print):
    """`krokai decide --history [--event criteria|withdraw]` - every line in the order written, numbered: what it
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
                "which criteria the letter argues (a dry run; --apply writes) - %s." % WHOSE)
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
            bits = ["argued in %s" % ", ".join(argued) if argued else "candidate",
                    decision_bit(cmp["per"][c]) if c in cmp["per"] else "no decision recorded"]
            printer("  %-22s %s" % (c, " · ".join(bits)))
        if quiet:
            printer("  argued nowhere, no decision recorded: %s" % ", ".join(quiet))
        for ln in gap_lines(cmp, argued_in=view.get("argued")):
            printer(ln)
    for n, why in problems:
        printer("🔴 line %d cannot be read: %s" % (n, why))
    return 1 if problems else 0
