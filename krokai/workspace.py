"""krokai petition - a letter kept as section files and assembled byte for byte (K266b).

Why it exists: a petition letter drafted in one piece cannot be worked one argument at a time - an assistant asked for
the whole letter paraphrases the law and drifts from the evidence. The letter is kept as section files instead and
brought back together mechanically: `split` cuts an existing letter at chosen line starts, `assemble` joins the
sections in the manifest's order with nothing added between them. Measured before it was built (K266 part 1, a copy of
a real petition letter cut into nine and into over a hundred parts): the joined bytes equal the original's, and `check`
on the rejoined letter answers exactly as on the original, every result field. The same measurement fixed two limits of
the design: the letter argues one legal element across several parts (a section is NOT a criterion - K266c's
declarations say which criteria a section argues), and a check of a section alone gives the same verdicts but other
citation labels for about one quotation in twenty, wherever the quotation's opening words stand earlier in the letter
(K277) - so the reading that counts is the letter's.

Four failures a plain `cat` of the sections makes, each refused here before a byte is written:
  - a section whose last line has no line break glues the next section's heading onto it;
  - two sections that each define a footnote `[^1]` merge into one note (markdown keeps one definition per label);
  - an assembled letter fixed by hand after the assembly is overwritten by the next one;
  - a section the order names but the folder lacks, or a file in the folder the order does not name, silently leaves a
    part out of the letter.

A section file may open with a krokai block - `<!-- krokai:section` ... `-->` - for what K266c records about it (the
criteria it argues, its evidence, the bank entries of its rule, the drafter's summary). The block is NOT letter text:
`assemble` strips it, and the draft reader blanks it (`blank_block`) - but ONLY in a sections folder, the one place
where the product guarantees the block never reaches a filed document. Anywhere else the same block is read as text.

What `check` reads (`held_in_letter`): the letter, always - it may be filed. A section file only when the letter does
not hold its bytes: the assembly record keeps each section's place (start, length, sha256), and a section whose letter
text stands byte for byte at that place in the letter `check` reads - in the same walk and the same tier - is not read a
second time. The proof is a byte comparison, never trust in the record: a hand edit inside the letter makes every
section whose place it moved read on its own again.

Files and names (one workspace a matter, inside its first tier A folder): `<tier A>/petition/petition.json` (the
manifest - .json, never read as a draft) and `<tier A>/petition/sections/<NN>-<slug>.md`.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import time
import unicodedata

from . import held

SECTIONS = "sections"
MANIFEST = "petition.json"
SCHEMA = 1
OPENER = "<!-- krokai:section"
CLOSER = "-->"
_OPENER_B = OPENER.encode("ascii")
_CLOSER_B = CLOSER.encode("ascii")
BOM = b"\xef\xbb\xbf"
TEXT_EXT = (".md", ".txt")
# Section names are Latin: non-ASCII names break the tooling around a matter in quiet ways (AGENTS.md, «Name every NEW
# file and folder in Latin»).
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\.(?:md|txt)\Z")
# A block that was meant to be a krokai block and is not one exactly (no space, another case): read as text by the
# reader, so `assemble` refuses it rather than carry the drafter's notes into the letter.
_NEAR = re.compile(rb"<!--\s*krokai", re.I)
# A markdown footnote DEFINITION at a line start (up to three spaces in). A reference `[^1]` in one section to a
# definition in another is how a letter with notes at its end is written, and stays allowed.
_FOOTDEF = re.compile(rb"^ {0,3}\[\^([^\]\r\n]+)\]:", re.M)
DOC = ("krokai (K266b): a petition letter kept as section files. `order` is the letter's order - edit it to add, drop "
       "or move a section. `krokai petition assemble` joins the sections' text in that order, byte for byte, into "
       "`letter`, and `assembled` records where each section stands in it. While the letter holds a section's bytes "
       "at that place, `krokai check` reads the letter and not the section. A section file may open with a "
       "«<!-- krokai:section ... -->» block: notes for the drafter, never part of the letter.")
NEXT = ("krokai check", "krokai check-exhibits", "krokai coverage %s", "krokai close")


def _norm(p):
    return os.path.normcase(os.path.abspath(p))


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _rel(p, root):
    try:
        return os.path.relpath(p, root).replace(os.sep, "/")
    except ValueError:                                  # another drive on Windows
        return p


def workspace_dir(cfg):
    """`<the first tier A folder>/petition`, or None when the matter has no tier A."""
    for tier, _label, path in cfg.draft_tiers:
        if tier == "A":
            return os.path.join(path, "petition")
    return None


def is_section_path(p):
    """True for a file in a folder named `sections` whose parent holds the manifest - structural, so the draft reader
    needs no config to apply the rule."""
    d = os.path.dirname(os.path.abspath(p))
    return os.path.basename(d) == SECTIONS and os.path.isfile(os.path.join(os.path.dirname(d), MANIFEST))


def blank_block(p, text):
    """The draft reader's rule: a krokai block at the start of a SECTION file, blanked - every character but a line
    break turned into a space, so the line numbers and offsets `check` reports stay those of the file. A block with no
    `-->` is read whole (more text checked, never less; `check`'s petition line and `assemble` name it); the same block
    in any other file is read as text."""
    if not text:
        return text
    i = 1 if text.startswith("﻿") else 0
    if not text.startswith(OPENER, i) or not is_section_path(p):
        return text
    j = text.find(CLOSER, i + len(OPENER))
    if j < 0:
        return text
    end = j + len(CLOSER)
    if text.startswith("\n", end):
        end += 1
    return text[:i] + re.sub(r"[^\n]", " ", text[i:end]) + text[end:]


def letter_text(data):
    """(the bytes a section gives the letter, problem or None): the section's bytes with its krokai block - the exact
    opener at byte 0 (after a byte-order mark, which stays) through the first `-->` and the one line break after it -
    taken out. Problems: «unclosed» (no `-->`) and «near» (an opener that is almost the krokai one); the bytes then
    come back whole."""
    i = 3 if data.startswith(BOM) else 0
    if data.startswith(_OPENER_B, i):
        j = data.find(_CLOSER_B, i + len(_OPENER_B))
        if j < 0:
            return data, "unclosed"
        end = j + len(_CLOSER_B)
        if data.startswith(b"\r\n", end):
            end += 2
        elif data.startswith(b"\n", end):
            end += 1
        return data[:i] + data[end:], None
    if _NEAR.match(data, i):
        return data, "near"
    return data, None


def gives_text(text):
    """K447: True when a section's letter text (`letter_text`'s bytes) holds a character a reader sees - one that is
    neither whitespace nor a control or format character (Unicode categories Cc, Cf: the byte-order mark U+FEFF, the
    zero-width space U+200B, the word joiner U+2060 ...). The one home of «written» (`criteria._Space.unwritten`).
    🔴 K447 (codex lead F-12, reproduced on main d441484): `bytes.strip()` takes ASCII whitespace only - a section
    holding its block and a byte-order mark (Notepad's «UTF-8 with BOM», Windows PowerShell 5.1's `-Encoding UTF8`)
    read as written: «criteria argued: 3 of 10» over three empty sections, and with one section declaring three
    criteria the letter assembled to its 3 bytes and `close --filing` read ALL CLEAR; a no-break or a zero-width space
    alone did the same. The letter keeps the mark (the Unicode FAQ: an initial BOM is a signature, not text) - only
    the reading of «written» changed."""
    for ch in text.decode("utf-8", "replace"):
        if not ch.isspace() and unicodedata.category(ch) not in ("Cc", "Cf"):
            return True
    return False


_PROBLEM = {"unclosed": "opens a krokai block with no closing «-->»",
            "near": "opens with a block that is almost a krokai block - it must open with exactly «%s»" % OPENER}


def load_manifest(cfg, ws):
    """(manifest, problems): the manifest of the workspace `ws`, checked. `manifest["_letter"]` is the letter's
    absolute path. Any problem means: no section is skipped, and `assemble` refuses."""
    mp = os.path.join(ws, MANIFEST)
    try:
        with io.open(mp, encoding="utf-8") as fh:
            m = json.load(fh)
    except (OSError, ValueError) as exc:
        return None, ["it cannot be read as JSON (%s)" % (getattr(exc, "msg", None) or type(exc).__name__)]
    if not isinstance(m, dict):
        return None, ["it is not a JSON object"]
    out = []
    if m.get("schema") != SCHEMA:
        out.append("«schema» is %r - this krokai reads schema %d" % (m.get("schema"), SCHEMA))
    letter = m.get("letter")
    if not isinstance(letter, str) or not letter.strip() or os.path.isabs(letter) or ":" in letter:
        out.append("«letter» must be a path inside the matter, from its root (e.g. case/petition/letter.md)")
    else:
        la = os.path.normpath(os.path.join(cfg.root, letter))
        rel = _rel(la, cfg.root)
        if rel == ".." or rel.startswith("../") or os.path.isabs(rel):
            out.append("«letter» %s is outside the matter" % letter)
        elif os.path.splitext(la)[1].lower() not in TEXT_EXT:
            out.append("«letter» %s must be a .md or .txt file" % letter)
        elif _norm(os.path.dirname(la)) == _norm(os.path.join(ws, SECTIONS)):
            out.append("«letter» %s is inside the sections folder - it would be read as a section" % letter)
        else:
            m["_letter"] = la
    order = m.get("order")
    if not isinstance(order, list):
        # K266c: an EMPTY order is a workspace `petition init` made before any section was chosen - valid; `assemble`
        # refuses it («no section yet»).
        out.append("«order» must be a list of {\"file\": \"<name>\"}")
        order = []
    seen = set()
    for k, e in enumerate(order, 1):
        name = e.get("file") if isinstance(e, dict) else None
        if not isinstance(name, str) or not _NAME.match(name):
            out.append("«order» item %d: «file» must be a plain Latin file name ending .md or .txt (got %r)"
                       % (k, name))
        elif name.lower() in seen:
            out.append("«order» names %s twice" % name)
        else:
            seen.add(name.lower())
    rec = m.get("assembled")
    if rec is not None:
        secs = rec.get("sections") if isinstance(rec, dict) else None
        good = isinstance(secs, list) and all(
            isinstance(s, dict) and isinstance(s.get("file"), str) and isinstance(s.get("sha256"), str)
            and isinstance(s.get("start"), int) and isinstance(s.get("length"), int)
            and s["start"] >= 0 and s["length"] >= 0 for s in secs)
        if not good or not isinstance(rec.get("letter_sha256"), str):
            out.append("«assembled» is not a record krokai wrote (letter_sha256 + sections with file / sha256 / start "
                       "/ length) - delete the key to start a new record")
    return m, out


def _read(p):
    with open(p, "rb") as fh:
        return fh.read()


def held_in_letter(cfg, walked):
    """What `check` does with the workspace's sections, for the files of one draft walk `walked` [(tier, path)].
    Returns {"skip": set of normcased paths not to read, "held": [section paths the letter holds], "changed": [section
    paths read on their own], "problems": [lines], "letter": path or None, "letter_read": the letter's tier or None}."""
    info = {"skip": set(), "held": [], "changed": [], "problems": [], "letter": None, "letter_read": None,
            "layout": []}
    ws = workspace_dir(cfg)
    if not ws or not os.path.isfile(os.path.join(ws, MANIFEST)):
        return info
    info["sections_dir"] = os.path.join(ws, SECTIONS)
    m, probs = load_manifest(cfg, ws)
    if probs:
        info["problems"] += ["%s: %s" % (_rel(os.path.join(ws, MANIFEST), cfg.root), p) for p in probs]
        return info
    if not m.get("_letter"):
        return info
    letter = info["letter"] = m["_letter"]
    tiers = {_norm(p): t for t, p in walked}
    lt = info["letter_read"] = tiers.get(_norm(letter))
    try:
        lb = _read(letter) if lt is not None else None
    except OSError:
        lb = None
    rec = {s["file"]: s for s in (m.get("assembled") or {}).get("sections") or []}
    info["layout"] = _layout(m, lb)
    for e in m["order"]:
        p = os.path.join(ws, SECTIONS, e["file"])
        st = tiers.get(_norm(p))
        try:
            text, prob = letter_text(_read(p))
        except OSError:
            continue                                    # `assemble` names a missing section
        if prob:
            info["problems"].append("%s %s - read whole, as letter text; `krokai petition assemble` refuses it"
                                    % (_rel(p, cfg.root), _PROBLEM[prob]))
        r = rec.get(e["file"])
        if (st is not None and st == lt and lb is not None and r is not None and not prob
                and len(text) == r["length"] and lb[r["start"]:r["start"] + r["length"]] == text):
            info["skip"].add(_norm(p))
            info["held"].append(p)
        elif st is not None:
            info["changed"].append(p)
            if lt is not None and st != lt:
                info["tiers"] = (lt, st)
    return info


def _layout(m, lb):
    """K335b: how the letter `lb` (its bytes, or None when `check` does not read it) parts from the plan, beyond a
    section whose words changed (`changed`): [(kind, detail)] - «edited» (its bytes are not the ones the last assembly
    wrote; detail: that assembly's time), «moved» (detail: (the last assembly's sequence, the order's) of the files in
    both), «dropped» (detail: files the last assembly put in the letter that the order no longer names). [] with no
    letter read or no assembly record.
    🔴 K335b (Codex 2026-12-11, re-measured by K335 on main 7b011d6 and K335b on ede3d7d): two sections swapped in
    «order», a paragraph typed at the letter's end, the last «order» entry dropped - each kept every section at its
    recorded place, so `status` read «letter: it holds every section as it stands now» and `close` [11] ✅ while the
    letter that would be filed was not the sections joined in the order; dropped, it still argued a criterion the plan
    no longer declares. The comparison is by bytes and file names, never trust in the record's word."""
    rec = m.get("assembled") if isinstance(m.get("assembled"), dict) else {}
    seq = [s["file"] for s in rec.get("sections") or ()]
    if lb is None or not seq:
        return []
    names = [e["file"] for e in m["order"]]
    now, was = {n.lower() for n in names}, {n.lower() for n in seq}
    out = []
    if _sha(lb) != rec.get("letter_sha256"):
        out.append(("edited", rec.get("at") or "?"))
    a, b = [n for n in seq if n.lower() in now], [n for n in names if n.lower() in was]
    if [n.lower() for n in a] != [n.lower() for n in b]:
        out.append(("moved", (a, b)))
    gone = [n for n in seq if n.lower() not in now]
    if gone:
        out.append(("dropped", gone))
    return out


def layout_lines(info, root):
    """K335b: one line per way the letter parts from the plan (`_layout`), each ending with what to do - `petition
    status` prints them after «letter:», `close` [11] gates on them."""
    out = []
    letter = _rel(info["letter"], root) if info.get("letter") else "the letter"
    sdir = info.get("sections_dir") or ""
    for kind, d in info.get("layout") or ():
        if kind == "edited":
            out.append("%s changed since its last assembly (%s) - it is not the sections joined in «order»: move the "
                       "change into the sections, then krokai petition assemble (it refuses to write over the letter "
                       "until then)" % (letter, d))
        elif kind == "moved":
            out.append("%s holds its sections in the order of its last assembly (%s), not the manifest's «order» (%s) "
                       "- krokai petition assemble" % (letter, ", ".join(d[0]), ", ".join(d[1])))
        else:
            left = [n for n in d if os.path.isfile(os.path.join(sdir, n))]
            out.append("%s still holds %s from its last assembly - the manifest's «order» no longer names %s: %s"
                       "krokai petition assemble" % (letter, ", ".join(d), "it" if len(d) == 1 else "them",
                                                     "put it back in «order» or move it out of the sections folder, "
                                                     "then " if left else ""))
    return out


def note_lines(info, root):
    """`check`'s petition lines - what it did not read, and why (never a silent skip)."""
    out = []
    if not info or (info.get("letter") is None and not info.get("problems")):
        return out
    letter = _rel(info["letter"], root) if info["letter"] else "?"
    if info["held"]:
        out.append("petition: %d section(s) not read on their own - %s holds their bytes at the places its assembly "
                   "recorded, and it is read" % (len(info["held"]), letter))
    if info["changed"]:
        if info["letter"] and info["letter_read"] is None:
            why = "%s is not among the files `check` reads" % letter
        elif info.get("tiers"):
            why = ("%s is read in tier %s, the sections in tier %s - a section is skipped only for a letter read in "
                   "its own tier" % ((letter,) + info["tiers"]))
        else:
            why = "%s does not hold their words as they stand now - `krokai petition assemble`" % letter
        out.append("petition: %d section(s) read on their own (%s):" % (len(info["changed"]), why))
        for p in info["changed"][:10]:
            out.append("   %s" % _rel(p, root))
        if len(info["changed"]) > 10:
            out.append("   ... and %d more" % (len(info["changed"]) - 10))
    for line in info["problems"]:
        out.append("petition: 🔴 " + line)
    return out


def _write(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(data)
    held.replace(tmp, path, temp=True)


def _manifest_bytes(m):
    keep = {k: v for k, v in m.items() if not k.startswith("_") or k == "_doc"}
    return (json.dumps(keep, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _record(by, order, texts, letter_bytes):
    secs, at = [], 0
    for e, t in zip(order, texts):
        secs.append({"file": e["file"], "sha256": _sha(t), "start": at, "length": len(t)})
        at += len(t)
    return {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "by": by,
            "letter_sha256": _sha(letter_bytes), "sections": secs}


def _slug(data):
    for line in data.decode("utf-8", "replace").splitlines():
        words = re.findall(r"[A-Za-z0-9]+", line)
        if words:
            return "-".join(w.lower() for w in words[:5])[:40].strip("-") or "section"
    return "section"


def split(cfg, letter, at, printer=print):
    """`krokai petition split <letter> --at <line> ...`: the door for a letter that already exists. Cuts its bytes at
    the starts of the given lines - nothing changed, nothing added - into section files and writes the manifest whose
    letter is that same file, so right after the split the letter holds every section and `check` reads it alone.
    Returns the exit code (0 written, 1 refused, 2 could not run)."""
    ws = workspace_dir(cfg)
    if not ws:
        printer("🔴 This matter has no tier A folder (casefile.json «drafts»): the petition workspace lives there.")
        return 2
    sdir = os.path.join(ws, SECTIONS)
    mp = os.path.join(ws, MANIFEST)
    there = [n for n in (os.listdir(sdir) if os.path.isdir(sdir) else []) if n.lower().endswith(TEXT_EXT)]
    if os.path.exists(mp) or there:
        printer("🔴 A petition workspace already exists: %s%s. `split` never writes over one - delete it to split again."
                % (_rel(mp if os.path.exists(mp) else sdir, cfg.root),
                   " (%d section file(s))" % len(there) if there else ""))
        return 1
    la = letter if os.path.isabs(letter) else os.path.abspath(letter)
    if not os.path.isfile(la) and not os.path.isabs(letter):
        la = os.path.normpath(os.path.join(cfg.root, letter))
    rel = _rel(la, cfg.root)
    why = None
    if not os.path.isfile(la):
        why = "there is no file %s" % letter
    elif rel == ".." or rel.startswith("../") or os.path.isabs(rel):
        why = "%s is outside this matter (%s)" % (letter, cfg.root)
    elif os.path.splitext(la)[1].lower() not in TEXT_EXT:
        why = ("%s is not a .md or .txt file - a cut at line starts is defined on text; convert the letter to .md "
               "first and check the converted file as itself" % rel)
    if why:
        printer("🔴 split refused: " + why)
        return 1
    data = _read(la)
    if b"\x00" in data:
        printer("🔴 split refused: %s holds NUL bytes - UTF-16 or not text; save it as UTF-8 text first" % rel)
        return 1
    starts = [0] + [mo.end() for mo in re.finditer(b"\n", data) if mo.end() < len(data)]
    at = list(at or [])
    bad = [n for n in at if n < 2 or n > len(starts)]
    if not at or bad or any(b <= a for a, b in zip(at, at[1:])):
        printer("🔴 split refused: --at takes the line numbers where a new section begins, rising, each from 2 to %d "
                "(the letter has %d lines; line 1 always begins the first section)%s"
                % (len(starts), len(starts), " - out of range: %s" % ", ".join(map(str, bad)) if bad else ""))
        return 1
    cuts = [0] + [starts[n - 1] for n in at] + [len(data)]
    parts = [data[a:b] for a, b in zip(cuts, cuts[1:])]
    width = max(2, len(str(len(parts))))
    ext = os.path.splitext(la)[1].lower()
    names = ["%0*d-%s%s" % (width, k, _slug(part), ext) for k, part in enumerate(parts, 1)]
    os.makedirs(sdir, exist_ok=True)
    for name, part in zip(names, parts):
        with open(os.path.join(sdir, name), "xb") as fh:
            fh.write(part)
    order = [{"file": n, "kind": None} for n in names]
    m = {"_doc": DOC, "schema": SCHEMA, "category": None, "letter": rel, "order": order,
         "assembled": _record("split", order, parts, data)}
    _write(mp, _manifest_bytes(m))
    back = b"".join(_read(os.path.join(sdir, n)) for n in names)
    if back != data:                                    # the disk, read back - never the bytes we meant to write
        printer("🔴 split: the section files read back do not join into %s - nothing is wrong with the letter; delete "
                "%s and report this" % (rel, _rel(ws, cfg.root)))
        return 1
    printer("split %s into %d sections (%d bytes; the sections join back into it byte for byte, read back from disk):"
            % (rel, len(parts), len(data)))
    for name, part, start in zip(names, parts, cuts):
        printer("   %s  from line %d, %d bytes" % (name, starts.index(start) + 1, len(part)))
    printer("manifest: %s - the order, and where each section stands in the letter" % _rel(mp, cfg.root))
    printer("%s stays where it is: it is this workspace's assembled letter. While it holds a section's bytes, `krokai "
            "check` reads it and not the section. Edit a section, then `krokai petition assemble`." % rel)
    return 0


def assemble(cfg, printer=print):
    """`krokai petition assemble`: the sections' letter text in the manifest's order, joined with nothing between
    them, written to the manifest's letter - after the gates in the module docstring; on any refusal nothing is
    written. Returns the exit code (0 written or already current, 1 refused, 2 could not run)."""
    ws = workspace_dir(cfg)
    mp = os.path.join(ws, MANIFEST) if ws else None
    if not mp or not os.path.isfile(mp):
        printer("🔴 No petition workspace in this matter (%s). Start one from an existing letter: krokai petition split "
                "<letter> --at <line> ..." % (_rel(mp, cfg.root) if mp else "it has no tier A folder"))
        return 2
    m, probs = load_manifest(cfg, ws)
    refused = ["%s: %s" % (_rel(mp, cfg.root), p) for p in probs]
    if m is None:
        return _refuse(refused, printer)
    sdir = os.path.join(ws, SECTIONS)
    order = m.get("order") if isinstance(m.get("order"), list) else []
    if not order and not probs:
        refused.append("the manifest's «order» is empty - no section yet: krokai petition choose <criterion> --evidence "
                       "<ids> writes the first one")
    named = {e.get("file", "").lower() for e in order if isinstance(e, dict) and isinstance(e.get("file"), str)}
    for n in sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []:
        if n.lower().endswith(TEXT_EXT) and n.lower() not in named:
            refused.append("%s is in the sections folder but not in the manifest's «order» - it would be left out of "
                           "the letter: add it to «order», or move it out of the folder" % _rel(os.path.join(sdir, n),
                                                                                              cfg.root))
    texts, defs = [], {}
    for k, e in enumerate(order):
        name = e.get("file") if isinstance(e, dict) else None
        if not isinstance(name, str) or not _NAME.match(name):
            texts.append(b"")
            continue
        p = os.path.join(sdir, name)
        rel = _rel(p, cfg.root)
        if not os.path.isfile(p):
            refused.append("the manifest's «order» names %s - there is no such section file" % rel)
            texts.append(b"")
            continue
        text, prob = letter_text(_read(p))
        texts.append(text)
        if prob:
            refused.append("%s %s" % (rel, _PROBLEM[prob]))
            continue
        if b"\x00" in text:
            refused.append("%s holds NUL bytes - UTF-16 or not text; save it as UTF-8 text" % rel)
        if k > 0 and text.startswith(BOM):
            refused.append("%s begins with a byte-order mark and is not the first section - the mark would stand "
                           "inside the letter and turn the heading after it into plain text; save it without one" % rel)
        # K447: the rule reads the bytes after a leading byte-order mark - a first section holding only its block and a
        # mark (3 bytes) was refused as «its last line would be glued» while the same section without the mark
        # assembled; a later section's mark has its own line above. Whitespace or invisible characters with no line
        # break stay refused: they would glue onto the next section's first line.
        body = text[len(BOM):] if text.startswith(BOM) else text
        if body and k < len(order) - 1 and not body.endswith(b"\n"):
            refused.append("%s does not end with a line break - its last line would be glued to the first line of the "
                           "next section; end it with one" % rel)
        for lab in {x.decode("utf-8", "replace").casefold() for x in _FOOTDEF.findall(text)}:
            defs.setdefault(lab, []).append(name)
    for lab, files in sorted(defs.items()):
        if len(files) > 1:
            refused.append("footnote [^%s] is defined in %d sections (%s) - joined, markdown keeps one definition and "
                           "the other note's text is lost; give each note its own label" % (lab, len(files),
                                                                                          ", ".join(files)))
    letter = m.get("_letter")
    new = b"".join(texts)
    rec = m.get("assembled") if isinstance(m.get("assembled"), dict) else {}
    cur = None
    if letter and os.path.exists(letter):
        cur = _read(letter)
        if cur != new and _sha(cur) != rec.get("letter_sha256"):
            refused.append("%s changed since the last assembly (%s) - assembling would write over those changes: move "
                           "them into the sections, or rename the file to keep it and assemble again"
                           % (_rel(letter, cfg.root), rec.get("at") or "no record of one"))
    if refused or not letter:
        return _refuse(refused, printer)
    record = _record("assemble", order, texts, new)
    old = {k: rec.get(k) for k in ("letter_sha256", "sections")}
    if cur == new and old == {k: record[k] for k in ("letter_sha256", "sections")}:
        printer("%s already holds the %d sections as they stand - nothing written." % (_rel(letter, cfg.root),
                                                                                    len(order)))
        return 0
    if cur != new:
        os.makedirs(os.path.dirname(letter), exist_ok=True)
        _write(letter, new)
    m["assembled"] = record
    _write(mp, _manifest_bytes(m))
    rel = _rel(letter, cfg.root)
    printer("assembled %d sections -> %s (%d bytes, sha256 %s; nothing added between sections)%s"
            % (len(order), rel, len(new), record["letter_sha256"][:12], "" if cur != new else " - the letter's bytes "
               "were already these; only the record changed"))
    printer("next: " + " · ".join(c % rel if "%s" in c else c for c in NEXT))
    return 0


def _refuse(refused, printer):
    printer("🔴 assemble refused - nothing was written:")
    for line in refused:
        printer("   • " + line)
    return 1
