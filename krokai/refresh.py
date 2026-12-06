"""K088b - `krokai library --refresh [--apply]`: which law files of this matter have a newer edition at the publisher.

A matter's law folder is a snapshot: a quotation of text the publisher has since revised reads VERIFIED, because the
old copy is the only copy, and refreshing by hand is `krokai fetch` + `krokai intake` per norm. This module downloads
the CURRENT edition of every register entry that has a download record again, decides per file whether the publisher's
TEXT changed, names every file it could not check and why, and - only with `--apply` - takes each new edition in
through `intake` (its revision report; the old edition kept and marked SUPERSEDED).

Each rule was measured before it was written (private record K088 part 1, 2026-12-06, through `krokai fetch`):
  * BYTES ARE NOT A CHANGE TEST. 14 of 14 USCIS Policy Manual chapters downloaded nine days apart differed in their
    bytes and not in their text; `intake` files any new bytes as a REVISION, so a refresh that handed every download
    to `intake` would re-file every chapter on every run.
  * THE WHOLE PAGE IS NOT THE LAW. K026's 27 old / new pairs: a whole-page comparison called all 27 changed; 9 differed
    only in the site menu (outside the page's single <main>) and in the manual-wide «Current as of» date (inside it).
    The text compared is the page's <main> when it holds exactly one, and only the publisher's EDITION STAMPS are
    masked - a date in the law's own text (an effective date) must stay a change.
  * eCFR's recorded point-in-time URL returns the recorded day's text forever (4 of 4 identical bytes): it is moved to
    the title's `up_to_date_as_of`, the day eCFR says the title is current through (ecfr.gov «Understanding eCFR
    Dates»).
  * A publisher's change list misses editorial corrections - 8 CFR 204's «exectuve» -> «executive» was in no eCFR
    versioner list - so nothing here trusts a change list: the text is compared.
  * Python's own robots.txt reader refused every path of www.uscis.gov (`read()` sends no User-Agent, gets HTTP 403 and
    reads it as «disallow all»), and `can_fetch` follows RFC 9309 only from Python 3.13.14 / 3.14.5 (gh-138907, merged
    2026-05-04) - first match and a literal `*` / `$` before that, on the 3.9 - 3.12 this package supports. robots.txt
    is read here with the product's own client and matched by the RFC 9309 rules, the same on every Python.
"""
from __future__ import annotations

import datetime
import difflib
import html
import io
import json
import os
import random
import re
import shutil
import time
from collections import Counter, deque
from urllib.parse import urlparse

from .fetch import (_DATE, _EDITION_TEXT, _UA, MIN_TEXT_LAYER, _address_keys, _registry, _store, _write_registry,
                    edition_date, edition_order, fetch_url, intake, revision_diff, revision_doubt, save_by_hand,
                    sha256_of)

STAGING = os.path.join(".krokai", "refresh")
# The machine's politeness rule (a random 3-11 s between two requests to one host, never a metronome) under the
# host's own Crawl-delay, whichever is longer - E-1280: www.uscis.gov asks 10 s, read only after a 39-request run.
PACE = (3.0, 11.0)
# An eCFR point-in-time URL whose day stands this far before its download was asked for on purpose (K044: «the law on
# the filing date») and is kept; every eCFR URL on the K101b shelf was 3 days older than its download (44 of 44).
ECFR_DATED_DAYS = 31
# The product tokens `fetch._UA` sends; a robots.txt group naming any of them binds this client (RFC 9309 2.2.1).
UA_TOKENS = ("krokai-law", "krokai", "python-requests")

ORDER = ("NEW EDITION", "TAKEN IN", "REVIEW", "URL DEAD", "REFUSED", "NOT CHECKED", "STALE COPY", "DATED",
         "UNCHANGED")
NEEDS_A_PERSON = {"NEW EDITION", "REVIEW", "URL DEAD", "REFUSED", "NOT CHECKED", "STALE COPY"}

