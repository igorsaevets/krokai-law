# -*- coding: utf-8 -*-
"""K222b: a sentence that states an ACT - participated, judged, presented, won, received, featured in the media - while
every exhibit it cites shows only the STAGE before it: an invitation or a request, a nomination or a shortlist, the
company's own press release. An advisory beside `check`'s verdicts, never a verdict, never the exit code, never the law
corpus.

🔴 K222 (2026-12-09): the exhibit is real and cited, so every check before this one read silence; yet USCIS draws exactly
this line - Policy Manual Volume 6, Part F, Chapter 2: a person «not only» invited to judge but who «actually
participated in the judging», a review request «accompanied by proof that the review was actually completed», «the
person's receipt» of an award, marketing material that is not published material about the person - and an AAO
non-precedent decision holds that evidence of an invitation to participate as a judge does not meet the requirement.
On a filed petition letter the rule found what no earlier rule had: «I participated in ...» over an event's call for
participation and an e-mail invitation asking to confirm presence (private record K222 part 1).

The rule, measured before it was built (private records K222 part 1 and K222b): three pairs of closed word lists.
- invite: the stage invite / invitation / request / asked; the act judged, reviewed, refereed, evaluated, adjudicated,
  served, conducted, presented, delivered, chaired, moderated, lectured, taught, spoke, participated, performed;
- nominate: the stage nominated / nomination / nominee / finalist / shortlisted; the act won, winner, awarded,
  received, recipient, laureate;
- press: the stage a press or news release, «for immediate release», a newswire, a media contact; the act media,
  press, reported, featured, covered, coverage, interviewed, journalist, newspaper, magazine.
A pair fires when (a) the passage - the text of every file of every exhibit the sentence cites, and the paper's own
exhibit-list rows of those ids (a scanned request letter has no text; its list row «letter requesting a lecturer» does)
- carries a stage word that no negation in its clause takes back («failed to secure a nomination», «yet to be
nominated», «rejected for»); (b) the sentence carries an act word of the same pair that is not negated («never won»),
not counted as nothing («received 0 ...», «won no ...»), and - for nominate and press - does not govern the stage itself
(«received a ... nomination» to the end of its clause, «a nomination was awarded to»); (c) the passage, its stage
phrases cut out, states no act word of the pair (nor «earned» for nominate, unless it earns the stage; nor, for invite,
a completion phrase: «completed», «thank you for your review», «thanking him for reviewing», a certificate of
participation or attendance). «Thank you in advance for reviewing» is a request and stays one.

Measured: on an encyclopedia set nobody tuned it on (VitaminC's train split, 370 653 claim / evidence pairs, sealed
until the rule was frozen) 218 fires, a seeded 40 read by hand - 25 right (the claim asserts what the evidence shows
only as a stage), 4 a stage of another award; on filed papers 0-2 fires a paper (3 in 618 citing sentences, 2 right).
What a fire can still be (measured, kept): another event or sense of the word; the act shown in other words («win»,
«beat out»); an act that is not the person's (a process an office carries out, told in the passive); the act shown
in a picture page or a file this install could not read (named beside the fire). What it cannot see: an act or a stage
stated in words outside the lists; an act word in the passage that governs the stage («you have received a
nomination» counts as the act shown); a negated act in the passage («was not awarded»). The press pair never fired on
a real paper. Its job is the reader's minute: open the exhibit, see the act shown elsewhere or not at all."""
from __future__ import annotations

import os
import re
import unicodedata

from .readers import OCR_CHECK

TIERS = ("A", "B")
STATES = ("no file", "no text", "not read")

