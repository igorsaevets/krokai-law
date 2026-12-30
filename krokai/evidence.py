# -*- coding: utf-8 -*-
"""The evidence manifest: where each evidence file came from and what its bytes were when it arrived (K374).

K374 (2026-12-15), the first item of Phase 8, «evidence pipelines for writing a petition» (decided by K372b). krokai's
law side has provenance from end to end: the publisher's bytes on disk, quotations sliced, a check against today's
copy. The evidence side had none. `init` made no exhibits folder although casefile.json names one, and nothing recorded
where a client's document came from, what its bytes were on arrival, which translation belongs to it, or that a file
was deleted. A field study (K316, two real petition matters) saw agents keep exhibits anywhere and lose track of which
copy was filed.

The record. One line per event in `.krokai/evidence.jsonl`, appended and never rewritten:
- `add`: a file taken in. It records the sha256 and size, the origin and the source (how it came). The origin is one
  of client, third-party, agent or unknown; `capture` is written by `krokai capture` alone. The day it was received is
  recorded when a person states it - never guessed. The origin says who HANDED the file in, never who wrote the
  document: an article the client sent is «client» (K418: in an agent A/B 6 of 6 agents recorded it «third-party»,
  the name of the folder they had filed it under - the folders say what a document is, `LAYERS`).
  `--exhibit A-1` adds the exhibit id the petition cites it by (K403).
- `exhibit`: an exhibit id given to a recorded file later, changed, or taken away (an empty id) - the last one counts.
  An id is a recorded fact, not a file-name convention: a file named by a camera answers for its id (K403, below).
- `derive`: a file made from a recorded one (an OCR layer, a labelled copy, a translation, a redaction, an excerpt).
  It names its original's sha256. A translation also records the original's language and the translator's certificate
  file with its sha256 (K378 reads them; 8 C.F.R. § 103.2(b)(3) asks for the certificate).
- `move`: a recorded file renamed or moved - the same bytes at a new path. `evidence add` writes it when it finds them.
- `delete`: a recorded file removed, and why. Write-once is not never-deleted, and a removal with no line reads red.

The format is JSON Lines with paths relative to the matter and «/» between folders, the convention of the BagIt payload
manifest (RFC 8493 §2.1.3, read 2026-12-15). Lines are appended, so a line once written is never edited: a damaged line
damages nothing else, and a file's history (in, moved, out) stays readable. The file lives in `.krokai/`, beside the
research log. It never goes inside an exhibits folder, for two reasons: a file there would be counted as an exhibit
without an id, and «exhibits» may name several folders.

What it proves. A sha256 proves that the bytes are the bytes recorded: «identical hash values for the original and copy
reliably attest to the fact that they are exact duplicates» (Fed. R. Evid. 902(14), committee note 2017, read
2026-12-15). It proves nothing about whether a document is genuine, so no state here reads «authentic». A line written
when a file is registered late proves the bytes from that day on, not from the day they arrived.

Two depths:
- `krokai evidence` re-hashes every recorded file. This is the certain answer.
- `check` compares sizes and modification times, and hashes only a file whose time moved. On a synced drive (OneDrive
  files on demand) a full re-hash would download every exhibit on every check. A change that keeps both the size and
  the time is found by `krokai evidence` only.
"""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import re
import zipfile
import zlib

from . import __version__
from .display import clean
from .walker import walk_error

__all__ = ["MANIFEST", "LAYERS", "ORIGINS", "KINDS", "make_layers", "start", "read", "fold", "scan", "add", "derive",
           "delete", "status", "console_lines", "report_md", "sha256_file", "record_labelled", "list_files",
           "PROVENANCE", "provenance_codes", "ORIGIN_WORDS", "exhibit_ids", "recorded_ids", "companions", "UNPACKED", "SAME",
           "archive_member", "unpacked_note"]

MANIFEST = os.path.join(".krokai", "evidence.jsonl")
# The layers K372b decided (report §4.1, §7.4 A14), as folders UNDER an exhibits folder, so the tiers and every reader of
# «exhibits» keep working. They are generic evidence classes: client documents, statements and translations are part of
# any USCIS filing (8 C.F.R. § 103.2(b)(3) asks a certified translation of every foreign-language document), so a matter
# that files no petition gets them too. Criterion folders are not created here: K376 decides them.
# 🔴 K418: a folder says what a DOCUMENT is (who wrote or issued it); who handed the FILE in is its `--origin` - an article
# the client sent stands in third-party/ with origin «client». The descriptions said «given by the client» and «gathered
# from others», and agents took the folder's word for the origin (6 of 6 in K415's A/B).
LAYERS = (("client-documents", "L0 - official documents others issued about the client (passport, diploma, award "
                               "certificate)"),
          ("client-statements", "L1 - the client's own words (answers, signed declarations): a lead, never "
                                "corroboration of itself"),
          ("third-party", "L2 - what others wrote or compiled (articles, award rules, audience data, salary surveys) - "
                          "whoever handed the file in"),
          ("letters", "L3 - letters from experts and colleagues"),
          ("translations", "translations and their certificates, each paired to its original"))
ORIGINS = ("client", "third-party", "agent", "unknown")
CAPTURE = "capture"                   # written by `krokai capture` (K375) alone: a hand-typed «capture» would be a claim
FILING = "filing-copy"                # K383: a capture's filing copy - written by `krokai capture` alone, never a --kind
UNPACKED = "unpacked"                 # K382e2: a file taken out of an archive (`archive_member`)
KINDS = ("translation", "ocr", "label", "redaction", "excerpt", UNPACKED, "other")
# 🔴 K414: what a filing pass rests on, best first - an original by its origin, then a derived file by its kind (a copy
# that keeps its original's text before one made from it), then an agent's file and one nobody stated. A derived file
# of an agent's or an unknown original reads as that origin: its words go back to that file (`provenance_codes`).
# K382e2: «unpacked» is a file said to come out of a RAR or a 7z, its bytes NOT checked - a zip member checked by its
# bytes reads as its archive reads.
PROVENANCE = ("client", "third-party", CAPTURE, "label", FILING, "redaction", "translation", "excerpt", "ocr", UNPACKED,
              "other", "agent", "unknown")
# 🔴 K382e2 (design K382b D4): a publisher serves its workbook inside an archive - BLS's «XLSX» link a .zip (its tables
# page, K382b's dated record), Rosstat's wage survey a RAR (its page lists «RAR», re-read 2026-12-23) - and a person
# unpacks it. Nothing tied the workbook to the archive, so krokai could not say the cells came from the publisher's
# bytes. A zip member is checked by its bytes: a member of the file's size whose sha256 is the file's. krokai reads no
# RAR or 7z - such a line says «not verified», never «the same». A workbook or document package (an .xlsx is a zip of
# XML parts) is not an archive a person unpacks.
SAME = "the same bytes"
ARCHIVE_MAGIC = ((b"Rar!\x1a\x07", "RAR"), (b"7z\xbc\xaf\x27\x1c", "7z"))
EVENTS = ("add", "derive", "move", "delete", "exhibit", "language")   # K378d: `language` - a person's statement
# K418: one line per origin word - the `--origin` help, `evidence add`'s refusal and the docs say the same thing
ORIGIN_WORDS = (("client", "the client gave or sent you the file - whoever wrote the document (an article, a letter, a "
                           "certificate)"),
                ("third-party", "someone other than the client sent the file to you directly (a recommender, a "
                                "university, a publisher)"),
                ("agent", "a model or an assistant saved the file (a web page, a download)"),
                ("unknown", "nobody knows who handed it in (a file taken in before this record)"))
NONE_ID = "none"                      # K403: `--exhibit none` takes a recorded id away - the file's name is read again
SHA_RE = re.compile(r"[0-9a-f]{64}")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
JUNK = frozenset({"thumbs.db", "desktop.ini", ".ds_store"})
# K388: `labels.MANIFEST` - the record `krokai labels add` keeps beside the copies it labelled: krokai's own output, no
# evidence (it carries no exhibit id, so no exhibit reads it). A selftest pins the two names equal.
LABELS_MANIFEST = "krokai-labels.json"
HEADER = {"_doc": "krokai evidence manifest (K374): one line per event - add, derive, move, delete - appended, never "
                  "rewritten. A RECORD, not a cache: the intake hashes cannot be made again. Read it with `krokai "
                  "evidence`; write it with `krokai evidence add | derive | delete`. A sha256 proves the bytes are the "
                  "bytes recorded, never that a document is genuine.",
          "version": 1}
CAP = 20                              # rows a console list prints before «and N more»
# 🔴 K310h (design K310b D1, D2): a received notice (an RFE, a NOID) is the other side's document, kept in notices/ at the
# matter root - `evidence add` once told a person to move it under an exhibits folder, where `check-exhibits` would read
# it as an exhibit. `krokai notice add` alone writes its intake line (the line carries «notice»: its id). The name is
# `notice.NOTICES_DIR`'s (a selftest holds the two equal; this module may not import the command module).
NOTICES_DIR = "notices"
NOTICE_WHY = ("a received notice - take it in with `krokai notice add <file> --kind <rfe|noid|...> --origin <who handed "
              "it in> --by <name>`: a notice is never an exhibit")


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _by():
    return "krokai %s" % __version__


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def manifest_path(root):
    return os.path.join(root, MANIFEST)


def rel(path, root):
    """The manifest's spelling of a path: relative to the matter, «/» between folders; absolute when it cannot be relative
    (Windows: an exhibits folder on another drive - `os.path.relpath` raises, E-1098)."""
    try:
        r = os.path.relpath(os.path.abspath(path), root)
    except ValueError:
        r = os.path.abspath(path)
    return r.replace(os.sep, "/")


def absp(p, root):
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(root, p))


def _key(p, root):
    return os.path.normcase(absp(p, root))


def _short(sha):
    return (sha or "")[:12]


# ------------------------------------------------------------------------------------------------------- the layout
def make_layers(folder):
    """Create `folder` and its layer folders when it does not exist or holds nothing, and return the folders made. A
    folder that already holds files or folders is left as it is: the layout is never pushed into evidence someone
    already arranged."""
    if os.path.isdir(folder):
        with os.scandir(folder) as it:
            if any(True for _ in it):
                return []
    made = []
    for name, _why in LAYERS:
        p = os.path.join(folder, name)
        if not os.path.isdir(p):
            os.makedirs(p, exist_ok=True)
            made.append(p)
    return made


def start(root):
    """Write the manifest's header line when the matter has no manifest; True when written."""
    if os.path.exists(manifest_path(root)):
        return False
    append(root, [])
    return True


def _is_tool_output(p):
    from .exhibit_check import _is_tool_output as tool_output     # a sidecar beside its PDF is krokai's, not evidence
    return tool_output(p)


def list_files(dirs, skip=()):
    """Every evidence file under `dirs`: any format, in name order; dot files and folders, Office lock files («~$»),
    Thumbs.db / desktop.ini / .DS_Store, krokai's temporary files and its own outputs (a sidecar) left out."""
    seen, out = set(), []
    for d in dirs:
        if not os.path.isdir(d):
            continue
        for dp, dns, fns in os.walk(d, onerror=walk_error):
            dns[:] = sorted(x for x in dns if not x.startswith(".") and x not in skip)
            for fn in sorted(fns):
                if (fn.startswith((".", "~$")) or fn.lower() in JUNK or fn.endswith(".krokai-tmp")
                        or fn == LABELS_MANIFEST):
                    continue
                p = os.path.join(dp, fn)
                k = os.path.normcase(os.path.abspath(p))
                if k in seen or _is_tool_output(p):
                    continue
                seen.add(k)
                out.append(p)
    return out


