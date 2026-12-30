"""The matter's state - computed on every call, never stored. `krokai close` and `krokai next` are two views of it.

K401 (2026-12-16). Why: each command named only its own module's next step, and nothing printed the order of work -
K397 measured the block a fresh matter's CLAUDE.md carries naming `petition status` three times and `evidence add`,
`facts add`, `questionnaire` and `petition init` not at all, `init`'s «Next» naming one phase-8 command, and `close`
reading neither the questionnaire nor the request list. Both outside architecture reviews (K397: f5 0.1, f52 item 3)
reached this independently as their first structural point; an agent that runs the CLI had no single answer to «what do
I do now, and what waits for a person?».

The rules this module keeps:
- One home per rule. `close_steps` is the body `cmd_close` had in cli.py, moved here (only `print` became the step
  recorder and `ok = False` became `S.gate()`). `close` prints it; `next` reads the same steps. So what `next` marks
  «blocks filing» is exactly what `close --filing` gates on - one line of code decides both, and a selftest holds the
  two commands to each other. Each item's words are `close`'s words.
- Nothing is stored. A state file drifts from the records it summarises, and an agent can edit it (both reviewers,
  section 8). Every call reads the records again.
- The only new knowledge is the order of work (`STAGES`, `STEPS`), who does what a step has open (`WHO`: the client,
  the attorney, the team, an agent - where the step's own words say so) and whether there is anything to judge yet
  (`STATES`: «absent» beside «open» and «done», set by the step's own code - K416).
- Never a score, a «met» or «ready to file»: `next`'s last line says what it judged and what it did not.
- One table of commands (K401b): `COMMANDS` puts every top-level command in its stage of work and `DAILY` holds the
  daily ones with their form - `--help`, `init`'s «Next» and the matter block print their lists from them.
"""
import os
import re

SCHEMA = 1
REFERENCE = "krokai agents --next-json"
CAP = 2000          # K317 / K351: an agent's harness shows the first ~2 000 characters of a long printout

STAGES = (
    ("setup", "the installation krokai runs on"),
    ("intake", "the client's answers and documents, and the evidence record"),
    ("law", "the law on disk and the quotation bank"),
    ("petition", "the petition letter kept as sections"),
    ("check", "the filed documents: their quotations and their text"),
)

# K416 (2026-12-16): who does what a step has open, in the product's own words - the request list's «by:» and the
# questionnaire's speakers (client, attorney, staff, agent). K401 had two values, agent / person; K415 measured six
# fresh agents on `next`: the petition step said «agent» while what it waited for - which criteria the letter argues -
# is the attorney's decision, and one agent of three on the version before K401b chose five criteria itself. Fixed
# before the first release that carries `next`: a new value of an enum after it breaks every agent that parses
# `next --json`. The order here is the order of every «who» array: the people first, an agent last.
WHO = (
    ("client", "the client - an answer only the client gives, a document only the client has"),
    ("attorney", "the attorney's decision - which criteria the letter argues, the category, the attorney's questions, "
                 "which documents the filing needs; an agent prepares it and records it, never makes it"),
    ("team", "a person on the attorney's side (the attorney or staff) where the step's words name no one: a file to put "
             "back, a marker to close, a placeholder to fill, the installation"),
    ("agent", "a krokai command, or an edit an assistant may make"),
)
WHO_IDS = tuple(w for w, _d in WHO)

# K416: a step's state. Until K416 a step with nothing in it read «done» - K401b's console already said «nothing open»
# for it, because on a fresh matter the questionnaire, the evidence record and the petition workspace have nothing open
# only because nothing is there yet. «absent» is set by the step's own code (`_Steps.absent`), never read from its
# words; a step whose lines carry 🔴 or 🟡 is «open» whatever else is true of it.
STATES = (
    ("open", "something to do or to read: the step's lines carry 🔴 or 🟡"),
    ("done", "what the step reads is in the matter, and nothing in it is open"),
    ("absent", "what the step reads is not in the matter yet - no questionnaire, no request list, no workspace, no "
               "evidence taken in, no law file, no bank entry, no filed document: nothing to judge; its lines may name "
               "the command that starts it"),
)

# One row per `close` step, in the ORDER OF WORK (stage, then within it): (step, id, stage, who, name, from). `close`
# keeps its own numbering - an employee's notes and the docs cite «[9]». `who` is the default; a step whose lines know
# better says so itself (`S.who`). `from` names the function the step reads: the one home of its rule.
STEPS = (
    (4, "setup.outbound_gate", "setup", ("team",), "outbound gate self-test", "redact.self_test"),
    (13, "intake.questionnaire", "intake", ("client", "attorney"), "questionnaire", "questionnaire.state"),
    (14, "intake.requests", "intake", ("team",), "request list", "request_list.state"),
    (12, "intake.evidence", "intake", ("team",), "evidence record", "evidence.scan"),
    (15, "intake.card", "intake", ("team",), "client data card", "card.build"),
    (16, "intake.letters", "intake", ("team",), "letters register", "letter_register.filing_lines"),
    (2, "law.index", "law", ("agent",), "library index", "library.orphans"),
    (3, "law.sidecars", "law", ("agent",), "PDF sidecars", "corpus.walk"),
    (10, "law.dates", "law", ("agent",), "law dates", "dates.close_line"),
    (1, "law.queue", "law", ("agent",), "quote queue", "bank.queue_open_items"),
    (5, "law.bank_ledger", "law", ("team",), "bank ledger", "bank_add.revision_ledger"),
    (6, "law.inventory", "law", ("agent",), "corpus <-> bank", "coverage.corpus_bank_inventory"),
    (11, "petition.workspace", "petition", ("agent",), "petition workspace", "criteria.close_lines"),
    (17, "petition.exhibit_index", "petition", ("team",), "exhibit index", "exhibit_index.close_lines"),
    (9, "check.quotations", "check", ("agent",), "quotations checked", "checkrecord.judge"),
    (7, "check.markers", "check", ("team",), "markers in filed documents", "markers.analyse"),
    (8, "check.placeholders", "check", ("team",), "placeholders in filed documents", "placeholders.scan"),
    (18, "check.upload_files", "check", ("team",), "exhibit files for an online filing", "uploads.close_lines"),
)

# K401b: every top-level command by the stage of work it belongs to - the one table the command lists of `--help`,
# `init`'s «Next» and the matter block are printed from. K397 (f52 6.3) found those three lists kept by hand, and K401's
# `next` reached one of them only. `next` stands before the stages: it reads every one. A selftest holds this table to
# the parser both ways - a command added without its row here is red, and so is a row without a command.
COMMANDS = (
    ("next", None),
    ("init", "setup"), ("install-hooks", "setup"), ("doctor", "setup"), ("keys", "setup"), ("packs", "setup"),
    ("agents", "setup"), ("upgrade", "setup"), ("selftest", "setup"), ("mutate", "setup"),
    ("evidence", "intake"), ("questionnaire", "intake"), ("requests", "intake"), ("capture", "intake"),
    ("card", "intake"), ("letters", "intake"), ("notice", "intake"),
    ("fetch", "law"), ("intake", "law"), ("fetch-precedent", "law"), ("fetch-aao", "law"), ("aao", "law"),
    ("library", "law"), ("sidecar", "law"), ("scan-pdfs", "law"), ("fix-pdf", "law"), ("fix-pdfs", "law"),
    ("dates", "law"), ("research", "law"), ("bank", "law"),
    ("petition", "petition"), ("decide", "petition"), ("facts", "petition"), ("coverage", "petition"),
    ("appendix", "petition"),
    ("check", "check"), ("quote", "check"), ("check-exhibits", "check"), ("dump-forms", "check"), ("labels", "check"),
    ("gate", "check"), ("brief", "check"), ("review", "check"), ("close", "check"),
)

