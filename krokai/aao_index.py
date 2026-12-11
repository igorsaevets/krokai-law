"""`krokai aao find` - AAO non-precedent decisions by criterion, from a pinned, shipped compact index (K270b).

Why it exists: a drafter of an EB-1A or EB-2 NIW petition looks for AAO decisions on one criterion and today has two
roads - an AI chat that names decisions from memory (K263: three web agents' «not found» about decisions that opened
at once by URL), or uscis.gov's listing, which has no criterion search. The public ImmigrationReason dataset (CC BY
4.0) records, for each of 12 375 EB-1A and EB-2 decisions, which criteria the AAO discussed - a language model's
reading. Measured (K270, 2026-12-11; the record is ``private/history/K270-aao-index-measured.md`` in the developer's
workspace):

* every dataset id checked is a real decision at uscis.gov (423 of 423), and the row describes that decision (the
  caption 8 of 8 where page 1 prints one, the disposition 21 of 23);
* an EB-1A criterion a row names stands in the official text 57 times of 60; for NIW the first prong 6 of 6, the
  second and third 4 of 6;
* its findings («met», «not met») are the model's words and were not measured; its dates differ from the file's on 82
  rows; it ends with its scrape of 2026-05-07 - four sampled months after mid-2025 hold 17 of the 405 decisions
  uscis.gov lists for them.

So the index keeps, per row, the uscis.gov file id and the criteria the row NAMES - nothing else. No text, summary,
quotation, finding or date of the dataset reaches the file or the screen: `find` hands out pointers, and the decision
is read in its official PDF (`krokai fetch-aao <ID>`, then `quote` / `check`). The index is pinned (the revision and
the parquet's sha256 stand in its header) and never fetched at run time; a file whose row count or data hash differ
from its header is refused, never read as a shorter list. Left out on purpose: `petitioner_field` (free text, 11 152
distinct values of 12 375 - an employer's name stands in some) and the met / not_met labels.

`build` turns the dataset's rows into the index's lines (the developer runs it over the parquet; the self-test runs it
over invented rows); `CRITERIA_OF` is what «names» means, criterion by criterion. Everything `find` prints is a
pointer for the drafter - never a verdict.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import io
import os
import re

from . import aao
from ._datadir import data_dir

INDEX = "aao-immigration-reason.tsv"
FORMAT = "1"
SOURCE = "https://huggingface.co/datasets/afsharrad/immigration-reason"
REVISION = "081d2cac29dcadfec88fdd675d7a0c4294d72b3c"
PARQUET_SHA256 = "3d2ec772bc07331151caf87bca63368f9b89632db05bc634aa39a497ec6d3e0a"
# The dataset card's own citation block (title, year, author «Anonymous») - quoted, never completed from elsewhere.
TITLE = "ImmigrationReason: A Structured Dataset of U.S. Immigration Appeals for Legal Reasoning Research"
YEAR = 2026
AUTHOR = "Anonymous"
LICENSE = "CC BY 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
# The datasheet's use statement (croissant.json, rai:dataUseCases, read 2026-12-11) - a statement, not a license term;
# printed beside every list, verbatim.
AUTHORS_SAY = ("The dataset is not intended for use as legal advice, for guiding specific pending petitions, or as the "
               "basis for any automated adjudication system.")
AUTHORS_SAY_SOURCE = "the dataset's datasheet, croissant.json «rai:dataUseCases»"
CHANGED = ("krokai keeps only each row's uscis.gov file id, rebuilt from the row's file name, and the criteria the row "
           "names; the text, summaries, findings and dates are left out")
SCRAPED = "2026-05-07"
LATER = ("Measured 2026-12-11 against uscis.gov's listing: four sampled months after mid-2025 hold 17 of the 405 "
         "decisions it lists for them.")
MEASURED = {
    "eb1a": "Measured on 24 official decisions (2026-12-11): an EB-1A criterion a row names stood in the decision's own "
            "text 57 times of 60.",
    "eb2-niw": "Measured on 6 official NIW decisions (2026-12-11): the first prong a row names stood in the decision's "
               "own text 6 times of 6, the second and third 4 of 6; «base» and the exceptional-ability criteria were "
               "not measured.",
}
# uscis.gov's listing and its filter's own labels (the «uri_1» select, read 2026-12-11). No year goes into the URL:
# the listing's year values count back from the current year (y=1 is this year), so a year baked into a link points at
# another year the next January.
LISTING = "https://www.uscis.gov/administrative-appeals/aao-decisions/aao-non-precedent-decisions"
FILTER = {
    "B2": "I-140 - Immigrant Petition for Alien Worker (Extraordinary Ability)",
    "B3": "I-140 - Immigrant Petition for Alien Worker (Outstanding Professors/Researchers)",
    "B5": "I-140 - Immigrant Petition for Alien Worker (Advanced Degree, Exceptional Ability, National Interest Waiver)",
    "D8": "I-129 - Petition for a Nonimmigrant Worker (Extraordinary Ability – O)",
}
# The petition categories (`petitions/`) and the uscis.gov folder of their AAO decisions. The dataset holds B2 and B5
# only (K270 §5: no EB-1B = B3, no O-1 = D8).
CATEGORY_FOLDER = {"eb1a": "B2", "eb2-niw": "B5", "eb1b": "B3", "o1a": "D8", "o1b-arts": "D8", "o1b-mptv": "D8"}
FOLDER_CATEGORY = {"B2": "eb1a", "B5": "eb2-niw"}

# ------------------------------------------------------------------------------------------------ «names»
_ROMAN = ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x")
_EB1A = ("awards", "membership", "published-material", "judging", "original-contributions", "scholarly-articles",
         "exhibitions", "leading-role", "high-salary", "commercial-success")
_STEP1 = re.compile(r"(?:criterion_)?(%s)(?:_[a-z_]+)?$" % "|".join(_ROMAN))
# The criterion's name as the model wrote it instead of its number (2-4 findings each, K270b census).
_STEP1_NAMES = {"prizes": 0, "awards": 0, "prizes_awards": 0, "membership": 1, "memberships": 1,
                "published_material": 2, "judging": 3, "original_contributions": 4, "scholarly_articles": 5,
                "exhibitions": 6, "artistic_exhibitions": 6, "leading_role": 7, "leading_or_critical_role": 7,
                "critical_role": 7, "high_salary": 8, "commercial_success": 9}
# Exceptional ability (8 C.F.R. 204.5(k)(3)(ii)(A)-(F)): the letter («A», «criterion_a», «ii_B», «D_salary»), the
# name («academic_record»), or a number WITH its name («criterion_iv_salary» - the name decides; a bare i-vi is a guess
# and names `base` only).
_EA_LETTER = re.compile(r"(?:criterion_|ii_)?([a-f])(?:_[a-z_]+)?$")
_EA_NUMBERED = re.compile(r"(?:criterion_)?(?:i|ii|iii|iv|v|vi)_([a-z_]+)$")
_EA_NAMES = {"academic_record": "a", "ten_years_experience": "b", "experience": "b", "license": "c",
             "license_or_certification": "c", "license_certification": "c", "salary": "d", "high_salary": "d",
             "remuneration": "d", "membership": "e", "memberships": "e", "professional_associations": "e",
             "professional_association": "e", "professional_membership": "e", "recognition": "f",
             "recognition_achievements": "f", "recognition_contributions": "f", "recognition_for_achievements": "f"}
_EA = dict(zip("abcdef", ("academic-record", "experience", "license", "salary", "membership", "recognition")))
_DHANASAR = {"first": "prong-1", "second": "prong-2", "third": "prong-3"}


def criteria_of(category, issue_type, prong_id):
    """The krokai criterion ids ONE finding of the dataset names - a tuple, maybe empty. A finding of any kind counts
    (met, not met, reserved, not addressed): «names» is presence, never the AAO's answer.

    EB-1A: step 1's (i)-(x) as the model numbers them (``iv``, ``iii_published_material``), the one-time award,
    comparable evidence, step 2's final merits. EB-2 NIW: Matter of Dhanasar's three prongs; the advanced-degree or
    exceptional-ability question as ``base``; exceptional ability's (A)-(F) in the model's three spellings (``A``,
    ``criterion_a``, ``academic_record``). NOT mapped: the NYSDOT test's prongs (another test - never read as
    Dhanasar's), and the exceptional-ability findings the model numbered i-vi (which letter is meant is a guess) - they
    name ``base`` only."""
    t = str(issue_type or "").strip().lower()
    p = str(prong_id or "").strip().lower()
    if category == "eb1a":
        if t == "eb1a_kazarian_step1":
            if p == "one_time_award":
                return ("one-time",)
            if p == "comparable_evidence":
                return ("comparable",)
            m = _STEP1.match(p)
            if m:
                return (_EB1A[_ROMAN.index(m.group(1))],)
            return (_EB1A[_STEP1_NAMES[p]],) if p in _STEP1_NAMES else ()
        if t == "eb1a_kazarian_step2" and p == "final_merits":
            return ("final-merits",)
        return ()
    if category == "eb2-niw":
        if t == "niw_dhanasar_analysis":
            return (_DHANASAR[p],) if p in _DHANASAR else ()
        if t == "eb2_advanced_degree_qualification":
            return ("base",)
        if t == "eb2_exceptional_ability":
            if p == "comparable_evidence":
                return ("base", "comparable")
            m = _EA_LETTER.match(p)
            n = _EA_NUMBERED.match(p)
            letter = (m.group(1) if m else _EA_NAMES.get(p)
                      or (dict(_EA_NAMES, degree="a").get(n.group(1)) if n else None))
            return ("base", _EA[letter]) if letter else ("base",)
    return ()


CRITERIA_OF = criteria_of

_STEM = re.compile(r"(\d{4})-(\d{2})-(\d{2})_(\d{2})_([A-Z]\d{4})$")


def stem_to_id(stem):
    """The dataset's ``filename_stem`` (``2099-06-30_01_B2203``) -> the uscis.gov file id (``JUN302099_01B2203``)."""
    m = _STEM.match(str(stem or "").strip())
    if not m or not 1 <= int(m.group(2)) <= 12:
        return None
    y, mo, d, n, tail = m.groups()
    return "%s%s%s_%s%s" % (aao._MONTHS[int(mo) - 1], d, y, n, tail)