# ---------------------------------------------------------------------------------------------------- the text compared
# K028's edition stamps + OLRC's second stamp on every uscode.house.gov section («Text contains those laws in effect
# through Public Law 119-142 (November 10, 2026)», K088 part 1 on 8 USC 1154), which K028's `edition_date` never read.
_STAMPS = tuple(rx for rx, _how in _EDITION_TEXT) + (
    re.compile(r"laws in effect through Public Law\s+\d+[-\u2013]\d+\s*\(" + _DATE + r"\)", re.I),
)
STAMP = "[EDITION STAMP]"
_MAIN_OPEN = re.compile(r"<main(?=[\s>])[^>]*>", re.I)
_MAIN_CLOSE = re.compile(r"</main\s*>", re.I)
# A page with no single <main>, its content block measured per publisher (K088b, 2026-12-06, a section saved 2026-11-27
# and again 2026-12-06): uscode.house.gov prints the section, its notes and the «laws in effect through» stamp inside
# `page_content_internal`; the site menu (its release-point links) and the «current through» banner stand before it.
_CONTAINERS = {
    # The tag is `<div id="content" class="page_content_internal section-page">`: matched in any attribute order (the
    # first rule took the class as the first attribute and matched nothing on either copy).
    "uscode.house.gov": (re.compile(r'<div\b[^>]*\sclass="page_content_internal[\s"]', re.I),
                         re.compile(r'<div\s+id="footer"', re.I)),
}


def mask_stamps(text):
    """`(text, stamps)`: every publisher edition stamp replaced by one marker, and the stamps as printed."""
    found = []
    text = text or ""
    for rx in _STAMPS:
        found += [" ".join(m.group(0).split()) for m in rx.finditer(text)]
        text = rx.sub(STAMP, text)
    return text, found


def _between(raw, start_rx, end_rx):
    a, b = list(start_rx.finditer(raw)), list(end_rx.finditer(raw))
    if len(a) == 1 and len(b) == 1 and a[0].start() < b[0].start():
        return raw[a[0].start():b[0].start()]
    return None


def page_text(path, url=""):
    """`(text, how)`: the page's single <main> (or its publisher's measured content block), tags out and entities
    unescaped the way `readers._text_body` reads markup; the whole file through `read_any` otherwise."""
    from .consult import host_of
    from .readers import _decode_text, read_any
    if not path.lower().endswith((".html", ".htm")):
        return read_any(path), "the whole file"
    with open(path, "rb") as fh:
        raw = _decode_text(fh.read())
    seg, how = _between(raw, _MAIN_OPEN, _MAIN_CLOSE), "the page's <main>"
    if seg is None:
        host = host_of(url or "")
        rule = _CONTAINERS.get(host)
        seg, how = (_between(raw, *rule) if rule else None), "the page's content block (%s)" % host
    if seg is None:
        return read_any(path), "the whole page (no single <main>)"
    # A <nav> is a block of navigation links (HTML: «a section with navigation links»), never the law's words: the
    # content block of 8 USC 1154 still differed by its breadcrumb «Previous Browse / Title 8 / § 1154 Next» -> «… /
    # Chapter 12 / Subchapter II / Part I / § 1154 Next» (`<nav class="section-nav">`, 2026-11-27 vs 2026-12-06).
    seg = re.sub(r"<(script|style|nav)\b[^>]*>.*?</\1\s*>", " ", seg, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", seg)), how


def _clip(s, n=70):
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[:n - 1] + "\u2026"


def _word_edits(gone, added, limit=3):
    """The first word-level edits: each gone sentence paired with the most alike new one (at least 60 % of its words)."""
    out, pool = [], list(added)
    for g in gone[:40]:
        gw = g.split()
        best, score = None, 0.0
        for a in pool[:200]:
            r = difflib.SequenceMatcher(None, gw, a.split(), autojunk=False).ratio()
            if r > score:
                best, score = a, r
        if best is None or score < 0.6:
            continue
        aw = best.split()
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, gw, aw, autojunk=False).get_opcodes():
            if op != "equal":
                out.append("\u00ab%s\u00bb -> \u00ab%s\u00bb" % (_clip(" ".join(gw[i1:i2])) or "(nothing)",
                                                                _clip(" ".join(aw[j1:j2])) or "(nothing)"))
                if len(out) >= limit:
                    return out
        pool.remove(best)
    if not out and (gone or added):
        if gone:
            out.append("gone: \u00ab%s\u00bb" % _clip(gone[0], 140))
        if added:
            out.append("new: \u00ab%s\u00bb" % _clip(added[0], 140))
    return out


