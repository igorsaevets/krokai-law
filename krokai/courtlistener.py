"""K043c: federal reporter citations asked of CourtListener's citation lookup - `check --courtlistener`, network, opt-in.

Every 2026 sanctions order for AI-assisted filings that the K043 census read named the same first failure: a case
citation that names no decision at all. A quotation check cannot see it, and the I&N twin (`eoir.py`) covers I&N Dec.
only, so a fabricated «123 F.4th 456» left every report clean. This asks CourtListener (Free Law Project) whether a
decision sits at each «volume reporter page» a draft cites, and whether it carries the name the draft gives.

What leaves the machine: the citation numbers only («576 U.S. 644», one per line, built here from digits and the table
below) - never the draft's words, its names or anything around them - and the user's own token in the Authorization
header. The token lives where every krokai key lives (an environment variable, or `keys.env` in the per-user folder of
`krokai keys`), never in the matter, never printed. CourtListener's terms make the token its holder's alone («Do not
share, resell, pool, or transfer … API tokens», «Automated and Agentic Access», read 2026-12-06).

The API, as read on 2026-12-06 (https://www.courtlistener.com/help/api/rest/citation-lookup/, /help/api/rest/ v4.7,
and the vendor's code: freelawproject/courtlistener cl/citations/api_views.py, cl/search/selectors.py, cl/api/utils.py):
- a token is required - measured 2026-12-06 with no token: HTTP 401 «Authentication credentials were not provided.»;
- per citation `status`: 200 one decision, 300 several, 404 none in CourtListener, 400 a reporter it does not know,
  429 past the 250th citation of one request;
- throttles, «on a rolling window» and «all … concurrently»: 60 looked-up citations a minute (a request is refused
  while the citations of the last minute are already >= 60), and 5 requests a minute, 50 an hour, 125 a day for an
  authenticated user; a refused request is HTTP 429 - the lookup's JSON says when to come back (`wait_until` in the
  code, `wait_util` on the docs page), the general throttle's says it in seconds (Django REST framework: «Expected
  available in N seconds.» and `Retry-After`); all three are read. 64 000 characters a request at most;
- a weekly maintenance window, Thursdays 21:00-23:59 Pacific.

K043c-c, the first live answers (2026-12-06, one request of 17 citations; `private` record K043c-b):
- 🔴 a page that is not a first page is answered 200 with the decision BEFORE it when that decision's text prints the
  page as a star page («251 F.3d 1281» -> Kamalthas, whose own citation is 251 F.3d 1279) - so a decision counts as
  found only when one of its OWN citations is the one asked; otherwise the page is «inside» it, never ✓;
- CourtListener spells the agencies out («Immigration & Naturalization Service v. Cardoza-Fonseca», «Department of
  Homeland Security v. Thuraissigiam») - a government party never decides whether two names agree, the other does.

🔴 404 is «CourtListener knows no decision at this citation», never «does not exist»: the K043 panel found a real I&N
decision that 404s (28 I&N Dec. 605), a decision published weeks ago may not carry its reporter citation there yet,
and a page inside a decision with no star page there 404s too (576 U.S. 650, live). A refusal, a throttle, a dead
service or an answer krokai cannot read is NOT CHECKED - never a finding.

robots.txt is not consulted here (K043c): www.courtlistener.com's file asks every robot it does not name `Disallow: /`
and opens «If you would like to crawl CourtListener, please contact us. We also have an extensive REST API and provide
bulk data.» - the API is the channel the publisher offers instead of crawling, gated by the user's own token and the
throttles above, which this module keeps (at most 60 citations a request, a minute from each answer while the last
minute holds 60 citations or 5 requests - across runs, the times kept in the cache file; a 429 ends the run). Measured
the same day: krokai's User-Agent got HTTP 403 on robots.txt itself.

Never in the exit code (as the I&N twin): a 404 can be a real decision CourtListener lacks, and a run's network
weather (no token, a throttle, the maintenance window) must not flip a scripted `check`. An opt-in gate for these
lines is K043h's question, one gate for both twins.
"""
import calendar
import io
import json
import os
import random
import re
import time

from . import held
from .eoir import _close, _fold

