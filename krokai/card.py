# -*- coding: utf-8 -*-
"""`krokai card` - the client data card: each field of the client's data with every occurrence the matter holds, side
by side, the relation of each pair named. krokai chooses no value (K391c, 2026-12-17; the design: K391b D1-D18).

THE PROBLEM (K391 part 1, measured on a synthetic matter). A matter held the client's identity in several places and
compared none of them: the questionnaire's answers, the slices the fact bank holds, the filled forms. `check` holds a
draft sentence to ONE slice, so a CV's «September 2015» and an employer letter's «September 1, 2016» stood in the bank
unnamed, and a passport's IVANOV beside a diploma translation's IVANOFF passed unseen.

WHAT IT READS. The questionnaire's answers to the questions the intake kit marks «card» - asserted: the client's words,
with the session that gave them - and the fact bank's entries bound to a card field by `facts add --card`: a span
inside an exhibit's slice, re-read from the slice on every run (cardfields.py). Nothing is stored: the card is
computed every time (D1) - a stored copy would be a second home of the client's personal data, one an agent could edit.

WHAT IT SAYS. Per field, every occurrence in a fixed order - the answers first, then the facts by id, never by how
many agree (D7: agreement is not corroboration) - and the relation of each pair: same; same-after-case; compatible
(dates whose intervals overlap: «2015-09» and «September 2015»); differs; leading-zeros (numbers); depends-on-reading
(a numeric date whose day and month could swap - D5 reads one only when a part is over 12); cross-script (never
compared: krokai has no transliteration table, D6); not-compared (words that are no date krokai reads, a two-digit
year, «present»). A picture exhibit is coverage: krokai read no value from it (D4). The name key, `namekey/1`, is NFC +
case folding + whitespace, and nothing else: a diacritic, a hyphen or an apostrophe is the spelling (José is not Jose
on a form), and it lives here, not in `normalize` - a quotation rule that moves must not move a name (D5).

WHAT IT NEVER DOES. Choose a value, name one canonical, transliterate, split a full name, or let a difference move the
exit code or `close --filing` (D10): a red there is what would make an agent «correct» a source or an answer until the
line goes away. The exit codes are krokai's contract: 0 compared; 1 a binding krokai cannot trust - a field the card
does not know, a span off its slice, a slice gone from its file, a fact sliced from bytes other than the evidence
record's (stale); 2 nothing to compare; 3 a bound file could not be read; 4 a bound exhibit file is gone. FILLED FORMS
(K391d, `--forms <dir>`, cardforms.py): a form's box joins its field only through krokai's map of that form and
edition; a form with no map is «not compared» (4), a mapped box the two PDF engines read differently is not read (3), a
map krokai cannot load is its own defect (1). The employer and address relations and an acknowledgement of a
difference wait (K391 part 2). WHOSE FORM (K396e, design K396b2 D5 / D8): a form's boxes belong to the person its map and
its folder name (cardforms.read) - a spouse's I-765 under forms/spouse/ is set beside the spouse's answers, never the
client's; a field whose only occurrences are forms that agree is FORMS ONLY - never «in agreement», never counted as
compared: the forms agreeing with each other check nothing a person said or a document shows.

PERSONS (K396c, design K396b D1-D4). A concurrent EB filing hands USCIS an I-485 for the principal and for the spouse
and each child, and the principal's own forms carry their names and dates of birth too. Each occurrence belongs to one
person (cardfields: client, spouse, child-<n>) - the kit's family items name theirs, a bank line «Card person: <key>»
(`facts add --card-person`) names a slice's, no line is the client - and a pair is made only inside one person: the card
groups by (person, field), so the spouse's date of birth is never held against the client's. A matter with only the
client prints and serialises exactly as before; with several, `--json` is schema 2, the console prints one TO READ FIRST
list across persons inside the first 2 000 characters (a harness shows an agent that much), then a section per person."""
from __future__ import annotations

import calendar
import datetime
import hashlib
import io
import os
import re
import unicodedata

from . import cardfields as CF
from . import cardforms as CFM
from . import evidence as E
from . import questionnaire as Q
from . import translations as T
from .exhibit_check import name_id
from .factbank import read_bank
from .facts import _DATE_RES, _YEAR_RE, _date_of, _slice_state
from .readers import IMAGE_EXT

SCHEMA = 1
SCHEMA_PERSONS = 2              # K396c: several persons - «persons», «person» on every occurrence and field row
NAMEKEY = "namekey/1"
CAP = 20
DIGEST = 10                     # K396c: the TO READ FIRST lines across persons (each line at most LINE characters)
LINE = 120
AGREE = ("same", "compatible")
READ = ("differs", "depends-on-reading", "leading-zeros", "same-after-case")
SIDE = ("cross-script", "not-compared")
RELATIONS = AGREE + READ + SIDE
HEAD = ("krokai chose no value - a person decides which is right.",
        "Do not rewrite a source or an answer to make a line go: slice a document (`krokai facts add ... --card "
        "<field> --card-from <words>`) or ask the client.",
        "A listing for a person - not a source to cite, not a form-filling sheet; a person fills the forms.")
