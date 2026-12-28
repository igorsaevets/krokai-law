"""krokai petition map - every criterion and prong of a matter's category in one view, never a verdict (K393).

WHY (2026-12-17). An attorney's first step on a new matter is the evaluation of the criteria: which look real, which
category fits. krokai answered one criterion at a time (`petition status <criterion>`), and the whole-category
`petition status` lists what the sections argue, not what the matter holds slot by slot. Since K377c every EB-1A, O-1A
and NIW criterion but the salary has evidence slots, so one view can show real cells: the facts that hold each slot,
the companions still empty, the questionnaire's answer, the request list's line - and the word a person wrote there
(none / unavailable / not-needed, with «by:» and the reason: the one record of a «named empty» there is, CX-U1).

WHAT IT NEVER SAYS. A table across criteria reads as advice (both K389 agents: UPL, 8 CFR 292), and «a mostly empty
map reads as findings» (10 of the 11 K377 architecture opinions). So: presence only, its first and last line say so; no
score, no «met», no count of criteria toward the category's threshold (`petition status` keeps that line, beside what
the sections argue); a row with no slots in krokai's data says so (MM-U2), never a blank; every word this module
prints passes the slot stop-list (`slots.STOP_WORDS`) - pinned.

WHAT IT READS - nothing is stored (K401's rule). The fact bank through `slots.report` (the row source, H4-16); the
questionnaire's answers and the request list's states through their own readers; the petition workspace's
declarations (`criteria._Space`). The category: `--category`, else the workspace's, the questionnaire's, the request
list's. Another category's map of the same matter reads the same facts - a slot id means the same thing in every
category (the twin rule, K377b) - while the questionnaire, the request list and the sections are read only when they
are written for the map's category: their ids are another category's questions otherwise.

THE PRONGS. A prong whose own item carries slots has a row of cells like a criterion's (K440x, decision K440w D1):
Matter of Dhanasar's first prong focuses on the specific endeavor (26 I&N Dec. at 889) - one thing an anchor holds - and
on K440v's invented sample its row read «no slots» beside seven records a reader needed set side by side. The second
and third prongs take no slots (K377c, decision 1: each is weighed from several kinds of evidence): the intake kit asks
about them in questions and documents whose «why» / «rule» cites the prongs' own addresses. The map lists those once,
under the rows that cite them, with their states - and names no prong per question: which answer argues which prong is
the drafter's."""
from __future__ import annotations

import json
import os

from . import slots as S

__all__ = ["SCHEMA", "REFERENCE", "build", "render", "run", "json_schema"]

SCHEMA = 1
REFERENCE = "krokai agents --map-json"
NO_SLOTS = "no slots in krokai's data - nothing here was checked"
# the row groups whose data may hold evidence slots (`slots._crit` resolves each): K439c6 the one-time route, K439z3b
# comparable evidence, K440c2 the base - its degree, the degree's evaluation and the jobs after it (K440b D10); K440x a
# prong whose own item carries slots (K440w D1: the first prong reads the endeavor)
SLOT_GROUPS = ("base", "criteria", "threshold", "comparable", "prongs")
COMPARES = ("no slots: it compares two figures (the petitioner's and the field's) - `krokai petition status %s` sets "
            "them side by side")
# K439u2-b (K439u2 P5): a salary criterion holds slots now (the own side's record) - its row keeps the comparison's
# pointer beside the cells, so the map still says where the two figures are set side by side
COMPARED = ("it compares two figures (the petitioner's and the field's) - `krokai petition status %s` sets them side by "
            "side; its slots hold the record of the petitioner's own pay")
# K440x: printed only beside a prong whose item carries no slots - the second and third (K377c decision 1); the first's
# row has cells once its item carries slots (K440w D1)
PRONG = ("no slots: a prong rests on several kinds of evidence - the questionnaire and the request list ask about it in "
         "the blocks listed under the prongs")
TOGETHER = ("the questionnaire and the request list ask about %s together (their «why» / «rule» cites the address "
            "those rows share) - which answer or document argues which of them is the drafter's:")
GROUPS = {"base": "base eligibility", "threshold": "the one-time achievement", "criteria": "criteria",
          "comparable": "comparable evidence", "prongs": "prongs", "final_merits": "the final merits step"}