API = "https://www.courtlistener.com/api/rest/v4/citation-lookup/"
SITE = "https://www.courtlistener.com"
TOKEN_ENV = ("COURTLISTENER_API_TOKEN", "COURTLISTENER_TOKEN")
CACHE = os.path.join(".krokai", "courtlistener.json")
CACHE_VERSION = 2       # K043c-c: a «found» of 0118c77 never compared the page asked with the decision's own citations
BATCH = 60              # citations per request: the lookup's 60-a-minute throttle
GAP = 61.0              # seconds a request stays in the vendor's minute, counted from its ANSWER (K043c-c, T13)
PER_MINUTE = 5          # the general throttle's requests a minute
MAX_REQUESTS = 10       # per run; the rest wait for the next run (the general limit is 125 requests a day)
AGAIN_DAYS = 7          # «none», «inside» or «unknown reporter» is asked again after this; a found decision never
TIMEOUT = 60
SHOW = 20               # red and yellow lines on the console; REPORT.md lists every one (K043c-c, T7)
MAINTENANCE = "Thursdays 21:00-23:59 Pacific"
KEPT = ("found", "several", "inside", "none", "unknown reporter")

# Canonical form (what is sent) -> the spellings a draft uses: reporters-db's own variations (read 2026-12-06,
# K043c-c T11: «576 US 644», «9 Fed. Appx. 12», «1 F.  4th 2», «S.Ct», «L.Ed.2d» …), any spacing between the parts.
# Longest first: «F. Supp. 2d» before «F. Supp.» before «F.», «U.S. App. D.C.» before «U.S.». I&N Dec. is left to the
# EOIR twin on purpose (CourtListener cannot tell the Board from the AAO, K043). WL, LEXIS and the state reporters
# are not read here (BACKLOG K157).
REPORTERS = (
    ("F. Supp. 3d", r"F\.?\s*Supp\.?\s*3d\.?"),
    ("F. Supp. 2d", r"F\.?\s*Supp\.?\s*2d\.?"),
    ("F. Supp.", r"F\.?\s*Supp\.?"),
    ("F. App'x", r"(?:F|Fed)\.?\s*App['\u2019]?x\.?|Fed\.?\s*App\."),
    ("F.4th", r"F\.?\s*4\s?th\.?"),
    ("F.3d", r"F\.?\s*3d\.?"),
    ("F.2d", r"F\.?\s*2d\.?"),
    ("F.R.D.", r"F\.\s*R\.\s*D\."),
    ("F.", r"F\."),
    ("S. Ct.", r"S\.?\s*C[tT]\.?"),
    ("L. Ed. 2d", r"L\.?\s*Ed\.?\s*2d\.?"),
    ("L. Ed.", r"L\.?\s*Ed\.?"),
    ("U.S. App. D.C.", r"U\.\s*S\.\s*App\.\s*D\.\s*C\."),
    ("U.S.", r"U\.?\s*S\.?"),
    ("B.R.", r"B\.\s*R\."),
    ("Fed. Cl.", r"Fed\.\s*Cl\."),
    ("Vet. App.", r"Vet\.\s*App\."),
)
# «576 U.S. 644»: a volume, a reporter, a first page - never «8 U.S.C. 1101» (a letter after «U.S.»), «U.S. Dist.
# LEXIS», a short form «576 U.S. at 650» or a page with no volume («576 U.S. ___»). K043c-c (T12): «1,234 F.3d 567»
# is no volume (none runs past 999) and «123 F.3d 1,234» is page 1234, never page 1.
CITE = re.compile(r"(?<![\w.\u00a7-])(?<!\d,)(?P<vol>\d{1,4})\s+(?P<rep>"
                  + "|".join("(?:%s)" % rx for _, rx in REPORTERS)
                  + r")\s+(?P<page>\d{1,2},\d{3}(?![\d,])|\d{1,5})(?!\w)")
_REP = [(c, re.compile(r"(?:%s)\Z" % rx)) for c, rx in REPORTERS]
_APOS = chr(0x2019)
# Words that never tell two decisions apart: signals, the government side of a caption - in full and in the Bluebook's
# abbreviations (K043c-c: «Dep't of Homeland Sec.», «Att'y Gen.», «Immigr. & Naturalization Serv.») - corporate tails.
_STOP = {"see", "also", "cf", "accord", "compare", "contra", "but", "e.g", "eg", "in", "re", "ex", "parte", "rel",
         "the", "of", "and", "for", "on", "behalf", "matter", "et", "al", "v", "vs", "inc", "llc", "ltd", "corp",
         "corporation", "co", "company", "united", "states", "america", "u.s", "us", "usa", "people", "state",
         "commonwealth", "government", "secretary", "attorney", "general", "director", "commissioner", "department",
         "dept", "dep't", "immigration", "naturalization", "service", "services", "citizenship", "homeland",
         "security", "board", "appeals", "court", "district", "county", "city", "applying", "citing", "quoting",
         "jr", "sr", "sec", "sec'y", "secy", "att'y", "atty", "gen", "dir", "comm'r", "commr", "comm'n", "commn",
         "admin", "adm'r", "admr", "bd", "immigr", "serv", "servs", "gov't", "govt"}
