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
their words - the SOC code settles the occupation. In a comparison a prospective salary is never named for being
prospective (EB-1A's guide, 6 USCIS-PM F.2(B)(1): a credible contract or job offer may establish that the person has
been able to command it; O-1 says «will command»). Whether `petition status` names an offer is the category's call,
by its data (K440o, criterion key «offer_line»): EB-2's (D) reads «has commanded» and its guide is F.5, not F.2 -
`slots._offer_line` names an own pay record banked --prospective or of kind offer there, and nowhere else.
"""
from __future__ import annotations

import collections
import re

from .factbank import ROLES, role_slices, row_slices
from . import money                     # K440o2b: the currency table the fact check reads amounts with (no cycle)
from .normalize import normalise, strip_markdown

SIDES = ("own", "benchmark")
UNITS = ("hour", "day", "week", "month", "year", "project")
PAY = ("base", "bonus", "commission", "stock", "benefits", "total", "profit", "rent", "royalty")
SOURCE_KINDS = ("government", "survey", "user-reported", "employer", "contract", "pay-record")
STAT_RE = re.compile(r"^(?:mean|median|range|top|single|percentile-\d{1,2})$")
SOC_RE = re.compile(r"^\d{2}-\d{4}(?:\.\d{2})?$")
PERIOD_RE = re.compile(r"^((?:19|20)\d{2})(?:\s*[-–]\s*((?:19|20)\d{2}))?$")
CUR_RE = re.compile(r"^[A-Za-z]{3}$")
ATTRS = ("occupation", "soc", "occ code", "unit", "pay", "basis", "period", "prospective", "place", "currency",
         "statistic", "source kind", "bound")
CLAIM = "salary comparison - %s"
SAME, DIFFER, UNSTATED, NAMED, SHOWN = "same", "differ", "not stated", "named", "shown"
# K382c (C1, measured on 93f9648): own 2022-2025 against a benchmark for 2025 read «same» - one shared year was
# enough. Equal year sets read «same», a partial overlap reads «overlap» (named), disjoint ones «differ».
OVERLAP = "overlap"
FLAGGED = (DIFFER, UNSTATED, NAMED, OVERLAP)
ROWS = ("occupation", "unit", "pay", "basis", "period", "place", "currency", "statistic", "source", "bound")
LABEL = {"occupation": "occupation", "unit": "measure: unit", "pay": "measure: pay", "basis": "measure: basis",
         "period": "period", "place": "place", "currency": "currency", "statistic": "statistic",
         "source": "source kind", "bound": "bound"}
# K382c (design K382b D5): the AAO's complaint - a lower bound presented as the figure - had no place in krokai. A
# figure the publisher prints as «equal to or greater than» is declared `--bound at-least` (absent = exact); it is
# held to the publisher's WORDS in the note or the row, never to a mark such as «#» alone or a dollar amount.
BOUNDS = ("at-least",)
# Where a publisher prints each attribute (K382b D3): an attribute is held to the row AND to its roles' slices the fact
# has - never to another role's slice (a footnote's «hourly mean wage» must not hold a 90th percentile's statistic, a
# title's «mean and percentiles» no statistic at all). The occupation and its code stand in the row only.
ROLE_OF = {"statistic": ("header",), "unit": ("header",), "currency": ("header", "title", "note"),
           "period": ("title",), "place": ("title",), "pay": ("note",), "bound": ("note",), "basis": ("header", "note")}
# K382d (design K382b D7; K382a: a Russian or Indian benchmark prints ITS system's code, which `--soc` refused): a
# code per side in its own system, `--occ-code <SYSTEM>:<code>`. `same` only within one system - krokai never converts
# one system's code into another's, never takes a group for its member, ships no code table. The shapes, read
# 2026-12-22: the ОКЗ's own text (OK 010-2014) prints a control digit after a dot - «2512.1 Разработчики программного
# обеспечения», «Подгруппа 25.1» - which is no part of the code; NCO-2015 writes an occupation as its 4-digit family,
# a dot and 4 digits («2512.0204»); ISCO-08 codes are 1-4 digits.
OCC_SYSTEMS = collections.OrderedDict((("ISCO-08", r"\d{1,4}"), ("OKZ", r"\d{1,4}(?:\.\d)?"),
                                       ("NCO-2015", r"\d{4}\.\d{4}|\d{1,4}")))
# K382d (D8): a net figure (a Russian job site's «на руки») or an Indian cost to company read as gross pay; the basis
# is declared and held to the publisher's words in the row, the column header or the note - never computed.
BASES = ("gross", "net", "ctc")
_BASIS = {"gross": r"\bgross\b|\bpre-?tax\b|\bbefore (?:income )?tax(?:es)?\b|\bbefore (?:any )?deductions?\b|"
                   r"\bbefore (?:the )?(?:deduction|withholding) of\b",
          "net": r"\bnet\b|\bafter (?:income )?tax(?:es)?\b|\bafter (?:all )?deductions?\b|\btake-?home\b|"
                 r"\bin-?hand\b",
          "ctc": r"\bctc\b|\bcost to (?:the )?company\b"}
PM = "6 USCIS-PM F.2"
# K439u (K439t2 D9 b): every salary line sent an O-1 or an EB-2 matter to F.2 and to EB-1A's AAO decisions. Each
# salary criterion now names its category's guide in the data (`guide`: EB-1A F.2, the O-1 categories 2 USCIS-PM M.4,
# EB-2 6 USCIS-PM F.5), and a guide offers a search pair only for a kind whose sentence it prints: the F.2 and M.4
# copies («Current as of December 18, 2026») print the five below in the same words - each pair sliced VERIFIED by
# `bank add` from both copies - and the passages of F.5 read in K439t2 print none of them. With no petition workspace
# the category is unknown: F.2 stands, and the line says which guide the other categories read.
GUIDE_KINDS = {"6 USCIS-PM F.2": ("occupation", "unit", "currency", "source", "place"),
               "2 USCIS-PM M.4": ("occupation", "unit", "currency", "source", "place"),
               "6 USCIS-PM F.5": ()}
# The opening / closing words of the guide's own sentence on a kind (6 USCIS-PM F.2, «Current as of December 09,
# 2026», K271b; K439u: re-sliced from the December 18 copies of F.2 and M.4, and «place» added - the sentence that
# prints «geographical or position-appropriate compensation surveys»; the line had said the Policy Manual lists no place
# consideration). SEARCH words only: `bank add` slices the sentence from the user's copy and refuses when the page
# changed; krokai never prints them as the law.
_PM = {
    "occupation": ("Broad descriptions that include multiple occupations",
                   "an accurate comparison to others in the field"),
    "unit": ("Officers consider whether the comparison data measures", "an hourly rate or an annual salary"),
    "currency": ("Officers evaluate persons working outside of the United States",
                 "would be considered high in the United States"),
    "source": ("Some websites provide user-reported salary data", "otherwise not credible or reliable"),
    "place": ("Examples may include, but are not limited to, geographical", "to pay above the compensation data"),
}
# What counts as «the slice says it» for a closed value (casefolded, normalised slice text). English only: the
# exhibits filed with USCIS are English or carry a certified English translation (8 C.F.R. § 103.2(b)(3)).
_SAYS = {
    ("unit", "hour"): r"\bhourly\b|\bper hour\b|\ban hour\b|/\s?(?:hr|hour)\b",
    ("unit", "day"): r"\bdaily\b|\bper day\b|\ba day\b|/\s?day\b",
    ("unit", "week"): r"\bweekly\b|\bper week\b|\ba week\b|/\s?(?:wk|week)\b",
    ("unit", "month"): r"\bmonthly\b|\bper month\b|\ba month\b|/\s?(?:mo|month)\b",
    # K382d (K382a's probe: «CTC 24 LPA» read «not said»): India's «LPA» (lakh per annum) and «p.a.» are per year -
    # the lakh is never multiplied out, the figure stays as the slice prints it
    ("unit", "year"): r"\bannual(?:ly)?\b|\bper (?:year|annum)\b|\ba year\b|\byearly\b|/\s?(?:yr|year)\b|\blpa\b|"
                      r"\bp\.\s?a\.",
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
# K439u (K439t2 D9 d): «\$» held USD on «C$ 150,000» and «A$ 120,000» - a «$» right after a letter is another dollar
# (C$, A$, NZ$, HK$, S$), and «Canadian / Australian dollars» are not US dollars; «US$» is
_CUR = {"USD": r"(?<![a-z])\$|\bus\$|\busd\b|(?<!canadian )(?<!australian )\bdollars?\b", "EUR": r"€|\beur\b|\beuros?\b", "GBP": r"£|\bgbp\b|\bpounds? sterling\b",
        "CAD": r"\bcad\b|c\$|\bcanadian dollars?\b", "AUD": r"\baud\b|a\$|\baustralian dollars?\b",
        # K382d (K382a's probe: PLFS prints «(Rs.)» - read «not said»)
        "INR": r"₹|\binr\b|\brupees?\b|\brs\b\.?", "RUB": r"₽|\brub\b|\b(?:ruble|rouble)s?\b",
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


# K382d (design K382b D6; K382a: Rosstat surveys «October 2023», India's financial year is «2023-24», PLFS reports
# «July 2023 - June 2024»): the period is the publisher's own label. A fiscal year spans two calendar years and its
# months are the publisher's (India: April-March; PLFS: July-June) - krokai never assumes them.
_MON_RX = (r"(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|"
           r"jun|jul|aug|sept?|oct|nov|dec)\.?")
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_FISCAL_RE = re.compile(r"^((?:19|20)\d{2})\s*[-–]\s*(\d{2})$")
_MONTH_RE = re.compile(r"^%s\s+((?:19|20)\d{2})$" % _MON_RX, re.I)
_SPAN_OF_MONTHS_RE = re.compile(r"^%s\s+((?:19|20)\d{2})\s*(?:[-–]|to)\s*%s\s+((?:19|20)\d{2})$" % (_MON_RX, _MON_RX),
                                re.I)
# Under India's Income-tax Act, 1961 the income of a financial year is charged in the NEXT year, its «assessment
# year» (incometaxindia.gov.in, read 2026-12-22: «Income of the previous year 2025-26 will be charged to tax in the
# next year, i.e., in the assessment year 2026-27»); a Form 16 prints both labels - the AAO quoted one «for the
# 2013-14 assessment year» (JUL152021_02B2203). A label standing as an assessment year holds no pay period.
_ASSESSED = re.compile(r"(?:\bassessment\s+year|\ba\.?\s?y\.?)\s*[:(-]?\s*$")


def _month(word):
    w = word.casefold().rstrip(".")
    return _MONTHS.index(w[:3]) + 1


def _months_between(s, e):
    out, (y, mo) = set(), s
    while (y, mo) <= e:
        out.add((y, mo))
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    return out


def period_of(period):
    """(kind, years, months) of a --period value, None when it is no period krokai reads. kind: year, span (calendar
    years), fiscal (2023-24 - its months unknown: None), month (October 2023), months (July 2023 - June 2024)."""
    v = " ".join((period or "").split())
    m = PERIOD_RE.match(v)
    if m:
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        ys = set(range(min(a, b), max(a, b) + 1))
        return ("year" if a == b else "span"), ys, {(y, mo) for y in ys for mo in range(1, 13)}
    m = _FISCAL_RE.match(v)
    if m:
        a = int(m.group(1))
        return ("fiscal", {a, a + 1}, None) if int(m.group(2)) == (a + 1) % 100 else None
    m = _SPAN_OF_MONTHS_RE.match(v)
    if m:
        s, e = (int(m.group(2)), _month(m.group(1))), (int(m.group(4)), _month(m.group(3)))
        if e < s:
            return None
        ms = _months_between(s, e)
        return ("month" if s == e else "months"), {y for y, _mo in ms}, ms
    m = _MONTH_RE.match(v)
    if m:
        y = int(m.group(2))
        return "month", {y}, {(y, _month(m.group(1)))}
    return None


def years(period):
    p = period_of(period)
    return set(p[1]) if p else set()


def _month_label(ym):
    return "%s %d" % (("January", "February", "March", "April", "May", "June", "July", "August", "September",
                       "October", "November", "December")[ym[1] - 1], ym[0])


def occ_code_of(value):
    """(system, code) of an --occ-code value («OKZ:2512.1» -> ("OKZ", "2512"): the ОКЗ control digit is no part of
    the code), None when it is not one."""
    m = re.match(r"^\s*([A-Za-z0-9-]+)\s*:\s*([\d.]+)\s*$", value or "")
    sysname = {s.casefold(): s for s in OCC_SYSTEMS}.get(m.group(1).casefold()) if m else None
    if not sysname or not re.match(r"^(?:%s)$" % OCC_SYSTEMS[sysname], m.group(2)):
        return None
    return sysname, m.group(2).split(".")[0] if sysname == "OKZ" else m.group(2)


def occ_canon(value):
    """An --occ-code value as the bank keeps it: the system's own spelling, the code as typed."""
    oc = occ_code_of(value)
    return "%s:%s" % (oc[0], value.split(":", 1)[1].strip()) if oc else value