def _inside(p, dirs):
    k = os.path.normcase(os.path.abspath(p))
    for d in dirs:
        dk = os.path.normcase(os.path.abspath(d)).rstrip("\\/")
        if k == dk or k.startswith(dk + os.sep):
            return True
    return False


# ------------------------------------------------------------------------------------------------- reading the record
def read(root):
    """(events, problems): the events in file order and (line, reason) for each line that is no event; events is None
    when the matter has no manifest. A byte-order mark (an editor's save) is read past."""
    p = manifest_path(root)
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
            if ev.get("event") not in EVENTS or not isinstance(ev.get("path"), str) or not ev["path"].strip():
                # K403: a newer krokai may write an event this one does not know (`exhibit` reads so in 0.33.0) -
                # still red (this reading of the record is incomplete), but the line says to update, not to repair
                newer = isinstance(ev.get("event"), str) and ev["event"].isalpha() and isinstance(ev.get("path"), str)
                problems.append((n, "event «%s» is not one this krokai reads (written by %s) - update krokai before "
                                    "relying on this record; never edit the line" % (ev["event"], ev.get("by") or "?")
                                 if newer else "no event of %s with a path" % "/".join(EVENTS)))
                continue
            if not SHA_RE.fullmatch(str(ev.get("sha256") or "")):
                problems.append((n, "%s %s: no sha256" % (ev["event"], ev["path"])))
                continue
            ev["_line"] = n
            events.append(ev)
    return events, problems


def fold(events, root):
    """(live, deleted, problems): the files the record holds now ({key: entry}, an entry keeps the event that took it in
    - add or derive - and its current path), the deleted ones in order, and (line, reason) for an event that does not
    fit the ones before it."""
    live, deleted, problems = {}, [], []
    for ev in events or ():
        k = _key(ev["path"], root)
        kind = ev["event"]
        if kind in ("add", "derive"):
            if k in live:
                problems.append((ev["_line"], "%s: recorded already, line %d" % (ev["path"], live[k]["_line"])))
                continue
            live[k] = dict(ev, _first=ev["_line"])
        elif kind == "move":
            src = _key(str(ev.get("from") or ""), root)
            e = live.get(src)
            if e is None or e["sha256"] != ev["sha256"] or (k in live and k != src):
                problems.append((ev["_line"], "move %s -> %s: no recorded file of these bytes there"
                                 % (ev.get("from"), ev["path"])))
                continue
            del live[src]
            live[k] = dict(e, path=ev["path"], size=ev.get("size", e.get("size")),
                           mtime_ns=ev.get("mtime_ns", e.get("mtime_ns")), _line=ev["_line"],
                           moved_from=list(e.get("moved_from") or []) + [e["path"]])
        elif kind == "delete":
            e = live.get(k)
            if e is None or e["sha256"] != ev["sha256"]:
                problems.append((ev["_line"], "delete %s: no recorded file of these bytes there" % ev["path"]))
                continue
            del live[k]
            deleted.append(dict(e, why=ev.get("why") or "", deleted_at=ev.get("at") or "", _line=ev["_line"]))
        elif kind == "exhibit":                                          # K403: an id given, changed or taken away
            e = live.get(k)
            if e is None or e["sha256"] != ev["sha256"] or not isinstance(ev.get("exhibit"), str):
                problems.append((ev["_line"], "exhibit %s: no recorded file of these bytes there" % ev["path"]))
                continue
            live[k] = dict(e, exhibit=ev["exhibit"], exhibit_line=ev["_line"])
        elif kind == "language":                                         # K378d (D10): an original's language stated
            e = live.get(k)
            if (e is None or e["sha256"] != ev["sha256"] or e["event"] != "add" or not isinstance(ev.get("language"), str)
                    or not ev["language"].strip()):
                problems.append((ev["_line"], "language %s: no recorded original of these bytes there" % ev["path"]))
                continue
            live[k] = dict(e, language=ev["language"], language_line=ev["_line"], language_at=ev.get("at") or "")
        else:                                                           # an event `read` let through: none today
            problems.append((ev["_line"], "%s %s: not an event of this record" % (kind, ev["path"])))
    return live, deleted, problems


def exhibit_ids(live):
    """K403: {key: exhibit id} for every file the record holds an id for (`fold`'s `live`): its own (the `add` line's
    or the last `exhibit` event's), else - a derived file (a translation, a labelled copy, an OCR layer) - its
    original's, through the sha256 it names, as a file named «A-1 … EN.pdf» answers for A-1. An id taken away («»)
    stands for no id and stops the inheritance."""
    by_sha = {}
    for e in live.values():
        by_sha.setdefault(e.get("sha256"), []).append(e)

    def own(e, seen):
        if "exhibit" in e:
            return e["exhibit"] or ""
        if e["event"] != "derive":
            return ""
        for u in by_sha.get(e.get("of"), ()):
            if id(u) not in seen:
                got = own(u, seen | {id(u)})
                if got:
                    return got
        return ""
    out = {}
    for k, e in live.items():
        got = own(e, frozenset([id(e)]))
        if got:
            out[k] = got
    return out


def recorded_ids(cfg):
    """K403: {absolute path: exhibit id} - the files the evidence record gives an exhibit id, where each stands now:
    its recorded path, or - moved with no `move` line yet - the file under the exhibits folders with its bytes that
    the record does not hold. A matter with no record, or a record with no id, gives {} - every reader of exhibit ids
    then reads file names alone, as before K403. Compare paths through `os.path.normcase` (Windows)."""
    root = cfg.root
    events, _bad = read(root)
    if not events:
        return {}
    live, _deleted, _probs = fold(events, root)
    ids = exhibit_ids(live)
    if not ids:
        return {}
    where = _where(cfg, live, list(ids))
    return {where[k]: ids[k] for k in where}


def _where(cfg, live, keys):
    """{key: absolute path} for the record's entries `keys` (`fold`'s live keys, in that order): the recorded path when
    a file stands there, else - moved with no `move` line yet - the first file under the exhibits folders with the
    entry's bytes that the record does not hold and no earlier key took. An entry found nowhere is left out. One rule
    for `recorded_ids` (K403) and `companions` (K394c2): an exhibit's id and its companions follow the same file."""
    root = cfg.root
    out, gone = {}, []
    for k in keys:
        p = absp(live[k]["path"], root)
        if os.path.isfile(p):
            out[k] = p
        else:
            gone.append(k)
    if gone:
        dirs = [cfg.abs(d) for d in cfg["exhibits"] or ()]
        free = [p for p in list_files(dirs, tuple(cfg.get("skip_dirs") or ()))
                if os.path.normcase(os.path.abspath(p)) not in live]
        for k in gone:
            e = live[k]
            for p in free:
                try:
                    same = os.path.getsize(p) == e.get("size") and sha256_file(p) == e["sha256"]
                except OSError:
                    continue
                if same:
                    out[k] = os.path.abspath(p)
                    free.remove(p)
                    break
    return out


def companions(cfg):
    """🔴 K394c2 (K394b D4, «M3»): the files the evidence record DERIVES from a recorded file - a labelled copy, a
    translation, an OCR copy, an excerpt, a file unpacked from an archive, a capture's filing copy: every `derive`
    line, whatever its kind - and each translation's certificate file, where each stands now. `check-exhibits` reads
    them as companions of their original's exhibit, never as a second version of it or as a file without an id: on
    K394's probe (a synthetic EB-1A matter) it read 7 of 7 exhibit ids «DUPLICATE» - each original beside the copy
    `labels add` had made and the record had linked - and the translator's certificate «without an id».
    Returns {"derived": {absolute path: {"kind", "of" (the original's sha256), "parent" (its absolute path), "root"
    (the first file up the chain that is no derived file), "group"}}, "certificates": {absolute path: the
    translation's absolute path}, "inside": {translation's absolute path: its certificate pages («» - the whole
    file)}, "shown": {absolute path: its spelling in the record, relative to the matter}}. «group» is the key under
    which two derived files are two versions of one document - the same original, the same kind; «» for a file
    unpacked from an archive: an archive's members are different files. A derive line whose original left the record
    or is on disk nowhere is no companion - that file reads as before; a certificate is one only at its recorded
    path. A matter with no record gives empty maps, so every record-less matter reads as before K394c2."""
    out = {"derived": {}, "certificates": {}, "inside": {}, "shown": {}}
    root = cfg.root
    events, _bad = read(root)
    if not events:
        return out
    live, _deleted, _probs = fold(events, root)
    order = sorted(live, key=lambda k: live[k]["_first"])
    parents = {live[k].get("of") for k in order if live[k]["event"] == "derive"}
    if not parents:
        return out
    where = _where(cfg, live, [k for k in order if live[k]["event"] == "derive" or live[k]["sha256"] in parents])
    by_sha = {}
    for k in order:
        if k in where:
            by_sha.setdefault(live[k]["sha256"], k)              # the first located file of those bytes, line order

    def shown(p):
        out["shown"][p] = rel(p, root)
        return p

    for k in order:
        e = live[k]
        up = by_sha.get(e.get("of")) if e["event"] == "derive" and k in where else None
        if up is None or up == k:
            continue
        top, seen = up, {k, up}
        while live[top]["event"] == "derive":
            nxt = by_sha.get(live[top].get("of"))
            if nxt is None or nxt in seen:
                break
            top = nxt
            seen.add(top)
        kind = e.get("kind") or "other"
        p = shown(where[k])
        out["derived"][p] = {"kind": kind, "of": e.get("of"), "parent": shown(where[up]), "root": shown(where[top]),
                             "group": "" if kind == UNPACKED else "%s %s" % (e.get("of"), kind)}
        cert = e.get("certificate") if kind == "translation" else None
        if cert:
            cp = absp(cert, root)
            if os.path.normcase(cp) == os.path.normcase(p):
                out["inside"][p] = str(e.get("certificate_pages") or "")
            elif os.path.isfile(cp):
                out["certificates"][shown(cp)] = p
    return out


def provenance_codes(live):
    """K414: {key: the `PROVENANCE` word} for every file the record holds (`fold`'s `live`). An original: its origin. A
    derived file: its kind - unless the original it names (by sha256, up a chain of derived files) is an agent's or of
    unknown origin: then that origin, the words go back to that file. An original no longer in the record: «unknown».
    Several recorded files of the original's bytes: the best of their origins."""
    by_sha = {}
    for e in live.values():
        by_sha.setdefault(e.get("sha256"), []).append(e)

    def origin(e, seen):
        if e["event"] == "add":
            o = e.get("origin") or "unknown"
            return o if o in PROVENANCE else "unknown"
        ups = [u for u in by_sha.get(e.get("of"), ()) if id(u) not in seen]
        if not ups:
            return "unknown"
        return min((origin(u, seen | {id(u)}) for u in ups), key=PROVENANCE.index)

    def code(e, seen):
        o = origin(e, seen)
        if e["event"] == "add" or o in ("agent", "unknown"):
            return o
        kind = e.get("kind") or "other"
        if kind == UNPACKED and e.get("member_check") == SAME:
            # 🔴 K382e2: a zip member checked by its bytes IS bytes of its archive - it reads as the archive reads
            ups = [u for u in by_sha.get(e.get("of"), ()) if id(u) not in seen]
            if ups:
                return min((code(u, seen | {id(u)}) for u in ups), key=PROVENANCE.index)
        return kind if kind in PROVENANCE else "other"

    return {k: code(e, frozenset([id(e)])) for k, e in live.items()}


