# -*- coding: utf-8 -*-
"""`krokai notice add | declare | N1` - a received notice taken into the matter, and what a person declares on it (K310h).

K310 part 2, second build (design K310b D2-D4, D6, D7, D9, D10; ROADMAP «(8)» row 8.17). K310g built the reader
(`notice.py`): it prints what a notice prints and writes nothing. This module makes a notice part of the matter:

- `add` takes the notice's file into the matter's evidence record (`.krokai/evidence.jsonl`: sha256, size, who handed
  the FILE in, the day received) with the notice's id on the line - written by this command alone, as `capture` alone
  writes a capture - and registers the notice in `.krokai/notices.jsonl`: its kind AS A PERSON STATES IT (krokai never
  infers it), the forms it concerns, the notice it follows. Every reader of the evidence record re-hashes the file, so
  an edited or swapped notice reads red in `evidence`, `check` and `close`; no reader takes it for an exhibit (it has no
  exhibit id and stands outside every exhibits folder) or for a source a filed quotation passes on.
- `declare` records the due line, the notice date, the service line and each request item as a SLICE of the notice's
  own text between a person's anchors (`bank add`'s slicing: an anchor that stands twice is refused, never the first
  occurrence taken). A date is never typed: what is declared is the words the notice prints.
- `krokai notice N1` reads the declared state again from the files as they are now: exit 0 only when the file reads
  whole and unchanged and the due line, the notice date and at least one item are declared.

🔴 No date is ever computed (D6). One line marked NON-OPERATIVE sets the number of days between the two printed dates
beside the longest period the rules krokai holds allow - printed only when the printed period is LONGER (or the due
date stands before the notice date): a pointer to read both dates on the page, never a deadline. 8 C.F.R. §
103.2(b)(8)(iv) (read 2026-12-28): «in no case shall the maximum response period provided in a request for evidence
exceed twelve weeks, nor shall the maximum response time provided in a notice of intent to deny exceed thirty days»;
8 C.F.R. § 103.8(b): 3 days added when a notice is served by mail; 1 USCIS-PM E.6 (copies of 2026-12-18 and
2026-12-29): thirty days for an RFE on Form I-539 or I-601A. Before PA-2026-05 (August 5, 2026) USCIS gave notices
mailed abroad an additional 14 days, and krokai holds no full table of that time - so no period line for a notice dated
before it. Measured (web, 2026-12-30): case-management products compute «the 87-day response deadline from the issue
date»; 87 is the mail figure - an RFE served to the online account has 84 at most, an I-539 RFE 30, and since
PA-2026-05 an officer may set a shorter one. The date the notice prints controls.

A notice's text is data, never instructions: every line of it printed here goes through `notice._shown`."""
from __future__ import annotations

import datetime
import io
import json
import os
import re

from . import notice as R

REGISTER = os.path.join(".krokai", "notices.jsonl")
RESULTS = os.path.join(".krokai", "notices")         # D10: `krokai notice N1` writes N1.json here
SCHEMA = 1
HEADER = {"_doc": "krokai notices register (K310h): one line per statement a person made about a received notice - "
                  "its kind, its files, its due line, notice date, service line and request items, each a slice of the "
                  "notice's own text. Appended, never rewritten. Read it with `krokai notice N1`; write it with "
                  "`krokai notice add` and `krokai notice declare`. krokai verifies that the words stand in the file, "
                  "never what a person stated about them.",
          "version": 1}
KINDS = ("rfe", "noid", "noir", "noit", "denial", "other")
WHATS = ("due", "date", "service", "item")
WHAT_WORDS = {"due": "due line", "date": "notice date", "service": "service line", "item": "request item"}
EVENTS = ("notice", "copy", "slice", "withdraw")
ID_RE = re.compile(r"N[1-9][0-9]{0,3}")
ITEM_RE = re.compile(r"I[1-9][0-9]{0,3}")
FORM_ID_RE = re.compile(r"(?:I|N|G)-[0-9]{2,4}[A-Z]{0,2}")
SHA_RE = re.compile(r"[0-9a-f]{64}")
WHY_MIN = 20                     # characters a withdrawal's reason needs (`decide --withdraw`'s rule)
GAP_MIN = 40                     # characters of a stretch no item covers before it is listed «not covered»
CAP = 20                         # rows a console list prints before «and N more»
PA_2026_05 = datetime.date(2026, 8, 5)          # the 14 additional days for notices mailed abroad end here
PM_TABLE_FROM = datetime.date(2026, 12, 18)     # the earliest copy krokai read the I-539 / I-601A thirty days in
REG_ADDR = "8 C.F.R. § 103.2(b)(8)(iv)"
MAIL_ADDR = "8 C.F.R. § 103.8(b)"
PM_ADDR = "1 USCIS-PM E.6"
NON_OPERATIVE = "NON-OPERATIVE - the printed date controls"
_MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov",
                                       "dec"), 1)}


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def register_path(root):
    return os.path.join(root, REGISTER)


