# -*- coding: utf-8 -*-
"""K376 (2026-12-15): a criterion's EVIDENCE SLOTS - what the criterion needs, as data, and what the matter holds.

The category data (`petitions/<category>.json`) gives a criterion «slots»: the ITEM side (the thing itself - an
article) and the CONTEXT side (about its source - the outlet's audience). A slot carries addresses only, never the
law's words (P5): its Policy Manual address, who gathers it, what kind of fact fills it, who decides what about it (the
tool, the agent, a human, the attorney) and the question krokai asks the client when it is empty.

A slot is held by fact-bank entries - `facts add --side item|context`, sliced from an exhibit, each declared value
(title, date, author; measure, period) tested against its slice. The context side binds to a SOURCE, the label both
sides carry (`--source`): an outlet's dossier is every context fact naming it, shared by every article in that outlet.
No third store (K376's answer to K372b's open question): the evidence manifest records FILES and their bytes, append
only; the fact bank records what the files SAY, sliced - an outlet's figures are things a file says. The salary sides
(`--side own|benchmark`, K047 / K245) stay as they are: they are the item and context of the high-salary criterion,
read by `salary.py`; a later fan-out (K377) maps them, nothing is migrated.

The checks (K372 §4.5, 1-4) - each a listing (🟡), never a verdict, never the exit code, never a gate of `close`:
1. an item shows its title, date and author - the list the regulation itself gives for this criterion (8 C.F.R.
   § 204.5(h)(3)(iii); § 214.2(o)(3)(iii)(B)(3)) - and a foreign-language item has a translation recorded (K374);
2. a context figure's period covers its item's date;
3. the figure's measure is named - visits are not unique visitors, copies printed are not readers;
4. who stated it is named - the outlet about itself, the petitioner or the employer is not an independent measure.
Measured behind them, one decision for all three of 2-4: AAO JUL142021_02B2203 (EB-1A, criterion (iii)) gave an
editor's own figure of unique users a year no significant weight - no objective source; the analytics figure beside it
counted «total visits» (higher than unique visitors, the AAO noted) for one month of 2016, years after the articles of
2010 and 2012. Whether an outlet qualifies, whether a criterion is satisfied, whether evidence is enough: the
attorney's decision - krokai lists what holds each slot and what is empty (9 of 13 K372 panel answers raised UPL)."""
from __future__ import annotations

import calendar
import datetime
import re

from .normalize import normalise, strip_markdown

SIDES = ("item", "context")
MEASURES = ("visits", "unique-visitors", "page-views", "circulation", "copies", "readers", "viewers", "subscribers",
            "followers", "intended-audience")
RELATIONS = ("independent", "outlet", "petitioner", "employer")
SOURCE_KINDS = ("audit", "analytics", "panel", "ranking", "government", "publisher", "survey")
RELATION_SAYS = {"outlet": "the outlet's own statement about itself", "petitioner": "the petitioner's own statement",
                 "employer": "the employer's statement", "independent": "an independent source"}
NO_FIGURE = ("intended-audience",)            # a statement about whom the outlet is for: no count, no period to cover
ITEM_FLAGS = ("criterion", "source", "title", "date", "author", "language")
CONTEXT_FLAGS = ("source", "measure", "period", "source_kind", "relation")
SALARY_FLAGS = ("occupation", "soc", "unit", "pay", "place", "currency", "statistic")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
LANG_RE = re.compile(r"^[A-Za-z]{2,3}$")
_ONE_RE = re.compile(r"^((?:19|20)\d{2})(?:-(\d{2})(?:-(\d{2}))?)?$")
_YEARS_RE = re.compile(r"^((?:19|20)\d{2})\s*[-–—]\s*((?:19|20)\d{2})$")
_MONTHS = [calendar.month_name[i].lower() for i in range(1, 13)]
_MEASURE_RX = {
    "visits": r"\bvisits?\b", "unique-visitors": r"\bunique\s+(?:visitors?|users?|browsers?)\b",
    "page-views": r"\bpage\s*-?\s*views?\b|\bpageviews?\b|\bpage\s+impressions?\b", "circulation": r"\bcirculation\b",
    "copies": r"\bcop(?:y|ies)\b", "readers": r"\breaders(?:hip)?\b", "viewers": r"\bview(?:ers?|ership)\b",
    "subscribers": r"\bsubscri(?:bers?|ptions?)\b", "followers": r"\bfollowers?\b"}


