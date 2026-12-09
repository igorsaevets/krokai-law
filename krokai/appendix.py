# -*- coding: utf-8 -*-
"""The legal appendix ("Нормативная база") built from the bank, with fresh verification.

WHAT THIS IS
------------
The one section of the filing that lists the rules the argument rests on. Traditionally hand-
compiled at the end - which means it is hand-compiled from the bank the drafter *remembers*,
not the bank the corpus can still verify. This module builds that section MECHANICALLY from
banked entries whose FRESH verdict is clean, right now, against the current corpus.

WHY FRESH VERIFICATION AT BUILD TIME MATTERS
--------------------------------------------
The bank records what was verified WHEN THE ENTRY WAS BANKED. Between then and the day the
appendix is built:

* a regulation may have been revised (measured in the sister project: 8 CFR 245 replaced
  "alien" with "noncitizen", 32 sentences gone; every affected banked entry would come back
  ``NOT_FOUND`` overnight, correctly quoted and unverifiable). K230c (2026-12-09) re-measured
  the part on govinfo's 2024 and 2025 annual editions with ``fetch.revision_diff``: 69 sentences
  gone, 69 new, and the replacement only in § 245.23 (the 2024 T-visa rule) - not part-wide;
* a source file may have been re-fetched, re-extracted, moved or removed;
* an entry banked before ``krokai bank add`` existed may never have been machine-verified in
  the first place.

The appendix is what the filing carries. It has to be verified against WHAT IS ON DISK NOW, not
against a memory of last month's disk. So every rebuild re-runs ``check`` on every entry - no
caching, no "was VERIFIED yesterday" shortcut, no exception.

WHAT LANDS WHERE
----------------
An entry whose fresh verdict is in ``verdicts.CLEAN`` goes into the appendix, grouped by kind
(CFR, USC, INA, Public Law, Federal Register, USCIS Policy Manual, other). Every other entry
goes into an ``EXCLUDED`` section that names its fresh verdict and points at the six causes of
a false ``NOT_FOUND``. K108: a clean entry whose words are not the authority's own - a separate
opinion, a decision's headnote, a recital of a commenter or a party (``verify.not_own_words``) -
goes into its own excluded section that says whose words they are.

🔴 K224 - THE WORDS ARE RE-VERIFIED IN THE FILE THE ENTRY CITES, NOT ANYWHERE
-------------------------------------------------------------------------------
A global search of the library cannot tell a rule from a copy of it: an amended regulation's old
words survive in the Federal Register rule that once printed it, in an agency reprint, in a
manual - measured on a 444-file law shelf, 968 of 9 111 regulation sentences (10.6 %) also stand
verbatim in another document, and the address layer, soft by design (a chapter that names a
part three times may hold it), takes that other document for the rule in 968 of 977 cases. So
each entry is BOUND to one file first: its «On disk» cell (the file `bank add` sliced it from -
a path from the matter root with either slash, an absolute path, or a file name that only one
library file carries), which must also be a file of the address it cites; else the current
files of its address (named as the weaker binding); guidance with no file named is not bound.
``check`` is then asked IN that file (``Corpus.only`` - every verdict question unchanged); the
whole library's verdict is kept as the second fact. An edition the law register marks
superseded is followed to the edition in force; words found only in the old edition are named
and excluded, never called wrong law - an amendment can govern only filings postmarked after
it, and which edition governs is the drafter's call, not this module's. A USCIS memo stamped
«This policy memo has been partially or fully superseded by the USCIS Policy Manual» is excluded
with the stamp quoted.

🔴 EXCLUSION IS NAMED, NEVER SILENT
------------------------------------
Silent exclusion is how a dropped proviso reaches a filing. If the appendix simply omitted an
entry whose fresh check failed, the drafter would not know an entry they meant to cite is
missing. The excluded section is what turns "the tool decided" into "I decided, and here is
what I looked at". The whole point of the excluded section is to be READ before the appendix
is filed.

🔴 SIDE DEFAULTS TO 'pro' - THE APPENDIX IS FOR US
--------------------------------------------------
An appendix built from ``against us`` entries and pasted into the filing would arm the
adjudicator with the strongest cons. There is no ``--side both`` because there is no legitimate
petition use for it; ``--side con`` exists only for internal review documents that the drafter
labels as such.

DELIBERATELY OUT OF SCOPE
-------------------------
* Package passport (``package_check`` in AOS) - deferred to when multi-round deliveries exist.
* Delivery diff (``pkg_diff``) - same reason.
* PDF generation - the appendix is markdown; a hand tool (or the filing builder) renders it.
"""
from __future__ import annotations

import hashlib
import io
import os
import re
import time

from .verdicts import CLEAN, DANGEROUS, UNCHECKABLE, label as verdict_label
from .verify import check, not_own_words, zone_of