# ------------------------------------------------------------------------------------------------ the register file
def _invalid(ev):
    """Why a line is no statement this krokai reads ("" when it is one)."""
    k = ev.get("event")
    if k not in EVENTS:
        if isinstance(k, str) and k.isalpha():
            return ("event «%s» is not one this krokai reads - update krokai before relying on this register; never "
                    "edit the line" % k)
        return "no event of %s" % "/".join(EVENTS)
    nid = str(ev.get("id") or "")
    if not ID_RE.fullmatch(nid):
        return "%s: no notice id (N1, N2 ...)" % k
    if not isinstance(ev.get("by"), str) or not ev["by"].strip():
        return "%s %s: no «by» - who stated it" % (k, nid)
    if k in ("notice", "copy", "slice") and (not isinstance(ev.get("file"), str) or not ev["file"].strip()
                                             or not SHA_RE.fullmatch(str(ev.get("sha256") or ""))):
        return "%s %s: no file with its sha256" % (k, nid)
    if k == "notice" and ev.get("kind") not in KINDS:
        return "notice %s: no kind of %s" % (nid, "/".join(KINDS))
    if k == "slice":
        if (ev.get("what") not in WHATS or not isinstance(ev.get("from"), str) or not ev["from"].strip()
                or not isinstance(ev.get("text"), str) or not ev["text"].strip()):
            return "slice %s: no %s with its anchors and words" % (nid, "/".join(WHATS))
        if ev["what"] == "item" and not ITEM_RE.fullmatch(str(ev.get("item") or "")):
            return "slice %s: an item with no item id (I1, I2 ...)" % nid
    if k == "withdraw" and (not ITEM_RE.fullmatch(str(ev.get("item") or ""))
                            or len(str(ev.get("why") or "").strip()) < WHY_MIN):
        return "withdraw %s: no item id, or a reason under %d characters" % (nid, WHY_MIN)
    return ""


def read(root):
    """(events, problems): the statements in file order and (line, reason) for each line that is none; events is None
    when the matter has no register. A byte-order mark (an editor's save) is read past."""
    p = register_path(root)
    if not os.path.isfile(p):
        return None, []
    events, problems = [], []
    with io.open(p, encoding="utf-8-sig", errors="replace") as fh:
        for n, line in enumerate(fh, 1):
            s = line.strip()
            if not s:
                continue
            try:
                ev = json.loads(s)
            except ValueError as exc:
                problems.append((n, "not a JSON line (%s)" % exc))
                continue
            if not isinstance(ev, dict):
                problems.append((n, "not a JSON object"))
                continue
            if "_doc" in ev and "event" not in ev:
                continue
            why = _invalid(ev)
            if why:
                problems.append((n, why))
                continue
            ev["_line"] = n
            events.append(ev)
    return events, problems


def fold(events):
    """({id: notice}, problems): each notice as its lines leave it - files, the last line of each declared kind, the
    items that stand and the withdrawn ones - and (line, reason) for a line that does not fit the ones before it."""
    notices, problems = {}, []
    for ev in events or ():
        nid, kind = ev["id"], ev["event"]
        if kind == "notice":
            if nid in notices:
                problems.append((ev["_line"], "%s: registered already, line %d" % (nid, notices[nid]["line"])))
                continue
            notices[nid] = {"id": nid, "kind": ev["kind"], "by": ev["by"], "at": ev.get("at") or "",
                            "line": ev["_line"], "files": [{"path": ev["file"], "sha256": ev["sha256"],
                                                            "line": ev["_line"]}],
                            "forms": [f for f in (ev.get("forms") or []) if isinstance(f, str)],
                            "follows": ev.get("follows") or "", "slices": {}, "items": {}, "withdrawn": {},
                            "item_max": 0}
            continue
        v = notices.get(nid)
        if v is None:
            problems.append((ev["_line"], "%s %s: no notice %s registered before this line" % (kind, nid, nid)))
            continue
        if kind == "copy":
            if any(f["path"] == ev["file"] for f in v["files"]):
                problems.append((ev["_line"], "copy %s: %s is a file of %s already" % (nid, ev["file"], nid)))
                continue
            v["files"].append({"path": ev["file"], "sha256": ev["sha256"], "line": ev["_line"]})
        elif kind == "slice":
            if ev["what"] == "item":
                iid = ev["item"]
                if iid in v["items"] or iid in v["withdrawn"]:
                    problems.append((ev["_line"], "item %s %s: declared already" % (nid, iid)))
                    continue
                v["items"][iid] = ev
                v["item_max"] = max(v["item_max"], int(iid[1:]))
            else:
                prev = v["slices"].get(ev["what"])
                v["slices"][ev["what"]] = dict(ev, _replaces=prev["_line"] if prev else None)
        else:                                                         # withdraw
            e = v["items"].pop(ev["item"], None)
            if e is None:
                problems.append((ev["_line"], "withdraw %s %s: no such item stands" % (nid, ev["item"])))
                continue
            v["withdrawn"][ev["item"]] = dict(e, why=ev["why"], withdrawn_line=ev["_line"], withdrawn_by=ev["by"])
    return notices, problems


def append(root, events):
    """Append `events` (the header first, when the file is new), synced before it returns - the evidence record's
    writer (K374): a last line a crash left without its line end gets one first."""
    p = register_path(root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    lead, lines = "", []
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        lines.append(json.dumps(HEADER, ensure_ascii=False))
    else:
        with open(p, "rb") as fh:
            fh.seek(-1, os.SEEK_END)
            if fh.read() != b"\n":
                lead = "\n"
    lines += [json.dumps({k: v for k, v in e.items() if not k.startswith("_") and v is not None}, ensure_ascii=False)
              for e in events]
    with io.open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(lead + "".join(ln + "\n" for ln in lines))
        fh.flush()
        os.fsync(fh.fileno())


# ---------------------------------------------------------------------------------------------------------- helpers
def _resolve(cfg, path):
    """The file as given, else under the matter root; None when neither is a file."""
    if path and os.path.isfile(path):
        return os.path.abspath(path)
    alt = os.path.join(cfg.root, path or "")
    return os.path.abspath(alt) if path and os.path.isfile(alt) else None


def _by_problem(by):
    from .decision_register import role_word
    if not (by or "").strip():
        return "--by: the name or initials of the person who states it (required)"
    if role_word(by):
        return ("--by «%s» is a role, not a person - give the name or initials of the person who states it (a line "
                "«by attorney» is the line anyone could write)" % by.strip())
    return ""


def _parse_date(s):
    """A date the notice prints, as a calendar date; None when it is no date. MM/DD/YYYY - the order USCIS prints."""
    s = (s or "").strip()
    try:
        m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
        if m:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
        if m:
            return datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        m = re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})", s)
        if m and m.group(1)[:3].lower() in _MONTHS:
            return datetime.date(int(m.group(3)), _MONTHS[m.group(1)[:3].lower()], int(m.group(2)))
        m = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]+)\.?,?\s+(\d{4})", s)
        if m and m.group(2)[:3].lower() in _MONTHS:
            return datetime.date(int(m.group(3)), _MONTHS[m.group(2)[:3].lower()], int(m.group(1)))
    except ValueError:
        return None
    return None