Q_STATES = ("answered", "empty", "no-block", "not-read")
Q_SAY = {"answered": "answered", "empty": "not answered yet",
         "no-block": "no block in the file - `krokai questionnaire make --update` adds it", "not-read": "not read"}
R_STATES = ("missing", "linked", "incomplete", "unconfirmed", "defect", "received", "none", "unavailable",
            "not-needed", "no-block", "not-read")
R_SAY = {"missing": "missing", "linked": "linked, not taken in", "incomplete": "received, something to finish",
         "unconfirmed": "waiting for a person", "defect": "to fix", "received": "received",
         "no-block": "no line in the file - `krokai requests make --update` adds it", "not-read": "not read"}


# ============================================================================================ what it reads
def _requests_category(cfg):
    from . import questionnaire as Q
    from . import request_list as R
    p = R._path(cfg, None)
    if not os.path.isfile(p):
        return None
    with open(p, "rb") as fh:
        return Q.parse(fh.read().decode("utf-8-sig", errors="replace"), head=R.HEAD).get("category")


def category_of(cfg, cid=None):
    """(category id, where it came from) - `--category`, else the petition workspace's, the questionnaire's, the
    request list's; (None, None) when none names one."""
    if cid:
        return cid, "--category"
    from . import questionnaire as Q
    from . import request_list as R
    for c, where in ((Q._workspace_category(cfg), "the petition workspace"),
                     (R._questionnaire_category(cfg), "the questionnaire"),
                     (_requests_category(cfg), "the request list")):
        if c:
            return c, where
    return None, None


def _questionnaire(cfg, cid):
    from . import questionnaire as Q
    p = Q._path(cfg, None)
    out = {"file": Q._rel(p, cfg.root), "exists": os.path.isfile(p), "category": None, "read": False}
    if out["exists"]:
        with open(p, "rb") as fh:
            parsed = Q.parse(fh.read().decode("utf-8-sig", errors="replace"))
        out["category"] = parsed.get("category")
        out["read"] = out["category"] == cid
        out["_answers"] = parsed["answers"] if out["read"] else {}
    return out


def _requests(cfg, cid):
    from . import request_list as R
    code, rep, rel, lines = R.state(cfg)
    out = {"file": rel, "exists": code != 3, "category": (rep or {}).get("category"), "read": False}
    if rep is None and code != 3:
        out["problem"] = (lines or ["?"])[0].lstrip("🔴 ").strip()
    elif rep is not None:
        out["read"] = rep["category"] == cid
        if out["read"]:
            out["_lines"] = {it["line_id"]: it for it in rep["lines"]}
            out["_gone"] = set(rep["missing_blocks"])
    return out


def _workspace(cfg, cid, bank=None):
    from .criteria import _Space
    sp = _Space(cfg)
    rc = sp.load(lambda *a, **k: None, need_category=False)
    out = {"exists": bool(sp.mp and os.path.isfile(sp.mp)), "category": None, "read": False, "sections": 0}
    if out["exists"] and rc:
        out["problem"] = "the workspace could not be read - `krokai petition status` names why"
    elif out["exists"]:
        out["category"] = (sp.m or {}).get("category")
        out["read"] = out["category"] == cid
        out["sections"] = len(sp.secs)
        out["_argued"] = sp.argued() if out["read"] else {}
        out["_empty"] = sp.unwritten() if out["read"] else set()      # K335: declared, no letter text yet
        out["_secs"] = list(sp.secs) if out["read"] else []          # K440c4: the base routes they declare
        # K394e3 (design K394e2 D10): what each section's evidence block declares - the join the exhibit index compares
        # with the list, from its one home
        out["_declared"] = sp.declared(bank or {}) if out["read"] else {}
    return out