# K378e: a translator's certificate by its file name - the name's LAST word («A-6-letter-EN-certificate», «cert»), or a
# certificate of translation named so; never a bare «certificate» inside a name: «birth-certificate-EN» is a translation
CERT_NAME_RE = re.compile(r"(?i)(?:(?:^|[\s_.(-])(?:certificate|certification|cert)\s*$|certif\w*[\s_.-]+of[\s_.-]+"
                          r"translation|translation[\s_.-]+certif|translator)")


def unlinked(live, root, dirs):
    """🔴 K378e (K378b D11): the files the record holds as ORIGINALS (an `add` line) that read as translations - (1) a
    file under translations/, or (2) a file whose name reads a translation marker (`exhibit_ids.TRANSLATION_RE`) after
    an exhibit id another recorded original carries, by its line or its name («A-8-payslip-EN.txt» beside the original
    taken in with `--exhibit A-8`). Rows in line order: path, line, kind («translation», or «certificate» by
    `CERT_NAME_RE`), why, id, original - filled only when the id names exactly ONE recorded original outside
    translations/ (DS11, GL12) - and language_stated (the original's one language a person stated). Named, never
    linked: the command is a person's (`translations.unlinked_command`). D11's advisory case - a non-Latin and a
    mostly-Latin text under one id - is not read here: `evidence` reads the record and the names only (K378d)."""
    from .exhibit_check import name_id
    from .exhibit_ids import TRANSLATION_RE
    from .translations import stated, ENGLISH, NO_WORDS
    adds = sorted(((k, e) for k, e in live.items() if e["event"] == "add"), key=lambda kv: kv[1]["_first"])
    info = {}
    for k, e in adds:
        stem = os.path.splitext(os.path.basename(e["path"]))[0]
        got = name_id(stem)
        eid = (e["exhibit"] or "") if "exhibit" in e else (got[0] if got else "")   # an id taken away: no id (K403)
        info[k] = (eid, bool(TRANSLATION_RE.search(stem[got[2].end():] if got else stem)),
                   bool(CERT_NAME_RE.search(stem)), _layer_of(absp(e["path"], root), dirs) == "translations")
    by_id = {}
    for k, (eid, _m, _c, _u) in info.items():
        if eid:
            by_id.setdefault(eid, []).append(k)
    out = []
    for k, e in adds:
        eid, marked, cert, under = info[k]
        plain = [o for o in by_id.get(eid, ()) if o != k and not any(info[o][1:])]
        why = ["it stands under translations/"] if under else []
        if marked and plain:
            why.append("its name reads %s beside exhibit %s, whose original is recorded" % (
                "a translator's certificate" if cert else "a translation", eid))
        elif cert and under:
            why.append("its name reads a translator's certificate")
        if not why:
            continue
        orig = live[plain[0]] if len(plain) == 1 else None
        foreign = [c for c in stated(orig)[0] if c not in (ENGLISH, NO_WORDS)] if orig else []
        out.append({"path": e["path"], "line": e["_first"], "kind": "certificate" if cert else "translation",
                    "why": why, "id": eid, "original": orig["path"] if orig else "",
                    "language_stated": len(foreign) == 1})
    return out


# ------------------------------------------------------------------------------------------------------- the status
def scan(cfg, full=False):
    """The manifest against the disk - a dict that `check` keeps in result.json «evidence» and prints from. `full`
    re-hashes every recorded file; otherwise a file is hashed only when its size or modification time differs from its
    line (the module docstring says why)."""
    root = cfg.root
    dirs = [cfg.abs(d) for d in cfg["exhibits"]]
    skip = tuple(cfg.get("skip_dirs") or ())
    events, bad = read(root)
    files = list_files(dirs, skip)
    out = {"manifest": MANIFEST.replace(os.sep, "/"), "present": events is not None, "mode": "full" if full else "quick",
           "exhibit_dirs": [rel(d, root) for d in dirs], "dirs_on_disk": [rel(d, root) for d in dirs if os.path.isdir(d)],
           "files_on_disk": len(files), "recorded": 0, "ok": 0, "hashed": 0, "changed": [], "missing": [], "moved": [],
           "unrecorded": [], "derived_stale": [], "translations": [], "unpacked": [], "deleted": [], "facts_other_bytes": [],
           "problems": [], "origins": {}, "kinds": {}, "received_unstated": 0, "folders": {}, "intact": [],
           "provenance": {}, "exhibit_ids": {"recorded": 0, "conflicts": []}, "unlinked": [],
           "languages": {"originals": 0, "stated": 0, "not_stated": [], "by_folder": {}, "groups": []}}
    if events is None:
        out["unrecorded"] = [rel(p, root) for p in files]
        return out
    live, deleted, fold_bad = fold(events, root)
    out["problems"] = ["line %d: %s" % (n, why) for n, why in sorted(bad + fold_bad)]
    out["recorded"] = len(live)
    hashes = {}

    def sha(p):
        k = os.path.normcase(os.path.abspath(p))
        if k not in hashes:
            hashes[k] = sha256_file(p)
            out["hashed"] += 1
        return hashes[k]

    def state(e, p=None):
        """«ok», «changed» (with how it shows) or «missing» for an entry's file now."""
        p = p or absp(e["path"], root)
        if not os.path.isfile(p):
            return "missing", None
        st = os.stat(p)
        if not full and e.get("size") is not None and st.st_size != e["size"]:
            return "changed", "size %d, recorded %d" % (st.st_size, e["size"])
        if full or e.get("size") is None or st.st_mtime_ns != e.get("mtime_ns"):
            now = sha(p)
            if now != e["sha256"]:
                return "changed", "sha256 %s…, recorded %s…" % (_short(now), _short(e["sha256"]))
        return "ok", None

    states = {}
    for k, e in live.items():
        st, how = state(e)
        states[k] = st
        kind = e.get("kind") if e["event"] == "derive" else "original"
        out["kinds"][kind] = out["kinds"].get(kind, 0) + 1
        if e["event"] == "add":
            out["origins"][e.get("origin") or "unknown"] = out["origins"].get(e.get("origin") or "unknown", 0) + 1
            if not e.get("received"):
                out["received_unstated"] += 1
        folder = _folder(e["path"], out["exhibit_dirs"])
        out["folders"][folder] = out["folders"].get(folder, 0) + 1
        row = {"path": e["path"], "kind": kind, "line": e["_first"], "sha256": e["sha256"], "at": e.get("at") or ""}
        if st == "ok":
            out["ok"] += 1
        elif st == "changed":
            out["changed"].append(dict(row, how=how))
        else:
            out["missing"].append(row)
    from . import translations as T                 # K378c: one home for the certificates the record names (D6)
    certs = T.certificates(live, root)
    covered = set(live) | set(certs)
    unrec = [p for p in files if os.path.normcase(os.path.abspath(p)) not in covered]
    # a missing file whose bytes stand at a path the record does not hold: moved or renamed (an id added to its name)
    if out["missing"] and unrec:
        sizes = {}
        for p in unrec:
            try:
                sizes.setdefault(os.path.getsize(p), []).append(p)
            except OSError:
                continue
        for row in list(out["missing"]):
            e = live[_key(row["path"], root)]
            for p in sizes.get(e.get("size"), ()):
                if p in unrec and sha(p) == e["sha256"]:
                    out["missing"].remove(row)
                    out["moved"].append(dict(row, to=rel(p, root)))
                    unrec.remove(p)
                    break
    out["unrecorded"] = [rel(p, root) for p in unrec]
    # 🔴 K388: the recorded files whose bytes are the bytes their line took in (a file moved with its bytes counts at its
    # new path) - the one list the filing decision lets an exhibit's clean answer rest on (`decision.exhibit_answer`).
    # A positive list: a file this scan never looked at (a skipped folder) is in no list and so never «intact».
    out["intact"] = sorted([live[k]["path"] for k in live if states.get(k) == "ok"] + [r["to"] for r in out["moved"]])
    # 🔴 K414: what each «intact» file is (`PROVENANCE`) - the filing decision says what its passes rest on
    codes = provenance_codes(live)
    out["provenance"] = {live[k]["path"]: codes[k] for k in live if states.get(k) == "ok"}
    for r in out["moved"]:
        out["provenance"][r["to"]] = codes.get(_key(r["path"], root), "unknown")
    originals = {}
    for k, e in live.items():
        originals.setdefault(e["sha256"], []).append(k)
    for k, e in live.items():
        if e["event"] != "derive":
            continue
        ks = originals.get(e.get("of") or "", [])
        why = None
        if not ks:
            why = "its original (sha256 %s…, %s) is not in the record now" % (_short(e.get("of")), e.get("of_path"))
        elif all(states.get(o) != "ok" for o in ks):
            why = "its original %s is %s" % (live[ks[0]]["path"], states.get(ks[0]))
        if why:
            out["derived_stale"].append({"path": e["path"], "kind": e.get("kind"), "why": why})
        if e.get("kind") == UNPACKED:                   # K382e2 (D4): the archive it came out of, and what was checked
            out["unpacked"].append({"path": e["path"], "archive": live[ks[0]]["path"] if ks else e.get("of_path"),
                                    "format": e.get("archive_format") or "", "member": e.get("member") or "",
                                    "check": e.get("member_check") or "not stated", "line": e["_first"]})
        if e.get("kind") == "translation":
            # 🔴 K378c: the certificate's state from ONE function (`requests` reads it too - K378b V2), and what krokai
            # read in its words and in the translation's (D3, D4) - a reading list, never the exit code
            cert = e.get("certificate")
            got = T.reading(e, root, getattr(cfg, "cache", None), sha=sha)
            row = {"path": e["path"], "original": live[ks[0]]["path"] if ks else e.get("of_path"),
                   "language": e.get("language") or "", "certificate": cert or "", "line": e["_first"],
                   # K378d (D10): what a person stated of the original - a derive line of another language is named
                   "original_language": ",".join(T.stated(live[ks[0]])[0]) if ks else "",
                   # K378f (D12): what a person stated of the translation itself - «» = not stated, never «full»
                   "scope": str(e.get("scope") or "").strip(), "omitted": str(e.get("omitted") or "").strip(),
                   "method": str(e.get("method") or "").strip()}
            row.update(got)
            if cert:
                ck = _key(cert, root)
                row["shared"] = len(certs.get(ck) or ())
                if row["shared"] > 1 and got["certificate_state"] == "ok":
                    row["first_line"] = T.first_line(absp(cert, root), getattr(cfg, "cache", None))
            out["translations"].append(row)
    out["deleted"] = [{"path": e["path"], "kind": e.get("kind") if e["event"] == "derive" else "original",
                       "why": e.get("why") or "", "at": e.get("deleted_at") or ""} for e in deleted]
    # K375: the pages `krokai capture` kept - where each was read and when; the dates its own markup states. K375d
    # (B15, three voices): the address asked beside the final one - after a redirect the cited address was gone from
    # the listing - and each date with its role («published 2026-03-04»), the dates of other things on the page counted
    out["captures"] = [{"path": e["path"], "url": e.get("final_url") or e.get("url") or "",
                        "asked": e.get("url") if e.get("url") and e.get("final_url")
                        and e.get("url") != e.get("final_url") else "",
                        "at": e.get("captured_at") or e.get("at") or "", "state": states.get(k, ""),
                        "page_dates": sorted({"%s %s" % (d.get("role") or "stated", d.get("date"))
                                              for d in (e.get("page_dates") or [])
                                              if isinstance(d, dict) and d.get("date")}),
                        "other_dates": len(e.get("other_dates") or []) if isinstance(e.get("other_dates"), list)
                        else 0,
                        "kept_short": e.get("kept_short") is True,
                        # K383: its filing copies (the address and the time on every page) - the file to file
                        "copies": [{"path": d["path"], "format": d.get("format") or "", "pages": d.get("pages"),
                                    "checked": d.get("checked") is True, "state": states.get(dk, "")}
                                   for dk, d in sorted(live.items(), key=lambda kv: kv[1]["_first"])
                                   if d["event"] == "derive" and d.get("kind") == FILING
                                   and d.get("of") == e["sha256"]
                                   # its pages carry THIS capture's time: two captures of the same bytes (the page
                                   # read twice, unchanged) each list only their own copies (K383, the suite's pin)
                                   and (d.get("read_at") == e.get("captured_at") if d.get("read_at")
                                        else d.get("of_path") == e["path"])]}
                       for k, e in sorted(live.items(), key=lambda kv: kv[1]["_first"])
                       if e["event"] == "add" and e.get("origin") == CAPTURE]
    out["facts_other_bytes"] = _facts_agree(cfg, live)
    out["exhibit_ids"] = _id_state(cfg)
    # 🔴 K378e (D11): originals that read as translations - named with the command, never linked by krokai
    out["unlinked"] = unlinked(live, root, dirs)
    unl = {_key(r["path"], root) for r in out["unlinked"]}
    # 🔴 K378d (D10): the originals whose language no person stated - counted per folder - and the statements grouped
    # by the moment their command wrote them, so a bulk «en» over forty files reads as ONE command (an agent's loop).
    # K378e: a file read as a translation is asked to be recorded as one, never its language
    lang, groups = out["languages"], {}
    for e in sorted(live.values(), key=lambda x: x["_first"]):
        if e["event"] != "add" or e.get("notice") or _key(e["path"], root) in unl:   # K310h: a notice is no client document
            continue
        lang["originals"] += 1
        codes, _line, at = T.stated(e)
        if not codes:
            lang["not_stated"].append(e["path"])
            f = _folder(e["path"], out["exhibit_dirs"])
            lang["by_folder"][f] = lang["by_folder"].get(f, 0) + 1
            continue
        lang["stated"] += 1
        g = groups.setdefault(at, {"at": at, "files": 0, "codes": {}})
        g["files"] += 1
        g["codes"][",".join(codes)] = g["codes"].get(",".join(codes), 0) + 1
    lang["groups"] = sorted(groups.values(), key=lambda x: x["at"])
    return out


