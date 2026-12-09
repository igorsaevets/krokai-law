# -*- coding: utf-8 -*-
"""Getting the text of the law onto your disk - deterministically, and noticing when it changes.

🔴🔴 THE ONE RULE: NO LANGUAGE MODEL MAY STAND BETWEEN THE SERVER AND THE FILE.
------------------------------------------------------------------------------
This is the rule the whole toolkit rests on, and it is easy to break by accident, because the most
convenient tools break it silently.

An assistant asked to "fetch this regulation" reaches for a web-fetch tool. Read that tool's own
description: it *converts the page to markdown and answers a prompt against it using a small fast
model*. What comes back is therefore **generated text about the page**, not a copy of the page. Save
it into the library and every quotation checked against it is being checked against a model's
paraphrase - while the report says `VERIFIED`. The failure is total and completely silent: the one
artefact this package exists to keep clean is the one that gets contaminated.

The prohibition is wider than one tool. Any route that carries the text through a context window is
the same defect, because from inside there is no way to tell copying from producing. `read_url`,
`scrape`, "summarise this page" - all of them end with the assistant *writing* the text out again.

So the only permitted path is:

    URL --(HTTP)--> bytes --(written unchanged)--> disk --(krokai's own readers)--> text

`requests` writes the response body to disk byte for byte. Extraction happens later, in `readers`,
from the file - the same deterministic code that reads every other source. Nothing in this module
produces a character of text.

🔴 WHY THE INBOX IS NOT THE LIBRARY
-----------------------------------
Downloads land in `.krokai/inbox/`, which is not a sources directory and is not walked by `Corpus`.
Nothing is a primary source because of where it came from; it becomes one when a person accepts it
with `krokai intake`. The sister project measured what the other arrangement costs: the folder WAS
the credential, so anything that reached a sources directory was treated as law, and 66 derived
files quietly became primary sources.

🔴 SILENCE IS NOT A PASS
------------------------
The lookalike test is a DETECTOR, not an allow-list. The sister project printed a green tick
whenever its typosquat detector stayed quiet - so `pastebin.com/raw/...` and `files.random-host.ru`
were written into the library under a "PRIMARY SOURCE" header and then verified against. A host
this tool knows nothing about is `unknown`, it says `unknown` in the file it writes, and it needs an
explicit flag. There are three answers here, not two.

🔴 A REVISION IS AN EVENT, NOT AN UPDATE
----------------------------------------
When the same provision comes back with different bytes, the old file is NOT overwritten. Agencies
re-issue text, and a quotation taken from last year's edition will not be found in this year's -
which this tool reports as `NOT_FOUND`, its fabrication signal. Measured in the sister project on
8 CFR 245, 2024 against 2026: 32 sentences gone, 29 new, and the systematic replacement of "alien"
with "noncitizen" throughout. Every banked quotation of that part would have turned red overnight,
correctly quoted and unverifiable, with nothing to distinguish it from an invention. (K230c, 2026-12-09:
re-measured on govinfo's 2024 and 2025 annual editions with `revision_diff` - 69 sentences gone, 69
new, and "alien" -> "noncitizen" only in § 245.23, the 2024 T-visa rule; not throughout the part.)

So a revision keeps both editions, writes the difference down, and re-checks every quotation in the
bank against the new text - because the answer to "did this break my work" is the only reason
anybody wants to know.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time

from . import held
from .corpus import looks_like_placeholder
from .readers import MIN_TEXT_LAYER

__all__ = ["fetch_url", "intake", "trust_of", "INBOX", "REGISTRY", "sha256_of",
           "superseded_paths", "edition_date", "register_chains", "RegistryError"]

INBOX = os.path.join(".krokai", "inbox")
REGISTRY = os.path.join(".krokai", "law_registry.json")
REVISIONS = os.path.join(".krokai", "revisions")

# What each trust level means for what happens next. `unknown` is a level, not a hole: it is what a
# host nobody has vouched for gets, and it is the reason `--allow-unknown-source` exists.
TRUST = {
    "primary": ("OFFICIAL", "the publisher's own copy"),
    "snapshot": ("OFFICIAL BUT DATED", "an official codification, not necessarily the text in "
                                       "force today - check the effective date"),
    "nonauthoritative": ("SECONDARY", "a reputable mirror; useful, and not the authority"),
    "lookalike": ("REFUSED", "wears an official name or an official label without being on the "
                             "official list"),
    "unknown": ("UNKNOWN", "this tool knows nothing about this host - silence from the lookalike "
                           "test is not a vouch"),
}

_UA = "krokai-law (+https://github.com/igorsaevets/krokai-law) python-requests"
_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def sha256_of(data):
    return hashlib.sha256(data).hexdigest()


def trust_of(url, cfg=None, packs=None):
    """`(level, headline, why)` for a URL, using the same classifier the review layer uses.

    One implementation of "is this host official", shared with `krokai review`. A second copy would
    drift, and this package has measured that twice.
    """
    from .consult import classify_url
    primary = _primary_of(cfg, packs)
    g = {"primary": primary, "snapshot": ["/annual/", "govinfo.gov/content/pkg/cfr-"],
         "nonauthoritative": ["law.cornell.edu", "justia.com", "courtlistener.com", "casetext.com"]}
    kind = classify_url(url, g)
    if kind not in TRUST:
        kind = "unknown"
    head, why = TRUST[kind]
    return kind, head, why


def _primary_of(cfg, packs):
    """The `primary` list `trust_of` classifies with: the packs' official domains (a U.S. pack also
    declares the `gov` zone, K102) + the matter's `grounding.primary` in casefile.json."""
    primary = list(getattr(packs, "official_domains", None) or [])
    if cfg is not None:
        try:
            g = (cfg.get("grounding", {}) or {})
            primary += [str(x) for x in (g.get("primary") or [])]
        except Exception:
            pass
    return primary


def _lookalike_why(url, cfg, packs):
    """K102: a refusal NAMES the test that fired - and offers no setting, on purpose.

    The refusal used to say only «wears an official name or an official label», and it said the same
    to cdc.gov as to a typosquat. A real host is no longer refused (`consult.in_us_gov_zone`); what
    is left wears an official label outside the U.S. government's zones or an agency's name on
    someone else's site - the law list K101 carried one, `uscis-govdhs.us`, cited by a model. A
    refusal that tells its reader (often an assistant finishing a task) which setting would accept
    such a host is the override the detector exists to prevent, so this names the test, never a lever.
    """
    from .consult import host_of, lookalike_tests
    host = host_of(url)
    bits = []
    for test, word in lookalike_tests(host, _primary_of(cfg, packs)):
        if test == "label":
            bits.append("it wears the official label «%s» and does not END in .gov or .mil, the U.S. "
                        "government's own zones (the shape of uscis.gov.ru)" % word)
        else:
            bits.append("it wears «%s», the name of an official body this matter's packs list, on a "
                        "site that is not that body's (the shape of uscis.com)" % word)
    return "%s: %s." % (host, "; ".join(bits) or "it wears an official name or an official label")


def _zone_stop(host, printer):
    """K102: a U.S. .gov / .mil host that no pack of this matter takes as official - name every
    setting that takes it. Safe to name here: only a U.S. government body can hold such a name."""
    from .consult import in_us_gov_zone
    if not in_us_gov_zone(host):
        return False
    printer("🔴 STOPPED. %s is a U.S. government host (a name ending in .gov or .mil - only a U.S. "
            "government body can register one), but no citation pack of this matter takes that "
            "zone as official." % host)
    printer("   The zone: add \"us-federal\" to \"citation_packs\" in casefile.json (the default "
            "pack). This host alone: add \"%s\" to \"grounding\": {\"primary\": [...]} in "
            "casefile.json. This one file, stamped UNKNOWN: --allow-unknown-source."
            % (host[4:] if host.startswith("www.") else host))
    return True


