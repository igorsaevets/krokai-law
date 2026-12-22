# -*- coding: utf-8 -*-
"""K405c (design K405b D10, D13, D14): a quotation an earlier `check` counted - to fix or not checked - that is no
longer among this check's quotations while its words still stand in a document of tiers A+B. SEEN by comparing two
checks; never told, never a verdict, never an exit code.

🔴 Why (K405 part 1, measured on main 3265aad - private record K405 part 1, case C3): one law quotation with a word
changed made `check --filing` exit 1, «1 to fix»; with the quotation marks around it dropped - the words, the wrong one
included, left standing as the drafter's own prose - the same command exited 0, «0 to fix», and no output of any
command named the quotation that was red the run before. A field study of real agents filing with krokai (2026-12-10..
13) saw an agent override a correct «not a pass» and the filing ship. Nine of nine architecture reviews (K405b) said
krokai must SEE this route rather than be told about it; seven of nine, that it stays advisory until real documents
show how often honest edits would set it off.

HOW. `check` reads the previous run's result.json (`.krokai/last_check.json` «result»; after a run that stopped,
«result_before») BEFORE it writes its own record. A candidate is a row that run counted «to_fix» or «not_checked» under
the filing profile (each row's `decides`; a result.json from before K400 has none - then every flagged verdict), with a
place in tiers A+B, and every item that run carried itself. A candidate is VANISHED when no row of this check in tiers
A+B quotes its words (letters and digits - the test `reading` finds a quotation's places with) and the words stand in a
draft of tiers A+B as `check` read it (krokai's own bank, queue and register left out). It is carried in result.json
and tested again by every later check until a row quotes the words again or they are gone. A run on part of the matter
(--only, --tiers), or one that could not read a document where a candidate stood, carries that candidate untested
(«pending»).

The filing profile's red, not the reading list's part 1: under filing an evidence quotation its own exhibit holds
passes, while against the law corpus it stays flagged and part 1 lists it - turning such a quotation into prose is not
a red that vanished.

NEVER: the exit code of `check` (either profile), `close` or `next` - `close` [9] withholds «ALL CLEAR» while the last
check named one (a line, never a gate); a judgement of the sentence; a way to make anything read green - no record,
flag or command clears an item, only the words do (quoted again, corrected or taken out).

LIMITS, said plainly: the words must stand as they were (letters and digits) - a sentence edited as well as unquoted is
not seen; words that left tiers A+B are not followed into tier C (K405c measured why - private record K405c).
"""
from __future__ import annotations

import io
import json
import os

from .extract import _alnum_projection, _occurrences
from .verdicts import CLEAN

__all__ = ["RED", "HEAD", "HOW", "previous", "seen", "empty", "count", "rel_of", "console_lines", "report_md"]

RED = ("to_fix", "not_checked")
HEAD = "Decision register"      # REPORT.md's section, right after «Decision» (design D14)
SHOWN = 3                       # items the console names, at its head and its end; REPORT.md and result.json hold all
PLACES = 5                      # places kept per item; «places» counts them all
WORDS = 80                      # characters of the words the console shows
ITEM = ("quote", "flagged_in", "verdict", "counted", "reason", "cites", "first_seen", "files")
HOW = {"marks": "not in quotation marks",
       "floor": "in quotation marks under this check's quotation floor (casefile.json «min_quote_length»)",
       "cyrillic": "quoted inside text this check leaves out as Cyrillic (casefile.json «drop_cyrillic_quotes»)"}
COUNTED = {"to_fix": "to fix", "not_checked": "not checked"}


def _alnum(s):
    """Letters and digits, lowercased - `extract._occurrences`' own projection of a quotation."""
    return "".join(ch.lower()[:1] for ch in (s if isinstance(s, str) else "") if ch.isalnum())


def _ab(tier):
    return str(tier or "")[:1] in ("A", "B")


def _posix(p):
    return p.replace("\\", "/") if isinstance(p, str) else p


def rel_of(path, root):
    """`path` relative to the matter with «/» (absolute across Windows drives - E-1098)."""
    try:
        return os.path.relpath(path, root).replace(os.sep, "/")
    except ValueError:
        return os.path.abspath(path).replace(os.sep, "/")


def empty(problem=None, path=None):
    return {"compared_with": path, "problem": problem, "vanished": [], "pending": []}


def count(reg):
    s = (reg or {}).get("seen") if isinstance(reg, dict) else None
    return len([x for x in (s or {}).get("vanished") or () if isinstance(x, dict)]) if isinstance(s, dict) else 0