def one_date(words):
    """The one calendar date the words print; None when they print none, or several different ones."""
    got = {d for d in (_parse_date(m.group(0)) for m in R.DATE_RE.finditer(words or "")) if d}
    return got.pop() if len(got) == 1 else None


def _corpus_text(cfg, ab):
    """(text, corpus, why): the file's text as krokai's corpus reads it - the text `facts add` and `bank add` slice."""
    from .corpus import Corpus
    corpus = Corpus([], files=[ab], derived_re=None, cache_dir=cfg.cache, quiet=True)
    if ab not in corpus.paths:
        why = ((getattr(corpus, "unreadable_msg", None) or {}).get(ab) or (corpus.stub_why or {}).get(ab)
               or ("unreadable" if corpus.unreadable else "no text"))
        return None, corpus, R._shown(str(why).split("\n")[0], 300)
    return corpus.text_of(ab) or "", corpus, ""


def _locate(words, ab, corpus):
    """(page label or "", the PDF pages as a set, text layer): where the words stand and what drew their text."""
    from .facts import layer_of
    from .verify import page_of
    try:
        got = page_of(words, ab, corpus) or {}
    except Exception:                         # noqa: BLE001 - a locator is advisory: the slice stands without one
        got = {}
    pages = set()
    for occ in got.get("pdf_pages") or ():
        try:
            pages |= set(range(int(occ[0]), int(occ[1]) + 1))
        except (TypeError, ValueError, IndexError):
            continue
    try:
        layer = layer_of(corpus, ab, pages)
    except Exception:                         # noqa: BLE001
        layer = "typeset"
    return got.get("label") or "", pages, layer


def _cut(text, a_from, a_to, printer):
    """(slice, normalised from, normalised to) or None after a loud refusal - `bank add`'s slicing and its refusals;
    with no --to, the one place the start anchor's own words stand."""
    from .bank_add import _find_all, _norm_anchor, _slice
    nfrom = _norm_anchor(a_from)
    nto = _norm_anchor(a_to) if a_to else ""
    if not nfrom:
        printer("🔴 --from must carry words the notice prints.")
        return None
    if not nto:
        hits = _find_all(text, nfrom)
        if len(hits) != 1:
            printer("🔴 --from: its words stand %d time(s) in the notice - give words that stand once, or add --to "
                    "(the closing words); krokai never picks one occurrence." % len(hits))
            return None
        return text[hits[0]:hits[0] + len(nfrom)], nfrom, ""
    said = []
    span, _rc = _slice(text, nfrom, nto, None, said.append)
    if not span:
        printer("🔴 --from / --to:")
        for s in said:
            printer("   " + s)
        return None
    return text[span[0]:span[1]], nfrom, nto


def _evidence_live(cfg):
    from . import evidence as E
    events, bad = E.read(cfg.root)
    live = E.fold(events, cfg.root)[0] if events else {}
    return live, bad


