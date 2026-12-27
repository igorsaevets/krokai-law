# -*- coding: utf-8 -*-
"""`casefile.json` - the one file that makes this toolkit yours.

WHY A CONFIG FILE AND NOT CONSTANTS
------------------------------------
The system this was extracted from had absolute paths compiled into eleven scripts, including a
cloud-synced folder name and a person's user account. That is fine for one matter and impossible
for anyone else - and it is also how a script quietly writes into someone's live folder.

Everything location-shaped lives here. Nothing in the package knows the name of your matter, your
disk layout, or the body of law you practise.

DISCOVERY
---------
Walks up from the working directory looking for `casefile.json`, the way git finds `.git`. So a
hook fired from a subfolder finds the same configuration as a command run from the root, which
matters because a hook that silently uses different settings than the CLI is worse than no hook.
"""
from __future__ import annotations

import json
import os

__all__ = ["Config", "find_config", "load", "DEFAULTS", "TEMPLATE", "CHECK_SETTINGS", "check_values", "setting_text"]

CONFIG_NAME = "casefile.json"

# 🔴 K192 (2026-12-07): EVERY SHIPPED PACK IS LOADED BY DEFAULT. Until K192 `init` wrote `["us-federal"]` alone, while the
# stated use is USCIS petitions: in such a matter every I&N Dec., USCIS Policy Manual and Policy Alert citation was
# unknown - a quotation beside one got no address and nothing said why, and seven Policy Manual pages that print their
# own official title («Discretionary Analysis») left the corpus as our own notes. Measured on six filed papers (801
# rows) against «federal + immigration»: 108 rows moved - 42 MATCHED addresses lost, six «🔴 legal, and the source IS
# on this disk» misses read «evidentiary - no legal citation anywhere near it», four pincite checks fell silent, seven
# Policy Manual pages left the corpus; K142's own release smoke fell into it. All four packs instead of «federal +
# immigration»: 0 of 801 rows moved, the same corpus and run time, 0 of 71 law-list hosts classed otherwise. A matter
# made before K192 keeps its own list - `check` and `doctor` name a shipped pack it does not load once the drafts cite
# its kind. A selftest pins this list to the packs that ship: a new pack is a decision.
DEFAULT_PACKS = ["us-federal", "us-immigration", "us-tax", "us-california"]

DEFAULTS = {
    "sources": ["law"],
    "drafts": [{"tier": "A", "label": "filed, and what it rests on", "path": "case"},
               {"tier": "B", "label": "guides and checklists", "path": "guides"},
               {"tier": "C", "label": "research and outside reviews", "path": "research"}],
    "bank": "case/QUOTE-BANK.md",
    "queue": "case/QUOTE-QUEUE.md",
    "fabrication_register": "case/FABRICATION-REGISTER.md",
    "exhibits": ["exhibits"],
    "fact_bank": "facts/FACT-BANK.md",
    "library_index": "law/INDEX.md",
    "citation_packs": list(DEFAULT_PACKS),
    "surnames": [],
    "beneficiary": "",                                             # K297b: facts import's undated omission list
    "field": "",                                                   # K439z4: the team's statement of the field
    "occupation": "",                                              # K440c4: the team's statement of the occupation
    "client_language": "",                                       # K411b: request_list - the kit's words for the client
    "request_checks": {},                                          # K411b: request_list - the team's own day and number
    "language": "en",
    "min_quote_length": 45,
    "drop_cyrillic_quotes": False,
    "decision_profile": "compat",                                  # K226b: krokai/decision.py
    "cache_dir": None,
    "skip_dirs": [".git", "node_modules", "__pycache__", ".venv", "venv",
                  ".playwright-mcp", "archive", "_archive"],
    "keep_sources": [],
    "guard_watch": ["case", "guides"],
    "guard_ignore": ["research", "archive", "_archive", ".claude", "answers"],
}