def _name_from(url, ctype):
    """A filename that keeps its EXTENSION, because the extension is what selects the reader.

    🔴 The first version appended the query string after the whole basename, so the canonical eCFR
    URL - `.../title-8.xml?part=245` - became `title-8.xml-part-245`. That ends in nothing
    `read_any` recognises, so the XML tags were never stripped and `&#xA7;` was never unescaped:
    the part sign became `S` in the corpus while every quotation still said `§`. This module's own
    end-to-end test caught it, by producing quotations made of markup.

    The extension is a dispatch key here, not decoration. Query goes in the STEM.
    """
    from urllib.parse import urlsplit
    parts = urlsplit(url)
    base = os.path.basename(parts.path)
    if base:
        stem, ext = os.path.splitext(base)
    else:
        # 🔴 R77 (#348, goog37flash): a trailing-slash URL has no basename, and running the
        # HOSTNAME through splitext minted `.gov` as the extension - probe:
        # `https://www.uscis.gov/laws-and-policy/` -> `www.uscis.gov`. That ends in nothing
        # `read_any` recognises, so the very defect this docstring documents for query strings
        # came back through the front door: tags unstripped, `&#xA7;` unescaped. The host is a
        # STEM; the extension comes from the Content-Type below, same as any extension-less path.
        stem, ext = (parts.netloc or "download"), ""
    if not ext:
        ext = {"application/pdf": ".pdf", "text/html": ".html", "text/plain": ".txt",
               "application/xml": ".xml", "text/xml": ".xml",
               "application/json": ".json"}.get(
                   (ctype or "").split(";")[0].strip().lower(), ".txt")
    if parts.query:
        stem += "-" + _SAFE.sub("-", parts.query)[:60]
    stem = _SAFE.sub("-", stem).strip("-") or "download"
    return (stem[:110] + ext)[:120]


def save_by_hand(where, address):
    """K041: the browser way out, ONE sentence for `suggest`'s Policy Manual note and `fetch`'s refusal. A page saved by
    hand goes into the INBOX, the folder `intake` reads - the advice before K041 said «Save As into your law/ folder and
    run intake», and `intake` then found an empty inbox; it is filed stamped UNKNOWN, as nothing recorded the download."""
    return ("open %s in a browser, save the page (Save As, HTML) into %s and run `krokai intake --address \"%s\"` - "
            "a page saved by hand is filed UNKNOWN: there is no download record"
            % (where, INBOX.replace(os.sep, "/"), address))


def _address_in(url):
    """K041: the Policy Manual citation a chapter's URL names («volume-7-part-b-chapter-8» -> «7 USCIS-PM B.8»), else a
    placeholder for the user to fill in."""
    m = re.search(r"/policy-manual/volume-(\d+)-part-([a-z])-chapter-(\d+)(?![\w-])", url or "", re.I)
    return ("%s USCIS-PM %s.%s" % (m.group(1), m.group(2).upper(), m.group(3))) if m else "<citation>"


def _refused(url, printer):
    """K041: a refusal of THIS client (HTTP 401 / 403, a bot wall) - the browser is the way out, said where it applies
    instead of in advance: uscis.gov answered `fetch` with 403 on 2026-09-01 and with every page on 2026-12-06."""
    printer("   The publisher refused this client - %s. Note the refusal in SITE-ACCESS.md."
            % save_by_hand(url, _address_in(url)))


def fetch_url(url, root, cfg=None, packs=None, allow_unknown=False, timeout=45, printer=print,
              inbox_dir=None, outcome=None, redirects=True, hint=True):
    """Download one URL into the inbox, byte for byte. Returns the meta dict, or None.

    Nothing here interprets, summarises or rewrites the body. The bytes that arrive are the bytes
    written.

    K088b (`library --refresh`): `inbox_dir` - another folder under the matter for the download (the refresh's staging
    folder, never the user's inbox); `outcome` - a dict this fills with WHY nothing was saved (`kind`: refused-host,
    no-requests, request-failed, http + `status`, bot-wall, empty, soft404 + `why`) or `saved` + `path`, so a caller
    can tell a dead URL from a refusal without reading the printed words.

    K088d: `redirects=False` - a redirect answer is not followed; `outcome` gets `redirect` + `status` + `location`
    (absolute). The refresh follows a redirect itself, one hop at a time, each hop asked of robots.txt and paced; a
    person's `krokai fetch` follows them as before.
    """
    def _done(kind, **kw):
        if outcome is not None:
            outcome.update(kind=kind, **kw)
        return None

    # 🔴 THE REFUSAL COMES FIRST, BEFORE ANY DEPENDENCY CHECK.
    #
    # The first version imported `requests` at the top of this function and returned early when it
    # was missing. CI caught it on every runner - none of them has `requests` - and the failure is
    # not merely a test artefact: it meant that on a machine without the optional library, asking to
    # download from a typosquat produced "install requests" instead of "REFUSED, this host wears an
    # official name it is not entitled to". A safety decision that depends on whether an optional
    # dependency happens to be installed is not a safety decision. Classify, refuse, and only then
    # worry about whether the download is even possible.
    kind, head, why = trust_of(url, cfg, packs)
    printer("source: %-18s %s" % (head, why))
    if kind == "lookalike":
        printer("🔴 REFUSED before any request was made. %s" % _lookalike_why(url, cfg, packs))
        printer("   There is no flag for this one. A typosquat serving plausible text is the "
                "single worst thing that can enter a law library: it verifies.")
        return _done("refused-host", why="a lookalike host")
    if kind == "unknown" and not allow_unknown:
        from .consult import host_of
        if _zone_stop(host_of(url), printer):
            return _done("refused-host", why="a .gov host no citation pack takes")
        printer("🔴 STOPPED. This tool knows nothing about this host - which is NOT the same as it "
                "being fine.")
        printer("   The lookalike test staying quiet is a detector not firing, never a vouch. A "
                "sister project printed a green tick on exactly this and wrote a paste-site URL "
                "into its law library under a PRIMARY SOURCE header.")
        printer("   If you have looked at it and you are sure: --allow-unknown-source. The file "
                "will be stamped UNKNOWN either way.")
        return _done("refused-host", why="a host this tool knows nothing about")

    try:
        import requests
    except ImportError:
        # K089: the command is built for THIS Python and install layout - a bare `pip install requests` named the pip
        # first on PATH, the wrong environment for a pipx / uv tool install (`engines.install_command`).
        from .engines import command_for
        printer("`requests` is not installed, so nothing can be downloaded - it is the only network dependency in "
                "this package, on purpose. Add it:  %s" % command_for("fetch"))
        return _done("no-requests")

    try:
        r = requests.get(url, timeout=timeout, allow_redirects=redirects,
                         headers={"User-Agent": _UA})
    except Exception as exc:
        printer("🔴 the request failed: %s: %s" % (type(exc).__name__, exc))
        return _done("request-failed", error="%s: %s" % (type(exc).__name__, exc))

    if not redirects and 300 <= r.status_code < 400:
        where = (r.headers or {}).get("Location") or ""
        if where:
            from urllib.parse import urljoin
            where = urljoin(url, where)
            printer("🔴 HTTP %d - the publisher redirects to %s; not followed here" % (r.status_code, where))
            return _done("redirect", status=r.status_code, location=where)

    final = r.url
    if final != url:
        # 🔴 Classify the destination as well as the request. A redirect is a change of publisher,
        # and checking only the URL you typed means the check is done on a host that never served
        # you anything. Named independently by two reviewers of the sister project's fetcher.
        fkind, fhead, fwhy = trust_of(final, cfg, packs)
        printer("redirected -> %s" % final)
        printer("destination: %-13s %s" % (fhead, fwhy))
        if fkind == "lookalike":
            printer("🔴 REFUSED: the redirect lands on a lookalike host. Nothing was saved. %s"
                    % _lookalike_why(final, cfg, packs))
            return _done("refused-host", why="the redirect lands on a lookalike host")
        if fkind == "unknown" and not allow_unknown:
            from .consult import host_of
            if _zone_stop(host_of(final), printer):
                printer("   (the redirect landed there; nothing was saved)")
                return _done("refused-host", why="the redirect lands on a .gov host no citation pack takes")
            printer("🔴 STOPPED: the redirect lands on a host this tool knows nothing about.")
            return _done("refused-host", why="the redirect lands on a host this tool knows nothing about")
        kind, head, why = fkind, fhead, fwhy

    if r.status_code != 200:
        printer("🔴 HTTP %d - nothing saved." % r.status_code)
        if r.status_code in (401, 403):
            _refused(final or url, printer)
        return _done("http", status=r.status_code)

    data = r.content
    ctype = r.headers.get("Content-Type", "")

    # 🔴 A 200 IS NOT A DOCUMENT. Servers answer 200 with an error page, a bot wall or a loading
    # stub, and that body saved into the library counts the topic as covered while the chapter is
    # missing - the stub failure this package documents elsewhere, arriving through the front door.
    if not (ctype or "").lower().startswith("application/pdf"):
        # 🔴 R77 (#343, grokbuild/lunapro): probe the WHOLE region the size guard covers, not its
        # first fifth. Only bodies under 20 000 bytes can be refused here, so decoding 4 000 of
        # them meant a wall whose tell-tale sat past 4 000 - modern interstitials front-load
        # kilobytes of script - passed the gate it was written for. One bound, one probe.
        probe = data[:20000].decode("utf-8", "replace")
        if looks_like_placeholder(probe) and len(data) < 20000:
            printer("🔴 HTTP 200, but the body says it is an error page, a bot wall or a loading "
                    "stub. Nothing saved.")
            printer("   %s" % " ".join(probe.split())[:160])
            _refused(final or url, printer)
            return _done("bot-wall")
    if not data:
        printer("🔴 empty body - nothing saved.")
        return _done("empty")
    why404 = soft404_reason(url, final, ctype, data)                    # K016
    if why404:
        printer("🔴 HTTP 200, but %s. Nothing saved." % why404)
        return _done("soft404", why=why404)

    inbox = os.path.join(root, inbox_dir or INBOX)
    os.makedirs(inbox, exist_ok=True)
    name = _name_from(final, ctype)
    dest = os.path.join(inbox, name)
    n = 1
    while os.path.exists(dest):
        stem, ext = os.path.splitext(name)
        dest = os.path.join(inbox, "%s-%d%s" % (stem, n, ext))
        n += 1
    with open(dest, "wb") as fh:
        fh.write(data)

    meta = {
        "url": url,
        "final_url": final,
        "sha256": sha256_of(data),
        "bytes": len(data),
        "content_type": ctype,
        "http_status": r.status_code,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "trust": kind,
        "trust_label": head,
        # 🔴 Recorded in the file, not merely promised in a docstring. If this is ever false, every
        # verdict downstream of the file is worthless, so it is written where a human and a script
        # can both read it back.
        "model_in_path": False,
        "how": "requests.get -> bytes -> disk, unchanged",
    }
    io.open(dest + ".meta.json", "w", encoding="utf-8", newline="\n").write(
        json.dumps(meta, ensure_ascii=False, indent=2))
    printer("saved %d bytes -> %s" % (len(data), os.path.relpath(dest, root)))
    printer("sha256 %s" % meta["sha256"])
    if hint:
        # K232: `fetch-precedent` passes hint=False - it files the verified decision itself a few lines later, and
        # this line told its user to `intake` a file that was no longer in the inbox.
        printer("")
        printer("It is in the INBOX, which is not a sources directory and is not searched. Look at it, "
                "then:  krokai intake --address \"<citation>\"")
    if outcome is not None:
        outcome.update(kind="saved", path=dest)
    return meta


