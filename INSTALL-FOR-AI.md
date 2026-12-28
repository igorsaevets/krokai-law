# Instructions for an AI assistant installing this toolkit

**Human reading this: you do not need to.** Give your assistant the link to this repository and say:

> Install this for me, including the hooks. Follow INSTALL-FOR-AI.md.

Everything below is addressed to the assistant.

---

## Assistant: read this section before touching anything

You are installing a citation-verification toolkit into a legal matter folder. These things matter
more than speed.

**1. You are editing the user's `settings.json`.** It may already contain hooks that belong to
something else — a secret scanner, an answer archiver, a formatter. The installer merges and never
replaces, but *you* must not hand-edit that file. Use the installer. If it refuses because the file
is not valid JSON, **stop and tell the user**; do not rewrite it.

**2. Do not put the user's own writing into `law/`.** That folder is primary sources only. If their
analysis ends up there, their quotations will verify against their own analysis and a mistake made
once will validate itself forever. This is the single most damaging thing you can get wrong here, and
it is silent.

**3. Do not invent the configuration.** Ask where their sources and drafts actually are, or look, and
say what you found. A wrong path produces an empty corpus, an empty corpus makes every quotation come
back `NOT_FOUND`, and that reads like catastrophe when it is a typo.

**4. Hooks take effect at the next session start, not this one.** Say so at the end, or the user will
test it, see nothing, and conclude the install failed.

**5. Report what you actually verified.** Not "installed successfully" — the counts, from commands
you ran, in this turn.

**6. Know which krokai runs** (the Version rule in the list `krokai agents` opens with): run an install that
does not change while you work (pip, or your own clone), never a folder someone develops krokai in;
write `--version` (from a clone, also the commit) into your log. A folder someone develops krokai in
changes between your runs, and a result whose code nobody can name cannot be reproduced. If the
user points you at such a folder, say so and install your own copy (Step 2).

---

## Step 1 — check the environment

```bash
python --version          # 3.11 or newer
python -c "import pypdf" 2>&1 | tail -1
python -c "import pymupdf" 2>&1 | tail -1
python -c "import mammoth" 2>&1 | tail -1
python -c "import requests" 2>&1 | tail -1
```

On Windows, run the `python` commands exactly as written - they are identical in PowerShell; only
the shell idioms around them (`tail`, `ls -R | head`) have PowerShell equivalents, and you know
them. Do not tell the user the instructions "are for Linux".

Only Python itself is required. The four libraries are optional and each absence stops a file type
or a command:

| missing | consequence |
|---|---|
| both `pypdf` **and** `pymupdf` (PyMuPDF) | every PDF is invisible; every quotation from one comes back `NOT_FOUND` |
| only one of the two | the cross-check that catches a word-splitting extraction cannot run — measured, one engine inflated a controlling opinion by 51 % in broken tokens |
| `mammoth` | a Word file (`.docx`, `.docm`, `.dotx`, `.dotm`) is never read: `check` marks such a draft NOT READ, and one among the sources is left out |
| `requests` | nothing can be downloaded: `fetch` and `fetch-precedent` stop before any request |

Install what is missing if the user allows it: `python -m pip install pypdf pymupdf mammoth requests`
(the `python` you will run krokai with). If they are on a locked-down machine, continue without them
and **say which file types will be invisible and that law cannot be downloaded**. `doctor` (Step 8)
prints the same list and the one command for this install.

## Step 2 — put the toolkit somewhere permanent

```bash
git clone https://github.com/igorsaevets/krokai-law ~/tools/krokai
```

No clone available? Download the ZIP and unpack it. The toolkit needs no installation step and no
`pip install` of itself — it runs from wherever the folder sits. That is deliberate: a tool a
paralegal cannot install is a tool that does not exist.

Verify:

```bash
cd ~/tools/krokai && python -m krokai selftest
```

Expect `self-test: N/N passed`. **If any check fails, stop and report it.** Do not install a checker
that fails its own checks.

## Step 3 — find out how the matter is laid out

Do not guess. Look, then confirm with the user:

```bash
ls -R <matter folder> | head -60
```

You are looking for three things:

- **primary sources** — statutes, regulations, decisions, agency manuals **as published**;
- **documents that get filed** — the expensive tier;
- **research notes, drafts, reviewers' answers** — the cheap tier.

Then say what you found and what you are about to configure, before you configure it.

🔴 **One command form works from anywhere, and it is the one this file uses from here on:**
`python <clone>/krokai <command>`. The `-m` form (`python -m krokai …`) only works while the clone
itself is the working directory - and from Step 4 onward you are working in the MATTER folder,
which is not it. An assistant that mixes the two gets `No module named krokai` and concludes the
install failed.

## Step 4 — initialise

