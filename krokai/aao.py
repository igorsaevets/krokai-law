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

K042e (2026-12-11) - the OLDER decisions, measured in K042d part 1 on 34 decisions of 2005-2015, ~80 of 2019-2026 and
239 other official documents (``private/history/K042d-part1-aao-older-measured.md``):

* Two file names. uscis.gov names most 2006-2012 files with a Title-case month (``Jun312009_01B5203.pdf``, an invented
  id: 27 of 29 measured) on a case-sensitive path, every other year in capitals; no third shape in 846 names seen.
  `names` gives
  both, the likelier first, and a 404 at the first asks the second (`fetch-aao`, `check --aao`).
* Two page-1 templates. The older page (2005 to spring 2015) prints no non-precedent title: «Administrative Appeals
  Office», «PETITION:» and the category stand there, and the date is a STAMP the OCR layer reads well, badly
  («AUG 2 7 2014», «MAY 272014»), with another year (an OCR misreading or a wrong year in the file name - both
  happen) or not at all. So an older page is kept when its stamp is the id's date; refused when a COMPLETE stamp
  prints another month or day; kept with a 🟡 line when the stamp prints only another year, or nothing legible.
* What page 1 cannot prove, whatever the template: the running number (two decisions of one day in one folder print
  the same page-1 date), and for an older page with no legible stamp the date - a decision filed under another
  decision's name in the same folder passes as «date not proven» (74 of 220 measured same-folder pairs). The 🟡 line
  says so where it applies; refusing those pages would push 8 of 22 real decisions to `krokai fetch`, which checks
  nothing.
* The newer page's date as its OCR layer reads it: JULY as «WLY» (4 of 7 July decisions), «SEPT.», «NOV . 26» -
  7 of ~70 newer decisions refused before K042e.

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
# K042e: up to 40 characters may stand between «of the» and «Administrative Appeals Office» - one 2023 page's text layer
# interleaves the letterhead's column there («... Decision of the and Immigration Administrative Appeals Office»;
# 1 of 67 newer decisions on the shelf, refused before K042e).
_TITLE = re.compile(r"non-?\s?precedent\s+decision\s+of\s+the\b.{0,40}?\badministrative\s+appeals\s+office")

# K042e: the older page - measured on I-140 folders (B2, B5); «Administrative Appeals Office» 31 of 34 in the product's
# window (33 on page 1 of one engine; one OCR layer read «Administrative» illegibly, so only «appeals office» is
# asked), «PETITION:» 33 of 34. Its «Immigrant Petition for Alien Worker» line is NOT asked: one held-out OCR layer
# damaged it on a real decision. D8 (I-129) is not measured - a D8 page without the title stays refused. The label
# may read «APPLICATION:» instead of «PETITION:» (one 2014 decision of K042e's fresh sample, its stamp the id's date).
I140 = ("B2", "B3", "B5")
_OLDER = (re.compile(r"appeals\s+office"), re.compile(r"\b(?:petition|application)\s*:"))
TITLE_YEARS = (2006, 2012)   # the years whose files carry a Title-case month first (27 of 29); others capitals first
_WHOLE = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december")
# The only OCR month read mapped: «WLY» for JULY, 4 of 4 sightings (no other month ends «LY»). Others were seen once
# each («jub», «et», «dei:», «fiar») - «et» could be OCT or SEPT, so a guessed map would pass a wrong month.
_OCR_MONTH = {"wly": "jul"}
_MONTH = (r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|wly|aug(?:ust)?|sept?(?:ember)?|"
          r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)")
_LABELLED = re.compile(r"\bdate\s*:\s*(.{0,45})", re.I)
# A date as the OCR layers print it: «OCT. 28, 2026», «NOV . 26, 2025», «AUG 2 7 2014» (spaced digits), «MAY 272014»
# (joined); a month alone is no date (a day or a year must follow), and no letter may touch the month («dec» of
# «decision» is no month).
_DATE_IN = re.compile(r"(?<![a-z])" + _MONTH + r"(?![a-z])\s*\.?\s*(\d(?:\s?\d)?)?\s*[,.]?\s*((?:19|20)(?:\s?\d){2})?"
                      r"(?![0-9])", re.I)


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