# =================================================================================================
#  Intake: from the inbox into the library, with revisions
# =================================================================================================
# 🔴 K107 - THE REGISTER IS READ STRICTLY, AND ITS PATHS BELONG TO THE MATTER, NOT TO THE MACHINE.
# The register is the only record of which law files are OLDER editions: `superseded_paths` turns it
# into the set that grades a quotation of repealed text SUPERSEDED_EDITION instead of VERIFIED. It read
# as empty in two silent ways, both measured on the real intake path (private records K105, K107):
#   * ANY exception -> `{}`. A git merge-conflict marker, or a UTF-8 BOM (Windows PowerShell 5.1 writes
#     one with every Unicode encoding), and the old edition read VERIFIED; the next ordinary `intake`
#     then rewrote the register from nothing - one entry, revision 1, no chain - and its re-fetch
#     replaced the first edition's file, so the damage was permanent. Nothing was printed at any step.
#   * Absolute paths. Moving the matter folder, or copying it, left every recorded path pointing at
#     the old place: nothing matched, and the old edition read VERIFIED in the moved folder and in the
#     copy alike.
# Now: no file -> `{}` (a matter that never took anything in); a file that cannot be used ->
# `RegistryError`, which no `except Exception` swallows and `cli.main` turns into exit 2; a BOM is read
# past (RFC 8259 §8.1 lets a parser ignore one, and the text behind it is intact); paths are written
# relative to the matter root, and an absolute path an older krokai wrote is found again under this
# root by its longest tail that exists here.
_CONFLICT_RX = re.compile(r"^(?:<{7}|={7}|>{7}|[|]{7})(?: |$)", re.M)


class RegistryError(SystemExit):
    """The law register exists and cannot be used. A SystemExit on purpose - this codebase's fatal
    user message (E-1011): an `except Exception` on the way cannot turn it into an empty register."""

    def __init__(self, path, why, conflict=False):
        self.path, self.why = path, why
        fix = ("resolve it like any merge conflict: keep the entries of BOTH sides (each top-level key "
               "is one provision) and delete the marker lines" if conflict else
               "restore it from version control or a backup, or repair the JSON by hand")
        super().__init__(
            "🔴 the law register cannot be read: %s\n"
            "   %s.\n"
            "   It is the only record of which law files are OLDER editions. Read as empty, a quotation "
            "of a repealed edition would come back VERIFIED, and the next `krokai intake` would start "
            "the history from nothing - so krokai stops here: nothing was checked, nothing was "
            "changed.\n"
            "   To go on, %s. Do not delete the file: without it every older edition reads as current "
            "law." % (path, why, fix))


def _inside(root, p):
    r = os.path.normcase(os.path.abspath(root)).rstrip(os.sep)
    q = os.path.normcase(os.path.abspath(p))
    return q == r or q.startswith(r + os.sep)


def _same_file(a, b):
    return bool(a) and bool(b) and (os.path.normcase(os.path.abspath(a))
                                    == os.path.normcase(os.path.abspath(b)))


def _resolve(root, p):
    """A path as the register stores it -> that file's absolute path in THIS matter."""
    if not isinstance(p, str) or not p:
        return p
    q = p.replace(chr(92), "/")                 # chr(92) is the backslash: a path either system wrote
    if not (os.path.isabs(p) or q.startswith("/") or re.match(r"[A-Za-z]:/", q)):
        return os.path.normpath(os.path.join(root, q))          # relative: written since K107
    if os.path.isabs(p) and _inside(root, p):
        return os.path.normpath(p)                              # absolute, and this matter's own
    parts = [s for s in q.split("/") if s]
    for k in range(len(parts) - 1, 0, -1):                      # the longest tail that exists here
        cand = os.path.normpath(os.path.join(root, *parts[-k:]))
        if os.path.exists(cand):
            return cand
    return p                                                    # outside this matter, or gone


def _store(root, p):
    """This matter's absolute path -> the form the register keeps: relative to the matter root, with
    "/", so the matter reads its history wherever it is moved or copied. A file outside the matter (a
    library shared by several matters) keeps its absolute path."""
    if not isinstance(p, str) or not p or not os.path.isabs(p) or not _inside(root, p):
        return p
    return os.path.relpath(p, root).replace(os.sep, "/")


def _map_paths(e, fn):
    """`fn` applied to every file path an entry holds: path, supersedes, superseded_paths, and the keys
    of editions."""
    e = dict(e)
    for k in ("path", "supersedes"):
        if isinstance(e.get(k), str):
            e[k] = fn(e[k])
    if isinstance(e.get("superseded_paths"), list):
        e["superseded_paths"] = [fn(p) if isinstance(p, str) else p for p in e["superseded_paths"]]
    if isinstance(e.get("editions"), dict):
        e["editions"] = {fn(k): v for k, v in e["editions"].items()}
    return e


def _shape_problem(reg):
    """Why a parsed register cannot be used, or None. Each test is a field a reader walks: a string
    where a list belongs would be walked letter by letter, and the chain lost without a word."""
    if not isinstance(reg, dict):
        return "it is JSON, but a %s - not an object with one entry per provision" % type(reg).__name__
    for kid, e in reg.items():
        if not isinstance(e, dict):
            return "the entry %s is a %s, not an object" % (json.dumps(kid), type(e).__name__)
        for k in ("path", "supersedes"):
            if e.get(k) is not None and not isinstance(e[k], str):
                return "the entry %s: «%s» is not a file path" % (json.dumps(kid), k)
        sp = e.get("superseded_paths")
        if sp is not None and not (isinstance(sp, list)
                                   and all(x is None or isinstance(x, str) for x in sp)):
            return "the entry %s: «superseded_paths» is not a list of file paths" % json.dumps(kid)
        if e.get("editions") is not None and not isinstance(e["editions"], dict):
            return "the entry %s: «editions» is not an object" % json.dumps(kid)
    return None


def _registry(root):
    """The register, every path resolved for THIS matter; `{}` when the matter has none yet. Raises
    `RegistryError` when the file is there and cannot be used (K107, above)."""
    p = os.path.join(root, REGISTRY)
    try:
        with open(p, "rb") as fh:
            raw = fh.read()
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise RegistryError(p, "it cannot be opened (%s)" % exc)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise RegistryError(p, "it is not UTF-8 text (byte %d) - something saved it in another "
                               "encoding" % exc.start)
    m = _CONFLICT_RX.search(text)
    if m:
        raise RegistryError(p, "it holds git merge-conflict markers (line %d)"
                            % (text.count("\n", 0, m.start()) + 1), conflict=True)
    try:
        reg = json.loads(text)
    except ValueError as exc:
        raise RegistryError(p, "it is not valid JSON (%s)" % exc)
    why = _shape_problem(reg)
    if why:
        raise RegistryError(p, why)
    return {kid: _map_paths(e, lambda q: _resolve(root, q)) for kid, e in reg.items()}


