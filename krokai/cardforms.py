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

WHAT IT NEVER DOES. Read a checkbox; read the `.forms.txt` report `dump-forms` writes (anyone can edit it - the PDF is
read in memory, `form_dump.read_form`); compare a box the two PDF engines read differently (exit 3 - not krokai's own
input to judge); read more than one beneficiary (a matter with several is out of scope); read Part 1's name as the
client's in a self-petition (the filer IS the beneficiary there, and the card still reads Part 3 only)."""
from __future__ import annotations

import datetime
import io
import json
import os
import re

from . import cardfields as CF
from . import form_dump as FD
from ._datadir import data_dir

SCHEMA = 1
FORMATS = {"mm/dd/yyyy": re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")}
_BOXES = ("CheckBox", "RadioButton", "Button")


def maps_dir(folder=None):
    return folder or os.path.join(data_dir("petitions"), "forms")


def map_problems(m):
    """What is wrong with one map - [] when it can be used. A map is krokai's own data: a problem is exit 1."""
    out = []
    if not isinstance(m, dict) or m.get("schema") != SCHEMA:
        return ["schema is not %d" % SCHEMA]
    for k in ("form", "edition", "edition_text", "incident"):
        if not isinstance(m.get(k), str) or not m[k].strip():
            out.append("«%s» is missing" % k)
    if out:
        return out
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
        for k in ("person", "part", "item"):
            if not (f.get(k) or "").strip():
                out.append("widget %r states no «%s»" % (w, k))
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
    """(maps, problems): every `*.json` map in the forms folder, each checked by `map_problems`."""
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
    return maps, problems


def recognize(info, maps):
    """(map, None) when page 1 prints a map's edition line AND the widget names are that map's, exactly; else (None, why)."""
    ed = (info.get("editions") or [""])[0]
    if not ed:
        return None, "page 1 prints no edition line krokai reads («Form <id> Edition <mm/dd/yy>»)"
    cands = [m for m in maps if " ".join(m["edition_text"].split()) == ed]
    if not cands:
        return None, "no map for «%s» - krokai maps %s" % (ed, ", ".join("%s %s" % (m["form"], m["edition"])
                                                                         for m in maps) or "no form")
    m, names = cands[0], set(info.get("names") or ())
    want = set(m["widgets"])
    if names != want:
        miss, extra = sorted(want - names), sorted(names - want)
        eg = (miss or extra)[0].rsplit(".", 1)[-1]
        return None, ("page 1 prints «%s», but its boxes are not the ones krokai's map of that edition lists (%d of "
                      "the map's missing, %d not in it - e.g. %s): a box could be another one, so nothing was read"
                      % (ed, len(miss), len(extra), eg))
    return m, None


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


def read(folder, rel):
    """Read every PDF under `folder` (a matter's forms) against krokai's maps. `rel(path)` prints a path. Returns
    {"occurrences", "coverage" (lines), "defects", "unread", "missing", "input", "compared"}."""
    res = {"occurrences": [], "coverage": [], "defects": [], "unread": [], "missing": [], "compared": 0,
           "input": {"dir": rel(folder), "present": os.path.isdir(folder), "files": []}}
    if not os.path.isdir(folder):
        res["missing"].append({"what": "forms", "file": rel(folder),
                               "line": "--forms %s: no such folder - nothing was compared" % rel(folder)})
        return res
    maps, problems = load_maps()
    for p in problems:
        res["defects"].append({"what": "forms-map", "line": p})
    pdfs = []
    for root_dir, subdirs, files in os.walk(folder):
        subdirs.sort()
        pdfs += [os.path.join(root_dir, f) for f in sorted(files) if f.lower().endswith(".pdf")]
    if not pdfs:
        res["missing"].append({"what": "forms", "file": rel(folder),
                               "line": "--forms %s holds no PDF - nothing was compared" % rel(folder)})
        return res
    for path in pdfs:
        r_ = rel(path)
        res["input"]["files"].append(r_)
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
        res["compared"] += 1
        ed = info["editions"][0]
        two = info["fitz"] is not None and info["pypdf"] is not None
        engines = "PyMuPDF and pypdf" if two else ("PyMuPDF only" if info["fitz"] is not None else "pypdf only")
        page_of = {x["name"]: x["page"] for x in info["rows"]}
        empty, read_n = [], 0
        for f in m["fields"]:
            w = f["widget"]
            fv = info["fitz"].get(w) if info["fitz"] is not None else None
            pv = info["pypdf"].get(w) if info["pypdf"] is not None else None
            if two and (fv or "").strip() != (pv or "").strip():
                res["unread"].append({"file": r_, "line": "%s: the two PDF engines read %s («%s», %s) differently - "
                                                         "PyMuPDF «%s», pypdf «%s»; not compared" % (
                                          r_, f["card"], f["item"], w.rsplit(".", 1)[-1], fv or "", pv or "")})
                continue
            v = ((fv if fv is not None else pv) or "").strip()
            if not v:
                empty.append(f["item"])
                continue
            read_n += 1
            o = {"id": "form:%s:%s" % (r_, w.rsplit(".", 1)[-1]), "field": f["card"], "base": f["card"],
                 "kind": CF.KIND[f["card"]], "how": "form", "raw": v,
                 "source": {"form": m["form"], "edition": m["edition"], "file": r_, "page": page_of.get(w) or "-",
                            "widget": w, "person": f["person"], "part": f["part"], "item": f["item"],
                            "format": f.get("format"), "engines": engines}}
            if o["kind"] == "date":
                o["readings"] = form_readings(v, f["format"])
            res["occurrences"].append(o)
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
        line += "; empty: %s" % ", ".join(empty) if empty else ""
        res["coverage"].append(line)
        if by:
            res["coverage"].append("  another person's filled box(es), never read as the client's: %s"
                                   % ", ".join("%s %d" % kv for kv in sorted(by.items())))
        if rest:
            res["coverage"].append("  %d other filled box(es) not in krokai's map (more fields and forms wait)" % rest)
        if boxes:
            res["coverage"].append("  %d ticked checkbox(es) - krokai reads no checkbox" % len(boxes))
        odd = sorted({e for e in info["editions"][1:] if e and e != ed})
        if odd:
            res["coverage"].append("  🟡 a page prints another edition line (%s) - every page of a form comes from one "
                                   "edition" % ", ".join(odd))
    return res