__all__ = ["build_appendix", "GROUP_ORDER", "group_of_key", "SIDE_LABEL"]


# The reading order of the appendix. Statutes and regulations first, because that is where a
# filing's rules-of-decision live; agency guidance next; Federal Register and precedent-style
# citations after. The "other" bucket collects addresses the packs recognise but this module
# does not group (state code, court reporter, guidance memoranda without a numbered form).
GROUP_ORDER = (
    ("cfr", "Code of Federal Regulations"),
    ("usc", "United States Code"),
    ("ina", "Immigration and Nationality Act"),
    ("publaw", "Public Laws"),
    ("fr", "Federal Register"),
    ("pm", "USCIS Policy Manual"),
    ("pmnum", "USCIS Policy Memoranda"),
    ("other", "Other authorities"),
)

SIDE_LABEL = {"pro": "For us", "con": "Against us"}

# K224 - where an entry's words were asked. The outcomes, counted in the stats' ``by_binding``.
MATCHED = "MATCHED"                        # the words stand, clean, in the file the entry is bound to
NOT_AT_SOURCE = "NOT_AT_SOURCE"            # bound to a file; the words are not clean there
SUPERSEDED_EDITION = "SUPERSEDED_EDITION"  # the words stand only in an edition the law register marks superseded
SUPERSEDED_NOTICE = "SUPERSEDED_NOTICE"    # the bound file's own text says it was superseded (a stamped memo)
NOT_ON_DISK = "NOT_ON_DISK"                # the file the entry names is not in the library, and nothing else binds
NOT_THIS_ADDRESS = "NOT_THIS_ADDRESS"      # the file the entry names is not a file of the address it cites
NO_ADDRESS = "NO_ADDRESS"                  # the entry cites no rule
UNBOUND = "UNBOUND"                        # guidance (no code address) and no file named

_REASON = {NOT_AT_SOURCE: "NOT IN THE CITED SOURCE", SUPERSEDED_EDITION: "ONLY IN A SUPERSEDED EDITION",
           SUPERSEDED_NOTICE: "THE CITED SOURCE SAYS IT WAS SUPERSEDED",
           NOT_ON_DISK: "THE CITED FILE IS NOT IN THE LIBRARY", NOT_THIS_ADDRESS: "THE CITED FILE IS NOT THIS ADDRESS",
           NO_ADDRESS: "NO ADDRESS", UNBOUND: "NO FILE TO RE-VERIFY IN"}

# K224: USCIS stamps each policy memo the Policy Manual replaced, on the memo itself - «IMPORTANT: This policy memo has
# been partially or fully superseded by the USCIS Policy Manual. Please visit www.uscis.gov/policymanual for current
# policy.» (the shelf's AFM chapter, re-opened K224; «for effective policy» on other stamped memos). Read in the first
# pages, in that sentence's own shape only: a guide that DESCRIBES the stamping («memoranda that have been partially or
# fully superseded ... have been stamped and archived») is no notice.
_NOTICE_HEAD = 8000
_SUPERSEDED_NOTICE_RE = re.compile(
    r"\bthis\s+(?:policy\s+)?memo(?:randum)?\s+has\s+been\s+"
    r"(?:(?:partially|fully)\s+(?:or\s+(?:partially|fully)\s+)?)?superseded\s+by\s+[^.]{2,160}", re.I)
_SHA_RE = re.compile(r"source sha256 ([0-9a-f]{16})", re.I)


def _rel(path, cfg_root):
    try:
        return os.path.relpath(path, cfg_root) if cfg_root else path
    except (TypeError, ValueError):                 # another drive on Windows (E-1098)
        return path


def _on_disk_value(cell):
    """The path an entry's «On disk» cell names - its first backticked token, else the cell; '' for none / TO DO."""
    cell = (cell or "").strip()
    m = re.search(r"`([^`]+)`", cell)
    v = (m.group(1) if m else cell).strip()
    if not v or v.upper().startswith("TO DO") or v in ("-", "—", "–"):
        return ""
    return v


def _files_index(corpus):
    """(normalised full path -> corpus path, normalised file name -> [corpus paths]) for the On disk lookup."""
    full, names = {}, {}
    for p in corpus.paths:
        full[os.path.normcase(os.path.abspath(p))] = p
        names.setdefault(os.path.normcase(os.path.basename(p)), []).append(p)
    return full, names


