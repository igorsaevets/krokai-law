# -*- coding: utf-8 -*-
"""K180b: the dates, amounts and numbers of a draft sentence that cites ONE exhibit, held to that exhibit's own text -
an advisory beside `check`'s verdicts, never a verdict, never the exit code, never the law corpus.

🔴 K180 (2026-12-09): no real draft carries `[F-nnn]` (six real papers: 0 markers), so the fact bank
(`facts.check_docs`) compared no real draft's figures with anything, and a sentence stating a figure «(Exhibit X)» read
silence. Measured on sha256-equal copies of two real documents (private record K180 part 1): each figure of a sentence
citing exactly one exhibit, looked for in the union of that exhibit's files. Designed on a filed petition (8 fires, 4
right), held out on a petition letter with the rule unchanged (29 fires, 21 right): two courses' hours swapped, a
founding year the minutes date otherwise, a cost and a percentage the exhibits state differently, a report dated before
the event it is cited for, exhibits that are other documents. The rule as measured:
- units: prose paragraphs, list items and quoted lines split into sentences, a heading whole; never a table row (66 of
  the filed petition's 83 raw fires were row and section numbers);
- a sentence citing exactly one exhibit (`exhibit_check.text_ids` + `range_ids`: «Exhibits D4, D12–D17» cites seven -
  read as D-4 alone, two of the letter's false fires; the series of the exhibit folders) and carrying no `[F-nnn]`
  (the fact bank grades that one against its slice);
- its dates and amounts always; its numbers at 10 or above, not written as a floor «250+», not a page count «12 pp.»
  and (added here, same class) not a page reference «p. 14» - the exhibit's pages, not a fact in it;
- held when the text of ANY of the exhibit's files (casefile.json «exhibits», found by name as `facts add` finds them)
  holds it in any shape (`facts.SliceIndex`: «$4.35M» = «$4,350,000», «05/14/2023» = «May 14, 2023»);
- an exhibit with a picture page is not compared for a figure its text lacks: the figure may be drawn in the picture
  (21 of 23 such fires on the letter could not be told either way) - counted, never «not in it»; so is an exhibit with
  no file, no text layer, or a file this install could not read.
What a fire can still be (measured, kept): the date of another clause of the sentence (a filing date beside the
exhibit), a capture or print date of the exhibit, an id's digits read as a number, the drafter's own projection or
computation. What it cannot see: a value swapped inside ONE exhibit (K046 - only a banked slice sees it), a sentence
citing two exhibits (K123 T06P - unmeasured, left out), a figure in a picture page. Its precision rides on the document,
not the rule: 50 % on the filed petition, 75 % on the letter - a draft, this tool's real input, holds more real errors
than a filed paper."""
from __future__ import annotations

import bisect
import os
import re

from . import facts
from .readers import OCR_CHECK

HARD = (facts.DATE, facts.AMOUNT, facts.NUMBER)
TIERS = ("A", "B")
STATES = ("picture pages", "no text", "not read", "no file")

# ---------------------------------------------------------------------------------------------------- units
# The splitter K180 measured with (its census tool's regex and abbreviation list): a sentence ends at . ! ? before a
# capital, a digit or an opening mark, unless the word before the stop is an abbreviation, a single letter or initials.
_ABBR = frozenset("""ex exh no nos u.s u.s.c c.f.r dec inc corp co ltd mr ms mrs dr jr sr st v vs al e.g i.e p pp para
paras sec id cf fed reg cir app supp jan feb mar apr jun jul aug sep sept oct nov vol ch pt approx rev art fig op n nn
ibid et seq admin dep't gov't ass'n int'l nat'l u.s.a d.c a.m p.m ph.d m.s b.s m.a b.a m.b.a s ss dhs uscis""".split())
_SPLIT_RE = re.compile(r"""[.!?]["'”’)\]]*\s+(?=["“(\[A-Z0-9])""")
_INITIALS_RE = re.compile(r"(?:[a-z]\.)+[a-z]")
_LIST_LEAD = re.compile(r"^([-*+]|\d{1,3}[.)])\s+")
_FOOTNOTE_REF = re.compile(r"\[\^[^\]\n]*\]")
_LINK = re.compile(r"\[([^\]\n]*)\]\([^)\n]*\)")
_EMPHASIS = re.compile(r"(\*\*|__|`)")
_SPACES = {chr(0xA0): " ", chr(0x202F): " ", chr(0xAD): ""}


