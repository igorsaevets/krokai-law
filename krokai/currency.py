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
    label, K028). With C unknown, F still bounds it: a change eCFR lists as effective or issued after F was not in the
    text the copy was taken from - said as dates, never as «your copy cannot hold it».
  * eCFR's versions list names a non-substantive fix by a new ISSUE date under an unchanged amendment date (8 CFR
    204.5's «exectuve» -> «executive», refresh.py's K088 note, corrected by K193). A version counts when it took effect
    after C or was issued after F - a check on amendment dates alone misses that class.
  * eCFR lists sections, not paragraphs: a change to a section may leave the cited paragraph untouched, and the line
    says so. Its corrections list names the paragraph a correction touched - shown as eCFR prints it.

What leaves the machine: title and part numbers (`versions/title-8.json?part=214`, `corrections/title/8.json`), never a
draft's words or a file name. robots.txt is read first by the product's own reader (`refresh.read_robots`, RFC 9309):
www.ecfr.gov's file, read 2026-12-09, disallows `/api/versioner/v1/full/`, `/api/renderer/v1/content/`, `/on/`,
`/compare/` and `/search` - not the versions, titles or corrections lists. `titles.json` once a run: its
`meta.import_in_progress` stops the run. A random 3-11 s between requests (`refresh.PACE`) or the host's Crawl-delay,
whichever is longer; the product's User-Agent; no redirect followed (eCFR's bot wall answers a 302). The answers are kept
in `.krokai/ecfr.json`: `--ecfr` asks a list again after a day, and every later `check` reads the cache offline and says
how old it is - past a week it never says «no change».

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
CACHE_VERSION = 1
AGAIN_DAYS = 1          # `--ecfr` asks a list again once its answer is this old (eCFR is updated daily)
STALE_DAYS = 7          # past this a plain `check` never says «no change» (K193 D3)
MAX_REQUESTS = 30       # per run, robots.txt and titles.json included; the rest waits for the next run
TIMEOUT = 30
SHOW = 12               # sections with a change on the console; REPORT.md lists every one
TITLES = "/api/versioner/v1/titles.json"
VERSIONS = "/api/versioner/v1/versions/title-%s.json?part=%s"
CORRECTIONS = "/api/admin/v1/corrections/title/%s.json"
TODAY = BASE + "/current/title-%s/section-%s"
# eCFR's reader aid «Understanding the eCFR», read 2026-12-09 - quoted, never paraphrased.
VERIFY = ("eCFR's own reader aid: those relying on it for legal research «should verify their results against the most "
          "current official edition of the CFR, the daily Federal Register, and the List of CFR Sections Affected "
          "(LSA)»")


def _n(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def _nat(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s or "")]


def _order(s):
    return (int(s["title"]) if s["title"].isdigit() else 0, _nat(s["section"]))


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def _stamp(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def _epoch(s):
    try:
        return calendar.timegm(time.strptime(s or "", "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, OverflowError, TypeError):
        return None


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
            out[_norm(e["path"])] = (e.get("edition_date") or "", e.get("edition_source") or "",
                                     (e.get("fetched_at") or "")[:10], e.get("url") or "")
        for p, x in (e.get("editions") or {}).items():
            if isinstance(p, str) and isinstance(x, dict) and _norm(p) not in out:
                out[_norm(p)] = (x.get("edition_date") or "", x.get("edition_source") or "",
                                 (x.get("fetched_at") or "")[:10], "")
    return out, ""


def copy_dates(path, regd, text_of):
    """`{"C", "C_how", "F", "F_how"}` of one copy (the module docstring says why these two and never the file name).
    `F_how`: «downloaded» (the register), «file last written», or «annual» - a year-only edition (an annual print) has
    no day, so its year's last day bounds it."""
    from .fetch import edition_date
    C, how, F, url = regd.get(_norm(path), ("", "", "", ""))
    fhow = "downloaded" if F else ""
    if not C:
        try:
            C, how = edition_date(text_of(path) or "", url)
        except Exception:                                                            # noqa: BLE001
            C = ""
        if not C:
            how = ""
    if not F:
        try:
            F, fhow = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path))), "file last written"
        except OSError:
            F, fhow = "", ""
    if len(C) == 4 and C.isdigit():
        if not F or C + "-12-31" < F:
            F, fhow = C + "-12-31", "annual"
        C, how = "", ""
    return {"C": C, "C_how": how, "F": F, "F_how": fhow}


