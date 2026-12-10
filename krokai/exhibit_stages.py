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
  served, conducted, presented, delivered, chaired, co-chaired, moderated, lectured, taught, spoke, participated,
  performed;
- nominate: the stage nominate / nominated / nomination (the list reads «nominat...»: not «nominee»), finalist,
  shortlisted; the act won, winner, awarded, received, recipient, laureate;
- press: the stage a press or news release, «for immediate release», a newswire, a media contact; the act media,
  press, reported, featured, covered, coverage, interviewed, journalist, newspaper, magazine.
A pair fires when (a) the text krokai read from the files named with each id the sentence cites - or, for the stage
only, the paper's own exhibit-list rows of those ids (a scanned request letter has no text; its list row «letter
requesting a lecturer» does) - carries a stage word that no negation in its clause takes back («failed to secure a
nomination», «yet to be nominated», «rejected for»); (b) the sentence carries an act word of the same pair that is not
negated («never won»), not counted as nothing («received 0 ...», «won no ...»), and - for nominate and press - does not
govern the stage itself («received a ... nomination» to the end of its clause, «a nomination was awarded to»); (c) the
exhibit text, its stage phrases cut out, states no act word of the pair (nor «earned» for nominate, unless it earns the
stage; nor, for invite, a completion phrase: «completed», «thank you for your review», «thanking him for reviewing», a
certificate of participation or attendance). «Thank you in advance for reviewing» is a request and stays one. 🔴 K222d:
a list row never shows the act - the caption «Reed Award: received» is the drafter's claim, not its evidence (K222c:
it made a nomination-only exhibit quiet).

Measured: on an encyclopedia set nobody tuned it on (VitaminC's train split, 370 653 claim / evidence pairs, sealed
until the rule was frozen) 218 fires, a seeded 40 read by hand - 25 right (the claim asserts what the evidence shows
only as a stage), 4 a stage of another award; on filed papers 0-2 fires a paper (3 in 618 citing sentences, 2 right).
What a fire can still be (measured, kept): another event or sense of the word; the act shown in other words («win»,
«beat out»); an act that is not the person's (a process an office carries out, told in the passive); the act shown
in a picture page or a file this install could not read (named beside the fire). What it cannot see: an act or a stage
stated in words outside the lists; an act word in the exhibit that governs the stage («you have received a
nomination» counts as the act shown); a negated act or completion in the exhibit («was not awarded», «the review was
not completed»); a file whose name carries no id. The words are read as written: an invite act word is the act even
when an invitation is its object («delivered an invited talk» is the act; «reviewed the invitation» is a false fire).
Measured faces of the frozen rule, kept until a new measurement (K222c, private record §4): a comma or a parenthesis
ends the negation and stage windows («never, even once, won»), a negation after the stage («was not extended»), a
line-wrap hyphen of a real compound («co-» + «chaired») joined into one word. The press pair never fired on a real
paper. Its job is the reader's minute: open the exhibit, see the act shown elsewhere or not at all. A quiet sentence
says why (`quiet_reason`): the act shown - with the word that showed it, where a false quiet lives - no stage word, or
the act word negated, counted as nothing or governing the stage."""
from __future__ import annotations

import os
import re
import unicodedata

from .readers import WORD_XML_EXT

TIERS = ("A", "B")
STATES = ("no file", "no text", "not read")
STATE_TEXT = {"no file": "no file named with the id",
              "no text": "file(s) with no text krokai read (empty, a picture, or a format it does not read as text)",
              "not read": "file(s) krokai could not read (REPORT.md «not read» says why)"}
WHY_SHOWN = "the act shown"
WHY_NOSTAGE = "no stage word"
WHY_NEGATED = "the act word negated, counted as nothing or governing the stage"
WHYS = (WHY_SHOWN, WHY_NOSTAGE, WHY_NEGATED)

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
WHAT = {"invite": "an invitation or a request", "nominate": "a nomination or a shortlist",
        "press": "a press release or a media contact"}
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
    awarded»). An invite act word is the act whatever its object («delivered an invited talk»)."""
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


def shown_word(pair, passage):
    """The words of the (normalised) passage that state the act of `pair` itself - an act word once its stage phrases
    are cut out, a completion phrase (invite), «earned» that does not earn the stage (nominate) - or None. 🔴 K222d:
    the word, so a quiet sentence names what quieted it (K222c: «quiet» named nothing a reader could check)."""
    rx = RX[pair]
    rest = rx["stage"].sub(" ", passage)
    m = rx["act"].search(rest) or (rx["done"] and rx["done"].search(rest))
    if m:
        return m.group(0)
    if pair == "invite":
        m = _DONE2.search(rest)
        if m:
            return m.group(0)
    if pair == "nominate":
        for m in _EARNED.finditer(passage):
            if not rx["stage"].search(_clause_after(passage, m.end())):
                return m.group(0)
    return None