# ---------------------------------------------------------------------------------------------------- the rule
# 🔴 A copy of the frozen v2 block of the private K222 tool (sha256 8ded0e4c...): change a list here and the measured
# numbers above no longer describe it - measure again first (K046b part 2, K120: each narrowing met new shapes on the
# next sealed set).
PAIRS = {
    "invite": {
        "stage": r"\binvit(?:e|es|ed|ing|ation|ations)\b|\brequest(?:s|ed|ing)?\b|\basked\b",
        "act": r"\b(?:judged|reviewed|refereed|evaluated|adjudicated|served|conducted|presented|delivered|chaired"
               r"|co-chaired|moderated|lectured|taught|spoke|participated|performed)\b",
        "done": r"\bcompleted\b|\bthank(?:s|\s+you)\s+for\s+(?:your\s+)?(?:review\w*|judg\w*|serv\w*|participat\w*"
                r"|evaluat\w*|refere\w*|contribution\w*|time\s+and\s+effort)",
    },
    "nominate": {
        "stage": r"\bnominat(?:e|es|ed|ing|ion|ions|ee|ees)\b|\b(?:semi-?)?finalists?\b|\bshort-?list(?:s|ed)?\b",
        "act": r"\b(?:won|wins|winner|winners|winning|awarded|received|receives|recipient|recipients|laureate"
               r"|laureates)\b",
        "done": None,
    },
    "press": {
        "stage": r"\b(?:press|news)\s+releases?\b|\bfor\s+immediate\s+release\b|\bnews\s?wire\b|\bpr\s?newswire\b"
                 r"|\bbusiness\s+wire\b|\bmedia\s+contacts?\b",
        "act": r"\b(?:media|press(?!\s+releases?\b)|reported|featured|covered|coverage|interviewed|journalists?"
               r"|newspapers?|magazines?)\b",
        "done": None,
    },
}
RX = {p: {k: (re.compile(v, re.I) if v else None) for k, v in d.items()} for p, d in PAIRS.items()}
WHAT = {"invite": "an invitation or a request", "nominate": "a nomination", "press": "a press release"}
_ZERO = re.compile(r"^\s*(?:0|zero|no|none|nothing)\b", re.I)
_BOUND = re.compile(r"[,;:.!?()\[\]]|\s[-–—]\s|\b(?:and|but|or|while|whereas|although|though|however|which"
                    r"|who|whom|whose)\b", re.I)
_NEG = re.compile(r"\b(?:never|no|nor|without|cannot|failed|fails|fail|denied|rejected|yet\s+to\s+be)\b"
                  r"|\bnot\b(?!\s+(?:only|just|merely|simply)\b)|n't\b", re.I)
_PASSIVE = {p: re.compile(r"(?:%s)(?:\s+\S+){0,3}\s+(?:is|are|was|were|be|been|being)(?:\s+\S+){0,2}\s*$"
                          % PAIRS[p]["stage"], re.I) for p in ("nominate", "press")}
_DONE2 = re.compile(r"\bthank(?:s|ed|ing)?\s+(?:you\s+|him\s+|her\s+|them\s+)?(?:again\s+|so\s+much\s+|very\s+much\s+)?"
                    r"for\s+(?:your\s+|his\s+|her\s+|their\s+)?(?:having\s+)?(?:submitting\s+|completing\s+)?"
                    r"(?:your\s+|the\s+)?(?:review\w*|judg\w*|serv\w*|participat\w*|evaluat\w*|refere\w*"
                    r"|contribution\w*|time\s+and\s+effort)|\bcertificates?\s+of\s+(?:participation|attendance)\b", re.I)
_EARNED = re.compile(r"\bearn(?:ed|s)\b", re.I)
_WRAP = re.compile(r"(\w)-\s*\n\s*(\w)")


def norm(t):
    """NFKC, no soft hyphen, a line-wrap hyphen joined, curly apostrophes straight, whitespace folded."""
    t = unicodedata.normalize("NFKC", t or "").replace("­", "")
    t = _WRAP.sub(r"\1\2", t)
    t = t.replace("’", "'").replace("‘", "'")
    return " ".join(t.split())


def _clause_before(t, start):
    last = None
    for m in _BOUND.finditer(t, 0, start):
        last = m
    return t[last.end() if last else 0:start]


def _clause_after(t, end):
    m = _BOUND.search(t, end)
    return t[end:m.start() if m else len(t)]


def acts(pair, sentence):
    """The act words of `pair` the (normalised) sentence asserts: not counted as nothing, not negated in the 3 words
    before, and - nominate / press - not governing the stage itself (to the clause end, or a passive «stage ... was
    awarded»). No invite act word takes an invitation as its object: «delivered an invited talk» is the act."""
    out = []
    for m in RX[pair]["act"].finditer(sentence):
        if _ZERO.match(sentence[m.end():]):
            continue
        before = _clause_before(sentence, m.start())
        if _NEG.search(" ".join(before.split()[-3:])):
            continue
        if pair != "invite":
            if RX[pair]["stage"].search(_clause_after(sentence, m.end())):
                continue
            if _PASSIVE[pair].search(before):
                continue
        out.append(m.group(0).lower())
    return out


