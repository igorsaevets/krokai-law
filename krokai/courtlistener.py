"""K043c: federal reporter citations asked of CourtListener's citation lookup - `check --courtlistener`, network, opt-in.

Every 2026 sanctions order for AI-assisted filings that the K043 census read named the same first failure: a case
citation that names no decision at all. A quotation check cannot see it, and the I&N twin (`eoir.py`) covers I&N Dec.
only, so a fabricated «123 F.4th 456» left every report clean. This asks CourtListener (Free Law Project) whether a
decision sits at each «volume reporter page» a draft cites, and whether it carries the name the draft gives.

What leaves the machine: the citation numbers only («576 U.S. 644», one per line, built here from digits and the table
below) - never the draft's words, its names or anything around them - and the user's own token in the Authorization
header. The token lives where every krokai key lives (an environment variable, or `keys.env` in the per-user folder of
`krokai keys`), never in the matter, never printed.

The API, as read on 2026-12-06 (https://www.courtlistener.com/help/api/rest/citation-lookup/, /help/api/rest/, and the
vendor's code: freelawproject/courtlistener cl/citations/api_views.py, cl/search/selectors.py, cl/api/utils.py):
- a token is required - measured 2026-12-06 with no token: HTTP 401 «Authentication credentials were not provided.»;
- per citation `status`: 200 one decision, 300 several, 404 none in CourtListener, 400 a reporter it does not know,
  429 past the 250th citation of one request;
- a page that is not a first page is matched to the decision BEFORE it in the same volume when that decision's text
  prints the page as a star page («*645») - so 200 does not prove the first page (the pincite is K111's item);
- throttles: 60 looked-up citations a minute, and the general rate of 5 requests a minute, 50 an hour, 125 a day for
  an authenticated user; a refused request is HTTP 429 whose JSON says when to come back - `wait_until` in the code,
  `wait_util` on the docs page; both are read. 64 000 characters a request at most.

🔴 404 is «CourtListener knows no decision at this citation», never «does not exist»: the K043 panel found a real I&N
decision that 404s (28 I&N Dec. 605), and a decision published weeks ago may not carry its reporter citation there yet.
A refusal, a throttle, a dead service or an answer krokai cannot read is NOT CHECKED - never a finding.

robots.txt is not consulted here (K043c): www.courtlistener.com's file asks every robot it does not name `Disallow: /`
and opens «If you would like to crawl CourtListener, please contact us. We also have an extensive REST API and provide
bulk data.» - the API is the channel the publisher offers instead of crawling, gated by the user's own token and the
throttles above, which this module keeps (one request per 60 citations, 61 s apart, a 429 ends the run). Measured the
same day: krokai's User-Agent got HTTP 403 on robots.txt itself.

Never in the exit code (as the I&N twin): a 404 can be a real decision CourtListener lacks, and a run's network
weather (no token, a throttle, a maintenance window - Thursdays 21:00-23:59 PT) must not flip a scripted `check`.
An opt-in gate for these lines is K043h's question, one gate for both twins.
"""
import calendar
import io
import json
import os
import random
import re
import time

from .eoir import _close, _fold

API = "https://www.courtlistener.com/api/rest/v4/citation-lookup/"
TOKEN_ENV = ("COURTLISTENER_API_TOKEN", "COURTLISTENER_TOKEN")
CACHE = os.path.join(".krokai", "courtlistener.json")
BATCH = 60              # citations per request: the lookup's 60-a-minute throttle
GAP = 61.0              # seconds between two requests of one run (both throttles' minute windows)
MAX_REQUESTS = 10       # per run; the rest wait for the next run (the general limit is 125 requests a day)
AGAIN_DAYS = 7          # a «none» or «unknown reporter» answer is asked again after this; a found decision never
TIMEOUT = 60

