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
  * A change list misses what its reader does not read: for 8 CFR 204.5, whose saved copy prints «exectuve», the only
    version of part 204 eCFR issued after that copy was saved is a NON-substantive one - its amendment date unchanged,
    a new issue date (K193 corrected this note, which had called the fix absent from every list; which edit that
    version made is unproven - the texts that would show it are robots-forbidden, K193c; `currency.py` reads both
    dates) - so nothing here trusts a change list: the text is compared.
  * Python's own robots.txt reader refused every path of www.uscis.gov (`read()` goes through urllib, whose default
    User-Agent `Python-urllib/3.x` gets HTTP 403 there, and reads that 403 as «disallow all»), and `can_fetch` follows
    RFC 9309 only from Python 3.13.14 / 3.14.5 (gh-138907, merged 2026-05-04) - first match and a literal `*` / `$`
    before that, on the 3.9 - 3.12 this package supports. robots.txt is read here with the product's own client and
    matched by the RFC 9309 rules, the same on every Python. Where the RFC reads two ways («the match that has the most
    octets»), the rule's own length decides, as Google's reference parser does (robots.cc
    `LongestMatchRobotsMatchStrategy`: `pattern.length()`).

K088d (2026-12-06) - the K088b panel (seven outside voices, private triage K088c) built inputs that read a real change
UNCHANGED and requests robots.txt forbids; each rule below that names K088d closes one of them, measured first on the
real pages (70 saved pages, K026's 27 pairs, 14 Policy Manual chapters, 8 USC 1154).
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
from urllib.parse import urljoin, urlparse

from .fetch import (_DATE, _EDITION_TEXT, _UA, MIN_TEXT_LAYER, _address_keys, _registry, _store, _write_registry,
                    edition_date, edition_order, fetch_url, intake, revision_diff, revision_doubt, save_by_hand,
                    sha256_of, trust_of)

STAGING = os.path.join(".krokai", "refresh")
# The machine's politeness rule (a random 3-11 s between two requests to one host, never a metronome) under the
# host's own Crawl-delay, whichever is longer - E-1280: www.uscis.gov asks 10 s, read only after a 39-request run.
PACE = (3.0, 11.0)
# An eCFR point-in-time URL whose day stands this far before its download was asked for on purpose (K044: «the law on
# the filing date») and is kept; every eCFR URL on the K101b shelf was 3 days older than its download (44 of 44).
ECFR_DATED_DAYS = 31
# This client's product tokens: a robots.txt group naming one of them is THE group for it (RFC 9309 2.2.1, one
# product token per crawler; Google's robots.cc matches the user-agent line's token, case-insensitively).
UA_TOKENS = ("krokai-law", "krokai")
# K088d: `fetch._UA` also names the library it runs on. The K088b build merged a `python-requests` group into ours,
# and the merge WIDENED what a publisher allowed: «User-agent: * / Disallow: /» + «User-agent: python-requests /
# Allow: /api» allowed /policy-manual/x (panel: grokbuild, orspark13cont). A group naming the library can only ADD a
# restriction now - a path is asked for when both readings allow it.
LIBRARY_TOKENS = ("python-requests",)
# K088d: a redirect is followed by the refresh itself, hop by hop - robots.txt asked and the pace kept for each hop -
# and no further than RFC 9309 2.3.1.2 asks a crawler to follow a robots.txt redirect.
MAX_HOPS = 5

ORDER = ("NEW EDITION", "TAKEN IN", "REVIEW", "URL DEAD", "REFUSED", "NOT CHECKED", "STALE COPY", "DATED",
         "UNCHANGED")
# K088d: DATED needs a person too. The K088b build exited 0 on it, so a file built from an old recipe (eCFR's
# `latest_issue_date`, weeks or months before its download) read «checked and current» while nothing was compared
# (panel: codex, grokbuild, mcspark13, orspark13cont, ocmimo26flashfree).
NEEDS_A_PERSON = {"NEW EDITION", "REVIEW", "URL DEAD", "REFUSED", "NOT CHECKED", "STALE COPY", "DATED"}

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


# K088d: where an element begins or ends inside a line of text (an inline tag - <span>, <a>, <time>); `\s` and
# `str.split()` read it as a space, so no two words glue. A block tag becomes a line break.
_BOUND = "\x1f"
# OLRC prints its stamp in an element of its own after this lead-in (8 USC 1154 saved 2026-11-27 and 2026-12-06:
# `<span class="lawsInEffect">Text contains those laws in effect through Public Law 119-142 (November 10, 2026).</span>`).
_LEAD_IN = re.compile(r"\s*(?:text contains those\s+)?", re.I)
_TRAIL = re.compile(r"[\s.,;:]*")


def mask_stamps(text):
    """`(text, stamps)`: every publisher edition stamp that stands ALONE in its element (alone on its line in a text
    with no markup) replaced by one marker, and the stamps as printed.

    K088d: the K088b build masked a stamp's words anywhere, so a law sentence of the same shape hid its change -
    «Benefits are current as of January 1, 2025.» -> 2026 and «The laws in effect through Public Law 119-142 (…)
    apply.» -> 119-143 read UNCHANGED (panel: codex, grokbuild, orspark12cont, orglm53flash). Measured 2026-12-06 on the
    saved pages: the Policy Manual's «Current as of» fills its own <div> (label and date in two spans), OLRC's stamp its
    own <span> after «Text contains those» - every real stamp stands alone, so a phrase of a stamp's shape inside a
    sentence is the law's text and stays a change."""
    found, out = [], []
    for line in (text or "").split("\n"):
        for rx in _STAMPS:
            pieces, at = [], 0
            for m in rx.finditer(line):
                before = line[:m.start()].rsplit(_BOUND, 1)[-1]
                after = line[m.end():].split(_BOUND, 1)[0]
                if _LEAD_IN.fullmatch(before) and _TRAIL.fullmatch(after):
                    found.append(" ".join(m.group(0).split()))
                    pieces += [line[at:m.start()], STAMP]
                    at = m.end()
            line = "".join(pieces) + line[at:]
        out.append(line)
    return "\n".join(out).replace(_BOUND, " "), found


def _between(raw, start_rx, end_rx):
    a, b = list(start_rx.finditer(raw)), list(end_rx.finditer(raw))
    if len(a) == 1 and len(b) == 1 and a[0].start() < b[0].start():
        return raw[a[0].start():b[0].start()]
    return None


# K088d: a tag starts with a letter (or «/» and a letter) and a quoted attribute value may hold «>». The K088b build
# removed every `<[^>]+>`, so a literal «<» in the law ate the text up to the next «>» - «A payment < $100 for any year
# > 2020» -> $200 read UNCHANGED (panel: mcspark13, orglm53flash). The corpus reader has the same pattern (K154).
_ATTRS = r"[^>\"']*(?:(?:\"[^\"]*\"|'[^']*')[^>\"']*)*>"
_TAG = re.compile(r"</?[A-Za-z]" + _ATTRS)
_BLOCK = re.compile(r"</?(?:address|article|aside|blockquote|body|br|dd|details|div|dl|dt|fieldset|figcaption|figure|"
                    r"footer|form|h[1-6]|header|hr|li|main|nav|ol|p|pre|section|summary|table|tbody|td|tfoot|th|"
                    r"thead|tr|ul)\b" + _ATTRS, re.I)
_NAV = re.compile(r"<nav\b" + _ATTRS + r"(.*?)</nav\s*>", re.S | re.I)
_LINK = re.compile(r"<a\b" + _ATTRS + r".*?</a\s*>", re.S | re.I)
# K088d: a <nav> is dropped only when at least half of its text is link text. The K088b build dropped every <nav>, so
# law wrapped in one read UNCHANGED (panel: codex, mcspark13, orspark12cont, orspark13cont, orglm53flash). Measured
# 2026-12-06 inside the compared slices: the Policy Manual's page tabs 0.70 link text, OLRC's breadcrumb and section
# links 0.74 / 0.79 (the breadcrumb is what differed on 8 USC 1154 - «Title 8» -> «Title 8 / Chapter 12 / …»), a
# «Page sub tree links» label 0.00 and the same on every copy.
NAV_LINKS = 0.5
# K088d: the slice must hold the page's text, or the page is read whole. The K088b build trusted any single <main>, so
# law beside a <main> that held only a heading read UNCHANGED, and a script-built <main> sliced to nothing on both sides
# (panel: codex, mcspark13, orspark12cont, orspark13cont, orglm53flash, ocmimo26flashfree). Measured 2026-12-06 on 70
# saved pages (the K101b shelf's Policy Manual chapters, K026's new editions, OLRC): the slice held 0.843 - 0.99 of the
# page's text outside links, and the text outside it and its links was at most 1 491 characters - a menu is links.
SLICE_SHARE = 0.5


def _markup_text(seg):
    """Markup -> text: scripts, styles and comments out; a block tag a line break, any other tag an element boundary
    (`_BOUND`); entities unescaped last, so an escaped «&lt;b&gt;» stays text."""
    seg = re.sub(r"<!--.*?-->", " ", seg, flags=re.S)
    seg = re.sub(r"<(script|style)\b[^>]*>.*?</\1\s*>", " ", seg, flags=re.S | re.I)
    seg = re.sub(r"<![^>]*>|<\?.*?\?>", " ", seg, flags=re.S)
    return html.unescape(_TAG.sub(_BOUND, _BLOCK.sub("\n", seg)))


def _plain_len(seg):
    return len(" ".join(_markup_text(seg).split()))


def _drop_navs(seg):
    def one(m):
        inner = m.group(1)
        total = _plain_len(inner)
        links = _plain_len(" ".join(_LINK.findall(inner)))
        return "\n" if total == 0 or links >= NAV_LINKS * total else "\n" + inner + "\n"
    return _NAV.sub(one, seg)


def _body(raw):
    return re.sub(r"<head\b.*?</head\s*>", " ", raw, flags=re.S | re.I)


def _slice(raw, url):
    """`(segment, how)`: the page's single <main> or its publisher's measured content block; `(None, how)` if none."""
    from .consult import host_of
    seg = _between(raw, _MAIN_OPEN, _MAIN_CLOSE)
    if seg is not None:
        return seg, "the page's <main>"
    host = host_of(url or "")
    rule = _CONTAINERS.get(host)
    seg = _between(raw, *rule) if rule else None
    return seg, ("the page's content block (%s)" % host) if seg is not None else "the whole page (no single <main>)"


def page_text(path, url="", whole=False):
    """`(text, how)`: the page's single <main> (or its publisher's measured content block) when it holds the page's
    text, else the whole page - markup out, navigation link lists out; the whole file through `read_any` when it is
    not a web page. The text keeps line breaks at block tags and `_BOUND` at inline ones, for `mask_stamps`."""
    from .readers import _decode_text, read_any
    if not path.lower().endswith((".html", ".htm")):
        return read_any(path), "the whole file"
    with open(path, "rb") as fh:
        raw = _decode_text(fh.read())
    seg, how = (None, "the whole page") if whole else _slice(raw, url)
    if seg is not None:
        page = _body(raw)
        if (_plain_len(seg) < MIN_TEXT_LAYER
                or _plain_len(_LINK.sub(" ", seg)) < SLICE_SHARE * _plain_len(_LINK.sub(" ", page))):
            seg, how = None, "the whole page (%s holds too little of the page's text)" % how[len("the "):]
    if seg is None:
        seg = _body(raw)
    # A <nav> that is a list of links (HTML: «a section with navigation links») is never the law's words: the content
    # block of 8 USC 1154 still differed by its breadcrumb «Previous Browse / Title 8 / § 1154 Next» -> «… / Chapter 12
    # / Subchapter II / Part I / § 1154 Next» (`<nav class="section-nav">`, 2026-11-27 vs 2026-12-06).
    return _markup_text(_drop_navs(seg)), how


def _tokens(text):
    """K088d: the words of a masked text, normalised (typography, whitespace, a broken line-end hyphen) - the strict
    test before UNCHANGED. `fetch.revision_diff` reads sentences as a SET of pieces longer than 10 characters with a
    space, so «Filing fee: $500.» -> «$900.» (its pieces «Filing fee:» and «$500.»), a repeated sentence deleted once,
    and «No fee.» deleted all read UNCHANGED in the K088b build (panel: codex, grokbuild, mcspark13, orspark12cont,
    orglm53flash, ocmimo26flashfree). Its sentences still count and describe a change; the words decide whether there
    is one."""
    from .normalize import normalise
    return (normalise(text) or "").split()


def _token_edits(a, b, limit=3):
    """The first word-level edits between two word lists - for a change `revision_diff`'s sentences do not show."""
    if len(a) + len(b) > 60000:
        return []
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal":
            out.append("«%s» -> «%s»" % (_clip(" ".join(a[i1:i2])) or "(nothing)",
                                                            _clip(" ".join(b[j1:j2])) or "(nothing)"))
            if len(out) >= limit:
                break
    return out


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
        # K088d: identical bytes of a page that holds no text certify nothing - two identical 36-byte «Loading...»
        # stubs read UNCHANGED in the K088b build (panel: mcspark13). A PDF's bytes are the document; a page's are not.
        if new_bytes.lstrip()[:5] != b"%PDF-":
            n = len(read_any(new_path).strip())
            if n < MIN_TEXT_LAYER:
                return {"verdict": "NOT CHECKED",
                        "detail": "identical bytes, but only %d characters can be read from them - a stub, a page its "
                                  "script fills in, or a cut download: there is no text to call current" % n}
        return {"verdict": "UNCHANGED", "detail": "identical bytes"}
    whole_old, whole_new = read_any(old_path), read_any(new_path)
    if len(whole_new.strip()) < MIN_TEXT_LAYER:
        return {"verdict": "NOT CHECKED",
                "detail": "only %d characters could be read from the download - a scan, a cut download or a format "
                          "the readers do not take; nothing compared" % len(whole_new.strip())}
    a, how_a = page_text(old_path, old_url)
    b, how_b = page_text(new_path, new_url or old_url)
    how, laid_out = how_a, how_a != how_b
    if laid_out:
        # Like is compared with like: a page laid out anew (one copy with a slice that holds its text, the other
        # without) is compared whole on both sides - and never taken in on that reading (below).
        a, b = page_text(old_path, old_url, whole=True)[0], page_text(new_path, new_url or old_url, whole=True)[0]
        how = "the whole page (the two copies are laid out differently: %s / %s)" % (how_a, how_b)
    ma, old_stamps = mask_stamps(a)
    mb, new_stamps = mask_stamps(b)
    a, b = a.replace(_BOUND, " "), b.replace(_BOUND, " ")
    stamp = _stamp_change(old_stamps, new_stamps)
    ta, tb = _tokens(ma), _tokens(mb)
    if ta == tb:
        return {"verdict": "UNCHANGED",
                "detail": "same text in %s; only the page around it changed%s" % (how, ("; " + stamp) if stamp else "")}
    d = revision_diff(ma, mb)
    counts = "%d sentence(s) gone, %d new, %d moved in %s" % (len(d["gone"]), len(d["added"]), d["moved"], how)
    edits = _word_edits(d["gone"], d["added"]) or _token_edits(ta, tb)
    if laid_out:
        # K088d: the K088b build read such a pair as NEW EDITION, so `--apply` took in a page cut at 60 % (it lost its
        # </main>, panel: mcspark13) - a redesign and a cut download look alike from here.
        return {"verdict": "REVIEW",
                "detail": "the two copies are laid out differently (%s / %s) and their words differ - a redesign of "
                          "the page or a cut download; read both copies before taking it in; %s%s"
                          % (how_a, how_b, counts, ("; " + "; ".join(edits)) if edits else "")}
    ed_old = edition_date(a, old_url)[0] or edition_date(whole_old, old_url)[0]
    ed_new = edition_date(b, new_url or old_url)[0] or edition_date(whole_new, new_url or old_url)[0]
    if edition_order(ed_new, ed_old) == -1:
        return {"verdict": "STALE COPY",
                "detail": "the publisher's date on the download (%s) is OLDER than the copy on disk (%s) - a stale copy "
                          "(a cache or a mirror), not taken; %s" % (ed_new, ed_old, counts)}
    # K088d: the texts actually compared decide first. On whole pages a large site menu around an unrelated document
    # kept the shared words high enough for NEW EDITION (panel: codex), and `--apply` would have filed it and marked the
    # real law SUPERSEDED. Measured 2026-12-06: none of K026's 18 real new editions is doubted on its slices.
    doubt = (revision_doubt(a, b, os.path.basename(old_path), address)
             or revision_doubt(whole_old, whole_new, os.path.basename(old_path), address))
    if doubt:
        return {"verdict": "REVIEW", "detail": "%s %s - `intake` would refuse it; read both copies" % (doubt, counts)}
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
    # K088d: a rule's raw space is «%20» and a «$» inside it is a literal «%24» (only a final «$» anchors), as the URL
    # side is written below - RFC 9309 2.2.3 fig. 6: «/path/file-with-a-%2A.html» matches «file-with-a-*.html».
    p = _canon(pattern).replace(" ", "%20")
    anchored = p.endswith("$")
    body = (p[:-1] if anchored else p).replace("$", "%24")
    rx = ".*".join(re.escape(part) for part in body.split("*"))
    return re.compile(rx + (r"\Z" if anchored else ""), re.S), len(p)


def _decide(rules, path):
    best = None
    for allow, rx, n in rules:
        if rx.match(path) and (best is None or n > best[0] or (n == best[0] and allow)):
            best = (n, allow)
    return True if best is None else best[1]


class Robots(object):
    """One host's robots.txt as RFC 9309 reads it. `reachable` False: the file could not be read (a 5xx or a 429
    answer, a network or TLS error) - RFC 9309 2.3.1.4: assume complete disallow, so the host is not checked at all.
    `extra`: the rules of a group naming the library this client runs on - they can only restrict (K088d)."""

    def __init__(self, rules=(), delay=None, note="", reachable=True, extra=()):
        self.rules, self.delay, self.note, self.reachable = list(rules), delay, note, reachable
        self.extra = list(extra)

    def allows(self, url):
        """The longest matching rule decides, `Allow` wins a tie, no match allows (RFC 9309 2.2.2)."""
        if not self.reachable:
            return False
        u = urlparse(url)
        path = _canon((u.path or "/") + ("?" + u.query if u.query else ""))
        if path == "/robots.txt":
            return True
        # K088d: a literal «*», «$» or space in the URL is compared percent-encoded, so a rule written «%2A» (the RFC's
        # only way to name a literal «*») matches it; the K088b build allowed «/file-*.html» under «Disallow:
        # /file-%2A.html» (panel: orspark13cont, orglm53flash).
        path = path.replace("*", "%2A").replace("$", "%24").replace(" ", "%20")
        return _decide(self.rules, path) and (_decide(self.extra, path) if self.extra else True)


def parse_robots(text, tokens=UA_TOKENS, library=LIBRARY_TOKENS):
    """RFC 9309: groups start at a run of user-agent lines; every group naming one of `tokens` (case-insensitive) is
    merged, else every `*` group; rules before the first user-agent line belong to no group. A group naming one of
    `library` only adds restrictions (K088d). Crawl-delay, an extension outside the RFC, is honoured as the longest any
    group that could bind this client asks - its own, the library's, `*` (K088d: a `*` group's delay beside an empty
    group of ours was ignored, ocmimo26flashfree)."""
    groups, cur, in_agents = [], None, False
    # K088d: a byte order mark (U+FEFF) glued to the first key - «User-agent» unread - hid every rule of the file (panel:
    # grokbuild); Google's robots.cc skips it.
    for line in (text or "").lstrip("\ufeff").splitlines():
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

    def names(g, which):
        return any(a.split("/")[0].strip() in which for a in g["agents"])

    stars = [g for g in groups if "*" in g["agents"]]
    chosen = [g for g in groups if names(g, tokens)] or stars
    lib = [g for g in groups if names(g, library) and g not in chosen]
    delays = [g["delay"] for g in chosen + lib + stars if g["delay"] is not None]
    return Robots([r for g in chosen for r in g["rules"]], max(delays) if delays else None,
                  extra=[r for g in lib for r in g["rules"]])


def read_robots(base, timeout=30, same_host=False):
    """A host's robots.txt through the product's client and User-Agent (`fetch._UA`) - never `RobotFileParser.read()`.
    `same_host`: a redirect to another host reads as unreachable (K193d)."""
    import requests
    try:
        r = requests.get(base + "/robots.txt", timeout=timeout, allow_redirects=True, headers={"User-Agent": _UA})
    except Exception as exc:                                                         # noqa: BLE001
        return Robots(note="robots.txt could not be read (%s) - RFC 9309: assume every path disallowed"
                           % type(exc).__name__, reachable=False)
    final = urlparse(getattr(r, "url", "") or "").netloc.lower()
    if same_host and final and final != urlparse(base).netloc.lower():
        # K193d (F13): RFC 9309 follows a robots.txt redirect even across hosts, but a bot wall answers with one (the
        # Federal Register's to unblock.federalregister.gov) and its page parsed as robots.txt names no rule - so
        # `check --ecfr`, whose lists are never redirected, reads a move to another host as no robots.txt at all
        # (panel K193b: grokbuild, ocmimo26flashgo, ochy4go, ocspark13go). Stricter than the RFC: never less safe.
        return Robots(note="robots.txt redirected to another host (%s) - read as unreachable: a bot wall answers so"
                           % final, reachable=False)
    code = r.status_code
    if 200 <= code < 300:
        rb = parse_robots((r.content or b"")[:512000].decode("utf-8-sig", "replace"))
        rb.note = "robots.txt read" + (", Crawl-delay %g s" % rb.delay if rb.delay else "")
        return rb
    if code == 429:
        # K088d: «slow down» is not «no rules» (panel: mcspark13, codex). Google: its crawlers treat every 4xx «except
        # 429» as no robots.txt, and on 429 and 5xx «Google stops crawling the site» («How Google interprets the
        # robots.txt specification», read 2026-12-06).
        return Robots(note="robots.txt HTTP 429 - the publisher asks for fewer requests: the host is not checked this "
                           "run; run the refresh again later", reachable=False)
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
        # K193d (F13): no redirect followed - eCFR's bot wall answers a 302 (K193b's docstring said so; the call followed)
        r = requests.get(base + "/api/versioner/v1/titles.json", timeout=timeout, allow_redirects=False,
                         headers={"User-Agent": _UA, "Accept": "application/json"})
        if r.status_code != 200:
            return None, "HTTP %d" % r.status_code
        data = json.loads((r.content or b"").decode("utf-8"))
    except Exception as exc:                                                         # noqa: BLE001
        return None, type(exc).__name__
    # K088d: the list's own «busy» flag. Read live 2026-12-06: `meta = {date, import_in_progress}`, and NO title row
    # carries `processing_in_progress` (0 of 50) - the K088b build's per-title check alone could never fire (panel:
    # mcspark13, codex, orglm53flash). The per-title key is still read, in case eCFR sets it.
    if ((data.get("meta") or {}) if isinstance(data, dict) else {}).get("import_in_progress"):
        return None, "eCFR is importing new data right now (titles.json meta.import_in_progress) - run the refresh " \
                     "again later"
    out = {}
    for t in (data.get("titles") or []) if isinstance(data, dict) else []:
        try:
            out[str(int(t.get("number")))] = t
        except (AttributeError, TypeError, ValueError):
            continue
    return out, ""


def ecfr_target(url, fetched_at, titles):
    """`(url to download, note, problem)`; `problem` = `(verdict, why, today's URL or "")` when nothing is to be
    downloaded. Decided per register entry (K088d: the K088b build read one entry's download date for every entry
    sharing the URL, so an entry downloaded 32 days after the URL's day got another's 1-day treatment - panel: codex,
    mcspark13, orspark13cont, orglm53flash)."""
    m = _ECFR_PIT.match(url or "")
    if not m:
        return url, "", None
    was, title, got = m.group(2), m.group(4), (fetched_at or "")[:10]
    t = (titles or {}).get(title) or {}
    now = str(t.get("up_to_date_as_of") or "")
    today = (m.group(1) + now + m.group(3)) if re.fullmatch(r"\d{4}-\d\d-\d\d", now) and now > was else ""
    try:
        gap = (datetime.date.fromisoformat(got) - datetime.date.fromisoformat(was)).days
    except ValueError:
        # K088d: no download date (or one that does not read) is not «downloaded the same day»: whether the URL's day
        # was chosen on purpose cannot be told - the K088b build moved a 2025 URL with no date to today's text (panel:
        # grokbuild, orspark12cont).
        return None, "", ("NOT CHECKED", "the register records no readable download date for this point-in-time URL "
                                         "(eCFR's text as of %s), so whether that day was chosen on purpose cannot be "
                                         "told - nothing was asked" % was, today)
    if gap > ECFR_DATED_DAYS:
        return None, "", ("DATED", "eCFR's text as of %s, downloaded %s - a dated edition (the law on a chosen day) "
                                   "stays as it is%s" % (was, got, ("; eCFR has title %s current through %s" % (title, now))
                                                         if today else ""), today)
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
    """The origin robots.txt belongs to: scheme, host in lower case (IDNA), the port only when not the default one.
    K088d: the K088b build keyed `EXAMPLE.gov`, `example.gov` and `example.gov:443` as three hosts - three robots.txt
    reads and three clocks for one publisher (panel: codex, orglm53flash)."""
    u = urlparse(url)
    scheme = (u.scheme or "https").lower()
    host = u.hostname or ""
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        pass
    try:
        port = u.port
    except ValueError:
        port = None
    if port and port != {"https": 443, "http": 80}.get(scheme):
        host += ":%d" % port
    return "%s://%s" % (scheme, host)


def _host_name(base):
    """The pace is kept per host NAME: http and https of one publisher share one clock (K088d)."""
    return urlparse(base).hostname or base


def _classify(oc):
    """`(verdict, detail)` for a download `fetch_url` did not save.
    K088d: only 404 / 410 say «gone»; 408 / 425 / 429 / 5xx «not now»; 451 is a refusal; any other answer is named, not
    read as a dead URL (the K088b build called 408, 425 and 451 URL DEAD - panel: codex, orspark13cont)."""
    kind = oc.get("kind")
    if kind == "http":
        st = oc.get("status") or 0
        if st in (401, 403):
            return "REFUSED", "HTTP %d - the publisher refused this client" % st
        if st == 451:
            return "REFUSED", "HTTP 451 - the publisher withholds this page for legal reasons"
        if st in (404, 410):
            return "URL DEAD", "HTTP %d - nothing at this address now" % st
        if st in (408, 425, 429) or st >= 500:
            return "NOT CHECKED", "HTTP %d - the publisher could not answer now; run the refresh again later" % st
        return "NOT CHECKED", "HTTP %d - an answer this refresh does not read as gone or as refused; nothing compared" % st
    if kind == "redirect":
        return "NOT CHECKED", "HTTP %s - a redirect to %s, not followed" % (oc.get("status"), oc.get("location"))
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
            # K088d: a host `krokai fetch` refuses gets no request at all, not even for its robots.txt - the K088b build
            # read robots.txt first and let `fetch_url` refuse after (ocmimo26flashfree).
            kind = trust_of(row["url"], cfg, packs)[0]
            if kind in ("lookalike", "unknown"):
                row.update(verdict="NOT CHECKED",
                           detail="`krokai fetch` refuses this host now (%s) - nothing was requested, not even its "
                                  "robots.txt" % ("a lookalike of an official host" if kind == "lookalike"
                                                  else "a host the matter's citation packs do not name"))
            else:
                by_url.setdefault(row["url"], []).append(row)

    # A job: ("robots",), ("titles",), or ("file", register URL, URL to ask (None: not resolved yet), note, rows, hops).
    queues = {}
    for url in by_url:
        q = queues.setdefault(_host_base(url), deque([("robots",)]))
        if _ECFR_PIT.match(url) and ("titles",) not in q:
            q.append(("titles",))
    for url, group in by_url.items():
        queues[_host_base(url)].append(("file", url, None, "", group, 0))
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
    next_at = {}
    n = 0
    while any(queues.values()):
        base = min((b for b in queues if queues[b]), key=lambda b: next_at.get(_host_name(b), 0.0))
        wait = next_at.get(_host_name(base), 0.0) - clock()
        if wait > 0:
            sleep(wait)
        job = queues[base].popleft()
        rb = robots.get(base)
        asked = False
        if job[0] == "robots":
            rb = robots[base] = read_robots(base, timeout=min(timeout, 30))
            asked = True
            printer("  %-34s %s" % (host_of(base), rb.note))
            if not rb.reachable:
                # RFC 9309 2.3.1.4: no request to this host at all - its files are named, none is waited for.
                for j in queues[base]:
                    if j[0] == "file":
                        for r in j[4]:
                            r.update(verdict="NOT CHECKED", detail=rb.note)
                queues[base].clear()
            elif rb.delay and rb.delay > PACE[1]:
                printer("  %-34s asks %g s between requests: its %d file(s) take about %d minute(s)"
                        % ("", rb.delay, len([j for j in queues[base] if j[0] == "file"]),
                           max(1, round(len(queues[base]) * rb.delay / 60.0))))
        elif job[0] == "titles":
            if rb.allows(base + "/api/versioner/v1/titles.json"):
                titles, titles_why = read_titles(base, timeout=min(timeout, 30))
                asked = True
            else:
                titles_why = "robots.txt does not allow it"
        else:
            _job, url, target, note, group, hops = job
            if target is None:
                by_target = {}
                for r in group:
                    t, nt, problem = ecfr_target(url, r["fetched_at"], titles)
                    if not problem:
                        by_target.setdefault((t, nt), []).append(r)
                        continue
                    why = problem[1]
                    if problem[0] == "NOT CHECKED" and titles is None and "titles list could not be read" in why:
                        why += " (%s)" % titles_why
                    today = problem[2] if len(problem) > 2 else ""
                    r.update(verdict=problem[0], detail=why,
                             hint=('if the matter needs today\'s text: `krokai fetch "%s"`, then `krokai intake '
                                   '--address "%s"`' % (today, r["address"])) if today else "")
                if not by_target:
                    continue
                items = list(by_target.items())
                for (t2, n2), rs in reversed(items[1:]):
                    queues[base].appendleft(("file", url, t2, n2, rs, 0))
                (target, note), group = items[0]
            if not rb.reachable:
                for r in group:
                    r.update(verdict="NOT CHECKED", detail=rb.note)
                continue
            if not rb.allows(target):
                # Measured live 2026-12-06: www.ecfr.gov's robots.txt holds «Disallow: /api/versioner/v1/full/» for
                # every client - the refresh, an automated client, never asks; a download the person asks for is
                # theirs to make (`suggest` names the same URL for eCFR; Google's user-triggered fetchers «generally
                # ignore robots.txt rules» because a user asked).
                for r in group:
                    r.update(verdict="NOT CHECKED",
                             detail=("the host's robots.txt does not allow this path for automated clients - the "
                                     "refresh is one, so nothing was requested" if not hops else
                                     "the publisher redirects this address to %s, a path its robots.txt does not allow "
                                     "for automated clients - nothing more was requested" % target)
                             + ("; %s" % note if note else ""),
                             hint='a download you ask for yourself: `krokai fetch "%s"`, then `krokai intake '
                                  '--address "%s"`' % (target, r["address"]))
                continue
            n += 1
            sub = os.path.join(STAGING, os.path.basename(stage), "%03d" % n)
            oc = {}
            try:
                # K088d: redirects are not followed by `fetch_url` here - the K088b build let `requests` follow them,
                # so a page robots.txt disallows and another host whose robots.txt was never read were asked, unpaced
                # (panel: codex, grokbuild, mcspark13, orspark12cont, orspark13cont, orglm53flash, ocmimo26flashfree).
                fetch_url(target, root, cfg=cfg, packs=packs, timeout=timeout, printer=lambda *_a: None,
                          inbox_dir=sub, outcome=oc, redirects=False)
            except Exception as exc:                                                 # noqa: BLE001
                # K088d: a download that raises names its own file and the run goes on (orglm53flash: an exception here
                # ended the run with a traceback, every row after it unreported).
                oc = {"kind": "request-failed", "error": "%s: %s" % (type(exc).__name__, exc)}
            asked = True
            for r in group:
                r["requested"], r["moved"] = target, note
            if oc.get("kind") == "redirect":
                _redirected(oc, base, rb, url, target, note, group, hops, queues, packs)
            elif oc.get("kind") == "http" and oc.get("status") in (429, 503):
                # K088d: «slow down» stops the host for this run - after a 429 with Retry-After: 3600 the K088b build
                # asked the next chapter 10.5 s later (panel: codex, orspark12cont).
                st = oc.get("status")
                for r in group:
                    r.update(verdict="NOT CHECKED", detail="HTTP %d - the publisher asks for fewer requests; nothing "
                                                           "more was asked of %s in this run - run the refresh again "
                                                           "later" % (st, host_of(base)))
                for b2 in queues:
                    if _host_name(b2) != _host_name(base):
                        continue
                    for j in queues[b2]:
                        if j[0] == "file":
                            for r in j[4]:
                                r.update(verdict="NOT CHECKED",
                                         detail="not asked: %s answered HTTP %d to an earlier file of this run (the "
                                                "publisher asks for fewer requests) - run the refresh again later"
                                                % (host_of(base), st))
                    queues[b2].clear()
            else:
                for r in group:
                    if oc.get("kind") != "saved":
                        r["verdict"], r["detail"] = _classify(oc)
                        if r["verdict"] == "URL DEAD":
                            r["hint"] = _dead_hint(r["address"], url, packs)
                        elif r["verdict"] == "REFUSED":
                            r["hint"] = save_by_hand(target, r["address"])
                        continue
                    try:
                        v = compare(r["path"], oc["path"], url, target, r["address"])
                    except Exception as exc:                                         # noqa: BLE001
                        v = {"verdict": "NOT CHECKED", "detail": "the two copies could not be compared (%s: %s)"
                                                                 % (type(exc).__name__, _clip(str(exc), 120))}
                    r["verdict"], r["detail"] = v["verdict"], (note + "; " if note else "") + v["detail"]
                    r["staged"] = oc["path"]
                _settle_download(oc.get("path"), group, stage)
        if asked:
            next_at[_host_name(base)] = clock() + max(rb.delay or 0.0, rng.uniform(*PACE))

    for r in rows:
        if r["verdict"] is None:
            # K088d: a row the loop never reached is named, never left without a verdict (a None verdict made the
            # report's sort raise - orglm53flash).
            r.update(verdict="NOT CHECKED", detail="not reached in this run")
    rows.sort(key=lambda r: (ORDER.index(r["verdict"]), str(r["address"]).lower()))
    report = _report(root, rows, stage, apply, pending=apply)
    if apply:
        # K088d: the report is on disk BEFORE anything is taken in, so a run that stops part-way still says what it
        # found (grok420: REFRESH.md was written only after `--apply`).
        _apply(root, cfg, packs, rows)
        rows.sort(key=lambda r: (ORDER.index(r["verdict"]), str(r["address"]).lower()))
        report = _report(root, rows, stage, apply)
    _print_rows(root, rows, printer, apply)
    printer("")
    printer("report: %s" % os.path.relpath(report, root))
    return rows, (1 if any(r["verdict"] in NEEDS_A_PERSON for r in rows) else 0)


def _redirected(oc, base, rb, url, target, note, group, hops, queues, packs):
    """K088d: a redirect answer. Followed by the refresh itself - on the same host, to a path robots.txt allows, fewer
    than MAX_HOPS times, at the front of the host's queue so the pace holds for the hop. Anything else is named: a
    redirect to the host's home page is a dead URL (`fetch.soft404_reason`'s rule); one to another host or to a
    disallowed path is the person's to follow, with the command."""
    loc, st = oc.get("location") or "", oc.get("status")
    where = urlparse(loc)
    if where.path in ("", "/") and not where.query and urlparse(target).path not in ("", "/"):
        for r in group:
            r.update(verdict="URL DEAD", detail="HTTP %s - the publisher redirects this address to its home page (%s): "
                                                "the page is not there" % (st, loc),
                     hint=_dead_hint(r["address"], url, packs))
        return
    if _host_base(loc) != base or not rb.allows(loc) or hops + 1 >= MAX_HOPS:
        why = ("another host (%s), whose robots.txt this run did not read" % _host_base(loc)
               if _host_base(loc) != base else "a path its robots.txt does not allow for automated clients"
               if not rb.allows(loc) else "the %d-th redirect in a row" % (hops + 1))
        for r in group:
            r.update(verdict="NOT CHECKED",
                     detail="HTTP %s - the publisher redirects this address to %s: %s - nothing more was requested"
                            % (st, loc, why) + ("; %s" % note if note else ""),
                     hint='if it is the same document: `krokai fetch "%s"`, then `krokai intake --address "%s"`'
                          % (loc, r["address"]))
        return
    queues[base].appendleft(("file", url, loc, note, group, hops + 1))


def _settle_download(path, group, stage=None):
    """One download, several register entries: each that is not UNCHANGED keeps its own copy (each goes through
    `intake` alone; K088d: a comparison that failed kept nothing in the K088b build - its only evidence deleted, codex);
    a download every entry reads UNCHANGED is deleted at once - only inside this run's own staging folder (K088d: the
    folder is named from a download, mcspark13)."""
    if not path:
        return
    keep = [r for r in group if r["verdict"] != "UNCHANGED"]
    if not keep:
        d = os.path.abspath(os.path.dirname(path))
        if stage and os.path.normcase(d).startswith(os.path.normcase(os.path.abspath(stage)) + os.sep):
            shutil.rmtree(d, ignore_errors=True)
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
        # K088d: intake's statuses read one by one. «⚠️ OLDER EDITION» files the download and writes the register, and
        # the K088b build reported it «`intake` did not take it» (panel: grokbuild, orglm53flash, ocmimo26flashfree).
        older = [(s, x) for s, _f, x in res if "OLDER EDITION" in s]
        if took:
            r["verdict"], r["detail"] = "TAKEN IN", r["detail"] + " - taken in: " + took[0][1]
            r["staged"] = ""
        elif older:
            r["verdict"] = "REVIEW"
            r["detail"] += (" - `intake` filed it as an OLDER edition (its date reads older than the copy on disk, "
                            "which stays the current one); read both: " + older[0][1])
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


def _report(root, rows, stage, apply, pending=False):
    os.makedirs(stage, exist_ok=True)
    p = os.path.join(stage, "REFRESH.md")
    c = Counter(r["verdict"] for r in rows)
    lines = ["# Law refresh - %s" % time.strftime("%Y-%m-%d %H:%M"), "",
             "%d law file(s): %s." % (len(rows), ", ".join("%s %d" % (v, c[v]) for v in ORDER if c[v])),
             "%s" % ("`--apply` is taking the new editions in now. If this line is still here, it stopped part-way: "
                     "the register says what was taken in." if pending else
                     "`--apply`: new editions taken in through `intake`, the check recorded on the unchanged files."
                     if apply else "Report only: nothing in the library or the register was changed."), ""]
    for r in rows:
        lines.append("- " + "\n  ".join(_row_lines(root, r, apply)))
    with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    # K264: the same run as data. A run without `--apply` recorded its check nowhere a program reads (only this markdown),
    # so «when was this file last confirmed at its publisher» and «is a newer edition known» had no answer; `krokai dates`
    # reads every run's `refresh.json`. The register is still written only by `--apply`.
    from . import __version__
    from .dates import RUN_RECORD
    rec = {"_doc": "krokai (K264): one `library --refresh` run - when (UTC), and each law file's verdict. Read by "
                   "`krokai dates`; REFRESH.md beside it is the same run for a person.",
           "version": 1, "krokai": __version__, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "apply": bool(apply), "pending": bool(pending),
           "rows": [{"address": r.get("address") or "", "path": _store(root, r.get("path")) or "",
                     "verdict": r.get("verdict") or "", "detail": _clip(r.get("detail") or "", 300)} for r in rows]}
    with io.open(os.path.join(stage, RUN_RECORD), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, indent=2))
    return p
