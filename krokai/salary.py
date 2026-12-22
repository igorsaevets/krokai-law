# -*- coding: utf-8 -*-
"""SALARY COMPARISONS (K271b): a draft sentence that cites a banked OWN pay and a banked BENCHMARK, side by side.

THE PROBLEM (K271)
------------------
An AI chat's research for EB-1A's high-salary criterion compared a machine-learning engineer with a software-engineer
category, total compensation with base salaries, and figures of different years. Every number was true and quoted
right, so `check` and `quote` stayed green: krokai had no notion of a comparison. K271 part 1 read 20 random AAO
decisions whose row names the criterion: 12 discuss a comparison, and the AAO names another occupation, an average
instead of the top, another measure, another place and another year. The Policy Manual (6 USCIS-PM F.2) lists its own
considerations: the occupation's description, the survey's validity, location and currency, the rate measured.

A sentence reader was measured and REJECTED (46 candidate sentences on two real letters for 2 real comparisons, and the
benchmark's year and occupation live in the exhibits, not in the sentence). So the sides are DECLARED: `krokai facts
add --side own|benchmark` banks each side as a fact sliced from its exhibit, with what the drafter read there - the
occupation (a SOC code first), the measure (unit, pay parts), the period, the place and currency, and for a benchmark
its statistic and source kind. Each declared value is held to the slice: a value the slice does not say is named, so a
comparison cannot rest silently on the drafter's word.

WHAT IT SAYS - AND NEVER SAYS
-----------------------------
A sentence citing both sides prints them side by side, names each attribute that differs or is not stated, and beside
it the words for that kind FROM THE USER'S BANK (sliced from their copy), or a ready `bank add` dry run. It never says
whether the figures may be compared, never touches the exit code or a citation verdict, and never prints the law's
words from krokai's own data: `_PM` holds only the search anchors `bank add` slices with. Titles are never judged by
their words - the SOC code settles the occupation. A prospective salary is never named for being prospective (the
Policy Manual: a credible contract or job offer may establish that the person has been able to command it; O-1 says
«will command»).
"""
from __future__ import annotations

import collections
import re

from .factbank import ROLES, role_slices
from .normalize import normalise, strip_markdown

SIDES = ("own", "benchmark")
UNITS = ("hour", "day", "week", "month", "year", "project")
PAY = ("base", "bonus", "commission", "stock", "benefits", "total", "profit", "rent", "royalty")
SOURCE_KINDS = ("government", "survey", "user-reported", "employer", "contract", "pay-record")
STAT_RE = re.compile(r"^(?:mean|median|range|top|single|percentile-\d{1,2})$")
SOC_RE = re.compile(r"^\d{2}-\d{4}(?:\.\d{2})?$")
PERIOD_RE = re.compile(r"^((?:19|20)\d{2})(?:\s*[-–]\s*((?:19|20)\d{2}))?$")
CUR_RE = re.compile(r"^[A-Za-z]{3}$")
ATTRS = ("occupation", "soc", "unit", "pay", "period", "prospective", "place", "currency", "statistic", "source kind",
         "bound")
CLAIM = "salary comparison - %s"
SAME, DIFFER, UNSTATED, NAMED, SHOWN = "same", "differ", "not stated", "named", "shown"
# K382c (C1, measured on 93f9648): own 2022-2025 against a benchmark for 2025 read «same» - one shared year was
# enough. Equal year sets read «same», a partial overlap reads «overlap» (named), disjoint ones «differ».
OVERLAP = "overlap"
FLAGGED = (DIFFER, UNSTATED, NAMED, OVERLAP)
ROWS = ("occupation", "unit", "pay", "period", "place", "currency", "statistic", "source", "bound")
LABEL = {"occupation": "occupation", "unit": "measure: unit", "pay": "measure: pay", "period": "period",
         "place": "place", "currency": "currency", "statistic": "statistic", "source": "source kind",
         "bound": "bound"}
# K382c (design K382b D5): the AAO's complaint - a lower bound presented as the figure - had no place in krokai. A
# figure the publisher prints as «equal to or greater than» is declared `--bound at-least` (absent = exact); it is
# held to the publisher's WORDS in the note or the row, never to a mark such as «#» alone or a dollar amount.
BOUNDS = ("at-least",)
# Where a publisher prints each attribute (K382b D3): an attribute is held to the row AND to its roles' slices the fact
# has - never to another role's slice (a footnote's «hourly mean wage» must not hold a 90th percentile's statistic, a
# title's «mean and percentiles» no statistic at all). The occupation and its code stand in the row only.
ROLE_OF = {"statistic": ("header",), "unit": ("header",), "currency": ("header", "title", "note"),
           "period": ("title",), "place": ("title",), "pay": ("note",), "bound": ("note",)}
