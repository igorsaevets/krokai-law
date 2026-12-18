# -*- coding: utf-8 -*-
"""The rules an AI assistant must follow for a krokai result to mean anything - ONE home, printed where agents look.

K317 (2026-12-13). A field study followed two real AI agents through two petition checks with krokai at hand. Neither
met these rules: one read only the first screen of `krokai agents` while the discipline began far below it, the other
never opened it, and neither matter folder held krokai's block where the agent's own harness would load it. What they
then did is what the rules forbid - the deliverable in a tier krokai never grades as filed, a second corpus beside the
library, a «not a pass» closed by the agent's own search, reason lines filtered away, quotation marks dropped so a count
would not move, exhibits krokai could not read treated as checked. What they did read: `--help`, the first screen of
`agents`, `init`'s printout, the console and result.json.

So the rules stand in the output of the commands an agent already runs, and nowhere does it have to choose to open a file:
- first in `krokai agents` - AGENTS.md opens with this text, word for word (a self-test compares them). Claude Code
  shows a command's output past ~30 000 characters only as a file path and a preview of its first 2 000 characters
  (code.claude.com/docs/en/tools-reference, read 2026-12-13), so the rules END inside the first 2 000 characters - a
  self-test pins it, because AGENTS.md keeps growing;
- at the end of `krokai --help` (bare `krokai` prints the same help);
- in every `krokai init` printout, whatever its flags, with `COPY_LINE`: after a compaction Claude Code re-reads the
  CLAUDE.md of the folder the session started in; a subfolder's file loads again only when a file there is touched, and
  a folder outside the session's one only through `--add-dir` with an environment switch set; Codex reads AGENTS.md
  once, from the repository root down to where it started (code.claude.com/docs/en/memory,
  developers.openai.com/codex/guides/agents-md, read 2026-12-13). A rule printed once is gone at the next compaction;
  one in the session's own file is not;
- at the top of the matter block `init` writes (`{KROKAI_RULES}` in templates/CLAUDE.md.snippet);
- rule 7, word for word, in INSTALL-FOR-AI.md's opening section (a self-test compares them from a checkout).

Why these words. Short, numbered and quotable whole: agents copy blocks into the prompts they write for themselves.
Each rule opens with its topic, because an instruction of this kind fires by topic (the matter block's own comment
records one obeyed in checking tasks and not once in strategy rounds). Each carries a «never»: in a controlled study of
agent rule files, every individually helpful rule was a negative constraint and every harmful one a positive directive
(arXiv 2604.11088, 2026). Plain ASCII, so every console prints it. No count in the text - a number restated in prose
rots silently (AGENTS.md says why). What a rule cannot fix - an exhibit krokai cannot read, a flag that is mostly
wrong - is fixed in the code, not here.
"""

__all__ = ["RULES", "COPY_LINE", "rule_lines"]

RULES = """## krokai: rules for an AI assistant - read them before you rely on any result

1. Tiers: put what gets filed, and what it rests on, in tier A (case/), your guides in tier B (guides/). Never rely on tier C (research/): it is never graded as filed, and a check whose tiers A+B hold no quotation checked nothing.
2. Library: quote law only from files in law/ that came in through a krokai fetch command or `intake`, with the law's citation right beside each quotation. Never keep a second folder of sources; never anchor a quotation to your own notes or a summary.
3. Open lines: "not checked", "not a pass" and "no source on disk" close only when that source is on disk and you run again - never by your own search. Judge a flag at the source its own line cites, from its reason ("Difference:" in REPORT.md), before calling it false.
4. Exhibits: run `check-exhibits` first. "Exhibits matched" 0, or files under "FILES WITHOUT RECOGNIZED EXHIBIT ID", means those exhibits were never checked - say so. Write "Exhibit A-1" beside each exhibit quotation; rename COPIES of files, never renumber the filed text.
5. Pictures: a picture page or an image file holds no text krokai checked - decide what it shows or lacks (a year, a seal, a handwritten date) on the image, by eye. OCR goes into the PDF as its text layer, never into a loose .txt or .md beside an exhibit.
6. Counts: a count is a reading list, not a score - never drop quotation marks or a citation to move it, never publish it as a badge. What to do stands beside each count: in result.json ("advice", the decision's "do"), first and last in `check`'s output, in REPORT.md.
7. Version: run an install that does not change while you work (pip, or your own clone), never a folder someone develops krokai in; write `--version` (from a clone, also the commit) into your log.
8. Translations: never write, edit or complete a translator's certificate; never state a language you did not read.
"""

# Printed by `init` only, right after RULES: the one surface a session re-reads after a compaction is its own folder's
# CLAUDE.md / AGENTS.md - see the module docstring for the vendor pages. Not part of RULES: inside a CLAUDE.md, an
# AGENTS.md or `--help` a line telling the reader to copy the text into such a file says nothing useful.
COPY_LINE = ("If your AI session starts in another folder - or this folder has no krokai block - copy these rules, "
             "unchanged, into the CLAUDE.md or AGENTS.md of the folder it starts in: a session started elsewhere may "
             "never read this folder's file, and a compaction erases what a command printed.")


def rule_lines(text=RULES):
    """The numbered rule lines of `text`, in order - what a self-test compares across the copies."""
    return [ln for ln in text.splitlines() if ln[:1].isdigit()]