def tables():
    """{category: [criterion ids in code order]} - the letters a..: the category's `criteria.ids` reading order."""
    from . import criteria, petitions
    return {c: [i for i, *_ in criteria.ids(petitions.load(c))] for c in sorted(FOLDER_CATEGORY.values())}


def build(rows, codes):
    """`rows`: (filename_stem, legal_issues) pairs as the dataset holds them - each issue with ``issue_type`` and
    ``findings``, each finding with ``prong_id``; `codes`: `tables()`. -> (data lines newest first, counts). A row is
    kept when its folder is one `find` serves AND it names a criterion; the rest are counted, never dropped silently."""
    counts = {"rows": 0, "kept": 0, "not an id": 0, "folder": {}, "no criterion": 0, "not mapped": {}}
    out, seen = [], set()
    for stem, issues in rows:
        counts["rows"] += 1
        fid = stem_to_id(stem)
        p = aao.parse_id(fid) if fid else None
        if not p or p["date"] is None:
            counts["not an id"] += 1
            continue
        cat = FOLDER_CATEGORY.get(p["code"])
        if cat is None or cat not in codes:
            counts["folder"][p["code"]] = counts["folder"].get(p["code"], 0) + 1
            continue
        named = set()
        for issue in (issues if issues is not None else ()):
            t = issue.get("issue_type")
            found = issue.get("findings")
            for f in (found if found is not None else ()):
                got = criteria_of(cat, t, f.get("prong_id"))
                if got:
                    named.update(got)
                else:
                    counts["not mapped"][str(t)] = counts["not mapped"].get(str(t), 0) + 1
        if not named:
            counts["no criterion"] += 1
            continue
        unknown = named - set(codes[cat])
        if unknown:
            raise ValueError("criterion ids outside the %s table: %s" % (cat, ", ".join(sorted(unknown))))
        if p["id"] in seen:
            raise ValueError("the id %s stands twice" % p["id"])
        seen.add(p["id"])
        out.append((p["date"], p["id"], "".join(sorted(chr(97 + codes[cat].index(c)) for c in named))))
    out.sort(key=lambda r: (-r[0].toordinal(), r[1]))
    counts["kept"] = len(out)
    return ["%s\t%s" % (i, c) for _d, i, c in out], counts