```bash
cd <matter folder>
python ~/tools/krokai/krokai init .
```

This writes a commented `casefile.json` plus `law/`, `case/`, `guides/`, `research/`, a quote-bank
template and a library index. It refuses to overwrite an existing `casefile.json` without `--force`.

🔴 **It also appends a marked block to the matter's `CLAUDE.md`** (creating the file if there is
none, appending - never replacing - if there is), with the working commands for this machine
rendered in. Say to the user WHY that block matters: a project-root `CLAUDE.md` is the one
instruction surface that is re-read at every session start **and after every `/compact`** - so
your successor session still knows how this matter works after your context is gone. Everything
you were told in chat will not survive that; this block and the hooks will. `--no-claude-md`
skips it; `krokai init . --claude-md-only` refreshes just the block later.

🔴 That holds for a session that STARTS in the matter folder. Claude Code re-reads after a
`/compact` the `CLAUDE.md` of the folder a session started in; a subfolder's file loads again only
when a file there is touched, and a folder outside it not at all by default; Codex reads `AGENTS.md`
from the repository root down to where it started. So `init` ends its printout with krokai's rules
and a line saying where they go: if the user's sessions start anywhere else, copy those rules,
unchanged, into the `CLAUDE.md` / `AGENTS.md` of the folder they start in.

Now edit `casefile.json` to match reality:

- `sources` — folders holding **only** primary sources. 🔴 Re-read point 2 above.
- `drafts` — tier `A` for what gets filed, `B` for guides, `C` for research.
- `citation_packs` — `init` writes every pack that ships (`python ~/tools/krokai/krokai packs` lists them). Leave
  them all unless one binds something it should not; `us-federal` is the base the others resolve into. A matter
  made by an older `init` keeps its own list: `check` and `doctor` name a shipped pack it does not load once the
  drafts cite its kind — add that pack to the list.
- `exhibits` — folders holding the evidence, each exhibit file named by its id («K-4 Offer letter.pdf»).
  `krokai facts add` slices facts from them, and `check` asks a quotation it cannot find in the law,
  attached to an exhibit, of that exhibit's own file there — an advisory beside the verdict, never the
  verdict. Keep exhibits out of `sources`: evidence there joins the law's corpus and its addresses.
- `language` — `en` or `ru`, for verdict labels.
- `drop_cyrillic_quotes` — `true` when the user writes in Russian but the law is in English. It stops
  their own commentary being checked against a corpus of US statutes.

## Step 5 — make the PDFs searchable

```bash
python ~/tools/krokai/krokai sidecar
```

Your own file-search tool does not read PDFs, and it does not tell you so. In one measured library
that was 67 files — 35 % of it — where every "I searched and found nothing" had been a false negative.

If it reports files with **no text layer**, list them for the user and stop there. 🔴 **Do not offer
to read the scans yourself.** You will produce plausible text, the plausible text will become a
quotation, and the quotation will then be treated as the primary source. That contamination is silent
and it defeats the entire point of the toolkit. OCR belongs to an OCR engine, run by a person who can
see the page.

## Step 6 — the first check

```bash
python ~/tools/krokai/krokai check
```

Read the output before you summarise it:

- **Corpus of 0 files** → a path is wrong. Fix `casefile.json`; do not report results.
- **Files excluded as derived** → the tool thinks some of the user's own analysis is in `law/`; each
  file carries its reason. If it is right, move the file. **If it is wrong — if it excluded a real
  statute — say so loudly** and name the file in `"keep_sources"` in `casefile.json`. A wrongly
  excluded source is invisible from then on.
- **`law/INDEX.md` left out** → expected: the library index (`"library_index"`) is the list of what is
  downloaded, never a source, so no quotation is graded against it; `library` and `close` still read it.
  A real law file saved under that name: move it, or point `"library_index"` elsewhere — `"keep_sources"`
  does not bring the index back.
- **Files indexed although the name rule would leave them out** → each name's word is the document's
  own official title, printed by its own page (a USCIS Policy Manual chapter such as «Discretionary
  Analysis»). If one of them is the user's own writing, give its name a word of their own (`…-notes`)
  or move it out of `law/`.
- **Everything `NOT_FOUND`** → almost always an empty or wrong corpus, not a document full of
  fabrications. Check before alarming anyone.

## Step 7 — install the hooks

This is the step that matters most, and the reason is worth stating to the user rather than skipping.

An instruction in a project file said, in bold, *"check every quotation as it is entered"*. Measured
over a real transcript: it was obeyed while the task was about checking, and **not once** across three
rounds where the task was strategy — rounds that produced new quotations. **Rules fire by topic, not
by rule.** A hook is executed by the harness, and topic cannot influence it.

