"""K193b: the changes eCFR lists for a cited CFR section after the date of the copy `check` read - `check --ecfr`.

A matter's law folder is a snapshot, and a quotation of a section amended since reads VERIFIED: the old copy is the only
copy. K193 part 1 measured it on a real matter's filed papers (private record, 2026-12-09): half of one filed paper's
cited CFR sections, and three of another's four, carried a change eCFR lists after the copy the product read - one of
them a section eCFR lists as REMOVED - and every quotation of them read VERIFIED with nothing beside it. What this module
may say was measured there too:
  * The product knew no copy's date on that layout: no download record (the law was saved by other tools), and eCFR's
    versioner XML prints none (`hierarchy_metadata` reads `/on/_SUBSTITUTE_DATE_/...`). So a copy has two dates: C, the
    day of its TEXT - the register's edition date or a date the publisher prints (`fetch.edition_date`, the register's
    URL included) - and F, the day it was saved - the register's `fetched_at`, else the file's write time. Never the
    file NAME: on the one copy with both, the name held the save day and the URL a day earlier (a name is the saver's
    label, K028). With C unknown, F still bounds it from above: a change eCFR lists after F was not in the text the copy
    was taken from - said as dates, never as «your copy cannot hold it».
  * eCFR's versions list carries two dates per version, the amendment date and the issue date, and a NON-substantive
    version keeps its amendment date under a new issue date: the only version of 8 CFR part 204 eCFR issued after one
    matter's copy was saved is such a version of § 204.5, whose copy prints «exectuve» (K193). Which edit that version
    made is not proven - the texts that would show it are robots-forbidden (K193c). A version counts when EITHER date is
    after the copy's date B - C when known, else F (K193d) - a check on amendment dates alone misses that class.
  * eCFR lists sections, not paragraphs: a change to a section may leave the cited paragraph untouched, and the line
    says so. Its corrections list names the paragraph a correction touched - shown as eCFR prints it.

K193d - what the K193b panel (10 outside models, read whole by K193c) proved, each fixed where it is marked F1-F15:
a versions list comes in pages of 1 000 (F1); a dated copy's issue dates and corrections were held to the save day, so
the product's own eCFR download - dated two business days before it is saved - missed every change issued between (F2);
an annual edition was bounded at its year's last day (F3); an undated copy saved later decided over a dated one (F4);
a removal read red after a re-add and calm under an undated copy (F5); a lettered part cited in upper case never met
eCFR's lower case (F6);
a failing host was asked on (F7); a held cache changed the exit code (F8); the same first lists were asked every day
(F9); the corrections list's own age was never read (F10).

What leaves the machine: title and part numbers (`versions/title-8.json?part=214`, `corrections/title/8.json`), never a
draft's words or a file name. robots.txt is read first by the product's own reader (`refresh.read_robots`, RFC 9309):
www.ecfr.gov's file, read 2026-12-09, disallows `/api/versioner/v1/full/`, `/api/renderer/v1/content/`, `/on/`,
`/compare/` and `/search` - not the versions, titles or corrections lists. `titles.json` once a run: its
`meta.import_in_progress` stops the run, a title's `processing_in_progress` skips that title's lists. A random 3-11 s
between requests (`refresh.PACE`) or the host's Crawl-delay, whichever is longer; the product's User-Agent; no redirect
followed for a list (eCFR's bot wall answers a 302) - robots.txt's own redirects are followed as RFC 9309 asks, but one
to another host reads as unreachable (K193d, F13). A redirect, a 403, a 429, a 5xx or a network error stops the run (F7).
The answers are kept in `.krokai/ecfr.json`: `--ecfr` asks a list again after a day, and every later `check` reads the
cache offline and says how old it is - past a week it never says «no change».

Never a verdict, never the exit code (K111's rule, as `--courtlistener`): a change listed after the copy may not touch
the words quoted, and a list a day behind is no fact about the law in force.
"""
import calendar
import io
import json
import os
import random
import re
import time

from . import held
from .subsections import TIERS, _Sections, _fmt, _rel, _words_at, hits_of

BASE = "https://www.ecfr.gov"
CACHE = os.path.join(".krokai", "ecfr.json")
# K193d: 2 - a version-1 entry may hold only the first page of a part's list (F1), so it is asked again
CACHE_VERSION = 2
AGAIN_DAYS = 1          # `--ecfr` asks a list again once its answer is this old (eCFR is updated daily)
STALE_DAYS = 7          # past this a plain `check` never says «no change» (K193 D3)
MAX_REQUESTS = 30       # per run, robots.txt and titles.json included; the rest waits for the next run
TIMEOUT = 30
SHOW = 12               # sections with a change on the console; REPORT.md lists every one
PAGE_ROWS = 1000        # rows in one page of a versions list (its meta.per_page «1000», read 2026-12-09)
SKEW = 3600             # a stamp this far in the future is read as a clock difference, not as unreadable
# K261: the latest issue date a title's record can begin on. eCFR's reader aid «Using the eCFR Point-in-Time System»
# (read 2026-12-09): the eCFR «as it exists today and at points in time back to January 2017». Measured 2026-12-09 on
# nine titles: the first versions eCFR lists for a title share ONE issue date, from 2015-12-18 (title 1) to 2017-01-03
# - the day the text its record begins with was issued, never a change eCFR saw.
HISTORY = "2017-01-31"
TITLES ="/api/versioner/v1/titles.json"
VERSIONS = "/api/versioner/v1/versions/title-%s.json?part=%s"
PAGE = "&page=%d"
CORRECTIONS = "/api/admin/v1/corrections/title/%s.json"
TODAY = BASE + "/current/title-%s/section-%s"
HEADING = "## Cited regulations against eCFR's change lists (K193b)"
# eCFR's reader aid «Understanding the eCFR», read 2026-12-09 - quoted, never paraphrased.
VERIFY = ("eCFR's own reader aid: those relying on it for legal research «should verify their results against the most "
          "current official edition of the CFR, the daily Federal Register, and the List of CFR Sections Affected "
          "(LSA)»")
# K193d (F11): «How is the eCFR updated?», the same reader aid, read 2026-12-09.
TEMPORARY = ("and «The eCFR (like the annual editions of the CFR) does not include, or link to “temporary rules” or other "
             "regulations that will be in effect for less than one year.»")
DATES = ("On its dates eCFR says «users should always use the source citations provided in the eCFR to verify the "
         "effective date of the CFR content by reviewing the Federal Register document» - an amendment date here is "
         "eCFR's, not the Federal Register's effective date")
# K193d (F3): govinfo's annual cycle - «titles 1-16 are revised as of January 1 * titles 17-27 ... April 1 * titles
# 28-41 ... July 1 * titles 42-50 ... October 1» (govinfo.gov/help/cfr, read 2026-12-09).
REVISED = ((16, "01-01"), (27, "04-01"), (41, "07-01"), (50, "10-01"))
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def _n(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def _nat(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s or "")]