def names(fid):
    """K042e: the file names uscis.gov may serve the decision under, the likelier first - the id in capitals
    (``OCT282099_05B2203``) and with a Title-case month (``Oct282099_05B2203``); for 2006-2012 the Title-case one
    first (27 of 29 measured). [] for another shape."""
    p = parse_id(fid)
    if not p:
        return []
    up = p["id"]
    title = up[0] + up[1:3].lower() + up[3:]
    return [title, up] if TITLE_YEARS[0] <= p["year"] <= TITLE_YEARS[1] else [up, title]


def urls_of(fid):
    """The URLs to ask, in `names` order - [] when the folder code is not in `FOLDERS`."""
    p = parse_id(fid)
    if not p or p["code"] not in FOLDERS:
        return []
    return ["%s%s%s/Decisions_Issued_in_%d/%s.pdf" % (BASE, ERR, FOLDERS[p["code"]][0], p["year"], n)
            for n in names(fid)]


def url_of(fid):
    """The first URL to ask (`urls_of`) - None when its folder code is not in `FOLDERS`."""
    u = urls_of(fid)
    return u[0] if u else None


def page_ones(path):
    """K042e: page 1 of a PDF as each installed engine reads it (PyMuPDF, pypdf) - [] for another file or with no
    engine. The product's reader keeps ONE engine's text for the whole file; on one measured older decision that
    engine's page 1 was damaged where the other engine's read every marker (K042d, JUL122012)."""
    out = []
    if not path or not str(path).lower().endswith(".pdf"):
        return out
    from . import _pdfengine
    try:
        fitz = _pdfengine.load()
    except ImportError:
        fitz = None
    if fitz is not None:
        try:
            d = fitz.open(path)
            try:
                if d.page_count:
                    out.append(d[0].get_text() or "")
            finally:
                d.close()
        except Exception:                                                        # noqa: BLE001 - advisory
            pass
    try:
        import pypdf
        r = pypdf.PdfReader(path)
        if len(r.pages):
            out.append(r.pages[0].extract_text() or "")
    except Exception:                                                            # noqa: BLE001 - advisory
        pass
    return out


def _digits(n, pad):
    s = ("%02d" % n) if pad else str(n)
    return r"\s?".join(s)                       # the OCR layers space a stamp's digits: «AUG 2 7 2014»


def _id_date_rx(p):
    """The id's date as page 1 may print it: the month abbreviated, whole, «SEPT» or its one mapped OCR read («WLY»),
    a stray space around the period («NOV . 26»), the day padded or not, the digits spaced or joined to the year."""
    mon = p["month"].lower()
    names_ = [mon, _WHOLE[_MONTHS.index(p["month"])]] + (["sept"] if mon == "sep" else [])
    names_ += [k for k, v in _OCR_MONTH.items() if v == mon]
    day = r"(?:%s|%s)" % (_digits(p["day"], True), _digits(p["day"], False))
    return re.compile(r"(?<![a-z])(?:%s)\s*\.?\s*%s\s*,?\s*%s(?![0-9])" % ("|".join(names_), day,
                                                                            _digits(p["year"], False)), re.I)


def _page_date(view):
    """The date after the view's FIRST «Date:» label - the header's on both templates (the older page: «Date:» before
    «IN RE:» / «PETITION:»; the newer: at ~122 characters) - so a body's «priority date: ...» is never read as the
    decision's date. ``(month, day, year, as printed)``, a part None where it is not legible; None with no label."""
    m = _LABELLED.search(view)
    if not m:
        return None
    d = next((x for x in _DATE_IN.finditer(m.group(1)) if x.group(2) or x.group(3)), None)
    if not d:
        return (None, None, None, m.group(1)[:20].strip())
    tok = d.group(1).lower()
    tok = _OCR_MONTH.get(tok, tok)
    month = next(i + 1 for i, w in enumerate(_WHOLE) if w.startswith(tok[:3]))
    day = int(d.group(2).replace(" ", "")) if d.group(2) else None
    year = int(d.group(3).replace(" ", "")) if d.group(3) else None
    if day is not None and not 1 <= day <= 31:
        day = None
    return (month, day, year, d.group(0).strip())