TOKENS = ("present", "unknown")


# ================================================================================================= values
def namekey(s):
    """namekey/1: Unicode NFC, case folded, whitespace collapsed - nothing else."""
    return " ".join(unicodedata.normalize("NFC", s or "").casefold().split())


def _plain(s):
    return " ".join(unicodedata.normalize("NFC", s or "").split())


def scripts(s):
    """The scripts of the letters of `s`, from their Unicode names (LATIN, CYRILLIC, GREEK ...)."""
    out = set()
    for ch in s or "":
        if ch.isalpha():
            try:
                out.add(unicodedata.name(ch).split(" ")[0])
            except ValueError:
                out.add("UNNAMED")
    return out


def _valid(y, m, d=None):
    try:
        datetime.date(y, m, d or 1)
        return True
    except ValueError:
        return False


def doc_readings(words):
    """A document's date words as (y,) / (y, m) / (y, m, d) readings - [] when they are no date krokai reads, or a
    two-digit year (listed raw, never compared). A numeric day and month that could swap give both readings. The
    shapes are `facts`' own (K391b D12: the card adds no date parser where one exists)."""
    s = " ".join((words or "").split()).strip(" ,.;:")
    for rx in _DATE_RES:
        m = rx.fullmatch(s)
        if not m:
            continue
        g = m.groupdict()
        if len(g.get("y") or "") != 4:
            return []
        y = int(g["y"])
        if g.get("mon") is not None:
            got = _date_of(m)
            if not got or not _valid(*got):
                return []
            return [tuple(x for x in got if x is not None)]
        if g.get("d") is None:                                        # 01/2020
            return [(y, int(g["m"]))] if 1 <= int(g["m"]) <= 12 else []
        if s[:4].isdigit() and s[4:5] == "-":                          # 2020-01-05: the year first, one reading
            mo, d = int(g["m"]), int(g["d"])
            return [(y, mo, d)] if _valid(y, mo, d) else []
        out = []
        for mo, d in ((int(g["m"]), int(g["d"])), (int(g["d"]), int(g["m"]))):
            if 1 <= mo <= 12 and _valid(y, mo, d) and (y, mo, d) not in out:
                out.append((y, mo, d))
        return out
    return [(int(s),)] if _YEAR_RE.fullmatch(s) else []


def answer_readings(text):
    """The questionnaire's date (YYYY, YYYY-MM, YYYY-MM-DD - `questionnaire._date`) as one reading; [] for a token
    («present», «unknown») or a date it does not read."""
    t = (text or "").strip()
    if Q._word(t) in TOKENS:
        return []
    got, _why = Q._date(t)
    return [got] if got else []


def _interval(t):
    y, m, d = (tuple(t) + (None, None))[:3]
    if m is None:
        return datetime.date(y, 1, 1), datetime.date(y, 12, 31)
    if d is None:
        return datetime.date(y, m, 1), datetime.date(y, m, calendar.monthrange(y, m)[1])
    return datetime.date(y, m, d), datetime.date(y, m, d)


def _numkey(s):
    return re.sub(r"[^0-9A-Za-z]", "", s or "").upper()


def relation(kind, a, b):
    """The one relation of two occurrences of a field (RELATIONS) - a name, never a verdict on which is right."""
    if kind == "date":
        ra, rb = a.get("readings") or [], b.get("readings") or []
        if not ra or not rb:
            return "not-compared"
        got = set()
        for p in ra:
            for q in rb:
                ia, ib = _interval(p), _interval(q)
                got.add("same" if ia == ib else "compatible" if ia[0] <= ib[1] and ib[0] <= ia[1] else "differs")
        if got == {"same"}:
            return "same"
        if got <= {"same", "compatible"}:
            return "compatible"
        return "differs" if got == {"differs"} else "depends-on-reading"
    if kind == "number":
        ka, kb = _numkey(a["raw"]), _numkey(b["raw"])
        if not ka or not kb:
            return "not-compared"
        if ka == kb:
            return "same"
        return "leading-zeros" if ka.lstrip("0") == kb.lstrip("0") else "differs"
    pa, pb = _plain(a["raw"]), _plain(b["raw"])
    if not pa or not pb:
        return "not-compared"
    if pa == pb:
        return "same"
    sa, sb = scripts(pa), scripts(pb)
    if sa and sb and sa != sb:
        return "cross-script"
    return "same-after-case" if namekey(pa) == namekey(pb) else "differs"