def _write_registry(root, reg):
    """Atomic. 🔴 `open(path, "w")` truncates BEFORE anything is written, so an interruption - or an
    exception while building the new content - leaves an empty register where the record of every
    downloaded source used to be. Found in the sister project's index writer by a reviewer.
    K107: every path is written relative to the matter root (`_store`); a register an older krokai
    wrote with absolute paths is rewritten that way on its first write."""
    p = os.path.join(root, REGISTRY)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    out = {kid: _map_paths(e, lambda q: _store(root, q)) for kid, e in reg.items()}
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    held.replace(tmp, p, temp=True)       # K107c: a register another program holds for a moment is waited for


def _register_files(reg):
    """Every file path a register entry names: current, superseded, and each edition's."""
    out = set()
    for e in reg.values():
        for p in [e.get("path"), e.get("supersedes")] + list(e.get("superseded_paths") or []) \
                + list((e.get("editions") or {}).keys()):
            if isinstance(p, str) and p:
                out.add(os.path.normcase(os.path.abspath(p)))
    return out


def index_chains(root, index, reg=None):
    """🔴 K113 (the K103 panel, measured by four voices; K107's «Left»): the register is the only record
    `superseded_paths` read, and a matter copied, zipped or synced without its `.krokai/` folder - or a
    register emptied to `{}`, or one krokai 0.26.0 rewrote from nothing (an entry with no chain) - reads
    as a fresh matter: every older edition VERIFIED, while `law/INDEX.md` beside them still marks each
    one «🔴 SUPERSEDED · … current edition: `…`». Those marks are krokai's own second record of the
    chain (`_mark_chains` writes them from the register), and they live in the library folder.

    Returns `(citation, current file, [older files])` for the index rows whose older file is on disk and
    is a file the register does NOT name at all - the register decides every file it knows, so a valid
    register is never overridden by a stale mark. File names resolve in the index's own folder."""
    from .library import superseded_rows
    if reg is None:
        reg = _registry(root)
    known = _register_files(reg)
    folder = os.path.dirname(os.path.abspath(index)) if index else ""
    by_cur = {}
    for cite, old, cur in superseded_rows(index):
        p = os.path.normpath(os.path.join(folder, old))
        if not os.path.isfile(p) or os.path.normcase(os.path.abspath(p)) in known:
            continue
        c = os.path.normpath(os.path.join(folder, cur)) if cur else ""
        by_cur.setdefault((cite, c), []).append(p)
    return [(cite, c, olds) for (cite, c), olds in sorted(by_cur.items())]


def superseded_paths(root, index=None):
    """Every file the register knows to have been replaced by a newer edition - and, with `index` (the
    library index's path), every older edition the index marks SUPERSEDED that the register does not
    name (K113, `index_chains`).

    🔴 Both editions stay on disk and both stay indexed, because a quotation taken from the
    older one WAS a correct quotation of the law in force at the time. What must change is the
    verdict, not the availability - and without this set the tool graded superseded law
    VERIFIED, which is the defect an outside reviewer found in the release that introduced
    revisions at all.
    """
    out = set()
    reg = _registry(root)
    path_to_entry = {e.get("path"): e for e in reg.values() if e.get("path")}
    for entry in reg.values():
        # 🔴 R76 (orgemini37flash, confirmed by probe P8): the registry keeps ONE entry per
        # kid, overwritten on every revision - so `path_to_entry` only ever holds the newest
        # edition, the `supersedes` walk below dies at depth one, and from the THIRD edition
        # on the first edition silently left this set and verified green again. New intake
        # entries now carry the whole chain in `superseded_paths`; the walk stays for
        # registries written before R76.
        for p in entry.get("superseded_paths") or []:
            out.add(p)
        p = entry.get("supersedes")
        # `p not in out` handles both cycles and already-walked chains in O(1).
        while p and p not in out:
            out.add(p)
            prev = path_to_entry.get(p)
            p = prev.get("supersedes") if prev else None
    if index:
        for _cite, _cur, olds in index_chains(root, index, reg):
            out.update(olds)
    return out


def register_chains(root):
    """K028: every provision the register knows in more than one edition, as
    `(kid, address, current_path, [older paths, newest first], entry)`."""
    out = []
    for kid, e in sorted(_registry(root).items()):
        if not isinstance(e, dict) or not e.get("path"):
            continue
        chain = [p for p in (e.get("superseded_paths") or []) if p]
        if not chain and e.get("supersedes"):
            chain = [e["supersedes"]]               # a register written before R76
        if chain:
            out.append((kid, e.get("address") or kid, e["path"], chain, e))
    return out


# 🔴 K028 - THE EDITION'S OWN DATE, ONLY WHERE THE PUBLISHER PRINTS ONE THAT CAN BE READ.
# The index's «Edition / as of» column used to hold the FETCH date. Measured on the AOS matter's own
# register: its two editions of 8 CFR 245 were fetched ten seconds apart on one day - point-in-time
# 2024-01-01 and 2026-08-01 - so the column would have printed the same day for both, and a
# «the law on the filing date» check (K044) cannot use a fetch date at all. Read the date only from
# shapes measured on the 318-file AOS law corpus (`private` K028 census) or seen on the live site:
#   * the eCFR versioner URL `/full/YYYY-MM-DD/` - the point in time IS the request;
#   * a govinfo package URL `USCODE-YYYY-` / `CFR-YYYY-` - the annual edition;
#   * «Current as of <date>» (USCIS Policy Manual): 65 files, never two different dates in one;
#   * «United States Code, YYYY Edition» (govinfo): 17 files, never two different years;
#   * «current through Public Law N-M (<date>)» (uscode.house.gov banner, live 2026-11-24);
#   * «up to date as of <date>» (eCFR browser pages - seen in search snippets, not in a saved file).
# 🔴 NOT read, because the census found them inside the law's own text: a bare «as of <date>» (100
# files, 36 with two or more different dates), «effective <date>» (76 / 32), «Last updated» (19 / 11)
# and «revised as of» - its one hit was an eCFR part citing «the 8 CFR edition revised as of January
# 1, 1987». A phrase that yields two different dates in one file records nothing: no date is better
# than a wrong one, because a wrong date makes the old law look current.
_MONTH = {m: i for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august", "september",
     "october", "november", "december"), 1)}
_DATE = (r"(?:(?:January|February|March|April|May|June|July|August|September|October|November|"
         r"December)\s+\d{1,2},\s+\d{4}|\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d\d-\d\d)")
_EDITION_URL = (
    (re.compile(r"ecfr\.gov/api/versioner/v1/[a-z]+/(\d{4}-\d\d-\d\d)/", re.I), "eCFR point-in-time URL"),
    (re.compile(r"govinfo\.gov/content/pkg/(?:USCODE|CFR)-(\d{4})-", re.I), "govinfo package year"),
)
_EDITION_TEXT = (
    (re.compile(r"Current as of\s*:?\s*(" + _DATE + ")", re.I), "«Current as of»"),
    (re.compile(r"United States Code,\s+(\d{4})\s+Edition", re.I), "«United States Code, YYYY Edition»"),
    (re.compile(r"current through Public Law\s+\d+[-–]\d+\s*\((" + _DATE + r")\)", re.I),
     "«current through Public Law»"),
    (re.compile(r"up to date as of\s+(" + _DATE + ")", re.I), "«up to date as of»"),
)


def _iso(s):
    s = " ".join((s or "").split())
    if re.fullmatch(r"\d{4}(-\d\d-\d\d)?", s):
        return s
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return "%s-%02d-%02d" % (m.group(3), int(m.group(1)), int(m.group(2)))
    m = re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2}),\s+(\d{4})", s)
    if m and m.group(1).lower() in _MONTH:
        return "%s-%02d-%02d" % (m.group(3), _MONTH[m.group(1).lower()], int(m.group(2)))
    return ""