# Canonical form (what is sent) -> the spellings a draft uses. Longest first: «F. Supp. 2d» before «F. Supp.» before
# «F.». I&N Dec. is left to the EOIR twin on purpose (CourtListener cannot tell the Board from the AAO, K043).
REPORTERS = (
    ("F. Supp. 3d", r"F\.\s?Supp\.\s?3d"),
    ("F. Supp. 2d", r"F\.\s?Supp\.\s?2d"),
    ("F. Supp.", r"F\.\s?Supp\."),
    ("F. App'x", r"F\.\s?App['\u2019]x"),
    ("F.4th", r"F\.\s?4th"),
    ("F.3d", r"F\.\s?3d"),
    ("F.2d", r"F\.\s?2d"),
    ("F.R.D.", r"F\.\s?R\.\s?D\."),
    ("F.", r"F\."),
    ("S. Ct.", r"S\.\s?Ct\."),
    ("L. Ed. 2d", r"L\.\s?Ed\.\s?2d"),
    ("L. Ed.", r"L\.\s?Ed\."),
    ("U.S.", r"U\.\s?S\."),
    ("B.R.", r"B\.\s?R\."),
    ("Fed. Cl.", r"Fed\.\s?Cl\."),
)
# «576 U.S. 644»: a volume, a reporter, a first page - never «8 U.S.C. 1101» (a letter after «U.S.»), «U.S. Dist.
# LEXIS», a short form «576 U.S. at 650» or a page with no volume («576 U.S. ___»).
CITE = re.compile(r"(?<![\w.\u00a7-])(?P<vol>\d{1,4})\s+(?P<rep>" + "|".join("(?:%s)" % rx for _, rx in REPORTERS)
                  + r")\s+(?P<page>\d{1,5})(?!\w)")
_REP = [(c, re.compile(rx + r"\Z")) for c, rx in REPORTERS]
# Words that never tell two decisions apart: signals, the government side of a caption, corporate tails.
_STOP = {"see", "also", "cf", "accord", "compare", "contra", "but", "e.g", "eg", "in", "re", "ex", "parte", "rel",
         "the", "of", "and", "for", "on", "behalf", "matter", "et", "al", "v", "vs", "inc", "llc", "ltd", "corp",
         "corporation", "co", "company", "united", "states", "america", "u.s", "us", "usa", "people", "state",
         "commonwealth", "government", "secretary", "attorney", "general", "director", "commissioner", "department",
         "dept", "dep't", "immigration", "naturalization", "service", "services", "citizenship", "homeland",
         "security", "board", "appeals", "court", "district", "county", "city", "applying", "citing", "quoting"}
_LEAD = {"see", "cf", "accord", "also", "compare", "but", "contra", "e.g", "in", "the", "under",
         "applying", "citing", "quoting", "and", "of", "for", "&", "de", "la"}
_NOT_IN_NAME = ";()[]\n\"\u201c\u201d"


def canon(rep):
    for c, rx in _REP:
        if rx.match(rep):
            return c
    return rep


def name_before(view, at):
    """The case name a draft writes right before a citation («Alder v. Holder, 811 F.3d 222») or ""."""
    w = view[max(0, at - 220):at]
    m = re.search(r",\s*\Z", w)
    if not m:
        return ""
    w = w[:m.start()]
    w = w[max(w.rfind(c) for c in _NOT_IN_NAME) + 1:].replace("*", "").replace("_", " ")
    k = None
    for k in re.finditer(r"\s(?:v|vs)\.?\s", w):
        pass
    if k is None:
        r = re.search(r"\b(?:In\s+re|Ex\s+parte)\s+\S.*\Z", w)
        return r.group(0).split(",")[0].strip() if r else ""
    keep = []
    for tok in reversed(w[:k.start()].split()):
        if not (tok[:1].isupper() or tok[:1].isdigit() or tok.lower() in ("of", "the", "and", "&", "for", "de", "la")):
            break
        keep.append(tok)
        if len(keep) >= 8:
            break
    while keep and keep[-1].lower().strip(",.") in _LEAD:        # «See», «and», «The court in» before the name
        keep.pop()
    right = w[k.end():].split(",")[0].strip()        # «Hodges, 576 U.S. 644» before a parallel cite -> «Hodges»
    return (" ".join(reversed(keep)) + " v. " + right) if keep and right else ""


