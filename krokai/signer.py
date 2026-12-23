# -*- coding: utf-8 -*-
"""K405f (design K405b D15, D19; K197): the signer's page - `reports/check-<stamp>/SIGNER.md`, written by `check` under
the filing profile only, beside REPORT.md, READING-LIST.md and result.json.

🔴 K405 (2026-12-22): the person who signs reads one page, not three files and a `--history` command. What a person
TOLD krokai (which criteria the letter argues, which reading-list entries were read, by whom, typed by whom, how many
seconds apart) stood in the decision register, in REPORT.md «Decision register» and in READING-LIST.md; nothing set it
beside what krokai itself could not check. Nine architecture opinions (private record K405b) shaped the page: at most
60 lines; what was compared first, then this run's decision, what a person must still read, what krokai saw comparing
this check with the last one, what it was told, the register's sha256 and line count, and a fixed last sentence naming
what krokai never checks.

What the page never carries: a signer role (the USCIS requestor's signature and an attorney's review are different acts
- CX41), a reason a person gave (`why` is strategy and work product - D6), a verdict word about a record (approved,
cleared, met - D7), a word on what a count or an interval means (D19). A page that reads like a sign-off invites the
label effect the reading list avoids, and a page that only counts may be skipped: so each count stands with where its
items are listed. It carries the tool-output sentinel at its head - a later check never counts it as the matter's
writing, wherever it lies. Nothing on it moves the decision or the exit code: both are made before it is written, from
the rows alone; and the register is never an input the check record binds (`checkrecord`): binding it would ask for a
new check after every statement, and that check would bind it again (CX42) - `close` names the statements recorded
after the last check instead (`decision_register.after_check_line`)."""
from __future__ import annotations

import hashlib
import io
import os

from . import __version__
from . import decision as decision_mod
from . import decision_register as DR
from . import seen as seen_mod
from . import vanished as V
from .sentinel import SENTINEL

FILE = "SIGNER.md"
MAX_LINES = 60
SHOWN = 5                       # files and register lines named per list; the rest are counted
LAST = ("krokai compared words and bytes. It never checks whether a passage supports the sentence, whether a criterion "
        "is met, which criteria to argue, what a picture shows, or who made a recorded decision - a person does.")
HEADS = ("## What was compared", "## This run's decision - no record moves it", "## What a person must still read",
         "## What krokai saw, comparing this check with the last one", "## What krokai was told")


def console_lines(res):
    """`check`'s line in its first block (and its last) - where the page stands; [] when this run writes none."""
    p = (res or {}).get("signer_page")
    return (["signer's page -> %s - one page: what was compared, this decision, what a person must still read, what "
             "krokai saw and what it was told" % p] if p else [])


def _pl(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else (many or one + "s"))


def _named(names, n=None):
    names = list(names or ())
    n = len(names) if n is None else n
    return ", ".join(names[:SHOWN]) + (" and %d more" % (n - SHOWN) if n > SHOWN else "")


def _compared(res, inputs, root):
    shas = res.get("draft_sha256") or {}
    read = [(t, rel) for t, rel, _n in res.get("per_file") or () if rel in shas]
    out = []
    for tier, what in (("A", "filed documents (tier A)"), ("B", "guides (tier B)")):
        fs = [rel for t, rel in read if t == tier]
        if tier == "A" or fs:
            out.append("* %s read: %d%s" % (what, len(fs), " - " + _named(
                ["%s (sha256 %s…)" % (V._posix(f), shas[f][:12]) for f in fs]) if fs else ""))
    if not isinstance(inputs, dict) or inputs.get("error"):
        out.append("* the other inputs could not be recorded (%s)" % ((inputs or {}).get("error") or "none given"))
    else:
        ev = inputs.get("evidence")
        out.append("* the sources: %s; the exhibits: %s - sizes and times bound in .krokai/last_check.json"
                   % (_pl(len(inputs.get("sources") or {}), "file"), _pl(len(inputs.get("exhibits") or {}), "file")))
        out.append("* the evidence record: %s; the settings (casefile.json as loaded): sha256 %s…"
                   % ("sha256 %s…" % ev[:12] if ev else "none in this matter", (inputs.get("settings") or "?")[:12]))
    out.append("* every sha256 in full: result.json «drafts»; what `close` compares: .krokai/last_check.json")
    return out


