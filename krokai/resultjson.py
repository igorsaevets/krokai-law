# -*- coding: utf-8 -*-
"""K400: result.json as a versioned contract - its schema number, its paths written with «/», and the reference of its
keys (`krokai agents --result-json` prints it as a JSON Schema document).

🔴 Why (K397's two architecture reviews, f5 0.7 and f52 item 6; the K316e field study): AI agents read result.json, not
the console - one agent read it 42 times with its own code. It was never designed as an interface: no version, a row's
class lived in the prose of its `kind`, no row said under which reason the decision counted it (a consumer had to
re-implement `decision.decide`, and would have drifted from it the day K388 added two reasons), the paths mixed «\\» and
«/» in one file (a real copy, measured: 17 path fields with «\\», 15 with «/»), and nothing pointed at the newest report.

THE CONTRACT. `schema` is an integer. Keys may be ADDED at any time without a new number: ignore keys you do not know.
The number rises when a described key is removed or renamed, or its type or meaning changes - read `schema` first and
stop on a number you do not know. An advisory payload (described as one) keeps its inner shape private: its lines reach
you word for word in «advice», and its inner keys may change without a new number. Every key the writer puts at a
described level is described here - a selftest validates a check's result.json against `json_schema()` and names a key
nobody described (f5: «a new key or changed shape» must not slip in silently).

Not here, on purpose: a second copy of the decision's rules. Each row's `decides` is written by `decision.row_decides`
from the same per-row judgement `decision.decide` counts with; the reasons' words stay in `decision.LABEL` / `DO`.
"""
from __future__ import annotations

import os

__all__ = ["SCHEMA", "posix", "json_schema", "PATH_KEYS"]

SCHEMA = 1

# 🔴 The keys whose value is a path relative to the matter (a string, a list of them, or a dict keyed by them), measured
# on a real copy's result.json (K400: every string with a «\\» outside quoted text sat under one of these). NOT «path»:
# `subsections` writes a subsection's path («(h)(3)(i)») under it; NOT «to»: a site's `attached.to` is «exhibit».
PATH_KEYS = ("file", "where", "decider", "expected_files", "in", "held_by", "own_files", "corpus_derived",
             "corpus_no_text_layer", "unread_files", "files", "names", "reading_from", "ocr_cited",
             "compared_with", "flagged_in", "first_seen")                    # K405c: the decision register's «seen»
PATH_KEYED = ("corpus_derived_why", "by_file", "provenance")     # dicts keyed by a path (K414: the evidence scan's)


def _p(s):
    return s.replace("\\", "/") if isinstance(s, str) else s


def _walk(x, key=None):
    if isinstance(x, dict):
        keyed = key in PATH_KEYED or key in PATH_KEYS
        return {(_p(k) if keyed else k): _walk(v, k) for k, v in x.items()}
    if isinstance(x, list):
        if key == "per_file":                     # [tier, file, quotations]
            return [[e[0], _p(e[1])] + list(e[2:]) if isinstance(e, (list, tuple)) and len(e) > 1 else e for e in x]
        return [_walk(v, key) for v in x]
    if isinstance(x, str) and key in PATH_KEYS:
        return _p(x)
    return x


def posix(payload, sep=None):
    """The payload with every path relative to the matter written with «/» - on Windows only: elsewhere a «\\» is a
    character a file name may hold, never a separator. Quoted text, details and advisory lines are never touched (a
    quotation is compared with its draft byte for byte); only the values under `PATH_KEYS` / `PATH_KEYED` / `per_file`."""
    if (sep or os.sep) != "\\":
        return payload
    return _walk(payload)


# ------------------------------------------------------------------------------------------------ the key reference
ADV = "advisory payload (%s) - its inner shape may change without a new schema number; its lines are in «advice»"
OPEN = "its inner keys are advisory: they may change without a new schema number"