def _key(c):
    """The newest copy decides: C when known, else F (an upper bound for C); a dated copy wins a tie."""
    return (c.get("C") or c.get("F") or "", 1 if c.get("C") else 0)


# ------------------------------------------------------------------------------------------------- offline: the scan
def scan(docs, rows, packs, keymap, corpus, root=None, tiers=TIERS, now=None):
    """Offline, inside `check`: every CFR section cited in tiers A+B, the copies of its own text on disk with their
    dates, the quotations standing in it - then what the cache of eCFR's lists says (`evaluate`)."""
    secs = _Sections(corpus, keymap)
    regd, problem = _register(root) if root else ({}, "")
    by = {}
    for t, rel, body, _m in docs:
        if t[:1] not in tiers:
            continue
        for h in hits_of(body, packs):
            if h.get("kind") != "cfr" or h.get("how") == "not resolved" or not h.get("key") or not h.get("sec"):
                continue
            k = (str(h["key"][1]), h["sec"])
            s = by.get(k)
            if s is None:
                s = by[k] = {"title": k[0], "section": k[1], "part": k[1].split(".")[0], "label": "%s CFR § %s" % k,
                             "count": 0, "files": {}, "paths": {}, "_hit": h}
            s["count"] += 1
            s["files"][rel] = s["files"].get(rel, 0) + 1
            if h.get("path"):
                p = _fmt(h["path"])
                s["paths"][p] = s["paths"].get(p, 0) + 1
    readers = {}
    for k, s in by.items():
        got = [(p, r) for p, r in secs.holders(s.pop("_hit")) if hasattr(r, "spans")]
        s["copies"] = [dict(copy_dates(p, regd, corpus.text_of), file=_rel(p, root)) for p, _r in got]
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
    e = (cache.get("parts") or {}).get("%s/%s" % (s["title"], s["part"]))
    if not isinstance(e, dict) or e.get("v") != CACHE_VERSION or not isinstance(e.get("versions"), list):
        return None, None
    return [v for v in e["versions"] if isinstance(v, dict) and v.get("id") == s["section"]], e


def _corrections_of(cache, s):
    e = (cache.get("titles") or {}).get(s["title"])
    if not isinstance(e, dict):
        return None, {}
    if e.get("v") != CACHE_VERSION or not isinstance(e.get("corrections"), list):
        return None, e
    return [x for x in e["corrections"] if isinstance(x, dict) and (
        x.get("section") == s["section"] or (not x.get("section") and x.get("part") == s["part"]))], e


def _after(vs, cs, c):
    """`(items, newest earlier)`: what eCFR lists after copy `c` - versions that took effect after C or were issued
    after F (with C unknown: either after F), corrections made after F - and, C unknown, the newest version that may
    or may not be in the copy."""
    C, F = c.get("C") or "", c.get("F") or ""
    items, earlier = [], ""
    for v in sorted(vs, key=lambda v: (v.get("a") or "", v.get("i") or "")):
        a, i = v.get("a") or "", v.get("i") or ""
        if (C and a > C) or (F and i > F) or (not C and F and a > F):
            items.append({"kind": "removed" if v.get("r") else "amended" if v.get("s") else "non-substantive",
                          "effective": a, "issued": i})
        elif not C:
            earlier = a
    bound = F or C
    for x in sorted(cs or (), key=lambda x: x.get("corrected") or ""):
        if bound and (x.get("corrected") or "") > bound:
            items.append({"kind": "correction", "corrected": x.get("corrected") or "", "action": x.get("action") or "",
                          "fr": x.get("fr") or "", "occurred": x.get("occurred") or "",
                          "part_only": not x.get("section")})
    return items, earlier