PM = "6 USCIS-PM F.2"
# The opening / closing words of the Policy Manual's own sentence on a kind (6 USCIS-PM F.2, «Current as of December
# 09, 2026»; each pair sliced VERIFIED by `bank add` from that copy, K271b). SEARCH words only: `bank add` slices the
# sentence from the user's copy and refuses when the page changed; krokai never prints them as the law.
_PM = {
    "occupation": ("Broad descriptions that include multiple occupations",
                   "an accurate comparison to others in the field"),
    "unit": ("Officers consider whether the comparison data measures", "an hourly rate or an annual salary"),
    "currency": ("Officers evaluate persons working outside of the United States",
                 "would be considered high in the United States"),
    "source": ("Some websites provide user-reported salary data", "otherwise not credible or reliable"),
}
# What counts as «the slice says it» for a closed value (casefolded, normalised slice text). English only: the
# exhibits filed with USCIS are English or carry a certified English translation (8 C.F.R. § 103.2(b)(3)).
_SAYS = {
    ("unit", "hour"): r"\bhourly\b|\bper hour\b|\ban hour\b|/\s?(?:hr|hour)\b",
    ("unit", "day"): r"\bdaily\b|\bper day\b|\ba day\b|/\s?day\b",
    ("unit", "week"): r"\bweekly\b|\bper week\b|\ba week\b|/\s?(?:wk|week)\b",
    ("unit", "month"): r"\bmonthly\b|\bper month\b|\ba month\b|/\s?(?:mo|month)\b",
    ("unit", "year"): r"\bannual(?:ly)?\b|\bper (?:year|annum)\b|\ba year\b|\byearly\b|/\s?(?:yr|year)\b",
    ("unit", "project"): r"\bprojects?\b",
    # K382c (C2): «wage(s)» no longer holds base - «Annual mean wage $132,270» held it while the publisher's own
    # definition counts commissions and production bonuses in the wage; the definition (the note) says what is in it
    ("pay", "base"): r"\bbase\b|\bsalar(?:y|ies)\b",
    ("pay", "bonus"): r"\bbonus(?:es)?\b",
    ("pay", "commission"): r"\bcommissions?\b",
    ("pay", "stock"): r"\bstock\b|\brsus?\b|\bequity\b|\boptions?\b",
    ("pay", "benefits"): r"\bbenefits?\b",
    ("pay", "total"): r"\btotal\b",
    ("pay", "profit"): r"\bprofits?\b|\bdividends?\b|\bdistributions?\b",
    ("pay", "rent"): r"\brent(?:s|al)?\b",
    ("pay", "royalty"): r"\broyalt(?:y|ies)\b",
    ("statistic", "mean"): r"\bmean\b|\baverage\b",
    ("statistic", "median"): r"\bmedian\b",
    ("statistic", "range"): r"\brange\b",
    ("statistic", "top"): r"\btop\b|\bhighest\b",
}
_CUR = {"USD": r"\$|\busd\b|\bdollars?\b", "EUR": r"€|\beur\b|\beuros?\b", "GBP": r"£|\bgbp\b|\bpounds? sterling\b",
        "CAD": r"\bcad\b|c\$|\bcanadian dollars?\b", "AUD": r"\baud\b|a\$|\baustralian dollars?\b",
        "INR": r"₹|\binr\b|\brupees?\b", "RUB": r"₽|\brub\b|\b(?:ruble|rouble)s?\b",
        "CNY": r"\bcny\b|\brmb\b|\byuan\b",
        "JPY": r"\bjpy\b|\byen\b"}
# K382c (C3, measured on 93f9648): bonus and benefits were held on the publisher's definition whose clause EXCLUDES
# them («Excluded are ... nonproduction bonuses, employer cost for supplementary benefits»). A pay part named only
# inside an exclusion clause is not held; named outside one, it is (the same definition holds bonus by «production
# bonuses ... are included»). A clause ends at «.» or «;» before a space; a cue before the list excludes to the clause
# end, a cue after it («... are excluded») from the clause start, a bare cue the whole clause - in doubt, not held.
_EXCL_PRE = re.compile(r"\bexcluding\b|\bexclusive of\b|\bexcept(?: for)?\b|\bexcluded (?:are|is|were|was)\b|"
                       r"\bnot including\b")