# (key, JSON type or types, required, meaning)
TOP = (
    ("generated_by", "string", True, "krokai's stamp on its own output - a file holding it is never a source"),
    ("schema", "integer", True, "the number of this shape: read it first, stop on a number you do not know; keys may "
                                "be added without a new number - ignore the ones you do not know"),
    ("to_do", "object", True, "the work list of the profile that gates this run: each reason it counted, with its "
                              "sentence of what to do and the first rows - first in the file on purpose"),
    ("advice", "array", True, "the console's advisory lines word for word, in its order: {key, level, text}"),
    ("decision", "object", True, "the decision of both profiles («compat», «filing»): counts per reason, what to do for "
                                 "each, the krokai version and build that decided"),
    ("decision_register", "object", True, "K405c (design K405b D13): «seen» - what krokai SAW comparing this check "
                                          "with the last one (see its keys); K405d: «told» - what a PERSON stated in "
                                          ".krokai/decisions.jsonl, set beside what the matter holds and never "
                                          "verified; a list to read, never a verdict or the exit code. Not "
                                          "«decisions» (K043b's I&N Dec. citations)"),
    ("translations", "object", True, "K378c: each recorded translation (schema krokai-translations/1) - its "
                                     "certificate's file state and pages, whether 8 C.F.R. § 103.2(b)(3)'s two "
                                     "statements stand in the certificate's words krokai read, machine-translation "
                                     "markers, the scope (full / partial, what it leaves out) and method (machine / "
                                     "machine-revised / human) a person stated on its derive line - «» when nobody "
                                     "did, never read as full or human (K378f) - and the rows whose filing pass rests "
                                     "on it; a reading list - only a certificate not recorded, changed or gone gates "
                                     "(`close --filing`, `next`)"),
    ("drafts", "array", True, "each draft read: {tier, file, sha256 of the bytes read}"),
    ("rows", "array", True, "one entry per distinct quotation found in the drafts (see the row keys)"),
    ("grid", "object", True, "counts per tier (A filed, B guides, C research, D tool output) and verdict"),
    ("per_file", "array", True, "each draft read: [tier, file, number of quotations]"),
    ("not_examined", "array", True, "per draft: quoted text `check` did not examine (too short, Cyrillic, an unpaired "
                                    "quotation mark) - {tier, file, examined, short, cyrillic, cited, unpaired}"),
    ("unread", "array", True, "drafts not read: {tier, file, kind, why}"),
    ("own_files", "array", True, "krokai's own files in tier A (the bank, the queue, the fabrication register) - "
                                 "never counted as filed"),
    ("exhibit_refs", "object", True, "exhibit ids the filed documents cite, and the ones no file under «exhibits» "
                                     "holds (`check-exhibits`' engine)"),
    ("corpus_not_read", "array", True, "source files on disk this install could not read, with why and the command"),
    ("packs_not_loaded", "array", True, "citation packs that could not be loaded"),
    ("markers", "object", True, "gap and conflict markers: {open, gone}"),
    ("placeholders", "object", True, "unfilled placeholders found in the drafts"),
    ("exhibit_quotes", "object", True, ADV % "K183, evidence quotations asked of their exhibits; K444: «law» - the "
                                             "same counts for quotations a law file holds that are cited to an exhibit"),
    ("exhibit_figures", "object", True, ADV % "K180b, figures compared with exhibits"),
    ("exhibit_stages", "object", True, ADV % "K222b, the stage an exhibit is named at"),
    ("letters_shared", "object", True, ADV % "K268b, sentences letters share; K380c2: with a support-letters register, "
                                             "also the letters a person registered, less the excluded - «register»"),
    ("letters_register", "object", True, ADV % "K380c2, the support-letters register (`krokai letters`): candidates, "
                                               "who registered each letter, exclusions a caption still names, lines "
                                               "krokai cannot read, placeholders; K380e2: «unsigned», «agent», "
                                               "«changed», «gone», «broken» - what the filing lines name - {} with no "
                                               "register and no letter"),
    ("evidence", "object", True, ADV % "K374, the evidence intake record against the disk; K388: «intact» lists the "
                                       "recorded files whose bytes are as taken in"),
    ("salary_comparisons", "object", True, ADV % "K271b, salary comparisons"),
    ("subsections", "object", True, ADV % "K198b, the meaning of a cited subsection"),
    ("currency", "object", True, ADV % "K193b, the eCFR currency of cited sections"),
    ("editions", "object", True, ADV % "older editions on disk"),
    ("decisions", "object", True, ADV % "K043b, I&N Dec. citations against EOIR's list"),
    ("federal", "object", True, ADV % "K043c, federal reporter citations asked of CourtListener"),
    ("aao", "object", True, ADV % "K042b, AAO non-precedent decisions asked of uscis.gov"),
    ("pm_history", "object", True, ADV % "K044b, Policy Manual updates after your copy"),
    ("corpus_files", "integer", True, "how many source files the corpus indexed"),
    ("corpus_derived", "array", True, "files left out of the corpus as our own derived text"),
    ("corpus_derived_why", "object", True, "why each of them was left out, keyed by file"),
    ("corpus_kept", "array", True, "files a rule would have left out, kept by casefile.json «keep_sources»: {file, why}"),
    ("corpus_titled", "array", True, "files indexed although the name rule would leave them out: {file, why}"),
    ("corpus_no_text_layer", "array", True, "source files with no text layer (a quotation of one reads a false miss)"),
    ("ocr_layers", "array", True, "source files whose text is an OCR layer"),
    ("picture_pages", "array", True, "indexed files with pages whose words are a picture: {file, pages, of, why}"),
    ("copies", "object", True, "counts of quotations asked of other copies of their document"),
    ("pdf_library", "object", True, "counts of what the PDF libraries logged while reading (the messages are in "
                                    "pdf-library-messages.log beside REPORT.md)"),
    ("facts", "array", True, "every [F-nnn] reference of the drafts, graded against the fact bank; each row's "
                             "«layers» names the layer folder its ids' slices stand in (null: no layer folder) and "
                             "«client_words_only» is true when the part it holds cites only the client's own words "
                             "(K379c: a reading list, never a verdict or the exit code); «translation», only on a row "
                             "with an id sliced from a recorded translation: {id: {original, certificate, "
                             "certificate_pages, certificate_state (ok / changed / missing / \"\" for none recorded), "
                             "scope, method, words}} (K378g); «wider», only on a row whose part says «worldwide», "
                             "«global», «international» or «around the world» beside a record banked for a territory "
                             "that holds none of those words: its reading lines (K439x2b)"),
    ("seconds", "number", True, "how long the check took"),
)