def _stamp_change(old, new):
    a, b = sorted(set(old) - set(new)), sorted(set(new) - set(old))
    if not a and not b:
        return ""
    return "the publisher's stamp \u00ab%s\u00bb -> \u00ab%s\u00bb" % (_clip("; ".join(a), 90) or "-",
                                                                     _clip("; ".join(b), 90) or "-")


def compare(old_path, new_path, old_url="", new_url="", address=""):
    """The verdict for a download against the register's current edition: a dict with `verdict` (UNCHANGED, NEW
    EDITION, STALE COPY, REVIEW, NOT CHECKED) and `detail`."""
    from .readers import read_any
    with open(old_path, "rb") as fh:
        old_bytes = fh.read()
    with open(new_path, "rb") as fh:
        new_bytes = fh.read()
    if sha256_of(old_bytes) == sha256_of(new_bytes):
        return {"verdict": "UNCHANGED", "detail": "identical bytes"}
    whole_old, whole_new = read_any(old_path), read_any(new_path)
    if len(whole_new.strip()) < MIN_TEXT_LAYER:
        return {"verdict": "NOT CHECKED",
                "detail": "only %d characters could be read from the download - a scan, a cut download or a format "
                          "the readers do not take; nothing compared" % len(whole_new.strip())}
    a, how_a = page_text(old_path, old_url)
    b, how_b = page_text(new_path, new_url or old_url)
    how = how_a
    if how_a != how_b:
        # Like is compared with like: a page laid out anew (one copy with a single <main>, the other without) is
        # compared whole on both sides - more false changes, never a change hidden by reading less of one side.
        a, b = whole_old, whole_new
        how = "the whole page (the two copies are laid out differently: %s / %s)" % (how_a, how_b)
    ma, old_stamps = mask_stamps(a)
    mb, new_stamps = mask_stamps(b)
    d = revision_diff(ma, mb)
    stamp = _stamp_change(old_stamps, new_stamps)
    if not d["gone"] and not d["added"] and not d["moved"]:
        return {"verdict": "UNCHANGED",
                "detail": "same text in %s; only the page around it changed%s" % (how, ("; " + stamp) if stamp else "")}
    ed_old = edition_date(a, old_url)[0] or edition_date(whole_old, old_url)[0]
    ed_new = edition_date(b, new_url or old_url)[0] or edition_date(whole_new, new_url or old_url)[0]
    counts = "%d sentence(s) gone, %d new, %d moved in %s" % (len(d["gone"]), len(d["added"]), d["moved"], how)
    if edition_order(ed_new, ed_old) == -1:
        return {"verdict": "STALE COPY",
                "detail": "the publisher's date on the download (%s) is OLDER than the copy on disk (%s) - a stale copy "
                          "(a cache or a mirror), not taken; %s" % (ed_new, ed_old, counts)}
    doubt = revision_doubt(whole_old, whole_new, os.path.basename(old_path), address)
    if doubt:
        return {"verdict": "REVIEW", "detail": "%s %s - `intake` would refuse it; read both copies" % (doubt, counts)}
    edits = _word_edits(d["gone"], d["added"])
    return {"verdict": "NEW EDITION",
            "detail": counts + ((" (edition %s -> %s)" % (ed_old or "?", ed_new or "?")) if (ed_old or ed_new) else "")
            + (("; " + stamp) if stamp else "") + (("; " + "; ".join(edits)) if edits else "")}


# ------------------------------------------------------------------------------------------------------ robots.txt
_UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")