def edition_date(text, url=""):
    """`(date, how)`: the date the PUBLISHER prints for this text - `YYYY-MM-DD`, or `YYYY` for an
    annual edition - and the shape it was read from; `("", why)` when there is none or it is
    ambiguous. Never a fetch date. See the K028 note above for what is read and what is not."""
    for rx, how in _EDITION_URL:
        m = rx.search(url or "")
        if m and _iso(m.group(1)):
            return _iso(m.group(1)), how
    why = ""
    for rx, how in _EDITION_TEXT:
        vals = {_iso(m.group(1)) for m in rx.finditer(text or "")} - {""}
        if len(vals) == 1:
            return vals.pop(), how
        if len(vals) > 1 and not why:
            why = "%s printed %d different dates - none recorded" % (how, len(vals))
    return "", why


def edition_order(a, b):
    """-1 when edition date `a` is OLDER than `b`, 1 when newer, 0 the same, None when either is
    unknown or a year cannot be ordered against a day of the same year."""
    if not a or not b:
        return None
    if len(a) == len(b):
        return (a > b) - (a < b)
    if a[:4] != b[:4]:
        return -1 if a[:4] < b[:4] else 1
    return None


def _edition_cell(ed, how):
    return "%s · %s" % (ed, how) if ed else "—"


def _mark_chains(root, cfg):
    """K028: write the SUPERSEDED mark on the index row of every older edition the register knows,
    pointing at the current one. Idempotent; it also repairs an index written before K028."""
    from .library import mark_superseded
    out = []
    idx = cfg.abs(cfg["library_index"])
    for _kid, addr, cur, chain, _e in register_chains(root):
        changed, _norow = mark_superseded(idx, [os.path.basename(p) for p in chain],
                                          os.path.basename(cur))
        if changed:
            out.append(("marked", os.path.basename(cur),
                        "%d older edition row(s) of %s marked SUPERSEDED in the index" % (changed, addr)))
    return out


def _sentences(t):
    """Sentences of NORMALISED text.

    🔴 Named independently by two review channels, which is the whole reason to ask more
    than one. The comparison used to run on raw `read_any` output, which carries line
    wrapping, smart quotes, non-breaking spaces and unescaped entities - and two extractions
    of the SAME provision differ in every one of them. So a re-download with no legal change
    produced a wall of gone/added pairs, and the revision report, whose entire job is to be
    believed, cried wolf.

    This package already holds the doctrine: normalisation may change whitespace,
    hyphenation and typography and may never change letters, digits or word order. The
    revision detector was the one place not applying it, and it was grading rendering as a
    change in the law.

    🔴 THE FLOOR WAS 25 CHARACTERS AND IT HID THE CHANGES MOST WORTH SEEING. All three channels of
    the round-21 review named it independently: `Section 4 is repealed.` is 22 characters, and so
    are a fee, a deadline and an effective date. An operative sentence is short precisely BECAUSE
    it is operative. Measured 2026-08-05: `_sentences("Section 4 is repealed.")` returned `[]`.

    The floor was there to drop the fragments left by splitting on the full stop inside `U.S.C.` or
    `Sec.`, so it is replaced by a test for what a fragment IS - no internal whitespace - plus a
    much lower floor. A noisier revision report is a cheap failure; a silent repeal is not.
    """
    from .normalize import normalise
    out = []
    for s in re.split(r"(?<=[.;:])\s+", normalise(t) or ""):
        s = s.strip()
        if len(s) > 10 and " " in s:
            out.append(s)
    return out


def revision_diff(old_text, new_text):
    """What actually changed, counted in SENTENCES rather than in diff lines.

    🔴 A unified diff over character chunks reports a chunk-boundary shift as a removal. The sister
    project's negative control failed on exactly that: a sentence it believed had vanished was
    present and intact, and only a set comparison over sentences showed the real change. A count
    that overstates deletions in a tool whose job is spotting deletions is worse than no count.

    🔴 A SET LOSES ORDER, AND ORDER IS OPERATIVE IN A STATUTE. Two channels put the same case:
    move a conditioning sentence from one subsection to another and `a - b` and `b - a` are both
    empty, so this reported `0 gone, 0 added, 100 % unchanged` - and `_bank_impact` agreed, because
    the sentence really is still somewhere in the file. Measured 2026-08-05 on two texts differing
    only in sentence order: similarity 1.00. The set comparison is kept, because it is what stops
    a chunk-boundary shift being reported as a deletion, and the order is reported ALONGSIDE it
    rather than folded into the similarity number: `moved` is a different question from `gone`.
    """
    ao, bo = _sentences(old_text), _sentences(new_text)
    a, b = set(ao), set(bo)
    gone, added = sorted(a - b), sorted(b - a)
    both = len(a & b)
    similarity = both / float(max(1, len(a | b)))
    # Of the sentences present in both, how many sit in a different position relative to the
    # others? Compared on the shared subsequence only, so an insertion elsewhere does not count
    # every following sentence as moved.
    shared_a = [s for s in ao if s in b]
    shared_b = [s for s in bo if s in a]
    moved = sum(1 for x, y in zip(shared_a, shared_b) if x != y)
    return {"gone": gone, "added": added, "kept": both, "similarity": similarity,
            "moved": moved}


# 🔴 K026: A NEW EDITION KEEPS MOST OF THE OLD ONE'S WORDS. `intake` used to file ANY readable file as
# the next edition of an address that already had one, and since K028 that also marks the older file
# SUPERSEDED in the index - so a wrong document taken in there made the real law look old to `check`.
# Measured with the PyPI build (private record K026): `fetch` 8 CFR 214.3, then `intake --address
# "8 CFR 245"` -> «REVISION, 0.0% unchanged»; part 245 was marked SUPERSEDED, a quotation from it came
# back SUPERSEDED EDITION, and `close` still said ALL CLEAR. The share is counted on the CURRENT
# edition's side: how much of the law already on disk survives in the newcomer. The symmetric
# «share of the smaller text» is blind to the worst case - a publisher's empty shell is nothing but
# site chrome, all of it present in the old page, so it scores 100 % while every sentence of the law
# is gone. The sample is K025's `copy_print` (content-defined 5-word shingles), the instrument the
# corpus census measured «same document» against «different document» with.
# Measured 2026-11-25 by re-fetching the AOS shelf through `fetch` + `intake`: 27 real new editions
# kept 0.429 (USCIS-PM 8.G.12, rewritten since August) to 1.000 of the current text; the foreign law
# ~0. Simulated empty USCIS shells (the site chrome of each real page) kept 0.054-0.411 - no single
# floor parts them from a rewrite, so a shell is caught by what it IS: a FRAGMENT that adds nothing
# (>= 0.981 of its text already in the page) and is small (<= 0.419 of its size), while none of 28
# real editions did both (each added text; the smallest kept 0.561 of the size).
REVISION_FLOOR = 0.25
FRAGMENT_HOLDS, FRAGMENT_SIZE = 0.95, 0.5


def edition_overlap(old_text, new_text):
    """K026: the share of the CURRENT edition's text that the newcomer still holds - sampled shingles
    when the current edition yields enough of them, normalised sentences otherwise (a short section).
    Returns `(share, how)`; `share` is None when neither measure has anything to count."""
    from .corpus import copy_print, _COPY_MIN
    a = copy_print(old_text)
    if len(a) >= _COPY_MIN:
        return len(a & copy_print(new_text)) / float(len(a)), "shingles"
    old = set(_sentences(old_text))
    if not old:
        return None, "nothing to count"
    return len(old & set(_sentences(new_text))) / float(len(old)), "sentences"


def revision_doubt(old_text, new_text, old_name="the current edition", addr=""):
    """K026: why `new_text` does not look like the next edition of `old_text`, or None."""
    from .corpus import copy_print, _COPY_MIN
    share, how = edition_overlap(old_text, new_text)
    if share is not None and share < REVISION_FLOOR:
        return ("only %.0f%% of the current edition `%s` (%s) is in this file - a new edition keeps "
                "most of its words, so this looks like a DIFFERENT document under %s."
                % (100 * share, old_name, how, addr or "this address"))
    a, b = copy_print(old_text), copy_print(new_text)
    if len(a) >= _COPY_MIN and b:
        holds, size = len(a & b) / float(len(b)), len(b) / float(len(a))
        if holds >= FRAGMENT_HOLDS and size < FRAGMENT_SIZE:
            return ("this file is a FRAGMENT of the current edition `%s`: %.0f%% of its text is already "
                    "there, it adds nothing, and it is %.0f%% of that edition's size - an empty page "
                    "around the site menu, or a cut download." % (old_name, 100 * holds, 100 * size))
    return None