ROW = (
    ("verdict", "string", True, "the verdict against the LAW corpus (VERIFIED, NOT_FOUND, ...) - for an evidence "
                                "quotation read `class` and `decides`, never this alone"),
    ("detail", "string", True, "the difference, in words"),
    ("quote", "string", True, "the quotation as the draft gives it"),
    ("kind", "string", True, "for a NOT_FOUND: the kind of miss, in words («evidentiary - ...» marks evidence)"),
    ("where", "string", True, "the source file the words were found in, relative to the matter; empty when none"),
    ("cites", "array", True, "the citations printed beside the quotation"),
    ("near", "array", True, "the citations of the near ring"),
    ("sites", "array", True, "each place the quotation stands in the drafts"),
    ("address", ["object", "null"], True, "the cited address against the file the words were found in - " + OPEN),
    ("ocr_layer", ["object", "boolean", "null"], True, "the source's text is an OCR layer - " + OPEN),
    ("ocr_cited", "array", True, "cited files whose text is an OCR layer"),
    ("page", ["object", "null"], True, "the PDF and printed page the words stand on - " + OPEN),
    ("zone", ["object", "null"], True, "the zone of a decision the words stand in (opinion, headnote, separate) - "
                                       + OPEN),
    ("copies", "array", True, "the same quotation asked of other copies of the document - " + OPEN),
    ("exhibit", "array", False, "K183: each exhibit asked for this quotation and its answer - " + OPEN),
    ("pin", "array", False, "K111b: each pincite against the printed page of the match - " + OPEN),
    ("left_out", "array", False, "files on disk holding the words that the corpus left out: {file, why}"),
    ("sources_not_read", "integer", False, "how many cited sources this install could not read"),
    ("split", "object", False, "K097: a quotation read together with the pieces quoted beside it - " + OPEN),
    ("place_disagrees", "object", False, "K020b: the quotation stands at two or more filed places and the citation "
                                         "right beside it at one of them lacks the words, while another place's "
                                         "citation holds them - the row reads as that place's fold: {places: [{file, "
                                         "line, cites}] whose citation lacks them, held_at: [{file, line, cites, "
                                         "matched}] whose citation holds them, "
                                         "pooled: {verdict, address} - the answer of every place's citations "
                                         "together} - " + OPEN),
    ("class", "string", True, "«evidence» - the decision treats the row as an evidence quotation (its kind begins "
                              "«evidentiary - », or K444: the law corpus holds it clean and every filed place cites an "
                              "exhibit as its source - that exhibit answers for it); «law» - every other row"),
    ("law_record", "string", False, "K414: a law row found in a law file - that file's download record: «fetched» (the "
                                    "law register), «index» (only the library index's day), «stated» (K417: never "
                                    "downloaded by krokai, its origin stated by `intake --existing`), «none» (no "
                                    "record - NOT CHECKED under filing when the verdict is clean)"),
    ("decides", "object", True, "what each profile decided for this row - written by the decision itself"),
    ("key", "string", False, "K405e: the reading key of the row's READING-LIST.md entry - sha256 over its words (the "
                             "quotation, the draft sentences that use it, the source passage as shown, the source), "
                             "each folded as `check` folds text; the entry's heading prints «r-» and its first 8 hex "
                             "digits. Absent when the entry shows no passage or no draft sentence (it takes no read)"),
    ("reading_part", "integer", False, "K405e: the part of READING-LIST.md the entry stands in - 1 flagged, 2 the rest; "
                                       "`krokai decide read` takes a part-2 key of the last check only"),
)