_EXCL_POST = re.compile(r"\b(?:is|are|was|were|be|been|being) (?:not included|excluded)\b")
_EXCL_BARE = re.compile(r"\bexcluded\b|\bnot included\b|\bexclusions?\b")
_CLAUSE_END = re.compile(r"[.;](?=\s|$)")
# K382c (D5): the publisher's words for an open-ended top interval; «not less than» is how a certified translation
# renders «не менее». Presence only - krokai never compares the two figures.
_BOUND = {"at-least": re.compile(r"\bequal to or (?:greater|more) than\b|\bgreater than or equal to\b|"
                                 r"\bor (?:more|greater|higher|above)\b|\band (?:over|above)\b|\bat least\b|"
                                 r"\bnot less than\b|\bno less than\b|≥|>=")}


# K382c: a SOC code as a table's text prints it - an odd major group 11-55, a dash, four digits («15-1252»)
SOC_IN_TEXT = re.compile(r"(?<![\d-])(?:1[13579]|[2-5][13579])-\d{4}(?![\d-])")


def header_columns(t):
    """What a header slice names more than one of («3 statistics (mean, percentile-10, percentile-90)»), or «» - a
    header slice across columns would hold a statistic the figure is not (K382c)."""
    t = _fold(t)
    if not t:
        return ""
    stats = {"percentile-%d" % int(m.group(1)) for m in re.finditer(
        r"(?<![\d.,$])(\d{1,2})(?:st|nd|rd|th)?[\s-]*percentile\b", t)}
    stats |= {k for k in ("mean", "median") if re.search(_SAYS[("statistic", k)], t)}
    units = {u for u in UNITS if u != "project" and re.search(_SAYS[("unit", u)], t)}
    bits = ["%d %s (%s)" % (len(v), n, ", ".join(sorted(v))) for n, v in (("statistics", stats), ("units", units))
            if len(v) > 1]
    return " and ".join(bits)


def _excluded(t):
    """[(start, end)] of the folded text `t` that an exclusion clause covers."""
    out, lo = [], 0
    for end in [m.end() for m in _CLAUSE_END.finditer(t)] + [len(t)]:
        c, cues = t[lo:end], []
        for m in _EXCL_PRE.finditer(c):
            out.append((lo + m.start(), end))
            cues.append((m.start(), m.end()))
        for m in _EXCL_POST.finditer(c):
            out.append((lo, lo + m.end()))
            cues.append((m.start(), m.end()))
        for m in _EXCL_BARE.finditer(c):
            if not any(a <= m.start() < b for a, b in cues):
                out.append((lo, end))
        lo = end
    return out


def _fold(s):
    return re.sub(r"\s+", " ", normalise(strip_markdown(s or ""))).strip().casefold()


def years(period):
    m = PERIOD_RE.match((period or "").strip())
    if not m:
        return set()
    a = int(m.group(1))
    b = int(m.group(2) or a)
    return set(range(min(a, b), max(a, b) + 1))


