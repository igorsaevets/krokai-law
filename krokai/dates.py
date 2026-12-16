"""K264 - the dates a matter holds, shown to the assistant that drafts from it: `krokai dates [draft ...]`, and the research
log `krokai research [add]`.

The owner, 2026-12-09: the assistant must know when the law files were downloaded and when the web was last searched
for new law. K263 measured that krokai WROTE most of these dates and showed almost none: `checked_at` (written by `library
--refresh --apply`) was read by no code outside refresh.py, `library` printed no date, `doctor`, `close` and the assistant
block never said when the law was last checked, and web research left no date at all. A model drafting a petition answers
from its training data; it cannot know that its picture of the Policy Manual is older than the file on disk unless
something shows it the file's dates. Nothing here touches the network.

Each date, and where it is read (private record K264, the inventory of a fresh matter, 2026-12-10):
  * downloaded - the register's `fetched_at` (an older edition: its `editions` entry), else the index's «Retrieved» day.
    Both are written by the tool. The index is read only for a file the register does not know, so a hand-edited
    «Retrieved» cell changes nothing shown for a registered file. `fetch` writes the LOCAL time of its machine with no
    zone; it is shown as written and its days are counted on the local calendar.
  * the publisher's «as of» - the register's `edition_date` and where it was read (`fetch.edition_date`). 🔴 For the USCIS
    Policy Manual it is the date of the manual's NEWEST UPDATE, anywhere in the manual - not the day the chapter changed,
    and not the day the page was served (an outside agent's reading, refuted: 62 of 80 chapters fetched on 2026-11-27
    print «Current as of November 20, 2026», the newest update then; a chapter fetched on 2026-12-09 printed that day
    because two policy alerts are dated that day). Shown as «as of», never as «changed».
  * confirmed at the publisher - `library --refresh` compares the publisher's current TEXT with the file. UNCHANGED is a
    confirmation: recorded in the register by `--apply` (`checked_at`, local time) and, since K264, by every run in its own
    `refresh.json` (UTC). A file's «confirmed» day is the later of its download and its newest UNCHANGED.
  * newer - an older edition on disk (SUPERSEDED: the register's chain) or a NEW EDITION a refresh saw and did not take in.
  * a draft's «law as of» - the oldest «confirmed» day among the law files the last `check` matched its quotations to and
    the copies of the CFR sections it cites (`.krokai/last_check.json` -> its result.json). A draft changed since that
    check, or never read by one, is named - never guessed.
  * the research log - what was searched on the web, where, what was found and what was saved. The TOOL stamps the time
    (UTC) and the krokai version; the model writes only the words. In `.krokai/research.json`, inside the matter (the
    `research/` folder holds tier C drafts, which `check` reads). 🔴 It is not the dispatch ledger cut on 2026-08-02
    (selftest «NOTHING ACCUMULATES ACROSS ROUNDS»): that one kept, outside the matter, what was SENT to which vendor; this
    one keeps what law was looked for. Log the law searched, never the client's facts.
"""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import re
import time

LOG = os.path.join(".krokai", "research.json")
RUN_RECORD = "refresh.json"
# `close`'s advisory: a law file not confirmed at the publisher within this many days. The owner's choice (2026-12-10:
# «Порог close, давай изменим с 7 дней, на 20 дней») over the measured cadence it started from - 2026-12-09, the Policy
# Manual's own updates page: 20 distinct update days in the last 12 months, the median gap between two of them 7 days
# (max 137). A 7-day line named nearly every file at every close; 20 days names the copies that missed about three
# updates. `currency.STALE_DAYS` stays 7 on purpose - it answers another question: how long a plain `check` may repeat
# eCFR's «no change» without asking again.
STALE_DAYS = 20
ROWS_SHOWN = 50
_STAMP = re.compile(r"(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d))?)?(Z)?")


def _key(p):
    return os.path.normcase(os.path.normpath(p)) if p else ""


def _rel(p, root):
    """A path shown to the user: relative to the matter when it can be (`relpath` raises across Windows drives -
    ledger E-1098), else as it is."""
    try:
        return os.path.relpath(p, root)
    except ValueError:
        return p


def _day(stamp):
    """`(date, utc)`: the day of a stamp the tool wrote, on THIS machine's calendar. `2026-12-09T18:05:57` (local, no zone -
    `fetch`, `refresh --apply`) is its own day; `2026-12-10T02:07:48Z` (UTC - the newer records) is turned into the local
    day: measured on the first build, a refresh run at 18:16 Pacific, stamped 02:16Z the next day, read «-1 day(s) ago»
    against the local today. A bare day is taken as it is; anything else (a dash, «2026», a word) is `(None, False)`."""
    m = _STAMP.match(str(stamp or "").strip())
    if not m:
        return None, False
    try:
        d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None, False
    if m.group(7) and m.group(4):
        try:
            return datetime.datetime(d.year, d.month, d.day, int(m.group(4)), int(m.group(5)), int(m.group(6) or 0),
                                     tzinfo=datetime.timezone.utc).astimezone().date(), True
        except (ValueError, OverflowError, OSError):
            return d, True
    return d, bool(m.group(7))


