# -*- coding: utf-8 -*-
"""The law register - which law files are OLDER editions - and the library index's own record of the same chains.

K194b (2026-12-10): moved here VERBATIM, nothing in it changed, so that the one constructor of a matter's corpus
(`corpus.corpus_for`) can read the superseded set from the text model. Before, the constructor lived in `run` (a
command) and reached into `fetch` (the world outside) for this set, and every lower module that needed a corpus
imported the command with it - the shape that let a fix in one command silently change another (E-1279). From
`fetch`: the register's strict reader and its atomic writer (K107, K113, R76 - each rule keeps its incident beside it);
from `library`: the reader of the index's SUPERSEDED marks and the three patterns its writer shares. `fetch` and
`library` import every name back, so `from krokai.fetch import superseded_paths` (the bank-queue hook) and every older
import keep working, and they are the same objects (a test asserts it)."""
from __future__ import annotations

import io
import json
import os
import re

from . import held

__all__ = ["REGISTRY", "RegistryError", "superseded_paths", "register_chains", "index_chains", "superseded_rows",
           "SUPERSEDED_TAG"]

REGISTRY = os.path.join(".krokai", "law_registry.json")

# The library index's mark of an older edition (`library.mark_superseded` writes it, `superseded_rows` reads it - the
# incident behind the mark is in `library`, above its writer).
SUPERSEDED_TAG = "🔴 SUPERSEDED"
_TAG_RX = re.compile(r"^(?:%s · )+" % re.escape(SUPERSEDED_TAG))
_FILE_CELL = re.compile(r"^\s*`([^`]+)`\s*$")


def superseded_rows(path):
    """K113: the index's own record of older editions - `(citation, older file, current file)` for every
    row `mark_superseded` marked, file names as the File cell holds them. The law register is the record
    krokai reads first; these marks are the copy of it that lives in the library folder, so it travels
    with `law/` when the register's dot-folder does not (a matter copied, zipped or synced without
    `.krokai/`)."""
    if not path or not os.path.exists(path):
        return []
    out = []
    for line in io.open(path, encoding="utf-8", errors="replace").read().splitlines():
        s = line.strip()
        if not (s.startswith("|") and s.endswith("|")):
            continue
        cells = re.split(r"(?<!\\)\|", s)[1:-1]
        fi = next((k for k, c in enumerate(cells) if _FILE_CELL.match(c)), None)
        if fi is None:
            continue
        t = 0 if fi != 0 else 1
        if t >= len(cells) or not cells[t].strip().startswith(SUPERSEDED_TAG):
            continue
        cur = re.search(r"superseded - current edition: `([^`]+)`", cells[-1])
        out.append((_TAG_RX.sub("", cells[t].strip()).strip(),
                    _FILE_CELL.match(cells[fi]).group(1).strip(), cur.group(1).strip() if cur else ""))
    return out


# 🔴 K107 - THE REGISTER IS READ STRICTLY, AND ITS PATHS BELONG TO THE MATTER, NOT TO THE MACHINE.
# The register is the only record of which law files are OLDER editions: `superseded_paths` turns it
# into the set that grades a quotation of repealed text SUPERSEDED_EDITION instead of VERIFIED. It read
# as empty in two silent ways, both measured on the real intake path (private records K105, K107):
#   * ANY exception -> `{}`. A git merge-conflict marker, or a UTF-8 BOM (Windows PowerShell 5.1 writes
#     one with every Unicode encoding), and the old edition read VERIFIED; the next ordinary `intake`
#     then rewrote the register from nothing - one entry, revision 1, no chain - and its re-fetch
#     replaced the first edition's file, so the damage was permanent. Nothing was printed at any step.
#   * Absolute paths. Moving the matter folder, or copying it, left every recorded path pointing at
#     the old place: nothing matched, and the old edition read VERIFIED in the moved folder and in the
#     copy alike.
# Now: no file -> `{}` (a matter that never took anything in); a file that cannot be used ->
# `RegistryError`, which no `except Exception` swallows and `cli.main` turns into exit 2; a BOM is read
# past (RFC 8259 §8.1 lets a parser ignore one, and the text behind it is intact); paths are written
# relative to the matter root, and an absolute path an older krokai wrote is found again under this
# root by its longest tail that exists here.
_CONFLICT_RX = re.compile(r"^(?:<{7}|={7}|>{7}|[|]{7})(?: |$)", re.M)