def stage(pair, passage):
    """The first stage word of `pair` in the (normalised) passage that no negation in its clause (6 words) takes back."""
    for m in RX[pair]["stage"].finditer(passage):
        if _NEG.search(" ".join(_clause_before(passage, m.start()).split()[-6:])):
            continue
        return m
    return None


def shown(pair, passage):
    """True when the (normalised) passage states the act of `pair` itself - an act word once its stage phrases are cut
    out, «earned» that does not earn the stage (nominate), a completion phrase (invite)."""
    rx = RX[pair]
    rest = rx["stage"].sub(" ", passage)
    if rx["act"].search(rest) or (rx["done"] and rx["done"].search(rest)):
        return True
    if pair == "invite" and _DONE2.search(rest):
        return True
    if pair == "nominate" and any(not rx["stage"].search(_clause_after(passage, m.end()))
                                  for m in _EARNED.finditer(passage)):
        return True
    return False


def fire(sentence, parts):
    """{pair: {"act", "stage", "part"}} for each pair whose three conditions hold. `parts` is [(label, text)]: the
    passage is their union - a stage in any part, the act shown in none; «part» names the first part holding the
    stage."""
    s = norm(sentence)
    texts = [(lab, norm(t)) for lab, t in parts if t and t.strip()]
    out = {}
    for pair in PAIRS:
        a = acts(pair, s)
        if not a:
            continue
        hit = next(((lab, m) for lab, t in texts for m in [stage(pair, t)] if m), None)
        if hit is None or any(shown(pair, t) for _lab, t in texts):
            continue
        out[pair] = {"act": a[0], "stage": hit[1].group(0).lower(), "part": hit[0]}
    return out


def asserts_act(sentence):
    """True when the sentence carries an act WORD of any pair - the cheap gate before any exhibit is read. The word,
    not `acts`: «I never won», «received a ... nomination» are compared and found quiet (counted in «quiet_at»), so a
    reader - and a pin - sees the rule ran on them."""
    s = norm(sentence)
    return any(RX[p]["act"].search(s) for p in PAIRS)


# ---------------------------------------------------------------------------------------------------- the check
def _rel(path, root):
    from .facts import _rel as rel                  # cross-drive safe (K046)
    return rel(path, root).replace(os.sep, "/")


def _series(cfg):
    from .exhibit_check import DEFAULT_SERIES, declared_series
    series = set(DEFAULT_SERIES)
    for d in cfg["exhibits"] or ():
        if os.path.isdir(cfg.abs(d)):
            series |= declared_series(cfg.abs(d))       # K092: a bare «Y-3» of a package that declares series Y
    return sorted(series)


def list_rows(cfg, rel, body, series):
    """{id: [row text]} - the exhibit LIST the draft itself prints, each row as its page shows it. 🔴 K262: a .docx
    draft's text as `check` reads it drops table rows, so the rows come from `exhibit_check._read_text` (tables kept);
    a file it cannot read falls back to the body `check` read."""
    from .exhibit_check import _plain, _read_text, exhibit_list
    text = None
    try:
        text = _read_text(cfg.abs(rel))
    except Exception:                                   # noqa: BLE001 - MissingReader and friends: the body still is
        text = None
    if not text:
        text = body or ""
    lines = text.splitlines()
    rows = {}
    for n, eid, aliases in exhibit_list(text, series)[0]:
        row = _plain(lines[n - 1]) if 0 < n <= len(lines) else ""
        for e in [eid] + list(aliases or ()):
            if row and row not in rows.setdefault(e, []):
                rows[e].append(row)
    return rows


def candidates(docs, cfg):
    """Every tier A / B sentence (never a table row, never a line of the draft's own exhibit list) citing at least one
    exhibit: [{tier, file, line, exhibits, sentence, act}] - `act` False when it carries no act word of any pair."""
    from .exhibit_check import exhibit_list, range_ids, text_ids
    from .exhibit_figures import units
    series = _series(cfg)
    out = []
    for tier, rel, body, _mt in docs:
        if tier not in TIERS:
            continue
        listed = exhibit_list(body or "", series)[1]
        for kind, s, line in units(body):
            if kind == "table" or line in listed:
                continue
            # as K180b: a range's inside is cited too («(Exhibits D4, D12–D17)» cites seven)
            ids = sorted({e for e, _m in text_ids(s, series=series)} | set(range_ids(s, series=series)))
            if ids:
                out.append({"tier": tier, "file": rel.replace(os.sep, "/"), "line": line, "exhibits": ids,
                            "sentence": s, "act": asserts_act(s)})
    return out, series


