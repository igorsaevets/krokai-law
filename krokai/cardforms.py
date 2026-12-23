# -*- coding: utf-8 -*-
"""Filled forms beside the client data card - `krokai card --forms <dir>` (K391d; the design: K391b D8).

THE PROBLEM (K391 part 1, measured on a synthetic matter). The card compared the client's answers with the documents'
words, while the filled forms - what USCIS actually receives - were compared with nothing: an I-140 whose date of birth
was typed a year off passed every check krokai had.

WHY A MAP. A form's boxes carry no meaning by themselves: `form1[0].#subform[1].Pt3Line1a_FamilyName[0]` is the
beneficiary's family name only by the form's own layout, and only in one edition. The names even mislead - the I-140
06/07/24 names its Part 8 boxes `Part7_...` and the date of birth (Part 3, item 3) `Line5_...`. So krokai keeps one
MAP per form AND edition as its own data (`petitions/forms/*.json`, beside the intake kit; `petitions.available()`
never lists a subfolder): the full widget names; for each mapped box the card field, the person (the map's own part
title: Part 3, the person for whom the petition is filed) and the date format the form prints beside it; the boxes of
OTHER persons - the filer of Part 1, the spouse and children of Part 7, the signatory, interpreter, preparer - which
are counted and never read as the client's; the edition's whole widget list; the source and the day it was read.

RECOGNITION is both, or nothing: page 1 prints the map's edition line («Form I-140 Edition 06/07/24») AND the PDF's
widget names are the map's list, exactly. An old edition read through a new map would read another box as the
client's; a form with no map, or one whose boxes differ, is named «not compared» (exit 4) - never guessed (no fallback
map, no typed --edition: K391b D8).

WHOSE FORM (K396e; the design: K396b2 D5 / D6). Since K396c the card holds persons (the client, the spouse, each child)
and since K396d the questionnaire asks each one's identity data - but every form `card --forms` read was still the
client's: a spouse's I-765 put the spouse's name and date of birth beside the client's, as differences, or as agreement
where a box happened to match. A schema 2 map says who its «self» is: «subject» beneficiary | filer, and each field's
«role» self | principal | current-spouse, resolved by a FIXED table (`resolve`) - never inferred from a name. A
beneficiary form (the I-140) is the client's wherever it lies; a filer form (the I-765, the I-485) belongs to the person
whose folder holds it - the first folder under --forms named by a person key (client, spouse, child-<n>). A matter with
only the client reads every form as the client's, as before; with several persons a filer form outside a person folder
is NOT read (exit 4, named): krokai never re-attributes a form by the name in its boxes - moving the file is the fix.
Schema 1 maps (subject beneficiary, every field the beneficiary's) read exactly as before.

RECOGNITION HARDENED (K396e, K396b2 D7 and checks 1-4): a mapped box seen twice in one file (two copies of one form in
one file) is never read last-wins - not compared, 4; a page printing another edition line is not compared (it was a
yellow line); recognition needs exactly ONE map, and two maps of one edition AND one box set are a defect of krokai's
data (exit 1) - one edition in two PDF builds is two maps, each recognised by its own boxes; a recognised form whose
mapped boxes are all empty is not counted as compared.

WHAT IT NEVER DOES. Read a checkbox; read the `.forms.txt` report `dump-forms` writes (anyone can edit it - the PDF is
read in memory, `form_dump.read_form`); compare a box the two PDF engines read differently (exit 3 - not krokai's own
input to judge); read more than one beneficiary (a matter with several is out of scope); read Part 1's name as the
client's in a self-petition (the filer IS the beneficiary there, and the card still reads Part 3 only); say which forms
a person must file (K396b2 D0)."""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import re

from . import cardfields as CF
from . import form_dump as FD
from ._datadir import data_dir

