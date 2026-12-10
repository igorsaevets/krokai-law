"""The Policy Manual history advisory (K044b): for every Policy Manual chapter a draft cites or links, the updates
USCIS dated on its own list (https://www.uscis.gov/policy-manual/updates) after the copy on disk and around the dates
the draft was filed or decided - an advisory, never a verdict, a label beside a quotation or the exit code.

🔴 K044 part 1 (2026-12-10): a filed adjustment application cited two chapters whose whole regime switched inside its
filing window, by an alert keyed on the POSTMARK day; the matter's copies held the superseded text and the citations
carried no quotation, so no quotation check could see it. USCIS lists every dated change on ONE page in a regular
layout (360 of 360 entries read, each naming the chapters it changed), so the history is a lookup, not a judgement.
🔴 K044b, the held-out on the same matter's PRIOR filings: 3 entries after the filings, 0 useful - 2 came after the
petition's DECISION (a draft's `decided` day now ends its list), and 2 of the 3 cited chapters were written as links to
the chapter's page (read here too, marked «linked»). Too few to state a precision: none is claimed.

Every line names a dated entry that exists and names the chapter (or its whole part) - never false as a fact; what can
be wrong is relevance: another category, a section the entry does not name, guidance that governs at decision rather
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
AGAIN_DAYS = 7               # one GET of the updates page a week; a later check reads the cache, offline
SHOW = 12                    # entries per chapter on the console; REPORT.md lists them all
KINDS = ("received", "sent", "planned", "decided")
TIERS = ("A", "B")
HOW_TO = ('casefile.json, the draft\'s entry: "filed": [{"date": "YYYY-MM-DD", "kind": "received"}] - kinds %s'
          % " / ".join(KINDS))

_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December")
_HEAD = re.compile(r'class="pm-resource__update_header"[^>]*>(.*?)</div>', re.S | re.I)
_KIND = re.compile(r"^\s*(POLICY ALERT|Technical Update)\s*[-–—:]\s*(.+?)\s*$", re.S | re.I)
_TIME = re.compile(r'<time\b[^>]*\bdatetime="(\d{4})-(\d{2})-(\d{2})')
_SHOWN = re.compile(r"\b(%s)\s+(\d{1,2}),\s+(\d{4})\b" % "|".join(_MONTHS))
_MORE = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>\s*Read More\s*</a>', re.I)
_CITE = re.compile(r'<span class="citation">\s*(\d{1,2})\s+USCIS-PM\s+([A-Z])(?:\.(\d{1,2}))?\s*</span>', re.I)
_BODY = re.compile(r'field--name-body[^>]*>(.*?)</div>', re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
# a link to a chapter's page names the chapter as surely as a citation does (K044b held-out: 2 of 3 cited chapters)
_LINK = re.compile(r"policy-manual/volume-(\d{1,2})-part-([a-z])-chapter-(\d{1,2})\b", re.I)
_LOOSE = re.compile(r"\bpolicy[\s-]+manual\b", re.I)
_MEMO = re.compile(r"\bPM[-\s]?\d{3}-\d{4}\b")
_CURRENT = re.compile(r"current\s+as\s+of\s*:?\s*(%s)\.?\s+(\d{1,2}),?\s+(\d{4})" % "|".join(_MONTHS), re.I)


def _text(fragment):
    return " ".join(_html.unescape(_TAG.sub(" ", fragment)).replace("\xa0", " ").split())


def parse(page):
    """USCIS's updates page -> ``{"entries": [...], "headers": n, "unread": n}``. Each entry is cut out at its own
    header, so its «Read More» link and its «Affected Sections» can only be its own (K044 part 1: a zip of the page's
    links over its entries shifted by one at each Technical Update, which has none)."""
    heads = list(_HEAD.finditer(page or ""))
    out, unread = [], 0
    for i, h in enumerate(heads):
        chunk = page[h.start():heads[i + 1].start() if i + 1 < len(heads) else len(page)]
        k = _KIND.match(_text(h.group(1)))
        t = _TIME.search(chunk)
        if t:
            day = "%s-%s-%s" % t.groups()
        else:
            s = _SHOWN.search(_text(chunk))
            day = "%s-%02d-%02d" % (s.group(3), _MONTHS.index(s.group(1)) + 1, int(s.group(2))) if s else ""
        if not k or not day:
            unread += 1
            continue
        body = _BODY.search(chunk)
        more = _MORE.search(chunk)
        aff = []
        for c in _CITE.finditer(chunk):
            a = [c.group(1), c.group(2).lower(), c.group(3) or ""]
            if a not in aff:
                aff.append(a)
        out.append({"kind": "POLICY ALERT" if k.group(1).upper() == "POLICY ALERT" else "Technical Update",
                    "title": k.group(2), "date": day, "summary": _text(body.group(1)) if body else "",
                    "more": (BASE + more.group(1) if more.group(1).startswith("/") else more.group(1)) if more else "",
                    "affected": aff})
    return {"entries": out, "headers": len(heads), "unread": unread}


# ------------------------------------------------------------------------------------------------- the draft's dates
def draft_dates(cfg):
    """``({draft root: (label, [{"date", "kind"}])}, [problems])`` from each casefile draft entry's `filed` - one
    dict or a list; a bad item is named, never fatal, never guessed (K269 part 1: a draft's own words name OTHER
    filings, so a date is typed by the user, with its kind)."""
    out, bad = {}, []
    for d in cfg.data.get("drafts") or []:
        if not isinstance(d, dict) or not d.get("path"):
            continue
        label = d.get("label") or d["path"]
        raw = d.get("filed")
        if raw is None:
            continue
        items = raw if isinstance(raw, list) else [raw]
        good = []
        for it in items:
            if not isinstance(it, dict):
                bad.append("%s: `filed` holds %r - each item is {\"date\": ..., \"kind\": ...}" % (label, it))
                continue
            day, kind = str(it.get("date") or ""), str(it.get("kind") or "")
            try:
                _dt.date(*map(int, day.split("-")))
                ok_day = bool(re.match(r"^\d{4}-\d{2}-\d{2}$", day))
            except (TypeError, ValueError):
                ok_day = False
            if not ok_day:
                bad.append("%s: `filed` date %r is not YYYY-MM-DD - left out" % (label, day))
            elif kind not in KINDS:
                bad.append("%s: `filed` kind %r is none of %s - left out" % (label, kind, " / ".join(KINDS)))
            else:
                good.append({"date": day, "kind": kind})
        out[os.path.normcase(os.path.abspath(cfg.abs(d["path"])))] = (label, good)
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
def _count(rec, name, label, how):
    rec["drafts"][name] = rec["drafts"].get(name, 0) + 1
    if label and label not in rec["entries"]:
        rec["entries"].append(label)
    if how not in rec["how"]:
        rec["how"].append(how)


def scan(docs, packs, keymap, corpus, cfg):
    """`run.scan_matter`'s pass, offline: the Policy Manual chapters tiers A+B cite (the packs) or link (a chapter
    page's URL), the copies on disk the packs bind to each with their own «Current as of», each draft's dates, and the
    updates page as `check --pm-history` last read it (the cache)."""
    dates, bad = draft_dates(cfg)
    chapters, parts, unplaced, memos = {}, {}, 0, 0
    for tier, rel, body, _mt in docs:
        if tier not in TIERS or not body:
            continue
        owner = _owner(os.path.join(cfg.root, rel), dates)
        label = owner[0] if owner else None             # the casefile entry whose `filed` dates this file shares
        name = os.path.basename(rel)
        spots = []
        for s, st, _en in packs.find_positions(body, ends=True):
            for k in packs.keys([s]):
                if k[0] == "pm":
                    key = (str(k[1]), str(k[2]).lower(), str(k[3]))
                    _count(chapters.setdefault(key, {"drafts": {}, "entries": [], "how": []}), name, label, "cited")
                    spots.append(st)
                elif k[0] == "pmpart":
                    key = (str(k[1]), str(k[2]).lower())
                    _count(parts.setdefault(key, {"drafts": {}, "entries": [], "how": []}), name, label, "cited")
                    spots.append(st)
        for m in _LINK.finditer(body):
            key = (m.group(1), m.group(2).lower(), m.group(3))
            _count(chapters.setdefault(key, {"drafts": {}, "entries": [], "how": []}), name, label, "linked")
            spots.append(m.start())
        unplaced += sum(1 for m in _LOOSE.finditer(body) if not any(abs(m.start() - a) < 200 for a in spots))
        memos += len(_MEMO.findall(body))
    copies = {}
    for key in chapters:
        rows = []
        for p in keymap.resolve(("pm",) + key) if keymap is not None else []:
            try:
                rows.append({"file": os.path.relpath(p, cfg.root), "as_of": _as_of(corpus.text_of(p))})
            except (KeyError, ValueError):
                rows.append({"file": os.path.relpath(p, cfg.root), "as_of": None})
        copies["%s.%s.%s" % key] = rows
    data, problem = load_cache(cfg.root)
    return {"chapters": {"%s.%s.%s" % k: v for k, v in sorted(chapters.items())},
            "parts": {"%s.%s" % k: v for k, v in sorted(parts.items())}, "copies": copies,
            "dates": {lab: ds for lab, ds in dates.values()}, "bad_dates": bad, "unplaced": unplaced,
            "memos": memos, "data": data, "asked": False, "run": None, "cache_problem": problem}


# ------------------------------------------------------------------------------------------------------- the cache
def cache_path(root):
    return os.path.join(root, CACHE)


def load_cache(root):
    p = cache_path(root)
    if not os.path.exists(p):
        return None, None
    try:
        data = json.loads(io.open(p, encoding="utf-8").read())
        if not isinstance(data.get("entries"), list) or not data.get("fetched"):
            raise ValueError("not a cache")
        return data, None
    except (OSError, ValueError, AttributeError) as exc:
        return None, "%s unreadable (%s) - the updates page is read again" % (CACHE, type(exc).__name__)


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
    try:
        at = _dt.datetime.strptime(data.get("fetched", ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
    except (ValueError, AttributeError):
        return False
    return (now - at.timestamp()) < AGAIN_DAYS * 86400


def ask(root, requests_mod=None, sleep=None, clock=None, rng=None):
    """`check --pm-history`: robots.txt first (the product's reader), then ONE GET of the updates page unless the
    cache is under `AGAIN_DAYS` old, `PACE` after robots.txt. Returns ``(data, run)``; a failure keeps the old cache."""
    from .fetch import _UA
    from .refresh import read_robots
    sleep, clock, rng = sleep or time.sleep, clock or time.time, rng or random
    data, problem = load_cache(root)
    now = clock()
    run = {"at": _stamp(now), "requests": 0, "stopped": "", "cache_problem": problem, "from_cache": False}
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
    if not got["entries"]:
        run["stopped"] = ("the updates page's layout was not recognised (%d entr(ies) read of %d header(s)) - "
                          "nothing compared; the previous copy, if any, is kept" % (0, got["headers"]))
        return data, run
    data = {"url": UPDATES, "fetched": _stamp(clock()), "entries": got["entries"], "headers": got["headers"],
            "unread": got["unread"]}
    try:
        save_cache(root, data)
    except OSError as exc:
        run["save_problem"] = "%s not written (%s)" % (CACHE, type(exc).__name__)
    return data, run


# ------------------------------------------------------------------------------------------------------- the block
def _label(key):
    v, p, c = (key.split(".") + ["", ""])[:3]
    return "%s USCIS-PM %s%s" % (v, p.upper(), ("." + c) if c else "")


def history(dec):
    """Per cited chapter: ``(key, info, copy_day, listed, after_decision, newest)`` - the entries naming the chapter or
    its whole part dated after the earliest of the copy's «Current as of» and the citing drafts' dates; an entry after
    every citing draft's `decided` day is counted, never listed (K044b held-out)."""
    data = dec.get("data") or {}
    ents = sorted(data.get("entries") or [], key=lambda e: e.get("date") or "")
    out = []
    for key, info in (dec.get("chapters") or {}).items():
        v, p, c = key.split(".")
        named = []
        for e in ents:
            aff = [list(a) for a in e.get("affected") or []]
            if [v, p, c] in aff:
                named.append((e, "chapter"))
            elif [v, p, ""] in aff:
                named.append((e, "part %s.%s" % (v, p.upper())))
        days = [r["as_of"] for r in (dec.get("copies") or {}).get(key, []) if r.get("as_of")]
        copy_day = max(days) if days else None
        mine = [(lab, ds) for lab, ds in (dec.get("dates") or {}).items() if lab in info.get("entries", ())]
        anchors = [copy_day] if copy_day else []
        anchors += [d["date"] for _lab, ds in mine for d in ds if d["kind"] != "decided"]
        decided = [d["date"] for _lab, ds in mine for d in ds if d["kind"] == "decided"]
        all_decided = bool(mine) and all(any(d["kind"] == "decided" for d in ds) for _lab, ds in mine)
        last = max(decided) if all_decided else None
        start = min(anchors) if anchors else None
        listed, after = [], 0
        for e, scope in named:
            if start is None or e["date"] <= start:
                continue
            if last and e["date"] > last:
                after += 1
                continue
            tags = []
            if copy_day and e["date"] > copy_day:
                tags.append("after your copy")
            elif copy_day:
                tags.append("in your copy")                 # a copy newer than the filing: not the law on that day
            for lab, ds in mine:
                for d in ds:
                    if d["kind"] != "decided" and e["date"] > d["date"]:
                        tags.append("after %s's %s day %s" % (lab, d["kind"], d["date"]))
            listed.append((e, scope, tags))
        out.append((key, info, copy_day, listed, after, named[-1][0] if named else None))
    return out


def lines(dec, limit=SHOW):
    chs = dec.get("chapters") or {}
    if not chs:
        return "", []
    data = dec.get("data")
    if not data:
        head = ("Policy Manual history - %d chapter(s) cited or linked; USCIS's updates page not read yet: `krokai "
                "check --pm-history` reads it (one request a week, robots.txt first); never in the exit code"
                % len(chs))
    else:
        head = ("Policy Manual history - USCIS's updates page as read %s (%d entries): what it dated after your copy "
                "and around each draft's dates, for %d chapter(s) cited or linked; advisory - never a verdict, a "
                "label or the exit code" % (data["fetched"][:10], len(data["entries"]), len(chs)))
    rows, quiet = [], []
    if data:
        for key, info, copy_day, listed, after, newest in history(dec):
            cps = (dec.get("copies") or {}).get(key) or []
            if not cps:
                copy = "no copy on disk"
            elif copy_day:
                copy = "your copy: %s «Current as of» %s" % (cps[0]["file"] if len(cps) == 1 else
                                                              "%d files, the newest" % len(cps), copy_day)
            else:
                copy = "your copy prints no «Current as of» (%d file(s))" % len(cps)
            ds = (dec.get("dates") or {})
            dated = [lab for lab in info.get("entries", ()) if ds.get(lab)]
            if not listed and not after:
                quiet.append(_label(key))
                continue
            who = ", ".join("%s x%d" % (lab, n) for lab, n in sorted(info["drafts"].items()))
            text = "%s (%s in %s) - %s%s" % (_label(key), "/".join(info["how"]), who, copy,
                                             "" if dated else "; no draft date")
            extra = []
            for e, scope, tags in (listed[:limit] if limit else listed):
                extra.append("%s %s - %s (names %s) - %s%s" % (e["date"], e["kind"], e["title"], scope,
                                                              "; ".join(tags),
                                                              ("" if limit else ("; read: " + e["more"]
                                                                                 if e.get("more") else ""))))
            if limit and len(listed) > limit:
                extra.append("... and %d more (REPORT.md)" % (len(listed) - limit))
            if after:
                extra.append("%d later entr(ies) after every citing draft's decision - not listed" % after)
            rows.append(("·", text, extra))
        if quiet:
            rows.append(("·", "no entry after your copy and the drafts' dates: %s" % ", ".join(quiet), []))
        rows.append(("🟡", "what this list cannot show: a change made without a dated entry (a banner on the chapter's "
                           "page, an alert or summary rewritten in place); which SECTION moved, or for which category "
                           "(an entry names chapters); whether the new guidance governs at filing or at decision - the "
                           "alert itself says (`read:` in REPORT.md)", []))
    if not any(ds for ds in (dec.get("dates") or {}).values()):
        rows.append(("🟡", "no draft carries a `filed` date - only your copies' dates are compared (%s)" % HOW_TO, []))
    for b in dec.get("bad_dates") or ():
        rows.append(("🟡", b, []))
    if dec.get("memos"):
        rows.append(("🟡", "%d mention(s) of a policy memorandum (PM-602-...) in the drafts - memoranda are not on "
                           "this list" % dec["memos"], []))
    if dec.get("unplaced"):
        rows.append(("🟡", "%d «Policy Manual» mention(s) name no chapter this reader can place - not compared"
                     % dec["unplaced"], []))
    if data and data.get("unread"):
        rows.append(("🟡", "%d entr(ies) of the updates page could not be read - not compared" % data["unread"], []))
    run = dec.get("run") or {}
    for x in (run.get("stopped"), dec.get("cache_problem") or run.get("cache_problem"), run.get("save_problem")):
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
    head, rows = lines(dec, limit=None)
    if not head:
        return []
    md = ["", "## Policy Manual history (K044b)", "", head, ""]
    for mark, text, extra in rows:
        md.append("- %s %s" % (mark, text))
        for x in extra:
            md.append("  - %s" % x)
    return md


def result_json(dec):
    """result.json's compact form: per chapter the entries listed (never the whole page - the cache holds it)."""
    if not isinstance(dec, dict) or dec.get("error"):
        return {"error": (dec or {}).get("error", "")} if isinstance(dec, dict) else {}
    data = dec.get("data") or {}
    out = {"read": data.get("fetched"), "chapters": {}, "dates": dec.get("dates") or {}}
    for key, info, copy_day, listed, after, _newest in (history(dec) if data else []):
        out["chapters"][key] = {"drafts": info["drafts"], "how": info["how"], "copy": copy_day, "after_decision": after,
                                "entries": [[e["date"], e["kind"], e["title"], scope, tags]
                                            for e, scope, tags in listed]}
    return out


def check_pass(a, cfg, res, printer=print, requests_mod=None, sleep=None, clock=None, rng=None):
    """`check`'s step: with `--pm-history`, read USCIS's updates page (the cache when under a week old); then the
    block. Returns nothing the exit code reads."""
    dec = res.get("pm_history")
    want = bool(getattr(a, "pm_history", False))
    if not isinstance(dec, dict) or dec.get("error"):
        if dec and dec.get("error"):
            printer("\n🔴 the Policy Manual history could not run (%s) - the verdicts stand; it checked nothing."
                    % dec["error"])
        return
    if not dec.get("chapters"):
        if want:
            printer("\npm-history: no Policy Manual chapter cited or linked in the drafts - nothing asked")
        return
    if want:
        data, run = ask(cfg.root, requests_mod=requests_mod, sleep=sleep, clock=clock, rng=rng)
        dec.update(asked=True, data=data, run=run)
    print_block(dec, printer)
