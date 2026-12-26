# -*- coding: utf-8 -*-
"""The research protocol for one criterion of a petition: `krokai agents --petition <category> [--criterion <id>]`.

🔴 WHY THIS EXISTS. Measured on two long AI research conversations about EB-1A / O-1 / NIW criteria, read whole
(K263): both produced plausible research full of the same mistakes - a field that drifted mid-argument, a salary
compared with another occupation or year, a source the petitioner wrote treated as independent, popularity with no
figure for others in the field, impact shown only inside the employer, «national importance» borrowed from a priority
list - and both set AAO decisions in quotation marks in words the decisions do not print (checked against the PDFs,
K042). krokai has the pieces - the category data, the petition workspace, the dates and the research log, the AAO
decision kind; what an assistant lacked was the ORDER of work for one criterion and the mistakes to look for in its
own draft, so each one re-invented a protocol, usually without the log or the bank.

🔴 WHY A PRINTOUT BUILT FROM DATA, NOT A SECTION OF PROSE. Prose about commands and law drifts silently - this
repository refuses to restate its own counts for that reason. So nothing here is typed twice: the law addresses come
from `petitions/<id>.json`, the criterion ids from the ids `petition choose` accepts (`criteria.ids`), uscis.gov's
words for a non-precedent decision from `aao.LABEL`, the download command for the one address outside the category
data from the suggester `library --suggest-fetches` uses; and the self-test parses every command line printed here
with krokai's own parser, for every category and every criterion.

🔴 NO EXAMPLES AND NO LAW WORDS. An example quoted from memory is exactly the fabrication krokai exists to catch, and a
law sentence printed here would be a second home for it beside the bank (whose entries are SLICED from the user's own
copy). The mistakes are questions in krokai's own words. `GENERAL`'s addresses were read off downloaded copies: eCFR
title 8 as of 2026-12-08, its sentence on eligibility at filing `krokai quote` VERIFIED (K267); its sentence on
translations in the same copy, VERIFIED the same way (K439g3).

🔴 ONE BLOCK OF PUBLISHER FACTS, AS DATED DATA (K382e3, design K382b D16). A criterion that compares two figures (the
salary) gets, first, `petitions/_sources-<kind>.json`: where a person saves each publisher's file and the mistakes
measured so far. Those are facts about publishers that change - a link, a survey period, a tax law - so each line
carries the pages it rests on and the day each was read, and lives in data beside the category files, never here and
never in salary.py (D13); no sentence of it reaches a comparison view (D11). Law addresses in it are listed in its
«law», and the self-test holds every address the block prints to that list.
"""

import io
import json
import os
import re

from . import aao
from . import aao_index
from . import criteria
from . import petitions

__all__ = ["GENERAL", "REVIEW", "SOURCES", "render", "cli_protocol", "sources", "sources_lines", "sources_problems"]

# Law every petition rests on beyond its category: (label, address, the source to download it from). 🔴 K439g3 (K439f
# D8): the rule on translations joins it - a criterion's evidence in another language (a certificate, an article, a
# society's rules) is filed with a translation, and the printout named no rule for it; the published-material panel
# asked for it (K439f W-P7) beside the criterion's own «any necessary translation». One source, one download line
GENERAL = (("Eligibility at filing", "8 C.F.R. § 103.2(b)(1)", "8 C.F.R. part 103"),
           ("Full translations", "8 C.F.R. § 103.2(b)(3)", "8 C.F.R. part 103"))

