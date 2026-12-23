# -*- coding: utf-8 -*-
"""`krokai petition index` (K394f2, design K394f F1-F10 - D19 of K394b): a DRAFT exhibit index written from the
petition sections' evidence blocks - one group per criterion the blocks argue, its heading the category's own label and
regulatory address, one row per declared exhibit whose description reads (pending).

Why: USCIS's I-140 page asks E-11 / E-12 petitions to «identify these regulatory criteria in an index and identify which
evidentiary exhibits you are submitting to satisfy each regulatory requirement» (the page's words: `petitions/eb1a.json`
«index»). `check-exhibits` compares such an index with the blocks (K394d2); a matter without one read «absent», and the
team typed the index by hand from the same blocks - where an exhibit lands under the wrong criterion.

🔴 Measured before it was written (K394f): the heading D19 named, «<criterion id> - <its address>», maps back to NO
criterion for 7 of the 60 criteria of the six categories («(h)(3)» is the parent of the ten, so rule C-1 maps it to
nothing; a Policy Manual address carries no CFR; an id inside a longer heading is no anchor) - the heading is the
category's label and its addresses (60 of 60 map back). And a fresh draft agrees with the blocks BY CONSTRUCTION: step
[17] and the signer's page would read «nothing differs» over descriptions nobody wrote - `exhibit_check.reconcile` counts
the rows still «(pending)» and `exhibit_index.section` names them as a line to read.

It never writes beside an index a person keeps: ANY tier-A list row krokai does not read as an introduction refuses it.
The real indexes write free-title groups (K394c: none cites an address), so [17] reads them «absent» - a draft beside
one would be the only list `check-exhibits` compares, and the index actually filed would go uncompared. Never over a
file (an exclusive create), never a description (no `--fill`: what an exhibit is, only a person states), never a lead
into the file - the leads are console lines. The stamp is an HTML comment that never carries `sentinel.SENTINEL`: a file
stamped so is skipped by `reconcile` and read as tool output by `check` - the draft would vanish from both.
"""
from __future__ import annotations

import datetime
import io
import os

from . import __version__
from .criteria import _Space, ids as criterion_ids
from .exhibit_check import LIST_COVER_MIN, _covered, id_key, reconcile
from .exhibit_index import matter_inputs
from .facts import read_bank
from .workspace import _rel

FILE = "%s-exhibit-index.md"            # in the workspace folder: tier A by construction (F2)
TITLE = "# Index of exhibits"
ROW = "- Exhibit %s - (pending)"        # bullets: a rendered .md joins plain lines into one paragraph (K247)
SHOWN = 10                              # lead L6 names the first ten ids and counts the rest
DRY = "\nDRY RUN - nothing was written. Re-run with --apply to write."
# 🔴 the stamp: never «<!-- krokai» at its start (`workspace._NEAR` reads that as a section block's near miss), never the
# tool-output sentinel, no quotation mark, citation, exhibit id or marker - a reader of tier A must read past it
STAMP = ("<!-- Draft written by krokai petition index on %s (krokai %s) from the evidence blocks of %d section(s) of "
         "%s. A person writes every description that reads (pending); krokai writes none and never rewrites this "
         "file. krokai check-exhibits compares it with the blocks on every run. This note is no part of the index - "
         "delete it when the index is final. -->")