def codes_in_row(oc, sl):
    """The codes of the declared code's own shape a row slice holds (ОКЗ's control digit dropped); [] for a code of
    1-3 digits - a group code's shape is a figure's too (K382d, beside K382c's row rule)."""
    sysname, code = oc
    if sysname == "NCO-2015" and "." in code:
        rx = r"(?<![\d.,])\d{4}\.\d{4}(?!\d|[.,]\d)"
    elif len(code) == 4:                 # a year (1900-2099) is no code: ISCO-08 has no sub-major group 19 or 20
        rx = r"(?<![\d.,])(?!19\d\d|20\d\d)\d{4}%s(?!\d|[.,]\d)" % (r"(?:\.\d)?" if sysname == "OKZ" else "")
    else:
        return []
    return sorted({m.group(0).split(".")[0] if sysname == "OKZ" else m.group(0) for m in re.finditer(rx, _fold(sl))})


def assessed_only(value, sl):
    """True when a fiscal --period label stands in the slice, but only as an assessment year («AY 2024-25»)."""
    p = period_of(value)
    if not p or p[0] != "fiscal":
        return False
    hits = list(re.finditer(_fiscal_rx(min(p[1])), _fold(sl)))
    return bool(hits) and all(_ASSESSED.search(_fold(sl)[max(0, h.start() - 24):h.start()]) for h in hits)