class RegistryError(SystemExit):
    """The law register exists and cannot be used. A SystemExit on purpose - this codebase's fatal
    user message (E-1011): an `except Exception` on the way cannot turn it into an empty register."""

    def __init__(self, path, why, conflict=False):
        self.path, self.why = path, why
        fix = ("resolve it like any merge conflict: keep the entries of BOTH sides (each top-level key "
               "is one provision) and delete the marker lines" if conflict else
               "restore it from version control or a backup, or repair the JSON by hand")
        super().__init__(
            "🔴 the law register cannot be read: %s\n"
            "   %s.\n"
            "   It is the only record of which law files are OLDER editions. Read as empty, a quotation "
            "of a repealed edition would come back VERIFIED, and the next `krokai intake` would start "
            "the history from nothing - so krokai stops here: nothing was checked, nothing was "
            "changed.\n"
            "   To go on, %s. Do not delete the file: without it every older edition reads as current "
            "law." % (path, why, fix))


def _inside(root, p):
    r = os.path.normcase(os.path.abspath(root)).rstrip(os.sep)
    q = os.path.normcase(os.path.abspath(p))
    return q == r or q.startswith(r + os.sep)


def _same_file(a, b):
    return bool(a) and bool(b) and (os.path.normcase(os.path.abspath(a))
                                    == os.path.normcase(os.path.abspath(b)))


def _resolve(root, p):
    """A path as the register stores it -> that file's absolute path in THIS matter."""
    if not isinstance(p, str) or not p:
        return p
    q = p.replace(chr(92), "/")                 # chr(92) is the backslash: a path either system wrote
    if not (os.path.isabs(p) or q.startswith("/") or re.match(r"[A-Za-z]:/", q)):
        return os.path.normpath(os.path.join(root, q))          # relative: written since K107
    if os.path.isabs(p) and _inside(root, p):
        return os.path.normpath(p)                              # absolute, and this matter's own
    parts = [s for s in q.split("/") if s]
    for k in range(len(parts) - 1, 0, -1):                      # the longest tail that exists here
        cand = os.path.normpath(os.path.join(root, *parts[-k:]))
        if os.path.exists(cand):
            return cand
    return p                                                    # outside this matter, or gone


def _store(root, p):
    """This matter's absolute path -> the form the register keeps: relative to the matter root, with
    "/", so the matter reads its history wherever it is moved or copied. A file outside the matter (a
    library shared by several matters) keeps its absolute path."""
    if not isinstance(p, str) or not p or not os.path.isabs(p) or not _inside(root, p):
        return p
    return os.path.relpath(p, root).replace(os.sep, "/")


def _map_paths(e, fn):
    """`fn` applied to every file path an entry holds: path, supersedes, superseded_paths, and the keys
    of editions."""
    e = dict(e)
    for k in ("path", "supersedes"):
        if isinstance(e.get(k), str):
            e[k] = fn(e[k])
    if isinstance(e.get("superseded_paths"), list):
        e["superseded_paths"] = [fn(p) if isinstance(p, str) else p for p in e["superseded_paths"]]
    if isinstance(e.get("editions"), dict):
        e["editions"] = {fn(k): v for k, v in e["editions"].items()}
    return e


def _shape_problem(reg):
    """Why a parsed register cannot be used, or None. Each test is a field a reader walks: a string
    where a list belongs would be walked letter by letter, and the chain lost without a word."""
    if not isinstance(reg, dict):
        return "it is JSON, but a %s - not an object with one entry per provision" % type(reg).__name__
    for kid, e in reg.items():
        if not isinstance(e, dict):
            return "the entry %s is a %s, not an object" % (json.dumps(kid), type(e).__name__)
        for k in ("path", "supersedes"):
            if e.get(k) is not None and not isinstance(e[k], str):
                return "the entry %s: «%s» is not a file path" % (json.dumps(kid), k)
        sp = e.get("superseded_paths")
        if sp is not None and not (isinstance(sp, list)
                                   and all(x is None or isinstance(x, str) for x in sp)):
            return "the entry %s: «superseded_paths» is not a list of file paths" % json.dumps(kid)
        if e.get("editions") is not None and not isinstance(e["editions"], dict):
            return "the entry %s: «editions» is not an object" % json.dumps(kid)
    return None