def identity(text, fid, path=None, pages=None):
    """D4: is this text the decision `fid` names? ``(ok, rows, info)`` - rows ``(what, expected, found_instead)`` for
    each test page 1 failed; ``info``: ``page`` (``newer`` | ``older`` | None), ``proved`` (one line, what page 1
    proved) and ``notes`` (🟡 lines to print beside a kept file: what page 1 could NOT prove).

    The views read: the product's text (its first `IDENTITY_CHARS`) and page 1 of each PDF engine (`page_ones(path)`,
    or `pages` given). Never «Form I-140» (the OCR layer read «1-140» on 4 of 10).

    * Newer page (the non-precedent title): the title, one of the folder's category words and the id's date - and the
      header's «Date:» may print no OTHER complete date (K042e: before, a body date could prove the id's date).
    * Older page (no title; I-140 folders only): «appeals office» + «PETITION:» + a category word in one view; the
      header's date stamp: the id's date -> proven; a COMPLETE stamp of another month or day -> refused (115 of 220
      measured same-folder pairs refused by it); the same month and day, another year -> kept with a 🟡 line (both an
      OCR misreading and a wrong year in uscis.gov's file name happen: 4 measured); nothing complete -> kept with a
      🟡 line («date not proven»).
    """
    p = parse_id(fid)
    if not p:
        return False, [("file id", fid, "not the shape MMMDDYYYY_NN + folder code + three digits")], {
            "page": None, "proved": "", "notes": []}
    from .normalize import normalise
    texts = [text] + list(page_ones(path) if pages is None else pages)
    raws = [re.sub(r"\s+", " ", normalise((t or "")[:IDENTITY_CHARS])) for t in texts]
    raws = [r for r in raws if r.strip()] or [""]
    lows = [r.lower() for r in raws]
    folder = FOLDERS.get(p["code"])
    older_ok = p["code"] in I140
    newer = [i for i, low in enumerate(lows) if _TITLE.search(low)]
    older = [] if newer else [i for i, low in enumerate(lows) if older_ok and all(rx.search(low) for rx in _OLDER)]
    page = "newer" if newer else "older" if older else None
    marked = newer or older or list(range(len(lows)))
    rows, notes = [], []
    if not page:
        rows.append(("title", "Non-Precedent Decision of the Administrative Appeals Office",
                     "the first %d characters print no such title%s" % (
                         IDENTITY_CHARS, " - nor the older page's «Administrative Appeals Office» and «PETITION:» "
                                         "(or «APPLICATION:»)"
                         if older_ok else "")))
    want = (_MONTHS.index(p["month"]) + 1, p["day"], p["year"])
    stamps = [d for d in (_page_date(r) for r in raws) if d]
    other = [d for d in stamps if None not in d[:3] and tuple(d[:3]) != want]       # a complete date, not the id's
    proven = any(_id_date_rx(p).search(r) for r in raws)
    if page == "older":
        contra = [d for d in other if tuple(d[:2]) != want[:2]]
        if contra:
            rows.append(("date", printed_date(p), "the date stamp on page 1 reads «%s» - another month or day"
                         % contra[0][3]))
        elif other:
            notes.append("the date stamp on page 1 reads «%s»: another year than the file name's (%d) - an OCR "
                         "misreading or a wrong year in uscis.gov's file name; compare page 1's image before citing "
                         "a date" % (other[0][3], p["year"]))
        elif not proven:
            notes.append("page 1's text layer holds no legible date (the older page stamps it): the date is the file "
                         "name's, NOT proven - compare page 1's image before citing a date. A decision uscis.gov "
                         "filed under another decision's name in the same folder would pass this check too")
    elif other or not proven:
        shown = (other or [d for d in stamps if d[0]] or [None])[0]
        rows.append(("date", printed_date(p), "page 1 prints «%s»" % shown[3] if shown else
                     "page 1 prints no date of that shape"))
    if folder and not any(any(w in lows[i] for w in folder[2]) for i in marked):
        rows.append(("category", " / ".join(folder[2]), "page 1 names none of them"))
    proved = ("page 1: the non-precedent title, the id's date, the category" if page == "newer" else
              "page 1 (the older page, no title): «Administrative Appeals Office», «PETITION:», the category, %s"
              % ("the date stamp" if not notes else "NOT the date (%s)" % ("another year" if other else
                                                                              "no legible stamp")))
    proved += "; never the running number (page 1 does not print it)"
    return not rows, rows, {"page": page, "proved": proved, "notes": notes if not rows else []}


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


