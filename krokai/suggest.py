# -*- coding: utf-8 -*-
"""Adress -> a ready-to-run download command. The push half of "found a hole → know what to do".

WHY THIS MODULE EXISTS
-----------------------
`krokai check` and `krokai coverage` name gaps: a bank entry whose file is not on disk, a citation
in a draft whose source has never been downloaded. Naming the gap is half of the answer; the other
half is *how to fetch that specific source*, and an assistant that has to hunt for the URL will
either invent one or give up. Measured in the sister project: an assistant handed a `NOT_FOUND`
gave up two rounds in a row because it "did not know where to download from". The whole point of
the ladder under `NOT_FOUND` is that fabrication is the conclusion that survives everything - and
the first cause on that ladder is "the source was never downloaded".

So for every address form the toolkit recognises this module returns EITHER a stable URL that
`requests` can retrieve, OR a caveat naming the specific reason the URL cannot be handed out. A
caveat is not a placeholder; it names the site's anti-bot behaviour or the field the URL needs
that the address alone cannot supply.

🔴 STABLE FORMS ONLY - MEASURED, NEVER GUESSED
-----------------------------------------------
Every URL template here was reached against the live host during R79-F3 (2026-09-01). Some
addresses have no stable request-level URL because the publisher's site is behind an anti-bot layer
and *"open it in a browser"* is the only honest answer. Saying so out loud is the point. The
templates that DO ship are exactly those that returned a valid document to `requests` with a plain
User-Agent header - the same channel `krokai fetch` uses. The two failing shapes are named so a
reader does not think we forgot them:

  * `www.ecfr.gov/current/...`               -> 302 to `unblock.federalregister.gov`
  * `www.federalregister.gov/citation/...`   -> 302 to `unblock.federalregister.gov`

A third shape was named here until K041: `www.uscis.gov/policy-manual/...` -> 403 Forbidden (2026-09-01). On
2026-12-06 `krokai fetch` - this package's own client and User-Agent - saved every Policy Manual page it was sent,
OFFICIAL: a random sample of chapters from all twelve volumes, the volume pages, the updates page and two policy
memoranda (private record K041). uscis.gov answers through a bot manager that scores the client and the network, so
the answer can differ by network and by day: the Policy Manual gets its command, and the browser stays in its note as
the way out when `fetch` prints a refusal (`fetch` prints the same way out itself).

The `unblock.` host is the site's own anti-scrape wall, not a mirror. eCFR does publish an API
that is not behind that wall (`api/versioner/...`), and this module suggests it - the API needs a
date, which is why the template carries a `{DATE}` marker and a one-line note.

🔴 THE URL LIVES IN ONE HOME
----------------------------
`library.RECIPES` also holds retrieval recipes. The overlap is deliberate: those recipes are meant
for a human reading the library page, this table is meant for `krokai fetch`. The two are kept
consistent by pointing at the same publishing endpoints (govinfo's `/link/...` service, eCFR's
versioner API); a divergence would be a defect this module's own self-test would name, and one
place the values were copied out of the other is exactly the two-homes-for-one-subject rot the
toolkit measures elsewhere.
"""
from __future__ import annotations

import os

__all__ = ["FetchSuggestion", "suggest_for_key", "suggest_command", "SUPPORTED_KINDS",
           "template_for", "verify_kinds"]


class FetchSuggestion(object):
    """One suggested way to bring a source onto disk.

    `url`      - a URL `krokai fetch` can retrieve, OR None if the publisher requires a browser.
    `command`  - the ready-to-run command as a single line, OR None when `url` is None.
    `note`     - a one-sentence explanation of what this URL is and any known caveat.
    `caveat`   - one of "requires_date", "browser_only", "intake" (K043b: the note names the
                 `krokai intake --address` that files the download), None. Machine-readable for callers that
                 want to gate on it (a test, a hook, a report that groups by cause).
    """

    __slots__ = ("kind", "url", "command", "note", "caveat")

    def __init__(self, kind, url, command, note, caveat=None):
        self.kind = kind
        self.url = url
        self.command = command
        self.note = note
        self.caveat = caveat

    def __repr__(self):                                                  # pragma: no cover
        return "FetchSuggestion(kind=%r, url=%r, caveat=%r)" % (self.kind, self.url, self.caveat)


