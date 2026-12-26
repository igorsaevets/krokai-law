# -*- coding: utf-8 -*-
"""The whole-matter pass: every quotation in everything you wrote, against every source you have.

TIERS, AND WHY THE NUMBERS ARE REPORTED SEPARATELY
---------------------------------------------------
Your own writing is not one pile. What gets filed and what sits in a research note fail at
different costs, and mixing them corrupts the number in both directions.

Measured, and this is not a hypothetical: an archived copy of **this tool's own report** had been
filed into a drafts folder. It was therefore re-verifying its own output, and **1 443 of 1 606
misses came from that single file**. The overall figure was meaningless and looked alarming; the
figure for the documents that actually mattered was fine.

So tool output and reviewer answers get their own tier D. They are still checked - a reviewer's
invented quotation is worth catching - but they never pollute the count for tier A.

🔴 A SENTINEL, NOT A NAME PATTERN
-----------------------------------
Tier D was first detected by filename. One hour later this tool's own report went back into tier C,
because it had been archived under a title the pattern did not know. A rule based on names cannot
keep up with names. So the generator **stamps what it writes** and the walker reads the stamp.
"""
from __future__ import annotations

import bisect
import collections
import contextlib
import io
import json
import os
import re
import time

from . import __version__
from . import address as addr_mod
from . import aao as aao_mod
from . import courtlistener as cl_mod
from . import decision as decision_mod
from . import resultjson                                          # K400: the result.json contract
from . import eoir as eoir_mod
from . import evidence as ev_mod
from . import exhibit_figures as exf_mod
from . import exhibit_quote as exq_mod
from . import exhibit_stages as exs_mod
from . import facts as facts_mod
from . import salary as sal_mod
from . import letters as let_mod
from . import letter_register as lreg_mod                         # K380c2: the support-letters register
from . import seen as seen_mod                                     # K405c / K405c2: what krokai SAW beside the decision
from . import decision_register as DR                              # K405d: what a person TOLD krokai, beside it
from . import signer as signer_mod                                 # K405f: the signer's page, under filing
from .citations import load_packs, available_packs, PackSet
from .corpus import Corpus, walk, corpus_for   # K194b: the corpus constructor lives in `corpus` now
from .extract import quote_places, citation_sites, not_examined, _alnum_projection, _occurrences, _PARA_BREAK
from .extract import speaking_places                                # K328: D-tier, one home
from . import pincite as pin_mod
from . import pmhistory as pmh_mod
from . import subsections as sub_mod
from . import currency as cur_mod
from . import dates as dates_mod                                  # K414: a law file's download record
from .readers import read_any, unread_reason, WORD_XML_EXT, OCR_CHECK, ocr_pages_cell, ocr_label, PICTURE_ADVICE, picture_pages_cell, OCR_HOW, ENGINE_LOG_FILE
from .verdicts import ORDER, DANGEROUS, CLEAN, UNCHECKABLE, MEANING, MARK, label, meaning
from .verify import check, copies_check, left_out, page_of, split_join, zone_of
from .workspace import blank_block, held_in_letter, note_lines as petition_lines

__all__ = ["scan_matter", "write_report", "print_not_examined", "print_markers", "draft_docs",
           "print_editions", "editions", "ocr_counts", "copy_counts", "copy_line",
           "SENTINEL", "SENTINELS", "SENTINEL_HEAD"]

# K194 (2026-12-10): the tool-output stamp and its head window live in `sentinel` - a module that imports nothing - with
# the R77 and rename incidents behind them; re-exported here (`__all__`) for every caller that imports them from `run`.
from .sentinel import SENTINEL, SENTINEL_HEAD, SENTINELS, QUOTED_IS_DATA, REPORT_IS_RECORD
# K194 (2026-12-10): which files are drafts and how one is read live in `drafts` - TARGET_EXT, WALK_EXT, TIER_D, the
# K109 reader, the tool-output test, the K225 / K266b walk - with their incidents; re-exported here under the old
# names. K109: OTHER_DOC_EXT are documents a drafter may file that `check` does not read at all (scan_matter says why
# they stay out of the exit code); the rest of that incident stands beside `drafts.WALK_EXT`.
from .drafts import (TARGET_EXT, WALK_EXT, OTHER_DOC_EXT, TIER_D, read_draft as _read_draft,  # noqa: E402
                     is_tool_output as _is_tool_output, iter_drafts)
FORMAT_WHY = ("`check` does not read %s files - if you file this one, its quotations were never checked: keep the "
              "text you file as .docx, .md or .txt in the drafts folder")

def empty_lines(corpus, cfg):
    """The «corpus is EMPTY» block - one text for `check` and `quote` (K089b: `quote` gave a verdict on 0 files).

    🔴 K053: until the library index left the corpus, this block never printed on a matter `init` made - the index alone
    kept the corpus non-empty, and with nothing downloaded every quotation came back NOT FOUND against it. Now it prints
    there, and «a path problem» is half the story: what was left out is named, with why. 🔴 K089b: and when the files
    ARE on disk but this install could not read them (a bare `pip install krokai` has no PDF engine and no `mammoth`),
    «a path problem» sent the user to check a path that was right - each unread file is named with its one command."""
    nr = corpus.not_read() if hasattr(corpus, "not_read") else []
    if nr:
        out = ["\n🔴 The corpus is EMPTY: %d source file(s) are on disk, but this install could not read them - every "
               "quotation would come back NOT FOUND, the shape a fabrication makes, for words that may stand there. No "
               "verdict is given; make them readable and run again." % len(nr)]
        for d in nr[:10]:
            out += ["   not read: %s %s" % (_rel_to(d["path"], cfg.root), d["why"]), "      %s" % d["do"]]
        if len(nr) > 10:
            out.append("   ... and %d more not read" % (len(nr) - 10))
    elif any(kind == "sources" for kind, _p in cfg.missing_paths()):
        out = ["\n🔴 The corpus is EMPTY. Every quotation will come back NOT FOUND, which looks "
               "like catastrophe and is really a path problem."]
    else:
        # 🔴 K398 (2026-12-16, f52 section 3.1): every sources folder is there and holds no law file - the state of every
        # new matter, and of every petition matter's first `check` (phase 8 puts evidence before law). «a path problem»
        # sent an agent to check a path that was right; the law is what is missing.
        out = ["\n🔴 The corpus is EMPTY: no law file on disk yet - nothing was compared. Every quotation would come back "
               "NOT FOUND, the shape a fabrication makes, for words that may well stand in the law you have not "
               "downloaded."]
    out.append("   sources configured: %s" % ", ".join(cfg["sources"]))
    for kind, p in cfg.missing_paths():
        out.append("   missing %s folder: %s" % (kind, p))
    dwhy = getattr(corpus, "derived_why", {})
    for p in corpus.excluded_derived[:10]:
        out.append("   left out: %s - %s" % (_rel_to(p, cfg.root), dwhy.get(p, "")))
    if len(corpus.excluded_derived) > 10:
        out.append("   ... and %d more left out" % (len(corpus.excluded_derived) - 10))
    return out


def _salary_guide(cfg):
    """K439u (K439t2 D9 b): the salary criterion's guide of the petition workspace's category (`salary.guide_of`) - an
    O-1 or an EB-2 matter was sent to F.2 and to EB-1A's AAO decisions. None with no workspace: the salary lines then
    name F.2 and say which guide the other categories read."""
    try:
        from . import workspace as W
        from .petitions import load as load_category
        ws = W.workspace_dir(cfg)
        if not (ws and os.path.isfile(os.path.join(ws, W.MANIFEST))):
            return None
        m, _probs = W.load_manifest(cfg, ws)
        cat = (m or {}).get("category")
        return sal_mod.guide_of(load_category(cat)) if cat else None
    except Exception:                                                  # noqa: BLE001 - the guide line only; its pin
        return None                                                    # asserts an O-1 workspace's M.4 line


def _territory_slots():
    """K439x2b (K439x2 E13): the «criterion/slot» names whose slot data declares a text attribute «territory», read from
    every shipped category (`slots.territory_slots`: the data decides, never a criterion id) - the fact pass sets them
    beside a sentence part's «worldwide». An empty set when the data cannot be read: the line is then silent."""
    try:
        from . import slots as S
        from .petitions import available, load as load_category
        return S.territory_slots([load_category(c) for c in available()])
    except Exception:                                                  # noqa: BLE001 - the territory line only; its pin
        return set()                                                   # asserts the line through `check`


def empty_tail(cfg):
    """K398: what `check` prints after the EMPTY block - its first line promised «the decision and what to do stand at
    the END of this output», and the run stopped with neither. 🔴 f52 section 3.1 (the K397 sandbox): a petition matter
    with exhibits and a section but no law file read «a path problem» and the configured folder - not which law its
    category needs, not the command that fetches it, not that the exhibits were asked nothing. Now: the law a petition
    workspace's category cites, each with its fetch line (the commands `petition status <criterion>` prints); what the
    exhibits on disk wait for; then the decision line and what to do, last, where a `tail` reader looks. Nothing is
    graded here: no verdict without law (the exit code stays 2 - nothing was graded)."""
    out = []
    cat = None
    try:
        from . import workspace as W
        ws = W.workspace_dir(cfg)
        if ws and os.path.isfile(os.path.join(ws, W.MANIFEST)):
            m, _probs = W.load_manifest(cfg, ws)
            cat = (m or {}).get("category")
    except Exception:                                                  # noqa: BLE001 - a listing only
        cat = None
    if cat:
        try:
            from .address import KeyMap
            from .petitions import load as load_category, sources
            packs = load_packs(cfg["citation_packs"])
            corpus = corpus_for(cfg, quiet=True)
            lines = []
            for s, files, sug in sources(load_category(cat), packs, KeyMap(corpus, packs), cfg.root):
                if not files and sug is not None:
                    lines.append("   %s  (%s)" % (sug.command or sug.note, s))
            if lines:
                out.append("\nthe law the %s petition cites - fetch it, then run `krokai check` again:" % cat)
                out += lines[:12]
                if len(lines) > 12:
                    out.append("   ... and %d more - `krokai petition status <criterion>` names them" % (len(lines) - 12))
        except Exception as exc:                                       # noqa: BLE001 - a listing only
            out.append("\nthe law the %s petition cites could not be listed (%s) - `krokai petition status <criterion>` "
                       "names it" % (cat, type(exc).__name__))
    nex = 0
    for d in cfg["exhibits"] or ():
        if d and os.path.isdir(cfg.abs(d)):
            nex += sum(len(fs) for _r, _ds, fs in os.walk(cfg.abs(d)))
    if nex:
        out.append("evidence: %d exhibit file(s) on disk - nothing in them was compared either: a quotation of an "
                   "exhibit is asked of its own exhibit once a law file is on disk (`check --filing`); `krokai "
                   "check-exhibits` cross-checks the exhibit ids now, without law." % nex)
    out.append("\ndecision - nothing graded: the corpus holds no law file, so no quotation was compared (exit 2, "
               "whatever the profile)")
    out.append("what to do - %s, then `krokai check` again." % (
        "fetch the law above" if cat else "put the law you cite into %s (`krokai fetch`, `krokai intake`)"
        % ", ".join(cfg["sources"])))
    return out


# 🔴 K179b: the kind of a NOT_FOUND is read site by site from the reference ATTACHED to the quotation
# (`extract._attachment` - the incident is there) and the worst site names the row, in this order. Before K179b one
# ladder ran over every citation within ±400 characters of every site.
_MISS_ORDER = ("red", "notin", "short", "unattached", "exhibit", "evidentiary")
_UNIT = {"line": "on its own line", "paragraph": "in its paragraph", "lead-in": "in the lead-in before it",
         "under": "at the head of the paragraph under it", "source": "in the source line under it"}   # K184: source


def _legal_class(cites, packs, keymap):
    if not cites:
        return "evidentiary"
    keys = packs.keys(cites)
    # 🔴 K104c: a legal citation that names no document - since K104c the short form «26 I&N Dec. at 890» (its number
    # is a pincite, no longer a first page), a bare «§ 1255», a reporter cite alone - has no key, and «not in the corpus
    # at all» was a claim with nothing looked up behind it.
    if not keys:
        return "short"
    # 🔴 R76 (orgemini37flash): this used to test `c in corpus.joined` - the citation STRING as the drafter formatted
    # it, searched in the source BODY text. Downloads rarely contain their own Bluebook form («8 U.S.C. § 1255(k)» vs
    # a uslm XML), so the 🔴 branch almost never fired and confirmed fabrications drifted into the 🟡 «probably a gap»
    # comfort. The honest question is the keymap's: does any cited key RESOLVE to a file on this disk?
    if any(keymap.resolve(k) for k in keys):
        return "red"
    return "notin"


def unloaded_packs(packs):
    """K192: ``{name: PackSet}`` - every pack this install ships that the matter does not load. A broken or missing pack
    file is skipped: a notice must never stop a check (`load_packs` exits on a missing file)."""
    have = set(getattr(packs, "ids", None) or [])
    out = {}
    for n in available_packs():
        if n in have:
            continue
        try:
            out[n] = load_packs([n])
        except (Exception, SystemExit):                    # noqa: BLE001
            continue
    return out


def _pack_of(cite, unloaded):
    """K192: the first unloaded pack whose shapes read `cite` (a citation string another pack set found)."""
    for n, ps in unloaded.items():
        if ps.find(cite):
            return n
    return None


def packs_not_loaded(docs, unloaded, packs, recs):
    """K192: for each shipped pack the matter does not load - the citations of its kind in the drafts (tiers A-C), and how
    many quotations stand near one (`site["unloaded"]`). `[]` when the matter loads every pack or the drafts cite none.

    🔴 Until K192 a matter `init` made loaded `us-federal` alone, and in a USCIS petition every I&N Dec. and Policy
    Manual citation was a string no pack knew: the quotation beside it got no address, a miss beside it read «evidentiary
    - no legal citation anywhere near it», and nothing said a shipped pack knows that citation. A new matter now loads
    every pack (config.DEFAULT_PACKS); a matter made before keeps its own list, and this is what tells it."""
    out = []
    for n, ps in unloaded.items():
        cites = set()
        for t, _rel, body, _m in docs:
            if t in ("A", "B", "C") and body:
                cites.update(c for c in ps.find(body) if not packs.find(c))
        if not cites:
            continue
        near = sum(1 for rec in recs if any(_pack_of(c, {n: ps}) for s in rec["sites"] for c in s.get("unloaded") or ()))
        out.append({"pack": n, "what": ps.packs[0].name if ps.packs else n, "cites": len(cites),
                    "examples": sorted(cites, key=lambda c: (len(c), c))[:3], "quotations": near})
    return out


def miss_kind(sites, packs, keymap, unloaded=None):
    """The kind of a NOT_FOUND: `(text, the legal citations a 🔴 rests on)`. A site attached to a legal citation (or
    to a law exhibit) runs the legal ladder over THOSE citations; a site attached to an exhibit is evidence; a site
    attached to nothing runs the ladder over its ±400 ring, where a 🔴 becomes «not attached»."""
    best, red = None, []
    for s in sites:
        att = s.get("attached") or {}
        if att.get("to") in ("legal", "law exhibit"):
            cites = att.get("cites") or []
            c = _legal_class(cites, packs, keymap)
        elif att.get("to") == "exhibit":
            c, cites = "exhibit", []
        else:
            cites = [x for x in s.get("far") or () if packs.is_primary(x)]
            c = _legal_class(cites, packs, keymap)
            if c == "red":
                c = "unattached"
        if c == "red":
            red += [x for x in cites if x not in red]
        if best is None or _MISS_ORDER.index(c) < _MISS_ORDER.index(best[0]):
            best = (c, att, cites)
    c, att, cites = best or ("evidentiary", {}, [])
    # 🔴 K192: a citation of a kind this matter's packs do not know (an I&N Dec. decision in a matter that loads
    # us-federal alone) was invisible here - a miss ATTACHED to one read «not attached - 8 CFR … stands near it» (the
    # nearest citation the loaded packs could see), one with only such citations around it «evidentiary - no legal
    # citation anywhere near it». A 🔴 the loaded packs prove stays 🔴.
    ua = [x for s in sites for x in s.get("unloaded_attached") or ()]
    near_u = [x for s in sites for x in s.get("unloaded") or ()]
    if (ua and c != "red") or (near_u and c == "evidentiary"):
        other = ua or near_u
        names = sorted({_pack_of(x, unloaded or {}) or "?" for x in other})
        return ("🟡 %s %s - is of a kind a pack this install ships knows (%s), but this matter does not load it: its "
                "address and kind were not decided. Add %s to «citation_packs» in casefile.json and run again"
                % ("attached to a citation -" if ua else "a citation near it -",
                   "; ".join("«%s»" % x for x in other[:2]), ", ".join(names),
                   " and ".join('"%s"' % n for n in names))), []
    if c == "red":
        return "🔴 legal, and the source IS on this disk", red
    if c == "notin":
        return ("🟡 legal, but the cited authority is not in the corpus at all - probably a gap in the library, not a "
                "fabrication"), []
    if c == "short":
        return ("🟡 legal, but cited only in a form that names no document (a short form «… at P», a bare «§ N» or "
                "reporter cite) - which source it means was not checked; add its full citation"), []
    if c == "unattached":
        on = [x for x in cites if any(keymap.resolve(k) for k in packs.keys([x]))]
        return ("🟡 not attached to any citation - %s (its source IS on this disk) stands near it, but not on its line, "
                "not in its paragraph and not in a lead-in ending in «:», so whether these words quote that law was "
                "not decided: if they do, put the citation right after them; if they quote evidence, put the exhibit "
                "reference after them" % "; ".join(on[:2] or cites[:2])), []
    if c == "exhibit":
        eid = att.get("exhibit") or "?"
        return (decision_mod.EVIDENCE + "attached to Exhibit %s (%s), not to a legal citation: a corpus of law was "
                "never going to contain it. Check it against that exhibit - `krokai facts add --exhibit %s --from "
                "\"<its first words>\" --to \"<its last words>\"` (a dry run: it shows what the exhibit holds between them), or "
                "name the exhibit folder in casefile.json «exhibits» - `check` then asks the words of that exhibit "
                "(K183; never among the sources: evidence there joins the law's corpus and its addresses)"
                % (eid, _UNIT.get(att.get("unit"), "beside it"), eid)), []
    return (decision_mod.EVIDENCE + "no legal citation anywhere near it; a corpus of statutes was never going to "
            "contain this"), []