def _clean(text):
    for a, b in _SPACES.items():
        text = text.replace(a, b)
    return _EMPHASIS.sub("", _LINK.sub(r"\1", _FOOTNOTE_REF.sub("", text)))


def _split(par):
    """[(start, sentence)] of one paragraph."""
    out, start = [], 0
    for m in _SPLIT_RE.finditer(par):
        before = par[start:m.start()].split()
        word = before[-1].lower().rstrip(".") if before else ""
        word = word.lstrip("(\"“[")
        if word in _ABBR or (len(word) == 1 and word.isalpha()) or _INITIALS_RE.fullmatch(word):
            continue
        out.append((start, par[start:m.end()].strip()))
        start = m.end()
    if par[start:].strip():
        out.append((start, par[start:].strip()))
    return out


def units(body):
    """[(kind, sentence, line)] of a draft body as `check` read it: a heading whole, a table row whole (kind «table»,
    never compared), list items, quoted lines and prose paragraphs (their lines joined) split into sentences; `line`
    is the body line the sentence starts on."""
    out, buf = [], []

    def flush():
        if not buf:
            return
        par = " ".join(t for _n, t in buf)
        starts, at = [], 0
        for _n, t in buf:
            starts.append(at)
            at += len(t) + 1
        out.extend(("prose", s, buf[bisect.bisect_right(starts, k) - 1][0]) for k, s in _split(par))
        del buf[:]

    for n, raw in enumerate(_clean(body or "").splitlines(), 1):
        line = raw.strip()
        if not line:
            flush()
        elif line.startswith("#"):
            flush()
            out.append(("heading", line.lstrip("#").strip(), n))
        elif line.startswith("|"):
            flush()
            out.append(("table", line, n))
        elif _LIST_LEAD.match(line):
            flush()
            out.extend(("list", s, n) for _k, s in _split(_LIST_LEAD.sub("", line)))
        elif line.startswith(">"):
            flush()
            out.extend(("quote", s, n) for _k, s in _split(line.lstrip("> ").strip()))
        else:
            buf.append((n, line))
    flush()
    return out


# ---------------------------------------------------------------------------------------------------- figures
_PAGES_AFTER = re.compile(r"\s*(?:pp\b|pages?\b)", re.I)
_PAGE_BEFORE = re.compile(r"(?:\bpp?|\bpgs?|\bpages?|¶+|\bparas?)\.?\s*$", re.I)


def _counts(tok, text):
    """K180's v1 on a number: False for one that is not a fact the exhibit should print."""
    if abs(tok["key"]) < 10:            # K443: a negative figure («-5%») is a small count too
        return False                    # a count of items or pages («2 pp.», a list of three) - measured false
    end = tok["at"] + len(tok["raw"])
    if text[end:end + 1] == "+":
        return False                    # a floor «250+ citations» states «at least», not the exhibit's figure
    if _PAGES_AFTER.match(text[end:end + 8]) or _PAGE_BEFORE.search(text[max(0, tok["at"] - 12):tok["at"]]):
        return False                    # the exhibit's own pages, not a fact printed in it
    return True


def figures(sentence, packs=None):
    """The tokens of `sentence` held to its exhibit: every date and amount, a number that `_counts`."""
    text = facts._cleaned(sentence)
    return [t for t in facts.sentence_tokens(sentence, packs)
            if t["kind"] in HARD and (t["kind"] != facts.NUMBER or _counts(t, text))]


# ---------------------------------------------------------------------------------------------------- the check
def _rel(path, root):
    from .facts import _rel as rel                  # cross-drive safe (K046)
    return rel(path, root).replace(os.sep, "/")


