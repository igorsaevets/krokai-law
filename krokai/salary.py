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

from .normalize import normalise, strip_markdown

SIDES = ("own", "benchmark")
UNITS = ("hour", "day", "week", "month", "year", "project")
PAY = ("base", "bonus", "commission", "stock", "benefits", "total", "profit", "rent", "royalty")
SOURCE_KINDS = ("government", "survey", "user-reported", "employer", "contract", "pay-record")
STAT_RE = re.compile(r"^(?:mean|median|range|top|single|percentile-\d{1,2})$")
SOC_RE = re.compile(r"^\d{2}-\d{4}(?:\.\d{2})?$")
PERIOD_RE = re.compile(r"^((?:19|20)\d{2})(?:\s*[-–]\s*((?:19|20)\d{2}))?$")
CUR_RE = re.compile(r"^[A-Za-z]{3}$")
ATTRS = ("occupation", "soc", "unit", "pay", "period", "prospective", "place", "currency", "statistic", "source kind")
CLAIM = "salary comparison - %s"
SAME, DIFFER, UNSTATED, NAMED, SHOWN = "same", "differ", "not stated", "named", "shown"
FLAGGED = (DIFFER, UNSTATED, NAMED)
ROWS = ("occupation", "unit", "pay", "period", "place", "currency", "statistic", "source")
LABEL = {"occupation": "occupation", "unit": "measure: unit", "pay": "measure: pay", "period": "period",
         "place": "place", "currency": "currency", "statistic": "statistic", "source": "source kind"}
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
    ("pay", "base"): r"\bbase\b|\bsalar(?:y|ies)\b|\bwages?\b",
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
    if given and not getattr(a, "side", None):
        out.append("--%s describes a side of a salary comparison: give --side own or --side benchmark"
                   % given[0].replace("_", "-"))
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
            "statistic": g("statistic").strip().lower() if g("statistic") else None, "source kind": g("source_kind")}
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
        return all(re.search(_SAYS[("pay", p)], t) for p in _parts(value) if ("pay", p) in _SAYS)
    if attr == "statistic":
        if value.startswith("percentile-"):
            n = value.split("-", 1)[1]
            return "percentile" in t and re.search(r"(?<!\d)%s(?:st|nd|rd|th)?(?!\d)" % n, t) is not None
        rx = _SAYS.get(("statistic", value))
        return None if rx is None else re.search(rx, t) is not None
    if attr == "unit":
        rx = _SAYS.get(("unit", value))
        return None if rx is None else re.search(rx, t) is not None
    return None


def unsaid(e, d):
    """[(attribute, value)] the side declares and its slice does not say."""
    return [(k, d[k]) for k in ("occupation", "soc", "unit", "pay", "period", "place", "currency", "statistic")
            if d.get(k) and said(k, d[k], e.get("slice") or "") is False]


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
    st = UNSTATED if not (yo and yb) else (SAME if yo & yb else DIFFER)
    out.append(("period", per(o), per(b), st, ""))
    out.append(("place", o["place"] or "-", b["place"] or "-", _pair(o["place"], b["place"]), ""))
    out.append(("currency", o["currency"] or "-", b["currency"] or "-", _pair(o["currency"], b["currency"]), ""))
    s = b["statistic"]
    out.append(("statistic", "-", s or "-", UNSTATED if not s else (NAMED if s in ("mean", "median") else SHOWN),
                "an average or a median of the field" if s in ("mean", "median") else ""))
    k = b["source kind"]
    out.append(("source", o["source kind"] or "-", k or "-", UNSTATED if not k else (NAMED if k == "user-reported"
                                                                                       else SHOWN),
                "user-reported figures" if k == "user-reported" else ""))
    return out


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
        g = groups.setdefault((r["tier"], r["file"], r["sentence"]), {"line": r["line"], "ids": []})
        g["ids"] += [i for i in r["ids"] if i not in g["ids"]]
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
                out.append({"tier": tier, "file": rel, "line": g["line"], "sentence": sent, "own": oi,
                            "benchmark": bi, "rows": [{"row": r_, "own": ov, "benchmark": bv, "state": st, "why": w}
                                                      for r_, ov, bv, st, w in rs],
                            "unsaid": [{"id": i, "attribute": k, "value": v} for i, d in ((oi, o), (bi, b))
                                       for k, v in unsaid(bank[i], d)],
                            "words": wd, "markers": len(re.findall(r"\[\s*F-\d", sent))})
    return {"comparisons": out, "sided": sum(1 for v in sides.values() if v)}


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
    out = ["%s SALARY COMPARISONS: %d sentence(s) cite a banked own pay and a banked benchmark - named: %s%s "
           "(REPORT.md «Salary comparisons»; never a verdict, never in the exit code)"
           % ("🟡" if named or un else "⚪", len(cs), " · ".join("%s %d" % (LABEL[k], n) for k, n in
                                                              sorted(named.items(), key=lambda x: ROWS.index(x[0])))
              or "nothing", "; %d declared value(s) their slice does not say" % un if un else "")]
    for c in cs[:cap]:
        bits = ["%s: %s" % (st, ", ".join(LABEL[x] for x in rs)) for st, rs in _named(c).items()]
        bits += ["%s %s «%s» not in its slice" % (u["id"], u["attribute"], u["value"]) for u in c["unsaid"]]
        out.append("   %s:%d  %s own | %s benchmark - %s" % (c["file"], c["line"], c["own"], c["benchmark"],
                                                          "; ".join(bits) or "nothing named"))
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
        out += ["| | %s own | %s benchmark | |" % (c["own"], c["benchmark"]), "|---|---|---|---|"]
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
        md += ["### `%s:%d` - %s (own) | %s (benchmark)" % (c["file"], c["line"], c["own"], c["benchmark"]), "",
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
        out.append("   %s:%d  %s own | %s benchmark" % (c["file"], c["line"], c["own"], c["benchmark"]))
        out += ["   " + ln for ln in detail_lines(c)]
    return out