def _kit_items(kit, cid, addrs):
    """The kit's single questions and its documents asked in this category whose «why» / «rule» is one of `addrs` - a
    criterion document is listed under its criterion line instead (K377 part 2), a group's fields are not read here."""
    qs, ds = [], []
    for s in kit.get("sections") or ():
        for it in s.get("items") or ():
            if not isinstance(it, dict) or "note" in it or "group" in it:
                continue
            if (it.get("for") is None or cid in it["for"]) and it.get("why") in addrs:
                qs.append(it["id"])
    for d in kit.get("documents") or ():
        if isinstance(d, dict) and not d.get("criterion") and (d.get("for") is None or cid in d["for"]) \
                and d.get("rule") in addrs:
            ds.append(d["id"])
    return qs, ds


def _q_cell(qid, qn):
    if not qn["read"]:
        return {"id": qid, "state": "not-read"}
    a = qn["_answers"].get(qid)
    if a is None:
        return {"id": qid, "state": "no-block"}
    return {"id": qid, "state": "answered" if (a.get("text") or "").strip() else "empty", "by": list(a.get("by") or [])}


def _r_cell(rid, rq):
    if not rq["read"]:
        return {"id": rid, "state": "not-read"}
    it = rq["_lines"].get(rid)
    if it is None:
        return {"id": rid, "state": "no-block"}
    return {"id": rid, "state": it["state"], "files": it["count"], "by": list(it.get("by") or []),
            "reason": it.get("reason") or "", "notes": list(it.get("notes") or []),
            # K411: the files in the document's place (`instead:`) and the files a person sent back (`returned:`)
            "instead": len(it.get("instead") or ()), "returned": [dict(x) for x in it.get("returned") or ()]}


def _reg(cell, notes):
    """K380e3: a held cell with the letters register's note on its exhibit («register»), when one stands."""
    if (notes or {}).get(cell["exhibit"]):
        cell["register"] = notes[cell["exhibit"]]
    return cell


def _cells(rep, notes=None):
    """A slot criterion's cells, from `slots.report`'s dict: the anchor's facts, each companion's held and empty; a
    fact sliced from a letter carries the letters register's note (`notes`, K380e3)."""
    anc = rep["anchor"]
    out = {"anchor": {"slot": anc["id"], "label": anc.get("label") or anc["id"],
                      "held": [_reg({"fact": d["id"], "exhibit": d["exhibit"], "date": S._dated(anc, d["values"])},
                                    notes) for d in rep["anchors"]]},
           "companions": [], "named": list(rep["named"]), "client_questions": list(rep["questions"])}
    for s in rep["slots"]:
        if s["kind"] != "companion":
            continue
        info = rep["companions"].get(s["id"]) or {}
        b = info.get("bind")
        c = {"slot": s["id"], "label": s.get("label") or s["id"], "per": (b.get("noun") or b["id"]) if b else None,
             "held": [], "empty_for": []}
        if b:
            for g in info.get("groups") or ():
                c["held"] += [_reg({"fact": f["id"], "exhibit": f["exhibit"], "for": g["label"]}, notes)
                              for f in g["facts"]]
                if not g["facts"] and not g.get("not_asked"):   # K439m: not asked for a name (its anchors' kind)
                    c["empty_for"].append(g["label"])
        elif s.get("per") == "matter":      # K440c5 (K440b D4): bound to nothing - held once in the matter, or empty
            c["matter"] = True
            c["held"] += [_reg({"fact": f["id"], "exhibit": f["exhibit"], "for": "the matter"}, notes)
                          for f in info.get("matter") or ()]
            if not info.get("matter") and not (info.get("not_asked") or {}).get("matter"):
                c["empty_for"].append("the matter")
        else:
            for a, mine in info.get("by_anchor") or ():
                c["held"] += [_reg({"fact": f["id"], "exhibit": f["exhibit"], "for": a["id"]}, notes) for f in mine]
                if not mine and a["id"] not in (info.get("not_asked") or {}):   # K439i: not asked for this anchor
                    c["empty_for"].append(a["id"])
        out["companions"].append(c)
    return out