SITE = (
    ("tier", "string", True, "the draft's tier and its folder"),
    ("file", "string", True, "the draft, relative to the matter"),
    ("line", "integer", True, "the line the quotation starts on"),
    ("at", "array", True, "[start, end] character offsets in the draft as read"),
    ("near", "array", True, "the citations of the near ring at this place"),
    ("far", "array", True, "the citations of the wide ring at this place"),
    ("attached", ["object", "null"], True, "what the quotation is attached to (a citation, an exhibit) - " + OPEN),
    ("line_refs", "array", True, "citations on the quotation's own line"),
    ("line_refs_near", "array", True, "citations on the lines next to it"),
    ("near_unit", "array", True, "citations of the quotation's own unit"),
    ("adjacent", "array", False, "K020b: the legal citations printed right beside the quotation at this place - on "
                                 "its line, within `extract.ADJACENT` characters of the words, no other quotation "
                                 "between"),
)

COUNTS = ("to_fix", "not_checked", "passed", "nothing", "outside")
DECIDE = (
    ("counts", "string", True, "«to_fix» or «not_checked»: counted under `reason`; «passed»: an evidence quotation its "
                               "own exhibit holds (filing); «nothing»: decided, counted under no reason; «outside»: "
                               "never decided (tiers C and D)"),
    ("reason", ["string", "null"], True, "the reason it was counted under - a key of the decision's «fix» / «not» and "
                                         "of its «do»; null when it was not counted"),
    ("also", "array", True, "the row's other reasons, counted only once (under `reason`) - fix them in the same pass"),
    ("rests_on", "string", False, "K414, filing, a passed row: what its pass rests on - the best of the files that "
                                  "hold its words (client, third-party, capture, label, filing-copy, redaction, "
                                  "translation, excerpt, ocr, other, agent, unknown)"),
)