# ============================================================================================ the flags of facts add
def problems(a):
    """What is wrong with `facts add`'s item / context flags (lines; empty = fine). Only for --side item|context."""
    g = lambda k: getattr(a, k, None)                                          # noqa: E731
    side = g("side")
    out = []
    mine = ITEM_FLAGS if side == "item" else CONTEXT_FLAGS
    for k in SALARY_FLAGS + ("prospective",):
        if g(k):
            out.append("--%s describes a side of a salary comparison (--side own|benchmark), not --side %s"
                       % (k.replace("_", "-"), side))
    for k in set(ITEM_FLAGS + CONTEXT_FLAGS) - set(mine):
        if g(k):
            out.append("--%s belongs to --side %s, not --side %s" % (k.replace("_", "-"),
                                                                   "item" if k in ITEM_FLAGS else "context", side))
    if not (g("source") or "").strip():
        out.append("--side %s needs --source: the outlet (or other source) both sides name - one dossier per source"
                   % side)
    elif len(g("source").strip()) > 80:
        out.append("--source: a short label of the outlet (80 characters at most)")
    if side == "item":
        crits = criteria_of(g("criterion"))
        if not crits:
            out.append("--side item needs --criterion: the criterion id(s) it is evidence for, e.g. published-material "
                       "(a comma list when it serves several)")
        for c in crits:
            if not ID_RE.match(c):
                out.append("--criterion «%s»: a criterion id as `krokai agents --petition <category>` lists it" % c)
        if g("date") and not _ONE_RE.match(g("date").strip()):
            out.append("--date «%s»: the item's date as YYYY-MM-DD (or YYYY-MM, YYYY when the copy prints no more)"
                       % g("date"))
        if g("language") and not LANG_RE.match(g("language").strip()):
            out.append("--language «%s»: a language code, e.g. ru, es, zh" % g("language"))
    else:
        if g("measure") and g("measure") not in MEASURES:
            out.append("--measure «%s»: one of %s" % (g("measure"), ", ".join(MEASURES)))
        if g("period") and span(g("period")) is None:
            out.append("--period «%s»: the span the figure is for - 2016, 2016-09, 2016-09-14, 2015-2017 or "
                       "2016-01..2016-06" % g("period"))
        if g("relation") and g("relation") not in RELATIONS:
            out.append("--relation «%s»: one of %s" % (g("relation"), ", ".join(RELATIONS)))
        if g("source_kind") and g("source_kind") not in SOURCE_KINDS:
            out.append("--source-kind «%s»: for an outlet's figure one of %s" % (g("source_kind"),
                                                                                   ", ".join(SOURCE_KINDS)))
    return out


def criteria_of(s):
    return [c.strip().lower() for c in re.split(r"[,;\s]+", s or "") if c.strip()]


def entry_lines(a):
    """The bank lines `facts add` writes for --side item|context («- Side: item» ...)."""
    g = lambda k: " ".join(str(getattr(a, k, None) or "").split())             # noqa: E731
    out = ["- Side: %s" % a.side]
    if a.side == "item":
        pairs = (("Criterion", ", ".join(criteria_of(g("criterion")))), ("Source", g("source")), ("Title", g("title")),
                 ("Date", g("date")), ("Author", g("author")), ("Language", g("language").lower()))
    else:
        pairs = (("Source", g("source")), ("Measure", g("measure")), ("Period", g("period")),
                 ("Source kind", g("source_kind")), ("Relation", g("relation")))
    return out + ["- %s: %s" % (k, v) for k, v in pairs if v]


def add_lines(a, sl):
    """What `facts add` prints for a slot side: each declared value and whether its slice says it."""
    d = side_of({ln[2:].split(": ", 1)[0].lower(): ln.split(": ", 1)[1] for ln in entry_lines(a)})
    out = []
    if d["side"] == "item":
        out.append("side    : item of %s - in «%s»; `krokai petition status %s` sets it in its slot"
                   % (", ".join(d["criteria"]), d["source"], d["criteria"][0] if d["criteria"] else "<criterion>"))
        keys = ("title", "date", "author", "language")
    else:
        out.append("side    : context of «%s» - its dossier serves every item naming that source" % d["source"])
        keys = ("measure", "period", "source kind", "relation")
    for k in keys:
        v = d.get(k)
        if not v:
            if k in ("title", "date", "author", "measure", "period", "relation"):
                out.append("   %-12s -   🟡 not given - `petition status` names it" % k)
            continue
        s = said(k, v, sl)
        out.append("   %-12s %s%s" % (k, v, "   🟡 the slice does not say it - it rests on your word there"
                                      if s is False else ""))
    return out


