# -*- coding: utf-8 -*-
"""Petition categories as data: which provisions each category rests on - the statute, the regulation's definition and
criteria list, the Policy Manual chapters - as ADDRESSES with short labels, never the law's words.

🔴 WHY THIS FILE EXISTS. The EB-1 / O-1 / NIW work needs one place that says which paragraphs each category rests on,
so the later steps start from the law rather than from a model's memory of it. Measured on copies downloaded the same
day: a model's list put the national interest waiver at a paragraph that is labor certification in the regulation (the
waiver is a clause one level down), and the outstanding-researcher list most memories repeat has no comparable-evidence
paragraph - the current regulation does, and it moved the later paragraphs down one. Every address in
`petitions/*.json` was read off downloaded copies (each file's `read` names the day and the editions), and `krokai
library --category <id>` reads every one against the user's OWN copies with the subsection reader - the layer that
catches a publisher's renumbering, or a wrong address here.

The files carry no law text on purpose: a paraphrase of a criterion is the law in disguise, and the wording a petition
quotes is sliced from the user's copy (`krokai bank add`). A label is a name of at most five words, and every short
field has a length cap (`problems`).

They live beside `packs/`, never in it: `citations.available_packs()` loads every `.json` there as a citation pack.

🔴 A SHARED READING. The subsection reader can locate an existing path at the wrong paragraph - measured: a letter
paragraph «(i)» read as a roman numeral sent a whole paragraph's paths into the paragraph before it, and a level-2
«(5)» was found at an italic level-5 «( 5 )» of the same section. «Exists» stays true there by luck, and a renumbering
would go unseen. Two different paths can never start at one marker, so `resolve` locates every shipped address of the
section and names a reading two of them share («shared»): at least one of the two is misread - read both in your copy.
It cannot see a misreading that lands on a paragraph no category names.
"""

import io
import json
import os
import re

from ._datadir import data_dir

__all__ = ["directory", "available", "load", "items", "prongs_of", "problems", "resolve", "sources", "shared",
           "cli_category"]

SCHEMA = 1
LABEL_WORDS = 5               # a label names («Prizes or awards»); it never states the criterion
TEXT_CAP = 60                 # id, title, form, label: law text does not fit
ADDRESS_CAP = 120             # an address (a decision's name included) and a `fetch` source
LONG_CAP = 400                # `_what`, `no_comparable`, the editions in `read`: prose about the file, never the law
SLOT_PROSE = ("fact", "gatherer", "question", "decides")   # K376: the slot fields that are sentences
# 🔴 K439c5 (K439b D8): a criterion's own research protocol - the law its research reads beyond its own address, the
# passages to bank as entries of their own, the mistakes of THIS criterion and when to stop. The generic protocol
# (`protocol.REVIEW`, code) had no per-criterion scope: an agent researching prizes or awards was never told that
# funding, a nomination or a team announcement without the person is no receipt, nor when to stop. Data, so the
# criterion's own rule's words (O-1A's awards rule has no «lesser») decide the category's questions; addresses only,
# each read against the packs like every other address (`items`); the prose is krokai's questions, never the law's words
PROTOCOL = ("read", "bank", "review", "stop")
PROTOCOL_PROSE = ("bank", "review", "stop")
# K439r2 (K439q2 D9): optional - the generic review lines (`protocol.REVIEW` keys) a criterion's own subject contradicts,
# left out of its printout; a self-test holds each shipped key to REVIEW (this module imports no protocol: K194's layers)
PROTOCOL_LEAVE = "leave_out"
_QUOTE_MARKS = re.compile("[\"«»“”]")
GROUPS = ("statute", "standard", "base", "criteria", "comparable", "final_merits", "other")
STATES = ("exists", "shared", "absent", "on disk", "not downloaded", "not checked")
_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,31}$")
_MARKS = re.compile(r"((?:\([^()\s]{1,8}\))*)\s*$")
_PRONG_ID = re.compile(r"prong-\d{1,2}$")