TO_DO = (
    ("profile", "string", True, "the profile whose work list this is - the one that gates this run"),
    ("code", "integer", True, "the exit code that profile gives"),
    ("items", "array", True, "one item per reason the profile counted, «to fix» first, then «not checked», then "
                             "documents not read"),
)
TO_DO_ITEM = (
    ("reason", "string", True, "the reason's key (the decision's «fix» / «not» key, or «unread»)"),
    ("counts", "string", True, "«to_fix», «not_checked» or «not_read»"),
    ("n", "integer", True, "how many the decision counted"),
    ("label", "string", True, "the reason in words"),
    ("report_section", "string", True, "the REPORT.md section that lists them"),
    ("do", "string", True, "what to do - the sentence every surface prints for this reason"),
    ("rows", "array", True, "the first rows counted under it: {row: its index in «rows», file, line}"),
    ("more", "integer", True, "rows counted under it beyond the ones listed"),
    ("names", "array", True, "the files or exhibit ids the decision names for it (filing names them)"),
)
TO_DO_ROW = (
    ("row", "integer", True, "the row's index in «rows»"),
    ("file", "string", True, "the first filed place of the quotation (tier A, else B)"),
    ("line", "integer", True, "its line"),
)

DECISION = (
    ("profile", "string", True, "the profile that gates this run"),
    ("compat", "object", True, "the default profile's decision"),
    ("filing", "object", True, "the filing profile's decision"),
    ("strict_address", ["object", "null"], True, "`--strict-address`'s own record when the run asked it"),
    ("krokai", "string", True, "the krokai version that decided"),
    ("build", "string", True, "the build that decided (a clone names its commit)"),
)
PROFILE = (
    ("profile", "string", True, "this profile's name"),
    ("code", "integer", True, "the exit code this profile gives"),
    ("to_fix", "integer", True, "rows and document facts to fix"),
    ("not_checked", "integer", True, "rows and document facts not checked"),
    ("unread", "integer", True, "tier A + B documents not read"),
    ("passed", "integer", True, "evidence quotations their own exhibit holds (filing)"),
    ("fix", "object", True, "reason -> count, «to fix»"),
    ("not", "object", True, "reason -> count, «not checked»"),
    ("filed", "object", True, "what the filed documents hold: {quotations, facts, facts_nothing, documents} - «facts» "
                              "the fact references held to their slice, «facts_nothing» (K444) those whose sentence "
                              "states no date, amount or number (examined nothing)"),
    ("do", "object", True, "reason -> what to do, for every reason counted"),
    ("unread_files", "array", False, "the documents not read, by name (the first ones)"),
    ("exhibits_no_file", "array", False, "exhibit ids cited with no file (filing)"),
    ("evidence_files", "object", False, "K388: exhibit files that held words clean with no record line or other "
                                        "bytes (filing)"),
    ("passed_by", "object", False, "K414: the passes by what they rest on - the words of a row's «rests_on» (filing)"),
    ("look", "object", False, "K414: counts to read that never enter the exit code - passed_agent, passed_unknown, "
                              "law_stated (K417) (filing); what to do is in «do»"),
    ("look_files", "object", False, "K414: the files behind each «look» count and behind «not» law_unrecorded (K417), "
                                    "by name (the first ones)"),
    ("law_records", "object", False, "K414: the clean law verdicts by their law file's record - fetched, index, stated "
                                     "(K417: `intake --existing`), none (filing)"),
    ("unlinked", "object", False, "K378e: of the passes by what they rest on, those resting only on a file the evidence "
                                  "record holds as an original that reads as a translation (filing)"),
)
SEEN = (
    ("compared_with", ["string", "null"], True, "the last check's result.json this run compared with; null: none (a "
                                                "first check)"),
    ("problem", ["string", "null"], True, "why no comparison was made - a record or result.json krokai could not "
                                          "read; null when it was made"),
    ("vanished", "array", True, "quotations the earlier check counted to fix or not checked (filing) that no row of "
                                "this check quotes in tiers A+B while their words still stand there - every later check "
                                "carries each until the words are quoted again or gone"),
    ("pending", "array", True, "candidates this run did not look for - it read part of the matter (--only / --tiers) "
                               "or could not read the document where they stood; carried as they were"),
    ("settings", "object", False, "K405c2: the settings that decide what `check` compares - «values» (this run's, kept "
                                  "so the next check compares) and «changed» (each one that differs from the last "
                                  "check's AND from krokai's default)"),
    ("category", ["object", "null"], False, "K405c2: every place the matter names its category - «homes» (the "
                                            "attorney's questionnaire answer, the petition workspace, the "
                                            "questionnaire's and the request list's headers) and what krokai builds "
                                            "with («builds_with», «from»); REPORT.md names them when two disagree"),
)
SETTINGS_SEEN = (
    ("values", "object", True, "{setting: value} - the lists sorted, «drafts» as «<tier>:<folder>»"),
    ("changed", "array", True, "the settings named: changed since the last check and unlike krokai's default"),
)
SETTING_ITEM = (
    ("setting", "string", True, "the casefile.json key"),
    ("value", ["string", "integer", "boolean", "array"], True, "its value in this run"),
    ("last", ["string", "integer", "boolean", "array"], True, "its value in the last check"),
    ("default", ["string", "integer", "boolean", "array", "null"], True, "krokai's default"),
    ("what", "string", True, "what the setting decides"),
)
CATEGORY_SEEN = (
    ("builds_with", ["string", "null"], False, "the category krokai builds with - the first home of the workspace, the "
                                               "questionnaire's header, the request list's header"),
    ("from", ["string", "null"], False, "which home that is: workspace, questionnaire or requests"),
    ("homes", "array", False, "each place the category is written"),
    ("problem", "string", False, "why the homes could not be read"),
)
HOME = (
    ("home", "string", True, "answer (the questionnaire's «matter-category»), workspace, questionnaire (its header) "
                             "or requests (the request list's header)"),
    ("value", ["string", "null"], True, "the category id; for the answer null unless its words are one"),
    ("file", "string", True, "the file, relative to the matter"),
    ("state", "string", False, "the answer only: «id», «undecided» («not decided») or «other»"),
    ("words", "string", False, "the answer only: its words"),
    ("line", "integer", False, "the answer only: its line"),
    ("by", "array", False, "the answer only: the sessions its «by:» names"),
    ("spoke", "array", False, "the answer only: who spoke in those sessions"),
    ("typed", "array", False, "the answer only: who typed"),
)
VANISHED = (
    ("quote", "string", True, "the words, as the earlier row gave them"),
    ("flagged_in", ["string", "null"], True, "the report folder of the check that counted it red"),
    ("verdict", ["string", "null"], True, "its verdict then"),
    ("counted", ["string", "null"], True, "«to_fix» or «not_checked» under filing then (null: a result.json from "
                                          "before K400)"),
    ("reason", ["string", "null"], True, "the filing reason it was counted under then"),
    ("cites", "array", True, "the citations printed beside it then"),
    ("files", "array", True, "where its words stand now (vanished) or stood (pending)"),
    ("first_seen", ["string", "null"], False, "the report folder of the check that first found it unquoted"),
    ("stands_in", "array", False, "the places its words stand now: {tier, file, line, how} - «marks»: not in quotation "
                                  "marks; «floor»: quoted under min_quote_length; «cyrillic»: left out as Cyrillic"),
    ("places", "integer", False, "how many places in all («stands_in» keeps the first five)"),
)
TOLD_CRITERIA = (
    ("register", "string", False, "the register's file, relative to the matter"),
    ("exists", "boolean", False, "whether the matter has the register"),
    ("problems", "array", False, "{line, reason} for each line krokai cannot read or take - `krokai decide --history` "
                                 "names each"),
    ("category", ["string", "null"], False, "the petition workspace's category; null: no readable workspace"),
    ("argued", "array", False, "the criteria a section argues (the base, the prongs and the final merits left out: "
                               "every petition of the category argues them)"),
    ("decisions", "array", False, "per criterion the line that holds: {criterion, argue, line, by, typed_by, on} - "
                                  "no reason (it is the attorney's work product)"),
    ("argued_no_decision", "array", False, "criteria a section argues that no standing line names"),
    ("recorded_not_argued", "array", False, "criteria a line states to argue that no section argues yet"),
    ("recorded_not_but_argued", "array", False, "criteria a line states NOT to argue that a section argues"),
    ("other_category", "array", False, "{line, category}: standing lines for another category - never applied"),
    ("problem", "string", False, "why the register or the workspace could not be read"),
)
TOLD_READS = (
    ("standing", "integer", False, "read lines whose words an entry of this check's part 2 holds"),
    ("lapsed", "integer", False, "read lines (not withdrawn) whose words no entry of this check's part 2 holds - kept, "
                                 "never counted"),
    ("entries_read", "integer", False, "part-2 entries a standing read left out of READING-LIST.md (before a judge's "
                                       "doubt lists one again)"),
    ("entries_not_read", "integer", False, "part-2 entries that take a read and have none recorded for their words"),
    ("by", "array", False, "{by, typed_by, entries}: who recorded the reads of the entries left out, counted"),
    ("problem", "string", False, "why the register could not be read"),
)
DRAFT = (
    ("tier", "string", True, "the draft's tier"),
    ("file", "string", True, "the draft, relative to the matter"),
    ("sha256", "string", True, "the sha256 of the bytes read"),
)