# The daily commands, in the order of work: what the matter block and `init` print. (stage, form, words); the form's
# first word is its command, and a selftest parses every form with its <placeholders> filled.
DAILY = (
    (None, "next", "what to do now: every step in the order of work, what blocks filing first, the command for "
                   "each, who does it - the client, the attorney, the team or an agent"),
    ("setup", "install-hooks", "so the checks stop depending on anyone remembering them"),
    ("setup", "agents", "the full working discipline, on demand"),
    ("intake", "evidence add <file> --origin client|third-party|agent --apply",
     "take in each file as it arrives - the origin is who handed you the file, --exhibit <id> its exhibit id"),
    ("intake", "questionnaire make --category <id>", "the client questionnaire - the client and the attorney "
                                                     "answer it, never you"),
    ("intake", "requests make --category <id>", "the document request list"),
    ("law", "library --suggest-fetches", "for every missing source, the ready-to-run fetch command"),
    ("law", "fetch-precedent <URL> --party <name> --subject <words> --court <court>",
     "download a decision AND require party/subject/court"),
    ("law", "fetch-aao <ID>", "an AAO non-precedent decision by its file id, page 1 checked"),
    ("law", "bank add --side pro|con --address <cite> --from <words> --to <words> --not-proves <text>",
     "bank a quotation - SLICED from the source, never typed"),
    ("petition", "petition init <category>", "a petition letter kept as sections; it sets the filing profile"),
    ("petition", "petition status [<criterion>]", "argued where, on what, what is missing"),
    ("petition", "agents --petition <category> --criterion <id>", "the research protocol for one criterion"),
    ("petition", "coverage <draft>", "bank <-> draft: mines, unapplied, paraphrases"),
    ("petition", "appendix --side pro", "the legal appendix from the bank, freshly re-verified"),
    ("check", 'quote "<the quotation>"', "one, right now"),
    ("check", "check", "everything, before anything is filed"),
    ("check", 'labels add <pdf> --text "Exhibit A-1" --out <new folder>', "exhibit labels - never your own PDF script"),
    ("check", "gate <file>", "before pasting anything into another AI"),
    ("check", "close", "end of session"),
)


def daily_lines(kr="krokai", block=True, width=38):
    """`DAILY` as the matter block (`block`: inside a code block, a stage named on a «# » line) and `init` print it:
    `next` first, then each stage's name and title from `STAGES` and its commands. `kr` runs krokai."""
    titles, out, last = dict(STAGES), [], None
    for stage, form, words in DAILY:
        if stage and stage != last:
            out.append(("# %s - %s" if block else "  %s - %s:") % (stage, titles.get(stage, "")))
        last = stage or last
        cmd = "%s %s" % (kr, form)
        line = "%-*s %s" % (width, cmd, words) if len(cmd) < width else "%s  %s" % (cmd, words)
        out.append(line if block else "    " + line)
    return out


def help_listing(helps, width=79):
    """`--help`'s list of commands: `next` first, then each stage of `STAGES` with its commands from `COMMANDS`, each
    with the help string its parser was given (`helps`: name -> help). A command the table lacks is listed last under
    «other», never dropped (a selftest keeps that list empty)."""
    import textwrap
    stage_of = dict(COMMANDS)

    def entry(name):
        text = " ".join(str(helps.get(name) or "").split())
        rows = textwrap.wrap(text, width - 24) or [""]
        return ["    %-19s %s" % (name, rows[0])] + ["%24s%s" % ("", r) for r in rows[1:]]

    out = ["commands, in the order of work (`krokai next` judges a matter's steps in this order):"]
    for name, stage in COMMANDS:
        if stage is None and name in helps:
            out += entry(name)
    for sid, title in STAGES:
        out += ["", "  %s - %s" % (sid, title)]
        for name, stage in COMMANDS:
            if stage == sid and name in helps:
                out += entry(name)
    rest = [n for n in helps if n not in stage_of]
    if rest:
        out += ["", "  other"]
        for name in rest:
            out += entry(name)
    return "\n".join(out)


class _Steps:
    """`close`'s printer that also remembers each step: its lines, whether it gated, who does it, what it counted."""

    def __init__(self, pr):
        self.pr, self.steps = pr, []

    def begin(self, n):
        self.steps.append({"n": n, "gated": False, "lines": [], "who": None, "count": None, "absent": False})

    def __call__(self, text=""):
        self.pr(text)
        if self.steps:
            self.steps[-1]["lines"].extend(ln for ln in str(text).split("\n") if ln.strip())

    def gate(self):
        self.steps[-1]["gated"] = True

    def absent(self):
        """K416: what this step reads is not in the matter yet - `next --json` says «absent», not «done»."""
        self.steps[-1]["absent"] = True

    def who(self, kinds):
        # K416: in `WHO`'s order; a kind it lacks is kept at the end, never dropped - the schema's enum pin names it
        if kinds:
            self.steps[-1]["who"] = sorted(set(kinds), key=lambda k: WHO_IDS.index(k) if k in WHO_IDS
                                           else len(WHO_IDS))

    def count(self, n):
        self.steps[-1]["count"] = n


def _filed(cfg, docs):
    """K416: the tier-A documents of `run.draft_docs` other than the matter's own quotation bank - `init` puts the bank
    in case/, so «a tier-A file» alone would call a fresh matter's markers step «done»."""
    bank = os.path.normcase(os.path.abspath(cfg.abs(cfg["bank"])))
    return [d for d in docs if d[0] == "A"
            and os.path.normcase(os.path.abspath(os.path.join(cfg.root, d[1]))) != bank]


def _request_who(word):
    """The request list's own «who» of a line (`request_list.state`: client, attorney, «attorney or staff», team) as
    `next`'s «who» (K416). Before K416 every word but client / attorney / staff became «agent» - a document «the team
    obtains» read as an agent's."""
    w = str(word or "")
    if "client" in w:
        return "client"
    if w == "attorney":
        return "attorney"
    if re.search(r"attorney|staff|team", w):
        return "team"
    return "agent"