def _words(part):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9.'\u2019-]*", _fold(part)) if w.strip(".") not in _STOP
            and len(w.strip(".")) >= 3}


def names_agree(draft, names):
    """The draft's name against CourtListener's names for the decision -> True / False / None (nothing to compare).
    The FIRST party decides when it has a word of its own («Alder v. Holder»: «alder»; «Holder» is in hundreds of
    captions); else the second («United States v. Lopez»). A misspelling still agrees (`eoir._close`)."""
    parts = re.split(r"\s(?:v|vs)\.?\s", draft or "", maxsplit=1)
    mine = next((_words(p) for p in parts if _words(p)), set())
    theirs = set()
    for n in names or ():
        theirs |= _words(n) | {w for w in re.findall(r"[a-z0-9]+", _fold(n)) if len(w) >= 3}
    if not mine or not theirs:
        return None
    return any(_close(x.strip("."), y.strip(".")) for x in mine for y in theirs)


def scan(docs):
    """`run.scan_matter`'s federal pass, offline. `docs`: [(tier, file, body, mtime)] -> {"cites": [...]}: one record
    per citation in reading order of each draft's rendered view (what `check` reads, K104d)."""
    from .extract import _page
    out = []
    for d in docs:
        view = _page(d[2] or "")[0]
        for m in CITE.finditer(view):
            cite = "%d %s %d" % (int(m.group("vol")), canon(m.group("rep")), int(m.group("page")))
            out.append({"cite": cite, "name": name_before(view, m.start()), "tier": d[0], "file": d[1],
                        "as_written": m.group(0)})
    return {"cites": out, "asked": False, "answers": {}, "run": None}


# ------------------------------------------------------------------------------------------------------------ cache
def cache_path(root):
    return os.path.join(root, CACHE)


def load_cache(root):
    p = cache_path(root)
    if not os.path.exists(p):
        return {}, None
    try:
        data = json.loads(io.open(p, encoding="utf-8").read())
        return dict(data.get("answers") or {}), None
    except (OSError, ValueError, AttributeError) as exc:
        return {}, "%s unreadable (%s) - every citation asked again" % (CACHE, type(exc).__name__)


def save_cache(root, answers):
    p = cache_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    keep = {c: {k: r[k] for k in ("status", "names", "ids", "urls", "asked") if k in r}
            for c, r in sorted(answers.items()) if r.get("status") in ("found", "several", "none", "unknown reporter")}
    tmp = p + ".krokai-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps({"_doc": "krokai check --courtlistener: CourtListener's answers by citation (K043c). "
                                     "A found decision is kept; «none» and «unknown reporter» are asked again after "
                                     "%d days. Holds no token." % AGAIN_DAYS, "answers": keep}, indent=1,
                            ensure_ascii=False))
    os.replace(tmp, p)


def _fresh(rec, now):
    if rec.get("status") in ("found", "several"):
        return True
    if rec.get("status") in ("none", "unknown reporter"):
        try:
            t = calendar.timegm(time.strptime(rec.get("asked", ""), "%Y-%m-%dT%H:%M:%SZ"))
        except (ValueError, OverflowError, TypeError):
            return False
        return now - t < AGAIN_DAYS * 86400
    return False


# ---------------------------------------------------------------------------------------------------------- network
def _body(batch):
    text, offsets = "", {}
    for c in batch:
        if text:
            text += ";\n"
        offsets[len(text)] = c
        text += c
    return text, offsets


def _same(a, b):
    return re.sub(r"\s+", "", a or "").casefold() == re.sub(r"\s+", "", b or "").casefold()