def _today(utc=False):
    return datetime.datetime.now(datetime.timezone.utc).date() if utc else datetime.date.today()


def _show(stamp):
    """A stamp as a person reads it: the day, plus the time and «UTC» for a UTC stamp."""
    s = str(stamp or "").strip()
    d, utc = _day(s)
    if not d:
        return s or "-"
    return s[:16].replace("T", " ") + " UTC" if utc and len(s) >= 16 else d.isoformat()


def _utc_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _write_json(path, obj):
    from . import held
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(obj, ensure_ascii=False, indent=2))
    held.replace(tmp, path, temp=True)


# ------------------------------------------------------------------------------------------- what the matter holds
def _law_files(cfg):
    from .corpus import DEFAULT_EXT, _same_file, walk
    from .sidecar import SUFFIX
    idx = cfg.abs(cfg["library_index"])
    me = os.path.normcase(os.path.abspath(idx))
    out = []
    for p in walk(cfg.source_dirs, DEFAULT_EXT, set(cfg["skip_dirs"])):
        if _same_file(p, idx, me) or p.lower().endswith(SUFFIX):
            continue
        out.append(os.path.normpath(p))
    return sorted(set(out))


def _register(root):
    """`({path key: facts}, problem)` from the register; a register that cannot be read is a problem, never «no dates»."""
    from .fetch import RegistryError, _registry
    try:
        reg = _registry(root)
    except RegistryError as exc:
        return {}, str(exc)
    out = {}
    for kid, e in reg.items():
        if not isinstance(e, dict):
            continue
        addr, cur = e.get("address") or kid, e.get("path")
        for p, ed in (e.get("editions") or {}).items():
            if p and _key(p) != _key(cur) and isinstance(ed, dict):
                out[_key(p)] = {"address": addr, "fetched_at": ed.get("fetched_at"), "edition": ed.get("edition_date"),
                                "edition_how": ed.get("edition_source"), "superseded_by": cur}
        for p in list(e.get("superseded_paths") or []) + [e.get("supersedes")]:
            if p and _key(p) != _key(cur):
                out.setdefault(_key(p), {"address": addr})["superseded_by"] = cur
        if cur:
            out[_key(cur)] = {"address": addr, "fetched_at": e.get("fetched_at"), "edition": e.get("edition_date"),
                              "edition_how": e.get("edition_source"), "checked_at": e.get("checked_at"),
                              "checked_how": e.get("checked_how")}
    return out, ""


def _index_rows(path):
    """`{file name: (citation, retrieved)}` from the library index, columns found by their header names."""
    from .library import _TAG_RX
    out, cols = {}, None
    if not os.path.exists(path):
        return out
    for line in io.open(path, encoding="utf-8", errors="replace"):
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        low = [c.lower() for c in cells]
        if "file" in low and "retrieved" in low:
            cols = (low.index("citation") if "citation" in low else 0, low.index("file"), low.index("retrieved"))
            continue
        if cols is None or len(cells) <= max(cols):
            continue
        m = re.match(r"`([^`]+)`", cells[cols[1]])
        if m:
            out[os.path.normcase(os.path.basename(m.group(1)))] = (_TAG_RX.sub("", cells[cols[0]]).strip(),
                                                                   cells[cols[2]])
    return out


def _runs(root):
    """Every refresh run that left a `refresh.json` (K264 on), newest first: `(at, {path key: (verdict, detail)})`."""
    from .fetch import _resolve
    d = os.path.join(root, ".krokai", "refresh")
    out = []
    for name in (sorted(os.listdir(d)) if os.path.isdir(d) else []):
        p = os.path.join(d, name, RUN_RECORD)
        try:
            with io.open(p, encoding="utf-8") as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            continue
        if not isinstance(rec, dict) or not _day(rec.get("at"))[0]:
            continue
        rows = {}
        for r in rec.get("rows") or []:
            if isinstance(r, dict) and r.get("path"):
                rows[_key(_resolve(root, r["path"]))] = (str(r.get("verdict") or ""), str(r.get("detail") or ""))
        out.append((str(rec["at"]), rows))
    out.sort(key=lambda x: x[0], reverse=True)
    return out