def _fkey(tok):
    """A figure as `facts` normalised it: «May 14, 2015» and «05/14/2015» are one date, «$4.35M» one amount."""
    k = tok["key"]
    try:
        hash(k)
    except TypeError:
        k = repr(k)
    return tok["kind"], k, bool(tok.get("pct")), tok.get("lit")      # K443: «15%» and «15» are two figures


# 🔴 K350 (2026-12-13): A FIGURE COUNTS ONCE PER DOCUMENT. A petition that introduces each exhibit with a row inside its
# argument («**Exhibit 12** – Diploma, May 2015») repeats the row in its final list, so the list row's figures were held
# to the exhibit a second time: one figure the exhibit lacks came back as two fires, one figure it holds as two «held»
# (private record K350 part 1: on an NIW petition every final-list candidate stated only figures its introduction row
# already stated). A row of the document's own list (`exhibit_check.exhibit_list`, not one `introductions` reads as the
# argument's) drops each figure another sentence of the same document states for the same exhibit; a row left with
# none is no candidate. A figure the list row alone states is still compared - a list that dates an exhibit
# differently is the error this advisory exists for.
def _once(cands, body, series, stats=None):
    """K350: `cands` of one document, without the figures its list rows repeat from the argument."""
    if not cands:
        return cands
    from .exhibit_check import exhibit_list, introductions
    entries, used = exhibit_list(body or "", series)
    rows = used - introductions(body or "", series, (entries, used)) if used else set()
    if not rows:
        return cands
    stated = {}
    for c in cands:
        if c["line"] not in rows:
            stated.setdefault(c["exhibit"], set()).update(_fkey(t) for t in c["toks"])
    out = []
    for c in cands:
        if c["line"] in rows:
            keep = [t for t in c["toks"] if _fkey(t) not in stated.get(c["exhibit"], ())]
            if stats is not None:
                stats["list_repeats"] = stats.get("list_repeats", 0) + len(c["toks"]) - len(keep)
            if not keep:
                continue
            c = dict(c, toks=keep)
        out.append(c)
    return out


def candidates(docs, cfg, packs=None, stats=None):
    """Every tier A / B sentence citing exactly one exhibit, carrying no `[F-nnn]` and stating a figure - a row of the
    document's own exhibit list only for a figure no other sentence of it states for that exhibit (K350, `_once`).
    `stats`: a dict that receives «list_repeats», the figures counted once that way."""
    from .exhibit_check import DEFAULT_SERIES, FACT_MARKER_RE, declared_series, range_ids, text_ids
    series = set(DEFAULT_SERIES)
    for d in cfg["exhibits"] or ():
        if os.path.isdir(cfg.abs(d)):
            series |= declared_series(cfg.abs(d))       # K092: a bare «Y-3» of a package that declares series Y
    series = sorted(series)
    out = []
    for tier, rel, body, _mt in docs:
        if tier not in TIERS:
            continue
        mine = []
        for kind, s, line in units(body):
            if kind == "table" or FACT_MARKER_RE.search(s):
                continue
            # 🔴 K180b: `text_ids` gives a range's ends at most, never its inside - «(Exhibits D4, D12–D17)» read as
            # D-4 alone, and the census graded two such sentences false (B-4 lacks the other exhibits' figures)
            ids = sorted({e for e, _m in text_ids(s, series=series)} | set(range_ids(s, series=series)))
            if len(ids) != 1:
                continue
            toks = figures(s, packs)
            if toks:
                mine.append({"tier": tier, "file": rel.replace(os.sep, "/"), "line": line, "exhibit": ids[0],
                             "sentence": s, "toks": toks})
        out.extend(_once(mine, body, series, stats))
    return out