def _match(batch, offsets, data):
    got = {}
    for item in data:
        if not isinstance(item, dict):
            continue
        c = offsets.get(item.get("start_index"))
        if c is None or not _same(item.get("citation"), c):
            c = next((b for b in batch if _same(item.get("citation"), b)
                      or any(_same(n, b) for n in item.get("normalized_citations") or ())), None)
        if c is not None and c not in got:
            got[c] = item
    return got


def _rec(item, stamp):
    if item is None:
        return {"status": "not checked", "why": "CourtListener did not read it as a citation", "asked": stamp}
    st = item.get("status")
    if st in (200, 300):
        cl = [x for x in item.get("clusters") or () if isinstance(x, dict)]
        names = []
        for x in cl:
            for k in ("case_name", "case_name_full", "case_name_short"):
                if x.get(k) and x[k] not in names:
                    names.append(x[k])
        return {"status": "found" if st == 200 else "several", "names": names, "asked": stamp,
                "ids": [x.get("id") for x in cl if x.get("id") is not None],
                "urls": ["https://www.courtlistener.com" + x["absolute_url"] for x in cl
                         if str(x.get("absolute_url") or "").startswith("/")][:3]}
    if st == 404:
        return {"status": "none", "asked": stamp}
    if st == 400:
        return {"status": "unknown reporter", "asked": stamp}
    if st == 429:
        return {"status": "not checked", "why": "past the 250 citations CourtListener looks up in one request",
                "asked": stamp}
    return {"status": "not checked", "why": "CourtListener's status %r" % (st,), "asked": stamp}


def lookup(cites, root, token, printer=print, requests_mod=None, sleep=None, clock=None, rng=None):
    """Ask CourtListener about `cites` (unique «V Reporter P» strings). -> (answers {cite: rec}, run): `run` counts
    what was asked, taken from the cache and sent, and names the problem that stopped it (None, «no token», «no
    requests», «refused», «throttled», «down», «unreadable», «too many»). Every citation gets an answer record;
    one that could not be asked is «not checked» with its reason."""
    sleep = sleep or time.sleep
    clock = clock or time.time
    rng = rng or random.Random()
    cache, cerr = load_cache(root)
    answers, todo = {}, []
    for c in cites:
        r = cache.get(c)
        if isinstance(r, dict) and _fresh(r, clock()):
            answers[c] = dict(r, cached=True)
        else:
            todo.append(c)
    run = {"asked": 0, "cached": len(answers), "requests": 0, "problem": None, "detail": "", "cache_error": cerr}

    def stop(problem, detail, rest):
        run["problem"], run["detail"] = problem, detail
        for c in rest:
            answers[c] = {"status": "not checked", "why": detail}

    if not todo:
        return answers, run
    if not token:
        stop("no token", "no CourtListener token - set %s (a free account at courtlistener.com; `krokai keys --how`)"
             % TOKEN_ENV[0], todo)
        return answers, run
    if requests_mod is None:
        try:
            import requests as requests_mod
        except ImportError:
            stop("no requests", "the `requests` package is not installed - pip install \"krokai[fetch]\"", todo)
            return answers, run
    from .fetch import _UA
    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]
    last = None
    for n, batch in enumerate(batches):
        rest = [c for b in batches[n:] for c in b]
        if n >= MAX_REQUESTS:
            stop("too many", "more than %d citations in one run - the rest are asked on the next run"
                 % (BATCH * MAX_REQUESTS), rest)
            break
        if last is not None:
            wait = GAP + rng.uniform(0, 3) - (clock() - last)
            if wait > 0:
                printer("courtlistener: waiting %.0f s between requests (CourtListener's throttle)" % wait)
                sleep(wait)
        text, offsets = _body(batch)
        try:
            last = clock()
            r = requests_mod.post(API, data={"text": text}, timeout=TIMEOUT, allow_redirects=False,
                                  headers={"Authorization": "Token " + token, "User-Agent": _UA,
                                           "Accept": "application/json"})
        except Exception as exc:                                                     # noqa: BLE001
            stop("down", "CourtListener could not be reached (%s)" % type(exc).__name__, rest)
            break
        run["requests"] += 1
        code = getattr(r, "status_code", 0)
        raw = (getattr(r, "content", b"") or b"")[:4000000]
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            data = None
        if code == 429:
            when = (data or {}).get("wait_until") or (data or {}).get("wait_util") if isinstance(data, dict) else None
            stop("throttled", "CourtListener asks for fewer requests (HTTP 429)%s - run again then"
                 % (" until %s" % when if when else ""), rest)
            break
        if code in (401, 403):
            said = (data or {}).get("detail") if isinstance(data, dict) else ""
            said = str(said or "")[:120].replace(token, "[token]")
            stop("refused", "CourtListener refused the token (HTTP %d%s) - check it with `krokai keys`"
                 % (code, ": " + said if said else ""), rest)
            break
        if code != 200:
            stop("down", "CourtListener answered HTTP %d%s" % (code, " (a redirect, not followed)"
                                                                  if 300 <= code < 400 else ""), rest)
            break
        if not isinstance(data, list):
            stop("unreadable", "an answer krokai cannot read (not a list of citations)", rest)
            break
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(clock()))
        got = _match(batch, offsets, data)
        for c in batch:
            answers[c] = cache[c] = _rec(got.get(c), stamp)         # `save_cache` keeps the definitive ones only
        run["asked"] += len(batch)
    try:
        save_cache(root, cache)
    except OSError as exc:
        run["cache_error"] = "%s not written (%s)" % (CACHE, type(exc).__name__)
    return answers, run


