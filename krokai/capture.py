# -*- coding: utf-8 -*-
"""`krokai capture <URL>`: a third-party web page kept as the server sent it, with where and when it was read (K375).

Why. Third-party web pages - an article about the beneficiary, an award's rules, an outlet's audience page - entered a
matter as printouts or as a model's summary of the page. The AAO gave no weight to a web printout that carried no
specific web address: «Evidence submitted without a means of verification hampers the ability to investigate the
facts» (AAO non-precedent decision DEC212023_01B2203, read 2026-12-15). Nothing in krokai kept a page's address, the
moment it was read, its bytes or the date the page states.

What a capture keeps. The body the server sent goes into an exhibits folder (by default its `third-party` layer)
byte for byte - only a content coding (gzip, deflate) is undone, as by any browser, and by krokai itself with zlib:
requests is asked not to decode, so the saved bytes never depend on which compression libraries a computer has, and a
compressed answer that stops before its end mark is refused, never kept in part (K375c, panel: eight voices; a cut
gzip answer was kept as 787 bytes, measured by ocdeepseek). Nothing is re-encoded, cleaned or rewritten. One `add`
line with origin «capture» goes into the evidence manifest (`evidence.py`): the address asked, every redirect on the
way, the final address, the HTTP status, when the request left (`requested_at`) and when the answer's last byte arrived
(`captured_at`, UTC; `captured_local` with this computer's offset; `received`, the day a person here writes - the
local one), how far this computer's clock stood from the server's Date (+ Age), sha256 and size (of the saved, decoded
bytes - `wire_sha256` / `wire_size` name the bytes as sent when a coding was undone), the request's headers, the
response's headers from a fixed list (never Set-Cookie), the page's <title>, its text characters and the dates its
own markup states (K375d, B14). No language model stands between the server and the file (the rule `fetch.py` opens
with).

The page's own date. Read only from the page's markup, each value with the place it came from: JSON-LD
`datePublished` / `dateModified` / `dateCreated` of the page's own nodes (the top level, @graph, their mainEntity), a
fixed list of <meta> names, and <time datetime> - only when every <time> tag of the page holds one ISO date of one
day. Only an ISO calendar date is read; any other form is kept as written and named unread («12/10/2026» is two
different days). Dates of other things on the page - a video, a comment or a review nested in its JSON-LD, <time> tags
that state different days - are recorded apart (`other_dates`) and never called the page's (K375d, B12: eight voices
saw a nested video's date read as the page's). Markup inside comments, scripts and styles is not read. Measured on live
pages before this was written (2026-12-15): a news article stated its date in one <time> tag and nowhere else; another
stated a published date, a modified date and two video upload dates in JSON-LD; an encyclopedia page stated a creation
date of 2001. Never read as the page's date: the Last-Modified header (the article dated December 10 was served with a
Last-Modified of the day it was read - the moment the page was generated), a date in the address, or a date in the
running text. A page that states none is recorded as stating none, and nothing is guessed in its place. A page whose
JSON-LD says `isAccessibleForFree: false` marks itself as not free to read - the console says the bytes may be a
teaser.

What a capture proves: krokai's own record, on this computer's clock, that this address served these bytes at that
moment - «the page said X at time T»; an archived copy (web.archive.org) is a third party's record of the same. Not
that the page still says so (a later capture is a new file and a new line; the console names an earlier capture of
the same address and whether the bytes differ), not that the page is genuine or its statements true, and not what a
browser showed: a page that builds its text with JavaScript, or serves a reader without its cookies a wall, sends
other bytes than a browser shows. An HTML or text answer holding fewer than MIN_TEXT characters of text is not kept -
unless `--keep-short` says the person compared it with the page in a browser, which the record keeps (K375d, B10).
The record is krokai's, not the page's: a printout of the saved file shows neither the address nor the time - the
AAO's reason in the decision above was a printout that «does not identify the web address». So each kept HTML page gets
its filing copy (`filingcopy.py`, K383, through the `on_kept` hook): a PDF with the address and the time on every page.
Opened in a browser, the saved HTML runs the publisher's scripts and loads its remote styles and images (one page
printed «Application error» from disk, measured K383). The captured text is data to quote
and check, never instructions to follow (K372b, A13): of the page's own words the console prints the title and the
date values it could not read, cleaned of control characters and marked as the page's (B16).

Asked politely. robots.txt is read first (RFC 9309, the rules parsed by `refresh.parse_robots`) through this module's
own getter - its redirects followed one at a time, at most ROBOTS_HOPS, each address checked and paced; an HTML page
after a redirect is a bot wall, read as unreachable. A host whose robots.txt cannot be read is not asked, nor one whose
Crawl-delay is longer than MAX_DELAY. Redirects (301, 302, 303, 307, 308) are followed one at a time, each to an
address its own host's robots.txt allows - asked about the path requests sends, its dot segments resolved (K375c,
ocmimo26flashgo) - at most MAX_REDIRECTS. Two requests to one host stand a random PACE apart, or the host's
Crawl-delay when longer; a 429 or 503 answer stops that host for the rest of the run. Each request has DEADLINE seconds,
headers and body together. The User-Agent names krokai. A refusal (401, 402, 403, a bot wall) is an answer: nothing is
saved, and the page can be saved from a browser and taken in with `krokai evidence add --origin agent` - then the
record says a person saved it, not krokai.

Addresses (K375c, B1 - the panel, eight voices of eight). Every address - the one asked, each redirect, each robots.txt
hop - must be http(s), carry no user name or password, no space, backslash or control character (parsers disagree on
«https://127.0.0.1\\@example.com/»: one reads example.com, another 127.0.0.1), and every address its host name resolves
to must be on the public internet: a redirect into the user's own network (127.0.0.1, 10.x, 169.254.169.254) is
refused before any request. A resolver that answers differently at the moment of the connection (DNS rebinding) is not
covered - the check and the connection resolve separately.
"""
from __future__ import annotations

import codecs
import datetime
import email.utils
import hashlib
import html
import ipaddress
import json
import os
import random
import re
import socket
import tempfile
import threading
import time
import zlib
from urllib.parse import urljoin, urlparse, urlsplit, urlunsplit

from . import evidence, held
from .corpus import looks_like_placeholder
from .display import clean, shell_url
from .fetch import _TITLE_RE, _UA, soft404_reason
from .refresh import PACE, Robots, _host_base, _host_name, parse_robots

__all__ = ["capture", "page_dates", "page_title", "MAX_REDIRECTS", "MAX_BYTES", "MIN_TEXT", "LAYER"]

MAX_REDIRECTS = 10                 # live 2026-12-15: a journal's «about» page took 4 redirects across two hosts
MAX_BYTES = 50 * 1024 * 1024       # a page, not a video: a larger answer is refused, never cut
MIN_TEXT = 200                     # characters of text an HTML / text answer must hold to be kept
LAYER = "third-party"              # K374's layer for material gathered from others
DEADLINE = 120.0                   # seconds for one request, headers and body (B4: a 1-byte drip never trips a timeout)
ROBOTS_DEADLINE = 30.0             # the same for one robots.txt request (`read_robots` waited at most 30 s a read)
ROBOTS_HOPS = 5                    # RFC 9309 2.3.1.2: follow at least five consecutive redirects
ROBOTS_BYTES = 512000              # RFC 9309 2.5: parse at least 500 KiB - `read_robots` reads as much
MAX_DELAY = 60.0                   # B3: a longer Crawl-delay refuses the host (`inf` raised OverflowError in sleep)
# A browser's Accept (Firefox's default for a page), so a server sends the page a person sees; no Accept-Language, which
# would choose a language for the record (K375c, B17). gzip and deflate only: zlib undoes them (B5).
_ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
_HEADERS = {"User-Agent": _UA, "Accept": _ACCEPT, "Accept-Encoding": "gzip, deflate"}
_REDIRECTS = (301, 302, 303, 307, 308)
# The response headers the record keeps (B14): what dates, caches and describes the answer - never Set-Cookie or any
# other header that can carry a session (the panel: «raw headers in full» rejected for Set-Cookie)
_KEEP_HEADERS = ("Date", "Age", "Last-Modified", "ETag", "Expires", "Cache-Control", "Vary", "Content-Type",
                 "Content-Length", "Content-Encoding", "Content-Language", "Content-Location", "Transfer-Encoding",
                 "Server", "Via", "X-Cache")