def _id_state(cfg):
    """K403: how many files the record gives an exhibit id, and the files whose NAME reads another id than their
    record (`exhibit_check.with_recorded`: such a file answers for neither until one changes)."""
    rec = recorded_ids(cfg)
    if not rec:
        return {"recorded": 0, "conflicts": []}
    from .exhibit_check import scan_exhibit_dir, with_recorded
    conflicts = []
    for d in cfg["exhibits"] or ():
        a = cfg.abs(d)
        if os.path.isdir(a):
            files, probs = scan_exhibit_dir(a)
            _f, _p, clash = with_recorded(files, probs, rec, a)
            conflicts += [{"path": rel(p, cfg.root), "recorded": r, "name": n} for p, r, n in clash]
    return {"recorded": len(rec), "conflicts": conflicts}


def _folder(path, dirs):
    """The layer (or other folder) a recorded path stands in: its first folder under the exhibits folder that holds it."""
    p = path.replace("\\", "/")
    for d in sorted(dirs, key=len, reverse=True):
        d = d.rstrip("/")
        if p.startswith(d + "/"):
            rest = p[len(d) + 1:]
            return rest.split("/", 1)[0] if "/" in rest else "(top)"
    return "(outside)"


def _facts_agree(cfg, live):
    """Facts of the fact bank sliced from a recorded file whose bytes then differed from its manifest line: the bank
    records the sha256 it sliced from (K046), the manifest the one taken in - two records of one file must agree."""
    from .factbank import read_bank                      # K403: the format's reader, not the `facts` command
    try:
        bank = read_bank(cfg.abs(cfg["fact_bank"])) or {}
    except Exception:                                    # noqa: BLE001 - a bank it cannot read is `facts`' to report
        return []
    out = []
    for fid in sorted(bank):
        fe = bank[fid]
        f, s = fe.get("file"), (fe.get("sha256") or "").strip().lower()
        e = live.get(_key(f, cfg.root)) if f else None
        if e and SHA_RE.fullmatch(s) and s != e["sha256"]:
            out.append({"fact": fid, "path": e["path"], "fact_sha256": s, "recorded_sha256": e["sha256"]})
    return out


def red_count(s):
    """Changed or missing ORIGINALS and damaged lines - what reads red; a derived file's change reads yellow."""
    if not s or not s.get("present"):
        return 0
    return (sum(1 for r in s["changed"] if r["kind"] == "original")
            + sum(1 for r in s["missing"] if r["kind"] == "original") + len(s["problems"]))


# ------------------------------------------------------------------------------------------------------ the console
def _more(rows, cap=CAP):
    return ["   … and %d more" % (len(rows) - cap)] if len(rows) > cap else []


def console_lines(s):
    """`check`'s advisory lines: only what is wrong or missing - a clean manifest prints nothing (result.json keeps the
    counts)."""
    if not s or s.get("error"):
        return []
    if not s["present"]:
        if not s["files_on_disk"]:
            return []
        return ["🟡 EVIDENCE MANIFEST: none (%s) - %d file(s) under %s carry no intake record (sha256, origin, date "
                "received), so a changed or deleted original cannot be told: `krokai evidence add <folder or file> "
                "--origin client|third-party|agent|unknown --apply` records them as they are today."
                % (s["manifest"], s["files_on_disk"], ", ".join(s["dirs_on_disk"]) or "the exhibits folders")]
    out = []
    red = red_count(s)
    if red:
        parts = []
        n_ch = sum(1 for r in s["changed"] if r["kind"] == "original")
        n_mi = sum(1 for r in s["missing"] if r["kind"] == "original")
        if n_ch:
            parts.append("%d original(s) CHANGED since intake (%s)"
                         % (n_ch, "; ".join(r["path"] for r in s["changed"] if r["kind"] == "original")[:300]))
        if n_mi:
            parts.append("%d original(s) MISSING with no deletion line" % n_mi)
        if s["problems"]:
            parts.append("%d damaged manifest line(s)" % len(s["problems"]))
        out.append("🔴 EVIDENCE: %s - `krokai evidence` re-hashes every file and names them." % ", ".join(parts))
    amber = []
    if s["moved"]:
        amber.append("%d moved or renamed (the same bytes at another path)" % len(s["moved"]))
    if s["unrecorded"]:
        amber.append("%d file(s) with no intake line" % len(s["unrecorded"]))
    n_der = (sum(1 for r in s["changed"] + s["missing"] if r["kind"] != "original") + len(s["derived_stale"]))
    if n_der:
        amber.append("%d derived file(s) not as recorded" % n_der)
    if s["facts_other_bytes"]:
        amber.append("%d fact(s) sliced from bytes other than the intake's" % len(s["facts_other_bytes"]))
    clash = (s.get("exhibit_ids") or {}).get("conflicts") or []
    if clash:
        amber.append("%d file(s) whose recorded exhibit id and file name disagree (each answers for neither)"
                     % len(clash))
    if amber:
        out.append("🟡 EVIDENCE: %s - `krokai evidence` lists them." % ", ".join(amber))
    return out


def report_md(s):
    """REPORT.md's section - empty when the manifest has nothing to say."""
    lines = console_lines(s)
    from .translations import report_md as tr_md
    tmd = tr_md(s.get("translations"))                              # K378c (D7): «## Translations», even when
    if not lines:                                                   # the manifest itself has nothing to say
        return tmd
    md = ["## Evidence manifest", "", "%s, %d file(s) recorded, %d under the exhibits folders; sizes and times compared "
          "(`krokai evidence` re-hashes every file)." % (s["manifest"], s["recorded"], s["files_on_disk"]), ""]
    md += ["* %s" % ln for ln in lines]
    for title, rows in (("Changed since intake", s["changed"]), ("Missing, no deletion line", s["missing"])):
        if rows:
            md += ["", "%s:" % title] + ["* `%s` (%s, line %d)%s" % (r["path"], r["kind"], r["line"],
                                                                     " - %s" % r["how"] if r.get("how") else "")
                                         for r in rows]
    return md + [""] + tmd


