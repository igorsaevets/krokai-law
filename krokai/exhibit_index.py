# -*- coding: utf-8 -*-
"""The exhibit index against the petition's sections (K394d2, design K394d §3 - `check-exhibits`' «CRITERION GROUPS»
and the `close` / `next` step [17]).

A petition's exhibit index says which exhibit supports which criterion - its groups: a heading above list rows, a bold
row over plain rows, a «Criterion» column of a table - and the petition's sections say it a second time, in their
evidence blocks (`krokai petition choose`). Nothing compared the two, so an exhibit the index files under «Awards» while
the awards section never declares it, or a criterion argued on an exhibit the index puts elsewhere, reached the officer
as a contradiction inside one filing. USCIS's I-140 page asks E-11 and E-12 petitions (and E-21 without a waiver) to
«identify these regulatory criteria in an index» (the page's words: `petitions/eb1a.json` «index»).

🔴 Mapping a group to a criterion is deliberately NARROW (rules C-1..C-5 below). Measured before it was written (K394c,
K394d): the real indexes write their groups as free titles - none cites an address - and an I-485 registry's groups are
no criteria at all; criterion ids are ordinary English words («recognition», «judging»). The certain class (D-1) gates
`close --filing`, so a wrong mapping blocks a filing while a missed one costs a line: an address counts only as its
FULL designator sequence and never as the parent of other addresses («(h)(3)» is not the one-time award), an id only as
an id (a code span, or the whole title), a label only from the category's own data - krokai adds no match word of its
own, and «Criterion (iv)» / «Criterion 4» map to nothing (a counter or a designator: not told apart, never guessed).

Both sides are a person's statements: krokai compares them and chooses neither. Nothing here moves an exit code of
`check-exhibits` or `check`; only `close --filing` (and `next`'s «blocks_filing») read the certain class.
"""
from __future__ import annotations

import os
import re
import unicodedata

from . import petitions
from .criteria import _Space, ids as criterion_ids
from .criteria_map import category_of
from .exhibit_check import _covered, id_key, range_ids, reconcile, text_ids
from .facts import read_bank

STEP = 17
SHOW = 15                     # [17]: the certain lines it prints itself; `check-exhibits` prints every one
UNMAPPED_SHOWN = 5            # the no-criterion groups named by title (K394c: «named once»)

_DASH = re.compile("[-‐-―−]")
_QUOTES = (("‘", "'"), ("’", "'"), ("“", '"'), ("”", '"'), ("«", '"'), ("»", '"'))
_CFR = re.compile(r"c\.?\s?f\.?\s?r\b")
_ADDR = re.compile(r"(?<![\d.])(\d{1,4}\.\d{1,4})\s*((?:\([a-z0-9]{1,6}\))+)")
_RUN = re.compile(r"(?:(?<![\d.])(\d{1,4}\.\d{1,4})\s*)?((?:\([a-z0-9]{1,6}\))+)")
# a tab marker before a group's title: «Exhibit Z1 -», «Tab 3:», «Section II.I -», «4.», «(b)», «A.»
_MARK = re.compile(r"^\s*(?:(?:exhibits?|exh\.?|ex\.?|tabs?|sections?|parts?|groups?)\s+[A-Za-z0-9][A-Za-z0-9.\-]*"
                   r"\s*[—–:\-.)]*|\(?\d{1,3}[.):]|\([A-Za-z]{1,4}\)|[A-Za-z]{1,4}[.)])\s+", re.I)
_CODE = re.compile(r"`([^`\n]+)`")
_PRONG_N = re.compile(r"(?<![a-z0-9])prong\s*(?:#|no\.?)?\s*(1|2|3|one|two|three|iii|ii|i)(?![a-z0-9])")
_PRONG_ORD = re.compile(r"(?<![a-z0-9])(first|second|third)\s+prong(?![a-z0-9])")
_ORD = {"1": 1, "one": 1, "i": 1, "first": 1, "2": 2, "two": 2, "ii": 2, "second": 2,
        "3": 3, "three": 3, "iii": 3, "third": 3}