def prongs_of(cat):
    """K377c: a category's prongs (Matter of Dhanasar) as [(id, label)] in the file's order. `prongs.items` holds
    {id, label}; a file written before K377c names them in `prongs.labels` (bare strings, GB-U3) - read as
    prong-1..prong-N in their order: the ids a section's «argues» and `aao find` already use stay what they were."""
    pr = cat.get("prongs") if isinstance(cat, dict) and isinstance(cat.get("prongs"), dict) else {}
    if isinstance(pr.get("items"), list):
        return [(it.get("id"), it.get("label")) for it in pr["items"] if isinstance(it, dict)]
    return [("prong-%d" % k, lab) for k, lab in enumerate(pr.get("labels") or (), 1)]


def directory():
    """The shipped `petitions/` folder: inside the installed package, or beside it in a clone (`data_dir`)."""
    return data_dir("petitions")


def available(folder=None):
    d = folder or directory()
    if not os.path.isdir(d):
        return []
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json") and not f.startswith("_"))


def load(cid, folder=None):
    """One category's data. ValueError on an unknown id, or on a file whose shape `problems` rejects."""
    if cid not in available(folder):
        raise ValueError("no petition category %r - known: %s" % (cid, ", ".join(available(folder)) or "none"))
    with io.open(os.path.join(folder or directory(), cid + ".json"), encoding="utf-8") as f:
        cat = json.load(f)
    bad = problems(cat)
    if bad:
        raise ValueError("petition category %r is malformed: %s" % (cid, "; ".join(bad)))
    return cat


# 🔴 K439z2 (K439z D1): step two - the final merits, where USCIS weighs the whole record - printed only the generic list
# in `agents --criterion final-merits`, with no word of what the guide asks there (the significance of each item
# explained, acclaim kept up over time, the person's own standing). Its block lives on the FIRST entry of its group,
# beside the address it reads, as the one-time route's lives on `threshold.one_time` (K439c6); comparable evidence's
# the same way (K439z3 fills it). (structural id, the category group that holds it)
# K440c2 (K440b D10): the base too - EB-2's degree, its evaluation and the jobs after it - `agents --criterion base`
# printed only the generic list. Its block is on the first entry of «base», beside 8 C.F.R. § 204.5(k)(3)(i).
STRUCTURAL_PROTOCOL = (("base", "base"), ("comparable", "comparable"), ("final-merits", "final_merits"))


def protocol_holders(cat):
    """[(id, data)] of every place that may carry a `protocol` block: each criterion, the one-time route, each prong's
    item (K440x), then the first entry of «comparable» and of «final_merits» - the one walk `items`, `problems` and
    `protocol.render` share."""
    th = cat.get("threshold") if isinstance(cat.get("threshold"), dict) else {}
    one = th.get("one_time") if isinstance(th.get("one_time"), dict) else {}
    out = [(c.get("id"), c) for c in cat.get("criteria") or () if isinstance(c, dict)] + [("one-time", one)]
    # K440x (K440w D1, D10): a prong's own item of `prongs.items` - the first prong carries its protocol block there,
    # beside its id and label (`agents --criterion prong-1` printed only the generic list)
    pr = cat.get("prongs") if isinstance(cat.get("prongs"), dict) else {}
    its = pr.get("items") if isinstance(pr.get("items"), list) else []
    out += [(it.get("id"), it) for it in its if isinstance(it, dict)]
    for sid, group in STRUCTURAL_PROTOCOL:
        g = cat.get(group)
        if isinstance(g, list) and g and isinstance(g[0], dict):
            out.append((sid, g[0]))
    return out


def protocol_of(cat, cid):
    """The `protocol` block of one id of `criteria.ids` - {} when its data carries none (a prong whose item has no
    block, a route)."""
    for i, data in protocol_holders(cat):
        if i == cid:
            pro = data.get("protocol")
            return pro if isinstance(pro, dict) else {}
    return {}