def _order(s):
    return (int(s["title"]) if s["title"].isdigit() else 0, _nat(s["section"].lower()))


def _secs_words(secs):
    """«3 sections of the CFR (titles 8, 20)» - K261: K193b's «3 CFR sections» reads as title 3 to a lawyer, a title
    the matter may never cite. A count never stands before «CFR»."""
    ts = sorted({s["title"] for s in secs}, key=_nat)
    return "%s of the CFR (%s %s)" % (_n(len(secs), "section"), "title" if len(ts) == 1 else "titles", ", ".join(ts))


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def _stamp(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def _epoch(s):
    try:
        return calendar.timegm(time.strptime(s or "", "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, OverflowError, TypeError):
        return None


def _day(x):
    """A day eCFR or the register gives, or "" (K193d, F12: a date of another shape compared as a string read every
    later string as «after»)."""
    return x if isinstance(x, str) and _DAY.fullmatch(x) else ""


def _int(x):
    try:
        return int(str(x).strip())
    except (TypeError, ValueError):
        return None


def _flat(x):
    return " ".join(str(x or "").split())


def _sid(s):
    """The section as eCFR names it - lower case (K193d, F6: asked for a lettered part in upper case, eCFR echoes the
    part and answers every identifier in lower case - probe 2026-12-09)."""
    return s.get("id") or s["section"].lower()


def _revised(year, title):
    t = _int(title)
    for last, md in REVISED:
        if t is not None and 1 <= t <= last:
            return "%s-%s" % (year, md)
    return ""


# ---------------------------------------------------------------------------------------------------- a copy's dates
def _register(root):
    """`({normalised path: (C, how, F, url)}, problem)` - the register's current file of each entry and every older
    edition it keeps."""
    from .fetch import RegistryError, _registry
    try:
        reg = _registry(root)
    except RegistryError:
        return {}, "the download register could not be read - every copy dated by its file time"
    out = {}
    for e in reg.values():
        if not isinstance(e, dict):
            continue
        if isinstance(e.get("path"), str):
            out[_norm(e["path"])] = (_flat(e.get("edition_date")), _flat(e.get("edition_source")),
                                     _day(_flat(e.get("fetched_at"))[:10]), _flat(e.get("url")))
        eds = e.get("editions") if isinstance(e.get("editions"), dict) else {}
        for p, x in eds.items():
            if isinstance(p, str) and isinstance(x, dict) and _norm(p) not in out:
                out[_norm(p)] = (_flat(x.get("edition_date")), _flat(x.get("edition_source")),
                                 _day(_flat(x.get("fetched_at"))[:10]), "")
    return out, ""


def copy_dates(path, regd, text_of, title=None):
    """`{"C", "C_how", "F", "F_how"}` of one copy (the module docstring says why these two and never the file name).
    `F_how`: «downloaded» (the register) or «file last written». A year-only edition (govinfo's annual print) is dated
    by govinfo's cycle for its `title` - the day the title is revised as of."""
    from .fetch import edition_date
    C, how, F, url = regd.get(_norm(path), ("", "", "", ""))
    fhow = "downloaded" if F else ""
    if not C:
        try:
            C, how = edition_date(text_of(path) or "", url)
        except Exception:                                                            # noqa: BLE001
            C = ""
    C = C if isinstance(C, str) and (_day(C) or re.fullmatch(r"\d{4}", C)) else ""
    if not F:
        try:
            F, fhow = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path))), "file last written"
        except OSError:
            F, fhow = "", ""
    if len(C) == 4:
        # K193d (F3): K193b bounded a year-only edition at its year's LAST day - govinfo revises each title once a year
        # «as of» one fixed day, so a 2024 print of title 8 holds the text of 2024-01-01 and every change of 2024 came
        # after it (panel K193b: 6 voices; govinfo's page read). A title outside the cycle leaves the copy undated.
        day = _revised(C, title)
        how = "the %s annual edition, revised as of %s (govinfo's cycle for title %s)" % (C, day, title) if day else ""
        C = day
    return {"C": C, "C_how": (how or "") if C else "", "F": F, "F_how": fhow if F else ""}


def _bound(c):
    """The copy's date B: C when known, else F (an upper bound for C)."""
    return (c or {}).get("C") or (c or {}).get("F") or ""


def _decider(copies):
    """K193d (F4): the newest DATED copy decides - a file time only bounds a text's day from above, so an undated copy
    saved later may hold an older text (K193b let the later file time win; panel K193b: 6 voices). An undated copy
    decides only when no copy is dated."""
    dated = [c for c in copies or () if c.get("C")]
    if dated:
        return max(dated, key=lambda c: (c["C"], c.get("F") or ""))
    return max(copies, key=lambda c: c.get("F") or "") if copies else None


# ------------------------------------------------------------------------------------------------- offline: the scan
def scan(docs, rows, packs, keymap, corpus, root=None, tiers=TIERS, now=None):
    """Offline, inside `check`: every CFR section cited in tiers A+B, the copies of its own text on disk with their
    dates, the quotations standing in it - then what the cache of eCFR's lists says (`evaluate`)."""
    try:
        return _scan(docs, rows, packs, keymap, corpus, root, tiers, now)
    except Exception as exc:                                                         # noqa: BLE001
        # K193d (F8): an advisory that raises must not take `check` with it - K193b let a corrupt cache field stop
        # `check` with a traceback, and a held cache file reach cli.py's FileHeld -> exit 2, although the feature
        # promises never to touch the exit code (panel K193b: 8 of 10 voices).
        return {"source": "eCFR", "tiers": tiers, "sections": [], "failed": type(exc).__name__}