def build(cfg, cid=None, folder=None):
    """The map as a dict (`--json` prints it whole), or (None, why, exit code) when there is no category to map."""
    from . import __version__
    from . import questionnaire as Q
    from .criteria import _evidence_live, _filed_day, _letter_notes, _registered_letters, _seen, ids
    from .petitions import load
    from .sentinel import SENTINEL
    c, where = category_of(cfg, cid)
    if not c:
        return None, ("which category? `--category <id>` (`krokai library --category` lists them) - or start the "
                      "petition workspace (`krokai petition init <category>`) or the questionnaire (`krokai "
                      "questionnaire make --category <id>`): either names it"), 2
    try:
        cat = load(c, folder)
        rows_ids = ids(cat)
        kit = Q.load_kit(folder)
    except ValueError as exc:
        return None, str(exc), 2
    from .facts import read_bank
    bank_rel = cfg.get("fact_bank")
    fbank = read_bank(cfg.abs(bank_rel)) if bank_rel else None
    live = _evidence_live(cfg)
    qn, rq, ws = _questionnaire(cfg, c), _requests(cfg, c), _workspace(cfg, c, fbank)
    from .exhibit_check import id_key
    reps = {}                    # K380e3: every slot report first - the letters register is read once for the map
    filed, letters = _filed_day(cfg), _registered_letters(cfg)          # K439c4: read once, beside every report
    for i, g, lab, addrs in rows_ids:
        # K439c6: one-time; K439z3b (K439z3 E2): comparable evidence's slots too; K440c2: the base's (its degree)
        sl = S.slots_of(cat, i) if g in SLOT_GROUPS and S._crit(cat, i) else []
        if sl and S.anchor_of(sl):
            reps[i] = S.report(cfg, cat, i, fbank, live, filed, letters,    # K439g2; K440c4: the base's routes
                               _seen(cfg, cat, i, fbank, ws.get("_secs")))
    notes, why = _letter_notes(cfg, list(reps.values()))
    rows = []
    for i, g, lab, addrs in rows_ids:
        crit = S._crit(cat, i) if g in SLOT_GROUPS else None
        sl = S.slots_of(cat, i) if crit else []
        row = {"id": i, "group": g, "label": lab, "addresses": list(addrs),
               "argued_in": list(ws["_argued"].get(i, [])) if ws["read"] else None,
               "no_text_yet": [n for n in ws["_argued"].get(i, []) if n in ws["_empty"]] if ws["read"] else None}
        # 🔴 K394e3 (design K394e2 D10): the exhibits those sections' evidence blocks declare - an agent rebuilt this join
        # from the section files; null with no workspace of the category, as «argued_in» (AIP-180: a key's presence
        # carries meaning, so it is always there)
        row["exhibits_declared"] = None
        if ws["read"]:
            pairs = [p for n in ws["_argued"].get(i, []) for p in ws["_declared"].get(n, ())]
            row["exhibits_declared"] = sorted({x for _f, x in pairs if x}, key=id_key)
            lost = sorted({f for f, x in pairs if f and not x})
            if lost:
                row["facts_no_exhibit"] = lost
        qids = []
        if sl and S.anchor_of(sl):
            rep = reps[i]
            row["slots"] = "data"
            if (crit or {}).get("compares"):
                row["note"] = COMPARED % i
            row.update(_cells(rep, notes))
            if rep["anchor"].get("question"):
                qids = ["crit-%s-%s" % (i, rep["anchor"]["id"])]
        else:
            row["slots"] = "compares" if (crit or {}).get("compares") else "none"
            row["note"] = COMPARES % i if row["slots"] == "compares" else PRONG if g == "prongs" else NO_SLOTS
            row["facts_for_it"] = S.banked_for(fbank, i)
        kq, kd = _kit_items(kit, c, addrs)
        row["questions"] = [_q_cell(x, qn) for x in qids + kq]
        row["requests"] = [_r_cell(x, rq) for x in qids + kd]
        rows.append(row)

    def public(d):
        return {k: v for k, v in d.items() if not k.startswith("_")}
    reads = {"fact_bank": {"file": bank_rel, "exists": fbank is not None, "facts": len(fbank or {})},
             "questionnaire": public(qn), "requests": public(rq), "workspace": public(ws)}
    if why:                                                  # K380e3: named only when it could not be read
        reads["letters_register"] = {"problem": why}
    out = {"generated_by": SENTINEL, "krokai": __version__, "schema": SCHEMA, "reference": REFERENCE,
           "category": c, "title": cat.get("title") or c, "category_from": where, "presence": S.PRESENCE,
           "reads": reads, "rows": rows}
    from . import request_list as R
    from . import seen
    homes = R.category_homes(cfg, folder)                    # K405c2 (D9): only when the homes disagree
    line = seen.category_line(homes)
    if line:
        out["category_homes"] = dict(homes, line=line)
    return out, None, 0