# 🔴 K405c2 (design K405b D11; measured on main 3265aad, K405 part 1, route R2): casefile.json «min_quote_length» raised
# to 200 turned «1 to fix» into «1 not checked», and no output said which setting had moved - the check record kept ONE
# sha256 of all settings, which can say «changed» but never «which». These are the settings that decide WHAT `check`
# compares (which documents, which quotations, against which law and evidence, which citations it reads) and which
# decision its exit code reads; `check` keeps their values in result.json and names each one that differs from the last
# check AND from krokai's default - seen, never a verdict, never an exit code. A setting outside this list (the
# language, the cache, the gate's names, the hook's folders) changes no comparison.
CHECK_SETTINGS = (
    ("decision_profile", "which decision the exit code of `check` and `close` reads"),
    ("min_quote_length", "quotations shorter than it are not compared"),
    ("drop_cyrillic_quotes", "quotations in Cyrillic are not compared"),
    ("drafts", "the folders read as tiers A, B and C - only tiers A+B are filed"),
    ("skip_dirs", "folders no part of `check` reads"),
    ("sources", "the folders of law the quotations are compared with"),
    ("keep_sources", "files kept as law although a rule would leave them out as notes"),
    ("exhibits", "the folders of evidence an evidence quotation is asked of"),
    ("citation_packs", "the bodies of law whose citations `check` reads"),
)


def _folder(p):
    p = str(p).replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.rstrip("/") or p


def check_values(data):
    """{setting: value} for CHECK_SETTINGS in `data` (casefile.json merged with DEFAULTS), each in one form so that a
    rewrite which changes nothing reads equal: a list sorted, «./» and a trailing «/» dropped; «drafts» as
    «<tier>:<folder>» (a tier's label is a name, not a folder). Never raises - a value krokai cannot read is kept as
    its text."""
    out = {}
    for k, _what in CHECK_SETTINGS:
        v = (data or {}).get(k, DEFAULTS.get(k))
        try:
            if k == "drafts":
                v = sorted("%s:%s" % (str(d.get("tier", "?")), _folder(d.get("path", ""))) for d in v or ()
                           if isinstance(d, dict))
            elif k == "drop_cyrillic_quotes":
                v = bool(v)
            elif k == "min_quote_length":
                v = int(v)
            elif k == "decision_profile":
                v = str(v)
            elif isinstance(v, (list, tuple)):
                v = sorted({_folder(x) if k != "citation_packs" else str(x) for x in v if x is not None})
            elif isinstance(v, str):
                v = [_folder(v)]
            else:
                v = [] if v is None else str(v)
        except (TypeError, ValueError, AttributeError):
            v = str(v)
        out[k] = v
    return out