# K043c-c (T2): surnames that stand in a caption for an office, not a person - the Attorneys General (acting ones
# included) since 1979 and the Secretaries of Homeland Security since 2003, from Wikipedia's two lists as read
# 2026-12-06 (Todd Blanche since 2026-04-02, Markwayne Mullin since 2026-03-24). «Ng v. Holder» agreed with Nken v.
# Holder's page through «Holder» alone (live, 556 U.S. 418), and a successor is substituted mid-case (Fed. R. App. P.
# 43(c)(2)), so such a surname neither proves nor disproves which decision it is. Common surnames (Smith, Clark,
# Johnson, Kelly, Duke, Wolf, Phillips) are left out: as a party they are more often a person.
_OFFICERS = {"civiletti", "meese", "thornburgh", "barr", "reno", "holder", "ashcroft", "gonzales", "keisler",
             "mukasey", "filip", "lynch", "yates", "boente", "sessions", "whitaker", "rosen", "wilkinson", "garland",
             "mchenry", "bondi", "blanche", "ridge", "loy", "chertoff", "napolitano", "beers", "nielsen", "mcaleenan",
             "gaynor", "pekoske", "mayorkas", "huffman", "noem", "mullin"}
# An agency's initials as a whole party («INS», «DHS», «U.S.C.I.S.», «NLRB»): CourtListener writes the words out.
_ACRONYM = re.compile(r"(?:[A-Z]\.?){2,6}\Z|[A-Z]+&[A-Z]+\Z")
_LEAD = {"see", "cf", "accord", "also", "compare", "but", "contra", "e.g", "in", "the", "under",
         "applying", "citing", "quoting", "and", "of", "for", "&", "de", "la"}
_NOT_IN_NAME = ";()[]\"\u201c\u201d"
_V = re.compile(r"\s(?:v|vs)\.?\s")
# K043c-c (T6): a sentence opener after a period - a name never runs across it.
_OPENER = re.compile(r"\.\s+(?:See|Cf|Accord|But|Compare|Contra|E\.\s?g|Also|The|This|That|These|Those|In|Under|As|We"
                     r"|It|Here|There|However|Moreover|Thus|Because|Although|When|If|Id)\b")
_CONNECT = {"of", "the", "and", "&", "for", "de", "la", "del", "ex", "rel", "et", "al", "on", "behalf", "d/b/a"}


def canon(rep):
    for c, rx in _REP:
        if rx.match(rep):
            return c
    return rep


def _tail_ok(rest):
    """K043c-c (T6): what may stand between a caption's comma and the citation - the caption's own tail («, Inc.»,
    «, Director, Ohio Dep't of Health») and the same case's parallel citations and pincites («576 U.S. 644, 650,»);
    never a sentence or another case («, 123 F.3d 456, the rule is clear. See Alder»)."""
    m = CITE.search(rest)
    head = rest[:m.start()] if m else rest
    if _OPENER.search(head) or any(not (t[:1].isupper() or t.lower().strip(".") in _CONNECT)
                                   for t in re.findall(r"[^\s,]+", head)):
        return False
    if m and re.sub(r"[\s,&]+|\d{1,5}(?:\s*[-\u2013]\s*\d{1,5})?|n{1,2}\.\s*\d+", "", CITE.sub(" ", rest[m.start():])):
        return False
    return True


