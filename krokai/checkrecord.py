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
- every filed document read as it stands, and some quotations flagged or not checkable: 🟡, never gated under the
  default profile - which verdicts block a filing is ONE decision (`krokai/decision.py`, K226b), and the record keeps
  both profiles' counts;
- every filed document read as it stands, nothing flagged, nothing uncheckable: the only state `close` calls ALL CLEAR.

K226b: under the FILING profile (`close --filing`, casefile.json «decision_profile», or a last check run with
`--filing`) [9] reads the filing decision the check recorded and gates on it: something to fix, not checked or not
read -> 🔴; nothing -> OK (an evidence quotation its own exhibit holds clean passes there). A record with no decision
(a check by an older krokai) is no filing decision: 🔴, check again.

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

__all__ = ["STATE", "sha256_of", "write", "load", "judge", "last_line"]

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
    from .decision import build
    # K226b (version 2): the build beside the version - a clone of unreleased code said the release before it - and
    # the decision of both profiles, which `close` [9] reads under the profile it gates with.
    rec = {"_doc": "krokai (K225, K226b): the last `krokai check` of this matter - when, by which build, the sha256 of "
                   "every draft it read, what it could not read, its tier A + B counts and its decision under both "
                   "profiles. `krokai close` compares the filed documents with it. File names, hashes and counts "
                   "only; delete it and `close` asks for a check.",
           "version": 2, "krokai": __version__, "build": build(),
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "only": only or None, "tiers": tiers}
    if stopped is not None:
        rec.update(state="stopped", why=stopped)
    else:
        from .verdicts import DANGEROUS, UNCHECKABLE
        shas = res.get("draft_sha256") or {}
        grid = res.get("grid") or {}
        dec = res.get("decision")
        if isinstance(dec, dict):
            rec["decision"] = {k: dec.get(k) for k in ("profile", "compat", "filing", "strict_address")}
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


def judge(cfg, printer=print, filing=False, info=None):
    """Print `close`'s [9]. Returns (passes, clean): `passes` False gates `close` (no check stands behind a filed
    document as it is now, or - under the filing profile - the check's filing decision holds something); `clean` True
    only when the last check read every filed document as it stands and left nothing flagged or uncheckable in tier A
    (under filing: nothing its filing decision holds) - the one state the last line may call ALL CLEAR.
    K332: `info`, a dict when given, receives the profile [9] judged under and what the clean result covers (the
    record's `filed` counts) - `last_line` words the scope from it, never from a count of its own."""
    from .decision import profile_of
    info = {} if info is None else info
    cfg_profile, _bad = profile_of(cfg)
    info.update(profile="filing" if filing or cfg_profile == "filing" else "compat", quotations=0, documents=0)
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
    if not rec and not problem and info["profile"] == "filing":
        # 🔴 K332: under filing nothing checked is never a pass - a fresh matter closed «ALL CLEAR» under --filing.
        printer(head + ": no record of a check in this matter  🔴")
        printer("      The filing profile reads the filing decision a `krokai check` records, and none is recorded: run "
                "`krokai check --filing`.")
        return False, False
    if not behind and rec.get("state") != "done" and info["profile"] != "filing":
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
    dec = rec.get("decision") if isinstance(rec.get("decision"), dict) else {}
    fd = dec.get("filing") if isinstance(dec.get("filing"), dict) else None
    from .decision import profile_of
    cfg_profile, bad_profile = profile_of(cfg)
    if bad_profile:
        printer(head + ": %s  🔴" % bad_profile.replace("; nothing was checked", ""))
        printer("      Name a profile krokai knows, then run `krokai check`.")
        return False, False
    why = ("--filing" if filing else "casefile.json «decision_profile»" if cfg_profile == "filing"
           else "the last check ran under it" if dec.get("profile") == "filing" else None)
    cov = (fd or dec.get("compat") or {}).get("filed") if isinstance(fd or dec.get("compat"), dict) else None
    info.update(profile="filing" if why else "compat", quotations=(cov or {}).get("quotations"),
                facts=(cov or {}).get("facts"), documents=(cov or {}).get("documents"))
    sa = dec.get("strict_address") if isinstance(dec.get("strict_address"), dict) else {}
    if sa.get("asked") and int(sa.get("missing") or 0):
        # 🔴 K332 (Codex F13): the check was asked `--strict-address` and exited 5 on it - the record says so now, and
        # `close` never reads that run as clear. Gated where the filing profile gates; named (🟡) under the default.
        printer(head + ": the last check (%s) was asked --strict-address and found %d filed-tier quotation(s) with "
                       "no checkable address (exit 5)  %s" % (_at(rec), int(sa["missing"]), "🔴" if why else "🟡"))
        printer("      Put the citation beside each quotation it names (its report lists them), then run `krokai "
                "check` again.")
        return (False, False) if why else (True, False)
    if why:
        # K226b: under the filing profile the check's own filing decision gates - one decision for every surface.
        if fd is None:
            printer(head + ": the last check (%s) recorded no filing decision - a check by an older krokai  🔴"
                    % _at(rec))
            printer("      Profile filing (%s) reads what the check decided: run `krokai check`." % why)
            return False, False
        n_fix, n_not, n_unread = (int(fd.get(k) or 0) for k in ("to_fix", "not_checked", "unread"))
        from .decision import passed_words
        n_pass = int(fd.get("passed") or 0)
        passed = "; " + passed_words(n_pass) if n_pass else ""
        if n_fix or n_not or n_unread:
            printer(head + ": read every one as it stands (%s); profile filing (%s): %d to fix, %d not checked, %d "
                    "document(s) not read  🔴" % (_at(rec), why, n_fix, n_not, n_unread))
            printer("      Gated under the filing profile - its report's «Decision» says which%s%s."
                    % ((": " + where) if where else "", passed))
            return False, False
        printer(head + ": read every one as it stands (%s); profile filing (%s): nothing to fix, nothing "
                       "unchecked%s  OK" % (_at(rec), why, passed))
        return True, True
    if flagged or unknown:
        printer(head + ": read every one as it stands (%s), and left %d quotation(s) for a human, %d not checkable  🟡"
                % (_at(rec), flagged, unknown))
        printer("      Not gated here - its report decides what to fix%s." % ((": " + where) if where else ""))
        _filing_line(fd, printer)
        return True, False
    printer(head + ": read every one as it stands (%s), nothing flagged, nothing uncheckable  OK" % _at(rec))
    _filing_line(fd, printer)
    return True, True