def _canon(path):
    """RFC 9309 2.2.2: one form for a rule and a URL - a percent-encoded unreserved character decoded, every other
    escape in upper case, every octet outside ASCII percent-encoded."""
    def dec(m):
        ch = chr(int(m.group(1), 16))
        return ch if ch in _UNRESERVED else "%" + m.group(1).upper()
    s = re.sub(r"%([0-9A-Fa-f]{2})", dec, path or "")
    return "".join(c if ord(c) < 128 else "".join("%%%02X" % x for x in c.encode("utf-8")) for c in s)


def _rule_rx(pattern):
    p = _canon(pattern)
    anchored = p.endswith("$")
    body = p[:-1] if anchored else p
    rx = ".*".join(re.escape(part) for part in body.split("*"))
    return re.compile(rx + (r"\Z" if anchored else ""), re.S), len(p)


class Robots(object):
    """One host's robots.txt as RFC 9309 reads it. `reachable` False: the file could not be read (a 5xx answer, a
    network or TLS error) - RFC 9309 2.3.1.4: assume complete disallow, so the host is not checked at all."""

    def __init__(self, rules=(), delay=None, note="", reachable=True):
        self.rules, self.delay, self.note, self.reachable = list(rules), delay, note, reachable

    def allows(self, url):
        """The longest matching rule decides, `Allow` wins a tie, no match allows (RFC 9309 2.2.2)."""
        if not self.reachable:
            return False
        u = urlparse(url)
        path = _canon((u.path or "/") + ("?" + u.query if u.query else ""))
        if path == "/robots.txt":
            return True
        best = None
        for allow, rx, n in self.rules:
            if rx.match(path) and (best is None or n > best[0] or (n == best[0] and allow)):
                best = (n, allow)
        return True if best is None else best[1]