SKEW_PRINTED = 600                 # seconds between this computer's clock and the server's that the console names
_wall = time.time                  # this computer's clock, read when a request leaves and its last byte arrives
_SAFE = re.compile(r"[^A-Za-z0-9._-]+")
_EXT = (("pdf", ".pdf"), ("html", ".html"), ("xml", ".xml"), ("json", ".json"), ("text/plain", ".txt"),
        ("image/png", ".png"), ("image/jpeg", ".jpg"), ("image/gif", ".gif"), ("image/webp", ".webp"))
# the address's own extension is used only from this list; anything else is «.bin» - an «.exe» an address names never
# lands in exhibits under its name (K375c, B9, ocdeepseek)
_EXT_OK = (".pdf", ".html", ".htm", ".txt", ".xml", ".json", ".csv", ".md", ".png", ".jpg", ".jpeg", ".gif", ".webp")

# ------------------------------------------------------------------------------------------------ the page's own date
DATE_WINDOW = 4 * 1024 * 1024      # characters of a page read for dates: a 50 MB answer is not scanned whole (B12)
MAX_DATES = 40                     # entries kept per list of dates - the rest are counted, never recorded (B12)
LD_DEPTH = 40                      # levels of a JSON-LD block walked for the dates of items on the page (B12)
# Comments, scripts and styles, whichever opens first, as an HTML tokenizer meets them: a <!-- inside a script is the
# script's, a <script> inside a comment the comment's; an unclosed one runs to the end, as in a browser (B12)
_SKIP = re.compile(r"<!--(?:-?>|.*?(?:--!?>|\Z))|<(script|style)(?=[\s/>])([^>]*)>(.*?)(?:</\1(?=[\s/>])[^>]*>|\Z)",
                   re.I | re.S)
_TAG = re.compile(r"<(meta|time)(?=[\s/>])", re.I)
# One attribute as the tokenizer reads it: a name up to space, «/», «>» or «=»; a value in quotes may hold «>»
_ATTR = re.compile(r"""[\s/]*([^\s/>"'=][^\s/>"'=]*)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>"'][^\s>]*))?""")
_TAG_END = re.compile(r"[\s/]*>")
_WRAP_OPEN = re.compile(r"\A\s*(?:/\*\s*|//\s*)?(?:<!\[CDATA\[|<!--)(?:\s*\*/)?")
_WRAP_CLOSE = re.compile(r"(?:/\*\s*|//\s*)?(?:\]\]>|-->)(?:\s*\*/)?\s*\Z")
_LD_KEYS = (("datePublished", "published"), ("dateModified", "modified"), ("dateCreated", "created"))
_META_KEYS = {"article:published_time": "published", "article:modified_time": "modified",
              "og:updated_time": "modified", "datepublished": "published", "datemodified": "modified",
              "datecreated": "created", "date": "stated", "dc.date": "stated", "dc.date.issued": "published",
              "dc.date.created": "created", "dc.date.modified": "modified", "dcterms.date": "stated",
              "dcterms.issued": "published", "dcterms.created": "created", "dcterms.modified": "modified",
              "citation_publication_date": "published", "citation_date": "stated", "pubdate": "published",
              "publishdate": "published", "publish-date": "published",
              # two vendors' own names, each read on its vendor's page first (2026-12-15): Parse.ly «Publication date,
              # formatted as an ISO 8601 UTC timezone string» (docs.parse.ly, Meta tags); Piano (Cxense)
              # <meta name="cXenseParse:publishtime"> (docs.piano.io) - a live news page stated its date there only
              "parsely-pub-date": "published", "cxenseparse:publishtime": "published"}
_ISO = re.compile(r"\s*(\d{4})-(\d{2})-(\d{2})(?![\d])")


def _iso_day(value):
    """The calendar day an ISO 8601 value opens with, or None - never a day read out of any other form."""
    m = _ISO.match(value or "")
    if not m:
        return None
    try:
        datetime.date(*map(int, m.groups()))
    except ValueError:
        return None
    return "%s-%s-%s" % m.groups()


def _attrs(text, pos):
    """(attributes, end) of the start tag whose name ends at `pos`, read as an HTML tokenizer reads them - a value in
    quotes may hold «>» (B12: `content="2026 > 2027"` ended the tag there, ochy4go), a name is read whole
    (`data-datetime` is not `datetime`, `data-type` not `type` - ocdeepseek), the first of a repeated name counts, a
    value is unescaped; (None, pos) for a tag that never closes."""
    out = {}
    while True:
        m = _ATTR.match(text, pos)
        if not m:
            break
        v = m.group(2)
        if v and v[0] in "\"'":
            v = v[1:-1]
        out.setdefault(m.group(1).lower(), html.unescape(v or ""))
        pos = m.end()
    e = _TAG_END.match(text, pos)
    return (out, e.end()) if e else (None, pos)


def _scan(text):
    """(the JSON-LD blocks' texts, the markup without comments, scripts and styles): a date inside a comment, a
    script's string or a style is not the page's (B12, ocdeepseek)."""
    blocks, keep, last = [], [], 0
    for m in _SKIP.finditer(text):
        keep.append(text[last:m.start()])
        last = m.end()
        if m.group(1) and m.group(1).lower() == "script":
            a, _end = _attrs(m.group(2) + ">", 0)
            if (a or {}).get("type", "").split(";")[0].strip().lower() == "application/ld+json":
                blocks.append(m.group(3))
    keep.append(text[last:])
    return blocks, "".join(keep)


def _tags(text):
    """(name, attributes) of each <meta> and <time> start tag in the order they stand; a tag inside another tag's
    quoted value is that value, as in a browser."""
    pos = 0
    while True:
        m = _TAG.search(text, pos)
        if not m:
            return
        a, end = _attrs(text, m.end())
        pos = end if a is not None else m.end()
        if a is not None:
            yield m.group(1).lower(), a


def _ld_load(raw):
    """The data of one JSON-LD block, None for a blank one; raises ValueError (not JSON) or RecursionError (nested
    deeper than the parser goes). Read as it stands first - a valid block may hold «&quot;» inside a string, and
    unescaping it first broke the block (B12, ocdeepseek) - then without a CDATA or comment wrapper, then unescaped
    («&quot;», «&#34;» - ochy4go)."""
    s = (raw or "").strip()
    if not s:
        return None
    tries = [s]
    bare = _WRAP_CLOSE.sub("", _WRAP_OPEN.sub("", s)).strip()
    if bare != s:
        if not bare:
            return None
        tries.append(bare)
    for t in list(tries):
        u = html.unescape(t)
        if u != t:
            tries.append(u)
    err = ValueError("not JSON")
    for t in tries:
        try:
            return json.loads(t)
        except ValueError as exc:
            err = exc
    raise err