def _obj(fields, desc=None, sub=None):
    sub = sub or {}
    out = {"type": "object", "additionalProperties": True,
           "required": [k for k, _t, req, _m in fields if req],
           "properties": {k: dict({"type": t, "description": m}, **sub.get(k, {})) for k, t, _req, m in fields}}
    if desc:
        out["description"] = desc
    return out


def json_schema():
    """The reference of result.json as a JSON Schema (draft 2020-12) document - generated from the tables above, the
    one home of what each key means. Every object allows keys it does not describe (a newer krokai may add them)."""
    decide = _obj(DECIDE, "what one profile decided for the row")
    decide["properties"]["counts"]["enum"] = list(COUNTS)
    row = _obj(ROW, "one distinct quotation", {
        "sites": {"items": _obj(SITE, "a place the quotation stands")},
        "class": {"enum": ["law", "evidence"]},
        "decides": {"properties": {"compat": decide, "filing": decide}, "required": ["compat", "filing"]}})
    item = _obj(TO_DO_ITEM, "one reason the gating profile counted", {
        "rows": {"items": _obj(TO_DO_ROW)}, "counts": {"enum": ["to_fix", "not_checked", "not_read"]}})
    prof = _obj(PROFILE, "one profile's decision")
    item_ = _obj(VANISHED, "a quotation an earlier check counted red")
    seen_ = _obj(SEEN, "what krokai saw comparing this check with the last one (K405c, K405c2)",
                 {"vanished": {"items": item_}, "pending": {"items": item_},
                  "settings": _obj(SETTINGS_SEEN, None, {"changed": {"items": _obj(SETTING_ITEM)}}),
                  "category": dict(_obj(CATEGORY_SEEN, None, {"homes": {"items": _obj(HOME)}}),
                                   type=["object", "null"])})
    top = _obj(TOP, None, {
        "decision_register": {"properties": {
            "seen": seen_,
            "told": {"type": "object", "description": "K405d: what a person told krokai (`krokai decide`); absent with "
                                                      "neither a petition workspace nor a register",
                     "properties": {"criteria": _obj(TOLD_CRITERIA, "which criteria the letter argues, as stated"),
                                    "reads": _obj(TOLD_READS, "K405e: the reading list's part-2 entries a person "
                                                              "stated they read; absent with no register")}}},
            "required": ["seen"]},
        "schema": {"const": SCHEMA},
        "to_do": dict(_obj(TO_DO), **{}),
        "decision": dict(_obj(DECISION), **{}),
        "drafts": {"items": _obj(DRAFT)},
        "rows": {"items": row}})
    top["properties"]["to_do"]["properties"]["items"]["items"] = item
    for p in ("compat", "filing"):
        top["properties"]["decision"]["properties"][p].update({k: v for k, v in prof.items() if k != "description"})
    top.update({"$schema": "https://json-schema.org/draft/2020-12/schema", "title": "krokai result.json",
                "description": "Written by every `krokai check` beside its REPORT.md; the last run's path stands in "
                               ".krokai/last_check.json «result». " + __doc__.split("THE CONTRACT. ", 1)[1].split(
                                   "\n\nNot here", 1)[0].replace("\n", " ")})
    return top