# ----------------------------------------------------------------------------------------------------------- verdict
def verdicts(fed):
    """One group per (citation, name as written): status «none» · «other name» · «not checked» · «agrees» · «found»
    (no name to compare), the places it stands in and CourtListener's names."""
    ans = (fed or {}).get("answers") or {}
    out = {}
    for c in (fed or {}).get("cites") or []:
        a = ans.get(c["cite"]) or {"status": "not checked", "why": "not asked"}
        st = a.get("status")
        if st == "none":
            v = "none"
        elif st in ("found", "several"):
            agree = names_agree(c["name"], a.get("names")) if c["name"] else None
            v = "other name" if agree is False else "agrees" if agree else "found"
        else:
            v = "not checked"
        k = (c["cite"], _fold(c["name"]), v)
        g = out.setdefault(k, {"cite": c["cite"], "name": c["name"], "verdict": v, "answer": a, "places": {}})
        g["places"][(c["tier"], c["file"])] = g["places"].get((c["tier"], c["file"]), 0) + 1
    rank = {"none": 0, "other name": 1, "not checked": 2, "agrees": 3, "found": 4}
    return sorted(out.values(), key=lambda g: (rank[g["verdict"]], g["cite"]))


def _places(g):
    return "; ".join("%s %s%s" % (t, f, " ×%d" % n if n > 1 else "") for (t, f), n in sorted(g["places"].items()))