# ------------------------------------------------------------------------------------------- statements of origin
# 🔴 K417 (K414's leftover, f52 item 1 (c)): HOW A LAW FILE'S TEXT GOT HERE, STATED BY A PERSON - NEVER A DOWNLOAD DAY.
# K414 named every clean law verdict on a law file no krokai download recorded and measured the two real-matter copies:
# all 1 156 law files had no record, and 293 of 293 clean law verdicts rested on them - their law came from the sister
# project's tools and from K101b's shelf, and almost every file says so in its own first lines («SOURCE:» + «FETCHED: ...
# via krokai fetch», «TEXT: HF mirror ... (OCR)», «Fetched: ... jina read_url (question mode: passages only)»). No
# command could take such a file in: `intake` reads the inbox and keys the register by provision. `krokai intake
# --existing` records a STATEMENT here instead - the file's bytes as they are now, how its text was made, where it was
# taken from - and the register stays the record of what krokai downloaded. The words answer «how did the TEXT get
# here», never «who wrote it» (K418: six of six agents read the evidence side's «third-party» as authorship). No
# «unknown»: a statement that says nothing would clear the filing gate as a stamp - a file nobody can account for stays
# unrecorded. No «model»: `intake` refuses a file a model stood in the path of, with no flag, and a statement does not
# open that door. A statement holds while the file's bytes are the bytes stated: size and mtime first, the sha256 when
# either moved (a sync tool that touches the times of an unchanged file keeps its statement).
ORIGINS = os.path.join(".krokai", "law_origins.jsonl")
HOW = (("download", "the publisher's own file as it was served, or text a program extracted from such a file - no OCR, "
                    "no language model"),
       ("ocr", "text an OCR engine read from page images - anyone's OCR: a mirror's, a dataset's, your own"),
       ("excerpt", "part of the document only: passages a reader returned, a section pasted from it"),
       ("typed", "typed or pasted by a person from a copy of the document"))
HOW_WORDS = tuple(w for w, _d in HOW)
_ORIGINS_HEAD = {"_doc": "krokai law origins (K417): one line per statement of how a law file's text got here, written "
                         "by `krokai intake --existing`, appended, never rewritten; the newest line for a path wins. A "
                         "statement, not a download: krokai recorded the bytes (sha256) and the words it was given.",
                 "version": 1}
_SOURCE_LINE = re.compile(r"^\s*(?:source|url)\s*:\s*(https?://\S+)", re.I)
_SHA = re.compile(r"[0-9a-f]{64}")
FILES_SHOWN = 20


def _abs(root, p):
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(root, p))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def origins_read(root):
    """`({path key: line}, problem)`: the newest statement per law file. A damaged line records nothing - its file reads
    as unrecorded, never as stated - and is named in `problem`."""
    p = os.path.join(root, ORIGINS)
    out, bad = {}, []
    try:
        fh = io.open(p, encoding="utf-8-sig")
    except FileNotFoundError:
        return out, ""
    except OSError as exc:
        return out, "%s cannot be read (%s)" % (ORIGINS, type(exc).__name__)
    with fh:
        for n, line in enumerate(fh, 1):
            s = line.strip()
            if not s:
                continue
            try:
                e = json.loads(s)
            except ValueError:
                bad.append(n)
                continue
            if isinstance(e, dict) and "_doc" in e:
                continue
            if not (isinstance(e, dict) and e.get("event") == "stated" and isinstance(e.get("path"), str) and e["path"]
                    and _SHA.fullmatch(str(e.get("sha256") or "")) and e.get("how") in HOW_WORDS):
                bad.append(n)
                continue
            out[_key(_abs(root, e["path"]))] = dict(e, _line=n)
    return out, ("%s: line(s) %s damaged - they record nothing" % (ORIGINS.replace(os.sep, "/"),
                                                                    ", ".join(str(b) for b in bad[:10])) if bad else "")


def stated_holds(e, path):
    """True while the file's bytes are the bytes stated: the size and mtime recorded, else the sha256."""
    try:
        st = os.stat(path)
    except OSError:
        return False
    if st.st_size != e.get("size"):
        return False
    return st.st_mtime_ns == e.get("mtime_ns") or _sha256(path) == e.get("sha256")


def _head(path):
    """The first six lines of a text law file (.txt, .md), or "" - where the tools that made the real libraries wrote
    where a file came from and how (K417 §1)."""
    if os.path.splitext(path)[1].lower() not in (".txt", ".md"):
        return ""
    try:
        with io.open(path, encoding="utf-8", errors="replace") as fh:
            return "\n".join(fh.read(2048).splitlines()[:6])
    except OSError:
        return ""


def _source_in_file(head):
    """The address a law file's own first lines name («SOURCE: https://...», «URL: https://...»), or ""."""
    for line in head.splitlines():
        m = _SOURCE_LINE.match(line)
        if m:
            return m.group(1).rstrip(".,;)>")
    return ""


# 🔴 K417: a folder stated at once can be stated wrong. Measured on the real copies: one law folder held 331 files whose
# first lines say «FETCHED» and 135 whose first lines say «TEXT: HF mirror ... (OCR)» - `--existing <that folder> --how
# download` would have called 135 OCR texts downloads. A file whose own first lines say it is OCR or passages is never
# stated as a download.
_NOT_DOWNLOAD = (("ocr", re.compile(r"\bOCR\b")), ("excerpt", re.compile(r"\bpassages?\b|\bexcerpts?\b", re.I)))


def _not_download(head):
    """«ocr» or «excerpt» when a file's own first lines say so, else ""."""
    for word, rx in _NOT_DOWNLOAD:
        if rx.search(head):
            return word
    return ""