def items(cat):
    """`[(group, label, address)]` in reading order - every address the category names (one may stand twice)."""
    out = []

    def add(group, it):
        if isinstance(it, dict) and it.get("address"):
            out.append((group, it.get("label") or "", it["address"]))
    th, pr = cat.get("threshold"), cat.get("prongs")
    th, pr = (th if isinstance(th, dict) else {}), (pr if isinstance(pr, dict) else {})
    for g in ("statute", "standard", "base"):
        for it in cat.get(g) or ():
            add(g, it)
    add("threshold", {"label": "at least %s criteria" % th.get("at_least"), "address": th.get("address")})
    add("threshold", th.get("one_time"))
    for it in th.get("guide") or ():
        add("threshold", it)
    for g in ("criteria", "comparable"):
        for it in cat.get(g) or ():
            add(g, it)
    add("prongs", pr.get("decision"))
    for it in pr.get("guide") or ():
        add("prongs", it)
    for g in ("final_merits", "other"):
        for it in cat.get(g) or ():
            add(g, it)
    # 🔴 K377 (C14): a criterion's evidence slots cite the Policy Manual too - `library --category` and the pack check
    # walked every group but the slots, so a slot's `pm` address was never read against a copy or the packs
    # K440c2: the slots' own walk (`slots.holders`) - this list kept the criteria and the one-time route only, so the
    # slots of comparable evidence (K439z3b) and of the base never reached the pack check or `library --category`
    from .slots import holders
    for cid, c in holders(cat):                         # K439c6: the one-time route's slots and protocol too
        for s in (c.get("slots") if isinstance(c.get("slots"), list) else ()) or ():
            if isinstance(s, dict) and s.get("pm"):
                add("slots", {"label": "%s/%s" % (cid, s.get("id")), "address": s["pm"]})
    for _cid, c in protocol_holders(cat):              # K439c5: a criterion's own reading list, read like the rest
        pro = c.get("protocol")                         # (K439z2: step two's and comparable evidence's too)
        for it in (pro.get("read") if isinstance(pro, dict) and isinstance(pro.get("read"), list) else ()) or ():
            add("protocol", it)
    return out


def _strings(x, path=""):
    if isinstance(x, str):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            for r in _strings(v, "%s.%s" % (path, k) if path else k):
                yield r
    elif isinstance(x, list):
        for i, v in enumerate(x):
            for r in _strings(v, "%s[%d]" % (path, i)):
                yield r