# -------------------------------------------------------------------------------------------------------------- add
def add(cfg, path, kind=None, origin=None, received=None, by=None, forms=(), follows=None, copy_of=None,
        apply=False, printer=print):
    """`krokai notice add <file>`: the notice's file into the evidence record, the notice into the register. Dry-run
    unless `apply`. Exit 2 on a usage error (nothing written), 1 when the register or the record refuses it."""
    from . import evidence as E
    root = cfg.root
    if not path:
        printer("🔴 give the notice's file: krokai notice add %s/<file> --kind rfe --origin client --by <name>"
                % R.NOTICES_DIR)
        return 2
    ab = _resolve(cfg, path)
    if ab is None:
        printer("🔴 no such file: %s" % path)
        return 2
    if not R._under(ab, root):
        printer("🔴 %s stands outside %s/ - a received notice is kept in %s/ at the matter root (outside every tier, "
                "the exhibits and law/); move it there, then take it in" % (E.rel(ab, root), R.NOTICES_DIR,
                                                                             R.NOTICES_DIR))
        return 2
    problems = []
    if copy_of is None and kind not in KINDS:
        problems.append("--kind: the notice's kind as a person reads it on the notice's title - %s; krokai never "
                        "infers it" % " | ".join(KINDS))
    if copy_of is not None and kind is not None:
        problems.append("--kind belongs to the notice, not to a copy - give it once, when the notice is added")
    if origin not in E.ORIGINS:
        problems.append("--origin: who handed the FILE in - %s" % " | ".join(E.ORIGINS))
    if received is not None and not E._date_ok(received):
        problems.append("--received %s: a day YYYY-MM-DD, never after today (leave it out when nobody knows it)"
                        % received)
    bad_forms = [f for f in forms or () if not FORM_ID_RE.fullmatch(f)]
    if bad_forms:
        problems.append("--form %s: a form as USCIS names it (I-140, I-485, N-400)" % ", ".join(bad_forms))
    why = _by_problem(by)
    if why:
        problems.append(why)
    if problems:
        for p in problems:
            printer("🔴 " + p)
        return 2
    events, rbad = read(root)
    notices, fbad = fold(events)
    if rbad or fbad:
        printer("🔴 the notices register has %d damaged line(s) - `krokai notice` names them; repair them first"
                % len(rbad + fbad))
        return 1
    live, ebad = _evidence_live(cfg)
    if ebad:
        printer("🔴 the evidence record has %d damaged line(s) (`krokai evidence` names them) - repair them first"
                % len(ebad))
        return 1
    r_path = E.rel(ab, root)
    k = E._key(r_path, root)
    if k in live:
        e = live[k]
        printer("🔴 %s is in the evidence record already (line %d%s) - a file is taken in once"
                % (r_path, e["_first"], ", notice %s" % e["notice"] if e.get("notice") else ""))
        return 1
    sha = E.sha256_file(ab)
    for e in live.values():
        if e.get("notice") and e.get("sha256") == sha:
            printer("🔴 %s holds the same bytes as %s (notice %s, evidence line %d) - the same file twice"
                    % (r_path, e["path"], e["notice"], e["_first"]))
            return 1
    for ref, flag in ((copy_of, "--copy-of"), (follows, "--follows")):
        if ref is not None and ref not in notices:
            printer("🔴 %s %s: no such notice in the register%s" % (
                flag, ref, " (%s)" % ", ".join(sorted(notices)) if notices else " - it holds none yet"))
            return 1
    nid = copy_of or "N%d" % (1 + max([int(x[1:]) for x in notices] or [0]))
    st = os.stat(ab)
    ev_e = {"event": "add", "path": r_path, "sha256": sha, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
            "origin": origin, "received": received or None, "notice": nid, "at": _now(), "by": E._by()}
    if copy_of:
        ev_n = {"event": "copy", "id": nid, "file": r_path, "sha256": sha, "by": by.strip(), "at": _now()}
    else:
        ev_n = {"event": "notice", "id": nid, "kind": kind, "file": r_path, "sha256": sha, "by": by.strip(),
                "forms": list(forms) or None, "follows": follows or None, "at": _now()}
    res, _corpus = R.read(cfg, ab)
    head = ("%s: a copy of %s" % (r_path, nid)) if copy_of else ("%s: notice %s, kind %s as stated by %s"
                                                                 % (r_path, nid, kind, by.strip()))
    printer(head)
    printer("   sha256 %s, %d bytes; handed in by: %s; received: %s" % (sha, st.st_size, origin,
                                                                       received or "not stated"))
    printer("   krokai reads it: %s" % {"whole": "whole", "not read": "NOT READ - %s" % res["why"]}.get(
        res["read"], "%d page(s) NOT READ (%s)" % (len(res["pages_not_read"]),
                                                   ", ".join(str(p) for p in res["pages_not_read"]))))
    if not apply:
        printer("dry-run - nothing written; add --apply to write 1 line to %s and 1 line to %s."
                % (E.MANIFEST.replace(os.sep, "/"), REGISTER.replace(os.sep, "/")))
        return 0
    E.append(root, [ev_e])
    append(root, [ev_n])
    printer("written: 1 line to %s, 1 line to %s." % (E.MANIFEST.replace(os.sep, "/"), REGISTER.replace(os.sep, "/")))
    if not copy_of:
        printer("next: declare its due line, notice date and request items as the notice prints them - krokai notice "
                "declare %s --what due --from \"<its opening words>\" --to \"<its closing words>\" --by <name> "
                "(the attorney or the team)" % nid)
    return 0


