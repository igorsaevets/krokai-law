# -*- coding: utf-8 -*-
"""Which files are the drafts `check` reads, and how one draft is read.

K194 (2026-12-10): these names lived in `run`, and `checkrecord` (`close`'s record of the last check) and `coverage`
imported them from there - the walk and the reader of the drafts were private names of the whole-matter pass, so two
other commands pulled `run` (and the import cycle K188 measured) to ask the same question `check` asks. Two walks or
two readers would drift apart (K225, K109b - E-1279's root); one home keeps them one. `run` re-exports every name under
its old spelling (`run._read_draft`, `run.iter_drafts`, `run._is_tool_output`, `run.WALK_EXT`, `run.TIER_D`). The code
is unchanged; its incidents moved with it.
"""
import io
import os

from .readers import read_any, unread_reason, WORD_XML_EXT
from .sentinel import SENTINEL_HEAD, SENTINELS
from .walker import walk
from .workspace import blank_block, held_in_letter

__all__ = ["TARGET_EXT", "WALK_EXT", "OTHER_DOC_EXT", "TIER_D", "read_draft", "is_tool_output", "iter_drafts"]

TARGET_EXT = (".md", ".txt") + WORD_XML_EXT          # K113b: + .docm / .dotx / .dotm (readers.WORD_XML_EXT)
# 🔴 K109 (2026-11-28; the outside audit's F-05): a draft `check` could not read was either «0 quotations examined ·
# nothing skipped» (a damaged .docx: its reader returned «») or one console line «!! unreadable» and no report line
# (a reader that raised - on a bare `pip install krokai`, which has no `mammoth`, EVERY .docx), and a .pdf beside the
# drafts was named nowhere; `check --strict` exited 0 in each case. Now a draft is read strictly and what could not be
# read is NOT READ, with its reason, on every surface. A .doc is walked too, so read_any's refusal (R77 #350) names
# it; OTHER_DOC_EXT are documents a drafter may file that `check` does not read at all (scan_matter says why they
# stay out of the exit code).
WALK_EXT = TARGET_EXT + (".doc",)
# K445: here, not in run.py - `checkrecord` (a lower layer) binds every file of tiers A and B that `check` reads or
# names, and `run` re-exports it under its old name
OTHER_DOC_EXT = (".pdf", ".rtf", ".odt", ".wpd", ".pages", ".htm", ".html", ".markdown")

TIER_D = ("D", "tool output and reviewers' answers")


def read_draft(p, cache):
    """(text, None), or (None, why) when the draft's text could not be read (K109). K266b: a petition section's krokai
    block (`<!-- krokai:section ... -->` at its start) is blanked - notes about the section, never letter text, and
    `petition assemble` strips it; only in a sections folder (`workspace.blank_block`), anywhere else it is read."""
    try:
        text = read_any(p, cache, strict=True)
    except Exception as exc:                               # noqa: BLE001 - a reader's failure is a fact about the file
        return None, unread_reason(exc)
    return blank_block(p, text), None


def is_tool_output(path):
    # 🔴 Deliberate near-twin of `exhibit_check._is_tool_output`: same window (SENTINEL_HEAD),
    # different admission gate. This one classifies ANY draft file; the exhibit-check version
    # gates to .md/.txt so a sidecar beside its PDF is skipped without opening binaries. Unify
    # the WINDOW only, never the functions - a fork ageing in silence is the R76 lesson (F5).
    try:
        with io.open(path, encoding="utf-8", errors="replace") as fh:
            head = fh.read(SENTINEL_HEAD)
        return any(s in head for s in SENTINELS)
    except OSError:
        return False


def iter_drafts(cfg, only=None, petition=None):
    """(tier, absolute path) of every file `check` reads as a draft: tool output as tier D, the fact bank left out
    (K046 - it holds evidence slices, not our writing). K225: `close` asks this same walk which filed documents the
    record of the last check must cover - two walks would drift apart. K266b: a petition section is left out while the
    letter this walk reads in the same tier holds its bytes at the place the assembly recorded (`workspace.
    held_in_letter` - a byte comparison, never trust in the record) - unless `only` names it. `petition`, a dict when
    given, receives what was decided, for `check`'s petition line."""
    fbank = os.path.normcase(os.path.abspath(cfg.abs(cfg["fact_bank"])))
    walked = []
    for tier, _l, root in cfg.draft_tiers:
        for p in walk([root], WALK_EXT, set(cfg["skip_dirs"])):
            if os.path.normcase(os.path.abspath(p)) == fbank:
                continue
            walked.append(((TIER_D[0] if is_tool_output(p) else tier), p))
    info = held_in_letter(cfg, walked)
    if petition is not None:
        petition.update(info)
    for t, p in walked:
        if os.path.normcase(os.path.abspath(p)) in info["skip"] and not (only and only.lower() in p.lower()):
            continue
        yield t, p