def _registry(root):
    """The register, every path resolved for THIS matter; `{}` when the matter has none yet. Raises
    `RegistryError` when the file is there and cannot be used (K107, above)."""
    p = os.path.join(root, REGISTRY)
    try:
        with open(p, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise RegistryError(p, "it cannot be opened (%s)" % exc)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise RegistryError(p, "it is not UTF-8 text (byte %d) - something saved it in another "
                               "encoding" % exc.start)
    m = _CONFLICT_RX.search(text)
    if m:
        raise RegistryError(p, "it holds git merge-conflict markers (line %d)"
                            % (text.count("\n", 0, m.start()) + 1), conflict=True)
    try:
        reg = json.loads(text)
    except ValueError as exc:
        raise RegistryError(p, "it is not valid JSON (%s)" % exc)
    why = _shape_problem(reg)
    if why:
        raise RegistryError(p, why)
    return {kid: _map_paths(e, lambda q: _resolve(root, q)) for kid, e in reg.items()}


def _write_registry(root, reg):
    """Atomic. 🔴 `open(path, "w")` truncates BEFORE anything is written, so an interruption - or an
    exception while building the new content - leaves an empty register where the record of every
    downloaded source used to be. Found in the sister project's index writer by a reviewer.
    K107: every path is written relative to the matter root (`_store`); a register an older krokai
    wrote with absolute paths is rewritten that way on its first write."""
    p = os.path.join(root, REGISTRY)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    out = {kid: _map_paths(e, lambda q: _store(root, q)) for kid, e in reg.items()}
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    held.replace(tmp, p, temp=True)       # K107c: a register another program holds for a moment is waited for


def _register_files(reg):
    """Every file path a register entry names: current, superseded, and each edition's."""
    out = set()
    for e in reg.values():
        for p in [e.get("path"), e.get("supersedes")] + list(e.get("superseded_paths") or []) \
                + list((e.get("editions") or {}).keys()):
            if isinstance(p, str) and p:
                out.add(os.path.normcase(os.path.abspath(p)))
    return out


def index_chains(root, index, reg=None):
    """🔴 K113 (the K103 panel, measured by four voices; K107's «Left»): the register is the only record
    `superseded_paths` read, and a matter copied, zipped or synced without its `.krokai/` folder - or a
    register emptied to `{}`, or one krokai 0.26.0 rewrote from nothing (an entry with no chain) - reads
    as a fresh matter: every older edition VERIFIED, while `law/INDEX.md` beside them still marks each
    one «🔴 SUPERSEDED · … current edition: `…`». Those marks are krokai's own second record of the
    chain (`_mark_chains` writes them from the register), and they live in the library folder.

    Returns `(citation, current file, [older files])` for the index rows whose older file is on disk and
    is a file the register does NOT name at all - the register decides every file it knows, so a valid
    register is never overridden by a stale mark. File names resolve in the index's own folder."""
    if reg is None:
        reg = _registry(root)
    known = _register_files(reg)
    folder = os.path.dirname(os.path.abspath(index)) if index else ""
    by_cur = {}
    for cite, old, cur in superseded_rows(index):
        p = os.path.normpath(os.path.join(folder, old))
        if not os.path.isfile(p) or os.path.normcase(os.path.abspath(p)) in known:
            continue
        c = os.path.normpath(os.path.join(folder, cur)) if cur else ""
        by_cur.setdefault((cite, c), []).append(p)
    return [(cite, c, olds) for (cite, c), olds in sorted(by_cur.items())]


def superseded_paths(root, index=None):
    """Every file the register knows to have been replaced by a newer edition - and, with `index` (the
    library index's path), every older edition the index marks SUPERSEDED that the register does not
    name (K113, `index_chains`).

    🔴 Both editions stay on disk and both stay indexed, because a quotation taken from the
    older one WAS a correct quotation of the law in force at the time. What must change is the
    verdict, not the availability - and without this set the tool graded superseded law
    VERIFIED, which is the defect an outside reviewer found in the release that introduced
    revisions at all.
    """
    out = set()
    reg = _registry(root)
    path_to_entry = {e.get("path"): e for e in reg.values() if e.get("path")}
    for entry in reg.values():
        # 🔴 R76 (orgemini37flash, confirmed by probe P8): the registry keeps ONE entry per
        # kid, overwritten on every revision - so `path_to_entry` only ever holds the newest
        # edition, the `supersedes` walk below dies at depth one, and from the THIRD edition
        # on the first edition silently left this set and verified green again. New intake
        # entries now carry the whole chain in `superseded_paths`; the walk stays for
        # registries written before R76.
        for p in entry.get("superseded_paths") or []:
            out.add(p)
        p = entry.get("supersedes")
        # `p not in out` handles both cycles and already-walked chains in O(1).
        while p and p not in out:
            out.add(p)
            prev = path_to_entry.get(p)
            p = prev.get("supersedes") if prev else None
    if index:
        for _cite, _cur, olds in index_chains(root, index, reg):
            out.update(olds)
    return out


def register_chains(root):
    """K028: every provision the register knows in more than one edition, as
    `(kid, address, current_path, [older paths, newest first], entry)`."""
    out = []
    for kid, e in sorted(_registry(root).items()):
        if not isinstance(e, dict) or not e.get("path"):
            continue
        chain = [p for p in (e.get("superseded_paths") or []) if p]
        if not chain and e.get("supersedes"):
            chain = [e["supersedes"]]               # a register written before R76
        if chain:
            out.append((kid, e.get("address") or kid, e["path"], chain, e))
    return out