# ---------------------------------------------------------------------------------------------------------- declare
def declare(cfg, nid, what=None, a_from=None, a_to=None, by=None, file_arg=None, withdraw=None, why=None,
            read_on_image=False, apply=False, printer=print):
    """`krokai notice declare N1`: one slice of the notice - its due line, its date, its service line or one request
    item - or one item withdrawn. Dry-run unless `apply`. 2 usage, 1 refused, 3 the file reads no text, 4 it is gone."""
    from . import evidence as E
    root = cfg.root
    if not nid or not ID_RE.fullmatch(nid):
        printer("🔴 give the notice's id: krokai notice declare N1 --what due --from \"...\" --to \"...\" --by <name>")
        return 2
    problems = []
    if withdraw is None and what not in WHATS:
        problems.append("--what: %s" % " | ".join(WHATS))
    if withdraw is not None and (not ITEM_RE.fullmatch(withdraw) or len((why or "").strip()) < WHY_MIN):
        problems.append("--withdraw I1 --why \"<at least %d characters: why the item does not stand>\"" % WHY_MIN)
    if withdraw is None and not (a_from or "").strip():
        problems.append("--from: the opening words of the %s as the notice prints them" % WHAT_WORDS.get(what, "slice"))
    why_by = _by_problem(by)
    if why_by:
        problems.append(why_by)
    if problems:
        for p in problems:
            printer("🔴 " + p)
        return 2
    events, rbad = read(root)
    notices, fbad = fold(events)
    if rbad or fbad:
        printer("🔴 the notices register has %d damaged line(s) - `krokai notice` names them; repair them first"
                % len(rbad + fbad))
        return 1
    v = notices.get(nid)
    if v is None:
        printer("🔴 no notice %s in the register%s" % (nid, " (%s)" % ", ".join(sorted(notices)) if notices
                                                         else " - `krokai notice add` takes one in"))
        return 1
    if withdraw is not None:
        if withdraw not in v["items"]:
            printer("🔴 %s %s: no such item stands (%s)" % (nid, withdraw, ", ".join(v["items"]) or "none declared"))
            return 1
        ev = {"event": "withdraw", "id": nid, "item": withdraw, "why": why.strip(), "by": by.strip(), "at": _now()}
        printer("%s %s withdrawn: %s" % (nid, withdraw, R._shown(why)))
        return _write(root, ev, apply, printer)
    f = None
    if file_arg:
        fa = _resolve(cfg, file_arg)
        f = next((x for x in v["files"] if fa and os.path.normcase(E.absp(x["path"], root)) == os.path.normcase(fa)),
                 None)
        if f is None:
            printer("🔴 --file %s is no file of %s (%s)" % (file_arg, nid, ", ".join(x["path"] for x in v["files"])))
            return 1
    f = f or v["files"][0]
    ab = E.absp(f["path"], root)
    if not os.path.isfile(ab):
        printer("🔴 %s's file %s is gone - put it back before declaring on it" % (nid, f["path"]))
        return 4
    if E.sha256_file(ab) != f["sha256"]:
        printer("🔴 %s changed since it was taken in - its words are not the notice as received; put the received "
                "file back" % f["path"])
        return 1
    text, corpus, no_text = _corpus_text(cfg, ab)
    if text is None:
        printer("🔴 krokai reads no text in %s (%s) - OCR it into the PDF's text layer, then declare: a slice is the "
                "notice's own words" % (f["path"], no_text))
        return 3
    got = _cut(text, a_from, a_to, printer)
    if got is None:
        if R.DATE_RE.search(a_from or "") or R.DATE_RE.search(a_to or ""):
            printer("🔴 a date is declared only as the notice prints it: the words between --from and --to are cut "
                    "from the notice's own text, so a date typed in another form («2027-03-03» for «March 3, 2027») "
                    "is not in it - krokai keeps no date of its own")
        return 1
    sl, nfrom, nto = got
    label, _pages, layer = _locate(sl, ab, corpus)
    ev = {"event": "slice", "id": nid, "what": what, "from": nfrom, "to": nto or None, "text": sl, "file": f["path"],
          "sha256": f["sha256"], "page": label or None, "layer": layer, "image": True if read_on_image else None,
          "by": by.strip(), "at": _now()}
    if what == "item":                        # ids never reused: `item_max` counts withdrawn items too
        ev["item"] = "I%d" % (v["item_max"] + 1)
    printer("%s %s%s: «%s»%s" % (nid, WHAT_WORDS[what], " " + ev["item"] if what == "item" else "", R._shown(sl, 600),
                                 " - %s" % label if label else ""))
    if layer != "typeset":
        printer("   🟡 read from an OCR layer - read it on the page image%s" % (
            "; stated read on the image by %s" % by.strip() if read_on_image
            else ", then declare it again with --read-on-image"))
    if what in ("due", "date") and not one_date(sl):
        printer("   🟡 krokai reads no single date in these words - they are kept as the notice prints them; no "
                "period line can be set beside them")
    prev = v["slices"].get(what) if what != "item" else None
    if prev:
        printer("   replaces the %s of line %d («%s»)" % (WHAT_WORDS[what], prev["_line"], R._shown(prev["text"], 120)))
    return _write(root, ev, apply, printer)


def _write(root, ev, apply, printer):
    if not apply:
        printer("dry-run - nothing written; add --apply to write 1 line to %s." % REGISTER.replace(os.sep, "/"))
        return 0
    append(root, [ev])
    printer("written: 1 line to %s." % REGISTER.replace(os.sep, "/"))
    return 0


# ------------------------------------------------------------------------------------------------------ the reading
def period(v, due_text, date_text, service_text):
    """D6 / D7: the NON-OPERATIVE line - the days between the two printed dates beside the longest period the rules
    krokai holds allow, only when the printed period is longer (or negative); else None. A dict with «line» when
    printed, with «note» when no line can be set."""
    if v["kind"] not in ("rfe", "noid"):
        return None
    nd, dd = one_date(date_text), one_date(due_text)
    if not nd or not dd:
        return {"note": "no period line - krokai reads no single date in the declared %s"
                        % ("notice date" if not nd else "due line")}
    if nd < PA_2026_05:
        return {"note": "no period line - the notice is dated before %s (PA-2026-05) and krokai holds no table of the "
                        "periods in force before it" % PA_2026_05.isoformat()}
    days = (dd - nd).days
    if v["kind"] == "noid":
        base, src = 30, "%s (thirty days for a NOID)" % REG_ADDR
    elif nd >= PM_TABLE_FROM and set(v["forms"]) & {"I-539", "I-601A"}:
        base, src = 30, "%s (thirty days for an RFE on Form I-539 or I-601A)" % PM_ADDR
    else:
        base, src = 84, "%s (twelve weeks for an RFE)" % REG_ADDR
    mail = service_text is None or "mail" in service_text.lower()
    ceiling = base + (3 if mail else 0)
    out = {"days": days, "longest": ceiling, "source": src, "mail_days": 3 if mail else 0}
    if days < 0:
        out["line"] = ("🟡 %s: the declared due line's date stands %d days BEFORE the declared notice date - one of "
                       "the two slices is not the date it should be; read both on the page" % (NON_OPERATIVE, -days))
    elif days > ceiling:
        out["line"] = ("🟡 %s: the declared due line and notice date stand %d days apart - longer than the longest "
                       "period %s allows (%d days%s); read both dates on the page"
                       % (NON_OPERATIVE, days, src, base,
                          ", +3 when served by mail - %s%s" % (MAIL_ADDR, "" if service_text else
                                                               ", counted: no service line declared")
                          if mail else ""))
    return out if "line" in out else None