# krokai's own words in the section (a pin holds them to `slots.STOP_WORDS`: no word here rates the evidence)
WORDS = {
    "head": "## CRITERION GROUPS — %d of the list's %d group(s) name an %s criterion",
    "partial": "## CRITERION GROUPS — not compared: a partial list (%d of %d ids on disk)",
    "group": "- criterion group: %s ← «%s» (`%s` line %d, %d id(s))",
    "unmapped": "- no-criterion groups: %d (%s) - nothing is compared for them",
    "persons": "The list and the sections' evidence blocks (`krokai petition choose`) are both a person's statements: "
               "krokai compares them and chooses neither - a person decides each line below.",
    "nothing": "nothing to compare: no petition section declares evidence (`krokai petition choose <criterion> "
               "--evidence <ids>`)",
    "red": "**🔴 %d exhibit(s) declared under a criterion whose group in the list leaves them out**",
    "yellow": "**🟡 %d line(s) to read**",
    "none": "*(no difference)*",
    "no_group": "* %s: the list has no group for %s (argued in %s): its block's %d exhibit(s) were not compared",
    "no_section": "* %s: the list groups %d exhibit(s) under %s; no section argues %s",
    "not_argued": "* %s: the list groups %d exhibit(s) under %s; `krokai decide` recorded %s as not argued "
                  "(register line %d)",
    "fact": "* %s (declared in %s): the fact bank names no exhibit for it - not compared",
    # K394f2 (design K394f F8): a draft agrees with the blocks by construction - its unwritten rows are a line to read
    "pending": "* %d list row(s) still read «(pending)» (%s) - a person writes each description; krokai writes none",
    "s_absent": "[17] exhibit index: absent - no tier-A exhibit list has a group krokai maps to an %s criterion; "
                "USCIS's I-140 page asks «%s» (page of %s, read %s)  🟡",
    "s_groups": "      the list in `%s` has %d group(s), none names a criterion by its address, id or label - "
                "`krokai check-exhibits`",
    "s_partial": "[17] exhibit index: a partial list (%d of %d ids on disk) - not compared  🟡",
    "s_nothing": "[17] exhibit index: %d criterion group(s); no section declares evidence - nothing to compare  🟡",
    "s_red": "[17] exhibit index: %d exhibit(s) declared under a criterion whose group in the list leaves them out  %s",
    "s_more": "      ... and %d more",
    "s_all": "      every line: `krokai check-exhibits`",
    "s_read": "[17] exhibit index: %d line(s) to read - `krokai check-exhibits`  🟡",
    "s_ok": "[17] exhibit index: %d criterion group(s) compared with the sections' blocks - nothing differs  OK",
    # K394e3 (design K394e2 D17): the signer's page (SIGNER.md, «What a person must still read») - one line per state
    # [17] prints under the filing profile; no OK and no mark there (the page names no verdict about a record)
    "g_absent": "* the exhibit index (`krokai close` step [17]): absent - no tier-A exhibit list has a group krokai maps "
                "to an %s criterion; USCIS's I-140 page asks «%s» (page of %s, read %s)",
    "g_partial": "* the exhibit index (`krokai close` step [17]): a partial list (%d of %d ids on disk) - not compared",
    "g_nothing": "* the exhibit index (`krokai close` step [17]): %d criterion group(s); no section declares evidence - "
                 "nothing to compare",
    "g_red": "* the exhibit index (`krokai close` step [17]): %d exhibit(s) declared under a criterion whose group in the "
             "list leaves them out - %s; `krokai close --filing` gates on them (every line: `krokai check-exhibits`)",
    "g_read": "* the exhibit index (`krokai close` step [17]): %d line(s) to read - `krokai check-exhibits` lists each",
    "g_ok": "* the exhibit index (`krokai close` step [17]): %d criterion group(s) compared with the sections' blocks - "
            "nothing differs",
    "g_error": "* the exhibit index (`krokai close` step [17]): could not be told (%s)",
}
G_SHOWN = 5                   # the signer's page names five ids per list and counts the rest (as `signer.SHOWN`)


def _fold(s):
    """Lower case, every hyphen and dash a space, quotes unified, whitespace collapsed (design K394d §3 C)."""
    s = _DASH.sub(" ", unicodedata.normalize("NFKC", s or "").lower())
    for a, b in _QUOTES:
        s = s.replace(a, b)
    return " ".join(s.split())