def _resolve_on_disk(value, cfg_root, full, names):
    """K224: the library file an «On disk» cell names - ``(path, how, why_not)``, how ``"path"`` / ``"name"``.

    ``bank add`` writes the path from the matter root (``os.path.relpath``: backslashes when banked on Windows, read
    here on any system); a hand-written bank often names the bare file. So the path as written (absolute, or from the
    matter root, either slash), then the file NAME when exactly one library file carries it - a file moved inside the
    matter keeps its binding; two files of one name bind neither."""
    v = value.replace(chr(92), "/")
    absolute = os.path.isabs(v) or re.match(r"^[A-Za-z]:/", v)
    tries = [v] if absolute else ([os.path.join(cfg_root, v)] if cfg_root else [])
    for t in tries:
        hit = full.get(os.path.normcase(os.path.abspath(t)))
        if hit:
            return hit, "path", ""
    hits = names.get(os.path.normcase(v.rstrip("/").rsplit("/", 1)[-1]), [])
    if len(hits) == 1:
        return hits[0], "name", ""
    if len(hits) > 1:
        return None, "", "%d library files carry that file name - the cell must name one by its path" % len(hits)
    if any(os.path.isfile(t) for t in tries):
        return None, "", "it is on disk but not read into the library (`krokai library` says why)"
    return None, "", "no file of the library has that path or that name"


def _binding(entry, corpus, packs, keymap, cfg_root, full, names):
    """K224: the file(s) an entry's words are asked in. A dict: ``bound`` (corpus paths; [] when nothing binds), ``by``
    (``"on_disk"`` / ``"address"``), ``outcome`` (a no-binding outcome, else None), ``why``, ``cell`` (the On disk value),
    ``how`` (``"path"`` / ``"name"``), ``current`` (the address's files the law register does not mark superseded),
    ``labels``. The address layer (``KeyMap``) is soft by design, so it only CONFIRMS that the cell and the address
    agree - it never chooses the file while the entry names one."""
    address = (entry.get("address") or "").strip()
    cell = _on_disk_value(entry.get("on_disk"))
    out = {"bound": [], "by": None, "outcome": None, "why": "", "cell": cell, "how": "", "current": [], "labels": ""}
    if not address or address.upper().startswith("TO DO"):
        out.update(outcome=NO_ADDRESS, why="the entry cites no rule - the appendix lists rules, and this entry stands "
                   "under none")
        return out
    keys = packs.keys([address]) if packs is not None else set()
    addr_all = sorted({p for k in keys for p in keymap.resolve(k)}) if keys and keymap is not None else []
    out["current"] = [p for p in addr_all if not corpus.is_superseded(p)]
    out["labels"] = "; ".join(sorted(packs.label(k) for k in keys)) if keys else address
    path, how, why_not = None, "", ""
    if cell:
        path, how, why_not = _resolve_on_disk(cell, cfg_root, full, names)
    if path:
        if keys and path not in addr_all:
            out.update(outcome=NOT_THIS_ADDRESS, why="the file the entry names, `%s`, is not a file of %s - neither its "
                       "name nor its text says it is that rule, so its words cannot stand for it" % (cell, out["labels"]))
            return out
        out.update(bound=[path], by="on_disk", how=how)
        return out
    gone = ("the file the entry names, `%s`: %s" % (cell, why_not)) if cell else "the entry names no file on disk"
    if not keys:
        out.update(outcome=NOT_ON_DISK if cell else UNBOUND,
                   why="%s - and guidance has no code address to find its file by" % gone)
        return out
    bound = out["current"] or addr_all
    if not bound:
        out.update(outcome=NOT_ON_DISK, why="%s - and no file of %s is in the library" % (gone, out["labels"]))
        return out
    out.update(bound=bound, by="address", why=gone)
    return out


def _at_binding(q, b, corpus, cfg_root):
    """K224: ``check`` asked IN the bound file(s) - ``corpus.only(bound)``, every verdict question unchanged. The edition
    question is asked here (``Corpus.only`` clears the register's marks): a superseded binding is followed to the
    address's edition in force; words found only in the old edition are SUPERSEDED_EDITION. Returns a dict: ``outcome``,
    ``verdict`` / ``where`` / ``detail`` at the binding (None when nothing binds), ``by``, ``notes``, ``old`` (the
    superseded file(s) the entry was bound to), ``notice`` (a stamped memo's own words)."""
    r = {"outcome": b["outcome"], "verdict": None, "where": None, "detail": "", "by": b["by"], "notes": [],
         "old": [], "notice": ""}
    if b["outcome"]:
        return r
    bound = b["bound"]
    if all(corpus.is_superseded(p) for p in bound):
        r["old"] = bound
        cur = [p for p in b["current"] if p not in bound]
        if cur:
            vc, wc, dc = check(q, corpus.only(cur))
            if vc in CLEAN:
                r.update(verdict=vc, where=wc, detail=dc, by="address")
                r["notes"].append("banked from an edition the law register marks SUPERSEDED (`%s`); the words stand in "
                                  "the edition in force, and the entry is bound to it" % _rel(bound[0], cfg_root))
                return _notice(r, corpus)
        vo, wo, do = check(q, corpus.only(bound))
        r.update(verdict=vo, where=wo, detail=do, outcome=SUPERSEDED_EDITION if vo in CLEAN else NOT_AT_SOURCE)
        return r
    vb, wb, db = check(q, corpus.only(bound))
    r.update(verdict=vb, where=wb, detail=db)
    if vb not in CLEAN:
        r["outcome"] = NOT_AT_SOURCE
        return r
    return _notice(r, corpus)


