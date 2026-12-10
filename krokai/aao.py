"""AAO non-precedent decisions - a citation kind krokai binds, labels, downloads with proof and (opt-in) asks for.

K042b (2026-12-10). The Administrative Appeals Office of USCIS publishes its NON-precedent decisions on uscis.gov as
scanned PDFs, one file per decision, named by a file id - ``OCT282099_05B2203``: the decision's date, a running
number, a folder code (``B2``) and three digits. EB-1A / EB-1B / NIW / O-1 drafters and AI chats cite them by that id
or by the caption number page 1 prints (``In Re: 12345678``). Until this module krokai had no kind for them: no
address, no label, no download, no existence check. Measured (K042 part 1 + K042b, uscis.gov, 2026-12-10; the
record is ``private/history/K042-part1-aao-measured.md`` in the developer's workspace):

* 10 of 10 decisions two AI chats cited existed at the URL built from the id (two clients, the same bytes); 15 of 15
  page-1 headers print «Non-Precedent Decision of the Administrative Appeals Office», the id's date (``Date: OCT. 28,
  2026``, ``Date: JAN. 2, 2026`` - the day padded or not) and an ``In Re: <8 digits>`` caption of its own, never the
  file id; the category in parentheses names the folder («(Extraordinary Ability)», «(National Interest Waiver)»,
  «(Outstanding Professors/Researchers)»).
* The text layer is an OCR layer, and it misreads exactly the letters a citation carries: «Form I-140» read «1-140»
  on 4 of 10, «O-1» read «0-1», the O-1 category «(Extraordinary Ability- 0)». So the identity rule below never asks
  for a form number.
* uscis.gov's own words for what such a decision is (``LABEL``) - not «persuasive only», which a design draft
  proposed and the publisher's pages never say.
* A HEAD of the built URL answers 200 ``application/pdf`` with ``Last-Modified`` - the posting day, 23-79 days
  after the decision on the 9 measured; a made-up id AND a real id under another year's folder answer 404 alike, so
  a 404 means «not at the address krokai builds», never «does not exist» (K263: three web agents' «not found» about
  two of these decisions were false - they had only searched).
* robots.txt: ``Crawl-delay: 10``; ``/sites/default/files/err/`` allowed; ``/search/`` disallowed - so a caption
  number with no file id has no address krokai may ask.

Every line this module prints is advice beside the verdicts: never a verdict, never the exit code.
"""
from __future__ import annotations

import datetime as _dt
import io
import json
import os
import random
import re
import time

from . import held

BASE = "https://www.uscis.gov"
ERR = "/sites/default/files/err/"
CACHE = os.path.join(".krokai", "aao.json")
PACE = (10.0, 11.0)          # robots.txt Crawl-delay 10 (read 2026-12-10); the reader's own delay wins when longer
MAX_REQUESTS = 20            # per run, robots.txt included; `check --aao` again asks the rest
AGAIN_DAYS = 7               # «not at the address» is asked again after this; a posted decision never
POSTING_DAYS = 80            # the 9 measured decisions were posted 23-79 days after their date
SHOW = 20

# uscis.gov, «AAO Decisions», section «Non-Precedent Decisions» (read 2026-12-10) - quoted, never paraphrased.
LABEL = ("Non-precedent decisions apply existing law and policy to the facts of an individual case. These decisions "
         "are binding on the parties involved in the case, but do not create or modify USCIS policy or practice.")
LABEL_SOURCE = "uscis.gov, «AAO Decisions» - «Non-Precedent Decisions»"