def problems(cat, packs=None):
    """What is wrong with one category's data - [] when nothing. Without `packs`: the shape and the caps; with them
    also that every address parses into the path it writes, that its source stands in `fetch`, and that every source
    has a download suggestion."""
    if not isinstance(cat, dict):
        return ["not a JSON object"]
    out = []
    if cat.get("schema") != SCHEMA:
        out.append("schema is %r, this krokai reads %d" % (cat.get("schema"), SCHEMA))
    for k in ("id", "title", "form"):
        if not isinstance(cat.get(k), str) or not cat[k]:
            out.append("%s missing" % k)
    if isinstance(cat.get("id"), str) and not _ID.match(cat["id"]):
        out.append("id %r: lower-case letters, digits and dashes" % cat["id"])
    for path, s in _strings(cat):
        top = re.split(r"[.\[]", path)[0]
        leaf = path.rsplit(".", 1)[-1].split("[")[0]
        # K376: a slot's what / who / question is krokai's own prose for the drafter and the client - never the law
        cap = LONG_CAP if top in ("_what", "no_comparable", "read", "index") or (
            ".slots[" in path and leaf in SLOT_PROSE) or (".protocol." in path and leaf in PROTOCOL_PROSE) else (
            ADDRESS_CAP if top == "fetch" or path.endswith("address") else TEXT_CAP)
        if len(s) > cap:
            out.append("%s is %d characters (cap %d) - law text does not belong here" % (path, len(s), cap))
    for g in GROUPS:
        v = cat.get(g, [])
        if not isinstance(v, list) or any(not isinstance(i, dict) or not i.get("label") or not i.get("address")
                                          for i in v):
            out.append("%s: a list of {label, address}" % g)
    crit = cat.get("criteria") if isinstance(cat.get("criteria"), list) else []
    if not crit:
        out.append("criteria: none")
    ids = [c.get("id") for c in crit if isinstance(c, dict)]
    if len(set(ids)) != len(ids) or any(not isinstance(i, str) or not _ID.match(i) for i in ids):
        out.append("criteria: each needs its own lower-case id")
    th = cat.get("threshold")
    if not isinstance(th, dict) or not isinstance(th.get("at_least"), int) or not th.get("address"):
        out.append("threshold: {at_least, address, one_time, guide}")
    elif not 1 <= th["at_least"] <= len(crit):
        out.append("threshold: at least %d of %d criteria" % (th["at_least"], len(crit)))
    if not cat.get("comparable") and not cat.get("no_comparable"):
        out.append("comparable: an address, or no_comparable with the reason")
    pr = cat.get("prongs")
    if bool(cat.get("base")) != bool(pr):
        out.append("base and prongs go together (the national interest waiver)")
    if pr and (not isinstance(pr, dict) or not pr.get("decision")
               or isinstance(pr.get("items"), list) == isinstance(pr.get("labels"), list)):
        out.append("prongs: {decision, guide, items} - items a list of {id, label} (labels, the bare names of a file "
                   "written before K377c, never beside items)")
    elif pr:
        got = prongs_of(cat)
        pids = [i for i, _l in got]
        if not got or len(set(pids)) != len(pids) or any(not isinstance(i, str) or not _PRONG_ID.match(i)
                                                         for i in pids):
            out.append("prongs: each item {id, label} has its own id prong-N - the id a section's «argues» names")
    names = [lab for _g, lab, _a in items(cat)]
    if isinstance(pr, dict):
        names += [lab for _i, lab in prongs_of(cat)]
    for lab in names:
        if not isinstance(lab, str) or len(lab.split()) > LABEL_WORDS:
            out.append("label %r is over %d words - a label names, it does not state" % (lab, LABEL_WORDS))
    if not isinstance(cat.get("fetch"), list) or not cat["fetch"]:
        out.append("fetch: the source addresses")
    # K394d2 (design K394d §3 S-4): a category whose USCIS page asks for an exhibit index carries the page's own
    # sentence, its address, its «Last Reviewed/Updated» day and the day krokai read it - `close --filing` / `next`
    # quote it in step [17]; an «index» that says less is no index entry
    if "index" in cat:
        ix = cat["index"]
        if not isinstance(ix, dict) or set(ix) != {"url", "page_date", "read", "words", "why"}:
            out.append("index: {url, page_date, read, words, why}")
        elif not (str(ix["url"]).startswith("https://www.uscis.gov/")
                  and re.match(r"\d\d/\d\d/\d{4}$", str(ix["page_date"]))
                  and re.match(r"\d{4}-\d\d-\d\d$", str(ix["read"]))
                  and all(isinstance(ix[k], str) and ix[k].strip() for k in ("words", "why"))):
            out.append("index: a uscis.gov address, the page's date MM/DD/YYYY, the day read YYYY-MM-DD, its words, why")
    for cid, c in protocol_holders(cat):                # K439c5: a criterion's own protocol (K439c6: the one-time
        if isinstance(c, dict) and "protocol" in c:     # route's too; K439z2: step two's and comparable evidence's)
            out.extend("%s: protocol %s" % (cid, p) for p in _protocol_problems(c["protocol"]))
    for _sid, g in STRUCTURAL_PROTOCOL:                 # K439z2: only the group's first entry is ever read
        later = [i for i, it in enumerate(cat.get(g) or ()) if i and isinstance(it, dict) and "protocol" in it]
        if later:
            out.append("%s[%d]: a protocol block lives on the group's first entry, beside the address it reads - "
                       "krokai reads no other" % (g, later[0]))
    for c in crit:                     # K439u (K439t2 D9 b): a comparison's lines read their own category's guide
        if isinstance(c, dict) and c.get("compares") and not (isinstance(c.get("guide"), str) and c["guide"].strip()):
            out.append("%s: compares - with guide, the address of the Policy Manual chapter its lines read"
                       % c.get("id"))
    # K440x2 (K440w D2): a prong's own item may carry a field line too (the first prong's statements of the endeavor)
    pr = cat.get("prongs") if isinstance(cat.get("prongs"), dict) else {}
    pits = [x for x in (pr.get("items") if isinstance(pr.get("items"), list) else ()) if isinstance(x, dict)]
    for c in list(crit) + pits:        # K440f2 (K440e D2): a field line reads an attribute of one of its own anchors
        if isinstance(c, dict) and "field_line" in c:
            v, sl = c["field_line"], {s.get("id"): s for s in c.get("slots") or () if isinstance(s, dict)}
            sid, _sep, aid = v.partition("/") if isinstance(v, str) else ("", "", "")
            # K440o (K440n D2): or, on a salary criterion's anchor, the own side's occupation - a side flag the pay
            # record's slot never declares (`slots.OWN_FLAGS`); the AAO read a tax auditor's salary as not based on
            # the claimed area of exceptional ability (JUN112025_01B5203), and no view set the two side by side
            side = c.get("compares") == "salary" and aid == "occupation"
            # K440r (K440q D4): or an attribute of a companion keyed by name - each association's field as its own
            # profile states it (EB-2's (E) membership): K440p's samples set no association's field beside the
            # matter's in any view; a companion bound by fact (a transcript) stays refused - its facts are no anchor's
            by_name = sl.get(sid, {}).get("kind") == "companion" and sl[sid].get("per") not in (None, "anchor", "matter")
            if not (v.count("/") == 1 and (sl.get(sid, {}).get("kind") == "anchor" or by_name) and (side or any(
                    isinstance(a, dict) and a.get("id") == aid for a in sl[sid].get("attrs") or ()))):
                out.append("%s: field_line - «<slot>/<attribute>» of one of its own anchors, or of a companion keyed "
                           "by name" % c.get("id"))
        # K440o (K440n D3): an own pay record banked --prospective or of kind offer is named by `petition status` -
        # EB-2's (D) reads «has commanded» and its guide is not EB-1A's (F.2(B)(1)) or O-1's rule; only where the
        # category's data says so, so the pay record's slot keeps one shape across categories (k377b)
        if isinstance(c, dict) and "offer_line" in c and not (c["offer_line"] is True and c.get("compares") == "salary"):
            out.append("%s: offer_line - true, on a criterion that compares salary" % c.get("id"))
        if isinstance(c, dict) and "field_names" in c and not (  # K440i2 (K440h D3): the words the header names
                "field_line" in c and isinstance(c["field_names"], str) and c["field_names"].strip()):
            out.append("%s: field_names - what this criterion's words name, words beside a field_line" % c.get("id"))
    # K440z2 (K440z D6): a prong's view may print another prong's anchor facts at its head, read-only - Dhanasar's
    # second prong asks whether the person is well positioned to advance THE PROPOSED endeavor (26 I&N Dec. at 890), the
    # one the first prong's records state; a binding across criteria is outside K377's grammar (K440z D1 (c))
    # K440z7 (K440z6 D6, D13): or a list of two such objects, each another prong's anchor - the third prong reads the
    # first two together (6 USCIS-PM F.5(D)(3): the endeavor and the person's position, taken together)
    for c in list(crit) + pits:
        if not (isinstance(c, dict) and "beside" in c):
            continue
        bs = c["beside"] if isinstance(c["beside"], list) and 1 <= len(c["beside"]) <= 2 else [c["beside"]]
        ok_all = c in pits and not (isinstance(c["beside"], list) and len(c["beside"]) != len(bs))
        for b in bs:
            good = ok_all and isinstance(b, dict) and set(b) == {"anchor", "attrs"} and isinstance(b["anchor"], str) \
                and isinstance(b["attrs"], list) and 1 <= len(b["attrs"]) <= 5 and len(set(map(str, b["attrs"]))) == \
                len(b["attrs"])
            pid, _sep, sid = b["anchor"].partition("/") if good else ("", "", "")
            other = next((x for x in pits if x.get("id") == pid), None) if good and pid != c.get("id") else None
            slot = next((s for s in (other or {}).get("slots") or () if isinstance(s, dict) and s.get("id") == sid),
                        None)
            aids = {a.get("id") for a in (slot or {}).get("attrs") or () if isinstance(a, dict)}
            if not (slot and slot.get("kind") == "anchor" and all(a in aids for a in b["attrs"])) or (
                    len(bs) == 2 and bs[0].get("anchor") == bs[1].get("anchor") if all(
                        isinstance(x, dict) for x in bs) else False):
                out.append("%s: beside - on a prong's own item, {\"anchor\": \"<another prong>/<its anchor slot>\", "
                           "\"attrs\": [1-5 attribute ids of that anchor]}, or a list of two such for two different "
                           "anchors: those facts, read-only, at the head of its view" % c.get("id"))
                break
    from .slots import data_problems                                   # K376: a criterion's evidence slots
    out.extend(data_problems(cat))
    if packs is not None and not out:
        out.extend(_pack_problems(cat, packs))
    return out