def previous(root):
    """The last check's result.json, read by `check` BEFORE it writes its own record (`checkrecord.write`):
    {path, check, data, problem}. Nothing to compare (a first check) is no problem; a record or a result.json that
    cannot be read is one - a line says so and the run goes on."""
    from .checkrecord import load
    rec, bad = load(root)
    if bad:
        return {"path": None, "check": None, "data": None,
                "problem": "the record of the last check (.krokai/last_check.json) could not be read (%s)" % bad}
    rel = rec.get("result") or rec.get("result_before")
    if not isinstance(rel, str) or not rel:
        return {"path": None, "check": None, "data": None, "problem": None}
    rel = _posix(rel)
    chk = os.path.dirname(rel) or None
    try:
        with io.open(os.path.join(root, rel), encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("not a JSON object")
    except (OSError, ValueError) as exc:
        return {"path": rel, "check": chk, "data": None,
                "problem": "the last check's result.json (%s) could not be read (%s)" % (rel, type(exc).__name__)}
    return {"path": rel, "check": chk, "data": data, "problem": None}


def _pool(prev):
    """The candidates: what the last check carried (its «vanished» and «pending», each as it was first flagged), then
    every row it counted red under filing with a place in tiers A+B - one per wording."""
    data = prev.get("data") or {}
    pool, keys = [], set()
    reg = data.get("decision_register") if isinstance(data.get("decision_register"), dict) else {}
    carried = reg.get("seen") if isinstance(reg.get("seen"), dict) else {}
    for kind in ("vanished", "pending"):
        for it in carried.get(kind) or ():
            k = _alnum(it.get("quote")) if isinstance(it, dict) else ""
            if k and k not in keys:
                keys.add(k)
                pool.append({f: it.get(f) for f in ITEM if f in it})
    for r in data.get("rows") or ():
        if not isinstance(r, dict) or not isinstance(r.get("quote"), str):
            continue
        files = sorted({_posix(s.get("file")) for s in r.get("sites") or ()
                        if isinstance(s, dict) and _ab(s.get("tier")) and isinstance(s.get("file"), str)})
        dd = r.get("decides") if isinstance(r.get("decides"), dict) else None
        f = dd.get("filing") if dd is not None and isinstance(dd.get("filing"), dict) else None
        if not files:
            continue
        if f is not None:
            if f.get("counts") not in RED:
                continue
        elif dd is not None or r.get("verdict") in CLEAN:
            continue
        k = _alnum(r["quote"])
        if not k or k in keys:
            continue
        keys.add(k)
        pool.append({"quote": r["quote"], "flagged_in": prev.get("check"), "verdict": r.get("verdict"),
                     "counted": f.get("counts") if f else None, "reason": f.get("reason") if f else None,
                     "cites": [c for c in r.get("cites") or () if isinstance(c, str)][:4], "files": files})
    return pool


def seen(prev, res, this_check=None, partial=False):
    """{compared_with, problem, vanished, pending} for result.json's «decision_register» «seen» (design D13)."""
    out = empty(prev.get("problem"), prev.get("path"))
    pool = _pool(prev)
    if not pool:
        return out
    own = {_posix(f) for f in res.get("own_files") or ()}
    every = [(str(d[0])[:1], _posix(d[1]), d[2]) for d in res.get("docs") or () if len(d) > 2]
    read = {rel for _t, rel, _b in every}
    docs = [(t, rel, body) for t, rel, body in every if t in ("A", "B") and rel not in own]
    unread = {_posix(u.get("file")) for u in res.get("unread") or ()
              if isinstance(u, dict) and u.get("kind") != "format"}
    quoted = [_alnum(r.get("quote")) for r in res.get("rows") or ()
              if isinstance(r, dict) and any(isinstance(s, dict) and _ab(s.get("tier")) for s in r.get("sites") or ())]
    left = {}                                       # file -> quoted text this check did not examine, and why
    for ne in res.get("not_examined") or ():
        if not isinstance(ne, dict):
            continue
        lst = left.setdefault(_posix(ne.get("file")), [])
        lst += [(_alnum(s.get("text") if isinstance(s, dict) else s), "floor") for s in ne.get("short") or ()]
        lst += [(_alnum(s.get("text") if isinstance(s, dict) else s), "cyrillic") for s in ne.get("cyrillic") or ()]
    proj = {}
    for it in pool:
        files = [f for f in it.get("files") or () if isinstance(f, str)]
        if any(f in unread for f in files) or (partial and any(f not in read for f in files)):
            out["pending"].append(dict(it))
            continue
        k = _alnum(it.get("quote"))
        if not k or any(k in q for q in quoted):
            continue                                # quoted again in tiers A+B: that row speaks for itself
        stands = []
        for t, rel, body in docs:
            if rel not in proj:
                proj[rel] = _alnum_projection(body)
            for a, _b in _occurrences(proj[rel], it["quote"]):
                how = next((h for s, h in left.get(rel, ()) if s and k in s), "marks")
                stands.append({"tier": t, "file": rel, "line": body.count("\n", 0, a) + 1, "how": how})
        if stands:
            out["vanished"].append(dict(it, first_seen=it.get("first_seen") or this_check, stands_in=stands[:PLACES],
                                        places=len(stands), files=sorted({s["file"] for s in stands})))
    return out


def _short(q):
    q = " ".join((q or "").split())
    return q if len(q) <= WORDS else q[:WORDS].rsplit(" ", 1)[0] + " …"


def _name(check):
    return os.path.basename(_posix(check or "").rstrip("/")) or "an earlier check"


def _was(it):
    v = str(it.get("verdict") or "?").replace("_", " ")
    c = COUNTED.get(it.get("counted"))
    return v + (", %s: %s" % (c, it["reason"]) if c and it.get("reason") else ", %s" % c if c else "")


def _place(x):
    return "%s line %s" % (x.get("file"), x.get("line"))


def item_line(it):
    xs = [x for x in it.get("stands_in") or () if isinstance(x, dict)] or [{}]
    more = int(it.get("places") or 0) - 1
    return ("🟡 flagged in %s (%s), no longer a quotation of this check - its words still stand in %s%s, %s: «%s»"
            % (_name(it.get("flagged_in")), _was(it), _place(xs[0]),
               " and %d more place(s)" % more if more > 0 else "", HOW.get(xs[0].get("how"), HOW["marks"]),
               _short(it.get("quote"))))


def console_lines(reg):
    """`check`'s lines, right after the decision (`run.decision_block`: at the head and again at the end) - inside the
    first ~2 000 characters, the part of a long output every agent harness shows (E-1574)."""
    s = (reg or {}).get("seen") if isinstance(reg, dict) else None
    if not isinstance(s, dict):
        return []
    v = [x for x in s.get("vanished") or () if isinstance(x, dict)]
    out = []
    if s.get("problem"):
        out.append("🟡 quotations an earlier check flagged were not looked for - %s" % s["problem"])
    out += [item_line(x) for x in v[:SHOWN]]
    if len(v) > SHOWN:
        out.append("   ... and %d more - REPORT.md «%s» lists each" % (len(v) - SHOWN, HEAD))
    if v:
        out.append("   krokai does not judge %s - a person reads it beside its source, then quotes the words again, "
                   "corrects them or takes them out (never in the exit code; REPORT.md «%s»)"
                   % ("the sentence" if len(v) == 1 else "these sentences", HEAD))
    pend = [x for x in s.get("pending") or () if isinstance(x, dict)]
    if pend:
        out.append("   %d quotation(s) an earlier check flagged not looked for: this run did not read where they stood "
                   "(--only / --tiers, or a document it could not read) - the next full check compares them" % len(pend))
    return out


def report_md(reg):
    """REPORT.md's «Decision register» (design D14, the part krokai SAW), right after «Decision»; [] when there is
    nothing to say - a matter with no earlier red reads as before."""
    s = (reg or {}).get("seen") if isinstance(reg, dict) else None
    if not isinstance(s, dict):
        return []
    v = [x for x in s.get("vanished") or () if isinstance(x, dict)]
    pend = [x for x in s.get("pending") or () if isinstance(x, dict)]
    if not (v or pend or s.get("problem")):
        return []
    md = ["## %s" % HEAD, "",
          "What krokai saw comparing this check with the one before it%s. No line here changes the decision or the "
          "exit code above." % (" (`%s`)" % s["compared_with"] if s.get("compared_with") else ""), ""]
    if s.get("problem"):
        md += ["🟡 Not compared: %s - a quotation an earlier check flagged is not looked for in this run." % s["problem"],
               ""]
    if v:
        md += ["### Flagged before, no longer a quotation - the words still stand (%d)" % len(v), "",
               "An earlier check counted each of these quotations under the filing profile (to fix or not checked). "
               "This check finds no quotation of its words in tiers A+B, and the words still stand in a document "
               "there. krokai does not judge the sentence: a person reads it beside its source - quote the words "
               "again (the next check compares them), correct them, or take them out. Every later check lists it until "
               "then; no record, flag or command clears it.", ""]
        for j, x in enumerate(v, 1):
            md += ["%d. Flagged in `%s` - %s%s; first seen here by `%s`" % (
                j, x.get("flagged_in"), _was(x), "; cited: " + "; ".join(x["cites"]) if x.get("cites") else "",
                x.get("first_seen")), "", "   > %s" % " ".join(str(x.get("quote") or "").split()), ""]
            md += ["   * still stands in `%s` line %s - %s" % (y.get("file"), y.get("line"), HOW.get(y.get("how"),
                                                                                                    HOW["marks"]))
                   for y in x.get("stands_in") or () if isinstance(y, dict)]
            if int(x.get("places") or 0) > len(x.get("stands_in") or ()):
                md.append("   * ... %d place(s) in all" % int(x["places"]))
            md.append("")
    if pend:
        md += ["### Not looked for in this run (%d)" % len(pend), "",
               "This run did not read where these stood (`--only` / `--tiers`, or a document it could not read); they "
               "are carried to the next check as they were.", ""]
        md += ["* flagged in `%s` - %s: «%s»" % (x.get("flagged_in"), _was(x), _short(x.get("quote"))) for x in pend]
        md.append("")
    return md
