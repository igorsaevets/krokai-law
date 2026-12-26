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

🔴 K388 + K333 (2026-12-16): THE RECORD BINDS ITS INPUTS. K225 bound the drafts' bytes only, and five changes made after
a passing check still closed «ALL CLEAR» under --filing (K331 measured one, Codex's second pass of 2026-12-11 four more):
an exhibit rewritten without the quoted words, the matching words removed from a law file, a research note copied
byte for byte into the filed folder (its bytes were «read» - as tier C), «AAO» changed to «BIA» in a filed document
with no quotation, the quotation floor lowered from 200 to 30. Now:
- a filed document is matched by its bytes READ AS TIER A, and a filed document the check read under other bytes is
  behind whether or not it holds a quotation (an I&N citation or a placeholder counts under filing without one);
- `inputs_of` is taken when `check` starts (a file changed while it ran counts as changed after it): the krokai
  version, a digest of the settings (casefile.json as loaded, defaults merged), the evidence record's digest, and the
  size and modification time of every file under the source folders and the exhibits folders (`evidence.list_files`'s
  rules) - K374's quick mode, nothing hashed: one `stat` per file at `close`. A difference -> 🔴 «run `krokai check`»
  under both profiles (as a changed draft always was); a record that binds no inputs (an older krokai) is one too;
- under filing a check run with --only or --tiers narrower than ABCD decided for part of the matter -> 🔴.
A touched modification time with the same bytes (a sync tool) asks for one check more - the safe direction.

🔴 K445 (2026-12-26): WHAT THE RECORD DID NOT BIND READ AS CURRENT. An audit (K439x6, codex's leads F-18 .. F-20) and
its reproduction on a matter whose round closed ALL CLEAR measured, after a clean check: the fact bank deleted or one
figure in it edited, a new filed document «... $333 million [F-999].» with no quotation, a .pdf added to the filed
folder, a guide (tier B) with an invented quotation, the only filed draft deleted - and `close` read «read every one as
it stands ... ALL CLEAR» under both profiles while a fresh check read 1, 1, 1, 3, 1 and 4; a record whose filing
decision was hand-set to {} read ALL CLEAR too, and a FRESH check with a red fact reference read «ALL CLEAR ... banked
fact(s) hold» under the default profile. Now:
- the fact bank is an input (its sha256, None when there is none) - 🔴 under both profiles, as every input;
- under the filing profile the record binds the files of tiers A and B that `check` reads or names (`drafts.WALK_EXT`
  and `OTHER_DOC_EXT`, size and time) - one added, gone or changed is 🔴: a filing decision covers the files as they are
  (the default profile keeps the bytes rule above - a renamed or copied draft was checked);
- under both: a filed document the check read whose bytes no filed document holds now is gone, and a new filed
  document holding a fact reference ([F-001]) is behind like one holding a quotation;
- a record whose decision is not a code and its counts as krokai writes them is damaged - 🔴, never «nothing to fix»;
- the default profile names a tier-A fact reference the check read red (🟡, never gated) and withholds ALL CLEAR.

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

__all__ = ["STATE", "sha256_of", "inputs_of", "write", "load", "judge", "last_line"]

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


def _stats(dirs, root, files=None):
    """{path relative to the matter, «/»: [size, mtime_ns]} of every file under `dirs` (dot files and folders left out)
    - or of `files` when given. A file that cannot be stat'ed is [None, None]."""
    out = {}
    if files is None:
        files = []
        for d in dirs:
            if not os.path.isdir(d):
                continue
            for dp, dns, fns in os.walk(d):
                dns[:] = sorted(x for x in dns if not x.startswith("."))
                files += [os.path.join(dp, fn) for fn in sorted(fns) if not fn.startswith(".")]
    for p in files:
        try:
            st = os.stat(p)
            val = [st.st_size, st.st_mtime_ns]
        except OSError:
            val = [None, None]
        out[_rel(p, root).replace(os.sep, "/")] = val
    return out


def _inventory(cfg, fbank=None):
    """🔴 K445: {"A": {path: [size, mtime_ns]}, "B": {...}} - every file of tiers A and B that `check` reads or names
    (`drafts.WALK_EXT` + `OTHER_DOC_EXT`, the walk `iter_drafts` and `scan_matter` take), the fact bank left out (an
    input of its own). A filed .pdf counts: the filing decision counts one with no text twin beside it as not read."""
    from .drafts import WALK_EXT, OTHER_DOC_EXT
    from .walker import walk
    me = os.path.normcase(os.path.abspath(fbank)) if fbank else None
    out = {"A": [], "B": []}
    for tier, _l, root in cfg.draft_tiers:
        if tier in out:
            out[tier] += [p for p in walk([root], WALK_EXT + OTHER_DOC_EXT, set(cfg["skip_dirs"]))
                          if os.path.normcase(os.path.abspath(p)) != me]
    return {t: _stats((), cfg.root, files=files) for t, files in out.items()}


def _facts_red_a(res):
    """K445 (D6): the tier-A fact references a check read red (`facts.RED`), krokai's own files left out - the ones the
    last line's «banked fact(s)» count (`decision._filed`)."""
    from .facts import RED
    own = {os.path.normcase(f) for f in res.get("own_files") or ()}
    refs = res.get("facts")
    refs = refs.get("refs") if isinstance(refs, dict) else refs
    return sum(1 for f in refs or () if isinstance(f, dict) and (f.get("tier") or "")[:1] == "A"
               and os.path.normcase(f.get("file") or "") not in own and f.get("verdict") in RED)


def _count(d, k):
    """An integer count krokai wrote, or None - a bool, a negative, a missing or another kind of value is no count."""
    v = d.get(k) if isinstance(d, dict) else None
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else None


def _decision_ok(fd):
    """🔴 K445 (D5): a filing decision is a code and its counts as `decision.decide` writes them, the code the order's
    (1 to fix, 3 not read, 4 not checked) - a record hand-set to {} read «nothing to fix» and closed ALL CLEAR."""
    from .decision import _code
    n = [_count(fd, k) for k in ("code", "to_fix", "not_checked", "unread")]
    return None not in n and n[0] == _code(n[1], n[3], n[2])


def inputs_of(cfg):
    """🔴 K388 + K333: what a check's verdicts rest on besides the drafts (the module docstring says why each). Never
    raises: a failure is recorded as {"error": ...} and `close` reads it as unbound."""
    try:
        from . import evidence
        skip = set(cfg.get("skip_dirs") or ())
        src = [d for d in cfg.source_dirs]
        sources = {k: v for k, v in _stats(src, cfg.root).items()
                   if not any(part in skip for part in k.split("/")[:-1])}
        ex = evidence.list_files([cfg.abs(d) for d in cfg["exhibits"]], tuple(skip))
        man = os.path.join(cfg.root, evidence.MANIFEST)
        from .config import check_values
        fbank = cfg.abs(cfg.get("fact_bank")) if cfg.get("fact_bank") else None
        return {"krokai": __version__,
                # 🔴 K445: the fact bank the fact references are held to (None: the matter has none), and the files of
                # tiers A and B as files - the module docstring says why each
                "fact_bank": sha256_of(fbank) if fbank and os.path.isfile(fbank) else None,
                "drafts": _inventory(cfg, fbank),
                "settings": hashlib.sha256(json.dumps(cfg.data, sort_keys=True, default=str,
                                                      ensure_ascii=False).encode("utf-8")).hexdigest(),
                # K405c2 (D11): the values of the settings that decide what `check` compares - the digest above says
                # «changed», these say which
                "values": check_values(cfg.data),
                "evidence": sha256_of(man) if os.path.isfile(man) else None,
                "sources": sources, "exhibits": _stats((), cfg.root, files=ex)}
    except Exception as exc:                                            # noqa: BLE001 - never cost the check itself
        return {"error": "%s: %s" % (type(exc).__name__, exc)}


def _stale(cfg, then, filing=False):
    """The inputs that differ between the record and the disk now - one short line each; [] when none does. K445:
    `filing` - the profile [9] judges under is filing, and the files of tiers A and B are compared too."""
    if not isinstance(then, dict):
        return ["the record binds no inputs - a check by a krokai before K388 kept the drafts' hashes only"]
    if then.get("error"):
        return ["the check could not record its inputs (%s)" % then["error"]]
    now = inputs_of(cfg)
    if now.get("error"):
        return ["the inputs cannot be read now (%s)" % now["error"]]
    out = []
    if then.get("krokai") != now.get("krokai"):
        out.append("krokai %s ran the check, %s runs now" % (then.get("krokai"), now.get("krokai")))
    if then.get("settings") != now.get("settings"):
        a, b = then.get("values"), now.get("values") or {}
        from .config import setting_text
        moved = (["%s %s -> %s" % (k, setting_text(a.get(k)), setting_text(b.get(k))) for k in b
                  if k in a and a.get(k) != b.get(k)] if isinstance(a, dict) else [])
        # K405c2 (D11): which of the settings that decide what `check` compares moved - a record from before K405c2
        # keeps the digest only
        out.append("the settings changed (casefile.json)%s" % (": " + "; ".join(moved) if moved else ""))
    if then.get("evidence") != now.get("evidence"):
        out.append("the evidence record changed (.krokai/evidence.jsonl)")
    # 🔴 K445: the fact bank deleted, or one figure in it edited, read «ALL CLEAR» while a fresh check read 1
    fb = _rel(cfg.abs(cfg.get("fact_bank") or "facts/FACT-BANK.md"), cfg.root).replace(os.sep, "/")
    if "fact_bank" not in then:
        out.append("the record does not bind the fact bank (%s) - a check by a krokai before K445" % fb)
    elif then.get("fact_bank") != now.get("fact_bank"):
        out.append("the fact bank %s (%s)" % ("is gone" if not now.get("fact_bank") else "appeared"
                                               if not then.get("fact_bank") else "changed", fb))
    if filing:
        # 🔴 K445: a filing decision covers the files of tiers A and B as they are - a .pdf added, a guide with an
        # invented quotation, the only draft deleted each read «ALL CLEAR» under --filing
        if not isinstance(then.get("drafts"), dict):
            out.append("the record does not bind the files of tiers A and B - a check by a krokai before K445")
        else:
            for t in ("A", "B"):
                a, b = then["drafts"].get(t) or {}, (now.get("drafts") or {}).get(t) or {}
                for f in sorted(set(a) | set(b)):
                    if f not in b:
                        out.append("tier %s file gone: %s" % (t, f))
                    elif f not in a:
                        out.append("tier %s file added: %s" % (t, f))
                    elif list(a[f]) != list(b[f]):
                        out.append("tier %s file changed: %s" % (t, f))
    for kind, what in (("sources", "source"), ("exhibits", "exhibit file")):
        a, b = then.get(kind) or {}, now.get(kind) or {}
        for f in sorted(set(a) | set(b)):
            if f not in b:
                out.append("%s gone: %s" % (what, f))
            elif f not in a:
                out.append("%s added: %s" % (what, f))
            elif list(a[f]) != list(b[f]):
                out.append("%s changed: %s" % (what, f))
    return out


def write(root, res=None, only=None, tiers="ABCD", report=None, stopped=None, inputs=None):
    """Write the record of this `check` run atomically. Returns None, or why it could not be written (never raises:
    a record that cannot be kept must not cost the user the check itself). `inputs` - `inputs_of(cfg)` as the check
    started (K388)."""
    from .decision import build
    # K226b (version 2): the build beside the version - a clone of unreleased code said the release before it - and
    # the decision of both profiles, which `close` [9] reads under the profile it gates with. K388 (version 3): the
    # inputs the check read, bound.
    rec = {"_doc": "krokai (K225, K226b, K388): the last `krokai check` of this matter - when, by which build, the "
                   "sha256 of every draft it read, what it could not read, its tier A + B counts, its decision under "
                   "both profiles and the inputs it read (sizes and times of the sources and exhibits, digests of the "
                   "settings and the evidence record); «result» is the last run's result.json (K400); «vanished» (K405c) "
                   "counts the quotations an earlier check counted red that this one found unquoted while their words "
                   "stand, «settings_changed» (K405c2) the settings it named as changed since the check before it, "
                   "«result_before» (a run that stopped) the last result.json with verdicts, «reading» (K405e) the "
                   "reading keys of its READING-LIST.md entries, part 1 and part 2, «register» (K405f) the decision "
                   "register's bytes, lines and sha256 as it read them; «inputs» also binds the fact bank's sha256 and "
                   "the files of tiers A and B, «counts» the tier-A fact references read red (K445). `krokai close` "
                   "compares them with the disk. File names, hashes and counts only; delete it and `close` asks for a "
                   "check.",
           "version": 4, "krokai": __version__, "build": build(), "inputs": inputs,
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "only": only or None, "tiers": tiers}
    if stopped is not None:
        rec.update(state="stopped", why=stopped)
        # 🔴 K405c: a run that stopped keeps the pointer to the last result.json that holds verdicts - the next check
        # compares with it (`vanished.previous`); a stop in between must not wipe what the run before it counted red
        then, _bad = load(root)
        before = then.get("result") or then.get("result_before")
        if before:
            rec["result_before"] = before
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
        # 🔴 K445 (D6): a fresh check with a red tier-A fact reference closed «ALL CLEAR ... banked fact(s) hold» under
        # the default profile - its [9] read the quotation counts only
        rec["counts"]["A"]["facts_red"] = _facts_red_a(res)
        # 🔴 K400: the stable pointer to the last run's result.json - relative to the matter, with «/» - so an agent
        # reaches the newest report without listing reports/ (every run writes a new reports/check-<time>/; f52 3.4)
        rj = os.path.join(os.path.dirname(report), "result.json") if report else None
        rec["result"] = _rel(rj, root).replace(os.sep, "/") if rj and os.path.isfile(rj) else None
        # K405c: how many quotations an earlier check counted red this one found unquoted while their words stand -
        # `close` [9] names the count and withholds «ALL CLEAR» (never a gate)
        reg = res.get("decision_register") if isinstance(res.get("decision_register"), dict) else {}
        rec["vanished"] = len([x for x in (reg.get("seen") or {}).get("vanished") or () if isinstance(x, dict)])
        # K405c2 (D11): the settings this check named - changed since the check before it and unlike krokai's default;
        # `close` [9] names each (a line, never a gate)
        st = (reg.get("seen") or {}).get("settings") if isinstance(reg.get("seen"), dict) else None
        rec["settings_changed"] = ([x for x in st.get("changed") or () if isinstance(x, dict)]
                                   if isinstance(st, dict) else [])
        # K405e (design K405b D4): the reading keys of this check's READING-LIST.md entries, part by part - `krokai
        # decide read` takes only a part-2 key of the LAST check, and `close` [9] counts the part-2 entries with no read
        # recorded. Hashes only; the decision register is never read here (D7)
        rk = res.get("reading_keys") if isinstance(res.get("reading_keys"), dict) else {}
        rec["reading"] = {p: [k for k in rk.get(p) or () if isinstance(k, str)] for p in ("part1", "part2")}
        # K405f (design K405b D15): the decision register's bytes, lines and sha256 as this check read it (None: the
        # matter had none) - `close` names the statements appended after it. Never compared by `_stale`: a new
        # statement must never ask for a new check (CX42); `check` reads the file and passes the figures in
        rg = res.get("register_seen")
        rec["register"] = ({k: rg.get(k) for k in ("bytes", "lines", "sha256", "error") if k in rg}
                           if isinstance(rg, dict) else None)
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
    from .exhibit_check import FACT_MARKER_RE

    def quoting(p):
        """Does this filed document hold a quotation `check` would examine - «quote» - or, K445 (D4), a fact reference
        ([F-001]) it would hold to the bank - «fact»? One it cannot read cannot be shown to hold none ([7] names it)."""
        body, why = _read_draft(p, cfg.cache)
        if why is not None:
            return "quote"
        if extract_quotes(body, cfg["min_quote_length"], cfg["drop_cyrillic_quotes"]):
            return "quote"
        return "fact" if FACT_MARKER_RE.search(body or "") else None

    rec, problem = load(cfg.root)
    done = rec.get("state") == "done"
    # K388 (Codex F12 «promotion»): bytes read AS TIER A - a research note copied byte for byte into the filed folder
    # was read as tier C, and its research treatment carried into the filing
    read = {e.get("sha256") for e in rec.get("read") or [] if (e.get("tier") or "")[:1] == "A"} if done else set()
    known = {os.path.normcase(str(e.get("file") or "").replace("\\", "/")) for e in rec.get("read") or []} if done else set()
    behind = []                     # filed documents whose bytes the last check did not read as they stand
    facts_only = 0                  # K445 (D4): of them, the new ones holding a fact reference and no quotation
    here = set()                    # the bytes of the filed documents now
    for tier, p in iter_drafts(cfg):
        if tier != "A":
            continue
        try:
            sha = sha256_of(p)
        except OSError:
            sha = None
        here.add(sha)
        rp = _rel(p, cfg.root).replace(os.sep, "/")
        # matched by BYTES: only these are read again. K388 (Codex F12 «unquoted»): a document the check read under
        # other bytes is behind with or without a quotation - «AAO» -> «BIA» in an unquoted citation changed its facts
        if sha is None or sha not in read:
            kind = "known" if os.path.normcase(rp) in known else quoting(p)
            if kind:
                behind.append(rp)
                facts_only += kind == "fact"
    # 🔴 K445 (D3): a filed document the check read that is gone, its bytes in no filed document now - the only draft
    # deleted closed «ALL CLEAR ... 1 quotation(s) in 1 filed document(s)»; a renamed one keeps its bytes and was read
    gone = sorted({str(e.get("file") or "").replace("\\", "/") for e in rec.get("read") or [] if done
                   and (e.get("tier") or "")[:1] == "A" and e.get("sha256") not in here
                   and not os.path.exists(os.path.join(cfg.root, str(e.get("file") or "")))})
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
    if behind or gone:
        scope = []
        if rec.get("only"):
            scope.append("--only %s" % rec["only"])
        if (rec.get("tiers") or "ABCD") != "ABCD":
            scope.append("--tiers %s" % rec["tiers"])
        if behind:
            printer(head + ": %d filed document(s) with quotations%s not read by it as they stand now  🔴"
                    % (len(behind), " or fact references" if facts_only else ""))
            printer("      The last run (%s%s) read them otherwise or not at all - changed, added or left out since:"
                    % (_at(rec), ", " + " ".join(scope) if scope else ""))
            for f in behind[:SHOWN]:
                printer("      • %s" % f)
            if len(behind) > SHOWN:
                printer("      ... and %d more" % (len(behind) - SHOWN))
        if gone:
            printer((head + ": %d filed document(s) the last check read (%s) are gone  🔴" % (len(gone), _at(rec)))
                    if not behind else "      Gone since, %d the last check read:" % len(gone))
            for f in gone[:SHOWN]:
                printer("      • %s - gone" % f)
            if len(gone) > SHOWN:
                printer("      ... and %d more" % (len(gone) - SHOWN))
        printer("      Run `krokai check`: no verdict stands behind their quotations as they read now.")
        return False, False
    # K445 (D2): the profile [9] judges under, as the branch below decides it - under filing the files of tiers A and
    # B are compared as well
    dec0 = rec.get("decision") if isinstance(rec.get("decision"), dict) else {}
    stale = _stale(cfg, rec.get("inputs"),
                   filing=bool(filing or cfg_profile == "filing" or dec0.get("profile") == "filing"))
    if stale:
        # 🔴 K388 + K333: the drafts are as the check read them, but what it read them AGAINST is not
        printer(head + ": the last check (%s) read inputs that changed since - %d  🔴" % (_at(rec), len(stale)))
        for s in stale[:SHOWN]:
            printer("      • %s" % s)
        if len(stale) > SHOWN:
            printer("      ... and %d more" % (len(stale) - SHOWN))
        printer("      Run `krokai check%s`: its verdicts were made on the sources, exhibits and settings as they were "
                "then." % (" --filing" if info["profile"] == "filing" else ""))
        return False, False
    c = rec.get("counts").get("A") if isinstance(rec.get("counts"), dict) else None
    c = c if isinstance(c, dict) else {}
    flagged, unknown = _count(c, "flagged") or 0, _count(c, "not_checkable") or 0     # K445: validated below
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
        if rec.get("only") or (rec.get("tiers") or "ABCD") != "ABCD":
            # 🔴 K388 (Codex F12, the scope experiment): `--tiers A` turned a red matter green - a part is no filing
            printer(head + ": the last check (%s) ran on part of the matter (%s)  🔴" % (_at(rec), " ".join(
                (["--only %s" % rec["only"]] if rec.get("only") else [])
                + (["--tiers %s" % rec["tiers"]] if (rec.get("tiers") or "ABCD") != "ABCD" else []))))
            printer("      Profile filing (%s) reads a decision over the whole matter: run `krokai check --filing` "
                    "without --only / --tiers." % why)
            return False, False
        if fd is None:
            printer(head + ": the last check (%s) recorded no filing decision - a check by an older krokai  🔴"
                    % _at(rec))
            printer("      Profile filing (%s) reads what the check decided: run `krokai check`." % why)
            return False, False
        if not _decision_ok(fd):
            # 🔴 K445 (D5): a record whose filing decision was set to {} closed ALL CLEAR - missing counts read as 0
            printer(head + ": the record of the last check (%s) holds no readable filing decision - damaged or edited "
                           "by hand  🔴" % _at(rec))
            printer("      krokai writes a code and its counts there; profile filing (%s) reads them: run `krokai check "
                    "--filing`." % why)
            return False, False
        n_fix, n_not, n_unread = (int(fd.get(k) or 0) for k in ("to_fix", "not_checked", "unread"))
        from .decision import passed_words
        n_pass = int(fd.get("passed") or 0)
        passed = ("; " + passed_words(n_pass, fd.get("passed_by"), fd.get("translations"), fd.get("unlinked"))   # K414: what they rest on
                  if n_pass else "")
        if n_fix or n_not or n_unread:
            printer(head + ": read every one as it stands (%s); profile filing (%s): %d to fix, %d not checked, %d "
                    "document(s) not read  🔴" % (_at(rec), why, n_fix, n_not, n_unread))
            printer("      Gated under the filing profile - its report's «Decision» says which%s%s."
                    % ((": " + where) if where else "", passed))
            _vanished(rec, printer)
            _settings(rec, printer)
            return False, False
        from .translations import gate_line, GATE_DO
        tg = gate_line(fd.get("translations"))
        if tg:
            # 🔴 K378c (D8): a filed quotation passes in a translation whose certificate the record does not hold intact
            # - a RECORD fact, so it gates here (the check's exit code does not move: D7); the certificate's words and a
            # machine-translation marker never gate (a scanned certificate is common; a gate on words rewards writing
            # them)
            # the reason first: `next` shows a step's line cut after ~150 characters
            printer(head + ": %s; the check read every one as it stands (%s), profile filing (%s): nothing to fix, "
                           "nothing unchecked  🔴" % (tg, _at(rec), why))
            if passed:
                printer("      %s." % passed[2:])
            printer("      To do: %s - then run `krokai check` again." % GATE_DO)
            _vanished(rec, printer)
            _settings(rec, printer)
            return False, False
        printer(head + ": read every one as it stands (%s); profile filing (%s): nothing to fix, nothing "
                       "unchecked%s  OK" % (_at(rec), why, passed))
        _settings(rec, printer)
        return True, not _vanished(rec, printer)
    if _count(c, "flagged") is None or _count(c, "not_checkable") is None or (
            "facts_red" in c and _count(c, "facts_red") is None):
        # 🔴 K445 (D5): the default profile's counts as krokai writes them - missing ones must not read as «nothing»
        printer(head + ": the record of the last check (%s) holds no readable counts - damaged or edited by hand  🔴"
                % _at(rec))
        printer("      Run `krokai check`: this line reads what it counted.")
        return False, False
    fred = _count(c, "facts_red") or 0
    if flagged or unknown or fred:
        # K445 (D6): a red tier-A fact reference is named - the last line counts banked facts
        printer(head + ": read every one as it stands (%s), and left %d quotation(s) for a human, %d not checkable%s  🟡"
                % (_at(rec), flagged, unknown,
                   ", %d fact reference(s) its banked fact does not hold" % fred if fred else ""))
        printer("      Not gated here - its report decides what to fix%s." % ((": " + where) if where else ""))
        _filing_line(fd, printer)
        _vanished(rec, printer)
        _settings(rec, printer)
        return True, False
    printer(head + ": read every one as it stands (%s), nothing flagged, nothing uncheckable  OK" % _at(rec))
    _filing_line(fd, printer)
    _settings(rec, printer)
    return True, not _vanished(rec, printer)


def _vanished(rec, printer):
    """K405c: the last check named quotations an earlier check counted red that are no longer quotations while their
    words still stand (`krokai/vanished.py`) - a line, never a gate; it withholds «ALL CLEAR» (`last_line`): the
    quotations that remain hold, and the words of one that was red stand unchecked beside them."""
    n = rec.get("vanished")
    if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
        return False
    printer("      🟡 the last check named %d quotation(s) an earlier check flagged that are no longer quotations while "
            "their words still stand - its report's «Decision register» lists each; a person reads each sentence "
            "(never gated)" % n)
    return True


def _settings(rec, printer):
    """K405c2 (design K405b D11): the settings the last check named - each changed since the check before it and
    unlike krokai's default (`config.CHECK_SETTINGS`). A line each, never a gate, and no bar to ALL CLEAR: the line
    that says what was compared counts what this setting let in."""
    from .config import setting_text
    for x in rec.get("settings_changed") or ():
        if isinstance(x, dict) and x.get("setting"):
            printer("      🟡 the last check ran with %s %s (the check before it: %s; krokai's default: %s) - %s"
                    % (x["setting"], setting_text(x.get("value")), setting_text(x.get("last")),
                       setting_text(x.get("default")), x.get("what") or "a setting that decides what `check` compares"))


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