def _pick(cfg, paths, printer):
    """`(files, named, refused)`: the law files `paths` name (a file, or every law file under a folder), the keys of the
    ones named as a file, and the number refused."""
    root = cfg.root
    law = {_key(p): p for p in _law_files(cfg)}
    picked, named, refused = [], set(), 0
    for given in paths:
        p = os.path.abspath(given)
        if not os.path.exists(p) and not os.path.isabs(given):
            p = os.path.join(root, given)
        p = os.path.normpath(p)
        if os.path.isdir(p):
            pre = _key(p).rstrip(os.sep) + os.sep
            hits = [q for k, q in law.items() if k.startswith(pre)]
            if not hits:
                printer("🔴 %s - no law file under it: casefile.json «sources» names the law folders" % _rel(p, root))
                refused += 1
            picked += hits
        elif os.path.isfile(p) and _key(p) in law:
            picked.append(law[_key(p)])
            named.add(_key(p))
        elif os.path.isfile(p):
            printer("🔴 %s - not a law file of this matter: outside the sources folders, or the library index or a "
                    "sidecar" % _rel(p, root))
            refused += 1
        else:
            printer("🔴 %s - no such file or folder" % given)
            refused += 1
    return sorted(set(picked), key=_key), named, refused


def origins_add(cfg, paths, how, source=None, apply=False, printer=print):
    """`krokai intake --existing`: state how the text of law files already in the sources folders got here - the bytes
    as they are now, `how`, and the address taken from `--source` or the file's own first lines. Never moves, renames,
    indexes or downloads a file and never writes a download day. Dry-run unless `apply`. Exit 0; 1 when a path is
    refused or a record cannot be read; 2 on a usage error."""
    from . import __version__
    root = cfg.root
    if how not in HOW_WORDS:
        printer("🔴 --how is one of %s" % " | ".join(HOW_WORDS))
        return 2
    if source and not re.match(r"https?://\S+$", source):
        printer("🔴 --source takes the address the document was taken from (http:// or https://): %r" % source)
        return 2
    reg, problem = _register(root)
    stated, sproblem = origins_read(root)
    for why in (problem, sproblem):
        if why:
            printer("🔴 %s - repair it first; nothing was stated" % why)
            return 1
    idx = _index_rows(cfg.abs(cfg["library_index"]))
    picked, named, refused = _pick(cfg, paths, printer)
    new, same, other, krokai, frm = [], 0, 0, 0, {}
    now = _utc_now()
    for p in picked:
        k = _key(p)
        ix = idx.get(os.path.normcase(os.path.basename(p)))
        if _day((reg.get(k) or {}).get("fetched_at"))[0] or (ix and _day(ix[1])[0]):
            krokai += 1                                   # a krokai download recorded it: nothing to state
            continue
        head = _head(p)
        says = _not_download(head) if how == "download" else ""
        if says:
            refused += 1
            if refused <= FILES_SHOWN:
                printer("🔴 %s - its own first lines say «%s»: not a download - state it --how %s"
                        % (_rel(p, root).replace(os.sep, "/"), "OCR" if says == "ocr" else "passages / excerpt", says))
            continue
        src = source or _source_in_file(head)
        how_src = "option" if source else "file" if src else None
        st, h = os.stat(p), _sha256(p)
        old = stated.get(k)
        if old and old["sha256"] == h and old["how"] == how and (old.get("source") or None) == (src or None):
            same += 1
            continue
        if old and old["sha256"] == h and k not in named:
            other += 1                # a folder fills gaps; a statement is changed only by naming its file
            continue
        line = {"event": "stated", "path": _rel(p, root).replace(os.sep, "/"), "sha256": h, "size": st.st_size,
                "mtime_ns": st.st_mtime_ns, "how": how, "source": src or None, "source_from": how_src, "at": now,
                "by": "krokai %s" % __version__}
        new.append(line)
        frm[how_src or "none"] = frm.get(how_src or "none", 0) + 1
        if len(new) <= FILES_SHOWN:
            printer("   %s - %s: how %s, source %s, sha256 %s…%s" % (
                line["path"], "stating" if apply else "would state", how,
                "%s (%s)" % (src, "--source" if source else "the file's own first lines") if src else "not stated",
                h[:12], " · CHANGED since its statement on line %d" % old["_line"] if old and old["sha256"] != h
                else " · replaces its statement on line %d" % old["_line"] if old else ""))
    if len(new) > FILES_SHOWN:
        printer("   ... and %d more" % (len(new) - FILES_SHOWN))
    printer("law files named: %d - to state: %d (source from --source %d, from the file's own first lines %d, none %d); "
            "stated already the same way: %d; stated already another way: %d (a folder fills gaps - name the file "
            "itself to change its statement); recorded by a krokai download (nothing to state): %d"
            % (len(picked), len(new), frm.get("option", 0), frm.get("file", 0), frm.get("none", 0), same, other,
               krokai))
    p = os.path.join(root, ORIGINS)
    if new and apply:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        head = not os.path.exists(p)
        with io.open(p, "a", encoding="utf-8", newline="\n") as fh:
            if head:
                fh.write(json.dumps(_ORIGINS_HEAD, ensure_ascii=False) + "\n")
            for line in new:
                fh.write(json.dumps(line, ensure_ascii=False) + "\n")
        printer("stated %d law file(s) in %s - `krokai dates` shows each; a statement is not a download"
                % (len(new), ORIGINS.replace(os.sep, "/")))
    elif new:
        printer("dry run - nothing written: run again with --apply to record %d statement(s) in %s"
                % (len(new), ORIGINS.replace(os.sep, "/")))
    if refused:
        printer("🔴 %d refused - nothing was stated for them%s" % (
            refused, " (the first %d named above)" % FILES_SHOWN if refused > FILES_SHOWN else ""))
    return 1 if refused else 0