def _decision(dec):
    f = dec.get("filing") or {}
    out = ["* %s exit code %d: %d to fix, %d not checked, %s not read; %s" % (
        "✅" if not f.get("code") else "🔴", int(f.get("code") or 0), int(f.get("to_fix") or 0),
        int(f.get("not_checked") or 0), _pl(int(f.get("unread") or 0), "document"),
        decision_mod.passed_words(int(f.get("passed") or 0), f.get("passed_by"), f.get("translations"),
                                  f.get("unlinked")))]
    for which, head in (("fix", "to fix"), ("not", "not checked")):
        if f.get(which):
            out.append("* %s: %s" % (head, decision_mod._parts(f, which)))
    out.append("* what to do about each count: REPORT.md «Decision»; the same words in result.json «decision» «do»")
    return out


def _must_read(res, dec, judged):
    f = dec.get("filing") or {}
    rd = res.get("reading") or {}
    flagged, rest, read = int(rd.get("flagged") or 0), int(rd.get("rest") or 0), int(rd.get("read") or 0)
    told = ((res.get("decision_register") or {}).get("told") or {}).get("reads")
    told = told if isinstance(told, dict) and "problem" not in told else {}
    out = ["* READING-LIST.md part 1 - flagged: %d" % flagged]
    by = "; ".join("%s (typed: %s) %d" % (x["by"], x["typed_by"], x["entries"]) for x in told.get("by") or ()
                   if isinstance(x, dict))
    # `read` counts every part-2 entry a standing read holds (the list as `check` first wrote it); a judge's doubt lists
    # `relisted` of them again (`cli._judge_pass` rewrites the list after this count was taken)
    relisted = min(int((judged or {}).get("relisted") or 0), read)
    out.append("* READING-LIST.md part 2: %s with no read recorded%s%s - whether each passage supports its sentence is "
               "a person's reading" % (
                   _pl(rest - read, "entry", "entries"),
                   "; %d recorded as read before and left out of the list (by %s)" % (read - relisted, by or "?")
                   if read - relisted else "",
                   "; %d recorded as read are listed again - the model you asked doubted them" % relisted
                   if relisted else ""))
    if judged:
        out.append("* the model you asked (check --judge %s) doubted %d - it only moved them up the list"
                   % (judged.get("channel"), int(judged.get("doubted") or 0)))
    c = res.get("corpus")
    pics = c.picture_files() if hasattr(c, "picture_files") else []
    if pics:
        out.append("* picture pages in %s of the corpus: krokai holds no text of what they show - REPORT.md «Indexed "
                   "files with picture pages»" % _pl(len(pics), "file"))
    if f.get("unread_files"):
        out.append("* documents of tiers A+B not read: %s" % _named(f["unread_files"], int(f.get("unread") or 0)))
    nr = res.get("not_read") or []
    if nr:
        out.append("* source files on disk this install did not read: %d - REPORT.md lists each" % len(nr))
    lf = f.get("look_files") or {}
    for k in decision_mod.LOOK:
        n = (f.get("look") or {}).get(k)
        if n:
            out.append("* %s: %d - %s" % (decision_mod.LABEL[k], n, _named(lf.get(k), n)))
    # K394e3 (design K394e2 D17): the exhibit index against the sections' blocks - step [17]'s state, one line the check
    # command computes under the filing profile (`exhibit_index.signer_lines`); an index that contradicts the sections is
    # part of what is «submitted with» the petition the signer certifies (Form I-140 Part 8). Step [18] - how the files
    # travel to an online upload - is never here (the filing's route is unknown to krokai, K336)
    out += [ln for ln in res.get("exhibit_index_lines") or () if isinstance(ln, str)]
    return out