# 🔴 K222d: an advisory beside the verdicts must never take `check` down with it - K222c's probe crashed `check` on a
# null entry of «exhibits» inside the first exhibit advisory, before any report was written. Each runs through
# `_advisory`: an exception becomes {"error": ...}, the console and REPORT.md say in one line that it could not run.
#
# 🔴 K402 (2026-12-16): THE ADVISORY TABLE. One advisory was wired by hand in seven places of this file - its import, a
# label, its call in `scan_matter`, its result key, `print_summary`, `write_report` and the result.json payload (K397's
# architecture reviews counted them for `letters`) - and the console and REPORT.md mirrored each other by hand: K346 was
# a whole item because one surface lacked what another had, and phase 8 adds about eight more. A row below is one
# advisory: its scan (an `AdvisoryInput` in, run through `_advisory`), its console lines (`print_summary` keeps each in
# result.json «advice»), its REPORT.md lines, its result.json form, and the SLOT it takes on each surface. The slots
# keep the place each surface gave it before the table (the console printed the subsections line after the pincite
# line, REPORT.md the Policy Manual history after the AAO decisions), so the move changed no byte - K402's golden A/B
# read every in-process `check` of the self-test before and after it. A new advisory is its module, one row with the
# default slots, and its line in result.json's reference (`resultjson.TOP`); the self-test adds made-up rows and reads
# them on every surface. Not in the table: the blocks with an opt-in network pass of their own (`currency`, the EOIR,
# CourtListener and AAO lists) and the families `print_summary` counts from the rows (OCR layers, copies, splits,
# pincites) - each prints, reports and keeps its result where its comment says.
Advisory = collections.namedtuple("Advisory", "key label scan console report to_json console_at report_at json_at",
                                  defaults=("main", "main", "main"))
AdvisoryInput = collections.namedtuple("AdvisoryInput", "rows cfg docs packs keymap corpus facts printer quiet")
CONSOLE_SLOTS = ("main", "subsections", "salary")                     # print_summary prints them in this order
REPORT_SLOTS = ("pm_history", "subsections", "salary", "main")        # write_report writes them in this order
JSON_SLOTS = ("main", "late")                                         # the result.json payload holds them in this order


def _as_json(x):
    return x or {}


def _translations_json(res, decides):
    """K378c (D7): result.json «translations» (schema krokai-translations/1) - the evidence scan's translation rows and,
    for each, the result rows whose filing pass rests on it."""
    from . import translations as tr_mod
    ev = res.get("evidence") if isinstance(res.get("evidence"), dict) else {}
    on = {}
    for i, dd in enumerate(decides or ()):
        t = ((dd or {}).get("filing") or {}).get("translation") or {}
        for f in t.get("files") or ():
            on.setdefault(f, []).append(i)
    return tr_mod.summary(ev.get("translations") or [], on)


ADVISORY_TABLE = (
    Advisory("exhibit_quotes", "EXHIBIT QUOTES",                                                            # K183
             lambda i: exq_mod.compare(i.rows, i.cfg, printer=i.printer, quiet=i.quiet, docs=i.docs),       # docs: K341
             lambda x, res: exq_mod.console_lines(x, [r for r in res["rows"] if _tier_of(r) in ("A", "B")]),
             lambda x, res: exq_mod.report_md(x, res["rows"]), _as_json),
    Advisory("exhibit_figures", "EXHIBIT FIGURES",                                                          # K180b
             lambda i: exf_mod.compare(i.docs, i.cfg, i.packs, printer=i.printer, quiet=i.quiet),
             lambda x, res: exf_mod.console_lines(x), lambda x, res: exf_mod.report_md(x), _as_json),
    Advisory("exhibit_stages", "EXHIBIT STAGES",                                                            # K222b
             lambda i: exs_mod.scan(i.docs, i.cfg, printer=i.printer, quiet=i.quiet),
             lambda x, res: exs_mod.console_lines(x), lambda x, res: exs_mod.report_md(x), _as_json),
    Advisory("letters_shared", "LETTERS THAT SHARE WORDING",                                                # K268b
             # K380c2 (D10): the register's registered / excluded ids from here - `letters` never reads the register
             lambda i: let_mod.scan(i.docs, i.cfg, printer=i.printer, quiet=i.quiet, **lreg_mod.compare_sets(i.cfg)),
             lambda x, res: let_mod.console_lines(x), lambda x, res: let_mod.report_md(x), _as_json),
    Advisory("letters_register", "LETTERS REGISTER", lambda i: lreg_mod.check_scan(i.cfg, i.docs),         # K380c2
             lambda x, res: lreg_mod.console_lines(x), lambda x, res: lreg_mod.report_md(x), _as_json),
    Advisory("evidence", "THE EVIDENCE MANIFEST", lambda i: ev_mod.scan(i.cfg),                             # K374
             lambda x, res: ev_mod.console_lines(x), lambda x, res: ev_mod.report_md(x), _as_json),
    Advisory("salary_comparisons", "SALARY COMPARISONS",                                                    # K271b
             lambda i: sal_mod.compare(i.facts, facts_mod.read_bank(i.cfg.abs(i.cfg["fact_bank"])),
                                       sal_mod.quote_bank(i.cfg.abs(i.cfg["bank"])), _salary_guide(i.cfg)),
             lambda x, res: sal_mod.console_lines(x), lambda x, res: sal_mod.report_md(x), _as_json,
             console_at="salary", report_at="salary"),
    Advisory("subsections", "SUBSECTION",                                                                   # K198b
             lambda i: sub_mod.scan(i.docs, i.rows, i.packs, i.keymap, i.corpus, i.cfg.root),
             lambda x, res: [ln for ln in (sub_mod.console_line(x),) if ln], lambda x, res: sub_mod.report_md(x),
             _as_json, console_at="subsections", report_at="subsections"),
    # K044b: its console block is printed by its own pass in `check` (`pmhistory.check_pass`, after the opt-in network
    # step), never by `print_summary` - so no console slot here.
    Advisory("pm_history", "THE POLICY MANUAL HISTORY",
             lambda i: pmh_mod.scan(i.docs, i.packs, i.keymap, i.corpus, i.cfg),
             None, lambda x, res: pmh_mod.report_md(x), pmh_mod.result_json,
             console_at=None, report_at="pm_history", json_at="late"),
)