def problems(a):
    """What is wrong with `facts add`'s comparison flags (a list of lines; empty = fine)."""
    out = []
    given = [k for k in ("occupation", "soc", "unit", "pay", "period", "place", "currency", "statistic", "source_kind")
             if getattr(a, k, None)] + (["prospective"] if getattr(a, "prospective", False) else [])
    given += role_flags(a)
    if given and not getattr(a, "side", None):
        out.append("--%s describes a side of a salary comparison: give --side own or --side benchmark"
                   % given[0].replace("_", "-"))
    for r in ROLES:
        f, t = getattr(a, "%s_from" % r, None), getattr(a, "%s_to" % r, None)
        if bool(f) != bool(t) or (getattr(a, "%s_to_nth" % r, None) and not f):
            out.append("--%s-from and --%s-to go together: the opening and the closing words of the %s, in the same "
                       "file as the row" % (r, r, r))
    if getattr(a, "soc", None) and not SOC_RE.match(a.soc.strip()):
        out.append("--soc «%s»: a SOC code is NN-NNNN (15-1252), optionally with O*NET's .NN" % a.soc)
    for p in _parts(getattr(a, "pay", None)):
        if p not in PAY:
            out.append("--pay «%s»: the parts are %s" % (p, ", ".join(PAY)))
    if getattr(a, "period", None) and not PERIOD_RE.match(a.period.strip()):
        out.append("--period «%s»: a year (2024) or a span (2022-2024)" % a.period)
    if getattr(a, "source_kind", None) and a.source_kind not in SOURCE_KINDS:   # K376: the flag serves slots too
        out.append("--source-kind «%s»: for a salary side one of %s" % (a.source_kind, ", ".join(SOURCE_KINDS)))
    if getattr(a, "currency", None) and not CUR_RE.match(a.currency.strip()):
        out.append("--currency «%s»: a three-letter ISO code (USD, EUR, INR)" % a.currency)
    if getattr(a, "statistic", None) and not STAT_RE.match(a.statistic.strip().lower()):
        out.append("--statistic «%s»: mean, median, percentile-N (percentile-90), range, top or single" % a.statistic)
    if getattr(a, "side", None) == "own" and (getattr(a, "statistic", None) or getattr(a, "source_kind", None) in
                                              ("government", "survey", "user-reported")):
        out.append("--statistic and a survey's --source-kind describe a benchmark, not the petitioner's own pay")
    return out


def role_flags(a):
    """The K382c flags a salary side alone takes - the role anchors and --bound - as given (`facts add`'s args)."""
    out = ["%s_%s" % (r, x) for r in ROLES for x in ("from", "to", "to_nth") if getattr(a, "%s_%s" % (r, x), None)]
    return out + (["bound"] if getattr(a, "bound", None) else [])


def _parts(s):
    return [p.strip().lower() for p in re.split(r"[,+;/ ]+", s or "") if p.strip()]


def entry_lines(a):
    """The bank lines `facts add` writes for the comparison flags («- Side: own» ...), in ATTRS order."""
    if not getattr(a, "side", None):
        return []
    g = lambda k: getattr(a, k, None)                                          # noqa: E731
    out = ["- Side: %s" % a.side]
    vals = {"occupation": g("occupation"), "soc": g("soc"), "unit": g("unit"),
            "pay": ", ".join(_parts(g("pay"))) if g("pay") else None, "period": g("period"),
            "prospective": "yes" if g("prospective") else None, "place": g("place"),
            "currency": g("currency").strip().upper() if g("currency") else None,
            "statistic": g("statistic").strip().lower() if g("statistic") else None, "source kind": g("source_kind"),
            "bound": g("bound")}
    for k in ATTRS:
        if vals.get(k):
            out.append("- %s: %s" % ("SOC" if k == "soc" else k[:1].upper() + k[1:], " ".join(str(vals[k]).split())))
    return out


def side_of(e):
    """The comparison attributes of one fact-bank entry (read_bank's dict), or None when it declares no side."""
    s = (e or {}).get("side", "").strip().lower()
    if s not in SIDES:
        return None
    d = {k: (e.get(k) or "").strip() for k in ATTRS}
    d["side"] = s
    d["pay"] = ", ".join(sorted(set(_parts(d["pay"])), key=lambda p: PAY.index(p) if p in PAY else 99))
    d["currency"] = d["currency"].upper()
    d["statistic"] = d["statistic"].lower()
    return d