def law_rows(cfg):
    """`(rows, problem)`: one row per law file of the sources folders, oldest confirmation first."""
    root = cfg.root
    reg, problem = _register(root)
    idx = _index_rows(cfg.abs(cfg["library_index"]))
    runs = _runs(root)
    stated, _sproblem = origins_read(root)              # K417: `render` names a damaged line
    rows = []
    for p in _law_files(cfg):
        k = _key(p)
        e = reg.get(k) or {}
        ix = idx.get(os.path.normcase(os.path.basename(p)))
        got, src = e.get("fetched_at"), "register"
        if not _day(got)[0]:
            got, src = (ix[1] if ix and _day(ix[1])[0] else ""), ("index" if ix and _day(ix[1])[0] else "")
        said = None
        if not src and k in stated and stated_holds(stated[k], p):
            s = stated[k]
            src, said = "stated", {"how": s["how"], "source": s.get("source") or "", "at": s.get("at") or ""}
        checks = [(e.get("checked_at"), "refresh --apply: %s" % (e.get("checked_how") or "unchanged"))] \
            if _day(e.get("checked_at"))[0] else []
        tried = None
        for at, rr in runs:
            if k in rr:
                tried = tried or (at, rr[k][0])
                if rr[k][0] == "UNCHANGED":
                    checks.append((at, "refresh: UNCHANGED"))
        checks.sort(key=lambda c: _day(c[0])[0], reverse=True)
        checked = checks[0] if checks else ("", "")
        conf = max([d for d in (_day(got)[0], _day(checked[0])[0]) if d], default=None)
        if e.get("superseded_by"):
            newer = "older edition - current: %s" % _rel(e["superseded_by"], root)
        elif tried and tried[1] == "NEW EDITION":
            newer = "NEW EDITION at the publisher, seen %s - not taken in" % _show(tried[0])
        elif tried and tried[1] != "UNCHANGED":
            newer = "refresh %s on %s" % (tried[1], _show(tried[0]))
        else:
            newer = ""
        rows.append({"file": _rel(p, root), "path": p,
                     "citation": e.get("address") or (ix[0] if ix else ""),
                     "downloaded": got if src != "stated" else "", "downloaded_from": src, "stated": said,
                     "as_of": e.get("edition") or "", "as_of_how": e.get("edition_how") or "",
                     "checked": checked[0], "checked_how": checked[1], "confirmed": conf, "newer": newer,
                     "current": not e.get("superseded_by")})
    rows.sort(key=lambda r: (r["confirmed"] is not None, r["confirmed"] or datetime.date.min, r["file"]))
    return rows, problem


def _inbox(root):
    d = os.path.join(root, ".krokai", "inbox")
    out = []
    for name in (sorted(os.listdir(d)) if os.path.isdir(d) else []):
        if name.endswith(".meta.json") or not os.path.isfile(os.path.join(d, name)):
            continue
        at = ""
        try:
            with io.open(os.path.join(d, name + ".meta.json"), encoding="utf-8") as fh:
                at = json.load(fh).get("fetched_at") or ""
        except (OSError, ValueError, AttributeError):
            pass
        out.append((name, at))
    return out


def _ecfr_asked(root):
    try:
        with io.open(os.path.join(root, ".krokai", "ecfr.json"), encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError):
        return []
    out = []
    for t, e in sorted(((rec or {}).get("titles") or {}).items()) if isinstance(rec, dict) else []:
        if isinstance(e, dict) and _day(e.get("asked"))[0]:
            out.append((t, e.get("asked"), e.get("up_to_date_as_of") or ""))
    return out


# ------------------------------------------------------------------------------------------- the research log
def log_read(root):
    """`(entries, problem)`: the research log, oldest first; a log that cannot be read is a problem, never empty."""
    p = os.path.join(root, LOG)
    if not os.path.exists(p):
        return [], ""
    try:
        with io.open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
    except (OSError, ValueError) as exc:
        return [], "%s cannot be read (%s)" % (LOG, type(exc).__name__)
    entries = rec.get("entries") if isinstance(rec, dict) else None
    if not isinstance(entries, list):
        return [], "%s holds no list of entries" % LOG
    return [e for e in entries if isinstance(e, dict)], ""