```bash
python ~/tools/krokai/krokai install-hooks --dry-run     # look at the diff first
python ~/tools/krokai/krokai install-hooks
```

Default scope is the project's `.claude/settings.json`. Use `--scope user` for the global one only if
the user asks — a citation checker firing in every unrelated project is noise.

Three hooks are registered:

| event | script | what it does |
|---|---|---|
| `PostToolUse` on Edit/Write | `quote_guard.py` | a long quotation of law entered a filed document and is not in the bank |
| `Stop` | `bank_queue.py` | queues every quotation of law from the answer that is not banked |
| `SessionStart` | `session_anchor.py` | states queue, index and sidecar status as **facts** |

The installer backs up the existing file, prints what it will change, is idempotent, and
`--uninstall` removes exactly its own entries.

## Step 8 — verify, then report

```bash
python ~/tools/krokai/krokai doctor
python ~/tools/krokai/krokai close
```

`doctor` must end with `STATUS: READY`. `STATUS: LIMITED` (exit 0) means set up, but an optional
library is missing: the lines under its library table name what this install cannot do and print the
one command that adds it to the Python krokai runs on - run that command if the user allows installs,
then `doctor` again; on a locked-down machine report the LIMITED line to the user word for word.
On a LIMITED install `quote` and `check` name every source they could not read (a PDF with no PDF
engine, a .docx without `mammoth`) beside each flagged verdict, with the same command: a NOT FOUND
given while such a file stood unread is never evidence that a quotation was invented.
🔴 If it prints `READY` or `LIMITED` and exits non-zero, that is a bug — report it. A status line that
contradicts its own exit code teaches people to ignore both.

`doctor` also reports the two pieces that keep working after a `/compact` — the **hooks** wiring
and the **assistant block** in `CLAUDE.md` — each with the exact command to run if it is absent.
If either line is red, run that command; do not improvise.

Then tell the user, using **numbers you just saw**:

```
Installed at <path>.
Self-test: N/N.
Corpus: N source files, N MB. N excluded as your own writing: <list>. N with no text layer: <list>.
First check: N quotations, N needing a human in the filed tier.
Hooks: 3 registered in <path to settings.json>, backup at <path>.
Assistant block: written into <path to CLAUDE.md> — re-read after /compact by sessions that start in that folder.
Rules: copied into <the CLAUDE.md / AGENTS.md where the sessions start>, or "not needed: they start in the matter folder".
🔴 Hooks start working at your NEXT session, not this one.
Not checked: whether any rule is still in force, and whether any quotation is apt.
```

---

## Optional — a CourtListener token for `check --courtlistener`

`krokai check --courtlistener` is opt-in and networked: it asks CourtListener's free citation
lookup whether each federal reporter citation in the drafts names a real decision, and whether it
carries the name the draft gives. Only the citation numbers leave the machine, never the draft's
words. It needs a token from the user's **own** free CourtListener account, read from
`COURTLISTENER_API_TOKEN` (or `COURTLISTENER_TOKEN`).

```bash
python ~/tools/krokai/krokai keys --how
```

prints, for each key this tool reads, the exact command for this system — and tells the user to
type it **themselves**, because a token pasted into the chat is in the conversation from then on.
The token is personal: it identifies the user to CourtListener, so never create an account for
them, never ask for the value, and never store it in the matter folder. Without a token the flag
still runs and prints NOT CHECKED with that recipe; it never invents a finding and never changes
the exit code.

---

## What to tell the user afterwards, in their words

- **`krokai check`** before anything is filed.
- **`krokai quote "<a quotation>"`** to check one, right now.
- **`krokai close`** at the end of a working session.
- **`krokai gate <file>`** before pasting anything into another AI — it blocks credentials outright
  and personal identifiers unless overridden, and it reports the kind and the line, never the value.
- The quote bank is **theirs**. Nothing writes to it automatically. The queue asks the question; the
  bank stores the answer, including the mandatory line **what this quotation does NOT prove**.

## Updating an existing install

The user pointed you at this repository and asked for the latest version, or said "update krokai"?
One subcommand does the whole job. Detect the install layout and run it:

```bash
python -m krokai upgrade
```

If `python -m krokai` returns `No module named krokai` — the clone is not on `PYTHONPATH` and
pip has not been used — find the install root first. In this order (each rung catches an
install class the one above misses):

1. **PATH first.** `command -v krokai` (Unix) or `Get-Command krokai` (PowerShell) or
   `where krokai` (cmd). The project ships a console-script entry point
   `krokai = "krokai.cli:main"`, so any install that put it on PATH — pipx, uv tool, pip
   `--user`, plain venv — surfaces here. `python -c "import krokai, pathlib;
   print(pathlib.Path(krokai.__file__).resolve())"` from THAT interpreter gives the root.