def said(attr, value, sl):
    """True / False - does the slice say this declared value; None when nothing is held (a source kind, «single»)."""
    if not value:
        return None
    t = _fold(sl)
    if attr in ("occupation", "place"):
        return re.search(r"(?<!\w)%s(?!\w)" % re.escape(_fold(value)), t) is not None
    if attr == "soc":
        return re.search(r"(?<![\d-])%s(?![\d])" % re.escape(value.split(".")[0]), t) is not None
    if attr == "period":
        ys = sorted(years(value))
        return bool(ys) and all(re.search(r"(?<!\d)%d(?!\d)" % y, t) for y in (ys[0], ys[-1]))
    if attr == "currency":
        return re.search(_CUR.get(value.upper(), r"\b%s\b" % re.escape(value.lower())), t) is not None
    if attr == "pay":
        ex = _excluded(t)
        return all(any(not any(a <= m.start() < b for a, b in ex) for m in re.finditer(_SAYS[("pay", p)], t))
                   for p in _parts(value) if ("pay", p) in _SAYS)
    if attr == "bound":
        rx = _BOUND.get(value)
        return None if rx is None else rx.search(t) is not None
    if attr == "statistic":
        if value.startswith("percentile-"):
            # K382c (C4, measured on 93f9648): «percentile» anywhere + the digits anywhere held percentile-90 on
            # «Hourly 10th percentile wage $90.15». The phrase in one place: «90th percentile», «percentile 90», «P90».
            n = value.split("-", 1)[1]
            return re.search(r"(?<![\d.,$])%s(?:st|nd|rd|th)?[\s-]*percentile\b|\bpercentile[\s:-]*%s(?!\d|[.,]\d)|"
                             r"\bp%s\b" % (n, n, n), t) is not None
        rx = _SAYS.get(("statistic", value))
        return None if rx is None else re.search(rx, t) is not None
    if attr == "unit":
        rx = _SAYS.get(("unit", value))
        return None if rx is None else re.search(rx, t) is not None
    return None


def held_in(attr, e):
    """The texts an attribute is held to: the row (the entry's `>` slice) and its roles' slices the entry has."""
    rs = role_slices(e)
    return [(e or {}).get("slice") or ""] + [rs[r] for r in ROLE_OF.get(attr, ()) if r in rs]


def unsaid(e, d):
    """[(attribute, value)] the side declares and none of its slices for that attribute says (`held_in`)."""
    out = []
    for k in ("occupation", "soc", "unit", "pay", "period", "place", "currency", "statistic", "bound"):
        if not d.get(k):
            continue
        texts = held_in(k, e)
        if k == "pay":                                  # each part where the publisher names it - the row or the note
            got = all(any(said(k, p, s) for s in texts) for p in _parts(d[k]) if ("pay", p) in _SAYS)
        else:
            got = [said(k, d[k], s) for s in texts]
            got = None if None in got else any(got)
        if got is False:
            out.append((k, d[k]))
    return out


def _occupation(o, b):
    if o["soc"] and b["soc"]:
        return SAME if o["soc"].split(".")[0] == b["soc"].split(".")[0] else DIFFER
    if not (o["occupation"] or o["soc"]) or not (b["occupation"] or b["soc"]):
        return UNSTATED
    if o["occupation"] and b["occupation"] and _fold(o["occupation"]) == _fold(b["occupation"]):
        return SAME
    return UNSTATED                       # titles differ and a SOC code is missing: never judged by the words


def _pair(x, y, eq=None):
    if not x or not y:
        return UNSTATED
    return SAME if (eq or (lambda p, q: _fold(p) == _fold(q)))(x, y) else DIFFER


def rows(o, b):
    """[(row, own value, benchmark value, state, why)] - one per attribute, in ROWS order."""
    # the SOC code first: it settles the occupation, and a narrow console column cut it off behind a long title (K271c)
    occ = lambda d: " · ".join(x for x in ("SOC %s" % d["soc"] if d["soc"] else "", d["occupation"]) if x) or "-"
    per = lambda d: (d["period"] + (" (prospective)" if d["prospective"] else "")) if d["period"] else "-"
    out = []
    st = _occupation(o, b)
    why = ""
    if st == UNSTATED and o["occupation"] and b["occupation"] and not (o["soc"] and b["soc"]):
        why = "the titles differ and the SOC code is not declared on both sides - krokai never judges titles by words"
    elif st == UNSTATED:
        why = "an occupation is not declared on %s" % ("both sides" if not (o["occupation"] or o["soc"]) and not (
            b["occupation"] or b["soc"]) else "one side")
    out.append(("occupation", occ(o), occ(b), st, why))
    for k in ("unit", "pay"):
        st = _pair(o[k], b[k], (lambda p, q: set(_parts(p)) == set(_parts(q))) if k == "pay" else None)
        out.append((k, o[k] or "-", b[k] or "-", st, ""))
    yo, yb = years(o["period"]), years(b["period"])
    st = UNSTATED if not (yo and yb) else SAME if yo == yb else OVERLAP if yo & yb else DIFFER
    out.append(("period", per(o), per(b), st, "the years overlap, they are not the same (both: %s)"
                % ", ".join(str(y) for y in sorted(yo & yb)) if st == OVERLAP else ""))
    out.append(("place", o["place"] or "-", b["place"] or "-", _pair(o["place"], b["place"]), ""))
    out.append(("currency", o["currency"] or "-", b["currency"] or "-", _pair(o["currency"], b["currency"]), ""))
    s = b["statistic"]
    out.append(("statistic", "-", s or "-", UNSTATED if not s else (NAMED if s in ("mean", "median") else SHOWN),
                "an average or a median of the field" if s in ("mean", "median") else ""))
    k = b["source kind"]
    out.append(("source", o["source kind"] or "-", k or "-", UNSTATED if not k else (NAMED if k == "user-reported"
                                                                                       else SHOWN),
                "user-reported figures" if k == "user-reported" else ""))
    if o.get("bound") or b.get("bound"):            # K382c: only a declared bound - an exact pair reads as before
        out.append(("bound", bounded(o) or "-", bounded(b) or "-", NAMED,
                    "a figure declared as a lower bound (--bound at-least): «at least» that amount, never the amount"))
    return out


