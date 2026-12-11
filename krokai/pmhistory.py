"""The Policy Manual history advisory (K044b): for every Policy Manual chapter or part a draft cites or links, the
updates USCIS dated on its own list (https://www.uscis.gov/policy-manual/updates) after the copy on disk and around the
dates the draft was filed or decided - an advisory, never a verdict, a label beside a quotation or the exit code.

🔴 K044 part 1 (2026-12-10): a filed adjustment application cited two chapters whose whole regime switched inside its
filing window, by an alert keyed on the POSTMARK day; the matter's copies held the superseded text and the citations
carried no quotation, so no quotation check could see it. USCIS lists every dated change on ONE page in a regular
layout (360 of 360 entries read; each names the chapters, parts or volumes it changed), so the history is a lookup,
not a judgement.
🔴 K044b, the held-out on the same matter's PRIOR filings: 3 entries after the filings, 0 useful - 2 came after the
petition's DECISION (a draft's `decided` day now ends its list), and 2 of the 3 cited chapters were written as links to
the chapter's page (read here too, marked «linked»). Too few to state a precision: none is claimed.
🔴 K044e (the K044c panel, 9 answers, and a probe on main): 7 of the live page's 360 entries name only whole VOLUMES (a
term replaced across the manual) and were read as naming nothing; a draft citing a whole PART was collected and never
compared; an undated citing draft let another draft's decision end the list; a chapter never compared was called
quiet; a hand-damaged cache crashed `check`. Each is now listed, counted or named.

Every line names a dated entry that exists and names the chapter, its part or its volume - never false as a fact; what
can be wrong is relevance: another category, a section the entry does not name, guidance that governs at decision rather
than at filing. What it cannot see is printed in its own output, every run.
"""
import datetime as _dt
import html as _html
import io
import json
import os
import random
import re
import time

from . import held

BASE = "https://www.uscis.gov"
UPDATES = BASE + "/policy-manual/updates"
CACHE = os.path.join(".krokai", "pm-updates.json")
PACE = (10.0, 11.0)          # robots.txt Crawl-delay 10 (read 2026-12-10); the reader's own delay wins when longer
DELAY_CAP = 60.0             # K044e (F15): a longer crawl-delay stops the read with a note - never an hour's sleep
AGAIN_DAYS = 7               # one GET of the updates page a week; a later check reads the cache, offline
SHOW = 12                    # entries per row on the console, newest first; REPORT.md lists them all
KINDS = ("received", "sent", "planned", "decided")
TIERS = ("A", "B")
HOW_TO = ('casefile.json, the draft\'s entry: "filed": [{"date": "YYYY-MM-DD", "kind": "received"}] - kinds %s'
          % " / ".join(KINDS))
_DAY_WORD = {"received": "received day", "sent": "sent day", "planned": "planned filing day"}
CANNOT = ("what this list cannot show: a change made without a dated entry (a banner on the chapter's page, an alert or "
          "summary rewritten in place); which SECTION moved, or for which category (an entry names chapters, parts or "
          "volumes); whether the new guidance governs at filing or at decision - an entry published before your filing "
          "may take effect after it: the alert says when (`read:` in REPORT.md); «Current as of» is the manual's date, "
          "not the chapter's")