def _scan(docs, rows, packs, keymap, corpus, root, tiers, now):
    secs = _Sections(corpus, keymap)
    regd, problem = _register(root) if root else ({}, "")
    memo = {}

    def dated(p, title):
        k = (_norm(p), title)
        if k not in memo:            # K193d (F15): one part file holds many sections - its date is read once a scan
            memo[k] = copy_dates(p, regd, corpus.text_of, title=title)
        return dict(memo[k])

    by = {}
    for t, rel, body, _m in docs:
        if t[:1] not in tiers:
            continue
        for h in hits_of(body, packs):
            if h.get("kind") != "cfr" or h.get("how") == "not resolved" or not h.get("key") or not h.get("sec"):
                continue
            k = (str(h["key"][1]), h["sec"].lower())          # K193d (F6): «NNNA.N» and «NNNa.N» are one section
            s = by.get(k)
            if s is None:
                s = by[k] = {"title": k[0], "section": h["sec"], "id": k[1], "part": k[1].split(".")[0],
                             "label": "%s CFR § %s" % (k[0], h["sec"]), "count": 0, "files": {}, "paths": {},
                             "_hit": h}
            s["count"] += 1
            s["files"][rel] = s["files"].get(rel, 0) + 1
            if h.get("path"):
                p = _fmt(h["path"])
                s["paths"][p] = s["paths"].get(p, 0) + 1
    readers = {}
    for k, s in by.items():
        got = [(p, r) for p, r in secs.holders(s.pop("_hit")) if hasattr(r, "spans")]
        s["copies"] = [dict(dated(p, s["title"]), file=_rel(p, root)) for p, _r in got]
        readers[k] = [(_norm(p), r, c["file"]) for (p, r), c in zip(got, s["copies"])]
        s["quotes"] = []
    # D5: a quotation is held to the newest copy holding its WORDS - a quotation found only in an older copy of the
    # section has more changes after it than the section's line says.
    for row in rows or ():
        w = row.get("where_abs")
        if not w or not row.get("quote") or not any((x.get("tier") or "")[:1] in tiers for x in row.get("sites") or ()):
            continue
        w = _norm(w)
        for k, rs in readers.items():
            mine = [r for p, r, _f in rs if p == w]
            if not mine or not _words_at(mine[0], row["quote"]):
                continue
            by[k]["quotes"].append({"quote": row["quote"][:300], "verdict": row.get("verdict", ""),
                                    "in": [f for _p, r, f in rs if _words_at(r, row["quote"])]})
    cur = {"source": "eCFR", "tiers": tiers, "sections": sorted(by.values(), key=_order), "register_problem": problem}
    cache, cproblem = load(root) if root else (_empty(), "")
    cur["cache_problem"] = cproblem
    evaluate(cur, cache, now=now)
    return cur


def _versions_of(cache, s):
    e = (cache.get("parts") or {}).get("%s/%s" % (s["title"], s["part"].lower()))
    if not isinstance(e, dict) or e.get("v") != CACHE_VERSION or not isinstance(e.get("versions"), list):
        return None, None
    sid = _sid(s)
    return [v for v in e["versions"] if isinstance(v, dict) and str(v.get("id") or "").lower() == sid], e


def _corrections_of(cache, s):
    """The corrections naming the section, its part with no section, or its title with no part."""
    e = (cache.get("titles") or {}).get(s["title"])
    if not isinstance(e, dict):
        return None, {}
    if e.get("v") != CACHE_VERSION or not isinstance(e.get("corrections"), list):
        return None, e
    sid, part = _sid(s), s["part"].lower()
    return [x for x in e["corrections"] if isinstance(x, dict) and (
        str(x.get("section") or "").lower() == sid
        or (not x.get("section") and str(x.get("part") or "").lower() in (part, "")))], e


def _vkey(v):
    return (_day(v.get("a")), _day(v.get("i")))


def _title_start(cache, title):
    """The earliest issue date of any version of `title` in the cache - where eCFR's record of the title begins, as far
    as the cited parts show it (K261)."""
    days = [_day(v.get("i")) for k, e in (cache.get("parts") or {}).items()
            if str(k).split("/")[0] == title and isinstance(e, dict) and e.get("v") == CACHE_VERSION
            and isinstance(e.get("versions"), list) for v in e["versions"] if isinstance(v, dict)]
    days = [d for d in days if d]
    return min(days) if days else ""


def _start(vs, t0):
    """The version eCFR's record of the section begins with - its first version, issued on its title's first day `t0`,
    that day no later than `HISTORY` - or None. K261: K193b named it «the newest earlier change, amendment date <that
    day>» on a live run; it is the text eCFR started from. A section ADDED later has a later first issue date: that
    first version is a change. The ceiling keeps a title known only by a part made later (every first version an
    addition) from reading as a start."""
    if not vs or not t0 or t0 > HISTORY:
        return None
    # by issue date: nothing of the title is issued before `t0`, so the section has a start iff its first issue is `t0`
    first = min(vs, key=lambda v: (_day(v.get("i")) or "9999-99-99", _day(v.get("a"))))
    return first if _day(first.get("i")) == t0 else None


def _kind(v):
    return {"kind": "removed" if v.get("r") is True else "amended" if v.get("s") is True else "non-substantive",
            "amendment_date": _day(v.get("a")), "issue_date": _day(v.get("i"))}


def _after(vs, cs, c, start=None):
    """`(items, newest earlier, part notes, title notes, begins, before)` - what eCFR lists after copy `c`'s date B (C
    when known, else F): every version whose amendment OR issue date is after B, every correction made after B to an
    error that stood on or before it; with C unknown, the newest version on or before B (it may or may not be in the
    copy). A correction that names no section is a note (it may touch the section or not), never a change of it (K193d,
    F11).
    K193d (F2): K193b held the issue dates and the corrections to F even when C was known - the product's own eCFR
    download is dated two business days before it is saved, so every version issued between was missed (panel K193b: 7
    voices); and an error made after B was never in the copy (`occurred`).
    K261: `start` (`_start`) is never a change - `begins` is its issue date when no other version stands on or before B
    (C unknown), `before` when B is earlier (eCFR's lists do not reach back to the copy's date). The newest earlier is
    the version's item, not its bare amendment date: a non-substantive revision keeps the amendment date of the version
    it revises - one issued years after a section's start read as a change made on the start's day."""
    B = _bound(c)
    items, earlier, notes, tnotes, begins, before = [], {}, [], [], "", ""
    vs = sorted(vs, key=_vkey)
    for k, v in enumerate(vs):
        a, i = _vkey(v)
        if v is start:
            if B and i > B:
                before = i
            elif not (c or {}).get("C"):
                begins = i
            continue
        if B and (a > B or i > B):
            x = _kind(v)
            if x["kind"] == "removed":
                # K193d (F5): a section eCFR lists again after a removal is no longer removed
                back = next((w for w in vs[k + 1:] if w.get("r") is not True), None)
                if back is not None:
                    x["again"] = _day(back.get("a")) or _day(back.get("i"))
            items.append(x)
        elif not (c or {}).get("C") and (a or i):
            earlier = _kind(v)
    if earlier:
        begins = ""
    for x in sorted(cs or (), key=lambda x: _day(x.get("corrected"))):
        done, began = _day(x.get("corrected")), _day(x.get("occurred"))
        if not B or not done or done <= B or (began and began > B):
            continue
        y = {"kind": "correction", "corrected": done, "action": str(x.get("action") or ""), "fr": str(x.get("fr") or ""),
             "occurred": began}
        (items if x.get("section") else notes if x.get("part") else tnotes).append(y)
    return items, earlier, notes, tnotes, begins, before