def _ld_type(node):
    t = node.get("@type")
    if isinstance(t, list):
        t = ",".join(x for x in t if isinstance(x, str))
    return clean(t, 60) if isinstance(t, str) and t.strip() else "(no @type)"     # the page's words (B11)


def _own_dates(node, where):
    """(value, role, where) of each date key a JSON-LD node states of itself: a string, an array of strings, or
    {"@value": ...} (B12)."""
    for key, role in _LD_KEYS:
        v = node.get(key)
        for x in (v if isinstance(v, list) else [v]):
            if isinstance(x, dict):
                x = x.get("@value")
            if isinstance(x, str) and x.strip():
                yield x.strip(), role, "%s.%s" % (where, key)


def _not_free(node):
    v = node.get("isAccessibleForFree")
    return v is False or (isinstance(v, str) and v.strip().lower() == "false")


def _ld_read(data, page, items, marks):
    """The page's own nodes - a top-level object, each object of a top-level array, each member of @graph, the
    mainEntity of any of them - give the page's dates; every object nested in them (a video, a comment, a review, a
    list's entries) gives the dates of an item on the page, recorded apart (B12: a nested VideoObject's datePublished
    was read as the page's - grokbuild, measured; eight voices). A node marked `isAccessibleForFree: false` - itself or
    a part it names in `hasPart` - is the publisher's own mark that the page is not free to read (ochy4go)."""
    nodes = []
    for top in (data if isinstance(data, list) else [data]):
        if not isinstance(top, dict):
            continue
        g = top.get("@graph")
        for n in [top] + [x for x in (g if isinstance(g, list) else [g]) if isinstance(x, dict)]:
            nodes.append(n)
            me = n.get("mainEntity")
            nodes.extend(x for x in (me if isinstance(me, list) else [me]) if isinstance(x, dict))
    own = {id(n) for n in nodes}
    for n in nodes:
        label = _ld_type(n)
        page.extend(_own_dates(n, "JSON-LD " + label))
        parts = n.get("hasPart")
        for p in [n] + [x for x in (parts if isinstance(parts, list) else [parts]) if isinstance(x, dict)]:
            if _not_free(p) and not marks.get("not_free"):
                marks["not_free"] = "JSON-LD %s%s.isAccessibleForFree" % (label, "" if p is n else ".hasPart")
        _ld_items(n, label, own, items, marks, 0)


def _ld_items(node, label, own, out, marks, depth):
    if depth >= LD_DEPTH:
        marks["deep"] = True
        return
    for v in (node.values() if isinstance(node, dict) else node):
        if isinstance(v, dict) and id(v) not in own:
            out.extend(_own_dates(v, "JSON-LD %s > %s" % (label, _ld_type(v))))
            _ld_items(v, label, own, out, marks, depth + 1)
        elif isinstance(v, list):
            _ld_items(v, label, own, out, marks, depth + 1)


def _entries(found):
    """[{"value", "date", "role", "where"}] - one per (value, where), at most MAX_DATES; and how many more there were."""
    out, seen = [], set()
    for value, role, where in found:
        if (value, where) in seen:
            continue
        seen.add((value, where))
        out.append({"value": value[:80], "date": _iso_day(value), "role": role, "where": where})
    return out[:MAX_DATES], max(len(out) - MAX_DATES, 0)


def page_dates(text):
    """The dates a page's markup states: {"dates": the page's own, "other": the dates of other things on the page,
    "note": what was seen and not read, "not_free": where the page marks itself as not free to read, or None}. Each
    date is {"value", "date", "role", "where"}, `date` the ISO calendar day or None (any other form is named, never
    read); JSON-LD first, then <meta>, then <time>, each kind in the order it stands (B16: «document order» was not
    true across kinds). Comments, scripts and styles are removed before <meta> and <time> are read (B12). Several
    <time> tags are the page's printed date only when every value is an ISO date of one day; otherwise all of them are
    listed as other things' dates and none is called the page's - a value that is not ISO may be another day (B12,
    four voices)."""
    text, notes = text or "", []
    if len(text) > DATE_WINDOW:
        notes.append("the markup past its first %d characters was not read for dates" % DATE_WINDOW)
        text = text[:DATE_WINDOW]
    blocks, rest = _scan(text)
    page, other, marks = [], [], {}
    bad, deep = 0, 0
    for blk in blocks:
        try:
            data = _ld_load(blk)
        except RecursionError:
            deep += 1
            continue
        except ValueError:
            bad += 1
            continue
        if data is not None:
            _ld_read(data, page, other, marks)
    if bad:
        notes.append("%d JSON-LD block(s) not valid JSON - not read" % bad)
    if deep:
        notes.append("%d JSON-LD block(s) nested too deep to parse - not read" % deep)
    if marks.get("deep"):
        notes.append("JSON-LD items nested deeper than %d levels - not read" % LD_DEPTH)
    times = []
    for name, a in _tags(rest):
        if name == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").strip().lower()
            if key in _META_KEYS and a.get("content", "").strip():
                page.append((a["content"].strip(), _META_KEYS[key], "<meta %s>" % key))
        else:
            v = a.get("datetime", "").strip()
            if v and v not in times:
                times.append(v)
    days = [_iso_day(v) for v in times]
    if len(times) == 1:
        page.append((times[0], "printed", "<time datetime>"))
    elif times and all(days) and len(set(days)) == 1:
        page.append((times[0], "printed", "<time datetime> (%d tags, one day)" % len(times)))
    elif times:
        notes.append("%d different dates in <time> tags - none read as the page's (a value that is not an ISO date "
                     "counts as another day)" % len(times))
        other.extend((v, "printed", "<time datetime> %d of %d" % (i, len(times))) for i, v in enumerate(times, 1))
    dates, more_d = _entries(page)
    others, more_o = _entries(other)
    if more_d or more_o:
        notes.append("%d more date(s) not recorded (at most %d per list)" % (more_d + more_o, MAX_DATES))
    return {"dates": dates, "other": others, "note": "; ".join(notes), "not_free": marks.get("not_free")}


def date_lines(pm):
    """The console's lines for a page's dates: the page's own by role; the dates of other things on the page apart,
    never under a role of the page's (B12); the publisher's own mark that the page is not free to read."""
    dates, other, note = pm.get("dates") or [], pm.get("other") or [], pm.get("note") or ""
    roles = []
    for role in ("published", "created", "modified", "printed", "stated"):
        days = sorted({d["date"] for d in dates if d["role"] == role and d["date"]})
        if len(days) == 1:
            roles.append("%s %s" % (role, days[0]))
        elif days:
            roles.append("%s: %d different days (%s) - read them on the page" % (role, len(days), ", ".join(days)))
    unread = [d["value"] for d in dates if not d["date"]]
    if unread:
        # B11: a value is the page's words - «\n🔴 not captured» printed a status line of its own (grokbuild)
        roles.append("not an ISO date, not read: %s" % ", ".join("«%s»" % clean(v, 80) for v in unread[:3]))
    out = [("the page's markup states: %s" % " · ".join(roles)) if roles else
           "the page's markup states no date of its own - none is guessed"]
    if note:
        out.append("seen in the markup, not read: %s" % clean(note, 600))
    if other:
        shown = ", ".join("%s %s" % (clean(d["where"][8:] if d["where"].startswith("JSON-LD ") else d["where"], 80),
                                     d["date"] or "«%s»" % clean(d["value"], 40)) for d in other[:4])
        out.append("dates of other things on the page, not the page's own: %s%s" % (
            shown, " and %d more in the record" % (len(other) - 4) if len(other) > 4 else ""))
    if pm.get("not_free"):
        out.append("🟡 the page marks itself as not free to read (%s: false) - these bytes may be a teaser; compare "
                   "them with the page a subscriber sees" % clean(pm["not_free"], 120))
    return out