def _saw(res):
    s = ((res.get("decision_register") or {}).get("seen")) or {}
    if not isinstance(s, dict):
        return ["* nothing recorded"]
    out = []
    if s.get("problem"):
        out.append("* not compared with the last check - %s" % s["problem"])
    elif not s.get("compared_with"):
        out.append("* no earlier check of this matter recorded - nothing to compare with")
    v = [x for x in s.get("vanished") or () if isinstance(x, dict)]
    if v:
        out.append("* 🟡 %s an earlier check counted red %s no longer a quotation while %s words still stand - "
                   "REPORT.md «%s» names each" % (_pl(len(v), "quotation"), "is" if len(v) == 1 else "are",
                                                   "its" if len(v) == 1 else "their", V.HEAD))
    pend = [x for x in s.get("pending") or () if isinstance(x, dict)]
    if pend:
        out.append("* %d quotation(s) an earlier check flagged were not looked for - this run did not read where they "
                   "stood" % len(pend))
    st = s.get("settings") if isinstance(s.get("settings"), dict) else {}
    ch = [x for x in st.get("changed") or () if isinstance(x, dict)]
    out += ["* " + seen_mod.setting_line(x) for x in ch[:3]]
    if len(ch) > 3:
        out.append("* ... and %d more setting(s) - REPORT.md «%s»" % (len(ch) - 3, V.HEAD))
    cl = seen_mod.category_line(s.get("category"))
    if cl:
        out.append("* " + cl)
    return out or ["* nothing to name: no quotation counted red before has left the quotations while its words stand, "
                   "no setting that decides what is compared moved, no two homes of the category differ"]


def seen_of(root):
    """{"bytes", "lines", "sha256"} of the decision register as this check read it - None when the matter has none.
    `checkrecord.write` keeps it, so `close` can name the lines appended after it (`decision_register.after_check_line`)
    by bytes, not by the clock: a statement made in the second a quick check ended would read «after» by its time. It
    is never compared by the record's inputs check - a new statement never asks for a new check (CX42)."""
    p = DR.register_path(root)
    if not os.path.isfile(p):
        return None
    with io.open(p, "rb") as fh:
        data = fh.read()
    return {"bytes": len(data), "lines": sum(1 for ln in data.splitlines() if ln.strip()),
            "sha256": hashlib.sha256(data).hexdigest()}


def _register(root, seen=None):
    """(events, problems, sha256, line count) of the decision register; events None when the matter has none."""
    seen = seen if isinstance(seen, dict) else seen_of(root)
    if seen is None:
        return None, [], None, 0
    events, problems = DR.read(root)
    return events or [], problems, seen["sha256"], seen["lines"]