# The folder of each code (the code is the id's letter + digit before the last three digits) and the words of the
# category its decisions print on page 1 - the listing's own category label, of which page 1 prints one part:
# B2 «(Extraordinary Ability)» 7 of 7, B5 «(National Interest Waiver)» 4 of 4, B3 «(Outstanding Professors/
# Researchers)» 1 of 1, D8 «(Extraordinary Ability- 0)» 2 of 2 (the OCR layer's «0» for «O»). A code not here has
# no folder krokai knows: nothing is built for it, nothing asked.
FOLDERS = {
    "B2": ("B2%20-%20Aliens%20with%20Extraordinary%20Ability", "I-140 (Extraordinary Ability)",
           ("extraordinary ability",)),
    "B3": ("B3%20-%20Outstanding%20Professors%20and%20Researchers", "I-140 (Outstanding Professors/Researchers)",
           ("outstanding professor", "outstanding researcher")),
    "B5": ("B5%20-%20Members%20of%20the%20Professions%20holding%20Advanced%20Degrees%20or%20Aliens%20of%20"
           "Exceptional%20Ability", "I-140 (Advanced Degree, Exceptional Ability, National Interest Waiver)",
           ("national interest waiver", "advanced degree", "exceptional ability")),
    "D8": ("D8-Aliens-of-Extraordinary-Ability-or-Achievement_O-1_O-2_and_O-3", "I-129 (Extraordinary Ability - O)",
           ("extraordinary ability", "extraordinary achievement")),
}
_MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
ID = re.compile(r"(?<![A-Za-z0-9])(%s)(\d{2})(\d{4})_(\d{2})([A-Z]\d)(\d{3})(?![A-Za-z0-9])" % "|".join(_MONTHS), re.I)
CAPTION = re.compile(r"\bIn\s+Re:?\s*(\d{6,10})(?![0-9])", re.I)
IDENTITY_CHARS = 1500        # page 1's header: the title at 0, «In Re:» at 106, the date at 122 (13 of 13 files)
_TITLE = re.compile(r"non-?\s?precedent\s+decision\s+of\s+the\s+administrative\s+appeals\s+office")


def parse_id(s):
    """``"OCT282099_05B2203"`` -> {id, month, day, year, code, date (a date or None)}; None for another shape."""
    m = ID.fullmatch((s or "").strip())
    if not m:
        return None
    mon, day, year, _n, code, _sec = m.groups()
    try:
        date = _dt.date(int(year), _MONTHS.index(mon.upper()) + 1, int(day))
    except ValueError:
        date = None
    return {"id": m.group(0).upper(), "month": mon.upper(), "day": int(day), "year": int(year),
            "code": code.upper(), "date": date}


def printed_date(p):
    """The date as page 1 prints it: ``OCT. 28, 2099``."""
    return "%s. %d, %d" % (p["month"], p["day"], p["year"])


def url_of(fid):
    """The URL uscis.gov files the decision under - None when its folder code is not in `FOLDERS`."""
    p = parse_id(fid)
    if not p or p["code"] not in FOLDERS:
        return None
    return "%s%s%s/Decisions_Issued_in_%d/%s.pdf" % (BASE, ERR, FOLDERS[p["code"]][0], p["year"], p["id"])


def identity(text, fid):
    """D4: is this text the decision `fid` names? ``(ok, rows)`` - rows ``(what, expected, found_instead)`` for each
    test page 1 failed. Page 1 must print the non-precedent title, the id's date (the day padded or not, any case,
    the month abbreviated or whole) and one of the folder's category words. Never «Form I-140» (the OCR layer read
    «1-140» on 4 of 10)."""
    p = parse_id(fid)
    if not p:
        return False, [("file id", fid, "not the shape MMMDDYYYY_NN + folder code + three digits")]
    from .normalize import normalise
    raw = re.sub(r"\s+", " ", normalise((text or "")[:IDENTITY_CHARS]))
    head = raw.lower()
    rows = []
    if not _TITLE.search(head):
        rows.append(("title", "Non-Precedent Decision of the Administrative Appeals Office",
                     "the first %d characters print no such title" % IDENTITY_CHARS))
    mon = p["month"].lower()
    whole = _dt.date(2000, _MONTHS.index(p["month"]) + 1, 1).strftime("%B").lower()
    date_rx = r"(?:%s|%s)\.?\s*0?%d\s*,?\s*%d(?![0-9])" % (mon, whole, p["day"], p["year"])
    if not re.search(date_rx, head):
        seen = re.search(r"date\s*:?\s*([a-z]{3,9}\.?\s*\d{1,2}\s*,?\s*\d{4})", raw, re.I)  # as page 1 prints it
        rows.append(("date", printed_date(p), "page 1 prints «%s»" % seen.group(1) if seen else
                     "page 1 prints no date of that shape"))
    folder = FOLDERS.get(p["code"])
    if folder and not any(w in head for w in folder[2]):
        rows.append(("category", " / ".join(folder[2]), "page 1 names none of them"))
    return not rows, rows