# ================================================================================================= inputs
def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _rel(p, root):
    return Q._rel(p, root)


def _kit_cards(kit, defects):
    """({question id: (field, person)}, {(group, field id): (field, numbered person or None)}) - the kit's card keys,
    each checked against the registry. K396c (D4): a family item carries «person» (spouse); a block whose entries are
    numbered persons (the child block, «person»: child) gives each entry's answers to that entry's person - child-2's
    name is name-native of child-2, never a field of the client. The vocabulary itself is `kit_problems`'s."""
    singles, groups = {}, {}
    for s in kit.get("sections") or ():
        for it in s.get("items") or ():
            if "group" in it:
                fam = it.get("person")
                for f in it.get("fields") or ():
                    if "card" not in f:
                        continue
                    if fam is not None:
                        if CF.GROUP.get(f["card"], "") is not None:
                            defects.append({"what": "kit", "line": "the intake kit gives %s-N-%s the card field «%s» - "
                                            "an entry of the %s block is a person of its own and takes that person's "
                                            "single fields" % (it["group"], f["id"], f["card"], it["group"])})
                        else:
                            groups[(it["group"], f["id"])] = (f["card"], fam)
                    elif CF.GROUP.get(f["card"]) != it["group"]:
                        defects.append({"what": "kit", "line": "the intake kit gives %s-N-%s the card field «%s», "
                                        "not one of the %s block" % (it["group"], f["id"], f["card"], it["group"])})
                    else:
                        groups[(it["group"], f["id"])] = (f["card"], None)
            elif "card" in it:
                if it["card"] not in CF.KIND or CF.GROUP[it["card"]] is not None:
                    defects.append({"what": "kit", "line": "the intake kit gives %s the card field «%s», no single "
                                    "field of the card" % (it.get("id"), it["card"])})
                else:
                    singles[it["id"]] = (it["card"], it.get("person") or "client")
    return singles, groups


def _said(ans, sessions):
    """Who an answer came from, in the session lines' own words (K391b D4: the typist named when not the client)."""
    out = []
    for sid in ans.get("by") or ():
        s = sessions.get(sid) or {}
        typed, spoke = Q._word(s.get("typed")), Q._word(s.get("spoke"))
        w = "session %s" % sid if typed in ("client", "") else "typed by %s, session %s" % (typed, sid)
        if spoke and spoke != "client":
            w += ", spoken by %s" % spoke
        if s.get("language"):
            w += ", language %s" % Q._word(s["language"])
        out.append(w)
    return "; ".join(out) or "no session named on its «by:» line"