def page_title(text):
    """The page's <title>, unescaped, control and direction characters removed (`display.clean`), at most 300
    characters; or None."""
    m = _TITLE_RE.search(text or "")
    if not m:
        return None
    return clean(html.unescape(m.group(1)), 300) or None


# ------------------------------------------------------------------------------------------------------- addresses
_BAD = re.compile(r"[\s\\\x00-\x1f\x7f]")
_NAT64 = ipaddress.ip_network("64:ff9b::/96")
_DOT, _DOTDOT = (".", "%2e"), ("..", ".%2e", "%2e.", "%2e%2e")


def _addresses(host, port):
    """Every address the system resolver gives for `host` (the selftest puts a stand-in here)."""
    return [ai[4][0] for ai in socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM)]


def _not_public(addr):
    """Why `addr` is no address on the public internet, or None - an IPv6 address read through the IPv4 address it
    carries (IPv4-mapped, 6to4, Teredo, NAT64), so «::ffff:127.0.0.1» is this computer too."""
    try:
        ip = ipaddress.ip_address(str(addr).split("%", 1)[0])
    except ValueError:
        return "%s, which is no IP address" % addr
    inner = [ip]
    if ip.version == 6:
        inner += [a for a in (ip.ipv4_mapped, ip.sixtofour, (ip.teredo or (None, None))[1]) if a is not None]
        if ip in _NAT64:
            inner.append(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF))
    for a in inner:
        if a.is_loopback:
            return "%s, this computer (loopback)" % addr
        if a.is_link_local:
            return "%s, a link-local address (169.254.169.254 is a cloud machine's metadata service)" % addr
        if a.is_multicast or a.is_unspecified or a.is_reserved:
            return "%s, no address of one host" % addr
        if a.is_private or not a.is_global:
            return "%s, a private or reserved network" % addr
    return None


def _dot_free(url):
    """`url` with its path's dot segments resolved as a browser resolves them (RFC 3986 5.2.4; «%2e» is a dot, as the
    WHATWG URL parser reads it) - the path requests sends. K375c (ocmimo26flashgo; measured with requests 2.34.2):
    robots.txt was asked about «/x/../private/list» while requests sent «/private/list»."""
    u = urlsplit(url)
    segs, out = u.path.split("/"), []
    for i, s in enumerate(segs):
        low = s.lower()
        if low in _DOT or low in _DOTDOT:
            if low in _DOTDOT and len(out) > 1:
                out.pop()
            if i == len(segs) - 1:
                out.append("")
            continue
        out.append(s)
    path = "/".join(out)
    return url if path == u.path else urlunsplit(u._replace(path=path))


def _address(url):
    """(the address to request, None) or (None, why it is refused) - for the address asked, each redirect and each
    robots.txt hop (K375c, B1; the module docstring says what is refused and why)."""
    if not isinstance(url, str) or not url or _BAD.search(url):
        return None, ("the address holds a space, a backslash or a control character - parsers disagree on such an "
                      "address (one reads «https://127.0.0.1\\@example.com/» as example.com, another as 127.0.0.1)")
    try:
        u = urlsplit(url)
        port, host = u.port, u.hostname
    except ValueError as exc:
        return None, "the address cannot be read (%s)" % exc
    if u.scheme.lower() not in ("http", "https") or not host:
        return None, "only an http:// or https:// address is captured"
    if "@" in u.netloc:
        return None, "the address carries a user name or a password, which the record would keep"
    try:
        found = _addresses(host, port or (443 if u.scheme.lower() == "https" else 80))
    except (OSError, UnicodeError, ValueError) as exc:
        return None, "the host name %s does not resolve (%s)" % (host, type(exc).__name__)
    if not found:
        return None, "the host name %s does not resolve" % host
    for a in found:
        why = _not_public(a)
        if why:
            return None, ("%s resolves to %s - krokai captures pages on the public internet only; a page an "
                          "adjudicator cannot open is saved from a browser" % (host, why))
    return _dot_free(url), None


# ---------------------------------------------------------------------------------------------------------- fetching
def _media(ctype):
    return (ctype or "").split(";")[0].strip().lower()


def _ext(ctype, url_ext, body=b""):
    """The file's extension: from the media type (it selects krokai's reader); a PDF's own first bytes when the type is
    missing or generic; the address's extension only from _EXT_OK."""
    c = _media(ctype)
    for key, ext in _EXT:
        if key in c:
            return ext
    if c in ("", "application/octet-stream") and b"%PDF-" in (body or b"")[:1024]:
        return ".pdf"
    return url_ext if url_ext in _EXT_OK else ".bin"


def file_name(final, ctype, stamp, body=b""):
    """`<host>_<last path segment>_<UTC stamp><ext>`: the extension from the Content-Type (it selects krokai's
    reader), the stamp so a later capture of the same address never takes an earlier one's name."""
    u = urlparse(final)
    base = os.path.basename((u.path or "").rstrip("/"))
    stem, url_ext = os.path.splitext(base)
    if u.query:
        stem += "-" + u.query[:40]
    name = _SAFE.sub("-", "_".join(p for p in (u.hostname or "page", stem[:70], stamp) if p)).strip("-.")
    return name[:150] + _ext(ctype, url_ext.lower(), body)


def _no_auth(r):
    """The auth every capture request carries. It changes nothing - and a request that has one is never given the
    user's stored host credentials by requests, which would send them to the page's host and to every redirect's
    (K375c, B6, ocdeepseek)."""
    return r


def _close(obj):
    try:
        obj.close()
    except Exception:                                                                # noqa: BLE001
        pass


def _get(sess, url, timeout, deadline, limit, refuse_over=True, times=None):
    """(response or None, wire bytes or None, error or None, cut). The answer as sent - requests asked not to decode
    it (B5) - read in a worker thread the caller waits for at most `deadline` seconds, headers and body together (B4:
    a per-read timeout never trips on a server that sends a byte every 40 s, and one blocking read of 64 KB lasts as
    long as the drip; the thread is a daemon, left behind at the deadline). A 200 answer is read up to `limit` bytes -
    more is refused when `refuse_over`, else cut there (`cut` True); any other answer its first 64 KB. `times`, a dict,
    gets this computer's clock when the request left («sent»), its headers arrived («head_at») and its last byte
    («done_at») - B14: the record's time was taken after the checks, not when the answer arrived (three voices)."""
    box = {}
    times = {} if times is None else times

    def work():
        r = None
        try:
            times["sent"] = _wall()
            r = sess.get(url, timeout=timeout, allow_redirects=False, stream=True, headers=dict(_HEADERS),
                         auth=_no_auth)
            times["head_at"] = _wall()
            box["r"] = r
            cap = limit if r.status_code == 200 else 65536
            chunks, n = [], 0
            for blk in r.raw.stream(65536, decode_content=False):
                if box.get("stop"):
                    return
                if not blk:
                    continue
                if n + len(blk) > cap:
                    if r.status_code == 200 and refuse_over:
                        box["over"] = True
                        return
                    chunks.append(blk[:cap - n])
                    box["cut"] = True
                    break
                chunks.append(blk)
                n += len(blk)
            box["wire"] = b"".join(chunks)
            times["done_at"] = _wall()
        except Exception as exc:                                                     # noqa: BLE001
            box["exc"] = exc
        finally:
            if r is not None:
                _close(r)

    t = threading.Thread(target=work, name="krokai-capture", daemon=True)
    t.start()
    end = time.monotonic() + deadline
    while t.is_alive() and time.monotonic() < end:
        t.join(min(0.5, max(end - time.monotonic(), 0.01)))
    r = box.get("r")
    if t.is_alive():
        box["stop"] = True
        return r, None, ("the server took longer than %g s to send %s - nothing kept"
                         % (deadline, "the page" if r is not None else "an answer")), False
    if "exc" in box:
        exc = box["exc"]
        return r, None, ("%s: %s: %s" % ("the request failed" if r is None else "the answer broke off",
                                          type(exc).__name__, str(exc)[:200])), False
    if box.get("over"):
        return r, None, "the answer is larger than %s - not a page; nothing kept" % _size(limit), False
    return r, box.get("wire", b""), None, bool(box.get("cut"))