def _early_docs(cat_id, only=None):
    """K377b: the intake kit's documents to gather early («lead») for a category, each named with the rule the kit
    cites for it and the words of its «when». An O-1 petition goes WITH a written advisory opinion (8 C.F.R. §
    214.2(o)(2)(ii)(D), (o)(5)(i)(C)) that takes weeks to obtain, and step [14] only counted the open lines - nothing in
    `close` named it, and with no request list nothing named it at all (K381). `only`: the line ids still open (then
    every category's line qualifies - the list was made for its own category). Names only: the gate stays the line's
    own «blocks_filing»; a line closed by a word (none / unavailable / not-needed - 214.2(o)(5)(i)(G): no peer group
    exists) is not open."""
    from . import questionnaire as Q
    out = []
    for d in Q.load_kit().get("documents") or ():
        if not d.get("lead") or d.get("criterion"):
            continue
        if only is not None:
            if d["id"] not in only:
                continue
        elif d.get("for") is not None and cat_id not in d["for"]:
            continue
        extra = [x for x in (d.get("rule"), d.get("when")) if x]
        out.append("%s%s" % (d["label"], " (%s)" % "; ".join(extra) if extra else ""))
    return out


def close_steps(cfg, filing=False, pr=print):
    """`krokai close`: the mechanical end-of-round checks, and whether a `check` stands behind the filed documents as
    they are now (K225: [9] reads the record every check leaves; it never runs one). Changes nothing; prints through
    `pr`. Returns (ok, clean, info, steps) - `steps` one dict per step: n, gated, lines, who, count. The decision stays
    human. K401: moved here from cli.py so `krokai next` reads the same steps (the module docstring says why)."""
    from .bank import queue_open_items
    from .library import orphans

    S = _Steps(pr)

    S.begin(1)
    op, done, items = queue_open_items(cfg.abs(cfg["queue"]))
    S.count(op)
    if not (op or done):
        S.absent()                                  # K416: the queue holds no line yet
    S("[1] quote queue: %d open, %d closed  %s" % (op, done, "OK" if not op else "🔴 CLEAR IT"))
    for it in items[:15]:
        S("      • %s" % it)
    if op:
        S("      Closing a line = `krokai bank add` (slices the quotation from the source,")
        S("      verifies it BEFORE writing, and ticks the line here itself), or")
        S("      `krokai bank dismiss \"<fragment>\" --why ...` to decline with a reason.")
        S.gate()

    S.begin(2)
    unindexed, missing = orphans(cfg.source_dirs, cfg.abs(cfg["library_index"]),
                                 skip_dirs=set(cfg["skip_dirs"]))
    S.count(len(unindexed) + len(missing))
    if not (unindexed or missing):
        from .library import index_entries
        if not index_entries(cfg.abs(cfg["library_index"])):
            S.absent()                              # K416: no law file on disk and no row in the index
    S("\n[2] library index: %d unindexed file(s), %d dead row(s)  %s"
      % (len(unindexed), len(missing), "OK" if not (unindexed or missing) else "🔴"))
    if unindexed or missing:
        # K401: the step named no command - `next` had nothing to offer; `library` lists both and says why they matter
        S("      `krokai library` lists each")
        S.gate()

    S.begin(3)
    from .sidecar import SUFFIX
    from .corpus import walk
    # R76 (orglm53): skip_dirs was not passed, so `krokai close` reported phantom missing
    # sidecars for archived material and gated the round on folders the corpus itself skips.
    pdfs = list(walk(cfg.source_dirs, (".pdf",), set(cfg["skip_dirs"])))
    without = [p for p in pdfs if not os.path.exists(p[:-4] + SUFFIX)]
    S.count(len(without))
    if not pdfs:
        S.absent()                                  # K416: no PDF among the sources
    S("\n[3] PDF sidecars: %d of %d PDFs have none  %s"
      % (len(without), len(pdfs), "OK" if not without else "🔴 grep is blind to these"))
    if without:
        # K401: as [2] - the command that writes them; a scan with no text layer waits for OCR run by a person
        S("      `krokai sidecar` writes them; a PDF it lists with no text layer waits for OCR, run by a person")
        S.gate()

    S.begin(4)
    from .redact import self_test
    S("\n[4] outbound gate")
    if not self_test(printer=lambda s: S("      " + s)):
        S.gate()

    # 🔴 The bank is append-only BY RULE, and a rule enforces nothing: this check does. The
    # header's revision line is refreshed by every `krokai bank add --apply`; a body SMALLER
    # than the ledger means entries vanished between writes - a hand or model deletion, the one
    # edit an append-only file must make loud. A body larger is merely hand-written entries.
    S.begin(5)
    from .bank import read_bank
    from .bank_add import revision_ledger
    ledger, body = revision_ledger(read_bank(cfg.abs(cfg["bank"])))
    if not (body or ledger):
        S.absent()                                  # K416: the bank holds no entry, and its header counts none
    if ledger is None:
        S("\n[5] bank ledger: no revision line yet (the bank predates `krokai bank add`)  OK")
    elif body < ledger:
        S("\n[5] bank ledger: the header says %d entries, the body holds %d  🔴 ENTRIES "
          "VANISHED" % (ledger, body))
        S("      An entry was deleted since the last gatekeeper write. Restore it from "
          "version control")
        S("      or a backup; if the deletion was deliberate, correct the revision line by "
          "hand - in writing.")
        S.gate()
    elif body > ledger:
        S("\n[5] bank ledger: %d hand-written entr%s since the last gatekeeper write  🟡"
          % (body - ledger, "y" if body - ledger == 1 else "ies"))
        S("      Legitimate - the bank stays hand-editable. The next `krokai bank add "
          "--apply` refreshes the count.")
    else:
        S("\n[5] bank ledger: header and body agree (%d entries)  OK" % body)

    # [6] corpus <-> bank inventory. The other half of "what is not connected": a file with no
    # bank entry is a rule the matter has yet to take a position on, and the read side (bank
    # entry with no file) produces the same NOT_FOUND signal as fabrication. Only fires when
    # both a bank and a corpus exist - a fresh matter has neither. Yellow, not red: neither
    # direction is inherently wrong, and gating close on it would teach people to bank noise
    # to make the count go down.
    S.begin(6)
    try:
        from .coverage import (parse_bank_entries, corpus_bank_inventory, controls_pass)
        from .citations import load_packs
        from .run import corpus_for
        from .fetch import superseded_paths
        # K113 (the K103 panel; `private` K113 probe R4): the register used to be read only through
        # `corpus_for` below, behind a non-empty bank - with no bank entry yet, a register `check` stops
        # on read as ALL CLEAR here. It is read first, whatever the bank holds.
        superseded_paths(cfg.root)
        entries = parse_bank_entries(read_bank(cfg.abs(cfg["bank"])))
        # 🔴 K398 (2026-12-16, K397's review, f52 / f5): with no bank entry, failing controls or an empty corpus this
        # step printed NOTHING - `close` read [1]..[5], [7].. on a fresh matter and on a petition matter, a step skipped
        # in silence (K225 fixed the same silence for the exception branch only). Every way out now prints its line.
        if not entries:
            S.absent()                              # K416
            S("\n[6] corpus <-> bank: not compared - the bank holds no entry yet (`krokai bank add` writes the "
              "first)  OK")
        elif not controls_pass(printer=lambda s: None):
            S("\n[6] corpus <-> bank: not compared - the inventory's own controls failed  🟡")
            S("      `krokai library --bank` runs the same inventory and shows the error.")
        else:
            corpus = corpus_for(cfg, quiet=True)
            if not corpus.paths:
                S("\n[6] corpus <-> bank: not compared - no law file on disk (the corpus is empty), so each of "
                  "the %d bank entr%s has no source  🟡" % (len(entries), "y" if len(entries) == 1 else "ies"))
                S("      `krokai library --suggest-fetches` prints the download command for each.")
            else:
                packs = load_packs(cfg["citation_packs"])
                inv = corpus_bank_inventory(corpus, entries, packs)
                verdict = ("OK" if not (inv["unparsed_sources"] or inv["missing_for_bank"])
                           else "🟡")
                S("\n[6] corpus <-> bank: %d source(s) with no bank entry, %d bank "
                  "entr%s with no source  %s"
                  % (len(inv["unparsed_sources"]), len(inv["missing_for_bank"]),
                     "y" if len(inv["missing_for_bank"]) == 1 else "ies", verdict))
                for p in inv["unparsed_sources"][:5]:
                    S("      • unparsed: %s" % os.path.relpath(p, cfg.root))
                for m in inv["missing_for_bank"][:5]:
                    S("      • missing:  %s  (%s)" % (m["id"], m["address"]))
                if inv["unparsed_sources"] or inv["missing_for_bank"]:
                    S("      `krokai library --bank` prints the whole inventory. Not "
                      "gated: a")
                    S("      fresh matter has holes both ways by construction.")
    except (SystemExit, Exception) as exc:                            # noqa: BLE001
        # A malformed bank must not kill `close` - this is one check of six and the round-end
        # decisions depend on the other five. `SystemExit` handled the same as any Exception
        # because it is this codebase's fatal-user-message idiom (`_configured_surnames`).
        # K107: but the law register is read here too (`corpus_for`), and one that cannot be read is
        # not a pass - every verdict in the matter depends on it.
        from .fetch import RegistryError
        if isinstance(exc, RegistryError):
            S("\n[6] corpus <-> bank: not checked - the law register cannot be read (%s): %s  🔴"
              % (exc.path, exc.why))
            S("      `krokai check` prints the repair.")
            S.gate()
        else:
            # K225 (Codex F-03): this branch printed NOTHING - the inventory was simply missing from the list. [6] never
            # gates (above), so neither does its failure; the silence was the defect.
            S("\n[6] corpus <-> bank: could not be checked (%s)  🟡" % type(exc).__name__)
            S("      `krokai library --bank` runs the same inventory and shows the error.")

    # [7] K027: gap and conflict markers. A filed document must not carry one - that is a fact about
    # the text, not a guess, so it gates. Measured before it was allowed to (audit rule: no new exit-code
    # signal without a measurement on the real matter): the filed petition's tier A held 0 markers, so
    # this check changes nothing for it. B and C are listed, never gated - working notes are where
    # markers belong. A marker gone since the last `check` gates too, until a check has named it with
    # the sentence now in its place: otherwise deleting a marker would be the fastest way to a green
    # close. Read-only, like every check here.
    S.begin(7)
    try:
        from .markers import analyse, load_state, gone_line
        from .run import draft_docs
        prev, perr = load_state(cfg.root)
        unread = []                                 # K109: a filed document it cannot read is not «0 open»
        docs = draft_docs(cfg, unread=unread)
        mk = analyse(docs, prev, unread=[u["file"] for u in unread])     # K113b: NOT READ is not «file gone»
        a_open = [o for o in mk["open"] if o["tier"] == "A"]
        rest = [o for o in mk["open"] if o["tier"] != "A"]
        n_a = sum(o["gap"] + o["conflict"] for o in a_open)
        a_unread = [u for u in unread if u["tier"] == "A"]
        S.count(n_a)
        if not a_unread and not _filed(cfg, docs):
            S.absent()                              # K416: no filed document (tier A) in the matter yet
        S("\n[7] markers in filed documents (tier A): %d open in %d file(s)  %s"
          % (n_a, len(a_open), "🔴 a filed document must not carry them" if n_a
             else "🔴 not checked in every file - see below" if a_unread else "OK"))
        for u in a_unread[:8]:
            S("      🔴 NOT READ %s - %s" % (u["file"], u["why"]))
        if a_unread:
            S("      Its markers were never checked: fix the file and run again.")
            S.gate()
        for o in a_open[:8]:
            for t in o["markers"][:3]:
                S("      • %s: %s  (open since %s)" % (o["file"], t, o["since"]))
        if n_a:
            S("      A person closes a marker: get the document or decide the conflict, then")
            S("      replace the marker by hand. Never write one away - `krokai check` names every")
            S("      marker that vanishes, with the sentence now standing in its place.")
            S.gate()
        if rest:
            S("      tiers B+C: %d open in %d file(s) - not gated: working notes may carry them"
              % (sum(o["gap"] + o["conflict"] for o in rest), len(rest)))
        if perr:
            # K225 (Codex F-03): this was a ⚠️ and the round closed clear - with the record unreadable the vanished-marker
            # gate above cannot run, and that gate is the one that stops a marker being written away.
            S("      🔴 the marker record could not be read (%s): a marker written away since the last check"
              % perr)
            S("      cannot be named. Run `krokai check` - it says so and starts a fresh record.")
            S.gate()
        gone = [g for g in mk["gone"] if g["how"] != "reworded"]
        if gone:
            S("      🔴 %d marker(s) gone since the last `krokai check` - run it: it names each one"
              % len(gone))
            for g in gone[:8]:
                S("      • " + gone_line(g))
            S.gate()
    except (SystemExit, Exception) as exc:                            # noqa: BLE001
        # Not a pass: a marker check that could not run says nothing about the filed documents.
        S("\n[7] markers: could not be checked (%s)  🔴" % type(exc).__name__)
        S.gate()

    # [8] K052: unfilled template placeholders in filed documents. A filed «Date: [filing date]» is the slip a reviewer
    # sees first, and a slot / an instruction / TBD outside a quotation is never right in a filed paper - so it gates.
    # Measured before it was allowed to (A1 rule 2; private record K052): on a copy of a real matter the papers actually
    # sent carried 0 (this item changes nothing for them); the AI-written version chain carried «[filing date]» in 4 of 4
    # versions (each a true finding); the law that matter cites, read AS IF it were a filed draft, gave 7 gated
    # placeholders outside quotation marks in 3 of 759 files (a guidance page's own «[current year]» / «[start date]»
    # templates ×4, the Federal Register's «‘‘TBD’’» ×2 in a PDF whose paragraphs hide the quotation, a table's «TBD»). A blank
    # and an X mask are listed, never gated: a declaration printed to be dated by hand, a form and a redacted decision
    # carry them too. Tiers B and C are counted, never gated: guides and notes carry templates by design.
    S.begin(8)
    try:
        from .placeholders import scan as placeholder_scan, gated, where, why_yellow
        from .run import draft_docs
        unread = []
        docs = draft_docs(cfg, unread=unread)
        found = placeholder_scan(docs)["found"]
        fa = [f for f in found if f["tier"] == "A"]
        red = [f for f in fa if gated(f)]
        S.count(len(red))
        if not _filed(cfg, docs) and not [u for u in unread if u["tier"] == "A"]:
            S.absent()                              # K416: no filed document (tier A) in the matter yet
        S("\n[8] unfilled placeholders in filed documents (tier A): %d in %d file(s)  %s"
          % (len(red), len({f["file"] for f in red}), "🔴 fill them before filing" if red
             else "🔴 not checked in every file - see [7]" if [u for u in unread if u["tier"] == "A"] else "OK"))
        for f in red[:8]:
            S("      • %s: %s" % (where(f), f["text"]))
        if len(red) > 8:
            S("      ... and %d more - `krokai check` lists them all" % (len(red) - 8))
        yellow = [f for f in fa if not gated(f)]
        for f in yellow[:5]:
            S("      🟡 %s: %s - %s" % (where(f), f["text"], why_yellow(f)))
        if len(yellow) > 5:
            S("      🟡 ... and %d more to read - `krokai check` lists them all" % (len(yellow) - 5))
        if red or [u for u in unread if u["tier"] == "A"]:
            S.gate()
        rest = [f for f in found if f["tier"] != "A"]
        if rest:
            S("      tiers B+C: %d in %d file(s) - not gated: guides and notes carry templates by design"
              % (len(rest), len({f["file"] for f in rest})))
    except (SystemExit, Exception) as exc:                            # noqa: BLE001
        S("\n[8] unfilled placeholders: could not be checked (%s)  🔴" % type(exc).__name__)
        S.gate()

    # [9] K225 (Codex F-03, 2026-12-08): none of [1]-[8] reads a quotation, yet «ALL CLEAR» read as a verdict on the
    # round - printed after a `check` that never ran, or stopped on an empty corpus. `close` does not run `check`
    # (minutes, and it writes); it reads the record every check leaves and hashes the filed documents as they are now
    # (krokai/checkrecord.py says what gates and what only names).
    S.begin(9)
    clean = False
    info = {"profile": "filing" if filing else "compat"}
    try:
        from .checkrecord import judge
        passes, clean = judge(cfg, printer=S, filing=filing, info=info)      # K226b: the recorded decision
        if not passes:
            S.gate()
    except (SystemExit, Exception) as exc:                            # noqa: BLE001
        S("\n[9] quotations checked: could not be told (%s)  🔴" % type(exc).__name__)
        S.gate()
    # K405e (design K405b D12): the last check's part-2 entries with no read recorded (`krokai decide read`) - a plain
    # line after the record's own: it never gates, never withholds ALL CLEAR and never moves the step's state or `who`
    # (decision_register.close_reading_line says why); a register krokai cannot read costs the step nothing
    try:
        from .decision_register import close_reading_line, after_check_line
        rl = close_reading_line(cfg.root)
        if rl:
            S("      " + rl)
        al = after_check_line(cfg.root)            # K405f (D15): statements the last check's pages do not hold
        if al:
            S("      " + al)
    except Exception:                                                 # noqa: BLE001 - a view never costs the step
        pass

    # [10] K264: when the law was last confirmed at its publishers. ADVISORY - never gated, never the exit code (the
    # threshold, 20 days, is the owner's choice over a measured cadence, not a rule of law; krokai/dates.py `STALE_DAYS`).
    S.begin(10)
    try:
        from .dates import close_line
        said = {}
        S("\n%s" % close_line(cfg, info=said)[0])
        if said.get("absent"):
            S.absent()                              # K416: no law file yet
    except Exception as exc:                                          # noqa: BLE001
        S("\n[10] law dates (advisory): could not be told (%s)  🟡" % type(exc).__name__)

    # [11] K266c: a petition letter kept as sections is filed as the ASSEMBLED letter - a section edited after the last
    # assembly is not in it, and [9] stays clean (the record covers the section `check` read on its own). Shown only
    # when the matter has a workspace; gated on a broken manifest or a stale letter; the criteria count is advisory.
    # K401: with no workspace the step now says so in one line - `next` lists every step, and a step that prints
    # nothing cannot be shown (K398 fixed the same silence for [6]).
    S.begin(11)
    got = None
    try:
        from .criteria import close_lines
        kinds = []                                  # K416: who the step's own lines name (`criteria.close_lines`)
        got = close_lines(cfg, filing=info.get("profile") == "filing", who=kinds)   # K332: the profile [9] judged under
        if got is not None:
            S("\n%s" % "\n".join(got[0]))
            S.who(kinds)
            if not got[1]:
                S.gate()
        else:
            # K416: no workspace - nothing to judge; whether this matter is a petition, and its category, is the
            # attorney's decision, and `petition init` records it
            S.absent()
            S.who(["attorney", "agent"])
            S("\n[11] petition workspace: none in this matter (`krokai petition init <category>` makes one)  OK")
    except Exception as exc:                                          # noqa: BLE001
        S("\n[11] petition workspace: could not be told (%s)  🔴" % type(exc).__name__)
        S.gate()

    # [12] 🔴 K388: the evidence intake record against the disk (`krokai evidence`, quick mode) - an original whose bytes
    # changed, or that is gone with no deletion line, or a damaged line. Gated under the filing profile: the filing
    # decision asked its quotations of files that are no longer what was received. Named (🟡) under the default.
    filing = info.get("profile") == "filing"
    S.begin(12)
    try:
        from . import evidence as ev_mod
        s = ev_mod.scan(cfg)
        red = ev_mod.red_count(s)
        S.count(red)
        if not s.get("present"):
            if s.get("files_on_disk"):
                S.who(["team", "agent"])            # K416: an agent runs `evidence add`; who brought each file, a person
            else:
                S.absent()                          # K416: no record and no exhibit file
            S("\n[12] evidence record: none in this matter (%s)%s" % (
                ev_mod.MANIFEST.replace(os.sep, "/"),
                " - %d exhibit file(s) never taken in (`krokai evidence add`)  🟡" % s["files_on_disk"]
                if s.get("files_on_disk") else ", and no exhibit file  OK"))
        elif red:
            S("\n[12] evidence record: %d original(s) changed or gone with no deletion line, or damaged line(s)  %s"
              % (red, "🔴" if filing else "🟡"))
            S("      `krokai evidence` names each: put the received file back, or record why it changed (`krokai "
              "evidence delete <file> --why ... --apply`, then `add`)%s"
              % ("" if filing else " - `close --filing` gates on it"))
            if filing:
                S.gate()
        else:
            if not (s.get("recorded") or s.get("unrecorded")):
                S.absent()                          # K416: the record holds no file, and no exhibit file waits
            S("\n[12] evidence record: %d file(s) recorded, every original as taken in%s  OK"
              % (s.get("recorded") or 0, "; %d file(s) with no line (`krokai evidence`)" % len(s["unrecorded"])
                 if s.get("unrecorded") else ""))
        lang = s.get("languages") or {}
        if s.get("present") and lang.get("not_stated"):
            # 🔴 K378d (D10): named, never gated - krokai reads letters, never a language; a person states each one
            S("      language not stated: %d of %d original(s) - `krokai evidence text` lists them; a person who read "
              "the page states it (`krokai evidence add <file or folder> --language <code> --apply`)  🟡"
              % (len(lang["not_stated"]), lang["originals"]))
        if s.get("present") and s.get("unlinked"):
            # 🔴 K378e (D11): named, never gated - the passes still count as originals in the decision, the reason beside
            from .translations import UNLINKED_TITLE
            S("      %s: %d - `krokai evidence` prints the command that records each as derived  🟡"
              % (UNLINKED_TITLE.lower(), len(s["unlinked"])))
    except Exception as exc:                                          # noqa: BLE001
        S("\n[12] evidence record: could not be read (%s)  %s" % (type(exc).__name__, "🔴" if filing else "🟡"))
        if filing:
            S.gate()

    # [13] K401: the client questionnaire (`krokai questionnaire`, K390) - a required answer still empty, the
    # attorney's questions open, a line krokai cannot read or a block the file lacks. Gated under the filing profile,
    # named (🟡) under the default - [12]'s rule. A petition matter with none is told how to make one and never gated:
    # the questionnaire is a tool, not a requirement. Measured before it was allowed to gate (A1 rule 2): the real
    # matters' copies hold no questionnaire (it shipped in 0.33.0), so this step changes nothing for them.
    cat_id = None
    S.begin(13)
    try:
        from . import questionnaire as Q
        cat_id = Q._workspace_category(cfg)
        code, rep, rel, qlines = Q.state(cfg)
        cat_id = cat_id or (rep or {}).get("category")
        if code == 3:
            if cat_id:
                S.who(["agent"])                    # K416: `questionnaire make` is an agent's; the answers are not
                S("\n[13] questionnaire: none in this %s matter (%s) - `krokai questionnaire make --category %s` "
                  "writes one  🟡" % (cat_id, rel, cat_id))
            else:
                S.absent()                          # K416
                S("\n[13] questionnaire: none in this matter (%s)  OK" % rel)
        elif rep is None:
            S("\n[13] questionnaire %s: not read - %s  %s" % (rel, qlines[0].lstrip("🔴 "), "🔴" if filing else "🟡"))
            S.who(["agent"])
            if filing:
                S.gate()
        elif code == 0:
            S("\n[13] questionnaire %s: every required answer written, every line reads  OK" % rel)
        else:
            n_req, n_att = len(rep["empty_required"]), len(rep["attorney_open"])
            n_fix = len(rep["defects"]) + len(rep["missing"])
            S.count(n_req + n_att + n_fix)
            S("\n[13] questionnaire %s: %d required answer(s) empty, %d of the attorney's open, %d line(s) or block(s) "
              "to fix  %s" % (rel, n_req, n_att, n_fix, "🔴" if filing else "🟡"))
            S("      `krokai questionnaire` names each; the client and the attorney answer, krokai writes no answer%s"
              % ("" if filing else " - `close --filing` gates on it"))
            # K416: a required answer not marked the attorney's is the client's (`questionnaire.validate` sorts them so)
            S.who((["client"] if n_req else []) + (["attorney"] if n_att else []) + (["agent"] if n_fix else []))
            if filing:
                S.gate()
    except Exception as exc:                                          # noqa: BLE001
        S("\n[13] questionnaire: could not be read (%s)  %s" % (type(exc).__name__, "🔴" if filing else "🟡"))
        if filing:
            S.gate()
    if got is None:
        # K405c2 (D9): with no petition workspace [11] says nothing of the category; the questionnaire's answer and the
        # headers are compared here - one 🟡 line when they disagree, never a gate
        try:
            from .request_list import category_line
            cl = category_line(cfg)
            if cl:
                S("      " + cl)
                S.who(list(S.steps[-1]["who"] or ("client", "attorney")) + ["attorney"])
        except Exception:                                             # noqa: BLE001 - a view never costs the step
            pass

    # [14] K401: the document request list (`krokai requests`, K390b2) - each line's own «blocks_filing» (a document
    # neither received nor closed by a word), a line or a link to fix. [13]'s rule: gated under filing, named under the
    # default, a petition matter with none told how to make one. `requests --json` said «blocks_filing» per line since
    # K390b2 and `close` never read it - `next` and `close` would have disagreed about the same line.
    S.begin(14)
    try:
        from . import request_list as R
        code, rep, rel, rlines = R.state(cfg)
        if code == 3:
            if cat_id:
                S.who(["agent"])                    # K416: `requests make` is an agent's
                S("\n[14] request list: none in this %s matter (%s) - `krokai requests make --category %s` writes "
                  "one  🟡" % (cat_id, rel, cat_id))
                early = _early_docs(cat_id)             # K377b: what that list asks first, named (K381)
                if early:
                    S("      it asks first, to gather early: %s" % "; ".join(early))
            else:
                S.absent()                          # K416
                S("\n[14] request list: none in this matter (%s)  OK" % rel)
        elif rep is None:
            S("\n[14] request list %s: not read - %s  %s" % (rel, rlines[0].lstrip("🔴 "), "🔴" if filing else "🟡"))
            S.who(["agent"])
            if filing:
                S.gate()
        else:
            open_lines = [it for it in rep["lines"] if it.get("blocks_filing")]
            n_fix = len(rep["defects"]) + len(rep["missing_blocks"]) + len(rep["record_problems"])
            if not (open_lines or n_fix):
                S("\n[14] request list %s: every line received or closed by a word  OK" % rel)
            else:
                S.count(len(open_lines) + n_fix)
                S("\n[14] request list %s: %d line(s) open, %d to fix  %s"
                  % (rel, len(open_lines), n_fix, "🔴" if filing else "🟡"))
                S("      `krokai requests` names each line, who it waits for and what to do%s"
                  % ("" if filing else " - `close --filing` gates on it"))
                early = _early_docs(cat_id, only={it.get("line_id") for it in open_lines if it.get("lead")})
                if early:                               # K377b: an open consultation is named, not only counted
                    S("      open, to gather early: %s" % "; ".join(early))
                S.who([_request_who(it.get("who")) for it in open_lines] + (["agent"] if n_fix else []))
                if filing:
                    S.gate()
    except Exception as exc:                                          # noqa: BLE001
        S("\n[14] request list: could not be read (%s)  %s" % (type(exc).__name__, "🔴" if filing else "🟡"))
        if filing:
            S.gate()

    # [15] K391c: the client data card (`krokai card`) - counts and field ids only, never a value (K391b D11, D13). A
    # difference is a line for a person (🟡), never a gate, under any profile (D10: a red there is what makes an agent
    # «correct» a source or an answer until the line goes); a binding krokai cannot trust (`card` exit 1) is [12]'s
    # rule - gated under the filing profile, named under the default. A matter with no card input reads «absent».
    S.begin(15)
    try:
        from . import card as C
        rep = C.build(cfg)
        sm, code = rep["summary"], rep["exit"]
        # K396c (design K396b D12): with the spouse's or a child's values the counts span every person - say how many
        of_n = " of %d person(s)" % sm["persons"] if sm.get("persons", 1) > 1 else ""
        if not sm["occurrences"] and code in (0, 2):
            S.absent()                              # K416: no card answer, no bound fact
            S("\n[15] client data card: nothing to compare yet - no answer to a card question, no fact bound to a "
              "card field  OK")
        elif code == 1:
            S.count(len(rep["defects"]))
            S("\n[15] client data card: %d binding(s) krokai cannot trust  %s"
              % (len(rep["defects"]), "🔴" if filing else "🟡"))
            S("      `krokai card` names each - a field it does not know, a span off its slice, a fact sliced from "
              "other bytes than the evidence record's%s" % ("" if filing else " - `close --filing` gates on it"))
            S.who(["agent"])
            if filing:
                S.gate()
        elif code in (3, 4):
            n = len(rep["unread"]) + len(rep["missing"])
            S.count(n)
            S("\n[15] client data card: %d bound file(s) gone or unreadable - `krokai card` names each  🟡" % n)
            S.who(["team"])
        elif code == 2 and sm["side_by_side"]:      # K396c (K396b2 check 15): not «each holds one» - it is false here
            S("\n[15] client data card: compared 0 of %d field(s)%s - %d set side by side (another script, or no date "
              "krokai reads), %d with one occurrence; `krokai card` shows them  🟡"
              % (sm["fields"], of_n, sm["side_by_side"], sm["single"]))
            S.who(["team"])
        elif code == 2:
            S("\n[15] client data card: compared 0 of %d field(s)%s - each holds one occurrence; `krokai facts add ... "
              "--card <field> --card-from <words>` binds a document's words to a field  🟡" % (sm["fields"], of_n))
            S.who(["agent"])
        elif sm["to_read"]:
            S.count(sm["to_read"])
            S("\n[15] client data card: compared %d of %d field(s)%s, %d to read - `krokai card` sets each beside its "
              "sources; a person decides, never by editing a source or an answer  🟡"
              % (sm["compared"], sm["fields"], of_n, sm["to_read"]))
            S.who(["team"])
        else:
            S("\n[15] client data card: compared %d of %d field(s)%s, no difference among them  OK"
              % (sm["compared"], sm["fields"], of_n))
    except Exception as exc:                                          # noqa: BLE001
        S("\n[15] client data card: could not be read (%s)  🟡" % type(exc).__name__)

    # [16] K380e2 (design K380b D9): the support-letters register - what it says is open, to read before filing
    # (`letter_register.filing_lines`, the lines `check --filing` prints in its decision block). Never a gate under any
    # profile: «not registered» is a count anyone clears by typing `--by` (a reading list made a gate - K316), and 9 of 9
    # opinions kept the exit codes. No step at all when the matter has no register and names no letter (D13): a matter
    # without letters prints what it printed before, and `next` lists the step only where there is one.
    begun = False
    try:
        from . import letter_register as LR
        from .run import draft_docs
        sm = LR.check_scan(cfg, draft_docs(cfg, unread=[]))
        if sm:
            S.begin(16)
            begun = True
            lines = LR.filing_lines(sm, ind="      ")
            n = len(LR.open_ids(sm))
            if lines:
                S.count(n)
                bad = len(sm.get("problems") or ())
                S("\n[16] letters register: %d letter(s) with something to read before filing%s - never the gate  🟡"
                  % (n, ", %d register line(s) krokai cannot read" % bad if bad else ""))
                for ln in lines[1:]:
                    S(ln)
                S.who(["team"])
            else:
                S("\n[16] letters register: %d registered, %d excluded - nothing open  OK"
                  % (len(sm.get("registered") or ()), len(sm.get("excluded") or ())))
    except Exception as exc:                                          # noqa: BLE001
        if not begun:
            S.begin(16)
        S("\n[16] letters register: could not be read (%s)  🟡" % type(exc).__name__)

    # [17] K394d2 (design K394d §3 S): the exhibit index's criterion groups against the sections' evidence blocks
    # (`exhibit_index.close_lines`, the comparison `check-exhibits` prints in full). Gated only under the filing profile
    # and only on the certain class - an exhibit a block declares under a criterion whose every group in the list
    # leaves it out; a wrong group mapping would block a filing, a missed one costs a line. No step at all with no
    # category or no group that names a criterion - except «absent» under the filing profile for a category whose
    # USCIS page asks for the index (eb1a, eb1b: «index» in its data): plain `close` prints what it printed before.
    try:
        from .exhibit_index import close_lines as index_lines
        got = index_lines(cfg, filing=filing)
        if got is not None:
            S.begin(17)
            S("\n%s" % "\n".join(got[0]))
            S.who(["team"])
            if got[1].get("count") is not None:
                S.count(got[1]["count"])
            if got[1].get("absent"):
                S.absent()
            if got[1].get("gate"):
                S.gate()
    except Exception as exc:                                          # noqa: BLE001
        S.begin(17)
        S("\n[17] exhibit index: could not be told (%s)  🟡" % type(exc).__name__)

    # [18] K394e (design K394b D5 / D12 A3): the exhibit files an online filing's upload asks otherwise of - over
    # «12MB», not a PDF / JPG / JPEG by their bytes, encrypted (`uploads.py`, the page's words in one home). A reading
    # list under every profile, never the gate: a filing sent by mail uploads nothing, and no record says which route
    # the filing takes (K336). No step at all when no exhibit file is named: a matter within the page's asks prints what
    # it printed before.
    begun = False
    try:
        from . import uploads as UP
        from .evidence import companions, recorded_ids
        from .exhibit_check import upload_findings
        from .exhibit_index import matter_inputs
        _pet, exh = matter_inputs(cfg, petition=False)
        found = upload_findings(exh, recorded=recorded_ids(cfg), derived=companions(cfg))[0] if exh else []
        lines = UP.close_lines(found)
        if lines:
            S.begin(18)
            begun = True
            S("\n" + "\n".join(lines))
            S.who(["team"])
            S.count(len(found))
    except Exception as exc:                                          # noqa: BLE001
        if not begun:
            S.begin(18)
        S("\n[18] exhibit files for an online filing: could not be told (%s)  🟡" % type(exc).__name__)

    info["category"] = cat_id
    return not any(s["gated"] for s in S.steps), clean, info, S.steps