def status(cfg, as_json=False, printer=print):
    """`krokai evidence`: the record against the disk, every recorded file re-hashed. Exit 1 when a recorded original
    changed or is gone with no deletion line, or a manifest line is damaged."""
    s = scan(cfg, full=True)
    if as_json:
        printer(json.dumps(s, ensure_ascii=False, indent=1))
        return 1 if red_count(s) else 0
    say = printer
    say("krokai evidence - the intake record %s · exhibits folders: %s"
        % (s["manifest"], ", ".join(s["exhibit_dirs"]) or "(none in casefile.json «exhibits»)"))
    missing_dirs = [d for d in s["exhibit_dirs"] if d not in s["dirs_on_disk"]]
    if missing_dirs:
        say("   not on disk: %s - `krokai init` makes the exhibits folder in a new matter" % ", ".join(missing_dirs))
    if not s["present"]:
        say("🟡 no intake record yet - %d file(s) under the exhibits folders carry no sha256, origin or date received."
            % s["files_on_disk"])
        for p in s["unrecorded"][:CAP]:
            say("   %s" % p)
        for ln in _more(s["unrecorded"]):
            say(ln)
        say("   record them: krokai evidence add <folder or file> --origin client|third-party|agent|unknown "
            "[--received YYYY-MM-DD] --apply")
        say("   (registered now, a file's hash proves its bytes from today on - not from the day it arrived)")
        return 0
    say("%d file(s) recorded: %s · every one re-hashed now (%d read)"
        % (s["recorded"], ", ".join("%s %d" % kv for kv in sorted(s["kinds"].items())) or "none", s["hashed"]))
    if s["origins"]:
        say("   originals by origin: %s · date received not stated: %d"
            % (", ".join("%s %d" % kv for kv in sorted(s["origins"].items())), s["received_unstated"]))
    if s["folders"]:
        say("   by folder: %s" % " · ".join("%s %d" % kv for kv in sorted(s["folders"].items())))
    if (s.get("exhibit_ids") or {}).get("recorded"):
        say("   exhibit ids the record gives: %d file(s) - each answers for its id whatever its name"
            % s["exhibit_ids"]["recorded"])
    lang = s.get("languages") or {}
    if lang.get("originals"):                     # K378d (D10): a person states each original's language
        say("   language stated for %d of %d original(s)%s" % (
            lang["stated"], lang["originals"], " · not stated: %s - `krokai evidence text` lists them; a person "
            "who read the page states it: krokai evidence add <file or folder> --language <code> --apply" % " · ".join(
                "%s %d" % kv for kv in sorted(lang["by_folder"].items())) if lang["not_stated"] else ""))
        if lang["groups"]:
            say("   the statements, by the command that wrote them: %s%s" % (" · ".join(
                "%s %d file(s): %s" % (g["at"] or "?", g["files"], ", ".join("%s %d" % kv for kv in sorted(
                    g["codes"].items()))) for g in lang["groups"][:CAP]), " · … and %d more" % (
                len(lang["groups"]) - CAP) if len(lang["groups"]) > CAP else ""))
    for n_why in s["problems"]:
        say("🔴 DAMAGED manifest %s - nothing else was changed; repair or remove that line by hand" % n_why)
    sections = (
        ("🔴", "CHANGED since intake", [r for r in s["changed"] if r["kind"] == "original"],
         "an original must keep its bytes: restore it from the copy you received, or record its removal (`krokai "
         "evidence delete`) and take the new file in as a new one"),
        ("🔴", "MISSING, no deletion line", [r for r in s["missing"] if r["kind"] == "original"],
         "put it back, or record why it went: krokai evidence delete \"<path>\" --why \"…\" --apply"),
        ("🟡", "MOVED or renamed - the same bytes stand at another path", s["moved"],
         "record the new place: krokai evidence add \"<new path>\" --apply (origin and dates carry over)"),
        ("🟡", "DERIVED files not as recorded",
         [r for r in s["changed"] + s["missing"] if r["kind"] != "original"] + s["derived_stale"],
         "record the new derived file again (`krokai evidence derive <file> --from <original> --kind <kind> "
         "--re-record --apply` takes its line back; the file stays), or its removal"),
        ("🟡", "FACTS sliced from bytes other than the intake's", s["facts_other_bytes"],
         "the fact bank's sha256 and the manifest's differ for the same file - read which copy the fact came from"),
        ("🟡", "NOT RECORDED - files with no intake line", [{"path": p} for p in s["unrecorded"]],
         "krokai evidence add <file> --origin client|third-party|agent|unknown [--received YYYY-MM-DD] --apply"),
        ("🟡", "EXHIBIT ID - the record and the file name disagree; each file answers for neither id",
         [{"path": c["path"], "why": "the record: %s, its name: %s" % (c["recorded"], c["name"])}
          for c in (s.get("exhibit_ids") or {}).get("conflicts") or []],
         "give the file its id again (krokai evidence add <file> --exhibit <id> --apply), or rename it"),
    )
    for mark, title, rows, do in sections:
        if not rows:
            continue
        say("%s %s - %d:" % (mark, title, len(rows)))
        for r in rows[:CAP]:
            say("   %s" % _row_text(r))
        for ln in _more(rows):
            say(ln)
        say("   what to do: %s" % do)
    if s.get("unlinked"):                                # K378e (D11): named with the command, never linked by krokai
        from .translations import UNLINKED_TITLE, UNLINKED_NOTE, unlinked_text
        say("🟡 %s - %d (%s):" % (UNLINKED_TITLE, len(s["unlinked"]), UNLINKED_NOTE))
        for r in s["unlinked"][:CAP]:
            say("   %s - %s" % (r["path"], unlinked_text(r)))
        for ln in _more(s["unlinked"]):
            say(ln)
    if s["translations"]:
        say("TRANSLATIONS - %d:" % len(s["translations"]))
        from .translations import cert_cell, made_cell, made_notes
        for t in s["translations"][:CAP]:
            ol = t.get("original_language") or ""              # K378d (D10): the original's stated language
            other = (set(t["language"].lower().split(",")) - set(ol.split(","))) if ol and t["language"] else ()
            say("   %s -> %s (language %s%s; %s; %s)" % (t["original"], t["path"], t["language"] or "not stated",
                                                         " - the original's language is stated as %s" % ol if other
                                                         else "", made_cell(t), cert_cell(t)))
        for ln in _more(s["translations"]):
            say(ln)
        for n in made_notes(s["translations"]):                 # K378f (D12): the source words, once per list
            say("   " + n)
    if s.get("unpacked"):                       # K382e2 (D4): files taken out of an archive - a zip member checked
        rest = [u for u in s["unpacked"] if u["check"] != SAME]
        say("UNPACKED from archives - %d: %d the same bytes as a member of their zip%s" % (
            len(s["unpacked"]), len(s["unpacked"]) - len(rest), "; %d NOT verified:" % len(rest) if rest else ""))
        for u in rest[:CAP]:
            say("   %s <- %s · %s - nothing ties these bytes to the archive but a person's word" % (
                u["path"], u["archive"], u["check"]))
        for ln in _more(rest):
            say(ln)
    if s.get("captures"):
        say("CAPTURED web pages - %d (`krokai capture`: the address and the moment it was read; a page may have "
            "changed since):" % len(s["captures"]))
        for c in s["captures"][:CAP]:
            # K375c (B11): the address is the server's words - an agent reads this listing (ocmimo26flashgo)
            say("   %s · %s%s · read %s · the page's markup states %s%s%s" % (
                clean(c["path"], 300), clean(c["url"], 300),
                " (asked %s)" % clean(c["asked"], 300) if c.get("asked") else "", clean(c["at"], 40) or "?",
                clean(", ".join(map(str, c["page_dates"])), 160) or "no date of its own",
                " (+ %d date(s) of other things on it)" % c["other_dates"] if c.get("other_dates") else "",
                " · kept under the text floor on request (--keep-short)" if c.get("kept_short") else ""))
            # K383: the file to file - a printout of the .html shows the file's own path, not the web address
            for cp in c.get("copies") or []:
                say("      filing copy: %s · %s%s" % (clean(cp["path"], 300), "PDF, %s page(s), the address and the "
                                                     "time on every page" % (cp["pages"] or "?") if cp["format"] == "pdf"
                                                     and cp["checked"] else "PDF, not checked" if cp["format"] == "pdf"
                                                     else "static copy to print (no PDF)",
                                                     "" if cp["state"] == "ok" else " · %s" % cp["state"]))
            if not c.get("copies"):
                say("      no filing copy - file none of the .html's printouts: `krokai capture --filing-copy %s`"
                    % clean(c["path"], 300))
        for ln in _more(s["captures"]):
            say(ln)
    if s["deleted"]:
        say("DELETED - %d (each with its line):" % len(s["deleted"]))
        for d in s["deleted"][:CAP]:
            say("   %s (%s) · %s · %s" % (d["path"], d["kind"], d["at"] or "?", d["why"]))
        for ln in _more(s["deleted"]):
            say(ln)
    red = red_count(s)
    amber = (s["moved"] or s["unrecorded"] or s["derived_stale"] or s["facts_other_bytes"]
             or (s.get("exhibit_ids") or {}).get("conflicts")
             or any(r["kind"] != "original" for r in s["changed"] + s["missing"])
             or any(t.get("certificate_state") in ("changed", "missing") for t in s["translations"]))   # K378c
    say("%s %d of %d recorded file(s) as recorded at intake. A sha256 proves the bytes are the ones recorded - never that "
        "a document is genuine." % ("🔴" if red else "🟡" if amber else "✅", s["ok"], s["recorded"]))
    return 1 if red else 0


def _row_text(r):
    if "fact" in r:
        return "%s from %s - sliced from sha256 %s…, recorded %s…" % (r["fact"], r["path"], _short(r["fact_sha256"]),
                                                                      _short(r["recorded_sha256"]))
    if "to" in r:
        return "%s -> %s" % (r["path"], r["to"])
    bits = [r.get("kind")] if r.get("kind") else []
    if r.get("line"):
        bits.append("line %d" % r["line"])
    if r.get("how"):
        bits.append(r["how"])
    if r.get("why"):
        bits.append(r["why"])
    return "%s%s" % (r["path"], " (%s)" % ", ".join(bits) if bits else "")


# ------------------------------------------------------------------------------------------------------ writing lines
def append(root, events):
    """Append `events` (the header first, when the file is new) - one JSON line each, the file synced before it
    returns. A last line a crash left without its line end gets one first, so no two events share a line."""
    p = manifest_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    lead, lines = "", []
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        lines.append(json.dumps(HEADER, ensure_ascii=False))
    else:
        with open(p, "rb") as fh:
            fh.seek(-1, os.SEEK_END)
            if fh.read() != b"\n":                     # the last byte: read to the end from one before it
                lead = "\n"
    lines += [json.dumps({k: v for k, v in e.items() if not k.startswith("_") and v is not None}, ensure_ascii=False)
              for e in events]
    with io.open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(lead + "".join(ln + "\n" for ln in lines))
        fh.flush()
        os.fsync(fh.fileno())


def _targets(paths, dirs, skip, root):
    """[(absolute path, refusal or None)] for the arguments of `add`: a file as named, a folder walked (only its files
    under an exhibits folder are kept)."""
    out, seen = [], set()

    def put(p, why):
        k = os.path.normcase(os.path.abspath(p))
        if k not in seen:
            seen.add(k)
            out.append((os.path.abspath(p), why))
    notices = [os.path.join(root, NOTICES_DIR)]
    for a in paths:
        p = os.path.abspath(a)
        if _inside(p, notices):                  # K310h: a received notice is no exhibit - its own command takes it in
            put(p, NOTICE_WHY)
            continue
        if os.path.isdir(p):
            inner = [f for f in list_files([p], skip) if _inside(f, dirs) and not _inside(f, notices)]
            if not inner and not _inside(p, dirs):
                put(p, "a folder outside every exhibits folder (casefile.json «exhibits»: %s)"
                    % ", ".join(rel(d, root) for d in dirs))
            for f in inner:
                put(f, None)
        elif os.path.isfile(p):
            if not _inside(p, dirs):
                put(p, "outside every exhibits folder (casefile.json «exhibits»: %s) - put it under an exhibits "
                       "folder (a layer: %s) first, or name its folder in «exhibits»"
                    % (", ".join(rel(d, root) for d in dirs), ", ".join(n for n, _w in LAYERS)))
            elif _is_tool_output(p):
                put(p, "krokai's own output (a sidecar or a report), not evidence")
            else:
                put(p, None)
        else:
            put(p, "no such file or folder")
    return out


def _date_ok(s):
    if not DATE_RE.fullmatch(s or ""):
        return False
    try:
        d = datetime.date(*map(int, s.split("-")))
    except ValueError:
        return False
    return d <= datetime.datetime.now(datetime.timezone.utc).date() + datetime.timedelta(days=1)