# ------------------------------------------------------------------------------------------------------- the scan
def scan(docs, packs=None, keymap=None, root=None):
    """`run.scan_matter`'s pass, offline: every AAO file id and «In Re:» caption in the drafts (their rendered view,
    what `check` reads), whether a file in the sources IS that decision (the pack's `aao` / `aaocap` address: the file
    name for an id, page 1's caption for a caption), and uscis.gov's last answer from `check --aao`'s cache."""
    from .extract import _page
    cites = []
    for d in docs:
        view = _page(d[2] or "")[0]
        for m in ID.finditer(view):
            p = parse_id(m.group(0))
            key = ("aao", p["id"].lower())
            cites.append({"kind": "file id", "id": p["id"], "key": key, "tier": d[0], "file": d[1],
                          "on_disk": bool(keymap.resolve(key)) if keymap is not None else None})
        for m in CAPTION.finditer(view):
            key = ("aaocap", m.group(1))
            cites.append({"kind": "caption", "id": "In Re: %s" % m.group(1), "key": key, "tier": d[0],
                          "file": d[1], "on_disk": bool(keymap.resolve(key)) if keymap is not None else None})
    answers, problem = load_cache(root) if root else ({}, None)
    return {"cites": cites, "asked": False, "answers": answers, "run": None, "cache_problem": problem}


# ------------------------------------------------------------------------------------------------------- the cache
def cache_path(root):
    return os.path.join(root, CACHE)


def load_cache(root):
    p = cache_path(root)
    if not os.path.exists(p):
        return {}, None
    try:
        data = json.loads(io.open(p, encoding="utf-8").read())
        ans = data.get("answers")
        if not isinstance(ans, dict):
            raise ValueError("not a cache")
        return {k: v for k, v in ans.items() if isinstance(v, dict)}, None
    except (OSError, ValueError) as exc:
        return {}, "%s unreadable (%s) - every decision asked again" % (CACHE, type(exc).__name__)


def save_cache(root, answers):
    p = cache_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    doc = {"_doc": "krokai check --aao: uscis.gov's answers to a HEAD of the URL krokai builds from each cited AAO "
                   "file id (K042b). «posted» is kept; «not at the address» is asked again after %d days. A 404 is "
                   "never «does not exist»." % AGAIN_DAYS,
           "answers": {k: answers[k] for k in sorted(answers) if answers[k].get("status") in KEPT}}
    tmp = p + ".krokai-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(doc, indent=1, ensure_ascii=False))
    held.replace(tmp, p, temp=True)


KEPT = ("posted", "not at the address", "not a PDF")