# The mistakes to look for in one's own draft: (key, name, the question, which categories it applies to).
# «all» = every category; «prongs» = a category whose data carries prongs (the national interest waiver).
REVIEW = (
    ("field", "Field drift", "Is the field named here - of the awards, the judging, the publications, the salary "
     "comparison - the field every other section names, not widened, narrowed or renamed mid-argument?", "all"),
    # 🔴 K439g3 (K439f D9): worded for any figure - the published-material panel's three voices read SOC codes and pay
    # parts asked of a criterion that compares outlets' audiences; a salary is one case of it, named after the rest
    ("comparator", "Comparator mismatch", "Is every figure set beside the same figure for others - the same measure, "
     "for the same period and place, in the same unit or currency, against more than an average, from a source that "
     "is not user-reported? A salary also: the same occupation (its SOC code), the same rate and pay parts - bank each "
     "side with `krokai facts add --side own|benchmark`, cite each side right after its figure - `krokai check` sets "
     "the sides side by side.", "all"),
    ("self-serving", "A self-serving source", "Is any source written, paid for or controlled by the petitioner - an "
     "own site or press release, a count from the petitioner's own account - offered as independent?", "all"),
    ("popularity", "Popularity without a comparator", "Does every count - stars, downloads, citations, views, "
     "followers - stand beside the same count for others in the field?", "all"),
    ("employer", "Impact inside the employer only", "Is the effect of the work shown beyond the employer and its own "
     "clients?", "all"),
    ("event", "The event in place of the achievement", "Does an invitation, a nomination or a press release stand in "
     "for the award, the judging or the publication itself?", "all"),
    ("letters", "Letters as the cornerstone", "Does a claim rest on a letter alone where a document could show it, "
     "and do two letters share the same sentences?", "all"),
    ("after-filing", "Facts that came after filing", "Does every fact the section relies on exist on the day the "
     "petition is filed - no award still to be announced, no article still to be published, no later achievement "
     "in an answer to a request for evidence? Read %s in your own copy." % GENERAL[0][1], "all"),
    ("importance", "National importance borrowed", "Is national importance shown for this endeavor - not borrowed "
     "from a government priority list or from the importance of a whole sector?", "prongs"),
    # 🔴 K439z2 (K439z D8): a draft could cite a federal district court's decision as if it bound USCIS everywhere -
    # the AAO answers that it is not bound to follow one (APR162026_03B2203 p.11; JUN052026_01B2203 in a footnote);
    # the line named the AAO's own non-precedent decisions only
    ("precedent", "A decision cited as binding", "Is any AAO non-precedent decision cited as a precedent, or as if it "
     "bound the officer - or a federal district court's decision as if it bound USCIS beyond its own case?", "all"),
    # 🔴 K439z2 (K439z D8): an AAO decision can print another paragraph than the regulation gives the criterion - one
    # wrote (h)(3)(x) for the salary criterion (MAR252026_01B2203, K439x4) - and a draft that copies it cites the wrong
    # paragraph under a right-looking address
    ("paragraph", "A paragraph copied", "Is each criterion cited by the paragraph the regulation itself gives it - "
     "read in your own copy - never by one copied from an AAO decision or another draft, which can name another?",
     "all"),
    ("law-words", "Law words not from the bank", "Is every sentence of law in this section a banked quotation? "
     "`krokai coverage` names the paraphrases.", "all"),
)


def _applies(cat, scope):
    return scope == "all" or (scope == "prongs" and bool(cat.get("prongs")))


# 🔴 K382e3 (design K382b D16): measured in K382a-K382d, agents read a BLS HTML table as the whole table (it leaves out
# percentile wages), an Indian assessment year as the income's year, a net or CTC figure as gross, «Rs.» as India's
# rupee wherever it stands, a July-June survey period as a calendar year - and none of it stood where an agent reads
# before it works: the salary criterion's printout (44 lines on eb1a) named no source and put its one comparator
# question at character 2 915, past the ~2 000 an agent's tool shows (ledger E-1574). The block comes first and must
# end inside those 2 000 characters (a self-test counts Windows line ends too); the archive route K382e2 built
# (`evidence derive --kind unpacked`) is printed in it as ready commands.
SOURCES = "_sources-%s.json"
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}$")
_URL = re.compile(r"https?://\S+$")


def _crit(cat, crit_id):
    return next((c for c in cat.get("criteria") or () if isinstance(c, dict) and c.get("id") == crit_id), None)