# ============================================================================================ reading an entry
def side_of(e):
    """The slot attributes of one fact-bank entry (read_bank's dict), or None when it is no item / context side."""
    s = ((e or {}).get("side") or "").strip().lower()
    if s not in SIDES:
        return None
    d = {k: (e.get(k) or "").strip() for k in ("source", "title", "date", "author", "language", "measure", "period",
                                                "source kind", "relation")}
    d["side"] = s
    d["criteria"] = criteria_of(e.get("criterion"))
    d["key"] = _fold(d["source"])
    return d


def _fold(s):
    return re.sub(r"\s+", " ", normalise(strip_markdown(s or ""))).strip().casefold()


def _one(s):
    """(first day, last day) of «2010», «2010-03» or «2010-03-04»; None when it is none of them."""
    m = _ONE_RE.match((s or "").strip())
    if not m:
        return None
    y, mo, d = int(m.group(1)), m.group(2), m.group(3)
    try:
        if not mo:
            return datetime.date(y, 1, 1), datetime.date(y, 12, 31)
        mo = int(mo)
        if not d:
            return datetime.date(y, mo, 1), datetime.date(y, mo, calendar.monthrange(y, mo)[1])
        day = datetime.date(y, mo, int(d))
        return day, day
    except ValueError:
        return None


def span(s):
    """(first day, last day) of a period - one value, «2015-2017», or «A..B»; None when it reads as none."""
    s = (s or "").strip()
    one = _one(s)
    if one:
        return one
    m = _YEARS_RE.match(s)
    a, b = (m.group(1), m.group(2)) if m else (s.split("..", 1) if ".." in s else (None, None))
    a, b = _one(a), _one(b)
    if not a or not b or a[0] > b[1]:
        return None
    return a[0], b[1]


def _date_rx(s):
    """Regexes for the ways a copy prints the value «2010», «2010-03» or «2010-03-04» (folded text)."""
    m = _ONE_RE.match((s or "").strip())
    if not m:
        return []
    y, mo, d = m.group(1), m.group(2), m.group(3)
    if not mo:
        return [r"(?<!\d)%s(?!\d)" % y]
    name = _MONTHS[int(mo) - 1]
    mon = r"(?:%s|%s\.?%s)" % (name, name[:3], "|sept\\.?" if name == "september" else "")
    if not d:
        return [r"\b%s,?\s+%s(?!\d)" % (mon, y), r"(?<!\d)%s[-/.]%s(?![\d-])" % (y, mo),
                r"(?<![\d/.])0?%s[/.]%s(?!\d)" % (mo.lstrip("0"), y)]
    dd, mm = d.lstrip("0") or "0", mo.lstrip("0") or "0"
    return [r"\b%s\s+0?%s(?:st|nd|rd|th)?,?\s+%s(?!\d)" % (mon, dd, y), r"(?<!\d)0?%s(?:st|nd|rd|th)?\s+(?:of\s+)?%s,?"
            r"\s+%s(?!\d)" % (dd, mon, y), r"(?<!\d)%s-%s-%s(?!\d)" % (y, mo, d),
            r"(?<![\d/])0?%s/0?%s/%s(?!\d)" % (mm, dd, y), r"(?<![\d.])0?%s\.0?%s\.%s(?!\d)" % (dd, mm, y)]


def said(attr, value, sl):
    """True / False - does the slice say this declared value; None when nothing can be held (a language, a kind)."""
    if not value:
        return None
    t = _fold(sl)
    if attr in ("title", "author"):
        return re.search(r"(?<!\w)%s(?!\w)" % re.escape(_fold(value)), t) is not None
    if attr == "date":
        return any(re.search(rx, t) for rx in _date_rx(value))
    if attr == "period":
        s = value.strip()
        m = _YEARS_RE.match(s)
        ends = [m.group(1), m.group(2)] if m else ([p.strip() for p in s.split("..", 1)] if ".." in s else [s])
        return all(any(re.search(rx, t) for rx in _date_rx(p)) for p in ends)
    if attr == "measure":
        rx = _MEASURE_RX.get(value)
        return None if rx is None else re.search(rx, t) is not None
    if attr == "relation":
        return None
    return None