def shown(pair, passage):
    """True when the (normalised) passage states the act of `pair` itself (`shown_word`)."""
    return shown_word(pair, passage) is not None


def fire(sentence, parts, rows=()):
    """{pair: {"act", "stage", "part"}} for each pair whose three conditions hold. `parts` is [(label, text)] - the
    text read from the cited exhibits: the passage is their union, a stage in any part, the act shown in none.
    🔴 K222d: `rows` [(label, text)] - the draft's own exhibit-list rows - join the STAGE search only, after the parts:
    a caption the drafter wrote never shows the act. «part» names the first part or row holding the stage."""
    s = norm(sentence)
    texts = [(lab, norm(t)) for lab, t in parts if t and t.strip()]
    staged = texts + [(lab, norm(t)) for lab, t in rows if t and t.strip()]
    out = {}
    for pair in PAIRS:
        a = acts(pair, s)
        if not a:
            continue
        hit = next(((lab, m) for lab, t in staged for m in [stage(pair, t)] if m), None)
        if hit is None or any(shown(pair, t) for _lab, t in texts):
            continue
        out[pair] = {"act": a[0], "stage": hit[1].group(0).lower(), "part": hit[0]}
    return out


def quiet_reason(sentence, parts, rows=()):
    """Why a compared sentence is quiet: {"why", "pair", "word", "part"}, or None when it fires. 🔴 K222d (K222c:
    «quiet» bundled three outcomes and named nothing). In the order a reader checks: «the act shown» - the exhibit's
    word and the part it stands in (where a false quiet lives: another event, another sense, a negated completion);
    «no stage word» - the sentence's act word, with no stage in the exhibit text or the list rows; «the act word
    negated, counted as nothing or governing the stage» - the sentence's act word."""
    if fire(sentence, parts, rows):
        return None
    s = norm(sentence)
    texts = [(lab, norm(t)) for lab, t in parts if t and t.strip()]
    staged = texts + [(lab, norm(t)) for lab, t in rows if t and t.strip()]
    found = {}
    for pair in PAIRS:
        w = RX[pair]["act"].search(s)
        if not w:
            continue
        a = acts(pair, s)
        if not a:
            found.setdefault(WHY_NEGATED, {"why": WHY_NEGATED, "pair": pair, "word": w.group(0).lower(), "part": ""})
        elif not any(stage(pair, t) for _lab, t in staged):
            found.setdefault(WHY_NOSTAGE, {"why": WHY_NOSTAGE, "pair": pair, "word": a[0], "part": ""})
        else:
            lab, sw = next(((lab, sw) for lab, t in texts for sw in [shown_word(pair, t)] if sw), ("", ""))
            found.setdefault(WHY_SHOWN, {"why": WHY_SHOWN, "pair": pair, "word": sw, "part": lab})
    return next((found[k] for k in WHYS if k in found), {"why": WHY_NEGATED, "pair": "", "word": "", "part": ""})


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


_ID_WORDS = re.compile(r"\b(?:exhibits?|exh|ex|nos?|and|see|also|through|to)\b\.?", re.I)


def ids_only(unit):
    """True when nothing but exhibit ids stands in the unit - 🔴 K222d: a .docx table cell holding one id, flattened
    into a «sentence» by the reader (K222c: 230 of the 295 units of a filed cover letter's .docx). Every token with a
    digit and the words around an id («Exhibit(s)», «Ex.», «Exh.», «No.», «and», «see») are taken out; no letter left."""
    rest = _ID_WORDS.sub(" ", re.sub(r"\S*\d\S*", " ", unit or ""))
    return not re.search(r"[^\W\d_]", rest)