def _notice(r, corpus):
    """The words stand at the binding: MATCHED - unless the file's own first pages say it was superseded."""
    try:
        head = corpus.text_of(r["where"])[:_NOTICE_HEAD] if r["where"] else ""
    except (KeyError, ValueError):
        head = ""
    m = _SUPERSEDED_NOTICE_RE.search(head or "")
    if m:
        r.update(outcome=SUPERSEDED_NOTICE, notice=" ".join(m.group(0).split()))
    else:
        r["outcome"] = MATCHED
    return r


def _sha_note(entry, where):
    """K224 (guidance): the Verified cell's «source sha256» against the file now - a note, never a verdict."""
    m = _SHA_RE.search(entry.get("verified") or "")
    if not m or not where:
        return ""
    try:
        with open(where, "rb") as fh:
            now = hashlib.sha256(fh.read()).hexdigest()[:16]
    except OSError:
        return ""
    if now.lower() == m.group(1).lower():
        return ""
    return "the file changed since banking (source sha256 %s -> %s); the words still stand in it" % (m.group(1), now)


def group_of_key(key):
    """Which appendix group a coverage key belongs to. Unknown kinds and empty keys land in
    ``other`` - never dropped, because an entry with an unrecognised address still belongs in
    the appendix under something rather than nowhere.
    """
    if not key:
        return "other"
    kind = key[0] if isinstance(key, tuple) else "other"
    for k, _l in GROUP_ORDER:
        if kind == k:
            return k
    return "other"


def _entry_group(entry, packs):
    """Best group for a banked entry. Uses the coverage extractor's fine keys first (they
    carry the kind we group by), falls back to `other` if none parses.

    The packs argument is present so a future refinement can consult it; the current code
    uses the entry's `addr_keys` (already populated by `coverage.parse_bank_entries`).
    """
    if not entry.get("addr_keys"):
        return "other"
    # Prefer the most specific narrow key: if the entry has both a coarse `(cfr, 8, 214)`
    # and a fine `(cfr, 8, 214, 2, f)`, the fine one wins - same subitem depth the reader
    # sees at the bottom of the section header.
    keys = sorted(entry["addr_keys"], key=lambda k: (-len(k), k))
    return group_of_key(keys[0])


def _format_entry_included(entry, verdict, where, detail, cfg_root, info=None):
    """The markdown block for one INCLUDED entry (K224: ``info`` - the binding - adds how it was bound).

    Format is stable so downstream tools (a filing builder, a diff of appendices between
    rounds) can parse it back if needed. Fields that were unset in the bank are elided rather
    than rendered as `TO DO`: the appendix is what the filing carries, and a `TO DO` in a
    filing reads as an oversight.
    """
    lines = []
    lines.append("")
    lines.append("### %s%s%s" % (
        entry.get("id") or "§?",
        " " + entry.get("claim") if entry.get("claim") else "",
        "",
    ))
    lines.append("")
    quote = (entry.get("quote") or "").strip()
    if quote:
        # Fold multi-line quotes into one blockquote block; a reader looking at the appendix
        # sees the quotation as one visual unit rather than as several `>` runs.
        lines.append("> %s" % quote)
        lines.append("")
    lines.append("**Address**: %s" % (entry.get("address") or "(no address recorded)"))
    if where:
        try:
            rel = os.path.relpath(where, cfg_root)
        except (TypeError, ValueError):
            rel = where
        lines.append("**On disk**: `%s`" % rel)
    lines.append("**Verified**: %s (fresh, %s)" % (
        verdict_label(verdict).upper(),
        time.strftime("%Y-%m-%d"),
    ))
    if info:
        b, r = info["b"], info["r"]
        if b["by"] == "address":
            lines.append("**Bound by**: the address, not a named file - %s; re-verified in the address's file(s) in "
                         "force, a weaker binding than the file the entry was sliced from" % b["why"])
        elif b["how"] == "name" and "/" in b["cell"].replace(chr(92), "/"):
            lines.append("**Note**: the bank's On disk cell names `%s`; that path is gone, and the one library file "
                         "of that name was used" % b["cell"])
        for n in r["notes"] + [_sha_note(entry, where)]:
            if n:
                lines.append("**Note**: %s" % n)
    if detail:
        lines.append("**Note**: %s" % detail[:400])
    if entry.get("not_proved"):
        lines.append("**What this does NOT prove**: %s" % entry["not_proved"])
    lines.append("")
    return "\n".join(lines)