def scan(docs, cfg, printer=print, quiet=False):
    """Hold each candidate sentence's act to the exhibits it cites. Returns the summary result.json carries as
    «exhibit_stages»: the fires, the sentences whose exhibits could not be read (with why), the counts."""
    cands, series = candidates(docs, cfg)
    folders = list(cfg["exhibits"] or ())
    on_disk = [d for d in folders if os.path.isdir(cfg.abs(d))]
    with_act = [c for c in cands if c.pop("act")]
    out = {"folders": folders, "folders_on_disk": on_disk, "sentences": len(cands), "with_act": len(with_act),
           "files_read": 0, "quiet": 0, "quiet_at": [], "fires": [], "not_compared": []}
    if not with_act or not on_disk:
        return out
    from .exhibit_quote import exhibit_files
    ids = sorted({e for c in with_act for e in c["exhibits"]})
    files = exhibit_files(cfg, ids)
    paths = sorted({p for ps in files.values() for p in ps})
    corp = None
    if paths:
        if not quiet:
            printer("exhibits: reading %d file(s) of the %d exhibit(s) cited beside an act word" % (len(paths), len(ids)))
        from .corpus import Corpus
        corp = Corpus([], files=paths, derived_re=None, cache_dir=cfg.cache, quiet=True)
    out["files_read"] = len(paths)
    indexed = set(corp.paths) if corp is not None else set()
    nread = {d["path"] for d in (corp.not_read() if corp is not None and hasattr(corp, "not_read") else ())}
    rows_of = {}
    for _tier, rel, body, _mt in docs:
        if any(c["file"] == rel.replace(os.sep, "/") for c in with_act):
            rows_of[rel.replace(os.sep, "/")] = list_rows(cfg, rel, body, series)
    seen = {}

    def exhibit(e):
        if e not in seen:
            ps = files.get(e) or []
            rd = [p for p in ps if p in indexed]
            x = {"state": "read", "files": ps, "read": rd,
                 "pictures": any(corp.picture_pages(p) for p in rd), "ocr": any(corp.ocr_layer(p) for p in rd),
                 "untexted": len(ps) - len(rd)}
            if not ps:
                x["state"] = "no file"
            elif not rd:
                x["state"] = "not read" if any(p in nread for p in ps) else "no text"
            seen[e] = x
        return seen[e]

    for c in with_act:
        xs = {e: exhibit(e) for e in c["exhibits"]}
        rows = rows_of.get(c["file"]) or {}
        parts = []
        for e in c["exhibits"]:
            for p in xs[e]["read"]:
                parts.append(("exhibit %s (`%s`)" % (e, _rel(p, cfg.root)), corp.text_of(p)))
            for r in rows.get(e, ()):
                parts.append(("the draft's own list row of %s" % e, r))
        if not parts:
            whys = sorted({xs[e]["state"] for e in c["exhibits"]}, key=STATES.index)
            out["not_compared"].append(dict(c, why=whys[0]))
            continue
        got = fire(c["sentence"], parts)
        if not got:
            out["quiet"] += 1                           # compared: the act shown, or no stage - «file:line» kept
            out["quiet_at"].append("%s:%d" % (c["file"], c["line"]))
            continue
        for pair, f in sorted(got.items()):
            out["fires"].append(dict(c, pair=pair, act=f["act"], stage=f["stage"], stage_in=f["part"],
                                     pictures=sorted(e for e in c["exhibits"] if xs[e]["pictures"]),
                                     ocr=sorted(e for e in c["exhibits"] if xs[e]["ocr"]),
                                     unread=sorted(e for e in c["exhibits"] if xs[e]["state"] != "read"
                                                   or xs[e]["untexted"])))
    return out


def _why_counts(summary):
    n = {}
    for r in summary.get("not_compared") or ():
        n[r["why"]] = n.get(r["why"], 0) + 1
    return ", ".join("%s %d" % (k, n[k]) for k in STATES if n.get(k))