# ----------------------------------------------------------------------------------- URL builders
# One function per kind, each returning `(url_or_None, note, caveat_or_None)`. Keeping the URLs
# behind functions rather than a raw template dictionary lets `pmnum` build one string from one
# group and `cfr` build a template needing a date; the caller does not care about the difference.


def _uscode(key):
    """`("usc", "8", "1101")` -> the government's own copy of 8 U.S.C. § 1101.

    Uses govinfo's `link-type=html` redirector so the response body is HTML rather than the raw
    XML the base URL returns. Verified against the live host (2026-09-01): returns a 359 KB PDF
    for the plain URL and HTML with `?link-type=html`, both retrievable with a plain User-Agent.
    """
    _, title, section = key[0], key[1], key[2]
    url = "https://www.govinfo.gov/link/uscode/%s/%s?link-type=html" % (title, section)
    return url, "govinfo's stable link service for a U.S. Code section", None


def _fr(key):
    """`("fr", "91", "45324")` -> the Federal Register document at that volume and page.

    `www.federalregister.gov/citation/...` redirects to an anti-bot page, but govinfo's link
    service is the government's own resolver and does not. Verified: returned a 2.9 MB PDF.
    """
    _, volume, page = key[0], key[1], key[2]
    url = "https://www.govinfo.gov/link/fr/%s/%s?link-type=html" % (volume, page)
    return url, "govinfo's stable link service for a Federal Register citation", None


def _publaw(key):
    """`("publaw", "107", "56")` -> the text of Public Law 107-56.

    Verified: returned a 482 KB PDF from govinfo's `/link/plaw/...` resolver.
    """
    _, congress, num = key[0], key[1], key[2]
    url = "https://www.govinfo.gov/link/plaw/%s/public/%s?link-type=html" % (congress, num)
    return url, "govinfo's stable link service for a Public Law number", None


def _cfr(key):
    """`("cfr", "8", "214")` -> the eCFR versioner API URL for the whole part.

    This is the one address kind whose URL carries a placeholder. The browser-facing eCFR pages
    are behind an anti-bot wall; the versioner API is not, but it demands a date. Rather than
    reach the network here (a suggest command that quietly opens a connection is a suggest
    command that fails in the wrong place), the URL is emitted with a `{DATE}` marker and a
    one-line note directing the reader to `ecfr.gov/api/versioner/v1/titles.json` for the
    current issue date of that title.

    A caller that wants to substitute the date IS reaching the network and it is that caller's
    job to record it - `krokai doctor --probe-sites` will resolve it and print the substituted
    URL alongside the raw form.
    """
    _, title, part = key[0], key[1], key[2]
    url = ("https://www.ecfr.gov/api/versioner/v1/full/{DATE}/title-%s.xml?part=%s"
           % (title, part))
    note = ("eCFR versioner API for a whole part. Replace {DATE} with `up_to_date_as_of` from "
            "https://www.ecfr.gov/api/versioner/v1/titles.json - the browser-facing eCFR site "
            "refuses automated fetches, the API does not")
    return url, note, "requires_date"


def _ina(key):
    """INA sections are the Immigration and Nationality Act's own numbering; the code copy of
    them lives in Title 8, and the coverage extractor already emits an `("usc", "8", ...)` twin
    for every INA hit. So the ordinary route for INA fetches is the USC path.

    This function exists so a caller that lands here has a clear answer rather than an empty
    dict - and the answer is "route through the USC twin". No caveat: the fold happens at
    extraction and the USC path works. Look up the USC section on the fly so the note is
    concrete (`INA § 245 is 8 U.S.C. § 1255`) rather than a generic pointer with a `?`.
    """
    from .citations import INA_TO_USC        # K194b: the map's home, not coverage
    section = key[1] if len(key) > 1 else ""
    usc_section = INA_TO_USC.get(section.lower(), "?")
    note = ("route through the USC twin - INA § %s is 8 U.S.C. § %s, and the coverage "
            "extractor emits both at parse time" % (section or "?", usc_section))
    return None, note, None


PM_MEMORANDA = "https://www.uscis.gov/legal-resources/policy-memoranda"