def log_add(root, searched, where, found, saved=(), topic="", cwd=None):
    """Append one entry; the time and the version are the tool's. Raises ValueError on an empty field or a log that
    cannot be read (it is never overwritten)."""
    from . import __version__
    from .fetch import _registry, _store
    words = {"searched": " ".join(str(searched or "").split()), "where": " ".join(str(where or "").split()),
             "found": " ".join(str(found or "").split())}
    empty = [k for k, v in words.items() if not v]
    if empty:
        raise ValueError("nothing written: %s %s empty - write what was searched, where, and what was found "
                         "(«nothing new» is a finding)" % (" and ".join(empty), "is" if len(empty) == 1 else "are"))
    entries, problem = log_read(root)
    if problem:
        raise ValueError("nothing written: %s - repair or move it first" % problem)
    try:
        reg = {_key(e.get("path")): e for e in _registry(root).values() if isinstance(e, dict) and e.get("path")}
    except Exception:                                                   # noqa: BLE001 - the log does not need it
        reg = {}
    files = []
    for s in saved or ():
        p = s if os.path.isabs(s) else os.path.join(cwd or os.getcwd(), s)
        if not os.path.exists(p) and not os.path.isabs(s):
            p = os.path.join(root, s)
        p = os.path.normpath(p)
        e = reg.get(_key(p)) or {}
        files.append({"file": _store(root, p), "exists": os.path.exists(p),
                      "downloaded": e.get("fetched_at") or ""})
    entry = dict(at=_utc_now(), krokai=__version__, topic=" ".join(str(topic or "").split()), saved=files, **words)
    entries.append(entry)
    _write_json(os.path.join(root, LOG), {
        "_doc": "krokai (K264): the research log - what was searched on the web for this matter, where, what was found "
                "and saved. `at` (UTC) and `krokai` are stamped by the tool; the words are the assistant's. Written by "
                "`krokai research add`, listed by `krokai research` and `krokai dates`.",
        "version": 1, "entries": entries})
    return entry


def _entry_line(e):
    saved = ", ".join("%s%s" % (f.get("file"), "" if f.get("exists") else " (not on disk)")
                      for f in e.get("saved") or [] if isinstance(f, dict))
    return "%s  «%s» - where: %s - found: %s%s%s" % (
        _show(e.get("at")), e.get("searched", ""), e.get("where", ""), e.get("found", ""),
        " - saved: " + saved if saved else "", " - topic: %s" % e["topic"] if e.get("topic") else "")


def research(cfg, words=(), printer=print):
    """`krokai research [words]`: the log, oldest first; with words, only the entries holding all of them."""
    entries, problem = log_read(cfg.root)
    if problem:
        printer("🔴 %s" % problem)
        return 1
    want = [w.lower() for w in words if w.strip()]
    hit = [e for e in entries if all(w in json.dumps(e, ensure_ascii=False).lower() for w in want)]
    if not entries:
        printer("research log: empty - no web search of this matter has a date yet. After a search for law or "
                "decisions: krokai research add \"<what you searched>\" --where \"<site or tool>\" --found \"<what you "
                "found, or nothing new>\" [--saved <file> ...] [--topic \"<criterion or topic>\"]")
        return 0
    printer("research log (%s): %d entr%s%s" % (LOG.replace(os.sep, "/"), len(entries), "y" if len(entries) == 1
                                                 else "ies", ", %d holding «%s»" % (len(hit), " ".join(words))
                                                 if want else ""))
    for e in hit:
        printer("  " + _entry_line(e))
    return 0