def _protocol_problems(pro):
    """What is wrong with a criterion's `protocol` block (K439c5) - [] when nothing. `read` a list of {label, address}
    (`items` reads each against the packs); `bank` a list of sentences; `review` a list of [name, question] - a question
    ends with «?»; `stop` one sentence. None of krokai's prose quotes: a quotation mark is how a law sentence would get
    in (the bank is its one home)."""
    if not isinstance(pro, dict) or not pro or any(k not in PROTOCOL + (PROTOCOL_LEAVE,) for k in pro):
        return ["is {%s} - one or more of them" % ", ".join(PROTOCOL)]
    out = []
    lo = pro.get(PROTOCOL_LEAVE)
    if lo is not None and (not isinstance(lo, list) or not lo or any(
            not isinstance(k, str) or not re.match(r"^[a-z][a-z-]{1,30}$", k) for k in lo)):
        out.append("leave_out: a list of the generic review lines' keys (`protocol.REVIEW`)")
    rd = pro.get("read", [])
    if not isinstance(rd, list) or any(not isinstance(i, dict) or set(i) != {"label", "address"}
                                       or not all(isinstance(i[k], str) and i[k] for k in i) for i in rd):
        out.append("read: a list of {label, address}")
    bk = pro.get("bank", [])
    if not isinstance(bk, list) or any(not isinstance(s, str) or not s.strip() for s in bk):
        out.append("bank: a list of sentences")
    rv = pro.get("review", [])
    if not isinstance(rv, list) or any(not isinstance(p, list) or len(p) != 2 or not all(isinstance(x, str) and x.strip()
                                                                                       for x in p) for p in rv):
        out.append("review: a list of [name, question] pairs")
    else:
        for name, q in rv:
            if len(name) > TEXT_CAP:
                out.append("review: the name «%s…» is over %d characters" % (name[:30], TEXT_CAP))
            if not q.rstrip().endswith("?"):
                out.append("review: «%s» asks no question - it ends with «?»" % name)
    if "stop" in pro and not (isinstance(pro["stop"], str) and pro["stop"].strip()):
        out.append("stop: one sentence")
    prose = [s for s in (bk if isinstance(bk, list) else ()) if isinstance(s, str)] + [
        x for p in (rv if isinstance(rv, list) else ()) if isinstance(p, list) for x in p if isinstance(x, str)] + [
        pro["stop"] if isinstance(pro.get("stop"), str) else ""]
    if any(_QUOTE_MARKS.search(s) for s in prose):
        out.append("krokai's own words quote nothing - a law sentence lives in the bank")
    return out