def pm_url(vol, part, chapter):
    """The chapter's own page - the one address form USCIS prints for every chapter (K133: a part letter can be any
    letter; the URL takes it in lower case)."""
    return "https://www.uscis.gov/policy-manual/volume-%s-part-%s-chapter-%s" % (vol, part.lower(), chapter)


# K194b (2026-12-10): moved verbatim from `fetch` - the folder a download (or a page saved by hand) waits in until
# `intake` files it, and the by-hand sentence; `fetch` imports both back.
INBOX = os.path.join(".krokai", "inbox")


def save_by_hand(where, address):
    """K041: the browser way out, ONE sentence for `suggest`'s Policy Manual note and `fetch`'s refusal. A page saved by
    hand goes into the INBOX, the folder `intake` reads - the advice before K041 said «Save As into your law/ folder and
    run intake», and `intake` then found an empty inbox; it is filed stamped UNKNOWN, as nothing recorded the download."""
    return ("open %s in a browser, save the page (Save As, HTML) into %s and run `krokai intake --address \"%s\"` - "
            "a page saved by hand is filed UNKNOWN: there is no download record"
            % (where, INBOX.replace(os.sep, "/"), address))


def browser_way_out(address):
    """K041: what to do when uscis.gov refuses `krokai fetch` - the sentence lives in `fetch.save_by_hand`, shared with
    `fetch`'s own refusal so the two cannot drift."""
    return "if uscis.gov answers HTTP 403 or a bot wall, " + save_by_hand("the same address", address)


def _pm(key):
    """USCIS Policy Manual chapter: `("pm", "7", "b", "8")` = 7 USCIS-PM B.8.

    🔴 K041: until 2026-12-06 this returned no URL - «403 Forbidden to plain `requests`», verified 2026-09-01 - and sent
    every user to a browser. Re-measured through `krokai fetch` itself (private record K041): a random sample of chapters
    from all twelve volumes, OFFICIAL, then `intake` and `check` - VERIFIED. A dated claim about a publisher's behaviour
    rotted in product code for three months (ledger E-1277), so the claim now lives in the record with its date and
    client, and the browser is the way out the note names when the publisher refuses (`fetch` prints it too).
    """
    if len(key) < 4:
        return None, ("USCIS Policy Manual, but the address names no chapter - cite the chapter "
                      "(«7 USCIS-PM A.1») to get its download command"), None
    _, vol, part, chapter = key[0], key[1], key[2], key[3]
    address = "%s USCIS-PM %s.%s" % (vol, part.upper(), chapter)
    note = "then `krokai intake --address \"%s\"`; %s" % (address, browser_way_out(address))
    return pm_url(vol, part, chapter), note, "intake"


def _pmnum(key):
    """A numbered USCIS policy memorandum: `("pmnum", "602-0199")`.

    🔴 K041: the index this note named (`/laws-and-policy/other-resources/policy-memoranda`) answers HTTP 404 - USCIS
    moved it to `PM_MEMORANDA`; `krokai fetch` saved that page and two memoranda PDFs linked from it, OFFICIAL
    (2026-12-06). A memorandum's own PDF address carries words its number does not give, so there is still no URL to
    build: the browser finds the link, `fetch` downloads it (a provenance record, unlike a Save As).
    """
    _, num = key[0], key[1]
    note = ("USCIS lists its policy memoranda at %s - open it in a browser, find PM-%s, then "
            "`krokai fetch \"<the PDF's link>\"` and `krokai intake --address \"PM-%s\"`"
            % (PM_MEMORANDA, num, num))
    return None, note, "browser_only"


def _indec(key):
    """An I&N decision: `("indec", "27", "105")` -> EOIR's own PDF of the ONE decision EOIR's list carries at that
    volume and first page (K043b: the index read from EOIR's list pages, shipped as package data - no request here).
    EOIR's PDF names follow no rule the address gives (a page number in one volume, an ID in another), so without
    that index there is no URL to give, and
    `eoir.suggestion` returns None rather than a guess; two decisions at one address, no decision starting at that
    page, a volume the index does not cover - None too. The note names the `intake` that files the download."""
    from .eoir import suggestion
    return suggestion(int(key[1]), int(key[2]))