def _finish(root, new, refused, apply, printer):
    if new and apply:
        append(root, new)
        printer("recorded %d line(s) in %s" % (len(new), MANIFEST.replace(os.sep, "/")))
    elif new:
        printer("dry run - nothing written: run again with --apply to record %d line(s) in %s"
                % (len(new), MANIFEST.replace(os.sep, "/")))
    if refused:
        printer("🔴 %d refused - nothing was recorded for them" % refused)
    return 1 if refused else 0


def _exhibit_arg(exhibit, printer):
    """(the id to record, or «» to take one away) for `--exhibit`, or None after a refusal line."""
    if exhibit.strip().lower() == NONE_ID:
        return ""
    from .exhibit_check import id_of
    eid = id_of(exhibit.strip())
    if not eid:
        printer("🔴 --exhibit takes the exhibit id the petition cites the file by (A-1, B-12, 12) - or «none» to take "
                "a recorded id away: %r is no exhibit id" % exhibit)
    return eid


def _layer_of(p, dirs):
    """The layer folder (`LAYERS`) a file stands in under an exhibits folder, or None."""
    for d in dirs:
        try:
            first = os.path.relpath(p, d).replace(os.sep, "/").split("/", 1)[0]
        except ValueError:
            continue
        if not first.startswith("..") and first in dict(LAYERS):
            return first
    return None


def fact_layers(cfg, files):
    """K379c: {a fact bank entry's `File:` path: (layer, via)} - `fact_sources` without the translation's words."""
    return {f: v[:2] for f, v in fact_sources(cfg, files).items()}


def fact_sources(cfg, files):
    """K378g (K378b D13): `fact_layers`' pair and, for a file the record holds as a TRANSLATION, the leaf's words about it
    (`translations.fact_translation`: its original, its certificate's record state, what a person stated) - whatever
    the layer: {path: (layer, via, translation dict or None)}. Only a translation's certificate is hashed (once).
    K379c: {a fact bank entry's `File:` path: (the layer folder (`LAYERS`) whose words its slice is, or None; for a
    derived file (its kind, its root original's path), else None)} - read ONCE per call from the folders and the
    evidence record (K379b D1, D6, D8):
    - the folder the path names, by `_layer_of`'s rule. A statement moved out of client-statements/ leaves the entry's
      path behind, and the fact reads SLICE_GONE until it is sliced again (`facts._slice_state`) - a move cannot quietly
      change what a fact rests on;
    - a file the record holds as DERIVED (a translation, an OCR layer, a labelled copy, an excerpt) carries its
      original's words: it takes the folder of its ROOT original - by the sha256 each derive line names (`of`), where
      that original stands now; originals of one sha256 in different folders, or none left in the record -> None;
    - translations/ is never a layer of its own: a translation with no derive line (or a matter with no record) -> None.
    None says «not read from a folder» - never the client's own words, never cleared. Who HANDED a file in (`--origin`,
    PROVENANCE) plays no part: an award certificate the client sent stays an official document (K418). Nothing else is
    re-hashed (a matter on a synced drive - K379b D6)."""
    root = cfg.root
    dirs = [cfg.abs(d) for d in cfg.get("exhibits") or ()]
    events, _bad = read(root)
    live = fold(events, root)[0] if events else {}
    by_sha = {}
    for e in live.values():
        by_sha.setdefault(e.get("sha256"), []).append(e)

    def folder(p):
        got = _layer_of(absp(p, root), dirs)
        return None if got == "translations" else got

    def root_of(e, seen):                                     # (layer, path) of the original a file's words go back to
        if e["event"] != "derive":
            return folder(e["path"]), e["path"]
        got = sorted({root_of(u, seen | {id(u)}) for u in by_sha.get(e.get("of"), ()) if id(u) not in seen},
                     key=lambda x: (x[0] or "", x[1] or ""))
        return got[0] if got and len({g[0] for g in got}) == 1 else (None, None)

    from . import translations as T
    out = {}
    for f in files:
        if f and f not in out:
            e = live.get(_key(f, root))
            if e is None or e["event"] != "derive":
                out[f] = (folder(f if e is None else e["path"]), None, None)
            else:
                lay, orig = root_of(e, frozenset([id(e)]))
                out[f] = (lay, (e.get("kind") or "other", orig) if lay else None,
                          T.fact_translation(e, root, live) if e.get("kind") == "translation" else None)
    return out


def add(cfg, paths, origin=None, received=None, source=None, apply=False, printer=print, exhibit=None, language=None):
    """`krokai evidence add`: take files in - their sha256, size, origin, the day received, the source. A file whose
    bytes a recorded file had at a path that is gone is recorded as MOVED (origin and dates carry over). `exhibit`
    (K403) gives ONE file its exhibit id: on its `add` line when the file is new to the record, as an `exhibit` line
    when it is recorded already («none» takes a recorded id away). `language` (K378d, D10) is a person's statement of
    the language of each ORIGINAL named - a folder too: on its `add` line, or a `language` line for a file recorded
    already (the last one counts; `translations.parse_codes` checks the codes). Dry-run unless `apply`. Exit 1 when any
    file was refused."""
    root = cfg.root
    if origin == CAPTURE:
        printer("🔴 --origin capture is written by `krokai capture` alone, with the page's address and time - a file "
                "saved by hand is «agent» or «client»")
        return 2
    if received is not None and not _date_ok(received):
        printer("🔴 --received takes the day the file came in as YYYY-MM-DD, not later than today: %r" % received)
        return 2
    eid = None
    if exhibit is not None:
        eid = _exhibit_arg(exhibit, printer)
        if eid is None:
            return 2
    spoken = None
    if language is not None:
        from .translations import parse_codes
        codes, why = parse_codes(language)
        if codes is None:
            printer("🔴 --language: %s" % why)
            return 2
        spoken = ",".join(codes)
    dirs = [cfg.abs(d) for d in cfg["exhibits"]]
    if not dirs:
        printer("🔴 casefile.json «exhibits» names no folder - evidence is recorded only under an exhibits folder")
        return 2
    events, bad = read(root)
    if bad:
        newer = [w for _n, w in bad if "update krokai" in w]
        printer("🔴 the manifest holds %d line(s) a newer krokai wrote (`krokai evidence` names them) - update krokai "
                "before adding" % len(newer) if newer else "🔴 the manifest has %d damaged line(s) (`krokai evidence` "
                "names them) - repair them before adding" % len(bad))
        return 1
    live, _deleted, _probs = fold(events or [], root)
    ids_now = exhibit_ids(live)
    by_sha = {}
    for e in live.values():
        by_sha.setdefault(e["sha256"], []).append(e)
    new, refused, now = [], 0, _now()
    targets = _targets(paths, dirs, tuple(cfg.get("skip_dirs") or ()), root)
    if not targets:
        printer("nothing to take in: no evidence file under %s" % ", ".join(paths))
        return 0
    if eid is not None and len(targets) != 1:
        printer("🔴 --exhibit gives ONE file its id: %d files were named (a folder is walked) - name each file with its "
                "own id" % len(targets))
        return 2

    def give(r, k, h, at_path):
        """An `exhibit` line when the id asked differs from the one the record gives the file now."""
        was = ids_now.get(k, "")
        if eid == was:
            printer("   %s - %s" % (r, "exhibit %s already" % eid if eid else "no exhibit id to take away"))
            return
        new.append({"event": "exhibit", "path": at_path, "sha256": h, "exhibit": eid, "at": now, "by": _by()})
        printer("   %s - %s exhibit %s%s" % (r, "giving it" if apply else "would give it", eid,
                                             " (was %s)" % was if was else "") if eid else
                "   %s - %s exhibit id %s: its file name is read again" % (r, "taking away" if apply
                                                                         else "would take away", was))

    def say(r, e, h, at_path):
        """K378d (D10): a `language` line when the statement differs from the one the record holds now; False when the
        file is a derived one - passed over, never refused: a folder holds translations beside their originals."""
        if e["event"] != "add":
            printer("   %s - a derived file (%s), passed over: the language it was made FROM stands on its derive line"
                    % (r, e.get("kind") or "derived"))
            return False
        was = e.get("language") or ""
        if was == spoken:
            printer("   %s - language %s already (line %d)" % (r, spoken, e.get("language_line") or e["_first"]))
            return True
        new.append({"event": "language", "path": at_path, "sha256": h, "language": spoken, "at": now, "by": _by()})
        printer("   %s - %s language %s%s" % (r, "stating" if apply else "would state", spoken,
                                              " (was %s)" % was if was else ""))
        return True
    third = 0
    for p, why in targets:
        r = rel(p, root)
        if why:
            printer("🔴 %s - %s" % (r, why))
            refused += 1
            continue
        k = os.path.normcase(p)
        h, st = sha256_file(p), os.stat(p)
        e = live.get(k)
        if e is not None:
            if e["sha256"] == h:
                printer("   %s - recorded already (line %d, sha256 %s…)" % (r, e["_first"], _short(h)))
                if eid is not None:
                    give(r, k, h, e["path"])
                if spoken is not None:
                    say(r, e, h, e["path"])
            else:
                printer("🔴 %s - CHANGED since its line %d (sha256 %s… recorded, %s… now): restore the bytes you "
                        "received, or record its removal (`krokai evidence delete`) and take the new file in as a new one"
                        % (r, e["_first"], _short(e["sha256"]), _short(h)))
                refused += 1
            continue
        gone = [x for x in by_sha.get(h, ()) if x.get("_line") and not os.path.isfile(absp(x["path"], root))]
        if gone:
            x = gone[0]
            by_sha[h].remove(x)
            new.append({"event": "move", "path": r, "from": x["path"], "sha256": h, "size": st.st_size,
                        "mtime_ns": st.st_mtime_ns, "at": now, "by": _by()})
            printer("   %s - MOVED from %s (the same bytes, sha256 %s…): its origin, dates and exhibit id carry over"
                    % (r, x["path"], _short(h)))
            if eid is not None:
                ids_now[k] = ids_now.get(_key(x["path"], root), "")
                give(r, k, h, r)
            if spoken is not None:
                say(r, x, h, r)
            continue
        if origin is None:
            printer("🔴 %s - new to the record: --origin is required - who handed you the file:" % r)
            for w, what in ORIGIN_WORDS:
                printer("     %-12s %s" % (w, what))
            refused += 1
            continue
        twins = [x["path"] for x in by_sha.get(h, ())]
        ev = {"event": "add", "path": r, "sha256": h, "size": st.st_size, "mtime_ns": st.st_mtime_ns, "origin": origin,
              "received": received, "source": source or None, "exhibit": eid or None, "language": spoken,
              "at": now, "by": _by()}
        if origin == "third-party" and _layer_of(p, dirs) == "third-party":
            third += 1
        new.append(ev)
        by_sha.setdefault(h, []).append(dict(ev, path=r))
        printer("   %s - %s: sha256 %s…, origin %s, received %s%s%s%s"
                % (r, "taking in" if apply else "would take in", _short(h), origin, received or "not stated",
                   " · exhibit %s" % eid if eid else "", " · language %s" % spoken if spoken else "",
                   " · the same bytes as %s" % ", ".join(twins) if twins else ""))
    if third:
        # 🔴 K418: the folder says who WROTE the document; the origin says who HANDED the file in - the same word
        # names both, and agents followed the folder (K415's A/B: 6 of 6 recorded a client's article «third-party»)
        printer("🟡 %d file(s) under third-party/ with --origin third-party: the origin is who handed you the FILE, not "
                "who wrote the document - an article or a letter the client sent you is «--origin client» whatever its "
                "folder; keep «third-party» for a file someone else sent you directly" % third)
    return _finish(root, new, refused, apply, printer)