def _key(addr, packs):
    """The source key of an address that names no section path (a decision): the packs' first, a bare name aside."""
    ks = sorted(k for k in packs.keys([addr]) if k and k[0] != "matter")
    return ks[0] if ks else None


def _pack_problems(cat, packs):
    from . import subsections as sub
    from .suggest import suggest_for_key
    out, src = [], {}
    for s in cat["fetch"]:
        k = _key(s, packs)
        if k is None:
            out.append("fetch %r: the packs read no source in it" % s)
            continue
        sug = suggest_for_key(k)
        if sug is None or not sug.url:
            out.append("fetch %r: no download suggestion" % s)
        src[s] = k
    used = set()
    for g, _lab, a in items(cat):
        hs = sub.hits_of(a, packs)
        if hs:
            h = hs[0]
            k = tuple(h["key"])
            written = _MARKS.search(a).group(1)
            if sub._fmt(h["path"]) != written or h["how"] != "full":
                out.append("%s %r: the packs read it as %s %s" % (g, a, h["sec"], sub._fmt(h["path"]) or "-"))
        else:
            k = _key(a, packs)
            if k is None:
                out.append("%s %r: the packs read no address in it" % (g, a))
                continue
        if k not in src.values():
            out.append("%s %r: its source %s is not in fetch" % (g, a, "/".join(k)))
        used.add(k)
    for s, k in src.items():
        if k not in used:
            out.append("fetch %r: no address of this category stands in it" % s)
    for c in cat.get("criteria") or ():                                # K439u: a guide is a source the category fetches
        g = c.get("guide") if isinstance(c, dict) else None
        if g and _key(g, packs) not in src.values():
            out.append("%s guide %r: its source is not in fetch" % (c.get("id"), g))
    return out