# 🔴 K016: A SOFT 404 IS AN HTTP 200 THAT IS NOT THE DOCUMENT. The placeholder test above it reads
# only bodies under 20 000 bytes - a modern publisher's error page carries its whole site menu and is
# far bigger. Two signals that a law page never gives, checked instead of widening the body test (the
# 0.7.1 incident: one footer line read as an error word excluded 9 920 characters of 8 U.S.C. 1255):
# the publisher sent us to its HOME PAGE instead of the address asked for, or the page's own <title>
# is, segment for segment, an error title. Each measured at the hosts this library fetches from
# (private record K026).
# Measured 2026-11-25 on random paths next to real documents at the shelf's publishers: 8 of 11 answered
# HTTP 404 (refused already); the 3 HTTP 200 answers - govinfo's «Page Not Found | GovInfo» (44 KB,
# via /error) and federalregister.gov's AND ecfr.gov's «Federal Register :: Request Access» bot wall
# (10.6 KB, on unblock.federalregister.gov) - all passed the old guard, and a revision of them would
# have marked real law superseded. The bot wall's title is one of these too.
_SOFT404_TITLES = {"page not found", "not found", "404", "404 not found", "not found 404", "error 404",
                   "404 error", "file not found", "document not found", "page not found 404",
                   "404 page not found", "the page you requested could not be found",
                   "the requested page could not be found", "sorry, page not found",
                   "request access", "access denied", "just a moment...", "attention required!"}
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title\s*>", re.I | re.S)


def soft404_reason(url, final, ctype, data):
    """K016: why this HTTP 200 answer is not the document asked for, or None."""
    from urllib.parse import urlparse
    asked, got = urlparse(url), urlparse(final or url)
    if got.path in ("", "/") and not got.query and (asked.path not in ("", "/") or asked.query):
        return ("the publisher answered with its HOME PAGE (%s) instead of the address asked for - the "
                "document is not there" % (final or url))
    head = data[:65536].decode("utf-8", "replace")
    if "html" in (ctype or "").lower() or "<html" in head[:2048].lower():
        m = _TITLE_RE.search(head)
        if m:
            import html as _html
            title = " ".join(_html.unescape(m.group(1)).split())
            for seg in re.split(r"\s*[|–—:]\s*|\s+-\s+|\s*\(\s*|\s*\)\s*", title):
                if seg.strip().lower() in _SOFT404_TITLES or seg.strip(" .!").lower() in _SOFT404_TITLES:
                    return ("the page's own title is «%s» - an error page or a bot wall served with HTTP "
                            "200" % title[:120])
    return None


def _address_keys(address, packs):
    return packs.keys(packs.find(address or "")) if packs else set()


def _packs_that_address(address, packs):
    """K090 (2026-12-07): the packs this install ships that give `address` a key while the matter's own packs give
    none. A law register's «Rev Proc 2014-11» has an address in `us-tax` and «CA Educ Code 94885» in `us-california`,
    but a matter that loads `us-federal` + `us-immigration` heard only «give --address (or a citation the packs
    recognise)» - a citation the tool DOES know, named as one it does not."""
    if not packs or not address:
        return []
    from .citations import available_packs, load_packs
    have = set(getattr(packs, "ids", None) or [])                # `PackSet.ids` is a property
    out = []
    for name in available_packs():
        if name in have:
            continue
        try:
            other = load_packs([name])
        except Exception:                      # a broken pack file must not turn a refusal into a traceback
            continue
        if other.keys(other.find(address)):
            out.append(name)
    return out