def _digest(data):
    return hashlib.sha256(("\n".join(data) + "\n").encode("utf-8")).hexdigest()


def header(data, counts, codes):
    """The `#` lines above the data: what the file is, where it comes from (pinned), its license, attribution and
    changes, the authors' statement, its size and hash, what was left out, the code tables."""
    left = ["%d rows in a folder `fetch-aao` does not serve (%s)" % (sum(counts["folder"].values()),
            ", ".join("%s %d" % kv for kv in sorted(counts["folder"].items())) or "none"),
            "%d naming no criterion krokai maps" % counts["no criterion"],
            "%d not a uscis.gov id" % counts["not an id"]]
    top = sorted(counts["not mapped"].items(), key=lambda kv: (-kv[1], kv[0]))[:8]
    lines = ["# krokai AAO index - the uscis.gov file ids of AAO non-precedent decisions and the criteria each names",
             "# format: %s" % FORMAT,
             "# what: one line per decision: its file id, a TAB, the letters of the criteria the source's row names "
             "(a finding of any kind; krokai keeps none) - never the source's text, summaries, findings or dates",
             "# source: %s" % SOURCE,
             "# revision: %s" % REVISION,
             "# file: decisions.parquet sha256 %s" % PARQUET_SHA256,
             "# title: %s (%d), by %s" % (TITLE, YEAR, AUTHOR),
             "# license: %s %s" % (LICENSE, LICENSE_URL),
             "# changed: %s" % CHANGED,
             "# authors: %s" % AUTHORS_SAY,
             "# scraped: %s" % SCRAPED,
             "# rows: %d" % len(data),
             "# data-sha256: %s" % _digest(data),
             "# left-out: %s of %d source rows" % ("; ".join(left), counts["rows"]),
             "# not-mapped findings by issue: %s" % ("; ".join("%s %d" % kv for kv in top) or "none")]
    for cat in sorted(codes):
        lines.append("# codes %s: %s" % (cat, " ".join("%s=%s" % (chr(97 + k), c) for k, c in enumerate(codes[cat]))))
    return lines