def _format_entry_excluded(entry, verdict, where, detail, cfg_root, info=None):
    """The markdown block for one EXCLUDED entry.

    Loud on purpose. The exclusion section exists to be READ, and reading requires that the
    reader sees WHY - the verdict is called out with its heading, and the six-causes ladder is
    referenced (not restated - the referenced ladder is `krokai quote`'s output for this exact
    quotation, and re-printing it here would be a second home for the same content).
    """
    lines = []
    lines.append("")
    lines.append("### %s%s  🔴 EXCLUDED: %s" % (
        entry.get("id") or "§?",
        " " + entry.get("claim") if entry.get("claim") else "",
        verdict_label(verdict).upper(),
    ))
    lines.append("")
    quote = (entry.get("quote") or "").strip()
    if quote:
        lines.append("> %s" % quote[:600])
        if len(quote) > 600:
            lines.append(">")
            lines.append("> ...quotation truncated for the excluded section (%d chars total)"
                         % len(quote))
        lines.append("")
    lines.append("**Address**: %s" % (entry.get("address") or "(no address recorded)"))
    if where:
        try:
            rel = os.path.relpath(where, cfg_root)
        except (TypeError, ValueError):
            rel = where
        lines.append("**Located in**: `%s`" % rel)
    lines.append("**Fresh verdict**: %s" % verdict_label(verdict).upper())
    if detail:
        lines.append("**Detail**: %s" % detail[:400])
    if info:                                        # K224: what the file the entry cites says
        b, r = info["b"], info["r"]
        if r["verdict"] is not None:
            lines.append("**At the cited source**: %s in %s" % (verdict_label(r["verdict"]).upper(), ", ".join(
                "`%s`" % _rel(p, cfg_root) for p in (r["old"] or b["bound"])[:3])))
        else:
            lines.append("**Cited source**: none - %s" % b["why"])
    lines.append("")
    lines.append("🔴 This entry did NOT reach the appendix. Options:")
    lines.append("   1. `krokai quote \"<the quotation>\"` to see the six causes of a false "
                 "NOT_FOUND")
    lines.append("   2. `krokai library --suggest-fetches` may name a download command for the "
                 "missing source")
    lines.append("   3. If the entry is stale, amend it in the bank")
    lines.append("")
    return "\n".join(lines)


def _format_entry_not_own(entry, verdict, where, whose, cfg_root):
    """K108 - the block for an entry whose words are in the source but not shown to be the authority's own (a
    separate opinion, the headnote, a recital - `verify.not_own_words`). Never «Verified: <flag>»: that line is how the
    filed appendix used to present a dissent's words as verified authority, with the drafter's note inside it."""
    lines = ["", "### %s%s  🔴 EXCLUDED: NOT THE AUTHORITY'S OWN WORDS" % (
        entry.get("id") or "§?", " " + entry.get("claim") if entry.get("claim") else ""), ""]
    quote = (entry.get("quote") or "").strip()
    if quote:
        lines += ["> %s" % quote[:600], ""]
    lines.append("**Address**: %s" % (entry.get("address") or "(no address recorded)"))
    if where:
        try:
            rel = os.path.relpath(where, cfg_root)
        except (TypeError, ValueError):
            rel = where
        lines.append("**Located in**: `%s`" % rel)
    lines.append("**Whose words**: %s" % whose["whose"])
    lines.append("**In the source**: yes - %s (fresh, %s); being in the source does not make them the authority's"
                 % (verdict_label(verdict).upper(), time.strftime("%Y-%m-%d")))
    lines += ["", "🔴 This entry did NOT reach the appendix, which lists the authority's own words. Options:",
              "   1. Bank the authority's own words instead - the opinion's sentence, the rule's text",
              "   2. If the filing quotes these words, it says whose they are where it quotes them", ""]
    return "\n".join(lines)