def evaluate(cur, cache, now=None, run=None):
    """Per section, from the cache only: `state` («changed», «none» - a dated copy, «undated» - nothing after the save
    day of a copy whose own date is unknown, «stale», «not asked», «unlisted», «no copy», «unknown»), the deciding copy,
    the items after it, the list's age; per quotation in an older copy, its own items."""
    now = time.time() if now is None else now
    if run is not None:
        cur["run"] = run
    for s in cur.get("sections") or ():
        for k in ("state", "decider", "items", "earlier", "list", "removed_now", "newest"):
            s.pop(k, None)
        vs, pe = _versions_of(cache, s)
        cs, te = _corrections_of(cache, s)
        if vs is not None:
            t = _epoch(pe.get("asked"))
            age = None if t is None else max(0, int((now - t) // 86400))
            s["list"] = {"asked": pe.get("asked") or "", "age_days": age, "stale": age is None or age > STALE_DAYS,
                         "corrections": cs is not None, "current_through": te.get("up_to_date_as_of") or ""}
            last = max(vs, key=lambda v: (v.get("a") or "", v.get("i") or "")) if vs else {}
            s["removed_now"] = bool(last.get("r"))
            s["newest"] = last.get("a") or ""
        for q in s.get("quotes") or ():
            q.pop("items", None)
            q.pop("copy", None)
        if not s.get("copies"):
            s["state"] = "no copy" if vs is not None else "not asked"
            continue
        dec = max(s["copies"], key=_key)
        s["decider"] = dec["file"]
        if vs is None:
            s["state"] = "not asked"
            continue
        if not vs:
            s["state"] = "unlisted"
            continue
        s["items"], s["earlier"] = _after(vs, cs, dec)
        if s["items"]:
            s["state"] = "changed"
        elif s["list"]["stale"]:
            s["state"] = "stale"
        elif not dec["C"]:
            # nothing after the day the copy was SAVED - but with its own date unknown, «no change after your copy» would
            # claim the copy holds every earlier change; it is said as what it is
            s["state"] = "undated" if dec["F"] else "unknown"
        else:
            s["state"] = "none"
        for q in s.get("quotes") or ():
            mine = [c for c in s["copies"] if c["file"] in q["in"]]
            if not mine:
                continue
            best = max(mine, key=_key)
            q["copy"] = best["file"]
            if _key(best) < _key(dec):
                q["items"] = _after(vs, cs, best)[0]
    return cur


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
    doc = {"_doc": "krokai check --ecfr: eCFR's versions list per cited part and corrections list per cited title "
                   "(K193b), as asked on `asked` (UTC). Asked again after %d day(s); a plain check past %d days calls "
                   "a list stale." % (AGAIN_DAYS, STALE_DAYS),
           "parts": cache.get("parts") or {}, "titles": cache.get("titles") or {}}
    tmp = p + ".krokai-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True))
    held.replace(tmp, p, temp=True)       # K107c


def _fresh(e, now):
    t = _epoch(e.get("asked")) if isinstance(e, dict) and e.get("v") == CACHE_VERSION else None
    return t is not None and now - t < AGAIN_DAYS * 86400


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
        return code, None, "HTTP %d%s" % (code, " - a redirect, not followed" if 300 <= code < 400 else "")
    try:
        return code, json.loads((r.content or b"").decode("utf-8")), ""
    except (ValueError, UnicodeDecodeError):
        return code, None, "an answer krokai cannot read"


def _versions(data, part):
    if not isinstance(data, dict) or not isinstance(data.get("content_versions"), list):
        return None
    if str((data.get("meta") or {}).get("part") or part) != part:
        return None                                       # an answer for another part is no answer for this one
    return [{"id": str(v["identifier"]), "a": str(v.get("amendment_date") or ""), "i": str(v.get("issue_date") or ""),
             "s": bool(v.get("substantive")), "r": bool(v.get("removed"))}
            for v in data["content_versions"] if isinstance(v, dict) and v.get("identifier")]


def _corrections(data, title):
    if not isinstance(data, dict) or not isinstance(data.get("ecfr_corrections"), list):
        return None
    out = []
    for x in data["ecfr_corrections"]:
        if not isinstance(x, dict):
            continue
        for ref in x.get("cfr_references") or ():
            h = (ref or {}).get("hierarchy") or {} if isinstance(ref, dict) else {}
            if str(h.get("title") or x.get("title") or "") != title or not h.get("part"):
                continue
            out.append({"part": str(h["part"]), "section": str(h.get("section") or ""),
                        "action": str(x.get("corrective_action") or "")[:200],
                        "corrected": str(x.get("error_corrected") or ""), "occurred": str(x.get("error_occurred") or ""),
                        "fr": str(x.get("fr_citation") or "")})
    return out


def ask(cur, root, sleep=None, clock=None, rng=None):
    """`check --ecfr`: robots.txt first, titles.json once, the versions list once per cited part and the corrections
    list once per cited title - each skipped while its cached answer is under a day old. Returns `(cache, run)`."""
    from .refresh import PACE, read_robots, read_titles
    sleep, clock, rng = sleep or time.sleep, clock or time.time, rng or random
    cache, problem = load(root)
    now = clock()
    parts = sorted({(s["title"], s["part"]) for s in cur.get("sections") or ()}, key=lambda tp: (_nat(tp[0]), _nat(tp[1])))
    titles = sorted({t for t, _p in parts}, key=_nat)
    need_p = [tp for tp in parts if not _fresh(cache["parts"].get("%s/%s" % tp), now)]
    need_t = [t for t in titles if not _fresh(cache["titles"].get(t), now)]
    run = {"at": _stamp(now), "requests": 0, "asked": [], "not_asked": [], "stopped": "", "cache_problem": problem,
           "from_cache": len(parts) - len(need_p)}
    if not need_p and not need_t:
        return cache, run
    rb = read_robots(BASE)
    run["requests"] += 1
    if not rb.reachable:
        run["stopped"] = rb.note
        return cache, run
    delay = rb.delay or 0.0

    def pause():
        sleep(max(delay, rng.uniform(*PACE)))

    if not rb.allows(BASE + TITLES):
        run["stopped"] = "robots.txt disallows eCFR's titles list"
        return cache, run
    pause()
    rows, why = read_titles(BASE)
    run["requests"] += 1
    if rows is None:
        run["stopped"] = "eCFR's titles list: %s" % why
        return cache, run
    for t in titles:
        e = cache["titles"].get(t) if isinstance(cache["titles"].get(t), dict) else {}
        e["up_to_date_as_of"] = (rows.get(t) or {}).get("up_to_date_as_of") or ""
        cache["titles"][t] = e
    todo = [("part", tp) for tp in need_p] + [("title", t) for t in need_t]
    for what, x in todo:
        label = ("%s CFR part %s" % x) if what == "part" else "the corrections to title %s" % x
        url = BASE + (VERSIONS % x if what == "part" else CORRECTIONS % x)
        if run["stopped"]:
            run["not_asked"].append([label, run["stopped"]])
            continue
        if run["requests"] >= MAX_REQUESTS:
            run["not_asked"].append([label, "past this run's %d requests - `krokai check --ecfr` again asks the rest"
                                     % MAX_REQUESTS])
            continue
        if not rb.allows(url):
            run["not_asked"].append([label, "robots.txt disallows it"])
            continue
        pause()
        code, data, why = _get(url)
        run["requests"] += 1
        if code == 429:
            run["stopped"] = "eCFR answered HTTP 429 (too many requests) - the rest is not asked this run"
            run["not_asked"].append([label, run["stopped"]])
            continue
        got = _versions(data, x[1]) if what == "part" else _corrections(data, x)
        if got is None:
            run["not_asked"].append([label, why or "an answer krokai cannot read"])
            continue
        if what == "part":
            cache["parts"]["%s/%s" % x] = {"asked": _stamp(clock()), "v": CACHE_VERSION, "versions": got}
        else:
            cache["titles"][x].update(asked=_stamp(clock()), v=CACHE_VERSION, corrections=got)
        run["asked"].append(label)
    save(root, cache)
    return cache, run


# ------------------------------------------------------------------------------------------------------ the sentences
def _copy_phrase(c):
    if c.get("C"):
        return "after your copy's date %s (%s)" % (c["C"], c.get("C_how") or "a date it prints")
    if c.get("F_how") == "downloaded":
        return "after your copy was downloaded (%s; it prints no date of its own)" % c["F"]
    if c.get("F_how") == "annual":
        return "after the end of your copy's %s edition" % c["F"][:4]
    if c.get("F"):
        return ("after your copy's file was last written (%s; no download record, no date printed in it - the day "
                "its text dates from is unknown)" % c["F"])
    return "after your copy (its date is unknown and its file time unreadable)"


def _item(x):
    if x["kind"] == "removed":
        return "REMOVED, effective %s" % x["effective"]
    if x["kind"] == "amended":
        return "effective %s" % x["effective"] + (" (issued %s)" % x["issued"] if x["issued"] not in ("", x["effective"])
                                                 else "")
    if x["kind"] == "non-substantive":
        return "a non-substantive revision issued %s" % x["issued"]
    return "a correction «%s» made %s (%s%s)" % (x["action"], x["corrected"], x["fr"] or "no FR citation",
                                                 ", to the part - no section named" if x.get("part_only") else "")


def _red(s):
    return any(x["kind"] == "removed" for x in s.get("items") or ())


def sentence(s):
    """One section's line - the same words on the console and in REPORT.md."""
    dec = next((c for c in s.get("copies") or () if c["file"] == s.get("decider")), {})
    items = s.get("items") or []
    txt = "%s - eCFR lists %s %s: %s" % (s["label"], _n(len(items), "change"), _copy_phrase(dec),
                                         "; ".join(_item(x) for x in items[:8]) + (" …" if len(items) > 8 else ""))
    tail = []
    if not dec.get("C") and s.get("earlier"):
        tail.append("the newest earlier change, effective %s, may or may not be in your copy" % s["earlier"])
    if s.get("paths") and not _red(s):
        top = max(s["paths"].items(), key=lambda kv: (kv[1], kv[0]))[0]
        tail.append("eCFR lists sections, not paragraphs: the cited %s may be untouched" % top)
    if len(s.get("copies") or ()) > 1:
        tail.append("the newest of %d copies on disk decides" % len(s["copies"]))
    return txt + ("; " + "; ".join(tail) if tail else "")


def _age_words(cur):
    ls = [s["list"] for s in cur.get("sections") or () if s.get("list")]
    if not ls:
        return "no list asked yet"
    old = max(ls, key=lambda x: (x["age_days"] is None, x["age_days"] or 0))
    day = (old.get("asked") or "")[:10] or "an unreadable time"
    if old["stale"]:
        return ("eCFR's lists asked %s, %s days ago - STALE past %d days: `krokai check --ecfr` asks again"
                % (day, old["age_days"] if old["age_days"] is not None else "?", STALE_DAYS))
    return "eCFR's lists as asked %s%s" % (day, " (today)" if old["age_days"] == 0 else
                                           ", %s ago" % _n(old["age_days"], "day"))


def lines(cur, limit=SHOW):
    """`(head, [(mark, text, detail lines)])` - the block `check` prints and REPORT.md carries."""
    secs = (cur or {}).get("sections") or []
    if not secs:
        return None, []
    run = cur.get("run")
    if not any(s.get("list") for s in secs) and not run:
        return ("Cited regulations: %s in tiers A+B (%s) - whether eCFR lists a change after your copy is checked by "
                "nothing offline; `krokai check --ecfr` asks eCFR's own lists (sends title and part numbers only)"
                % (_n(len(secs), "CFR section"), _n(sum(s["count"] for s in secs), "citation"))), []
    head = "Cited regulations - %s in tiers A+B, against %s; never a verdict or the exit code:" % (
        _n(len(secs), "CFR section"), _age_words(cur))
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
    groups = (("stale", "⚪", "no change after your copy in a list older than %d days - not «no change»: `krokai check "
                              "--ecfr` asks again" % STALE_DAYS),
              ("undated", "⚪", "no change eCFR lists after the day your copy was saved - but the copy's own date is "
                                "unknown, so the earlier changes may or may not be in it (REPORT.md names the newest)"),
              ("not asked", "⚪", "not in eCFR's lists asked so far - `krokai check --ecfr` asks"),
              ("no copy", "⚪", "no copy of the section's own text on disk - nothing to date"),
              ("unknown", "⚪", "your copy's date and file time are both unknown"))
    for state, mark, why in groups:
        g = [s["label"] for s in secs if s.get("state") == state]
        if g:
            out.append((mark, "%s: %s" % (why, ", ".join(g[:10]) + (" …" if len(g) > 10 else "")), []))
    none_ = [s for s in secs if s.get("state") == "none"]
    if none_:
        out.append(("✓", "%s: eCFR's list names no change after your copy - %s" % (
            _n(len(none_), "section"), ", ".join(s["label"] for s in none_[:10]) + (" …" if len(none_) > 10 else "")),
            []))
    for p in (cur.get("cache_problem"), cur.get("register_problem")):
        if p:
            out.append(("🟡", p, []))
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
    head, rows = lines(cur, limit=None)
    if not head:
        return []
    md = ["", "## Cited regulations eCFR lists as changed after your copy (K193b)", "", head, ""]
    md += ["- %s %s" % (mark, text) for mark, text, _x in rows]
    for s in (cur or {}).get("sections") or ():
        if not s.get("list"):
            continue
        md += ["", "### %s - %s" % (s["label"], s.get("state")), ""]
        for c in s.get("copies") or ():
            md.append("- copy `%s`: %s; %s %s%s" % (
                c["file"], "dated %s (%s)" % (c["C"], c["C_how"]) if c["C"] else "its text's date unknown",
                {"downloaded": "downloaded", "annual": "annual edition, bounded by", "file last written":
                 "file last written"}.get(c["F_how"], "no save date"), c["F"] or "-",
                " - **decides**" if c["file"] == s.get("decider") else ""))
        paths = ", ".join("%s ×%d" % kv for kv in sorted(s["paths"].items(), key=lambda kv: -kv[1])[:12])
        md.append("- cited %d time(s)%s in %s" % (s["count"], " - paths " + paths if paths else "",
                                                ", ".join("`%s`" % f for f in sorted(s["files"]))))
        for x in s.get("items") or ():
            md.append("- eCFR lists: %s%s" % (_item(x), (" - the error dates from %s" % x["occurred"])
                                               if x["kind"] == "correction" and x.get("occurred") else ""))
        if s.get("earlier") and s.get("state") in ("changed", "undated"):
            md.append("- the newest earlier change eCFR lists: effective %s - your copy's own date is unknown, so it may "
                      "or may not be in it" % s["earlier"])
        for q in s.get("quotes") or ():
            if q.get("items"):
                md.append("- 🟡 a quotation (%s) stands only in `%s`, an OLDER copy than the one deciding - eCFR lists "
                          "%s after it: «%s»" % (q["verdict"], q["copy"], _n(len(q["items"]), "change"),
                                                 q["quote"][:160].replace("\n", " ")))
        md.append("- eCFR's list asked %s%s; today's text: %s" % (
            s["list"]["asked"] or "-", "" if s["list"]["corrections"] else " (its corrections list not asked)",
            TODAY % (s["title"], s["section"])))
    through = sorted({"title %s: %s" % (s["title"], s["list"]["current_through"]) for s in (cur or {}).get("sections")
                      or () if s.get("list") and s["list"].get("current_through")})
    md += ["", "eCFR is an editorial compilation, not an official legal edition of the CFR%s; a change not yet in eCFR "
               "is not listed, and nothing here says the law is or is not in force. %s." % (
                   " (current through %s)" % "; ".join(through) if through else "", VERIFY), ""]
    return md


def check_pass(a, cfg, res, printer=print, sleep=None, clock=None, rng=None):
    """`check`'s step: with `--ecfr`, ask eCFR (robots first, paced) and keep the answers; then the block. Returns
    nothing the exit code reads."""
    cur = res.get("currency")
    want = bool(getattr(a, "ecfr", False))
    if not cur or not cur.get("sections"):
        if want:
            printer("\necfr: no CFR section cited in tiers A+B - nothing asked")
        return
    if want:
        nparts = len({(s["title"], s["part"]) for s in cur["sections"]})
        printer("\necfr: asking eCFR's lists for %s (title and part numbers only, robots.txt first, a random 3-11 s "
                "between requests) ..." % _n(nparts, "part"))
        cache, run = ask(cur, cfg.root, sleep=sleep, clock=clock, rng=rng)
        evaluate(cur, cache, now=(clock or time.time)(), run=run)
    print_block(cur, printer)