# ============================================================================================ the category data
def slots_of(cat, crit_id):
    """The criterion's slots from the category data ([] when it has none) - each a dict with id, label, side ..."""
    for c in (cat or {}).get("criteria") or ():
        if isinstance(c, dict) and c.get("id") == crit_id:
            return [s for s in c.get("slots") or () if isinstance(s, dict) and s.get("side") in SIDES]
    return []


def data_problems(cat):
    """What is wrong with a category's slot data (lines) - read by `petitions.problems` and a selftest pin."""
    out = []
    for c in (cat or {}).get("criteria") or ():
        if not isinstance(c, dict) or "slots" not in c:
            continue
        sl = c.get("slots")
        if not isinstance(sl, list) or not sl:
            out.append("%s: «slots» is not a list of slots" % c.get("id"))
            continue
        for s in sl:
            miss = [k for k in ("id", "label", "side", "pm", "gatherer", "fact", "decides", "question")
                    if not (s or {}).get(k)] if isinstance(s, dict) else ["(not an object)"]
            if miss:
                out.append("%s: slot %s lacks %s" % (c.get("id"), (s or {}).get("id") if isinstance(s, dict) else "?",
                                                    ", ".join(miss)))
            elif s["side"] not in SIDES:
                out.append("%s: slot %s side «%s» is not item or context" % (c.get("id"), s["id"], s["side"]))
        if [s.get("side") for s in sl if isinstance(s, dict)].count("item") != 1:
            out.append("%s: a criterion's slots hold exactly one item side" % c.get("id"))
    return out


# ============================================================================================ the report
def translation_maps(live):
    """({sha256 of a translation file: the original's sha256}, {the original's sha256: [translation paths]}) from the
    evidence manifest's live files (`evidence.fold`'s first value, K374); two empty dicts for none. The CALLER reads
    the manifest (`criteria.py`): `evidence` imports `facts`, which imports this module - the K194 ratchet's cycle."""
    own, of = {}, {}
    for e in (live or {}).values():
        if e.get("event") == "derive" and e.get("kind") == "translation" and e.get("of"):   # «of»: the original's
            own[e.get("sha256")] = e["of"]                                                    # sha256 (evidence.py)
            of.setdefault(e["of"], []).append(e.get("path"))
    return own, of