_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December")
_HEAD = re.compile(r'class="pm-resource__update_header"[^>]*>(.*?)</div>', re.S | re.I)
_KIND = re.compile(r"^\s*(POLICY ALERT|Technical Update)\s*[-–—:]\s*(.+?)\s*$", re.S | re.I)
_TIME = re.compile(r'<time\b[^>]*\bdatetime="(\d{4})-(\d{2})-(\d{2})', re.I)
_SHOWN = re.compile(r"\b(%s)\s+(\d{1,2}),\s+(\d{4})\b" % "|".join(_MONTHS))
_MORE = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>\s*Read More\s*</a>', re.I)
# K044e (F1, F19): a citation is any span whose class NAMES `citation`, read after its tags and entities go; «12 USCIS-PM»
# alone names a whole VOLUME (7 of the live page's 360 entries name only volumes). A span that does not read as one
# address is counted, never dropped in silence.
_SPAN = re.compile(r'<span\b[^>]*\bclass="[^"]*\bcitation\b[^"]*"[^>]*>(.*?)</span>', re.S | re.I)
_ADDR = re.compile(r"(\d{1,2})\s+USCIS-PM(?:\s+([A-Z])(?:\.(\d{1,2}))?)?\s*[.,;:]?", re.I)
# K044e (F9): the page prints its own count («Updates (360)») - a read that finds another number is not kept
_COUNT = re.compile(r'id="updates_count"[^>]*>\s*(\d+)\s*<', re.I)
_PAGER = re.compile(r'class="[^"]*\bpager|[?&]page=\d', re.I)
# K044e (F10): the date is read between the header and the summary - never in the title or the summary
_BODY_START = re.compile(r"pm-resource__content|field--name-body", re.I)
# K044e (F11): the updates view ends before the page's sub-tree menu, its own «Current as of», the manual's Previous /
# Next buttons and the article's end (measured on the live page of 2026-12-10) - the last entry stops there
_VIEW_END = re.compile(r'class="nav-sub-tree|class="current-date|class="prev-next|</article>|<footer\b|</main>', re.I)
_BODY = re.compile(r'field--name-body[^>]*>(.*?)</div>', re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
# a link to a chapter's page names the chapter as surely as a citation does (K044b held-out: 2 of 3 cited chapters)
_LINK = re.compile(r"policy-manual/volume-(\d{1,2})-part-([a-z])-chapter-(\d{1,2})\b", re.I)
_PLINK = re.compile(r"policy-manual/volume-(\d{1,2})-part-([a-z])(?![\w-])", re.I)     # K044e (F2): a PART's page
_LOOSE = re.compile(r"\bpolicy[\s-]+manual\b", re.I)
_MEMO = re.compile(r"\bPM[-\s]?\d{3}-\d{4}\b")
_CURRENT = re.compile(r"current\s+as\s+of\s*:?\s*(%s)\.?\s+(\d{1,2}),?\s+(\d{4})" % "|".join(_MONTHS), re.I)
_ISO = re.compile(r"\d{4}-\d{2}-\d{2}", re.ASCII)


def _text(fragment):
    return " ".join(_html.unescape(_TAG.sub(" ", fragment)).replace("\xa0", " ").split())


def _iso(day):
    """A typed day -> its ISO form, or None: YYYY-MM-DD in ASCII digits, a real date (K044e F16: the old check took a
    day with a line break after it)."""
    if not isinstance(day, str) or not _ISO.fullmatch(day):
        return None
    try:
        return _dt.date(*map(int, day.split("-"))).isoformat()
    except ValueError:
        return None


def _q(label):
    return "«%s»" % label           # K044e (L1): `krokai init`'s default label is a phrase - quoted, never prose


def _rel(path, root):
    try:
        return os.path.relpath(path, root)
    except ValueError:              # another drive (E-1098; K044e F16: the old `except` called relpath again)
        return path


def parse(page):
    """USCIS's updates page -> ``{"entries": [...], "headers", "unread", "count", "pager", "dated_by_text",
    "cites_unread"}``. Each entry is cut out at its own header, so its «Read More» link and its «Affected Sections» can
    only be its own (K044 part 1: a zip of the page's links over its entries shifted by one at each Technical Update,
    which has none); the last one ends where the updates view ends."""
    page = page or ""
    heads = list(_HEAD.finditer(page))
    out, unread, by_text, bad_cites = [], 0, 0, 0
    for i, h in enumerate(heads):
        if i + 1 < len(heads):
            end = heads[i + 1].start()
        else:
            v = _VIEW_END.search(page, h.end())
            end = v.start() if v else len(page)
        chunk = page[h.start():end]
        b = _BODY_START.search(chunk, h.end() - h.start())
        top = chunk[h.end() - h.start():b.start() if b else len(chunk)]
        k = _KIND.match(_text(h.group(1)))
        t = _TIME.search(top)
        day = None
        if t:
            day = _iso("%s-%s-%s" % t.groups())
        else:
            s = _SHOWN.search(_text(top))
            day = _iso("%s-%02d-%02d" % (s.group(3), _MONTHS.index(s.group(1)) + 1, int(s.group(2)))) if s else None
            by_text += 1 if day else 0
        if not k or not day:
            unread += 1
            continue
        body = _BODY.search(chunk)
        more = _MORE.search(chunk)
        aff = []
        for c in _SPAN.finditer(chunk):
            m = _ADDR.fullmatch(_text(c.group(1)))
            if not m:
                bad_cites += 1
                continue
            a = [m.group(1), (m.group(2) or "").lower(), m.group(3) or ""]
            if a not in aff:
                aff.append(a)
        out.append({"kind": "POLICY ALERT" if k.group(1).upper() == "POLICY ALERT" else "Technical Update",
                    "title": k.group(2), "date": day, "summary": _text(body.group(1)) if body else "",
                    "more": (BASE + more.group(1) if more.group(1).startswith("/") else more.group(1)) if more else "",
                    "affected": aff})
    n = _COUNT.search(page)
    return {"entries": out, "headers": len(heads), "unread": unread, "count": int(n.group(1)) if n else None,
            "pager": bool(_PAGER.search(page)), "dated_by_text": by_text, "cites_unread": bad_cites}


# ------------------------------------------------------------------------------------------------- the draft's dates
def draft_dates(cfg):
    """``({draft root: (label, [{"date", "kind"}])}, [problems])`` - every casefile draft, its `filed` dates (one dict
    or a list) or none; a bad item is named, never fatal, never guessed (K269 part 1: a draft's own words name OTHER
    filings, so a date is typed by the user, with its kind). K044e (F3): a draft with no `filed` is kept with no dates
    - it still cites, and an undated citing draft is pending: no decision ends its list. Labels are unique (F16)."""
    out, bad, seen = {}, [], set()
    for d in cfg.data.get("drafts") or []:
        if not isinstance(d, dict) or not d.get("path"):
            continue
        path = d["path"]
        if not isinstance(path, str):
            bad.append("a draft's `path` is %r, not text - left out" % (path,))
            continue
        label = d.get("label") or path
        if not isinstance(label, str):
            bad.append("%s: `label` %r is not text - the path is its name" % (path, label))
            label = path
        if label in seen:
            bad.append("two drafts carry the label %s - the one at %s is named %s" % (_q(label), path,
                                                                                     _q("%s (%s)" % (label, path))))
            label = "%s (%s)" % (label, path)
        seen.add(label)
        raw = d.get("filed")
        items = [] if raw is None else raw if isinstance(raw, list) else [raw]
        good = []
        for it in items:
            if not isinstance(it, dict):
                bad.append("%s: `filed` holds %r - each item is {\"date\": ..., \"kind\": ...}" % (label, it))
                continue
            day, kind = it.get("date"), it.get("kind")
            iso = _iso(day)
            if not iso:
                bad.append("%s: `filed` date %r is not YYYY-MM-DD - left out" % (label, day))
            elif kind not in KINDS:
                bad.append("%s: `filed` kind %r is none of %s - left out" % (label, kind, " / ".join(KINDS)))
            else:
                good.append({"date": iso, "kind": kind})
        try:
            root = os.path.normcase(os.path.abspath(cfg.abs(path)))
        except (TypeError, ValueError) as exc:
            bad.append("%s: `path` %r could not be placed (%s) - left out" % (label, path, type(exc).__name__))
            continue
        out[root] = (label, good)
    return out, bad


def _owner(path, dates):
    p = os.path.normcase(os.path.abspath(path))
    best = None
    for root in dates:
        if (p == root or p.startswith(root.rstrip("\\/") + os.sep)) and (best is None or len(root) > len(best)):
            best = root
    return dates.get(best) if best else None


def _as_of(text):
    days = []
    for m in _CURRENT.finditer(text or ""):
        days.append("%s-%02d-%02d" % (m.group(3), [x.lower() for x in _MONTHS].index(m.group(1).lower()) + 1,
                                      int(m.group(2))))
    return max(days) if days else None


# ------------------------------------------------------------------------------------------------------ offline scan
def _row():
    return {"drafts": {}, "entries": [], "how": [], "unowned": 0}


def _count(rec, name, label, how):
    rec["drafts"][name] = rec["drafts"].get(name, 0) + 1
    if label is None:
        rec["unowned"] += 1                         # a citing file no casefile draft owns: pending, never cut (F3)
    elif label not in rec["entries"]:
        rec["entries"].append(label)
    if how not in rec["how"]:
        rec["how"].append(how)


def scan(docs, packs, keymap, corpus, cfg):
    """`run.scan_matter`'s pass, offline: the Policy Manual chapters and parts tiers A+B cite (the packs) or link (a
    chapter's or a part's page), the copies on disk the packs bind to each with their own «Current as of», each draft's
    dates, and the updates page as `check --pm-history` last read it (the cache)."""
    dates, bad = draft_dates(cfg)
    chapters, parts, unplaced, memos = {}, {}, 0, 0
    for tier, rel, body, _mt in docs:
        if tier not in TIERS or not body:
            continue
        owner = _owner(os.path.join(cfg.root, rel), dates)
        label = owner[0] if owner else None             # the casefile entry whose `filed` dates this file shares
        spots = []
        for s, st, _en in packs.find_positions(body, ends=True):
            for k in packs.keys([s]):
                if k[0] == "pm":
                    _count(chapters.setdefault((str(k[1]), str(k[2]).lower(), str(k[3])), _row()), rel, label, "cited")
                    spots.append(st)
                elif k[0] == "pmpart":
                    _count(parts.setdefault((str(k[1]), str(k[2]).lower()), _row()), rel, label, "cited")
                    spots.append(st)
        for m in _LINK.finditer(body):
            _count(chapters.setdefault((m.group(1), m.group(2).lower(), m.group(3)), _row()), rel, label, "linked")
            spots.append(m.start())
        for m in _PLINK.finditer(body):
            _count(parts.setdefault((m.group(1), m.group(2).lower()), _row()), rel, label, "linked")
            spots.append(m.start())
        unplaced += sum(1 for m in _LOOSE.finditer(body) if not any(abs(m.start() - a) < 200 for a in spots))
        memos += len(_MEMO.findall(body))
    copies = {}
    for kind, rows_ in (("pm", chapters), ("pmpart", parts)):
        for key in rows_:
            rows = []
            for p in keymap.resolve((kind,) + key) if keymap is not None else []:
                f = _rel(p, cfg.root)
                try:
                    rows.append({"file": f, "as_of": _as_of(corpus.text_of(p))})
                except (KeyError, ValueError):
                    rows.append({"file": f, "as_of": None})
            copies[".".join(key)] = rows
    data, problem = load_cache(cfg.root)
    return {"chapters": {"%s.%s.%s" % k: v for k, v in sorted(chapters.items())},
            "parts": {"%s.%s" % k: v for k, v in sorted(parts.items())}, "copies": copies,
            "dates": {lab: ds for lab, ds in dates.values()}, "bad_dates": bad, "unplaced": unplaced,
            "memos": memos, "data": data, "asked": False, "run": None, "cache_problem": problem}


# ------------------------------------------------------------------------------------------------------- the cache
def cache_path(root):
    return os.path.join(root, CACHE)


def _when(stamp):
    try:
        return _dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def _entry_ok(e):
    return (isinstance(e, dict) and isinstance(e.get("date"), str) and _iso(e["date"]) == e["date"]
            and isinstance(e.get("kind"), str) and isinstance(e.get("title"), str)
            and isinstance(e.get("more", ""), str) and isinstance(e.get("affected"), list)
            and all(isinstance(a, list) and len(a) == 3 and all(isinstance(x, str) for x in a) for a in e["affected"]))


def load_cache(root):
    """The cache, or ``(None, problem)``. K044e (F8): every entry is checked here - a hand-damaged file is named and
    left unused, never a crash later in `check`."""
    p = cache_path(root)
    if not os.path.exists(p):
        return None, None
    try:
        data = json.loads(io.open(p, encoding="utf-8").read())
        if not isinstance(data, dict) or _when(data.get("fetched")) is None:
            raise ValueError("no read time")
        ents = data.get("entries")
        if not isinstance(ents, list) or not ents or not all(_entry_ok(e) for e in ents):
            raise ValueError("entries")
        return data, None
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        return None, ("%s unreadable (%s) - not used; `krokai check --pm-history` reads the page again"
                      % (CACHE, type(exc).__name__))


def save_cache(root, data):
    p = cache_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    doc = dict(data)
    doc["_doc"] = ("krokai check --pm-history: USCIS's Policy Manual updates page as read on `fetched` (K044b) - "
                   "read again after %d days; every later check reads this file offline." % AGAIN_DAYS)
    tmp = p + ".krokai-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(doc, indent=1, ensure_ascii=False))
    held.replace(tmp, p, temp=True)


def _stamp(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def _fresh(data, now):
    at = _when(data.get("fetched"))
    if at is None:
        return False
    age = now - at.timestamp()
    return 0 <= age < AGAIN_DAYS * 86400            # K044e (F8): a read time in the future is not fresh


def ask(root, requests_mod=None, sleep=None, clock=None, rng=None):
    """`check --pm-history`: robots.txt first (the product's reader), then ONE GET of the updates page unless the
    cache is under `AGAIN_DAYS` old, `PACE` after robots.txt. Returns ``(data, run)``; a failure keeps the old cache."""
    from .fetch import _UA
    from .refresh import read_robots
    sleep, clock, rng = sleep or time.sleep, clock or time.time, rng or random
    data, problem = load_cache(root)
    now = clock()
    run = {"at": _stamp(now), "requests": 0, "stopped": "", "cache_problem": problem, "from_cache": False}
    keep = "not kept; the previous copy, if any, is used"
    if data and _fresh(data, now):
        run["from_cache"] = True
        return data, run
    rb = read_robots(BASE, same_host=True)
    run["requests"] += 1
    if not rb.reachable:
        run["stopped"] = rb.note
        return data, run
    if not rb.allows(UPDATES):
        run["stopped"] = "robots.txt disallows %s - not read" % UPDATES
        return data, run
    if (rb.delay or 0.0) > DELAY_CAP:
        run["stopped"] = ("robots.txt asks %d s between requests - more than this reader waits (%d s); not read"
                          % (rb.delay, DELAY_CAP))
        return data, run
    if requests_mod is None:
        import requests as requests_mod
    sleep(max(rb.delay or 0.0, rng.uniform(*PACE)))
    run["requests"] += 1
    try:
        r = requests_mod.get(UPDATES, headers={"User-Agent": _UA}, timeout=60, allow_redirects=True)
    except Exception as exc:                                                         # noqa: BLE001
        run["stopped"] = "the updates page did not answer (%s)" % type(exc).__name__
        return data, run
    final = (getattr(r, "url", "") or UPDATES).split("/")[2:3]
    ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
    if final and final[0].lower() != "www.uscis.gov":
        run["stopped"] = "the updates page redirected to another host (%s) - not read" % final[0]
        return data, run
    if r.status_code != 200 or ctype != "text/html":
        run["stopped"] = "the updates page answered HTTP %d (%s) - not read" % (r.status_code, ctype or "no type")
        return data, run
    got = parse(r.text)
    old = len(data.get("entries") or []) if data else 0
    if not got["entries"]:
        run["stopped"] = ("the updates page's layout was not recognised (0 entries read of %d header(s)) - %s"
                          % (got["headers"], keep))
        return data, run
    if got["pager"]:                                # K044e (F9): one page of several would read as the whole history
        run["stopped"] = "the updates page is split into pages - this reader reads one; %s" % keep
        return data, run
    if got["count"] is not None and got["count"] != got["headers"]:
        run["stopped"] = ("the updates page says it lists %d entries, %d were found - %s"
                          % (got["count"], got["headers"], keep))
        return data, run
    if got["count"] is None:
        if len(got["entries"]) < old:
            run["stopped"] = ("the updates page now lists %d entries, the copy read %s held %d, and it prints no count "
                              "to check against - not kept; delete %s to accept the shorter list"
                              % (len(got["entries"]), str(data.get("fetched"))[:10], old, CACHE))
            return data, run
        run["note"] = "the updates page printed no entry count - whether every entry was read is not checked"
    elif len(got["entries"]) < old:
        run["note"] = ("the updates page now lists %d entries, %d fewer than the copy read %s - kept (its own count "
                       "agrees)" % (len(got["entries"]), old - len(got["entries"]), str(data.get("fetched"))[:10]))
    data = {"url": UPDATES, "fetched": _stamp(clock()), "entries": got["entries"], "headers": got["headers"],
            "unread": got["unread"], "count": got["count"], "dated_by_text": got["dated_by_text"],
            "cites_unread": got["cites_unread"]}
    run["cache_problem"] = None                     # read again: the old file's problem is over
    try:
        save_cache(root, data)
    except OSError as exc:
        run["save_problem"] = "%s not written (%s)" % (CACHE, type(exc).__name__)
    return data, run


# ------------------------------------------------------------------------------------------------------- the block
def _label(key):
    v, p, c = (key.split(".") + ["", ""])[:3]
    return "%s USCIS-PM %s%s" % (v, p.upper(), ("." + c) if c else "")


def _scope(key, affected):
    """What of this row the entry names - a chapter row: the chapter, its part or its volume; a part row: the part,
    chapters of it or its volume; ``None`` when the entry names none of these."""
    bits = key.split(".")
    v, p, c = bits[0], bits[1], (bits[2] if len(bits) > 2 else None)
    aff = [list(a) for a in affected if isinstance(a, (list, tuple)) and len(a) == 3 and a[0] == v]
    if c is not None:
        if [v, p, c] in aff:
            return "this chapter"
        if [v, p, ""] in aff:
            return "part %s.%s" % (v, p.upper())
    else:
        if [v, p, ""] in aff:
            return "this part"
        chs = ["%s.%s.%s" % (v, p.upper(), a[2]) for a in aff if a[1] == p and a[2]]
        if chs:
            return "chapter%s %s" % ("s" if len(chs) > 1 else "", ", ".join(chs))
    if [v, "", ""] in aff:
        return "volume %s" % v
    return None


def history(dec):
    """Per cited chapter or part: ``(key, info, copy_day, listed, after_decision, compared)``, ``listed`` newest
    first. An entry naming the row is LISTED when USCIS published it after the newest copy's «Current as of», between
    the oldest and the newest copy, or on / after a received, sent or planned day of a citing draft before that draft's
    next decision; a planned day later than the page's read day is no anchor (nothing can be dated after it). It is
    COUNTED, never listed, when it follows the last decision and every citing file belongs to a dated draft whose last
    day is a decision (K044b held-out; K044e F3: an undated citing draft is pending). A row with no copy date and no
    usable draft day is not compared (K044e F6)."""
    data = dec.get("data") or {}
    read_day = str(data.get("fetched") or "")[:10]
    ents = sorted((e for e in data.get("entries") or [] if isinstance(e, dict) and isinstance(e.get("date"), str)),
                  key=lambda e: e["date"], reverse=True)
    dates = dec.get("dates") or {}
    out = []
    rows = list((dec.get("chapters") or {}).items()) + list((dec.get("parts") or {}).items())
    for key, info in rows:
        named = [(e, s) for e in ents for s in [_scope(key, e.get("affected") or [])] if s]
        days = sorted(r["as_of"] for r in (dec.get("copies") or {}).get(key, []) if r.get("as_of"))
        new, old = (days[-1], days[0]) if days else (None, None)
        wins, lasts = [], []
        closed = bool(info.get("entries")) and not info.get("unowned")
        for lab in info.get("entries", ()):
            ev = sorted(dates.get(lab) or [], key=lambda d: d["date"])
            ends = [d["date"] for d in ev if d["kind"] == "decided"]
            for d in ev:
                if d["kind"] == "decided" or (d["kind"] == "planned" and read_day and d["date"] > read_day):
                    continue
                wins.append((lab, d["kind"], d["date"], next((x for x in ends if x >= d["date"]), None)))
            if ev and ev[-1]["kind"] == "decided":
                lasts.append(ev[-1]["date"])
            else:
                closed = False
        last = max(lasts) if closed and lasts else None
        compared = bool(new or wins)
        # K044e (F3): a citing draft with no `filed` date may have been filed before any entry after the row's first
        # date - such an entry, with no other reason, is listed for it (never cut, never dropped)
        und = [_q(lab) for lab in info.get("entries", ()) if not dates.get(lab)]
        und += ["a citing file no casefile draft owns"] if info.get("unowned") else []
        first = min(([old] if old else []) + [w[2] for w in wins]) if compared else None
        listed, after = [], 0
        for e, scope in (named if compared else []):
            day = e["date"]
            if last and day > last:
                after += 1
                continue
            tags = []
            if new and day > new:
                tags.append("published after your copy («Current as of» %s)" % new)
            elif old and old != new and day > old:
                tags.append("published after your older copy («Current as of» %s), on or before your newest (%s)"
                            % (old, new))
            for lab, kind, d, close in wins:
                if day >= d and (close is None or day <= close):
                    tags.append("published %s %s's %s %s" % ("on" if day == d else "after", _q(lab), _DAY_WORD[kind], d))
            if not tags and und and first and day >= first:
                tags.append("%s carr%s no `filed` date - this may follow its filing"
                            % (", ".join(und), "y" if len(und) > 1 else "ies"))
            if not tags:
                continue
            if new and day <= new and not tags[0].startswith("published after your"):
                tags.append("your copy («Current as of» %s) postdates it" % new)
            listed.append((e, scope, tags))
        out.append((key, info, new, listed, after, compared))
    return out


def _copy_text(key, cps):
    dated = sorted((r for r in cps if r.get("as_of")), key=lambda r: r["as_of"])
    if not cps:
        return "no copy on disk"
    if not dated:
        return "your copy prints no «Current as of» (%d file(s))" % len(cps)
    if len(dated) == 1:
        s = "your copy: %s «Current as of» %s" % (dated[0]["file"], dated[0]["as_of"])
    else:
        s = "your copies: %s «Current as of» %s .. %s «Current as of» %s" % (dated[0]["file"], dated[0]["as_of"],
                                                                         dated[-1]["file"], dated[-1]["as_of"])
    return s + ("" if len(dated) == len(cps) else " (%d more print no date)" % (len(cps) - len(dated)))


def lines(dec, limit=SHOW):
    chs, pts = dec.get("chapters") or {}, dec.get("parts") or {}
    if not chs and not pts:
        return "", []
    what = ", ".join(x for x in ("%d chapter(s)" % len(chs) if chs else "", "%d part(s)" % len(pts) if pts else "")
                     if x)
    data, run = dec.get("data"), dec.get("run") or {}
    if not data:
        head = ("Policy Manual history - %s cited or linked; USCIS's updates page %s; never in the exit code"
                % (what, "could not be read (the reason below)" if run.get("stopped") else
                   "not read yet: `krokai check --pm-history` reads it (one request a week, robots.txt first)"))
    else:
        head = ("Policy Manual history - USCIS's updates page as read %s (%d entries), for %s cited or linked: the "
                "entries it dated after your copy and around each draft's dates - a dated listing, not a finding that "
                "the guidance you cited changed or applies to your filing; never a verdict, a label or the exit code"
                % (str(data.get("fetched"))[:10], len(data.get("entries") or []), what))
    ds_all = dec.get("dates") or {}
    rows, quiet, blind = [], [], []
    undated = sorted({lab for info in list(chs.values()) + list(pts.values()) for lab in info.get("entries", ())
                      if not ds_all.get(lab)})
    if data:
        for key, info, _copy_day, listed, after, compared in history(dec):
            if not compared:
                blind.append(_label(key))
                continue
            if not listed and not after:
                quiet.append(_label(key))
                continue
            who = "; ".join("%s, %d place(s)" % (f, n) for f, n in sorted(info["drafts"].items()))
            text = "%s (%s in %s) - %s" % (_label(key), "/".join(info["how"]), who,
                                           _copy_text(key, (dec.get("copies") or {}).get(key) or []))
            extra = []
            for e, scope, tags in (listed[:limit] if limit else listed):
                extra.append("%s %s - %s (the entry names %s) - %s%s" % (
                    e["date"], e["kind"], e["title"], scope, "; ".join(tags),
                    ("" if limit else ("; read: " + e["more"] if e.get("more") else ""))))
            if limit and len(listed) > limit:
                extra.append("... and %d older (REPORT.md lists all)" % (len(listed) - limit))
            if after:
                extra.append("%d later entr(ies) after every citing draft's decision - not listed" % after)
            rows.append(("·", text, extra))
        if quiet:
            rows.append(("·", "no entry dated after your copy or the drafts' dates: %s" % ", ".join(quiet), []))
        if blind:
            rows.append(("🟡", "not compared - no copy date and no draft date on or before the page's read day: %s"
                         % ", ".join(blind), []))
        none = sum(1 for e in data.get("entries") or [] if isinstance(e, dict) and not e.get("affected"))
        if none:
            rows.append(("🟡", "%d entr(ies) of the updates page name no chapter, part or volume - not compared" % none,
                         []))
        if data.get("cites_unread"):
            rows.append(("🟡", "%d citation(s) on the updates page could not be read - an entry may name more than is "
                               "compared" % data["cites_unread"], []))
        if data.get("unread"):
            rows.append(("🟡", "%d entr(ies) of the updates page could not be read - not compared" % data["unread"], []))
        if data.get("dated_by_text"):
            rows.append(("🟡", "%d entr(ies) dated from the page's visible text - no machine date" % data["dated_by_text"],
                         []))
    rows.append(("🟡", CANNOT, []))                     # K044e (F20): every run, with or without the page
    if undated:
        rows.append(("🟡", "no `filed` date on %s - only your copies' dates are compared for it, and no decision ends "
                           "its list (%s)" % (", ".join(_q(x) for x in undated), HOW_TO), []))
    for b in dec.get("bad_dates") or ():
        rows.append(("🟡", b, []))
    if dec.get("memos"):
        rows.append(("🟡", "%d mention(s) of a policy memorandum (PM-602-...) in the drafts - memoranda are not on "
                           "this list" % dec["memos"], []))
    if dec.get("unplaced"):
        rows.append(("🟡", "%d «Policy Manual» mention(s) name no chapter this reader can place - not compared"
                     % dec["unplaced"], []))
    for x in (run.get("stopped"), dec.get("cache_problem"), run.get("save_problem"), run.get("note")):
        if x:
            rows.append(("🟡", x, []))
    return head, rows


def print_block(dec, printer=print):
    head, rows = lines(dec)
    if not head:
        return
    printer("\n" + head)
    for mark, text, extra in rows:
        printer("  %s %s" % (mark, text))
        for x in extra:
            printer("       %s" % x)


def report_md(dec):
    if not isinstance(dec, dict) or dec.get("error"):
        return []
    try:
        head, rows = lines(dec, limit=None)
    except Exception as exc:                                                         # noqa: BLE001
        return ["", "## Policy Manual history (K044b)", "", "🟡 not written (%s) - the verdicts stand" % type(exc).__name__,
                ""]
    if not head:
        return []
    md = ["", "## Policy Manual history (K044b)", "", head, ""]
    for mark, text, extra in rows:
        md.append("- %s %s" % (mark, text))
        for x in extra:
            md.append("  - %s" % x)
    md.append("")                                   # K044e (L2): the next section's heading after a blank line
    return md


def result_json(dec):
    """result.json's compact form: per chapter and part the entries listed (never the whole page - the cache holds it)
    and what was not compared (K044e: a consumer reads the caveats, not an empty dict, as «nothing to see»)."""
    if not isinstance(dec, dict) or dec.get("error"):
        return {"error": (dec or {}).get("error", "")} if isinstance(dec, dict) else {}
    try:
        data = dec.get("data") or {}
        out = {"read": data.get("fetched"), "chapters": {}, "parts": {}, "dates": dec.get("dates") or {}}
        for key, info, copy_day, listed, after, compared in (history(dec) if data else []):
            out["parts" if key.count(".") == 1 else "chapters"][key] = {
                "drafts": info["drafts"], "how": info["how"], "copy": copy_day, "compared": compared,
                "after_decision": after, "entries": [[e["date"], e["kind"], e["title"], scope, tags]
                                                     for e, scope, tags in listed]}
        out["caveats"] = {"unread": data.get("unread", 0), "cites_unread": data.get("cites_unread", 0),
                          "no_address": sum(1 for e in data.get("entries") or [] if not e.get("affected")),
                          "unplaced": dec.get("unplaced", 0), "memos": dec.get("memos", 0),
                          "bad_dates": len(dec.get("bad_dates") or []), "cache_problem": dec.get("cache_problem") or ""}
        return out
    except Exception as exc:                                                         # noqa: BLE001
        return {"error": "not built (%s)" % type(exc).__name__}


def check_pass(a, cfg, res, printer=print, requests_mod=None, sleep=None, clock=None, rng=None):
    """`check`'s step: with `--pm-history`, read USCIS's updates page (the cache when under a week old); then the
    block. Returns nothing the exit code reads; K044e (F8): never raises - one line names a failure, as
    `currency.check_pass` does."""
    try:
        _check_pass(a, cfg, res, printer, requests_mod, sleep, clock, rng)
    except Exception as exc:                                                         # noqa: BLE001
        hint = ' - the `fetch` extra adds it: pip install "krokai[fetch]"' if isinstance(exc, ImportError) else ""
        printer("\n🟡 the Policy Manual history failed (%s%s) - the verdicts and the exit code are unaffected"
                % (type(exc).__name__, hint))


def _check_pass(a, cfg, res, printer, requests_mod, sleep, clock, rng):
    dec = res.get("pm_history")
    want = bool(getattr(a, "pm_history", False))
    if not isinstance(dec, dict) or dec.get("error"):
        if isinstance(dec, dict) and dec.get("error"):
            printer("\n🔴 the Policy Manual history could not run (%s) - the verdicts stand; it checked nothing."
                    % dec["error"])
        return
    if not dec.get("chapters") and not dec.get("parts"):
        if want:
            printer("\npm-history: no Policy Manual chapter or part cited or linked in tiers A + B - nothing asked")
            if dec.get("unplaced"):
                printer("  🟡 %d «Policy Manual» mention(s) name no chapter this reader can place - not compared"
                        % dec["unplaced"])
        return
    if want:
        data, run = ask(cfg.root, requests_mod=requests_mod, sleep=sleep, clock=clock, rng=rng)
        dec.update(asked=True, data=data, run=run, cache_problem=run.get("cache_problem"))
    print_block(dec, printer)