def bounded(d):
    """«≥ (at least)» for a side declared `--bound at-least`, «» for an exact one."""
    return "≥ (at least)" if (d or {}).get("bound") == "at-least" else ""


def _foreign(o, b):
    return any(c and c != "USD" for c in (o["currency"], b["currency"])) or (
        o["currency"] and b["currency"] and o["currency"] != b["currency"])


def _words_kind(row, o, b):
    if row == "place":
        return "currency" if _foreign(o, b) else "place"
    return row


def words(kind, qbank):
    """(bank entries for a kind, the ready `bank add` line or the AAO pointer)."""
    want = (CLAIM % kind).casefold()
    anchor = _fold(_PM[kind][0]) if kind in _PM else None
    hits = [e for e in qbank or () if want in (e.get("claim") or "").casefold()
            or (anchor and anchor in _fold(e.get("quote") or ""))]
    if hits:
        return hits, ""
    if kind in _PM:
        f, t = _PM[kind]
        return [], ('krokai bank add --side pro --address "%s" --claim "%s" --from "%s" --to "%s" --not-proves "<what '
                    'it does NOT prove - your words>"   (a dry run: it slices the sentence from your copy of %s)'
                    % (PM, CLAIM % kind, f, t, PM))
    return [], ("the Policy Manual lists no %s consideration; the AAO's words on it: `krokai aao find eb1a "
                "high-salary` (or eb2-niw salary) lists decisions that discuss the criterion - read one, then bank its "
                "sentence with --claim \"%s\" (an AAO non-precedent decision binds only its parties)"
                % ({"pay": "pay-parts", "level": "statistic"}.get(kind, kind), CLAIM % kind))


def quote_bank(path):
    """The quotation bank's entries (`coverage.parse_bank_entries`), [] when there is no bank file."""
    import io
    from .coverage import parse_bank_entries
    try:
        with io.open(path, encoding="utf-8") as fh:
            return parse_bank_entries(fh.read())
    except OSError:
        return []