def _n(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def _why_not(g):
    a = g["answer"]
    if a.get("status") == "unknown reporter":
        return "CourtListener does not know this reporter"
    return a.get("why") or "not asked"


def lines(fed, limit=20):
    """The block `check` prints and REPORT.md carries: [(mark, text, detail lines)]."""
    cites = (fed or {}).get("cites") or []
    if not cites:
        return None, []
    uniq = len({c["cite"] for c in cites})
    if not fed.get("asked"):
        return ("Federal reporter citations: %s (%d different: U.S., F., S. Ct. …) - checked by nothing offline; "
                "`krokai check --courtlistener` asks CourtListener whether each names a decision (needs a free "
                "token, `krokai keys --how`; sends the citation numbers only)" % (_n(len(cites), "citation"), uniq)), []
    run = fed.get("run") or {}
    if not run.get("requests") and not run.get("cached"):
        head = ("Federal reporter citations - %s (%d different); CourtListener was not asked - never in the exit code:"
                % (_n(len(cites), "citation"), uniq))
    else:
            head = ("Federal reporter citations - %s (%d different) asked of CourtListener: %d now in %s, %d from the "
                "cache; never in the exit code:" % (_n(len(cites), "citation"), uniq, run.get("asked", 0),
                                                    _n(run.get("requests", 0), "request"), run.get("cached", 0)))
    out = []
    gs = verdicts(fed)
    for g in [g for g in gs if g["verdict"] in ("none", "other name")][:limit]:
        if g["verdict"] == "none":
            out.append(("🔴", "%s - CourtListener knows no decision at this citation: find it in the reporter before "
                              "filing (a real decision CourtListener lacks reads the same)" % g["cite"],
                        ["the draft: «%s» - %s" % ((g["name"] + ", " if g["name"] else "") + g["cite"], _places(g))]))
        else:
            names = g["answer"].get("names") or []
            out.append(("🔴", "%s - CourtListener's decision here is «%s»; the draft names «%s» - one of the two is "
                              "wrong" % (g["cite"], names[0] if names else "?", g["name"]),
                        ["%s - %s" % (u, _places(g)) for u in (g["answer"].get("urls") or [])[:1]]
                        or [_places(g)]))
    nc = [g for g in gs if g["verdict"] == "not checked"]
    for why in sorted({_why_not(g) for g in nc}):
        mine = [g["cite"] for g in nc if _why_not(g) == why]
        out.append(("⚪", "not checked - %s: %s" % (why, ", ".join(mine[:8]) + (" …" if len(mine) > 8 else "")), []))
    good = [g for g in gs if g["verdict"] in ("agrees", "found")]
    if good:
        cmp_ = sum(sum(g["places"].values()) for g in good if g["verdict"] == "agrees")
        out.append(("✓", "%s name a decision CourtListener has%s" % (
            _n(sum(sum(g["places"].values()) for g in good), "citation"),
            " - the name compared and agreeing in %d" % cmp_ if cmp_ else ""), []))
    if run.get("cache_error"):
        out.append(("🟡", run["cache_error"], []))
    return head, out


def print_block(fed, printer=print):
    head, rows = lines(fed)
    if not head:
        return
    printer("\n" + head)
    for mark, text, extra in rows:
        printer("  %s %s" % (mark, text))
        for x in extra:
            printer("       %s" % x)


def report_md(fed):
    head, rows = lines(fed)
    if not head:
        return []
    md = ["", "## Federal reporter citations (CourtListener, K043c)", "", head, ""]
    for mark, text, extra in rows:
        md.append("- %s %s" % (mark, text))
        for x in extra:
            md.append("  - %s" % x)
    return md


def check_pass(a, cfg, res, printer=print, requests_mod=None, sleep=None, clock=None):
    """`check`'s step: with `--courtlistener`, ask (the key file read first, names only printed); then the block.
    Returns nothing the exit code reads."""
    fed = res.get("federal")
    want = bool(getattr(a, "courtlistener", False))
    if not fed or not fed.get("cites"):
        if want:
            printer("\ncourtlistener: no federal reporter citation (U.S., F., S. Ct. …) in the drafts - nothing asked")
        return
    if want:
        from .keys import load_key_file
        load_key_file(printer=printer)
        tok = next((os.environ[v] for v in TOKEN_ENV if os.environ.get(v)), "")
        uniq = list(dict.fromkeys(c["cite"] for c in fed["cites"]))
        answers, run = lookup(uniq, cfg.root, tok, printer=printer, requests_mod=requests_mod, sleep=sleep,
                              clock=clock)
        fed.update(asked=True, answers=answers, run=run)
    print_block(fed, printer)