def candidates(docs, cfg):
    """Every tier A / B sentence (never a table row, never a line of the draft's own exhibit list, never a unit that
    is only its ids) citing at least one exhibit: [{tier, file, line, exhibits, sentence, act}] - `act` False when it
    carries no act word of any pair."""
    from .exhibit_check import exhibit_list, range_ids, text_ids
    from .exhibit_figures import units
    series = _series(cfg)
    out = []
    for tier, rel, body, _mt in docs:
        if tier not in TIERS:
            continue
        listed = exhibit_list(body or "", series)[1]
        for kind, s, line in units(body):
            if kind == "table" or line in listed or ids_only(s):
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
    # a copy without the gate's flag - K222d: `pop` changed the caller's dicts (K222c, a panel voice)
    with_act = [{k: v for k, v in c.items() if k != "act"} for c in cands if c["act"]]
    out = {"folders": folders, "folders_on_disk": on_disk, "sentences": len(cands), "with_act": len(with_act),
           "files_read": 0, "quiet": 0, "quiet_at": [], "quiet_why": [], "fires": [], "not_compared": []}
    if not with_act or not on_disk:
        return out
    from .corpus import DEFAULT_EXT
    from .exhibit_quote import exhibit_files
    ids = sorted({e for c in with_act for e in c["exhibits"]})
    files = exhibit_files(cfg, ids)
    # 🔴 K222d: only a format krokai reads as TEXT goes to the corpus - a .png was indexed as 9 887 characters of its
    # decoded bytes and counted «read» (K222c); a picture is «no text» here, said beside the sentence it touches.
    text_ext = set(DEFAULT_EXT) | set(WORD_XML_EXT) | {".markdown"}
    paths = sorted({p for ps in files.values() for p in ps if os.path.splitext(p)[1].lower() in text_ext})
    corp = None
    if paths:
        if not quiet:
            printer("exhibits: reading %d file(s) of the %d exhibit(s) cited beside an act word" % (len(paths), len(ids)))
        from .corpus import Corpus
        corp = Corpus([], files=paths, derived_re=None, cache_dir=cfg.cache, quiet=True)
    indexed = set(corp.paths) if corp is not None else set()
    # a file krokai could not read (a kept cipher is indexed AND listed here) - its text is never used
    nread = {d["path"] for d in (corp.not_read() if corp is not None and hasattr(corp, "not_read") else ())}
    rows_of = {}
    for _tier, rel, body, _mt in docs:
        if any(c["file"] == rel.replace(os.sep, "/") for c in with_act):
            rows_of[rel.replace(os.sep, "/")] = list_rows(cfg, rel, body, series)
    seen = {}

    def exhibit(e):
        if e not in seen:
            ps = files.get(e) or []
            rd = [p for p in ps if p in indexed and p not in nread and (corp.text_of(p) or "").strip()]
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
        parts, rws = [], []
        for e in c["exhibits"]:
            for p in xs[e]["read"]:
                parts.append(("exhibit %s (`%s`)" % (e, _rel(p, cfg.root)), corp.text_of(p)))
            for r in rows.get(e, ()):
                rws.append(("the draft's own list row of %s" % e, r))
        # 🔴 K222d: what each sentence could not see, kept beside it whatever the outcome (K222c: a quiet hid an exhibit
        # with no file, the second exhibit of a sentence was named nowhere)
        gaps = {"nofile": sorted(e for e in c["exhibits"] if xs[e]["state"] == "no file"),
                "unread": sorted(e for e in c["exhibits"] if xs[e]["state"] in ("no text", "not read")
                                 or xs[e]["untexted"])}
        got = fire(c["sentence"], parts, rws)
        if not got and not parts:
            # 🔴 K222d: no text read from any cited exhibit and no list row with a stage - NOT compared, never «quiet»
            states = {e: xs[e]["state"] for e in c["exhibits"]}
            whys = sorted(set(states.values()) - {"read"}, key=STATES.index) or ["no text"]
            out["not_compared"].append(dict(c, why=whys[0], states=states))
            continue
        if not got:
            out["quiet"] += 1                           # compared and quiet: why, the word, what could not be read
            out["quiet_at"].append("%s:%d" % (c["file"], c["line"]))
            out["quiet_why"].append(dict(c, **dict(quiet_reason(c["sentence"], parts, rws), **gaps)))
            continue
        for pair, f in sorted(got.items()):
            out["fires"].append(dict(c, pair=pair, act=f["act"], stage=f["stage"], stage_in=f["part"],
                                     pictures=sorted(e for e in c["exhibits"] if xs[e]["pictures"]),
                                     ocr=sorted(e for e in c["exhibits"] if xs[e]["ocr"]), **gaps))
    out["files_read"] = len({p for x in seen.values() for p in x["read"]})     # K222d: files whose text was read
    return out


CAP = 80


def _why_counts(summary):
    n = {}
    for r in summary.get("not_compared") or ():
        n[r["why"]] = n.get(r["why"], 0) + 1
    return ", ".join("%s %d" % (k, n[k]) for k in STATES if n.get(k))