WORDS = {
    "head": "krokai petition index - a DRAFT exhibit index from the sections' evidence blocks (%s; %d section(s) with "
            "a block)",
    "would": "would write: %s",
    "written": "Written: %s - %d group(s), %d row(s); every description reads (pending)",
    "next": "Next: a person writes each description (krokai writes none); `krokai check-exhibits` compares the index "
            "with the blocks on every run.",
    "leads": "Leads - on this console only, never written into the file:",
    "nothing": "Nothing to draft: no section's evidence block declares an exhibit of a criterion of %s - `krokai "
               "petition choose <criterion> --evidence <ids>`",
    "exists": "🔴 Not written: %s already exists - krokai never rewrites it. Edit it by hand, or delete it to draft "
              "again.",
    "listed": "🔴 Not written: an exhibit list already stands in the filed documents (tier A) - %s. krokai drafts an "
              "index only where none exists, never beside a person's own: `krokai check-exhibits` compares that list "
              "with the sections' blocks.",
    "unread": "🔴 Not written: %d filed document(s) (tier A) could not be read - an exhibit list inside them is not "
              "ruled out. Make each readable and run again:",
    "none_read": "Nothing to compare against: no filed document (tier A) could be read - `krokai check-exhibits` names "
                 "why.",
    "raced": "🔴 Not written: %s appeared while the draft was made - krokai never rewrites it.",
    # the leads (F9) - each a line for a person, never a verdict
    "l1": "* `%s` argues %s: its %d exhibit(s) (%s) stand under each of those headings - a person decides where each is "
          "filed",
    "l2": "* %s (declared in `%s`): the fact bank names no exhibit for it - no row",
    "l3": "* %s: argued in %s, no exhibit declared - no heading (`krokai petition choose %s --evidence <ids>`)",
    "l4": "* `%s` argues %s - no criterion of %s: its exhibits stand under no heading for it (`krokai petition status`)",
    "l5": "* %s: declared, and no file under the matter's exhibit folders carries it - `krokai check-exhibits` names it "
          "CITED-NO-FILE",
    "l6": "* %d exhibit id(s) on disk no block declares (%s): the draft leaves them out - `krokai check-exhibits` names "
          "each under FILE NOT IN THE EXHIBIT LIST; a person adds those the index lists",
    "l7": "* the draft lists %d of the %d exhibit ids on disk: under half, so `krokai check-exhibits` reads it as a "
          "partial list and compares nothing until a person adds the rest",
    "l8": "* USCIS's I-140 page asks «%s» (page of %s, read %s)",
    "l9": "* `%s`: %s - its block was not read (`krokai petition status`)",
}
_PROBLEM = {"missing": "the section file is missing", "unclosed": "its block is not closed",
            "near": "a line near its block looks like one and is not"}


def heading(cat, cid):
    """«## <the category's label> - <its addresses joined "; ">» (F5): the label is the category's own data (rule C-3
    reads it), the addresses its regulatory citation - an id inside a longer heading is no anchor (rule C-2)."""
    for i, _g, lab, addrs in criterion_ids(cat):
        if i == cid:
            name = lab or i
            return "## %s - %s" % (name, "; ".join(addrs)) if addrs else "## %s" % name
    return "## %s" % cid


def plan(cat, sp, bank):
    """What the blocks declare, per criterion of the category (F4) - {"groups": [(criterion, [ids])], "sections": n,
    "multi": [...], "facts": [...], "empty": [...], "unknown": [...], "problems": [...]}. The join is
    `_Space.declared`'s, the one `petition map --json` lists as «exhibits_declared» (K394e3 D10)."""
    dec = sp.declared(bank)
    argued = sp.argued()
    known = [i for i, *_r in criterion_ids(cat)]
    groups, empty = [], []
    for c in known:
        files = argued.get(c) or []
        xs = sorted({x for n in files for _f, x in dec.get(n, ()) if x}, key=id_key)
        if xs:
            groups.append((c, xs))
        elif files:
            empty.append((c, files))
    multi, facts, unknown = [], [], []
    for s in sp.secs:
        if s["file"] not in dec:
            continue
        crits = list(s["fields"].get("argues") or ())
        xs = sorted({x for _f, x in dec[s["file"]] if x}, key=id_key)
        mine = [c for c in crits if c in known]
        if len(mine) > 1 and xs:
            multi.append((s["file"], mine, xs))
        facts += [(f, s["file"]) for f, x in dec[s["file"]] if f and not x]
        other = [c for c in crits if c not in known]
        if other:
            unknown.append((s["file"], other))
    problems = [(s["file"], s["problem"]) for s in sp.secs if s.get("problem")]
    return {"groups": groups, "sections": len(dec), "multi": multi, "facts": facts, "empty": empty,
            "unknown": unknown, "problems": problems}


def render(cat, groups, stamp):
    """The draft's text: the title, the stamp, one heading and its rows per group - nothing else of krokai's."""
    out = [TITLE, "", stamp, ""]
    for c, xs in groups:
        out += [heading(cat, c), ""] + [ROW % x for x in xs] + [""]
    return "\n".join(out)


def _ids(xs):
    xs = list(xs)
    return ", ".join(xs[:SHOWN]) + (" and %d more" % (len(xs) - SHOWN) if len(xs) > SHOWN else "")


