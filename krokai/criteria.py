"""krokai petition init / choose / confirm / status - the part of the petition workspace that knows the LAW (K266c).

Why it exists: K266b made a letter's sections a mechanical object (they split and join byte for byte, and `check` reads
the letter while it holds them), but the workspace knew nothing about which legal elements the letter argues. A drafter
works one criterion at a time; before filing the question is which criteria are argued, by which sections, on what
evidence, under which banked rule - and what is still missing. This module answers it from DECLARATIONS on the
sections, never from the letter's headings: measured on a real NIW letter (K266 part 1), one legal element is argued in
two or three parts and one part argues all three prongs, and the same heading level is an h1, an h3 and a bold line in
turn. So a section DECLARES the criteria it argues, in its krokai block:

    <!-- krokai:section
    argues: prong-1, prong-2
    evidence: B-3, F-012
    rule: §P-1
    summary: the drafter's own words on what the section argues
      (a line that opens with a space continues the key above)
    summary_of: <set by `krokai petition confirm`>
    written_from: <set by `krokai petition confirm --from`>
    -->

The block is never letter text: the draft reader blanks it in a sections folder and `assemble` strips it (K266b).

🔴 The rule's words are NEVER written into a section. `rule:` names bank entry ids; `status <criterion>` prints the
entry's words from the bank (sliced from the user's copy by `bank add`, with the law file's dates). A section that
carried the law's text would hold a second copy that goes stale after a refresh - and `check` would read it as a
quotation in the letter. An assistant retyping the law is the failure the bank exists to stop; a criterion with no
banked entry says so and prints a ready `bank add` command (a dry run) whose anchors come from the paragraph the
subsection reader locates in the user's own copy - only where that reading is unshared («exists»).

🔴 Evidence counts only where the matter holds it: an exhibit id when a file under «exhibits» carries it (the reader
`krokai facts add` uses), a fact id when the fact bank holds it. A listed exhibit with no file is a promise, not
evidence, and `choose` writes nothing when ANY id it is given is unknown - a typo written beside a good id would pass
for evidence.

A criterion is CHOSEN when a section argues it - there is no second list to drift from the blocks. Criterion ids are
the category file's `criteria[].id` plus the structure it holds without ids: `base` (NIW base eligibility),
`one-time`, `comparable`, `prong-1`..`prong-N`, `final-merits`.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re

from . import workspace as W

# K440c (K440b D1): «route» - the base routes a section argues (EB-2 NIW: 8 C.F.R. § 204.5(k)(3)), several = argued in
# the alternative; the values are the category's own (`routes_of`), written by `petition choose base --route`
KEYS = ("argues", "route", "evidence", "rule", "summary", "summary_of", "written_from")
LISTS = ("argues", "route", "evidence", "rule", "written_from")
STRUCTURAL = ("base", "one-time", "comparable", "final-merits")
HASH = 16                                     # hex of a sha256 kept in a block: change detection, not security
FROM_WORDS, TO_WORDS = 8, 6                   # a ready `bank add` command's anchors: unique enough, short enough to read
_KEY_LINE = re.compile(r"([A-Za-z_][A-Za-z0-9_-]{0,31})\s*:\s?(.*)$")
_SPLIT = re.compile(r"[,\s]+")
_PRONG = re.compile(r"prong-\d{1,2}$")
_FACT = re.compile(r"F-\d{1,4}$", re.I)
_LEAD = re.compile(r"(\d+)-")


def _h(data):
    return hashlib.sha256(data).hexdigest()[:HASH]


# ------------------------------------------------------------------------------------------------ criterion ids
def ids(cat):
    """`[(id, group, label, [addresses])]` in reading order. ValueError when a criteria id is a structural id."""
    th = cat.get("threshold") if isinstance(cat.get("threshold"), dict) else {}
    pr = cat.get("prongs") if isinstance(cat.get("prongs"), dict) else {}

    def addrs(items):
        return [it["address"] for it in items or () if isinstance(it, dict) and it.get("address")]

    def label(items, default):
        for it in items or ():
            if isinstance(it, dict) and it.get("label"):
                return it["label"]
        return default
    out = []
    if addrs(cat.get("base")):
        from .slots import BASE_LABEL                       # K440c2: one home, the slot block's first line reads it too
        out.append(("base", "base", BASE_LABEL, addrs(cat.get("base"))))
    one = th.get("one_time")
    if isinstance(one, dict) and one.get("address"):
        out.append(("one-time", "threshold", one.get("label") or "One-time achievement", [one["address"]]))
    for it in cat.get("criteria") or ():
        if isinstance(it, dict) and it.get("id"):
            out.append((it["id"], "criteria", it.get("label") or "", [it["address"]] if it.get("address") else []))
    if addrs(cat.get("comparable")):
        out.append(("comparable", "comparable", label(cat.get("comparable"), "Comparable evidence"),
                    addrs(cat.get("comparable"))))
    paddr = addrs([pr.get("decision")]) + addrs(pr.get("guide"))
    from .petitions import prongs_of               # K377c: the prongs' ids from the data (GB-U3), old files by order
    for pid, lab in prongs_of(cat):
        out.append((pid, "prongs", lab, paddr))
    if addrs(cat.get("final_merits")):
        out.append(("final-merits", "final_merits", label(cat.get("final_merits"), "Final merits"),
                    addrs(cat.get("final_merits"))))
    seen = set()
    for i, _g, _l, _a in out:
        if i in seen or (_PRONG.match(i) and _g == "criteria"):
            raise ValueError("petition category %r: the id %r stands twice - a criteria id may not be a structural id "
                             "(%s, prong-N)" % (cat.get("id"), i, ", ".join(STRUCTURAL)))
        seen.add(i)
    return out


def routes_of(cat):
    """K440c (K440b D1): `[(route id, label, address)]` - the base entries that name a route (EB-2 NIW's three of 8 C.F.R.
    § 204.5(k)(3)), in the file's order; [] for a category without them. The route a section argues is a STATEMENT in
    its block (`route:`), never inferred from its evidence: the base turns on which route the letter argues."""
    return [(it["route"], it.get("label") or "", it.get("address") or "") for it in cat.get("base") or ()
            if isinstance(it, dict) and isinstance(it.get("route"), str) and it["route"]]


def count_route(cat):
    """The route the criteria count belongs to - the base route at the threshold's own address (EB-2 NIW: (k)(3)(ii),
    exceptional ability) - or None."""
    th = cat.get("threshold") if isinstance(cat.get("threshold"), dict) else {}
    return next((r for r, _l, a in routes_of(cat) if a and a == th.get("address")), None)


def declared_routes(sp):
    """The routes the sections declare, `[(section file, [route ids])]` in the manifest's order (a section with none
    left out)."""
    return [(s["file"], list(s["fields"].get("route") or ())) for s in getattr(sp, "secs", None) or ()
            if s["fields"].get("route")]


def base_routes(cat, secs):
    """K440c4: the category's base routes the BASE sections declare (the category's order, each once); `secs` the
    workspace's sections (`_Space.secs`), [] with none - one reading for the count's state (`_route_state`) and for the
    slots asked on a route (`slots.off_route`)."""
    mine = {r for s in secs or () if "base" in (s["fields"].get("argues") or ()) for r in s["fields"].get("route") or ()}
    return [r for r, _l, _a in routes_of(cat) if r in mine]


def _seen(cfg, cat, crit_id, bank, secs=None):
    """`_slot_seen`, and K440c4 (K440c2 L2) for the base: «routes» - the routes its sections declare, which the slot
    report sets against each slot's own (`slots.off_route`: a job after the degree is not asked on the degree route
    alone). The three readers of a slot report call this one (`status`, `_one`, the map)."""
    seen = _slot_seen(cfg, cat, crit_id, bank)
    if crit_id == STRUCTURAL[0] and routes_of(cat):
        seen = dict(seen or {}, routes=base_routes(cat, secs))
    return seen


def _route_state(sp, argued):
    """`(routes, count route, open)`: the category's routes a BASE section declares (the category's order, each once),
    the route the criteria count belongs to, and whether that count's step is open - its route declared, or no route
    declared while a section argues a criterion of the count.
    🔴 K440c: k439z2's pin calls `_threshold` with a bare namespace holding the category only - the first draft read
    `sp.secs` and the full selftest died with no summary; a space with no sections declares no route."""
    got = base_routes(sp.cat, getattr(sp, "secs", None))
    cr = count_route(sp.cat)
    crit = [i for i, g, _l, _a in ids(sp.cat) if g == "criteria"]
    return got, cr, (cr in got) if got else any(c in argued for c in crit)


# ------------------------------------------------------------------------------------------------ the block
def read_block(data):
    """`(fields, extra, problem)` for a section file's bytes. `fields` {key: [ids] for LISTS, str otherwise}; `extra`
    [(key or None, raw line)] - an unknown key, or a line that is neither «key: value» nor indented (None); `problem`
    «unclosed» / «near» (`workspace.letter_text`) or None. No block -> ({}, [], None)."""
    i = 3 if data.startswith(W.BOM) else 0
    if not data.startswith(W._OPENER_B, i):
        return {}, [], W.letter_text(data)[1]
    j = data.find(W._CLOSER_B, i + len(W._OPENER_B))
    if j < 0:
        return {}, [], "unclosed"
    pairs, cur = [], None
    for line in data[i + len(W._OPENER_B):j].decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        if line[:1] in (" ", "\t") and cur is not None:
            cur[1] = (cur[1] + " " + line.strip()).strip()
            continue
        m = _KEY_LINE.match(line.strip())
        cur = [m.group(1).lower(), m.group(2).strip()] if m else [None, line.strip()]
        pairs.append(cur)
    fields, extra = {}, []
    for k, v in pairs:
        if k in LISTS:
            got = fields.setdefault(k, [])
            got += [t for t in _SPLIT.split(v) if t and t not in got]
        elif k in KEYS:
            fields[k] = (fields[k] + " " + v).strip() if fields.get(k) else v
        else:
            extra.append((k, v))
    return fields, extra, None


def render_block(fields, extra, nl="\n"):
    lines = [W.OPENER]
    for k in KEYS:
        v = fields.get(k)
        if v:
            lines.append("%s: %s" % (k, ", ".join(v) if k in LISTS else v))
    lines += ["%s: %s" % (k, v) if k else v for k, v in extra]
    lines.append(W.CLOSER)
    return (nl.join(lines) + nl).encode("utf-8")


def with_block(data, fields, extra):
    """The section's bytes with its block replaced by (or opened with) the rendered one - the letter text unchanged
    (asserted: a writer that moved a letter byte would break the assembly record and K266b's skip)."""
    bom = W.BOM if data.startswith(W.BOM) else b""
    rest = data[len(bom):]
    nl = "\r\n" if b"\r\n" in rest else "\n"
    if rest.startswith(W._OPENER_B):
        end = rest.find(W._CLOSER_B, len(W._OPENER_B)) + len(W._CLOSER_B)
        end += 2 if rest.startswith(b"\r\n", end) else 1 if rest.startswith(b"\n", end) else 0
        rest = rest[end:]
    out = bom + render_block(fields, extra, nl) + rest
    if W.letter_text(out)[0] != W.letter_text(data)[0]:
        raise ValueError("the block writer would change the section's letter text - nothing written")
    return out


# ------------------------------------------------------------------------------------------------ the workspace
class _Space(object):
    """The workspace as `status` reads it: manifest, category, every section's block."""

    def __init__(self, cfg):
        self.cfg, self.ws = cfg, W.workspace_dir(cfg)
        self.mp = os.path.join(self.ws, W.MANIFEST) if self.ws else None
        self.m, self.problems, self.cat, self.secs = None, [], None, []

    def load(self, printer, need_category=True):
        """0 when loaded; else the exit code after printing why."""
        if not self.mp or not os.path.isfile(self.mp):
            printer("🔴 No petition workspace in this matter (%s). Start one: krokai petition init <category> (a new "
                    "letter), or krokai petition split <letter> --at <line> ... (an existing one)"
                    % (W._rel(self.mp, self.cfg.root) if self.mp else "it has no tier A folder"))
            return 2
        self.m, self.problems = W.load_manifest(self.cfg, self.ws)
        if self.m is None or self.problems:
            for p in self.problems:
                printer("🔴 %s: %s" % (W._rel(self.mp, self.cfg.root), p))
            return 1
        cid = self.m.get("category")
        if cid:
            from .petitions import load
            try:
                self.cat = load(cid)
                ids(self.cat)
            except ValueError as e:
                printer("🔴 %s: %s" % (W._rel(self.mp, self.cfg.root), e))
                return 1
        elif need_category:
            printer("🔴 The workspace names no petition category yet: krokai petition init <category> (krokai library "
                    "--category lists them)")
            return 2
        sdir = os.path.join(self.ws, W.SECTIONS)
        for e in self.m.get("order") or []:
            p = os.path.join(sdir, e["file"])
            try:
                data = W._read(p)
            except OSError:
                self.secs.append({"file": e["file"], "path": p, "kind": e.get("kind"), "data": None, "fields": {},
                                  "extra": [], "problem": "missing"})
                continue
            f, x, prob = read_block(data)
            self.secs.append({"file": e["file"], "path": p, "kind": e.get("kind"), "data": data, "fields": f,
                              "extra": x, "problem": prob, "text": W.letter_text(data)[0]})
        return 0

    def section(self, name):
        base = os.path.basename((name or "").replace("\\", "/"))
        for s in self.secs:
            if s["file"].lower() == base.lower():
                return s
        return None

    def unwritten(self):
        """K335: the section files that declare criteria and hold no letter text yet - the predicate of `status`'s
        «declared, not written» line (K332), in one home. K447: «letter text» is `workspace.gives_text` - a byte-order
        mark or invisible characters alone are no text (`bytes.strip()` had read them as written)."""
        return {s["file"] for s in self.secs if s["data"] is not None and s["fields"].get("argues")
                and not W.gives_text(s.get("text") or b"")}

    def argued(self, written=False):
        """{criterion id: [section names]} - the sections that DECLARE it («argues:»). With `written`, only the
        sections that hold letter text (K335: a section declared and not written argues nothing yet). K405d's
        register compares a person's statements with the declarations (its case C1 IS three declared, empty
        sections) - it reads the default."""
        out, skip = {}, (self.unwritten() if written else ())
        for s in self.secs:
            if s["file"] in skip:
                continue
            for c in s["fields"].get("argues") or ():
                out.setdefault(c, []).append(s["file"])
        return out

    def declared(self, bank):
        """K394e3 (design K394e2 D10): {section file: [(fact id or None, exhibit id or None)]} for each section whose
        block declares both «argues» and «evidence» - the one home of the join the exhibit index compares with the list
        (`exhibit_index.section`) and `petition map --json` lists per criterion: a second copy of it would drift. A fact
        id the fact bank holds stands for the exhibit it was sliced from (None when its entry names none); any other
        token is read as an exhibit id; a token that is neither is left out (`petition status` names unknown ids)."""
        from .facts import exhibit_id, fid
        bank, out = bank or {}, {}
        for s in self.secs:
            if s.get("data") is None or not (s["fields"].get("argues") and s["fields"].get("evidence")):
                continue
            got = out.setdefault(s["file"], [])
            for tok in s["fields"]["evidence"]:
                f = fid(tok) if _FACT.match(tok) else None
                if f and f in bank:
                    got.append((f, exhibit_id(bank[f].get("exhibit") or "") or None))
                    continue
                x = exhibit_id(tok)
                if x:
                    got.append((None, x))
        return out

    def save(self):
        W._write(self.mp, W._manifest_bytes(self.m))

    def view(self):
        """K405d: what `decision_register` compares a person's statements with (its docstring names the keys) - the
        base, the prongs and the final merits are argued in every petition of the category, so only the rest is a
        choice."""
        known = ids(self.cat)
        argued = self.argued()
        written = {}
        for c, files in argued.items():
            ts = [os.path.getmtime(s["path"]) for s in self.secs if s["file"] in files and os.path.isfile(s["path"])]
            if ts:
                written[c] = max(ts)
        empty = self.unwritten()                   # K335b: `krokai decide` names its sections as `status` does
        return {"category": self.cat["id"], "known": [i for i, *_r in known],
                "choosable": [i for i, g, _l, _a in known if g in ("criteria", "threshold", "comparable")],
                "argued": argued, "written": written, "where": {c: _where(f, empty) for c, f in argued.items()}}


def workspace_view(cfg):
    """K405d: the petition workspace as the decision register compares it, or None - no workspace, or one that cannot be
    read or names no category (`petition status` says why)."""
    ws = W.workspace_dir(cfg)
    if not ws or not os.path.isfile(os.path.join(ws, W.MANIFEST)):
        return None
    sp = _Space(cfg)
    if sp.load(lambda *_a: None):
        return None
    return sp.view()


def decisions_told(cfg):
    """K405d (design K405b D13): result.json «decision_register».«told».«criteria» - None with neither a workspace nor
    a register."""
    from . import decision_register as DR
    state, problems, exists = DR.load(cfg.root)
    return DR.told(workspace_view(cfg), state, problems, exists)


def _decisions(cfg, sp):
    """K405d (design K405b D8): (comparison, problems) for a loaded workspace - (None, []) when the register cannot be
    read at all; the lines are printed beside the step, never into `status`'s findings (D7: no exit reads them)."""
    from . import decision_register as DR
    try:
        state, problems, _exists = DR.load(cfg.root)
        return DR.compare(state, sp.view()), problems
    except (OSError, ValueError, KeyError, TypeError):
        return None, []


# ------------------------------------------------------------------------------------------------ evidence
class Evidence(object):
    """What the matter holds for an evidence id - the readers `krokai facts add` uses."""

    def __init__(self, cfg):
        self.cfg, self._facts, self._scans = cfg, None, {}

    def _fact_bank(self):
        if self._facts is None:
            from .facts import read_bank
            self._facts = read_bank(self.cfg.abs(self.cfg["fact_bank"])) or {}
        return self._facts

    def files(self, eid):
        from .evidence import recorded_ids
        from .exhibit_check import DEFAULT_SERIES, scan_exhibit_dir, with_recorded
        letter = eid.split("-")[0]
        if letter not in self._scans:
            got = {}
            recorded = recorded_ids(self.cfg)            # K403: the evidence record's ids beside the file names
            for d in self.cfg["exhibits"]:               # K092: the id's own series is read even where none declares it
                fs, _probs = scan_exhibit_dir(self.cfg.abs(d), series=list(DEFAULT_SERIES) + [letter])
                fs, _probs, _clash = with_recorded(fs, _probs, recorded, self.cfg.abs(d))
                for k, v in fs.items():
                    got.setdefault(k, []).extend(v)
            self._scans[letter] = got
        return self._scans[letter].get(eid, [])

    def what(self, token):
        """`(kind, id, detail)`: kind «fact» / «exhibit», or None when the matter does not hold it."""
        from .facts import exhibit_id, fid
        if _FACT.match(token):
            f = fid(token)
            e = self._fact_bank().get(f)
            if e is not None:
                return "fact", f, ("fact, from %s" % e["exhibit"]) if e.get("exhibit") else "fact"
        eid = exhibit_id(token)
        if not eid:
            return None, token, "neither an exhibit id nor a fact id"
        n = len(self.files(eid))
        if n:
            return "exhibit", eid, "exhibit, %d file(s)" % n
        return None, eid, "no file carries %s under %s%s" % (
            eid, ", ".join(self.cfg["exhibits"]) or "«exhibits» (none listed)",
            ", and the fact bank holds no %s" % fid(token) if _FACT.match(token) else "")


# ------------------------------------------------------------------------------------------------ the bank
def _bank(cfg):
    from .coverage import parse_bank_entries
    try:
        with io.open(cfg.abs(cfg["bank"]), encoding="utf-8") as fh:
            return parse_bank_entries(fh.read())
    except OSError:
        return []


def _addr_key(address, packs):
    """The comparable form of an address: ('path', kind, key, sec, path) for a section path, ('key', key) for a source
    named whole (a decision), None when the packs read nothing."""
    from .subsections import hits_of
    from .petitions import _key
    hs = [h for h in hits_of(address, packs) if h.get("key")]
    if hs:
        return ("path", hs[0]["kind"], tuple(hs[0]["key"]), hs[0]["sec"], tuple(hs[0]["path"]))
    k = _key(address, packs)
    return ("key", k) if k else None


def _covers(crit, entry):
    """True when the bank entry's address is the criterion's address or a paragraph inside it (a decision: the same
    decision, any page)."""
    if not crit or not entry:
        return False
    if crit[0] == "key" or entry[0] == "key":
        return crit[0] == entry[0] == "key" and crit[1] == entry[1]
    return crit[1:4] == entry[1:4] and entry[4][:len(crit[4])] == crit[4]


def entries_for(addresses, declared, bank, packs):
    """The bank entries of a criterion: those whose address the criterion's addresses cover, then those its sections
    name in `rule:`. `[(entry, why)]` + the declared ids the bank lacks."""
    keys = [_addr_key(a, packs) for a in addresses]
    out, seen = [], set()
    for e in bank:
        ek = _addr_key(e.get("address") or "", packs)
        if any(_covers(k, ek) for k in keys):
            out.append((e, "address"))
            seen.add(e["id"])
    have = {e["id"]: e for e in bank}
    gone = []
    for i in declared:
        if i in seen:
            continue
        if i in have:
            out.append((have[i], "rule:"))
            seen.add(i)
        else:
            gone.append(i)
    return out, gone


# ------------------------------------------------------------------------------------------------ init
def init(cfg, cid, printer=print):
    """`krokai petition init <category>`: a new workspace (the manifest, an empty order, no section file), or the
    category set on a workspace `split` made. 0 written / already set, 1 refused, 2 could not run."""
    from .petitions import load
    try:
        cat = load(cid)
        known = ids(cat)
    except ValueError as e:
        printer("🔴 %s" % e)
        return 2
    sp = _Space(cfg)
    if not sp.ws:
        printer("🔴 This matter has no tier A folder (casefile.json «drafts»): the petition workspace lives there.")
        return 2
    if os.path.isfile(sp.mp):
        sp.m, sp.problems = W.load_manifest(cfg, sp.ws)
        if sp.m is None or sp.problems:
            for p in sp.problems:
                printer("🔴 %s: %s" % (W._rel(sp.mp, cfg.root), p))
            return 1
        have = sp.m.get("category")
        if have and have != cid:
            printer("🔴 The workspace already argues %s - one category per workspace (start another matter for %s)."
                    % (have, cid))
            return 1
        if have == cid:
            printer("The workspace already argues %s - nothing changed." % cid)
            _category_homes(cfg, printer)
            _filing_profile(cfg, printer, set_it=False)     # K398: named, never rewritten - «nothing changed» holds
            return 0
        sp.m["category"], sp.m["category_read_on"] = cid, (cat.get("read") or {}).get("on")
        sp.save()
        printer("%s: the category is now %s · %s (its %d section(s) declare nothing yet)."
                % (W._rel(sp.mp, cfg.root), cid, cat["title"], len(sp.m.get("order") or [])))
        printer("Declare what each section argues: krokai petition choose <criterion> --evidence <ids> --section <file>")
    else:
        sdir = os.path.join(sp.ws, W.SECTIONS)
        there = [n for n in (os.listdir(sdir) if os.path.isdir(sdir) else []) if n.lower().endswith(W.TEXT_EXT)]
        if there:
            printer("🔴 %s holds %d section file(s) and no manifest - move them out, or start from a letter with krokai "
                    "petition split" % (W._rel(sdir, cfg.root), len(there)))
            return 1
        os.makedirs(sp.ws, exist_ok=True)
        letter = W._rel(os.path.join(sp.ws, "%s-letter.md" % cid), cfg.root)
        sp.m = {"_doc": W.DOC, "schema": W.SCHEMA, "category": cid,
                "category_read_on": (cat.get("read") or {}).get("on"), "letter": letter, "order": []}
        sp.save()
        printer("%s written: %s · %s; the letter will be %s (krokai petition assemble writes it)."
                % (W._rel(sp.mp, cfg.root), cid, cat["title"], letter))
    _category_homes(cfg, printer)
    printer("Every criterion is a candidate until a section argues it:")
    for i, _g, lab, _a in known:
        printer("   %-24s %s" % (i, lab))
    _filing_profile(cfg, printer)
    printer("Next: krokai petition choose <criterion> --evidence <exhibit or fact ids> - a section only for a "
            "criterion with evidence the matter holds; krokai petition status - what is argued and what is missing.")
    return 0


def _category_homes(cfg, printer, indent=""):
    """K405c2 (design K405b D9): when the matter's homes of its category disagree - the attorney's questionnaire answer,
    the workspace, the questionnaire's and the request list's headers - one 🟡 line names each; nothing is refused
    (X11) and nothing changed. Returns the line (or None)."""
    from .request_list import category_line
    cl = category_line(cfg)
    if cl:
        printer(indent + cl)
    return cl


# 🔴 K398 (2026-12-16, both Fable reviewers of K397: f52 item 8, f5 section 3): `init` writes «decision_profile»
# «compat», which decision.py itself calls red by construction for a petition that quotes its evidence (compat asks an
# evidence quotation of the LAW corpus - 680 of 725 counted rows on real papers); the tool's first advice to every
# petition matter was to switch profile, and under compat a deliverable kept in tier C still exited 0. A new petition
# workspace now sets «filing» in casefile.json and says so; a matter without a workspace keeps compat (a law-only memo
# is not a filing, and hooks / CI of old matters read the old codes). Only the one line `init` wrote is rewritten -
# never the user's other settings - and the file is read back before it replaces the old one.
_COMPAT_LINE = '"decision_profile": "compat"'


def _filing_profile(cfg, printer, set_it=True):
    """Set casefile.json «decision_profile» to «filing» when it is «compat» (`set_it`), else name the line to change;
    returns True when the file was rewritten."""
    if cfg.get("decision_profile") != "compat":
        return False
    path = cfg.path
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
        text = raw.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        text = None
    how = ("casefile.json «decision_profile» is «compat» - a petition matter decides by «filing»: an evidence "
           "quotation goes by its own exhibit, and `check` exits 1 / 3 / 4 while something blocks filing")
    if not set_it or text is None or text.count(_COMPAT_LINE) != 1:
        printer("🟡 %s; write \"decision_profile\": \"filing\" there by hand." % how)
        return False
    new = text.replace(_COMPAT_LINE, '"decision_profile": "filing"')
    try:
        if json.loads(new).get("decision_profile") != "filing":
            raise ValueError("read back %r" % json.loads(new).get("decision_profile"))
        W._write(path, new.encode("utf-8"))
    except (OSError, ValueError) as exc:
        printer("🟡 %s; it could not be set (%s) - write \"decision_profile\": \"filing\" there by hand." % (how, exc))
        return False
    printer("casefile.json: «decision_profile» is now «filing» - every `check` decides by the filing decision: an "
            "evidence quotation goes by its own exhibit, and the exit code is 1 / 3 / 4 while something blocks filing "
            "(«compat» there gives the old codes back).")
    return True


# ------------------------------------------------------------------------------------------------ choose
def choose(cfg, criterion, evidence, section=None, rules=(), printer=print, routes=()):
    """`krokai petition choose <criterion> --evidence <ids> [--section <file>] [--rule <bank ids>] [--route <r>]`: declare
    that a section argues the criterion on that evidence - a new section file, or (`--section`) an existing one. Nothing
    is written when any id is unknown. 0 written, 1 refused, 2 could not run (an unknown criterion or route)."""
    sp = _Space(cfg)
    rc = sp.load(printer)
    if rc:
        return rc
    known = {i: (g, lab, a) for i, g, lab, a in ids(sp.cat)}
    if criterion not in known:
        printer("🔴 %s is not a criterion of %s. Its ids: %s" % (criterion, sp.cat["id"], ", ".join(known)))
        return 2
    # K440c (K440b D1): the route is the base's alone and comes from the category's closed list - a value outside it
    # would sit in the block as a route no reader knows; nothing is written
    rts = [t for x in routes or () for t in _SPLIT.split(x) if t]
    if rts:
        allowed = [r for r, _l, _a in routes_of(sp.cat)]
        if criterion != "base" or not allowed:
            printer("🔴 --route names the route a base section argues - %s; nothing written" % (
                "%s has no base routes" % sp.cat["id"] if not allowed else "give it with the criterion base, not %s"
                % criterion))
            return 2
        odd = [r for r in rts if r not in allowed]
        if odd:
            printer("🔴 %s: not a route of %s - its routes: %s; nothing written" % (
                ", ".join(odd), sp.cat["id"], "; ".join("%s (%s)" % (r, a) for r, _l, a in routes_of(sp.cat))))
            return 2
    ev, bad = Evidence(cfg), []
    got = []
    for t in [t for x in evidence or () for t in _SPLIT.split(x) if t]:
        kind, i, detail = ev.what(t)
        if kind is None:
            bad.append("%s - %s" % (t, detail))
        elif i not in got:
            got.append(i)
    bank_ids = {e["id"] for e in _bank(cfg)}
    rl = [t for x in rules or () for t in _SPLIT.split(x) if t]
    bad += ["%s - the bank (%s) holds no entry %s" % (r, cfg["bank"], r) for r in rl if r not in bank_ids]
    if not got and not bad:
        bad.append("no evidence id given")
    if bad:
        printer("🔴 Nothing written - %d id(s) the matter does not hold:" % len(bad))
        for b in bad:
            printer("   %s" % b)
        printer("A criterion is chosen only with evidence the matter holds: an exhibit file under %s, or a fact of the "
                "fact bank (krokai facts add)." % ", ".join(cfg["exhibits"]))
        return 1
    sdir = os.path.join(sp.ws, W.SECTIONS)
    if section:
        s = sp.section(section)
        if s is None:
            printer("🔴 %s is not a section of the manifest's «order»: %s" % (section, ", ".join(
                x["file"] for x in sp.secs) or "none yet"))
            return 1
        if s["data"] is None or s["problem"]:
            printer("🔴 %s cannot take a declaration: %s" % (W._rel(s["path"], cfg.root), {
                None: "", "missing": "the file is missing", "unclosed": W._PROBLEM["unclosed"],
                "near": W._PROBLEM["near"]}[s["problem"]]))
            return 1
        f, x, data, path = dict(s["fields"]), list(s["extra"]), s["data"], s["path"]
    else:
        nums = [int(mo.group(1)) for mo in (_LEAD.match(e["file"]) for e in sp.m["order"]) if mo]
        name = "%02d-%s.md" % (max(nums + [len(sp.m["order"])]) + 1, criterion)
        path, f, x, data = os.path.join(sdir, name), {}, [], b""
        if os.path.exists(path):
            printer("🔴 %s exists and is not in the manifest's order - nothing written" % W._rel(path, cfg.root))
            return 1
    for k, new in (("argues", [criterion]), ("route", rts), ("evidence", got), ("rule", rl)):
        cur = list(f.get(k) or [])
        if cur or new:
            f[k] = cur + [v for v in new if v not in cur]
    out = with_block(data, f, x)
    os.makedirs(sdir, exist_ok=True)
    if section:
        W._write(path, out)
        for e in sp.m["order"]:
            if e["file"] == os.path.basename(path) and not e.get("kind"):
                e["kind"] = "criterion"
    else:
        with open(path, "xb") as fh:
            fh.write(out)
        sp.m["order"].append({"file": os.path.basename(path), "kind": "criterion"})
    sp.save()
    printer("%s argues %s (%s) - evidence %s%s%s." % (W._rel(path, cfg.root), criterion, known[criterion][1],
                                                       ", ".join(f["evidence"]),
                                                       "; rule %s" % ", ".join(f["rule"]) if f.get("rule") else "",
                                                       "; route %s" % ", ".join(f["route"]) if f.get("route") else ""))
    if not section:
        printer("A new section, last in the manifest's «order» (move it there by hand). Write the argument below its "
                "block; the block is never letter text.")
    # K405d (design K405b D8): the section records what is argued, never who chose it - say so when no person's
    # statement covers the criterion, and when one says NOT to argue it; never a refusal (D7)
    cmp, _probs = _decisions(cfg, sp)
    if cmp is not None and criterion in set(sp.view()["choosable"]):
        d = cmp["per"].get(criterion)
        if d is None:
            printer("%s; none is recorded for %s - `krokai decide criteria` records what the attorney states (krokai "
                    "verifies no one)." % ("Which criteria the letter argues is the attorney's decision", criterion))
        elif not d["argue"]:
            printer("🟡 line %d of the decision register records NOT to argue %s (stated by %s, typed: %s) - this "
                    "section now argues it." % (d["line"], criterion, d["by"], d["typed_by"]))
    printer("Next: krokai petition status %s - its rule's words from the bank, and what is missing." % criterion)
    return 0


# ------------------------------------------------------------------------------------------------ confirm
def confirm(cfg, section, frm=(), printer=print):
    """`krokai petition confirm <section> [--from <section> ...]`: the drafter has read the section and its `summary:`
    says what it argues now (`summary_of`); with `--from`, the section is written from those sections' summaries as
    they stand now (`written_from`). 0 written, 1 refused, 2 could not run."""
    sp = _Space(cfg)
    rc = sp.load(printer, need_category=False)
    if rc:
        return rc
    s = sp.section(section)
    if s is None or s["data"] is None or s["problem"]:
        printer("🔴 %s: %s" % (section, "not a section of the manifest's «order»" if s is None else
                               "the file is missing" if s["data"] is None else W._PROBLEM[s["problem"]]))
        return 1
    if not s["fields"].get("summary"):
        printer("🔴 %s has no «summary:» line in its block - write the summary first, then confirm it."
                % W._rel(s["path"], cfg.root))
        return 1
    pairs, bad = [], []
    for n in [t for x in frm or () for t in _SPLIT.split(x) if t]:
        o = sp.section(n)
        if o is None or o is s:
            bad.append("%s - %s" % (n, "the section itself" if o is s else "not a section of the order"))
        elif not o["fields"].get("summary"):
            bad.append("%s - it has no «summary:» line" % o["file"])
        elif _from_path(sp, o["file"], s["file"]):
            # 🔴 K335 (Codex 2026-12-11, re-measured by K335 on main 7b011d6): 01 from 02, 02 from 03, 03 from 01 - each
            # confirm exited 0 and the letter assembled; a summary written from summaries that rest on it rests on none.
            bad.append("%s - a cycle: %s (each written from the next) - confirm it from sections outside the cycle"
                       % (o["file"], " <- ".join([s["file"]] + _from_path(sp, o["file"], s["file"]))))
        else:
            pairs.append("%s=%s" % (o["file"], _h(o["fields"]["summary"].encode("utf-8"))))
    if bad:
        printer("🔴 Nothing written:")
        for b in bad:
            printer("   %s" % b)
        return 1
    f = dict(s["fields"])
    f["summary_of"] = _stamp(s)
    if pairs:
        f["written_from"] = pairs
    W._write(s["path"], with_block(s["data"], f, s["extra"]))
    printer("%s: its summary is confirmed for its text as it stands now%s." % (
        W._rel(s["path"], cfg.root), " - written from %s" % ", ".join(p.split("=")[0] for p in pairs) if pairs else ""))
    return 0


def _stamp(s):
    """K335b: the «summary_of» value `confirm` writes - the hash of the section's letter text, «+», the hash of its
    summary (as `read_block` joins it, the way «written_from» hashes a summary).
    🔴 K335b (Codex 2026-12-11, re-measured by K335 on main 7b011d6): the value held the TEXT's hash only - a summary
    edited after its confirmation, its text untouched, still read confirmed. A krokai older than K335b compares the
    whole value with the text's hash and reads this one as «its text changed» (yellow); this one reads an older value
    as a confirmation that never bound the summary (`_summary_notes`)."""
    return "%s+%s" % (_h(s["text"]), _h((s["fields"].get("summary") or "").encode("utf-8")))


_SUMMARY_OF = re.compile(r"([0-9a-f]{%d})(?:\+([0-9a-f]{%d}))?\Z" % (HASH, HASH))


def _rests_on(sp, name):
    """K335b: the sections that rest on `name` through «written_from» - written from it, or from a section written from
    it - nearest first; a cycle stops at a section already named."""
    out, todo, seen = [], [name.lower()], {name.lower()}
    while todo:
        here = todo.pop(0)
        for s in sp.secs:
            low = s["file"].lower()
            if low not in seen and any(p.partition("=")[0].lower() == here for p in s["fields"].get("written_from") or ()):
                seen.add(low)
                out.append(s["file"])
                todo.append(low)
    return out


def _from_path(sp, start, goal):
    """K335: [start, ..., goal] along «written_from» (a section written from another's summary, `confirm --from`), or
    None - the chain by which `start` rests on `goal`. Names compared as the order compares them (case folded)."""
    deps = {s["file"].lower(): [p.partition("=")[0] for p in s["fields"].get("written_from") or ()] for s in sp.secs}
    seen, stack = set(), [[start]]
    while stack:
        path = stack.pop()
        here = path[-1].lower()
        if here == goal.lower():
            return path
        if here in seen:
            continue
        seen.add(here)
        stack += [path + [n] for n in deps.get(here, ())]
    return None


def _cycles(sp):
    """K335: each cycle of «written_from» once, as [a, b, ..., a] - a block written by hand or by a krokai older than
    K335, which refuses one in `confirm`."""
    out, done = [], set()
    for s in sp.secs:
        for pair in s["fields"].get("written_from") or ():
            path = _from_path(sp, pair.partition("=")[0], s["file"])
            key = frozenset(n.lower() for n in path or ())
            if path and key not in done:
                done.add(key)
                out.append([s["file"]] + path)
    return out


# ------------------------------------------------------------------------------------------------ status
def _letter_state(cfg):
    from .run import iter_drafts
    pet = {}
    for _x in iter_drafts(cfg, petition=pet):
        pass
    return pet


def _summary_notes(sp):
    """[(severity, line)] for summaries and holistic sections (D6)."""
    out, older = [], []

    def after(s):                                          # K335b: a section further down the chain, named once
        down = _rests_on(sp, s["file"])
        return (" · resting on it in turn: %s - re-read after %s" % (", ".join(down), s["file"])) if down else ""
    for s in sp.secs:
        f = s["fields"]
        if s["data"] is None:
            continue
        mo = _SUMMARY_OF.match(f.get("summary_of") or "")
        text_ok = bool(mo) and mo.group(1) == _h(s["text"])
        sum_ok = not mo or mo.group(2) is None or mo.group(2) == _h((f.get("summary") or "").encode("utf-8"))
        if f.get("summary_of") and not text_ok:
            out.append(("🟡", "%s: %s - re-read it, then krokai petition confirm %s" % (
                s["file"], "its text changed since its summary was confirmed" if sum_ok else
                "its text and its summary changed since it was confirmed", s["file"])))
        elif f.get("summary_of") and not sum_ok:
            out.append(("🟡", "%s: its summary changed since it was confirmed - re-read it against the text, then krokai "
                              "petition confirm %s" % (s["file"], s["file"])))
        elif f.get("summary_of") and mo.group(2) is None:
            older.append(s["file"])
        elif f.get("summary") and not f.get("summary_of"):
            out.append(("🟡", "%s: its summary was never confirmed (krokai petition confirm %s)" % (s["file"], s["file"])))
        for pair in f.get("written_from") or ():
            name, _sep, was = pair.partition("=")
            o = sp.section(name)
            if o is None or o["data"] is None:
                out.append(("🔴", "%s is written from %s, which is no longer a section%s" % (s["file"], name, after(s))))
            elif _h((o["fields"].get("summary") or "").encode("utf-8")) != was:
                out.append(("🟡", "%s is written from %s, whose summary changed since - re-read %s, then krokai petition "
                                  "confirm %s --from ...%s" % (s["file"], name, s["file"], s["file"], after(s))))
    if older:
        out.append(("🟡", "%d summar%s confirmed by an older krokai, which bound the text only - whether the summary "
                          "changed since is not known: %s (krokai petition confirm <section> binds both)"
                    % (len(older), "y was" if len(older) == 1 else "ies were", ", ".join(older))))
    for cyc in _cycles(sp):                                # K335: `confirm` refuses one; a block written otherwise
        out.append(("🟡", "a cycle of «written from»: %s (each written from the next) - none of them rests on a section "
                          "outside it; confirm one of them again from sections outside the cycle" % " <- ".join(cyc)))
    return out


def _where(where, empty):
    """K335: a criterion's sections as `status` and `petition map` name them - «argued in» the ones that hold letter
    text, «declared in ... - no text yet» the ones that do not. K331 measured an attorney's view reading «argued in
    01-awards.md» for a section holding only its block."""
    full = [n for n in where if n not in empty]
    none = [n for n in where if n in empty]
    out = ["argued in %s" % ", ".join(full)] if full else []
    if none:
        out.append("declared in %s - no text yet" % ", ".join(none))
    return "; ".join(out)


def _threshold(sp, argued, declared=None, offered=None):
    """(severity or None, line) for the criteria count against the category's `threshold.at_least`. `argued` is the
    WRITTEN sections' criteria (`_Space.argued(written=True)`); `declared` (all declarations) names beside the count
    the criteria a section declares and does not argue yet; `offered` ({criterion id: [fact ids]}, `slots.offered`)
    names the comparable evidence banked for each criterion - beside the count, never in it.
    🔴 K335 (K331 measured, K405 part 1 re-measured): «criteria argued: 3 of 10 - at least 3» stood over two sections
    holding only their block - the count read three where one was written. Declared is not argued: such a section
    already carries its own red «declared, not written» line, so no exit code moves with the count."""
    th = sp.cat.get("threshold") or {}
    need = th.get("at_least")
    crit = [i for i, g, _l, _a in ids(sp.cat) if g == "criteria"]
    if not need or not crit:
        return None, ""
    n = len([c for c in crit if c in argued])
    line = "criteria argued: %d of %d - at least %d (%s)" % (n, len(crit), need, th.get("address") or "")
    only = [c for c in crit + ["one-time"] if c in (declared or {}) and c not in argued]
    tail = (" · %d more declared in a section with no text yet (%s)" % (len(only), ", ".join(only))) if only else ""
    # K439z3b (K439z3 E6, K439z D6): comparable evidence stands in for a criterion the occupation does not readily
    # fit; the count keeps its number (it counts the sections that argue criteria) and names the pieces banked for
    # each criterion beside it, so a «2 of 10» is not read as the whole record - whether a piece counts in place of
    # its criterion is the attorney's reading
    if offered:
        tail += " · comparable evidence offered for %s - not counted" % ", ".join(
            "%s (%s)" % (c or "a criterion not banked", ", ".join(fs)) for c, fs in offered.items())
    # 🔴 K439z2 (K439z D6): the count is not the conclusion - the guide weighs the whole record after it (6 USCIS-PM
    # F.2(B)(1) closes on it; O-1A's M.4 the same) - and the line named no step after it, so a letter read as done at
    # «3 of 10». The category's own label and address of that step follow the count; a category with none (EB-2 NIW)
    # prints nothing. Never a word of krokai's on what the step decides
    step = next(((it.get("label"), it["address"]) for it in sp.cat.get("final_merits") or ()
                 if isinstance(it, dict) and it.get("address")), None)
    then = (" · then %s (%s)" % step) if step else ""
    if sp.cat.get("base"):
        # 🔴 K440c (K440b D1): the count is the exceptional-ability route's (8 C.F.R. § 204.5(k)(3)(ii)); a letter on a
        # degree route that also argued criteria read the count - and its step two - as if they decided its base. With
        # base routes declared and the count's not among them, the line says so and names no step after it
        got, cr, _open = _route_state(sp, argued)
        if got and cr and cr not in got:
            return ("🟡" if n else None), line + (" - only for the %s route, which no base section declares (declared: "
                                                 "%s)" % (cr, ", ".join(got))) + tail
        return ("🟡" if 0 < n < need else None), line + " - only for the %s base route" % (
            cr or "exceptional-ability") + tail + then
    tail += then
    if "one-time" in argued:
        return None, line + " - or the one-time achievement, which a section argues" + tail
    return ("🔴" if n < need else None), line + (", or the one-time achievement" if th.get("one_time") else "") + tail


def _offered(cfg, cat, fbank=False):
    """K439z3b (K439z3 E6): `slots.offered` for the count line - the fact bank read here unless the caller read it
    (`fbank` False: not read yet; None: no bank); None when the category has no comparable-evidence slot."""
    from . import slots
    if not slots.slots_of(cat, slots.COMPARABLE):
        return None
    if fbank is False:
        from .facts import read_bank
        fbank = read_bank(cfg.abs(cfg["fact_bank"])) if cfg.get("fact_bank") else None
    return slots.offered(cat, fbank) if fbank else None


def status(cfg, criterion=None, printer=print, findings=None):
    """`krokai petition status [<criterion>]` - per criterion: argued or a candidate, the sections arguing it, its
    evidence, its rule's bank entries; the threshold; the prongs; summaries and holistic sections; what is missing
    before filing. With a criterion: its rule's words FROM THE BANK, with the law file's dates, or how to bank them.
    0 a readable workspace with no red «before filing» item, 1 a red item (K398) or manifest problems, 2 no workspace /
    category / such criterion.
    K332: `findings`, a list when given, receives the «before filing» items `(severity, line)` but the letter's own
    state (not assembled, sections changed - `close` [11] names those itself): `close --filing` gates on the red ones,
    ONE home for what status calls red - never a second reading of the printed text."""
    from .citations import load_packs
    sp = _Space(cfg)
    rc = sp.load(printer)
    if rc:
        return rc
    known = ids(sp.cat)
    if criterion and criterion not in {i for i, *_r in known}:
        printer("🔴 %s is not a criterion of %s. Its ids: %s" % (criterion, sp.cat["id"],
                                                               ", ".join(i for i, *_r in known)))
        return 2
    packs = load_packs(cfg["citation_packs"])
    bank, ev, argued = _bank(cfg), Evidence(cfg), sp.argued()
    empty = sp.unwritten()                                 # K335: declared sections with no letter text yet
    pet = _letter_state(cfg)
    letter = W._rel(sp.m["_letter"], cfg.root) if sp.m.get("_letter") else "?"
    _category_homes(cfg, printer)                           # K405c2 (D9): first, when the category's homes disagree
    printer("%s · %s · category data read %s" % (sp.cat["title"], sp.cat["id"], sp.cat.get("read", {}).get("on", "?")))
    printer("workspace: %s · %d section(s) · letter %s" % (W._rel(sp.mp, cfg.root), len(sp.secs), letter))
    miss = []
    if not sp.secs:
        printer("letter: no section yet")
    elif not os.path.isfile(sp.m["_letter"]):
        printer("letter: not assembled yet - krokai petition assemble")
        miss.append(("🔴", "the letter is not assembled - krokai petition assemble, then krokai check"))
    elif pet.get("changed"):
        printer("letter: %d section(s) not in it as they stand now - krokai petition assemble" % len(pet["changed"]))
        miss.append(("🔴", "%d section(s) are not in the letter as they stand now - krokai petition assemble, then "
                           "krokai check" % len(pet["changed"])))
    elif not pet.get("layout"):
        printer("letter: it holds every section as it stands now")
    if sp.secs and os.path.isfile(sp.m["_letter"]):
        for ln in W.layout_lines(pet, cfg.root):           # K335b: the letter against the plan, beyond a changed section
            printer("letter: " + ln)
            miss.append(("🔴", ln))
    own_state = list(miss)                        # K332: the letter's state - `close` [11] prints it itself
    route_ids = [r for r, _l, _a in routes_of(sp.cat)]
    for line in pet.get("problems") or ():
        miss.append(("🔴", line))
    for s in sp.secs:
        rel = W._rel(s["path"], cfg.root)
        if s["file"] in empty:                             # K335: `_Space.unwritten`, the one home of the predicate
            # 🔴 K332 (Codex F-03, K331 row 3): three criteria «argued» by sections holding only their block - the
            # letter assembled to 0 bytes and the filing closed ALL CLEAR. Declared is not written.
            miss.append(("🔴", "%s argues %s and holds no text yet - declared, not written"
                         % (rel, ", ".join(s["fields"]["argues"]))))
        if s["problem"]:
            miss.append(("🔴", "%s: %s" % (rel, "the file is missing" if s["problem"] == "missing"
                                           else W._PROBLEM[s["problem"]])))
        for k, v in s["extra"]:
            miss.append(("🔴", "%s: %s in its block - a declaration krokai cannot read (keys: %s; a continuation line "
                               "opens with a space)" % (rel, ("unknown key «%s»" % k) if k else "the line «%s»" % v[:40],
                                                        ", ".join(KEYS))))
        for c in s["fields"].get("argues") or ():
            if c not in {i for i, *_r in known}:
                miss.append(("🔴", "%s argues «%s» - not a criterion of %s" % (rel, c, sp.cat["id"])))
        # K440c (K440b D1): a route is read only on a base section, and only from the category's own list
        for r in s["fields"].get("route") or ():
            if "base" not in (s["fields"].get("argues") or ()):
                miss.append(("🔴", "%s declares the route «%s» and argues no base - a route belongs to the base "
                                   "section" % (rel, r)))
            elif r not in route_ids:
                miss.append(("🔴", "%s declares the route «%s» - not a route of %s (%s)" % (
                    rel, r, sp.cat["id"], ", ".join(route_ids) or "it has none")))
    rows = []
    from . import slots                                    # K376
    from .facts import read_bank as _read_facts
    fbank = False                                          # read once, when an argued criterion has slots
    for i, g, lab, addrs in known:
        if criterion and i != criterion:
            continue
        where = argued.get(i, [])
        decl_ev, decl_rule = [], []
        for n in where:
            s = sp.section(n)
            decl_ev += [t for t in s["fields"].get("evidence") or () if t not in decl_ev]
            decl_rule += [t for t in s["fields"].get("rule") or () if t not in decl_rule]
        evs = [(t,) + ev.what(t) for t in decl_ev]
        ents, gone = entries_for(addrs, decl_rule, bank, packs)
        pro = [e for e, _w in ents if e.get("side") == "pro"]
        con = [e for e, _w in ents if e.get("side") == "con"]
        rows.append((i, g, lab, addrs, where, evs, ents, gone, pro, con))
        if where:
            for t, kind, eid, detail in evs:
                if kind is None:
                    miss.append(("🔴", "%s: evidence %s - %s" % (i, t, detail)))
            for r in gone:
                miss.append(("🔴", "%s: its sections name %s in «rule:» - the bank holds no such entry" % (i, r)))
            if not pro:
                miss.append(("🟡", "%s: no bank entry for its rule - krokai petition status %s" % (i, i)))
            if con:
                miss.append(("🟡", "%s: the bank holds %s AGAINST us under its rule - read it before filing"
                             % (i, ", ".join(e["id"] for e in con))))
            if slots.slots_of(sp.cat, i):                  # K376: named, 🟡 only - never a gate of close --filing
                if fbank is False:
                    fbank = _read_facts(cfg.abs(cfg["fact_bank"])) if cfg.get("fact_bank") else None
                miss += slots.miss_items(slots.report(cfg, sp.cat, i, fbank, _evidence_live(cfg), _filed_day(cfg),
                                                      _registered_letters(cfg), _seen(cfg, sp.cat, i, fbank, sp.secs)))
        elif g in ("prongs", "base"):
            miss.append(("🔴", "%s (%s): argued in no section - it is not optional%s" % (
                i, lab, " (its routes: %s)" % ", ".join(route_ids) if g == "base" and route_ids else "")))
        elif g == "final_merits" and (not route_ids or _route_state(sp, argued)[2]):
            # K440c (K440b D1, D5): EB-2 NIW's step two weighs the exceptional-ability route's criteria - asked only
            # when a base section declares that route, or none declares a route and a section argues a criterion
            miss.append(("🟡", "%s (%s): argued in no section" % (i, lab)))
        if where and g == "base" and route_ids and not _route_state(sp, argued)[0]:
            miss.append(("🟡", "base: no route declared in %s - krokai petition choose base --route <%s> --section "
                               "<file> --evidence <ids> (the route is the drafter's statement, never krokai's reading)"
                         % (", ".join(where), "|".join(route_ids))))
    printer("")
    # K405d (design K405b D8): beside each criterion, what a person stated about arguing it - printed, never in `miss`
    # (D7: no exit code and no `findings` read the register)
    cmp, dprobs = _decisions(cfg, sp)
    choosable = set(sp.view()["choosable"]) if cmp is not None else set()
    for i, g, lab, addrs, where, evs, ents, gone, pro, con in rows:
        if where:
            found = len([1 for e in evs if e[1]])
            bits = [_where(where, empty), "evidence %d (%d held)" % (len(evs), found),
                    "bank %s" % (", ".join(e["id"] for e, _w in ents) or "-")]
            if g == "base" and route_ids:                  # K440c (K440b D1): the route as the sections state it
                got = _route_state(sp, argued)[0]
                bits.append("route %s" % ", ".join(got) if got else "no route declared")
        else:
            bits = ["candidate"]
        if cmp is not None and i in cmp["per"]:
            from .decision_register import decision_bit
            bits.append(decision_bit(cmp["per"][i]))
        elif cmp is not None and where and i in choosable:
            bits.append("no decision recorded")
        printer("  %-22s %-34s %s" % (i, lab[:34], " · ".join(bits)))
    if not criterion:
        sev, line = _threshold(sp, sp.argued(written=True), argued, offered=_offered(cfg, sp.cat, fbank))
        if line:
            printer(line)
            if sev:
                miss.append((sev, line))
        if cmp is not None and (cmp["argued"] or cmp["per"] or dprobs or cmp["other"]):
            from .decision_register import count_line, gap_lines
            printer(count_line(cmp))
            for ln in gap_lines(cmp, dprobs, argued_in=argued):
                printer("  " + ln)
        silent = [s["file"] for s in sp.secs if s["data"] is not None and not s["fields"].get("argues")]
        if silent:
            printer("sections that argue no criterion: %s" % ", ".join(silent))
        notes = _summary_notes(sp)
        for sev, line in notes:
            printer("%s %s" % (sev, line))
        miss += [n for n in notes if n[0] == "🔴"]
    else:
        miss += [m for m in _one(cfg, sp, rows[0], packs, printer) or () if m not in miss]
    printer("")
    if findings is not None:
        findings.extend(m for m in miss if m not in own_state)
    if miss:
        miss.sort(key=lambda m: m[0] != "🔴")
        printer("before filing (%d):" % len(miss))
        for sev, line in miss:
            printer("  %s %s" % (sev, line))
    else:
        printer("before filing: nothing named here - the argument itself is the drafter's to judge")
    if not criterion:
        printer("next: krokai petition status <criterion> - one criterion, with its rule's words from the bank; krokai "
                "petition map - every criterion and prong, what the matter holds for each")   # K393
    # 🔴 K398 (2026-12-16, f52 section 3.2): this view exited 0 while it printed a red «before filing» item - the one
    # command of the walk whose code said «nothing for you» over a 🔴. 1 = read the list and fix, as `close` and `check`
    # say it; a 🟡 alone (a step to take, not a block) keeps 0.
    return 1 if any(sev == "🔴" for sev, _line in miss) else 0


def _evidence_live(cfg):
    """K376: the evidence manifest's live files (K374) for the slot report's translation line - {} when none."""
    from . import evidence
    try:
        events, _p = evidence.read(cfg.root)
        return evidence.fold(events, cfg.root)[0] if events else {}
    except Exception:                                                  # noqa: BLE001 - a listing only
        return {}


def _filed_day(cfg):
    """K439c4 (K439b D5 e): {"date", "label", "days"} - the first «received» day (`pmhistory.draft_dates`) of the
    casefile draft that holds the petition workspace (`workspace_dir`: the first tier A folder), None when that draft
    records none. Never another draft's: an RFE response or an I-485 records its own receipt, and evidence in a
    response must show eligibility at the time the petition was filed (8 C.F.R. § 103.2(b)(12); Matter of Katigbak,
    14 I&N Dec. 45 - read from the shelf's justice.gov copy 2026-12-24); the first day when one draft records several
    (a line too many is read, a line missing is not)."""
    from . import pmhistory
    wdir = W.workspace_dir(cfg)
    if not wdir:
        return None
    dates, _bad = pmhistory.draft_dates(cfg)
    own = pmhistory._owner(wdir, dates)
    days = sorted(it["date"] for it in (own or ("", []))[1] if it["kind"] == "received")
    return {"date": days[0], "label": own[0], "days": len(days)} if days else None


def _registered_letters(cfg):
    """K439c4 (K439b D5 f): {exhibit id: kind} of the support statements a person registered and did not exclude -
    the slot report names an anchor fact sliced from one (its slot's check «rests-on-letter»); {} with no register.
    The register's damaged lines are `krokai letters`' to name; an unreadable register leaves this list empty and
    `_letter_notes` names why (K380e3's contract: a register that cannot be read never stops the view - the k380e3
    probe's RuntimeError stopped the whole selftest run when only OSError / ValueError were caught here)."""
    from . import letter_register as LR
    try:
        entries, _problems, _exists = LR.load(cfg.root)
    except Exception:                                                 # noqa: BLE001 - a view's list; named by _letter_notes
        return {}
    return {e: entries[e]["kind"].get("kind") or "?" for e in LR.registered(entries)}   # «kind» holds the event line


def _slot_seen(cfg, cat, crit_id, bank):
    """K439g2 (K439f D6 a-b): what the slot report sets beside its anchors that this layer reads for it - casefile.json
    «beneficiary» matched against each banked byline (`letter_register`'s name match: every word whole or as its
    initial, «A. Sample» for «Alex Sample»), and the anchors' exhibit texts compared for long shared runs
    (`letters.text_pairs`, K268b's detector). None when the criterion's anchor names none of its checks («byline»,
    «same-text», «listed» in its slot data). A view's lines: a reader's failure is named in them, never a stop (E-1645).
    K439m2 (K439l2 D8): «listed» - the same name match the other way round: how casefile.json «beneficiary» stands in
    each banked author (`_listed_how`)."""
    from . import slots as S
    sl = S.slots_of(cat, crit_id)
    anc = S.anchor_of(sl) if sl else None
    chk = set((anc or {}).get("checks") or ())
    comp = [s["id"] for s in sl if s["kind"] == "companion" and "same-measure" in s["checks"]]    # K439x2b (E7)
    jobs = [s["id"] for s in sl if s["kind"] == "companion" and "after-degree" in s["checks"]]     # K440c2 (D3)
    jobs += [anc["id"]] if anc and "jobs" in chk else []          # K440i (K440h D1): the ten-years anchor's own jobs
    if not anc or not (chk & {"byline", "same-text", "listed"} or comp or jobs):
        return None
    from . import letter_register as LR
    mine = [(f, e) for f, e in sorted((bank or {}).items()) if (crit_id, anc["id"]) in S.placements(e, cat)]
    seen = {"end": LR.LEAD_END}
    if jobs:
        # K440c2 (K440b D3): the layer folder of each job's file - a job sliced from the client's own statement is named
        # beside (k)(3)(i)(B)'s letters from employers; the evidence record decides a derived file's folder (K379c)
        held = {f: (e.get("file") or "").strip() for f, e in sorted((bank or {}).items())
                if any(c == crit_id and s in jobs for c, s in S.placements(e, cat))}
        try:
            from .evidence import fact_layers
            lay = fact_layers(cfg, sorted({p for p in held.values() if p})) if any(held.values()) else {}
            seen["layers"] = {f: lay.get(p, (None, None))[0] for f, p in held.items() if p}
        except Exception as exc:                                       # noqa: BLE001 - a view's lead (E-1645)
            seen["layers"], seen["layers_error"] = {}, type(exc).__name__
    if "jobs" in chk:
        # K440i (K440h D6): who wrote each job's letter is the letters register's - registered kinds and exclusions, or
        # why it could not be read (K380e3's contract: the k380e3 probe raises RuntimeError from `load` on purpose)
        try:
            entries, _problems, _exists = LR.load(cfg.root)
            seen["register"] = {"kinds": {e: entries[e]["kind"].get("kind") or "?" for e in LR.registered(entries)},
                                "excluded": sorted(e for e, v in entries.items() if v["excluded"])}
        except Exception as exc:                                       # noqa: BLE001 - a view's line (E-1645)
            seen["register"] = {"error": type(exc).__name__}
    if comp:
        seen["money_differs"] = _money_differs(cat, crit_id, bank, comp)
    if "byline" in chk:
        from .facts_import import beneficiary_names
        seen["bene"], seen["bylines"] = beneficiary_names(cfg), {}
        for f, e in mine:
            au = (e.get("author") or "").strip()
            for b in seen["bene"] if au else ():
                if LR._name_hit(LR._name_words(b), LR._tokens(au)):
                    seen["bylines"][f] = b
                    break
    if "listed" in chk:
        from .facts_import import beneficiary_names
        bene = beneficiary_names(cfg)
        # K439o2 (K439n2 D8): the slot's own attribute - an article's author, a display's printed credit; K440l2 (K440k
        # D5): a license's holder - the person or business the document names as holding it
        ids = {a.get("id"): a for a in anc.get("attrs") or ()}
        # K440r2 (K440q D7): a membership's member - the license holder's reading (a company naming the person beside
        # its own name reads «with»)
        # K440u (K440t D5): a recognition's recipient - the license holder's reading too (a team or an employer named
        # beside the person reads «with»)
        attr = next((k for k in ("author", "credit", "holder", "member", "recipient")
                     if (ids.get(k) or {}).get("type") == "text"), "credit")
        how = {"credit": _credit_how, "holder": _holder_how, "member": _holder_how,
               "recipient": _holder_how}.get(attr, _listed_how)
        seen["listed"] = {"bene": bene, "attr": attr, "how": {f: how(bene, (e.get(attr) or "").strip()) for f, e in mine}}
    if "same-text" in chk:
        items = []
        for _f, e in mine:
            rel = (e.get("file") or "").strip()
            it = ((e.get("exhibit") or "?").strip(), cfg.abs(rel) if rel else "")
            if it[1] and os.path.isfile(it[1]) and it not in items:
                items.append(it)
        try:
            from .letters import text_pairs
            seen["texts"] = text_pairs(items, cfg.cache)
        except Exception as exc:                                       # noqa: BLE001 - a view's lead, named in its line
            seen["texts"] = {"pairs": [], "read": 0, "not_read": [], "error": type(exc).__name__}
    return seen


def _money_differs(cat, crit_id, bank, comp):
    """K439x2b (K439w D11, K439x2 E7): {(comparison fact, record fact): (the record's amounts, the comparison's
    amounts)} for each fact of the companions `comp` and each record its «For» names, where both slices print amounts
    and no pair of them is one currency (`facts.same_currency`, either way: a «$» printed alone is its country's
    dollar, K439x) - as printed, never converted. Read here because the slot layer cannot read a slice's currency
    (facts imports slots); a currency typed by a person would read «not in its slice» beside a slice printing «$»."""
    from . import facts as F
    from . import slots as S

    def amounts(e):
        out = []
        for _v, ms in sorted(F.SliceIndex([(e or {}).get("slice") or ""]).marks.items()):
            for mk, raw in sorted(ms.items()):
                if mk != F.BARE and raw not in [w for _m, w in out]:
                    out.append((mk, raw))
        return out
    got = {}
    for f, e in sorted((bank or {}).items()):
        if not any(c == crit_id and s in comp for c, s in S.placements(e, cat)):
            continue
        ca = amounts(e)
        for x in re.split(r"[,;\s]+", e.get("for") or ""):
            if not re.match(r"^[Ff]-\d{1,4}$", x):
                continue
            rid = "F-%03d" % int(x[2:])
            ra = amounts((bank or {}).get(rid))
            if ca and ra and not any(F.same_currency(a, b) or F.same_currency(b, a) for a, _w in ra for b, _w2 in ca):
                got[(f, rid)] = ([w for _m, w in ra], [w for _m, w in ca])
    return got


def _listed_how(bene, author):
    """K439m2 (K439l2 D8): how casefile.json «beneficiary» stands in one banked author - («whole» | «initial» |
    «script» | «none» | «empty», the spelling it was set beside, the author's scripts, the spellings' scripts). The name
    match is `letter_register`'s (every word whole or as its initial), never a new one; «whole» when every word of one
    spelling stands whole inside the match, «initial» when a word stands only as its initial («A. Sample» for «Alex
    Sample»); with no match, «script» when the author's letters are of another script than every spelling's
    (`card.scripts` - krokai transliterates nothing), else «none»."""
    from . import letter_register as LR
    from .card import scripts
    if not author:
        return ("empty", "", (), ())
    toks = LR._tokens(author)
    got = None
    for b in bene:
        words = LR._name_words(b)
        hit = LR._name_hit(words, toks)
        if not hit:
            continue
        inside = {t for t, s, e in toks if s >= hit[0] and e <= hit[1]}
        if all(w in inside for w in words):
            return ("whole", b, (), ())
        got = got or ("initial", b, (), ())
    if got:
        return got
    mine = scripts(author)
    theirs = set()
    for b in bene:
        theirs |= scripts(b)
    if mine and theirs and not mine & theirs:
        return ("script", bene[0] if bene else "", tuple(sorted(mine)), tuple(sorted(theirs)))
    return ("none", bene[0] if bene else "", (), ())


_LIST_RX = re.compile(r"[,;&+/]|(?<![^\W\d_])(?:and|with|et al|others)(?![^\W\d_])", re.I)
_BRACKETS_RX = re.compile(r"\([^()]*\)|\[[^\[\]]*\]")


def _credit_how(bene, credit):
    """K439o2 (K439n2 D8): how casefile.json «beneficiary» stands in a display's printed credit - `_listed_how`'s
    answer, and «list» for a whole match beside other names: outside the matched name and outside brackets the credit
    holds a list mark (a comma, a semicolon, «&», «+», «/», «and», «with», «et al», «others») - a team, a studio and its
    lead, co-creators. «Sample, Alex» (one name, reversed) and «Alex Sample (American, b. 1985)» stay silent."""
    got = _listed_how(bene, credit)
    if got[0] != "whole":
        return got
    from . import letter_register as LR
    hit = LR._name_hit(LR._name_words(got[1]), LR._tokens(credit))
    rest = (credit[:hit[0]] + " " + credit[hit[1]:]) if hit else credit
    prev = None
    while prev != rest:
        prev, rest = rest, _BRACKETS_RX.sub(" ", rest)
    return ("list", got[1], (), ()) if _LIST_RX.search(rest) else got


def _holder_how(bene, holder):
    """K440l2 (K440k D5): how casefile.json «beneficiary» stands in a license's banked holder - `_listed_how`'s answer,
    and «with» for a whole match beside other words: outside the matched name and outside brackets the holder holds a
    letter or a digit - a business named after the person («Alex Sample Engineering LLC»), a firm and its owner, the
    person with a title. «Sample, Alex» (one name, reversed), «Alex J. Sample» and «Alex Sample (licensee)» stay
    silent. A list mark is not enough here, as it is for a credit (`_credit_how`): a business named after the person
    holds none, and the name alone tells it apart (K440k's sample m2, C-6)."""
    got = _listed_how(bene, holder)
    if got[0] != "whole":
        return got
    from . import letter_register as LR
    hit = LR._name_hit(LR._name_words(got[1]), LR._tokens(holder))
    rest = (holder[:hit[0]] + " " + holder[hit[1]:]) if hit else holder
    prev = None
    while prev != rest:
        prev, rest = rest, _BRACKETS_RX.sub(" ", rest)
    return ("with", got[1], (), ()) if re.search(r"[^\W_]", rest) else got


def _letter_notes(cfg, reps):
    """K380e3 (design K380b D9): ({exhibit id: the letters register's note}, the exception's name or None) for the
    exhibits whose facts hold a slot in these `slots.report` dicts (`letter_register.slot_notes`) - the drafts' exhibit
    lists are read only when a slot holds a fact. A line to read beside the fact, never a verdict or an exit code."""
    ids = set()
    for rep in reps:
        ids |= {d["exhibit"] for d in rep.get("anchors") or ()}
        for info in (rep.get("companions") or {}).values():
            for g in info.get("groups") or ():
                ids |= {c["exhibit"] for c in g["facts"]}
            for _a, mine in info.get("by_anchor") or ():
                ids |= {c["exhibit"] for c in mine}
            ids |= {c["exhibit"] for c in info.get("matter") or ()}      # K440c5: a companion bound to nothing
    ids.discard("?")
    if not ids:
        return {}, None
    from . import letter_register as LR
    try:
        from .run import draft_docs
        docs = draft_docs(cfg, unread=[])
    except Exception as exc:                                          # noqa: BLE001 - a view's note; named in its line
        return {}, type(exc).__name__
    return LR.slot_notes(cfg, ids, docs)


def _letter_tail(notes, why):
    """The lines after the slots: the register's foot when a note stands, why it could not be read when it could not."""
    from . import letter_register as LR
    return ([LR.SLOT_FOOT] if notes else []) + ([LR.SLOT_ERROR % why] if why else [])


OCCUPATION_ANSWERS = ("occupation", "field-of-endeavor", "plans-endeavor")     # the kit's ids, the client's words


def _short(v, cap=160):
    v = " ".join((v or "").split())
    return v if len(v) <= cap else v[:cap - 1].rstrip() + "…"


def beside_lines(cat, beside, bank):
    """K440z2 (K440z D6): another prong's anchor facts at the head of a prong's view, read-only - one line each, in date
    order, the attributes `beside` names, as banked there. Never compared with this prong's records and never bound to
    them: whether a record advances that endeavor is the attorney's reading (the protocol block says what to read)."""
    from . import slots as _S
    pid, _sep, sid = (beside.get("anchor") or "").partition("/")
    anc, rows = _S.anchor_facts(cat, pid, bank)
    if anc is None or anc["id"] != sid:
        return []
    head = "   beside it, %s's «%s» (%s/%s), as banked there - read-only" % (pid, anc["label"], pid, sid)
    if not rows:
        return [head + ": nothing banked there yet"]
    kinds = {a["id"]: a.get("type") for a in anc["attrs"]}
    da = next((a["id"] for a in anc["attrs"] if a.get("type") == "date"), None)
    out = [head + ":"]
    for d in sorted(rows, key=lambda r: ((r["values"].get(da) or "9999") if da else "", r["id"])):
        v = d["values"]
        bits = [("%s «%s»" if kinds.get(a) == "text" else "%s %s") % (a, _short(v[a])) for a in beside["attrs"]
                if v.get(a)]
        out.append("      %s (%s): %s" % (d["id"], d["exhibit"], " · ".join(bits) if bits else
                                          "none of %s banked" % ", ".join(beside["attrs"])))
    return out


def _casefile_lines(cfg):
    """casefile.json «occupation» and «field» (the team's statements), one line each - `_occupation_lines`' words,
    factored out by K440f2 for the field line, word for word."""
    out = []
    for key, what in (("occupation", "the team's statement"), ("field", "the field of endeavor, the team's statement")):
        v = cfg.get(key)
        v = v.strip() if isinstance(v, str) else ""
        out.append("     casefile.json «%s» (%s): %s" % (key, what, "«%s»" % _short(v) if v else "not stated%s" % (
            " - the team writes it there, in its own words" if key == "occupation" else "")))
    return out


def _questionnaire_lines(cfg, sp, qids):
    """The questionnaire's answers to `qids` (the client's words), one line each, or why none is read here -
    `_occupation_lines`' words, factored out by K440f2 for the field line, word for word."""
    from . import questionnaire as Q
    out = []
    try:
        p = Q._path(cfg, None)
        rel = Q._rel(p, cfg.root)
        if not os.path.isfile(p):
            out.append("     the questionnaire (%s): none yet - krokai questionnaire make" % rel)
        else:
            with open(p, "rb") as fh:
                parsed = Q.parse(fh.read().decode("utf-8-sig", errors="replace"))
            if parsed.get("category") != sp.cat["id"]:
                out.append("     the questionnaire (%s): of category %s - not read here" % (
                    rel, parsed.get("category") or "unnamed"))
            for qid in qids if parsed.get("category") == sp.cat["id"] else ():
                a = parsed["answers"].get(qid) or {}
                t = (a.get("text") or "").strip()
                out.append("     questionnaire «%s» (the client's words, %s%s): %s" % (
                    qid, rel, " line %d" % a["line"] if a.get("line") else "", "«%s»" % _short(t) if t else
                    "not answered"))
    except Exception as exc:                                           # noqa: BLE001 - a view's line (E-1645)
        out.append("     the questionnaire could not be read here (%s)" % type(exc).__name__)
    return out


FIELD_ANSWERS = ("occupation", "field-of-endeavor")     # K440f2: the kit's ids beside an award's field (the client's)


def field_line_of(crit):
    """K440f2 (K440e D2): the `(slot, attribute)` a criterion's «field_line» names («<slot>/<attribute>»), or None."""
    v = (crit or {}).get("field_line") if isinstance(crit, dict) else None
    return tuple(v.split("/")) if isinstance(v, str) and v.count("/") == 1 else None


def _field_lines(cfg, sp, crit):
    """K440f2 (K440e D2): each banked anchor's field (the attribute «field_line» names), as banked, beside
    casefile.json «occupation» and «field» and the questionnaire's «occupation» and «field-of-endeavor» - values
    only. 8 C.F.R. § 204.5(k)(3)(ii)(A) asks the award to relate to the area of exceptional ability; the AAO read
    that area as the one the petition claims (MAR182026_01B5203, APR292025_12B5203) and once as the proposed
    endeavor's field (AUG082022_02B5203): a line that named a relation, or picked which value is the area, would decide
    what the attorney decides. Measured on K440d's samples: no view set an award's field beside the field the petition
    claims. A reader's failure is a line, never a stop."""
    from . import slots as S
    from .facts import read_bank
    sid, aid = field_line_of(crit)
    # K440i2 (K440h D3): «field_names» - what the criterion's own words name (the ten years: «the occupation for which
    # he or she is being sought»); «the area» by default (the academic record's, K440f2)
    names = crit.get("field_names") if isinstance(crit.get("field_names"), str) and crit["field_names"].strip() else \
        "the area"
    # K440z4 (K440z3 record §5.2, ledger E-1648): the slot id is the noun - «each endeavor's» reads, «each position's»
    # does not; a record of the person's position (`S._positions`) is a record
    noun = "record" if S._positions(next((s for s in S.slots_of(sp.cat, crit.get("id")) or () if s["id"] == sid),
                                         None)) else sid
    out = ["   each %s's «%s» beside the matter's field of endeavor and occupation - values only, krokai compares none "
           "of them; which of them is %s this criterion's words name (%s) and each %s's tie to it are the "
           "attorney's reading:" % (noun, aid, names, crit.get("address") or crit.get("id"), noun)]
    try:
        bank = read_bank(cfg.abs(cfg["fact_bank"])) if cfg.get("fact_bank") else {}
    except Exception as exc:                                           # noqa: BLE001 - a view's line (E-1645)
        bank = {}
        out.append("     the fact bank could not be read here (%s)" % type(exc).__name__)
    held = [(f, e) for f, e in sorted((bank or {}).items())
            if any(c == crit.get("id") and s == sid for c, s in S.placements(e, sp.cat))]
    # K440l2 (K440k D8): a line names what the field line's slot declares - a fact banked in two slots holds both slots'
    # keys (K440k's sample m4, F-009: the credential's institution and the license's issuer), and the other slot's key
    # is not this one's
    sl = S.slots_of(sp.cat, crit.get("id"))
    slot = next((s for s in sl if s["id"] == sid), None)
    declared = {a.get("id") for a in S.attrs_of(slot, S.anchor_of(sl))} if slot else None
    # K440r (K440q D4): a companion keyed by name - each line names what it is banked for (a membership's association)
    bind = S.bind_of(slot, S.anchor_of(sl)) if slot and slot.get("kind") == "companion" else None
    bkey = S._key(bind["id"]) if bind else None

    def has(e, k):
        return (declared is None or k in declared) and isinstance(e.get(k), str) and e[k].strip()
    # K440o (K440n D2): a salary criterion's field line reads the own side's occupation flag, which the pay record's
    # slot does not declare (`petitions.problems` admits it) - the side's SOC and occupation code as banked beside it
    side = crit.get("compares") == "salary" and declared is not None and aid not in declared
    for f, e in held:
        v = e.get(S._key(aid))                             # read_bank's key of the attribute (K376)
        v = v.strip() if isinstance(v, str) else ""
        codes = "".join("; %s «%s» as banked" % (lab, _short(e[k].strip(), 40))
                        for lab, k in (("SOC", "soc"), ("occupation code", "occ code"))
                        if side and isinstance(e.get(k), str) and e[k].strip())
        who = " ".join(x for x in (
            "«%s»" % _short(e[bkey].strip(), 80) if bkey and isinstance(e.get(bkey), str) and e[bkey].strip() else "",
            # K440o (K440n D2): a pay record's payer as banked - which record the occupation is read from
            "paid by «%s»" % _short(e["payer"], 80) if has(e, "payer") else "",
            # K440l2 (K440k D8): a license's line names its name once - the attribute itself
            "«%s»" % _short(e["name"], 80) if aid != "name" and has(e, "name") else "",
            "from «%s»" % _short(e["institution"], 80) if has(e, "institution") else "",
            # K440l2 (K440k D8): a license's issuer as banked, beside its name
            "from «%s»" % _short(e["issuer"], 80) if has(e, "issuer") else "",
            # K440i2 (K440h D3): a job's employer as banked, beside its title
            "at «%s»" % _short(e["employer"], 80) if has(e, "employer") else "") if x)
        out.append("     %s (%s)%s: %s%s" % (f, e.get("exhibit") or "?", " " + who if who else "",
                                           "%s «%s», as banked" % (aid, _short(v)) if v else
                                           "no %s banked (the document prints none, or it was not set)" % aid, codes))
    if not held:
        out.append("     no %s banked yet - its slot below says how" % sid)
    return out + _casefile_lines(cfg) + _questionnaire_lines(cfg, sp, FIELD_ANSWERS)


WORK_ANSWERS = ("owned", "no-letter")     # K440i2 (K440h D5): the work group's fields (intake kit revision 25)
BARE_NO = ("no", "нет", "none", "n/a", "-")     # an answer that says only «no» reads no line (the kit asks «no, if ...»)


def _work_answer_lines(cfg, sp):
    """K440i2 (K440h D5): the work section's answers on a company the person owned and on an employer that cannot
    write a letter, where the client wrote more than a bare no - each as the client's words, beside the job it answers
    (its employer as the client named it). 8 C.F.R. § 204.5(g)(1) asks letters from employers and, where they are
    unavailable, considers other documentation of the experience: whose words a letter from the person's own company
    carries, and what stands in for a missing letter, are the attorney's reading - the AAO read self-employment and an
    own company's letter (APR042025_04B5203, MAR252025_14B5203, MAR282025_06B5203) and left the burden where it was
    for employers gone out of business (DEC082023_01B5203, read 2026-12-27). No companion slot yet (K440.md N15).
    Silent with no questionnaire (the field line names it) or no such answer; a reader's failure is a line."""
    from . import questionnaire as Q
    rows = []
    try:
        p = Q._path(cfg, None)
        if not os.path.isfile(p):
            return []
        with open(p, "rb") as fh:
            parsed = Q.parse(fh.read().decode("utf-8-sig", errors="replace"))
        if parsed.get("category") != sp.cat["id"]:
            return []
        rel = Q._rel(p, cfg.root)
        ans = parsed.get("answers") or {}
        for qid in ans:
            m = re.match(r"work-(\d+)-(%s)$" % "|".join(re.escape(f) for f in WORK_ANSWERS), qid)
            t = ((ans[qid] or {}).get("text") or "").strip() if m else ""
            if not t or t.strip(" .!").casefold() in BARE_NO:
                continue
            emp = ((ans.get("work-%s-employer" % m.group(1)) or {}).get("text") or "").strip()
            rows.append(((int(m.group(1)), WORK_ANSWERS.index(m.group(2))),
                         "     questionnaire «%s» (the client's words, %s%s), job %s%s: «%s»" % (
                             qid, rel, " line %d" % ans[qid]["line"] if ans[qid].get("line") else "", m.group(1),
                             " at «%s»" % _short(emp, 80) if emp else "", _short(t))))
    except Exception as exc:                                           # noqa: BLE001 - a view's line (E-1645)
        return ["   the work section's answers could not be read here (%s)" % type(exc).__name__]
    if not rows:
        return []
    return ["   the client's answers on a company the person owned or an employer that cannot write a letter (the work "
            "section, the client's words - krokai weighs none of them): 8 C.F.R. § 204.5(g)(1) asks letters from "
            "employers and, where they are unavailable, considers other documentation of the experience; whose words "
            "each letter carries and what stands in for a missing one are the attorney's reading:"] + [
                r for _k, r in sorted(rows)]


def _occupation_lines(cfg, sp):
    """K440c4 (K440b D4): the occupation the base rests on, from each place that names it, side by side and each with
    its home - casefile.json «occupation» and «field» (the team's statements), the questionnaire's «occupation»,
    «field-of-endeavor» and «plans-endeavor» answers (the client's words), the titles of the jobs banked in the base.
    krokai compares none of them: 6 USCIS-PM F.5(D)(1) reads the general requirements to enter the occupation
    underlying the endeavor, never one person's credentials, and whether it is a profession (8 C.F.R. § 204.5(k)(2)) is
    the attorney's. Measured on K440a's sample at fb45dc6: casefile.json stated the field, the base section named a
    job title, the questionnaire asked the plans, and no view set them side by side - a letter could argue one
    occupation in its base and another in its endeavor unseen. A reader's failure is a line, never a stop."""
    out = ["   the occupation, where each place names it - krokai compares none of them; whether it is a profession "
           "(8 C.F.R. § 204.5(k)(2), 6 USCIS-PM F.5(D)(1)) is the attorney's:"]
    out += _casefile_lines(cfg) + _questionnaire_lines(cfg, sp, OCCUPATION_ANSWERS)
    from . import slots as S
    from .facts import read_bank
    try:
        bank = read_bank(cfg.abs(cfg["fact_bank"])) if cfg.get("fact_bank") else {}
    except Exception as exc:                                           # noqa: BLE001 - a view's line (E-1645)
        bank = {}
        out.append("     the fact bank could not be read here (%s)" % type(exc).__name__)
    jobs = [s["id"] for s in S.slots_of(sp.cat, S.BASE) if "after-degree" in s["checks"]]
    held = ["%s «%s»" % (f, _short((e.get("title") or "").strip(), 80)) for f, e in sorted((bank or {}).items())
            if any(c == S.BASE and s in jobs for c, s in S.placements(e, sp.cat)) and (e.get("title") or "").strip()]
    if jobs:
        out.append("     the jobs banked in the base (their «title», as each slice holds it): %s" % (
            " · ".join(held) if held else "none with a title yet"))
    # K440c5 (K440b D4): the published source on the occupation's entry requirement (a base companion bound to nothing)
    # - its occupation and its requirement as printed, beside the lines above. A source prints «typically need» (BLS
    # OOH) or «Most of these occupations require» (O*NET's Job Zone, read live 2026-12-27), the regulation the minimum
    # requirement for entry: krokai sets them side by side and reads neither as the other
    ents = [s["id"] for s in S.slots_of(sp.cat, S.BASE) if s.get("per") == S.MATTER]
    src = ["%s (%s) «%s» · requirement «%s»%s" % (
        f, e.get("exhibit") or "?", _short((e.get("occupation") or "").strip(), 80),
        _short((e.get("requirement") or "").strip(), 200),
        " · dated %s" % e["date"].strip() if (e.get("date") or "").strip() else "")
        for f, e in sorted((bank or {}).items()) if any(c == S.BASE and s in ents for c, s in S.placements(e, sp.cat))]
    if ents:
        out.append("     the published source on entry banked in the base (its «occupation» and «requirement» as each "
                   "slice holds them; 8 C.F.R. § 204.5(k)(2) speaks of the minimum requirement for entry - what the "
                   "source's words say of it is the attorney's reading): %s" % (
                       " · ".join(src) if src else "none banked - the slot «%s» below says whether it is asked" % ents[0]))
    return out


def _evaluation_cites(sp, bank):
    """K440c5 (K440c2 L1, K440b D2): the sections whose text cites a credential evaluation - a fact banked in a base
    slot whose check reads «joins» (the evaluation), a fact sliced from the exhibit such a fact was sliced from, or that
    exhibit's own id - one line per section, beside 6 USCIS-PM E.9 in krokai's words (an equivalency evaluation is
    advisory; the determination is the officer's - read live 2026-12-27). Measured on K440a's sample at b0b3677: the
    base section cited [F-004], banked from the evaluation A-4 before the slot existed, and the base view named nothing
    - a letter could state an evaluation's equivalence as its own fact unseen. Presence only: which words of a section
    rest on the evaluation is the attorney's reading; never a 🟡 line or an exit code (lines after the slots)."""
    from . import slots as S
    from .exhibit_check import text_ids
    from .exhibit_ids import FACT_MARKER_RE
    bank = bank or {}
    evs = {s["id"] for s in S.slots_of(sp.cat, S.BASE) if "joins" in s["checks"]}
    held = {f: (e.get("exhibit") or "").strip() for f, e in sorted(bank.items())
            if evs and any(c == S.BASE and s in evs for c, s in S.placements(e, sp.cat))}
    of_ex = {}
    for f, x in held.items():
        if x:
            of_ex.setdefault(x, []).append(f)
    out = []
    for sec in sp.secs if held else ():
        if not sec.get("data"):
            continue
        t = (sec.get("text") or b"").decode("utf-8", "replace")
        bits = []
        for m in FACT_MARKER_RE.finditer(t):                # «[F-001]», «[F-001, F-002]» - never an F-1 visa
            for n in re.findall(r"F-(\d{1,4})", m.group(1)):
                f = "F-%03d" % int(n)
                x = ((bank.get(f) or {}).get("exhibit") or "").strip()
                w = ("%s (%s - the evaluation itself)" % (f, x or "?") if f in held else
                     "%s (from %s, the exhibit %s was sliced from)" % (f, x, ", ".join(of_ex[x])) if x in of_ex else None)
                if w and w not in bits:
                    bits.append(w)
        for c, _m in text_ids(t):
            w = "Exhibit %s (the exhibit %s was sliced from)" % (c, ", ".join(of_ex[c])) if c in of_ex else None
            if w and w not in bits:
                bits.append(w)
        if bits:
            out.append("  %s cites %s" % (sec["file"], " · ".join(bits)))
    if not out:
        return []
    return ["sections that cite the credential evaluation (%s) - 6 USCIS-PM E.9 reads an equivalency evaluation as "
            "advisory and the determination as the officer's (bank its sentence from your copy); which words of a "
            "section rest on the evaluation is the attorney's reading:" % ", ".join(
                "%s from %s" % (f, x or "?") for f, x in held.items())] + out


def _one(cfg, sp, row, packs, printer):
    """The one-criterion view: its sections' text cites, its law addresses, its rule from the bank or how to bank it."""
    from .exhibit_check import text_ids
    i, g, lab, addrs, where, evs, ents, gone, pro, con = row
    printer("")
    for t, kind, eid, detail in evs:
        printer("   evidence %s: %s%s" % (t, detail, "" if kind else "  🔴"))
    rts = routes_of(sp.cat)
    if g == "base" and rts:                                # K440c (K440b D1): each section's route, as it states it
        addr = {r: a for r, _l, a in rts}
        printer("   its routes: %s" % " · ".join("%s (%s)" % (r, a) for r, _l, a in rts))
        for n in where:
            got = sp.section(n)["fields"].get("route") or []
            printer("   %s: %s" % (n, "route %s" % ", ".join("%s (%s)" % (r, addr.get(r, "not a route of %s"
                                                                                 % sp.cat["id"])) for r in got)
                                   if got else "no route declared - krokai petition choose base --route <%s> --section "
                                               "%s --evidence <ids>" % ("|".join(addr), n)))
        if len({r for n in where for r in sp.section(n)["fields"].get("route") or ()}) > 1:
            printer("   more than one route declared: argued in the alternative")
    if g == "base":                                        # K440c4 (K440b D4): the occupation, from each of its homes
        for line in _occupation_lines(cfg, sp):
            printer(line)
    fcrit = next((c for c in sp.cat.get("criteria") or () if isinstance(c, dict) and c.get("id") == i), None)
    if fcrit is None and isinstance(i, str) and _PRONG.match(i):
        # K440x2 (K440w D2): a prong's own item - the first prong's statements of the endeavor beside the matter's
        # occupation and field (6 USCIS-PM F.5(D)(3): the endeavor is more specific than the occupation); its address
        # is the decision's (`prongs.decision`), a prong item carries none
        from . import slots as _S
        dec = (sp.cat.get("prongs") or {}).get("decision") or {}
        fcrit = dict(_S._crit(sp.cat, i) or {}, address=dec.get("address") or i) if _S._crit(sp.cat, i) else None
    bes = (fcrit or {}).get("beside")                     # K440z2 (K440z D6): another prong's anchor, read-only
    if isinstance(bes, (dict, list)) and bes:             # K440z7 (K440z6 D6): or two of them, in the list's order
        from .facts import read_bank as _rb
        bank = _rb(cfg.abs(cfg["fact_bank"])) if cfg.get("fact_bank") else None
        for b in bes if isinstance(bes, list) else [bes]:
            for line in beside_lines(sp.cat, b, bank) if isinstance(b, dict) else ():
                printer(line)
    if field_line_of(fcrit):                               # K440f2 (K440e D2): each award's field beside the matter's
        for line in _field_lines(cfg, sp, fcrit):
            printer(line)
    if any(isinstance(s, dict) and "jobs" in (s.get("checks") or ()) for s in (fcrit or {}).get("slots") or ()):
        for line in _work_answer_lines(cfg, sp):           # K440i2 (K440h D5): the client's words on owned / no letter
            printer(line)
    cited = sorted({c for n in where for c, _m in text_ids(sp.section(n)["text"].decode("utf-8", "replace"))})
    if where:
        ev = Evidence(cfg)
        printer("   the text of its section(s) cites %d exhibit id(s), %d with a file" % (
            len(cited), len([c for c in cited if ev.files(c)])))
    crit = next((c for c in sp.cat.get("criteria") or () if isinstance(c, dict) and c.get("id") == i), {})
    if where and crit.get("compares") == "salary":           # K271b: the category data names a salary criterion
        from . import salary
        from .facts import check_docs, read_bank
        # the whole file, its block included: a line number is the file's (K271c - the letter text alone printed
        # :4 for a sentence `check` names at :8, the block's lines left out)
        texts = [(W._rel(sp.section(n)["path"], cfg.root), (sp.section(n)["data"] or b"").decode("utf-8", "replace"))
                 for n in where]
        fres = check_docs(cfg, [("A", rel, body, 0) for rel, body in texts], packs)
        sres = salary.compare(fres, read_bank(cfg.abs(cfg["fact_bank"])), _bank(cfg),
                              salary.guide_of(sp.cat))                      # K439u: the category's own guide
        for ln in salary.section_lines(sres, len(fres.get("refs") or [])):
            printer(ln)
    rows_by_path = {}
    from . import slots                                    # K376: the criterion's evidence slots, from the data
    from .facts import read_bank as _read_facts
    fbank = _read_facts(cfg.abs(cfg["fact_bank"])) if cfg.get("fact_bank") else None
    if slots.slots_of(sp.cat, i):
        rep = slots.report(cfg, sp.cat, i, fbank, _evidence_live(cfg), _filed_day(cfg), _registered_letters(cfg),
                           _seen(cfg, sp.cat, i, fbank, sp.secs))
        notes, why = _letter_notes(cfg, [rep])                     # K380e3: the letters register beside each letter
        tail = _letter_tail(notes, why) + (_evaluation_cites(sp, fbank) if g == "base" else [])    # K440c5 (L1)
        for line in slots.section_lines(rep, notes, tail):
            printer(line)
    elif g == "final_merits":
        # K439z4 (K439z D1-D3): step two has no slots by design - its view lists the argued criteria's years and the
        # evidence no section declares (the record it weighs), never «no slots yet»
        argued = sp.argued()
        order = [c for c, *_r in ids(sp.cat) if c in argued and c not in STRUCTURAL[:1] + ("final-merits",)]
        for line in _year_lines(sp.cat, order, fbank, _filed_day(cfg)):
            printer(line)
        for line in _undeclared_lines(cfg, sp, fbank):
            printer(line)
    else:
        if not crit.get("compares"):                       # K377 (MM-U2): an empty view is not a clean one
            printer("   evidence slots: krokai's data has no slots for it yet - nothing here was checked")
        if slots.banked_for(fbank, i):                     # one fact may serve several criteria (S3, K372b)
            printer("   facts banked for it (their «Criterion» names it): %s" % ", ".join(slots.banked_for(fbank, i)))
    try:
        from .dates import law_rows, _row_line
        rows_by_path = {os.path.normcase(os.path.abspath(r["path"])): r for r in law_rows(cfg)[0]}
    except Exception:                                                  # noqa: BLE001 - dates are a courtesy here
        _row_line = None
    if ents:
        printer("   its rule, from the bank (%s) - the words below were sliced from your copy, never typed:" % cfg["bank"])
        for e, why in ents:
            printer("   %s · %s · %s%s" % (e["id"], {"pro": "for us", "con": "AGAINST us"}.get(e.get("side"), "?"),
                                          e.get("address") or "-", " · named in «rule:»" if why == "rule:" else ""))
            printer("      > %s" % (e.get("quote") or "(the entry holds no quotation)"))
            if e.get("verified"):
                printer("      verified: %s" % e["verified"])
            disk = (e.get("on_disk") or "").strip().strip("`").split(" (")[0].strip()
            r = rows_by_path.get(os.path.normcase(os.path.abspath(cfg.abs(disk)))) if disk else None
            if r is not None and _row_line:
                printer("      law file:%s" % _row_line(r)[1:])
    if not pro:
        printer("   no bank entry FOR US holds its rule's words. Each address, read in your copies:")
        fetched = _how_to_bank(cfg, sp, addrs, packs, printer)
        # 🔴 K398 (2026-12-16, f52 item 4): the view printed «the source is not on disk - ...: krokai fetch ...» and then
        # «before filing: nothing named here» directly under it - each step this view names stands in «before filing».
        if fetched:
            return [("🟡", "%s: the law its rule cites is not on disk - fetch it (the line%s above), then bank its words"
                     % (i, "" if fetched == 1 else "s"))]
        if not where:
            return [("🟡", "%s: no bank entry for its rule - bank its words (above) before a section argues it" % i)]
    return []


def _runs(years):
    """«2015, 2017-2019» - sorted whole years, a run of three or more joined by a dash."""
    out, ys = [], sorted(set(years))
    i = 0
    while i < len(ys):
        j = i
        while j + 1 < len(ys) and ys[j + 1] == ys[j] + 1:
            j += 1
        out.append("%d" % ys[i] if j == i else ("%d, %d" % (ys[i], ys[j]) if j == i + 1 else "%d-%d" % (ys[i], ys[j])))
        i = j + 1
    return ", ".join(out)


def _gap_words(spans):
    """The listing's tail for [(first day, last day)]: the years between the first and the last year that no span
    holds, or that each year between holds one - "" for a single year."""
    lo, hi = min(s[0].year for s in spans), max(s[1].year for s in spans)
    if lo == hi:
        return ""
    held = {y for s in spans for y in range(s[0].year, s[1].year + 1)}
    gaps = [y for y in range(lo, hi + 1) if y not in held]
    if gaps:
        return " - no dated item in %s" % _runs(gaps)
    return " - each year from %d to %d holds a dated item" % (lo, hi)


def _year_lines(cat, order, bank, filed):
    """K439z4 (K439z D2): `petition status final-merits` - per argued criterion (reading order) the years its anchor
    facts hold (`slots.anchor_years`), the years between its first and last that hold no dated item, the undated ones
    and a value the calendar does not read; with two criteria or more, all of them together; the received day
    (casefile.json «filed», `_filed_day`). A listing only: no window, no count of a cluster, no word on what a gap
    means - the guide gives «no definitive time frame on what constitutes sustained» (6 USCIS-PM F.2(A)(1), read live
    2026-12-26). The evidence record's `--received` day is the day a FILE came in, never a document's date: not read."""
    from . import slots
    out = ["   step two - the years each argued criterion's anchor facts hold (what it counts, dated as banked: its "
           "date, period or since / until; companions' dates are not read here):"]
    day = slots.span(filed.get("date")) if filed else None
    if filed and day:
        out.append("   received: %s, %s (casefile.json «filed»)" % (filed["date"], slots.received_words(filed)))
    else:
        out.append("   received: no received day recorded for the draft that holds the petition (casefile.json "
                   "«drafts»: its «filed» of kind «received»)")
    if not order:
        out.append("   - no section argues a criterion yet")
        return out
    every = []
    for c in order:
        if not slots.slots_of(cat, c):
            out.append("   - %s: krokai's data has no slots for it - its dates are not read" % c)
            continue
        items = slots.anchor_years(cat, c, bank)
        if not items:
            out.append("   - %s: no anchor fact banked" % c)
            continue
        dated = sorted((x for x in items if x["span"]), key=lambda x: (x["span"][0], x["id"]))
        bits = []
        for x in dated:
            y0, y1 = x["span"][0].year, x["span"][1].year
            yrs = ("%d" % y0 if y0 == y1 else "%d-%d" % (y0, y1))
            if x["shown"].startswith("since ") and y0 == y1:
                yrs = "since %d" % y0
            elif x["shown"].startswith("until ") and y0 == y1:
                yrs = "until %d" % y0
            note = ""
            if x["shown"].startswith("since "):
                note = " (no until banked)"
            elif x["shown"].startswith("until "):
                note = " (no since banked)"
            if day and x["span"][0] > day[1]:
                note += " (after the received day)"
            bits.append("%s %s%s" % (yrs, x["id"], note))
        tail = _gap_words([x["span"] for x in dated]) if dated else ""
        rest = ["undated: %s" % ", ".join("%s (%s)" % (x["id"], x["exhibit"]) for x in items if not x["shown"])]
        rest += ["«%s» %s (%s) - not a date krokai reads" % (x["shown"], x["id"], x["exhibit"]) for x in items
                 if x["shown"] and not x["span"]]
        rest = [r for r in rest if r != "undated: "]
        out.append("   - %s: %s%s%s" % (c, " · ".join(bits) or "no dated item", tail,
                                          "".join(" · " + r for r in rest)))
        if dated:
            every.append([x["span"] for x in dated])
    if len(every) > 1:
        spans = [s for group in every for s in group]
        lo, hi = min(s[0].year for s in spans), max(s[1].year for s in spans)
        out.append("   - all of them together: %s%s" % ("%d" % lo if lo == hi else "%d-%d" % (lo, hi), _gap_words(spans)))
    return out


def _undeclared_lines(cfg, sp, bank):
    """K439z4 (K439z D3): the exhibits on disk and the banked facts no section's block declares - presence only. Step
    two weighs evidence that fits no criterion too (6 USCIS-PM F.2(B)(2), read live 2026-12-26), and a matter could
    hold such evidence with nothing saying so. The join is `_Space.declared`'s (the exhibit index's, K394e3 D10); the
    exhibit ids on disk are step [18]'s (`exhibit_check.exhibits_on_disk`), a part covered by its whole as in
    `petition index`'s leads. A fact counts as declared when its own id or its exhibit is; an id a section's TEXT cites
    while its block leaves it out is named beside it."""
    from .evidence import recorded_ids
    from .exhibit_check import _covered, exhibits_on_disk, id_key, text_ids
    from .exhibit_ids import FACT_MARKER_RE
    from .facts import exhibit_id
    bank = bank or {}
    dec = sp.declared(bank)
    dx = {x for pairs in dec.values() for _f, x in pairs if x}
    df = {f for pairs in dec.values() for f, _x in pairs if f}
    texts = [(s["file"], (s.get("text") or b"").decode("utf-8", "replace")) for s in sp.secs if s.get("data")]
    cited, fcited = {}, {}
    for name, t in texts:
        for c, _m in text_ids(t):
            cited.setdefault(c, []).append(name)
        for m in FACT_MARKER_RE.finditer(t):                # «[F-001]», «[F-001, F-002]» - never an F-1 visa
            for n in re.findall(r"F-(\d{1,4})", m.group(1)):
                fcited.setdefault("F-%03d" % int(n), []).append(name)
    try:
        disk, _p = exhibits_on_disk([cfg.abs(d) for d in cfg["exhibits"] or () if d], recorded=recorded_ids(cfg))
    except (KeyError, OSError, TypeError, ValueError):
        disk = {}
    # 🔴 K440c: the line named EB-1A's chapter (F.2(B)(2)) for every category - an NIW or O-1A step two pointed its
    # reader at another classification's guide; the address is the category's own step two (EB-2 NIW: F.5(B)(2), «all
    # the evidence together», read live 2026-12-26)
    step = next((it["address"] for it in sp.cat.get("final_merits") or () if isinstance(it, dict) and it.get("address")),
                None)
    out = ["   evidence no section's block declares - what step two may also weigh%s; whether any of it belongs in the "
           "letter is the attorney's reading:" % (" (%s)" % step if step else "")]

    def where(names):
        names = sorted(set(names))
        return " (%s cites it in its text)" % ", ".join("`%s`" % n for n in names) if names else ""
    lone = [x for x in sorted(disk, key=id_key) if not _covered(x, dx)]
    if not disk:
        out.append("   - exhibits on disk: no file under casefile.json «exhibits» carries an exhibit id")
    else:
        out.append("   - exhibits on disk: %s" % (", ".join("%s%s" % (x, where(cited.get(x, ()))) for x in lone)
                                                   or "none beyond the blocks"))
    facts = []
    for f in sorted(bank):
        x = exhibit_id(bank[f].get("exhibit") or "") or ""
        if f in df or (x and _covered(x, dx)):
            continue
        what = (bank[f].get("slot") or bank[f].get("criterion") or "no criterion").strip()
        key = "F-%03d" % int(f[2:]) if re.match(r"F-\d{1,4}$", f) else f
        facts.append("%s (%s, %s)%s" % (f, x or "no exhibit", what, where(fcited.get(key, ()))))
    out.append("   - banked facts, neither their id nor their exhibit declared: %s" % (
        ", ".join(facts) if facts else ("none beyond the blocks" if bank else "the fact bank holds none")))
    return out


def _how_to_bank(cfg, sp, addrs, packs, printer):
    """Print each address's state and how to bank its words; returns how many «not on disk» fetch lines it printed."""
    from .address import KeyMap
    from .petitions import available, items, load, resolve, sources
    from .run import corpus_for
    from . import subsections as sub
    corpus = corpus_for(cfg, quiet=True)
    keymap = KeyMap(corpus, packs)
    shipped = [x for c in available() for _g, _l, x in items(load(c))]
    rows = {r["address"]: r for r in resolve(sp.cat, corpus, packs, keymap, root=cfg.root, shipped=shipped)}
    secs = sub._Sections(corpus, keymap)
    fetch = None
    printed = 0
    for a in addrs:
        r = rows.get(a) or {"state": "not checked", "detail": ""}
        st = r["state"]
        printer("   - %s: %s%s" % (a, st, " (%s)" % r["detail"] if r.get("detail") else ""))
        if st == "exists":
            cmd = _bank_add_command(a, packs, secs, cfg)
            printer("     %s" % (cmd or "open the paragraph in your copy and choose the anchors by eye: krokai bank add "
                                       "--side pro --address \"%s\" --from \"<its opening words>\" --to \"<its closing "
                                       "words>\" --not-proves \"<what it does NOT prove>\"" % a))
        elif st in ("shared", "on disk"):
            printer("     open the paragraph in your copy and choose the anchors by eye - krokai bank add --side pro "
                    "--address \"%s\" --from \"...\" --to \"...\" --not-proves \"...\" (a dry run until --apply)" % a)
        elif st == "not downloaded":
            if fetch is None:
                fetch = sources(sp.cat, packs, keymap, cfg.root)
            for s, files, sug in fetch:
                if not files and sug is not None:
                    printer("     the source is not on disk - %s: %s" % (s, sug.command or sug.note))
                    printed += 1
    return printed


def _bank_add_command(address, packs, secs, cfg):
    """A ready `krokai bank add` (dry run) whose anchors are the first and last words of the paragraph the subsection
    reader locates for `address` in the user's copy - None when it locates none or a word carries a double quote."""
    # 🔴 K266c smoke: the first version printed the paragraph's last six words as `--to` - in a section whose paragraphs
    # end alike, `bank add` refused it («the end anchor occurs 6 times after the start»). The command is now run through
    # `bank add`'s own search first (`_find_all` on the same text, the anchors normalised the same way): the opening
    # words grow until they stand once in the file, AT this paragraph, and `--to-nth` names the occurrence that ends it.
    from .bank_add import _find_all, _norm_anchor
    from .subsections import hits_of
    hs = [h for h in hits_of(address, packs) if h.get("key") and h.get("kind") in ("cfr", "usc")]
    if not hs:
        return None
    for p, r in secs.holders(hs[0]):
        c = r.chain(hs[0]["path"])
        if not c:
            continue
        text, words = r.text, r.text[c[0]:c[1]].split()
        start = None
        for nf in range(min(FROM_WORDS, len(words) - 1), min(len(words) - 1, 3 * FROM_WORDS) + 1):
            starts = _find_all(text, _norm_anchor(" ".join(words[:nf])))
            if len(starts) == 1:
                start = starts[0]
                break
        if start is None or not c[0] <= start <= c[0] + 3:
            return None
        frm, to = words[:nf], words[max(nf, len(words) - TO_WORDS):]
        nto = _norm_anchor(" ".join(to))
        if not to or not nto or any('"' in w for w in frm + to):
            return None
        after = start + len(_norm_anchor(" ".join(frm)))
        ends = [n for n, k in enumerate(_find_all(text[after:], nto), 1) if after + k + len(nto) <= c[1] + 2]
        if not ends:
            return None
        return ('krokai bank add --side pro --address "%s" --from "%s" --to "%s"%s --not-proves "<what it does NOT '
                'prove - your words>"   (a dry run: it shows the slice from %s and writes nothing until --apply)'
                % (address, " ".join(frm), " ".join(to), " --to-nth %d" % ends[-1] if ends[-1] > 1 or
                   len(_find_all(text[after:], nto)) > 1 else "", W._rel(p, cfg.root)))
    return None


# ------------------------------------------------------------------------------------------------ close [11]
def close_lines(cfg, filing=False, who=None):
    """`krokai close` [11]: `(lines, ok)`, or None when the matter has no petition workspace. Gated (ok False): a broken
    manifest, a section whose words are not in the letter `check` reads. Advisory: the criteria count.
    🔴 K332 (Codex F-01 / F-03, K331 rows 1-3): under the FILING profile a workspace with no section, and every red
    «before filing» item of `petition status` (a required prong or base argued nowhere, a section declared and not
    written, evidence the matter does not hold, the criteria count below the category's minimum ...), gate too - an
    empty NIW / O-1A workspace and three empty EB-1A sections closed ALL CLEAR. The default profile lists them, ungated.
    `who` (a list, when given) gets who the lines name - `krokai next`'s «who» (K416)."""
    ws = W.workspace_dir(cfg)
    if not ws or not os.path.isfile(os.path.join(ws, W.MANIFEST)):
        return None
    sp = _Space(cfg)
    quiet = []
    if sp.load(quiet.append, need_category=False):
        return ["[11] petition workspace: %s  🔴" % (quiet[0].lstrip("🔴 ") if quiet else "it cannot be read")], False
    if not sp.secs:
        # K401: the step named no command - `krokai next` showed this item with nothing to do. K416: and it said «agent»
        # while what it waits for, which criteria the letter argues, is the attorney's decision - K415 measured one
        # fresh agent of three choosing five criteria itself. The first line says so: it is the line `next` shows.
        how = ("      `krokai petition status` lists the criteria; `krokai petition choose <criterion> --evidence <ids>` "
               "records each the attorney chose as a section")
        if who is not None:
            who.extend(["attorney", "agent"])
        cl = _category_homes(cfg, lambda *_a: None)          # K405c2 (D9): under the first line, never a gate
        more = ["      " + cl] if cl else []
        cmp, dprobs = _decisions(cfg, sp) if sp.cat else (None, [])
        if cmp is not None:                                  # K405d (D8): a decision recorded ahead of the drafter
            from .decision_register import gap_lines
            more += ["      " + ln for ln in gap_lines(cmp, dprobs)]
        if filing:
            return ["[11] petition workspace: no section yet - which criteria it argues is the attorney's decision; "
                    "under the filing profile nothing of the letter is written  🔴"] + more + [how], False
        return ["[11] petition workspace: no section yet - which criteria it argues is the attorney's decision"] + more + [
            how], True
    pet = _letter_state(cfg)
    lines, ok = [], True
    if pet.get("problems"):
        lines += ["[11] petition workspace: %s  🔴" % p for p in pet["problems"]]
        ok = False
    if not os.path.isfile(sp.m["_letter"]):
        lines.append("[11] petition letter: not assembled - krokai petition assemble, then krokai check  🔴")
        ok = False
    elif pet.get("changed"):
        lines.append("[11] petition letter: %d section(s) are not in it as they stand now - the letter on disk is not "
                     "what the sections say: krokai petition assemble, then krokai check  🔴" % len(pet["changed"]))
        ok = False
    elif ok and not pet.get("layout"):
        lines.append("[11] petition letter: it holds every section as it stands now  ✅")
    if os.path.isfile(sp.m["_letter"]):
        # 🔴 K335b: the letter that would be filed is not the sections joined in the order (`workspace._layout`) - the
        # same gate as a section not in it, in both profiles: the letter on disk is not what the sections say
        for ln in W.layout_lines(pet, cfg.root):
            lines.append("[11] petition letter: %s  🔴" % ln)
            ok = False
    if sp.cat:
        sev, line = _threshold(sp, sp.argued(written=True), sp.argued(), offered=_offered(cfg, sp.cat))
        if line:
            lines.append("     %s (%s)%s" % (line, "see below" if filing and sev == "🔴" else "advisory",
                                              "  🟡" if sev else ""))
        got = []
        status(cfg, printer=lambda _s: None, findings=got)
        red = [m for sev2, m in got if sev2 == "🔴"]
        if red and filing:
            lines.append("[11] before filing (krokai petition status): %d red - gated under the filing profile  🔴"
                         % len(red))
            lines += ["      • %s" % m for m in red[:8]] + (["      ... and %d more" % (len(red) - 8)] if len(red) > 8
                                                             else [])
            ok = False
        elif red:
            lines.append("     before filing (krokai petition status): %d red - advisory here; `krokai close --filing` "
                         "gates on them  🟡" % len(red))
    cl = _category_homes(cfg, lambda *_a: None)              # K405c2 (D9): under the step's first line, never a gate
    # 🔴 K405d (design K405b D8): what the sections argue beside what a person stated - under the step's first line
    # (`next` keeps its «what»), 🟡 in both profiles, never in `ok` (D7: no exit code reads the register)
    cmp, dprobs = _decisions(cfg, sp) if sp.cat else (None, [])
    from .decision_register import gap_lines
    under = ([cl] if cl else []) + (gap_lines(cmp, dprobs, argued_in=sp.argued()) if cmp is not None else [])
    for k, ln in enumerate(under):
        lines.insert((1 if lines else 0) + k, "      " + ln)
    if under and who is not None:
        who.extend(["attorney", "agent"])
    return lines, ok