def _told(res, root):
    events, problems, sha, nlines = _register(root, res.get("register_seen"))
    if events is None:
        return [], ["* no decision register - nobody recorded which criteria the letter argues or which entries of "
                    "READING-LIST.md part 2 were read (krokai decide records both; it verifies no one)"]
    state, more = DR.fold(events)
    out = []
    t = ((res.get("decision_register") or {}).get("told") or {}).get("criteria")
    if isinstance(t, dict) and t.get("category"):
        rec = {d.get("criterion") for d in t.get("decisions") or () if isinstance(d, dict)}
        out.append("* category %s: %d criteria argued by a section, %d of them with a recorded decision"
                   % (t["category"], len(t.get("argued") or []), len([c for c in t.get("argued") or [] if c in rec])))
        for k, words in (("argued_no_decision", "argued with no decision recorded"),
                         ("recorded_not_but_argued", "recorded not to argue, a section argues it"),
                         ("recorded_not_argued", "recorded to argue, no section argues it yet")):
            if t.get(k):
                out.append("* 🟡 %s: %s" % (words, ", ".join(t[k])))
    crit = [ev for ev in events if ev["event"] == "criteria"]
    standing = [ev for ev in crit if DR.held_by(state, ev["_line"])]
    for ev in standing[:SHOWN]:
        aft = ev.get("after") or {}
        out.append("* line %d · %s · at %s%s" % (
            ev["_line"], DR._say(ev), ev["at"],
            " · its section written before it: %s" % ", ".join("%s %d s" % (c, s) for c, s in sorted(aft.items()))
            if aft else ""))
    gone = len(crit) - len(standing)
    if len(standing) > SHOWN or gone:
        out.append("* %s%s - krokai decide --history lists every line" % (
            "%d more standing criteria line(s)" % (len(standing) - SHOWN) if len(standing) > SHOWN else "",
            ("%s%d superseded or withdrawn" % ("; " if len(standing) > SHOWN else "", gone)) if gone else ""))
    r = ((res.get("decision_register") or {}).get("told") or {}).get("reads")
    if isinstance(r, dict) and "problem" not in r and (r.get("standing") or r.get("lapsed")):
        secs = [ev["after_check_s"] for ev in (res.get("reading_reads") or {}).values()
                if isinstance(ev, dict) and isinstance(ev.get("after_check_s"), int)]
        out.append("* reads: %d entr%s of this check's part 2 recorded as read%s%s%s" % (
            r.get("entries_read") or 0, "y" if r.get("entries_read") == 1 else "ies",
            " - by " + "; ".join("%s (typed: %s) %d" % (x["by"], x["typed_by"], x["entries"]) for x in r.get("by") or ())
            if r.get("by") else "",
            "; the shortest: %d s after the check that listed the entry" % min(secs) if secs else "",
            "; %d read line(s) lapsed - no entry of this check holds their words" % r["lapsed"] if r.get("lapsed")
            else ""))
    cl = DR._clusters(list(state["by_line"].values()))
    if cl:
        out.append("* who stated and typed the lines, by day (counted by krokai; no word here says what it means):")
        out += ["  - " + x.strip() for x in cl[:4]]
        if len(cl) > 4:
            out.append("  - ... and %d more - krokai decide --history" % (len(cl) - 4))
    if problems or more:
        out.append("* 🔴 %d line(s) krokai cannot read or take - krokai decide --history names each"
                   % (len(problems) + len(more)))
    tail = ["* the register: %s - %s, sha256 %s" % (DR.REGISTER.replace(os.sep, "/"), _pl(nlines, "line"), sha)]
    return out, tail


def build(res, root, inputs=None, judged=None):
    """The page's lines - at most MAX_LINES, the register's line and the fixed sentence always last."""
    dec = res.get("decision") or {}
    head = ["<!-- %s : generated by `krokai check --filing`. Not a primary source and not our argument: quotations "
            "from this file must never be counted in tier A or B. -->" % SENTINEL,
            "# Before signing - what `krokai check` compared, and what a person told it",
            "Graded by krokai %s (%s). Each count names where its items are listed; nothing on this page moves the "
            "decision or the exit code, and krokai verifies no statement a person made." % (__version__,
                                                                                         decision_mod.build())]
    told, tail = _told(res, root)
    body = []
    for h, part in zip(HEADS, (_compared(res, inputs, root), _decision(dec), _must_read(res, dec, judged), _saw(res),
                               told)):
        body += ["", h] + part
    tail = tail + ["", LAST]
    room = MAX_LINES - len(head) - len(tail)
    if len(body) > room:
        cut = len(body) - (room - 1)
        body = body[:room - 1] + ["* ... %d line(s) left out to keep this page to %d lines - REPORT.md and krokai decide "
                                  "--history hold them" % (cut, MAX_LINES)]
    return head + body + tail


def write(res, root, out_dir, inputs=None, judged=None):
    """SIGNER.md in `out_dir` under the filing profile - its path; under compat None, and a page an earlier filing run
    left in the same folder (`check --out` used again) is removed: beside this run's REPORT.md it would read as this
    run's (the PDF library log's lesson, K351c)."""
    path = os.path.join(out_dir, FILE)
    if (res.get("decision") or {}).get("profile") != "filing":
        if os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:                     # held open elsewhere - nothing this run can do about it
                pass
        return None
    io.open(path, "w", encoding="utf-8", newline="\n").write("\n".join(build(res, root, inputs, judged)) + "\n")
    return path