# ------------------------------------------------------------------------------------------------ reading
class Damaged(Exception):
    """The shipped index cannot be read as it was built - nothing is listed from it."""


INDEX_PATH = None            # a stand-in file (the self-test); None = the shipped index
_LOADED = {}
_LINE = re.compile(r"([A-Za-z]{3}\d{6}_\d{2}[A-Z]\d{4})\t([a-z]+)$")


class Index:
    def __init__(self, meta, codes, rows):
        self.meta, self.codes, self.rows = meta, codes, rows


def path():
    return INDEX_PATH or os.path.join(data_dir("indexes"), INDEX)


def load(p=None):
    """The index at `p` (default: the shipped one), checked against its own header. Raises `Damaged`."""
    p = p or path()
    try:
        st = os.stat(p)
    except OSError as exc:
        raise Damaged("no index at %s (%s)" % (p, exc.__class__.__name__))
    key = (p, st.st_size, st.st_mtime_ns)
    if key in _LOADED:
        return _LOADED[key]
    try:
        with io.open(p, encoding="utf-8", newline="") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as exc:
        raise Damaged("%s cannot be read (%s)" % (p, exc.__class__.__name__))
    meta, codes, data = {}, {}, []
    for ln in text.split("\n"):
        ln = ln.rstrip("\r")
        if not ln.strip():
            continue
        if ln.startswith("#"):
            m = re.match(r"#\s*codes\s+([a-z0-9-]+)\s*:\s*(.*)$", ln)
            if m:
                codes[m.group(1)] = dict(x.split("=", 1) for x in m.group(2).split() if "=" in x)
                continue
            m = re.match(r"#\s*([a-z0-9 -]+?)\s*:\s*(.*)$", ln)
            if m:
                meta[m.group(1)] = m.group(2).strip()
            continue
        data.append(ln)
    if meta.get("format") != FORMAT:
        raise Damaged("format %r - this krokai reads format %s" % (meta.get("format"), FORMAT))
    try:
        want = int(meta.get("rows", ""))
    except ValueError:
        raise Damaged("its header names no row count")
    if want != len(data):
        raise Damaged("its header says %d rows, the file holds %d" % (want, len(data)))
    if meta.get("data-sha256") != _digest(data):
        raise Damaged("its data lines are not the ones its header was written for (sha256 differs)")
    rows, seen = [], set()
    for ln in data:
        m = _LINE.match(ln)
        pid = aao.parse_id(m.group(1)) if m else None
        cat = FOLDER_CATEGORY.get(pid["code"]) if pid else None
        if not pid or pid["date"] is None or cat not in codes or pid["id"] in seen:
            raise Damaged("a line it cannot read: %r" % ln[:40])
        letters = m.group(2)
        if any(ch not in codes[cat] for ch in letters):
            raise Damaged("a code outside the %s table: %r" % (cat, ln[:40]))
        seen.add(pid["id"])
        rows.append((pid["date"], pid["id"], cat, frozenset(codes[cat][ch] for ch in letters)))
    rows.sort(key=lambda r: (-r[0].toordinal(), r[1]))
    ix = Index(meta, codes, rows)
    _LOADED.clear()
    _LOADED[key] = ix
    return ix