def _format_entry_not_at_source(entry, info, cfg_root):
    """K224 - the block for an entry whose words are not at the file it cites, or whose cited file cannot stand for it.
    Two facts side by side: what the cited file says, and where in the library the words stand («Text»)."""
    b, r = info["b"], info["r"]
    v, where, _d = info["text"]
    outcome = r["outcome"]
    today = time.strftime("%Y-%m-%d")
    lines = ["", "### %s%s  🔴 EXCLUDED: %s" % (entry.get("id") or "§?", " " + entry.get("claim") if entry.get("claim")
                                                else "", _REASON.get(outcome, outcome)), ""]
    quote = (entry.get("quote") or "").strip()
    if quote:
        lines += ["> %s" % quote[:600], ""]
    lines.append("**Address**: %s" % (entry.get("address") or "(no address recorded)"))
    cited = r["old"] or b["bound"]
    if cited:
        lines.append("**Cited source**: %s%s (%s)" % (", ".join("`%s`" % _rel(p, cfg_root) for p in cited[:3]),
                                                      " + %d more" % (len(cited) - 3) if len(cited) > 3 else "",
                                                      "the bank's On disk cell" if b["by"] == "on_disk" else
                                                      "the address's files - %s" % b["why"]))
    else:
        lines.append("**Cited source**: %s" % ("`%s` (the bank's On disk cell)" % b["cell"] if b["cell"] else "none"))
    if r["verdict"] is not None:
        lines.append("**At the cited source**: %s (fresh, %s)%s" % (
            verdict_label(r["verdict"]).upper(), today,
            " - %s" % r["detail"][:300] if r["detail"] and r["verdict"] not in CLEAN else ""))
    if where:
        lines.append("**Text**: %s in `%s`%s" % (verdict_label(v).upper(), _rel(where, cfg_root),
                                                " - the words stand in another document than the one this entry cites"
                                                if v in CLEAN and where not in cited else ""))
    else:
        lines.append("**Text**: %s - in no file of the library" % verdict_label(v).upper())
    if outcome == NOT_AT_SOURCE:
        why = ("the words are not in the file this entry cites. An amended rule's old words often survive in a Federal "
               "Register rule, an agency reprint or a manual; the appendix lists the words of the rule cited, never "
               "words found somewhere in the library")
        opts = ["If the rule was amended, bank its current wording - re-run the entry's «How to re-check» command "
                "against the current file",
                "If the file moved or was renamed, correct the entry's On disk cell",
                "`krokai quote \"<the quotation>\"` names every file the words stand in"]
    elif outcome == SUPERSEDED_EDITION:
        cur = [p for p in b["current"] if p not in cited]
        why = ("the words stand only in an edition the law register marks SUPERSEDED%s. The appendix lists the rules "
               "in force and does not decide which edition governs a filing: an amendment can apply only to filings "
               "postmarked on or after its effective date, so a pending filing may still rest on the older wording"
               % ("; the edition in force (%s) does not hold them" % ", ".join("`%s`" % _rel(p, cfg_root) for p in cur[:3])
                  if cur else "; no edition in force of this address is in the library"))
        opts = ["Bank the wording of the edition in force (`krokai bank add` against the current file)",
                "If the filing must rest on the older edition, cite that edition by its own date where the filing "
                "quotes it - this appendix lists only the edition in force"]
    elif outcome == SUPERSEDED_NOTICE:
        why = ("the cited file says so in its own words: «%s». The publisher's notice outranks the bank's record of "
               "where the words came from" % r["notice"])
        opts = ["Find the rule that replaced it in the document the notice names (for a USCIS memo, the Policy "
                "Manual) and bank that wording",
                "If the filing cites this document as history, it says so where it quotes it"]
    else:
        why = b["why"]
        opts = {NOT_ON_DISK: ["Bring the file back (`krokai library --suggest-fetches`), or correct the entry's On disk "
                              "cell to the file's path in the library"],
                NOT_THIS_ADDRESS: ["Correct the address to the rule the file is, or the On disk cell to the rule's own "
                                   "file"],
                NO_ADDRESS: ["Add the rule's address to the entry"],
                UNBOUND: ["Name the file the words were taken from in the entry's On disk cell (`krokai bank add "
                          "--kind guidance --file <path>` writes it)"]}.get(outcome, [])
    lines.append("**Why excluded**: %s" % why)
    lines += ["", "🔴 This entry did NOT reach the appendix. Options:"]
    lines += ["   %d. %s" % (k, t) for k, t in enumerate(opts, 1)] + [""]
    return "\n".join(lines)