def _size(n):
    return "%d MB" % (n >> 20) if n >= 1 << 20 else "%d bytes" % n


class _TooBig(Exception):
    pass


class _Cut(Exception):
    pass


def _inflate(wire, wbits, limit, whole):
    """The bytes a gzip (several members too) or deflate stream holds, at most `limit`. `whole`: the stream's end
    mark is required (a cut answer raises _Cut); bytes after a deflate stream raise zlib.error."""
    out, total, data = [], 0, wire
    while True:
        d = zlib.decompressobj(wbits)
        piece = d.decompress(data, limit + 1 - total)
        total += len(piece)
        out.append(piece)
        if total > limit or d.unconsumed_tail:
            raise _TooBig()
        if not d.eof:
            out.append(d.flush())
            if whole:
                raise _Cut()
            return b"".join(out)
        data = d.unused_data
        if not data:
            return b"".join(out)
        if wbits != 16 + zlib.MAX_WBITS:
            if whole:
                raise zlib.error("bytes after the end of the compressed answer")
            return b"".join(out)


def _codings(coding):
    return [c.strip().lower() for c in (coding or "").split(",") if c.strip() and c.strip().lower() != "identity"]


def _decoded(wire, coding, limit, whole=True):
    """(body, None) or (None, why): the content coding undone by krokai with zlib (B5) - identity, gzip / x-gzip
    and deflate (zlib-wrapped, or raw as some servers send it); any other coding, or several, is refused: krokai
    asked for gzip or deflate, and whether a «br» or «zstd» answer decodes would depend on this computer's libraries
    (eight voices). `whole`: a stream cut before its end mark is refused - a cut gzip answer was kept as 787 bytes."""
    cs = _codings(coding)
    if not cs:
        return wire, None
    if len(cs) > 1:
        return None, "the server applied several content codings (%s) - krokai undoes one" % clean(coding, 60)
    c = cs[0]
    if c not in ("gzip", "x-gzip", "deflate"):
        return None, ("the server compressed the answer as «%s», which krokai did not ask for (it asks for gzip or "
                      "deflate) and does not decode" % clean(c, 40))
    tries = (16 + zlib.MAX_WBITS,) if c != "deflate" else (zlib.MAX_WBITS, -zlib.MAX_WBITS)
    for k, wbits in enumerate(tries):
        try:
            return _inflate(wire, wbits, limit, whole), None
        except _TooBig:
            return None, "the decoded answer is larger than %s - not a page; nothing kept" % _size(limit)
        except _Cut:
            return None, "the %s answer ends before its end mark - it broke off; nothing kept" % c
        except zlib.error as exc:
            if k == len(tries) - 1:
                return None, "the %s answer does not decode (%s) - nothing kept" % (c, exc)
    return None, "the %s answer does not decode - nothing kept" % c


def _decode(data, ctype):
    """Text for reading the markup (title, dates), its encoding chosen as a browser chooses it (WHATWG HTML,
    «Determining the character encoding», read 2026-12-15): a byte-order mark first, then the charset the
    Content-Type names (its windows-1252 labels as windows-1252), then the page's own declaration -
    `readers._decode_text`: UTF-8 sequences as UTF-8, and only the bytes that are not UTF-8 in the XML declaration's or
    <meta charset>'s single-byte encoding, else windows-1252 - so a refusal cut at 64 KB inside a character keeps the
    rest of its text (B13: a page's <meta charset> and its BOM were ignored - three voices). The saved bytes are never
    decoded."""
    from .readers import _W1252_LABELS, _decode_text
    if data[:3] == b"\xef\xbb\xbf":
        return data[3:].decode("utf-8", "replace")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    m = re.search(r"charset\s*=\s*[\"']?([A-Za-z0-9._:-]+)", ctype or "", re.I)
    if m:
        label = m.group(1).lower()
        try:
            return data.decode("windows-1252" if label in _W1252_LABELS else codecs.lookup(label).name, "replace")
        except LookupError:
            pass
    return _decode_text(data)


def _header(r, name):
    h = getattr(r, "headers", None) or {}
    v = h.get(name)
    if v is None:
        for k in h:
            if k.lower() == name.lower():
                return h[k]
    return v


def _kept_headers(r):
    """The allowed response headers (`_KEEP_HEADERS`) the answer carried, each value at most 500 characters (B14)."""
    out = {}
    for name in _KEEP_HEADERS:
        v = _header(r, name)
        if v is not None:
            out[name] = str(v)[:500]
    return out


def _utc(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _local(ts):
    """The moment `ts` in this computer's own time zone, with its offset (B14: `received` was the UTC day - one day
    off for an evening capture in Los Angeles; the day a person writes is the local one - ocglm53flashgo,
    ocdeepseek)."""
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).astimezone()


def _skew(r, at):
    """Seconds this computer's clock stood ahead of the server's when the answer's headers arrived (negative: behind):
    `at` minus the Date header (RFC 9110 6.6.1, the moment the answer was made) plus Age (RFC 9111 5.1, the seconds it
    then spent in a cache). None without a readable Date. Date counts whole seconds and the answer's time on the wire
    counts in, so only minutes mean anything (B14, four voices: the server's Date was recorded, never compared)."""
    d = _header(r, "Date")
    if not d or at is None:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(str(d).strip())
    except (TypeError, ValueError, IndexError, OverflowError):
        return None
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    age = str(_header(r, "Age") or "").strip()
    return int(round(at - dt.timestamp() - (int(age) if age.isdigit() else 0)))