def name_before(view, at):
    """The case name a draft writes right before a citation («Alder v. Holder, 811 F.3d 222») or ""."""
    w = view[max(0, at - 220):at]
    m = re.search(r",\s*\Z", w)
    if not m:
        return ""
    rows = re.split(r"\r?\n", w[:m.start()])
    keep_rows = [rows[-1]]
    for row in reversed(rows[:-1]):              # T4: a line break inside a paragraph is a space; a blank line or a
        if not row.strip() or row.lstrip().startswith("#"):      # heading ends the paragraph
            break
        keep_rows.append(row)
    w = " ".join(reversed(keep_rows)).replace("\t", " ")
    w = w[max(w.rfind(c) for c in _NOT_IN_NAME) + 1:].replace("*", "").replace("_", " ")
    k = None
    for k in _V.finditer(w):
        pass
    if k is None:                                # T4: «IN RE GAULT», «In re: Gault»
        r = re.search(r"(?i)\b(?:in\s+re|ex\s+parte):?\s+\S.*\Z", w)
        if not r:
            return ""
        name, _, rest = r.group(0).partition(",")
        return name.strip() if not rest or _tail_ok(rest) else ""
    keep = []
    for tok in reversed(w[:k.start()].split()):
        if not (tok[:1].isupper() or tok[:1].isdigit() or re.match(r"[a-z]+[A-Z]", tok)          # T4: «eBay»
                or tok.lower() in ("of", "the", "and", "&", "for", "de", "la")):
            break
        keep.append(tok)
        if len(keep) >= 8:
            break
    while keep and keep[-1].lower().strip(",.") in _LEAD:        # «See», «and», «The court in» before the name
        keep.pop()
    right, _, rest = w[k.end():].partition(",")  # «Hodges, 576 U.S. 644» before a parallel cite -> «Hodges»
    right = right.strip()
    if _OPENER.search(right) or (rest and not _tail_ok(rest)):   # T6: never across a sentence or another case
        return ""
    return (" ".join(reversed(keep)) + " v. " + right) if keep and right else ""


def _words(part):
    s = _fold(part).replace(_APOS, "'")
    return {w for w in re.findall(r"[a-z0-9][a-z0-9.'-]*", s) if w.strip(".") not in _STOP and len(w.strip(".")) >= 3}


def _party(part, caps):
    """One side of a caption -> (kind, words): «gov» (an agency's initials «INS»), «officer» (only an officer's
    surname «Holder»), «own» (words of its own; a lone two-letter surname «Ng» too), «none» (only government words
    «Dep't of Homeland Sec.», «United States»)."""
    toks = [t.strip(",;:") for t in part.split()]
    toks = [t for t in toks if t and _fold(t).replace(_APOS, "'").strip(".") not in _STOP]
    if not caps and len(toks) == 1 and _ACRONYM.match(toks[0]):
        return "gov", set()
    words = _words(part)
    if words:
        return ("officer" if all(w.strip(".") in _OFFICERS for w in words) else "own"), words
    two = {_fold(t).strip(".") for t in toks if re.match(r"[A-Z][a-zA-Z]\.?\Z", t)}
    return ("own", two) if two else ("none", set())


def _bare(w):
    return re.sub(r"[^a-z0-9-]", "", w).strip("-")


def _abbr(w, full):
    """«Nat'l», «Ass'n», «Univ.», «Mfrs.» against the word they shorten (the Bluebook's T6): the mark (an apostrophe
    or a final period), the same first letter, the letters in order."""
    if "'" not in w and not w.endswith("."):
        return False
    letters = re.sub(r"[^a-z0-9]", "", w)
    if len(letters) < 2 or len(letters) >= len(full) or letters[0] != full[:1]:
        return False
    it = iter(full)
    return all(c in it for c in letters)


def _alike(x, y):
    a, b = _bare(x), _bare(y)
    if not a or not b:
        return False
    if min(len(a), len(b)) < 3:
        return a == b                            # «Ng»: two letters agree by equality only
    return _close(a, b) or _abbr(x, b) or _abbr(y, a)


def _their_words(names):
    out = set()
    for n in names or ():
        s = _fold(n).replace(_APOS, "'")
        out |= set(re.findall(r"[a-z0-9][a-z0-9.'-]*", s)) | set(re.findall(r"[a-z0-9]+", s))
    return {w for w in out if len(_bare(w)) >= 2}