def intake(root, cfg, packs, address=None, dest_dir=None, allow_unindexed=False, printer=print,
           allow_low_overlap=False, inbox_dir=None, progress=None):
    """Move everything in the inbox into the library, keyed by its citation address.

    Returns a list of `(status, filename, note)`. `allow_low_overlap` (K026) is the user's word that a
    newcomer sharing little text with the current edition IS its new edition - after reading both.
    `inbox_dir` (K088b): `library --refresh --apply` hands each new edition over from its own staging
    folder, one file at a time, so the user's inbox is never read or emptied by a refresh.
    `progress` (K107c): a list the rows are appended to as they happen - when a file another program
    holds stops the intake (`held.FileHeld`), the caller still has the rows of everything done before it.
    """
    from .readers import read_any
    # K028: first make every older edition the register knows visibly old in the index - this also
    # repairs an index written before the marks existed, with nothing in the inbox.
    out = progress if progress is not None else []
    out.extend(_mark_chains(root, cfg))
    inbox = os.path.join(root, inbox_dir or INBOX)
    if not os.path.isdir(inbox):
        printer("nothing in the inbox (%s does not exist yet)" % INBOX)
        return out

    files = [f for f in sorted(os.listdir(inbox)) if not f.endswith(".meta.json")]
    if not files:
        printer("the inbox is empty. `krokai fetch <url>` puts things in it.")
        return out

    # 🔴 K026: ONE --address, ONE FILE. The address given on the command line used to be applied to
    # every file in the inbox, so two laws fetched before one intake were both filed under it - and
    # the second became the first one's NEW EDITION. Measured with the PyPI build: 8 CFR 214.3 waiting
    # in the inbox was filed as an edition of 8 CFR 245 (private record K026). The hint `fetch` prints
    # names one citation; this makes that the rule instead of a hope.
    if address and len(files) > 1:
        for fn in files:
            out.append(("REFUSED", fn,
                        "the inbox holds %d files and --address names ONE citation - each would be "
                        "filed under it, and a second law under an address that already has a file "
                        "becomes its new edition. Nothing was filed: take them in one at a time "
                        "(move the others out of %s, or fetch -> intake -> fetch -> intake)"
                        % (len(files), INBOX)))
        return out

    reg = _registry(root)
    library = dest_dir or (cfg.source_dirs[0] if cfg.source_dirs else root)
    os.makedirs(library, exist_ok=True)

    for fn in files:
        src = os.path.join(inbox, fn)
        with open(src, "rb") as fh:
            sha = sha256_of(fh.read())
        try:
            meta = json.load(io.open(src + ".meta.json", encoding="utf-8"))
        except Exception:
            meta = {"sha256": sha, "trust": "unknown",
                    "trust_label": "UNKNOWN", "url": "", "model_in_path": None}

        # 🔴 K107 (audit F-02): THE DIGEST IS COMPUTED FROM THE BYTES, NEVER READ OUT OF THE FILE BESIDE
        # THEM - the trust label's rule below, for the same reason. A downloaded file replaced by hand
        # while its fetch record stayed beside it was taken for the edition already on disk and DELETED
        # from the inbox as «ALREADY HAVE … identical bytes» (private record K105, case B).
        if meta.get("sha256") and meta["sha256"] != sha:
            out.append(("REFUSED", fn,
                        "the bytes in the inbox are not the bytes `krokai fetch` saved (sha256 %s… now, "
                        "%s… recorded beside it): the file was changed after the download, so the "
                        "address and trust recorded with it describe another file. Nothing was filed and "
                        "the inbox is as it was. Fetch it again - or, to take it in as a file of unknown "
                        "origin, delete %s.meta.json" % (sha[:12], str(meta["sha256"])[:12], fn)))
            continue
        meta["sha256"] = sha
        kept, drop = False, None

        if meta.get("model_in_path"):
            # There is no flag for this. A file whose text passed through a model is not a source.
            out.append(("REFUSED", fn, "a model stood in the path; this is not a primary source"))
            continue

        addr = address or meta.get("address") or ""
        keys = _address_keys(addr, packs)
        if not keys:
            # 🔴 REFUSE rather than file it somewhere plausible. Putting a document in a law folder
            # is what makes it law here, so "put it wherever" IS issuing a certificate of primary
            # authority at random. The sister project reached the same conclusion independently.
            other = _packs_that_address(addr, packs)
            if other:
                out.append(("NO ADDRESS", fn,
                            "«%s» is a citation of the %s pack, which this matter does not load: add %s to "
                            "\"citation_packs\" in casefile.json, then run intake again. Nothing was filed"
                            % (addr, " / ".join(other), " or ".join('"%s"' % o for o in other))))
                continue
            out.append(("NO ADDRESS", fn,
                        "give --address \"8 CFR 245.1\" (or a citation the packs recognise). "
                        "Refusing: a file placed in a sources folder becomes a primary source, so "
                        "guessing where it goes means issuing that status at random"))
            continue

        key = sorted(keys)[0]
        kid = "|".join(key)
        text = read_any(src)

        # 🔴 AN EXTRACTION FAILURE IS NOT A CHANGE IN THE LAW. Without this, a new edition
        # that cannot be read - a scan, a corrupt download, a format the readers do not
        # handle - produced `revision_diff(old, "")`: every sentence "gone", 0 % similar, a
        # report announcing the provision had been deleted in its entirety, and every banked
        # quotation marked lost. Refusing is the only honest answer.
        if len(text.strip()) < MIN_TEXT_LAYER:
            out.append(("UNREADABLE", fn,
                        "only %d characters could be extracted - refusing rather than "
                        "reporting it as a change in the law. OCR it, or fetch another format"
                        % len(text.strip())))
            continue

        # 🔴 THE TRUST LABEL IS RE-DERIVED, NEVER READ OUT OF THE FILE BESIDE IT.
        # `.meta.json` sits in a writable directory, and `intake` walks whatever is in the
        # inbox - so a file dropped there by hand with a hand-written meta claiming
        # `"trust": "primary"` was registered as OFFICIAL and written into the human-facing
        # library index with that word. Measured: a paste-site URL took an OFFICIAL row. The
        # three trust levels were a front-door control on a house with an open side door.
        # The WORSE of the two answers wins, and an entry with no URL cannot claim anything.
        claimed = meta.get("trust") or "unknown"
        actual = trust_of(meta.get("url") or "", cfg, packs)[0] if meta.get("url") \
            else "unknown"
        rank = {"primary": 3, "snapshot": 2, "nonauthoritative": 1, "unknown": 0,
                "lookalike": -1}
        kind = actual if rank.get(actual, 0) <= rank.get(claimed, 0) else claimed
        if kind == "lookalike":
            out.append(("REFUSED", fn, "the recorded URL is a lookalike host"))
            continue
        meta["trust"], meta["trust_label"] = kind, TRUST[kind][0]
        ed, ed_how = edition_date(text, meta.get("url") or "")          # K028
        cur_path, older_paths = None, []

        prev = reg.get(kid)
        dest = os.path.join(library, fn)

        cur_reg = prev.get("path") or "" if prev else ""
        if (prev and prev.get("sha256") == meta.get("sha256") and cur_reg and not os.path.exists(cur_reg)
                and _inside(root, cur_reg) and os.path.isdir(os.path.dirname(cur_reg))):
            # 🔴 K113 (the K103 panel, re-measured `private` K113 probe R2): the register's current edition
            # was deleted from the library, the user fetched it again - and these identical bytes went down
            # the ALREADY HAVE branch below, which removed them from the inbox: the only copy of the law in
            # force was gone, every re-fetch threw it away again, and its quotations read ALTERED against
            # the older edition. They ARE the registered bytes (the digest is computed from the inbox file),
            # and nothing is under that name, so they go back where the register says they belong.
            held.replace(src, cur_reg)        # K107c
            try:
                os.remove(src + ".meta.json")
            except OSError:
                pass
            out.append(("RESTORED", os.path.basename(cur_reg),
                        "the register's current edition of %s was missing from the library - these are its "
                        "registered bytes, put back as %s" % (addr, _store(root, cur_reg))))
            continue

        if prev and prev.get("sha256") == meta.get("sha256") and os.path.exists(cur_reg):
            # R76 (goog37flash + orgemini37flash): without the cleanup the duplicate sat in
            # the inbox forever and re-announced ALREADY HAVE on every subsequent intake.
            for stale in (src, src + ".meta.json"):
                try:
                    os.remove(stale)
                except OSError:
                    pass
            out.append(("ALREADY HAVE", fn, "same address, identical bytes - removed from inbox"))
            continue

        if prev and not os.path.exists(prev.get("path") or ""):
            # 🔴 K107 (case D): the register's current edition is not on disk, and this used to fall
            # through to «a first edition»: a fresh entry - revision 1, no chain - replaced the record of
            # every older edition, and a re-fetch under the plain name wrote over the oldest one's file.
            out.append(("REFUSED", fn,
                        "the register's current edition of %s is %s, and that file is not in the "
                        "library (moved, renamed or deleted?). Filing this as a first edition would drop "
                        "the register's record of every older edition, so nothing was filed. Put the file "
                        "back under that name, then run intake again"
                        % (addr, _store(root, prev.get("path") or "(none recorded)"))))
            continue

        if prev and os.path.exists(prev.get("path", "")):
            # ---- A REVISION -------------------------------------------------------------------
            n = int(prev.get("revision", 1)) + 1
            stem, ext = os.path.splitext(fn)
            dest = os.path.join(library, "%s__rev%d%s" % (stem, n, ext))
            if os.path.exists(dest):
                # 🔴 K107: never write over a law file. The register counts this provision's editions;
                # a file already under the next edition's name means it no longer describes the library.
                out.append(("REFUSED", fn,
                            "the register counts %d edition(s) of %s, but %s is already in the library - "
                            "the register no longer describes this library (it lost entries, or a file "
                            "was put there by hand). Nothing was filed and nothing was overwritten: find "
                            "out which edition that file holds, and restore the register from version "
                            "control or a backup if it lost entries" % (n - 1, addr, _store(root, dest))))
                continue
            old_text = read_any(prev["path"])
            share = edition_overlap(old_text, text)[0]                            # K026
            doubt = revision_doubt(old_text, text, os.path.basename(prev["path"]), addr)
            if doubt and not allow_low_overlap:
                out.append(("REFUSED", fn, doubt + " Nothing was filed and nothing was marked "
                            "superseded. Wrong address: run intake again with the right --address. "
                            "You have read both and it IS the new edition: add --allow-low-overlap"))
                continue
            prev_ed = prev.get("edition_date") or edition_date(old_text, prev.get("url") or "")[0]
            # 🔴 K028: «arrived later» is not «newer». A point-in-time fetch for an EARLIER date (the
            # K044 workflow: the law on the filing date) used to become the current edition, and the
            # law in force today was then graded SUPERSEDED. When both publisher dates are known and
            # the arrival is older, the current edition stays current and the arrival joins the chain.
            older = edition_order(ed, prev_ed) == -1
            d = revision_diff(old_text, text)
            held.replace(src, dest)           # K107c
            rev_dir = os.path.join(root, REVISIONS)
            os.makedirs(rev_dir, exist_ok=True)
            report = os.path.join(rev_dir, "%s-rev%d.md" % (_SAFE.sub("-", kid), n))
            note = ("🔴 **This edition is OLDER than the one already on disk** (publisher dates: this "
                    "one %s, the current one %s). It is kept as a SUPERSEDED edition and `%s` stays "
                    "the current edition. «Gone» and «new» below are in arrival order: «gone» = in the "
                    "current edition, not in this older one."
                    % (ed, prev_ed, os.path.basename(prev["path"]))) if older else ""
            io.open(report, "w", encoding="utf-8", newline="\n").write(
                _revision_report(addr, prev, meta, d, cfg, text, packs, note=note))
            # The date of every edition, kept across revisions - the register keeps one entry per
            # provision, so this map is the only record of the older editions' own dates (K044).
            editions = dict(prev.get("editions") or {})
            editions.setdefault(prev["path"], {"edition_date": prev_ed,
                                               "fetched_at": prev.get("fetched_at"),
                                               "sha256": prev.get("sha256")})
            editions[dest] = {"edition_date": ed, "edition_source": ed_how,
                              "fetched_at": meta.get("fetched_at"), "sha256": meta.get("sha256")}
            if older:
                chain = [dest] + [p for p in (prev.get("superseded_paths") or []) if p]
                if not chain[1:] and prev.get("supersedes"):
                    chain.append(prev["supersedes"])
                reg[kid] = dict(prev, revision=n, editions=editions, superseded_paths=chain,
                                edition_date=prev.get("edition_date") or prev_ed)
                cur_path, older_paths = prev["path"], chain
                out.append(("⚠️ OLDER EDITION", os.path.basename(dest),
                            "publisher date %s is earlier than the current edition's %s - kept as a "
                            "SUPERSEDED edition, `%s` stays current; %s compares the two"
                            % (ed, prev_ed, os.path.basename(prev["path"]),
                               os.path.relpath(report, root))))
            else:
                reg[kid] = {"path": dest, "sha256": meta.get("sha256"), "address": addr,
                            "revision": n, "url": meta.get("url", ""), "trust": meta.get("trust"),
                            "fetched_at": meta.get("fetched_at"), "supersedes": prev.get("path"),
                            # R76: the FULL chain, because this entry is about to overwrite the
                            # only record of the previous editions (probe P8).
                            "superseded_paths": [prev.get("path")]
                            + (prev.get("superseded_paths") or []),
                            "edition_date": ed, "edition_source": ed_how, "editions": editions}
                cur_path, older_paths = dest, reg[kid]["superseded_paths"]
                out.append(("🔴 REVISION", os.path.basename(dest),
                            "%d sentence(s) gone, %d new, %d moved, %.1f%% unchanged%s - the previous "
                            "edition is KEPT, and %s says what it means for the bank"
                            % (len(d["gone"]), len(d["added"]), d.get("moved", 0),
                               100 * d["similarity"],
                               ("" if share is None else ", %.0f%% of the old text kept" % (100 * share))
                               + (" (--allow-low-overlap)" if doubt else ""),
                               os.path.relpath(report, root))))
        else:
            # 🔴 K107: NEVER WRITE OVER A LAW FILE. `os.replace` replaces an existing file silently, and
            # the name comes from the URL - so a re-fetch whose register entry was gone (a corrupt
            # register read as empty, a renamed current file) or a file put in the library by hand under
            # that name was overwritten with nothing printed (private records K105 cases A and C, K107
            # case D). `fetch` never overwrites in the inbox (its «-1» names); the library is held to the
            # same rule. The same bytes already there are kept and registered, never copied over.
            if os.path.exists(dest):
                with open(dest, "rb") as fh:
                    kept = sha256_of(fh.read()) == sha
                if not kept:
                    owner = next((e.get("address") or k for k, e in reg.items()
                                  if _same_file(e.get("path"), dest)), None)
                    out.append(("REFUSED", fn, (
                        "%s is already in the library as the register's file for %s - two provisions "
                        "arrived under one file name (a download is named after its URL). intake never "
                        "writes over a law file, so nothing was filed: rename this download in %s and "
                        "run intake again" % (_store(root, dest), owner, INBOX)) if owner else (
                        "%s is already in the library, with different bytes, and the register has no "
                        "entry for it (put there by hand, or the register lost it). intake never writes "
                        "over a law file, so nothing was filed. If that file is an earlier edition of "
                        "%s, let the register know it first: move this download out of %s, move that "
                        "file in, run intake for it, then bring the download back and run intake again - "
                        "it becomes the new edition. Otherwise rename one of the two"
                        % (_store(root, dest), addr, INBOX))))
                    continue
                # K107c: the inbox copy goes only once the register knows the file (below) - an intake
                # stopped before that leaves it in the inbox, and the next intake registers it again.
                drop = src
            else:
                held.replace(src, dest)       # K107c
            reg[kid] = {"path": dest, "sha256": meta.get("sha256"), "address": addr,
                        "revision": 1, "url": meta.get("url", ""), "trust": meta.get("trust"),
                        "fetched_at": meta.get("fetched_at"),
                        "edition_date": ed, "edition_source": ed_how}
            out.append(("registered" if kept else "added", os.path.basename(dest),
                        "%s · %s%s" % (addr, meta.get("trust_label"),
                                       " - these exact bytes were already in the library under this "
                                       "name; the register now knows them" if kept else "")))

        # 🔴 K107c: the register is written as soon as a file is filed. It used to be written once, after
        # the whole inbox, so an intake stopped half way - a file another program held (K107: 4 crashes in
        # ~54 suite runs on Windows) - left law files in the library that the register did not know.
        _write_registry(root, reg)
        if drop:
            held.remove(drop)
        try:
            os.remove(src + ".meta.json")
        except OSError:
            pass

        from .library import add_entry, mark_superseded, index_entries
        idx = cfg.abs(cfg["library_index"])
        # K028: «Retrieved» is the day the bytes were fetched; «Edition / as of» is the PUBLISHER's
        # date for the text, or a dash - it used to repeat the fetch date under the edition's name.
        # K107: a file kept in place may already have its row; a second one would say it twice.
        if not (kept and os.path.normcase(os.path.basename(dest)) in index_entries(idx)):
            add_entry(idx, citation=addr,
                      what=meta.get("trust_label", "UNKNOWN"),
                      filename=os.path.basename(dest),
                      edition=_edition_cell(ed, ed_how),
                      notes=("from %s" % meta.get("url", ""))[:120],
                      when=(meta.get("fetched_at") or "")[:10] or None)
        if older_paths:
            mark_superseded(idx, [os.path.basename(p) for p in older_paths],
                            os.path.basename(cur_path))

    _write_registry(root, reg)
    return out