def shared(located):
    """`located` [(address, paragraph, place)] -> {address: [other addresses read at the same place]} for every place
    two DIFFERENT paragraphs share (`paragraph` = (section, path); the same paragraph in two spellings is not a share)."""
    at = {}
    for addr, para, place in located:
        at.setdefault(place, {}).setdefault(para, addr)
    out = {}
    for addr, para, place in located:
        others = sorted(a for p, a in at[place].items() if p != para)
        if others:
            out[addr] = others
    return out


def resolve(cat, corpus, packs, keymap, root=None, shipped=None):
    """Every address of the category read against the user's own copies: `[{group, label, address, state, detail}]`,
    `state` in STATES. A shared reading is looked for among `shipped` (every address of every shipped category) - by
    default this category's own."""
    from . import subsections as sub
    secs = sub._Sections(corpus, keymap)

    def place(h):
        for p, r in secs.holders(h):
            c = r.chain(h["path"])
            if c:
                return (p, c[0])
        return None
    rows, located = [], []
    for g, lab, a in items(cat):
        row = {"group": g, "label": lab, "address": a, "state": "not checked", "detail": ""}
        rows.append(row)
        hs = sub.hits_of(a, packs)
        if not hs:
            k = _key(a, packs)
            if k is None:
                row["detail"] = "the matter's citation packs read no address in it"
                continue
            files = sorted(keymap.resolve(k) or ())
            row["state"] = "on disk" if files else "not downloaded"
            row["detail"] = ", ".join(sub._rel(p, root) for p in files)
            continue
        h = hs[0]
        if not keymap.resolve(tuple(h["key"])):
            row["state"] = "not downloaded"
            continue
        st = sub._existence(h, secs, root)
        row["state"] = st["state"]
        if st["state"] == "absent":
            row["detail"] = "your copy stops at %s (%s)" % (_section(h) + (st.get("deepest") or ""),
                                                           ", ".join(st.get("copies") or ()))
        elif st["state"] == "not checked":
            row["detail"] = st.get("why") or ""
        row["_h"] = h
    pool = set(shipped) if shipped is not None else set()
    pool.update(r["address"] for r in rows)
    for a in sorted(pool):
        hs = sub.hits_of(a, packs)
        if not hs or hs[0]["kind"] not in ("cfr", "usc") or not hs[0]["path"] or not keymap.resolve(tuple(hs[0]["key"])):
            continue
        w = place(hs[0])
        if w:
            located.append((a, (hs[0]["sec"], tuple(hs[0]["path"])), w))
    sh = shared(located)
    for row in rows:
        h = row.pop("_h", None)
        if row["state"] == "exists" and h is not None and row["address"] in sh:
            row["state"] = "shared"
            row["detail"] = "read at the same place as " + "; ".join(sh[row["address"]])
    return rows


def _section(h):
    from . import subsections as sub
    return sub._label(h)


def sources(cat, packs, keymap, root=None):
    """`[(source, [files on disk], suggestion or None)]` for the category's `fetch` list."""
    from .suggest import suggest_for_key
    from . import subsections as sub
    out = []
    for s in cat.get("fetch") or ():
        k = _key(s, packs)
        files = sorted(keymap.resolve(k) or ()) if k else []
        out.append((s, [sub._rel(p, root) for p in files], suggest_for_key(k) if k else None))
    return out