SCHEMA = 1                                   # the I-140 06/07/24 map's (K391d)
SCHEMAS = (1, 2)                             # K396e (D6): 2 says whose boxes they are
SUBJECTS = ("beneficiary", "filer")
ROLES = ("self", "principal", "current-spouse")
FORMATS = {"mm/dd/yyyy": re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")}
_BOXES = ("CheckBox", "RadioButton", "Button")
# K396e (D7 b): the form page's own words, read on uscis.gov/i-765 2026-12-23 (the same on /i-485 and /i-131, K396b2 §7).
SAME_EDITION = "«If any of the form’s pages are missing or are from a different form edition, we may reject your form.»"


def maps_dir(folder=None):
    return folder or os.path.join(data_dir("petitions"), "forms")


def map_problems(m):
    """What is wrong with one map - [] when it can be used. A map is krokai's own data: a problem is exit 1."""
    out = []
    if not isinstance(m, dict) or m.get("schema") not in SCHEMAS:
        return ["schema is not %s" % " or ".join(str(s) for s in SCHEMAS)]
    v2 = m["schema"] == 2
    for k in ("form", "edition", "edition_text", "incident"):
        if not isinstance(m.get(k), str) or not m[k].strip():
            out.append("«%s» is missing" % k)
    if out:
        return out
    if v2 and m.get("subject") not in SUBJECTS:
        out.append("«subject» is not %s" % " or ".join(SUBJECTS))
    ed = FD.EDITION.fullmatch(" ".join(m["edition_text"].split()))
    if not ed or ed.groups() != (m["form"], m["edition"]):
        out.append("«edition_text» %r is not «Form %s Edition %s»" % (m["edition_text"], m["form"], m["edition"]))
    src = m.get("source") or {}
    if not (isinstance(src, dict) and src.get("form") and src.get("read")):
        out.append("«source» names no form address and no day it was read")
    widgets = m.get("widgets")
    if not isinstance(widgets, list) or not widgets or len(set(widgets)) != len(widgets):
        return out + ["«widgets» is not the edition's list of unique widget names"]
    known, seen = set(widgets), set()
    for f in m.get("fields") or ():
        w = f.get("widget")
        if w not in known:
            out.append("field %r is not a widget of the edition" % w)
        if w in seen:
            out.append("widget %r is mapped twice" % w)
        seen.add(w)
        card = f.get("card")
        if card not in CF.KIND or CF.GROUP.get(card) is not None:
            out.append("widget %r: «%s» is no single field of the card" % (w, card))
            continue
        for k in ("role", "part", "item") if v2 else ("person", "part", "item"):
            if not (f.get(k) or "").strip():
                out.append("widget %r states no «%s»" % (w, k))
        if v2 and (f.get("role") or "").strip() and f["role"] not in ROLES:
            out.append("widget %r: role «%s» is none of %s" % (w, f["role"], ", ".join(ROLES)))
        if CF.KIND[card] == "date" and f.get("format") not in FORMATS:
            out.append("widget %r (a date) declares no format krokai reads (%s)" % (w, ", ".join(FORMATS)))
    if not m.get("fields"):
        out.append("«fields» maps no widget")
    for o in m.get("others") or ():
        if not (o.get("person") or "").strip() or not (o.get("part") or "").strip():
            out.append("an «others» group states no person or part")
        for w in o.get("widgets") or ():
            if w not in known:
                out.append("another person's widget %r is not a widget of the edition" % w)
            if w in seen:
                out.append("widget %r stands twice in the map" % w)
            seen.add(w)
    return out


def load_maps(folder=None):
    """(maps, problems): every `*.json` map in the forms folder, each checked by `map_problems`; two maps of one edition
    AND one box set are a problem of both (K396e, D7 c: the first one used to win, by file name)."""
    d = maps_dir(folder)
    maps, problems = [], []
    if not os.path.isdir(d):
        return maps, ["no forms map folder at %s" % d]
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".json"):
            continue
        try:
            with io.open(os.path.join(d, fn), encoding="utf-8") as fh:
                m = json.load(fh)
        except (OSError, ValueError) as exc:
            problems.append("forms map %s does not load (%s)" % (fn, type(exc).__name__))
            continue
        bad = map_problems(m)
        if bad:
            problems.append("forms map %s: %s" % (fn, "; ".join(bad)))
        else:
            m["_file"] = fn
            maps.append(m)
    same = {}
    for m in maps:
        same.setdefault((" ".join(m["edition_text"].split()), frozenset(m["widgets"])), []).append(m["_file"])
    for (ed, _w), fns in sorted(same.items(), key=lambda kv: kv[1]):
        if len(fns) > 1:
            problems.append("forms maps %s map one edition («%s») AND one box set - krokai cannot tell which one reads a "
                            "file: keep one" % (" and ".join(fns), ed))
    return maps, problems