2. **`pipx list --short`** — finds an isolated `~/.local/pipx/venvs/krokai` that
   `pip show` in a global interpreter cannot see.
3. **`uv tool list`** — the same class for uv-managed isolated tool installs.
4. **`pip show krokai`** — the `Location:` line, only trustworthy if you run it with the
   right interpreter (`sys.executable -m pip show krokai`).
5. **The matter's own `.claude/settings.json`** — the hook `args[0]` names the exact script
   path; two `dirname` calls up from that is the install root.
6. **Common paths:** `~/tools/krokai`, `%USERPROFILE%/tools/krokai`, `~/krokai`.
7. **Ask the user**, once, naming the rungs you already probed.

Then:

```bash
python /path/to/krokai/krokai upgrade
```

### What `upgrade` prints and does

Before touching anything, it prints:
- current version
- detected layout: `pip` | `git` | `copy`
- the install root path
- latest version on PyPI (or `unreachable`)

If the versions match, it says so and refreshes the hooks in the current matter (useful if the
matter has moved). Otherwise:

- **`pip` layout** → `pip install -U "krokai[<extras>]>=<this version>"` - the extras whose libraries are installed
  (`all` when all three are), so pip lifts any library below the new release's floor; a bare `pip install -U krokai`
  left pypdf below it. `krokai doctor` names a library below its floor, with the one command for this install.
- **`git` layout** → `git pull --ff-only` in the clone root
- **`copy` layout** → prints the ZIP URL and the exact re-copy steps, exits 1

- **`pipx` / `uv` layout** (the venv carries `pipx_metadata.json` / `uv-receipt.toml`; it has no
  pip) → `pipx upgrade krokai` / `uv tool upgrade krokai`. uv keeps an install pinned with
  `uv tool install krokai==X` - `upgrade` then says so and names `uv tool install krokai@latest`. On
  Windows uv cannot replace the running `krokai.exe` (it exits 1 after updating the package): `upgrade`
  says so; `uv tool upgrade krokai` once from a terminal finishes it.

On Windows, in a `pip` layout, run `python -m krokai upgrade`, not `krokai upgrade`: pip cannot replace
a running `krokai.exe` (measured: it left the install broken), so `upgrade` stops before pip and
prints that command. Read `now installed:` - the version a fresh process reports - not the
installer's exit code.

After a successful update it re-runs `install-hooks` in the current matter so `settings.json`
paths point at the freshly downloaded scripts, refreshes the matter's assistant block when the matter
has one (between krokai's markers only; a matter without a block gets none), and prints the top
CHANGELOG entry. Other matters: `krokai init . --claude-md-only` in each. Then re-run `krokai check`:
verdicts can change between versions. A daily notice (stderr, and the SessionStart hook's context)
tells you when PyPI has a newer release; `krokai doctor` shows the check and how to switch it off.

### `--dry-run` first is cheap

If you are updating for someone whose matter you have not seen before, run:

```bash
python -m krokai upgrade --dry-run
```

It reports the detected layout and the command that WOULD run, without executing it. That is
the free sanity check before touching a machine whose install layout you do not know.

### PEP 668 externally-managed environment

On Debian 12+/Ubuntu 23.04+, system Python refuses `pip install -U` with `error:
externally-managed-environment`. `krokai upgrade` catches the non-zero exit and prints the
two safe options: `pip install -U --user krokai`, or install into a virtual environment.
Do NOT suggest `--break-system-packages` — that is what the flag is warning against.

### What YOU should tell the user afterwards

Not "updated successfully" — the shipping toolkit exists precisely to catch that failure mode
one level down, and the update path does not get to make the same mistake. Instead:

- **From** X.Y.Z **to** A.B.C
- **What changed** — the top CHANGELOG entry `upgrade` just printed, one paragraph, not the
  whole log
- **Hooks re-registered** in `path/to/settings.json`
- 🔴 **Hooks take effect at the NEXT session start**, not this one. If the user tests it in
  this session and sees nothing, they will assume the update failed. Say this out loud.

---

## Things you may be tempted to do, and should not

| tempting | why not |
|---|---|
| Hand-edit `settings.json` to "make it cleaner" | it may hold hooks that are load-bearing for something else |
| Put reviewers' answers in `law/` because they contain quotations | they are not primary sources; they would validate themselves |
| Read a scanned PDF and add the text | you will hallucinate, and it will be cited as the source |
| Report "installed successfully" without running `doctor` | the user cannot tell the difference, which is exactly why it matters |
| Silently fix a path that looked wrong | say what you changed and why; a config nobody understands is a config nobody maintains |
| Run `check` and summarise only the total | the tier breakdown is the point — a loose quotation in a research note is not the same problem as one in a filing |