def setting_text(v):
    """A value of `check_values` as a line prints it: a list joined (or «none»), true / false, a number."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return ", ".join(str(x) for x in v) or "none"
    return str(v)


TEMPLATE = {
    "_doc": "Configuration for the krokai legal-citation toolkit. Paths are relative to this file.",

    "_sources": "Folders holding PRIMARY SOURCES ONLY - statutes, regulations, decisions, agency "
                "manuals as published. 🔴 Never put your own analysis here: a quotation copied out "
                "of your own memo would then verify against your own memo, and a mistake made once "
                "would validate itself forever.",
    "sources": ["law"],

    "_drafts": "Your own writing, in tiers by what it costs to be wrong. Tier A is what gets filed. "
               "The tiers are reported separately so that noise in research notes can never flatter "
               "or alarm the numbers for the document that leaves the building.",
    "drafts": [
        {"tier": "A", "label": "filed, and what it rests on", "path": "case"},
        {"tier": "B", "label": "guides and checklists", "path": "guides"},
        {"tier": "C", "label": "research and outside reviews", "path": "research"}
    ],

    "_bank": "The quote bank: every quotation you have personally opened and confirmed.",
    "bank": "case/QUOTE-BANK.md",
    "_queue": "Written by the stop hook. A to-do list of quotations that appeared in an answer and "
              "are not in the bank yet. NOT a second bank - the decision stays yours.",
    "queue": "case/QUOTE-QUEUE.md",
    "_fabrication_register": "Confirmed fabrications, with which model produced each. Include your "
                             "own errors or the file is advertising, not statistics.",
    "fabrication_register": "case/FABRICATION-REGISTER.md",
    "_exhibits": "Folders holding the EVIDENCE (exhibit files named by their id, e.g. «K-4 Offer letter.pdf»). "
                 "`krokai facts add --exhibit K-4` slices a fact from the file that carries the id.",
    "exhibits": ["exhibits"],
    "_fact_bank": "Facts sliced from the exhibits by `krokai facts add` - never typed. A draft sentence cites one as "
                  "[F-012]; `check` holds the sentence's dates, amounts and numbers to the slice. Outside the draft "
                  "folders on purpose: the slices are evidence text, not law.",
    "fact_bank": "facts/FACT-BANK.md",
    "_library_index": "One line per downloaded source. Checked BEFORE any web search. It is the list, never a source: "
                      "check and quote leave this file out of the corpus.",
    "library_index": "law/INDEX.md",

    "_citation_packs": "Which bodies of law the citations in your drafts come from - every pack that ships, by default. "
                       "A pack teaches `check` a kind of citation (an I&N Dec. decision, a Policy Manual chapter, a "
                       "revenue procedure): a quotation beside a citation no loaded pack knows gets no address. Run "
                       "`krokai packs` to list what ships; remove one only when it binds something it should not.",
    "citation_packs": list(DEFAULT_PACKS),

    "_surnames": "🔴 The family names the outbound gate must never send. NO PATTERN CAN TELL A "
                 "SURNAME FROM A GIVEN NAME, and one that guesses cuts the wrong token in a "
                 "document full of judges', agencies' and statutes' names - so this is the one "
                 "piece of redaction you configure by hand, here, where the matter is already "
                 "identified. Given names, streets and cities are kept on purpose: a reviewer who "
                 "sees `Maria [SURNAME], Studio City, 91604` can still reason about jurisdiction "
                 "and local rules; one who sees `[NAME], [ADDRESS]` answers the general question "
                 "instead of yours. LEAVING THIS EMPTY IS A CHOICE, and `krokai gate` prints that "
                 "no surname was looked for - it used to print `clean` instead, which is how the "
                 "feature stayed unimplemented for five releases.",
    "surnames": [],

    "_beneficiary": "The person the petition is about, as the exhibits write the name (\"Ada Testperson\"; a list "
                    "for other spellings). `krokai facts import` then lists the sentences of a cited exhibit that no "
                    "imported row covers, carry no date and name this person, say he / she, speak in the first "
                    "person or give an opinion - the opinion a letter gives, which an extraction leaves out most "
                    "often. Empty: those sentences are counted, not listed. The outbound gate does not read it - "
                    "that is «surnames».",
    "beneficiary": "",

    "_field": "The field of endeavor the petition argues, in the team's own words («computational biology») - a "
              "statement, never computed from the sections. `krokai agents --petition <category> --criterion <id>`, "
              "run inside this matter, prints it in its «Field drift» line, so every section is read against one "
              "field. The client's own words for it are the questionnaire's «field-of-endeavor» answer. Empty: not "
              "printed.",
    "field": "",

    "_occupation": "The occupation the petition's base rests on, in the team's own words («data scientist») - a "
                   "statement, never computed. `krokai petition status base` sets it beside the other places that "
                   "name the occupation: «field» above, the questionnaire's «occupation», «field-of-endeavor» and "
                   "«plans-endeavor» answers, the titles of the jobs banked in the base. The Policy Manual reads the "
                   "occupation underlying the endeavor, never one person's credentials (6 USCIS-PM F.5(D)(1)); whether "
                   "it is a profession (8 C.F.R. § 204.5(k)(2)) is the attorney's. Empty: named as not stated.",
    "occupation": "",

    "_client_language": "The language the client reads (ru, uk, es). `krokai requests` then prints, under each document "
                        "line still missing, krokai's words for it in that language - with who made them and whether a "
                        "person who reads both languages has checked them. Empty: English only. Not «language» below, "
                        "which is the language of krokai's own reports.",
    "client_language": "",
    "_request_checks": "The team's own checks of what came in, per line of the request list - the team's numbers, never "
                       "krokai's and never a rule: {\"passport\": {\"valid_through\": \"2027-06-30\", \"note\": \"<why>\"}, "
                       "\"niw-letters\": {\"at_least\": 5}}. `krokai requests` sets each beside its line for a person to "
                       "read - a day against the questionnaire answers that give the document's own last day, a number "
                       "against the received files under the line. Neither changes a line's state or the exit code.",
    "request_checks": {},

    "language": "en",
    "min_quote_length": 45,
    "_drop_cyrillic_quotes": "Set true when you work in Russian but the law is in English: it stops "
                             "your own commentary being checked against a corpus of US statutes.",
    "drop_cyrillic_quotes": False,
    "_decision_profile": "Which facts block: \"compat\" - `check --strict` decides as it always has (an evidence "
                         "quotation no law corpus holds counts as a miss); \"filing\" - `check` and `close` gate on "
                         "the filing decision: an evidence quotation goes by its own exhibit (held clean there it "
                         "passes, with no answer it is NOT CHECKED), and a pincite to another page, a headnote quoted "
                         "as the opinion, an EOIR mismatch, an unfilled placeholder and an open marker need a human. "
                         "Set \"filing\" when the matter is being prepared for filing.",
    "decision_profile": "compat",

    "cache_dir": None,
    "skip_dirs": DEFAULTS["skip_dirs"],
    "_keep_sources": "Primary sources the corpus would leave out as our own writing - a file whose NAME carries "
                     "a word like analysis / review / summary / notes, or one named as an I&N decision whose text "
                     "does not read as one. A page that prints the word as its own official title (a uscis.gov "
                     "«Chapter 8 - Discretionary Analysis» saved whole) is indexed without this list, and listed "
                     "as such; a section copied out of it is not. A file name or a glob («*Discretionary-Analysis*», "
                     "«law/pm/*.md»); the corpus build lists every file kept this way. Never list your own notes "
                     "here: a quotation copied out of them would then verify against them.",
    "keep_sources": [],
    "_guard_watch": "Folders the PostToolUse hook watches. Keep it to what actually gets filed: a "
                    "guard that fires on scratch notes gets ignored, and then it guards nothing.",
    "guard_watch": ["case", "guides"],
    "guard_ignore": ["research", "archive", "_archive", ".claude", "answers"],
}


def find_config(start=None):
    """Walk up from `start` looking for casefile.json. Returns the path or None."""
    d = os.path.abspath(start or os.getcwd())
    last = None
    while d != last:
        p = os.path.join(d, CONFIG_NAME)
        if os.path.exists(p):
            return p
        last, d = d, os.path.dirname(d)
    return None


class Config(object):
    def __init__(self, data, path):
        self.path = path
        self.root = os.path.dirname(os.path.abspath(path))
        merged = dict(DEFAULTS)
        merged.update({k: v for k, v in (data or {}).items() if not k.startswith("_")})
        # 🔴 K222d: «exhibits» is a LIST of folders. A null entry crashed `check` in the first exhibit advisory
        # (`os.path.isdir(None)`), a bare string was walked as its characters (K222c): a string becomes a one-folder
        # list; null, an empty name and anything that is not a string are dropped.
        ex = merged.get("exhibits")
        ex = [ex] if isinstance(ex, str) else (ex if isinstance(ex, (list, tuple)) else [])
        merged["exhibits"] = [d for d in ex if isinstance(d, str) and d.strip()]
        self.data = merged

    def __getitem__(self, k):
        return self.data[k]

    def get(self, k, default=None):
        return self.data.get(k, default)

    def abs(self, rel):
        if not rel:
            return None
        return rel if os.path.isabs(rel) else os.path.normpath(os.path.join(self.root, rel))

    @property
    def source_dirs(self):
        return [self.abs(p) for p in self.data["sources"]]

    @property
    def draft_tiers(self):
        """`[(tier, label, absolute_path), ...]` sorted by tier so A is always reported first."""
        out = []
        for d in self.data["drafts"]:
            out.append((d.get("tier", "?"), d.get("label", ""), self.abs(d["path"])))
        return sorted(out, key=lambda t: t[0])

    @property
    def surnames(self):
        """Family names the gate must catch. A tuple, so a caller cannot mutate the config.

        Entries under two characters are dropped by `redact.name_patterns`, which would otherwise
        redact half the document; the filtering lives there so every caller inherits it.
        """
        return tuple(s for s in (self.data.get("surnames") or []) if isinstance(s, str) and s.strip())

    @property
    def cache(self):
        c = self.data.get("cache_dir")
        if c:
            return self.abs(c)
        import tempfile
        return os.path.join(tempfile.gettempdir(), "krokai-corpus-cache")

    def missing_paths(self):
        """Configured folders that do not exist.

        Reported loudly rather than created silently. A source folder that is not there produces a
        corpus of zero files, and a corpus of zero files makes **every** quotation come back
        NOT FOUND - which reads like catastrophe and is really a typo in a path.
        """
        out = []
        for p in self.source_dirs:
            if not os.path.isdir(p):
                out.append(("sources", p))
        for _t, _l, p in self.draft_tiers:
            if not os.path.isdir(p):
                out.append(("drafts", p))
        return out


def load(start=None, required=True):
    p = find_config(start)
    if not p:
        if not required:
            return None
        raise SystemExit(
            "no %s found in this folder or any parent.\n"
            "Run:  krokai init\n"
            "It writes a commented %s and the folder skeleton next to it." % (CONFIG_NAME, CONFIG_NAME))
    with open(p, encoding="utf-8") as fh:
        return Config(json.load(fh), p)