def _quiet_counts(summary):
    """«the act shown 3, no stage word 1, ...» - K222d: the quiet count by its reason."""
    n = {}
    for q in summary.get("quiet_why") or ():
        n[q.get("why")] = n.get(q.get("why"), 0) + 1
    return ", ".join("%s %d" % (k, n[k]) for k in WHYS if n.get(k))


def _places(fires):
    return {(f["file"], f["line"], f["sentence"]) for f in fires}


def _gaps_text(r):
    """«· 🟡 B-12: no file named with the id · 🟡 B-7: file(s) with no text ...» - what a sentence could not see."""
    out = ""
    if r.get("nofile"):
        out += " · 🟡 %s: %s" % (", ".join(r["nofile"]), STATE_TEXT["no file"])
    if r.get("unread"):
        out += " · 🟡 %s: file(s) with no text krokai read - the act may stand there" % ", ".join(r["unread"])
    return out


def console_lines(summary, cap=CAP):
    """One advisory line for the console summary (none when no tier A / B sentence citing an exhibit carries an act
    word). 🟡 only when a sentence is named or not compared (K222d: a clean run printed a 🟡 line)."""
    if not summary or not summary.get("with_act"):
        return []
    if not summary.get("folders_on_disk"):
        return ["🟡 EXHIBIT STAGES, tiers A+B: %d sentence(s) citing an exhibit carry an act word (participated, judged, "
                "won, featured ...), but no exhibit folder is on disk (casefile.json «exhibits»: %s) - name it there and "
                "`check` reads whether each exhibit shows the act or only an invitation, a nomination or a press "
                "release." % (summary["with_act"], ", ".join(summary.get("folders") or []) or "-")]
    fires = summary.get("fires") or []
    nc = summary.get("not_compared") or []
    why, qwhy = _why_counts(summary), _quiet_counts(summary)
    gaps = len(_places([f for f in fires if f.get("nofile") or f.get("unread") or f.get("pictures") or f.get("ocr")]))
    names = ("REPORT.md names each" if len(fires) <= cap and len(nc) <= cap
             else "REPORT.md names the first %d of each list (result.json: all)" % cap)
    return ["%sEXHIBIT STAGES, tiers A+B: %d of %d sentence(s) citing an exhibit carry an act word while the exhibit "
            "text krokai read shows only the stage before it (an invitation, a nomination or a shortlist, a press "
            "release)%s · quiet %d%s · not compared %d%s. Advisory, never the exit code; %s."
            % ("🟡 " if fires or nc else "", len(_places(fires)), summary["with_act"],
               " - %d of them rest partly on an exhibit krokai could not read or read from a picture or an OCR layer"
               % gaps if gaps else "", summary.get("quiet", 0), " (%s)" % qwhy if qwhy else "", len(nc),
               " (%s)" % why if why else "", names)]


def fire_text(f):
    """One fire, in one line: the claim's word, the stage and where it stands, what could not be read."""
    extra = _gaps_text(f)
    if f.get("ocr"):
        extra += (" · 🟡 %s: text from an OCR layer - a misread word changes the reading: read the page image"
                  % ", ".join(f["ocr"]))
    if f.get("pictures"):
        extra += " · 🟡 %s: picture pages - the act may be shown in a picture" % ", ".join(f["pictures"])
    return ("🟡 `%s:%d` · the sentence says «%s»; %s shows «%s» (%s) and no exhibit text krokai read (%s) carries an act "
            "word of the pair (closed lists) - is the act shown elsewhere?%s"
            % (f["file"], f["line"], f["act"], f["stage_in"], f["stage"], WHAT[f["pair"]], ", ".join(f["exhibits"]),
               extra))


def quiet_text(q):
    """One quiet sentence whose exhibit text showed the act - the word that showed it, where it stands."""
    return ("`%s:%d` · the sentence says «%s»; «%s» in %s (%s)%s"
            % (q["file"], q["line"], _act_word(q), q.get("word", ""), q.get("part") or "-", q.get("pair", ""),
               _gaps_text(q)))


def _act_word(q):
    m = RX[q["pair"]]["act"].search(norm(q.get("sentence", ""))) if q.get("pair") in RX else None
    return m.group(0).lower() if m else "-"


def _states_text(r):
    """«B-12: no file named with the id; B-7: file(s) with no text ...» - every cited exhibit's state (K222d: the
    first state alone hid the others)."""
    states = r.get("states") or {e: r.get("why", "") for e in r.get("exhibits") or ()}
    return "; ".join("%s: %s" % (e, STATE_TEXT.get(s, s)) for e, s in sorted(states.items()) if s != "read")