def _stamp(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def _fresh(rec, now):
    if rec.get("status") == "posted":
        return True
    try:
        asked = _dt.datetime.strptime(rec.get("asked", ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
    except ValueError:
        return False
    return (now - asked.timestamp()) < AGAIN_DAYS * 86400


def ask(ids, root, printer=print, requests_mod=None, sleep=None, clock=None, rng=None):
    """`check --aao`: robots.txt first (the product's reader), then a HEAD of each id's built URL not answered in the
    cache, `PACE` apart, at most `MAX_REQUESTS` a run. Returns ``(answers, run)``."""
    from .fetch import _UA
    from .refresh import read_robots
    sleep, clock, rng = sleep or time.sleep, clock or time.time, rng or random
    answers, problem = load_cache(root)
    now = clock()
    todo = [i for i in ids if url_of(i) and not _fresh(answers.get(i) or {}, now)]
    run = {"at": _stamp(now), "requests": 0, "asked": [], "not_asked": [], "stopped": "", "cache_problem": problem,
           "from_cache": len([i for i in ids if url_of(i)]) - len(todo)}
    if not todo:
        return answers, run
    rb = read_robots(BASE, same_host=True)
    run["requests"] += 1
    if not rb.reachable:
        run["stopped"] = rb.note
        return answers, run
    if requests_mod is None:
        import requests as requests_mod
    for fid in todo:
        url = url_of(fid)
        if run["stopped"] or run["requests"] >= MAX_REQUESTS:
            run["not_asked"].append([fid, run["stopped"] or "past this run's %d requests - `krokai check --aao` "
                                                             "again asks the rest" % MAX_REQUESTS])
            continue
        if not rb.allows(url):
            run["not_asked"].append([fid, "robots.txt disallows it"])
            continue
        sleep(max(rb.delay or 0.0, rng.uniform(*PACE)))
        run["requests"] += 1
        try:
            r = requests_mod.head(url, headers={"User-Agent": _UA}, timeout=45, allow_redirects=True)
        except Exception as exc:                                                     # noqa: BLE001
            run["not_asked"].append([fid, "no answer (%s)" % type(exc).__name__])
            continue
        code, ctype = r.status_code, (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        rec = {"code": code, "asked": _stamp(clock()), "url": url}
        if code == 200 and ctype == "application/pdf":
            rec.update(status="posted", last_modified=r.headers.get("Last-Modified") or "")
        elif code == 200:
            rec.update(status="not a PDF", ctype=ctype)
        elif code in (404, 410):
            rec.update(status="not at the address")
        else:
            run["not_asked"].append([fid, "uscis.gov answered HTTP %d" % code])
            if code == 429 or code >= 500:
                run["stopped"] = "uscis.gov answered HTTP %d - the rest is not asked this run" % code
            continue
        answers[fid] = rec
        run["asked"].append(fid)
    try:
        save_cache(root, answers)
    except OSError as exc:
        run["save_problem"] = "%s not written (%s)" % (CACHE, type(exc).__name__)
    return answers, run


# ------------------------------------------------------------------------------------------------------- the block
def _n(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def _places(places):
    return "; ".join("%s %s%s" % (t, f, " ×%d" % n if n > 1 else "") for (t, f), n in sorted(places.items()))


def groups(dec):
    out = {}
    for c in (dec or {}).get("cites") or []:
        g = out.setdefault(c["id"], dict(c, places={}))
        g["places"][(c["tier"], c["file"])] = g["places"].get((c["tier"], c["file"]), 0) + 1
        g["on_disk"] = g["on_disk"] or c["on_disk"]
    return sorted(out.values(), key=lambda g: (g["kind"] != "file id", g["id"]))


def _day(s):
    try:
        return _dt.datetime.strptime(s, "%a, %d %b %Y %H:%M:%S GMT").date().isoformat()
    except (TypeError, ValueError):
        return s or "?"


def uscis_line(g, dec):
    """What uscis.gov said about this decision, from the cache (`check --aao`) - one line, never «does not exist»."""
    if g["kind"] == "caption":
        return ("existence not checked: a caption number has no address krokai may ask (uscis.gov's search is "
                "robots-disallowed); its decision's file id does")
    p = parse_id(g["id"])
    if not url_of(g["id"]):
        return ("existence not checked: krokai does not know uscis.gov's folder for the code %s (known: %s)"
                % (p["code"], ", ".join(sorted(FOLDERS))))
    rec = (dec.get("answers") or {}).get(g["id"])
    if not rec:
        return "existence not asked - `krokai check --aao` asks uscis.gov (a HEAD, robots.txt first)"
    asked = rec.get("asked", "")[:10]
    if rec.get("status") == "posted":
        return "uscis.gov serves it: HTTP 200, a PDF, posted %s (asked %s)" % (_day(rec.get("last_modified")), asked)
    if rec.get("status") == "not a PDF":
        return ("uscis.gov answered a web page, not a PDF, at the address krokai builds (asked %s) - open it by hand"
                % asked)
    young = ""
    try:
        if p["date"] and (_dt.date.fromisoformat(asked) - p["date"]).days < POSTING_DAYS:
            young = ("; decided %d days before that - it may not be posted yet (measured: posted 23-79 days after "
                     "the decision)" % (_dt.date.fromisoformat(asked) - p["date"]).days)
    except ValueError:
        pass
    return ("NOT at the address krokai builds from the id (HTTP %s, asked %s) - this is not «does not exist»: the "
            "id may be mistyped, filed under another folder or year, or not posted yet%s" % (rec.get("code"), asked,
                                                                                             young))


def _fetch_cmd(g):
    if g["kind"] != "file id" or g.get("on_disk") is not False or not url_of(g["id"]):
        return ""
    return "krokai fetch-aao %s" % g["id"]


def lines(dec, limit=SHOW):
    gs = groups(dec)
    if not gs:
        return "", []
    head = ("AAO non-precedent decisions cited - %s of %s; never in the exit code. uscis.gov: «%s» (%s)"
            % (_n(len(dec["cites"]), "citation"), _n(len(gs), "decision"), LABEL, LABEL_SOURCE))
    rows = []
    for g in gs[:limit] if limit else gs:
        if g["kind"] == "file id":
            p = parse_id(g["id"])
            what = "%s, decided %s" % (FOLDERS[p["code"]][1] if p["code"] in FOLDERS else "folder code %s"
                                       % p["code"], printed_date(p))
        else:
            what = "a caption number"
        disk = {True: "yes", False: "no", None: "-"}[g.get("on_disk")]
        extra = [uscis_line(g, dec)]
        if _fetch_cmd(g):
            extra.append("not in your sources: `%s` (keeps it only when page 1 proves the date and category)"
                         % _fetch_cmd(g))
        rows.append(("·", "%s - %s - a file in your sources: %s - %s" % (g["id"], what, disk, _places(g["places"])),
                     extra))
    if limit and len(gs) > limit:
        rows.append(("·", "... and %d more (REPORT.md)" % (len(gs) - limit), []))
    run = dec.get("run") or {}
    for fid, why in run.get("not_asked") or ():
        rows.append(("🟡", "%s not asked this run: %s" % (fid, why), []))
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
    head, rows = lines(dec, limit=None)
    if not head:
        return []
    md = ["", "## AAO non-precedent decisions cited (K042b)", "", head, ""]
    for mark, text, extra in rows:
        md.append("- %s %s" % (mark, text))
        for x in extra:
            md.append("  - %s" % x)
    return md


def check_pass(a, cfg, res, printer=print, requests_mod=None, sleep=None, clock=None, rng=None):
    """`check`'s step: with `--aao`, ask uscis.gov about every cited file id krokai can build a URL for; then the
    block. Returns nothing the exit code reads."""
    dec = res.get("aao")
    want = bool(getattr(a, "aao", False))
    if not dec or not dec.get("cites"):
        if want:
            printer("\naao: no AAO file id (MMMDDYYYY_NN + folder code + three digits) in the drafts - nothing asked")
        return
    if want:
        ids = list(dict.fromkeys(c["id"] for c in dec["cites"] if c["kind"] == "file id"))
        answers, run = ask(ids, cfg.root, printer=printer, requests_mod=requests_mod, sleep=sleep, clock=clock,
                           rng=rng)
        dec.update(asked=True, answers=answers, run=run)
    print_block(dec, printer)
