# -*- coding: utf-8 -*-
"""krokai's own marks in the files it writes: the stamp on its output and the window every reader looks for it in, and
the fences of its block in a matter's CLAUDE.md / AGENTS.md.

K194 (2026-12-10): these names lived in `run`, and `exhibit_check`, `form_dump` and `sidecar` imported them from there -
three readers pulling the whole-matter pass, and with it the import cycle K188 measured, for one string and one number.
R77 had deferred those imports into functions so that module load would not import `run`; a module that imports nothing
is the home that makes the deferral unnecessary. `run` re-exports every name (its `__all__`), so `from krokai.run
import SENTINELS` (hooks/bank_queue.py) keeps working. The incidents behind each name moved with it.
"""

__all__ = ["SENTINEL", "SENTINEL_HEAD", "SENTINELS", "CLAUDE_BEGIN", "CLAUDE_END"]

SENTINEL = "KROKAI-TOOL-OUTPUT"

# 🔴 R77 (#F-C, grokbuild + agy37flash MAJOR, probe-proven): the sentinel window is a PACKAGE-WIDE
# constant, not a per-file literal. Three call sites - `run._is_tool_output`, `sidecar._current`
# and `exhibit_check._is_tool_output` - all read a fixed head window. Two of them said 400 while a
# third said 2000; a header offset was probed at 431 and the two 400-readers were blind to it.
# Named `SENTINEL_HEAD` and exported, with a suite pin that greps `\.read\(\d+\)` in krokai/*.py
# and hooks/*.py and asserts no literal below 2000 remains. The pin is what stops a fourth 400
# from appearing when someone forgets to import.
SENTINEL_HEAD = 2000

# The stamp the tool WRITES is one string; the stamps it RECOGNISES are several, and that asymmetry
# is the whole reason a rename is survivable. A report written before the project was renamed still
# carries the old stamp, and a report that stops being recognised silently rejoins tier C - which is
# incident 3 in FEATURES.md, the largest number in the whole log: 1 443 of 1 606 misses from one
# file. Delete a legacy entry only once you are willing to say that no archived report anywhere
# still carries it, which for a document a lawyer keeps for the life of a matter is a long time.
SENTINELS = (SENTINEL, "LAWVERBATIM-TOOL-OUTPUT")

# The fences of krokai's block in a matter's CLAUDE.md / AGENTS.md: `init` (cli.write_claude_block) writes between
# them, `upgrade` finds the file by them. K194: they lived in `cli`, and `upgrade` imported the whole command line
# for one string - the first import a greedy cut of the cycle named on 2026-12-10; `cli` re-exports both.
CLAUDE_BEGIN = "<!-- krokai:snippet:begin -->"
CLAUDE_END = "<!-- krokai:snippet:end -->"