def _answers(cfg, kit, defects, unread):
    """Asserted occurrences, in the file's order, and the questionnaire's input line."""
    p = Q._path(cfg, None)
    rel = _rel(p, cfg.root)
    if not os.path.isfile(p):
        return [], {"file": rel, "present": False}, {}
    try:
        with open(p, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        unread.append({"file": rel, "line": "the questionnaire %s could not be read (%s)" % (rel, type(exc).__name__)})
        return [], {"file": rel, "present": True}, {}
    parsed = Q.parse(raw.decode("utf-8-sig", errors="replace"))
    singles, groups = _kit_cards(kit, defects)
    out, others = [], {}
    for qid, ans in parsed["answers"].items():
        text = (ans.get("text") or "").strip()
        if qid in singles:
            fid = base = singles[qid][0]
            person = singles[qid][1]
        else:
            m = Q._ENTRY.match(qid)
            base, fam = groups.get((m.group(1), m.group(3))) or (None, None) if m else (None, None)
            if not base:
                continue
            if fam:                                     # K396c: child-2-name -> name-native of the person child-2
                fid, person = base, "%s-%d" % (fam, int(m.group(2)))
                if not CF.parse_person(person):
                    if text:
                        defects.append({"what": "entry", "line": "the questionnaire's answer %s names %s entry %s - "
                                        "entries count from 1 to 99" % (qid, m.group(1), m.group(2))})
                    continue
            else:
                fid, person = "%s-%s-%s" % (m.group(1), int(m.group(2)), base[len(m.group(1)) + 1:]), "client"
        if not text:
            continue
        o = {"id": "answer:%s" % qid, "person": person, "field": fid, "base": base, "kind": CF.KIND[base],
             "how": "asserted", "raw": text, "source": {"answer": qid, "line": ans.get("line"),
                                                        "by": ans.get("by") or [], "said": _said(ans, parsed["sessions"])}}
        if o["kind"] == "date":
            o["readings"] = answer_readings(text)
        out.append(o)
        if base == "name-other":
            others[person] = o
    return out, {"file": rel, "present": True, "sha256": hashlib.sha256(raw).hexdigest()}, others


def _via(e, live, root):
    """How a sliced occurrence reached the matter when it is a translation (K391b D7: one witness, several files) - the
    leaf's one wording (K378g, K378b D13: its original, its certificate's record state, what a person stated)."""
    rec = live.get(E._key(e["file"], root)) if live and e.get("file") else None
    if rec and rec.get("event") == "derive" and rec.get("kind") == "translation":
        return T.fact_translation(rec, root, live)["words"]
    folders = [x.lower() for x in re.split(r"[\\/]", e.get("file") or "")[:-1]]
    if "translations" in folders:
        return "under translations/ with no original linked (`krokai evidence derive`)"
    return ""


def _facts(cfg, defects, missing, unread, live):
    """Sliced occurrences - the bank's entries bound to a card field - and the bank's input line."""
    p = cfg.abs(cfg["fact_bank"])
    rel = _rel(p, cfg.root)
    bank = read_bank(p)
    if bank is None:
        return [], {"file": rel, "present": False}
    out = []
    for fid in sorted(bank):
        e = bank[fid]
        if not any(k in e for k in ("card", "card span", "card zone", "card person")):
            continue
        got = CF.parse_id(e.get("card"))
        if not got:
            defects.append({"fact": fid, "what": "unknown-field",
                            "line": "%s binds «%s» - no field of the card (`krokai card --fields`; a passport's or a "
                                    "job's field names its entry: work-1-start)" % (fid, e.get("card") or "")})
            continue
        base, _g, _n = got
        person = CF.parse_person(e["card person"]) if "card person" in e else "client"   # K396c (D3): no line = client
        if not person:
            defects.append({"fact": fid, "what": "unknown-person",
                            "line": "%s binds its value to the person «%s» - none of client, spouse, child-<n> (the "
                                    "questionnaire's child entry n); bank the fact again with `--card-person <key>`"
                                    % (fid, e.get("card person") or "")})
            continue
        span, sl = CF.span_of(e), e.get("slice") or ""
        if not span or not (0 <= span[0] < span[1] <= len(sl)) or not sl[span[0]:span[1]].strip():
            defects.append({"fact": fid, "what": "span-off-slice",
                            "line": "%s: its «Card span» %s is not inside its slice (%d characters) - the entry was "
                                    "edited by hand; bank the fact again" % (fid, e.get("card span") or "(none)", len(sl))})
            continue
        if (e.get("card zone") or "") and e["card zone"] not in CF.ZONES:
            defects.append({"fact": fid, "what": "zone", "line": "%s: «Card zone» %s is none of %s"
                            % (fid, e["card zone"], ", ".join(CF.ZONES))})
            continue
        there, note = _slice_state(cfg, e)
        if not there:
            row = {"fact": fid, "file": e.get("file") or "", "line": "%s: %s" % (fid, note)}
            if note.startswith("its exhibit file is gone"):
                missing.append(row)
            elif " while reading " in note:
                unread.append(row)
            else:
                defects.append(dict(row, what="slice-gone"))
            continue
        rec = live.get(E._key(e["file"], cfg.root)) if live and e.get("file") else None
        s = (e.get("sha256") or "").strip().lower()
        if rec and E.SHA_RE.fullmatch(s) and s != rec["sha256"]:
            defects.append({"fact": fid, "what": "stale",
                            "line": "%s was sliced from bytes (sha256 %s) other than the evidence record's for %s "
                                    "(%s) - slice it again from the file the record holds" % (fid, s[:12], e["file"],
                                                                                               rec["sha256"][:12])})
            continue
        words = sl[span[0]:span[1]]
        o = {"id": fid, "person": person, "field": e["card"].strip().lower(), "base": base, "kind": CF.KIND[base],
             "how": "sliced",
             "raw": words, "source": {"fact": fid, "exhibit": e.get("exhibit") or "", "file": e.get("file") or "",
                                      "page": e.get("page") or "-", "span": list(span),
                                      "zone": e.get("card zone") or None, "via": _via(e, live, cfg.root)}}
        if note:
            o["source"]["note"] = note
        if o["kind"] == "date":
            o["readings"] = doc_readings(words)
        out.append(o)
    with open(p, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    return out, {"file": rel, "present": True, "sha256": sha}


def _pictures(cfg):
    """The picture exhibits under the exhibits folders: krokai read no value from them (K391b D4)."""
    dirs = [cfg.abs(d) for d in cfg["exhibits"] or ()]
    ids = {os.path.normcase(os.path.abspath(k)): v for k, v in E.recorded_ids(cfg).items()}
    out = []
    for p in E.list_files(dirs, tuple(cfg.get("skip_dirs") or ())):
        if os.path.splitext(p)[1].lower() in IMAGE_EXT:
            got = ids.get(os.path.normcase(os.path.abspath(p))) or (name_id(os.path.basename(p), None) or [""])[0]
            out.append({"exhibit": got or "", "file": _rel(p, cfg.root)})
    return out


# ================================================================================================= the card
def _order(fid):
    got = CF.parse_id(fid)
    base, _g, n = got if got else (fid, None, 0)
    names = [f for f, _k, _g2, _w in CF.FIELDS]
    return (names.index(base) if base in names else len(names), n or 0, fid)


def build(cfg, forms=None):
    """The card as a dict (`--json` prints it whole) - computed from the files on disk, never stored. `forms`: a folder
    of filled PDF forms to set beside the answers and the slices (K391d) - read only when given."""
    defects, missing, unread = [], [], []
    try:
        kit = Q.load_kit()
    except ValueError as exc:
        kit = {}
        defects.append({"what": "kit", "line": str(exc)})
    events, _bad = E.read(cfg.root)
    live = E.fold(events, cfg.root)[0] if events else {}
    answers, q_in, others = _answers(cfg, kit, defects, unread)
    facts, b_in = _facts(cfg, defects, missing, unread, live)
    known = {o.get("person", "client") for o in answers + facts} | {"client"}
    fr = CFM.read(forms, lambda p: _rel(p, cfg.root), persons=known) if forms else None
    if fr:
        defects += fr["defects"]
        unread += fr["unread"]
        missing += fr["missing"]
    occ = answers + facts + (fr["occurrences"] if fr else [])
    for o in occ:
        o.setdefault("person", "client")          # K396e: a form's occurrence carries the person cardforms gave it
    persons = sorted({o["person"] for o in occ} | {"client"} | set(fr["persons"] if fr else ()),
                     key=CF.person_order)
    multi = len(persons) > 1
    fields = {}
    for o in occ:                                 # K396c (D1): a pair is made only inside one person
        fields.setdefault((o["person"], o["field"]), []).append(o)
    rows = []
    for person, fid in sorted(fields, key=lambda k: (CF.person_order(k[0]), _order(k[1]))):
        os_ = fields[(person, fid)]
        other = others.get(person)
        kind, pairs = os_[0]["kind"], []
        for i in range(len(os_)):
            for j in range(i + 1, len(os_)):
                a, b = os_[i], os_[j]
                rel_ = relation(kind, a, b)
                notes = []
                if rel_ in READ and kind == "name" and other is not None:
                    for x in (a, b):
                        k = namekey(x["raw"])
                        if x is not other and k and re.search(r"(?<!\w)%s(?!\w)" % re.escape(k), namekey(other["raw"])):
                            notes.append("«%s» also stands in %s name-other answer (%s)"
                                         % (x["raw"], "the client's" if person == "client" else "%s's" % person,
                                            other["source"]["said"]))
                sa, sb = a.get("source", {}), b.get("source", {})
                if (a["how"] == b["how"] == "sliced" and sa.get("file") == sb.get("file")
                        and sa.get("zone") != sb.get("zone")):
                    notes.append("one document, two zones (%s, %s)" % (sa.get("zone") or "unnamed",
                                                                       sb.get("zone") or "unnamed"))
                pairs.append({"a": a["id"], "b": b["id"], "relation": rel_, "notes": notes})
        flags = []
        for o in os_:
            sc = scripts(o["raw"])
            if kind in ("name", "text") and len(sc) > 1:
                flags.append({"occurrence": o["id"], "line": "letters of %s in one value - a look-alike letter of "
                              "another script?" % " and ".join(sorted(sc))})
            if kind == "date" and not o.get("readings") and o["how"] == "form":
                flags.append({"occurrence": o["id"], "line": "«%s» does not read as %s, the format the form prints "
                              "beside its box" % (o["raw"], o["source"]["format"])})
            elif kind == "date" and not o.get("readings"):
                flags.append({"occurrence": o["id"], "line": "«%s» is read as no date: a two-digit year, «present» or "
                              "«unknown», or words beside the date (bind the date's own words)" % o["raw"]})
        rels = {p["relation"] for p in pairs}
        # K396e (D8, GR-17): forms agreeing with each other were «in agreement» and counted as compared - they check
        # nothing a person said or a document shows; a difference among forms stays TO READ (an officer sees it).
        only_forms = all(o["how"] == "form" for o in os_)
        state = ("single" if len(os_) < 2 else "to-read" if rels & set(READ)
                 else ("forms-only" if only_forms else "agreement") if rels & set(AGREE) else "side-by-side")
        row = {"person": person} if multi else {}
        row.update({"field": fid, "base": os_[0]["base"], "kind": kind, "what": CF.WHAT[os_[0]["base"]],
                    "occurrences": [o["id"] for o in os_], "pairs": pairs, "flags": flags, "state": state})
        rows.append(row)
    by = {s: sum(1 for r in rows if r["state"] == s) for s in ("to-read", "agreement", "side-by-side", "single")}
    summary = {"fields": len(rows), "occurrences": len(occ), "answers": len(answers), "slices": len(facts),
               "compared": by["to-read"] + by["agreement"], "to_read": by["to-read"], "agreement": by["agreement"],
               "side_by_side": by["side-by-side"], "single": by["single"],
               "relations": {r: sum(1 for x in rows for p in x["pairs"] if p["relation"] == r) for r in RELATIONS}}
    if multi:                                     # K396c (D1): schema 2 only when the matter holds several persons
        summary["persons"] = len(persons)
        summary["by_person"] = {}
        for p in persons:
            pr = [r for r in rows if r["person"] == p]
            n = {s: sum(1 for r in pr if r["state"] == s) for s in ("to-read", "agreement", "side-by-side", "single")}
            summary["by_person"][p] = {"fields": len(pr), "occurrences": sum(1 for o in occ if o["person"] == p),
                                       "compared": n["to-read"] + n["agreement"], "to_read": n["to-read"],
                                       "agreement": n["agreement"], "side_by_side": n["side-by-side"],
                                       "single": n["single"]}
        occ = [dict([("id", o["id"]), ("person", o["person"])] + [(k, v) for k, v in o.items()
                                                                  if k not in ("id", "person")]) for o in occ]
    else:
        for o in occ:
            del o["person"]                       # the one-person card reads and serialises as before K396c
    absent = []
    if not answers:
        absent.append("no answer to a card question%s" % ("" if q_in["present"] else " - no questionnaire at %s "
                                                          "(`krokai questionnaire make --category <id>`)" % q_in["file"]))
    if not facts:
        absent.append("no fact bound to a card field (`krokai facts add --exhibit <id> --from <words> --to <words> "
                      "--card <field> --card-from <words>`)")
    single = [({"person": r["person"], "field": r["field"]} if multi else r["field"]) for r in rows
              if r["state"] == "single"]
    rep = {"schema": SCHEMA_PERSONS if multi else SCHEMA, "namekey": NAMEKEY,
           "inputs": {"questionnaire": q_in, "fact_bank": b_in},
           "occurrences": occ, "fields": rows, "defects": defects, "missing": missing, "unread": unread,
           "coverage": {"pictures": _pictures(cfg), "single": single, "absent": absent},
           "summary": summary, "advice": list(HEAD)}
    if multi:
        rep["persons"] = persons
    if fr:                                       # K391d: present only when --forms was given (the old card unchanged)
        rep["inputs"]["forms"] = fr["input"]
        rep["coverage"]["forms"] = fr["coverage"]
        summary["forms"] = fr["compared"]
        summary["form_values"] = len(fr["occurrences"])
        summary["forms_recognized"] = fr["recognized"]          # K396e (D7 d): «forms» counts those a value came from
        summary["forms_only"] = sum(1 for r in rows if r["state"] == "forms-only")
        for p in summary.get("by_person") or {}:
            summary["by_person"][p]["forms_only"] = sum(1 for r in rows if r.get("person") == p
                                                        and r["state"] == "forms-only")
    rep["exit"] = code_of(rep)
    return rep


def code_of(rep):
    """1 a binding to fix, 3 unreadable, 4 a bound file gone, 2 nothing compared, else 0 - a difference never."""
    if rep["defects"]:
        return 1
    if rep["unread"]:
        return 3
    if rep["missing"]:
        return 4
    return 0 if rep["summary"]["compared"] else 2


# ================================================================================================= the report
def _shown(o):
    """D13: a number is printed on the console as its last four characters; `--json` holds it whole."""
    r = o["raw"].replace("\n", " ")
    return "…" + r[-4:] if o["kind"] == "number" and len(r) > 4 else r


def _where(o):
    s = o["source"]
    if o["how"] == "asserted":
        return "answer %s (questionnaire line %s; %s)" % (s["answer"], s["line"], s["said"])
    if o["how"] == "form":                       # K396e (HY-22): the box's format stands beside it, once
        fmt = s.get("format")
        return "form %s %s %s, page %s - %s, %s%s" % (s["form"], s["edition"], s["file"], s["page"],
                                                      s["part"].split(".")[0], s["item"],
                                                      " (%s)" % fmt if fmt and fmt not in s["item"] else "")
    w = "%s %s %s" % (o["id"], s["exhibit"] or "-", s["file"])
    w += "" if s["page"] in ("-", "") else ", page %s" % s["page"]
    w += ", zone %s" % s["zone"] if s.get("zone") else ""
    return w + ("; %s" % s["via"] if s.get("via") else "") + ("; %s" % s["note"] if s.get("note") else "")


def _decision(rep):
    sm = rep["summary"]
    return ("card: compared %d of %d field(s) - %d to read, %d in agreement; krokai chose no value, a person decides "
            "(exit %d - a difference never changes it)" % (sm["compared"], sm["fields"], sm["to_read"],
                                                            sm["agreement"], rep["exit"]))


def _nothing(rep):
    """Why nothing was compared. K396c (K396b2 check 15): «each field holds one occurrence» was printed whenever the
    answers and the facts were there - also when fields held two occurrences set side by side (another script, a date
    krokai does not read), where it is false."""
    sm = rep["summary"]
    lead = ("%d field(s) hold only filled forms that agree with each other - no answer or document slice holds the "
            "value (FORMS ONLY below)" % sm["forms_only"]) if sm.get("forms_only") else ""
    if rep["coverage"]["absent"]:                 # K396e (D8, O47-22 / EM-24): forms agreeing compared nothing
        return "; ".join(([lead] if lead else []) + rep["coverage"]["absent"])
    if lead:
        return lead + ("; %d side by side" % sm["side_by_side"] if sm["side_by_side"] else "")
    if not sm["side_by_side"]:
        return "each field holds one occurrence - bind a document's words to a field the client answered"
    return ("%d field(s) hold occurrences krokai does not compare (another script, or no date krokai reads) - set SIDE "
            "BY SIDE below%s" % (sm["side_by_side"], "; %d hold one occurrence each" % sm["single"] if sm["single"]
                                 else ""))


def _digest(rows, occ, persons):
    """K396c (D1): one line per to-read field across persons, right after the head: an agent's harness shows the first
    ~2 000 characters (K351), and with each field printed whole a third to-read field fell past them (check 17)."""
    tr = [r for r in rows if r["state"] == "to-read"]
    if not tr:
        return []
    out = ["", "TO READ FIRST - %d field(s) differ, for %s; each stands whole in its person's section below:"
           % (len(tr), ", ".join(p for p in persons if any(r["person"] == p for r in tr)))]
    for r in tr[:DIGEST]:
        ln = "  %s  %s  %s" % (r["person"], r["field"], " | ".join("«%s»" % _shown(occ[o]) for o in r["occurrences"]))
        out.append(ln if len(ln) <= LINE else ln[:LINE - 1] + "…")
    if len(tr) > DIGEST:
        out.append("  ... and %d more - each in its person's section below" % (len(tr) - DIGEST))
    return out


def render(rep, field=None, person=None):
    sm, out = rep["summary"], []
    persons = rep.get("persons") or ["client"]
    multi = len(persons) > 1
    forms = ", %d value(s) of %d filled form(s)" % (sm["form_values"], sm["forms"]) if "forms" in sm else ""
    whose = ("the data of %d persons as this matter holds it (%s)" % (len(persons), ", ".join(persons)) if multi
             else "the client's data as this matter holds it")
    out.append("krokai card - %s: %d field(s), %d occurrence(s) (%d answer(s), %d slice(s) of documents%s)"
               % (whose, sm["fields"], sm["occurrences"], sm["answers"], sm["slices"], forms))
    out.append("compared %d of %d field(s): %d to read, %d in agreement, %d side by side only (another script, or no "
               "date krokai reads), %d with one occurrence" % (sm["compared"], sm["fields"], sm["to_read"],
                                                              sm["agreement"], sm["side_by_side"], sm["single"])
               + (", %d forms only (the forms agree; nothing else holds the value)" % sm["forms_only"]
                  if sm.get("forms_only") else ""))
    out += list(HEAD)
    if rep["exit"] == 2:
        out.append("")
        out.append("NOTHING COMPARED: %s." % _nothing(rep))
    occ = {o["id"]: o for o in rep["occurrences"]}
    rows = [r for r in rep["fields"] if not field or field in (r["field"], r["base"])]
    if multi and not person:
        out += _digest(rows, occ, persons)
    for key, title in (("defects", "🔴 BINDINGS KROKAI CANNOT TRUST - exit 1"),
                       ("unread", "🔴 NOT READ - exit 3"), ("missing", "🔴 BOUND FILE GONE - exit 4")):
        if rep[key]:
            out += ["", "%s (%d):" % (title, len(rep[key]))] + ["  %s" % d["line"] for d in rep[key][:CAP]]
            if len(rep[key]) > CAP:
                out.append("  ... and %d more (`krokai card --json`)" % (len(rep[key]) - CAP))
    if not multi:
        out += _blocks(rows, occ)
    for p in ([person] if person else persons) if multi else ():
        b = sm["by_person"][p]
        out += ["", "=== %s - %d field(s), %d occurrence(s); compared %d: %d to read, %d in agreement ==="
                % (p, b["fields"], b["occurrences"], b["compared"], b["to_read"], b["agreement"])]
        pr = [r for r in rows if r["person"] == p]
        out += _blocks(pr, occ) or ["  one occurrence per field, nothing to compare yet (COVERAGE names them)" if pr
                                    else "  no field %s for %s" % (field, p) if field
                                    else "  no value for %s yet (a person folder under --forms names %s; COVERAGE says "
                                         "what it holds)" % (p, p)]
    out += _tail(rep, field, person, multi)
    return "\n".join(out)


def _blocks(rows, occ):
    """The state blocks of these rows - the card's, or one person's: TO READ, IN AGREEMENT, SIDE BY SIDE."""
    out = []
    for state, title in (("to-read", "TO READ - the occurrences differ; a person decides, krokai chose no value"),
                         ("agreement", "IN AGREEMENT"),
                         ("side-by-side", "SIDE BY SIDE - not compared (another script, or no date krokai reads)"),
                         ("forms-only", "FORMS ONLY - the forms agree with each other; no answer or document slice "
                                        "holds this value")):
        block = [r for r in rows if r["state"] == state]
        if not block:
            continue
        out += ["", "%s (%d):" % (title, len(block))]
        for r in block:
            out.append("%s - %s" % (r["field"], r["what"]))
            num = {oid: n for n, oid in enumerate(r["occurrences"], 1)}
            for oid in r["occurrences"]:
                o = occ[oid]
                out.append("  [%d] «%s»  %s" % (num[oid], _shown(o), _where(o)))
            for p in r["pairs"]:
                out.append("  [%d]-[%d] %s%s" % (num[p["a"]], num[p["b"]], p["relation"],
                                                 "".join("\n      note: %s" % n for n in p["notes"])))
            for f in r["flags"]:
                out.append("  🟡 [%d] %s" % (num[f["occurrence"]], f["line"]))
    return out


def _tail(rep, field, person, multi):
    """COVERAGE - what the card did not compare - and the decision line, the card's last line."""
    cov, out, lines = rep["coverage"], [], []
    if cov["pictures"]:
        lines.append("picture exhibits - krokai reads no value from a picture (OCR into the PDF's text layer, then "
                     "slice it): %s" % "; ".join("%s %s" % (x["exhibit"] or "-", x["file"]) for x in cov["pictures"][:CAP]))
    if multi:
        by = {}
        for x in cov["single"]:
            if (not person or x["person"] == person) and (not field or field in (x["field"], (CF.parse_id(
                    x["field"]) or (x["field"],))[0])):
                by.setdefault(x["person"], []).append(x["field"])
        if by:
            lines.append("one occurrence, nothing to compare: %s" % "; ".join("%s: %s" % (p, ", ".join(f))
                                                                           for p, f in by.items()))
    else:
        single = [f for f in cov["single"] if not field or field in (f, (CF.parse_id(f) or (f,))[0])]
        if single:
            lines.append("one occurrence, nothing to compare: %s" % ", ".join(single))
    if rep["exit"] != 2:
        lines += cov["absent"]
    if cov.get("forms"):
        lines.append("filled forms (a person fills them; krokai read the boxes its map names):")
        lines += ["  " + x for x in cov["forms"]]
    if lines:
        out += ["", "COVERAGE - what the card did not compare:"] + ["  %s" % x for x in lines]
    return out + ["", _decision(rep)]


def run(cfg, as_json=False, field=None, printer=print, forms=None, person=None):
    """`krokai card` - prints the card, returns its exit code (`code_of`). `person` (K396c): the head, then that
    person's section only; `--json` always holds every person."""
    if field and not (field in CF.KIND or CF.parse_id(field)):
        printer("🔴 --field «%s» is no field of the card. The fields:" % field)
        for ln in CF.listing():
            printer("     %s" % ln)
        return 2
    key = CF.parse_person(person) if person is not None else None
    if person is not None and not key:
        printer("🔴 --person «%s» is none of the card's persons: client, spouse, child-<n> (n = the questionnaire's "
                "child entry, 1-99)." % person)
        return 2
    rep = build(cfg, forms=forms)
    if as_json:
        import json
        printer(json.dumps(rep, ensure_ascii=False, indent=1))
        return rep["exit"]
    held = rep.get("persons") or ["client"]
    if key and key not in held:
        printer("🔴 --person %s: this matter holds no value for %s - its person(s): %s." % (key, key, ", ".join(held)))
        return 2
    printer(render(rep, field, key))
    return rep["exit"]