def compare(fres, bank, qbank):
    """{"comparisons": [...], "sided": n} - every sentence of the fact references (`facts.check_docs`) that cites a
    banked own side and a banked benchmark side (one marker [F-1, F-2] or two). `bank` = `facts.read_bank`'s dict,
    `qbank` = `quote_bank`'s list - passed in, so this module imports neither (K194: no new import cycle). Never a
    verdict: nothing here reaches the exit code."""
    refs = (fres or {}).get("refs") or []
    sides = {i: side_of(e) for i, e in (bank or {}).items()}
    if not refs:
        return {"comparisons": [], "sided": sum(1 for v in sides.values() if v)}
    groups = collections.OrderedDict()
    for r in refs:
        g = groups.setdefault((r["tier"], r["file"], r["sentence"]), {"line": r["line"], "ids": [], "part": {}})
        g["ids"] += [i for i in r["ids"] if i not in g["ids"]]
        for i in r["ids"]:                  # K271c: the part of the sentence each marker closes (the whole if one)
            g["part"].setdefault(i, r.get("segment") or r["sentence"])
    out = []
    for (tier, rel, sent), g in groups.items():
        own = [i for i in g["ids"] if sides.get(i) and sides[i]["side"] == "own"]
        ben = [i for i in g["ids"] if sides.get(i) and sides[i]["side"] == "benchmark"]
        for oi in own:
            for bi in ben:
                o, b = sides[oi], sides[bi]
                rs = rows(o, b)
                kinds = []
                for row, _ov, _bv, st, _w in rs:
                    if st in FLAGGED:
                        k = _words_kind(row, o, b)
                        if k not in kinds:
                            kinds.append(k)
                wd = {}
                for k in kinds:
                    hits, how = words("level" if k == "statistic" else k, qbank)
                    wd[k] = {"bank": [{"id": e["id"], "side": e.get("side"), "address": e.get("address"),
                                       "quote": e.get("quote")} for e in hits], "how": how}
                c = {"tier": tier, "file": rel, "line": g["line"], "sentence": sent, "own": oi,
                     "benchmark": bi, "rows": [{"row": r_, "own": ov, "benchmark": bv, "state": st, "why": w}
                                               for r_, ov, bv, st, w in rs],
                     "unsaid": [{"id": i, "attribute": k, "value": v} for i, d in ((oi, o), (bi, b))
                                for k, v in unsaid(bank[i], d)],
                     "words": wd, "markers": len(re.findall(r"\[\s*F-\d", sent))}
                if o.get("bound") or b.get("bound"):
                    # K382c (D5): a bounded side's part of the sentence must say the bound too - the AAO's complaint
                    c["bound"] = {"own": o.get("bound") or None, "benchmark": b.get("bound") or None,
                                  "unsaid": [i for i, d in ((oi, o), (bi, b)) if d.get("bound")
                                             and said("bound", d["bound"], g["part"].get(i) or sent) is False]}
                out.append(c)
    return {"comparisons": out, "sided": sum(1 for v in sides.values() if v)}


def _side_id(c, side):
    """A side's fact id, «≥ » before it when that side is declared a lower bound (K382c D5: «≥» in every view)."""
    return ("≥ " if (c.get("bound") or {}).get(side) else "") + c[side]


def _named(c):
    by = collections.OrderedDict()
    for r in c["rows"]:
        if r["state"] in FLAGGED:
            by.setdefault(r["state"], []).append(r["row"])
    return by


def console_lines(sres, cap=10):
    cs = (sres or {}).get("comparisons") or []
    if not cs:
        return []
    named = collections.Counter(r["row"] for c in cs for r in c["rows"] if r["state"] in FLAGGED)
    un = sum(len(c["unsaid"]) for c in cs)
    bu = sum(len((c.get("bound") or {}).get("unsaid") or ()) for c in cs)
    out = ["%s SALARY COMPARISONS: %d sentence(s) cite a banked own pay and a banked benchmark - named: %s%s%s "
           "(REPORT.md «Salary comparisons»; never a verdict, never in the exit code)"
           % ("🟡" if named or un else "⚪", len(cs), " · ".join("%s %d" % (LABEL[k], n) for k, n in
                                                              sorted(named.items(), key=lambda x: ROWS.index(x[0])))
              or "nothing", "; %d declared value(s) their slice does not say" % un if un else "",
              "; %d lower bound(s) the sentence states as the figure" % bu if bu else "")]
    for c in cs[:cap]:
        bits = ["%s: %s" % (st, ", ".join(LABEL[x] for x in rs)) for st, rs in _named(c).items()]
        bits += ["%s %s «%s» not in its slice" % (u["id"], u["attribute"], u["value"]) for u in c["unsaid"]]
        bits += ["%s ≥: its part of the sentence states the figure, not «at least»" % i
                 for i in (c.get("bound") or {}).get("unsaid") or ()]
        out.append("   %s:%d  %s own | %s benchmark - %s" % (c["file"], c["line"], _side_id(c, "own"),
                                                          _side_id(c, "benchmark"), "; ".join(bits) or "nothing named"))
    if len(cs) > cap:
        out.append("   … and %d more (REPORT.md)" % (len(cs) - cap))
    one = sum(1 for c in cs if c["markers"] < 2)
    if one:
        out.append("   🟡 %d comparison(s) cite both sides in ONE marker: %s" % (one, ONE_MARKER))
    return out


# K271c: one marker [F-1, F-2] holds the sentence to the UNION of the two slices, so a swapped pair (the benchmark's
# figure written as the own pay) reads green; two markers, each right after its figure, hold each part to its own
# slice (`facts._segments`) and read the swap red.
ONE_MARKER = ("it holds both figures to both slices, so a swapped pair reads green - cite each side right after its "
              "figure: «$X [F-own] ... $Y [F-benchmark]»")