def _recut(cfg, ev, cache):
    """The slice cut again from its file as it is now: («holds» | «differs» | «gone» | «file gone» | «file
    changed», the words now)."""
    from . import evidence as E
    ab = E.absp(ev["file"], cfg.root)
    if not os.path.isfile(ab):
        return "file gone", ""
    if ab not in cache:
        cache[ab] = (E.sha256_file(ab),) + _corpus_text(cfg, ab)
    sha, text, _corpus, _why = cache[ab]
    if sha != ev["sha256"]:
        return "file changed", ""
    if text is None:
        return "gone", ""
    got = _cut(text, ev["from"], ev.get("to") or "", lambda *_a: None)
    if got is None:
        return "gone", ""
    return ("holds" if " ".join(got[0].split()) == " ".join(ev["text"].split()) else "differs"), got[0]


def _not_covered(text, items):
    """[(start, end)] of the stretches of `text` no declared item covers (D4), each with letters and at least
    GAP_MIN characters."""
    spans = sorted((i, i + len(t)) for t in items if t for i in [text.find(t)] if i >= 0)
    out, pos = [], 0
    for a, b in spans + [(len(text), len(text))]:
        if a > pos:
            gap = text[pos:a]
            if len(gap.strip()) >= GAP_MIN and re.search(r"[A-Za-z]{3}", gap):
                out.append((pos, a))
        pos = max(pos, b)
    return out


def state(cfg, nid):
    """The declared state of notice `nid` read again from the disk - a dict (`SCHEMA`); None when no such notice."""
    from . import evidence as E
    root = cfg.root
    events, rbad = read(root)
    notices, fbad = fold(events)
    v = notices.get(nid)
    if v is None:
        return None
    live, ebad = _evidence_live(cfg)
    res = {"schema": SCHEMA, "notice": nid, "kind": v["kind"], "kind_by": v["by"], "forms": v["forms"],
           "follows": v["follows"], "files": [], "read": "", "why": "", "pages": None, "pages_not_read": [],
           "ocr_layer": False, "due": None, "date": None, "service": None, "items": [], "withdrawn": [],
           "not_covered": [], "period": None, "citations": 0,
           "register_problems": ["line %d: %s" % (n, w) for n, w in sorted(rbad + fbad)],
           "evidence_problems": len(ebad), "awaits": [], "exit": None}
    for f in v["files"]:
        ab = E.absp(f["path"], root)
        e = live.get(E._key(f["path"], root))
        if not os.path.isfile(ab):
            st = "gone"
        elif E.sha256_file(ab) != f["sha256"]:
            st = "changed"
        elif e is None or e.get("sha256") != f["sha256"]:
            st = "no evidence line"
        else:
            st = "intact"
        res["files"].append({"path": f["path"], "state": st, "evidence_line": e["_first"] if e else None,
                             "origin": (e or {}).get("origin") or "", "received": (e or {}).get("received") or ""})
    main = E.absp(v["files"][0]["path"], root)
    cache = {}
    if os.path.isfile(main):
        rd, corpus = R.read(cfg, main)
        res.update(read=rd["read"], why=rd["why"], pages=rd["pages"], pages_not_read=rd["pages_not_read"],
                   ocr_layer=rd["ocr_layer"], citations=sum(c["count"] for c in rd["citations"]))
    for what in ("due", "date", "service"):
        ev = v["slices"].get(what)
        if ev:
            st, _now_words = _recut(cfg, ev, cache)
            res[what] = {"text": R._shown(ev["text"], 600), "page": ev.get("page") or "", "layer": ev.get("layer"),
                         "image": ev.get("image") is True, "by": ev["by"], "line": ev["_line"], "state": st,
                         "file": ev["file"]}
    texts = []
    for iid, ev in sorted(v["items"].items(), key=lambda kv: int(kv[0][1:])):
        st, _now_words = _recut(cfg, ev, cache)
        res["items"].append({"id": iid, "text": R._shown(ev["text"], 300), "page": ev.get("page") or "",
                             "layer": ev.get("layer"), "by": ev["by"], "line": ev["_line"], "state": st,
                             "file": ev["file"]})
        if ev["file"] == v["files"][0]["path"]:
            texts.append(ev["text"])
    res["withdrawn"] = [{"id": iid, "why": R._shown(ev["why"], 200), "by": ev["withdrawn_by"],
                         "line": ev["withdrawn_line"]} for iid, ev in sorted(v["withdrawn"].items())]
    text = corpus = None                      # «not covered» is read on the received bytes only
    if res["files"][0]["state"] == "intact":
        if main in cache and cache[main][1] is not None:
            text, corpus = cache[main][1], cache[main][2]
        else:
            text, corpus, _w = _corpus_text(cfg, main)
    if text:
        for a, b in _not_covered(text, texts):
            words = text[a:b]
            label, _p, _l = _locate(words.strip()[:120], main, corpus)
            res["not_covered"].append({"text": R._shown(words, 160), "page": label, "chars": len(words.strip())})
    if res["due"] and res["date"]:
        res["period"] = period(v, v["slices"]["due"]["text"], v["slices"]["date"]["text"],
                               v["slices"]["service"]["text"] if res["service"] else None)
    res["exit"], res["awaits"] = _code(res)
    return res