def compare(docs, cfg, packs=None, printer=print, quiet=False):
    """Hold each candidate sentence's figures to its exhibit's files. Returns the summary result.json carries as
    «exhibit_figures»: the fires, the sentences whose exhibit could not be compared (with why), the counts."""
    stats = {}
    cands = candidates(docs, cfg, packs, stats)
    folders = list(cfg["exhibits"] or ())
    on_disk = [d for d in folders if os.path.isdir(cfg.abs(d))]
    out = {"folders": folders, "folders_on_disk": on_disk, "sentences": len(cands), "files_read": 0, "held": 0,
           "fires": [], "not_compared": [], "list_repeats": stats.get("list_repeats", 0)}
    if not cands or not on_disk:
        return out
    from .exhibit_quote import exhibit_files, other_note, text_split
    ids = sorted({c["exhibit"] for c in cands})
    files = exhibit_files(cfg, ids)
    # K280: a picture's bytes never reach the corpus - a photo's decoded JPEG «held» or «missed» figures (K348)
    paths, other = text_split(sorted({p for ps in files.values() for p in ps}))
    corp = None
    if paths or other:
        if not quiet:
            printer("exhibits: reading %d file(s) of the %d exhibit(s) cited alone beside a date, amount or number%s"
                    % (len(paths), len(ids), other_note(other)))
    if paths:
        from .corpus import Corpus
        # as `exhibit_quote`: every file of the exhibit is evidence, whatever its name (K181)
        corp = Corpus([], files=paths, derived_re=None, cache_dir=cfg.cache, quiet=True)
    out["files_read"] = len(paths)
    indexed = set(corp.paths) if corp is not None else set()
    nread = {d["path"] for d in (corp.not_read() if corp is not None and hasattr(corp, "not_read") else ())}
    seen = {}

    def exhibit(e):
        if e not in seen:
            ps = files.get(e) or []
            rd = [p for p in ps if p in indexed]
            x = {"state": "compared", "files": len(ps), "file": _rel((rd or ps)[0], cfg.root) if ps else "",
                 "pictures": any(corp.picture_pages(p) for p in rd), "ocr": any(corp.ocr_layer(p) for p in rd),
                 "untexted": len(ps) - len(rd), "index": None}
            if not ps:
                x["state"] = "no file"
            elif not rd:
                x["state"] = "not read" if any(p in nread for p in ps) else "no text"
                kinds = [other[p] for p in ps if p in other]
                if kinds and x["state"] == "no text":
                    x["detail"] = kinds[0][1]               # K280: an image file or another format, said as such
            else:
                x["index"] = facts.SliceIndex([corp.text_of(p) for p in rd])
            seen[e] = x
        return seen[e]

    for c in cands:
        toks = c.pop("toks")
        x = exhibit(c["exhibit"])
        if x["state"] != "compared":
            out["not_compared"].append(dict(c, why=x["state"], figures=[t["raw"] for t in toks],
                                            **({"detail": x["detail"]} if x.get("detail") else {})))
            continue
        miss = [t for t in toks if not x["index"].holds(t)]
        if not miss:
            out["held"] += 1
        elif x["pictures"]:
            out["not_compared"].append(dict(c, why="picture pages", figures=[t["raw"] for t in miss],
                                            exhibit_file=x["file"]))
        else:
            out["fires"].append(dict(c, missing=[t["raw"] + facts.currency_note(t, x["index"]) for t in miss],
                                     kinds=[t["kind"] for t in miss],
                                     exhibit_file=x["file"], exhibit_files=x["files"], ocr=x["ocr"],
                                     untexted=x["untexted"]))
    return out


def _why_counts(summary):
    n = {}
    for r in summary.get("not_compared") or ():
        n[r["why"]] = n.get(r["why"], 0) + 1
    return ", ".join("%s %d" % (k, n[k]) for k in STATES if n.get(k))


def console_lines(summary):
    """One advisory line for the console summary (none when no tier A / B sentence states a figure beside one
    exhibit)."""
    if not summary or not summary.get("sentences"):
        return []
    if not summary.get("folders_on_disk"):
        return ["🟡 EXHIBIT FIGURES, tiers A+B: %d sentence(s) cite one exhibit and state a date, amount or number, but "
                "no exhibit folder is on disk (casefile.json «exhibits»: %s) - name it there and `check` holds each "
                "figure to its exhibit's text." % (summary["sentences"], ", ".join(summary.get("folders") or []) or "-")]
    nc = summary.get("not_compared") or []
    why = _why_counts(summary)
    return ["🟡 EXHIBIT FIGURES, tiers A+B: %d of %d sentence(s) citing one exhibit state a date, amount or number its "
            "text does not hold · held %d · not compared %d%s. Advisory, never the exit code; REPORT.md names each."
            % (len(summary.get("fires") or []), summary["sentences"], summary.get("held", 0), len(nc),
               " (%s)" % why if why else "")]