# ============================================================================================ the printout
def _reads_line(m):
    r = m["reads"]
    bits = ["facts: %s" % ("%s (%d)" % (r["fact_bank"]["file"], r["fact_bank"]["facts"]) if r["fact_bank"]["exists"]
                         else "none banked yet")]
    for key, name in (("questionnaire", "questionnaire"), ("requests", "request list")):
        x = r[key]
        if not x["exists"]:
            bits.append("%s: none in this matter" % name)
        elif x.get("problem"):
            bits.append("%s: %s - not read (%s)" % (name, x["file"], x["problem"]))
        elif not x["read"]:
            bits.append("%s: %s is written for %s - not read for this map" % (name, x["file"], x["category"] or
                                                                               "no category"))
        else:
            bits.append("%s: %s" % (name, x["file"]))
    w = r["workspace"]
    if not w["exists"]:
        bits.append("petition workspace: none")
    elif w.get("problem"):
        bits.append("petition workspace: %s" % w["problem"])
    elif not w["read"]:
        bits.append("petition workspace: written for %s - its sections not read for this map" % (w["category"] or
                                                                                                 "no category"))
    else:
        bits.append("petition workspace: %d section(s)" % w["sections"])
    if r.get("letters_register"):                            # K380e3: only when it could not be read
        bits.append("letters register: not read (%s)" % r["letters_register"]["problem"])
    return "reads - " + " · ".join(bits)


def _rg(f):
    return "; %s" % f["register"] if f.get("register") else ""


def _held(facts):
    # «F-001 (<exhibit>, <date>)»: the comma matters - an exhibit id «A-<n>» and an ISO date joined by a space read as an
    # A-number to `gate` (the publish scan caught it in K393's own pins), and the map is a text an assistant may paste on
    return ", ".join("%s (%s, %s%s)" % (f["fact"], f["exhibit"], f["date"], _rg(f)) for f in facts)


def _held_for(facts):
    return ", ".join("%s (%s, %s%s)" % (f["for"], f["fact"], f["exhibit"], _rg(f)) for f in facts)


_EMPTY_ANCHOR = "nothing is banked in its anchor slot"      # slots.report's own line - the cell already says «empty»


def _q_line(cell):
    return "%s %s" % (cell["id"], Q_SAY[cell["state"]])


def _r_line(cell):
    s = cell["state"]
    if s == "received":
        txt = "received (%d file%s)" % (cell["files"], "" if cell["files"] == 1 else "s")
    elif s == "unconfirmed" and cell.get("notes"):
        txt = "%s - %s" % (R_SAY[s], cell["notes"][0])      # «an agent wrote «none» - a person confirms it»
    else:
        txt = R_SAY.get(s, s)
    if s in ("none", "unavailable", "not-needed") and cell.get("by"):
        txt += " - by: %s" % ", ".join(cell["by"])
    if cell.get("reason"):
        txt += " - reason: %s" % cell["reason"]
    if cell.get("instead"):                                 # K411
        txt += " - in its place: %d file%s" % (cell["instead"], "" if cell["instead"] == 1 else "s")
    if cell.get("returned"):
        txt += " - sent back: %s" % "; ".join(x["reason"] or x["file"] for x in cell["returned"])
    return "%s %s" % (cell["id"], txt)