def recognize(info, maps):
    """(map, None) when page 1 prints a map's edition line AND the widget names are that map's, exactly - and only ONE
    map fits (K396e, D7 c); else (None, why)."""
    ed = (info.get("editions") or [""])[0]
    if not ed:
        return None, "page 1 prints no edition line krokai reads («Form <id> Edition <mm/dd/yy>»)"
    cands = [m for m in maps if " ".join(m["edition_text"].split()) == ed]
    if not cands:
        return None, "no map for «%s» - krokai maps %s" % (ed, ", ".join("%s %s" % (m["form"], m["edition"])
                                                                         for m in maps) or "no form")
    names = set(info.get("names") or ())
    fit = [m for m in cands if set(m["widgets"]) == names]
    if len(fit) > 1:
        return None, ("two of krokai's maps of «%s» fit its boxes (%s) - krokai cannot tell which one reads it, so "
                      "nothing was read" % (ed, ", ".join(m.get("_file", "?") for m in fit)))
    if fit:
        return fit[0], None
    m = min(cands, key=lambda c: len(set(c["widgets"]) ^ names))
    want = set(m["widgets"])
    miss, extra = sorted(want - names), sorted(names - want)
    eg = (miss or extra)[0].rsplit(".", 1)[-1]
    return None, ("page 1 prints «%s», but its boxes are not the ones krokai's map of that edition lists (%d of "
                  "the map's missing, %d not in it - e.g. %s): a box could be another one, so nothing was read"
                  % (ed, len(miss), len(extra), eg))


def resolve(role, person):
    """K396e (D6): the card person a box of `role` belongs to on a form of `person` - a FIXED table, never a guess from a
    name: self -> the form's person; principal -> the client; current-spouse -> the spouse on the client's form, the
    client on the spouse's; None on a child's form (no person of the card is named there)."""
    if role == "self":
        return person
    if role == "principal":
        return "client"
    if role == "current-spouse":
        return {"client": "spouse", "spouse": "client"}.get(person)
    return None


def form_readings(value, fmt):
    """A form date read in the format the form prints beside its box - one reading, or [] when it does not follow it."""
    m = FORMATS[fmt].fullmatch((value or "").strip())
    if not m:
        return []
    mo, d, y = (int(x) for x in m.groups())
    try:
        datetime.date(y, mo, d)
    except ValueError:
        return []
    return [(y, mo, d)]