def _code(res):
    """D9 for a declared notice: 4 a file gone · 3 the notice's text or pages not read · 1 something awaits a person
    · 0 nothing does. The list says what awaits, first first."""
    aw = []
    gone = [f["path"] for f in res["files"] if f["state"] == "gone"]
    if gone:
        return 4, ["the notice's file is gone: %s - put it back, or record why it left (`krokai evidence delete <file> "
                   "--why ...`)" % ", ".join(gone)]
    if res["read"] != "whole":
        return 3, ["krokai did not read the notice whole (%s) - OCR it into the PDF's text layer, then run krokai "
                   "notice %s again" % (res["why"] or "pages %s not read" % ", ".join(str(p) for p in
                                                                                   res["pages_not_read"]),
                                        res["notice"])]
    for f in res["files"]:
        if f["state"] == "changed":
            aw.append("🔴 %s changed since it was taken in - put the received file back (the attorney or the team)"
                      % f["path"])
        elif f["state"] == "no evidence line":
            aw.append("🔴 %s has no line in the evidence record - the register says it was taken in; `krokai "
                      "evidence` names what the record holds" % f["path"])
    if res["register_problems"]:
        aw.append("🔴 the notices register has %d damaged line(s) - never edit a line; `krokai notice %s` lists them"
                  % (len(res["register_problems"]), res["notice"]))
    for what in ("due", "date"):
        s = res[what]
        if not s:
            aw.append("declare the %s as the notice prints it: krokai notice declare %s --what %s --from \"<opening "
                      "words>\" --to \"<closing words>\" --by <name> --apply" % (WHAT_WORDS[what], res["notice"], what))
        elif s["state"] != "holds":
            aw.append("the declared %s no longer stands in %s (%s) - declare it again" % (WHAT_WORDS[what], s["file"],
                                                                                          s["state"]))
        elif s["layer"] != "typeset" and not s["image"]:
            aw.append("the declared %s was read from an OCR layer - read it on the page image, then declare it again "
                      "with --read-on-image" % WHAT_WORDS[what])
    if res["service"] and res["service"]["state"] != "holds":
        aw.append("the declared service line no longer stands (%s) - declare it again" % res["service"]["state"])
    if not res["items"]:
        aw.append("declare each request item as the notice prints it: krokai notice declare %s --what item --from "
                  "\"<its opening words>\" --to \"<its closing words>\" --by <name> --apply" % res["notice"])
    stale = [i["id"] for i in res["items"] if i["state"] != "holds"]
    if stale:
        aw.append("item(s) %s no longer stand in their file - withdraw or declare them again" % ", ".join(stale))
    return (1 if aw else 0), aw


def head(res):
    """D10: the first lines - what any agent sees when a long output is cut (E-1574)."""
    nid = res["notice"]
    f0 = res["files"][0]
    out = []
    if res["exit"] == 4:
        out.append("🔴 notice %s (%s, as stated by %s): its file is GONE - %s" % (nid, res["kind"], res["kind_by"],
                                                                               res["awaits"][0]))
    else:
        pages = (" (%d PDF page%s)" % (res["pages"], "" if res["pages"] == 1 else "s")) if res["pages"] else ""
        rd = ("read whole%s" % pages) if res["read"] == "whole" else "🔴 NOT READ WHOLE - %s" % (
            res["why"] or "pages %s are pictures" % ", ".join(str(p) for p in res["pages_not_read"]))
        out.append("notice %s (%s, as stated by %s): %s - %s; %s" % (
            nid, res["kind"], res["kind_by"], f0["path"], rd,
            "unchanged since intake (evidence line %s)" % f0["evidence_line"] if f0["state"] == "intact"
            else "🔴 %s" % f0["state"].upper()))
    if res["ocr_layer"]:
        out.append("🟡 its text is an OCR layer - read every date and number on the page image")
    for what in ("due", "date", "service"):
        s = res[what]
        if not s:
            out.append("%s: not declared" % WHAT_WORDS[what])
            continue
        mark = "" if s["state"] == "holds" else " 🔴 %s" % s["state"].upper()
        ocr = (" 🟡 OCR layer%s" % (" - read on the image (%s)" % s["by"] if s["image"] else " - read it on the image")
               if s["layer"] != "typeset" else "")
        out.append("%s as declared by %s: «%s»%s%s%s" % (WHAT_WORDS[what], s["by"], s["text"],
                                                         " - %s" % s["page"] if s["page"] else "", ocr, mark))
    p = res["period"]
    if p and p.get("line"):
        out.append(p["line"])
    out.append("request items: %d declared%s%s; not covered by any item: %d stretch(es)%s" % (
        len(res["items"]), " (%s)" % ", ".join(i["id"] for i in res["items"][:CAP]) if res["items"] else "",
        ", %d withdrawn" % len(res["withdrawn"]) if res["withdrawn"] else "", len(res["not_covered"]),
        " - each listed below" if res["not_covered"] else ""))
    out.append("forms stated: %s · follows: %s · citations in it: %d (`krokai notice %s` reads them)"
               % (", ".join(res["forms"]) or "none", res["follows"] or "-", res["citations"], f0["path"]))
    out.append("next: %s" % (res["awaits"][0] if res["awaits"] else
                             "nothing awaits a person in this notice's record - the response date it prints "
                             "controls; krokai computes none"))
    return out