def _live_at(cfg, path):
    events, bad = read(cfg.root)
    live, _d, _p = fold(events or [], cfg.root)
    return live, live.get(os.path.normcase(os.path.abspath(path))), bad


def archive_member(archive, sha, size):
    """K382e2 (D4): (format, member, check, refusal - (exit code, words) or None) for a file of `sha` / `size` said to
    come out of `archive`. A zip:
    the first member of that size whose sha256 is `sha` - (member, SAME) - else a refusal naming what was compared. A RAR
    or a 7z: no member, «not verified - krokai reads no RAR». Anything else - a workbook or document package, a file that
    is no archive - a refusal. Only members of the file's own size are read, each stopped one byte past it: a member
    header that lies about its size cannot make krokai inflate more than the file on disk."""
    try:
        with open(archive, "rb") as fh:
            head = fh.read(4096)                    # R77b F-C: no small read literal; the magic is its first bytes
    except OSError as exc:
        return None, None, None, (1, "could not be read (%s)" % exc)
    for magic, fmt in ARCHIVE_MAGIC:
        if head.startswith(magic):
            return fmt, None, "not verified - krokai reads no %s" % fmt, None
    if not zipfile.is_zipfile(archive):
        return None, None, None, (2, "is not an archive krokai knows (a zip; a RAR or a 7z is named, not read)")
    try:
        z = zipfile.ZipFile(archive)
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        return "zip", None, None, (1, "is not a readable zip (%s)" % exc)
    with z:
        names = set(z.namelist())
        if names & {"[Content_Types].xml", "mimetype", "xl/workbook.xml", "word/document.xml", "ppt/presentation.xml"}:
            return "zip", None, None, (2, "is a workbook or document package - its parts are XML, not files a person "
                                          "unpacks")
        sized, locked = 0, 0
        for info in z.infolist():
            if info.is_dir() or info.file_size != size:
                continue
            sized += 1
            if info.flag_bits & 0x1:
                locked += 1
                continue
            h, got = hashlib.sha256(), 0
            try:
                with z.open(info) as m:
                    for blk in iter(lambda: m.read(1 << 20), b""):
                        got += len(blk)
                        if got > size:
                            break
                        h.update(blk)
            except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, EOFError, zlib.error):
                continue
            if got == size and h.hexdigest() == sha:
                return "zip", info.filename, SAME, None
    return "zip", None, None, (1, "holds no member of these bytes (%d member(s) of the file's size compared%s) - a "
                                  "workbook opened and saved again by a program is not the publisher's member: take it "
                                  "out of the archive again, unchanged" % (sized, ", %d encrypted - not read" % locked
                                                                            if locked else ""))


def unpacked_note(root, path):
    """K382e2 (D4): where a file the record holds as unpacked came from - «unpacked from <archive> - member <name>: the
    same bytes (the evidence record, line N)» - else "". `facts add --cell` prints it; the record stays the one home
    (the fact bank keeps no copy of it)."""
    events, _bad = read(root)
    if not events:
        return ""
    live, _d, _p = fold(events, root)
    e = live.get(_key(os.path.abspath(path), root))
    if not e or e["event"] != "derive" or e.get("kind") != UNPACKED:
        return ""
    arch = next((x["path"] for x in live.values() if x["sha256"] == e.get("of")), e.get("of_path") or "?")
    check = e.get("member_check") or "not stated"
    return "unpacked from %s%s (the evidence record, line %d)" % (
        arch, " - member %s: %s" % (clean(e["member"], 300), SAME) if e.get("member") and check == SAME
        else " - 🟡 %s" % check, e["_first"])


def derive(cfg, path, original, kind, language=None, certificate=None, apply=False, printer=print,
           certificate_pages=None, re_record=False, scope=None, omitted=None, method=None):
    """`krokai evidence derive`: record a file made from a recorded one - it names the original's sha256 as the record
    holds it. A translation records the original's language and the translator's certificate file (K378 reads them).
    🔴 K378c (D5): a certificate that stands INSIDE the translation (the same PDF) is recorded with its pages,
    `certificate_pages` - a new optional field on the known `derive` event, never a new event (an older krokai reads a
    new event as a damaged record - K378b V3); krokai reads the certificate's words there only. Dry-run unless `apply`.
    🔴 K378e (D11, K378b V1): a file the record holds already is refused - unless `re_record`: then its line is taken
    back by a `delete` line (the bytes it recorded) and this derive line follows - two known events, so an older krokai
    reads the record as it is (a new event type would read as damaged there); the file stays where it is. Before K378e
    the route was «move the file out, `delete`, put it back, `derive`», since `delete` refuses a file still on disk. An
    ORIGINAL whose bytes changed is never re-recorded (that would hide the change); a certificate taken in as an
    original is taken back the same way, never left counted as one.
    🔴 K378f (K378b D12): a translation's `scope` (full / partial, with `omitted` - what a partial one leaves out) and
    `method` (machine / machine-revised / human) - a person's statements, new OPTIONAL fields on the known event, written
    only when given: unstated, each reads «not stated», never «full» or «by a person» (`translations.made_cell`). Who
    translated is never recorded. `re_record` of the SAME bytes from the same original keeps what its line stated - the
    scope, the method and the certificate (its sha256 AS RECORDED: a certificate file changed since then still reads
    changed) - unless given anew; of OTHER bytes (a corrected translation) it keeps none of them and says so: a statement
    and a certificate are about the bytes they were made for. `certificate="none"` records it without the certificate its
    line named."""
    root = cfg.root
    dirs = [cfg.abs(d) for d in cfg["exhibits"]]
    if kind not in KINDS:
        printer("🔴 --kind is one of %s" % ", ".join(KINDS))
        return 2
    drop_cert = isinstance(certificate, str) and certificate.strip().lower() == "none"     # K378f: «--certificate none»
    if drop_cert:
        if certificate_pages is not None:
            printer("🔴 --certificate none records no certificate - --certificate-pages names pages of one")
            return 2
        certificate = None
    omitted = " ".join(str(omitted).split()) if omitted else None
    if kind == "translation":
        from .translations import SCOPES, METHODS, PM_CITE, RULE_CITE
        if scope is not None and scope not in SCOPES:
            printer("🔴 --scope is a person's statement of what the translation covers: %s (%s asks for a full "
                    "translation; %s: a translator's summary is unacceptable)" % (" or ".join(SCOPES), RULE_CITE, PM_CITE))
            return 2
        if method is not None and method not in METHODS:
            printer("🔴 --method is a person's statement of how the translation was made: %s" % ", ".join(METHODS))
            return 2
        if omitted and scope != "partial":
            printer("🔴 --omitted names what a PARTIAL translation leaves out: give --scope partial with it")
            return 2
    codes = None
    if kind == "translation" and (language or "").strip():
        # K378d (D10): the codes `evidence add --language` takes; «en» is a translation's OWN language - an agent
        # passed it as the original's (K378b, MI U4)
        from .translations import parse_codes, ENGLISH, NO_WORDS
        codes, why = parse_codes(language)
        if codes is None:
            printer("🔴 --language: %s" % why)
            return 2
        if codes in ([ENGLISH], [NO_WORDS]):
            printer("🔴 --language is the ORIGINAL's language - the one the translation is FROM; «%s» is not one a "
                    "translation into English is made from" % codes[0])
            return 2
    if kind != "translation" and (language or certificate or certificate_pages or drop_cert or scope or omitted
                                  or method):
        printer("🔴 --language, --certificate, --scope, --omitted and --method belong to --kind translation")
        return 2
    pages = None
    if certificate_pages is not None:
        from .translations import parse_pages
        pages, why = parse_pages(certificate_pages)
        if not certificate:
            printer("🔴 --certificate-pages names the pages of --certificate: give the certificate file too")
            return 2
        if pages is None:
            printer("🔴 " + why)
            return 2
    live, mine, bad = _live_at(cfg, path)
    if bad:
        printer("🔴 the manifest has %d damaged line(s) (`krokai evidence` names them) - repair them first" % len(bad))
        return 1
    p = os.path.abspath(path)
    checks = [(p, "the derived file")] + ([(os.path.abspath(certificate), "the certificate")] if certificate else [])
    for f, what in checks:
        if not os.path.isfile(f):
            printer("🔴 %s - no such file (%s)" % (rel(f, root), what))
            return 1
        if not _inside(f, dirs):
            printer("🔴 %s - %s stands outside every exhibits folder (casefile.json «exhibits»)" % (rel(f, root), what))
            return 1
    dels = []                                                   # K378e: (entry, why) - lines `re_record` takes back
    if mine is not None:
        if not re_record:
            printer("🔴 %s - recorded already (line %d): a file is recorded once. If it was taken in as an original (a "
                    "translation added with `evidence add`) or recorded from another file, add --re-record: krokai "
                    "writes the removal of its line and this derive line; the file stays where it is"
                    % (rel(p, root), mine["_first"]))
            return 1
        if mine["event"] == "add" and sha256_file(p) != mine["sha256"]:
            printer("🔴 %s - CHANGED since its line (line %d) took it in as an original: an original's other bytes are "
                    "never re-recorded as a derived file - restore them, or record its removal (`krokai evidence "
                    "delete`) and take the new file in" % (rel(p, root), mine["_first"]))
            return 1
        dels.append((mine, None))                               # its words once the original is known
    elif re_record:
        printer("   --re-record: %s is not in the record - nothing to take back" % rel(p, root))
    orig = live.get(os.path.normcase(os.path.abspath(original)))
    if orig is None:
        printer("🔴 %s - the original is not in the record: take it in first (`krokai evidence add`)" % original)
        return 1
    op = absp(orig["path"], root)
    if not os.path.isfile(op) or sha256_file(op) != orig["sha256"]:
        printer("🔴 %s - the original is not as recorded (line %d): a derived file must name bytes the record holds"
                % (orig["path"], orig["_first"]))
        return 1
    if os.path.normcase(op) == os.path.normcase(p):
        printer("🔴 a file is not derived from itself")
        return 2
    arch = {}
    if kind == UNPACKED:
        # 🔴 K382e2 (D4): a zip member checked by its bytes; a RAR or a 7z named «not verified», never guessed
        fmt, member, check, why = archive_member(op, sha256_file(p), os.path.getsize(p))
        if why:
            printer("🔴 %s %s%s" % (orig["path"], why[1], " - --kind unpacked names a file taken out of an archive"
                                     if why[0] == 2 else ""))
            return why[0]
        arch = {"archive_format": fmt, "member": member, "member_check": check}
    if kind == "translation":
        # 🔴 K378d (D10): a person's statement of the original's language gives the line its language (HY1); a line
        # of another language is written as given and named (EM2, MI1) - krokai names, it never chooses
        from .translations import stated, ENGLISH, NO_WORDS
        ocodes, oline, _oat = stated(orig)
        foreign = [c for c in ocodes if c not in (ENGLISH, NO_WORDS)]
        old = mine.get("language") if (re_record and mine and mine["event"] == "derive"
                                       and mine.get("of") == orig["sha256"]) else None
        if not codes and len(foreign) != 1 and old:
            # K378e: a translation recorded again from the same original keeps the language its line recorded
            codes = [c for c in str(old).split(",") if c]
            printer("   language %s - as its line (line %d) recorded it" % (",".join(codes), mine["_first"]))
        if not codes:
            if len(foreign) != 1:
                printer("🔴 a translation records the original's language: --language (e.g. ru, es, zh)%s" % (
                    " - the original is stated in %s (line %d): name the one this translation is from"
                    % (",".join(ocodes), oline) if len(foreign) > 1 else ""))
                return 2
            codes = foreign
            printer("   language %s - as a person stated it for the original (line %d)" % (codes[0], oline))
        elif ocodes and set(codes) - set(ocodes):
            printer("🟡 the original's language is stated as %s (line %d), this translation says %s - a person reads "
                    "which is right; both stay as written" % (",".join(ocodes), oline, ",".join(codes)))
        language = ",".join(codes)
    kept = {}                                                   # K378f: the certificate fields a re-record keeps
    if (kind == "translation" and re_record and mine is not None and mine["event"] == "derive"
            and mine.get("kind") == "translation" and mine.get("of") == orig["sha256"]):
        # 🔴 K378f (D12): a statement and a certificate are about the bytes they were made for - kept from the line
        # only for the SAME bytes, unless given anew; the certificate's sha256 as recorded (never re-hashed here)
        same = sha256_file(p) == mine["sha256"]
        had = [w for w, k in (("scope", "scope"), ("method", "method"), ("certificate", "certificate")) if mine.get(k)]
        if same:
            took = []
            if scope is None and omitted is None and mine.get("scope"):
                scope, omitted = str(mine["scope"]), (str(mine.get("omitted") or "") or None)
                took.append("scope %s" % scope)
            if method is None and mine.get("method"):
                method = str(mine["method"])
                took.append("method %s" % method)
            if certificate is None and not drop_cert and mine.get("certificate"):
                kept = {k: mine[k] for k in ("certificate", "certificate_sha256", "certificate_pages") if mine.get(k)}
                from .translations import certificate_state
                cst = certificate_state(mine, root)
                took.append("certificate %s%s" % (mine["certificate"], "" if cst == "ok" else
                                                   " - %s since recorded, kept as recorded: give --certificate %s to "
                                                   "record its bytes now" % ({"changed": "CHANGED", "missing": "GONE"}
                                                                             .get(cst, cst), mine["certificate"])))
            if drop_cert and mine.get("certificate"):
                printer("   certificate: none - its line's certificate %s not kept, as --certificate none asks"
                        % mine["certificate"])
            if took:
                printer("   %s - as its line (line %d) recorded (the same bytes)" % ("; ".join(took), mine["_first"]))
        elif had:
            printer("🟡 its line (line %d) stated %s for OTHER bytes - the translation changed since: not kept; state "
                    "them again for this translation" % (mine["_first"], ", ".join(had)))
    if certificate:
        cp = os.path.abspath(certificate)
        is_pdf = cp.lower().endswith(".pdf")
        inside = os.path.normcase(cp) == os.path.normcase(p)
        if pages and not is_pdf:
            printer("🔴 --certificate-pages: pages are read in a PDF only - %s is not one" % rel(cp, root))
            return 2
        if inside and is_pdf and not pages:
            # 🔴 K378c (D5): read whole, the file would give the translation's words as the certificate's
            printer("🔴 the certificate is the translation itself: name its pages - --certificate-pages N, N-M, N-last "
                    "or last (krokai reads the certificate's words there only)")
            return 2
        if pages:
            from .translations import page_numbers, pdf_page_count
            n = pdf_page_count(cp)
            if n and page_numbers(pages, n) is None:
                printer("🔴 --certificate-pages %s: %s has %d page(s)" % (pages, rel(cp, root), n))
                return 2
        ce = None if inside else live.get(os.path.normcase(cp))
        if ce is not None and ce["event"] == "add":
            # 🔴 K378e (D11): a certificate is an attribute of its translation's derive line (K378b D5) - one taken in
            # as an original would stay counted as the client's own document
            if not re_record:
                printer("🔴 %s - the certificate is recorded as an original (line %d): a certificate belongs on its "
                        "translation's derive line, never as a file of its own - add --re-record to take its line back "
                        "(the file stays where it is)" % (rel(cp, root), ce["_first"]))
                return 1
            if sha256_file(cp) != ce["sha256"]:
                printer("🔴 %s - CHANGED since its line (line %d) took it in: restore its bytes first"
                        % (rel(cp, root), ce["_first"]))
                return 1
            dels.append((ce, "re-recorded as the translator's certificate of %s (the derive line after this one); "
                             "the file stays" % rel(p, root)))
    st = os.stat(p)
    ev = {"event": "derive", "path": rel(p, root), "sha256": sha256_file(p), "size": st.st_size,
          "mtime_ns": st.st_mtime_ns, "kind": kind, "of": orig["sha256"], "of_path": orig["path"],
          "language": (language or "").strip() or None, "at": _now(), "by": _by()}
    if certificate:
        ev["certificate"] = rel(certificate, root)
        ev["certificate_sha256"] = sha256_file(os.path.abspath(certificate))
        if pages:
            ev["certificate_pages"] = pages
    elif kept:
        ev.update(kept)                                         # K378f: as its line recorded them
        pages = kept.get("certificate_pages")
    for k, v in (("scope", scope), ("omitted", omitted), ("method", method)):
        if v:
            ev[k] = v                                           # K378f (D12): written only when stated
    ev.update({k: v for k, v in arch.items() if v})             # K382e2: optional fields of the known event
    new = []
    for e, why in dels:                                         # K378e: the lines `re_record` takes back, first
        why = why or "re-recorded as a %s of %s (the derive line after this one); the file stays" % (kind, orig["path"])
        new.append({"event": "delete", "path": e["path"], "sha256": e["sha256"], "why": why, "at": _now(),
                    "by": _by()})
        printer("   %s - its line (line %d, %s) %s back: %s" % (e["path"], e["_first"], "an original" if e["event"] ==
                                                               "add" else e.get("kind") or "derived",
                                                               "taken" if apply else "would be taken", why))
    if kind == UNPACKED:
        printer("   %s - unpacked from %s (sha256 %s…) · %s" % (
            ev["path"], orig["path"], _short(orig["sha256"]), "member %s: %s" % (clean(arch["member"], 300), SAME)
            if arch.get("member") else "🟡 %s: nothing ties these bytes to the archive but your word"
            % arch["member_check"]))
        from .workbook import is_legacy
        if is_legacy(p):
            printer("🟡 %s is a legacy Excel 97-2003 workbook (.xls): krokai reads no cell of it - `facts add --cell` "
                    "takes an .xlsx" % ev["path"])
        return _finish(root, new + [ev], 0, apply, printer)
    if kind == "translation":
        from .translations import made_cell
    printer("   %s - %s of %s (sha256 %s…)%s" % (ev["path"], kind, orig["path"], _short(orig["sha256"]),
                                                 " · language %s · certificate %s%s · %s" % (ev["language"], ev.get(
                                                     "certificate") or "none recorded", " pages %s" % pages if pages
                                                     else "", made_cell(ev)) if kind == "translation" else ""))
    return _finish(root, new + [ev], 0, apply, printer)