# ------------------------------------------------------------------------------------- `krokai library --category`
def cli_category(a):
    """`krokai library --category` (the list), `--category <id>` (its addresses against your copies; exit 1 when one
    is absent), `--suggest-fetches --category <id>` (the download commands for its sources)."""
    clash = [f for f, on in (("--bank", getattr(a, "bank", False)), ("--recipes", getattr(a, "recipes", False)),
                             ("--refresh", getattr(a, "refresh", False)), ("--apply", getattr(a, "apply", False)))
             if on]
    if clash:
        print("--category runs alone (or with --suggest-fetches): run %s as its own `krokai library` command"
              % " / ".join(clash))
        return 2
    cid = a.category
    if not cid:
        return _print_list()
    try:
        cat = load(cid)
    except ValueError as e:
        print(str(e))
        return 2
    from .config import load as load_cfg
    from .corpus import corpus_for        # K194b: not from `run` - the command layer
    from .citations import load_packs
    from .address import KeyMap
    cfg = load_cfg(a.dir)
    corpus = corpus_for(cfg, quiet=True)
    packs = load_packs(cfg["citation_packs"])
    keymap = KeyMap(corpus, packs)
    print("%s · form %s · %s" % (cat["title"], cat["form"], cat["id"]))
    if getattr(a, "suggest_fetches", False):
        return _print_sources(cat, packs, keymap, cfg.root)
    shipped = [x for c in available() for _g, _l, x in items(load(c))]
    rows = resolve(cat, corpus, packs, keymap, root=cfg.root, shipped=shipped)
    return _print_rows(cat, rows)


def _print_list():
    print("Petition categories - the addresses of the law each rests on, with short labels (no law text):")
    for cid in available():
        try:
            c = load(cid)
        except ValueError as e:
            print("  %-10s 🔴 %s" % (cid, e))
            continue
        print("  %-10s %-6s %s  (%d criteria, at least %d)" % (cid, c["form"], c["title"], len(c["criteria"]),
                                                              c["threshold"]["at_least"]))
    print("`krokai library --category <id>` checks every address of one category against your own copies; "
          "`--suggest-fetches --category <id>` prints the downloads it needs.")
    return 0


def _print_rows(cat, rows):
    ed = "; ".join("%s: %s" % kv for kv in sorted((cat.get("read") or {}).get("editions", {}).items()))
    print("Addresses read %s off %s. Checked now against your copies:" % ((cat.get("read") or {}).get("on", "?"), ed))
    group = None
    for r in rows:
        if r["group"] != group:
            group = r["group"]
            head = group.replace("_", " ")
            if group == "criteria":
                head += " (at least %d)" % cat["threshold"]["at_least"]
            print("\n  %s" % head)
        print("    %-15s %s - %s" % (r["state"], r["address"], r["label"]))
        if r["detail"]:
            print("    %-15s %s" % ("", r["detail"]))
    if cat.get("prongs"):
        print("\n  the three prongs (%s): %s" % (cat["prongs"]["decision"]["label"],
                                                 "; ".join("%s %s" % (i, lab) for i, lab in prongs_of(cat))))
    if cat.get("no_comparable"):
        print("\n  no comparable evidence: %s" % cat["no_comparable"])
    n = {s: sum(1 for r in rows if r["state"] == s) for s in STATES}
    print("\n%s" % ", ".join("%d %s" % (n[s], s) for s in STATES if n[s] or s in ("exists", "absent")))
    if n["absent"]:
        print("🔴 absent: your copy has no such paragraph - the publisher renumbered it, or this category file is "
              "wrong. Read the paragraph in your copy before you cite it.")
    if n["shared"]:
        print("🟡 shared: the check reads two different paragraphs at one place - at least one is misread. Read each "
              "in your copy.")
    if n["not downloaded"]:
        print("Missing sources: `krokai library --suggest-fetches --category %s` prints the downloads." % cat["id"])
    return 1 if n["absent"] else 0


def _print_sources(cat, packs, keymap, root):
    print("Sources this category rests on:")
    for s, files, sug in sources(cat, packs, keymap, root):
        if files:
            print("  on disk         %s  (%s)" % (s, ", ".join(files)))
            continue
        print("  not downloaded  %s" % s)
        if sug is not None and sug.command:
            print("      %s" % sug.command)
            if sug.caveat == "requires_date":
                print("      note: replace {DATE} first - see SITE-ACCESS.md, or `krokai doctor --probe-sites`")
            elif sug.note:
                print("      %s" % sug.note)
        elif sug is not None:
            print("      %s" % sug.note)
    return 0