# ------------------------------------------------------------------------------------------ C: a title -> criteria
class Mapper(object):
    """A category's matchers for group titles - addresses (C-1), ids (C-2), labels (C-3), prongs (C-4)."""

    def __init__(self, cat):
        known = criterion_ids(cat)
        self.ids = [i for i, _g, _l, _a in known]
        self.order = {i: k for k, i in enumerate(self.ids)}
        self.by_fold = {_fold(i): i for i in self.ids}
        got = []
        for cid, _g, _l, addrs in known:
            for a in addrs:
                f = _fold(a)
                m = _ADDR.search(f) if _CFR.search(f) else None
                if m:
                    got.append((m.group(1), m.group(2), cid))
        self.addr = {}
        for sec, seq, cid in got:
            # C-1: an address that is the PARENT of another address of the category maps to nothing (K394d §2:
            # «Evidence under 8 CFR 204.5(h)(3)» is not the one-time award; NIW's (k)(3)(i) and (k)(3)(ii))
            if any(s2 == sec and len(q2) > len(seq) and q2.startswith(seq) for s2, q2, _c in got):
                continue
            self.addr.setdefault(seq, {}).setdefault(sec, set()).add(cid)
        labs = [(lab, cid) for cid, _g, lab, _a in known if lab]
        for key, cid in (("base", "base"), ("comparable", "comparable"), ("final_merits", "final-merits")):
            if cid in self.order:
                labs += [(it["label"], cid) for it in cat.get(key) or () if isinstance(it, dict) and it.get("label")]
        self.labels = [(re.compile(r"(?<![a-z0-9])%s(?:s|es)?(?![a-z0-9])" % re.escape(_fold(lab))), cid)
                       for lab, cid in labs if _fold(lab)]
        self.prongs = {int(i.split("-")[1]): i for i in self.ids if re.match(r"prong-\d$", i)}

    def __call__(self, title, raw=None):
        """The criterion ids a group's title names (a set; empty = no criterion)."""
        out = set()
        f = _fold(title)
        for m in _RUN.finditer(f):                                   # C-1: the full designator sequence only
            secs = self.addr.get(m.group(2)) or {}
            for sec, cids in secs.items():
                if m.group(1) is None or m.group(1) == sec:
                    out |= cids
        for c in _CODE.findall(raw or ""):                           # C-2: a code span that IS an id
            if c.strip().lower() in self.order:
                out.add(c.strip().lower())
        whole = _fold(re.sub(r"[\s:.—–\-]+$", "", _MARK.sub("", title or "", count=1)))
        if whole in self.by_fold:                                    # C-2: the whole title, its tab marker aside
            out.add(self.by_fold[whole])
        for rx, cid in self.labels:                                  # C-3: a label of the category's own data
            if rx.search(f):
                out.add(cid)
        if self.prongs:                                              # C-4
            for rx in (_PRONG_N, _PRONG_ORD):
                for m in rx.finditer(f):
                    n = _ORD.get(m.group(1))
                    if n in self.prongs:
                        out.add(self.prongs[n])
        return out                                                   # C-5: several ids -> each


def criteria_of(title, cat, raw=None):
    """The criterion ids `title` names under category `cat` (rules C-1..C-5)."""
    return Mapper(cat)(title, raw)


# ------------------------------------------------------------------------------------------ inputs
def matter_inputs(cfg, petition=True, exhibits=True):
    """(petition paths, exhibit folders) of a matter - the filed documents `check` reads in tier A (the letter, or the
    sections it does not hold yet; krokai's bank, queue and register left out) and casefile.json «exhibits» folders that
    exist on disk. One home for `check-exhibits` with no --petition / --exhibits (K398) and for step [17]."""
    pet, exh = None, None
    if petition:
        from .drafts import iter_drafts
        own = set()
        for k in ("bank", "queue", "fabrication_register"):
            try:
                own.add(os.path.normcase(os.path.abspath(cfg.abs(cfg[k]))))
            except (KeyError, TypeError, ValueError):
                pass
        pet = [p for t, p in iter_drafts(cfg) if t == "A" and os.path.normcase(os.path.abspath(p)) not in own]
    if exhibits:
        exh = [cfg.abs(x) for x in cfg["exhibits"] or () if x and os.path.isdir(cfg.abs(x))]
    return pet, exh


# ------------------------------------------------------------------------------------------ D: the comparison
def _groups(ctx, mapper):
    out = []
    for doc in sorted(ctx.get("groups") or {}):
        rows, heads, raws = ctx["groups"][doc]
        by = {}
        for _n, eid, title, gl in rows:
            if gl is None:
                continue
            g = by.setdefault(gl, {"doc": doc, "line": gl, "title": title, "ids": set(), "head": heads.get(gl),
                                   "raw": raws.get(gl, title)})
            g["ids"].add(eid)
        for gl in sorted(by):
            g = by[gl]
            g["criteria"] = sorted(mapper(g["title"], g["raw"]), key=lambda c: mapper.order.get(c, 99))
            out.append(g)
    return out