def _row_lines(row, m):
    head = "  %s - %s" % (row["id"], row["label"])
    if row["argued_in"] is not None:
        from .criteria import _where                  # K335: «declared in ... - no text yet» for an empty section
        head += " · %s" % (_where(row["argued_in"], row.get("no_text_yet") or ()) if row["argued_in"]
                           else "no section argues it")
    out = [head]
    if row["slots"] == "data":
        a = row["anchor"]
        if row.get("note"):
            out.append("     %s" % row["note"])
        out.append("     %s (anchor): %s" % (a["slot"], ("%d held - %s" % (len(a["held"]), _held(a["held"])))
                                             if a["held"] else "empty"))
        for c in row["companions"]:
            kind = ("once in the matter" if c.get("matter") else "one dossier per %s" % c["per"] if c["per"]
                    else "one per %s" % a["slot"])
            if not a["held"] and not c["held"] and not c.get("matter"):     # K440c5: asked whatever the anchors hold
                said = "nothing to hold yet - no %s is banked" % a["slot"]
            else:
                bits = (["held for %s" % _held_for(c["held"])] if c["held"] else []) + (
                    ["empty for %s" % ", ".join(c["empty_for"])] if c["empty_for"] else [])
                said = " · ".join(bits) or "empty"
            out.append("     %s (companion, %s): %s" % (c["slot"], kind, said))
        named = [x for x in row["named"] if not x.startswith(_EMPTY_ANCHOR)]
        if named:
            out.append("     named: %d line(s) to read - krokai petition status %s" % (len(named), row["id"]))
    else:
        out.append("     %s" % row["note"])
        if row.get("facts_for_it"):
            out.append("     facts banked for it (their «Criterion» names it): %s" % ", ".join(row["facts_for_it"]))
    return out


def _kit_lines(cells_q, cells_r, m):
    out = []
    reads = m["reads"]
    if cells_q and reads["questionnaire"]["read"]:
        out.append("       questionnaire: %s" % " · ".join(_q_line(c) for c in cells_q))
    if cells_r and reads["requests"]["read"]:
        out.append("       request list: %s" % " · ".join(_r_line(c) for c in cells_r))
    return out


def render(m):
    """The console lines of `krokai petition map`: presence first and last; each group's rows in `criteria.ids`'s
    order; the kit's questions and lines under the row that names them, or once under the rows citing the same
    address (the prongs)."""
    out = ["krokai petition map · %s (%s) · the category from %s" % (m["title"], m["category"], m["category_from"]),
           m["presence"], _reads_line(m)]
    if (m.get("category_homes") or {}).get("line"):              # K405c2 (D9)
        out.insert(1, m["category_homes"]["line"])
    rows = m["rows"]
    group = None
    k = 0
    while k < len(rows):
        row = rows[k]
        if row["group"] != group:
            group = row["group"]
            out.append("")
            out.append(GROUPS.get(group, group))
        out += _row_lines(row, m)
        if row["slots"] == "data":
            own = [c for c in row["questions"] if c["id"].startswith("crit-")]
            own_r = [c for c in row["requests"] if c["id"].startswith("crit-")]
            out += [ln.replace("       ", "     ", 1) for ln in _kit_lines(own, own_r, m)]
            rest_q = [c for c in row["questions"] if not c["id"].startswith("crit-")]
            rest_r = [c for c in row["requests"] if not c["id"].startswith("crit-")]
        else:
            rest_q, rest_r = row["questions"], row["requests"]
        same = [row]
        while (k + 1 < len(rows) and rows[k + 1]["group"] == group and rest_q + rest_r
               and ((rows[k + 1]["slots"] == row["slots"] == "none"
                     and [c["id"] for c in rows[k + 1]["questions"]] == [c["id"] for c in row["questions"]]
                     and [c["id"] for c in rows[k + 1]["requests"]] == [c["id"] for c in row["requests"]])
                    # K440x2: a prong holding its own slots (the first prong's endeavor) still shares the kit's prong
                    # questions and lines with the others - listed ONCE under the rows citing the same address, never
                    # under its own row and again under the next (K393: «no prong per question»)
                    # K440z3: the second prong holds its own slots too - a prong joins on the shared kit questions and
                    # lines alone (its own «crit-» lines print under its row), or the blocks printed twice (arm z3)
                    or (group == "prongs" and row["slots"] == "data"
                        and [c["id"] for c in rows[k + 1]["questions"] if not c["id"].startswith("crit-")]
                        == [c["id"] for c in rest_q]
                        and [c["id"] for c in rows[k + 1]["requests"] if not c["id"].startswith("crit-")]
                        == [c["id"] for c in rest_r]))):
            k += 1
            same.append(rows[k])
            out += _row_lines(rows[k], m)
            if rows[k]["slots"] == "data":
                out += [ln.replace("       ", "     ", 1) for ln in _kit_lines(
                    [c for c in rows[k]["questions"] if c["id"].startswith("crit-")],
                    [c for c in rows[k]["requests"] if c["id"].startswith("crit-")], m)]
        if rest_q or rest_r:
            if len(same) > 1:
                out.append("     " + TOGETHER % ", ".join(r["id"] for r in same))
            out += _kit_lines(rest_q, rest_r, m)
        k += 1
    if any(f.get("register") for r in rows if r["slots"] == "data"
           for f in r["anchor"]["held"] + [x for c in r["companions"] for x in c["held"]]):
        from .letter_register import SLOT_FOOT                  # K380e3: once, where a fact carries the note
        out += ["", SLOT_FOOT]
    out += ["", m["presence"]]
    tail = "one row in full: krokai petition status <id>"
    if not m["reads"]["workspace"]["read"]:
        tail += " (it reads the petition workspace: `krokai petition init %s`)" % m["category"]
    out.append(tail + " · every cell as JSON: krokai petition map --json (keys: %s)" % REFERENCE)
    return out