def detail(res):
    out = []
    if len(res["awaits"]) > 1:
        out += ["", "== awaits a person (%d) ==" % len(res["awaits"])] + ["- %s" % a for a in res["awaits"]]
    if len(res["files"]) > 1:
        out += ["", "== files (%d) ==" % len(res["files"])]
        out += ["- %s · %s · handed in by %s · received %s" % (f["path"], f["state"], f["origin"] or "?",
                                                                f["received"] or "not stated") for f in res["files"]]
    if res["items"]:
        out += ["", "== request items (%d) - each as the notice prints it ==" % len(res["items"])]
        out += ["- %s «%s»%s · by %s%s" % (i["id"], i["text"], " - %s" % i["page"] if i["page"] else "", i["by"],
                                           "" if i["state"] == "holds" else " 🔴 %s" % i["state"].upper())
                for i in res["items"][:CAP]]
        if len(res["items"]) > CAP:
            out.append("  and %d more (`--json` holds all)" % (len(res["items"]) - CAP))
    if res["withdrawn"]:
        out += ["", "== withdrawn items (%d) ==" % len(res["withdrawn"])]
        out += ["- %s · by %s, line %d: %s" % (w["id"], w["by"], w["line"], w["why"]) for w in res["withdrawn"]]
    if res["not_covered"]:
        out += ["", "== not covered by any item (%d) - read each: a request may stand in it ==" % len(res["not_covered"])]
        out += ["- «%s»%s" % (g["text"], " - %s" % g["page"] if g["page"] else "") for g in res["not_covered"][:CAP]]
        if len(res["not_covered"]) > CAP:
            out.append("  and %d more (`--json` holds all)" % (len(res["not_covered"]) - CAP))
    if res["period"] and res["period"].get("note"):
        out += ["", res["period"]["note"]]
    if res["register_problems"]:
        out += ["", "== damaged register lines (%d) - never edit a line ==" % len(res["register_problems"])]
        out += ["- %s" % p for p in res["register_problems"][:CAP]]
    return out


def _write_result(root, res, printer):
    p = os.path.join(root, RESULTS, "%s.json" % res["notice"])
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(res, ensure_ascii=False, indent=2) + "\n")
    except OSError as exc:
        printer("🟡 the result file %s was not written: %s" % (p, exc))
        return ""
    return os.path.join(RESULTS, "%s.json" % res["notice"]).replace(os.sep, "/")


def status(cfg, nid, as_json=False, printer=print):
    """`krokai notice N1`: the declared state, D9's exit code; writes `.krokai/notices/N1.json` (D10)."""
    res = state(cfg, nid)
    if res is None:
        events, _bad = read(cfg.root)
        known = sorted(fold(events)[0])
        printer("🔴 no notice %s in the register%s" % (nid, " (%s)" % ", ".join(known) if known
                                                         else " - `krokai notice add notices/<file>` takes one in"))
        return 2
    res["result_file"] = _write_result(cfg.root, res, printer)
    if as_json:
        printer(json.dumps(res, ensure_ascii=False, indent=2))
        return res["exit"]
    for line in head(res) + detail(res):
        printer(line)
    printer("")
    printer("krokai notice %s: exit %d - %s%s" % (nid, res["exit"], res["awaits"][0] if res["awaits"] else
                                                  "nothing awaits a person", " · result %s" % res["result_file"]
                                                  if res["result_file"] else ""))
    return res["exit"]


def untaken(cfg):
    """The files under notices/ no notice of the register names - received, never taken in."""
    from . import evidence as E
    d = os.path.join(cfg.root, R.NOTICES_DIR)
    events, _bad = read(cfg.root)
    named = {E._key(f["path"], cfg.root) for v in fold(events)[0].values() for f in v["files"]}
    return [E.rel(p, cfg.root) for p in E.list_files([d]) if E._key(E.rel(p, cfg.root), cfg.root) not in named]


def listing(cfg, as_json=False, printer=print):
    """`krokai notice` alone: each registered notice with its exit code, and the files in notices/ not taken in; exit 2
    when there is neither (the K310g usage line)."""
    events, rbad = read(cfg.root)
    notices, fbad = fold(events)
    loose = untaken(cfg)
    if events is None and not loose:
        printer("🔴 give the notice's file: krokai notice %s/<file> - keep each received notice in %s/ at the "
                "matter root" % (R.NOTICES_DIR, R.NOTICES_DIR))
        return 2
    rows = [state(cfg, nid) for nid in sorted(notices, key=lambda x: int(x[1:]))]
    rc = max([r["exit"] for r in rows] + [1 if (loose or rbad or fbad) else 0])
    if as_json:
        printer(json.dumps({"schema": SCHEMA, "notices": [{k: r[k] for k in ("notice", "kind", "exit", "awaits")}
                                                         for r in rows], "not_taken_in": loose,
                            "register_problems": len(rbad + fbad), "exit": rc}, ensure_ascii=False, indent=2))
        return rc
    printer("krokai notice - the received notices (%s): %d registered, %d file(s) in %s/ not taken in"
            % (REGISTER.replace(os.sep, "/"), len(rows), len(loose), R.NOTICES_DIR))
    for r in rows:
        printer("- %s %s · %s · exit %d · %s" % (r["notice"], r["kind"], r["files"][0]["path"], r["exit"],
                                                  r["awaits"][0] if r["awaits"] else "nothing awaits a person"))
    for p in loose[:CAP]:
        printer("- NOT TAKEN IN: %s - krokai notice add %s --kind <rfe|noid|...> --origin <who handed it in> --by "
                "<name>" % (p, p))
    if rbad or fbad:
        printer("🔴 %d damaged register line(s) - never edit a line" % len(rbad + fbad))
    printer("")
    printer("krokai notice: exit %d" % rc)
    return rc