def fire_text(f):
    """One fire, in one line."""
    where = "`%s`%s" % (f["exhibit_file"], " and %d other file(s)" % (f["exhibit_files"] - 1)
                        if f.get("exhibit_files", 1) > 1 else "")
    extra = ""
    if f.get("ocr"):
        extra += " · 🟡 its text is an OCR layer: %s" % OCR_CHECK
    if f.get("untexted"):
        extra += (" · 🟡 %d of its files have no text krokai read (a scan, a picture, another format) - the figure may "
                  "stand there" % f["untexted"])
    return ("🟡 `%s:%d` · Exhibit %s (%s): not in its text - %s%s"
            % (f["file"], f["line"], f["exhibit"], where, ", ".join("«%s»" % m for m in f["missing"]), extra))


def report_md(summary, cap=80):
    """REPORT.md section: what is compared and what a fire can be, the counts, each fire, each sentence not compared."""
    if not summary or not summary.get("sentences"):
        return []
    md = ["## Figures a sentence states that its one exhibit does not hold", "",
          "Each sentence of a tier A / B draft that cites exactly one exhibit and carries no `[F-nnn]` has its dates, "
          "amounts and numbers looked for in the text of that exhibit's file(s) under casefile.json «exhibits», in any "
          "shape («$4.35M» = «$4,350,000»). Not compared: a table row, a sentence citing two exhibits, a number below "
          "10, a floor «250+», a page count or page reference, and a figure a row of the draft's own exhibit list "
          "repeats from another of its sentences about the same exhibit (counted once). Advisory: it never changes a "
          "verdict or the exit code. "
          "A figure not in its exhibit may be an error (another exhibit's figure, a swapped value, another document "
          "under that id) - or the date of another clause of the sentence, the exhibit's capture or print date, an "
          "id's digits, your own projection or computation. It cannot see a value swapped inside one exhibit (bank a "
          "slice with `krokai facts add` for that) or a figure drawn in a picture page.", ""]
    if not summary.get("folders_on_disk"):
        return md + ["🟡 %d sentence(s) cite one exhibit and state a figure, but no exhibit folder is on disk "
                     "(casefile.json «exhibits»: %s) - nothing was compared."
                     % (summary["sentences"], ", ".join(summary.get("folders") or []) or "-"), ""]
    fires = summary.get("fires") or []
    nc = summary.get("not_compared") or []
    why = _why_counts(summary)
    rep = summary.get("list_repeats") or 0
    md += ["Sentences: %d - not in the exhibit's text %d · held %d · not compared %d%s; %d exhibit file(s) read.%s"
           % (summary["sentences"], len(fires), summary.get("held", 0), len(nc), " (%s)" % why if why else "",
              summary.get("files_read", 0),
              " %d figure(s) of exhibit list rows counted once: another sentence of the same draft states each for "
              "that exhibit." % rep if rep else ""), ""]
    for f in fires[:cap]:
        md += ["* %s" % fire_text(f), "  > %s" % f["sentence"][:300].replace("\n", " ")]
    if len(fires) > cap:
        md += ["* … and %d more (result.json: «exhibit_figures»)" % (len(fires) - cap)]
    if nc:
        md += ["", "Not compared:"]
        for r in nc[:cap]:
            md += ["* `%s:%d` · Exhibit %s: %s%s - %s" % (r["file"], r["line"], r["exhibit"], r["why"],
                                                        " (%s)" % r["detail"] if r.get("detail") else "",
                                                        ", ".join("«%s»" % m for m in r["figures"]))]
        if len(nc) > cap:
            md += ["* … and %d more" % (len(nc) - cap)]
    return md + [""]