def _covers(x, pool, aliases):
    return _covered(x, pool) or any(_covered(a, pool) for a in aliases.get(x, ()))


def section(cfg, ctx, cid=None, cat=None):
    """`reconcile`'s index callable (K394d2): (report lines, data) for the documents' list groups against the petition
    workspace's evidence blocks. No mapped group -> no line at all (design K394d §2: an I-485 registry's groups and a
    letter's argument headings stay silent); data is returned either way (step [17] reads it)."""
    if cat is None:
        cid, _w = category_of(cfg)
        if not cid:
            return [], None
        try:
            cat = petitions.load(cid)
        except (OSError, ValueError):
            return [], None                       # an id no category file holds: `petition status` names it
    mapper = Mapper(cat)
    groups = _groups(ctx, mapper)
    mapped = [g for g in groups if g["criteria"]]
    on_disk = len(ctx.get("on_disk") or ())
    data = {"category": cid, "groups": [{"doc": g["doc"], "line": g["line"], "title": g["title"],
                                         "ids": sorted(g["ids"], key=id_key), "criteria": g["criteria"]}
                                        for g in groups],
            "mapped": len(mapped), "partial": bool(ctx.get("partial")), "cover": ctx.get("cover") or 0,
            "on_disk": on_disk, "compared": False, "certain": [], "certain_lines": [], "read_lines": []}
    if not mapped:
        return [], data
    if data["partial"]:
        return [WORDS["partial"] % (data["cover"], on_disk), ""], data
    L = [WORDS["head"] % (len(mapped), len(groups), cid), ""]
    for g in mapped:
        L.append(WORDS["group"] % (", ".join(g["criteria"]), g["title"], g["doc"], g["line"], len(g["ids"])))
    rest = [g for g in groups if not g["criteria"]]
    if rest:
        names = ", ".join("«%s»" % g["title"] for g in rest[:UNMAPPED_SHOWN]) + (", …" if len(rest) > UNMAPPED_SHOWN
                                                                             else "")
        L.append(WORDS["unmapped"] % (len(rest), names))
    L.append("")
    aliases = ctx.get("aliases") or {}
    pool, members = {}, {}       # a heading-row's own id («**Exhibit Z1 - ...**») answers for its group, never a member
    for g in mapped:
        for c in g["criteria"]:
            pool.setdefault(c, set()).update(g["ids"] | ({g["head"]} if g["head"] else set()))
            members.setdefault(c, set()).update(g["ids"])
    listed_where = {}                                                # id -> the no-criterion groups that list it
    for g in rest:
        for x in g["ids"]:
            listed_where.setdefault(x, []).append(g["title"])
    sp = _Space(cfg)
    loaded = sp.load(lambda *_a: None, need_category=False) == 0
    secs = [s for s in sp.secs if loaded and s.get("data") is not None]
    argues = {}                                                      # criterion -> the sections that argue it
    for s in secs:
        for c in s["fields"].get("argues") or ():
            argues.setdefault(c, []).append(s["file"])
    try:
        bank = read_bank(cfg.abs(cfg["fact_bank"])) or {}
    except (KeyError, OSError, TypeError, ValueError):
        bank = {}
    # K394e3: the join (which sections are blocks, what each token stands for) has one home - `petition map --json` reads
    # the same `_Space.declared`
    dec = sp.declared(bank) if loaded else {}
    blocks = [s for s in secs if s["file"] in dec]
    if not blocks:
        L += [WORDS["nothing"], ""]
        return L, data
    data["compared"] = True
    series = ctx.get("series")
    decl, fact_lines = {}, []                                        # id -> [(section, criteria, fact id)]
    block_ids = {}
    for s in blocks:
        got = set()
        for f, x in dec[s["file"]]:
            if not x:
                fact_lines.append(WORDS["fact"] % (f, "`%s`" % s["file"]))
                continue
            decl.setdefault(x, []).append((s["file"], list(s["fields"]["argues"]), f))
            got.add(x)
        block_ids[s["file"]] = got
    cited = {}                                                       # id -> sections whose text cites it
    texts = {}
    for s in secs:
        raw = s.get("text") or b""
        t = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else str(raw)
        texts[s["file"]] = t
        for x in {e for e, _m in text_ids(t, series)} | range_ids(t, series):
            cited.setdefault(x, []).append(s["file"])
    red, why = set(), {}
    for x, ds in decl.items():
        for f, crits, _fact in ds:
            withg = [c for c in crits if pool.get(c)]
            if not withg:
                continue                                             # its criteria have no group: a per-criterion line
            under = [c for c in withg if _covers(x, pool[c], aliases)]
            if len(withg) == len(crits) and not under:
                red.add(x)                                           # D-1: certain
                why.setdefault(x, []).append("its group(s) for %s leave it out" % ", ".join(withg))
            elif len(under) < len(withg):
                lack = [c for c in withg if c not in under]
                why.setdefault(x, []).append("a person decides whether it serves %s" % ", ".join(lack))
    for c in sorted(pool, key=lambda k: mapper.order.get(k, 99)):     # reverse: listed under C, no block declares it
        if c not in argues:
            continue
        mine = set()
        for s in blocks:
            if c in s["fields"]["argues"]:
                mine |= block_ids[s["file"]]
        for x in sorted(members[c], key=id_key):
            if not (_covered(x, mine) or any(_covered(a, mine) for a in aliases.get(x, ()))):
                why.setdefault(x, []).append("no block arguing %s declares it" % c)
    for s in blocks:                                                 # D9: a section's text against its own block
        t = texts.get(s["file"]) or ""
        mine = block_ids[s["file"]]
        here = {x for x, fs in cited.items() if s["file"] in fs}
        for x in sorted(here, key=id_key):
            if not _covered(x, mine):
                why.setdefault(x, []).append("`%s` cites it, its block does not declare it" % s["file"])
        if t.strip():
            for x in sorted(mine, key=id_key):
                if not _covered(x, here):
                    why.setdefault(x, []).append("`%s`'s block declares it, its text never cites it" % s["file"])

    def line(x):
        ds = decl.get(x) or []
        dpart = ("declared under " + ", ".join("%s (`%s`%s)" % (", ".join(cs), f, ", as %s" % fc if fc else "")
                                                for f, cs, fc in ds)) if ds else "declared in no block"
        cpart = ("cited in " + ", ".join("`%s`" % f for f in sorted(set(cited[x])))) if cited.get(x) else \
            "cited in no section"
        under = [c for c in sorted(pool, key=lambda k: mapper.order.get(k, 99)) if _covers(x, pool[c], aliases)]
        lpart = ("the list: under %s" % ", ".join(under)) if under else (
            "the list: only under %s" % ", ".join("«%s»" % t for t in listed_where[x][:2])
            if listed_where.get(x) else "the list: in no group")
        return "* **%s** — %s · %s · %s - %s" % (x, dpart, cpart, lpart, "; ".join(why[x]))
    reds = sorted(red, key=id_key)
    yellows = sorted((x for x in why if x not in red), key=id_key)
    per = []
    for c in sorted(set(argues) | set(pool), key=lambda k: mapper.order.get(k, 99)):
        bl = [s for s in blocks if c in s["fields"]["argues"]]
        if bl and not pool.get(c):
            n = len(set().union(*(block_ids[s["file"]] for s in bl)))
            per.append(WORDS["no_group"] % (c, c, ", ".join("`%s`" % s["file"] for s in bl), n))
        if pool.get(c) and c not in argues:
            per.append(WORDS["no_section"] % (c, len(members[c]), c, c))
    try:
        from .decision_register import load as dr_load
        state, _problems, _exists = dr_load(cfg.root)
        for (k, c), (ev, argue) in sorted((state or {}).get("holders", {}).items()):
            if k == cid and not argue and pool.get(c):
                per.append(WORDS["not_argued"] % (c, len(members[c]), c, c, ev.get("_line") or 0))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    data["certain"] = reds
    data["certain_lines"] = [line(x) for x in reds]
    data["read_lines"] = [line(x) for x in yellows] + per + fact_lines
    waiting = ctx.get("pending") or {}
    if waiting:                         # K394f2: never «nothing differs» while a row's description is unwritten
        data["read_lines"].append(WORDS["pending"] % (sum(waiting.values()), ", ".join(
            "`%s` %d" % kv for kv in sorted(waiting.items()))))
    L.append(WORDS["persons"])
    L.append("")
    if reds:
        L += [WORDS["red"] % len(reds), ""] + data["certain_lines"] + [""]
    if data["read_lines"]:
        L += [WORDS["yellow"] % len(data["read_lines"]), ""] + data["read_lines"] + [""]
    if not reds and not data["read_lines"]:
        L += [WORDS["none"], ""]
    return L, data