def _box(r):
    return r.get("ftype") in _BOXES or (r.get("ftype") == "?" and (r.get("value") or "") in FD._CHECKED)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read(folder, rel, persons=None):
    """Read every PDF under `folder` (a matter's forms) against krokai's maps. `rel(path)` prints a path; `persons` - the
    person keys the matter holds already (the card's answers and bank lines): with the person folders under `folder`
    they decide whether a filer form outside a person folder can be attributed (K396e, D5). Returns {"occurrences",
    "coverage" (lines), "defects", "unread", "missing", "input", "compared" (forms a value was read from),
    "recognized", "persons" (the person folders' keys)}."""
    res = {"occurrences": [], "coverage": [], "defects": [], "unread": [], "missing": [], "compared": 0,
           "recognized": 0, "persons": [], "input": {"dir": rel(folder), "present": os.path.isdir(folder), "files": []}}
    if not os.path.isdir(folder):
        res["missing"].append({"what": "forms", "file": rel(folder),
                               "line": "--forms %s: no such folder - nothing was compared" % rel(folder)})
        return res
    maps, problems = load_maps()
    for p in problems:
        res["defects"].append({"what": "forms-map", "line": p})
    res["input"]["maps"] = [{"file": m["_file"], "form": m["form"], "edition": m["edition"], "schema": m["schema"],
                             "subject": m.get("subject", "beneficiary")} for m in maps]
    folders = [n for n in sorted(os.listdir(folder)) if CF.parse_person(n) and os.path.isdir(os.path.join(folder, n))]
    res["persons"] = sorted({CF.parse_person(n) for n in folders}, key=CF.person_order)
    held = sorted(set(persons or ()) | set(res["persons"]) | {"client"}, key=CF.person_order)
    multi = len(held) > 1
    pdfs = []
    for root_dir, subdirs, files in os.walk(folder):
        subdirs.sort()
        pdfs += [os.path.join(root_dir, f) for f in sorted(files) if f.lower().endswith(".pdf")]

    def first(path):
        parts = os.path.relpath(path, folder).split(os.sep)
        return parts[0] if len(parts) > 1 else None
    if multi:                                    # D5 (EM-30): what each person folder holds - files, never forms owed
        for n in folders:
            res["coverage"].append("%s/%s/ (%s): %d PDF(s) in this folder" % (
                rel(folder), n, CF.parse_person(n), sum(1 for p in pdfs if first(p) == n)))
    if not pdfs:
        res["missing"].append({"what": "forms", "file": rel(folder),
                               "line": "--forms %s holds no PDF - nothing was compared" % rel(folder)})
        return res
    res["input"]["sha256"] = {}
    for path in pdfs:
        r_ = rel(path)
        res["input"]["files"].append(r_)
        res["input"]["sha256"][r_] = _sha256(path)
        why = next((w for rx, w in FD.HARD_EXCLUDE if rx.search(os.path.basename(path))), None)
        if why:
            res["coverage"].append("%s: left out (%s)" % (r_, why))
            continue
        info = FD.read_form(path)
        if info["error"]:
            res["unread"].append({"file": r_, "line": "%s could not be read (%s)" % (r_, info["error"])})
            continue
        if info["engine"] is None:
            res["unread"].append({"file": r_, "line": "%s: no PDF engine read its fields - krokai reads form fields "
                                                     "with PyMuPDF or pypdf (`pip install krokai[pdf]`)" % r_})
            continue
        if not info["names"]:
            res["missing"].append({"what": "no-fields", "file": r_,
                                   "line": "%s: not compared - no form fields (a flattened or printed copy, or not a "
                                           "form: krokai reads a filled form's fields, never its page text)" % r_})
            continue
        m, why = recognize(info, maps)
        if not m:
            res["missing"].append({"what": "no-map", "file": r_, "line": "%s: not compared - %s" % (r_, why)})
            continue
        counts = info.get("counts") or {}
        twice = [f["widget"] for f in m["fields"] if (counts.get(f["widget"]) or 0) > 1]
        if twice:                                # D7 a: the later copy's value used to win, silently
            res["missing"].append({"what": "doubled", "file": r_, "line": (
                "%s: not compared - the file holds the box %s %d times (two copies of one form in one file?): krokai "
                "reads no box that could be either copy's - split the file" % (
                    r_, twice[0].rsplit(".", 1)[-1], counts[twice[0]]))})
            continue
        ed = info["editions"][0]
        odd = [(i, e) for i, e in enumerate(info["editions"], 1) if e and e != ed]
        if odd:                                  # D7 b: it was a yellow line and the form was read
            res["missing"].append({"what": "editions", "file": r_, "line": (
                "%s: not compared - page %d prints «%s», page 1 «%s»: every page of a form comes from one edition "
                "(USCIS: %s)" % (r_, odd[0][0], odd[0][1], ed, SAME_EDITION))})
            continue
        subject, here = m.get("subject", "beneficiary"), first(path)
        key = CF.parse_person(here) if here else None
        if subject == "beneficiary":
            person, how = "client", "the map's subject, the beneficiary" + (
                " - it lies in %s/" % here if key not in (None, "client") else "")
        elif key:
            person, how = key, "its folder %s/" % here
        elif not multi:
            person, how = "client", "the matter's only person"
        else:                                    # D5: never attributed by the name in its boxes
            res["missing"].append({"what": "whose", "file": r_, "line": (
                "%s: not compared - krokai's map of %s %s reads the boxes of the person whose folder holds the file, "
                "and this matter holds %d persons (%s): put the file under one person's folder (%s)" % (
                    r_, m["form"], m["edition"], len(held), ", ".join(held),
                    ", ".join("%s/%s/" % (rel(folder), k) for k in held)))})
            continue
        res["recognized"] += 1
        two = info["fitz"] is not None and info["pypdf"] is not None
        engines = "PyMuPDF and pypdf" if two else ("PyMuPDF only" if info["fitz"] is not None else "pypdf only")
        page_of = {x["name"]: x["page"] for x in info["rows"]}
        empty, read_n, split, unbound = [], 0, 0, {}
        for f in m["fields"]:
            w = f["widget"]
            role = f.get("role", "self")
            who = person if m["schema"] == 1 else resolve(role, person)
            if who is None:
                unbound[role] = unbound.get(role, 0) + 1
                continue
            fv = info["fitz"].get(w) if info["fitz"] is not None else None
            pv = info["pypdf"].get(w) if info["pypdf"] is not None else None
            if two and (fv or "").strip() != (pv or "").strip():
                split += 1
                res["unread"].append({"file": r_, "line": "%s: the two PDF engines read %s («%s», %s) differently - "
                                                         "PyMuPDF «%s», pypdf «%s»; not compared" % (
                                          r_, f["card"], f["item"], w.rsplit(".", 1)[-1], fv or "", pv or "")})
                continue
            v = ((fv if fv is not None else pv) or "").strip()
            if not v:
                empty.append(f["item"])
                continue
            read_n += 1
            src = {"form": m["form"], "edition": m["edition"], "file": r_, "page": page_of.get(w) or "-", "widget": w}
            src.update({"person": f["person"]} if m["schema"] == 1 else {"role": role})
            src.update({"part": f["part"], "item": f["item"], "format": f.get("format"), "engines": engines})
            o = {"id": "form:%s:%s" % (r_, w.rsplit(".", 1)[-1]), "field": f["card"], "base": f["card"],
                 "kind": CF.KIND[f["card"]], "how": "form", "raw": v, "source": src}
            if o["kind"] == "date":
                o["readings"] = form_readings(v, f["format"])
            o["person"] = who
            res["occurrences"].append(o)
        if read_n:                               # D7 d: a recognised form with every mapped box empty compared nothing
            res["compared"] += 1
        mapped = {f["widget"] for f in m["fields"]}
        owner = {w: o["person"] + " (" + o["part"].split(".")[0] + ")" for o in m["others"] for w in o["widgets"]}
        filled = [x for x in info["rows"] if (x["value"] or "").strip() and x["name"] not in mapped]
        boxes = [x for x in filled if _box(x)]
        texts = [x for x in filled if not _box(x)]
        by = {}
        for x in texts:
            if x["name"] in owner:
                by[owner[x["name"]]] = by.get(owner[x["name"]], 0) + 1
        rest = sum(1 for x in texts if x["name"] not in owner)
        line = "%s: %s %s (read by %s) - %d of the map's %d box(es) read" % (r_, m["form"], m["edition"], engines,
                                                                             read_n, len(m["fields"]))
        if not read_n and not split and not unbound:
            line += (" - a blank form, or a viewer that wrote only the XFA data (krokai reads the AcroForm boxes); "
                     "not counted as compared")
        else:
            line += "; empty: %s" % ", ".join(empty) if empty else ""
        line += "; person %s (%s)" % (person, how) if multi else ""
        res["coverage"].append(line)
        if unbound:
            res["coverage"].append("  %s - krokai's table names no person of the card for them on %s's form"
                                   % (", ".join("%d box(es) of the %s" % (n, r) for r, n in sorted(unbound.items())),
                                      person))
        if by:
            res["coverage"].append("  another person's filled box(es), never read as the %s: %s" % (
                "client's" if person == "client" else "%s's" % person, ", ".join("%s %d" % kv for kv in sorted(by.items()))))
        if rest:
            res["coverage"].append("  %d other filled box(es) not in krokai's map (more fields and forms wait)" % rest)
        if boxes:
            res["coverage"].append("  %d ticked checkbox(es) - krokai reads no checkbox" % len(boxes))
    return res