def names_agree(draft, names):
    """The draft's name against CourtListener's names for the decision -> True / False / None (nothing to compare).
    `names`: one decision's names, or a list of them per decision (a 300) - the draft must agree with ONE decision as
    a whole (K043c-c, T3: «Louis v. Parke» is neither «Louis v. Steamboat Buckeye» nor «Fell v. Parke»).
    Every party with words of its own must agree; a government party - an agency's initials («INS v. Cardoza-
    Fonseca»: CourtListener writes «Immigration & Naturalization Service»), only government words, an officer's
    surname («Holder»: hundreds of captions, and successors are substituted) - decides nothing (K043c-c, T2 / T5);
    a petitioner's officer surname counts when nothing else can («Wilkinson v. Garland»). A misspelling agrees
    (`eoir._close`), and so does a Bluebook abbreviation («Nat'l Ass'n of Mfrs.»)."""
    caps = not re.search(r"[a-z]", _V.sub(" ", draft or ""))
    ps = [_party(p, caps) for p in _V.split(draft or "", maxsplit=1)]
    use = [w for k, w in ps if k == "own"]
    if not use and ps and ps[0][0] == "officer":
        use = [ps[0][1]]
    groups = names if names and not isinstance(names[0], str) else [names or []]
    theirs = [t for t in (_their_words(g) for g in groups) if t]
    if not use or not theirs:
        return None
    return any(all(any(_alike(x, y) for x in party for y in t) for party in use) for t in theirs)


def scan(docs):
    """`run.scan_matter`'s federal pass, offline. `docs`: [(tier, file, body, mtime)] -> {"cites": [...]}: one record
    per citation in reading order of each draft's rendered view (what `check` reads, K104d)."""
    from .extract import _page
    out = []
    for d in docs:
        view = _page(d[2] or "")[0]
        for m in CITE.finditer(view):
            cite = "%d %s %d" % (int(m.group("vol")), canon(m.group("rep")), int(m.group("page").replace(",", "")))
            out.append({"cite": cite, "name": name_before(view, m.start()), "tier": d[0], "file": d[1],
                        "as_written": m.group(0)})
    return {"cites": out, "asked": False, "answers": {}, "run": None}


# ------------------------------------------------------------------------------------------------------------ cache
def cache_path(root):
    return os.path.join(root, CACHE)


def _read(root):
    p = cache_path(root)
    if not os.path.exists(p):
        return {}, None
    try:
        data = json.loads(io.open(p, encoding="utf-8").read())
        if not isinstance(data, dict) or not isinstance(data.get("answers") or {}, dict):
            raise ValueError("not a cache")
        return data, None
    except (OSError, ValueError) as exc:
        return {}, "%s unreadable (%s) - every citation asked again" % (CACHE, type(exc).__name__)


def load_cache(root):
    data, err = _read(root)
    return dict(data.get("answers") or {}), err


def _history(data):
    """K043c-c (T14): the times and sizes of the last requests, kept in the cache file so the NEXT run keeps the
    vendor's minute too (two runs 10 s apart sent 120 citations inside one minute)."""
    out = []
    for h in data.get("requests") or ():
        try:
            out.append((float(h[0]), int(h[1])))
        except (TypeError, ValueError, IndexError):
            continue
    return out


def save_cache(root, answers, requests=None):
    p = cache_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    keep = {c: {k: r[k] for k in ("status", "names", "groups", "starts", "ids", "urls", "asked", "v") if k in r}
            for c, r in sorted(answers.items()) if r.get("status") in KEPT}
    doc = {"_doc": "krokai check --courtlistener: CourtListener's answers by citation (K043c). A found decision is "
                   "kept; «none», «inside» and «unknown reporter» are asked again after %d days. `requests`: the "
                   "last requests' times and sizes, for the vendor's minute. Holds no token." % AGAIN_DAYS,
           "answers": keep}
    if requests:
        doc["requests"] = [[round(t, 3), n] for t, n in requests[-2 * PER_MINUTE:]]
    tmp = p + ".krokai-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(doc, indent=1, ensure_ascii=False))
    held.replace(tmp, p, temp=True)       # K107c


def _fresh(rec, now):
    if rec.get("status") in ("found", "several"):
        return rec.get("v") == CACHE_VERSION     # T1: 0118c77's «found» never compared the page with the decision's own
    if rec.get("status") in ("none", "inside", "unknown reporter"):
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


def _own_cites(x):
    return ["%s %s %s" % (c["volume"], c["reporter"], c["page"]) for c in x.get("citations") or ()
            if isinstance(c, dict) and c.get("volume") and c.get("reporter") and c.get("page")]


def _start(x, cite):
    """Where the decision a page falls inside starts, in the reporter and volume asked («251 F.3d 1279»)."""
    vol, _, rest = cite.partition(" ")
    rep = rest.rsplit(" ", 1)[0]
    own = _own_cites(x)
    same = [o for o in own if _same(o.partition(" ")[2].rsplit(" ", 1)[0], rep)]
    return next((o for o in same if o.partition(" ")[0] == vol), same[0] if same else own[0] if own else "?")