def _advisory(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception as exc:                            # noqa: BLE001 - any failure of an advisory, by design
        return {"error": "%s: %s" % (type(exc).__name__, exc)}


def _advisory_failed(res, key):
    """The one console / REPORT.md line of an advisory that could not run, or None."""
    x = res.get(key)
    if isinstance(x, dict) and x.get("error"):
        lbl = next(a.label for a in ADVISORY_TABLE if a.key == key)
        return "🔴 %s could not run (%s) - the verdicts stand; it checked nothing." % (lbl, x["error"])
    return None


def _advisory_md(res, key, report):
    failed = _advisory_failed(res, key)
    return [failed, ""] if failed else report(res.get(key))


def advisories_console(res, say, at):
    """K402: the console lines of the table's advisories in slot `at`, each through `say` (printed and kept)."""
    for a in ADVISORY_TABLE:
        if a.console_at == at:
            failed = _advisory_failed(res, a.key)
            for line in ([failed] if failed else a.console(res.get(a.key), res)):
                say(a.key, line)


def advisories_md(res, at):
    """K402: the REPORT.md lines of the table's advisories in slot `at` (one line each that could not run)."""
    md = []
    for a in ADVISORY_TABLE:
        if a.report_at == at:
            md += _advisory_md(res, a.key, lambda x, a=a: a.report(x, res))
    return md


def advisories_json(res, at):
    """K402: the result.json keys of the table's advisories in slot `at`, in the table's order."""
    return {a.key: a.to_json(res.get(a.key)) for a in ADVISORY_TABLE if a.json_at == at}


# 🔴 K342b (2026-12-14): WHICH SITES ADDRESS A FOUND QUOTATION, AND WHICH OF THEIR CITATIONS. A distinct quotation's near
# ring was pooled over every place it stands, every tier - so a research note (tier C) that quotes the same words under
# its own citation, or the next line's citation, became the address of the filed text. Measured on a real EB-1A audit
# (private record K342 §4): many of its «found verbatim … but the address printed beside it points at …» rows were bound
# that way, every one false. Two rules, each the narrow form of one the measurement asked for:
#   * D-tier: tier C's places address the quotation only when no place in tier A / B carries it - noise in research
#     notes never alarms what is filed (rule 1 of AGENTS.md);
#   * R-narrow: a place whose own LINE carries a legal reference inside the near ring takes its near citations from that
#     line only. K179b's «attached only» stays rejected - it took the address from a list head or a «Source» line ABOVE
#     the words, and lost real MATCHED rows; a place whose line cites nothing keeps the whole near ring here too.
# Kept red, measured: a regulation cited on the quotation's own line for the Policy Manual's words, and the words
# cited from the line above when their own line cites nothing. A quotation the corpus does not hold is untouched (K179b).
def _address_sites(sites):
    """K342b (D-tier): the places that address a quotation - tiers A / B when it stands there, else all. K328: the one
    home is `extract.speaking_places` (the exhibits a row asks read it too)."""
    return speaking_places(sites)


def _found_near(sites, packs):
    """K342b: the near legal citations that address a FOUND quotation (D-tier + R-narrow, see above)."""
    out = set()
    for s in _address_sites(sites):
        own = s.get("line_refs_near") or ()
        out.update(own if own else (c for c in s["near"] if packs.is_primary(c)))
    return sorted(out)


def _line_cites(sites):
    """K342b: the legal references on the own lines of the places that address a quotation (`address._unbound`)."""
    return sorted({c for s in _address_sites(sites) for c in s.get("line_refs") or ()})


# 🔴 K362 (2026-12-14): a FOUND quotation whose near citations do not hold its words is asked once more of its OWN
# unit's near citations - the next section's heading and the previous paragraph's closing citation left out
# (`extract._unit_near`, private record K362). Only then: a row the whole ring answers MATCHED is never asked again, so
# no right answer can be lost by the narrower ring (E-1423); a citation of the quotation's own unit that lacks the words
# still reads FOUND_ELSEWHERE.
def _fold_unit(text, verdict, where, detail, near, sites_list, corpus, keymap, packs, far, line):
    """K362: `address.fold` on the near ring, then on the quotation's own unit when the ring's answer is MISMATCH."""
    res = addr_mod.fold(text, verdict, where, detail, near, corpus, keymap, packs, far_cites=far, line_cites=line)
    a = res[3]
    if not where or not isinstance(a, dict) or a.get("status") != "MISMATCH":
        return res
    unit = set()
    for row_sites in sites_list:
        for s in _address_sites(row_sites):
            own = s.get("line_refs_near") or ()
            unit.update(own if own else (c for c in s.get("near_unit", s["near"]) if packs.is_primary(c)))
    if sorted(unit) == sorted(near):
        return res
    return addr_mod.fold(text, verdict, where, detail, sorted(unit), corpus, keymap, packs, far_cites=far,
                         line_cites=line)


# 🔴 K020 / K020b (2026-12-26): EACH PLACE ANSWERS FOR THE CITATION RIGHT BESIDE IT. `_found_near` pools the places that
# speak for a quotation (K342b), so a place citing the wrong rule borrowed the address another place cites rightly: a
# letter quoting one sentence of a regulation under its own section and, later, under another section read VERIFIED +
# MATCHED and `check --filing` exited 0, while the letter citing the wrong section alone exits 1 (private record K328
# §1). Each place folded on its own ring, the worst winning (K328 D4), was measured on copies of real matters and
# dropped: two thirds of the rows it changed took a neighbour's citation (private record K020 §3). So once the pooled
# fold answers MATCHED, a place makes the row FOUND_ELSEWHERE only when both hold: its own ring folds the words
# FOUND_ELSEWHERE, and the legal citations printed right beside its quotation (`extract._adjacent`) fold them
# FOUND_ELSEWHERE alone. The row reads as that fold, the place and the places whose citation holds the words named
# («place_disagrees», the work list's place); a place citing nothing, or only sources not on disk, adds no claim.
def _own_fold(text, verdict, where, detail, s, corpus, keymap, packs, near=None):
    """K020b: one place's fold - its own near ring (or `near`), wide ring, line and unit."""
    far = sorted({c for c in s.get("far") or () if packs.is_primary(c)})
    if near is not None:
        return addr_mod.fold(text, verdict, where, detail, near, corpus, keymap, packs, far_cites=far,
                             line_cites=_line_cites([s]))
    return _fold_unit(text, verdict, where, detail, _found_near([s], packs), [[s]], corpus, keymap, packs, far,
                      _line_cites([s]))


def _place_disagrees(text, verdict, where, detail, res, sites_list, corpus, keymap, packs):
    """K020b (see above): `(verdict, where, detail, address, info)` for the row in place of the pooled fold `res`
    (`verdict`, `where`, `detail`: the text verdict before any fold), or None - the pooled fold stands."""
    if not where or not isinstance(res[3], dict) or res[3].get("status") != "MATCHED":
        return None
    places = [s for row_sites in sites_list for s in _address_sites(row_sites)]
    if len(places) < 2:
        return None
    wrong = []
    for s in places:
        adj = [c for c in s.get("adjacent") or () if packs.is_primary(c)]
        if adj and _own_fold(text, verdict, where, detail, s, corpus, keymap, packs)[0] == "FOUND_ELSEWHERE":
            at = _own_fold(text, verdict, where, detail, s, corpus, keymap, packs, near=adj)
            if at[0] == "FOUND_ELSEWHERE":
                wrong.append((s, adj, at))
    if not wrong:
        return None
    held = []
    for s in places:
        if any(s is w[0] for w in wrong):
            continue
        a = _own_fold(text, verdict, where, detail, s, corpus, keymap, packs)[3]
        if isinstance(a, dict) and a.get("status") == "MATCHED":
            held.append({"file": s["file"], "line": s.get("line") or 0,
                         "cites": [c for c in s.get("adjacent") or () if packs.is_primary(c)]
                         or _found_near([s], packs), "matched": a.get("matched") or ""})
    info = {"places": [{"file": s["file"], "line": s.get("line") or 0, "cites": adj} for s, adj, _a in wrong],
            "held_at": held, "pooled": {"verdict": res[0], "address": res[3]}}
    v, w, d, a = wrong[0][2]
    return v, w, (d + " · " if d else "") + disagree_line(info), a, info


def disagree_line(info):
    """K020b: the words that name the places of a «place_disagrees» row (REPORT.md's Difference, the console)."""
    def at(p):
        return "`%s` line %d" % (p["file"], p["line"]) if p.get("line") else "`%s`" % p["file"]
    bad = info["places"]
    out = "%s the citation right beside the quotation (%s) does not hold these words" % (
        "; ".join("at %s" % at(p) for p in bad), "; ".join(sorted({c for p in bad for c in p["cites"]})))
    if info.get("held_at"):
        out += ", while at %s the citation (%s) does" % (
            "; ".join(at(p) for p in info["held_at"][:3]),
            "; ".join(sorted({c for p in info["held_at"] for c in p["cites"]})))
    return out + " - each place answers for the citation beside it"


def used_in(sites, cap=12):
    """K278: REPORT.md's «Used in» lines - each file once, with the lines of the places it quotes the words at (a site
    is a quoted PLACE since K278; «Used in %d file(s)» had counted sites)."""
    per = {}
    for s in sites:
        per.setdefault(s["file"], []).append(s.get("line"))
    md = ["Used in %d file(s)%s:" % (len(per), ", %d places" % len(sites) if len(sites) > len(per) else "")]
    for f, lines in list(per.items())[:cap]:
        ls = sorted({x for x in lines if x})
        md.append("* `%s`%s" % (f, " - line%s %s" % ("s" if len(ls) > 1 else "", ", ".join("%d" % x for x in ls))
                                if ls else ""))
    if len(per) > cap:
        md.append("* … and %d more" % (len(per) - cap))
    return md


LAW_RECORD = {"register": "fetched", "index": "index", "stated": "stated"}       # K417: «stated» - `intake --existing`


def law_records(rows, cfg):
    """🔴 K414 (f52 item 1 (c)): each law row found in a law file gets `law_record` - «fetched» (the law register holds
    the file: `krokai fetch` + `intake`), «index» (only the library index's «Retrieved» day), «stated» (K417: never
    downloaded by krokai - someone stated how its text got here, `krokai intake --existing`, and its bytes are the
    bytes stated), «none» (no record: a file put into «law» by hand) - the record `krokai dates` prints
    (`dates.law_rows`). A typed law file gave VERIFIED while
    `dates` said «no record»; the filing decision now names such verdicts (`decision.LOOK`). A register that cannot be
    read records nothing: `dates` names it."""
    recs, problem = dates_mod.law_rows(cfg)
    if problem:
        return
    by = {os.path.normcase(os.path.normpath(r["path"])): LAW_RECORD.get(r["downloaded_from"], "none") for r in recs}
    for r in rows:
        w = r.get("where_abs")
        if w and decision_mod.row_class(r) == "law":
            rec = by.get(os.path.normcase(os.path.normpath(w)))
            if rec:
                r["law_record"] = rec


def scan_matter(cfg, only=None, tiers="ABCD", quiet=False, printer=print):
    """Returns a dict with rows, corpus facts and the tier grid."""
    t0 = time.time()
    packs = load_packs(cfg["citation_packs"])
    if not quiet:
        printer("citation packs: %s" % ", ".join(packs.ids))
    unloaded = unloaded_packs(packs)                    # K192: shipped packs this matter does not load
    allp = PackSet(packs.packs + [p for ps in unloaded.values() for p in ps.packs]) if unloaded else None

    corpus = corpus_for(cfg, quiet=quiet)
    if not corpus.paths:
        for line in empty_lines(corpus, cfg):
            printer(line)
        return None

    # --- collect every quotation from our own writing ----------------------------------------
    uniq = {}
    per_file = []
    unexamined = []
    unread = []                                 # K109: what could not be read, each with its reason
    docs = []                                   # K027: every draft as read, for the marker pass
    shas = {}                                   # K225: each draft's sha256 as read; `close` walks `iter_drafts` too
    pet = {}                                    # K266b: which petition sections the letter holds, for the line below
    own = []                                    # K332: krokai's own files in tier A - never «a filed document»
    for k in ("bank", "queue", "fabrication_register"):
        try:
            own.append(os.path.relpath(cfg.abs(cfg[k]), cfg.root))
        except (KeyError, TypeError, ValueError):   # not configured, or on another drive (E-1098) - never a draft rel
            pass
    for t, p in iter_drafts(cfg, only=only, petition=pet):
        if only and only.lower() not in p.lower():
            continue
        if t not in tiers:
            continue
        rel = os.path.relpath(p, cfg.root)
        try:
            sha = _sha256_of(p)
        except OSError:
            sha = None                          # `_read_draft` below names why the file cannot be read
        body, why = _read_draft(p, cfg.cache)
        if why is None and sha is not None:
            shas[rel] = sha
        if why is not None:
            unread.append({"tier": t, "file": rel, "kind": "not read", "why": why})
            if quiet:                       # a caller that prints no list below (`mutate`) still names it
                printer("  !! NOT READ %s - %s" % (rel, why))
            continue
        places = quote_places(body, cfg["min_quote_length"], cfg["drop_cyrillic_quotes"])
        qs = [q for q, _p in places]
        per_file.append((t, rel, len(qs)))
        docs.append((t, rel, body, _mtime(p)))
        # K023: what the extractor left out of THIS file - counted beside the verdicts, never
        # folded into them (see extract.not_examined for the incident and the exit-code rule).
        ne = not_examined(body, qs, packs, cfg["min_quote_length"],
                          cfg["drop_cyrillic_quotes"])
        unexamined.append({"tier": t, "file": rel, "examined": len(qs),
                           "short": ne["short"], "cyrillic": ne["cyrillic"],
                           "cited": ne["cited"], "unpaired": ne["unpaired"]})
        starts = None
        for q, at in places:
            key = q.strip().lower()
            rec = uniq.setdefault(key, {"quote": q, "sites": [], "reads": []})
            # K277: read where the extractor found it QUOTED - never where its first 60 characters stand first (a
            # paraphrase before it, another quotation that opens alike). 🔴 K278: at EVERY place the file quotes it, one
            # site each - read at its first quoted place only, the citation and the pincite the drafter printed beside
            # the second went unchecked, and a letter kept as sections read a quotation repeated across them at more
            # places than the assembled letter (private record K278). A site is a PLACE now: «line» / «at» say where.
            for a, b in at:
                if starts is None:
                    starts = [0] + [m.end() for m in re.finditer("\n", body)]
                near, far, after, att = citation_sites(body, q, packs, at=(a, b))
                site = {"tier": t, "file": rel, "line": bisect.bisect_right(starts, a), "at": [a, b],
                        "near": near, "far": far, "attached": att,
                        "line_refs": att.pop("line_refs", []),                          # K342b: its own line
                        "line_refs_near": att.pop("line_refs_near", []),
                        "near_unit": att.pop("near_unit", near),                        # K362: its own unit
                        "adjacent": att.pop("adjacent", [])}                            # K020b: right beside it
                if allp is not None:                    # K192: a citation only a pack the matter does not load knows
                    _n2, far2, _a2, att2 = citation_sites(body, q, allp, at=(a, b))
                    oth = [c for c in far2 if not packs.find(c)]
                    if oth:
                        site["unloaded"] = oth
                    if att2.get("to") in ("legal", "law exhibit"):       # attached to one: it decides the kind
                        ua = [c for c in att2.get("cites") or () if not packs.find(c)]
                        if ua:
                            site["unloaded_attached"] = ua
                rec["sites"].append(site)
                rec["reads"].append(pin_mod.read_site(after, packs))      # K111b: the pincites beside it, per site

    # 🔴 K109: a document a drafter may file in a format `check` does not read (a .pdf beside the drafts) was named
    # nowhere. Named now for tiers A and B (what `--strict` covers) and kept OUT of the exit code: the tool cannot tell
    # the copy that was filed from a record kept beside its checked .docx, and with no escape flag (R77 F-E) the only
    # way back to a green run would be moving the file away - hiding it. The matter this package was built on holds
    # 0 such files in its drafting folders, so the line costs nothing there.
    for tier, _l, root in cfg.draft_tiers:
        if tier not in ("A", "B") or tier not in tiers:
            continue
        for p in walk([root], OTHER_DOC_EXT, set(cfg["skip_dirs"])):
            if only and only.lower() not in p.lower():
                continue
            unread.append({"tier": tier, "file": os.path.relpath(p, cfg.root), "kind": "format",
                           "why": FORMAT_WHY % os.path.splitext(p)[1].lower()})

    if not quiet:
        nr = sum(1 for u in unread if u["kind"] != "format")
        printer("\ntargets: %d files, %d distinct quotations of %d+ characters%s"
                % (len(per_file), len(uniq), cfg["min_quote_length"],
                   " · NOT READ: %d (named below)" % nr if nr else ""))
        for line in petition_lines(pet, cfg.root):          # K266b: never a silent skip
            printer(line)

    # --- check each one ------------------------------------------------------------------------
    keymap = addr_mod.KeyMap(corpus, packs)
    rows = []
    t1 = time.time()
    step = progress_every(len(uniq))
    for i, (_k, rec) in enumerate(sorted(uniq.items()), 1):
        verdict, where, detail = check(rec["quote"], corpus)
        near = sorted({c for s in rec["sites"] for c in s["near"]})
        far = sorted({c for s in rec["sites"] for c in s["far"]})
        near_legal = _found_near(rec["sites"], packs)                        # K342b: D-tier + R-narrow
        # 🔴 K179b: a quotation the corpus does not hold is addressed by the legal citations ATTACHED to it inside the
        # near ring - a PM chapter cited in the next exhibit-list entry gave a quoted certificate «Address: MISMATCH»
        # (private record K179); attached to an exhibit, or to nothing, it has no address. A FOUND quotation keeps the
        # whole near ring: asked of the attached citations only, a real filed petition lost its MATCHED on most of its
        # law quotations (their citation heads a list item or stands under a «Source» line) and a FOUND_ELSEWHERE that
        # named a real misattribution - more than the one false FOUND_ELSEWHERE it removed (K179b record).
        # K328: the attached citations of the places that speak for it (D-tier) - a research note citing a regulation
        # for a correctly attributed exhibit quotation had addressed the filed text and made it red.
        if not where:
            near_legal = sorted({c for s in _address_sites(rec["sites"])
                                 for c in (s.get("attached") or {}).get("near") or ()})

        # K228b: the wide ring's legal citations, read only to tell whether a file that only cites the near ring's rule
        # is the document the wide ring names (`address._held_at_homes`).
        v0, w0, d0 = verdict, where, detail
        verdict, where, detail, address = _fold_unit(                                  # K362: its own unit
            rec["quote"], verdict, where, detail, near_legal, [rec["sites"]], corpus, keymap, packs,
            [c for c in far if packs.is_primary(c)], _line_cites(rec["sites"]))
        disagrees = _place_disagrees(rec["quote"], v0, w0, d0, (verdict, where, detail, address), [rec["sites"]],
                                     corpus, keymap, packs)                              # K020b: one place lends
        if disagrees:
            verdict, where, detail, address, disagrees = disagrees

        kind = ""
        ocr_cited = []
        if verdict == "NOT_FOUND":
            # K328 (D-tier): the kind of a miss is the filed text's - a note's regulation made a filed exhibit quotation
            # «🔴 legal» (exit 1 under --filing), a note's exhibit made an unattached filed quotation «attached to» it.
            kind, red_cites = miss_kind(_address_sites(rec["sites"]), packs, keymap, unloaded)
            if red_cites:
                # K024: a cited source whose text is an OCR layer puts cause 3 (an OCR misread)
                # ahead of fabrication - one wrong digit there hides a correct quotation.
                ocr_cited = sorted({os.path.relpath(p, cfg.root)
                                    for k in packs.keys(red_cites)
                                    for p in (keymap.resolve(k) or ()) if corpus.ocr_layer(p)})
                if ocr_cited:
                    kind += (" - but its text is an OCR layer (%s): rule out cause 3, an OCR "
                             "misread, first - %s" % ("; ".join(ocr_cited), OCR_CHECK))

        # K025: the same question asked of every other copy of that document (advisory)
        copies = [{"file": os.path.relpath(c["path"], cfg.root), "share": c["share"],
                   "verdict": c["verdict"], "state": c["state"], "reading": c["reading"],
                   "reading_from": os.path.relpath(c["reading_from"], cfg.root)
                   if c["reading_from"] else ""}
                  for c in copies_check(rec["quote"], verdict, where, corpus)]
        page = page_of(rec["quote"], where, corpus)
        # K111b: each site's page-reporter pincite against the printed page of the match - never the verdict
        pin = pin_mod.judge_row(rec["sites"], rec["reads"], where, page, keymap, corpus)
        rows.append({"verdict": verdict, "detail": detail, "quote": rec["quote"], "kind": kind,
                     "where": os.path.relpath(where, cfg.root) if where else "",
                     "where_abs": where or "",
                     "cites": near or far, "near": near, "sites": rec["sites"],
                     "address": address,
                     # K024: the source text this verdict was read from is an OCR layer
                     "ocr_layer": corpus.ocr_layer(where), "ocr_cited": ocr_cited,
                     # K018: the PDF page(s) the words stand on, or why no page can be named
                     "page": page,
                     # K018c: the zone of a decision the words stand in (headnote / opinion / separate)
                     "zone": zone_of(rec["quote"], where, corpus),
                     "copies": copies})
        if pin:
            rows[-1]["pin"] = pin
        if disagrees:
            rows[-1]["place_disagrees"] = disagrees                                    # K020b
        if not quiet and i % step == 0:
            printer("   ...%d/%d (%.0f s)" % (i, len(uniq), time.time() - t1))

    def fold_one(text, v, w, d, pieces):                         # K097: the address layer, joined
        near = sorted({c for row in pieces for c in _found_near(row["sites"], packs)})        # K342b: as above
        if not w:                                                      # K179b: as above - not held, attached only
            near = sorted({c for row in pieces for s in _address_sites(row["sites"])      # K328: D-tier, as above
                           for c in (s.get("attached") or {}).get("near") or ()})
        far = sorted({c for row in pieces for s in row["sites"] for c in s.get("far") or () if packs.is_primary(c)})
        line = sorted({c for row in pieces for c in _line_cites(row["sites"])})
        res = _fold_unit(text, v, w, d, near, [row["sites"] for row in pieces], corpus, keymap,     # K362
                         packs, far, line)                                                          # K228b: as above
        pd = _place_disagrees(text, v, w, d, res, [row["sites"] for row in pieces], corpus, keymap, packs)  # K020b
        return (pd[0], pd[1], pd[2], pd[4]) if pd else (res[0], res[1], res[2], None)
    splits = split_pass(rows, docs, corpus, fold_one, cfg.root)
    # 🔴 K091b: a quotation the corpus does not grade clean, asked once more of the files it LEFT OUT as our own writing
    # (`Corpus.left_out_view`, built only here, on the first such row). Since K091 a Policy Manual chapter whose title
    # carries «Review» or «Analysis» is left out by its name; on a copy of a real matter's shelf a verbatim sentence of one
    # came back NOT_FOUND, «the source IS on this disk», with no word that it stands in a file on that disk. The verdict
    # stays (the file is not a source); the row names the file and why it was left out - REPORT.md, result.json, console.
    drafts = [root for _t, _l, root in cfg.draft_tiers]
    for r in rows:
        if r["verdict"] in CLEAN:
            continue
        hits = left_out(r["quote"], corpus, drafts)
        if hits:
            r["left_out"] = [{"file": _rel_to(p, cfg.root), "why": why} for p, why in hits]
    # 🔴 K089b: a flagged verdict given while sources on disk stood unread may be one of them - the row says how many
    # (result.json `corpus_not_read` names them, with why and the command); the verdict stays what the corpus proves.
    nrl = [{"file": _rel_to(d["path"], cfg.root), "why": d["why"], "do": d["do"]}
           for d in (corpus.not_read() if hasattr(corpus, "not_read") else ())]
    for r in (rows if nrl else ()):
        if r["verdict"] not in CLEAN:
            r["sources_not_read"] = len(nrl)
    fres = facts_mod.check_docs(cfg, docs, packs, wide=_territory_slots())   # K046: [F-nnn] sentences vs the bank
    # 🔴 K402: every advisory of ADVISORY_TABLE, in its order - each never a verdict, never the exit code, and an
    # exception in one is its «could not run» line (K222d). What each does and cannot see: the module its row names -
    # K183 a NOT_FOUND attached to an exhibit asked of that exhibit's own file(s); K180b the dates, amounts and numbers
    # of a sentence citing ONE exhibit held to its text; K222b an act stated where the exhibits show only an invitation,
    # a nomination or a press release; K268b the letters the exhibit lists name, compared word for word (never a claim
    # about who wrote one - with a register, also the letters a person registered, less the excluded: K380c2); K380c2
    # the support-letters register's candidates, exclusions and damaged lines; K374 the evidence intake record against
    # the disk; K271b a banked own pay and benchmark side
    # by side; K198b a cited subsection path read against the section's own text; K044b the Policy Manual chapters
    # cited, their copies' «Current as of» and USCIS's updates page as `check --pm-history` last read it. The order is
    # the one the console's progress lines had (exhibit quotes, figures, stages, letters); the facts check before them
    # prints nothing (the salary row reads its result).
    adv_in = AdvisoryInput(rows, cfg, docs, packs, keymap, corpus, fres, printer, quiet)
    adv = {a.key: _advisory(a.scan, adv_in) for a in ADVISORY_TABLE}
    # 🔴 K193b: every CFR section cited in tiers A+B, its copies on disk with their dates, and the changes eCFR's lists
    # (asked by `check --ecfr`, read here from its cache) name after them - an advisory (`currency` says why and what it
    # cannot see), never a verdict or the exit code.
    cur = cur_mod.scan(docs, rows, packs, keymap, corpus, cfg.root)

    rank = {s: i for i, s in enumerate(ORDER)}
    rows.sort(key=lambda r: (rank.get(r["verdict"], 99), -len(r["sites"])))

    # K027: open gap / conflict markers and the ones that vanished since the last check. The state is
    # READ here and only `cmd_check` writes it back - `mutate` also calls this function and must not.
    from .markers import analyse, load_state
    prev, perr = load_state(cfg.root)
    marks = analyse(docs, prev, tiers, only, unread=[u["file"] for u in unread if u["kind"] == "not read"])
    marks["state_error"] = perr
    marks["prev"] = prev
    from .placeholders import scan as placeholder_scan            # K052: «[filing date]» nobody filled
    plc = placeholder_scan(docs)
    eds = editions(cfg, packs, unexamined)                        # K028
    decs = eoir_mod.scan(docs, packs, keymap)                     # K043b: I&N citations vs EOIR's lists
    fed = cl_mod.scan(docs)                                       # K043c: federal reporter citations, offline
    aao = aao_mod.scan(docs, packs, keymap, cfg.root)             # K042b: AAO non-precedent decisions, offline
    law_records(rows, cfg)                                        # K414 (c): each law row's download record

    grid = {t: {s: 0 for s in ORDER} for t in "ABCD"}
    for r in rows:
        grid[_tier_of(r)][r["verdict"]] += 1

    return {"rows": rows, "grid": grid, "per_file": per_file, "corpus": corpus, "splits": splits, "facts": fres,
            "docs": docs,                                         # K047: the drafts as read, for the reading list
            "not_examined": unexamined, "unread": unread, "min_len": cfg["min_quote_length"], "markers": marks,
            "not_read": nrl,                                      # K089b: SOURCES this install could not read
            "packs_not_loaded": packs_not_loaded(docs, unloaded, packs, list(uniq.values())),     # K192
            "placeholders": plc,                                  # K052
            **adv,                                                # K402: ADVISORY_TABLE, one key per row
            "currency": cur,                                      # K193b
            "editions": eds, "decisions": decs, "federal": fed,
            "aao": aao,                                           # K042b
            "drop_cyrillic": bool(cfg["drop_cyrillic_quotes"]),
            "packs": packs, "mixed": mixed_provisions(rows, packs),
            "seconds": round(time.time() - t0, 1),
            "draft_sha256": shas,                                 # K225: `check`'s record for `close`
            "own_files": own,                                     # K332: tier A files krokai keeps, not filed ones
            "exhibit_refs": _exhibit_refs(cfg, docs, own),        # K332: ids tier A cites with no file
            "tier_labels": {t: l for t, l, _p in cfg.draft_tiers}}


def _exhibit_refs(cfg, docs, own):
    """K332: {documents, cited_no_file} - the exhibit ids the tier A documents this run read cite with no file under
    casefile.json «exhibits», by `check-exhibits`' own engine (`exhibit_check.reconcile`: one home of «referenced, no
    file», series, aliases and lists). Read-only and file names only (0.1 s on a real package, K332). A failure is
    named in the result, never a silent «nothing missing»."""
    own = {os.path.normcase(f) for f in own}
    paths = [os.path.join(cfg.root, rel) for t, rel, _b, _m in docs if t == "A" and os.path.normcase(rel) not in own]
    if not paths:
        return {"documents": 0, "cited_no_file": []}
    from .evidence import recorded_ids
    from .exhibit_check import reconcile
    try:                                                     # K403: the record's exhibit ids beside the file names
        r = reconcile(paths, [cfg.abs(d) for d in cfg["exhibits"] or () if os.path.isdir(cfg.abs(d))],
                      recorded=recorded_ids(cfg))
    except Exception as exc:                                              # noqa: BLE001 - named, never a pass
        return {"documents": len(paths), "cited_no_file": ["(not read: %s)" % type(exc).__name__]}
    return {"documents": len(paths), "cited_no_file": sorted(r.get("cited_no_file") or ())}


# Verdicts that read as "this quotation is fine" for the purposes of the pairing below.
# 🔴 R76: DERIVED from `verdicts.CLEAN` - the hand-typed third copy had drifted to include
# SCATTERED, which is DANGEROUS, so a scattered copy of a provision sat on the CLEAN side of
# the mixed-provisions pairing and understated that both copies need attention (qwen38max,
# agy37flash, goog37flash). Three lists of one concept was the defect; now there is one.
_CLEANISH = tuple(CLEAN)


def mixed_provisions(rows, packs):
    """The SAME provision quoted both clean and flagged across the matter.

    🔴 Ported from a measured incident in a sister project, 2026-08-02: a round's correction was
    applied to the body of a memorandum and NOT to the exhibit caption three lines below, so one
    file quoted the same regulation both complete and truncated - and the truncated copy sat
    exactly where the adjudicating officer looks first. A per-quotation report shows both rows,
    pages apart, and nothing connects them; a person fixes the first hit and stops. The rule this
    check enforces is *fix every occurrence, not the first*.

    Grouping is by the ADDRESS KEY of the citations printed beside each quotation, because the
    address is the only thing the clean copy and the truncated copy still share. Quotations with no
    nearby citation cannot join a group - which is one more consequence of an address never
    written down.

    Returns `[(label, clean_rows, flagged_rows)]`, largest flagged count first.

    🔴 K398 (2026-12-16, both Fable reviewers of K397; f52 item 4): a quotation ATTACHED to an exhibit at every place it
    stands is evidence - the words of a letter or a certificate - and never a copy of the provision cited near it. It
    joined the group by its near ring all the same, so every petition criterion section (the regulation's words beside
    the evidence that meets them) drew this red line over its evidence: 83 such lines on a real petition (K351), and on
    the K397 sandbox «8 CFR part 204 is quoted both CLEAN (1) and FLAGGED (1)» where the flagged row was a letter's
    words under «Exhibit B-1». A row joins only when one of its places is not attached to an exhibit; a law exhibit
    («law exhibit») is law and still joins.
    """
    groups = {}
    for r in rows:
        if r.get("sites") and all((s.get("attached") or {}).get("to") == "exhibit" for s in r["sites"]):
            continue
        for k in packs.keys(r.get("near") or []):
            g = groups.setdefault(k, ([], []))
            if r["verdict"] in _CLEANISH:
                g[0].append(r)
            elif r["verdict"] in DANGEROUS:
                g[1].append(r)
    out = []
    for k, (clean, flagged) in groups.items():
        if clean and flagged:
            out.append((packs.label(k), clean, flagged))
    out.sort(key=lambda t: -len(t[2]))
    return out


# 🔴 K097 (2026-11-26): a quotation the drafter split in two is graded as the one quotation the reader
# reads. The incident, the measurement and why the join is strict: `verify.split_join`. Two more
# rules live here, each against a laundering:
#   * NEXT TO EACH OTHER: the other piece stands within SPLIT_NEAR characters of the drafter's own
#     text and no blank line separates them (the measured splits sat 4 and 45 characters apart; the
#     third pairing of the same two pieces, 1 870 characters away across paragraphs, is not one);
#   * AT EVERY PLACE: a quotation used twice - once beside its continuation, once alone - keeps its
#     alarm, because at the second place the condition is hidden; the detail names both places.
# The joined text goes through `check` and the address layer again, so a pair that still stops before
# a limiter, or starts after a negation, stays loud - about its OUTER edge, the one the reader sees.
SPLIT_NEAR = 300
SPLIT_MAX = 4                    # pieces in one chain («A» «B» «C» of one sentence)
_SPLIT_FROM = ("TRUNCATED_CONDITION", "TRUNCATED_OPENING")


def _draft_places(rows, docs):
    """{file: (body, [(start, end, row)])} - every occurrence of every quotation in every draft,
    wrap-proof (`extract._occurrences`); an occurrence inside a longer quotation's belongs to it."""
    places = {}
    for _t, rel, body, _m in docs:
        mine = [r for r in rows if any(s["file"] == rel for s in r["sites"])]
        if not mine:
            continue
        proj = _alnum_projection(body)
        occ = [(a, b, r) for r in mine for (a, b) in _occurrences(proj, r["quote"])]
        occ = [o for o in occ if not any(p[0] <= o[0] and o[1] <= p[1] and p[1] - p[0] > o[1] - o[0]
                                         for p in occ)]
        places[rel] = (body, sorted(occ, key=lambda o: o[0]))
    return places


def _chain(row, at, body, occ, corpus, fold_one):
    """Grow one place's chain of pieces while the joined quotation still points at its neighbour."""
    chain, text = [at], row["quote"]
    v, w, d = row["verdict"], row.get("where_abs") or None, row["detail"]
    info = row.get("place_disagrees")                       # K020b: the places of the row as graded, joined or not
    while v in _SPLIT_FROM and len(chain) < SPLIT_MAX:
        tail_side = v == "TRUNCATED_CONDITION"
        edge = chain[-1] if tail_side else chain[0]
        best = None
        for o in occ:
            if any(o[2] is c[2] for c in chain):
                continue
            lo, hi = (edge[1], o[0]) if o[0] >= edge[1] else (o[1], edge[0])
            if hi < lo or hi - lo > SPLIT_NEAR or _PARA_BREAK.search(body[lo:hi]):
                continue
            j = (split_join(text, o[2]["quote"], corpus) if tail_side
                 else split_join(o[2]["quote"], text, corpus))
            if j and (best is None or hi - lo < best[0]):
                best = (hi - lo, o, j)
        if not best:
            break
        chain = chain + [best[1]] if tail_side else [best[1]] + chain
        text = best[2]
        v, w, d = check(text, corpus)
        v, w, d, info = fold_one(text, v, w, d, [c[2] for c in chain])
    return chain, v, w, d, info


def split_pass(rows, docs, corpus, fold_one, root):
    """K097: re-grade every truncation whose missing words the draft quotes right beside it. Returns
    the joins for REPORT.md and the console; changes the rows in place (verdict, where, detail, and
    `split` with what the piece was alone)."""
    if not any(r["verdict"] in _SPLIT_FROM for r in rows):
        return []
    rank = {s: i for i, s in enumerate(ORDER)}
    places = _draft_places(rows, docs)
    joins = []
    for r in rows:
        if r["verdict"] not in _SPLIT_FROM:
            continue
        done = [(rel, _chain(r, o, body, occ, corpus, fold_one))
                for rel, (body, occ) in sorted(places.items()) for o in occ if o[2] is r]
        joined = [(rel, c) for rel, c in done if len(c[0]) > 1]
        if not joined:
            continue
        others = []
        for _rel, c in joined:
            others += [p[2]["quote"] for p in c[0] if p[2] is not r and p[2]["quote"] not in others]
        with_ = "; ".join("«%s»" % (q if len(q) <= 90 else q[:87] + "…") for q in others[:3])
        files = sorted({rel for rel, _c in joined})
        alone = {"verdict": r["verdict"], "detail": r["detail"]}
        if len(joined) < len(done):
            r["detail"] = (r["detail"] + "; " if r["detail"] else "") + (
                "split quotation at %d of %d place(s): there (%s) the draft quotes the missing words "
                "right beside it - %s - but at the other place(s) this piece stands alone, so the "
                "alarm stays" % (len(joined), len(done), ", ".join("`%s`" % f for f in files), with_))
            r["split"] = {"places": len(joined), "of": len(done), "read_with": others, "files": files,
                          "verdict": r["verdict"]}
            joins.append({"pieces": [r["quote"]] + others, "files": files, "alone": alone["verdict"],
                          "verdict": r["verdict"], "places": len(joined), "of": len(done)})
            continue
        rel, (chain, v, w, d, info) = min(joined, key=lambda x: rank.get(x[1][1], 99))
        if info:                                                        # K020b: the joined quotation's places
            r["place_disagrees"] = info
        else:
            r.pop("place_disagrees", None)
        r["verdict"], r["where_abs"] = v, w or ""
        r["where"] = os.path.relpath(w, root) if w else ""
        r["detail"] = ("split quotation - read together with %s, quoted right beside it (%s): one "
                       "passage of the source cut in two, graded as one%s. Alone, this piece is %s: %s"
                       % (with_, ", ".join("`%s`" % f for f in files), " - " + d if d else "",
                          label(alone["verdict"]), alone["detail"][:200]))
        r["ocr_layer"] = corpus.ocr_layer(w) if w else False
        r["split"] = {"places": len(joined), "of": len(done), "read_with": others, "files": files,
                      "alone": alone, "verdict": v}
        joins.append({"pieces": [r["quote"]] + others, "files": files, "alone": alone["verdict"],
                      "verdict": v, "places": len(joined), "of": len(done)})
    return joins


def _splits_md(res, cap=40):
    """K097: REPORT.md's list of quotations graded together with the piece quoted beside them."""
    groups = {}
    for j in res.get("splits") or []:
        g = groups.setdefault(tuple(sorted(j["pieces"][:SPLIT_MAX])), {"alone": [], "j": j})
        g["alone"].append("%s → %s%s" % (label(j["alone"]), label(j["verdict"]),
                                         "" if j["places"] == j["of"] else
                                         " (alone at %d of %d places)" % (j["of"] - j["places"], j["of"])))
    if not groups:
        return []
    md = ["## Split quotations read together", "",
          "A quotation cut in pieces that stand right beside each other in the draft, with nothing but "
          "the source's own punctuation between them in the source. Alone, each piece stops before - "
          "or starts after - words the other piece quotes; together they are graded as one quotation, "
          "so a pair that still drops a condition at its outer edge stays flagged. A piece that also "
          "stands alone somewhere keeps its alarm.", ""]
    for pieces, g in list(groups.items())[:cap]:
        md.append("* %s - %s; `%s`" % (" + ".join("«%s»" % (q if len(q) <= 80 else q[:77] + "…")
                                                  for q in g["j"]["pieces"]), "; ".join(g["alone"]),
                                       "`, `".join(g["j"]["files"][:3])))
    if len(groups) > cap:
        md.append("* … and %d more (`result.json`: rows with `split`)" % (len(groups) - cap))
    return md + [""]


def _rel_to(path, root):
    """A path as the user reads it - relative to the matter, or whole when it sits on another drive (E-1098)."""
    try:
        return os.path.relpath(path, root)
    except ValueError:
        return path


LEFT_OUT_DO = ("It is not a source, so the verdict stands: if that file IS the official text, add it to "
               "`keep_sources` in casefile.json and run again; if it is notes, a summary or a model's text, these are "
               "not the authority's words - quote the primary text.")


def left_out_line(hits):
    """K091b: one sentence naming the left-out file(s) that hold a quotation's words, each with why it was left out."""
    return "these words stand in %s - a file the corpus LEFT OUT as our own writing. %s" % (
        "; ".join("`%s` (%s)" % (h["file"], h["why"] or "left out") for h in hits[:3])
        + (" and %d more" % (len(hits) - 3) if len(hits) > 3 else ""), LEFT_OUT_DO)


_tier_of = decision_mod.tier_of                  # K226b: one home - the decision counts the rows the grid counts


def _pl(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def _ne_counts(rec):
    """(short phrases, of them beside a citation, Cyrillic phrases, citing paragraphs, paragraphs
    with an unpaired quotation mark - K049; a result.json written before it has no such key)."""
    return (len(rec["short"]), sum(1 for s in rec["short"] if s["cites"]),
            len(rec["cyrillic"]), len(rec["cited"]), len(rec.get("unpaired") or []))


def _ne_line(rec, min_len):
    s, sb, c, p, u = _ne_counts(rec)
    parts = []
    if s:
        parts.append("%s under %d characters (%d beside a citation of law)"
                     % (_pl(s, "quoted phrase", "quoted phrases"), min_len, sb))
    if c:
        parts.append("%s (drop_cyrillic_quotes is on)"
                     % _pl(c, "Cyrillic quoted phrase", "Cyrillic quoted phrases"))
    if p:
        parts.append("%s citing the law with no quotation beside the citation"
                     % _pl(p, "paragraph", "paragraphs"))
    if u:
        parts.append("%s with a quotation mark that pairs with nothing in the paragraph"
                     % _pl(u, "paragraph", "paragraphs"))
    return "%s examined · %s" % (_pl(rec["examined"], "quotation", "quotations"),
                                 ("NOT examined: " + " · ".join(parts)) if parts
                                 else "nothing skipped")


def print_not_examined(res, printer=print, limit=20):
    """Per file: how many quotations were examined and what was NOT (K023).

    Printed BEFORE the verdict table, so the verdicts and the «needs a human» count stay the last
    lines on screen. Tiers A and B file by file - what gets filed is where a silent gap costs -
    and tiers C and D as one line; REPORT.md carries every file. Returns nothing: these counts
    never reach the exit code (extract.not_examined says why). K109: a file that was NOT READ comes first, with its
    reason - it is not «0 examined», and in tiers A+B it does reach `--strict` (cli.cmd_check)."""
    recs = res.get("not_examined") or []
    nr = res.get("unread") or []
    if not recs and not nr:
        return
    n = res.get("min_len") or 0
    ab = sorted((r for r in recs if r["tier"] in ("A", "B")),
                key=lambda r: (r["tier"], -(len(r["short"]) + len(r["cyrillic"])
                                            + len(r["cited"]) + len(r.get("unpaired") or [])),
                               r["file"]))
    cd = [r for r in recs if r["tier"] not in ("A", "B")]
    printer("\nNOT examined - a clean verdict below says nothing about these "
            "(per file; the phrases and paragraphs are listed in REPORT.md):")
    nab = [u for u in nr if u["tier"] in ("A", "B")]
    for u in nab[:limit]:
        printer("  %s %s: NOT READ - %s" % (u["tier"], u["file"], u["why"]))
    if len(nab) > limit:
        printer("  ... and %s NOT READ in tiers A+B (REPORT.md names them)" % _pl(len(nab) - limit, "more file",
                                                                                  "more files"))
    ncd = len(nr) - len(nab)
    if ncd:
        printer("  tiers C+D: %s NOT READ (REPORT.md names them)" % _pl(ncd, "file", "files"))
    for r in ab[:limit]:
        printer("  %s %s: %s" % (r["tier"], r["file"], _ne_line(r, n)))
    if len(ab) > limit:
        printer("  ... and %s in tiers A+B" % _pl(len(ab) - limit, "more file", "more files"))
    if cd:
        tot = [sum(_ne_counts(r)[i] for r in cd) for i in range(5)]
        printer("  tiers C+D, %s: %s examined · NOT examined: %s, %s, %s, %s"
                % (_pl(len(cd), "file", "files"),
                   _pl(sum(r["examined"] for r in cd), "quotation", "quotations"),
                   _pl(tot[0], "short phrase", "short phrases"),
                   _pl(tot[2], "Cyrillic phrase", "Cyrillic phrases"),
                   _pl(tot[3], "paragraph citing the law without a quotation",
                       "paragraphs citing the law without a quotation"),
                   _pl(tot[4], "paragraph with an unpaired quotation mark",
                       "paragraphs with an unpaired quotation mark")))


def _mtime(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return None


def _sha256_of(path):
    from .checkrecord import sha256_of
    return sha256_of(path)


def draft_docs(cfg, unread=None):
    """(tier, relative path, text, mtime) for every draft `check` reads, tool output as tier D.
    `close` reads the drafts through this to judge markers without running the whole check. K109: a draft whose text
    could not be read goes into `unread` (when given) as {tier, file, kind, why} - it used to vanish here silently,
    and `close` judged the markers of the documents it could read as if they were all."""
    out = []
    walked = [(TIER_D[0] if _is_tool_output(p) else tier, p)
              for tier, _l, root in cfg.draft_tiers for p in walk([root], WALK_EXT, set(cfg["skip_dirs"]))]
    skip = held_in_letter(cfg, walked)["skip"]          # K266b: the sections `iter_drafts` leaves out, the same way
    for t, p in walked:
        if os.path.normcase(os.path.abspath(p)) in skip:
            continue
        body, why = _read_draft(p, cfg.cache)
        if why is not None:
            if unread is not None:
                unread.append({"tier": t, "file": os.path.relpath(p, cfg.root), "kind": "not read", "why": why})
            continue
        out.append((t, os.path.relpath(p, cfg.root), body, _mtime(p)))
    return out


def print_markers(res, printer=print, limit=20):
    """K027: open gap / conflict markers per file, then every marker that vanished since the last check
    with the sentence now in its place. Returns nothing: markers never reach `check`'s exit code - a
    draft mid-work is SUPPOSED to carry them, and punishing them teaches the drafter to stop writing
    them (krokai/markers.py). `close` is the gate."""
    from .markers import count_line, gone_line
    mk = res.get("markers") or {}
    op, gone = mk.get("open") or [], mk.get("gone") or []
    if op:
        ab = [o for o in op if o["tier"] in ("A", "B")]
        rest = [o for o in op if o["tier"] not in ("A", "B")]
        printer("\nMarkers - gaps and conflicts the drafter flagged; a person closes each one, and "
                "`close` refuses while a filed (tier A) document carries one:")
        for o in ab[:limit]:
            printer("  %s %s: %s" % (o["tier"], o["file"], count_line(o)))
        if len(ab) > limit:
            printer("  ... and %s in tiers A+B" % _pl(len(ab) - limit, "more file", "more files"))
        if rest:
            printer("  tier C, %s: %s" % (_pl(len(rest), "file", "files"),
                                          _pl(sum(o["gap"] + o["conflict"] for o in rest),
                                              "open marker", "open markers")))
    if gone:
        printer("🔴 Markers GONE since the last check - read each: closed with evidence, or written "
                "over?")
        for g in gone:
            printer("  " + gone_line(g))


def _markers_md(res):
    from .markers import gone_line
    mk = res.get("markers") or {}
    op, gone = mk.get("open") or [], mk.get("gone") or []
    if not (op or gone):
        return []
    md = ["## Markers - gaps and conflicts flagged in the drafts", "",
          "`[MISSING: ...]` is the drafter saying the evidence runs out here; `[CONFLICT: ...]`, that "
          "two exhibits disagree. An open marker is not a defect of the draft - it is the honest "
          "alternative to fluent prose over a gap. A person closes each one; `krokai close` refuses "
          "while a filed (tier A) document carries one. These counts never change the exit code of "
          "`check`.", ""]
    if op:
        md += ["| tier | file | gaps | conflicts | open since |", "|---|---|---|---|---|"]
        for o in sorted(op, key=lambda o: (o["tier"], o["file"])):
            md.append("| %s | `%s` | %d | %d | %s |"
                      % (o["tier"], o["file"], o["gap"], o["conflict"], o["since"]))
        md.append("")
        for o in sorted(op, key=lambda o: (o["tier"], o["file"])):
            if o["tier"] in ("A", "B"):
                md += ["### %s · `%s`" % (o["tier"], o["file"]), ""]
                md += ["* %s" % t for t in o["markers"][:40]]
                if len(o["markers"]) > 40:
                    md.append("* ... and %d more" % (len(o["markers"]) - 40))
                md.append("")
    if gone:
        md += ["### 🔴 Gone since the last check", "",
               "Each line is a marker that is no longer there, with what stands in its place now. "
               "Read each: was the gap closed with evidence, or written over?", ""]
        md += ["* %s" % gone_line(g) for g in gone] + [""]
    return md


def editions(cfg, packs, recs):
    """K028: every provision the law register knows in more than one edition, the older editions
    whose index row carries no SUPERSEDED mark, and the draft paragraphs (tiers A+B) that cite one of
    those provisions WITHOUT a quotation. A quotation of an old edition is graded SUPERSEDED_EDITION;
    a paraphrase passes every string check, so these paragraphs are where one would hide - a reading
    list, never in the exit code (K023's rule for everything `check` did not examine)."""
    from .fetch import register_chains
    from .library import mark_superseded
    idx = cfg.abs(cfg["library_index"])

    def rel(p):
        # K107: the register now resolves paths for this matter, but one it cannot find here (a library
        # on another drive, a file gone) stays absolute - and relpath raises across drives (E-1098).
        try:
            return os.path.relpath(p, cfg.root) if os.path.isabs(p) else p
        except ValueError:
            return p
    provs, unmarked = [], []
    for kid, addr, cur, chain, e in register_chains(cfg.root):
        eds = e.get("editions") or {}
        provs.append({"kid": kid, "address": addr, "current": rel(cur),
                      "current_date": e.get("edition_date") or "",
                      "older": [{"file": rel(p), "date": (eds.get(p) or {}).get("edition_date") or ""}
                                for p in chain]})
        n, _norow = mark_superseded(idx, [os.path.basename(p) for p in chain],
                                    os.path.basename(cur), dry_run=True)
        if n:
            unmarked.append({"address": addr, "rows": n})
    from .fetch import index_chains
    for cite, cur, olds in index_chains(cfg.root, idx):           # K113: the register does not record these
        provs.append({"kid": None, "address": cite or "?", "current": rel(cur) if cur else "?",
                      "current_date": "", "older": [{"file": rel(p), "date": ""} for p in olds],
                      "from_index": True})
    para = []
    kids = {p["kid"]: p["address"] for p in provs if p.get("kid")}
    for r in recs if kids else ():
        if r["tier"] not in ("A", "B"):
            continue
        for x in r["cited"]:
            hit = set()
            for c in x["cites"]:
                hit |= {"|".join(k) for k in packs.keys(packs.find(c))} & set(kids)
            if hit:
                para.append({"tier": r["tier"], "file": r["file"], "excerpt": x["excerpt"],
                             "provisions": sorted(kids[k] for k in hit)})
    return {"provisions": provs, "unmarked": unmarked, "paraphrases": para}


def _ed(d):
    return " (%s)" % d if d else ""


# K113: provisions whose older editions only the library index still records (`fetch.index_chains`).
REGISTER_GAP = ("🔴 the law register does not record the editions of %s - they were read from the SUPERSEDED "
                "marks in the library index, so a quotation of the older edition is SUPERSEDED_EDITION, not "
                "VERIFIED. The register (.krokai/law_registry.json) is missing, emptied or was not copied with "
                "this matter: copy it back from the matter this one came from, or from a backup. Until then "
                "`krokai intake` cannot add a newer edition of these provisions.")


def print_editions(res, printer=print, limit=20):
    ed = res.get("editions") or {}
    provs = ed.get("provisions") or []
    if not provs:
        return
    printer("\nEditions - %s with an OLDER edition still on disk (law register); the older one is "
            "not the law now:" % _pl(len(provs), "provision", "provisions"))
    for p in provs[:limit]:
        printer("  %s · current `%s`%s · older %s" % (
            p["address"], p["current"], _ed(p["current_date"]),
            ", ".join("`%s`%s" % (o["file"], _ed(o["date"])) for o in p["older"][:4])))
    lost = [p["address"] for p in provs if p.get("from_index")]
    if lost:
        printer("  " + REGISTER_GAP % (", ".join(lost[:6]) + (" …" if len(lost) > 6 else "")))
    for u in ed.get("unmarked") or []:
        printer("  ⚠️ %s: %s with no SUPERSEDED mark in the index - `krokai intake` writes it"
                % (u["address"], _pl(u["rows"], "older edition row", "older edition rows")))
    para = ed.get("paraphrases") or []
    if para:
        printer("  %s cite a revised provision WITHOUT a quotation - a paraphrase passes every string "
                "check; compare each with the current edition:"
                % _pl(len(para), "paragraph", "paragraphs"))
        for x in para[:limit]:
            printer("     %s %s: «%s» (%s)" % (x["tier"], x["file"], x["excerpt"][:110],
                                             ", ".join(x["provisions"])))
        if len(para) > limit:
            printer("     ... and %d more (REPORT.md)" % (len(para) - limit))


def _editions_md(res):
    ed = res.get("editions") or {}
    provs = ed.get("provisions") or []
    if not provs:
        return []
    md = ["## Editions - revised provisions with an older edition on disk", "",
          "The older edition stays on disk on purpose: a quotation of it was correct when it was "
          "taken, and its verdict is SUPERSEDED_EDITION. A paraphrase of it passes every string check, "
          "so every paragraph below that cites a revised provision without a quotation needs a "
          "reading against the CURRENT edition. These lines never change the exit code.", "",
          "| provision | current edition | older editions |", "|---|---|---|"]
    for p in provs:
        md.append("| %s | `%s`%s | %s |" % (p["address"], p["current"], _ed(p["current_date"]),
                                            ", ".join("`%s`%s" % (o["file"], _ed(o["date"]))
                                                      for o in p["older"])))
    md.append("")
    lost = [p["address"] for p in provs if p.get("from_index")]
    if lost:
        md += ["* " + REGISTER_GAP % ", ".join(lost), ""]
    for u in ed.get("unmarked") or []:
        md.append("* ⚠️ %s: %d older edition row(s) carry no SUPERSEDED mark in the index - "
                  "`krokai intake` writes it." % (u["address"], u["rows"]))
    para = ed.get("paraphrases") or []
    if para:
        md += ["", "### Paragraphs citing a revised provision without a quotation", ""]
        md += ["* %s `%s`: «%s» (%s)" % (x["tier"], x["file"], x["excerpt"], ", ".join(x["provisions"]))
               for x in para[:200]]
    return md + [""]


def _unread_md(res):
    """K109: what `check` could not read, ABOVE the verdict table - a table read without it covers documents that
    were never examined."""
    nr = sorted(res.get("unread") or [], key=lambda u: (u["tier"], u["file"]))
    hard = [u for u in nr if u["kind"] != "format"]
    soft = [u for u in nr if u["kind"] == "format"]
    md = []
    if hard:
        md += ["## 🔴 NOT READ - %d document(s) whose text could not be read" % len(hard), "",
               "Nothing in these was examined, and no verdict in this report covers them. In tiers A and B they make "
               "`krokai check --strict` exit 3. Fix each one and run again.", "",
               "| tier | file | why |", "|---|---|---|"]
        md += ["| %s | `%s` | %s |" % (u["tier"], u["file"], u["why"].replace("|", "/")) for u in hard] + [""]
    if soft:
        md += ["## 🟡 NOT READ - %d file(s) in a format `check` does not read (tiers A and B)" % len(soft), "",
               "If you file one of these, its quotations were never checked: keep the text you file as .docx, .md or "
               ".txt in the drafts folder. Named here, never in the exit code.", "",
               "| tier | file |", "|---|---|"]
        md += ["| %s | `%s` |" % (u["tier"], u["file"]) for u in soft] + [""]
    return md


def _not_examined_md(res):
    recs = res.get("not_examined") or []
    if not recs:
        return []
    n = res.get("min_len") or 0
    md = ["## Not examined - what the verdicts in this report do not cover", "",
          "The verdicts are about the quotations of %d+ characters the extractor examined. A quoted "
          "phrase of two or more words under that length%s, and a paragraph that cites the law "
          "and carries no examined quotation (a heading, a line ending with a colon or a bare "
          "citation right before a quotation, and a bare citation line right after one, count "
          "as carrying it), and a paragraph with a quotation mark that pairs with nothing in the "
          "paragraph (a quotation running over a paragraph break, a typo), were NOT examined: a "
          "clean verdict says nothing about them. These counts are "
          "a reading list, not a finding - they never change the exit code (a NOT READ row is not a count: "
          "nothing in that file was examined - see the top of this report). A quoted single word "
          "is not counted." % (n, ", a Cyrillic phrase (drop_cyrillic_quotes is on)"
                               if res.get("drop_cyrillic") else ""), "",
          "| tier | file | examined | short phrases (beside a citation) | Cyrillic phrases | "
          "paragraphs citing the law, no quotation | paragraphs with an unpaired quotation mark |",
          "|---|---|---|---|---|---|---|"]
    recs = sorted(recs, key=lambda r: (r["tier"], r["file"]))
    for r in recs:
        s, sb, c, p, u = _ne_counts(r)
        md.append("| %s | `%s` | %d | %d (%d) | %d | %d | %d |"
                  % (r["tier"], r["file"], r["examined"], s, sb, c, p, u))
    for u in sorted(res.get("unread") or [], key=lambda u: (u["tier"], u["file"])):      # K109
        md.append("| %s | `%s` | NOT READ | - | - | - | - |" % (u["tier"], u["file"]))
    md.append("")

    def capped(items, cap):
        return items[:cap] + (["* ... and %d more" % (len(items) - cap)]
                              if len(items) > cap else [])

    for r in recs:
        if r["tier"] not in ("A", "B") or not (r["short"] or r["cyrillic"] or r["cited"]
                                               or r.get("unpaired")):
            continue
        md += ["### %s · `%s`" % (r["tier"], r["file"]), ""]
        bes = [x for x in r["short"] if x["cites"]]
        oth = [x for x in r["short"] if not x["cites"]]
        if bes:
            md += ["Short quoted phrases BESIDE a citation of law - check each by hand: "
                   "`krokai quote \"<phrase>\"`, then confirm the file it names is the provision "
                   "you cite:", ""]
            md += capped(['* "%s" - %s' % (x["text"], "; ".join(x["cites"])) for x in bes], 25)
            md.append("")
        if oth:
            md += ["Other short quoted phrases:", ""]
            md += capped(['* "%s"' % x["text"] for x in oth], 15) + [""]
        if r["cyrillic"]:
            md += ["Cyrillic quoted phrases (skipped because drop_cyrillic_quotes is on):", ""]
            md += capped(["* «%s»" % x for x in r["cyrillic"]], 10) + [""]
        if r["cited"]:
            md += ["Paragraphs citing the law with no examined quotation beside the citation - "
                   "what they say about the law rests on the reader, not on this check:", ""]
            md += capped(["* %s - %s" % ("; ".join(x["cites"]), x["excerpt"])
                          for x in r["cited"]], 25)
            md.append("")
        if r.get("unpaired"):
            md += ["Paragraphs with a quotation mark that pairs with nothing in the paragraph - "
                   "what it quotes was not examined. A quotation that runs over a paragraph break "
                   "is checked once each paragraph is quoted on its own, or once it is a "
                   "blockquote (`>`):", ""]
            md += capped(["* (%s) %s" % (_pl(x["marks"], "mark", "marks"), x["excerpt"])
                          for x in r["unpaired"]], 25)
            md.append("")
    return md


def ocr_counts(res):
    """K024: tier A+B rows read from an OCR text layer - clean, flagged, and NOT_FOUND whose cited
    source is one. One function, so the console line and REPORT.md cannot disagree."""
    out = {"clean": 0, "flagged": 0, "not_found": 0, "rows": [], "files": 0}
    files = set()
    for r in res["rows"]:
        if _tier_of(r) not in ("A", "B"):
            continue
        if r.get("ocr_layer"):
            files.add(r["where"])
            out["rows"].append(r)
            out["clean" if r["verdict"] in CLEAN else "flagged"] += 1
        elif r.get("ocr_cited"):
            out["rows"].append(r)
            out["not_found"] += 1
    out["files"] = len(files)
    return out


def _ocr_md(res, root, cap=60):
    o = ocr_counts(res)
    c = res["corpus"]
    ocr_files = c.ocr_files() if hasattr(c, "ocr_files") else []
    if not (o["rows"] or ocr_files):
        return []
    md = ["## Read from an OCR text layer - tiers A+B: %d clean, %d flagged, %d NOT FOUND"
          % (o["clean"], o["flagged"], o["not_found"]), "",
          "These verdicts were read from text an OCR engine produced from a scanned page, not from "
          "typeset text. A misread digit or name in that layer makes a wrong quotation verify and a "
          "right one fail. For each: %s. A flagged one may be the OCR's misread, not the drafter's "
          "- do not change the quotation to match the layer. (Advisory: the verdicts and the exit "
          "code are unchanged.)" % OCR_CHECK, ""]
    for r in o["rows"][:cap]:
        f = r["where"] or "; ".join(r.get("ocr_cited") or [])
        lay = r.get("ocr_layer")
        md += ["* **[%s] %s** · %s · `%s`%s" % (_tier_of(r), r["verdict"],
                                                "; ".join(r["cites"]) if r["cites"] else "no citation",
                                                f, " (%s)" % ocr_pages_cell(lay) if lay else ""),
               "  > %s" % r["quote"][:200].replace("\n", " "), ""]
    if len(o["rows"]) > cap:
        md += ["* … and %d more - `result.json` rows carry `ocr_layer` / `ocr_cited`"
               % (len(o["rows"]) - cap), ""]
    if ocr_files:
        md += ["Sources in the corpus whose text is an OCR layer - %d:" % len(ocr_files), ""]
        md += ["* `%s` (%s)" % (os.path.relpath(p, root), ocr_pages_cell(f))
               for p, f in ocr_files[:cap]]
        if len(ocr_files) > cap:
            md += ["* … and %d more (`krokai library`)" % (len(ocr_files) - cap)]
        md += [""]
    return md


def copy_counts(res):
    """K025: tier A+B rows whose source has another copy on the disk - those that read differently
    there (``disagree``) and those every copy confirms (``confirmed``). One function, so the console
    line and REPORT.md cannot disagree."""
    out = {"disagree": 0, "confirmed": 0, "rows": [], "files": 0}
    files = set()
    for r in res["rows"]:
        cs = r.get("copies") or []
        if _tier_of(r) not in ("A", "B") or not cs:
            continue
        if any(c["state"] == "disagree" for c in cs):
            out["disagree"] += 1
            out["rows"].append(r)
            files.add(r["where"])
        elif any(c["state"] == "agree" for c in cs):
            out["confirmed"] += 1
    out["files"] = len(files)
    return out


def copy_line(c, where):
    """K025: one copy's answer in words - the same sentence on the console, in REPORT.md and in
    `quote`, so the three cannot drift."""
    if c["state"] == "agree":
        return "`%s` reads it the same way (%s)" % (c["file"], c["verdict"])
    if c["state"] == "absent":
        return "`%s` does not hold this passage (%s)" % (c["file"], c["verdict"])
    pairs = "; ".join("quoted «%s», `%s` reads «%s»" % (q or "-", c["reading_from"], s or "-")
                      for q, s in (c.get("reading") or [])[:4])
    return ("`%s` gives %s where `%s` gives the verdict above%s"
            % (c["file"], c["verdict"], where, (" - " + pairs) if pairs else ""))


def _copies_md(res, cap=60):
    o = copy_counts(res)
    if not (o["disagree"] or o["confirmed"]):
        return []
    md = ["## Copies disagree - tiers A+B: %d quotation(s)" % o["disagree"], "",
          "The same document is on this disk more than once, and one of the copies is an OCR text "
          "layer (a second OCR run of one scan, the text extracted beside its PDF). These quotations "
          "read one way in one copy and another way in the other: one of the two copies is an OCR "
          "misread, and only the page image can say which. A clean verdict here rests on the copy "
          "that happened to be read. (Advisory: the verdicts and the exit code are unchanged.)", ""]
    for r in o["rows"][:cap]:
        md += ["* **[%s] %s** · %s · `%s`" % (_tier_of(r), r["verdict"],
                                              "; ".join(r["cites"]) if r["cites"] else "no citation",
                                              r["where"]),
               "  > %s" % r["quote"][:200].replace("\n", " ")]
        md += ["  * %s" % copy_line(c, r["where"]) for c in r["copies"]]
        md += [""]
    if len(o["rows"]) > cap:
        md += ["* … and %d more - `result.json` rows carry `copies`" % (len(o["rows"]) - cap), ""]
    if o["confirmed"]:
        md += ["Read the same way in every copy of their source: %d quotation(s) - a second reading "
               "of the same page agrees (it is not an independent source: a typo on the page is in "
               "both)." % o["confirmed"], ""]
    return md


ADVICE_HEAD = "What to do"                    # K346: REPORT.md's section of the console's advisory lines
# 🔴 K351 (2026-12-16): the decision FIRST - right after the few lines that say what the run reads - then the details,
# then the decision again. K346 put the decision and what to do in the LAST lines and said so in the first; a real
# petition's `check` printed tens of thousands of characters (a field study, 2026-12). What an agent's harness shows of
# a long output, Claude Code (code.claude.com/docs/en/tools-reference, «Output limits», read 2026-12-16, and measured
# on 2.1.335 with numbered lines): exit 0 past ~30 000 characters -> a file path and the first ~2 000 characters; a
# NONZERO exit past ~10 000 -> the first ~5 000 and the last ~5 000 characters of the first 30 000, and no file path -
# nothing after character 30 000 reaches the model. `check` exits nonzero whenever it gates (the filing profile a
# petition matter starts with, `--strict`, `--filing`), so on a long run the end of the output is the one part that is
# never shown. The first ~2 000 characters are shown in every case: the decision stands there.
CHECK_START = ("krokai check - the decision and what to do print right after the reading lines below, then the details, "
               "then the decision again at the end; result.json «decision» and «advice» and REPORT.md «Decision» and "
               "«%s» hold the same" % ADVICE_HEAD)
DETAILS_HEAD = ("details - what this run read and named, in the order it found them (the decision above stands again "
                "after them):")


class HeldOutput(io.TextIOBase):
    """K351: `check`'s console while it reads the matter (see CHECK_START). Every line is kept and printed AFTER the
    decision, as the details; the reading lines (citation packs, corpus, targets, the exhibits each pass reads) also go
    out at once and the progress lines only at once - a person watching a long run sees it move, and nothing long
    stands before the decision (measured on copies of two real petitions, K351b: well inside the first 2 000
    characters)."""
    LIVE = ("citation packs:", "corpus:", "targets:", "exhibits:")
    PROGRESS = re.compile(r"^\s+\.\.\.\d+/\d+ \(\d+ s\)$")
    encoding = "utf-8"

    def __init__(self, live):
        super().__init__()
        self.live, self.kept, self.shown, self._part = live, [], set(), ""

    def writable(self):
        return True

    def write(self, s):
        self._part += s
        while "\n" in self._part:
            line, self._part = self._part.split("\n", 1)
            progress = bool(self.PROGRESS.match(line))
            if progress or line.startswith(self.LIVE):
                self.live.write(line + "\n")
                self.live.flush()
                if not progress:
                    self.shown.add(len(self.kept))
            if not progress:
                self.kept.append(line)
        return len(s)

    def text(self, unseen=False):
        """The kept lines (`unseen`: only those that did not go out at once)."""
        kept = [ln for i, ln in enumerate(self.kept) if not (unseen and i in self.shown)]
        return "\n".join(kept + ([self._part] if self._part else []))

    @contextlib.contextmanager
    def hold(self):
        """stdout comes here for the duration; on an exception (a crash, Ctrl+C) the kept lines that did not go out at
        once are printed before it travels on - nothing read is lost, nothing is printed twice."""
        try:
            with contextlib.redirect_stdout(self):
                yield self
        except BaseException:
            rest = self.text(unseen=True)
            if rest.strip():
                self.live.write(rest + "\n")
                self.live.flush()
            raise


def progress_every(n):
    """K351: the number of quotations between two progress lines of `check` - at most ~10 lines whatever the matter's
    size, never more often than every 200. They go out before the decision (HeldOutput); one line every 200 quotations
    grows with the matter and would push the decision past the first 2 000 characters of a matter a few times the size
    of the real petitions measured (a field study, 2026-12)."""
    return max(200, -(-int(n) // 10))


def decision_block(dec, res, where):
    """K351: the decision lines, what to do about each count and the index of the advisory lines - printed right after
    the reading lines and again at the end (`where`: «below» at the head, «above» at the end)."""
    # K405c: right after the decision's own lines - a quotation the last check counted red that this one no longer
    # quotes while its words still stand (both profiles, never the exit code); `do_lines` can run long on a petition
    # K405d (D8): under the filing profile, one line - the criteria argued and how many a person's statement covers
    # K405f (D15): under the filing profile, where the signer's page stands - before `do_lines`, which can run long
    return [ln for ln in decision_mod.console_lines(dec) + seen_mod.console_lines(res.get("decision_register"))
            + DR.check_lines(res.get("decision_register"), (dec or {}).get("profile"))
            + signer_mod.console_lines(res)
            + decision_mod.do_lines(dec) + letters_filing_lines(dec, res)
            + [advice_line(res.get("advice"), where=where)] if ln]


def letters_filing_lines(dec, res, ind="   "):
    """K380e2 (design K380b D9): under the filing profile, the letters register's open items to read before filing
    (`letter_register.filing_lines`) - never in the decision line, never the exit code; [] under compat (the register's
    advisory line stands in the details there, as before)."""
    if (dec or {}).get("profile") != "filing":
        return []
    return lreg_mod.filing_lines(res.get("letters_register"), ind=ind)


def pdf_library_record(summary, root):
    """K351: what the PDF libraries logged while this run read (readers.engine_messages) - {count, by_file, lines, file}
    with each file relative to the matter; «lines» feed readers.ENGINE_LOG_FILE beside REPORT.md, never result.json.
    «file» is None when the libraries logged nothing: no log is written then."""
    def rel(p):
        if not p:
            return ""
        try:
            return os.path.relpath(p, root)
        except ValueError:                      # another drive (E-1098)
            return p
    s = summary or {}
    count = int(s.get("count") or 0)
    # 🔴 K351c (2026-12-16): K351b's measurement ran `check` twice on one matter; the second run took the exhibits' text
    # from the text cache, so the library logged nothing - and result.json still named the log, which was not there.
    # The record names a file only when this run writes it.
    return {"count": count,
            "by_file": {rel(p): n for p, n in (s.get("by_file") or {}).items()},
            "lines": [(rel(p), name, msg) for p, name, msg in s.get("lines") or ()],
            "file": ENGINE_LOG_FILE if count else None}


def pdf_library_line(rec):
    """K351: the one console line (an «ℹ» advisory) for what the PDF libraries logged - never the messages themselves."""
    rec = rec or {}
    if not rec.get("count"):
        return ""
    named = [(f, n) for f, n in (rec.get("by_file") or {}).items() if f]
    most = " (the most: %s, %d)" % named[0] if named else ""
    return ("ℹ PDF LIBRARY MESSAGES: the PDF library logged %d message(s) while this run read %d file(s)%s - its own "
            "notes on fonts and streams it worked around, not a krokai finding; a file krokai could not read is named "
            "NOT READ. Each one per file in %s beside REPORT.md."
            % (rec["count"], len(named), most, rec.get("file") or ENGINE_LOG_FILE))


def write_pdf_library_log(rec, out_dir):
    """K351: readers.ENGINE_LOG_FILE in the report folder - the count per file, then every message kept; None when the
    libraries logged nothing (no file is written, and an older run's log in the same folder is removed)."""
    rec = rec or {}
    if not rec.get("count"):
        # 🔴 K351c: a report folder used again (`check --out <the same folder>`) kept the previous run's log under this
        # name, beside a REPORT.md and a result.json that say nothing about it - it read as this run's. The folder's
        # files are krokai's own (REPORT.md and result.json are rewritten in place the same way), so the old log goes.
        old = os.path.join(out_dir, ENGINE_LOG_FILE)
        if os.path.isfile(old):
            try:
                os.remove(old)
            except OSError:                     # held open elsewhere - nothing this run can do about it
                pass
        return None
    lines = ["# What the PDF libraries logged while `krokai check` read this matter - their own messages, not krokai's",
             "# findings. %d message(s); per file, most first:" % rec["count"]]
    lines += ["#   %6d  %s" % (n, f or "(a file not named)") for f, n in (rec.get("by_file") or {}).items()]
    kept = rec.get("lines") or []
    if len(kept) < rec["count"]:
        lines.append("# the first %d messages follow (file, logger, message)" % len(kept))
    lines += ["%s\t%s\t%s" % (f or "-", name, msg) for f, name, msg in kept]
    path = os.path.join(out_dir, rec.get("file") or ENGINE_LOG_FILE)
    io.open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    return path


LEVELS = (("🔴", "red"), ("🟡", "yellow"), ("?", "not checked"), ("ℹ", "info"), ("✅", "ok"))
KEY_LABEL = {"mixed": "QUOTED BOTH CLEAN AND FLAGGED", "address": "NO_NEARBY_CITATION"}
MIXED_HEAD = "One provision, two texts"         # REPORT.md's section of the «quoted both CLEAN and FLAGGED» groups
MIXED_SHOWN = 5                                 # K351: the console prints this many of them; the rest stand in files


def _level(line):
    s = line.lstrip()
    return next((name for mark, name in LEVELS if s.startswith(mark)), "note")


def _advice_head(a):
    """The short name of one advisory line: its capitals up to the first «,» or «:» («ATTACHED EXHIBITS»), else the
    name of its key."""
    s = a["text"].lstrip("🔴🟡?ℹ✅️ ")
    cut = min([i for i in (s.find(","), s.find(":")) if i > 0] or [len(s)])
    return KEY_LABEL.get(a["key"]) or (s[:cut] if cut <= 40 else a["key"].replace("_", " ").upper())


def advice_line(advice, cap=8, where="above"):
    """K346: the one line `check` prints after the decision - which advisory lines stand in the details and where they
    stand word for word, so an agent reading only the output's start or its last lines learns they exist (K351: «below»
    at the head of the output, «above» at its end)."""
    heads, n = [], {}
    for a in advice or ():
        h = _advice_head(a)
        if h not in n:
            heads.append(h)
        n[h] = n.get(h, 0) + 1
    if not heads:
        return ""
    names = ["%s%s" % (h, " (%d lines)" % n[h] if n[h] > 1 else "") for h in heads]
    return ("advisory lines %s, word for word in result.json «advice» and REPORT.md «%s»: %s%s"
            % (where, ADVICE_HEAD, " · ".join(names[:cap]), " and %d more" % (len(names) - cap) if len(names) > cap
               else ""))


def advice_md(res):
    """K346: REPORT.md «What to do» - the console's advisory lines word for word, in the console's order."""
    adv = res.get("advice") or []
    if not adv:
        return []
    return (["## %s - %d advisory line(s), word for word as the console printed them" % (ADVICE_HEAD, len(adv)), "",
             "result.json carries the same lines under «advice» (each with its key and level); the counts behind the "
             "decision carry their own «what to do» in «Decision» above.", ""]
            + ["* `%s` %s" % (a["key"], a["text"]) for a in adv] + [""])


def print_summary(res, lang="en", printer=print):
    grid = res["grid"]
    # 🔴 K346: every advisory line below is printed AND kept - result.json «advice» and REPORT.md «What to do» carry the
    # same words from this one place. Measured (a field study, 2026-12-10/11): an agent read result.json by its own code
    # dozens of times and the console through `tail`; the advisories stood on the console alone, and a long list printed
    # after them pushed them out of the tail it read.
    advice = res["advice"] = []

    def say(key, line, show=True):
        if show:                                # K351: a long family prints its first lines - every one is kept
            printer(line)
        advice.append({"key": key, "level": _level(line), "text": line.strip()})
    printer("\n%-25s %7s %7s %7s %7s" % ("verdict", "A filed", "B guides", "C research", "D tool"))
    for s in ORDER:
        n = sum(grid[t][s] for t in "ABCD")
        if not n:
            continue
        # 🔴 R76: MARK was a table only the self-test read - «tested decoration» (F9). It now
        # prefixes every summary row, so a DANGEROUS verdict is visibly marked in the one
        # place every run prints.
        printer("%s %-22s %7d %7d %7d %7d"
                % (MARK.get(s, "  "), label(s, lang),
                   grid["A"][s], grid["B"][s], grid["C"][s], grid["D"][s]))
    ab_bad = sum(grid[t][s] for t in "AB" for s in DANGEROUS)
    printer("\n🔴 needs a human in tiers A+B: %d" % ab_bad)

    # 🔴 Counted and printed SEPARATELY, never folded into either total. Reporting it with the
    # red count buries the real misses - measured at 20 of 37 on a real filing - and reporting it
    # with the green count would call "I could not check this" a pass. It is its own line because
    # it is its own fact, and it comes with the only action that resolves it.
    ab_unknown = sum(grid[t][s] for t in "AB" for s in UNCHECKABLE)
    if ab_unknown:
        say("not_checked", "? NOT CHECKED in tiers A+B: %d - the address beside them names sources you have "
                "not downloaded. This is neither a pass nor an accusation; get the sources and "
                "run again. `krokai library` lists what is missing." % ab_unknown)
    # 🔴 K109: its own line, like the one above and for the same reason - folded into «needs a human» it would read
    # as a finding, left out it reads as a pass, and it is neither: nothing in these documents was examined.
    nr = [u for u in res.get("unread") or [] if u["tier"] in ("A", "B")]
    hard = [u["file"] for u in nr if u["kind"] != "format"]
    soft = [u["file"] for u in nr if u["kind"] == "format"]
    if hard:
        say("unread", "🔴 NOT READ in tiers A+B: %d document(s) - nothing in them was checked, so no count above covers "
                "them: %s. The reason for each is listed above; fix it and run again (`--strict` exits 3)."
                % (len(hard), ", ".join(hard[:5]) + (" and %d more" % (len(hard) - 5) if len(hard) > 5 else "")))
    if soft:
        say("unread", "🟡 NOT READ in tiers A+B: %d file(s) in a format `check` does not read: %s - if you file one, its "
                "quotations were never checked; keep the text you file as .docx, .md or .txt."
                % (len(soft), ", ".join(soft[:5]) + (" and %d more" % (len(soft) - 5) if len(soft) > 5 else "")))

    # K024: advisory, never in the returned counts (the exit code): which verdicts were read from
    # an OCR layer - a clean one may rest on a misread digit, a flagged one may BE the misread.
    o = ocr_counts(res)
    if o["clean"]:
        say("ocr_layers", "🟡 OCR TEXT LAYER, tiers A+B: %d clean quotation(s) matched what an OCR engine read "
                          "(%d file(s)) - %s. REPORT.md lists them." % (o["clean"], o["files"], OCR_CHECK))
    if o["flagged"]:
        say("ocr_layers", "🟡 OCR TEXT LAYER, tiers A+B: %d flagged quotation(s) were compared with an OCR "
                          "layer - the difference may be the OCR's misread, not the drafter's: compare with "
                          "the page image before changing the quotation." % o["flagged"])
    if o["not_found"]:
        say("ocr_layers", "🟡 OCR TEXT LAYER, tiers A+B: %d NOT FOUND cite a source whose text is an OCR layer "
                          "- rule out cause 3 (an OCR misread) before fabrication." % o["not_found"])
    # K096: advisory as well - a NOT FOUND may quote a picture's words that were never in the text.
    nf = sum(1 for r in res["rows"] if r["verdict"] == "NOT_FOUND")
    pics = res["corpus"].picture_files() if hasattr(res["corpus"], "picture_files") else []
    if nf and pics:
        say("picture_pages", "🟡 PICTURE PAGES: %d indexed file(s) have pages whose words are in a picture, not in "
                "the text - %d NOT FOUND may quote one of them (REPORT.md lists the pages)."
                % (len(pics), nf))
    # K183 / K180b / K222b / K268b / K374: advisories as well - ADVISORY_TABLE's main slot (K402), one line each that
    # could not run (K222d).
    advisories_console(res, say, "main")
    # K091b: advisory as well - a flagged quotation whose words stand in a file the corpus left out as our own writing.
    lo = [r for r in res["rows"] if r.get("left_out") and _tier_of(r) in ("A", "B")]
    if lo:
        files = sorted({h["file"] for r in lo for h in r["left_out"]})
        say("left_out", "🟡 LEFT OUT, tiers A+B: %d flagged quotation(s) stand in a file the corpus left out as our own "
                "writing (%s) - REPORT.md names the file and why it was left out. %s"
                % (len(lo), ", ".join(files[:3]) + (" and %d more" % (len(files) - 3) if len(files) > 3 else ""),
                   LEFT_OUT_DO))
    # K192: advisory - a shipped pack this matter does not load knows citations in the drafts.
    for d in res.get("packs_not_loaded") or []:
        say("packs_not_loaded", "🟡 PACK NOT LOADED: %s (%s) - %d citation(s) of its kind stand in your drafts (%s); %d quotation(s) stand "
                "near one - their address and kind were decided without it. Add \"%s\" to \"citation_packs\" in casefile.json and run "
                "again (REPORT.md «%s»)." % (d["pack"], d["what"], d["cites"], ", ".join("«%s»" % c for c in d["examples"]),
                                             d["quotations"], d["pack"], PACKS_HEAD))
    # K089b: advisory as well - flagged verdicts given while sources on disk stood unread (a bare install, a cipher).
    nrd = res.get("not_read") or []
    fl = [r for r in res["rows"] if r.get("sources_not_read") and _tier_of(r) in ("A", "B")]
    if nrd and fl:
        dos = []
        for d in nrd:
            if d["do"] not in dos:
                dos.append(d["do"])
        files = [d["file"] for d in nrd]
        say("corpus_not_read", "🟡 NOT READ by this install, tiers A+B: %d flagged quotation(s) were graded while %d source file(s) on "
                "disk stood unread (%s) - their words may stand there; REPORT.md «Sources this install could not "
                "read» says why for each. %s"
                % (len(fl), len(nrd), ", ".join(files[:3]) + (" and %d more" % (len(files) - 3) if len(files) > 3
                                                              else ""), "  ".join(dos[:2])))
    # K097: a quotation cut in two pieces that stand beside each other is graded as one.
    sp = res.get("splits") or []
    if sp:
        say("splits", "ℹ SPLIT QUOTATIONS: %d quotation(s) are pieces of one source passage quoted right beside "
                "each other - graded together (%d at every place they are used); REPORT.md «Split "
                "quotations read together» lists them." % (len(sp), sum(1 for j in sp if j["places"] == j["of"])))
    # K020b: a quotation filed at two places whose citation right beside one of them lacks the words - that place named.
    pdr = [r for r in res["rows"] if (r.get("place_disagrees") or {}).get("places")]
    if pdr:
        p0 = pdr[0]["place_disagrees"]["places"][0]
        say("places", "🔴 PLACES DISAGREE: %d quotation(s) stand at two or more places, and the citation right beside "
                      "one of them does not hold the words another place's citation holds - first at `%s` line %d "
                      "(%s); REPORT.md «Difference» names every place." % (len(pdr), p0["file"], p0["line"],
                                                                            "; ".join(p0["cites"])))
    # K111b: a pincite naming a page the words are not on - its own line, whatever the verdict; never in the counts.
    pl = pin_mod.console_line(res["rows"])
    if pl:
        say("pincite", pl)
    # K198b: a cited subsection path the section does not print, a quotation under another subsection - its own line,
    # whatever the verdict; never in the counts or the exit code (`subsections` says why). K402: the table's slot.
    advisories_console(res, say, "subsections")
    # K046: sentences that cite the fact bank - a red one in tiers A+B counts in the exit code below.
    for ln in facts_mod.console_lines(res.get("facts")):
        say("facts", ln)
    ab_bad += facts_mod.red_count(res.get("facts"))
    advisories_console(res, say, "salary")                        # K271b: advisory - never added to ab_bad (K402 slot)
    # K025: advisory too - a quotation that reads differently in another copy of its source.
    cc = copy_counts(res)
    if cc["disagree"]:
        say("copies", "🟡 COPIES DISAGREE, tiers A+B: %d quotation(s) read differently in another copy of "
                "the same document (%d file(s)) - one of the copies is an OCR misread: compare both "
                "with the page image. REPORT.md shows both readings." % (cc["disagree"], cc["files"]))
    if cc["confirmed"]:
        say("copies", "✅ SECOND COPY, tiers A+B: %d quotation(s) read the same way in every copy of their "
                "source." % cc["confirmed"])
    pl = pdf_library_line(res.get("pdf_library"))      # K351: the PDF libraries' own messages - a file, never the console
    if pl:
        say("pdf_library", pl)

    # 🔴 K351: the console prints the first MIXED_SHOWN of these word for word and one line for the rest; result.json
    # «advice», REPORT.md «What to do» and REPORT.md «One provision, two texts» keep every one. Measured on copies of
    # two real petitions (K351b, 2026-12-16): this family ran to dozens of lines, each repeating one sentence - about
    # half of what the console printed once the PDF library's log went to its file.
    mixed = res.get("mixed") or []
    for i, (lbl, clean, flagged) in enumerate(mixed):
        say("mixed", "🔴 %s is quoted both CLEAN (%d) and FLAGGED (%d) in this matter - the flagged "
                "copies are the same provision. Fix EVERY occurrence, not the first: measured, a "
                "correction landed in a memo body and missed the exhibit caption below it."
                % (lbl, len(clean), len(flagged)), show=i < MIXED_SHOWN)
    if len(mixed) > MIXED_SHOWN:
        printer("   ... and %d more quoted both CLEAN and FLAGGED - each one word for word in result.json «advice» and "
                "REPORT.md «%s», their quotations side by side in REPORT.md «%s»"
                % (len(mixed) - MIXED_SHOWN, ADVICE_HEAD, MIXED_HEAD))

    astat = {}
    for r in res["rows"]:
        a = r.get("address")
        if a:
            astat[a["status"]] = astat.get(a["status"], 0) + 1
    if astat:
        printer("address binding (found quotations only): "
                + " · ".join("%s %d" % (k, v) for k, v in sorted(astat.items())))
        (say if astat.get("NO_NEARBY_CITATION") else lambda _k, ln: printer(ln))(          # K346: kept when it applies
            "address", "   NO_NEARBY_CITATION on something you file means DO NOT award a green: there is "
                       "no address to check.")
    # 🔴 BOTH numbers, because the EXIT CODE is the surface a hook and a CI job read, and it used
    # to be driven by `ab_bad` alone. A reviewer put it precisely: cite a source you do not have,
    # and a fabricated quotation lands in `NO_SOURCE_ON_DISK`, the headline count reads
    # "needs a human: 0", and `krokai check --strict` exits 0. The separate line was visible to a
    # person and invisible to the machine, which is the half that actually gates anything.
    return ab_bad, ab_unknown


NOT_READ_HEAD = "Sources this install could not read"


PACKS_HEAD = "Citation packs this matter does not load"


def _packs_md(res):
    """K192: the shipped packs this matter does not load whose citations stand in the drafts - above the verdicts, because
    the address and the kind of a quotation near one were given without that pack."""
    pl = res.get("packs_not_loaded") or []
    if not pl:
        return []
    md = ["## 🟡 %s - %d" % (PACKS_HEAD, len(pl)), "",
          "Your drafts cite law of a kind a pack this install ships knows, and this matter does not load that pack "
          "(casefile.json «citation_packs»; `krokai init` now writes every shipped pack, and a matter made before "
          "that keeps its own list). A quotation near such a citation got its address and kind without it (a miss "
          "attached to one is named in its row). Add the pack and run again - nothing else changes:", ""]
    md += ['* **%s** (%s): %d citation(s) in the drafts, e.g. %s; %d quotation(s) near one. Add `"%s"`.'
           % (d["pack"], d["what"], d["cites"], ", ".join("«%s»" % c for c in d["examples"]), d["quotations"], d["pack"])
           for d in pl]
    return md + [""]


def _not_read_md(res, cap=60):
    """K089b: the sources on disk whose text this install did not read - above the verdicts, because each flagged verdict
    below was given without them."""
    nr = res.get("not_read") or []
    if not nr:
        return []
    md = ["## 🟡 %s - %d" % (NOT_READ_HEAD, len(nr)), "",
          "These files are on disk, and their text was never read (or was read as a broken font's cipher), so the "
          "verdicts below were given without them: a quotation of one of them reads NOT FOUND - the shape a fabrication "
          "makes - although its words may stand there. Make them readable and run again; the verdicts themselves are "
          "what the files that WERE read can prove.", ""]
    md += ["* `%s` %s %s" % (d["file"], d["why"], d["do"]) for d in nr[:cap]]
    if len(nr) > cap:
        md += ["* … and %d more (`result.json` `corpus_not_read`)" % (len(nr) - cap)]
    return md + [""]


def _not_read_row(n, nr):
    """K089b: the line under a flagged row - the unread files, by name, up to three."""
    names = ", ".join("`%s`" % d["file"] for d in nr[:3]) + (" and %d more" % (n - 3) if n > 3 else "")
    return ("**Not read by this install:** %s - these words may stand there (why, and the command that makes each "
            "readable: «%s»)." % (names, NOT_READ_HEAD))


def write_report(res, cfg, out_dir, lang="en"):
    os.makedirs(out_dir, exist_ok=True)
    c = res["corpus"]
    grid = res["grid"]
    dec = res.get("decision") or decision_mod.both(res)          # K226b: `check` decides before it writes
    # 🔴 K405e (design K405b D4, D12): the reading list's entries FIRST - each entry's reading key goes on its result.json
    # row and into the record `close` and `krokai decide read` read, and the reads a person recorded leave a part-2 entry
    # out of the list only while the words they were recorded for stand; REPORT.md's «Decision register» counts them.
    # Never the decision or the exit code (D7): both are made above, from the rows alone.
    from . import reading as reading_mod
    entries = reading_mod.build(res)
    res["reading_keys"] = DR.key_entries(entries)
    try:
        reads, told_reads = DR.reads_now(cfg.root, entries)
    except Exception as exc:                                          # noqa: BLE001 - a view never costs the check
        reads, told_reads = {}, {"problem": "%s: %s" % (type(exc).__name__, exc)}
    if told_reads is not None and isinstance(res.get("decision_register"), dict):
        res["decision_register"].setdefault("told", {})["reads"] = told_reads
    kmap = {e["index"]: {"key": e["key"], "reading_part": 1 if e["flagged"] else 2} for e in entries if e.get("key")}
    lfl = letters_filing_lines(dec, res, ind="* ")               # K380e2: the register's lines to read, under filing
    lfl = lfl + [""] if lfl else []
    md = [
        "<!-- %s : generated by `krokai check`. Not a primary source and not our argument: "
        "quotations from this file must never be counted in tier A or B. -->" % SENTINEL,
        "# Citation check", "",
        REPORT_IS_RECORD + " " + QUOTED_IS_DATA, "",                # K413: the record, and quoted text is data
        # K114 (G4): every round names its grader - after an upgrade two rounds of one matter can
        # differ, and before this line nothing on the page said the grader had changed. K226b: and its BUILD - a clone
        # of unreleased code said the version of the release before it.
        "Graded by **krokai %s** (%s). Another version can grade the same quotation differently; compare "
        "rounds graded by one version." % (__version__, decision_mod.build()), "",
    ] + decision_mod.report_md(dec) + lfl + seen_mod.report_md(res.get("decision_register")) + advice_md(res) + [
        # K346: what to do, right below it; K380e2: the letters; K405c: «Decision register» right after «Decision»
        "Corpus: **primary sources only** - %d files, %.1f MB. Excluded as our own derived text: "
        "%d. Without a text layer: %d."
        % (len(c.paths), len(c.joined) / 1e6, len(c.excluded_derived), len(c.excluded_stub)), "",
        "🔴 Tier **D** is this tool's own output and outside reviewers' answers. It is checked but "
        "never mixed with what you file: in one measured run a single archived report produced "
        "1 443 of 1 606 misses.", "",
    ] + _unread_md(res) + _not_read_md(res) + _packs_md(res) + [  # K109 / K089b / K192: above the verdicts, never below
        "| verdict | A filed | B guides | C research | D tool | what it means |",
        "|---|---|---|---|---|---|",
    ]
    for s in ORDER:
        if not sum(grid[t][s] for t in "ABCD"):
            continue
        md.append("| %s | %d | %d | %d | %d | %s |"
                  % (label(s, lang), grid["A"][s], grid["B"][s], grid["C"][s], grid["D"][s],
                     meaning(s, lang)))
    md.append("")
    md += _not_examined_md(res)
    md += _markers_md(res)
    from .placeholders import report_md as placeholders_md        # K052
    md += placeholders_md(res.get("placeholders"))
    md += _editions_md(res)
    md += eoir_mod.report_md(res.get("decisions"))                # K043b
    md += cl_mod.report_md(res.get("federal"))                    # K043c
    md += aao_mod.report_md(res.get("aao"))                       # K042b
    md += advisories_md(res, "pm_history")                        # K044b (K402: the table's slots from here on)
    md += pin_mod.report_md(res["rows"])                          # K111b: every verdict, VERIFIED included
    md += advisories_md(res, "subsections")                       # K198b: every verdict as well
    md += cur_mod.report_md(res.get("currency"))                  # K193b
    md += _ocr_md(res, cfg.root)                                  # K024
    md += _copies_md(res)                                         # K025
    md += _splits_md(res)                                         # K097
    md += facts_mod.report_md(res.get("facts"))                   # K046
    md += advisories_md(res, "salary")                            # K271b
    md += advisories_md(res, "main")                              # K183, K180b, K222b, K268b, K374 - and a new advisory

    if c.excluded_derived:
        dwhy = getattr(c, "derived_why", {})                          # K091: the reason, per file
        from .corpus import LIBRARY_INDEX, INDEX_COPY
        # K053: the library index is in this list on every matter `init` made - `keep_sources` is not its lever (its
        # own line names the lever), so the advice stands only above files a rule may have taken for ours.
        keepable = [p for p in c.excluded_derived if dwhy.get(p) not in (LIBRARY_INDEX, INDEX_COPY)]
        md += ["## Excluded from the corpus as our own derived text", "",
               ('A primary source in this list? Name it in `"keep_sources"` in casefile.json (a file name or a '
                "glob) - it is then indexed and listed below as kept. " if keepable else "")
               + "A quotation of a file left out here comes back NOT_FOUND.", ""]
        md += ["* `%s`%s" % (os.path.relpath(p, cfg.root), " - %s" % dwhy[p] if dwhy.get(p) else "")
               for p in c.excluded_derived] + [""]
    if getattr(c, "kept", None):
        md += ['## Kept as primary sources by `"keep_sources"`', "",
               "A rule would have left these out; casefile.json keeps them.", ""]
        md += ["* `%s` - %s" % (os.path.relpath(p, cfg.root), why) for p, why in c.kept] + [""]
    if getattr(c, "titled", None):                                # K132
        md += ["## Indexed although the name rule would leave them out", "",
               "Each name carries a word of our own working files (analysis, review …), and the word is the "
               "document's own official title, printed by its own page. Your own writing in this list? Give its "
               "name a word of your own (`…-notes`) or move it out of the sources folder - it is then left out.", ""]
        md += ["* `%s` - %s" % (os.path.relpath(p, cfg.root), why) for p, why in c.titled] + [""]
    if c.excluded_stub:
        md += ["## Corpus files with no text layer", "",
               "A scan without OCR, or a stub. A quotation from these yields a FALSE miss. "
               "🔴 %s." % OCR_HOW, ""]                                  # K098c: language + mode
        why = getattr(c, "stub_why", {})                              # K093: the reason, per file
        md += ["* `%s`%s" % (os.path.relpath(p, cfg.root), " - %s" % why[p] if why.get(p) else "")
               for p in c.excluded_stub] + [""]
    pics = c.picture_files() if hasattr(c, "picture_files") else []        # K096
    if pics:
        md += ["## Indexed files with picture pages", "",
               "These files ARE searched - but on the pages named here %s." % PICTURE_ADVICE, ""]
        md += ["* `%s` - %s; page %d: %s" % (os.path.relpath(p, cfg.root), picture_pages_cell(f),
                                               f["flagged"][0][0], f["flagged"][0][1]) for p, f in pics[:60]]
        if len(pics) > 60:
            md += ["* … and %d more (`krokai library`; `result.json` `picture_pages`)" % (len(pics) - 60)]
        md += [""]

    if res.get("mixed"):
        md += ["## 🔴 %s" % MIXED_HEAD, "",
               "The same provision is quoted both clean and flagged somewhere in this matter. "
               "These pairs are invisible in a per-quotation list - the two copies can sit pages "
               "or files apart - and the measured way this happens is a correction applied to one "
               "occurrence and not the others. **Fix every occurrence, not the first.** "
               "(A quotation with several citations beside it joins each group - read the pair "
               "before editing anything; this section prompts a comparison, it does not accuse.)",
               ""]
        for lbl, clean, flagged in res["mixed"]:
            md += ["### %s — clean ×%d, flagged ×%d" % (lbl, len(clean), len(flagged)), ""]
            for r in flagged[:4]:
                files = ", ".join(sorted({s["file"] for s in r["sites"]})[:3])
                md += ["* **%s** in %s" % (r["verdict"], files),
                       "  > %s" % r["quote"][:220].replace("\n", " "), ""]

    for st in ORDER:
        if st in ("VERIFIED", "ASSEMBLED"):
            continue
        sel = [r for r in res["rows"] if r["verdict"] == st]
        if not sel:
            continue
        md += ["", "## %s - %d (A %d · B %d · C %d · D %d)"
               % (label(st, lang), len(sel), grid["A"][st], grid["B"][st], grid["C"][st],
                  grid["D"][st]), "", meaning(st, lang), ""]
        if st == "NOT_FOUND" and pics:                                # K096: cause 3, live here
            md += ["🟡 %d indexed file(s) have PICTURE PAGES (listed under «Indexed files with picture "
                   "pages»): a quotation of a picture's words reads NOT FOUND here - look at those pages "
                   "before calling a quotation invented." % len(pics), ""]
        if res.get("not_read") and st not in CLEAN:                   # K089b: cause 1, live here
            md += ["🟡 %d source file(s) on disk were never read by this install (listed under «%s»): a quotation of "
                   "one of them reads %s here although its words may stand there - make them readable before calling "
                   "a quotation invented." % (len(res["not_read"]), NOT_READ_HEAD, label(st, lang)), ""]
        for j, r in enumerate(sel, 1):
            md += ["### %d. [%s] %s" % (j, _tier_of(r),
                                        "; ".join(r["cites"]) if r["cites"] else
                                        "no citation printed beside it"),
                   "", "> %s" % r["quote"].replace("\n", " "), ""]
            if r.get("detail"):
                md += ["**Difference:** %s" % r["detail"], ""]
            if r.get("kind"):
                md += ["**Kind of miss:** %s" % r["kind"], ""]
            for x in r.get("exhibit") or ():                                         # K183
                md += ["**Asked of its exhibit:** %s" % exq_mod.entry_text(x, exq_mod.law_where(r)), ""]   # K444
            a = r.get("address")
            if a and a["status"] != "MATCHED":
                md += ["**Address:** %s%s" % (a["status"],
                                              (" - cited " + "; ".join(a["keys"])) if a.get("keys") else ""),
                       ""]
            if r.get("left_out"):                                                     # K091b
                md += ["**On disk, but LEFT OUT of the corpus:** %s" % left_out_line(r["left_out"]), ""]
            if r.get("sources_not_read"):                                             # K089b
                md += [_not_read_row(r["sources_not_read"], res.get("not_read") or []), ""]
            md += used_in(r["sites"])                                                    # K278
            if r["where"]:
                md += ["", "Found in: `%s`%s%s%s" % (r["where"], " - %s" % r["page"]["label"]
                                                     if r.get("page") else "",
                                                     " · %s" % r["zone"]["label"] if r.get("zone") else "",
                                                     pin_mod.found_in(r))]                  # K111b
                if r.get("ocr_layer"):
                    md += ["", "🟡 %s. The difference may be the OCR's misread, not the drafter's."
                           % ocr_label(r["ocr_layer"])]
                for cp in r.get("copies") or []:
                    if cp["state"] == "disagree":
                        md += ["", "🟡 COPIES DISAGREE: %s." % copy_line(cp, r["where"])]
            md += [""]

    report_md = os.path.join(out_dir, "REPORT.md")
    io.open(report_md, "w", encoding="utf-8", newline="\n").write("\n".join(md))
    write_pdf_library_log(res.get("pdf_library"), out_dir)         # K351: beside REPORT.md, never on the console

    shas = res.get("draft_sha256") or {}
    decides = decision_mod.row_decides(res)                       # K400: per row, from `decide`'s own judgement
    payload = {"generated_by": SENTINEL,
               # 🔴 K400: the contract's number (`resultjson` - keys may be added without a new one), then the gating
               # profile's work list - an agent that reads the start of the file stops at what to do, row by row
               # (f52 3.3), before the advisory prose.
               "schema": resultjson.SCHEMA,
               "to_do": decision_mod.to_do(dec, decides, res["rows"]),
               # 🔴 K346: then the console's advisory lines word for word ({key, level, text}). An agent that reads
               # this file by its own code, by `head` or by a tool that shows only its start meets them before the rows
               # (agents read the first chunk of a tool's answer and do not ask for the next: arXiv 2608.26130).
               "advice": res.get("advice") or [],
               # K226b: the decision of both profiles, the krokai version and the BUILD that made it, and the drafts'
               # sha256 as read - a result.json names what it decided and on which bytes
               "decision": decision_mod.record(dec),
               # 🔴 K405c (design K405b D13): what krokai SAW comparing this check with the last one - never «decisions»,
               # which is K043b's I&N Dec. citations; K405d adds what it was TOLD («told»)
               "decision_register": res.get("decision_register") or {"seen": seen_mod.empty()},
               # K378c (D7): each recorded translation - its certificate's file state and pages, what krokai read in
               # the certificate's words and the translation's, and the rows whose filing pass rests on it
               "translations": _translations_json(res, decides),
               "drafts": [{"tier": t, "file": rel, "sha256": shas[rel]} for t, rel, _n in res.get("per_file") or []
                          if rel in shas],
               # K400: each row's class and what each profile decided for it - the decision's own per-row rule;
               # K405e: the reading key and part of its READING-LIST.md entry (`krokai decide read` takes a part-2 key)
               "rows": [dict({k: v for k, v in r.items() if k not in ("where_abs", "class", "decides", "key",
                                                                     "reading_part")},
                             **{"class": decision_mod.row_class(r), "decides": dd}, **kmap.get(i, {}))
                        for i, (r, dd) in enumerate(zip(res["rows"], decides))],
               "grid": grid, "per_file": res["per_file"],
               "not_examined": res.get("not_examined") or [],
               "unread": res.get("unread") or [],                                          # K109
               "own_files": res.get("own_files") or [],                                    # K332
               "exhibit_refs": res.get("exhibit_refs") or {},                              # K332
               "corpus_not_read": res.get("not_read") or [],                               # K089b: SOURCES not read
               "packs_not_loaded": res.get("packs_not_loaded") or [],                      # K192
               "markers": {k: (res.get("markers") or {}).get(k) or [] for k in ("open", "gone")},
               "placeholders": res.get("placeholders") or {},                              # K052
               **advisories_json(res, "main"),                     # K402: K183, K180b, K222b, K268b, K374, K271b, K198b
               "currency": res.get("currency") or {},                                      # K193b
               "editions": res.get("editions") or {},
               "decisions": res.get("decisions") or {},                                     # K043b
               "federal": res.get("federal") or {},                                         # K043c
               "aao": res.get("aao") or {},                                                 # K042b
               **advisories_json(res, "late"),                                              # K044b (K402 slot)
               "corpus_files": len(c.paths),
               "corpus_derived": [os.path.relpath(p, cfg.root) for p in c.excluded_derived],
               "corpus_derived_why": {os.path.relpath(p, cfg.root): w                      # K091
                                      for p, w in getattr(c, "derived_why", {}).items()},
               "corpus_kept": [{"file": os.path.relpath(p, cfg.root), "why": w} for p, w in getattr(c, "kept", [])],
               "corpus_titled": [{"file": os.path.relpath(p, cfg.root), "why": w}                  # K132
                                 for p, w in getattr(c, "titled", [])],
               "corpus_no_text_layer": [os.path.relpath(p, cfg.root) for p in c.excluded_stub],
               "ocr_layers": [dict(f, file=os.path.relpath(p, cfg.root))
                              for p, f in (c.ocr_files() if hasattr(c, "ocr_files") else [])],
               # K096: pages whose words are in a picture or drawn as shapes, not in the text
               "picture_pages": [{"file": os.path.relpath(p, cfg.root), "pages": [n for n, _w in f["flagged"]],
                                  "of": f["pages"], "why": {str(n): w for n, w in f["flagged"]}}
                                 for p, f in pics],
               "copies": {k: v for k, v in copy_counts(res).items() if k != "rows"},
               # K351: what the PDF libraries logged while reading - counts here, the messages in their own file
               "pdf_library": {k: v for k, v in (res.get("pdf_library") or {}).items() if k != "lines"},
               # K046: every [F-nnn] reference of the drafts, graded against the fact bank
               "facts": (res.get("facts") or {}).get("refs") or [],
               "seconds": res["seconds"]}
    # K400: every path relative to the matter with «/» (Windows wrote «\» in some keys and «/» in others)
    json.dump(resultjson.posix(payload), io.open(os.path.join(out_dir, "result.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    # K047: every quotation of the filed tier beside its source passage - flagged first, then the rest by the
    # facts noted (reading.py says why there is no verdict label beside a clean one). Written on EVERY run,
    # a clean one included: the clean quotations are the ones nobody opens again. K405e: built at the top (the keys).
    rpath, rcounts = reading_mod.write(entries, out_dir, lang, SENTINEL,
                                       unread=[u for u in res.get("unread") or [] if u["tier"] == "A"],   # K109
                                       reads=reads)
    res["reading"] = dict(rcounts, file=rpath)
    res["reading_entries"] = entries            # K061b: `check --judge` reorders these; in memory only, never saved
    res["reading_reads"] = reads                # K405e: and its rewrite keeps the reads
    return report_md