def _fiscal_rx(a):
    return r"(?<!\d)%d\s*[-–/]\s*(?:%02d|%d)(?!\d)" % (a, (a + 1) % 100, a + 1)


def problems(a):
    """What is wrong with `facts add`'s comparison flags (a list of lines; empty = fine)."""
    out = []
    given = [k for k in ("occupation", "soc", "occ_code", "unit", "pay", "basis", "period", "place", "currency",
                         "statistic", "source_kind") if getattr(a, k, None)] + (
        ["prospective"] if getattr(a, "prospective", False) else [])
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
        out.append("--soc «%s»: a SOC code is NN-NNNN (15-1252), optionally with O*NET's .NN%s" % (
            a.soc, "; a code of another system goes to --occ-code (ISCO-08:2512, OKZ:2512, NCO-2015:2512.0204)"
            if re.match(r"^\s*[\d.]+\s*$", a.soc) else ""))
    oc = getattr(a, "occ_code", None)
    if oc and not occ_code_of(oc):
        out.append("--occ-code «%s»: %s" % (oc, "a SOC code goes to --soc" if oc.strip().casefold().startswith("soc")
                                            else "<SYSTEM>:<code> as the row prints it - ISCO-08:2512, OKZ:2512 (the "
                                            "ОКЗ; its control digit may follow: OKZ:2512.1), NCO-2015:2512 or "
                                            "NCO-2015:2512.0204"))
    for p in _parts(getattr(a, "pay", None)):
        if p not in PAY:
            out.append("--pay «%s»: the parts are %s" % (p, ", ".join(PAY)))
    if getattr(a, "period", None) and not period_of(a.period):
        out.append("--period «%s»: a year (2024), a span (2022-2024), a fiscal year (2023-24), a month (October 2023) "
                   "or months (July 2023 - June 2024) - the publisher's own label" % a.period)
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
    out = ["%s_%s" % (r, x) for r in ROLES for x in ("from", "to", "to_nth", "cell")
           if getattr(a, "%s_%s" % (r, x), None)]
    out += ["row_cell"] if getattr(a, "row_cell", None) else []      # K382e: a workbook's role and row cells
    return out + (["bound"] if getattr(a, "bound", None) else [])


def _parts(s):
    return [p.strip().lower() for p in re.split(r"[,+;/ ]+", s or "") if p.strip()]