def report(cfg, cat, crit_id, bank, live=None):
    """The slot report of one criterion: its slots, the items and sources that hold them, what is named (🟡 lines)
    and the client's questions. `bank` is `facts.read_bank`'s dict (or None); `live` the evidence manifest's live
    files (`evidence.fold`), read by the caller - None reads as «no translation recorded»."""
    slots = slots_of(cat, crit_id)
    rep = {"criterion": crit_id, "slots": slots, "items": [], "sources": [], "named": [], "questions": []}
    if not slots:
        return rep
    item_slot = next(s for s in slots if s["side"] == "item")
    ctx_slots = [s for s in slots if s["side"] == "context"]
    items, ctx = [], []
    for fid in sorted(bank or {}):
        d = side_of(bank[fid])
        if not d:
            continue
        d.update(id=fid, exhibit=bank[fid].get("exhibit") or "?", sha256=bank[fid].get("sha256") or "",
                 slice=bank[fid].get("slice") or "")
        if d["side"] == "item" and crit_id in d["criteria"]:
            items.append(d)
        elif d["side"] == "context":
            ctx.append(d)
    own, of = translation_maps(live)
    for it in items:
        it["unsaid"] = [k for k in ("title", "date", "author") if it.get(k) and said(k, it[k], it["slice"]) is False]
        it["missing"] = [k for k in item_slot.get("needs") or ("title", "date", "author") if not it.get(k)]
        if it["missing"]:
            rep["named"].append("%s (%s): no %s banked - the regulation's own list for this criterion is the title, date and "
                         "author; bank each from the copy, or record why the copy prints none"
                         % (it["id"], it["exhibit"], " / ".join(it["missing"])))
        for k in it["unsaid"]:
            rep["named"].append("%s (%s): the %s «%s» is not in its slice - it rests on your word there"
                         % (it["id"], it["exhibit"], k, it[k]))
        lang = (it.get("language") or "").lower()
        if lang and lang != "en":
            if it["sha256"] in own:
                it["translation"] = "sliced from a recorded translation"
            elif of.get(it["sha256"]):
                it["translation"] = "translation recorded: %s" % ", ".join(of[it["sha256"]])
            else:
                it["translation"] = None
                rep["named"].append("%s (%s): in «%s» - no translation of its file is recorded (krokai evidence derive "
                             "<translation> --from <its file> --kind translation --language %s)"
                             % (it["id"], it["exhibit"], lang, lang))
    keys = sorted({i["key"] for i in items if i["key"]} | {c["key"] for c in ctx if c["key"]})
    for k in keys:
        its = [i for i in items if i["key"] == k]
        cs = [c for c in ctx if c["key"] == k]
        if not its:
            continue                                   # a source no item of THIS criterion names: not its dossier
        label = its[0]["source"]
        src = {"key": k, "label": label, "items": its, "context": cs}
        rep["sources"].append(src)
        figs = [c for c in cs if c.get("measure") not in NO_FIGURE]
        for c in cs:
            c["span"] = span(c.get("period"))
            c["unsaid"] = [x for x in ("measure", "period") if c.get(x) and said(x, c[x], c["slice"]) is False]
            if not c.get("measure"):
                rep["named"].append("%s (%s): the measure is not named - visits, unique visitors, page views, copies, "
                             "readers, viewers ... (--measure)" % (c["id"], label))
            if c.get("measure") not in NO_FIGURE and not c.get("period"):
                rep["named"].append("%s (%s): the period the figure is for is not stated (--period)" % (c["id"], label))
            rel = c.get("relation")
            if not rel:
                rep["named"].append("%s (%s): who stated the figure is not named (--relation %s)"
                             % (c["id"], label, "|".join(RELATIONS)))
            elif rel != "independent":
                rep["named"].append("%s (%s): %s - not an independent measure" % (c["id"], label, RELATION_SAYS[rel]))
            for x in c["unsaid"]:
                rep["named"].append("%s (%s): the %s «%s» is not in its slice - it rests on your word there"
                             % (c["id"], label, x, c[x]))
        if not cs:
            rep["named"].append("%s: no fact about the outlet is banked for its %d item(s) - the context side is empty"
                         % (label, len(its)))
            for s in ctx_slots:
                rep["questions"].append(_question(s, label, its))
            continue
        measures = sorted({c["measure"] for c in figs if c.get("measure")})
        if len(measures) > 1:
            rep["named"].append("%s: its figures count %s - different measures, never one count" % (label, ", ".join(
                "%s (%s)" % (m, ", ".join(c["id"] for c in figs if c.get("measure") == m)) for m in measures)))
        dated = [c for c in figs if c.get("span")]
        for it in its:
            d = _one(it.get("date"))
            if not d or not dated:
                continue
            if not any(c["span"][0] <= d[0] and d[1] <= c["span"][1] for c in dated):
                rep["named"].append("%s: no figure's period covers %s (%s) - the figures are for %s" % (
                    label, it["date"], it["id"], ", ".join("%s (%s)" % (c["period"], c["id"]) for c in dated)))
    orphans = sorted({c["source"] for c in ctx if c["key"] and c["key"] not in {i["key"] for i in items}})
    rep["orphans"] = orphans
    if not items:
        rep["named"].append("no item is banked for it - the item side is empty (krokai facts add --side item --criterion %s)"
                     % crit_id)
        rep["questions"].insert(0, item_slot["question"])
    return rep


def _question(slot, label, its):
    q = slot["question"]
    dates = ", ".join(i.get("date") or "undated" for i in its)
    return q.replace("{source}", label).replace("{dates}", dates)