def _url(u):
    u = str(u or "")
    return SITE + u if u.startswith("/") else u if u.startswith(SITE + "/") else None      # T17: a full URL too


def _rec(item, stamp, cite=None):
    """One answer -> the record kept. With `cite`, a decision counts only when one of its OWN citations is the one
    asked (K043c-c, T1): CourtListener answers a page inside a decision with that decision (a star page)."""
    if item is None:
        return {"status": "not checked", "why": "CourtListener did not read it as a citation", "asked": stamp}
    st = item.get("status")
    try:
        st = int(st)                             # T17: a status sent as the string «200»
    except (TypeError, ValueError):
        pass
    if st in (200, 300):
        cl, seen = [], set()
        for x in item.get("clusters") or ():
            if not isinstance(x, dict):
                continue
            key = x.get("id") if x.get("id") is not None else (x.get("case_name"), x.get("absolute_url"))
            if key not in seen:                  # T1 (A3): a star-page answer lists one decision twice
                seen.add(key)
                cl.append(x)
        if not cl:
            return {"status": "not checked", "why": "CourtListener's answer names no decision", "asked": stamp}
        mine = cl
        if cite is not None:
            if not any(_own_cites(x) for x in cl):
                return {"status": "not checked", "why": "CourtListener's answer lists no citation of the decision's "
                        "own - krokai cannot tell its first page from a page inside it", "asked": stamp}
            mine = [x for x in cl if any(_same(o, cite) for o in _own_cites(x))]
        use = mine or cl
        groups = [[n for i, n in enumerate(ns) if n not in ns[:i]] for ns in
                  ([x.get(k) for k in ("case_name", "case_name_full", "case_name_short") if x.get(k)] for x in use)]
        names = []
        for g in groups:
            names += [n for n in g if n not in names]
        rec = {"status": ("found" if len(use) == 1 else "several") if mine else "inside", "names": names,
               "groups": groups, "asked": stamp, "v": CACHE_VERSION,
               "ids": [x.get("id") for x in use if x.get("id") is not None],
               "urls": [u for u in (_url(x.get("absolute_url")) for x in use) if u][:3]}
        if not mine:
            rec["starts"] = [_start(x, cite) for x in use]
        return rec
    if st == 404:
        return {"status": "none", "asked": stamp}
    if st == 400:
        return {"status": "unknown reporter", "asked": stamp}
    if st == 429:
        return {"status": "not checked", "why": "past the 250 citations CourtListener looks up in one request",
                "asked": stamp}
    return {"status": "not checked", "why": "CourtListener's status %r" % (st,), "asked": stamp}


def _wait(history, now):
    """K043c-c (T13 / T14): seconds to wait before the next request - while the last minute holds 60 citations or 5
    requests, until enough of them leave it. A minute is counted from each request's ANSWER (the vendor counts from its
    arrival, which comes before), across runs; never more than one minute."""
    recent = sorted((t, n) for t, n in history if now - t < GAP)
    wait = 0.0
    while recent and (sum(n for _, n in recent) >= BATCH or len(recent) >= PER_MINUTE):
        wait = max(wait, recent.pop(0)[0] + GAP - now)
    return min(wait, GAP)


def _retry_after(resp, data):
    """K043c-c (T15): the general throttle's 429 says its wait in seconds - `Retry-After`, and DRF's «Expected available
    in N seconds.»."""
    try:
        v = str((getattr(resp, "headers", None) or {}).get("Retry-After") or "").strip()
    except AttributeError:
        v = ""
    if v.isdigit():
        return int(v)
    m = re.search(r"available in (\d+) second", str((data or {}).get("detail") or "") if isinstance(data, dict) else "")
    return int(m.group(1)) if m else None