def build_appendix(bank_files, corpus, packs, cfg=None, side="pro", printer=print):
    """Build a markdown legal appendix from one or more bank files.

    Every entry runs a FRESH ``check()`` at build time. Included entries are grouped by kind;
    excluded entries are listed in their own section with the fresh verdict.

    Returns ``(markdown_text, stats_dict)`` - the stats hold counts by verdict and by group,
    plus the timestamp of the build. Callers (the CLI, a hook, a report) use the stats for
    the summary line; the markdown is what gets written to disk.
    """
    from .coverage import parse_bank_entries

    # Read the bank files. A missing file is loud - the caller passed a path, so refusing to
    # find it means telling the caller which one, not silently building from the others.
    all_entries = []
    files_read = []
    for bp in bank_files:
        if not os.path.isfile(bp):
            printer("🔴 not a file: %s" % bp)
            return None, {"error": "bank file missing", "path": bp}
        text = io.open(bp, encoding="utf-8", errors="replace").read()
        parsed = parse_bank_entries(text)
        all_entries.extend(parsed)
        files_read.append((bp, len(parsed)))

    if not all_entries:
        printer("🔴 the bank(s) hold no entries - nothing to build.")
        return None, {"error": "no entries", "files": files_read}

    # Filter by side. Default 'pro' is the appendix that goes in the filing; 'con' is for a
    # standalone review document that names its own audience.
    if side not in ("pro", "con", "any"):
        printer("🔴 unknown side: %r (want pro|con|any)" % side)
        return None, {"error": "bad side", "side": side}
    if side == "any":
        entries = all_entries
    else:
        entries = [e for e in all_entries if e.get("side") == side]

    if not entries:
        printer("🔴 no bank entries on side=%s. Nothing to build." % side)
        return None, {"error": "no side entries", "side": side,
                      "total": len(all_entries)}

    cfg_root = getattr(cfg, "root", "") if cfg is not None else ""

    # Fresh verification. Every entry, no cache. 🔴 K224: asked IN the file the entry cites (`_binding`, `_at_binding`);
    # the whole library's verdict stays the second fact and the `by_verdict` count.
    from .address import KeyMap
    full, names = _files_index(corpus)
    keymap = KeyMap(corpus, packs) if packs is not None else None
    included = []
    excluded = []
    not_own = []
    not_at = []
    by_verdict, by_binding, bound_by = {}, {}, {}
    for e in entries:
        q = (e.get("quote") or "").strip()
        if not q:
            # An entry with no quotation cannot be verified - and cannot go into an appendix
            # either. Loud in the excluded section: an addressless quotationless entry is a
            # rot indicator, not a valid row.
            v, where, detail = "NOT_FOUND", None, "the bank entry has no quotation body"
            by_verdict[v] = by_verdict.get(v, 0) + 1
            excluded.append((e, v, where, detail, None))
            continue
        v, where, detail = check(q, corpus)
        by_verdict[v] = by_verdict.get(v, 0) + 1
        b = _binding(e, corpus, packs, keymap, cfg_root, full, names)
        r = _at_binding(q, b, corpus, cfg_root)
        by_binding[r["outcome"]] = by_binding.get(r["outcome"], 0) + 1
        if not b["outcome"]:
            bound_by[r["by"]] = bound_by.get(r["by"], 0) + 1
        info = {"b": b, "r": r, "text": (v, where, detail)}
        if r["outcome"] == MATCHED:
            # 🔴 K108: a clean verdict says the words are IN the source; the appendix lists the authority's OWN words.
            # A separate opinion, the headnote or a recital is named and excluded - asked fresh, like the verdict (the
            # zone of the file the words were found in, at the binding), never read from what the bank recorded.
            vb, wb, db = r["verdict"], r["where"], r["detail"]
            whose = not_own_words(vb, db, zone_of(q, wb, corpus))
            if whose:
                not_own.append((e, vb, wb, whose))
            else:
                included.append((e, vb, wb, db, info))
        elif r["outcome"] in (SUPERSEDED_EDITION, SUPERSEDED_NOTICE) or v in CLEAN:
            not_at.append((e, info))                # the words stand somewhere; the cited file cannot carry them
        else:
            excluded.append((e, v, where, detail, info))

    # Group INCLUDED entries by kind. Every group present in the data appears; empty groups
    # stay hidden - a section header with "no entries" is noise.
    by_group = {}
    for row in included:
        g = _entry_group(row[0], packs)
        by_group.setdefault(g, []).append(row)

    # ------------- build the markdown ---------------------------------------------------
    when = time.strftime("%Y-%m-%d %H:%M")
    out = []
    out.append("# Legal appendix")
    out.append("")
    out.append("Built %s from %s bank entr%s (side=%s). Every quotation was re-verified "
               "against the corpus at build time, in the file the entry cites - its On disk cell, else the "
               "current files of its address - never wherever else the words happen to stand." % (
                   when,
                   len(entries),
                   "y" if len(entries) == 1 else "ies",
                   side,
               ))
    out.append("")
    src_names = ", ".join("`%s`" % os.path.basename(p) for p, _ in files_read)
    out.append("**Source bank(s)**: %s" % src_names)
    parts = (["not the authority's own words: %d" % len(not_own)] if not_own else []) + (
        ["not in the cited source: %d" % len(not_at)] if not_at else [])
    out.append("**Included**: %d · **Excluded**: %d%s · **Corpus files**: %d"
               % (len(included), len(excluded) + len(not_own) + len(not_at),
                  " (%s)" % ", ".join(parts) if parts else "", len(corpus.paths)))
    by_addr = sum(1 for row in included if row[4]["b"]["by"] == "address")
    if by_addr:
        out.append("🟡 %d included entr%s bound by the address only - the entry names no usable file on disk; "
                   "see «Bound by» on each." % (by_addr, "y is" if by_addr == 1 else "ies are"))
    out.append("")
    out.append("🔴 EVERY REBUILD RE-RUNS `check` ON EVERY ENTRY. If a rule was revised, a "
               "source was re-fetched, or a file moved since the last build, this appendix "
               "reflects it - the previous build does not.")
    out.append("")
    out.append("---")
    out.append("")

    if not included:
        out.append("## No entries reached the appendix")
        out.append("")
        out.append("🔴 Every %s entry was excluded by fresh verification. See the excluded "
                   "section below for the fresh verdicts and the six causes of a false "
                   "NOT_FOUND." % SIDE_LABEL.get(side, side))
        out.append("")
    else:
        # In `GROUP_ORDER` order, then whatever groups are left over (defensive: a future
        # kind added to `coverage` before this module gets its row still surfaces).
        seen_groups = set()
        for group_key, group_label in GROUP_ORDER:
            rows = by_group.get(group_key)
            if not rows:
                continue
            seen_groups.add(group_key)
            out.append("## %s" % group_label)
            out.append("")
            for e, v, where, detail, info in rows:
                out.append(_format_entry_included(e, v, where, detail, cfg_root, info))
        for group_key in sorted(by_group.keys()):
            if group_key in seen_groups:
                continue
            rows = by_group[group_key]
            out.append("## Other (%s)" % group_key)
            out.append("")
            for e, v, where, detail, info in rows:
                out.append(_format_entry_included(e, v, where, detail, cfg_root, info))

    if excluded:
        out.append("")
        out.append("---")
        out.append("")
        out.append("## 🔴 Excluded from build (%d)" % len(excluded))
        out.append("")
        out.append("These entries did NOT reach the appendix because fresh verification "
                   "against the current corpus did not return a clean verdict. Read them - a "
                   "silently-dropped bank entry is how a filing loses ground it meant to "
                   "stand on.")
        out.append("")
        for e, v, where, detail, info in excluded:
            out.append(_format_entry_excluded(e, v, where, detail, cfg_root, info))

    if not_at:
        out.append("")
        out.append("---")
        out.append("")
        out.append("## 🔴 Not in the cited source - excluded (%d)" % len(not_at))
        out.append("")
        out.append("These entries were re-verified in the file each one cites - its On disk cell, else the current files "
                   "of its address - and the words are not there, or the cited file cannot stand for the entry: "
                   "another rule's file, an edition the law register marks superseded, a document whose own text says "
                   "it was superseded, or no file at all. «Text» says where the words stand in the library instead. "
                   "An amended rule's old words often survive in a Federal Register rule, an agency reprint or a "
                   "manual; the appendix lists the words of the rule cited. Read them before the appendix is filed.")
        out.append("")
        for e, info in not_at:
            out.append(_format_entry_not_at_source(e, info, cfg_root))

    if not_own:
        out.append("")
        out.append("---")
        out.append("")
        out.append("## 🔴 Not the authority's own words - excluded (%d)" % len(not_own))
        out.append("")
        out.append("These entries are in their source, but the words are not the authority's own: a separate "
                   "opinion (a dissent or a concurrence), the headnote added when a decision was published, or a "
                   "passage where the source recites a commenter or a party. An appendix of the rules the filing "
                   "rests on does not carry them as the authority's words. Read them before the appendix is filed.")
        out.append("")
        for e, v, where, whose in not_own:
            out.append(_format_entry_not_own(e, v, where, whose, cfg_root))

    kinds = {}
    for _e, _v, _w, whose in not_own:
        kinds[whose["kind"]] = kinds.get(whose["kind"], 0) + 1
    stats = {
        "included": len(included),
        # K108: an entry whose words are not the authority's own is excluded too - `appendix --strict` exits 1 on it
        "excluded": len(excluded) + len(not_own) + len(not_at),
        "not_own": len(not_own),
        "not_own_kinds": kinds,
        # K224: excluded by the file the entry cites (the «Not in the cited source» section); every outcome of the
        # binding question, and how the bound entries were bound. `by_verdict` stays the whole library's text verdict.
        "not_at_source": len(not_at),
        "by_binding": by_binding,
        "bound_by": bound_by,
        "by_verdict": by_verdict,
        "by_group": {k: len(v) for k, v in by_group.items()},
        "side": side,
        "files_read": [{"path": p, "entries": n} for p, n in files_read],
        "total_entries_on_side": len(entries),
        "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    return "\n".join(out) + "\n", stats