# ------------------------------------------------------------------------------------------------- the state
_CMD = re.compile(r"`(krokai [^`]+)`")


def _item(step, row):
    n, sid, stage, who, name, frm = row
    lines = step["lines"]
    do = []
    for ln in lines:
        for c in _CMD.findall(ln):
            if c not in do:
                do.append(c)
    yellow = any("🟡" in ln or "🔴" in ln for ln in lines)
    return {"id": sid, "stage": stage, "step": n, "name": name,
            "state": "open" if step["gated"] or yellow else "absent" if step.get("absent") else "done",
            "blocks_filing": step["gated"],
            "who": list(step["who"] or who), "count": step["count"],
            "what": re.sub(r"^\[\d+\]\s*", "", lines[0]).strip() if lines else "", "do": do, "from": frm,
            "lines": lines}


def state(cfg):
    """The matter's state as `krokai next --json` prints it: every `close` step, judged as `close --filing` judges, in
    the order of work. Computed now from the records on disk; nothing is written."""
    from . import __version__
    from .sentinel import SENTINEL
    _ok, _clean, info, steps = close_steps(cfg, filing=True, pr=lambda *a, **k: None)
    by = {s["n"]: s for s in steps}
    items = [_item(by[row[0]], row) for row in STEPS if row[0] in by]
    return {"generated_by": SENTINEL, "krokai": __version__, "schema": SCHEMA, "reference": REFERENCE,
            "profile": "filing", "category": info.get("category"),
            "blocks_filing": sum(1 for it in items if it["blocks_filing"]),
            "open": sum(1 for it in items if it["state"] == "open"),
            "done": sum(1 for it in items if it["state"] == "done"),
            "absent": sum(1 for it in items if it["state"] == "absent"),
            "stages": [{"id": s, "title": t} for s, t in STAGES], "items": items}