def run(cfg, category=None, as_json=False, printer=print, folder=None):
    """`krokai petition map`: 0 once it ran - a view, never a gate; 2 no category to map (or an unknown one)."""
    m, why, code = build(cfg, category, folder)
    if m is None:
        printer("🔴 %s" % why)
        return code
    if as_json:
        printer(json.dumps(m, ensure_ascii=False, indent=1))
    else:
        for ln in render(m):
            printer(ln)
    return 0


# ============================================================================================ the reference
CELL_Q = (
    ("id", "string", True, "the questionnaire block's id (`crit-<criterion>-<slot>`, or a kit question's id)"),
    ("state", "string", True, " ".join("«%s» - %s." % (s, Q_SAY[s]) for s in Q_STATES)),
    ("by", "array", False, "the speakers the answer's «by:» names"),
)
CELL_R = (
    ("id", "string", True, "the request line's id (a criterion line `crit-<criterion>-<slot>`, or a kit document's id)"),
    ("state", "string", True, "the line's state as `krokai requests` derives it, or «no-block» (the file lacks the line) "
                              "/ «not-read» (no request list for this category); none / unavailable / not-needed are "
                              "a person's word"),
    ("files", "integer", False, "how many files the line links"),
    ("by", "array", False, "who wrote the line's text («by:»): attorney, staff, client or agent"),
    ("reason", "string", False, "the words after none / unavailable / not-needed"),
    ("notes", "array", False, "what `krokai requests` names on the line"),
    ("instead", "integer", False, "how many files stand in the document's place (`instead:` rows under none / "
                                  "unavailable)"),
    ("returned", "array", False, "the files a person sent back, each {file, reason} (`returned:` rows) - they count "
                                 "as nothing"),
)
FACT = (
    ("fact", "string", True, "the fact id in the fact bank"),
    ("exhibit", "string", True, "the exhibit the fact was sliced from"),
    ("date", "string", False, "an anchor fact's date or period value, «undated» when it holds none"),
    ("for", "string", False, "a companion fact: the anchor's name (a dossier per name) or the anchor fact it serves"),
    ("register", "string", False, "the letters register's note on the fact's exhibit (K380e3): what a person recorded - "
                                  "signer, CV, ties, a change since stated -, «excluded as not a support statement», or "
                                  "«no register line» for a letter nobody registered; absent when no register line names "
                                  "the exhibit and no draft or fact calls it a letter. A line to read, never a verdict"),
)
ROW = (
    ("id", "string", True, "the criterion or structural id (`criteria.ids`: base, one-time, the criteria, comparable, "
                           "prong-N, final-merits)"),
    ("group", "string", True, "base, threshold, criteria, comparable, prongs or final_merits"),
    ("label", "string", True, "the category data's label"),
    ("addresses", "array", True, "the law addresses the category data names for it"),
    ("argued_in", ["array", "null"], True, "the sections that declare they argue it; null when no petition workspace "
                                          "of this category was read"),
    ("no_text_yet", ["array", "null"], True, "of those sections, the ones that hold no letter text yet - declared, "
                                            "not argued (K335); null when no petition workspace of this category was "
                                            "read"),
    ("exhibits_declared", ["array", "null"], True, "the exhibit ids the evidence blocks of those sections name (`krokai "
                                                  "petition choose`), in id order - a fact id the fact bank holds stands "
                                                  "for the exhibit it was sliced from; [] when they declare none; null "
                                                  "when no petition workspace of this category was read (K394e3)"),
    ("facts_no_exhibit", "array", False, "only when there are some: the fact ids those blocks declare whose fact bank "
                                         "entry names no exhibit - left out of «exhibits_declared», as the exhibit "
                                         "index comparison leaves them (K394e3)"),
    ("slots", "string", True, "«data» - the row has evidence slots; «none» - krokai's data has no slots for it, "
                              "nothing was checked; «compares» - it compares two figures (`petition status <id>`)"),
    ("note", "string", False, "the sentence printed for a row without slots, or beside a salary criterion's cells"),
    ("anchor", "object", False, "slots «data»: the anchor slot and the facts that hold it"),
    ("companions", "array", False, "slots «data»: each companion slot - the facts held and the anchors (or names) it "
                                   "holds nothing for"),
    ("named", "array", False, "slots «data»: the lines `petition status <id>` names to read (🟡) - listed, never "
                              "weighed"),
    ("client_questions", "array", False, "slots «data»: the questions krokai would put to the client for what is empty"),
    ("facts_for_it", "array", False, "a row without slots: fact ids whose «Criterion» names it"),
    ("questions", "array", True, "the questionnaire blocks for the row, with their states"),
    ("requests", "array", True, "the request list's lines for the row, with their states"),
)
TOP = (
    ("generated_by", "string", True, "krokai's tool-output marker (as in result.json)"),
    ("krokai", "string", True, "the krokai version that computed it"),
    ("schema", "integer", True, "the format's number: it rises when a described key is removed, renamed, or changes "
                                "type or meaning; keys may be added without it"),
    ("reference", "string", True, "the command that prints this reference"),
    ("category", "string", True, "the petition category mapped"),
    ("title", "string", True, "the category's title"),
    ("category_from", "string", True, "where the category came from: --category, the petition workspace, the "
                                      "questionnaire or the request list"),
    ("presence", "string", True, "what the map is: presence, never adequacy - the attorney decides"),
    ("category_homes", "object", False, "K405c2: present only when the matter's homes of its category disagree - the "
                                        "attorney's questionnaire answer, the workspace, the questionnaire's and the "
                                        "request list's headers: {builds_with, from, homes: [{home, value, file, ...}], "
                                        "line}; a person decides which stands, krokai changes none"),
    ("reads", "object", True, "what was read: the fact bank, the questionnaire, the request list and the petition "
                              "workspace - each with whether it exists and whether it was read for this category"),
    ("rows", "array", True, "one row per id of the category, in `criteria.ids`'s order - never a score, a «met» or "
                            "a count toward the threshold"),
)


def json_schema():
    """The reference of `krokai petition map --json` as a JSON Schema (draft 2020-12) document, generated from the
    tables above (K400's and K401's way)."""
    from .resultjson import _obj
    fact = _obj(FACT, "a fact that holds a slot")
    row = _obj(ROW, "one criterion or structural id", {
        "questions": {"items": _obj(CELL_Q, "a questionnaire block", {"state": {"enum": list(Q_STATES)}})},
        "requests": {"items": _obj(CELL_R, "a request line", {"state": {"enum": list(R_STATES)}})},
        "anchor": {"properties": {"held": {"type": "array", "items": fact}}},
        "slots": {"enum": ["data", "none", "compares"]}})
    top = _obj(TOP, None, {"rows": {"items": row}, "schema": {"const": SCHEMA}})
    top.update({"$schema": "https://json-schema.org/draft/2020-12/schema", "title": "krokai petition map --json",
                "description": "Every criterion and prong of the matter's category with what the matter holds for "
                               "each: the slots' facts, the questionnaire's blocks, the request list's lines. Computed "
                               "on every call, never stored; presence, never adequacy. Every object allows keys it "
                               "does not describe (a newer krokai may add them)."})
    return top