NOT_CHECKED = ("Not checked: the argument, statements without quotation marks, the forms and the package - that is a "
               "lawyer's review.")


def last_line(ok, clean, info):
    """K332 + K241: `close`'s last line - the one a non-lawyer reads and an agent repeats. «ALL CLEAR» was printed bare
    and read as «ready to file» (K230b panel); K331 measured it on rounds where nothing had been checked. It now says
    what the clean result covers - the quotations of the filed documents, counted from the record - and what krokai
    does not check; with no filed quotation behind it there is no ALL CLEAR (the default profile still exits 0 there,
    its codes unchanged; the filing profile has gated already)."""
    if not ok:
        return "🔴 there are things to decide - see above"
    if not clean:
        return "🟡 nothing above is gated, but the quotations are not all clear - see [9]"
    q, d, f = info.get("quotations"), info.get("documents"), int(info.get("facts") or 0)
    if q == 0 and not f:
        return ("🟡 nothing above is gated, and no quotation of a filed document was checked - nothing here is a verdict "
                "on a filing (`krokai close --filing` refuses one)")
    what = ("%d quotation(s)%s in %d filed document(s)" % (q, " and %d banked fact(s)" % f if f else "", d or 0)
            if q is not None else "the quotations of the filed documents")
    if info.get("profile") == "filing":
        return ("ALL CLEAR for krokai's checks (filing profile): %s hold against the sources on disk and the exhibits "
                "they cite. %s" % (what, NOT_CHECKED))
    return ("ALL CLEAR for krokai's checks (default profile): %s hold against the sources on disk. %s "
            "`krokai close --filing` also asks each evidence quotation of its own exhibit." % (what, NOT_CHECKED))


def _filing_line(fd, printer):
    """Under the default profile: what the check's filing decision holds, and the flag that gates on it."""
    if fd and (fd.get("to_fix") or fd.get("not_checked") or fd.get("unread")):
        printer("      Under the filing profile the check decided %d to fix, %d not checked, %d document(s) not read - "
                "`krokai close --filing` gates on it." % (int(fd.get("to_fix") or 0), int(fd.get("not_checked") or 0),
                                                         int(fd.get("unread") or 0)))