def report_md(summary, cap=CAP):
    """REPORT.md section: what is compared and what a fire can be, the counts, each fire, each quiet sentence the
    exhibit text quieted (with its word), each quiet sentence with an exhibit krokai could not read, each sentence not
    compared."""
    if not summary or not summary.get("with_act"):
        return []
    md = ["## An act a sentence states that its exhibits show only as an invitation, a nomination or a press release",
          "",
          "Each sentence of a tier A / B draft that cites an exhibit and carries an act word of three closed lists - "
          "participated, judged, reviewed, presented, served; won, awarded, received; featured, covered, interviewed - "
          "is read against the text krokai read from the files named with each id it cites (casefile.json "
          "«exhibits»); the draft's own exhibit-list rows of those ids are read for the stage only - a caption the "
          "drafter wrote is the claim, never its evidence. It is named when that text shows only the stage before "
          "the act - an invitation or a request, a nomination or a shortlist, a press release or a media contact - "
          "and carries no act word of the pair. The line it reads for is USCIS's (Policy Manual, Volume 6, Part F, "
          "Chapter 2): «The petitioner must show that the person has not only been invited to judge the work of "
          "others, but also that the person actually participated in the judging of the work of others»; a review "
          "request «accompanied by proof that the review was actually completed»; «the focus should be on the "
          "person's receipt of the awards or prizes»; «Marketing materials created for the purpose of selling the "
          "person's products or promoting the person's services are not generally considered to be published "
          "material about the person» - read the chapter as of your filing date (`krokai dates`). Advisory: it never "
          "changes a verdict or the exit code. A fire may be the act shown in other words or in a picture page, "
          "another event or sense of the word, or an act that is not the person's. Never read: a table row, a line "
          "of the draft's exhibit list, an exhibit cited in the next sentence or in a footnote, a file whose name "
          "carries no id, an act or a stage in words outside the lists.", ""]
    if not summary.get("folders_on_disk"):
        return md + ["🟡 %d sentence(s) citing an exhibit carry an act word, but no exhibit folder is on disk "
                     "(casefile.json «exhibits»: %s) - nothing was compared."
                     % (summary["with_act"], ", ".join(summary.get("folders") or []) or "-"), ""]
    fires = summary.get("fires") or []
    nc = summary.get("not_compared") or []
    qs = summary.get("quiet_why") or []
    why, qwhy = _why_counts(summary), _quiet_counts(summary)
    md += ["Sentences citing an exhibit: %d; with an act word %d - named %d · quiet %d%s · not compared %d%s; %d "
           "exhibit file(s) whose text krokai read."
           % (summary["sentences"], summary["with_act"], len(_places(fires)), summary.get("quiet", 0),
              " (%s)" % qwhy if qwhy else "", len(nc), " (%s)" % why if why else "", summary.get("files_read", 0)), ""]
    for f in fires[:cap]:
        md += ["* %s" % fire_text(f), "  > %s" % f["sentence"][:300].replace("\n", " ")]
    if len(fires) > cap:
        md += ["* … and %d more (result.json: «exhibit_stages»)" % (len(fires) - cap)]
    shown_q = [q for q in qs if q.get("why") == WHY_SHOWN]
    if shown_q:
        md += ["", "Quiet because the exhibit text carries the act - the word that did it (open the exhibit: is it "
               "this act, this event, the person's?):"]
        md += ["* %s" % quiet_text(q) for q in shown_q[:cap]]
        if len(shown_q) > cap:
            md += ["* … and %d more (result.json: «quiet_why»)" % (len(shown_q) - cap)]
    gap_q = [q for q in qs if q.get("why") != WHY_SHOWN and (q.get("nofile") or q.get("unread"))]
    if gap_q:
        md += ["", "Quiet, with an exhibit krokai could not read - the act or the stage may stand there:"]
        md += ["* `%s:%d` · %s%s" % (q["file"], q["line"], q.get("why", ""), _gaps_text(q)) for q in gap_q[:cap]]
        if len(gap_q) > cap:
            md += ["* … and %d more (result.json: «quiet_why»)" % (len(gap_q) - cap)]
    if nc:
        md += ["", "Not compared (no text krokai read from any exhibit the sentence cites, and no list row with a "
               "stage):"]
        for r in nc[:cap]:
            md += ["* `%s:%d` · %s" % (r["file"], r["line"], _states_text(r))]
        if len(nc) > cap:
            md += ["* … and %d more" % (len(nc) - cap)]
    return md + [""]