def _short(text, n):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def render(p, cap=CAP):
    """`krokai next`'s printout: the items that block filing first, in the order of work, each with its first command
    and who does it; then the open ones that block nothing, then those with nothing there yet (state «absent» in
    `--json`), then those with nothing open (state «done»), each with the command its lines name - inside `cap`
    characters, the items left out counted (the whole list is `--json`)."""
    items = p.get("items") or []
    block = [it for it in items if it.get("blocks_filing")]
    soft = [it for it in items if it.get("state") == "open" and not it.get("blocks_filing")]
    absent = [it for it in items if it.get("state") == "absent"]
    done = [it for it in items if it.get("state") == "done"]
    head = ("krokai next · category %s · judged as `krokai close --filing` judges: %d item(s) block filing"
            % (p.get("category") or "none", len(block)))
    tail = ("Each 🔴 item is a step `krokai close --filing` gates on; nothing here says whether the matter qualifies or "
            "is ready to file. The whole list: krokai next --json")
    chunks = []
    for k, it in enumerate(block, 1):
        what = re.sub(r"\s*🔴\s*$", "", it.get("what", ""))           # the line's own closing mark: 🔴 leads it here
        c = " %d %-8s 🔴 %s  [%s]" % (k, it.get("stage", ""), _short(what, 150), "+".join(it.get("who") or []))
        if it.get("do"):
            c += "\n             -> %s" % _short(it["do"][0], 110)
        chunks.append(c)

    def listing(label, its, with_do):
        parts = []
        for it in its:
            bit = "%s: %s" % (it.get("stage", ""), it.get("name", ""))
            if with_do and it.get("do"):
                bit += " (%s)" % _short(it["do"][0], 70)
            parts.append(bit)
        return "%s (%d): %s" % (label, len(its), " · ".join(parts)) if its else ""

    soft_line = listing("open, not blocking", soft, True)
    # K401b: «nothing open», never «done» - on a fresh matter the questionnaire, the evidence record and the petition
    # workspace have nothing open because nothing is there yet; and such a step's own line may name the command that
    # starts it (`krokai petition init <category>`), which an agent following this list would otherwise never meet.
    # K416: those now have their own state and line, before the steps whose work is in the matter and has nothing open.
    absent_line = listing("nothing there yet", absent, True)
    done_line = listing("nothing open", done, True)

    def size(lines):
        return sum(len(x) + 1 for x in lines if x)

    out, left = [head], 0
    for i, c in enumerate(chunks):
        more = len(chunks) - i - 1
        need = [c] + (["... and %d more item(s) that block filing - krokai next --json" % more] if more else [])
        if size(out + need + [tail]) > cap:
            left = len(chunks) - i
            break
        out.append(c)
    if left:
        out.append("... and %d more item(s) that block filing - krokai next --json" % left)
    for extra in (soft_line, absent_line, done_line):
        if not extra:
            continue
        room = cap - size(out + [tail]) - 1
        if room > 40:
            out.append(_short(extra, room))
    out.append(tail)
    return "\n".join(x for x in out if x)


