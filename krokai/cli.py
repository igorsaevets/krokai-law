# -*- coding: utf-8 -*-
"""`krokai <command>` - everything the toolkit does, from one entry point.

Design note: every command that can be wrong about the world prints **what it looked at**, not just
its conclusion. A checker whose output is a single number teaches you to trust the number; a checker
that says "42 source files, 3 of them with no text layer, 2 excluded as your own writing" lets you
notice that the folder you meant is not the folder it read.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys

from . import __version__, held
from ._datadir import data_dir, data_file

if hasattr(sys.stdout, "reconfigure"):
    # Without this, output goes out in the console's legacy code page on Windows and any non-ASCII
    # verdict arrives as mojibake - i.e. the warning is unreadable exactly where it is needed.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


# ---------------------------------------------------------------------------------- init
from .sentinel import CLAUDE_BEGIN, CLAUDE_END   # noqa: E402 - K194: their home (`upgrade` reads them too)
# K317: the rules' one home - printed at the end of `--help`, by every `init`, first in the matter block (and AGENTS.md
# opens with the same text); `agent_rules.py` says why each place.
from .agent_rules import RULES as AGENT_RULES, COPY_LINE as AGENT_COPY_LINE   # noqa: E402


def _krokai_command():
    """The command that runs THIS copy of the toolkit from ANY working directory.

    🔴 `python -m krokai` only works while the clone is the working directory or on `sys.path` -
    and the client's assistant works in the MATTER folder, which is neither. Running the package
    DIRECTORY (`python <clone>/krokai`) goes through `__main__.py` and works from anywhere, so
    that is the form everything user-facing is rendered with. The path is quoted: real installs
    sit under folders with spaces.
    """
    return 'python "%s"' % os.path.abspath(HERE)


def _render_snippet():
    # data_dir(), not ROOT: `<pkg>/..` is `site-packages` in an installed copy. See _datadir.py.
    tpl_path = os.path.join(data_dir("templates"), "CLAUDE.md.snippet")
    tpl = io.open(tpl_path, encoding="utf-8", errors="replace").read()
    # The leading HTML comment is instructions for the person pasting by hand. Rendered into a
    # client's CLAUDE.md it would be loaded into context on every request while saying nothing to
    # the assistant - so the renderer strips it.
    stripped = tpl.lstrip()
    if stripped.startswith("<!--"):
        end = stripped.find("-->")
        if end >= 0:
            tpl = stripped[end + 3:]
    # K317: the block OPENS with the rules - a CLAUDE.md that loads on demand past its size limit reaches the model by
    # its start only (code.claude.com/docs/en/memory), and the start is where a skimming reader stops.
    # K401b: the daily commands come from `matter.DAILY`, the table `--help` and `init` print theirs from - never a
    # list kept by hand here (K397 f52 6.3: three such lists had drifted apart).
    from .matter import daily_lines
    return (tpl.strip().replace("{KROKAI_RULES}", AGENT_RULES.strip())
            .replace("{KROKAI_COMMANDS}", "\n".join(daily_lines("{KROKAI}"))).replace("{KROKAI}", _krokai_command()))


def _claude_block_body():
    """The managed block exactly as `write_claude_block` writes it (markers included) - also what
    `doctor` compares a matter's block with (K114)."""
    return (CLAUDE_BEGIN + "\n"
            + "<!-- Everything between these two marker lines is REWRITTEN by `krokai init`. "
              "Put your own notes outside the markers, or they will not survive a refresh. -->\n"
            + _render_snippet() + "\n" + CLAUDE_END)