# ------------------------------------------------------------------------------------------- a draft's law
def draft_law(cfg, draft, rows):
    """`(text, files)` for one draft: its «law as of» from the last check, or why there is none."""
    from .checkrecord import load
    root = cfg.root
    dk = _key(os.path.abspath(draft))
    rec, problem = load(root)
    if problem or not rec:
        return "no `krokai check` record in this matter (%s) - run `krokai check`, then ask again" % (
            problem or "none yet"), []
    read = {_key(os.path.join(root, str(r.get("file") or ""))): r.get("sha256") for r in rec.get("read") or []
            if isinstance(r, dict)}
    if dk not in read:
        return "the last `krokai check` (%s) did not read this draft - run `krokai check`" % _show(rec.get("at")), []
    with open(draft, "rb") as fh:
        now = hashlib.sha256(fh.read()).hexdigest()
    if now != read[dk]:
        return ("the draft changed after the last `krokai check` (%s) - run `krokai check` for its law as it stands"
                % _show(rec.get("at"))), []
    rep = str(rec.get("report") or "").replace(chr(92), "/")
    res_p = os.path.join(root, os.path.dirname(rep), "result.json") if rep else ""
    try:
        with io.open(res_p, encoding="utf-8") as fh:
            res = json.load(fh)
    except (OSError, ValueError):
        return "the last check's result.json cannot be read (%s) - run `krokai check`" % (
            _rel(res_p, root) if res_p else "no report recorded"), []
    files = set()
    for r in res.get("rows") or []:
        if isinstance(r, dict) and r.get("where") and any(
                isinstance(s, dict) and _key(os.path.join(root, str(s.get("file") or ""))) == dk
                for s in r.get("sites") or []):
            files.add(_key(os.path.join(root, str(r["where"]))))
    for s in (res.get("currency") or {}).get("sections") or []:
        if isinstance(s, dict) and any(_key(os.path.join(root, f)) == dk for f in (s.get("files") or {})):
            for c in s.get("copies") or []:
                if isinstance(c, dict) and c.get("file"):
                    files.add(_key(os.path.join(root, c["file"])))
    by = {_key(r["path"]): r for r in rows}
    mine = [by[f] for f in sorted(files) if f in by]
    if not mine:
        return ("no law file stands behind it in the last check (%s): no quotation of it was found in a law file and "
                "no CFR section it cites has a copy" % _show(rec.get("at"))), []
    dated = [r for r in mine if r["confirmed"]]
    never = [r for r in mine if not _day(r["checked"])[0]]
    if not dated:
        return "%d law file(s) behind it, none with a date" % len(mine), mine
    old = min(dated, key=lambda r: r["confirmed"])
    return ("law as of %s - the oldest «confirmed» day of the %d law file(s) its quotations were found in or its CFR "
            "citations have a copy of (%s); never confirmed at the publisher, downloaded only: %d"
            % (old["confirmed"].isoformat(), len(mine), old["file"], len(never))), mine


# ------------------------------------------------------------------------------------------- the views
def _row_line(r):
    asof = ("%s %s" % (r["as_of"], r["as_of_how"])).strip() if r["as_of"] else "-"
    if r["as_of"] and "Current as of" in r["as_of_how"]:
        asof += " (the Policy Manual's newest update, any chapter - not the day this one changed)"
    s = r.get("stated")
    got = "%s%s" % (_show(r["downloaded"]), " (index)" if r["downloaded_from"] == "index" else "") \
        if r["downloaded"] else ("never by krokai - stated %s: %s%s" % (    # K417: a statement, not a download day
            _show(s["at"]), s["how"], ", from %s" % s["source"] if s["source"] else "") if s else "no record")
    chk = "%s (%s)" % (_show(r["checked"]), r["checked_how"]) if r["checked"] else "never"
    return "  %s | %s | downloaded %s | as of %s | confirmed at the publisher %s%s" % (
        r["file"], r["citation"] or "-", got, asof, chk, " | " + r["newer"] if r["newer"] else "")


def render(cfg, drafts=(), show_all=False, printer=print):
    """`krokai dates [draft ...]`. Exit 0; 1 when a draft cannot be read or the register / log cannot."""
    root = cfg.root
    rows, problem = law_rows(cfg)
    code = 0
    printer("Dates of this matter - written by krokai, never typed. Today: %s on this machine (%s UTC); days are "
            "counted on this machine's calendar, UTC stamps shown as written." % (_today().isoformat(),
                                                                                   _today(True).isoformat()))
    printer("A model's memory of the law is older than every date below; the files and these dates are the record.")
    if problem:
        printer("🔴 the law register cannot be read: %s" % problem)
        code = 1
    printer("")
    cur = [r for r in rows if r["current"]]
    got = sorted(d for d in (_day(r["downloaded"])[0] for r in rows) if d)
    never = [r for r in cur if not r["checked"]]
    printer("Law files: %d in the sources folders (%d current, %d older editions)" % (len(rows), len(cur),
                                                                                    len(rows) - len(cur)))
    _o, oproblem = origins_read(root)
    if oproblem:
        printer("🔴 law origins: %s" % oproblem)
        code = 1
    if rows:
        printer("  downloaded: %s" % ("%s .. %s" % (got[0], got[-1]) if got else "no date recorded"))
        said = [r for r in rows if r.get("stated")]
        bare = [r for r in rows if not r["downloaded"] and not r.get("stated")]
        if said:                                      # K417: never counted as downloaded
            by = {}
            for r in said:
                by[r["stated"]["how"]] = by.get(r["stated"]["how"], 0) + 1
            printer("  never downloaded by krokai, origin stated (`krokai intake --existing`): %d - %s"
                    % (len(said), ", ".join("%s %d" % (w, by[w]) for w in HOW_WORDS if by.get(w))))
        if bare:
            printer("  no record at all - neither downloaded by krokai nor stated: %d. Under `check --filing` a clean "
                    "verdict on one is NOT CHECKED: download it through krokai, or state how its text got here "
                    "(`krokai intake --existing <file or folder> --how %s --apply`)" % (len(bare), "|".join(HOW_WORDS)))
        printer("  confirmed at the publisher (`krokai library --refresh`): %d of %d current file(s); never: %d"
                % (len(cur) - len(never), len(cur), len(never)))
        dated = [r for r in cur if r["confirmed"]]
        if dated:
            o = min(dated, key=lambda r: r["confirmed"])
            printer("  the oldest «confirmed» day (the later of downloaded / last confirmed): %s, %d day(s) ago - %s"
                    % (o["confirmed"].isoformat(), (_today() - o["confirmed"]).days, o["file"]))
        newer = [r for r in cur if r["newer"].startswith("NEW EDITION")]
        if newer:
            printer("  🔴 a newer edition is known at the publisher and not taken in: %d file(s) - `krokai library "
                    "--refresh --apply`" % len(newer))
        shown = rows if show_all else rows[:ROWS_SHOWN]
        printer("")
        for r in shown:
            printer(_row_line(r))
        if len(shown) < len(rows):
            printer("  ... %d more (`krokai dates --all`)" % (len(rows) - len(shown)))
    box = _inbox(root)
    if box:
        printer("")
        printer("Inbox (downloaded, not taken in - not a source): %s" % ", ".join(
            "%s (%s)" % (n, _show(at) if at else "no record") for n, at in box))
    asked = _ecfr_asked(root)
    if asked:
        printer("")
        printer("eCFR change lists (`krokai check --ecfr`): %s" % "; ".join(
            "title %s asked %s%s" % (t, _show(a), ", current through %s" % u if u else "") for t, a, u in asked))
    entries, lproblem = log_read(root)
    printer("")
    if lproblem:
        printer("🔴 research log: %s" % lproblem)
        code = 1
    elif entries:
        printer("Web research (`krokai research`): %d entr%s, the newest:" % (len(entries), "y" if len(entries) == 1
                                                                              else "ies"))
        for e in entries[-3:][::-1]:
            printer("  " + _entry_line(e))
    else:
        printer("Web research: no entry - no web search of this matter has a date. Record one: `krokai research add`.")
    for d in drafts:
        printer("")
        if not os.path.isfile(d):
            printer("%s: 🔴 no such file" % d)
            code = 1
            continue
        text, _mine = draft_law(cfg, d, rows)
        printer("%s: %s" % (_rel(os.path.abspath(d), root), text))
    return code