def sources_path(kind, folder=None):
    """The sources file of a `compares` kind in the shipped `petitions/` folder - the package's own copy or the
    clone's (`petitions.directory`), never a path beside the caller (ledger E-1594)."""
    return os.path.join(folder or petitions.directory(), SOURCES % kind)


def sources_problems(data, kind=None):
    """What is wrong with a sources file's shape, in plain words - an empty list when it is sound."""
    if not isinstance(data, dict):
        return ["not a JSON object"]
    bad = []
    if kind and data.get("compares") != kind:
        bad.append("«compares» is %r, not %r" % (data.get("compares"), kind))
    for key in ("title", "heading"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            bad.append("no «%s»" % key)
    if not isinstance(data.get("law"), list) or not all(isinstance(a, str) and a.strip() for a in data["law"]):
        bad.append("«law» is not a list of addresses")
    lines = data.get("lines")
    if not isinstance(lines, list) or not lines:
        return bad + ["no «lines»"]
    for i, ln in enumerate(lines, 1):
        if not isinstance(ln, dict) or not isinstance(ln.get("say"), str) or not ln["say"].strip():
            bad.append("line %d: no «say»" % i)
            continue
        where = "line %d (%s)" % (i, ln.get("id") or "no id")
        pages = ln.get("pages")
        if not isinstance(pages, list) or not pages:
            bad.append("%s: no page it rests on" % where)
        elif not all(isinstance(p, dict) and _URL.match(str(p.get("url") or "")) and _DAY.match(str(p.get("read") or ""))
                     for p in pages):
            bad.append("%s: a page with no address or no day read" % where)
        run = ln.get("run", [])
        if not isinstance(run, list) or not all(isinstance(c, str) and c.startswith("krokai ") for c in run):
            bad.append("%s: «run» holds something that is not a krokai command" % where)
    return bad


def sources(kind, folder=None):
    """The sources data of a `compares` kind, or None when krokai ships none for it. ValueError on a file that cannot
    be read or whose shape `sources_problems` rejects."""
    p = sources_path(kind, folder)
    if not os.path.isfile(p):
        return None
    try:
        with io.open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as e:
        raise ValueError("%s could not be read (%s)" % (SOURCES % kind, e))
    bad = sources_problems(data, kind)
    if bad:
        raise ValueError("%s is malformed: %s" % (SOURCES % kind, "; ".join(bad)))
    return data


def sources_lines(cat, crit_id, folder=None):
    """The block `protocol_text` prints first for a criterion whose category data says "compares", or []: a heading
    naming the criterion, then each publisher fact, its ready commands under it, and the pages it rests on with the
    day each was read. Help text - never a verdict, never the exit code."""
    crit = _crit(cat, crit_id)
    kind = (crit or {}).get("compares")
    if not kind:
        return []
    try:
        data = sources(kind, folder)
    except ValueError as e:
        return ["%s sources for %s: 🔴 %s" % (kind, crit_id, e)]
    if not data:
        return []
    out = ["%s for %s - %s: %s" % (data["title"], crit_id, crit.get("label") or crit_id, data["heading"])]
    for ln in data["lines"]:
        days = {}
        for p in ln["pages"]:
            days.setdefault(p["read"], []).append(p["url"])
        out.append("- %s" % ln["say"])
        out.extend("  %s" % c for c in ln.get("run") or ())
        out.append("  %s" % "; ".join("read %s: %s" % (d, ", ".join(us)) for d, us in sorted(days.items())))
    return out


def _download(source):
    """krokai's own download suggestion for a source no category file names (the suggester `library` uses), or
    None: `(command, note)` - the note says when the command needs a date filled in first."""
    from .citations import available_packs, load_packs
    from .suggest import suggest_for_key
    packs = load_packs(available_packs())
    ks = sorted(k for k in packs.keys([source]) if k and k[0] != "matter")
    sug = suggest_for_key(ks[0]) if ks else None
    if sug is None or not sug.command:
        return None
    note = ("replace {DATE} first - see SITE-ACCESS.md, or `krokai doctor --probe-sites`"
            if sug.caveat == "requires_date" else None)
    return sug.command, note


def render(cat, cid=None, field=None):
    """The protocol as lines. `cid` one of `criteria.ids(cat)`, or None for the category with a `<criterion>` slot.
    K439z4 (K439z D4): `field` - casefile.json «field», the team's statement of the field of endeavor - printed in the
    generic «Field drift» line when set; never a word search for it across sections (a synonym is not drift, and a
    count would read as a score).
    🔴 K439c5 (K439b D8): a criterion whose data carries `protocol` prints its own reading list (step 2), the passages
    to bank as entries of their own (step 4), its own mistakes FIRST in step 7 and its own stop rule in step 9; a
    criterion with evidence slots banks its facts BEFORE it declares the section (step 3 - `petition choose` takes the
    fact ids, so an agent that chose first chose on exhibits alone). The words are the category file's, never typed
    here; the generic steps stand for every criterion."""
    ids = criteria.ids(cat)
    one = next((t for t in ids if t[0] == cid), None) if cid else None
    c, crit = cat["id"], (cid or "<criterion>")
    # K439c6: the one-time route («threshold») carries its own block too - its data is `threshold.one_time`; K439z2:
    # step two and comparable evidence too, on their group's first entry (`petitions.protocol_holders`, one walk)
    pro = petitions.protocol_of(cat, cid) if one else {}
    if one:
        from .slots import slots_of
        slotted = bool(slots_of(cat, cid))
    else:
        slotted = False
    out = []
    if one:
        out.append("Research protocol for one criterion - %s (%s): %s, %s"
                   % (cat["title"], cat["form"], one[2], ", ".join(one[3]) or "no address"))
    else:
        out.append("Research protocol - %s (%s). Work ONE criterion at a time; its own printout:" % (cat["title"],
                                                                                                   cat["form"]))
        out.append("    krokai agents --petition %s --criterion <criterion>" % c)
        out.append("  Criteria - the ids `krokai petition choose` takes:")
        for i, _g, lab, addrs in ids:
            out.append("    %-24s %s - %s" % (i, lab, ", ".join(addrs) or "no address"))
    out.append("Built from krokai's category data (petitions/%s.json, its addresses read on %s): addresses, never the "
               "law's words - read those in your own copies. krokai's self-test parses every command below."
               % (c, (cat.get("read") or {}).get("on", "?")))
    out.append("")
    out.append("1. Know your dates first: a model's memory of the law is older than any file on disk.")
    out.append("    krokai dates")
    out.append("2. The law on disk, every address checked against your own copies (and what to download):")
    out.append("    krokai library --category %s" % c)
    out.append("    krokai library --category %s --suggest-fetches" % c)
    out.append("  The category rests on: %s." % " · ".join(cat["fetch"]))
    if one:
        out.append("  For this criterion read: %s." % "; ".join(one[3]))
        if one[1] == "criteria":
            guide = [(it.get("label"), it.get("address")) for it in (cat.get("threshold") or {}).get("guide") or ()]
            if guide:
                out.append("  With it: %s." % "; ".join("%s (%s)" % (a, l) for l, a in guide))
        if pro.get("read"):
            out.append("  Its research reads also: %s." % "; ".join("%s (%s)" % (it["address"], it["label"])
                                                                    for it in pro["read"]))
    for src in sorted({s for _l, _a, s in GENERAL}, key=[s for _l, _a, s in GENERAL].index):   # K439g3: by source
        out.append("  Every petition also rests on %s, in %s:" % (" and ".join(
            "%s (%s)" % (addr, lab) for lab, addr, s in GENERAL if s == src), src))
        dl = _download(src)
        if dl:
            out.append("    %s" % dl[0])
            if dl[1]:
                out.append("  (%s)" % dl[1])
    if slotted:
        out.append("3. Bank each slot's facts FIRST - the commands above, each prints its fact id - then declare the "
                   "section that argues it on those fact ids and the exhibits they come from - `init` once per "
                   "petition:")
    else:
        out.append("3. Declare the section that argues it, on evidence the matter holds (exhibit or fact ids) - `init` "
                   "once per petition:")
    out.append("    krokai petition init %s" % c)
    out.append("    krokai petition choose %s --evidence <exhibit or fact ids> --section <section file>" % crit)
    out.append("4. The rule's words come from the bank, never from memory. Status prints the banked words, or a ready "
               "`krokai bank add` line that slices them from your copy - run it:")
    out.append("    krokai petition status %s" % crit)
    if pro.get("bank"):
        out.append("  Bank each as an entry of its own, sliced from your copy: %s." % "; ".join(pro["bank"]))
    out.append("5. Search for the law and decisions, and log every search - an empty one too: «nothing new» is a "
               "finding. Log the law searched, never the client's facts. A page that did not open is not «not "
               "found»: write its error, try another tool.")
    out.append('    krokai research add "<what you searched>" --where "<site or tool>" --found "<what you found, or '
               'nothing new>" --topic "%s %s"' % (c, crit))
    found = aao_index.CATEGORY_FOLDER.get(c) in aao_index.FOLDER_CATEGORY
    out.append("6. AAO decisions: find the file ids %son uscis.gov's «AAO Decisions» pages (the PDF's name is its id), "
               "download each, and quote only what krokai reads in the file - its text is an OCR layer, so check a "
               "digit or a name against the page image:" % (
                   "in krokai's index (decisions whose row names the criterion) and, for what it lacks, " if found
                   else ""))
    if found:
        out.append("    krokai aao find %s %s" % (c, crit))
        # K439c5 (K439b D8 c): the index's row is a model's reading of what a decision discusses - it names a criterion
        # the AAO reserved too, and how many rows a search returns says nothing about how such petitions fare.
        # 🔴 K439g3 (K439f D12, 4 voices of 4): the caveat named only the months after the index's end - yet it holds no
        # row for some months inside its span (`aao find` only counted the older ones), and four sampled months held 17
        # of uscis.gov's 405 (`aao_index.LATER`)
        out.append("  A row says the decision discusses the criterion - never how the AAO decided it (a decision may "
                   "reserve it); read the decision itself. The number of rows is no statistic, and the index is not "
                   "every decision: it holds no row for some months and none after it ends, and a month it holds may "
                   "hold only part of uscis.gov's list - `aao find` names those months and prints a measurement; the "
                   "rest is on uscis.gov only.")
    out.append("    krokai fetch-aao <ID>")
    out.append('    krokai quote "<the sentence>"')
    out.append("  Cite each as a NON-PRECEDENT decision, never as a precedent - %s (%s)"
               % (aao.LABEL, aao.LABEL_SOURCE))
    out.append("7. Review your own draft - the mistakes to look for:")
    if pro.get("review"):
        out.append("  This criterion's own (krokai's category data):")
        for name, q in pro["review"]:
            out.append("  - %s: %s" % (name, q))
        out.append("  Every criterion's:")
    # 🔴 K439r2 (K439q2 D9): a generic line a criterion's own subject contradicts is left out by its data («leave_out»,
    # REVIEW keys) and named once - the role criterion printed «Impact inside the employer only» though a role inside
    # the organization is its subject (agents --petition eb1a --criterion leading-role at f392be4)
    left = set(pro.get("leave_out") or ())
    for _k, name, q, scope in REVIEW:
        if _applies(cat, scope) and _k not in left:
            if _k == "field" and field:
                q += " The field the team states for this matter (casefile.json «field»): «%s»." % field
            out.append("  - %s: %s" % (name, q))
    gone = [name for _k, name, _q, scope in REVIEW if _k in left and _applies(cat, scope)]
    if gone:
        out.append("  Left out for this criterion by krokai's category data: %s." % "; ".join(gone))
    # K439e3 (K439d D8): a criterion's research reads the Policy Manual's own list of updates too - a chapter USCIS
    # changed after the copy on disk (the membership panel's voices asked for it; every category cites a chapter)
    out.append("8. Check the section - with `--aao` when it cites AAO decisions, uscis.gov is asked whether each is "
               "at its address; with `--pm-history`, USCIS's list of Policy Manual updates is read and the updates to "
               "the chapters it cites dated after your copy are listed - then say what it argues now:")
    out.append("    krokai check")
    out.append("    krokai check --aao")
    out.append("    krokai check --pm-history")
    out.append("    krokai coverage <section file>")
    out.append("    krokai petition confirm <section file>")
    out.append("9. Stop researching this criterion when its rule's words are banked (`petition status` prints them, "
               "not a `bank add` line), every element the section argues rests on evidence the matter holds, and "
               "your last search found nothing the log does not already hold - log that search too.")
    if pro.get("stop"):
        out.append("  For this criterion also: %s" % pro["stop"])
    out.append("  Stop drafting and hand the gap to the attorney - never write around it - when a banked rule reads "
               "against the argument (`krokai coverage` names it), an element has no evidence in the matter, or a "
               "source cannot be quoted from a file on disk.")
    return out


def _list():
    print("Petition categories - `krokai agents --petition <id>` prints the research protocol, `--criterion <id>` "
          "the protocol for one criterion:")
    for cid in petitions.available():
        try:
            cat = petitions.load(cid)
        except ValueError as e:
            print("  %-10s 🔴 %s" % (cid, e))
            continue
        print("  %-10s %-6s %s" % (cid, cat["form"], cat["title"]))


def cli_protocol(pet, crit):
    """`krokai agents --petition [<category>] [--criterion <id>]`: 0 printed, 2 refused (nothing printed but why)."""
    if pet is None:
        print("--criterion needs --petition <category>: `krokai agents --petition` lists them")
        return 2
    if not pet:
        _list()
        return 0
    try:
        cat = petitions.load(pet)
        ids = criteria.ids(cat)
    except ValueError as e:
        print(str(e))
        return 2
    if crit and crit not in [t[0] for t in ids]:
        print("no criterion %r in %s - its ids: %s" % (crit, pet, ", ".join(t[0] for t in ids)))
        return 2
    for line in protocol_text(cat, crit or None, field=stated_field()):
        print(line)
    return 0


def stated_field(start=None):
    """K439z4 (K439z D4): casefile.json «field» of the matter `agents` runs in (this folder or a parent) - the team's
    own words for the field of endeavor, a statement krokai never computes; None outside a matter, unset or
    unreadable (the protocol then prints as it does without a matter)."""
    from . import config
    try:
        cfg = config.load(start, required=False)
    except (OSError, ValueError):
        return None
    v = cfg.get("field") if cfg is not None else None
    return v.strip() if isinstance(v, str) and v.strip() else None


def protocol_text(cat, crit=None, field=None):
    """The lines `agents --petition <category> [--criterion <id>]` prints. 🔴 K377 (C8): the criterion's evidence slots
    come FIRST - K376 printed them after the protocol, at character 5 468 of 7 563, and an agent's tool shows the first
    ~2 000 characters of an output (ledger E-1574); a selftest pin holds every slot's command inside them. K382e3: a
    criterion that compares two figures prints its publisher sources block first (D16). K439u2-b (K439u2 P1): such a
    criterion's slots (the own side's record) print after that block and a blank line - measured at 3aec34e, eb1a's
    block alone is 1 972 characters (1 987 with Windows line ends); a pin holds each slot command inside the 2 000
    characters after it, and `petition status` prints the empty anchor's command."""
    out = []
    if crit:
        from .slots import protocol_lines
        slot_lines, src = protocol_lines(cat, crit), sources_lines(cat, crit)
        out += (src + [""] + slot_lines) if src and slot_lines else (slot_lines + src)
        if out:
            out.append("")
    return out + render(cat, crit, field)