def find(ix, category, wanted, since=None, until=None):
    """-> (rows of the category, rows naming ALL of `wanted`, those inside the years), newest first."""
    rows = [r for r in ix.rows if r[2] == category]
    hit = [r for r in rows if set(wanted) <= r[3]]
    span = [r for r in hit if (since is None or r[0].year >= since) and (until is None or r[0].year <= until)]
    return rows, hit, span


def coverage(ix, category):
    """(first month, last month, [(from, to) month ranges with no row]) of the category's ids; months as ``YYYY-MM``."""
    months = sorted({(r[0].year, r[0].month) for r in ix.rows if r[2] == category})
    if not months:
        return None, None, []
    gaps, have = [], set(months)
    y, m = months[0]
    start = None
    while (y, m) <= months[-1]:
        if (y, m) not in have and start is None:
            start = (y, m)
        if (y, m) in have and start is not None:
            gaps.append((start, prev))
            start = None
        prev = (y, m)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    fmt = lambda t: "%04d-%02d" % t
    return fmt(months[0]), fmt(months[-1]), [(fmt(a), fmt(b)) for a, b in gaps]


# ------------------------------------------------------------------------------------------------ the command
def _labels(category):
    from . import criteria, petitions
    return {i: (lab, addrs) for i, _g, lab, addrs in criteria.ids(petitions.load(category))}


def _listing(folder, printer):
    printer("  uscis.gov's own listing - choose «%s», then the year and month:" % FILTER[folder])
    printer("    %s" % LISTING)


def _footer(ix, category, printer):
    m = ix.meta
    first, last, gaps = coverage(ix, category)
    printer("")
    printer("  A row NAMES a criterion when the source's model recorded a finding on it - met, not met, reserved or not "
            "addressed alike; krokai keeps no finding. %s Read each decision in its official PDF: "
            "`krokai fetch-aao <ID>`, then `krokai quote` / `krokai check`." % MEASURED.get(category, ""))
    printer("  Non-precedent - «%s» (%s)" % (aao.LABEL, aao.LABEL_SOURCE))
    printer("  Source: %s - %s, revision %s - %s. Changed: %s." % (
        m.get("title", "?"), m.get("source", "?"), (m.get("revision") or "?")[:12], m.get("license", "?"),
        m.get("changed", "?")))
    printer("  Its authors: «%s» (%s)" % (m.get("authors", "?"), AUTHORS_SAY_SOURCE))
    # The months with no row near the end are the ones that matter (the source stopped there); older single months
    # with no row are counted, not listed.
    recent = "%04d-%02d" % (int(last[:4]) - 3, int(last[5:]))
    near = [g for g in gaps if g[1] >= recent]
    older = sum(1 for g in gaps if g[1] < recent)
    none = ", ".join(a if a == b else "%s .. %s" % (a, b) for a, b in near)
    if older:
        none += ("; " if none else "") + "%d earlier stretch%s of a month or more" % (older, "es" if older > 1 else "")
    printer("  Coverage: file ids dated %s .. %s (the source's scrape of %s)%s. The dates are the file ids' - the names "
            "uscis.gov gives the PDFs, not always the decision's own date. %s" % (
                first, last, m.get("scraped", "?"), "; no row dated %s" % none if none else "", LATER))
    printer("  For decisions after %s and for the months with no row:" % last)
    _listing(CATEGORY_FOLDER[category], printer)