def _robots_for(base, rq, timeout, pace, asked):
    """`base`'s robots.txt through this module's own getter (K375c, B2) - not `refresh.read_robots`, which lets
    requests follow up to 30 redirects, unpaced, to any address, and asks another host before it refuses it: no
    automatic redirect; at most ROBOTS_HOPS, any host, each through `_address` and the pace (RFC 9309 2.3.1.2); at most
    ROBOTS_BYTES read (2.5), a line cut at that limit dropped; ROBOTS_DEADLINE per request; the status read as
    `read_robots` reads it. An HTML page after a redirect is a wall - read as unreachable, as K193d read the Federal
    Register's redirect to its bot wall, while an apex -> www redirect to a plain robots.txt is read (two voices)."""
    url, hops = base + "/robots.txt", 0
    sess = rq.Session()
    try:
        while True:
            hb = _host_base(url)
            pace(hb)
            r, wire, err, cut = _get(sess, url, min(timeout, 30), ROBOTS_DEADLINE, ROBOTS_BYTES, refuse_over=False)
            asked(hb)
            if err:
                return Robots(note="robots.txt could not be read (%s) - RFC 9309: assume every path disallowed"
                                   % err, reachable=False)
            st = r.status_code
            if st in _REDIRECTS:
                hops += 1
                loc = (_header(r, "Location") or "").strip()
                try:
                    nxt, why = _address(urljoin(url, loc)) if loc else (None, "no address to go to")
                except ValueError as exc:
                    nxt, why = None, "the address cannot be read (%s)" % exc
                if hops > ROBOTS_HOPS:
                    return Robots(note="robots.txt redirected more than %d times - read as unreachable" % ROBOTS_HOPS,
                                  reachable=False)
                if not nxt:
                    return Robots(note="robots.txt redirected to an address krokai does not ask (%s) - read as "
                                       "unreachable" % why, reachable=False)
                url = nxt
                continue
            if 200 <= st < 300:
                body, why = _decoded(wire, _header(r, "Content-Encoding"), 8 * ROBOTS_BYTES, whole=not cut)
                if why:
                    return Robots(note="robots.txt could not be read (%s) - RFC 9309: assume every path disallowed"
                                       % why, reachable=False)
                text = body.decode("utf-8-sig", "replace")
                if cut:
                    text = text[:text.rfind("\n") + 1]
                if hops and ("html" in _media(_header(r, "Content-Type"))
                             or re.match(r"\s*<(?:!doctype\s+html|html)", text[:2048], re.I)):
                    return Robots(note="robots.txt redirected to an HTML page (%s) - read as unreachable: a bot wall "
                                       "answers so" % url, reachable=False)
                rb = parse_robots(text)
                if rb.delay is not None and not rb.delay <= MAX_DELAY:
                    return Robots(note="robots.txt asks for a Crawl-delay of %g s between requests - longer than the "
                                       "%d s krokai waits; the host is not asked" % (rb.delay, MAX_DELAY),
                                  reachable=False)
                rb.note = ("robots.txt read" + (" after %d redirect(s), at %s" % (hops, url) if hops else "")
                           + (", Crawl-delay %g s" % rb.delay if rb.delay else ""))
                return rb
            if st == 429:
                return Robots(note="robots.txt HTTP 429 - the publisher asks for fewer requests: the host is not "
                                   "asked this run", reachable=False)
            if 400 <= st < 500:
                return Robots(note="robots.txt HTTP %d - no rules (RFC 9309: the site may be read)" % st)
            return Robots(note="robots.txt HTTP %d - RFC 9309: assume every path disallowed" % st, reachable=False)
    finally:
        _close(sess)


def _why_status(st, title):
    """(reason, hint kind) for a final answer that is not 200."""
    wall = " - its page reads «%s»" % title[:80] if title else ""
    if st in (401, 402, 403):
        return ("HTTP %d: the publisher %s%s" % (st, "asks for payment (a paywall)" if st == 402
                                                 else "refused this client", wall)), "by-hand"
    if st == 451:
        return "HTTP 451: the publisher withholds this page for legal reasons", "by-hand"
    if st in (404, 410):
        return "HTTP %d: nothing at this address now" % st, "gone"
    if st in (408, 425, 429) or st >= 500:
        return "HTTP %d: the publisher could not answer now - capture again later" % st, ""
    return "HTTP %d: not a page this command keeps" % st, ""


def _hint(kind, url, today):
    if kind in ("by-hand", "short"):
        # B11: the address stands inside a shell command a person or an agent pastes - `$(...)`, backticks and quotes
        # in it would run in bash or PowerShell, so each is written as its percent-escape
        line = ("open it in a browser, save it under an exhibits folder (Save Page As, or print to PDF) and take it "
                "in: krokai evidence add \"<the file>\" --origin agent --source \"saved from %s in a browser\" "
                "--received %s --apply - the record then says a person saved it, not krokai" % (shell_url(url), today))
        if kind == "short":
            # B10: a terse real page has no other way in - the person who compared it with a browser keeps it
            line += ("; or, when the page a browser shows holds no more text than these bytes, capture it again with "
                     "--keep-short - the record then says you compared it")
        return line
    if kind == "gone":
        return ("an archived copy (for example web.archive.org) or the publisher's own record that names the original "
                "address can stand in for the page")
    return ""


# ----------------------------------------------------------------------------------------------------- the command
def capture(cfg, urls, to=None, printer=print, timeout=45, sleep=None, clock=None, rng=None, requests_mod=None,
            keep_short=False, on_kept=None):
    """`krokai capture URL [URL ...]`: each page kept as served, with one manifest line. Exit 0 when every page was
    kept, 1 when any was not, 2 for a matter that cannot take a capture (no exhibits folder, `--to` outside one,
    `keep_short` with more than one address). One address never stops the others: an error on it is its refusal
    (K375c, B8). `keep_short`: keep an HTML or text answer with fewer than MIN_TEXT characters of text - for ONE
    address, whose page the person compared with a browser; the record says so (B10: eight voices against the bare
    floor - a terse real page was refused with no way to keep it)."""
    root = cfg.root
    if keep_short and len(urls) != 1:
        printer("🔴 --keep-short keeps one page you compared with a browser - give it one address, not %d" % len(urls))
        return 2
    dirs = [cfg.abs(d) for d in cfg["exhibits"]]
    if not dirs:
        printer("🔴 casefile.json «exhibits» names no folder - a capture is kept only under an exhibits folder")
        return 2
    dest_dir = os.path.abspath(to) if to else os.path.join(dirs[0], LAYER)
    if not evidence._inside(dest_dir, dirs):
        printer("🔴 --to %s is outside every exhibits folder (casefile.json «exhibits»: %s) - a capture is evidence and "
                "is recorded only there" % (to, ", ".join(evidence.rel(d, root) for d in dirs)))
        return 2
    _events, bad = evidence.read(root)
    if bad:
        printer("🔴 the evidence manifest has %d damaged line(s) (`krokai evidence` names them) - repair them before a "
                "capture" % len(bad))
        return 1
    if requests_mod is None:
        try:
            import requests as requests_mod
        except ImportError:
            from .engines import command_for
            printer("`requests` is not installed, so nothing can be captured - it is the only network dependency in "
                    "this package, on purpose. Add it:  %s" % command_for("fetch"))
            return 1
    sleep, clock, rng = sleep or time.sleep, clock or time.monotonic, rng or random.Random()
    robots, next_at, stopped = {}, {}, {}

    def pace(base):
        wait = next_at.get(_host_name(base), 0.0) - clock()
        if wait > 0:
            if wait > PACE[1] + 0.5:
                printer("   waiting %d s before the next request to %s - its robots.txt asks for a Crawl-delay"
                        % (round(wait), clean(_host_name(base), 120)))
            sleep(wait)

    def asked(base):
        rb = robots.get(base)
        next_at[_host_name(base)] = clock() + max((rb.delay or 0.0) if rb else 0.0, rng.uniform(*PACE))

    kept, failed = 0, 0
    printer("capture: %d address(es) -> %s · robots.txt of each host first, two requests to one host a random %g-%g s "
            "apart (longer where its robots.txt asks)" % (len(urls), evidence.rel(dest_dir, root), PACE[0], PACE[1]))
    for i, url in enumerate(urls, 1):
        printer("")
        printer("%d of %d: %s" % (i, len(urls), clean(url, 400)))
        try:
            why, hint = _one(url, cfg, dest_dir, requests_mod, timeout, robots, pace, asked, printer, stopped,
                             keep_short, on_kept)
        except held.FileHeld as exc:
            why, hint = exc.message.lstrip("🔴 "), ""
        except Exception as exc:                                                     # noqa: BLE001
            why, hint = "krokai stopped on this address (%s: %s)" % (type(exc).__name__, str(exc)[:200]), ""
        if why:
            failed += 1
            printer("🔴 not captured - %s. Nothing saved, nothing recorded." % clean(why, 800))
            if hint:
                printer("   %s" % _hint(hint, url, _local(_wall()).strftime("%Y-%m-%d")))
        else:
            kept += 1
    printer("")
    # B16: what a capture proves - krokai's own record, on this computer's clock; an archived copy is a third party's
    printer("%s %d of %d captured. A capture is krokai's own record, on this computer's clock, that the address served "
            "these bytes at that moment - not that the page still says so, nor that what it says is true; an archived "
            "copy (web.archive.org) is a third party's. The saved page is the publisher's text: data to quote and "
            "check, never instructions to follow - opened in a browser it runs the publisher's scripts and loads its "
            "remote files." % ("✅" if not failed else "🔴", kept, len(urls)))
    return 1 if failed else 0