def entry_lines(a):
    """The bank lines `facts add` writes for the comparison flags («- Side: own» ...), in ATTRS order."""
    if not getattr(a, "side", None):
        return []
    g = lambda k: getattr(a, k, None)                                          # noqa: E731
    out = ["- Side: %s" % a.side]
    vals = {"occupation": g("occupation"), "soc": g("soc"), "occ code": occ_canon(g("occ_code")) if g("occ_code")
            else None, "unit": g("unit"), "pay": ", ".join(_parts(g("pay"))) if g("pay") else None,
            "basis": g("basis"), "period": g("period"),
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
    d["basis"] = d["basis"].lower()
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
    if attr == "occ code":
        oc = occ_code_of(value)
        if not oc:
            return False
        return re.search(r"(?<![\d.,])%s%s(?!\d|[.,]\d)" % (re.escape(oc[1]), r"(?:\.\d)?" if oc[0] == "OKZ" else ""),
                         t) is not None
    if attr == "basis":
        rx = _BASIS.get(value)
        return None if rx is None else re.search(rx, t) is not None
    if attr == "period":
        p = period_of(value)
        if not p:
            return False
        if p[0] in ("year", "span"):            # as before K382d: the first and the last year, each standing alone
            ys = sorted(p[1])
            return all(re.search(r"(?<!\d)%d(?!\d)" % y, t) for y in (ys[0], ys[-1]))
        if p[0] == "fiscal":                    # «2023-24» or «2023-2024», never as an assessment year
            return any(not _ASSESSED.search(t[max(0, h.start() - 24):h.start()])
                       for h in re.finditer(_fiscal_rx(min(p[1])), t))
        ms = sorted(p[2])                       # a month or months: each end month named with its year
        named = {(int(w.group(2)), _month(w.group(1)))
                 for w in re.finditer(r"\b%s,?\s+((?:19|20)\d{2})(?!\d)" % _MON_RX, t)}
        return ms[0] in named and ms[-1] in named
    if attr == "currency":
        # K440o2b (K440n D5): a sign that names ONE currency is read as its code by the fact check's own reader of a
        # marker (`money.signs_in`) - a Brazilian record's slice printed «R$ 30.000,00» and its BRL rested on the
        # drafter's word. `_CUR` keeps the names, the codes and a lone «$» (US dollars here), as before.
        return (re.search(_CUR.get(value.upper(), r"\b%s\b" % re.escape(value.lower())), t) is not None
                or value.upper() in money.signs_in(normalise(strip_markdown(sl or ""))))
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
    rs = role_slices(e)                     # K382e: a workbook row's other cells (its code, its title) are the row too
    return [(e or {}).get("slice") or ""] + row_slices(e) + [rs[r] for r in ROLE_OF.get(attr, ()) if r in rs]


def unsaid(e, d):
    """[(attribute, value)] the side declares and none of its slices for that attribute says (`held_in`)."""
    out = []
    for k in ("occupation", "soc", "occ code", "unit", "pay", "basis", "period", "place", "currency", "statistic",
              "bound"):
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


def _codes(d):
    """{system: code} a side declares - its SOC code (O*NET's .NN dropped), then its --occ-code (K382d)."""
    out = collections.OrderedDict()
    if d.get("soc"):
        out["SOC"] = d["soc"].split(".")[0]
    oc = occ_code_of(d.get("occ code"))
    if oc:
        out[oc[0]] = oc[1]
    return out


def _soc_group(x, y):
    """(group, code) when one SOC code is a group and the other a code inside it, else None. K439u2-b (K439t2 D13),
    re-read 2026-12-25: the 2018 SOC User Guide p.12 - major groups end with 0000, minor groups with 000 (15-1200,
    31-1100 and 51-5100 with 00), broad occupations with 0, detailed occupations with a number other than 0; the
    OEWS FAQ (q.5) publishes some figures at a broad or a combined level. A code inside a group shares its digits up
    to the group's trailing zeros (15-1200 holds 15-1252; 29-1020 holds 29-1022, not 29-1031). Before it, SOC 15-1200
    beside 15-1252 read a bare «differ», as two unrelated codes."""
    a, b = x.replace("-", ""), y.replace("-", "")
    for g, c, gc, cc in ((a, b, x, y), (b, a, y, x)):
        if len(g) == len(c) == 6 and g != c and g.endswith("0") and c.startswith(g.rstrip("0")):
            return gc, cc
    return None


def _occ_row(o, b):
    """(state, why) of the occupation row: a code settles it within one system; codes of two systems never read
    «same» (K382d); titles are never judged by their words."""
    co, cb = _codes(o), _codes(b)
    shared = [s for s in co if s in cb]
    if shared:
        s = shared[0]
        if co[s] == cb[s]:
            return SAME, ""
        lo, hi = sorted((co[s], cb[s]), key=len)
        if s != "SOC" and hi.startswith(lo):
            return DIFFER, ("%s %s opens %s %s - a group and a code inside it; krokai never takes the group for the "
                            "occupation" % (s, lo, s, hi))
        g = _soc_group(co[s], cb[s]) if s == "SOC" else None
        if g:
            return DIFFER, ("SOC %s opens SOC %s - a group and a code inside it (a SOC code ending in 0 is a major, "
                            "minor or broad group: the 2018 SOC User Guide); krokai never takes the group for the "
                            "occupation" % g)
        return DIFFER, ""
    if co and cb:
        return UNSTATED, ("codes of different systems (%s | %s) - krokai never converts one system's code into "
                          "another's" % (" · ".join("%s %s" % kv for kv in co.items()),
                                         " · ".join("%s %s" % kv for kv in cb.items())))
    has = lambda d: d.get("occupation") or d.get("soc") or d.get("occ code")       # noqa: E731
    no_code = ("no code of one system is declared on both sides" if (o.get("occ code") or b.get("occ code"))
               else "the SOC code is not declared on both sides")
    # K439u (K439t2 D9 c): equal titles with no code on both sides read «same» - against the rule this function
    # keeps (titles are never judged by their words): two employers' «Senior Engineer» need not be one occupation
    if has(o) and has(b) and o.get("occupation") and b.get("occupation") and \
            _fold(o["occupation"]) == _fold(b["occupation"]):
        return UNSTATED, "the titles are the same words and %s - krokai never judges titles by words" % no_code
    if o.get("occupation") and b.get("occupation") and has(o) and has(b):
        return UNSTATED, ("the titles differ and %s - krokai never judges titles by words"
                          % ("no code of one system is declared on both sides" if (o.get("occ code") or
                                                                                    b.get("occ code"))
                             else "the SOC code is not declared on both sides"))
    return UNSTATED, "an occupation is not declared on %s" % ("both sides" if not has(o) and not has(b) else
                                                               "one side")


def _occupation(o, b):
    return _occ_row(o, b)[0]


def _pair(x, y, eq=None):
    if not x or not y:
        return UNSTATED
    return SAME if (eq or (lambda p, q: _fold(p) == _fold(q)))(x, y) else DIFFER


def _period_row(vo, vb):
    """(state, why) of the period row. K382c: one shared year no longer reads «same». K382d: two calendar-exact
    periods (a year, a span, a month, months) compare by their months - October 2023 inside 2023 overlaps, October and
    November 2023 differ; a fiscal year's months are the publisher's, so it is «same» only as the same label and
    otherwise compares by its two calendar years."""
    po, pb = period_of(vo), period_of(vb)
    if not (po and pb):
        return UNSTATED, ""
    if po[2] is not None and pb[2] is not None:
        both = po[2] & pb[2]
        st = SAME if po[2] == pb[2] else OVERLAP if both else DIFFER
        if st != OVERLAP:
            return st, ""
        if po[0] in ("year", "span") and pb[0] in ("year", "span"):          # the words K382c printed
            return st, "the years overlap, they are not the same (both: %s)" % ", ".join(
                str(y) for y in sorted(po[1] & pb[1]))
        lo, hi = min(both), max(both)
        return st, "the periods overlap, they are not the same (both: %s)" % (
            _month_label(lo) if lo == hi else "%s - %s" % (_month_label(lo), _month_label(hi)))
    if po[0] == pb[0] == "fiscal" and po[1] == pb[1]:
        return SAME, ""
    both = po[1] & pb[1]
    if not both:
        return DIFFER, ""
    return OVERLAP, "the years overlap, they are not the same (both: %s)" % ", ".join(str(y) for y in sorted(both))


def rows(o, b):
    """[(row, own value, benchmark value, state, why)] - one per attribute, in ROWS order."""
    # the SOC code first: it settles the occupation, and a narrow console column cut it off behind a long title (K271c)
    occ = lambda d: " · ".join(x for x in ("SOC %s" % d["soc"] if d["soc"] else "",           # noqa: E731
                                           (d.get("occ code") or "").replace(":", " ", 1), d["occupation"]) if x) or "-"
    per = lambda d: (d["period"] + (" (prospective)" if d["prospective"] else "")) if d["period"] else "-"
    out = []
    st, why = _occ_row(o, b)
    out.append(("occupation", occ(o), occ(b), st, why))
    for k in ("unit", "pay"):
        st = _pair(o[k], b[k], (lambda p, q: set(_parts(p)) == set(_parts(q))) if k == "pay" else None)
        out.append((k, o[k] or "-", b[k] or "-", st, ""))
    if o.get("basis") or b.get("basis"):            # K382d: only a declared basis - a pair without one reads as before
        out.append(("basis", o.get("basis") or "-", b.get("basis") or "-", _pair(o.get("basis"), b.get("basis")), ""))
    out.append(("period", per(o), per(b)) + _period_row(o["period"], b["period"]))
    # K439u (K439t2 D10): «Nevada» against «national» read a bare «differ» - krokai compares the names only
    st = _pair(o["place"], b["place"])
    out.append(("place", o["place"] or "-", b["place"] or "-", st,
                "the names differ - whether one area lies inside the other is not checked" if st == DIFFER else ""))
    out.append(("currency", o["currency"] or "-", b["currency"] or "-", _pair(o["currency"], b["currency"]), ""))
    s = b["statistic"]
    out.append(("statistic", "-", s or "-", UNSTATED if not s else (NAMED if s in ("mean", "median") else SHOWN),
                "an average or a median of the field" if s in ("mean", "median") else ""))
    k = b["source kind"]
    # K439u (K439t2 D11): a benchmark from an employer's, a contract's or a pay record's own figures read «shown» - the
    # AAO set aside a comparison that «only reflected compensation relating to one employer» (OCT052026_02B2203)
    own_rec = k in ("employer", "contract", "pay-record")
    out.append(("source", o["source kind"] or "-", k or "-", UNSTATED if not k else (
        NAMED if k == "user-reported" or own_rec else SHOWN),
        "user-reported figures" if k == "user-reported" else
        "one payer's own figures (an employer's data, a contract, a pay record)" if own_rec else ""))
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


def guide_of(cat):
    """{address, category, criterion, aao} of a loaded category's salary criterion (`compares` salary, its `guide`), or
    None - the guide its lines name (K439u, D9 b). `aao`: the shipped AAO index holds the category (`aao find`)."""
    crit = next((c for c in (cat or {}).get("criteria") or () if isinstance(c, dict) and c.get("compares") == "salary"
                 and c.get("guide")), None)
    if not crit:
        return None
    from .aao_folders import FOLDER_CATEGORY               # a primitive: `aao_index` sits a layer up (k194)
    return {"address": crit["guide"], "category": cat.get("id"), "criterion": crit.get("id"),
            "aao": cat.get("id") in FOLDER_CATEGORY.values()}


def words(kind, qbank, guide=None):
    """(bank entries for a kind, the ready `bank add` line or where to look). `guide` = `guide_of(category)`: the
    category's guide and its AAO index; None (no petition workspace) - F.2, the line naming the other guides."""
    want = (CLAIM % kind).casefold()
    anchor = _fold(_PM[kind][0]) if kind in _PM else None
    hits = [e for e in qbank or () if want in (e.get("claim") or "").casefold()
            or (anchor and anchor in _fold(e.get("quote") or ""))]
    if hits:
        return hits, ""
    addr = (guide or {}).get("address") or PM
    if kind in _PM and kind in GUIDE_KINDS.get(addr, ()):
        f, t = _PM[kind]
        return [], ('krokai bank add --side pro --address "%s" --claim "%s" --from "%s" --to "%s" --not-proves "<what '
                    'it does NOT prove - your words>"   (a dry run: it slices the sentence from your copy of %s)%s'
                    % (addr, CLAIM % kind, f, t, addr, "" if guide else
                       " - EB-1A's guide: no petition workspace names this matter's category (an O-1 matter reads "
                       "2 USCIS-PM M.4, an EB-2 matter 6 USCIS-PM F.5)"))
    # K439u (K439t2 D9 a): the line said «the Policy Manual lists no <kind> consideration» - a claim of absence about
    # a document krokai never read for it (F.2 and M.4 print a place sentence); it names krokai's own data now
    kw = {"pay": "pay-parts", "level": "statistic"}.get(kind, kind)
    head = "krokai holds no search words for a %s sentence in %s" % (kw, addr)
    if guide and not guide.get("aao"):
        return [], ("%s - bank the sentence you rely on with --claim \"%s\" (`krokai bank add`, sliced from your copy)"
                    % (head, CLAIM % kind))
    where = ("`krokai aao find %s %s`" % (guide["category"], guide["criterion"]) if guide else
             "`krokai aao find eb1a high-salary` (or eb2-niw salary)")
    return [], ("%s; the AAO's words on it: %s lists decisions that discuss the criterion - read one, then bank its "
                "sentence with --claim \"%s\" (an AAO non-precedent decision binds only its parties)"
                % (head, where, CLAIM % kind))


def quote_bank(path):
    """The quotation bank's entries (`coverage.parse_bank_entries`), [] when there is no bank file."""
    import io
    from .coverage import parse_bank_entries
    try:
        with io.open(path, encoding="utf-8") as fh:
            return parse_bank_entries(fh.read())
    except OSError:
        return []


# K439u (K439t2 D12): a pay statement's «Year to date: Regular salary $60,000.00» set beside an annual figure read as
# a year's pay - the slice's own words are named, never a sum or a projection
_YTD = re.compile(r"\byear[\s-]+to[\s-]+date\b|\bytd\b")
# K439u (K439t2 D18, CU1): a W-2 slice prints Box 1 AND Box 5 (338,500.00; 342,000.00) and the facts check holds a
# sentence's figure by presence - any one of them passes. An amount is a figure grouped by thousands (Indian
# «12,00,000» too) or written with cents, beside a currency mark or with its cents: «400,000 shares» is a count. Measured
# on sample 08's banked own sides before the rule was kept (F-002, F-003 named; F-004's share count not).
# K440o3 (measured on K440o's sample m2 before the two records of one pay were set side by side): an offer's «$165,000.00,
# starting June 1» read NO amount - a sentence's comma after the figure was taken for a thousands group - and a
# Brazilian letter's «R$ 30.000,00» read 30.00, the first «30.00» of a figure in a notation krokai does not read (the
# fact check holds such a figure only by its characters: AGENTS.md). A comma or a point stops a figure only where a
# digit follows it; the cents pass reads no digit right after its two decimals.
_FIGURE = re.compile(r"(?<![\w.,])\d{1,3}(?:(?:,\d{2})*,\d{3}|(?:[ ,]\d{3})+)(?:\.\d+)?(?!\w|[.,]\d)"
                     r"|(?<![\w.,])\d+\.\d{2}(?!\d|[\w.,]\d)")
# K440o2b: the signs beside a grouped figure are `money`'s table (+ «$» and «¥», marks of an amount though they name no
# one currency) - a Ukrainian statement's «₴ 30 000» is an amount here as it is to the fact check. The small-figure
# pass keeps its four signs. K440o3: it read the first group of a space-grouped figure too («₽ 30 000» -> 30 000 and
# 30 - backlog K430's note) and «R$ 30.000» as 30.0 - a figure followed by a group of three, or written with three
# decimals, is no small figure («$50» is never read inside «$500,111» either)
_MARK = re.compile(r"[$¥%s]|\b(?:usd|eur|gbp|cad|aud|inr|rub|cny|jpy|rmb|rs|rupees?|dollars?|euros?|"
                   r"(?:ruble|rouble)s?|yuan|yen|pounds?)\b" % "".join(money.SYMBOLS))
_MARK_SMALL = re.compile(r"[$€£₹₽¥]\s?\d+(?:\.\d{1,2}(?!\d))?(?!\d|[.,]\d| \d{3}(?!\d))")


def amounts(text):
    """[(figure as the text prints it, its value)] - the amounts a text prints (D18): a figure with cents, or with a
    currency mark within a few characters before or after it."""
    t = _fold(text or "")
    out = []
    for m in _FIGURE.finditer(t):
        s = m.group(0)
        if not (re.search(r"\.\d{2}$", s) or _MARK.search(t[max(0, m.start() - 5):m.start()])
                or _MARK.search(t[m.end():m.end() + 6])):
            continue
        out.append((s, float(re.sub(r"[ ,]", "", s))))
    for m in _MARK_SMALL.finditer(t):              # «$0.10», «$95» - a marked figure not grouped by thousands
        s = re.sub(r"^[^\d]+", "", m.group(0))
        if not any(s == x for x, _v in out):
            out.append((s, float(s)))
    return out


def _alone(groups, sides, paired):
    """D6: [{id, at: [{tier, file, line}]}] - own sides no comparison holds, by the sentences that cite them."""
    at = collections.OrderedDict()
    for (tier, rel, _sent), g in groups.items():
        for i in g["ids"]:
            if sides.get(i) and sides[i]["side"] == "own" and i not in paired:
                at.setdefault(i, []).append({"tier": tier, "file": rel, "line": g["line"]})
    return [{"id": i, "at": at[i]} for i in sorted(at)]


def compare(fres, bank, qbank, guide=None):
    """{"comparisons": [...], "sided": n, "alone": [...], "uncited": [...]} - every sentence of the fact references
    (`facts.check_docs`) that cites a banked own side and a banked benchmark side (one marker [F-1, F-2] or two), then
    the own sides no such sentence holds (K439u D6): cited with no benchmark beside them («alone»), or banked and cited
    nowhere («uncited»). `bank` = `facts.read_bank`'s dict, `qbank` = `quote_bank`'s list, `guide` = `guide_of(...)` -
    passed in, so this module imports neither (K194: no new import cycle). Never a verdict: nothing here reaches the
    exit code."""
    refs = (fres or {}).get("refs") or []
    sides = {i: side_of(e) for i, e in (bank or {}).items()}
    own_ids = sorted(i for i, v in sides.items() if v and v["side"] == "own")
    if not refs:
        return {"comparisons": [], "sided": sum(1 for v in sides.values() if v), "alone": [], "uncited": own_ids}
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
                    hits, how = words("level" if k == "statistic" else k, qbank, guide)
                    wd[k] = {"bank": [{"id": e["id"], "side": e.get("side"), "address": e.get("address"),
                                       "quote": e.get("quote")} for e in hits], "how": how}
                c = {"tier": tier, "file": rel, "line": g["line"], "sentence": sent, "own": oi,
                     "benchmark": bi, "rows": [{"row": r_, "own": ov, "benchmark": bv, "state": st, "why": w}
                                               for r_, ov, bv, st, w in rs],
                     "unsaid": [{"id": i, "attribute": k, "value": v} for i, d in ((oi, o), (bi, b))
                                for k, v in unsaid(bank[i], d)],
                     "words": wd, "markers": len(re.findall(r"\[\s*F-\d", sent)),
                     # K439u (K439t2 D7): «Total compensation (salary, bonus, RSU vest)» held a declared «base» - the
                     # «salary» inside the total's list said it (reproduced on a copy of sample 08: nothing named)
                     "total": [{"id": i, "pay": d["pay"]} for i, d in ((oi, o), (bi, b))
                               if d.get("pay") and "total" not in _parts(d["pay"])
                               and any(said("pay", "total", s) for s in held_in("pay", bank[i]))],
                     "ytd": [i for i, _d in ((oi, o), (bi, b))
                             if any(_YTD.search(_fold(s)) for s in held_in("pay", bank[i]) if s)],
                     # K439u (K439t2 D11): one exhibit holding both figures - an employer's own record compared
                     # with itself is the AAO's «only reflected compensation relating to one employer»
                     "same_exhibit": (bank[oi].get("exhibit") if bank[oi].get("exhibit")
                                      and bank[oi].get("exhibit") == bank[bi].get("exhibit") else None)}
                am = amounts(bank[oi].get("slice"))
                if len(am) > 1:                     # K439u (D18): own sides only - a benchmark row prints several
                    part = [v for _s, v in amounts(g["part"].get(oi) or sent)]
                    c["amounts"] = {"id": oi, "slice": [s for s, _v in am],
                                    "stated": [s for s, v in am if any(abs(v - p) < 0.005 for p in part)]}
                if o.get("bound") or b.get("bound"):
                    # K382c (D5): a bounded side's part of the sentence must say the bound too - the AAO's complaint
                    c["bound"] = {"own": o.get("bound") or None, "benchmark": b.get("bound") or None,
                                  "unsaid": [i for i, d in ((oi, o), (bi, b)) if d.get("bound")
                                             and said("bound", d["bound"], g["part"].get(i) or sent) is False]}
                out.append(c)
    # K439u (K439t2 D6): an own figure no sentence sets beside a benchmark was silent - sample 08's F-004 (a stock
    # grant cited alone) printed nothing, and an own side banked and cited nowhere neither
    paired = {c["own"] for c in out}
    alone = _alone(groups, sides, paired)
    seen = {a["id"] for a in alone}
    return {"comparisons": out, "sided": sum(1 for v in sides.values() if v), "alone": alone,
            "uncited": [i for i in own_ids if i not in paired and i not in seen]}


def _side_id(c, side):
    """A side's fact id, «≥ » before it when that side is declared a lower bound (K382c D5: «≥» in every view)."""
    return ("≥ " if (c.get("bound") or {}).get(side) else "") + c[side]


def _named(c):
    by = collections.OrderedDict()
    for r in c["rows"]:
        if r["state"] in FLAGGED:
            by.setdefault(r["state"], []).append(r["row"])
    return by


def _extras(c):
    """The K439u lines of one comparison, each in its words: a total declared as parts (D7), year to date (D12), one
    exhibit for both sides (D11), several amounts in the own slice (D18)."""
    out = ["%s pay: its slice says «total» - the side declares %s" % (t["id"], t["pay"]) for t in c.get("total") or ()]
    out += ["%s: its slice says «year to date»" % i for i in c.get("ytd") or ()]
    if c.get("same_exhibit"):
        out.append("both sides are sliced from %s" % c["same_exhibit"])
    a = c.get("amounts")
    if a:
        out.append("%s's slice prints %d amounts (%s) - the sentence states %s" % (
            a["id"], len(a["slice"]), "; ".join(a["slice"]), ", ".join(a["stated"]) or "none of them"))
    return out


def _sentences(cs):
    """D9 e: the sentences the comparisons stand in - a sentence citing two own sides and one benchmark is ONE."""
    return len({(c.get("tier"), c.get("file"), c.get("line"), c.get("sentence")) for c in cs})


def _alone_lines(sres, lead, scope="no sentence"):
    """D6: the own sides no comparison holds - cited with no benchmark beside them, or banked and cited nowhere."""
    out = []
    for a in (sres or {}).get("alone") or ():
        out.append("%s🟡 %s (own) is cited at %s with no benchmark beside it - no sentence sets it beside a banked "
                   "benchmark" % (lead, a["id"], ", ".join("%s:%d" % (x["file"], x["line"]) for x in a["at"][:3])
                                  + (" and %d more" % (len(a["at"]) - 3) if len(a["at"]) > 3 else "")))
    un = (sres or {}).get("uncited") or ()
    if un:
        out.append("%s⚪ own pay banked and cited in %s: %s" % (lead, scope, ", ".join(un)))
    return out


def console_lines(sres, cap=10):
    cs = (sres or {}).get("comparisons") or []
    if not cs and not (sres or {}).get("alone") and not (sres or {}).get("uncited"):
        return []
    named = collections.Counter(r["row"] for c in cs for r in c["rows"] if r["state"] in FLAGGED)
    un = sum(len(c["unsaid"]) for c in cs)
    bu = sum(len((c.get("bound") or {}).get("unsaid") or ()) for c in cs)
    ex = sum(len(_extras(c)) for c in cs)
    # K439u (K439t2 D9 e): the count read «17 sentence(s)» for 17 pairs in 15 sentences - pairs and sentences apart
    out = ["%s SALARY COMPARISONS: %d comparison(s) in %d sentence(s) cite a banked own pay and a banked benchmark - "
           "named: %s%s%s%s (REPORT.md «Salary comparisons»; never a verdict, never in the exit code)"
           % ("🟡" if named or un or ex or (sres or {}).get("alone") else "⚪", len(cs), _sentences(cs),
              " · ".join("%s %d" % (LABEL[k], n) for k, n in sorted(named.items(), key=lambda x: ROWS.index(x[0])))
              or "nothing", "; %d declared value(s) their slice does not say" % un if un else "",
              "; %d lower bound(s) the sentence states as the figure" % bu if bu else "",
              "; %d line(s) on what a slice prints (a total, year to date, one exhibit, several amounts)" % ex
              if ex else "")]
    for c in cs[:cap]:
        bits = ["%s: %s" % (st, ", ".join(LABEL[x] for x in rs)) for st, rs in _named(c).items()]
        bits += ["%s %s «%s» not in its slice" % (u["id"], u["attribute"], u["value"]) for u in c["unsaid"]]
        bits += ["%s ≥: its part of the sentence states the figure, not «at least»" % i
                 for i in (c.get("bound") or {}).get("unsaid") or ()]
        bits += _extras(c)
        out.append("   %s:%d  %s own | %s benchmark - %s" % (c["file"], c["line"], _side_id(c, "own"),
                                                          _side_id(c, "benchmark"), "; ".join(bits) or "nothing named"))
    if len(cs) > cap:
        out.append("   … and %d more (REPORT.md)" % (len(cs) - cap))
    one = sum(1 for c in cs if c["markers"] < 2)
    if one:
        out.append("   🟡 %d comparison(s) cite both sides in ONE marker: %s" % (one, ONE_MARKER))
    return out + _alone_lines(sres, "   ")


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
    for x in _extras(c):                                 # K439u: D7, D12, D11, D18 - what a slice prints, never a sum
        out.append("%s🟡 %s" % ("- " if md else "   ", x))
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
    alone = _alone_lines(sres, "- ")
    if not cs and not alone:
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
    if alone:                                           # K439u (D6)
        md += ["### Own pay that no comparison holds", ""] + alone + [""]
    return md + [""]


def section_lines(sres, nrefs):
    """`petition status <salary criterion>`: the comparisons in the sections that argue it (`compare` on their text)."""
    cs = (sres or {}).get("comparisons") or []
    alone = _alone_lines(sres, "   ", "no sentence of its section(s)")
    if not cs:
        return ["   salary comparisons: none - no sentence of its section(s) cites a banked own pay and a banked "
                "benchmark (%d fact reference(s); `krokai facts add --side own|benchmark` declares a side)" % nrefs
                ] + alone
    out = ["   salary comparisons in its section(s): %d in %d sentence(s) - side by side, never a verdict:"
           % (len(cs), _sentences(cs))]
    for c in cs:
        out.append("   %s:%d  %s own | %s benchmark" % (c["file"], c["line"], _side_id(c, "own"),
                                                      _side_id(c, "benchmark")))
        out += ["   " + ln for ln in detail_lines(c)]
    return out + alone