def write_claude_block(root, printer=print):
    """Append or refresh the krokai block in the matter's CLAUDE.md, between markers.

    WHY THIS IS PART OF `init` AND NOT A MANUAL STEP. The block lives in the matter's ROOT
    CLAUDE.md because that is the one instruction surface that is re-read at every session start
    AND after every /compact on the client's machine. The hooks are the mechanism that cannot be
    forgotten; this block is the standing reminder of how the matter works - and before this
    existed, the template shipped in `templates/` and nothing in the install path ever placed it,
    so the piece that survives a compaction was exactly the piece nobody installed.

    Target: the matter's `CLAUDE.md`, or `AGENTS.md` when only that exists. Idempotent by
    markers: outside the markers the TEXT is not modified (the append path trims trailing blank
    space at end-of-file, and the file's own line-ending style is preserved), a re-run refreshes
    only the block, and an existing file is appended to rather than replaced. States this
    function cannot edit safely - an orphaned or duplicated marker, a non-UTF-8 file - are
    refused with instructions, never repaired by guesswork.
    """
    body = _claude_block_body()
    target = os.path.join(root, "CLAUDE.md")
    if not os.path.exists(target) and os.path.exists(os.path.join(root, "AGENTS.md")):
        target = os.path.join(root, "AGENTS.md")
    cur, raw = "", b""
    if os.path.exists(target):
        raw = io.open(target, "rb").read()
        # 🔴 STRICT decode, refuse on failure. The first draft read with errors="replace" and
        # wrote the result back - which would have rewritten every non-UTF-8 byte in the USER'S
        # OWN text as U+FFFD, file-wide, while reporting success. A reviewer traced it before a
        # client paid for it. This tool edits its block; it has no licence to transcode the file.
        try:
            cur = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise SystemExit(
                "%s is not UTF-8, and rewriting it would corrupt your own text outside the "
                "krokai block. Nothing was written. Convert the file to UTF-8 (or run with "
                "--no-claude-md and paste templates/CLAUDE.md.snippet by hand)." % target)
        cur = cur.replace("\r\n", "\n")
    if cur.count(CLAUDE_BEGIN) > 1 or cur.count(CLAUDE_END) > 1:
        # A marker string pasted INSIDE the block as an example makes the refresh cut at the
        # wrong boundary - reviewer-traced. Duplicates are a state this function cannot edit
        # safely, so it refuses rather than guessing which marker is real.
        raise SystemExit(
            "%s contains a krokai marker more than once - probably pasted as an example. "
            "Nothing was written. Remove the extra marker line(s), then re-run." % target)
    has_b, has_e = CLAUDE_BEGIN in cur, CLAUDE_END in cur
    if has_b != has_e:
        # 🔴 An orphaned marker means a human edited inside the block. With one marker missing,
        # the refresh path would have swallowed everything between the surviving marker and
        # wherever the partner next appeared - the user's text, deleted, under the word
        # "refreshed". Reviewer-traced. A file in an unexpected state is refused, not repaired.
        raise SystemExit(
            "%s contains one krokai marker but not the other - a hand edit removed %s. Nothing "
            "was written. Restore or delete the remaining marker line, then re-run."
            % (target, CLAUDE_END if has_b else CLAUDE_BEGIN))
    if has_b and has_e:
        pre, _b, rest = cur.partition(CLAUDE_BEGIN)
        _m, _e, post = rest.partition(CLAUDE_END)
        new, action = pre + body + post, "refreshed in"
    elif cur.strip():
        new, action = cur.rstrip() + "\n\n" + body + "\n", "appended to"
    else:
        new, action = body + "\n", "created"
    # Preserve the file's own line endings: a CRLF file silently flipped to LF is a whole-file
    # diff in the client's version control for a three-line change. Ours stay \n internally.
    # And the write is ATOMIC - temp file, then os.replace - because `open(..., "w")` truncates
    # first, and a crash between the truncation and the write would have cost the client their
    # whole CLAUDE.md (reviewer-named; this module's own sibling gateways already wrote that way).
    nl = "\r\n" if b"\r\n" in raw else "\n"
    tmp_path = target + ".krokai-tmp"
    with io.open(tmp_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(new.replace("\n", nl) if nl != "\n" else new)
    held.replace(tmp_path, target, temp=True)     # K107c: an editor or a sync client holding it is waited for
    return target, action


def cmd_init(a):
    from .config import TEMPLATE, CONFIG_NAME
    from .bank import BANK_HEADER
    from .library import INDEX_HEADER

    root = os.path.abspath(a.path or ".")
    # 🔴 Refuse to initialise a matter inside the toolkit's own checkout (R78 panel, named
    # independently by three reviewers). `init` targets the cwd, and in the clone root the
    # target CLAUDE.md is the repository's @AGENTS.md bridge - the block would be appended
    # after the import, matter folders (law/, case/) would land in the source tree, and the
    # repo pin would keep passing because the bare bridge line is still present. Same two
    # markers as the self-test's `_is_source_checkout`: either alone is too weak.
    if (os.path.isfile(os.path.join(root, "CHANGELOG.md"))
            and os.path.isfile(os.path.join(root, "krokai", "selftest.py"))):
        raise SystemExit(
            "%s looks like the krokai repository itself, not a client matter. Refusing to "
            "initialise a matter inside the toolkit's own tree - run this from the matter "
            "folder instead:  cd <matter> && krokai init ." % root)
    cfgp = os.path.join(root, CONFIG_NAME)
    if getattr(a, "claude_md_only", False):
        # K114: before the casefile test - it printed «already exists. Nothing was touched.» and then
        # refreshed the block, the exact run 0.27.0's upgrade notes and `krokai upgrade` ask for.
        target, action = write_claude_block(root)
        print("assistant block %s %s" % (action, target))
        if not getattr(a, "no_skills", False):
            _print_skills(root, print)
        print(_NEXT_LINE)
        _print_agent_rules(print)
        return 0
    if os.path.exists(cfgp) and not a.force:
        print("%s already exists. Nothing was touched. Use --force to overwrite." % cfgp)
        print("(the assistant block can still be refreshed on its own: `krokai init . --claude-md-only`)")
        print(_NEXT_LINE)
        _print_agent_rules(print)
        return 1

    made = []
    for rel in ("law", "case", "guides", "research", "notices"):    # K310g (D1): received notices, outside every tier
        d = os.path.join(root, rel)
        if not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
            made.append(rel + "/")

    # K374: the evidence folder casefile.json names, with its layers - only when it is new or empty (`make_layers`
    # never arranges evidence someone already filed) - and the intake record's first line, never over an existing one.
    from . import evidence
    for d in TEMPLATE["exhibits"]:
        ex = os.path.join(root, d)
        had = os.path.isdir(ex)
        layers = evidence.make_layers(ex)
        if not had and os.path.isdir(ex):
            made.append(d + "/" + (" (%s)" % ", ".join(os.path.basename(x) + "/" for x in layers) if layers else ""))
    if evidence.start(root):
        made.append(evidence.MANIFEST.replace(os.sep, "/") + " (the evidence intake record)")

    json.dump(TEMPLATE, io.open(cfgp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    made.append(CONFIG_NAME)

    for rel, header in (("case/QUOTE-BANK.md", BANK_HEADER),
                        ("law/INDEX.md", INDEX_HEADER)):
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            io.open(p, "w", encoding="utf-8", newline="\n").write(header)
            made.append(rel)

    # Site-access map (R79-F3). A per-matter record of which publishers this environment can
    # reach, in the matter root (not law/, which is primary sources only) so a human sees it
    # from the shell. Never overwritten: a matter that ran through walls already has notes here
    # and this init is not authorised to lose them.
    sa_path = os.path.join(root, "SITE-ACCESS.md")
    if not os.path.exists(sa_path):
        try:
            tpl = io.open(data_file("templates/SITE-ACCESS.md"), encoding="utf-8").read()
        except OSError:
            tpl = ""                                       # ship-time contract; degrade gracefully
        if tpl:
            io.open(sa_path, "w", encoding="utf-8", newline="\n").write(tpl)
            made.append("SITE-ACCESS.md")

    if not getattr(a, "no_claude_md", False):
        target, action = write_claude_block(root)
        made.append("%s (assistant block %s)" % (os.path.basename(target), action))
    if not getattr(a, "no_skills", False):
        # K330b: the exhibit-labels skill, where Claude Code and Codex look for a project's skills
        from .labels import write_skills
        for path, action in write_skills(root):
            made.append("%s (skill %s)" % (os.path.relpath(path, root), action))

    print("created in %s:" % root)
    for m in made:
        print("   %s" % m)
    # K401b: `next` first - it judges the matter's steps in the order of work each time it runs (K316: agents read this
    # printout); the daily commands below come from `matter.DAILY`, the table the matter block and `--help` print from.
    from .matter import daily_lines
    print("""
Next - `krokai next` judges this matter now: what blocks filing, the command for each step, and who does it (the
client, the attorney, the team or an agent). Run it at the start of each session and after each step. Before the
first one:
  1. Put PRIMARY SOURCES in law/  - statutes, regulations, decisions, agency manuals AS PUBLISHED.
     🔴 Nothing of your own in there. A quotation copied out of your own memo would otherwise
     verify against your own memo, and a mistake made once would validate itself forever.
  2. Put what gets filed, and what it rests on, in case/; your guides in guides/; research/ holds notes
     krokai never grades as filed (rule 1 below).
  3. Put the EVIDENCE in exhibits/ - client-documents/, client-statements/, third-party/, letters/,
     translations/ - and take each file in as it arrives:
       krokai evidence add <file> --origin client|third-party|agent --received YYYY-MM-DD --apply
     (its sha256, origin and date go into .krokai/evidence.jsonl; `krokai evidence` then reads a changed or
     vanished original red. A hash proves the bytes, never that a document is genuine.)
     The folder says what a document is; --origin says who handed you the FILE: everything the client
     sent is «client» - an article in third-party/ too. Add --exhibit A-1 once its exhibit id is known.

The daily commands, in the order of work:""")
    for line in daily_lines("krokai", block=False):
        print(line)
    _print_agent_rules(print)
    return 0


# K401b: an `init` that changes nothing (the matter exists) or refreshes only the block still points at the order of work.
_NEXT_LINE = "What to do now in this matter, in the order of work, and who does each step: krokai next"


def _print_agent_rules(printer):
    """K317: every `init` - whatever its flags, and on a matter that already exists - ends with the rules and the line
    that sends them into the session's own CLAUDE.md / AGENTS.md, the one surface a compaction does not erase
    (`agent_rules.py` names the vendor pages). A real agent made its matter with `--no-claude-md`; another worked from a
    folder whose harness never loaded the matter's block - both read this printout."""
    printer("")
    printer(AGENT_RULES.strip())
    printer("")
    printer(AGENT_COPY_LINE)


def _print_skills(root, printer):
    from .labels import write_skills
    for path, action in write_skills(root):
        printer("skill %s %s" % (action, path))


def _record_labelled(out_dir, done):
    """K388: the matter that holds the copies (found from their folder up, the way every command finds casefile.json)
    records each copy written under its «exhibits» as derived from its original. No matter there: nothing to record.
    A failure is named in one line - the labelled copies are written and proved already."""
    try:
        from .config import load
        from . import evidence
        cfg = load(os.path.abspath(out_dir), required=False)
        if cfg is not None:
            evidence.record_labelled(cfg, done)
    except (SystemExit, Exception) as exc:                            # noqa: BLE001
        print("   🟡 evidence: the labelled copies were not recorded (%s) - record each with `krokai evidence derive "
              "<copy> --from <original> --kind label --apply`" % type(exc).__name__)


def cmd_labels(a):
    """K330b: exhibit labels written as an appended revision that proves the original unchanged, and an
    audit of a labelled package - see `labels.py` for why a command and not a skill alone."""
    from . import labels
    sub = getattr(a, "labels_cmd", None)
    try:
        if sub == "skill":
            text = labels.skill_text()
            if not text:
                raise SystemExit("the skill file is missing from this install - reinstall krokai")
            print(text)
            return 0
        if sub == "audit":
            return labels.cmd_audit(a.paths)
        if sub == "add":
            if bool(a.map) == bool(a.pdf):
                raise labels.LabelError("give either PDF file(s) with --text, or --map <file> (one «file<TAB>label» "
                                        "row per file)")
            if a.map:
                jobs = labels.read_map(a.map)
            elif not a.text:
                raise labels.LabelError("--text is required with PDF files, e.g. --text \"Exhibit A-1\"")
            else:
                jobs = [(f, a.text) for f in a.pdf]
            return labels.cmd_add(jobs, a.out, a.where, a.first_page, a.over_existing_label,
                                  on_done=lambda done: _record_labelled(a.out, done))
    except labels.LabelError as exc:
        print("🔴 %s" % exc)
        return 2
    print("krokai labels add | audit | skill - `krokai labels <subcommand> --help`")
    return 0


# --------------------------------------------------------------------------------- check
def cmd_check(a):
    from .config import load
    from .run import (scan_matter, print_summary, write_report, print_not_examined, print_markers,
                     print_editions, CHECK_START)

    cfg = load(a.dir)
    from . import checkrecord, decision
    # K226b: the profile that decides the exit code - `--filing`, else casefile.json «decision_profile» (compat). A
    # profile krokai does not know stops the run: a silent compat would gate less than the matter asked for.
    profile, why = decision.profile_of(cfg, getattr(a, "filing", False))
    if why:
        print("🔴 %s" % why)
        checkrecord.write(cfg.root, only=a.only, tiers=a.tiers, stopped=why)
        return 2
    print(CHECK_START)                          # K346 / K351: where the decision and the advice stand - line 1
    # 🔴 K388 + K333: the inputs as the check STARTS - a file changed while it runs differs from this snapshot at `close`
    inputs = checkrecord.inputs_of(cfg)
    from . import vanished
    before = vanished.previous(cfg.root)        # K405c: the last run's result.json, read before this run's record
    for kind, p in cfg.missing_paths():
        print("🔴 configured %s folder does not exist: %s" % (kind, p))
    from .precedent import print_saved_outside
    from .readers import engine_messages
    from .run import HeldOutput, decision_block, pdf_library_record, DETAILS_HEAD
    # 🔴 K351: everything the run prints while it reads is HELD and printed after the decision, as the details (the
    # reading and progress lines also go out at once); a PDF library's own log goes to a file, never to the console.
    # Measured on a real petition (a field study, 2026-12): tens of thousands of characters, the decision in the last
    # lines - the part of a long output an agent's harness never shows when `check` exits nonzero (run.CHECK_START).
    held = HeldOutput(sys.stdout)
    with held.hold(), engine_messages() as eng:
        print_saved_outside(cfg)                # K232: decisions an older fetch-precedent left outside «sources»
        res = scan_matter(cfg, only=a.only, tiers=a.tiers, quiet=a.quiet)
        if res is not None:
            res["pdf_library"] = pdf_library_record(eng.summary(), cfg.root)          # K351: counted, kept for a file
            # K023: what was NOT examined, before the verdicts - informational, never in the exit code.
            print_not_examined(res)
            # K027: gap / conflict markers and the ones that vanished - never in this exit code either.
            print_markers(res)
            from .placeholders import print_block as print_placeholders
            print_placeholders(res.get("placeholders"))  # K052: unfilled template placeholders - never in this exit code
            print_editions(res)                         # K028
            from .eoir import print_block
            print_block(res.get("decisions"))           # K043b: I&N citations vs EOIR's lists - never in the exit code
            from .courtlistener import check_pass
            check_pass(a, cfg, res)                     # K043c: federal reporter citations - opt-in network; never in it
            from .currency import check_pass as currency_pass
            currency_pass(a, cfg, res)                  # K193b: eCFR's changes after your copy - opt-in network
            from .aao import check_pass as aao_pass
            aao_pass(a, cfg, res)                       # K042b: AAO non-precedent decisions - opt-in network
            from .pmhistory import check_pass as pmh_pass
            pmh_pass(a, cfg, res)                       # K044b: the Policy Manual history - opt-in network
            print_summary(res, cfg["language"])
    if res is None:
        rest = held.text(unseen=True)           # K351: what the reading printed and did not show at once
        if rest.strip():
            print(rest)
        from .run import empty_tail
        for ln in empty_tail(cfg):              # K398: the law to fetch, the exhibits, then the decision - last
            print(ln)
        # K225: a run that stopped is recorded too - `close` must not read an older run's verdicts as today's.
        checkrecord.write(cfg.root, only=a.only, tiers=a.tiers,
                          stopped="the corpus is EMPTY - no source to compare a quotation with")
        return 2
    # K226b: ONE decision of what blocks (krokai/decision.py) - the exit code below, REPORT.md's head, result.json and
    # the record `close` reads; the other profile's line is printed too, so the filing decision reaches every run.
    # 🔴 K332 (Codex F13, re-measured by K331): `--strict-address` exited 5 AFTER the report and the record were written
    # with filing 0, and `close --filing` read that record - ALL CLEAR over a failed check the user had asked for. Its
    # count is taken here, before either is written, and goes into the decision beside the profiles (not into them).
    sa = None
    if getattr(a, "strict_address", False):
        from .run import _tier_of
        sa = {"asked": True, "missing": sum(1 for r in res["rows"] if _tier_of(r) in ("A", "B") and (
            r.get("address") or {}).get("status") in ("NO_NEARBY_CITATION", "ADDRESS_NOT_IN_CORPUS"))}
    res["decision"] = dec = decision.both(res, profile, strict_address=sa)
    # K226b: to the second - two checks in one minute wrote one folder, the second over the first
    out = a.out or os.path.join(cfg.root, "reports",
                                "check-" + __import__("time").strftime("%Y-%m-%d-%H%M%S"))
    # 🔴 K405c: what the last check counted red and this one no longer quotes while its words still stand - seen,
    # never in the exit code (`krokai/vanished.py`); before the decision block, which names each
    res["decision_register"] = {"seen": vanished.seen(
        before, res, this_check=vanished.rel_of(out, cfg.root),
        partial=bool(a.only) or not set("ABCD") <= set((a.tiers or "ABCD").upper()))}
    # 🔴 K405c2 (design K405b D9, D11): the settings that decide what `check` compares, named when one moved since the
    # last check and from krokai's default; the category's homes side by side - seen, never in the exit code
    from . import seen
    from .request_list import category_homes
    res["decision_register"]["seen"]["settings"] = seen.settings(before, cfg)
    try:
        res["decision_register"]["seen"]["category"] = category_homes(cfg)
    except Exception as exc:                                          # noqa: BLE001 - a view never costs the check
        res["decision_register"]["seen"]["category"] = {"problem": "%s: %s" % (type(exc).__name__, exc)}
    # 🔴 K405d (design K405b D8, D13): what a person TOLD krokai - the criteria stated beside what the sections argue;
    # never in the decision or the exit code (D7)
    try:
        from .criteria import decisions_told
        told = decisions_told(cfg)
    except Exception as exc:                                          # noqa: BLE001 - a view never costs the check
        told = {"problem": "%s: %s" % (type(exc).__name__, exc)}
    if told is not None:
        res["decision_register"]["told"] = {"criteria": told}
    # 🔴 K405f (design K405b D15): under the filing profile the signer's page stands beside REPORT.md - its path in the
    # first block (written after the judge pass below, so a doubted read counts there too; `krokai/signer.py`)
    from . import signer as signer_mod
    if profile == "filing":
        res["signer_page"] = vanished.rel_of(os.path.join(out, signer_mod.FILE), cfg.root)
    # 🔴 K351: the decision, what to do about each count and the advisory index FIRST - inside the first ~2 000
    # characters, the one part of a long output every harness shows - then the details, then the same block LAST, where
    # an agent reading the output through `tail` meets it (K346: the field study's agent read it through `tail`). The
    # words come from `decision.DO` and from the advisory lines `print_summary` kept - result.json and REPORT.md print
    # the same.
    for ln in decision_block(dec, res, "below"):
        print(ln)
    details = held.text()
    if details.strip():
        print("\n" + DETAILS_HEAD)
        print(details)
    for ln in decision_block(dec, res, "above"):
        print(ln)
    path = write_report(res, cfg, out, cfg["language"])
    print("\nreport -> %s" % path)
    if res.get("reading"):                      # K047: the reading list, beside REPORT.md
        from .reading import summary
        print("reading list -> %s\n   %s" % (res["reading"]["file"], summary(res["reading"])))
    _judge_pass(a, cfg, res, out)               # K061b: opt-in, order only - never reaches the exit code below
    # K405f (D15): the decision register as this check read it - its bytes, lines and sha256 go into the record, so
    # `close` names the statements appended after it; then the signer's page (never the exit code; under compat an old
    # page in `out` goes)
    try:
        res["register_seen"] = signer_mod.seen_of(cfg.root)
    except Exception as exc:                                          # noqa: BLE001 - a view never costs the check
        res["register_seen"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    # 🔴 K394e3 (design K394e2 D17): the exhibit index's state for the signer's page, as `close --filing`'s step [17]
    # computes it - the one disagreement that gates `close --filing` never reached the page made for the signer. After
    # the last decision block and outside the run's capture: a PDF library's log stays off the console (dropped, not
    # counted - result.json's «pdf_library» was written before); no exit code, result.json key or REPORT.md line reads it
    if profile == "filing":
        from .exhibit_index import WORDS as _XW, signer_lines
        try:
            with engine_messages():
                res["exhibit_index_lines"] = signer_lines(cfg)
        except Exception as exc:                                      # noqa: BLE001 - a view never costs the check
            res["exhibit_index_lines"] = [_XW["g_error"] % type(exc).__name__]
    try:
        signer_mod.write(res, cfg.root, out, inputs, res.get("reading_judged"))
    except Exception as exc:                                          # noqa: BLE001 - a page never costs the check
        print("⚠️ the signer's page could not be written (%s: %s)" % (type(exc).__name__, exc))
    _keep_markers(cfg, res)
    problem = checkrecord.write(cfg.root, res, only=a.only, tiers=a.tiers, report=path,       # K225: for `close`
                                inputs=inputs)                                              # K388
    if problem:
        print("⚠️ the record of this check could not be written (%s): `krokai close` will ask for a check." % problem)
    print("took %.0f s" % res["seconds"])
    # 🔴 `--strict` fails on EITHER, and with distinct codes so a hook can tell them apart:
    # 1 = read these, 4 = you cannot check these until you download something. The exit code used
    # to ignore the second entirely, so a quotation citing a source you do not have exited 0 - and
    # the exit code is what a hook and a CI job read. A number a person can see and a machine
    # cannot is half a signal.
    # 🔴 K109: 3 = a document in tiers A+B whose text could not be read - nothing in it was checked. Not K023's
    # «never in the exit code»: that rule covers what a drafter CHOSE (a short quoted term, a paraphrase), where a gate
    # would reward deleting citations; no drafting choice makes a filed document unreadable, and nothing is gained by
    # gaming it. check-exhibits has gated an unread petition since R77 F-E (exit 1, no escape flag), and linters draw
    # the same line: ShellCheck exits 2 when «some files could not be processed», ruff reports an unreadable file as
    # error E902. A file in a format `check` does not read is named, never gated (scan_matter says why).
    # 🔴 K226b: the codes come from ONE decision (krokai/decision.py) - `compat` gives exactly the codes above under
    # `--strict`; `filing` (`--filing` or the casefile) gates by itself, with the same codes over its own facts.
    if a.strict or profile == "filing":
        code = dec[profile]["code"]
        if code:
            return code
    # 🔴 R77 (#340, orglm53/lunapro): the address layer's own doctrine - "NO_NEARBY_CITATION on
    # something you file means do not award a green" - was prose without a mechanism: nothing a
    # script reads ever reflected it. Opt-in, because a matter mid-drafting legitimately has
    # unaddressed quotations and a default-on gate would teach people to pass it by reflex.
    if sa and sa["missing"]:
        print("--strict-address: %d filed-tier quotation(s) have no checkable address" % sa["missing"])
        return 5
    return 0


def _judge_pass(a, cfg, res, out):
    """K061b: `check --judge <channel>` - one outside model reads each clean filed quotation against its passage and
    the doubted ones go first in part 2 of READING-LIST.md (krokai/judge.py says why it is the order and nothing
    else). The plain list is already on disk when this runs, so whatever fails here - no key, no model, a dead
    endpoint, an off-format answer, an exception - leaves it as `check` wrote it; this function returns nothing the
    exit code could read."""
    if not getattr(a, "judge", None):
        return
    try:
        from . import judge as J
        from . import reading as R
        from .consult import load_registry
        from .run import SENTINEL
        entries = res.get("reading_entries")
        if entries is None:
            print("judge: not run - no reading list was built in this run")
            return
        ch, why = J.preflight(load_registry(None, start=cfg.root), a.judge)
        if not ch:
            print("judge: not run - %s. The reading list keeps its plain order." % why)
            return
        if not J.candidates(entries):
            print("judge: nothing to read - no clean quotation of the filed documents with a source passage")
            return
        surnames = tuple(cfg.surnames or ())
        if not surnames:
            print("judge: note - no surnames configured, so the gate looked for none; add them to `surnames` "
                  "in casefile.json")
        info = J.ask(entries, a.judge, ch, surnames=surnames, lang=cfg["language"], printer=print)
        print(J.summary(info))
        if info["doubted"]:
            R.write(J.reorder(entries, info["doubted"]), out, cfg["language"], SENTINEL, judge=info,
                    unread=[u for u in res.get("unread") or [] if u["tier"] == "A"],       # K109: kept on rewrite
                    reads=res.get("reading_reads"))                 # K405e: a doubted read entry is listed again
            rr = res.get("reading_reads") or {}                     # K405f: the signer's page counts them
            res["reading_judged"] = {"channel": a.judge, "doubted": len(info["doubted"]),
                                     "relisted": sum(1 for e in entries if id(e) in info["doubted"]
                                                     and not e["flagged"] and e.get("key") in rr)}
    except (SystemExit, Exception) as exc:                          # noqa: BLE001 - E-1011: SystemExit too
        from .redact import scrub
        print("judge: not run - %s: %s. The reading list keeps its plain order."
              % (type(exc).__name__, scrub(str(exc))[:200]))


# --------------------------------------------------------------------------------- quote
def cmd_quote(a):
    """One quotation, one answer. The command you run before pasting something into a document."""
    from .config import load
    from .run import corpus_for
    from .verify import check, neighbours
    from .verdicts import label, meaning

    cfg = load(a.dir)
    text = a.text
    if a.file:
        text = _read_user_file(a.file)
        if text is None:
            return 2
    if not text:
        print("give a quotation as an argument, or --file")
        return 2
    # R76: this door used to build the corpus bare - no sentinel, no superseded set - so it
    # verified sidecars and superseded law green while `krokai check` flagged them (see
    # run.corpus_for, which is now the only constructor the CLI may use).
    corpus = corpus_for(cfg, quiet=a.quiet)
    if not corpus.paths:
        # 🔴 K089b: no verdict on an empty corpus - measured before K089b, a matter whose only sources were PDFs this
        # install cannot read got «NOT FOUND - the shape a fabrication makes» from 0 files, while `check` stopped. The
        # same block, the same exit code (2: nothing could be searched - grep's and ripgrep's «an error occurred»).
        from .run import empty_lines
        for line in empty_lines(corpus, cfg):
            print(line)
        return 2
    verdict, where, detail = check(text, corpus)
    lang = cfg["language"]
    print("\n%s" % label(verdict, lang).upper())
    print("  %s" % meaning(verdict, lang))
    if where:
        print("  found in: %s" % os.path.relpath(where, cfg.root))
        # K018: the PDF page the words stand on - the file's own page index; K018b: and the page
        # the source PRINTS (a reprint's own numbers, a GPO text's page markers), or why not
        from .verify import page_of, zone_of
        pg = page_of(text, where, corpus)
        if pg:
            print("  %s" % pg["label"])
        # K018c: the zone of a decision - the headnote, the opinion, a separate opinion - or why unknown
        zn = zone_of(text, where, corpus)
        if zn:
            print("  %s" % zn["label"])
            if zn["advisory"]:
                print("  🟡 %s." % zn["advisory"])
    if detail:
        print("  %s" % detail)
    # K024: a match in an OCR text layer is what an OCR engine read, not what the page says.
    from .readers import ocr_label
    from .verdicts import CLEAN
    olab = ocr_label(corpus.ocr_layer(where)) if where else None
    if olab:
        print("  🟡 %s." % olab)
        if verdict not in CLEAN:
            print("     The difference may be the OCR's misread, not yours - compare with the page "
                  "image before changing the quotation.")
    # K025: the same question asked of every other copy of that document (advisory).
    from .verify import copies_check
    from .run import copy_line
    for c in copies_check(text, verdict, where, corpus):
        c = dict(c, file=os.path.relpath(c["path"], cfg.root),
                 reading_from=os.path.relpath(c["reading_from"], cfg.root) if c["reading_from"] else "")
        if c["state"] == "disagree":
            print("  🟡 COPIES DISAGREE: %s.\n     One of the copies is an OCR misread - compare both "
                  "with the page image before relying on the quotation." % copy_line(c, os.path.relpath(
                      where, cfg.root)))
        elif c["state"] == "agree":
            print("  ✅ second copy: %s." % copy_line(c, ""))
        else:
            print("  · another copy: %s." % copy_line(c, ""))
    # K091b: words the corpus does not grade clean, asked of the files it LEFT OUT as our own writing - the verdict
    # above stands (such a file is not a source); the file and the reason are named instead of a silent «not found».
    if verdict not in CLEAN:
        import textwrap
        from .run import LEFT_OUT_DO, _rel_to
        from .verify import left_out
        hits = left_out(text, corpus, [root for _t, _l, root in cfg.draft_tiers])
        for p, why in hits:
            print("  🟡 ON DISK, but LEFT OUT of the corpus: these words stand in %s (%s)."
                  % (_rel_to(p, cfg.root), why or "left out as our own writing"))
        if hits:
            print(textwrap.fill(LEFT_OUT_DO, width=96, initial_indent="     ", subsequent_indent="     "))
        # 🔴 K089b: sources on disk this install could not read - the verdict above was given without them. Named HERE,
        # under the verdict, because the corpus lines above it are not where a verdict is read (measured: a true sentence
        # of an unread PDF read «the shape a fabrication makes» and nothing after it said why).
        nr = corpus.not_read() if hasattr(corpus, "not_read") else []
        if nr:
            print("  🟡 NOT READ by this install: %d source file(s) on disk whose text this install could not read - these "
                  "words may stand in one of them%s:" % (len(nr), ", so this NOT FOUND is not yet the shape a fabrication "
                                                         "makes" if verdict == "NOT_FOUND" else ""))
            for d in nr[:5]:
                print("     %s %s" % (_rel_to(d["path"], cfg.root), d["why"]))
                print("       %s" % d["do"])
            if len(nr) > 5:
                print("     ... and %d more (`krokai check` lists them all in REPORT.md)" % (len(nr) - 5))

    # 🔴 Shown for a quotation that PASSED, which is the whole reason it is here. A flagged quotation
    # already sends you to the source; a verified one is the one nobody opens again. The two
    # sentences around it are where a dropped proviso lives, and no string comparison can see one.
    for path, before, after in neighbours(text, corpus):
        if not (before or after):
            continue
        print("\n  in %s, the source reads:" % os.path.relpath(path, cfg.root))
        if before:
            print("    before  …%s" % before[-220:])
        if after:
            print("    after   %s…" % after[:220])
        print("    🔴 Read these two. A condition sitting immediately after a quotation is a "
              "condition\n       you have dropped, and the checker above cannot see it.")

    if verdict == "NOT_FOUND":
        # 🔴 DERIVED from SIX_CAUSES, never retyped (R78 panel, two channels independently):
        # this block was a hand-written FOUR-item ladder for a whole release after the code
        # shipped six - the assistant snippet was synced and the tool's own mouth was not.
        # The one command documented as a new user's first is the worst place for a stale copy.
        import textwrap
        from .verdicts import SIX_CAUSES
        from .readers import ocr_pages_cell
        print("\n🔴 NOT FOUND is not the same as INVENTED. Rule these out in order - only what"
              "\n   survives all of them is a defect in the quotation:")
        for i, cause in enumerate(SIX_CAUSES, 1):
            print(textwrap.fill(cause, width=96, initial_indent="     %d. " % i,
                                subsequent_indent="        "))

        # 🔴 R79-F3 (G-E): the FIRST cause is "the source was never downloaded" - and the
        # toolkit has the information to name the exact command. Only fire when a citation is
        # actually next to the quotation AND its address kind has a stable URL (usc, fr,
        # publaw, cfr, an I&N decision EOIR lists, a Policy Manual chapter since K041). Kinds without
        # one (a policy memorandum, FAM) are skipped here so the block does not become noise; those
        # still print through the caveat when `library --suggest-fetches` runs. Silence is correct
        # when nothing new can be added.
        from .citations import load_packs
        from .suggest import suggest_for_key
        try:
            packs = load_packs(cfg["citation_packs"])
            cite_keys = packs.keys(packs.find(text))
        except Exception:                                                # noqa: BLE001
            cite_keys = set()
        # K024: cause 3 is live when a cited source's text is an OCR layer - say which file.
        try:
            from .address import KeyMap
            km = KeyMap(corpus, packs)
            ocr_hit = sorted({p for k in cite_keys for p in (km.resolve(k) or ())
                              if corpus.ocr_layer(p)})
        except Exception:                                                # noqa: BLE001
            ocr_hit = []
        for p in ocr_hit:
            print("\n     🟡 Cause 3 is live here: %s is an OCR text layer (%s) - one misread digit "
                  "or name\n        makes a correct quotation unfindable. Compare with the page "
                  "image before rewriting the quotation."
                  % (os.path.relpath(p, cfg.root), ocr_pages_cell(corpus.ocr_layer(p))))
        # K096: cause 3 may be live anywhere in the corpus - a picture's words were never in the text.
        pics = corpus.picture_files() if hasattr(corpus, "picture_files") else []
        if pics:
            print("\n     🟡 Cause 3 may be live: %d indexed file(s) have PICTURE PAGES - words in a "
                  "picture or drawn\n        as shapes, not in the text (`krokai library` lists the "
                  "pages). If the quotation comes from\n        a scan, a photo or a screenshot of a "
                  "document, OCR that page and check again." % len(pics))
        printed = 0
        for key in sorted(cite_keys):
            s = suggest_for_key(key)
            if not s or not s.command:
                continue
            if printed == 0:
                print("\n     💡 If cause 1 fits, the ready-to-run command is:")
            print("        %s" % s.command)
            if s.caveat == "requires_date":
                print("        (replace {DATE} first — see SITE-ACCESS.md)")
            elif s.caveat == "intake":                  # K043b: EOIR's PDF of an I&N decision, and how to file it
                print("        (%s)" % s.note)
            printed += 1
            if printed >= 3:                              # a busy quotation stops printing walls
                break
    return 0 if verdict == "VERIFIED" else 1


# ---------------------------------------------------------------------------------- bank
def cmd_bank(a):
    from .config import load
    from .bank import read_bank, queue_open_items, in_bank
    from .bank_add import revision_ledger

    cfg = load(a.dir)
    bank_path = cfg.abs(cfg["bank"])
    bank = read_bank(bank_path)
    entries = bank.count("\n### ")
    print("quote bank: %s" % bank_path)
    print("  %d entr%s, %d bytes" % (entries, "y" if entries == 1 else "ies", len(bank.encode())))
    ledger, _body = revision_ledger(bank)
    if ledger is not None and ledger != entries:
        # The one state worth a line here: the header's count and the body disagree, which for an
        # append-only file is either a silent deletion or hand entries - `krokai close` explains.
        print("  🔴 the revision line says %d - the body disagrees; run `krokai close`" % ledger)
    todo = bank.count("TO DO")
    if todo:
        print("  🔴 %d entr%s still say TO DO - most often the 'what this does NOT prove' field, "
              "which is the one that catches a dropped proviso" % (todo, "y" if todo == 1 else "ies"))
    op, done, items = queue_open_items(cfg.abs(cfg["queue"]))
    print("queue: %d open, %d closed" % (op, done))
    for it in items[:20]:
        print("   • %s" % it)
    if a.text:
        print("\nin bank: %s" % ("yes" if in_bank(a.text, bank) else "NO"))
    return 0


def cmd_bank_add(a):
    from .bank_add import run_add
    return run_add(a)


def cmd_facts_add(a):
    from .facts import run_add
    if not getattr(a, "slot", None):
        if getattr(a, "set", None) or getattr(a, "for_", None) or getattr(a, "category", None):
            print("🔴 --set, --for and --category go with --slot <criterion>/<slot> (`krokai agents --petition "
                  "<category> --criterion <id>` prints each slot's command)")
            return 2
        return run_add(a)
    # K377: the slot's attributes are the category's data - the command layer loads it (`slots` never imports
    # `petitions`, K194), from --category or the petition workspace (`petition init`)
    from . import petitions
    from .config import load
    from .questionnaire import _workspace_category
    cid = a.category or _workspace_category(load(a.dir))
    if not cid:
        print("🔴 --slot needs the matter's category: `krokai petition init <category>` starts the petition workspace, "
              "or name it with --category <id> (`krokai library --category` lists them)")
        return 2
    try:
        cat = petitions.load(cid)
    except ValueError as exc:
        print("🔴 %s" % exc)
        return 2
    return run_add(a, cat=cat)


def cmd_facts_import(a):
    from .facts_import import run_import
    return run_import(a)


def cmd_capture(a):
    """K375: `krokai capture URL ...` - a third-party web page kept as served under an exhibits folder, with one
    evidence-manifest line (origin capture): the address, redirects, status, time, sha256, title, the page's own dates."""
    from .config import load
    from . import capture, filingcopy
    cfg = load(getattr(a, "dir", None))
    # K383: each kept HTML page gets its filing copy - the web address and the time read on every page (the AAO gave
    # a printout no weight when the address stood «on a separate letter, but not on the printout»)
    if getattr(a, "filing_copy", None):
        if a.urls:
            print("🔴 --filing-copy makes the copy of a page captured before - give it no address")
            return 2
        return filingcopy.make_for_path(cfg, a.filing_copy)
    if not a.urls:
        print("🔴 give the page's address (http:// or https://), or --filing-copy <a page captured before>")
        return 2
    on_kept = None if getattr(a, "no_filing_copy", False) else (lambda ev: filingcopy.on_capture(cfg, ev))
    return capture.capture(cfg, a.urls, to=a.to, timeout=a.timeout, keep_short=getattr(a, "keep_short", False),
                           on_kept=on_kept)


def cmd_notice(a):
    """K310g: `krokai notice <file>` - a received USCIS notice read as it prints its response date, its own date, how
    it was served, the forms and the authorities it names, each with its page; writes nothing (D9 exit codes).
    K310h: `notice add <file>` takes it into the matter, `notice declare N1` records its slices, `notice N1` reads the
    declared state, `notice` alone lists the notices (`notice_register.py`)."""
    from .config import load
    from . import notice, notice_register as NR
    cfg = load(getattr(a, "dir", None))
    words = list(getattr(a, "words", None) or [])
    as_json = getattr(a, "json", False)
    if words and words[0] in ("add", "declare"):
        if len(words) != 2:
            print("🔴 krokai notice %s takes one %s" % (words[0], "file" if words[0] == "add" else "notice id (N1)"))
            return 2
        if words[0] == "add":
            return NR.add(cfg, words[1], kind=a.kind, origin=a.origin, received=a.received, by=a.by,
                          forms=a.form or (), follows=a.follows, copy_of=a.copy_of, apply=a.apply)
        return NR.declare(cfg, words[1], what=a.what, a_from=getattr(a, "from_"), a_to=a.to, by=a.by,
                          file_arg=a.file, withdraw=a.withdraw, why=a.why, read_on_image=a.read_on_image,
                          apply=a.apply)
    if len(words) > 1:
        print("🔴 krokai notice takes one file or one notice id (N1) - `krokai notice add <file>` takes a notice in")
        return 2
    if not words:
        return NR.listing(cfg, as_json=as_json)
    if NR.ID_RE.fullmatch(words[0]) and NR._resolve(cfg, words[0]) is None:
        return NR.status(cfg, words[0], as_json=as_json)
    return notice.run(cfg, words[0], as_json=as_json)


def cmd_letters(a):
    """K380c: `krokai letters` - the support-letters register; `add`, `exclude`, `include` write its lines."""
    from .config import load
    from . import letter_register as LR
    cfg = load(getattr(a, "dir", None))
    sub = getattr(a, "letters_cmd", None)
    hist = bool(getattr(a, "history", False))
    if hist and sub in ("add", "exclude", "include", "tie", "link"):
        print("🔴 --history goes with `krokai letters` (the whole register) or `krokai letters <id>` (one entry) - "
              "never with a command that writes.")
        return 2
    if sub == "add":
        return LR.add(cfg, a)
    if sub in ("exclude", "include"):
        return LR.exclude(cfg, a.exhibit, getattr(a, "why", None), a.by, a.apply, include=sub == "include")
    if sub == "tie":
        return LR.tie(cfg, a)
    if sub == "link":
        return LR.link(cfg, a)
    from .run import draft_docs
    from .questionnaire import letter_writers           # K380f: the client's leads - read here, a layer above LR
    if sub == "show":
        return LR.show(cfg, draft_docs(cfg), a.exhibit, with_history=hist, client=letter_writers(cfg))
    if hist:
        return LR.history(cfg)
    return LR.listing(cfg, draft_docs(cfg), client=letter_writers(cfg))


def cmd_decide(a):
    """K405d (design K405b D16): `krokai decide` - the decision register (.krokai/decisions.jsonl): what a person told
    krokai; `criteria` and `--withdraw` write its lines (dry run unless --apply), `--history` lists every line."""
    from .config import load
    from . import decision_register as DR
    from .criteria import workspace_view
    cfg = load(getattr(a, "dir", None))
    sub = getattr(a, "decide_cmd", None)
    hist, wd = bool(getattr(a, "history", False)), getattr(a, "withdraw", None)
    if (sub and (hist or wd is not None)) or (hist and wd is not None) or (getattr(a, "event", None) and not hist):
        print("🔴 one at a time: `krokai decide criteria ...`, `krokai decide read ...`, `krokai decide --withdraw "
              "<line> ...` or `krokai decide --history [--event criteria|read|withdraw]`")
        return 2
    if sub == "read":                           # K405e (D4, D16): the last check's part 2 - no workspace needed
        return DR.decide_read(cfg.root, a)
    view = workspace_view(cfg)
    if sub == "criteria":
        return DR.decide_criteria(cfg.root, view, a)
    if wd is not None:
        return DR.withdraw(cfg.root, view, a)
    if hist:
        return DR.history(cfg.root, view, event=getattr(a, "event", None))
    return DR.listing(cfg.root, view)


def _letters_id_form(argv):
    """K380d2 (design K380b D2, D9): `krokai letters A-2 [--history]` is the one-entry view - argparse reads the token
    after `letters` as a subcommand and refuses an exhibit id there, so the id form becomes `letters show A-2`. Only the
    first word after `letters` and its own options (--dir takes a value) is looked at; a word that is no exhibit id is
    left for argparse to refuse with its list of subcommands."""
    if not argv or argv[0] != "letters":
        return argv
    i = 1
    while i < len(argv) and argv[i].startswith("-"):
        i += 2 if argv[i] == "--dir" else 1
    if i < len(argv):
        from .exhibit_check import id_of
        if id_of(argv[i]):
            return argv[:i] + ["show"] + argv[i:]
    return argv


def cmd_evidence(a):
    """K374: `krokai evidence` - the intake record against the disk; `add`, `derive`, `delete` write its lines."""
    from .config import load
    from . import evidence
    cfg = load(getattr(a, "dir", None))
    sub = getattr(a, "evidence_cmd", None)
    if sub == "add":
        return evidence.add(cfg, a.paths, origin=a.origin, received=a.received, source=a.source, apply=a.apply,
                            exhibit=getattr(a, "exhibit", None), language=getattr(a, "language", None))
    if sub == "derive":
        return evidence.derive(cfg, a.path, a.original, a.kind, language=a.language, certificate=a.certificate,
                               apply=a.apply, certificate_pages=a.certificate_pages, re_record=a.re_record,
                               scope=a.scope, omitted=a.omitted, method=a.method)
    if sub == "delete":
        return evidence.delete(cfg, a.path, a.why, apply=a.apply)
    if sub == "text":                                       # K392: the three lists and the text copies
        from . import twins
        return twins.run(cfg, build_copies=a.build, as_json=getattr(a, "json", False))
    return evidence.status(cfg, as_json=getattr(a, "json", False))


def cmd_questionnaire(a):
    """K390: `krokai questionnaire make | check` - the client questionnaire (krokai/questionnaire.py)."""
    from .config import load
    from . import questionnaire as Q
    cfg = load(getattr(a, "dir", None))
    if getattr(a, "questionnaire_cmd", None) == "make":
        return Q.make(cfg, category=a.category, path=a.file, update=a.update)
    return Q.check(cfg, path=getattr(a, "file", None), category=getattr(a, "category", None),
                   as_json=getattr(a, "json", False))


def cmd_requests(a):
    """K390b2: `krokai requests [make | check]` - the document request list (krokai/request_list.py)."""
    from .config import load
    from . import request_list as R
    cfg = load(getattr(a, "dir", None))
    if getattr(a, "requests_cmd", None) == "make":
        return R.make(cfg, category=a.category, path=a.file, update=a.update)
    return R.check(cfg, path=getattr(a, "file", None), category=getattr(a, "category", None),
                   as_json=getattr(a, "json", False))


def cmd_card(a):
    """K391c: `krokai card` - the client data card (krokai/card.py)."""
    from .config import load
    from . import card as C
    strays = [k[6:] for k, v in sorted(vars(a).items()) if k.startswith("stray_") and v is not None]
    if strays:
        print("🔴 --%s: krokai takes no value here - slice a document (`krokai facts add ... --card <field> "
              "--card-from <words>`) or leave the client's answer as written." % strays[0])
        return 2
    if getattr(a, "fields", False):
        from .cardfields import listing
        print("\n".join(listing()))
        return 0
    cfg = load(getattr(a, "dir", None))
    forms = getattr(a, "forms", None)
    return C.run(cfg, as_json=getattr(a, "json", False), field=getattr(a, "field", None),
                 forms=cfg.abs(forms) if forms else None, person=getattr(a, "person", None))


def cmd_facts(a):
    """`krokai facts` with no subcommand: the bank's entries, one line each (id, exhibit, page, layer)."""
    from .config import load
    from .facts import read_bank
    cfg = load(a.dir)
    path = cfg.abs(cfg["fact_bank"])
    bank = read_bank(path)
    if bank is None:
        print("no fact bank yet (%s) - `krokai facts add --exhibit <id> --from \"…\" --to \"…\"` writes the first "
              "entry." % os.path.relpath(path, cfg.root))
        return 0
    print("fact bank: %s - %d entries" % (os.path.relpath(path, cfg.root), len(bank)))
    for i, e in sorted(bank.items()):
        print("  %s  %-8s %-24s %s" % (i, e.get("exhibit", "?"), e.get("page", "-")[:24],
                                      "OCR layer" if (e.get("text layer") or "").lower().startswith("ocr") else ""))
    return 0


def cmd_bank_dismiss(a):
    from .bank_add import run_dismiss
    return run_dismiss(a)


# ---------------------------------------------------------------------------------- dates (K264)
def cmd_dates(a):
    """`krokai dates [draft ...]`: every date the matter holds about its law, offline (krokai/dates.py says where each
    one is read)."""
    from .config import load
    from .dates import render
    return render(load(a.dir), drafts=a.drafts, show_all=a.show_all)


def cmd_research(a):
    from .config import load
    from .dates import research
    return research(load(a.dir), words=(a.find or "").split())


def cmd_petition(a):
    print("krokai petition - a letter kept as section files, assembled byte for byte (K266b), each section declaring "
          "the criteria it argues (K266c):\n"
          "  krokai petition init <category>                  a new workspace, every criterion a candidate\n"
          "  krokai petition split <letter> --at <line> ...   cut an existing letter into sections + the manifest\n"
          "  krokai petition choose <criterion> --evidence <ids> [--section <file>]   declare a section argues it\n"
          "  krokai petition confirm <section> [--from <section> ...]   its summary says what it argues now\n"
          "  krokai petition status [<criterion>]             what is argued, where, on what, and what is missing\n"
          "  krokai petition map [--category <id>] [--json]   every criterion and prong: what the matter holds for each\n"
          "  krokai petition index [--apply]                a draft exhibit index from the blocks, where none exists\n"
          "  krokai petition assemble                       join the sections into the letter, after its gates\n"
          "`krokai petition <command> -h` for each.")
    return 0


def cmd_petition_init(a):
    from .config import load
    from .criteria import init
    return init(load(a.dir), a.category)


def cmd_petition_choose(a):
    from .config import load
    from .criteria import choose
    return choose(load(a.dir), a.criterion, a.evidence, section=a.section, rules=a.rule or (), routes=a.route or ())


def cmd_petition_confirm(a):
    from .config import load
    from .criteria import confirm
    return confirm(load(a.dir), a.section, frm=a.from_ or ())


def cmd_petition_status(a):
    from .config import load
    from .criteria import status
    return status(load(a.dir), a.criterion)


def cmd_petition_map(a):
    # K393: every criterion and prong of the category in one view - presence, never a verdict (krokai/criteria_map.py)
    from .config import load
    from .criteria_map import run
    return run(load(a.dir), category=a.category, as_json=a.json)


def cmd_petition_index(a):
    # K394f2 (design K394f): a DRAFT exhibit index from the sections' evidence blocks - only where no tier-A list
    # exists, never over a file, every description left to a person (krokai/index_draft.py)
    from .config import load
    from .index_draft import run
    return run(load(a.dir), apply=a.apply)


def cmd_petition_split(a):
    from .config import load
    from .workspace import split
    return split(load(a.dir), a.letter, a.at)


def cmd_petition_assemble(a):
    from .config import load
    from .workspace import assemble
    return assemble(load(a.dir))


def cmd_research_add(a):
    from .config import load
    from .dates import _entry_line, log_add
    cfg = load(a.dir)
    try:
        e = log_add(cfg.root, a.searched, a.where, a.found, saved=a.saved, topic=a.topic)
    except ValueError as exc:
        print("🔴 %s" % exc)
        return 2
    print("research log: recorded")
    print("  " + _entry_line(e))
    missing = [f["file"] for f in e["saved"] if not f["exists"]]
    if missing:
        print("  🔴 not on disk: %s - `krokai fetch` + `krokai intake` saves a law file with its own date" % ", ".join(
            missing))
    return 0


# ------------------------------------------------------------------------------- coverage
def cmd_coverage(a):
    """Bank ↔ draft coverage: mines, unapplied entries, paraphrases, missing pieces.

    The four findings each answer a question a string check cannot: whether the ground the
    drafter is standing on is ground the bank marks hostile (A), whether a rule the bank
    holds for us is missing from the argument (B), whether the drafter summarised a rule the
    bank has the exact wording of (C), and whether a bank entry itself is missing the fields
    that let it be cited responsibly (D). Runs its own controls first - a zero from a broken
    extractor is a statement about the extractor, not the world. A draft is read as `check` reads it
    (K109b): one that cannot be read is named and nothing is analysed (exit 3).
    """
    from .config import load
    from .bank import read_bank
    from .coverage import (parse_bank_entries, analyse, render_report, controls_pass)

    cfg = load(a.dir)

    # Controls before report. If the extractor is broken, an empty MINES section reads as
    # clean and is not. Exit 2 keeps this failure loud - a hook or CI over `coverage` sees
    # the same code any other bad-input situation would produce.
    if not controls_pass():
        print("🔴 coverage controls failed - the extractor is broken and any report from it")
        print("   would be unreliable. Nothing was analysed. Run `krokai selftest` for detail.")
        return 2

    bank_path = cfg.abs(cfg["bank"])
    entries = parse_bank_entries(read_bank(bank_path))
    if not entries:
        print("🔴 the bank is empty - coverage has nothing to compare against.")
        print("   Bank at least one entry first: `krokai bank add ...`")
        return 3

    # 🔴 K109b: each draft as its reader sees it (coverage.read_drafts) - it was opened as UTF-8 text, so a .docx was
    # ZIP noise with no citation in it. Every draft that is not a file or could not be read is named, and NOTHING is
    # analysed: the findings cover the drafts named as one set. Exit 3 - `check --strict` over a NOT READ filed draft.
    from .coverage import read_drafts
    drafts, problems = read_drafts(a.drafts, cfg.cache)
    for p, why in problems:
        print("🔴 not a file: %s" % p if why == "not a file" else "🔴 NOT READ %s - %s" % (p, why))
    if problems:
        print("   Nothing was analysed: coverage compares the bank with the drafts you name as one set, so a mine in a "
              "draft it could not read would be missed and every entry that draft applies would read UNAPPLIED. Fix "
              "each one (or leave it out of the command) and run again.")
        return 3
    if not drafts:
        print("give one or more draft files as arguments")
        return 2

    report = analyse(drafts, entries)

    if a.json:
        # A machine-readable form so an outer hook can decide - the same discipline `check`
        # already follows. The rendered text still prints, because a human running this
        # locally reads the terminal, not the JSON.
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        render_report(report, out=sys.stdout)

    # Exit codes: 0 clean, 1 unapplied or missing-pieces only (yellow), 5 mines or
    # paraphrases (red). Distinct codes because a hook must be able to gate on mines
    # without gating on the yellow shape - a fresh matter has unapplied entries by
    # construction.
    if a.strict and (report["mines"] or report["paraphrases"]):
        return 5
    if a.strict and (report["unapplied"] or report["unparsed"]):
        return 1
    return 0


# ------------------------------------------------------------------------------- appendix
def cmd_appendix(a):
    """Build the legal appendix ("Нормативная база") from banked entries.

    Every entry runs a FRESH `check()` against the current corpus at build time. Included
    entries land under their group heading (CFR / USC / INA / ...); everything else lands in
    an EXCLUDED section that names the fresh verdict. Silence is what turns a dropped
    proviso into a filing defect - the excluded section is what the drafter reads before
    filing.
    """
    from .config import load
    from .run import corpus_for
    from .citations import load_packs
    from .appendix import build_appendix

    cfg = load(a.dir)
    corpus = corpus_for(cfg, quiet=True)
    packs = load_packs(cfg["citation_packs"])

    # Default bank list: the matter's own bank. Explicit files win. Both paths accept a
    # list, so `krokai appendix a.md b.md` combines them - useful when a matter carries
    # side-specific files.
    banks = a.banks or [cfg.abs(cfg["bank"])]
    banks = [os.path.abspath(p) for p in banks]

    md, stats = build_appendix(banks, corpus, packs, cfg=cfg, side=a.side)
    if md is None:
        # `build_appendix` already printed the specific error.
        return 3

    if a.out:
        out_path = os.path.abspath(a.out)
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        io.open(out_path, "w", encoding="utf-8", newline="\n").write(md)
        print("appendix -> %s (%d chars, %d included, %d excluded)"
              % (out_path, len(md), stats["included"], stats["excluded"]))
    else:
        sys.stdout.write(md)
        print("")
        print("=== summary ===")
        print("included: %d · excluded: %d · side: %s"
              % (stats["included"], stats["excluded"], stats["side"]))
    if stats.get("not_at_source"):
        # K224: the words re-verified in the file each entry cites - name the count the excluded total hides
        print("🔴 not in the cited source: %d (excluded - see «Not in the cited source»)" % stats["not_at_source"])

    if a.json:
        print("")
        print(json.dumps(stats, ensure_ascii=False, indent=2))

    # 🔴 Exit codes: 0 clean (nothing excluded), 1 excluded entries present (yellow - the
    # appendix built, some entries did not qualify), 3 no bank at all. A hook needs to gate
    # differently on "some entries dropped" vs "no bank" - a fresh matter has neither by
    # construction and both would otherwise read as 0. K108: an entry whose words are not the
    # authority's own (a separate opinion, a headnote, a recital) is excluded, so it is a 1 too.
    if a.strict and stats["excluded"]:
        return 1
    return 0


# --------------------------------------------------------------------- fetch-precedent
def cmd_fetch_precedent(a):
    """Download a precedent AND prove it names the party, subject and court you asked for.

    An assistant asked to save `Matter of Smith` may save another Smith from the same
    reporter volume - measured, in a real matter (AOS R79 study §5). The URL, the anchor
    text, the file name and the byte hash all read "fine". Only READING THE DOWNLOADED TEXT
    catches it, and this command requires three tokens to appear in the head of the file
    before it agrees to keep the download.
    """
    from .config import load
    from .citations import load_packs
    from .precedent import fetch_precedent

    cfg = load(a.dir)
    packs = load_packs(cfg["citation_packs"])
    ok, dest, meta_or_reason = fetch_precedent(
        a.url, party=a.party, subject=a.subject, court=a.court,
        root=cfg.root, cfg=cfg, packs=packs, dest_dir=a.into,
        allow_unknown=a.allow_unknown_source, timeout=a.timeout)
    if ok:
        return 0
    # Distinct codes for the three failure stages: 2 = refuse/empty criterion,
    # 3 = download refused (host, HTTP), 4 = extraction failed, 5 = criteria not found.
    # A wrong-file precedent is a different alarm than a network refusal; a hook needs
    # both to be distinguishable.
    stage = (meta_or_reason or {}).get("stage")
    return {"refuse": 2, "fetch": 3, "read": 4, "verify": 5}.get(stage, 1)


def cmd_aao(a):
    """`krokai aao find ...` (krokai/aao_index.py): offline, from the shipped index."""
    from .aao_index import cli
    return cli(a)


def cmd_fetch_aao(a, printer=print, sleep=None):
    """K042b: download an AAO non-precedent decision by its uscis.gov file id - the URL built from the id, robots.txt
    first, paced - and keep it only when its own page 1 proves it (`aao.identity`): the non-precedent title, the id's
    date and the folder's category; K042e: or the older page (2005-2015) - «Administrative Appeals Office»,
    «PETITION:», the category, and a date stamp that prints no other month or day, kept with a 🟡 line where the
    stamp does not prove the date. Two file names (`aao.urls_of`), the second asked after a 404 at the first. A sibling
    of `fetch-precedent`, not a flag of it: that command's three required criteria guard the «another Smith» download
    and stay required."""
    import random
    import time as _time
    from . import aao
    from .citations import load_packs
    from .config import load
    from .precedent import fetch_precedent
    from .refresh import read_robots

    p = aao.parse_id(a.id)
    if not p:
        printer("🔴 «%s» is not an AAO file id (MMMDDYYYY_NN + a folder code + three digits, e.g. OCT282099_05B2203)"
                " - nothing asked" % a.id)
        return 2
    urls = aao.urls_of(p["id"])
    if not urls:
        printer("🔴 krokai does not know uscis.gov's folder for the code %s (known: %s) - nothing asked. uscis.gov's "
                "«AAO Non-Precedent Decisions» list (Decision Category, Year) links the PDF; then `krokai "
                "fetch-precedent <its URL> --party <the id> --subject <the category> --court \"Administrative Appeals "
                "Office\"`." % (p["code"], ", ".join(sorted(aao.FOLDERS))))
        return 2
    cfg = load(a.dir)
    rb = read_robots(aao.BASE, same_host=True)
    allowed = [u for u in urls if rb.allows(u)] if rb.reachable else []
    if not allowed:
        printer("🔴 %s - nothing downloaded" % (rb.note if not rb.reachable else "robots.txt disallows " + urls[0]))
        return 3
    # K042e: uscis.gov names most 2006-2012 files with a Title-case month, every other year in capitals, on a
    # case-sensitive path (K042d: 27 of 29). The likelier name first; a 404 / 410 there asks the other, paced again.
    meta, gone = None, []
    for n, url in enumerate(allowed):
        wait = max(rb.delay or 0.0, random.uniform(*aao.PACE))
        if n == 0:
            printer("robots.txt read; waiting %.0f s before the download (uscis.gov asks %s s between requests)"
                    % (wait, "%g" % rb.delay if rb.delay else "no delay"))
        else:
            printer("   not at that file name (HTTP %s) - uscis.gov names many 2006-2012 files with a Title-case month "
                    "and the rest in capitals; asking the other name in %.0f s" % (gone[-1], wait))
        (sleep or _time.sleep)(wait)
        out = {}
        ok, dest, meta = fetch_precedent(
            url, party=p["id"], subject=aao.FOLDERS[p["code"]][1], court="AAO non-precedent decision, %s"
            % aao.printed_date(p), root=cfg.root, cfg=cfg, packs=load_packs(cfg["citation_packs"]), dest_dir=a.into,
            timeout=a.timeout, printer=printer, outcome=out,
            identity=lambda text, path=None: aao.identity(text, p["id"], path=path))
        if ok:
            return 0
        if (meta or {}).get("stage") == "fetch" and out.get("kind") == "http" and out.get("status") in (404, 410):
            gone.append(out.get("status"))
            continue
        break
    if len(gone) == len(allowed):
        printer("🔴 NOT at the address krokai builds from the id, at %s (%s) - this is not «does not exist»: the id "
                "may be mistyped, filed under another folder or year, or not posted yet (measured: posted 23-79 days "
                "after the decision). uscis.gov's «AAO Non-Precedent Decisions» list (Decision Category, Year) shows "
                "what it holds." % ("either file name it tries" if len(allowed) > 1 else "the one file name "
                                    "robots.txt allows", " / ".join(u.rsplit("/", 1)[-1] for u in allowed)))
    return {"refuse": 2, "fetch": 3, "read": 4, "verify": 5}.get((meta or {}).get("stage"), 1)


# ------------------------------------------------------------------------------- sidecar
def cmd_sidecar(a):
    from .config import load
    from .sidecar import build
    cfg = load(a.dir)
    build(cfg.source_dirs, force=a.force, dry_run=a.dry_run, cache_dir=cfg.cache)
    return 0


# ------------------------------------------------------------------------------- library
def _print_ocr_layers(cfg):
    """K024: which sources' text is an OCR layer. Read from the layer cache beside the text cache
    (`check` fills it); a PDF not seen before is counted here, PyMuPDF first (C speed)."""
    from .corpus import walk
    from .readers import text_layer, ocr_pages_cell, engines_available, OCR_CHECK
    pdfs = sorted(walk(cfg.source_dirs, (".pdf",), set(cfg["skip_dirs"])))
    if not pdfs:
        return
    eng = engines_available()
    if not (eng.get("pypdf") or eng.get("PyMuPDF")):
        print("\nOCR text layers: NOT examined - no PDF engine is installed (pip install "
              "\"krokai[pdf]\"), so %d PDF(s) could not be told apart." % len(pdfs))
        return
    found, unknown = [], 0
    for p in pdfs:
        try:
            lay = text_layer(p, cfg.cache)
        except Exception:                                                # noqa: BLE001
            lay = None
        if lay is None:
            unknown += 1
        elif lay.get("class") in ("ocr", "mixed"):
            found.append((p, lay))
    print("\nOCR text layers: %d of %d PDF(s)%s" % (len(found), len(pdfs),
                                                     (" (%d could not be read)" % unknown)
                                                     if unknown else ""))
    if found:
        print("  A quotation verified against these matched what an OCR engine read from a scan, "
              "not typeset text -\n  %s:" % OCR_CHECK)
        for p, lay in found:
            print("     %s  (%s)" % (os.path.relpath(p, cfg.root), ocr_pages_cell(lay)))
        print("  Not detected by this test: an OCR engine that draws its text visibly (the page "
              "then looks typeset).")
    _print_picture_pages(cfg, pdfs)


def _print_picture_pages(cfg, pdfs):
    """K096: the pages of each source PDF whose words are in a picture or drawn as shapes while its
    text layer holds little more than a label there (readers.picture_pages; cached beside the text
    cache). Needs PyMuPDF - without it the count says so instead of reading as zero."""
    from .readers import picture_pages, picture_pages_cell, PICTURE_ADVICE
    found, unknown = [], 0
    for p in pdfs:
        try:
            f = picture_pages(p, cfg.cache)
        except Exception:                                                # noqa: BLE001
            f = None
        if f is None:
            unknown += 1
        elif f.get("flagged"):
            found.append((p, f))
    print("\nPicture pages: %d of %d PDF(s)%s" % (len(found), len(pdfs), (
        " (%d NOT checked - this needs PyMuPDF, or the file could not be read)" % unknown) if unknown else ""))
    if found:
        print("  On these pages %s:" % PICTURE_ADVICE)
        for p, f in found:
            print("     %s  (%s; page %d: %s)" % (os.path.relpath(p, cfg.root), picture_pages_cell(f),
                                                  f["flagged"][0][0], f["flagged"][0][1]))
        print("  Not detected by this test: a picture under 50 or more characters of body text (an "
              "embedded screenshot),\n  a picture under a tenth of the page, a font that maps its "
              "glyphs to the wrong letters.")


def cmd_library(a):
    if getattr(a, "category", None) is not None:
        # K265b: the petition categories (`petitions/`) - the list needs no matter; one category is read against the
        # matter's own copies. It runs alone: beside --bank / --refresh it would print two answers to two questions.
        from .petitions import cli_category
        return cli_category(a)
    from .config import load
    from .library import orphans, RECIPES
    cfg = load(a.dir)
    idx = cfg.abs(cfg["library_index"])
    if getattr(a, "apply", False) and not getattr(a, "refresh", False):
        print("--apply goes with --refresh: `krokai library --refresh --apply` downloads, compares, and takes the new editions in")
        return 2
    if getattr(a, "refresh", False):
        # K088d: the refresh runs alone - with --recipes / --bank / --suggest-fetches beside it the K088b build ran the
        # refresh and silently dropped them (ocmimo26flashfree). Refused before any request.
        others = [f for f, on in (("--recipes", a.recipes), ("--bank", getattr(a, "bank", False)),
                                  ("--suggest-fetches", getattr(a, "suggest_fetches", False))) if on]
        if others:
            print("--refresh runs alone (it downloads): run %s as its own `krokai library` command" % " / ".join(others))
            return 2
        # K088b: the network, opt-in by the flag - nothing else in `library` reaches it.
        from .citations import load_packs
        from .refresh import refresh
        _rows, code = refresh(cfg.root, cfg, load_packs(cfg["citation_packs"]), apply=a.apply)
        return code
    if a.recipes:
        print("Retrieval recipes that were established by measurement:\n")
        for what, how, note in RECIPES:
            print("  %s\n     %s\n     %s\n" % (what, how, note))
        return 0
    unindexed, missing = orphans(cfg.source_dirs, idx)
    print("library index: %s" % idx)
    print("  %d file(s) on disk but NOT in the index" % len(unindexed))
    for p in unindexed[:40]:
        print("     %s" % os.path.relpath(p, cfg.root))
    if len(unindexed) > 40:
        print("     ... and %d more" % (len(unindexed) - 40))
    print("  %d index row(s) whose file is gone" % len(missing))
    for p in missing[:20]:
        print("     %s" % p)
    if unindexed or missing:
        print("\nAn unindexed source gets downloaded again next round, and its absence turns an "
              "honest quotation into a NOT_FOUND that reads like a fabrication.")
    _print_ocr_layers(cfg)

    # --suggest-fetches implies --bank (a suggestion is FOR a missing entry, and the list of
    # missing entries is what --bank produces). The extra print at the end is the whole point.
    want_suggest = getattr(a, "suggest_fetches", False)
    if getattr(a, "bank", False) or want_suggest:
        # Corpus <-> bank inventory (G-D). The other side of the same "what is not connected"
        # question: index counts what is on disk, bank counts what the matter has actually
        # decided about. A file downloaded and never analysed is a rule the matter has yet to
        # take a position on; an addressed bank entry with no file behind it means the entry
        # cannot be re-checked and its quotation cannot be verified. Both are the silent-hole
        # shape and both must be visible.
        from .bank import read_bank
        from .citations import load_packs
        from .coverage import (parse_bank_entries, corpus_bank_inventory, controls_pass)
        from .run import corpus_for

        if not controls_pass():
            print("\n🔴 coverage controls failed - the inventory would be unreliable.")
            return 2
        entries = parse_bank_entries(read_bank(cfg.abs(cfg["bank"])))
        corpus = corpus_for(cfg, quiet=True)
        packs = load_packs(cfg["citation_packs"])
        inv = corpus_bank_inventory(corpus, entries, packs)
        print("\ncorpus <-> bank inventory:")
        print("  %d corpus file(s), %d matched by a bank entry, %d not"
              % (inv["corpus_file_count"], inv["matched_sources"],
                 len(inv["unparsed_sources"])))
        for p in inv["unparsed_sources"][:20]:
            print("     %s" % os.path.relpath(p, cfg.root))
        if len(inv["unparsed_sources"]) > 20:
            print("     ... and %d more" % (len(inv["unparsed_sources"]) - 20))

        print("  %d bank entr%s whose address has no file in the corpus"
              % (len(inv["missing_for_bank"]),
                 "y" if len(inv["missing_for_bank"]) == 1 else "ies"))
        for m in inv["missing_for_bank"][:20]:
            print("     %s  (%s)" % (m["id"], m["address"]))

        if want_suggest:
            # 🔴 R79-F3 (G-E): for every missing entry, print the ready-to-run download command
            # when the address kind has one, or the browser-only caveat when it does not. The
            # split is honest by construction - a suggest that hands out an invented URL for a
            # 403 site would be the fabrication shape this toolkit exists to catch, one level
            # up. Address strings are re-parsed through the packs (coarse keys - the fetch
            # question is "which file could hold this rule", not "which paragraph").
            from .suggest import suggest_for_key
            print("\nsuggested downloads for the %d missing entr%s:"
                  % (len(inv["missing_for_bank"]),
                     "y" if len(inv["missing_for_bank"]) == 1 else "ies"))
            if not inv["missing_for_bank"]:
                print("  (nothing to suggest - every banked address has a file on disk)")
            for m in inv["missing_for_bank"]:
                addr = m["address"]
                keys = packs.keys([addr]) if addr else set()
                shown = 0
                for key in sorted(keys):
                    s = suggest_for_key(key)
                    if not s:
                        continue
                    if s.command:
                        print("  %s  %s" % (m["id"], addr))
                        print("      %s" % s.command)
                        if s.caveat == "requires_date":
                            print("      note: replace {DATE} first — see SITE-ACCESS.md, "
                                  "or `krokai doctor --probe-sites` prints today's date")
                        elif s.caveat == "intake":          # K043b: an I&N decision - EOIR's PDF, then intake
                            print("      %s" % s.note)
                    else:
                        print("  %s  %s" % (m["id"], addr))
                        print("      🟡 %s" % s.note)
                    shown += 1
                    break                                  # one suggestion per entry is enough
                if not shown and addr:
                    print("  %s  %s" % (m["id"], addr))
                    print("      (no suggester for this address kind - open the publisher's "
                          "site in a browser and save the source)")
    return 0


# --------------------------------------------------------------------------- fetch / intake
def cmd_fetch(a):
    from .config import load
    from .citations import load_packs
    from .fetch import fetch_url
    cfg = load(a.dir)
    packs = load_packs(cfg["citation_packs"])
    meta = fetch_url(a.url, cfg.root, cfg=cfg, packs=packs,
                     allow_unknown=a.allow_unknown_source, timeout=a.timeout)
    return 0 if meta else 1


def cmd_intake(a):
    from .config import load
    from .citations import load_packs
    from .fetch import intake
    cfg = load(a.dir)
    if a.existing:                                    # K417: a statement of origin - the inbox is not read
        from .dates import origins_add, HOW
        bad = [f for f, v in (("--address", a.address), ("--into", a.into),
                              ("--allow-low-overlap", a.allow_low_overlap)) if v]
        if bad or not a.how:
            print("🔴 %s" % ("%s belong(s) to the inbox intake, not to --existing" % ", ".join(bad) if bad else
                             "--existing needs --how: %s" % "; ".join("%s - %s" % wd for wd in HOW)))
            return 2
        return origins_add(cfg, a.existing, a.how, source=a.source, apply=a.apply)
    if a.how or a.source or a.apply:
        print("🔴 --how, --source and --apply belong to --existing (law files already in the sources folders)")
        return 2
    packs = load_packs(cfg["citation_packs"])
    # 🔴 K107c: a file another program holds past held.WAIT stops the intake - and the user is shown what
    # was filed before it (each one already in the register) and the file it stopped on, never a traceback.
    rows, stopped = [], None
    try:
        intake(cfg.root, cfg, packs, address=a.address, dest_dir=a.into,
               allow_low_overlap=a.allow_low_overlap, progress=rows)
    except held.FileHeld as exc:
        stopped = exc
    if not rows and stopped is None:
        return 0
    print("")
    for status, name, note in rows:
        print("  %-14s %-46s %s" % (status, name[:46], note))
    if stopped is not None:
        print("  %-14s %-46s %s" % ("🔴 STOPPED", os.path.basename(stopped.path)[:46],
                                     stopped.message.replace("🔴 ", "", 1)))
        return 2
    # 🔴 The exit code has to see a revision and a refusal, or a hook wired to this command reads
    # both as success. A number a person can read and a machine cannot is half a signal - the same
    # correction NO_SOURCE_ON_DISK needed.
    if any(s.startswith("🔴") for s, _n, _x in rows):
        return 4
    if any(s in ("NO ADDRESS", "REFUSED") for s, _n, _x in rows):
        return 3
    return 0


# -------------------------------------------------------------------------------- mutate
def cmd_mutate(a):
    from .config import load
    from .run import scan_matter
    from .mutations import run as run_mut

    cfg = load(a.dir)
    if a.report:
        data = json.load(io.open(os.path.join(a.report, "result.json"), encoding="utf-8"))
        base = [(r["quote"], r["where"]) for r in data["rows"] if r["verdict"] == "VERIFIED"]
        from .run import corpus_for
        corpus = corpus_for(cfg)
    else:
        res = scan_matter(cfg, quiet=True)
        if res is None:
            return 2
        base = [(r["quote"], r["where"]) for r in res["rows"] if r["verdict"] == "VERIFIED"]
        corpus = res["corpus"]
    stats, _rows = run_mut(base, corpus, limit=a.limit)
    holes = sum(s["missed"] for s in stats.values())
    return 1 if (holes and a.strict) else 0


# ---------------------------------------------------------------------------------- gate
def _configured_surnames():
    """Surnames from `casefile.json`, or none if there is no config here.

    🔴 The gate must work with no configuration at all - it is the command a stranger runs first,
    on a file, before `krokai init` has ever been called. So a missing config is not an error; it
    is zero surnames, and `gate()` says so out loud rather than printing `clean`.
    """
    try:
        from .config import load
        cfg = load(required=False)
        return cfg.surnames if cfg else ()
    except (SystemExit, Exception):                                 # noqa: BLE001
        # `SystemExit` does not derive from `Exception`, and it is this codebase's idiom for a
        # fatal user message - so a malformed casefile.json would otherwise kill `krokai gate`,
        # the one command whose job is to run when things are wrong.
        return ()


def cmd_gate(a):
    """🔴 K146: every file is read by what its bytes ARE (`outbound.read_for_gate`): a Word / Excel / PowerPoint /
    OpenDocument package part by part, a PDF's text, text in its own encoding - never as UTF-8 over ZIP bytes, which
    read a key in a .docx as «clean», exit 0. A file whose text was not read is NOT READ, exit 4, never «clean»."""
    from .redact import gate, self_test
    from .outbound import read_for_gate
    if a.self_test:
        return 0 if self_test() else 1
    parts, unread, notes = [], [], []
    for p in a.files:
        pp, uu, nn = read_for_gate(p)
        parts += pp
        unread += uu
        notes += nn
    if not a.files:
        parts = [("stdin", sys.stdin.read())]
    return gate(parts, allow_pii=a.allow_pii, surnames=_configured_surnames(), unread=unread, notes=notes)


def _read_user_file(path):
    """K146: the text of a file a user hands `quote --file`, `brief` / `review --file` / `--material`, or None after
    a «NOT READ» line. They read it with `io.open(..., errors="replace")`: a .docx became ZIP bytes in the brief sent
    to the reviewers (38 737 characters of them, the document's first sentence absent - `private` record K146). Text
    stays text, markup and all, decoded as `check` decodes it; a Word file or a PDF reads through `read_any`, as
    `check` reads a draft; a picture or another binary is named."""
    from .outbound import sniff, _as_text, PICTURE_WHY, BINARY_WHY
    from .readers import read_any, unread_reason, UnreadableDocument
    try:
        if not os.path.isfile(path):
            raise UnreadableDocument("not a file")
        with open(path, "rb") as fh:
            data = fh.read()
        kind = sniff(data[:4096], path)
        text = _as_text(data) if kind == "text" else None
        if text is None:
            if kind in ("picture", "binary"):
                raise UnreadableDocument(PICTURE_WHY if kind == "picture" else BINARY_WHY)
            text = read_any(path, strict=True)
        return text
    except Exception as exc:                                         # noqa: BLE001 - named, never a traceback
        print("🔴 NOT READ %s - %s" % (path, unread_reason(exc)))
        return None


# --------------------------------------------------------------------------------- brief
def cmd_brief(a):
    from .prompts import build_brief, anchor_warnings, RESEARCH_SYSTEM, CANARY_NOTE
    question = a.question
    if a.file:
        question = _read_user_file(a.file)
    material = _read_user_file(a.material) if a.material else ""
    if question is None or material is None:
        return 2
    text = build_brief(question, material, marker=a.marker, tools=not a.no_tools,
                       canary=CANARY_NOTE if a.canary else None)

    warns = anchor_warnings(question)
    if warns:
        print("🔴 ANCHORING in the question - fix before sending:\n")
        for why, frag in warns:
            print("   %s" % why)
            if frag:
                print("      …%s…" % frag)
        print("\nWhy this matters: consensus among reviewers is NOT confirmation when you wrote the "
              "question. Measured - a question with a fragment of the expected answer inside it got "
              "five channels to return the asker's own mistake, which read as strong agreement.\n")
    if a.system:
        io.open(a.system, "w", encoding="utf-8", newline="\n").write(RESEARCH_SYSTEM)
        print("system prompt -> %s" % a.system)
    if a.out:
        io.open(a.out, "w", encoding="utf-8", newline="\n").write(text)
        print("brief -> %s (%d chars)" % (a.out, len(text)))
    else:
        print(text)
    return 1 if (warns and a.strict) else 0


# -------------------------------------------------------------------------------- review
def cmd_review(a):
    """Ask several outside models the same question, then check every quotation they send back.

    ONE command, not two. An earlier draft had `review` for the brief and `consult` for the
    dispatch, which is two names for one job - the same two-homes-for-one-subject defect this
    toolkit exists to measure. The dispatch lives in `consult.py`; the verb the user types is
    `review`, because that is what they are doing.
    """
    from .config import load
    from .consult import load_registry, find_harness, run_round, selected, plan
    from .review import prepare, audit_answers

    cfg = load(a.dir)
    # 🔴 R77 (#337, orgemini37flash): the documented second-best home for a key - the keys.env
    # file OUTSIDE the project - was loaded by `krokai keys` (the command that only REPORTS) and
    # by nothing else. So the user proved the key was set, ran `krokai review`, and the round
    # dispatched channels with no key in the environment. Loaded here, names-only printing, and
    # a key already in the environment still wins.
    from .keys import load_key_file
    load_key_file(printer=print)
    out = os.path.abspath(a.out or os.path.join(cfg.root, "reviews", "round"))

    # 🔴 R77 (#339, kimik3/lunapro): the audit's verdicts REACH THE EXIT CODE. `_audit` returned
    # its rows and both call sites discarded them - a reviewer's fabricated quotation printed a
    # red table and exited 0, so a hook or CI over this command could never see the one thing it
    # runs for. 5, distinct from 1 (a channel failed) - transport and trust are different alarms.
    from .verdicts import CLEAN as _CLEAN

    def _audit(folder, files=None):
        from .run import corpus_for
        from .citations import load_packs
        corpus = corpus_for(cfg)
        return audit_answers(folder, corpus, load_packs(cfg["citation_packs"]),
                             cfg["min_quote_length"], files=files)

    if a.audit:
        audit_rows = _audit(os.path.abspath(a.audit))
        return 5 if any(r[1] not in _CLEAN for r in audit_rows) else 0

    reg = load_registry(a.registry, start=cfg.root)
    harness = find_harness(reg, a.harness)

    # The packs teach the grounding the NAMES of the official bodies this matter cites.
    # `grounding.primary` deliberately holds short generic suffixes (".gov"), and a generic suffix
    # cannot tell the lookalike detector that `uscis` is a name worth impersonating - measured in a
    # sister project: `uscis.com`, the exact agency name in a foreign zone, walked straight past a
    # labels-only detector. Merging here changes no classification of real .gov URLs (the specific
    # domains are already inside the generic suffix); it only arms the lookalike test.
    from .citations import load_packs
    g = reg.setdefault("grounding", {})
    have = {str(x).lower().strip().lstrip(".") for x in (g.get("primary") or [])}
    extra = [d for d in load_packs(cfg["citation_packs"]).official_domains if d not in have]
    if extra:
        g["primary"] = list(g.get("primary") or []) + extra

    if a.channels:
        # What COULD run here, including what is switched off, so "why is my channel not running"
        # has an answer that does not require reading JSON.
        plan(reg, selected(reg, with_disabled=True), harness=harness)
        return 0

    question = a.question
    if a.file:
        question = _read_user_file(a.file)
        if question is None:
            return 2
    if not question:
        print("give a question, or --file, or --audit <folder>, or --channels")
        return 2
    material = _read_user_file(a.material) if a.material else ""
    if material is None:
        return 2

    # The gate runs here, on the brief AND the system prompt, before the registry is even consulted.
    surnames = _configured_surnames()
    made = prepare(question, material, out_dir=out, marker=a.marker, tools=not a.no_tools,
                   canary=a.canary, allow_pii=a.allow_pii, surnames=surnames)
    if not made:
        return 3
    bp, sp = made
    if a.prepare_only:
        print("\n--prepare-only: nothing was sent.")
        return 0

    brief = io.open(bp, encoding="utf-8").read()
    system = io.open(sp, encoding="utf-8").read()
    rows, out = run_round(reg, system, brief, out, marker=a.marker,
                          only=tuple(a.only or ()), skip=tuple(a.skip or ()),
                          harness=harness, use_harness=not a.no_harness,
                          harness_args=tuple(a.harness_args or ()),
                          allow_pii=a.allow_pii, dry_run=a.dry_run, surnames=surnames)
    if a.dry_run or not rows:
        return 0

    print("\n--- checking the reviewers' quotations against YOUR corpus ---")
    # 🔴 K004: exactly the answers this round graded. Listing the folder again audited a previous
    # round's answers left in the reused default folder (`reviews/round`), and the harness's own
    # files beside them - the grading had skipped those, the audit had not.
    audit_rows = _audit(out, files=[r["file"] for r in rows if r.get("file")])
    if any(r["verdict"] == "FAILED" for r in rows):
        return 1
    return 5 if any(r[1] not in _CLEAN for r in audit_rows) else 0


# ---------------------------------------------------------------------------------- keys
def cmd_keys(a):
    """Where an API key should live, whether it is there, and how to put it there safely.

    🔴 This command exists so that "is my key set?" has an answer that is not "open the file".
    Opening the file is how a key reaches a transcript - and a transcript is written to disk,
    replayed into later context, and archived.
    """
    from .keys import key_dir, key_file, load_key_file, status, console_recipe, FOLDER_NOTE
    from .consult import load_registry, channel_items

    reg = load_registry(getattr(a, "registry", None))
    wanted = []
    for name, ch in sorted(channel_items(reg)):
        for var in (ch.get("key_env"), ch.get("key_env_fallback")):
            if var and not any(v == var for v, _ in wanted):
                wanted.append((var, name))
    from .courtlistener import TOKEN_ENV
    for var in TOKEN_ENV:       # K043c: `check --courtlistener`, not a review channel; K043c-c (T10): both names it reads
        if not any(v == var for v, _ in wanted):
            wanted.append((var, "courtlistener"))

    if a.setup:
        d = key_dir()
        os.makedirs(d, exist_ok=True)
        note = os.path.join(d, "READ-THIS-NOT-THE-KEYS.md")
        io.open(note, "w", encoding="utf-8", newline="\n").write(FOLDER_NOTE)
        kf = key_file()
        if os.path.exists(kf):
            # 🔴 Never overwrite. A "template" written over a populated key file destroys the
            # credentials and looks like a successful setup.
            print("kept your existing %s untouched" % kf)
        else:
            lines = ["# One key per line: NAME=value. No quotes, no spaces around `=`.",
                     "# A key already set in your environment WINS over a line here.",
                     "# Never commit this file. Never paste it into a chat window.", ""]
            lines += ["# %s" % v for v, _c in wanted]
            io.open(kf, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
            print("created %s - empty, with the variable NAMES as comments and no values" % kf)
        print("wrote   %s" % note)
        print("")
        print("🔴 That folder is OUTSIDE your matter on purpose, so an assistant working in the")
        print("   matter does not meet it by accident. It is the SECOND-strongest place for a key.")
        print("   The strongest is not a file at all - see below.")
        print("")

    loaded = load_key_file()
    exists = os.path.exists(key_file())
    print("key file : %s%s" % (key_file(), "" if exists else "   (none - that is fine)"))
    if loaded:
        print("           supplied %d variable(s) not already in your environment" % len(loaded))
    print("")
    print("%-28s %-12s %-6s %s" % ("variable", "channel", "set?", "length"))
    missing = []
    for var, ch_name in wanted:
        _n, is_set, ln = status([var])[0]
        # 🔴 The LENGTH, never a prefix, never a masked form. A "mask" that kept the first 60
        # characters of a 48-character key printed the whole key. That is why this column is an
        # integer and why there is no --show flag anywhere in this program.
        print("%-28s %-12s %-6s %s" % (var, ch_name, "yes" if is_set else "no",
                                       ln if is_set else "-"))
        if not is_set:
            missing.append(var)
    # K043c-c (T10): either CourtListener name is enough; the second is only the other spelling, never «missing».
    if any(status([v])[0][1] for v in TOKEN_ENV):
        missing = [v for v in missing if v not in TOKEN_ENV]
    else:
        missing = [v for v in missing if v != TOKEN_ENV[1]]

    if missing and a.how:
        print("")
        print("=" * 76)
        print("SETTING A KEY WITHOUT ANY ASSISTANT EVER SEEING IT")
        print("=" * 76)
        print("Type these yourself in a terminal. Do NOT ask an assistant to run them for you:")
        print("the value would then be in the conversation, which is the thing being avoided.")
        for var in missing[:4]:
            print("")
            print("  %s" % var)
            for line in console_recipe(var):
                print(("  " + line) if line else "")
        if len(missing) > 4:
            print("")
            print("  ... and %d more; the pattern is the same." % (len(missing) - 4))
        if TOKEN_ENV[0] in missing:
            # K043c-c (T10): CourtListener's terms (read 2026-12-06): «Do not share, resell, pool, or transfer your
            # account credentials, API tokens»; the REST API docs: the token «is available on your CourtListener
            # profile».
            print("")
            print("  %s: your own free token - sign in at www.courtlistener.com; the token is on your" % TOKEN_ENV[0])
            print("  CourtListener profile. It is yours alone: CourtListener's terms forbid sharing, pooling or")
            print("  transferring API tokens, so each person who runs `check --courtlistener` uses their own.")
        print("")
        print("Easier and slightly weaker: put them in the key file above (`krokai keys --setup`).")
    elif missing:
        print("")
        print("%d not set. `krokai keys --how` prints the exact command for your system."
              % len(missing))
    else:
        print("")
        print("All set. Nothing above showed a key, and nothing in this toolkit ever will.")
    return 0


def _keep_markers(cfg, res):
    """K027: remember this run's markers so the next check can name the ones that vanish. Written only
    when the record changes - a matter that never carries a marker never gets the file."""
    from .markers import save_state, STATE
    mk = res.get("markers") or {}
    if mk.get("state_error"):
        print("⚠️ %s could not be read (%s): every marker counts as new this run."
              % (STATE, mk["state_error"]))
    st, prev = mk.get("state"), mk.get("prev") or {}
    # K225: a record that cannot be read is replaced, even by an empty one - `close` gates on it now, and a matter with
    # no marker left would otherwise keep the broken file (and that red) for ever.
    if not st or (not prev and not st["files"] and not st["reported"] and not mk.get("state_error")):
        return
    if ({k: prev.get(k) for k in ("files", "reported")}
            == {k: st.get(k) for k in ("files", "reported")}):
        return
    try:
        save_state(cfg.root, st)
    except OSError as exc:
        print("⚠️ the markers could not be recorded for the next run (%s): a marker that vanishes "
              "before the next successful check will not be named." % exc)


# --------------------------------------------------------------------------------- close
def cmd_close(a):
    """Mechanical end-of-round checks, and whether a `check` stands behind the filed documents as they are now (K225:
    [9] reads the record every check leaves; it never runs one). Changes nothing; prints. The decision stays human.
    K401: the steps live in krokai/matter.py (`close_steps`) - `krokai next` reads the same ones, so what it marks
    «blocks filing» is what `close --filing` gates on."""
    from .config import load
    from .matter import close_steps
    from .checkrecord import last_line

    cfg = load(a.dir)
    ok, clean, info, _steps = close_steps(cfg, filing=getattr(a, "filing", False))
    print("\n%s" % last_line(ok, clean, info))                       # K332 + K241: the scope, never «ready to file»
    return 0 if ok else 1


def cmd_next(a):
    """K401: `krokai next` - the matter's state: every `close` step in the order of work (setup, intake, law,
    petition, check), judged as `close --filing` judges, with what to do and who does it; the ones that block filing
    first. Computed on every call from the records on disk, never stored (krokai/matter.py says why). Exit 0 once it
    ran - a list, not a gate (`close --filing` is the gate); 2 when it could not run."""
    import contextlib
    from .config import load
    from . import matter

    cfg = load(a.dir)
    with contextlib.redirect_stdout(sys.stderr):                 # a step's stray print goes to stderr: never into the JSON
        p = matter.state(cfg)
    if getattr(a, "json", False):
        print(json.dumps(p, ensure_ascii=False, indent=1))
    else:
        print(matter.render(p))
    return 0


# -------------------------------------------------------------------------------- doctor
def cmd_doctor(a):
    from .readers import engines_available
    from .citations import available_packs
    from .config import find_config
    from .redact import self_test, SECRET_PATTERNS, PII_PATTERNS

    print("krokai %s" % __version__)
    print("python  %s" % sys.version.split()[0])
    print("packs   %s" % ", ".join(available_packs()))
    print("gate    %d secret + %d personal detectors" % (len(SECRET_PATTERNS), len(PII_PATTERNS)))
    from . import update_check                                     # K114: reads the cache, asks nothing
    print()
    for ln in update_check.doctor_lines():
        print(ln)

    eng = engines_available()
    # 🔴 K089: a bare `pip install krokai` - the command PyPI's page prints first - printed READY here while `fetch`,
    # every .docx and every PDF could not run (engines.py says what was measured). The table gained `requests`; what
    # each absence STOPS is printed under it, with ONE command built for this Python and this install layout - the old
    # per-row `pip install <name>` named the pip first on PATH, the wrong environment for pipx / uv and for another
    # Python. A full install sees one new row (`requests installed`) and nothing else.
    from . import engines as _engines
    have = _engines.present()
    eng["requests"] = have["requests"]
    print("\noptional libraries - each one absent stops a file type or a command (what it stops is under the table):")
    # 🔴 K007: the RapidOCR row said «installed» whenever `rapidocr` imported - it loads its engine only at the first
    # page, so a half install (no onnxruntime, an onnxruntime that does not load, no PyMuPDF) read as ready and the
    # first broken-font PDF failed inside the repair (engines.py, OCR). The row now says what a repair would meet.
    ocr = _engines.ocr_problems()
    for name, present in sorted(eng.items()):
        print("   %-10s %s" % (name, "MISSING" if not present else
                               "installed, but OCR cannot run - see below" if name == "RapidOCR" and ocr else
                               "installed"))
    if eng.get("pypdf") and not eng.get("PyMuPDF"):
        print("   🟡 Only one PDF engine. The cross-check that catches a word-splitting extraction "
              "needs two; measured, a single engine inflated one opinion by 51 % in broken tokens.")
    # K438: an installed engine below the floor THIS krokai declares (a pip upgrade without the extras left pypdf 6.21.4
    # under 7.4.2 - engines.py, «floors»), with the one command that lifts it. Nothing on a current install.
    for ln in _engines.floor_lines(_engines.below_floor(have)):
        print(ln)
    gone = _engines.lost(have)
    if gone:
        print("   🔴 what this install cannot do:")
        for _x, who, _short, what in gone:
            print("      %-15s %s" % (who, what))
    add = _engines.missing_packages(have)
    if add:
        print("   one command adds %s, into the Python this krokai runs on:" % ("them" if len(add) > 1 else "it"))
        print("      " + _engines.install_command(add))
    # OCR is its own command, never an extra (K003): pip answers an extra it cannot satisfy by installing an OLDER
    # krokai, and onnxruntime ships no wheel for a Python newer than it is.
    for ln in _engines.ocr_doctor_lines(ocr):
        print(ln)

    cfg_path = find_config(a.dir)
    print("\nconfig  %s" % (cfg_path or "NOT FOUND - run `krokai init`"))
    if cfg_path:
        from .config import load
        cfg = load(a.dir)
        for kind, p in cfg.missing_paths():
            print("   🔴 configured %s folder missing: %s" % (kind, p))
        print("   sources: %s" % ", ".join(cfg["sources"]))
        print("   packs:   %s" % ", ".join(cfg["citation_packs"]))
        # K192: a matter `init` made before K192 keeps the list it wrote then (`us-federal` alone) - name what it misses.
        from .citations import available_packs
        _off = [n for n in available_packs() if n not in cfg["citation_packs"]]
        if _off:
            print("   🟡 shipped but not loaded: %s - citations of their kind get no address here; `krokai packs` says "
                  "what each knows, add the ones your drafts cite to \"citation_packs\" in casefile.json"
                  % ", ".join(_off))

        # The two things that keep working AFTER the client's next /compact - reported as facts,
        # with the exact command when absent, because "minimum manual setup" means the tool names
        # its own missing pieces rather than leaving them to be discovered by failure.
        from .install import _is_ours
        root = os.path.dirname(cfg_path)
        wired = {"project": 0, "user": 0}
        for scope, sp in (("project", os.path.join(root, ".claude", "settings.json")),
                          ("user", os.path.join(os.path.expanduser("~"), ".claude",
                                                "settings.json"))):
            try:
                data = json.load(io.open(sp, encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for _ev, gs in (data.get("hooks") or {}).items():
                for g in gs or []:
                    wired[scope] += sum(1 for h in (g.get("hooks") or []) if _is_ours(h, ""))
        total = wired["project"] + wired["user"]
        if total:
            print("   hooks:   %d wired (project %d, user %d) - they fire regardless of what the "
                  "session remembers" % (total, wired["project"], wired["user"]))
        else:
            print("   🔴 hooks: NOT wired - run `krokai install-hooks`. The hooks are the "
                  "mechanism; a written rule fires by topic and a hook fires every time.")
        block_in, block_text, blocks_found = "", "", []
        for fn in ("CLAUDE.md", "AGENTS.md"):
            p = os.path.join(root, fn)
            try:
                t = io.open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if CLAUDE_BEGIN in t:
                blocks_found.append(fn)
                if not block_in:
                    block_in, block_text = fn, t
        if len(blocks_found) > 1:
            # The block landed in AGENTS.md before a CLAUDE.md existed, then again in CLAUDE.md -
            # two managed blocks age independently and the assistant obeys whichever it read
            # last. Reviewer-named sequence; the doctor is where it becomes visible.
            print("   🔴 block: TWO managed blocks (%s) - they will drift apart. Keep the one in "
                  "CLAUDE.md and delete the marker block from the other file."
                  % " and ".join(blocks_found))
        if block_in:
            print("   block:   assistant block present in %s - re-read at every session start "
                  "and after every /compact" % block_in)
            # The block bakes in the toolkit's absolute path; a moved clone leaves the client's
            # assistant invoking a path that no longer exists. Raised by an outside review; the
            # doctor is the natural place to notice, because it is the command the client runs
            # when something feels wrong.
            import re as _re
            m = _re.search(r'python "([^"]+)"', block_text)
            if m and not os.path.isdir(m.group(1)):
                print("   🔴 block: the toolkit path inside the block no longer exists (%s) - "
                      "the clone was moved. Run `krokai init . --claude-md-only` to re-render it."
                      % m.group(1))
            # K114 (G3): a block written by another version differs from this version's template,
            # and nothing said so - the assistant kept the old instructions after an upgrade.
            cur = block_text.replace("\r\n", "\n")
            cur = cur[cur.find(CLAUDE_BEGIN):cur.find(CLAUDE_END) + len(CLAUDE_END)]
            want = _claude_block_body()
            if cur and cur != want:
                print("   🟡 block: differs from the block this version writes (an older krokai wrote it, "
                      "or it was edited) - `krokai init . --claude-md-only` re-renders it; `krokai "
                      "upgrade` does it after an update.")
        else:
            print("   🔴 block: no assistant block in CLAUDE.md - run `krokai init . "
                  "--claude-md-only`. Without it, everything the assistant was told about this "
                  "matter is gone after its next /compact.")

    print()
    ok = self_test(printer=lambda s: print("   " + s))

    # --probe-sites (R79-F3): the ONLY doctor knob that touches the network, opt-in and off by
    # default. One request each to the four known-good publishers, so the same table the
    # SITE-ACCESS.md template lists is measured against reality here. `requests` failures print
    # the exception verbatim - a doctor is meant to be loud about what it saw.
    if getattr(a, "probe_sites", False):
        _probe_sites()

    # 🔴 The status line and the exit code must agree. Measured elsewhere: a doctor printed READY
    # and exited 1, which teaches people to ignore both.
    # K089: LIMITED = set up, but a capability is lost (the 🔴 block above). It exits 0 like READY, on purpose: a
    # locked-down machine may never be allowed to install an engine, and a doctor that fails there for ever teaches
    # ignoring it - the same rule as `check`, whose 0 means «the run finished, read the report». The WORD carries it.
    ready = bool(ok and cfg_path)
    if ready and gone:
        names = [row[2] for row in gone]
        print("\nSTATUS: LIMITED - this install cannot %s; the one command under the library table adds %s"
              % (", ".join(names[:-1]) + " or " + names[-1] if len(names) > 1 else names[0],
                 "them" if len(names) > 1 else "it"))
    else:
        print("\nSTATUS: %s" % ("READY" if ready else "INCOMPLETE"))
    return 0 if ready else 1


def _probe_sites():
    """Live probe of the four publisher URLs the suggest layer prints commands for. Never
    fails the doctor - a probe that flips the exit code teaches you to skip the probe. It
    prints the status line and the reader decides.
    """
    print("\nlive publisher probes (opt-in; hits the network once per row):")
    try:
        import requests
    except ImportError:
        from .engines import command_for                     # K089: the command for THIS install
        print("   `requests` not installed - skipping. Add it:  %s" % command_for("fetch"))
        return
    ua = ("krokai-law (+https://github.com/igorsaevets/krokai-law) "
          "doctor --probe-sites")
    probes = [
        ("govinfo/uscode",
         "https://www.govinfo.gov/link/uscode/8/1101?link-type=html"),
        ("govinfo/fr",
         "https://www.govinfo.gov/link/fr/91/45324?link-type=html"),
        ("govinfo/plaw",
         "https://www.govinfo.gov/link/plaw/107/public/56?link-type=html"),
        ("ecfr/api",
         "https://www.ecfr.gov/api/versioner/v1/titles.json"),
    ]
    for label, url in probes:
        try:
            r = requests.get(url, timeout=15, allow_redirects=True,
                             headers={"User-Agent": ua})
            note = "%d, %d bytes" % (r.status_code, len(r.content or b""))
            if r.url and r.url != url:
                note += ", -> %s" % r.url[:80]
            print("   %-16s %s   %s" % (label, "OK " if r.status_code == 200 else "!! ", note))
        except Exception as exc:                                          # noqa: BLE001
            print("   %-16s !!    %s: %s" % (label, type(exc).__name__, str(exc)[:120]))

    # Then extract the up_to_date_as_of date for title 8 as a bonus - this is what the CFR
    # suggester's {DATE} needs, and printing it in the doctor is what makes the placeholder
    # actionable without a second manual step. K088b: `up_to_date_as_of` is the day eCFR says the title is
    # current through (ecfr.gov «Understanding eCFR Dates»); `latest_issue_date`, named here before, is the day of
    # the title's last change of any kind - the same text, but a URL dated with it reads as an older edition.
    try:
        import json as _json
        r = requests.get("https://www.ecfr.gov/api/versioner/v1/titles.json", timeout=15,
                         headers={"User-Agent": ua})
        if r.status_code == 200:
            data = _json.loads(r.content.decode("utf-8", "replace"))
            for row in (data.get("titles") or []):
                if str(row.get("number")) == "8":
                    d = row.get("up_to_date_as_of") or "?"
                    print("   eCFR title 8   up_to_date_as_of = %s   (use this for {DATE})" % d)
                    break
    except Exception:                                                     # noqa: BLE001
        pass


def cmd_packs(a):
    from .citations import available_packs, load_packs
    for name in available_packs():
        p = load_packs([name]).packs[0]
        print("%-18s %s" % (name, p.name))
        for sh in p.shapes:
            addr = sh.get("address")
            print("     %-10s %s" % (addr["kind"] if addr else "(no key)",
                                     (sh.get("_what") or "")[:90]))
    return 0


def cmd_agents(a):
    """Print the toolkit's AGENTS.md - the working discipline for an assistant in a matter.

    WHY A COMMAND AND NOT A FILE COPIED INTO THE MATTER. A pip user never sees the repository, so
    the root AGENTS.md has to travel inside the wheel - but writing a copy into every matter would
    create a second home that rots the moment the package updates, which is the exact
    two-files-on-one-subject failure this project keeps measuring. So the matter gets a one-line
    pointer (in the `init` block) and the content stays in the package, always the installed
    version's own. `data_file` resolves both layouts: the force-included copy inside the wheel,
    or the repository root when running from a clone.

    `--petition <category> [--criterion <id>]` (K267) prints the research protocol for one criterion
    instead, built from the category data - see `protocol.py` for why it is generated, not prose.
    """
    if getattr(a, "next_json", False):
        # K401: the reference of `krokai next --json`, generated from the tables in krokai/matter.py
        from .matter import json_schema as next_schema
        print(json.dumps(next_schema(), ensure_ascii=False, indent=1))
        return 0
    if getattr(a, "map_json", False):
        # K393: the reference of `krokai petition map --json`, generated from the tables in krokai/criteria_map.py
        from .criteria_map import json_schema as map_schema
        print(json.dumps(map_schema(), ensure_ascii=False, indent=1))
        return 0
    if getattr(a, "result_json", False):
        # K400: the reference of result.json - what each key means, as a JSON Schema document generated from the one
        # table that describes them (`resultjson`); a selftest validates a check's result.json against it
        from .resultjson import json_schema
        print(json.dumps(json_schema(), ensure_ascii=False, indent=1))
        return 0
    if getattr(a, "petition", None) is not None or getattr(a, "criterion", None):
        from .protocol import cli_protocol
        return cli_protocol(getattr(a, "petition", None), getattr(a, "criterion", None))
    path = data_file("AGENTS.md")
    if not os.path.isfile(path):
        print(AGENT_RULES.strip())     # K317: the rules live in the code too - a broken install still prints them
        raise SystemExit("AGENTS.md is missing from this install. Reinstall the package, or run "
                         "from a full clone of the repository.")
    print(io.open(path, encoding="utf-8").read())
    return 0


def cmd_selftest(a):
    from .selftest import main as st
    return st(only=getattr(a, "only", None), partial_ok=getattr(a, "partial_ok", False),
              listing=getattr(a, "list_suites", False))


def _exhibit_inputs(a):
    """K398: `--petition` / `--exhibits` left out -> the matter's own: the filed documents `check` reads in tier A (the
    letter, or the sections it does not hold yet; krokai's bank, queue and register left out) and casefile.json
    «exhibits». Returns (petition, exhibits, code): code 2 = no matter to read them from, 4 = the matter holds no filed
    document or no exhibit folder yet - each with its line printed."""
    petition = a.petition if (a.petition is None or isinstance(a.petition, list)) else [a.petition]
    exhibits = a.exhibits if (a.exhibits is None or isinstance(a.exhibits, list)) else [a.exhibits]
    if petition and exhibits:
        return petition, exhibits, 0
    from .config import load
    from .exhibit_index import matter_inputs           # K394d2: one home, read by step [17] too
    cfg = load(getattr(a, "dir", None), required=False)
    if cfg is None:
        print("check-exhibits: no casefile.json in this folder or any parent - pass --petition <the filed document(s)> "
              "and --exhibits <the exhibit folder(s)>, or run it inside a matter (`krokai init`).")
        return None, None, 2
    said = []
    mine_p, mine_x = matter_inputs(cfg, petition=not petition, exhibits=not exhibits)
    if not petition:
        petition = mine_p
        said.append("petition = the filed documents (tier A): %s" % (
            ", ".join(os.path.relpath(p, cfg.root) for p in petition[:6]) + (" and %d more" % (len(petition) - 6)
                                                                             if len(petition) > 6 else "")
            if petition else "none yet"))
    if not exhibits:
        exhibits = mine_x
        said.append("exhibits = casefile.json «exhibits»: %s" % (
            ", ".join(os.path.relpath(x, cfg.root) for x in exhibits) if exhibits else "no such folder on disk"))
    print("check-exhibits, read from %s - %s" % (os.path.relpath(cfg.path, cfg.root), "; ".join(said)))
    if not petition:
        print("🔴 nothing to cross-check: no filed document in tier A yet - the letter or its sections go there "
              "(`krokai petition init`), then run this again.")
        return None, None, 4
    if not exhibits:
        print("🔴 nothing to cross-check: no exhibit folder on disk - `krokai init` makes exhibits/, `krokai evidence "
              "add` records what goes in.")
        return None, None, 4
    return petition, exhibits, 0


def cmd_check_exhibits(a):
    from .exhibit_check import reconcile
    # 🔴 K398 (2026-12-16, both Fable reviewers of K397): rule 4 opens with «run `check-exhibits` first», and a bare
    # `check-exhibits` in a matter was an argparse error (exit 2) - `--petition` and `--exhibits` were required although
    # casefile.json names both. Left out, they now come from the matter; given, they win as before.
    petition, exhibits, code = _exhibit_inputs(a)
    if code:
        return code
    forms = a.forms if a.forms else None
    if forms and not isinstance(forms, list):
        forms = [forms]
    # K403: inside a matter, the exhibit ids its evidence record gives its files are read beside their names
    from .config import load
    from .evidence import recorded_ids, companions
    cfg = load(getattr(a, "dir", None), required=False)
    # K394c2 (M3): the files its record derives from an original - a labelled copy, a translation, its certificate -
    # are companions of that exhibit, not duplicates (`check`'s own exhibit pass needs only the ids: run._exhibit_refs)
    # K394d2 (design K394d §3): inside a matter, the list's groups are set beside the petition's evidence blocks -
    # a «CRITERION GROUPS» section only where a group names a criterion of the matter's category; no exit code moves
    index = None
    if cfg is not None:
        from .exhibit_index import guarded
        index = lambda ctx: guarded(cfg, ctx)                     # noqa: E731
    # K394e (design K394b D5): the exhibit files an online filing's upload asks otherwise of - size, type by its bytes,
    # encryption - in a section of their own, a reading list that never moves the exit code below
    result = reconcile(petition, exhibits, form_dirs=forms, out=a.out,
                       recorded=recorded_ids(cfg) if cfg is not None else None,
                       derived=companions(cfg) if cfg is not None else None, index=index, uploads=True)
    for line in result["report_lines"]:
        print(line)
    if result.get("refused"):
        return 2
    if result["cited_no_file"] or result.get("form_cited_no_file"):
        return 1
    if result.get("unread"):
        # 🔴 R77 (#F-E, grokbuild MAJOR, probe-proven): a mixed folder with one readable .md and
        # a broken PDF reported the unread petition loudly AND exited 0 - CI and hooks read the
        # exit code, so a legit broken-input state passed silently. Now: unread petitions flip
        # the exit code (1), joining the round's exit-code theme (#339, #340). No --allow-unread
        # escape flag (R44 registry lesson: a documented escape becomes the default). With F-D
        # this also means a matter holding .doc petitions now exits 1 until they are converted
        # to .docx — deliberate; conversion is one Word Save-As away.
        return 1
    return 0


def cmd_dump_forms(a):
    from .form_dump import dump_forms
    dirs = a.dir if isinstance(a.dir, list) else [a.dir]
    result = dump_forms(dirs, out=a.out, nonempty=a.nonempty)
    for line in result["report_lines"]:
        print(line)
    m = result["manifest"]
    total = len(m["forms"])
    excluded = len(m["excluded"])
    errors = len(m["errors"])
    print("\n%d forms processed, %d excluded, %d errors" % (total, excluded, errors))
    if a.out:
        print("outputs -> %s" % os.path.abspath(a.out))
    return 1 if errors else 0


def cmd_scan_pdfs(a):
    from .repair import scan_broken_pdfs
    found = scan_broken_pdfs(a.directory, skip_dirs=a.skip)
    if not found:
        print("No broken PDFs found.")
        return 0
    print("Found %d broken PDF(s):" % len(found))
    for rel, _full in found:
        print("  %s" % rel)
    return 0


def cmd_fix_pdf(a):
    from .repair import fix_broken_pdf
    dest = a.output
    if not dest:
        base, ext = os.path.splitext(a.source)
        dest = base + "_fixed" + ext
    print("Fixing: %s" % a.source)
    print("Output: %s" % dest)
    try:
        pages, chars = fix_broken_pdf(a.source, dest, dpi=a.dpi,
                                      callback=lambda p, t, c: print(
                                          "  Page %d/%d: %d chars" % (p, t, c)))
    except RuntimeError as exc:
        # K007: OCR that cannot run (or no PyMuPDF) is named in one line with its command - it was a traceback
        print("🔴 not repaired: %s" % exc)
        return 1
    print("Done. %d pages, %d characters embedded." % (pages, chars))
    return 0


def cmd_fix_pdfs(a):
    from .repair import fix_batch
    try:
        results, errors = fix_batch(a.directory, a.output, skip_dirs=a.skip, dpi=a.dpi, log=print)
    except RuntimeError as exc:                                    # K007: no PyMuPDF to scan with - was a traceback
        print("🔴 nothing scanned: %s" % exc)
        return 1
    if results:
        print("\nFixed %d file(s)." % len(results))
    if errors:
        print("\n🔴 %d file(s) FAILED to repair - they are still broken:" % len(errors))
        for rel, msg in errors:
            print("   %s  (%s)" % (rel, msg[:120]))
    if not results and not errors:
        print("\nNothing to fix.")
    return 1 if errors else 0


# ----------------------------------------------------------------------------------------
def build_parser():
    # K317: the help ENDS with the rules (both real agents of the field study ran `--help`; neither reached AGENTS.md's
    # discipline) and its top says so. Raw: the epilog's line breaks are the rules' numbering - argparse would refill it.
    # K401b: the commands are listed by stage of work (`matter.help_listing`, from `matter.COMMANDS`) in the
    # description; argparse's own flat list - and the usage line that printed every name twice - is suppressed.
    from . import matter
    intro = ("Check every quotation of law against its source and every fact against its exhibit.\n"
             "An AI assistant: read the rules at the end of this help before you rely on any result.")
    ap = argparse.ArgumentParser(
        prog="krokai",
        usage="%(prog)s [-h] [--version] <command> ...",
        description=intro,
        epilog=AGENT_RULES.strip(),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version="krokai " + __version__)
    sub = ap.add_subparsers(dest="cmd", metavar="<command>", help=argparse.SUPPRESS)
    helps = {}
    _add_parser = sub.add_parser

    def _recorded(name, **kw):
        helps[name] = kw.get("help", "")
        return _add_parser(name, **kw)
    sub.add_parser = _recorded

    def common(p):
        p.add_argument("--dir", help="start looking for casefile.json here (default: cwd)")
        p.add_argument("--quiet", action="store_true")
        return p

    p = sub.add_parser("init", help="create casefile.json, the folder skeleton, and the "
                                    "assistant block in CLAUDE.md")
    p.add_argument("path", nargs="?", default=".")
    p.add_argument("--force", action="store_true")
    p.add_argument("--no-claude-md", action="store_true",
                   help="do not touch CLAUDE.md/AGENTS.md")
    p.add_argument("--claude-md-only", action="store_true",
                   help="only append/refresh the assistant block (and the skills); touch nothing else")
    p.add_argument("--no-skills", action="store_true",
                   help="do not install the agent skills (.claude/skills, .agents/skills)")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("labels", help="exhibit labels on PDF pages: `add` writes labelled COPIES and proves every "
                                      "page unchanged; `audit` checks a package someone else labelled")
    lsub = p.add_subparsers(dest="labels_cmd")
    q = lsub.add_parser("add", help="label copies of PDFs; the originals stay untouched")
    q.add_argument("pdf", nargs="*", help="the ORIGINAL PDF file(s)")
    q.add_argument("--text", help="the label, e.g. \"Exhibit A-1\"; {page} and {pages} are filled per page")
    q.add_argument("--map", help="a file of «file<TAB>label» rows instead of PDF arguments")
    q.add_argument("--out", required=True, help="a NEW folder for the labelled copies (never the originals' folder)")
    q.add_argument("--where", default="bottom-right",
                   choices=("bottom-right", "bottom-left", "bottom-center", "top-right", "top-left", "top-center"),
                   help="where to try first; another free margin is used when that one is not blank")
    q.add_argument("--first-page", action="store_true", help="label the first page only (USCIS's suggestion)")
    q.add_argument("--over-existing-label", action="store_true",
                   help="label a file that already carries an exhibit label - only when a person says that "
                        "label belongs to the document itself")
    q = lsub.add_parser("audit", help="name text hidden under white bands at page edges, pages labelled more than "
                                      "once, label-only pages; re-prove krokai-labelled files")
    q.add_argument("paths", nargs="+", help="PDF files or folders")
    lsub.add_parser("skill", help="print the agent skill that `init` installs")
    p.set_defaults(fn=cmd_labels)

    p = common(sub.add_parser("check", help="check every quotation in everything you wrote"))
    p.add_argument("--only", help="substring of a path, to check one file")
    p.add_argument("--tiers", default="ABCD")
    p.add_argument("--out", help="report directory")
    p.add_argument("--strict", action="store_true",
                   help="exit non-zero if tiers A+B have findings (1), a document whose text could not be read (3) "
                        "or quotations citing sources not on disk (4)")
    p.add_argument("--strict-address", action="store_true",
                   help="also exit non-zero (5) when a filed-tier quotation has no checkable "
                        "address beside it - 'found somewhere' is not 'found where you said'")
    p.add_argument("--filing", action="store_true",
                   help="decide under the FILING profile, and make it the exit code (casefile.json "
                        "\"decision_profile\": \"filing\" does the same): an evidence quotation goes by its own "
                        "exhibit - held clean there it passes, with no answer it is NOT CHECKED (4); a pincite to "
                        "another page, a headnote quoted as the opinion, an EOIR mismatch, an unfilled placeholder "
                        "and an open marker need a human (1)")
    p.add_argument("--judge", metavar="CHANNEL",
                   help="opt-in: send each clean quotation of the filed documents - its draft sentence, the "
                        "citation and the source passage, through `gate` - to the HTTP channel CHANNEL of "
                        "channels.json, and put the ones the model doubts first in part 2 of READING-LIST.md. "
                        "Changes only that order: never a verdict, REPORT.md or the exit code")
    p.add_argument("--courtlistener", action="store_true",
                   help="network, opt-in: ask CourtListener whether each federal reporter citation (U.S., F., "
                        "S. Ct. ...) names a decision, and whether it carries the name the draft gives. Sends the "
                        "citation numbers only; needs a free token (krokai keys --how); never in the exit code")
    p.add_argument("--ecfr", action="store_true",
                   help="network, opt-in: ask eCFR's own lists which changes it shows for each cited CFR section "
                        "after the date of your copy (robots.txt first, a random 3-11 s between requests). Sends "
                        "title and part numbers only; kept in .krokai/ecfr.json, which every later check reads "
                        "offline; never a verdict or the exit code")
    p.add_argument("--aao", action="store_true",
                   help="network, opt-in: ask uscis.gov (a HEAD, robots.txt first, 10-11 s apart) whether each cited "
                        "AAO non-precedent decision file id (OCT282099_05B2203) is at the URL krokai builds from it. "
                        "Sends the ids only; kept in .krokai/aao.json, which every later check reads offline; a 404 "
                        "is never \"does not exist\"; never a verdict or the exit code")
    p.add_argument("--pm-history", action="store_true", dest="pm_history",
                   help="network, opt-in: read USCIS's Policy Manual updates page (one GET a week, robots.txt first, "
                        "10-11 s apart) and list, for each Policy Manual chapter the drafts cite or link, what USCIS "
                        "dated after your copy and around each draft's \"filed\" dates (casefile.json). Sends nothing "
                        "about the matter; kept in .krokai/pm-updates.json, which every later check reads offline; "
                        "never a verdict or the exit code")
    p.set_defaults(fn=cmd_check)

    p = common(sub.add_parser("quote", help="check ONE quotation, right now"))
    p.add_argument("text", nargs="?")
    p.add_argument("--file")
    p.set_defaults(fn=cmd_quote)

    # `bank` grew subcommands in 0.12.0. Bare `krokai bank` stays the status view; the parent's
    # own --dir/--quiet still work for it. The children define their own copies with SUPPRESS
    # defaults - argparse otherwise CLOBBERS a parent-parsed value with the child's default,
    # so `krokai bank --dir X add` would silently lose X.
    def bank_common(bp):
        bp.add_argument("--dir", default=argparse.SUPPRESS,
                        help="start looking for casefile.json here (default: cwd)")
        bp.add_argument("--quiet", action="store_true", default=argparse.SUPPRESS)
        return bp

    p = common(sub.add_parser(
        "bank", help="quote-bank and queue: status, the write gatekeeper, dismiss"))
    p.set_defaults(fn=cmd_bank, text=None)
    bsub = p.add_subparsers(dest="bank_cmd")

    q = bank_common(bsub.add_parser("status", help="bank and queue status (the default)"))
    q.add_argument("text", nargs="?", help="ask whether this quotation is already banked")
    q.set_defaults(fn=cmd_bank)

    q = bank_common(bsub.add_parser(
        "add", help="write ONE bank entry - the quotation is SLICED from the source between "
                    "two anchors, never typed. Dry-run unless --apply"))
    q.add_argument("--side", required=True, choices=("pro", "con"),
                   help="which section the entry serves: for us, or against us")
    q.add_argument("--address", required=True,
                   help='the citation this quotation is OF, e.g. "8 CFR 214.2(f)(6)" - for law '
                        'it also picks the source file')
    q.add_argument("--from", dest="from_", required=True, metavar="WORDS",
                   help="the quotation's OPENING words, verbatim; must be unique in the file")
    q.add_argument("--to", dest="to", required=True, metavar="WORDS",
                   help="the quotation's CLOSING words, searched after the opening anchor")
    q.add_argument("--to-nth", dest="to_nth", type=int, default=None, metavar="N",
                   help="when the closing words repeat: which occurrence (1-based). Refused "
                        "rather than guessed - the guess loses the condition at the end")
    q.add_argument("--kind", choices=("law", "guidance"), default="law",
                   help="guidance = agency manuals/memoranda with no code address; needs --file, "
                        "a year in the address, and a demonstrable address-to-file link")
    q.add_argument("--not-proves", dest="not_proves", required=True, metavar="TEXT",
                   help="the applicability boundary - what this quotation does NOT prove")
    q.add_argument("--claim", help="entry title (default: the address)")
    q.add_argument("--file", help="the source file, when the address alone cannot pick one")
    q.add_argument("--id", dest="entry_id", metavar="ID",
                   help="explicit entry id (default: next free in the section)")
    q.add_argument("--apply", action="store_true", help="write; without it: a full dry-run")
    q.set_defaults(fn=cmd_bank_add)

    q = bank_common(bsub.add_parser(
        "dismiss", help="tick ONE open queue line WITHOUT banking it, recording why"))
    q.add_argument("fragment", help="a fragment of the quotation (matched against the queue's "
                                    "quotation lines only)")
    q.add_argument("--why", required=True, help="why the matter does not need this quotation")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_bank_dismiss)

    p = common(sub.add_parser(
        "facts", help="fact bank: facts SLICED from the exhibits; a draft sentence cites one as [F-012] and `check` "
                      "holds its dates, amounts and numbers to the slice"))
    p.set_defaults(fn=cmd_facts)
    fsub = p.add_subparsers(dest="facts_cmd")
    q = bank_common(fsub.add_parser(
        "add", help="write ONE fact entry - the passage is SLICED from the exhibit between two anchors, never typed. "
                    "Dry-run unless --apply"))
    q.add_argument("--exhibit", required=True, help="the exhibit id, e.g. K-4 - picks the file whose name carries it")
    q.add_argument("--from", dest="from_", metavar="WORDS",
                   help="the passage's OPENING words, verbatim; must be unique in the exhibit")
    q.add_argument("--to", dest="to", metavar="WORDS",
                   help="the passage's CLOSING words, searched after the opening anchor")
    q.add_argument("--to-nth", dest="to_nth", type=int, default=None, metavar="N",
                   help="when the closing words repeat: which occurrence (1-based)")
    # K382e (design K382b D4): a workbook exhibit is sliced by CELL - the characters the cell stores, never a row krokai
    # joined, never a display-formatted figure
    q.add_argument("--cell", metavar="SHEET!A1",
                   help="instead of --from / --to, for a workbook (.xlsx, .xlsm): ONE cell, as <sheet>!<column><row> "
                        "(\"'Table 8'!C4\") - the slice is the characters it stores; a formula, an empty cell or "
                        "a cell inside a merged range is refused")
    q.add_argument("--row-cell", dest="row_cell", action="append", metavar="SHEET!A1",
                   help="a salary side with --cell: another cell of the same ROW (the occupation's code, its title) - "
                        "repeat it; each its own slice")
    q.add_argument("--file", help="the exhibit file, when the id alone does not pick one (refused rather than "
                                  "guessed when 2+ different files carry it)")
    q.add_argument("--id", dest="entry_id", metavar="ID", help="explicit entry id (default: the next free F-nnn)")
    # K271b: a side of a salary comparison - each value is held to the slice; `check` sets the sides side by side
    q.add_argument("--side", choices=("own", "benchmark", "item", "context"),
                   help="a side of a salary comparison: own = the petitioner's pay, benchmark = others in the field; "
                        "K376, a criterion slot: item = the thing itself (an article), context = about its source "
                        "(the outlet's audience)")
    q.add_argument("--criterion", metavar="IDS", help="--side item: the criterion id(s) it is evidence for "
                                                      "(published-material; a comma list when it serves several)")
    q.add_argument("--source", metavar="LABEL", help="--side item|context: the outlet (or other source) both sides "
                                                     "name - one dossier per source")
    q.add_argument("--title", metavar="WORDS", help="--side item: the title as the copy prints it")
    q.add_argument("--date", metavar="YYYY-MM-DD", help="--side item: the date as the copy prints it")
    q.add_argument("--author", metavar="WORDS", help="--side item: the author as the copy prints it")
    q.add_argument("--language", metavar="CODE", help="--side item: the copy's language when not English (ru, es)")
    q.add_argument("--measure", metavar="WHAT", help="--side context: what the figure counts - visits, "
                                                     "unique-visitors, page-views, circulation, copies, readers, "
                                                     "viewers, subscribers, followers, intended-audience")
    q.add_argument("--relation", choices=("independent", "outlet", "petitioner", "employer"),
                   help="--side context: who stated the figure - an independent source, the outlet about itself, "
                        "the petitioner, the employer")
    q.add_argument("--occupation", metavar="TITLE", help="the occupation as the exhibit names it")
    q.add_argument("--soc", metavar="CODE", help="the SOC code (15-1252) - it, not the title, settles the occupation")
    q.add_argument("--occ-code", dest="occ_code", metavar="SYSTEM:CODE",
                   help="a salary side: a code of another system, as the row prints it - ISCO-08:2512, OKZ:2512 (the "
                        "ОКЗ; its control digit may follow: OKZ:2512.1), NCO-2015:2512.0204; «same» only within one "
                        "system, never converted")
    q.add_argument("--unit", choices=("hour", "day", "week", "month", "year", "project"), help="the rate measured")
    q.add_argument("--pay", metavar="PARTS", help="the pay parts: base, bonus, commission, stock, benefits, total, "
                                                  "profit, rent, royalty (a comma list)")
    q.add_argument("--basis", choices=("gross", "net", "ctc"),
                   help="a salary side: the pay before tax (gross), after it (net) or an Indian cost to company (ctc), "
                        "as the row, the column header or the note says it")
    q.add_argument("--period", metavar="YEARS", help="the period the figure is for, as the publisher labels it: 2024, "
                                                     "2022-2024, a fiscal year 2023-24, October 2023, July 2023 - June "
                                                     "2024 (--side context: 2016-09, 2016-01..2016-06)")
    q.add_argument("--prospective", action="store_true", help="a salary offered (a contract, a job offer)")
    q.add_argument("--place", metavar="WORDS", help="where: a country, a state, an area, «national»")
    q.add_argument("--currency", metavar="CODE", help="ISO code: USD, EUR, INR (any other code: its three letters)")
    q.add_argument("--statistic", metavar="STAT", help="a benchmark's statistic: mean, median, percentile-N, range, "
                                                       "top, single")
    q.add_argument("--source-kind", dest="source_kind",
                   choices=("government", "survey", "user-reported", "employer", "contract", "pay-record", "audit",
                            "analytics", "panel", "ranking", "publisher"),
                   help="what kind of source the figure comes from (a salary side: government ... pay-record; an "
                        "outlet's figure: audit, analytics, panel, ranking, government, publisher, survey)")
    # K382c: a wage table prints the figure in a row, its statistic in a column header, the period and place in a
    # title, the top-coding in a footnote - each a slice of the SAME file as the row (--from / --to)
    for role, what in (("title", "the table's title - held: period, place, currency"),
                       ("header", "the figure's ONE column header - held: statistic, unit, currency"),
                       ("note", "a footnote or the publisher's definition - held: pay parts, the bound, currency")):
        q.add_argument("--%s-from" % role, dest="%s_from" % role, metavar="WORDS",
                       help="a salary side: the opening words of %s" % what)
        q.add_argument("--%s-to" % role, dest="%s_to" % role, metavar="WORDS", help="its closing words")
        q.add_argument("--%s-to-nth" % role, dest="%s_to_nth" % role, type=int, metavar="N",
                       help="which occurrence of --%s-to after --%s-from (when it repeats)" % (role, role))
        q.add_argument("--%s-cell" % role, dest="%s_cell" % role, metavar="SHEET!A1",
                       help="with --cell: the workbook cell of %s%s" % (what.split(" - ")[0], " (in the figure's "
                                                                       "column)" if role == "header" else ""))
    q.add_argument("--bound", choices=("at-least",), help="a salary side: the publisher prints the figure as a lower "
                                                          "bound («equal to or greater than»); absent = exact")
    # K377: a criterion's evidence slot, its attributes from the category's data
    q.add_argument("--slot", metavar="CRIT/SLOT", help="the evidence slot(s) it holds, e.g. awards/award (a comma "
                                                       "list when one passage serves several); `krokai agents "
                                                       "--petition <category> --criterion <id>` prints each slot's "
                                                       "command")
    q.add_argument("--set", action="append", metavar="KEY=VALUE", help="--slot: one value of the slot, as the copy "
                                                                       "prints it (repeat it: --set \"date=2019-05-02\")")
    q.add_argument("--for", dest="for_", metavar="F-N", action="append",   # K439c2: repeatable, never last-one-wins
                   help="--slot of a companion bound by fact: the anchor fact(s) it serves (F-007, a comma list; "
                        "repeat it for more)")
    q.add_argument("--category", metavar="ID", help="--slot: the petition category when the matter has no petition "
                                                    "workspace (`krokai petition init <category>`)")
    # K391c: a client data card field's value - a span INSIDE the slice, located by its own anchors, never typed
    q.add_argument("--card", metavar="FIELD", help="the client data card field this passage gives a value: "
                                                   "name-family, birth-date, passport-1-number, work-1-start ... "
                                                   "(`krokai card --fields`)")
    q.add_argument("--card-from", dest="card_from", metavar="WORDS",
                   help="--card: the value's words inside the slice (alone: the whole value, standing once in it)")
    q.add_argument("--card-to", dest="card_to", metavar="WORDS",
                   help="--card: the value's LAST words, searched after --card-from")
    q.add_argument("--card-to-nth", dest="card_to_nth", type=int, metavar="N",
                   help="--card: when --card-to repeats after --card-from: which occurrence (1-based)")
    q.add_argument("--card-zone", dest="card_zone", choices=("viz", "mrz"),
                   help="--card: the zone of a passport the words stand in - the visual zone or the machine-readable "
                        "lines; one document either way")
    q.add_argument("--card-person", dest="card_person", metavar="KEY",
                   help="--card: whose value it is - client (the default), spouse, child-<n> (the questionnaire's "
                        "child entry n); a person key says which block it belongs to, never who files")
    q.add_argument("--apply", action="store_true", help="write; without it: a full dry-run")
    q.set_defaults(fn=cmd_facts_add)
    # K119b: an outside extractor's table (a notebook tool's report exported to a sheet, a chat model's table)
    q = bank_common(fsub.add_parser(
        "import", help="an outside extractor's table of facts (.csv / .tsv / .xlsx / .json / a markdown table): each "
                       "row located in its exhibit and SLICED by krokai - never the row's words, never its fact. "
                       "Dry-run unless --apply"))
    q.add_argument("table", help="the table file")
    q.add_argument("--sheet", help="an .xlsx sheet, by name or number (default: the first)")
    q.add_argument("--quote-col", dest="quote_col", metavar="HEADER", help="the quotation column (its header or number)")
    q.add_argument("--source-col", dest="source_col", metavar="HEADER", help="the column naming the exhibit file")
    q.add_argument("--page-col", dest="page_col", metavar="HEADER", help="the page column")
    q.add_argument("--fact-col", dest="fact_col", metavar="HEADER", help="the fact column (never banked)")
    q.add_argument("--exhibit", help="every row cites this exhibit (a table with no source column)")
    q.add_argument("--all-omissions", dest="all_omissions", action="store_true",
                   help="list every line of both omission lists - the dated sentences no imported row covers, and the "
                        "undated ones that name the beneficiary, say he / she, speak in the first person or give an "
                        "opinion (default: 5 per exhibit + the count)")
    q.add_argument("--strict", action="store_true", help="exit 1 when any row was not imported")
    q.add_argument("--apply", action="store_true", help="write the rows krokai sliced; without it: a full dry-run")
    q.set_defaults(fn=cmd_facts_import)

    # K374: the evidence manifest - where each evidence file came from and what its bytes were when it arrived
    p = common(sub.add_parser(
        "evidence", help="the evidence intake record (.krokai/evidence.jsonl): each file's sha256, origin and date "
                         "received; alone it re-hashes every recorded file - a changed or vanished original reads red"))
    p.add_argument("--json", action="store_true", help="print the status as JSON (the dict `check` keeps in result.json)")
    p.set_defaults(fn=cmd_evidence)
    esub = p.add_subparsers(dest="evidence_cmd")
    q = bank_common(esub.add_parser(
        "add", help="take files in: sha256, size, origin, the day received - a folder is walked. Files only under an "
                    "exhibits folder (casefile.json «exhibits»). Dry-run unless --apply"))
    q.add_argument("paths", nargs="+", metavar="PATH", help="evidence files or folders")
    from .evidence import ORIGIN_WORDS                     # K418: one line per word, the words `evidence add` prints
    q.add_argument("--origin", choices=tuple(w for w, _what in ORIGIN_WORDS),
                   help="who handed you the FILE - not who wrote the document, and not the folder it is filed in: %s. "
                        "Required for a file new to the record"
                        % "; ".join("%s = %s" % (w, what) for w, what in ORIGIN_WORDS))
    q.add_argument("--exhibit", metavar="ID",
                   help="the exhibit id the petition cites this ONE file by (A-1, B-12, 12) - recorded on its intake "
                        "line, or given to a recorded file later; «none» takes a recorded id away. Every command that "
                        "reads exhibit ids then finds the file whatever its name (K403)")
    q.add_argument("--received", metavar="YYYY-MM-DD", help="the day it came in, when you know it - never guessed")
    q.add_argument("--language", metavar="CODE",
                   help="the language of each ORIGINAL named (a folder too), as a person READ it on the page - en, es, "
                        "ru; ru,en for a document in two languages; zxx for a file with no words. Recorded on its "
                        "intake line, or as a line of its own for a file recorded already (K378d). Any code but en asks "
                        "for a translation (8 C.F.R. § 103.2(b)(3)); en on a text whose letters are mostly not Latin is "
                        "named, never closes it")
    q.add_argument("--source", metavar="TEXT", help="how it came, e.g. «client e-mail of 2026-12-01»")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_evidence)
    q = bank_common(esub.add_parser(
        "derive", help="record a file made from a recorded one (OCR layer, labelled copy, translation, redaction, "
                       "excerpt, a file unpacked from an archive): it names its original's sha256. Dry-run unless "
                       "--apply"))
    q.add_argument("path", help="the derived file")
    q.add_argument("--from", dest="original", required=True, metavar="ORIGINAL", help="the recorded original")
    from .evidence import KINDS as _DERIVED_KINDS
    q.add_argument("--kind", required=True, choices=_DERIVED_KINDS,
                   help="unpacked: a file taken out of an archive the record holds (the .zip a publisher's «XLSX» link "
                        "serves) - a zip member is checked by its bytes; a RAR or a 7z is named «not verified» (K382e2)")
    q.add_argument("--language", help="translation: the ORIGINAL's language - the one it is translated FROM, e.g. ru; "
                                      "taken from the original's stated language when one was stated (K378d)")
    q.add_argument("--certificate", metavar="FILE", help="translation: the translator's certificate file («none» with "
                                                         "--re-record: record it without the certificate its line named)")
    q.add_argument("--certificate-pages", metavar="PAGES", help="translation: the certificate's pages when it stands "
                   "inside the translation's PDF - N, N-M, N-last or last (required then)")
    q.add_argument("--scope", choices=("full", "partial"), help="translation: a person's statement of what it covers - "
                   "full, or partial (then --omitted). Not given: «scope not stated», never read as full (K378f)")
    q.add_argument("--omitted", metavar="WORDS", help="translation, --scope partial: what it leaves out, in a few words "
                                                      "(e.g. «pages 3-4, the stamps»)")
    q.add_argument("--method", choices=("machine", "machine-revised", "human"), help="translation: a person's statement "
                   "of how it was made - by a machine no person revised, by a machine a person revised, or by a person. "
                   "Not given: «method not stated», never read as a person's. Who translated is not recorded (K378f)")
    q.add_argument("--re-record", action="store_true", help="the file (or its certificate) is recorded already - a "
                   "translation taken in with `evidence add`, or a derive line to write again: record the removal of "
                   "its line and then this derive line; the file stays where it is (K378e). The same bytes keep the "
                   "scope, method and certificate their line stated unless given anew; other bytes keep none (K378f)")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_evidence)
    q = bank_common(esub.add_parser(
        "delete", help="record that a recorded file was removed, and why - krokai never deletes evidence: remove the "
                       "file first. Dry-run unless --apply"))
    q.add_argument("path", help="the recorded file, as it stood")
    q.add_argument("--why", required=True, help="why it left the evidence")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_evidence)
    q = bank_common(esub.add_parser(
        "text", help="the client's documents as krokai reads their text (K392): the picture pages and image files, a "
                     "text layer that reads as Latin look-alikes of another script (a Cyrillic page OCRed in Latin "
                     "shapes), the originals not in a Latin script with no translation in the record - each line says "
                     "who looks next; and the text copies in .krokai/twins/ (krokai's own, never evidence or a source), "
                     "red when the document changed or the copy was edited"))
    q.add_argument("--build", action="store_true", help="write the missing and red text copies, remove the orphans")
    q.add_argument("--json", action="store_true", help="print the report as JSON (schema krokai-evidence-text/1)")
    q.set_defaults(fn=cmd_evidence)

    # K380c: the support-letters register - what a PERSON states about each support letter, sliced from its file
    from .letter_register import CV_WORDS, KINDS
    p = common(sub.add_parser(
        "letters", help="the support-letters register (.krokai/letters.jsonl): what a PERSON states about each support "
                        "letter - its kind, each signer's printed name and position, the letter's own words on its "
                        "writer's relation, a CV, the date it prints - sliced from the letter's file, never typed; alone "
                        "it lists each entry, the letters named elsewhere but not registered, and the exclusions; `tie` "
                        "records how a signer is tied to the client on a banked fact, set beside the name leads krokai "
                        "finds; `krokai letters <id>` shows one entry; a statement whose file changed since is named; "
                        "--via / --drafted-by record how a letter came and who drafted it, and `link` ties the request "
                        "sent to the signer, the signer's reply or an e-signature certificate to it - each printed beside "
                        "the evidence record's origin, never merged with it. Presence, never adequacy"))
    p.add_argument("--history", action="store_true",
                   help="every line of the register, numbered, with who stated it, when, and whether it still holds")
    p.set_defaults(fn=cmd_letters)
    lrsub = p.add_subparsers(dest="letters_cmd")
    # K380d2: one entry - `krokai letters A-2` is read as `krokai letters show A-2` (`_letters_id_form`)
    q = bank_common(lrsub.add_parser(
        "show", help="one entry - its signers, ties, leads and changed files, no candidate list (`krokai letters <id>` "
                     "says the same); --history adds every line about it"))
    q.add_argument("exhibit", metavar="ID", help="the letter's exhibit id (A-2)")
    q.add_argument("--history", action="store_true", default=argparse.SUPPRESS,
                   help="every line about the entry, numbered, with who stated it, when, and whether it still holds")
    q.set_defaults(fn=cmd_letters)
    q = bank_common(lrsub.add_parser(
        "add", help="register a support letter, or add statements about it: each slice taken from the file between "
                    "your anchors (a single --X-from alone: words that stand once). Dry-run unless --apply"))
    q.add_argument("exhibit", metavar="ID", help="the letter's exhibit id (A-4)")
    q.add_argument("--kind", choices=KINDS, help="what a person reads the document to be (required to register it)")
    q.add_argument("--signer", type=int, default=1, metavar="N", help="which signer the statements are about (1, 2 ...)")
    q.add_argument("--file", metavar="PATH", help="the file to slice from when the exhibit has several (an original and "
                                                 "its translation, an OCR text the evidence record holds)")
    for fld, what in (("name", "the signer's printed name"), ("position", "the signer's position and organisation"),
                      ("relation", "the letter's own words on its writer's relation"),
                      ("date", "the date the letter prints")):
        q.add_argument("--%s-from" % fld, dest="%s_from" % fld, metavar="WORDS", help="%s: its first words" % what)
        q.add_argument("--%s-to" % fld, dest="%s_to" % fld, metavar="WORDS", help="%s: its last words" % what)
    q.add_argument("--no-signature-found", action="store_true",
                   help="a person read the letter and found no signature block")
    q.add_argument("--cv", metavar="ID", help="the signer's CV: an exhibit the evidence record holds, or %s"
                                             % " | ".join(CV_WORDS))
    q.add_argument("--no-date-found", action="store_true", help="a person read the letter and found no date")
    q.add_argument("--date", metavar="YYYY-MM-DD", help="a day typed when no slice is possible (a handwritten date): "
                                                       "printed as resting on your word")
    # K380e (design D7): statements beside the evidence record's --origin / --source, never merged with them
    from .letter_register import DRAFTED, VIA
    q.add_argument("--via", choices=VIA, help="how the letter came to you, as you know it (the evidence record's "
                                              "--origin says who handed you the FILE)")
    q.add_argument("--drafted-by", dest="drafted_by", choices=DRAFTED, help="who drafted the letter, as you know it")
    q.add_argument("--by", metavar="WHO", help="who states this - a name or initials (required)")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_letters)
    q = bank_common(lrsub.add_parser(
        "exclude", help="state that a document named as a letter is not a support statement (the reason stays beside "
                        "every line that still names it). Dry-run unless --apply"))
    q.add_argument("exhibit", metavar="ID")
    q.add_argument("--why", metavar="WORDS", help="what the document is, in your words (required)")
    q.add_argument("--by", metavar="WHO", help="who states this (required)")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_letters)
    q = bank_common(lrsub.add_parser("include", help="take an exclusion back. Dry-run unless --apply"))
    q.add_argument("exhibit", metavar="ID")
    q.add_argument("--by", metavar="WHO", help="who states this (required)")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_letters)
    # K380d: a tie - how a signer is tied to the client, stated by a person on a banked fact (design K380b D5)
    from .letter_register import TIE_KINDS
    q = bank_common(lrsub.add_parser(
        "tie", help="state how a letter's signer is tied to the client (co-author, supervisor, employer ...), anchored "
                    "to a fact of the fact bank - the fact carries the slice. `krokai letters` sets the ties beside the "
                    "name leads krokai finds; a person decides what they mean. Dry-run unless --apply"))
    q.add_argument("exhibit", metavar="ID", help="the registered letter's exhibit id (A-2)")
    q.add_argument("--signer", type=int, default=1, metavar="N", help="which signer (1, 2 ...)")
    q.add_argument("--fact", metavar="F-NNN", required=True, help="the banked fact that shows the tie (F-002)")
    q.add_argument("--kind", choices=TIE_KINDS, required=True, help="what the tie is")
    q.add_argument("--words", metavar="WORDS", help="the tie in your words (required with --kind other) - what "
                                                   "happened, never what it means")
    q.add_argument("--when", metavar="WORDS", help="when, as the record shows it (2019-2021)")
    q.add_argument("--withdraw", action="store_true", help="take a standing tie (this fact and kind) back; needs --why")
    q.add_argument("--why", metavar="WORDS", help="with --withdraw: why it no longer stands")
    q.add_argument("--by", metavar="WHO", help="who states this (required)")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_letters)
    # K380e: a file the evidence record holds, linked to a registered letter (design K380b D7)
    from .letter_register import LINK_ROLES
    q = bank_common(lrsub.add_parser(
        "link", help="link a file the evidence record holds to a registered letter: the request sent to the signer, the "
                     "signer's own reply, an e-signature certificate - listed beside the letter, never read for what it "
                     "says. Dry-run unless --apply"))
    q.add_argument("exhibit", metavar="ID", help="the registered letter's exhibit id (A-2)")
    q.add_argument("--role", choices=LINK_ROLES, required=True, help="what the file is to the letter")
    q.add_argument("--file", metavar="PATH", required=True, help="the file - one the evidence record holds")
    q.add_argument("--signer", type=int, metavar="N", help="which signer it concerns (1, 2 ...); none: the letter")
    q.add_argument("--withdraw", action="store_true", help="take a standing link (this role and file) back; needs --why")
    q.add_argument("--why", metavar="WORDS", help="with --withdraw: why it no longer stands")
    q.add_argument("--by", metavar="WHO", help="who states this (required)")
    q.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_letters)

    # K405d (design K405b D16): the decision register - what a person TOLD krokai; no exit code of check / close / next
    # reads it
    from .decision_register import TYPED_BY
    p = common(sub.add_parser(
        "decide", help="the decision register (.krokai/decisions.jsonl): what a PERSON stated - which criteria the "
                       "petition letter argues (`criteria`), which entries of READING-LIST.md part 2 a person read "
                       "(`read`), each line with who stated it and who typed it; krokai was told and verifies no one, "
                       "and no exit code of check, close or next reads it. Alone: what stands beside what the sections "
                       "argue and the last reading list; --history: every line; --withdraw <line>: a line no longer "
                       "stands. Dry-run unless --apply"))
    p.add_argument("--history", action="store_true", help="every line, numbered: who stated it, who typed it, when, "
                                                          "its reason, whether it holds now")
    p.add_argument("--event", choices=("criteria", "read", "withdraw"), help="with --history: only these lines")
    p.add_argument("--withdraw", type=int, metavar="LINE", help="a criteria or read line no longer stands (needs --why, "
                                                               "--by, --typed-by)")
    p.add_argument("--why", metavar="WORDS", help="with --withdraw: why (20 characters or more); printed by --history "
                                                  "only")
    p.add_argument("--by", metavar="NAME", help="the name or initials of the person who decided - never a role word")
    p.add_argument("--typed-by", dest="typed_by", choices=TYPED_BY, help="who typed this command")
    p.add_argument("--apply", action="store_true", help="write; without it: a dry-run")
    p.set_defaults(fn=cmd_decide)
    dsub = p.add_subparsers(dest="decide_cmd")
    q = bank_common(dsub.add_parser(
        "criteria", help="which criteria the letter argues, as a person stated it: the ids to argue, --not the ids "
                         "stated not to argue (never inferred from the ids left out); per criterion the last line "
                         "holds. Dry-run unless --apply"))
    q.add_argument("ids", nargs="*", metavar="ID", help="the criteria to argue (`krokai petition status` lists the ids)")
    q.add_argument("--not", dest="not_ids", action="append", nargs="+", metavar="ID", default=[],
                   help="criteria stated NOT to argue")
    q.add_argument("--by", metavar="NAME", default=argparse.SUPPRESS,
                   help="the name or initials of the person who decided (required) - never a role word")
    q.add_argument("--typed-by", dest="typed_by", choices=TYPED_BY, default=argparse.SUPPRESS,
                   help="who typed this command (required)")
    q.add_argument("--on", metavar="YYYY-MM-DD", help="the day it was decided, as stated (never after today)")
    q.add_argument("--why", metavar="WORDS", default=argparse.SUPPRESS,
                   help="why - kept, printed by `krokai decide --history` only")
    q.add_argument("--apply", action="store_true", default=argparse.SUPPRESS, help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_decide)
    q = bank_common(dsub.add_parser(
        "read", help="a person read these entries of the LAST check's READING-LIST.md part 2 - the passage against "
                     "the sentence; the next check leaves each out of part 2 while its words (sentence, quotation, "
                     "passage, source) stand. Several explicit ids, never all; part 1 takes none. Dry-run unless "
                     "--apply"))
    q.add_argument("entry_ids", nargs="*", metavar="ID", help="the entry ids part 2 prints in each heading (r-9f2c1a0b)")
    q.add_argument("--by", metavar="NAME", default=argparse.SUPPRESS,
                   help="the name or initials of the person who read them (required) - never a role word")
    q.add_argument("--typed-by", dest="typed_by", choices=TYPED_BY, default=argparse.SUPPRESS,
                   help="who typed this command (required)")
    q.add_argument("--why", metavar="WORDS", default=argparse.SUPPRESS,
                   help="a note - kept, printed by `krokai decide --history` only")
    q.add_argument("--apply", action="store_true", default=argparse.SUPPRESS, help="write; without it: a dry-run")
    q.set_defaults(fn=cmd_decide)

    # K390: the client questionnaire - fixed [answer] / [end] lines per question, who answered per session
    p = common(sub.add_parser(
        "questionnaire", help="the client questionnaire (client/QUESTIONNAIRE.md): `make` writes it for the matter's "
                              "category - base parts + the category's slot questions, each answer between fixed "
                              "[answer] / [end] lines, a session line per conversation (who spoke, who typed, the "
                              "channel, the day); alone or `check`: empty required answers, broken lines, dates it "
                              "cannot read, answers no session gave. It never writes an answer"))
    p.add_argument("--file", metavar="FILE", help="the questionnaire (default: client/QUESTIONNAIRE.md)")
    p.add_argument("--category", metavar="ID", help="read it as this category's (default: its header line)")
    p.add_argument("--json", action="store_true", help="print the report as JSON, the answers and sessions included")
    p.set_defaults(fn=cmd_questionnaire)
    qsub = p.add_subparsers(dest="questionnaire_cmd")
    q = bank_common(qsub.add_parser(
        "make", help="write the questionnaire for a category (refused when the file exists); --update appends the "
                     "question blocks the file lacks and changes none of its lines"))
    q.add_argument("--category", metavar="ID", help="a category id (default: the petition workspace's) - `krokai "
                                                     "library --category` lists them")
    q.add_argument("--file", metavar="FILE", help="where (default: client/QUESTIONNAIRE.md)")
    q.add_argument("--update", action="store_true", help="add the blocks of questions the file lacks, at its end")
    q.set_defaults(fn=cmd_questionnaire)
    q = bank_common(qsub.add_parser(
        "check", help="exit 0 complete, 1 a line or a value to fix, 3 no file, 4 required answers still empty"))
    q.add_argument("--file", metavar="FILE", default=argparse.SUPPRESS, help="the questionnaire")
    q.add_argument("--category", metavar="ID", default=argparse.SUPPRESS, help="read it as this category's")
    q.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="the report as JSON")
    q.set_defaults(fn=cmd_questionnaire)

    # K390b2: the document request list - one block per document, the files a person links, states from the record
    p = common(sub.add_parser(
        "requests", help="the document request list (client/REQUESTS.md): `make` writes one block per document the "
                         "matter's category asks for (the intake kit's documents, then one line per criterion slot); "
                         "a person writes under each the paths of the files received, or none / unavailable / "
                         "not-needed. Alone or `check`: each line's state from the evidence record and the disk - "
                         "missing, linked but not taken in, received, something to finish, a link to fix. It never "
                         "links a file itself"))
    p.add_argument("--file", metavar="FILE", help="the request list (default: client/REQUESTS.md)")
    p.add_argument("--category", metavar="ID", help="read it as this category's (default: its header line)")
    p.add_argument("--json", action="store_true", help="print the report as JSON, one item per line")
    p.set_defaults(fn=cmd_requests)
    rsub = p.add_subparsers(dest="requests_cmd")
    q = bank_common(rsub.add_parser(
        "make", help="write the request list for a category (refused when the file exists); --update appends the "
                     "lines the file lacks and changes none of its lines"))
    q.add_argument("--category", metavar="ID", help="a category id (default: the questionnaire's, then the petition "
                                                     "workspace's) - `krokai library --category` lists them")
    q.add_argument("--file", metavar="FILE", help="where (default: client/REQUESTS.md)")
    q.add_argument("--update", action="store_true", help="add the lines the file lacks, at its end")
    q.set_defaults(fn=cmd_requests)
    q = bank_common(rsub.add_parser(
        "check", help="exit 0 every line closed, 1 a line or a link to fix, 3 no file, 4 lines still open"))
    q.add_argument("--file", metavar="FILE", default=argparse.SUPPRESS, help="the request list")
    q.add_argument("--category", metavar="ID", default=argparse.SUPPRESS, help="read it as this category's")
    q.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="the report as JSON")
    q.set_defaults(fn=cmd_requests)

    # K391c: the client data card - computed on every run from the questionnaire and the fact bank, never stored
    p = common(sub.add_parser(
        "card", help="the client data card: each field of the client's data (names, birth, passports, jobs) with every "
                     "occurrence the matter holds - the questionnaire's answers and the facts bound with `facts add "
                     "--card` - side by side, their relations named; krokai chooses no value. Exit 0 compared, 1 a "
                     "binding to fix, 2 nothing to compare, 3 unreadable, 4 a bound file gone"))
    p.add_argument("--json", action="store_true", help="the card as JSON on stdout (nothing is stored)")
    p.add_argument("--field", metavar="ID", help="one field: name-family, work-1-start (work-start: every job's)")
    p.add_argument("--fields", action="store_true", help="list the card's fields and exit")
    p.add_argument("--person", metavar="KEY", help="K396c: one person's section after the head - client, spouse, "
                                                   "child-<n> (the questionnaire's child entry n); --json holds every "
                                                   "person")
    p.add_argument("--forms", metavar="DIR", help="K391d: also set the boxes of the filled PDF forms in DIR beside "
                   "them, through krokai's map of each form and edition (the I-140 06/07/24: Part 3's name and date of "
                   "birth; the I-765 08/21/25: Part 2's); a form with no map is named «not compared» (exit 4). K396e: "
                   "a filer's form (the I-765) belongs to the person whose folder holds it - DIR/spouse/, DIR/child-1/ "
                   "...; with several persons one outside such a folder is not read (exit 4). An online filing may "
                   "leave no PDF to read")
    for stray in ("value", "set", "correct", "canonical", "spelling"):   # K391b D14: no route for a typed value
        p.add_argument("--" + stray, dest="stray_" + stray, nargs="?", const="", default=None, help=argparse.SUPPRESS)
    p.set_defaults(fn=cmd_card)

    # K375: a third-party web page kept as served, with its provenance
    p = common(sub.add_parser(
        "capture", help="network: keep a web page as the server sent it under an exhibits folder (default: its "
                        "third-party layer) and record it in the evidence manifest - the address, redirects, HTTP "
                        "status, time, sha256, title and the dates the page's markup states; robots.txt first, "
                        "paced per host. Proves «the page said X at time T», nothing more"))
    p.add_argument("urls", nargs="*", metavar="URL", help="the page's address (http:// or https://)")
    p.add_argument("--filing-copy", metavar="SAVED_PAGE",
                   help="make the filing copy of a page captured before: a PDF with its web address and the time it "
                        "was read on every page, printed by this machine's Edge / Chrome (no address with it)")
    p.add_argument("--no-filing-copy", action="store_true",
                   help="keep the page only - no filing copy (make it later with --filing-copy)")
    p.add_argument("--to", metavar="FOLDER", help="a folder under an exhibits folder (default: <exhibits>/third-party)")
    p.add_argument("--timeout", type=float, default=45, help="seconds to wait for each answer (default 45)")
    p.add_argument("--keep-short", action="store_true",
                   help="keep ONE page whose answer holds fewer than 200 characters of text - only after you compared "
                        "these bytes with the page in a browser; the record says it was kept on your word")
    p.set_defaults(fn=cmd_capture)

    p = common(sub.add_parser(
        "notice", help="a received USCIS notice (an RFE, a NOID) read as it prints: the lines that state its response "
                       "date, its own date and how it was served, the forms and authorities it names, each with its "
                       "page, and the pages krokai could not read - lines to read on the page, never a computed date; "
                       "writes nothing. `notice add <file>` takes it into the evidence record and the notices register "
                       "(its kind as a person states it); `notice declare N1` records its due line, notice date, "
                       "service line and request items as slices of its own text (dry-run unless --apply); `notice N1` "
                       "reads the declared state (exit 0: read whole, unchanged, due line, date and an item declared); "
                       "`notice` alone lists the notices"))
    p.add_argument("words", nargs="*", metavar="file | N1 | add <file> | declare N1",
                   help="the notice's file (keep each received notice in notices/ at the matter root), a notice's id, "
                        "or add / declare and its argument")
    p.add_argument("--json", action="store_true", help="the reading as JSON («schema» 1, «exit»)")
    p.add_argument("--kind", choices=("rfe", "noid", "noir", "noit", "denial", "other"),
                   help="add: the notice's kind as a person reads it on its title - krokai never infers it")
    p.add_argument("--origin", help="add: who handed the FILE in - client | third-party | agent | unknown")
    p.add_argument("--received", metavar="YYYY-MM-DD", help="add: the day the file came in (never guessed)")
    p.add_argument("--by", metavar="NAME", help="add / declare: the name or initials of the person who states it "
                                                "(required) - never a role word")
    p.add_argument("--form", action="append", metavar="I-140",
                   help="add: a form the notice concerns, as a person reads it (repeat for each)")
    p.add_argument("--follows", metavar="N1", help="add: the notice this one follows (a NOID after an RFE)")
    p.add_argument("--copy-of", dest="copy_of", metavar="N1",
                   help="add: this file is another copy of notice N1 (the account PDF and a scan of the paper one)")
    p.add_argument("--what", choices=("due", "date", "service", "item"),
                   help="declare: the due line, the notice date, the service line or one request item")
    p.add_argument("--from", dest="from_", metavar="WORDS", help="declare: the opening words, as the notice prints them")
    p.add_argument("--to", metavar="WORDS", help="declare: the closing words (leave out when --from's words stand once)")
    p.add_argument("--file", help="declare: which of the notice's files to slice from (default: the first taken in)")
    p.add_argument("--withdraw", metavar="I1", help="declare: an item that does not stand (with --why)")
    p.add_argument("--why", help="declare --withdraw: why, in at least 20 characters")
    p.add_argument("--read-on-image", dest="read_on_image", action="store_true",
                   help="declare: the person read these words on the page image (a slice from an OCR layer)")
    p.add_argument("--apply", action="store_true", help="add / declare: write (dry-run without it)")
    p.set_defaults(fn=cmd_notice)

    p = common(sub.add_parser(
        "appendix",
        help="build the legal appendix from banked entries with FRESH verification"))
    p.add_argument("banks", nargs="*", metavar="BANK",
                   help="bank file(s); default: the matter's own bank")
    p.add_argument("--side", choices=("pro", "con", "any"), default="pro",
                   help="which side to include (default: pro - the appendix that goes in the "
                        "filing). Use 'con' only for internal review documents you label as "
                        "such; 'any' is deliberately not the default")
    p.add_argument("--out", "-o", help="write the appendix to this file (default: stdout)")
    p.add_argument("--json", action="store_true",
                   help="also print the build stats as JSON (for a hook or CI)")
    p.add_argument("--strict", action="store_true",
                   help="exit non-zero (1) when any entry was excluded by fresh verification")
    p.set_defaults(fn=cmd_appendix)

    p = common(sub.add_parser(
        "fetch-precedent",
        help="download a court decision AND prove it names the party, subject and court"))
    p.add_argument("url", help="URL of the decision (PDF, HTML - anything read_any can read)")
    p.add_argument("--party", required=True, metavar="TEXT",
                   help="the applicant/petitioner name as the decision's caption prints it, or a "
                        "distinctive fragment of it (a bare surname collides between cases); not the "
                        "citation - a decision prints its caption and its citation apart")
    p.add_argument("--subject", required=True, metavar="TEXT",
                   help="the legal issue the opinion decides (e.g. 'adjustment of status')")
    p.add_argument("--court", required=True, metavar="TEXT",
                   help="the deciding body as the decision prints it: 'Decided by Board' (I&N Dec. "
                        "volumes 8-22 print no 'BIA' of their own), 'BIA', 'AAO', 'Ninth Circuit'")
    p.add_argument("--into", metavar="DIR",
                   help="destination folder for successful writes (default: the matter's first «sources» "
                        "folder, law/ - where `check` reads; a folder outside «sources» is named as such)")
    p.add_argument("--allow-unknown-source", action="store_true",
                   help="the host is not on any list this tool knows; you have looked at it")
    p.add_argument("--timeout", type=int, default=45)
    p.set_defaults(fn=cmd_fetch_precedent)

    p = common(sub.add_parser(
        "fetch-aao",
        help="download an AAO non-precedent decision by its uscis.gov file id AND prove page 1 prints its date "
             "and category"))
    p.add_argument("id", help="the decision's file id as uscis.gov names the PDF, e.g. OCT282099_05B2203")
    p.add_argument("--into", metavar="DIR",
                   help="destination folder (default: the matter's first «sources» folder, law/)")
    p.add_argument("--timeout", type=int, default=45)
    p.set_defaults(fn=cmd_fetch_aao)

    p = sub.add_parser("aao", help="AAO non-precedent decisions: `aao find` - their uscis.gov file ids by criterion, "
                                   "from the index krokai ships (offline)")
    p.set_defaults(fn=cmd_aao)
    asub = p.add_subparsers(dest="aao_cmd")
    q = common(asub.add_parser(
        "find", help="the file ids of AAO non-precedent decisions whose row in the shipped ImmigrationReason index "
                     "names the criteria, newest first, each with its `krokai fetch-aao` line - never a finding, text "
                     "or date of the source. Offline"))
    q.add_argument("category", nargs="?", default="", metavar="CATEGORY",
                   help="eb1a or eb2-niw (the ids `krokai library --category` lists; EB-1B and O-1 are not in it)")
    q.add_argument("criterion", nargs="*", metavar="CRITERION",
                   help="criterion ids as `krokai petition choose` takes them - several: the rows naming all of "
                        "them; none: the category's ids with the number of rows naming each")
    q.add_argument("--since", type=int, metavar="YEAR", help="only file ids dated this year or later")
    q.add_argument("--until", type=int, metavar="YEAR", help="only file ids dated this year or earlier")
    q.add_argument("--limit", type=int, default=20, metavar="N", help="how many to print, newest first (default 20)")
    q.add_argument("--all", dest="show_all", action="store_true", help="print every one")
    q.set_defaults(fn=cmd_aao)

    p = common(sub.add_parser("sidecar", help="extract PDF text next to each PDF so grep sees it"))
    p.add_argument("--force", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_sidecar)

    p = common(sub.add_parser("library", help="what is downloaded, what is unindexed"))
    p.add_argument("--recipes", action="store_true", help="print the retrieval recipes")
    p.add_argument("--bank", action="store_true",
                   help="also print the corpus <-> bank inventory: what is downloaded and "
                        "not analysed, and what is banked but has no file")
    p.add_argument("--suggest-fetches", dest="suggest_fetches", action="store_true",
                   help="for every banked entry with no file on disk, print the ready-to-run "
                        "download command. Implies --bank")
    p.add_argument("--refresh", action="store_true",
                   help="network, opt-in: download again every law file the register has a download "
                        "record for (robots.txt first, paced per host) and name which have a newer "
                        "edition at the publisher, which URLs are dead or refused, and what was not "
                        "checked. Report only")
    p.add_argument("--apply", action="store_true",
                   help="with --refresh: take each new edition in through intake (its revision "
                        "report; the old edition is kept and marked SUPERSEDED) and record the check "
                        "on the unchanged files")
    p.add_argument("--category", nargs="?", const="", default=None, metavar="ID",
                   help="the petition categories (EB-1A, EB-1B, EB-2 NIW, O-1A, O-1B): alone, the list; with an id, "
                        "every address of the law that category rests on, checked against your own copies (exit 1 "
                        "when one is absent); with --suggest-fetches, the downloads it needs")
    p.set_defaults(fn=cmd_library)

    p = common(sub.add_parser(
        "dates", help="when each law file was downloaded, what its publisher dates it, when it was last confirmed at "
                      "the publisher, newer editions, the web research log; with a draft, its «law as of». Offline"))
    p.add_argument("drafts", nargs="*", metavar="DRAFT",
                   help="a draft the last `krokai check` read: its «law as of», the oldest «confirmed» day of the law "
                        "files behind its quotations and CFR citations")
    p.add_argument("--all", dest="show_all", action="store_true",
                   help="list every law file (default: the 50 with the oldest «confirmed» day)")
    p.set_defaults(fn=cmd_dates)

    p = common(sub.add_parser(
        "research", help="the research log: when the web was searched for what law, where, what was found and saved - "
                         "the tool stamps the time"))
    p.add_argument("--find", default="", metavar="WORDS", help="only the entries holding all these words")
    p.set_defaults(fn=cmd_research)
    rsub = p.add_subparsers(dest="research_cmd")
    q = bank_common(rsub.add_parser(
        "add", help="record ONE web search for law or decisions; the time (UTC) is the tool's, the words are yours. "
                    "Log the law searched, never the client's facts"))
    q.add_argument("searched", metavar="SEARCHED", help="what was searched, as typed (a query, a page, a list)")
    q.add_argument("--where", required=True, help="the site, tool or list searched, e.g. «uscis.gov AAO EB-1A list»")
    q.add_argument("--found", required=True,
                   help="what was found - «nothing new» is a finding and worth its date")
    q.add_argument("--saved", nargs="*", default=[], metavar="FILE", help="the files saved from it, if any")
    q.add_argument("--topic", default="", help="the criterion or question it served, e.g. «EB-1A judging»")
    q.set_defaults(fn=cmd_research_add)

    p = common(sub.add_parser(
        "petition", help="a petition letter kept as section files that declare the criteria they argue: init, split, "
                         "choose, confirm, status, assemble"))
    p.set_defaults(fn=cmd_petition)
    psub = p.add_subparsers(dest="petition_cmd")
    q = bank_common(psub.add_parser(
        "split", help="cut an existing letter at the starts of chosen lines into section files + the manifest; the "
                      "letter stays where it is and becomes the workspace's assembled letter"))
    q.add_argument("letter", metavar="LETTER", help="the letter, a .md or .txt file inside this matter")
    q.add_argument("--at", nargs="+", type=int, required=True, metavar="LINE",
                   help="the line numbers (1 = the first line) where a new section begins")
    q.set_defaults(fn=cmd_petition_split)
    q = bank_common(psub.add_parser(
        "assemble", help="join the sections' text in the manifest's order, nothing added between them, into the letter "
                         "- refused (nothing written) on a section without a final line break, a footnote label "
                         "defined twice, a letter changed since the last assembly, a section missing or not in the order"))
    q.set_defaults(fn=cmd_petition_assemble)
    q = bank_common(psub.add_parser(
        "init", help="start a workspace for a petition category (every criterion a candidate, no section yet), or set "
                     "the category of a workspace `split` made"))
    q.add_argument("category", metavar="CATEGORY", help="a category id - `krokai library --category` lists them")
    q.set_defaults(fn=cmd_petition_init)
    q = bank_common(psub.add_parser(
        "choose", help="declare that a section argues a criterion on evidence the matter holds - a new section file, "
                       "or --section an existing one; nothing is written when any id is unknown"))
    q.add_argument("criterion", metavar="CRITERION", help="a criterion id of the category (`krokai petition status`)")
    q.add_argument("--evidence", nargs="+", required=True, metavar="ID",
                   help="exhibit ids (a file under «exhibits» carries each) or fact ids of the fact bank")
    q.add_argument("--section", metavar="FILE", help="an existing section of the manifest's order (a split letter)")
    q.add_argument("--rule", nargs="+", metavar="BANK_ID", help="bank entry ids its rule rests on, beyond the "
                                                                "entries banked at the criterion's own address")
    q.add_argument("--route", action="append", metavar="ROUTE",
                   help="the base only (EB-2 NIW): the route the section argues - degree, bachelor-five-years or "
                        "exceptional-ability (8 C.F.R. § 204.5(k)(3)); give it twice for routes argued in the alternative")
    q.set_defaults(fn=cmd_petition_choose)
    q = bank_common(psub.add_parser(
        "confirm", help="record that a section's «summary:» says what it argues now; with --from, that it is written "
                        "from those sections' summaries as they stand now (status names either once it changes)"))
    q.add_argument("section", metavar="SECTION", help="a section file of the manifest's order")
    q.add_argument("--from", dest="from_", nargs="+", metavar="SECTION",
                   help="the sections this one is written from (a holistic section: final merits, a conclusion)")
    q.set_defaults(fn=cmd_petition_confirm)
    q = bank_common(psub.add_parser(
        "status", help="per criterion: argued or a candidate, the sections, the evidence, the rule's bank entries; "
                       "with a criterion, the rule's words from the bank or how to bank them"))
    q.add_argument("criterion", nargs="?", metavar="CRITERION", help="one criterion id")
    q.set_defaults(fn=cmd_petition_status)
    q = bank_common(psub.add_parser(
        "map", help="every criterion and prong of the category in one view: the facts that hold each slot, the "
                    "companions still empty, the questionnaire's answer, the request list's line (a person's none / "
                    "unavailable / not-needed with «by:») - presence, never a verdict or a count toward the threshold; "
                    "exit 0 once it ran"))
    q.add_argument("--category", metavar="ID", help="the category to map (default: the petition workspace's, then the "
                                                    "questionnaire's, then the request list's) - another category's "
                                                    "map reads the same facts")
    q.add_argument("--json", action="store_true",
                   help="the whole map as JSON - its «schema» number and reference (`krokai agents --map-json`)")
    q.set_defaults(fn=cmd_petition_map)
    q = bank_common(psub.add_parser(
        "index", help="a DRAFT exhibit index from the sections' evidence blocks: one heading per criterion (its label "
                      "and address), one row per declared exhibit reading (pending) - only where no filed document "
                      "holds an exhibit list, never over a file, no description written; the leads on the console. "
                      "Dry run unless --apply"))
    q.add_argument("--apply", action="store_true", help="write <category>-exhibit-index.md in the workspace folder")
    q.set_defaults(fn=cmd_petition_index)

    p = common(sub.add_parser(
        "coverage",
        help="bank <-> draft coverage: mines, unapplied entries, paraphrases, missing pieces"))
    p.add_argument("drafts", nargs="+", metavar="DRAFT",
                   help="the draft file(s) whose citations get checked against the bank")
    p.add_argument("--json", action="store_true",
                   help="print the report as JSON as well (for a hook or CI)")
    p.add_argument("--strict", action="store_true",
                   help="exit non-zero on findings: 5 for mines/paraphrases, 1 for unapplied/"
                        "missing-pieces only (a draft that cannot be read exits 3 with or without it)")
    p.set_defaults(fn=cmd_coverage)

    p = common(sub.add_parser(
        "fetch", help="download the text of a law into the inbox - no model in the path"))
    p.add_argument("url")
    p.add_argument("--allow-unknown-source", action="store_true",
                   help="the host is not on any list this tool knows; you have looked at it")
    p.add_argument("--timeout", type=int, default=45)
    p.set_defaults(fn=cmd_fetch)

    p = common(sub.add_parser(
        "intake", help="move the inbox into the library, detecting revisions"))
    p.add_argument("--address", help='the citation this file IS, e.g. "8 CFR 245.1"')
    p.add_argument("--into", help="library folder (default: the first source_dir)")
    p.add_argument("--allow-low-overlap", action="store_true",
                   help="the new file shares little text with the address's current edition and you "
                        "have read both: it IS the new edition (K026; refused without this)")
    from .dates import HOW
    p.add_argument("--existing", nargs="+", metavar="PATH",
                   help="K417: law files ALREADY in the sources folders, never downloaded by krokai - a file or a "
                        "folder: state how each one's text got here (--how). The inbox is not read; nothing is moved, "
                        "renamed, indexed or downloaded, and no download day is written - `krokai dates` and `check "
                        "--filing` show the file as «stated», never as downloaded. Dry run unless --apply")
    p.add_argument("--how", choices=[w for w, _d in HOW],
                   help="with --existing, how the file's TEXT was made (not who wrote the law): "
                        + "; ".join("%s - %s" % wd for wd in HOW)
                        + ". A file nobody can account for is not stated; a text a language model wrote or retyped "
                          "is not a source")
    p.add_argument("--source", metavar="URL",
                   help="with --existing, the address the document was taken from (default: the file's own first "
                        "lines «SOURCE: https://...» or «URL: https://...», when it has one)")
    p.add_argument("--apply", action="store_true", help="with --existing, write the statements")
    p.set_defaults(fn=cmd_intake)

    p = common(sub.add_parser("mutate", help="regression bank: how often does it say clean wrongly"))
    p.add_argument("--report", help="reuse a previous report directory instead of re-scanning")
    p.add_argument("--limit", type=int, default=60)
    p.add_argument("--strict", action="store_true")
    p.set_defaults(fn=cmd_mutate)

    p = sub.add_parser("gate", help="outbound check for secrets and personal data")
    p.add_argument("files", nargs="*")
    p.add_argument("--allow-pii", action="store_true")
    p.add_argument("--self-test", action="store_true")
    p.set_defaults(fn=cmd_gate)

    p = sub.add_parser("brief", help="build a review brief carrying the citation rules")
    p.add_argument("question", nargs="?", default="")
    p.add_argument("--file", help="read the question from a file")
    p.add_argument("--material", help="embed source material")
    p.add_argument("--marker", default="REVIEW-COMPLETE")
    p.add_argument("--no-tools", action="store_true", help="the reviewer has no web access")
    p.add_argument("--canary", action="store_true")
    p.add_argument("--system", help="also write the research system prompt here")
    p.add_argument("--out")
    p.add_argument("--strict", action="store_true")
    p.set_defaults(fn=cmd_brief)

    p = common(sub.add_parser(
        "review", help="prepare a brief for outside reviewers and AUDIT their quotations"))
    p.add_argument("question", nargs="?", default="")
    p.add_argument("--file")
    p.add_argument("--material")
    p.add_argument("--out")
    p.add_argument("--marker", default="REVIEW-COMPLETE")
    p.add_argument("--no-tools", action="store_true")
    p.add_argument("--canary", action="store_true")
    p.add_argument("--allow-pii", action="store_true")
    p.add_argument("--prepare-only", action="store_true", help="build and gate, send nothing")
    p.add_argument("--dry-run", action="store_true",
                   help="resolve and print the whole plan, spend nothing. A complete preflight.")
    p.add_argument("--channels", action="store_true",
                   help="list every channel, including the ones switched off, and why")
    p.add_argument("--registry", help="a channels.json other than the one next to your casefile")
    p.add_argument("--only", nargs="*", help="run only these channels")
    p.add_argument("--skip", nargs="*", help="run everything except these")
    p.add_argument("--no-harness", action="store_true",
                   help="ignore an installed harness and use the built-in transports")
    p.add_argument("--harness", help="path to a review harness (or set KROKAI_REVIEW_HARNESS)")
    p.add_argument("--harness-args", nargs="*")
    p.add_argument("--audit", help="skip everything and audit a folder of answers you already have")
    p.set_defaults(fn=cmd_review)

    p = common(sub.add_parser("close", help="mechanical end-of-round checks"))
    p.add_argument("--filing", action="store_true",
                   help="[9] reads the last check's FILING decision and gates on it (so does casefile.json "
                        "\"decision_profile\": \"filing\", or a last check run with --filing)")
    p.set_defaults(fn=cmd_close)

    p = common(sub.add_parser("next", help="what to do now in this matter: every `close` step in the order of work "
                                           "(%s), the ones `close --filing` gates on first, with who does each - the "
                                           "client, the attorney, the team or an agent"
                                           % ", ".join(s for s, _t in matter.STAGES)))
    p.add_argument("--json", action="store_true",
                   help="the whole list as JSON - its «schema» number and reference (`krokai agents --next-json`)")
    p.set_defaults(fn=cmd_next)

    p = common(sub.add_parser("doctor", help="what is installed, what is configured, what is missing"))
    p.add_argument("--probe-sites", dest="probe_sites", action="store_true",
                   help="hit the four known-good publisher URLs (govinfo x3 + eCFR API) once "
                        "each and print status codes - the ONLY doctor knob that touches the "
                        "network, opt-in and off by default")
    p.set_defaults(fn=cmd_doctor)

    p = sub.add_parser("keys", help="where API keys go, whether they are set, and how to set one")
    p.add_argument("--setup", action="store_true",
                   help="create the key folder outside your matter, with its warning file")
    p.add_argument("--how", action="store_true",
                   help="print the exact console command for each key that is missing")
    p.add_argument("--registry", help="a channels.json other than the shipped one")
    p.set_defaults(fn=cmd_keys)

    p = sub.add_parser("packs", help="list the citation packs that ship")
    p.set_defaults(fn=cmd_packs)

    p = sub.add_parser("agents", help="print AGENTS.md - the working discipline for an AI "
                                      "assistant using this toolkit")
    p.add_argument("--petition", nargs="?", const="", default=None, metavar="CATEGORY",
                   help="instead, the research protocol for a petition category (EB-1A, EB-1B, EB-2 NIW, "
                        "O-1A, O-1B): which law to fetch, the commands in their order, the mistakes to look "
                        "for in your own draft, when to stop; alone, the list of categories")
    p.add_argument("--criterion", metavar="ID",
                   help="with --petition: the protocol for one criterion (the ids `petition choose` takes)")
    p.add_argument("--result-json", action="store_true",
                   help="instead, what each key of `check`'s result.json means - a JSON Schema document; "
                        "result.json says its own «schema» number, the last run's path stands in "
                        ".krokai/last_check.json «result»")
    p.add_argument("--next-json", action="store_true",
                   help="instead, what each key of `krokai next --json` means - a JSON Schema document")
    p.add_argument("--map-json", action="store_true",
                   help="instead, what each key of `krokai petition map --json` means - a JSON Schema document")
    p.set_defaults(fn=cmd_agents)

    p = sub.add_parser("scan-pdfs",
                       help="find PDFs with broken text layers (PScript5 / Type 3)")
    p.add_argument("directory", help="folder to scan recursively")
    p.add_argument("--skip", nargs="*", default=[], metavar="DIR",
                   help="directory basenames to skip")
    p.set_defaults(fn=cmd_scan_pdfs)

    p = sub.add_parser("fix-pdf",
                       help="repair a broken PScript5/Type 3 PDF via OCR overlay")
    p.add_argument("source", help="path to the broken PDF")
    p.add_argument("--output", "-o", help="output path (default: <source>_fixed.pdf)")
    p.add_argument("--dpi", type=int, default=300, help="render DPI (default: 300)")
    p.set_defaults(fn=cmd_fix_pdf)

    p = sub.add_parser("fix-pdfs",
                       help="scan a folder and repair all broken PDFs in batch")
    p.add_argument("directory", help="folder to scan recursively")
    p.add_argument("--output", "-o", required=True, help="output folder for fixed PDFs")
    p.add_argument("--skip", nargs="*", default=[], metavar="DIR",
                   help="directory basenames to skip")
    p.add_argument("--dpi", type=int, default=300, help="render DPI (default: 300)")
    p.set_defaults(fn=cmd_fix_pdfs)

    p = sub.add_parser("check-exhibits",
                       help="cross-check exhibits/forms in petitions against files on disk")
    p.add_argument("--petition", "-p", nargs="+", default=None,
                   help="petition document(s) or folder(s) to read for exhibit references (default: the matter's "
                        "filed documents - tier A of casefile.json, as `check` reads them)")
    p.add_argument("--exhibits", "-e", nargs="+", default=None,
                   help="exhibit directory(ies) to scan for files (default: casefile.json «exhibits»)")
    p.add_argument("--dir", help="start looking for casefile.json here (default: cwd) - only when --petition or "
                                 "--exhibits is left out")
    p.add_argument("--forms", "-f", nargs="*", default=None,
                   help="form directory(ies) to scan (optional)")
    p.add_argument("--out", help="write the report to this file")
    p.set_defaults(fn=cmd_check_exhibits)

    p = sub.add_parser("dump-forms",
                       help="extract filled AcroForm field values from PDF forms")
    p.add_argument("--dir", "-d", nargs="+", required=True,
                   help="directory(ies) to scan for PDF forms")
    p.add_argument("--out", "-o", help="output directory for per-form dumps and reports")
    p.add_argument("--nonempty", action="store_true",
                   help="only show filled fields, hide blanks")
    p.set_defaults(fn=cmd_dump_forms)

    p = sub.add_parser("selftest", help="behavioural checks; contacts nothing")
    # K402: one suite or a few while you work - a PARTIAL run, never the verdict (exit 4 unless --partial-ok)
    p.add_argument("--only", action="append", metavar="SUBSTRING",
                   help="run only the suites whose name holds it (repeatable); says PARTIAL and exits 4 - not a verdict")
    p.add_argument("--partial-ok", action="store_true", dest="partial_ok",
                   help="with --only: exit 0 when the suites run pass (still PARTIAL)")
    p.add_argument("--list", action="store_true", dest="list_suites",
                   help="print the suites, in the order the full run runs them")
    p.set_defaults(fn=cmd_selftest)

    p = sub.add_parser("install-hooks", help="wire the hooks into a Claude Code settings.json")
    p.add_argument("--scope", choices=["project", "user"], default="project")
    p.add_argument("--dir")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--uninstall", action="store_true")
    p.set_defaults(fn=lambda a: __import__("krokai.install", fromlist=["main"]).main(a))

    # `upgrade` — one subcommand does the update, whichever install layout this copy is in.
    # See krokai/upgrade.py for the reasoning; the assistant-facing brief lives in
    # INSTALL-FOR-AI.md under "Updating".
    p = sub.add_parser("upgrade", help="update THIS install of krokai to the latest release")
    p.add_argument("--dry-run", action="store_true",
                   help="print what WOULD run and detect the install layout; change nothing")
    p.add_argument("--skip-hooks", action="store_true",
                   help="do not refresh install-hooks in the current matter after the update")
    p.add_argument("--scope", choices=["project", "user"], default="project",
                   help="hook refresh scope; ignored when --skip-hooks is set")
    p.add_argument("--dir", help="matter root; default: walk up from cwd looking for casefile.json")
    p.set_defaults(fn=lambda a: __import__("krokai.upgrade", fromlist=["cmd_upgrade"]).cmd_upgrade(a))

    ap.description = intro + "\n\n" + matter.help_listing(helps)
    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(_letters_id_form(list(sys.argv[1:] if argv is None else argv)))
    if not getattr(a, "fn", None):
        ap.print_help()
        return 0
    from .fetch import RegistryError
    from . import update_check
    # K114: the daily version check - off in CI, under selftest and with any of its switches; at most
    # one request a day, waited for at most 3 s at the end, one stderr line, never stdout. See
    # update_check.py for what goes over the network and why.
    chk = update_check.start(a)
    try:
        return a.fn(a)
    except RegistryError as exc:
        # K107: the law register exists and cannot be used - every command that grades a quotation
        # or files a law stops before it does. 2 = could not run, as `check` returns when it cannot
        # scan; the message names the file, the reason and the repair.
        print(str(exc), file=sys.stderr)
        return 2
    except held.FileHeld as exc:
        # K107c: a file another program held past held.WAIT, a read-only one, or a folder in the way - the
        # message names the file, what holds it and what to do; never a traceback. 2 = could not run.
        print(exc.message, file=sys.stderr)
        return 2
    finally:
        update_check.finish(chk)


if __name__ == "__main__":
    sys.exit(main())