def section_lines(rep):
    """The console lines of `petition status <criterion>` for a criterion with slots."""
    if not rep.get("slots"):
        return []
    out = ["", "   evidence slots (krokai's category data: addresses only - the law's words come from your bank)"]
    for s in rep["slots"]:
        out.append("   ▸ %s (%s side%s) - %s · %s · who gathers it: %s" % (
            s["id"], s["side"], ", one dossier per source" if s["side"] == "context" else "", s["label"], s["pm"],
            s["gatherer"]))
        if s["side"] == "item":
            for src in rep["sources"]:
                for i in src["items"]:
                    out.append("       %s %s «%s» · %s · %s · in %s%s" % (
                        i["id"], i["exhibit"], i.get("title") or "title not banked", i.get("date") or "date not banked",
                        ("by " + i["author"]) if i.get("author") else "author not banked", src["label"],
                        (" · " + i["translation"]) if i.get("translation") else ""))
            if not rep["sources"]:
                out.append("       empty")
        else:
            for src in rep["sources"]:
                out.append("       %s - %d item(s): %s" % (src["label"], len(src["items"]), ", ".join(
                    "%s %s" % (i["id"], i.get("date") or "undated") for i in src["items"])))
                for c in src["context"]:
                    out.append("         %s %s · %s · %s · %s · %s" % (
                        c["id"], c["exhibit"], c.get("measure") or "measure not named",
                        c.get("period") or ("-" if c.get("measure") in NO_FIGURE else "period not stated"),
                        c.get("source kind") or "kind not named",
                        RELATION_SAYS.get(c.get("relation"), "who stated it not named")))
                if not src["context"]:
                    out.append("         empty")
            if not rep["sources"]:
                out.append("       empty - no banked item names an outlet yet")
            for o in rep.get("orphans") or ():
                out.append("       %s - outlet facts banked, but no item of this criterion names it (a misspelt "
                           "--source?)" % o)
        out.append("     decides: %s" % "; ".join("%s - %s" % (w, who) for w, who in s["decides"]))
    if rep["named"]:
        out.append("   named - to read before filing (krokai lists; it never weighs the evidence):")
        out += ["     🟡 %s" % n for n in rep["named"]]
    if rep["questions"]:
        out.append("   questions for the client (krokai's words; an answer is a lead - bank the copy it points to):")
        out += ["     ? %s" % q for q in rep["questions"]]
    return out


def miss_items(rep, cap=6):
    """The overview's «before filing» lines for an argued criterion with slots - 🟡 only, never a gate."""
    i = rep["criterion"]
    lines = [("🟡", "%s: %s" % (i, n)) for n in rep["named"]]
    if len(lines) > cap:
        lines = lines[:cap] + [("🟡", "%s: %d more - krokai petition status %s" % (i, len(lines) - cap, i))]
    return lines


def banked_for(bank, crit_id):
    """The fact ids whose «Criterion» names `crit_id` (one fact may serve several criteria)."""
    return sorted(f for f, e in (bank or {}).items() if crit_id in criteria_of((e or {}).get("criterion")))


def protocol_lines(cat, crit_id):
    """`agents --petition <category> --criterion <id>`: the criterion's slots, the commands that bank each side,
    who decides what - never the law's words, never whether the criterion is satisfied."""
    slots = slots_of(cat, crit_id)
    if not slots:
        return []
    out = ["", "Evidence slots for %s (krokai's category data, K376 - what the criterion needs; the law's words come "
           "from your bank):" % crit_id]
    for s in slots:
        out.append("- %s (%s side): %s · who gathers it: %s · %s" % (s["id"], s["side"], s["fact"], s["gatherer"],
                                                                s["pm"]))
        if s["side"] == "item":
            out.append('  bank each: krokai facts add --exhibit <id> --from "<its first words>" --to "<its last words>" '
                       '--side item --criterion %s --source "<outlet>" --title "<as printed>" --date YYYY-MM-DD '
                       '--author "<as printed>" [--language <code>] --apply' % crit_id)
        else:
            out.append('  bank each figure: krokai facts add --exhibit <id> --from "<...>" --to "<...>" --side context '
                       '--source "<outlet>" --measure <%s> --period <2016|2016-09|2015-2017> --source-kind <%s> '
                       '--relation <%s> --apply' % ("|".join(MEASURES), "|".join(SOURCE_KINDS), "|".join(RELATIONS)))
        out.append("  decides: %s" % "; ".join("%s - %s" % (w, who) for w, who in s["decides"]))
        out.append("  ask the client: %s" % s["question"].replace("{source}", "<outlet>").replace(
            "{dates}", "<its items' dates>"))
    out.append("- `krokai petition status %s` lists what holds each slot, what is empty and what is named; whether "
               "the evidence carries the criterion is the attorney's decision." % crit_id)
    return out