def console_lines(summary):
    """One advisory line for the console summary (none when no tier A / B sentence citing an exhibit states an act)."""
    if not summary or not summary.get("with_act"):
        return []
    if not summary.get("folders_on_disk"):
        return ["🟡 EXHIBIT STAGES, tiers A+B: %d sentence(s) citing an exhibit state an act (participated, judged, won, "
                "featured ...), but no exhibit folder is on disk (casefile.json «exhibits»: %s) - name it there and "
                "`check` reads whether each exhibit shows the act or only an invitation, a nomination or a press "
                "release." % (summary["with_act"], ", ".join(summary.get("folders") or []) or "-")]
    nc = summary.get("not_compared") or []
    why = _why_counts(summary)
    return ["🟡 EXHIBIT STAGES, tiers A+B: %d of %d sentence(s) citing an exhibit with an act word state an act their "
            "exhibits show only as an invitation, a nomination or a press release · not compared %d%s. Advisory, "
            "never the exit code; REPORT.md names each." % (len({(f["file"], f["line"], f["sentence"]) for f in summary.get("fires") or []}),
                                       summary["with_act"], len(nc), " (%s)" % why if why else "")]


def fire_text(f):
    """One fire, in one line."""
    extra = ""
    if f.get("ocr"):
        extra += " · 🟡 %s: text from an OCR layer - %s" % (", ".join(f["ocr"]), OCR_CHECK)
    if f.get("pictures"):
        extra += " · 🟡 %s: picture pages - the act may be shown in a picture" % ", ".join(f["pictures"])
    if f.get("unread"):
        extra += " · 🟡 %s: file(s) with no text this install read - the act may stand there" % ", ".join(f["unread"])
    return ("🟡 `%s:%d` · the sentence says «%s»; %s shows «%s» (%s) and no exhibit it cites (%s) states the act - is it "
            "shown elsewhere?%s" % (f["file"], f["line"], f["act"], f["stage_in"], f["stage"], WHAT[f["pair"]],
                                    ", ".join(f["exhibits"]), extra))


def report_md(summary, cap=80):
    """REPORT.md section: what is compared and what a fire can be, the counts, each fire, each sentence not compared."""
    if not summary or not summary.get("with_act"):
        return []
    md = ["## An act a sentence states that its exhibits show only as an invitation, a nomination or a press release",
          "",
          "Each sentence of a tier A / B draft that cites an exhibit and states an act - participated, judged, "
          "reviewed, presented, served; won, awarded, received; featured, covered, interviewed - is read against the "
          "text of every file of every exhibit it cites (casefile.json «exhibits») and the draft's own exhibit-list "
          "rows of those ids. It is named when they show only the stage before the act - an invitation or a request, "
          "a nomination or a shortlist, a press release - and state the act nowhere. USCIS draws this line (Policy "
          "Manual, Volume 6, Part F, Chapter 2): an invitation to judge is not judging, a nomination is not the "
          "receipt of an award, a company's own release is not published material about the person. Advisory: it "
          "never changes a verdict or the exit code. A fire may be the act shown in other words or in a picture page, "
          "another event or sense of the word, or an act that is not the person's; the word lists are closed, so an "
          "act or a stage in other words is not seen.", ""]
    if not summary.get("folders_on_disk"):
        return md + ["🟡 %d sentence(s) citing an exhibit state an act, but no exhibit folder is on disk (casefile.json "
                     "«exhibits»: %s) - nothing was compared."
                     % (summary["with_act"], ", ".join(summary.get("folders") or []) or "-"), ""]
    fires = summary.get("fires") or []
    nc = summary.get("not_compared") or []
    why = _why_counts(summary)
    md += ["Sentences citing an exhibit: %d; with an act word %d - only a stage in their exhibits %d · the act shown, "
           "no stage, or the act word negated or governing the stage %d · not compared %d%s; %d exhibit file(s) read."
           % (summary["sentences"], summary["with_act"], len({(f["file"], f["line"], f["sentence"]) for f in fires}),
              summary.get("quiet", 0), len(nc), " (%s)" % why if why else "", summary.get("files_read", 0)), ""]
    for f in fires[:cap]:
        md += ["* %s" % fire_text(f), "  > %s" % f["sentence"][:300].replace("\n", " ")]
    if len(fires) > cap:
        md += ["* … and %d more (result.json: «exhibit_stages»)" % (len(fires) - cap)]
    if nc:
        md += ["", "Not compared (no text of any cited exhibit, no list row):"]
        for r in nc[:cap]:
            md += ["* `%s:%d` · Exhibit(s) %s: %s" % (r["file"], r["line"], ", ".join(r["exhibits"]), r["why"])]
        if len(nc) > cap:
            md += ["* … and %d more" % (len(nc) - cap)]
    return md + [""]