def lookup(cites, root, token, printer=print, requests_mod=None, sleep=None, clock=None, rng=None):
    """Ask CourtListener about `cites` (unique «V Reporter P» strings). -> (answers {cite: rec}, run): `run` counts
    what was asked, taken from the cache and sent, and names the problem that stopped it (None, «no token», «no
    requests», «refused», «throttled», «down», «unreadable», «too many»). Every citation gets an answer record;
    one that could not be asked is «not checked» with its reason."""
    sleep = sleep or time.sleep
    clock = clock or time.time
    rng = rng or random.Random()
    stored, cerr = _read(root)
    cache, history = dict(stored.get("answers") or {}), _history(stored)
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

    def keep():                                  # T16: each answered request is on disk before the next one
        try:
            save_cache(root, cache, history)
        except OSError as exc:
            run["cache_error"] = "%s not written (%s)" % (CACHE, type(exc).__name__)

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
    for n, batch in enumerate(batches):
        rest = [c for b in batches[n:] for c in b]
        if n >= MAX_REQUESTS:
            stop("too many", "more than %d citations in one run - the rest are asked on the next run"
                 % (BATCH * MAX_REQUESTS), rest)
            break
        wait = _wait(history, clock())
        if wait > 0:
            wait += rng.uniform(0, 3)
            printer("courtlistener: waiting %.0f s between requests (CourtListener's throttle)" % wait)
            sleep(wait)
        text, offsets = _body(batch)
        try:
            r = requests_mod.post(API, data={"text": text}, timeout=TIMEOUT, allow_redirects=False,
                                  headers={"Authorization": "Token " + token, "User-Agent": _UA,
                                           "Accept": "application/json"})
        except Exception as exc:                                                     # noqa: BLE001
            history.append((clock(), len(batch)))
            stop("down", "CourtListener could not be reached (%s)" % type(exc).__name__, rest)
            break
        history.append((clock(), len(batch)))    # T13: the minute runs from the answer, never from the send
        run["requests"] += 1
        code = getattr(r, "status_code", 0)
        raw = (getattr(r, "content", b"") or b"")[:4000000]
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            data = None
        if code == 429:
            when = (data or {}).get("wait_until") or (data or {}).get("wait_util") if isinstance(data, dict) else None
            secs = None if when else _retry_after(r, data)
            stop("throttled", "CourtListener asks for fewer requests (HTTP 429)%s - run again then"
                 % (" until %s" % when if when else " for %d s" % secs if secs else ""), rest)
            break
        if code in (401, 403):
            said = (data or {}).get("detail") if isinstance(data, dict) else ""
            said = str(said or "")[:120].replace(token, "[token]")
            stop("refused", "CourtListener refused the token (HTTP %d%s) - check it with `krokai keys`"
                 % (code, ": " + said if said else ""), rest)
            break
        if code != 200:
            stop("down", "CourtListener answered HTTP %d%s" % (code, " (a redirect, not followed)" if 300 <= code < 400
                 else " - its weekly maintenance window is %s; run again later" % MAINTENANCE if code >= 500 else ""),
                 rest)
            break
        if not isinstance(data, list):
            stop("unreadable", "an answer krokai cannot read (not a list of citations)", rest)
            break
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(clock()))
        got = _match(batch, offsets, data)
        for c in batch:
            answers[c] = cache[c] = _rec(got.get(c), stamp, c)       # `save_cache` keeps the definitive ones only
        run["asked"] += len(batch)
        keep()
    keep()
    return answers, run


# ----------------------------------------------------------------------------------------------------------- verdict
def verdicts(fed):
    """One group per (citation, name as written): status «none» · «other name» · «inside» (a page inside a decision
    whose name agrees or is not given, K043c-c T1) · «not checked» · «agrees» · «found» (no name to compare), the
    places it stands in and CourtListener's names."""
    ans = (fed or {}).get("answers") or {}
    out = {}
    for c in (fed or {}).get("cites") or []:
        a = ans.get(c["cite"]) or {"status": "not checked", "why": "not asked"}
        st = a.get("status")
        if st == "none":
            v = "none"
        elif st in ("found", "several", "inside"):
            agree = names_agree(c["name"], a.get("groups") or a.get("names")) if c["name"] else None
            v = ("other name" if agree is False else "inside" if st == "inside" else "agrees" if agree
                 else "found")
        else:
            v = "not checked"
        k = (c["cite"], _fold(c["name"]), v)
        g = out.setdefault(k, {"cite": c["cite"], "name": c["name"], "verdict": v, "answer": a, "places": {}})
        g["places"][(c["tier"], c["file"])] = g["places"].get((c["tier"], c["file"]), 0) + 1
    rank = {"none": 0, "other name": 1, "inside": 2, "not checked": 3, "agrees": 4, "found": 5}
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