def guarded(cfg, ctx):
    """`check-exhibits`' callable: `section`, and one line instead of a traceback when the comparison itself fails -
    the reconciliation above it stands either way (the step [17] has its own «could not be told»)."""
    try:
        return section(cfg, ctx)
    except Exception as exc:                                          # noqa: BLE001 - a view never costs the report
        return ["## CRITERION GROUPS — not compared: the comparison could not be read (%s)" % type(exc).__name__,
                ""], None


# ------------------------------------------------------------------------------------------ S: close / next [17]
def close_lines(cfg, filing=False, signer=None):
    """Step [17] «exhibit index» (design K394d §3 S): None when nothing is printed - no category; or no list group that
    maps to a criterion, unless the category's page asks for the index («index» in its data: eb1a, eb1b) and the
    profile is filing. Else (lines, {"gate", "absent", "count"}): gated only under the filing profile and only on the
    certain class (D-1). `signer` (K394e3, design K394e2 D17): a list each state appends its one line for the signer's
    page to (`WORDS["g_*"]`) - the return values stay as they were (a K394d2 pin compares them whole)."""

    def say(key, *args):
        if signer is not None:
            signer.append(WORDS[key] % args)
    cid, _w = category_of(cfg)
    if not cid:
        return None
    try:
        cat = petitions.load(cid)
    except (OSError, ValueError):
        return None
    idx = cat.get("index") if isinstance(cat.get("index"), dict) else None
    pet, exh = matter_inputs(cfg)
    data = None
    if pet:
        from .evidence import companions, recorded_ids
        res = reconcile(pet, exh or [], recorded=recorded_ids(cfg), derived=companions(cfg),
                        index=lambda ctx: section(cfg, ctx, cid, cat))
        data = res.get("criterion_index")
    if not (data or {}).get("mapped"):
        if not (filing and idx):
            return None
        out = [WORDS["s_absent"] % (cid, idx.get("words"), idx.get("page_date"), idx.get("read"))]
        say("g_absent", cid, idx.get("words"), idx.get("page_date"), idx.get("read"))
        per = {}
        for g in (data or {}).get("groups") or ():
            per[g["doc"]] = per.get(g["doc"], 0) + 1
        if per:
            doc = max(sorted(per), key=lambda d: per[d])
            out.append(WORDS["s_groups"] % (doc, per[doc]))
        return out, {"absent": True}
    if data["partial"]:
        say("g_partial", data["cover"], data["on_disk"])
        return [WORDS["s_partial"] % (data["cover"], data["on_disk"])], {}
    if not data["compared"]:
        say("g_nothing", data["mapped"])
        return [WORDS["s_nothing"] % data["mapped"]], {}
    n = len(data["certain"])
    if n:
        ids = list(data["certain"])
        say("g_red", n, ", ".join(ids[:G_SHOWN]) + (" and %d more" % (n - G_SHOWN) if n > G_SHOWN else ""))
        out = [WORDS["s_red"] % (n, "🔴" if filing else "🟡")] + ["      " + ln for ln in data["certain_lines"][:SHOW]]
        if n > SHOW:
            out.append(WORDS["s_more"] % (n - SHOW))
        out.append(WORDS["s_all"])
        return out, {"gate": bool(filing), "count": n}
    m = len(data["read_lines"])
    if m:
        say("g_read", m)
        return [WORDS["s_read"] % m], {"count": m}
    say("g_ok", data["mapped"])
    return [WORDS["s_ok"] % data["mapped"]], {}


def signer_lines(cfg):
    """K394e3 (design K394e2 D17): step [17]'s state as `close --filing` computes it, as the one line the signer's page
    carries (`signer._must_read`, through result «exhibit_index_lines» the check command fills) - [] when [17] prints
    nothing. Step [18] (how the files travel to an online upload) is never on the page: Form I-140 Part 8 certifies the
    information submitted, not a file's format, and krokai does not know the filing's route (K336)."""
    out = []
    close_lines(cfg, filing=True, signer=out)
    return out