def _cell(s):
    return (s or "-").replace("|", "/")


def detail_lines(c, md=False):
    """The side-by-side view of one comparison: the table, the unsaid values, the words per kind."""
    out = []
    if md:
        out += ["| | %s own | %s benchmark | |" % (_side_id(c, "own"), _side_id(c, "benchmark")), "|---|---|---|---|"]
        for r in c["rows"]:
            note = "" if r["state"] in (SAME, SHOWN) else "**%s**%s" % (r["state"], (" - " + r["why"]) if r["why"]
                                                                           else "")
            out.append("| %s | %s | %s | %s |" % (LABEL[r["row"]], _cell(r["own"]), _cell(r["benchmark"]), note))
        out.append("")
    else:
        for r in c["rows"]:
            mark = "" if r["state"] in (SAME, SHOWN) else "  <- %s%s" % (r["state"], (" (" + r["why"] + ")")
                                                                       if r["why"] else "")
            out.append("   %-14s %-32s | %-32s%s" % (LABEL[r["row"]], r["own"][:32], r["benchmark"][:32], mark))
    for u in c["unsaid"]:
        out.append("%s🟡 %s %s «%s»: its slice does not say it - the comparison rests on the drafter's word there"
                   % ("- " if md else "   ", u["id"], u["attribute"], u["value"]))
    for i in (c.get("bound") or {}).get("unsaid") or ():
        out.append("%s🟡 %s is declared a lower bound (≥, --bound at-least): the part of the sentence citing it "
                   "does not say «at least», «or more» or «equal to or greater than» - it states the figure as the "
                   "amount" % ("- " if md else "   ", i))
    if c["markers"] < 2:
        out.append("%s🟡 one marker cites both sides: %s" % ("- " if md else "   ", ONE_MARKER))
    for k, w in c["words"].items():
        lead = "- " if md else "   "
        for e in w["bank"]:
            out.append("%s%s - from your bank: %s (%s) %s: «%s»" % (lead, k, e["id"], {"pro": "for us", "con":
                                                                     "AGAINST us"}.get(e["side"], "?"),
                                                                 e["address"] or "-", e["quote"] or ""))
        if w["how"]:
            out.append("%s%s - not in your bank: %s" % (lead, k, w["how"]))
    return out


def report_md(sres, cap=50):
    cs = (sres or {}).get("comparisons") or []
    if not cs:
        return []
    md = ["## Salary comparisons", "",
          "Each sentence below cites a fact banked as an OWN pay (`krokai facts add --side own`) and one banked as a "
          "BENCHMARK (`--side benchmark`). The declared attributes stand side by side; krokai names what differs or "
          "is not stated, and whether each side's slice says the value declared for it. It never says whether the "
          "figures may be compared: the Policy Manual and the AAO say how a comparison is read, and their words "
          "below come from your bank (sliced from your copy), or a dry run banks them. Titles are never judged by "
          "their words - the SOC code settles the occupation; a prospective salary is never named for being "
          "prospective. Nothing here reaches the exit code.", ""]
    for c in cs[:cap]:
        md += ["### `%s:%d` - %s (own) | %s (benchmark)" % (c["file"], c["line"], _side_id(c, "own"),
                                                            _side_id(c, "benchmark")), "",
               "> %s" % c["sentence"], ""]
        md += detail_lines(c, md=True) + [""]
    if len(cs) > cap:
        md.append("… and %d more (`result.json` `salary_comparisons`)" % (len(cs) - cap))
    return md + [""]


def section_lines(sres, nrefs):
    """`petition status <salary criterion>`: the comparisons in the sections that argue it (`compare` on their text)."""
    cs = (sres or {}).get("comparisons") or []
    if not cs:
        return ["   salary comparisons: none - no sentence of its section(s) cites a banked own pay and a banked "
                "benchmark (%d fact reference(s); `krokai facts add --side own|benchmark` declares a side)" % nrefs]
    out = ["   salary comparisons in its section(s): %d - side by side, never a verdict:" % len(cs)]
    for c in cs:
        out.append("   %s:%d  %s own | %s benchmark" % (c["file"], c["line"], _side_id(c, "own"),
                                                      _side_id(c, "benchmark")))
        out += ["   " + ln for ln in detail_lines(c)]
    return out