def _fresh(rec, now, fid=None):
    """A cached answer not asked again: «posted» never; another within `AGAIN_DAYS` - and «not at the address» only
    when EVERY file name `urls_of` builds was asked (K042e: a K042b record asked the capitals name alone, so a
    Title-case 2006-2012 file stood «not at the address» for a week)."""
    if rec.get("status") == "posted":
        return True
    if rec.get("status") == "not at the address" and fid and not set(urls_of(fid)) <= set(rec.get("urls") or ()):
        return False
    try:
        asked = _dt.datetime.strptime(rec.get("asked", ""), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=_dt.timezone.utc)
    except ValueError:
        return False
    return (now - asked.timestamp()) < AGAIN_DAYS * 86400


def ask(ids, root, printer=print, requests_mod=None, sleep=None, clock=None, rng=None):
    """`check --aao`: robots.txt first (the product's reader), then a HEAD of each id's file names (`urls_of`, the
    likelier first; the second only after a 404 / 410 at the first) not answered in the cache, `PACE` apart, at most
    `MAX_REQUESTS` a run - every HEAD counted, and an id whose second name the run cannot ask is not recorded (half an
    answer is no «not at the address»). Returns ``(answers, run)``."""
    from .fetch import _UA
    from .refresh import read_robots
    sleep, clock, rng = sleep or time.sleep, clock or time.time, rng or random
    answers, problem = load_cache(root)
    now = clock()
    todo = [i for i in ids if urls_of(i) and not _fresh(answers.get(i) or {}, now, i)]
    run = {"at": _stamp(now), "requests": 0, "asked": [], "not_asked": [], "stopped": "", "cache_problem": problem,
           "from_cache": len([i for i in ids if urls_of(i)]) - len(todo)}
    if not todo:
        return answers, run
    rb = read_robots(BASE, same_host=True)
    run["requests"] += 1
    if not rb.reachable:
        run["stopped"] = rb.note
        return answers, run
    if requests_mod is None:
        import requests as requests_mod
    past = "past this run's %d requests - `krokai check --aao` again asks the rest" % MAX_REQUESTS
    for fid in todo:
        if run["stopped"] or run["requests"] >= MAX_REQUESTS:
            run["not_asked"].append([fid, run["stopped"] or past])
            continue
        urls = [u for u in urls_of(fid) if rb.allows(u)]
        if not urls:
            run["not_asked"].append([fid, "robots.txt disallows it"])
            continue
        rec, tried, why = None, [], ""
        for url in urls:
            if run["requests"] >= MAX_REQUESTS:
                rec, why = None, "the other file name not asked: " + past
                break
            sleep(max(rb.delay or 0.0, rng.uniform(*PACE)))
            run["requests"] += 1
            try:
                r = requests_mod.head(url, headers={"User-Agent": _UA}, timeout=45, allow_redirects=True)
            except Exception as exc:                                                 # noqa: BLE001
                rec, why = None, "no answer (%s)" % type(exc).__name__
                break
            code, ctype = r.status_code, (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            rec = {"code": code, "asked": _stamp(clock()), "url": url}
            if code == 200 and ctype == "application/pdf":
                rec.update(status="posted", last_modified=r.headers.get("Last-Modified") or "")
                break
            if code == 200:
                rec.update(status="not a PDF", ctype=ctype)
                break
            if code in (404, 410):
                tried.append(url)
                rec.update(status="not at the address", urls=list(tried))
                continue                                    # the next file name
            rec, why = None, "uscis.gov answered HTTP %d" % code
            if code == 429 or code >= 500:
                run["stopped"] = "uscis.gov answered HTTP %d - the rest is not asked this run" % code
            break
        if rec is None:
            run["not_asked"].append([fid, why])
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
    both = set(urls_of(g["id"])) <= set(rec.get("urls") or ())
    where = ("at either file name it tries (%s)" % " / ".join(names(g["id"])) if both else
             "at one file name - the other (%s) is asked by the next `krokai check --aao`" % names(g["id"])[-1])
    return ("NOT at the address krokai builds from the id, %s (HTTP %s, asked %s) - this is not «does not exist»: "
            "the id may be mistyped, filed under another folder or year, or not posted yet%s"
            % (where, rec.get("code"), asked, young))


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
            extra.append("not in your sources: `%s` (keeps it only when page 1 proves it is an AAO decision of that "
                         "category and does not print another date; an older page's illegible date stamp is said "
                         "with a 🟡 line)" % _fetch_cmd(g))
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