def parse_robots(text, tokens=UA_TOKENS):
    """RFC 9309: groups start at a run of user-agent lines; every group naming one of `tokens` (case-insensitive) is
    merged, else every `*` group; rules before the first user-agent line belong to no group. Crawl-delay, an extension
    outside the RFC, is honoured as the longest the chosen groups ask."""
    groups, cur, in_agents = [], None, False
    for line in (text or "").splitlines():
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = (x.strip() for x in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if not in_agents:
                cur = {"agents": [], "rules": [], "delay": None}
                groups.append(cur)
                in_agents = True
            cur["agents"].append(val.lower())
        elif key in ("allow", "disallow", "crawl-delay"):
            in_agents = False
            if cur is None:
                continue
            if key == "crawl-delay":
                try:
                    v = float(val)
                except ValueError:
                    continue
                if v >= 0:
                    cur["delay"] = max(cur["delay"] or 0.0, v)
            elif val:
                rx, n = _rule_rx(val)
                cur["rules"].append((key == "allow", rx, n))

    def names_us(g):
        return any(a.split("/")[0].strip() in tokens for a in g["agents"])

    chosen = [g for g in groups if names_us(g)] or [g for g in groups if "*" in g["agents"]]
    delays = [g["delay"] for g in chosen if g["delay"] is not None]
    return Robots([r for g in chosen for r in g["rules"]], max(delays) if delays else None)


def read_robots(base, timeout=30):
    """A host's robots.txt through the product's client and User-Agent (`fetch._UA`) - never `RobotFileParser.read()`."""
    import requests
    try:
        r = requests.get(base + "/robots.txt", timeout=timeout, allow_redirects=True, headers={"User-Agent": _UA})
    except Exception as exc:                                                         # noqa: BLE001
        return Robots(note="robots.txt could not be read (%s) - RFC 9309: assume every path disallowed"
                           % type(exc).__name__, reachable=False)
    code = r.status_code
    if 200 <= code < 300:
        rb = parse_robots((r.content or b"")[:512000].decode("utf-8", "replace"))
        rb.note = "robots.txt read" + (", Crawl-delay %g s" % rb.delay if rb.delay else "")
        return rb
    if 400 <= code < 500:
        return Robots(note="robots.txt HTTP %d - no rules (RFC 9309: the site may be read)" % code)
    return Robots(note="robots.txt HTTP %d - RFC 9309: assume every path disallowed" % code, reachable=False)


# ------------------------------------------------------------------------------------------------------------- eCFR
_ECFR_PIT = re.compile(r"^(https?://(?:www\.)?ecfr\.gov/api/versioner/v1/full/)(\d{4}-\d\d-\d\d)(/title-(\d+)\.xml\b.*)$",
                       re.I | re.S)


def read_titles(base, timeout=30):
    """`({title number: titles.json row}, why)` - one request per run; `(None, why)` when it cannot be read."""
    import requests
    try:
        r = requests.get(base + "/api/versioner/v1/titles.json", timeout=timeout,
                         headers={"User-Agent": _UA, "Accept": "application/json"})
        if r.status_code != 200:
            return None, "HTTP %d" % r.status_code
        data = json.loads((r.content or b"").decode("utf-8"))
        return {str(t.get("number")): t for t in data.get("titles") or [] if isinstance(t, dict)}, ""
    except Exception as exc:                                                         # noqa: BLE001
        return None, type(exc).__name__


def ecfr_target(url, fetched_at, titles):
    """`(url to download, note, problem)`; `problem` = `(verdict, why)` when nothing is to be downloaded."""
    m = _ECFR_PIT.match(url or "")
    if not m:
        return url, "", None
    was, title, got = m.group(2), m.group(4), (fetched_at or "")[:10]
    try:
        gap = (datetime.date.fromisoformat(got) - datetime.date.fromisoformat(was)).days if got else 0
    except ValueError:
        gap = 0
    if gap > ECFR_DATED_DAYS:
        return None, "", ("DATED", "eCFR's text as of %s, downloaded %s - a dated edition (the law on a chosen day) "
                                   "stays as it is; fetch today's text yourself if the matter needs it" % (was, got))
    if titles is None:
        return None, "", ("NOT CHECKED", "eCFR's titles list could not be read, so today's date for title %s is "
                                         "unknown - the recorded URL returns its own day's text, never a newer one"
                          % title)
    t = titles.get(title)
    if not t:
        return None, "", ("NOT CHECKED", "eCFR's titles list has no title %s" % title)
    if t.get("processing_in_progress"):
        return None, "", ("NOT CHECKED", "eCFR is reprocessing title %s right now - run the refresh again later"
                          % title)
    now = str(t.get("up_to_date_as_of") or "")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", now):
        return None, "", ("NOT CHECKED", "eCFR's titles list gives title %s no up_to_date_as_of date" % title)
    if now <= was:
        return url, "", None
    return m.group(1) + now + m.group(3), "eCFR's date moved %s -> %s (the title is current through %s)" % (
        was, now, now), None


# ------------------------------------------------------------------------------------------------------------ hints
def _suggestion(address, url, packs):
    from .suggest import suggest_for_key
    keys = _address_keys(address, packs)
    s = suggest_for_key(sorted(keys)[0]) if keys else None
    if s and s.command and s.url and s.url != url and "{" not in s.url:
        return '%s, then `krokai intake --address "%s"`' % (s.command, address)
    return ""


def _dead_hint(address, url, packs):
    return _suggestion(address, url, packs) or (
        'find where the publisher put it now, then `krokai fetch "<its new address>"` and '
        '`krokai intake --address "%s"`' % address)


# ---------------------------------------------------------------------------------------------------------- the run
def _host_base(url):
    u = urlparse(url)
    return "%s://%s" % (u.scheme or "https", u.netloc)


def _classify(oc):
    """`(verdict, detail)` for a download `fetch_url` did not save."""
    kind = oc.get("kind")
    if kind == "http":
        st = oc.get("status") or 0
        if st in (401, 403):
            return "REFUSED", "HTTP %d - the publisher refused this client" % st
        if st == 429 or st >= 500:
            return "NOT CHECKED", "HTTP %d - the publisher could not answer now; run the refresh again later" % st
        return "URL DEAD", "HTTP %d - nothing at this address now" % st
    if kind == "bot-wall":
        return "REFUSED", "the answer was a bot wall, an error page or a loading stub"
    if kind == "soft404":
        why = oc.get("why") or ""
        if re.search(r"request access|access denied|just a moment|attention required", why, re.I):
            return "REFUSED", why
        return "URL DEAD", why
    if kind == "request-failed":
        return "NOT CHECKED", "the request failed: %s" % _clip(oc.get("error"), 160)
    if kind == "refused-host":
        return "NOT CHECKED", "`fetch` refused it: %s" % (oc.get("why") or "")
    if kind == "empty":
        return "NOT CHECKED", "the publisher answered with an empty body"
    return "NOT CHECKED", "nothing was saved (%s)" % (kind or "no answer")


def refresh(root, cfg, packs, apply=False, printer=print, sleep=None, clock=None, rng=None,
            timeout=45):
    """Check every register entry's current edition against its publisher. Returns `(rows, exit code)`: 0 when every
    file was checked and is current (or was taken in), 1 when a row needs a person, 2 when nothing could run."""
    rng = rng or random.Random()
    sleep, clock = sleep or time.sleep, clock or time.monotonic
    reg = _registry(root)
    if not reg:
        printer("The law register is empty - nothing in this matter was taken in through `krokai fetch` + "
                "`krokai intake`, so there is nothing to refresh.")
        return [], 0
    try:
        import requests  # noqa: F401
    except ImportError:
        from .engines import command_for
        printer("`requests` is not installed, so nothing can be downloaded: %s" % command_for("fetch"))
        return [], 2
    from .consult import host_of

    # One folder per run, never shared: two runs in one second (`--refresh`, then `--refresh --apply`) shared a folder
    # in the first build - the second download beside the first, and `intake --address` refused a folder of two files.
    stage = first = os.path.join(root, STAGING, time.strftime("%Y%m%d-%H%M%S"))
    k = 1
    while os.path.exists(stage):
        k += 1
        stage = "%s-%d" % (first, k)
    os.makedirs(stage)
    rows, by_url = [], {}
    for kid, e in sorted(reg.items(), key=lambda kv: str(kv[1].get("address") or kv[0]).lower()):
        row = {"kid": kid, "address": e.get("address") or kid, "path": e.get("path") or "", "url": e.get("url") or "",
               "fetched_at": e.get("fetched_at") or "", "verdict": None, "detail": "", "hint": "", "staged": ""}
        rows.append(row)
        if not row["url"]:
            row.update(verdict="NOT CHECKED", detail="no download record - the file was saved by hand",
                       hint=_suggestion(row["address"], "", packs))
        elif not os.path.isfile(row["path"]):
            row.update(verdict="NOT CHECKED", detail="the register's current file %s is not on disk"
                                                     % _store(root, row["path"]))
        else:
            by_url.setdefault(row["url"], []).append(row)

    queues = {}
    for url in by_url:
        base = _host_base(url)
        q = queues.setdefault(base, deque([("robots", None)]))
        if _ECFR_PIT.match(url) and ("titles", None) not in q:
            q.append(("titles", None))
    for url in by_url:
        queues[_host_base(url)].append(("file", url))
    nfiles = sum(len(v) for v in by_url.values())
    printer("Checking %d law file(s) at %d address(es) on %d host(s). robots.txt of each host is read first, and two "
            "requests to one host stand at least a random %g-%g s apart (longer where its robots.txt asks)."
            % (nfiles, len(by_url), len(queues), PACE[0], PACE[1]))
    if queues:
        longest = max(queues, key=lambda b: len(queues[b]))
        printer("At that pace the run takes about %d minute(s) - %s has %d request(s); a Crawl-delay makes it longer."
                % (max(1, round(len(queues[longest]) * sum(PACE) / 2.0 / 60.0)), host_of(longest),
                   len(queues[longest])))

    robots, titles, titles_why = {}, None, "not asked"
    next_at = {b: 0.0 for b in queues}
    n = 0
    while any(queues.values()):
        base = min((b for b in queues if queues[b]), key=lambda b: next_at[b])
        wait = next_at[base] - clock()
        if wait > 0:
            sleep(wait)
        job, url = queues[base].popleft()
        rb = robots.get(base)
        asked = False
        if job == "robots":
            rb = robots[base] = read_robots(base, timeout=min(timeout, 30))
            asked = True
            printer("  %-34s %s" % (host_of(base), rb.note))
            if not rb.reachable:
                # RFC 9309 2.3.1.4: no request to this host at all - its files are named, none is waited for.
                for _job, u in [j for j in queues[base] if j[0] == "file"]:
                    for r in by_url[u]:
                        r.update(verdict="NOT CHECKED", detail=rb.note)
                queues[base].clear()
            elif rb.delay and rb.delay > PACE[1]:
                printer("  %-34s asks %g s between requests: its %d file(s) take about %d minute(s)"
                        % ("", rb.delay, len([j for j in queues[base] if j[0] == "file"]),
                           max(1, round(len(queues[base]) * rb.delay / 60.0))))
        elif job == "titles":
            if rb.allows(base + "/api/versioner/v1/titles.json"):
                titles, titles_why = read_titles(base, timeout=min(timeout, 30))
                asked = True
            else:
                titles_why = "robots.txt does not allow it"
        else:
            group = by_url[url]
            target, note, problem = ecfr_target(url, group[0]["fetched_at"], titles)
            if problem and problem[0] == "NOT CHECKED" and titles is None and _ECFR_PIT.match(url):
                problem = (problem[0], problem[1] + " (%s)" % titles_why)
            if problem:
                for r in group:
                    r.update(verdict=problem[0], detail=problem[1])
                continue
            if not rb.reachable:
                for r in group:
                    r.update(verdict="NOT CHECKED", detail=rb.note)
                continue
            if not rb.allows(target):
                # Measured live 2026-12-06: www.ecfr.gov's robots.txt holds «Disallow: /api/versioner/v1/full/» for
                # every client - the refresh, an automated client, never asks; a download the person asks for is
                # theirs to make (`suggest` names the same URL for eCFR).
                for r in group:
                    r.update(verdict="NOT CHECKED",
                             detail="the host's robots.txt does not allow this path for automated clients - the "
                                    "refresh is one, so nothing was requested" + ("; %s" % note if note else ""),
                             hint='a download you ask for yourself: `krokai fetch "%s"`, then `krokai intake '
                                  '--address "%s"`' % (target, r["address"]))
                continue
            n += 1
            sub = os.path.join(STAGING, os.path.basename(stage), "%03d" % n)
            oc = {}
            fetch_url(target, root, cfg=cfg, packs=packs, timeout=timeout, printer=lambda *_a: None,
                      inbox_dir=sub, outcome=oc)
            asked = True
            for r in group:
                r["requested"], r["moved"] = target, note
                if oc.get("kind") != "saved":
                    r["verdict"], r["detail"] = _classify(oc)
                    if r["verdict"] == "URL DEAD":
                        r["hint"] = _dead_hint(r["address"], url, packs)
                    elif r["verdict"] == "REFUSED":
                        r["hint"] = save_by_hand(target, r["address"])
                    continue
                try:
                    v = compare(r["path"], oc["path"], url, target, r["address"])
                except Exception as exc:                                             # noqa: BLE001
                    v = {"verdict": "NOT CHECKED", "detail": "the two copies could not be compared (%s: %s)"
                                                             % (type(exc).__name__, _clip(str(exc), 120))}
                r["verdict"], r["detail"] = v["verdict"], (note + "; " if note else "") + v["detail"]
                r["staged"] = oc["path"]
            _settle_download(oc.get("path"), group)
        if asked:
            next_at[base] = clock() + max(rb.delay or 0.0, rng.uniform(*PACE))

    if apply:
        _apply(root, cfg, packs, rows)
    rows.sort(key=lambda r: (ORDER.index(r["verdict"]), str(r["address"]).lower()))
    report = _report(root, rows, stage, apply)
    _print_rows(root, rows, printer, apply)
    printer("")
    printer("report: %s" % os.path.relpath(report, root))
    return rows, (1 if any(r["verdict"] in NEEDS_A_PERSON for r in rows) else 0)


def _settle_download(path, group):
    """One download, several register entries: each that needs the new file gets its own copy (each goes through
    `intake` alone); a download no entry needs - every one UNCHANGED - is deleted at once."""
    if not path:
        return
    keep = [r for r in group if r["verdict"] in ("NEW EDITION", "REVIEW", "STALE COPY")]
    if not keep:
        shutil.rmtree(os.path.dirname(path), ignore_errors=True)
        for r in group:
            r["staged"] = ""
        return
    for k, r in enumerate(group):
        if r not in keep:
            r["staged"] = ""
        elif k and keep[0] is not r:
            d = os.path.dirname(path) + "-%d" % k
            os.makedirs(d, exist_ok=True)
            for f in (path, path + ".meta.json"):
                if os.path.exists(f):
                    shutil.copy2(f, os.path.join(d, os.path.basename(f)))
            r["staged"] = os.path.join(d, os.path.basename(path))


def _apply(root, cfg, packs, rows):
    """`--apply`: each NEW EDITION through `intake` from its own staging folder, under its register address; the
    check is recorded on each UNCHANGED entry. Nothing else is written."""
    for r in rows:
        if r["verdict"] != "NEW EDITION" or not r["staged"]:
            continue
        res = intake(root, cfg, packs, address=r["address"], printer=lambda *_a: None,
                     inbox_dir=os.path.dirname(r["staged"]))
        took = [(s, x) for s, _f, x in res if "REVISION" in s]
        if took:
            r["verdict"], r["detail"] = "TAKEN IN", r["detail"] + " - taken in: " + took[0][1]
            r["staged"] = ""
        else:
            r["detail"] += " - `intake` did not take it: " + "; ".join("%s %s" % (s, x) for s, _f, x in res
                                                                       if s != "marked")
    reg = _registry(root)
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    touched = False
    for r in rows:
        if r["verdict"] == "UNCHANGED" and r["kid"] in reg:
            reg[r["kid"]]["checked_at"], reg[r["kid"]]["checked_how"] = now, _clip(r["detail"], 300)
            touched = True
    if touched:
        _write_registry(root, reg)


def _row_lines(root, r, apply):
    out = ["%-12s %s  (%s)" % (r["verdict"], r["address"], _store(root, r["path"]) or "-"),
           "             %s" % r["detail"]]
    if r.get("requested") and r["requested"] != r["url"]:
        out.append("             asked: %s" % r["requested"])
    if r["staged"]:
        out.append("             the new copy: %s" % os.path.relpath(r["staged"], root))
    if r["hint"]:
        out.append("             way out: %s" % r["hint"])
    if r["verdict"] == "NEW EDITION" and not apply:
        out.append("             take it in: `krokai library --refresh --apply` (its revision report; the old "
                   "edition is kept and marked SUPERSEDED)")
    return out


def _print_rows(root, rows, printer, apply):
    c = Counter(r["verdict"] for r in rows)
    printer("")
    printer("law files: %d - %s" % (len(rows), ", ".join("%s %d" % (v, c[v]) for v in ORDER if c[v])))
    for r in rows:
        if r["verdict"] != "UNCHANGED":
            for line in _row_lines(root, r, apply):
                printer(line)
    if c["UNCHANGED"]:
        printer("UNCHANGED    %d file(s) - the publisher's text is the text on disk (listed in the report)"
                % c["UNCHANGED"])


def _report(root, rows, stage, apply):
    os.makedirs(stage, exist_ok=True)
    p = os.path.join(stage, "REFRESH.md")
    c = Counter(r["verdict"] for r in rows)
    lines = ["# Law refresh - %s" % time.strftime("%Y-%m-%d %H:%M"), "",
             "%d law file(s): %s." % (len(rows), ", ".join("%s %d" % (v, c[v]) for v in ORDER if c[v])),
             "%s" % ("`--apply`: new editions taken in through `intake`, the check recorded on the unchanged files."
                     if apply else "Report only: nothing in the library or the register was changed."), ""]
    for r in rows:
        lines.append("- " + "\n  ".join(_row_lines(root, r, apply)))
    with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    return p