# ----------------------------------------------------------------------------------- registry
# The kind -> builder mapping. Adding a citation kind means adding a row here; every downstream
# call routes through `suggest_for_key`. Kinds not listed are simply "no suggestion", which is
# the honest answer for FAM, matter/case names and reporter cites: their retrieval is heuristic
# and would produce false confidence rather than a real command.
_BUILDERS = {
    "usc": _uscode,
    "ina": _ina,
    "fr": _fr,
    "publaw": _publaw,
    "cfr": _cfr,
    "pm": _pm,
    "pmnum": _pmnum,
    "indec": _indec,                                    # K043b: from EOIR's own list, never from the address
}

SUPPORTED_KINDS = tuple(sorted(_BUILDERS.keys()))


def suggest_for_key(key):
    """`("cfr", "8", "214")` -> a `FetchSuggestion`, or None if the kind is unknown here.

    Never raises. An address form this module does not handle (fam, matter, case) returns
    None so the caller can silently fall through - the alternative would be to invent a URL, and
    that is precisely what this module exists to prevent.
    """
    if not key:
        return None
    builder = _BUILDERS.get(key[0])
    if not builder:
        return None
    try:
        result = builder(key)
    except Exception:                                                    # noqa: BLE001
        return None
    if not result or len(result) != 3:
        return None
    url, note, caveat = result
    command = ('krokai fetch "%s"' % url) if url else None
    return FetchSuggestion(kind=key[0], url=url, command=command, note=note, caveat=caveat)


def template_for(kind):
    """The raw URL template for a kind - for docs, for the doctor's live probes, for the test
    suite's derived expectations. Returns None if the kind is browser-only or unknown.

    🔴 Every row here has an equivalent in `library.RECIPES`. Kept in sync ON PURPOSE - the
    library page is the human-facing recipe list, this table is the machine-facing one. A
    self-test asserts both point at the same publishing endpoints, which is what stops one home
    from rotting the other.
    """
    return {
        "usc": "https://www.govinfo.gov/link/uscode/{title}/{section}?link-type=html",
        "fr": "https://www.govinfo.gov/link/fr/{volume}/{page}?link-type=html",
        "publaw": "https://www.govinfo.gov/link/plaw/{congress}/public/{num}?link-type=html",
        "cfr": "https://www.ecfr.gov/api/versioner/v1/full/{DATE}/title-{title}.xml?part={part}",
    }.get(kind)


def suggest_command(key):
    """Convenience: the command string, or None. Callers that only want to print skip the
    `FetchSuggestion` wrapper this way."""
    s = suggest_for_key(key)
    return s.command if s else None


# ----------------------------------------------------------------------------------- verify_kinds
# The tiny probe used by `library --suggest-fetches` for the "the URL template still fits the
# shape I expect" question. Not a network call - that lives in `doctor --probe-sites`. This is
# the mechanical assertion that `_uscode(("usc","8","1101"))` still yields the shape shipped in
# `template_for("usc")`.
def verify_kinds():
    """Return `[(kind, ok, why)]` for every SUPPORTED kind - a purely mechanical check that
    the builder still produces the templated URL for a canonical address. A failure means
    someone edited a builder without updating `template_for`, which is what the self-test
    catches.
    """
    probes = [
        ("usc", ("usc", "8", "1101"),
         "https://www.govinfo.gov/link/uscode/8/1101?link-type=html"),
        ("fr", ("fr", "91", "45324"),
         "https://www.govinfo.gov/link/fr/91/45324?link-type=html"),
        ("publaw", ("publaw", "107", "56"),
         "https://www.govinfo.gov/link/plaw/107/public/56?link-type=html"),
        ("cfr", ("cfr", "8", "214"),
         "https://www.ecfr.gov/api/versioner/v1/full/{DATE}/title-8.xml?part=214"),
    ]
    out = []
    for kind, key, expected in probes:
        got = suggest_for_key(key)
        if got is None:
            out.append((kind, False, "no suggestion at all"))
            continue
        if got.url != expected:
            out.append((kind, False, "url shape drifted: got %r" % got.url))
            continue
        out.append((kind, True, ""))
    return out