def _revision_report(addr, prev, meta, d, cfg, new_text, packs, note=""):
    """The report exists to answer one question: which banked quotations just stopped matching?"""
    lines = [
        "# Revision of %s" % (addr or "an unidentified provision"),
        "",
        note,
        "",
        "| | |", "|---|---|",
        "| previous | `%s` |" % prev.get("path", ""),
        "| previous sha256 | `%s` |" % (prev.get("sha256") or "")[:16],
        "| new sha256 | `%s` |" % (meta.get("sha256") or "")[:16],
        "| source | %s |" % (meta.get("url") or ""),
        "| retrieved | %s |" % (meta.get("fetched_at") or ""),
        "| unchanged | %.1f%% of sentences |" % (100 * d["similarity"]),
        "| moved | %d sentence(s) kept, in a different place |" % d.get("moved", 0),
        "",
        "🔴 **A sentence that MOVED is not a sentence that stayed.** Set comparison cannot see "
        "order, so relocating a conditioning sentence into another subsection reported 0 gone, "
        "0 new and 100 % unchanged. The words are still in the document and the rule they "
        "condition may no longer be the same one. Read the moved count before trusting the "
        "unchanged percentage."
        if d.get("moved") else "",
        "",
        "🔴 **The previous edition has NOT been deleted.** A quotation taken from it is still a "
        "correct quotation of the text that was in force when it was taken. What changes is which "
        "edition a filing should cite.",
        "",
        "## Sentences that are gone (%d)" % len(d["gone"]),
        "",
    ]
    for s in d["gone"][:60]:
        lines.append("- %s" % s[:300])
    if len(d["gone"]) > 60:
        lines.append("- …and %d more" % (len(d["gone"]) - 60))
    lines += ["", "## Sentences that are new (%d)" % len(d["added"]), ""]
    for s in d["added"][:60]:
        lines.append("- %s" % s[:300])
    if len(d["added"]) > 60:
        lines.append("- …and %d more" % (len(d["added"]) - 60))

    lines += ["", "## What this does to the quote bank", ""]
    try:
        lines += _bank_impact(cfg, new_text, packs)
    except Exception as exc:                                          # noqa: BLE001
        lines.append("could not re-check the bank (%s) - do it by hand with `krokai check`"
                     % type(exc).__name__)
    return "\n".join(lines) + "\n"


def _bank_impact(cfg, new_text, packs):
    """Every quotation in the bank, against the NEW edition only.

    🔴 This is the half that makes a revision actionable. Without it the user is told that the law
    changed and left to work out which of their own quotations that breaks - which is the question,
    and it is the one a machine can answer in a second and a person cannot.
    """
    from .bank import read_bank
    from .extract import extract_quotes
    from .normalize import normalise, prepare_quote, ellipsis_parts

    bank = read_bank(cfg.abs(cfg["bank"]))
    quotes = extract_quotes(bank, 45)
    if not quotes:
        return ["The bank holds no quotations yet, so nothing to re-check."]
    hay = normalise(new_text)

    def still_there(q):
        """🔴 An ellipsis is citation style, not an alteration - and a quotation containing
        one can never be a substring of anything. Without this, EVERY banked quotation with
        an ellipsis was reported lost on EVERY revision, unconditionally, under a red heading
        telling the reader it would come back as the fabrication signal. A well-kept bank
        cites with ellipses, so the better the bank the louder the false alarm - in the one
        document whose entire job is to be believed. Named by an outside reviewer.
        """
        prepared = normalise(prepare_quote(q))
        if prepared in hay:
            return True
        parts = ellipsis_parts(prepared, 25)
        # 🔴 R76 (agy37flash): a TAIL-ellipsis quotation yields ONE part, and `< 2` returned
        # False - so every tail-ellipsis banked quote was reported lost on every revision,
        # the exact false alarm the docstring above says this function exists to prevent.
        if len(parts) == 1:
            return parts[0] in hay
        if not parts:
            return False
        cur = -1
        for part in parts:                     # every fragment, in order, without overlap
            i = hay.find(part, cur + 1)
            if i < 0:
                return False
            cur = i + len(part) - 1
        return True

    lost = [q for q in quotes if not still_there(q)]
    out = ["%d quotation(s) in the bank; **%d no longer appear in the new edition**."
           % (len(quotes), len(lost)), ""]
    if lost:
        out += ["🔴 Each of these was correct when it was banked. In the new edition it will come "
                "back `NOT_FOUND`, which is this tool's fabrication signal - so decide, per "
                "quotation, whether the filing should cite the edition in force at the time or "
                "the current text. Do not silently 'correct' them.", ""]
        for q in lost[:40]:
            out.append("- > %s" % q[:280])
        if len(lost) > 40:
            out.append("- …and %d more" % (len(lost) - 40))
    else:
        out.append("Every banked quotation is still present verbatim in the new edition.")
    return out
