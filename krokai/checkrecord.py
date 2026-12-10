# -*- coding: utf-8 -*-
"""What stands behind `close`'s last line: the record of the last `krokai check` (K225, 2026-12-09).

`close` is the last command of a round, and its last line was a bare «ALL CLEAR» printed by eight mechanical checks
(queue, index, sidecars, gate, bank ledger, inventory, markers, placeholders) - none of which reads a quotation. An
outside audit (2026-12-08) ran a fresh matter with an invented quotation and an empty corpus: `check --strict` stopped
with exit 2, then `close` printed ALL CLEAR with exit 0. The users file what `close` waves through, and the last line a
command prints is the one an agent repeats.

`close` does not run `check` - that takes minutes on a real matter and writes reports, and `close` changes nothing. It
reads this record instead. Every `check` that reaches its verdicts, or stops before them, writes `.krokai/last_check.json`
(beside `markers.json`): when, with which krokai, the sha256 of every draft it read (hashed as it was read), the files
it could not read, and the tier A + B counts its summary printed. `close` hashes the filed documents (tier A) as they
stand now:

- a filed document holding a quotation, and no record, a record of a run that stopped, or a record that did not read
  that document's bytes: 🔴, gated - no check stands behind those words (a document with no quotation `check` would
  examine asks for none: a fresh matter's empty QUOTE-BANK.md is filed tier and must not hold the round red);
- every filed document read as it stands, and some quotations flagged or not checkable: 🟡, never gated - which
  verdicts block a filing is one decision for every surface (BACKLOG K226), not this line's;
- every filed document read as it stands, nothing flagged, nothing uncheckable: the only state `close` calls ALL CLEAR.

A document is matched by its BYTES, not its name: a version folder copied unchanged into the next round was checked.
The sources are not compared: the record names no corpus manifest yet (BACKLOG K197) - after a download, `check` again.

🔴 NO PROSE IN THE STATE: file names, hashes and counts only (the `markers.json` rule). The record lives in the matter.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import time

from . import __version__
from . import held

__all__ = ["STATE", "sha256_of", "write", "load", "judge"]

STATE = os.path.join(".krokai", "last_check.json")
SHOWN = 8               # files listed by name in `close`; the rest are counted


def sha256_of(path):
    h = hashlib.sha256()
    with io.open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rel(path, root):
    """Relative to the matter when it can be (a path across Windows drives cannot - E-1098)."""
    try:
        return os.path.relpath(path, root)
    except ValueError:
        return os.path.abspath(path)


def write(root, res=None, only=None, tiers="ABCD", report=None, stopped=None):
    """Write the record of this `check` run atomically. Returns None, or why it could not be written (never raises:
    a record that cannot be kept must not cost the user the check itself)."""
    rec = {"_doc": "krokai (K225): the last `krokai check` of this matter - when, the sha256 of every draft it read, "
                   "what it could not read, and its tier A + B counts. `krokai close` compares the filed documents "
                   "with it. File names, hashes and counts only; delete it and `close` asks for a check.",
           "version": 1, "krokai": __version__, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "only": only or None, "tiers": tiers}
    if stopped is not None:
        rec.update(state="stopped", why=stopped)
    else:
        from .verdicts import DANGEROUS, UNCHECKABLE
        shas = res.get("draft_sha256") or {}
        grid = res.get("grid") or {}
        rec.update(state="done",
                   read=[{"tier": t, "file": rel, "sha256": shas[rel]} for t, rel, _n in res.get("per_file") or []
                         if rel in shas],
                   unread=[{"tier": u["tier"], "file": u["file"], "kind": u["kind"]} for u in res.get("unread") or []],
                   counts={t: {"flagged": sum((grid.get(t) or {}).get(s, 0) for s in DANGEROUS),
                               "not_checkable": sum((grid.get(t) or {}).get(s, 0) for s in UNCHECKABLE)}
                           for t in ("A", "B")},
                   report=_rel(report, root) if report else None)
    p = os.path.join(root, STATE)
    tmp = p + ".tmp"
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True))
        held.replace(tmp, p, temp=True)
    except (OSError, held.FileHeld) as exc:
        return str(exc)
    return None


def load(root):
    """(record, problem): ({}, None) when there is none yet; ({}, "<why>") when it cannot be read."""
    p = os.path.join(root, STATE)
    if not os.path.exists(p):
        return {}, None
    try:
        with io.open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError) as exc:
        return {}, type(exc).__name__
    if not isinstance(rec, dict) or rec.get("state") not in ("done", "stopped"):
        return {}, "not a record of a check"
    return rec, None


def _at(rec):
    return (rec.get("at") or "?").replace("T", " ").replace("Z", " UTC")


def judge(cfg, printer=print):
    """Print `close`'s [9]. Returns (passes, clean): `passes` False gates `close` (no check stands behind a filed
    document as it is now); `clean` True only when the last check read every filed document as it stands and left
    nothing flagged or uncheckable in tier A - the one state the last line may call ALL CLEAR."""
    from .drafts import iter_drafts, read_draft as _read_draft   # K194: `check`'s own walk and reader, not `.run`
    from .extract import extract_quotes

    def quoting(p):
        """Does this filed document hold a quotation `check` would examine? One it cannot read cannot be shown to
        hold none ([7] names it)."""
        body, why = _read_draft(p, cfg.cache)
        if why is not None:
            return True
        return bool(extract_quotes(body, cfg["min_quote_length"], cfg["drop_cyrillic_quotes"]))

    rec, problem = load(cfg.root)
    read = {e.get("sha256") for e in rec.get("read") or []} if rec.get("state") == "done" else set()
    behind = []                     # filed documents with quotations whose bytes the last check did not read
    for tier, p in iter_drafts(cfg):
        if tier != "A":
            continue
        try:
            sha = sha256_of(p)
        except OSError:
            sha = None
        if (sha is None or sha not in read) and quoting(p):      # matched by BYTES: only these are read again
            behind.append(_rel(p, cfg.root).replace(os.sep, "/"))
    head = "\n[9] quotations checked - the last `krokai check` against the filed documents (tier A)"
    if not behind and rec.get("state") != "done":
        printer(head + ": no filed document holds a quotation yet  OK")
        return True, True
    if problem:
        printer(head + ": its record could not be read (%s)  🔴" % problem)
        printer("      Nothing tells this line that the quotations were checked: run `krokai check`.")
        return False, False
    if not rec:
        printer(head + ": no record of a check in this matter  🔴")
        printer("      Nothing tells this line that the quotations of %d filed document(s) were checked (a check by"
                % len(behind))
        printer("      an older krokai keeps no record): run `krokai check` - its verdicts are what this line stands on.")
        return False, False
    if rec["state"] == "stopped":
        printer(head + ": the last run (%s) stopped before reading a quotation  🔴" % _at(rec))
        printer("      Why: %s" % (rec.get("why") or "?"))
        printer("      Its quotations were never compared with a source: repair that and run `krokai check` again.")
        return False, False
    if behind:
        scope = []
        if rec.get("only"):
            scope.append("--only %s" % rec["only"])
        if (rec.get("tiers") or "ABCD") != "ABCD":
            scope.append("--tiers %s" % rec["tiers"])
        printer(head + ": %d filed document(s) with quotations not read by it as they stand now  🔴" % len(behind))
        printer("      The last run (%s%s) read them otherwise or not at all - changed, added or left out since:"
                % (_at(rec), ", " + " ".join(scope) if scope else ""))
        for f in behind[:SHOWN]:
            printer("      • %s" % f)
        if len(behind) > SHOWN:
            printer("      ... and %d more" % (len(behind) - SHOWN))
        printer("      Run `krokai check`: no verdict stands behind their quotations as they read now.")
        return False, False
    c = (rec.get("counts") or {}).get("A") or {}
    flagged, unknown = int(c.get("flagged") or 0), int(c.get("not_checkable") or 0)
    where = rec.get("report")
    if flagged or unknown:
        printer(head + ": read every one as it stands (%s), and left %d quotation(s) for a human, %d not checkable  🟡"
                % (_at(rec), flagged, unknown))
        printer("      Not gated here - its report decides what to fix%s." % ((": " + where) if where else ""))
        return True, False
    printer(head + ": read every one as it stands (%s), nothing flagged, nothing uncheckable  OK" % _at(rec))
    return True, True