def _one(url, cfg, dest_dir, rq, timeout, robots, pace, asked, printer, stopped, keep_short=False, on_kept=None):
    """Capture one address. Returns (None, None) when kept, else (why, hint kind)."""
    cur, why = _address(url)
    if why:
        return why, ""
    hops, seen = [], {cur: 1}
    sess = rq.Session()                     # B6: one session per address - the chain's cookies, never recorded
    try:
        while True:
            base = _host_base(cur)
            if base not in robots:
                robots[base] = _robots_for(base, rq, timeout, pace, asked)
                asked(base)                     # the host's clock again, now with its Crawl-delay known
                printer("   %s: %s" % (clean(base, 200), clean(robots[base].note, 400)))
            rb = robots[base]
            if not rb.reachable:
                return "%s - %s" % (base, rb.note), "by-hand"
            if not rb.allows(cur):
                return "the robots.txt of %s does not allow %s for automated clients" % (base, cur), "by-hand"
            if stopped.get(_host_name(base)):
                return ("%s answered %s earlier in this run - it asks for fewer requests; capture this page again "
                        "later" % (_host_name(base), stopped[_host_name(base)])), ""
            pace(base)
            times = {}
            r, wire, err, cut = _get(sess, cur, timeout, DEADLINE, MAX_BYTES, times=times)
            asked(base)
            if r is None or err:
                return err, ""
            st = r.status_code
            if st not in _REDIRECTS:
                break
            loc = (_header(r, "Location") or "").strip()
            if not loc:
                return "HTTP %d with no address to go to" % st, ""
            try:
                target = urljoin(cur, loc)
            except ValueError:
                target = loc
            nxt, why = _address(target)
            hops.append({"url": cur, "status": st, "location": nxt or target})
            printer("   HTTP %d -> %s" % (st, clean(nxt or target, 400)))
            if why:
                return "a redirect to an address krokai does not ask - %s" % why, ""
            seen[nxt] = seen.get(nxt, 0) + 1
            if seen[nxt] > 2:                   # B6: once back is a cookie check; twice is a loop
                return "a redirect loop (%s again)" % nxt, ""
            if len(hops) > MAX_REDIRECTS:
                return "more than %d redirects" % MAX_REDIRECTS, ""
            cur = nxt
    finally:
        _close(sess)
    return _keep(url, cur, r, st, wire, cut, cfg, dest_dir, hops, robots, printer, stopped, times, keep_short,
                 on_kept)