def leads(cat, p, res):
    """F9: the console's lines for a person (L1-L9) - never in the file."""
    cid = cat["id"]
    out = []
    for f, crits, xs in p["multi"]:                                             # L1
        out.append(WORDS["l1"] % (f, " and ".join(crits), len(xs), _ids(xs)))
    for f, sec in p["facts"]:                                                   # L2
        out.append(WORDS["l2"] % (f, sec))
    for c, files in p["empty"]:                                                 # L3
        out.append(WORDS["l3"] % (c, ", ".join("`%s`" % n for n in files), c))
    for f, other in p["unknown"]:                                               # L4
        out.append(WORDS["l4"] % (f, ", ".join(other), cid))
    drafted = sorted({x for _c, xs in p["groups"] for x in xs}, key=id_key)
    disk = res.get("on_disk") or []
    pool = set(disk)
    for x in drafted:                                                           # L5
        if not _covered(x, pool):
            out.append(WORDS["l5"] % x)
    aliases = res.get("aliases") or {}
    listed = set(drafted) | set(res.get("listed") or {})          # a letter's introduction rows are list entries too
    listed |= {a for e in list(listed) for a in aliases.get(e, ())}
    lone = [x for x in disk if not _covered(x, set(drafted))]
    if lone:                                                                    # L6
        out.append(WORDS["l6"] % (len(lone), _ids(lone)))
    cover = sum(1 for x in disk if _covered(x, listed))
    if disk and cover < LIST_COVER_MIN * len(disk):                             # L7
        out.append(WORDS["l7"] % (cover, len(disk)))
    for f, prob in p["problems"]:                                               # L9
        out.append(WORDS["l9"] % (f, _PROBLEM.get(prob, prob)))
    idx = cat.get("index") if isinstance(cat.get("index"), dict) else None
    if idx and idx.get("words"):                                                # L8
        out.append(WORDS["l8"] % (idx["words"], idx.get("page_date"), idx.get("read")))
    return out


def run(cfg, apply=False, printer=print):
    """`krokai petition index [--apply]`: 0 shown (a dry run) or written; 1 refused (a list stands in tier A, the file
    exists, the manifest's problems); 2 could not run (no workspace, no category, nothing declared); 3 a filed document
    could not be read (F10)."""
    sp = _Space(cfg)
    rc = sp.load(printer)
    if rc:
        return rc
    cat = sp.cat
    cid = cat["id"]
    try:
        bank = read_bank(cfg.abs(cfg["fact_bank"])) or {}
    except (KeyError, OSError, TypeError, ValueError):
        bank = {}
    p = plan(cat, sp, bank)
    target = os.path.join(sp.ws, FILE % cid)
    rel = _rel(target, cfg.root)
    if not p["groups"]:
        for ln in leads(cat, p, {}):
            printer(ln)
        printer(WORDS["nothing"] % cid)
        return 2
    if os.path.lexists(target):
        printer(WORDS["exists"] % rel)
        return 1
    from .evidence import companions, recorded_ids
    pet, exh = matter_inputs(cfg)
    res = reconcile(pet or [], exh or [], recorded=recorded_ids(cfg), derived=companions(cfg))
    unread = res.get("unread") or []
    if unread:
        printer(WORDS["unread"] % len(unread))
        for fn, why in unread:
            printer("  * `%s` - %s" % (fn, why))
        return 3
    rows = res.get("list_rows") or {}
    if rows:
        printer(WORDS["listed"] % ", ".join("`%s` %d row(s)" % kv for kv in sorted(rows.items())))
        return 1
    if res.get("refused"):
        printer(WORDS["none_read"])
        return 2
    stamp = STAMP % (datetime.date.today().isoformat(), __version__, p["sections"], _rel(sp.mp, cfg.root))
    text = render(cat, p["groups"], stamp)
    said = leads(cat, p, res)
    nrows = sum(len(xs) for _c, xs in p["groups"])
    printer(WORDS["head"] % (cid, p["sections"]))
    if not apply:
        printer(WORDS["would"] % rel)
        printer("")
        printer(text.rstrip("\n"))
        if said:
            printer("")
            printer(WORDS["leads"])
            for ln in said:
                printer(ln)
        printer(DRY)
        return 0
    try:
        with io.open(target, "x", encoding="utf-8", newline="\n") as fh:      # exclusive: never over a file
            fh.write(text)
    except FileExistsError:
        printer(WORDS["raced"] % rel)
        return 1
    printer(WORDS["written"] % (rel, len(p["groups"]), nrows))
    if said:
        printer("")
        printer(WORDS["leads"])
        for ln in said:
            printer(ln)
    printer("")
    printer(WORDS["next"])
    return 0