def anchor_facts(cfg):
    """Lines for the SessionStart hook: facts, not orders (see `hooks/session_anchor.py`)."""
    rows, problem = law_rows(cfg)
    if problem:
        return ["- Law dates: the register cannot be read (%s)." % problem]
    cur = [r for r in rows if r["current"]]
    out = []
    if cur:
        got = sorted(d for d in (_day(r["downloaded"])[0] for r in cur) if d)
        dated = [r for r in cur if r["confirmed"]]
        o = min(dated, key=lambda r: r["confirmed"]) if dated else None
        out.append("- Law dates (`krokai dates`): %d law file(s), downloaded %s; confirmed at the publisher: %d, never: "
                   "%d%s. A model's memory of the law is older than these files."
                   % (len(cur), "%s .. %s" % (got[0], got[-1]) if got else "with no recorded date",
                      sum(1 for r in cur if r["checked"]), sum(1 for r in cur if not r["checked"]),
                      "; the oldest «confirmed» day %s (%s)" % (o["confirmed"].isoformat(), o["file"]) if o else ""))
    entries, lproblem = log_read(cfg.root)
    if lproblem:
        out.append("- Web research log: %s." % lproblem)
    elif entries:
        out.append("- Web research log: %d entr%s, the newest %s - «%s»." % (
            len(entries), "y" if len(entries) == 1 else "ies", _show(entries[-1].get("at")),
            entries[-1].get("searched", "")))
    else:
        out.append("- Web research log: empty - no web search of this matter has a date.")
    return out


def close_line(cfg, info=None):
    """`(line, gated)` for `krokai close` [10] - advisory: never gated, never the exit code. `info` (a dict, when
    given) gets «absent»: True when the matter holds no law file yet (K416: `krokai next --json` says «absent»)."""
    rows, problem = law_rows(cfg)
    if problem:
        return "[10] law dates (advisory): the register cannot be read - %s  🟡" % problem, False
    cur = [r for r in rows if r["current"]]
    if not cur:
        if info is not None:
            info["absent"] = True
        return "[10] law dates (advisory): no law file yet  OK", False
    old = [r for r in cur if r["confirmed"] is None or (_today() - r["confirmed"]).days > STALE_DAYS]
    if not old:
        return "[10] law dates (advisory): every law file confirmed within %d days  OK" % STALE_DAYS, False
    dated = [r for r in old if r["confirmed"]]
    o = min(dated, key=lambda r: r["confirmed"]) if dated else None
    return ("[10] law dates (advisory): %d of %d law file(s) not confirmed at the publisher within %d days%s - "
            "`krokai library --refresh` asks the publishers, `krokai dates` lists them  🟡"
            % (len(old), len(cur), STALE_DAYS, " (the oldest %s, %s)" % (o["confirmed"].isoformat(), o["file"])
                                            if o else "")), False