def _damaged(exc, printer):
    printer("krokai aao find: the shipped AAO index cannot be read - %s. Nothing is listed from it; reinstall krokai "
            "(`pip install --force-reinstall krokai`) or restore the file from the repository." % exc)
    return 3


def cli_find(a, printer=print):
    """`krokai aao find [<category> [<criterion> ...]] [--since Y] [--until Y] [--limit N | --all]` - offline."""
    try:
        ix = load()
    except Damaged as exc:
        return _damaged(exc, printer)
    held = sorted(set(FOLDER_CATEGORY.values()) & set(ix.codes))
    cat = (a.category or "").strip().lower()
    if not cat:
        printer("krokai aao find <category> <criterion> [<criterion> ...] - the uscis.gov file ids of AAO "
                "non-precedent decisions whose row in the ImmigrationReason index names the criteria (all of them).")
        printer("  categories in the index: %s; not in it: %s." % (", ".join(held), ", ".join(
            c for c in CATEGORY_FOLDER if c not in held)))
        printer("  `krokai aao find <category>` lists its criterion ids with the number of rows naming each.")
        return 0
    if cat not in CATEGORY_FOLDER:
        printer("krokai aao find: no category «%s» - in the index: %s (the ids `krokai library --category` lists)."
                % (a.category, ", ".join(held)))
        return 2
    folder = CATEGORY_FOLDER[cat]
    if cat not in held:
        printer("krokai aao find: the index holds no %s decision - the dataset it is built from holds none of "
                "uscis.gov's folder %s (measured 2026-12-11). Nothing is listed." % (cat, folder))
        _listing(folder, printer)
        return 2
    labels = _labels(cat)
    table = ix.codes[cat]
    coded = [c for c in labels if c in table.values()]
    rows_all = [r for r in ix.rows if r[2] == cat]
    wanted = []
    for c in a.criterion or ():
        c = c.strip().lower()
        if c not in coded:
            printer("krokai aao find: «%s» is not a criterion the %s index codes - its ids: %s." % (
                c, cat, ", ".join("%s (%s)" % (i, labels[i][0]) for i in coded)))
            return 2
        if c not in wanted:
            wanted.append(c)
    if not wanted:
        printer("krokai aao find %s - %d rows; the criteria they name (`krokai aao find %s <criterion>`):" % (
            cat, len(rows_all), cat))
        for i in coded:
            printer("  %-24s %5d  %s" % (i, sum(1 for r in rows_all if i in r[3]), labels[i][0]))
        _footer(ix, cat, printer)
        return 0
    since, until = a.since, a.until
    if since is not None and until is not None and since > until:
        printer("krokai aao find: --since %d is after --until %d." % (since, until))
        return 2
    rows, hit, span = find(ix, cat, wanted, since, until)
    years = ("" if since is None and until is None else " dated %d or later" % since if until is None else
             " dated %d or earlier" % until if since is None else " dated %d-%d" % (since, until))
    names = "; ".join("%s (%s)" % (labels[c][0], (labels[c][1] or ["?"])[0]) for c in wanted)
    printer("krokai aao find %s - AAO non-precedent decisions whose row names %s%s" % (
        cat, "all of: " if len(wanted) > 1 else "", names))
    limit = len(span) if a.show_all else max(1, a.limit)
    shown = span[:limit]
    printer("  %d of the index's %d %s rows name %s; %d with a file id%s%s" % (
        len(hit), len(rows), cat, "them all" if len(wanted) > 1 else "it", len(span), years or " of any year",
        "; the %d newest:" % len(shown) if shown else "."))
    for _d, fid, _c, _n in shown:
        printer("    %-19s krokai fetch-aao %s" % (fid, fid))
    if len(span) > len(shown):
        printer("    ... %d more: --limit N, or --all" % (len(span) - len(shown)))
    _footer(ix, cat, printer)
    return 0 if shown else 1


def cli(a, printer=print):
    if getattr(a, "aao_cmd", None) == "find":
        return cli_find(a, printer)
    printer("krokai aao - AAO non-precedent decisions:\n"
            "  krokai aao find [<category> [<criterion> ...]]   file ids from the shipped index (offline), each with "
            "its `krokai fetch-aao` line\n"
            "`krokai aao find -h` for its options; `krokai fetch-aao <ID>` downloads one decision with proof.")
    return 0