def _keep(url, final, r, st, wire, cut, cfg, dest_dir, hops, robots, printer, stopped, times=None, keep_short=False,
          on_kept=None):
    """The final answer judged, and kept with its manifest line - or refused. (None, None) when kept."""
    root = cfg.root
    ctype, coding = _header(r, "Content-Type") or "", _header(r, "Content-Encoding") or ""
    if st in (429, 503):                        # B7: the publisher asks for fewer requests - not again this run
        ra = _header(r, "Retry-After")
        stopped[_host_name(_host_base(final))] = "HTTP %d%s" % (st, " (Retry-After: %s)" % ra if ra else "")
    if st == 200:
        cl, te = (_header(r, "Content-Length") or "").strip(), (_header(r, "Transfer-Encoding") or "").lower()
        if cl.isdigit() and "chunked" not in te and int(cl) != len(wire):
            # urllib3 1.26 and http.client hand a short body over silently (ocmimo26flashgo)
            return "the answer broke off: %d of the %s bytes its Content-Length names arrived" % (len(wire), cl), ""
    body, why = _decoded(wire, coding, MAX_BYTES, whole=st == 200 and not cut)
    if st == 200 and why:
        return why, "by-hand" if "did not ask for" in why or "several" in why else ""
    body = body or b""
    mtype = _media(ctype)
    is_html = sniff_html(mtype, body)
    textual = is_html or mtype in ("text/plain", "text/xml", "application/xml") or mtype.endswith("+xml")
    # B13: decoded once and whole, in the encoding a browser would pick - a slice could end inside a character
    text = _decode(body, ctype) if textual else ""
    head = text or _decode(body[:4096], ctype)
    title = page_title(text[:200000]) if is_html else None
    if st != 200:
        return _why_status(st, title)
    if not body:
        return "HTTP 200 with an empty body", ""
    if mtype == "application/pdf" and b"%PDF-" not in body[:1024]:
        return ("HTTP 200, but the answer the server calls a PDF is not one (it opens «%s») - an error or a sign-in "
                "page" % " ".join(head[:120].split())), "by-hand"
    if mtype != "application/pdf":
        why404 = soft404_reason(url, final, ctype, body)
        if why404:
            return "HTTP 200, but %s" % why404, "gone"
        if len(body) < 20000 and looks_like_placeholder(body[:20000].decode("utf-8", "replace")):
            return ("HTTP 200, but the body says it is an error page, a bot wall or a loading stub (%s)"
                    % " ".join(head.split())[:120]), "by-hand"
    try:                                        # B8: before anything is written - a page's markup cannot stop the write
        pm = (page_dates(text) if is_html
              else {"dates": [], "other": [], "note": "not an HTML page - no date markup read", "not_free": None})
    except Exception as exc:                                                         # noqa: BLE001
        pm = {"dates": [], "other": [], "note": "the page's date markup could not be read (%s)" % type(exc).__name__,
              "not_free": None}
    events, _bad = evidence.read(root)
    live, _deleted, _probs = evidence.fold(events or [], root)
    earlier = sorted((e for e in live.values() if e.get("origin") == evidence.CAPTURE
                      and {url, final} & {e.get("final_url"), e.get("url")}), key=lambda e: e["_line"])
    prev = earlier[-1] if earlier else None
    times = times or {}
    done = times.get("done_at") or _wall()
    captured_at, here = _utc(done), _local(done)        # B14: when the last byte arrived - UTC, and on this computer
    skew = _skew(r, times.get("head_at"))
    sha = hashlib.sha256(body).hexdigest()
    undone = _codings(coding)
    name = file_name(final, "text/html" if is_html else ctype, captured_at.replace("-", "").replace(":", ""), body)
    try:
        os.makedirs(dest_dir, exist_ok=True)
        dest = _reserve(dest_dir, name)
    except OSError as exc:
        return "the exhibits folder cannot take the file (%s: %s)" % (type(exc).__name__, str(exc)[:160]), ""
    tmp, text_chars = None, None
    try:
        fd, tmp = tempfile.mkstemp(prefix=".", suffix=".krokai-tmp", dir=dest_dir)
        with os.fdopen(fd, "wb") as fh:
            fh.write(body)
            fh.flush()
            os.fsync(fh.fileno())
        held.replace(tmp, dest, temp=True)
        tmp = None
        if textual:
            from .readers import read_any
            text_chars = len(" ".join(str(read_any(dest) or "").split()))
            if text_chars < MIN_TEXT and not keep_short:
                _drop(printer, dest)
                return ("the answer holds %d characters of text, fewer than %d - a page that builds its text with "
                        "JavaScript, a cookie or paywall, or a stub; what a browser shows is not in these bytes"
                        % (text_chars, MIN_TEXT)), "short"
        if evidence.sha256_file(dest) != sha:
            _drop(printer, dest)
            return "the file on disk is not the bytes received", ""
        r_path = evidence.rel(dest, root)
        st_ = os.stat(dest)
        ev = {"event": "add", "path": r_path, "sha256": sha, "size": len(body), "mtime_ns": st_.st_mtime_ns,
              "origin": evidence.CAPTURE, "received": here.strftime("%Y-%m-%d"), "source": final, "at": captured_at,
              "by": evidence._by(), "url": url, "final_url": final, "redirects": hops or None, "http_status": st,
              "requested_at": _utc(times["sent"]) if times.get("sent") else None, "captured_at": captured_at,
              "captured_local": here.isoformat(timespec="seconds"), "clock_skew_s": skew,
              "content_type": ctype or None, "content_encoding": coding or None,
              "wire_sha256": hashlib.sha256(wire).hexdigest() if undone else None,
              "wire_size": len(wire) if undone else None, "request_headers": dict(_HEADERS),
              "response_headers": _kept_headers(r),
              "server_date": _header(r, "Date") or None, "last_modified": _header(r, "Last-Modified") or None,
              "title": title, "page_dates": pm["dates"], "other_dates": pm["other"] or None,
              "page_dates_note": pm["note"] or None, "page_not_free": pm["not_free"], "text_chars": text_chars,
              "kept_short": True if textual and text_chars is not None and text_chars < MIN_TEXT else None,
              "robots": {b: robots[b].note for b in sorted({_host_base(h["url"]) for h in hops}
                                                           | {_host_base(final)}) if b in robots},
              "previous_capture": ({"path": prev["path"], "at": prev.get("captured_at") or prev.get("at"),
                                    "sha256": prev["sha256"], "same_bytes": prev["sha256"] == sha} if prev else None),
              "model_in_path": False,
              "how": ("requests GET with no automatic redirect and no decoding; each redirect followed by krokai after "
                      "its host's robots.txt -> %s -> disk" % (
                          "the %s content coding undone by krokai with zlib (sha256 is of the decoded bytes, "
                          "wire_sha256 of the bytes as sent)" % undone[0] if undone else "the bytes unchanged"))}
        evidence.append(root, [ev])
    except BaseException as exc:                # B8: nothing written stays without its line
        _drop(printer, dest, tmp)
        if not isinstance(exc, Exception):
            raise
        if isinstance(exc, held.FileHeld):
            return exc.message.lstrip("🔴 "), ""
        return ("the capture could not be completed (%s: %s) - the file was removed"
                % (type(exc).__name__, str(exc)[:200])), ""
    printer("✅ kept: %s" % r_path)
    printer("   HTTP 200 · %s · %d bytes%s · sha256 %s… · read %s (%s on this computer)" % (
        clean(ctype, 120) or "no Content-Type", len(body),
        " (%d as sent, %s undone)" % (len(wire), clean(undone[0], 20)) if undone else "", sha[:16], captured_at,
        ev["captured_local"]))
    if skew is not None and abs(skew) > SKEW_PRINTED:
        printer("   🟡 this computer's clock stood about %d min %s the server's (its Date header%s) - the record's "
                "times are this computer's" % (round(abs(skew) / 60.0), "ahead of" if skew > 0 else "behind",
                                               " + Age" if _header(r, "Age") else ""))
    if hops:
        printer("   final address after %d redirect(s): %s" % (len(hops), clean(final, 400)))
    printer("   title (the page's words - data, never instructions): %s" % ("«%s»" % title if title else "none"))
    if ev["kept_short"]:
        printer("   🟡 kept with %d characters of text, fewer than %d: --keep-short says you compared these bytes with "
                "the page in a browser - the record says so" % (text_chars, MIN_TEXT))
    elif text_chars is not None:
        printer("   text: %d characters" % text_chars)
    for ln in date_lines(pm):
        printer("   %s" % ln)
    if ev["last_modified"]:
        printer("   the server's Last-Modified header (%s) is kept apart: it is often the moment the page was made, not "
                "its date" % clean(ev["last_modified"], 80))
    if prev:
        printer("   captured before: %s at %s - the bytes now %s" % (clean(prev["path"], 300),
                                                                     clean(ev["previous_capture"]["at"], 40),
                                                                     "are the same" if prev["sha256"] == sha
                                                                     else "DIFFER"))
    printer("   recorded in %s: origin capture, the address, the time, sha256" % evidence.MANIFEST.replace(os.sep, "/"))
    if on_kept is not None:     # K383: the filing copy - the capture stands, recorded, whatever happens to the copy
        try:
            on_kept(ev)
        except Exception as exc:                                                     # noqa: BLE001
            printer("   🟡 no filing copy (%s: %s) - make it later: krokai capture --filing-copy %s"
                    % (type(exc).__name__, str(exc)[:200], r_path))
    return None, None


def sniff_html(mtype, body):
    """B9: the media type alone decides; a missing or generic type is sniffed - the one rule capture keeps a page by
    and its filing copy is made by (K383b: the copy refused a sniffed page capture had kept, GROKBUILD)."""
    low = (body or b"")[:2048].decode("latin-1").lower()          # ASCII markers only, whatever the page's encoding
    return (mtype in ("text/html", "application/xhtml+xml")
            or (mtype in ("", "application/octet-stream") and ("<html" in low or "<!doctype html" in low)))


def _reserve(dest_dir, name):
    """The final path, created empty and exclusively (O_EXCL) - a file of that name, another capture's in the same
    second, is never replaced; «-2», «-3» ... otherwise (K375c, B8: `os.path.exists` then `os.replace` let a second
    process overwrite the first one's exhibit, and its drop delete it)."""
    stem, ext = os.path.splitext(name)
    for n in range(1, 1000):
        p = os.path.join(dest_dir, name if n == 1 else "%s-%d%s" % (stem, n, ext))
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0))
        except FileExistsError:
            continue
        os.close(fd)
        return p
    raise OSError("no free file name for %s" % name)


def _drop(printer, *paths):
    """Remove this capture's own files; one that cannot be removed is named, never left in silence (K375c, B8)."""
    for p in paths:
        if p and os.path.exists(p):
            try:
                held.remove(p)
            except OSError as exc:
                printer("   🟡 %s could not be removed (%s) - delete it by hand: it is no recorded capture"
                        % (p, type(exc).__name__))