# --------------------------------------------------------------------------------------------- the reference
ITEM = (
    ("id", "string", True, "the step's name, stage.what - stable across runs"),
    ("stage", "string", True, "the stage of work it belongs to - one of «stages», in their order"),
    ("step", "integer", True, "its number in `krokai close`'s printout ([1] .. [14])"),
    ("name", "string", True, "a short name of the step"),
    ("state", "string", True, " ".join("«%s» - %s." % (s, d) for s, d in STATES)),
    ("blocks_filing", "boolean", True, "true exactly when `krokai close --filing` gates on this step - the same line "
                                       "of code decides both"),
    ("who", "array", True, "who does what the step has open, in this order (the people first): "
                           + " ".join("«%s» - %s." % (w, d) for w, d in WHO)
                           + " Every value but «agent» is a person: an agent asks or waits, never acts for them"),
    ("count", ["integer", "null"], True, "how many things the step names, when it counts them; null otherwise"),
    ("what", "string", True, "the step's first line, as `close` prints it"),
    ("do", "array", True, "the krokai commands the step's lines name, in their order - the first is the next one"),
    ("from", "string", True, "the function the step reads - the one home of its rule"),
    ("lines", "array", True, "every line the step prints in `close`"),
)
TOP = (
    ("generated_by", "string", True, "krokai's tool-output marker (as in result.json)"),
    ("krokai", "string", True, "the krokai version that computed it"),
    ("schema", "integer", True, "the format's number: it rises when a described key is removed, renamed, or changes "
                                "type or meaning; keys may be added without it"),
    ("reference", "string", True, "the command that prints this reference"),
    ("profile", "string", True, "always «filing»: «blocks_filing» is judged as `krokai close --filing` judges"),
    ("category", ["string", "null"], True, "the petition category of the matter's workspace or questionnaire; null "
                                           "when it has none"),
    ("blocks_filing", "integer", True, "how many items block filing"),
    ("open", "integer", True, "how many items are open, blocking or not"),
    ("done", "integer", True, "how many items are done - their work is in the matter and nothing in it is open"),
    ("absent", "integer", True, "how many items have nothing in the matter yet to judge"),
    ("stages", "array", True, "the stages of work, in their order"),
    ("items", "array", True, "every `close` step as an item, in the order of work - computed on every call from the "
                             "records on disk, never stored"),
)
STAGE = (
    ("id", "string", True, "the stage's name"),
    ("title", "string", True, "what it covers"),
)


def json_schema():
    """The reference of `krokai next --json` as a JSON Schema (draft 2020-12) document, generated from the tables
    above - the one home of what each key means (K400's way for result.json)."""
    from .resultjson import _obj
    item = _obj(ITEM, "one `close` step", {
        "who": {"items": {"type": "string", "enum": list(WHO_IDS)}},
        "do": {"items": {"type": "string"}}, "lines": {"items": {"type": "string"}},
        "state": {"enum": [s for s, _d in STATES]}, "stage": {"enum": [s for s, _t in STAGES]}})
    top = _obj(TOP, None, {"stages": {"items": _obj(STAGE, "a stage of work")}, "items": {"items": item},
                           "schema": {"const": SCHEMA}, "profile": {"const": "filing"}})
    top.update({"$schema": "https://json-schema.org/draft/2020-12/schema", "title": "krokai next --json",
                "description": "The matter's state: every `krokai close` step, judged as `close --filing` judges, in "
                               "the order of work, with what to do and who does it. Computed on every call, never "
                               "stored. Every object allows keys it does not describe (a newer krokai may add them)."})
    return top