def _shown(a, most=3):
    """CourtListener's name of each decision in the answer (K043c-c, T3: every one, up to 3) -> (text, count)."""
    firsts = []
    for g in a.get("groups") or ([a["names"][:1]] if a.get("names") else []):
        if g and g[0] not in firsts:
            firsts.append(g[0])
    if not firsts:
        return "«?»", 0
    return (", ".join("«%s»" % x for x in firsts[:most])
            + (" and %d more" % (len(firsts) - most) if len(firsts) > most else "")), len(firsts)


def _when(a):
    """K043c-c (T8): an answer from the cache says when CourtListener gave it."""
    if a.get("cached") and a.get("asked"):
        return ["CourtListener's answer of %s, from the cache (delete %s to ask again)" % (a["asked"][:10], CACHE)]
    return []


def _url_line(g):
    return ["%s - %s" % (u, _places(g)) for u in (g["answer"].get("urls") or [])[:1]] or [_places(g)]


def lines(fed, limit=SHOW):
    """The block `check` prints and REPORT.md carries: [(mark, text, detail lines)]. `limit` caps the red and the
    yellow lines (the console); None lists every one (REPORT.md, K043c-c T7)."""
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
    red = [g for g in gs if g["verdict"] in ("none", "other name")]
    for g in red[:limit] if limit else red:
        a = g["answer"]
        if g["verdict"] == "none":
            out.append(("🔴", "%s - CourtListener knows no decision at this citation: find it in the reporter before "
                              "filing (a real decision CourtListener lacks, or a page that is not the decision's first "
                              "page, reads the same)" % g["cite"],
                        ["the draft: «%s» - %s" % ((g["name"] + ", " if g["name"] else "") + g["cite"], _places(g))]
                        + _when(a)))
        elif a.get("status") == "inside":
            shown, _k = _shown(a)
            out.append(("🔴", "%s - no decision starts at this page in CourtListener: it falls inside %s, which starts "
                              "at %s; the draft names «%s» - check the volume and the page"
                        % (g["cite"], shown, ", ".join(a.get("starts") or ["an earlier page"]), g["name"]),
                        _url_line(g) + _when(a)))
        else:
            shown, k = _shown(a)
            out.append(("🔴", ("%s - CourtListener's decision here is %s; the draft names «%s» - one of the two is wrong"
                               if k < 2 else "%s - CourtListener's decisions here are %s; the draft names «%s» - "
                               "none of them, or the citation is wrong") % (g["cite"], shown, g["name"]),
                        _url_line(g) + _when(a)))
    if limit and len(red) > limit:
        out.append(("🔴", "%d more like these - REPORT.md lists every one" % (len(red) - limit), []))
    ins = [g for g in gs if g["verdict"] == "inside"]
    for g in ins[:limit] if limit else ins:
        a = g["answer"]
        shown, _k = _shown(a)
        out.append(("🟡", "%s - a page inside %s, which starts at %s: a pincite or a wrong first page - cite the first "
                          "page (this one as the pincite); not counted under ✓"
                    % (g["cite"], shown, ", ".join(a.get("starts") or ["an earlier page"])),
                    ["the draft: «%s» - %s" % ((g["name"] + ", " if g["name"] else "") + g["cite"], _places(g))]
                    + _when(a)))
    if limit and len(ins) > limit:
        out.append(("🟡", "%d more pages inside a decision - REPORT.md lists every one" % (len(ins) - limit), []))
    nc = [g for g in gs if g["verdict"] == "not checked"]
    for why in sorted({_why_not(g) for g in nc}):
        mine = [g["cite"] for g in nc if _why_not(g) == why]
        out.append(("⚪", "not checked - %s: %s" % (why, ", ".join(mine[:8]) + (" …" if len(mine) > 8 else "")), []))
    good = [g for g in gs if g["verdict"] in ("agrees", "found")]
    if good:
        every = sum(sum(g["places"].values()) for g in good)
        cmp_ = sum(sum(g["places"].values()) for g in good if g["verdict"] == "agrees")
        bare = every - cmp_                      # T4: a name never compared is named, never hidden in the count
        out.append(("✓", "%s name a decision CourtListener has%s%s" % (
            _n(every, "citation"), " - the name compared and agreeing in %d" % cmp_ if cmp_ else "",
            ("; " if cmp_ else " - ") + "%d with no name to compare" % bare if bare else ""), []))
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
    head, rows = lines(fed, limit=None)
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