def _asked(e, now):
    """`(stamp, age in whole days)` of a list - the age None when the stamp is unreadable or in the future (K193d,
    F12: a number or a future stamp read as «today»)."""
    st = e.get("asked") if isinstance(e, dict) and isinstance(e.get("asked"), str) else ""
    t = _epoch(st)
    if t is None or t > now + SKEW:
        return st, None
    return st, max(0, int((now - t) // 86400))


def evaluate(cur, cache, now=None, run=None):
    """Per section, from the cache only: `state` («changed»; «none» - a dated copy, nothing after it; «undated» -
    nothing after the save day of a copy whose own date is unknown; «incomplete» - the lists cannot say «nothing»,
    `incomplete` says why; «stale», «not asked», «unlisted», «no copy», «unknown»), the deciding copy, the items after
    it, the list's age; per quotation in an older copy, its own items."""
    now = time.time() if now is None else now
    if run is not None:
        cur["run"] = run
    t0s = {}
    for s in cur.get("sections") or ():
        for k in ("state", "decider", "items", "earlier", "begins", "list", "removed_now", "newest", "removed_before",
                  "incomplete", "notes", "title_notes", "newer_undated"):
            s.pop(k, None)
        for q in s.get("quotes") or ():
            q.pop("items", None)
            q.pop("copy", None)
        copies = s.get("copies") or []
        dec = _decider(copies)
        if dec is not None:
            s["decider"] = dec["file"]
        vs, pe = _versions_of(cache, s)
        if vs is None:
            s["state"] = "not asked"
            continue
        cs, te = _corrections_of(cache, s)
        pa, pt = _asked(pe, now)
        ca, ct = _asked(te, now) if cs is not None else ("", None)
        # K193d (F10): the corrections list has an age of its own - K193b read only the part's
        ages = [pt] + ([ct] if cs is not None else [])
        age = None if None in ages else max(ages)
        s["list"] = {"asked": pa, "age_days": age, "stale": age is None or age > STALE_DAYS, "corrections": cs is not None,
                     "corrections_asked": ca, "current_through": _day(te.get("up_to_date_as_of")),
                     "complete": not pe.get("incomplete")}
        vs = sorted(vs, key=_vkey)
        last = vs[-1] if vs else {}
        s["removed_now"] = last.get("r") is True
        s["newest"] = _day(last.get("a"))
        if not vs:
            if pe.get("incomplete"):
                s["state"], s["incomplete"] = "incomplete", _part_short(s, pe)
            else:
                s["state"] = "unlisted"
            continue
        B = _bound(dec)
        if s["title"] not in t0s:
            t0s[s["title"]] = _title_start(cache, s["title"])
        start = _start(vs, t0s[s["title"]])
        s["items"], s["earlier"], notes, tnotes, begins, before = _after(vs, cs, dec or {}, start)
        if begins:
            s["begins"] = begins
        if notes:
            s["notes"] = notes
        if tnotes:
            s["title_notes"] = tnotes
        la, li = _vkey(last)
        if s["removed_now"] and not (B and (la > B or li > B)):
            # K193d (F5): the newest version is a removal on or before the copy's date - K193b said nothing (an
            # undated copy saved after the removal read «undated»), though the section stands in eCFR no more
            s["removed_before"] = {"amendment_date": la, "issue_date": li}
        if dec and dec.get("C"):
            nu = sorted(c["file"] for c in copies if not c.get("C") and (c.get("F") or "") > dec["C"])
            if nu:
                s["newer_undated"] = nu
        why = ""
        if pe.get("incomplete"):
            why = _part_short(s, pe)
        elif any(_vkey(v) == ("", "") for v in vs):
            why = "eCFR's list names a version with no date krokai can read"
        elif cs is None:
            why = "the corrections list for title %s was not asked" % s["title"]
        elif before:
            # K261: K193b called the version eCFR's record begins with a change after such a copy
            why = ("eCFR's record of this section begins %s, after %s, the date krokai reads for your copy - a change "
                   "between is not in its lists" % (before, B))
        if s["items"] or s.get("removed_before"):
            s["state"] = "changed"
            if why:
                s["incomplete"] = why
        elif not copies:
            s["state"] = "no copy"
        elif why:
            s["state"], s["incomplete"] = "incomplete", why
        elif s["list"]["stale"]:
            s["state"] = "stale"
        elif not B:
            s["state"] = "unknown"
        elif s["list"]["current_through"] and s["list"]["current_through"] < B:
            # K193d (F11): eCFR is current through a day before the copy's date - a change after that day is not in
            # its lists yet, so their silence is no «no change»
            s["state"], s["incomplete"] = "incomplete", ("eCFR's lists are current through %s, before your copy's date"
                                                        % s["list"]["current_through"])
        elif not dec.get("C"):
            # nothing after the day the copy was SAVED - but with its own date unknown, «no change after your copy» would
            # claim the copy holds every earlier change; it is said as what it is
            s["state"] = "undated"
        else:
            s["state"] = "none"
        for q in s.get("quotes") or ():
            mine = [c for c in copies if c["file"] in q["in"]]
            if not mine or dec is None:
                continue
            best = _decider(mine)
            q["copy"] = best["file"]
            if best is not dec and _bound(best) < _bound(dec):
                q["items"] = _after(vs, cs, best, start)[0]
    return cur


def _part_short(s, pe):
    return "eCFR's list for %s CFR part %s was read only in part (%s)" % (s["title"], s["part"], pe.get("incomplete"))


# --------------------------------------------------------------------------------------------- the cache and the net
def _empty():
    return {"parts": {}, "titles": {}}


def load(root):
    p = os.path.join(root, CACHE)
    if not os.path.exists(p):
        return _empty(), ""
    try:
        data = json.loads(io.open(p, encoding="utf-8").read())
        if not (isinstance(data, dict) and isinstance(data.get("parts", {}), dict)
                and isinstance(data.get("titles", {}), dict)):
            raise ValueError("not a cache")
    except (OSError, ValueError) as exc:
        return _empty(), "%s unreadable (%s) - read as empty; `--ecfr` asks every list again" % (
            CACHE, type(exc).__name__)
    return {"parts": dict(data.get("parts") or {}), "titles": dict(data.get("titles") or {})}, ""


def save(root, cache):
    p = os.path.join(root, CACHE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    doc = {"_doc": "krokai check --ecfr: eCFR's versions list per cited part (every page) and corrections list per "
                   "cited title (K193b; version 2 since K193d), as asked on `asked` (UTC). Asked again after %d day(s); "
                   "a plain check past %d days calls a list stale." % (AGAIN_DAYS, STALE_DAYS),
           "parts": cache.get("parts") or {}, "titles": cache.get("titles") or {}}
    tmp = "%s.%d.krokai-tmp" % (p, os.getpid())      # K193d (F8): one temp name per process - two checks at once
    try:
        with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True))
        held.replace(tmp, p, temp=True)       # K107c
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _fresh(e, now):
    """An answer `--ecfr` need not ask again: this version, read whole, under a day old (K193d, F12: a stamp in the
    future is no fresh answer)."""
    if not isinstance(e, dict) or e.get("v") != CACHE_VERSION or e.get("incomplete"):
        return False
    t = _epoch(e.get("asked") if isinstance(e.get("asked"), str) else "")
    return t is not None and -SKEW <= now - t < AGAIN_DAYS * 86400


def _get(url):
    """`(status, data, why)` - one GET by the product's client; a redirect is an answer, never followed."""
    import requests
    from .fetch import _UA
    try:
        r = requests.get(url, timeout=TIMEOUT, allow_redirects=False,
                         headers={"User-Agent": _UA, "Accept": "application/json"})
    except Exception as exc:                                                         # noqa: BLE001
        return None, None, "eCFR not reachable (%s)" % type(exc).__name__
    code = getattr(r, "status_code", 0)
    if code != 200:
        hd = getattr(r, "headers", None)
        wait = _flat(hd.get("Retry-After") if hasattr(hd, "get") else "")[:40]
        return code, None, "HTTP %d%s%s" % (code, " - a redirect, not followed" if 300 <= code < 400 else "",
                                            " (Retry-After %s)" % wait if wait else "")
    try:
        return code, json.loads((r.content or b"").decode("utf-8")), ""
    except (ValueError, UnicodeDecodeError):
        return code, None, "an answer krokai cannot read"


def _stops(code):
    """K193d (F7): K193b stopped only on a 429 and asked on through a redirect (eCFR's bot wall), a 403, a 5xx or a dead
    network - every later request hammered a host that had said no (panel K193b: 9 of 10 voices)."""
    return code is None or 300 <= code < 400 or code in (401, 403, 429) or code >= 500


def _versions(data, part):
    """`(rows, total pages, result count, rows in the answer)` of one page of a part's versions list, or None."""
    if not isinstance(data, dict) or not isinstance(data.get("content_versions"), list):
        return None
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    if str(meta.get("part") or part).lower() != part.lower():
        return None                                       # an answer for another part is no answer for this one
    rows = [{"id": str(v["identifier"]).lower(), "a": _day(v.get("amendment_date")), "i": _day(v.get("issue_date")),
             "s": v.get("substantive") is True, "r": v.get("removed") is True}
            for v in data["content_versions"] if isinstance(v, dict) and v.get("identifier")]
    return rows, _int(meta.get("total_pages")), _int(meta.get("result_count")), len(data["content_versions"])


def _corrections(data, title):
    if not isinstance(data, dict) or not isinstance(data.get("ecfr_corrections"), list):
        return None
    out = []
    for x in data["ecfr_corrections"]:
        if not isinstance(x, dict):
            continue
        refs = x.get("cfr_references") if isinstance(x.get("cfr_references"), list) else []
        for ref in refs:
            h = ref.get("hierarchy") if isinstance(ref, dict) and isinstance(ref.get("hierarchy"), dict) else {}
            if str(h.get("title") or x.get("title") or "") != title:
                continue
            sec = _flat(h.get("section")).lower()
            # K193d (F11): a correction naming a section and no part takes the section's part (K193b dropped it); one
            # naming neither is kept as a note on the title
            part = _flat(h.get("part")).lower() or (sec.split(".")[0] if "." in sec else "")
            out.append({"part": part, "section": sec, "action": _flat(x.get("corrective_action"))[:200],
                        "corrected": _day(x.get("error_corrected")), "occurred": _day(x.get("error_occurred")),
                        "fr": _flat(x.get("fr_citation"))})
    return out


def plan(cache, parts, titles, now):
    """The lists `--ecfr` asks, in order (K193d, F9): the corrections lists first - one per title, every section of it
    needs it - then the parts; within each, a list never asked (or read only in part) first, then the oldest answer.
    K193b asked the parts in number order and the corrections last: with more lists than one run's requests the same
    first parts were asked every day and the rest - the corrections included - never (panel K193b: 5 voices)."""
    def oldest(e):
        t = _epoch(e.get("asked")) if (isinstance(e, dict) and e.get("v") == CACHE_VERSION and not e.get("incomplete")
                                       and isinstance(e.get("asked"), str)) else None
        return (t is not None, t or 0)
    need_t = [t for t in titles if not _fresh(cache["titles"].get(t), now)]
    need_p = [tp for tp in parts if not _fresh(cache["parts"].get("%s/%s" % tp), now)]
    return ([("title", t) for t in sorted(need_t, key=lambda t: oldest(cache["titles"].get(t)))]
            + [("part", tp) for tp in sorted(need_p, key=lambda tp: oldest(cache["parts"].get("%s/%s" % tp)))])


def ask(cur, root, sleep=None, clock=None, rng=None):
    """`check --ecfr`: robots.txt first, titles.json once, the versions list of each cited part (every page) and the
    corrections list of each cited title - each skipped while its cached answer is whole and under a day old. Returns
    `(cache, run)`."""
    from .refresh import PACE, read_robots, read_titles
    sleep, clock, rng = sleep or time.sleep, clock or time.time, rng or random
    cache, problem = load(root)
    now = clock()
    parts = sorted({(s["title"], s["part"].lower()) for s in cur.get("sections") or ()},
                   key=lambda tp: (_nat(tp[0]), _nat(tp[1])))
    titles = sorted({t for t, _p in parts}, key=_nat)
    todo = plan(cache, parts, titles, now)
    run = {"at": _stamp(now), "requests": 0, "asked": [], "not_asked": [], "stopped": "", "cache_problem": problem,
           "from_cache": len(parts) - len([1 for w, _x in todo if w == "part"]), "save_problem": ""}
    if not todo:
        return cache, run
    rb = read_robots(BASE, same_host=True)
    run["requests"] += 1
    if not rb.reachable:
        run["stopped"] = rb.note
        return cache, run
    delay = rb.delay or 0.0

    def pause():
        sleep(max(delay, rng.uniform(*PACE)))

    def get(url, label):
        pause()
        code, data, why = _get(url)
        run["requests"] += 1
        if _stops(code):
            msg = why if code is None else "eCFR answered %s%s" % (why, " (too many requests)" if code == 429 else "")
            run["stopped"] = "%s: %s - the rest is not asked this run" % (label, msg)
        return data, why

    if not rb.allows(BASE + TITLES):
        run["stopped"] = "robots.txt disallows eCFR's titles list"
        return cache, run
    pause()
    rows, why = read_titles(BASE)
    run["requests"] += 1
    if rows is None:
        run["stopped"] = "eCFR's titles list: %s" % why
        return cache, run
    busy = set()
    for t in titles:
        e = cache["titles"].get(t) if isinstance(cache["titles"].get(t), dict) else {}
        row = rows.get(t) if isinstance(rows.get(t), dict) else {}
        e["up_to_date_as_of"] = _day(_flat(row.get("up_to_date_as_of")))
        cache["titles"][t] = e
        if row.get("processing_in_progress"):
            busy.add(t)
    for what, x in todo:
        label = ("%s CFR part %s" % x) if what == "part" else "the corrections to title %s" % x
        url = BASE + (VERSIONS % x if what == "part" else CORRECTIONS % x)
        if run["stopped"]:
            run["not_asked"].append([label, run["stopped"]])
            continue
        if (x[0] if what == "part" else x) in busy:
            # K193d (F7): eCFR's own «busy» flag for one title - its lists may be half written
            run["not_asked"].append([label, "eCFR is reprocessing title %s right now (titles.json "
                                            "processing_in_progress) - asked again next run" % (x[0] if what == "part"
                                                                                                else x)])
            continue
        if run["requests"] >= MAX_REQUESTS:
            run["not_asked"].append([label, "past this run's %d requests - `krokai check --ecfr` again asks the rest"
                                     % MAX_REQUESTS])
            continue
        if not rb.allows(url):
            run["not_asked"].append([label, "robots.txt disallows it"])
            continue
        data, why = get(url, label)
        if run["stopped"]:
            run["not_asked"].append([label, run["stopped"]])
            continue
        if what == "title":
            got = _corrections(data, x)
            if got is None:
                run["not_asked"].append([label, why or "an answer krokai cannot read"])
                continue
            cache["titles"][x].update(asked=_stamp(clock()), v=CACHE_VERSION, corrections=got)
            run["asked"].append(label)
            continue
        got = _versions(data, x[1])
        if got is None:
            run["not_asked"].append([label, why or "an answer krokai cannot read"])
            continue
        vrows, total, count, raw = got
        # K193d (F1): eCFR answers a versions list in pages of 1 000 (40 CFR part 60: 3 936 versions on 4 pages, probe
        # 2026-12-09) and K193b read page 1 as the whole list - a section on page 2 read «unlisted», a change there
        # was missed under a calm line (panel K193b: 6 voices). Every page is asked; a list read in part is kept as
        # such and never says «nothing».
        short, page = "", 1
        while not short and total and page < total:
            page += 1
            purl = url + PAGE % page
            if run["requests"] >= MAX_REQUESTS:
                short = "page %d of %d not read - past this run's %d requests" % (page, total, MAX_REQUESTS)
            elif not rb.allows(purl):
                short = "page %d of %d not read - robots.txt disallows it" % (page, total)
            else:
                data, why = get(purl, label)
                more = None if run["stopped"] else _versions(data, x[1])
                if more is None:
                    short = "page %d of %d not read - %s" % (page, total, why or "an answer krokai cannot read")
                else:
                    vrows += more[0]
                    raw += more[3]
        if not short and count is not None and raw != count:
            short = "eCFR counted %d versions, krokai read %d" % (count, raw)
        if not short and not total and raw >= PAGE_ROWS:
            short = "a full page of %d versions and no page count" % raw
        e = {"asked": _stamp(clock()), "v": CACHE_VERSION, "versions": vrows}
        if short:
            e["incomplete"] = short
        cache["parts"]["%s/%s" % x] = e
        run["asked"].append(label + (" (read in part: %s)" % short if short else ""))
    try:
        save(root, cache)
    except Exception as exc:                                                         # noqa: BLE001
        # K193d (F8): a held, read-only or blocked cache file is a note - the answers serve this run
        run["save_problem"] = ("eCFR's answers could not be kept in %s (%s) - this run uses them; the next "
                               "`check --ecfr` asks again" % (CACHE, type(exc).__name__))
    return cache, run


# ------------------------------------------------------------------------------------------------------ the sentences
def _copy_phrase(c):
    if not c:
        return "with no copy of the section's own text on disk"
    if c.get("C"):
        return "after your copy's date %s (%s)" % (c["C"], c.get("C_how") or "a date it prints")
    if c.get("F_how") == "downloaded":
        return "after your copy was downloaded (%s; no date krokai could read in it)" % c["F"]
    if c.get("F"):
        return ("after your copy's file was last written (%s; no download record, no date krokai could read in it - the "
                "day its text dates from is unknown)" % c["F"])
    return "after your copy (its date is unknown and its file time unreadable)"


def _before_phrase(c):
    if not c:
        return "and no copy of the section's own text is on disk to date"
    if c.get("C"):
        return ("on or before your copy's date %s (%s) - a copy of that day should not hold the section: check which text "
                "it holds" % (c["C"], c.get("C_how") or "a date it prints"))
    if c.get("F"):
        return ("on or before the day your copy was downloaded or its file last written (%s) - the day its text dates "
                "from is unknown, so it may predate the removal" % c["F"])
    return "and your copy's date is unknown"


def _item(x):
    # K193d (F11): «amendment date» is eCFR's own field - K193b called it «effective», which eCFR's reader aid warns
    # it may not be (amendments of adjacent days are codified under the last one's date)
    if x["kind"] == "removed":
        return "REMOVED, amendment date %s" % (x["amendment_date"] or x["issue_date"] or "unknown") + (
            ", listed again %s" % x["again"] if x.get("again") else "")
    if x["kind"] == "amended":
        if not x["amendment_date"]:
            return "an amendment issued %s" % x["issue_date"]
        return "amendment date %s" % x["amendment_date"] + (
            " (issued %s)" % x["issue_date"] if x["issue_date"] not in ("", x["amendment_date"]) else "")
    if x["kind"] == "non-substantive":
        return "a non-substantive revision issued %s" % (x["issue_date"] or x["amendment_date"])
    return "a correction «%s» made %s (%s)" % (x["action"], x["corrected"], x["fr"] or "no FR citation")


def _red(s):
    # K193d (F5): red only while eCFR's NEWEST version of the section is a removal - K193b reddened any removal, also
    # one eCFR lists the section again after (panel K193b: 9 of 10 voices)
    return bool(s.get("removed_now"))


def _earlier(s):
    """The newest earlier change to print, or {} - never the removal the line already names as the newest version."""
    e, rb = s.get("earlier"), s.get("removed_before") or {}
    if not isinstance(e, dict) or not e:
        return {}
    if rb and e.get("kind") == "removed" and (e.get("amendment_date"), e.get("issue_date")) == (
            rb.get("amendment_date"), rb.get("issue_date")):
        return {}
    return e


def sentence(s):
    """One section's line - the same words on the console and in REPORT.md."""
    copies = s.get("copies") or []
    dec = next((c for c in copies if c["file"] == s.get("decider")), None)
    items = s.get("items") or []
    listed = "; ".join(_item(x) for x in items[:8]) + (" …" if len(items) > 8 else "")
    rb = s.get("removed_before")
    if rb:
        txt = "%s - eCFR's newest version of this section is a REMOVAL, amendment date %s, %s" % (
            s["label"], rb["amendment_date"] or rb["issue_date"] or "unknown", _before_phrase(dec))
        if items:
            txt += "; eCFR lists %s %s: %s" % (_n(len(items), "change"), _copy_phrase(dec), listed)
    else:
        txt = "%s - eCFR lists %s %s: %s" % (s["label"], _n(len(items), "change"), _copy_phrase(dec), listed)
    tail = []
    e = _earlier(s)
    if dec and not dec.get("C") and e:
        # K261: the version's own words - K193b printed its bare amendment date, which a non-substantive revision keeps
        # from the version it revises (one issued years later read as a change on the section's first day)
        tail.append("the newest earlier change, %s, may or may not be in your copy" % _item(e))
    elif dec and not dec.get("C") and s.get("begins"):
        tail.append("eCFR lists no earlier change - its record of the section begins with the text issued %s"
                    % s["begins"])
    if s.get("paths") and not _red(s):
        top = max(s["paths"].items(), key=lambda kv: (kv[1], kv[0]))[0]
        tail.append("eCFR lists sections, not paragraphs: the cited %s may be untouched" % top)
    if s.get("incomplete"):
        tail.append("and more may be listed: %s" % s["incomplete"])
    if s.get("newer_undated"):
        tail.append("an undated copy saved after that date may hold a newer text: %s" % ", ".join(s["newer_undated"]))
    if len(copies) > 1:
        tail.append("the newest %sof %d copies on disk decides" % ("dated one " if dec and dec.get("C") else "",
                                                                   len(copies)))
    return txt + ("; " + "; ".join(tail) if tail else "")


def _age_words(cur):
    ls = [s["list"] for s in cur.get("sections") or () if s.get("list")]
    if not ls:
        return "no list asked yet"
    old = max(ls, key=lambda x: (x["age_days"] is None, x["age_days"] or 0))
    day = (min([x for x in (old.get("asked"), old.get("corrections_asked")) if x] or [""]))[:10] or "an unreadable time"
    if old["stale"]:
        return ("eCFR's lists asked %s, %s days ago - STALE past %d days: `krokai check --ecfr` asks again"
                % (day, old["age_days"] if old["age_days"] is not None else "?", STALE_DAYS))
    return "eCFR's lists as asked %s%s" % (day, " (today)" if old["age_days"] == 0 else
                                           ", %s ago" % _n(old["age_days"], "day"))


def _some(labels, n=10):
    return ", ".join(labels[:n]) + (" …" if len(labels) > n else "")


def lines(cur, limit=SHOW):
    """`(head, [(mark, text, detail lines)])` - the block `check` prints and REPORT.md carries."""
    cur = cur or {}
    if cur.get("failed"):
        return ("Cited regulations: the eCFR currency check failed (%s) - the verdicts and the exit code are unaffected"
                % cur["failed"]), []
    secs = cur.get("sections") or []
    if not secs:
        return None, []
    run = cur.get("run")
    if not any(s.get("list") for s in secs) and not run:
        return ("Cited regulations: %s in tiers A+B (%s) - whether eCFR lists a change after your copy is checked by "
                "nothing offline; `krokai check --ecfr` asks eCFR's own lists (sends title and part numbers only)"
                % (_secs_words(secs), _n(sum(s["count"] for s in secs), "citation"))), []
    head = "Cited regulations - %s in tiers A+B, against %s; never a verdict or the exit code:" % (
        _secs_words(secs), _age_words(cur))
    out = []
    if run:
        out.append(("⚪", "eCFR asked now: %s, %s; %d part list(s) read from the cache under a day old" % (
            _n(run["requests"], "request"), ", ".join(run["asked"]) or "no list answered", run["from_cache"]), []))
        if run.get("stopped"):
            out.append(("🟡", "eCFR not asked further: %s - the currency of the sections below rests on the cache "
                              "only" % run["stopped"], []))
        for label, why in run.get("not_asked") or ():
            if why != run.get("stopped"):
                out.append(("⚪", "not asked: %s - %s" % (label, why), []))
        if run.get("save_problem"):
            out.append(("🟡", run["save_problem"], []))
    changed = sorted([s for s in secs if s.get("state") == "changed"], key=lambda s: (not _red(s), _order(s)))
    for s in changed[:limit] if limit else changed:
        out.append(("🔴" if _red(s) else "🟡", sentence(s), []))
    if limit and len(changed) > limit:
        out.append(("🟡", "%d more sections like these - REPORT.md lists every one" % (len(changed) - limit), []))
    old = [(s, q) for s in secs for q in s.get("quotes") or () if q.get("items")]
    if old:
        out.append(("🟡", "%s only in an OLDER copy of %s section than your newest - eCFR lists more changes after "
                          "that copy (REPORT.md names %s)" % (_n(len(old), "quotation stands", "quotations stand"),
                                                              "its" if len(old) == 1 else "their",
                                                              "it" if len(old) == 1 else "them"), []))
    for s in secs:
        if s.get("state") == "unlisted":
            out.append(("⚪", "%s - eCFR's list for part %s names no version of this section: check the section number"
                              % (s["label"], s["part"]), []))
    inc = {}
    for s in secs:
        if s.get("state") == "incomplete":
            inc.setdefault(s.get("incomplete") or "eCFR's lists were read in part", []).append(s["label"])
    for why, labels in inc.items():
        out.append(("⚪", "not «no change» - %s: %s" % (why, _some(labels)), []))
    groups = (("stale", "⚪", "no change after your copy in a list older than %d days - not «no change»: `krokai check "
                              "--ecfr` asks again" % STALE_DAYS),
              ("undated", "⚪", "no change eCFR lists after your copy's download day or file time - but the copy's own "
                                "date is unknown, so the earlier changes may or may not be in it (REPORT.md names the "
                                "newest)"),
              ("not asked", "⚪", "not in eCFR's lists asked so far - `krokai check --ecfr` asks"),
              ("no copy", "⚪", "no copy of the section's own text on disk - nothing to date"),
              ("unknown", "⚪", "your copy's date and file time are both unknown"))
    for state, mark, why in groups:
        g = [s["label"] for s in secs if s.get("state") == state and not (state == "undated" and s.get("begins"))]
        if g:
            out.append((mark, "%s: %s" % (why, _some(g)), []))
        gb = [s["label"] for s in secs if state == "undated" and s.get("state") == state and s.get("begins")]
        if gb:
            # K261: no earlier change exists to be «in it or not» - only the start of eCFR's record
            out.append(("⚪", "eCFR lists no change at all since its record of the section begins (REPORT.md names the "
                              "day) - your copy's own date is unknown, and only a text older than that is outside its "
                              "lists: %s" % _some(gb), []))
    pn = {}
    for s in secs:
        for y in s.get("notes") or ():
            pn.setdefault((s["title"], s["part"], y["corrected"], y["action"], y["fr"]), []).append(s["label"])
    for (t, p, done, act, fr), labels in sorted(pn.items()):
        out.append(("⚪", "eCFR lists a correction to %s CFR part %s that names no section - «%s» made %s (%s); it may "
                          "or may not touch %s" % (t, p, act, done, fr or "no FR citation", _some(sorted(set(labels)))),
                    []))
    tn = {}
    for s in secs:
        for y in s.get("title_notes") or ():
            tn.setdefault(s["title"], set()).add((y["corrected"], y["action"], y["fr"]))
    for t, ys in sorted(tn.items()):
        done, act, fr = max(ys)
        out.append(("⚪", "eCFR lists %s to title %s naming no part, made after a cited section's copy - the newest "
                          "«%s» made %s (%s)" % (_n(len(ys), "correction"), t, act, done, fr or "no FR citation"), []))
    none_ = [s for s in secs if s.get("state") == "none"]
    if none_:
        # K193d (F11): K193b's ✓ read as «your law is current»; it is a list's silence, said with the day the list is
        # current through
        through = sorted({s["list"]["current_through"] for s in none_ if s["list"].get("current_through")})
        out.append(("⚪", "%s: eCFR's lists%s name no change to %s after your copy's date - %s" % (
            _n(len(none_), "section"), ", current through %s," % " / ".join(through) if through else "",
            "it" if len(none_) == 1 else "them", _some([s["label"] for s in none_])), []))
    for p in (cur.get("cache_problem"), cur.get("register_problem")):
        if p:
            out.append(("🟡", p, []))
    if any(s.get("list") for s in secs):
        out.append(("⚪", "%s; %s" % (VERIFY, TEMPORARY), []))
    return head, out


def print_block(cur, printer=print):
    head, rows = lines(cur)
    if not head:
        return
    printer("\n" + head)
    for mark, text, extra in rows:
        printer("  %s %s" % (mark, text))
        for x in extra:
            printer("       %s" % x)


def report_md(cur):
    try:
        return _report_md(cur)
    except Exception as exc:                                                         # noqa: BLE001
        # K193d (F8): see `scan`
        return ["", HEADING, "", "The currency section could not be written (%s) - the verdicts and the exit code are "
                                 "unaffected." % type(exc).__name__, ""]


def _report_md(cur):
    head, rows = lines(cur, limit=None)
    if not head:
        return []
    md = ["", HEADING, "", head, ""]
    md += ["- %s %s" % (mark, text) for mark, text, _x in rows]
    for s in (cur or {}).get("sections") or ():
        if not s.get("list"):
            continue
        md += ["", "### %s - %s" % (s["label"], s.get("state")), ""]
        for c in s.get("copies") or ():
            md.append("- copy `%s`: %s; %s %s%s" % (
                c["file"], ("dated %s (%s)" % (c["C"], c["C_how"]) if c.get("C_how") else "dated %s" % c["C"])
                if c["C"] else "no date krokai could read in it",
                {"downloaded": "downloaded", "file last written": "file last written"}.get(c["F_how"], "no save date"),
                c["F"] or "-", " - **decides**" if c["file"] == s.get("decider") else ""))
        paths = ", ".join("%s ×%d" % kv for kv in sorted(s["paths"].items(), key=lambda kv: -kv[1])[:12])
        md.append("- cited %d time(s)%s in %s" % (s["count"], " - paths " + paths if paths else "",
                                                ", ".join("`%s`" % f for f in sorted(s["files"]))))
        if s.get("removed_before"):
            md.append("- eCFR's newest version is a REMOVAL, amendment date %s (issued %s)" % (
                s["removed_before"]["amendment_date"] or "unknown", s["removed_before"]["issue_date"] or "unknown"))
        for x in s.get("items") or ():
            md.append("- eCFR lists: %s%s" % (_item(x), (" - the error dates from %s" % x["occurred"])
                                               if x["kind"] == "correction" and x.get("occurred") else ""))
        for x in s.get("notes") or ():
            md.append("- eCFR lists a correction to part %s that names no section: %s" % (s["part"], _item(x)))
        if s.get("incomplete"):
            md.append("- not «no change»: %s" % s["incomplete"])
        if s.get("newer_undated"):
            md.append("- an undated copy saved after the deciding copy's date may hold a newer text: %s" % ", ".join(
                "`%s`" % f for f in s["newer_undated"]))
        if _earlier(s) and s.get("state") in ("changed", "undated"):
            md.append("- the newest earlier change eCFR lists: %s - your copy's own date is unknown, so it may or may "
                      "not be in it" % _item(_earlier(s)))
        elif s.get("begins") and s.get("state") in ("changed", "undated"):
            md.append("- eCFR lists no earlier change: its record of the section begins with the text issued %s (its "
                      "history reaches back to January 2017) - your copy's own date is unknown, and a text older than "
                      "that is outside its lists" % s["begins"])
        for q in s.get("quotes") or ():
            if q.get("items"):
                md.append("- 🟡 a quotation (%s) stands only in `%s`, an OLDER copy than the one deciding - eCFR lists "
                          "after it: %s: «%s»" % (q["verdict"], q["copy"], "; ".join(_item(x) for x in q["items"][:8]),
                                                 q["quote"][:160].replace("\n", " ")))
        md.append("- eCFR's versions list asked %s%s; today's text: %s" % (
            s["list"]["asked"] or "-", "; its corrections list asked %s" % s["list"]["corrections_asked"]
            if s["list"]["corrections"] else " (its corrections list not asked)", TODAY % (s["title"], _sid(s))))
    through = sorted({"title %s: %s" % (s["title"], s["list"]["current_through"]) for s in (cur or {}).get("sections")
                      or () if s.get("list") and s["list"].get("current_through")})
    md += ["", "eCFR is an editorial compilation, not an official legal edition of the CFR%s; a change not yet in eCFR "
               "is not listed, and nothing here says the law is or is not in force. %s; %s %s." % (
                   " (current through %s)" % "; ".join(through) if through else "", VERIFY, TEMPORARY, DATES), ""]
    return md


def check_pass(a, cfg, res, printer=print, sleep=None, clock=None, rng=None):
    """`check`'s step: with `--ecfr`, ask eCFR (robots first, paced) and keep the answers; then the block. Returns
    nothing the exit code reads."""
    try:
        _check_pass(a, cfg, res, printer, sleep, clock, rng)
    except Exception as exc:                                                         # noqa: BLE001
        # K193d (F8): see `scan`
        printer("\n🟡 Cited regulations: the eCFR currency check failed (%s) - the verdicts and the exit code are "
                "unaffected" % type(exc).__name__)


def _check_pass(a, cfg, res, printer, sleep, clock, rng):
    cur = res.get("currency")
    want = bool(getattr(a, "ecfr", False))
    if cur and cur.get("failed"):
        print_block(cur, printer)
        return
    if not cur or not cur.get("sections"):
        if want:
            printer("\necfr: no CFR section cited in tiers A+B - nothing asked")
        return
    if want:
        nparts = len({(s["title"], s["part"].lower()) for s in cur["sections"]})
        printer("\necfr: asking eCFR's lists for %s (title and part numbers only, robots.txt first, a random 3-11 s "
                "between requests) ..." % _n(nparts, "part"))
        cache, run = ask(cur, cfg.root, sleep=sleep, clock=clock, rng=rng)
        evaluate(cur, cache, now=(clock or time.time)(), run=run)
    print_block(cur, printer)