def record_labelled(cfg, entries, printer=print):
    """🔴 K388: `krokai labels add` wrote labelled COPIES and the record listed each as a file with no intake line - under
    the filing profile an exhibit's words held only by such a copy pass nowhere (`decision.exhibit_answer`). A copy written
    under an «exhibits» folder now gets a derive line (kind «label») naming the original's sha256, when the record holds
    a file of exactly the bytes `labels add` read (its manifest entry's «original»); otherwise one line says what to run.
    `entries` are `labels.add`'s results. Returns the number of lines written."""
    root = cfg.root
    dirs = [cfg.abs(d) for d in cfg["exhibits"]]
    mine = [e for e in entries if _inside(os.path.abspath(e["output"]), dirs)]
    if not mine:
        return 0
    events, bad = read(root)
    if events is None or bad:
        printer("   🟡 evidence: %d labelled cop%s under «exhibits» not recorded - %s; record each with `krokai evidence "
                "derive <copy> --from <original> --kind label --apply`"
                % (len(mine), "y" if len(mine) == 1 else "ies",
                   "the matter keeps no evidence record" if events is None else "its record has damaged lines"))
        return 0
    live, _d, _p = fold(events, root)
    by_sha = {}
    for e in sorted(live.values(), key=lambda v: v["_first"]):
        by_sha.setdefault(e["sha256"], e)
    new = []
    for e in mine:
        out = os.path.abspath(e["output"])
        if os.path.normcase(out) in live:
            continue
        orig = by_sha.get((e.get("original") or {}).get("sha256"))
        if orig is None:
            printer("   🟡 evidence: %s not recorded - the record holds no file of its original's bytes (sha256 %s…); "
                    "take the original in (`krokai evidence add`), then `krokai evidence derive %s --from <original> "
                    "--kind label --apply`" % (rel(out, root), _short((e.get("original") or {}).get("sha256")),
                                               rel(out, root)))
            continue
        st = os.stat(out)
        new.append({"event": "derive", "path": rel(out, root), "sha256": sha256_file(out), "size": st.st_size,
                    "mtime_ns": st.st_mtime_ns, "kind": "label", "of": orig["sha256"], "of_path": orig["path"],
                    "at": _now(), "by": _by()})
    if new:
        append(root, new)
        printer("evidence: %d labelled cop%s recorded in %s, each derived from its original (kind label)"
                % (len(new), "y" if len(new) == 1 else "ies", MANIFEST.replace(os.sep, "/")))
    return len(new)


def delete(cfg, path, why, apply=False, printer=print):
    """`krokai evidence delete`: record that a recorded file was removed, and why. krokai never deletes evidence: the
    file must be gone first. Dry-run unless `apply`."""
    root = cfg.root
    live, e, bad = _live_at(cfg, path)
    if bad:
        printer("🔴 the manifest has %d damaged line(s) (`krokai evidence` names them) - repair them first" % len(bad))
        return 1
    if e is None:
        printer("🔴 %s - not a recorded file now (`krokai evidence` lists the record)" % rel(path, root))
        return 1
    if not (why or "").strip():
        printer("🔴 --why is required: the record says why a file left")
        return 2
    if os.path.exists(absp(e["path"], root)):
        printer("🔴 %s - still on disk: krokai never deletes evidence. Remove the file yourself (keep it where the "
                "client's originals are kept if it may be asked for), then record its removal." % e["path"])
        return 1
    deps = [x["path"] for x in live.values() if x["event"] == "derive" and x.get("of") == e["sha256"]]
    printer("   %s - %s: removed (%s)%s" % (e["path"], "recorded" if apply else "would record", why.strip(),
                                            " · %d derived file(s) name it and stay: %s" % (len(deps), ", ".join(deps))
                                            if deps else ""))
    return _finish(root, [{"event": "delete", "path": e["path"], "sha256": e["sha256"], "why": why.strip(),
                           "at": _now(), "by": _by()}], 0, apply, printer)
